#!/usr/bin/env bash
# S11 behavioural acceptance (BUILD_PLAN S11 "M20 Forecast: cone, coverage, Expected Path"; ARCH §4.3 V1 / V2, §6.1,
# §6.3, §9.1-§9.3, §13.5-§13.6, §16.2-§16.4; §20.2 R-35-R-38, R-87, R-90, R-91; the carry-forward brief briefs/S11.md),
# run by step_gate.sh 11 from the repository root. S10 = snapshots/S10.pine. Every S11 run is made WITH --drawings
# (the cone polyline for poly-check; out/S11D_*.json, run_if_stale, behavioural/S9.sh's helper); the regression runs
# reuse the G4 runs of this gate (out/S11_NQ60.json, S11_ES5.json, S11_BTC60.json) and S10's (out/S10_*.json).
# The reference is ref/ref_s11_cone.py on the SAME ring inputs (--inputs-from-pinets, --terc-title "PARITY S9 terc
# [L2]"); HOLE is the reference's own template rule (no --hole-title: S3's HOLE plot was retired at S5; brief item 18
# option (b), R-38), so exact nHPack / coneCode parity is the evidence that the two template rules agree.
#   B1 static (comments stripped): the M20 constants (status enum, styles, n_eff thresholds, the two caps as one
#      constant block each, coverage, EM_FB_K = 0.42156, the path colour); H_NCOV; type QBuf (ring, sorted, head, cap,
#      mirrorOn) and the 24 rings of capacity H_WG; the interfaces (coneQ, coneStatus, nEffH, EM_H, M_Hg, covHat, fqs,
#      noneWait / n7Wait fields); the append skip reads holeCum, never gapBar (C1); EM_H's fallback uses EM_FB_K and
#      H_P0X has no reader (C4); FX_N = 33 with FC-03 (2), FC-04 (2), FC-05 (1), FC-06 (1); f_reachD / f_reachClass
#      absent; the 3 permanent plots, the 9 PARITY S11 plots (constant cGhost, data window, tagged), the 8 retired
#      PARITY S9 plots gone and vState / terc / qReg kept; two polyline.new calls in xloc.bar_index under the V1
#      trigger and the signature test; the path-end label's text and tooltip (ARCH §9.1); the bias table 2 x 9.
#   B2 (card) per-bar parity with ref_s11_cone.py (compare_pinets.py; exact on coneCode, nHPack, covPack; 1e-9
#      relative, floor 1, on the floats): NQ 1h (Auto H = 60) and at H = 20, ES 5m 8,000 (H = 60) and at H = 20,
#      BTC 1h 8,000 (H = 60; atr_round 10, ref_s11 §2.3 item 2), NQ 15m at H = 40.
#   B3 (card) E1 parity (e1-check: E1's U3 band code on the same ring contents vs the q10H / q50H / q90H plots, <= 1e-9
#      ATR): NQ 1h and ES 5m 8,000.
#   B4 (card) the cone polygon at the end of every run (poly-check: one closed polyline of 2(H + 1) points, 1e-9
#      relative) and the rebuild rule: a historical run builds each polyline once (0 deleted: rebuilds = signature
#      changes = 1), the path is 2 points (x0, C) -> (x0 + H, C), dotted, #8A8F98, width 2, x0 = the last engine bar;
#      the path-end label sits at (x0 + H, C) with the ARCH §9.1 text, its status line and tooltip.
#   B5 (card) coverage: the Pine's full-history coverage (the reference's coverage_full on the Pine's own status and
#      q10H / q90H plots) equals the reference's exactly on every run; NQ 1h at H = 20 within 3 pp of 0.80 (gated);
#      NQ 1h at H = 60 and NQL_1h at H = 60 reported with Wilson on n_eff.
#   B6 (card) caps (ref cap_check on the parity-exact coneCode): ES 5m and NQ 1h at H = 60 PROVISIONAL with the CME
#      text at every n_eff >= 10 and never NORMAL; ES 5m at H = 20 and BTC 1h at H = 60 reach NORMAL exactly at
#      n_eff >= 25; NQ 15m at H = 40 shows the 15m text (the 15m-30m cap wins over the CME cap). The marker half
#      ("Range needed = Full") is S14's (C3). Status timelines (NQ 1h H = 20, BTC 1h H = 60) reported.
#   B7 (card) A-19 offline (ref_s11 §1 route (a)): B3's e1-check recomputes every bar's k = H quantiles from scratch
#      on the Pine's ring contents, so 0 mismatches on >= 3,000 compared bars is the Pine mirror's A-19 parity (NQ 1h;
#      ES 5m 8,000, where the k = H rings wrap from bar 5,962); the reference's own mirror vs re-sort over its last
#      3,000 bars (--a19 3000) is checked alongside.
#   B8 (reported; S11 C7, the ruling request for S14) start-point behaviour of the ring plots: the reference's own
#      inputs on NQ 1h, the full file against skip 250: tail agreement over the last 1,000 bars per column.
#   B9 regression against S10 (same data): every plot S11 keeps equal on every bar, alerts equal (NQ 1h, ES 5m, BTC 1h).
#   B10 provider bookkeeping: 0 missing timeframes, 0 unknown tickers, 0 runtime warnings on every S11 run.
#   B11 PineTS ms/bar against S10's G4 runs on the same machine: gated at 2x (brief item 16: above it the ladder's rung 4
#      would be due, and it is not applied at S11).
#   B12 validator: 0 errors and no error or warning that S10 did not have.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S10=$P5/snapshots/S10.pine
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

