Getting started
===============

Requirements
------------

Python 3.13 (3.11 or newer should work). The pinned runtime packages are in ``requirements.txt``. PyTorch is
installed as a CPU wheel, which needs the PyTorch extra index.

Install
-------

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate            # Windows: .venv\Scripts\activate
   pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu

Some tests check that a design file was registered before its results by comparing file modification times. A
fresh clone sets every modification time to checkout time, so restore the recorded times from
``tools/mtime_manifest.json`` first:

.. code-block:: bash

   python tools/mtimes.py restore

Nuclear data (ENDF/B-VIII.0)
----------------------------

The inventory and spectrum code reads the ENDF/B-VIII.0 decay, fission-yield and neutron sub-libraries from NNDC.
They are not committed. ``tools/fetch_endf.sh`` downloads the three zip files, verifies each against a pinned
SHA-256 and unpacks them to ``$T11_ENDF_DIR/x``. A zip that is already present with the right hash is not
downloaded again.

.. code-block:: bash

   T11_ENDF_DIR=logs/T1.1/dl bash tools/fetch_endf.sh

The code reads the environment variable ``T11_ENDF_DIR`` and defaults to ``logs/T1.1/dl``. The pinned hashes are
listed in the script and in :doc:`FREEZE`.

Optional external dependencies
------------------------------

Docker with the OpenMC image
   OpenMC and YADE are not pip-installed. They run in Docker containers (``hardware_env/station/run_openmc.sh``,
   ``hardware_env/th1a/run_openmc_th1a.sh``, ``dem/run_t7_1.sh``). ``tests/test_station.py`` and the station and
   dose runs need a Docker engine that answers ``docker ps``.

Sibling checkouts ``../pebble_twin`` and ``../seismic_toy``
   Used read-only and never modified. T4.1, T5.1 and T5.2 read the pebble_twin feature files and v2 MLP, T7.1
   starts from a copy of its YADE bed script, and the seismic parts of T4.1, TD.1 and TD.6 read seismic_toy.

hls4ml (separate environment)
   The T5.2, TH.3 and TD.6 hls4ml sweeps ran in a separate virtual environment with hls4ml, Keras, TensorFlow and
   rule4ml (versions in the comment at the end of ``requirements.txt``). Their tests read the saved outputs only.

Tests that need a missing dependency fail at setup. They do not indicate a code defect.

Running the tests
-----------------

.. code-block:: bash

   python -m pytest tests -p no:cacheprovider

The full suite takes about 20 minutes on a laptop. On a clean clone with all dependencies present, the expected
result is that every test passes except the nine acceptance tests of tasks recorded as failed. They are listed in
``results/freeze.json`` under the key ``expected_failing_tests``:

- ``tests/test_R3_2.py::test_ACCEPT_every_row_in_band_or_cited``
- ``tests/test_R3_3.py::test_ACCEPT_coverage_in_band_every_pass``
- ``tests/test_T2_2.py::test_coverage_in_band[0.70]``
- ``tests/test_T2_2.py::test_coverage_in_band[0.85]``
- ``tests/test_T2_2.py::test_coverage_in_band[1.15]``
- ``tests/test_T2_2.py::test_coverage_in_band[1.30]``
- ``tests/test_T2_2.py::test_nll_better_than_t21_mean``
- ``tests/test_T3_1.py::test_ACCEPT_width_reduction_and_coverage_in_band``
- ``tests/test_TH_1a.py::test_benchmark_ratio_in_band``

These failures are kept on purpose: a failed task is a recorded negative result, and its acceptance test stays
failing so the record cannot silently change. The analysis of each failure is in :doc:`HANDOFF`.

The continuous-integration workflow (``.github/workflows/ci.yml``) runs only the self-contained traceability test
``tests/test_orphans.py``, because the full suite needs the ENDF data, Docker and the sibling checkouts.

Building this documentation
---------------------------

.. code-block:: bash

   pip install -r docs/requirements.txt
   sphinx-build -W --keep-going -b html docs docs/_build/html

The documentation build needs only ``docs/requirements.txt``. Every third-party package the code imports is mocked
in ``docs/conf.py``.
