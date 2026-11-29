# RESUME (ST.2 checkpoint, 2026-11-02, by conductor request)

The user amended ST.2: **no weight windows may be generated or used until a new line-of-sight consistency check (uncollided-fluence prediction vs the smoke run, called A2 here) is done.** The weight-window run was NOT launched. No weight-window file exists (the one MAGIC attempt aborted in iteration 1 before writing any; nothing to mark "generated before A2"). My container pn-st2_magic was stopped; no pn-st2* container is running. Other containers (acc_u1q_*) were never touched.

## Done
1. LOS audit (item 1): `los_audit.py` (CSG ray-cast, openmc.lib.find_cell, 0.25 mm steps, bisected) -> `los_audit.json`, `los_report.py` -> `los_audit.md` (definition first: UNSHIELDED = narrow-beam transmission at 661.657 keV >= 0.10; STRICT = mass thickness < 7.85 g/cm2 = 1 cm steel-equivalent; 6 tallies x 8 pebbles). Result: P4 is UNSHIELDED for 7 of 8 pebbles (all 7 queue pebbles, T = 0.31-0.35, 8.7-10.2 g/cm2 through the ASSUMED 8 mm chute wall + 3 mm cabinet wall), strict criterion 0 of 8 (margin small); the measured pebble is behind the turntable (T = 0.073). P2 unshielded for 3 of 8; P1, P3, P4b, P5 for 0 of 8.
2. P4 renamed `P4_equipment_room` (params labels, OpenMC cell/tally names, drawing); P4b added: param `p4b_distance` 1500 mm ASSUMED, 600 mm cube 3 mm steel cabinet (same cabinet_size/cabinet_wall) centred on the axis at x = 1500, tally radius = tally_radius (50 mm; "5 cm" read as radius to match P1-P5). In `openmc_station.py`, `station_params.py` derived block regenerated, `station_drawing.py` (view B, table).
3. Source check (item 2): `source_check.md` (reference file research/bums_report.md missing; primary sources used: Google Patents S1, CPC PDF S2, arXiv S4, OSTI PDF S5 copy in logs/ST.2/). 28 match, 1 mismatch (queue_pitch: S1's "about 250 mm" is the lug-stop-to-stop-surface distance, not pebble spacing; tag changed S1 -> ASSUMED in params.yaml), S3, S6, S7, S8 not verifiable (MDPI 403 etc.). `refs/SOURCES.md` header updated.
4. Labels (item 3): View A1 Pb radii moved below the chamber (crystal/can leaders separated, wall label boxed), View B (P1/P3 dims restaggered, P1 y as a leader, P4b dim, flange boundary label moved), View C sealing-flange label moved inside. Drawing regenerated (`station_A3.*`). Sheet-number test passes.
5. Smoke rerun, analog, 1e6 photons, 20 batches, seed 11, 585 s transport (`xml/fom_analog/fom_analog.json`, log `logs/ST.2/analog.log`); fluence per source photon in the 50 mm-radius spheres (cm^-2), rel_err:
   - P1 4.62e-8, 10.5 %
   - P2 1.081e-5, 0.66 %
   - P3 3.75e-9, 48 %
   - P4_equipment_room 1.376e-6, 2.3 %
   - P4b 8.21e-9, 31 %
   - P5 0 (no scores)
   Analog FOM (1/(rel_err^2 T)): P1 0.154, P2 38.7, P3 0.0074, P4 3.20, P4b 0.0175, P5 undefined.
6. FW-CADIS check: OpenMC 0.16.0 accepts method 'fw_cadis' in WeightWindowGenerator, but random-ray mode needs a multigroup XS library and cannot transport photons; attempt `fw_cadis_try.py` failed: "No mgxs.h5 file was specified in materials.xml or OPENMC_MG_CROSS_SECTIONS" (`logs/ST.2/fw_cadis_try.log`). Fallback is MAGIC (3 iterations).
7. Tests: `tests/test_station.py` **6 passed** (53 s) after all changes: a, a(all sheets), b, c (now incl. P4b bbox/position), d (smoke, P4b keys), e (los_audit.md and source_check.md content).

## In progress / known issue
- `openmc_fom.py magic` aborted ("OpenMC aborted unexpectedly") in iteration 1 with output=False; I set output=True and started a debug run (`--particles 2000 --iters 1 --out xml/fom_magic_dbg`, `logs/ST.2/magic_dbg.log`) which was stopped at the conductor's request before it printed the cause. Cause unknown (suspects: weight_window_generators on a photon model with a 200 mm mesh, energy bounds [1e4, 1e5, 4e5, 1e6]; or max_realizations=10 with 10 batches). The `xml/fom_magic*` dirs hold inputs only.

## Remaining steps (exact commands, from this folder, only after A2 is done)
0. A2 (new, user-requested, not started): predict the uncollided fluence at each tally from the geometry (first-collision point source, narrow-beam attenuation along the `los_audit.json` ray, 1/(4 pi r^2) per source photon, averaged over the sphere) and compare with the analog smoke numbers above, in particular P4_equipment_room (predicted from T = 0.073 for pebble_0) and P2. Write the comparison in STATION_LOG.md.
1. Debug MAGIC: `./run_openmc.sh magic "python3 openmc_fom.py magic --particles 2000 --iters 1 --out xml/fom_magic_dbg"` and read the last 20 lines of `logs/ST.2/magic_dbg.log` (output=True is already set in openmc_fom.py).
2. Generate: `./run_openmc.sh magic "python3 openmc_fom.py magic --particles 200000 --iters 3 --out xml/fom_magic" > ../../logs/ST.2/magic.log 2>&1 &` (writes `weight_windows.h5`, `magic_log.json`).
3. Windowed run, same particle count as the analog run: `./run_openmc.sh ww "python3 openmc_fom.py ww --particles 1000000 --ww xml/fom_magic/weight_windows.h5 --out xml/fom_ww" > ../../logs/ST.2/ww.log 2>&1 &` -> `xml/fom_ww/fom_ww.json`; FOM gain per tally = FOM_ww / FOM_analog (P3, P4b, P5; P5 analog FOM undefined, report the WW FOM and its rel_err); state generation cost separately.
4. Append the ST.2 section to STATION_LOG.md (not yet written: STATION_LOG.md still carries the ST.1 text; its counts of published/ASSUMED parameters changed by 1 because of queue_pitch; the drawing title block and sheet 3 are regenerated and correct), then `python station_params.py --write; python station_drawing.py; python los_report.py` if params change, and re-run `python -m pytest tests/test_station.py -q` (6 tests, ~1 min, uses docker names pn-st2_test_*).

## Files
`hardware_env/station/`: params.yaml, station_params.py, openmc_station.py, openmc_fom.py, fw_cadis_try.py, los_audit.py, los_report.py, los_audit.json, los_audit.md, source_check.md, run_openmc.sh (container prefix pn-st2_), station_drawing.py, station_A3.pdf/.svg/_s2/_s3. `tests/test_station.py`. `logs/ST.2/` (analog.log, magic.log, magic_dbg.log, fw_cadis_try.log, los.log, ornl_spr_2023_2988.pdf, yan2013.pdf). Not committed.
