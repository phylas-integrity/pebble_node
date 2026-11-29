# T1.3 sources (spectrum generator, toy scale)

Class tags: (a) read in a document I opened, (b) web-search extract only (document not opened), (c) computed by code from cited inputs, (d) assumption, unsourced.

## Acceptance targets
- N1 (b, plan-stated, partly verified): Nabielek, B. Liu, M. Liu, "Burnup measurement error analysis of HTR fuel spheres using ab-initio Monte-Carlo simulations",
  Nuclear Engineering and Design, July 2020. A web-search extract (not the paper) says: one-sigma relative statistical uncertainty of +-6.5 percent at 9.2 percent FIMA
  (final burnup of a 200 MWth MODUL reference case) for traditional gamma measurement systems, from very short measurement times and peak interference at short cooling;
  the restriction per pass is 55 h cooling and 10 s measurement time. It is a simulated uncertainty, not a measured one. Search results also list a ResearchGate page for it;
  I did not open the paper. Treat 6.5 percent at 9.2 percent FIMA, 10 s, 55 h as "plan-stated, citation not fully verified".
- N2 (a): INET HTR-10 spent fuel element slides (Chen Xiaotong, IAEA event 321, 2022-09-18), see sources_for_T1_3.md. The slides give the detector (HPGe), a collimator, a rotating stage,
  and the Cs-137 burnup formula, but no count time, no cooling time, no 662 keV relative standard deviation. INET's conditions for "RSD below 3 percent" are NOT in these slides (SUPERSEDED: R3 supplies them).
- N3 (b, different system, not INET): arXiv 2510.08835 (bent-crystal spectrometers for pebble bed burnup measurement). A fetch summary reports its Table 3 with measurement time 20 s,
  fuel decay time 1.5 d, detector-to-crystal distance 350 cm, and the sentence that the high activity makes HPGe operation difficult without increased cooling time and substantial
  shielding or detector distance. Not used as a target; it only shows that 20 s is also used elsewhere.

## Inputs
- S1 (c): isotope activities per gHM: measurement/inventory.py activity(), table measurement/inventory.csv (T1.1, ENDF/B-VIII.0 based, valid 1 to 200 GWd/tHM).
- S2 (a, second-hand value): heavy metal per pebble 6.95 g (sources.md S2).
- S3 (c): gamma lines and intensities: ENDF/B-VIII.0 decay sublibrary, MF8 MT457, STYP 0 discrete lines, from logs/T1.1/dl/x/ENDF-B-VIII.0_decay (NNDC download of T1.1).
  Files used: dec-056_Ba_137m1, dec-055_Cs_134, dec-063_Eu_154, dec-058_Ce_144, dec-059_Pr_144, dec-040_Zr_095, dec-041_Nb_095, dec-041_Nb_095m1, dec-044_Ru_106, dec-045_Rh_106.
  Ba-137m, Pr-144 and Rh-106 are taken in secular equilibrium with their parents; branching parent to daughter ground state or isomer read from the parent's MT457 modes
  (Cs-137 to Ba-137m 0.9470). Photon intensity of the 661.657 keV line is 0.899 per Ba-137m decay, which gives 0.8513 per Cs-137 decay. Cut-off: lines with intensity per parent decay below 0.001 dropped (d).
- S4 (a): detector response, FWHM, dead-time tau (NaI 22 us, HPGe 16 us), crystal sizes: measurement/response.py, cited in sources_T1_2.md.
- S5 (c): FIMA to GWd/tHM: 1 FIMA percent = 0.01 fissions per initial heavy-metal atom; energy per fission Q = 194.08 MeV (U-235, ENDF/B-VIII.0, neutrino excluded, logs/T1.1/model_info.json);
  mean heavy-metal atomic mass from the 8.6 percent enrichment (sources.md S2). Result 9.11 GWd/tHM per percent FIMA, 9.2 percent FIMA = 83.85 GWd/tHM.
