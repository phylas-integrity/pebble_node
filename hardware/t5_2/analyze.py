"""T5.2 step 3 (host python, no hls4ml): coverage curve, perturbations, analytic resources -> results/T5.2.json + figure."""
import json, math, os
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
Z90 = float(stats.norm.ppf(0.95))
D = np.load(os.path.join(HERE, "heldout_inputs.npz"))
y, groups, ym, ys = D["y"], D["groups"], float(D["ym"]), float(D["ys"])
mu_f, lv_f = D["mu_f32"].astype(np.float64), D["lv_f32"].astype(np.float64)
NB, SEED = 2000, 1234
BAND = (0.87, 0.93)
DROP = 0.03


def to_real(mu, lv):
    return mu * ys + ym, np.exp(0.5 * lv) * ys


def inside(m, s):
    return (y >= m - Z90 * s) & (y <= m + Z90 * s)


_u, _inv = np.unique(groups, return_inverse=True)
_n = np.bincount(_inv).astype(float)


def boot_ci(ins):
    k = np.bincount(_inv, weights=ins.astype(float))
    b = np.random.default_rng(SEED).integers(0, len(_u), size=(NB, len(_u)))
    cov = k[b].sum(1) / _n[b].sum(1)
    return [float(np.percentile(cov, 2.5)), float(np.percentile(cov, 97.5))]


m0, s0 = to_real(mu_f, lv_f)


def evalv(mu, lv):
    m, s = to_real(mu, lv)
    ins = inside(m, s)
    return {"coverage90": float(ins.mean()), "coverage90_cluster_ci": boot_ci(ins), "n": int(len(y)),
            "rms_mu_pert_std": float(np.sqrt(np.mean((mu - mu_f) ** 2))),
            "mean_mu_pert_std": float(np.mean(mu - mu_f)), "mean_logvar_pert": float(np.mean(lv - lv_f)),
            "rms_mu_pert_real": float(np.sqrt(np.mean((m - m0) ** 2))),
            "rms_sigma_pert_real": float(np.sqrt(np.mean((s - s0) ** 2))),
            "rms_sigma_rel_pert": float(np.sqrt(np.mean((s / s0 - 1) ** 2))),
            "rms_resid_real": float(np.sqrt(np.mean((y - m) ** 2))),
            "mean_width90_real": float(np.mean(2 * Z90 * s)),
            "nll_real": float(np.mean(0.5 * np.log(2 * np.pi * s ** 2) + 0.5 * ((y - m) / s) ** 2)),
            "n_nonfinite": int((~(np.isfinite(mu) & np.isfinite(lv))).sum())}


f32 = {"coverage90": float(inside(m0, s0).mean()), "coverage90_cluster_ci": boot_ci(inside(m0, s0)),
       "rms_resid_real": float(np.sqrt(np.mean((y - m0) ** 2))), "mean_width90_real": float(np.mean(2 * Z90 * s0)), "n": int(len(y))}
cov_f32 = f32["coverage90"]

WIDTHS = [(16, 6), (12, 4), (10, 4), (8, 3), (6, 2)]
res_w = {}
for fam in ("trn_wrap", "rnd_sat"):
    for t, i in WIDTHS:
        p = os.path.join(HERE, "preds", f"w{t}_{i}_{fam}.npz")
        if not os.path.exists(p):
            continue
        P = np.load(p)
        r = evalv(P["mu"].astype(np.float64), P["lv"].astype(np.float64))
        r.update({"total_bits": t, "int_bits": i, "frac_bits": t - i, "type": str(P["type"]), "family": fam,
                  "fails_band": bool(not (BAND[0] <= r["coverage90"] <= BAND[1])),
                  "fails_drop": bool(cov_f32 - r["coverage90"] > DROP),
                  "drop_pp": 100 * (cov_f32 - r["coverage90"])})
        r["calibration_fails"] = bool(r["fails_band"] or r["fails_drop"])
        res_w[f"{fam}_{t}_{i}"] = r
EXTRA = [(14, 6), (18, 6), (20, 6), (24, 6)]
extra = {}
for t, i in EXTRA:
    p = os.path.join(HERE, "preds", f"x{t}_{i}_trn_wrap.npz")
    if os.path.exists(p):
        P = np.load(p)
        r = evalv(P["mu"].astype(np.float64), P["lv"].astype(np.float64))
        r.update({"total_bits": t, "int_bits": i, "frac_bits": t - i, "type": str(P["type"]), "family": "trn_wrap_supplementary",
                  "fails_band": bool(not (BAND[0] <= r["coverage90"] <= BAND[1])),
                  "fails_drop": bool(cov_f32 - r["coverage90"] > DROP), "drop_pp": 100 * (cov_f32 - r["coverage90"])})
        r["calibration_fails"] = bool(r["fails_band"] or r["fails_drop"])
        extra[f"trn_wrap_{t}_{i}"] = r
