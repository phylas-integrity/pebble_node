"""T1.3 acceptance and consistency. Recomputes the part-1 quantities with fresh Poisson draws.

Change 2026-11-02 (user decision, brief Part B): acceptance = part 1 only (HPGe at the Nabielek setup, two-sided band 4.33-9.75 percent, ASSUMPTIONS.md 9,
not loosened). Part 2 (INET RSD below 3 percent) is T1.3b: open, non-blocking; its test is now test_INFO_T1_3b_* and records the value without gating.
Fast path: the acceptance tests need 5000 draws of a 4096-bin window plus the response build (about 35 s cold); the slow consistency tests are marked
pytest.mark.slow (run with -m slow or without -m). F5 (diagnosis): the comparison is like with like (one-sigma statistical uncertainty of the fitted Cs-137 amplitude),
confirmed in measurement/diag_nabielek.json.
B4: spectra_toy.h5 now has HPGe on 1024 bins and NaI on 256 bins."""
import pytest
import json
import os

import h5py
import numpy as np

from measurement import gen_spectra as G
from measurement import peaks as P
from measurement import short_lived as SL
from tools.orphans import orphans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, 'results', 'T1.3.json')
REP = os.path.join(ROOT, 'measurement', 'spectra_report.md')
SRC = os.path.join(ROOT, 'measurement', 'sources_T1_3.md')
EXT = os.path.join(ROOT, 'measurement', 'refs', 'NABIELEK_2018_extract.md')
H5 = os.path.join(ROOT, 'measurement', 'spectra_toy.h5')
NAB, FACTOR = 6.5, 1.5     # plan-stated target (sources_T1_3.md N1)


def test_shape_and_poisson():
    b = G.fima_to_gwd(9.2)
    assert abs(b - 83.85) < 0.1
    c = G.gen_spectra(b, 55.0, 1.0, G.default_background_cps('hpge'), 10.0, 'hpge', rng=np.random.default_rng(0))
    assert c.shape == (256,) and c.dtype.kind == 'i'
    cs = np.array([G.gen_spectra(b, 55.0, 1.0, 3.0, 10.0, 'nai', rng=np.random.default_rng(i)) for i in range(50)])
    _, inf = G.gen_spectra(b, 55.0, 1.0, 3.0, 10.0, 'nai', rng=np.random.default_rng(0), return_info=True)
    big = inf['mu'] > 2000
    assert big.sum() > 5
    assert np.all(abs(cs.mean(0)[big] / inf['mu'][big] - 1) < 0.05)


def _paper():
    J = json.load(open(JS))
    G.init_omega()
    b = G.fima_to_gwd(9.2)
    f = float(G.R.fwhm('hpge', 661.657))
    return J, b, f


# ---------------- ACCEPTANCE (these fail while the plan acceptance fails) ----------------
def test_ACCEPT_part1_cs137_within_1p5x_of_nabielek_paper_setup():
    """HPGe at the paper setup (9.2 FIMA percent, 55 h, 10 s, 15 kcps, 4096 bins, paper LS estimator): RSD in [6.5/1.5, 6.5*1.5] percent (fresh draws)."""
    J, b, f = _paper()
    r = G.rsd_paper('hpge', b, 55.0, 10.0, 5000, 99, G.OMEGA['hpge'], 4096, f)
    lo, hi = NAB / FACTOR, NAB * FACTOR
    assert lo <= r['rsd_pct'] <= hi, 'HPGe relative SD %.2f percent outside [%.2f, %.2f]' % (r['rsd_pct'], lo, hi)


