# R3.2 attribution of the Table-1 ratios (written before any fix)

Sources of every number: measurement/r3_2/table1_baseline.json, attribution_data.json, attribution_window.json, stage1_done.json (scripts run_r3_2.py and diag_window.py). Setup as tests/test_T1_3.py defines it: HPGe, 9.2 FIMA percent (burnup 83.8527 GWd/tHM), 55 h cooling, 10 s, 4096 bins, window 646 to 676 keV, geometry fixed so the recorded rate is the 15 kcps cap (recorded 14996.1 cps, live fraction 0.76006).

## Baseline ratios sim/paper

| line | sim counts | paper counts | ratio |
|---|---|---|---|
| Nb-97 657.9 keV | 539.02 | 77 | 7.0003 |
| Cs-137 661.6 keV | 293.65 | 103 | 2.8510 |
| Ce-143 664.6 keV | 80.727 | 12 | 6.7273 |
| I-132 667.7 keV | 2627.99 | 150 | 17.520 |
| background 646-676 keV | 467.18 | 155 | 3.0141 |

The five ratios span 2.8510 to 17.520, a spread far wider than the acceptance band [0.7, 1.4] (a factor of 2). No single common scale can put all five in the band, so the ratios are not one normalisation error. The geometric mean of the four peak ratios is 6.9642.

## Normalisation

Nabielek gives no detector size, distance or collimator; the setup is the count-rate cap of less than 15 kcps plus the Table-1 counts (refs/NABIELEK_2018_extract.md). The simulation sets the geometry so the recorded rate equals the cap (omega 1.325e-09). A cap is an upper bound, so the rate in the paper may be lower and the cap does not fix the scale. Because the continuum below matches at this scale, and the four peaks do not, normalisation is not the dominant term.

## Inventory shape (activity relative to Cs-137 at 55 h)

Peak counts divide by the emission intensity (Nb-97 0.9823, Ba-137m 0.85135, Ce-143 0.056924, I-132 0.987) to give an activity-like quantity at essentially the same efficiency (all lines within 10 keV). Relative to Cs-137 the paper implies Nb-97 0.64791, Ce-143 1.7424, I-132 1.2562; the model inventory has Nb-97 1.5852, Ce-143 4.1229, I-132 7.7632. Model over paper (relative to Cs-137): Nb-97 2.4466, Ce-143 2.3662, I-132 6.1801.

- Nb-97 and Ce-143 agree with each other (their ratio of ratios is 1.0340), so a common factor of about 2.4 affects the fission products that are in or near saturation at discharge: short-lived activity relative to Cs-137 is too high in the model by that factor.
- I-132 (through its parent Te-132, half-life 3.2 d, the half-life Nabielek lists for it) is a further 2.5260 times too high relative to Nb-97.
- Emission intensities are not implicated: the model intensities are the ENDF/B-VIII.0 values, and a wrong intensity would break the Nb/Ce agreement above, not preserve it.
- The model irradiates each pebble at the constant specific power of the HTR-PM design (250 MWth, 420000 pebbles, 85.646 W per gHM, T1.1/S1) until discharge and takes the discharge fission rate for the short-lived chains. The paper case is a 200 MWth MODUL (extract, abstract). Short-lived fission-product activity at discharge scales with the power of the last irradiation, not with burnup; the paper does not state the power history or the pebble count of the MODUL. A power factor of 200 over 250 alone would give a factor 0.8, small compared with 2.4 and 6.2.

Dominant term: the ratio of short-lived to Cs-137 activity at discharge (irradiation history), with I-132 additionally affected by the Te-132 chain.

## Background (646-676 keV)

The model "background" of 467.18 counts is the window total 4008.6 minus the four tabulated peaks (3541.4). It is made of:
- continuum in the window from all lines: 157.45 counts, a ratio of 1.0158 to the paper background; of this the La-140 Compton shoulder is 112.45 counts (0.72547 of the paper background); ambient background is 0.081122 counts;
- resolved photopeaks of other lines inside the window: 308.19 counts, of which I-132 lines at 669.8 keV (123.28), 671.4 keV (91.665) and 650.5 keV (69.460). The paper models four photopeaks only; these neighbours are counted as background by the current Table-1 comparison but are peaks, not continuum.
- La-140 Compton edge: the model puts it at 670.65 keV, kinematics gives 670.46 keV; the paper quotes 668 keV. The model edge follows the kinematics, so the continuum model is not implicated.

So the background ratio of 3.0141 is a definition mismatch (peaks counted as background) on top of a continuum that already matches the paper scale.

## Implicated terms, ranked

1. Short-lived to Cs-137 activity ratio at discharge (irradiation history): factors 2.4466, 2.3662 and 6.1801 relative to Cs-137. No cited source for the last-pass power history is available; this is not fixable from the cited setup.
2. Background definition: neighbouring I-132 photopeaks counted as background. Fixable as a change of the comparison definition (paper text: four photopeaks, background includes the La-140 shoulder).
3. Normalisation: not independently determined by the paper (cap is an upper bound); tested only as common-scale ablations.

Not implicated: emission intensities, the continuum model and the La-140 edge, ambient background.

Fixes planned (ablations, each run once): A1a, A1b, A1c common normalisation variants; F1 background defined as continuum plus ambient only; D1 and D2 diagnostics (last-pass irradiation, 200 MWth) reported but not applied because their parameters are not cited.
