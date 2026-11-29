#!/bin/bash
# usage: run_openmc_th1a.sh <name> <command...>  ; hardware_env mounted at /he ; containers pn-th1a_*
NAME=$1; shift
HE=$(cd "$(dirname "$0")/.." && pwd -W 2>/dev/null || pwd)
MSYS_NO_PATHCONV=1 docker run --rm --name "pn-th1a_$NAME" -e OMP_NUM_THREADS=2 -e PYTHONPATH=/data/pylib \
  -e OPENMC_CROSS_SECTIONS=/data/photon_lib/cross_sections.xml -v "$HE:/he" -v "C:\pn_data:/data" -w /he/th1a \
  openmc/openmc:latest bash -lc "$*"
