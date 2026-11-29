"""T1.3 diagnosis B1 + B2 (BRIEF_T1_3_diag.md). Read-only on gen_spectra.py; writes measurement/diag_nabielek.json.
Run from repo root:  python -m measurement.diag_nabielek
"""
import json
import os
import time

import numpy as np

from measurement import gen_spectra as G
from measurement import inventory as INV
from measurement import peaks as P
from measurement import response as R

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'diag_nabielek.json')
NB = 4096
DET = 'hpge'


def analytic_rsd(mu_win, D, col=1):
    """exact RSD of the linear LS estimate a = pinv(D) y with y ~ Poisson(mu_win): sd / expected estimate."""
    pi = np.linalg.pinv(D)
    cov = pi @ np.diag(mu_win) @ pi.T
    return float(np.sqrt(cov[col, col]) / (pi @ mu_win)[col] * 100), float((pi @ mu_win)[col]), float(np.sqrt(cov[col, col]))


def main():
    t0 = time.time()
    G.init_omega()
    om = G.OMEGA[DET]
    b = G.fima_to_gwd(G.FIMA_NABIELEK)
    cool, T = G.COOL_NAB, G.T_NAB
    bg = G.default_background_cps(DET)
    f_model = float(R.fwhm(DET, 661.657))
    E, I, K, lab = G.line_table()
    lab = np.array(lab)
    rr = G.line_resp_nb(DET, NB)
    D, idx = P.paper_design(NB, f_model)
    edges = np.linspace(0, G.EMAX, NB + 1)
    cen = 0.5 * (edges[1:] + edges[:-1])

    # ---------------- inputs ----------------
    act = G.activities(b, cool)
    A_face = act * G.HM_G * om                        # Bq at the detector face, per isotope (sensitivity 1)
    A_pebble = act * G.HM_G                           # Bq per pebble (4 pi)
    iCs = G.ISO_ORDER.index('Cs137')
    jBa = np.where((lab == 'Ba137m') & (abs(E - 661.657) < 0.01))[0]
    I_ba = float(I[jBa][0])
    emis_total = float((A_pebble[K] * I).sum())
    n_true, rate_unused = None, None
    rate_bins, n_true, pk_rate = G.expected_rates(b, cool, 1.0, DET, om)
    n_inc = n_true + bg
    tau = rr['tau']
    live = 1.0 / (1.0 + n_inc * tau)
    mu, w, _, live2 = G.mu_nb(b, cool, 1.0, bg, T, DET, NB, om)   # w is ALREADY multiplied by count_s * live
    cr = R.crystal(DET)
    row = R.line_row(DET, 661.657, np.linspace(0, G.EMAX, 257), bs_frac=G.BS_USED)
    # intrinsic efficiencies at 662 keV (per photon that reaches the crystal face)
    mu_tot = float(R.xcom(DET)['mu'](661.657)) if hasattr(R, 'xcom') else None
    J = {}
    J['inputs'] = dict(
        burnup_fima_pct=G.FIMA_NABIELEK, burnup_gwd_per_thm=b,
        conversion_formula='GWd/tHM = FIMA/100 * N_A / M_HM * Q_fission[J] / (8.64e7 J per g per GWd/tHM); fission energy of U-235 (ENDF/B-VIII.0, neutrino excluded); M_HM mean atomic mass of 8.6 percent enriched uranium',
        enrichment_u235_mass_frac=INV.ENRICH, hm_g_per_pebble=G.HM_G, gwd_j_per_g=INV.GWD_J_PER_G,
        cooling_h=cool, count_real_s=T, detector=DET,
        crystal_diameter_cm=cr['D'], crystal_length_cm=cr['L'], crystal_density_g_cm3=cr['rho'],
        source_detector_distance='not used: collimated geometry is one number (omega) in the generator; station value 672 mm is in hardware_env/station/params.yaml',
        collimator='none modelled in the generator (omega abstraction); station: 540 mm W, 3.2 mm throat (params.yaml)',
        omega_geometry_factor=om, omega_rule='rate_of(measured)=15 kcps at the reference pebble (gen_spectra.choose_omega, G1)',
        intrinsic_peak_efficiency_661p657=float(row['peak'].sum()), total_interaction_efficiency_661p657=float(row['total'].sum()),
        sensitivity=1.0, background_rate_cps=bg, fwhm_model_keV=f_model, bins=NB, bin_keV=G.EMAX / NB)
    J['source'] = dict(
        cs137_activity_per_pebble_bq=float(A_pebble[iCs]), ba137m_661p657_emission_per_pebble_per_s=float(A_pebble[iCs] * I_ba),
        ba137m_line_intensity=I_ba, total_photon_emission_all_lines_per_pebble_per_s=emis_total,
        total_photon_rate_at_detector_face_per_s=float((A_face[K] * I).sum()),
        lines_in_table=int(len(E)), isotopes=list(G.ISO_ORDER))
    J['detector'] = dict(
        true_interaction_rate_cps=float(n_true), ambient_bg_cps=bg, incident_rate_all_energies_cps=float(n_inc),
        incident_definition='interaction rate in the crystal (all pulses) plus ambient background; the generator does not count photons that miss the crystal',
        dead_time_model='non-paralyzable, live = 1/(1 + n tau)', tau_us=tau * 1e6, live_fraction=float(live),
        recorded_rate_cps=float(n_inc * live), tau_source='Liu et al. arXiv:2111.05983 Table XII (response.py TAU_US)')
    # peak and window
    mw = mu[idx]
    peak_part = w @ rr['peak']
    pk_win = peak_part[idx]
    cs_all = float(G.true_cs137_peak(b, cool, 1.0, bg, T, DET, om))
    jcs = jBa
    cs_win = float(((w[jcs] * rr['peak'][jcs][:, idx].sum(1))).sum())
    cont_lines = (mu - peak_part - T * live * bg * G.bg_shape_nb(DET, NB))[idx]
    bg_win = (T * live * bg * G.bg_shape_nb(DET, NB))[idx]
    names = {'nb97': ('Nb97', 657.9), 'ce143': ('Ce143', 664.6), 'i132': ('I132', 667.7)}
    inter = {}
    for k, (nuc, e0) in names.items():
        j = np.where((lab == nuc) & (abs(E - e0) < 0.3))[0]
        inter[k] = dict(nuclide=nuc, line_keV=float(E[j][0]), activity_bq_per_pebble=float(A_pebble[G.ISO_ORDER.index(nuc)]),
                        emission_per_s=float((A_pebble[K[j]] * I[j]).sum()), window_counts=float(((w[j] * rr['peak'][j][:, idx].sum(1))).sum()))
    # every other photopeak contributing to the window
    pk_by_line = w * rr['peak'][:, idx].sum(1)
    other = []
    for j in np.argsort(pk_by_line)[::-1][:12]:
        other.append(dict(nuclide=str(lab[j]), E_keV=float(E[j]), window_counts=float(pk_by_line[j])))
    J['peak'] = dict(
        window_keV=list(P.PAPER_WIN), window_bins=int(len(idx)),
        net_cs137_photopeak_counts_all_bins=cs_all, net_cs137_photopeak_counts_in_window=cs_win,
        continuum_method='expected counts in the window minus all photopeak contributions: Compton/backscatter continuum of every inventory line (single-scatter T1.2 kernel) plus ambient background',
        continuum_from_lines_counts_in_window=float(cont_lines.sum()), ambient_bg_counts_in_window=float(bg_win.sum()),
        total_window_counts=float(mw.sum()), interferers=inter, top_photopeak_contributors_in_window=other,
        total_all_other_photopeaks_in_window=float(pk_win.sum() - cs_win))
    # ---------------- result (analytic, exact for the linear LS) ----------------
    r0, est0, sd0 = analytic_rsd(mw, D)
    # simple window formula, informational lower bound: +-1 FWHM around 661.657
    sel = np.abs(cen[idx] - 661.657) <= f_model
    ng = float(mw[sel].sum())
    nb_u = float(mw[sel].sum() - ((w[jcs] * rr['peak'][jcs][:, idx]).sum(0))[sel].sum())
    ncs = float(((w[jcs] * rr['peak'][jcs][:, idx]).sum(0))[sel].sum())
    simple = float(np.sqrt(ng + nb_u) / ncs * 100)    # sideband-subtracted, background known to the same size (2 x sigma_B)
    # d ln N137 / d ln B (inventory) for the burnup uncertainty
    c = G.COOL_NAB
    eps = 0.01
    s = (np.log(INV.activity(b * (1 + eps), c, 'Cs137')) - np.log(INV.activity(b * (1 - eps), c, 'Cs137'))) / (np.log(1 + eps) - np.log(1 - eps))
    # full-chain slope of the expected photopeak (includes dead-time change with burnup)
    sl = (np.log(G.true_cs137_peak(b * (1 + eps), cool, 1.0, bg, T, DET, om)) - np.log(G.true_cs137_peak(b * (1 - eps), cool, 1.0, bg, T, DET, om))) / (np.log(1 + eps) - np.log(1 - eps))
    J['result'] = dict(
        estimator='peaks.paper_ls: linear least squares of the 646-676 keV window counts on 4 Gaussians + 2:1 step (paper F3); RSD = sd / mean of the net Cs-137 amplitude',
        analytic_formula='sqrt( [pinv(D) diag(mu) pinv(D)^T]_cs,cs ) / [pinv(D) mu]_cs  (exact for a linear estimator of Poisson counts)',
        rsd_net_peak_analytic_pct=r0, expected_estimate_counts=est0, sd_counts=sd0,
        estimate_over_true_photopeak=est0 / cs_all,
        simple_window_formula='sqrt(N_gross + N_under) / N_cs within +-1 FWHM of 661.657 keV, N_under = every other count in that window (lower bound, informational)',
        rsd_simple_window_pct=simple,
        dlnN_dlnB_inventory_cs137=float(s), dlnN_dlnB_full_chain=float(sl),
        burnup_rsd_pct_inventory_slope=r0 / s, burnup_rsd_pct_full_chain_slope=r0 / sl,
        nabielek_pct=G.NABIELEK_PCT, ratio_to_nabielek=r0 / G.NABIELEK_PCT, ratio_burnup_to_nabielek=r0 / sl / G.NABIELEK_PCT,
        band_lo_pct=G.NABIELEK_PCT / G.NABIELEK_FACTOR, band_hi_pct=G.NABIELEK_PCT * G.NABIELEK_FACTOR,
        paper_approx_0p66_over_sqrt_N_model_pct=66.0 / np.sqrt(cs_all), paper_approx_0p66_over_sqrt_103_pct=66.0 / np.sqrt(103.0))
    # ---------------- 200 replicate Poisson check ----------------
    rng = np.random.default_rng(2026)
    y = rng.poisson(mw, size=(200, len(mw))).astype(float)
    a = P.paper_ls(y, NB, f_model)[:, 1]
    bg_grid = np.linspace(b * 0.7, b * 1.3, 61)
    pk_grid = np.array([G.true_cs137_peak(x, cool, 1.0, bg, T, DET, om) for x in bg_grid])
    # burnup inferred by inverting the true forward model (expected photopeak vs burnup), applied to the fitted amplitude scaled to the true-photopeak units
    scale = cs_all / est0
    bhat = np.interp(a * scale, pk_grid, bg_grid)
    J['replicates'] = dict(n=200, seed=2026, mean_net=float(a.mean()), sd_net=float(a.std(ddof=1)), rsd_net_pct=float(a.std(ddof=1) / a.mean() * 100),
                           analytic_rsd_pct=r0, rel_diff_vs_analytic=float(a.std(ddof=1) / a.mean() * 100 / r0 - 1),
                           statistical_precision_of_sd_pct=float(100 / np.sqrt(2 * 199)),
                           burnup_inferred_mean_gwd=float(bhat.mean()), burnup_inferred_sd_gwd=float(bhat.std(ddof=1)),
                           burnup_rsd_pct=float(bhat.std(ddof=1) / bhat.mean() * 100), burnup_input_gwd=b,
                           burnup_inversion='np.interp of fitted amplitude (scaled by true/expected) on true_cs137_peak(B), B in [0.7, 1.3] x input')
    # ---------------- B2 ablations (analytic, exact) ----------------
    live_ideal = 1.0
    mu_ideal = mw / live * live_ideal
    cont_all = (mu - peak_part)[idx]
    mu_nocont = mw - cont_all
    j_int = [np.where((lab == nuc) & (abs(E - e0) < 0.3))[0] for nuc, e0 in names.values()]
    int_win = sum((w[j] * rr['peak'][j][:, idx]).sum(0) for j in j_int)
    mu_noint = mw - int_win
    # all non-Cs photopeaks removed
    mu_nopk_other = mw - (pk_win - ((w[jcs] * rr['peak'][jcs][:, idx]).sum(0)))
    cs_col = D[:, 1]
    mu_cs_only = (w[jcs] * rr['peak'][jcs][:, idx]).sum(0)
    keep = [1, 4]
    D_noint = D[:, keep]
    rows = []

    def add(name, r, note=''):
        rows.append(dict(term_switched_off=name, rsd_pct=r, delta_pct_points=r - r0, ratio_to_baseline=r / r0, ratio_to_nabielek=r / G.NABIELEK_PCT, note=note))
    add('none (baseline)', r0)
    add('dead time (ideal detector, live fraction 1, same real time)', analytic_rsd(mu_ideal, D)[0], 'counts scale by 1/live')
    add('ambient background', analytic_rsd(mw - bg_win, D)[0], 'HPGe Table-5 lines, continuum kept')
    add('Compton continuum of the pebble lines', analytic_rsd(mw - cont_lines, D)[0], 'continuum from the inventory lines removed; ambient background kept')
    add('all continuum and ambient background', analytic_rsd(mu_nocont, D)[0], 'peaks only')
    add('interferers removed from the data, fit unchanged', analytic_rsd(mu_noint, D)[0], 'Nb-97, Ce-143, I-132 photopeaks removed; the 5-column fit still estimates them')
    add('interferers removed from data and fit', analytic_rsd(mu_noint, D_noint, col=0)[0], 'fit has Cs-137 + step only: the variance cost of fitting the interferers is removed too')
    add('all other photopeaks removed (Cs-137 photopeak + continuum + bg only)', analytic_rsd(mu_nopk_other, D)[0], 'includes the 3 interferers and any other in-window photopeaks')
    add('only the Cs-137 photopeak (Poisson floor sqrt(N)/N)', analytic_rsd(mu_cs_only, D)[0], 'no continuum, no interferers; the fit still carries 5 columns')
    add('sensitivity nuisance fixed at 1', r0, 'already 1.0 in the acceptance case (rsd_paper sens=1); no change by construction')
    add('exact inventory (no interpolation error)', r0, 'inventory enters the expected counts only; no variance term, only a deterministic bias (see inventory_interp_check)')
    # toy-set nuisance: sigma 0.08 lognormal sensitivity, informational, burnup-level quadrature sum
    tot_toy = float(np.sqrt(r0 ** 2 + (G.SIG_SENS * 100) ** 2))
    # inventory interpolation check: compare with interpolation on every second grid node
    tb, col = INV._table()['b'], INV._table()['col']
    full = INV.activity(b, cool, 'Cs137')
    half = INV.activity(b, cool, 'Cs137', grid=(tb[::2], {k: v[::2] for k, v in col.items()}))
    J['inventory_interp_check'] = dict(grid_nodes=int(len(tb)), cs137_full_grid=float(full), cs137_every_second_node=float(half), rel_diff_pct=float((half / full - 1) * 100),
                                       note='upper bound on linear-interpolation error of the stored grid; a deterministic bias, not a variance')
    J['ablation'] = dict(rows=rows, toy_set_sensitivity_sigma=G.SIG_SENS, rsd_with_toy_sensitivity_quadrature_pct=tot_toy,
                         toy_sensitivity_note='the toy dataset draws lognormal(0, 0.08) sensitivity; in quadrature that adds 8 percent to any burnup estimate, which already exceeds 6.5 percent. Not part of the Nabielek comparison (statistical only).')
    # dominance
    drop = {r['term_switched_off']: r['delta_pct_points'] for r in rows[1:9]}
    dom = min(drop, key=drop.get)
    J['dominant_term'] = dict(term=dom, delta_pct_points=drop[dom])
    # F1/F2 gate values
    st = {'cs137_flux_check': None}
    J['gates'] = dict(F1_incident_rate_above_50kcps=bool(n_inc > 50000.0), F1_live_below_0p7=bool(live < 0.7), F1_triggered=bool(n_inc > 50000.0 or live < 0.7),
                      F2_live_below_0p7=bool(live < 0.7), live_threshold=0.7, incident_rate_cps=float(n_inc), live_fraction=float(live),
                      omega_over_S6_1e8=om / 1.0e-8,
                      S5_model_rate_at_88p41_gwd_100h_cps=float(G.rate_of(DET, 88.41, 100.0, om, 'incident')),
                      S5_cited_rate_with_1in_SS_cps=30000.0,
                      S5_note='model has no 1 in. steel attenuator and no 0.5 mm collimator, so the model rate is an upper bound for the S5 setup')
    J['table1_ratios'] = {k: v['ratio'] for k, v in G.table1_comparison().items() if isinstance(v, dict)}
    J['runtime_s'] = time.time() - t0
    json.dump(J, open(OUT, 'w'), indent=1)
    print(json.dumps({k: J[k] for k in ('detector', 'result', 'replicates', 'dominant_term', 'gates')}, indent=1)[:5000])
    for r in rows:
        print('%-90s %7.3f %+7.3f' % (r['term_switched_off'], r['rsd_pct'], r['delta_pct_points']))


if __name__ == '__main__':
    main()
