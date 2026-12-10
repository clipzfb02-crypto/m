#!/usr/bin/env bash
# S7 behavioural acceptance (BUILD_PLAN S7 "M04 Liquidity Database and M05 Clustering"; ARCH §3.1 rows 04-05, §6.1,
# §6.2, §17.2, §20.2 R-1-R-4, R-8, R-11, R-13, R-56, R-57; DOL §3.1-§3.5, §4.2-§4.3, §5.5), run by step_gate.sh 7 from
# the repository root. S6 = snapshots/S6.pine. The G4 runs (out/S7_NQ60.json with --lower NQ_5m@5, S7_ES5.json,
# S7_BTC60.json with --lower BTC_15m@15) are reused; probes/s7_pool_probe.pine is appended (run_pinets.mjs --append)
# for the probe runs; the PD / PW / PM reference is ref/ref_s4_htf_levels.py (usage card ref/ref_s4_htf_levels.md §4).
#   B1 static (comments stripped): the v2 Level type, its stores and helpers and the retired inputs are gone (each
#      existed in S6); no bar_index % (principle 6); the card's constants in §01; the card's interfaces (Liq, Ext,
#      Region, lqPool, lqReg, imPark, lqRegions, deadKeys, f_insertLiq, f_newLiq, f_pushDead, f_pushExt, f_anchorScan,
#      f_barAtTime, tfOpenBar, key / sameAs) and the Liq fields of ARCH §6.1; the dead-keys ring has one write path
#      (f_pushDead) called only by the arrival guard and the interim E3 trade-through / delivery (R-2); the E6 calls
#      in the DOL §3.5 order (R-4) and E3's order (pool, park, registry raid-drop; R-7); re-entry on τ mod 5 or a new
#      entry; the zone test is KD 2-5 (R-56); OB and breakers default OFF; the style source switches (ARCH §17.2).
#   B2 (card) the PARITY S7 asserts are 0 on every engine bar: duplicate keys in the pool, creations within 0.10·A_t
#      of a live member of their merge class (R-8, counted at creation), arrival-bar trade-throughs of PD / PW / PM and
#      STF / HTF pivots (X-ARRIVE preview), live objects holding a dead key; on the G4 runs (NQ 1h, ES 5m, BTC 1h) and
#      every probe run (Swing, Scalping, OB / breakers on, Custom, all sources On / Off).
#   B3 (card) caps: lqPool <= 40, lqReg <= 60, imPark <= 30, lqRegions <= 40 and the dead-keys ring <= 64 on every bar
#      of the same runs (maxima reported); the pool, the registry and the regions are not empty (non-vacuous).
#   B4 (card) the PD / PW / PM levels on the last bar equal ref_s4_htf_levels.py: every registry entry from PD / PW / PM
#      and every lqPool / imPark point level with a calendar timeframe whose formT opens a reference period carries a key
#      (kind, round(level / tick), formT) of the reference; the latest PDH / PDL, PWH / PWL (and PMH / PML on the Swing
#      run) are in lqReg exactly when they arrived on an engine bar, untraded on it, outside a HOLE window and were not
#      traded on a later engine bar; a pool object holding a reference key lies on or beyond its level (merges move a
#      price outward only, never the key). NQ 1h, ES 5m (first 8,000), BTC 1h (first 8,000) and NQ 1h Swing (PM on).
#   B5 M05 invariants from the probe on every engine bar of every probe run: bounded span (members within 0.75·A_t of
#      the region's nearest member), primary = the nearest, nMembers / nIndep / lo / hi consistent, every pool member
#      in a region while fewer than 40 exist, RC_REGION_MULTI and RC_CONFLUENCE consistent with nIndep / nFam (R-13,
#      R-57); states 3-4 in the pool and 3 in the park; zone keys on their creation edge.
#   B6 style source switches (ARCH §17.2; R-11): the probe's switch mask equals the table for Day Trading, Scalping,
#      Swing and Custom (= Day), and for all-On / all-Off overrides; on the last bar every pool, registry and park
#      object's source is one the style allows.
#   B7 negative controls (each assert can fire): test copies with the arrival guard removed, merge-at-creation removed,
#      merge and the live-key check removed, and a traded point kept live, on ES 5m (first 4,000): the matching assert
#      (arriveViol, mergeViol, dupKeys, deadLive) is > 0 on some bar.
#   B8 regression: "PARITY S2 DOL Price" = "DOL Price" on every bar (gated); DOL Price against S6 (reported: zones are
#      priced at their near edge and the sources follow the style table).
#   B9 provider bookkeeping: 0 missing timeframes and 0 unknown tickers on every run.
#   B10 (reported) PineTS ms/bar of S7 against S6's G4 runs.
#   B11 validator: 0 errors and no error or warning that S6 did not have.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S6=$P5/snapshots/S6.pine; PR=$P5/probes/s7_pool_probe.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: (re)run run_pinets.mjs unless OUT.json already holds a run of SCRIPT's content
# on the same data file, the same --lower files, the same inputs, the same --skip and (when given) the same --bars end
# index; a run with --symbol-info or --append is reused only when its argument sidecar (OUT.args, which also holds the
# appended files' SHA-256) matches too; an appended run's meta.script_sha256 is that of the concatenated source, so
# for it the sidecar alone carries the script's SHA-256.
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

