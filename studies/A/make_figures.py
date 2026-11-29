"""Study A figures and draft_numbers.json. Every plotted value and number in a label is read from the results JSONs; none is typed here."""
import json
import os
import numpy as np
from scipy.stats import norm, spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "studies", "A", "figures")
os.makedirs(OUT, exist_ok=True)


def J(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


T51, T52 = J("results", "T5.1.json"), J("results", "T5.2.json")
TH3, K = J("hardware", "th3", "results_TH_3.json"), J("hardware", "th3", "constants.json")
TD6 = J("seismic", "td6", "results_TD_6.json")
Z = K["z_90_two_sided"]
NOM = 2 * norm.cdf(Z) - 1          # nominal central coverage, derived from z
THR_PP = T52["criteria"]["drop_pp_max"]
C_A, C_B, C_C, C_D = "#0072B2", "#D55E00", "#009E73", "#CC79A7"


def c_fix(r, s):
    """Coverage of the interval mu_q +- z s sigma when the truth is N(mu_f, sigma^2) and mu_q = mu_f + r sigma."""
    return norm.cdf(Z * s - r) - norm.cdf(-Z * s - r)


def c_rnd(r, s):
    """Same, with the mu perturbation ~ N(0, (r sigma)^2) independent of the truth."""
    return 2 * norm.cdf(Z * s / np.sqrt(1 + r ** 2)) - 1


def bound_pp(r, eps):
    s = max(0.0, 1 - eps)
    return 100 * (NOM - c_fix(r, s))


pts = []


def add(src, label, family, cov_f, cov_q, width, mu_rms, sig_rms, drop_pp, drop_lo):
    sb = width / (2 * Z)
    r, eps = mu_rms / sb, sig_rms / sb
    b = bound_pp(r, eps)
    pts.append(dict(src=src, label=label, family=family, cov_float=cov_f, cov_quant=cov_q, drop_pp=drop_pp,
                    drop_pp_lo=drop_lo, r=r, eps=eps, bound_pp=b, bound_mu_only_pp=bound_pp(r, 0.0),
                    pred_cov_fixed=c_fix(r, max(0.0, 1 - eps)), pred_cov_random=c_rnd(r, 1.0),
                    violates=bool(drop_pp > b), violates_ci=bool(drop_lo > b),
                    float_calibrated=bool(abs(cov_f - NOM) <= THR_PP / 100), fails_3pp=bool(drop_pp > THR_PP)))


for c in T51["cells"]:
    add("T5.1", "%s/%s" % (c["model"], c["method"]), "extra" if c["extra"] else "main", c["coverage90_float"], c["coverage90_quant"],
        c["mean_width90_float"], c["rms_mu_perturbation"], c["rms_sigma_perturbation"], c["coverage_drop_pp"],
        c["coverage_drop_pp_ci95_cluster"][0])
f32 = T52["float32"]
allw = dict(T52["widths"])
allw.update(T52["supplementary_trn_wrap_widths"])
for k, w in allw.items():
    dpp = 100 * (f32["coverage90"] - w["coverage90"])
    add("T5.2", w["type"], w["family"], f32["coverage90"], w["coverage90"], f32["mean_width90_real"],
        w["rms_mu_pert_real"], w["rms_sigma_pert_real"], dpp, 100 * (f32["coverage90"] - w["coverage90_cluster_ci"][1]))
for sset in ("test_in", "test_ood"):
    fl = TD6["float32"][sset]
    for k, t in TD6["types"].items():
        d = t[sset]
        add("TD.6/" + sset, t["type"], t["family"], fl["coverage90"], d["coverage90"], fl["mean_width90"],
            d["rms_mu_pert"], d["rms_sigma_pert"], d["coverage_drop_pp"], 100 * (fl["coverage90"] - d["coverage90_boot95ci"][1]))
        pts[-1]["median_u"], pts[-1]["max_u"] = d["median_abs_mu_pert_over_sigma"], d["max_abs_mu_pert_over_sigma"]
        pts[-1]["pred_cov_fixed_at_median_u"] = c_fix(d["median_abs_mu_pert_over_sigma"], max(0.0, 1 - pts[-1]["eps"]))

N = {"z90": Z, "nominal_coverage": NOM, "drop_threshold_pp": THR_PP, "points": pts}


def grp(f):
    g = [p for p in pts if f(p)]
    return dict(n=len(g), n_violate=sum(p["violates"] for p in g), n_violate_ci=sum(p["violates_ci"] for p in g),
                n_fail_3pp=sum(p["fails_3pp"] for p in g),
                n_bound_above_3pp_and_pass=sum((p["bound_pp"] > THR_PP) and not p["fails_3pp"] for p in g),
                n_bound_below_3pp_and_fail=sum((p["bound_pp"] <= THR_PP) and p["fails_3pp"] for p in g))


SRC = (("T5.1_all", lambda p: p["src"] == "T5.1"), ("T5.2", lambda p: p["src"] == "T5.2"),
       ("TD.6_test_in", lambda p: p["src"] == "TD.6/test_in"), ("TD.6_test_ood", lambda p: p["src"] == "TD.6/test_ood"))
N["groups"] = {"all": grp(lambda p: True), "T5.1_main": grp(lambda p: p["src"] == "T5.1" and p["family"] == "main"),
               "float_calibrated": grp(lambda p: p["float_calibrated"]),
               "float_calibrated_T5.1": grp(lambda p: p["float_calibrated"] and p["src"] == "T5.1"),
               "float_calibrated_T5.2": grp(lambda p: p["float_calibrated"] and p["src"] == "T5.2")}
for name, f in SRC:
    N["groups"][name] = grp(f)
N["n_vacuous_bound"] = sum(p["eps"] >= 1 for p in pts)
N["n_vacuous_bound_by_src"] = {name: sum(p["eps"] >= 1 for p in pts if f(p)) for name, f in SRC}
N["violating_points_float_calibrated"] = [dict(src=p["src"], label=p["label"], r=p["r"], eps=p["eps"], drop_pp=p["drop_pp"], bound_pp=p["bound_pp"])
                                         for p in pts if p["violates"] and p["float_calibrated"]]
N["worst_violation"] = max(({"src": p["src"], "label": p["label"], "excess_pp": p["drop_pp"] - p["bound_pp"], "drop_pp": p["drop_pp"],
                             "bound_pp": p["bound_pp"], "r": p["r"], "eps": p["eps"]} for p in pts), key=lambda d: d["excess_pp"])
N["spearman_r_vs_drop"] = {}
N["r_separation"] = {}
for name, f in SRC:
    g = [p for p in pts if f(p)]
    N["spearman_r_vs_drop"][name] = float(spearmanr([p["r"] for p in g], [p["drop_pp"] for p in g])[0])
    fr = [p["r"] for p in g if p["fails_3pp"]]
    pr = [p["r"] for p in g if not p["fails_3pp"]]
    N["r_separation"][name] = dict(min_r_failing=min(fr), max_r_failing=max(fr), min_r_passing=min(pr), max_r_passing=max(pr),
                                   separable=bool(max(pr) < min(fr)) or bool(max(fr) < min(pr)))
# mean absolute difference between measured and predicted coverage, per source (fixed-shift prediction, sigma term included)
N["pred_error_pp"] = {name: float(np.mean([abs(100 * (p["cov_quant"] - p["pred_cov_fixed"])) for p in pts if f(p)])) for name, f in SRC}
rr = np.linspace(0, max(p["r"] for p in pts), 200001)
N["r_at_loss_threshold_sigma_unchanged"] = float(rr[np.argmax(100 * (NOM - c_fix(rr, 1.0)) >= THR_PP)])
N["small_r_coeff_zphi"] = float(Z * norm.pdf(Z))
N["small_eps_coeff_2zphi"] = float(2 * Z * norm.pdf(Z))
N["th3"] = {"baseline": TH3["baseline_coverage90_no_fault"], "threshold": TH3["threshold"], "bits_to_85": TH3["bits_to_85"],
            "k1_frac_below": TH3["per_k"]["1"]["frac_below_0p85"], "k1_p05": TH3["per_k"]["1"]["p05"],
            "k8_median": TH3["per_k"]["8"]["median"], "k8_frac_below": TH3["per_k"]["8"]["frac_below_0p85"],
            "k128_median": TH3["per_k"]["128"]["median"],
            "frac_below_sign": TH3["k1_by_bit_class_stratified"]["sign"]["frac_below_0p85"],
            "frac_below_integer": TH3["k1_by_bit_class_stratified"]["integer"]["frac_below_0p85"],
            "frac_below_fraction": TH3["k1_by_bit_class_stratified"]["fraction"]["frac_below_0p85"],
            "total_bits": TH3["total_stored_bits"], "sets_per_k": TH3["sets_per_k"]}
with open(os.path.join(ROOT, "studies", "A", "draft_numbers.json"), "w", encoding="utf-8") as f:
    json.dump(N, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))

