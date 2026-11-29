# T7.1 summary

- Ran: container pn-t7_1, `yade -j 4`, N 10000, mu 0.4, chute radius 0.06 m (4 diameters), central reinsertion, 6 passes requested. No smoke run. Started 2026-11-02 18:54 UTC, ran 12793 s elapsed (10336 s active wall by the run's counters).
- Caps: the conductor lifted the wall and sim caps at about 4667 s wall (caps_lifted_at_wall_s); the 2 h toy limit was overridden by the user.
- Result: JAMMED after 10289 exits (about 1.03 passes mean; 96.0 % of pebbles finished pass 1, 685 finished 2, 396 none). Last exit at 8399 s wall (105.9 flow s). Passes 3 to 6 never reached.
- Timing: settle 76.7 s wall (1.62 s sim); 97.4 wall s per flow s; 10046 s wall per pass-equivalent (includes the jammed tail, so slightly high). Projections for 6 passes (-j 4, assuming no jam): 10k 16.7 h; 20k 38.5 h (a=1.2) or 67.0 h (a=2); 50k 115.5 h or 418.6 h.
- RTD vs 3500 baseline (mu 0.4): pass 1 median 44.8 s vs 5.0 s, KS D 0.85; pass 2 (685 pebbles, biased fast) median 86.8 s vs 9.5 s, KS D 1.0.
- RAM: single docker stats sample 138.8 MiB (early, peak not recorded).
- Vast: 32 vCPU / 64 GB host, 8 jobs at -j 4 or 16 at -j 2; a wider chute or fewer passes is needed since the 4-diameter chute jams.
- Acceptance: passed (measured run, 20k/50k projections, instance recommended); the 6-pass goal itself was not met. Tests: tests/test_T7_1.py 5 passed. Files: dem/timing.md, results/T7.1.json, dem/figs/T7_1_rtd_10k_vs_baseline.png.
