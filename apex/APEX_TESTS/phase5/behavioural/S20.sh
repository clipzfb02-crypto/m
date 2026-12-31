#!/usr/bin/env bash
# S20 behavioural acceptance, S20a and S20b (BUILD_PLAN S20 "Hardening and release candidate", L975-1082; ARCH §2, §15, §16,
# §17.5 with the R-106 notes, §20.2 R-79, R-81, R-82, R-94, R-97, R-110, R-112, R-119, R-121, R-148; VALIDATION_PLAN
# DEV-55, DEV-61, DEV-62; the carry-forward brief briefs/S20.md). Run by step_gate.sh 20 from the repository root, after
# the milestone stage (which runs R-67's controls with PC-HOLD1 and the T5 classes on gate_steps.conf's S20 line).
# A PineTS run whose script, probe, tool, arguments and data (SHA-256) are unchanged is reused from $S20_DIR
# (default $SCR/s20b). Split S20a | S20b (STEP_LOG S20): S20b removed the T5 hooks, exportS12 / G_TEST and the S12P
# alert, rewrote the header and finished input hygiene; B1's S20b checks, B9 (identity proof) and B10 (R-96 exports)
# are S20b's. The T5 probe reads the hook arrays, so every probe run here is a run of the scratch copy that
# t5/t5_hooks.py writes ($D/hooked.pine; ARCH §20.2 R-151), as the milestone's are.
#   B1 static: R-112's R7 call (the one calc_bars_count = 100000), r7From set once, its history-start sentence; R-121's
#      slotStats comment; f_Ac gone; no PARITY plot; the 15 shipped titles in order and 8 alertconditions; R-110's three
#      release-blocker scans (formation date in every alert line that names a level, the first-bar sentence in the
#      target tooltip, the Detailed history-start sentence); DEV-61 (no K4 "%" figure, no "calibrated probabilit" in
#      the header comment block); no never-shown word in a string literal; the volatility row in §13.1's "pct" form;
#      R-79's two counters only in the Debug row; input hygiene reported by group, with the R-106 defaults (Look APEX,
#      bias table OFF, side colours Green / Red).
#   B2 the default chart draws the DOL only (NQ 1h, ES 5m, 3,000 bars): one line or box and one label (or the
#      "no target" label alone), no table, no polyline; the 15 data-window titles and nothing else.
#   B3 R-81: the rung and the EXE row's N/A per chart TF (ES 5m, 15m, 1h, 4h, 1D at Day Trading and Scalping) equal the
#      ladder rule recomputed here (ARCH §20.2 R-81).
#   B4 R-82 and R-79 (report): the q_k = 0 counts per row on NQ 1h and ES 5m, on all bars and on the first bar after a
#      weekend; R-79's counts of pivots and HTF / period events on bars the engine skips.
#   B5 R-97 (card "every bar whose eqCount, RC_EQ or EQx text changes is listed with its cause"): S19's snapshot and this
#      file with the same probe on NQ 1h (full) and ES 5m (8,000 bars); the bars where the pool's eqCount sum, its RC_EQ
#      count or a shipped plot differ, each with its cause (the pool's wT1 sum differs = R-97's window end; the HTF rows'
#      q flags differ = R-81 / R-82; the rung differs = R-81) or "downstream" of the first such cause. FAIL only when
#      the first difference has no cause on or before its bar.
#   B6 DEV-62's planted run: NQ 1h without --lower (the 30m R7 grid is missing), from bar 0 and skip 250, with the S20
#      probe; t5_eval.py pair must come out NOT RUN with the cause "missing timeframe", never PASS.
#   B7 R-94's DS control stage (R-102..R-105, DEV-55: whole files only, first): t5/mk_controls.py builds PC-DS1..PC-DS6;
#      each runs with the S20 probe on the whole NQ_1h.csv.gz (skips 0, 250) and ES_5m.csv.gz (as "ES5F": 0, 1,000,
#      1,009), keyed as step_gate.sh keys its milestone runs; the unmodified copy's runs are the milestone's
#      ($T5_MS_DIR, default $SCR/t5_ms_S20, checked by key). t5_eval.py dscontrols with the ring spec on the probe's
#      η* (= PARITY S10 logit, removed at S20): every DS control FAILS by its named clause and the unmodified copy's ring
#      class PASSES every pair.
#   B8 R-121 (report only): PineTS's array.median of [1, na, 3].
#   B9 S20b identity proof (hooks, exportS12 / G_TEST and the S12P alert removed; header, inputs and dead code
#      changed): on the whole NQ 1h and ES 5m files, every shipped plot (the 15 titles), every alert() call and the
#      final drawings of (a) the S20a file (git ed596a7, sha256 a018b714…, extracted to $D) and (b) this file, both
#      without a probe, are identical bar for bar, exactly (na = na). One stated exception, the texts of ARCH §20.2
#      R-153, on the bars where class 9 fires and nowhere else: S20a's alertcondition "APEX DOL target reached" message
#      is expected with "(a zone: entered) by one tick", and S20a's class 9 line that names a zone (FVG, OB, BRK) with
#      "zone entered [L3]" for "traded through [L3]". The check rewrites S20a's texts by exactly these two rules and
#      then requires equality of every event (type, title, message, bar, time), so any other difference FAILS; it prints
#      both counts and FAILS when the alertcondition count is 0 (the rule was not exercised); and (c) the milestone's unmodified copy (this
#      file + t5_hooks.py + the S20 probe, $T5_MS_DIR/runs/unmod_*_s0) has the same 15 plots and alerts as (b).
#   B10 R-96 (S20b): the milestone's unmodified NQ 1h and ES 5m runs carry every R-96 exact title; their flattened
#      R-93 tuples load through phase6 start_point_check.load_run (parse only: no checker verdict, no statistic) and
#      equal the probe's "t5 ..." rows field by field (keys, prices, states, near-set counts, decision records, ran
#      flags, η*, ETA50, units); wS follows R-93, frozen at creation (chart swing: the bar 5 before formT, also after a merge
#      raised its display src; chart FVG: the bar before), the creating source recomputed from the chart files.
#      t5/test_t5_hooks.py plants a defect in every field class and must see each one FAIL.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data
PINE=apex/APEX_ULTIMATE.pine; S19=$P5/snapshots/S19.pine; T5P=$P5/probes/S20_t5_probe.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python; PY="$PYB -I"
D=${S20_DIR:-$SCR/s20b}; mkdir -p "$D"
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
ok() { echo "  ok    $*"; }
bad() { echo "  FAIL  $*"; rc=1; }

