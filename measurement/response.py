"""T1.2: gamma detector response models for NaI(Tl) 3x3 in and a coaxial HPGe (toy scale).

Usage from T1.3:
    from measurement import response as R
    r = R.response('hpge')                 # dict: E_edges (257), E_centres, eff_total, eff_peak, fwhm, K, tau, ...
    counts_per_photon_entering = lines_amp @ r['K']      # K[line_bin, out_bin]
    g = R.geometry('hpge', d_cm=30.0)      # solid-angle fraction (point and 3 cm sphere)
    R.dead_time_measured(n_true, r['tau'])

Everything is computed from cited inputs (see sources_T1_2.md and response_report.md); the only
non-cited modelling parameter is BS_FRAC (backscatter bump weight), flagged UNSOURCED.
Valid for E >= 50 keV. No K x-ray escape, no window/housing attenuation, no coaxial-hole geometry.
"""
import csv
import os

import numpy as np
from scipy.optimize import brentq  # noqa: F401  (kept for T1.3 convenience)
from scipy.special import ndtr

HERE = os.path.dirname(os.path.abspath(__file__))
MC2 = 510.99895  # keV, electron rest energy (CODATA 2018)
FWHM_PER_SIGMA = 2.0 * np.sqrt(2.0 * np.log(2.0))
IN = 2.54  # cm per inch

# ---- cited inputs (sources_T1_2.md lists document and location for each) -------------------------------
# NaI(Tl) resolution points, percent FWHM, ScintIQ technical note (Berkeley Nucleonics) Fig. 2 caption:
NAI_RES_PTS = {122.0: 8.5, 1332.0: 5.5}          # fitted
NAI_RES_662_BNC = 7.0                            # same note, not used in fit
NAI_TARGET_662 = 7.0                             # Scionix tutorial sec. 2b(d): 76 x 76 mm NaI(Tl), 7.0 % at 662 keV (comparison target)
NAI_CEILING_662 = 7.5                            # X-ZLAB 3x3 in NaI(Tl) spec "<7.5%@662keV" (ceiling check)
NAI_RHO = 3.67                                   # g/cm3, Luxium (Saint-Gobain) NaI(Tl) material data sheet
NAI_DIM_CM = (3.0 * IN, 3.0 * IN)                # diameter, length: "Dia. 3x3 inch" (X-ZLAB)

# HPGe: Kim et al. arXiv:2308.05630, Table III/IV "Calibrated FWHM" (keV) of an ORTEC p-type coax, 44 % relative efficiency
HPGE_CAL_PTS = {432.67: 1.76, 535.61: 1.87, 602.33: 1.93, 685.57: 2.01, 814.98: 2.12, 1750.50: 2.73}
HPGE_FIT_EXCLUDE = (602.33, 685.57)              # the two points bracketing 662 keV are held out of the fit
HPGE_RHO = 5.323                                 # g/cm3, NIST X-ray mass attenuation Table 1 (Ge)
HPGE_DIM_CM = (6.5, 6.45)                        # diameter, length (Kim et al. Sec. IV, "from published ORTEC documents")
HPGE_DEAD_LAYER_CM = 0.07                        # same source, surface dead layer
E_CS137 = 661.657                                # keV

TAU_US = {'nai': 22.0,                           # Chen and Chu, J Nucl Med Technol 18:38 (1990): NaI(Tl) system, real-time mode, two-source method
          'hpge': 16.0}                          # Liu et al. arXiv:2111.05983 Table XII: DSPEC-50 + HPGe, pulse-generated dead time
BS_FRAC = 0.10                                   # UNSOURCED modelling parameter: fraction of the Compton-continuum mass moved to the backscatter bump
DET_RADIUS_CM = {'nai': NAI_DIM_CM[0] / 2, 'hpge': HPGE_DIM_CM[0] / 2}
PEBBLE_RADIUS_CM = 3.0                           # task assumption (brief)


