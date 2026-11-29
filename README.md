# pebble_node

A toy-scale, end-to-end simulation chain for measuring the burnup of fuel pebbles in a pebble-bed reactor. A pebble
leaving the core passes a gamma station. The chain predicts its fission-product inventory, simulates the detector
spectrum, and infers burnup with calibrated uncertainty fast enough to run on FPGA-class hardware. A second domain
(seismic) reuses the same amortised-inference and monitoring machinery.

Everything here runs at toy scale on a laptop. Results are research evidence, not plant-qualified numbers.

## Status

Each task has an acceptance test in `tests/`. The latest verified state of every task is in `CLOSEOUT_STATUS.md`, and
the full append-only history is in `STATUS.md`.

| Area | Tasks | Outcome |
|---|---|---|
| Inventory and detector response | T1.1, T1.2 | passed |
| Spectrum generator and peak estimator | T1.3 | passed for relative uncertainty only |
| Amortised posteriors | T2.1 (MLP), T2.2 (CNN) | T2.1 passed. T2.2 failed: the CNN does not beat the MLP baseline (training defect suspected) |
| Multi-pass posterior update | T3.1 | failed: coverage below band on passes 2 to 6 |
| Calibration and distribution shift | T4.1, T4.2 | passed |
| Quantisation and fixed-point sweeps | T5.1, T5.2, TH.3 | passed |
| CUSUM drift monitoring | T6.1, T6.2 | passed, with the verdict "not achievable" at the tested step sizes |
| DEM timing | T7.1 | passed |
| Station geometry and OpenMC model | ST.1, ST.2 | passed |
| Station dose benchmark | TH.1a | failed at its benchmark gate (ratio outside [0.5, 2]) |
| Seismic domain | TD.1, TD.6 | passed |

Failed tasks are recorded negative results. Their acceptance tests are kept failing on purpose so that the record
cannot silently change. Analysis of each failure is in `docs/HANDOFF.md`.

## Repository layout

| Path | Contents |
|---|---|
| `measurement/` | depletion inventory, detector response, spectrum generation, peak estimation, reconciliation with published data |
| `posterior/` | amortised neural posteriors (MLP, CNN, hybrid) and the multi-pass update |
| `calibration/` | calibration and shift experiments |
| `hardware/` | quantisation, hls4ml fixed-point sweeps, bit-flip sensitivity |
| `hardware_env/` | station geometry, OpenMC models, dose benchmark |
| `monitoring/` | CUSUM drift detection and audits |
| `dem/` | discrete-element (YADE) timing study |
| `seismic/` | second-domain transfer of the inference and monitoring pipeline |
| `studies/` | evidence packages for studies A to D (`claims.md`, `gaps.md`, figures) |
| `plan/` | task plan workbook and its builder |
| `results/` | cross-task outputs: freeze record, prices, commit map |
| `logs/` | per-task run notes |
| `tools/` | status generation, number-traceability checker (`orphans.py`), data fetch, report builders |
| `tests/` | acceptance and unit tests, one file per task |
| `docs/` | handoff, freeze record, design notes, diagnostics |

Root-level records read by the tooling: `STATUS.md` (append-only task log), `CLOSEOUT_STATUS.md` (generated, one row
per task), `ASSUMPTIONS.md` (numbered modelling assumptions and deviations), and `VAST_GO.md` (a cloud-run plan that
has not been approved). `progress.pdf` is a generated summary.

## Setup

Requires Python 3.13 (3.11 or newer should work).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

### Nuclear data

The inventory and spectrum code reads ENDF/B-VIII.0 decay, fission-yield and neutron files from NNDC. They are not
committed. Fetch and verify them (pinned SHA-256) with:

```bash
T11_ENDF_DIR=logs/T1.1/dl bash tools/fetch_endf.sh
```

The code reads `T11_ENDF_DIR` and defaults to `logs/T1.1/dl`.

### Optional external dependencies

- **Sibling checkouts** `../pebble_twin` and `../seismic_toy`, used read-only by T5.1 and the seismic tasks.
- **Docker** with the OpenMC image, used by `tests/test_station.py` and the station and dose runs.

Tests that need a missing dependency fail at setup. They do not indicate a code defect.

## Running tests

```bash
python -m pytest tests -p no:cacheprovider
```

The full suite takes about 20 minutes on a laptop. On a clean clone with all dependencies present, the expected
result is that every test passes except these nine acceptance tests of failed tasks
(`results/freeze.json`, key `expected_failing_tests`):

- `tests/test_R3_2.py::test_ACCEPT_every_row_in_band_or_cited`
- `tests/test_R3_3.py::test_ACCEPT_coverage_in_band_every_pass`
- `tests/test_T2_2.py::test_coverage_in_band[0.70]`, `[0.85]`, `[1.15]`, `[1.30]`
- `tests/test_T2_2.py::test_nll_better_than_t21_mean`
- `tests/test_T3_1.py::test_ACCEPT_width_reduction_and_coverage_in_band`
- `tests/test_TH_1a.py::test_benchmark_ratio_in_band`

Some tests check that a design file was registered before its results by comparing file modification times. After a
fresh clone, restore the recorded times first:

```bash
python tools/mtimes.py restore
```

## Reproducing results

Each task directory contains the script that produced its results JSON. Reports (`REPORT.md`, `progress.pdf`) are
generated from those JSONs and contain no hand-typed numbers. `tools/orphans.py` checks that every number in a
document traces to a results file. Resume commands for open work are in `docs/HANDOFF.md`.

## Conventions

- Every number in a document must trace to a committed results JSON.
- Acceptance bands and test tolerances are never loosened after results are seen.
- Deviations from a task design are recorded in `ASSUMPTIONS.md` before the affected run.

See `CONTRIBUTING.md`.

## License

No license has been chosen yet. All rights reserved.
