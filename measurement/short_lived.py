"""T1.3 rework 2: short-lived fission products and Np-239 (activity per gHM vs burnup and cooling), ENDF/B-VIII.0 data.

    from measurement import short_lived as SL
    SL.SELECTED                       list of nuclide names included (result of screen(), pre-registered criterion Z1 in sources_T1_3.md)
    SL.activities(burnup, cooling_h)  Bq per gHM, array in SELECTED order
    SL.screen(b, cool_h)              recompute the selection from ENDF (the test compares it with SELECTED)
Irradiation model Z2 (approximation, see sources_T1_3.md): constant power P_SPEC, duration B*8.64e7/P_SPEC, fission rate per fissile nuclide constant
at its value at discharge, explicit Bateman chain through the dominant longer-lived precursor, other precursors prompt.
"""
import json
import os
import re
import sys

import numpy as np
from scipy.linalg import expm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
from measurement import inventory as INV  # noqa: E402
import endf_min as em  # noqa: E402

DEC_DIR = os.path.join(INV.ENDF_DIR, 'ENDF-B-VIII.0_decay')
NFY_DIR = os.path.join(INV.ENDF_DIR, 'ENDF-B-VIII.0_nfy')
FIS = INV.FIS
EXCLUDED = {(55, 137, 0), (56, 137, 1), (55, 134, 0), (63, 154, 0), (58, 144, 0), (59, 144, 0), (40, 95, 0), (41, 95, 0), (41, 95, 1),
            (44, 106, 0), (45, 106, 0)}
RATIO_A, RATIO_B, NEAR_KEV, RI_MIN, E_LO, E_HI = 0.01, 1e-4, 20.0, 1e-3, 50.0, 2000.0
CS_LINE = 661.657
CS137_PER_DECAY = 0.8513480555      # photons per Cs-137 decay at 661.657 keV (ENDF Ba-137m line times branch, see spectra_report.md)
COOL_REF = 55.0
NP239 = 'Np239'
NP_KEY = (93, 239, 0)
_S = {}
EL = {}


def _name(z, a, m):
    return '%s%d%s' % (EL.get(z, 'Z%d' % z), a, 'm' if m else '')


def _files():
    if 'files' not in _S:
        d = {}
        for fn in os.listdir(DEC_DIR):
            mt = re.match(r'dec-(\d+)_([A-Za-z]+)_(\d+)(?:m(\d))?\.endf$', fn)
            if mt:
                z, el, a, m = int(mt.group(1)), mt.group(2), int(mt.group(3)), int(mt.group(4) or 0)
                d[(z, a, m)] = os.path.join(DEC_DIR, fn)
                EL[z] = el
        _S['files'] = d
    return _S['files']


def _decay(key):
    cache = _S.setdefault('dec', {})
    if key not in cache:
        p = _files().get(key)
        try:
            d = em.decay(p) if p else None
            if d is not None and not (d['hl'] > 0):
                d = None
        except Exception:
            d = None
        cache[key] = d
    return cache[key]


def _yields():
    if 'Y' not in _S:
        nm = {'U235': '092_U_235', 'Pu239': '094_Pu_239', 'Pu241': '094_Pu_241'}
        _S['Y'] = {f: em.nfy(os.path.join(NFY_DIR, 'nfy-%s.endf' % nm[f]))[0.0253] for f in FIS}
    return _S['Y']


def _yield_keys():
    if 'yk' not in _S:
        ks = set()
        for y in _yields().values():
            ks |= set(y)
        _files()
        _S['yk'] = sorted(k for k in ks if _decay(k) is not None)
    return _S['yk']


def _daughters(key):
    """(daughter key, branch) for beta-, EC/beta+ and IT modes (delayed-neutron and alpha modes ignored)."""
    d = _decay(key)
    out = []
    if d is None:
        return out
    z, a, _ = key
    for rt, rf, br in d['modes']:
        if abs(rt - 1.0) < 1e-6:
            out.append(((z + 1, a, int(round(rf))), br))
        elif abs(rt - 2.0) < 1e-6:
            out.append(((z - 1, a, int(round(rf))), br))
        elif abs(rt - 3.0) < 1e-6:
            out.append(((z, a, 0), br))
    return out


def _parents_map():
    if 'par' not in _S:
        par = {}
        for k in _yield_keys():
            for dk, br in _daughters(k):
                par.setdefault(dk, []).append((k, br))
        _S['par'] = par
    return _S['par']


