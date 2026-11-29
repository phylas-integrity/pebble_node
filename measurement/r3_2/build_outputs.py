"""Assemble table1_compare.csv and results_R3_2.json from table1_baseline.json and ablations.json (no model run)."""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__))
B = json.load(open(os.path.join(H, 'table1_baseline.json')))
A = json.load(open(os.path.join(H, 'ablations.json')))
S1 = json.load(open(os.path.join(H, 'stage1_done.json')))
AT = json.load(open(os.path.join(H, 'attribution_data.json')))
LO, HI = 0.7, 1.4
F1 = A['F1_background_continuum_only_omega_unchanged']
rows = []
for k, v in B['lines'].items():
    rows.append(dict(line=v['nuclide'] + ' ' + str(v['energy_keV']) + ' keV', energy_keV=v['energy_keV'], paper_counts=v['paper_counts'],
                     sim_before=v['sim_counts'], ratio_before=v['ratio'], sim_after=F1['counts'][k], ratio_after=F1['ratios'][k]))
bk = B['background']
rows.append(dict(line='background 646-676 keV', energy_keV=661.0, paper_counts=bk['paper_counts'], sim_before=bk['sim_counts'], ratio_before=bk['ratio'],
                 sim_after=F1['counts']['background_continuum_plus_ambient'], ratio_after=F1['ratios']['background_continuum_only']))
for r in rows:
    r['in_band'] = LO <= r['ratio_after'] <= HI
    r['setup_difference_citation'] = ''
rows[-1]['setup_difference_citation'] = ''   # in band by the definition fix F1; no citation needed
cols = ['line', 'energy_keV', 'paper_counts', 'sim_before', 'ratio_before', 'sim_after', 'ratio_after', 'in_band', 'setup_difference_citation']
with open(os.path.join(H, 'table1_compare.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
bad = [r for r in rows if not r['in_band'] and not r['setup_difference_citation']]
worst = max(rows, key=lambda r: r['ratio_after'])
res = dict(scale='toy', task='R3.2', band=[LO, HI],
           ratios_before={r['line']: r['ratio_before'] for r in rows}, ratios_after={r['line']: r['ratio_after'] for r in rows},
           worst_ratio_before=max(r['ratio_before'] for r in rows), worst_ratio_after=worst['ratio_after'], worst_line_after=worst['line'],
           n_lines=len(rows), n_in_band_after=sum(r['in_band'] for r in rows), n_unresolved=len(bad),
           verdict='passed' if not bad else 'failed: short-lived to Cs-137 activity ratio at discharge (irradiation history); I-132/Te-132 chain largest',
           dominant_term=dict(name='short-lived to Cs-137 activity ratio at discharge', model_over_paper_rel_cs137=AT['model_over_paper_rel_to_cs137'],
                              i132_over_nb97=AT['ratio_i132_over_nb97_model_over_paper']),
           fixes_applied=['F1 background definition: continuum plus ambient only (neighbouring I-132 photopeaks are peaks, not background)'],
           fixes_rejected_as_ablation=['A1a', 'A1b', 'A1c common normalisation (T1.3 relative uncertainty leaves its band; shape misfit remains)'],
           diagnostics_not_applied=['D1 last-pass irradiation (parameters not cited)', 'D2 200 MWth (pebble count not in extract)'],
           t13_part1_rel_uncertainty_pct=dict(before=S1['rsd_before']['rsd_pct'], after_applied_fixes=S1['rsd_before']['rsd_pct'],
                                              band=[4.33, 9.75], if_normalisation_A1a=A['A1a_common_scale_geometric_midrange']['rsd']['rsd_pct'],
                                              if_normalisation_A1b=A['A1b_common_scale_cs137_anchor']['rsd']['rsd_pct'],
                                              if_normalisation_A1c=A['A1c_cs137_anchor_deadtime_iterated']['rsd']['rsd_pct']),
           spectrum_model='unreconciled' if bad else 'reconciled',
           files_changed_outside_r3_2=['tests/test_R3_2.py'], gen_spectra_modified=False, inventory_csv_modified=False, response_npz_modified=False)
json.dump(res, open(os.path.join(H, 'results_R3_2.json'), 'w'), indent=1)
print(res['verdict'], res['worst_ratio_after'])