# cached PineTS run: run NAME SCRIPT PROBE|- DATAFILE -- run_pinets args
run() {
  local name=$1 scr=$2 prb=$3 data=$4; shift 4
  local pa=(); [ "$prb" != - ] && pa=(--append "$prb")
  local key; key=$(printf '%s\n' "$(sha $scr)" "$([ "$prb" != - ] && sha "$prb")" "$(sha $VP/run_pinets.mjs)" "$(sha $data)" "$*" | sha256sum | awk '{print $1}')
  if [ -f "$D/$name.json" ] && [ "$(cat "$D/$name.key" 2>/dev/null)" = "$key" ]; then echo "  run $name: reused"; return 0; fi
  NODE_OPTIONS=--max-old-space-size=11000 node $VP/run_pinets.mjs --script "$scr" "${pa[@]}" --data "$data" "$@" --out "$D/$name.json" > "$D/$name.log" 2>&1
  local e=$?; if [ $e -eq 0 ]; then echo "$key" > "$D/$name.key"; echo "  run $name: exit 0 ($(grep -o '"ms":[0-9]*' "$D/$name.json" | head -1))"
  else echo "  run $name: exit $e"; tail -3 "$D/$name.log" | sed 's/^/    | /'; fi
  return $e
}
NQ=(--tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
# the hooked scratch copy the probe runs on (R-151)
HK=$D/hooked.pine
$PY $P5/t5/t5_hooks.py --base $PINE --out $HK > $D/hooked.txt 2>&1 || { cat $D/hooked.txt; echo "t5_hooks.py refused the file"; rc=1; }

echo "== B1 static =="
$PY - "$PINE" <<'PY' || rc=1
import re, sys
src = open(sys.argv[1], encoding='utf-8').read()
lines = src.split('\n')
bad = 0
def chk(c, m):
    global bad
    print(('  ok    ' if c else '  FAIL  ') + m)
    bad += 0 if c else 1
def code(line):
    out, q, i = [], None, 0
    while i < len(line):
        c = line[i]
        if q:
            out.append(c)
            if c == '\\' and i + 1 < len(line): out.append(line[i + 1]); i += 2; continue
            if c == q: q = None
        elif c in '"\'': q = c; out.append(c)
        elif line.startswith('//', i): break
        else: out.append(c)
        i += 1
    return ''.join(out)
L = [code(x) for x in lines]
C = '\n'.join(L)
lits = [m.group(1) or m.group(2) or '' for x in L for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'', x)]
# R-112
r7 = [x for x in L if 'request.security_lower_tf(' in x]
cbc = [x for x in L if 'calc_bars_count' in x]
chk(len(r7) == 1 and r7[0].strip().endswith('request.security_lower_tf(syminfo.tickerid, ltfTf, R7Bar.new(high, low, time), ignore_invalid_timeframe = true, calc_bars_count = 100000)') and len(cbc) == 1,
    'R-112: the single R7 call carries calc_bars_count = 100000, the only calc_bars_count in code')
chk(re.search(r'^var int r7From = na\s*$', C, re.M) is not None and len(re.findall(r'\br7From\s*:=', C)) == 1, 'R-112: var int r7From = na, assigned at one site')
chk("NY are approximate: the platform sent no lower-timeframe bars for them [L1]." in src and '"\\nSession highs and lows before "' in src, "R-112: the Detailed history-start sentence")
# R-121
chk("// No na enters tmp: stepOcc writes only sum / n with n > 0 over non-na values, and only positions k < cnt are read (ARCH §20.2 R-121)." in src, 'R-121: the slotStats comment')
chk(re.search(r'\bf_Ac\b', C) is None, 'dead code: f_Ac removed')
# plots and alerts
SHIP = ['DOL side −1/0/+1 [K2·L4]', 'DOL price [L1]', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'Dist ▲ ATR [L2]', 'Dist ▼ ATR [L2]',
        'Draw Score ▲ [K2·L4]', 'Draw Score ▼ [K2·L4]', 'Reach ▲ H [K4·L4, na until calibrated]', 'Reach ▼ H [K4·L4, na until calibrated]',
        'Range q10 at H [L2]', 'Range q90 at H [L2]', 'Range coverage [R]', 'Vol percentile [L2]', 'K4 gate on [—]']
