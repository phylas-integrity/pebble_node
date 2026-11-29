"""Generate td1/REPORT.md from results_TD_1.json (every number is formatted from the JSON)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(HERE, "results_TD_1.json")))
o, nf, tr, rc = r["overall"], r["noise_floor"], r["training"], r["recalibration"]
od = o["test_in_odd"]
pc = lambda x: f"{100 * x:.1f}"
f3 = lambda x: f"{x:.3f}"
L = []
w = L.append
w("# TD.1 Over-coverage diagnosis of the seismic toy posterior (toy scale, report only)\n")
w("## Question\n")
w(f"The nominal 90% central Gaussian interval of the seismic MLP 23-64-64-2 covers {pc(od['coverage90'])} percent of the {od['n']} odd-indexed test_in records (results_seismic.md). Where does the extra coverage come from? All numbers below are on that same odd half unless stated; the model is seismic_toy/ml/model.pt, untouched.\n")
w("## Result in one paragraph\n")
w(f"The predicted sigma is too large by a uniform factor. Mean predicted sigma over RMSE is {f3(od['ratio_mean_sigma_over_rmse'])} (RMS sigma over RMSE {f3(od['ratio_rms_sigma_over_rmse'])}); the RMS of the standardised residual is {f3(od['rms_z'])}, so a Gaussian with that scale would cover {pc(od['coverage90_if_gaussian_with_rms_z'])} percent, and the robust scale of the residual is smaller still ({f3(od['robust_std_z'])}; excess kurtosis {f3(od['kurtosis_excess_z'])}, a heavy-tailed residual). The excess is not located in the undamaged records and is not set by the sensor-noise floor. It is present on the training sets ({pc(o['train_kb1e9']['coverage90'])} percent and {pc(o['train_kb3e9']['coverage90'])} percent coverage, sigma over RMSE {f3(o['train_kb1e9']['ratio_mean_sigma_over_rmse'])} and {f3(o['train_kb3e9']['ratio_mean_sigma_over_rmse'])}) and on val ({pc(o['val']['coverage90'])} percent), so it is a property of the fitted variance head at the early-stopping point, not of the test split. A single temperature fitted on the even half brings the odd-half coverage to {pc(rc['even_to_odd']['T_nll_rms_z']['coverage90'])} percent.\n")
w("## Sigma against the empirical residual scale\n")
w("| set | n | RMSE | mean sigma | sigma/RMSE (mean) | sigma/RMSE (RMS) | RMS z | robust std z | excess kurtosis z | coverage (%) |\n|---|---|---|---|---|---|---|---|---|---|")
for k, nm in (("test_in_odd", "test_in odd (headline)"), ("test_in_even", "test_in even"), ("test_in_all", "test_in all"), ("val", "val"), ("train_kb1e9", "train k_b 1e9"), ("train_kb3e9", "train k_b 3e9")):
    b = o[k]
    w(f"| {nm} | {b['n']} | {b['rmse']:.4f} | {b['mean_sigma']:.4f} | {f3(b['ratio_mean_sigma_over_rmse'])} | {f3(b['ratio_rms_sigma_over_rmse'])} | {f3(b['rms_z'])} | {f3(b['robust_std_z'])} | {b['kurtosis_excess_z']:.2f} | {pc(b['coverage90'])} |")
w("\nBy true-damage bin and by storey (odd half). Excess hits are hits minus 0.9 n; the share is the group's excess hits over the total excess hits of the half (total excess hits {:.1f}, from {} hits).\n".format(r["total_excess_hits_odd"], r["n_hits_odd"]))
w("| group | n | sigma/RMSE (RMS) | RMS z | coverage (%) | excess hits | share of total excess (%) |\n|---|---|---|---|---|---|---|")
for sec, key in (("d bin", "by_d_bin"), ("storey j", "by_storey")):
    for k, b in r[key].items():
        w(f"| {sec} {k} | {b['n']} | {f3(b['ratio_rms_sigma_over_rmse'])} | {f3(b['rms_z'])} | {pc(b['coverage90'])} | {b['excess_hits']:.1f} | {100 * b['share_of_total_excess_hits']:.0f} |")
u = r["undamaged_split"]
w(f"\nUndamaged records (d = 0, n = {u['d0']['n']}): coverage {pc(u['coverage_d0_only'])} percent, share of the excess {100 * u['d0']['share_of_total_excess_hits']:.0f} percent. With them removed the coverage is {pc(u['coverage_if_d0_records_removed'])} percent. The undamaged records (n = {u['d0']['n']} of {od['n']}) therefore do not concentrate the over-coverage (removing them leaves it unchanged); every damage bin and storey is at or above 90 percent, with the largest sigma/RMSE in the middle bins (0.1 to 0.3) and in storeys 1 to 4.\n")
w("## Sensor-noise floor\n")
w(f"Each odd record was regenerated from its seed with the sensor noise switched off (in process, seismic_toy untouched; the stored minus clean base trace has relative RMS {nf['stored_minus_clean_base_rel_rms_median']:.4f}, the 0.02 of params.py), and the noise redrawn {nf['n_noise_reps']} times with seed {nf['seed']}. The spread of the network mean over those draws is the noise-induced sd of mu.\n")
w(f"- RMS noise-induced sd of mu: {nf['rms_noise_induced_mu_sd']:.4f}, against an RMSE of {nf['rmse_noisy_mu_vs_y']:.4f}: noise accounts for {pc(nf['var_share_noise_of_resid_ms'])} percent of the residual mean square.")
w(f"- RMS predicted sigma is {f3(nf['ratio_rms_sigma_over_rms_noise_sd'])} times the RMS noise sd (median per-record ratio {f3(nf['median_ratio_sigma_over_noise_sd'])}); sigma is below the noise sd for {pc(nf['frac_records_sigma_below_noise_sd'])} percent of records. Sigma is not sitting on the noise floor, it is far above it.")
w(f"- An interval of mu plus or minus 1.645 noise sd covers {pc(nf['coverage_noise_only_interval_mu_pm_z_sd'])} percent: the noise floor alone is too narrow, so the error of mu is dominated by something other than the 2 percent sensor noise (feature compression and model error).")
w(f"- Undamaged versus damaged: RMS sigma {nf['rms_sigma_d0']:.4f} against {nf['rms_sigma_d_gt0']:.4f}; RMSE {nf['rmse_d0']:.4f} against {nf['rmse_d_gt0']:.4f}; noise sd {nf['rms_noise_sd_d0']:.4f} against {nf['rms_noise_sd_d_gt0']:.4f}.")
w(f"Caveat: the network never saw noise-free inputs; its prediction on them has RMSE {nf['rmse_noise_free_mu_vs_y']:.4f}, so the noise-free path is outside the training distribution and is used here only to define the noise draws, not as a bias estimate.\n")
w("## Early stopping and the NLL fit\n")
w(f"The training recipe was replayed with the same code, seed and thread settings ({tr['epochs_run']} epochs, best epoch {tr['best_epoch']}; matches the published run: {tr['replay_matches_published']}). Per-epoch ratios (mean sigma over RMSE) and 90% coverage:\n")
w("| epoch | train sigma/RMSE | val sigma/RMSE | val cov (%) | test odd sigma/RMSE | test odd cov (%) | val NLL |\n|---|---|---|---|---|---|---|")
for e in (1, 5, 10, tr["best_epoch"], 25, tr["epochs_run"]):
    x = tr["per_epoch"][e - 1]
    w(f"| {x['epoch']} | {f3(x['train_ratio_mean_sigma_over_rmse'])} | {f3(x['val_ratio'])} | {pc(x['val_cov90'])} | {f3(x['test_odd_ratio'])} | {pc(x['test_odd_cov90'])} | {x['val_nll']:.3f} |")
w(f"\nSigma starts far too wide (epoch 1 ratio {f3(tr['per_epoch'][0]['train_ratio_mean_sigma_over_rmse'])}) and contracts as training proceeds; the saved model is the validation-NLL minimum at epoch {tr['best_epoch']}, where the ratio is still {f3(tr['at_best_epoch']['train_ratio_mean_sigma_over_rmse'])} on the training data itself. Validation NLL then rises while the training NLL keeps falling, so the stop arrives before the variance head has contracted to the residual scale. At epoch {tr['epochs_run']} (what training would have produced without a patience stop at that point) the test-odd ratio is {f3(tr['at_last_epoch']['test_odd_ratio'])} and the coverage {pc(tr['at_last_epoch']['test_odd_cov90'])} percent; the test numbers in this table are diagnostic and were not used to choose anything. The dominant cause is an under-contracted variance head at the early-stopping point; on the heavy-tailed residual, the mean-square (Gaussian NLL) scale is also larger than the central scale of the residual (RMS z {f3(od['rms_z'])} against robust {f3(od['robust_std_z'])}), which keeps the 90 percent interval wide even where the scale is matched.\n")
w("## Single-temperature recalibration (fit on even, evaluate on odd)\n")
w("sigma is multiplied by one scalar T fitted on the even-indexed test_in records (T4.1's split) and evaluated on the odd-indexed ones. T_nll is the NLL-optimal temperature (RMS of the even-half z); T_q90 is the 90th percentile of |z| over 1.645.\n")
w("| variant | T | odd coverage (%) | bootstrap 95% CI (%) | mean 90% width | NLL | max calibration gap |\n|---|---|---|---|---|---|---|")
u0 = rc["even_to_odd"]["uncalibrated"]
w(f"| uncalibrated | 1 | {pc(u0['coverage90'])} | - | {f3(u0['mean_width90'])} | {f3(u0['nll'])} | {f3(u0['max_abs_calib_gap'])} |")
for k in ("T_nll_rms_z", "T_q90"):
    b = rc["even_to_odd"][k]
    w(f"| {k} | {f3(b['T'])} | {pc(b['coverage90'])} | [{pc(b['coverage90_boot95ci'][0])}, {pc(b['coverage90_boot95ci'][1])}] | {f3(b['mean_width90'])} | {f3(b['nll'])} | {f3(b['max_abs_calib_gap'])} |")
sw = rc["odd_to_even_swap"]
w(f"\nSwap check (fit on odd, evaluate on even): T_nll {f3(sw['T_nll_rms_z']['T'])} gives {pc(sw['T_nll_rms_z']['coverage90'])} percent, T_q90 {f3(sw['T_q90']['T'])} gives {pc(sw['T_q90']['coverage90'])} percent, uncalibrated {pc(sw['uncalibrated']['coverage90'])} percent. The temperature that would give exactly 90 percent on the odd half is {f3(r['T_for_exact_90_on_odd_diagnostic'])} (diagnostic). With 250 records per half, the two halves differ by several points, so the recalibrated coverage is {pc(rc['even_to_odd']['T_nll_rms_z']['coverage90'])} percent with a CI that spans the nominal 90. The recalibration narrows the interval from {f3(u0['mean_width90'])} to {f3(rc['even_to_odd']['T_nll_rms_z']['mean_width90'])} and improves NLL.\n")
w("## Limits\n")
w("One trained model (one seed), 250 records per half, noise draws 30 per record, the recalibration is one scalar. The sets are simulated; no measured data. The ratio and coverage figures differ across halves by sampling noise of a few points (see the even row).\n")
open(os.path.join(HERE, "REPORT.md"), "w", encoding="utf-8").write("\n".join(L))
