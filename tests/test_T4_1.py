import json
import os

from tools.orphans import orphans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results", "T4.1.json")
REP = os.path.join(ROOT, "calibration", "calibration_report.md")


def _res():
    return json.load(open(RES, encoding="utf-8"))


def test_json_schema():
    r = _res()
    assert r["task"] == "T4.1" and r["scale"] == "toy"
    assert isinstance(r["acceptance"]["passed"], bool)


def test_clusters_disjoint_and_many_splits():
    r = _res()
    for k in ("pebble", "seismic"):
        assert r[k]["cluster_overlap_total"] == 0
        assert r[k]["n_splits"] >= 200


def test_coverage_within_1pp_after_conformal_in_distribution():
    r = _res()
    for k in ("pebble", "seismic"):
        assert r[k]["levels"] == [50, 60, 70, 80, 90, 95, 98]
        assert all(abs(g) <= 1.0 for g in r[k]["gap_after_pp"]), (k, r[k]["gap_after_pp"])
    assert r["acceptance"]["passed"]


def test_gaps_consistent_with_means():
    r = _res()
    for k in ("pebble", "seismic"):
        for L, c, g in zip(r[k]["levels"], r[k]["coverage_after_mean_pct"], r[k]["gap_after_pp"]):
            assert abs((c - L) - g) < 1e-6


def test_seismic_reproduces_96_4():
    r = _res()
    assert abs(r["seismic_reproduction"]["reproduced_coverage90_odd_pct"] - 96.4) < 1e-6
    assert r["seismic_reproduction"]["match"]


def test_decomposition_sums():
    d = _res()["decomposition"]
    assert abs(sum(b["contribution_to_overcoverage_pp"] for b in d["bins"]) - d["overcoverage_pp"]) < 1e-6
    assert abs(d["sum_bin_contributions_pp"] - d["overcoverage_pp"]) < 1e-6
    assert d["global_rms_z"] < 1.0   # sigma inflated overall


def test_report_numbers_traceable_and_figs():
    t = open(REP, encoding="utf-8").read()
    assert chr(0x2014) not in t
    assert not orphans(t, [RES]), orphans(t, [RES])
    for f in ("reliability_pebble.png", "reliability_seismic.png", "sigma_vs_residual_by_d.png"):
        p = os.path.join(ROOT, "calibration", "figs", f)
        assert os.path.getsize(p) > 5000
        assert f in t


def test_report_has_explanation_paragraph():
    t = open(REP, encoding="utf-8").read()
    sec = t.split("## Where the building's 96.4 % comes from")[1].split("\n## ")[0]
    para = sec.split("One paragraph.")[1].split("\n\n")[0]
    assert len(para.split()) >= 80 and "variance head" in para and "6.4" in para
