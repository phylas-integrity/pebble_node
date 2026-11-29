#!/usr/bin/env bash
# T7.1: one 10k-pebble, 6-pass, 4-diameter-chute run (detached container pn-t7_1). Run from the repo root.
HERE="$(cd dem && pwd -W 2>/dev/null || (cd dem && pwd))"
MSYS_NO_PATHCONV=1 docker run -d --name pn-t7_1 -e OMP_WAIT_POLICY=PASSIVE \
  -e BED_N=10000 -e BED_PASSES=6 -e BED_MU=0.4 -e BED_SEED=1 -e BED_R_CHUTE=0.06 \
  -e BED_WALL_CAP_S=7200 -e BED_REINSERT=central -e BED_R_LOAD=0.06 -e BED_OUTDIR=out -e BED_TAGX=_T71 \
  -v "$HERE:/work" -w /work pebble-yade:1 bash -c "yade -j 4 -x bed.py > out/stdout_T71.txt 2>&1"
