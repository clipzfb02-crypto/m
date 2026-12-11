#!/usr/bin/env bash
# S9 behavioural acceptance (BUILD_PLAN S9 "M09 Volatility, M10 Volume, M16 Regime, M11 Auction, M15 Registry"; ARCH
# §3.1 rows 09-11, 15-16, §3.3 E-6, §6.3, §7.5, §13.6 row 16, §20.2 R-28, R-31-R-34; MATH F-16-F-22, F-43; E4 §6.1;
# E10 G1; E14 P4), run by step_gate.sh 9 from the repository root. S8 = snapshots/S8.pine. The G4 runs
# (out/S9_NQ60.json with --lower NQ_5m@5, S9_ES5.json, S9_BTC60.json with --lower BTC_15m@15) are reused; the other
# runs are made here (run_if_stale) and probes/s9_reg_probe.pine is appended for B8.
#   B1 static (comments stripped): the card's constants in §01; the interfaces (types SlotTab, M09State, M11State,
#      M16State, Feat; pctDs, pctRaw, vState, terc, shockAge, wV, rvol, thinFlag, regimeLbl, fxReg); E-6: the two
#      slot-table vars are declared in §10 before every read and every ratio series, and written only by stepOcc,
#      called twice in §13 after the M09 step; the S9 ta.* / math.sum calls at global scope; the WARMUP latch has no
#      reset; R-34 in the wV expression; R-28 (no slot index: π = pctRaw); no row writes wDir; vState, regimeLbl, Q_reg,
#      the M11 estimate and fxReg are read only by their interface lines and plots (weight 0); the inputs' defaults
#      (Hys-B, Auction Context OFF); the 15 "PARITY S6 …" plots are gone and every PARITY S9 plot has a constant colour.
#   B2 (card) parity with ref_s9_vol.py (compare_pinets.py, 1e-9·max(1, |x|); states exact): NQ 1h, ES 5m (8,000 bars
#      and all 16,786), BTC 1h 2012 (dsX at 2e-8: PineTS Context.precision, ref_s9_vol.md §2.3); "Vol percentile [L2]"
#      = the reference π on every run (strict parity; only its milestone T5 is tail-gated, R-31).
#   B3 (card) Hys-B = e4lib.classify on the Pine's own π after the warm-up, 0 mismatches (classify-check, NQ 1h,
#      ES 5m all bars, BTC 1h); the Hys-A input on NQ 1h = e4lib.classify with Hys-A, and it changes vState (non-vacuous).
#   B4 (card, reported) the reference's research-code agreement: pct_ds vs E4 (e4lib, E4's table form), tercile vs E1
#      (ref D3: every mismatch is E1's rank rule at a cut), wFeed vs E10 G1; the warm bar of each run.
#   B5 (card) wV per syminfo.type / volumetype equals F-22 (E10 G1 as corrected by R10): a desk check of the script's
#      own wFeed expression over 16 (type, volumetype) pairs, economic / fundamental → 0 and unlisted types → 0.6, and
#      PineTS runs of ES 5m (150 bars) under 9 symbol-info overrides: wV on bars 99-149 = F-22's weight × the futures
#      run's (the zero-volume halving is the same data).
#   B6 M11 (Auction Context, OPTIONAL-OFF): OFF on the G4 runs → the three M11 plots na on every bar; ON on NQ 1h and
#      ES 5m (8,000 bars) → equal to a Python twin of the profile (trading day = f_tdIdx, the R-14 reading; 48 rows,
#      60 % range / 40 % body, POC ties nearest the mid, value area 70 % grown by the larger adjacent row, upper on a
#      tie; built at the next day's first engine bar when the day held <= 1,440 bars and wV > 0), tolerance
#      1e-9·max(1, |x|); invariants vaLo <= POC <= vaHi; at least 20 profiles per run.
#   B7 (card; R-31) start points: run_pinets.mjs --skip 250 / 1000 on NQ 1h and ES 5m (all bars) against the full runs,
#      for "PARITY S9 vState [L4]" and "Vol percentile [L2]": tail agreement over the last 1,000 bars >= 98 % (gated),
#      bars_to_converge, episodes and the longest one (reported, with the reference's prediction beside them).
#   B8 M15 registry (probes/s9_reg_probe.pine appended; NQ 1h, ES 5m 8,000, BTC 1h): 19 rows in the §01 FX order with
#      the registry ids, directional weight 0 on every row and bar, and on every engine bar each row holds its interface
#      value and the S9 feature-state rule (probe flag 1); M16: the regime event fires only between two Hys-B states,
#      the label carries "abnormal" on some bars and "EXPANDED" on some bars (non-vacuous).
#   B9 regression against S8 (same data): DOL Price, Swept DOL Price, DOL Dist ATR, the ledger and every PARITY S7 / S8
#      plot equal on every bar (gated: S9 adds no reader of the new state); "PARITY S2 DOL Price" = "DOL Price".
#   B10 provider bookkeeping: 0 missing timeframes, 0 unknown tickers and 0 runtime warnings on every run.
#   B11 (reported) PineTS ms/bar of S9 against S8's G4 runs.
#   B12 validator: 0 errors and no error or warning that S8 did not have.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S8=$P5/snapshots/S8.pine; PR=$P5/probes/s9_reg_probe.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
# run_if_stale OUT.json SCRIPT ARGS...: (re)run run_pinets.mjs unless OUT.json already holds a run of SCRIPT's content
# on the same data file, the same --lower files, the same inputs, the same --skip and (when given) the same --bars end
# index; a run with --symbol-info or --append is reused only when its argument sidecar (OUT.args, which also holds the
# appended files' SHA-256) matches too; an appended run's meta.script_sha256 is that of the concatenated source, so
# for it the sidecar alone carries the script's SHA-256. (Same helper as behavioural/S8.sh.)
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

