#!/usr/bin/env bash
# S17 behavioural acceptance, S17a part (BUILD_PLAN S17 "M25 Clean view 'DOL only', colours, data window", split point
# "R-142/R-144 engine items, M04 protection, class 9 + DOL target objects + inputs + colours + v2 renderer removal (S17a) |
# data window + data-quality line + path/cone toggles + collisions + R-148 probe + synthetic / fixture acceptance (S17b)";
# ARCH §13.1-§13.6, §20.2 R-106 items 5 and 9, R-111, R-142-R-147; the carry-forward brief briefs/S17.md). Run by
# step_gate.sh 17 from the repository root. B7-B13 (added at S17b, 2026-12-20) are the S17b acceptance: dol_hold_eval.py
# replay (i) and causes, the synthetic gates, the planted PC-HOLD controls, the label-line rebuild and string scans,
# FX-NQ5-1218 and the live-tick replay (listed below B6).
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
#   B4 the data window: the 15 shipped titles in ARCH §13.6 order, each typed except "K4 gate on [—]"; DOL side in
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
          r"When may a much nearer target replace the one you see? FAST: after 1 bar. BALANCED: after 2 bars. LOCK: never; the target stays until price reaches it, it disappears or it gets more than 6.6 ATR away.\nTested on 5-minute Nasdaq 100 and S&P 500 prices: BALANCED changed the target 14 times per 100 bars, and 56 of 100 targets were reached before they were dropped. LOCK: 5 times, and 70 of 100. But LOCK's target is often farther away: price touched it within 60 bars from 58 of 100 bars, BALANCED's from 70. Neither wins more trades [L4]",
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
SHIP = ['DOL side −1/0/+1 [K2·L4]', 'DOL price [L1]', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'Dist ▲ ATR [L2]', 'Dist ▼ ATR [L2]',
        'Draw Score ▲ [K2·L4]', 'Draw Score ▼ [K2·L4]', 'Reach ▲ H [K4·L4, na until calibrated]', 'Reach ▼ H [K4·L4, na until calibrated]',
        'Range q10 at H [L2]', 'Range q90 at H [L2]', 'Range coverage [R]', 'Vol percentile [L2]', 'K4 gate on [—]']
R94 = "Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1]."
R107 = "The nearer liquidity, not a direction call: in a test on prior-day highs and lows, the day's close moved toward the nearer one about half the time [L4]"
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
    chk(ship == SHIP, f'{n}: the 15 shipped data-window titles in ARCH §13.6 order ({len(ship)})')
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
# B5b (S17b; card "tooltip string scans": §9.2, the cap note, R-110): the one path-end label with path and cone on
pe = [l for l in alive(d, 'labels') if l.get('text', '').startswith('no-drift scenario · not a forecast')]
chk(len(pe) == 1, f'B5b one path-end label ({len(pe)})')
if pe:
    t, tp = pe[0]['text'], pe[0].get('tooltip', '')
    chk('\n80% range' in t and t.rstrip().endswith('[L2]'), 'B5b text: the path line, then the 80% range line tagged [L2]')
    chk(tp.startswith('Scenario, not a forecast'), 'B5b tooltip: the path sentence first')
    chk('past coverage on this chart, not a promise' in tp, 'B5b tooltip: the §9.2 sentence')
    chk("The range is learned from this chart's own history" in tp, 'B5b tooltip: R-110 (EP-7) sentence')
    cap = [x for x in tp.split('\n') if 'out of sample, the 80% range' in x]
    chk(len(cap) == 1 and t.count('·') >= 2, f'B5b the cap note (NQ 1h: CME cap on) once in the tooltip and its status words on the band line ({len(cap)})')
    chk(re.search(BANNED, t + tp) is None, 'B5b no banned word')