QUAL = "toy scale; Study A: %s, %s, %s, %s" % (T51["task"], T52["task"], TH3["task"], TD6["task"])


def finish(fig, name):
    fig.text(0.01, 0.005, QUAL, fontsize=7, color="#444444", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(OUT, name), dpi=150)
    plt.close(fig)


# Figure 1: coverage vs total bits, T5.2 and TD.6
fig, axs = plt.subplots(1, 2, figsize=(9, 3.8))
ax = axs[0]
for fam, col, mk in (("trn_wrap", C_B, "o"), ("rnd_sat", C_A, "s")):
    g = sorted([(w["total_bits"], 100 * w["coverage90"]) for w in allw.values() if w["family"] in (fam, "supp_" + fam)])
    ax.plot([a for a, _ in g], [b for _, b in g], mk + "-", color=col, label=fam.replace("_", "/").upper())
ax.axhline(100 * f32["coverage90"], color="k", ls="--", lw=1, label="float32")
ax.axhline(100 * f32["coverage90"] - THR_PP, color="#888888", ls=":", lw=1, label="float32 minus drop threshold")
ax.axhspan(100 * T52["criteria"]["band_low"], 100 * T52["criteria"]["band_high"], color="#cccccc", alpha=0.4, label="T5.2 band")
ax.set_xlabel("total bits"); ax.set_ylabel("90% interval coverage (%)")
ax.set_title("%s burnup model, %s" % (T52["task"], "test (a)"), fontsize=9)
ax.legend(fontsize=6)
ax = axs[1]
for sset, col in (("test_in", C_C), ("test_ood", C_D)):
    for fam, mk, ls in (("trn_wrap", "o", "-"), ("rnd_sat", "s", "--")):
        g = sorted([(t["total_bits"], 100 * t[sset]["coverage90"]) for t in TD6["types"].values() if t["family"] in (fam, "supp_" + fam)])
        ax.plot([a for a, _ in g], [b for _, b in g], mk + ls, color=col, label="%s %s" % (sset, fam.replace("_", "/").upper()))
    ax.axhline(100 * TD6["float32"][sset]["coverage90"], color=col, ls=":", lw=1)
