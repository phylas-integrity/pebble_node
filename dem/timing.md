# T7.1 DEM timing: 10k pebbles, 6 passes requested, 4-diameter chute

STATUS: MEASURED. The 10k run executed (container pn-t7_1, `yade -j 4`) and **jammed** after about 1 pass, so the 6 requested passes were not reached. Numbers below come from results/T7.1.json (measured_10k) and the stored 3,500-pebble sweep.

## Measured run (mu 0.4, seed 1, N 10000, chute radius 0.06 m = 4 pebble diameters, one central loading tube of radius 0.06 m)
- Settle: 1.62 s simulated, 76.7 s wall.
- Flow: 106.1 s simulated in 10336 s active wall (97.4 wall s per flow s). The container ran 12793 s start to finish; the difference to the active wall is not accounted for by the run's own counters (suspend gaps recorded 0), so it is reported, not explained.
- Caps: the conductor lifted the wall cap (7200 s) and sim-time cap in the live process at about 4667 s wall (`caps_lifted_at_wall_s`), on the user's instruction. The toy 2 h job limit was overridden by the user for this run.
- Stopping rule: jammed (no exit for 10 s). Last exit at 96.4 s flow, 8399 s wall. Total exits 10289; 96.0 % of pebbles completed pass 1, 685 completed 2, 396 completed none. Passes 3 to 6 were never reached.
- Wall to 50 % / 90 % of pebbles through pass 1: 3298 / 6600 s. Wall per pass-equivalent of 10000 pebbles: 10046 s.
- RAM: one `docker stats` sample, 138.8 MiB, taken early in the run; the peak was not recorded.
- Reinsertion geometry: pebbles leaving the bottom chute are dropped through one central fuel-loading tube (POWER magazine, "A Closer Look at Two Operational Small Modular Reactor Designs", HTR-PM; Scientific.net AMR.621.317). The 0.06 m tube radius is our choice, not a cited number. `dem/bed.py` is a copy of pebble_twin/yade_demo/sim/bed.py with `BED_REINSERT=central` and a progress CSV.

## Baseline from the 3,500-pebble runs (pebble_twin/yade_demo/runs_scaled/histories.h5)
- N 3500, 4 passes, chute radius 0.09 m (6 diameters), -j 2 to -j 3, 3 to 4 runs concurrent on an 8-thread laptop; none of those runs jammed at that size.
- Active wall per run: 3327.6 to 4675.5 s; wall per flow second 60.4 to 96.8, mean 77.6. mu 0.4 mean wall 3849.9 s.

## Residence time (mu 0.4), 10k run vs 3,500 baseline
| pass | n (10k) | 10k 5% / 50% / 95% (s) | baseline 5% / 50% / 95% (s) | KS D |
|---|---|---|---|---|
| 1 | 9604 | 4.6 / 44.8 / 85.1 | 0.6 / 5.0 / 10.2 | 0.85 |
| 2 | 685 | 84.9 / 86.8 / 91.1 | 7.9 / 9.5 / 13.6 | 1.0 |

The 10k RTD is far slower and wider (chute 4 diameters instead of 6, N nearly three times larger, central instead of uniform reinsertion; these three changes were not separated). Pass 2 has only 685 pebbles and is biased to the fastest ones, since the run stopped before the rest finished pass 1; the passes-2-and-later comparison planned in the brief is therefore not available. Figure: dem/figs/T7_1_rtd_10k_vs_baseline.png.

## Projection (hours of wall for 6 passes, -j 4)
Measured basis: wall per pass-equivalent at 10k times 6, scaled by (N/10000)^a with spec a = 1.2 and physics a = 2 (pebble_twin/yade_demo/results.md section 3). These assume flow does not jam, which the measured run contradicts at this chute; they are lower bounds on a working configuration, and the 20k and 50k figures are extrapolated, not measured.

| N | spec rule (h) | physics rule (h) | 3,500-based projection, spec / physics (h) |
|---|---|---|---|
| 10000 | 16.7 | 16.7 | 5.7 / 13.1 |
| 20000 | 38.5 | 67.0 | 13.0 / 52.4 |
| 50000 | 115.5 | 418.6 | 39.0 / 327.4 |

The measured 10k wall per pass is well above the 3,500-based projection, so the 3,500-based figures understate the cost at the 4-diameter chute. Thread scaling (results.md section 2, wall s per sim s at N = 2000): -j1 34.5, -j2 29.3, -j4 26.1, -j8 30.0.

## Recommended Vast.ai CPU instance (no prices quoted; none were looked up)
- A many-core CPU host, 32 vCPU and 64 GB RAM class. Measured RAM per 10k job is small (one sample, 138.8 MiB), so cores and memory bandwidth, not RAM, set the concurrency. Run independent jobs at -j 4 (8 concurrent) or -j 2 (16 concurrent): -j 4 is what was measured here, and scaling beyond -j 4 is weak, so throughput comes from concurrency. Slowdown from shared memory bandwidth under concurrency was not measured.
- Expected wall per 10k x 6-pass run if it did not jam: 16.7 to 16.7 h at -j 4; 20k: 38.5 to 67.0 h; 50k: 115.5 to 418.6 h. A single 50k x 6-pass run is impractical at this chute; use fewer passes per job or a wider chute, and confirm jam behaviour first (the 3,500 runs with a 6-diameter chute did not jam; the 4-diameter chute jammed here and in an earlier N = 875 run).
