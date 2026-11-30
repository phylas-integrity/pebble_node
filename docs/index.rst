pebble_node
===========

**On-line burnup inference for pebble-bed reactor fuel: from fission-product inventory to calibrated posteriors on
fixed-point hardware, at toy scale.**

pebble_node is a toy-scale, end-to-end simulation chain for measuring the burnup of fuel pebbles in a pebble-bed
reactor. A pebble leaving the core passes a gamma station. The chain predicts its fission-product inventory,
simulates the detector spectrum, and infers burnup with calibrated uncertainty fast enough to run on FPGA-class
hardware. A second domain (seismic) reuses the same amortised-inference and monitoring machinery.

.. figure:: _static/img/pipeline.svg
   :alt: pebble_node pipeline: depletion inventory, detector response, spectrum generation, amortised posterior,
         calibration, fixed-point deployment, drift monitoring
   :width: 100%

   The measurement chain, stage by stage. Each stage is a task (T1.1, T1.2, ...) with its own acceptance test in
   ``tests/`` and a results JSON. See :doc:`architecture`.

.. note::

   Everything here runs at toy scale on a laptop. Results are research evidence, not plant-qualified numbers.

What is in this documentation
-----------------------------

:doc:`getting_started`
   Installation, nuclear data, optional dependencies (Docker with OpenMC, sibling checkouts) and the expected test
   result.

:doc:`architecture`
   The chain stage by stage: what each package does and how results JSONs flow from one stage to the next.

:doc:`tasks`
   One section per task area with its recorded outcome, copied from ``CLOSEOUT_STATUS.md``.

:doc:`results`
   Task status overview and result figures.

:doc:`conventions`
   Number traceability, fixed acceptance bands, the assumptions log and generated reports.

:doc:`records`
   The project records kept in ``docs/``: handoff, freeze record, close-out design, daily log and the T1.3
   diagnostic.

:doc:`api/index`
   Reference for the modules that can be imported without running a computation.

.. toctree::
   :maxdepth: 2
   :caption: Guide
   :hidden:

   getting_started
   architecture
   tasks
   results
   gallery
   conventions

.. toctree::
   :maxdepth: 1
   :caption: Records
   :hidden:

   records

.. toctree::
   :maxdepth: 2
   :caption: Reference
   :hidden:

   api/index
