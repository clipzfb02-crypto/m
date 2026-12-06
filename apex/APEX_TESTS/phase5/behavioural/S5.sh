#!/usr/bin/env bash
# S5 behavioural acceptance (BUILD_PLAN S5 "M03 Market Structure, M08 Trend, M18 Directional"; ARCH §3.1 rows 03/08/18,
# §4.1, §4.2 E4/E8/E11, §17.4; MATH F-08, F-09, F-21, F-27), run by step_gate.sh 5 from the repository root.
# S4 = snapshots/S4.pine. The G4 runs (out/S5_NQ60.json, S5_ES5.json, S5_BTC60.json) are reused; the reference is
# ref/ref_s5_structure.py (usage card ref/ref_s5_structure.md).
#   B1 static (comments stripped, strings masked): the S4 identifiers S5 replaces (pivLen, ph, pl, hhR, llR) are gone
#      and each existed in S4; no ta.pivothigh / ta.pivotlow (S4 had them); the p = 3 / p = 5 pivots in MATH F-08's
#      form at global scope and in f_structure; the S5 constants (§01) hold the card's values; the ER mask; the order
#      inside stepE4 (both tests before both registrations: visibility "prev"); E4 runs after E0 and before step 1,
#      E8 and E11 run in §13; stepE4 / stepE8 / stepE11 read no history; f_structure still returns 12 [1]-shifted
#      outputs; the card's interfaces exist; the consumer check (card): sStr, trState and A_c (f_Ac, s18.ac) and
#      their sources (s03s.b, s08.trS, s18.nEff) are read only by the interface definitions and the PARITY plots.
#   B2 (card) parity with ref_s5_structure.py, exact on every bar (warm-up 0): the 12 gated columns, the box edges and
#      the reason codes fb / mss / eq (decoded from "PARITY S5 rc") on NQ 1h (all), ES 5m (first 8,000 = G4, and every
#      bar in one run), BTC 1h (first 8,000); the reference's tie counts are reported.
#   B3 (card) the reference against E7 (e7check on NQ 1h and ES 5m): every only_e7 / only_ref / *mismatch* count 0.
#   B4 (card "Fix in f_structure") f_structure at p = 3: probes/s5_fstruct.py builds a probe from this file's own text
#      and checks its 12 [1]-shifted outputs against ref_s5_structure.py --params {"swing_p": 3, "engine": "all"} on
#      NQ 1h, ES 5m (first 8,000) and BTC 1h (first 8,000).
#   B5 (card M18) A_c and n_eff against the S4 row plots: on every engine bar (the reference's dataOK) A_c = the mean
#      of the valid rows, n_eff = (Σq)² / Σ q_j q_k ρ_jk with the rung's priors, both na when no row is valid; held on
#      the other bars, to 1e-9 · max(1, |x|) (ref/README.md: PineTS 0.13.1 rounds stored values and function returns to
#      10 decimals, so f_Ac(1) = 2/3 reads 0.6666666667). Runs: the three G4 runs (Day Trading), Scalping and Custom on
#      ES 5m (first 4,000 bars).
#   B6 regression: "PARITY S2 DOL Price" equals "DOL Price" on every bar (gated); DOL Price against S4 (reported).
#   B7 provider bookkeeping: 0 missing timeframes and 0 unknown tickers on every run.
#   B8 (reported) PineTS ms/bar of S5 against S4's G4 runs.
#   B9 validator: 0 errors and no error or warning that S4 did not have.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; S4=$P5/snapshots/S4.pine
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

echo "B1 · S5 static checks (comments stripped, strings masked; ARCH §4.1, §4.2, §17.4; ref_s5_structure.md §2.5)"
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
const s5 = strip(process.argv[1], true), s4 = strip(process.argv[2], true), s5s = strip(process.argv[1], false);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
let sec = -1; const secOf = raw.map((l) => { const m = /^\/\/[^A-Za-z0-9]*§(\d\d)/.exec(l); if (m) sec = +m[1]; return sec; });
const secs = [...new Set(secOf.filter((s) => s >= 0))];
for (const s of [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17]) if (!secs.includes(s)) fail(`section marker §${String(s).padStart(2, "0")} missing`);
if (secs.includes(9)) fail("§09 exists already (S6 builds it)");
// identifiers S5 replaces: v2 pivLen, the ta.pivothigh chart pivots and their prominence windows
const gone = ["pivLen", "ph", "pl", "hhR", "llR"];
for (const id of gone) { const h = find(s5, id); if (h.length) fail(`${id} left in code (lines ${h.join(",")})`);
  if (!find(s4, id).length) fail(`${id} was not in S4 code (vacuous entry)`); }
