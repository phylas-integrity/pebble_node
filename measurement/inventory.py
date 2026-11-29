"""T1.1 isotope inventory builder.

Computed from ENDF/B-VIII.0 data (fission yields, decay data, energy release, resonance parameters) with a
one-group point-depletion model of an HTR-PM-like pebble (constants and citations in sources.md).
  python measurement/inventory.py            -> measurement/inventory.csv, results/T1.1.json (model part)
  activity(burnup, cooling_h, isotope)       -> Bq per gHM (analytic decay after discharge)
Needs measurement/data/xs_collapse.json (python measurement/build_xs.py <ENDF dir>) and the ENDF nfy/decay
files (default dir logs/T1.1/dl/x, see sources.md for the NNDC URLs).
"""
import csv
import json
import os
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import endf_min as em  # noqa: E402

# T11_ENDF_DIR = the download folder (zips + unpacked x/), default logs/T1.1/dl; tools/fetch_endf.sh fills it
ENDF_DIR = os.path.join(os.environ.get('T11_ENDF_DIR', os.path.join(ROOT, 'logs', 'T1.1', 'dl')), 'x')
NAV = 6.02214076e23
MEV = 1.602176634e-13  # J
DAY = 86400.0
ISOTOPES = ['Cs137', 'Cs134', 'Eu154', 'Ce144', 'Zr95', 'Nb95', 'Ru106']
# delivered grid (rework): 0, then geometric ratio 1.1 from 1 to 45.259 GWd/tHM (41 points), then 50..200 step 5
GRID = [0.0] + [round(1.1 ** k, 3) for k in range(41)] + [float(b) for b in range(50, 201, 5)]

# --- model inputs (cited in sources.md, ids S1..S4) -------------------------------------------------
P_CORE_W = 250e6        # S1: 250 MWth per module
N_PEBBLES = 420000      # S1
HM_G = 6.95             # S2: heavy metal per pebble [g]
ENRICH = 0.086          # S2: U-235 mass fraction of U
PU239_ENERGY_SHARE_80 = 0.267    # S3 calibration anchor (energy share from Pu-239 at 80 GWd/tHM)
ANCHOR_B = 80.0
PU239_CS137_SHARE_80 = 0.272     # S3 (validation, not used in fit)
PU239_CS134_SHARE_80 = 0.232     # S3 (validation, not used in fit)
P_SPEC = P_CORE_W / (N_PEBBLES * HM_G)  # W per gHM
GWD_J_PER_G = 8.64e7  # 1 GWd/tHM = 1e9 W * 86400 s / 1e6 g


def _hl_lam(name):
    return np.log(2) / name


def load_nuclear():
    dd = os.path.join(ENDF_DIR, 'ENDF-B-VIII.0_decay')
    nf = os.path.join(ENDF_DIR, 'ENDF-B-VIII.0_nfy')
    nn = os.path.join(ENDF_DIR, 'ENDF-B-VIII.0_neutrons')
    dec = {}
    for k, fn in {'Cs137': 'dec-055_Cs_137', 'Cs134': 'dec-055_Cs_134', 'Eu154': 'dec-063_Eu_154', 'Ce144': 'dec-058_Ce_144',
                  'Zr95': 'dec-040_Zr_095', 'Nb95': 'dec-041_Nb_095', 'Nb95m': 'dec-041_Nb_095m1', 'Ru106': 'dec-044_Ru_106',
                  'Pu241': 'dec-094_Pu_241'}.items():
        dec[k] = em.decay(os.path.join(dd, fn + '.endf'))
    yl = {}
    for k, fn in {'U235': 'nfy-092_U_235', 'Pu239': 'nfy-094_Pu_239', 'Pu241': 'nfy-094_Pu_241'}.items():
        y = em.nfy(os.path.join(nf, fn + '.endf'))
        yl[k] = y[0.0253]
    Q = {}
    for k, fn in {'U235': 'n-092_U_235', 'Pu239': 'n-094_Pu_239', 'Pu241': 'n-094_Pu_241'}.items():
        e = em.energy_release(os.path.join(nn, fn + '.endf'))
        Q[k] = (e['EFR'] + e['ENP'] + e['END'] + e['EGP'] + e['EGD'] + e['EB'])  # eV, neutrino excluded
    return dec, yl, Q


