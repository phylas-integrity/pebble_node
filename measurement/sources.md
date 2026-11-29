# T1.1 sources (isotope inventory, toy scale)

Status of the brief's named sources: none of LA-UR-25-29541, Nabielek 2020, ORNL/SPR-2019/1329 appendices or an HTR-PM BUMS paper
could be retrieved with a per-isotope activity-versus-burnup table (searches in logs/T1.1/searches.md). No value is digitized from a plot.
Every inventory value is class (c): computed by code from ENDF/B-VIII.0 nuclear data with the model below. Nothing is typical-value or invented.
Model-level unsourced choices are listed under "Assumptions" with sensitivity runs in results/T1.1.json.

## Superseded held-out check (first version, uniform 5 GWd/tHM grid; result kept in results/T1.1.json as superseded_check)

- Build the table at 5 GWd/tHM spacing, B = 0, 5, ..., 200.
- Hold out every odd multiple of 5: B = 5, 15, ..., 195. Interpolate each held-out point linearly in B from its two neighbours on the 10 GWd/tHM grid.
- Metric: relative error |interp - model| / model, per isotope, at zero cooling, for every held-out point.
- Pass criterion from the brief: error below 2 percent. It is applied to every isotope at every held-out point with B >= 15 GWd/tHM.
- Also reported: the point B = 5 (below the first interior pair, where quadratic activation products are expected to fail), the max error per isotope,
  where it occurs, and the smallest B above which the error is under 2 percent for every isotope.
- If the criterion fails anywhere in B >= 15, acceptance is reported as failed with the numbers; the threshold is not changed.

## Pre-registered held-out check, delivered grid (rework; written before this check was computed)

- Delivered grid (design choice, the brief leaves spacing open): B = 0; then 41 points B_k = round(1.1^k, 3) GWd/tHM for k = 0..40 (1.0 up to 45.259, geometric ratio 1.1);
  then 50, 55, ..., 200 (step 5). Reason: Cs-134 and Eu-154 grow almost as B^2 near zero, and a uniform grid cannot interpolate a quadratic from zero within 2 percent.
- B = 0 handling: activities are exactly 0 there. B = 0 is an exact anchor and is never a held-out point; it is excluded from the error statistic. The table is claimed
  only for B >= 1.0 (the first non-zero grid point); between 0 and 1.0 a linear interpolation is not claimed to meet the threshold.
- Held-out points: number the non-zero grid points j = 0, 1, 2, ... in increasing B. Hold out every odd j that has a right neighbour (j = 1, 3, ..., the last point
  B = 200 is never held out). Each held-out value is linearly interpolated from its two grid neighbours (j-1, j+1) of the delivered grid.
- Metric: relative error |interp - model| / model, per isotope (the 7 columns), at zero cooling, over all held-out points. Threshold: 2 percent, unchanged.
- Report: the max error per isotope and the B where it occurs. Acceptance passes only if all 7 isotopes are below 2 percent.

## Source ids (one line per value class)

- S1 (cited, design data): HTR-PM = two 250 MWth modules, 420000 pebbles recirculated up to 16 times, discharge 15 to 17 passes, limit 90 MWd/kgU.
  F. Vitullo, PSI FB-DOC-18-007, https://www.psi.ch/fast/NewsEN/FB-DOC-18-007.pdf (text saved logs/T1.1/psi_fb18007.txt). Used: 250 MW, 420000 pebbles, 90 GWd/tHM.
