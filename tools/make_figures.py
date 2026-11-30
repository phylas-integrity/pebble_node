"""Regenerate the README and Sphinx figures in docs/_static/img/.

Run from the repository root:

    python tools/make_figures.py

Every plotted value, and every number that appears in a label, is read from a committed results file
(JSON, CSV or Markdown table). No result is typed in this script. The architecture diagram
docs/_static/img/pipeline.svg is hand-written and is not produced here.

Outputs
    task_status.png                       task outcomes, parsed from CLOSEOUT_STATUS.md
    results_t3_1_coverage_per_pass.png    posterior/r3_3/completion_F6.json, posterior/r3_3/results_R3_3.json
    results_t2_nll_by_sensitivity.png     results/T2.1.json, results/T2.2.json, posterior/r3_1/results_R3_1.json
    results_th3_bitflips.png              hardware/th3/results_TH_3.json
    results_t6_cusum_tpr.png              results/T6.1.json
    results_r3_2_line_ratios.png          measurement/r3_2/table1_compare.csv, measurement/r3_2/results_R3_2.json
"""
import csv
import json
import os
import re

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "_static", "img")
DPI = 150

# Okabe-Ito colourblind-safe palette
BLUE, ORANGE, VERMILLION, GREEN = "#0072B2", "#E69F00", "#D55E00", "#009E73"
SKY, PURPLE, YELLOW, GREY = "#56B4E9", "#CC79A7", "#F0E442", "#999999"
INK, MUTED, BAND = "#222222", "#555555", "#d9d9d9"

plt.rcParams.update({
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "axes.linewidth": 0.8,
    "axes.edgecolor": "#444444",
    "axes.grid": True,
    "grid.color": "#cccccc",
    "grid.linewidth": 0.5,
    "grid.alpha": 0.6,
    "lines.linewidth": 1.2,
    "lines.markersize": 5,
    "legend.fontsize": 8,
    "legend.frameon": False,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})


def path(*p):
    return os.path.join(ROOT, *p)


def load_json(*p):
    with open(path(*p), encoding="utf-8") as f:
        return json.load(f)


def save(fig, name, footer=None):
    if footer:
        fig.text(0.01, 0.01, footer, fontsize=7, color=MUTED, ha="left", va="bottom")
    fig.savefig(os.path.join(OUT, name), dpi=DPI)
    plt.close(fig)
    print("wrote", os.path.relpath(os.path.join(OUT, name), ROOT))


def source_note(*files, extra=None):
    s = "source: " + ", ".join(files)
    if extra:
        s += "; " + extra
    return s


def yerr(value, ci):
    return [[value - ci[0]], [ci[1] - value]]


# ---------------------------------------------------------------------------------------------------------------
# Task status overview, parsed from CLOSEOUT_STATUS.md
# ---------------------------------------------------------------------------------------------------------------

# Grouping is by task-ID prefix; the review tasks R3.x are placed with the task they review.
GROUPS = [
    ("Inventory, detector, spectra", lambda t: t.startswith("T1.") or t == "R3.2"),
    ("Amortised posteriors", lambda t: t.startswith("T2.") or t == "R3.1"),
    ("Multi-pass update", lambda t: t.startswith("T3.") or t == "R3.3"),
    ("Calibration and shift", lambda t: t.startswith("T4.")),
    ("Quantisation and FPGA", lambda t: t.startswith("T5.") or t == "TH.3"),
    ("Drift monitoring", lambda t: t.startswith("T6.")),
    ("DEM timing and compute", lambda t: t.startswith("T7.") or t == "R3.5"),
    ("Station model and dose", lambda t: t.startswith("ST.") or t.startswith("TH.") or t == "R3.6"),
    ("Seismic second domain", lambda t: t.startswith("TD.")),
]

# outcome key -> (label, icon, colour)
OUTCOMES = {
    "passed": ("passed", "✓", BLUE),
    "caveat": ("passed with caveat", "!", ORANGE),
    "failed": ("failed", "✗", VERMILLION),
    "done": ("review done", "●", PURPLE),
    "open": ("open", "…", YELLOW),
    "not started": ("not started", "○", GREY),
}


