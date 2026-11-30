measurement
===========

Stages 1 to 3: ENDF reading, cross-section collapse, depletion inventory and the short-lived fission products. ``response.py``, ``gen_spectra.py`` and ``peaks.py`` compute NumPy constants at import time and are described in :doc:`../architecture` instead.

.. autosummary::

   measurement.endf_min
   measurement.build_xs
   measurement.inventory
   measurement.analyze
   measurement.short_lived

measurement.endf_min
--------------------

.. automodule:: measurement.endf_min

measurement.build_xs
--------------------

.. automodule:: measurement.build_xs

measurement.inventory
---------------------

.. automodule:: measurement.inventory

measurement.analyze
-------------------

.. automodule:: measurement.analyze

measurement.short_lived
-----------------------

.. automodule:: measurement.short_lived

