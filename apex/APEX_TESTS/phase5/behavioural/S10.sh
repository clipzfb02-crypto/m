#!/usr/bin/env bash
# S10 behavioural acceptance (BUILD_PLAN S10 "M17 DOL Ranking, prior tables, horizon and mode"; ARCH §8, §12.4, §17.3,
# §3.3 E-1 / E-7, §20.2 R-14-R-24, R-37, R-61-R-63, R-67, R-68, R-93), run by step_gate.sh 10 from the repository root.
# S9 = snapshots/S9.pine. The G4 runs (out/S10_NQ60.json with --lower NQ_5m@5, S10_ES5.json, S10_BTC60.json with
# --lower BTC_15m@15) are reused; the other runs are made here (run_if_stale, behavioural/S9.sh's helper) and the T5
# probe (probes/S10_t5_probe.pine, R-93 layout) is appended to the start-point runs.
#   B1 static (comments stripped): the M17 constants and the H constants; the two inputs (Operating Mode BALANCED |
#      FAST | LOCK, default BALANCED; Horizon, one constant options list of eight values, default Auto); the card's interfaces
#      (bestUp, bestDn, leadSide, dsUp, dsDn, pDispUp, pDispDn, etaUp, etaDn, ftUp, ftNeither, H, f_p0, f_pPrior,
#      f_shift, f_isK4, the VALIDATED table prValid with zero rows); S2's interim selection is gone (no activeId /
#      activeLv); f_p0 is uncapped (no 0.95, not v2 f_pot); M06 holds both committed targets of t - 1 (bestToUp /
#      bestToDn, item 34); FX_N = 27 with the NRM-07, DOL-01, DOL-06, DOL-07 rows (item 41); the PARITY S2 / S7 / S8
#      plots and the three M11 plots PARITY S9 aucPoc / aucVaLo / aucVaHi are retired and the 19 PARITY S10 plots are
#      constant-coloured data-window plots with a type tag in the title (item 43; ARCH §7.3 L-TAG); every T5 hook line
#      carries its transient tag; the R-93 ran flags (item 32).
#   B2 (card) parity with ref_s10_prior.py check (pPrior / p0 <= 1e-9, DS brute-force count with ties, the challenger
#      replay of T from the exported rank-1 keys and pPrior, R-23, and the exported tgtChgWhy against the replay's, R-21 /
#      R-62): NQ 1h all bars and BTC 1h 8,000 (NONE cell) in
#      BALANCED, NQ 1h FAST, ES 5m 8,000 (RESEARCH cell) in BALANCED and FAST.
#   B3 (card) the in-script asserts on every engine bar of every run: "PARITY S10 unit [L1]" = 0 (U1 RESEARCH crosses 0.5 at
#      3.40, U2 p0 crosses at 0.42156·sqrt(H) for every H, U3 p0(0.25, 60) = 0.959 > 0.95, U4 Pi(1, 2; 20) = 0.659 ±
#      0.002, U5 array.binary_search_rightmost with the equality fix: absent, duplicates, below the first, above the
#      last), "PARITY S10 rankViol [L1]" = 0 (rank order = distance order), DS in [0, 100] and an integer, ETA50 a grid code
#      or 999 (R-63), and non-vacuous (DS and both targets on some bars).
#   B4 (item 32) hook identity: a copy with the hooks stubbed (f_t5rec pushes nothing, the three ran flags false) is
#      equal to the hooked file on every plot, alert and drawing (compare_runs.mjs --tol 0; NQ 1h all bars, ES 5m
#      8,000); the probe-appended NQ 1h run equals the plain run on every plot of the plain run and on its alerts.
#   B5 (item 32) the T5 evaluator on the R-93 layout (t5/t5_eval.py pair, the classes of the S10 gate_steps.conf line):
#      NQ 1h skip 250 and ES 5m skip 1,000 against the full runs. Gated: the runs read as the R-93 layout (K >= 32 per
#      side, M >= 16, t5 ruleset 93), no near-set or record overflow, 0 records without their pass flag, 0 unknown rule
#      codes, 0 record unit mismatches. Reported: the R-67 / R-68 / R-31 verdicts (S10 is not a milestone; S14 is).
#      The probe has M = 32 record slots since S10 gate run 1 (R-93's merge records reach 28 per bar; M >= 16).
#   B6 (card; item 33; R-24, R-61; ARCH §20.2 R-94; VALIDATION_PLAN DEV-53) DS start point, the ring class: DS takes
#      each target T's R-67 verdict through the ring (t5/t5_eval.py pair --ring). Pairs: NQ 1h skip 250 (NONE, b 1,013)
#      and ES 5m skips 1,000 and 1,009 (RESEARCH, b 1,349), against the full runs, each in BALANCED and FAST, all with
#      the T5 probe. Sigma = the later slots u >= 513 on which a side's target price disagrees and R-67 attributes it (P,
#      U, S); the hybrid ring takes the full run's eta* on Sigma slots, the later run's elsewhere. C2 ref_s10_prior.py
#      check (lvr_source docs) on every run of the pairs; C1 each run's exported DS = the brute force over its own eta*
#      on every bar; C3 R-67 passes on both target plots; C4 the brute force over the hybrid ring = the full run's DS on
#      every later bar j >= b (C4 replaces S10 gate run 1's T-held-equal diagnostic). PASS iff C1-C4; then every DS
#      difference at j >= b is attributed. NQ 1h must have Sigma empty and no DS difference at j >= b. The raw / tv9
#      split must be 0 in C1 and C4 (R-101: the ranked value is in the ring; a split is a checker defect). Reported:
#      Sigma per side, the last Sigma slot, attributed counts and shares, the last attributed bar (<= the last Sigma
#      slot + 499) and the differences before b; ETA50 per side takes the verdict of "Target σ price [L1]", else of
#      "Dist σ ATR [L2]" (R-68), else must be identical (R-94, R-99; reported, not gated at S10); first touch takes the
#      verdicts of both targets and both distances on the last bar (R-98). B6c, the DS control stage, runs before the
#      B6 result is read:
#      PC-DS1 ... PC-DS6 (t5/mk_controls.py) in BALANCED with the probe on NQ 1h (full file; skips 0, 250) and ES 5m
#      (full file; skips 0, 1,000, 1,009: on R-94's other option, the first 4,000 bars, the unmodified copy fails C3 by
#      R-67's cap and tail over the shorter window); every control must fail by its named clause (C1, C4, an unattributed
#      target slot in C4's ring, an unattributed DS bar with no Sigma slot in its ring), the unmodified copy must pass
#      every pair, and every control-stage run must end with 0 runtime warnings (t5_eval.py dscontrols).
#   B7 (item 36, reported) start-dependent registry keys: on the T5 runs, bars where a selection input holds the same
#      (src, kind, state, price) under a different key in the two runs, by tag, and whether such a bar changes T, kappa
#      or a rank-1 candidate's identity.
#   B8 regression against S9 (same data): the 11 PARITY S9 plots S10 keeps and "Vol percentile [L2]" equal on every bar
#      (M17 reads M09-M16 only through its prior).
#   B9 provider bookkeeping: 0 missing timeframes, 0 unknown tickers and 0 runtime warnings on every run.
#   B10 (reported) PineTS ms/bar of S10 against S9's G4 runs.
#   B11 validator: 0 errors and no error or warning that S9 did not have.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S9=$P5/snapshots/S9.pine; PROBE=$P5/probes/S10_t5_probe.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python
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

