# Changelog

All notable changes to pebble_node are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Before 1.0, minor versions may change interfaces.

## [Unreleased]

### Added

- `SECURITY.md`, this changelog and a social-preview image (`tools/make_social_preview.py`).
- Build metadata in `pyproject.toml` so a wheel and sdist can be built with `python -m build`.

## [0.1.0] - 2026-12-01

First public release of the toy-scale burnup measurement chain: depletion inventory, detector response, spectrum
generation, amortised posteriors, calibration, fixed-point hardware sweeps, CUSUM drift monitoring, DEM timing, the
station geometry and OpenMC model, and the seismic transfer domain. Failed tasks are kept as recorded negative
results; see `CLOSEOUT_STATUS.md` for the per-task state at this release.

### Added

- Sphinx documentation book with theory chapters, rendered demo notebooks and 3D station renders.
- Apache-2.0 licence, `NOTICE`, `CITATION.cff`, `CONTRIBUTING.md`.
- CI, docs and demos workflows; GitHub Pages deployment.