def branch(dec, key, rtyp, rfs):
    return sum(b for (rt, rf, b) in dec[key]['modes'] if int(round(rt)) == rtyp and int(round(rf)) == rfs)


FIS = ['U235', 'Pu239', 'Pu241']
KEYS = {'Cs137': (55, 137, 0), 'Cs134': (55, 134, 0), 'Cs133': (55, 133, 0), 'Eu153': (63, 153, 0), 'Eu154': (63, 154, 0),
        'Ce144': (58, 144, 0), 'Zr95': (40, 95, 0), 'Nb95': (41, 95, 0), 'Nb95m': (41, 95, 1), 'Ru106': (44, 106, 0)}


def one_group(xs, T, mult, r):
    """effective one-group sigma_c, sigma_f [b] for each nuclide: sig_M + r*I_epi"""
    out = {}
    for n, e in xs.items():
        if n == '_meta':
            continue
        out[n] = {'c': e['sig_M_c'][str(int(T))] + r * e['I_epi_c'][str(int(T))][str(float(mult))],
                  'f': e['sig_M_f'][str(int(T))] + r * e['I_epi_f'][str(int(T))][str(float(mult))]}
    return out


def run_model(xs, dec, yl, Q, T=1000.0, mult=5.0, r=None, bgrid=GRID, tags=False):
    """integrate depletion to every burnup in bgrid. returns dict with N(discharge) per isotope and diagnostics"""
    if r is None:
        r = calibrate_r(xs, dec, yl, Q, T, mult)
    sg = one_group(xs, T, mult, r)
    lam = {k: dec[k]['hl'] and np.log(2) / dec[k]['hl'] for k in dec}
    Y = {f: {k: yl[f][KEYS[k]][1] for k in KEYS} for f in FIS}      # cumulative
    Yi = {f: {k: yl[f][KEYS[k]][0] for k in KEYS} for f in FIS}     # independent
    bzr_nb = branch(dec, 'Zr95', 1, 0)
    bzr_nbm = branch(dec, 'Zr95', 1, 1)
    bm_it = branch(dec, 'Nb95m', 3, 0)
    Qj = {f: Q[f] * 1.602176634e-19 for f in FIS}  # J/fission
    N235 = ENRICH * NAV / 235.0439
    N238 = (1 - ENRICH) * NAV / 238.0508
    sc = 1e-24
    names = ['U235', 'U238', 'Pu239', 'Pu240', 'Pu241',
             'Cs133', 'Cs134', 'Cs137', 'Zr95', 'Nb95m', 'Nb95', 'Ru106', 'Ce144', 'Eu153', 'Eu154',
             'E_U235', 'E_Pu239', 'E_Pu241']
    # tags for Cs133/Cs134/Cs137 by fissioning origin (diagnostic for the S3 shares)
    idx = {n: i for i, n in enumerate(names)}
    ntag = 9 if tags else 0
    n0 = len(names)

    def rhs(t, y):
        N = y[:n0]
        s = {n: N[idx[n]] for n in names}
        fsig = {'U235': sg['U235']['f'], 'Pu239': sg['Pu239']['f'], 'Pu241': sg['Pu241']['f']}
        rate_f = {f: s[f] * fsig[f] * sc for f in FIS}   # fission rate per unit flux
        Fe = sum(rate_f[f] * Qj[f] for f in FIS)         # power per unit flux (W per gHM per phi)
        phi = P_SPEC / Fe
        Ff = {f: rate_f[f] * phi for f in FIS}           # fissions/s/gHM
        d = np.zeros(n0 + ntag)
        cap = lambda n: sg[n]['c'] * sc * phi
        d[idx['U235']] = -s['U235'] * (sg['U235']['f'] + sg['U235']['c']) * sc * phi
        d[idx['U238']] = -s['U238'] * sg['U238']['c'] * sc * phi
        # Np-239 and U-239 treated as instantaneous (2.4 d and 23 min vs ~1e3 d irradiation); see sources.md
        d[idx['Pu239']] = s['U238'] * sg['U238']['c'] * sc * phi - s['Pu239'] * (sg['Pu239']['f'] + sg['Pu239']['c']) * sc * phi
        d[idx['Pu240']] = s['Pu239'] * sg['Pu239']['c'] * sc * phi - s['Pu240'] * sg['Pu240']['c'] * sc * phi
        d[idx['Pu241']] = (s['Pu240'] * sg['Pu240']['c'] * sc * phi - s['Pu241'] * (sg['Pu241']['f'] + sg['Pu241']['c']) * sc * phi
                           - s['Pu241'] * lam['Pu241'])
        prod = lambda k: sum(Ff[f] * Y[f][k] for f in FIS)
        prodi = lambda k: sum(Ff[f] * Yi[f][k] for f in FIS)
        d[idx['Cs133']] = prod('Cs133') - s['Cs133'] * cap('Cs133')
        d[idx['Cs134']] = s['Cs133'] * cap('Cs133') + prodi('Cs134') - s['Cs134'] * (lam['Cs134'] + cap('Cs134'))
        d[idx['Cs137']] = prod('Cs137') - s['Cs137'] * lam['Cs137']
        d[idx['Zr95']] = prod('Zr95') - s['Zr95'] * lam['Zr95']
        d[idx['Nb95m']] = prodi('Nb95m') + bzr_nbm * s['Zr95'] * lam['Zr95'] - s['Nb95m'] * lam['Nb95m']
        d[idx['Nb95']] = (prodi('Nb95') + bzr_nb * s['Zr95'] * lam['Zr95'] + bm_it * s['Nb95m'] * lam['Nb95m']
                          - s['Nb95'] * lam['Nb95'])
        d[idx['Ru106']] = prod('Ru106') - s['Ru106'] * lam['Ru106']
        d[idx['Ce144']] = prod('Ce144') - s['Ce144'] * lam['Ce144']
        d[idx['Eu153']] = prod('Eu153') - s['Eu153'] * cap('Eu153')
        d[idx['Eu154']] = s['Eu153'] * cap('Eu153') + prod('Eu154') - s['Eu154'] * (lam['Eu154'] + cap('Eu154'))
        for f in FIS:
            d[idx['E_' + f]] = Ff[f] * Qj[f]
        if tags:
            for j, f in enumerate(FIS):
                d[n0 + j] = Ff[f] * Y[f]['Cs137'] - y[n0 + j] * lam['Cs137']
                d[n0 + 3 + j] = Ff[f] * Y[f]['Cs133'] - y[n0 + 3 + j] * cap('Cs133')
            # Cs134 by origin of its Cs133 parent
            for j in range(3):
                d[n0 + 6 + j] = y[n0 + 3 + j] * cap('Cs133') - y[n0 + 6 + j] * (lam['Cs134'] + cap('Cs134'))
        return d

    y0 = np.zeros(n0 + ntag)
    y0[idx['U235']] = N235
    y0[idx['U238']] = N238
    tout = [b * GWD_J_PER_G / P_SPEC for b in bgrid]
    sol = solve_ivp(rhs, (0, tout[-1]), y0, t_eval=tout, method='LSODA', rtol=1e-10, atol=1e3)
    res = {'r': r, 'T': T, 'mult': mult, 'burnup': list(bgrid), 'N': {}, 'sg': sg}
    for n in names:
        res['N'][n] = sol.y[idx[n]]
    if tags:
        res['tags'] = sol.y[n0:]
    return res


