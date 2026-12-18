#!/usr/bin/env bash
# S17 behavioural acceptance, S17a part (BUILD_PLAN S17 "M25 Clean view 'DOL only', colours, data window", split point
# "R-142/R-144 engine items, M04 protection, class 9 + DOL target objects + inputs + colours + v2 renderer removal (S17a) |
# data window + data-quality line + path/cone toggles + collisions + R-148 probe + synthetic / fixture acceptance (S17b)";
# ARCH §13.1-§13.6, §20.2 R-106 items 5 and 9, R-111, R-142-R-147; the carry-forward brief briefs/S17.md). Run by
# step_gate.sh 17 from the repository root. The S17b acceptance (dol_hold_eval.py replay (i), the synthetic gates, the
# planted PC-HOLD controls, FX-NQ5-1218, the label-line rebuild, the live-tick replay) is not here: STEP_LOG S17 lists it.
#   B1 static: the v2 renderer and plots, f_invalidation, showInv, n7Wait, tickVal, dqTV, N0-N19, CZ_BARS, czChSide are
#      gone; no "marker", "qualified" or "ledger" (any case) and no "BUY", "SELL" or "R:R" in any string literal; R-117's
#      Horizon sentence, R-147's mode text, the hysIn sentence and the alOn9 one-tick text are present; the ② defaults
#      (DOL target ON, every other toggle OFF; "Imbalance boxes (FVG / OB / iFVG)"); the ⑩ side colours (Green / Red
#      #00C853 / #FF1744 default, Blue / Red #2962FF); f_ghost's " [L1]"; the R-142 hold block reads no M03 / M08 / M13 /
#      M18 identifier and no Draw Score or K4 value (card "static check"; the grep is printed).
#   B2 the default chart is the DOL only (card behavioural bullet 1): with default inputs on NQ 1h (full), ES 5m (8,000
#      bars), BTC 1h (8,000 bars) and GC 1h (full), the objects alive at the end are exactly 1 line or 1 box plus 1
#      label, or only the grey no-target label; no table and no polyline (--drawings).
#   B3 the end label and tooltip of each B2 run: line 1 "DOL ▲ / ▼ <name>", line 2 "… ATR away [L2] · Draw Score n/100
#      (nearness vs recent targets, not a chance) [K2·L4]" or "DS — (rank warms up)", the last line "not a trade signal";
#      the tooltip carries R-94's, R-107's and R-109's sentences (R-109 once DS is warm), "formed … NY [L1] · age",
#      "Shown since", "Not a trade signal."; no "%" anywhere in either text unless with "[K4"; no BUY / SELL / stop / R:R /
#      edge / win rate / accuracy / marker / qualified / scenario colour.
#   B4 the data window: the 14 shipped titles in ARCH §13.6 order, each typed except "K4 gate on [—]"; DOL side in
#      {−1, 0, +1} on every bar; its non-zero share after bar 513 is reported (gate_steps.conf S17 note).
#   B5 the ② toggles with a renderer at S17 (other-side target, path, cone, bias table, liquidity map, ghosts, imbalance
#      boxes) all ON, NQ 1h 3,000 bars: the extra objects stay within ARCH §16.3's caps (R-106: labels <= 76, boxes <= 41,
#      lines <= 54, polylines <= 2) and the path / cone polylines are grey #8A8F98.
#   B6 the Blue / Red option colours the DOL objects #2962FF / #FF1744 (NQ 1h 3,000 bars).
set -u
P5=apex/APEX_TESTS/phase5; VP=apex/validation/pine; DATA=apex/validation/data; PINE=apex/APEX_ULTIMATE.pine
SCR=${SCR:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
W=${S17_DIR:-$SCR/s17b}; mkdir -p "$W"
fail=0
ok() { echo "PASS $*"; }
no() { echo "FAIL $*"; fail=1; }

echo "## B1 static"
python3 -I - "$PINE" <<'PY' || fail=1
import re, sys
src = open(sys.argv[1], encoding='utf-8').read()
lines = src.split('\n')
bad = 0
def chk(cond, msg):
    global bad
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: bad = 1
def lex(line):
    # (code without the comment, [string literals]) of one physical line
    out, lits, i, q, cur = [], [], 0, None, ''
    while i < len(line):
        ch = line[i]
        if q:
            if ch == '\\' and i + 1 < len(line):
                cur += line[i:i + 2]; i += 2; continue
            if ch == q:
                lits.append(cur); cur = ''; q = None; out.append(ch)
            else:
                cur += ch
        elif ch in '"\'':
            q = ch; out.append(ch)
        elif line.startswith('//', i):
            break
        else:
            out.append(ch)
        i += 1
    return ''.join(out), lits
code_lines, lits = [], []
for l in lines:
    c, ls = lex(l)
    code_lines.append(c); lits += ls
code = '\n'.join(code_lines)
for name in ['f_invalidation', 'showInv', 'n7Wait', 'tickVal', 'dqTV', 'CZ_BARS', 'czChSide', 'N_WARMUP', 'N_SCEN_LIVE', 'dolPriceOut', 'sweptPx']:
    chk(re.search(r'\b' + name + r'\b', code) is None, 'removed: ' + name)
for t in ['DOL Price', 'DOL Dist ATR [L2]', 'Swept DOL Price', '⊗ INVALIDATION']:
    chk(t not in lits, 'removed text ' + t)
hits = [x for x in lits if re.search(r'marker|qualified|ledger', x, re.I) or re.search(r'\bBUY\b|\bSELL\b|R:R', x)]
chk(not hits, 'no marker / qualified / ledger / BUY / SELL / R:R in string literals (' + str(len(lits)) + ' literals)' + ('' if not hits else ': ' + repr(hits[:5])))
for s in ['H counts chart bars, not clock time: on a chart with missing bars (for example a thin 1m chart) H bars span more time [L1]',
          "FAST: a target gives way after 1 bar to a much nearer one; BALANCED: after 2 bars. In tests on generated data, FAST's target was more often reached from the bar you look at, and BALANCED's targets were more often reached before being dropped [L4]",
          'The state is descriptive context, not a forecast; it does not change the DOL target.',
          'traded through by one tick (a zone: entered by one tick)']:
    chk(s in src, 'text present: ' + s[:60] + '…')
chk(not [x for x in lits if 'midpoint' in x], 'no midpoint reach wording in any string literal')
for pat, msg in [(r'showDOL\s*=\s*input\.bool\(true, "DOL target"', 'DOL target ON'),
                 (r'showOther\s*=\s*input\.bool\(false', 'other-side OFF'), (r'showPath\s*=\s*input\.bool\(false', 'path OFF'),
                 (r'showCone\s*=\s*input\.bool\(false', 'cone OFF'), (r'showTable\s*=\s*input\.bool\(false', 'bias table OFF'),
                 (r'showPool\s*=\s*input\.bool\(false', 'liquidity map OFF'), (r'showGhost\s*=\s*input\.bool\(false', 'ghosts OFF'),
                 (r'showIFVG\s*=\s*input\.bool\(false, "Imbalance boxes \(FVG / OB / iFVG\)"', 'imbalance boxes OFF, retitled'),
                 (r'sideColIn\s*=\s*input\.string\("Green / Red"', 'side colours Green / Red default'),
                 (r'#2962FF', 'Blue option'), (r'#00C853', 'green'), (r'#FF1744', 'red'),
                 (r'f_levelName\(lv\.kind, lv\.src, f_has\(lv\.rc, RC_BREAKER\)\) \+ " \[L1\]"', "f_ghost text ' [L1]'")]:
    chk(re.search(pat, src) is not None, msg)
i = src.index('// (5) the shown-target hold'); j = src.index('// (6) T', i)
blk = src[i:j]
k = src.index('f_holdCand(int sd) =>'); m = src.index('// ── M24 scope rules', k)
blk += src[k:m]
blk_code = '\n'.join(lex(l)[0] for l in blk.split('\n'))
forb = r'\b(s03s|s08|sStr|trState|trS|protH|protL|Ac|biasH|exeBias|htfBias|stfBias|sH|sS|sE|qH|qS|qE|dsUp|dsDn|dsDol|f_ds|reachUp|reachDn|k4On|k4HalfUp|k4HalfDn|pDispUp|pDispDn|vState|volume)\b'
found = sorted(set(re.findall(forb, blk_code)))
print('  hold-block grep: ' + forb)
chk(not found, 'R-142 hold reads no bias / structure / trend / DS / K4 identifier' + ('' if not found else ': ' + ', '.join(found)))
sys.exit(bad)
PY

run() { # name data tf symbol bars extra...
  local n=$1 d=$2 tf=$3 sym=$4 bars=$5; shift 5
  local key; key=$(cat $PINE "$VP/run_pinets.mjs" $DATA/$d | sha256sum | cut -c1-16)"_${bars}_$*"
  if [ -f "$W/$n.json" ] && [ "$(cat "$W/$n.key" 2>/dev/null)" = "$key" ]; then echo "  reuse $n"; return 0; fi
  local b=(); [ "$bars" != full ] && b=(--bars "$bars")
  node $VP/run_pinets.mjs --script $PINE --data $DATA/$d --tf $tf --symbol $sym "${b[@]}" --drawings --quiet "$@" --out "$W/$n.json" > "$W/$n.log" 2>&1 \
    && echo "$key" > "$W/$n.key" || { echo "  run $n failed: $(tail -3 "$W/$n.log")"; return 1; }
}
echo "## B2-B4 default runs"
run NQ60 NQ_1h.csv.gz 60 NQ full --agg session --lower $DATA/NQ_5m.csv.gz@5 || fail=1
run ES5 ES_5m.csv.gz 5 ES 8000 || fail=1
run BTC60 BTC_1h.csv.gz 60 BTC 8000 --lower $DATA/BTC_15m.csv.gz@15 || fail=1
run GC60 GC_1h.csv.gz 60 GC full --agg session --lower $DATA/GC_5m.csv.gz@5 || fail=1
echo "## B5 toggles on, B6 Blue / Red"
run NQ60_tog NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"showOther":true,"showPath":true,"showCone":true,"showTable":true,"showPool":true,"showGhost":true,"showIFVG":true}' || fail=1
run NQ60_blue NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"sideColIn":"Blue / Red"}' || fail=1