const code = s5.join("\n");
for (const f of ["ta.pivothigh", "ta.pivotlow"]) { if (code.includes(f + "(")) fail(`${f} in code (MATH F-08 form only; C-23)`);
  if (!s4.join("\n").includes(f + "(")) fail(`S4 had no ${f} (vacuous check)`); }
const has = (re, what) => { const n = s5s.filter((l) => re.test(l.trim())).length; if (n !== 1) fail(`${what}: ${n} lines (need 1)`); };
// F-08 pivots at global scope (§10) and in f_structure
for (const [p, P] of [["3", "IN_P"], ["5", "SW_P"]]) {
  has(new RegExp(`^float hh${p}\\s+= ta\\.highest\\(high, ${P}\\)$`), `hh${p}`);
  has(new RegExp(`^float ll${p}\\s+= ta\\.lowest\\(low, ${P}\\)$`), `ll${p}`);
  has(new RegExp(`^float pvH${p} = high\\[${P}\\] > hh${p}\\[${P} \\+ 1\\] and high\\[${P}\\] >= hh${p} \\? high\\[${P}\\] : na$`), `pvH${p} (F-08 high, leftmost wins)`);
  has(new RegExp(`^float pvL${p} = low\\[${P}\\] < ll${p}\\[${P} \\+ 1\\] and low\\[${P}\\] <= ll${p} \\? low\\[${P}\\] : na$`), `pvL${p} (F-08 low, leftmost wins)`); }
for (const id of ["hh3", "ll3", "hh5", "ll5", "pvH3", "pvL3", "pvH5", "pvL5", "lo6", "hi6", "nr7", "erPct"]) {
  const d = s5s.findIndex((l) => new RegExp("^(?:float|bool|int)\\s+" + id + "\\s*=").test(l)); if (d < 0 || secOf[d] !== 10) fail(`${id} is not declared at global scope in §10`); }
has(/^bool  pvH = high\[len\] > hhP\[len \+ 1\] and high\[len\] >= hhP$/, "f_structure pivot high (F-08)");
has(/^bool  pvL = low\[len\] < llP\[len \+ 1\] and low\[len\] <= llP$/, "f_structure pivot low (F-08)");
has(/^float erPct  = na\(er20\[ER_PCTN\]\) \? na : erPctR$/, "the ER percentile mask (docs na rule)");
has(/^float erPctR = ta\.percentrank\(er20, ER_PCTN\)$/, "erPctR");
has(/^float er20   = na\(erNum\) or na\(erDen\) \? na : erDen > 0 \? erNum \/ erDen : 0\.0$/, "ER20 (0 when the denominator is 0)");
has(/^bool  nr7   = rngHL <= ta\.lowest\(rngHL, 6\)\[1\]$/, "NR7");
// constants (card values; §01)
const K = { IN_P: "3", SW_P: "5", FB_BARS: "5", MSS_BARS: "8", EQ_ATR: "0.10", BOX_LB: "10", BOX_NR: "7", BOX_LIFE: "100",
  ER_LEN: "20", ER_PCTN: "500", TR_IN: "70.0", TR_OUT: "60.0", RG_IN: "30.0", RG_OUT: "40.0", TR_DWELL: "5",
  RHO_HS_D: "0.22", RHO_SE_D: "0.31", RHO_HE_D: "0.06", RHO_HS_S: "0.25", RHO_SE_S: "0.36", RHO_HE_S: "0.08", HTF_P: "3" };
for (const [k, v] of Object.entries(K)) { const d = s5s.findIndex((l) => new RegExp("^const (?:int|float)\\s+" + k + "\\s*=\\s*" + v.replace(".", "\\.") + "\\s*$").test(l.trimEnd()));
  if (d < 0) fail(`const ${k} = ${v} missing`); else if (secOf[d] !== 1) fail(`const ${k} not in §01`); }
// function / method bodies
const body = (head) => { const i = s5s.findIndex((l) => l.startsWith(head)); if (i < 0) return null;
  const b = []; for (let j = i + 1; j < s5s.length && (/^\s/.test(s5s[j]) || s5s[j].trim() === ""); j++) if (s5s[j].trim()) b.push([j, s5s[j].trim()]); return b; };
