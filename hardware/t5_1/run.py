"""T5.1: PTQ/QAT int8 quantisation perturbation vs 90% coverage. Writes results/T5.1.json and models/."""
import json, os, time, warnings
import numpy as np, torch
from scipy import stats as st
from common import *
from quant import dynamic_ptq, static_ptq, qat

warnings.filterwarnings("ignore")
OUT = os.path.join(NODE, "results", "T5.1.json")
MODELS = os.path.join(HERE, "models"); os.makedirs(MODELS, exist_ok=True)
d, bm = load_features(); S = split_masks(d); y = d["y"]
A = S["test_a"]; groups = (d["run_id"] * 100000 + d["pebble"])[A]; yA = y[A]
tr = train_rows(S)
cal_idx = np.sort(np.random.default_rng(11).choice(np.flatnonzero(S["train"]), size=1000, replace=False))
NB = 2000

# name, target width, role, observation-model settings (None = original features_v2.h5)
SPECS = [
    ("v2", 8.6, "existing v2 MLP (runs_scaled/model_observed_v2.pt), original features_v2.h5", None),
    ("r5.0", 5.0, "retrained, count time 150 s", dict(t=150.0, se=None, seed=501)),
    ("r2.4", 2.4, "retrained, count time 500 s and sigma_eff_run 0.02", dict(t=500.0, se=0.02, seed=1)),
    ("r8.6x", 8.6, "EXTRA retrained at the v2 observation law (20 s), 10k samples", dict(t=20.0, se=None, seed=201)),
]


def get_model(spec):
    if spec is None:
        ck = torch.load(os.path.join(RUNS, "model_observed_v2.pt"), weights_only=False)
        m = MLP(); m.load_state_dict(ck["state_dict"]); m.eval()
        X = d["X"]; xm, xs, ym, ys = ck["x_mean"], ck["x_std"], float(ck["y_mean"]), float(ck["y_std"])
        info = {"source": "existing"}
    else:
        X = regen_X(d, bm, spec["t"], sigma_eff=spec["se"], seed=spec["seed"])
        xm, xs = X[tr].mean(0), X[tr].std(0)
        ym, ys = float(y[tr].mean()), float(y[tr].std())
        Z = (X - xm) / xs
        m, info = fit_nll(Z[tr], (y[tr] - ym) / ys, Z[S["val"]], (y[S["val"]] - ym) / ys)
        m.eval(); info["source"] = "retrained"; info.update({"count_time_s": spec["t"], "sigma_eff_run": spec["se"], "obs_seed": spec["seed"]})
    return m, (X - xm) / xs, ym, ys, info, X, xm, xs


def cluster_boot(diff, g, rng, nb=NB):
    u, inv = np.unique(g, return_inverse=True)
    sk = np.bincount(inv, weights=diff); sn = np.bincount(inv).astype(float)
    b = rng.integers(0, len(u), size=(nb, len(u)))
    v = sk[b].sum(1) / sn[b].sum(1)
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


