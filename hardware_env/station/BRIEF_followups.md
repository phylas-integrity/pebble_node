# station follow-ups brief (verbatim from the user, 2026-11-02)

station follow-ups (hardware_env/station), laptop, run to completion, log in STATION_LOG.md:
1. Line-of-sight audit: for P1–P5, trace a ray from the measured-pebble centre and from each queue pebble to the tally centre; list every cell and material crossed with path length (openmc ray or a CSG ray-cast in Python). Write los_audit.md. If P4 has unshielded sight of any pebble, rename it P4_equipment_room (worst case) and add P4b: a 5 cm tally sphere in a 3 mm steel cabinet inside the BUMS room, 1.5 m from the pebble centre, behind the Pb chamber on the detector side. Add both to params.yaml (ASSUMED) and the drawing.
2. Source-check: verify every S1–S8 value in refs/SOURCES.md and params.yaml against research/bums_report.md; output source_check.md with match/mismatch per value; fix mismatches and re-run tests.
3. Fix overlapping labels on View A1 (Pb radii), View C (sealing flange), View B (P1, P3); re-run the sheet-number test.
4. Smoke rerun: 1e6 photons, report P1, P2, P3, P4, P4b, P5 fluence and rel_err; then generate weight windows for P3, P4b and P5 (random-ray FW-CADIS if available in the installed OpenMC, else MAGIC 3 iterations) and report FOM before/after. No dose conversion yet; that is TH.1a.
Return 6 lines: LOS finding for P4, P4b fluence, source-check mismatches, FOM gain, tests, commit.

## Part A: ST.2 amendment (user, 2026-11-02, verbatim; do not restart completed items)

A1. Sight-line criterion. Replace any material-presence definition of "unshielded" with optical thickness. For each ray (measured-pebble centre and each queue-pebble centre to each tally centre P1, P2, P3, P4, P4b, P5), compute μx = Σ μ_i(662 keV) · L_i over crossed cells, using total attenuation coefficients without coherent scattering from NIST XCOM for each material in materials.md (cite the table values in materials.md). "Unshielded" means μx < 1. Write los_audit.md: per ray, the cells crossed, path lengths, μ_i, μx, and r (distance).
A2. Consistency check against the smoke run. Predicted uncollided fluence per source photon at each tally = exp(−μx)/(4π r²) for the measured pebble only. Compare with the smoke-run fluence (and the 1e6 rerun when available). Report the ratio measured/predicted per tally. Ratios between 1 and ~5 are consistent (buildup); a ratio below 0.5 or above 20 is flagged as a geometry or tally error and must be explained before item 4's weight windows are generated. Specifically report the predicted P4/P1 ratio and compare it with the observed 75.
A3. Report file. If research/bums_report.md now exists, also check S1–S8 against it; list disagreements between the report and the originals in source_check.md under "report vs original"; do not change params.yaml toward either without recording which source won and why.
A4. Return: P4 μx and LOS verdict, P4b fluence, predicted vs observed P4/P1, source-check mismatches, FOM gain, tests, commit.

General (both parts of the user's brief): Every number in any .md traces to a JSON (tools/orphan_numbers.py). Workers return 10-line summaries; per-task cap 80K output tokens; checkpoint to RESUME.md if exceeded.
