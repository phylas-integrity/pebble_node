"""Generate td6/REPORT.md from results_TD_6.json (all numbers formatted from the JSON)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(HERE, "results_TD_6.json")))
pc = lambda x: f"{100 * x:.1f}"
g = lambda x: "-" if x is None else f"{x:.3g}"
fl = lambda b: "FAIL" if b else "ok"
L = []
w = L.append
f = r["float32"]
w("# TD.6 Quantisation sweep of the seismic building model (second domain for Study A, toy scale)\n")
w("## Question and setup\n")
w(f"Does the T5.1/T5.2 finding (fixed-point rounding of the posterior MLP erodes the 90% coverage, and the damage is set by the mu perturbation against sigma) repeat on the building model, seismic MLP 23-64-64-2? Sets: test_in odd half and test_ood. Float32 coverage: test_in {pc(f['test_in']['coverage90'])} percent, test_ood {pc(f['test_ood']['coverage90'])} percent (RMSE {f['test_in']['rmse']:.4f} and {f['test_ood']['rmse']:.4f}). Pre-registration: seismic/td6/prereg.md, written before any fixed-point variant was evaluated.\n")
w(f"Toolchain: {r['toolchain']}. Real hls4ml conversion and bit-accurate C simulation, built the same way as T5.2; no numpy emulation was needed (emulation_used = {r['emulation_used']}). The reference ap_fixed<32,12> gives test_in coverage {pc(r['ref_hls_ap_fixed_32_12']['test_in']['coverage90'])} percent against float32 {pc(f['test_in']['coverage90'])} percent.\n")
w(f"Ratio definitions (identical to T5.1): ratio_sigma = float mean 90% width / RMS sigma perturbation; ratio_mu = float mean width / RMS mu perturbation; in addition u = |mu_q - mu_f| / sigma_f per record, reported as maximum and median. Drop = float coverage minus quantised coverage in pp. The inputs are the z-scored features; |z| reaches {r['input_abs_z_max']['test_in']:.1f} in test_in and {r['input_abs_z_max']['test_ood']:.1f} in test_ood, which the integer widths of 2 to 4 bits do not hold.\n")
for k, nm in (("test_in", "test_in (odd half)"), ("test_ood", "test_ood")):
    w(f"## {nm}\n")
    w("| type | bits | coverage (%) | bootstrap 95% CI (%) | drop (pp) | RMSE | max u | median u | ratio_sigma | ratio_mu | C2 drop | C1 band | C1p two-sided |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for key, v in r["types"].items():
        x = v[k]
        w(f"| {v['type']} | {v['total_bits']} | {pc(x['coverage90'])} | [{pc(x['coverage90_boot95ci'][0])}, {pc(x['coverage90_boot95ci'][1])}] | {x['coverage_drop_pp']:.1f} | {x['rmse']:.4f} | {g(x['max_abs_mu_pert_over_sigma'])} | {g(x['median_abs_mu_pert_over_sigma'])} | {g(x['ratio_sigma'])} | {g(x['ratio_mu'])} | {fl(x['fails_drop_C2'])} | {fl(x['fails_band_literal_C1'])} | {fl(x['fails_twosided_C1p'])} |")
    w("")
ff = r["first_fail"]
c1p = r["narrowest_passing_C1p"]
n = r["narrowest_passing_C2"]
w("## Verdict under the pre-registered rule\n")
w(f"- Plain ap_fixed (AP_TRN, AP_WRAP), walking from wide to narrow in the five requested widths: the first failing width on C2 is {ff['trn_wrap']['test_in']['fails_drop_C2']} bits on test_in and {ff['trn_wrap']['test_ood']['fails_drop_C2']} bits on test_ood, already at ap_fixed<16,6>, the same first-failure width as T5.2 on the burnup model. In the supplementary widths the plain family recovers at {c1p['test_in/trn_wrap_family_incl_supp']['total_bits']} bits on test_in and {c1p['both_sets/trn_wrap_family_incl_supp']['total_bits']} bits on both sets.")
w(f"- AP_RND, AP_SAT: the first failing width on C2 is {ff['rnd_sat']['test_in']['fails_drop_C2']} bits on both sets; narrower than that coverage moves the other way (wide intervals from the saturated log-variance), so C2 alone passes degenerate types.")
w("- C1 as written (band 87 to 93 percent) fails for every type, including the float model, because the float coverage on test_in is outside the band. It is uninformative here. C1p (two-sided, within 3 pp of float) is the operative companion rule.\n")
w("## Narrowest type keeping coverage within the rule\n")
w("| rule | scope | type | bits | test_in coverage (%) | test_in max u | test_in median u | test_ood coverage (%) | test_ood median u |\n|---|---|---|---|---|---|---|---|---|")
for key, v in c1p.items():
    if v is None:
        w(f"| C1p | {key} | none | - | - | - | - | - | - |")
        continue
    a, b = v["test_in"], v["test_ood"]
    w(f"| C1p | {key} | {v['type']} | {v['total_bits']} | {pc(a['coverage90'])} | {g(a['max_abs_mu_pert_over_sigma'])} | {g(a['median_abs_mu_pert_over_sigma'])} | {pc(b['coverage90'])} | {g(b['median_abs_mu_pert_over_sigma'])} |")
for key, v in n.items():
    if key.endswith("all_types") and v:
        a = r["types"][v["type_key"]]
        w(f"| C2 only | {key} | {v['type']} | {v['total_bits']} | {pc(a['test_in']['coverage90'])} | {g(a['test_in']['max_abs_mu_pert_over_sigma'])} | {g(a['test_in']['median_abs_mu_pert_over_sigma'])} | {pc(a['test_ood']['coverage90'])} | {g(a['test_ood']['median_abs_mu_pert_over_sigma'])} |")
bs = c1p["both_sets/all_types"]
w(f"\nThe narrowest type within the rule on both sets is {bs['type']} ({bs['total_bits']} bits): test_in coverage {pc(bs['test_in']['coverage90'])} percent, RMSE {bs['test_in']['rmse']:.4f}, max |mu pert| / sigma {g(bs['test_in']['max_abs_mu_pert_over_sigma'])} and median {g(bs['test_in']['median_abs_mu_pert_over_sigma'])}. The C2-only rule (one-sided, as pre-registered) would pick the {n['test_in/all_types']['total_bits']}-bit saturating type at {pc(r['types'][n['test_in/all_types']['type_key']]['test_in']['coverage90'])} percent coverage, but that type has an RMSE of {r['types'][n['test_in/all_types']['type_key']]['test_in']['rmse']:.4f} against the float {f['test_in']['rmse']:.4f}; it covers by being wide, not by being right, which is why C1p is reported as the operative rule. On test_ood the float model is already at {pc(f['test_ood']['coverage90'])} percent, so coverage there is a statement about the quantiser against a mis-calibrated float baseline.\n")
w("## T5.1 statements as they apply\n")
for k in ("test_in", "test_ood"):
    t = r["t51_rule"][k]
    w(f"- {k}: over {t['n_types']} types, {t['n_drop_gt_3pp']} drop by more than 3 pp. Spearman between ratio_sigma and the drop {t['spearman_ratio_sigma_vs_drop']:.3f}, between ratio_mu and the drop {t['spearman_ratio_mu_vs_drop']:.3f}. Largest ratio_sigma with a drop above 3 pp: {g(t['ratio_sigma']['largest_ratio_with_drop_gt_3pp'])}; smallest ratio_sigma above it with a drop at or below 3 pp: {g(t['ratio_sigma']['smallest_ratio_above_with_drop_le_3pp'])}; monotone threshold exists: {t['ratio_sigma']['monotone_threshold_exists']}. For ratio_mu: {g(t['ratio_mu']['largest_ratio_with_drop_gt_3pp'])} and {g(t['ratio_mu']['smallest_ratio_above_with_drop_le_3pp'])}; monotone threshold exists: {t['ratio_mu']['monotone_threshold_exists']}.")
w("\nAs in T5.1, no single threshold on either ratio separates passing from failing types across the whole sweep; the bracket values above are a bracket, not a calibrated threshold. A small ratio does not imply a large drop for the saturating narrow types, because they cover through inflated sigma.\n")
w("## Acceptance (adapted from T5.1 and T5.2)\n")
a = r["acceptance"]
w(f"A1 float32 coverage reproduced to 1e-9: {a['A1_float32_reproduced_1e-9']}; reference ap_fixed<32,12> within 0.002 of float on test_in: {a['A1_ref_32_12_within_0.002_test_in']}; A2 all ten requested types simulated on both sets with finite perturbations: {a['A2_all_types_both_sets_finite_perturbations']}; A3 verdict flags follow the criteria: {a['A3_flags_follow_criteria']}; A4 ratios follow their definitions: {a['A4_ratios_follow_definitions']}. Passed: {a['passed']}. A failed calibration at a width is a result, not a failed acceptance, as in T5.2.\n")
w("## Figures\n")
w("figs/coverage_vs_bits.png (coverage against total bits per family and set) and figs/drop_vs_pert_over_sigma.png (coverage drop against the median |mu pert| / sigma), both generated from results_TD_6.json by analyze.py.\n")
w("## Limits\n")
w("One trained model, odd-half test_in records only (bootstrap intervals are wide), deterministic quantisers, the input cast to the model type inside the generated code. The model was not retrained for fixed point and the features were not rescaled to fit the narrow integer widths. Toy scale, simulated data.\n")
open(os.path.join(HERE, "REPORT.md"), "w", encoding="utf-8").write("\n".join(L))
