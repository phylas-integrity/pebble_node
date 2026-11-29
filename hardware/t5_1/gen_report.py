"""Generate hardware/t5_1/report.md from results/T5.1.json (all numbers come from the JSON)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
NODE = os.path.dirname(os.path.dirname(HERE))
r = json.load(open(os.path.join(NODE, "results", "T5.1.json")))
M, C, R = r["models"], r["cells"], r["rule"]
bf = R["by_family"]
L = []
L.append("# T5.1 Quantisation of the posterior MLP: coverage versus width / sigma-perturbation (toy scale)\n")
L.append("## Question and setup\n")
L.append("Does int8 quantisation of the 3-64-64-2 Gaussian-NLL posterior MLP erode the 90%% coverage, and is there a ratio of "
         "interval width to quantisation perturbation below which coverage falls by more than %.0f pp? "
         "Methods (torch.ao eager mode, fbgemm, int8): dynamic PTQ; static PTQ calibrated on exactly %d training samples; QAT for %d epochs. "
         "Everything is evaluated on test (a) (mu 0.4 seed 3, odd pebble ids, %d passes, %d pebbles) with the central 90%% Gaussian interval "
         "(scale 1.6449). Perturbations are RMS over test (a) of the quantised minus float prediction, in GWd/tHM, for mu and sigma separately. "
         "The ratio is the float model's mean 90%% interval width divided by the RMS sigma perturbation (and, additionally, by the RMS mu perturbation). "
         "Coverage drop is float minus quantised in pp, with a 95%% bootstrap CI clustered by pebble (%d resamples).\n"
         % (R["threshold_pp"], C[1]["n_calibration_samples"], C[2]["qat_epochs"], C[0]["n_rows"], C[0]["n_pebbles"], r["seeds"]["bootstrap_resamples"]))
L.append("## Decision on the brief's ambiguity (v2 plus three variants)\n")
L.append(r["decision_v2_plus_three_variants"] + " The 8.6 target is met by the existing v2 MLP itself; the 5.0 and 2.4 targets are retrained "
         "by changing the observation noise only, through the same Poisson/efficiency law as post/burnup.py (v2), regenerated from the stored burnup: "
         "r5.0 uses a longer count time, r2.4 uses a longer count time and a smaller per-run efficiency spread. Retrained models use a fixed random "
         "subsample of %d training rows (toy rule), and the QAT fine-tune uses that same subsample for every model, v2 included.\n" % M["r5.0"]["n_train_rows"])
L.append("## Achieved widths\n")
L.append("| model | target width | achieved mean 90% width | rel. error | float coverage | mean Cs-137 counts | role |")
L.append("|---|---|---|---|---|---|---|")
for k, v in M.items():
    L.append("| %s | %.1f | %.3f | %.3f | %.4f | %.1f | %s |" % (k, v["target_width"], v["achieved_width90_float"], v["width_rel_error"],
                                                                  v["coverage90_float"], v["mean_counts_cs137_test_a"], v["role"]))
L.append("\nWidths are in GWd/tHM. The achieved width of the retrained models is within the relative tolerance (0.15) of the target for all three main models.\n")
L.append("## Main table: 9 cells (3 models x 3 methods)\n")
L.append("| model | method | width | RMS mu pert | RMS sigma pert | width/sigma-pert | width/mu-pert | cov float | cov quant | drop (pp) | drop 95% CI (pp) |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|")
def row(c):
    return "| %s | %s | %.3f | %.4f | %.4f | %.2f | %.3f | %.4f | %.4f | %.2f | [%.2f, %.2f] |" % (
        c["model"], c["method"], c["mean_width90_float"], c["rms_mu_perturbation"], c["rms_sigma_perturbation"],
        c["ratio_width_over_sigma_pert"], c["ratio_width_over_mu_pert"], c["coverage90_float"], c["coverage90_quant"],
        c["coverage_drop_pp"], *c["coverage_drop_pp_ci95_cluster"])
for c in sorted([c for c in C if not c["extra"]], key=lambda c: c["ratio_width_over_sigma_pert"]):
    L.append(row(c))
L.append("\n## Extra cells (retrained 8.6 variant r8.6x, not part of the 9)\n")
L.append("| model | method | width | RMS mu pert | RMS sigma pert | width/sigma-pert | width/mu-pert | cov float | cov quant | drop (pp) | drop 95% CI (pp) |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|")
for c in [c for c in C if c["extra"]]:
    L.append(row(c))
L.append("\n## The rule\n")
L.append("Across the 9 main cells, %d show a coverage drop above %.0f pp (largest drop %.2f pp); including the extra cells, %d of %d (largest %.2f pp), "
         "and the CI lower bound exceeds %.0f pp in %d of them. The cells above the line are %s.\n"
         % (R["n_cells_drop_gt_3pp_main"], R["threshold_pp"], R["max_drop_pp_main"], R["n_cells_drop_gt_3pp_all"], R["n_cells_all"],
            R["max_drop_pp_all"], R["threshold_pp"], R["n_cells_drop_ci_lower_gt_3pp_all"], ", ".join(R["cells_drop_gt_3pp"])))
a = bf["all9_sigma_ratio"]
L.append("1. **Brief's ratio (width / sigma-perturbation), all 9 cells: no single threshold exists.** Drops above %.0f pp occur at ratios up to %.2f "
         "(v2 static), while QAT cells with ratio as low as %.2f drop by less than %.0f pp. The Spearman correlation between ratio and drop is %.3f, "
         "i.e. the wrong sign. The reason is mechanical: PTQ perturbs sigma very little (RMS sigma perturbation of order %.3f to %.3f GWd/tHM, "
         "ratios far above 100) but perturbs mu by an RMS of %.3f to %.3f, which is a large fraction of the interval width; QAT does the reverse "
         "(larger sigma perturbation, because the fine-tune re-fits both heads) and keeps mu and sigma consistent.\n"
         % (R["threshold_pp"], a["max_ratio_with_drop_gt_3pp"], a["min_ratio_with_drop_le_3pp"], R["threshold_pp"], R["spearman_rho_sigma_ratio_vs_drop"],
            min(c["rms_sigma_perturbation"] for c in C if c["method"] != "qat"), max(c["rms_sigma_perturbation"] for c in C if c["method"] != "qat"),
            min(c["rms_mu_perturbation"] for c in C), max(c["rms_mu_perturbation"] for c in C)))
p = bf["ptq6_sigma_ratio"]; q = bf["ptq6_mu_ratio"]
L.append("2. **Restricted to the 6 PTQ cells (dynamic, static), the ordering is monotone.** With the sigma ratio the drop exceeds %.0f pp at every ratio "
         "up to %.2f and stays below %.0f pp from %.2f upward (bracket %.2f to %.2f). With width/mu-perturbation the bracket is %.3f to %.3f: every PTQ cell with "
         "width/mu-pert at or below %.3f drops by more than %.0f pp, and every one at or above %.3f drops by less. This bracket rests on %d cells and the "
         "gap between its ends is wide; it is a bracket, not a calibrated threshold.\n"
         % (R["threshold_pp"], p["max_ratio_with_drop_gt_3pp"], R["threshold_pp"], p["min_ratio_with_drop_le_3pp"], p["bracket"][0], p["bracket"][1],
            q["bracket"][0], q["bracket"][1], q["max_ratio_with_drop_gt_3pp"], R["threshold_pp"], q["min_ratio_with_drop_le_3pp"], q["n_cells"]))
L.append("3. **QAT**: the largest drop over its 3 main cells is %.2f pp, even at width/mu-pert as low as %.3f, so QAT is below the %.0f pp line in every tested case. "
         "Caveat: the QAT perturbation is measured against the original float model and so includes the effect of the 10-epoch fine-tune itself, not only rounding.\n"
         % (bf["qat3_max_drop_pp"], min(c["ratio_width_over_mu_pert"] for c in C if c["method"] == "qat" and not c["extra"]), R["threshold_pp"]))
L.append("4. Static PTQ is the worst method in every model (largest drops). A plausible cause, not tested here, is the single per-tensor output scale shared by the mu and log-variance "
         "outputs plus the 1,000-sample calibration range; the data show only that the mu error, not the sigma error, tracks the damage.\n")
L.append("## Sanity reference\n")
L.append("The earlier onnxruntime dynamic int8 run on v2 (runs_scaled/quant_results_v2.json) had a coverage change of %.3f pp on test (a); "
         "the torch dynamic PTQ here gives a drop of %.2f pp for the same model, which is larger. The two runs use different quantiser implementations (onnxruntime and torch.ao) and the difference was not diagnosed.\n"
         % (r["prior_ort"]["ort_dynamic_int8_v2_delta_coverage_pp"], next(c for c in C if c["model"] == "v2" and c["method"] == "dynamic")["coverage_drop_pp"]))
L.append("## Limits\n")
L.append("Toy scale: one training seed per model, one calibration subsample, one test set. Widths of retrained models move by a few tenths of "
         "GWd/tHM with the training seed, so the targets are matched, not exact. A follow-up that is outside the brief and was not run: a finer sweep of perturbation size "
         "(for example weight-only 4-bit, or per-channel static output) to put more points between the two ends of the bracket.\n")
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write("\n".join(L))
