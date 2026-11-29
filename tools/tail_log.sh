#!/usr/bin/env bash
# Cheap poll for detached jobs: last 20 lines of a log, nothing else.   tools/tail_log.sh logs/T7.1/yade.log
tail -n 20 "$1"
