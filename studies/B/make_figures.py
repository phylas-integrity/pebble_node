"""Study B figures. Every plotted value and every number in a label is read from the results JSONs; none is typed here."""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "studies", "B", "figures")
os.makedirs(OUT, exist_ok=True)


def J(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


T21, T22, T42 = J("results", "T2.1.json"), J("results", "T2.2.json"), J("results", "T4.2.json")
T61, T62 = J("results", "T6.1.json"), J("monitoring", "t6_2", "results_T6_2.json")
R32 = J("measurement", "r3_2", "results_R3_2.json")
BAND = T21["band"]
lines = [v for k, v in R32["ratios_after"].items() if not k.startswith("background")]
QUAL = "spectrum_model: %s (absolute counts %.2f-%.2fx Nabielek Table 1)" % (T42["spectrum_model"], min(lines), max(lines))
C_WITH, C_WITHOUT, C_A, C_B = "#0072B2", "#D55E00", "#009E73", "#CC79A7"


def finish(fig, name):
    fig.text(0.01, 0.005, QUAL, fontsize=7, color="#444444", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(OUT, name), dpi=150)
    plt.close(fig)


# Figure 1: T4.2 coverage vs sensitivity, with and without the s input
sens = sorted(T42["per_level"]["with"], key=float)
x = [float(s) for s in sens]
fig, ax = plt.subplots(figsize=(6, 4))
ax.axhspan(BAND[0], BAND[1], color="#cccccc", alpha=0.5, label="acceptance band")
for key, col, lab in (("with", C_WITH, "with sensitivity input (T2.1 model)"), ("without", C_WITHOUT, "without sensitivity input")):
    v = [T42["per_level"][key][s]["coverage"]["value"] for s in sens]
    lo = [T42["per_level"][key][s]["coverage"]["ci"][0] for s in sens]
    hi = [T42["per_level"][key][s]["coverage"]["ci"][1] for s in sens]
    ax.errorbar(x, v, yerr=[[a - b for a, b in zip(v, lo)], [b - a for a, b in zip(v, hi)]], marker="o", color=col, label=lab, capsize=3)
ax.set_xlabel("detector sensitivity s (relative)")
ax.set_ylabel("conformal interval coverage (test)")
ax.set_title("T4.2: coverage under sensitivity drift")
ax.legend(fontsize=7, loc="lower center")
finish(fig, "fig1_t4_2_coverage_vs_sensitivity.png")

# Figure 2: T2.1 vs T2.2 by sensitivity (coverage, NLL)
s21 = T21["per_sensitivity"]
sens2 = sorted(s21, key=float)
x2 = [float(s) for s in sens2]
fig, axs = plt.subplots(1, 2, figsize=(9, 3.8))
axs[0].axhspan(BAND[0], BAND[1], color="#cccccc", alpha=0.5)
axs[0].plot(x2, [s21[s]["coverage_conformal"] for s in sens2], "o-", color=C_WITH, label="T2.1 template-feature MLP")
axs[0].plot(x2, [T22["per_sensitivity"][s]["coverage"] for s in sens2], "s-", color=C_WITHOUT, label="T2.2 1D CNN (attempt %d)" % T22["attempt"])
axs[0].set_xlabel("detector sensitivity s (relative)")
axs[0].set_ylabel("conformal interval coverage (test)")
axs[0].set_title("coverage (grey: acceptance band)")
axs[0].legend(fontsize=7, loc="lower center")
axs[1].plot(x2, [s21[s]["nll"] for s in sens2], "o-", color=C_WITH, label="T2.1")
axs[1].plot(x2, [T22["per_sensitivity"][s]["nll"] for s in sens2], "s-", color=C_WITHOUT, label="T2.2")
axs[1].set_xlabel("detector sensitivity s (relative)")
axs[1].set_ylabel("NLL (nats per row, lower is better)")
axs[1].set_title("negative log-likelihood")
axs[1].legend(fontsize=7)
finish(fig, "fig2_t2_1_vs_t2_2.png")

# Figure 3: TPR at the 5 percent step by throughput and cadence, T6.1 vs T6.2, against the TPR requirement
def tpr(tab, key, off):
    out = {}
    for r in tab["table"]:
        out[(r["throughput"], r["cadence"])] = [o["tpr"] for o in r[key] if o["offset"] == off][0]
    return out


off = 0.05
a = tpr(T61, "offsets", off)
b = tpr(T62, "offsets", off)
c = tpr(T62, "offsets_burnup_scale", off)
keys = sorted(a, key=lambda k: (k[0], T61["design_params"]["cadence_hours"][k[1]]))
fig, ax = plt.subplots(figsize=(8, 4))
w = 0.27
xs = range(len(keys))
ax.bar([i - w for i in xs], [a[k] for k in keys], w, color=C_WITH, label="T6.1 Cs-137 CUSUM, sensitivity step")
ax.bar(list(xs), [b[k] for k in keys], w, color=C_WITHOUT, label="T6.2 Cs-134/Cs-137 ratio, sensitivity step")
ax.bar([i + w for i in xs], [c[k] for k in keys], w, color=C_A, label="T6.2 ratio, burnup-scale bias")
ax.axhline(T61["design_params"]["tpr_limit"], color="black", ls="--", lw=1, label="required TPR")
ax.set_xticks(list(xs))
ax.set_xticklabels(["%s pebbles/day\ncadence %s" % (k[0], k[1]) for k in keys], fontsize=7)
ax.set_ylabel("true-positive rate at the %g offset" % off)
ax.set_title("T6.1 / T6.2: detection of drift by monitoring statistic")
ax.legend(fontsize=7, loc="upper left")
finish(fig, "fig3_t6_tpr_by_fault.png")
print("wrote", sorted(os.listdir(OUT)))
