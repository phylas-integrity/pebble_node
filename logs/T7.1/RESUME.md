# T7.1 RESUME (blocked: Docker engine HTTP 500 / wedged; user must restart Docker Desktop)

Done without YADE: dem/bed.py (copy with BED_REINSERT=central + progress CSV), dem/run_t7_1.sh, dem/baseline_projection.py (RTD baseline + projections; writes results/T7.1.json and dem/timing.md from dem/timing.template.md), tests/test_T7_1.py, reinsertion citation.

Not done: the 10k run. results/T7.1.json currently has acceptance.passed=false, blocked="docker engine HTTP 500".

## Next, once `docker ps` answers
1. `cd <repo root> && docker ps` (confirm healthy, image pebble-yade:1 present)
2. Quick syntax check of the copy (optional): short run with `BED_N=300 BED_PASSES=1 BED_WALL_CAP_S=300 BED_REINSERT=central`, same flags as dem/run_t7_1.sh, container name pn-t7_1 only.
3. `bash dem/run_t7_1.sh`  (container pn-t7_1, detached; wall cap 7200 s; output dem/out/bed_mu0.4_s1_N10000_T71.{log,h5}, progress_*.csv, stdout_T71.txt)
4. Wait: `docker wait pn-t7_1` with Bash run_in_background; poll `tools/tail_log.sh dem/out/bed_mu0.4_s1_N10000_T71.log`. Check `docker stats --no-stream pn-t7_1` once for RAM.
5. Then: compute from progress CSV/h5: settle wall/sim time, wall per flow sim s, wall per pass (frac_ge1/ge3), stopping rule (jammed?), per-pass transit quantiles vs baseline in results/T7.1.json (KS via scipy.stats.ks_2samp, passes>=2 vs mu 0.4 baseline), PNG to dem/figs/. Fold into dem/baseline_projection.py, set measured_10k and acceptance, regenerate timing.md (edit template: replace the STATUS paragraph), re-run tests/test_T7_1.py and tools/orphans.
6. Write logs/T7.1/summary.md. Only stop/remove container pn-t7_1.
