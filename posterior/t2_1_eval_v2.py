"""T2.1 attempt 2: the ONE evaluation on the five test sets. Keeps attempt 1 under superseded_attempts in results/T2.1.json."""
import json, os
import h5py, numpy as np, torch
from posterior.t2_1_train import PD, ROOT, predict, nll
from posterior.t2_1_train_v2 import feats2
from posterior.t2_1_eval import cover, BAND

def main():
    ck = torch.load(os.path.join(PD, "t2_1_model_v2.pt")); w = ck["width"]
    m = torch.nn.Sequential(torch.nn.Linear(6, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, 2))
    m.load_state_dict(ck["sd"]); m.eval()
    fit = json.load(open(os.path.join(PD, "t2_1_fit_v2.json"))); q = fit["conformal_q"]
    old = json.load(open(os.path.join(ROOT, "results", "T2.1.json")))
    if "superseded_attempts" in old: sup = old["superseded_attempts"]; cur_old = None
    else:
        sup = [dict(attempt=1, **{k: old[k] for k in ("model", "fit", "per_sensitivity", "nll_test_mean_over_five", "acceptance", "preds_dir", "reported_interval")})]
    os.makedirs(os.path.join(PD, "t2_1_preds_v2"), exist_ok=True)
    rng = np.random.default_rng(5); res = {}
    for s in (0.70, 0.85, 1.00, 1.15, 1.30):
        with h5py.File(os.path.join(PD, "testsets", "test_s%.2f.h5" % s), "r") as h:
            d = {k: h[k][()] for k in ("net_cs137_tmpl_hpge", "net_cs134_tmpl_hpge", "pass_index", "sensitivity_measured", "burnup_true", "run_id", "pebble_id", "live_fraction_hpge", "count_s")}
        X = feats2(d["net_cs137_tmpl_hpge"], d["net_cs134_tmpl_hpge"], d["pass_index"], d["sensitivity_measured"], d["live_fraction_hpge"], d["count_s"], ck["R0"])
        mu, sd = predict(m, X); y = d["burnup_true"]; key = d["run_id"].astype(np.int64) * 100000 + d["pebble_id"]
        np.savez(os.path.join(PD, "t2_1_preds_v2", "pred_s%.2f.npz" % s), mu=mu, sd=sd, y=y, key=key, conformal_q=q)
        cg, cig = cover(y, mu, sd, 1.6449, key, rng); cc, cic = cover(y, mu, sd, q, key, rng)
        res["%.2f" % s] = dict(n=len(y), coverage_gauss=cg, ci_gauss=cig, coverage_conformal=cc, ci_conformal=cic, nll=float(nll(y, mu, sd).mean()),
                               rmse=float(np.sqrt(((y - mu) ** 2).mean())), mean_sd=float(sd.mean()), in_band_conformal=bool(BAND[0] <= cc <= BAND[1]))
    passed = all(r["in_band_conformal"] for r in res.values())
    out = dict(task="T2.1", scale="toy", lane="posterior", attempt=2, design="logs/T2.1/REWORK2.md",
               model="MLP 6-%d-%d-%d-2, Gaussian NLL, sensitivity-corrected rate features" % (w, w, w), target="burnup_true GWd/tHM",
               nll_units="nats per row on burnup in GWd/tHM", band=list(BAND), reported_interval="split conformal, pebble-clustered cal",
               fit=fit, per_sensitivity=res, nll_test_mean_over_five=float(np.mean([r["nll"] for r in res.values()])),
               attempt1_nll_test_mean_over_five=sup[0]["nll_test_mean_over_five"], preds_dir="posterior/t2_1_preds_v2",
               test_set_files="posterior/testsets/READY.json",
               acceptance=dict(passed=bool(passed), criterion="conformal 90% coverage in [0.87,0.93] at all five sensitivities",
                               failing=[k for k, r in res.items() if not r["in_band_conformal"]]), superseded_attempts=sup)
    json.dump(out, open(os.path.join(ROOT, "results", "T2.1.json"), "w"), indent=1)
    for k, r in res.items(): print(k, r["coverage_conformal"], r["ci_conformal"], r["nll"])
    print("passed", passed, out["nll_test_mean_over_five"])

if __name__ == "__main__":
    main()