d = json.load(open(os.path.join(W, 'NQ60_blue.json'), encoding='utf-8'))
L = alive(d, 'labels')
cols = {l['textcolor'].upper()[:7] for l in L}
chk(bool(cols) and cols <= {'#2962FF', '#FF1744', '#7D8799'}, f'B6 Blue / Red: label colours {sorted(cols)}')
sys.exit(bad)
PY
# ── S17b (BUILD_PLAN S17 "DOL accuracy fix" acceptance; ARCH §20.2 R-142-R-150; briefs/S17.md items 19-23, 29-30) ─────
# Runs reuse $S17B_DIR (default $SCR/s17bb) by a key over the script, the probes, run_pinets.mjs, the data, the bar count
# and the extra arguments; a cold run takes several hours (ES 5m one at a time: about 8 GB each).
#   B7  unit tests: tools/test_dol_hold_eval.py; t5/test_mk_controls.py TestHOLDS TestHOLD1.
#   B8  planted controls PC-HOLD2..PC-HOLD8 (mk_controls.py; PC-HOLD8 added by the S17b review) with
#       probes/S17_hold_probe.pine on synthetic walk 1 (walks 2-4 for any control that passes walk 1): each must FAIL
#       replay (i) with a verdict (a replay that crashes or cannot read the run is a harness failure, not a detection);
#       the unmodified copy must equal the .pine.
#   B9  replay (i) and causes on the 4 walks (BALANCED), the 4 FAST walks (N_HOLD 1), NQ 1h, ES 5m (8,000), BTC 1h
#       (8,000), GC 1h. Real files: these structural checks only, no rate (DATA_TOUCH; DEV-73).
#   B10 the synthetic gates (R-149): BALANCED means gated, the S16 file and FAST reported.
#   B11 the label rebuild and string scans (dol_hold_eval.py labels; probes S17_hold + S17_text, input hTxt): NQ 1h 3,000
#       bars, ES 5m 8,000 (slot words vs slotMin), NQ 1h skip 1,000 (formed / age / first-bar sentence), walk 1 4,000
#       bars default (EMPTY events), with an empty volume column, and with a current event list; NQ 1h 700 bars default,
#       with tfWarn (Scalping, auto-fit off) and with hFell (Horizon "5 (Custom style)") (brief item 22).
#   B12 FX-NQ5-1218 (a)-(i) (dol_hold_eval.py fixture / fx).
#   B13 the live-tick text replay (tools/live_text_replay.mjs, ES 5m, 8 live bars x 4 ticks, window 1,200; ARCH §15 rule 8:
#       no change on a live update, nor from the previous close to the first live tick, without "live · provisional")
#       and its planted control (the label distance read live; must FAIL).
PY=${PY:-python3}
W2=${S17B_DIR:-$SCR/s17bb}; mkdir -p "$W2/ctl" "$W2/walks" "$W2/fx"
HE=$P5/tools/dol_hold_eval.py
HP=$P5/probes/S17_hold_probe.pine; TP=$P5/probes/S17_text_probe.pine; GP=$P5/probes/S16_hold_score_probe.pine
runh() { # name script probes(comma) data tf symbol bars extra...
  local n=$1 s=$2 p=$3 d=$4 tf=$5 sym=$6 bars=$7; shift 7
  local PP ap=() q key b=()
  IFS=, read -ra PP <<< "$p"; for q in "${PP[@]}"; do ap+=(--append "$q"); done
  key=$(cat "$s" "${PP[@]}" "$VP/run_pinets.mjs" "$d" | sha256sum | cut -c1-16)"_${bars}_$*"
  if [ -f "$W2/$n.json" ] && [ "$(cat "$W2/$n.key" 2>/dev/null)" = "$key" ]; then echo "  reuse $n"; return 0; fi
  [ "$bars" != full ] && b=(--bars "$bars")
  node --max-old-space-size=12000 $VP/run_pinets.mjs --script "$s" "${ap[@]}" --data "$d" --tf "$tf" --symbol "$sym" "${b[@]}" "$@" --out "$W2/$n.json" > "$W2/$n.log" 2>&1 \
    && echo "$key" > "$W2/$n.key" && echo "  ran $n" || { echo "  run $n failed: $(tail -3 "$W2/$n.log")"; return 1; }
}
echo "## B7 unit tests"
$PY -I $P5/tools/test_dol_hold_eval.py > "$W2/ut_hold.txt" 2>&1 && ok "test_dol_hold_eval.py ($(grep -o 'Ran [0-9]* tests' "$W2/ut_hold.txt"))" || no "test_dol_hold_eval.py: $(tail -3 "$W2/ut_hold.txt")"
$PY -I $P5/t5/test_mk_controls.py TestHOLDS TestHOLD1 > "$W2/ut_ctl.txt" 2>&1 && ok "test_mk_controls.py TestHOLDS TestHOLD1 ($(grep -o 'Ran [0-9]* tests' "$W2/ut_ctl.txt"))" || no "test_mk_controls.py: $(tail -3 "$W2/ut_ctl.txt")"
echo "## walks (checks/r142_dol_hold_sim.py --write-csv)"
if [ ! -f "$W2/walks/synthetic_walk_5m_seed4.csv" ]; then
  $PY -I apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.py --write-csv "$W2/walks" > "$W2/walks.log" 2>&1 || no "walk generation"
