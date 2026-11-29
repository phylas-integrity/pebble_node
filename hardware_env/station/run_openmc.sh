#!/bin/bash
# usage: run_openmc.sh <name> <command...>   (runs inside openmc docker; station dir mounted at /station, C:\pn_data at /data)
# OMP_NUM_THREADS=2 ; container names pn-st2*
NAME=$1; shift
STATION=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)
MSYS_NO_PATHCONV=1 docker run --rm --name "pn-st2_$NAME" -e OMP_NUM_THREADS=2 -e PYTHONPATH=/data/pylib \
  -e OPENMC_CROSS_SECTIONS=/data/photon_lib/cross_sections.xml -v "$STATION:/station" -v "C:\pn_data:/data" -w /station \
  openmc/openmc:latest bash -lc "$*"
