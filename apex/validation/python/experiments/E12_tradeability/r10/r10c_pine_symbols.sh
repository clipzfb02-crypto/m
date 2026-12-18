#!/bin/bash
# R10 (2026-12-04): before/after PineTS runs of the M22 sketch on other symbol classes (crypto, FX, a stock whose root is
# CL, a non-CME futures symbol, CME CL) and of the tier-F / stale-event logic on NQ 5m.
# usage: bash r10/r10c_pine_symbols.sh BEFORE.pine WORKDIR
#   BEFORE.pine = the sketch before the 2026-12-04 fixes: git show c096979:apex/validation/python/experiments/E12_tradeability/m22_tradeability_sketch.pine
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd); PINE=$(cd "$HERE/../../../pine" && pwd); DATA=$(cd "$HERE/../../../data" && pwd)
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
B=$1; W=$2; mkdir -p "$W"; A=$HERE/m22_tradeability_sketch.pine; DB=$HERE/r10/r10c_dbg_before.pine; DA=$HERE/r10/r10c_dbg_after.pine
cd "$PINE"
r() { nice -n 10 node run_pinets.mjs "$@" 2>&1 | grep -E "^OK|ERROR|WARN" | head -3; }
echo "## BTC 1h Auto (before / after)"
r --script "$B" --data "$DATA/BTC_1h.csv.gz" --tf 60 --symbol BTC --bars 1500 --append "$DB" --out "$W/btc_before.json"
r --script "$A" --data "$DATA/BTC_1h.csv.gz" --tf 60 --symbol BTC --bars 1500 --append "$DA" --out "$W/btc_after.json"
echo "## EURUSD 1h Manual (before / after)"
r --script "$B" --data "$DATA/EURUSD_1H_1h.csv.gz" --tf 60 --symbol EURUSD --bars 1500 --inputs '{"Cost source":"Manual"}' --append "$DB" --out "$W/fx_before.json"
r --script "$A" --data "$DATA/EURUSD_1H_1h.csv.gz" --tf 60 --symbol EURUSD --bars 1500 --inputs '{"Cost source":"Manual"}' --append "$DA" --out "$W/fx_after.json"
echo "## stock with root CL (CL 1h prices) Auto (before / after), Manual (after)"
r --script "$B" --data "$DATA/CL_1h.csv.gz" --tf 60 --symbol-info "$HERE/r10/r10c_sym_stock_cl.json" --bars 1500 --append "$DB" --out "$W/stock_before.json"
r --script "$A" --data "$DATA/CL_1h.csv.gz" --tf 60 --symbol-info "$HERE/r10/r10c_sym_stock_cl.json" --bars 1500 --append "$DA" --out "$W/stock_after.json"
r --script "$A" --data "$DATA/CL_1h.csv.gz" --tf 60 --symbol-info "$HERE/r10/r10c_sym_stock_cl.json" --bars 1500 --inputs '{"Cost source":"Manual"}' --append "$DA" --out "$W/stockman_after.json"
echo "## EUREX futures (ES 1h prices) Manual (before / after)"
r --script "$B" --data "$DATA/ES_1h.csv.gz" --tf 60 --symbol-info "$HERE/r10/r10c_sym_eurex.json" --bars 1500 --inputs '{"Cost source":"Manual"}' --append "$DB" --out "$W/eurex_before.json"
r --script "$A" --data "$DATA/ES_1h.csv.gz" --tf 60 --symbol-info "$HERE/r10/r10c_sym_eurex.json" --bars 1500 --inputs '{"Cost source":"Manual"}' --append "$DA" --out "$W/eurex_after.json"
echo "## CL futures NYMEX 1h Auto (after; CME rules must still apply)"
r --script "$A" --data "$DATA/CL_1h.csv.gz" --tf 60 --symbol CL --bars 1500 --append "$DA" --out "$W/clfut_after.json"
echo "## NQ 5m: tier F event and a stale list (after); a future event (after)"
r --script "$A" --data "$DATA/NQ_5m.csv.gz" --tf 5 --symbol NQ --inputs '{"evText":"2026-01-28 14:00 F\n2026-02-05 08:30 B"}' --append "$DA" --out "$W/nq_F_after.json"
r --script "$A" --data "$DATA/NQ_5m.csv.gz" --tf 5 --symbol NQ --bars 500 --inputs '{"evText":"2099-01-02 08:30 B"}' --append "$DA" --out "$W/nq_future_after.json"
echo "## summary"
cd "$W" && PYTHONWARNINGS=ignore "$SP/venv_E12_tradeability/bin/python" -I "$HERE/r10/r10c_pine_summ.py" btc_before.json btc_after.json fx_before.json fx_after.json \
  stock_before.json stock_after.json stockman_after.json eurex_before.json eurex_after.json clfut_after.json
PYTHONWARNINGS=ignore "$SP/venv_E12_tradeability/bin/python" -I "$HERE/r10/r10c_pine_summ.py" --events nq_F_after.json nq_future_after.json