const e4 = body("method stepE4(M03State this"), e8 = body("method stepE8(M08State this"), e11 = body("method stepE11(M18State this");
if (!e4 || !e8 || !e11) fail("stepE4 / stepE8 / stepE11 missing");
else {
  const at = (b, re) => { const x = b.find(([, l]) => re.test(l)); return x ? x[0] : -1; };
  const tI = at(e4, /^int bI = mi\.testI\(\)$/), tS = at(e4, /^ms\.testS\(\)$/), rI = at(e4, /^mi\.regI\(x3H, x3L\)$/),
    rS = at(e4, /^ms\.regS\(x5H, bar_index - SW_P, x5L, bar_index - SW_P, lo, hi\)$/), ps = at(e4, /^this\.unH\.push\(x5H\)$/);
  if ([tI, tS, rI, rS, ps].some((x) => x < 0)) fail(`stepE4: a test / registration line is missing (${[tI, tS, rI, rS, ps]})`);
  else if (!(tI < tS && tS < rI && rI < rS && rS < ps)) fail("stepE4: registrations must follow both tests (visibility prev)");
  for (const [nm, b] of [["stepE4", e4], ["stepE8", e8], ["stepE11", e11]]) { const h = b.filter(([, l]) => /[A-Za-z0-9_)\]]\s*\[/.test(l) && !/array<|\[\s*$/.test(l));
    if (h.length) fail(`${nm} reads history (lines ${h.map(([j]) => j + 1).join(",")})`); }
  if (!e4.some(([, l]) => /^if this\.unH\.size\(\) > UNSW_CAP$/.test(l)) || !e4.some(([, l]) => /^if this\.unL\.size\(\) > UNSW_CAP$/.test(l))) fail("stepE4: the MSS raid pools are not trimmed at UNSW_CAP"); }