echo "B1 · S11 static checks (comments stripped; ARCH §6.1, §6.3, §9, §13.5-§13.6, §16.2-§16.3; R-37, R-87, R-90)"
node -e '
const fs = require("fs");
const strip = (file) => fs.readFileSync(file, "utf8").split("\n").map((l) => {
  let o = "", q = null;
  for (let i = 0; i < l.length; i++) { const c = l[i];
    if (q) { o += c; if (c === "\\") { o += l[i + 1] || ""; i++; } else if (c === q) q = null; continue; }
    if (c === "\"" || c === "\x27") { q = c; o += c; continue; }
    if (c === "/" && l[i + 1] === "/") break; o += c; }
  return o; });
const s11 = strip(process.argv[1]), s10 = strip(process.argv[2]);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
const word = (id) => new RegExp("(^|[^A-Za-z0-9_.])" + id + "(?![A-Za-z0-9_])");
const has = (re) => s11.some((l) => re.test(l.trimEnd()));
// M20 constants (ARCH §6.3, §9.1-§9.3; R-37; R-87)
const K = { CS_NONE: "0", CS_U0: "1", CS_PROV: "2", CS_NORMAL: "3", CSTY_NONE: "0", CSTY_SOLID: "1", CSTY_DASH: "2", NEFF_NORM: "25", NEFF_PROV: "10",
  CAP_NONE: "0", CAP_15_30: "1", CAP_CME: "2", CAP1_SECLO: "900", CAP1_SECHI: "1800", CAP1_HGT: "20", CAP2_SECLO: "300", CAP2_SECHI: "3600", CAP2_HGE: "40",
  COV_TGT: "0.80", COV_WID: "0.10", COV_NEFF: "25.0", COV_Z: "1.959964", EM_FB_K: "0.42156", CONE_FILL: "90", FX_N: "33" };
