#!/usr/bin/env bash
# S4 behavioural acceptance (BUILD_PLAN S4 "M13 HTF requests and trading styles"; ARCH §16.1, §17.2; MATH F-26), run by
# step_gate.sh 4 from the repository root. S3 = snapshots/S3.pine. The G4 runs (out/S4_NQ60.json, S4_ES5.json,
# S4_BTC60.json) are reused; the reference is ref/ref_s4_htf_levels.py (usage card ref/ref_s4_htf_levels.md).
#   B1 static (comments stripped, strings masked): the S3 identifiers that S4 replaces are gone and each existed in S3;
#      no timeframe.change and no ta.change(time(...)); the 8 request calls R1-R8 all sit in §08 with lookahead_on on
#      every request.security, R4-R6 read [high[1], low[1], time[1]] and R8 [close[1], high[1], low[1], time[1]], R7 is
#      request.security_lower_tf without f_tfSafe; f_structure returns 12 [1]-shifted outputs, f_htfFvg 5 shifted ones,
#      f_ctxS 13 and f_ctxH 18 elements ending in time[1]; the validity flags okH/okS/okE (chart context) and the
#      D/W/M level ternaries (above: request; equal: the chart's own [1]; below: na); the new-period flags from the
#      requests' time[1] with the na -> value step excluded; q_k and s_k; the Trading Style input and HTF_P = 3 on the
#      three context requests; f_changedT copies its argument (B9); R7's outputs are not read anywhere yet (L-REQ: §13
#      only, S6); the S4 interfaces exist; §08 exists and §09 does not yet (S6); lint L-REQ reports 8 unique calls and
#      60 tuple elements.
#   B2 (card) parity with ref_s4_htf_levels.py, exact on every bar (warm-up 0): PDH/PDL/PWH/PWL/PMH/PML, new D/W/M,
#      new HTF (= newD) and new STF (= new_240) on NQ 1h (all), ES 5m (first 8,000 and the remaining 8,786 bars), BTC 1h
#      (first 8,000) and GC 1h; the EQUAL branch on NQ D (levels and D/W/M flags). Row coverage: each row plot is
#      in {-1, 0, 1} or na, has no na after its first value, and the EXE row is na throughout when EXE = the chart TF.
#   B3 (card "styles") the ladder against the reference's extra timeframes: Swing on NQ 1h (W / D / 240), Scalping on
#      NQ 1h with auto-fit (D / 240 / 60, EXE = chart) and without (60 / 15 / 5: every row at or below the chart,
#      so all rows na and no HTF/STF flag), Scalping on ES 5m (60 / 15 / 5) and Custom on ES 5m (240 / 60 / 15).
#   B4 (card G5 "cuts inside 240/D/W bars") probes/s4_cuts.py confirms each cut is strictly inside a 240, D and W bar
#      with the leak visible, then repaint_test --mode prefix --cuts on NQ 1h and GC 1h: IDENTICAL on DOL Price and
#      the 14 S4 plots.
#   B5 leak controls for B4: the same cuts with R4 unshifted ([high, low, time]) at D and at 240, and R5 unshifted at
#      W, each built by one sed substitution: every control must DIFFER at every cut (exit 1).
#   B6 provider bookkeeping: 0 missing timeframes and 0 unknown tickers on every intraday run (BTC included);
#      the D chart's R7 "60" request is reported (PineTS has no lower-TF data there; ignore_invalid_timeframe).
#   B7 regression: "PARITY S2 DOL Price" equals "DOL Price" on every bar of the S4 G4 runs (gated). DOL Price against
#      S3 is reported, and against S3 with only the f_changedT local copy applied (snapshot S3 + the B9 fix), which
#      separates the PineTS defect's share of the difference from S4's own changes.
#   B8 (reported) PineTS ms/bar of S4 against S3's G4 runs.
#   B9 validator: 0 errors and no error or warning that S3 did not have; the f_changedT probe (probes/s4_fchanged.pine,
#      NQ 1h first 600 bars): the S4 form equals the global-scope expression on every bar (gated), the S0-S3 form is
#      reported (it differs while the PineTS 0.13.1 defect exists).
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S3=$P5/snapshots/S3.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: (re)run run_pinets.mjs unless OUT.json already holds a run of SCRIPT's content
# on the same data file with the same inputs JSON, the same --skip and (when given) the same --bars end index.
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
      && Number(m.skip || 0) === Number(process.argv[5])
      && (process.argv[6] === "" || Number(m.bars) + Number(m.skip || 0) === Number(process.argv[6])) ? 0 : 1)' \
      "$(pwd)/$out" "$want_s" "$want_d" "$inputs" "$skip" "$bars" 2>/dev/null; then
    echo "  reuse $out (script ${want_s:0:12}…, data ${want_d:0:12}…)"
  else
    echo "  run   $out <- $script $*"
    node $VP/run_pinets.mjs --script "$script" "$@" --out "$out" > "${out%.json}.log" 2>&1 || { echo "  FAIL run_pinets ($out), see ${out%.json}.log"; return 1; }
  fi
}

