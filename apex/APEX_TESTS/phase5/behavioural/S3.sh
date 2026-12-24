#!/usr/bin/env bash
# S3 behavioural acceptance (BUILD_PLAN S3 "Foundations: constants, typed numbers, M02, M01, every-bar engine"), run by
# step_gate.sh 3 from the repository root. S2 = snapshots/S2.pine. The G4 runs (out/S3_NQ60.json, S3_ES5.json,
# S3_BTC60.json) are reused; two extra runs cover the last 8,000 bars of ES 5m and BTC 1h (ref/ref_s3_atr.md §3).
#   B1 (card "Remove", "Add") static: calcBars, inCalc, atrLen, atrSlow and G_ENG are gone from code (comments
#      stripped, strings masked) and each existed in S2; "Ledger Hit %", "Calculation Depth" and "ATR Length" are gone;
#      A is the literal ta.atr(14), TR is ta.tr(true), Ā = ta.rma(TR, 100); the engine gate is exactly
#      "if barstate.isconfirmed and dataOK" with E0 (s01.stepE0) as its first statement; last_bar_index is on one code
#      line (tailBar, §14, drawing refresh only); timenow only in f_delayedLive; the §01 constant families are complete
#      (NK1-NK4, NKR, LV1-LV5, 14 ST_, N_ 0-19 once each, 10 DQ_, distinct power-of-two RC_ bits); the S3 interfaces
#      exist; the §NN markers 00-07 and 10-17 exist (§08/§09 arrive with S4/S6).
#   B2 (card) parity: "PARITY S3 ATR14 / ATR100 / lvr" within 1e-9·max(1, |x|) from bar 100 and "PARITY S3 GAP flag"
#      exact on every bar against ref_s3_atr.py, on NQ 1h, ES 5m (first and last 8,000) and BTC 1h (first and last
#      8,000; BTC 2012 lvr against lvr_p10, the PineTS-rounding emulation, ref_s3_atr.md §5). "dataOK" and "tau" are
#      compared exactly as well.
#   B3 (card "reported") the GAP flags on the E5 R10.2 CME roll bars (ref_s3_atr.py rolls) on NQ 1h and ES 5m last 8,000.
#   B4 HOLE and integInH: HOLE == (dtMin - tf > 240 min) on every bar (the DQ-02 conservative rule until S6's session
#      template), and integInH == any GAP | HOLE in (t - H, t] (ref_s3_atr.integ_in_h, H = 30) on every dataOK bar.
#   B5 regression: "PARITY S2 DOL Price" still equals "DOL Price" on every bar (NQ 1h, ES 5m, BTC 1h) now that the
#      engine runs on every bar.
#   B6 (card, reported) PineTS ms/bar of S3 against S2's G4 runs.
#   B7 validator: 0 errors (validator and APX lints) and no error or warning that S2 did not have.
#   B8 (added at the S3 review) the §04 helpers on fixed arguments, through probes/s3_helpers.pine appended in PineTS
#      (NQ 1h, first 600 bars): asset class 𝒞 root sets only for futures (card; MATH F-05; E12 R10 pass 2), f_tfGroup,
#      f_tag, f_fmtProb, f_fmtNum, f_dqSub; and the chart's own class: EQIDX on NQ1!, OTHER on a stock whose root is CL
#      (E12 r10c_sym_stock_cl.json). Control: the file as first committed (cad4db8) fails 4 rows on the stock run.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S2=$P5/snapshots/S2.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: (re)run run_pinets.mjs unless OUT.json already holds a run of SCRIPT's content
# on the same data file with the same inputs JSON and the same --skip / --bars.
run_if_stale() {
  local out=$1 script=$2; shift 2
  local want_s want_d data inputs="{}" skip=0 bars="" a prev=""
  want_s=$(sha "$script"); data=""
  for a in "$@"; do
    [ "$prev" = --data ] && data=$a; [ "$prev" = --inputs ] && inputs=$a
    [ "$prev" = --skip ] && skip=$a; [ "$prev" = --bars ] && bars=$a; prev=$a; done
  want_d=$(sha "$data")
  if [ -f "$out" ] && node -e '
    const m = require(process.argv[1]).meta;
    process.exit(m.script_sha256 === process.argv[2] && m.data_sha256 === process.argv[3]
      && JSON.stringify(m.inputs) === JSON.stringify(JSON.parse(process.argv[4]))
      && Number(m.skip || 0) === Number(process.argv[5]) ? 0 : 1)' "$(pwd)/$out" "$want_s" "$want_d" "$inputs" "$skip" 2>/dev/null; then
    echo "  reuse $out (script ${want_s:0:12}…, data ${want_d:0:12}…)"
  else
    echo "  run   $out <- $script $*"
    node $VP/run_pinets.mjs --script "$script" "$@" --out "$out" > "${out%.json}.log" 2>&1 || { echo "  FAIL run_pinets ($out), see ${out%.json}.log"; return 1; }
  fi
}

