"""T4.2 single evaluation: predictions saved to calibration/t4_2/preds/, metrics + pebble-cluster bootstrap CIs, figures, results/T4.2.json.
python -m calibration.t4_2.evaluate"""
import json, os
import h5py, numpy as np, torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from posterior.t2_1_train import predict
from posterior.t2_1_train_v2 import feats2
from calibration.t4_2.train_nosens import feats_ns, mk
torch.set_num_threads(2)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); PD = os.path.join(ROOT, "posterior")
SENS = [0.70, 0.85, 1.00, 1.15, 1.30]; B = 1000


def stats(y, mu, sd, q, key, seed=7):
    """metrics with 95% pebble-cluster bootstrap (resample clusters, ratio of sums)."""
    hit = (np.abs(y - mu) <= q * sd).astype(float); wid = 2 * q * sd; nl = 0.5 * np.log(2 * np.pi * sd ** 2) + 0.5 * ((y - mu) / sd) ** 2
    uk, inv = np.unique(key, return_inverse=True); cn = np.bincount(inv).astype(float); rng = np.random.default_rng(seed)
    out = {}
    for nm, v in (("coverage", hit), ("width", wid), ("nll", nl)):
        sm = np.bincount(inv, v); bs = []
        for _ in range(B):
            j = rng.integers(0, len(uk), len(uk)); bs.append(sm[j].sum() / cn[j].sum())
        out[nm] = dict(value=float(v.mean()), ci=[float(np.quantile(bs, .025)), float(np.quantile(bs, .975))])
    out["n_rows"] = int(len(y)); out["n_pebbles"] = int(len(uk))
    return out


