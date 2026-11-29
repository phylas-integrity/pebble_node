"""Regenerates per_nuclide.json, history.json, inventory_evidence.md. Run from repo root: python measurement/inventory_evidence/build.py"""
import json, re, sys, os
import pypdf
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace(chr(92), '/') + '/'
sys.path.insert(0, R)
O = R + 'measurement/inventory_evidence/'
os.makedirs(O, exist_ok=True)
def norm(s): return re.sub(r'\s+', ' ', s.replace('\u2019', "'")).replace(' -', '-').strip()
def pages(f): return [norm(p.extract_text() or '') for p in pypdf.PdfReader(R + f).pages]
orn = pages('logs/ST.2/ornl_spr_2023_2988.pdf'); nab = pages('measurement/refs/Nabielek_Liu_Liu_HTR2018-0034.pdf')
def find(pg, q):
    qn = norm(q).replace(' ', '')
    for i, t in enumerate(pg):
        if qn in t.replace(' ', ''): return i + 1
    raise SystemExit('quote not found: ' + q)
def Q(pg, q): return dict(text=q, pdf_page=find(pg, q))
dg = json.load(open(R + 'hardware_env/th1a/diagnose_bench.json'))
bm = json.load(open(R + 'hardware_env/th1a/benchmark.json'))
t1 = json.load(open(R + 'measurement/r3_2/table1_baseline.json'))
at = json.load(open(R + 'measurement/r3_2/attribution_data.json'))
ab = json.load(open(R + 'measurement/r3_2/ablations.json'))
tot = dg['R_per_h_point_unattenuated_total']; S5 = bm['S5_R_per_h']
T11 = {"Ba137m", "Cs134", "Eu154", "Ce144", "Pr144", "Zr95", "Nb95", "Nb95m", "Ru106", "Rh106"}
rows = []; cum = 0
for k, v in sorted(dg['by_label_R_per_h'].items(), key=lambda x: -x[1]):
    cum += v
    rows.append(dict(nuclide=k, R_per_h=v, share_pct=100 * v / tot, cumulative_share_pct=100 * cum / tot, in_T11_set=k in T11))
w = at['window']
lines = {}
for key, d in t1['lines'].items():
    lines[key] = dict(d, model_activity_Bq_per_gHM_55h=at['model_activity'][key], line_intensity=at['line_intensity'][d['nuclide']], rel_to_cs137_paper=at['rel_to_cs137_paper'][key], rel_to_cs137_model=at['rel_to_cs137_model'][key], model_over_paper_rel_to_cs137=at['model_over_paper_rel_to_cs137'][key])
per = dict(
  dose=dict(case='ornl_benchmark pebble: 88.41 GWd/tHM, 100 h cooling, toy scale (HM 6.95 g per pebble), 100 cm, unshielded, point, unattenuated analytic',
            source_files=['hardware_env/th1a/diagnose_bench.json', 'hardware_env/th1a/benchmark.json'],
            total_R_per_h=tot, S5_R_per_h=S5, total_over_S5=tot / S5,
            T11_nuclides_only_R_per_h=dg['T11_nuclides_only_R_per_h'], short_lived_screened_in_R_per_h=dg['short_lived_screened_in_R_per_h'],
            T11_share_pct=100 * dg['T11_nuclides_only_R_per_h'] / tot, short_lived_share_pct=100 * dg['short_lived_screened_in_R_per_h'] / tot,
            top3_share_pct=rows[2]['cumulative_share_pct'], top6_share_pct=rows[5]['cumulative_share_pct'],
            mc_gate_R_per_h=bm['gate_result']['exposure_R_per_h'], mc_gate_ratio_to_S5=bm['gate_result']['ratio_to_S5'],
            mc_T11_only_R_per_h=bm['diagnostic_T11_nuclides_only_NOT_THE_GATE']['exposure_R_per_h'], mc_T11_only_ratio_to_S5=bm['diagnostic_T11_nuclides_only_NOT_THE_GATE']['ratio_to_S5'],
            n_nuclides=len(rows), note='per-nuclide values are the analytic unscattered point-source shares (diagnose_bench.json); the Monte Carlo run reports only totals, so MC totals are not split per nuclide', nuclides=rows),
  table1=dict(case='Table 1 reference: 9.2 FIMA percent, 55 h cooling, 10 s, HPGe, window 646-676 keV (R3.2 baseline)', source_files=['measurement/r3_2/table1_baseline.json', 'measurement/r3_2/attribution_data.json'],
              setup=t1['setup'], lines=lines, background=t1['background'], ratio_min=t1['ratio_min'], ratio_max=t1['ratio_max'],
              window_total_counts=w['total'], window_four_photopeaks=w['four_photopeaks'], window_other_nuclides_continuum_plus_peaks=w['other_nuclides_continuum_plus_peaks'],
              window_continuum_top=w['continuum_top'], geometric_mean_of_four_peak_ratios=at['geometric_mean_of_four_peak_ratios']))
