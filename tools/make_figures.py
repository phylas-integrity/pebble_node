"""Regenerate the README and Sphinx figures in docs/_static/img/.

Run from the repository root:

    python tools/make_figures.py

Every plotted value, and every number that appears in a label, is read from a committed repository file (JSON,
CSV, NPZ, HDF5 or a Markdown table). No result is typed in this script. The only constants written here are
presentation choices (sizes, colours, how many lines to annotate, which example row to show and the rule that picks
it). The architecture diagram docs/_static/img/pipeline.svg is hand-written and is not produced here.

House style: one figure width (1600 px at 200 dpi), a sans-serif font, the Okabe-Ito colourblind-safe palette, a
left-aligned title and subtitle, a light grid, direct labels where they replace a legend, and a small source footer
naming the files each figure reads.

Outputs (docs/_static/img/)
    task_status.png                       CLOSEOUT_STATUS.md
    results_t3_1_coverage_per_pass.png    posterior/r3_3/completion_F6.json, posterior/r3_3/results_R3_3.json
    results_t2_nll_by_sensitivity.png     results/T2.1.json, results/T2.2.json, posterior/r3_1/results_R3_1.json
    results_th3_bitflips.png              hardware/th3/results_TH_3.json
    results_t6_cusum_tpr.png              results/T6.1.json
    results_r3_2_line_ratios.png          measurement/r3_2/table1_compare.csv, measurement/r3_2/results_R3_2.json
    fig_spectrum.png                      measurement/spectra_toy.h5, hardware_env/th1a/source_88p41_100h.json,
                                          measurement/peaks.py (LINES), results/T1.3.json
    fig_detector_response.png             measurement/response.npz, results/T1.2.json
    fig_posterior_example.png             posterior/t2_1_preds_v2/pred_s1.00.npz, results/T2.1.json
    fig_seismic.png                       seismic/td6/heldout_inputs.npz, seismic/td6/results_TD_6.json

Not produced: a CUSUM statistic trace through a drift step. The T6.1 and T6.2 results store only summary tables
(false-alarm and detection rates, delays); no per-stream statistic trace is committed, and this script does not
re-simulate one.
"""
import ast
import csv
import json
import os
import re
import textwrap
from statistics import NormalDist

import matplotlib

matplotlib.use("Agg")
import h5py  # noqa: E402
import matplotlib.font_manager as font_manager  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "_static", "img")

# ---------------------------------------------------------------------------------------------------------------
# House style
# ---------------------------------------------------------------------------------------------------------------

DPI = 200
FIG_W = 8.0  # inches; 8.0 x 200 dpi = 1600 px
MARGIN = 0.22  # inches, left and right page margin for title and footer

# Okabe-Ito colourblind-safe palette
BLUE, ORANGE, VERMILLION, GREEN = "#0072B2", "#E69F00", "#D55E00", "#009E73"
SKY, PURPLE, YELLOW, BLACK = "#56B4E9", "#CC79A7", "#F0E442", "#000000"
GREY = "#999999"
INK, MUTED, FAINT, BAND = "#1f2328", "#59636e", "#8c959f", "#e6e8eb"


def _pick_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in ("Inter", "Source Sans 3", "Source Sans Pro", "Helvetica Neue", "Arial", "Liberation Sans"):
        if name in have:
            return [name, "DejaVu Sans"]
    return ["DejaVu Sans"]


plt.rcParams.update({
    "font.family": _pick_font(),
    "font.size": 9,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 8,
    "axes.labelsize": 9,
    "axes.labelcolor": INK,
    "axes.edgecolor": "#6e7781",
    "axes.linewidth": 0.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#d0d7de",
    "grid.linewidth": 0.5,
    "grid.alpha": 0.7,
    "lines.linewidth": 1.4,
    "lines.markersize": 5,
    "legend.fontsize": 8,
    "legend.frameon": False,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "text.color": INK,
})

TITLE_PT, SUB_PT, FOOT_PT = 11.5, 8.5, 6.5


def path(*p):
    return os.path.join(ROOT, *p)


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def load_json(*p):
    with open(path(*p), encoding="utf-8") as f:
        return json.load(f)


def footer_lines(sources, note=None):
    s = "Source: " + ", ".join(sources)
    if note:
        s += ". " + note
    return textwrap.wrap(s, width=180)


def house_figure(height, title, subtitle=None, sources=(), note=None, layout=True):
    """A figure FIG_W wide with a left-aligned title and subtitle on top and a wrapped source footer below.

    With layout=True the axes area is managed by constrained layout inside the space left between header and footer.
    Returns (fig, (bottom, top)) with the free band in figure fractions.
    """
    fig = plt.figure(figsize=(FIG_W, height), dpi=DPI, layout="constrained" if layout else None)
    head = 0.16 + 0.24 + (0.22 if subtitle else 0.0)
    foot_txt = footer_lines(sources, note) if sources else []
    foot = 0.10 + 0.13 * len(foot_txt) + (0.06 if foot_txt else 0.0)
    x0 = MARGIN / FIG_W
    fig.text(x0, 1 - 0.16 / height, title, ha="left", va="top", fontsize=TITLE_PT, fontweight="bold", color=INK)
    if subtitle:
        fig.text(x0, 1 - 0.43 / height, subtitle, ha="left", va="top", fontsize=SUB_PT, color=MUTED)
    for i, line in enumerate(reversed(foot_txt)):
        fig.text(x0, (0.10 + 0.13 * i) / height, line, ha="left", va="bottom", fontsize=FOOT_PT, color=FAINT)
    bottom, top = foot / height, 1 - head / height
    if layout:
        fig.get_layout_engine().set(rect=(x0 * 0.6, bottom, 1 - 1.2 * x0 * 0.6, top - bottom),
                                    w_pad=0.06, h_pad=0.06, wspace=0.06, hspace=0.08)
    return fig, (bottom, top)