def main():
    ckw = torch.load(os.path.join(PD, "t2_1_model_v2.pt")); w = ckw["width"]
    mw = torch.nn.Sequential(torch.nn.Linear(6, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, 2))
    mw.load_state_dict(ckw["sd"]); mw.eval(); qw = json.load(open(os.path.join(PD, "t2_1_fit_v2.json")))["conformal_q"]
    ckn = torch.load(os.path.join(HERE, "model_nosens.pt")); mn = mk(ckn["width"]); mn.load_state_dict(ckn["sd"]); mn.eval(); R0n = ckn["R0"]
    fn = json.load(open(os.path.join(HERE, "fit_nosens.json"))); qn = fn["conformal_q"]
    res = {"with": {}, "without": {}}
    for s in SENS:
        k = "%.2f" % s
        p = np.load(os.path.join(PD, "t2_1_preds_v2", "pred_s%s.npz" % k))
        res["with"][k] = stats(p["y"], p["mu"], p["sd"], qw, p["key"]); y, key = p["y"], p["key"]
        with h5py.File(os.path.join(PD, "testsets", "test_s%s.h5" % k), "r") as h:
            d = {c: h[c][()] for c in ("net_cs137_tmpl_hpge", "net_cs134_tmpl_hpge", "pass_index", "live_fraction_hpge", "count_s")}
        mu, sd = predict(mn, feats_ns(d["net_cs137_tmpl_hpge"], d["net_cs134_tmpl_hpge"], d["pass_index"], d["live_fraction_hpge"], d["count_s"], R0n))
        np.savez(os.path.join(HERE, "preds", "nosens_s%s.npz" % k), mu=mu, sd=sd, y=y, key=key, conformal_q=qn)
        res["without"][k] = stats(y, mu, sd, qn, key)
        print(k, res["with"][k]["coverage"]["value"], res["without"][k]["coverage"]["value"], flush=True)
    z = np.load(os.path.join(HERE, "mu06_set.npz")); y, key = z["burnup_true"], z["key"]
    Xw = feats2(z["n137"], z["n134"], z["pass_index"], z["sensitivity_measured"], z["live_fraction_hpge"], z["count_s"], ckw["R0"])
    muw, sdw = predict(mw, Xw)
    mun, sdn = predict(mn, feats_ns(z["n137"], z["n134"], z["pass_index"], z["live_fraction_hpge"], z["count_s"], R0n))
    np.savez(os.path.join(HERE, "preds", "mu06_with.npz"), mu=muw, sd=sdw, y=y, key=key, conformal_q=qw)
    np.savez(os.path.join(HERE, "preds", "mu06_nosens.npz"), mu=mun, sd=sdn, y=y, key=key, conformal_q=qn)
    mu06 = {"with": stats(y, muw, sdw, qw, key), "without": stats(y, mun, sdn, qn, key)}
    ref = {"with": res["with"]["1.00"], "without": res["without"]["1.00"]}
    xs = [(s - 1) * 100 for s in SENS]; band = (0.87, 0.93)
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for a, (met, lab) in zip(ax, (("coverage", "Conformal 90% interval coverage"), ("width", "Mean 90% interval width (GWd/tHM)"), ("nll", "Mean NLL (nats/row, burnup in GWd/tHM)"))):
        for g, c in (("with", "C0"), ("without", "C3")):
            v = np.array([res[g]["%.2f" % s][met]["value"] for s in SENS]); lo = np.array([res[g]["%.2f" % s][met]["ci"][0] for s in SENS]); hi = np.array([res[g]["%.2f" % s][met]["ci"][1] for s in SENS])
            a.errorbar(xs, v, yerr=[v - lo, hi - v], color=c, marker="o", capsize=3, label=g + " sensitivity input")
        if met == "coverage":
            a.axhline(0.9, color="k", ls=":"); a.axhspan(*band, color="gray", alpha=.15)
        a.set_xlabel("Injected sensitivity offset (%)"); a.set_ylabel(lab); a.grid(alpha=.3)
    ax[0].legend(); fig.suptitle("T4.2 sensitivity shift, 95% pebble-cluster bootstrap CIs (toy scale)"); fig.tight_layout()
    fig.savefig(os.path.join(HERE, "figs", "shift_curves.png"), dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
    for a, (met, lab) in zip(ax, (("coverage", "Coverage"), ("width", "Mean width (GWd/tHM)"), ("nll", "Mean NLL (nats/row)"))):
        for i, (g, c) in enumerate((("with", "C0"), ("without", "C3"))):
            for j, r in enumerate((ref[g], mu06[g])):
                v = r[met]
                a.errorbar(j + (i - .5) * .15, v["value"], yerr=[[v["value"] - v["ci"][0]], [v["ci"][1] - v["value"]]], color=c, marker="o", capsize=3, label=(g + " sensitivity input") if j == 0 else None)
        a.set_xticks([0, 1]); a.set_xticklabels(["mu 0.2/0.4\n(s = 1.00)", "mu 0.6"]); a.set_ylabel(lab); a.grid(alpha=.3)
        if met == "coverage":
            a.axhline(0.9, color="k", ls=":")
    ax[0].legend(fontsize=8); fig.suptitle("T4.2 flow-regime shift"); fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "flow_shift.png"), dpi=130); plt.close(fig)
    ok = all(res[g]["%.2f" % s][m]["ci"][0] <= res[g]["%.2f" % s][m]["value"] <= res[g]["%.2f" % s][m]["ci"][1]
             for g in ("with", "without") for s in SENS for m in ("coverage", "width", "nll"))
    out = dict(task="T4.2", scale="toy", lane="calibration", levels_offset_pct=[int(round((s - 1) * 100)) for s in SENS],
               models=dict(with_sensitivity="T2.1 attempt 2 (posterior/t2_1_model_v2.pt), conformal q=%.4f" % qw,
                           without_sensitivity="calibration/t4_2/model_nosens.pt, same architecture/data/conformal, no s_meas, raw rates; conformal q=%.4f" % qn),
               design="calibration/t4_2/DESIGN.md", ci="95%% pebble-cluster bootstrap, %d resamples" % B, interval="split conformal 90 percent (mu +/- q*sd)",
               units=dict(width="GWd/tHM", nll="nats per row, burnup in GWd/tHM"), per_level=res,
               mu06=mu06, mu06_reference_s1=ref, mu06_note="2000 mu 0.6 rows (runs 6-8); spectra generated like posterior/testsets.py; no recalibration",
               fits=dict(without=fn, with_=json.load(open(os.path.join(PD, "t2_1_fit_v2.json")))),
               preds=dict(with_="posterior/t2_1_preds_v2", without="calibration/t4_2/preds", mu06="calibration/t4_2/preds/mu06_*.npz"),
               figs=["calibration/t4_2/figs/shift_curves.png", "calibration/t4_2/figs/flow_shift.png"],
               acceptance=dict(passed=bool(ok), criterion="every level (5 offsets x with/without) has coverage, width and NLL with a 95% CI; mu 0.6 evaluated for both models"))
    json.dump(out, open(os.path.join(ROOT, "results", "T4.2.json"), "w"), indent=1)
    print("passed", ok)


if __name__ == "__main__":
    main()
