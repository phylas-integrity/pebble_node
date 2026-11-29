"""T2.1 acceptance: recompute 90% conformal coverage from saved predictions at the five sensitivities; must lie in [0.87, 0.93]."""
import json, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = (0.70, 0.85, 1.00, 1.15, 1.30)


def _load(s):
    return np.load(os.path.join(ROOT, "posterior", "t2_1_preds_v2" if os.path.exists(os.path.join(ROOT, "results", "T2.1.json")) and json.load(open(os.path.join(ROOT, "results", "T2.1.json"))).get("attempt") == 2 else "t2_1_preds", "pred_s%.2f.npz" % s))


def test_json_schema():
    r = json.load(open(os.path.join(ROOT, "results", "T2.1.json")))
    assert r["task"] == "T2.1" and r["scale"] == "toy" and "passed" in r["acceptance"]
    assert "—" not in open(os.path.join(ROOT, "results", "T2.1.json"), encoding="utf-8").read()


def test_test_sets_ready():
    r = json.load(open(os.path.join(ROOT, "posterior", "testsets", "READY.json")))
    assert len(r["files"]) == 5 and r["n_rows"] > 0


def test_coverage_recomputed_in_band():
    r = json.load(open(os.path.join(ROOT, "results", "T2.1.json")))
    ok = []
    for s in S:
        z = _load(s)
        assert len(z["y"]) == r["per_sensitivity"]["%.2f" % s]["n"]
        cov = float((np.abs(z["y"] - z["mu"]) <= float(z["conformal_q"]) * z["sd"]).mean())
        assert abs(cov - r["per_sensitivity"]["%.2f" % s]["coverage_conformal"]) < 1e-9
        ok.append(0.87 <= cov <= 0.93)
    assert all(ok) == r["acceptance"]["passed"]
    assert all(ok), "coverage outside [0.87,0.93] at some sensitivity"
