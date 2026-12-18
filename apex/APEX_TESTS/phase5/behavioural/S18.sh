#!/usr/bin/env bash
# S18 behavioural acceptance, S18a part (BUILD_PLAN S18 "M25 Classic DOL look and Detailed layers", split point "Classic
# table + zone (S18a) | Detailed layers (S18b)"; ARCH §13.2, §13.4, §16.3; §20.2 R-106 items 4 and 7, R-108, R-111,
# R-142-R-147; the carry-forward brief briefs/S18.md items 2-12). Run by step_gate.sh 18 from the repository root.
# Not here (STEP_LOG S18a lists each as NOT RUN, blocked on S17b, brief item 44): the zone target = the shown (side, key)
# of S17's R-142 replay on every bar, FX-NQ5-1218 in Classic (R-145 bars, "swept ✓" on class 9's bars), the R-111
# non-standard-chart run (PineTS has no Heikin Ashi / Renko chart type) and a light-background run (no chart colour).
#   B1 static: tablePosIn, f_pos, f_shortName, f_tgtName and G_TABLE are gone; effTable = classic or showTable and
#      effIFVG = classic or showIFVG; showTable / showIFVG are greyed by the Classic look; every table.new names a
#      distinct fixed position and the bias table is top_right (§13.4); the core at transparency 10, the tether from the
#      last confirmed bar through f_x, the zone on dolLv; ARCH R-145's sentence, R-146's line 2, R-108's last line; no
#      "marker", "qualified", "ledger", "BUY", "SELL" or "R:R" in any string literal.
#   B2 the default chart is still the DOL only (NQ 1h, 3,000 bars): 1 line or 1 box plus 1 label, no table, no polyline.
#   B3 the Classic DOL look on NQ 1h and GC 1h (full history; card acceptance, brief item 12): exactly 1 table
#      (top_right, 2 x 4, "Timeframe" | "Bias", §13.2's values, colours and tooltips, the other side in the header
#      tooltip), 1 zone box (dashed, border 75, fill 92), 6 lines (glow widths 10 / 7 / 4 / 2 at 90 / 80 / 60 / 30, a
#      white core of width 1 at 10, a dashed tether), 1 label, <= 3 iFVG boxes, no polyline; the label "Target: <name>",
#      R-146's line 2, "not a trade signal" last, "%" only with K4, no banned word, the side colour #39FF14 / #FF1744
#      matching the last bar's "DOL side"; R-145's sentence in the tooltip exactly when >= 2 table rows name the side
#      opposite the target. On a no-target end bar: the grey no-target label and the table only.
#   B4 the Classic look with every ② toggle on (NQ 1h, 3,000 bars): within ARCH §16.3's caps (labels <= 54, boxes <= 41,
#      lines <= 76, polylines <= 2), still exactly 1 table.
#   B5 the ② bias table in the APEX look (NQ 1h, 3,000 bars): 1 table at top_right beside the APEX DOL objects (R-106:
#      the toggle works in every view and look).
set -u
P5=apex/APEX_TESTS/phase5; VP=apex/validation/pine; DATA=apex/validation/data; PINE=apex/APEX_ULTIMATE.pine
SCR=${SCR:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
W=${S18_DIR:-$SCR/s18a}; mkdir -p "$W"
fail=0

echo "## B1 static"
python3 -I - "$PINE" <<'PY' || fail=1
import re, sys
src = open(sys.argv[1], encoding='utf-8').read()
bad = 0
def chk(cond, msg):
    global bad
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: bad = 1
def lex(line):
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
for l in src.split('\n'):
    c, ls = lex(l); code_lines.append(c); lits += ls
code = '\n'.join(code_lines)
for name in ['tablePosIn', 'f_pos', 'f_shortName', 'f_tgtName', 'G_TABLE']:
    chk(re.search(r'\b' + name + r'\b', code) is None, 'removed: ' + name)
chk(re.search(r'bool\s+effTable\s*=\s*classic or showTable', code) is not None, 'effTable = classic or showTable (R-106 over §13.2)')
chk(re.search(r'bool\s+effIFVG\s*=\s*classic or showIFVG', code) is not None, 'effIFVG = classic or showIFVG')
for t in ['showTable', 'showIFVG']:
    chk(re.search(t + r'\s*=\s*input\.bool\(false, "[^"]*", group = G_SHOW, active = lookIn != "Classic DOL look"', src) is not None, t + ' OFF and greyed by the Classic look')
pos = re.findall(r'table\.new\((position\.\w+)', code)
chk(len(pos) == len(set(pos)) and 'position.top_right' in pos, 'table.new positions distinct and fixed: ' + ', '.join(pos))
chk(re.search(r'table\.new\(f_', code) is None, 'no table position from a function or input')
chk('color.new(color.white, 10)' in code and 'color.new(color.white, 15)' not in code, 'Classic core at transparency 10')
chk(re.search(r'line\.new\(f_x\(xConf\), cConf, xR, dolLv\.price', code) is not None, 'tether from the last confirmed bar through f_x to dolLv')
chk(re.search(r'if classic and showDOL and stdChart and not na\(dolLv\)', code) is not None, 'Classic zone on dolLv, standard charts only (R-111)')
R145 = "The bias table shows past structure, not a forecast. In our tests, higher-timeframe agreement did not reliably change which level price reached, and not every chart and timeframe mix was tested [L4]."
chk(any(R145 in x for x in lits), "ARCH R-145's sentence present")
chk(any('/100 (nearness, not a chance) [' in x for x in lits), "R-146's Classic line 2")
chk(any(x == '\\nnot a trade signal' for x in lits), "R-108's last line")
hits = [x for x in lits if re.search(r'marker|qualified|ledger', x, re.I) or re.search(r'\bBUY\b|\bSELL\b|R:R', x)]
chk(not hits, 'no marker / qualified / ledger / BUY / SELL / R:R in string literals (' + str(len(lits)) + ' literals)' + ('' if not hits else ': ' + repr(hits[:5])))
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
CL='{"lookIn":"Classic DOL look"}'
echo "## runs"
run NQ60_def NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 || fail=1
run NQ60_cl NQ_1h.csv.gz 60 NQ full --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs "$CL" || fail=1
run GC60_cl GC_1h.csv.gz 60 GC full --agg session --lower $DATA/GC_5m.csv.gz@5 --inputs "$CL" || fail=1
run NQ60_cl_tog NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"lookIn":"Classic DOL look","showOther":true,"showPath":true,"showCone":true,"showPool":true,"showGhost":true}' || fail=1
run NQ60_tbl NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"showTable":true}' || fail=1