# ---- XCOM tables ---------------------------------------------------------------------------------------
def _load_xcom(name):
    rows = []
    with open(os.path.join(HERE, 'data', 'xcom_%s.csv' % name)) as f:
        for ln in f:
            if ln.startswith('#') or ln.startswith('E_MeV'):
                continue
            rows.append([float(x) for x in ln.strip().split(',')])
    a = np.array(rows)
    a = a[a[:, 0] >= 0.0099]
    # drop the pre-edge copy of duplicated edge energies (keep post-edge, the last one)
    keep = np.ones(len(a), bool)
    for i in range(len(a) - 1):
        if a[i, 0] == a[i + 1, 0]:
            keep[i] = False
    a = a[keep]
    return a


_XC = {}


def xcom(det):
    """dict of interpolators (cm2/g) in keV: tau (photoelectric), sig (incoherent), kap (pair), mu (tau+sig+kap, no coherent)."""
    if det not in _XC:
        a = _load_xcom({'nai': 'NaI', 'hpge': 'Ge'}[det])
        e = a[:, 0] * 1e3
        tau, sig, kap = a[:, 3], a[:, 2], a[:, 4] + a[:, 5]
        mu = a[:, 7]
        le = np.log(e)

        def mk(y):
            ly = np.log(np.maximum(y, 1e-30))
            return lambda E: np.exp(np.interp(np.log(np.clip(E, e[0], e[-1])), le, ly))
        _XC[det] = dict(tau=mk(tau), sig=mk(sig), kap=mk(np.maximum(kap, 1e-30)), mu=mk(mu))
    return _XC[det]


# ---- crystal --------------------------------------------------------------------------------------------
def crystal(det):
    if det == 'nai':
        D, L = NAI_DIM_CM
        rho, x = NAI_RHO, L
    else:
        D, L = HPGE_DIM_CM
        rho, x = HPGE_RHO, L - HPGE_DEAD_LAYER_CM
    V = np.pi * (D / 2) ** 2 * L
    S = 2 * np.pi * (D / 2) ** 2 + np.pi * D * L
    return dict(D=D, L=L, rho=rho, x_axial=x, V=V, S=S, chord=4 * V / S, l_int=2.25 * V / S)


# ---- FWHM ----------------------------------------------------------------------------------------------
def _nai_fit():
    E = np.array(sorted(NAI_RES_PTS))
    F = np.array([NAI_RES_PTS[k] / 100.0 * k for k in E])  # keV
    b = (F[1] - F[0]) / (np.sqrt(E[1]) - np.sqrt(E[0]))
    a = F[0] - b * np.sqrt(E[0])
    return a, b


def _hpge_fit():
    E = np.array([k for k in sorted(HPGE_CAL_PTS) if k not in HPGE_FIT_EXCLUDE])
    F = np.array([HPGE_CAL_PTS[k] for k in E])
    A = np.vstack([np.ones_like(E), E]).T
    (w2, b2), *_ = np.linalg.lstsq(A, F ** 2, rcond=None)
    return w2, b2  # FWHM^2 = w2 + b2 E  (keV^2)


def fwhm(det, E):
    """FWHM in keV. NaI: a + b sqrt(E) fitted to the 122 and 1332 keV points, below 122 keV R=FWHM/E is held at its 122 keV value.
    HPGe: sqrt(w0^2 + b^2 E) (Knoll form), fitted to four calibration points."""
    E = np.asarray(E, float)
    if det == 'nai':
        a, b = _nai_fit()
        E0 = 122.0
        f = a + b * np.sqrt(np.maximum(E, E0))
        return np.where(E < E0, (a + b * np.sqrt(E0)) / E0 * np.maximum(E, 1.0), f)
    w2, b2 = _hpge_fit()
    return np.sqrt(np.maximum(w2 + b2 * E, 1e-6))


# ---- efficiency ------------------------------------------------------------------------------------------
def intrinsic_eff_total(det, E):
    """on-axis probability of any non-coherent interaction in the crystal, 1 - exp(-mu x)."""
    c, X = crystal(det), xcom(det)
    return 1.0 - np.exp(-X['mu'](E) * c['rho'] * c['x_axial'])