echo "B1 · removed identifiers gone, S3 foundations present (static; comments stripped, strings masked)"
node -e '
const fs = require("fs");
const strip = (file, mask) => fs.readFileSync(file, "utf8").split("\n").map((l) => {
  let o = "", q = null;
  for (let i = 0; i < l.length; i++) { const c = l[i];
    if (q) { if (c === "\\") { o += mask ? "  " : c + (l[i + 1] || ""); i++; continue; }
      if (c === q) { q = null; o += c; } else o += mask ? " " : c; continue; }
    if (c === "\"" || c === "\x27") { q = c; o += c; continue; }
    if (c === "/" && l[i + 1] === "/") break; o += c; }
  return o; });
const raw = fs.readFileSync(process.argv[1], "utf8").split("\n");
const word = (id) => new RegExp("(^|[^A-Za-z0-9_])" + id + "(?![A-Za-z0-9_])");
const find = (code, id) => code.map((l, i) => (word(id).test(l) ? i + 1 : 0)).filter(Boolean);
const s3 = strip(process.argv[1], true), s2 = strip(process.argv[2], true);
const s3s = strip(process.argv[1], false), s2s = strip(process.argv[2], false).join("\n");
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
// Remove (S3 card)
for (const id of ["calcBars", "inCalc", "atrLen", "atrSlow", "G_ENG"]) {
  const h = find(s3, id); if (h.length) fail(`${id} left in code (lines ${h.join(",")})`);
  if (!find(s2, id).length) fail(`${id} was not in S2 code (vacuous entry)`); }
for (const t of ["Ledger Hit %", "Calculation Depth", "ATR Length"]) {
  if (s3s.join("\n").includes(t)) fail(`display string "${t}" left`);
  if (!s2s.includes(t)) fail(`display string "${t}" was not in S2`); }
// M02 literals (ARCH §4.1; ref_s3_atr.md §2 static checks 1-2)
const code = s3s.join("\n");
for (const lit of ["ta.atr(14)", "ta.tr(true)", "ta.rma(trB, 100)", "ta.atr(200)", "math.log(atr14 / atr100)"])
  if (!code.includes(lit)) fail(`missing ${lit}`);