const fsb = body("f_structure(int len) =>");
if (!fsb) fail("f_structure missing"); else {
  const last = fsb[fsb.length - 1][1], m = /^\[(.*)\]$/.exec(last), outs = m ? m[1].split(",").map((x) => x.trim()) : [];
  if (outs.length !== 12 || outs.some((x) => !/\[1\]$/.test(x))) fail(`f_structure returns ${outs.length} elements; need 12, each [1]-shifted`);
  for (const need of [/^mi\.testI\(\)$/, /^ms\.testS\(\)$/, /^mi\.regI\(xH, xL\)$/, /^ms\.regS\(xH, bar_index - len, xL, bar_index - len, loW, hiW\)$/,
    /^bool  hValid = not na\(pivH\) and hiS <= pivH$/, /^bool  lValid = not na\(pivL\) and loS >= pivL$/,
    /^float drH    = bias == 1 \? ms\.wH : bias == -1 \? ms\.pH : rngH$/, /^float drL    = bias == 1 \? ms\.pL : bias == -1 \? ms\.wL : rngL$/])
    if (!fsb.some(([, l]) => need.test(l))) fail(`f_structure lacks ${need}`);
  const order = [/^mi\.testI\(\)$/, /^ms\.testS\(\)$/, /^mi\.regI\(/, /^ms\.regS\(/].map((re) => fsb.findIndex(([, l]) => re.test(l)));
  if (!(order[0] < order[1] && order[1] < order[2] && order[2] < order[3])) fail("f_structure: registrations must follow both tests"); }
// engine wiring
const ln = (re) => s5s.findIndex((l) => re.test(l));
const e0 = ln(/^    s01\.stepE0\(H\)$/), c4 = ln(/^    s03\.stepE4\(s03i, s03s, pvH3, pvL3, pvH5, pvL5, tPv3, tPv5, lo6, hi6, atr14, nr7, onNR, hh10, ll10\)$/),
  st1 = raw.findIndex((l) => /^    \/\/ ── 1 · break-of-structure bars/.test(l)), c8 = ln(/^    s08\.stepE8\(erPct\)$/), c11 = ln(/^    s18\.stepE11\(qH, sH, qS, sS, qE, sE, /);
if ([e0, c4, st1, c8, c11].some((x) => x < 0)) fail(`engine calls missing (E0 ${e0}, E4 ${c4}, step 1 ${st1}, E8 ${c8}, E11 ${c11})`);
else { if (!(e0 < c4 && c4 < st1)) fail("E4 must run after E0 and before step 1");
  for (const [nm, x] of [["E4", c4], ["E8", c8], ["E11", c11]]) if (secOf[x] !== 13) fail(`${nm} call outside §13`); }
// the card interfaces
const def = (id) => s5s.some((l) => { const t = l.trim();
  return new RegExp("^(?:const\\s+)?(?:var\\s+)?(?:[A-Za-z0-9_<>.]+\\s+)?" + id + "\\s*(?:=|\\()").test(t) || new RegExp("^(?:type|method)\\s+" + id + "\\b").test(t); });
const ifaces = ["PivEv", "StrI", "StrS", "M03State", "M08State", "M18State", "s03i", "s03s", "s03", "s08", "s18", "protH", "protL", "sStr",
  "trState", "f_Ac", "stepE4", "stepE8", "stepE11", "testI", "regI", "testS", "regS", "RS_FB_UP", "RS_FB_DN", "RS_MSS_UP", "RS_MSS_DN",
  "RS_EQH", "RS_EQL", "UNSW_CAP", "TR_TREND", "TR_TRANS", "TR_RANGE", "e4Ran"];
for (const id of ifaces) if (!def(id)) fail(`interface ${id} not defined`);
const pv = body("type PivEv"); const pvf = pv ? pv.map(([, l]) => l.split(/\s+/)[1]) : [];
if (JSON.stringify(pvf) !== JSON.stringify(["price", "formT", "confT", "p"])) fail(`PivEv fields ${JSON.stringify(pvf)} (need price, formT, confT, p)`);
for (const f of ["evH3", "evL3", "evH5", "evL5", "rc"]) if (!(body("type M03State") || []).some(([, l]) => new RegExp("\\b" + f + "\\b").test(l))) fail(`M03State.${f} missing`);
// consumers (card): no reader of sStr, trState or A_c other than the interface definitions and display (the PARITY
// plots); BALANCED abstention (S14) and the Classic table (S16) do not exist yet
const plotLine = (i) => /^plot\(.*"PARITY S5 [^"]+"/.test(s5s[i].trim()) && secOf[i] === 17;
const allow = {
  "sStr": [/^int   sStr    = s03s\.b$/, /^float protH   = sStr == -1 \? s03s\.pH : na$/, /^float protL   = sStr == 1 \? s03s\.pL : na$/],
  "trState": [/^int   trState = s08\.trS$/],
  "f_Ac": [/^f_Ac\(int side\) =>$/],
  "s18.ac": [/^na\(s18\.ac\) \? na : side \* s18\.ac$/],
  "s18.nEff": [],
  "s03s.b": [/^int   sStr    = s03s\.b$/],
  "s08.trS": [/^int   trState = s08\.trS$/] };
const reads = [];
for (const [id, ok] of Object.entries(allow)) {
  const hits = find(s5, id); let nPlot = 0;
  for (const h of hits) { const t = s5s[h - 1].trim();
    if (plotLine(h - 1)) { nPlot++; continue; }
    if (ok.some((re) => re.test(t))) continue;
    fail(`${id} read outside display / the interface definitions: line ${h}: ${t.slice(0, 100)}`); }
  reads.push(`${id} ${hits.length} (${nPlot} plot)`); }
console.log(`  ${gone.length} S4 identifiers gone; F-08 pivots at p = 3 / 5 (§10) and in f_structure; ${Object.keys(K).length} constants; ${ifaces.length} interfaces; readers: ${reads.join(", ")}`);
console.log(bad ? `B1: FAIL (${bad})` : "B1: PASS"); process.exit(bad ? 1 : 0);' "$(pwd)/$PINE" "$(pwd)/$S4" || rc=1

echo "Runs (S5 = $PINE sha256 $(sha $PINE | cut -c1-16)…)"
NQ=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
ES=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000)
BT=(--data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000)
ESF=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES)
ESB=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000)
FSP=$OUT/S5_fstruct_probe.pine
[ -x "$PYB" ] || { echo "reference venv not found at $PYB (set APEX_SCRATCH); B2-B5 cannot be evaluated"; exit 1; }
PY="$PYB -I"
$PY $P5/probes/s5_fstruct.py build $PINE $FSP | sed 's/^/  /' || { echo "  FAIL building the f_structure probe"; rc=1; }
pids=(); rr=0
wave() { for p in "${pids[@]}"; do wait $p || rr=1; done; pids=(); }
run_if_stale $OUT/S5_NQ60.json $PINE "${NQ[@]}" & pids+=($!)
run_if_stale $OUT/S5_ES5.json $PINE "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S5_BTC60.json $PINE "${BT[@]}" & pids+=($!)
run_if_stale $OUT/S5_ES5_full.json $PINE "${ESF[@]}" & pids+=($!)
wave
run_if_stale $OUT/S5_sty_scalp_ES5.json $PINE "${ESB[@]}" --inputs '{"Trading Style":"Scalping"}' & pids+=($!)
run_if_stale $OUT/S5_sty_custom_ES5.json $PINE "${ESB[@]}" --inputs '{"Trading Style":"Custom"}' & pids+=($!)
run_if_stale $OUT/S5_fs_NQ60.json $FSP --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ & pids+=($!)
run_if_stale $OUT/S5_fs_ES5.json $FSP "${ES[@]}" & pids+=($!)
run_if_stale $OUT/S5_fs_BTC60.json $FSP "${BT[@]}" & pids+=($!)
wave
[ $rr -eq 0 ] || { echo "a run failed; B2-B9 cannot be evaluated"; exit 1; }