_FA = {}


def _fa_table(det):
    """full-energy absorption probability fa(E) of a photon born inside the crystal (mean-chord approximation):
    fa(E) = q(E) [f_pe + f_pair + f_c <fa(E - T)>_KN],  q = 1 - exp(-mu rho chord). Solved on a 1 keV grid in increasing E."""
    if det not in _FA:
        c, X = crystal(det), xcom(det)
        Eg = np.arange(0.0, 2100.0 + 1e-9, 1.0)
        fa = np.zeros_like(Eg)
        for i in range(1, len(Eg)):
            E = Eg[i]
            mu = float(X['mu'](max(E, 1.0)))
            q = 1.0 - np.exp(-mu * c['rho'] * c['l_int'])
            fpe, fc, fpp = float(X['tau'](max(E, 1.0))) / mu, float(X['sig'](max(E, 1.0))) / mu, float(X['kap'](max(E, 1.0))) / mu
            s_ = fpe + fc + fpp
            fpe, fc, fpp = fpe / s_, fc / s_, fpp / s_
            rec = 0.0
            if E > 5.0:
                T = (np.arange(400) + 0.5) / 400 * compton_edge(E)
                w = kn_dsdT(E, T)
                rec = float((w * np.interp(E - T, Eg[:i + 1], fa[:i + 1])).sum() / w.sum())
            fa[i] = q * (fpe + fpp + fc * rec)
        _FA[det] = (Eg, fa)
    return _FA[det]


def _p2(det, E):
    """full-energy absorption probability of the scattered photon (energy E) inside the crystal, including further scatters."""
    Eg, fa = _fa_table(det)
    return np.interp(E, Eg, fa)


# ---- Klein-Nishina ----------------------------------------------------------------------------------------
def kn_dsdT(E, T):
    """shape (arbitrary units) of Compton electron-energy spectrum, Knoll eq. 10.? form:
    [2 + s^2/(a^2 (1-s)^2) + s/(1-s) (s - 2/a)], s = T/E, a = E/mc2."""
    a = E / MC2
    Tm = E * 2 * a / (1 + 2 * a)
    s = np.clip(T / E, 0.0, None)
    ok = (T >= 0) & (T <= Tm)
    s1 = np.where(ok, s, 0.0)
    f = 2.0 + s1 ** 2 / (a ** 2 * (1 - s1) ** 2) + s1 / (1 - s1) * (s1 - 2.0 / a)
    return np.where(ok, f / (a ** 2), 0.0)


def compton_edge(E):
    a = E / MC2
    return E * 2 * a / (1 + 2 * a)


def backscatter_energy(E):
    return E / (1 + 2 * E / MC2)


# ---- kernel -----------------------------------------------------------------------------------------------
def _fine_grid(edges, nsub):
    w = np.diff(edges)
    cen = (edges[:-1, None] + (np.arange(nsub)[None, :] + 0.5) * w[:, None] / nsub).ravel()
    dw = np.repeat(w / nsub, nsub)
    return cen, dw


def _gmat(det, edges, fc):
    s = fwhm(det, fc) / FWHM_PER_SIGMA
    return ndtr((edges[1:, None] - fc[None, :]) / s[None, :]) - ndtr((edges[:-1, None] - fc[None, :]) / s[None, :])


