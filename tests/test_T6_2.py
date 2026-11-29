"""T6.2 acceptance: table complete with CIs, labels, verdict consistent, and a named cadence or "not achievable" with numbers."""
import json, os, re, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES = os.path.join(ROOT, "monitoring", "t6_2", "results_T6_2.json")
MD = os.path.join(ROOT, "monitoring", "t6_2", "REPORT.md")
DESIGN = os.path.join(ROOT, "monitoring", "t6_2", "DESIGN.md")


@pytest.fixture(scope="module")
def r():
    return json.load(open(RES))


def test_design_written_before_results():
    assert os.path.getmtime(DESIGN) < os.path.getmtime(RES)


def test_schema_and_table_complete(r):
    assert r["task"] == "T6.2" and r["scale"] == "toy" and r["spectrum_model"] == "unreconciled" and r["acceptance"]["passed"] is True
    rows = r["table"]
    assert {(x["throughput"], x["cadence"]) for x in rows} == {(t, c) for t in (1020, 3800) for c in ("1/h", "1/shift", "1/day")}
    for x in rows:
        assert x["h"] is not None
        lo, hi = x["fpr_ci"]; assert lo <= x["fpr_per_day"] <= hi
        for key in ("offsets", "offsets_burnup_scale"):
            assert [o["offset"] for o in x[key]] == [0.03, 0.05, 0.10]
            for o in x[key]:
                lo, hi = o["tpr_ci"]; assert lo <= o["tpr"] <= hi
                if o["n_detected"]:
                    lo, hi = o["delay_ci"]; assert lo <= o["delay_mean_pebbles"] <= hi
        assert x["baseline_zero_offset"]["offset"] == 0.0


def test_verdict_consistent(r):
    for key, mk, nk in (("offsets", "meets_criterion", "named_cadence"), ("offsets_burnup_scale", "meets_criterion_burnup_scale", "named_cadence_burnup_scale")):
        meets = {}
        for c in ("1/h", "1/shift", "1/day"):
            ok = True
            for t in (1020, 3800):
                x = [y for y in r["table"] if y["cadence"] == c and y["throughput"] == t][0]
                t5 = [o for o in x[key] if o["offset"] == 0.05][0]
                ok &= t5["tpr"] >= 0.95 and x["fpr_ci"][1] <= 0.1
            meets[c] = bool(ok)
        assert meets == r[mk]
        if any(meets.values()):
            assert r[nk] in meets and meets[r[nk]]
        else:
            assert r[nk] is None
    assert r["acceptance"]["achievable"] == (r["named_cadence"] is not None)


def test_acceptance_named_or_not_achievable_with_numbers(r):
    txt = open(MD, encoding="utf-8").read()
    if r["named_cadence"]:
        assert f"Cadence {r['named_cadence']} meets" in txt
    else:
        assert "Not achievable" in txt
        assert re.search(r"TPR \d\.\d{3} \[\d\.\d{3}, \d\.\d{3}\]", txt)


def test_report_traces(r):
    from tools.orphans import orphans
    t = open(MD, encoding="utf-8").read()
    assert "—" not in t and "–" not in t
    assert not orphans(t, [RES, os.path.join(ROOT, "results", "T6.1.json")])


def test_fpr_spot_recompute(r):
    from monitoring.t6_2 import sim
    M = sim.Model()
    assert M.k == pytest.approx(r["design_params"]["k"])
    x = [y for y in r["table"] if y["cadence"] == "1/h" and y["throughput"] == 1020][0]
    n = sim.fpr_sim(M, x["h"], M.k, 1020, x["interval_pebbles"], 600, np.random.default_rng(99))
    assert n.sum() / 600 <= 0.1 + 3 * np.sqrt(0.1 / 600)


# ---- F5 audit tests (new; existing tests unchanged) ----
AUD = os.path.join(ROOT, "monitoring", "t6_2", "audit_F5.json")
AUDMD = os.path.join(ROOT, "monitoring", "t6_2", "AUDIT_F5.md")


def test_audit_f5_schema_and_labels():
    a = json.load(open(AUD))
    assert a["scale"] == "toy" and a["spectrum_model"] == "unreconciled"
    assert a["answer"]["rerun_needed"] is False and a["verdict_changes"] is False
    assert a["reproduction_all_identical"] is True
    assert a["instrumentation_t61"]["s_meas_changes_after_onset"] == 0
    assert a["instrumentation_t62"]["ratio_uses_s_meas"] is False


def test_audit_f5_matches_stored_results(r):
    a = json.load(open(AUD)); t1 = json.load(open(os.path.join(ROOT, "results", "T6.1.json")))
    for key, src in (("true_only_t62_ratio", r["table"]), ("true_only_t61_cs137", t1["table"])):
        for row in a[key]:
            s = [x for x in src if x["throughput"] == row["throughput"] and x["cadence"] == row["cadence"]][0]
            assert row["fpr_per_day"] == s["fpr_per_day"] and row["h"] == s["h"]
            assert [(o["offset"], o["tpr"], o["tpr_ci"]) for o in row["offsets"]] == [(o["offset"], o["tpr"], o["tpr_ci"]) for o in s["offsets"]]
    assert a["verdict_t62_named_cadence"] == r["named_cadence"] and a["verdict_t61_named_cadence"] == t1["named_cadence"]


def test_audit_f5_burnup_results_untouched(r):
    assert [o["offset"] for x in r["table"] for o in x["offsets_burnup_scale"]][:3] == [0.03, 0.05, 0.10]
    assert "offsets_burnup_scale" in r["table"][0]


def test_audit_f5_report_traces():
    from tools.orphans import orphans
    t = open(AUDMD, encoding="utf-8").read()
    assert "—" not in t and "–" not in t
    assert not orphans(t, [AUD], allowed_texts=[open(AUD).read()])
