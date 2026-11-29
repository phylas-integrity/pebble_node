"""T1.3 spectrum generator (toy scale).

    from measurement import gen_spectra as G
    counts = G.gen_spectra(burnup, cooling_h, sensitivity, background_cps, count_s, detector, rng=None)   # int64[256], 0-2 MeV
    python measurement/gen_spectra.py            -> measurement/spectra_toy.h5, results/T1.3.json (spectra part), figs

Model: counts ~ Poisson( count_s * live_fraction * sum_lines[ A_iso * I_line * sens * HM_G * Omega(d) * R_line(bin) ] + count_s * background )
  A_iso   : measurement.inventory.activity(burnup, cooling_h, iso)   Bq per gHM (T1.1, ENDF/B-VIII.0 based)
  I_line  : photons per decay of the radiating nuclide from the ENDF/B-VIII.0 decay sublibrary (MF8 MT457), times the branch from the
            parent for short-lived daughters in secular equilibrium (Ba-137m, Pr-144, Rh-106).
  Omega   : collimated geometry fraction OMEGA[det] (set per detector by a cited count-rate operating point, see choose_omega; attempt 1 used an unsourced dead-time rule); no pebble self-attenuation.
  R_line  : T1.2 detector response at the exact line energy (line_row) on the 256 bin, 0-2 MeV grid.
  live    : 1 / (1 + n_true tau) (non-paralyzable), n_true = interaction rate in the detector, tau from T1.2.
Unsourced / assumed choices are flagged in spectra_report.md (distance rule, no self-attenuation, background shape for NaI, line cut-off).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from measurement import inventory as INV  # noqa: E402
from measurement import response as R  # noqa: E402
import endf_min as em  # noqa: E402
from measurement import short_lived as SL  # noqa: E402
import functools  # noqa: E402

DECAY_DIR = os.path.join(SL.INV.ENDF_DIR, 'ENDF-B-VIII.0_decay')
NB = 256
EMAX = 2000.0
EDGES = np.linspace(0.0, EMAX, NB + 1)
CEN = 0.5 * (EDGES[1:] + EDGES[:-1])
BINW = EMAX / NB
HM_G = INV.HM_G                 # 6.95 g heavy metal per pebble (S2 in sources.md, second-hand)
RI_MIN = 1e-3                   # keep lines with ENDF photon intensity >= 0.1 percent per decay (modelling cut-off, not sourced)
E_LO = 50.0                     # keV, lower limit of the T1.2 response

# radiating nuclide file, activity source isotope in inventory, parent->daughter branch key (rtyp=1 decay mode with RFS)
LINE_SRC = [  # (label, file, activity isotope, daughter-of-parent (key in LOADED, rfs) or None)
    ('Cs137', None, None, None),                      # Cs-137 itself has only a 5.8e-6 line (283.5 keV); omitted by the RI cut
    ('Ba137m', 'dec-056_Ba_137m1.endf', 'Cs137', ('Cs137', 1)),
    ('Cs134', 'dec-055_Cs_134.endf', 'Cs134', None),
    ('Eu154', 'dec-063_Eu_154.endf', 'Eu154', None),
    ('Ce144', 'dec-058_Ce_144.endf', 'Ce144', None),
    ('Pr144', 'dec-059_Pr_144.endf', 'Ce144', ('Ce144', 0)),
    ('Zr95', 'dec-040_Zr_095.endf', 'Zr95', None),
    ('Nb95', 'dec-041_Nb_095.endf', 'Nb95', None),
    ('Nb95m', 'dec-041_Nb_095m1.endf', 'Nb95m', None),
    ('Ru106', 'dec-044_Ru_106.endf', 'Ru106', None),
    ('Rh106', 'dec-045_Rh_106.endf', 'Ru106', ('Ru106', 0)),
]
ISO_T11 = ['Cs137', 'Cs134', 'Eu154', 'Ce144', 'Zr95', 'Nb95', 'Nb95m', 'Ru106']
USE_SHORT = True       # rework 2: add the screened short-lived nuclides (short_lived.SELECTED, criterion Z1)
ISO_ORDER = ISO_T11 + list(SL.SELECTED)


def read_gamma_lines(path):
    """discrete gamma lines (STYP 0) from an ENDF-6 decay file: list of (E_keV, photons per decay)."""
    s = em.sections(path)[(8, 457)]
    ln = lambda i: s[i]
    i = 0
    ZA, AWR, LIS, LISO, NST, NSP = em.cont(ln(0))
    i = 1
    n1 = em.cont(ln(i))[4]
    i += 1 + (n1 + 5) // 6
    n1 = em.cont(ln(i))[4]
    i += 1 + (n1 + 5) // 6                       # decay modes list
    out = []
    for _ in range(int(NSP)):
        if i >= len(s):
            break
        c = em.cont(ln(i))
        styp, nc, ner = c[1], c[4], c[5]
        i += 1 + (nc + 5) // 6
        lcon = c[2]
        for _k in range(int(ner)):
            h = em.cont(ln(i))
            nt = h[4]
            er = em.f(ln(i)[0:11])
            row = [em.f(ln(i + 1)[11 * k:11 * k + 11]) for k in range(6)]
            i += 1 + (nt + 5) // 6
            if int(round(styp)) == 0:
                out.append((er / 1e3, row[2]))
        if lcon in (1, 2):
            raise RuntimeError('continuous spectrum block not handled')
        if int(round(styp)) == 0:
            break
    return out


_L = {}


def line_table():
    """arrays: E_keV, I (photons per decay of the activity isotope), iso index (into ISO_ORDER), label."""
    if 'lt' in _L:
        return _L['lt']
    dec, _, _ = INV.load_nuclear()
    E, I, K, lab = [], [], [], []
    src = list(LINE_SRC)
    if USE_SHORT:
        for n in SL.SELECTED:
            src.append((n, os.path.basename(SL._files()[SL._key_of(n)]), n, None))
    for label, fn, iso, par in src:
        if fn is None:
            continue
        br = 1.0
        if par is not None:
            br = INV.branch(dec, par[0], 1, par[1])
        for e, ri in read_gamma_lines(os.path.join(DECAY_DIR, fn)):
            if e >= E_LO and e <= EMAX and ri * br >= RI_MIN:
                E.append(e); I.append(ri * br); K.append(ISO_ORDER.index(iso)); lab.append(label)
    _L['lt'] = (np.array(E), np.array(I), np.array(K), lab)
    return _L['lt']


_RESP = {}
BS_USED = R.BS_FRAC       # backscatter-bump weight (T1.2 placeholder, UNSOURCED); main() sweeps it as a sensitivity


def line_resp(det):
    """per-line response matrix [n_lines, 256] (counts per photon entering crystal face on axis), and R dict."""
    if det not in _RESP:
        E, I, K, lab = line_table()
        r = R.response(det)
        fc, dw = R._fine_grid(EDGES, 8)
        Gm = R._gmat(det, EDGES, fc)
        M = np.zeros((len(E), NB))
        pk = np.zeros((len(E), NB))
        for j, e in enumerate(E):
            row = R.line_row(det, e, EDGES, bs_frac=BS_USED, G=Gm, fc=fc, dw=dw)
            M[j] = row['total']
            pk[j] = row['peak']
        _RESP[det] = dict(M=M, peak=pk, tau=r['tau'])
    return _RESP[det]


# ---- geometry ----------------------------------------------------------------------------------------------
# A discharged pebble is of order 1e12 Bq (Zr-95 / Nb-95 dominate), so a bare detector would be saturated at any practical distance
# (computed: dead time above 90 percent at 30 m). The BUMS uses a collimator (INET slides, sources_for_T1_3.md) whose dimensions are
# NOT in the retrieved document. ASSUMPTION: the collimated geometry is summarised by one number, the fraction OMEGA of the 4 pi
# emission that reaches the detector face, chosen per detector by a stated dead-time rule (choose_omega). No pebble self-attenuation.
OMEGA = {'nai': None, 'hpge': None}
DEADTIME_RULE = 0.20      # ASSUMPTION (not sourced): dead-time fraction at the worst corner of the grid (B = 200 GWd/tHM, 6 h cooling)


def equiv_aperture_radius_cm(omega, d_cm=100.0):
    """radius of a disk aperture, on axis at d_cm from a point source, that gives solid-angle fraction omega (illustration only)."""
    return float(d_cm * np.sqrt(1.0 / (1.0 - 2.0 * omega) ** 2 - 1.0))


# ---- background ---------------------------------------------------------------------------------------------
# Ambient HPGe background lines, unshielded, counts per day, Thakur et al., arXiv:2308.11725, Table 5 ("Without Shield (X)"), 33 percent coaxial HPGe.
BG_TABLE5 = {238.6: 37812, 295.3: 16937, 351.9: 31365, 511.0: 14956, 583.2: 21159, 609.3: 32746, 661.7: 858, 806.4: 1084,
             835.6: 1356, 911.2: 16609, 1120.3: 9411, 1173.2: 654, 1332.5: 464, 1460.8: 61137, 1764.5: 8916, 2614.5: 19101}
BG_HPGE_VOL_CM3 = 120.0     # same paper: "active volume of about 120 cm3" for the 33 percent detector
BG_HPGE_CPS = sum(BG_TABLE5.values()) / 86400.0   # sum of tabulated peak rates, cps (peak counts only; no continuum, lines above 2 MeV dropped in the spectrum)


def bg_shape(det):
    """normalised ambient spectrum shape [256] from Table 5 lines broadened with the T1.2 FWHM; lines > 2 MeV dropped."""
    from scipy.special import ndtr
    sh = np.zeros(NB)
    for e, c in BG_TABLE5.items():
        if e >= EMAX:
            continue
        sg = float(R.fwhm(det, e)) / R.FWHM_PER_SIGMA
        sh += c * (ndtr((EDGES[1:] - e) / sg) - ndtr((EDGES[:-1] - e) / sg))
    return sh / sh.sum()


def default_background_cps(det):
    """HPGe: tabulated sum (cps). NaI: ASSUMPTION scaled by crystal volume ratio (NaI 3x3 in vs 120 cm3); no cited NaI figure."""
    if det == 'hpge':
        return BG_HPGE_CPS
    return BG_HPGE_CPS * R.crystal('nai')['V'] / BG_HPGE_VOL_CM3


# ---- core ---------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=20000)
def _act(burnup, cooling_h):
    a = [INV.activity(burnup, cooling_h, k) for k in ISO_T11]
    a += list(SL.activities(burnup, cooling_h)) if USE_SHORT else [0.0] * len(SL.SELECTED)
    return np.array(a)


def activities(burnup, cooling_h):
    return _act(float(burnup), float(cooling_h))


def expected_rates(burnup, cooling_h, sensitivity, det, omega=None):
    """(cps per bin from the pebble before dead time [256], n_true interaction rate [1/s], photopeak-only cps per bin [256])."""
    if omega is None:
        init_omega()
        omega = OMEGA[det]
    E, I, K, lab = line_table()
    rr = line_resp(det)
    A = activities(burnup, cooling_h) * HM_G * sensitivity * omega     # Bq reaching the detector face
    w = A[K] * I
    return w @ rr['M'], float((w * rr['M'].sum(1)).sum()), w @ rr['peak']


def gen_spectra(burnup, cooling_h, sensitivity, background_cps, count_s, detector, rng=None, omega=None, return_info=False):
    """256-bin Poisson counts (int64), 0-2 MeV. burnup GWd/tHM, cooling_h hours, sensitivity dimensionless per-pebble factor,
    background_cps total ambient background rate (cps, spectral shape from Table 5), count_s real (clock) time in s."""
    rng = np.random.default_rng() if rng is None else rng
    rate, n_true, pk = expected_rates(burnup, cooling_h, sensitivity, detector, omega)
    tau = line_resp(detector)['tau']
    n_all = n_true + background_cps
    live = 1.0 / (1.0 + n_all * tau)
    mu = count_s * live * (rate + background_cps * bg_shape(detector))
    c = rng.poisson(mu).astype(np.int64)
    if return_info:
        return c, dict(mu=mu, live=live, n_true=n_all, dead_frac=1 - live, peak_mu=count_s * live * pk)
    return c


def true_cs137_peak(burnup, cooling_h, sensitivity, background_cps, count_s, det, omega=None):
    """expected photopeak counts of the 661.657 keV line (all bins), after dead time."""
    if omega is None:
        init_omega()
        omega = OMEGA[det]
    E, I, K, lab = line_table()
    rr = line_resp(det)
    _, n_true, _ = expected_rates(burnup, cooling_h, sensitivity, det, omega)
    live = 1.0 / (1.0 + (n_true + background_cps) * rr['tau'])
    A = activities(burnup, cooling_h) * HM_G * sensitivity * omega
    m = np.array([l == 'Ba137m' for l in lab])
    return float(count_s * live * ((A[K] * I)[m, None] * rr['peak'][m]).sum())


def choose_omega_deadtime(det, b_worst=200.0, cool_worst=6.0, rule=DEADTIME_RULE):
    """ATTEMPT-1 rule (unsourced, kept only for the sweep): OMEGA at which the dead-time fraction equals `rule` at the grid corner."""
    lo, hi = 1e-12, 1e-2
    tau = line_resp(det)['tau']
    for _ in range(60):
        mid = np.sqrt(lo * hi)
        _, n, _ = expected_rates(b_worst, cool_worst, 1.0, det, mid)
        n += default_background_cps(det)
        if n * tau / (1 + n * tau) > rule:
            hi = mid
        else:
            lo = mid
    return float(np.sqrt(lo * hi))


# ATTEMPT 2 geometry (pre-registered in sources_T1_3.md): a cited count-rate operating point instead of a dead-time rule.
# G1: measured (throughput) rate 15 kcps (Nabielek 2020 figure caption, search extract) at the reference pebble (9.2 FIMA percent, 55 h).
RATE_MEAS_CPS = 15000.0
RATE_INC_INET_CPS = 30000.0      # Yan et al. (arXiv:1305.0903) typical incident rate for a deep-burnup element


def rate_of(det, b, cool, omega, kind):
    """total rate at the detector (incl. ambient background): 'incident' = n, 'measured' = n/(1+n tau)."""
    tau = line_resp(det)['tau']
    _, n, _ = expected_rates(b, cool, 1.0, det, omega)
    n += default_background_cps(det)
    return n if kind == 'incident' else n / (1.0 + n * tau)


def choose_omega(det, b=None, cool=55.0, target=RATE_MEAS_CPS, kind='measured'):
    """OMEGA at which the total rate of `kind` equals `target` for the pebble (b GWd/tHM, cool h); default b = 9.2 FIMA percent."""
    b = fima_to_gwd(9.2) if b is None else b
    lo, hi = 1e-13, 1e-2
    for _ in range(70):
        mid = np.sqrt(lo * hi)
        if rate_of(det, b, cool, mid, kind) > target:
            hi = mid
        else:
            lo = mid
    return float(np.sqrt(lo * hi))


def choose_omega_csrate(det, b, cool, cs_cps, count_s):
    """OMEGA at which the expected Cs-137 662 keV photopeak rate (per real second, after dead time) equals cs_cps."""
    lo, hi = 1e-13, 1e-2
    for _ in range(70):
        mid = np.sqrt(lo * hi)
        if true_cs137_peak(b, cool, 1.0, default_background_cps(det), count_s, det, mid) / count_s > cs_cps:
            hi = mid
        else:
            lo = mid
    return float(np.sqrt(lo * hi))


def fima_to_gwd(fima_pct):
    """burnup in GWd/tHM for a FIMA percent: 1 fission per initial heavy-metal atom = 1 FIMA; energy per fission Q(U-235) from ENDF/B-VIII.0
    (T1.1 logs/T1.1/model_info.json, neutrino excluded); mean atomic mass of the 8.6 percent enriched heavy metal."""
    q = json.load(open(os.path.join(ROOT, 'logs', 'T1.1', 'model_info.json')))['Q_MeV']['U235'] * 1e6 * 1.602176634e-19  # J
    m = 1.0 / (INV.ENRICH / 235.0439 + (1 - INV.ENRICH) / 238.0508)
    return fima_pct / 100.0 * INV.NAV / m * q / INV.GWD_J_PER_G


def init_omega():
    for d in ('nai', 'hpge'):
        if OMEGA[d] is None:
            OMEGA[d] = float('%.4g' % choose_omega(d))
    return dict(OMEGA)


# ======================================= toy set + acceptance =======================================================
V2 = os.path.join(os.path.dirname(ROOT), 'pebble_twin', 'yade_demo', 'runs_scaled', 'features_v2.h5')
N_ROWS = 10000
COUNT_S = 20.0
SIG_SENS = 0.08
COOL_RANGE = (6.0, 72.0)
SEED = 1303
NABIELEK_PCT, NABIELEK_FACTOR = 6.5, 1.5
FIMA_NABIELEK, T_NAB, COOL_NAB = 9.2, 10.0, 55.0


def estimator(det):
    """HPGe: side-band net photopeak (peaks.net_peak). NaI: the side-band estimator is unusable (bias, see report), so the
    Poisson-weighted template fit (peaks.net_fit_cs137) is the NaI estimator."""
    from measurement import peaks as P
    if det == 'hpge':
        return lambda c, cool: P.net_peak(c, 'hpge', P.LINES['cs137_662'])
    return lambda c, cool: P.net_fit_cs137(c, 'nai', cool)


def rsd_at(det, b, cool, count_s, ndraw, seed, omega=None, sens=1.0):
    from measurement import peaks as P
    rng = np.random.default_rng(seed)
    bg = default_background_cps(det)
    info = None
    cs = np.empty((ndraw, NB), np.int64)
    for i in range(ndraw):
        cs[i], info = gen_spectra(b, cool, sens, bg, count_s, det, rng=rng, omega=omega, return_info=True)
    truth = true_cs137_peak(b, cool, sens, bg, count_s, det, omega)
    est = estimator(det)(cs, cool)
    sb = P.net_peak(cs, det, P.LINES['cs137_662'])
    tm = P.net_fit_cs137(cs, det, cool)
    return dict(rsd_pct=float(est.std() / est.mean() * 100), mean_net=float(est.mean()), true_peak=truth,
                bias_pct=float((est.mean() / truth - 1) * 100), rsd_vs_true_pct=float(est.std() / truth * 100),
                rsd_sideband_pct=float(sb.std() / abs(sb.mean()) * 100), mean_sideband=float(sb.mean()),
                bias_sideband_pct=float((sb.mean() / truth - 1) * 100), rsd_sideband_vs_true_pct=float(sb.std() / truth * 100),
                rsd_template_pct=float(tm.std() / abs(tm.mean()) * 100), mean_template=float(tm.mean()),
                bias_template_pct=float((tm.mean() / truth - 1) * 100), rsd_template_vs_true_pct=float(tm.std() / truth * 100),
                dead_frac=float(info['dead_frac']), n_true_cps=float(info['n_true']), ndraw=int(ndraw))


# ---- REWORK 3: grid-aware responses (256 = production grid; 4096 = informational study) --------------------------------
_RESPN = {}


def line_resp_nb(det, nb=NB):
    """like line_resp on an nb-bin 0-2 MeV grid (nb != 256 uses 2 sub-cells per bin to bound memory; informational only)."""
    if nb == NB:
        return line_resp(det)
    k = (det, nb, BS_USED)
    if k not in _RESPN:
        E, I, K, lab = line_table()
        edges = np.linspace(0.0, EMAX, nb + 1)
        fc, dw = R._fine_grid(edges, 2)
        Gm = R._gmat(det, edges, fc)
        M = np.zeros((len(E), nb))
        pk = np.zeros((len(E), nb))
        for j, e in enumerate(E):
            row = R.line_row(det, e, edges, bs_frac=BS_USED, G=Gm, fc=fc, dw=dw)
            M[j] = row['total']
            pk[j] = row['peak']
        _RESPN[k] = dict(M=M, peak=pk, tau=line_resp(det)['tau'])
    return _RESPN[k]


def bg_shape_nb(det, nb=NB):
    from scipy.special import ndtr
    edges = np.linspace(0.0, EMAX, nb + 1)
    sh = np.zeros(nb)
    for e, c in BG_TABLE5.items():
        if e >= EMAX:
            continue
        sg = float(R.fwhm(det, e)) / R.FWHM_PER_SIGMA
        sh += c * (ndtr((edges[1:] - e) / sg) - ndtr((edges[:-1] - e) / sg))
    return sh / sh.sum()


def gen_spectra_nb(burnup, cooling_h, sensitivity, background_cps, count_s, det, nb, rng, omega=None):
    """Poisson spectrum on an nb-bin grid; dead time from the production (256-bin) interaction rate."""
    if omega is None:
        init_omega()
        omega = OMEGA[det]
    E, I, K, lab = line_table()
    rr = line_resp_nb(det, nb)
    A = activities(burnup, cooling_h) * HM_G * sensitivity * omega
    w = A[K] * I
    _, n_true, _ = expected_rates(burnup, cooling_h, sensitivity, det, omega)
    live = 1.0 / (1.0 + (n_true + background_cps) * rr['tau'])
    mu = count_s * live * (w @ rr['M'] + background_cps * bg_shape_nb(det, nb))
    return rng.poisson(mu).astype(np.int64)


def rsd_ml(det, b, cool, count_s, ndraw, seed, omega=None, nb=NB, sens=1.0, iters=None):
    """REWORK 3 primary estimator (peaks.ml_cs137). rsd_pct = SD/mean of the fitted net Cs-137 counts over Poisson draws; bias vs the true photopeak."""
    from measurement import peaks as P
    rng = np.random.default_rng(seed)
    bg = default_background_cps(det)
    if omega is None:
        init_omega()
        omega = OMEGA[det]
    cs = np.array([gen_spectra_nb(b, cool, sens, bg, count_s, det, nb, rng, omega) for _ in range(ndraw)])
    truth = true_cs137_peak(b, cool, sens, bg, count_s, det, omega)
    est = P.ml_cs137(cs, det, cool, nb=nb, iters=iters)
    return dict(rsd_pct=float(est.std() / est.mean() * 100), mean_net=float(est.mean()), sd_net=float(est.std()), true_peak=truth,
                bias_pct=float((est.mean() / truth - 1) * 100), rsd_vs_true_pct=float(est.std() / truth * 100), n_bins=int(nb), ndraw=int(ndraw))


def load_labels():
    import h5py
    with h5py.File(V2, 'r') as h:
        d = {k: h[k][()] for k in ('y', 'run_id', 'pebble', 'pass_index', 'mu', 'seed', 'discharge_index')}
    m = lambda a, b: np.isclose(d['mu'], a) & (d['seed'] == b)
    train = m(0.2, 1) | m(0.2, 2) | m(0.4, 1) | m(0.4, 2)    # same definition as pebble_twin ml/amortized.py split_masks
    return d, train


def build_toy(path):
    import h5py
    from measurement import peaks as P
    init_omega()
    d, train = load_labels()
    ok = train & (d['y'] >= 1.0) & (d['y'] <= 200.0)       # T1.1 table valid for 1 <= B <= 200 GWd/tHM
    idx_all = np.where(ok)[0]
    rng = np.random.default_rng(SEED)
    idx = np.sort(rng.choice(idx_all, N_ROWS, replace=False))
    key = d['run_id'][idx].astype(np.int64) * 100000 + d['pebble'][idx]
    uk = np.unique(key)
    sens_u = np.exp(rng.normal(0.0, SIG_SENS, len(uk)))       # lognormal, median 1, one value per (run, pebble)
    sens = sens_u[np.searchsorted(uk, key)]
    cool = rng.uniform(*COOL_RANGE, N_ROWS)
    b = d['y'][idx]
    out = dict(burnup_true=b, pebble_id=d['pebble'][idx], run_id=d['run_id'][idx], pass_index=d['pass_index'][idx], mu=d['mu'][idx],
               v2_seed=d['seed'][idx], discharge_index=d['discharge_index'][idx], cooling_h=cool, sensitivity_true=sens,
               count_s=np.full(N_ROWS, COUNT_S))
    stats = {}
    for det in ('hpge', 'nai'):
        bg = default_background_cps(det)
        cs = np.empty((N_ROWS, NB), np.int32)
        live = np.empty(N_ROWS)
        tp = np.empty(N_ROWS)
        for i in range(N_ROWS):
            c, info = gen_spectra(b[i], cool[i], sens[i], bg, COUNT_S, det, rng=rng, return_info=True)
            cs[i] = c
            live[i] = info['live']
            tp[i] = true_cs137_peak(b[i], cool[i], sens[i], bg, COUNT_S, det)
        out['counts_' + det] = cs
        out['background_cps_' + det] = np.full(N_ROWS, bg)
        out['live_fraction_' + det] = live
        out['true_cs137_peak_' + det] = tp
        nets = P.net_all(cs, det)
        for k, v in nets.items():
            out['net_%s_%s' % (k, det)] = v
        out['net_cs137_fit_' + det] = np.array([P.net_fit_cs137(cs[i], det, cool[i]) for i in range(N_ROWS)])
        stats[det] = dict(dead_frac_mean=float(1 - live.mean()), dead_frac_max=float(1 - live.min()), dead_frac_min=float(1 - live.max()),
                          counts_total_median=float(np.median(cs.sum(1))))
    with h5py.File(path, 'w') as h:
        for k, v in out.items():
            h.create_dataset(k, data=v, compression='gzip' if v.ndim > 1 else None)
        h.attrs['detectors'] = 'hpge,nai (columns *_hpge, *_nai; one pebble row measured by both)'
        h.attrs['bins'] = '256 bins, 0-2000 keV'
        h.attrs['labels_from'] = ('pebble_twin/yade_demo/runs_scaled/features_v2.h5, training split (mu 0.2 seeds 1,2 and mu 0.4 seeds 1,2), '
                                  '1<=y<=200 GWd/tHM')
        h.attrs['pebble_key'] = '(run_id, pebble_id); pebble ids repeat across runs'
        h.attrs['omega_hpge'] = OMEGA['hpge']
        h.attrs['omega_nai'] = OMEGA['nai']
        h.attrs['seed'] = SEED
    for det in ('hpge', 'nai'):
        est = out['net_cs137_662_hpge'] if det == 'hpge' else out['net_cs137_fit_nai']
        tp = out['true_cs137_peak_' + det]
        r = (est - tp) / tp
        q = np.quantile(b, [0, 0.25, 0.5, 0.75, 1.0])
        bins = []
        for i in range(4):
            mk = (b >= q[i]) & (b <= q[i + 1])
            bins.append(dict(b_lo=float(q[i]), b_hi=float(q[i + 1]), resid_sd_pct=float(r[mk].std() * 100),
                             resid_mean_pct=float(r[mk].mean() * 100), median_true_peak=float(np.median(tp[mk]))))
        stats[det].update(resid_by_burnup_quartile=bins, frac_net_nonpositive=float((est <= 0).mean()))
    rn = (out['net_cs137_662_nai'] - out['true_cs137_peak_nai']) / out['true_cs137_peak_nai']
    stats['nai'].update(sideband_bias_mean_pct=float(rn.mean() * 100), sideband_bias_median_pct=float(np.median(rn) * 100))
    stats['n_rows'] = N_ROWS
    stats['excluded_outside_inventory'] = int((train & ~((d['y'] >= 1.0) & (d['y'] <= 200.0))).sum())
    stats['train_rows_total'] = int(train.sum())
    stats['train_rows_used_pool'] = int(ok.sum())
    stats['unique_pebbles_runs'] = int(len(uk))
    stats['burnup_min'] = float(b.min())
    stats['burnup_max'] = float(b.max())
    stats['burnup_median'] = float(np.median(b))
    stats['cooling_min'] = float(cool.min())
    stats['cooling_max'] = float(cool.max())
    stats['sens_sd_log'] = float(np.log(sens_u).std())
    return stats


def acceptance(ndraw=3000):
    init_omega()
    b92 = fima_to_gwd(FIMA_NABIELEK)
    lo, hi = NABIELEK_PCT / NABIELEK_FACTOR, NABIELEK_PCT * NABIELEK_FACTOR
    J = dict(burnup_9p2_fima_gwd=b92, band_lo_pct=lo, band_hi_pct=hi, nabielek_pct=NABIELEK_PCT, factor=NABIELEK_FACTOR)
    p1 = {}
    for det in ('hpge', 'nai'):
        r = rsd_at(det, b92, COOL_NAB, T_NAB, ndraw, 7, None)
        r['pass_two_sided'] = bool(lo <= r['rsd_pct'] <= hi)
        r['pass_one_sided_le_hi'] = bool(r['rsd_pct'] <= hi)
        r['ratio_to_nabielek'] = r['rsd_pct'] / NABIELEK_PCT
        p1[det] = r
    J['part1'] = p1
    return J


def short_lived_info():
    """added nuclides and their share of the reference (9.2 FIMA percent, 55 h) spectrum, per detector."""
    b = fima_to_gwd(FIMA_NABIELEK)
    init_omega()
    E, I, K, lab = line_table()
    lab = np.array(lab)
    A = activities(b, COOL_NAB)
    out = dict(criterion='sources_T1_3.md Z1', n_added=len(SL.SELECTED), selected=list(SL.SELECTED), irradiation_model='sources_T1_3.md Z2 (approximation)')
    ref = A[0] * 0.0
    for det in ('hpge', 'nai'):
        rr = line_resp(det)
        w = A[K] * I * OMEGA[det]
        new = np.isin(lab, SL.SELECTED)
        tot_int = float((w * rr['M'].sum(1)).sum())
        sh = {}
        i662 = int(661.657 // BINW)
        cen = CEN
        reg = (cen >= 600) & (cen <= 720)
        spec = w @ rr['M']
        for n in SL.SELECTED:
            m = lab == n
            if m.any():
                s = (w[m, None] * rr['M'][m]).sum(0)
                sh[n] = dict(activity_bq_per_ghm=float(A[ISO_ORDER.index(n)]), interaction_share=float((w[m] * rr['M'][m].sum(1)).sum() / tot_int),
                             share_600_720keV=float(s[reg].sum() / spec[reg].sum()), share_bin_662=float(s[i662] / spec[i662]),
                             n_lines=int(m.sum()))
        out[det] = dict(interaction_share_added=float((w[new] * rr['M'][new].sum(1)).sum() / tot_int),
                        share_600_720keV_added=float((w[new, None] * rr['M'][new]).sum(0)[reg].sum() / spec[reg].sum()),
                        share_bin_662_added=float((w[new, None] * rr['M'][new]).sum(0)[i662] / spec[i662]),
                        share_bin_662_photopeak_added=float((w[new] * rr['peak'][new][:, i662]).sum() / (w * rr['peak'][:, i662]).sum()),
                        cs137_peak_cps=float((w[lab == 'Ba137m'] * rr['peak'][lab == 'Ba137m'].sum(1)).sum()), per_nuclide=sh)
        out[det]['bin662_keV'] = [float(EDGES[i662]), float(EDGES[i662 + 1])]
    out['screen_rows'] = json.load(open(os.path.join(ROOT, 'logs', 'T1.3', 'screen_9p2_55h.json')))
    return out


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import time
    global BS_USED
    from measurement import peaks as P
    t0 = time.time()
    om = init_omega()
    J = dict(task='T1.3', scale='toy', attempt=3)
    jp = os.path.join(ROOT, 'results', 'T1.3.json')
    if os.path.exists(jp):
        old = json.load(open(jp))
        sup = old.pop('superseded_attempts', {}) if isinstance(old.get('superseded_attempts', {}), dict) else {}
        if old.get('attempt', 2) == 2:
            sup['attempt2_seven_isotopes'] = old
        J['superseded_attempts'] = sup
    J['short_lived'] = short_lived_info()
    J['geometry'] = dict(omega=om, equiv_aperture_radius_cm_at_100cm={k: equiv_aperture_radius_cm(v) for k, v in om.items()},
                         rule='G1: measured total rate 15 kcps (Nabielek 2020 caption, search extract) at 9.2 FIMA percent, 55 h',
                         rate_meas_cps=RATE_MEAS_CPS, distance_collimator_sourced=False,
                         tau_us={k: line_resp(k)['tau'] * 1e6 for k in om}, hm_g_per_pebble=HM_G)
    J['background'] = dict(hpge_cps=BG_HPGE_CPS, nai_cps=default_background_cps('nai'), hpge_active_volume_cm3=BG_HPGE_VOL_CM3,
                           nai_crystal_volume_cm3=R.crystal('nai')['V'], table5_lines=len(BG_TABLE5))
    E, I, K, lab = line_table()
    J['lines'] = dict(n_lines=int(len(E)), ri_min=RI_MIN, e_lo_keV=E_LO, cs137_line_keV=float(E[np.argmin(abs(E - 661.657))]),
                      cs137_line_photons_per_cs137_decay=float(I[np.argmin(abs(E - 661.657))]),
                      by_nuclide={n: int(sum(1 for x in lab if x == n)) for n in sorted(set(lab))})
    J['fima'] = dict(gwd_per_pct_fima=fima_to_gwd(1.0), b_9p2=fima_to_gwd(9.2),
                     q_u235_mev=json.load(open(os.path.join(ROOT, 'logs', 'T1.1', 'model_info.json')))['Q_MeV']['U235'])
    A = acceptance()
    J.update({k: v for k, v in A.items() if k != 'part1'})
    J['part1'] = A['part1']
    b92 = A['burnup_9p2_fima_gwd']
    var = {}
    for name, kw in (('G1c_15kcps_measured_at_grid_corner', dict(b=200.0, cool=6.0, target=RATE_MEAS_CPS, kind='measured')),
                     ('G2_30kcps_incident_at_reference', dict(target=RATE_INC_INET_CPS, kind='incident'))):
        row = {}
        for det in ('hpge', 'nai'):
            o = float('%.4g' % choose_omega(det, **kw))
            r = rsd_at(det, b92, COOL_NAB, T_NAB, 800, 21, o)
            row[det] = dict(omega=o, rsd_pct=r['rsd_pct'], dead_frac=r['dead_frac'], in_band=bool(A['band_lo_pct'] <= r['rsd_pct'] <= A['band_hi_pct']))
        var[name] = row
    J['part1_geometry_variants'] = var
    bs = {}
    for v in (0.0, R.BS_FRAC, 0.2):
        BS_USED = v
        _RESP.clear()
        P._T.clear()
        e = {det: rsd_at(det, b92, COOL_NAB, T_NAB, 800, 13, OMEGA[det]) for det in ('hpge', 'nai')}
        bs[str(v)] = dict(hpge_rsd_pct=e['hpge']['rsd_pct'], nai_rsd_pct=e['nai']['rsd_pct'], nai_bias_pct=e['nai']['bias_pct'])
    BS_USED = R.BS_FRAC
    _RESP.clear()
    P._T.clear()
    J['sweep_bs_frac'] = bs
    grid = {}
    for cool in (6.0, 24.0, 55.0, 72.0):
        g = {}
        for det in ('hpge', 'nai'):
            r = rsd_at(det, b92, cool, COUNT_S, 800, 17, None)
            g[det] = {k: r[k] for k in ('rsd_pct', 'dead_frac', 'mean_net', 'bias_pct')}
        grid[str(int(cool))] = g
    J['part2_grid_20s'] = grid
    # Part 2 (INET / Tsinghua conditions, Yan et al. arXiv:1305.0903): HPGe, 30 kcps incident (deep burnup), 25 s real time
    o2 = float('%.4g' % choose_omega('hpge', target=RATE_INC_INET_CPS, kind='incident'))
    r2 = rsd_at('hpge', b92, COOL_NAB, 25.0, 3000, 31, o2)
    o2b = float('%.4g' % choose_omega_csrate('hpge', b92, COOL_NAB, 130.0, 25.0))
    r2b = rsd_at('hpge', b92, COOL_NAB, 25.0, 3000, 32, o2b)
    J['part2'] = dict(
        inet_conditions_sourced=True, source='Yan, Zhang, Zhang, Xiao (Tsinghua), Chin. Phys. C 33 (2009), arXiv:1305.0903, Sec. 3 and Table 1',
        threshold_pct=3.0, conditions='HPGe, incident 30 kcps, deep burnup pebble (9.2 FIMA percent, 55 h), 25 s real time',
        P2_primary=dict(omega=o2, rsd_pct=r2['rsd_pct'], bias_pct=r2['bias_pct'], dead_frac=r2['dead_frac'], true_peak=r2['true_peak'],
                        peak_cps=r2['true_peak'] / 25.0, passed=bool(r2['rsd_pct'] < 3.0)),
        P2b_cs137_130cps=dict(omega=o2b, rsd_pct=r2b['rsd_pct'], bias_pct=r2b['bias_pct'], dead_frac=r2b['dead_frac'],
                              incident_cps=r2b['n_true_cps'], passed=bool(r2b['rsd_pct'] < 3.0)),
        reference_experiment_rsd_pct=2.8,
        caveat='experiment used a Co-60 point-source background; authors expect some deterioration with a real pebble spectrum; our model has pebble lines + Table-5 ambient only',
        passed=bool(r2['rsd_pct'] < 3.0), status='sourced; criterion on simulated RSD < 3 percent')
    J['toy_set'] = build_toy(os.path.join(HERE, 'spectra_toy.h5'))
    p1_two = all(J['part1'][d]['pass_two_sided'] for d in ('hpge', 'nai'))
    J['acceptance'] = dict(
        passed=bool(p1_two and J['part2']['passed']), part1_passed_two_sided_both_detectors=bool(p1_two),
        part1_passed_one_sided_both=bool(all(J['part1'][d]['pass_one_sided_le_hi'] for d in ('hpge', 'nai'))),
        part1_hpge_passed=J['part1']['hpge']['pass_two_sided'], part1_nai_passed=J['part1']['nai']['pass_two_sided'],
        part2_passed=J['part2']['passed'], part2_status=J['part2']['status'],
        part1_target=('Nabielek, Liu, Liu, Nucl. Eng. Des. (July 2020), 1 sigma relative statistical uncertainty 6.5 percent '
                      'at 9.2 FIMA percent, 10 s, 55 h'),
        part1_target_status='abstract read via INIS record page; body, detector, distance and collimator not accessible (HTTP 403); geometry from cited count-rate operating point (G1)',
        part1_interpretation='pass if computed relative SD of the net Cs-137 662 keV photopeak lies within [6.5/1.5, 6.5*1.5] percent')
    J['runtime_s'] = time.time() - t0
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    json.dump(J, open(os.path.join(ROOT, 'results', 'T1.3.json'), 'w'), indent=1)
    os.makedirs(os.path.join(HERE, 'figs'), exist_ok=True)
    fig, ax = plt.subplots(2, 1, figsize=(9, 7.5), sharex=True)
    col = {'hpge': '#D55E00', 'nai': '#0072B2'}
    rng = np.random.default_rng(5)
    for a, det, nm in zip(ax, ('hpge', 'nai'), ('HPGe (44 percent coaxial model)', 'NaI(Tl) 3x3 in')):
        c = gen_spectra(b92, COOL_NAB, 1.0, default_background_cps(det), T_NAB, det, rng=rng)
        a.step(CEN, np.maximum(c, 0.5), where='mid', color=col[det], lw=1.0)
        a.set_yscale('log')
        a.set_ylabel('counts per 7.8 keV bin (10 s)')
        a.set_title('%s, 9.2 %% FIMA (%.1f GWd/tHM), 55 h cooling, one Poisson draw' % (nm, b92), fontsize=10)
        top = a.get_ylim()[1]
        for e, t in ((604.7, 'Cs-134 605'), (661.7, 'Cs-137 662'), (795.9, 'Cs-134 796'), (765.8, 'Nb-95 766'), (1274.4, 'Eu-154 1274')):
            a.axvline(e, color='0.6', lw=0.5, ls=':')
            a.text(e, top, t, rotation=90, va='top', ha='right', fontsize=7)
    ax[1].set_xlabel('energy (keV)')
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'figs', 'T1_3_spectra.png'), dpi=140)
    print(json.dumps(J['acceptance'], indent=1))
    print(json.dumps(J['part1'], indent=1))
    print(J['runtime_s'])


def main_rework3():
    """REWORK 3: re-evaluate parts 1 and 2 with the pre-registered ML estimator (sources_T1_3.md E1-E5); add h5 columns; informational 4096-bin study.
    Does not regenerate the stored spectra (same counts, same seeds)."""
    import copy
    import time
    import h5py
    from measurement import peaks as P
    t0 = time.time()
    jp = os.path.join(ROOT, 'results', 'T1.3.json')
    J = json.load(open(jp))
    init_omega()
    sup = J.setdefault('superseded_attempts', {})
    K3 = 'attempt3_sideband_hpge_template_nai_45_shortlived'
    if K3 not in sup:
        sup[K3] = {k: copy.deepcopy(J[k]) for k in ('attempt', 'part1', 'part2', 'acceptance', 'toy_set')}
    b92 = fima_to_gwd(FIMA_NABIELEK)
    lo, hi = NABIELEK_PCT / NABIELEK_FACTOR, NABIELEK_PCT * NABIELEK_FACTOR
    est = dict(name='peaks.ml_cs137', window_keV=list(P.ML_WIN), iterations=P.ML_ITERS, ref_burnup_gwd=P.REF_B, n_components=10,
               groups=P.ML_GROUPS, preregistered='sources_T1_3.md REWORK 3 E1-E5')
    p1 = {}
    for det in ('hpge', 'nai'):
        r = rsd_ml(det, b92, COOL_NAB, T_NAB, 3000, 7)
        old = sup[K3]['part1'][det]
        r.update(pass_two_sided=bool(lo <= r['rsd_pct'] <= hi), pass_one_sided_le_hi=bool(r['rsd_pct'] <= hi), ratio_to_nabielek=r['rsd_pct'] / NABIELEK_PCT,
                 dead_frac=old['dead_frac'], n_true_cps=old['n_true_cps'])
        p1[det] = r
    conv = {}
    for det in ('hpge', 'nai'):
        a = rsd_ml(det, b92, COOL_NAB, T_NAB, 300, 7)
        z = rsd_ml(det, b92, COOL_NAB, T_NAB, 300, 7, iters=12000)
        conv[det] = dict(rsd_3000=a['rsd_pct'], rsd_12000=z['rsd_pct'], bias_3000=a['bias_pct'], bias_12000=z['bias_pct'], ndraw=300)
    J['estimator'] = est
    J['estimator_convergence'] = conv
    J['part1'] = p1
    o2 = J['part2']['P2_primary']['omega']
    o2b = J['part2']['P2b_cs137_130cps']['omega']
    r2 = rsd_ml('hpge', b92, COOL_NAB, 25.0, 3000, 31, o2)
    r2b = rsd_ml('hpge', b92, COOL_NAB, 25.0, 3000, 32, o2b)
    p2 = J['part2']
    p2['P2_primary'].update(rsd_pct=r2['rsd_pct'], bias_pct=r2['bias_pct'], rsd_vs_true_pct=r2['rsd_vs_true_pct'], true_peak=r2['true_peak'],
                            passed=bool(r2['rsd_pct'] < 3.0), estimator='ml')
    p2['P2b_cs137_130cps'].update(rsd_pct=r2b['rsd_pct'], bias_pct=r2b['bias_pct'], passed=bool(r2b['rsd_pct'] < 3.0), estimator='ml')
    p2['passed'] = bool(r2['rsd_pct'] < 3.0)
    p2['caveat'] = p2['caveat'] + '; rework 3: estimator is the 10-component Poisson ML fit (peaks.ml_cs137)'
    J['part2_grid_20s'] = {str(int(c)): {det: {k: v for k, v in rsd_ml(det, b92, c, COUNT_S, 800, 17).items() if k in ('rsd_pct', 'mean_net', 'bias_pct')}
                                          for det in ('hpge', 'nai')} for c in (6.0, 24.0, 55.0, 72.0)}
    J['sensitivity_estimator_note'] = ('part1_geometry_variants and sweep_bs_frac were computed in attempt 3 with the superseded estimators (HPGe side-band, NaI template); '
                                       'they are kept as informational and are not acceptance numbers')
    t1 = time.time()
    f1 = rsd_ml('hpge', b92, COOL_NAB, T_NAB, 1000, 7, None, nb=4096)
    f2 = rsd_ml('hpge', b92, COOL_NAB, 25.0, 1000, 31, o2, nb=4096)
    J['info_4096_bins_hpge'] = dict(
        label='INFORMATIONAL ONLY, NOT ACCEPTANCE: same ML estimator, HPGe on a 4096-bin (0.488 keV) 0-2 MeV grid, to show the cost of the 256-bin constraint',
        part1=dict(f1, band_lo_pct=lo, band_hi_pct=hi, in_band=bool(lo <= f1['rsd_pct'] <= hi)),
        part2=dict(f2, threshold_pct=3.0, below_threshold=bool(f2['rsd_pct'] < 3.0)),
        rsd_256_part1_pct=p1['hpge']['rsd_pct'], rsd_256_part2_pct=r2['rsd_pct'], runtime_s=time.time() - t1,
        note='response built with 2 sub-cells per bin on the fine grid (256-bin production grid uses 8); geometry and dead time unchanged')
    hp = os.path.join(HERE, 'spectra_toy.h5')
    stats = {}
    with h5py.File(hp, 'a') as h:
        cool = h['cooling_h'][()]
        b = h['burnup_true'][()]
        for det in ('hpge', 'nai'):
            c = h['counts_' + det][()]
            n137, n134 = P.ml_cs137(c, det, cool, return_cs134=True)
            for nm, v in (('net_cs137_tmpl_', n137), ('net_cs134_tmpl_', n134)):
                if nm + det in h:
                    del h[nm + det]
                h.create_dataset(nm + det, data=v)
            tp = h['true_cs137_peak_' + det][()]
            r = (n137 - tp) / tp
            q = np.quantile(b, [0, 0.25, 0.5, 0.75, 1.0])
            qs = []
            for i in range(4):
                mk = (b >= q[i]) & (b <= q[i + 1])
                qs.append(dict(b_lo=float(q[i]), b_hi=float(q[i + 1]), resid_sd_pct=float(r[mk].std() * 100), resid_mean_pct=float(r[mk].mean() * 100)))
            stats[det] = dict(resid_sd_pct=float(r.std() * 100), resid_mean_pct=float(r.mean() * 100), resid_median_pct=float(np.median(r) * 100),
                              median_abs_resid_pct=float(np.median(np.abs(r)) * 100), resid_by_burnup_quartile=qs)
        h.attrs['tmpl_estimator'] = 'peaks.ml_cs137 (sources_T1_3.md REWORK 3), templates at REF_B=%.2f GWd/tHM and the logged cooling time' % P.REF_B
    J['toy_set']['tmpl_estimator_residuals'] = stats
    p1_two = all(p1[d]['pass_two_sided'] for d in ('hpge', 'nai'))
    J['acceptance'].update(
        passed=bool(p1_two and p2['passed']), part1_passed_two_sided_both_detectors=bool(p1_two),
        part1_passed_one_sided_both=bool(all(p1[d]['pass_one_sided_le_hi'] for d in ('hpge', 'nai'))),
        part1_hpge_passed=p1['hpge']['pass_two_sided'], part1_nai_passed=p1['nai']['pass_two_sided'], part2_passed=p2['passed'],
        estimator='multi-component Poisson ML (peaks.ml_cs137), same for both detectors and both parts')
    J['attempt'] = 4
    J['runtime_rework3_s'] = time.time() - t0
    json.dump(J, open(jp, 'w'), indent=1)
    print(json.dumps(J['acceptance'], indent=1))
    for d in ('hpge', 'nai'):
        print(d, {k: round(v, 3) if isinstance(v, float) else v for k, v in p1[d].items()})
    print('P2', r2['rsd_pct'], r2['bias_pct'], 'P2b', r2b['rsd_pct'])
    print('4096', f1['rsd_pct'], f1['bias_pct'], f2['rsd_pct'], f2['bias_pct'])
    print(json.dumps(conv), json.dumps(stats['hpge']['resid_sd_pct']), stats['nai']['resid_sd_pct'])


# ======================= REWORK 4: the paper setup and estimator (sources_T1_3.md F1-F8) =================================
TABLE1 = dict(nb97=77, cs137=103, ce143=12, i132=150, background=155)       # Nabielek 2018 Table 1 (extract)
T1_LINES = dict(nb97=('Nb97', 657.9), cs137=('Ba137m', 661.6), ce143=('Ce143', 664.6), i132=('I132', 667.7))


def mu_nb(burnup, cooling_h, sensitivity, background_cps, count_s, det, nb, omega):
    """expected counts per bin (after dead time), per-line emission weights, response dict, live fraction."""
    E, I, K, lab = line_table()
    rr = line_resp_nb(det, nb)
    A = activities(burnup, cooling_h) * HM_G * sensitivity * omega
    w = A[K] * I
    _, n_true, _ = expected_rates(burnup, cooling_h, sensitivity, det, omega)
    live = 1.0 / (1.0 + (n_true + background_cps) * rr['tau'])
    return count_s * live * (w @ rr['M'] + background_cps * bg_shape_nb(det, nb)), count_s * live * w, rr, live


def table1_comparison(nb=4096, det='hpge'):
    """independent validation F8: model expected counts at the paper setup vs Table 1 (nothing tuned)."""
    from measurement import peaks as P
    init_omega()
    b = fima_to_gwd(FIMA_NABIELEK)
    bg = default_background_cps(det)
    mu, w, rr, live = mu_nb(b, COOL_NAB, 1.0, bg, T_NAB, det, nb, OMEGA[det])
    E, I, K, lab = line_table()
    lab = np.array(lab)
    out, pk_sum = {}, 0.0
    for key, (nuc, e0) in T1_LINES.items():
        j = np.where((lab == nuc) & (abs(E - e0) < 0.3))[0]
        c = float((w[j] * rr['peak'][j].sum(1)).sum()) if len(j) else float('nan')
        out[key] = dict(model=c, paper=TABLE1[key], ratio=c / TABLE1[key], line_keV=[float(E[x]) for x in j])
        pk_sum += c if len(j) else 0.0
    edges = np.linspace(0.0, EMAX, nb + 1)
    cen = 0.5 * (edges[1:] + edges[:-1])
    m = (cen >= P.PAPER_WIN[0]) & (cen <= P.PAPER_WIN[1])
    tot = float(mu[m].sum())
    out['background'] = dict(model=tot - pk_sum, paper=TABLE1['background'], ratio=(tot - pk_sum) / TABLE1['background'], window_total_model=tot)
    out['live_fraction'] = float(live)
    out['omega'] = OMEGA[det]
    return out


def rsd_paper(det, b, cool, count_s, ndraw, seed, omega, nb, fwhm_est, sens=1.0):
    """F3/F4: Poisson draws of the window, paper LS estimator; returns rsd, bias, SD/true."""
    from measurement import peaks as P
    rng = np.random.default_rng(seed)
    bg = default_background_cps(det)
    mu, w, rr, live = mu_nb(b, cool, sens, bg, count_s, det, nb, omega)
    D, idx = P.paper_design(nb, fwhm_est)
    y = rng.poisson(mu[idx], size=(ndraw, len(idx))).astype(float)
    a = P.paper_ls(y, nb, fwhm_est)[:, 1]
    truth = true_cs137_peak(b, cool, sens, bg, count_s, det, omega)
    return dict(rsd_pct=float(a.std() / abs(a.mean()) * 100), mean_net=float(a.mean()), sd_net=float(a.std()), true_peak=truth,
                bias_pct=float((a.mean() / truth - 1) * 100), rsd_vs_true_pct=float(a.std() / truth * 100),
                paper_approx_pct=float(66.0 / np.sqrt(truth)), paper_approx_with_103_pct=float(66.0 / np.sqrt(103.0)),
                n_bins=int(nb), n_window_bins=int(len(idx)), ndraw=int(ndraw), fwhm_est_keV=float(fwhm_est), window_counts_mean=float(mu[idx].sum()))


def main_rework4():
    import copy
    import time
    from measurement import peaks as P
    t0 = time.time()
    jp = os.path.join(ROOT, 'results', 'T1.3.json')
    J = json.load(open(jp))
    init_omega()
    sup = J.setdefault('superseded_attempts', {})
    K4 = 'attempt4_rework3_ml_256bin'
    if K4 not in sup:
        sup[K4] = {k: copy.deepcopy(J[k]) for k in ('attempt', 'part1', 'part2', 'acceptance', 'estimator', 'info_4096_bins_hpge') if k in J}
    b92 = fima_to_gwd(FIMA_NABIELEK)
    lo, hi = NABIELEK_PCT / NABIELEK_FACTOR, NABIELEK_PCT * NABIELEK_FACTOR
    f_model = float(R.fwhm('hpge', 661.657))
    tab = table1_comparison()
    o2 = sup[K4]['part2']['P2_primary']['omega']
    ND = 10000
    p1 = rsd_paper('hpge', b92, COOL_NAB, T_NAB, ND, 7, OMEGA['hpge'], 4096, f_model)
    p1s = rsd_paper('hpge', b92, COOL_NAB, T_NAB, ND, 7, OMEGA['hpge'], 4096, 1.8)
    p1.update(pass_two_sided=bool(lo <= p1['rsd_pct'] <= hi), ratio_to_nabielek=p1['rsd_pct'] / NABIELEK_PCT, band_lo_pct=lo, band_hi_pct=hi)
    p1s.update(pass_two_sided=bool(lo <= p1s['rsd_pct'] <= hi), ratio_to_nabielek=p1s['rsd_pct'] / NABIELEK_PCT)
    p1_256 = rsd_paper('hpge', b92, COOL_NAB, T_NAB, ND, 7, OMEGA['hpge'], 256, f_model)
    ml256 = sup[K4]['part1']['hpge']
    p2 = rsd_paper('hpge', b92, COOL_NAB, 25.0, ND, 31, o2, 4096, f_model)
    p2.update(passed=bool(p2['rsd_pct'] < 3.0), threshold_pct=3.0, omega=o2)
    p2_256 = rsd_paper('hpge', b92, COOL_NAB, 25.0, ND, 31, o2, 256, f_model)
    J['attempt'] = 5
    J['setup_paper'] = dict(detector='hpge', fima_pct=FIMA_NABIELEK, burnup_gwd=b92, cooling_h=COOL_NAB, count_s=T_NAB, rate_cap_measured_cps=RATE_MEAS_CPS,
                            nb=4096, bin_keV=EMAX / 4096, fwhm_model_keV=f_model, fwhm_paper_keV=1.8, omega=OMEGA['hpge'], ndraw=ND,
                            estimator='peaks.paper_ls', window_keV=list(P.PAPER_WIN), lines_keV=list(P.PAPER_LINES), edge_keV=P.PAPER_EDGE,
                            preregistered='sources_T1_3.md REWORK 4 F1-F8', source='measurement/refs/NABIELEK_2018_extract.md')
    J['table1_validation'] = tab
    J['part1_paper'] = dict(primary_fwhm_model=p1, sensitivity_fwhm_1p8=p1s, grid_256=dict(p1_256, note='same estimator, 5 coarse bins, minimum-norm solution; not acceptance'),
                            rework3_ml_256bin_rsd_pct=ml256['rsd_pct'], rework3_ml_256bin_bias_pct=ml256['bias_pct'])
    J['part2_paper'] = dict(p2, grid_256=p2_256, rework3_ml_256bin_rsd_pct=sup[K4]['part2']['P2_primary']['rsd_pct'])
    J['part1'] = {'hpge': dict(rsd_pct=p1['rsd_pct'], bias_pct=p1['bias_pct'], mean_net=p1['mean_net'], true_peak=p1['true_peak'], sd_net=p1['sd_net'],
                               pass_two_sided=p1['pass_two_sided'], ratio_to_nabielek=p1['ratio_to_nabielek'], nb=4096,
                               note='paper setup, paper estimator; NaI not evaluated at the paper setup (see sources_T1_3.md F5)')}
    J['part2']['P2_primary'].update(rsd_pct=p2['rsd_pct'], bias_pct=p2['bias_pct'], rsd_vs_true_pct=p2['rsd_vs_true_pct'], true_peak=p2['true_peak'], passed=p2['passed'], estimator='paper_ls_4096')
    J['part2']['passed'] = p2['passed']
    J['part2'].pop('P2b_cs137_130cps', None)
    J['info_256bin_ml_rework3'] = dict(label='INFORMATIONAL ONLY: rework-3 256-bin ML estimator, kept for comparison', hpge_part1=ml256, hpge_part2_rsd_pct=sup[K4]['part2']['P2_primary']['rsd_pct'])
    J.pop('info_4096_bins_hpge', None)
    J.pop('estimator_convergence', None)
    J['estimator'] = dict(name='peaks.paper_ls', rework3_estimator_kept_as='peaks.ml_cs137 (toy-set columns, 256 bins)')
    J['acceptance'] = dict(passed=bool(p1['pass_two_sided'] and p2['passed']), part1_passed_two_sided_hpge=p1['pass_two_sided'], part2_passed=p2['passed'],
                           part1_hpge_passed=p1['pass_two_sided'], part1_value_pct=p1['rsd_pct'], part2_value_pct=p2['rsd_pct'],
                           part1_interpretation='HPGe at the paper setup (4096 bins, paper estimator): RSD within [6.5/1.5, 6.5*1.5] percent', part1_target=NABIELEK_PCT,
                           estimator='paper_ls (4096 bins)', part1_target_status='paper extract opened (measurement/refs/NABIELEK_2018_extract.md)')
    J['runtime_rework4_s'] = time.time() - t0
    json.dump(J, open(jp, 'w'), indent=1)
    print(json.dumps(J['acceptance'], indent=1))
    print(json.dumps(tab, indent=1))
    for nm, r in (('p1', p1), ('p1_1.8', p1s), ('p1_256', p1_256), ('p2', p2), ('p2_256', p2_256)):
        print(nm, {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})


if __name__ == '__main__':
    if sys.argv[1:] == ['rework4']:
        main_rework4()
    elif sys.argv[1:] == ['rework3']:
        main_rework3()
    else:
        main()