- S6 (a): ambient background. Thakur et al., arXiv:2308.11725, "Spectroscopic performance evaluation and modeling of a low background HPGe detector using GEANT4"
  (IIT Ropar; opened; text saved logs/T1.3/snu.txt, the file name is a misnomer). 33 percent relative efficiency coaxial HPGe, ORTEC GEM30P4-83-RB, above ground, 24 h ambient spectrum.
  Table 5 "Without Shield (X)" counts/day: 238.6 keV 37812; 295.3 keV 16937; 351.9 keV 31365; 511.0 keV 14956; 583.2 keV 21159; 609.3 keV 32746; 661.7 keV 858; 806.4 keV 1084;
  835.6 keV 1356; 911.2 keV 16609; 1120.3 keV 9411; 1173.2 keV 654; 1332.5 keV 464; 1460.8 keV 61137; 1764.5 keV 8916; 2614.5 keV 19101. "Active volume of about 120 cm3".
  The shielded values (about 1.7 percent of unshielded over 40 to 2700 keV) are not used: unshielded is the conservative choice and the shield of a hot cell is not documented.
  The paper's text quotes a total of 116 counts/day, which is inconsistent with Table 5 (the peaks alone sum to about 2.7e5 counts/day); Table 5 is used and the inconsistency is flagged.
  This background has peaks only (no continuum), so it is a lower bound for an ambient background.
- A1 (d): NaI background: HPGe sum scaled by crystal volume (347.5 cm3 from response.py over 120 cm3). No cited NaI value was found.
- A2 (d, SUPERSEDED by R2/R3 and the REWORK section; kept for the record of attempt 1): collimated geometry. No collimator dimensions are in any retrieved document. The geometry is one number OMEGA per detector (fraction of 4 pi emission reaching the detector),
  set so that the dead-time fraction at the worst grid corner (200 GWd/tHM, 6 h cooling) equals 20 percent. The 20 percent is an assumption. Sweep over 5, 10, 20, 30, 50 percent in the JSON.
- A3 (d): no self-attenuation in the pebble or collimator; uniform emission; photons on axis (T1.2 response is for on-axis normal incidence).
- A4 (d): peak window half-width 1.5 FWHM (HPGe), side-band bins and template-fit range 250 to 1100 keV are analysis choices.
- A5 (d): sensitivity per (run, pebble) lognormal, sigma 0.08, median 1 (brief). Cooling uniform 6 to 72 h (brief). Count time 20 s (brief), taken as real (clock) time; live time = real time / (1 + n tau).
- T1.2 limits that carry over: backscatter weight 0.10 unsourced (swept: 0, 0.1, 0.2); HPGe continuum about four times too weak; HPGe peaks fall in one 7.8 keV bin.

## Constants quoted in spectra_report.md (definitions and ENDF/B-VIII.0 line energies, keV)
- Grid: 256 bins over 0 to 2000 keV (brief).
- Lines named in the report (ENDF/B-VIII.0 MT457 energies, rounded): Cs-134 605 (604.721) and 796 (795.864) and 802 (802.0); Nb-95 766 (765.8); Zr-95 724 (724.2); Nb-97 658 (658.1, not in the table);
  Pr-144 2186 (2185.7).

## REWORK (attempt 2): geometry source, PRE-REGISTERED before recomputing
Class tags as above. Sources found in this rework:
- R1 (b, search-extract + INIS record page, paper not opened; ScienceDirect and ResearchGate returned HTTP 403): Nabielek, M. Liu, B. Liu, Nucl. Eng. Des. (July 2020), INIS record 7qjw4-dpe14 and
  ScienceDirect pii S0029549320301254 (abstract only). Abstract text: one-sigma relative statistical uncertainty +-6.5 percent at 9.2 percent FIMA with "traditional gamma measurement systems";
  per pass restricted to 55 h cooling and 10 s measurement; longer times, higher count rates and narrower photopeaks could bring it to 2-3 percent. The abstract gives NO detector type, size,
  distance, collimator or dead time.
