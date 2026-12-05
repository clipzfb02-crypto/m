#!/usr/bin/env bash
# S2 behavioural acceptance (BUILD_PLAN S2 "Remove the evidence-free scoring layer"), run by step_gate.sh 2 from the
# repository root. S1 = snapshots/S1.pine; every run uses the same data, inputs and options as G4.
#   B1 (card) none of the removed identifiers is left in code (comments stripped, string contents masked; a field
#      access such as lv.score counts), none of the removed display strings is left, and every listed identifier
#      did exist in S1's code (so a misspelt entry cannot pass vacuously). The S2 interim elements are present.
#   B2 (card) the transient debug plot "PARITY S2 DOL Price" (an independent re-computation of the interim selection,
#      with its own incumbent, challenger and count) equals "DOL Price" on every bar of NQ 1h and BTC 1h, 0
#      mismatches; ES 5m is checked as well. Agreement with the raw nearest in-band candidate ("PARITY S2 Nearest
#      In-Band") is reported, not gated: the 2-bar challenger and the retention band make them differ by design.
#   B3 (card) the plot count drops: S2's plots without the PARITY debug plots are fewer than S1's, in the source
#      and in the runs, and the removed plots ("DOL Score", "DOL PoT %", "Draw Direction D") are absent.
#   B4 the iFVG module is not touched by S2: the "New iFVG Formed" alert events (alert() and alertcondition, with
#      messages and bar times) equal S1's on NQ 1h, ES 5m and BTC 1h.
#   B5 the interim distance rule holds on the runs: whenever "DOL Price" is set, "DOL Dist ATR [L2]" is in
#      (0, 6.6] ATR (DOL spec §8.3 retention band), on NQ 1h, ES 5m and BTC 1h.
#   B6 the validator result: 0 errors (validator and APX lints), and no error or warning that S1 did not have
#      (same keying as behavioural/S1.sh B6: source, check, severity and message with digits normalised).
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data
PINE=apex/APEX_ULTIMATE.pine; S1=$P5/snapshots/S1.pine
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

echo "Runs (S2 = $PINE sha256 $(sha $PINE | cut -c1-16)…; S1 = $S1 sha256 $(sha $S1 | cut -c1-16)…)"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000)
pids=()
run_if_stale $OUT/S2_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S2_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S2_BTC60.json $PINE "${BT[@]}" & pids+=($!)
for p in "${pids[@]}"; do wait $p || rc=1; done; pids=()
run_if_stale $OUT/S1_NQ60.json $S1 "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S1_ES5.json $S1 "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S1_BTC60.json $S1 "${BT[@]}" & pids+=($!)
for p in "${pids[@]}"; do wait $p || rc=1; done
[ $rc -eq 0 ] || { echo "a run failed; B2-B5 cannot be evaluated"; exit 1; }

echo "B1 · removed identifiers and display strings absent from code (comments stripped); each existed in S1"
node -e '
const fs = require("fs");
// code with comments stripped; with mask, string contents are blanked (identifiers inside strings do not count)
const strip = (file, mask) => fs.readFileSync(file, "utf8").split("\n").map((l) => {
  let o = "", q = null;
  for (let i = 0; i < l.length; i++) { const c = l[i];
    if (q) { if (c === "\\") { o += mask ? "  " : c + (l[i + 1] || ""); i++; continue; }
      if (c === q) { q = null; o += c; } else o += mask ? " " : c; continue; }
    if (c === "\"" || c === "\x27") { q = c; o += c; continue; }
    if (c === "/" && l[i + 1] === "/") break; o += c; }
  return o; });
