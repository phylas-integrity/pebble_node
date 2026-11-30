"""TD.6 acceptance (adapted from T5.1/T5.2): structure, consistency with saved predictions, pre-registration order, report traceability."""
import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "seismic", "td6")
J = os.path.join(H, "results_TD_6.json")
Z90 = 1.6448536269514722
WIDTHS = [(16, 6), (12, 4), (10, 4), (8, 3), (6, 2)]
SL = {"test_in": slice(0, 250), "test_ood": slice(250, 750)}


@pytest.fixture(scope="module")
def r():
    return json.load(open(J, encoding="utf-8"))


@pytest.fixture(scope="module")
def d():
    return np.load(os.path.join(H, "heldout_inputs.npz"))


def cov(d, mu, lv, sl):
    s = np.exp(0.5 * lv[sl])
    return float(np.mean(np.abs(d["y"][sl] - mu[sl]) <= Z90 * s))


def test_schema_and_types(r):
    assert r["task"] == "TD.6" and r["scale"] == "toy"
    for fam in ("trn_wrap", "rnd_sat"):
        for t, i in WIDTHS:
            v = r["types"][f"{fam}_{t}_{i}"]
            assert v["total_bits"] == t and v["int_bits"] == i
            for k in SL:
                for f in ("coverage90", "rmse", "max_abs_mu_pert_over_sigma", "median_abs_mu_pert_over_sigma", "rms_mu_pert", "rms_sigma_pert"):
                    assert np.isfinite(v[k][f])
                lo, hi = v[k]["coverage90_boot95ci"]
                assert lo <= v[k]["coverage90"] <= hi
    assert "hls4ml" in r["toolchain"] and r["emulation_used"] is False


def test_preregistered_before_results():
    # the pre-registration must predate the first prediction file and the results JSON
    pre = os.path.getmtime(os.path.join(H, "prereg.md"))
    assert pre < os.path.getmtime(os.path.join(H, "preds", "w16_6_trn_wrap.npz"))
    assert pre < os.path.getmtime(os.path.join(H, "preds", "ref_wide_32_12.npz"))
    assert pre < os.path.getmtime(J)  # regenerating the JSON later only moves its mtime forward


def test_curve_recomputed_from_saved_predictions(r, d):
    for key, v in r["types"].items():
        tag = {"trn_wrap": "w%d_%d_trn_wrap", "rnd_sat": "w%d_%d_rnd_sat", "supp_trn_wrap": "x%d_%d_trn_wrap"}[v["family"]] % (v["total_bits"], v["int_bits"])
        P = np.load(os.path.join(H, "preds", tag + ".npz"))
        mu, lv = P["mu"].astype(float), P["lv"].astype(float)
        for k, sl in SL.items():
            assert cov(d, mu, lv, sl) == pytest.approx(v[k]["coverage90"], abs=1e-12)
            assert np.sqrt(np.mean((mu[sl] - d["mu_f32"][sl].astype(float)) ** 2)) == pytest.approx(v[k]["rms_mu_pert"], rel=1e-9)
            u = np.abs(mu[sl] - d["mu_f32"][sl]) / np.exp(0.5 * d["lv_f32"][sl].astype(float))
            assert u.max() == pytest.approx(v[k]["max_abs_mu_pert_over_sigma"], rel=1e-9)
            assert np.median(u) == pytest.approx(v[k]["median_abs_mu_pert_over_sigma"], rel=1e-9)


def test_float32_reproduced_and_reference(r, d):
    pub = json.load(open(os.path.join(os.environ.get("SEISMIC_TOY_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "seismic_toy")), "ml", "results_seismic.json")))
    assert r["float32"]["test_in"]["coverage90"] == pytest.approx(pub["test_in"]["coverage90"], abs=1e-9)
    assert r["float32"]["test_ood"]["coverage90"] == pytest.approx(pub["test_ood"]["coverage90"], abs=1e-9)
    assert abs(r["ref_hls_ap_fixed_32_12"]["test_in"]["coverage90"] - r["float32"]["test_in"]["coverage90"]) < 0.002


def test_ratio_definitions_and_flags(r):
    for v in r["types"].values():
        for k in SL:
            x = v[k]
            if x["rms_sigma_pert"] > 0:
                assert x["ratio_sigma"] == pytest.approx(r["float32"][k]["mean_width90"] / x["rms_sigma_pert"])
            assert x["ratio_mu"] == pytest.approx(r["float32"][k]["mean_width90"] / x["rms_mu_pert"])
            assert x["fails_drop_C2"] == (x["coverage_drop_pp"] > 3.0)
            assert x["fails_twosided_C1p"] == (abs(x["coverage_drop_pp"]) > 3.0)
            assert x["fails_band_literal_C1"] == (not (0.87 <= x["coverage90"] <= 0.93))
    for fam in ("trn_wrap", "rnd_sat"):
        for k in SL:
            first = next((t for t, i in WIDTHS if r["types"][f"{fam}_{t}_{i}"][k]["fails_drop_C2"]), None)
            assert r["first_fail"][fam][k]["fails_drop_C2"] == first


def test_acceptance_passes(r):
    a = r["acceptance"]
    assert a["passed"] is True, a


def test_report_numbers_traceable():
    sys.path.insert(0, ROOT)
    from tools.orphans import orphans
    txt = open(os.path.join(H, "REPORT.md"), encoding="utf-8").read()
    assert "\u2014" not in txt
    assert orphans(txt, [J]) == []
    for f in ("coverage_vs_bits.png", "drop_vs_pert_over_sigma.png"):
        assert os.path.getsize(os.path.join(H, "figs", f)) > 0