- R2 (b, search-extract of a figure caption in a Nabielek paper in Nucl. Eng. Des. 2020, found via a search result; the extract does not say which figure): "traditional counting equipment ... is limited
  to a maximum of 15 kcps" versus a predicted 90 kcps gamma system. This is the only citable count-rate operating point of the target study's own setup. It is a search-snippet value.
- R3 (a, opened, text in logs/T1.3/arxiv1305_0903.txt): Yan Weihua, Zhang Li-Guo, Zhang Zhao, Xiao Zhi-Gang (Tsinghua University Department of Physics and Institute of Nuclear Energy
  and Technology), "Conditioning the gamma spectrometer for activity measurement at very high background", Chinese Physics C 33 (2009), arXiv:1305.0903. Section 2: ORTEC HPGe, crystal 62.6 mm
  diameter x 43 mm high, about 30 percent efficiency for Co-60; DSPEC+ electronics; Co-60 simulates input background 10 to 150 kcps; Cs-137 placed to give about 30 s-1 (CS1, real time 10 s) or
  130 s-1 (CS2, real time 25 s) in the detector (Table 1). Introduction: expected radiation on the HPGe "tens of x10^3 s-1 to more than 150 x10^3 s-1" depending on shielding, collimation and cooling.
  Section 3 (Fig. 7, Fig. 8 text): "At the typical radiation level of 30 x10^3 s-1 incident rate for the deep burnup fuel element with a 137Cs counting rate at about 130 s-1, the precision of the net rate
  is better than 3%"; "a precision of 2.8% is again estimated for the deep burnup element in 25-second measurement in the MPBR application under design". Abstract: precision "consistently below 2.8%".
  Caveat stated by the authors: real background is more complex, so some deterioration is expected. The experiment uses a Co-60 point source as background, not a pebble spectrum.
- R4 (a, patent text via fetch, not INET): EP1595264A2 / US7349517: Cs-137 AVR measurement times 20 to 40 s, modern pebble bed decay time about 2 days, "mean error of +10 percent cannot be undercut". Context only.
- No source gives a collimator or source-detector distance for the target study. Geometry-not-sourced for distance; a COUNT-RATE operating point is sourced instead (R2, R3).

PRE-REGISTRATION (written before any recomputation):
- Part 1 geometry G1 (primary): per detector, OMEGA is set so that the MEASURED (throughput, after dead time) total rate m = n/(1+n tau) equals 15 kcps (R2) for the Nabielek reference pebble
  (9.2 FIMA percent = 83.85 GWd/tHM, 55 h cooling, sensitivity 1, background included in n). n = m/(1 - m tau). tau as in S4 (HPGe 16 us, NaI 22 us). Rationale: the highest-rate pebbles in the target
  system are final-burnup pebbles at 55 h, and the cap applies to the equipment, not to the pebble.
- Part 1 variant G1c (reported as sensitivity only): the same 15 kcps measured-rate cap applied at the plan grid corner (200 GWd/tHM, 6 h).
- Part 1 variant G2 (sensitivity only, INET): input (incident) total rate 30 kcps (R3 deep burnup) at the reference pebble.
- Success criterion unchanged: ratio to 6.5 percent in [1/1.5, 1.5], i.e. RSD in [4.33, 9.75] percent, both detectors. Nothing is tuned to reach the band. If G1 fails, the failure is reported.
- Part 2 conditions P2 (R3, INET/Tsinghua): HPGe, incident total rate 30 kcps at the reference deep-burnup pebble (9.2 percent FIMA, 55 h), real time 25 s; criterion RSD < 3 percent. Secondary reading P2b: net
  Cs-137 rate in the detector equal to 130 s-1 (photopeak rate scaled by OMEGA), 25 s. Both reported; P2 is primary. The model has pebble spectrum background, not Co-60; the 2.8 percent in R3 is
  the experimental number, the criterion applies to our simulated RSD.