cells, models_out = [], {}
t_all = time.time()
for name, target, role, spec in SPECS:
    t0 = time.time()
    m, Z, ym, ys, info, X, xm, xs = get_model(spec)
    torch.save({"state_dict": m.state_dict(), "ym": ym, "ys": ys, "xm": np.asarray(xm), "xs": np.asarray(xs)},
               os.path.join(MODELS, f"{name}_float.pt"))
    mf, sf = predict(m, Z[A], ym, ys)
    insf = (np.abs(yA - mf) <= Z90 * sf)
    width_f = float(np.mean(2 * Z90 * sf))
    models_out[name] = {"target_width": target, "role": role, "achieved_width90_float": width_f,
                        "width_rel_error": width_f / target - 1, "coverage90_float": float(insf.mean()),
                        "rmse_float": float(np.sqrt(np.mean((yA - mf) ** 2))),
                        "mean_counts_cs137_test_a": float(X[A, 0].mean()),
                        "mean_counts_cs134_test_a": float(X[A, 1].mean()),
                        "train_info": info, "n_train_rows": int(len(tr)) if spec else int(S["train"].sum())}
    ytr_std = (y[tr] - ym) / ys     # QAT uses the same 10k-row subsample for every model, v2 included
    qs = {"dynamic": dynamic_ptq(m), "static": static_ptq(m, Z[cal_idx]), "qat": qat(m, Z[tr], ytr_std, epochs=10)}
    for meth, q in qs.items():
        torch.save(q.state_dict(), os.path.join(MODELS, f"{name}_{meth}.pt"))
        mq, sq = predict(q, Z[A], ym, ys)
        insq = (np.abs(yA - mq) <= Z90 * sq)
        pm = float(np.sqrt(np.mean((mq - mf) ** 2))); ps = float(np.sqrt(np.mean((sq - sf) ** 2)))
        drop = float(insf.mean() - insq.mean())
        ci = cluster_boot(insf.astype(float) - insq.astype(float), groups, np.random.default_rng(99))
        cells.append({
            "model": name, "method": meth, "extra": name == "r8.6x",
            "target_width": target, "mean_width90_float": width_f, "mean_width90_quant": float(np.mean(2 * Z90 * sq)),
            "rms_mu_perturbation": pm, "rms_sigma_perturbation": ps,
            "ratio_width_over_sigma_pert": width_f / ps, "ratio_width_over_mu_pert": width_f / pm,
            "coverage90_float": float(insf.mean()), "coverage90_quant": float(insq.mean()),
            "coverage_drop_pp": 100 * drop, "coverage_drop_pp_ci95_cluster": [100 * ci[0], 100 * ci[1]],
            "rmse_quant": float(np.sqrt(np.mean((yA - mq) ** 2))),
            "n_rows": int(A.sum()), "n_pebbles": int(len(np.unique(groups))),
            "n_calibration_samples": 1000 if meth == "static" else None,
            "qat_epochs": 10 if meth == "qat" else None})
        print(name, meth, round(pm, 3), round(ps, 3), round(100 * drop, 2), flush=True)
    print(name, "done", round(time.time() - t0), "s", flush=True)

main = [c for c in cells if not c["extra"]]
THR = 3.0
bad_all = [c for c in cells if c["coverage_drop_pp"] > THR]
sig_bad = [c for c in cells if c["coverage_drop_pp_ci95_cluster"][0] > THR]
rule = {
    "threshold_pp": THR,
    "ratio_definition": "mean 90% interval width of the float model (GWd/tHM) / RMS sigma perturbation (GWd/tHM)",
    "n_cells_main": len(main), "n_cells_all": len(cells),
    "min_ratio_main": min(c["ratio_width_over_sigma_pert"] for c in main),
    "min_ratio_all": min(c["ratio_width_over_sigma_pert"] for c in cells),
    "min_ratio_width_over_mu_pert_main": min(c["ratio_width_over_mu_pert"] for c in main),
    "min_ratio_width_over_mu_pert_all": min(c["ratio_width_over_mu_pert"] for c in cells),
    "max_drop_pp_main": max(c["coverage_drop_pp"] for c in main),
    "max_drop_pp_all": max(c["coverage_drop_pp"] for c in cells),
    "n_cells_drop_gt_3pp_main": len([c for c in main if c["coverage_drop_pp"] > THR]),
    "n_cells_drop_gt_3pp_all": len(bad_all),
    "n_cells_drop_ci_lower_gt_3pp_all": len(sig_bad),
    "cells_drop_gt_3pp": [c["model"] + "/" + c["method"] for c in bad_all],
    "ratio_below_which_drop_gt_3pp_sigma": (max(c["ratio_width_over_sigma_pert"] for c in bad_all) if bad_all else None),
    "crossing_found": bool(bad_all),
}
r_s = st.spearmanr([c["ratio_width_over_sigma_pert"] for c in cells], [c["coverage_drop_pp"] for c in cells])
r_m = st.spearmanr([c["ratio_width_over_mu_pert"] for c in cells], [c["coverage_drop_pp"] for c in cells])
rule["spearman_rho_sigma_ratio_vs_drop"] = float(r_s.statistic)
rule["spearman_rho_mu_ratio_vs_drop"] = float(r_m.statistic)