fi
WK=$W2/walks/synthetic_walk_5m_seed
echo "## B8 planted controls PC-HOLD2..PC-HOLD8"
$PY -I $P5/t5/mk_controls.py --base $PINE --out "$W2/ctl" --controls PC-HOLD2,PC-HOLD3,PC-HOLD4,PC-HOLD5,PC-HOLD6,PC-HOLD7,PC-HOLD8 > /dev/null || no "mk_controls"
cmp -s "$W2/ctl/unmod.pine" $PINE && ok "unmodified copy = $PINE" || no "unmodified copy differs from $PINE"
for c in 2 3 4 5 6 7 8; do
  det=""
  for sd in 1 2 3 4; do
    runh c${c}_w$sd "$W2/ctl/hold$c.pine" $HP $WK$sd.csv 5 NQ full || { fail=1; break; }
    $PY -I $HE replay "$W2/c${c}_w$sd.json" > "$W2/c${c}_w$sd.replay.txt" 2>&1; rc=$?
    if [ $rc = 1 ] && head -1 "$W2/c${c}_w$sd.replay.txt" | grep -q ': FAIL · '; then det=$sd; break; fi
    [ $rc = 0 ] || { no "PC-HOLD$c walk $sd: replay did not give a verdict: $(tail -2 "$W2/c${c}_w$sd.replay.txt" | cut -c1-200)"; break; }
  done
  [ -n "$det" ] && ok "PC-HOLD$c FAILS replay (i) on walk $det: $(head -1 "$W2/c${c}_w$det.replay.txt" | sed 's/.*json: //' | cut -c1-200)" || no "PC-HOLD$c passes replay (i) on every walk"
done
echo "## B9 replay (i) and causes"
for sd in 1 2 3 4; do
  runh w$sd $PINE $HP $WK$sd.csv 5 NQ full || fail=1
  runh fast_w$sd $PINE $HP $WK$sd.csv 5 NQ full --inputs '{"modeIn":"FAST"}' || fail=1
  runh s16_w$sd $P5/snapshots/S16.pine $GP $WK$sd.csv 5 NQ full || fail=1
done
runh NQ60 $PINE $HP $DATA/NQ_1h.csv.gz 60 NQ full --agg session --lower $DATA/NQ_5m.csv.gz@5 || fail=1
runh GC60 $PINE $HP $DATA/GC_1h.csv.gz 60 GC full --agg session --lower $DATA/GC_5m.csv.gz@5 || fail=1
runh BTC60 $PINE $HP $DATA/BTC_1h.csv.gz 60 BTC 8000 --lower $DATA/BTC_15m.csv.gz@15 || fail=1
runh ES5 $PINE $HP $DATA/ES_5m.csv.gz 5 ES 8000 || fail=1
for n in w1 w2 w3 w4 NQ60 ES5 BTC60 GC60 fast_w1 fast_w2 fast_w3 fast_w4; do
  nh=2; case $n in fast_*) nh=1;; esac
  r=$($PY -I $HE replay "$W2/$n.json" --nhold $nh 2>&1 | head -1)
  echo "$r" | grep -q ": PASS" && ok "$n replay: ${r#*json: }" || no "$n replay: $r"
  r=$($PY -I $HE causes "$W2/$n.json" --nhold $nh 2>&1)
  echo "$r" | grep -q '"verdict": "PASS"' && ok "$n causes: $(echo "$r" | sed 's/.*"fails"/"fails"/' | cut -c1-160)" || no "$n causes: $(echo "$r" | cut -c1-400)"
