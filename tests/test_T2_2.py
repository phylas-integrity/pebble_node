import json, os, sys
import numpy as np, pytest, torch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "posterior", "t2_2"))
from common2 import CNN
SENS = ["0.70", "0.85", "1.00", "1.15", "1.30"]
P = np.load(os.path.join(ROOT, "posterior", "t2_2", "predictions3.npz"))


def test_param_count():
    sd = torch.load(os.path.join(ROOT, "posterior", "t2_2", "model3.pt"))
    assert sum(v.numel() for v in sd.values()) <= 50000


@pytest.mark.parametrize("s", SENS)
def test_coverage_in_band(s):
    cov = np.mean(np.abs(P[f"y_{s}"] - P[f"mu_{s}"]) <= float(P["q"]) * P[f"sigma_{s}"])
    assert 0.87 <= cov <= 0.93, f"coverage {cov:.4f} at sensitivity {s}"


def test_json_consistent():
    j = json.load(open(os.path.join(ROOT, "results", "T2.2.json")))
    assert j["task"] == "T2.2" and j["scale"] == "toy" and "passed" in j["acceptance"]


def test_nll_better_than_t21_mean():
    p = os.path.join(ROOT, "results", "T2.1.json")
    if not os.path.exists(p):
        pytest.skip("results/T2.1.json not yet written")
    ref = json.load(open(p))["nll_test_mean_over_five"]
    nll = np.mean([np.mean(0.5 * (np.log(2 * np.pi * P[f"sigma_{s}"] ** 2) + ((P[f"y_{s}"] - P[f"mu_{s}"]) / P[f"sigma_{s}"]) ** 2)) for s in SENS])
    assert nll < ref, f"{nll:.4f} vs T2.1 {ref:.4f}"