const atrCalls = [...code.matchAll(/ta\.atr\(([^)]*)\)/g)].map((m) => m[1].trim());
if (atrCalls.some((a) => a !== "14" && a !== "200")) fail(`ta.atr with a non-literal length: ${atrCalls.join(", ")}`);
if (/ta\.tr(?!\()/.test(code)) fail("the ta.tr variable (ta.tr(false) on TradingView) is used");
// engine gate and E0
const gate = s3s.map((l, i) => [l.trimEnd(), i]).filter(([l]) => /^if barstate\.isconfirmed\b/.test(l));
if (gate.length !== 1 || gate[0][0] !== "if barstate.isconfirmed and dataOK") fail(`engine gate: ${JSON.stringify(gate.map((g) => g[0]))}`);
else { let j = gate[0][1] + 1; while (j < s3s.length && s3s[j].trim() === "") j++;
  if (s3s[j].trim() !== "s01.stepE0(H)") fail(`first engine statement is "${s3s[j].trim()}", not E0`); }
// last_bar_index only on the tailBar line; timenow only in f_delayedLive
const lbi = find(s3, "last_bar_index");
if (lbi.length !== 1 || !/^bool tailBar = /.test(s3s[lbi[0] - 1])) fail(`last_bar_index on code lines ${lbi.join(",")}`);
const tn = find(s3, "timenow"), dl = find(s3, "f_delayedLive");
if (tn.length !== 1 || !dl.length || tn[0] !== dl[0] + 1) fail(`timenow on code lines ${tn.join(",")} (f_delayedLive at ${dl.join(",")})`);
// section of every line
let sec = -1; const secOf = raw.map((l) => { const m = /^\/\/[^A-Za-z0-9]*§(\d\d)/.exec(l); if (m) sec = +m[1]; return sec; });
const secs = [...new Set(secOf.filter((s) => s >= 0))].sort((a, b) => a - b);
for (const s of [0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16, 17]) if (!secs.includes(s)) fail(`section marker §${String(s).padStart(2, "0")} missing`);
// §01 constant families
const consts = {}; s3s.forEach((l, i) => { const m = /^const\s+(?:int|float|string)\s+([A-Z][A-Za-z0-9_]*)\s*=\s*(.+)$/.exec(l.trim());
  if (m) consts[m[1]] = { v: m[2].trim(), sec: secOf[i] }; });
const fam = (re) => Object.keys(consts).filter((k) => re.test(k));
const notIn01 = Object.entries(consts).filter(([k, c]) => /^(NK|LV|ST_|KD_|SRC_|RC_|N_|DQ_)/.test(k) && c.sec !== 1).map(([k]) => k);
if (notIn01.length) fail(`constants outside §01: ${notIn01.join(",")}`);
for (const k of ["NK1", "NK2", "NK3", "NK4", "NKR", "LV1", "LV2", "LV3", "LV4", "LV5", "BAND_TXT", "GAP_ATR", "HOLE_MS", "WARM_BARS", "INTEG_RING"])
  if (!(k in consts)) fail(`constant ${k} missing`);
const st = fam(/^ST_/), kd = fam(/^KD_/), src = fam(/^SRC_/), rcb = fam(/^RC_/), nn = fam(/^N_/), dq = fam(/^DQ_/);
if (st.length !== 14 || new Set(st.map((k) => consts[k].v)).size !== 14) fail(`ST_: ${st.length} states (need 14 distinct)`);
const nv = nn.map((k) => +consts[k].v).sort((a, b) => a - b);
if (nv.length !== 20 || nv.some((v, i) => v !== i)) fail(`N_ codes: ${nv.join(",")} (need 0-19 once each)`);
if (dq.length !== 10 || new Set(dq.map((k) => consts[k].v)).size !== 10) fail(`DQ_: ${dq.length} states (need 10 distinct)`);
const rv = rcb.map((k) => +consts[k].v);
if (rv.some((v) => !(v > 0 && (v & (v - 1)) === 0)) || new Set(rv).size !== rv.length) fail("RC_ bits are not distinct powers of two");
if (kd.length < 9 || new Set(kd.map((k) => consts[k].v)).size !== kd.length) fail(`KD_: ${kd.length}`);
if (src.length < 15 || new Set(src.map((k) => consts[k].v)).size !== src.length) fail(`SRC_: ${src.length}`);
console.log(`  §01: ${st.length} ST_, ${kd.length} KD_, ${src.length} SRC_, ${rcb.length} RC_ bits, ${nn.length} N_ codes, ${dq.length} DQ_ states`);
// S3 interfaces (card "Interfaces")
const ifaces = ["atr14", "atr100", "atr200", "atrE", "lvr", "uBl", "tickVal", "assetClass", "tfGroup", "f_tau", "dataOK",
  "stdChart", "gapBar", "holeBar", "integFlag", "warm", "dqData", "dqChart", "f_tag", "f_fmtProb", "f_fmtNum", "f_dqSub",
  "f_delayedLive", "delayedLive", "M01State", "stepE0", "s01", "tailBar"];
const def = (id) => s3s.some((l) => new RegExp("^(?:var\\s+|varip\\s+)?(?:[A-Za-z0-9_<>.]+\\s+)?" + id + "\\s*(?:=|\\()").test(l.trim())
  || new RegExp("^(?:method |type )" + id + "\\b").test(l.trim()));
for (const id of ifaces) if (!def(id)) fail(`interface ${id} not defined`);
if (!find(s3, "integInH").length) fail("integInH not present");
console.log(`  sections present: ${secs.map((s) => String(s).padStart(2, "0")).join(" ")}; interfaces checked: ${ifaces.length + 1}`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S2" || rc=1

echo "Runs (S3 = $PINE sha256 $(sha $PINE | cut -c1-16)…)"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000)
ESL=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --skip 8786)
BTL=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --skip 122206)
pids=(); rr=0
run_if_stale $OUT/S3_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S3_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S3_BTC60.json $PINE "${BT[@]}" & pids+=($!)
for p in "${pids[@]}"; do wait $p || rr=1; done; pids=()
run_if_stale $OUT/S3_ES5_last8000.json $PINE "${ESL[@]}" & pids+=($!)
run_if_stale $OUT/S3_BTC60_last8000.json $PINE "${BTL[@]}" & pids+=($!)
for p in "${pids[@]}"; do wait $p || rr=1; done
[ $rr -eq 0 ] || { echo "a run failed; B2-B6 cannot be evaluated"; exit 1; }
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B2-B4 cannot be evaluated"; exit 1; }
PY="$PYB -I"