python3 -I - "$W" <<'PY' || fail=1
import json, re, sys, os
W = sys.argv[1]; bad = 0
def chk(c, m):
    global bad
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: bad = 1
def alive(d, k): return [o for o in (d.get('drawings') or {}).get(k, []) if not o.get('_deleted')]
def load(n): return json.load(open(os.path.join(W, n + '.json'), encoding='utf-8'))
R145 = "The bias table shows past structure, not a forecast. In our tests, higher-timeframe agreement did not reliably change which level price reached, and not every chart and timeframe mix was tested [L4]."
BANNED = r'\bBUY\b|\bSELL\b|\bstop\b|R:R|\bedge\b|win rate|accuracy|marker|qualified|scenario colour'
VALCOL = {'BULLISH': '#00C864', 'BEARISH': '#E63C3C'}
SIDE = 'DOL side −1/0/+1 [K2·L4]'

def table_rows(t, n):
    # returns [(tf label, value)] for the three rows; checks §13.2's header, colours and tooltips
    cells = t['cells']
    chk(t['position'] == 'top_right' and t['rows'] == 4 and t['columns'] == 2, f'{n}: table top_right 2 x 4 ({t["position"]}, {t["columns"]} x {t["rows"]})')
    chk(cells[0][0] and cells[0][0]['text'] == 'Timeframe' and cells[0][1] and cells[0][1]['text'] == 'Bias', f'{n}: header Timeframe | Bias')
    chk(t['bgcolor'].upper() == '#1B1F24' and t['frame_color'].upper() == '#303136' and t['border_color'].upper() == '#3A3C43'
        and (cells[0][0]['bgcolor'] or '').upper() == '#25272C', f'{n}: table colours body #1B1F24, frame #303136, grid #3A3C43, header #25272C')
    rows = []
    for r in range(1, 4):
        a, b = cells[r][0], cells[r][1]
        ok = a is not None and b is not None and b['text'] in ('BULLISH', 'BEARISH', 'NEUTRAL', 'N/A')
        chk(ok, f'{n}: row {r} "{a and a["text"]}" = "{b and b["text"]}"')
        if not ok: continue
        v, tp = b['text'], b['tooltip']
        if v in VALCOL:
            chk(b['text_color'].upper()[:7] == VALCOL[v], f'{n}: row {r} {v} colour {b["text_color"]}')
        if v == 'N/A':
            chk(tp.startswith('N/A: ') and tp.endswith('[L4]'), f'{n}: row {r} N/A tooltip')
        else:
            want = f'Confirmed swing structure on {a["text"]} as of the last completed {a["text"]} bar before the current one: {v}. Structure state, not a forecast. Structure states showed no directional skill in testing (E7) [L4].'
            chk(tp == want, f'{n}: row {r} tooltip is §13.2\'s sentence')
        rows.append((a['text'], v))
    return rows

