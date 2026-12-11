#!/bin/bash
# usage: run_probe.sh TAG DATAFILE TF SYMBOL T0A T0B [extra harness args...]
# Runs a scratch copy of APEX_ULTIMATE.pine (S9, sha256 302e40e4...) with probe_tpl.pine appended from bar 0, from 250
# and from 1000 (run_pinets.mjs --skip), in parallel. PROBE_DIR is a scratch directory holding that copy as S9.pine;
# outputs go to $PROBE_DIR/runs/${TAG}_s{0,250,1000}.json. Never point it at the repository's .pine.
# T0A / T0B are the open times of chart bars 250 and 1000 (the later runs' first bars), for the probe pool hashes.
S=${PROBE_DIR:?set PROBE_DIR to a scratch directory that holds S9.pine}
HERE=$(cd "$(dirname "$0")" && pwd)
VP=/home/user/m/apex/validation/pine
TAG=$1; DATA=$2; TF=$3; SYM=$4; T0A=$5; T0B=$6; shift 6
mkdir -p $S/runs
sed -e "s/__T0A__/$T0A/" -e "s/__T0B__/$T0B/" $HERE/probe_tpl.pine > $S/runs/probe_$TAG.pine
for sk in 0 250 1000; do
  node $VP/run_pinets.mjs --script $S/S9.pine --append $S/runs/probe_$TAG.pine --data $DATA --tf $TF --symbol $SYM "$@" --skip $sk --out $S/runs/${TAG}_s$sk.json > $S/runs/${TAG}_s$sk.log 2>&1 &
done
wait
tail -n 3 $S/runs/${TAG}_s*.log