echo "References (ref_s3_atr.py sha256 $(sha $R/ref_s3_atr.py | cut -c1-16)…)"
for a in "NQ_1h 60 NQ" "ES_5m 5 ES --bars 8000" "ES_5m 5 ES --skip 8786" "BTC_1h 60 BTC --bars 8000" "BTC_1h 60 BTC --skip 122206"; do
  set -- $a; d=$1 tf=$2 sym=$3; shift 3
  $PY $R/ref_s3_atr.py --data $d --tf $tf --symbol $sym "$@" > /dev/null 2>&1 || { echo "  FAIL ref_s3_atr.py --data $d $*"; rr=1; }
done
[ $rr -eq 0 ] || { echo "a reference failed; B2-B4 cannot be evaluated"; exit 1; }

echo "B2 · parity with ref_s3_atr.py (atr14, atr100, lvr: 1e-9·max(1,|x|) from bar 100; GAP flag, dataOK, tau exact)"
b2=0
P="PARITY S3"
for row in "S3_NQ60:ref_s3_atr_NQ_1h:lvr" "S3_ES5:ref_s3_atr_ES_5m_b8000:lvr" "S3_ES5_last8000:ref_s3_atr_ES_5m_s8786:lvr" \
           "S3_BTC60:ref_s3_atr_BTC_1h_b8000:lvr_p10" "S3_BTC60_last8000:ref_s3_atr_BTC_1h_s122206:lvr"; do
  IFS=: read -r run ref lv <<< "$row"
  $PY $R/compare_pinets.py --pinets $OUT/$run.json --ref $R/out/$ref.csv.gz \
    --map "$P ATR14 [L2]=atr14" --map "$P ATR100 [L2]=atr100" --map "$P lvr [L2]=$lv" --map "$P GAP flag [L3]=gapBar" \
    --map "$P dataOK [L2]=dataOK" --map "$P tau [L2]=tau" --exact gapBar,dataOK,tau \
    --report $OUT/${run/S3_/S3_parity_}.md > $OUT/${run/S3_/S3_parity_}.txt 2>&1; e=$?
  echo "  [$run vs $ref, lvr column $lv] exit $e: $(grep -m1 '^VERDICT' $OUT/${run/S3_/S3_parity_}.txt)"
  grep -E '^\s*\[(OK |BAD|FAIL)' $OUT/${run/S3_/S3_parity_}.txt | sed -E 's/^\s*/      /; s/ \(tol|exact/&/' | cut -c1-200
  [ $e -eq 0 ] || b2=1
