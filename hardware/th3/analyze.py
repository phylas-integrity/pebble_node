"""TH.3 analysis: raw part_*.npz -> results/results_TH_3.json (+ results/T.. copy) and figs/cov_vs_k.png"""
import json, os
import numpy as np
from emu import *
import run

KS = run.KS
THR = 0.85
fx = run.fx
H = os.path.dirname(os.path.abspath(__file__))


def stats(c):
    c = np.asarray(c)
    return {"n_sets": int(len(c)), "median": float(np.median(c)), "p05": float(np.percentile(c, 5)), "p95": float(np.percentile(c, 95)),
            "mean": float(c.mean()), "min": float(c.min()), "max": float(c.max()), "frac_below_0p85": float(np.mean(c < THR))}


def cls(b):
    return "sign" if b == fx.W - 1 else ("integer" if b >= fx.F else "fraction")


def main():
    base_mu, base_lv = forward(fx, run.params, run.Z)
    base = run.cov(base_mu, base_lv)
    t52 = json.load(open(os.path.join(H, "..", "..", "results", "T5.2.json")))
    P = np.load(os.path.join(T52, "preds", "w12_4_rnd_sat.npz"))
    emu_check = {"max_abs_mu_diff": float(np.abs(base_mu - P["mu"]).max()), "max_abs_lv_diff": float(np.abs(base_lv - P["lv"]).max()),
                 "n_mismatch": int(np.sum((base_mu != P["mu"]) | (base_lv != P["lv"]))), "n": int(len(base_mu)),
                 "coverage90_emulated": base, "coverage90_t5_2": t52["widths"]["rnd_sat_12_4"]["coverage90"]}
    per_k, k1_sets, raw = {}, None, {}
    for k in KS:
        d = np.load(os.path.join(H, "part_%d.npz" % k))
        raw[k] = d["cov"]
        per_k[str(k)] = stats(d["cov"])
        if k == 1:
            k1 = d
    bits_to_85 = next((k for k in KS if per_k[str(k)]["median"] < THR), None)
    # k = 1 split by the class of the flipped bit: (a) among the 200 uniform sets, (b) stratified 200 sets per class
    g = k1["sets"][:, 0]
    cl = np.array([cls(int(x % fx.W)) for x in g])
    pooled = {c: dict(stats(k1["cov"][cl == c]), share_of_sets=float(np.mean(cl == c))) if np.any(cl == c) else {"n_sets": 0} for c in ("sign", "integer", "fraction")}
    S = np.load(os.path.join(H, "part_strat.npz"))
    strat = {c: stats(S["strat_" + n]) for c, n in (("sign", "sign"), ("integer", "int"), ("fraction", "frac"))}
    nb = n_params(run.params) * fx.W
    res = {"task": "TH.3", "scale": "toy",
           "design": "single-bit flips in stored weight and bias codes of the v2 MLP, bit-exact numpy emulation of hls4ml ap_fixed",
           "fixed_point_type": "ap_fixed<12,4,AP_RND,AP_SAT>", "type_total_bits": fx.W, "type_int_bits_incl_sign": fx.I, "type_frac_bits": fx.F,
           "type_choice": "smallest type in the T5.2 report that keeps calibration (first failing width is ap_fixed<10,4,AP_RND,AP_SAT>); the T5.2 report states no single recommendation",
           "n_params": n_params(run.params), "total_stored_bits": nb, "n_weight_params": int(sum(p[0].size for p in run.params)), "n_bias_params": int(sum(p[1].size for p in run.params)),
           "seed": run.SEED, "sets_per_k": run.NSET, "ks": KS, "n_heldout": int(len(run.y)), "heldout": t52["heldout"],
           "coverage_definition": "nominal central 90% Gaussian interval (z = 1.6448536269514722) on real burnup units, as T5.2",
           "threshold": THR, "baseline_coverage90_no_fault": base, "emulator_vs_t5_2": emu_check,
           "csim_cross_check": json.load(open(os.path.join(H, "csim_check.json"))),
           "per_k": per_k, "bits_to_85": bits_to_85,
           "bits_to_85_note": ("smallest k whose median coverage over the 200 sets is below 0.85" if bits_to_85 is not None else "no k <= 128 has median coverage below 0.85"),
           "bits_to_85_band_p05_p95": ([per_k[str(bits_to_85)]["p05"], per_k[str(bits_to_85)]["p95"]] if bits_to_85 is not None else None),
           "k1_by_bit_class_uniform_sets": pooled, "k1_by_bit_class_stratified": strat,
           "bit_classes": {"sign": "bit 11", "integer": "bits 8 to 10 (3 non-sign integer bits)", "fraction": "bits 0 to 7"}}
    json.dump(res, open(os.path.join(H, "results_TH_3.json"), "w"), indent=1)
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    med = [per_k[str(k)]["median"] for k in KS]
    ax.fill_between(KS, [per_k[str(k)]["p05"] for k in KS], [per_k[str(k)]["p95"] for k in KS], alpha=0.3, label="5th to 95th percentile")
    ax.plot(KS, med, "o-", label="median")
    ax.axhline(THR, ls="--", c="k", lw=1, label="0.85"); ax.axhline(base, ls=":", c="gray", lw=1, label="no fault")
    ax.set_xscale("log", base=2); ax.set_xlabel("number of single-bit flips k"); ax.set_ylabel("90% interval coverage")
    ax.set_title("TH.3: coverage vs bit flips, ap_fixed<12,4,RND,SAT>"); ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(os.path.join(H, "figs", "cov_vs_k.png"), dpi=150)


if __name__ == "__main__":
    main()
