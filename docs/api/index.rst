API reference
=============

The task directories are plain directories of scripts, imported by dotted path from the repository root (for
example ``python -m posterior.r3_3.refit``). Many scripts run their whole computation, or write a report, as soon as
they are imported. Only modules that import without running a computation or writing a file are documented here;
the rest are described in :doc:`../architecture`. Third-party packages are mocked during the documentation build,
so values computed from them at import time are not shown.

Not documented here: ``calibration/``, ``dem/``, ``seismic/`` and ``studies/``, whose modules are scripts that
run at import time (or, for ``dem/bed.py``, run inside YADE).

.. toctree::
   :maxdepth: 1

   measurement
   posterior
   hardware
   hardware_env
   monitoring
   tools