def save(fig, name):
    out = os.path.join(OUT, name)
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    print("wrote", rel(out))


def spread(values, min_gap, lo=-np.inf, hi=np.inf):
    """Shift sorted label positions apart so neighbours are at least min_gap apart; keeps input order."""
    v = np.asarray(values, dtype=float)
    order = np.argsort(v)
    s = v[order].copy()
    for _ in range(200):
        moved = False
        for i in range(1, len(s)):
            d = s[i] - s[i - 1]
            if d < min_gap:
                push = (min_gap - d) / 2
                s[i - 1] -= push
                s[i] += push
                moved = True
        s = np.clip(s, lo, hi)
        if not moved:
            break
    out = np.empty_like(s)
    out[order] = s
    return out


def direct_labels(ax, items, x_text, min_gap_pt=10, fontsize=8):
    """items: list of (y_data, text, colour). Writes labels at x_text (data) with y spread in display space."""
    ax.figure.canvas.draw()
    to_px = ax.transData.transform
    from_px = ax.transData.inverted().transform
    ys_px = np.array([to_px((x_text, y))[1] for y, _, _ in items])
    gap = min_gap_pt * ax.figure.dpi / 72.0
    y0, y1 = ax.bbox.y0, ax.bbox.y1
    ys_new = spread(ys_px, gap, y0 + gap / 2, y1 - gap / 2)
    for (y, text, col), yp in zip(items, ys_new):
        yd = from_px((0, yp))[1]
        ax.annotate(text, xy=(x_text, yd), xytext=(4, 0), textcoords="offset points", ha="left", va="center",
                    fontsize=fontsize, color=col, annotation_clip=False)


def yerr(value, ci):
    return [[value - ci[0]], [ci[1] - value]]


