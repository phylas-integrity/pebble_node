"""T5.1 acceptance: results JSON complete and consistent, report numbers trace, one quantised model recomputed."""
import json, os, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results", "T5.1.json")
H = os.path.join(ROOT, "hardware", "t5_1")


@pytest.fixture(scope="module")
def r():
    return json.load(open(RES))


def test_schema_and_table(r):
    assert r["task"] == "T5.1" and r["scale"] == "toy"
    main = [c for c in r["cells"] if not c["extra"]]
    assert len(main) == 9
    assert {(c["model"], c["method"]) for c in main} == {(m, k) for m in ("v2", "r5.0", "r2.4") for k in ("dynamic", "static", "qat")}
    for c in r["cells"]:
        assert np.isfinite([c["rms_mu_perturbation"], c["rms_sigma_perturbation"], c["ratio_width_over_sigma_pert"], c["coverage_drop_pp"]]).all()
        assert c["ratio_width_over_sigma_pert"] == pytest.approx(c["mean_width90_float"] / c["rms_sigma_perturbation"])
        lo, hi = c["coverage_drop_pp_ci95_cluster"]
        assert lo <= c["coverage_drop_pp"] <= hi
        assert (c["n_calibration_samples"] == 1000) == (c["method"] == "static")
        assert (c["qat_epochs"] == 10) == (c["method"] == "qat")
    assert r["acceptance"]["passed"] is True


def test_widths_near_targets(r):
    for k in ("v2", "r5.0", "r2.4"):
        m = r["models"][k]
        assert abs(m["achieved_width90_float"] / m["target_width"] - 1) <= 0.15


def test_rule_statement_consistent(r):
    R = r["rule"]
    drops = [c["coverage_drop_pp"] for c in r["cells"]]
    assert R["max_drop_pp_all"] == pytest.approx(max(drops))
    assert R["n_cells_drop_gt_3pp_all"] == sum(d > 3 for d in drops)
    if R["crossing_found"]:
        assert R["ratio_below_which_drop_gt_3pp_sigma"] is not None


def test_report_numbers_traceable():
    sys.path.insert(0, ROOT)
    from tools.orphans import orphans
    txt = open(os.path.join(H, "report.md"), encoding="utf-8").read()
    assert "—" not in txt
    assert orphans(txt, [RES]) == []


def test_recompute_v2_dynamic_cell(r):
    sys.path.insert(0, H)
    import torch
    import common as cm
    from quant import skeleton
    d, _ = cm.load_features(); S = cm.split_masks(d); A = S["test_a"]
    fl = torch.load(os.path.join(H, "models", "v2_float.pt"), weights_only=False)
    m = cm.MLP(); m.load_state_dict(fl["state_dict"]); m.eval()
    Z = (d["X"] - fl["xm"]) / fl["xs"]
    mf, sf = cm.predict(m, Z[A], fl["ym"], fl["ys"])
    q = skeleton("dynamic"); q.load_state_dict(torch.load(os.path.join(H, "models", "v2_dynamic.pt"))); q.eval()
    mq, sq = cm.predict(q, Z[A], fl["ym"], fl["ys"])
    c = next(c for c in r["cells"] if c["model"] == "v2" and c["method"] == "dynamic")
    y = d["y"][A]
    assert np.mean(np.abs(y - mf) <= cm.Z90 * sf) == pytest.approx(c["coverage90_float"], abs=1e-9)
    assert np.mean(np.abs(y - mq) <= cm.Z90 * sq) == pytest.approx(c["coverage90_quant"], abs=1e-9)
    assert np.sqrt(np.mean((mq - mf) ** 2)) == pytest.approx(c["rms_mu_perturbation"], rel=1e-6)


def test_rule_scope_flags_match_brackets(r):
    fam, acc = r["rule"]["by_family"], r["acceptance"]
    assert acc["sigma_ratio_threshold_identified"] == (fam["all9_sigma_ratio"]["bracket"] is not None)
    lo, hi = fam["ptq6_sigma_ratio"]["bracket"]
    assert fam["ptq6_sigma_ratio"]["monotone"] and lo < hi and r["rule"]["ratio_below_which_drop_gt_3pp_sigma"] == lo
    assert acc["mu_ratio_ptq_threshold_identified"] and fam["ptq6_mu_ratio"]["monotone"]
    assert fam["qat3_max_drop_pp"] <= 3.0
