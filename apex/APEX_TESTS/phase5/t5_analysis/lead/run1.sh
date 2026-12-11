#!/bin/bash
# usage: run1.sh VARIANT SKIP   (scratch copies only)
D=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/t5_lead
cd /home/user/m/apex/validation/pine
node run_pinets.mjs --script $D/$1.pine --append $D/probe.pine --data ../data/ES_5m.csv.gz --tf 5 --symbol ES --bars 3400 --skip $2 --out $D/runs/$1_s$2.json > $D/runs/$1_s$2.log 2>&1
echo "$1 $2 rc=$? $(head -c 120 $D/runs/$1_s$2.log)"
