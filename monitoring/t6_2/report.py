"""Render monitoring/t6_2/REPORT.md from results_T6_2.json (every number is read from the JSON)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
d = json.load(open(os.path.join(HERE, "results_T6_2.json"))); t1 = json.load(open(os.path.join(ROOT, "results", "T6.1.json")))
P = d["design_params"]
f = lambda x, n=3: "n/a" if x is None else f"{x:.{n}f}"


def table(key, title, extra_baseline=False):
    L = [f"### {title}", "",
         "| throughput/day | cadence | interval (pebbles) | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |",
         "|---|---|---|---|---|---|---|---|"]
    for r in d["table"]:
        if r.get("h") is None:
            L.append(f"| {r['throughput']} | {r['cadence']} | {r['interval_pebbles']} | none | n/a | n/a | n/a | n/a |"); continue
        for o in ([r["baseline_zero_offset"]] if extra_baseline else []) + r[key]:
            dl = "n/a" if o["delay_mean_pebbles"] is None else f"{f(o['delay_mean_pebbles'], 1)} [{f(o['delay_ci'][0], 1)}, {f(o['delay_ci'][1], 1)}]"
            L.append(f"| {r['throughput']} | {r['cadence']} | {r['interval_pebbles']} | {f(r['h'], 2)} | {f(r['fpr_per_day'], 4)} [{f(r['fpr_ci'][0], 4)}, {f(r['fpr_ci'][1], 4)}] "
                     f"| {f(o['offset'], 2)} | {f(o['tpr'], 3)} [{f(o['tpr_ci'][0], 3)}, {f(o['tpr_ci'][1], 3)}] | {dl} |")
    return L + [""]


def best(rows, key, tp):
    c = [(max(o["tpr"] for o in r[key] if abs(o["offset"] - 0.05) < 1e-9), r) for r in rows if r["throughput"] == tp and r.get("h") is not None]
    return max(c, key=lambda x: x[0])[1]


L = ["# T6.2 monitoring report (toy scale, spectrum model unreconciled)", "",
     "Design: monitoring/t6_2/DESIGN.md (written before the run). Statistic: CUSUM on the pass-conditioned Cs-134/Cs-137 peak-count ratio. "
     "Sensitivity and live fraction multiply both peaks and cancel in the ratio.", "",
     f"CUSUM slack k = {f(P['k'], 4)} (half the mean z shift, {f(P['mean_z_shift_5pct_ratio_bias'], 4)}, of a 5 percent ratio bias). z clipped to +-{f(P['z_clip'], 1)}. "
     f"Threshold h per cadence and throughput: smallest grid value with in-control alarm rate <= {f(P['target_fpr_selection'], 2)} per day (calibration streams only). "
     f"Validation: {P['n_val_days']} in-control days; TPR: {P['n_tpr_streams']} streams per offset.", "",
     "Fitted exponents of the toy rates against burnup: Cs-134 " + f(P["rate_exponent_cs134"], 3) + ", Cs-137 " + f(P["rate_exponent_cs137"], 3) +
     f", so d ln R / d ln B = {f(P['ratio_exponent_dlnR_dlnB'], 3)} and a 5 percent ratio bias equals a burnup-scale shift of {f(100 * P['implied_burnup_shift_for_5pct_ratio_bias'], 1)} percent. "
     f"Cs-134 and Cs-137 count-noise correlation rho = {f(P['rho_cs134_cs137_count_noise'], 3)}.", "",
     "Fraction of the pass-conditional reference variance that is counting noise (delta method, passes 1 to 6): " +
     ", ".join(f(x, 3) for x in P["ref_counting_fraction_of_variance"]) + ". The rest is burnup spread within a pass (and, in pass 1, the heavy low-count tail the delta method does not capture).", "",
     "## Fault A: sensitivity step (the T6.1 fault; acceptance is evaluated here)", ""]
L += table("offsets", "TPR for a true-sensitivity step, with the zero-offset baseline (offset 0.00 rows = chance alarm probability inside one interval)", True)
L += ["## Fault B: burnup-scale bias (Cs-134/Cs-137 ratio scaled by 1 + offset)", ""]
L += table("offsets_burnup_scale", "TPR for a ratio bias")
L += ["## Verdict", ""]
if d["named_cadence"]:
    L.append(f"Cadence {d['named_cadence']} meets TPR >= {f(P['tpr_limit'], 2)} at a 5 percent sensitivity offset with FPR upper bound <= {f(P['fpr_limit'], 1)} per day at both throughputs.")
else:
    L.append(f"Not achievable: no cadence among 1/h, 1/shift, 1/day reaches TPR >= {f(P['tpr_limit'], 2)} at a 5 percent sensitivity offset with FPR upper bound <= "
             f"{f(P['fpr_limit'], 1)} per day at both throughputs with the ratio statistic (criteria per cadence in the JSON, key meets_criterion).")
L.append("")
for tp in (1020, 3800):
    a = best(d["table"], "offsets", tp); a5 = [o for o in a["offsets"] if abs(o["offset"] - 0.05) < 1e-9][0]
    b = best(d["table"], "offsets_burnup_scale", tp); b5 = [o for o in b["offsets_burnup_scale"] if abs(o["offset"] - 0.05) < 1e-9][0]
    t = best(t1["table"], "offsets", tp); t5 = [o for o in t["offsets"] if abs(o["offset"] - 0.05) < 1e-9][0]
    L.append(f"At {tp} pebbles/day: ratio statistic, sensitivity step of 5 percent, best cadence {a['cadence']}: TPR {f(a5['tpr'], 3)} [{f(a5['tpr_ci'][0], 3)}, {f(a5['tpr_ci'][1], 3)}], "
             f"against a zero-offset chance level of {f(a['baseline_zero_offset']['tpr'], 3)}. Ratio bias of 5 percent, best cadence {b['cadence']}: TPR {f(b5['tpr'], 3)} [{f(b5['tpr_ci'][0], 3)}, {f(b5['tpr_ci'][1], 3)}]. "
             f"T6.1 (Cs-137 counts, sensitivity step of 5 percent), best cadence {t['cadence']}: TPR {f(t5['tpr'], 3)} [{f(t5['tpr_ci'][0], 3)}, {f(t5['tpr_ci'][1], 3)}].")
    L.append("")
bn = d["named_cadence_burnup_scale"]
L.append("Burnup-scale bias (extra, not the acceptance fault): " + (f"cadence {bn} meets the same criterion." if bn else "no cadence meets the same criterion either."))
L += ["", "Reading: the ratio statistic is blind to the sensitivity step by construction, because both peaks scale together; its detection probability for that fault stays near (at most a few hundredths above, from the additive bias terms of the count model) "
      "the chance alarm level in the baseline rows. It only sees a change in the ratio itself (fault B), and even there the burnup spread inside a pass dominates the reference sd, "
      "so a 5 percent bias is a small z shift per pebble. The two faults need different statistics: Cs-137 counts against the check-source sensitivity (T6.1) for drift, the ratio for a burnup-scale or Cs-134 efficiency error."]
open(os.path.join(HERE, "REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