## REWORK 2 (attempt 3): MODEL COMPLETENESS, PRE-REGISTERED before any uncertainty was recomputed
Reason (physics, not a fit to the target): attempt 2 had only the 7 T1.1 isotopes. At 55 h cooling short-lived fission products and Np-239 are present in a real pebble spectrum and some
radiate within a bin or two of 661.657 keV (I-132 667.7 keV fed by Te-132, Nb-97 657.9 keV fed by Zr-97, La-140 fed by Ba-140, ...). At 256 bins (7.8 keV) these share bins with the Cs-137 line.
Data (all c, ENDF/B-VIII.0 files already downloaded by T1.1 in logs/T1.1/dl/x): neutron-induced fission yields (nfy sublibrary, thermal point 0.0253 eV, independent and cumulative) for U-235, Pu-239,
Pu-241; decay sublibrary (half-lives, branching, MF8 MT457 gamma lines). Fission split and irradiation length from the T1.1 one-group model (inventory.run_model, P_SPEC, cross sections from T1.1).
- Z1 INCLUSION CRITERION (fixed now). Candidate set = every fission-product nuclide (including isomers) with a yield entry in the nfy file of U-235, Pu-239 or Pu-241, plus Np-239 (U-238 capture).
  Excluded as already modelled by T1.1: Cs-137 (and Ba-137m), Cs-134, Eu-154, Ce-144 (and Pr-144), Zr-95, Nb-95, Nb-95m, Ru-106 (and Rh-106). For each candidate, at 9.2 FIMA percent (83.85 GWd/tHM) and 55 h cooling,
  compute its activity (model Z2) and, for each ENDF gamma line with E in [50, 2000] keV and intensity >= 0.1 percent per decay, the emission rate A*I. REFERENCE = Cs-137 662 keV emission rate = A(Cs-137)*0.8513.
  A candidate is INCLUDED if (a) any line has emission rate >= 1 percent of REFERENCE, or (b) any line with intensity >= 0.1 percent lies within +-20 keV of 661.657 keV and has emission rate >= 1e-4 of REFERENCE
  (floor added so that a nuclide with a negligible activity does not enter; 1e-4 of the reference is far below Poisson noise of the peak). Nothing else is added or removed after seeing results.
  The screening is repeated at 20 GWd/tHM and 200 GWd/tHM only as a report item (the list is the 9.2 FIMA, 55 h list).
- Z2 IRRADIATION MODEL for the added nuclides (an APPROXIMATION; a real pebble has about 15 passes with a varying power history and the last pass differs): constant specific power P_SPEC (T1.1), duration
  T_irr = B*8.64e7/P_SPEC seconds, fission rate per fissile nuclide taken constant at its value at discharge (from the T1.1 depletion at burnup B), so the fission split is the discharge split.
  Source of nuclide X = Yc_X - b_eff*Yc_P for the dominant longer-lived precursor P (largest b_eff*Yc_P), with b_eff the branching from P to X through intermediate nuclides shorter-lived than X (treated as prompt);
  P in turn is fed in the same way (chains up to depth 3). So Te-132 -> I-132, Zr-97 -> Nb-97, Ba-140 -> La-140, Mo-99 -> Tc-99m etc. are explicit Bateman chains; all other precursors are prompt.
  Yields are the thermal (0.0253 eV) ENDF values; no spectrum correction. Np-239: capture rate of U-238 (N238*sigma_c*phi from T1.1), U-239 (23 min) prompt, saturation factor (1-exp(-lambda T_irr)) then decay.
  Activation products other than Np-239 (structure, Ag-110m, Co-60), delayed-neutron and (n,gamma) on fission products other than T1.1's are not modelled.
- Z3 METRIC unchanged: part-1 primary RSD = SD/mean of the net Cs-137 662 keV estimator (HPGe: side-band, NaI: template fit, as in attempt 2); band [4.33, 9.75] percent both detectors. Also reported (not criterion):
  SD relative to the true Cs-137 photopeak, the estimator bias, and both estimators for both detectors. Geometry rule G1 (15 kcps measured at the reference pebble) is unchanged and is re-solved with the added activity.
  Part 2 (Yan et al. conditions, RSD < 3 percent) recomputed with the same code. Same sampling seed (1303) for the toy set.

