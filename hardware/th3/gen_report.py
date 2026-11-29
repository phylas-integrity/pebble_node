"""Generate REPORT.md from results_TH_3.json (every number is formatted from the JSON)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(H, "results_TH_3.json")))
f = lambda x: repr(round(x, 4))
L = []
a = L.append
a("# TH.3: bit-flip fault injection in the fixed-point v2 MLP")
a("")
a("Scale: toy. Model: the v2 amortised-posterior MLP of T5.2 (3-64-64-2, ReLU, %d parameters) in %s." % (R["n_params"], R["fixed_point_type"]))
a("")
a("## Method")
a("Type choice: %s. The model is emulated bit-exactly in numpy (integer arithmetic: product, accumulator, bias and result all cast to the type with round-to-nearest and saturation, as the generated hls4ml code does). Stored bits: %d weights and %d biases, %d bits each, %d bits in total. A fault set is k distinct bit positions drawn uniformly over all stored bits and flipped in the two's-complement code (seed %d, %d sets per k)." % (R["type_choice"], R["n_weight_params"], R["n_bias_params"], R["type_total_bits"], R["total_stored_bits"], R["seed"], R["sets_per_k"]))
a("Metric: %s. Held-out set: %s, %d passes. Threshold %s." % (R["coverage_definition"], R["heldout"], R["n_heldout"], R["threshold"]))
a("")
a("## Emulator check")
e = R["emulator_vs_t5_2"]
a("Against the saved T5.2 hls4ml C-sim predictions for the same type on all %d held-out inputs: max absolute difference in mu %s, in log-variance %s, mismatching rows %d. Emulated no-fault coverage %s, T5.2 value %s." % (e["n"], e["max_abs_mu_diff"], e["max_abs_lv_diff"], e["n_mismatch"], f(e["coverage90_emulated"]), f(e["coverage90_t5_2"])))
a("")
a("## C-sim cross-check")
c = R["csim_cross_check"]
a("Three fault sets (independent draws, seed %d) were pushed through a rebuilt hls4ml %s C simulation (same toolchain as T5.2) and compared with the emulator on all held-out rows." % (c["fault_set_seed"], c["hls4ml_minor"]))
a("")
a("| set | k | max abs diff mu | max abs diff log-variance | mismatching rows |")
a("|---|---|---|---|---|")
for s in c["sets"]:
    a("| %s | %d | %s | %s | %d |" % (s["set"], s["k"], s["max_abs_mu_diff"], s["max_abs_lv_diff"], s["n_mismatch"]))
a("")
a("## Coverage versus number of flips")
a("")
a("| k | median | 5th percentile | 95th percentile | fraction of sets below 0.85 |")
a("|---|---|---|---|---|")
for k in R["ks"]:
    p = R["per_k"][str(k)]
    a("| %d | %s | %s | %s | %s |" % (k, f(p["median"]), f(p["p05"]), f(p["p95"]), f(p["frac_below_0p85"])))
a("")
a("![coverage vs k](figs/cov_vs_k.png)")
a("")
b = R["bits_to_85"]
if b is None:
    a("Bits to 85 percent coverage: not reached; the median coverage stays at or above %s for every k up to %d." % (R["threshold"], R["ks"][-1]))
else:
    a("Bits to 85 percent coverage: %d (smallest k whose median coverage is below %s); 5th to 95th percentile at that k: %s to %s." % (b, R["threshold"], f(R["bits_to_85_band_p05_p95"][0]), f(R["bits_to_85_band_p05_p95"][1])))
a("The no-fault coverage of this type is %s, so the margin to the threshold is small before any fault." % f(R["baseline_coverage90_no_fault"]))
a("")
a("## k = 1 split by bit position")
a("Bit classes: sign %s; integer %s; fraction %s." % (R["bit_classes"]["sign"], R["bit_classes"]["integer"], R["bit_classes"]["fraction"]))
a("")
a("| class | stratified sets | median | 5th | 95th | min | fraction below 0.85 | uniform-set count | uniform-set median |")
a("|---|---|---|---|---|---|---|---|---|")
for cl in ("sign", "integer", "fraction"):
    s = R["k1_by_bit_class_stratified"][cl]; u = R["k1_by_bit_class_uniform_sets"][cl]
    a("| %s | %d | %s | %s | %s | %s | %s | %d | %s |" % (cl, s["n_sets"], f(s["median"]), f(s["p05"]), f(s["p95"]), f(s["min"]), f(s["frac_below_0p85"]), u["n_sets"], f(u["median"]) if u["n_sets"] else "none"))
a("")
a("Stratified sets draw the parameter uniformly and the bit uniformly within the class (200 per class), so the class rows have equal sample size; the uniform-set columns are the k = 1 sets of the main table split by the class of the flipped bit.")
a("")
a("## Files")
a("emu.py (emulator), run.py (campaign), csim.py (C-sim cross-check), analyze.py, gen_report.py, results_TH_3.json, csim_check.json, figs/cov_vs_k.png, part_*.npz (raw per-set coverage and bit positions).")
open(os.path.join(H, "REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
