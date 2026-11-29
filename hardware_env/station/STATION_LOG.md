# STATION_LOG (lane ST.1, 2026-11-02)

params.yaml sha256 (first 12): e4d07a52aae3. Regenerate everything: `python station_params.py --write` (derived block), `python station_drawing.py`, `./run_openmc.sh gen "python3 openmc_station.py --variant station --out xml/station --plots"`, `python station_overlay.py`.

## Conductor decisions
1. `research/bums_report.md` does not exist on this machine. `refs/SOURCES.md` is built from the S1-S8 text in the brief; every entry is marked "values per the user's brief; report file not found, citations not re-verified".
2. OpenMC has no Windows wheels. It runs in docker (`openmc/openmc:latest`, containers `pn-st1_*`, OMP_NUM_THREADS=2, openmc threads 2) through `run_openmc.sh`. Photon data: ENDF/B-VIII.0 photoat + atomic_relax from nndc.bnl.gov, converted with `openmc.data.IncidentPhoton.from_endf`, stored in `C:\pn_data` (details in materials.md). Placeholder neutron files were needed only so OpenMC can expand elements.
3. Geometry conflict C3 (source-detector). A 540 mm W collimator [S2] cannot fit in 480 mm. Rule: published component dimensions win. Stack along +x from the pebble centre: bore radius 30.5 + 15 steel (S1) -> counter-bore 20 (ASSUMED) -> flange 20 (ASSUMED, back face at x = 85.5) -> W collimator 540 (S2, exit at 625.5) -> Pb cavity 300 -> Al cap front 20 mm behind cavity front (ASSUMED) -> 1 mm wall + 4 mm gap -> crystal 43 mm. **Derived source-detector (pebble centre to crystal centre) = 672 mm, tagged ASSUMED** ("derived from the S1/S2 stack; S2's 480 mm is geometrically impossible with a 540 mm collimator"). Throat-to-detector 400 mm [S2] is kept: throat centre at x = 272 mm, inside the collimator, so no mismatch; the 3.2 mm throat is a 20 mm long section (ASSUMED) in a phi10 bore (ASSUMED) through the W body. The 480 mm value stays in params as `source_detector_printed`, not used.
4. C1: S3 vs S4. Crystal 62.6 mm dia (S3), length 43 mm and hollow Cu pole phi10.8 x 30 mm (S4). The pole is modelled as an empty bore from the back face (Cu wall omitted).
5. C2/C4 interpretations. S1 counter-bore d4 = 60 mm read as diameter (brief View A says phi60). S1 d2 = d3 = 15 mm: a single 15 mm steel layer in the beam path (patent equivalence "<=15 mm"); the second layer is not modelled.
6. Section 4: variant `ornl_benchmark` implemented (pebble alone in air, tally sphere r 31.3 mm [S3 crystal radius] at 1000 mm [S5], concrete floor top at 1000 mm below, 200 mm thick). `python openmc_station.py --variant ornl_benchmark --out xml/ornl_benchmark` writes its XML set (written and plotted, not run). **The comparison with S5's 33.5 R/h at 88.41 GWd/tHM, 100 h is PENDING (TH.1a's job; must land within a factor of 2 before the station cases).** Note: the tally is a photon flux sphere; converting to R/h needs the source spectrum and a flux-to-dose factor, which TH.1a owns.
7. Drawing scales. View A at 1:5 does not fit A3: the chute with 5 queue pebbles is taller at 1:5 than the 297 mm A3 sheet height. View A is therefore drawn at 1:10 (nearest standard scale, labelled), and View A1 at 1:5 shows the beam line. View B 1:40 and View C 1:1 as in the brief. The drawing is 3 A3 sheets (views A/A1; B/C; table, conflicts, legend): `station_A3.pdf` (3 pages), `station_A3.svg` (sheet 1), `station_A3_s2.svg`, `station_A3_s3.svg`. `station_views.png` (300 dpi) stacks sheets 1 and 2.

