Architecture
============

The chain follows one pebble from the core to a burnup decision. Each stage is one or more tasks. A task is a
directory of scripts that writes a results JSON, plus an acceptance test in ``tests/`` that reads that JSON. Later
stages read the files earlier stages wrote; nothing is passed in memory between tasks.

.. figure:: _static/img/pipeline.svg
   :alt: pebble_node pipeline diagram
   :width: 100%

   Stages of the measurement chain and the second (seismic) domain.

Stage by stage
--------------

.. list-table::
   :header-rows: 1
   :widths: 6 10 34 22

   * - Stage
     - Tasks
     - What it does
     - Code
   * - 1. Inventory
     - T1.1
     - One-group point-depletion model of an HTR-PM-like pebble, built from ENDF/B-VIII.0 decay, fission-yield and
       neutron data: fission-product activity versus burnup and cooling time.
     - ``measurement/build_xs.py``, ``measurement/inventory.py``, ``measurement/analyze.py``,
       ``measurement/endf_min.py``
   * - 2. Detector response
     - T1.2
     - NaI(Tl) and coaxial HPGe response (efficiency, resolution, Compton continuum, dead time) on a 256-bin,
       0 to 2 MeV grid.
     - ``measurement/response.py``
   * - 3. Spectra and peaks
     - T1.3, T1.3b, R3.2
     - Spectrum generator (Poisson counting noise, ambient background, dead time, short-lived fission products) and a
       net-photopeak estimator. R3.2 compares simulated counts with Nabielek Table 1.
     - ``measurement/gen_spectra.py``, ``measurement/short_lived.py``, ``measurement/peaks.py``,
       ``measurement/diag_nabielek.py``, ``measurement/r3_2/``
   * - 4. Amortised posterior
     - T2.1, T2.2, R3.1
     - Neural posterior over burnup: an MLP on sensitivity-corrected peak features (T2.1) and a 1D CNN on the full
       HPGe spectrum (T2.2; hybrid variant in R3.1).
     - ``posterior/make_split.py``, ``posterior/testsets.py``, ``posterior/t2_1_*.py``, ``posterior/t2_2/``,
       ``posterior/r3_1/``
   * - 5. Multi-pass update
     - T3.1, R3.3
     - Sequential Gaussian filter that combines a pebble's measurements across passes; R3.3 estimates the between-pass
       residual correlation and refits with an equicorrelated error model.
     - ``posterior/t3_1/``, ``posterior/r3_3/``
   * - 6. Calibration and shift
     - T4.1, T4.2
     - Clustered split conformal calibration (pebble and seismic models) and coverage under detector-sensitivity
       shift, with and without the sensitivity input.
     - ``calibration/run_T4_1.py``, ``calibration/t4_2/``
   * - 7. Fixed-point deployment
     - T5.1, T5.2, TH.3
     - int8 post-training quantisation and quantisation-aware training (T5.1), hls4ml ``ap_fixed`` width and
       rounding sweeps in C simulation (T5.2), and stored-bit fault injection on a bit-exact emulator (TH.3).
     - ``hardware/t5_1/``, ``hardware/t5_2/``, ``hardware/th3/``
   * - 8. Drift monitoring
     - T6.1, T6.2
     - CUSUM detection of a detector-sensitivity step from the measurement stream: on Cs-137 per pass (T6.1) and on
       the Cs-134/Cs-137 peak-count ratio (T6.2).
     - ``monitoring/t6_1/``, ``monitoring/t6_2/``
   * - 9. Pebble flow
     - T7.1
     - Discrete-element (YADE) recirculating bed: wall time per pass, residence-time distribution and projections to
       larger beds.
     - ``dem/bed.py``, ``dem/baseline_projection.py``
   * - 10. Station and dose
     - ST.1, ST.2, TH.1a
     - Sourced station geometry (``params.yaml``) with a drawing and an OpenMC CSG model, line-of-sight and
       weight-window studies, and the ORNL dose benchmark.
     - ``hardware_env/station/``, ``hardware_env/th1a/``
   * - 11. Second domain
     - TD.1, TD.6
     - The same calibration and fixed-point analysis applied to a seismic building-damage MLP.
     - ``seismic/td1/``, ``seismic/td6/``

Packages
--------

``measurement/``
   Stages 1 to 3. ``endf_min.py`` is a minimal ENDF-6 reader. ``build_xs.py`` collapses ENDF cross sections to
   one-group integrals (``measurement/data/xs_collapse.json``). ``inventory.py`` solves the depletion model and gives
   ``activity(burnup, cooling_h, isotope)`` in Bq per gHM. ``response.py`` gives the detector response matrix and
   geometry. ``gen_spectra.py`` combines both into Poisson spectra and writes ``measurement/spectra_toy.h5``, the
   shared input of stages 4, 5, 6 and 8. ``peaks.py`` estimates net photopeak counts. ``r3_2/`` and
   ``inventory_evidence/`` hold the Nabielek reconciliation and the evidence behind its failure.

``posterior/``
   Stages 4 and 5. ``make_split.py`` writes the shared train/cal/test split clustered by pebble
   (``posterior/split.json``). ``testsets.py`` builds the fixed-sensitivity test sets. T2.1 (MLP, two attempts:
   ``t2_1_train.py`` and ``t2_1_train_v2.py``), T2.2 (three attempts in ``t2_2/``) and the R3.1 hybrid each train
   and evaluate once. ``t3_1/seq.py`` holds the pure filter functions; ``r3_3/`` the correlation diagnosis and refit.

