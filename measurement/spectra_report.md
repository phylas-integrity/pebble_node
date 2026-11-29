# T1.3 spectrum generator: report (toy scale)

Files: measurement/gen_spectra.py, measurement/peaks.py, measurement/spectra_toy.h5, results/T1.3.json, measurement/figs/T1_3_spectra.png, measurement/sources_T1_3.md.

## CURRENT RESULT (attempt 5, rework 4, last): the paper setup and the paper estimator. Part 1 PASSES, part 2 FAILS; acceptance FAILS.
Pre-registered in sources_T1_3.md REWORK 4 (F1 to F8) before any acceptance number. Target: Nabielek, Liu, Liu, HTR 2018 paper 0034 (measurement/refs/NABIELEK_2018_extract.md; ASSUMPTIONS 14).
Setup F1: HPGe, 9.2 FIMA percent (83.85 GWd/tHM), 55 h cooling, 10 s, measured rate capped at 15 kcps (geometry rule G1; OMEGA 1.325e-09), 4096 bins over 0 to 2 MeV (0.488 keV), data = full generator spectra.
Estimator F3 (the paper's): ordinary linear least squares over 646 to 676 keV of four unit-area Gaussians (657.9, 661.6, 664.6, 667.7 keV, positions and width fixed) plus a background with a 2:1 step at 668 keV (high below the edge;
the direction is my assumption, the extract does not give it). Width = T1.2 model value 1.98 keV (primary); sensitivity at the paper's 1.8 keV. 10000 Poisson draws.

| quantity | RSD (SD/mean) | bias | SD/true | criterion | result |
| --- | --- | --- | --- | --- | --- |
| part 1 HPGe, FWHM 1.98 keV, 4096 bins | 7.80 percent | -12.59 percent | 6.82 percent | 4.33 to 9.75 percent | PASS (ratio to 6.5 percent: 1.20) |
| part 1 HPGe, estimator width 1.8 keV | 8.46 percent | -22.28 percent | 6.58 percent | 4.33 to 9.75 percent | PASS (sensitivity) |
| part 1 HPGe, 256 bins, same estimator (5 coarse bins, minimum-norm) | 21.42 percent | 15348546 percent | not meaningful | not acceptance | useless: 5 parameters on 5 bins |
| part 1 HPGe, 256 bins, rework-3 ML estimator | 14.02 percent | -0.31 percent | not applicable | not acceptance | above band |
| part 2 HPGe, 30 kcps incident, 25 s, 4096 bins | 4.21 percent | -12.63 percent | 3.68 percent | below 3 percent | FAIL |
| part 2 HPGe, 256 bins, same estimator | 11.61 percent | not meaningful | not meaningful | not acceptance | useless |