def lam(key):
    return np.log(2) / _decay(key)['hl']


def _explicit_parents(x, depth=4):
    """{P: b_eff}: nuclides at least as long-lived as x that feed x directly or through intermediates shorter-lived than x (prompt)."""
    out = {}
    hx = _decay(x)['hl']

    def rec(k, b, d):
        for q, br in _parents_map().get(k, []):
            if d > depth or q == x:
                continue
            if _decay(q)['hl'] >= hx:
                out[q] = out.get(q, 0.0) + b * br
            else:
                rec(q, b * br, d + 1)
    rec(x, 1.0, 0)
    return out


def _fvec(b):
    """fission rates (1/s per gHM, U235, Pu239, Pu241) and U-238 capture rate at discharge for burnup b, from the T1.1 depletion."""
    if 'dep' not in _S:
        xs = json.load(open(os.path.join(HERE, 'data', 'xs_collapse.json')))
        dec, yl, Q = INV.load_nuclear()
        r = INV.calibrate_r(xs, dec, yl, Q, 1000.0, 5.0)
        res = INV.run_model(xs, dec, yl, Q, 1000.0, 5.0, r)
        sg, N = res['sg'], res['N']
        sc = 1e-24
        rate = np.array([N[f] * sg[f]['f'] * sc for f in FIS])                     # per unit flux
        Fe = sum(rate[j] * Q[f] * 1.602176634e-19 for j, f in enumerate(FIS))
        phi = INV.P_SPEC / Fe
        _S['dep'] = dict(b=np.array(res['burnup']), F=rate * phi, Rnp=N['U238'] * sg['U238']['c'] * sc * phi)
    d = _S['dep']
    return np.array([np.interp(b, d['b'], d['F'][j]) for j in range(3)]), float(np.interp(b, d['b'], d['Rnp']))


def _chain(x, F):
    """chain keys (ancestors ... x), branches b_{i-1 -> i}, and source rates (atoms/s per gHM) of every member."""
    Y = _yields()
    yc = lambda k: np.array([Y[f].get(k, [0.0, 0.0])[1] for f in FIS])
    Fs = _fvec(fima_gwd(9.2))[0]        # chain structure fixed at the reference burnup (9.2 FIMA percent); only source strengths vary with b
    ref = Fs / Fs.sum()
    keys, brs = [x], []
    cur = x
    for _ in range(3):
        ep = {q: b for q, b in _explicit_parents(cur).items() if any(q in Y[f] for f in FIS)}
        if not ep:
            break
        q = max(ep, key=lambda k: ep[k] * float(ref @ yc(k)))
        if ep[q] * float(ref @ yc(q)) < 0.05 * float(ref @ yc(cur)):       # parent supplies < 5 percent of the cumulative yield: treat as prompt
            break
        keys.insert(0, q)
        brs.insert(0, ep[q])
        cur = q
    src = []
    for i, k in enumerate(keys):
        s = yc(k) - (brs[i - 1] * yc(keys[i - 1]) if i > 0 else 0.0)
        src.append(float(np.maximum(s, 0.0) @ F))
    return keys, brs, np.array(src)


def _mat(keys, brs):
    n = len(keys)
    A = np.zeros((n, n))
    for i, k in enumerate(keys):
        A[i, i] = -lam(k)
        if i > 0:
            A[i, i - 1] = brs[i - 1] * lam(keys[i - 1])
    return A


def n_discharge(x, b):
    """(chain keys, branches, atoms per gHM of the chain members at discharge) for irradiation model Z2."""
    F, _ = _fvec(b)
    keys, brs, src = _chain(x, F)
    A = _mat(keys, brs)
    n = len(keys)
    T = b * INV.GWD_J_PER_G / INV.P_SPEC
    M = np.zeros((n + 1, n + 1))
    M[:n, :n] = A
    M[:n, n] = src
    return keys, brs, expm(M * T)[:n, n]


def activity_screen(x, b, cool_h):
    keys, brs, N0 = n_discharge(x, b)
    N = expm(_mat(keys, brs) * cool_h * 3600.0) @ N0
    return float(lam(x) * N[-1]), keys


def np239_activity(b, cool_h):
    _, R = _fvec(b)
    l = lam(NP_KEY)
    T = b * INV.GWD_J_PER_G / INV.P_SPEC
    return float(R * (1 - np.exp(-l * T)) * np.exp(-l * cool_h * 3600.0))