def nuclide(label):
    """'Cs134' -> 'Cs-134', 'Nb95m' -> 'Nb-95m'; Ba-137m is shown as its parent Cs-137."""
    if label == "Ba137m":
        return "Cs-137"
    m = re.match(r"([A-Z][a-z]?)(\d+)(m?\d*)$", label)
    return "%s-%s%s" % m.groups() if m else label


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
    notes = [r for r in rows if r["note"] and r["outcome"] in ("caveat", "failed")]

    ncol = max(len(m) for _, m in grouped)
    nrow = len(grouped)
    label_w, gap = 1.55, 0.07
    tile_w = (FIG_W - 2 * MARGIN - label_w) / ncol - gap
    tile_h, row_gap = 0.46, 0.08
    legend_rows = 2
    legend_h = 0.22 * legend_rows + 0.12
    notes_h = 0.28 + 0.17 * len(notes)
    head, foot = 0.62, 0.32
    height = head + legend_h + nrow * (tile_h + row_gap) + notes_h + foot
    n_tasks = len(rows)
    fig, _ = house_figure(height, "Task outcomes at close-out",
                          "%d tasks, one tile each, grouped by pipeline stage; review tasks R3.x sit with the task "
                          "they review" % n_tasks,
                          sources=["CLOSEOUT_STATUS.md (status column)"], layout=False)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, FIG_W)
    ax.set_ylim(height, 0)
    ax.axis("off")

    # legend with counts, 3 per row
    per_row = int(np.ceil(len(OUTCOMES) / legend_rows))
    col_w = (FIG_W - 2 * MARGIN) / per_row
    for i, (k, (lab, icon, col)) in enumerate(OUTCOMES.items()):
        n = sum(1 for r in rows if r["outcome"] == k)
        x = MARGIN + (i % per_row) * col_w
        y = head + 0.06 + (i // per_row) * 0.22
        ax.add_patch(FancyBboxPatch((x, y), 0.17, 0.17, boxstyle="round,pad=0,rounding_size=0.03", fc=col, ec="none"))
        ax.text(x + 0.085, y + 0.085, icon, ha="center", va="center", fontsize=7.5,
                color=INK if k == "open" else "white", fontweight="bold")
        ax.text(x + 0.25, y + 0.085, "%s  %d" % (lab, n), ha="left", va="center", fontsize=8, color=INK)

    y = head + legend_h
    for name, members in grouped:
        ax.text(MARGIN, y + tile_h / 2, "\n".join(textwrap.wrap(name, 18)), ha="left", va="center", fontsize=7.8,
                color=INK, fontweight="bold", linespacing=1.15)
        for j, r in enumerate(members):
            lab, icon, col = OUTCOMES[r["outcome"]]
            x0 = MARGIN + label_w + j * (tile_w + gap)
            ax.add_patch(FancyBboxPatch((x0, y), tile_w, tile_h, boxstyle="round,pad=0,rounding_size=0.05",
                                        fc="white", ec=col, lw=1.1))
            ax.add_patch(FancyBboxPatch((x0, y), 0.15, tile_h, boxstyle="round,pad=0,rounding_size=0.05",
                                        fc=col, ec="none"))
            ax.text(x0 + 0.075, y + tile_h / 2, icon, ha="center", va="center", fontsize=7,
                    color=INK if r["outcome"] == "open" else "white", fontweight="bold")
            ax.text(x0 + 0.21, y + 0.16, r["task"], ha="left", va="center", fontsize=7.8, color=INK,
                    fontweight="bold")
            short = {"caveat": "caveat", "done": "done", "not started": "not started"}.get(r["outcome"], lab)
            ax.text(x0 + 0.21, y + 0.33, short, ha="left", va="center", fontsize=6.3, color=MUTED)
        y += tile_h + row_gap

    y += 0.12
    ax.text(MARGIN, y, "Caveats and failure reasons", ha="left", va="center", fontsize=8, color=INK,
            fontweight="bold")
    for r in notes:
        y += 0.17
        icon, col = OUTCOMES[r["outcome"]][1], OUTCOMES[r["outcome"]][2]
        ax.text(MARGIN + 0.05, y, icon, ha="center", va="center", fontsize=7.5, color=col, fontweight="bold")
        ax.text(MARGIN + 0.16, y, "%s: %s" % (r["task"], r["note"]), ha="left", va="center", fontsize=7.3,
                color=MUTED)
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
    outside = [g for g in groups[:-1] if not lo <= res[g]["coverage_refit_bootstrap"][0] <= hi]

    fig, _ = house_figure(4.6, "T3.1 multi-pass update: coverage per pass after the R3.3 refit",
                          "90%% interval coverage per pebble pass; %s outside the acceptance band, so T3.1 fails"
                          % (", ".join("pass " + g.split("_")[1] for g in outside) if outside else "no pass"),
                          sources=["posterior/r3_3/completion_F6.json", "posterior/r3_3/results_R3_3.json"],
                          note="Error bars: 95%% pebble bootstrap. spectrum_model: %s" % f6["spectrum_model"])
    ax = fig.add_subplot()
    ax.axhspan(lo, hi, color=BAND, lw=0, zorder=0)
    ax.text((xs[-2] + xs[-1]) / 2, lo + 0.002, "acceptance band\n[%.2f, %.2f]" % (lo, hi), ha="center",
            va="bottom", fontsize=7.5, color=MUTED, linespacing=1.2)
    for g, x in zip(groups, xs):
        v_ind, ci_ind = res[g]["coverage_indep_bootstrap"]
        v_seq, ci_seq = res[g]["coverage_refit_bootstrap"]
        ax.errorbar(x - 0.14, v_ind, yerr=yerr(v_ind, ci_ind), fmt="s", color=GREY, mfc="white", ms=4.5,
                    capsize=0, lw=1.0, mew=1.0)
        inside = lo <= v_seq <= hi
        ax.errorbar(x + 0.14, v_seq, yerr=yerr(v_seq, ci_seq), fmt="o", color=BLUE,
                    mfc=BLUE if inside else "white", mew=1.4, capsize=0, lw=1.4, ms=5.5)
        if not inside:
            ax.annotate("%.4f, outside band" % v_seq, (x + 0.14, v_seq), xytext=(8, 0), textcoords="offset points",
                        ha="left", va="center", fontsize=7.5, color=VERMILLION, fontweight="bold")
    labels = ["pass %s\nn = %d" % (g.split("_")[1], res[g]["n_pebble_passes"]) for g in groups[:-1]]
    labels.append("pooled\nn = %d" % res["pooled"]["n_pebble_passes"])
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, color=INK)
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(0.4, xs[-1] + 0.8)
    ax.set_ylabel("90% interval coverage (fraction)")
    ax.grid(axis="x", visible=False)
    handles = [
        Line2D([], [], color=BLUE, marker="o", ls="-", lw=1.4, label="sequential update, refit (open: outside band)"),
        Line2D([], [], color=GREY, marker="s", mfc="white", ls="-", lw=1.0, label="independent per pass"),
    ]
    ax.legend(handles=handles, loc="lower left", ncol=2, handlelength=1.6, columnspacing=1.5)
    save(fig, "results_t3_1_coverage_per_pass.png")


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
        ("T2.2 1D CNN on spectra\n(attempt %s)" % t22["attempt"], [t22["per_sensitivity"][s]["nll"] for s in sens],
         VERMILLION, "s", "--"),
        ("R3.1 hybrid CNN\nwith T2.1 scalars", [r31["per_sensitivity"][s]["nll"] for s in sens], ORANGE, "^", "-."),
    ]
    base = series[0][1]
    never_better = all(all(v > b for v, b in zip(y, base)) for _, y, _, _, _ in series[1:])
    fig, _ = house_figure(4.4, "Amortised posteriors: test negative log-likelihood by detector sensitivity",
                          "Lower is better. " + ("Neither spectral CNN beats the T2.1 MLP at any sensitivity"
                                                 if never_better else "Spectral CNNs against the T2.1 MLP"),
                          sources=["results/T2.1.json", "results/T2.2.json", "posterior/r3_1/results_R3_1.json"],
                          note="spectrum_model: %s" % t21["spectrum_model"])
    ax = fig.add_subplot()
    for lab, y, c, m, ls in series:
        ax.plot(x, y, marker=m, color=c, ls=ls, mfc="white" if m != "o" else c, mew=1.3, ms=5.5)
    ax.set_xlabel("detector sensitivity s (relative to nominal)")
    ax.set_ylabel("test NLL (nats per row)")
    ax.set_xticks(x)
    ax.set_xticklabels(sens)
    ax.set_xlim(x[0] - 0.04, x[-1] + 0.2)
    ax.grid(axis="x", visible=False)
    direct_labels(ax, [(y[-1], lab, c) for lab, y, c, _, _ in series], x[-1] + 0.01, min_gap_pt=22, fontsize=7.8)
    save(fig, "results_t2_nll_by_sensitivity.png")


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
    thr = d["threshold"]
    first_below = next((k for k, m in zip(ks, med) if m < thr), None)
    fig, _ = house_figure(4.4, "TH.3 stored-bit faults in the fixed-point MLP",
                          "%s weights, %d stored bits; median coverage falls below %.2f at k = %s flipped bits"
                          % (d["fixed_point_type"], d["total_stored_bits"], thr, first_below),
                          sources=["hardware/th3/results_TH_3.json"])
    ax = fig.add_subplot()
    ax.fill_between(ks, p05, p95, color=SKY, alpha=0.28, lw=0)
    ax.plot(ks, med, "o-", color=BLUE, ms=5)
    ax.axhline(d["baseline_coverage90_no_fault"], color=INK, ls=":", lw=1)
    ax.axhline(thr, color=VERMILLION, ls="--", lw=1.1)
    ax.set_xscale("log", base=2)
    ax.set_xticks(ks)
    ax.set_xticklabels([str(k) for k in ks])
    ax.xaxis.set_minor_locator(mticker.NullLocator())
    ax.set_ylim(-0.02, 1.0)
    ax.set_xlim(ks[0] / 1.25, ks[-1] * 2.6)
    ax.set_xlabel("flipped stored bits k (log scale)")
    ax.set_ylabel("90% interval coverage (fraction)")
    xr = ks[-1] * 1.12
    ax.text(xr, d["baseline_coverage90_no_fault"] + 0.012, "no faults %.3f" % d["baseline_coverage90_no_fault"],
            fontsize=7.5, color=INK, va="bottom", ha="left")
    ax.text(xr, thr - 0.012, "threshold %.2f" % thr, fontsize=7.5, color=VERMILLION, va="top", ha="left")
    ax.text(xr, med[-1], "median over\n%d fault sets" % n_sets, fontsize=7.5, color=BLUE, va="center", ha="left")
    ax.text(xr, (p95[-1] + med[-1]) / 2 + 0.08, "5th to 95th\npercentile", fontsize=7.5, color="#2b7bb9",
            va="center", ha="left")
    save(fig, "results_th3_bitflips.png")


