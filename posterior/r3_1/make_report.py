import json, os
D = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(f"{D}/results_R3_1.json"))
L = ["# R3.1 report: hybrid CNN", "", "Scale: toy. Spectrum model: unreconciled. Design: DESIGN.md (written before any result). All numbers come from results_R3_1.json.", "",
     "Inputs added at FC: the four T2.1 scalars (asinh Cs-137 rate, asinh Cs-134 rate, 1/sqrt n137, 1/sqrt n134), plus pass/10 as a recorded deviation (see DESIGN.md). Parameters: %d." % R["params"], "",
     "| s | n rows | coverage | 95% CI | in band | NLL | T2.1 NLL | RMSE |", "|---|---|---|---|---|---|---|---|"]
for s, v in R["per_sensitivity"].items():
    L.append("| %s | %d | %.4f | [%.4f, %.4f] | %s | %.4f | %.4f | %.4f |" % (s, v["n_rows"], v["coverage"], *v["coverage_ci95"], v["in_band"], v["nll"], R["t2_1_per_sensitivity_nll"][s], v["rmse"]))
L += ["", "Mean NLL over the five sets: %.4f. Reference (T2.1 mean, same averaging): %.4f. Delta: %.4f. Tolerance: %.2f. T2.2 attempt 3 mean NLL: %.4f." % (
      R["mean_nll_over_five"], R["reference_nll"], R["delta_to_reference"], R["tolerance"], R["t2_2_attempt3_mean_nll"]), "",
      "Verdict: %s" % R["verdict"], ""]
L.append("T2.2b is to be opened." if R["open_T2_2b"] else "T2.2b is not opened by this rule.")
L += ["", "Training: best epoch %d of %d, train time %.0f s." % (R["train"]["best_epoch"], R["train"]["epochs_run"], R["train"]["train_seconds"])]
open(f"{D}/REPORT.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
