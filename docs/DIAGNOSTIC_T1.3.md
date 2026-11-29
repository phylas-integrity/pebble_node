# T1.3 diagnostic note (conductor, 2026-11-02)

T1.3 has failed four times (first attempt plus three pre-registered reworks). No further rework is dispatched: each attempt
fixed a real model gap, and the remaining gap is in the specification, not the code.

| attempt | change | part 1 HPGe / NaI (band 4.33-9.75%) | part 2 HPGe (< 3%) |
|---|---|---|---|
| 1 | 7 isotopes, assumed 20% dead-time geometry | 2.68 / 4.82 | not sourced |
| 2 | geometry from cited 15 kcps cap | 2.27 / 3.37 | 1.24 (Yan et al. 2009 conditions) |
| 3 | + 45 short-lived nuclides (pre-registered screen) | 10.55 / 3.73 (biased +802%) | 5.74 |
| 4 | + 10-component Poisson template fit, no true burnup | 14.02 / 108 (not converged) | 7.47 |
| info | attempt 4 at 4096 HPGe bins (not acceptance) | 6.14 | 3.37 |

Diagnosis
1. At 55 h cooling the spectrum is dominated by short-lived nuclides (about 85% of interactions); I-132 (667.7 keV) and Nb-97
   (657.9 keV) sit next to Cs-137 (661.7 keV).
2. The brief fixes 256 bins over 0-2 MeV (7.8 keV each). That throws away HPGe resolution (FWHM about 2 keV) and costs a factor
   of about 2.2-2.3 in precision. At 4096 bins part 1 passes; part 2 misses by 0.37 pp.
3. NaI cannot separate these lines at any binning; its Cs-137 estimate at 55 h is unusable.
4. Inputs still unsourced: the Nabielek 2020 setup (detector, distance, collimator), INET's pebble cooling time at
   measurement, and the HPGe continuum shape (T1.2: about 4x too weak).

Consequence: T2.1 and T2.2 (and through them T3.1, T4.2, T6.1, VAST_GO) stay blocked under the "Blocked by" rule.

What would unblock it (not done by the conductor)
- A spec change to a finer HPGe energy grid (e.g. 4096 bins) plus the INET cooling time at measurement, then one rerun; or
- the Nabielek 2020 paper body, so part 1 can be run at its stated setup; or
- an explicit waiver that lets T2.1/T2.2 start on the current spectra_toy.h5 (HPGe template column; NaI column unusable).

## Rework 4 (final): paper setup from Nabielek, Liu, Liu HTR 2018-0034 (user-supplied)
| quantity | model | paper Table 1 | ratio |
|---|---|---|---|
| Nb-97 657.9 keV counts | 539 | 77 | 7.00 |
| Cs-137 661.6 keV counts | 294 | 103 | 2.85 |
| Ce-143 664.6 keV counts | 81 | 12 | 6.73 |
| I-132 667.7 keV counts | 2628 | 150 | 17.52 |
| background 646-676 keV | 467 | 155 | 3.01 |

Part 1 at the paper setup (4096 bins, paper estimator, FWHM 1.98 keV): 7.80% (in band; 8.47% at 1.8 keV). Part 2: 4.21% (> 3%).
Acceptance: failed. The part-1 pass is not a validation: the generator puts about 3x too many counts in every peak (consistent with
the T1.2 HPGe continuum being about 4x too weak, so the 15 kcps budget lands in photopeaks) and 2.5-6x too much short-lived
activity relative to Cs-137 (constant-power saturation; a real pebble's last pass is at lower power). The two errors partly cancel.

Model defects identified, in order of effect: (1) short-lived inventory relative to Cs-137 (I-132 6x, Nb-97 2.5x, Ce-143 2.4x);
(2) HPGe continuum shape (T1.2). Fixing both is model work on T1.1/T1.2, not a T1.3 rework. No further T1.3 attempt is run.
Note: tests/test_T1_3.py now takes 434 s (brief limit 60 s); the 10,000-draw recomputation needs a fast path.
