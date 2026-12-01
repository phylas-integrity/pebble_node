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

How this book is organised
--------------------------

**Getting started.** :doc:`getting_started` covers installation, nuclear data, optional dependencies (Docker with
OpenMC, sibling checkouts) and the expected test result.

**Theory.** :doc:`theory/index` develops the mathematics behind each stage of the chain, one chapter per stage:
inventory and decay, gamma detection and counting statistics, amortised inference, the multi-pass update,
calibration, fixed-point arithmetic, drift monitoring and the seismic transfer. Symbols shared between chapters are
collected in :doc:`theory/notation`.

**Results.** :doc:`architecture` walks through the chain stage by stage and shows how results JSONs flow from one
stage to the next; :doc:`tasks` gives one section per task area with its recorded outcome; :doc:`results` shows the
task status overview and the result figures; :doc:`gallery` shows the station renders.

**Demos.** :doc:`demos/index` renders the four committed notebooks in ``demos/`` with their saved outputs.

**Reference.** :doc:`conventions` (number traceability, fixed acceptance bands, the assumptions log, generated
reports), :doc:`api/index` (modules that can be imported without running a computation) and :doc:`records` (handoff,
freeze record, close-out design, daily log and the T1.3 diagnostic).

.. toctree::
   :maxdepth: 1
   :caption: Getting started
   :hidden:

   getting_started

.. toctree::
   :maxdepth: 1
   :caption: Theory
   :hidden:

   theory/index

.. toctree::
   :maxdepth: 2
   :numbered:
   :hidden:

   theory/01_inventory
   theory/02_detector
   theory/03_inference
   theory/04_multipass
   theory/05_calibration
   theory/06_fixed_point
   theory/07_monitoring
   theory/08_seismic

.. toctree::
   :maxdepth: 1
   :hidden:

   theory/notation
   theory/references

.. toctree::
   :maxdepth: 2
   :caption: Results
   :hidden:

   architecture
   tasks
   results
   gallery

.. toctree::
   :maxdepth: 1
   :caption: Demos
   :hidden:

   demos/index

.. toctree::
   :maxdepth: 2
   :caption: Reference
   :hidden:

   conventions
   api/index
   records