def line_row(det, E0, edges, nsub=8, bs_frac=BS_FRAC, G=None, fc=None, dw=None):
    """spectrum (probability per photon entering the crystal face on axis) of a monoenergetic line E0 over output bins `edges`.
    returns total, peak, continuum, bump arrays (sum of total = eff_total at E0)."""
    c, X = crystal(det), xcom(det)
    if fc is None:
        fc, dw = _fine_grid(edges, nsub)
    if G is None:
        G = _gmat(det, edges, fc)
    eps = float(intrinsic_eff_total(det, E0))
    mu = float(X['mu'](E0))
    f_pe, f_c, f_pp = float(X['tau'](E0)) / mu, float(X['sig'](E0)) / mu, float(X['kap'](E0)) / mu
    s_ = f_pe + f_c + f_pp
    f_pe, f_c, f_pp = f_pe / s_, f_c / s_, f_pp / s_
    # photopeak + pair (assumed fully absorbed) at E0
    Tm = compton_edge(E0)
    T = E0 - fc  # fine-cell output energy -> electron energy deposited
    dens = kn_dsdT(E0, fc)  # density in T at T = fc (continuum deposit T)
    m = dens * dw
    mass_c = m.sum()
    if mass_c > 0:
        m = m / mass_c
    p2 = np.where(fc < Tm, _p2(det, np.maximum(E0 - fc, 1.0)), 0.0)
    rec = (m * p2).sum()
    cont_mass = f_c * (1.0 - rec)
    peak_mass = f_pe + f_pp + f_c * rec
    cont = m * (1.0 - p2)
    cont = cont / max(cont.sum(), 1e-300) * cont_mass if cont.sum() > 0 else cont
    # backscatter bump: scattered photon absorbed, output energy E' = E0 - T, T in [T90, Tm]
    T90 = E0 * (E0 / MC2) / (1 + E0 / MC2)
    Ep = fc  # fine-cell output energy E'
    Tb = E0 - Ep
    dB = np.where((Tb >= T90) & (Tb <= Tm), kn_dsdT(E0, Tb), 0.0) * dw
    dB = dB / dB.sum() if dB.sum() > 0 else dB
    bump_mass = bs_frac * cont_mass
    cont_mass2 = (1 - bs_frac) * cont_mass
    # peak: Gaussian at E0
    sg = float(fwhm(det, E0)) / FWHM_PER_SIGMA
    pk = ndtr((edges[1:] - E0) / sg) - ndtr((edges[:-1] - E0) / sg)
    cont_o = G @ (cont / max(cont.sum(), 1e-300)) * cont_mass2 if cont.sum() > 0 else np.zeros(len(edges) - 1)
    bump_o = G @ dB * bump_mass
    pk_o = pk * peak_mass
    tot = eps * (pk_o + cont_o + bump_o)
    return dict(total=tot, peak=eps * pk_o, cont=eps * cont_o, bump=eps * bump_o, eps=eps, peak_mass=eps * peak_mass)


def response(det, n_bins=256, e_max=2000.0, bs_frac=BS_FRAC, e_lo_lines=50.0):
    """Full response dict. K[line_bin, out_bin]: expected counts in out_bin per photon entering the crystal face on axis for a line at the
    centre of line_bin (rows normalised to eff_total of the line energy). Rows for lines below e_lo_lines are zero."""
    edges = np.linspace(0.0, e_max, n_bins + 1)
    cen = 0.5 * (edges[1:] + edges[:-1])
    fc, dw = _fine_grid(edges, 8)
    G = _gmat(det, edges, fc)
    K = np.zeros((n_bins, n_bins))
    ep = np.zeros(n_bins)
    maxcorr = 0.0
    for j, E0 in enumerate(cen):
        if E0 < e_lo_lines:
            continue
        r = line_row(det, E0, edges, bs_frac=bs_frac, G=G, fc=fc, dw=dw)
        s = r['total'].sum()
        maxcorr = max(maxcorr, abs(s / r['eps'] - 1.0) if r['eps'] > 0 else 0.0)
        K[j] = r['total'] * (r['eps'] / s) if s > 0 else 0
        ep[j] = r['peak_mass']
    et = np.where(cen >= e_lo_lines, intrinsic_eff_total(det, cen), 0.0)
    return dict(det=det, E_edges=edges, E_centres=cen, eff_total=et, eff_peak=ep, fwhm=fwhm(det, cen), K=K,
                tau=TAU_US[det] * 1e-6, bs_frac=bs_frac, max_row_renorm=maxcorr, crystal=crystal(det))