def energy_share_pu239(res, b):
    i = res['burnup'].index(b)
    E = {f: res['N']['E_' + f][i] for f in FIS}
    return E['Pu239'] / sum(E.values())


def calibrate_r(xs, dec, yl, Q, T, mult):
    f = lambda r: energy_share_pu239(run_model(xs, dec, yl, Q, T, mult, r, bgrid=[0, ANCHOR_B]), ANCHOR_B) - PU239_ENERGY_SHARE_80
    return brentq(f, 0.01, 3.0, xtol=1e-5)


def activities(res, dec):
    """Bq per gHM at discharge (zero cooling)"""
    out = {}
    for k in ISOTOPES + ['Nb95m']:
        lam = np.log(2) / dec[k]['hl']
        out[k] = np.asarray(res['N'][k]) * lam
    return out


def build(T=1000.0, mult=5.0, write=True):
    xs = json.load(open(os.path.join(HERE, 'data', 'xs_collapse.json')))
    dec, yl, Q = load_nuclear()
    r = calibrate_r(xs, dec, yl, Q, T, mult)
    res = run_model(xs, dec, yl, Q, T, mult, r, tags=True)
    act = activities(res, dec)
    info = {'r_epi_per_lethargy_over_thermal': r, 'T_K': T, 'Ec_mult_kT': mult, 'P_spec_W_per_gHM': P_SPEC,
            'Q_MeV': {f: Q[f] / 1e6 for f in FIS}}
    i80 = res['burnup'].index(80.0)
    t = res['tags']
    cs137 = t[0:3, i80]
    cs134 = t[6:9, i80]
    info['validation_80GWd'] = {
        'pu239_energy_share': energy_share_pu239(res, 80.0),
        'pu239_cs137_share': float(cs137[1] / cs137.sum()),
        'pu239_cs134_share': float(cs134[1] / cs134.sum()),
        'cited': {'energy': PU239_ENERGY_SHARE_80, 'cs137': PU239_CS137_SHARE_80, 'cs134': PU239_CS134_SHARE_80}}
    info['pu239_fission_fraction_at_discharge'] = {str(b): float(res['N']['Pu239'][j] * res['sg']['Pu239']['f'] /
                                                              sum(res['N'][f][j] * res['sg'][f]['f'] for f in FIS))
                                                   for j, b in enumerate(res['burnup']) if b in (0.0, 50.0, 90.0)}
    info['sigma_eff_b'] = {n: {'c': float(v['c']), 'f': float(v['f'])} for n, v in res['sg'].items()}
    info['irradiation_days_at_90'] = 90 * GWD_J_PER_G / P_SPEC / DAY
    rows = []
    for j, b in enumerate(res['burnup']):
        rows.append([b] + [act[k][j] for k in ISOTOPES] + [act['Nb95m'][j]])
    if write:
        with open(os.path.join(HERE, 'inventory.csv'), 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['burnup_GWd_tHM'] + [k + '_Bq_per_gHM' for k in ISOTOPES] + ['Nb95m_Bq_per_gHM', 'source_ids'])
            for row in rows:
                w.writerow(['%g' % row[0]] + ['%.6e' % v for v in row[1:]] + ['S5;S6;S7;S1;S2;S3;S4;M1'])
    return rows, info, res, act


