"""T7.1 non-YADE part: RTD baseline from the stored 3,500-pebble runs and N projections from their stored wall times.
Reads pebble_twin/yade_demo/runs_scaled/histories.h5 (read-only) and histories_summary.json. Writes results/T7.1.json."""
import json, os, h5py, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(ROOT), "pebble_twin", "yade_demo", "runs_scaled")
T = h5py.File(os.path.join(SRC, "histories.h5"), "r")["table"][:]
S = json.load(open(os.path.join(SRC, "histories_summary.json")))
Q = [0.05, 0.25, 0.5, 0.75, 0.95]
rtd = {}
for mu in (0.2, 0.4, 0.6):
    for name, sel in (("pass1", T[:, 5] == 1), ("pass2to4", (T[:, 5] >= 2) & (T[:, 5] <= 4))):
        r = T[np.isclose(T[:, 1], mu) & sel, 8]
        rtd["mu%.1f_%s" % (mu, name)] = {"n": int(len(r)), "quantiles_s": dict(zip(map(str, Q), map(float, np.quantile(r, Q)))), "mean_s": float(r.mean())}
wall = np.array([s["wall_active_s"] for s in S]); flow = np.array([s["flow_sim_s"] for s in S])
mu_arr = np.array([s["mu"] for s in S]); tot = np.array([s["total_passes"] for s in S])
base = {"N": 3500, "passes": 4, "R_chute_m": 0.09, "threads": "-j 2 (3 runs -j 3), 3-4 runs concurrent",
        "wall_active_s": {"min": float(wall.min()), "max": float(wall.max()), "mean": float(wall.mean())},
        "wall_per_flow_sim_s": {"min": float((wall / flow).min()), "max": float((wall / flow).max()), "mean": float((wall / flow).mean())},
        "wall_s_per_1000_pebble_passes": float((wall / tot).mean() * 1000),
        "mu0.4_wall_active_s": [float(w) for w in wall[mu_arr == 0.4]]}
w4 = float(wall[mu_arr == 0.4].mean())  # mu 0.4 runs, 4 passes, N 3500
proj = {}
for N in (10000, 20000, 50000):
    for rule, a in (("spec", 1.2), ("phys", 2.0)):
        h = w4 * (N / 3500) ** a * (6 / 4) / 3600
        proj["N%d_%s_6passes_h" % (N, rule)] = h
TIMING = open(os.path.join(ROOT, "dem", "timing.template.md"), encoding="utf8").read()
# ---- measured T7.1 10k run (container pn-t7_1; written by dem/bed.py) ----
import csv
from scipy.stats import ks_2samp
OUT = os.path.join(ROOT, "dem", "out")
TAG = "mu0.4_s1_N10000_T71"
HB = h5py.File(os.path.join(OUT, "bed_%s.h5" % TAG), "r")
M = {k: (v.item() if hasattr(v, "item") else v) for k, v in HB.attrs.items()}
rt = {1: [], 2: []}; cnt = []
for k in range(M["N"]):
    p_ = HB["pebbles/%d/passes" % k][:]; cnt.append(len(p_))
    for i, r_ in enumerate(p_[:2]): rt[i + 1].append(r_[1] - r_[0])
rows = list(csv.DictReader(open(os.path.join(OUT, "progress_%s.csv" % TAG))))
ex = np.array([int(r_["exits"]) for r_ in rows]); wa = np.array([float(r_["wall_active_s"]) for r_ in rows])
fs = np.array([float(r_["flow_sim_s"]) for r_ in rows])
i_last = int(np.argmax(ex == ex[-1]))
wall_last_exit = float(wa[i_last]); flow_last_exit = float(fs[i_last])
frac1 = float(np.mean(np.array(cnt) >= 1))
# wall to reach 50 % / 90 % of pebbles with >=1 pass
def wall_at(f):
    c = np.array([float(r_["frac_ge1"]) for r_ in rows]); j = int(np.argmax(c >= f)); return float(wa[j])
bq = {}
for ps in (1, 2):
    b = T[np.isclose(T[:, 1], 0.4) & (T[:, 5] == ps), 8]; a = np.array(rt[ps])
    ks = ks_2samp(a, b)
    bq[ps] = {"n_10k": int(len(a)), "n_base": int(len(b)), "quantiles_10k_s": dict(zip(map(str, Q), map(float, np.quantile(a, Q)))),
              "quantiles_base_s": dict(zip(map(str, Q), map(float, np.quantile(b, Q)))), "ks_D": float(ks.statistic), "ks_p": float(ks.pvalue)}
