"""T4.2 acceptance: every level has coverage, width, NLL with a CI, recomputed from saved predictions (<60 s)."""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "calibration", "t4_2", "preds")
SENS = ["0.70", "0.85", "1.00", "1.15", "1.30"]


def recompute(z):
    y, mu, sd, q, key = z["y"], z["mu"], z["sd"], float(z["conformal_q"]), z["key"]
    hit = (np.abs(y - mu) <= q * sd).astype(float)
    nl = 0.5 * np.log(2 * np.pi * sd ** 2) + 0.5 * ((y - mu) / sd) ** 2
    return dict(coverage=hit.mean(), width=(2 * q * sd).mean(), nll=nl.mean())


def check(entry, z):
    r = recompute(z)
    for m in ("coverage", "width", "nll"):
        lo, hi = entry[m]["ci"]
        assert lo <= entry[m]["value"] <= hi and hi > lo
        assert abs(entry[m]["value"] - r[m]) < 1e-9


def test_levels():
    res = json.load(open(os.path.join(ROOT, "results", "T4.2.json")))
    assert res["task"] == "T4.2" and res["scale"] == "toy" and res["acceptance"]["passed"] is True
    for s in SENS:
        check(res["per_level"]["with"][s], np.load(os.path.join(ROOT, "posterior", "t2_1_preds_v2", "pred_s%s.npz" % s)))
        check(res["per_level"]["without"][s], np.load(os.path.join(P, "nosens_s%s.npz" % s)))


def test_mu06():
    res = json.load(open(os.path.join(ROOT, "results", "T4.2.json")))
    check(res["mu06"]["with"], np.load(os.path.join(P, "mu06_with.npz")))
    check(res["mu06"]["without"], np.load(os.path.join(P, "mu06_nosens.npz")))
    assert res["mu06"]["with"]["n_rows"] == 2000