json.dump(per, open(O + 'per_nuclide.json', 'w'), indent=1)

P_SPEC = at['p_spec_w_per_g']; D = 86400.0
b_bm, b_t1 = 88.41, t1['setup']['burnup_gwd_per_thm']
Tbm = b_bm * 8.64e7 / P_SPEC / D; Tt1 = b_t1 * 8.64e7 / P_SPEC / D
o_pass_d, o_cool_d, o_n = 152.4, 4.5, 6
o_irr = o_pass_d * o_n
o_P90 = 90 * 1000 / o_irr; o_P8841 = b_bm * 1000 / o_irr
hist = dict(
 assumed=dict(
  model='irradiation model Z2 (short_lived.py docstring; sources_T1_3.md:87) on top of the T1.1 one-group depletion (inventory.py)',
  specific_power_W_per_gHM=P_SPEC, specific_power_formula='P_SPEC = P_CORE_W / (N_PEBBLES x HM_G)', P_CORE_W=250e6, N_PEBBLES=420000, HM_G=6.95, enrichment_percent=8.6,
  specific_power_constant_in_time=True,
  number_of_passes_modelled=1, passes_note='no pass structure: one continuous irradiation from fresh fuel to discharge; no out-of-core time between passes',
  last_pass_is_distinct=False, last_pass_note='the last pass is not modelled separately; the last pass is the whole irradiation at P_SPEC; short-lived activity at discharge is set by the fission rate at discharge, which is P_SPEC / energy per fission',
  duration_formula='T = B x 8.64e7 / P_SPEC seconds', duration_days_benchmark_88p41=Tbm, duration_days_table1_9p2_FIMA=Tt1, burnup_table1_GWd_per_tHM=b_t1,
  cooling_h_benchmark=100.0, cooling_h_table1=55.0, cooling_model='cooling starts immediately at the end of the single irradiation; analytic Bateman decay after discharge',
  code_refs=[
   'measurement/inventory.py:34 P_CORE_W = 250e6; :35 N_PEBBLES = 420000; :36 HM_G = 6.95; :42 P_SPEC = P_CORE_W / (N_PEBBLES * HM_G); :43 GWD_J_PER_G = 8.64e7',
   'measurement/inventory.py:157 tout = [b * GWD_J_PER_G / P_SPEC for b in bgrid] (T1.1 depletion time for each burnup, constant power)',
   'measurement/short_lived.py:136-150 _fvec: fission rates per gHM at discharge, phi = INV.P_SPEC / Fe (line 147)',
   'measurement/short_lived.py:188-198 n_discharge: T = b * INV.GWD_J_PER_G / INV.P_SPEC (line 194), chain atoms at end of irradiation from expm(M*T)',
   'measurement/short_lived.py:207-212 np239_activity: R*(1-exp(-l*T))*exp(-l*cool) with T at line 210',
   'measurement/short_lived.py:201-204 activity_screen and 284-293 activity: cooling_h x 3600 s analytic Bateman decay from the discharge atoms (lines 287, 292)',
   'measurement/gen_spectra.py:186-189 _act: T1.1 isotopes via INV.activity plus SL.activities at (burnup, cooling_h); gen_spectra.py:39 HM_G; gen_spectra.py:314 COOL_NAB = 55.0',
   'hardware_env/th1a/source_spectrum.py:14 A = G.activities(b, h) for the benchmark source (88.41, 100.0)'],
  repo_self_description=['measurement/sources_T1_3.md:87: "an APPROXIMATION; a real pebble has about 15 passes with a varying power history and the last pass differs"', 'measurement/sources.md:33 (S2): 15 passes, 70.5 days average residence per pass (INL Virtual Test Bed); 15 x 70.5 = 1057.5 days', 'measurement/sources.md:31 (S1): HTR-PM two 250 MWth modules, 420000 pebbles recirculated up to 16 times, discharge 15 to 17 passes'],
  D1_last_pass_diagnostic=dict(source='measurement/r3_2/ablations.json D1_diagnostic_last_pass_not_applied; code measurement/r3_2/run_r3_2.py:141-155', status='diagnostic only, not applied', parent_half_life_h=ab['D1_diagnostic_last_pass_not_applied']['parent_half_life_h'], best_fit=ab['D1_diagnostic_last_pass_not_applied']['best_fit'],
      definition='per code: needed factor for each of Nb97, Ce143, I132 relative to Cs137 = r x (1 - 2^(-T/t_half_parent)); T and r fitted to minimise the log spread; T = last-pass irradiation hours, r = last-pass fission rate relative to the model', fitted_to='Nabielek Table 1 counts, not to a published irradiation history')),
 published=dict(
  ornl_spr_2023_2988=dict(file='logs/ST.2/ornl_spr_2023_2988.pdf', n_pdf_pages=len(orn), printed_page_offset=2, reactor='PBMR-400 (model of the ORNL study; not HTR-PM, not 200 MWth MODUL)',
    pdf_text_extractor='pypdf; quotes are whitespace-normalised substrings of the extracted page text',
    passes=Q(orn, 'in the multi-pass scheme adopted in the PBMR-400, a pebble passes the core six times on average before achieving a burnup of 90 GWd/tHM and then being retired as spent fuel.'),
    transit_and_inter_pass=Q(orn, 'the uncertainties of the pebble transit time (±2 days) and pebble power (±2%) were considered at each pass. The average transit time was about 152.4 days and was calculated considering the target burnup value of 90 GWd/tHM. After each pass, a non-irradiation (cooling) time of 4.5 days is considered based on the expected operational practice.'),
    power_trend=Q(orn, 'The pebbles generated the highest average power in the first pass and gradually decreased with the number of passes.'),
    pebble_definition=Q(orn, 'The pebbles represent pebbles that have had three or six passes through the core, referred to as Pebble 3 and Pebble 6, respectively.'),
    pebble6_burnup=Q(orn, 'Pebble 6 had a burnup value of 88.41 GWd/tHM.'),
    cooling=Q(orn, "The cooling time was assumed to be 100 h after the pebble's final exit from the core when the gamma measurements were simulated (based on the non-irradiation period when each pebble is at the bottom of the core outside the neutron flux)."),
    dose=Q(orn, 'The dose rate in the detector at 100 cm away from Pebble 6 was estimated to be 33.5 R/h based on a simple Monte Carlo N-Particle Transport calculation without attenuation or collimation applied'),
    heavy_metal=Q(orn, 'Based on an initial loading of approximately 9 g total uranium at an enrichment of 9.6%'),
    specific_power_numeric='not stated in the text (per-pass power is shown only in Figure 11, an image titled Average pebble power in each pass from the simulation; no number in the extracted text)',
    thermal_power_of_reactor='not stated in the text for PBMR-400',
    derived=dict(irradiation_days_6_passes=o_irr, pass_days=o_pass_d, passes=o_n, inter_pass_cooling_days_each=o_cool_d, inter_pass_cooling_total_days=o_cool_d * (o_n - 1),
                 mean_specific_power_W_per_gHM_for_90=o_P90, mean_specific_power_W_per_gHM_for_88p41=o_P8841, ratio_to_assumed_P_SPEC=o_P8841 / P_SPEC,
                 assumed_total_irradiation_days_88p41=Tbm, note='derived here from the quoted 152.4 d, 6 passes and burnup; the study does not state this mean power')),
  nabielek_2018=dict(file='measurement/refs/Nabielek_Liu_Liu_HTR2018-0034.pdf', n_pdf_pages=len(nab), nabielek_2020_ned_in_repo=False,
    note='the 2020 NED paper is not in the repo; the 2018 HTR paper (same authors and result per measurement/refs/NABIELEK_2018_extract.md) is quoted instead',
    reactor_and_cooling=Q(nab, 'The Siemens-Interatom 200 MWth MODUL1 employs a Ge gamma measurement system with 55h cooling time and 10s measurement time'),
    multipass=Q(nab, 'HTRs with a multi-pass system of spherical fuel element circulation need a fast and efficient burn-up measurement.'),
    final_burnup=Q(nab, 'The data here represent the reference case for the 9.2% FIMA final burnup spherical fuel element.'),
    burnup_distribution=Q(nab, 'When having completed all core passages, fuel elements will have a distribution of burnups given by 9.2 ± 0.4% FIMA one-sigma standard deviation18.'),
    irradiation_history_power_duration_passes='not stated (no specific power, irradiation days, number of passes or last-pass description; only 200 MWth MODUL, 55 h cooling, 9.2 FIMA percent final burnup)')))
