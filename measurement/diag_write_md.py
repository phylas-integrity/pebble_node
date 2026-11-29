"""writes measurement/diag_attribution.md from diag_nabielek.json (every number comes from the JSON)."""
import json
import os
H = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(H, 'diag_nabielek.json')))
r, d, rp, g, pk, ab = J['result'], J['detector'], J['replicates'], J['gates'], J['peak'], J['ablation']
f = lambda x, n=2: ('%.' + str(n) + 'f') % x
L = []
L.append('# T1.3 diagnosis B2: attribution of the Nabielek-case uncertainty\n')
L.append('Source of every number: measurement/diag_nabielek.json (script measurement/diag_nabielek.py). Case: HPGe, 9.2 FIMA percent, 55 h, 10 s, 4096 bins, paper least-squares estimator.\n')
L.append('## B1 summary\n')
L.append('- Incident rate %s cps, live fraction %s, recorded rate %s cps (tau %s us).' % (f(d['incident_rate_all_energies_cps'], 0), f(d['live_fraction'], 3), f(d['recorded_rate_cps'], 0), f(d['tau_us'], 0)))
L.append('- Net Cs-137 photopeak %s counts; expected fitted estimate %s counts (ratio %s).' % (f(pk['net_cs137_photopeak_counts_all_bins'], 1), f(r['expected_estimate_counts'], 1), f(r['estimate_over_true_photopeak'], 3)))
L.append('- Analytic relative uncertainty of the net peak %s percent (Nabielek %s percent, ratio %s). Implied burnup uncertainty %s percent with the full-chain slope %s (ratio %s).' % (f(r['rsd_net_peak_analytic_pct']), f(r['nabielek_pct'], 1), f(r['ratio_to_nabielek']), f(r['burnup_rsd_pct_full_chain_slope']), f(r['dlnN_dlnB_full_chain'], 3), f(r['ratio_burnup_to_nabielek'])))
L.append('- %d Poisson replicates: net-peak relative SD %s percent (analytic %s; sampling precision of an SD from %d draws is %s percent), inferred burnup relative SD %s percent.\n' % (rp['n'], f(rp['rsd_net_pct']), f(rp['analytic_rsd_pct']), rp['n'], f(rp['statistical_precision_of_sd_pct'], 1), f(rp['burnup_rsd_pct'])))
L.append('## Ablation (each term switched off one at a time; exact analytic variance of the linear estimator)\n')
L.append('| term switched off | relative uncertainty (percent) | change (percentage points) |')
L.append('|---|---|---|')
for x in ab['rows']:
    L.append('| %s | %s | %s |' % (x['term_switched_off'], f(x['rsd_pct']), f(x['delta_pct_points'])))
L.append('')
L.append('## Attribution\n')
L.append('The dominant term is the counting statistics of the Cs-137 peak itself. With only the Cs-137 photopeak present the uncertainty is still %s percent, so removing everything else lowers the figure by only the amount in the last table column. The photopeak has %s counts, whose pure Poisson floor is below the fit result because the five-column fit also pays for the neighbouring lines it must separate.' % (f(ab['rows'][8]['rsd_pct']), f(pk['net_cs137_photopeak_counts_all_bins'], 1)))
L.append('Second: dead time (%s percentage points), the cost of the live fraction %s. Third: the interferers in the fit (%s points removed from data and fit). The Compton continuum of the pebble lines is negligible here (%s points) and so is the ambient background. Sensitivity (fixed at 1.0 in the acceptance case) and the inventory interpolation (%s percent bound, deterministic) add no variance.' % (f(ab['rows'][1]['delta_pct_points']), f(d['live_fraction'], 3), f(ab['rows'][6]['delta_pct_points']), f(ab['rows'][3]['delta_pct_points']), f(J['inventory_interp_check']['rel_diff_pct'], 4)))
L.append('Note on the toy dataset: it draws a lognormal sensitivity with sigma %s, which adds %s percent in quadrature and gives %s percent; that is not part of the Nabielek statistical comparison.\n' % (f(ab['toy_set_sensitivity_sigma']), f(ab['toy_set_sensitivity_sigma'] * 100, 0), f(ab['rsd_with_toy_sensitivity_quadrature_pct'])))
L.append('## Direction of the difference\n')
L.append('The simulated uncertainty is too LARGE versus Nabielek by a factor %s (net peak) and %s (burnup), both inside the two-sided band %s to %s percent. It is not a failure of the acceptance band.\n' % (f(r['ratio_to_nabielek']), f(r['ratio_burnup_to_nabielek']), f(r['band_lo_pct']), f(r['band_hi_pct'])))
L.append('## Caveat: the pass is partly a cancellation\n')
L.append('Table-1 ratios (model over paper): ' + ', '.join('%s %s' % (k, f(v)) for k, v in J['table1_ratios'].items() if k != 'live_fraction' ) + '. The generator has %s times the paper Cs-137 counts, which lowers the relative error, and far more I-132 and Nb-97, which raise it. The paper scaling 0.66 over sqrt(N) gives %s percent for the model count and %s percent for 103 counts; at 103 counts a pure Poisson peak would be above the paper figure, so the paper relative error is not a plain counting error of Table-1 N. It is recorded, not tuned.\n' % (f(J['table1_ratios']['cs137']), f(r['paper_approx_0p66_over_sqrt_N_model_pct']), f(r['paper_approx_0p66_over_sqrt_103_pct'])))
L.append('## B3 gates\n')
L.append('F1 triggers only if the incident rate is above 50 kcps or the live fraction below %s: incident %s cps, live %s, so F1 and F2 are not triggered (cross-checks for the record: omega over the S6 factor %s; model incident rate at the S5 conditions %s cps against the cited %s cps, with no steel attenuator modelled). F3 and F4 are not implicated (continuum change %s points, interferers %s points). F5: the comparison is like with like (Nabielek one-sigma statistical uncertainty of the Cs-137 amplitude against the simulated one-sigma fit uncertainty; the burnup figure adds the slope). No generator change was made.' % (f(g['live_threshold'], 1), f(g['incident_rate_cps'], 0), f(g['live_fraction'], 3), f(g['omega_over_S6_1e8'], 4), f(g['S5_model_rate_at_88p41_gwd_100h_cps'], 0), f(g['S5_cited_rate_with_1in_SS_cps'], 0), f(ab['rows'][3]['delta_pct_points']), f(ab['rows'][5]['delta_pct_points'])))
open(os.path.join(H, 'diag_attribution.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
