"""R3.1: design predates results, JSON schema, verdict consistent with the NLL and the 0.05 rule, report numbers traceable."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "posterior", "r3_1")
sys.path.insert(0, ROOT)
from tools.orphans import orphans
R = json.load(open(os.path.join(D, "results_R3_1.json"), encoding="utf-8"))
NEG = "negative: spectra add no information at toy scale"; FAIL = "failed: training defect suspected"


def test_design_predates_results():
    m = lambda f: os.path.getmtime(os.path.join(D, f))
    assert m("DESIGN.md") < m("results_R3_1.json") and m("design.json") < m("results_R3_1.json") and m("DESIGN.md") < m("model.pt")


def test_schema():
    assert R["task"] == "R3.1" and R["scale"] == "toy" and R["spectrum_model"] == "unreconciled" and R["test_evaluations"] == 1
    assert set(R["per_sensitivity"]) == {"0.70", "0.85", "1.00", "1.15", "1.30"}
    for f in ("DESIGN.md", "REPORT.md", "results_R3_1.json"):
        assert "—" not in open(os.path.join(D, f), encoding="utf-8").read()


def test_mean_and_reference():
    t21 = json.load(open(os.path.join(ROOT, "results", "T2.1.json")))
    assert abs(R["reference_nll"] - t21["nll_test_mean_over_five"]) < 1e-12
    mean = sum(v["nll"] for v in R["per_sensitivity"].values()) / 5
    assert abs(mean - R["mean_nll_over_five"]) < 1e-9 and abs(R["delta_to_reference"] - (mean - R["reference_nll"])) < 1e-9


def test_verdict_rule():
    ok = abs(R["delta_to_reference"]) <= 0.05
    assert R["within_tolerance"] == ok and R["verdict"] == (NEG if ok else FAIL) and R["open_T2_2b"] == (not ok)


def test_report_numbers_traceable():
    txt = open(os.path.join(D, "REPORT.md"), encoding="utf-8").read()
    bad = orphans(txt, [os.path.join(D, "results_R3_1.json"), os.path.join(D, "design.json")], allowed_texts=["R3.1 T2.1 T2.2 T2.2b 95% CI " + " ".join(R["per_sensitivity"])])
    assert not bad, bad