## REWORK 3 (attempt 4): MULTI-COMPONENT MAXIMUM-LIKELIHOOD ESTIMATOR, PRE-REGISTERED before any acceptance number was computed with it
Reason: at 256 bins (7.8 keV) the side-band estimator (HPGe) cannot separate I-132 667.7 keV and Nb-97 657.9 keV from Cs-137 661.7 keV, and the NaI template estimator omits the short-lived nuclides.
Criterion, geometry (G1), nuclide list (Z1/Z2), seeds and band [4.33, 9.75] percent / threshold 3 percent are NOT changed. Only the estimator of the net Cs-137 662 keV counts changes.
- E1 ESTIMATOR (same for HPGe and NaI, parts 1 and 2, toy set). Per spectrum, Poisson maximum likelihood with non-negative amplitudes, fit window 550 to 900 keV (bins whose centre lies in the window).
  Expected counts in bin b = sum_k a_k T_k(b). Components k (10): (1) Cs-137 (Ba-137m 661.657 keV line and its response); (2) Cs-134; (3) I-132/Te-132 group; (4) Nb-97/Zr-97 group (Nb-97, Nb-97m, Zr-97;
  one shared amplitude, the 743 keV Zr-97 line fixes the 658 keV Nb-97 line); (5) La-140/Ba-140 group; (6) "other" = every remaining nuclide in the generator line table (Np-239, Zr-95, Nb-95, Nb-95m, Ce-144/Pr-144,
  Ru-106/Rh-106, Eu-154 and all other screened short-lived nuclides), one shared amplitude; (7) ambient background shape (Table 5 lines broadened with the detector FWHM); (8 to 10) continuum: three non-negative ramps
  (constant, rising linear, falling linear across the window), which span any non-negative linear continuum. Group templates are the T1.2 detector response (same grid as the data) weighted by the
  line emission rates A*I of the group members.
- E2 TEMPLATE INPUTS: the pebble cooling time (known: logged at discharge in practice; rounded to 1 h) and a FIXED reference burnup REF_B = 62.25 GWd/tHM (median burnup of the 10000-row toy sample, a label statistic
  fixed before any acceptance number). The estimator takes no burnup argument and never reads the true burnup; the shape mismatch between REF_B and the true burnup appears as bias and is reported.
- E3 SOLVER: multiplicative EM (Richardson-Lucy) updates a_k <- a_k * sum_b T_kb y_b / mu_b with unit-sum templates, start a_k = (window counts)/10, fixed 3000 iterations (convergence checked against 12000 on a subsample and reported).
  The Cs-137 net photopeak counts are a_1 * (photopeak counts of the 661.657 keV line in the Cs-137 template per unit amplitude). Cs-134 net: same with the 604.721 keV photopeak.
- E4 UNCERTAINTY: SD of the fitted net Cs-137 counts over Poisson draws (3000 draws), reported as SD/mean (the pass-fail number) and SD/true, with the bias (mean/true - 1). The side-band (HPGe) and previous NaI template
  numbers are kept under superseded_attempts.
- E5 INFORMATIONAL ONLY (not acceptance): the same estimator at 4096 bins (0.488 keV) over 0-2 MeV for HPGe, parts 1 and 2 (1000 draws), same geometry (OMEGA unchanged), to show the cost of the 256-bin constraint.
- If the 256-bin acceptance fails it is reported as failed. Nothing is tuned after seeing results.