echo "B1 · S7 static checks (comments stripped; ARCH §3.1 rows 04-05, §6.1, §6.2, §17.2, §20.2 R-2, R-4, R-7, R-56)"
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
const s7 = strip(process.argv[1]), s6 = strip(process.argv[2]);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
let sec = -1; const secOf = raw.map((l) => { const m = /^\/\/[^A-Za-z0-9]*§(\d\d)/.exec(l); if (m) sec = +m[1]; return sec; });
for (let s = 0; s <= 17; s++) if (!secOf.includes(s)) fail(`section marker §${String(s).padStart(2, "0")} missing`);
// v2 identifiers the card replaces or retires (each must have existed in S6)
const gone = ["Level", "pool", "extReg", "hfReg", "f_findLiq", "f_mergeAt", "f_mergeLiq", "f_stackSide", "f_trimFarthest", "f_newLevel",
  "isArray", "inLockout", "useLiq", "useMTFLiq", "zoneATR", "eqTol", "clusATR", "testATR", "anchorMax", "useKeyD", "useKeyW", "useSess",
  "useFVG", "useHTFFVG", "fvgQMin", "dispMult", "poolMax", "originBars", "awayATR"];
for (const id of gone) { const h = find(s7, id); if (h.length) fail(`${id} left in code (lines ${h.join(",")})`);
  if (!find(s6, id).length) fail(`${id} was not in S6 code (vacuous entry)`); }
const code = s7.join("\n");
if (/bar_index\s*%/.test(code)) fail("bar_index % in code (ARCH §2 principle 6: re-entry runs on τ mod 5)");
const one = (re, what) => { const n = s7.filter((l) => re.test(l.trim())).length; if (n !== 1) fail(`${what}: ${n} lines (need 1)`); return n === 1; };
const at = (re) => s7.findIndex((l) => re.test(l.trim()));
one(/^if lqReg\.size\(\) > 0 and \(f_tau\(\) % REENTRY_TAU == 0 or regNew\)$/, "registry re-entry on τ mod 5 or a new entry (R-4)");
// constants (card values; ARCH §17.4)
const K = { ZONE_ATR: "0.20", FVG_QMIN: "0.45", EQ_ATR: "0.10", REGION_SPAN: "0.75", POOL_CAP: "40", REG_CAP: "60", PARK_CAP: "30",
  REGION_CAP: "40", DEAD_CAP: "64", ANCHOR_MAX: "300", LOCK_BARS: "3", LOCK_ATR: "1.0", REENTRY_TAU: "5", REENTRY_ATRE: "10.0", EJECT_ATRE: "15.0" };
for (const [k, v] of Object.entries(K)) { const d = s7.findIndex((l) => new RegExp("^const (?:int|float)\\s+" + k + "\\s*=\\s*" + v.replace(".", "\\.") + "\\s*$").test(l.trimEnd()));
  // EJECT_ATRE / REENTRY_ATRE: S2 placed them with the band constants at the end of §02 (STEP_LOG S2 decision 3)
  const okSec = ["EJECT_ATRE", "REENTRY_ATRE"].includes(k) ? [1, 2] : [1];
  if (d < 0) fail(`const ${k} = ${v} missing`); else if (!okSec.includes(secOf[d])) fail(`const ${k} in §${secOf[d]} (need §01)`); }
// interfaces
const def = (id) => s7.some((l) => { const t = l.trim();
  return new RegExp("^(?:const\\s+)?(?:var\\s+)?(?:[A-Za-z0-9_.]+(?:<[^>]*>)?\\s+)?" + id + "\\s*(?:=|\\()").test(t) || new RegExp("^(?:type|method)\\s+(?:[A-Za-z0-9_<>]+\\s+)?" + id + "\\b").test(t); });
const ifaces = ["Liq", "Ext", "Region", "DeadRing", "lqPool", "lqReg", "imPark", "lqRegions", "deadKeys", "f_insertLiq", "f_newLiq", "f_pushDead",
  "f_isDead", "f_pushExt", "f_anchorScan", "f_barAtTime", "tfOpenBar", "f_arrival", "f_mergeTarget", "f_mergeInto", "f_reenterReg",
  "f_reenterPark", "f_promote", "f_trim", "f_capReg", "f_capPark", "f_regions", "key", "sameAs"];