json.dump(hist, open(O + 'history.json', 'w'), indent=1)

from tools.orphans import orphans
P = json.load(open(O + 'per_nuclide.json')); H = json.load(open(O + 'history.json'))
d = P['dose']; t = P['table1']; a = H['assumed']; o = H['published']['ornl_spr_2023_2988']; n = H['published']['nabielek_2018']; D1 = a['D1_last_pass_diagnostic']
L = []
A = L.append
A('# Inventory evidence: benchmark dose per nuclide, Table-1 counts, and the assumed irradiation history\n')
A('Observations only. Every number traces to per_nuclide.json or history.json in this directory (built from the files named below). Nothing was changed or tuned.\n')
A('## 1. Benchmark pebble dose at 100 cm, per nuclide\n')
A('Case: %s. Source: hardware_env/th1a/diagnose_bench.json (analytic, unscattered, point, unattenuated) and benchmark.json. The Monte Carlo run gives totals only, so the split below is the analytic one.\n' % d['case'])
A('Analytic total %.2f R/h against S5 = %.1f R/h (ratio %.2f). Monte Carlo gate total %.2f R/h (ratio %.2f to S5); T1.1-nuclides-only Monte Carlo %.2f R/h (ratio %.2f). Within the analytic total, the T1.1 set contributes %.2f R/h (%.1f%%) and the screened-in short-lived set %.2f R/h (%.1f%%).\n' % (
  d['total_R_per_h'], d['S5_R_per_h'], d['total_over_S5'], d['mc_gate_R_per_h'], d['mc_gate_ratio_to_S5'], d['mc_T11_only_R_per_h'], d['mc_T11_only_ratio_to_S5'], d['T11_nuclides_only_R_per_h'], d['T11_share_pct'], d['short_lived_screened_in_R_per_h'], d['short_lived_share_pct']))
