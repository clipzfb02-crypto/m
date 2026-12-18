#!/bin/bash
# usage: run1.sh VARIANT DS SKIP   (DS: ES34 = ES 5m first 3,400 bars; ES = ES 5m full; NQ = NQ 1h full with 5m intrabars)
D=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/t5_check
cd /home/user/m/apex/validation/pine
case $2 in
  ES34) A=(--data ../data/ES_5m.csv.gz --tf 5 --symbol ES --bars 3400) ;;
  ES)   A=(--data ../data/ES_5m.csv.gz --tf 5 --symbol ES) ;;
  NQ)   A=(--data ../data/NQ_1h.csv.gz --tf 60 --symbol NQ --lower ../data/NQ_5m.csv.gz@5) ;;
esac
node run_pinets.mjs --script $D/$1.pine --append $D/probe.pine "${A[@]}" --skip $3 --out $D/runs/$1_$2_s$3.json > $D/runs/$1_$2_s$3.log 2>&1
echo "$1 $2 $3 rc=$? $(head -c 100 $D/runs/$1_$2_s$3.log)"
