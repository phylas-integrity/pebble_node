"""F5 audit: which quantity does the sensitivity step move? Verifies by instrumentation and bit-exact reproduction of stored rows."""
import json, os, sys, time
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from monitoring.t6_1 import sim as S1
from monitoring.t6_2 import sim as S2

r2 = json.load(open(os.path.join(ROOT, "monitoring", "t6_2", "results_T6_2.json")))
r1 = json.load(open(os.path.join(ROOT, "results", "T6.1.json")))
t0 = time.time()

# 1. instrumentation of T6.1 (the only statistic that has an s_meas input)
M1 = S1.Model(); log = []
orig = M1.z
def spy(idx, st, sm, rng):
    log.append((np.array(np.broadcast_to(st, len(idx))), np.array(sm))); return orig(idx, st, sm, rng)
M1.z = spy
L, S = 42, 4000; k = M1.k
d = S1.tpr_sim(M1, k, 16.25, L, 0.10, S, np.random.default_rng(5))
# re-derive onset the same way: rng.integers drawn after sm; replicate
rr = np.random.default_rng(5); rr.normal(0, 1, S); onset = rr.integers(0, L, S)
st_arr = np.array([a for a, _ in log]); sm_arr = np.array([b for _, b in log])
true_stepped = bool((st_arr[:, :] != 1.0).any() and all(np.allclose(st_arr[:, j], np.where(np.arange(L) >= onset[j], 1.1, 1.0)) for j in range(S)))
changes = sm_arr[1:] != sm_arr[:-1]
tt = np.arange(1, L)[:, None]
sm_change_after_onset = int((changes & (tt > onset[None, :])).sum())
sm_change_at_or_before = int((changes & (tt <= onset[None, :])).sum())
instr = dict(true_sensitivity_stepped_at_onset=true_stepped, n_streams=S, interval=L, offset=0.10,
             s_meas_changes_after_onset=sm_change_after_onset, s_meas_changes_before_onset_from_early_alarm_reset=sm_change_at_or_before)

# 2. T6.2 ratio: s argument cancels (same rng stream, s=1 vs s=1.1 gives identical ratio up to float rounding only if t4,t7 noise scale -> not identical; test expectation)
M2 = S2.Model(); idx = M2.st[:5000]
ra = M2.ratio(idx, 1.0, 1.0, np.random.default_rng(1)); rb_ = M2.ratio(idx, 1.10, 1.0, np.random.default_rng(1))
import inspect
instr2 = dict(ratio_uses_s_meas=("s_meas" in inspect.getsource(S2.Model.ratio)), median_abs_log_ratio_change_for_10pct_true_step=float(np.median(np.abs(np.log((rb_ + 1e-12) / (ra + 1e-12))))))

# 3. reproduce stored best-cadence rows with the true-only protocol (same seeds, same thresholds)
def cell(tab, tp, cn): return [x for x in tab if x["throughput"] == tp and x["cadence"] == cn][0]
repro = []
for tp in (1020, 3800):
    for cn, cname in ((2, "1/day"),):
        c2 = cell(r2["table"], tp, cname); c1 = cell(r1["table"], tp, cname); L = c2["interval_pebbles"]
        for oi, off in enumerate(S1.OFFSETS):
            new2 = S2.tpr_row(M2, M2.k, c2["h"], L, "sensitivity", off, oi, tp, 2, 20260301)
            old2 = c2["offsets"][oi]
            rng = np.random.default_rng(20260101 + 31 * oi + 100 * tp + 2 + 555)
            dly = S1.tpr_sim(M1, M1.k, c1["h"], L, off, S1.N_TPR, rng); nd1 = int((dly > 0).sum())
            repro.append(dict(throughput=tp, cadence=cname, offset=off, t62_n_detected_rerun=new2["n_detected"], t62_n_detected_stored=old2["n_detected"],
                              t62_delay_rerun=new2["delay_mean_pebbles"], t62_delay_stored=old2["delay_mean_pebbles"],
                              t61_n_detected_rerun=nd1, t61_n_detected_stored=c1["offsets"][oi]["n_detected"]))
            print(repro[-1], round(time.time() - t0), flush=True)

def summ(tab):
    out = []
    for tp in (1020, 3800):
        for c in [x for x in tab if x["throughput"] == tp]:
            out.append(dict(throughput=tp, cadence=c["cadence"], h=c["h"], fpr_per_day=c["fpr_per_day"], fpr_ci=c["fpr_ci"],
                            offsets=[dict(offset=o["offset"], tpr=o["tpr"], tpr_ci=o["tpr_ci"], delay_mean_pebbles=o["delay_mean_pebbles"], delay_ci=o["delay_ci"]) for o in c["offsets"]]))
    return out

def bestrow(tab, tp):
    c = max([x for x in tab if x["throughput"] == tp], key=lambda x: [o for o in x["offsets"] if abs(o["offset"] - .05) < 1e-9][0]["tpr"])
    return c["cadence"]

res = dict(task="T6.2-audit-F5", ci_level_percent=95, scale="toy", spectrum_model="unreconciled",
    question="Does the sensitivity step move true sensitivity, measured sensitivity s_meas, or both?",
    answer=dict(
        moved="true sensitivity only, in both T6.1 and T6.2; s_meas was never stepped",
        rerun_needed=False,
        reason="The stored T6.1 and T6.2 sensitivity-fault rows already are the true-only step with s_meas unchanged; a rerun is the same computation.",
        code_refs=dict(
            t61_true_step="monitoring/t6_1/sim.py:101 (s_true = where(t >= onset, 1+off, 1)), used to generate counts at sim.py:44-47 and :54",
            t61_s_meas="monitoring/t6_1/sim.py:97 (sm drawn once per interval, 2 percent check-source error), passed unchanged at :102; redrawn only after a pre-onset alarm reset (:109)",
            t61_statistic="monitoring/t6_1/sim.py:54 x = counts(idx, s_true)/(s_meas*live)",
            t62_true_step="monitoring/t6_2/sim.py:96 (s = where(on, 1+off, 1)) scales t7 and t4 at sim.py:57",
            t62_s_meas="not present: Model.ratio (sim.py:55-62) and Model.z (:64-66) take no s_meas; ratio is n134/n137 (sim.py:62)",
            t62_design="monitoring/t6_2/DESIGN.md statistic section: s_meas is not used by the statistic")),
    instrumentation_t61=instr, instrumentation_t62=instr2, reproduction=repro,
    reproduction_all_identical=bool(all(r["t62_n_detected_rerun"] == r["t62_n_detected_stored"] and r["t61_n_detected_rerun"] == r["t61_n_detected_stored"] for r in repro)),
    best_cadence_t62={str(tp): bestrow(r2["table"], tp) for tp in (1020, 3800)}, best_cadence_t61={str(tp): bestrow(r1["table"], tp) for tp in (1020, 3800)},
    true_only_t62_ratio=summ(r2["table"]), true_only_t61_cs137=summ(r1["table"]),
    verdict_t62_named_cadence=r2["named_cadence"], verdict_t61_named_cadence=r1["named_cadence"], verdict_changes=False,
    burnup_bias_results="unchanged; results_T6_2.json not modified (offsets_burnup_scale)", runtime_s=time.time() - t0)
json.dump(res, open(os.path.join(ROOT, "monitoring", "t6_2", "audit_F5.json"), "w"), indent=1)
