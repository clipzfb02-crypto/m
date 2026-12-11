#!/usr/bin/env bash
# S8 behavioural acceptance (BUILD_PLAN S8 "M06 Lifecycle and M07 Imbalance"; ARCH §3.1 rows 06-07, §3.2, §4.2 E3-E5,
# §6.1-§6.2, §13.2, §14, §20.2 R-2-R-7, R-12, R-56; DOL §5.2-§5.5, §6.1), run by step_gate.sh 8 from the repository
# root. S7 = snapshots/S7.pine. The G4 runs (out/S8_NQ60.json with --lower NQ_5m@5, S8_ES5.json, S8_BTC60.json with
# --lower BTC_15m@15) are reused; probes/s8_life_probe.pine is appended (run_pinets.mjs --append) for the probe runs.
#   B1 static (comments stripped): the v2 trackers, the retired inputs and the interim S7 lifecycle are gone (each
#      existed in S7); the card's constants in §01; the card's interfaces (Liq.st / stBar, the Watch, Zone, M06State and
#      M07State types, lqWatch, imFvg, imIfvg, stepLife, stepWatch, f_lifeEv and the per-side event flags); the dead-keys
#      ring keeps one write path, called only by the arrival guard and by stepLife (R-2: 7b, 8, zone 12); E3's order
#      (R-7: segment break, lqPool, imPark, watches of t−1, new watches + FIFO, lqReg raid-drop) and E3 < E4 < E5 < E6
#      (ARCH §3.2); state 7a (sweepLive, provSweep OFF) is read only by §15 and §16, never by §13, a plot or var state;
#      the confirmed sweep alert fires once per bar close; every PARITY S8 plot is gated by e4Ran.
#   B2 (card) invariant counters 0 on every engine bar: "PARITY S8 inv" and the S7 asserts on the G4 runs, and on the
#      probe runs (NQ 1h, ES 5m, GC 1h, BTC 1h, ES 5m with OB / breakers on, NQ 1h Swing) each counter of the probe:
#      invariants 1, 3, 4, 6, keys shared over lqPool / imPark / lqWatch (2), objects in a state their collection
#      cannot hold, the committed target outside the live-target states, the episode accounting, the M07 record rules
#      and the exported event flags (evSweep ... evZonePartial) against the selected destination.
#   B3 caps: lqWatch <= 32, imFvg <= 60, imIfvg <= 10 and the S7 caps on every bar of the same runs; non-vacuous.
#   B4 (card) per TF, the shares of the first trade-throughs of point levels (GAP in the denominator: gap, rejected,
#      reclaimed k = 1 / 2, accepted, failed breakout, accepted-held = consumed, reclaimed all) against E6's value for
#      the TF and E6's cross-TF min-max (DOL §6.1; SUT-R compare_e6, AI-L20). Reported with the difference in pp;
#      gated: at least 50 episodes per run and every lifecycle destination 7-12 seen in the aggregate.
#   B5 (card) live tags never reach state: repaint_test.mjs --mode live with the provisional sweep ON (NQ 1h, last 12
#      bars as 4 ticks each, 600 closed bars before them): every state / event plot's confirmed value equals the
#      historical run's, the 7a tag shows on some unconfirmed ticks (non-vacuous) and every alert on an unconfirmed tick
#      is the PROVISIONAL one (unconfirmed alert events = ticks showing the tag).
#   B6 negative controls (ES 5m, first 4,000 bars, probe appended): a traded point kept live (inv1), the any-object
#      view not written (inv3), a touched level ignoring its trade-through (inv6), a touch writing pPrior (inv4), each
#      7b watch appended twice (dup8), the iFVG closes-inside rule removed (zone): the counter is > 0 on some bar.
#   B7 regression: "PARITY S2 DOL Price" = "DOL Price" on every bar (gated); DOL Price against S7 (reported).
#   B8 provider bookkeeping: 0 missing timeframes, 0 unknown tickers and 0 runtime warnings on every run.
#   B9 (reported) PineTS ms/bar of S8 against S7's G4 runs.
#   B10 validator: 0 errors and no error or warning that S7 did not have.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data
PINE=apex/APEX_ULTIMATE.pine; S7=$P5/snapshots/S7.pine; PR=$P5/probes/s8_life_probe.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: (re)run run_pinets.mjs unless OUT.json already holds a run of SCRIPT's content
# on the same data file, the same --lower files, the same inputs, the same --skip and (when given) the same --bars end
# index; a run with --symbol-info or --append is reused only when its argument sidecar (OUT.args, which also holds the
# appended files' SHA-256) matches too; an appended run's meta.script_sha256 is that of the concatenated source, so
# for it the sidecar alone carries the script's SHA-256. (Same helper as behavioural/S7.sh.)
run_if_stale() {
  local out=$1 script=$2; shift 2
  local want_s want_d data inputs="{}" skip=0 bars="" lower="" a prev="" args="$*" app=""
  want_s=$(sha "$script"); data=""
  for a in "$@"; do
    [ "$prev" = --data ] && data=$a; [ "$prev" = --inputs ] && inputs=$a; [ "$prev" = --lower ] && lower="$lower $a"
    [ "$prev" = --skip ] && skip=$a; [ "$prev" = --bars ] && bars=$a; [ "$prev" = --append ] && app="$app $(sha "$a")"; prev=$a; done
  want_d=$(sha "$data")
  if [ -f "$out" ] && { [[ "$args" != *--symbol-info* && "$args" != *--append* ]] || [ "$(cat "${out%.json}.args" 2>/dev/null)" = "$want_s$app $args" ]; } && node -e '
    const fs = require("fs"); const m = require(process.argv[1]).meta; const inp = process.argv[4];
    const want = fs.existsSync(inp) ? JSON.parse(fs.readFileSync(inp, "utf8")) : JSON.parse(inp);
    const low = (m.lower || []).map((x) => `${x.file}@${x.tf}`).sort().join(" "), wantLow = process.argv[7].trim().split(/\s+/).filter(Boolean).sort().join(" ");
    process.exit((process.argv[8] !== "" || m.script_sha256 === process.argv[2]) && m.data_sha256 === process.argv[3]
      && JSON.stringify(m.inputs) === JSON.stringify(want) && low === wantLow
      && Number(m.skip || 0) === Number(process.argv[5])
      && (process.argv[6] === "" || Number(m.bars) + Number(m.skip || 0) === Number(process.argv[6])) ? 0 : 1)' \
      "$(pwd)/$out" "$want_s" "$want_d" "$inputs" "$skip" "$bars" "$lower" "$app" 2>/dev/null; then
    echo "  reuse $out (script ${want_s:0:12}…, data ${want_d:0:12}…)"
  else
    echo "  run   $out <- $script $*"
    node $VP/run_pinets.mjs --script "$script" "$@" --out "$out" > "${out%.json}.log" 2>&1 || { echo "  FAIL run_pinets ($out), see ${out%.json}.log"; return 1; }
    echo "$want_s$app $args" > "${out%.json}.args"
  fi
}

