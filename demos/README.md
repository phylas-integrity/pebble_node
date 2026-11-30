# Demos

Four short Jupyter notebooks that walk through the measurement chain using only files committed in this repository.
They need no ENDF data, no Docker and no sibling checkouts, and each runs on a laptop CPU in well under two minutes.
The notebooks are committed with their outputs, so they can also be read on GitHub without running anything.

| Notebook | What it shows | Committed inputs |
|---|---|---|
| [`01_quickstart_posterior.ipynb`](01_quickstart_posterior.ipynb) | Load the T2.1 amortised posterior, infer burnup with 90% conformal intervals for held-out pebbles, plot predicted against true, report coverage, cross-check `results/T2.1.json` | `posterior/t2_1_model_v2.pt`, `posterior/t2_1_fit_v2.json`, `measurement/spectra_toy.h5`, `posterior/split.json`, `posterior/t2_1_preds_v2/` |
| [`02_multipass_update.ipynb`](02_multipass_update.ipynb) | Re-run the T3.1 sequential filter and the R3.3 correlated-error refit from per-pass posteriors; interval width and coverage per pass; why combining passes gains little at toy counting statistics | `posterior/t3_1/t3_1_preds.npz`, `posterior/r3_3/results_R3_3.json` |
| [`03_drift_monitoring.ipynb`](03_drift_monitoring.ipynb) | Build the T6.1 stream model, run the CUSUM on in-control and stepped-sensitivity streams, plot the statistic and alarms, re-estimate detection rates | `measurement/spectra_toy.h5`, `posterior/split.json`, `results/T6.1.json` |
| [`04_quantisation.ipynb`](04_quantisation.ipynb) | Float against `ap_fixed` coverage from the committed hls4ml sweep, the bit-exact NumPy emulator re-run, and replayed bit-flip fault sets | `hardware/t5_2/`, `hardware/th3/`, `results/T5.2.json` |

## How to run

From the repository root:

```bash
pip install -r requirements.txt jupyter --extra-index-url https://download.pytorch.org/whl/cpu
jupyter lab demos/
```

The PyTorch CPU index is needed because `requirements.txt` pins a CPU wheel (`torch==2.6.0+cpu`). Open a notebook and
run all cells. Each notebook imports the repository packages through `demos/_helpers.py`, which puts the repository
root on `sys.path`, so start Jupyter from the repository root or from `demos/`.

To execute all notebooks headless, as CI does:

```bash
pip install -r requirements.txt jupyter nbconvert ipykernel --extra-index-url https://download.pytorch.org/whl/cpu
jupyter nbconvert --to notebook --execute --inplace demos/*.ipynb
```

## Notes

- All numbers are toy scale. The absolute spectrum counts are not reconciled with published data (R3.2 failed), so
  the demos illustrate the methods, not plant performance.
- Notebook 01 draws its own check-source readings with a fixed seed, so its coverage differs slightly from the formal
  T2.1 evaluation; the last section reproduces the recorded values exactly from the committed predictions.
- Notebook 03 uses 2,000 simulated streams instead of the 20,000 of T6.1, so its detection rates agree with
  `results/T6.1.json` within sampling error, not digit for digit.
- Notebook 04 reads hls4ml outputs from disk; hls4ml itself is not installed.
