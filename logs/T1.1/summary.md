# T1.1 summary (rework)

Delivered grid: 0 then 41 geometric points (ratio 1.1) from 1.0 to 45.259 then 50 to 200 step 5, 73 rows in measurement/inventory.csv. Values are model output from ENDF/B-VIII.0 (class c in sources.md); none is digitized or table-sourced.
Activity at 90 GWd/tHM: see results/T1.1.json key inventory_at_90GWd_Bq_per_gHM. Cs134/Cs137 = 0.966, Eu154/Cs137 = 0.0079.

Pre-registered held-out check on the delivered grid (every other non-zero point, linear from its two neighbours, B = 0 is an exact anchor, valid from B = 1.0): PASSED, threshold 2 percent.
Max error (percent) and where (GWd/tHM): Cs137 0.01 at 50.0, Cs134 1.29 at 50.0, Eu154 0.86 at 1.1, Ce144 0.35 at 50.0, Zr95 0.30 at 13.11, Nb95 0.68 at 1.1, Ru106 0.24 at 60.0.
Superseded uniform-grid check (10 to 5 GWd/tHM) stays in the JSON as superseded_check and was FAILED (Cs134 11.1 percent at 15).

Validation: no published measured pebble Cs-137, Cs-134 or ratio found. Comparison with the INET Cs-137 burnup relation: formula over model FIMA is 0.976 at 10, 0.972 at 50 and 0.967 at 90 GWd/tHM. Pu-239 shares of Cs-137 and Cs-134 at 80 GWd/tHM match the cited calculation within 2 percent relative (see JSON).
Still unsourced: neutron temperature and spectrum join (sensitivity in JSON), HM per pebble and enrichment are second-hand (INL page 403), Nabielek 2020 uncertainty, and absolute accuracy of the model against any measurement.