pt = [m.group(1) for x in L for m in [re.match(r'^plot\(.*?, "([^"]+)"', x)] if m]
chk(pt == SHIP, f'the 15 shipped plots in ARCH §13.6 order, no PARITY plot ({len(pt)} plot() calls)')
chk(sum(1 for x in L if re.match(r'^alertcondition\(', x)) == 8, '8 alertconditions')
# R-110 release blockers
bun = [x for x in L if re.search(r'\bbun \+=', x)]
lvl = [x for x in bun if 'f_alLevel(' in x]
chk(re.search(r'^f_alLevel\(int side, float px, string name, int formT\) =>\n\s+\(side == 1 \? "BSL " : "SSL "\) \+ f_alPx\(px\) \+ " · " \+ \(str.length\(name\) > 0 \? name \+ " " : ""\) \+ "formed " \+ f_alDate\(formT\)', src, re.M) is not None
    and len(lvl) == 3 and all(('f_alLevel(' in x) or ('tier-A' in x) or ('data quality' in x) or ('gap formed' in x) for x in bun),
    f'R-110 (S16): every alert line that names a level carries "formed <date>" ({len(lvl)} level lines, iFVG "gap formed"; tier-A and data-quality lines name no level)')
chk('"\\nFormed before this chart\'s first bar ("' in src and "NY): trades before that bar are not checked [L1]" in src, 'R-110 (S17): the first-bar sentence in the target tooltip')
chk("Levels that formed before it are not known; a chart with more history can show an older untraded level as the target [L1]." in src, 'R-110 (S18): the Detailed history-start sentence')
# DEV-61 on the header comment block (everything above indicator())
hi = next(i for i, x in enumerate(lines) if x.startswith('indicator('))
hdr = '\n'.join(lines[:hi])
k4pct = [s for s in re.split(r'(?<=[.;])\s', hdr) if re.search(r'\d\s*%', s) and re.search(r'K4|PoT|reach prob', s, re.I)]
chk(not k4pct and not re.search(r'calibrated probabilit', hdr, re.I), f'DEV-61: the header ({hi} lines) has no K4 "%" figure and no "calibrated probabilit" claim')
# words
ban = re.compile(r'\bBUY\b|\bSELL\b|\bEV\b|\bVaR\b|EDGE|ETA\|hit|live PoT|(?i:kelly|\bmarker|ledger|verdict|killzone|oscillator|\bedge\b|accuracy|win rate|\bstrong\b)')
hits = [t[:50] for t in lits if ban.search(t)]
chk(not hits, 'no never-shown word in a string literal' + ('' if not hits else f': {hits[:4]}'))
chk('"volatility " + vW + " · pct " + f_fmtNum(s09.piEng, "0", "")' in src, 'volatility row in §13.1\'s form ("pct 54", an integer, [L2])')
r79 = [i for i, x in enumerate(L) if re.search(r'str\.tostring\(r79(Piv|Evt)\)', x)]
chk(len(r79) == 1 and 'on skipped bars: pivots ' in L[r79[0]], f'R-79: the two counts are shown in one Debug row only ({len(r79)})')
# input hygiene (report; S20b finishes the hygiene items it lists)
ins = [(i, x) for i, x in enumerate(L) if re.search(r'\binput\.\w+\(', x)]
def stmt(i):  # the input statement with its continuation lines
    s, j = L[i], i + 1
    while j < len(L) and L[j].startswith('  ') and not re.match(r'^\s*(\w+\s+)?\w+\s*=\s*input', L[j]) and L[j].strip() and not re.match(r'^[A-Za-z]', L[j]):
        s += ' ' + L[j].strip(); j += 1
    return s
S = [stmt(i) for i, _ in ins]
grp = {}
for s in S:
    m = re.search(r'group = (G_\w+)', s); grp[m.group(1) if m else '(none)'] = grp.get(m.group(1) if m else '(none)', 0) + 1
print(f'  note  inputs: {len(S)} input.* calls (≈ 66 in ①-⑪ per §17.5 as amended by R-106); by group: ' + ', '.join(f'{k} {v}' for k, v in grp.items()))
# S20b: the test hooks are gone, every input is hidden from the status line, the header carries R-110's sentences
chk(not re.search(r'\bexportS12\b|\bG_TEST\b|\bt5R\b|\bt5RK\b|\bt5RegRan\b|\bt5ParkRan\b|\bt5EjRan\b|\bf_t5hid\b|\bf_t5rec\b|\bcalMsg\b|\bf_calNum\b', C) and 'S12P' not in C,
    'S20b: no T5 hook (t5R, t5RK, ran flags, f_t5hid, f_t5rec), no exportS12 / G_TEST, no S12P alert or its helpers in code')
