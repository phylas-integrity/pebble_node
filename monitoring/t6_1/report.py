"""Render monitoring/t6_1/REPORT.md from results/T6.1.json (every number is read from the JSON)."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
d = json.load(open(os.path.join(ROOT, "results", "T6.1.json")))
P = d["design_params"]
f = lambda x, n=3: "n/a" if x is None else f"{x:.{n}f}"
L = ["# T6.1 monitoring report (toy scale)", "",
     "Design: monitoring/t6_1/DESIGN.md. Simulated from a fitted per-pass count model (not per-pebble spectra); see the design.", "",
     f"CUSUM slack k = {f(P['k'], 4)} (half the mean z shift of a 5 percent step, {f(P['mean_z_shift_5pct'], 4)}). Threshold h per cadence and throughput is the "
     f"smallest grid value with in-control alarm rate <= {f(P['target_fpr_selection'], 2)} per day. Validation: {P['n_val_days']} in-control days; "
     f"TPR: {P['n_tpr_streams']} streams per offset.", "",
     "| throughput/day | cadence | interval (pebbles) | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |",
     "|---|---|---|---|---|---|---|---|"]
for r in d["table"]:
    if r.get("h") is None:
        L.append(f"| {r['throughput']} | {r['cadence']} | {r['interval_pebbles']} | none | n/a | n/a | n/a | n/a |"); continue
    for o in r["offsets"]:
        dl = "n/a" if o["delay_mean_pebbles"] is None else f"{f(o['delay_mean_pebbles'], 1)} [{f(o['delay_ci'][0], 1)}, {f(o['delay_ci'][1], 1)}]"
        L.append(f"| {r['throughput']} | {r['cadence']} | {r['interval_pebbles']} | {f(r['h'], 2)} | {f(r['fpr_per_day'], 4)} [{f(r['fpr_ci'][0], 4)}, {f(r['fpr_ci'][1], 4)}] "
                 f"| {f(o['offset'], 2)} | {f(o['tpr'], 3)} [{f(o['tpr_ci'][0], 3)}, {f(o['tpr_ci'][1], 3)}] | {dl} |")
L += ["", "## Verdict", ""]
if d["named_cadence"]:
    L.append(f"Cadence {d['named_cadence']} meets TPR >= {f(P['tpr_limit'], 2)} at a 5 percent offset with FPR upper bound <= {f(P['fpr_limit'], 1)} per day at both throughputs.")
else:
    L.append(f"Not achievable: no cadence among 1/h, 1/shift, 1/day reaches TPR >= {f(P['tpr_limit'], 2)} at a 5 percent offset with FPR upper bound <= "
             f"{f(P['fpr_limit'], 1)} per day at both throughputs under this statistic (criteria per cadence in the JSON, key meets_criterion).")
L += ["", "Reading of the result: the per-pebble z shift of a step is a fraction of one standard deviation because burnup spread dominates the reference sd, and a "
      f"persistent {f(P['sigma_s_check'], 2)} reading error on s_meas is itself a step of comparable size, so h must be large to hold the false-alarm rate and detection is slow "
      "relative to the interval. Long intervals help TPR; short intervals reset the CUSUM before it can accumulate."]
open(os.path.join(ROOT, "monitoring", "t6_1", "REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
