"""R3.2 worker: stage 1 (baseline + attribution data), then waits for ATTRIBUTION.md, then stage 2 (ablations).
Does not modify gen_spectra defaults; omega overrides are applied to local calls only."""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'measurement'))
from measurement import gen_spectra as G, peaks as P, response as R, short_lived as SL  # noqa: E402

NB, DET = 4096, 'hpge'
KEYS = ['nb97', 'cs137', 'ce143', 'i132']
PAPER = G.TABLE1
G.init_omega()
b = G.fima_to_gwd(G.FIMA_NABIELEK)
bg = G.default_background_cps(DET)
E, I, K, lab = G.line_table()
labA = np.array(lab)
edges = np.linspace(0.0, G.EMAX, NB + 1)
cen = 0.5 * (edges[1:] + edges[:-1])
win = (cen >= P.PAPER_WIN[0]) & (cen <= P.PAPER_WIN[1])


def t1(omega):
    """Table-1 simulated counts at the Nabielek setup (same arithmetic as gen_spectra.table1_comparison) for a given omega."""
    mu, w, rr, live = G.mu_nb(b, G.COOL_NAB, 1.0, bg, G.T_NAB, DET, NB, omega)
    out, pk_sum = {}, 0.0
    for key, (nuc, e0) in G.T1_LINES.items():
        j = np.where((labA == nuc) & (abs(E - e0) < 0.3))[0]
        c = float((w[j] * rr['peak'][j].sum(1)).sum())
        out[key] = c
        pk_sum += c
    tot = float(mu[win].sum())
    out['background'] = tot - pk_sum
    cont = float((w * (rr['M'][:, win].sum(1) - rr['peak'][:, win].sum(1))).sum())
    amb_ = float(G.T_NAB * live * bg * G.bg_shape_nb(DET, NB)[win].sum())
    out['background_continuum_plus_ambient'] = cont + amb_
    out['window_total'] = tot
    out['live_fraction'] = float(live)
    _, n_true, _ = G.expected_rates(b, G.COOL_NAB, 1.0, DET, omega)
    out['recorded_rate_cps'] = float(live * (n_true + bg))
    return out


def rsd(omega, seed=99, nd=5000):
    f = float(R.fwhm(DET, 661.657))
    return G.rsd_paper(DET, b, G.COOL_NAB, G.T_NAB, nd, seed, omega, NB, f)


def ratios(o):
    r = {k: o[k] / PAPER[k] for k in KEYS + ['background']}
    r['background_continuum_only'] = o['background_continuum_plus_ambient'] / PAPER['background']
    return r


t0 = time.time()
om0 = G.OMEGA[DET]
base = t1(om0)
rb = {k: base[k] / PAPER[k] for k in KEYS + ['background']}
json.dump(dict(setup=dict(fima_pct=G.FIMA_NABIELEK, burnup_gwd_per_thm=b, cooling_h=G.COOL_NAB, count_s=G.T_NAB, detector=DET, n_bins=NB,
                          window_keV=list(P.PAPER_WIN), omega=om0, rate_cap_cps=G.RATE_MEAS_CPS,
                          source='tests/test_T1_3.py::test_table1_comparison_recomputed_from_generator via gen_spectra.table1_comparison arithmetic'),
               lines={k: dict(nuclide=G.T1_LINES[k][0], energy_keV=G.T1_LINES[k][1], paper_counts=PAPER[k], sim_counts=base[k], ratio=rb[k]) for k in KEYS},
               background={'paper_counts': PAPER['background'], 'sim_counts': base['background'], 'ratio': rb['background'], 'window_total_sim': base['window_total']},
               live_fraction=base['live_fraction'], recorded_rate_cps=base['recorded_rate_cps'],
               ratio_max=max(rb.values()), ratio_min=min(rb.values())), open(os.path.join(HERE, 'table1_baseline.json'), 'w'), indent=1)

# ---- attribution data ----
A = G.activities(b, G.COOL_NAB)
act = {n: float(A[G.ISO_ORDER.index(n)]) for n in ['Cs137', 'Zr97', 'Nb97', 'Ce143', 'Te132', 'I132', 'La140']}
inten = {}
for nuc, e0 in [('Nb97', 657.9), ('Ba137m', 661.6), ('Ce143', 664.6), ('I132', 667.7), ('La140', 867.8)]:
    j = np.where((labA == nuc) & (abs(E - e0) < 0.3))[0]
    inten[nuc] = float(I[j][0])
pa = dict(cs137=PAPER['cs137'] / inten['Ba137m'], nb97=PAPER['nb97'] / inten['Nb97'], ce143=PAPER['ce143'] / inten['Ce143'], i132=PAPER['i132'] / inten['I132'])
ma = dict(cs137=act['Cs137'], nb97=act['Nb97'], ce143=act['Ce143'], i132=act['I132'])
rel_paper = {k: pa[k] / pa['cs137'] for k in pa}
rel_model = {k: ma[k] / ma['cs137'] for k in ma}
rel_ratio = {k: rel_model[k] / rel_paper[k] for k in pa}
mu, w, rr, live = G.mu_nb(b, G.COOL_NAB, 1.0, bg, G.T_NAB, DET, NB, om0)
dec = {}
for nuc in sorted(set(lab)):
    j = np.where(labA == nuc)[0]
    tw = float((w[j] * rr['M'][j][:, win].sum(1)).sum())
    pw = float((w[j] * rr['peak'][j][:, win].sum(1)).sum())
    if tw > 0.5:
        dec[nuc] = dict(window_total=tw, photopeak_in_window=pw, continuum_in_window=tw - pw)
