"""T5.2 acceptance: hls4ml bit-width sweep. Host-only (numpy/json); reads saved per-width predictions."""
import json
import os

import numpy as np
import pytest

from tools.orphans import orphans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "hardware", "t5_2")
J = os.path.join(ROOT, "results", "T5.2.json")
Z90 = 1.6448536269514722
WIDTHS = [(16, 6), (12, 4), (10, 4), (8, 3), (6, 2)]


@pytest.fixture(scope="module")
def res():
    return json.load(open(J, encoding="utf-8"))


@pytest.fixture(scope="module")
def data():
    return np.load(os.path.join(H, "heldout_inputs.npz"))


def cov(d, mu, lv):
    m = mu * float(d["ys"]) + float(d["ym"])
    s = np.exp(0.5 * lv) * float(d["ys"])
    return float(np.mean((d["y"] >= m - Z90 * s) & (d["y"] <= m + Z90 * s)))


def test_schema_and_acceptance(res):
    assert res["task"] == "T5.2" and res["scale"] == "toy"
    assert res["acceptance"]["passed"] is True
    assert res["hls4ml"]["hls4ml"] and res["hls4ml"]["io_type"] == "io_parallel" and res["hls4ml"]["reuse_factor"] == 1


def test_float32_reproduced(res, data):
    assert abs(res["float32"]["coverage90"] - 0.8887140287769785) < 1e-9
    assert abs(cov(data, data["mu_f32"].astype(float), data["lv_f32"].astype(float)) - res["float32"]["coverage90"]) < 1e-12
    assert res["n_heldout"] == 8896


def test_five_widths_curve_recomputed_from_saved_predictions(res, data):
    for fam in ("trn_wrap", "rnd_sat"):
        for t, i in WIDTHS:
            r = res["widths"][f"{fam}_{t}_{i}"]
            assert r["total_bits"] == t and r["int_bits"] == i
            P = np.load(os.path.join(H, "preds", f"w{t}_{i}_{fam}.npz"))
            assert abs(cov(data, P["mu"].astype(float), P["lv"].astype(float)) - r["coverage90"]) < 1e-12
            lo, hi = r["coverage90_cluster_ci"]
            assert lo <= r["coverage90"] <= hi
            assert np.isfinite(r["rms_mu_pert_std"]) and np.isfinite(r["rms_sigma_rel_pert"])


def test_toolchain_reference_is_float32_equivalent(res):
    assert abs(res["ref_hls_ap_fixed_32_12"]["coverage90"] - res["float32"]["coverage90"]) < 0.002


def test_failure_verdict_follows_preregistered_criteria(res):
    f32 = res["float32"]["coverage90"]
    for fam in ("trn_wrap", "rnd_sat"):
        first_band = first_drop = None
        for t, i in WIDTHS:
            r = res["widths"][f"{fam}_{t}_{i}"]
            band = not (0.87 <= r["coverage90"] <= 0.93)
            drop = (f32 - r["coverage90"]) > 0.03
            assert r["fails_band"] == band and r["fails_drop"] == drop
            if band and first_band is None:
                first_band = t
            if drop and first_drop is None:
                first_drop = t
        assert res["first_fail"][fam]["band_bits"] == first_band
        assert res["first_fail"][fam]["drop_bits"] == first_drop
    # monotone sanity of perturbation with narrowing width (rounding family, until saturation dominates)
    p = [res["widths"][f"rnd_sat_{t}_{i}"]["rms_mu_pert_std"] for t, i in WIDTHS]
    assert p == sorted(p)


def test_resources_labelled_and_consistent(res):
    assert res["resources_note"] == "analytic, not synthesis"
    for t, i in WIDTHS:
        tot = res["resources_analytic"][f"w{t}_{i}"]["totals"]
        assert tot["mults_total"] == 3 * 64 + 64 * 64 + 64 * 2
        assert tot["mults_nonzero"] <= tot["mults_total"]


def test_figure_and_report(res):
    assert os.path.getsize(os.path.join(H, "figs", "coverage_vs_bits.png")) > 10_000
    rep = open(os.path.join(H, "report.md"), encoding="utf-8").read()
    assert "—" not in rep
    assert "analytic, not synthesis" in rep.lower() and "Pre-registration" in rep
    assert rep.index("Pre-registration") < rep.index("Primary sweep")
    allowed = [open(os.path.join(H, "prereg.md"), encoding="utf-8").read(),
               open(os.path.join(H, "report_constants.txt"), encoding="utf-8").read()]
    assert orphans(rep, [J], allowed_texts=allowed) == []