chk(all('display = display.none' in s for s in S), f'S20b: every input has display = display.none ({sum("display = display.none" in s for s in S)} of {len(S)})')
ilg = lambda s: (re.search(r'inline = "(\w+)"', s) or [None, None])[1]
tipless = [s[:60] for s in S if 'tooltip' not in s and not (ilg(s) and any(ilg(t) == ilg(s) and 'tooltip' in t for t in S))]
chk(not tipless, 'S20b: every input has a tooltip, or shares its inline row with one that has' + ('' if not tipless else f': {tipless[:3]}'))
chk(re.search(r'no buy/sell signals: this indicator shows the draw on liquidity\s*(//\s*)?only \(user\s*(//\s*)?decision 2026-12-16\)', hdr, re.I) is not None
    and re.search(r'no machine-learning model; one on-chart calibration estimator \(OE50\)', hdr, re.I) is not None,
    'S20b / R-110: the header holds "no BUY/SELL signals: this indicator shows the draw on liquidity only (user decision 2026-12-16)" and "no machine-learning model; one on-chart calibration estimator (OE50)"')
chk(re.search(r'Licence: none\.', hdr) is not None and 'NOT RUN' in hdr and re.search(r'Requests .*8 unique', hdr, re.S) is not None and 'Plots: 22 of 64' in hdr,
    'S20b: the header has the licence line, the NOT RUN list and the request / plot / drawing ledgers')
print(f'  note  inputs with display = display.none {sum("display.none" in s for s in S)}, with a tooltip {sum("tooltip" in s for s in S)}, with active = {sum("active =" in s for s in S)}; numeric inputs with minval {sum("minval" in s for s in S if re.search(r"input\.(int|float)", s))} of {sum(bool(re.search(r"input\.(int|float)", s)) for s in S)}')
chk(re.search(r'^string lookIn\s+= input\.string\("APEX", "Look"', src, re.M) is not None, 'R-106: Look defaults to APEX (the Classic DOL look preset OFF)')
chk(re.search(r'^bool\s+showTable = input\.bool\(false, "Bias table"', src, re.M) is not None, 'R-106: the bias table is OFF by default')
chk(re.search(r'^string sideColIn = input\.string\("Green / Red", "Side colours", options = \["Green / Red", "Blue / Red", "Custom"\]', src, re.M) is not None, 'R-106: side colours Green / Red by default, with Blue / Red')
sys.exit(1 if bad else 0)
PY

echo "== runs =="
run NQ60_def $PINE - $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 3000 --drawings --quiet || rc=1
run ES5_def $PINE - $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 3000 --drawings --quiet || rc=1
# probes of this script (written here; read only the names they plot)
LP=$D/s20_ladder_probe.pine
printf '%s\n' 'plot(rung, "b20 rung", display = display.data_window)' 'plot(okE ? 1 : 0, "b20 okE", display = display.data_window)' \
  'plot(okH ? 1 : 0, "b20 okH", display = display.data_window)' 'plot(okS ? 1 : 0, "b20 okS", display = display.data_window)' \
  'plot(qH, "b20 qH", display = display.data_window)' 'plot(qS, "b20 qS", display = display.data_window)' 'plot(qE, "b20 qE", display = display.data_window)' \
  'plot(r79Piv, "b20 r79Piv", display = display.data_window)' 'plot(r79Evt, "b20 r79Evt", display = display.data_window)' > "$LP"
for tf in 5:ES_5m 15:ES_15m 60:ES_1h 240:ES_4h 1D:ES_1D; do IFS=: read -r t f <<< "$tf"
  for st in "Day Trading" Scalping; do n=lad_${t}_$(echo $st | cut -c1-3)
    run $n $PINE $LP $DATA/$f.csv.gz --tf $t --symbol ES --bars 300 --quiet --inputs "{\"Trading Style\":\"$st\"}" || rc=1; done; done
run NQ60_q $PINE $LP $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 3000 --quiet || rc=1
run ES5_q $PINE $LP $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 3000 --quiet || rc=1
# R-97 probe: the same names exist in S19's snapshot and this file
EP=$D/s20_eq_probe.pine
cat > "$EP" <<'PINE'
float b20eqSum = 0.0
float b20eqRc = 0.0
float b20wT1 = 0.0
for l in lqPool
    b20eqSum += l.eqCount
    b20eqRc += f_has(l.rc, RC_EQ) ? 1 : 0
    b20wT1 += nz(l.wT1) / 1000.0
plot(b20eqSum, "b20 eqSum", display = display.data_window)
plot(b20eqRc, "b20 eqRc", display = display.data_window)
plot(b20wT1, "b20 wT1sum", display = display.data_window)
plot(lqPool.size(), "b20 pool", display = display.data_window)
plot(qH * 4 + qS * 2 + qE, "b20 q", display = display.data_window)
plot(rung, "b20 rung", display = display.data_window)
PINE
run NQ60_eq20 $PINE $EP $DATA/NQ_1h.csv.gz "${NQ[@]}" --quiet || rc=1
run NQ60_eq19 $S19 $EP $DATA/NQ_1h.csv.gz "${NQ[@]}" --quiet || rc=1
run ES5_eq20 $PINE $EP $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --quiet || rc=1
run ES5_eq19 $S19 $EP $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --quiet || rc=1

echo "== B2-B5 =="
$PY - "$D" <<'PY' || rc=1
import json, os, sys
from datetime import datetime, timezone
D = sys.argv[1]
bad = 0
def chk(c, m):
    global bad
    print(('  ok    ' if c else '  FAIL  ') + m)
    bad += 0 if c else 1
