#!/usr/bin/env bash
# S6 behavioural acceptance (BUILD_PLAN S6 "M12 Sessions and M14 Events"; ARCH §3.1 rows 12/14, §11.2-§11.3, §15 rules
# 6-7, §16.1 R7; MATH F-06, F-17, F-23, F-24, F-25; E8 D.2; E12 C4-C5, R10), run by step_gate.sh 6 from the repository
# root. S5 = snapshots/S5.pine. The G4 runs (out/S6_NQ60.json with --lower NQ_5m@5, S6_ES5.json, S6_BTC60.json with
# --lower BTC_15m@15) are reused; the reference is ref/ref_s6_sessions.py (usage card ref/ref_s6_sessions.md).
#   B1 static (comments stripped, strings masked): the v2 session inputs and the single tz input are gone and each
#      existed in S5 (sessAs, sessLo, sessNA, tz, f_sessTrack); no time_tradingday / session.isfirstbar /
#      session.islastbar (PineTS R-2/R-3); every timestamp() takes an IANA zone first (no fixed offsets); §09 exists
#      and holds the session series; the event arrays are var arrays declared in §08 and parsed once under
#      barstate.isfirst with at most EV_MAX = 200 entries; the R7 array is read only in §13 (the session step); the
#      card's values (home-zone sessions and zones, THIN 16:00-18:00 ET, event windows, the POOR part, the cap); the
#      custom session is OFF; the template map (CME only on a CME/CBOT/COMEX/NYMEX prefix); the card's interfaces;
#      the ARCH §20.2 rulings in the code: R-26 (a break that ends at or after the close stays in the plan, one in
#      progress gets k = 0) and R-30 (the parser collapses runs of spaces; valid lines beyond the cap are rejected).
#   B2 (card) parity with ref_s6_sessions.py, exact on every listed column (warm-up from the reference sidecar):
#      sessIn, the exact-flagged finalised session H/L, the method code, slotIdx, thinWin, the break plan (brkN,
#      brkK1-3, brkT) and the event columns (ev, evList, evParsed, evRejected) on NQ 1h (R7 from NQ_5m), ES 5m (first
#      8,000), BTC 1h (first 8,000, R7 from BTC_15m), NQ 1h with the three-event fixture, ES 5m (all bars: the March
#      DST weeks) with the three-event fixture, NQ 5m (all bars: the 16:55 boundary fixture) and ES 5m with the bad
#      event fixture; the non-CME futures run (EUREX symbol info, NQ 5m first 1,500) on sessIn, thinWin and the break
#      plan (slotIdx is DESIGN-SILENT there, ref card §1).
#   B3 (card) the reference against the 1-minute truth (E8 method, ref card §6): every EXACT instance equal on NQ 1h
#      (with R7) and ES 5m; NY AM and NY PM are EXACT through R7 on NQ 1h from 2026-01-20 on.
#   B4 (card) gap rule on the Pine's own brkK1 (ref --check-pinets): predicted CME halts and weekends match the
#      observed > 30-minute gaps in NQ 1h on >= 99% of days; unpredicted holidays and early closes listed.
#   B5 (card) boundary fixture on the Pine's plots: on NQ 5m every bar that closes at 17:00 ET (the 16:55 bar) and on
#      NQ 1h every bar that closes at 17:00 ET (the 16:00 bar) has k1 = 0 with type 1 halt (Mon-Thu) or 2 weekend (Fri).
#      ARCH §20.2 R-26's fixture: on NQ 4h every bar that contains the 16:00 CT halt start (the 13:00-17:00 CT bar,
#      14:00-18:00 ET) lists that day's halt (Mon-Thu) or the weekend (Fri) first with k = 0 (in progress at the
#      close), and no other bar has k1 = 0; the NQ 4h run equals ref_s6_sessions.py on slotIdx (na above 1h), thinWin
#      and the break plan (sessions are OFF above 1h, ARCH §20.2 R-11, so the session columns are not compared there).
#   B6 (card) non-CME futures: on the EUREX run brkN / brkK1-3 / brkT are na on every bar (gap risk INCOMPLETE) and
#      thinWin is 0 on every bar (thin multiplier off); on the NQ runs thinWin is 1 on some bars.
#   B7 (card) event fixtures: the bad fixture reports evParsed 1, evRejected 2 on every bar; the three-event fixture
#      evParsed 3, evRejected 0, and its decision / entry bars equal the hand-derived expected file; the R-30 parser
#      fixture (generated here: 205 valid lines, one with runs of spaces and a lower-case tier, one with a tab before
#      the tier) reports evParsed 200, evRejected 6 on every bar, as the reference's parse_events does (ES 5m, 300 bars).
#   B8 (card) DST: sessIn parity on the DST switch weeks (NQ 1h: 2025-03-30, 2025-10-26, 2025-11-02, 2026-03-08,
#      2026-03-29; ES 5m: 2026-03-08, 2026-03-29), counted per week from B2's runs.
#   B9 regression: "PARITY S2 DOL Price" equals "DOL Price" on every bar (gated); DOL Price against S5 (reported: S6
#      moves the session levels to their containing bar and adds NY PM).
#   B10 provider bookkeeping: 0 missing timeframes and 0 unknown tickers on every run that is given the data it
#      requests (B13's two runs without --lower are left out: their missing 30-minute timeframe is the point).
#   B11 (reported) PineTS ms/bar of S6 against S5's G4 runs.
#   B12 validator: 0 errors and no error or warning that S5 did not have.
#   B13 (ARCH §20.2 R-29) R7's object form: probes/s6_r7_probe.pine (one object-form call against the three scalar
#      calls of the reference's probe, ref card §2.7) on NQ 1h with and without --lower: equal intrabar counts and
#      0 differing h / l / t on every bar, runs clean on bars without intrabars; and the S6 file itself on NQ 1h
#      without --lower (every NY AM / NY PM instance APPROX) equal to ref_s6_sessions.py without R7 (15 columns).
#   B14 (OFF-by-default sessions) the custom session and the opening range: ES 5m (first 8,000) with OR30 and a
#      custom 0000-0400 Asia/Kolkata session equal ref_s6_sessions.session_levels with the two extra SessionDefs
#      (sessIn and every finalised instance); NQ 1h with R7, OR15 and the same custom session: every EXACT OR15 and
#      custom instance from 2026-01-21 on equals the high / low of the NQ_5m bars that open inside it (the custom
#      session starts at local midnight, so its first 1h bar opens on the previous local date: f_sessBounds).
#   B15 (ARCH §20.2 R-25, R-14, R-28) HOLE, the trading-day index and the FX / equity templates. The shipped file's
#      transient plot budget is full (31 of 31), so a test copy out/S6_tc.pine replaces the evParsed / evRejected
#      plot lines by tdIdx and holeBar (nothing else changes; checked). HOLE equals the reference's hole column on
#      NQ 1h (CME), BTC 1h (crypto), the EUREX run (no template) and NQ 1h under the FX and Equity templates (the
#      Session Template input against --params template); tdIdx equals the R-14 reading on every bar (weekdays of
#      the New York date after the day roll on CME / FX / equity, the UTC date otherwise); under FX and Equity the
#      slot index, THIN_WINDOW and the break plan equal the reference too.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S5=$P5/snapshots/S5.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python
EV=$R/tests/fixtures/s6_events3.txt; EB=$R/tests/fixtures/s6_events_bad.txt; EVX=$R/tests/fixtures/s6_events3.expected.json
EU=apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_eurex.json
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: (re)run run_pinets.mjs unless OUT.json already holds a run of SCRIPT's content
# on the same data file, the same --lower files, the same inputs, the same --skip and (when given) the same --bars end
# index; a run with --symbol-info is reused only when its argument sidecar (OUT.args) matches too.
run_if_stale() {
  local out=$1 script=$2; shift 2
  local want_s want_d data inputs="{}" skip=0 bars="" lower="" a prev="" args="$*"
  want_s=$(sha "$script"); data=""
  for a in "$@"; do
    [ "$prev" = --data ] && data=$a; [ "$prev" = --inputs ] && inputs=$a; [ "$prev" = --lower ] && lower="$lower $a"
    [ "$prev" = --skip ] && skip=$a; [ "$prev" = --bars ] && bars=$a; prev=$a; done
  want_d=$(sha "$data")
  if [ -f "$out" ] && { [[ "$args" != *--symbol-info* ]] || [ "$(cat "${out%.json}.args" 2>/dev/null)" = "$want_s $args" ]; } && node -e '
    const fs = require("fs"); const m = require(process.argv[1]).meta; const inp = process.argv[4];
    const want = fs.existsSync(inp) ? JSON.parse(fs.readFileSync(inp, "utf8")) : JSON.parse(inp);
    const low = (m.lower || []).map((x) => `${x.file}@${x.tf}`).sort().join(" "), wantLow = process.argv[7].trim().split(/\s+/).filter(Boolean).sort().join(" ");
    process.exit(m.script_sha256 === process.argv[2] && m.data_sha256 === process.argv[3]
      && JSON.stringify(m.inputs) === JSON.stringify(want) && low === wantLow
      && Number(m.skip || 0) === Number(process.argv[5])
      && (process.argv[6] === "" || Number(m.bars) + Number(m.skip || 0) === Number(process.argv[6])) ? 0 : 1)' \
      "$(pwd)/$out" "$want_s" "$want_d" "$inputs" "$skip" "$bars" "$lower" 2>/dev/null; then
    echo "  reuse $out (script ${want_s:0:12}…, data ${want_d:0:12}…)"
  else
    echo "  run   $out <- $script $*"
    node $VP/run_pinets.mjs --script "$script" "$@" --out "$out" > "${out%.json}.log" 2>&1 || { echo "  FAIL run_pinets ($out), see ${out%.json}.log"; return 1; }
    echo "$want_s $args" > "${out%.json}.args"
  fi
}