# --- cooling: analytic decay from the discharge inventory --------------------------------------------
_CACHE = {}


def _table():
    if 'rows' not in _CACHE:
        import csv as _c
        with open(os.path.join(HERE, 'inventory.csv')) as fh:
            rd = list(_c.DictReader(fh))
        _CACHE['b'] = np.array([float(r['burnup_GWd_tHM']) for r in rd])
        _CACHE['col'] = {k: np.array([float(r[k + '_Bq_per_gHM']) for r in rd]) for k in ISOTOPES + ['Nb95m']}
        _CACHE['rows'] = rd
    return _CACHE


def half_lives_s():
    """decay constants from ENDF/B-VIII.0 decay sublibrary values (stored in results json by build; fallback read)"""
    p = os.path.join(HERE, 'data', 'decay_consts.json')
    return json.load(open(p))


def activity(burnup, cooling_h, isotope, table=None, grid=None):
    """Bq per gHM at `cooling_h` hours after discharge, burnup in GWd/tHM (linear interpolation in burnup).
    Single exponential for Cs137, Cs134, Eu154, Ce144, Ru106; Zr95 -> {Nb95m, Nb95} Bateman for Zr95 and Nb95
    (Zr95 -> Nb95m 1.08%, Zr95 -> Nb95 98.92%, Nb95m -> Nb95 IT 94.4%; values read from ENDF/B-VIII.0 decay data)."""
    dc = half_lives_s()
    tb, col = (grid if grid is not None else (_table()['b'], _table()['col']))
    t = cooling_h * 3600.0
    A = {k: float(np.interp(burnup, tb, col[k])) for k in col}
    if isotope in ('Cs137', 'Cs134', 'Eu154', 'Ce144', 'Ru106'):
        return A[isotope] * float(np.exp(-dc[isotope] * t))
    lz, lm, ln = dc['Zr95'], dc['Nb95m'], dc['Nb95']
    bm, bg, bit = dc['b_Zr_Nb95m'], dc['b_Zr_Nb95'], dc['b_Nb95m_IT']
    Nz, Nm, Nn = A['Zr95'] / lz, A['Nb95m'] / lm, A['Nb95'] / ln
    if isotope == 'Zr95':
        return A['Zr95'] * float(np.exp(-lz * t))
    if isotope == 'Nb95m':
        z = Nz * np.exp(-lz * t)
        m = Nm * np.exp(-lm * t) + bm * lz * Nz * (np.exp(-lz * t) - np.exp(-lm * t)) / (lm - lz)
        return float(lm * m)
    if isotope == 'Nb95':
        # Bateman: Zr95 -> Nb95 (bg), Zr95 -> Nb95m (bm) -> Nb95 (bit)
        n_direct = Nn * np.exp(-ln * t)
        n_from_z = bg * lz * Nz * (np.exp(-lz * t) / (ln - lz) + np.exp(-ln * t) / (lz - ln))
        n_from_m = bit * lm * Nm * (np.exp(-lm * t) / (ln - lm) + np.exp(-ln * t) / (lm - ln))
        c = bit * lm * bm * lz * Nz  # Zr95 -> Nb95m -> Nb95 path
        n_zm = c * (np.exp(-lz * t) / ((lm - lz) * (ln - lz)) + np.exp(-lm * t) / ((lz - lm) * (ln - lm))
                    + np.exp(-ln * t) / ((lz - ln) * (lm - ln)))
        return float(ln * (n_direct + n_from_z + n_from_m + n_zm))
    raise KeyError(isotope)


def write_decay_consts():
    dec, _, _ = load_nuclear()
    dc = {k: float(np.log(2) / dec[k]['hl']) for k in dec}
    dc['b_Zr_Nb95'] = branch(dec, 'Zr95', 1, 0)
    dc['b_Zr_Nb95m'] = branch(dec, 'Zr95', 1, 1)
    dc['b_Nb95m_IT'] = branch(dec, 'Nb95m', 3, 0)
    dc['half_life_s'] = {k: dec[k]['hl'] for k in dec}
    json.dump(dc, open(os.path.join(HERE, 'data', 'decay_consts.json'), 'w'), indent=1)


if __name__ == '__main__':
    write_decay_consts()
    rows, info, res, act = build()
    print(json.dumps(info, indent=1))
    json.dump(info, open(os.path.join(ROOT, 'logs', 'T1.1', 'model_info.json'), 'w'), indent=1)