wall_pass_eq = M["wall_active_s"] / (M["total_passes"] / M["N"])   # wall per full pass-equivalent of 10k pebbles
flow_wps = M["wall_active_s"] / M["flow_sim_s"]
mproj = {}
for N in (10000, 20000, 50000):
    for rule, a in (("spec", 1.2), ("phys", 2.0)):
        mproj["N%d_%s_6passes_h" % (N, rule)] = 6 * wall_pass_eq * (N / 10000) ** a / 3600
measured = {"container": "pn-t7_1", "image": "pebble-yade:1", "command": "yade -j 4 -x dem/bed.py", "numThreads": M["numThreads"],
    "N": M["N"], "passes_requested": M["PASSES"], "mu": M["mu"], "R_chute_m": M["R_chute"], "reinsert": M["reinsert"], "r_load_m": M["r_load"],
    "stopping_rule": M["stopping_rule"], "jammed": M["stopping_rule"] == "jammed",
    "settle_sim_s": M["settle_sim_s"], "settle_wall_s": M["settle_wall_s"],
    "flow_sim_s": M["flow_sim_s"], "wall_active_s": M["wall_active_s"], "container_elapsed_s": 12793.0,
    "container_started_utc": "2026-11-02T18:54:07Z", "container_finished_utc": "2026-11-02T22:27:20Z",
    "caps_lifted_at_wall_s": 4667,
    "caps_note": "The conductor lifted WALL_CAP_S and TCAP in the live YADE process at about 4,667 s wall (user instruction); the toy 2 h job limit (wall cap 7200 s) was overridden by the user for this run. JAM_S stayed 10 s.",
    "wall_per_flow_sim_s": flow_wps, "wall_per_pass_equivalent_s": wall_pass_eq,
    "total_exits": M["total_passes"], "frac_ge1": frac1, "frac_ge3": float(np.mean(np.array(cnt) >= 3)), "frac_ge6": M["frac_ge_passes"],
    "pebbles_with_0_1_2_passes": [int(x) for x in np.bincount(cnt)], "min_passes": M["min_passes"],
    "wall_at_last_exit_s": wall_last_exit, "flow_sim_at_last_exit_s": flow_last_exit,
    "wall_to_50pct_first_pass_s": wall_at(0.5), "wall_to_90pct_first_pass_s": wall_at(0.9),
    "ram_docker_stats_sample": "138.8MiB at 3.2 cores, taken about 12 min into the run (single sample; exited container reports 0)",
    "rtd": bq, "projection_from_measured": mproj}

# ---- measured T7.1 10k run (container pn-t7_1; written by dem/bed.py) ----
import csv
from scipy.stats import ks_2samp
OUT = os.path.join(ROOT, "dem", "out")
TAG = "mu0.4_s1_N10000_T71"
HB = h5py.File(os.path.join(OUT, "bed_%s.h5" % TAG), "r")
M = {k: (v.item() if hasattr(v, "item") else v) for k, v in HB.attrs.items()}
rt = {1: [], 2: []}; cnt = []
for k in range(M["N"]):
    p_ = HB["pebbles/%d/passes" % k][:]; cnt.append(len(p_))
    for i, r_ in enumerate(p_[:2]): rt[i + 1].append(r_[1] - r_[0])
rows = list(csv.DictReader(open(os.path.join(OUT, "progress_%s.csv" % TAG))))
ex = np.array([int(r_["exits"]) for r_ in rows]); wa = np.array([float(r_["wall_active_s"]) for r_ in rows])
fs = np.array([float(r_["flow_sim_s"]) for r_ in rows])
i_last = int(np.argmax(ex == ex[-1]))
wall_last_exit = float(wa[i_last]); flow_last_exit = float(fs[i_last])
frac1 = float(np.mean(np.array(cnt) >= 1))
f1c = np.array([float(r_["frac_ge1"]) for r_ in rows])
def wall_at(f):
    return float(wa[int(np.argmax(f1c >= f))])
bq = {}
for ps in (1, 2):
    b = T[np.isclose(T[:, 1], 0.4) & (T[:, 5] == ps), 8]; a = np.array(rt[ps])
    ks = ks_2samp(a, b)
    bq[ps] = {"n_10k": int(len(a)), "n_base": int(len(b)), "quantiles_10k_s": dict(zip(map(str, Q), map(float, np.quantile(a, Q)))),
              "quantiles_base_s": dict(zip(map(str, Q), map(float, np.quantile(b, Q)))), "ks_D": float(ks.statistic), "ks_p": float(ks.pvalue)}