echo "B1 · S6 static checks (comments stripped, strings masked; ARCH §3.1 rows 12/14, §5, §11.3, §15, §16.1; ref_s6_sessions.md §2.8)"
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
const word = (id) => new RegExp("(^|[^A-Za-z0-9_.])" + id.replace(/\./g, "\\.") + "(?![A-Za-z0-9_])");
const find = (code, id) => code.map((l, i) => (word(id).test(l) ? i + 1 : 0)).filter(Boolean);
const s6 = strip(process.argv[1], true), s5 = strip(process.argv[2], true), s6s = strip(process.argv[1], false);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
let sec = -1; const secOf = raw.map((l) => { const m = /^\/\/[^A-Za-z0-9]*§(\d\d)/.exec(l); if (m) sec = +m[1]; return sec; });
const secs = [...new Set(secOf.filter((s) => s >= 0))];
for (let s = 0; s <= 17; s++) if (!secs.includes(s)) fail(`section marker §${String(s).padStart(2, "0")} missing`);
// v2 session inputs, the single tz input and the v2 tracker (card "Remove")
const gone = ["sessAs", "sessLo", "sessNA", "tz", "f_sessTrack"];
for (const id of gone) { const h = find(s6, id); if (h.length) fail(`${id} left in code (lines ${h.join(",")})`);
  if (!find(s5, id).length) fail(`${id} was not in S5 code (vacuous entry)`); }
const code = s6.join("\n");
for (const f of ["time_tradingday", "session.isfirstbar", "session.islastbar"]) if (find(s6, f).length) fail(`${f} in code (PineTS R-2/R-3; BUILD_PLAN S6)`);
// every timestamp() takes an IANA zone first: a zone constant, the zone parameter or the custom-zone input
const okZone = /^(TZ_NY|TZ_UTC|zone|tzCust)$/; let nTs = 0;
s6s.forEach((l, i) => { for (const m of l.matchAll(/(^|[^A-Za-z0-9_.])timestamp\(\s*([^,)]*)/g)) { nTs++;
  if (!okZone.test(m[2].trim())) fail(`timestamp() without an IANA zone first, line ${i + 1}: ${l.trim().slice(0, 100)}`); } });
