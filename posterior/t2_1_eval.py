"""T2.1 evaluation: predict on the five shared test sets, save predictions, compute coverage (Gaussian and conformal) with pebble-cluster bootstrap CI.
    python -m posterior.t2_1_eval"""
import json, os
import h5py, numpy as np, torch
from posterior.t2_1_train import net, predict, feats, nll, PD, ROOT

BAND = (0.87, 0.93)
Z90 = 1.6449


def cover(y, mu, sd, k, key, rng, B=1000):
    hit = (np.abs(y - mu) <= k * sd).astype(float)
    uk, inv = np.unique(key, return_inverse=True)
    sm, cn = np.bincount(inv, hit), np.bincount(inv).astype(float)
    bs = []
    for _ in range(B):
        j = rng.integers(0, len(uk), len(uk)); bs.append(sm[j].sum() / cn[j].sum())
    return float(hit.mean()), [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]


def main():
    m = net(); m.load_state_dict(torch.load(os.path.join(PD, "t2_1_model.pt"))); m.eval()
    fit = json.load(open(os.path.join(PD, "t2_1_fit.json"))); q = fit["conformal_q"]
    os.makedirs(os.path.join(PD, "t2_1_preds"), exist_ok=True)
    rng = np.random.default_rng(5); res = {}
    for s in (0.70, 0.85, 1.00, 1.15, 1.30):
        with h5py.File(os.path.join(PD, "testsets", "test_s%.2f.h5" % s), "r") as h:
            d = {k: h[k][()] for k in ("net_cs137_tmpl_hpge", "net_cs134_tmpl_hpge", "pass_index", "sensitivity_measured", "burnup_true", "run_id", "pebble_id")}
        X = feats(d["net_cs137_tmpl_hpge"], d["net_cs134_tmpl_hpge"], d["pass_index"], d["sensitivity_measured"])
        mu, sd = predict(m, X); y = d["burnup_true"]; key = d["run_id"].astype(np.int64) * 100000 + d["pebble_id"]
        np.savez(os.path.join(PD, "t2_1_preds", "pred_s%.2f.npz" % s), mu=mu, sd=sd, y=y, key=key, conformal_q=q)
        cg, cig = cover(y, mu, sd, Z90, key, rng); cc, cic = cover(y, mu, sd, q, key, rng)
        res["%.2f" % s] = dict(n=len(y), coverage_gauss=cg, ci_gauss=cig, coverage_conformal=cc, ci_conformal=cic,
                               nll=float(nll(y, mu, sd).mean()), rmse=float(np.sqrt(((y - mu) ** 2).mean())), mean_sd=float(sd.mean()),
                               in_band_conformal=bool(BAND[0] <= cc <= BAND[1]), in_band_gauss=bool(BAND[0] <= cg <= BAND[1]))
    allnll = float(np.mean([r["nll"] for r in res.values()]))
    passed = all(r["in_band_conformal"] for r in res.values())
    out = dict(task="T2.1", scale="toy", lane="posterior", model="MLP 4-128-128-128-2, Gaussian NLL, inputs [arcsinh Cs137 tmpl, arcsinh Cs134 tmpl, pass/10, sens_measured]",
               target="burnup_true GWd/tHM", nll_units="nats per row on burnup in GWd/tHM", band=list(BAND), reported_interval="split conformal (q on |y-mu|/sd), pebble-clustered cal",
               fit=fit, per_sensitivity=res, nll_test_mean_over_five=allnll, test_set_files="posterior/testsets/READY.json",
               preds_dir="posterior/t2_1_preds", acceptance=dict(passed=bool(passed), criterion="conformal 90% coverage in [0.87,0.93] at all five sensitivities",
               failing=[k for k, r in res.items() if not r["in_band_conformal"]]), inputs_note="HPGe tmpl estimates only (NaI template unusable per T1.3)")
    json.dump(out, open(os.path.join(ROOT, "results", "T2.1.json"), "w"), indent=1)
    for k, r in res.items(): print(k, r)
    print("passed", passed, "nll", allnll)


if __name__ == "__main__":
    main()
