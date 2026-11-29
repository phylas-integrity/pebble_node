# VAST_GO (AWAITING USER APPROVAL; nothing has been launched)

Written by the conductor for R3.5. Every number is in results/vast_go.json (tools/vast_go.py).

## Prerequisites
Passed: T1.3, T2.1, T4.1, T4.2, T5.1, T6.1, T7.1. T2.2 did not pass (failed: training defect suspected). The brief listed T2.2 as a prerequisite; approving this file means accepting T2.3 on the T2.1 design.

## Prices found (vastai search offers, 2026-11-04T20:36:06Z; results/vast_offers_20261104.json)
- CPU-only hosts (num_gpus=0): 64 offers listed, 0 report >= 64 GB RAM with reliability >= 0.98: none usable for a 32 vCPU / 64 GB job.
- Hosts with >= 32 effective cores and >= 64 GB RAM (any GPU attached): 51 eligible; cheapest 0.1081 USD/h, median of the 10 cheapest 0.1825 USD/h (planning price).
- GPU tier for T7.3 (1x RTX 4090, >= 32 cores, >= 64 GB): 18 eligible; cheapest 0.4147 USD/h, median of the 10 cheapest 0.5105 USD/h. YADE is CPU-only, so the GPU tier costs more for the same DEM hours; it is listed for comparison.

## Jobs
| job | what | instance | hours (projection) | expected (USD) | cap, 1.3x (USD) |
|---|---|---|---|---|---|
| T7.2 | DEM 20k pebbles, 6 passes (dem/bed.py, -j 4) | >= 32 cores, >= 64 GB (GPU attached, unused) | 67.0 | 12.23 | 15.9 |
| T7.3 | DEM 50k pebbles, 6 passes; gate: 1-pass jam check first (1/6 of the hours) | >= 32 cores, >= 64 GB (GPU attached, unused) | 418.6 | 76.39 | 99.31 |
| T2.3 | posterior (T2.1 MLP design) on T7.2/T7.3 histories; runs after them | >= 32 cores, >= 64 GB (GPU attached, unused) | 13.1 | 2.39 | 3.11 |

Expected total 91.01 USD; total cost cap 118.32 USD (1.3x) at 0.1825 USD/h. T7.3 on the GPU tier would be 213.7 USD expected. Marketplace prices move; re-run the search before launch.

## Basis and caveats
- DEM hours: T7.1 projections for 6 passes at -j 4, upper (physics) rule: 20k 38.5-67.0 h, 50k 115.5-418.6 h. These assume no jam; the measured 10k run jammed after about 1 pass (dem/timing.md), so T7.3 starts with a 1-pass jam check and stops if it jams.
- T2.3 hours: T2.1 runtime 945.9 s for 36054 rows on the laptop, scaled linearly to 1800000 rows. T2.3 has no spec beyond its name in the brief.
- Launch only after your approval of the jobs and the cap. Stop any job at its cap.