echo "B1 · S9 static checks (comments stripped; ARCH §3.1 rows 09-11, 15-16, §3.3 E-6, §6.3, §7.5; §20.2 R-28, R-32, R-34)"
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
const find = (code, id) => code.map((l, i) => (word(id).test(l) ? i : -1)).filter((i) => i >= 0);
const s9 = strip(process.argv[1]), s8 = strip(process.argv[2]);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
let sec = -1; const secOf = raw.map((l) => { const m = /^\/\/[^A-Za-z0-9]*§(\d\d)/.exec(l); if (m) sec = +m[1]; return sec; });
for (let s = 0; s <= 17; s++) if (!secOf.includes(s)) fail(`section marker §${String(s).padStart(2, "0")} missing`);
// constants (card, ARCH §6.3, MATH F-16-F-22, F-43; E4 §6.1; E10 G1 / R10)
const K = { VS_WARMUP: "-1", VS_COMP: "0", VS_NORM: "1", VS_EXP: "2", SLOT_N: "48", SLOT_RING: "20", SLOT_WARM: "5", PCT_N: "500", VWARM_N: "500",
  TERC_LO: "33.33", TERC_HI: "66.67", HB_LO_IN: "15.0", HB_LO_OUT: "35.0", HB_HI_IN: "85.0", HB_HI_OUT: "65.0", HB_DWELL: "10",
  HA_LO_IN: "20.0", HA_LO_OUT: "30.0", HA_HI_IN: "80.0", HA_HI_OUT: "70.0", HA_DWELL: "5", WF_FUT: "1.0", WF_TICK: "0.4", WF_NONE: "0.0",
  WF_OTHER: "0.6", VOL_SUM_N: "50", VOL_STD_N: "100", VOL_SAME: "19", VOL_ZERO: "0.10", WV_FROM: "99", RVOL_MIN: "10", THIN_RVOL: "0.3",
  QREG_LO: "0.8", AUC_ROWS: "48", AUC_RANGE: "0.6", AUC_VA: "0.70", AUC_CAP: "1440", SHOCK_TR: "3.0", FX_N: "19" };
for (const [k, v] of Object.entries(K)) { const d = s9.findIndex((l) => new RegExp("^const (?:int|float)\\s+" + k + "\\s*=\\s*" + v.replace(".", "\\.").replace("-", "\\-") + "\\s*$").test(l.trimEnd()));
  if (d < 0) fail(`const ${k} = ${v} missing`); else if (secOf[d] !== 1) fail(`const ${k} in §${secOf[d]} (need §01)`); }
// interfaces (card)
const def = (id) => s9.findIndex((l) => { const t = l.trim();
  return new RegExp("^(?:const\\s+)?(?:var\\s+)?(?:[A-Za-z0-9_.]+(?:<[^>]*>)?\\s+)?" + id + "\\s*(?:=|\\()").test(t) || new RegExp("^(?:type|method)\\s+(?:[A-Za-z0-9_<>]+\\s+)?" + id + "\\b").test(t); });
const ifaces = ["SlotTab", "M09State", "M11State", "M16State", "Feat", "trTab", "vTab", "s09", "s11", "s16", "fxReg", "pctDs", "pctRaw", "volPi", "vState",
  "terc", "shockAge", "wV", "rvol", "thinFlag", "regimeLbl", "slotStats", "stepOcc", "volStep", "aucBuild", "aucStep", "regStep", "setRow", "f_hysStep", "f_fxBuild"];
for (const id of ifaces) if (def(id) < 0) fail(`interface ${id} not defined`);
const fields = (ty) => { const i = s9.findIndex((l) => l.startsWith("type " + ty)); const f = [];
  for (let j = i + 1; j < s9.length && /^\s/.test(s9[j]); j++) if (s9[j].trim()) f.push(s9[j].trim().split(/\s+/)[1]); return f; };
