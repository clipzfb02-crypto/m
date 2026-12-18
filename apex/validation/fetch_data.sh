#!/usr/bin/env bash
# APEX data lab: reproduces every raw download used by apex/validation/python/apexdata.py.
#
# Usage:   bash apex/validation/fetch_data.sh [--build]
# Env:     APEX_RAW      raw download dir        (default: apex/validation/data/raw)
#          APEX_PY       python with pandas/numpy (default: the scratchpad venv, else python3)
#          APEX_STUDY    study cache to copy study-only files from (default: the session scratchpad brief/study)
#          FETCH_TICKS=1 also fetch the 1-second ("tick") files of the CME repo (~680 MB; off by default)
#          FLOAT_REFS=1  fetch the current branch heads instead of the pinned commits (not reproducible)
#
# Everything lands under apex/validation/data/, which is git-ignored. Never commit data.
# Every source is a public git repository on github.com, fetched as a blob-less sparse checkout at a
# pinned commit, so the bytes are reproducible. Hosts that the session proxy blocked on 2026-11-29
# (cdn.cboe.com, data.binance.vision, stooq.com, api.github.com) are NOT used; the few study files that
# came from them are copied from the study cache instead and are marked "study_cache" in data_catalog.json.
# Licences: see apex/research/DATA_CATALOG.md section 3. Several sources have NO data licence: research
# use only, no redistribution.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAW="${APEX_RAW:-$HERE/data/raw}"
SP_DEFAULT="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
STUDY="${APEX_STUDY:-$SP_DEFAULT/brief/study}"
if [ -z "${APEX_PY:-}" ]; then
  if [ -x "$SP_DEFAULT/apexvenv/bin/python" ]; then APEX_PY="$SP_DEFAULT/apexvenv/bin/python"; else APEX_PY="python3"; fi
fi
mkdir -p "$RAW"

# fetch_sparse <url> <dir> <pinned-commit> <pattern>...
# Blob-less clone, sparse (non-cone) checkout of the given path patterns, at the pinned commit.
fetch_sparse() {
  local url="$1" dir="$2" ref="$3"; shift 3
  if [ ! -d "$dir/.git" ]; then
    git -c gc.auto=0 clone -q --filter=blob:none --no-checkout "$url" "$dir"
  fi
  (
    cd "$dir"
    git config gc.auto 0
    git sparse-checkout init --no-cone >/dev/null
    git sparse-checkout set --no-cone "$@"
    if [ "${FLOAT_REFS:-0}" = "1" ]; then
      git fetch -q origin
      git checkout -q --detach origin/HEAD
    else
      git cat-file -e "$ref^{commit}" 2>/dev/null || git fetch -q --filter=blob:none origin "$ref"
      git checkout -q --detach "$ref"
    fi
    # count only the files checked out by the sparse patterns ('H'), not the skip-worktree index entries ('S')
    echo "  $(basename "$dir") @ $(git rev-parse --short HEAD) ($(git log -1 --format=%ci)): $(git ls-files -v | awk '/^H /{n++} END{print n+0}') files checked out"
  )
}

echo "[1/7] CME futures OHLC (TopstepX via github.com/axb0306/cme-futures-ohlc), 51 symbols"
CME_PATTERNS=('/README.md' '/update_data.py' '/*/*_1min_*.csv' '/*/*_1h_*.csv' '/*/*_4h_*.csv' '/*/*_daily_*.csv' '/ES/ES_5min_*.csv')
if [ "${FETCH_TICKS:-0}" = "1" ]; then CME_PATTERNS+=('/*/*_tick_*.csv'); fi
fetch_sparse https://github.com/axb0306/cme-futures-ohlc "$RAW/cme-futures-ohlc" \
  60abd3fb6369c6ce0b6a4a65b0f2562fc96b1264 "${CME_PATTERNS[@]}"

echo "[2/7] NQ 1-minute 2022-2025 and companions (github.com/s-k-28/nq-es-trader-5k-payout)"
fetch_sparse https://github.com/s-k-28/nq-es-trader-5k-payout "$RAW/nq-es-trader-5k-payout" \
  0ee4392d4e11b1ab9a110cc05122f70c3b8af667 '/LICENSE' '/README.md' '/data/*.csv'

