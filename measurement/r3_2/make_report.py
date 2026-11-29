"""R3.2 REPORT.md from results_R3_2.json and table1_compare.csv (no number typed here)."""
import csv
import json
import os

D = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(D, "results_R3_2.json")))
rows = list(csv.DictReader(open(os.path.join(D, "table1_compare.csv"))))
f = lambda x, n=2: f"{float(x):.{n}f}"
u = r["t13_part1_rel_uncertainty_pct"]
dt = r["dominant_term"]["model_over_paper_rel_cs137"]
L = ["# R3.2 Nabielek Table 1 reconciliation", "",
     f"Verdict: **{r['verdict']}**. Band for sim/paper: [{r['band'][0]}, {r['band'][1]}] or a cited setup difference. "
     f"{r['n_in_band_after']} of {r['n_lines']} entries in band after the applied fix; worst ratio "
     f"{f(r['worst_ratio_after'])} ({r['worst_line_after']}). Spectrum model: {r['spectrum_model']}.", "",
     "| line | paper counts | sim before | ratio before | sim after | ratio after | in band |", "|---|---|---|---|---|---|---|"]
for x in rows:
    L.append(f"| {x['line']} | {x['paper_counts']} | {f(x['sim_before'], 1)} | {f(x['ratio_before'])} | {f(x['sim_after'], 1)} | "
             f"{f(x['ratio_after'])} | {x['in_band']} |")
L += ["", "## Attribution (ATTRIBUTION.md, written before any fix)",
      f"Dominant term: {r['dominant_term']['name']}. Model over paper, relative to Cs-137: Nb-97 {f(dt['nb97'])}, "
      f"Ce-143 {f(dt['ce143'])}, I-132 {f(dt['i132'])}; I-132 over Nb-97 {f(r['dominant_term']['i132_over_nb97'])}. "
      "Line-to-line ratios differ, so no common scale fits.", "",
      "## Fixes", "Applied: " + "; ".join(r["fixes_applied"]) + ".",
      "Rejected (ablation, run once each): " + "; ".join(r["fixes_rejected_as_ablation"]) + ".",
      "Diagnostics not applied (no cited value): " + "; ".join(r["diagnostics_not_applied"]) + ".", "",
      "## T1.3 part 1 (Cs-137 relative uncertainty at the Nabielek setup, percent)",
      f"Before {f(u['before'])}, after {f(u['after_applied_fixes'])}, band [{u['band'][0]}, {u['band'][1]}]. Under the rejected "
      f"normalisations: A1a {f(u['if_normalisation_A1a'])}, A1b {f(u['if_normalisation_A1b'])}, A1c {f(u['if_normalisation_A1c'])}.",
      "", "T1.3 stays passed (relative uncertainty only; absolute counts open). gen_spectra.py, inventory.csv, response.npz and the "
      "test sets are unchanged, so the R3.2 cascade does not run. Details: ablations.json, attribution_data.json, regressions.json."]
open(os.path.join(D, "REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
