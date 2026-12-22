#!/usr/bin/env bash
# stress_data.sh: make the stress scenarios (apex/validation/stress/out) from the raw files bootstrap.sh fetched, and check
# every file against env/stress.sha256. The generator writes its data folder and the time into manifest.json, and the
# manifest's hash is part of every task key, so the folder has the original path and the time is the original one.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"; cd "$ROOT"
OUT=apex/validation/stress/out; RAW="$ROOT/apex/validation/data/raw"; STAMP=2026-12-06T09:29:25Z
ok() { ( cd "$OUT" 2>/dev/null && sha256sum -c --status "$HERE/env/stress.sha256" 2>/dev/null ); }
ok && exit 0
echo "[bootstrap $(date -u +%T)] stress scenarios"
D=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study
mkdir -p "$D/amt_data/cme" "$D/classic_tools"
for s in ES NQ GC CL YM RTY; do [ -e "$D/amt_data/cme/$s" ] || ln -s "$RAW/cme-futures-ohlc/$s" "$D/amt_data/cme/$s"; done
[ -s "$D/classic_tools/btc_1h.csv" ] || "$PY" -I - "$RAW"/bitstamp-btcusd-minute-data/data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz "$D/classic_tools/btc_1h.csv" <<'P'
import sys, pandas as pd
df = pd.read_csv(sys.argv[1], usecols=["timestamp", "open", "high", "low", "close", "volume"])
df["datetime"] = pd.to_datetime(df.timestamp, unit="s")
df = df[df.datetime >= "2016-01-01"].set_index("datetime")
g = df.resample("1h", label="left", closed="left")
h = g.agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
def total(x):                       # compensated sum: the pinned file was made with it, and pandas 3.1 sums in another way
    s = c = 0.0
    for v in x.tolist():
        y = v - c
        t = s + y
        c = t - s - y
        s = t
    return s
h["volume"] = [total(x) for _, x in df.volume.groupby(df.index.floor("1h"))]
h = h.reset_index()
h.to_csv(sys.argv[2], index=False)
P
"$PY" -I apex/validation/stress/make_stress.py --data-root "$D" > /dev/null
sed -i -E "s/\"generated_utc\": \"[^\"]+\"/\"generated_utc\": \"$STAMP\"/" "$OUT/manifest.json"
ok || { ( cd "$OUT" && sha256sum -c "$HERE/env/stress.sha256" 2>/dev/null | grep -v ': OK' | head -5 ) || true; echo "a stress file differs from its pinned sha256" >&2; exit 1; }