echo "References (ref_s5_structure.py sha256 $(sha $R/ref_s5_structure.py | cut -c1-16)…)"
while read -r stem args; do
  [ -f $R/out/$stem.csv.gz ] && [ $R/out/$stem.csv.gz -nt $R/ref_s5_structure.py ] && [ $R/out/$stem.csv.gz -nt $R/refcommon.py ] && { echo "  reuse $stem"; continue; }
  echo "  ref   $stem <- $args"
  eval "$PY $R/ref_s5_structure.py $args --quiet" > /dev/null 2>&1 || { echo "  FAIL ref_s5_structure.py $args"; rr=1; }
done <<'EOF'
ref_s5_structure_NQ_1h --data NQ_1h
ref_s5_structure_ES_5m_b8000 --data ES_5m --bars 8000
ref_s5_structure_ES_5m --data ES_5m
ref_s5_structure_BTC_1h_b8000 --data BTC_1h --bars 8000
ref_s5_structure_NQ_1h_sw3all --data NQ_1h --params '{"swing_p": 3, "engine": "all"}' --out apex/APEX_TESTS/phase5/ref/out/ref_s5_structure_NQ_1h_sw3all.csv.gz
ref_s5_structure_ES_5m_b8000_sw3all --data ES_5m --bars 8000 --params '{"swing_p": 3, "engine": "all"}' --out apex/APEX_TESTS/phase5/ref/out/ref_s5_structure_ES_5m_b8000_sw3all.csv.gz
ref_s5_structure_BTC_1h_b8000_sw3all --data BTC_1h --bars 8000 --params '{"swing_p": 3, "engine": "all"}' --out apex/APEX_TESTS/phase5/ref/out/ref_s5_structure_BTC_1h_b8000_sw3all.csv.gz
EOF
[ $rr -eq 0 ] || { echo "a reference failed; B2-B5 cannot be evaluated"; exit 1; }

