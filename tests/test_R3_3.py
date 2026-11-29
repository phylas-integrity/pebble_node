"""R3.3 acceptance: JSON schema, diagnosis predates refit output, and the acceptance itself (FAILS while any pass is out of band)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "posterior", "r3_3")
R = json.load(open(os.path.join(D, "results_R3_3.json"), encoding="utf-8"))
G = json.load(open(os.path.join(D, "diagnosis.json"), encoding="utf-8"))
BAND = (0.87, 0.93)


def test_json_schema():
    assert R["task"] == "R3.3" and R["scale"] == "toy"
    assert G["cal"]["rho_ci95"][0] < G["cal"]["rho"] < G["cal"]["rho_ci95"][1]
    assert R["rho"]["used_in_refit"] == G["cal"]["rho"] and R["test_evaluations"] == 1
    for f in ("results_R3_3.json", "REPORT.md", "DIAGNOSIS.md", "diagnosis.json"):
        assert "—" not in open(os.path.join(D, f), encoding="utf-8").read()
    assert set(R["results"]) == {"pooled"} | {"pass_%d" % k for k in range(1, 7)}


def test_condition_consistent():
    assert R["condition"]["refit_run"] == (G["cal"]["rho_ci95"][0] > 0 or G["cal"]["rho_ci95"][1] < 0)


def test_diagnosis_predates_refit():
    m = lambda f: os.path.getmtime(os.path.join(D, f))
    assert m("diagnosis.json") < m("results_R3_3.json") and m("DIAGNOSIS.md") < m("results_R3_3.json")


def test_verdict_matches_recorded():
    bad = [k for k, r in R["results"].items() if not (BAND[0] <= r["coverage_refit"][0] <= BAND[1])]
    assert bad == R["acceptance"]["failing_groups"]
    assert R["acceptance"]["passed"] == (not bad and R["acceptance"]["pooled_width_ratio_ci_upper_below_1"])


def test_ACCEPT_coverage_in_band_every_pass():
    """Acceptance: 90% coverage in [0.87, 0.93] at every pass 1-6 (fails while T3.1 is failed)."""
    bad = {k: R["results"][k]["coverage_refit"][0] for k in ["pass_%d" % i for i in range(1, 7)]
           if not (BAND[0] <= R["results"][k]["coverage_refit"][0] <= BAND[1])}
    assert not bad, f"coverage out of [0.87, 0.93]: {bad}"


def test_completion_F6_matches_recompute():
    """completion_F6.json equals a fresh recompute from the saved predictions, agrees with results_R3_3.json, and has no em dashes."""
    import numpy as np
    from posterior.r3_3.completion_F6 import compute
    J = json.load(open(os.path.join(D, "completion_F6.json"), encoding="utf-8"))
    assert J["scale"] == "toy" and J["spectrum_model"] == "unreconciled" and J["new_test_evaluations"] == 0
    C = compute()
    for k, v in C["results"].items():
        for f, x in v.items():
            assert np.allclose(np.ravel(_flat(x)), np.ravel(_flat(J["results"][k][f])), atol=1e-12), (k, f)
        assert abs(v["coverage_refit_bootstrap"][0] - R["results"][k]["coverage_refit"][0]) < 1e-12
    for f in ("completion_F6.json", "COMPLETION_F6.md"):
        assert "—" not in open(os.path.join(D, f), encoding="utf-8").read()


def _flat(x):
    return [float(a) for a in (sum(map(_flat, x), []) if isinstance(x, list) else [x])]
