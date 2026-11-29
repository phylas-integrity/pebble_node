"""T1.2 acceptance and consistency tests (< 60 s from repo root). Recomputes FWHM at 662 keV from response.py / response.npz."""
import json
import os

import numpy as np

from measurement import response as R
from tools.orphans import orphans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, 'results', 'T1.2.json')
REP = os.path.join(ROOT, 'measurement', 'response_report.md')
SRC = os.path.join(ROOT, 'measurement', 'sources_T1_2.md')
NPZ = os.path.join(ROOT, 'measurement', 'response.npz')

# cited 662 keV targets (also quoted in sources_T1_2.md)
NAI_TARGET_PCT = 7.0      # Scionix, 76 x 76 mm NaI(Tl)
HPGE_CAL = {602.33: 1.93, 685.57: 2.01}   # Kim et al. arXiv:2308.05630 Tables III/IV, calibrated FWHM, keV
E137 = 661.657


def test_cited_values_in_sources():
    t = open(SRC, encoding='utf-8').read()
    for s in ('7.0 percent', '1.93 at 602.33', '2.01 at 685.57', '8.5, 7 and 5.5', '22 usec', 'Pulse generated dead time (usec) 16'):
        assert s in t


def test_fwhm_662_within_10pct_recomputed():
    d = np.load(NPZ)
    nai = float(R.fwhm('nai', E137))
    hpge = float(R.fwhm('hpge', E137))
    assert abs(nai / (NAI_TARGET_PCT / 100 * E137) - 1) <= 0.10
    tgt = np.interp(E137, list(HPGE_CAL), list(HPGE_CAL.values()))
    assert abs(hpge / tgt - 1) <= 0.10
    assert nai / E137 <= 0.075                       # X-ZLAB 3x3 ceiling
    for k, v in (('nai', nai), ('hpge', hpge)):      # npz agrees with the function
        got = np.interp(E137, d[k + '_E_centres'], d[k + '_fwhm'])
        assert abs(got / v - 1) < 0.01
    for e, f in HPGE_CAL.items():                    # held-out HPGe calibrated points
        assert abs(float(R.fwhm('hpge', e)) / f - 1) < 0.03


def test_json_consistent_with_code():
    J = json.load(open(JS))
    assert J['task'] == 'T1.2' and J['scale'] == 'toy'
    assert J['acceptance']['passed'] is True
    assert abs(J['nai']['fwhm_662_keV'] - float(R.fwhm('nai', E137))) < 1e-9
    assert abs(J['hpge']['fwhm_662_keV'] - float(R.fwhm('hpge', E137))) < 1e-9


def test_npz_shapes_and_row_sums():
    d = np.load(NPZ)
    for k in ('nai', 'hpge'):
        assert d[k + '_E_edges'].shape == (257,) and d[k + '_K'].shape == (256, 256)
        assert d[k + '_E_edges'][0] == 0 and d[k + '_E_edges'][-1] == 2000
        K = d[k + '_K']
        assert np.all(K >= 0)
        np.testing.assert_allclose(K.sum(1), d[k + '_eff_total'], rtol=1e-9, atol=1e-12)
        assert np.all(d[k + '_eff_peak'] <= d[k + '_eff_total'] + 1e-12)


def test_klein_nishina_normalisation():
    def sKN(E):
        a = E / R.MC2
        return 2 * ((1 + a) / a ** 2 * (2 * (1 + a) / (1 + 2 * a) - np.log(1 + 2 * a) / a) + np.log(1 + 2 * a) / (2 * a) - (1 + 3 * a) / (1 + 2 * a) ** 2)
    for E in (100.0, 662.0, 1500.0):
        T = np.linspace(0, R.compton_edge(E), 400001)[:-1]
        assert abs(np.trapezoid(R.kn_dsdT(E, T), T) / R.MC2 / sKN(E) - 1) < 1e-4


def test_kernel_features_662():
    for k in ('nai', 'hpge'):
        r = R.response(k)
        j = np.argmin(abs(r['E_centres'] - E137))
        row = r['K'][j]
        c = r['E_centres']
        assert abs(c[np.argmax(row)] - E137) < 8
        edge = R.compton_edge(E137)
        assert row[(c > 100) & (c < edge - 40)].sum() > 0
        assert row[c > E137 + 150].sum() < 1e-6
    assert abs(R.backscatter_energy(E137) - 184.32) < 0.01
    ed = np.arange(640.0, 680.0, 0.05)               # Gaussian peak fraction within +-FWHM/2 is erf(sqrt(ln 2))
    row = R.line_row('hpge', E137, ed, nsub=2)
    c = 0.5 * (ed[1:] + ed[:-1])
    w = R.fwhm('hpge', E137) / 2
    frac = row['peak'][abs(c - E137) < w].sum() / row['peak'].sum()
    assert abs(frac - 0.7610) < 0.01


def test_dead_time_and_geometry():
    n = np.array([1e2, 1e4, 1e5])
    for k in ('nai', 'hpge'):
        tau = R.TAU_US[k] * 1e-6
        m = R.dead_time_measured(n, tau)
        assert np.all(m < n) and np.all(np.diff(m) > 0)
        np.testing.assert_allclose(R.dead_time_true(m, tau), n, rtol=1e-9)
        assert abs(R.dead_time_measured(1e12, tau) - 1 / tau) / (1 / tau) < 1e-5
        r = R.DET_RADIUS_CM[k]
        assert abs(R.solid_angle_frac_point(r, 1e-6) - 0.5) < 1e-6
        far = R.solid_angle_frac_point(r, np.array([1.0e4, 2.0e4]))
        assert abs(far[0] / far[1] - 4) < 1e-3
        g = R.geometry(k, 30.0)
        assert abs(g['sphere'] / g['point'] - 1) < 1e-3
        assert g['far_field'] > g['point']


def test_report_numbers_traceable():
    txt = open(REP, encoding='utf-8').read()
    assert '—' not in txt
    allowed = [open(SRC, encoding='utf-8').read(), '0 1 2 3 4 5 6 7 8 9 10 100 256 257 2000']
    assert orphans(txt, [JS], allowed_texts=allowed) == []