const word = (id) => new RegExp("(^|[^A-Za-z0-9_])" + id + "(?![A-Za-z0-9_])");
const find = (code, id) => code.map((l, i) => (word(id).test(l) ? i + 1 : 0)).filter(Boolean);
const s2 = strip(process.argv[1], true), s1 = strip(process.argv[2], true);
const s2s = strip(process.argv[1], false).join("\n"), s1s = strip(process.argv[2], false).join("\n");
// BUILD_PLAN S2 "Remove" (ARCH §8, §18; DOL_V2_MIGRATION S2 rows M028-M029, M032, M035, M055, M072, M088, M094,
// M097, M118-M120, M130-M132, M142, M143, M147, M148, M150, M159, M160, M165, M174, M178, M179, M181, M186, M191)
const gone = {
  "pillar fields, evaluate, tier weight": ["prox", "fresh", "conf", "dens", "draw", "mult", "score", "inner", "hlMult",
    "evaluate", "f_tierW", "tier", "grp", "f_bump"],
  "weights, minScore, hysteresis": ["G_SCORE", "wProx", "wFresh", "wConf", "wDens", "wDraw", "minScore", "hyst",
    "halfLife", "confATR", "densLen"],
  "order flow, D vector, killzones": ["G_FLOW", "wS", "wM", "wL", "dispHL", "liqHL", "dGate", "drawD", "lastDirSide",
    "ctrMult", "kzHx", "f_kzAff", "kzAs", "kzLo", "kzNA", "kzNP", "dispDir", "dispBar", "sessMid", "sessLdn", "sessNY",
    "f_sessOpen", "f_changed", "chg"],
  "coil and inducement": ["coil", "induce", "coilScore", "indScore", "rngN", "sumRng", "overlap", "hh5", "ll5", "induceBar"],
  "PoT layer": ["G_POT", "potSig", "potMu", "f_potModel", "activePoT", "dolShown", "minPoT", "potModel", "potH",
    "potLen", "driftW", "priorM", "f_empPoT", "f_potBase", "f_surv", "pBase", "stPE", "stPV", "cluSt", "fwdHi", "fwdLo"],
  "calibration and race": ["f_calMult", "f_raceAdj", "useCal", "pRace", "raceSt"],
  "VP path cost and 1H profile feed": ["G_VP", "usePathVP", "f_pathVol", "f_profile", "f_row", "lvnHours", "lvnRows",
    "lvO", "lvH", "lvL", "lvC", "lvV", "lvB", "sUp", "sDn"],
  "liquidity events, distance inputs": ["liqEvt", "minDistATR", "maxATR", "ejectMult", "ejectD"],
};
const goneStr = ["DOL Score", "DOL PoT %", "Draw Direction", "Draw Direction Flip", "PoT", "Probability of Touch",
  "Killzone", "Order Flow", "Scoring", "Volume Profile", "Weight ·", "Min Score for DOL", "Adaptive Calibration",
  "Volume-Profile Path Cost", "Max ATR Distance", "Eject Multiplier", "Min Target Distance", "Counter-Draw"];
let bad = 0, n = 0;
for (const [grp, ids] of Object.entries(gone)) {
  const left = [], absent1 = [];
  for (const id of ids) { n++; const h = find(s2, id); if (h.length) left.push(`${id} (lines ${h.join(",")})`); if (!find(s1, id).length) absent1.push(id); }
  console.log(`  ${grp}: ${ids.length} identifiers${left.length ? "; LEFT " + left.join("; ") : ", all gone"}${absent1.length ? "; NOT IN S1 CODE " + absent1.join(",") : ""}`);
  bad += left.length + absent1.length;
}
const strLeft = goneStr.filter((t) => s2s.includes(t)), strAbs = goneStr.filter((t) => !s1s.includes(t));
console.log(`  display strings: ${goneStr.length}${strLeft.length ? "; LEFT " + strLeft.join(" | ") : ", all gone"}${strAbs.length ? "; NOT IN S1 CODE " + strAbs.join(" | ") : ""}`);
bad += strLeft.length + strAbs.length;
// the S2 interim elements (card "Change")
const keep = ["BAND_LO", "BAND_HI", "RETAIN_HI", "EJECT_ATRE", "REENTRY_ATRE", "dAtr", "inLockout", "f_trimFarthest",
  "f_srcOrder", "challId", "challN", "parInc", "parCh", "parChN"];