done
echo "## B10 synthetic gates (R-149; four walks, means)"
$PY -I $HE gates --runs $W2/w1.json,$W2/w2.json,$W2/w3.json,$W2/w4.json --s16 $W2/s16_w1.json,$W2/s16_w2.json,$W2/s16_w3.json,$W2/s16_w4.json \
  --fast $W2/fast_w1.json,$W2/fast_w2.json,$W2/fast_w3.json,$W2/fast_w4.json > "$W2/gates.txt" 2>&1
gr=$?; grep -v '^BALANCED {\|^S16 {\|^FAST {' "$W2/gates.txt" | sed 's/^/  /'
[ $gr = 0 ] && ok "synthetic gates" || no "synthetic gates (see $W2/gates.txt)"
echo "## B11 label rebuild and string scans"
TX="$HP,$TP"
head -4001 ${WK}1.csv > "$W2/fx/walk1_4000.csv"
awk -F, 'NR==1{print;next}{print $1","$2","$3","$4","$5","}' "$W2/fx/walk1_4000.csv" > "$W2/fx/walk1_4000_novol.csv"
runh txNQ60 $PINE $TX $DATA/NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"hTxt":true}' || fail=1
runh txES5 $PINE $TX $DATA/ES_5m.csv.gz 5 ES 8000 --inputs '{"hTxt":true}' || fail=1
runh txNQskip $PINE $TX $DATA/NQ_1h.csv.gz 60 NQ full --skip 1000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"hTxt":true}' || fail=1
runh txWdef $PINE $TX "$W2/fx/walk1_4000.csv" 5 NQ full --inputs '{"hTxt":true}' || fail=1
runh txWnovol $PINE $TX "$W2/fx/walk1_4000_novol.csv" 5 NQ full --inputs '{"hTxt":true}' || fail=1
runh txWcur $PINE $TX "$W2/fx/walk1_4000.csv" 5 NQ full --inputs '{"hTxt":true,"Event List":"2024-06-03 14:30 A"}' || fail=1
runh txsmoke $PINE $TX $DATA/NQ_1h.csv.gz 60 NQ 700 --inputs '{"hTxt":true}' || fail=1
runh txTF $PINE $TX $DATA/NQ_1h.csv.gz 60 NQ 700 --inputs '{"hTxt":true,"autoFit":false,"styleIn":"Scalping"}' || fail=1
runh txHF $PINE $TX $DATA/NQ_1h.csv.gz 60 NQ 700 --inputs '{"hTxt":true,"hIn":"5 (Custom style)"}' || fail=1
for n in txNQ60 txES5 txNQskip txWdef txWnovol txWcur txsmoke txTF txHF; do
  r=$($PY -I $HE labels "$W2/$n.json" 2>&1); echo "$r" > "$W2/$n.labels.json"
  echo "$r" | grep -q '"verdict": "PASS"' && ok "$n labels: $(echo "$r" | grep -o '"counts": {[^}]*}' | cut -c1-330)" || no "$n labels: $(echo "$r" | cut -c1-600)"
done
$PY -I - "$W2" <<'PY' || fail=1
import json, os, sys
sys.path.insert(0, 'apex/APEX_TESTS/phase5/tools')
import dol_hold_eval as E
W = sys.argv[1]; bad = 0
def chk(c, m):
    global bad
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: bad = 1
def dq_lines(n):
    r = E.Run(os.path.join(W, n + '.json')); r.load_cols(E.H_TITLES + E.T_TITLES)
    tx = E.texts(r); row = {int(b): i for i, b in enumerate(r.c['h bix']) if b is not None}
    out = {}
    for b, (lab, tip) in tx.items():
        i = row[b]
        out[b] = ([x for x in lab.split('\n') if x[:1] in '○◐●'], r.c['t warm'][i], r.c['t slotMin'][i])
    return out