echo "B1 · S8 static checks (comments stripped; ARCH §3.1 rows 06-07, §3.2, §4.2, §6.1-§6.2, §14, §20.2 R-2, R-5, R-7)"
node -e '
const fs = require("fs");
const strip = (file) => fs.readFileSync(file, "utf8").split("\n").map((l) => {
  let o = "", q = null;
  for (let i = 0; i < l.length; i++) { const c = l[i];
    if (q) { o += c; if (c === "\\") { o += l[i + 1] || ""; i++; } else if (c === q) q = null; continue; }
    if (c === "\"" || c === "\x27") { q = c; o += c; continue; }
    if (c === "/" && l[i + 1] === "/") break; o += c; }
  return o; });
const raw = fs.readFileSync(process.argv[1], "utf8").split("\n");
const word = (id) => new RegExp("(^|[^A-Za-z0-9_.])" + id.replace(/\./g, "\\.") + "(?![A-Za-z0-9_])");
const find = (code, id) => code.map((l, i) => (word(id).test(l) ? i + 1 : 0)).filter(Boolean);
const s8 = strip(process.argv[1]), s7 = strip(process.argv[2]);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
let sec = -1; const secOf = raw.map((l) => { const m = /^\/\/[^A-Za-z0-9]*§(\d\d)/.exec(l); if (m) sec = +m[1]; return sec; });
for (let s = 0; s <= 17; s++) if (!secOf.includes(s)) fail(`section marker §${String(s).padStart(2, "0")} missing`);
// v2 trackers, retired inputs and the interim S7 lifecycle the card replaces (each must have existed in S7)
const gone = ["fvgTrk", "obTrk", "ifvgs", "fvgMin", "obLook", "obQMin", "ifvgMaxIn", "ifvgMax", "trackAge", "delivIn", "delivAt",
  "liveSweep", "liveId", "tailBar", "sweptNow"];
for (const id of gone) { const h = find(s8, id); if (h.length) fail(`${id} left in code (lines ${h.join(",")})`);
  if (!find(s7, id).length) fail(`${id} was not in S7 code (vacuous entry)`); }
