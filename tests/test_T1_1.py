"""T1.1 acceptance + consistency tests (fast: reads inventory.csv and results/T1.1.json, recomputes the cheap parts)."""
import csv
import json
import os

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from measurement import inventory as inv
from tools.orphans import orphans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, 'measurement', 'inventory.csv')
JS = os.path.join(ROOT, 'results', 'T1.1.json')
SRC = os.path.join(ROOT, 'measurement', 'sources.md')
SUMMARY = os.path.join(ROOT, 'logs', 'T1.1', 'summary.md')
ISO = inv.ISOTOPES


def load():
    rows = list(csv.DictReader(open(CSV)))
    b = np.array([float(r['burnup_GWd_tHM']) for r in rows])
    col = {k: np.array([float(r[k + '_Bq_per_gHM']) for r in rows]) for k in ISO + ['Nb95m']}
    return rows, b, col


def test_csv_shape_and_citations():
    rows, b, col = load()
    assert list(b) == list(inv.GRID) and b[1] == 1.0 and b[-1] == 200.0
    src = open(SRC, encoding='utf-8').read()
    for r in rows:
        ids = r['source_ids'].split(';')
        assert ids and all(('- ' + i + ' ') in src or ('- ' + i + ':') in src for i in ids), r['source_ids']
    for k in ISO:
        v = col[k]
        assert v[0] == 0 and np.all(v[1:] > 0), k
        if k in ('Cs137', 'Cs134'):
            assert np.all(np.diff(v) > 0), k   # Zr/Nb/Ce/Eu-154 are not monotonic: Pu-239 yields and burn-out (physical)


def test_no_em_dash_in_deliverables():
    for p in [CSV, JS, SRC, os.path.join(ROOT, 'measurement', 'sources_for_T1_3.md'), os.path.join(ROOT, 'measurement', 'inventory.py')]:
        assert '—' not in open(p, encoding='utf-8').read(), p


def test_json_fields():
    j = json.load(open(JS))
    assert j['task'] == 'T1.1' and j['scale'] == 'toy'
    assert 'passed' in j['acceptance']


def heldout_errs(b, col):
    """pre-registered delivered-grid scheme (sources.md): non-zero points j=0,1,..; odd j with a right neighbour are held out,
    interpolated linearly from j-1 and j+1; B=0 is an exact anchor and not held out."""
    nz = np.where(b > 0)[0]
    out = {}
    for k in ISO:
        e = []
        for j in range(1, len(nz) - 1, 2):
            a, m, c = nz[j - 1], nz[j], nz[j + 1]
            ip = np.interp(b[m], [b[a], b[c]], [col[k][a], col[k][c]])
            e.append((abs(ip - col[k][m]) / col[k][m], b[m]))
        out[k] = max(e)
    return out


def test_acceptance_recomputed_matches_json():
    _, b, col = load()
    j = json.load(open(JS))
    m = heldout_errs(b, col)
    for k in ISO:
        assert m[k][0] == pytest.approx(j['heldout'][k]['max_rel_err'], rel=1e-6)
        assert m[k][1] == j['heldout'][k]['at_B_GWd_tHM']
    assert j['acceptance']['passed'] == bool(all(v[0] < 0.02 for v in m.values()))


def test_acceptance_delivered_grid_interp_error_below_2pct():
    """The brief's 2 percent criterion with the pre-registered delivered-grid scheme (sources.md), all 7 isotopes, B >= 1."""
    _, b, col = load()
    m = heldout_errs(b, col)
    assert all(v[0] < 0.02 for v in m.values()), m


def test_superseded_uniform_grid_check_recorded():
    """Informational only, never fails: the first (uniform 10 -> 5 GWd/tHM) check is kept in the JSON and reported FAILED there."""
    j = json.load(open(JS))
    sc = j['superseded_check']
    assert sc['acceptance']['passed'] is False
    print('superseded check worst:', sc['acceptance']['worst_isotope'], sc['acceptance']['worst_rel_err'])


def test_validation_inet_formula_recorded():
    j = json.load(open(JS))['validation_inet_formula']
    for k in ('B10', 'B50', 'B90'):
        assert 0.9 < j[k]['ratio_formula_over_true'] < 1.1


def test_cooling_analytic_vs_ode():
    dc = inv.half_lives_s()
    lz, lm, ln = dc['Zr95'], dc['Nb95m'], dc['Nb95']
    bm, bg, bit = dc['b_Zr_Nb95m'], dc['b_Zr_Nb95'], dc['b_Nb95m_IT']
    A = {k: float(np.interp(90, load()[1], load()[2][k])) for k in ('Zr95', 'Nb95', 'Nb95m')}

    def rhs(t, y):
        z, m, n = y
        return [-lz * z, bm * lz * z - lm * m, bg * lz * z + bit * lm * m - ln * n]
    y0 = [A['Zr95'] / lz, A['Nb95m'] / lm, A['Nb95'] / ln]
    for h in (24.0, 24.0 * 30, 24.0 * 100):
        s = solve_ivp(rhs, (0, h * 3600), y0, rtol=1e-12, atol=1e-3)
        assert inv.activity(90, h, 'Zr95') == pytest.approx(lz * s.y[0, -1], rel=1e-6)
        assert inv.activity(90, h, 'Nb95') == pytest.approx(ln * s.y[2, -1], rel=1e-6)
        assert inv.activity(90, h, 'Nb95m') == pytest.approx(lm * s.y[1, -1], rel=1e-6)
    # single exponentials
    t = 8760 * 3600.0
    assert inv.activity(50, 8760, 'Cs137') == pytest.approx(inv.activity(50, 0, 'Cs137') * np.exp(-dc['Cs137'] * t), rel=1e-12)
    assert inv.activity(50, 0, 'Cs134') == pytest.approx(float(np.interp(50, load()[1], load()[2]['Cs134'])), rel=1e-12)


def test_cs137_independent_estimate():
    """Cs-137 at B = 5: fissions x cumulative yield x lambda, with 1 GWd/tHM = 8.64e7 J/g and ~194 MeV/fission (U-235)."""
    _, b, col = load()
    j = json.load(open(JS))
    fiss = 5 * 8.64e7 / (j['model']['Q_MeV']['U235'] * 1.602176634e-13)
    est = fiss * 0.0618832 * inv.half_lives_s()['Cs137']
    assert float(np.interp(5.0, b, col['Cs137'])) == pytest.approx(est, rel=0.03)


def test_validation_against_cited_pu239_shares():
    j = json.load(open(JS))['model']['validation_80GWd']
    assert j['pu239_energy_share'] == pytest.approx(0.267, abs=1e-3)       # calibration anchor (S3)
    assert j['pu239_cs137_share'] == pytest.approx(0.272, rel=0.05)         # not fitted
    assert j['pu239_cs134_share'] == pytest.approx(0.232, rel=0.05)         # not fitted


def test_summary_numbers_traceable():
    if not os.path.exists(SUMMARY):
        pytest.skip('summary not written yet')
    txt = open(SUMMARY, encoding='utf-8').read()
    assert not orphans(txt, [JS], allowed_texts=[open(SRC, encoding='utf-8').read(), open(os.path.join(ROOT, 'measurement', 'sources_for_T1_3.md'), encoding='utf-8').read()])
