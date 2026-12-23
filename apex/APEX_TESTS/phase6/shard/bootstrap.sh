#!/usr/bin/env bash
# bootstrap.sh: make a blank cloud container (this repository cloned, nothing else) ready to run Phase 6 or gate work.
#
#   bash apex/APEX_TESTS/phase6/shard/bootstrap.sh --for gate|run [--venv DIR]
#     gate  the venv, PineTS, and the ES and NQ files of the Phase 5 gate pre-runs
#     run   the same and every data file of the Phase 6 suite, the stress scenarios, and dev-notes/venv with pynescript (VP-C1/pine-parse)
#
# Pinned: Python wheels by version and sha256 (env/requirements.txt), npm packages by integrity (env/package-lock.json) and
# the installed tree by sha256 (env/node_modules.sha256), node by exact version, raw data by git commit
# (apex/validation/fetch_data.sh), every built data file by sha256 (env/data.sha256). A mismatch stops with exit 1.
# Data files are built on the machine from public repositories. They are git-ignored and must never be committed.
set -euo pipefail
MODE=run; HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"
VENV="${APEX_VENV:-$ROOT/.apexvenv}"
while [ $# -gt 0 ]; do case "$1" in --for) MODE="$2"; shift 2 ;; --venv) VENV="$2"; shift 2 ;; *) echo "unknown option $1"; exit 2 ;; esac; done
case "$MODE" in gate|run) ;; *) echo "--for gate|run"; exit 2 ;; esac
say() { echo "[bootstrap $(date -u +%T)] $*"; }
die() { echo "[bootstrap] FAILED: $*" >&2; exit 1; }
retry() { local i; for i in 1 2 3; do "$@" && return 0; sleep $((i * 5)); done; return 1; }
cd "$ROOT"
EXC="$(git rev-parse --git-path info/exclude)"; mkdir -p "$(dirname "$EXC")"; touch "$EXC"
for x in /.apexvenv /dev-notes/venv /dev-notes/venv.new /dev-notes/runs; do grep -qxF "$x" "$EXC" || echo "$x" >> "$EXC"; done

# 1. node, exact version (a run file names it)
WANT_NODE=v22.23.5
if [ "$(node -v 2>/dev/null)" != "$WANT_NODE" ]; then
  say "node $(node -v 2>/dev/null || echo absent), $WANT_NODE needed: taking it from npm"
  N="$ROOT/.apexvenv-node"; echo '/.apexvenv-node' >> "$(git rev-parse --git-path info/exclude)"
  retry npm install --prefix "$N" --no-save --no-audit --no-fund "node-linux-x64@${WANT_NODE#v}" >/dev/null || die "node $WANT_NODE"
  export PATH="$N/node_modules/node-linux-x64/bin:$PATH"
fi
[ "$(node -v)" = "$WANT_NODE" ] || die "node is $(node -v), not $WANT_NODE"

# 2. Python venv, hash-checked wheels only
PYSYS="$(command -v python3.13 || command -v python3)"
"$PYSYS" -c 'import sys, platform; sys.exit(0 if sys.version_info[:2] == (3, 13) and platform.machine() == "x86_64" else 1)' || die "Python 3.13 on x86_64 needed, found $("$PYSYS" -V)"
if [ ! -x "$VENV/bin/python" ]; then "$PYSYS" -m venv "$VENV"; fi
PY="$VENV/bin/python"
if [ "$(cat "$VENV/.req.sha256" 2>/dev/null)" != "$(sha256sum < "$HERE/env/requirements.txt")" ]; then
  say "Python packages"
  retry "$PY" -m pip install -q --disable-pip-version-check --only-binary=:all: --no-deps --require-hashes -r "$HERE/env/requirements.txt" || die "pip"
  sha256sum < "$HERE/env/requirements.txt" > "$VENV/.req.sha256"
fi

# 2b. pynescript for dev-notes/tools/pine_parse.sh, which looks for it in dev-notes/venv only. Moved into place when complete.
if [ "$MODE" = run ]; then
  PV="$ROOT/dev-notes/venv"; Q="$HERE/env/requirements-parse.txt"
  if [ "$(cat "$PV/.req.sha256" 2>/dev/null)" != "$(sha256sum < "$Q")" ]; then
    say "pynescript"; rm -rf "$PV.new"; "$PYSYS" -m venv "$PV.new"
    retry "$PV.new/bin/python" -m pip install -q --disable-pip-version-check --only-binary=:all: --no-deps --require-hashes -r "$Q" || die "pip (pynescript)"
    sha256sum < "$Q" > "$PV.new/.req.sha256"; rm -rf "$PV"; mv "$PV.new" "$PV"
  fi
  T="$(mktemp -d)"; echo 'x = ta.sma(close, 3)' > "$T/a.pine"; echo 'x = ta.sma(close, 3' > "$T/b.pine"
  O="$("$PV/bin/python" -I dev-notes/tools/parse_one.py "$T/a.pine" 2>/dev/null || true)"; case "$O" in "parsed OK"*) ;; *) die "pynescript does not parse" ;; esac
  O="$("$PV/bin/python" -I dev-notes/tools/parse_one.py "$T/b.pine" 2>/dev/null || true)"; case "$O" in "PARSE ERROR"*) ;; *) die "pynescript takes an unclosed bracket" ;; esac
  rm -rf "$T"
fi