done
[ $b2 -eq 0 ] && echo "B2: PASS" || { echo "B2: FAIL"; rc=1; }

echo "B3 · GAP flags on the E5 R10.2 CME roll bars (reported; exit 0 = every listed bar agrees with the reference)"
b3=0
for row in "S3_NQ60:ref_s3_atr_NQ_1h:NQ60" "S3_ES5_last8000:ref_s3_atr_ES_5m_s8786:ES5"; do
  IFS=: read -r run ref tag <<< "$row"
  $PY $R/ref_s3_atr.py rolls --pinets $OUT/$run.json --ref $R/out/$ref.csv.gz --gap-title "$P GAP flag [L3]" \
    --atr-title "$P ATR14 [L2]" --report $OUT/S3_gap_rolls_$tag.md > $OUT/S3_gap_rolls_$tag.txt 2>&1; e=$?
  echo "  [$run] exit $e"; sed 's/^/      /' $OUT/S3_gap_rolls_$tag.txt | tail -12
  [ $e -eq 0 ] || b3=1
done
[ $b3 -eq 0 ] && echo "B3: PASS" || { echo "B3: FAIL"; rc=1; }

echo "B4 · HOLE == (dtMin - tf > 240) on every bar; integInH == integ_in_h(GAP | HOLE, 30) on every dataOK bar"
$PY -c "
import json, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
import ref_s3_atr as r
ok = True
def first(ix):
    return '' if not len(ix) else ' (first bar %d)' % ix[0]
for spec in sys.argv[3:]:
    run, tf = spec.split(':')
    d = json.load(open('%s/%s.json' % (sys.argv[2], run)))
    t = np.asarray(d['times'], dtype=np.float64)
    pl = d['plots']
    col = lambda name: np.array([np.nan if v is None else float(v) for v in pl[name]])
    hole, gap = col('PARITY S3 HOLE flag [L3]'), col('PARITY S3 GAP flag [L3]')
    inh, dok = col('PARITY S3 integInH [L3]'), col('PARITY S3 dataOK [L2]')
    dt = r.dt_min(t)
    exp_h = np.where(np.isnan(dt), False, dt - r.tf_ms_of(tf) / 60000.0 > 240.0)
    mh = np.flatnonzero((hole == 1) != exp_h)
    exp_i = r.integ_in_h((gap == 1) | exp_h, 30)
    on = dok == 1
    mi = np.flatnonzero(on & ((inh == 1) != exp_i))
    print('  [%s] %d bars: HOLE %d expected, %d flagged, %d mismatches%s; integInH on %d of %d dataOK bars, %d mismatches%s; GAP bars %d'
          % (run, len(t), exp_h.sum(), (hole == 1).sum(), len(mh), first(mh), (on & (inh == 1)).sum(), on.sum(), len(mi), first(mi), (gap == 1).sum()))
    ok = ok and not len(mh) and not len(mi)
print('B4: PASS' if ok else 'B4: FAIL')
sys.exit(0 if ok else 1)" "$(pwd)/$R" "$(pwd)/$OUT" S3_NQ60:60 S3_ES5:5 S3_ES5_last8000:5 S3_BTC60:60 S3_BTC60_last8000:60 || rc=1

