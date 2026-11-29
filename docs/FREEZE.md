# FREEZE (rerun 2026-11-04): NOT TAGGED, stop condition (environment: Docker engine)

Clean clone of commit 1c843b0 at `r_and_d/_pn_freeze_clone` (deleted and recreated), fresh venv `C:\pn_freeze\v` (Python
3.13.1; `pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu`; versions in
`results/freeze_pipfreeze.txt`), then `python tools/mtimes.py restore` (541 of 541 files) and
`T11_ENDF_DIR=<clone>/logs/T1.1/dl bash tools/fetch_endf.sh`, which verified the pinned SHA-256 of all three NNDC zips:
- ENDF-B-VIII.0_decay.zip 9087395f6d74fe35b47bb4c8b37ef53b44e67569196c933f835a53cdf8d03d5e
- ENDF-B-VIII.0_nfy.zip 92c5371fdb21eecf4989f48828671b904186abc6386b3d7510c8fcee2ee5ffcf
- ENDF-B-VIII.0_neutrons.zip a1cced11710eb36690c5ad7b64d414465c5849f5428904049c864e9beca28894

Command (one process): `python -m pytest tests -p no:cacheprovider -rfE --junitxml=...`. Output: `results/freeze_pytest.txt`,
`results/freeze_junit.xml`. Counts and test names: `results/freeze.json` (`run_20261104`).

Result: 130 passed, 9 failed, 2 errors.

The 9 failures are exactly the expected acceptance failures of tasks recorded failed or negative:
- tests/test_R3_2.py::test_ACCEPT_every_row_in_band_or_cited (R3.2 failed)
- tests/test_R3_3.py::test_ACCEPT_coverage_in_band_every_pass (T3.1 failed)
- tests/test_T2_2.py::test_coverage_in_band[0.70], [0.85], [1.15], [1.30] (T2.2 failed)
- tests/test_T2_2.py::test_nll_better_than_t21_mean (T2.2 failed)
- tests/test_T3_1.py::test_ACCEPT_width_reduction_and_coverage_in_band (T3.1 failed)
- tests/test_TH_1a.py::test_benchmark_ratio_in_band (TH.1a failed at its gate)

The 2 errors are not acceptance failures, so the repo is not tagged toy-phase-v1:
- tests/test_station.py::test_c_openmc_geometry_matches_params and ::test_d_smoke_run_exits_zero, setup error
  `subprocess.TimeoutExpired` (170 s) in `_docker`. The Docker Desktop engine was running (client and server 27.5.1) but
  answered HTTP 500 on `/containers/json` before the run and still after it. Docker Desktop had been started for this freeze
  (ASSUMPTIONS 12 rule). It was not restarted, because the engine also hosts containers this work did not start (acc_u1q_*).
  These tests passed in the 2026-11-03 freeze with a working engine; the code under test is unchanged since then.

Earlier stop causes, now fixed: ENDF data missing from the clone (F1, tools/fetch_endf.sh); module-name collision between
pebble_twin `amortized` and seismic_toy (F2, `seismic_amortized` loaded by path, tests/test_import_isolation.py).

History rewrite (F8, 2026-11-04): `git filter-repo` removed posterior/t2_1_traincache.npz, posterior/t2_1_traincache2.npz and
posterior/t2_2/traincache3.npz; `*traincache*.npz` is gitignored. Backup bundle
`r_and_d/_backups/pebble_node_prefilter_20261104.bundle` (sha256 663a4ea3a6e816afe685788c0f543cbf588f7db15c8ef3340a7f4d667b94bd9e);
cache copies in `r_and_d/_backups/pebble_node_caches_20261104/`; old-to-new map `results/commit_map_filter_repo_20261104.txt`.
Not pushed; no remote.

To tag: once the Docker engine answers `docker ps` (for example after the foreign containers finish and Docker Desktop is
restarted by its owner), rerun this procedure; tag toy-phase-v1 if the only failures are the 9 above.
