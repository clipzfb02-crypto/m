#!/bin/bash
# E14 static-layer negative controls: each control must make the layer it targets FAIL.
# Writes out/static/static_controls.txt. Run from anywhere; needs node 22 and the scratchpad pynescript venv.
#   ctl_fn.pine        unknown builtin (ta.foo) + ta.sma without its length          -> validator must report errors
#   ctl_syntax.pine    unclosed parenthesis                                            -> parser must FAIL
#   ctl_leak.pine      P6 with the tuple's [1] removed (lookahead_on leak)              -> APX3 lint must report an error
#   ctl_undefined.pine P4 with bar_index misspelt bar_indexx (undeclared identifier)   -> recorded: who catches it
#   ctl_type.pine      P4 with  int raw = "x" + na(p) ? ...  (string + bool type error) -> recorded: who catches it
set -u
E=$(cd "$(dirname "$0")" && pwd)
SP=${SP:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PINE=$E/../../../pine
NQ=${NQ:-$SP/brief/study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv}
C=$E/controls
O=$E/out/static/static_controls.txt
mkdir -p "$E/out/static"
{
  echo "# E14 static controls, $(date -u +%FT%TZ)"
  echo "# control sha256:"; (cd "$C" && sha256sum *.pine)
  for f in ctl_fn ctl_syntax ctl_leak ctl_undefined ctl_type; do
    echo; echo "=== VALIDATOR (validate.cjs = pinescript-v6-validator 0.4.3 + APEX lints): $f.pine"
    (cd "$PINE" && node validate.cjs "$C/$f.pine"); echo "exit=$?"
  done
  for f in ctl_syntax ctl_undefined ctl_type; do
    echo; echo "=== PARSER (pynescript, per top-level chunk; FAIL lines only + summary): $f.pine"
    nice -n 10 bash "$SP/tools/pine_parse.sh" "$C/$f.pine" | grep -v '^OK '
  done
  for f in ctl_undefined ctl_type; do
    echo; echo "=== PineTS 0.13.1 run on NQ 1h (bars 0..1000): $f.pine"
    (cd "$PINE" && nice -n 10 node run_pinets.mjs --script "$C/$f.pine" --data "$NQ" --tf 60 --symbol NQ --bars 1000 --quiet --out "$SP/e14ctl/$f.run.json" 2>&1 | tail -3; exit "${PIPESTATUS[0]}"); echo "exit=$? (node)"
    if [ -s "$SP/e14ctl/$f.run.json" ]; then
      node -e "const r=JSON.parse(require('fs').readFileSync(process.argv[1]));const p=r.plots||{};const k=Object.keys(p);console.log('ran: plots='+k.length+' bars='+(r.n??(p[k[0]]||[]).length)+' error='+JSON.stringify(r.error??null))" "$SP/e14ctl/$f.run.json"
    fi
  done
} > "$O" 2>&1
echo "wrote $O"