- S2 (cited, design data): heavy metal per pebble 6.95 g, fuel enrichment 8.6 percent, 15 passes, 70.5 days average residence per pass, from the INL Virtual Test Bed
  "Gas-Cooled High-Temperature Pebble-Bed Reactor Reference Plant Model" (https://virtualtestbed.inl.gov/htgr/htr-pm/core-multiphysics/model-description.html).
  Quoted from a web-search extract (logs/T1.1/searches.md); the page itself returned HTTP 403 to direct fetch, so these two numbers are second-hand. NRG gives 7 g per pebble.
  Check: 15 passes x 70.5 d = 1057.5 d, model irradiation time at 90 GWd/tHM is in results/T1.1.json (same within 1 percent).
- S3 (cited, calibration and validation): Zhang Li-guo, Li Tao-sheng, Fang Dong, "Effect of 239Pu in burnup measurement process in HTR-PM",
  Nuclear Power Engineering 29(4) 88-92 (2008), https://hdlgc.xml-journal.net/en/article/id/56d60669-f785-4ff6-924e-5247524bfd77 (abstract only; saved logs/T1.1/s3_abstract.txt).
  Quoted: at an expected average burnup of 80 000 MWd/tU the energy release from 239Pu fission contributes 26.7 percent of the pebble burnup, 27.2 percent of the 137Cs activity and 23.2 percent of the 134Cs activity.
  Use: 26.7 percent fixes the epithermal-to-thermal flux ratio r (one free parameter). 27.2 and 23.2 percent are NOT fitted; they are compared with the model output as validation.
- S4 (computed, nuclear data): ENDF/B-VIII.0 (NNDC, https://www.nndc.bnl.gov/endf-b8.0/zips/ENDF-B-VIII.0_nfy.zip, _decay.zip, _neutrons.zip, downloaded 2026-11-02, brief
  CHANGELOG/README in the zips). Used:
  - thermal (0.0253 eV) independent (MF8 MT454) and cumulative (MF8 MT459) fission yields of U-235, Pu-239, Pu-241;
  - decay half-lives and branching (MF8 MT457) of Cs-137, Cs-134, Eu-154, Ce-144, Zr-95, Nb-95, Nb-95m, Ru-106, Pu-241;
  - recoverable energy per fission = EFR+ENP+END+EGP+EGD+EB (MF1 MT458, neutrino energy excluded);
  - resonance parameters (MF2 MT151) of U-235, U-238, Pu-239, Pu-240, Pu-241, Cs-133, Cs-134, Eu-153, Eu-154 and MF3 MT18/MT102.
- S5 (computed, formula): Cs-137, Ce-144, Ru-106, Zr-95: dN/dt = F * Y_cum - lambda N, F from the power constraint (below).
  Y_cum is the cumulative yield (MT459), so short-lived precursors are included.
- S6 (computed, formula): Cs-134 and Eu-154 are activation products. dN(Cs134)/dt = phi sig_c(Cs133) N(Cs133) - (lambda + phi sig_c(Cs134)) N(Cs134),
  N(Cs133) from its cumulative yield less capture; Eu-154 likewise from Eu-153 (stable, cumulative yield of A=153). Independent yields of Cs-134 and Eu-154 are added.
- S7 (computed, formula): Nb-95 and Nb-95m: fed by Zr-95 decay (branches Zr95 -> Nb95 and Zr95 -> Nb95m from MT457) plus their independent yields; Nb95m -> Nb95 by IT (MT457 branch).
- M1 (model): burnup B [GWd/tHM] = P_spec t / 8.64e7 J/g with P_spec = 250e6 W / (420000 x 6.95 g) (S1, S2), constant in time. Fissions per second per gHM F = P_spec / sum_i f_i Q_i.

## Model (formulas)

1. States per initial gHM: U-235, U-238, Pu-239, Pu-240, Pu-241, Cs-133, Cs-134, Cs-137, Zr-95, Nb-95m, Nb-95, Ru-106, Ce-144, Eu-153, Eu-154.
   Heavy-metal chain U-238 -> (U-239, Np-239 treated as instantaneous) -> Pu-239 -> Pu-240 -> Pu-241 (decay lambda from MT457) with one-group cross sections below. U-236, Pu-242 and U-238 fast fission are not tracked.
2. One-group cross section: sigma_eff = sigma_M(T) + r I_epi, with
   sigma_M = integral sigma(E) M(E) dE, M(E) = E/(kT)^2 exp(-E/kT) (flux Maxwellian, normalised to 1),
   I_epi = integral sigma(E) D(E)/E dE up to 1e5 eV, D(E) = 1/(1 + (Ec/E)^4), Ec = m kT.
   r is the epithermal flux per unit lethargy divided by the thermal (Maxwellian) flux.
3. sigma(E): s-wave (l=0) resolved-resonance reconstruction from MF2: Reich-Moore (LRF=3; U-235, U-238, Pu-239, Pu-240, Pu-241) and single-level capture sum for MLBW (LRF=2; Cs-133, Eu-153, Eu-154),
   plus MF3 background; s-wave unresolved-range average capture (narrow-resonance form 2 pi^2/k^2 g Gn Gg / (D G)) above the resolved range for LRF=2 unresolved data.
   The reconstructed 0.0253 eV capture and fission values are stored in results/T1.1.json (xs_0.0253); they were not compared with any published table in this task.
4. Flux: phi(t) from F = phi sum_i N_i sigma_f,i, i.e. constant specific power.
5. r is solved so that the cumulative Pu-239 energy share at B = 80 equals S3's 0.267.

## Assumptions and known omissions (all affect absolute values, none is a typical-value fill-in)

- A1 neutron temperature T = 1000 K and joining energy Ec = 5 kT are modelling choices, not sourced. Sensitivity (T = 800, 1200 K; m = 3, 8) is in results/T1.1.json, with r re-fitted to S3 each time.
- A2 constant specific power; real pebbles see pass-to-pass power variation (S1 says pebbles are recirculated up to 16 times) and out-of-core time between passes is not modelled.
- A3 p-wave and higher resonances are omitted in the resolved range (U-238 and Pu-240 have l=1 sets); U-238 and Pu-240 unresolved ranges (LRF=1) are not included; so resonance integrals are slightly low for those.
- A4 fission yields at 0.0253 eV only; U-238 and Pu-240/242 fission and U-236 production ignored. Energy per fission excludes capture gamma energy, so fissions per GWd are slightly overestimated.
- A5 Cs-133 capture is all assumed to populate Cs-134 ground state (Cs-134m, 2.9 h, branches partly to Ba-134 in the ENDF decay file; effect bounded above by that branching, not computed).
- A6 Cs-137, Ce-144, Ru-106, Zr-95 neutron capture is not modelled; activity reported for the named parent only (Ba-137m, Pr-144, Rh-106 daughters are not columns).
- A7 Values above 90 GWd/tHM extrapolate the same constant-power irradiation beyond the design discharge burnup (S1: limit 90 MWd/kgU).
- A8 Cs-137/Cs-134 etc. are Bq per gram of initial heavy metal at zero cooling; cooling is analytic (single exponential, Zr-95/Nb-95m/Nb-95 Bateman) in inventory.py.

## Validation against published relations (rework)

- No published measured discharged-pebble Cs-137 or Cs-134 activity, or Cs-134/Cs-137 ratio, for HTR-10 or HTR-PM was found in two searches (the INET HTR-10 slides give only
  non-destructive/destructive activity ratios and the burnup formula; see sources_for_T1_3.md). No measured-value validation is claimed.
- What was compared (published relation, not a measurement): INET HTR-10 slides, BU = A137 / (lambda137 gamma137 N_HM) with gamma137 = 0.0634, applied to the model Cs-137 activity per
  initial heavy-metal atom, against the model's own true FIMA (fissions from the energy tallies / initial HM atoms). Ratio formula/true at 10, 50 and 90 GWd/tHM is in
  results/T1.1.json (validation_inet_formula), about 0.97 to 0.98. The offset is expected: 0.0634 is HTR-10's yield (17 percent enrichment) versus ENDF/B-VIII.0 thermal
  Cs-137 cumulative yields of U-235, Pu-239 and Pu-241 here, and the model includes decay during irradiation.