# ES 5m: from bar 513 the slot words carry k = slotMin (labels() checks each bar); never "<n>/513" with n > 513
o = dq_lines('txES5')
sl = sorted((b, v[0]) for b, v in o.items() if b >= 513 and any('volatility slots' in x for x in v[0]))
over = [b for b, v in o.items() if any(x.startswith('○ warming ') and int(x.split()[2].split('/')[0]) > 513 for x in v[0])]
chk(not over, f'ES 5m: no "<n>/513" with n > 513 ({len(over)} bars)')
print(f'  ES 5m: bars from 513 with the slot words: {len(sl)}' + (f' (bars {sl[0][0]}-{sl[-1][0]}, first {sl[0][1]})' if sl else ''))
# walk 1, 4,000 bars: EMPTY events -> "◐ event risk unknown [L1]" once volatility is warm; an empty volume column ->
# "◐ volume unavailable [L1]"; a current list -> no data-quality line after warm-up
for n, want in (('txWdef', '◐ event risk unknown [L1]'), ('txWnovol', '◐ volume unavailable [L1]'), ('txWcur', None)):
    o = dq_lines(n)
    warm = [b for b, v in o.items() if v[1] and not any(x.startswith('○') for x in v[0])]
    got = {tuple(o[b][0]) for b in warm}
    exp = {(want,)} if want else {()}
    chk(bool(warm) and got == exp, f'{n}: after warm-up the data-quality line is {want!r} on all {len(warm)} bars (seen {sorted(got)[:3]})')
# item 22: tfWarn (chart 1h above the Scalping EXE 5m, auto-fit off) and hFell (Horizon "5 (Custom style)" under Day
# Trading) show their lines on every target label; the default NQ 1h fixture shows neither
for n, word, want in (('txTF', '⚠ chart TF above the execution TF', True), ('txHF', '⚠ Horizon ', True),
                      ('txsmoke', '⚠ ', False)):
    r = E.Run(os.path.join(W, n + '.json')); tx = E.texts(r)
    tg = [l for l, t in tx.values() if l.startswith('DOL ▲') or l.startswith('DOL ▼')]
    k = sum(1 for l in tg if word in l)
    chk(bool(tg) and (k == len(tg) if want else k == 0), f'{n}: {word.strip()!r} on {k} of {len(tg)} target labels')