echo "B1 · S4 static checks (comments stripped, strings masked; ARCH §16.1, §17.2; ref_s4_htf_levels.md §2 static checks)"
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
const word = (id) => new RegExp("(^|[^A-Za-z0-9_.])" + id + "(?![A-Za-z0-9_])");
const find = (code, id) => code.map((l, i) => (word(id).test(l) ? i + 1 : 0)).filter(Boolean);
const s4 = strip(process.argv[1], true), s3 = strip(process.argv[2], true), s4s = strip(process.argv[1], false);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
// section of every line
let sec = -1; const secOf = raw.map((l) => { const m = /^\/\/[^A-Za-z0-9]*§(\d\d)/.exec(l); if (m) sec = +m[1]; return sec; });
const secs = [...new Set(secOf.filter((s) => s >= 0))].sort((a, b) => a - b);
for (const s of [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17]) if (!secs.includes(s)) fail(`section marker §${String(s).padStart(2, "0")} missing`);
if (secs.includes(9)) fail("§09 exists already (S6 builds it)");
// identifiers S4 replaces (the old MTF requests, fresh reads, timeframe.change trackers, separate HTF FVG request,
// D/W fold, mode/fit inputs, tf N/A flags, f_tfClosed, biasLen)
const gone = ["biasLen", "f_tfClosed", "htfDone", "htfBiasT", "htfBiasN", "pdHx", "pwHx", "pdFirst", "pdHv", "aPDH",
  "htfFvgOK", "hfDir", "modeIn", "fitK", "tfNaH", "tfNaS", "G_MODE"];
for (const id of gone) { const h = find(s4, id); if (h.length) fail(`${id} left in code (lines ${h.join(",")})`);
  if (!find(s3, id).length) fail(`${id} was not in S3 code (vacuous entry)`); }