Paper's own approximation 0.66/sqrt(N137): with the model N137 = 293.8 expected Cs-137 photopeak counts it gives 3.85 percent; with the paper's 103 counts it gives 6.50 percent
(the paper's 6.5 percent). Part 2 approximation with the model count 993.1: 2.09 percent.

### Independent validation against Table 1 (not tuned; the generator was not adjusted)
| quantity | model | paper | ratio model/paper |
| --- | --- | --- | --- |
| Nb-97 657.9 keV | 539.0 | 77 | 7.00 |
| Cs-137 661.6 keV | 293.7 | 103 | 2.85 |
| Ce-143 664.6 keV | 80.7 | 12 | 6.73 |
| I-132 667.7 keV | 2628.0 | 150 | 17.52 |
| background 646 to 676 keV | 467.2 | 155 | 3.01 |
Ce-143 is in the nuclide list. The model counts exceed the paper's for every entry, by a factor 2.9 for Cs-137 and 17.5 for I-132, so the I-132 to Cs-137 line ratio is 6.1 times the paper's
(model I-132 and Cs-137 counts above, paper 150 and 103). Peak counts after dead time (live fraction 0.760).

### Reading of the result (honest)
The part-1 pass is NOT an independent confirmation of the model. The model has 2.9 times the paper's Cs-137 counts, which on its own would make the error about 3.85 percent by the paper's 0.66/sqrt(N) rule.
The fit lands at 7.80 percent because the model's I-132 and Nb-97 are far stronger relative to Cs-137 than in the paper (I-132 counts against Cs-137 counts: see the table, paper 150 against 103), which inflates the interference variance,
and because the estimator is biased (-12.59 percent: the fixed 2:1 step and the Gaussian model do not match the generator's continuum). Two errors (too many counts, too much interference) cancel to land in the band.
Probable causes of the count mismatch (not tested): the fission-product inventory model (single-pass one-group irradiation, Z2) versus a multi-pass MODUL history, the unsourced geometry (only the 15 kcps cap is cited, and the 15 kcps in the paper
may be the incident and not the measured rate), and unmodelled shielding/absorbers that suppress low-energy and Zr/Nb-95 lines. Part 2 fails at 4.21 percent with the same estimator (bias -12.63 percent); the 256-bin ML value from rework 3 was 7.47 percent.
The 256-bin production grid cannot support the paper's estimator (the four lines span less than two bins); the 256-bin ML number is informational and fails the band.

Everything below this section is history. Estimators and numbers quoted below (attempts 1 to 4) are SUPERSEDED; they are kept under superseded_attempts in the JSON.


## What was built
gen_spectra(burnup, cooling_h, sensitivity, background_cps, count_s, detector) returns 256 Poisson counts over 0 to 2 MeV for the HPGe or NaI(Tl) model of T1.2.
Expected counts = count time x live fraction x (sum over 57 gamma lines of activity x intensity x pebble heavy metal 6.95 g x sensitivity x geometry x T1.2 response) + ambient background.
Activities come from T1.1 (ENDF/B-VIII.0 based). Lines and intensities come from the ENDF/B-VIII.0 decay data (Ba-137m, Cs-134, Eu-154, Ce-144/Pr-144, Zr-95, Nb-95, Nb-95m, Ru-106/Rh-106).
Burnup in FIMA is converted with 9.11 GWd/tHM per percent (computed, sources_T1_3.md S5): 9.2 percent FIMA is 83.85 GWd/tHM.

## Geometry (attempt 2): a cited count-rate operating point, distance and collimator NOT sourced
Attempt 1 set the geometry with an unsourced 20 percent dead-time rule (superseded, kept in results/T1.3.json as superseded_attempt). Attempt 2 pre-registered (sources_T1_3.md, REWORK section, written before recomputing)
a count-rate operating point from the target study: Nabielek's traditional counting equipment is "limited to a maximum of 15 kcps" (figure caption of the 2020 Nucl. Eng. Des. paper, seen only in a search extract; value 15 kcps is a search-snippet value).
Rule G1: per detector, the fraction of emission reaching the detector is set so the MEASURED total rate (after dead time) is 15 kcps for the reference pebble (9.2 percent FIMA, 55 h, background included).
Result: 8.976e-09 (HPGe) and 1.06e-08 (NaI); dead-time fraction at the reference pebble 0.240 (HPGe) and 0.330 (NaI); incident rate 19738 and 22385 cps. The abstract (INIS record, read) gives no detector, distance, collimator or dead time,
and the paper body was not accessible (HTTP 403), so geometry (distance plus collimator) is not sourced; only the count-rate cap is. No pebble self-attenuation.

## Acceptance part 1: Cs-137 662 keV counting uncertainty at 9.2 percent FIMA, 10 s, 55 h
Target: plus or minus 6.5 percent (Nabielek, Liu, Liu, Nucl. Eng. Des. July 2020; abstract read, simulated statistical uncertainty for traditional gamma systems; the abstract adds that longer times, higher count rates and narrower photopeaks could reach 2 to 3 percent).
Interpretation (conductor decision, unchanged): pass if the relative SD of the net peak lies in [4.33, 9.75] percent (ratio within 1.5 either way). Net = window minus linear side-band continuum (HPGe).
For NaI the side-band estimator is unusable (mean bias of -1884 percent: the 662 keV peak sits on the Compton tail of the 605 and 724 to 766 keV lines), so NaI uses a Poisson-weighted
template fit of 250 to 1100 keV with free amplitudes for Cs-137, Cs-134, Zr-95, Nb-95, Ce-144 and Ru-106 groups (best case: it uses the generator's own response).

| detector | net peak counts (mean) | relative SD (3000 draws) | ratio to 6.5 | two-sided pass |
|---|---|---|---|---|
| HPGe | 1986 | 2.27 percent | 0.35 | no (too precise) |
| NaI(Tl) | 2546 | 3.37 percent | 0.52 | no (too precise) |

Result: part 1 FAILS (both detectors below the lower edge 4.33 percent). The threshold was not changed and the geometry was not tuned.
Sensitivity to the geometry choice (pre-registered variants, relative SD HPGe / NaI, percent): G1c 15 kcps measured at the grid corner (200 GWd/tHM, 6 h): 2.48 / 3.50; G2 30 kcps incident (INET value) at the reference pebble: 1.94 / 3.12.
Attempt-1 dead-time-rule sweep (HPGe / NaI): rule 0.05: 5.36 / 9.59; 0.1: 3.70 / 6.82; 0.2: 2.58 / 4.71; 0.3: 2.16 / 3.80; 0.5: 1.64 / 2.98. The cited 15 kcps cap corresponds to a dead-time fraction of 0.24 (HPGe) and 0.33 (NaI), which is
on the precise side of the band in this model. Backscatter weight sweep (0, 0.1, 0.2): HPGe SD 2.25, 2.27, 2.27 percent; NaI SD 3.57, 3.38, 3.32 percent; unsourced weight does not change the conclusion.
Reading: a purely statistical model with this count rate is 2 to 3 times more precise than Nabielek's 6.5 percent. The difference most likely lies in what the target study includes (detector efficiency or size, peak interference from Nb-97 and short-lived lines that this
model lacks, fit method); the paper body was not available to check.

## Acceptance part 2: 662 keV RSD below 3 percent at INET's stated conditions
Conditions now sourced (opened document, text saved in logs/T1.3/arxiv1305_0903.txt): Yan, Zhang, Zhang, Xiao (Tsinghua University, Institute of Nuclear Energy and Technology), Chin. Phys. C 33 (2009), arXiv:1305.0903, Sec. 2, Sec. 3, Table 1:
HPGe (62.6 mm x 43 mm crystal, about 30 percent efficiency), typical incident rate 30 kcps for a deep-burnup element, Cs-137 about 130 per second in the detector, 25 s real time; they report a precision of 2.8 percent (experiment, Co-60 point-source background).
Mapped to the model (P2): HPGe, incident rate 30 kcps at the reference pebble, 25 s: relative SD 1.24 percent, dead-time fraction 0.324, photopeak rate 269 per second. PASS (below 3 percent).
Reading P2b (Cs-137 photopeak 130 per second): incident rate 11620 cps, relative SD 1.77 percent. PASS.
Caveat: the experiment used a Co-60 background, the authors expect a deterioration with a real pebble spectrum, and this model is idealised (no Nb-97, no continuum from short-lived lines, response of T1.2 with HPGe continuum about 4x too weak),
so the pass is a statement about the model, not a confirmation of INET's number. Informational at 20 s with the G1 geometry (HPGe / NaI, percent): 1.55 / 2.33 at 6 h, 1.54 / 2.23 at 24 h, 1.57 / 2.37 at 55 h, 1.57 / 2.38 at 72 h.

Overall acceptance: NOT passed (part 1 fails, part 2 passes).

## Toy set (spectra_toy.h5)
10000 rows from the v2 labels, training split only (mu 0.2 seeds 1 and 2, mu 0.4 seeds 1 and 2, the T2 training definition), burnup 1 to 200 GWd/tHM (494 training rows outside the T1.1 table range were dropped).
Both detectors are measured for every row. Columns: counts_hpge, counts_nai (int32, 10000 x 256), burnup_true, pebble_id, run_id, pass_index, mu, v2_seed, discharge_index, cooling_h (uniform 6 to 72 h),
sensitivity_true (lognormal sigma 0.08, one value per run and pebble pair; pebble ids repeat across runs, so split on the pair), background_cps_*, count_s (20 s), live_fraction_*,
true_cs137_peak_*, net_cs137_662_*, net_cs134_605_*, net_cs134_796_*, net_cs137_fit_*. Median burnup 62.25 GWd/tHM. Dead-time fraction ranges from 0.019 to 0.305 for HPGe (mean 0.228) and reaches 0.406 for NaI (attempt-2 geometry).
Downstream use: HPGe net_cs137_662_hpge and NaI net_cs137_fit_nai are the usable Cs-137 estimators; net_cs134_796_hpge is NOT usable (negative mean: the side band sits in the Zr/Nb 724 to 766 keV structure
and the 802 keV line), and the NaI side-band columns are unusable. The HPGe Cs-134 605 keV net peak is about 2 percent below truth. Residual SD of the Cs-137 estimator vs model truth by burnup quartile:
HPGe 4.24, 2.17, 1.67, 1.34 percent; NaI 7.64, 3.42, 2.49, 1.91 percent. The ambient background rate is 3.18 cps (HPGe) and 9.20 cps (NaI), small next to the pebble rate.

## Figure
measurement/figs/T1_3_spectra.png: one HPGe and one NaI spectrum at 9.2 percent FIMA, 55 h cooling, 10 s.

## Limits and flags
- Distance and collimator are NOT sourced; only a count-rate cap (15 kcps, search-snippet from a figure caption) and INET's 30 kcps incident rate are. Every absolute rate and RSD depends on them.
- Nabielek's 6.5 percent comes from the abstract (INIS record page); the paper body, detector and setup were not accessible.
- No Nb-97, Zr-97, I-132 or other short-lived lines; the Nb-97 658 keV interference with Cs-137 at short cooling is therefore absent. Lines below 50 keV and above 2 MeV (Pr-144 2186 keV) are dropped.
- Background has peaks only; NaI background scaled by volume (assumption). Pebble heavy metal 6.95 g is second-hand (T1.1). Inherited T1.2 limits: HPGe continuum about 4x too weak, backscatter weight unsourced, HPGe peak in one bin.
- The 256-bin grid cannot resolve the Zr-95/Nb-95 lines for either detector, nor 796 and 802 keV for HPGe.

## Attempt 3: short-lived nuclides added (model completeness, criterion Z1 pre-registered in sources_T1_3.md)
Screening over all fission products with ENDF/B-VIII.0 yields plus Np-239 added 45 nuclides (list in results/T1.3.json short_lived.selected; screen table in logs/T1.3/screen_9p2_55h.json).
Largest by interaction share at 9.2 FIMA percent, 55 h: Np-239, La-140 (from Ba-140), I-132 (from Te-132), Ru-103, Tc-99m (from Mo-99), I-131, Te-132, Ce-141; Nb-97 (from Zr-97) lies in the 662 keV bin.
Share of detector interactions from the added nuclides: HPGe 0.85, NaI 0.86 (see JSON short_lived.hpge and short_lived.nai for each nuclide). Share of the 662 keV bin photopeak counts: HPGe 0.65, NaI 0.91.
Part 1 (RSD of the net Cs-137 662 keV estimator, SD/mean; band 4.33 to 9.75): HPGe side-band 10.55 percent (just above the band), NaI template 3.73 percent with estimator bias +802 percent because the template does not contain the added
nuclides (I-132 667.7 keV puts 0.69 of NaI bin counts there); the NaI RSD is therefore not meaningful. SD relative to the true Cs-137 peak: HPGe 10.85, NaI 33.69 percent. Both detectors FAIL.
Part 2 (HPGe, 30 kcps incident, 25 s): 5.74 percent, FAIL against the 3 percent criterion (was 1.24 before the completeness fix). P2b (130 per s Cs-137 in detector) is unreachable with the added activity (omega bound reached, dead fraction 1), reported as invalid.
Caveats: irradiation model Z2 is an approximation (constant power, discharge fission split, thermal yields, full retention of Xe and I in the particles); the NaI template estimator was not changed, as pre-registered. Acceptance stays false.