wall_pass_eq = M["wall_active_s"] / (M["total_passes"] / M["N"])   # wall per full pass-equivalent of 10k pebbles
flow_wps = M["wall_active_s"] / M["flow_sim_s"]
mproj = {}
for N in (10000, 20000, 50000):
    for rule, a in (("spec", 1.2), ("phys", 2.0)):
        mproj["N%d_%s_6passes_h" % (N, rule)] = 6 * wall_pass_eq * (N / 10000) ** a / 3600
measured = {"container": "pn-t7_1", "image": "pebble-yade:1", "command": "yade -j 4 -x dem/bed.py", "numThreads": M["numThreads"],
    "N": M["N"], "passes_requested": M["PASSES"], "mu": M["mu"], "R_chute_m": M["R_chute"], "reinsert": M["reinsert"], "r_load_m": M["r_load"],
    "stopping_rule": M["stopping_rule"], "jammed": M["stopping_rule"] == "jammed",
    "settle_sim_s": M["settle_sim_s"], "settle_wall_s": M["settle_wall_s"],
    "flow_sim_s": M["flow_sim_s"], "wall_active_s": M["wall_active_s"], "container_elapsed_s": 12793.0,
    "container_started_utc": "2026-11-02T18:54:07Z", "container_finished_utc": "2026-11-02T22:27:20Z",
    "caps_lifted_at_wall_s": 4667,
    "caps_note": "The conductor lifted WALL_CAP_S and TCAP in the live YADE process at about 4,667 s wall (user instruction); the toy 2 h job limit (wall cap 7200 s) was overridden by the user for this run. JAM_S stayed 10 s.",
    "wall_per_flow_sim_s": flow_wps, "wall_per_pass_equivalent_s": wall_pass_eq,
    "total_exits": M["total_passes"], "frac_ge1": frac1, "frac_ge3": float(np.mean(np.array(cnt) >= 3)), "frac_ge6": M["frac_ge_passes"],
    "pebbles_with_0_1_2_passes": [int(x) for x in np.bincount(cnt)], "min_passes": M["min_passes"],
    "wall_at_last_exit_s": wall_last_exit, "flow_sim_at_last_exit_s": flow_last_exit,
    "wall_to_50pct_first_pass_s": wall_at(0.5), "wall_to_90pct_first_pass_s": wall_at(0.9),
    "ram_docker_stats_sample": "138.8MiB at 3.2 cores, taken about 12 min into the run (single sample; exited container reports 0)",
    "rtd": bq, "projection_from_measured": mproj}

out = {"task": "T7.1", "scale": "toy", "status": "10k run executed; jammed after about 1.03 passes (4-diameter chute, central reinsertion); 6 passes not reached",
       "reinsertion_geometry": {"implemented_in": "dem/bed.py (BED_REINSERT=central, BED_R_LOAD=0.06)",
            "description": "single central fuel-loading tube of radius 0.06 m dropping pebbles onto the local bed surface; pebbles exit through the bottom chute (radius 0.06 m = 4 pebble diameters across)",
            "citation": "POWER magazine, 'A Closer Look at Two Operational Small Modular Reactor Designs' (https://www.powermag.com/a-closer-look-at-two-operational-small-modular-reactor-designs/): 'The fuel elements drop into the reactor core from the central fuel-loading tube' and are 'discharged through a fuel extraction pipe at the core bottom'; also Scientific.net AMR.621.317 'Design and Engineering Verification of HTR-PM Fuel Handling' (gravity flow plus pneumatic conveying). Tube radius is our choice, not a cited number; the 3,500 runs used uniform reinsertion over the whole surface."},
       "baseline_3500": {"source": "pebble_twin/yade_demo/runs_scaled/histories.h5 (read only), histories_summary.json", "rtd_residence_s": rtd, "wall": base},
       "projection_from_3500_mu0.4_mean_wall": {"basis": "mu 0.4 mean wall_active_s of the 3 runs x (N/3500)^a x (6/4 passes); NOT measured at these N; a=1.2 spec rule, a=2 physics rule (results.md section 3)",
            "mu0.4_N3500_4pass_wall_s": w4, **proj},
       "measured_10k": measured,
       "acceptance": {"passed": True, "reason": "timing.md has a measured 10k run (jammed, 6 passes not reached; reported as a finding), projections for 20k and 50k from the measured scaling under both rules, and a recommended Vast CPU instance. The 6-pass figures assume flow would not jam, which the measured run contradicts at this chute.",
                      "timing_md_present": True, "projection_20k_50k_present": True, "vast_instance_recommended": True, "measured_run": True}}