# ---------------------------------------------------------------------------------------------------------------
# T6.1: CUSUM true-positive rate vs step size
# ---------------------------------------------------------------------------------------------------------------

def fig_t6_cusum():
    d = load_json("results", "T6.1.json")
    dp = d["design_params"]
    tpr_limit = dp["tpr_limit"]
    cad_order = list(dp["cadence_hours"].keys())
    cad_col = dict(zip(cad_order, [SKY, BLUE, VERMILLION]))
    thr = dp["throughputs"]
    thr_ls = dict(zip(thr, ["-", "--"]))
    thr_m = dict(zip(thr, ["o", "s"]))
    fig, _ = house_figure(4.6, "T6.1 CUSUM drift monitoring: detection rate against step size",
                          "CUSUM on sensitivity-corrected Cs-137 per pass. Required TPR %.2f; "
                          "verdict: %s" % (tpr_limit, "achievable" if d["acceptance"]["achievable"]
                                           else "not achievable"),
                          sources=["results/T6.1.json"],
                          note="Error bars: %d%% CI. spectrum_model: %s"
                          % (round(100 * dp["ci_level"]), d["spectrum_model"]))
    ax = fig.add_subplot()
    labels = []
    for row in d["table"]:
        offs = [100 * o["offset"] for o in row["offsets"]]
        tp = [o["tpr"] for o in row["offsets"]]
        lo = [o["tpr"] - o["tpr_ci"][0] for o in row["offsets"]]
        hi = [o["tpr_ci"][1] - o["tpr"] for o in row["offsets"]]
        col = cad_col[row["cadence"]]
        ax.errorbar(offs, tp, yerr=[lo, hi], color=col, ls=thr_ls[row["throughput"]],
                    marker=thr_m[row["throughput"]], mfc="white", mew=1.2, capsize=0, ms=4.8)
        labels.append((tp[-1], "check %s, %d/day" % (row["cadence"], row["throughput"]), col))
    offs = [100 * o["offset"] for o in d["table"][0]["offsets"]]
    ax.axhline(tpr_limit, color=INK, ls=":", lw=1)
    ax.text(offs[0] - 0.3, tpr_limit + 0.012, "required TPR %.2f" % tpr_limit, va="bottom", ha="left", fontsize=7.5,
            color=INK)
    ax.set_xticks(offs)
    ax.set_xticklabels(["%g" % o for o in offs])
    ax.set_xlim(offs[0] - 0.4, offs[-1] + 3.4)
    ax.set_ylim(0, 1.04)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("detector sensitivity step (%)")
    ax.set_ylabel("true-positive rate within a day")
    direct_labels(ax, labels, offs[-1] + 0.15, min_gap_pt=10, fontsize=7.5)
    h = [Line2D([], [], color=MUTED, ls=thr_ls[t], marker=thr_m[t], mfc="white", label="%d pebbles/day" % t)
         for t in thr]
    ax.legend(handles=h, loc="upper left", bbox_to_anchor=(0.0, 0.93), title="line style: throughput",
              title_fontsize=7.5, alignment="left")
    save(fig, "results_t6_cusum_tpr.png")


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
    worst = max(after)

    fig, _ = house_figure(4.0, "R3.2 reconciliation with Nabielek Table 1",
                          "Simulated over published counts per line; %d of %d lines outside the band, worst %.2f"
                          % (sum(not i for i in inside), len(rows), worst),
                          sources=["measurement/r3_2/table1_compare.csv", "measurement/r3_2/results_R3_2.json"])
    ax = fig.add_subplot()
    ax.axvspan(band[0], band[1], color=BAND, lw=0, zorder=0)
    ax.axvline(1.0, color=INK, lw=0.8, zorder=1)
    for yi, a, ins in zip(y, after, inside):
        col = BLUE if ins else VERMILLION
        ax.plot([1.0, a], [yi, yi], color=col, lw=2.4, solid_capstyle="butt", zorder=2)
        ax.plot([a], [yi], marker="o", color=col, ms=6.5, zorder=3)
        ax.text(a * 1.13, yi, "%.2f" % a, va="center", fontsize=8, color=col, fontweight="bold")
    for yi, b, a in zip(y, before, after):
        if abs(b - a) > 1e-9:
            ax.plot([b], [yi], marker="o", mfc="white", ms=6, color=MUTED, zorder=3)
            ax.annotate("before fix F1: %.2f" % b, (b, yi), xytext=(0, 7), textcoords="offset points",
                        fontsize=7, color=MUTED, va="bottom", ha="center")
    ax.set_xscale("log")
    ax.set_xlim(0.5, max(after + before) * 3)
    ticks = [t for t in (0.5, 1, 2, 5, 10, 20, 50) if t <= max(after + before) * 3]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["%g" % t for t in ticks])
    ax.xaxis.set_minor_formatter(mticker.NullFormatter())
    ax.set_yticks(y)
    ax.set_yticklabels(names, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("simulated / published counts (log scale)")
    ax.text(band[1] * 1.04, len(rows) - 0.3, "acceptance band [%.1f, %.1f]" % tuple(band), fontsize=7.5,
            color=MUTED, va="center", ha="left")
    ax.set_ylim(-0.6, len(rows) + 0.15)
    ax.legend(handles=[Line2D([], [], color=BLUE, marker="o", lw=2.4, label="in band"),
                       Line2D([], [], color=VERMILLION, marker="o", lw=2.4, label="outside band")],
              loc="lower right", ncol=2)
    save(fig, "results_r3_2_line_ratios.png")


# ---------------------------------------------------------------------------------------------------------------
# New: simulated gamma spectrum, NaI vs HPGe, with fission-product lines annotated
# ---------------------------------------------------------------------------------------------------------------

def _peaks_lines():
    """LINES dict from measurement/peaks.py, read with ast so the module is not imported."""
    with open(path("measurement", "peaks.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "LINES" for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError("LINES not found in measurement/peaks.py")


def _line_table():
    """(E_keV, photons_per_s, nuclide label) for every line of the T1.3 line table evaluated in the TH.1a source."""
    s = load_json("hardware_env", "th1a", "source_88p41_100h.json")
    labels = []
    for k, v in s["by_label"].items():
        labels += [k] * v["n_lines"]
    E, P = np.asarray(s["E_keV"]), np.asarray(s["photons_per_s"])
    assert len(labels) == len(E) == s["n_lines"], "line table and by_label counts disagree"
    return E, P, labels, s


def _annotate_lines(ax, lines, colours, xlim, min_gap_pt, fontsize=7.2):
    """Rotated labels along the top of ax, spread horizontally, with leader lines down to the true energy."""
    ax.figure.canvas.draw()
    tr, inv = ax.transData, ax.transData.inverted()
    xs_px = np.array([tr.transform((e, 1))[0] for e, _ in lines])
    gap = min_gap_pt * ax.figure.dpi / 72.0
    x_lo, x_hi = tr.transform((xlim[0], 1))[0], tr.transform((xlim[1], 1))[0]
    xs_new = spread(xs_px, gap, x_lo + gap, x_hi - gap)
    xax = ax.get_xaxis_transform()  # x in data, y in axes fraction
    for (e, text), xp in zip(lines, xs_new):
        xd = inv.transform((xp, 0))[0]
        col = colours.get(text, MUTED)
        ax.plot([e, e], [0, 0.70], transform=xax, color=col, lw=0.6, ls=(0, (1, 2)), zorder=1)
        ax.plot([e, xd], [0.70, 0.75], transform=xax, color=col, lw=0.6, zorder=1)
        ax.text(xd, 0.765, text, transform=xax, rotation=90, ha="center", va="bottom", fontsize=fontsize,
                color=col, fontweight="bold" if col != MUTED else "normal")


def fig_spectrum():
    t13 = load_json("results", "T1.3.json")
    ref_b, ref_c = t13["setup_paper"]["burnup_gwd"], t13["setup_paper"]["cooling_h"]
    with h5py.File(path("measurement", "spectra_toy.h5"), "r") as f:
        b, c = f["burnup_true"][:], f["cooling_h"][:]
        # example row: closest to the Nabielek reference setup of T1.3 (burnup and cooling, relative distance)
        i = int(np.argmin((b / ref_b - 1) ** 2 + (c / ref_c - 1) ** 2))
        spec = {"nai": f["counts_nai"][i].astype(float), "hpge": f["counts_hpge"][i].astype(float)}
        count_s, emax_txt = float(f["count_s"][i]), f.attrs["bins"]
        sens = float(f["sensitivity_true"][i])
    emax = float(re.search(r"0-(\d+) keV", emax_txt).group(1))
    edges = {k: np.linspace(0, emax, len(v) + 1) for k, v in spec.items()}
    per_kev = {k: v / (emax / len(v)) for k, v in spec.items()}
    binw = {k: emax / len(v) for k, v in spec.items()}

    key = _peaks_lines()  # the lines the peak estimator uses
    E, P, labs, src = _line_table()
    key_names = {}
    for name, e in key.items():
        j = int(np.argmin(abs(E - e)))
        key_names[name] = (float(E[j]), "%s %.0f keV" % (nuclide(labs[j]), E[j]))

    def strongest(lo, hi, n, min_sep):
        chosen = [v[0] for v in key_names.values()]
        out = []
        for j in np.argsort(-P):
            if lo <= E[j] <= hi and all(abs(E[j] - e) >= min_sep for e in chosen):
                chosen.append(E[j])
                out.append((float(E[j]), "%s %.0f" % (nuclide(labs[j]), E[j])))
            if len(out) == n:
                break
        return out

    key_lab = [(e, t.replace(" keV", "")) for e, t in key_names.values()]
    colours = {t: VERMILLION for _, t in key_lab}

    fig, _ = house_figure(6.6, "Simulated gamma spectrum of one pebble: NaI(Tl) and HPGe",
                          "Toy-set row %d: burnup %.1f GWd/tHM, %.0f h cooling, %.0f s count, sensitivity %.3f. "
                          "Same pebble seen by both detectors" % (i, b[i], c[i], count_s, sens),
                          sources=["measurement/spectra_toy.h5", "hardware_env/th1a/source_88p41_100h.json "
                                   "(line energies and ranking)", "measurement/peaks.py (LINES)",
                                   "results/T1.3.json"],
                          note="Lines in red are the ones the peak estimator uses; grey lines are the strongest "
                               "emitters in the T1.3 line table (%.2f GWd/tHM, %.0f h source). Absolute count scale "
                               "unreconciled with Nabielek Table 1 (R3.2); spectrum_model: %s"
                               % (src["burnup_GWd_tHM"], src["cooling_h"], t13["spectrum_model"]))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.15, 1])
    ax1, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    style = {"nai": (BLUE, "NaI(Tl), %.1f keV bins" % binw["nai"]),
             "hpge": (VERMILLION, "HPGe, %.2f keV bins" % binw["hpge"])}
    for ax, (lo, hi) in ((ax1, (50, emax)), (ax2, (585, 815))):
        for det in ("nai", "hpge"):
            col, lab = style[det]
            v = np.where(per_kev[det] > 0, per_kev[det], np.nan)
            ax.stairs(v, edges[det], color=col if det == "nai" else BLACK, lw=0.9 if det == "hpge" else 1.3,
                      alpha=1.0 if det == "nai" else 0.75, label=lab)
        ax.set_yscale("log")
        ax.set_xlim(lo, hi)
        ax.set_ylabel("counts per keV")
        ax.grid(axis="x", visible=False)
    ax2.set_xlabel("deposited energy (keV)")
    for ax in (ax1, ax2):
        ymax = np.nanmax(per_kev["hpge"]) * 400
        ax.set_ylim(np.nanmin(np.where(per_kev["nai"] > 0, per_kev["nai"], np.nan)) * 0.5, ymax)

    full = key_lab + strongest(300, emax, 6, 25)
    _annotate_lines(ax1, full, colours, ax1.get_xlim(), min_gap_pt=9.5)
    zoom = key_lab + strongest(ax2.get_xlim()[0] + 5, ax2.get_xlim()[1] - 5, 6, 3)
    _annotate_lines(ax2, zoom, colours, ax2.get_xlim(), min_gap_pt=9.5)
    ax1.set_title("Full range", fontsize=8.5, color=MUTED, fontweight="normal")
    ax2.set_title("Zoom on the caesium region: HPGe separates lines that merge in NaI", fontsize=8.5, color=MUTED,
                  fontweight="normal")
    ax1.legend(handles=[Line2D([], [], color=BLUE, lw=1.6, label=style["nai"][1]),
                        Line2D([], [], color=BLACK, alpha=0.75, lw=1.2, label=style["hpge"][1])],
               loc="lower left", ncol=2)
    save(fig, "fig_spectrum.png")


# ---------------------------------------------------------------------------------------------------------------
# New: detector response (efficiency, resolution, 662 keV line response)
# ---------------------------------------------------------------------------------------------------------------

def fig_detector_response():
    r = np.load(path("measurement", "response.npz"))
    t12 = load_json("results", "T1.2.json")
    e662 = t12["report_constants"]["cs137_keV"]
    dets = [("nai", "NaI(Tl)", BLUE), ("hpge", "HPGe", VERMILLION)]

    fig, _ = house_figure(6.4, "Detector response model: NaI(Tl) and HPGe",
                          "Intrinsic efficiency and resolution versus energy, and the modelled response to the "
                          "Cs-137 %.1f keV line" % e662,
                          sources=["measurement/response.npz", "results/T1.2.json"],
                          note="Efficiencies are per photon entering the crystal face on axis. Response rows are on "
                               "the common %d-bin, %.2f keV grid" % (len(r["nai_E_centres"]),
                                                                    t12["report_constants"]["bin_width_keV"]))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1])
    ax1, ax2, ax3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])

    # (a) efficiency
    for det, name, col in dets:
        E = r[det + "_E_centres"]
        m = r[det + "_eff_total"] > 0
        ax1.plot(E[m], r[det + "_eff_total"][m], color=col, lw=1.5)
        ax1.plot(E[m], r[det + "_eff_peak"][m], color=col, lw=1.5, ls="--")
    ax1.set_xlim(0, E.max() * 1.0)
    ax1.set_ylim(0, 1.05)
    ax1.set_xlabel("gamma energy (keV)")
    ax1.set_ylabel("intrinsic efficiency")
    ax1.set_title("(a) Total (solid) and full-energy peak (dashed)", fontsize=8.5)
    for det, name, col in dets:
        E, et = r[det + "_E_centres"], r[det + "_eff_total"]
        j = int(np.argmin(abs(E - 1500)))
        ax1.annotate(name, (E[j], et[j]), xytext=(0, 5 if det == "hpge" else -11), textcoords="offset points",
                     ha="center", fontsize=7.8, color=col, fontweight="bold")

    # (b) resolution
    for det, name, col in dets:
        E = r[det + "_E_centres"]
        m = E >= 50
        ax2.plot(E[m], r[det + "_fwhm"][m], color=col, lw=1.5)
        tgt = t12[det]["target_662_keV"]
        ax2.plot([e662], [tgt], marker="s", mfc="white", mec=INK, ms=5.5, mew=1.0, zorder=4)
        ax2.annotate("%s: model %.2f, cited %.2f keV" % (name, t12[det]["fwhm_662_keV"], tgt), (e662, tgt),
                     xytext=(12, -14 if det == "nai" else -12), textcoords="offset points", fontsize=7.2, color=col)
    ax2.set_yscale("log")
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: "%g" % v))
    ax2.set_xlim(0, E.max())
    ax2.set_ylim(bottom=1.0)
    ax2.set_xlabel("gamma energy (keV)")
    ax2.set_ylabel("FWHM (keV, log scale)")
    ax2.set_title("(b) Energy resolution; squares: cited targets at 662 keV", fontsize=8.5)

    # (c) 662 keV line response row
    for det, name, col in dets:
        E, K = r[det + "_E_centres"], r[det + "_K"]
        j = int(np.argmin(abs(E - e662)))
        w = np.diff(r[det + "_E_edges"])
        row = K[j] / w
        ax3.stairs(np.where(row > 0, row, np.nan), r[det + "_E_edges"], color=col, lw=1.4, baseline=None,
                   label="%s (line bin centre %.1f keV)" % (name, E[j]))
    ax3.set_yscale("log")
    ax3.set_xlim(0, 900)
    ax3.set_ylim(1e-5, 1)
    ax3.set_xlabel("deposited energy (keV)")
    ax3.set_ylabel("counts per keV per photon")
    ax3.set_title("(c) Response to a single %.1f keV line" % e662, fontsize=8.5)
    ax3.legend(loc="upper left")
    save(fig, "fig_detector_response.png")