def load(n): return json.load(open(os.path.join(D, n + '.json'), encoding='utf-8'))
def alive(d, k): return [o for o in (d.get('drawings') or {}).get(k, []) if not o.get('_deleted')]
SHIP = ['DOL side −1/0/+1 [K2·L4]', 'DOL price [L1]', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'Dist ▲ ATR [L2]', 'Dist ▼ ATR [L2]',
        'Draw Score ▲ [K2·L4]', 'Draw Score ▼ [K2·L4]', 'Reach ▲ H [K4·L4, na until calibrated]', 'Reach ▼ H [K4·L4, na until calibrated]',
        'Range q10 at H [L2]', 'Range q90 at H [L2]', 'Range coverage [R]', 'Vol percentile [L2]', 'K4 gate on [—]']
print('-- B2 default chart')
for n in ['NQ60_def', 'ES5_def']:
    d = load(n)
    Lb, Ln, B, T, Pl = alive(d, 'labels'), alive(d, 'lines'), alive(d, 'boxes'), alive(d, 'tables'), alive(d, 'polylines')
    notgt = len(Lb) == 1 and Lb[0]['text'].startswith('DOL: no target within 6 ATR [L2]')
    chk(not T and not Pl and len(Lb) == 1 and ((len(Ln) + len(B) == 1) or (notgt and len(Ln) + len(B) == 0)),
        f'{n}: default inputs draw the DOL only (labels {len(Lb)}, lines {len(Ln)}, boxes {len(B)}, tables {len(T)}, polylines {len(Pl)})')
    chk(list(d['plots']) == SHIP, f'{n}: the data window holds the 15 shipped titles and nothing else ({len(d["plots"])})')
print('-- B3 R-81 ladder')
LAD = [300, 900, 3600, 14400, 86400, 604800, 2592000]   # 5, 15, 60, 240, D, W, M (W, M as timeframe.in_seconds reads them)
def expect(tf, st):
    r = 0 if st == 'Sca' else 2
    if LAD[r + 2] <= tf or LAD[r + 1] <= tf:
        r = next((k for k in range(5) if LAD[k + 1] > tf), 4)
    return r, 1 if LAD[r] > tf else 0
TFS = {'5': 300, '15': 900, '60': 3600, '240': 14400, '1D': 86400}
for t, s in TFS.items():
    for st in ('Day', 'Sca'):
        p = load(f'lad_{t}_{st}')['plots']
        got = (p['b20 rung'][-1], p['b20 okE'][-1])
        chk(tuple(int(x) for x in got) == expect(s, st), f'chart {t} {st}: rung {int(got[0])}, EXE row {"used" if got[1] else "N/A"} (R-81 rule: rung {expect(s, st)[0]}, EXE {"used" if expect(s, st)[1] else "N/A"})')
print('-- B4 R-82 q_k and R-79 counts (report)')
for n in ['NQ60_q', 'ES5_q']:
    d = load(n); p = d['plots']; tm = d.get('time') or d.get('times') or []
    nb = len(p['b20 qH'])
    cnt = {k: sum(1 for i in range(nb) if p['b20 ok' + k[1]][i] == 1 and p['b20 ' + k][i] == 0) for k in ('qH', 'qS', 'qE')}
    wk = [i for i in range(1, min(nb, len(tm))) if tm[i] - tm[i - 1] > 36 * 3600 * 1000] if tm else []
    cw = {k: sum(1 for i in wk if p['b20 ok' + k[1]][i] == 1 and p['b20 ' + k][i] == 0) for k in ('qH', 'qS', 'qE')}
    print(f'  note  {n}: {nb} bars; rows read but stale or missing (q = 0 with the row in use): {cnt}; on the {len(wk)} first bars after a weekend: {cw}' + ('' if tm else ' (no bar times in the run file: weekend split not read)'))
    print(f'  note  {n}: R-79 on bars the engine skips: pivots {int(p["b20 r79Piv"][-1])}, HTF / period events {int(p["b20 r79Evt"][-1])}')
print('-- B5 R-97 changed bars vs S19')
EQ = ['b20 eqSum', 'b20 eqRc']
for ds in ['NQ60', 'ES5']:
    a, b = load(ds + '_eq19'), load(ds + '_eq20')
    pa, pb = a['plots'], b['plots']
    nb = min(len(pa['b20 eqSum']), len(pb['b20 eqSum']))
    def dif(k, i):
        x, y = pa[k][i], pb[k][i]
        return not ((x is None and y is None) or (x is not None and y is not None and abs(x - y) <= 1e-9 * max(1.0, abs(x))))
    eqb = [i for i in range(nb) if any(dif(k, i) for k in EQ)]
    shb = [i for i in range(nb) if any(dif(k, i) for k in SHIP)]
    cause = {}
    for i in range(nb):
        c = [nm for k, nm in (('b20 wT1sum', 'R-97 window end'), ('b20 q', 'R-81 / R-82 rows'), ('b20 rung', 'R-81 rung')) if dif(k, i)]
        if c: cause[i] = c
    first = min(eqb + shb) if eqb + shb else None
    fc = min(cause) if cause else None
    lst = []
    for i in eqb[:12]:
        why = cause.get(i) or ([f'downstream of {"+".join(cause[fc])} at bar {fc}'] if fc is not None and fc <= i else ['no cause'])
        lst.append(f'{i}: eqSum {pa["b20 eqSum"][i]}→{pb["b20 eqSum"][i]}, RC_EQ {pa["b20 eqRc"][i]}→{pb["b20 eqRc"][i]} ({"; ".join(why)})')
    print(f'  note  {ds}: {nb} bars; eqCount / RC_EQ change on {len(eqb)} bars, a shipped plot on {len(shb)}; first cause on bar {fc} ({"+".join(cause[fc]) if fc is not None else "-"}), first change on bar {first}')
    for x in lst: print('          ' + x)
    if len(eqb) > 12: print(f'          ... {len(eqb) - 12} more (all listed in {D}/{ds}_r97.json)')
    json.dump({'eq_bars': [{'bar': i, 'eqSum': [pa['b20 eqSum'][i], pb['b20 eqSum'][i]], 'eqRc': [pa['b20 eqRc'][i], pb['b20 eqRc'][i]],
               'cause': cause.get(i) or ([f'downstream of {"+".join(cause[fc])} at bar {fc}'] if fc is not None and fc <= i else ['no cause'])} for i in eqb],
               'shipped_bars': shb, 'cause_bars': {str(k): v for k, v in cause.items()}}, open(os.path.join(D, ds + '_r97.json'), 'w'))
    chk(first is None or (fc is not None and fc <= first), f'{ds}: the first change (bar {first}) has a cause on or before it (bar {fc})')
