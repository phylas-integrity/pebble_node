"""T3.1 acceptance: recompute the sequential filter, per-pass coverage and width ratio from the saved per-pass predictions."""
import json, os
import numpy as np
from posterior.t3_1.seq import likelihood, filt, rates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "results", "T3.1.json"), encoding="utf-8"))
Z = np.load(os.path.join(ROOT, "posterior", "t3_1", "t3_1_preds.npz"))


def test_json_schema():
    assert R["task"] == "T3.1" and R["scale"] == "toy" and "passed" in R["acceptance"]
    assert "—" not in open(os.path.join(ROOT, "results", "T3.1.json"), encoding="utf-8").read()
    assert R["data"]["n_spectra"] <= 10000


def test_filter_reproduces_saved():
    pas = Z["pas"]
    l, vl, fb = likelihood(Z["mu"], Z["sd"], Z["prior_a"][pas - 1], Z["prior_w"][pas - 1])
    ms, vs = filt(Z["key"], pas, l, vl, Z["prior_m"], Z["prior_v"])
    assert np.allclose(ms, Z["mu_seq"]) and np.allclose(np.sqrt(vs), Z["sd_seq"])


def test_acceptance_recomputed():
    q, y, pas = float(Z["q"]), Z["y"], Z["pas"]
    assert abs(q - 1.5826410942451907) < 1e-9
    cov_ok, ratios = [], {}
    for g in range(7):
        s = np.ones(len(y), bool) if g == 0 else pas == g
        ci = float((np.abs(y - Z["mu"])[s] <= q * Z["sd"][s]).mean())
        cs = float((np.abs(y - Z["mu_seq"])[s] <= q * Z["sd_seq"][s]).mean())
        ratios[g] = float(Z["sd_seq"][s].mean() / Z["sd"][s].mean())
        r = R["results"]["pooled" if g == 0 else "pass_%d" % g]
        assert abs(ci - r["coverage_indep"][0]) < 1e-9 and abs(cs - r["coverage_seq"][0]) < 1e-9
        assert abs(ratios[g] - r["width_ratio_seq_over_indep"][0]) < 1e-9
        cov_ok.append(0.87 <= cs <= 0.93)
        for rule, lo_i, lo_s in (("lower", Z["mu"] - q * Z["sd"], Z["mu_seq"] - q * Z["sd_seq"]),):
            _, fd, fr = rates(y[s], lo_s[s])
            assert abs(fd.sum() / max((y[s] < 160).sum(), 1) - r["false_discharge_%s_seq" % rule][0]) < 1e-9
            assert abs(fr.sum() / max((y[s] >= 160).sum(), 1) - r["false_reload_%s_seq" % rule][0]) < 1e-9
    ratio_ok = R["results"]["pooled"]["width_ratio_seq_over_indep"][1][1] < 1.0
    assert ratios[0] < 1.0
    assert bool(all(cov_ok) and ratio_ok) == R["acceptance"]["passed"]
    # acceptance is recorded honestly; this test checks the recorded verdict equals the recomputed one.


def test_ACCEPT_width_reduction_and_coverage_in_band():
    """conductor addition: the acceptance itself (fails while T3.1 fails). test_acceptance_recomputed checks the verdict is
    computed correctly; this test checks the verdict is a pass."""
    a = R["acceptance"]
    assert a["pooled_width_ratio_ci_upper_below_1"], "no width reduction"
    assert a["seq_coverage_in_band_all_groups"], f"sequential coverage out of [0.87, 0.93] in {a['failing_groups']}"