# ---- dead time --------------------------------------------------------------------------------------------
def dead_time_measured(n_true, tau):
    """non-paralyzable: m = n / (1 + n tau). Rates in 1/s, tau in s."""
    n_true = np.asarray(n_true, float)
    return n_true / (1.0 + n_true * tau)


def dead_time_true(m_meas, tau):
    """inverse: n = m / (1 - m tau)."""
    m_meas = np.asarray(m_meas, float)
    return m_meas / (1.0 - m_meas * tau)


# ---- geometry ---------------------------------------------------------------------------------------------
def solid_angle_frac_point(r_det, d):
    """on-axis point source at distance d from a disk of radius r_det: Omega/4pi = (1 - d/sqrt(d^2+r^2))/2."""
    d = np.asarray(d, float)
    return 0.5 * (1.0 - d / np.sqrt(d ** 2 + r_det ** 2))


def solid_angle_frac_far(r_det, d):
    """1/d^2 far-field limit, pi r^2 / (4 pi d^2)."""
    d = np.asarray(d, float)
    return r_det ** 2 / (4.0 * d ** 2)


def _sphere_points(n, r_s):
    # deterministic uniform-in-volume points (Fibonacci directions, cube-root radii)
    i = np.arange(n) + 0.5
    ga = np.pi * (3 - np.sqrt(5))
    z = 1 - 2 * i / n
    rho = np.sqrt(1 - z ** 2)
    ph = ga * np.arange(n)
    rad = r_s * ((np.mod(i * 0.6180339887, 1.0)) ** (1 / 3))
    return np.stack([rad * rho * np.cos(ph), rad * rho * np.sin(ph), rad * z], 1)


def solid_angle_frac_sphere(r_det, d, r_s=PEBBLE_RADIUS_CM, n_src=1500, nr=40, nphi=48):
    """average Omega/4pi of a uniformly emitting sphere of radius r_s whose centre is on the axis at distance d from the detector face
    (disk). Numerical: sum over detector disk of z/rho^3 dA / (4 pi). Neglects self-attenuation in the pebble."""
    pts = _sphere_points(n_src, r_s)
    rr = (np.arange(nr) + 0.5) / nr * r_det
    pp = (np.arange(nphi) + 0.5) / nphi * 2 * np.pi
    R, P = np.meshgrid(rr, pp, indexing='ij')
    dA = (R * (r_det / nr) * (2 * np.pi / nphi)).ravel()
    dx, dy = (R * np.cos(P)).ravel(), (R * np.sin(P)).ravel()
    tot = np.zeros(len(pts))
    for k in range(0, len(pts), 250):
        p = pts[k:k + 250]
        z = d + p[:, 2:3]
        rho2 = (dx[None, :] - p[:, 0:1]) ** 2 + (dy[None, :] - p[:, 1:2]) ** 2 + z ** 2
        tot[k:k + 250] = (z / rho2 ** 1.5 * dA[None, :]).sum(1)
    return float(tot.mean() / (4 * np.pi))


def geometry(det, d_cm, r_src=PEBBLE_RADIUS_CM):
    """dict of solid-angle fractions for a pebble centre d_cm from the detector face (on axis)."""
    r = DET_RADIUS_CM[det]
    return dict(d_cm=float(d_cm), r_det_cm=r, point=float(solid_angle_frac_point(r, d_cm)),
                far_field=float(solid_angle_frac_far(r, d_cm)), sphere=solid_angle_frac_sphere(r, d_cm, r_src))


def peak_to_compton(det, E0=1332.5, lo=1040.0, hi=1096.0):
    """ANSI/IEEE 325 style: peak-channel height over mean continuum height in lo..hi keV (1 keV channels), model value."""
    edges = np.arange(0.0, 1500.0 + 1e-9, 1.0)
    r = line_row(det, E0, edges, nsub=2)
    c = 0.5 * (edges[1:] + edges[:-1])
    peak = r['total'][np.argmin(abs(c - E0))] if False else r['total'].max()
    cont = r['total'][(c > lo) & (c < hi)].mean()
    return float(peak / cont)


