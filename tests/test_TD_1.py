"""TD.1: results JSON consistent with the saved model and seismic_toy data; report numbers trace."""
import json, os, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "seismic", "td1")
J = os.path.join(H, "results_TD_1.json")
ST = os.environ.get("SEISMIC_TOY_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "seismic_toy"))


@pytest.fixture(scope="module")
def r():
    return json.load(open(J, encoding="utf-8"))


def test_schema(r):
    assert r["task"] == "TD.1" and r["scale"] == "toy"
    for k in ("overall", "by_d_bin", "by_storey", "undamaged_split", "noise_floor", "training", "recalibration"):
        assert k in r
    assert r["training"]["replay_matches_published"] is True


def _recompute():
    """Recompute the headline in this process (called in a fresh interpreter by the test below)."""
    sys.path[:0] = [os.path.join(ST, "sim")]
    import importlib.util
    import torch
    spec = importlib.util.spec_from_file_location("seismic_amortized", os.path.join(ST, "ml", "seismic_amortized.py"))
    A = importlib.util.module_from_spec(spec)
    sys.modules["seismic_amortized"] = A
    spec.loader.exec_module(A)
    m = A.make_model(23); m.load_state_dict(torch.load(os.path.join(ST, "ml", "model.pt"))); m.eval()
    X, y, _ = A.load("test_in")
    mu, s = A.predict(m, X)
    odd, even = np.arange(1, 500, 2), np.arange(0, 500, 2)
    rmse = float(np.sqrt(np.mean((mu[odd] - y[odd]) ** 2)))
    T = float(np.sqrt(np.mean(((y[even] - mu[even]) / s[even]) ** 2)))
    cov = float(np.mean(np.abs(y[odd] - mu[odd]) <= A.Z90 * T * s[odd]))
    return {"rmse": rmse, "ratio": float(s[odd].mean()) / rmse, "T": T, "cov": cov}


def test_headline_matches_published_and_recomputed(r):
    # Fresh interpreter: other test modules change process-wide torch state at import (thread count), which moves
    # float32 sums by ~1e-9 relative; the published run was a fresh process.
    import subprocess
    out = subprocess.run([sys.executable, "-c", "import json; from tests.test_TD_1 import _recompute; print(json.dumps(_recompute()))"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    v = json.loads(out.strip().splitlines()[-1])
    pub = json.load(open(os.path.join(ST, "ml", "results_seismic.json")))
    assert r["overall"]["test_in_odd"]["coverage90"] == pytest.approx(pub["test_in"]["coverage90"], abs=1e-12)
    assert v["rmse"] == pytest.approx(r["overall"]["test_in_odd"]["rmse"], rel=1e-9)
    assert v["ratio"] == pytest.approx(r["overall"]["test_in_odd"]["ratio_mean_sigma_over_rmse"], rel=1e-9)
    # recalibration on the even half, evaluated on the odd half
    assert v["T"] == pytest.approx(r["recalibration"]["even_to_odd"]["T_nll_rms_z"]["T"], rel=1e-9)
    assert v["cov"] == pytest.approx(r["recalibration"]["even_to_odd"]["T_nll_rms_z"]["coverage90"], abs=1e-12)


def test_attribution_consistent(r):
    shares = sum(b["share_of_total_excess_hits"] for b in r["by_storey"].values())
    assert shares == pytest.approx(1.0, abs=1e-9)
    shares = sum(b["share_of_total_excess_hits"] for b in r["by_d_bin"].values())
    assert shares == pytest.approx(1.0, abs=1e-9)
    od = r["overall"]["test_in_odd"]
    assert od["ratio_mean_sigma_over_rmse"] > 1 and od["coverage90"] > 0.9
    nf = r["noise_floor"]
    assert nf["ratio_rms_sigma_over_rms_noise_sd"] > 1


def test_report_numbers_traceable():
    sys.path.insert(0, ROOT)
    from tools.orphans import orphans
    txt = open(os.path.join(H, "REPORT.md"), encoding="utf-8").read()
    assert "\u2014" not in txt
    assert orphans(txt, [J]) == []
