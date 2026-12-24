#!/usr/bin/env bash
# S1 behavioural acceptance (BUILD_PLAN S1 "Remove legacy displays"), run by step_gate.sh 1 from the repository root.
#   B1 (card) "DOL Price", "DOL Score" and "Swept DOL Price" of S1 equal S0's on every bar of NQ 1h and ES 5m
#      (a display-only change must not move the engine). S0 = snapshots/S0.pine, same data, inputs and options as G4.
#   B2 (card) drawings alive at the end of S1 <= S0's, per object type, on NQ 1h, ES 5m and BTC 1h.
#   B3 every removed display was OFF by default, so with default inputs S1 must equal S0 completely: every plot,
#      every alert event (messages included) and the end-state drawing counts, on NQ 1h, ES 5m and BTC 1h.
#   B4 the kept displays with their toggles ON (invalidation line, 2 secondary targets, candidate pool, ghost trail)
#      on NQ 1h: S1 equals S0 on every plot, alert and drawing count; and the toggles took effect (S1 draws more
#      lines and labels than its default run), so the comparison exercised the kept renderer.
#   B5 none of the removed identifiers is left in code (comments stripped), and the kept elements are present.
#   B6 the validator result: 0 errors (validator and APX lints), and no error or warning that S0 did not have.
#      Findings are matched by source, check, severity and message with digits normalised, counted per key (a
#      second copy of a warning is new); the flagged line's source text is not part of the key, because S1 edits
#      flagged lines (e.g. the first alert() call). Severity is numeric in validate.cjs (0 error, 1 warning,
#      >= 2 info); info findings are listed, not gated.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data
PINE=apex/APEX_ULTIMATE.pine; S0=$P5/snapshots/S0.pine
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: (re)run run_pinets.mjs unless OUT.json already holds a run of SCRIPT's content
# on the same data file (meta.script_sha256 and meta.data_sha256 match) with the same inputs JSON.
run_if_stale() {
  local out=$1 script=$2; shift 2
  local want_s want_d data inputs="{}" a
  want_s=$(sha "$script"); data=""
  for a in "$@"; do [ "${prev:-}" = --data ] && data=$a; [ "${prev:-}" = --inputs ] && inputs=$a; prev=$a; done; prev=""
  want_d=$(sha "$data")
  if [ -f "$out" ] && node -e '
    const m = require(process.argv[1]).meta;
    process.exit(m.script_sha256 === process.argv[2] && m.data_sha256 === process.argv[3]
      && JSON.stringify(m.inputs) === JSON.stringify(JSON.parse(process.argv[4])) ? 0 : 1)' "$(pwd)/$out" "$want_s" "$want_d" "$inputs" 2>/dev/null; then
    echo "  reuse $out (script ${want_s:0:12}…, data ${want_d:0:12}…)"
  else
    echo "  run   $out <- $script $*"
    node $VP/run_pinets.mjs --script "$script" "$@" --out "$out" > "${out%.json}.log" 2>&1 || { echo "  FAIL run_pinets ($out), see ${out%.json}.log"; return 1; }
  fi
}

echo "Runs (S1 = $PINE sha256 $(sha $PINE | cut -c1-16)…; S0 = $S0 sha256 $(sha $S0 | cut -c1-16)…)"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000)
# B4 toggles: S0 and S1 name the invalidation toggle differently (S1 dropped "+ R:R"), so each gets its own titles
T0='{"Show Invalidation + R:R":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true}'
T1='{"Show Invalidation":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true}'
pids=()
run_if_stale $OUT/S1_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S1_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S1_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S0_NQ60.json $S0 "${NQ[@]}" & pids+=($!)
for p in "${pids[@]}"; do wait $p || rc=1; done; pids=()
run_if_stale $OUT/S0_ES5.json $S0 "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S0_BTC60.json $S0 "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S1_tog_S0_NQ60.json $S0 "${NQ[@]}" --inputs "$T0" & pids+=($!)
run_if_stale $OUT/S1_tog_S1_NQ60.json $PINE "${NQ[@]}" --inputs "$T1" & pids+=($!)
for p in "${pids[@]}"; do wait $p || rc=1; done
[ $rc -eq 0 ] || { echo "a run failed; B1-B4 cannot be evaluated"; exit 1; }

echo "B1 · engine plots equal S0 (card: DOL Price, DOL Score, Swept DOL Price; NQ 1h and ES 5m)"
b1=0
for t in NQ60 ES5; do
  echo "  [$t]"
  node $P5/compare_runs.mjs --ref $OUT/S0_$t.json --test $OUT/S1_$t.json --plots "DOL Price,DOL Score,Swept DOL Price" | sed 's/^/    /'
  [ ${PIPESTATUS[0]} -eq 0 ] || b1=1
done
[ $b1 -eq 0 ] && echo "B1: PASS" || { echo "B1: FAIL"; rc=1; }