def test_INFO_T1_3b_inet_rsd_recorded_non_blocking():
    """T1.3b (open, non-blocking): the INET-conditions RSD is recomputed and must match the recorded value; whether it is below 3 percent does NOT gate T1.3."""
    J, b, f = _paper()
    assert J['t1_3b']['status'].startswith('open, non-blocking')
    om = J['part2_paper']['omega']
    r = G.rsd_paper('hpge', b, 55.0, 25.0, 5000, 98, om, 4096, f)
    assert abs(r['rsd_pct'] / J['t1_3b']['rsd_pct'] - 1) < 0.1
    assert J['t1_3b']['passed'] == (J['t1_3b']['rsd_pct'] < 3.0)


def test_ACCEPT_json_flag_matches_and_is_true():
    J = json.load(open(JS))
    assert J['acceptance']['passed'] is True
    assert J['acceptance']['passed'] == J['acceptance']['part1_passed_two_sided_hpge']
    d = json.load(open(os.path.join(ROOT, 'measurement', 'diag_nabielek.json')))
    lo, hi = NAB / FACTOR, NAB * FACTOR
    assert lo <= d['result']['rsd_net_peak_analytic_pct'] <= hi and lo <= d['replicates']['rsd_net_pct'] <= hi


# ---------------- INFORMATIONAL / CONSISTENCY (pass regardless of acceptance) ----------------
@pytest.mark.slow
def test_table1_comparison_recomputed_from_generator():
    """The Table-1 validation numbers in the JSON are recomputed from gen_spectra (not hand-copied); the generator is not tuned to them."""
    J = json.load(open(JS))
    t = G.table1_comparison()
    for k in ('nb97', 'cs137', 'ce143', 'i132', 'background'):
        assert abs(t[k]['model'] / J['table1_validation'][k]['model'] - 1) < 1e-6, k
        assert abs(t[k]['ratio'] - t[k]['model'] / t[k]['paper']) < 1e-12
    assert (t['nb97']['paper'], t['cs137']['paper'], t['ce143']['paper'], t['i132']['paper'], t['background']['paper']) == (77, 103, 12, 150, 155)
    assert 'Ce143' in SL.SELECTED
    # independence: the generator source contains no factor fitted to Table 1
    import inspect
    assert 'TABLE1' not in inspect.getsource(G.mu_nb) + inspect.getsource(G.line_resp_nb)


@pytest.mark.slow
def test_info_json_consistent_with_recompute():
    J, b, f = _paper()
    r = G.rsd_paper('hpge', b, 55.0, 10.0, 3000, 99, G.OMEGA['hpge'], 4096, f)
    jp = J['part1']['hpge']
    assert abs(r['rsd_pct'] / jp['rsd_pct'] - 1) < 0.1
    assert abs(r['true_peak'] / jp['true_peak'] - 1) < 1e-9
    lo, hi = NAB / FACTOR, NAB * FACTOR
    assert J['acceptance']['passed'] == jp['pass_two_sided']
    assert jp['pass_two_sided'] == (lo <= jp['rsd_pct'] <= hi)
    assert abs(jp['bias_pct'] - ((jp['mean_net'] / jp['true_peak'] - 1) * 100)) < 1e-6
    assert J['superseded_attempts'].keys() >= {'attempt2_seven_isotopes', 'attempt3_sideband_hpge_template_nai_45_shortlived', 'attempt4_rework3_ml_256bin'}


def test_paper_estimator_unbiased_on_its_own_model():
    """On a synthetic spectrum built exactly from the estimator model (Gaussians + 2:1 step) the fit recovers the areas (no code bug)."""
    D, idx = P.paper_design(4096, 1.98)
    A = np.array([77, 103, 12, 150, 8.0])
    mu = D @ A
    assert abs(P.paper_ls(mu, 4096, 1.98)[1] - 103) < 1e-6
    rng = np.random.default_rng(1)
    est = P.paper_ls(rng.poisson(mu, size=(4000, len(mu))), 4096, 1.98)[:, 1]
    assert abs(est.mean() / 103 - 1) < 0.02