# skip 1,000: labels() checks "formed ... · age" on every target bar and the first-bar sentence exactly when formT < firstBarTime
lb = json.load(open(os.path.join(W, 'txNQskip.labels.json'), encoding='utf-8'))
print(f"  NQ 1h skip 1,000: target bars {lb['counts']['targets']}, with the first-bar sentence {lb['counts']['first_bar']}")
chk(lb['counts']['first_bar'] > 0, 'NQ 1h skip 1,000: the first-bar sentence occurs (a target formed before the first bar)')
sys.exit(bad)
PY
if grep -n 'firstBarTime' $PINE | grep -v '^[0-9]*:\s*//' | grep -qE 'plot\(|fxReg'; then no "firstBarTime in a plot or §13 register expression"; else ok "firstBarTime appears in no plot() and no §13 register expression (R-69)"; fi
echo "## B12 FX-NQ5-1218"
for v in a b c; do $PY -I $HE fixture --variant $v --out "$W2/fx/fx1218$v.csv" > "$W2/fx/marks_$v.json" || no "fixture $v"; done
runh fxa17 $PINE $TX "$W2/fx/fx1218a.csv" 5 NQ full --inputs '{"hTxt":true}' || fail=1
runh fxa16 $P5/snapshots/S16.pine $GP "$W2/fx/fx1218a.csv" 5 NQ full || fail=1
runh fxb17 $PINE $TX "$W2/fx/fx1218b.csv" 5 NQ full --inputs '{"hTxt":true}' || fail=1
runh fxc17 $PINE $TX "$W2/fx/fx1218c.csv" 5 NQ full --inputs '{"hTxt":true}' || fail=1
$PY -I $HE fx --a17 "$W2/fxa17.json" --a16 "$W2/fxa16.json" --b17 "$W2/fxb17.json" --c17 "$W2/fxc17.json" --marks "$W2/fx" --csv-a "$W2/fx/fx1218a.csv" > "$W2/fx_report.json" 2>&1
$PY -I - "$W2/fx_report.json" <<'PY' || fail=1
import json, sys
R = json.load(open(sys.argv[1], encoding='utf-8')); bad = 0
for k in ('bias', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i'):
    v = R[k]; good = v.get('ok')
    gated = k != 'a'                         # (a) documents the S16 defect; it is recorded, not gated
    brief = {x: y for x, y in v.items() if x not in ('rows', 'ok') and not isinstance(y, dict)}
    print(('PASS ' if good else ('FAIL ' if gated else 'NOTE ')) + f'FX ({k}) ' + json.dumps(brief, ensure_ascii=False, default=str)[:420])
    if gated and not good: bad = 1
for row in R['i']['rows']:
    print('   (i)', json.dumps(row, ensure_ascii=False, default=str)[:300])
sys.exit(bad)
PY
echo "## B13 live-tick text replay"
lk=$(cat $PINE $P5/tools/live_text_replay.mjs "$VP/run_pinets.mjs" | sha256sum | cut -c1-16)
if [ -f "$W2/live_es5.json" ] && [ "$(cat "$W2/live_es5.key" 2>/dev/null)" = "$lk" ]; then echo "  reuse live_es5"; else
  node --max-old-space-size=8000 $P5/tools/live_text_replay.mjs --script $PINE --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 \
    --live-bars 8 --ticks 4 --live-window 1200 --out "$W2/live_es5.json" > "$W2/live_es5.log" 2>&1 && echo "$lk" > "$W2/live_es5.key"
fi
grep -q '"pass": true' "$W2/live_es5.json" 2>/dev/null && ok "live-tick replay: $(head -1 "$W2/live_es5.log" | cut -c1-240)" || no "live-tick replay: $(head -3 "$W2/live_es5.log" | cut -c1-300)"
# planted control: the label's distance reads the live bar (+0.1 ATR while unconfirmed); the replay must FAIL it
mkdir -p "$W2/livectl"
sed 's|t += "\\n" + f_fmtNum(lv.dAtr, "0.0", "ATR") + " away \[|t += "\\n" + f_fmtNum(lv.dAtr + (barstate.isconfirmed ? 0.0 : 0.1), "0.0", "ATR") + " away [|' $PINE > "$W2/livectl/live_bad.pine"
if cmp -s $PINE "$W2/livectl/live_bad.pine"; then no "live control: the anchor did not apply"; else
  bk=$(cat "$W2/livectl/live_bad.pine" $P5/tools/live_text_replay.mjs "$VP/run_pinets.mjs" | sha256sum | cut -c1-16)
  if [ -f "$W2/livectl/live_bad.json" ] && [ "$(cat "$W2/livectl/live_bad.key" 2>/dev/null)" = "$bk" ]; then echo "  reuse live_bad"; else
    node --max-old-space-size=6000 $P5/tools/live_text_replay.mjs --script "$W2/livectl/live_bad.pine" --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES \
      --bars 3000 --live-bars 2 --ticks 4 --live-window 1200 --out "$W2/livectl/live_bad.json" > "$W2/livectl/live_bad.log" 2>&1
    [ $? = 1 ] && echo "$bk" > "$W2/livectl/live_bad.key"
  fi
  grep -q '"pass": false' "$W2/livectl/live_bad.json" 2>/dev/null && ok "live control (label distance read live) FAILS: $(head -1 "$W2/livectl/live_bad.log" | cut -c1-200)" || no "live control passes or did not run: $(head -2 "$W2/livectl/live_bad.log" | cut -c1-300)"
fi
[ $fail = 0 ] && echo "RESULT: PASS (S17a + S17b behavioural)" || echo "RESULT: FAIL"
exit $fail