## Validation
- Geometry overlap: `openmc -g` (geometry-debug) smoke run completed with no overlap error (log in logs/ST.1/smoke.log, 1e5 photons); plot-based overlap check (red) found 0 overlap pixels in the three plots (xz_viewA 1 mm/px, xy_viewB 5 mm/px, xz_building 5 mm/px; copies in `plots/`).
- Overlay (`overlay_viewA.png`, `overlay_viewB.png`, `overlay_report.json`): solid/air mask agreement drawing vs OpenMC plot is 99.5% (A) and 99.9% (B) of pixels; 100% (A) and 99.96% (B) excluding 2 px edge bands. Agreement is between two independent implementations reading the same params.yaml.
- Smoke run (station, point 661.657 keV at pebble centre, 1e5 photons, no -g: 109 s wall incl. docker start), fluence per source photon in tally spheres (r 50 mm): P1 1.94e-8 cm^-2 (rel. err 67%, too few histories behind the shield), P2 1.13e-5 (5%), P3 0 (no scores), P4 1.46e-6 (7.6%), P5 0 (no scores). Full values in `xml/station/smoke_flux.json`. TH.1a needs far more histories or variance reduction for P1, P3, P5.
- Tests: `tests/test_station.py` 4 passed (a drawing numbers in params, b source tags, c OpenMC geometry within 0.1 mm via geometry.xml and bounding boxes, d smoke run exit 0 within 180 s through docker; if docker is missing the test fails with a message).

## Known limits
- Motor shield sleeve, titanium hood, outlet passages, lug arrangement in View C plan: schematic only, not in OpenMC; lug widths/gap/inlet width and 60 deg limit are S1, their arrangement is ASSUMED.
- P3 interpreted as 1.0 m beyond the Pb chamber back face on the axis; P2 offset 100 mm towards -x so it clears the chute wall; P4 cabinet is a 600 mm cube centred on the tally.
- Queue pebbles are separate cells (`q_up_k_fuel`, `q_dn_k_fuel`) for independent source strengths; the smoke source is only at the measured pebble.
- Mesh tally: 10 cm xz bins (one 10 cm slab about y = 0) over the building; values are volume-integrated track length, divide by bin volume.

## ASSUMED values and the document that replaces them
| params key(s) | value | replacement document |
|---|---|---|
| chute_wall 8, tube_margin 50 | mm | plant piping isometric / chute drawing |
| flange_thk 20, flange_radius 80 | mm | sealing-flange drawing |
| counterbore_depth 20, turntable_height 80, taper_length 20 | mm | pebble-stop / turntable assembly drawing |
| coll_outer_dia 100, coll_bore_dia 10, throat_len 20 | mm | collimator manufacturing drawing |
| pb_cavity_radius 100, pb_cavity_len 300, cap_front_offset 20, can_dia 150, can_len 200, can_wall 3 | mm | Pb chamber drawing and HPGe vendor outline (cryostat, dewar) |
| cabinet_wall 3, cabinet_size 600 | mm | electronics cabinet vendor drawing |
| wall_thk 300, floor_thk 200, room_x/y/z 4000/4000/3500, axis_height 1200, world_margin | mm | civil / building layout drawing |
| queue_above 5, queue_below 2 | - | fuel-handling system P&ID and operating procedure |
| pebble_dia 60, fuel_zone_dia 50 | mm | pebble specification (fuel zone composition too) |
| tally_radius, p1_gap, p2_*, p3_behind, p4_distance, p5_distance | mm | TH.1a tally plan (choices, not plant data) |
| motor_sleeve_*, hood_* | mm | drive-unit drawing (drawing only) |
| source_detector 672, x_throat_centre 272 (derived) | mm | follows from the above; replace with plant layout |

Counts: 83 input parameters = 43 published (S1-S8) + 40 ASSUMED; plus 35 derived entries (tags are unions of their inputs; source_detector and x_throat_centre tagged ASSUMED).

## ST.2b (A1-A3, MAGIC weight windows; 2026-11-02)

### A1: line-of-sight criterion superseded

