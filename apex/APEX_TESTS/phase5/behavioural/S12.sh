#!/usr/bin/env bash
# S12 behavioural acceptance (BUILD_PLAN S12 "M21 Calibration: probes, block ring, OE50, gate; v2 ledger removal";
# ARCH §3.2, §4.2 E2 / E15, §6.1, §10.2-§10.6, §13.6, §17.5 ⑪; §20.2 R-20, R-39, R-40, R-64, R-72, R-73, R-89,
# R-103-R-106; the carry-forward brief briefs/S12.md), run by step_gate.sh 12 from the repository root.
# S11 = snapshots/S11.pine. The reference is ref/ref_s12_calib.py (usage card ref_s12_calib.md): `check` recomputes
# M21 from the exported S12P probe stream ("Export S12 Probe Stream", the transient test hook, OFF by default) and the
# chart. The regression runs reuse the G4 runs of this gate (out/S12_NQ60.json, S12_ES5.json, S12_BTC60.json) and
# S11's (out/S11_*.json). PineTS keeps every series' history (about 0.4-0.5 MB per bar on this script), so the long
# runs (NQL_1h, BTC 4h) run one at a time with a larger V8 heap; the others run in waves of three.
#   B1 static (comments stripped): the v2 ledger and the dead helpers gone (whole words: type Trial, openT, the st* /
#      ttHit / maeHit / roll50 / dHit arrays, f_openTrial, f_step, f_book, useLedger, warmup, G_ACC, hitOut, f_pot,
#      f_expPhi, f_wilson, f_logit, f_sigm; the v2 survival surface sUp, sDn, f_bump, f_surv, f_empPoT, f_potBase;
#      fwdHi / fwdLo; "ledger" and "Accuracy" in code) and the kept ones present (f_wilsonZ, f_race, f_invalidation);
#      FX_N = 34 with the one CAL-04 row; the M21 constants (CAL_NS 142, CAL_ST 144, CAL_SLOPE 50, CAL_BHIX 1.33) and
#      the per-run W_cal / W_blk / W_blkτ / B_max lines; τ strides (calTau % H_SP, calTau % CAL_SLOPE; never bar_index);
#      hiH / loH at global scope; max_bars_back = 500; the read API (f_shift: 0 with the learner Off or an na bucket;
#      f_isK4 = k4On; f_pDisp, pDispUp / pDispDn as S11 has them); reachUp / reachDn, k4HalfUp / k4HalfDn and the gate
#      interfaces at global scope; the three inputs (Level Learner, Calibration Window + Window Bars in group ⑪;
#      Export S12 Probe Stream OFF, outside ⑪); the 11 PARITY S12 plots (tagged, cGhost, data window, no "%"); M21
#      reads nothing from M20 (brief conflict 6: no m20 / M20State / coneQ in its five code sections).
#   B2 (card items 37, 38, 41, 42) ref_s12_calib.py check MATCH on NQ 1h (5 HOLE bars) and BTC 1h 8,000 (H = 60):
#      probe outcomes = the brute force (y, status), n / k / S / V and the optional columns within 1e-9 relative (floor
#      1), counts and na exact, 0 records before t0 + H, HOLE windows discarded and counted (disc = 1,000 x HOLE).
#   B3 (card item 40) the skipped-resolution copy (skipdata mode "open": NaN opens make dataOK false on runs of 1, 3, 7
#      and 420 bars): late resolutions read hiH[j' - H] / loH[j' - H] and match, lags over 400 are discarded (code 1).
#   B4 (card item 39) stress: Custom H = 5, W_cal Custom 20,000 on BTC 4h and BTC 1D: exit 0, no collection-size error,
#      0 runtime warnings, nBlk never above 253 (B_max), and the check MATCHes there too.
#   B5 (card item 43) the "%" scan (ref scan-pct on --drawings runs): "%" only where k4On is 1 or the number is R.
#   B6 (card item 44; R-39, DEV-48) T5 start-point on NQL_1h at H = 20, skips 250 and 1,000 (the later run is skip
#      1,000): pool differences first, then the gated identity of pDisp (and OE50's shifts) from W_cal + H + 513 bars
#      plus at most one block, then the history-dependent columns (k4On, S, V, ...) reported.
#   B7 (card items 22, 36; SUT-R AC-20) the level learner: On = Auto on every plot; Off gives p_disp = clamp(prior,
#      0.01, 0.99) on every bar while probes, blocks and the discard counters run as under Auto.
#   B8 (card items 34, 36) regression against S11 with the default inputs: every kept plot equal on every bar, only
#      "Ledger hit rate [R]" gone, the 11 PARITY S12 plots new, alerts equal (NQ 1h, ES 5m, BTC 1h); the export hook
#      changes no plot and adds only S12P alerts (NQ 1h, BTC 1h).
#   B9 (card item 35, brief L-TAG note) L-WORDS flags no source line with "Accuracy" (S11's "Accuracy Engine" finding
#      is the control); L-TAG on alert() messages reported only.
#   B10 (card items 17, 45; reported) gate clause shares at updates (NQ 1h, BTC 1h), ring saturation and k4On flicker,
#      with the clauses that turn k4On off and on.
#   B11 provider bookkeeping: 0 missing timeframes, 0 unknown tickers, 0 runtime warnings on every S12 run.
#   B12 PineTS ms/bar, S12 against S11's G4 runs (gated at 2x, as S11).
#   B13 validator: 0 errors and no error or warning that S11 did not have.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S11=$P5/snapshots/S11.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python; PY="$PYB -I"
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: behavioural/S9.sh's helper, unchanged (a run is reused only when its script,
# data, --lower files, inputs, --skip, --bars end and, with --append or --symbol-info, its argument sidecar match).
run_if_stale() {
  local out=$1 script=$2; shift 2
  local want_s want_d data inputs="{}" skip=0 bars="" lower="" a prev="" args="$*" app=""
  want_s=$(sha "$script"); data=""
  for a in "$@"; do
    [ "$prev" = --data ] && data=$a; [ "$prev" = --inputs ] && inputs=$a; [ "$prev" = --lower ] && lower="$lower $a"
    [ "$prev" = --skip ] && skip=$a; [ "$prev" = --bars ] && bars=$a; [ "$prev" = --append ] && app="$app $(sha "$a")"
    [ "$prev" = --symbol-info ] && app="$app $(sha "$a")"; prev=$a; done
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


echo "B1 · S12 static checks (comments stripped; ARCH §6.1, §10, §17.5 ⑪; R-106; brief items 5, 7, 13-32, 48)"
node -e '
const fs = require("fs");
const strip = (file) => fs.readFileSync(file, "utf8").split("\n").map((l) => {
  let o = "", q = null;
  for (let i = 0; i < l.length; i++) { const c = l[i];
    if (q) { o += c; if (c === "\\") { o += l[i + 1] || ""; i++; } else if (c === q) q = null; continue; }
    if (c === "\"" || c === "\x27") { q = c; o += c; continue; }
    if (c === "/" && l[i + 1] === "/") break; o += c; }
  return o; });
const s12 = strip(process.argv[1]), s11 = strip(process.argv[2]);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
const word = (id) => new RegExp("(^|[^A-Za-z0-9_.])" + id + "(?![A-Za-z0-9_])");
const has = (re) => s12.some((l) => re.test(l.trimEnd()));
const cnt = (re) => s12.filter((l) => re.test(l)).length;
// removals (card items 23-25; dead-code register rows 1-4) and what stays
const gone = ["Trial", "openT", "stN", "stK", "stBars", "stMae", "ttHit", "maeHit", "roll50", "dHit", "f_openTrial", "f_step", "f_book",
  "useLedger", "warmup", "G_ACC", "hitOut", "f_pot", "f_expPhi", "f_wilson", "f_logit", "f_sigm",
  "sUp", "sDn", "f_bump", "f_surv", "f_empPoT", "f_potBase", "fwdHi", "fwdLo"];
const left = gone.filter((id) => s12.some((l) => word(id).test(l)));
if (left.length) fail(`removed names still present: ${left.join(", ")}`);
const was = gone.filter((id) => s11.some((l) => word(id).test(l)));
if (cnt(/ledger/i)) fail(`"ledger" in code: ${cnt(/ledger/i)} line(s)`);
if (cnt(/Accuracy/)) fail(`"Accuracy" in code: ${cnt(/Accuracy/)} line(s)`);
if (cnt(/Ledger hit rate/)) fail("the plot \"Ledger hit rate [R]\" is still present");
for (const id of ["f_wilsonZ", "f_race", "f_invalidation"]) if (!has(new RegExp("^" + id + "\\("))) fail(`${id} must be kept (card item 25)`);
// the registry row (brief item 48)
if (!has(/^const int\s+FX_N\s+= 34$/) || !has(/^const int\s+FX_CAL4\s+= 33$/)) fail("FX_N = 34 and FX_CAL4 = 33");
if (cnt(/Feat\.new\("CAL-04", "K4 gate on", "RG-9", "cat\.", 4\)/) !== 1) fail("one CAL-04 registry row (K4 gate on, RG-9, cat., K4)");
if (cnt(/fxReg\.setRow\(FX_CAL4, m21\.k4On \? 1\.0 : 0\.0, m21\.nUpd > 0 \? DQ_VALID : DQ_INSUFFICIENT\)/) !== 1) fail("CAL-04 written once from k4On, INSUFFICIENT until the gate has run");
// constants and the per-run lines (card items 14, 16, 22; ARCH §10.4; R-40)
const K = { CAL_NS: "142", CAL_ST: "144", CAL_SLOPE: "50", CAL_BHIX: "1.33", CAL_BLOX: "0.75", CAL_DOFF: "0.06", CAL_DON: "0.05",
  CAL_NBMIN: "150.0", CAL_HWMIN: "0.05", CAL_Z: "1.96", CAL_CSR: "10.0", CAL_CSA: "0.05", CAL_DRIFT: "0.01", CAL_ECEN: "2000" };
for (const [k, v] of Object.entries(K)) if (!has(new RegExp("^const (?:int|float)\\s+" + k + "\\s*=\\s*" + v.replace(/\./g, "\\.") + "$"))) fail(`const ${k} = ${v} missing`);
const L = [/^int\s+CAL_W\s+= wCalMode == "Custom" \? wCalIn : H_WCAL$/, /^int\s+CAL_BD\s+= math\.round\(86400\.0 \/ chSec\)$/,
  /^float\s+CAL_WBLK = math\.max\(math\.max\(2\.0 \* H, math\.min\(math\.max\(4\.0 \* H, CAL_BD\), CAL_W \/ 25\.0\)\), math\.ceil\(CAL_W \/ 250\.0\)\)$/,
  /^int\s+CAL_WBT\s+= math\.ceil\(CAL_WBLK \/ CAL_RTPL\)$/, /^int\s+CAL_BMAX = math\.ceil\(CAL_W \/ CAL_WBLK\) \+ 3$/,
  /^int\s+CAL_QMAX = 14 \* \(math\.ceil\(H \/ float\(H_SP\)\) \+ 1\)$/, /^int\s+H_WCAL\s+= math\.max\(10000, 1300 \* H_SP\)$/];
for (const re of L) if (!has(re)) fail(`per-run line missing: ${re.source.slice(1, 60)}…`);
if (!has(/ring = array\.new<float>\(CAL_BMAX \* CAL_ST, 0\.0\)/)) fail("the block ring is one flat float array of B_max·144");
// τ strides (card item 13, 28; ref §2.5): never bar_index
if (cnt(/^\s+if warm and calTau % H_SP == 0$/) !== 1) fail("probe issue on τ mod S_p = 0 (warm engine bars)");
if (cnt(/^\s+if calTau % CAL_SLOPE == 0$/) !== 1) fail("slope refresh on τ mod 50 = 0");
if (cnt(/bar_index\s*%\s*(H_SP|CAL_SLOPE)/)) fail("a stride on bar_index");
// O(1) resolution reads (card item 15) and the history buffer
if (!has(/^float hiH\s+= ta\.highest\(high, H\)$/) || !has(/^float loH\s+= ta\.lowest\(low, H\)$/)) fail("hiH / loH at global scope, every bar");
if (!has(/^indicator\(.*max_bars_back = 500,/)) fail("max_bars_back = 500 (lag <= 400 late reads)");
// the read API (edge E-1; card item 21) and what must not change
const i1 = s12.findIndex((l) => /^f_shift\(int bucket\) =>$/.test(l)), i2 = s12.findIndex((l) => /^f_isK4\(\) =>$/.test(l));
if (i1 < 0 || !/^\s+calLearn and not na\(bucket\) \? m21\.shift\.get\(bucket - 1\) : 0\.0$/.test(s12[i1 + 1])) fail("f_shift: the bucket shift, 0 with the learner Off or an na bucket");
if (i2 < 0 || !/^\s+m21\.k4On$/.test(s12[i2 + 1])) fail("f_isK4 returns k4On");
const m21decl = s12.findIndex((l) => /^var M21State\s+m21\s+= M21State\.new\(/.test(l));
if (m21decl < 0 || m21decl > i1) fail("the M21 state is declared before the read API (no forward reference)");
for (const re of [/^f_pDisp\(float p, float d\) =>$/, /^float pDispUp = f_pDisp\(m17\.pUp, m17\.dUp\)$/, /^float pDispDn = f_pDisp\(m17\.pDn, m17\.dDn\)$/]) {
  const a = s12.filter((l) => re.test(l)).length, b = s11.filter((l) => re.test(l)).length; if (a !== 1 || b !== 1) fail(`${re.source} must be the S11 line (S12 ${a}, S11 ${b})`); }
const fp = (t) => { const i = t.findIndex((l) => /^f_pDisp\(float p, float d\) =>$/.test(l)); return t[i + 1]; };
if (fp(s12) !== fp(s11)) fail("f_pDisp body changed");
// interfaces at global scope (card items 29, 31, 32)
for (const id of ["oeShift", "driftFired", "calN", "calV", "calDeff", "gateA", "gateC", "gateD", "gateE", "gateE2", "gateF", "k4On", "reachUp", "reachDn", "k4HalfUp", "k4HalfDn"])
  if (!has(new RegExp("^(?:array<float>|bool|float|int)\\s+" + id + "\\s+="))) fail(`interface ${id} not at global scope`);
if (!has(/^float reachUp\s+= not na\(bestUp\) and k4On and k4gUp \? pDispUp : na$/) || !has(/^float reachDn\s+= not na\(bestDn\) and k4On and k4gDn \? pDispDn : na$/)) fail("Reach = pDisp only with T, k4On and k4G[b(d̃)]");
// inputs (card item 22; brief conflict 4: the hook outside group ⑪)
if (!has(/^string learnIn\s+= input\.string\("Auto", "Level Learner", options = \["Auto", "On", "Off"\], group = G_ADV, display = display\.none,$/)) fail("Level Learner input (Auto / On / Off, ⑪, display none)");
if (!has(/^string wCalMode = input\.string\("Auto", "Calibration Window", options = \["Auto", "Custom"\], group = G_ADV,/)) fail("Calibration Window input");
if (!has(/^int\s+wCalIn\s+= input\.int\(10000, "Window Bars", minval = 5000, maxval = 20000, step = 1000, group = G_ADV, inline = "wcal", display = display\.none, active = wCalMode == "Custom",$/)) fail("Window Bars input (5,000-20,000, active on Custom)");
if (!has(/^bool\s+exportS12 = input\.bool\(false, "Export S12 Probe Stream", group = G_TEST, display = display\.none,$/) || !has(/^const string G_TEST = "Test Hooks"$/)) fail("Export S12 Probe Stream: OFF, in its own group");
const ia = s12.findIndex((l) => /^if exportS12 and str\.length\(calMsg\) > 0$/.test(l));
if (ia < 0 || !/^\s+alert\("S12P\|v1\|" \+ str\.tostring\(bar_index\) \+ "\|" \+ calMsg, alert\.freq_all\)$/.test(s12[ia + 1]) || cnt(/"S12P\|/) !== 1) fail("the one S12P alert, sent only while exportS12 is on");
// M21 reads nothing from M20 (brief conflict 6; ARCH §3.1 row 21): no m20 / M20State / coneQ in the five M21 sections
const raw = fs.readFileSync(process.argv[1], "utf8").split("\n"), hdr = (l) => /^\s*\/\/ ── /.test(l);
const secs = raw.map((l, i) => (/^\s*\/\/ ── (M21 |E2 · M21 |E15 · M21 )/.test(l) ? i : -1)).filter((i) => i >= 0);
let m20 = 0;
for (const a of secs) { let b = a + 1; while (b < raw.length && !hdr(raw[b])) b++; for (let i = a; i < b; i++) if (/\bm20\.|M20State|\bconeQ\(/.test(s12[i])) m20++; }
if (secs.length !== 5 || m20) fail(`M21 sections ${secs.length} (need 5), reads of M20 in them ${m20}`);
// the 11 PARITY S12 plots (card item 7; ref §2.2, §2.5)
const p12 = s12.filter((l) => /^plot\(.*"PARITY S12 /.test(l.trim()));
const want = ["n [L1]", "k [L1]", "S [L2]", "V [L2]", "pDispUp [K3·L4]", "pDispDn [K3·L4]", "k4On [L4]", "G [L1]", "nBlk [L1]", "disc [L1]", "deff [L2]"];
if (p12.length !== 11 || want.some((t) => !p12.some((l) => l.includes(`"PARITY S12 ${t}", color = cGhost, display = display.data_window)`)))) fail(`PARITY S12 plots: ${p12.length} (need the 11 titles, cGhost, data window)`);
if (s12.some((l) => /^\s*plot(shape|char)?\(.*"[^"]*%[^"]*"/.test(l))) fail("a \"%\" in a plot title");
console.log(`  ${gone.length} removed names (${was.length} present at S11, ${left.length} now); ${secs.length} M21 sections, ${m20} M20 reads; ${Object.keys(K).length} constants, ${L.length} per-run lines; ${p12.length} PARITY S12 plots`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S11" || rc=1

NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower $DATA/BTC_15m.csv.gz@15)
NQL=(--data $DATA/NQL_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQL_5m.csv.gz@5)
SKD=$OUT/S12_NQ_1h_skips.csv.gz
X='{"Export S12 Probe Stream": true}'
# BTC 4h stress, capped at the first 21,000 bars: PineTS keeps every series' history, and the whole file (32,556 bars)
# needs 15-18 GB, more than this machine has. 21,000 bars already fill the ring (ref_s12_calib stress: max 252 of
# B_max 253 blocks, with window evictions), which is what B4 tests; the uncapped figure is the reference's.
STRESS4H_BARS="--bars 21000"
ST='{"Trading Style": "Custom", "Horizon": "5 (Custom style)", "Calibration Window": "Custom", "Window Bars": 20000, "Export S12 Probe Stream": true}'
T5='{"Horizon": "20", "Export S12 Probe Stream": true}'
echo "Runs (S12 = $PINE sha256 $(sha $PINE | cut -c1-16)…)"
# the skipped-resolution copy (ref_s12_calib.md §3 step 3); deterministic, so its SHA-256 is fixed
[ -f $SKD ] || $PY $R/ref_s12_calib.py skipdata --data NQ_1h --H 60 --out $SKD --n 10 --run-len 1,3,7 --long-run 420 --first 1500 --every 300 > /dev/null
echo "  skip copy $SKD sha256 $(sha $SKD | cut -c1-16)… (9bf54b218093d546 expected)"
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
# the regression runs: this gate's own G4 runs (reused when fresh; made here when the script runs alone) and S11's
run_if_stale $OUT/S12_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S12_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S12_BTC60.json $PINE "${BT[@]}" & pids+=($!)
wave
run_if_stale $OUT/S11_NQ60.json $S11 "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S11_ES5.json $S11 "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S11_BTC60.json $S11 "${BT[@]}" & pids+=($!)
wave
run_if_stale $OUT/S12X_NQ60.json $PINE "${NQ[@]}" --inputs "$X" --drawings & pids+=($!)
run_if_stale $OUT/S12X_BTC60.json $PINE "${BT[@]}" --inputs "$X" --drawings & pids+=($!)
run_if_stale $OUT/S12X_NQ60_SKIP.json $PINE --data $SKD --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs "$X" & pids+=($!)
wave
run_if_stale $OUT/S12L_OFF_NQ60.json $PINE "${NQ[@]}" --inputs '{"Level Learner": "Off"}' & pids+=($!)
run_if_stale $OUT/S12L_ON_NQ60.json $PINE "${NQ[@]}" --inputs '{"Level Learner": "On"}' & pids+=($!)
run_if_stale $OUT/S12X_STRESS_BTC1D.json $PINE --data $DATA/BTC_1D.csv.gz --tf D --symbol BTC --inputs "$ST" & pids+=($!)
wave
# the long runs, one at a time (PineTS memory, not the script's: TradingView keeps only max_bars_back of history)
export NODE_OPTIONS="--max-old-space-size=14336"
run_if_stale $OUT/S12X_NQL20_S1000.json $PINE "${NQL[@]}" --skip 1000 --inputs "$T5" || rr=1
run_if_stale $OUT/S12X_NQL20_S250.json $PINE "${NQL[@]}" --skip 250 --inputs "$T5" || rr=1
run_if_stale $OUT/S12X_STRESS_BTC4H.json $PINE --data $DATA/BTC_4h.csv.gz --tf 240 --symbol BTC $STRESS4H_BARS --inputs "$ST" || rr=1
unset NODE_OPTIONS
[ $rr -eq 0 ] || { echo "a run failed; B2-B13 cannot be evaluated"; exit 1; }

chk() {  # chk TAG RUN PARAMS: ref_s12_calib.py check -> out/S12_chk_TAG.{txt,json}
  $PY $R/ref_s12_calib.py check --pinets $OUT/$2.json --params "$3" --json $OUT/S12_chk_$1.json > $OUT/S12_chk_$1.txt 2>&1; local e=$?
  echo "  [$1] exit $e: $(head -1 $OUT/S12_chk_$1.txt)"; return $e; }
echo "B2 · ref_s12_calib.py check (probes vs the brute force; n / k / S / V and the optional columns; 1e-9, floor 1)"
b2=0
chk NQ60 S12X_NQ60 '{"H": 60}' || b2=1
chk BTC60 S12X_BTC60 '{"H": 60}' || b2=1
$PYB -I - "$OUT" <<'PYEOF' || b2=1
import json, os, sys
OUT = sys.argv[1]; ok = True
for tag, hole_min in (("NQ60", 1), ("BTC60", 0)):
    j = json.load(open(os.path.join(OUT, f"S12_chk_{tag}.json")))
    o, i, rg = j["outcomes"], j["issue"], j["ring"]
    bad = {k: o[k] for k in ("status_mismatch", "resbar_mismatch", "y_mismatch", "contributes_before_t0_plus_H", "y_bf_vs_o1_ref") if o[k]}
    bad.update({k: i[k] for k in ("bad_schedule", "duplicates", "bucket_mismatch", "role1_gt1_per_side", "pDisp_mismatch") if i[k]})
    if o["hole"] < hole_min: bad["hole windows"] = o["hole"]
    if i["max_per_bar"] > 14: bad["max_per_bar"] = i["max_per_bar"]
    if rg["counters"]["queueCapDrops"]: bad["queueCapDrops"] = rg["counters"]["queueCapDrops"]
    ok = ok and not bad and j["ok"] is True
    print(f"  [{tag}] probes {j['stream'].get('issued')}, kept {o['kept']}, HOLE {o['hole']}, late {o['late']}, pending {o['pending']}; "
          f"y / status / resolution-bar mismatches {o['y_mismatch']} / {o['status_mismatch']} / {o['resbar_mismatch']}; "
          f"records before t0 + H {o['contributes_before_t0_plus_H']}; max {i['max_per_bar']} per issue bar; queue max "
          f"{rg['counters']['queueMax']}{'; ' + str(bad) if bad else ''}")
sys.exit(0 if ok else 1)
PYEOF
echo "B2: $([ $b2 -eq 0 ] && echo PASS || echo FAIL)"; [ $b2 -eq 0 ] || rc=1

echo "B3 · skipped resolution bars (skipdata \"open\": late reads hiH[j' - H] / loH[j' - H]; lag > 400 discarded, code 1)"
b3=0
chk SKIP S12X_NQ60_SKIP '{"H": 60}' || b3=1
$PYB -I - "$OUT" <<'PYEOF' || b3=1
import json, os, sys
j = json.load(open(os.path.join(sys.argv[1], "S12_chk_SKIP.json"))); o = j["outcomes"]
ok = o["late_resolutions"] > 0 and o["late"] > 0 and not (o["status_mismatch"] or o["resbar_mismatch"] or o["y_mismatch"] or o["contributes_before_t0_plus_H"])
print(f"  late resolutions {o['late_resolutions']} (0 mismatches required), late discards (lag > 400) {o['late']}, HOLE {o['hole']}; "
      f"y / status / resolution-bar mismatches {o['y_mismatch']} / {o['status_mismatch']} / {o['resbar_mismatch']}")
sys.exit(0 if ok else 1)
PYEOF
echo "B3: $([ $b3 -eq 0 ] && echo PASS || echo FAIL)"; [ $b3 -eq 0 ] || rc=1

echo "B4 · stress: Custom H = 5, W_cal 20,000 (BTC 4h${STRESS4H_BARS:+ $STRESS4H_BARS}, BTC 1D): no collection error, nBlk <= 253"
b4=0
for t in BTC4H BTC1D; do
  chk STRESS_$t S12X_STRESS_$t '{"H": 5, "W_cal": 20000}' || b4=1
  node -e '
const j = require(process.argv[1]), log = require("fs").readFileSync(process.argv[2], "utf8");
const nb = j.plots["PARITY S12 nBlk [L1]"].filter((v) => v !== null), mx = Math.max(...nb), w = (j.warnings || []).reduce((s, x) => s + x.count, 0);
const coll = /collection|too large|out of range|Array index|max size/i.test(log);
const first = j.plots["PARITY S12 nBlk [L1]"].findIndex((v) => v === mx);
console.log(`  [${process.argv[3]}] ${j.times.length} bars, ${j.meta.ms} ms; nBlk max ${mx} (first at bar ${first}; B_max 253); runtime warnings ${w}; collection error in log ${coll}`);
process.exit(mx <= 253 && !w && !coll ? 0 : 1);' "$(pwd)/$OUT/S12X_STRESS_$t.json" "$(pwd)/$OUT/S12X_STRESS_$t.log" $t || b4=1
done
echo "B4: $([ $b4 -eq 0 ] && echo PASS || echo FAIL)"; [ $b4 -eq 0 ] || rc=1

echo "B5 · the \"%\" scan (labels at the end of each --drawings run and every alert, S12P excluded)"
b5=0
for t in NQ60 BTC60; do
  $PY $R/ref_s12_calib.py scan-pct --pinets $OUT/S12X_$t.json > $OUT/S12_pct_$t.json 2>&1; e=$?
  node -e 'const r = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
console.log(`  [${process.argv[2]}] exit ${process.argv[3]}: ${r.items} items (${r.labels_scanned} labels), "%" in ${r.with_percent}: K4 ${r.k4} (without k4On ${r.k4_without_k4On}), R ${r.r}, band phrases ${r.band}; violations ${r.violations.length}`);' "$(pwd)/$OUT/S12_pct_$t.json" $t $e
  [ $e -eq 0 ] || b5=1
done
echo "B5: $([ $b5 -eq 0 ] && echo PASS || echo FAIL)"; [ $b5 -eq 0 ] || rc=1

echo "B6 · T5 start-point on NQL_1h at H = 20, skips 250 and 1,000 (BUILD_PLAN S12 T5; ARCH §20.2 R-39; DEV-48)"
b6=0
chk NQL20_S250 S12X_NQL20_S250 '{"H": 20}' || b6=1
chk NQL20_S1000 S12X_NQL20_S1000 '{"H": 20}' || b6=1
# the reference's own T5 prediction (deterministic; reused when present)
[ -s $OUT/S12_t5_ref.json ] || $PY $R/ref_s12_calib.py startpoint --data NQL_1h --params '{"H": 20}' --skips 250,1000 --out $OUT/S12_t5_ref.json > /dev/null
$PYB -I - "$OUT" "$(pwd)/$R" "$OUT/S12_t5_ref.json" <<'PYEOF' || b6=1
import json, os, sys
import numpy as np, pandas as pd
OUT, REF = sys.argv[1], sys.argv[2]
sys.path.insert(0, REF)
import ref_s12_calib as rs
TOL = 1e-9
A = json.load(open(os.path.join(OUT, "S12X_NQL20_S250.json")))    # the earlier start (skip 250)
B = json.load(open(os.path.join(OUT, "S12X_NQL20_S1000.json")))   # the later start (skip 1,000)
ta, tb = A["times"], B["times"]
ok = True
def fail(m):
    global ok
    ok = False
    print("  FAIL " + m)
off = ta.index(tb[0]) if tb[0] in ta else -1
if off != 750 or ta[off:] != tb:
    fail(f"the later run is not the earlier run's bars from offset 750 (offset {off})")
    sys.exit(1)
nb = len(tb)
c = rs.horizon_constants(20, 3600, "CME")
H, WCAL, WBT, WARM = c["H"], c["W_cal"], c["W_blk_tau"], 513
NEED = WCAL + H + WARM            # BUILD_PLAN S12 T5 (R-39): both runs hold >= W_cal + H + 513 bars
GATE = NEED + WBT                 # + at most one block of alignment (W_blk_tau tau units = bars on a full session)
print(f"  later run {nb} bars from {pd.Timestamp(tb[0], unit='ms')} (offset 750 in the earlier run); H {H}, W_cal {WCAL}, "
      f"W_blk {c['W_blk']:.0f} (W_blk_tau {WBT}), B_max {c['B_max']}; identity bar W_cal + H + 513 = {NEED}, + one block = {GATE}")
pa, xa = rs.parse_alert_stream(A["alerts"], ta, 3600000)
pb, xb = rs.parse_alert_stream(B["alerts"], tb, 3600000)
if xa["errors"] or xb["errors"]:
    fail(f"stream errors {xa['errors'][:2]} {xb['errors'][:2]}")
bar_of = {t: i for i, t in enumerate(tb)}
# ---- 1. the probe pool (reported first: what the two runs issue, before any M21 state)
m = pb.merge(pa, on=["time0", "side", "b"], how="outer", suffixes=("", "_a"), indicator=True)
m = m[m["time0"] >= tb[0]].copy()
m["barB"] = m["time0"].map(bar_of).astype(int)
only_b = m[m["_merge"] == "left_only"]
only_a = m[m["_merge"] == "right_only"]
only_a_warm = only_a[only_a["barB"] < WARM]
only_a_late = only_a[only_a["barB"] >= WARM]
both = m[m["_merge"] == "both"].copy()
def fdiff(col):
    x, y = both[col].to_numpy(np.float64), both[col + "_a"].to_numpy(np.float64)
    with np.errstate(invalid="ignore"):
        return ~((np.abs(x - y) <= TOL * np.maximum(1.0, np.abs(x))) | (np.isnan(x) & np.isnan(y)))
dP, dd, dpr = fdiff("P"), fdiff("d"), fdiff("pPrior")
dint = np.zeros(len(both), bool)
for col in ("role", "g", "s"):
    dint |= both[col].to_numpy() != both[col + "_a"].to_numpy()
dkey = both["key"].astype(str).to_numpy() != both["key_a"].astype(str).to_numpy()
pool = dP | dd | dpr | dint | dkey
pool_bars = np.concatenate([both["barB"].to_numpy()[pool], only_b["barB"].to_numpy(), only_a_late["barB"].to_numpy()])
PSTAR = int(pool_bars.max()) if len(pool_bars) else -1
print(f"  pool: {len(pb)} probes in the later run, {len(both)} at the same (time, side, bucket) in both; only later {len(only_b)}, "
      f"only earlier {len(only_a)} ({len(only_a_warm)} on the later run's warm-up bars < 513, {len(only_a_late)} after)")
print(f"    same slot, different inputs: P {int(dP.sum())}, d {int(dd.sum())}, pPrior {int(dpr.sum())}, role/g/s {int(dint.sum())}, key {int(dkey.sum())}; "
      f"last later-run bar with a pool difference P* = {PSTAR}" + (f" ({len(pool_bars)} differing probes, {int((pool_bars > WARM + H).sum())} after bar 513 + H)" if len(pool_bars) else ""))
# outcomes of the common probes (same data: identical, resolution bars shifted by 750)
rb_b, rb_a = both["resBar"].to_numpy(), both["resBar_a"].to_numpy()
oc = (both["status"].to_numpy() != both["status_a"].to_numpy()) | (both["y"].to_numpy() != both["y_a"].to_numpy()) | \
     ((rb_b >= 0) & (rb_a >= 0) & (rb_b != rb_a - off))
if oc.sum():
    fail(f"{int(oc.sum())} common probes resolve differently (status / y / resolution bar)")
print(f"    outcomes of the common probes: {int(oc.sum())} differ (status, y, resolution bar)")
# ---- 2. the gated identity: OE50's shifts (O records), p_disp at issue, the pDispUp / pDispDn plots
sa, sb = xa["shifts"].copy(), xb["shifts"].copy()
sa["barB"] = sa["bar"] - off
sa = sa[sa["barB"] >= 0]
sm = sb.merge(sa.drop(columns=["bar"]), left_on="bar", right_on="barB", how="outer", suffixes=("", "_a"), indicator=True)
sm["barB"] = sm["bar"].fillna(sm["barB"]).astype(int)
s_only = sm[sm["_merge"] != "both"]
sbth = sm[sm["_merge"] == "both"]
sd = np.zeros(len(sbth), bool)
for k in range(1, 8):
    x, y = sbth[f"shift{k}"].to_numpy(np.float64), sbth[f"shift{k}_a"].to_numpy(np.float64)
    sd |= ~(np.abs(x - y) <= TOL * np.maximum(1.0, np.abs(x)))
sh_bad = np.concatenate([sbth["barB"].to_numpy()[sd], s_only["barB"].to_numpy()])
SH_FROM = int(sh_bad.max()) + 1 if len(sh_bad) else 0
print(f"  OE50 shifts (O records): {len(sb)} in the later run; on the same bar in both {len(sbth)}, of which differ {int(sd.sum())}; "
      f"in one run only {len(s_only)}; identical from bar {SH_FROM}")
same_in = ~(dP | dd | dpr | dint)
dpd = fdiff("pDisp")
g_bad = both["barB"].to_numpy()[dpd & same_in]
PD_FROM = int(g_bad.max()) + 1 if len(g_bad) else 0
print(f"  p_disp at issue, probes with identical inputs ({int(same_in.sum())}): differ {int((dpd & same_in).sum())}; identical from bar {PD_FROM}"
      f" (all common probes: differ {int(dpd.sum())})")
PL_FROM = 0
for side, pr, dist in (("Up", "PARITY S10 pUp [K3·L4]", "Dist ▲ ATR [L2]"), ("Dn", "PARITY S10 pDn [K3·L4]", "Dist ▼ ATR [L2]")):
    t = f"PARITY S12 pDisp{side} [K3·L4]"
    va = np.array([np.nan if v is None else v for v in A["plots"][t][off:]], np.float64)
    vb = np.array([np.nan if v is None else v for v in B["plots"][t]], np.float64)
    gate = np.array([(x is not None and x == y) for x, y in zip(A["plots"][pr][off:], B["plots"][pr])]) & \
           np.array([(x is not None and x == y) for x, y in zip(A["plots"][dist][off:], B["plots"][dist])])
    with np.errstate(invalid="ignore"):
        dif = gate & ~((va == vb) | (np.isnan(va) & np.isnan(vb)))
    bad = np.flatnonzero(dif)
    fr = int(bad[-1]) + 1 if len(bad) else 0
    PL_FROM = max(PL_FROM, fr)
    allb = np.flatnonzero(~((va == vb) | (np.isnan(va) & np.isnan(vb))))
    print(f"  plot pDisp{side}: {int(gate.sum())} bars with the same prior and distance in both runs, differ {len(bad)}, identical from bar {fr}"
          f" (ungated: differ {len(allb)}, last {int(allb[-1]) if len(allb) else '-'})")
LIM = GATE if PSTAR <= WARM + H else PSTAR + 1 + WCAL + H + WBT
rule = "W_cal + H + 513 + one block" if PSTAR <= WARM + H else f"P* + 1 + W_cal + H + one block (writer's reading: pool differences end at P* = {PSTAR})"
worst = max(SH_FROM, PD_FROM, PL_FROM)
if worst > LIM:
    fail(f"identity from bar {worst} > {LIM} ({rule})")
if LIM >= nb:
    fail(f"the limit {LIM} is not inside the later run ({nb} bars): the identity is not tested")
print(f"  gated identity: shifts from {SH_FROM}, p_disp at issue from {PD_FROM}, plots from {PL_FROM}; limit {LIM} ({rule}); "
      f"{nb - max(worst, 0)} later-run bars identical")
# ---- 3. history-dependent columns (reported; R-39: identity only with >= 2 W_cal + H + 513 bars before the window)
rep = []
for t in ("n [L1]", "k [L1]", "S [L2]", "V [L2]", "G [L1]", "nBlk [L1]", "disc [L1]", "deff [L2]", "k4On [L4]"):
    T = "PARITY S12 " + t
    va = np.array([np.nan if v is None else v for v in A["plots"][T][off:]], np.float64)
    vb = np.array([np.nan if v is None else v for v in B["plots"][T]], np.float64)
    with np.errstate(invalid="ignore"):
        bad = np.flatnonzero(~((np.abs(va - vb) <= TOL * np.maximum(1.0, np.abs(vb))) | (np.isnan(va) & np.isnan(vb))))
    rep.append(f"{t.split()[0]} {len(bad)}/{int(bad[-1]) + 1 if len(bad) else 0}")
print(f"  reported (bars differ / identical from bar): {', '.join(rep)}; 2 W_cal + H + 513 = {2 * WCAL + H + WARM} > {nb} bars, so none is gated")
ka = np.array(A["plots"]["PARITY S12 k4On [L4]"], np.float64); kb = np.array(B["plots"]["PARITY S12 k4On [L4]"], np.float64)
print(f"  k4On: on {int(np.nansum(kb))} of {nb} bars in the later run, {int(np.nansum(ka[off:]))} in the earlier run over the same bars")
rf = json.load(open(sys.argv[3]))
rc_, rp = rf["columns"], rf["probes"]
print(f"  the reference's own prediction (startpoint: surrogate issuer, same schedule and W_cal): p_disp identical from bar {rp['pDisp_agree_from_bar']}, "
      f"n / k from {rc_['n']['agree_from_bar']} / {rc_['k']['agree_from_bar']}, G / nBlk from {rc_['G']['agree_from_bar']} / {rc_['nBlk']['agree_from_bar']}, "
      f"k4On differs on {rc_['k4On']['differ_bars']} bars (its pool is not the Pine's: reported, not gated)")
sys.exit(0 if ok else 1)
PYEOF
echo "B6: $([ $b6 -eq 0 ] && echo PASS || echo FAIL)"; [ $b6 -eq 0 ] || rc=1

echo "B7 · the level learner (On = Auto on every plot and alert; Off: p_disp = clamp(prior, 0.01, 0.99), probes and blocks as under Auto)"
node -e '
const dir = process.argv[1]; let ok = true;
const A = require(`${dir}/S12_NQ60.json`), On = require(`${dir}/S12L_ON_NQ60.json`), Off = require(`${dir}/S12L_OFF_NQ60.json`);
const diff = (x, y) => Object.keys(x.plots).map((k) => [k, x.plots[k].reduce((m, v, i) => m + (v !== y.plots[k][i] ? 1 : 0), 0)]).filter((e) => e[1]);
const eqA = (x, y) => JSON.stringify(x.alerts) === JSON.stringify(y.alerts);
const dOn = diff(A, On), aOn = eqA(A, On);
if (dOn.length || !aOn || JSON.stringify(A.times) !== JSON.stringify(On.times)) ok = false;
console.log(`  On vs Auto: ${Object.keys(A.plots).length} plots ${dOn.length ? "DIFFER " + dOn.map((e) => e.join(" ")).join(", ") : "identical on every bar"}; alerts ${aOn ? "identical" : "DIFFER"}`);
// Off: the prior inside [0.01, 0.99] on every bar with a prior (pDisp is f_pDisp(m17.pUp, m17.dUp) with shift 0)
const clamp = (p) => Math.min(Math.max(p, 0.01), 0.99);
for (const s of ["Up", "Dn"]) {
  const pr = Off.plots[`PARITY S10 p${s} [K3·L4]`], pd = Off.plots[`PARITY S12 pDisp${s} [K3·L4]`], pa = A.plots[`PARITY S12 pDisp${s} [K3·L4]`];
  let n = 0, bad = 0, moved = 0;
  for (let i = 0; i < pr.length; i++) { if (pr[i] === null) continue; n++;
    if (pd[i] === null || Math.abs(pd[i] - clamp(pr[i])) > 1e-12) bad++;
    if (pa[i] !== null && Math.abs(pa[i] - clamp(pr[i])) > 1e-12) moved++; }
  if (bad || !n) ok = false;
  console.log(`  Off, pDisp${s}: ${n} bars with a prior, ${bad} differ from clamp(prior, 0.01, 0.99); under Auto the shift moves it on ${moved} of them`);
}
// Off vs Auto: only the p_disp-dependent columns may differ; probes, blocks and discards run as under Auto
const may = new Set(["PARITY S12 pDispUp [K3·L4]", "PARITY S12 pDispDn [K3·L4]", "PARITY S12 S [L2]", "PARITY S12 V [L2]", "PARITY S12 deff [L2]", "PARITY S12 k4On [L4]"]);
const dOff = diff(A, Off), extra = dOff.filter((e) => !may.has(e[0])), aOff = eqA(A, Off);
if (extra.length || !aOff) ok = false;
console.log(`  Off vs Auto: ${dOff.length ? "differ (allowed: p_disp and what sums it) " + dOff.map((e) => e.join(" ")).join(", ") : "no plot differs"}; n, k, G, nBlk, disc and every other plot ${extra.length ? "DIFFER " + extra.map((e) => e.join(" ")).join(", ") : "identical"}; alerts ${aOff ? "identical" : "DIFFER"}`);
console.log(ok ? "B7: PASS" : "B7: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B8 · regression: S12 against S11 (default inputs; every kept plot equal on every bar, alerts equal), and the export hook"
node -e '
const dir = process.argv[1]; let ok = true;
const NEW = ["n [L1]", "k [L1]", "S [L2]", "V [L2]", "pDispUp [K3·L4]", "pDispDn [K3·L4]", "k4On [L4]", "G [L1]", "nBlk [L1]", "disc [L1]", "deff [L2]"].map((t) => "PARITY S12 " + t);
for (const t of ["NQ60", "ES5", "BTC60"]) { const a = require(`${dir}/S12_${t}.json`), b = require(`${dir}/S11_${t}.json`);
  if (JSON.stringify(a.times) !== JSON.stringify(b.times)) { console.log(`  [${t}] bar times differ`); ok = false; continue; }
  const kept = Object.keys(b.plots).filter((k) => k in a.plots), gone = Object.keys(b.plots).filter((k) => !(k in a.plots)), added = Object.keys(a.plots).filter((k) => !(k in b.plots));
  const diff = [];
  for (const k of kept) { let m = 0; for (let i = 0; i < b.plots[k].length; i++) if (a.plots[k][i] !== b.plots[k][i]) m++; if (m) diff.push(`${k} ${m}`); }
  const al = JSON.stringify(a.alerts) === JSON.stringify(b.alerts);
  const goneOK = gone.length === 1 && gone[0] === "Ledger hit rate [R]", addOK = added.length === 11 && NEW.every((x) => added.includes(x));
  if (diff.length || !al || !goneOK || !addOK) ok = false;
  console.log(`  [${t}] ${a.times.length} bars; ${kept.length} kept plots ${diff.length ? "DIFFER " + diff.join(", ") : "identical to S11"}; removed ${JSON.stringify(gone)}; ${added.length} new (the PARITY S12 plots: ${addOK}); alerts ${al ? "identical" : "DIFFER"} (${a.alerts.length})`); }
// the export hook (Export S12 Probe Stream ON): no plot changes; the alerts are those of the default run plus the S12P ones
for (const t of ["NQ60", "BTC60"]) { const x = require(`${dir}/S12X_${t}.json`), a = require(`${dir}/S12_${t}.json`);
  const diff = Object.keys(a.plots).filter((k) => !(k in x.plots) || a.plots[k].some((v, i) => v !== x.plots[k][i]));
  const strip = (al) => al.filter((e) => !String(e.message || "").startsWith("S12P|")).map(({ id, ...r }) => r);
  const al = JSON.stringify(strip(x.alerts)) === JSON.stringify(strip(a.alerts)), n12 = x.alerts.length - strip(x.alerts).length;
  if (diff.length || !al || Object.keys(x.plots).length !== Object.keys(a.plots).length || !n12) ok = false;
  console.log(`  [${t}] export ON vs OFF: ${diff.length ? "plots DIFFER " + diff.join(", ") : "every plot identical"}; other alerts ${al ? "identical" : "DIFFER"}; S12P alerts ${n12}`); }
console.log(ok ? "B8: PASS" : "B8: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B9 · lints: L-WORDS has no \"Accuracy\" finding (card); L-TAG on alert() messages reported (blocking from S17)"
bash $P5/lint_apex.sh --step 12 --report L-WORDS,L-TAG $PINE > $OUT/S12_lint_report.txt 2>&1; le=$?
bash $P5/lint_apex.sh --step 12 --report L-WORDS,L-TAG $S11 > $OUT/S12_lint_report_s11.txt 2>&1
node -e '
const fs = require("fs"), sec = (f, id) => { const t = fs.readFileSync(f, "utf8"); const m = t.match(new RegExp("--- " + id + " \\(REPORT\\): (\\d+) finding\\(s\\)\\n([\\s\\S]*?)(?=\\n---|\\nRESULT|$)")); return m ? { n: +m[1], body: m[2] } : { n: 0, body: "" }; };
const w12 = sec(process.argv[1], "L-WORDS"), w11 = sec(process.argv[2], "L-WORDS"), t12 = sec(process.argv[1], "L-TAG"), t11 = sec(process.argv[2], "L-TAG");
const src = (b) => (b.match(/^\s+> .*$/gm) || []).map((s) => s.trim());
const acc = src(w12.body).some((l) => /accuracy/i.test(l)), acc11 = src(w11.body).some((l) => /accuracy/i.test(l)), al = (t12.body.match(/alert without a tag/g) || []).length;
console.log(`  L-WORDS: S12 ${w12.n} finding(s) (S11 ${w11.n}, its "Accuracy" finding ${acc11 ? "present: the control" : "MISSING: the check is vacuous"}); "Accuracy" in a flagged S12 line: ${acc ? "STILL REPORTED" : "none"}; left: ${src(w12.body).map((l) => l.slice(0, 90)).join(" | ") || "none"}`);
console.log(`  L-TAG (report-only at S12): S12 ${t12.n} finding(s) (S11 ${t11.n}); alert() without a tag ${al}, of which the S12P test hook ${/S12P/.test(t12.body) ? 1 : 0}`);
process.exit(acc || !acc11 || process.argv[3] !== "0" ? 1 : 0);' "$(pwd)/$OUT/S12_lint_report.txt" "$(pwd)/$OUT/S12_lint_report_s11.txt" $le && echo "B9: PASS" || { echo "B9: FAIL"; rc=1; }

echo "B10 · reported: gate clause shares at updates, ring saturation, k4On flicker (card items 17, 45)"
$PYB -I - "$OUT" "$(pwd)/$R" <<'PYEOF'
import collections, json, os, sys
OUT = sys.argv[1]
sys.path.insert(0, sys.argv[2])
import ref_s12_calib as rs
for tag, run in (("NQ60", "S12X_NQ60"), ("BTC60", "S12X_BTC60"), ("SKIP", "S12X_NQ60_SKIP"), ("NQL20_S250", "S12X_NQL20_S250"),
                 ("NQL20_S1000", "S12X_NQL20_S1000"), ("STRESS_BTC1D", "S12X_STRESS_BTC1D"), ("STRESS_BTC4H", "S12X_STRESS_BTC4H")):
    j = json.load(open(os.path.join(OUT, f"S12_chk_{tag}.json")))
    g, rg, c = j["gate_summary"], j["ring"], j["consts"]
    k = [v for v in json.load(open(os.path.join(OUT, run + ".json")))["plots"]["PARITY S12 k4On [L4]"]]
    runs, cur, last, flips = [], 0, None, 0
    for v in k:
        on = v == 1
        if last is not None and on != last:
            flips += 1
        if on:
            cur += 1
        elif cur:
            runs.append(cur); cur = 0
        last = on
    if cur:
        runs.append(cur)
    sh = " ".join(f"{a} {b:.3f}" for a, b in g["clause_share_at_updates"].items())
    print(f"  [{tag}] H {c['H']} W_cal {c['W_cal']}: updates {g['updates']}; clause shares {sh}; ring max {rg['max_blocks']} of B_max {rg['B_max']} "
          f"(evicted: window {rg['evictWin']}, full {rg['evictFull']}); k4On on {sum(runs)} bars in {len(runs)} run(s), {flips} flips"
          + (f", shortest run {min(runs)} bars" if runs else ""))
    if flips:  # which ON-tolerance clauses are false on the update that turns k4On off, and newly true on one that turns it on
        jr = json.load(open(os.path.join(OUT, run + ".json")))
        q = rs.parse_alert_stream(jr["alerts"], jr["times"], int(c["tf_seconds"]) * 1000)[1]["gates"].sort_values("bar").reset_index(drop=True)
        off_, on_ = collections.Counter(), collections.Counter()
        for i in range(1, len(q)):
            p0, p1 = q.loc[i - 1], q.loc[i]
            for b, nm in enumerate(("a", "c", "d", "e", "e2", "f")):
                if p0.k4On == 1 and p1.k4On == 0 and not (int(p1.bits) >> b) & 1:
                    off_[nm] += 1
                if p0.k4On == 0 and p1.k4On == 1 and (int(p1.bits) >> b) & 1 and not (int(p0.bits) >> b) & 1:
                    on_[nm] += 1
        print(f"      k4On off: clause false {dict(off_)}; on: clause newly true {dict(on_)} ((e) and (e') test the current tercile and session group)")
PYEOF
echo "B10: reported"

echo "B11 · provider bookkeeping: missing timeframes, unknown tickers and runtime warnings (0 required)"
node -e '
const dir = process.argv[1]; let ok = true, n = 0;
for (const t of process.argv.slice(2)) { const j = require(`${dir}/${t}.json`), m = j.meta; n++;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [], w = (j.warnings || []).reduce((s, x) => s + x.count, 0); if (mt.length || ut.length || w) { ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}, runtime warnings ${w}`); } }
console.log(`  ${n} runs checked`); console.log(ok ? "B11: PASS" : "B11: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S12_NQ60 S12_ES5 S12_BTC60 S12X_NQ60 \
  S12X_BTC60 S12X_NQ60_SKIP S12L_OFF_NQ60 S12L_ON_NQ60 S12X_STRESS_BTC1D S12X_STRESS_BTC4H S12X_NQL20_S1000 S12X_NQL20_S250 || rc=1

echo "B12 · PineTS ms/bar, S12 against S11's G4 runs (gated at 2x, as S11)"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of ["NQ60", "ES5", "BTC60"]) { const f = (s) => { const m = require(`${dir}/${s}_${t}.json`).meta; return m.ms / m.bars; };
  const a = f("S12"), b = f("S11"); const g = a <= 2 * b; ok = ok && g;
  console.log(`  [${t}] S12 ${a.toFixed(2)} ms/bar; S11 ${b.toFixed(2)} ms/bar; ratio ${(a / b).toFixed(2)} (limit 2.00) ${g ? "ok" : "OVER"}`); }
console.log(ok ? "B12: PASS" : "B12: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B13 · validator: 0 errors and no new error or warning against S11"
node $VP/validate.cjs --json $OUT/S12_val_s11.json --quiet $S11 > /dev/null
node $VP/validate.cjs --json $OUT/S12_val_s12.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S11: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S12: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S11 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S11 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B13: PASS" : "B13: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S12_val_s11.json" "$(pwd)/$OUT/S12_val_s12.json" || rc=1

echo "S12 behavioural: $([ $rc -eq 0 ] && echo PASS || echo FAIL)"
exit $rc