A('| rank | nuclide | R/h | share (%) | cumulative (%) | set |')
A('|---|---|---|---|---|---|')
for i, r in enumerate(d['nuclides'][:15], 1):
    A('| %d | %s | %.3f | %.2f | %.2f | %s |' % (i, r['nuclide'], r['R_per_h'], r['share_pct'], r['cumulative_share_pct'], 'T1.1' if r['in_T11_set'] else 'short-lived'))
A('\nThe full list of %d nuclides is in per_nuclide.json. The top 3 account for %.1f%% and the top 6 for %.1f%% of the analytic total.\n' % (d['n_nuclides'], d['top3_share_pct'], d['top6_share_pct']))
A('## 2. Table-1 counts per nuclide (R3.2 baseline)\n')
s = t['setup']
A('Setup: %.1f FIMA percent (%.2f GWd/tHM), %.0f h cooling, %.0f s, window %.0f to %.0f keV (measurement/r3_2/table1_baseline.json, attribution_data.json).\n' % (s['fima_pct'], s['burnup_gwd_per_thm'], s['cooling_h'], s['count_s'], s['window_keV'][0], s['window_keV'][1]))
A('| line | nuclide | keV | paper counts | simulated counts | sim/paper | model activity (Bq/gHM, 55 h) | line-intensity-normalised, rel. to Cs-137: model/paper |')
A('|---|---|---|---|---|---|---|---|')
for k, v in t['lines'].items():
    A('| %s | %s | %.1f | %d | %.1f | %.2f | %.3e | %.2f |' % (k, v['nuclide'], v['energy_keV'], v['paper_counts'], v['sim_counts'], v['ratio'], v['model_activity_Bq_per_gHM_55h'], v['model_over_paper_rel_to_cs137']))