sys.exit(1 if bad else 0)
PY

echo "== B6 DEV-62 planted run (NQ 1h without --lower) =="
NQX=(--tf 60 --symbol NQ --agg session)
run dev62_s0 $HK $T5P $DATA/NQ_1h.csv.gz "${NQX[@]}" --bars 1600 --quiet || rc=1
run dev62_s250 $HK $T5P $DATA/NQ_1h.csv.gz "${NQX[@]}" --bars 1600 --skip 250 --quiet || rc=1
if [ -f $D/dev62_s0.json ] && [ -f $D/dev62_s250.json ]; then
  $PY $P5/t5/t5_eval.py pair $D/dev62_s0.json $D/dev62_s250.json --data $DATA/NQ_1h.csv.gz \
    --targets "Target ▲ price [L1],Target ▼ price [L1],DOL side −1/0/+1 [K2·L4]@side:Target ▲ price [L1]/Target ▼ price [L1]" \
    --seed "Dist ▲ ATR [L2]@Target ▲ price [L1]/atr14,Dist ▼ ATR [L2]@Target ▼ price [L1]/atr14" --json $D/dev62.json > $D/dev62.txt 2>&1; e=$?
  v=$($PYB -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r["status"], "|", r.get("why_not_run"))' $D/dev62.json 2>/dev/null)
  { [ $e -eq 3 ] && grep -q '^NOT RUN | missing timeframe' <<< "$v"; } && ok "DEV-62: the pair without --lower is NOT RUN, never PASS (exit $e): $v" \
    || bad "DEV-62: the planted run is not NOT RUN \"missing timeframe\" (exit $e): ${v:-$(tail -2 $D/dev62.txt)}"
else bad "DEV-62: planted runs missing"; fi

echo "== B7 Draw Score ring class and the DS control stage (R-94, R-102..R-105) =="
DSD=${S20_DS_DIR:-$SCR/s20_ds}; MSD=${T5_MS_DIR:-$SCR/t5_ms_S20}; mkdir -p "$DSD/runs"
RING="Draw Score ▲ [K2·L4]@Target ▲ price [L1]/t5 etaStarUp,Draw Score ▼ [K2·L4]@Target ▼ price [L1]/t5 etaStarDn"
RTGT="Target ▲ price [L1],Target ▼ price [L1]"
b7=0
if $PY $P5/t5/mk_controls.py --base $HK --out $DSD --controls PC-DS1,PC-DS2,PC-DS3,PC-DS4,PC-DS5,PC-DS6 > $DSD/build.txt 2>&1; then
  echo "  $(cat $DSD/build.txt)"
else cat $DSD/build.txt; b7=1; fi
dsargs() { case "$1" in NQ60) echo "--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5" ;; *) echo "--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES" ;; esac; }
dskey() {  # dskey SCRIPT DATASET SKIP: step_gate.sh's milestone run key
  local da sk dsh=() a; da=$(dsargs "$2"); sk=$([ "$3" -gt 0 ] && echo "--skip $3")
  for a in $da; do [ -f "${a%@*}" ] && dsh+=("$(sha "${a%@*}")"); done
  printf '%s\n' "$(sha $1)" "$(sha $T5P)" "$(sha $VP/run_pinets.mjs)" "$da $sk" "${dsh[@]}" | sha256sum | awk '{print $1}'; }
