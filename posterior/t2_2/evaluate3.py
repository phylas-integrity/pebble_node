import json, os, sys, math
import h5py, numpy as np, torch
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common3 import *
torch.set_num_threads(2)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SENS = ["0.70", "0.85", "1.00", "1.15", "1.30"]; ALPHA = 0.10
m = CNN(); m.load_state_dict(torch.load(f"{ROOT}/posterior/t2_2/model3.pt")); npar = sum(p.numel() for p in m.parameters())
sp = json.load(open(f"{ROOT}/posterior/split.json")); f = h5py.File(f"{ROOT}/measurement/spectra_toy.h5", "r")
idx = np.array(sorted(sp["cal"])); run, peb = f["run_id"][:][idx], f["pebble_id"][:][idx]
Sc = sens_measured(run, peb, f["sensitivity_true"][:][idx]); yc = f["burnup_true"][:][idx]
Xc, Nc = preprocess3(f["counts_hpge"][:][idx], Sc, f["live_fraction_hpge"][:][idx], f["count_s"][:][idx])
mu_c, sig_c = predict(m, Xc, Sc, Nc); score = np.abs(yc - mu_c) / sig_c
keys = np.array([f"{r}:{p}" for r, p in zip(run, peb)]); uk, inv, cnt = np.unique(keys, return_inverse=True, return_counts=True)
w = 1.0 / cnt[inv]; w /= w.sum(); nc = len(uk)  # each pebble cluster carries equal weight
o = np.argsort(score); cw = np.cumsum(w[o]); lvl = min(1.0, (1 - ALPHA) * (1 + 1 / nc))
q = float(score[o][min(np.searchsorted(cw, lvl), len(o) - 1)])
rng = np.random.default_rng(7)
res = dict(task="T2.2", scale="toy", attempt=3, model="1D CNN on HPGe 1024-bin spectra", params=npar, pool_len=POOL_LEN, conformal=dict(q=q, alpha=ALPHA, n_cal_rows=len(idx), n_cal_clusters=int(nc), clustered="cluster-equal-weight quantile, finite-sample level %.4f" % lvl), per_sensitivity={})
pred = {}
for s in SENS:
    h = h5py.File(f"{ROOT}/posterior/testsets/test_s{s}.h5", "r")
    S = h["sensitivity_measured"][:]; y = h["burnup_true"][:]
    X, Nn = preprocess3(h["counts_hpge"][:], S, h["live_fraction_hpge"][:], h["count_s"][:]); S = S.astype(np.float32)
    mu, sig = predict(m, X, S, Nn); cov = np.abs(y - mu) <= q * sig
    nll = 0.5 * (np.log(2 * np.pi * sig ** 2) + ((y - mu) / sig) ** 2)
    k = np.array([f"{r}:{p}" for r, p in zip(h["run_id"][:], h["pebble_id"][:])]); u, ki = np.unique(k, return_inverse=True)
    sc = np.bincount(ki, cov.astype(float)); n = np.bincount(ki)
    bs = [sc[j].sum() / n[j].sum() for j in (rng.integers(0, len(u), len(u)) for _ in range(2000))]
    res["per_sensitivity"][s] = dict(n_rows=len(y), n_pebbles=len(u), coverage=float(cov.mean()), coverage_ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
        in_band=bool(0.87 <= cov.mean() <= 0.93), nll=float(nll.mean()), rmse=float(np.sqrt(np.mean((y - mu) ** 2))), mean_interval_halfwidth=float(np.mean(q * sig)))
    pred[s] = dict(mu=mu, sigma=sig, y=y, run_id=h["run_id"][:], pebble_id=h["pebble_id"][:], sensitivity_measured=S)
np.savez(f"{ROOT}/posterior/t2_2/predictions3.npz", q=q, **{f"{k}_{s}": v for s, d in pred.items() for k, v in d.items()})
t21 = os.path.join(ROOT, "results", "T2.1.json"); ps = res["per_sensitivity"]
res["train"] = {k: v for k, v in json.load(open(f"{ROOT}/posterior/t2_2/train_info3.json")).items() if k != "val_curve"}
res["input"] = "ATTEMPT3: net = counts - count_s*live*bg_cps*bg_shape_nb; x=asinh(net/(s_meas*live*count_s))/3; trained on 6 regenerations of train rows; " + "x=log1p(counts_hpge/(s_meas*live_fraction_hpge*count_s))/3; FC gets 5*(s_meas-1) and log1p(sum raw counts)-12.5 (one-input deviation from spec); target burnup GWd/tHM"
res["mean_nll_over_five"] = float(np.mean([v["nll"] for v in ps.values()]))
cov_ok = all(v["in_band"] for v in ps.values()); nll_ok = None
if os.path.exists(t21):
    j = json.load(open(t21)); ref = j["nll_test_mean_over_five"]
    res["t2_1_comparison"] = dict(source="results/T2.1.json", t2_1_mean_nll=ref, t2_1_per_sensitivity_nll={s: j["per_sensitivity"][s]["nll"] for s in SENS},
        t2_1_runtime_s=j["fit"]["runtime_s"], t2_1_model=j["model"], same_test_split=True)
    nll_ok = bool(res["mean_nll_over_five"] < ref); res["t2_1_comparison"]["t2_2_better_mean"] = nll_ok
    res["t2_1_comparison"]["t2_2_better_per_sensitivity"] = {s: bool(ps[s]["nll"] < j["per_sensitivity"][s]["nll"]) for s in SENS}
a2 = json.load(open(f"{ROOT}/logs/T2.2/attempt2_results.json"))
res["superseded_attempts"] = a2.pop("superseded_attempts") + [a2]
res["acceptance"] = dict(coverage_all_in_band=cov_ok, nll_better_than_T2_1=nll_ok, param_ok=npar <= 50000,
    passed=(False if (not cov_ok or npar > 50000 or nll_ok is False) else (None if nll_ok is None else True)))
json.dump(res, open(f"{ROOT}/results/T2.2.json", "w"), indent=1)
for s, v in ps.items(): print(s, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in v.items()})
print(res.get("t2_1_comparison"), res["acceptance"], res["mean_nll_over_five"])