for (const f of ["id", "name", "grp", "kind", "lvl", "dq", "value", "wDir"]) if (!fields("Feat").includes(f)) fail(`Feat.${f} missing (ARCH §6.1)`);
if (!/^\s*float\s+wDir\s*=\s*0\.0\s*$/.test(s9[s9.findIndex((l) => /^\s+float\s+wDir\b/.test(l))] || "")) fail("Feat.wDir must default to 0.0");
// E-6: trTab / vTab declared in §10 before their reads and before the ratio series; written only by stepOcc (twice in §13, after volStep)
const dT = def("trTab"), dV = def("vTab"), rd = s9.findIndex((l) => /\.slotStats\(/.test(l)), ds = def("dsRatio"), rv = def("rvol");
if (secOf[dT] !== 10 || secOf[dV] !== 10) fail(`slot tables declared in §${secOf[dT]} / §${secOf[dV]} (need §10, ARCH §3.3 E-6)`);
if (!(dT < rd && dV < rd && rd < ds && rd < rv)) fail(`E-6 order: tables ${dT + 1}/${dV + 1}, first read ${rd + 1}, dsRatio ${ds + 1}, rvol ${rv + 1}`);
const wr = s9.map((l, i) => (/(trTab|vTab)\.(ring|head|cnt)\.(set|push|clear|shift|insert|remove)\(|(trTab|vTab)\s*:=|(trTab|vTab)\.(sum|n)\s*:=/.test(l) ? i : -1)).filter((i) => i >= 0);
if (wr.length) fail(`slot tables written outside stepOcc (lines ${wr.map((i) => i + 1).join(",")})`);
const so = s9.map((l, i) => (/\.stepOcc\(/.test(l) ? i : -1)).filter((i) => i >= 0), vs = s9.findIndex((l) => /s09\.volStep\(/.test(l));
if (so.length !== 2 || so.some((i) => secOf[i] !== 13 || i < vs) || vs < 0 || secOf[vs] !== 13) fail(`stepOcc calls ${so.map((i) => i + 1).join(",")} (need 2 in §13 after volStep ${vs + 1})`);
// the S9 rolling calls run at global scope on every bar (CW10003: no ta.* in a conditional block or a function)
for (const re of [/ta\.rma\(dsRatio, 14\)/, /ta\.percentrank\(dsX, PCT_N\)/, /ta\.percentrank\(atr14, PCT_N\)/, /ta\.percentrank\(acRat, PCT_N\)/, /ta\.stdev\(volZ, VOL_STD_N\)/, /math\.sum\(volZ, VOL_SUM_N\)/, /math\.sum\(volZ == 0 \? 1\.0 : 0\.0, VOL_STD_N\)/]) {
  const h = s9.map((l, i) => (re.test(l) ? i : -1)).filter((i) => i >= 0);
  if (h.length !== 1 || /^\s/.test(s9[h[0]]) || secOf[h[0]] !== 10) fail(`${re.source}: ${h.length} lines, need one at global scope in §10`); }
// WARMUP latch (R-32): set once, never reset; Hys fed by the masked π
const lt = s9.filter((l) => /this\.warm\s*:=/.test(l));
if (lt.length !== 1 || !/this\.warm\s*:=\s*true\s*$/.test(lt[0])) fail(`WARMUP latch writes: ${lt.map((l) => l.trim()).join(" | ")} (need one "this.warm := true")`);
if (!s9.some((l) => /float pIn = this\.warm \? pi : na/.test(l))) fail("Hys input is not π masked to na until the latch");
// R-34 and R-28
if (!s9.some((l) => /^float wV\s+= bar_index < WV_FROM or na\(volume\) \? 0\.0 : noVol or constV \? 0\.0 : wFeed \* \(zeroShr > VOL_ZERO \? 0\.5 : 1\.0\)$/.test(l.trimEnd()))) fail("wV expression (F-22, R-34) not found");
if (!s9.some((l) => /^float volPi\s+= hasSlots \? pctDs : pctRaw$/.test(l.trimEnd()))) fail("π = pctDs with slots, else pctRaw (R-28) not found");
if (!s9.some((l) => /^bool\s+hasSlots = not na\(slotIdx\)$/.test(l.trimEnd()))) fail("hasSlots = not na(slotIdx) (R-28) not found");
// wDir: never written; fxReg built once by f_fxBuild
if (s9.some((l) => /\.wDir\s*:=/.test(l))) fail("a registry row writes wDir");
const fb = s9.filter((l) => /f_fxBuild\(\)/.test(l) && !/^f_fxBuild\(\)/.test(l));
if (fb.length !== 1 || !/^var array<Feat> fxReg = f_fxBuild\(\)/.test(fb[0].trim())) fail("fxReg must be built once, by var array<Feat> fxReg = f_fxBuild()");
// weight 0: the new state is read only by its interface lines, its own steps and plots
const plotLine = (l) => /^plot\(/.test(l.trim());
const allow = { vState: [/^int\s+vState\s+=/], regimeLbl: [/^string regimeLbl = s16\.lbl$/], shockAge: [/^int\s+shockAge\s+=/],
  "s16": [/^var M16State\s+s16\s+=/, /^s16\.regStep\(/, /^string regimeLbl = s16\.lbl$/], "s11": [/^var M11State\s+s11\s+=/, /^s11\.aucStep\(/],
  fxReg: [/^var array<Feat> fxReg = f_fxBuild\(\)/, /^fxReg\.setRow\(/] };
for (const [id, ok] of Object.entries(allow)) for (const i of find(s9, id)) { const t = s9[i].trim();
  if (plotLine(t) || ok.some((re) => re.test(t))) continue; fail(`${id} read outside its interface / step / plot (line ${i + 1}: ${t.slice(0, 80)})`); }
// inputs: Hys-B default, Auction Context OFF; no new input besides those two
const inp = (re) => raw.find((l) => re.test(l)) || "";
if (!/input\.string\("Hys-B", "Volatility Hysteresis", options = \["Hys-B", "Hys-A"\]/.test(inp(/^string\s+hysIn\b/))) fail("hysIn must default to Hys-B");
if (!/input\.bool\(false, "Auction Context"/.test(inp(/^bool\s+useAuc\b/))) fail("useAuc must default OFF");
const nIn = (c) => c.filter((l) => /input\.(bool|int|float|string|source|symbol|timeframe|color|session|time|price|text_area|enum)\(/.test(l)).length;
if (nIn(s9) !== nIn(s8) + 2) fail(`inputs: S9 ${nIn(s9)}, S8 ${nIn(s8)} (need S8 + 2: Volatility Hysteresis, Auction Context)`);
// plots: the 15 PARITY S6 plots retired; PARITY S9 plots constant-coloured, in the data window
const p6 = s9.filter((l) => /^plot\(.*"PARITY S6 /.test(l.trim())).length, p8 = s8.filter((l) => /^plot\(.*"PARITY S6 /.test(l.trim())).length;
if (p6 !== 0 || p8 !== 15) fail(`PARITY S6 plots: S9 ${p6} (need 0), S8 ${p8} (need 15)`);
const p9 = s9.filter((l) => /^plot\(.*"PARITY S9 /.test(l.trim()));
if (p9.length !== 14 || p9.some((l) => !/color = cGhost, display = display\.data_window\)$/.test(l.trim()))) fail(`PARITY S9 plots: ${p9.length} (need 14, colour cGhost, data window)`);
if (!s9.some((l) => /^plot\(s09\.piEng, "Vol percentile \[L2\]", color = cGhost, display = display\.data_window, precision = 2\)$/.test(l.trim()))) fail("Vol percentile [L2] (ARCH §13.6 row 16: the engine value) not found");
console.log(`  ${Object.keys(K).length} constants; ${ifaces.length} interfaces; E-6 order (tables ${dT + 1}/${dV + 1} < first read ${rd + 1} < dsRatio ${ds + 1}); ${so.length} stepOcc calls in §13 after volStep; ${p9.length} PARITY S9 plots`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S8" || rc=1
[ "${S9_B1_ONLY:-0}" = 1 ] && exit $rc

echo "Runs (S9 = $PINE sha256 $(sha $PINE | cut -c1-16)…; probe $PR sha256 $(sha $PR | cut -c1-16)…)"
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B2-B8 cannot be evaluated"; exit 1; }
PY="$PYB -I"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
ESF=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower $DATA/BTC_15m.csv.gz@15)
$PY -c "import json; print(json.dumps({'Auction Context': True}))" > $OUT/s9_auc.inputs.json
$PY -c "import json; print(json.dumps({'Volatility Hysteresis': 'Hys-A'}))" > $OUT/s9_hysa.inputs.json
# B5 symbol-info overrides (ES preset otherwise): type / volumetype pairs of syminfo (v6 reference)
WV_CASES="futures:base futures:tick stock:base stock:tick forex:tick index:base economic:base fundamental:base crypto:base"
for c in $WV_CASES; do $PY -c "import json,sys; t,v=sys.argv[1].split(':'); print(json.dumps({'type': t, 'volumetype': v}))" "$c" > $OUT/s9_si_${c%%:*}_${c##*:}.json; done
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S9_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S9_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S9_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S9_ES5_full.json $PINE "${ESF[@]}" & pids+=($!)
wave
run_if_stale $OUT/S9_NQ60_s250.json $PINE "${NQ[@]}" --skip 250 & pids+=($!)
run_if_stale $OUT/S9_NQ60_s1000.json $PINE "${NQ[@]}" --skip 1000 & pids+=($!)
run_if_stale $OUT/S9_ES5_full_s250.json $PINE "${ESF[@]}" --skip 250 & pids+=($!)
run_if_stale $OUT/S9_ES5_full_s1000.json $PINE "${ESF[@]}" --skip 1000 & pids+=($!)
wave
run_if_stale $OUT/S9_NQ60_auc.json $PINE "${NQ[@]}" --inputs $OUT/s9_auc.inputs.json & pids+=($!)
run_if_stale $OUT/S9_ES5_auc.json $PINE "${ES[@]}" --inputs $OUT/s9_auc.inputs.json & pids+=($!)
run_if_stale $OUT/S9_NQ60_hysa.json $PINE "${NQ[@]}" --inputs $OUT/s9_hysa.inputs.json & pids+=($!)
run_if_stale $OUT/S9P_NQ60.json $PINE "${NQ[@]}" --append $PR & pids+=($!)
wave
run_if_stale $OUT/S9P_ES5.json $PINE "${ES[@]}" --append $PR & pids+=($!)
run_if_stale $OUT/S9P_BTC60.json $PINE "${BT[@]}" --append $PR & pids+=($!)
for c in $WV_CASES; do run_if_stale $OUT/S9W_${c%%:*}_${c##*:}.json $PINE --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 150 --symbol-info $OUT/s9_si_${c%%:*}_${c##*:}.json; done & pids+=($!)
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B11 cannot be evaluated"; exit 1; }

echo "B2 · parity with ref_s9_vol.py (compare_pinets.py; tol 1e-9·max(1, |x|), states exact; Vol percentile [L2] = π)"
MAP=(--map "PARITY S9 pctDs [L2]=pctDs" --map "PARITY S9 pctRaw [L2]=pctRaw" --map "PARITY S9 slotN [L2]=slotN" --map "PARITY S9 vState [L4]=vState"
     --map "PARITY S9 terc [L2]=terc" --map "PARITY S9 qReg [L2]=qReg" --map "PARITY S9 shockAge [L3]=shockAge" --map "PARITY S9 wV [L2]=wV"
     --map "PARITY S9 rvol [L2]=rvol" --map "PARITY S9 thinFlag [L2]=thinFlag" --map "Vol percentile [L2]=pi"
     --exact slotN,vState,terc,qReg,shockAge,wV,thinFlag)
b2=0
for spec in "S9_NQ60:ref_s9_vol_NQ_1h" "S9_ES5:ref_s9_vol_ES_5m_b8000" "S9_ES5_full:ref_s9_vol_ES_5m" "S9_BTC60:ref_s9_vol_BTC_1h_b8000"; do
  run=${spec%%:*}; ref=${spec##*:}; DSX=(--map "PARITY S9 dsX [L2]=dsX"); [ $run = S9_BTC60 ] && DSX=()
  $PY $R/compare_pinets.py --pinets $OUT/$run.json --ref $R/out/$ref.csv.gz "${MAP[@]}" "${DSX[@]}" --report $OUT/S9_parity_${run#S9_}.md > $OUT/S9_parity_${run#S9_}.txt 2>&1; e=$?
  echo "  [$run vs $ref] exit $e: $(grep -E '^VERDICT' $OUT/S9_parity_${run#S9_}.txt)"; grep -E '^\s+\[(MIS|ERR)' $OUT/S9_parity_${run#S9_}.txt | head -5
  [ $e -eq 0 ] || b2=1
done
$PY $R/compare_pinets.py --pinets $OUT/S9_BTC60.json --ref $R/out/ref_s9_vol_BTC_1h_b8000.csv.gz --map "PARITY S9 dsX [L2]=dsX" --tol-rel 2e-8 --report $OUT/S9_parity_BTC60_dsX.md > $OUT/S9_parity_BTC60_dsX.txt 2>&1; e=$?
echo "  [S9_BTC60 dsX at 2e-8 (PineTS Context.precision; ref_s9_vol.md §2.3)] exit $e: $(grep -E '^VERDICT' $OUT/S9_parity_BTC60_dsX.txt); $(grep -E "dsX" $OUT/S9_parity_BTC60_dsX.txt | grep -oE 'max rel [^ ]+' | head -1)"
[ $e -eq 0 ] || b2=1
[ $b2 -eq 0 ] && echo "B2: PASS" || { echo "B2: FAIL"; rc=1; }

echo "B3 · Hys-B = e4lib.classify on the Pine's own π after the warm-up; Hys-A input = e4lib.classify with Hys-A"
b3=0
for spec in "S9_NQ60:B:PARITY S9 pctDs [L2]" "S9_ES5_full:B:PARITY S9 pctDs [L2]" "S9_BTC60:B:PARITY S9 pctDs [L2]" "S9_NQ60_hysa:A:PARITY S9 pctDs [L2]"; do
  IFS=: read -r run hys pit <<< "$spec"
  $PY $R/ref_s9_vol.py classify-check --pinets $OUT/$run.json --pi-title "$pit" --state-title "PARITY S9 vState [L4]" --hys $hys --report $OUT/S9_classify_${run#S9_}.md > $OUT/S9_classify_${run#S9_}.txt 2>&1; e=$?
  echo "  [$run, Hys-$hys] exit $e: $(grep -iE 'mismatch|compared' $OUT/S9_classify_${run#S9_}.txt | tail -1)"
  [ $e -eq 0 ] || b3=1
done
node -e '
const a = require(process.argv[1]).plots["PARITY S9 vState [L4]"], b = require(process.argv[2]).plots["PARITY S9 vState [L4]"];
let d = 0; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) d++;
const sw = (v) => { let n = 0; for (let i = 1; i < v.length; i++) if (v[i] !== v[i - 1] && v[i] >= 0 && v[i - 1] >= 0) n++; return n; };
console.log(`  Hys-A changes vState on ${d} of ${a.length} NQ 1h bars (need > 0); state changes Hys-B ${sw(a)}, Hys-A ${sw(b)} (${(1000 * sw(a) / a.length).toFixed(1)} / ${(1000 * sw(b) / b.length).toFixed(1)} per 1,000 bars)`);
process.exit(d > 0 ? 0 : 1);' "$(pwd)/$OUT/S9_NQ60.json" "$(pwd)/$OUT/S9_NQ60_hysa.json" || b3=1
[ $b3 -eq 0 ] && echo "B3: PASS" || { echo "B3: FAIL"; rc=1; }

echo "B4 · research-code agreement of the reference the Pine matches (reported; ref_s9_vol.md §1, D3)"
$PY - "$R/out" "$OUT" <<'PYEOF'
import json, sys
rout, out = sys.argv[1:3]
for ref, run in (("NQ_1h", "S9_NQ60"), ("ES_5m", "S9_ES5_full"), ("ES_5m_b8000", "S9_ES5"), ("BTC_1h_b8000", "S9_BTC60")):
    s = json.load(open(f"{rout}/ref_s9_vol_{ref}.summary.json")); a = s["agreement"]
    v = json.load(open(f"{out}/{run}.json"))["plots"]["PARITY S9 vState [L4]"]
    wb = next((i for i, x in enumerate(v) if x is not None and x >= 0), None)
    e4 = a["e4_form_bars_from_bar0"]["pctDs_vs_e4"]; e4t = a["pctDs_vs_e4"]; t = a.get("terc_vs_e1")
    tt = f"{t['agreement']:.5f} ({t['mismatches']}/{t['compared']}, rank rule at a cut: {t['mismatches_rank_rule_only']})" if t else "n/a (no E1 run for this dataset)"
    hc = a["vState_vs_classify_same_input_after_warm"]; wf = a["wFeed_vs_E10_G1"]
    print(f"  [{ref}] warm bar: Pine {wb}, reference {s['warm_bar']}; pct_ds vs E4 in E4's table form (from bar 0) {e4['mismatches']}/{e4['compared']} mismatches,"
          f" as built (tables from the first engine bar, R-32; E4's {a['tod_deseason']['mins']}-minute slots) {e4t['mismatches']}/{e4t['compared']}; tercile vs E1 {tt};"
          f" Hys-B vs e4lib.classify on the same input after warm-up {hc['mismatches']}/{hc['compared']}; wFeed {wf['wFeed']} ({wf['type']} / {wf['volumetype']})")
PYEOF
echo "B4: REPORTED"

echo "B5 · wV per syminfo.type / volumetype = F-22 (E10 G1 as corrected by R10): desk check of the script's expression, then PineTS"
node -e '
const fs = require("fs"); const src = fs.readFileSync(process.argv[1], "utf8").split("\n");
const line = src.find((l) => /^float wFeed\s+=/.test(l)); if (!line) { console.log("  wFeed line not found"); process.exit(1); }
const C = Object.fromEntries(src.filter((l) => /^const float (WF_[A-Z]+)\s*=/.test(l)).map((l) => { const m = /^const float (WF_[A-Z]+)\s*=\s*([0-9.]+)/.exec(l); return [m[1], Number(m[2])]; }));
const expr = line.replace(/^float wFeed\s+=\s*/, "").replace(/\/\/.*$/, "").replace(/syminfo\.type/g, "T").replace(/syminfo\.volumetype/g, "V")
  .replace(/\bor\b/g, "||").replace(/\band\b/g, "&&").replace(/==/g, "===").replace(/\bWF_[A-Z]+\b/g, (k) => String(C[k]));
const f = new Function("T", "V", "return " + expr + ";");
// F-22 / E10 G1 (R10): futures 1.0; volumetype "tick" or forex 0.4; index, economic, fundamental 0; every other type 0.6
const want = (t, v) => (t === "futures" ? 1.0 : v === "tick" || t === "forex" ? 0.4 : ["index", "economic", "fundamental"].includes(t) ? 0.0 : 0.6);
let bad = 0, n = 0;
for (const t of ["futures", "stock", "fund", "dr", "index", "economic", "fundamental", "forex", "crypto", "spread", "cfd", "commodity", "bond", "warrant", "structured", "right"])
  for (const v of ["base", "tick", "quote", "n/a"]) { n++; const g = f(t, v), w = want(t, v); if (g !== w) { bad++; console.log(`  FAIL ${t}/${v}: script ${g}, F-22 ${w}`); } }
console.log(`  desk check: ${n} (type, volumetype) pairs, ${bad} differ from F-22 (economic / fundamental 0, unlisted types 0.6)`);
process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" && b5=0 || b5=1
node -e '
const dir = process.argv[1]; const cases = process.argv[2].split(" ");
const want = (t, v) => (t === "futures" ? 1.0 : v === "tick" || t === "forex" ? 0.4 : ["index", "economic", "fundamental"].includes(t) ? 0.0 : 0.6);
const base = require(`${dir}/S9W_futures_base.json`).plots["PARITY S9 wV [L2]"]; let bad = 0; const seen = new Set();
if (base.slice(99).some((x) => x !== 1.0 && x !== 0.5)) { console.log("  futures run: wV not 1.0 / 0.5 on bars 99-149"); bad++; }
for (const c of cases) { const [t, v] = c.split(":"); const w = require(`${dir}/S9W_${t}_${v}.json`).plots["PARITY S9 wV [L2]"];
  let mm = 0; for (let i = 0; i < w.length; i++) { const e = i < 99 ? 0 : want(t, v) * base[i]; if (Math.abs(w[i] - e) > 1e-12) mm++; }
  w.slice(99).forEach((x) => seen.add(x)); if (mm) bad++;
  console.log(`  [${t} / ${v}] wV ${JSON.stringify([...new Set(w.slice(99))])} on bars 99-149, 0 before (F-22 weight ${want(t, v)}): ${mm} mismatches`); }
console.log(`  distinct wV values seen ${JSON.stringify([...seen].sort())}`);
process.exit(bad ? 1 : 0);' "$(pwd)/$OUT" "$WV_CASES" || b5=1
[ $b5 -eq 0 ] && echo "B5: PASS" || { echo "B5: FAIL"; rc=1; }

echo "B6 · M11 Auction Context: OFF → na; ON → a Python twin of the profile (NQ 1h, ES 5m 8,000 bars)"
$PY - "$OUT" "$DATA" "$R" <<'PYEOF' && echo "B6: PASS" || { echo "B6: FAIL"; rc=1; }
import json, sys, math, datetime as dt
from zoneinfo import ZoneInfo
out, data, rdir = sys.argv[1:4]
sys.path.insert(0, rdir)
import numpy as np, refcommon as rc
NY = ZoneInfo("America/New_York"); E0 = dt.date(1970, 1, 1)
ROWS, RNG, VA, CAP = 48, 0.6, 0.70, 1440
T = ("PARITY S9 aucPoc [L2]", "PARITY S9 aucVaLo [L2]", "PARITY S9 aucVaHi [L2]")
def td_cme(t):  # f_tdIdx, CME template (ARCH §20.2 R-14 as read at S6; behavioural/S6.sh B15)
    dn = (dt.datetime.fromtimestamp(t / 1000 + 6 * 3600, NY).date() - E0).days
    return 5 * ((dn + 3) // 7) + min((dn + 3) % 7, 5)
def row(p, lo, step):
    return max(0, min(ROWS - 1, math.floor((p - lo) / step)))
def build(bars):
    hi = max(b[0] for b in bars); lo = min(b[1] for b in bars); step = (hi - lo) / ROWS
    if not step > 0: return (None,) * 3
    dif = [0.0] * (ROWS + 1)
    for h, l, o, c, v in bars:
        r0, r1, b0, b1 = row(l, lo, step), row(h, lo, step), row(min(o, c), lo, step), row(max(o, c), lo, step)
        ra = RNG * v / (r1 - r0 + 1); rb = (1.0 - RNG) * v / (b1 - b0 + 1)
        dif[r0] += ra; dif[r1 + 1] -= ra; dif[b0] += rb; dif[b1 + 1] -= rb
    prof = [0.0] * ROWS; run = tot = 0.0; pr = 0; mid = (ROWS - 1) / 2.0
    for r in range(ROWS):
        run += dif[r]; x = max(0.0, run); prof[r] = x; tot += x
        if x > prof[pr] or (x == prof[pr] and abs(r - mid) < abs(pr - mid)): pr = r
    if not tot > 0: return (None,) * 3
    a = b = pr; acc = prof[pr]
    while acc < VA * tot and (a > 0 or b < ROWS - 1):
        up = prof[b + 1] if b < ROWS - 1 else -1.0; dn = prof[a - 1] if a > 0 else -1.0
        if up >= dn: b += 1; acc += up
        else: a -= 1; acc += dn
    plo = lo + pr * step
    return (plo + 0.5 * step, lo + a * step, lo + (b + 1) * step)
bad = 0
for run in ("S9_NQ60", "S9_ES5", "S9_BTC60"):
    p = json.load(open(f"{out}/{run}.json"))["plots"]
    nn = sum(1 for t in T for x in p[t] if x is not None)
    print(f"  [{run}] Auction Context OFF: non-na M11 values {nn} (need 0)"); bad += nn > 0
for run, dfile, bars in (("S9_NQ60_auc", "NQ_1h", None), ("S9_ES5_auc", "ES_5m", 8000)):
    j = json.load(open(f"{out}/{run}.json")); p = j["plots"]; tm = j["times"]
    df = rc.load(f"{data}/{dfile}.csv.gz", bars=bars)
    assert len(df) == len(tm) and all(int(a) == int(b) for a, b in zip(df["time"], tm)), "bars differ from the run"
    A = rc.atr(df["high"].values, df["low"].values, df["close"].values, 14)
    wv = p["PARITY S9 wV [L2]"]
    day = None; held = []; full = False; cur = (None,) * 3; nbuilt = 0; mm = 0; viol = 0; first = None
    for i in range(len(df)):
        o, h, l, c, v = (float(df[k].iat[i]) for k in ("open", "high", "low", "close", "volume"))
        if not (A[i] > 0):  # the engine skips a bar without valid data (dataOK: A computable)
            exp = cur
        else:
            d = td_cme(int(tm[i]))
            if day is None or d != day:
                if day is not None and not full and held:
                    cur = build(held) if wv[i] > 0 else (None,) * 3
                    nbuilt += cur[0] is not None
                held = []; full = False; day = d
            if len(held) < CAP: held.append((h, l, o, c, 0.0 if math.isnan(v) else v))
            else: full = True
            exp = cur
        got = tuple(p[t][i] for t in T)
        for g, e in zip(got, exp):
            if (g is None) != (e is None) or (g is not None and abs(g - e) > 1e-9 * max(1.0, abs(e))):
                mm += 1; first = i if first is None else first
        if got[0] is not None and not (got[1] <= got[0] <= got[2]): viol += 1
    ok = mm == 0 and viol == 0 and nbuilt >= 20
    bad += not ok
    print(f"  [{run}] {len(df)} bars, {nbuilt} trading-day profiles built by the twin; mismatches {mm}{'' if first is None else f' (first bar {first})'};"
          f" vaLo <= POC <= vaHi violated on {viol} bars; last POC {p[T[0]][-1]}, VA [{p[T[1]][-1]}, {p[T[2]][-1]}]")
sys.exit(1 if bad else 0)
PYEOF

echo "B7 · start points (R-31): skip 250 / 1000 against the full run on NQ 1h and ES 5m (all bars)"
$PY - "$OUT" "$R/out" <<'PYEOF' && echo "B7: PASS (tail gated; convergence and episodes reported)" || { echo "B7: FAIL"; rc=1; }
import json, sys
out, rout = sys.argv[1:3]
SIG = (("PARITY S9 vState [L4]", "vState", None), ("Vol percentile [L2]", "pi", "pi"))
bad = 0
for full, ref in (("S9_NQ60", "NQ_1h"), ("S9_ES5_full", "ES_5m")):
    F = json.load(open(f"{out}/{full}.json")); pred = {r["skip"]: r for r in json.load(open(f"{rout}/ref_s9_vol_{ref}.summary.json"))["start_points"]["runs"]}
    for sk in (250, 1000):
        S = json.load(open(f"{out}/{full}_s{sk}.json"))
        assert S["times"] == F["times"][sk:], "skip run is not the full run's suffix"
        for title, nm, pk in SIG:
            a, b = F["plots"][title][sk:], S["plots"][title]
            dis = [i for i in range(len(b)) if not ((a[i] is None and b[i] is None) or (a[i] is not None and b[i] is not None and abs(a[i] - b[i]) <= 1e-9 * max(1, abs(a[i]), abs(b[i]))))]
            ep = 0; lon = 0; run_ = 0; dset = set(dis); prev = False
            for i in range(len(b)):
                cur = i in dset
                if cur: run_ = run_ + 1 if prev else 1; lon = max(lon, run_)
                if cur and not prev: ep += 1
                prev = cur
            tail = len(b) - 1000; tdis = sum(1 for i in dis if i >= tail); tag = 100.0 * (1000 - tdis) / 1000
            btc = (dis[-1] + 1) if dis else 0
            pr = pred[sk] if pk is None else pred[sk][pk]
            ok = tag >= 98.0
            bad += not ok
            print(f"  [{full} skip {sk}] {nm}: tail agreement {tag:.1f} pct (need >= 98){'' if ok else ' FAIL'}; bars_to_converge {btc} (reference prediction {pr['bars_to_converge']});"
                  f" episodes {ep}, longest {lon} (prediction {pr['episodes']}, {pr['longest_episode']}); disagreements {len(dis)}/{len(b)} (prediction {pr['disagreements_total']})")
sys.exit(1 if bad else 0)
PYEOF

echo "B8 · M15 registry snapshot and M16 regime (probes/s9_reg_probe.pine appended)"
node -e '
const dir = process.argv[1]; let ok = true;
const ROWS = ["NRM-02", "NRM-03", "NRM-05", "DQ-06", "STR-02", "TRD-01", "VOL-01", "VOL-03", "VOL-04", "VOL-05", "VLM-01", "HTF-01 HTF", "HTF-01 STF", "HTF-01 EXE", "HTF-03", "SES-01", "SES-03", "SES-04", "INT-02"];
let abn = 0, exp = 0, chg = 0;
for (const run of process.argv.slice(2)) { const j = require(`${dir}/${run}.json`), p = j.plots, N = j.times.length, msg = [];
  const all = (t, f) => (p[t] || []).every(f);
  if (!all("probe reg size", (x) => x === 19)) { ok = false; msg.push("size != 19"); }
  if (!all("probe reg ids", (x) => x === 1)) { ok = false; msg.push("ids out of order"); }
  if (!all("probe reg wDir", (x) => x === 0)) { ok = false; msg.push("wDir != 0"); }
  let rowsBad = 0, eng = 0;
  for (const r of ROWS) { const v = p[`probe row ${r}`]; if (!v) { ok = false; msg.push(`row ${r} missing`); continue; }
    const nb = v.filter((x) => x !== null && x !== 1).length; eng = v.filter((x) => x !== null).length; if (nb) { rowsBad++; ok = false; msg.push(`${r} wrong on ${nb} bars`); } }
  const vs = p["PARITY S9 vState [L4]"], ch = p["probe regime chg"]; let chBad = 0, nCh = 0;
  for (let i = 1; i < N; i++) if (ch[i] === 1) { nCh++; if (!(vs[i] >= 0 && vs[i - 1] >= 0 && vs[i] !== vs[i - 1])) chBad++; } else if (ch[i] === 0 && vs[i] >= 0 && vs[i - 1] >= 0 && vs[i] !== vs[i - 1]) chBad++;
  if (chBad) { ok = false; msg.push(`regime event wrong on ${chBad} bars`); }
  const a = p["probe regime abnormal"].filter((x) => x === 1).length, e = p["probe regime expanded"].filter((x) => x === 1).length;
  abn += a; exp += e; chg += nCh;
  const dist = (t) => { const c = {}; for (const x of p[t]) c[x] = (c[x] || 0) + 1; return JSON.stringify(c); };
  console.log(`  [${run}] ${ROWS.length} rows on ${eng} engine bars: ${rowsBad} rows wrong; regime events ${nCh}; label "abnormal" on ${a} bars, "EXPANDED" on ${e}; feature states VOL-01 ${dist("probe dq VOL-01")}, VOL-03 ${dist("probe dq VOL-03")}, VLM-01 ${dist("probe dq VLM-01")}, STR-02 ${dist("probe dq STR-02")}, HTF-01 ${dist("probe dq HTF-01 HTF")}; DQ-06 values ${dist("probe val DQ-06")}${msg.length ? " :: " + msg.join("; ") : ""}`); }
if (!(abn > 0 && exp > 0 && chg > 0)) { ok = false; console.log("  vacuous: no abnormal / EXPANDED label or no regime event"); }
console.log(ok ? "B8: PASS" : "B8: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S9P_NQ60 S9P_ES5 S9P_BTC60 || rc=1

echo "B9 · regression against S8 (same data): the target, ledger and PARITY S7 / S8 plots equal on every bar"
node -e '
const dir = process.argv[1]; let ok = true;
const T = ["DOL Price", "DOL Dist ATR [L2]", "Ledger hit rate [R]", "Swept DOL Price", "PARITY S2 DOL Price", "PARITY S7 dupKeys [L1]", "PARITY S7 mergeViol [L1]",
  "PARITY S7 arriveViol [L1]", "PARITY S7 deadLive [L1]", "PARITY S7 nPool [L1]", "PARITY S7 nReg [L1]", "PARITY S7 nPark [L1]", "PARITY S7 nRegion [L1]", "PARITY S7 nDead [L1]",
  "PARITY S8 ev [L3]", "PARITY S8 evAny [L3]", "PARITY S8 inv [L1]", "PARITY S8 nWatch [L1]", "PARITY S8 im [L3]", "PARITY S8 nZone [L1]"];
for (const t of ["NQ60", "ES5", "BTC60"]) { let s8; try { s8 = require(`${dir}/S8_${t}.json`); } catch (e) { console.log(`  [${t}] S8 run missing`); ok = false; continue; }
  const s9 = require(`${dir}/S9_${t}.json`); const a = s9.plots, b = s8.plots; const diff = [];
  if (JSON.stringify(s9.times) !== JSON.stringify(s8.times)) { console.log(`  [${t}] bar times differ`); ok = false; continue; }
  for (const k of T) { if (!a[k] || !b[k]) { diff.push(`${k} missing`); continue; } let m = 0; for (let i = 0; i < a[k].length; i++) if (a[k][i] !== b[k][i]) m++; if (m) diff.push(`${k} ${m}`); }
  let m2 = 0; for (let i = 0; i < a["DOL Price"].length; i++) if (a["DOL Price"][i] !== a["PARITY S2 DOL Price"][i]) m2++;
  const al = (j) => j.alerts.length;
  if (diff.length || m2 || al(s9) !== al(s8)) ok = false;
  console.log(`  [${t}] ${a["DOL Price"].length} bars, ${T.length} plots: ${diff.length ? "DIFFER " + diff.join(", ") : "identical to S8"}; S2 parity ${m2} mismatches; alert events S9 ${al(s9)}, S8 ${al(s8)}`); }
console.log(ok ? "B9: PASS" : "B9: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B10 · provider bookkeeping: missing timeframes, unknown tickers and runtime warnings (0 required)"
WRUNS=""; for c in $WV_CASES; do WRUNS="$WRUNS S9W_${c%%:*}_${c##*:}"; done
node -e '
const dir = process.argv[1]; let ok = true, n = 0;
for (const t of process.argv.slice(2)) { const j = require(`${dir}/${t}.json`), m = j.meta; n++;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [], w = (j.warnings || []).reduce((s, x) => s + x.count, 0); if (mt.length || ut.length || w) { ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}, runtime warnings ${w}`); } }
console.log(`  ${n} runs checked`); console.log(ok ? "B10: PASS" : "B10: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S9_NQ60 S9_ES5 S9_BTC60 S9_ES5_full S9_NQ60_s250 S9_NQ60_s1000 S9_ES5_full_s250 S9_ES5_full_s1000 \
  S9_NQ60_auc S9_ES5_auc S9_NQ60_hysa S9P_NQ60 S9P_ES5 S9P_BTC60 $WRUNS || rc=1

echo "B11 · PineTS ms/bar, S9 against S8 (reported, not gated)"
node -e '
const dir = process.argv[1];
for (const t of ["NQ60", "ES5", "BTC60"]) { const f = (s) => { try { const m = require(`${dir}/${s}_${t}.json`).meta; return `${(m.ms / m.bars).toFixed(2)} ms/bar (${m.bars} bars, ${m.ms} ms)`; } catch (e) { return "no run"; } };
  console.log(`  [${t}] S9 ${f("S9")}; S8 ${f("S8")}`); }' "$(pwd)/$OUT"
echo "B11: REPORTED"

echo "B12 · validator: 0 errors and no new error or warning against S8"
node $VP/validate.cjs --json $OUT/S9_val_s8.json --quiet $S8 > /dev/null
node $VP/validate.cjs --json $OUT/S9_val_s9.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S8: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S9: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S8 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S8 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B12: PASS" : "B12: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S9_val_s8.json" "$(pwd)/$OUT/S9_val_s9.json" || rc=1
exit $rc