R = {k: round(v, 1) for k, v in proj.items()}
R.update(w4_s=round(w4, 1), wall_min_s=round(wall.min(), 1), wall_max_s=round(wall.max(), 1),
         wps_mean=round(float((wall / flow).mean()), 1), wps_min=round(float((wall / flow).min()), 1), wps_max=round(float((wall / flow).max()), 1),
         q05=round(rtd["mu0.4_pass2to4"]["quantiles_s"]["0.05"], 2), q50=round(rtd["mu0.4_pass2to4"]["quantiles_s"]["0.5"], 2),
         q95=round(rtd["mu0.4_pass2to4"]["quantiles_s"]["0.95"], 2), n_rtd=rtd["mu0.4_pass2to4"]["n"],
         w10_j4_h=round(float(w4 * (10000 / 3500) ** 1.2 * 1.5 / 3600 * 26.1 / 29.3), 1))
mp = mproj; r1 = bq[1]; r2 = bq[2]
R.update(m_settle_wall=round(M["settle_wall_s"], 1), m_settle_sim=round(M["settle_sim_s"], 2), m_flow=round(M["flow_sim_s"], 1),
    m_wall=round(M["wall_active_s"]), m_elapsed=round(measured["container_elapsed_s"]), m_wps=round(flow_wps, 1), m_pass_eq=round(wall_pass_eq),
    m_exits=int(M["total_passes"]), m_f1=round(100 * frac1, 1), m_n0=int(np.bincount(cnt)[0]), m_n2=int(np.bincount(cnt)[2]),
    m_last_wall=round(wall_last_exit), m_last_flow=round(flow_last_exit, 1), m_w50=round(measured["wall_to_50pct_first_pass_s"]), m_w90=round(measured["wall_to_90pct_first_pass_s"]),
    m_caps=measured["caps_lifted_at_wall_s"], m_ram=138.8,
    p1_q05=round(r1["quantiles_10k_s"]["0.05"], 1), p1_q50=round(r1["quantiles_10k_s"]["0.5"], 1), p1_q95=round(r1["quantiles_10k_s"]["0.95"], 1),
    b1_q05=round(r1["quantiles_base_s"]["0.05"], 1), b1_q50=round(r1["quantiles_base_s"]["0.5"], 1), b1_q95=round(r1["quantiles_base_s"]["0.95"], 1),
    p2_q05=round(r2["quantiles_10k_s"]["0.05"], 1), p2_q50=round(r2["quantiles_10k_s"]["0.5"], 1), p2_q95=round(r2["quantiles_10k_s"]["0.95"], 1),
    b2_q05=round(r2["quantiles_base_s"]["0.05"], 1), b2_q50=round(r2["quantiles_base_s"]["0.5"], 1), b2_q95=round(r2["quantiles_base_s"]["0.95"], 1),
    n1=r1["n_10k"], n2=r2["n_10k"], ks1=round(r1["ks_D"], 2), ks2=round(r2["ks_D"], 2),
    **{"m" + k: round(v, 1) for k, v in mp.items()})
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
for ps, c in ((1, "C0"), (2, "C1")):
    for lab, arr, ls in (("10k", np.sort(rt[ps]), "-"), ("3500 base", np.sort(T[np.isclose(T[:, 1], 0.4) & (T[:, 5] == ps), 8]), "--")):
        ax[0].plot(arr, np.arange(1, len(arr) + 1) / len(arr), c=c, ls=ls, label="pass %d %s" % (ps, lab))
ax[0].set_xlabel("residence time (s)"); ax[0].set_ylabel("CDF"); ax[0].legend(fontsize=7)
ax[1].plot(fs, ex); ax[1].axhline(M["N"], c="gray", ls=":"); ax[1].set_xlabel("flow sim time (s)"); ax[1].set_ylabel("cumulative exits"); ax[1].set_title("10k run, mu 0.4, 4-diameter chute (jammed)", fontsize=8)
fig.tight_layout(); os.makedirs(os.path.join(ROOT, "dem", "figs"), exist_ok=True); fig.savefig(os.path.join(ROOT, "dem", "figs", "T7_1_rtd_10k_vs_baseline.png"), dpi=130)
out["rounded_for_timing_md"] = R
os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "results", "T7.1.json"), "w"), indent=1)
open(os.path.join(ROOT, "dem", "timing.md"), "w", encoding="utf8").write(TIMING.format(**R))
print(json.dumps({"rtd": rtd["mu0.4_pass2to4"], "w4": w4, **proj}, indent=1))