P="PARITY S5"
G=(pvH3 pvL3 pvH5 pvL5 brkI3 lvlI3 brkS5 lvlS5 sStr protH protL trState boxTop boxBot)
declare -A TAG=([sStr]=" [L4]" [trState]=" [L4]")
MAP=(); for c in "${G[@]}"; do MAP+=(--map "$P $c${TAG[$c]:- [L3]}=$c"); done
MAP+=(--map "X fb=fb" --map "X mss=mss" --map "X eq=eq" --exact "$(echo ${G[*]} fb mss eq | tr ' ' ,)" --warmup 0)
# decode "PARITY S5 rc [L3]" (fb + 4·mss + 16·eq: RS_FB_UP 1, RS_FB_DN 2, RS_MSS_UP 4, RS_MSS_DN 8, RS_EQH 16, RS_EQL 32)
decode() {
  node -e '
const fs = require("fs"); const j = JSON.parse(fs.readFileSync(process.argv[1], "utf8")); const r = j.plots["PARITY S5 rc [L3]"];
if (!r) { console.log("  MISSING PARITY S5 rc [L3]"); process.exit(1); }
const bit = (v, d) => (v === null ? null : Math.floor(v / d) % 4);
j.plots["X fb"] = r.map((v) => bit(v, 1)); j.plots["X mss"] = r.map((v) => bit(v, 4)); j.plots["X eq"] = r.map((v) => bit(v, 16));
fs.writeFileSync(process.argv[2], JSON.stringify(j));' "$(pwd)/$OUT/$1.json" "$(pwd)/$OUT/$1_rc.json"
}
parity() {
  local run=$1 ref=$2 tag=$3
  decode $run || return 1
  $PY $R/compare_pinets.py --pinets $OUT/${run}_rc.json --ref $R/out/$ref.csv.gz "${MAP[@]}" --report $OUT/S5_parity_$tag.md > $OUT/S5_parity_$tag.txt 2>&1; local e=$?
  echo "  [$run vs $ref] exit $e: $(grep -m1 '^VERDICT' $OUT/S5_parity_$tag.txt)"
  grep -E '^\s*\[(BAD|FAIL)' $OUT/S5_parity_$tag.txt | sed -E 's/^\s*/      /' | cut -c1-160
  return $e
}
echo "B2 · parity with ref_s5_structure.py (12 gated columns + box edges + fb / mss / eq: exact on every bar, warm-up 0)"
b2=0
parity S5_NQ60 ref_s5_structure_NQ_1h NQ60 || b2=1
parity S5_ES5 ref_s5_structure_ES_5m_b8000 ES5 || b2=1
parity S5_ES5_full ref_s5_structure_ES_5m ES5_full || b2=1
parity S5_BTC60 ref_s5_structure_BTC_1h_b8000 BTC60 || b2=1
$PY - "$R/out" <<'EOF' || b2=1
import json, sys
for stem in ("NQ_1h", "ES_5m_b8000", "ES_5m", "BTC_1h_b8000"):
    d = json.load(open(f"{sys.argv[1]}/ref_s5_structure_{stem}.summary.json"))
    t = []
    for q in ("3", "5"):
        p = d["pivots" + q]
        t.append(f"p{q} {p['highs']}+{p['lows']} events, right-side ties {p['right_ties_high']}/{p['right_ties_low']}, "
                 f"newest-wins would differ {p['newest_wins_differs_high']}/{p['newest_wins_differs_low']}")
    print(f"  ties [{stem}]: " + "; ".join(t))
EOF
[ $b2 -eq 0 ] && echo "B2: PASS" || { echo "B2: FAIL"; rc=1; }

echo "B3 · the reference against E7 (e7check, engine all, raw compare; NQ 1h and ES 5m)"
$PY - "$R" <<'EOF' && echo "B3: PASS" || { echo "B3: FAIL"; rc=1; }
import json, sys
sys.path.insert(0, sys.argv[1])
import refcommon as rc, ref_s5_structure as s5
bad = 0
for d in ("NQ_1h", "ES_5m"):
    r = s5.e7check(rc.load(d))
    zero, nz = [], []
    for sec, v in r.items():
        if not isinstance(v, dict):
            continue
        for k, x in v.items():
            if k.startswith("only_") or "mismatch" in k:
                (zero if x == 0 else nz).append(f"{sec}.{k}={x}")
    bad += len(nz)
    print(f"  [{d}] {len(zero)} only/mismatch counts are 0; pivots p3 {r['pivots3']['ref_events']} / p5 {r['pivots5']['ref_events']} "
          f"events = E7; I(3) {r['internal3']['e7_events']} events = E7" + (f"; NONZERO: {', '.join(nz)}" if nz else ""))
sys.exit(1 if bad else 0)
EOF

echo "B4 · f_structure at p = 3 (probes/s5_fstruct.py: the file's own types, machines and f_structure on the chart TF)"
b4=0
for t in "NQ60:NQ_1h_sw3all:NQ_1h:" "ES5:ES_5m_b8000_sw3all:ES_5m:--bars 8000" "BTC60:BTC_1h_b8000_sw3all:BTC_1h:--bars 8000"; do
  IFS=: read -r tag ref id extra <<< "$t"
  echo "  [$tag]"
  $PY $P5/probes/s5_fstruct.py check $OUT/S5_fs_$tag.json $R/out/ref_s5_structure_$ref.csv.gz $id $extra > $OUT/S5_fs_$tag.txt 2>&1 || b4=1
  grep -E 'BAD|S\(3\)|probe:' $OUT/S5_fs_$tag.txt | sed 's/^ */    /'