def parse_closeout():
    rows = []
    with open(path("CLOSEOUT_STATUS.md"), encoding="utf-8") as f:
        for line in f:
            if not line.startswith("| ") or line.startswith("| task") or line.startswith("|---"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3:
                continue
            rows.append({"task": cells[0], "status": cells[1], "key": cells[2]})
    return rows


def classify(row):
    s, key = row["status"], row["key"]
    if s.startswith("not started"):
        return "not started", None
    if s.startswith("open"):
        return "open", None
    if s.startswith("done"):
        m = re.match(r"done:\s*(.*)", s)
        return "done", (m.group(1) if m else None)
    if s.startswith("failed"):
        m = re.match(r"failed:\s*(.*)", s)
        return "failed", (m.group(1) if m else None)
    if s.startswith("passed"):
        m = re.search(r"\((.*)\)", s)
        if m:
            return "caveat", m.group(1)
        m = re.match(r"(not achievable)", key)
        if m:
            return "caveat", "verdict " + m.group(1)
        return "passed", None
    return "open", s


def fig_task_status():
    rows = parse_closeout()
    for r in rows:
        r["outcome"], r["note"] = classify(r)
    grouped, used = [], set()
    for name, pred in GROUPS:
        members = [r for r in rows if pred(r["task"]) and r["task"] not in used]
        used.update(r["task"] for r in members)
        grouped.append((name, members))
    rest = [r for r in rows if r["task"] not in used]
    if rest:
        grouped.append(("Other", rest))
    grouped = [g for g in grouped if g[1]]

    ncol = max(len(m) for _, m in grouped)
    nrow = len(grouped)
    label_w, tile_w, tile_h, gap = 2.15, 1.18, 0.62, 0.1
    notes = [r for r in rows if r["note"] and r["outcome"] in ("caveat", "failed")]
    width = label_w + ncol * (tile_w + gap) + 0.2
    grid_h = nrow * (tile_h + gap)
    legend_h, notes_h = 0.55, 0.2 + 0.19 * len(notes)
    height = legend_h + grid_h + notes_h + 0.25
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")

    # legend with counts
    x = 0.15
    for k, (lab, icon, col) in OUTCOMES.items():
        n = sum(1 for r in rows if r["outcome"] == k)
        ax.add_patch(FancyBboxPatch((x, 0.15), 0.26, 0.26, boxstyle="round,pad=0,rounding_size=0.04",
                                    fc=col, ec="none"))
        ax.text(x + 0.13, 0.28, icon, ha="center", va="center", fontsize=9, color="white" if k != "open" else INK,
                fontweight="bold")
        t = ax.text(x + 0.34, 0.28, "%s (%d)" % (lab, n), ha="left", va="center", fontsize=8.5, color=INK)
        x += 0.34 + 0.075 * len(t.get_text()) + 0.35

    y = legend_h
    for name, members in grouped:
        ax.text(0.15, y + tile_h / 2, name, ha="left", va="center", fontsize=8.5, color=INK, fontweight="bold")
        for j, r in enumerate(members):
            lab, icon, col = OUTCOMES[r["outcome"]]
            x0 = label_w + j * (tile_w + gap)
            ax.add_patch(FancyBboxPatch((x0, y), tile_w, tile_h, boxstyle="round,pad=0,rounding_size=0.06",
                                        fc="white", ec=col, lw=1.4))
            ax.add_patch(FancyBboxPatch((x0, y), 0.24, tile_h, boxstyle="round,pad=0,rounding_size=0.06",
                                        fc=col, ec="none"))
            ax.text(x0 + 0.12, y + tile_h / 2, icon, ha="center", va="center", fontsize=10,
                    color="white" if r["outcome"] != "open" else INK, fontweight="bold")
            ax.text(x0 + 0.32, y + 0.22, r["task"], ha="left", va="center", fontsize=9, color=INK, fontweight="bold")
            short = {"caveat": "caveat", "done": "done"}.get(r["outcome"], lab)
            ax.text(x0 + 0.32, y + 0.44, short, ha="left", va="center", fontsize=7.5, color=MUTED)
        y += tile_h + gap

    y += 0.12
    ax.text(0.15, y, "Caveats and failure reasons (status column of CLOSEOUT_STATUS.md):", ha="left", va="center",
            fontsize=8, color=INK, fontweight="bold")
    for r in notes:
        y += 0.19
        ax.text(0.15, y, "%s  %s: %s" % (OUTCOMES[r["outcome"]][1], r["task"], r["note"]), ha="left", va="center",
                fontsize=7.5, color=MUTED)
    save(fig, "task_status.png")


# ---------------------------------------------------------------------------------------------------------------
# T3.1 / R3.3: coverage per pass after the refit, against the acceptance band
# ---------------------------------------------------------------------------------------------------------------

def fig_t3_1_coverage():
    f6 = load_json("posterior", "r3_3", "completion_F6.json")
    r33 = load_json("posterior", "r3_3", "results_R3_3.json")
    lo, hi = r33["band"]
    res = f6["results"]
    groups = sorted([k for k in res if k.startswith("pass_")], key=lambda k: int(k.split("_")[1])) + ["pooled"]
    xs = list(range(1, len(groups))) + [len(groups) + 0.5]

    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    fig.subplots_adjust(left=0.11, right=0.98, top=0.9, bottom=0.25)
    ax.axhspan(lo, hi, color=BAND, alpha=0.7, lw=0, zorder=0)
    ax.text(xs[-1] + 0.6, hi, "acceptance band\n[%.2f, %.2f]" % (lo, hi), ha="right", va="bottom", fontsize=7.5,
            color=MUTED)
    for g, x in zip(groups, xs):
        v_ind, ci_ind = res[g]["coverage_indep_bootstrap"]
        v_seq, ci_seq = res[g]["coverage_refit_bootstrap"]
        ax.errorbar(x - 0.13, v_ind, yerr=yerr(v_ind, ci_ind), fmt="s", color=GREY, mfc="white", ms=4.5,
                    capsize=2, lw=0.9)
        inside = lo <= v_seq <= hi
        ax.errorbar(x + 0.13, v_seq, yerr=yerr(v_seq, ci_seq), fmt="o", color=BLUE,
                    mfc=BLUE if inside else "white", mew=1.3, capsize=2, lw=1.1)
        if not inside:
            ax.annotate("outside band", (x + 0.13, v_seq), xytext=(9, 0), textcoords="offset points",
                        ha="left", va="center", fontsize=7.5, color=INK)
    labels = ["pass %s\nn=%d" % (g.split("_")[1], res[g]["n_pebble_passes"]) for g in groups[:-1]]
    labels.append("pooled\nn=%d" % res["pooled"]["n_pebble_passes"])
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_xlim(0.4, xs[-1] + 0.7)
    ax.set_ylabel("90% interval coverage (fraction)")
    ax.set_xlabel("pebble pass through the station")
    ax.grid(axis="x", visible=False)
    handles = [
        Line2D([], [], color=BLUE, marker="o", ls="", label="sequential update, refit (filled: in band)"),
        Line2D([], [], color=GREY, marker="s", mfc="white", ls="", label="independent per pass"),
        Line2D([], [], color=INK, lw=0.9, label="95% pebble bootstrap interval"),
    ]
    ax.legend(handles=handles, loc="lower left", ncol=1)
    ax.set_title("T3.1 multi-pass update: coverage per pass (R3.3 refit)")
    save(fig, "results_t3_1_coverage_per_pass.png",
         source_note("posterior/r3_3/completion_F6.json", "posterior/r3_3/results_R3_3.json",
                     extra="spectrum_model: %s" % f6["spectrum_model"]))


# ---------------------------------------------------------------------------------------------------------------
# T2.1 vs T2.2 vs R3.1 hybrid: NLL by detector sensitivity
# ---------------------------------------------------------------------------------------------------------------

def fig_t2_nll():
    t21 = load_json("results", "T2.1.json")
    t22 = load_json("results", "T2.2.json")
    r31 = load_json("posterior", "r3_1", "results_R3_1.json")
    sens = sorted(t21["per_sensitivity"], key=float)
    x = [float(s) for s in sens]
    series = [
        ("T2.1 MLP on peak features", [t21["per_sensitivity"][s]["nll"] for s in sens], BLUE, "o", "-"),
        ("T2.2 1D CNN on spectra (attempt %d)" % t22["attempt"], [t22["per_sensitivity"][s]["nll"] for s in sens],
         VERMILLION, "s", "--"),
        ("R3.1 hybrid CNN with T2.1 scalars", [r31["per_sensitivity"][s]["nll"] for s in sens], ORANGE, "^", "-."),
    ]
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    fig.subplots_adjust(left=0.11, right=0.98, top=0.9, bottom=0.17)
    for lab, y, c, m, ls in series:
        ax.plot(x, y, marker=m, color=c, ls=ls, label=lab, mfc="white" if m != "o" else c)
    ax.set_xlabel("detector sensitivity s (relative to nominal, dimensionless)")
    ax.set_ylabel("test NLL (nats per row, lower is better)")
    ax.set_xticks(x)
    ax.legend(loc="upper right")
    ax.set_title("Amortised posteriors: negative log-likelihood by sensitivity")
    save(fig, "results_t2_nll_by_sensitivity.png",
         source_note("results/T2.1.json", "results/T2.2.json", "posterior/r3_1/results_R3_1.json",
                     extra="spectrum_model: %s" % t21["spectrum_model"]))


# ---------------------------------------------------------------------------------------------------------------
# TH.3: coverage vs number of flipped stored bits
# ---------------------------------------------------------------------------------------------------------------

def fig_th3_bitflips():
    d = load_json("hardware", "th3", "results_TH_3.json")
    ks = d["ks"]
    med = [d["per_k"][str(k)]["median"] for k in ks]
    p05 = [d["per_k"][str(k)]["p05"] for k in ks]
    p95 = [d["per_k"][str(k)]["p95"] for k in ks]
    n_sets = d["sets_per_k"]
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    fig.subplots_adjust(left=0.11, right=0.98, top=0.9, bottom=0.17)
    ax.fill_between(ks, p05, p95, color=SKY, alpha=0.3, lw=0, label="5th to 95th percentile over %d fault sets" % n_sets)
    ax.plot(ks, med, "o-", color=BLUE, label="median over fault sets")
    ax.axhline(d["baseline_coverage90_no_fault"], color=INK, ls=":", lw=1, label="no faults")
    ax.axhline(d["threshold"], color=VERMILLION, ls="--", lw=1, label="threshold %.2f" % d["threshold"])
    ax.set_xscale("log", base=2)
    ax.set_xticks(ks)
    ax.set_xticklabels([str(k) for k in ks])
    ax.set_ylim(-0.02, 1.0)
    ax.set_xlabel("flipped stored bits k (of %d, count)" % d["total_stored_bits"])
    ax.set_ylabel("90% interval coverage (fraction)")
    ax.legend(loc="lower left")
    ax.set_title("TH.3 single-bit upsets in %s weights" % d["fixed_point_type"])
    save(fig, "results_th3_bitflips.png", source_note("hardware/th3/results_TH_3.json"))


# ---------------------------------------------------------------------------------------------------------------
# T6.1: CUSUM true-positive rate vs step size
# ---------------------------------------------------------------------------------------------------------------

def fig_t6_cusum():
    d = load_json("results", "T6.1.json")
    tpr_limit = d["design_params"]["tpr_limit"]
    cad_order = list(d["design_params"]["cadence_hours"].keys())
    cad_col = dict(zip(cad_order, [SKY, BLUE, VERMILLION]))
    thr = d["design_params"]["throughputs"]
    thr_ls = dict(zip(thr, ["-", "--"]))
    thr_m = dict(zip(thr, ["o", "s"]))
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    fig.subplots_adjust(left=0.11, right=0.7, top=0.9, bottom=0.17)
    for i, row in enumerate(d["table"]):
        offs = [100 * o["offset"] for o in row["offsets"]]
        tp = [o["tpr"] for o in row["offsets"]]
        lo = [o["tpr"] - o["tpr_ci"][0] for o in row["offsets"]]
        hi = [o["tpr_ci"][1] - o["tpr"] for o in row["offsets"]]
        dx = (0.12 if row["throughput"] == thr[-1] else -0.12)
        ax.errorbar([o + dx for o in offs], tp, yerr=[lo, hi], color=cad_col[row["cadence"]],
                    ls=thr_ls[row["throughput"]], marker=thr_m[row["throughput"]], mfc="white", capsize=2)
    ax.axhline(tpr_limit, color=INK, ls=":", lw=1)
    ax.text(ax.get_xlim()[0] + 0.1, tpr_limit, "required TPR %.2f" % tpr_limit, va="bottom", ha="left",
            fontsize=7.5, color=INK)
    offs = [100 * o["offset"] for o in d["table"][0]["offsets"]]
    ax.set_xticks(offs)
    ax.set_xticklabels(["%g" % o for o in offs])
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("detector sensitivity step (%)")
    ax.set_ylabel("true-positive rate within a day (fraction)")
    h1 = [Line2D([], [], color=cad_col[c], lw=1.6, label="check %s" % c) for c in cad_order]
    h2 = [Line2D([], [], color=MUTED, ls=thr_ls[t], marker=thr_m[t], mfc="white", label="%d pebbles/day" % t)
          for t in thr]
    leg = ax.legend(handles=h1, title="CUSUM cadence", loc="upper left", bbox_to_anchor=(1.02, 1.0),
                    title_fontsize=8)
    ax.add_artist(leg)
    ax.legend(handles=h2, title="throughput", loc="upper left", bbox_to_anchor=(1.02, 0.55), title_fontsize=8)
    ax.set_title("T6.1 CUSUM on Cs-137 per pass: detection vs step size")
    save(fig, "results_t6_cusum_tpr.png",
         source_note("results/T6.1.json", extra="error bars: %d%% CI; spectrum_model: %s"
                     % (round(100 * d["design_params"]["ci_level"]), d["spectrum_model"])))


# ---------------------------------------------------------------------------------------------------------------
# R3.2: simulated / published counts per line (Nabielek Table 1)
# ---------------------------------------------------------------------------------------------------------------

def fig_r3_2_ratios():
    with open(path("measurement", "r3_2", "table1_compare.csv"), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    band = load_json("measurement", "r3_2", "results_R3_2.json")["band"]
    rows = rows[::-1]
    names = [r["line"] for r in rows]
    after = [float(r["ratio_after"]) for r in rows]
    before = [float(r["ratio_before"]) for r in rows]
    inside = [r["in_band"] == "True" for r in rows]
    y = list(range(len(rows)))

    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    fig.subplots_adjust(left=0.25, right=0.97, top=0.89, bottom=0.2)
    ax.axvspan(band[0], band[1], color=BAND, alpha=0.7, lw=0, zorder=0)
    ax.axvline(1.0, color=INK, lw=0.8, zorder=1)
    for yi, a, ins in zip(y, after, inside):
        col = BLUE if ins else VERMILLION
        ax.plot([1.0, a], [yi, yi], color=col, lw=2.2, solid_capstyle="butt", zorder=2)
        ax.plot([a], [yi], marker="o" if ins else "D", color=col, ms=6, zorder=3)
        ax.text(a * 1.12, yi, "%.2f  %s" % (a, "in band" if ins else "outside band"), va="center", fontsize=7.5,
                color=INK)
    for yi, b, a in zip(y, before, after):
        if abs(b - a) > 1e-9:
            ax.plot([b], [yi], marker="o", mfc="white", ms=6, color=MUTED, zorder=3)
            ax.annotate("before fix F1: %.2f" % b, (b, yi), xytext=(0, 7), textcoords="offset points",
                        fontsize=7, color=MUTED, va="bottom", ha="center")
    ax.set_xscale("log")
    ax.set_xlim(0.5, max(after + before) * 4)
    ticks = [t for t in (0.5, 1, 2, 5, 10, 20, 50) if t <= max(after + before) * 4]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["%g" % t for t in ticks])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("simulated / published counts (ratio, log scale)")
    ax.text(band[1] * 1.03, len(rows) - 0.45, "band [%.1f, %.1f]" % tuple(band), fontsize=7.5, color=MUTED,
            va="center", ha="left")
    ax.set_ylim(-0.6, len(rows) - 0.2)
    ax.set_title("R3.2 reconciliation with Nabielek Table 1, per line")
    save(fig, "results_r3_2_line_ratios.png",
         source_note("measurement/r3_2/table1_compare.csv", "measurement/r3_2/results_R3_2.json"))


def main():
    os.makedirs(OUT, exist_ok=True)
    fig_task_status()
    fig_t3_1_coverage()
    fig_t2_nll()
    fig_th3_bitflips()
    fig_t6_cusum()
    fig_r3_2_ratios()


if __name__ == "__main__":
    main()