echo "B2 · drawings alive at the end <= S0's, per type (NQ 1h, ES 5m, BTC 1h)"
node -e '
let ok = true;
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const a = require(`${process.argv[1]}/S0_${t}.json`).drawings, b = require(`${process.argv[1]}/S1_${t}.json`).drawings;
  const over = Object.keys({ ...a, ...b }).filter(k => (b[k] ?? 0) > (a[k] ?? 0));
  console.log(`  [${t}] S0 ${JSON.stringify(a)}  S1 ${JSON.stringify(b)}${over.length ? "  OVER: " + over.join(",") : ""}`);
  if (over.length) ok = false;
}
console.log(ok ? "B2: PASS" : "B2: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B3 · default inputs: S1 equals S0 on every plot, alert event and drawing count (NQ 1h, ES 5m, BTC 1h)"
b3=0
for t in NQ60 ES5 BTC60; do
  echo "  [$t]"
  node $P5/compare_runs.mjs --ref $OUT/S0_$t.json --test $OUT/S1_$t.json --alerts --drawings | sed 's/^/    /'
  [ ${PIPESTATUS[0]} -eq 0 ] || b3=1
done
[ $b3 -eq 0 ] && echo "B3: PASS" || { echo "B3: FAIL"; rc=1; }

echo "B4 · kept displays ON (invalidation, 2 secondary targets, candidate pool, ghost trail) on NQ 1h"
echo "  S0 inputs $T0"
echo "  S1 inputs $T1"
node $P5/compare_runs.mjs --ref $OUT/S1_tog_S0_NQ60.json --test $OUT/S1_tog_S1_NQ60.json --alerts --drawings | sed 's/^/    /'
b4=${PIPESTATUS[0]}
node -e '
const d = require(process.argv[1]).drawings, t = require(process.argv[2]).drawings;
const ok = t.lines > d.lines && t.labels > d.labels;
console.log(`  toggles took effect: S1 default ${JSON.stringify(d)} vs S1 toggled ${JSON.stringify(t)} (${ok ? "more lines and labels" : "NO CHANGE"})`);
process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S1_NQ60.json" "$(pwd)/$OUT/S1_tog_S1_NQ60.json" || b4=1
[ $b4 -eq 0 ] && echo "B4: PASS" || { echo "B4: FAIL"; rc=1; }

echo "B5 · removed identifiers absent from code (comments stripped); kept elements present"
node -e '
const fs = require("fs");
const code = fs.readFileSync(process.argv[1], "utf8").split("\n").map((l) => {
  let o = "", q = null;
  for (let i = 0; i < l.length; i++) { const c = l[i];
    if (q) { o += c; if (c === "\\") { o += l[++i] || ""; continue; } if (c === q) q = null; continue; }
    if (c === "\"" || c === "\x27") { q = c; o += c; continue; }
    if (c === "/" && l[i + 1] === "/") break; o += c; }
  return o; });
const word = (id) => new RegExp("(^|[^A-Za-z0-9_.])" + id.replace(/[|.]/g, (m) => "\\" + m) + "(?![A-Za-z0-9_])");
const find = (id) => code.map((l, i) => (word(id).test(l) ? i + 1 : 0)).filter(Boolean);
// identifiers and display strings the S1 card removes (ARCH §18; DOL_V2_MIGRATION M041, M043, M046, M051, M057,
// M074, M082-M084, M128, M145, M194, M195, M199, M201, M205, M206, M210)
const gone = ["uiStyle", "clean", "hudSize", "hudTxS", "accView", "showObj", "objId", "activeCtr", "oKey", "showReach",
  "f_reachD", "f_reachClass", "reachU50", "reachU20", "reachD50", "reachD20", "medHit", "etaHit", "invRR", "invWin",
  "showLVN", "lvnThr", "lvnN", "G_LVN", "uLVN", "cLVN", "f_grpName", "f_meter", "f_signed", "f_biasTxt", "f_kzName",
  "f_cell", "icl", "Neon", "Matrix", "Ice", "Mono", "Terminal", "LVN", "HUD", "ETA|hit", "WIN≤H", "OBJECTIVE", "EDGE",
  "COUNTER-DRAW", "counter-draw", "STRETCH", "EXTENDED"];
let bad = 0;
for (const id of gone) { const h = find(id); if (h.length) { bad++; console.log(`  LEFT ${id}: lines ${h.join(",")}`); } }
// kept (S1 card "Keep"): the Clean neon-zone renderer, the bias table, iFVG drawing, the 6 data-window plots,
// the light-background ink, Classic + Custom themes
const keep = ["f_cellC", "f_biasCol", "lightBg", "inkC", "coreC", "f_tgtName", "showIFVG", "cLblBg", "cTblBg", "classic",
  "uAbove", "showTable", "showInv", "showPool", "secN", "showGhost"];
for (const id of keep) if (!find(id).length) { bad++; console.log(`  MISSING kept element ${id}`); }
const plots = ["DOL Price", "DOL Score", "DOL PoT %", "Draw Direction D", "Ledger Hit %", "Swept DOL Price"];
const src = code.join("\n");
for (const p of plots) if (!src.includes(`plot(`) || !new RegExp("plot\\([^\\n]*\"" + p.replace(/[%]/g, "%") + "\"").test(src)) { bad++; console.log(`  MISSING plot ${p}`); }
const theme = src.match(/input\.string\("Classic", "Theme", options = \[([^\]]*)\]/);
console.log(`  theme options: ${theme ? theme[1] : "NOT FOUND"}`);
if (!theme || theme[1] !== "\"Classic\", \"Custom\"") bad++;
console.log(`  checked ${gone.length} removed identifiers/strings, ${keep.length} kept identifiers, ${plots.length} plots`);
console.log(bad ? `B5: FAIL (${bad})` : "B5: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" || rc=1

echo "B6 · validator: 0 errors and no new error or warning against S0"
node $VP/validate.cjs --json $OUT/S1_val_s0.json --quiet $S0 > /dev/null
node $VP/validate.cjs --json $OUT/S1_val_s1.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S0: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S1: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
for (const x of b.findings) console.log(`    S1 finding L${x.line} ${x.source}/${x.checkId} sev ${x.severity}: ${String(x.message).slice(0, 110)}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S0 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S0 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B6: PASS" : "B6: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S1_val_s0.json" "$(pwd)/$OUT/S1_val_s1.json" || rc=1
exit $rc