``calibration/``
   Stage 6. T4.1 works on stored models and outputs only; T4.2 trains a comparison model without the sensitivity
   input and evaluates both on shifted test sets.

``hardware/``
   Stage 7. ``t5_1/`` quantises the pebble_twin v2 MLP with ``torch.ao``. ``t5_2/`` exports weights and held-out
   inputs and sweeps hls4ml fixed-point types. ``th3/`` emulates the chosen ``ap_fixed<12,4,RND,SAT>`` network
   bit-exactly in NumPy and injects stored-bit faults.

``monitoring/``
   Stage 8. Simulates a measurement stream from the toy spectra, injects sensitivity steps, and reports the
   true-positive rate at a fixed false-positive rate per day for each cadence and throughput.

``dem/``
   Stage 9. ``bed.py`` is a copy of the pebble_twin YADE script (run inside the YADE container through
   ``dem/run_t7_1.sh``); ``baseline_projection.py`` projects wall time to 10k, 20k and 50k pebbles.

``hardware_env/``
   Stage 10. ``station/station_params.py`` loads ``params.yaml`` (every value tagged with its source or
   ``ASSUMED``); ``station_drawing.py`` and ``openmc_station.py`` build the drawing and the OpenMC model from it.
   ``th1a/`` builds the gamma source term from the inventory and runs the ORNL dose benchmark in OpenMC.

``seismic/``
   Stage 11. ``td1/`` diagnoses the seismic model's over-coverage; ``td6/`` repeats the hls4ml sweep on the seismic
   MLP.

``studies/``
   Evidence packages for studies A to D. Each has ``claims.md`` (claim, supporting JSON fields, checking test,
   status) and ``gaps.md``. Study A also has figures and a draft paper.

``tools/``
   Record keeping: ``status.py`` (append to ``STATUS.md``), ``closeout_status.py`` (generate
   ``CLOSEOUT_STATUS.md``), ``orphans.py`` (number traceability), ``progress_pdf.py`` (``progress.pdf``),
   ``vast_go.py`` (cloud-run pricing), ``mtimes.py`` (file-time manifest), ``fetch_endf.sh`` (nuclear data) and
   ``make_figures.py`` (the figures in this documentation).

Data flow between results files
-------------------------------

Every arrow below is a file on disk. Results JSONs under ``results/`` are the task-level records; files next to the
code are intermediate outputs or the records of later (Round 3 and close-out) tasks.

.. code-block:: text

   ENDF/B-VIII.0 zips (tools/fetch_endf.sh)
     -> measurement/build_xs.py      -> measurement/data/xs_collapse.json
     -> measurement/inventory.py     -> measurement/inventory.csv
     -> measurement/analyze.py       -> results/T1.1.json
   measurement/response.py           -> measurement/response.npz, results/T1.2.json
   inventory + response
     -> measurement/gen_spectra.py   -> measurement/spectra_toy.h5, results/T1.3.json
     -> measurement/diag_nabielek.py -> measurement/diag_nabielek.json             (T1.3b)
     -> measurement/r3_2/            -> measurement/r3_2/results_R3_2.json        (R3.2)

   spectra_toy.h5
     -> posterior/make_split.py      -> posterior/split.json
     -> posterior/testsets.py        -> posterior/testsets/
     -> posterior/t2_1_*_v2.py       -> posterior/t2_1_fit_v2.json, results/T2.1.json
     -> posterior/t2_2/              -> results/T2.2.json        (compared with T2.1.json)
     -> posterior/r3_1/              -> posterior/r3_1/results_R3_1.json
     -> posterior/t3_1/              -> posterior/t3_1/t3_1_preds.npz, results/T3.1.json
          -> posterior/r3_3/         -> diagnosis.json, results_R3_3.json, completion_F6.json
     -> calibration/t4_2/            -> results/T4.2.json        (uses the T2.1 fit)
     -> monitoring/t6_1/sim.py       -> results/T6.1.json
     -> monitoring/t6_2/sim.py       -> monitoring/t6_2/results_T6_2.json

   ../pebble_twin, ../seismic_toy (read-only)
     -> calibration/run_T4_1.py      -> results/T4.1.json
     -> hardware/t5_1/               -> results/T5.1.json
     -> hardware/t5_2/               -> weights.npz, heldout_inputs.npz, results/T5.2.json
          -> hardware/th3/           -> hardware/th3/results_TH_3.json
     -> seismic/td1/, seismic/td6/   -> seismic/td1/results_TD_1.json, seismic/td6/results_TD_6.json
     -> dem/ (YADE container)        -> results/T7.1.json

   hardware_env/station/params.yaml
     -> station_drawing.py, openmc_station.py (OpenMC container)
     -> hardware_env/station/xml/station/smoke_flux.json, a2_ratio.json, fom_compare.json (ST.1, ST.2, R3.6)
   inventory -> hardware_env/th1a/   -> hardware_env/th1a/results_TH_1a.json      (TH.1a)

   all results JSONs
     -> tools/closeout_status.py     -> CLOSEOUT_STATUS.md
     -> tools/progress_pdf.py        -> progress.pdf
     -> tools/make_figures.py        -> docs/_static/img/*.png
     -> tests/                       (acceptance tests read the JSONs)

Every spectrum-derived JSON carries a ``spectrum_model`` field. After R3.2 failed it is ``"unreconciled"``: the
absolute counts are not reconciled with the published Nabielek Table 1, so downstream claims are about relative
quantities only (see :doc:`tasks`).
