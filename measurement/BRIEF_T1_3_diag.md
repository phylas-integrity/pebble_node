# T1.3 diagnosis and fix brief (user, 2026-11-02, Part B verbatim)

Log decisions in logs/T1.3/DIAG_LOG.md. Every number in any .md traces to a JSON (tools/orphan_numbers.py). Workers return 10-line summaries; per-task cap 80K output tokens; checkpoint to RESUME.md if exceeded.

## Part B: T1.3 diagnosis then fix (lane measurement)

Rule: diagnose first, change nothing in gen_spectra.py until B1 and B2 are written. Each candidate fix in B3 is an ablation tested against the acceptance test, not a guess applied.

B1. Reproduce the failure. Run the Nabielek acceptance case exactly as tests/test_T1_3.py specifies and dump diag_nabielek.json with:
  - inputs: burnup (9.2% FIMA and its GWd/tHM conversion with the formula and heavy-metal assumptions stated), cooling 55 h, count 10 s, detector type, crystal size, source–detector distance, collimator (aperture, length) or "none", geometry factor (solid angle fraction) actually used, intrinsic efficiency at 662 keV, sensitivity value, background rate;
  - source: Cs-137 activity per pebble (Bq) and 661.7 keV emission rate, and total photon emission rate of all lines in inventory.csv at 55 h;
  - detector: true incident count rate (all energies), dead-time model and τ, live fraction, recorded rate;
  - peak: net 662 keV photopeak counts, continuum counts under the peak (window and method stated), interfering lines inside the window (I-132 667.7, Ce-143 664.6, Nb-97 657.9) and their counts;
  - result: relative uncertainty of the net Cs-137 peak (formula: sqrt(N_gross + N_bkg·(w_peak/w_bkg)) / N_net or the method in the code, stated), the burnup relative uncertainty it implies, and the ratio to Nabielek's 6.5%.
  Also run 200 Poisson replicates of the same pebble and report the empirical relative SD of the net peak and of the inferred burnup, to confirm the analytic figure.

B2. Attribute the failure. Write diag_attribution.md: which term dominates the uncertainty (counting statistics of the peak, continuum under the peak, interfering lines, dead time, sensitivity nuisance, inventory interpolation). Do this numerically: recompute the relative uncertainty with each term switched off one at a time (ideal detector: no dead time; no continuum; no interferers; sensitivity fixed at 1; exact inventory) and tabulate the change. State the direction of the failure (simulated uncertainty too large or too small vs 6.5%).

B3. Ablation fixes (only those B2 implicates; each run once, reported in a table, generator reverted between runs):
  F1 Geometry: if the geometry factor gives an incident rate above 50 kcps or live fraction below 0.7, apply the station geometry from hardware_env/station/params.yaml (540 mm W collimator, 3.2 mm throat, 15 mm steel, source–detector 672 mm) and compute the solid-angle × transmission factor from that geometry; record it with its derivation. Cross-check against S5 (~30 kcps with 1 in. SS and 0.5 mm collimator) and S6 (overall factor ~1e-8) and report both comparisons.
  F2 Dead time: if live fraction < 0.7 under F1, check τ and model (non-paralyzable vs paralyzable) against the cited DSPEC/transistor-reset throughput (S4: plateau ~100–200 kcps); use the cited value.
  F3 Continuum: if the continuum dominates, replace the single-scatter kernel with a response matrix built from a 1e6-history OpenMC pulse-height tally of the HPGe in the station geometry at 661.7 keV and the 4 strongest other lines at 55 h; store it in response.npz under a new key, keep the old kernel for comparison.
  F4 Interferers: if interferers dominate, confirm their 55 h activities from inventory.csv and the peak-fitting window; use a fitted multi-peak model instead of a window sum if the code uses a window.
  F5 Uncertainty definition: confirm the test compares like with like (Nabielek's ±6.5% is burnup uncertainty including the full simulated chain at 1σ; if the test compares net-peak counting uncertainty alone, correct the comparison and record the change in the test's docstring with the reason).
  Accept a fix only if the acceptance test passes AND no other passed test (T1.1, T1.2) regresses AND the NaI path changes by < 0.5% where the fix doesn't apply to NaI. If no single fix passes, try the minimal combination B2 implicates. If nothing passes, mark T1.3 "failed: <dominant term>" with the numbers and stop; do not loosen the acceptance band.

B4. If T1.3 passes, regenerate spectra_toy.h5 (NaI 256 bins, HPGe 1024 bins), set T1.3 "passed" in STATUS.md and the Tasks sheet (column I only), and notify the conductor that T2.1 and T2.2 are unblocked. T1.3b (INET RSD check) remains open and non-blocking.

B5. Return 10 lines: incident rate and live fraction at the Nabielek case before/after, dominant term from B2, the fix applied (or none), simulated relative uncertainty and ratio to 6.5% before/after, replicate SD, regressions checked, T1.3 status, commit.