const touchRe = /(^|[^A-Za-z0-9_])touched\(/;
if (s8.some((l) => touchRe.test(l))) fail("the S7 method touched() left in code (S8: touchedBy, tradedBy)");
if (!s7.some((l) => touchRe.test(l))) fail("touched() was not in S7 code (vacuous entry)");
const one = (re, what) => { const n = s8.filter((l) => re.test(l.trim())).length; if (n !== 1) fail(`${what}: ${n} lines (need 1)`); return n === 1; };
// constants (card values; ARCH §6.2 "Universal parameters", §13.2, §17.4; R-7, R-12)
const K = { LIFE_N: "3", LIFE_K: "3", LIFE_M: "11", WPSR_ATR: "0.33", DELIV: "0.5", TOUCH_EP: "3", WATCH_CAP: "32", WIN_BACK: "500",
  FVG_MIN: "0.15", TRACK_AGE: "500", IFVG_MAX_IN: "2", IFVG_SHOW: "3", FVG_CAP: "60", IFVG_CAP: "10" };
for (const [k, v] of Object.entries(K)) { const d = s8.findIndex((l) => new RegExp("^const (?:int|float)\\s+" + k + "\\s*=\\s*" + v.replace(".", "\\.") + "\\s*$").test(l.trimEnd()));
  if (d < 0) fail(`const ${k} = ${v} missing`); else if (secOf[d] !== 1) fail(`const ${k} in §${secOf[d]} (need §01)`); }
// interfaces
const def = (id) => s8.some((l) => { const t = l.trim();
  return new RegExp("^(?:const\\s+)?(?:var\\s+)?(?:[A-Za-z0-9_.]+(?:<[^>]*>)?\\s+)?" + id + "\\s*(?:=|\\()").test(t) || new RegExp("^(?:type|method)\\s+(?:[A-Za-z0-9_<>]+\\s+)?" + id + "\\b").test(t); });
const ifaces = ["Watch", "Zone", "M06State", "M07State", "lqWatch", "imFvg", "imIfvg", "imOb", "s06", "s07", "sweptKeys", "stepLife", "stepWatch",
  "f_lifeEv", "f_window", "f_wpsr", "f_mitigate", "f_invert", "f_voidMerge", "f_expire", "tradedBy", "touchedBy", "isLiveTgt", "inPoolSt", "resetBar", "f_inv4",
  "evSweep", "evReject", "evReclaim", "evAccept", "evConsume", "evZonePartial"];
for (const id of ifaces) if (!def(id)) fail(`interface ${id} not defined`);
const fields = (ty) => { const i = s8.findIndex((l) => l.startsWith("type " + ty)); const f = [];
  for (let j = i + 1; j < s8.length && /^\s/.test(s8[j]); j++) if (s8[j].trim()) f.push(s8[j].trim().split(/\s+/)[1]); return f; };
for (const f of ["st", "stBar", "fill", "maxAway", "touches", "lastTouch"]) if (!fields("Liq").includes(f)) fail(`Liq.${f} missing (card interface; ARCH §6.1)`);
for (const f of ["kind", "keyTk", "formT", "side", "price", "ts", "aw", "pen", "k", "j", "st", "accBar", "gap"]) if (!fields("Watch").includes(f)) fail(`Watch.${f} missing (ARCH §6.1)`);
for (const f of ["kind", "dir", "top", "bottom", "oTop", "oBot", "ce", "formAtr", "formT", "confBar", "mitig", "nMerged", "nIn"]) if (!fields("Zone").includes(f)) fail(`Zone.${f} missing (ARCH §6.1)`);
for (const f of ["selTo", "selLab", "selGap", "evAny", "traded"]) if (!fields("M06State").includes(f)) fail(`M06State.${f} missing (card: event flags per side)`);
// the dead-keys ring: one write path; f_pushDead called only by the arrival guard and stepLife (R-2)
const fn = (name) => { const i = s8.findIndex((l) => l.startsWith(name + "(") || l.startsWith("method " + name + "(")); let j = i + 1; while (j < s8.length && (/^\s/.test(s8[j]) || !s8[j].trim())) j++; return [i, j]; };
const [pdA, pdB] = fn("f_pushDead");
const wr = s8.map((l, i) => (/deadKeys\.(?:kind|tk|t)\.(?:push|shift|unshift|insert|remove|set|clear|pop)\(/.test(l) ? i : -1)).filter((i) => i >= 0);
if (!wr.length || wr.some((i) => i <= pdA || i >= pdB)) fail(`deadKeys written outside f_pushDead (lines ${wr.map((i) => i + 1).join(",")})`);
if (s8.some((l) => /deadKeys\s*:=/.test(l))) fail("deadKeys reassigned");
const calls = s8.map((l, i) => (/f_pushDead\(/.test(l) && !l.startsWith("f_pushDead(") ? i : -1)).filter((i) => i >= 0);
const [arA, arB] = fn("f_arrival"), [slA, slB] = fn("stepLife");
const inAr = calls.filter((i) => i > arA && i < arB).length, inSl = calls.filter((i) => i > slA && i < slB).length;
if (calls.length !== 3 || inAr !== 1 || inSl !== 2) fail(`f_pushDead call sites ${calls.map((i) => i + 1).join(",")} (need f_arrival 1, stepLife 2: 7b / 8 and zone 12)`);
// E3 order (R-7) and the module order E3 < E4 < E5 < E6 (ARCH §3.2, §4.2)
const at13 = (re) => s8.findIndex((l, k) => secOf[k] === 13 && re.test(l.trim()));
const seq = [["E3 reset", /^s06\.resetBar\(activeId\)$/], ["E3 window", /^\[hw, lw\] = f_window\(s06\.lastBar\)$/], ["segment break", /^if segBrk$/],
  ["lqPool", /^bool\s+gone = lv\.stepLife\(WH_POOL, hw, lw, open, close, atrL\)$/], ["imPark", /^bool gone = hz\.stepLife\(WH_PARK, hw, lw, open, close, atrL\)$/],
  ["watches of t-1", /^if lqWatch\.get\(i\)\.stepWatch\(hw, lw, close\)$/], ["new watches", /^for w in s06\.newW$/], ["watch FIFO", /^while lqWatch\.size\(\) > WATCH_CAP$/],
  ["raid-drop", /^if e\.side == 1 \? hw > e\.price : lw < e\.price$/], ["invariant 6", /^if \(l\.st == ST_ACTIVE or l\.st == ST_APPROACHING or l\.st == ST_TOUCHED\) and l\.tradedBy\(hw, lw\)$/],
  ["E4", /^s03\.stepE4\(/], ["E5 iFVG upkeep", /^if imIfvg\.size\(\) > 0$/], ["E5 FVG trackers", /^while fI < imFvg\.size\(\)$/], ["E5 new FVG", /^if bullFVG or bearFVG$/],
  ["E6 chart swings", /f_insSwing\(/], ["E6 chart FVG", /f_insZone\(fvNew\.kind, SRC_IMB/]];
let last = -1;
for (const [nm, re] of seq) { const i = at13(re); if (i < 0) { fail(`${nm} not found in §13`); continue; } if (i <= last) fail(`${nm} out of order (line ${i + 1})`); last = i; }
// state 7a (ARCH §6.2, §14, §15 rule 8): sweepLive / sweepLiveMsg are read only by §15 and §16, never by §13, a plot or
// var state; provSweep defaults OFF and is read only by sweepLive
if (!/^bool\s+provSweep\s*= input\.bool\(false,/.test(raw.find((l) => /^bool\s+provSweep\b/.test(l)) || "")) fail("provSweep must default OFF");
for (const id of ["sweepLive", "sweepLiveMsg", "provSweep"]) for (const n of find(s8, id)) { const i = n - 1, l = s8[i];
  const isDef = new RegExp("^(?:bool|string)\\s+" + id + "\\s*=").test(l.trim()), sc = secOf[i];
  if (/^\s*var\b/.test(l) || new RegExp(id + "\\s*:=").test(l)) fail(`${id} written as state (line ${n})`);
  else if (/(^|[^A-Za-z0-9_])plot(?:shape|char|arrow)?\(/.test(l)) fail(`${id} in a plot (line ${n})`);
  else if (sc === 13 || sc === 17) fail(`${id} read in §${sc} (line ${n})`);
  else if (!isDef && !(id === "provSweep" && /^bool\s+sweepLive\s*=/.test(l.trim())) && !(id === "sweepLive" && /^string\s+sweepLiveMsg\s*=/.test(l.trim())) && sc !== 15 && sc !== 16) fail(`${id} read in §${sc} (line ${n}; only §15, §16)`); }
one(/^string sweepLiveMsg\s*= sweepLive \? "PROVISIONAL /, "the 7a alert text starts with PROVISIONAL");
one(/^alert\(sweepLiveMsg, alert\.freq_once_per_bar\)$/, "the 7a alert (once per bar, unconfirmed)");
one(/^alert\(sweepMsg, alert\.freq_once_per_bar_close\)$/, "the confirmed sweep alert at the bar close");
const ind = (l) => l.length - l.trimStart().length;
const stmt = (i) => { let t = s8[i].trim(); for (let j = i + 1; j < s8.length && s8[j].trim() && ind(s8[j]) > ind(s8[i]); j++) t += " " + s8[j].trim(); return t; };
const alerts = s8.map((l, i) => (/(^|[^A-Za-z0-9_.])alert\(/.test(l) ? stmt(i) : null)).filter((x) => x !== null);
for (const a of alerts) if (!/alert\.freq_once_per_bar_close\)$/.test(a) && !/^alert\(sweepLiveMsg, alert\.freq_once_per_bar\)$/.test(a)) fail(`alert() not once per bar close and not the 7a one: ${a.slice(0, 90)}`);
// sweptPx is set only by §13 E3 (tradedBest); every PARITY S8 plot is gated by e4Ran
const spx = s8.map((l, i) => (/\bsweptPx\s*:=/.test(l) ? i : -1)).filter((i) => i >= 0);
if (!spx.length || spx.some((i) => secOf[i] !== 13)) fail(`sweptPx written outside §13 (lines ${spx.map((i) => i + 1).join(",")})`);
const p8 = s8.filter((l) => /^plot\(.*"PARITY S8 /.test(l.trim()));
if (p8.length !== 6 || p8.some((l) => !/^plot\(e4Ran \?/.test(l.trim()))) fail(`PARITY S8 plots: ${p8.length} (need 6, each gated by e4Ran)`);
console.log(`  ${gone.length + 1} retired identifiers gone; ${Object.keys(K).length} constants; ${ifaces.length} interfaces; dead ring writes in f_pushDead, ${calls.length} call sites (f_arrival ${inAr}, stepLife ${inSl}); E3-E6 order ${seq.length} steps; ${alerts.length} alert() calls`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S7" || rc=1
[ "${S8_B1_ONLY:-0}" = 1 ] && exit $rc

echo "Runs (S8 = $PINE sha256 $(sha $PINE | cut -c1-16)…; probe $PR sha256 $(sha $PR | cut -c1-16)…)"
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B2-B6 cannot be evaluated"; exit 1; }
PY="$PYB -I"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
GC=(--data $DATA/GC_1h.csv.gz --tf 60 --symbol GC --lower $DATA/GC_5m.csv.gz@5)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower $DATA/BTC_15m.csv.gz@15)
# BTC from 2016-01-01 (bar 34,953; 8,000 bars): E6's BTC window starts in 2016; the first 8,000 bars (2012) are a thin
# market (47 % of the bars print O = H = L = C), so B4 compares both windows
BT16=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --skip 34953 --bars 42953 --lower $DATA/BTC_15m.csv.gz@15)
$PY -c "import json; print(json.dumps({'styleIn': 'Swing'}))" > $OUT/s8_swing.inputs.json
$PY -c "import json; print(json.dumps({'useOB': True, 'useBRK': True}))" > $OUT/s8_ob.inputs.json
$PY -c "import json; print(json.dumps({'provSweep': True}))" > $OUT/s8_prov.inputs.json
# negative controls (B6): single-anchor edits of the S8 file, each checked to apply exactly once
$PY - "$PINE" "$OUT" <<'PYEOF' || { echo "control copies: an anchor did not apply"; exit 1; }
import sys
src = open(sys.argv[1], encoding="utf-8").read(); out = sys.argv[2]
KEEP = [("                this.st  := ST_REJECTED\n", ""), ("                this.st := ST_SWEPT\n", ""),
        ("            gone := true\n    else if where == WH_POOL", "            gone := false\n    else if where == WH_POOL")]
AGG = ("        s06.evAny.set(q, f_setBit(s06.evAny.get(q), int(math.pow(2, toSt - ST_SWEPT))))\n", "")
TCH = ("    if this.tradedBy(hi, lo)\n        if this.isZone()", "    if this.tradedBy(hi, lo) and st0 != ST_TOUCHED\n        if this.isZone()")
PRI = ("                f_lifeEv(sd, ST_TOUCHED, rk, this.kind, this.keyTk, this.formT, LB_NONE, false, false, this.id, true)\n",
       "                f_lifeEv(sd, ST_TOUCHED, rk, this.kind, this.keyTk, this.formT, LB_NONE, false, false, this.id, true)\n                this.pPrior := p\n")
DUPW = ("        for w in s06.newW\n            lqWatch.push(w)\n", "        for w in s06.newW\n            lqWatch.push(w)\n            lqWatch.push(w)\n")
IFV = ("                drop  := y.nIn > IFVG_MAX_IN\n", "")
for name, edits in (("keep", KEEP), ("agg", [AGG]), ("tch", [TCH]), ("pri", [PRI]), ("dupw", [DUPW]), ("ifvg", [IFV])):
    s = src
    for a, b in edits:
        if s.count(a) != 1:
            print(f"  control {name}: anchor found {s.count(a)} times: {a[:70]!r}"); sys.exit(1)
        s = s.replace(a, b)
    open(f"{out}/S8_c{name}.pine", "w", encoding="utf-8").write(s)
PYEOF
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S8_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S8_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S8_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S8P_NQ60.json $PINE "${NQ[@]}" --append $PR & pids+=($!)
wave
run_if_stale $OUT/S8P_ES5.json $PINE "${ES[@]}" --append $PR & pids+=($!)
run_if_stale $OUT/S8P_GC60.json $PINE "${GC[@]}" --append $PR & pids+=($!)
run_if_stale $OUT/S8P_BTC60.json $PINE "${BT[@]}" --append $PR & pids+=($!)
run_if_stale $OUT/S8P_ES5_ob.json $PINE "${ES[@]}" --inputs $OUT/s8_ob.inputs.json --append $PR & pids+=($!)
wave
run_if_stale $OUT/S8P_NQ60_swing.json $PINE "${NQ[@]}" --inputs $OUT/s8_swing.inputs.json --append $PR & pids+=($!)
run_if_stale $OUT/S8P_BTC60_2016.json $PINE "${BT16[@]}" --append $PR & pids+=($!)
for c in keep agg; do run_if_stale $OUT/S8C_$c.json $OUT/S8_c$c.pine --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --append $PR & pids+=($!); done
wave
for c in tch pri dupw ifvg; do run_if_stale $OUT/S8C_$c.json $OUT/S8_c$c.pine --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --append $PR & pids+=($!); done
# B5 live run (provisional sweep ON), reused when the script, the probe, the data and the inputs are unchanged
LIVE=$OUT/S8L_NQ60.json
LSIG="DOL Price,Swept DOL Price,PARITY S2 DOL Price,PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nPark [L1],PARITY S7 nDead [L1],PARITY S8 ev [L3],PARITY S8 evAny [L3],PARITY S8 inv [L1],PARITY S8 nWatch [L1],PARITY S8 im [L3],PARITY S8 nZone [L1],PROBE S8 state,PROBE S8 acct,PROBE S8 nEp,PROBE S8 live"
LKEY="$(sha $PINE) $(sha $PR) $(sha $DATA/NQ_1h.csv.gz) $(sha $OUT/s8_prov.inputs.json) $(sha $VP/repaint_test.mjs) $LSIG"
if [ -f $LIVE ] && [ "$(cat ${LIVE%.json}.args 2>/dev/null)" = "$LKEY" ]; then echo "  reuse $LIVE"
else
  echo "  run   $LIVE <- repaint_test.mjs --mode live (provSweep ON; 12 bars x 4 ticks, window 600)"
  ( node $VP/repaint_test.mjs --script $PINE --append $PR "${NQ[@]}" --inputs $OUT/s8_prov.inputs.json --mode live --live-bars 12 --ticks 4 --live-window 600 \
      --signals "$LSIG" --out $LIVE > ${LIVE%.json}.log 2>&1; e=$?; [ $e -le 1 ] && echo "$LKEY" > ${LIVE%.json}.args; exit $([ $e -le 1 ] && echo 0 || echo 1) ) & pids+=($!)
fi
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B9 cannot be evaluated"; exit 1; }

PRUNS="S8P_NQ60 S8P_ES5 S8P_GC60 S8P_BTC60 S8P_BTC60_2016 S8P_ES5_ob S8P_NQ60_swing"
echo "B2 · invariant counters = 0 on every engine bar; B3 · caps (watch 32, FVG 60, iFVG 10; pool 40, registry 60, park 30, regions 40, dead ring 64)"
node -e '
const dir = process.argv[1], probe = new Set(process.argv[2].split(" ")); let b2 = true, b3 = true;
const A = ["PARITY S8 inv [L1]", "PARITY S7 dupKeys [L1]", "PARITY S7 mergeViol [L1]", "PARITY S7 arriveViol [L1]", "PARITY S7 deadLive [L1]"];
const P = ["inv1", "inv3", "inv4", "inv6", "badSt", "dup8", "state", "tgt", "acct", "zone", "flags"].map((x) => `PROBE S8 ${x}`);
for (const run of process.argv.slice(3)) {
  const p = require(`${dir}/${run}.json`).plots, msg = [];
  for (const a of [...A, ...(probe.has(run) ? P : [])]) { const v = p[a]; if (!v) { msg.push(`${a} MISSING`); b2 = false; continue; }
    const nz = v.filter((x) => x !== null && x !== 0).length, nn = v.filter((x) => x !== null).length; if (nz || !nn) b2 = false;
    msg.push(`${a.replace(/^(PARITY|PROBE) /, "").replace(/ \[L1\]$/, "")} ${nz}/${nn}`); }
  const val = (k) => (p[k] || []).filter((x) => x !== null), mx = (v) => (v.length ? Math.max(...v) : NaN), pos = (v) => v.filter((x) => x > 0).length;
  const nW = val("PARITY S8 nWatch [L1]"), nZ = val("PARITY S8 nZone [L1]"), nF = nZ.map((x) => x % 100), nI = nZ.map((x) => Math.floor(x / 100));
  const cap = [["nWatch", nW, 32], ["imFvg", nF, 60], ["imIfvg", nI, 10]];
  for (const [c, m] of Object.entries({ nPool: 40, nReg: 60, nPark: 30, nRegion: 40, nDead: 64 })) cap.push([c, val(`PARITY S7 ${c} [L1]`), m]);
  const cs = [];
  for (const [c, v, m] of cap) { if (!(mx(v) <= m)) b3 = false; if (["nWatch", "imFvg", "imIfvg", "nPool"].includes(c) && !pos(v)) b3 = false; cs.push(`${c} max ${mx(v)} (> 0 on ${pos(v)})`); }
  console.log(`  [${run}] nonzero/engine bars: ${msg.join(", ")}`); console.log(`  [${run}] ${cs.join(", ")}`); }
console.log(b2 ? "B2: PASS" : "B2: FAIL"); console.log(b3 ? "B3: PASS" : "B3: FAIL"); process.exit((b2 ? 0 : 1) + (b3 ? 0 : 2));' "$(pwd)/$OUT" "$PRUNS" S8_NQ60 S8_ES5 S8_BTC60 $PRUNS || rc=1

echo "B4 · lifecycle shares of first trade-throughs (point levels; GAP in the denominator) against E6 per TF and E6's cross-TF min-max"
$PY - "$OUT" "$DATA" <<'PYEOF' && echo "B4: PASS (shares reported; gated: >= 50 episodes per run, destinations 7-12 seen)" || { echo "B4: FAIL"; rc=1; }
import json, sys, math, gzip, csv
out, data = sys.argv[1:3]
# DOL §6.1 (E6 A.3, B.1, D.2): pooled share of first trade-throughs per TF, % (sutr_lifecycle.E6_SHARES; AI-L20)
E6 = {"1h": {"gap": 1.2, "rejected": 50.9, "reclaimedK1": 13.9, "reclaimedK2": 5.7, "accepted": 28.3, "failedBreakout": 12.9, "acceptedHeld": 15.4},
      "15m": {"gap": 1.3, "rejected": 48.9, "reclaimedK1": 14.6, "reclaimedK2": 5.9, "accepted": 29.4, "failedBreakout": 14.8, "acceptedHeld": 14.6},
      "5m": {"gap": 1.1, "rejected": 48.5, "reclaimedK1": 14.7, "reclaimedK2": 6.3, "accepted": 29.4, "failedBreakout": 15.1, "acceptedHeld": 14.3}}
for v in E6.values():
    v["reclaimedAll"] = round(v["reclaimedK1"] + v["reclaimedK2"] + v["failedBreakout"], 1)
    v["consumed"] = v["acceptedHeld"]
# E6 T2, the same series (apex/research/experiments/E6_sweep_lifecycle.md): GAP, WP + SR (= rejected + reclaimed at
# k = 1, 2), UR (= accepted, K = N = 3), LR + FB (= DOL FB, which absorbs the late reclaim), AH. GC is not an E6 series.
E6DS = {("1h", "NQ"): (3.0, 37.8 + 31.9, 27.2, 7.4 + 8.2, 11.4), ("1h", "ES"): (3.5, 37.7 + 31.8, 26.9, 8.2 + 7.3, 11.4),
        ("1h", "BTC"): (0.4, 33.5 + 37.3, 28.8, 7.0 + 7.8, 13.9), ("5m", "ES"): (1.4, 35.6 + 35.6, 27.4, 7.5 + 7.5, 12.4)}
KEYS = ("gap", "rejected", "reclaimedK1", "reclaimedK2", "accepted", "failedBreakout", "acceptedHeld", "reclaimedAll", "consumed")
CNT = {"gap": "nGapEp", "rejected": "nRej", "reclaimedK1": "nK1", "reclaimedK2": "nK2", "accepted": "nAcc", "failedBreakout": "nFB", "acceptedHeld": "nAH"}
def cmp(x, e, n):
    se = 100.0 * math.sqrt(max(x / 100.0 * (1 - x / 100.0), 1e-12) / n)
    return f"{x:.1f} (E6 {e:.1f}, {x - e:+.1f} pp = {(x - e) / se:+.1f} SE)"
bad = 0; seen = set()
for run, tf, sym, dfile in (("S8P_NQ60", "1h", "NQ", "NQ_1h"), ("S8P_ES5", "5m", "ES", "ES_5m"), ("S8P_GC60", "1h", "GC", "GC_1h"), ("S8P_BTC60", "1h", "BTC", "BTC_1h"),
                            ("S8P_BTC60_2016", "1h", "BTC", "BTC_1h"), ("S8P_ES5_ob", "5m", "ES", "ES_5m"), ("S8P_NQ60_swing", "1h", "NQ", "NQ_1h")):
    j = json.load(open(f"{out}/{run}.json")); p = j["plots"]; tm = set(j["times"])
    last = lambda k: [x for x in p[f"PROBE S8 {k}"] if x is not None][-1]
    n = last("nEp"); c = {k: last(v) for k, v in CNT.items()}
    c["reclaimedAll"] = c["reclaimedK1"] + c["reclaimedK2"] + c["failedBreakout"]; c["consumed"] = c["acceptedHeld"]
    pend = n - c["gap"] - c["rejected"] - c["reclaimedK1"] - c["reclaimedK2"] - c["failedBreakout"] - c["acceptedHeld"]
    hole, ev = last("nHoleW"), last("nEvictW")
    for x in p["PARITY S8 ev [L3]"]:
        if x is not None:
            seen.update(d for d in (int(x) % 1000 % 20, int(x) // 1000 % 20) if d)
    ok = n >= 50
    bad += 0 if ok else 1
    # bar mechanics of the run window: bars that close at their high or low, and flat bars (O = H = L = C)
    rows = [r for r in csv.DictReader(gzip.open(f"{data}/{dfile}.csv.gz", "rt")) if int(float(r["time"])) in tm]
    ext = sum(1 for r in rows if r["close"] in (r["high"], r["low"])) / len(rows); flat = sum(1 for r in rows if r["open"] == r["high"] == r["low"] == r["close"]) / len(rows)
    row = []
    for k in KEYS:
        col = [E6[t][k] for t in E6]; lo, hi = min(col), max(col); x = 100.0 * c[k] / n if n else float("nan")
        row.append(f"{k} {cmp(x, E6[tf][k], n)} cross-TF {lo:.1f}-{hi:.1f}{'' if lo <= x <= hi else ' OUTSIDE'}")
    print(f"  [{run}] {tf}: {n} episodes{'' if ok else ' (< 50: FAIL)'}; unresolved {pend} (segment break {hole}, evicted {ev}, still watched {pend - hole - ev});"
          f" bars closing at their high or low {100 * ext:.1f} %, flat bars {100 * flat:.1f} %")
    print("    vs E6 pooled " + tf + ": " + "; ".join(row))
    ds = E6DS.get((tf, sym))
    if ds:
        mine = (100.0 * c["gap"] / n, 100.0 * (c["rejected"] + c["reclaimedK1"] + c["reclaimedK2"]) / n, 100.0 * c["accepted"] / n, 100.0 * c["failedBreakout"] / n, 100.0 * c["acceptedHeld"] / n)
        print(f"    vs E6 {tf} {sym} (same series): " + "; ".join(f"{nm} {cmp(x, e, n)}" for nm, x, e in zip(("GAP", "WP+SR", "UR", "LR+FB", "AH"), mine, ds)))
miss = [d for d in range(7, 13) if d not in seen]
print(f"  destinations seen in the aggregate: {sorted(seen)}" + (f"; MISSING {miss}" if miss else ""))
print("  SE = the binomial standard error of the run's share (sampling noise of n episodes; E6's own SE is far smaller).")
print("  Differences: E6's pooled 1h row is 62 % BTC 2016-2025 (GAP 0.4 %), so CME series sit above its GAP share; the 2012 BTC")
print("  window is a thin market whose trade-throughs close at their extreme, so few close back inside; DOL accepts at ts + 2")
print("  (K = N = 3) and holds to ts + 13, E6 accepted at ts + 5 (6 closes) and held to ts + 16, so E6's LR + FB window is three")
print("  closes longer: DOL's FB share sits below E6's LR + FB and its AH share above E6's AH by about as much; the rest is the candidate")
print("  set (APEX pool: style sources, merge at creation, budget trim, ejection; registry entries leave by raid-drop with no")
print("  event) and the sample (one series per run; E6 pooled 21 series, 84,580 episodes).")
sys.exit(1 if bad or miss else 0)
PYEOF

echo "B5 · live: the provisional sweep tag never reaches state (repaint_test.mjs --mode live, provSweep ON, NQ 1h)"
node -e '
const r = require(process.argv[1]); const L = (r.results || []).find((x) => x.mode === "live"); let ok = true;
if (!L || L.error) { console.log(`  live run failed: ${L ? L.error : "no live result"}`); process.exit(1); }
for (const [s, v] of Object.entries(L.signals)) { const bad = v.confirmed_mismatches || v.bars_without_confirmed_update;
  if (bad) ok = false; if (bad || s === "PROBE S8 live") console.log(`  ${s}: confirmed mismatches ${v.confirmed_mismatches}/${v.live_bars}, bars without a confirmed update ${v.bars_without_confirmed_update}, provisional ticks ${v.provisional_ticks}, differing from the confirmed value ${v.provisional_ticks_differing_from_final}`); }
const tag = L.signals["PROBE S8 live"] ? L.signals["PROBE S8 live"].provisional_ticks_differing_from_final : 0, ua = L.alerts.on_unconfirmed_ticks;
console.log(`  ${Object.keys(L.signals).length} signals, ${L.live_bars} live bars (${L.tick_source}); confirmed values equal the historical run: ${ok ? "yes" : "NO"}`);
console.log(`  unconfirmed ticks showing the 7a tag ${tag} (need > 0); alert events on unconfirmed ticks ${ua} (need = ${tag}: the PROVISIONAL alert only)`);
if (!(tag > 0) || ua !== tag) ok = false;
console.log(ok ? "B5: PASS" : "B5: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$LIVE" || rc=1

echo "B6 · negative controls (ES 5m, first 4,000 bars): each counter fires on its test copy"
node -e '
const dir = process.argv[1]; let ok = true;
for (const [c, a] of [["keep", "inv1"], ["agg", "inv3"], ["tch", "inv6"], ["pri", "inv4"], ["dupw", "dup8"], ["ifvg", "zone"]]) {
  const p = require(`${dir}/S8C_${c}.json`).plots, v = p[`PROBE S8 ${a}`] || [], n = v.filter((x) => x !== null && x > 0).length;
  const s = (p["PARITY S8 inv [L1]"] || []).filter((x) => x !== null && x > 0).length;
  if (!n) ok = false; console.log(`  [S8C_${c}] ${a} > 0 on ${n} bars (need > 0); PARITY S8 inv > 0 on ${s} bars`); }
console.log(ok ? "B6: PASS" : "B6: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B7 · regression: PARITY S2 DOL Price = DOL Price on S8 (gated); DOL Price against S7 (reported)"
node -e '
const dir = process.argv[1]; let ok = true;
const cmp = (a, b) => { let mm = 0, first = -1; for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) { mm++; if (first < 0) first = i; } return [mm, first]; };
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const s8 = require(`${dir}/S8_${t}.json`).plots; let s7 = null; try { s7 = require(`${dir}/S7_${t}.json`).plots; } catch (e) {}
  const a = s8["DOL Price"], b = s8["PARITY S2 DOL Price"];
  if (!a || !b) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  const [m2, f2] = cmp(a, b); const [m7, f7] = s7 ? cmp(a, s7["DOL Price"]) : [NaN, -1];
  const nn = a.filter((x) => x !== null).length, nn7 = s7 ? s7["DOL Price"].filter((x) => x !== null).length : NaN;
  const sw = (p) => (p ? (p["Swept DOL Price"] || []).filter((x) => x !== null).length : "n/a");
  const hit = (p) => (p ? (p["Ledger hit rate [R]"] || []).filter((x) => x !== null).slice(-1)[0] : "n/a");
  console.log(`  [${t}] ${a.length} bars: S2 parity ${m2} mismatches${f2 >= 0 ? " (first " + f2 + ")" : ""}; vs S7 ${m7} bars differ${f7 >= 0 ? " (first " + f7 + ")" : ""}; bars with a target S8 ${nn}, S7 ${nn7}; swept-target bars S8 ${sw(s8)}, S7 ${sw(s7)}; ledger hit rate S8 ${hit(s8)}, S7 ${hit(s7)}`);
  if (m2) ok = false; }
console.log(ok ? "B7: PASS" : "B7: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B8 · provider bookkeeping: missing timeframes, unknown tickers and runtime warnings (0 required)"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of process.argv.slice(2)) { const j = require(`${dir}/${t}.json`), m = j.meta;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [], w = (j.warnings || []).reduce((s, x) => s + x.count, 0); if (mt.length || ut.length || w) ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}, runtime warnings ${w}`); }
console.log(ok ? "B8: PASS" : "B8: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S8_NQ60 S8_ES5 S8_BTC60 $PRUNS || rc=1

echo "B9 · PineTS ms/bar, S8 against S7 (reported, not gated)"
for t in NQ60 ES5 BTC60; do
  s8=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S8_$t.log 2>/dev/null)
  s7=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S7_$t.log 2>/dev/null)
  f() { [ -n "$1" ] && awk -v s="$1" 'BEGIN { split(s, a, " "); printf "%.2f ms/bar (%s bars, %s ms)", a[4] / a[1], a[1], a[4] }' || printf "no log"; }
  echo "  [$t] S8 $(f "$s8"); S7 $(f "$s7")"
done
echo "B9: REPORTED"

echo "B10 · validator: 0 errors and no new error or warning against S7"
node $VP/validate.cjs --json $OUT/S8_val_s7.json --quiet $S7 > /dev/null
node $VP/validate.cjs --json $OUT/S8_val_s8.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S7: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S8: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S7 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S7 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B10: PASS" : "B10: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S8_val_s7.json" "$(pwd)/$OUT/S8_val_s8.json" || rc=1
exit $rc