The ST.2 audit defined "unshielded" as narrow-beam transmission >= 0.10 (with a mass-thickness variant) using ENDF/B-VIII.0 totals including coherent scattering. **That criterion is superseded** by optical thickness: mu_x = sum mu_i L_i with NIST XCOM total attenuation without coherent scattering at 661.657 keV, unshielded when mu_x < 1. Coefficients per material are tabulated in `los_audit.md` (from `xcom_table.json`, raw XCOM pages in `refs/xcom/`). Rays and cells are unchanged (same CSG ray-cast); `los_audit.md` is rewritten with cells, path lengths, mu_i, mu_x and r for 8 pebbles x 6 tallies.

Result: P4_equipment_room has 0 of 8 unshielded rays (smallest mu_x 1.054, measured pebble 2.585); the ST.2 verdict (7 of 8 unshielded) changes to shielded, narrowly: without the source pebble's own graphite the smallest mu_x is 0.6491 (7 unshielded). P4_equipment_room and P4b stay in place (completed items are not undone). Under the new criterion the rename trigger is not met on the all-cells reading, so the two tallies are now the worst-case equipment-room tally and the BUMS-room cabinet tally. P2 has 1 unshielded ray; P1, P3, P4b, P5 none.

### A2: measured / predicted uncollided fluence (`a2_ratio.json`)

Prediction for the measured pebble: exp(-mu_x)/(4 pi r^2) per source photon (point source at the pebble centre; r from the centre ray). The OpenMC tally is track-length flux divided by the sphere volume, so the prediction is also averaged over the sphere: 200 to 1500 ray-traced sample points per tally (`mux_audit.py`, 1 mm step); the centre-point value is kept in the JSON. On the collimator axis the two differ by a large factor because only the narrow cone through the 3.2 mm throat is unattenuated.
Run labels: OpenMC's `particles` setting is per batch, so the run called "1e5" (10 batches of 1e5) is 1000000 source photons and the run called "1e6" (20 batches of 1e6) is 20000000 source photons (the ST.1 text "1e5 photons, 10 batches x 1e4" mislabels the smoke run). All fluences are per source photon, so they are unaffected.
Because total fluence includes scattered photons, a second tally (`openmc_spectrum.py`, the same 20 x 1e6 photons and seed as the analog run) splits the flux by energy (bin edges in keV: `fom_compare.json`, spectrum_bounds_keV); the full-energy bin just below the 661.657 keV line holds the full-energy photons (uncollided plus a small Rayleigh part).

| tally | mu_x | r mm | predicted sphere avg | observed 1e6 | ratio 1e6 | ratio 1e5 | full-energy bin / predicted | flag |
|---|---|---|---|---|---|---|---|---|
| P1 | 23.22 | 806.1 | 8.546e-15 | 4.621e-08 | 5.41e+06 | 2.27e+06 | 0 (no scores) | FLAG |
| P2 | 2.73 | 509.9 | 2.123e-06 | 1.081e-05 | 5.09 | 5.3 | 0.997 (rel. err 0.017) | ok |
| P3 | 9.527 | 1986 | 1.232e-11 | 3.747e-09 | 304 | 0 | 0 (no scores) | FLAG |
| P4_equipment_room | 2.585 | 2000 | 1.458e-07 | 1.376e-06 | 9.43 | 10 | 1.09 (rel. err 0.081) | ok |
| P5 | 14.9 | 5000 | 4.870e-14 | 0.000e+00 | 0 | 0 | 0 (no scores) | FLAG |
| P4b | 9.352 | 1500 | 1.064e-11 | 8.207e-09 | 771 | 1.24e+03 | 0 (no scores) | FLAG |