python3 -I - "$W" <<'PY' || fail=1
import json, re, sys, os
W = sys.argv[1]; bad = 0
def chk(c, m):
    global bad
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: bad = 1
SHIP = ['DOL side −1/0/+1 [K2·L4]', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'Dist ▲ ATR [L2]', 'Dist ▼ ATR [L2]',
        'Draw Score ▲ [K2·L4]', 'Draw Score ▼ [K2·L4]', 'Reach ▲ H [K4·L4, na until calibrated]', 'Reach ▼ H [K4·L4, na until calibrated]',
        'Range q10 at H [L2]', 'Range q90 at H [L2]', 'Range coverage [R]', 'Vol percentile [L2]', 'K4 gate on [—]']
R94 = "Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1]."
R107 = "The nearer liquidity, not a direction call: in a test on prior-day highs and lows, the day's close moved toward the nearer one about half the time (E3 H1b) [L4]"
R109 = "this target's reach prior ranks at or above"
BANNED = r'\bBUY\b|\bSELL\b|\bstop\b|R:R|\bedge\b|win rate|accuracy|marker|qualified|scenario colour'
def alive(d, k): return [o for o in (d.get('drawings') or {}).get(k, []) if not o.get('_deleted')]
for n in ['NQ60', 'ES5', 'BTC60', 'GC60']:
    d = json.load(open(os.path.join(W, n + '.json'), encoding='utf-8'))
    L, Ln, B, T, Pl = alive(d, 'labels'), alive(d, 'lines'), alive(d, 'boxes'), alive(d, 'tables'), alive(d, 'polylines')
    lb = L[0] if len(L) == 1 else None
    notgt = lb is not None and lb['text'].startswith('DOL: no target within 6 ATR [L2]')
    chk(not T and not Pl and len(L) == 1 and ((len(Ln) + len(B) == 1) or (notgt and len(Ln) + len(B) == 0)),
        f'{n}: default chart = DOL only (labels {len(L)}, lines {len(Ln)}, boxes {len(B)}, tables {len(T)}, polylines {len(Pl)})')
    titles = list(d['plots'])
    ship = [t for t in titles if not t.startswith('PARITY ')]
    chk(ship == SHIP, f'{n}: the 14 shipped data-window titles in ARCH §13.6 order ({len(ship)})')
    chk(all(re.search(r'\[(L\d|K\d|R\])', t) for t in ship if t != 'K4 gate on [—]'), f'{n}: every shipped title typed except K4 gate on [—]')
    side = d['plots'][SHIP[0]]
    chk(all(v in (-1, 0, 1) for v in side), f'{n}: DOL side in {{-1, 0, +1}} on every bar')
    tail = side[513:]
    nz = sum(1 for v in tail if v != 0)
    ch = sum(1 for a, b in zip(side, side[1:]) if a != b)
    print(f'  {n}: DOL side non-zero share after bar 513 = {nz}/{len(tail)} = {nz / max(1, len(tail)):.4f}; side changes {ch}')
    if lb and not notgt:
        tx, tp = lb['text'].split('\n'), lb.get('tooltip') or ''
        chk(re.match(r'^DOL [▲▼] \S', tx[0]) is not None, f'{n}: line 1 "{tx[0]}"')
        chk(re.match(r'^\d+\.\d ATR away \[L2\] · (Draw Score \d+/100 \(nearness vs recent targets, not a chance\) \[K2·L4\]|DS — \(rank warms up\))$', tx[1]) is not None, f'{n}: line 2 "{tx[1]}"')
        chk(tx[-1] == 'not a trade signal', f'{n}: last line "not a trade signal"')
        chk(R94 in tp and R107 in tp and 'Shown since ' in tp and tp.endswith('Not a trade signal.') and re.search(r'formed .* NY \[L1\] · age [\d,]+ bars \[L2\]', tp) is not None,
            f'{n}: tooltip carries R-94, R-107, formed / age, Shown since, Not a trade signal.')
        chk(('Draw Score —' in lb['text'] or 'DS —' in lb['text']) or R109 in tp, f'{n}: R-109 sentence once DS is warm')
        for t in (lb['text'], tp):
            chk(all('[K4' in seg for seg in t.split('\n') if '%' in seg), f'{n}: "%" only with K4')
            chk(re.search(BANNED, t) is None, f'{n}: no banned word')
        col = lb['textcolor'].upper()
        chk(col in ('#00C853', '#FF1744'), f'{n}: label colour {col} is the default side colour')
d = json.load(open(os.path.join(W, 'NQ60_tog.json'), encoding='utf-8'))
cnt = {k: len(alive(d, k)) for k in ['labels', 'lines', 'boxes', 'polylines', 'tables']}
chk(cnt['labels'] <= 76 and cnt['boxes'] <= 41 and cnt['lines'] <= 54 and cnt['polylines'] <= 2, f'B5 toggles on: {cnt} within the §16.3 caps (76 / 41 / 54 / 2)')
chk(all(p.get('line_color', '#8A8F98').upper().startswith('#8A8F98') for p in alive(d, 'polylines')), 'B5 path / cone polylines grey #8A8F98')
d = json.load(open(os.path.join(W, 'NQ60_blue.json'), encoding='utf-8'))
L = alive(d, 'labels')
cols = {l['textcolor'].upper()[:7] for l in L}
chk(bool(cols) and cols <= {'#2962FF', '#FF1744', '#7D8799'}, f'B6 Blue / Red: label colours {sorted(cols)}')
sys.exit(bad)
PY
[ $fail = 0 ] && echo "RESULT: PASS (S17a behavioural)" || echo "RESULT: FAIL"
exit $fail