def bracket(cs, key):
    """Sort ascending by ratio; threshold bracket = (last ratio before the first cell with drop <= 3, that ratio).
    monotone = no cell above the bracket drops > 3 pp."""
    cs = sorted(cs, key=lambda c: c[key])
    first_ok = next((i for i, c in enumerate(cs) if c["coverage_drop_pp"] <= THR), None)
    if first_ok is None:
        return {"monotone": True, "bracket": None, "note": "all cells drop > 3 pp"}
    mono = all(c["coverage_drop_pp"] <= THR for c in cs[first_ok:])
    lo = cs[first_ok - 1][key] if first_ok > 0 else None
    return {"monotone": bool(mono), "bracket": [lo, cs[first_ok][key]] if mono else None,
            "n_cells": len(cs), "n_drop_gt_3pp": int(sum(c["coverage_drop_pp"] > THR for c in cs)),
            "max_ratio_with_drop_gt_3pp": max([c[key] for c in cs if c["coverage_drop_pp"] > THR], default=None),
            "min_ratio_with_drop_le_3pp": min([c[key] for c in cs if c["coverage_drop_pp"] <= THR], default=None)}


ptq_main = [c for c in main if c["method"] != "qat"]
rule["by_family"] = {
    "all9_sigma_ratio": bracket(main, "ratio_width_over_sigma_pert"),
    "all9_mu_ratio": bracket(main, "ratio_width_over_mu_pert"),
    "ptq6_sigma_ratio": bracket(ptq_main, "ratio_width_over_sigma_pert"),
    "ptq6_mu_ratio": bracket(ptq_main, "ratio_width_over_mu_pert"),
    "qat3_max_drop_pp": max(c["coverage_drop_pp"] for c in main if c["method"] == "qat"),
}
rule["sigma_ratio_threshold_identified"] = rule["by_family"]["all9_sigma_ratio"]["monotone"] and rule["by_family"]["all9_sigma_ratio"]["bracket"] is not None
rule["mu_ratio_ptq_threshold_identified"] = rule["by_family"]["ptq6_mu_ratio"]["monotone"] and rule["by_family"]["ptq6_mu_ratio"]["bracket"] is not None

qr = json.load(open(os.path.join(RUNS, "quant_results_v2.json")))
prior = {"ort_dynamic_int8_v2_delta_coverage_pp": 100 * qr["test_a"]["delta_coverage90"],
         "ort_dynamic_int8_v2_max_abs_mean_diff": qr["test_a"]["max_abs_mean_diff"]}
width_ok = all(abs(models_out[n]["width_rel_error"]) <= 0.15 for n in ("v2", "r5.0", "r2.4"))
res = {
    "task": "T5.1", "scale": "toy",
    "decision_v2_plus_three_variants": "9 main cells = 3 models {v2 (8.6, existing MLP), r5.0 (retrained, 5), r2.4 (retrained, 2.4)} x 3 methods. "
        "A retrained 8.6 variant (r8.6x, 10k samples) is reported as 3 EXTRA cells and excluded from the main rule.",
    "test_set": "test (a): mu 0.4 seed 3, odd pebble ids", "interval": "central 90% Gaussian", "interval_scale": round(Z90, 4),
    "models": models_out, "cells": cells, "rule": rule, "prior_ort": prior,
    "seeds": {"fit": 1234, "train_subsample": 7, "calibration_subsample": 11, "bootstrap": 99, "bootstrap_resamples": NB},
    "wall_s": time.time() - t_all,
    "acceptance": {"passed": bool(len(main) == 9 and width_ok),
                   "table_cells": len(main), "achieved_widths_within_15pct_of_target": bool(width_ok), "width_tolerance_rel": 0.15,
                   "sigma_ratio_threshold_identified": rule["sigma_ratio_threshold_identified"], "mu_ratio_ptq_threshold_identified": rule["mu_ratio_ptq_threshold_identified"], "note": "table complete; the brief's sigma-perturbation ratio does not order the drops (non-monotone), a width/mu-perturbation threshold holds for the six PTQ cells only"},
}
json.dump(res, open(OUT, "w"), indent=1)
print(json.dumps(rule, indent=1))