Predicted P4/P1 (sphere average) = 1.707e+07; (centre point) = 1.494e+08. Observed: 75.4 from the 1e5 smoke run (the user's 75) and 29.8 from the 1e6 run. The prediction is about six orders of magnitude larger, and the observed value is not an uncollided ratio (see below).

Explanations of the flagged tallies (written after the first, pre-A2 weight windows had already been generated: see the correction note in the next section):

- P2 (5.09) and P4_equipment_room (9.43) are not flagged. Their full-energy bins reproduce the prediction (0.997 and 1.09, within statistics), which validates the geometry, the source, the tally normalisation and the mu_x table; the excess is scattered photons (buildup plus room scatter), as expected for ratios of order 5 to 10.
- P1 (ratio 5.41e+06): the pebble sees P1 through 6 cm Pb plus the collimator and shared wall (mu_x 23.22), so the uncollided term (8.546e-15) is negligible. All scored flux is scattered and below 400 keV; the full-energy bin has no scores. Scatter-dominated, not a geometry or tally error.
- P3 (ratio 304) and P4b (ratio 771): on the collimator axis behind the Pb chamber; the uncollided beam through the 3.2 mm throat is 1.232e-11 and 1.064e-11 per photon (sphere average; mu_x 9.527 and 9.352), far below what scatter from the detector, can and walls delivers. No full-energy scores, and the expected number of full-energy histories reaching the sphere in the whole run is well under one. Scatter-dominated, not an error.
- P5 (no scores in 1e5 or 1e6 photons): predicted uncollided 4.870e-14; far below one expected history, so zero is consistent (mu_x 14.9).
- The observed P4/P1 is a ratio of a tally with a visible uncollided component (P4) to a scatter-dominated tally (P1); the uncollided prediction is not comparable to it. Weight windows for P1, P3, P4b, P5 therefore have to push scattered photons, not the direct beam.

### A3: report file

`research/bums_report.md` still does not exist; recorded in `source_check.md` under "report vs original: report not available". No S1-S8 value was compared against it and no params.yaml value changed.

### Correction note (2026-11-02, after verifier review): ordering of A2 and the weight windows

The sentence "no weight window was generated before these were written" in the first version of the A2 explanations was **wrong**. File times show the first MAGIC windows were generated before A2 was complete: `xml/fom_magic_dbg/weight_windows_it1.h5` 2026-11-02 19:02:21 and `weight_windows.h5` 2026-11-02 19:33:39 (first, stacked-window pass), `xml/fom_magic3/weight_windows_it1.h5` 2026-11-02 19:34:28 and `xml/fom_magic3/weight_windows.h5` 2026-11-02 20:12:01 (pass used for the first windowed run), all before `a2_ratio.json` (2026-11-02 20:30:46; first written 2026-11-02 20:30:46) and the A2 explanations in this file (2026-11-02 20:50). That violated the rule that no weight window is generated before A2 is written and explained. The earlier windows and their windowed run (`xml/fom_ww`) are kept and labelled **generated before A2 (procedure violation), superseded**; marker files `SUPERSEDED_pre_A2.txt` sit in those directories. The windows were regenerated from scratch after A2 (below) and the FOM comparison repeated.

### MAGIC weight windows (FW-CADIS unavailable: OpenMC 0.16 random ray does not transport photons; `fw_cadis_try.log`)

Diagnosis of the earlier abort (`logs/ST.2/`): (1) with `update_interval=1` the batch-1 windows were applied in batch 2 and splitting exploded (secondary tracks grew by orders of magnitude per generation; the counts were read off the console and not kept in a log, so they are not quoted here); the run never finished. Windows are now updated only after the last batch of an iteration and applied in the next one, bins with relative error above 0.3 get no window, `max_split` is 5 and the lower bounds are floored at 1e-3 of the largest. (2) After iteration 1 the next `openmc` aborted with "Failed to open HDF5 file with mode 'w': summary.h5" because the python `StatePoint` kept summary.h5 open; fixed with `sp.close()`. The original iteration-1 abort ran with `output=False`, so its message was never captured; cause (1) is the one reproduced with output on. (3) The window file written in iteration k contains all k window sets (the loaded ones plus the new one) and OpenMC applies the first match, so only the newest set is used (`load_ww`).

#### Pre-A2 windows (generated before A2, procedure violation, superseded)

Iteration 1: 20000 photons per batch x 10 batches, 403 s wall (analog, no windows); iterations 2 and 3 (rerun with newest set only) together 2007 s wall.

Windowed run with the pre-A2 windows: 10 batches of 50000 photons, 1459 s transport; analog reference: 20 batches of 1000000 photons, 585 s transport. FOM = 1/(rel_err^2 T) with T the transport time of each run, compared per unit time (not at equal particle count).

| tally | analog fluence | analog rel. err | analog FOM | WW fluence | WW rel. err | WW FOM | gain |
|---|---|---|---|---|---|---|---|
| P3 | 3.747e-09 | 0.48 | 0.00742 | 7.988e-09 | 0.333 | 0.00619 | 0.835 |
| P4b | 8.207e-09 | 0.312 | 0.0175 | 4.643e-09 | 0.101 | 0.0668 | 3.8 |
| P5 | 0.000e+00 | n/a | n/a | 9.713e-13 | 0.74 | 0.00125 | n/a |

#### Post-A2 windows (regenerated from scratch after A2; these are the valid result)

Timestamps: `xml/fom_magic3_postA2/weight_windows_it1.h5` 2026-11-02 20:55:25, `weight_windows.h5` 2026-11-02 21:12:16; A2 files: `a2_ratio.json` 2026-11-02 20:30:46, `los_audit.md` 2026-11-02 20:55:28. Same settings as the pre-A2 final pass (3 iterations of 20000 photons x 10 batches, update_interval 10, threshold 0.3, ratio 5, floor 1e-3, max_split 5), but all three iterations rerun from scratch. Generation: iteration 1: 12 s wall; iteration 2: 410 s wall; iteration 3: 595 s wall; total 1027 s wall.

Windowed run with the post-A2 windows: 10 batches of 50000 photons, 4566 s transport; analog reference: 20 batches of 1000000 photons, 585 s transport. FOM = 1/(rel_err^2 T) with T the transport time of each run, compared per unit time (not at equal particle count).

| tally | analog fluence | analog rel. err | analog FOM | WW fluence | WW rel. err | WW FOM | gain |
|---|---|---|---|---|---|---|---|
| P3 | 3.747e-09 | 0.48 | 0.00742 | 7.988e-09 | 0.333 | 0.00198 | 0.267 |
| P4b | 8.207e-09 | 0.312 | 0.0175 | 4.643e-09 | 0.101 | 0.0213 | 1.22 |
| P5 | 0.000e+00 | n/a | n/a | 9.713e-13 | 0.74 | 0.0004 | n/a |

Gain, pre-A2 windows vs post-A2 windows (FOM gain over analog): P3 0.835 vs 0.267; P4b 3.8 vs 1.22; P5 n/a vs n/a.

Machine load caveat: the post-A2 windowed run shared the CPUs with another container (a foreign job at over 100 % CPU, seen with docker stats), so its transport time (4566 s) is inflated against the pre-A2 run of the same photon count (1459 s) and its FOM per time is understated by about that ratio; the tally means and relative errors are identical to the pre-A2 run (same seed, regenerated windows reproduce the earlier ones), so the gain difference is machine load only.

Reading: the windows cost about 100 times more transport time per source photon than analog (splitting multiplies the tracks by about two orders of magnitude), so the gain per unit time is small. The analog P3 and P4b numbers rest on a handful of scoring histories (relative error 0.31 to 0.48), so the gains carry a similar uncertainty. Stronger variance reduction for the deep tallies would need either the collimated beam handled separately (a directional source or next-event estimator) or windows on a mesh refined around the axis; both are outside this item.


## TH.1a (2026-11-03): ornl_benchmark gate FAILED, station cases not run

Files in th1a/: benchmark.json, REPORT.md, results_TH_1a.json, diagnose_bench.json, analytic_bench.json. Containers pn-th1a_bench and pn-th1a_bench_t11 (started and ended by this worker, run with --rm; acc_u1q_* untouched).
ornl_benchmark variant, 88.41 GWd/tHM, 100 h, full line source (784 lines, 54 radiating nuclides, T1.1 inventory plus the T1.3 short-lived set): 82.4 R/h, ratio to S5 (33.5 R/h) = 2.46, outside [0.5, 2.0]. Stop condition of the close-out brief: no station case, no weight-window regeneration, no TID. Nothing tuned.
Diagnostic only (not the gate): T1.1 nuclides alone (57 lines) give 23.2 R/h, ratio 0.69; the short-lived set contributes 67.7 of 93.9 R/h unscattered (La-140, I-132 largest). Resolving needs the S5 source inventory definition. Dose tables: NIST mu_en/rho for air and silicon saved in th1a/refs and mu_en_rho.json. Run 1e7 histories in 193 s on 2 threads.