print('## B2 default chart')
d = load('NQ60_def')
L, Ln, B, T, Pl = (alive(d, k) for k in ('labels', 'lines', 'boxes', 'tables', 'polylines'))
notgt = len(L) == 1 and L[0]['text'].startswith('DOL: no target within 6 ATR [L2]')
chk(not T and not Pl and len(L) == 1 and ((len(Ln) + len(B) == 1) or (notgt and len(Ln) + len(B) == 0)),
    f'NQ60_def: default chart = DOL only (labels {len(L)}, lines {len(Ln)}, boxes {len(B)}, tables {len(T)}, polylines {len(Pl)})')

print('## B3 Classic DOL look')
for n in ['NQ60_cl', 'GC60_cl']:
    d = load(n)
    L, Ln, B, T, Pl = (alive(d, k) for k in ('labels', 'lines', 'boxes', 'tables', 'polylines'))
    side = d['plots'][SIDE][-1]
    print(f'  {n}: last DOL side {side}; labels {len(L)}, lines {len(Ln)}, boxes {len(B)}, tables {len(T)}, polylines {len(Pl)}')
    chk(len(T) == 1 and not Pl, f'{n}: exactly 1 table, no polyline')
    rows = table_rows(T[0], n) if T else []
    hTp = T[0]['cells'][0][1]['tooltip'] if T and T[0]['cells'][0][1] else ''
    zone = [b for b in B if b['border_style'] == 'style_dashed']
    ifvg = [b for b in B if b['border_style'] != 'style_dashed']
    chk(len(ifvg) <= 3 and all(b['border_color'].upper()[:7] in ('#00B478', '#E63C3C') for b in ifvg), f'{n}: {len(ifvg)} iFVG boxes (<= 3, #00B478 / #E63C3C)')
    if side == 0:
        chk(len(L) == 1 and L[0]['text'].startswith('DOL: no target within 6 ATR [L2]') and not zone and not Ln, f'{n}: no target: the grey label and the table only')
        chk(hTp.startswith('No DOL target within 6 ATR [L2]'), f'{n}: header tooltip says no target')
        continue
    chk(len(zone) == 1 and len(Ln) == 6 and len(L) == 1, f'{n}: 1 zone box, 6 lines, 1 label (§16.3 Classic)')
    col = '#39FF14' if side == 1 else '#FF1744'
    if zone:
        z = zone[0]
        chk(z['border_color'].upper() == col + '40' and z['bgcolor'].upper() == col + '14', f'{n}: zone {col}, border 75 ({z["border_color"]}), fill 92 ({z["bgcolor"]})')
    glow = sorted([l for l in Ln if l['style'] == 'style_solid' and l['width'] > 1], key=lambda l: -l['width'])
    core = [l for l in Ln if l['style'] == 'style_solid' and l['width'] == 1]
    teth = [l for l in Ln if l['style'] == 'style_dashed']
    chk([l['width'] for l in glow] == [10, 7, 4, 2] and [l['color'].upper()[7:] for l in glow] == ['1A', '33', '66', 'B3']
        and all(l['color'].upper()[:7] == col for l in glow), f'{n}: glow widths 10 / 7 / 4 / 2 at 90 / 80 / 60 / 30 in {col}')
    chk(len(core) == 1 and core[0]['color'].upper() == '#FFFFFFE6', f'{n}: white core width 1 at 10')
    chk(len(teth) == 1 and teth[0]['color'].upper() == col + 'B3' and teth[0]['x2'] == glow[0]['x2'] if teth and glow else False, f'{n}: dashed tether in the side colour at 30 to the zone end')
    if not L: continue
    lb = L[0]; tx = lb['text'].split('\n'); tp = lb.get('tooltip') or ''
    chk(lb['textcolor'].upper()[:7] == col, f'{n}: label colour {lb["textcolor"]} = side colour of DOL side {side}')
    chk(abs(lb['y'] - glow[0]['y1']) < 1e-9 if glow else False, f'{n}: label at the target price')
    chk(re.match(r'^Target: \S', tx[0]) is not None, f'{n}: line 1 "{tx[0]}"')
    chk(re.match(r'^(Draw Score \d+/100 \(nearness, not a chance\) \[K2·L4\]|Draw Score — \(rank warms up\))$', tx[1]) is not None, f'{n}: line 2 "{tx[1]}"')
    chk(tx[-1] == 'not a trade signal', f'{n}: last line "not a trade signal"')
    for t in (lb['text'], tp):
        chk(all('[K4' in seg for seg in t.split('\n') if '%' in seg), f'{n}: "%" only with K4')
        chk(re.search(BANNED, t) is None, f'{n}: no banned word')
    opp = 'BULLISH' if side == -1 else 'BEARISH'
    nOpp = sum(1 for _, v in rows if v == opp)
    chk((R145 in tp) == (nOpp >= 2), f'{n}: R-145 sentence {"present" if R145 in tp else "absent"} with {nOpp} rows naming the opposite side')
    chk(hTp.startswith('DOL target: ' + ('▲ ' if side == 1 else '▼ ')) and '\nOther side: ' in hTp, f'{n}: header tooltip names the target and the other side')

print('## B4 Classic, every ② toggle on')
d = load('NQ60_cl_tog')
cnt = {k: len(alive(d, k)) for k in ['labels', 'lines', 'boxes', 'polylines', 'tables']}
chk(cnt['labels'] <= 54 and cnt['boxes'] <= 41 and cnt['lines'] <= 76 and cnt['polylines'] <= 2 and cnt['tables'] == 1, f'NQ60_cl_tog: {cnt} within §16.3 (labels 54, boxes 41, lines 76, polylines 2), 1 table')

print('## B5 bias table in the APEX look')
d = load('NQ60_tbl')
T, L = alive(d, 'tables'), alive(d, 'labels')
chk(len(T) == 1, f'NQ60_tbl: 1 table ({len(T)})')
if T: table_rows(T[0], 'NQ60_tbl')
chk(len(L) == 1 and not L[0]['text'].startswith('Target: '), 'NQ60_tbl: the APEX DOL label, not the Classic one')
sys.exit(bad)
PY
[ $fail = 0 ] && echo "RESULT: PASS (S18a behavioural)" || echo "RESULT: FAIL"
exit $fail