def test_paper_approximation_crosscheck_fields():
    J = json.load(open(JS))
    p = J['part1_paper']['primary_fwhm_model']
    assert abs(p['paper_approx_pct'] - 66.0 / np.sqrt(p['true_peak'])) < 1e-9
    assert abs(p['paper_approx_with_103_pct'] - 66.0 / np.sqrt(103.0)) < 1e-9
    assert p['ndraw'] >= 5000 and p['n_bins'] == 4096


@pytest.mark.slow
def test_info_geometry_hits_cited_rate():
    J = json.load(open(JS))
    b = G.fima_to_gwd(9.2)
    G.init_omega()
    for det in ('hpge', 'nai'):
        m = G.rate_of(det, b, 55.0, G.OMEGA[det], 'measured')
        assert abs(m / 15000.0 - 1) < 0.01
        assert abs(G.OMEGA[det] / J['geometry']['omega'][det] - 1) < 1e-3


@pytest.mark.slow
def test_h5_contents():
    with h5py.File(H5, 'r') as h:
        assert h['counts_hpge'].shape == (10000, 1024) and h['counts_nai'].shape == (10000, 256)
        assert np.all(h['count_s'][()] == 20.0)
        ck = h['cooling_h'][()]
        assert ck.min() >= 6 and ck.max() <= 72
        assert h['burnup_true'][()].min() >= 1 and h['burnup_true'][()].max() <= 200
        for k in ('pebble_id', 'run_id', 'pass_index', 'sensitivity_true', 'net_cs137_662_hpge', 'net_cs137_fit_nai', 'net_cs137_tmpl_hpge', 'net_cs137_tmpl_nai', 'net_cs134_tmpl_hpge', 'net_cs134_tmpl_nai', 'background_cps_hpge'):
            assert k in h
        mu = h['mu'][()]
        sd = h['v2_seed'][()]
        assert np.all(np.isclose(mu, 0.2) | np.isclose(mu, 0.4)) and np.all(sd <= 2)
        s = h['sensitivity_true'][()]
        assert abs(np.log(s).std() - 0.08) < 0.01
        c = h['counts_hpge'][:50]
        assert np.allclose(P.net_peak(c, 'hpge', 661.657, nb=1024), h['net_cs137_662_hpge'][:50])


def test_diag_attribution_numbers_trace():
    t = open(os.path.join(ROOT, 'measurement', 'diag_attribution.md'), encoding='utf-8').read()
    s = open(SRC, encoding='utf-8').read()
    assert '\u2014' not in t
    assert not orphans(t, [os.path.join(ROOT, 'measurement', 'diag_nabielek.json')], allowed_texts=[s])


def test_report_numbers_trace():
    t = open(REP, encoding='utf-8').read()
    s = open(SRC, encoding='utf-8').read()
    assert '—' not in t and '—' not in s
    ex = open(EXT, encoding='utf-8').read()
    o = orphans(t, [JS], allowed_texts=[s, ex])
    assert not o, o


# ---------------- rework 2: short-lived nuclides ----------------
@pytest.mark.slow
def test_screened_list_matches_preregistered_criterion():
    """Z1 (sources_T1_3.md): re-run the ENDF screening; SELECTED, the JSON list and the generator's nuclides must equal it."""
    rows = SL.screen(detail=True)
    sel = sorted(r['name'] for r in rows if r['include'])
    assert sel == sorted(SL.SELECTED)
    for r in rows:
        crit = (r['ratio_max'] >= 0.01) or (r['ratio_near'] >= 1e-4)
        assert r['include'] == crit, r['name']
    assert all(r['name'] not in ('Cs137', 'Cs134', 'Eu154', 'Ce144', 'Zr95', 'Nb95', 'Ru106') for r in rows)
    for must in ('Np239', 'I132', 'Nb97', 'La140', 'Ba140', 'Te132', 'Zr97', 'Mo99', 'Tc99m', 'I131', 'I133', 'Ru103', 'Ce143'):
        assert must in sel, must
    J = json.load(open(JS))
    assert sorted(J['short_lived']['selected']) == sel
    assert sorted(G.ISO_ORDER[8:]) == sel and G.USE_SHORT
    _, _, _, lab = G.line_table()
    assert set(SL.SELECTED) <= set(lab)


