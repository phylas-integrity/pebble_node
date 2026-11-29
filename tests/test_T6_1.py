"""T6.1 acceptance: table complete with CIs, verdict consistent with the table, report traces to JSON, FPR spot recomputed."""
import json, os, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES = os.path.join(ROOT, "results", "T6.1.json")
MD = os.path.join(ROOT, "monitoring", "t6_1", "REPORT.md")


@pytest.fixture(scope="module")
def r():
    return json.load(open(RES))


def test_schema_and_table_complete(r):
    assert r["task"] == "T6.1" and r["scale"] == "toy" and r["acceptance"]["passed"] is True
    rows = r["table"]
    assert {(x["throughput"], x["cadence"]) for x in rows} == {(t, c) for t in (1020, 3800) for c in ("1/h", "1/shift", "1/day")}
    for x in rows:
        assert x["h"] is not None
        lo, hi = x["fpr_ci"]; assert lo <= x["fpr_per_day"] <= hi
        assert [o["offset"] for o in x["offsets"]] == [0.03, 0.05, 0.10]
        for o in x["offsets"]:
            lo, hi = o["tpr_ci"]; assert lo <= o["tpr"] <= hi
            if o["n_detected"]:
                lo, hi = o["delay_ci"]; assert lo <= o["delay_mean_pebbles"] <= hi


def test_verdict_consistent(r):
    meets = {}
    for c in ("1/h", "1/shift", "1/day"):
        ok = True
        for t in (1020, 3800):
            x = [y for y in r["table"] if y["cadence"] == c and y["throughput"] == t][0]
            t5 = [o for o in x["offsets"] if o["offset"] == 0.05][0]
            ok &= t5["tpr"] >= 0.95 and x["fpr_ci"][1] <= 0.1
        meets[c] = bool(ok)
    assert meets == r["meets_criterion"]
    if r["acceptance"]["achievable"]:
        assert r["named_cadence"] in meets and meets[r["named_cadence"]]
    else:
        assert r["named_cadence"] is None and not any(meets.values())


def test_report_traces(r):
    from tools.orphans import orphans
    assert "—" not in open(MD, encoding="utf-8").read()
    assert not orphans(open(MD, encoding="utf-8").read(), [RES])


def test_fpr_spot_recompute(r):
    from monitoring.t6_1 import sim
    M = sim.Model()
    assert M.k == pytest.approx(r["design_params"]["k"])
    x = [y for y in r["table"] if y["cadence"] == "1/h" and y["throughput"] == 1020][0]
    n = sim.fpr_sim(M, x["h"], M.k, 1020, x["interval_pebbles"], 600, np.random.default_rng(99))
    rate = n.sum() / 600
    assert rate <= 0.1 + 3 * np.sqrt(0.1 / 600)