ref = {}
pr = os.path.join(HERE, "preds", "ref_wide_32_12.npz")
if os.path.exists(pr):
    P = np.load(pr)
    ref = evalv(P["mu"].astype(np.float64), P["lv"].astype(np.float64))


def first_fail(fam, key):
    for t, i in WIDTHS:
        r = res_w.get(f"{fam}_{t}_{i}")
        if r and r[key]:
            return r["type"], t
    return None, None


ff = {}
for fam in ("trn_wrap", "rnd_sat"):
    ff[fam] = {}
    for crit, key in (("band", "fails_band"), ("drop", "fails_drop"), ("either", "calibration_fails")):
        ty, bits = first_fail(fam, key)
        ff[fam][crit] = ty
        ff[fam][crit + "_bits"] = bits

# ---- analytic resource estimate (NOT synthesis) ----
Wt = np.load(os.path.join(HERE, "weights.npz"))
layers = [("fc1", Wt["net_0_weight"], Wt["net_0_bias"]), ("fc2", Wt["net_2_weight"], Wt["net_2_bias"]),
          ("fc3", Wt["net_4_weight"], Wt["net_4_bias"])]
DSP_MIN_BITS = 9


def quant(w, T, I):
    q = 2.0 ** (T - I)
    v = np.floor(w * q)
    lo = -2 ** (T - 1)
    v = (v - lo) % (2 ** T) + lo
    return v / q


def resources(T, I):
    out = {"layers": {}}
    tot = {"mults_total": 0, "mults_nonzero": 0, "dsp": 0, "lut_mult": 0, "lut_add": 0}
    for name, Wm, b in layers:
        n_out, n_in = Wm.shape
        nz = int((quant(Wm, T, I) != 0).sum())
        use_dsp = T >= DSP_MIN_BITS
        lm = 0 if use_dsp else nz * T * T
        la = n_out * max(n_in - 1, 0) * T
        out["layers"][name] = {"n_in": n_in, "n_out": n_out, "mults": int(Wm.size), "mults_nonzero_after_quant": nz,
                               "dsp": nz if use_dsp else 0, "lut_mult": lm, "lut_add": la}
        tot["mults_total"] += int(Wm.size)
        tot["mults_nonzero"] += nz
        tot["dsp"] += nz if use_dsp else 0
        tot["lut_mult"] += lm
        tot["lut_add"] += la
    nparams = sum(l[1].size + l[2].size for l in layers)
    tot["n_params"] = int(nparams)
    tot["weight_bits"] = int(nparams * T)
    tot["bram18k_if_reuse_gt1"] = int(math.ceil(nparams * T / 18432))
    tot["lut_total_est"] = tot["lut_mult"] + tot["lut_add"]
    out["totals"] = tot
    return out


resource = {f"w{t}_{i}": resources(t, i) for t, i in WIDTHS}

r4 = {}
rp = os.path.join(HERE, "rule4ml_raw.csv")
if os.path.exists(rp):
    import pandas as pd
    df = pd.read_csv(rp)
    df = df[df["HLS4ML Version"] == "1.1.0"]
    for t, i in WIDTHS:
        g = df[df["Precision"] == f"ap_fixed<{t},{i}>"]
        r4[f"w{t}_{i}"] = {"n_rows_median_over_vivado_versions": int(len(g)), **{c.lower(): float(g[c].median()) for c in ("BRAM", "DSP", "FF", "LUT", "CYCLES")}}

acc = {"float32_cov90_reproduced": f32["coverage90"], "float32_cov90_published": 0.8887140287769785}
acc["float32_reproduced_ok"] = bool(abs(f32["coverage90"] - 0.8887140287769785) < 1e-9)
acc["ref_wide_cov_matches_f32"] = bool(ref and abs(ref["coverage90"] - cov_f32) < 0.002)
acc["all_five_widths_simulated"] = bool(all(f"trn_wrap_{t}_{i}" in res_w for t, i in WIDTHS))
acc["passed"] = bool(acc["float32_reproduced_ok"] and acc["ref_wide_cov_matches_f32"] and acc["all_five_widths_simulated"])