b = t['background']
A('| background | continuum | 646-676 | %d | %.1f | %.2f | | |' % (b['paper_counts'], b['sim_counts'], b['ratio']))
A('\nWindow total %.1f simulated counts: four photopeaks %.1f, defined background %.1f, other nuclides (continuum plus peaks) %.1f. Largest continuum contributors in the window: %s. Ratios span %.2f to %.2f; geometric mean of the four peak ratios %.2f.\n' % (
  t['window_total_counts'], t['window_four_photopeaks'], b['sim_counts'], t['window_other_nuclides_continuum_plus_peaks'], ', '.join(t['window_continuum_top']), t['ratio_min'], t['ratio_max'], t['geometric_mean_of_four_peak_ratios']))
A('## 3. Last-pass irradiation history the inventory assumes\n')
A('| quantity | assumed value | code |')
A('|---|---|---|')
A('| specific power | %.2f W/gHM, constant (250 MW over 420000 pebbles of 6.95 g) | measurement/inventory.py:34, 35, 36, 42 |' % a['specific_power_W_per_gHM'])
A('| irradiation duration | T = B x 8.64e7 / P_SPEC: %.1f days at 88.41 GWd/tHM (benchmark), %.1f days at %.2f GWd/tHM (Table 1) | measurement/inventory.py:43, 157; measurement/short_lived.py:194, 210 |' % (a['duration_days_benchmark_88p41'], a['duration_days_table1_9p2_FIMA'], a['burnup_table1_GWd_per_tHM']))
A('| number of passes | %d (one continuous irradiation; no pass structure, no out-of-core time between passes) | measurement/short_lived.py:188-198 |' % a['number_of_passes_modelled'])
A('| last pass | not modelled separately; fission rate at discharge from the T1.1 depletion, scaled to P_SPEC | measurement/short_lived.py:136-150 (phi at line 147) |')
A('| cooling | %.0f h (benchmark), %.0f h (Table 1), starting at the end of the single irradiation, analytic Bateman decay | measurement/short_lived.py:284-293; measurement/gen_spectra.py:186-189, 314 |' % (a['cooling_h_benchmark'], a['cooling_h_table1']))
A('\nThe repo states this is an approximation (measurement/sources_T1_3.md:87): "%s". measurement/sources.md:33 lists 15 passes at 70.5 days average residence, 1057.5 days in total, against the model time of %.1f days at 88.41 GWd/tHM.\n' % ('a real pebble has about 15 passes with a varying power history and the last pass differs', a['duration_days_benchmark_88p41']))
A('D1 last-pass diagnostic (measurement/r3_2/ablations.json, code measurement/r3_2/run_r3_2.py:141-155; not applied): best fit T_last = %.1f h, r = %.3f, log spread %.3f. Parent half-lives used: Nb-97 parent %.2f h, Ce-143 %.2f h, I-132 parent %.2f h. The fit is to the Table-1 counts, not to a published history.\n' % (
  D1['best_fit']['T_last_h'], D1['best_fit']['r'], D1['best_fit']['spread_log'], D1['parent_half_life_h']['nb97'], D1['parent_half_life_h']['ce143'], D1['parent_half_life_h']['i132']))
A('## 4. Published histories (verbatim)\n')
A('### ORNL/SPR-2023/2988 (logs/ST.2/ornl_spr_2023_2988.pdf, %d pdf pages; printed page number = pdf page minus %d)\n' % (o['n_pdf_pages'], o['printed_page_offset']))
for k, lab in (('passes', 'passes'), ('transit_and_inter_pass', 'transit and inter-pass time'), ('power_trend', 'power'), ('pebble_definition', 'Pebble 6'), ('pebble6_burnup', 'burnup'), ('cooling', 'cooling'), ('dose', 'dose'), ('heavy_metal', 'heavy metal')):
    A('- %s (pdf p. %d): "%s"' % (lab, o[k]['pdf_page'], o[k]['text']))
