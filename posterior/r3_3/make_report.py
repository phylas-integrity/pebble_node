"""Generate posterior/r3_3/REPORT.md from results_R3_3.json and diagnosis.json (every number comes from those files)."""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(D, "results_R3_3.json"))); G = json.load(open(os.path.join(D, "diagnosis.json")))
f = lambda v: "%.4f" % v
ci = lambda v: "%.4f [%.4f, %.4f]" % (v[0], v[1][0], v[1][1])
L = ["# R3.3 report: T3.1 coverage after an equicorrelated sequential update", "",
     "Verdict: **%s**. Scale: %s. Numbers: posterior/r3_3/results_R3_3.json, posterior/r3_3/diagnosis.json." % (R["verdict"], R["scale"]), "",
     "## Diagnosis (written before the refit)",
     "rho (between-pass correlation of standardized residuals within a pebble): cal %s, 95%% CI [%s, %s] (%d pebbles); test %s, 95%% CI [%s, %s] (%d pebbles). Cluster bootstrap over pebbles, %d resamples, seed %d." % (
         f(G["cal"]["rho"]), f(G["cal"]["rho_ci95"][0]), f(G["cal"]["rho_ci95"][1]), G["cal"]["n_pebbles"], f(G["test"]["rho"]),
         f(G["test"]["rho_ci95"][0]), f(G["test"]["rho_ci95"][1]), G["test"]["n_pebbles"], G["bootstrap"]["n"], G["bootstrap"]["seed"]),
     "The T3.1 run had no cal predictions, so cal spectra were generated with the T3.1 pipeline (seed %d, cal-split pebbles, T2.1 v2 model unchanged)." % G["cal_seed"],
     "Condition (cal CI excludes 0): met, refit run.", "",
     "## Refit",
     "Model: " + R["model"] + ". rho used: %s (cal only). q unchanged (%s). One evaluation on test, %d pebbles resampled %d times." % (
         f(R["rho"]["used_in_refit"]), f(R["conformal_q"]), G["test"]["n_pebbles"], R["bootstrap"]["n"]), "",
     "| group | n | cov indep | cov original seq | cov refit | in band (refit) | width ratio original | width ratio refit |", "|---|---|---|---|---|---|---|---|"]
for k, r in R["results"].items():
    L.append("| %s | %d | %s | %s | %s | %s | %s | %s |" % (k, r["n_pebble_passes"], f(r["coverage_indep"][0]), f(r["coverage_original_seq"][0]),
             ci(r["coverage_refit"]), r["refit_in_band"], ci(r["width_ratio_original_over_indep"]), ci(r["width_ratio_refit_over_indep"])))
p = R["results"]["pooled"]
L += ["", "Pooled width (mean 2 q sd): independent %s, original sequential %s, refit %s." % (ci(p["width_indep"]), ci(p["width_original_seq"]), ci(p["width_refit"])),
      "Band: [%s, %s]. Groups out of band after the refit: %s." % (R["band"][0], R["band"][1], ", ".join(R["acceptance"]["failing_groups"]) or "none"), "",
      "## Reading",
      "The residual correlation is real (CI far from 0 on both splits), but the per-pass coverage failures are not mainly a correlation effect. Pass 1 is unchanged by any sequential update (it has no earlier pass), and its coverage is %s, above the band edge %s; it fails by construction. The refit moves passes 2-6 only a little, and pass 6 comes into band (%s) while the pooled width reduction shrinks (ratio %s versus %s originally). The rho-implied coverage in diagnosis.json (a naive bound that treats all passes as equally informative) is far below the observed coverage, because the T2.1 sd values are conservative (sd of z at pass 1 is %s on test). No tuning on test was done; pass 1 would need a different q or a recalibrated T2.1 sd, which is outside R3.3." % (
          ci(R["results"]["pass_1"]["coverage_refit"]), R["band"][1], ci(R["results"]["pass_6"]["coverage_refit"]),
          f(p["width_ratio_refit_over_indep"][0]), f(p["width_ratio_original_over_indep"][0]), f(G["test"]["per_pass"]["pass_1"]["sd_z_indep"])),
      "", "T3.1 stays failed (failing groups before: %s; after: %s)." % (", ".join(R["original_t3_1_failing_groups"]), ", ".join(R["acceptance"]["failing_groups"]))]
open(os.path.join(D, "REPORT.md"), "w").write("\n".join(L) + "\n")