echo "[3/7] Bitstamp BTC/USD 1-minute 2012-2026 (github.com/ff137/bitstamp-btcusd-minute-data)"
fetch_sparse https://github.com/ff137/bitstamp-btcusd-minute-data "$RAW/bitstamp-btcusd-minute-data" \
  e6e7ddb17b09985a85e2d6570cecc6c89efd7c88 '/README.md' '/LICENSE' '/DATA_LICENSE' \
  '/data/historical/*' '/data/updates/*' '/data/provenance/btcusd_bitstamp_1min.csv'

echo "[4/7] arch package datasets: S&P 500 / NASDAQ daily 1999-2018, VIX, WTI (github.com/bashtage/arch)"
fetch_sparse https://github.com/bashtage/arch "$RAW/arch" \
  d3e858fc1c99932bb6936cbaf0d1b45b136266e5 '/LICENSE.md' '/arch/data/sp500/*' '/arch/data/nasdaq/*' \
  '/arch/data/vix/*' '/arch/data/wti/*'

echo "[5/7] backtesting.py test data: GOOG daily 2004-2013, EURUSD 1h 2017-2018 (github.com/kernc/backtesting.py)"
fetch_sparse https://github.com/kernc/backtesting.py "$RAW/backtesting.py" \
  ca2e2611621e472542ba90f7243a1fa06a7d7108 '/LICENSE.md' '/backtesting/test/*.csv'

echo "[6/7] Small public files used by study tests: EURUSD 15m (MT5 export) and TradingView daily exports"
fetch_sparse https://github.com/joshyattridge/smart-money-concepts "$RAW/smart-money-concepts" \
  1b62fd6c41e1f508e7ed76831a039fa4c82d42f6 '/LICENSE' '/tests/test_data/EURUSD/EURUSD_15M.csv'
fetch_sparse https://github.com/artificial-intelligence-edge/lorentzian-classification "$RAW/lorentzian-classification" \
  128c6b42664e443d159c899c797f9a09dd556cb9 '/LICENSE*' '/tests/parity/baselines/pine_*.csv'

echo "[7/7] Study-cache copies (sources whose hosts are blocked now or whose URL was not recorded)"
SC="$RAW/study_cache"
mkdir -p "$SC/x1_iv_data" "$SC/x1_pos_data/spx" "$SC/x1_pos_data/crypto" "$SC/x1_pos_data/cot" "$SC/classic_tools"
copy_if() { if [ -e "$1" ]; then cp -p "$1" "$2"; else echo "  missing (skipped): $1"; fi; }
for f in s_VIX s_VIX9D s_VIX3M s_VIX1D s_VVIX s_SKEW s_OVX s_GVZ spx1 spx3 dvol2; do
  copy_if "$STUDY/x1_iv_data/$f.csv" "$SC/x1_iv_data/"
done
for f in g1 g5 g6; do copy_if "$STUDY/x1_pos_data/spx/$f.csv" "$SC/x1_pos_data/spx/"; done
copy_if "$STUDY/x1_pos_data/crypto/VivekWar_Crypto-Funding-Rate-Arbitrage.csv" "$SC/x1_pos_data/crypto/"
copy_if "$STUDY/x1_pos_data/cot/23bde3_cot.csv" "$SC/x1_pos_data/cot/"
copy_if "$STUDY/x1_pos_data/cot/ac7255_cot.csv" "$SC/x1_pos_data/cot/"
copy_if "$STUDY/classic_tools/btc_1h.csv" "$SC/classic_tools/"
# 1-second files already fetched by the study (6B, 6E, M6B, M6E, MBT, MET), used only for the bar-label check.
if [ -d "$STUDY/smt_data/cme" ]; then
  mkdir -p "$SC/smt_ticks"
  for s in 6E MBT; do for f in "$STUDY"/smt_data/cme/$s/${s}_tick_*.csv; do copy_if "$f" "$SC/smt_ticks/"; done; done
fi
( cd "$RAW" && find . -type f -not -path '*/.git/*' -not -name SHA256SUMS.txt | LC_ALL=C sort | \
  xargs -d '\n' nice -n 15 sha256sum > "$RAW/SHA256SUMS.txt" ) || echo "  checksum step failed (non-fatal)"
echo "Raw data ready in $RAW (checksums in SHA256SUMS.txt)"

if [ "${1:-}" = "--build" ]; then
  echo "Building standardised files and QC with $APEX_PY"
  nice -n 15 "$APEX_PY" -I "$HERE/python/apexdata.py" build --raw "$RAW" --out "$HERE/data"
fi