ipath = os.path.join(HERE, "hls_run_info.json")
info = json.load(open(ipath)) if os.path.exists(ipath) else {}
out = {"task": "T5.2", "scale": "toy",
       "model": "model_observed_v2.pt, MLP 3-64-64-2 ReLU, 4546 parameters", "heldout": "test (a): mu 0.4 seed 3, odd pebble ids",
       "n_heldout": int(len(y)), "input_z_min": float(D["Z"].min()), "input_z_max": float(D["Z"].max()), "n_pebbles": int(len(_u)), "bootstrap": {"type": "pebble-clustered", "n_resamples": NB, "seed": SEED},
       "float32": f32, "ref_hls_ap_fixed_32_12": ref,
       "criteria": {"band_low": BAND[0], "band_high": BAND[1], "drop_pp_max": 100 * DROP, "nominal_z": Z90, "drop_threshold_coverage": cov_f32 - DROP},
       "hls4ml": {k: info.get(k) for k in ("hls4ml", "backend", "io_type", "strategy", "reuse_factor", "frontend", "compiler")},
       "widths": res_w, "supplementary_trn_wrap_widths": extra, "first_fail": ff, "resources_analytic": resource,
       "resources_note": "analytic, not synthesis", "resources_rule4ml_pynq_z2_hls4ml1_1_0": r4, "rule4ml_note": "rule4ml 0.2.0 learned regressor (not synthesis), board pynq-z2, hls4ml 1.1.0 rows, median over Vivado versions 2019.1-2024.2, Latency, reuse 1; trained on small networks, treat as order of magnitude only", "dsp_min_operand_bits_assumed": DSP_MIN_BITS, "acceptance": acc}
json.dump(out, open(os.path.join(ROOT, "results", "T5.2.json"), "w"), indent=1)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(6.4, 4.2))
for fam, c, lab in (("trn_wrap", "tab:blue", "AP_TRN, AP_WRAP (hls4ml default)"), ("rnd_sat", "tab:orange", "AP_RND, AP_SAT")):
    pts = [res_w[f"{fam}_{t}_{i}"] for t, i in WIDTHS if f"{fam}_{t}_{i}" in res_w]
    if not pts:
        continue
    x = [p["total_bits"] for p in pts]
    yv = [100 * p["coverage90"] for p in pts]
    lo = [100 * (p["coverage90"] - p["coverage90_cluster_ci"][0]) for p in pts]
    hi = [100 * (p["coverage90_cluster_ci"][1] - p["coverage90"]) for p in pts]
    ax.errorbar(x, yv, yerr=[lo, hi], marker="o", capsize=3, color=c, label=lab)
    if fam == "trn_wrap" and extra:
        allp = sorted(pts + list(extra.values()), key=lambda p: p["total_bits"])
        ax.plot([p["total_bits"] for p in allp], [100 * p["coverage90"] for p in allp], color=c, ls=":", lw=0.8)
        ax.plot([p["total_bits"] for p in extra.values()], [100 * p["coverage90"] for p in extra.values()], "s", color=c, mfc="none", label="AP_TRN, AP_WRAP supplementary widths")
ax.axhline(100 * cov_f32, color="k", ls="--", lw=1, label="float32 (%.1f%%)" % (100 * cov_f32))
ax.axhspan(100 * BAND[0], 100 * BAND[1], color="g", alpha=0.12, label="pre-registered band 87-93%")
ax.axhline(100 * (cov_f32 - DROP), color="r", ls=":", lw=1, label="float32 minus 3 pp")
ax.set_xlabel("total bits W of ap_fixed<W,I> (weights, activations, accumulators)")
ax.set_ylabel("nominal 90% interval coverage (%)")
ax.set_title("hls4ml C-sim coverage vs bit width, held-out test (a)")
ax.legend(fontsize=7, loc="lower right")
ax.grid(alpha=0.3)
fig.tight_layout()
os.makedirs(os.path.join(HERE, "figs"), exist_ok=True)
fig.savefig(os.path.join(HERE, "figs", "coverage_vs_bits.png"), dpi=150)
print(json.dumps({"first_fail": ff, "acceptance": acc}, indent=1))
for k, r in res_w.items():
    print(k, round(100 * r["coverage90"], 2), r["coverage90_cluster_ci"], round(r["rms_mu_pert_std"], 4), round(r["rms_sigma_rel_pert"], 4))