def main():
    import json
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    root = os.path.dirname(HERE)
    out, J = {}, {'task': 'T1.2', 'scale': 'toy'}
    tgt = {'nai': NAI_TARGET_662 / 100 * E_CS137, 'hpge': None}
    ks = sorted(HPGE_CAL_PTS)
    hp_t = float(np.interp(E_CS137, [602.33, 685.57], [HPGE_CAL_PTS[602.33], HPGE_CAL_PTS[685.57]]))
    tgt['hpge'] = hp_t
    for d in ('nai', 'hpge'):
        r = response(d)
        out[d] = r
        f662 = float(fwhm(d, E_CS137))
        jd = dict(fwhm_662_keV=f662, fwhm_662_pct=f662 / E_CS137 * 100, target_662_keV=tgt[d],
                  rel_err=f662 / tgt[d] - 1.0, eff_total_662=float(intrinsic_eff_total(d, E_CS137)),
                  tau_us=TAU_US[d], bs_frac=BS_FRAC, max_row_renorm=r['max_row_renorm'],
                  crystal_cm=dict(diameter=crystal(d)['D'], length=crystal(d)['L'], x_axial=crystal(d)['x_axial'],
                                  mean_chord=crystal(d)['chord'], rho=crystal(d)['rho']),
                  det_radius_cm=DET_RADIUS_CM[d])
        row = line_row(d, E_CS137, r['E_edges'])
        jd['eff_peak_662'] = float(row['peak_mass'])
        jd['peak_to_total_662'] = float(row['peak_mass'] / row['eps'])
        jd['compton_edge_662_keV'] = float(compton_edge(E_CS137))
        jd['backscatter_E_662_keV'] = float(backscatter_energy(E_CS137))
        jd['geometry'] = {str(dd): geometry(d, dd) for dd in (10.0, 20.0, 30.0, 50.0)}
        jd['dead_time_demo'] = {str(n): float(dead_time_measured(n, TAU_US[d] * 1e-6)) for n in (1e3, 1e4, 1e5)}
        jd['peak_to_compton_1332'] = peak_to_compton(d)
        J[d] = jd
    a, b = _nai_fit()
    w2, b2 = _hpge_fit()
    J['nai']['fit'] = dict(a_keV=float(a), b_keV_per_sqrtkeV=float(b), ceiling_662_pct=NAI_CEILING_662,
                           bnc_662_pct=NAI_RES_662_BNC, model_vs_bnc_662_rel=float(fwhm('nai', E_CS137) / (NAI_RES_662_BNC / 100 * E_CS137) - 1))
    J['hpge']['fit'] = dict(w0sq_keV2=float(w2), b_sq_keV=float(b2), w0_keV=float(np.sqrt(w2)),
                            held_out_602=float(fwhm('hpge', 602.33)), held_out_685=float(fwhm('hpge', 685.57)),
                            cal_602=HPGE_CAL_PTS[602.33], cal_685=HPGE_CAL_PTS[685.57],
                            model_1332=float(fwhm('hpge', 1332.5)), model_1115=float(fwhm('hpge', 1115.5)), model_122=float(fwhm('hpge', 122.1)))
    J['report_constants'] = dict(cs137_keV=E_CS137, bin_width_keV=float(out['nai']['E_edges'][1]), pair_threshold_keV=1022.0,
                                 pc_plateau_keV=[1040.0, 1096.0], pc_line_keV=1332.5, nai_nonmonotonic_end_keV=190.0,
                                 lines_of_interest_keV=[600.0, 800.0], hpge_fit_range_keV=[430.0, 1750.0], dead_time_demo_rate_per_s=10000.0)
    J['acceptance'] = dict(passed=bool(all(abs(J[k]['rel_err']) <= 0.10 for k in ('nai', 'hpge')) and J['nai']['fwhm_662_pct'] <= NAI_CEILING_662),
                           tolerance=0.10, nai_rel_err=J['nai']['rel_err'], hpge_rel_err=J['hpge']['rel_err'],
                           criterion='model FWHM at 661.657 keV within 10 percent of cited target, each detector; NaI also <= 7.5 percent')
    # npz
    arrs = {}
    for d, r in out.items():
        for k in ('E_edges', 'E_centres', 'eff_total', 'eff_peak', 'fwhm', 'K'):
            arrs['%s_%s' % (d, k)] = r[k]
        arrs['%s_tau_s' % d] = np.array(r['tau'])
        arrs['%s_bs_frac' % d] = np.array(r['bs_frac'])
    arrs['nai_fwhm_fit'] = np.array([a, b])
    arrs['hpge_fwhm_fit'] = np.array([w2, b2])
    np.savez_compressed(os.path.join(HERE, 'response.npz'), **arrs)
    os.makedirs(os.path.join(root, 'results'), exist_ok=True)
    json.dump(J, open(os.path.join(root, 'results', 'T1.2.json'), 'w'), indent=1)
    # figure
    os.makedirs(os.path.join(HERE, 'figs'), exist_ok=True)
    col = {'nai': '#0072B2', 'hpge': '#D55E00'}
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
    E = np.linspace(100, 2000, 400)
    ax[0].plot(E, fwhm('nai', E) / E * 100, color=col['nai'], label='NaI(Tl) 3x3 in model')
    ax[0].plot(list(NAI_RES_PTS), list(NAI_RES_PTS.values()), 'o', color=col['nai'], label='cited, used in fit')
    ax[0].plot([E_CS137], [NAI_TARGET_662], 's', mfc='none', color=col['nai'], label='cited 662 keV target (76x76 mm)')
    ax[0].plot([E_CS137], [NAI_RES_662_BNC], '^', mfc='none', color=col['nai'], label='cited 662 keV (ScintIQ note)')
    ax[0].set_xlabel('gamma energy (keV)'); ax[0].set_ylabel('NaI(Tl) FWHM / E (percent)'); ax[0].legend(fontsize=7)
    ax[1].plot(E, fwhm('hpge', E), color=col['hpge'], label='HPGe 44 percent model')
    fit_pts = [k for k in ks if k not in HPGE_FIT_EXCLUDE]
    ax[1].plot(fit_pts, [HPGE_CAL_PTS[k] for k in fit_pts], 'o', color=col['hpge'], label='cited, used in fit')
    ax[1].plot(list(HPGE_FIT_EXCLUDE), [HPGE_CAL_PTS[k] for k in HPGE_FIT_EXCLUDE], 's', mfc='none', color=col['hpge'], label='cited, held out')
    ax[1].plot([E_CS137], [hp_t], 'x', color='k', label='662 keV target (interpolated)')
    ax[1].set_xlabel('gamma energy (keV)'); ax[1].set_ylabel('HPGe FWHM (keV)'); ax[1].legend(fontsize=7)
    for d in ('nai', 'hpge'):
        ed = np.arange(0.0, 800.0 + 1e-9, 0.25 if d == 'hpge' else 1.0)
        rr = line_row(d, E_CS137, ed, nsub=2)
        cc = 0.5 * (ed[1:] + ed[:-1])
        ax[2].semilogy(cc, rr['total'] / np.diff(ed), color=col[d], label={'nai': 'NaI(Tl) 3x3 in', 'hpge': 'HPGe 44 percent'}[d])
    ax[2].set_ylim(1e-5, 3.0)
    ax[2].set_xlabel('deposited energy (keV)'); ax[2].set_ylabel('counts per keV per photon on axis'); ax[2].set_title('661.657 keV line response', fontsize=9)
    ax[2].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, 'figs', 'T1_2_response.png'), dpi=140)
    print(json.dumps({k: J[k] for k in ('acceptance',)}, indent=1))
    for d in ('nai', 'hpge'):
        print(d, J[d]['fwhm_662_keV'], J[d]['fwhm_662_pct'], J[d]['rel_err'], J[d]['eff_total_662'], J[d]['eff_peak_662'], J[d]['peak_to_compton_1332'], J[d]['max_row_renorm'])


if __name__ == '__main__':
    main()