echo "B1 · S10 static checks (comments stripped; ARCH §8, §17.3, §3.3 E-1 / E-7, §20.2 R-14-R-23, R-93)"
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
const s10 = strip(process.argv[1]), s9 = strip(process.argv[2]);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
const word = (id) => new RegExp("(^|[^A-Za-z0-9_.])" + id + "(?![A-Za-z0-9_])");
// constants (ARCH §8.2-§8.5, §17.3; MATH F-28, F-29; R-15-R-18, R-21, R-63)
const K = { PR_B0: "1.548", PR_B1: "-1.053", PR_B2: "-0.174", PR_BL: "-0.573", SIGMA1: "0.625", CELL_NONE: "0", CELL_RES: "1", CELL_VAL: "2",
  LEAD_EPS: "1e-6", RETAIN_LO: "0.0", IMMINENT_ATR: "0.18", SWEEP_BARS: "24", DS_RING: "500", DS_MIN: "100", LOGIT_EPS: "1e-6", CZ_BARS: "2",
  ETA_GT120: "999", WHY_FIRST: "1", WHY_LIFE: "2", WHY_EJECT: "3", WHY_TRIM: "4", WHY_BAND: "5", WHY_CHAL: "6", WHY_UNEXPL: "7", FX_N: "27" };
for (const [k, v] of Object.entries(K)) if (!s10.some((l) => new RegExp("^const (?:int|float)\\s+" + k + "\\s*=\\s*" + v.replace(/[.\-]/g, (c) => "\\" + c) + "\\s*$").test(l.trimEnd()))) fail(`const ${k} = ${v} missing`);
for (const [k, v] of Object.entries({ BAND_LO: "0.25", BAND_HI: "6.0", RETAIN_HI: "6.6" })) if (!s10.some((l) => new RegExp("^const float\\s+" + k + "\\s*=\\s*" + v.replace(".", "\\.") + "\\s*$").test(l.trimEnd()))) fail(`const ${k} = ${v} missing`);
// H and its derived constants (ARCH §17.3)
const H = { H: /^int\s+H\s+= hIn == "Auto" \? \(styleIn == "Day Trading" and chSec >= 900 and chSec <= 1800 \? 20 : 60\) : hFell \? 20 : /,
  H_SP: /^int\s+H_SP\s+= math\.max\(1, math\.round\(H \/ 12\.0\)\)$/, H_WG: /^int\s+H_WG\s+= 33 \* H$/, H_WCAL: /^int\s+H_WCAL\s+= math\.max\(10000, 1300 \* H_SP\)$/,
  H_DAPP: /^float\s+H_DAPP\s+= 0\.33 \* math\.pow\(H, 0\.57\)$/, N_CH: /^int\s+N_CH\s+= modeFast \? 1 : 2$/ };
