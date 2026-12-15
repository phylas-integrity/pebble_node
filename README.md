# pebble_node

**On-line burnup inference for pebble-bed reactor fuel: from fission-product inventory to calibrated posteriors on fixed-point hardware, at toy scale.**

[![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![CI](https://github.com/phylas-integrity/pebble_node/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/phylas-integrity/pebble_node/actions/workflows/ci.yml)
[![Docs](https://github.com/phylas-integrity/pebble_node/actions/workflows/docs.yml/badge.svg?branch=main)](https://phylas-integrity.github.io/pebble_node/)
[![Status: research prototype](https://img.shields.io/badge/status-research%20prototype-orange)](#results-at-a-glance)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230?logo=ruff&logoColor=white)](https://github.com/astral-sh/ruff)

<p align="center">
  <img src="docs/_static/img/pipeline.svg" alt="pebble_node pipeline: depletion inventory, detector response, spectrum generation, amortised posterior, calibration, fixed-point deployment, drift monitoring" width="900">
</p>

<p align="center">
  <img src="docs/_static/img/anim_pebble_measurement.gif" alt="A pebble advances to the measurement position and its HPGe spectrum builds up over the count time" width="800">
</p>

pebble_node is a toy-scale, end-to-end simulation chain for measuring the burnup of fuel pebbles in a pebble-bed
reactor. A pebble leaving the core passes a gamma station. The chain predicts its fission-product inventory, simulates
the detector spectrum, and infers burnup with calibrated uncertainty fast enough to run on FPGA-class hardware. A second
domain (seismic) reuses the same amortised-inference and monitoring machinery.

> [!NOTE]
> Everything here runs at toy scale on a laptop. Results are research evidence, not plant-qualified numbers.

**Documentation: [phylas-integrity.github.io/pebble_node](https://phylas-integrity.github.io/pebble_node/)**

## Contents

- [Motivation](#motivation)
- [How the chain works](#how-the-chain-works)
- [Key ideas](#key-ideas)
- [Results at a glance](#results-at-a-glance)
- [Quick start](#quick-start)
- [Running the tests](#running-the-tests)
- [3D views](#3d-views)
- [Demos](#demos)
- [Documentation](#documentation)
- [Repository layout](#repository-layout)
- [Reproducing results](#reproducing-results)
- [Conventions](#conventions)
- [Contributing](#contributing)
- [How to cite](#how-to-cite)
- [License](#license)

## Motivation

In a pebble-bed reactor, fuel pebbles circulate through the core several times. Each time a pebble exits, the plant
must decide whether to reinsert it or discharge it, and that decision rests on an estimate of its burnup. The estimate
has to be made per pebble, within the time the pebble spends at the measurement station, from a short gamma
spectrum. A useful estimate therefore needs three properties at once: it must be fast, it must carry an honest
uncertainty, and it must stay trustworthy as the detector ages or drifts. This repository builds and tests each link
of such a measurement chain in simulation, and records where it holds and where it does not.

## How the chain works

| Stage | Task(s) | What it does | Code |
|---|---|---|---|
| 1. Inventory | T1.1 | Depletion model of the fission-product inventory versus burnup, built from ENDF/B-VIII.0 decay, fission-yield and neutron data | `measurement/inventory.py` |
| 2. Detector response | T1.2 | NaI and HPGe response (resolution, continuum) for the station geometry | `measurement/response.py` |
| 3. Spectra and peaks | T1.3 | Spectrum generator (counting noise, ambient background, dead time) and a photopeak estimator | `measurement/gen_spectra.py`, `measurement/peaks.py` |
| 4. Amortised posterior | T2.1, T2.2 | Neural posterior over burnup: an MLP on peak features (T2.1) and a CNN on the full spectrum (T2.2) | `posterior/` |
| 5. Multi-pass update | T3.1 | Sequential filter that combines a pebble's measurements across passes | `posterior/t3_1/`, `posterior/r3_3/` |
| 6. Calibration and shift | T4.1, T4.2 | Conformal calibration and coverage under detector-sensitivity shift | `calibration/` |
| 7. Fixed-point deployment | T5.1, T5.2, TH.3 | Quantisation, hls4ml fixed-point sweeps and bit-flip sensitivity of the deployed network | `hardware/` |
| 8. Drift monitoring | T6.1, T6.2 | CUSUM detection of detector-sensitivity drift from the measurement stream | `monitoring/` |
| 9. Pebble flow | T7.1 | Discrete-element (YADE) timing of pebble flow and residence-time distribution | `dem/` |
| 10. Station and dose | ST.1, ST.2, TH.1a | Sourced station geometry, OpenMC transport model, dose benchmark | `hardware_env/` |
| 11. Second domain | TD.1, TD.6 | Transfer of calibration and fixed-point deployment to a seismic damage model | `seismic/` |

## Key ideas

- **Amortised simulation-based inference.** The posterior network is trained once on simulated spectra and then
  evaluated per pebble in a single forward pass. No per-measurement fitting or sampling is needed at run time.
- **Calibrated coverage.** Predictive intervals are conformally calibrated, and coverage is tested at nominal and
  shifted detector sensitivity, with acceptance bands fixed before any result is seen.
- **Physics-aware inputs.** Photopeak counts scale as sensitivity x live fraction x count time, so the network sees
  sensitivity-corrected rates plus raw-count noise terms. This is what keeps coverage stable under sensitivity shift
  (T4.2).
- **Multi-pass updates.** A pebble is measured on every pass. The sequential filter combines passes and models the
  correlation between them (equicorrelated refit, R3.3).
- **Fixed-point FPGA deployment.** The trained network is swept over `ap_fixed` widths and rounding modes in hls4ml
  C simulation, then stress-tested with stored-bit faults, to find the narrowest representation that keeps coverage.
- **Drift monitoring.** A CUSUM on the measurement stream is designed against an in-control false-alarm target and
  evaluated for detection rate and delay.
- **Cross-domain transfer.** The same calibration and fixed-point analysis is applied to a seismic damage model, to
  separate what is specific to pebbles from what is generic to amortised posteriors.

## Results at a glance

<p align="center">
  <img src="docs/_static/img/task_status.png" alt="Task status overview" width="800">
</p>

Status as of 2026-12-01 (release v0.1.0, last regenerated from `CLOSEOUT_STATUS.md`). Each task has an acceptance test in `tests/`. The latest verified state of every task is in
[`CLOSEOUT_STATUS.md`](CLOSEOUT_STATUS.md) (generated), and the full append-only history is in
[`STATUS.md`](STATUS.md). Every figure below is copied from `CLOSEOUT_STATUS.md`.

| Area | Task | Outcome | Key numbers |
|---|---|---|---|
| Inventory | T1.1 | passed | max held-out interp error 1.29% (Cs-134 at 50) |
| Detector response | T1.2 | passed | FWHM(662) NaI 7.05% vs cited 7.0%, HPGe 1.977 vs 1.987 keV |
| Spectrum generator and peak estimator | T1.3 | passed for relative uncertainty only | part-1 RSD 7.85% in band [4.33, 9.75] |
| Amortised posterior (MLP) | T2.1 | passed | coverage 0.874 / 0.895 / 0.892 / 0.917 / 0.900 at s 0.70-1.30; NLL mean 1.957 |
| Amortised posterior (CNN) | T2.2 | failed: training defect suspected | hybrid CNN mean NLL 2.0843 vs T2.1 1.957 |
| Multi-pass update | T3.1 | failed | coverage per pass 0.9304/0.9145/0.8873/0.8765/0.9118/0.8846, pass 1 out of band; width ratio 0.9928 |
| Calibration | T4.1 | passed | pebble max gap 0.115 pp, seismic 0.762 pp after clustered conformal |
| Distribution shift | T4.2 | passed | with s input coverage 0.874/0.895/0.892/0.917/0.900 at -30..+30%; without: 0.103/0.613/0.938/0.749/0.363 |
| Quantisation | T5.1 | passed | 9 cells; 5 drop >3 pp (max 42.2); QAT max drop 2.16 pp |
| hls4ml fixed-point sweep | T5.2 | passed | float32 88.87% reproduced; RND/SAT first fail <10,4> |
| Bit-flip sensitivity | TH.3 | passed | ap_fixed<12,4,RND,SAT> v2 MLP, 54552 stored bits; bits to 85% = 8 |
| CUSUM drift monitoring | T6.1, T6.2 | passed, verdict "not achievable" at the tested step sizes | T6.1 FPR 0.0725-0.0813/day; T6.2 5% step TPR 0.054 [0.051, 0.057] at 1/day |
| DEM timing | T7.1 | passed | jammed after 10,289 exits (mean 1.03 passes), 10,336 s active wall |
| Station geometry | ST.1 | passed | 83 params (43 published S1-S8, 40 ASSUMED) |
| OpenMC station model | ST.2 | passed | P4 mux 2.585 shielded |
| Station dose benchmark | TH.1a | failed at its benchmark gate | ornl_benchmark 82.4 R/h vs S5 33.5 R/h, ratio 2.46 outside [0.5, 2] |
| Spectrum reconciliation | R3.2 | failed | Table 1 sim/paper worst 17.52 (I-132) |
| Seismic calibration | TD.1 | passed | over-coverage 96.4%; temperature T 0.641 gives 89.2% [85.2, 92.8] on the odd half |
| Seismic fixed point | TD.6 | passed | RND/SAT <16,6> 96.0/73.6 (float 96.4/74.0) |

Failed tasks are recorded negative results. Their acceptance tests are kept failing on purpose so that the record
cannot silently change. Analysis of each failure, and the decisions that would unblock it, are in
[`docs/HANDOFF.md`](docs/HANDOFF.md). Tasks not listed above (for example T2.3, T7.2, T7.3, TD.2 to TD.5) are not
started.

<!-- RESULT FIGURES -->

### The chain in pictures

![Simulated gamma spectrum of one pebble seen by NaI(Tl) and HPGe](docs/_static/img/fig_spectrum.png)

*Simulated gamma spectrum of one pebble seen by NaI(Tl) and HPGe, with the caesium lines used by the peak estimator highlighted.*

![Detector response](docs/_static/img/fig_detector_response.png)

*Detector response: total and full-energy-peak efficiency, energy resolution, and the response to a single 661.7 keV line.*

![Amortised posterior for one test pebble against its true burnup](docs/_static/img/fig_posterior_example.png)

*Amortised posterior for one test pebble against its true burnup, and posterior mean against truth for all test rows.*

![Seismic second domain](docs/_static/img/fig_seismic.png)

*Seismic second domain: predicted damage fraction with 90% intervals, and coverage against fixed-point bit width.*


![T3.1 multi-pass update after the R3.3 refit](docs/_static/img/results_t3_1_coverage_per_pass.png)

*T3.1 multi-pass update after the R3.3 refit: coverage per pass against the acceptance band. Pass 1 sits just above the band, so T3.1 fails.*

![Amortised posteriors](docs/_static/img/results_t2_nll_by_sensitivity.png)

*Amortised posteriors: test negative log-likelihood by detector sensitivity. The spectral CNNs, including the R3.1 hybrid, do not beat the T2.1 MLP at any sensitivity.*

![TH.3 single-bit upsets in the fixed-point MLP](docs/_static/img/results_th3_bitflips.png)

*TH.3 single-bit upsets in the fixed-point MLP: median coverage over fault sets falls below the 0.85 threshold at k = 8 flipped bits.*

![T6.1 CUSUM detection rate against step size. No cadence or throughput reaches the required true-positive rate.](docs/_static/img/results_t6_cusum_tpr.png)

*T6.1 CUSUM detection rate against step size. No cadence or throughput reaches the required true-positive rate.*

![R3.2 reconciliation with Nabielek Table 1](docs/_static/img/results_r3_2_line_ratios.png)

*R3.2 reconciliation with Nabielek Table 1: simulated over published counts per line.*

## Quick start

Requires Python 3.13 (3.11 or newer should work).

```bash
git clone https://github.com/phylas-integrity/pebble_node.git
cd pebble_node

python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

**Nuclear data.** The inventory and spectrum code reads ENDF/B-VIII.0 decay, fission-yield and neutron files from
NNDC. They are not committed. Fetch and verify them (pinned SHA-256) with:

```bash
T11_ENDF_DIR=logs/T1.1/dl bash tools/fetch_endf.sh
```

The code reads `T11_ENDF_DIR` and defaults to `logs/T1.1/dl`.

**File times.** Some tests check that a design file was registered before its results by comparing file modification
times. A fresh clone sets every mtime to checkout time, so restore the recorded times first:

```bash
python tools/mtimes.py restore
```

**Run the tests:**

```bash
python -m pytest tests -p no:cacheprovider
```

### Optional external dependencies

| Dependency | Used by | Notes |
|---|---|---|
| Docker with the OpenMC image | `tests/test_station.py`, station and dose runs | OpenMC 0.16 and YADE run in Docker (`hardware_env/station/run_openmc.sh`, `dem/run_t7_1.sh`); they are not pip-installed |
| Sibling checkouts `../pebble_twin` and `../seismic_toy` | T5.1 and the seismic tasks | read-only, never modified |
| hls4ml 1.3.0 venv | T5.2, TH.3 sweeps | separate venv; see the comment in `requirements.txt`. Their tests read saved outputs only |

Tests that need a missing dependency fail at setup. They do not indicate a code defect.

## Running the tests

The full suite takes about 20 minutes on a laptop. On a clean clone with all dependencies present, the expected result
is that every test passes except these nine acceptance tests of failed tasks (`results/freeze.json`, key
`expected_failing_tests`):

| Test | Recorded negative result |
|---|---|
| `tests/test_R3_2.py::test_ACCEPT_every_row_in_band_or_cited` | R3.2 failed: simulated Table-1 counts do not reconcile with the paper |
| `tests/test_R3_3.py::test_ACCEPT_coverage_in_band_every_pass` | T3.1 failed: per-pass coverage not in band after the refit |
| `tests/test_T2_2.py::test_coverage_in_band[0.70]` | T2.2 failed: training defect suspected |
| `tests/test_T2_2.py::test_coverage_in_band[0.85]` | T2.2 failed |
| `tests/test_T2_2.py::test_coverage_in_band[1.15]` | T2.2 failed |
| `tests/test_T2_2.py::test_coverage_in_band[1.30]` | T2.2 failed |
| `tests/test_T2_2.py::test_nll_better_than_t21_mean` | T2.2 failed: the CNN does not beat the MLP baseline |
| `tests/test_T3_1.py::test_ACCEPT_width_reduction_and_coverage_in_band` | T3.1 failed |
| `tests/test_TH_1a.py::test_benchmark_ratio_in_band` | TH.1a failed at its benchmark gate |

In the recorded freeze run (`results/freeze.json`, `run_20261104`) the suite gave 130 passed, 9 failed and 2 errors.
The 9 failures are exactly the list above. The 2 errors are setup errors in `tests/test_station.py`, caused by an
unresponsive Docker engine, not by the code under test. See [`docs/FREEZE.md`](docs/FREEZE.md).

CI runs `ruff` (informational) and the self-contained traceability tests (`tests/test_orphans.py`), because the full
suite needs ENDF data, Docker with OpenMC and the sibling checkouts.

## 3D views

Every dimension is read from `hardware_env/station/params.yaml` or `dem/bed.py` and tagged with its published source or as assumed. Regenerate with `python tools/render_3d.py` (dependencies in `tools/requirements-viz.txt`).

![Measurement station](docs/_static/img/3d_station_cutaway.png)

*Measurement station, half-section: pebble queue, turntable stop, tungsten collimator through the shared wall, lead chamber and HPGe detector.*

![Rotating three-quarter cutaway of the station.](docs/_static/img/anim_station_orbit.gif)

*Rotating three-quarter cutaway of the station.*

![HPGe crystal](docs/_static/img/3d_detector_closeup.png)

*HPGe crystal, end-cap, lead chamber and collimator exit.*

![The measured pebble at the turntable stop](docs/_static/img/3d_pebble_stop.png)

*The measured pebble at the turntable stop, with the steel in the beam path and the collimator bore.*

![Two-zone fuel pebble as the station and dose models build it (TRISO particles are not modelled).](docs/_static/img/3d_pebble.png)

*Two-zone fuel pebble as the station and dose models build it (TRISO particles are not modelled).*

![Equipment and measurement rooms with the station](docs/_static/img/3d_building.png)

*Equipment and measurement rooms with the station, cabinets and dose tally points (room dimensions assumed).*

![DEM vessel geometry with a schematic pebble packing (not DEM output).](docs/_static/img/3d_pebble_bed.png)

*DEM vessel geometry with a schematic pebble packing (not DEM output).*

## Demos

Runnable Jupyter notebooks in [`demos/`](demos/) use only files committed in this repository (no data download,
no Docker). Each runs on a laptop CPU in under a minute and is saved with its outputs, so they also read as static
pages on GitHub.

| Notebook | What it shows |
|---|---|
| [`01_quickstart_posterior`](demos/01_quickstart_posterior.ipynb) | Burnup inference with 90% intervals from the T2.1 amortised posterior, and its coverage |
| [`02_multipass_update`](demos/02_multipass_update.ipynb) | Combining a pebble's measurements across passes (T3.1 filter and R3.3 refit) |
| [`03_drift_monitoring`](demos/03_drift_monitoring.ipynb) | CUSUM statistic and alarms through a detector-sensitivity step (T6.1) |
| [`04_quantisation`](demos/04_quantisation.ipynb) | Float against fixed-point coverage across hls4ml bit widths, and bit-flip sensitivity |

```bash
pip install -r requirements.txt jupyter --extra-index-url https://download.pytorch.org/whl/cpu
jupyter lab demos/
```

## Documentation

Sphinx documentation lives in `docs/`. Build it locally with:

```bash
pip install -r docs/requirements.txt && sphinx-build -b html docs docs/_build/html
```

Then open `docs/_build/html/index.html`. Key records:

| Document | Contents |
|---|---|
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | what was built, what passed, what failed and why, resume commands |
| [`docs/FREEZE.md`](docs/FREEZE.md) | clean-clone freeze procedure and result |
| [`docs/CLOSEOUT_DESIGN.md`](docs/CLOSEOUT_DESIGN.md) | close-out task designs, fixed before results |
| [`ASSUMPTIONS.md`](ASSUMPTIONS.md) | numbered modelling assumptions and deviations |
| `studies/A` to `studies/D` | evidence packages per study (`claims.md`, `gaps.md`, figures) |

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
| `results/` | cross-task outputs: per-task results JSONs, freeze record, prices, commit map |
| `logs/` | per-task run notes |
| `tools/` | status generation, number-traceability checker (`orphans.py`), data fetch, report builders |
| `tests/` | acceptance and unit tests, one file per task |
| `docs/` | Sphinx sources, handoff, freeze record, design notes, diagnostics |

Root-level records read by the tooling: `STATUS.md` (append-only task log), `CLOSEOUT_STATUS.md` (generated, one row
per task), `ASSUMPTIONS.md` (numbered modelling assumptions and deviations), and `VAST_GO.md` (a cloud-run plan for
deferred tasks). `progress.pdf` is a generated summary.

## Reproducing results

Each task directory contains the script that produced its results JSON. Reports (`REPORT.md`, `progress.pdf`) are
generated from those JSONs and contain no hand-typed numbers:

```bash
python tools/closeout_status.py      # regenerate CLOSEOUT_STATUS.md
python tools/progress_pdf.py         # regenerate progress.pdf (checked with tools/orphans.py)
```

Resume commands for open work (R3.2 follow-up, TH.1a, T1.3b, T3.1, ST.2 FOM) are in
[`docs/HANDOFF.md`](docs/HANDOFF.md#resume-commands-repo-root-unless-stated).

## Conventions

- **Number traceability.** Every number in a document must trace to a committed results JSON. `tools/orphans.py`
  checks this, and `tests/test_orphans.py` runs it in CI.
- **Never loosen tolerances.** Acceptance bands and test tolerances are never loosened after results are seen.
- **Record deviations first.** Deviations from a task design are recorded in `ASSUMPTIONS.md` before the affected run.
- **Generated files are not hand-edited.** `CLOSEOUT_STATUS.md`, `progress.pdf` and `REPORT.md` files come from scripts.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the development setup, the rules for results and the commit style. A
change is ready when the suite gives the same pass and fail set as before, apart from tests the change is meant to fix.
Release history is in [`CHANGELOG.md`](CHANGELOG.md); security reports go through [`SECURITY.md`](SECURITY.md).

## How to cite

If you use this code, please cite it. GitHub's "Cite this repository" button reads [`CITATION.cff`](CITATION.cff); the equivalent BibTeX is:

```bibtex
@software{ratnaswamy_pebble_node_2026,
  author = {Ratnaswamy, Vish},
  title  = {pebble_node},
  year   = {2026},
  url    = {https://github.com/phylas-integrity/pebble_node}
}
```

## License

Licensed under the [Apache License, Version 2.0](LICENSE). Third-party extracts and cited sources remain their authors' material; see [NOTICE](NOTICE).