# 3. PineTS and the validator
PINE="$ROOT/apex/validation/pine"
tree() { ( cd "$PINE/node_modules" 2>/dev/null && find . -type f ! -name .package-lock.json ! -path './.bin/*' | LC_ALL=C sort | xargs sha256sum | sha256sum | awk '{print $1}' ); }
WANT_TREE="$(cat "$HERE/env/node_modules.sha256")"
if [ "$(tree || true)" != "$WANT_TREE" ]; then
  say "npm packages"
  T="$(mktemp -d)"; cp "$HERE/env/package.json" "$HERE/env/package-lock.json" "$T/"
  ( cd "$T" && retry npm ci --ignore-scripts --no-audit --no-fund >/dev/null ) || die "npm ci"
  rm -rf "$PINE/node_modules"; mv "$T/node_modules" "$PINE/node_modules"; rm -rf "$T"
fi
[ "$(tree)" = "$WANT_TREE" ] || die "node_modules differs from the pinned tree"

# 4. data, built from pinned public commits
DATA="$ROOT/apex/validation/data"; RAW="$DATA/raw"; mkdir -p "$RAW"
pin() { grep -A1 "fetch_sparse https://github.com/$1 " apex/validation/fetch_data.sh | tail -1 | grep -oE '[0-9a-f]{40}'; }
fetch() { # repo, patterns...
  local repo="$1" dir; shift; dir="$RAW/$(basename "$repo")"; local ref; ref="$(pin "$repo")"; [ -n "$ref" ] || die "no pinned commit for $repo"
  [ -d "$dir/.git" ] || { rm -rf "$dir"; git -c gc.auto=0 clone -q --filter=blob:none --no-checkout "https://github.com/$repo" "$dir" || return 1; }
  ( cd "$dir" && git config gc.auto 0 && git sparse-checkout init --no-cone >/dev/null && git sparse-checkout set --no-cone "$@" &&
    { git cat-file -e "$ref^{commit}" 2>/dev/null || git fetch -q --filter=blob:none origin "$ref"; } && git checkout -q --detach "$ref" && [ "$(git rev-parse HEAD)" = "$ref" ] )
}
want() { grep -E " ($1)\$" "$HERE/env/data.sha256"; }
have() { ( cd "$DATA" && want "$1" | sha256sum -c --status 2>/dev/null ); }
build() { "$PY" -I apex/validation/python/apexdata.py build --only "$1" --raw "$RAW" --out "$DATA" | grep -v catalog || true; git checkout -q -- apex/validation/data_catalog.json; }
FILES='(ES|NQ)_(5m|1h)\.csv\.gz'; [ "$MODE" = run ] && FILES='.*'
if ! have "$FILES"; then
  if [ "$MODE" = gate ]; then
    say "data: ES, NQ"; retry fetch axb0306/cme-futures-ohlc '/README.md' '/ES/ES_*.csv' '!/ES/*_tick_*.csv' '/NQ/NQ_*.csv' '!/NQ/*_tick_*.csv' || die "fetch CME"
    build ES,NQ
  else
    say "data: CME, NQL, BTC, test data"
    P=('/README.md'); for x in ES NQ GC CL YM RTY; do P+=("/$x/${x}_*.csv" "!/$x/*_tick_*.csv"); done
    retry fetch axb0306/cme-futures-ohlc "${P[@]}" || die "fetch CME"
    retry fetch s-k-28/nq-es-trader-5k-payout '/LICENSE' '/README.md' '/data/Dataset_NQ_1min_2022_2025.csv' || die "fetch NQL"
    retry fetch ff137/bitstamp-btcusd-minute-data '/README.md' '/LICENSE' '/DATA_LICENSE' '/data/historical/*' '/data/updates/*' '/data/provenance/btcusd_bitstamp_1min.csv' || die "fetch BTC"
    retry fetch kernc/backtesting.py '/LICENSE.md' '/backtesting/test/*.csv' || die "fetch test data"
    build ES,NQ,GC,CL,YM,RTY,NQL,BTC,GOOG,EURUSD_1H
  fi
fi
have "$FILES" || { ( cd "$DATA" && want "$FILES" | sha256sum -c 2>&1 | grep -v ': OK' ) || true; die "a data file differs from its pinned sha256"; }

# 5. stress scenarios
if [ "$MODE" = run ] && [ -x "$HERE/stress_data.sh" ]; then PY="$PY" bash "$HERE/stress_data.sh" || die "stress scenarios"; fi

# 6. what is on this machine, and a quick self-test
{ echo "git $(git rev-parse HEAD)"; echo "node $(node -v)"; echo "python $("$PY" -V | awk '{print $2}')"; echo "node_modules $WANT_TREE"
  sha256sum apex/APEX_ULTIMATE.pine apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md apex/APEX_TESTS/phase6/runner/suite.json; } > "$VENV/.machine"
[ "$(head -n 482 apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md | sha256sum | awk '{print $1}')" = 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3 ] || die "the frozen plan text differs"
"$PY" -I -c 'import numpy, pandas, scipy, statsmodels, pyarrow' || die "Python packages do not import"
T="$(mktemp -d)"; printf '//@version=6\nindicator("t")\nplot(ta.sma(close, 3), "a")\n' > "$T/t.pine"
node "$PINE/run_pinets.mjs" --script "$T/t.pine" --data "$DATA/ES_5m.csv.gz" --tf 5 --symbol ES --bars 50 --out "$T/t.json" > "$T/t.log" 2>&1 && grep -q '^OK PineTS 0.13.1 | 50 bars' "$T/t.log" || { tail -3 "$T/t.log"; die "PineTS self-test"; }
rm -rf "$T"
cat "$VENV/.machine"; say "ready ($MODE): $VENV/bin/python"