for (const [k, v] of Object.entries(K)) if (!has(new RegExp("^const (?:int|float)\\s+" + k + "\\s*=\\s*" + v.replace(/\./g, "\\.") + "$"))) fail(`const ${k} = ${v} missing`);
for (const k of ["CAP1_ON", "CAP2_ON"]) if (!has(new RegExp("^const bool\\s+" + k + "\\s*=\\s*true$"))) fail(`const bool ${k} = true missing (one constant block per cap)`);
if (!has(/^const color\s+PATH_COL\s*=\s*#8A8F98$/)) fail("PATH_COL = #8A8F98 (ARCH §9.1)");
if (!has(/^int\s+H_NCOV\s+= math\.ceil\(25\.0 \* H \/ H_SP\)$/)) fail("H_NCOV = ceil(25·H/S) (rounded up, FI-2)");
// QBuf and the rings (ARCH §6.1, §9.2)
const ti = s11.findIndex((l) => /^type QBuf$/.test(l.trim()));
const qb = ti < 0 ? "" : s11.slice(ti + 1, ti + 7).join("\n");
if (ti < 0 || !/array<float>\s+ring\b/.test(qb) || !/array<float>\s+sorted\b/.test(qb) || !/int\s+head\b/.test(qb) || !/int\s+cap\b/.test(qb) || !/bool\s+mirrorOn\b/.test(qb)) fail("type QBuf (ring, sorted, head, cap, mirrorOn)");
if (!has(/^var array<QBuf>\s+coneR\s+= f_coneRings\(coneK, H, H_WG\)$/)) fail("coneR = f_coneRings(coneK, H, H_WG) (24 rings of capacity W_g)");
if (!has(/^var array<int>\s+coneK\s+= f_coneAnchors\(H\)$/)) fail("coneK = f_coneAnchors(H)");
if (!has(/mirrorOn = k == h\)/)) fail("mirrors only at k = H (A-19)");
// the append skip: HOLE only (C1), from close[k] / atr14[k] / terc[k]
const ap = s11.find((l) => /coneR\.get\(ai \* 3 \+ gS\)\.qPush/.test(l)) ? s11.slice(s11.findIndex((l) => /for \[ai, k\] in coneK/.test(l)), s11.findIndex((l) => /coneR\.get\(ai \* 3 \+ gS\)\.qPush/.test(l)) + 1).join("\n") : "";
if (!/atr14\[k\]/.test(ap) || !/close\[k\]/.test(ap) || !/terc\[k\]/.test(ap) || !/holeCum - holeCum\[k\] == 0/.test(ap) || /gapBar|integFlag/.test(ap)) fail("ring append: z from close[k] / atr14[k] / terc[k], skip on HOLE in (s, t] only (C1)");
// EM_H fallback (R-37, C4): EM_FB_K, H_P0X unread
if (!has(/m20\.emH\s+:= atr14 \* \(m20\.emModel \? EM_FB_K \* math\.sqrt\(H\) : m20\.mHg\)/)) fail("EM_H = A·(emModel ? 0.42156·sqrt(H) : M_Hg)");
if (s11.filter((l) => word("H_P0X").test(l)).length !== 1) fail("H_P0X must keep no reader (S11 C4)");
// interfaces (card, brief item 13)
const def = (id) => s11.findIndex((l) => { const t = l.trim();
  return new RegExp("^(?:var\\s+)?(?:[A-Za-z0-9_.]+(?:<[^>]*>)?\\s+)?" + id + "\\s*(?:=|\\()").test(t) || new RegExp("^method\\s+" + id + "\\b").test(t); });
const ifaces = ["coneQ", "coneStatus", "nEffH", "EM_H", "M_Hg", "covHat", "fqs", "emModel", "f_hazen", "f_medAbs", "f_kthAbs", "f_kth3", "f_hazen3", "f_coneFill", "f_coneCap", "f_coneTxt", "f_coneText", "f_wilsonZ", "qPush", "covAdd"];
for (const id of ifaces) if (def(id) < 0) fail(`interface ${id} not defined`);
for (const f of ["noneWait", "n7Wait", "rebuilds", "sigChg"]) if (!s11.some((l) => new RegExp("^\\s+int\\s+" + f + "\\s+=").test(l))) fail(`M20State field ${f} missing`);
if (!has(/^\s+f_mRemove\(this\.sorted, old\)$/) || !has(/^\s+f_mInsert\(this\.sorted, this\.ring\.get\(wi\)\)$/)) fail("the k = H mirror reuses f_mRemove / f_mInsert on the value as the ring stores it (brief item 23; the PineTS push / set rounding)");
// registry rows (brief item 20)
for (const [r, n] of [["FC-03", 2], ["FC-04", 2], ["FC-05", 1], ["FC-06", 1]]) if (s11.filter((l) => l.includes(`Feat.new("${r}"`)).length !== n) fail(`registry row ${r}: need ${n}`);
for (const id of ["f_reachD", "f_reachClass"]) if (s11.some((l) => word(id).test(l))) fail(`${id} present (removed at S1)`);
// plots (brief items 11, 17)
const pl = (f, t) => f.filter((l) => l.trim().startsWith("plot(") && l.includes("\"" + t));
for (const t of ["Range q10 at H [L2]\"", "Range q90 at H [L2]\"", "Range coverage [R]\""]) if (pl(s11, t).length !== 1) fail(`permanent plot ${t} missing`);
for (const t of ["pctDs", "pctRaw", "dsX", "slotN", "shockAge", "wV", "rvol", "thinFlag"]) if (pl(s11, "PARITY S9 " + t + " ").length || pl(s10, "PARITY S9 " + t + " ").length !== 1) fail(`PARITY S9 ${t}: retired at S11 (S10 had it)`);
for (const t of ["vState", "terc", "qReg"]) if (pl(s11, "PARITY S9 " + t + " ").length !== 1) fail(`PARITY S9 ${t} must be kept (brief item 17)`);
const p11 = s11.filter((l) => /^plot\(.*"PARITY S11 /.test(l.trim()));
const want11 = ["q10H [L2]", "q50H [L2]", "q90H [L2]", "coneCode [L2]", "nHPack [L2]", "covPack [L2]", "EM_H [L2]", "M_Hg [L2]", "fqs [K1·L4]"];
if (p11.length !== 9 || want11.some((t) => !p11.some((l) => l.includes(`"PARITY S11 ${t}", color = cGhost, display = display.data_window)`)))) fail(`PARITY S11 plots: ${p11.length} (need the 9 ref titles, colour cGhost, data window)`);
if (p11.some((l) => /e4Ran/.test(l))) fail("the PARITY S11 plots are not gated by e4Ran (the reference has no na pattern on skipped bars)");
// rendering (ARCH §4.3 V1 / V2, §9.1, §13.5; R-90)
const poly = s11.filter((l) => /polyline\.new\(/.test(l));
if (poly.length !== 2 || poly.some((l) => !/xloc = xloc\.bar_index/.test(l))) fail(`polyline.new: ${poly.length} calls (need 2, xloc.bar_index)`);
if (!poly.some((l) => /closed = false/.test(l) && /line_style = line\.style_dotted/.test(l) && /line_width = 2/.test(l) && /line_color = PATH_COL/.test(l))) fail("path polyline: dotted, PATH_COL, width 2, open");
if (!poly.some((l) => /closed = true/.test(l) && /fill_color = color\.new\(PATH_COL, CONE_FILL\)/.test(l))) fail("cone polyline: closed, filled at CONE_FILL in the path colour");
if (!has(/^\s+if sig != m20\.sig$/)) fail("polylines rebuilt only on a signature change (R-90)");
if (s11.filter((l) => /^if barstate\.islastconfirmedhistory or \(barstate\.islast and barstate\.isconfirmed\)$/.test(l.trim())).length < 3) fail("V1 trigger for the cone table and the polylines");
const lb = s11.find((l) => /pathLb := label\.new\(/.test(l)) || "";
if (!lb.includes("tooltip = \"Scenario, not a forecast · drift: none detected (E1, 0 of 99 tests) · colour = live qualified state, not a predicted direction [L4]\"")) fail("path-end label tooltip (ARCH §9.1)");
if (!has(/string pTx = "no-drift scenario · not a forecast"/)) fail("path-end label text (ARCH §9.1)");
if (!has(/label\.set_xy\(pathLb, f_x\(m20\.x0 \+ H\), m20\.cx\)/)) fail("path-end label moved with setters (V2)");
if (s11.some((l) => /label\.delete\(pathLb\)/.test(l))) fail("the path-end label is never deleted");
if (!has(/^var table dash = table\.new\(f_pos\(tablePosIn\), 2, 9,/)) fail("bias table 2 x 9 (the cone-cap row)");
if (!has(/^\s+if coneCap != CAP_NONE$/)) fail("the amber cone-cap row (brief item 21)");
console.log(`  ${Object.keys(K).length + 4} constants / H lines; ${ifaces.length} interfaces; ${p11.length} PARITY S11 plots; ${poly.length} polyline.new calls`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S10" || rc=1

NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower $DATA/BTC_15m.csv.gz@15)
N15=(--data $DATA/NQ_15m.csv.gz --tf 15 --symbol NQ)
echo "Runs (S11 = $PINE sha256 $(sha $PINE | cut -c1-16)…; all with --drawings)"
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S11D_NQ60.json $PINE "${NQ[@]}" --drawings & pids+=($!)
run_if_stale $OUT/S11D_ES5.json $PINE "${ES[@]}" --drawings & pids+=($!)
run_if_stale $OUT/S11D_BTC60.json $PINE "${BT[@]}" --drawings & pids+=($!)
wave
run_if_stale $OUT/S11D_NQ60_H20.json $PINE "${NQ[@]}" --inputs '{"Horizon": "20"}' --drawings & pids+=($!)
run_if_stale $OUT/S11D_ES5_H20.json $PINE "${ES[@]}" --inputs '{"Horizon": "20"}' --drawings & pids+=($!)
run_if_stale $OUT/S11D_NQ15_H40.json $PINE "${N15[@]}" --inputs '{"Horizon": "40"}' --drawings & pids+=($!)
wave
run_if_stale $OUT/S10_NQ60.json $S10 "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S10_ES5.json $S10 "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S10_BTC60.json $S10 "${BT[@]}" & pids+=($!)
wave
# the regression runs: this gate's own G4 runs (reused when fresh; made here when the script runs alone)
run_if_stale $OUT/S11_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S11_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S11_BTC60.json $PINE "${BT[@]}" & pids+=($!)
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B12 cannot be evaluated"; exit 1; }
# tag | data id (+ --bars) | reference --params | PineTS run
RUNS=('NQ60|NQ_1h||S11D_NQ60' 'NQ60_H20|NQ_1h|{"H": 20}|S11D_NQ60_H20' 'ES5|ES_5m --bars 8000||S11D_ES5'
      'ES5_H20|ES_5m --bars 8000|{"H": 20}|S11D_ES5_H20' 'BTC60|BTC_1h --bars 8000|{"atr_round": 10}|S11D_BTC60'
      'NQ15_H40|NQ_15m|{"H": 40}|S11D_NQ15_H40')

echo "B2 · per-bar parity with ref_s11_cone.py (exact: coneCode, nHPack, covPack; floats 1e-9 relative, floor 1)"
b2=0
for spec in "${RUNS[@]}"; do
  IFS="|" read -r tag did prm run <<< "$spec"
  read -r -a DA <<< "$did"
  PA=(); [ -n "$prm" ] && PA=(--params "$prm")
  $PY $R/ref_s11_cone.py --data "${DA[@]}" "${PA[@]}" --inputs-from-pinets $OUT/$run.json --terc-title "PARITY S9 terc [L2]" \
    --quiet --out $OUT/S11_ref_$tag.csv.gz > $OUT/S11_ref_$tag.txt 2>&1 || { echo "  [$tag] FAIL ref_s11_cone.py (see out/S11_ref_$tag.txt)"; b2=1; continue; }
  $PY $R/compare_pinets.py --pinets $OUT/$run.json --ref $OUT/S11_ref_$tag.csv.gz \
    --map "Range q10 at H [L2]=rangeQ10" --map "Range q90 at H [L2]=rangeQ90" --map "Range coverage [R]=covHat" \
    --map "PARITY S11 q10H [L2]=q10H" --map "PARITY S11 q50H [L2]=q50H" --map "PARITY S11 q90H [L2]=q90H" \
    --map "PARITY S11 coneCode [L2]=coneCode" --map "PARITY S11 nHPack [L2]=nHPack" \
    --map "PARITY S11 covPack [L2]=covPack" --map "PARITY S11 EM_H [L2]=EM_H" --map "PARITY S11 M_Hg [L2]=M_Hg" \
    --map "PARITY S11 fqs [K1·L4]=fqs" --exact coneCode,nHPack,covPack --report $OUT/S11_cmp_$tag.md > $OUT/S11_cmp_$tag.txt 2>&1; e=$?
  echo "  [$tag] exit $e: $(grep '^VERDICT' $OUT/S11_cmp_$tag.txt)"
  grep -E '^\s+\[(BAD|MIS|FAIL)' $OUT/S11_cmp_$tag.txt | head -5 | sed 's/^/    /'
  [ $e -eq 0 ] || b2=1
done
echo "B2: $([ $b2 -eq 0 ] && echo PASS || echo FAIL)"; [ $b2 -eq 0 ] || rc=1

echo "B3 · E1 parity (e1-check: E1's U3 band code on the same ring contents, <= 1e-9 ATR)"
b3=0
for spec in "NQ60|NQ_1h|S11D_NQ60" "ES5|ES_5m --bars 8000|S11D_ES5"; do
  IFS="|" read -r tag did run <<< "$spec"; read -r -a DA <<< "$did"
  $PY $R/ref_s11_cone.py e1-check --pinets $OUT/$run.json --data "${DA[@]}" --terc-title "PARITY S9 terc [L2]" --report $OUT/S11_e1_$tag.json > $OUT/S11_e1_$tag.txt 2>&1; e=$?
  echo "  [$tag] exit $e: $($PYB -I -c 'import json,sys; r=json.load(open(sys.argv[1])); print("pass", r["pass"], "H", r["H"], "W", r["W"], {k: (v["compared"], v["value_mismatches"], v["na_mismatches"], v["max_abs_diff"]) for k, v in r["columns"].items()})' $OUT/S11_e1_$tag.json 2>&1)"
  [ $e -eq 0 ] || b3=1
done
echo "B3: $([ $b3 -eq 0 ] && echo PASS || echo FAIL)"; [ $b3 -eq 0 ] || rc=1

echo "B4 · the cone polygon (poly-check), the path, the path-end label and the rebuild rule (R-90, R-91)"
b4=0
for spec in "${RUNS[@]}"; do
  IFS="|" read -r tag did prm run <<< "$spec"
  $PY $R/ref_s11_cone.py poly-check --pinets $OUT/$run.json --summary $OUT/S11_ref_$tag.summary.json > $OUT/S11_poly_$tag.txt 2>&1; e=$?
  $PYB -I - "$OUT/$run.json" "$OUT/S11_ref_$tag.summary.json" "$OUT/S11_poly_$tag.txt" "$e" "$tag" <<'PYEOF' || b4=1
import json, sys
run, summ = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
txt = open(sys.argv[3]).read(); e = int(sys.argv[4]); tag = sys.argv[5]
pc = json.loads(txt[txt.index("{"):]) if "{" in txt else {}
lbc = summ["last_bar_cone"]; H = int(lbc["H"]); last = len(run["times"]) - 1
pl = run["drawings"]["polylines"]; alive = [p for p in pl if not p.get("_deleted")]
paths = [p for p in alive if not p.get("closed")]
bad = []
if e != 0 or not pc.get("pass"): bad.append(f"poly-check exit {e} ({pc.get('why', '')})")
if len(pl) != len(alive): bad.append(f"{len(pl) - len(alive)} polylines deleted (a historical run builds once: rebuilds = signature changes = 1)")
want_alive = 2 if lbc.get("drawn") else 1
if len(alive) != want_alive: bad.append(f"{len(alive)} polylines alive (need {want_alive}: the path{' and the cone' if lbc.get('drawn') else ''})")
close = float(lbc["close"])
if len(paths) != 1: bad.append(f"{len(paths)} open polylines (need the path)")
else:
    p = paths[0]; pts = p["points"]
    if [(q["index"], q["price"]) for q in pts] != [(last, close), (last + H, close)]: bad.append(f"path points {pts} (need ({last}, C) -> ({last + H}, C))")
    if p.get("line_style") != "style_dotted" or p.get("line_width") != 2 or str(p.get("line_color", "")).upper() != "#8A8F98" or p.get("xloc") != "bi":
        bad.append(f"path style {p.get('line_style')} width {p.get('line_width')} colour {p.get('line_color')} xloc {p.get('xloc')}")
cones = [p for p in alive if p.get("closed")]
for c in cones:
    want_style = "style_solid" if lbc.get("status") == "NORMAL" else "style_dashed"
    if c.get("xloc") != "bi" or not str(c.get("fill_color", "")).upper().startswith("#8A8F98") or c.get("line_style") != want_style:
        bad.append(f"cone xloc {c.get('xloc')} fill {c.get('fill_color')} style {c.get('line_style')} (need {want_style}: solid only in NORMAL, R-87)")
labs = [l for l in run["drawings"]["labels"] if not l.get("_deleted") and str(l.get("text", "")).startswith("no-drift scenario · not a forecast")]
tip = "Scenario, not a forecast · drift: none detected (E1, 0 of 99 tests) · colour = live qualified state, not a predicted direction [L4]"
if len(labs) != 1: bad.append(f"{len(labs)} path-end labels (need 1)")
else:
    l = labs[0]
    if (l["x"], l["y"]) != (last + H, close): bad.append(f"path-end label at ({l['x']}, {l['y']}), need ({last + H}, {close})")
    if l.get("tooltip") != tip: bad.append("path-end label tooltip differs from ARCH §9.1")
line2 = labs[0]["text"].split("\n")[1] if labs and "\n" in labs[0]["text"] else ""
print(f"  [{tag}] status {lbc.get('status')}, cone drawn {lbc.get('drawn')}, poly-check {pc.get('points')} points max |diff| {pc.get('max_abs_diff')}; "
      f"{len(alive)} alive / {len(pl) - len(alive)} deleted; label line 2: {line2!r}" + (": " + "; ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
PYEOF
done
echo "B4: $([ $b4 -eq 0 ] && echo PASS || echo FAIL)"; [ $b4 -eq 0 ] || rc=1

echo "B5 · coverage: the Pine's full-history coverage = the reference's; NQ 1h H = 20 within 3 pp of 0.80 (gated)"
$PY $R/ref_s11_cone.py --data NQL_1h --tf 60 --symbol NQ --quiet --out $OUT/S11_ref_NQL60.csv.gz > $OUT/S11_ref_NQL60.txt 2>&1 || echo "  (NQL_1h reference run failed; see out/S11_ref_NQL60.txt)"
$PYB -I - "$R" "$OUT" "${RUNS[@]}" <<'PYEOF' || rc=1
import json, os, sys
import numpy as np
R, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, R)
import refcommon as rcm
import ref_s11_cone as s
ok = True
for spec in sys.argv[3:]:
    tag, did, prm, run = spec.split("|", 3)
    da = did.split()
    bars = int(da[2]) if len(da) > 2 else None
    df = rcm.load(da[0], bars=bars)
    r = json.load(open(os.path.join(OUT, run + ".json")))
    summ = json.load(open(os.path.join(OUT, f"S11_ref_{tag}.summary.json")))
    p = s._params(json.loads(prm) if prm else None)
    inp = s.build_inputs(df, int(summ["tf_min"]), summ["symbol"], p, terc=s._plot(r, "PARITY S9 terc [L2]"))
    code = s._plot(r, "PARITY S11 coneCode [L2]").astype(np.int64)
    st = (code % 10).astype(float); raw = (code // 10000).astype(float)
    q10, q90 = s._plot(r, "PARITY S11 q10H [L2]"), s._plot(r, "PARITY S11 q90H [L2]")
    tercile = np.isin(st, (s.NORMAL, s.PROVISIONAL))
    cols = {"coneStatus": st, "coneStatusRaw": raw, "terc": inp["terc"],
            "bandQ10H": np.where(tercile, q10, np.nan), "bandQ90H": np.where(tercile, q90, np.nan)}
    mine = s.coverage_full(inp, cols, int(summ["H"]))["all"]
    ref = summ["coverage_full"]["all"]
    same = mine.get("n") == ref.get("n") and mine.get("coverage") == ref.get("coverage") and mine.get("below") == ref.get("below") and mine.get("above") == ref.get("above")
    ok &= same
    w = ref.get("wilson_n_eff")
    print(f"  [{tag}] H {summ['H']}: Pine {mine.get('coverage')} n {mine.get('n')} | ref {ref.get('coverage')} n {ref.get('n')} below {ref.get('below')} above {ref.get('above')} "
          f"n_eff {ref.get('n_eff')} Wilson {w} -> {'equal' if same else 'DIFFER'}; stride sample {summ['coverage_stride'].get('coverage')} n {summ['coverage_stride'].get('n')}")
    if tag == "NQ60_H20":
        g = bool(ref.get("n")) and abs(ref["coverage"] - 0.80) <= 0.03
        ok &= g
        print(f"    NQ 1h H = 20 within 3 pp of 0.80: {g} (gated)")
try:
    q = json.load(open(os.path.join(OUT, "S11_ref_NQL60.summary.json")))["coverage_full"]["all"]
    print(f"  [NQL60] reference only, H 60 (reported): {q.get('coverage')} n {q.get('n')} n_eff {q.get('n_eff')} Wilson {q.get('wilson_n_eff')}")
except Exception as e:
    print(f"  [NQL60] not available: {e}")
print("B5: PASS" if ok else "B5: FAIL"); sys.exit(0 if ok else 1)
PYEOF

echo "B6 · caps and status timelines (ref cap_check on the parity-exact coneCode; the marker half is S14's, C3)"
$PYB -I - "$OUT" <<'PYEOF' || rc=1
import json, os, sys
OUT = sys.argv[1]; ok = True
want = {"NQ60": ("CME 5m-1h at H >= 40", 3), "ES5": ("CME 5m-1h at H >= 40", 3), "ES5_H20": ("none", 0), "BTC60": ("none", 0),
        "NQ15_H40": ("15m-30m beyond H = 20", 2), "NQ60_H20": ("none", 0)}
for tag, (capn, txt) in want.items():
    s = json.load(open(os.path.join(OUT, f"S11_ref_{tag}.summary.json")))
    cc = s["cap_check"]; c = s["cap"]
    good = cc["pass"] and c["name"] == capn
    if tag in ("ES5_H20", "BTC60"): good &= cc.get("first_normal_bar") is not None
    ok &= good
    extra = f"PROVISIONAL with text {c['text']!r} on all {cc['bars_neff_ge_10']} bars with n_eff >= 10, NORMAL bars {cc['normal_bars']}, violations {cc.get('violations')}" if c["code"] else \
            f"first NORMAL bar {cc.get('first_normal_bar')} = first n_eff >= 25 bar {cc.get('first_neff_ge_25_bar')}, NORMAL below 25: {cc.get('normal_below_25')}"
    print(f"  [{tag}] H {s['H']} cap {c['name']!r}: {extra} -> {'PASS' if good else 'FAIL'}")
for tag in ("NQ60_H20", "BTC60", "NQ60"):
    t = json.load(open(os.path.join(OUT, f"S11_ref_{tag}.summary.json")))["status_timeline"]
    print(f"  [{tag}] timeline (reported): first U0 / PROVISIONAL / NORMAL {t['first_bar']['U0']} / {t['first_bar']['PROVISIONAL']} / {t['first_bar']['NORMAL']}"
          f" (n_eff class {t['first_bar_raw']['U0']} / {t['first_bar_raw']['PROVISIONAL']} / {t['first_bar_raw']['NORMAL']}; ARCH §9.2 predicted {t['predicted_bar']}), {t['n_transitions']} transitions")
print("B6: PASS" if ok else "B6: FAIL"); sys.exit(0 if ok else 1)
PYEOF

echo "B7 · A-19 (ref_s11 §1 route (a)): the Pine's k = H quantiles equal a full re-sort on every bar of >= 3,000 consecutive bars"
b7=0
for spec in "NQ60|NQ_1h" "ES5|ES_5m --bars 8000"; do
  IFS="|" read -r tag did <<< "$spec"; read -r -a DA <<< "$did"
  $PY $R/ref_s11_cone.py --data "${DA[@]}" --a19 3000 --quiet --out $OUT/S11_ref_a19_$tag.csv.gz > $OUT/S11_a19_$tag.txt 2>&1 || { echo "  [$tag] FAIL ref run"; b7=1; continue; }
  $PYB -I - "$OUT/S11_ref_a19_$tag.summary.json" "$OUT/S11_e1_$tag.json" "$tag" <<'PYEOF' || b7=1
import json, sys
a = json.load(open(sys.argv[1]))["a19"]; e = json.load(open(sys.argv[2])); tag = sys.argv[3]
# route (a): e1-check recomputes every bar's quantiles from scratch (np.quantile, Hazen) on the Pine's ring contents;
# 0 mismatches on >= 3,000 compared bars is the A-19 parity of the Pine's incremental mirror (B3 wrote the report)
cols = e["columns"].values()
pine_ok = e["pass"] and all(c["compared"] >= 3000 and c["value_mismatches"] == 0 and c["na_mismatches"] == 0 for c in cols)
ref_ok = a["bars"] == 3000 and a["mismatches"] == 0 and a["mirror_equals_sorted_ring"] and a["compared"] > 0
print(f"  [{tag}] Pine mirror vs re-sort (e1-check): {min(c['compared'] for c in cols)} bars compared per quantile, "
      f"{sum(c['value_mismatches'] + c['na_mismatches'] for c in cols)} mismatches; reference mirror vs re-sort: "
      f"{a['bars']} bars, {a['compared']} quantiles, {a['mismatches']} mismatches, mirror == sorted ring {a['mirror_equals_sorted_ring']}")
sys.exit(0 if pine_ok and ref_ok else 1)
PYEOF
done
echo "B7: $([ $b7 -eq 0 ] && echo PASS || echo FAIL)"; [ $b7 -eq 0 ] || rc=1

echo "B8 · start-point behaviour of the M20 columns (reported; S11 C7: the ruling request for the S14 milestone)"
$PY $R/ref_s11_cone.py --data NQ_1h --quiet --out $OUT/S11_ref_sp_NQ60.csv.gz > /dev/null 2>&1
$PY $R/ref_s11_cone.py --data NQ_1h --skip 250 --quiet --out $OUT/S11_ref_sp_NQ60_s250.csv.gz > /dev/null 2>&1
$PYB -I - "$OUT" <<'PYEOF'
import os, sys
import numpy as np, pandas as pd
OUT = sys.argv[1]
try:
    a = pd.read_csv(os.path.join(OUT, "S11_ref_sp_NQ60.csv.gz")); b = pd.read_csv(os.path.join(OUT, "S11_ref_sp_NQ60_s250.csv.gz"))
except Exception as e:
    print(f"  not available: {e}"); sys.exit(0)
m = a.merge(b, on="time", suffixes=("_f", "_l")); tail = m.tail(1000)
for c in ("rangeQ10", "rangeQ90", "covHat", "q10H", "q50H", "q90H", "M_Hg", "EM_H", "coneCode", "nHPack", "covPack", "fqs"):
    x, y = tail[c + "_f"].to_numpy(float), tail[c + "_l"].to_numpy(float)
    eq = (np.isnan(x) & np.isnan(y)) | (np.abs(x - y) <= 1e-9 * np.maximum(1.0, np.abs(x)))
    allx, ally = m[c + "_f"].to_numpy(float), m[c + "_l"].to_numpy(float)
    alleq = (np.isnan(allx) & np.isnan(ally)) | (np.abs(allx - ally) <= 1e-9 * np.maximum(1.0, np.abs(allx)))
    print(f"  {c:9s} tail agreement (last 1,000 bars, skip 250 vs full) {eq.mean():.3f}; bars differing overall {int((~alleq).sum())} of {len(m)}")
print("B8: REPORTED")
PYEOF

echo "B9 · regression against S10 (same data): every plot S11 keeps equal on every bar; alerts equal"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of ["NQ60", "ES5", "BTC60"]) { const a = require(`${dir}/S11_${t}.json`), b = require(`${dir}/S10_${t}.json`);
  if (JSON.stringify(a.times) !== JSON.stringify(b.times)) { console.log(`  [${t}] bar times differ`); ok = false; continue; }
  const T = Object.keys(b.plots).filter((k) => k in a.plots), gone = Object.keys(b.plots).filter((k) => !(k in a.plots)); const diff = [];
  for (const k of T) { let m = 0; for (let i = 0; i < b.plots[k].length; i++) if (a.plots[k][i] !== b.plots[k][i]) m++; if (m) diff.push(`${k} ${m}`); }
  const al = JSON.stringify(a.alerts) === JSON.stringify(b.alerts);
  if (diff.length || !al || T.length !== 33 || gone.length !== 8) ok = false;
  console.log(`  [${t}] ${a.times.length} bars, ${T.length} kept plots ${diff.length ? "DIFFER " + diff.join(", ") : "identical to S10"}; alerts ${al ? "identical" : "DIFFER"}; ${gone.length} retired`); }
console.log(ok ? "B9: PASS" : "B9: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B10 · provider bookkeeping: missing timeframes, unknown tickers and runtime warnings (0 required)"
node -e '
const dir = process.argv[1]; let ok = true, n = 0;
for (const t of process.argv.slice(2)) { const j = require(`${dir}/${t}.json`), m = j.meta; n++;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || [], w = (j.warnings || []).reduce((s, x) => s + x.count, 0); if (mt.length || ut.length || w) { ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}, runtime warnings ${w}`); } }
console.log(`  ${n} runs checked`); console.log(ok ? "B10: PASS" : "B10: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S11D_NQ60 S11D_ES5 S11D_BTC60 S11D_NQ60_H20 \
  S11D_ES5_H20 S11D_NQ15_H40 S11_NQ60 S11_ES5 S11_BTC60 || rc=1

echo "B11 · PineTS ms/bar, S11 against S10's G4 runs (gated at 2x: brief item 16)"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of ["NQ60", "ES5", "BTC60"]) { const f = (s) => { const m = require(`${dir}/${s}_${t}.json`).meta; return m.ms / m.bars; };
  const a = f("S11"), b = f("S10"); const g = a <= 2 * b; ok = ok && g;
  console.log(`  [${t}] S11 ${a.toFixed(2)} ms/bar; S10 ${b.toFixed(2)} ms/bar; ratio ${(a / b).toFixed(2)} (limit 2.00) ${g ? "ok" : "OVER"}`); }
console.log(ok ? "B11: PASS" : "B11: FAIL (rung 4, 6 anchors, would be due)"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B12 · validator: 0 errors and no new error or warning against S10"
node $VP/validate.cjs --json $OUT/S11_val_s10.json --quiet $S10 > /dev/null
node $VP/validate.cjs --json $OUT/S11_val_s11.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S10: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S11: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S10 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S10 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B12: PASS" : "B12: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S11_val_s10.json" "$(pwd)/$OUT/S11_val_s11.json" || rc=1

echo "S11 behavioural: $([ $rc -eq 0 ] && echo PASS || echo FAIL)"
exit $rc