# ---------------------------------------------------------------------------------------------------------------
# New: example amortised posterior for one pebble vs the true burnup
# ---------------------------------------------------------------------------------------------------------------

def fig_posterior_example():
    t21 = load_json("results", "T2.1.json")
    s_nom = "1.00"
    pf = os.path.join(t21["preds_dir"], "pred_s%s.npz" % s_nom)
    p = np.load(path(pf))
    mu, sd, y, q = p["mu"], p["sd"], p["y"], float(p["conformal_q"])
    lo, hi = mu - q * sd, mu + q * sd
    z90 = NormalDist().inv_cdf(0.95)
    cov = float(np.mean((y >= lo) & (y <= hi)))
    stored = t21["per_sensitivity"][s_nom]["coverage_conformal"]
    if abs(cov - stored) > 1e-9:
        print("warning: recomputed conformal coverage %.6f differs from results/T2.1.json %.6f" % (cov, stored))
    # example row: test row whose true burnup is closest to the median true burnup of the test set
    i = int(np.argmin(abs(y - np.median(y))))

    fig, _ = house_figure(4.5, "Amortised posterior for one pebble (T2.1 MLP)",
                          "One forward pass gives a Gaussian posterior over burnup; 90%% interval = mean \u00b1 q sd, "
                          "conformal q = %.3f (Gaussian %.3f)" % (q, z90),
                          sources=[pf.replace(os.sep, "/"), "results/T2.1.json"],
                          note="Example row: the test row whose true burnup is closest to the test-set median. "
                               "Nominal detector sensitivity s = %s. spectrum_model: %s" % (s_nom,
                                                                                           t21["spectrum_model"]))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1])
    ax1, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    xg = np.linspace(mu[i] - 5 * sd[i], mu[i] + 5 * sd[i], 600)
    pdf = np.exp(-0.5 * ((xg - mu[i]) / sd[i]) ** 2) / (sd[i] * np.sqrt(2 * np.pi))
    ax1.plot(xg, pdf, color=BLUE, lw=1.8)
    m = (xg >= lo[i]) & (xg <= hi[i])
    ax1.fill_between(xg[m], 0, pdf[m], color=SKY, alpha=0.35, lw=0)
    ax1.axvline(y[i], color=VERMILLION, lw=1.6)
    top = pdf.max()
    ax1.set_ylim(0, top * 1.32)
    ax1.annotate("true burnup\n%.2f" % y[i], (y[i], top * 1.26), xytext=(5 if y[i] >= mu[i] else -5, 0),
                 textcoords="offset points", color=VERMILLION, fontsize=7.8, ha="left" if y[i] >= mu[i] else "right",
                 va="top", fontweight="bold")
    ax1.annotate("", xy=(lo[i], top * 0.08), xytext=(hi[i], top * 0.08),
                 arrowprops=dict(arrowstyle="<->", color=BLUE, lw=0.9, shrinkA=0, shrinkB=0))
    ax1.text(mu[i], top * 0.11, "conformal 90%%\n[%.1f, %.1f]" % (lo[i], hi[i]), ha="center", va="bottom",
             fontsize=7.5, color=BLUE)
    ax1.text(0.03, 0.96, "posterior\nmean %.2f\nsd %.2f" % (mu[i], sd[i]), ha="left", va="top",
             fontsize=7.8, color=BLUE, transform=ax1.transAxes)
    ax1.annotate("Gaussian 90%%\n\u00b1%.3f sd" % z90, (mu[i] + z90 * sd[i], top * 0.62), xytext=(4, 0),
                 textcoords="offset points", ha="left", va="center", fontsize=7, color=MUTED)
    ax1.axvline(mu[i] - z90 * sd[i], color=MUTED, lw=0.7, ls=":", ymax=0.5)
    ax1.axvline(mu[i] + z90 * sd[i], color=MUTED, lw=0.7, ls=":", ymax=0.5)
    ax1.set_xlim(xg[0], xg[-1])
    ax1.set_xlabel("burnup (GWd/tHM)")
    ax1.set_ylabel("posterior density (per GWd/tHM)")
    ax1.set_title("(a) Test row %d" % i, fontsize=8.5)

    inside = (y >= lo) & (y <= hi)
    ax2.scatter(y[inside], mu[inside], s=3, color=GREY, alpha=0.45, lw=0, rasterized=True)
    ax2.scatter(y[~inside], mu[~inside], s=4, color=ORANGE, alpha=0.8, lw=0, rasterized=True)
    lim = [0, max(y.max(), mu.max()) * 1.03]
    ax2.plot(lim, lim, color=INK, lw=0.8, ls="--")
    ax2.errorbar([y[i]], [mu[i]], yerr=[[mu[i] - lo[i]], [hi[i] - mu[i]]], fmt="o", color=BLUE, ms=6,
                 mfc=BLUE, mec="white", mew=0.8, lw=1.6, capsize=0, zorder=5)
    ax2.set_xlim(lim)
    ax2.set_ylim(lim)
    ax2.set_aspect("equal", adjustable="box")
    ax2.set_xlabel("true burnup (GWd/tHM)")
    ax2.set_ylabel("posterior mean (GWd/tHM)")
    ax2.set_title("(b) All %d test rows" % len(y), fontsize=8.5)
    ax2.text(0.04, 0.96, "inside interval: %d\noutside: %d\ncoverage %.3f" % (inside.sum(), (~inside).sum(), cov),
             transform=ax2.transAxes, ha="left", va="top", fontsize=7.5, color=INK)
    ax2.legend(handles=[Line2D([], [], marker="o", ls="", color=GREY, ms=3.5, label="inside 90% interval"),
                        Line2D([], [], marker="o", ls="", color=ORANGE, ms=3.5, label="outside"),
                        Line2D([], [], marker="o", ls="-", color=BLUE, ms=5, label="row in (a)")],
               loc="lower right", fontsize=7, handletextpad=0.3)
    save(fig, "fig_posterior_example.png")


