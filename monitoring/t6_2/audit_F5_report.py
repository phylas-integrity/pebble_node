"""Render AUDIT_F5.md from audit_F5.json."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(HERE, "audit_F5.json")))
f = lambda x, n=3: "n/a" if x is None else f"{x:.{n}f}"
a = d["answer"]; c = a["code_refs"]; i1 = d["instrumentation_t61"]; i2 = d["instrumentation_t62"]
L = ["# F5 audit: what did the sensitivity step move? (toy scale, spectrum model unreconciled)", "",
     "## Answer", "", f"Moved: {a['moved']}. Rerun needed: {str(a['rerun_needed']).lower()}. {a['reason']}", "",
     "## Code references", ""]
L += [f"- {k}: {v}" for k, v in c.items()]
L += ["", "## Checks run", "",
      f"- T6.1 instrumented run ({i1['n_streams']} streams, interval {i1['interval']} pebbles, offset {f(i1['offset'], 2)}): true sensitivity stepped at onset = {str(i1['true_sensitivity_stepped_at_onset']).lower()}; "
      f"s_meas changes after onset = {i1['s_meas_changes_after_onset']}; s_meas changes before onset (early-alarm check-source redraw, independent of the fault) = {i1['s_meas_changes_before_onset_from_early_alarm_reset']}.",
      f"- T6.2: the ratio code uses s_meas = {str(i2['ratio_uses_s_meas']).lower()}. A 10 percent true step changes the per-pebble ratio by a median of {f(i2['median_abs_log_ratio_change_for_10pct_true_step'], 4)} in log units, "
      "which comes from the additive count bias terms only, not from a sensitivity response.",
      f"- Bit-exact reproduction of the stored 1/day rows (same seeds and thresholds) for both throughputs and all three offsets, T6.1 and T6.2: all identical = {str(d['reproduction_all_identical']).lower()}.", "",
      "## True-only step results (these are the stored rows; the rerun is the same computation)", ""]
for name, key in (("T6.2 Cs-134/Cs-137 ratio", "true_only_t62_ratio"), ("T6.1 Cs-137 counts against s_meas", "true_only_t61_cs137")):
    L += [f"### {name}", "", "| throughput/day | cadence | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |", "|---|---|---|---|---|---|---|"]
    for r in d[key]:
        for o in r["offsets"]:
            dl = "n/a" if o["delay_mean_pebbles"] is None else f"{f(o['delay_mean_pebbles'], 1)} [{f(o['delay_ci'][0], 1)}, {f(o['delay_ci'][1], 1)}]"
            L.append(f"| {r['throughput']} | {r['cadence']} | {f(r['h'], 2)} | {f(r['fpr_per_day'], 4)} [{f(r['fpr_ci'][0], 4)}, {f(r['fpr_ci'][1], 4)}] | {f(o['offset'], 2)} | {f(o['tpr'], 3)} [{f(o['tpr_ci'][0], 3)}, {f(o['tpr_ci'][1], 3)}] | {dl} |")
    L.append("")
L += ["## Verdict", "", f"Named cadence, T6.2 ratio: {d['verdict_t62_named_cadence']}; T6.1 Cs-137: {d['verdict_t61_named_cadence']}. Verdict changes: {str(d['verdict_changes']).lower()}. "
      "The burnup-bias results are unchanged (results_T6_2.json was not modified)."]
open(os.path.join(HERE, "AUDIT_F5.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