const code = s4.join("\n"), codeS = s4s.join("\n");
if (/timeframe\.change\s*\(/.test(code)) fail("timeframe.change in code (flags must come from the requests time[1])");
if (/ta\.change\s*\(\s*time\s*\(/.test(code)) fail("ta.change(time(...)) in code");
if (!/timeframe\.change\s*\(/.test(s3.join("\n"))) fail("S3 had no timeframe.change (vacuous check)");
// the requests
const req = s4.map((l, i) => [l, i]).filter(([l]) => /request\.(security|security_lower_tf)\s*\(/.test(l));
if (req.length !== 8) fail(`${req.length} request calls (need 8)`);
const outside = req.filter(([, i]) => secOf[i] !== 8).map(([, i]) => i + 1);
if (outside.length) fail(`request calls outside §08: lines ${outside.join(",")}`);
for (const [l, i] of req) if (/request\.security\s*\(/.test(l) && !/lookahead\s*=\s*barmerge\.lookahead_on/.test(l)) fail(`line ${i + 1}: request.security without lookahead_on`);
for (const tf of ["D", "W", "M"]) {
  const re = new RegExp("request\\.security\\(syminfo\\.tickerid, f_tfSafe\\(\"" + tf + "\"\\), \\[high\\[1\\], low\\[1\\], time\\[1\\]\\], lookahead = barmerge\\.lookahead_on\\)");
  if (s4s.filter((l) => re.test(l)).length !== 1) fail(`R4-R6: the ${tf} request is not exactly [high[1], low[1], time[1]] with lookahead_on`); }
if (!s4s.some((l) => /^\[refC, refH, refL, refT\] = request\.security\(refSym, timeframe\.period, \[close\[1\], high\[1\], low\[1\], time\[1\]\], lookahead = barmerge\.lookahead_on, ignore_invalid_symbol = true\)$/.test(l.trim()))) fail("R8 form");
const r7 = s4s.filter((l) => /request\.security_lower_tf\(/.test(l));
if (r7.length !== 1 || /f_tfSafe/.test(r7[0]) || !/\[ltfH, ltfL, ltfT\] = request\.security_lower_tf\(syminfo\.tickerid, ltfTf, \[high, low, time\]/.test(r7[0])) fail("R7 form");
for (const [tf, fn, n] of [["tfH", "f_ctxH\\(HTF_P, fvgMin, dispMult\\)", 18], ["tfS", "f_ctxS\\(HTF_P\\)", 13], ["tfE", "f_ctxS\\(HTF_P\\)", 13]]) {
  const re = new RegExp("^\\[([^\\]]+)\\] = request\\.security\\(syminfo\\.tickerid, f_tfSafe\\(" + tf + "\\), " + fn + ", lookahead = barmerge\\.lookahead_on\\)");
  const m = s4s.map((l) => re.exec(l.trim())).filter(Boolean);
  if (m.length !== 1) { fail(`R1-R3: the ${tf} request is missing or not ${fn.replace(/\\/g, "")} with lookahead_on`); continue; }
  const names = m[0][1].split(",").map((x) => x.trim());
  if (names.length !== n) fail(`${tf}: ${names.length} tuple names (need ${n})`); }
const cHTFP = /^const int\s+HTF_P\s*=\s*3\b/m.test(codeS); if (!cHTFP) fail("const int HTF_P = 3 missing");
// function bodies
const body = (name) => { const i = s4s.findIndex((l) => new RegExp("^" + name + "\\(").test(l)); if (i < 0) return null;
  const b = []; for (let j = i + 1; j < s4s.length && (/^\s/.test(s4s[j]) || s4s[j].trim() === ""); j++) if (s4s[j].trim()) b.push(s4s[j].trim()); return b; };
const tuple = (line) => { const m = /^\[(.*)\]$/.exec(line || ""); return m ? m[1].split(",").map((x) => x.trim()) : []; };
const fs_ = body("f_structure"), fv = body("f_htfFvg"), cs = body("f_ctxS"), ch = body("f_ctxH"), fc = body("f_changedT");
const rs = tuple(fs_ && fs_[fs_.length - 1]);
if (rs.length !== 12 || rs.some((x) => !/\[1\]$/.test(x))) fail(`f_structure returns ${rs.length} elements (${rs.join(", ")}); need 12, each [1]-shifted`);
const rv = tuple(fv && fv[fv.length - 1]);
if (rv.length !== 5 || rv.some((x) => !/\[[12]\]$/.test(x))) fail(`f_htfFvg returns ${rv.length} elements; need 5, each shifted`);
const rcs = tuple(cs && cs[cs.length - 1]), rch = tuple(ch && ch[ch.length - 1]);
if (rcs.length !== 13 || rcs[12] !== "time[1]") fail(`f_ctxS returns ${rcs.length} elements ending in ${rcs[rcs.length - 1]}`);
if (rch.length !== 18 || rch[17] !== "time[1]") fail(`f_ctxH returns ${rch.length} elements ending in ${rch[rch.length - 1]}`);
if (!fc || fc.length !== 2 || fc[0] !== "int u = t" || fc[1] !== "not na(u) and (na(u[1]) or u != u[1])") fail(`f_changedT body: ${JSON.stringify(fc)}`);
// validity flags (chart context) and calendar levels
for (const k of ["H", "S", "E"]) if (!s4s.some((l) => new RegExp("^bool\\s+ok" + k + "\\s*=\\s*timeframe\\.in_seconds\\(tf" + k + "\\)\\s*>\\s*chSec$").test(l.trim()))) fail(`ok${k} is not timeframe.in_seconds(tf${k}) > chSec`);
for (const [p, tf] of [["pd", "D"], ["pw", "W"], ["pm", "M"]]) for (const [f, src, own] of [["H", "Req", "high"], ["L", "Req", "low"], ["T", "Req", "time"]]) {
  const v = p + f, rq = p[1].toLowerCase() + "Req" + f;
  const re = new RegExp("^(?:float|int)\\s+" + v + "\\s*=\\s*chSec < sec" + tf + " \\? " + rq + " : chSec == sec" + tf + " \\? " + own + "\\[1\\] : na$");
  if (!s4s.some((l) => re.test(l.trim()))) fail(`${v}: not the validity ternary (above: ${rq}; equal: ${own}[1]; below: na)`); }
for (const [f, t] of [["newD", "pdT"], ["newW", "pwT"], ["newM", "pmT"]])
  if (!s4s.some((l) => l.trim() === `bool ${f}${" ".repeat(Math.max(1, 7 - f.length))}= not na(${t}) and not na(${t}[1]) and ${t} != ${t}[1]`)) fail(`${f}: not the time[1] change of ${t}`);
for (const [f, ok, t] of [["newHTF", "okH", "htfT"], ["newSTF", "okS", "stfT"], ["newEXE", "okE", "exeT"]])
  if (!s4s.some((l) => l.trim() === `bool ${f} = ${ok} and not na(${t}) and not na(${t}[1]) and ${t} != ${t}[1]`)) fail(`${f}: not ${ok} and the time[1] change of ${t}`);
for (const [k, b, t] of [["H", "htf", "tfH"], ["S", "stf", "tfS"], ["E", "exe", "tfE"]]) {
  const q = s4s.find((l) => new RegExp("^int\\s+q" + k + "\\s*=").test(l.trim())) || "";
  for (const need of ["ok" + k, "not na(" + b + "Bias)", "not na(" + b + "PvH)", "not na(" + b + "PvL)", "age" + k + " <= math.ceil(HTF_AGE * timeframe.in_seconds(" + t + ") / chSec)"])
    if (!q.includes(need)) fail(`q${k} lacks "${need}"`);
  const s = s4s.find((l) => new RegExp("^int\\s+s" + k + "\\s*=").test(l.trim())) || "";
  if (!s.includes(`q${k} == 1 ? (${b}Bias != 0 ? ${b}Bias : nz(${b}IB)) : 0`)) fail(`s${k} form`);
  if (!s4s.some((l) => new RegExp("^int\\s+age" + k + "\\s*=\\s*ta\\.barssince\\(f_changedT\\(" + b + "T\\)\\)$").test(l.trim()))) fail(`age${k} form`); }
// Trading Style
const st = s4s.find((l) => /^string\s+styleIn\s*=\s*input\.string\(/.test(l.trim())) || "";
if (!st.includes("input.string(\"Day Trading\", \"Trading Style\", options = [\"Day Trading\", \"Scalping\", \"Swing\", \"Custom\"]")) fail("Trading Style input (default Day Trading; Day Trading / Scalping / Swing / Custom)");
// R7 outputs read nowhere yet (ARCH §16.1: only in §13, from S6); R8 outputs reported
for (const id of ["ltfH", "ltfL", "ltfT"]) { const h = find(s4, id); if (h.length !== 1) fail(`${id} is read (lines ${h.join(",")}); R7 is read only in §13, from S6`); }
const r8 = ["refC", "refH", "refL", "refT"].map((id) => `${id} ${find(s4, id).length - 1}`);
// interfaces (card "Interfaces")
const ifaces = ["okH", "okS", "okE", "tfH", "tfS", "tfE", "styleRung", "rung", "chSec", "qH", "qS", "qE", "sH", "sS", "sE",
  "pdH", "pdL", "pdT", "pwH", "pwL", "pwT", "pmH", "pmL", "pmT", "newD", "newW", "newM", "newHTF", "newSTF", "newEXE",
  "htfProtH", "htfProtL", "stfProtH", "stfProtL", "exeProtH", "exeProtL", "htfRH", "htfRL", "stfRH", "stfRL", "exeRH", "exeRL",
  "ltfH", "ltfL", "ltfT", "refC", "refH", "refL", "refT", "newHtfPvH", "newHtfPvL", "newStfPvH", "newStfPvL", "hfNew",
  "f_ctxS", "f_ctxH", "f_changedT", "HTF_P", "HTF_AGE"];
const def = (id) => s4s.some((l) => { const t = l.trim();
  return new RegExp("^(?:const\\s+)?(?:var\\s+|varip\\s+)?(?:[A-Za-z0-9_<>.]+\\s+)?" + id + "\\s*(?:=|\\()").test(t)
    || (/^\[[^\]]*\]\s*=/.test(t) && new RegExp("^\\[(?:[^\\]]*,\\s*)?" + id + "\\s*[,\\]]").test(t)); });
for (const id of ifaces) if (!def(id)) fail(`interface ${id} not defined`);
if (!/"N\/A"/.test(codeS)) fail("the table has no \"N/A\" text for q_k = 0");
console.log(`  sections: ${secs.map((s) => String(s).padStart(2, "0")).join(" ")}; ${req.length} request calls in §08; ${gone.length} S3 identifiers gone; ${ifaces.length} interfaces; R8 reads (beyond the request): ${r8.join(", ")}`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S3" || rc=1
LREQ=$(bash $P5/lint_apex.sh --step 4 --max-show 0 $PINE 2>&1)
if printf '%s\n' "$LREQ" | grep -q 'request\.\* calls: 8 (8 unique; 60 tuple elements' && printf '%s\n' "$LREQ" | grep -qE '^\s*L-REQ\s+BLOCK\s+0 finding'; then
  echo "  lint L-REQ: $(printf '%s\n' "$LREQ" | grep -oE 'request\.\* calls: [^|]*$' | head -1) - pass"
else echo "  FAIL lint L-REQ line: $(printf '%s\n' "$LREQ" | grep -E 'request\.\*|L-REQ' | head -2 | tr '\n' ' ')"; rc=1; fi

echo "Runs (S4 = $PINE sha256 $(sha $PINE | cut -c1-16)…)"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000)
ESS=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --skip 8000)
GC=(--data $DATA/GC_1h.csv.gz --tf 60 --symbol GC)
NQD=(--data $DATA/NQ_1D.csv.gz --tf D --symbol NQ)
NQB=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --bars 3000)
ESB=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000)
S3FIX=$OUT/S4_s3fix.pine
# snapshot S3 with only the f_changedT local copy applied (B7 attribution)
perl -0pe 's/(f_changedT\(int t\) =>\n)    not na\(t\) and \(na\(t\[1\]\) or t != t\[1\]\)\n/$1    int u = t\n    not na(u) and (na(u[1]) or u != u[1])\n/' $S3 > $S3FIX
nfix=$(diff $S3 $S3FIX | grep -c '^[<>]')
[ "$nfix" -eq 3 ] || { echo "  FAIL building $S3FIX ($nfix changed lines, need 1 removed + 2 added)"; rc=1; }
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S4_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S4_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S4_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S4_ES5_s8000.json $PINE "${ESS[@]}" & pids+=($!)
wave
run_if_stale $OUT/S4_GC60.json $PINE "${GC[@]}" & pids+=($!)
run_if_stale $OUT/S4_NQD.json $PINE "${NQD[@]}" & pids+=($!)
run_if_stale $OUT/S4_sty_swing_NQ60.json $PINE "${NQB[@]}" --inputs '{"Trading Style":"Swing"}' & pids+=($!)
run_if_stale $OUT/S4_sty_scalpfit_NQ60.json $PINE "${NQB[@]}" --inputs '{"Trading Style":"Scalping"}' & pids+=($!)
wave
run_if_stale $OUT/S4_sty_scalpnofit_NQ60.json $PINE "${NQB[@]}" --inputs '{"Trading Style":"Scalping","Auto-Fit to Chart Timeframe":false}' & pids+=($!)
run_if_stale $OUT/S4_sty_scalp_ES5.json $PINE "${ESB[@]}" --inputs '{"Trading Style":"Scalping"}' & pids+=($!)
run_if_stale $OUT/S4_sty_custom_ES5.json $PINE "${ESB[@]}" --inputs '{"Trading Style":"Custom"}' & pids+=($!)
run_if_stale $OUT/S4_s3fix_NQ60.json $S3FIX "${NQ[@]}" & pids+=($!)
wave
run_if_stale $OUT/S4_s3fix_ES5.json $S3FIX "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S4_s3fix_BTC60.json $S3FIX "${BT[@]}" & pids+=($!)
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B9 cannot be evaluated"; exit 1; }
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B2-B4 cannot be evaluated"; exit 1; }
PY="$PYB -I"

echo "References (ref_s4_htf_levels.py sha256 $(sha $R/ref_s4_htf_levels.py | cut -c1-16)…)"
while read -r stem args; do
  [ -f $R/out/$stem.csv.gz ] && [ $R/out/$stem.csv.gz -nt $R/ref_s4_htf_levels.py ] && [ $R/out/$stem.csv.gz -nt $R/refcommon.py ] && { echo "  reuse $stem"; continue; }
  echo "  ref   $stem <- $args"
  eval "$PY $R/ref_s4_htf_levels.py $args" > /dev/null 2>&1 || { echo "  FAIL ref_s4_htf_levels.py $args"; rr=1; }
done <<'EOF'
ref_s4_htf_levels_NQ_1h --data NQ_1h
ref_s4_htf_levels_ES_5m_b8000 --data ES_5m --bars 8000
ref_s4_htf_levels_ES_5m_s8000 --data ES_5m --skip 8000
ref_s4_htf_levels_BTC_1h_b8000 --data BTC_1h --bars 8000
ref_s4_htf_levels_GC_1h --data GC_1h
ref_s4_htf_levels_NQ_1D --data NQ_1D
ref_s4_htf_levels_NQ_1h_b3000 --data NQ_1h --bars 3000
ref_s4_htf_levels_ES_5m_b4000_x15 --data ES_5m --bars 4000 --params '{"extra_tfs": ["240","60","15"]}' --out apex/APEX_TESTS/phase5/ref/out/ref_s4_htf_levels_ES_5m_b4000_x15.csv.gz
EOF
[ $rr -eq 0 ] || { echo "a reference failed; B2-B4 cannot be evaluated"; exit 1; }

P="PARITY S4"
LV=(--map "$P PDH [L1]=pdH" --map "$P PDL [L1]=pdL" --map "$P PWH [L1]=pwH" --map "$P PWL [L1]=pwL" --map "$P PMH [L1]=pmH" --map "$P PML [L1]=pmL"
    --map "$P new D [L1]=newD" --map "$P new W [L1]=newW" --map "$P new M [L1]=newM")
LVX=pdH,pdL,pwH,pwL,pmH,pmL,newD,newW,newM
# parity RUN REF TAG [extra --map / --exact args]: compare_pinets, exact on every bar (warm-up 0)
parity() {
  local run=$1 ref=$2 tag=$3; shift 3
  $PY $R/compare_pinets.py --pinets $OUT/$run.json --ref $R/out/$ref.csv.gz "${LV[@]}" "$@" --warmup 0 \
    --report $OUT/S4_parity_$tag.md > $OUT/S4_parity_$tag.txt 2>&1; local e=$?
  echo "  [$run vs $ref] exit $e: $(grep -m1 '^VERDICT' $OUT/S4_parity_$tag.txt)"
  grep -E '^\s*\[(OK |BAD|FAIL)' $OUT/S4_parity_$tag.txt | sed -E 's/^\s*/      /' | cut -c1-160
  return $e
}
# rows RUN SPEC...: SPEC = TITLE:want with want "na" (na on every bar), "set" (a value on some bar, none na after the
# first, every value in {-1, 0, 1}), "any" (as set, but all-na allowed), "0" (a flag that is 0 on every bar)
rows() {
  node -e '
const [file, ...specs] = process.argv.slice(1); const j = require(file), p = j.plots; let bad = 0; const out = [];
for (const s of specs) { const i = s.lastIndexOf(":"), t = s.slice(0, i), w = s.slice(i + 1), v = p[t];
  if (!v) { out.push(`${t}: MISSING`); bad++; continue; }
  const first = v.findIndex((x) => x !== null), gaps = first < 0 ? 0 : v.slice(first).filter((x) => x === null).length;
  const vals = [...new Set(v.filter((x) => x !== null))].sort(), sum = v.reduce((a, x) => a + (x || 0), 0);
  let ok;
  if (w === "na") ok = first < 0; else if (w === "0") ok = sum === 0 && first === 0 && gaps === 0;
  else ok = gaps === 0 && vals.every((x) => x === -1 || x === 0 || x === 1) && (w === "any" || first >= 0);
  if (!ok) bad++;
  out.push(`${t.replace("PARITY S4 ", "")} ${w}: ${ok ? "ok" : "FAIL"} (first ${first}, na after first ${gaps}, values ${JSON.stringify(vals)}${/new /.test(t) ? ", sum " + sum : ""})`); }
console.log("      " + out.join("\n      ")); process.exit(bad ? 1 : 0);' "$(pwd)/$OUT/$1.json" "${@:2}"
}
RH="$P HTF row [L4]"; RS="$P STF row [L4]"; RE="$P EXE row [L4]"

echo "B2 · parity with ref_s4_htf_levels.py (levels, new D/W/M, new HTF = newD, new STF = new_240: exact on every bar) and row coverage"
b2=0
DAY=(--map "$P new HTF [L1]=newD" --map "$P new STF [L1]=new_240" --exact $LVX,new_240)
parity S4_NQ60 ref_s4_htf_levels_NQ_1h NQ60 "${DAY[@]}" || b2=1
parity S4_ES5 ref_s4_htf_levels_ES_5m_b8000 ES5 "${DAY[@]}" || b2=1
parity S4_ES5_s8000 ref_s4_htf_levels_ES_5m_s8000 ES5_s8000 "${DAY[@]}" || b2=1
parity S4_BTC60 ref_s4_htf_levels_BTC_1h_b8000 BTC60 "${DAY[@]}" || b2=1
parity S4_GC60 ref_s4_htf_levels_GC_1h GC60 "${DAY[@]}" || b2=1
parity S4_NQD ref_s4_htf_levels_NQ_1D NQD --exact $LVX || b2=1
echo "  row coverage (Day Trading: HTF D, STF 240, EXE 60; EXE = the chart TF on the 1h charts)"
for r in S4_NQ60:na S4_BTC60:na S4_GC60:na S4_ES5:set S4_ES5_s8000:set; do
  echo "    [${r%%:*}]"; rows ${r%%:*} "$RH:set" "$RS:set" "$RE:${r##*:}" || b2=1; done
[ $b2 -eq 0 ] && echo "B2: PASS" || { echo "B2: FAIL"; rc=1; }

echo "B3 · trading styles against the reference's extra timeframes (NQ 1h first 3,000 bars; ES 5m first 4,000 bars)"
b3=0
parity S4_sty_swing_NQ60 ref_s4_htf_levels_NQ_1h_b3000 sty_swing_NQ60 --map "$P new HTF [L1]=newW" --map "$P new STF [L1]=newD" --exact $LVX || b3=1
echo "    rows (HTF W, STF D, EXE 240)"; rows S4_sty_swing_NQ60 "$RH:any" "$RS:set" "$RE:set" || b3=1
parity S4_sty_scalpfit_NQ60 ref_s4_htf_levels_NQ_1h_b3000 sty_scalpfit_NQ60 --map "$P new HTF [L1]=newD" --map "$P new STF [L1]=new_240" --exact $LVX,new_240 || b3=1
echo "    rows (auto-fit: HTF D, STF 240, EXE 60 = chart)"; rows S4_sty_scalpfit_NQ60 "$RH:set" "$RS:set" "$RE:na" || b3=1
parity S4_sty_scalpnofit_NQ60 ref_s4_htf_levels_NQ_1h_b3000 sty_scalpnofit_NQ60 --exact $LVX || b3=1
echo "    rows (no auto-fit: 60 / 15 / 5, all at or below the chart: discarded)"
rows S4_sty_scalpnofit_NQ60 "$RH:na" "$RS:na" "$RE:na" "$P new HTF [L1]:0" "$P new STF [L1]:0" || b3=1
parity S4_sty_scalp_ES5 ref_s4_htf_levels_ES_5m_b4000_x15 sty_scalp_ES5 --map "$P new HTF [L1]=new_60" --map "$P new STF [L1]=new_15" --exact $LVX,new_60,new_15 || b3=1
echo "    rows (HTF 60, STF 15, EXE 5 = chart)"; rows S4_sty_scalp_ES5 "$RH:set" "$RS:set" "$RE:na" || b3=1
parity S4_sty_custom_ES5 ref_s4_htf_levels_ES_5m_b4000_x15 sty_custom_ES5 --map "$P new HTF [L1]=new_240" --map "$P new STF [L1]=new_60" --exact $LVX,new_240,new_60 || b3=1
echo "    rows (Custom defaults: HTF 240, STF 60, EXE 15)"; rows S4_sty_custom_ES5 "$RH:set" "$RS:set" "$RE:set" || b3=1
[ $b3 -eq 0 ] && echo "B3: PASS" || { echo "B3: FAIL"; rc=1; }

SIG="DOL Price,$P PDH [L1],$P PDL [L1],$P PWH [L1],$P PWL [L1],$P PMH [L1],$P PML [L1],$P new D [L1],$P new W [L1],$P new M [L1],$P new HTF [L1],$P new STF [L1],$P HTF row [L4],$P STF row [L4],$P EXE row [L4]"
CUTS_NQ60=5812,5895,5979,6043,6146,6229
CUTS_GC60=628,688,794,878,962,1044
echo "B4 · prefix cuts strictly inside 240, D and W bars with the leak visible (probes/s4_cuts.py), then IDENTICAL"
b4=0
for ds in "NQ60:NQ_1h:60:NQ:$CUTS_NQ60" "GC60:GC_1h:60:GC:$CUTS_GC60"; do
  IFS=: read -r tag f tf sym cuts <<< "$ds"
  echo "  [$tag] cuts $cuts"
  $PY $P5/probes/s4_cuts.py $R/out/ref_s4_htf_levels_$f.csv.gz $DATA/$f.csv.gz $cuts > $OUT/S4_cuts_$tag.txt 2>&1 || b4=1
  sed 's/^/    /' $OUT/S4_cuts_$tag.txt | cut -c1-200 | tail -7
done
LEAKD='s/f_tfSafe("D"), \[high\[1\], low\[1\], time\[1\]\]/f_tfSafe("D"), [high, low, time]/'
LEAK240='s/f_tfSafe("D"), \[high\[1\], low\[1\], time\[1\]\]/f_tfSafe("240"), [high, low, time]/'
LEAKW='s/f_tfSafe("W"), \[high\[1\], low\[1\], time\[1\]\]/f_tfSafe("W"), [high, low, time]/'
b5=0
for c in D:"$LEAKD" 240:"$LEAK240" W:"$LEAKW"; do
  k=${c%%:*}; sed "${c#*:}" $PINE > $OUT/S4_leak_$k.pine
  n=$(diff $PINE $OUT/S4_leak_$k.pine | grep -c '^[<>]'); [ "$n" -eq 2 ] || { echo "  FAIL leak control $k: $n changed lines (need 1)"; b5=1; }
done
pids=(); tags=()
for ds in "NQ60:NQ_1h:60:NQ:$CUTS_NQ60" "GC60:GC_1h:60:GC:$CUTS_GC60"; do
  IFS=: read -r tag f tf sym cuts <<< "$ds"
  node $VP/repaint_test.mjs --script $PINE --data $DATA/$f.csv.gz --tf $tf --symbol $sym --mode prefix --cuts $cuts --alerts \
    --signals "$SIG" --out $OUT/S4_cutsrun_$tag.json > $OUT/S4_cutsrun_$tag.txt 2>&1 & pids+=($!); tags+=("cutsrun_$tag")
  for k in D 240 W; do
    s="$P PDH [L1],$P PDL [L1]"; [ $k = W ] && s="$P PWH [L1],$P PWL [L1]"
    node $VP/repaint_test.mjs --script $OUT/S4_leak_$k.pine --data $DATA/$f.csv.gz --tf $tf --symbol $sym --mode prefix --cuts $cuts \
      --signals "$s" --out $OUT/S4_leak_${k}_$tag.json > $OUT/S4_leak_${k}_$tag.txt 2>&1 & pids+=($!); tags+=("leak_${k}_$tag")
  done
done
declare -A EX; for i in "${!pids[@]}"; do wait ${pids[$i]}; EX[${tags[$i]}]=$?; done
for tag in NQ60 GC60; do
  e=${EX[cutsrun_$tag]}; echo "  [$tag] prefix --cuts, DOL Price + 14 S4 plots: exit $e"
  grep -E '^\s*prefix [0-9]+|^RESULT' $OUT/S4_cutsrun_$tag.txt | sed 's/^/    /' | cut -c1-140
  [ "$e" -eq 0 ] || b4=1
done
[ $b4 -eq 0 ] && echo "B4: PASS" || { echo "B4: FAIL"; rc=1; }

echo "B5 · leak controls on the B4 cuts (R4 unshifted at D and at 240, R5 unshifted at W): each must DIFFER at every cut"
for tag in NQ60 GC60; do for k in D 240 W; do
  e=${EX[leak_${k}_$tag]}
  node -e '
const j = require(process.argv[1]).results[0]; const n = j.runs.length;
const hit = j.runs.filter((r) => Object.values(r.signals).some((s) => s.mismatches > 0)).length;
console.log(`  [${process.argv[2]}] exit ${process.argv[3]}: ${hit} of ${n} cuts differ (${j.runs.map((r) => r.prefix + ":" + Object.values(r.signals).reduce((a, s) => a + s.mismatches, 0)).join(" ")})`);
process.exit(Number(process.argv[3]) === 1 && n === 6 && hit === n ? 0 : 1);' "$(pwd)/$OUT/S4_leak_${k}_$tag.json" "$tag $k" "$e" || b5=1
done; done
[ $b5 -eq 0 ] && echo "B5: PASS" || { echo "B5: FAIL"; rc=1; }

echo "B6 · provider bookkeeping: missing timeframes and unknown tickers (0 required on the intraday runs)"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of process.argv.slice(2)) { const m = require(`${dir}/${t}.json`).meta, gate = t !== "S4_NQD";
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [];
  const bad = gate && (mt.length || ut.length); if (bad) ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}${gate ? (bad ? " FAIL" : "") : " (reported: R7 asks for 60 below a D chart; ignore_invalid_timeframe)"}`); }
console.log(ok ? "B6: PASS" : "B6: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S4_NQ60 S4_ES5 S4_ES5_s8000 S4_BTC60 S4_GC60 S4_sty_swing_NQ60 \
  S4_sty_scalpfit_NQ60 S4_sty_scalpnofit_NQ60 S4_sty_scalp_ES5 S4_sty_custom_ES5 S4_NQD || rc=1

echo "B7 · regression: PARITY S2 DOL Price = DOL Price on S4 (gated); DOL Price against S3 and against S3 + the f_changedT fix (reported)"
node -e '
const dir = process.argv[1]; let ok = true;
const cmp = (a, b) => { let mm = 0, first = -1; for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) { mm++; if (first < 0) first = i; } return [mm, first]; };
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const s4 = require(`${dir}/S4_${t}.json`).plots, s3 = require(`${dir}/S3_${t}.json`).plots, fx = require(`${dir}/S4_s3fix_${t}.json`).plots;
  const a = s4["DOL Price"], b = s4["PARITY S2 DOL Price"];
  if (!a || !b) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  const [m2, f2] = cmp(a, b), [m3, f3] = cmp(a, s3["DOL Price"]), [mx, fx_] = cmp(a, fx["DOL Price"]);
  const hit = (p) => (p["Ledger hit rate [R]"] || []).filter((x) => x !== null).slice(-1)[0];
  console.log(`  [${t}] ${a.length} bars: S2 parity ${m2} mismatches${f2 >= 0 ? " (first " + f2 + ")" : ""}; vs S3 ${m3} bars differ${f3 >= 0 ? " (first " + f3 + ")" : ""}; vs S3 + f_changedT fix ${mx}${fx_ >= 0 ? " (first " + fx_ + ")" : ""}; ledger hit rate S4 ${hit(s4)}, S3 ${hit(s3)}, S3 + fix ${hit(fx)}`);
  if (m2) ok = false; }
console.log(ok ? "B7: PASS" : "B7: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B8 · PineTS ms/bar, S4 against S3 (reported, not gated)"
for t in NQ60 ES5 BTC60; do
  s4=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S4_$t.log 2>/dev/null)
  s3=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S3_$t.log 2>/dev/null)
  f() { [ -n "$1" ] && awk -v s="$1" 'BEGIN { split(s, a, " "); printf "%.2f ms/bar (%s bars, %s ms)", a[4] / a[1], a[1], a[4] }' || printf "no log"; }
  echo "  [$t] S4 $(f "$s4"); S3 $(f "$s3")"
done
echo "B8: REPORTED"

echo "B9 · validator: 0 errors and no new error or warning against S3; f_changedT probe (probes/s4_fchanged.pine, NQ 1h, 600 bars)"
b9=0
node $VP/validate.cjs --json $OUT/S4_val_s3.json --quiet $S3 > /dev/null
node $VP/validate.cjs --json $OUT/S4_val_s4.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S3: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S4: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S3 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S3 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "  validator: ok" : "  validator: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S4_val_s3.json" "$(pwd)/$OUT/S4_val_s4.json" || b9=1
if node $VP/run_pinets.mjs --script $P5/probes/s4_fchanged.pine --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --bars 600 \
     --out $OUT/S4_probe_fchanged.json > $OUT/S4_probe_fchanged.log 2>&1; then
  node -e '
const p = require(process.argv[1]).plots; let bad = 0;
const n = (k) => (p[k] || []).filter((v) => v === 1).length, N = (p["PROBE NEW day"] || []).length;
for (const k of ["PROBE NEW day", "PROBE NEW na-start"]) if (n(k) !== N || !N) { console.log(`  FAIL ${k}: ${n(k)} of ${N} bars equal the global form`); bad++; }
const days = n("PROBE global day flag"); if (days < 10) { console.log(`  FAIL only ${days} day changes (vacuous probe)`); bad++; }
console.log(`  probe: S4 form equals the global form on ${n("PROBE NEW day")} / ${n("PROBE NEW na-start")} of ${N} bars; ${days} day changes; S0-S3 form agrees on ${n("PROBE OLD day")} of ${N} (${n("PROBE OLD day") === N ? "the PineTS defect is gone: re-check the S0-S3 evidence" : "PineTS 0.13.1 defect present"})`);
process.exit(bad ? 1 : 0);' "$(pwd)/$OUT/S4_probe_fchanged.json" || b9=1
else echo "  FAIL run_pinets on the probe (see $OUT/S4_probe_fchanged.log)"; b9=1; fi
[ $b9 -eq 0 ] && echo "B9: PASS" || { echo "B9: FAIL"; rc=1; }
exit $rc