done
[ $b4 -eq 0 ] && echo "B4: PASS" || { echo "B4: FAIL"; rc=1; }

echo "B5 · M18 A_c and n_eff against the S4 row plots (engine bars = the reference dataOK; held otherwise; 1e-9 · max(1, |x|))"
node -e '
const [dir, rdir] = process.argv.slice(1); const zlib = require("zlib"), fs = require("fs");
const csv = (f) => { const t = zlib.gunzipSync(fs.readFileSync(f)).toString().trim().split("\n"); const h = t[0].split(",");
  const k = h.indexOf("dataOK"); return t.slice(1).map((l) => Number(l.split(",")[k]) === 1); };
const PR = { day: [0.22, 0.31, 0.06], scalp: [0.25, 0.36, 0.08] };
let ok = true;
for (const [run, ref, pri, wantN] of [["S5_NQ60", "NQ_1h", "day", 2], ["S5_ES5", "ES_5m_b8000", "day", 3], ["S5_BTC60", "BTC_1h_b8000", "day", 2],
    ["S5_sty_scalp_ES5", "ES_5m_b8000", "scalp", 2], ["S5_sty_custom_ES5", "ES_5m_b8000", "day", 3]]) {
  const p = require(`${dir}/${run}.json`).plots, ok0 = csv(`${rdir}/ref_s5_structure_${ref}.csv.gz`);
  const rows = ["HTF", "STF", "EXE"].map((r) => p[`PARITY S4 ${r} row [L4]`]), ac = p["PARITY S5 Ac [L4]"], ne = p["PARITY S5 neff [L4]"];
  if (rows.some((r) => !r) || !ac || !ne) { console.log(`  [${run}] MISSING plot`); ok = false; continue; }
  const [rHS, rSE, rHE] = PR[pri]; let eA = null, eN = null, mA = 0, mN = 0, fA = -1, fN = -1, maxd = 0; const seen = new Map();
  for (let i = 0; i < ac.length; i++) {
    if (ok0[i]) { const q = rows.map((r) => (r[i] === null ? 0 : 1)), s = rows.map((r) => r[i] || 0), sq = q[0] + q[1] + q[2];
      eA = sq > 0 ? (1.0 * (q[0] * s[0] + q[1] * s[1] + q[2] * s[2])) / sq : null;
      eN = sq > 0 ? (1.0 * sq * sq) / (sq + 2.0 * (q[0] * q[1] * rHS + q[1] * q[2] * rSE + q[0] * q[2] * rHE)) : null; }
    const dA = eA === null || ac[i] === null ? (eA === ac[i] ? 0 : Infinity) : Math.abs(eA - ac[i]);
    const dN = eN === null || ne[i] === null ? (eN === ne[i] ? 0 : Infinity) : Math.abs(eN - ne[i]);
    if (dA > 1e-9 * Math.max(1, Math.abs(eA))) { mA++; if (fA < 0) fA = i; } if (dN > 1e-9 * Math.max(1, Math.abs(eN))) { mN++; if (fN < 0) fN = i; }
    if (isFinite(dA)) maxd = Math.max(maxd, dA); if (isFinite(dN)) maxd = Math.max(maxd, dN);
    if (ne[i] !== null) seen.set(ne[i].toFixed(4), (seen.get(ne[i].toFixed(4)) || 0) + 1); }
  const full = wantN === 3 ? 9 / (3 + 2 * (rHS + rSE + rHE)) : 4 / (2 + 2 * rHS);
  const hitFull = seen.get(full.toFixed(4)) || 0;
  const good = mA === 0 && mN === 0 && hitFull > 0;
  if (!good) ok = false;
  console.log(`  [${run}] ${pri} priors: A_c ${mA} mismatches${fA >= 0 ? " (first " + fA + ")" : ""}, n_eff ${mN}${fN >= 0 ? " (first " + fN + ")" : ""}, max |diff| ${maxd.toExponential(1)}; n_eff values ${JSON.stringify(Object.fromEntries([...seen].sort()))}; expected ${wantN}-row value ${full.toFixed(4)} on ${hitFull} bars${good ? "" : " FAIL"}`); }