if [ $b7 -eq 0 ]; then
  for x in NQ60:NQ60:0 NQ60:NQ60:250 ES5F:ES5:0 ES5F:ES5:1000 ES5F:ES5:1009; do IFS=: read -r d md s <<< "$x"
    k=$(dskey $DSD/unmod.pine $d $s); src=$MSD/runs/unmod_${md}_s$s
    if [ -f $src.json ] && [ "$(cat $src.key 2>/dev/null)" = "$(dskey $MSD/unmod.pine $md $s)" ] && [ "$k" = "$(cat $src.key)" ] && grep -q '^OK PineTS' $src.log; then
      ln -sf $src.json $DSD/runs/unmod_${d}_s$s.json; echo "$k" > $DSD/runs/unmod_${d}_s$s.key; cp -f $src.log $DSD/runs/unmod_${d}_s$s.log
    else bad "unmodified run unmod_${md}_s$s missing or stale in $MSD (run step_gate.sh 20's milestone first)"; b7=1; fi; done
  pids=(); dsruns=()
  for v in ds1 ds2 ds3 ds4 ds5 ds6; do
    for d in $($PYB -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['variants'][sys.argv[2]]['datasets']))" $DSD/manifest.json $v); do
      SK="0 1000 1009"; [ $d = NQ60 ] && SK="0 250"
      for s in $SK; do o=$DSD/runs/${v}_${d}_s$s; k=$(dskey $DSD/$v.pine $d $s); dsruns+=("${v}_${d}_s$s")
        if [ -f $o.json ] && [ "$(cat $o.key 2>/dev/null)" = "$k" ] && grep -q '^OK PineTS' $o.log 2>/dev/null; then continue; fi
        rm -f $o.json $o.key
        ( NODE_OPTIONS=--max-old-space-size=11000 node $VP/run_pinets.mjs --script $DSD/$v.pine --append $T5P $(dsargs $d) $([ $s -gt 0 ] && echo "--skip $s") --out $o.json > $o.log 2>&1 && echo $k > $o.key ) & pids+=($!)
        if [ ${#pids[@]} -ge ${S20_DS_JOBS:-2} ]; then wait ${pids[0]} || b7=1; pids=("${pids[@]:1}"); fi
      done
    done
  done
  for p in "${pids[@]}"; do wait $p || b7=1; done
  echo "  ${#dsruns[@]} control-stage runs: $(cd $DSD/runs && for r in "${dsruns[@]}"; do grep -q '^OK PineTS' $r.log 2>/dev/null || echo "$r FAILED"; done | tr '\n' ' ')"
fi
if [ $b7 -eq 0 ]; then
  $PY $P5/t5/t5_eval.py dscontrols --manifest $DSD/manifest.json --runs $DSD/runs --data NQ60=$DATA/NQ_1h.csv.gz,ES5F=$DATA/ES_5m.csv.gz \
    --plan "NQ60:NQ/60/60:250;ES5F:ES/5/60:1000,1009" --ring "$RING" --targets "$RTGT" --within 120 --json $OUT/S20_dsctl.json > $OUT/S20_dsctl.txt 2>&1; e=$?
  sed 's/^/    /' $OUT/S20_dsctl.txt
  [ $e -eq 0 ] && ok "B7: every DS control FAILS by its named clause; the unmodified copy's ring class PASSES every pair" || bad "B7: the DS control stage or the unmodified ring class (exit $e)"
else bad "B7: a control-stage build or run failed"; fi

echo "== B8 R-121 array.median fixture (report only) =="
MF=$D/median_fixture.pine
printf '%s\n' '//@version=6' 'indicator("median fixture")' 'plot(array.median(array.from(1.0, na, 3.0)), "b20 median")' > "$MF"
if node $VP/run_pinets.mjs --script $MF --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --bars 3 --quiet --out $D/median.json > $D/median.log 2>&1; then
  echo "  note  PineTS array.median([1, na, 3]) = $($PYB -c 'import json,sys; print(json.load(open(sys.argv[1]))["plots"]["b20 median"][-1])' $D/median.json) (2 expected from PineTS's source; the TradingView value is read at user compile checkpoint 3; APEX does not depend on it while L-MED passes)"
else echo "  note  the median fixture did not run: $(tail -1 $D/median.log)"; fi

echo "== B9 S20b identity proof: S20a vs this file vs the hooked copy (whole NQ 1h and ES 5m) =="
S20A=$D/S20a.pine; S20A_SHA=a018b7141e8405d57f1f6c143e277421c2e3bbc3684c6a577399b2708cc28b07
git show ed596a7:apex/APEX_TESTS/phase5/snapshots/S20.pine > $S20A 2> $D/S20a.err
if [ "$(sha $S20A)" != $S20A_SHA ]; then bad "B9: the S20a file from git ed596a7 has sha256 $(sha $S20A), not $S20A_SHA"; else
  run idA_NQ60 $S20A - $DATA/NQ_1h.csv.gz "${NQ[@]}" --drawings --quiet || rc=1
  run idB_NQ60 $PINE - $DATA/NQ_1h.csv.gz "${NQ[@]}" --drawings --quiet || rc=1
  run idA_ES5 $S20A - $DATA/ES_5m.csv.gz --tf 5 --symbol ES --drawings --quiet || rc=1
  run idB_ES5 $PINE - $DATA/ES_5m.csv.gz --tf 5 --symbol ES --drawings --quiet || rc=1
  MSD=${T5_MS_DIR:-$SCR/t5_ms_S20}
  [ "$(sha $MSD/unmod.pine)" = "$(sha $HK)" ] && ok "B9: the milestone's unmodified copy is this file's hooked copy (sha256 $(sha $HK | cut -c1-12)…)" \
    || bad "B9: $MSD/unmod.pine is not this file's hooked copy (run step_gate.sh 20's milestone first)"
  $PY - $D $MSD/runs <<'PY' || rc=1
import json, math, os, re, sys
D, MR = sys.argv[1:3]
SHIP = ['DOL side −1/0/+1 [K2·L4]', 'DOL price [L1]', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'Dist ▲ ATR [L2]', 'Dist ▼ ATR [L2]',
        'Draw Score ▲ [K2·L4]', 'Draw Score ▼ [K2·L4]', 'Reach ▲ H [K4·L4, na until calibrated]', 'Reach ▼ H [K4·L4, na until calibrated]',
        'Range q10 at H [L2]', 'Range q90 at H [L2]', 'Range coverage [R]', 'Vol percentile [L2]', 'K4 gate on [—]']
bad = 0
def chk(c, m):
    global bad
    print(('  ok    ' if c else '  FAIL  ') + m); bad += 0 if c else 1
def same(x, y):  # exact, na = na (null or NaN)
    nx = x is None or (isinstance(x, float) and math.isnan(x)); ny = y is None or (isinstance(y, float) and math.isnan(y))
    return (nx and ny) or (not nx and not ny and x == y)
def load(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
C9 = ('the target shown on the previous bar was traded through [L3]', 'the target shown on the previous bar was traded through (a zone: entered) by one tick [L3]')
ZL = re.compile(r'^(APEX DOL [▲▼] target reached · .* · (?:HTF )?(?:BULL|BEAR) (?:FVG|OB|BRK) formed \d{4}-\d\d-\d\d · )traded through( \[L3\] · not a trade signal.*)$')
def r153(al):  # the expected texts after R-153, from S20a's: (events, alertcondition messages rewritten, zone lines rewritten)
    out, nc, nz = [], 0, 0
    for ty, ti, ms, *rest in al:
        if ty == 'alertcondition' and ti == 'APEX DOL target reached':
            ms = ms.replace(*C9); nc += 1
        elif ty == 'alert':
            L = ms.split('\n')
            for i, x in enumerate(L):
                m = ZL.match(x)
                if m: L[i] = m[1] + 'zone entered' + m[2]; nz += 1
            ms = '\n'.join(L)
        out.append((ty, ti, ms, *rest))
    return out, nc, nz
def cmp(a, b, la, lb, ds, draw):
    n = len(a['times']); np = 0
    chk(a['times'] == b['times'], f'{ds}: {la} and {lb} run the same {n} bars')
    for t in SHIP:
        if t not in a['plots'] or t not in b['plots']:
            np += 1; chk(False, f'{ds}: "{t}" missing from {la if t not in a["plots"] else lb}'); continue
        d = [i for i in range(n) if not same(a['plots'][t][i], b['plots'][t][i])]
        if d: np += 1; chk(False, f'{ds}: "{t}" differs on {len(d)} bars, first bar {d[0]}: {a["plots"][t][d[0]]} vs {b["plots"][t][d[0]]}')
    nna = sum(1 for t in SHIP for v in b['plots'].get(t, []) if not same(v, None))
    al = [(x.get('type'), x.get('title'), x.get('message'), x.get('bar_index'), x.get('time')) for x in a['alerts']]
    bl = [(x.get('type'), x.get('title'), x.get('message'), x.get('bar_index'), x.get('time')) for x in b['alerts']]
    ex = ''
    if draw:
        al, nc, nz = r153(al); ex = f' (R-153 texts expected on {nc} alertcondition events and {nz} zone lines of class 9)'
        chk(nc > 0, f'{ds}: class 9 fired, so the R-153 text rule is exercised')
    chk(np == 0, f'{ds}: {la} vs {lb}: the {len(SHIP)} shipped plots equal on all {n} bars ({nna} non-na values)' + ('' if np == 0 else f' — NO: {np} plots differ or are missing'))
    chk(al == bl, f'{ds}: {la} vs {lb}: the {len(bl)} alert events equal{ex}' + ('' if al == bl else f' — NO: {len(al)} vs {len(bl)} alerts'))
    if draw:
        chk(a.get('drawings') == b.get('drawings'), f'{ds}: {la} vs {lb}: the final drawings equal (' + ', '.join(f'{k} {len(v)}' for k, v in (b.get('drawings') or {}).items()) + ')')
for ds in ('NQ60', 'ES5'):
    A, B = load(os.path.join(D, f'idA_{ds}.json')), load(os.path.join(D, f'idB_{ds}.json'))
    cmp(A, B, 'S20a', 'S20b', ds, True)
    del A
    cp = os.path.join(MR, f'unmod_{ds}_s0.json')
    if not os.path.isfile(cp): chk(False, f'{ds}: no milestone run {cp}'); continue
    C = load(cp)
    C['plots'] = {t: C['plots'][t] for t in SHIP if t in C['plots']}
    cmp(B, C, 'S20b', 'hooked copy + probe', ds, False)
sys.exit(1 if bad else 0)
PY
fi

echo "== B10 R-96 exact titles on the milestone's unmodified runs (start_point_check.load_run) =="
MSD=${T5_MS_DIR:-$SCR/t5_ms_S20}
$PY $P5/t5/r96_check.py $MSD/runs/unmod_NQ60_s0.json $MSD/runs/unmod_ES5_s0.json --data $DATA/NQ_1h.csv.gz $DATA/ES_5m.csv.gz --contract apex/validation/stress/contracts/apex.json \
  --spc apex/APEX_TESTS/phase6/tools --json $OUT/S20_r96.json || rc=1

echo "S20 BEHAVIOURAL (S20a + S20b): $([ $rc -eq 0 ] && echo PASS || echo FAIL)"
exit $rc