echo "B5 · PARITY S2 DOL Price equals DOL Price on every bar (NQ 1h, ES 5m, BTC 1h)"
node -e '
let ok = true;
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const r = require(`${process.argv[1]}/S3_${t}.json`), p = r.plots;
  const a = p["DOL Price"], b = p["PARITY S2 DOL Price"];
  if (!a || !b) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  let mm = 0, first = -1, set = 0;
  for (let i = 0; i < a.length; i++) { if (a[i] !== b[i]) { mm++; if (first < 0) first = i; } if (a[i] !== null) set++; }
  console.log(`  [${t}] ${a.length} bars, DOL Price set on ${set}: ${mm} mismatches${first >= 0 ? " (first bar " + first + ")" : ""}`);
  if (mm) ok = false;
}
console.log(ok ? "B5: PASS" : "B5: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B6 · PineTS ms/bar, S3 against S2 (reported, not gated; the S3 engine runs on every bar, S2's on the last 5000)"
for t in NQ60 ES5 BTC60 ES5_last8000 BTC60_last8000; do
  s3=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S3_$t.log 2>/dev/null)
  s2=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S2_$t.log 2>/dev/null)
  f() { [ -n "$1" ] && awk -v s="$1" 'BEGIN { split(s, a, " "); printf "%.2f ms/bar (%s bars, %s ms)", a[4] / a[1], a[1], a[4] }' || printf "no log"; }
  echo "  [$t] S3 $(f "$s3"); S2 $(f "$s2")"
done
echo "B6: REPORTED"

echo "B7 · validator: 0 errors and no new error or warning against S2"
node $VP/validate.cjs --json $OUT/S3_val_s2.json --quiet $S2 > /dev/null
node $VP/validate.cjs --json $OUT/S3_val_s3.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S2: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S3: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S2 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S2 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B7: PASS" : "B7: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S3_val_s2.json" "$(pwd)/$OUT/S3_val_s3.json" || rc=1
echo "B8 · §04 helpers on fixed arguments (S3 review; probes/s3_helpers.pine appended in PineTS, NQ 1h first 600 bars):"
echo "     asset class 𝒞 root sets only for futures (card; MATH F-05; E12 R10 pass 2), f_tfGroup, f_tag, f_fmtProb, f_fmtNum,"
echo "     f_dqSub; the chart's own class on NQ1! (EQIDX) and on a stock whose root is CL (OTHER, r10c_sym_stock_cl.json)"
PR=$P5/probes/s3_helpers.pine; SCL=apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_stock_cl.json; b8=0
for row in "NQ:--symbol NQ:1" "STOCK_CL:--symbol-info $SCL:0"; do
  IFS=: read -r tag sym want <<< "$row"
  if node $VP/run_pinets.mjs --script $PINE --data $DATA/NQ_1h.csv.gz --tf 60 $sym --agg session --bars 600 --append $PR \
       --out $OUT/S3_probe_$tag.json > $OUT/S3_probe_$tag.log 2>&1; then
    node -e '
const fs = require("fs"); const [file, probe, want, tag] = process.argv.slice(1);
const j = require(file), p = j.plots, ks = Object.keys(p).filter((k) => k.startsWith("PROBE "));
const nProbe = (fs.readFileSync(probe, "utf8").match(/^plot\(/gm) || []).length;
let bad = 0;
if (ks.length !== nProbe) { console.log(`  [${tag}] FAIL ${ks.length} PROBE plots in the output, ${nProbe} in the probe`); bad++; }
const nw = (j.warnings || []).reduce((s, x) => s + x.count, 0); if (nw) { console.log(`  [${tag}] FAIL ${nw} runtime warnings`); bad++; }
for (const k of ks) {
  const w = k === "PROBE VALUE assetClass" ? Number(want) : 1, n = p[k].filter((v) => v !== w).length;
  if (n) { console.log(`  [${tag}] FAIL ${k}: ${n} of ${p[k].length} bars differ from ${w} (values ${JSON.stringify([...new Set(p[k])])})`); bad++; } }
console.log(`  [${tag}] ${ks.length} probe rows on ${j.times.length} bars, chart assetClass expected ${want}: ${bad ? "FAIL" : "ok"}`);
process.exit(bad ? 1 : 0);' "$(pwd)/$OUT/S3_probe_$tag.json" "$(pwd)/$PR" "$want" "$tag" || b8=1
  else echo "  [$tag] FAIL run_pinets (see $OUT/S3_probe_$tag.log)"; b8=1; fi
done
[ $b8 -eq 0 ] && echo "B8: PASS" || { echo "B8: FAIL"; rc=1; }
exit $rc