for (const id of keep) if (!find(s2, id).length) { bad++; console.log(`  MISSING S2 element ${id}`); }
if (!s2s.includes("\"Draw Score —\"")) { bad++; console.log("  MISSING Classic label line 2 \"Draw Score —\""); }
console.log(`  checked ${n} removed identifiers, ${goneStr.length} display strings, ${keep.length + 1} S2 elements`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S1" || rc=1

echo "B2 · PARITY S2 DOL Price equals DOL Price on every bar (gated: NQ 1h, BTC 1h; also ES 5m)"
node -e '
let ok = true;
for (const t of ["NQ60", "BTC60", "ES5"]) {
  const r = require(`${process.argv[1]}/S2_${t}.json`), p = r.plots;
  const a = p["DOL Price"], b = p["PARITY S2 DOL Price"], q = p["PARITY S2 Nearest In-Band"];
  if (!a || !b || !q) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  let mm = 0, first = -1, set = 0, both = 0, agree = 0;
  for (let i = 0; i < a.length; i++) {
    if (a[i] !== b[i]) { mm++; if (first < 0) first = i; }
    if (a[i] !== null) { set++; if (q[i] !== null) { both++; if (q[i] === a[i]) agree++; } } }
  const at = first >= 0 ? `; first bar ${first} ${new Date(r.times[first]).toISOString()}: DOL ${a[first]} parity ${b[first]}` : "";
  console.log(`  [${t}] ${a.length} bars, DOL Price set on ${set}: ${mm} mismatches${at}; raw nearest in-band = DOL Price on ${agree} of ${both} (reported)`);
  if (mm) ok = false;
}
console.log(ok ? "B2: PASS" : "B2: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B3 · plot count drops against S1 (PARITY debug plots excluded); removed plots absent"
node -e '
const fs = require("fs");
const titles = (f) => [...fs.readFileSync(f, "utf8").split("\n").map((l) => l.replace(/\/\/.*$/, ""))
  .join("\n").matchAll(/(?:^|[^A-Za-z0-9_.])plot\([^\n]*?,\s*"([^"]+)"/g)].map((m) => m[1]);
const t2 = titles(process.argv[1]).filter((t) => !t.startsWith("PARITY")), t1 = titles(process.argv[2]);
console.log(`  source: S1 ${t1.length} plots [${t1.join(", ")}]`);
console.log(`          S2 ${t2.length} plots without PARITY [${t2.join(", ")}]`);
let ok = t2.length < t1.length;
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const k1 = Object.keys(require(`${process.argv[3]}/S1_${t}.json`).plots);
  const k2 = Object.keys(require(`${process.argv[3]}/S2_${t}.json`).plots).filter((k) => !k.startsWith("PARITY"));
  console.log(`  [${t}] runs: S1 ${k1.length} plots, S2 ${k2.length} without PARITY`);
  if (!(k2.length < k1.length)) ok = false;
  for (const g of ["DOL Score", "DOL PoT %", "Draw Direction D"]) if (k2.includes(g)) { console.log(`    LEFT plot ${g}`); ok = false; }
}
for (const g of ["DOL Score", "DOL PoT %", "Draw Direction D"]) if (t2.includes(g)) { console.log(`  LEFT plot ${g} in source`); ok = false; }
console.log(ok ? "B3: PASS" : "B3: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$PINE" "$(pwd)/$S1" "$(pwd)/$OUT" || rc=1

echo "B4 · New iFVG Formed alert events equal S1's (NQ 1h, ES 5m, BTC 1h)"
node -e '
let ok = true;
const pick = (r) => r.alerts.filter((e) => (e.title || "") === "New iFVG Formed" || String(e.message || "").startsWith("New iFVG Formed"))
  .map((e) => JSON.stringify([e.type, e.title || "", e.message, e.time]));
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const a = pick(require(`${process.argv[1]}/S1_${t}.json`)), b = pick(require(`${process.argv[1]}/S2_${t}.json`));
  let first = -1; for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) { first = i; break; }
  console.log(`  [${t}] S1 ${a.length} events, S2 ${b.length} events: ${first < 0 ? "identical" : "DIFFER at event " + first + ": S1 " + a[first] + " S2 " + b[first]}`);
  if (first >= 0 || a.length === 0) ok = false;
}
console.log(ok ? "B4: PASS" : "B4: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B5 · DOL Dist ATR [L2] in (0, 6.6] whenever DOL Price is set (NQ 1h, ES 5m, BTC 1h)"
node -e '
let ok = true;
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const p = require(`${process.argv[1]}/S2_${t}.json`).plots, a = p["DOL Price"], d = p["DOL Dist ATR [L2]"];
  if (!a || !d) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  let set = 0, out = 0, naD = 0, lo = Infinity, hi = -Infinity;
  for (let i = 0; i < a.length; i++) {
    if (a[i] === null) { if (d[i] !== null) naD++; continue; }
    set++; const x = d[i];
    if (x === null || !(x > 0 && x <= 6.6)) out++; else { lo = Math.min(lo, x); hi = Math.max(hi, x); } }
  console.log(`  [${t}] DOL Price set on ${set} bars: distance outside (0, 6.6] on ${out}; range ${lo.toFixed(3)}-${hi.toFixed(3)} ATR; distance set without a DOL on ${naD}`);
  if (out || naD) ok = false;
}
console.log(ok ? "B5: PASS" : "B5: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B6 · validator: 0 errors and no new error or warning against S1"
node $VP/validate.cjs --json $OUT/S2_val_s1.json --quiet $S1 > /dev/null
node $VP/validate.cjs --json $OUT/S2_val_s2.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S1: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S2: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
for (const x of b.findings) console.log(`    S2 finding L${x.line} ${x.source}/${x.checkId} sev ${x.severity}: ${String(x.message).slice(0, 110)}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S1 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S1 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B6: PASS" : "B6: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S2_val_s1.json" "$(pwd)/$OUT/S2_val_s2.json" || rc=1
exit $rc