A('\nNumeric specific power: %s. Reactor thermal power: %s.\n' % (o['specific_power_numeric'], o['thermal_power_of_reactor']))
dv = o['derived']
A('Derived here, not stated by the study: %d passes x %.1f days = %.1f days of irradiation, %.1f days out of core after each of the first five passes (%.1f days in total); mean specific power %.2f W/gHM for 90 GWd/tHM and %.2f W/gHM for 88.41 GWd/tHM, a ratio of %.3f to the assumed P_SPEC. The assumed single irradiation for 88.41 GWd/tHM is %.1f days.\n' % (
  dv['passes'], dv['pass_days'], dv['irradiation_days_6_passes'], dv['inter_pass_cooling_days_each'], dv['inter_pass_cooling_total_days'], dv['mean_specific_power_W_per_gHM_for_90'], dv['mean_specific_power_W_per_gHM_for_88p41'], dv['ratio_to_assumed_P_SPEC'], dv['assumed_total_irradiation_days_88p41']))
A('### Nabielek, Liu, Liu (HTR 2018-0034, measurement/refs/Nabielek_Liu_Liu_HTR2018-0034.pdf, %d pdf pages)\n' % n['n_pdf_pages'])
A('The 2020 NED paper is not in the repo; the 2018 paper (same authors and result per NABIELEK_2018_extract.md) is quoted.\n')
for k, lab in (('reactor_and_cooling', 'reactor and cooling'), ('multipass', 'multi-pass'), ('final_burnup', 'final burnup'), ('burnup_distribution', 'burnup distribution')):
    A('- %s (pdf p. %d): "%s"' % (lab, n[k]['pdf_page'], n[k]['text']))
A('\nIrradiation power, duration, number of passes, last pass: not stated.\n')
A('## 5. Comparison (assumed versus published, no fixes proposed)\n')
A('| assumed quantity | assumed | published | source |')
A('|---|---|---|---|')
A('| number of passes | %d continuous irradiation | %d passes (PBMR-400); Nabielek: not stated | ORNL pdf p. %d |' % (a['number_of_passes_modelled'], dv['passes'], o['passes']['pdf_page']))
A('| irradiation time to 88.41 GWd/tHM | %.1f days | %.1f days of irradiation (6 x %.1f) plus %.1f days out of core, derived | ORNL pdf p. %d |' % (a['duration_days_benchmark_88p41'], dv['irradiation_days_6_passes'], dv['pass_days'], dv['inter_pass_cooling_total_days'], o['transit_and_inter_pass']['pdf_page']))
A('| specific power | %.2f W/gHM (250 MW HTR-PM) | not stated; derived mean %.2f W/gHM; per-pass power only in Figure 11, highest in pass 1 and decreasing | ORNL pdf p. %d |' % (a['specific_power_W_per_gHM'], dv['mean_specific_power_W_per_gHM_for_88p41'], o['power_trend']['pdf_page']))
A('| cooling for the benchmark | %.0f h from end of irradiation | 100 h after final exit | ORNL pdf p. %d |' % (a['cooling_h_benchmark'], o['cooling']['pdf_page']))
A('| inter-pass out-of-core time | none | 4.5 days after each pass | ORNL pdf p. %d |' % o['transit_and_inter_pass']['pdf_page'])
A('| reactor for Table 1 | specific power from 250 MWth HTR-PM | 200 MWth MODUL | Nabielek pdf p. %d |' % n['reactor_and_cooling']['pdf_page'])
A('| Table-1 cooling | %.0f h | 55 h | Nabielek pdf p. %d |' % (a['cooling_h_table1'], n['reactor_and_cooling']['pdf_page']))
A('| heavy metal per pebble and enrichment | 6.95 g, 8.6 percent | approximately 9 g U, 9.6 percent (PBMR-400) | ORNL pdf p. %d |' % o['heavy_metal']['pdf_page'])
A('| last-pass irradiation | whole irradiation at P_SPEC; D1 fit (not applied) T_last %.1f h, r %.3f | neither source states a last-pass duration or power | |' % (D1['best_fit']['T_last_h'], D1['best_fit']['r']))
txt = '\n'.join(L) + '\n'
open(O + 'inventory_evidence.md', 'w', encoding='utf8').write(txt)
bad = orphans(txt, [O + 'per_nuclide.json', O + 'history.json'], allowed_texts=[open(O + 'history.json', encoding='utf8').read()])
print('orphans:', bad); print('emdash' , '\u2014' in txt or '\u2013' in txt)
