# T4.1 summary
Ran calibration/run_T4_1.py (12 s, 2 threads) then calibration/make_report.py. 200 cluster splits each.
Pebble (pool cal + test_a, 3500 pebbles): Gaussian 90% cov before -1.16 pp gap, after conformal max gap 0.11 pp.
Seismic (test_in 500 records, record = cluster): reproduced 96.4% exactly; after conformal max gap 0.76 pp.
Decomposition: 6.4 pp over-coverage; per-bin sigma rescale removes 5.2 pp (variance head inflated, sigma/RMS residual 1.35 to 2.28); 1.2 pp is peaked residual shape.
Acceptance passed; tests/test_T4_1.py 7 passed.
Deviation: seismic has no natural cluster beyond the record (unique seeds), so clusters = records.