if (/"(GMT|UTC)[+-]|"Etc\/GMT/.test(s6s.join("\n"))) fail("a fixed-offset zone string in code");
const zones = s6s.join("\n").match(/f_sessBounds\(time, tcB, ("[^"]*"|[A-Za-z_]+), sMin\d, eMin\d\)/g) || [];
const wantZ = ["\"Asia/Tokyo\"", "\"Europe/London\"", "TZ_NY", "TZ_NY", "tzCust", "TZ_NY"];
if (JSON.stringify(zones.map((z) => z.split(", ")[2])) !== JSON.stringify(wantZ)) fail(`session bounds zones ${JSON.stringify(zones)} (need Asia/Tokyo, Europe/London, TZ_NY x2, tzCust, TZ_NY)`);
const has = (re, what) => { const n = s6s.filter((l) => re.test(l.trim())).length; if (n !== 1) fail(`${what}: ${n} lines (need 1)`); return n === 1; };
const at = (re) => s6s.findIndex((l) => re.test(l.trim()));
// constants and inputs (card values)
const K = { N_SESS: "6", OR_START: "570", THIN_FROM: "960", THIN_TO: "1080", EV_MAX: "200", EV_POOR_MIN: "15", EV_PRE_MAX: "5", EV_POST_MAX: "120",
  BRK_LIST: "3", BRK_HALT: "1", BRK_WEEKEND: "2", BRK_OVERNIGHT: "3", SM_APPROX: "0", SM_LTF: "1", SM_GRID: "2" };
for (const [k, v] of Object.entries(K)) { const d = s6s.findIndex((l) => new RegExp("^const int\\s+" + k + "\\s*=\\s*" + v + "\\s*$").test(l.trimEnd()));
  if (d < 0) fail(`const ${k} = ${v} missing`); else if (secOf[d] !== 1) fail(`const ${k} not in §01`); }
const rawTxt = raw.join("\n");
for (const [id, v] of [["sessAsia", "0900-1300"], ["sessLdn", "0700-1000"], ["sessNyAm", "0930-1200"], ["sessNyPm", "1330-1600"]])
  if (!new RegExp("^string " + id + "\\s*= input\\.session\\(\"" + v + "\"").test(raw.find((l) => l.startsWith("string " + id)) || "")) fail(`input ${id} default ${v} missing`);
if (!/^bool\s+useCustS\s*= input\.bool\(false,/.test(raw.find((l) => /^bool\s+useCustS/.test(l)) || "")) fail("the custom session must default OFF");
if (!/^string\s+orIn\s*= input\.string\("Off", "Opening Range", options = \["Off", "OR15", "OR30"\]/.test(raw.find((l) => /^string\s+orIn/.test(l)) || "")) fail("the opening range OR15 / OR30 must default OFF");
has(/^int\s+sMin6\s*= orIn == "Off" \? na : OR_START$/, "the opening range starts 09:30 New York (DOL T5)");
has(/^int\s+eMin6\s*= orIn == "OR15" \? OR_START \+ 15 : orIn == "OR30" \? OR_START \+ 30 : na$/, "the opening range ends at 09:45 or 10:00");
has(/^int\s+sessGrid = f_gcdSess\(f_gcdSess\(f_gcdSess\(f_gcdSess\(f_gcdSess\(f_gcdSess\(f_gcd\(60, custOff\), sMin1, eMin1\), sMin2, eMin2\), sMin3, eMin3\), sMin4, eMin4\), sMin5, eMin5\), sMin6, eMin6\)$/, "ltfTf: every session boundary in use enters the gcd, the opening range included (R-29)");
has(/^bool sxOn = i == 5 \? s12\.hM\.get\(i\) >= SM_LTF : useSess$/, "the opening range reaches the registry only when EXACT (DOL T5; SES-06 none -> no insert)");
if (!/^const string TZ_NY\s*= "America\/New_York"/m.test(rawTxt) || !/^const string TZ_UTC\s*= "Etc\/UTC"/m.test(rawTxt)) fail("TZ_NY / TZ_UTC constants");
has(/^tr == 3 \? 2 : 5$/, "f_evPre (B 2 min, A and A-FOMC 5 min)");
has(/^tr == 1 \? 120 : tr == 2 \? 45 : 15$/, "f_evPost (A-FOMC 120, A 45, B 15 min)");
has(/^bool thinWin = sessTpl == TPL_CME and etMin >= THIN_FROM and etMin < THIN_TO$/, "thinWin on the CME template only");
has(/^int\s+tplAuto = symTyp == "futures" \? \(cmePfx \? TPL_CME : TPL_NONE\) : /, "template map: CME only on a CME-group prefix, other futures none");
has(/^bool\s+cmePfx\s*= str\.startswith\(symPfx, "CME"\) or str\.startswith\(symPfx, "CBOT"\) or str\.startswith\(symPfx, "COMEX"\) or str\.startswith\(symPfx, "NYMEX"\)$/, "cmePfx (CME, CBOT, COMEX, NYMEX)");
has(/^bool\s+isCmeFut = sessTpl == TPL_CME$/, "isCmeFut");
// §09 exists and holds the session series; §08 holds the R7 request and the event arrays
for (const id of ["sessIn", "slotIdx", "thinWin", "brkN", "brkK1", "evDecision", "evEntry1", "evEntry2", "evInH", "evList", "noTpl", "tdIdx"]) {
  const d = s6s.findIndex((l) => new RegExp("^(?:int|bool|float)\\s+" + id + "\\s*=").test(l)); if (d < 0 || secOf[d] !== 9) fail(`${id} is not declared at global scope in §09`); }
for (const id of ["evT", "evTr", "evParsed", "evRejected"]) { const d = s6s.findIndex((l) => new RegExp("^var\\s+(?:array<int>|int)\\s+" + id + "\\s*=").test(l));
  if (d < 0 || secOf[d] !== 8) fail(`${id} is not a var declared in §08`); }
const pIf = at(/^if barstate\.isfirst and str\.length\(evText\) > 0$/);
if (pIf < 0 || secOf[pIf] !== 8) fail("the event parse is not under barstate.isfirst in §08");
has(/^if not ok or evParsed >= EV_MAX$/, "the 200-entry cap on kept events; valid lines beyond it rejected (R-30)");
has(/^while str\.contains\(ln, "  "\)$/, "the parser collapses runs of spaces (R-30)");
has(/^ln := str\.replace_all\(ln, "  ", " "\)$/, "the parser collapses runs of spaces (R-30)");
has(/^while cE\.size\(\) > 0 and cE\.first\(\) < t0$/, "the break cache keeps a break that ends at t0 (R-26)");
has(/^if ty > 0 and be >= t0$/, "the calendar scan keeps a break that ends at t0 (R-26)");
has(/^ks\.push\(0\)$/, "a break in progress at the close gets k = 0 (R-26)");
const nPush = find(s6, "evT.push").length + find(s6, "rawT.push").length; if (nPush !== 2) fail(`evT/rawT pushed ${nPush} times (need 1 + 1: the parse only)`);
const r7 = at(/^array<R7Bar> ltfBars = request\.security_lower_tf\(syminfo\.tickerid, ltfTf, R7Bar\.new\(high, low, time\), ignore_invalid_timeframe = true\)$/);
if (r7 < 0 || secOf[r7] !== 8) fail("R7 request (object form) missing from §08");
for (const h of find(s6, "ltfBars")) if (h - 1 !== r7 && secOf[h - 1] !== 13) fail(`ltfBars read outside §13, line ${h}`);
// the session step: §13, on confirmed bars with a valid bar, all five sessions; finalised levels reach the registry
const st = s6s.map((l, i) => (/^s12\.stepSess\((\d), sS(\d), sE\2, time, tcB, high, low, ltfBars, ltfMs\)$/.test(l.trim()) ? i : -1)).filter((i) => i >= 0);
if (st.length !== 6 || st.some((i) => secOf[i] !== 13)) fail(`session step calls: ${st.length} in §13 (need 6)`);
const gate = at(/^if barstate\.isconfirmed and m12OK$/); if (gate < 0 || secOf[gate] !== 13 || !(gate < st[0])) fail("the session step is not inside the confirmed-bar block");
has(/^regNew := f_pushExt\(extReg, sxH, true, sxSr, s12\.hHB\.get\(i\), sxPr\) or regNew$/, "finalised session highs pushed to the registry");
has(/^regNew := f_pushExt\(extReg, sxL, false, sxSr, s12\.hLB\.get\(i\), sxPr\) or regNew$/, "finalised session lows pushed to the registry");
// the card interfaces
const def = (id) => s6s.some((l) => { const t = l.trim();
  return new RegExp("^(?:const\\s+)?(?:var\\s+)?(?:[A-Za-z0-9_<>.]+\\s+)?" + id + "\\s*(?:=|\\()").test(t) || new RegExp("^(?:type|method)\\s+" + id + "\\b").test(t)
    || new RegExp("^\\[[^\\]]*\\b" + id + "\\b[^\\]]*\\]\\s*=").test(t); });
const ifaces = ["M12State", "R7Bar", "s12", "stepSess", "finSess", "sessTpl", "isCmeFut", "slotIdx", "thinWin", "brkK", "brkType", "brkN",
  "brkK1", "brkK2", "brkK3", "brkT", "evDecision", "evEntry1", "evEntry2", "evInH", "evList", "evParsed", "evRejected", "holeBar", "hPlan", "f_brkPlan", "f_brkOverlap",
  "noTpl", "tdIdx", "f_tdIdx", "f_sessOn", "f_sessBounds"];
for (const id of ifaces) if (!def(id)) fail(`interface ${id} not defined`);
const m12 = []; { const i = s6s.findIndex((l) => l.startsWith("type M12State")); for (let j = i + 1; j < s6s.length && /^\s/.test(s6s[j]); j++) if (s6s[j].trim()) m12.push(s6s[j].trim().split(/\s+/)[1]); }
for (const f of ["hH", "hL", "hM", "fin", "finH", "finL", "finCode"]) if (!m12.includes(f)) fail(`M12State.${f} missing (sessH/L with EXACT/APPROX)`);
console.log(`  ${gone.length} v2 identifiers gone; ${nTs} timestamp() calls, all zoned; §09 series and §08 event arrays in place; ${Object.keys(K).length} constants; ${ifaces.length} interfaces`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S5" || rc=1

echo "Runs (S6 = $PINE sha256 $(sha $PINE | cut -c1-16)…)"
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B2-B8 cannot be evaluated"; exit 1; }
PY="$PYB -I"
$PY -c "import json,sys; print(json.dumps({'evText': open(sys.argv[1]).read()}))" $EV > $OUT/s6_events3.inputs.json
$PY -c "import json,sys; print(json.dumps({'evText': open(sys.argv[1]).read()}))" $EB > $OUT/s6_events_bad.inputs.json
# the R-30 parser fixture: 203 canonical B lines, plus runs of spaces with a lower-case A-FOMC (valid), a tab before
# the tier (rejected) and a lower-case A (valid): 205 valid lines, 200 kept, 5 over the cap + 1 tab = 6 rejected
$PY -c "
import json, datetime as dt
d0 = dt.date(2026, 1, 5)
ls = ['  2026-02-11   08:30  a-fomc  ', '2026-02-11 08:30\tA', '2026-02-11 08:30 a']
ls += [(d0 + dt.timedelta(days=i)).isoformat() + ' 08:30 B' for i in range(203)]
print(json.dumps({'evText': '\n'.join(ls)}))" > $OUT/s6_events_r30.inputs.json
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower $DATA/BTC_15m.csv.gz@15)
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S6_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S6_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S6_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S6_NQ5_eurex.json $PINE --data $DATA/NQ_5m.csv.gz --tf 5 --symbol-info $EU --agg session --bars 1500 & pids+=($!)
wave
run_if_stale $OUT/S6_NQ60_ltf_ev3.json $PINE "${NQ[@]}" --inputs $OUT/s6_events3.inputs.json & pids+=($!)
run_if_stale $OUT/S6_ES5_ev3.json $PINE --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --agg session --inputs $OUT/s6_events3.inputs.json & pids+=($!)
run_if_stale $OUT/S6_NQ5.json $PINE --data $DATA/NQ_5m.csv.gz --tf 5 --symbol NQ --agg session & pids+=($!)
run_if_stale $OUT/S6_ES5_evbad.json $PINE --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --agg session --inputs $OUT/s6_events_bad.inputs.json & pids+=($!)
run_if_stale $OUT/S6_ES5_evr30.json $PINE --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 300 --inputs $OUT/s6_events_r30.inputs.json & pids+=($!)
wave
# B13-B15 runs: the R7 probe, the S6 file without --lower, the OFF-by-default sessions, and the test copy
$PY -c "import json; print(json.dumps({'orIn': 'OR30', 'useCustS': True, 'sessCust': '0000-0400', 'tzCust': 'Asia/Kolkata'}))" > $OUT/s6_opt30.inputs.json
$PY -c "import json; print(json.dumps({'orIn': 'OR15', 'useCustS': True, 'sessCust': '0000-0400', 'tzCust': 'Asia/Kolkata'}))" > $OUT/s6_opt15.inputs.json
$PY -c "import json; print(json.dumps({'sessTplIn': 'FX'}))" > $OUT/s6_tplfx.inputs.json
$PY -c "import json; print(json.dumps({'sessTplIn': 'Equity'}))" > $OUT/s6_tpleq.inputs.json
TC=$OUT/S6_tc.pine
sed -e 's|^plot(evParsed, "PARITY S6 evParsed \[L1\]", |plot(tdIdx, "PARITY S6 tdIdx [L3]", |' \
    -e 's|^plot(evRejected, "PARITY S6 evRejected \[L1\]", |plot(holeBar ? 1 : 0, "PARITY S6 hole [L3]", |' $PINE > $TC
ntc=$(diff $PINE $TC | grep -c '^>'); [ "$ntc" = 2 ] || { echo "test copy: $ntc changed lines (need 2: the evParsed and evRejected plots)"; exit 1; }
P7=$P5/probes/s6_r7_probe.pine
run_if_stale $OUT/S6_R7P_low.json $P7 --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5 & pids+=($!)
run_if_stale $OUT/S6_R7P_nolow.json $P7 --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session & pids+=($!)
run_if_stale $OUT/S6_NQ60_nolow.json $PINE --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session & pids+=($!)
run_if_stale $OUT/S6_ES5_opt.json $PINE "${ES[@]}" --inputs $OUT/s6_opt30.inputs.json & pids+=($!)
run_if_stale $OUT/S6_NQ60_opt.json $PINE "${NQ[@]}" --inputs $OUT/s6_opt15.inputs.json & pids+=($!)
run_if_stale $OUT/S6_NQ240.json $PINE --data $DATA/NQ_4h.csv.gz --tf 240 --symbol NQ --agg session & pids+=($!)
wave
run_if_stale $OUT/S6_TC_NQ60.json $TC "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S6_TC_BTC60.json $TC "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S6_TC_EUREX.json $TC --data $DATA/NQ_5m.csv.gz --tf 5 --symbol-info $EU --agg session --bars 1500 & pids+=($!)
run_if_stale $OUT/S6_TC_NQ60_fx.json $TC "${NQ[@]}" --inputs $OUT/s6_tplfx.inputs.json & pids+=($!)
run_if_stale $OUT/S6_TC_NQ60_eq.json $TC "${NQ[@]}" --inputs $OUT/s6_tpleq.inputs.json & pids+=($!)
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B15 cannot be evaluated"; exit 1; }

echo "References (ref_s6_sessions.py sha256 $(sha $R/ref_s6_sessions.py | cut -c1-16)…)"
while read -r stem args; do
  [ -f $R/out/$stem.csv.gz ] && [ $R/out/$stem.csv.gz -nt $R/ref_s6_sessions.py ] && [ $R/out/$stem.csv.gz -nt $R/refcommon.py ] && { echo "  reuse $stem"; continue; }
  echo "  ref   $stem <- $args"
  eval "$PY $R/ref_s6_sessions.py $args --quiet" > /dev/null 2>&1 || { echo "  FAIL ref_s6_sessions.py $args"; rr=1; }
done <<EOF
ref_s6_sessions_NQ_1h_ltf --data NQ_1h --ltf NQ_5m --truth NQ_1m --tag ltf
ref_s6_sessions_ES_5m_b8000 --data ES_5m --bars 8000 --truth ES_1m
ref_s6_sessions_BTC_1h_b8000_ltf --data BTC_1h --bars 8000 --ltf BTC_15m --tag ltf
ref_s6_sessions_NQ_1h_ltf_ev3 --data NQ_1h --ltf NQ_5m --truth NQ_1m --events $EV --tag ltf_ev3
ref_s6_sessions_ES_5m_ev3 --data ES_5m --truth ES_1m --events $EV --tag ev3
ref_s6_sessions_NQ_5m --data NQ_5m
ref_s6_sessions_NQ_5m_b1500_eurex --data NQ_5m --bars 1500 --symbol-info $EU --tag eurex
ref_s6_sessions_ES_5m_evbad --data ES_5m --events $EB --tag evbad
ref_s6_sessions_NQ_1h --data NQ_1h --truth NQ_1m
ref_s6_sessions_NQ_4h --data NQ_4h
ref_s6_sessions_NQ_1h_ltf_fx --data NQ_1h --ltf NQ_5m --params '{"template": "FX"}' --tag ltf_fx
ref_s6_sessions_NQ_1h_ltf_eq --data NQ_1h --ltf NQ_5m --params '{"template": "EQUITY"}' --tag ltf_eq
EOF
[ $rr -eq 0 ] || { echo "a reference failed; B2-B8 cannot be evaluated"; exit 1; }

P="PARITY S6"
COLS=(sessIn sessFinHx sessFinLx sessFinCode slotIdx thinWin brkN brkK1 brkK2 brkK3 brkT ev evList evParsed evRejected)
declare -A TAG=([sessFinHx]=" [L1]" [sessFinLx]=" [L1]" [evParsed]=" [L1]" [evRejected]=" [L1]")
mapfor() { MAP=(); local c; for c in "$@"; do MAP+=(--map "$P $c${TAG[$c]:- [L3]}=$c"); done; MAP+=(--exact "$(echo "$@" | tr ' ' ,)"); }
parity() {
  local run=$1 ref=$2; shift 2
  mapfor "$@"
  $PY $R/compare_pinets.py --pinets $OUT/$run.json --ref $R/out/$ref.csv.gz "${MAP[@]}" --report $OUT/${run}_parity.md > $OUT/${run}_parity.txt 2>&1; local e=$?
  echo "  [$run vs $ref] exit $e: $(grep -m1 '^VERDICT' $OUT/${run}_parity.txt)"
  grep -E '^\s*\[(BAD|FAIL)' $OUT/${run}_parity.txt | sed -E 's/^\s*/      /' | cut -c1-160
  return $e
}
echo "B2 · parity with ref_s6_sessions.py (15 columns, exact on every bar after the sidecar warm-up)"
b2=0
parity S6_NQ60 ref_s6_sessions_NQ_1h_ltf "${COLS[@]}" || b2=1
parity S6_ES5 ref_s6_sessions_ES_5m_b8000 "${COLS[@]}" || b2=1
parity S6_BTC60 ref_s6_sessions_BTC_1h_b8000_ltf "${COLS[@]}" || b2=1
parity S6_NQ60_ltf_ev3 ref_s6_sessions_NQ_1h_ltf_ev3 "${COLS[@]}" || b2=1
parity S6_ES5_ev3 ref_s6_sessions_ES_5m_ev3 "${COLS[@]}" || b2=1
parity S6_NQ5 ref_s6_sessions_NQ_5m "${COLS[@]}" || b2=1
parity S6_ES5_evbad ref_s6_sessions_ES_5m_evbad "${COLS[@]}" || b2=1
parity S6_NQ5_eurex ref_s6_sessions_NQ_5m_b1500_eurex sessIn thinWin brkN brkK1 brkK2 brkK3 brkT || b2=1
[ $b2 -eq 0 ] && echo "B2: PASS" || { echo "B2: FAIL"; rc=1; }

echo "B3 · the reference against the 1-minute truth (every EXACT instance equal; NY AM / NY PM EXACT through R7 on NQ 1h)"
$PY - "$R/out" <<'PYEOF' && echo "B3: PASS" || { echo "B3: FAIL"; rc=1; }
import json, sys
bad = 0
for stem, need_r7 in (("NQ_1h_ltf", True), ("NQ_1h_ltf_ev3", True), ("ES_5m_b8000", False), ("ES_5m_ev3", False)):
    d = json.load(open(f"{sys.argv[1]}/ref_s6_sessions_{stem}.summary.json"))
    ps = d["truth"]["per_session"]; t = []
    for k in ("asia", "london", "nyam", "nypm"):
        x = ps[k]["exact"]; r7 = ps[k]["r7"]
        ok = x["n"] > 0 and x["equal"] == x["n"] and not x["differ"] and (not need_r7 or k not in ("nyam", "nypm") or r7["n"] > 0)
        bad += 0 if ok else 1
        t.append(f"{k} {x['equal']}/{x['n']} (R7 {r7['n']})" + ("" if ok else " FAIL"))
    print(f"  [{stem}] EXACT instances equal to the 1m truth: " + ", ".join(t))
sys.exit(1 if bad else 0)
PYEOF

echo "B4 · gap rule on the Pine's brkK1 (NQ 1h: predicted halts and weekends vs observed > 30-minute gaps, >= 99% of days)"
$PY $R/ref_s6_sessions.py --data NQ_1h --out $OUT/s6_gapchk.csv.gz --quiet --check-pinets $OUT/S6_NQ60.json --k1-title "$P brkK1 [L3]" > $OUT/S6_gapchk.txt 2>&1; e=$?
sed 's/^/  /' $OUT/S6_gapchk.txt | grep -v '^\s*$' | cut -c1-200 | head -30
[ $e -eq 0 ] && echo "B4: PASS" || { echo "B4: FAIL (exit $e)"; rc=1; }

echo "B5 · boundary fixtures on the Pine's plots (bars closing at 17:00 ET: k1 = 0, halt Mon-Thu, weekend Fri; R-26 on NQ 4h)"
b5=0
node -e '
const dir = process.argv[1]; let ok = true;
const fmt = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour12: false, weekday: "short", hour: "2-digit", minute: "2-digit" });
for (const [run, tfMin, want] of [["S6_NQ5", 5, 60], ["S6_NQ60", 60, 265]]) {
  const j = require(`${dir}/${run}.json`), k1 = j.plots["PARITY S6 brkK1 [L3]"], bt = j.plots["PARITY S6 brkT [L3]"];
  if (!k1 || !bt) { console.log(`  [${run}] MISSING plot`); ok = false; continue; }
  let n = 0, nFri = 0, badN = 0, first = -1;
  j.times.forEach((t, i) => { const p = Object.fromEntries(fmt.formatToParts(new Date(t + tfMin * 60000)).map((x) => [x.type, x.value]));
    if (!(p.hour === "17" && p.minute === "00") || p.weekday === "Sat" || p.weekday === "Sun") return;
    n++; const fri = p.weekday === "Fri"; if (fri) nFri++;
    const t1 = bt[i] === null ? null : Math.floor(bt[i] / 100);
    if (!(k1[i] === 0 && t1 === (fri ? 2 : 1))) { badN++; if (first < 0) first = i; } });
  const good = badN === 0 && n === want; if (!good) ok = false;
  console.log(`  [${run}] ${n} bars close at 17:00 ET (${nFri} Fridays; expected ${want} bars): ${badN} without k1 = 0 and the right type${first >= 0 ? " (first bar " + first + ")" : ""}`); }
{ // R-26: NQ 4h bars that contain the 16:00 CT halt / weekend start (open < 16:00 CT < close) list it first with k = 0
  const j = require(`${dir}/S6_NQ240.json`), k1 = j.plots["PARITY S6 brkK1 [L3]"], bt = j.plots["PARITY S6 brkT [L3]"];
  const ct = new Intl.DateTimeFormat("en-US", { timeZone: "America/Chicago", hour12: false, weekday: "short", hour: "2-digit", minute: "2-digit" });
  const parts = (t) => Object.fromEntries(ct.formatToParts(new Date(t)).map((x) => [x.type, x.value]));
  const mins = (p) => 60 * (+p.hour % 24) + +p.minute;
  let n = 0, nFri = 0, badN = 0, other = 0, first = -1;
  j.times.forEach((t, i) => { const o = parts(t), c = parts(t + 4 * 3600000);
    const holds = o.weekday === c.weekday && mins(o) < 960 && mins(c) > 960 && !["Sat", "Sun"].includes(o.weekday);
    if (!holds) { if (k1[i] === 0) other++; return; }
    n++; const fri = o.weekday === "Fri"; if (fri) nFri++;
    const t1 = bt[i] === null ? null : Math.floor(bt[i] / 100);
    if (!(k1[i] === 0 && t1 === (fri ? 2 : 1))) { badN++; if (first < 0) first = i; } });
  const good = n > 0 && badN === 0 && other === 0; if (!good) ok = false;
  console.log(`  [S6_NQ240] ${n} bars contain the 16:00 CT halt start (${nFri} Fridays): ${badN} without k1 = 0 and the right type${first >= 0 ? " (first bar " + first + ")" : ""}; other bars with k1 = 0: ${other} (need 0)`); }
console.log(ok ? "  fixtures: PASS" : "  fixtures: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || b5=1
parity S6_NQ240 ref_s6_sessions_NQ_4h slotIdx thinWin brkN brkK1 brkK2 brkK3 brkT || b5=1
[ $b5 -eq 0 ] && echo "B5: PASS" || { echo "B5: FAIL"; rc=1; }

echo "B6 · non-CME futures (EUREX symbol info): no template, so no break plan and no thin window; CME runs have one"
node -e '
const dir = process.argv[1]; let ok = true;
const j = require(`${dir}/S6_NQ5_eurex.json`), p = j.plots;
const cols = ["brkN", "brkK1", "brkK2", "brkK3", "brkT"].map((c) => p[`PARITY S6 ${c} [L3]`]);
const nonNa = cols.reduce((s, c) => s + (c ? c.filter((v) => v !== null).length : 1e9), 0), thin = (p["PARITY S6 thinWin [L3]"] || [1]).filter((v) => v !== 0).length;
console.log(`  [S6_NQ5_eurex] ${j.times.length} bars, symbol ${j.meta.symbol}: non-na break values ${nonNa} (need 0), thinWin bars ${thin} (need 0)`);
if (nonNa || thin) ok = false;
for (const r of ["S6_NQ5", "S6_NQ60"]) { const q = require(`${dir}/${r}.json`).plots, th = (q["PARITY S6 thinWin [L3]"] || []).filter((v) => v === 1).length,
  bn = (q["PARITY S6 brkN [L3]"] || []).filter((v) => v !== null && v > 0).length;
  console.log(`  [${r}] CME template: thinWin bars ${th}, bars with a break in the plan ${bn} (both need > 0)`); if (!th || !bn) ok = false; }
console.log(ok ? "B6: PASS" : "B6: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B7 · event fixtures (bad: n 1 read, m 2 rejected; three events: the hand-derived decision / entry / horizon bars and STALE; R-30 parser: n 200, m 6)"
$PY - "$OUT" "$EVX" "$R" <<'PYEOF' && echo "B7: PASS" || { echo "B7: FAIL"; rc=1; }
import json, sys, datetime as dt
from zoneinfo import ZoneInfo
out, xf = sys.argv[1], sys.argv[2]
sys.path.insert(0, sys.argv[3])
from ref_s6_sessions import parse_events
bad = 0
def plots(run):
    j = json.load(open(f"{out}/{run}.json")); return j["times"], j["plots"]
evs, rep = parse_events(json.load(open(f"{out}/s6_events_r30.inputs.json"))["evText"])
rn, rm = rep["kept"], len(rep["rejected"])
print(f"  [s6_events_r30] reference parse_events: kept {rn}, rejected {rm} (over the cap {rep['dropped_over_cap']}); hand count 200, 6")
if (rn, rm) != (200, 6): bad += 1
for run, n, m in (("S6_ES5_evbad", 1, 2), ("S6_ES5_ev3", 3, 0), ("S6_NQ60_ltf_ev3", 3, 0), ("S6_ES5", 0, 0), ("S6_ES5_evr30", rn, rm)):
    tm, p = plots(run); a, b = p["PARITY S6 evParsed [L1]"], p["PARITY S6 evRejected [L1]"]
    ba, bb = sum(v != n for v in a), sum(v != m for v in b); bad += ba + bb
    print(f"  [{run}] evParsed {n} on {len(a) - ba} of {len(a)} bars, evRejected {m} on {len(b) - bb} of {len(b)}")
# the bad fixture: only the valid line's windows (2026-02-11 08:30 A); nothing from 2026-02-12 on
tm, p = plots("S6_ES5_evbad"); ev = p["PARITY S6 ev [L3]"]
cut = int(dt.datetime(2026, 2, 12, tzinfo=ZoneInfo("America/New_York")).timestamp() * 1000)
late = sum(1 for t, v in zip(tm, ev) if t >= cut and v != 0); bad += late
print(f"  [S6_ES5_evbad] bars from 2026-02-12 with an event code: {late} (need 0); bars with a code before: {sum(1 for t, v in zip(tm, ev) if t < cut and v)}")
X = json.load(open(xf)); NY = ZoneInfo(X["tz"])
ms = lambda s: int(dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=NY).timestamp() * 1000)
stale = ms(X["stale_after"])
for run, tf in (("S6_ES5_ev3", "5"), ("S6_NQ60_ltf_ev3", "60")):
    tm, p = plots(run); ev, el = p["PARITY S6 ev [L3]"], p["PARITY S6 evList [L3]"]
    rng = {k: [(ms(a), ms(b), c) for a, b, c in v] for k, v in X["tf"][tf].items()}
    digit = {"evDecision": 1000, "evEntry1": 100, "evEntry2": 10, "evInH": 1}
    mm = {k: 0 for k in digit}; hits = {k: 0 for k in digit}; first = None
    for i, t in enumerate(tm):
        for k, d in digit.items():
            want = next((c for a, b, c in rng[k] if a <= t < b), 0)
            got = None if ev[i] is None else (int(ev[i]) // d) % 10
            hits[k] += want > 0
            if got != want:
                mm[k] += 1; first = first if first is not None else (k, i)
    ls = sum(1 for t, v in zip(tm, el) if v != (2 if t > stale else 0))
    bad += sum(mm.values()) + ls
    print(f"  [{run}] vs {xf.split('/')[-1]} tf {tf}: " + ", ".join(f"{k} {mm[k]} mismatches ({hits[k]} marked bars)" for k in digit)
          + f"; evList {ls} mismatches" + (f"; first {first}" if first else ""))
sys.exit(1 if bad else 0)
PYEOF

echo "B8 · DST weeks: sessIn parity per switch week (from the B2 runs; Sunday evening to Saturday)"
$PY - "$OUT" "$R/out" <<'PYEOF' && echo "B8: PASS" || { echo "B8: FAIL"; rc=1; }
import json, sys, gzip, csv, datetime as dt
from zoneinfo import ZoneInfo
out, rout = sys.argv[1], sys.argv[2]
NY = ZoneInfo("America/New_York"); bad = 0
for run, ref, dates in (("S6_NQ60", "NQ_1h_ltf", ["2025-03-30", "2025-10-26", "2025-11-02", "2026-03-08", "2026-03-29"]),
                        ("S6_ES5_ev3", "ES_5m_ev3", ["2026-03-08", "2026-03-29"])):
    j = json.load(open(f"{out}/{run}.json")); p = j["plots"]["PARITY S6 sessIn [L3]"]; tm = j["times"]
    with gzip.open(f"{rout}/ref_s6_sessions_{ref}.csv.gz", "rt") as fh:
        rd = csv.DictReader(fh); rs = {int(float(r["time"])): r["sessIn"] for r in rd}
    msg = []
    for d in dates:
        d0 = dt.datetime.fromisoformat(d).replace(tzinfo=NY) - dt.timedelta(days=dt.datetime.fromisoformat(d).weekday() + 1)
        a, b = int(d0.timestamp() * 1000), int((d0 + dt.timedelta(days=7)).timestamp() * 1000)
        idx = [i for i, t in enumerate(tm) if a <= t < b]
        mm = sum(1 for i in idx if rs.get(tm[i]) in (None, "") or float(rs[tm[i]]) != p[i])
        bits = sorted({p[i] for i in idx})
        bad += mm + (0 if idx else 1)
        msg.append(f"{d}: {len(idx)} bars, {mm} mismatches, values {bits}")
    print(f"  [{run}] " + "; ".join(msg))
sys.exit(1 if bad else 0)
PYEOF

echo "B9 · regression: PARITY S2 DOL Price = DOL Price on S6 (gated); DOL Price against S5 (reported)"
node -e '
const dir = process.argv[1]; let ok = true;
const cmp = (a, b) => { let mm = 0, first = -1; for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) { mm++; if (first < 0) first = i; } return [mm, first]; };
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const s6 = require(`${dir}/S6_${t}.json`).plots; let s5 = null; try { s5 = require(`${dir}/S5_${t}.json`).plots; } catch (e) {}
  const a = s6["DOL Price"], b = s6["PARITY S2 DOL Price"];
  if (!a || !b) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  const [m2, f2] = cmp(a, b); const [m5, f5] = s5 ? cmp(a, s5["DOL Price"]) : [NaN, -1];
  const hit = (p) => (p ? (p["Ledger hit rate [R]"] || []).filter((x) => x !== null).slice(-1)[0] : "n/a");
  console.log(`  [${t}] ${a.length} bars: S2 parity ${m2} mismatches${f2 >= 0 ? " (first " + f2 + ")" : ""}; vs S5 ${m5} bars differ${f5 >= 0 ? " (first " + f5 + ")" : ""}; ledger hit rate S6 ${hit(s6)}, S5 ${hit(s5)}`);
  if (m2) ok = false; }
console.log(ok ? "B9: PASS" : "B9: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B10 · provider bookkeeping: missing timeframes and unknown tickers (0 required)"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of process.argv.slice(2)) { const m = require(`${dir}/${t}.json`).meta;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || []; if (mt.length || ut.length) ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}`); }
console.log(ok ? "B10: PASS" : "B10: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S6_NQ60 S6_ES5 S6_BTC60 S6_NQ60_ltf_ev3 S6_ES5_ev3 S6_NQ5 S6_ES5_evbad S6_NQ5_eurex S6_ES5_evr30 S6_NQ240 S6_ES5_opt S6_NQ60_opt || rc=1

echo "B11 · PineTS ms/bar, S6 against S5 (reported, not gated; S6's 1h runs also build the R7 intrabars)"
for t in NQ60 ES5 BTC60; do
  s6=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S6_$t.log 2>/dev/null)
  s5=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S5_$t.log 2>/dev/null)
  f() { [ -n "$1" ] && awk -v s="$1" 'BEGIN { split(s, a, " "); printf "%.2f ms/bar (%s bars, %s ms)", a[4] / a[1], a[1], a[4] }' || printf "no log"; }
  echo "  [$t] S6 $(f "$s6"); S5 $(f "$s5")"
done
echo "B11: REPORTED"

echo "B12 · validator: 0 errors and no new error or warning against S5"
node $VP/validate.cjs --json $OUT/S6_val_s5.json --quiet $S5 > /dev/null
node $VP/validate.cjs --json $OUT/S6_val_s6.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S5: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S6: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S5 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S5 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B12: PASS" : "B12: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S6_val_s5.json" "$(pwd)/$OUT/S6_val_s6.json" || rc=1
echo "B13 · R7 object form (R-29): object vs scalar intrabars on NQ 1h with and without --lower; S6 without --lower vs the reference"
node -e '
const dir = process.argv[1]; let ok = true;
for (const [run, needIb] of [["S6_R7P_low", true], ["S6_R7P_nolow", false]]) {
  const j = require(`${dir}/${run}.json`), p = j.plots, n = j.times.length; let eq = 0, diff = 0, withIb = 0;
  for (let i = 0; i < n; i++) { if (p.nObj[i] === p.nScalar[i]) eq++; diff += p.bad[i] || 0; if (p.nObj[i] > 0) withIb++; }
  const rw = (j.meta.runtime_warnings || []).length, good = eq === n && diff === 0 && rw === 0 && (needIb ? withIb > 0 : withIb === 0);
  if (!good) ok = false;
  console.log(`  [${run}] ${n} bars: equal intrabar counts on ${eq}, differing h / l / t ${diff}, bars with intrabars ${withIb}, runtime warnings ${rw}, missing timeframes ${JSON.stringify(j.meta.missing_timeframes || [])}`); }
console.log(ok ? "  probe: PASS" : "  probe: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1
b13=0; parity S6_NQ60_nolow ref_s6_sessions_NQ_1h "${COLS[@]}" || b13=1
[ $b13 -eq 0 ] && echo "B13: PASS" || { echo "B13: FAIL"; rc=1; }

echo "B14 · custom session and opening range (OFF by default): ES 5m vs the reference's session_levels; NQ 1h + R7 EXACT vs NQ_5m"
$PY - "$R" "$OUT" "$DATA" <<'B14EOF' && echo "B14: PASS" || { echo "B14: FAIL"; rc=1; }
import json, sys, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo
sys.path.insert(0, sys.argv[1])
import refcommon as rc
import ref_s6_sessions as R
out, data = sys.argv[2], sys.argv[3]
bad = 0
# (a) ES 5m, OR30 and custom 0000-0400 Asia/Kolkata: every bar and every finalised instance against session_levels
j = json.load(open(f"{out}/S6_ES5_opt.json")); p = j["plots"]
chart = rc.load(f"{data}/ES_5m.csv.gz", bars=8000)
extra = [R.SessionDef("cust", 5, "Asia/Kolkata", 0, 240, "custom 0000-0400 Asia/Kolkata"),
         R.SessionDef("or30", 6, "America/New_York", 570, 600, "OR30")]
ses, inst = R.session_levels(chart, 5, list(R.SESSIONS) + extra)
if len(ses) != len(j["times"]) or int(ses["time"].iat[0]) != j["times"][0]:
    print("  [S6_ES5_opt] the run and the reference do not cover the same bars"); sys.exit(1)
for pc, col in (("PARITY S6 sessIn [L3]", "sessIn"), ("PARITY S6 sessFinCode [L3]", "sessFinCode"),
                ("PARITY S6 sessFinHx [L1]", "sessFinHx"), ("PARITY S6 sessFinLx [L1]", "sessFinLx")):
    a = np.array([np.nan if v is None else v for v in p[pc]], float); b = ses[col].to_numpy(float)
    mm = int((~((a == b) | (np.isnan(a) & np.isnan(b)))).sum()); bad += mm
    print(f"  [S6_ES5_opt] {col}: {mm} mismatches on {len(a)} bars ({int((~np.isnan(b)).sum())} reference values)")
codes = [int(c) for c in p["PARITY S6 sessFinCode [L3]"] if c is not None]
n5, n6 = sum(c // 10 == 5 for c in codes), sum(c // 10 == 6 for c in codes)
print(f"  [S6_ES5_opt] finalised: custom {n5}, OR30 {n6} (reference instances {inst.groupby('session').size().to_dict()})")
if not (n5 and n6): bad += 1
# (b) NQ 1h with R7, OR15 and the custom session: EXACT values against the NQ_5m bars inside [S, E)
j = json.load(open(f"{out}/S6_NQ60_opt.json")); p = j["plots"]; tm = j["times"]
low = rc.load(f"{data}/NQ_5m.csv.gz"); lt = low["time"].to_numpy(np.int64)
lh, ll = low["high"].to_numpy(float), low["low"].to_numpy(float)
defs = {5: ("Asia/Kolkata", 0, 240), 6: ("America/New_York", 570, 585)}
t0 = int(dt.datetime(2026, 1, 21, tzinfo=dt.timezone.utc).timestamp() * 1000)
for sid, (z, a, b) in defs.items():
    nfin = ncmp = neq = 0; meth = {}
    for i, c in enumerate(p["PARITY S6 sessFinCode [L3]"]):
        if c is None or int(c) // 10 != sid: continue
        nfin += 1; m = int(c) % 10; meth[m] = meth.get(m, 0) + 1
        tc = tm[i] + 3600000
        d = dt.datetime.fromtimestamp((tc - 1) / 1000, ZoneInfo(z)).date()
        for back in range(4):
            dd = d - dt.timedelta(days=back)
            mid = int(dt.datetime(dd.year, dd.month, dd.day, tzinfo=ZoneInfo(z)).timestamp() * 1000)
            S, E = mid + a * 60000, mid + b * 60000
            if E <= tc: break
        if m == 0 or S < t0: continue
        sel = (lt >= S) & (lt < E)
        if not sel.any(): continue
        ncmp += 1
        h, l = p["PARITY S6 sessFinHx [L1]"][i], p["PARITY S6 sessFinLx [L1]"][i]
        if h == lh[sel].max() and l == ll[sel].min(): neq += 1
    good = ncmp > 0 and neq == ncmp and meth.get(1, 0) > 0
    bad += 0 if good else 1
    print(f"  [S6_NQ60_opt] {'custom 0000-0400 Asia/Kolkata' if sid == 5 else 'OR15'}: {nfin} finalised (methods {meth}); EXACT from 2026-01-21 equal to the NQ_5m bars inside the instance: {neq}/{ncmp}")
sys.exit(1 if bad else 0)
B14EOF

echo "B15 · HOLE (R-25), tdIdx (R-14) and the FX / Equity templates, on the test copy out/S6_tc.pine (evParsed / evRejected plots replaced)"
b15=0
for spec in "S6_TC_NQ60:ref_s6_sessions_NQ_1h_ltf:slotIdx thinWin brkN brkK1 brkK2 brkK3 brkT hole" \
            "S6_TC_BTC60:ref_s6_sessions_BTC_1h_b8000_ltf:slotIdx thinWin brkN brkK1 brkK2 brkK3 brkT hole" \
            "S6_TC_EUREX:ref_s6_sessions_NQ_5m_b1500_eurex:thinWin brkN brkK1 brkK2 brkK3 brkT hole" \
            "S6_TC_NQ60_fx:ref_s6_sessions_NQ_1h_ltf_fx:slotIdx thinWin brkN brkK1 brkK2 brkK3 brkT hole" \
            "S6_TC_NQ60_eq:ref_s6_sessions_NQ_1h_ltf_eq:slotIdx thinWin brkN brkK1 brkK2 brkK3 brkT hole"; do
  IFS=: read -r run ref cols <<< "$spec"
  parity $run $ref $cols || b15=1
done
$PY - "$OUT" "$R/out" <<'B15EOF' || b15=1
import json, sys, gzip, csv, datetime as dt
from zoneinfo import ZoneInfo
out, rout = sys.argv[1], sys.argv[2]
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
E0 = dt.date(1970, 1, 1)
def td(t, tpl):
    # ARCH §20.2 R-14 as read at S6: weekday count of the New York date after the day roll (CME + 6 h, FX + 7 h,
    # equity 0), Saturday and Sunday counted as the next Monday; crypto and no template: the UTC date (days since 1970)
    if tpl in ("CME", "FX", "EQUITY"):
        sh = {"CME": 6, "FX": 7, "EQUITY": 0}[tpl]
        dn = (dt.datetime.fromtimestamp(t / 1000 + sh * 3600, NY).date() - E0).days
        return 5 * ((dn + 3) // 7) + min((dn + 3) % 7, 5)
    return (dt.datetime.fromtimestamp(t / 1000, UTC).date() - E0).days
bad = 0
for run, tpl, ref in (("S6_TC_NQ60", "CME", "NQ_1h_ltf"), ("S6_TC_BTC60", "CRYPTO", "BTC_1h_b8000_ltf"), ("S6_TC_EUREX", None, "NQ_5m_b1500_eurex"),
                      ("S6_TC_NQ60_fx", "FX", "NQ_1h_ltf_fx"), ("S6_TC_NQ60_eq", "EQUITY", "NQ_1h_ltf_eq")):
    j = json.load(open(f"{out}/{run}.json")); tm = j["times"]; p = j["plots"]
    x, h = p["PARITY S6 tdIdx [L3]"], p["PARITY S6 hole [L3]"]
    mm = sum(1 for t, v in zip(tm, x) if v != td(t, tpl))
    steps = {}
    for a, b in zip(x, x[1:]): steps[b - a] = steps.get(b - a, 0) + 1
    with gzip.open(f"{rout}/ref_s6_sessions_{ref}.csv.gz", "rt") as fh:
        rh = sum(int(float(r["hole"])) for r in csv.DictReader(fh))
    bad += mm
    print(f"  [{run}] template {tpl}: tdIdx {mm} mismatches on {len(tm)} bars (steps between bars {dict(sorted(steps.items()))}); HOLE bars {sum(h)} (reference {rh})")
sys.exit(1 if bad else 0)
B15EOF
[ $b15 -eq 0 ] && echo "B15: PASS" || { echo "B15: FAIL"; rc=1; }
exit $rc