def gamma_lines(key):
    from measurement import gen_spectra as G
    try:
        return [(e, i) for e, i in G.read_gamma_lines(_files()[key]) if E_LO <= e <= E_HI and i >= RI_MIN]
    except Exception:
        return []


def fima_gwd(p):
    from measurement import gen_spectra as G
    return G.fima_to_gwd(p)


def screen(b=None, cool=COOL_REF, detail=False):
    """pre-registered criterion Z1: returns the sorted list of included names (or all rows with detail=True)."""
    b = fima_gwd(9.2) if b is None else b
    ref = INV.activity(b, cool, 'Cs137') * CS137_PER_DECAY
    rows = []
    cands = [k for k in _yield_keys() if k not in EXCLUDED] + [NP_KEY]
    for k in cands:
        a = np239_activity(b, cool) if k == NP_KEY else activity_screen(k, b, cool)[0]
        if not a > 0:
            continue
        ls = gamma_lines(k)
        if not ls:
            continue
        rmax = max(a * i for e, i in ls) / ref
        near = [(e, a * i / ref) for e, i in ls if abs(e - CS_LINE) <= NEAR_KEV]
        rnear = max([r for e, r in near], default=0.0)
        inc = (rmax >= RATIO_A) or (rnear >= RATIO_B)
        rows.append(dict(name=_name(*k), key=k, activity=a, ratio_max=rmax, ratio_near=rnear, near=near, include=bool(inc)))
    rows.sort(key=lambda r: -r['ratio_max'])
    return rows if detail else sorted(r['name'] for r in rows if r['include'])


# SELECTED is the output of screen() at 9.2 FIMA percent, 55 h (filled in after the screening run; tests/test_T1_3.py re-runs screen())
SELECTED = ['Np239', 'La140', 'Ru103', 'Tc99m', 'I132', 'Te132', 'Ce141', 'I131', 'Xe133', 'Ba140', 'I133', 'Ce143', 'Nb97', 'Nb97m', 'Nd147', 'Mo99', 'Rh105', 'Xe135', 'Te131m', 'Sb127', 'Y91m', 'Sm153', 'Te131', 'Cs136', 'Pm151', 'Zr97', 'Sr91', 'Pm149', 'Ag111', 'Eu155', 'Sb125', 'Xe133m', 'Y91', 'Ag112', 'Eu156', 'Y93', 'In115m', 'I135', 'Ba136m', 'Te129m', 'Cd115', 'Sn125', 'Sb128', 'Ru105', 'I130']


_T = {}


def _key_of(name):
    _files()
    for k in list(_files()) + [NP_KEY]:
        if _name(*k) == name:
            return k
    raise KeyError(name)


def _table(name):
    """burnup grid -> discharge atoms of the chain members, plus eigen-decomposition for cooling (cached)."""
    if name not in _T:
        k = _key_of(name)
        gb = np.array(INV.GRID, float)
        if name == NP239:
            _T[name] = ('np', gb, np.array([np239_activity(b, 0.0) if b > 0 else 0.0 for b in gb]), None)
        else:
            N0 = [None if b <= 0 else n_discharge(k, b) for b in gb]
            ok = [x for x in N0 if x is not None]
            keys = ok[0][0]
            if any(x[0] != keys for x in ok):
                raise RuntimeError('chain structure changes with burnup for ' + name)
            arr = np.array([x[2] if x is not None else np.zeros(len(keys)) for x in N0])
            A = _mat(keys, ok[0][1])
            w, V = np.linalg.eig(A)
            _T[name] = ('ch', gb, arr, (w, V, np.linalg.inv(V), lam(k)))
    return _T[name]


def activity(burnup, cooling_h, name):
    """Bq per gHM, linear interpolation in burnup on the T1.1 grid (as inventory.activity), analytic Bateman decay for cooling."""
    typ, gb, arr, ex = _table(name)
    t = cooling_h * 3600.0
    if typ == 'np':
        return float(np.interp(burnup, gb, arr)) * float(np.exp(-lam(NP_KEY) * t))
    w, V, Vi, l = ex
    n0 = np.array([np.interp(burnup, gb, arr[:, j]) for j in range(arr.shape[1])])
    Nt = (V @ (np.exp(w * t) * (Vi @ n0))).real
    return float(l * Nt[-1])


def activities(burnup, cooling_h):
    return np.array([activity(burnup, cooling_h, n) for n in SELECTED])