## REWORK 4 (attempt 5, last): THE PAPER ITSELF AS TARGET, PRE-REGISTERED before any acceptance number was computed with it
Source N4 (a, opened as an extract supplied by the user, measurement/refs/NABIELEK_2018_extract.md; PDF measurement/refs/Nabielek_Liu_Liu_HTR2018-0034.pdf): Nabielek, Liu, Liu, HTR 2018 paper 0034 (same authors and result as the 2020 NED paper).
Quoted facts used (values in the extract): Table 1 counts Nb-97 77, Cs-137 103, Ce-143 12, I-132 150, background 155 in 646-676 keV; 55 h cooling; 10 s; 9.2 FIMA percent; count rate below 15 kcps; FWHM 1.8 keV; about 0.5 keV channels;
estimator = linear least squares of four peak areas plus background with a relative 2:1 step at the La-140 Compton edge 668 keV, positions and widths fixed a priori; relative error about 0.66 / sqrt(N137); 6.5 percent from 50,000 runs.
F1 SETUP (primary, part 1): HPGe, 9.2 FIMA percent (83.85 GWd/tHM), 55 h, real time 10 s, sensitivity 1, total measured rate 15 kcps at the reference pebble (rule G1 unchanged; cited now to the paper p.2 and p.3), 4096 bins over 0 to 2 MeV (0.488 keV per bin).
The data are the generator's full model spectra (all 45+8 nuclides, T1.2 response, ambient background), Poisson-sampled; the estimator below does not know the generator's other lines.
F2 FWHM: the estimator width is the T1.2 HPGe model value at 661.657 keV (primary, about 1.98 keV, the same value the data peaks have). Sensitivity: estimator width fixed to the paper's 1.8 keV (data unchanged).
F3 ESTIMATOR (peaks.paper_ls): window 646 to 676 keV (bins whose centre lies inside). Expected counts in bin b: mu_b = sum_{k=1..4} A_k g_k(b) + B s(b). g_k(b) = Gaussian of area 1 integrated over the bin (centre E_k, fixed sigma = FWHM/2.3548),
E_k = 657.9, 661.6, 664.6, 667.7 keV (Nb-97, Cs-137, Ce-143, I-132; the paper's values). s(b) = bin-integrated step: relative height 2 for energies below 668 keV and 1 above (the Compton edge of the La-140 867.8 keV line, edge energy 668 keV).
Ordinary (unweighted) linear least squares for (A_1..A_4, B) via numpy lstsq. Net Cs-137 counts = A_2. 5 free parameters. No non-negativity constraint. Stated assumption: the 2:1 step is high below the edge (a Compton continuum falls at its edge); the paper extract does not give the direction.
F4 DRAWS: 10000 Poisson draws (>= 5000), seed 7, of the window bins only (equivalent to drawing the full spectrum and cutting). Reported: RSD = SD/mean of A_2 (the pass-fail number), bias = mean(A_2)/true Cs-137 photopeak - 1,
SD/true, and the paper's own approximation 0.66/sqrt(N137) with N137 = the model's expected Cs-137 662 keV photopeak counts (and with the paper's 103 as a cross-check).
F5 BAND: part 1 passes if the HPGe RSD lies in [4.33, 9.75] percent (6.5/1.5 and 6.5*1.5, ASSUMPTIONS 9). The acceptance part 1 is HPGe only because the paper's system is a Ge system (ASSUMPTIONS 14); NaI is not evaluated with the 4096-bin paper estimator.
F6 PART 2: Yan et al. conditions (R3: HPGe, incident total rate 30 kcps at the reference pebble, 25 s) with the F3 estimator at 4096 bins, 9.2 FIMA percent and 55 h cooling (R3 does not give the cooling time of its deep-burnup element; the 55 h of the target study is used).
OMEGA from the stored P2 geometry (rule P2 unchanged). Threshold: RSD below 3 percent. 10000 draws, seed 31.
F7 256-BIN VALUE (not acceptance): the same F3 estimator on the 256-bin production grid (7.8125 keV): window = the bins overlapping 646 to 676 keV (5 bins) with the same 5 parameters, solved by minimum-norm lstsq (underdetermined or nearly so, expected to be useless); reported next to the rework-3 256-bin ML value.
F8 VALIDATION (independent, not tuned): the generator's expected counts at F1 vs Table 1. Peak counts = expected photopeak counts (all bins) of the ENDF line nearest each energy within 0.3 keV for the labelled nuclide, after dead time, 10 s.
Background counts = expected total counts in 646 to 676 keV minus those four photopeaks. Ratios model/paper reported; the generator is not adjusted. Ce-143 is in the nuclide list (SL.SELECTED).
If acceptance fails it is reported as failed. Nothing is tuned after seeing results.
