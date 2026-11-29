"""TH.3 acceptance: bit-flip injection. Host-only (numpy/json)."""
import json
import os
import sys

import numpy as np
import pytest

from tools.orphans import orphans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "hardware", "th3")
sys.path.insert(0, H)
import emu  # noqa: E402

J = os.path.join(H, "results_TH_3.json")
KS = [1, 2, 4, 8, 16, 32, 64, 128]


@pytest.fixture(scope="module")
def res():
    return json.load(open(J, encoding="utf-8"))


def test_schema(res):
    assert res["task"] == "TH.3" and res["scale"] == "toy"
    assert res["ks"] == KS and res["sets_per_k"] == 200 and res["seed"] == 20261103
    assert res["total_stored_bits"] == 4546 * 12


def test_emulator_matches_t5_2_predictions(res):
    fx = emu.Fx(12, 4)
    D = np.load(os.path.join(ROOT, "hardware", "t5_2", "heldout_inputs.npz"))
    P = np.load(os.path.join(ROOT, "hardware", "t5_2", "preds", "w12_4_rnd_sat.npz"))
    mu, lv = emu.forward(fx, emu.load_weights(fx), D["Z"].astype(np.float64))
    assert np.array_equal(mu, P["mu"]) and np.array_equal(lv, P["lv"])
    assert res["emulator_vs_t5_2"]["n_mismatch"] == 0


def test_csim_cross_check(res):
    c = res["csim_cross_check"]
    assert len(c["sets"]) == 3 and all(s["n_mismatch"] == 0 for s in c["sets"])


def test_200_sets_per_k_and_stats_recomputed(res):
    for k in KS:
        d = np.load(os.path.join(H, "part_%d.npz" % k))
        assert d["cov"].shape == (200,) and d["sets"].shape == (200, k)
        assert all(len(set(r)) == k for r in d["sets"].tolist())
        p = res["per_k"][str(k)]
        assert p["n_sets"] == 200
        assert abs(p["median"] - float(np.median(d["cov"]))) < 1e-12
        assert abs(p["frac_below_0p85"] - float(np.mean(d["cov"] < 0.85))) < 1e-12
        assert p["p05"] <= p["median"] <= p["p95"]


def test_a_fault_set_reproduces_from_saved_bits(res):
    sys.path.insert(0, H)
    import run
    d = np.load(os.path.join(H, "part_8.npz"))
    g = d["sets"][0]
    assert abs(run.cov_of(g // 12, g % 12) - float(d["cov"][0])) < 1e-12


def test_bits_to_85_consistent_with_medians(res):
    meds = [res["per_k"][str(k)]["median"] for k in KS]
    below = [k for k, m in zip(KS, meds) if m < 0.85]
    assert res["bits_to_85"] == (below[0] if below else None)
    if below:
        assert res["bits_to_85_band_p05_p95"] == [res["per_k"][str(below[0])]["p05"], res["per_k"][str(below[0])]["p95"]]


def test_bit_class_split_present(res):
    for c in ("sign", "integer", "fraction"):
        assert res["k1_by_bit_class_stratified"][c]["n_sets"] == 200


def test_report_has_no_orphan_numbers(res):
    txt = open(os.path.join(H, "REPORT.md"), encoding="utf-8").read()
    assert "—" not in txt
    paths = [J, os.path.join(H, "csim_check.json"), os.path.join(ROOT, "results", "T5.2.json")]
    assert not orphans(txt, paths)