# ---------------------------------------------------------------------------------------------------------------
# New: seismic second domain (TD.6)
# ---------------------------------------------------------------------------------------------------------------

def fig_seismic():
    h = np.load(path("seismic", "td6", "heldout_inputs.npz"))
    d = load_json("seismic", "td6", "results_TD_6.json")
    n_in = int(h["n_in"])
    y, mu, sg = h["y"].astype(float), h["mu_f32"].astype(float), np.exp(0.5 * h["lv_f32"].astype(float))
    z = d["z90"]
    sets = [("test_in", slice(0, n_in), BLUE, "in distribution"), ("test_ood", slice(n_in, None), VERMILLION,
                                                                     "out of distribution")]
    f32 = d["float32"]

    fig, _ = house_figure(4.7, "Seismic second domain: building-damage posterior (TD.6)",
                          "Same amortised-posterior and fixed-point analysis applied to a 23-64-64-2 MLP for storey "
                          "damage fraction",
                          sources=["seismic/td6/heldout_inputs.npz", "seismic/td6/results_TD_6.json"],
                          note="Nominal central 90%% Gaussian interval (z = %.4f), no conformal rescaling. Fixed-point "
                               "results from hls4ml C simulation" % z)
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.2])
    ax1, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    for key, sl, col, lab in sets:
        cov = float(np.mean(np.abs(y[sl] - mu[sl]) <= z * sg[sl]))
        if abs(cov - f32[key]["coverage90"]) > 1e-9:
            print("warning: recomputed %s coverage %.4f differs from stored %.4f" % (key, cov, f32[key]["coverage90"]))
        ax1.errorbar(y[sl], mu[sl], yerr=z * sg[sl], fmt="o", ms=2.2, color=col, alpha=0.45, lw=0.5, capsize=0,
                     label="%s, n = %d, coverage %.3f" % (lab, len(y[sl]), cov), rasterized=True)
    lim = [min(y.min(), mu.min()) - 0.02, max(y.max(), mu.max()) + 0.04]
    ax1.plot(lim, lim, color=INK, lw=0.8, ls="--")
    ax1.set_xlim(lim)
    ax1.set_ylim(lim)
    ax1.set_aspect("equal", adjustable="box")
    ax1.set_xlabel("true damage fraction")
    ax1.set_ylabel("posterior mean, 90% interval")
    ax1.set_title("(a) float32 model", fontsize=8.5)
    ax1.legend(loc="lower right", fontsize=6.8, handletextpad=0.2, markerscale=1.5)

    fams = [("rnd_sat", "-", "o", "RND/SAT"), ("trn_wrap", "--", "s", "TRN/WRAP")]
    label_items = []
    for key, _, col, lab in sets:
        for fam, ls, mk, fl in fams:
            ts = sorted([t for t in d["types"].values() if t["family"] == fam], key=lambda t: t["total_bits"])
            bits = [t["total_bits"] for t in ts]
            cov = [t[key]["coverage90"] for t in ts]
            ax2.plot(bits, cov, ls=ls, marker=mk, color=col, mfc="white" if fam == "trn_wrap" else col, mew=1.2,
                     ms=4.8)
            label_items.append((cov[-1], "%s, %s" % (fl, "in" if key == "test_in" else "OOD"), col))
    allbits = sorted({t["total_bits"] for t in d["types"].values() if t["family"] in ("rnd_sat", "trn_wrap")})
    for key, _, col, _ in sets:
        ax2.hlines(f32[key]["coverage90"], allbits[0] - 0.6, allbits[-1], color=col, lw=0.8, ls=":")
    ax2.hlines(0.9, allbits[0] - 0.6, allbits[-1], color=INK, lw=0.9)
    label_items.append((0.9, "nominal 0.90", INK))
    ax2.set_xticks(allbits)
    ax2.set_xlim(allbits[0] - 0.6, allbits[-1] + 5.2)
    ax2.set_ylim(-0.02, 1.05)
    ax2.grid(axis="x", visible=False)
    ax2.set_xlabel("ap_fixed total bits")
    ax2.set_ylabel("90% interval coverage")
    ax2.set_title("(b) Fixed-point sweep; dotted: float32", fontsize=8.5)
    direct_labels(ax2, label_items, allbits[-1] + 0.2, min_gap_pt=10, fontsize=7.2)
    save(fig, "fig_seismic.png")


def main():
    os.makedirs(OUT, exist_ok=True)
    fig_task_status()
    fig_t3_1_coverage()
    fig_t2_nll()
    fig_th3_bitflips()
    fig_t6_cusum()
    fig_r3_2_ratios()
    fig_spectrum()
    fig_detector_response()
    fig_posterior_example()
    fig_seismic()


if __name__ == "__main__":
    main()