ax.set_xlabel("total bits"); ax.set_title("%s seismic model (dotted: float32)" % TD6["task"], fontsize=9)
ax.legend(fontsize=6)
finish(fig, "fig1_coverage_vs_bits.png")

# Figure 2: TH.3
fig, ax = plt.subplots(figsize=(5.5, 3.8))
ks = TH3["ks"]
ax.fill_between(ks, [TH3["per_k"][str(k)]["p05"] for k in ks], [TH3["per_k"][str(k)]["p95"] for k in ks], color=C_A, alpha=0.25,
                label="5th to 95th percentile over %d sets" % TH3["sets_per_k"])
ax.plot(ks, [TH3["per_k"][str(k)]["median"] for k in ks], "o-", color=C_A, label="median")
ax.axhline(TH3["threshold"], color=C_B, ls="--", label="threshold")
ax.axhline(TH3["baseline_coverage90_no_fault"], color="k", ls=":", label="no-fault coverage")
ax.set_xscale("log", base=2)
ax.set_xlabel("flipped stored bits k (of %d)" % TH3["total_stored_bits"]); ax.set_ylabel("90% interval coverage")
ax.set_title("%s bit flips, %s" % (TH3["task"], TH3["fixed_point_type"]), fontsize=9)
ax.legend(fontsize=7)
finish(fig, "fig2_th3_bitflips.png")

# Figure 3: measured drop vs r with the bound curve
fig, ax = plt.subplots(figsize=(7, 4.6))
rmax, rmin = max(p["r"] for p in pts), min(p["r"] for p in pts)
rg = np.logspace(np.log10(rmin), np.log10(rmax), 400)
ax.plot(rg, [bound_pp(r, 0.0) for r in rg], color="k", lw=1.5, label="bound, sigma unchanged")
ax.axhline(THR_PP, color="#888888", ls=":", lw=1, label="%s pp drop line" % THR_PP)
for src, col, mk in (("T5.1", C_A, "o"), ("T5.2", C_B, "s"), ("TD.6/test_in", C_C, "^"), ("TD.6/test_ood", C_D, "v")):
    g = [p for p in pts if p["src"] == src]
    ax.scatter([p["r"] for p in g if not p["violates"]], [p["drop_pp"] for p in g if not p["violates"]], marker=mk, facecolors="none", edgecolors=col, label=src + " within bound")
    ax.scatter([p["r"] for p in g if p["violates"]], [p["drop_pp"] for p in g if p["violates"]], marker=mk, color=col, label=src + " above bound")
ax.set_xscale("log")
ax.set_xlabel("r = RMS |delta mu| / mean sigma"); ax.set_ylabel("measured coverage drop (pp)")
ax.set_title("coverage drop against the perturbation-to-sigma ratio", fontsize=9)
ax.legend(fontsize=6, ncol=2)
finish(fig, "fig3_drop_vs_r.png")
print(N["groups"]); print(N["worst_violation"]); print(N["r_separation"]); print(N["spearman_r_vs_drop"])
print(N["violating_points_float_calibrated"]); print(N["r_at_loss_threshold_sigma_unchanged"]); print(N["pred_error_pp"])
