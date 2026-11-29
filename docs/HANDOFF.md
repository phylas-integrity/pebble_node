# HANDOFF: pebble_node toy phase (not tagged: freeze stop condition, see FREEZE.md)

Freeze 2026-11-04: NOT TAGGED; on a clean clone 130 passed, 9 failed (exactly the expected acceptance failures), 2 errors (tests/test_station.py: Docker engine answered HTTP 500, not restarted because foreign containers run on it). See FREEZE.md.
Status of record: STATUS.md (append-only) and CLOSEOUT_STATUS.md (one row per task, generated). Decisions and deviations:
ASSUMPTIONS.md (items 1-25), CLOSEOUT_DESIGN.md and briefs/R3.md. Freeze record: FREEZE.md. Nothing ran on Vast.ai.

## What was built
A toy-scale chain for pebble burnup measurement: depletion inventory (T1.1), NaI/HPGe response (T1.2), spectrum generator and
peak estimator (T1.3), amortised posteriors (T2.1 MLP, T2.2 CNN), multi-pass update (T3.1), calibration and shift tests
(T4.1, T4.2), quantisation and hls4ml fixed-point sweeps (T5.1, T5.2, TH.3), CUSUM monitoring (T6.1, T6.2), YADE DEM timing
(T7.1), a sourced station drawing with an OpenMC model (ST.1, ST.2), and the seismic second domain (TD.1, TD.6). Study
evidence packages: studies/A-D (claims.md, gaps.md; A also figures and draft.tex/pdf).

## What passed
T1.1, T1.2, T2.1, T4.1, T4.2, T5.1, T5.2, T6.1, T6.2, T7.1, ST.1, ST.2, TH.3, TD.1, TD.6; T1.3 passed for relative uncertainty
only (Cs-137 RSD 7.85% in the band 4.33-9.75%); R3.1, R3.5, R3.6 done. T6.1 and T6.2 pass with the verdict "not achievable"; the F5 audit confirms the sensitivity step moved
the true sensitivity only (s_meas unchanged), so those runs already are true-step-only runs (TPR at 5% 0.054 for T6.2).

## What failed, and why
- T2.2 failed: training defect suspected (R3.1 hybrid CNN with the T2.1 scalars at FC: mean NLL 2.0843 vs 1.957, delta 0.1272 >
  0.05; worse than T2.1 at every sensitivity). T2.2b is open.
- T3.1 failed (R3.3): between-pass rho 0.1940 [0.1666, 0.2213]; after the equicorrelated refit pass 1 is 0.9304, just above
  0.93 (bootstrap CI [0.9176, 0.9428]); passes 2-6 0.8765-0.9145; pooled width ratio 0.9928 [0.9925, 0.9931].
- R3.2 failed: simulated Nabielek Table-1 counts are 7.00 (Nb-97), 2.85 (Cs-137), 6.73 (Ce-143), 17.52 (I-132) times the
  paper. Dominant term: short-lived to Cs-137 activity ratio at discharge (irradiation history). spectrum_model is
  "unreconciled" in every spectrum-derived JSON.
- TH.1a failed at its gate: ornl_benchmark 82.4 R/h vs 33.5 R/h [S5], ratio 2.46, outside [0.5, 2]; same short-lived term.
  No station dose or 20-year TID exists. Evidence (measurement/inventory_evidence/): La-140, I-132, Nb-95 give 30.6%, 13.1%,
  12.5% of the benchmark dose; the inventory assumes one continuous irradiation at 85.65 W/gHM with no pass structure, while
  ORNL/SPR-2023/2988 states 6 passes, 152.4 d transit and 4.5 d gaps (quoted there).
- T1.3b open: INET RSD 4.21% vs < 3%.
- ST.2 FOM gains (P3 0.267, P4b 1.22) were timed under foreign CPU load and are not a valid figure of merit.

## Decisions waiting for you
1. VAST_GO.md (AWAITING USER APPROVAL): T7.2, T7.3, T2.3 on >= 32-core / 64 GB hosts (no CPU-only offers exist at that size);
   priced from vastai offers at 0.1825 USD/h, expected 91.01 USD, cap 118.32 USD (1.3x). T2.2 did not pass; approving means
   T2.3 uses the T2.1 design.
2. CESMD record list for TD.4 (real records, the core of Study D). TD.2, TD.3, TD.5, TH.1b, TH.1c, TH.2a also need briefs.
3. Detector purchase for T8.1, and boards for T5.3/T5.4 (no spec in this repo).
4. Whether to fund T2.2b (training-defect diagnosis of the spectral models; opened by R3.1).
5. A cited irradiation history (last-pass power and duration) or the S5 source inventory: it unblocks R3.2 and TH.1a.

## Not pushed
pebble_node has no git remote, and the standing rule is that commits are local only; nothing was pushed and no remote was
created. History was rewritten on 2026-11-04 with git filter-repo to drop the training caches (*traincache*.npz, one over
100 MB); backup bundle and the old-to-new commit map are named in FREEZE.md. Commit hashes in STATUS.md rows before that date
are the old ones: translate with results/commit_map_filter_repo_20261104.txt.

## Resume commands (repo root unless stated)
| task | command |
|---|---|
| R3.2 follow-up | add the cited history to measurement/gen_spectra.py behind a flag, then `python measurement/r3_2/run_r3_2.py` and `python measurement/r3_2/make_report.py`; if it passes, rerun T1.3, T1.3b, T2.1, T4.2, T6.1, T6.2 |
| TH.1a | after R3.2 passes: regenerate the source (`python hardware_env/th1a/source_spectrum.py`), then in hardware_env/th1a `./run_openmc_th1a.sh <name> "python3 run_th1a.py bench --src source_88p41_100h.json --particles 1000000 --batches 10 --out xml_bench"`; station cases only if the ratio is in [0.5, 2] |
| T1.3b | `python -m measurement.diag_nabielek` (INET setup), after R3.2 |
| T2.2b | not specified; start from posterior/r3_1/ (hybrid CNN) and posterior/t2_2/train3.py |
| T3.1 | `python -m posterior.r3_3.refit` (one evaluation per new design; pass 1 needs a better single-pass sigma, not the update) |
| ST.2 FOM | when no foreign container is busy: in hardware_env/station `./run_openmc.sh fom_idle "python3 openmc_fom.py ww --particles 50000 --ww xml/fom_magic3_postA2/weight_windows.h5 --out xml/fom_ww_idle"`, rerun the analog case the same way, then `python fom_compare.py` |
| T7.2, T7.3, T2.3 | only after VAST_GO.md approval |
| ENDF data | `T11_ENDF_DIR=logs/T1.1/dl bash tools/fetch_endf.sh` (pinned SHA-256) |
| Tests | `python -m pytest tests -q -p no:cacheprovider` (expected failures listed in FREEZE.md) |