for (const [k, re] of Object.entries(H)) if (!s10.some((l) => re.test(l.trimEnd()))) fail(`${k} (ARCH §17.3 / F-30b) not found`);
// inputs
const mi = raw.find((l) => /^string modeIn\s+= input\.string\(/.test(l)) || "", hi = raw.find((l) => /^string hIn\s+= input\.string\(/.test(l)) || "";
if (!/input\.string\("BALANCED", "Operating Mode", options = \["BALANCED", "FAST", "LOCK"\]/.test(mi)) fail("Operating Mode input (default BALANCED, options BALANCED / FAST / LOCK)");
if (!/input\.string\("Auto", "Horizon", options = \["Auto", "20", "40", "60", "80", "100", "120", "5 \(Custom style\)", "10 \(Custom style\)"\]/.test(hi)) fail("Horizon input (default Auto, one options list of eight values + Auto)");
const nIn = (c) => c.filter((l) => /input\.(bool|int|float|string|source|symbol|timeframe|color|session|time|price|text_area|enum)\(/.test(l)).length;
if (nIn(s10) !== nIn(s9) + 2) fail(`inputs: S10 ${nIn(s10)}, S9 ${nIn(s9)} (need S9 + 2: Operating Mode, Horizon)`);
// interfaces (card)
const def = (id) => s10.findIndex((l) => { const t = l.trim();
  return new RegExp("^(?:const\\s+)?(?:var\\s+)?(?:[A-Za-z0-9_.]+(?:<[^>]*>)?\\s+)?" + id + "\\s*(?:=|\\()").test(t) || new RegExp("^(?:type|method)\\s+(?:[A-Za-z0-9_<>]+\\s+)?" + id + "\\b").test(t); });
const ifaces = ["M17State", "PriorRow", "prValid", "bestUp", "bestDn", "leadSide", "dsUp", "dsDn", "pDispUp", "pDispDn", "etaUp", "etaDn", "ftUp", "ftNeither", "H", "H_SP",
  "H_WG", "H_WCAL", "H_DAPP", "N_CH", "f_p0", "f_pPrior", "f_cellOf", "f_shift", "f_isK4", "f_selSide", "f_rankFirst", "f_dsCount", "f_dsSlot", "f_ds", "f_eta50", "f_bucket", "f_pDisp", "f_unitFails"];
for (const id of ifaces) if (def(id) < 0) fail(`interface ${id} not defined`);
if (!s10.some((l) => /^var array<PriorRow> prValid = array\.new<PriorRow>\(\)$/.test(l.trim()))) fail("prValid must start with zero rows");
if (s10.some((l) => /prValid\.(push|insert|set|unshift)\(/.test(l))) fail("prValid is written (the VALIDATED table has zero rows at launch)");
for (const id of ["activeId", "activeLv"]) if (s10.some((l) => word(id).test(l))) fail(`${id} (S2 interim selection) still present`);
const p0 = s10.slice(def("f_p0"), def("f_p0") + 6).join("\n");
if (/0\.95|f_pot/.test(p0)) fail("f_p0 is capped or calls f_pot (ARCH §8.2: uncapped)");
if (!s10.some((l) => /bestToUp/.test(l)) || !s10.some((l) => /bestToDn/.test(l)) || s10.some((l) => word("bestId").test(l))) fail("M06 must hold bestToUp / bestToDn (item 34), no single bestId");
if (!/f_shift\(int bucket\) =>\s*$/.test(s10[def("f_shift")]) || !/^\s+0\.0\s*$/.test(s10[def("f_shift") + 1])) fail("f_shift must be the S12 stub returning 0.0");
if (!/^\s+false\s*$/.test(s10[def("f_isK4") + 1])) fail("f_isK4 must be the stub returning false");
// registry rows (item 41)
for (const r of ["NRM-07", "DOL-01", "DOL-06", "DOL-07"]) if (s10.filter((l) => l.includes(`Feat.new("${r}"`)).length !== 2) fail(`registry row ${r}: need 2 (one per side)`);
// plots (item 43)
for (const [pre, n9, n10] of [["PARITY S2 ", 1, 0], ["PARITY S7 ", 9, 0], ["PARITY S8 ", 6, 0], ["PARITY S9 auc", 3, 0], ["PARITY S9 ", 14, 11]]) {
  const a = s9.filter((l) => l.trim().startsWith("plot(") && l.includes("\"" + pre)).length, b = s10.filter((l) => l.trim().startsWith("plot(") && l.includes("\"" + pre)).length;
  if (a !== n9 || b !== n10) fail(`${pre.trim()} plots: S9 ${a} (need ${n9}), S10 ${b} (need ${n10})`); }
const p10 = s10.filter((l) => /^plot\(.*"PARITY S10 /.test(l.trim()));
if (p10.length !== 19 || p10.some((l) => !/"PARITY S10 \w+ \[(?:K[1-4]·)?L[1-4]\]", color = cGhost, display = display\.data_window\)$/.test(l.trim()))) fail(`PARITY S10 plots: ${p10.length} (need 19, a [K·L] / [L] tag, colour cGhost, data window)`);
for (const t of ["Target ▲ price [L1]", "Target ▼ price [L1]", "Dist ▲ ATR [L2]", "Dist ▼ ATR [L2]", "Draw Score ▲ [K2·L4]", "Draw Score ▼ [K2·L4]"]) if (!s10.some((l) => l.trim().startsWith("plot(") && l.includes("\"" + t + "\""))) fail(`plot ${t} missing`);
// T5 hooks (item 32): every hook line tagged; R-93 ran flags
const tag = "T5 probe hook (transient; removed at S20 after its milestone)";
const hookLines = raw.filter((l) => /\bf_t5rec\(|\bt5R\.push\(|t5(RegRan|ParkRan|EjRan)\s*:=\s*(?!false\b)\S/.test(l) && !/^\s*\/\//.test(l));
const untagged = hookLines.filter((l) => !l.includes(tag) && !/^\s+t5R\.push\(/.test(l));
if (untagged.length) fail(`untagged hook lines: ${untagged.map((l) => l.trim().slice(0, 60)).join(" | ")}`);
if (!s10.some((l) => /^\s+t5RegRan\s+:= f_tau\(\) % REENTRY_TAU == 0 or regNew$/.test(l.trimEnd())) || !s10.some((l) => /^\s+t5ParkRan := true$/.test(l.trimEnd())) || !s10.some((l) => /^\s+t5EjRan\s+:= true$/.test(l.trimEnd()))) fail("R-93 ran flags (reRan: tau mod 5 = 0 or an entry pushed; park and ejection: every engine bar)");
const rec = s10.filter((l) => /f_t5rec\(([0-9.]+),/.test(l)).map((l) => /f_t5rec\(([0-9.]+),/.exec(l)[1]).sort().join(",");
if (rec !== "1.0,2.0,3.0") fail(`record sites with rule codes ${rec} (need R-93: 1.0 registry, 2.0 park, 3.0 ejection)`);
console.log(`  ${Object.keys(K).length + 3} constants; ${Object.keys(H).length} H / mode lines; ${ifaces.length} interfaces; ${p10.length} PARITY S10 plots; ${hookLines.length} hook lines; record codes ${rec}`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S9" || rc=1
[ "${S10_B1_ONLY:-0}" = 1 ] && exit $rc

echo "Runs (S10 = $PINE sha256 $(sha $PINE | cut -c1-16)…; probe $PROBE sha256 $(sha $PROBE | cut -c1-16)…)"
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B2-B7 cannot be evaluated"; exit 1; }
PY="$PYB -I"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
ESF=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower $DATA/BTC_15m.csv.gz@15)
FAST=$OUT/s10_fast.inputs.json
$PY -c "import json; print(json.dumps({'Operating Mode': 'FAST'}))" > $FAST
# B4: the hooks stubbed (f_t5rec pushes nothing; the three ran flags stay false)
NOHOOK=$OUT/S10_nohook.pine
$PY - "$PINE" "$NOHOOK" <<'PYEOF' || { echo "cannot build the stubbed copy"; exit 1; }
import re, sys
s = open(sys.argv[1], encoding="utf-8").read()
body = "    t5R.push(rule)\n    t5R.push(hid)\n    t5R.push(raw)\n    t5R.push(unit)\n    t5R.push(px)\n"
assert s.count(body) == 1, "f_t5rec body"
s = s.replace(body, "    true\n")
n = 0
for flag in ("t5RegRan", "t5ParkRan", "t5EjRan"):
    s, k = re.subn(r"^(    " + flag + r"\s*:= )(?!false)[^\n]*$", r"\1false", s, flags=re.M)
    n += k
assert n == 3, f"ran-flag lines {n}"
open(sys.argv[2], "w", encoding="utf-8").write(s)
PYEOF
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S10_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S10_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S10_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S10P_ES5F.json $PINE "${ESF[@]}" --append $PROBE & pids+=($!)
wave
run_if_stale $OUT/S10P_ES5F_s1000.json $PINE "${ESF[@]}" --skip 1000 --append $PROBE & pids+=($!)
run_if_stale $OUT/S10P_NQ60.json $PINE "${NQ[@]}" --append $PROBE & pids+=($!)
run_if_stale $OUT/S10P_NQ60_s250.json $PINE "${NQ[@]}" --skip 250 --append $PROBE & pids+=($!)
run_if_stale $OUT/S10F_ES5F.json $PINE "${ESF[@]}" --inputs $FAST --append $PROBE & pids+=($!)
wave
run_if_stale $OUT/S10F_ES5F_s1000.json $PINE "${ESF[@]}" --skip 1000 --inputs $FAST --append $PROBE & pids+=($!)
run_if_stale $OUT/S10F_NQ60.json $PINE "${NQ[@]}" --inputs $FAST --append $PROBE & pids+=($!)
run_if_stale $OUT/S10F_NQ60_s250.json $PINE "${NQ[@]}" --skip 250 --inputs $FAST --append $PROBE & pids+=($!)
run_if_stale $OUT/S10F_ES5.json $PINE "${ES[@]}" --inputs $FAST & pids+=($!)
wave
# R-94 (B6): ES 5m skip 1,009 in both modes (an ES 5m full-file run holds about 4 GB: at most two per wave)
run_if_stale $OUT/S10P_ES5F_s1009.json $PINE "${ESF[@]}" --skip 1009 --append $PROBE & pids+=($!)
run_if_stale $OUT/S10F_ES5F_s1009.json $PINE "${ESF[@]}" --skip 1009 --inputs $FAST --append $PROBE & pids+=($!)
wave
run_if_stale $OUT/S10H_NQ60.json $NOHOOK "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S10H_ES5.json $NOHOOK "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S9_NQ60.json $S9 "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S9_ES5.json $S9 "${ES[@]}" & pids+=($!)
wave
run_if_stale $OUT/S9_BTC60.json $S9 "${BT[@]}" & pids+=($!)
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B10 cannot be evaluated"; exit 1; }

echo "B2 · parity with ref_s10_prior.py check (pPrior / p0 <= 1e-9; DS brute force; challenger replay, R-23)"
b2=0
for spec in "S10_NQ60:" "S10F_NQ60:FAST" "S10_BTC60:" "S10_ES5:" "S10F_ES5:FAST"; do
  run=${spec%%:*}; mode=${spec##*:}; PAR=(); [ -n "$mode" ] && PAR=(--params "{\"mode\":\"$mode\"}")
  $PY $R/ref_s10_prior.py check --pinets $OUT/$run.json "${PAR[@]}" --ref-out $OUT/${run}_ref_s10.csv.gz --json $OUT/${run}_ref_s10.json > $OUT/${run}_ref_s10.txt 2>&1; e=$?
  echo "  [$run${mode:+ $mode}] exit $e: $(grep -E 'RESULT|VERDICT|PASS|FAIL' $OUT/${run}_ref_s10.txt | tail -1)"
  [ $e -eq 0 ] || { b2=1; tail -15 $OUT/${run}_ref_s10.txt | sed 's/^/    | /'; }
done
[ $b2 -eq 0 ] && echo "B2: PASS" || { echo "B2: FAIL"; rc=1; }

echo "B3 · in-script asserts on every engine bar (unit U1-U5, rank order, DS range, ETA50 codes) and non-vacuity"
node -e '
const dir = process.argv[1]; let ok = true;
for (const run of process.argv.slice(2)) { const j = require(`${dir}/${run}.json`), p = j.plots, msg = [];
  const nn = (t) => (p[t] || []).filter((x) => x !== null);
  const u = nn("PARITY S10 unit [L1]"), rv = nn("PARITY S10 rankViol [L1]"), eta = nn("PARITY S10 eta50 [K3·L4]");
  const ds = [...nn("Draw Score ▲ [K2·L4]"), ...nn("Draw Score ▼ [K2·L4]")];
  if (!u.length || u.some((x) => x !== 0)) msg.push(`unit asserts failing on ${u.filter((x) => x !== 0).length} bars (${u.length} engine bars)`);
  if (rv.some((x) => x !== 0)) msg.push(`rank-order violations on ${rv.filter((x) => x !== 0).length} bars`);
  if (ds.some((x) => !(x >= 0 && x <= 100 && Number.isInteger(x)))) msg.push("DS outside [0, 100] or not an integer");
  const grid = new Set([0, 5, 10, 20, 40, 60, 80, 100, 120, 999]);   // 0: no target (the plot packs 1000 * up + down)
  const codes = eta.flatMap((x) => [Math.floor(x / 1000), x % 1000]);
  if (codes.some((c) => !grid.has(c))) msg.push(`ETA50 codes off the grid: ${[...new Set(codes.filter((c) => !grid.has(c)))].join(" ")}`);
  const tu = nn("Target ▲ price [L1]").length, td = nn("Target ▼ price [L1]").length;
  if (!ds.length || !tu || !td) msg.push(`vacuous: DS ${ds.length}, T+ ${tu}, T- ${td} bars`);
  if (msg.length) ok = false;
  console.log(`  [${run}] ${j.times.length} bars: unit 0 on ${u.length} engine bars; rank violations ${rv.filter((x) => x !== 0).length}; DS ${ds.length} values in [${Math.min(...ds)}, ${Math.max(...ds)}]; ETA50 codes ${[...new Set(codes)].sort((a, b) => a - b).join(" ")}; T+ ${tu}, T- ${td} bars${msg.length ? " :: " + msg.join("; ") : ""}`); }
console.log(ok ? "B3: PASS" : "B3: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S10_NQ60 S10F_NQ60 S10_ES5 S10F_ES5 S10_BTC60 S10P_ES5F S10F_ES5F || rc=1

echo "B4 · hook identity (item 32; compare_runs.mjs --tol 0): stubbed hooks = hooked file; probe-appended = plain"
b4=0
for t in NQ60 ES5; do
  node $P5/compare_runs.mjs --ref $OUT/S10_$t.json --test $OUT/S10H_$t.json --alerts --drawings --tol 0 > $OUT/S10_b4_$t.txt 2>&1; e=$?
  echo "  [$t] hooks stubbed vs hooked: exit $e; $(grep -c 'identical on' $OUT/S10_b4_$t.txt) plots identical; $(tail -1 $OUT/S10_b4_$t.txt)"
  [ $e -eq 0 ] || { b4=1; grep -v 'identical on' $OUT/S10_b4_$t.txt | head -8 | sed 's/^/    | /'; }
done
PL=$(node -e 'console.log(Object.keys(require(process.argv[1]).plots).join(","))' "$(pwd)/$OUT/S10_NQ60.json")
node $P5/compare_runs.mjs --ref $OUT/S10_NQ60.json --test $OUT/S10P_NQ60.json --plots "$PL" --alerts --tol 0 > $OUT/S10_b4_probe.txt 2>&1; e=$?
echo "  [NQ60] probe appended vs plain: exit $e; $(grep -c 'identical on' $OUT/S10_b4_probe.txt) plots identical; $(tail -1 $OUT/S10_b4_probe.txt)"
[ $e -eq 0 ] || { b4=1; grep -v 'identical on' $OUT/S10_b4_probe.txt | head -8 | sed 's/^/    | /'; }
[ $b4 -eq 0 ] && echo "B4: PASS" || { echo "B4: FAIL"; rc=1; }

echo "B5 · T5 evaluator on the R-93 layout (t5/t5_eval.py pair; classes of the S10 gate_steps.conf line)"
CONF=$(awk -F'|' '/^S10\|/ { line = $0 } END { print line }' $P5/gate_steps.conf)
IFS='|' read -r _ _ _ _ _ C_2H C_MSS C_MST _ C_SEED _ _ _ <<< "$CONF"
b5=0
for spec in "NQ60:S10P_NQ60:S10P_NQ60_s250:$DATA/NQ_1h.csv.gz" "ES5F:S10P_ES5F:S10P_ES5F_s1000:$DATA/ES_5m.csv.gz"; do
  IFS=: read -r tag fr lr dat <<< "$spec"
  $PY $P5/t5/t5_eval.py pair $OUT/$fr.json $OUT/$lr.json --data $dat --targets "$C_MSS" --seed "$C_SEED" --tail-only "$C_MST" --within $C_2H --json $OUT/S10_t5_$tag.json > $OUT/S10_t5_$tag.txt 2>&1; e=$?
  [ $e -le 1 ] || { echo "  [$tag] t5_eval error (exit $e): $(tail -2 $OUT/S10_t5_$tag.txt)"; b5=1; continue; }
  $PY - $OUT/S10_t5_$tag.json "$tag" <<'PYEOF' || b5=1
import json, sys
r = json.load(open(sys.argv[1])); tag = sys.argv[2]
bad = []
if r["layout"] != "R-93" or r["K"] < 32 or r["M"] < 16: bad.append(f"layout {r['layout']} K {r['K']} M {r['M']}")
for k in ("ns_overflow_bars", "rec_overflow_bars"):
    if any(r[k].values()): bad.append(f"{k} {r[k]}")
for k in ("records_without_pass_flag", "records_unknown_rule", "record_unit_mismatch", "hid_not_exact"):
    if r[k]: bad.append(f"{k} {r[k]}")
um = max(v for w in r["unit_recompute_max_rel"].values() for v in w.values())
print(f"  [{tag} skip {r['skip']}] layout {r['layout']} (K {r['K']}, M {r['M']}); max nsN {r['max_nsN']} (per side {r.get('max_ns_side')}), max rN {r['max_rN']}; "
      f"U objects {len(r['U_objects'])}; keeper price mismatches {r['U_keeper_price_mismatch']}; later chart pre-start inputs {r['later_chart_prestart_inputs']}; "
      f"unit recompute max rel {um:.1e}{' :: ' + '; '.join(bad) if bad else ''}")
for k, p in r["plots"].items():
    extra = f" by {p.get('by_cause')} unatt {p.get('unattributed')} (btc {p.get('unatt_btc')}, eps {p.get('unatt_episodes', [])[:3]})" if p["class"] != "tail-only" else f" episodes {p['episodes']}"
    print(f"    {p['class']:9s} {k!r}: {'PASS' if p['pass'] else 'FAIL'} (reported) tail {p['tail_agree_pct']} % dis {p['n_dis']} btc {p['btc_all']}{extra}"
          + (f" cap {p['cap_share_pct']} %" if "cap_share_pct" in p else "") + (f" n* {p['nstar']}" if "nstar" in p else ""))
print(f"    R-67 / R-68 / R-31 verdict (reported; S10 is not a milestone): {'PASS' if r['pass'] else 'FAIL'}")
sys.exit(1 if bad else 0)
PYEOF
done
[ $b5 -eq 0 ] && echo "B5: PASS (hooks and layout; verdicts reported)" || { echo "B5: FAIL"; rc=1; }

echo "B6 · DS start point, R-94's ring class (item 33; R-24, R-61; ARCH §20.2 R-94; VALIDATION_PLAN DEV-53)"
# The DS ring of each pair is checked through the targets' R-67 verdicts (t5/t5_eval.py pair --ring): C2 on every run,
# C1 / C3 / C4 on every pair, then the DS control stage B6c; the B6 result is read after B6c.
b6=0
RING="Draw Score ▲ [K2·L4]@Target ▲ price [L1]/PARITY S10 logitUp [K3·L4],Draw Score ▼ [K2·L4]@Target ▼ price [L1]/PARITY S10 logitDn [K3·L4]"
RTGT="Target ▲ price [L1],Target ▼ price [L1]"
echo "  C2 · ref_s10_prior.py check, lvr_source docs (eta*, the brute-force DS and the challenger replay from each run's own bars)"
for spec in S10P_NQ60: S10P_NQ60_s250: S10P_ES5F: S10P_ES5F_s1000: S10P_ES5F_s1009: \
            S10F_NQ60:FAST S10F_NQ60_s250:FAST S10F_ES5F:FAST S10F_ES5F_s1000:FAST S10F_ES5F_s1009:FAST; do
  run=${spec%%:*}; mode=${spec##*:}
  par="{\"lvr_source\":\"docs\"${mode:+,\"mode\":\"$mode\"}}"
  $PY $R/ref_s10_prior.py check --pinets $OUT/$run.json --params "$par" --ref-out $OUT/${run}_c2.csv.gz --json $OUT/${run}_c2.json > $OUT/${run}_c2.txt 2>&1; e=$?
  echo "    [$run ${mode:-BALANCED}] exit $e: $(grep -E '^VERDICT' $OUT/${run}_c2.txt | tail -1)"
  [ $e -eq 0 ] || { b6=1; grep -E 'FAIL|MISMATCH|ERROR' $OUT/${run}_c2.txt | head -8 | sed 's/^/      | /'; }
done
echo "  C1 / C3 / C4 · the ring class on the pairs (t5_eval.py pair --ring; targets $RTGT; Sigma, the hybrid ring)"
for spec in "NQ60 BALANCED:S10P_NQ60:S10P_NQ60_s250:1013:NQ_1h" "NQ60 FAST:S10F_NQ60:S10F_NQ60_s250:1013:NQ_1h" \
            "ES5F BALANCED:S10P_ES5F:S10P_ES5F_s1000:1349:ES_5m" "ES5F BALANCED:S10P_ES5F:S10P_ES5F_s1009:1349:ES_5m" \
            "ES5F FAST:S10F_ES5F:S10F_ES5F_s1000:1349:ES_5m" "ES5F FAST:S10F_ES5F:S10F_ES5F_s1009:1349:ES_5m"; do
  IFS=: read -r label fr lr b dat <<< "$spec"
  js=$OUT/S10_ring_${lr}.json
  # the S10 line's target and seed-law classes ride along (C3 reads only the two ring targets): ETA50 takes the
  # verdict of "Target σ price [L1]", else of "Dist σ ATR [L2]" (R-68), else must be identical (reported at S10)
  $PY $P5/t5/t5_eval.py pair $OUT/$fr.json $OUT/$lr.json --data $DATA/$dat.csv.gz --targets "$C_MSS" --seed "$C_SEED" --within $C_2H \
    --ring "$RING" --ring-from $b --json $js > ${js%.json}.txt 2>&1; e=$?
  [ $e -le 1 ] || { echo "    [$label $lr] t5_eval error (exit $e): $(tail -2 ${js%.json}.txt)"; b6=1; continue; }
  $PY - "$js" "$label" "$OUT/$fr.json" "$OUT/$lr.json" <<'PYEOF' || b6=1
import json, sys
r = json.load(open(sys.argv[1])); label = sys.argv[2]; g = r["ring"]
# ETA50 (R-63, R-94, R-99; reported at S10) and first touch (R-19, R-98: the last bar only; reported)
FP, LP = json.load(open(sys.argv[3]))["plots"], json.load(open(sys.argv[4]))["plots"]
s, n, E = r["skip"], r["n_later"], "PARITY S10 eta50 [K3·L4]"
def code(x, up):
    return None if x is None else (int(round(x)) // 1000 if up else int(round(x)) % 1000)
eta, ft = [], []
for up, tg, dist in ((True, "Target ▲ price [L1]", "Dist ▲ ATR [L2]"), (False, "Target ▼ price [L1]", "Dist ▼ ATR [L2]")):
    pt, pd = r["plots"][tg], r["plots"][dist]
    tbad, dbad = set(pt["bad_bars"]), set(pd["bad_bars"])
    c = {"via target, attributed": 0, "via target, unattributed": 0, "via Dist, attributed": 0, "via Dist, unattributed": 0, "identity breach": 0}
    breach = []
    for j in range(n):
        if code(FP[E][s + j], up) == code(LP[E][j], up):
            continue
        if j in tbad:
            c["via target, " + ("attributed" if str(j) in pt["causes"] else "unattributed")] += 1
        elif j in dbad:
            c["via Dist, " + ("attributed" if str(j) in pd["causes"] else "unattributed")] += 1
        else:
            c["identity breach"] += 1
            breach.append(j)
    eta.append(f"{'▲' if up else '▼'} {sum(c.values())} differ: " + ", ".join(f"{k} {v}" for k, v in c.items() if v) + (f" (breach bars {breach[:5]})" if breach else ""))
    jl = n - 1
    ft.append(all(jl not in set(p["bad_bars"]) or str(jl) in p["causes"] for p in (pt, pd)))
nq = label.startswith("NQ60")
c1 = {w: {d: x["mismatch"] for d, x in v.items()} for w, v in g["C1"].items()}
c4 = {d: x["mismatch"] for d, x in g["C4"].items()}
ds = g["ds"]; up, dn = list(ds)
bad = list(g["failed"])
if any(ds[d]["nonna_post"] == 0 for d in ds): bad.append("vacuous: a DS plot is na on every later bar >= b")
if nq and (any(g["sigma"].values()) or any(ds[d]["diff_post"] for d in ds)):
    bad.append(f"NQ 1h (NONE) needs Sigma empty and no DS difference >= b (Sigma {g['sigma']})")
print(f"    [{label} skip {g['skip']}, b {g['b']}] {'PASS' if g['pass'] else 'FAIL'} (failed {g['failed']}); C1 {c1}; C3 {g['C3']}; C4 {c4}")
print(f"      Sigma per side {list(g['sigma'].values())} (last Sigma slot {g['sigma_last']}); unattributed target slots {list(g['unatt_target_slots'].values())};"
      f" DS ▲ / ▼ differ at j >= b on {ds[up]['diff_post']} / {ds[dn]['diff_post']} of {g['compared']} bars, attributed {ds[up]['attributed']} / {ds[dn]['attributed']}"
      f" ({ds[up]['share_pct']} % / {ds[dn]['share_pct']} %), last attributed bar {g['last_attributed']}; unattributed DS bars {g['unattributed_ds_bars']}")
print(f"      reported: DS ▲ / ▼ differ before b on {ds[up]['diff_pre']} / {ds[dn]['diff_pre']} bars (last {ds[up]['last_pre']} / {ds[dn]['last_pre']});"
      f" non-na DS bars >= b {ds[up]['nonna_post']} / {ds[dn]['nonna_post']}; raw / tv9 split bars (R-101 sentinel, 0 required) {g['tv9_split_bars']}"
      + (f" :: {'; '.join(bad)}" if bad else ""))
la, ls = g["last_attributed"], g["sigma_last"]
if la is not None:
    print(f"      last attributed bar {la} <= last Sigma slot {ls} + 499 = {ls + 499}: {'yes' if la <= ls + 499 else 'NO'}")
print(f"      reported: ETA50 (\"PARITY S10 eta50\"; target, else Dist ATR, else identical) {'; '.join(eta)}")
print(f"      reported: first touch (last later bar {n - 1}; R-98) takes the verdicts of both targets and both distances there: {'PASS' if all(ft) else 'FAIL'}")
sys.exit(1 if bad or not g["pass"] else 0)
PYEOF
done
echo "  B6c · the DS control stage (R-94 item 3; PC-DS1 ... PC-DS6 on S10's anchors; BALANCED with the probe)"
DSD=${S10_DS_DIR:-$OUT/S10_ds}; mkdir -p $DSD/runs
b6c=0
$PY $P5/t5/mk_controls.py --base $PINE --out $DSD --controls PC-DS1,PC-DS2,PC-DS3,PC-DS4,PC-DS5,PC-DS6 > $DSD/build.txt 2>&1 || { b6c=1; cat $DSD/build.txt; }
echo "    $(cat $DSD/build.txt)"
# the unmodified copy's runs are the B6 BALANCED runs (byte-identical script, same arguments): copied, then checked
# by run_if_stale like every other control-stage run
for x in NQ60:0 NQ60:250 ES5F:0 ES5F:1000 ES5F:1009; do d=${x%%:*}; s=${x##*:}; sf=$([ $s -gt 0 ] && echo "_s$s")
  cmp -s $OUT/S10P_$d$sf.json $DSD/runs/unmod_${d}_s$s.json || { cp -p $OUT/S10P_$d$sf.json $DSD/runs/unmod_${d}_s$s.json; cp -p $OUT/S10P_$d$sf.args $DSD/runs/unmod_${d}_s$s.args; }; done
dsruns=(); pids=()
for v in $([ $b6c -eq 0 ] && $PY -c "import json,sys; print(' '.join(sorted(json.load(open(sys.argv[1]))['variants'])))" $DSD/manifest.json); do
  for d in $($PY -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['variants'][sys.argv[2]]['datasets']))" $DSD/manifest.json $v); do
    if [ $d = NQ60 ]; then A=("${NQ[@]}"); SK="0 250"; else A=("${ESF[@]}"); SK="0 1000 1009"; fi
    for s in $SK; do SA=(); [ $s -gt 0 ] && SA=(--skip $s); dsruns+=("${v}_${d}_s$s")
      run_if_stale $DSD/runs/${v}_${d}_s$s.json $DSD/$v.pine "${A[@]}" "${SA[@]}" --append $PROBE & pids+=($!)
      if [ ${#pids[@]} -ge ${S10_DS_JOBS:-2} ]; then wait ${pids[0]} || b6c=1; pids=("${pids[@]:1}"); fi
    done
  done
done
for p in "${pids[@]}"; do wait $p || b6c=1; done
if [ $b6c -eq 0 ]; then
  node -e '
const dir = process.argv[1]; let ok = true, n = 0;
for (const t of process.argv.slice(2)) { const j = require(`${dir}/${t}.json`), m = j.meta; n++;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [], w = (j.warnings || []).reduce((s, x) => s + x.count, 0);
  if (mt.length || ut.length || w) { ok = false; console.log(`    [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}, runtime warnings ${w}`); } }
console.log(`    ${n} control-stage runs: ${ok ? "0 missing timeframes, 0 unknown tickers, 0 runtime warnings" : "FAIL"}`); process.exit(ok ? 0 : 1);' "$(pwd)/$DSD/runs" "${dsruns[@]}" || b6c=1
  $PY $P5/t5/t5_eval.py dscontrols --manifest $DSD/manifest.json --runs $DSD/runs --data NQ60=$DATA/NQ_1h.csv.gz,ES5F=$DATA/ES_5m.csv.gz \
    --plan "NQ60:1013:250;ES5F:1349:1000,1009" --ring "$RING" --targets "$RTGT" --within $C_2H --json $OUT/S10_dsctl.json > $OUT/S10_dsctl.txt 2>&1; e=$?
  sed 's/^/    /' $OUT/S10_dsctl.txt
  [ $e -eq 0 ] || b6c=1
else
  echo "    a control-stage build or run failed"
fi
[ $b6c -eq 0 ] && echo "  B6c: PASS (every DS control FAILS by its named clause; the unmodified copy PASSES every pair)" || { echo "  B6c: FAIL / BLOCKED"; b6=1; }
[ $b6 -eq 0 ] && echo "B6: PASS" || { echo "B6: FAIL"; rc=1; }

echo "B7 · start-dependent registry keys (item 36, reported): same (src, kind, state, price), different key, by tag"
$PY - "$OUT" "$DATA" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.join("apex", "APEX_TESTS", "phase5", "t5"))
import t5_eval as E
out, data = sys.argv[1], sys.argv[2]
for full, later, dat in (("S10P_NQ60", "S10P_NQ60_s250", "NQ_1h.csv.gz"), ("S10P_ES5F", "S10P_ES5F_s1000", "ES_5m.csv.gz")):
    ch = E.Chart.load(f"{data}/{dat}")
    F, L = E.Run(json.load(open(f"{out}/{full}.json")), ch, "full"), E.Run(json.load(open(f"{out}/{later}.json")), ch, "later")
    s = L.i0 - F.i0
    keyd, tchg, src = {}, 0, {}
    tsel = {"Tu": "Target ▲ price [L1]", "Td": "Target ▼ price [L1]"}
    for j in range(L.n):
        for tg in E.R93_TAGS:
            a, b = F.inp(tg, s + j), L.inp(tg, j)
            if a is None or b is None or a["q"] != b["q"] or a["hid"] == b["hid"]:
                continue
            keyd[tg] = keyd.get(tg, 0) + 1
            src[a["src"]] = src.get(a["src"], 0) + 1
            if tg in tsel and not E.same(F.P[tsel[tg]][s + j], L.P[tsel[tg]][j]):
                tchg += 1
    kap = sum(1 for j in range(L.n) for sd in ("Up", "Dn") if F.P[f"t5 ch{sd}"][s + j] != L.P[f"t5 ch{sd}"][j])
    print(f"  [{full} vs skip {s}] bars with an input of the same identity under another key, by tag: {keyd or 'none'}; by src {src or '-'};"
          f" of those, target price differs on {tchg} (the key changes no T price); challenger counts ch differ on {kap} side-bars")
print("B7: REPORTED")
PYEOF

echo "B8 · regression against S9 (same data): the 11 PARITY S9 plots S10 keeps and Vol percentile equal on every bar"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of ["NQ60", "ES5", "BTC60"]) { const a = require(`${dir}/S10_${t}.json`), b = require(`${dir}/S9_${t}.json`);
  if (JSON.stringify(a.times) !== JSON.stringify(b.times)) { console.log(`  [${t}] bar times differ`); ok = false; continue; }
  const T = Object.keys(b.plots).filter((k) => (k.startsWith("PARITY S9 ") && !k.startsWith("PARITY S9 auc")) || k === "Vol percentile [L2]"); const diff = [];
  for (const k of T) { if (!a.plots[k]) { diff.push(`${k} missing`); continue; } let m = 0; for (let i = 0; i < a.plots[k].length; i++) if (a.plots[k][i] !== b.plots[k][i]) m++; if (m) diff.push(`${k} ${m}`); }
  if (diff.length || T.length !== 12) ok = false;
  console.log(`  [${t}] ${a.times.length} bars, ${T.length} plots: ${diff.length ? "DIFFER " + diff.join(", ") : "identical to S9"}`); }
console.log(ok ? "B8: PASS" : "B8: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B9 · provider bookkeeping: missing timeframes, unknown tickers and runtime warnings (0 required)"
node -e '
const dir = process.argv[1]; let ok = true, n = 0;
for (const t of process.argv.slice(2)) { const j = require(`${dir}/${t}.json`), m = j.meta; n++;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [], w = (j.warnings || []).reduce((s, x) => s + x.count, 0); if (mt.length || ut.length || w) { ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}, runtime warnings ${w}`); } }
console.log(`  ${n} runs checked`); console.log(ok ? "B9: PASS" : "B9: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S10_NQ60 S10_ES5 S10_BTC60 S10P_ES5F S10P_ES5F_s1000 \
  S10P_NQ60 S10P_NQ60_s250 S10F_ES5F S10F_ES5F_s1000 S10F_NQ60 S10F_NQ60_s250 S10F_ES5 S10H_NQ60 S10H_ES5 \
  S10P_ES5F_s1009 S10F_ES5F_s1009 || rc=1

echo "B10 · PineTS ms/bar, S10 against S9 (reported, not gated)"
node -e '
const dir = process.argv[1];
for (const t of ["NQ60", "ES5", "BTC60"]) { const f = (s) => { try { const m = require(`${dir}/${s}_${t}.json`).meta; return `${(m.ms / m.bars).toFixed(2)} ms/bar (${m.bars} bars, ${m.ms} ms)`; } catch (e) { return "no run"; } };
  console.log(`  [${t}] S10 ${f("S10")}; S9 ${f("S9")}`); }' "$(pwd)/$OUT"
echo "B10: REPORTED"

echo "B11 · validator: 0 errors and no new error or warning against S9"
node $VP/validate.cjs --json $OUT/S10_val_s9.json --quiet $S9 > /dev/null
node $VP/validate.cjs --json $OUT/S10_val_s10.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S9: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S10: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S9 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S9 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B11: PASS" : "B11: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S10_val_s9.json" "$(pwd)/$OUT/S10_val_s10.json" || rc=1
exit $rc
