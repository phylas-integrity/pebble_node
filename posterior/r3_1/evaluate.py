import json, os, time
import h5py, numpy as np, torch
from common import *
torch.set_num_threads(2)
SENS = ["0.70", "0.85", "1.00", "1.15", "1.30"]; ALPHA = 0.10; REF_TOL = 0.05
tinfo = json.load(open(f"{HERE}/train_info.json")); R0 = tinfo["R0"]
m = Hybrid(); m.load_state_dict(torch.load(f"{HERE}/model.pt")); npar = sum(p.numel() for p in m.parameters())
sp = json.load(open(f"{ROOT}/posterior/split.json")); f = h5py.File(f"{ROOT}/measurement/spectra_toy.h5", "r")
idx = np.array(sorted(sp["cal"])); run, peb = f["run_id"][:][idx], f["pebble_id"][:][idx]
Sc = sens_measured(run, peb, f["sensitivity_true"][:][idx]); yc = f["burnup_true"][:][idx]
live, cs = f["live_fraction_hpge"][:][idx], f["count_s"][:][idx]
Xc, Nc = preprocess3(f["counts_hpge"][:][idx], Sc, live, cs)
Zc = scalars(f["net_cs137_tmpl_hpge"][:][idx], f["net_cs134_tmpl_hpge"][:][idx], f["pass_index"][:][idx], Sc, live, cs, R0)
mu_c, sig_c = predict(m, Xc, Sc, Nc, Zc); score = np.abs(yc - mu_c) / sig_c
keys = np.array([f"{r}:{p}" for r, p in zip(run, peb)]); uk, inv, cnt = np.unique(keys, return_inverse=True, return_counts=True)
w = 1.0 / cnt[inv]; w /= w.sum(); nc = len(uk)
o = np.argsort(score); cw = np.cumsum(w[o]); lvl = min(1.0, (1 - ALPHA) * (1 + 1 / nc)); q = float(score[o][min(np.searchsorted(cw, lvl), len(o) - 1)])
rng = np.random.default_rng(7); per = {}; pred = {}
for s in SENS:
    h = h5py.File(f"{ROOT}/posterior/testsets/test_s{s}.h5", "r")
    S = h["sensitivity_measured"][:].astype(np.float32); y = h["burnup_true"][:]; lv, c_ = h["live_fraction_hpge"][:], h["count_s"][:]
    X, Nn = preprocess3(h["counts_hpge"][:], S, lv, c_)
    Z = scalars(h["net_cs137_tmpl_hpge"][:], h["net_cs134_tmpl_hpge"][:], h["pass_index"][:], S, lv, c_, R0)
    mu, sig = predict(m, X, S, Nn, Z); cov = np.abs(y - mu) <= q * sig
    nll = 0.5 * (np.log(2 * np.pi * sig ** 2) + ((y - mu) / sig) ** 2)
    k = np.array([f"{r}:{p}" for r, p in zip(h["run_id"][:], h["pebble_id"][:])]); u, ki = np.unique(k, return_inverse=True)
    sc = np.bincount(ki, cov.astype(float)); n = np.bincount(ki)
    bs = [sc[j].sum() / n[j].sum() for j in (rng.integers(0, len(u), len(u)) for _ in range(2000))]
    per[s] = dict(n_rows=int(len(y)), n_pebbles=int(len(u)), coverage=float(cov.mean()), coverage_ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                  in_band=bool(0.87 <= cov.mean() <= 0.93), nll=float(nll.mean()), rmse=float(np.sqrt(np.mean((y - mu) ** 2))), mean_interval_halfwidth=float(np.mean(q * sig)))
    pred[s] = dict(mu=mu, sigma=sig, y=y)
np.savez(f"{HERE}/predictions.npz", q=q, **{f"{a}_{s}": v for s, d in pred.items() for a, v in d.items()})
t21 = json.load(open(f"{ROOT}/results/T2.1.json")); t22 = json.load(open(f"{ROOT}/results/T2.2.json")); ref = t21["nll_test_mean_over_five"]
mean = float(np.mean([v["nll"] for v in per.values()])); delta = mean - ref
neg = "negative: spectra add no information at toy scale"; fail = "failed: training defect suspected"
res = dict(task="R3.1", scale="toy", spectrum_model="unreconciled", model="T2.2 attempt-3 CNN + 4 T2.1 scalars + pass at FC", params=npar,
           fc_inputs=519, scalars_added=["asinh_rate_cs137", "asinh_rate_cs134", "inv_sqrt_n137", "inv_sqrt_n134"], extra_input_pass_over_10=True,
           conformal=dict(q=q, alpha=ALPHA, n_cal_rows=int(len(idx)), n_cal_clusters=int(nc)), per_sensitivity=per, train={a: b for a, b in tinfo.items() if a != "val_curve"},
           mean_nll_over_five=mean, reference_nll=ref, reference_source="results/T2.1.json nll_test_mean_over_five", delta_to_reference=delta, tolerance=REF_TOL,
           within_tolerance=bool(abs(delta) <= REF_TOL), t2_1_per_sensitivity_nll={s: t21["per_sensitivity"][s]["nll"] for s in SENS},
           t2_2_attempt3_mean_nll=t22["mean_nll_over_five"], verdict=neg if abs(delta) <= REF_TOL else fail,
           open_T2_2b=bool(abs(delta) > REF_TOL), test_evaluations=1)
json.dump(res, open(f"{HERE}/results_R3_1.json", "w"), indent=1)
for s, v in per.items(): print(s, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})
print(mean, delta, res["verdict"])