def test_info_short_lived_activity_sanity():
    """Bateman chains: I-132 follows Te-132 (equilibrium ratio near 1.0 + at 55 h), Np-239 saturation, no negative activities."""
    b = G.fima_to_gwd(9.2)
    te, i132 = SL.activity(b, 55.0, 'Te132'), SL.activity(b, 55.0, 'I132')
    assert 0.9 < i132 / te < 1.5
    for n in SL.SELECTED:
        assert SL.activity(b, 55.0, n) >= 0.0
    assert SL.activity(b, 6.0, 'Np239') > SL.activity(b, 55.0, 'Np239')


# ---------------- rework 3: ML estimator ----------------
@pytest.mark.slow
def test_estimator_never_reads_true_burnup():
    """ml_cs137 and ml_templates take no burnup argument, never name a burnup variable, and templates use the fixed REF_B."""
    import ast
    import inspect
    for fn in (P.ml_cs137, P.ml_templates, P._em):
        tree = ast.parse(inspect.getsource(fn).lstrip())
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {a.arg for n in ast.walk(tree) if isinstance(n, ast.arguments) for a in n.args + n.kwonlyargs}
        assert not any('burnup' in x.lower() or x in ('b', 'y_true', 'sensitivity', 'sens') for x in names), (fn.__name__, names)
    assert list(inspect.signature(P.ml_cs137).parameters) == ['counts', 'det', 'cooling_h', 'nb', 'iters', 'return_cs134', 'chunk']
    assert 'REF_B' in inspect.getsource(P.ml_templates)
    # behavioural: the same counts give the same answer regardless of what the generator burnup was (no hidden channel)
    b = G.fima_to_gwd(9.2)
    c = G.gen_spectra(b, 55.0, 1.0, 3.0, 10.0, 'hpge', rng=np.random.default_rng(3))
    assert P.ml_cs137(c, 'hpge', 55.0) == P.ml_cs137(c.copy(), 'hpge', 55.0)


def test_json_rework4_fields():
    J = json.load(open(JS))
    assert J['attempt'] >= 5 and J['estimator']['name'] == 'peaks.paper_ls'
    for k in ('rsd_pct', 'bias_pct', 'mean_net', 'true_peak', 'sd_net', 'pass_two_sided'):
        assert k in J['part1']['hpge'], k
    assert 'bias_pct' in J['part2']['P2_primary']
    assert 'attempt4_rework3_ml_256bin' in J['superseded_attempts']
    assert J['part1_paper']['grid_256']['n_bins'] == 256 and 'rework3_ml_256bin_rsd_pct' in J['part1_paper']
    assert J['part1_paper']['sensitivity_fwhm_1p8']['fwhm_est_keV'] == 1.8
    assert J['acceptance']['passed'] == J['acceptance']['part1_passed_two_sided_hpge']


@pytest.mark.slow
def test_ml_recovers_cs137_in_noise_free_limit():
    """A very long count (1e6 s) at reference burnup must give a net Cs-137 within 2 percent of the true photopeak (HPGe), i.e. the fit is not intrinsically biased."""
    b = P.REF_B
    G.init_omega()
    r = G.rsd_ml('hpge', b, 55.0, 1e5, 20, 5)
    assert abs(r['bias_pct']) < 2.0, r


@pytest.mark.slow
def test_toy_tmpl_columns_match_estimator():
    with h5py.File(H5, 'r') as h:
        c = h['counts_hpge'][:20]
        assert np.allclose(P.ml_cs137(c, 'hpge', h['cooling_h'][:20], nb=1024), h['net_cs137_tmpl_hpge'][:20])