console.log(ok ? "B5: PASS" : "B5: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" "$(pwd)/$R/out" || rc=1

echo "B6 · regression: PARITY S2 DOL Price = DOL Price on S5 (gated); DOL Price against S4 (reported)"
node -e '
const dir = process.argv[1]; let ok = true;
const cmp = (a, b) => { let mm = 0, first = -1; for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) { mm++; if (first < 0) first = i; } return [mm, first]; };
for (const t of ["NQ60", "ES5", "BTC60"]) {
  const s5 = require(`${dir}/S5_${t}.json`).plots; let s4 = null; try { s4 = require(`${dir}/S4_${t}.json`).plots; } catch (e) {}
  const a = s5["DOL Price"], b = s5["PARITY S2 DOL Price"];
  if (!a || !b) { console.log(`  [${t}] MISSING plot`); ok = false; continue; }
  const [m2, f2] = cmp(a, b); const [m4, f4] = s4 ? cmp(a, s4["DOL Price"]) : [NaN, -1];
  const hit = (p) => (p ? (p["Ledger hit rate [R]"] || []).filter((x) => x !== null).slice(-1)[0] : "n/a");
  console.log(`  [${t}] ${a.length} bars: S2 parity ${m2} mismatches${f2 >= 0 ? " (first " + f2 + ")" : ""}; vs S4 ${m4} bars differ${f4 >= 0 ? " (first " + f4 + ")" : ""}; ledger hit rate S5 ${hit(s5)}, S4 ${hit(s4)}`);
  if (m2) ok = false; }
console.log(ok ? "B6: PASS" : "B6: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" || rc=1

echo "B7 · provider bookkeeping: missing timeframes and unknown tickers (0 required)"
node -e '
const dir = process.argv[1]; let ok = true;
for (const t of process.argv.slice(2)) { const m = require(`${dir}/${t}.json`).meta;
  const mt = m.missing_timeframes || [], ut = m.unknown_tickers || []; if (mt.length || ut.length) ok = false;
  console.log(`  [${t}] missing_timeframes ${JSON.stringify(mt)}, unknown_tickers ${JSON.stringify(ut)}`); }
console.log(ok ? "B7: PASS" : "B7: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT" S5_NQ60 S5_ES5 S5_ES5_full S5_BTC60 S5_sty_scalp_ES5 S5_sty_custom_ES5 || rc=1

echo "B8 · PineTS ms/bar, S5 against S4 (reported, not gated)"
for t in NQ60 ES5 BTC60; do
  s5=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S5_$t.log 2>/dev/null)
  s4=$(grep -m1 -oE '[0-9]+ bars \| [0-9]+ ms' $OUT/S4_$t.log 2>/dev/null)
  f() { [ -n "$1" ] && awk -v s="$1" 'BEGIN { split(s, a, " "); printf "%.2f ms/bar (%s bars, %s ms)", a[4] / a[1], a[1], a[4] }' || printf "no log"; }
  echo "  [$t] S5 $(f "$s5"); S4 $(f "$s4")"
done
echo "B8: REPORTED"

echo "B9 · validator: 0 errors and no new error or warning against S4"
node $VP/validate.cjs --json $OUT/S5_val_s4.json --quiet $S4 > /dev/null
node $VP/validate.cjs --json $OUT/S5_val_s5.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const key = (x) => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#")].join("|");
const tally = (r) => r.findings.reduce((m, x) => m.set(key(x), (m.get(key(x)) || 0) + 1), new Map());
const ta = tally(a), tb = tally(b);
console.log(`  S4: ${a.validator.errors} errors, ${a.validator.warnings} warnings; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S5: ${b.validator.errors} errors, ${b.validator.warnings} warnings; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
let newBad = 0;
for (const [k, n] of tb) { const was = ta.get(k) || 0; if (n <= was) continue;
  const sev = Number(k.split("|")[2]);
  console.log(`    ${sev <= 1 ? "NEW" : "new info (not gated)"} vs S4 (${n} vs ${was}): ${k.slice(0, 140)}`);
  if (sev <= 1) newBad++; }
for (const [k, n] of ta) if (n > (tb.get(k) || 0)) console.log(`    gone vs S4 (${tb.get(k) || 0} vs ${n}): ${k.slice(0, 140)}`);
const ok = b.validator.errors === 0 && b.lints.errors === 0 && newBad === 0;
console.log(ok ? "B9: PASS" : "B9: FAIL"); process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S5_val_s4.json" "$(pwd)/$OUT/S5_val_s5.json" || rc=1
exit $rc
