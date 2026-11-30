"""TD.6 analysis: per-type coverage/RMSE/perturbation tables from saved hls4ml predictions -> results_TD_6.json and figs."""
import glob, json, os, re
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
Z90 = 1.6448536269514722
D = np.load(os.path.join(HERE, "heldout_inputs.npz"))
y, mu_f, lv_f = D["y"].astype(float), D["mu_f32"].astype(float), D["lv_f32"].astype(float)
sg_f = np.exp(0.5 * lv_f)
SETS = {"test_in": slice(0, 250), "test_ood": slice(250, 750)}
WIDTHS = [(16, 6), (12, 4), (10, 4), (8, 3), (6, 2)]
EXTRA = [(14, 6), (18, 6), (20, 6), (24, 6)]
N_BOOT, SEED = 2000, 1234


def stats_for(mu, lv, sl):
    yy, mf, sf = y[sl], mu_f[sl], sg_f[sl]
    with np.errstate(all="ignore"):
        s = np.exp(0.5 * lv[sl])
    mq = mu[sl]
    finite = np.isfinite(mq) & np.isfinite(s) & (s > 0)
    hit = (np.abs(yy - mq) <= Z90 * s) & finite
    r = {"n": int(len(yy)), "n_nonfinite": int((~finite).sum()), "coverage90": float(hit.mean())}
    rng = np.random.default_rng(SEED)
    b = hit[rng.integers(0, len(hit), (N_BOOT, len(hit)))].mean(1)
    r["coverage90_boot95ci"] = [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
    r["rmse"] = float(np.sqrt(np.mean((mq - yy) ** 2)))
    r["mean_width90"] = float(np.mean(2 * Z90 * s))
    dmu = mq - mf
    r["rms_mu_pert"] = float(np.sqrt(np.mean(dmu ** 2)))
    r["rms_sigma_pert"] = float(np.sqrt(np.mean((s - sf) ** 2)))
    u = np.abs(dmu) / sf
    r["max_abs_mu_pert_over_sigma"] = float(np.max(u))
    r["median_abs_mu_pert_over_sigma"] = float(np.median(u))
    r["max_abs_mu_pert"] = float(np.max(np.abs(dmu)))
    return r


def finish(r, ref):
    r["coverage_drop_pp"] = 100 * (ref["coverage90"] - r["coverage90"])
    r["ratio_sigma"] = ref["mean_width90"] / r["rms_sigma_pert"] if r["rms_sigma_pert"] > 0 else None
    r["ratio_mu"] = ref["mean_width90"] / r["rms_mu_pert"] if r["rms_mu_pert"] > 0 else None
    r["fails_drop_C2"] = bool(r["coverage_drop_pp"] > 3.0)
    r["fails_band_literal_C1"] = bool(not (0.87 <= r["coverage90"] <= 0.93))
    r["fails_twosided_C1p"] = bool(abs(r["coverage_drop_pp"]) > 3.0)
    return r


out = {"task": "TD.6", "scale": "toy", "model": "seismic MLP 23-64-64-2 (seismic_toy/ml/model.pt)",
       "toolchain": "hls4ml 1.3.0, Vivado backend, io_parallel, Latency, reuse 1, zig c++ C-sim (T5.2 venv)", "emulation_used": False,
       "sets": {"test_in": "odd-indexed test_in records, n=250", "test_ood": "all test_ood records, n=500"}, "z90": Z90}
ref_f = {k: stats_for(mu_f, lv_f, sl) for k, sl in SETS.items()}
for k in ref_f:
    ref_f[k]["rms_mu_pert"] = 0.0
out["input_abs_z_max"] = {k: float(np.abs(D["X"][sl]).max()) for k, sl in SETS.items()}
out["float32"] = {k: {"coverage90": v["coverage90"], "rmse": v["rmse"], "mean_width90": v["mean_width90"],
                      "coverage90_boot95ci": v["coverage90_boot95ci"]} for k, v in ref_f.items()}


def load(tag):
    P = np.load(os.path.join(HERE, "preds", tag + ".npz"))
    return P["mu"].astype(float), P["lv"].astype(float)


ref = {}
mu, lv = load("ref_wide_32_12")
out["ref_hls_ap_fixed_32_12"] = {}
for k, sl in SETS.items():
    s = finish(stats_for(mu, lv, sl), ref_f[k])
    out["ref_hls_ap_fixed_32_12"][k] = s
types = []
for fam, suffix in (("trn_wrap", "trn_wrap"), ("rnd_sat", "rnd_sat")):
    for t, i in WIDTHS:
        types.append((f"{fam}_{t}_{i}", f"w{t}_{i}_{suffix}", fam, t, i))
for t, i in EXTRA:
    types.append((f"trn_wrap_{t}_{i}", f"x{t}_{i}_trn_wrap", "supp_trn_wrap", t, i))
out["types"] = {}
for key, tag, fam, t, i in types:
    mu, lv = load(tag)
    ts = {"family": fam, "total_bits": t, "int_bits": i,
          "type": f"ap_fixed<{t},{i}>" if fam != "rnd_sat" else f"ap_fixed<{t},{i},AP_RND,AP_SAT>"}
    for k, sl in SETS.items():
        ts[k] = finish(stats_for(mu, lv, sl), ref_f[k])
    out["types"][key] = ts


# first failure walking wide to narrow, narrowest passing type
def first_fail(fam, k, flag):
    for t, i in WIDTHS:
        if out["types"][f"{fam}_{t}_{i}"][k][flag]:
            return t
    return None


out["first_fail"] = {fam: {k: {f: first_fail(fam, k, f) for f in ("fails_drop_C2", "fails_band_literal_C1", "fails_twosided_C1p")}
                           for k in SETS} for fam in ("trn_wrap", "rnd_sat")}
out["narrowest_passing_C2"] = {}
for k in SETS:
    for name, fams in (("all_types", None), ("trn_wrap_family_incl_supp", ("trn_wrap", "supp_trn_wrap")), ("rnd_sat", ("rnd_sat",))):
        c = [(v["total_bits"], key) for key, v in out["types"].items() if (fams is None or v["family"] in fams) and not v[k]["fails_drop_C2"]]
        if c:
            b, key = min(c)
            v = out["types"][key]
            out["narrowest_passing_C2"][f"{k}/{name}"] = {"type_key": key, "type": v["type"], "total_bits": b,
                                                       "coverage90": v[k]["coverage90"], "max_abs_mu_pert_over_sigma": v[k]["max_abs_mu_pert_over_sigma"],
                                                       "median_abs_mu_pert_over_sigma": v[k]["median_abs_mu_pert_over_sigma"], "ratio_sigma": v[k]["ratio_sigma"],
                                                       "ratio_mu": v[k]["ratio_mu"]}
        else:
            out["narrowest_passing_C2"][f"{k}/{name}"] = None
# narrowest type passing the two-sided C1' (reported alongside, prereg), per set and on both sets together
out["narrowest_passing_C1p"] = {}
for name, fams in (("all_types", None), ("trn_wrap_family_incl_supp", ("trn_wrap", "supp_trn_wrap")), ("rnd_sat", ("rnd_sat",))):
    for k in list(SETS) + ["both_sets"]:
        ks = list(SETS) if k == "both_sets" else [k]
        c = [(v["total_bits"], key) for key, v in out["types"].items() if (fams is None or v["family"] in fams) and not any(v[x]["fails_twosided_C1p"] for x in ks)]
        if c:
            b, key = min(c)
            v = out["types"][key]
            out["narrowest_passing_C1p"][f"{k}/{name}"] = {"type_key": key, "type": v["type"], "total_bits": b,
                **{x: {"coverage90": v[x]["coverage90"], "max_abs_mu_pert_over_sigma": v[x]["max_abs_mu_pert_over_sigma"],
                       "median_abs_mu_pert_over_sigma": v[x]["median_abs_mu_pert_over_sigma"], "ratio_sigma": v[x]["ratio_sigma"],
                       "ratio_mu": v[x]["ratio_mu"], "rmse": v[x]["rmse"]} for x in SETS}}
        else:
            out["narrowest_passing_C1p"][f"{k}/{name}"] = None
# T5.1 statements
out["t51_rule"] = {}
for k in SETS:
    rows = [(v[k]["ratio_sigma"], v[k]["ratio_mu"], v[k]["coverage_drop_pp"]) for v in out["types"].values()
            if v[k]["ratio_sigma"] is not None and v[k]["ratio_mu"] is not None and v[k]["n_nonfinite"] == 0]
    a = np.array(rows)
    sr = stats.spearmanr(a[:, 0], a[:, 2])[0]
    mr = stats.spearmanr(a[:, 1], a[:, 2])[0]
    fail = a[a[:, 2] > 3]
    ok = a[a[:, 2] <= 3]
    d = {"n_types": int(len(a)), "spearman_ratio_sigma_vs_drop": float(sr), "spearman_ratio_mu_vs_drop": float(mr),
         "n_drop_gt_3pp": int(len(fail))}
    for nm, col in (("ratio_sigma", 0), ("ratio_mu", 1)):
        top_fail = float(fail[:, col].max()) if len(fail) else None
        bot_ok = float(ok[ok[:, col] > (top_fail if top_fail is not None else -1)][:, col].min()) if len(ok) and (top_fail is None or (ok[:, col] > top_fail).any()) else None
        mono = bool(len(fail) == 0 or len(ok) == 0 or ok[:, col].min() > fail[:, col].max())
        d[nm] = {"largest_ratio_with_drop_gt_3pp": top_fail, "smallest_ratio_above_with_drop_le_3pp": bot_ok, "monotone_threshold_exists": mono}
    out["t51_rule"][k] = d
# acceptance
f32_in = out["float32"]["test_in"]["coverage90"]
res0 = json.load(open(os.path.join(os.environ.get("SEISMIC_TOY_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "seismic_toy")), "ml", "results_seismic.json")))
a1 = abs(f32_in - res0["test_in"]["coverage90"]) < 1e-9 and abs(out["float32"]["test_ood"]["coverage90"] - res0["test_ood"]["coverage90"]) < 1e-9
a1b = abs(out["ref_hls_ap_fixed_32_12"]["test_in"]["coverage90"] - f32_in) < 0.002
a2 = all(np.isfinite(v[k][f]) for v in out["types"].values() for k in SETS for f in ("rms_mu_pert", "rms_sigma_pert", "max_abs_mu_pert_over_sigma", "median_abs_mu_pert_over_sigma") if v["family"] != "x") and \
    all(f"{fam}_{t}_{i}" in out["types"] for fam in ("trn_wrap", "rnd_sat") for t, i in WIDTHS)
a3 = all(v[k]["fails_drop_C2"] == bool(v[k]["coverage_drop_pp"] > 3.0) and v[k]["fails_band_literal_C1"] == bool(not (0.87 <= v[k]["coverage90"] <= 0.93))
         and v[k]["fails_twosided_C1p"] == bool(abs(v[k]["coverage_drop_pp"]) > 3.0) for v in out["types"].values() for k in SETS)
a4 = all(v[k]["rms_sigma_pert"] <= 0 or abs(v[k]["ratio_sigma"] - out["float32"][k]["mean_width90"] / v[k]["rms_sigma_pert"]) < 1e-12 for v in out["types"].values() for k in SETS)
out["acceptance"] = {"A1_float32_reproduced_1e-9": bool(a1), "A1_ref_32_12_within_0.002_test_in": bool(a1b),
                     "A2_all_types_both_sets_finite_perturbations": bool(a2), "A3_flags_follow_criteria": bool(a3),
                     "A4_ratios_follow_definitions": bool(a4), "passed": bool(a1 and a1b and a2 and a3 and a4)}
json.dump(out, open(os.path.join(HERE, "results_TD_6.json"), "w"), indent=1)
print(json.dumps(out["acceptance"]), json.dumps(out["first_fail"]))

# figures from the JSON
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = json.load(open(os.path.join(HERE, "results_TD_6.json")))
os.makedirs(os.path.join(HERE, "figs"), exist_ok=True)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for a_, k in zip(ax, SETS):
    for fam, mk in (("trn_wrap", "o-"), ("rnd_sat", "s--"), ("supp_trn_wrap", "^:")):
        pts = sorted([(v["total_bits"], v[k]["coverage90"]) for v in R["types"].values() if v["family"] == fam])
        a_.plot(*zip(*pts), mk, label=fam)
    a_.axhline(R["float32"][k]["coverage90"], color="k", lw=1, label="float32")
    a_.axhline(R["float32"][k]["coverage90"] - 0.03, color="gray", lw=1, ls=":", label="float32 minus 3 pp")
    a_.set_xlabel("total bits"); a_.set_title(k)
ax[0].set_ylabel("90% Gaussian coverage"); ax[0].legend(fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "coverage_vs_bits.png"), dpi=130)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
for a_, k in zip(ax, SETS):
    for key, v in R["types"].items():
        if v[k]["n_nonfinite"] == 0:
            a_.scatter(v[k]["median_abs_mu_pert_over_sigma"], v[k]["coverage_drop_pp"], c="C0" if v["family"] != "rnd_sat" else "C1")
    a_.axhline(3, color="gray", ls=":"); a_.set_xscale("log"); a_.set_xlabel("median |mu pert| / sigma"); a_.set_title(k)
ax[0].set_ylabel("coverage drop (pp)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "drop_vs_pert_over_sigma.png"), dpi=130)
