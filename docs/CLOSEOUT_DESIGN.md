# Close-out design (conductor, 2026-11-03), fixed before any close-out result is seen

The close-out brief (user, 2026-11-03) says "existing briefs govern" for Round 3 (R3.1-R3.6), T6.2, TH.1b, TH.1c, TH.2a, TH.3
and TD.1-TD.6. None of those briefs exists in this repo, on disk (r_and_d, Downloads) or in this session's transcript; the only
text for them is the close-out brief itself. TH.1a and its ornl_benchmark are specified in hardware_env/station/BRIEF.md
section 4. Below, each task takes its acceptance from the close-out text where it gives one; where it does not, the
conductor's reading is stated and marked CONDUCTOR. No existing acceptance band is changed.

| task | source of spec | what runs | acceptance |
|---|---|---|---|
| R3.1 | close-out "apply the verdict rule"; rule text not received | no run. T2.2 is judged against its own plan acceptance (NLL better than T2.1 on the same test spectra) after the 3 attempts ASSUMPTIONS 21 declared final | T2.2 recorded "negative" (documented negative result). T2.2b is not opened (user decision) |
| R3.2 | close-out section 1 | reconcile simulated Nabielek Table 1 counts (currently 2.85-17.5x the paper) by fixing the measurement model (T1.1 short-lived inventory, T1.2 HPGe continuum, geometry as B3 F1); output measurement/r3_2/table1_compare.csv | every ratio sim/paper in [0.7, 1.4] or a cited setup difference; T1.1, T1.2 tests do not regress. Else "failed: <dominant term>", T1.3 stays "passed (relative uncertainty only; absolute counts open)", downstream JSONs carry "spectrum_model": "unreconciled" |
| R3.2 cascade | close-out section 1 | only if R3.2 passes: regenerate spectra, rerun T1.3, T1.3b, T2.1, T4.2, T6.1, T6.2 acceptance; record each change | each task's existing acceptance |
| R3.3 | close-out section 1; the "stated condition" text not received | diagnosis: rho = between-pass correlation of standardized residuals within a pebble (T3.1 predictions), cluster-bootstrap 95% CI over pebbles. CONDUCTOR condition: refit only if the CI excludes 0. Refit: sequential update with an equicorrelated error model (rho estimated on the cal split only), one evaluation | 90% coverage in [0.87, 0.93] at every pass 1-6, else T3.1 "failed" with the per-pass table and rho |
| T6.2 | close-out "run as written"; brief not received. CONDUCTOR reading from the T6.1 follow-up (DAILY 2026-11-02): CUSUM on the Cs-134/Cs-137 peak-count ratio, which cancels the shared sensitivity | same cadence x offset x throughput grid, protocol and acceptance as T6.1 | as T6.1 (report TPR at 5% offset and FPR per day with CIs) |
| R3.5 | close-out | VAST_GO.md for T2.3, T7.2, T7.3 with instance types, hours, cost cap, marked AWAITING USER APPROVAL | not launched |
| R3.6 | close-out ("hygiene as written"; text not received) | CONDUCTOR scope: orphan numbers in hardware_env/station/STATION_LOG.md, los_audit.json label (holds the superseded ENDF table), ST.2 FOM rerun only if idle | idle = no container other than pn-* above 10% CPU in 3 consecutive docker stats samples 60 s apart; else "FOM pending idle machine" |
| TH.1a | station BRIEF.md section 4 + close-out section 2 | ornl_benchmark first (pebble 88.41 GWd/tHM, 100 h cooling, all lines from the T1.1 inventory, exposure rate at 100 cm); then station cases with weight windows: dose rate at P1-P5 and P4b and 20-year TID | benchmark within a factor of 2 of 33.5 R/h before any station case; a miss is a stop condition |
| TH.1b | brief not received | not run: topic unknown. (A neutron case would also need neutron cross sections, which are not installed.) | open |
| TH.1c, TH.2a | close-out "literature tasks"; topics not received | not run | open |
| TH.3 | close-out "bit-flip injection"; return asks "bits to 85% coverage". CONDUCTOR design below | fault injection in the fixed-point v2 MLP | report only (no band) |
| TD.1-TD.6 rows | not in the Tasks sheet; no BRIEF history on disk | rows added with status "not started"; TD.2-TD.5 named only | open |
| TD.1 | close-out "over-coverage diagnosis" | seismic_toy in-dist 90% Gaussian coverage is 96.4% (results_seismic.md). Attribute the over-coverage numerically (sigma calibration ratio, by damage bin, noise floor, a single-temperature recalibration on the even half evaluated on the odd half) | report only |
| TD.6 | close-out "same protocol as T5.1/T5.2" | quantization sweep on the seismic building MLP: T5.1 table (coverage vs width / sigma-perturbation) and T5.2 ap_fixed sweep, same types | as T5.1/T5.2 acceptance |

## TH.3 design (CONDUCTOR, fixed before the run)
Model: the v2 MLP of T5.2 in the fixed-point type T5.2 recommends (its report), emulated bit-exactly in numpy (the hls4ml C-sim
is the cross-check on 3 fault sets). Faults: k uniformly random single-bit flips over all stored weight and bias bits,
k in {1, 2, 4, 8, 16, 32, 64, 128}; 200 independent fault sets per k (seed 20261103). Metric: 90% interval coverage on the
T5.2 held-out inputs. "Bits to 85% coverage" = smallest k whose median coverage over the 200 sets is below 0.85, with the
5th-95th percentile band; also reported split by bit position (sign / integer / fraction) at k = 1.

## Common rules
One evaluation per design on the test sets; selection on train/cal only. Every number in any .md traces to a JSON
(tools/orphan_numbers.py). Only the integration step commits and writes STATUS.md or the sheet. An independent verifier checks each task before
the conductor commits it.