amb = float(G.T_NAB * live * bg * G.bg_shape_nb(DET, NB)[win].sum())
pk4 = base['window_total'] - base['background']
jl = np.where((labA == 'La140') & (abs(E - 867.8) < 0.3))[0][0]
row = rr['M'][jl]
sel = (cen > 600) & (cen < 760)
d = np.diff(row[sel])
edge_model = float(cen[sel][1:][np.argmin(d)])
e = float(E[jl])
edge_kin = e - e / (1 + 2 * e / 510.99895)
la_cont = float((w[jl] * rr['M'][jl][win]).sum())
top = sorted(dec.items(), key=lambda kv: -kv[1]['continuum_in_window'])[:8]
dec_top = {k: v for k, v in top}
json.dump(dict(activities_bq_per_ghm_55h=act, line_intensity=inten, paper_implied_activity_per_intensity=pa, model_activity=ma,
               rel_to_cs137_paper=rel_paper, rel_to_cs137_model=rel_model, model_over_paper_rel_to_cs137=rel_ratio,
               ratio_i132_over_nb97_model_over_paper=rel_ratio['i132'] / rel_ratio['nb97'],
               ratio_nb97_over_ce143_model_over_paper=rel_ratio['nb97'] / rel_ratio['ce143'],
               window=dict(total=base['window_total'], four_photopeaks=pk4, background_defined=base['background'], ambient_bg=amb,
                           continuum_top=dec_top,
                           other_nuclides_continuum_plus_peaks=base['background'] - amb - sum(v['continuum_in_window'] for v in dec_top.values()),
                           la140_867_line_counts_in_window=la_cont, la140_compton_edge_model_keV=edge_model, la140_compton_edge_kinematic_keV=edge_kin),
               geometric_mean_of_four_peak_ratios=float(np.exp(np.mean(np.log([rb[k] for k in KEYS])))),
               p_spec_w_per_g=SL.INV.P_SPEC, p_core_w=SL.INV.P_CORE_W, n_pebbles=SL.INV.N_PEBBLES),
          open(os.path.join(HERE, 'attribution_data.json'), 'w'), indent=1)
r0 = rsd(om0)
json.dump(dict(rsd_before=r0, elapsed_s=time.time() - t0), open(os.path.join(HERE, 'stage1_done.json'), 'w'), indent=1)
print('stage1 done', time.time() - t0, flush=True)

# ---- wait for ATTRIBUTION.md (written before any fix) ----
while not os.path.exists(os.path.join(HERE, 'ATTRIBUTION.md')):
    time.sleep(5)
time.sleep(2)

# ---- stage 2: ablations (each run once) ----
ab = {}
ab['F1_background_continuum_only_omega_unchanged'] = dict(omega=om0, counts=base, ratios=ratios(base))
vals = [rb[k] for k in KEYS + ['background']]
s_mid = float(np.sqrt(min(vals) * max(vals)))
oma = float('%.4g' % (om0 / s_mid))
a = t1(oma)
ab['A1a_common_scale_geometric_midrange'] = dict(scale_divisor=s_mid, omega=oma, counts=a, ratios=ratios(a), rsd=rsd(oma))
omb = float('%.4g' % (om0 / rb['cs137']))
bb = t1(omb)
ab['A1b_common_scale_cs137_anchor'] = dict(scale_divisor=rb['cs137'], omega=omb, counts=bb, ratios=ratios(bb), rsd=rsd(omb))
omc = float('%.4g' % (omb / (bb['cs137'] / PAPER['cs137'])))
cc = t1(omc)
ab['A1c_cs137_anchor_deadtime_iterated'] = dict(omega=omc, counts=cc, ratios=ratios(cc), rsd=rsd(omc))


def hl_h(name):
    return float(np.log(2) / SL.lam(SL._key_of(name)) / 3600.0)


hlp = dict(nb97=hl_h('Zr97'), ce143=hl_h('Ce143'), i132=hl_h('Te132'))
need = {k: 1.0 / rel_ratio[k] for k in hlp}
best = None
for T in np.arange(1.0, 400.0, 0.5):
    f = {k: 1 - 2 ** (-T / hlp[k]) for k in hlp}
    lr = np.array([np.log(need[k] / f[k]) for k in hlp])
    r = float(np.exp(lr.mean()))
    sp = float(lr.std())
    if best is None or sp < best['spread_log']:
        best = dict(T_last_h=float(T), r=r, spread_log=sp, r_needed_per_line={k: float(np.exp(lr[i])) for i, k in enumerate(hlp)})
ab['D1_diagnostic_last_pass_not_applied'] = dict(parent_half_life_h=hlp, short_over_cs137_needed_factor=need, best_fit=best)
ab['D2_sensitivity_200_over_250_not_applied'] = dict(
    power_factor=200.0 / 250.0, ratio_after_first_order={k: rb[k] * 0.8 for k in ('nb97', 'ce143', 'i132')},
    note='first order: short-lived activity at discharge proportional to specific power at fixed burnup; pebble count for 200 MWth not in the extract')
json.dump(ab, open(os.path.join(HERE, 'ablations.json'), 'w'), indent=1)
print('stage2 done', time.time() - t0, flush=True)