for (const id of ifaces) if (!def(id)) fail(`interface ${id} not defined`);
const fields = (ty) => { const i = s7.findIndex((l) => l.startsWith("type " + ty)); const f = [];
  for (let j = i + 1; j < s7.length && /^\s/.test(s7[j]); j++) if (s7[j].trim()) f.push(s7[j].trim().split(/\s+/)[1]); return f; };
const liqF = fields("Liq");
for (const f of ["id", "kind", "src", "side", "tfSec", "price", "top", "bottom", "formT", "confT", "anchorBar", "confBar", "keyTk", "oTop", "oBot",
  "touches", "lastTouch", "eqCount", "regionId", "st", "maxAway", "fill", "rc"]) if (!liqF.includes(f)) fail(`Liq.${f} missing (ARCH §6.1)`);
for (const f of ["formT", "keyTk", "src", "kind"]) if (!fields("Ext").includes(f)) fail(`Ext.${f} missing`);
for (const f of ["side", "lo", "hi", "centre", "nMembers", "nIndep", "srcMask", "nFam", "touches", "dAtr", "pId"]) if (!fields("Region").includes(f)) fail(`Region.${f} missing`);
// the dead-keys ring: one write path, called only by the arrival guard and the interim E3 (R-2)
const fn = (name) => { const i = s7.findIndex((l) => l.startsWith(name + "(")); let j = i + 1; while (j < s7.length && (/^\s/.test(s7[j]) || !s7[j].trim())) j++; return [i, j]; };
const [pdA, pdB] = fn("f_pushDead");
const wr = s7.map((l, i) => (/deadKeys\.(?:kind|tk|t)\.(?:push|shift|unshift|insert|remove|set|clear|pop)\(/.test(l) ? i : -1)).filter((i) => i >= 0);
if (!wr.length || wr.some((i) => i <= pdA || i >= pdB)) fail(`deadKeys written outside f_pushDead (lines ${wr.map((i) => i + 1).join(",")})`);
if (find(s7, "deadKeys").some((n) => { const i = n - 1; return /deadKeys\s*:=/.test(s7[i]); })) fail("deadKeys reassigned");
const calls = s7.map((l, i) => (/f_pushDead\(/.test(l) && !l.startsWith("f_pushDead(") ? i : -1)).filter((i) => i >= 0);
const [arA, arB] = fn("f_arrival");
const at13 = (re) => s7.findIndex((l, k) => secOf[k] === 13 && re.test(l.trim()));
const e3a = at13(/^if lqPool\.size\(\) > 0$/), e3r = raw.findIndex((l) => /E3 · lqReg raid-drop/.test(l));
const okCall = (i) => (i > arA && i < arB) || (secOf[i] === 13 && i > e3a && i < e3r);
if (calls.length !== 3 || calls.some((i) => !okCall(i))) fail(`f_pushDead call sites ${calls.map((i) => i + 1).join(",")} (need 3: f_arrival and the E3 pool / park removals)`);
// E3 order (R-7): pool, park, registry raid-drop
const e3p = at13(/^if imPark\.size\(\) > 0$/);
if (!(e3a >= 0 && e3a < e3p && e3p < e3r)) fail("E3 order: lqPool, imPark, lqReg raid-drop");
// E6 order (DOL §3.5; R-4)
const seq = [["chart swings", /f_insSwing\(/], ["range edges", /f_insRange\(/], ["chart FVG", /f_insZone\(KD_FVG_UP, SRC_IMB/],
  ["HTF FVG", /f_insZone\(hd == 1 \? KD_FVG_UP : KD_FVG_DN, SRC_HTF/], ["STF pivots", /f_pushExt\(KD_BSL, SRC_STF/], ["HTF pivots", /f_pushExt\(KD_BSL, SRC_HTF/],
  ["PD", /f_pushExt\(KD_BSL, SRC_PD/], ["PW", /f_pushExt\(KD_BSL, SRC_PW/], ["PM", /f_pushExt\(KD_BSL, SRC_PM/], ["sessions", /f_pushExt\(KD_BSL, sxSr/],
  ["registry re-entry", /^f_reenterReg\(activeId\)$/], ["park re-entry", /^f_reenterPark\(activeId\)$/], ["promotion", /^f_promote\(\)$/],
  ["ejection", /^if math\.abs\(lv\.price - close\) \/ atrE > EJECT_ATRE$/], ["budget trim", /^f_trim\(activeId\)$/], ["registry cap", /^f_capReg\(\)$/], ["park cap", /^f_capPark\(\)$/], ["regions", /^f_regions\(\)$/]];
let last = -1, names = [];
for (const [nm, re] of seq) { const i = s7.findIndex((l, k) => secOf[k] === 13 && re.test(l.trim()));
  if (i < 0) { fail(`E6 step ${nm} not found in §13`); continue; } if (i <= last) fail(`E6 step ${nm} out of the DOL §3.5 order (line ${i + 1})`); last = i; names.push(nm); }
// the zone test is KD 2-5 (R-56); merge classes; OB / breakers default OFF
one(/^kind >= KD_FVG_UP and kind <= KD_OB_DN$/, "f_isZoneKind: KD 2-5 only (R-56)");
if (!/^bool\s+useOB\s*= input\.bool\(false,/.test(raw.find((l) => /^bool\s+useOB\b/.test(l)) || "")) fail("Order Blocks must default OFF");
if (!/^bool\s+useBRK\s*= input\.bool\(false,/.test(raw.find((l) => /^bool\s+useBRK\b/.test(l)) || "")) fail("Breaker Blocks must default OFF");
for (const id of ["lsSwIn", "lsMtfIn", "lsPdIn", "lsPwIn", "lsPmIn", "lsSessIn", "lsEqIn", "lsRngIn", "lsFvgIn", "lsHfvIn"])
  if (!new RegExp("^string\\s+" + id + "\\s*= input\\.string\\(\"Auto\", \"[^\"]+\", options = \\[\"Auto\", \"On\", \"Off\"\\]").test(raw.find((l) => new RegExp("^string\\s+" + id + "\\b").test(l)) || "")) fail(`source switch ${id} (Auto / On / Off, default Auto)`);
console.log(`  ${gone.length} v2 identifiers gone; ${Object.keys(K).length} constants; ${ifaces.length} interfaces; dead ring writes in f_pushDead (${wr.length} lines), ${calls.length} call sites; E6 order ${names.length} steps`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S6" || rc=1

echo "Runs (S7 = $PINE sha256 $(sha $PINE | cut -c1-16)…; probe $PR sha256 $(sha $PR | cut -c1-16)…)"
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B4-B7 cannot be evaluated"; exit 1; }
PY="$PYB -I"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
ESS=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 1500)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower $DATA/BTC_15m.csv.gz@15)
$PY -c "import json; print(json.dumps({'styleIn': 'Swing'}))" > $OUT/s7_swing.inputs.json
$PY -c "import json; print(json.dumps({'styleIn': 'Scalping'}))" > $OUT/s7_scalp.inputs.json
$PY -c "import json; print(json.dumps({'styleIn': 'Custom'}))" > $OUT/s7_custom.inputs.json
$PY -c "import json; print(json.dumps({'useOB': True, 'useBRK': True}))" > $OUT/s7_ob.inputs.json
$PY -c "import json; ks = ['lsSwIn', 'lsMtfIn', 'lsPdIn', 'lsPwIn', 'lsPmIn', 'lsSessIn', 'lsEqIn', 'lsRngIn', 'lsFvgIn', 'lsHfvIn']; print(json.dumps({k: 'On' for k in ks}))" > $OUT/s7_on.inputs.json
$PY -c "import json; ks = ['lsSwIn', 'lsMtfIn', 'lsPdIn', 'lsPwIn', 'lsPmIn', 'lsSessIn', 'lsEqIn', 'lsRngIn', 'lsFvgIn', 'lsHfvIn']; print(json.dumps({k: 'Off' for k in ks}))" > $OUT/s7_off.inputs.json
# negative controls (B7): single-anchor edits of the S7 file, each checked to apply exactly once
$PY - "$PINE" "$OUT" <<'PYEOF' || { echo "control copies: an anchor did not apply"; exit 1; }
import sys
src = open(sys.argv[1], encoding="utf-8").read(); out = sys.argv[2]
ARR = ("            if f_arrival(kind, tk, formT, side, px, t0, gH, gL, sOk) == 0\n                lqReg.push(",
       "            if f_arrival(kind, tk, formT, side, px, t0, na, na, true) == 0\n                lqReg.push(")
MRG = ("        int   j   = f_mergeTarget(f_mClass(kind), px, tol)\n", "        int   j   = -1\n")
LIVE = ("    if not f_keyLive(kind, tk, formT)\n        float tol", "    if true\n        float tol")
DEAD = ("                    activeLv := na\n                lqPool.remove(i)\n    // imPark:",
        "                    activeLv := na\n                if not dead\n                    lqPool.remove(i)\n    // imPark:")
for name, edits in (("arr", [ARR]), ("mrg", [MRG]), ("dup", [MRG, LIVE]), ("dead", [DEAD])):
    s = src
    for a, b in edits:
        if s.count(a) != 1:
            print(f"  control {name}: anchor found {s.count(a)} times: {a[:70]!r}"); sys.exit(1)
        s = s.replace(a, b)
    open(f"{out}/S7_c{name}.pine", "w", encoding="utf-8").write(s)
PYEOF
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S7_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S7_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S7_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S7P_NQ60.json $PINE "${NQ[@]}" --append $PR --drawings & pids+=($!)
wave
run_if_stale $OUT/S7P_ES5.json $PINE "${ES[@]}" --append $PR --drawings & pids+=($!)
run_if_stale $OUT/S7P_BTC60.json $PINE "${BT[@]}" --append $PR --drawings & pids+=($!)
run_if_stale $OUT/S7P_NQ60_swing.json $PINE "${NQ[@]}" --inputs $OUT/s7_swing.inputs.json --append $PR --drawings & pids+=($!)
run_if_stale $OUT/S7P_ES5_scalp.json $PINE "${ES[@]}" --inputs $OUT/s7_scalp.inputs.json --append $PR --drawings & pids+=($!)
wave
run_if_stale $OUT/S7P_ES5_ob.json $PINE "${ES[@]}" --inputs $OUT/s7_ob.inputs.json --append $PR --drawings & pids+=($!)
run_if_stale $OUT/S7P_ES5_custom.json $PINE "${ESS[@]}" --inputs $OUT/s7_custom.inputs.json --append $PR --drawings & pids+=($!)
run_if_stale $OUT/S7P_ES5_on.json $PINE "${ESS[@]}" --inputs $OUT/s7_on.inputs.json --append $PR --drawings & pids+=($!)
run_if_stale $OUT/S7P_ES5_off.json $PINE "${ESS[@]}" --inputs $OUT/s7_off.inputs.json --append $PR --drawings & pids+=($!)
wave
for c in arr mrg dup dead; do run_if_stale $OUT/S7C_$c.json $OUT/S7_c$c.pine --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 & pids+=($!); done
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B10 cannot be evaluated"; exit 1; }

echo "References (ref_s4_htf_levels.py sha256 $(sha $R/ref_s4_htf_levels.py | cut -c1-16)…)"
while read -r stem args; do
  [ -f $R/out/$stem.csv.gz ] && [ $R/out/$stem.csv.gz -nt $R/ref_s4_htf_levels.py ] && [ $R/out/$stem.csv.gz -nt $R/refcommon.py ] && { echo "  reuse $stem"; continue; }
  echo "  ref   $stem <- $args"
  eval "$PY $R/ref_s4_htf_levels.py $args --quiet" > /dev/null 2>&1 || { echo "  FAIL ref_s4_htf_levels.py $args"; rr=1; }
done <<EOF
ref_s4_htf_levels_NQ_1h --data NQ_1h
ref_s4_htf_levels_ES_5m_b8000 --data ES_5m --bars 8000
ref_s4_htf_levels_BTC_1h_b8000 --data BTC_1h --bars 8000
EOF
[ $rr -eq 0 ] || { echo "a reference failed; B4 cannot be evaluated"; exit 1; }

PRUNS="S7P_NQ60 S7P_ES5 S7P_BTC60 S7P_NQ60_swing S7P_ES5_scalp S7P_ES5_ob S7P_ES5_custom S7P_ES5_on S7P_ES5_off"
echo "B2 · PARITY S7 asserts = 0 on every engine bar; B3 · caps (pool 40, registry 60, park 30, regions 40, dead ring 64)"
node -e '
const dir = process.argv[1]; let b2 = true, b3 = true;
const A = ["dupKeys", "mergeViol", "arriveViol", "deadLive"], C = { nPool: 40, nReg: 60, nPark: 30, nRegion: 40, nDead: 64 };
for (const run of process.argv.slice(2)) {
  const p = require(`${dir}/${run}.json`).plots, msg = [];
  for (const a of A) { const v = p[`PARITY S7 ${a} [L1]`]; if (!v) { msg.push(`${a} MISSING`); b2 = false; continue; }
    const nz = v.filter((x) => x !== null && x !== 0).length, nn = v.filter((x) => x !== null).length; if (nz || !nn) b2 = false; msg.push(`${a} ${nz}/${nn}`); }
  const cap = [];
  for (const [c, m] of Object.entries(C)) { const v = (p[`PARITY S7 ${c} [L1]`] || []).filter((x) => x !== null); const mx = v.length ? Math.max(...v) : NaN;
    const nzBars = v.filter((x) => x > 0).length; if (!(mx <= m)) b3 = false;
    if (["nPool", "nReg", "nRegion"].includes(c) && !nzBars && !run.endsWith("_off")) b3 = false;
    cap.push(`${c} max ${mx} (> 0 on ${nzBars})`); }
  console.log(`  [${run}] nonzero/engine bars: ${msg.join(", ")}; ${cap.join(", ")}`); }
console.log(b2 ? "B2: PASS" : "B2: FAIL"); console.log(b3 ? "B3: PASS" : "B3: FAIL"); process.exit((b2 ? 0 : 1) + (b3 ? 0 : 2));' "$(pwd)/$OUT" S7_NQ60 S7_ES5 S7_BTC60 $PRUNS || rc=1

echo "B4 · PD / PW / PM levels in lqReg / lqPool on the last bar against ref_s4_htf_levels.py (exact keys)"
$PY - "$OUT" "$R/out" "$DATA" <<'PYEOF' && echo "B4: PASS" || { echo "B4: FAIL"; rc=1; }
import json, sys, gzip, csv, math
out, rout, data = sys.argv[1:4]
SEC = {"D": 86400, "W": 604800, "M": 2628003}; SRC = {"D": 6, "W": 7, "M": 8}; COL = {"D": "pd", "W": "pw", "M": "pm"}
bad = 0
def num(s):
    return None if s in ("", None) else float(s)
for run, ref, dfile, per in (("S7P_NQ60", "NQ_1h", "NQ_1h", "DW"), ("S7P_ES5", "ES_5m_b8000", "ES_5m", "DW"),
                             ("S7P_BTC60", "BTC_1h_b8000", "BTC_1h", "DW"), ("S7P_NQ60_swing", "NQ_1h", "NQ_1h", "DWM")):
    j = json.load(open(f"{out}/{run}.json")); tm = j["times"]; n = len(tm); p = j["plots"]
    eng, hole = p["PROBE S7 engine"], p["PROBE S7 hole"]
    lab = [x["text"].split("|") for x in j["drawings"]["labels"] if str(x.get("text", "")).startswith("S7|")]
    barl = [x for x in lab if x[1] == "bar"]
    if len(barl) != 1:
        print(f"  [{run}] FAIL {len(barl)} S7|bar labels"); bad += 1; continue
    lastI, lastT, close, atr14, atrE, tick = int(barl[0][2]), int(barl[0][3]), float(barl[0][4]), float(barl[0][5]), float(barl[0][6]), float(barl[0][7])
    tk = lambda v: int(math.floor(v / tick + 0.5))
    pool = [(int(x[2]), int(x[3]), int(x[4]), int(x[5]), int(x[6]), float(x[7])) for x in lab if x[1] in ("pool", "park")]   # kind, src, tfSec, keyTk, formT, price
    poolK = {(k, t, f) for k, s, sec, t, f, px in pool}
    reg = [(int(x[2]), int(x[3]), int(x[4]), int(x[5]), int(x[6])) for x in lab if x[1] == "reg"]
    regK = {(k, t, f) for k, s, sec, t, f in reg}
    rows = list(csv.DictReader(gzip.open(f"{rout}/ref_s4_htf_levels_{ref}.csv.gz", "rt")))[:n]
    bars = list(csv.DictReader(gzip.open(f"{data}/{dfile}.csv.gz", "rt")))[:n]
    if len(rows) != n or any(int(float(r["time"])) != t for r, t in zip(rows, tm)) or any(int(float(b["time"])) != t for b, t in zip(bars, tm)) or lastI != n - 1:
        print(f"  [{run}] FAIL the run, the reference and the data do not cover the same {n} bars"); bad += 1; continue
    hi = [float(b["high"]) for b in bars]; lo = [float(b["low"]) for b in bars]
    holeT = [tm[i] for i in range(n) if hole[i] == 1]
    msg = []
    for P in per:
        c = COL[P]; keys = set(); starts = set(); first = {}
        for i, r in enumerate(rows):
            T = num(r[c + "T"])
            if T is None: continue
            T = int(T); starts.add(T); first.setdefault(T, i)
            keys.add((0, tk(float(r[c + "H"])), T)); keys.add((1, tk(float(r[c + "L"])), T))
        # (a) registry entries of this source; (b) pool / park objects of the calendar timeframe opening a period
        ra = [e for e in reg if e[1] == SRC[P]]; ba = [e for e in ra if (e[0], e[3], e[4]) not in keys]
        # (points only: an HTF FVG zone on the D / W row also carries the calendar tfSec and a period-opening formT)
        pb = [o for o in pool if o[0] in (0, 1) and o[2] == SEC[P] and o[4] in starts]; bb = [o for o in pb if (o[0], o[3], o[4]) not in keys]
        # (d) a pool / park object holding a reference key: its price on or beyond the key's level (outward merges only)
        pk = [o for o in pool if (o[0], o[3], o[4]) in keys]; bd = [o for o in pk if (o[5] < o[3] * tick - tick / 2 if o[0] == 0 else o[5] > o[3] * tick + tick / 2)]
        bad += len(ba) + len(bb) + len(bd)
        # (c) the latest levels: in lqReg exactly when pushed (engine arrival bar with the new-period flag, untraded on it,
        # no HOLE in (formT, arrival]) and never traded on a later engine bar; a traded one is in neither lqReg nor lqPool
        r = rows[-1]; T = num(r[c + "T"]); lat = []
        if T is not None:
            T = int(T); a = first[T]
            for kind, lvl in ((0, float(r[c + "H"])), (1, float(r[c + "L"]))):
                key = (kind, tk(lvl), T)
                tr = (lambda i: hi[i] > lvl) if kind == 0 else (lambda i: lo[i] < lvl)
                pushed = a > 0 and num(rows[a - 1][c + "T"]) is not None and eng[a] == 1 and not tr(a) and not any(T < h <= tm[a] for h in holeT)
                raided = any(eng[i] == 1 and tr(i) for i in range(a + 1, n))
                want = pushed and not raided
                inR, inP = key in regK, key in poolK
                ok = inR == want
                bad += 0 if ok else 1
                d = abs(lvl - close) / atrE
                lat.append(f"{'H' if kind == 0 else 'L'} {lvl:g} (arrival {a}{'' if pushed else ', not pushed'}{', traded' if raided else ''}): reg {int(inR)}, pool {int(inP)}, {d:.1f} atrE{'' if ok else ' FAIL'}")
        msg.append(f"{P}: reg {len(ra)} ({len(ba)} bad), pool/park {len(pb)} ({len(bb)} bad), keyed objects {len(pk)} ({len(bd)} inside their level); latest " + "; ".join(lat))
    nCar = sum(1 for o in pool if o[1] in (6, 7, 8) and o[2] not in SEC.values())
    print(f"  [{run}] last bar {lastI}: " + " | ".join(msg) + f" | merged carriers (calendar source on a chart key) {nCar}")
sys.exit(1 if bad else 0)
PYEOF

echo "B5 · M05 region invariants and pool states (probe, every engine bar of every probe run)"
node -e '
const dir = process.argv[1]; let ok = true;
const K = ["span", "prim", "count", "cover", "bits", "state", "key"];
for (const run of process.argv.slice(2)) {
  const p = require(`${dir}/${run}.json`).plots, msg = [];
  for (const k of K) { const v = p[`PROBE S7 ${k}`]; if (!v) { msg.push(`${k} MISSING`); ok = false; continue; }
    const nz = v.filter((x) => x !== null && x !== 0).length, nn = v.filter((x) => x !== null).length; if (nz || !nn) ok = false; msg.push(`${k} ${nz}/${nn}`); }
  const reg = (p["PARITY S7 nRegion [L1]"] || []).filter((x) => x !== null), pool = (p["PARITY S7 nPool [L1]"] || []).filter((x) => x !== null);
  const multi = reg.reduce((s, x, i) => s + (x > 0 && x < pool[i] ? 1 : 0), 0);
  console.log(`  [${run}] nonzero/engine bars: ${msg.join(", ")}; bars with fewer regions than members ${multi}`); }
console.log(ok ? "B5: PASS" : "B5: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" $PRUNS || rc=1

echo "B6 · style source switches (ARCH §17.2): mask on every bar and the sources present on the last bar"
$PY - "$OUT" <<'PYEOF' && echo "B6: PASS" || { echo "B6: FAIL"; rc=1; }
import json, sys
out = sys.argv[1]
# bits: 1 chart swings, 2 HTF swings, 4 STF swings, 8 PD, 16 PW, 32 PM, 64 sessions, 128 EQ, 256 range, 512 chart FVG, 1024 HTF FVG
DAY = 1 + 2 + 4 + 8 + 16 + 64 + 128 + 256 + 512 + 1024
WANT = {"Scalping": 1 + 8 + 64 + 128 + 512, "Day": DAY, "Swing": 2 + 8 + 16 + 32 + 64 + 128 + 256 + 1024, "Custom": DAY, "On": 2047, "Off": 0}
# sources (Liq.src) a style may put in lqPool / lqReg / imPark: 0 chart swing, 1 STF, 2 HTF (pivots, HTF FVG), 3-5, 9
# sessions, 6 PD, 7 PW, 8 PM, 12 range, 13 chart FVG / OB (the custom session 10 and OR 11 are OFF by default)
ALLOW = {"Scalping": {0, 3, 4, 5, 6, 9, 13}, "Day": {0, 1, 2, 3, 4, 5, 6, 7, 9, 12, 13}, "Swing": {2, 3, 4, 5, 6, 7, 8, 9, 12},
         "Custom": {0, 1, 2, 3, 4, 5, 6, 7, 9, 12, 13}, "On": set(range(15)) - {10, 11}, "Off": set()}
bad = 0
for run, style in (("S7P_NQ60", "Day"), ("S7P_ES5", "Day"), ("S7P_BTC60", "Day"), ("S7P_NQ60_swing", "Swing"), ("S7P_ES5_scalp", "Scalping"),
                   ("S7P_ES5_ob", "Day"), ("S7P_ES5_custom", "Custom"), ("S7P_ES5_on", "On"), ("S7P_ES5_off", "Off")):
    j = json.load(open(f"{out}/{run}.json")); m = j["plots"]["PROBE S7 switches"]
    nb = sum(1 for v in m if v != WANT[style])
    lab = [x["text"].split("|") for x in j["drawings"]["labels"] if str(x.get("text", "")).startswith("S7|")]
    src = sorted({int(x[3]) for x in lab if x[1] in ("pool", "reg", "park")})
    out_ = [s for s in src if s not in ALLOW[style]]
    bad += nb + len(out_)
    print(f"  [{run}] {style}: mask {WANT[style]} on {len(m) - nb} of {len(m)} bars; last-bar sources {src}" + (f" NOT ALLOWED {out_}" if out_ else ""))
sys.exit(1 if bad else 0)
PYEOF

echo "B7 · negative controls (ES 5m, first 4,000 bars): each assert fires on its test copy"
node -e '
const dir = process.argv[1]; let ok = true;
for (const [c, a] of [["arr", "arriveViol"], ["mrg", "mergeViol"], ["dup", "dupKeys"], ["dead", "deadLive"]]) {
  const v = require(`${dir}/S7C_${c}.json`).plots[`PARITY S7 ${a} [L1]`] || []; const n = v.filter((x) => x !== null && x > 0).length;
  if (!n) ok = false; console.log(`  [S7C_${c}] ${a} > 0 on ${n} bars (need > 0)`); }
console.log(ok ? "B7: PASS" : "B7: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B8 · regression: PARITY S2 DOL Price = DOL Price on S7 (gated); DOL Price against S6 (reported)"
node -e '
const dir = process.argv[1]; let ok = true;
const cmp = (a, b) => { let mm = 0, first = -1; for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) { mm++; if (first < 0) first = i; } return [mm, first]; };
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const s7 = require(`${dir}/S7_${t}.json`).plots; let s6 = null; try { s6 = require(`${dir}/S6_${t}.json`).plots; } catch (e) {}
  const a = s7["DOL Price"], b = s7["PARITY S2 DOL Price"];
  if (!a || !b) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  const [m2, f2] = cmp(a, b); const [m6, f6] = s6 ? cmp(a, s6["DOL Price"]) : [NaN, -1];
  const nn = a.filter((x) => x !== null).length, nn6 = s6 ? s6["DOL Price"].filter((x) => x !== null).length : NaN;
  const hit = (p) => (p ? (p["Ledger hit rate [R]"] || []).filter((x) => x !== null).slice(-1)[0] : "n/a");
  console.log(`  [${t}] ${a.length} bars: S2 parity ${m2} mismatches${f2 >= 0 ? " (first " + f2 + ")" : ""}; vs S6 ${m6} bars differ${f6 >= 0 ? " (first " + f6 + ")" : ""}; bars with a target S7 ${nn}, S6 ${nn6}; ledger hit rate S7 ${hit(s7)}, S6 ${hit(s6)}`);
  if (m2) ok = false; }
console.log(ok ? "B8: PASS" : "B8: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B9 · provider bookkeeping: missing timeframes and unknown tickers (0 required)"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of process.argv.slice(2)) { const j = require(`${dir}/${t}.json`), m = j.meta;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [], w = (j.warnings || []).reduce((s, x) => s + x.count, 0); if (mt.length || ut.length || w) ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}, runtime warnings ${w}`); }
console.log(ok ? "B9: PASS" : "B9: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S7_NQ60 S7_ES5 S7_BTC60 $PRUNS || rc=1

echo "B10 · PineTS ms/bar, S7 against S6 (reported, not gated)"
for t in NQ60 ES5 BTC60; do
  s7=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S7_$t.log 2>/dev/null)
  s6=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S6_$t.log 2>/dev/null)
  f() { [ -n "$1" ] && awk -v s="$1" 'BEGIN { split(s, a, " "); printf "%.2f ms/bar (%s bars, %s ms)", a[4] / a[1], a[1], a[4] }' || printf "no log"; }
  echo "  [$t] S7 $(f "$s7"); S6 $(f "$s6")"
done
echo "B10: REPORTED"

echo "B11 · validator: 0 errors and no new error or warning against S6"
node $VP/validate.cjs --json $OUT/S7_val_s6.json --quiet $S6 > /dev/null
node $VP/validate.cjs --json $OUT/S7_val_s7.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S6: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S7: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S6 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S6 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B11: PASS" : "B11: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S7_val_s6.json" "$(pwd)/$OUT/S7_val_s7.json" || rc=1
exit $rc
