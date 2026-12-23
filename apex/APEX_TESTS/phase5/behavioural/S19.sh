#!/usr/bin/env bash
# S19 behavioural acceptance (BUILD_PLAN S19 "M26 Debug, the random-level baseline, invariants"; ARCH §3.1 row 26, §4.2
# E17, §6.2, §6.4, §13.1 Debug, §13.4, §16.3, §18; §20.2 R-5, R-7, R-8, R-70, R-91, R-106, R-113, R-142, R-147; the
# carry-forward brief briefs/S19.md). Run by step_gate.sh 19 from the repository root. probes/s19_m26_probe.pine is
# appended to every run (run_pinets.mjs --append): it plots M26's counters, the swept-key memory, the event codes per
# side beside the bar's own SHOCK / displacement flags, the baseline's float count and the live drawing counts.
# Not here (STEP_LOG S19 lists each as NOT RUN): the hold row against dol_hold_eval.py on every bar (blocked on S17b: the
# replay does not exist, brief item 30); a TradingView compile (no TradingView access in this session).
#   B1 static: debugOn = viewIn == "Debug"; the swept-key memory read and written only under debugOn; RC_SHOCK / RC_DISP
#      defined and never written to a Liq's rc; the insertion-time vMerge loop gone (R-70: counted at E7 from pRef); the
#      baseline input OFF by default and gated by Debug; REQ_CALLS equal to the script's request.* calls; one table.new
#      per fixed position (<= 4; the Debug dashboard alone at middle_right); the E7 comment keeps the asserts; no
#      never-shown word (EV, Kelly, VaR, EDGE, ETA|hit, live PoT, marker, ledger, verdict, killzone, oscillator) in a
#      string literal; no bgcolor() call; log.info only inside the E17 Debug branch.
#   B2 Debug runs with the baseline on (NQ 1h 3,000 bars and full history, ES 5m, GC 1h and BTC 1h 3,000 bars): every
#      invariant counter 0 on the last bar (1, 2, shared keys, 3, code 13 strict, 4, 5, 6, bad state); the dashboard at
#      middle_right with its 12 rows in order, each row ending in a tag, "%" only in the range row's f_fmtR form, no
#      banned word; its invariants row equal to the probe; tables <= 4, lines / labels / boxes <= 400, polylines <= 8;
#      the swept-key memory <= 20,001 and the map equal to its queue; the log ring <= 64; the baseline <= 10,122 floats.
#   B3 the event codes: on every engine bar with a selected event, RC_SHOCK is set exactly when the bar's TR >= 3·A′ and
#      RC_DISP exactly when its body >= 1.2·A′ at body / range >= 0.6; codes are 0 on a side without an event; at least
#      one SHOCK event is seen over the five runs (non-vacuous).
#   B4 Clean and Detailed (NQ 1h 3,000 bars): the swept-key memory stays 0 on every bar, no log entry, no middle_right
#      table, the baseline holds no float although its input is on; the engine is the same as in Debug: the counters
#      other than invariant 1 and the two target plots equal the Debug run's on every bar.
set -u
P5=apex/APEX_TESTS/phase5; VP=apex/validation/pine; DATA=apex/validation/data; PINE=apex/APEX_ULTIMATE.pine
PROBE=$P5/probes/s19_m26_probe.pine
SCR=${SCR:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
W=${S19_DIR:-$SCR/s19}; mkdir -p "$W"
fail=0

echo "## B1 static"
python3 -I - "$PINE" <<'PY' || fail=1
import re, sys
src = open(sys.argv[1], encoding='utf-8').read()
lines = src.split('\n')
bad = 0
def chk(cond, msg):
    global bad
    print(('PASS ' if cond else 'FAIL ') + msg)
    bad += 0 if cond else 1
def code(line):
    # the line without its // comment (outside string literals)
    out, q = [], None
    i = 0
    while i < len(line):
        c = line[i]
        if q:
            out.append(c)
            if c == '\\': out.append(line[i + 1] if i + 1 < len(line) else ''); i += 2; continue
            if c == q: q = None
        elif c in '"\'':
            q = c; out.append(c)
        elif line.startswith('//', i):
            break
        else:
            out.append(c)
        i += 1
    return ''.join(out)
def lits(line):
    return re.findall(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'', code(line))
L = [code(x) for x in lines]
chk(any(re.match(r'^bool\s+debugOn\s*=\s*viewIn\s*==\s*"Debug"', x) for x in L), 'debugOn = viewIn == "Debug"')
sk = [i for i, x in enumerate(L) if re.search(r'sweptKeys\.(put|contains|remove)|sweptQ\.(push|shift)', x)]
def gated(i):
    # an enclosing line (by indentation, walking up) or the line itself names debugOn
    if 'debugOn' in L[i]: return True
    ind = len(L[i]) - len(L[i].lstrip())
    for j in range(i - 1, max(0, i - 40), -1):
        s = L[j]
        if not s.strip(): continue
        jd = len(s) - len(s.lstrip())
        if jd < ind:
            if 'debugOn' in s: return True
            ind = jd
    return False
chk(len(sk) >= 4 and all(gated(i) for i in sk), f'swept-key memory read / written only under debugOn ({len(sk)} sites)')
chk(bool(re.search(r'^const int RC_SHOCK\s*=\s*33554432', src, re.M)) and bool(re.search(r'^const int RC_DISP\s*=\s*67108864', src, re.M)), 'RC_SHOCK 2^25 and RC_DISP 2^26 defined')
rcw = [i + 1 for i, x in enumerate(L) if re.search(r'\.rc\s*[:+|]?=.*RC_(SHOCK|DISP)', x)]
chk(not rcw, 'RC_SHOCK / RC_DISP never written to a Liq rc' + ('' if not rcw else f': lines {rcw}'))
chk('sameCls' not in src, 'the insertion-time vMerge loop is gone (R-70)')
chk(bool(re.search(r'^bool\s+baseIn\s*=\s*input\.bool\(false, "Random-Level Baseline \(Debug\)"', src, re.M)) and bool(re.search(r'^bool blOn = baseIn and debugOn', src, re.M)), 'baseline input OFF by default, active only in Debug')
nreq = sum(len(re.findall(r'\brequest\.\w+\(', x)) for x in L)
m = re.search(r'^const int\s+REQ_CALLS\s*=\s*(\d+)', src, re.M)
chk(m is not None and int(m.group(1)) == nreq, f'REQ_CALLS {m.group(1) if m else None} = request.* calls {nreq}')
pos = [re.search(r'table\.new\((position\.\w+)', x).group(1) for x in L if re.search(r'table\.new\(', x)]
chk(len(pos) <= 5 and len(set(pos)) == len(pos) and pos.count('position.middle_right') == 1, 'table.new positions distinct, <= 5 (R-166), one middle_right: ' + ', '.join(pos))
chk(re.search(r'S20\s+(//\s*)?removes no assert', src) is not None, 'the E7 comment keeps the asserts (S20 removes none)')
banCS = re.compile(r'\bEV\b|\bVaR\b|EDGE ✓|ETA\|hit|live PoT')
ban = re.compile(r'Kelly|\bmarker|ledger|verdict|killzone|oscillator|\bedge\b|accuracy|win rate|\bstrong\b', re.I)
hits = []
for i, x in enumerate(lines):
    for a, b in lits(x):
        t = a or b
        if ban.search(t) or banCS.search(t): hits.append((i + 1, t[:60]))
chk(not hits, 'no never-shown word in a string literal' + ('' if not hits else ': ' + repr(hits[:5])))
chk(not any(re.search(r'\bbgcolor\(', x) for x in L), 'no bgcolor() call (no background fill)')
li = [i for i, x in enumerate(L) if 'log.info(' in x]
chk(len(li) == 1 and gated(li[0]), f'log.info only under debugOn ({len(li)} call)')
sys.exit(1 if bad else 0)
PY

run() { # name data tf symbol bars extra...
  local n=$1 d=$2 tf=$3 sym=$4 bars=$5; shift 5
  local key; key=$(cat $PINE $PROBE "$VP/run_pinets.mjs" $DATA/$d | sha256sum | cut -c1-16)"_${bars}_$*"
  if [ -f "$W/$n.json" ] && [ "$(cat "$W/$n.key" 2>/dev/null)" = "$key" ]; then echo "  reuse $n"; return 0; fi
  local b=(); [ "$bars" != full ] && b=(--bars "$bars")
  node $VP/run_pinets.mjs --script $PINE --data $DATA/$d --tf $tf --symbol $sym "${b[@]}" --drawings --quiet --append $PROBE "$@" --out "$W/$n.json" > "$W/$n.log" 2>&1 \
    && echo "$key" > "$W/$n.key" && echo "  ran $n" || { echo "  run $n failed: $(tail -3 "$W/$n.log")"; return 1; }
}
DBG='{"viewIn":"Debug","baseIn":true}'
echo "## runs"
run NQ60_dbg NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs "$DBG" || fail=1
run NQ60_dbgF NQ_1h.csv.gz 60 NQ full --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs "$DBG" || fail=1
run ES5_dbg ES_5m.csv.gz 5 ES 3000 --inputs "$DBG" || fail=1
run GC60_dbg GC_1h.csv.gz 60 GC 3000 --agg session --lower $DATA/GC_5m.csv.gz@5 --inputs "$DBG" || fail=1
run BTC60_dbg BTC_1h.csv.gz 60 BTC 3000 --lower $DATA/BTC_15m.csv.gz@15 --inputs "$DBG" || fail=1
run NQ60_cln NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"baseIn":true}' || fail=1
run NQ60_det NQ_1h.csv.gz 60 NQ 3000 --agg session --lower $DATA/NQ_5m.csv.gz@5 --inputs '{"viewIn":"Detailed","baseIn":true}' || fail=1

echo "## B2-B4"
python3 -I - "$W" <<'PY' || fail=1
import json, os, re, sys
W = sys.argv[1]
bad = 0
def chk(cond, msg):
    global bad
    print(('PASS ' if cond else 'FAIL ') + msg)
    bad += 0 if cond else 1
def load(n): return json.load(open(os.path.join(W, n + '.json'), encoding='utf-8'))
def alive(d, k): return [o for o in (d.get('drawings') or {}).get(k, []) if not o.get('_deleted')]
def last(p):
    for v in reversed(p):
        if v is not None: return v
    return None
INV = ['p19 c1', 'p19 c2', 'p19 cDup', 'p19 c3', 'p19 c13', 'p19 c4', 'p19 c5', 'p19 c6', 'p19 cBad']
ROWS = ['gate (a) ', 'calibration ', 'dq ', '▲ event ', '▼ event ', 'range ', 'hold ', 'invariants ', 'objects ', '▲ first, of races', 'baseline ', 'log ']
BAN = re.compile(r'\bEV\b|\bVaR\b|EDGE|\bETA|PoT|(?i:kelly|marker|ledger|verdict|killzone|oscillator|\bedge\b|accuracy|win rate|\bstrong\b)')
RC_SHOCK, RC_DISP = 33554432, 67108864
shockSeen = dispSeen = 0
for n in ['NQ60_dbg', 'NQ60_dbgF', 'ES5_dbg', 'GC60_dbg', 'BTC60_dbg']:
    d = load(n); p = d['plots']
    nb = len(p['p19 nEng'])
    inv = {k: last(p[k]) for k in INV}
    chk(all(v == 0 for v in inv.values()) and last(p['p19 nEng']) > 0, f'{n}: {nb} bars, {last(p["p19 nEng"])} engine bars, invariant counters all 0 {inv} (later pairs {last(p["p19 cLater"])}, watch evictions {last(p["p19 cEvict"])}, reported)')
    T = alive(d, 'tables'); mr = [t for t in T if t['position'].endswith('middle_right')]
    cnt = {k: len(alive(d, k)) for k in ('lines', 'labels', 'boxes', 'polylines', 'tables')}
    chk(cnt['tables'] <= 4 and cnt['lines'] <= 400 and cnt['labels'] <= 400 and cnt['boxes'] <= 400 and cnt['polylines'] <= 8, f'{n}: drawings within §16.3 / §13.4 caps {cnt}')
    chk(max(v or 0 for v in p['p19 tables']) <= 4 and max(v or 0 for v in p['p19 lines']) <= 400 and max(v or 0 for v in p['p19 labels']) <= 400 and max(v or 0 for v in p['p19 boxes']) <= 400 and max(v or 0 for v in p['p19 polylines']) <= 8, f'{n}: live drawing counts within the caps on every bar')
    sq, sk = p['p19 sweptQ'], p['p19 sweptKeys']
    chk(max(v or 0 for v in sq) <= 20001 and all(a == b for a, b in zip(sq, sk)) and last(sq) > 0, f'{n}: swept-key memory <= 20,001 on every bar, map = queue (last {last(sq)})')
    chk(max(v or 0 for v in p['p19 log']) <= 64 and last(p['p19 log']) > 0, f'{n}: log ring <= 64 (last {last(p["p19 log"])})')
    bf = max(v or 0 for v in p['p19 blFloats'])
    chk(0 < bf <= 10122 and last(p['p19 blN']) > 0, f'{n}: baseline <= 10,122 floats (max {bf}), {last(p["p19 blN"])} origins scored')
    if len(mr) != 1:
        chk(False, f'{n}: one Debug table at middle_right ({len(mr)})'); continue
    cells = mr[0]['cells']
    rows = [(r[0] or {}).get('text', '') if r else '' for r in cells]
    tips = [(r[0] or {}).get('tooltip', '') if r else '' for r in cells]
    chk(len(rows) == 12 and all(rows[i].startswith(ROWS[i]) for i in range(12)), f'{n}: dashboard rows in order: ' + ' | '.join(x[:18] for x in rows))
    chk(all(re.search(r'\[[KRL][0-9]?(?:·[KRL][0-9]?)*\]$', x) for x in rows), f'{n}: every row ends in a tag')
    pct = [i for i, x in enumerate(rows) if '%' in x]
    pctOk = all(i == 5 for i in pct) and all(re.fullmatch(r'\d+% \[\d+–\d+\] · n \d+', m) for m in re.findall(r'\d+%[^·|]*· n \d+', rows[5])) and rows[5].count('%') == len(re.findall(r'\d+% \[\d+–\d+\] · n \d+', rows[5]))
    chk(pctOk and not any('%' in t for t in tips), f'{n}: "%" only in the range row, f_fmtR form ({rows[5].count("%")})')
    bw = [(i, BAN.search(x).group(0)) for i, x in enumerate(rows + tips) if BAN.search(x)]
    chk(not bw, f'{n}: no banned word in the dashboard' + ('' if not bw else f': {bw[:4]}'))
    nums = [int(x) for x in re.findall(r'(?:1|2|3|4|5|6): (\d+)', rows[7])]
    m13 = re.search(r'code 13 strict (\d+)', rows[7]); mdup = re.search(r'shared keys (\d+)', rows[7]); mbs = re.search(r'bad state (\d+)', rows[7])
    tab = [nums[0], nums[1], int(mdup.group(1)), nums[2], int(m13.group(1)), nums[3], nums[4], nums[5], int(mbs.group(1))] if len(nums) == 6 and m13 and mdup and mbs else None
    chk(tab == [inv[k] for k in INV], f'{n}: invariants row = probe ({tab})')
    mb = re.search(r'baseline shown targets reached within \d+ bars (\d+)/(\d+) · random levels at the same distance ([\d.]+)/(\d+)', rows[10])
    # S19 review: the reached count k and the random-level sum E are outcome readouts on real data; the log states only
    # that they are consistent (k <= n, E <= n, n = the probe's), never their values (card L972's DATA_TOUCH / DEV-73 rule)
    chk(mb is not None and int(mb.group(2)) == last(p['p19 blN']) and int(mb.group(1)) <= int(mb.group(2)) and float(mb.group(3)) <= int(mb.group(2)) and mb.group(4) == mb.group(2), f'{n}: baseline row consistent with the probe (n = {mb.group(2) if mb else "?"} origins; k and E not printed)' if mb else f'{n}: baseline row {rows[10][:40]}')
    # B3 event codes
    e = p['p19 engBar']; sh, dp = p['p19 shock'], p['p19 disp']
    viol = []
    for i in range(nb):
        if e[i] != 1: continue
        for q in (0, 1):
            to, cd = p[f'p19 eTo{q}'][i], int(p[f'p19 eCode{q}'][i] or 0)
            if not to:
                if cd != 0: viol.append((i, q, 'code without event'))
                continue
            if bool(cd & RC_SHOCK) != (sh[i] == 1) or bool(cd & RC_DISP) != (dp[i] == 1):
                viol.append((i, q, cd, sh[i], dp[i]))
            shockSeen += 1 if cd & RC_SHOCK else 0
            dispSeen += 1 if cd & RC_DISP else 0
    chk(not viol, f'{n}: RC_SHOCK / RC_DISP on every selected event agree with the bar' + ('' if not viol else f': {viol[:4]}'))
chk(shockSeen > 0 and dispSeen > 0, f'SHOCK seen on {shockSeen} and DISP on {dispSeen} selected events over the five runs (non-vacuous)')
# B4 Clean / Detailed against Debug
dD = load('NQ60_dbg'); pD = dD['plots']
for n in ['NQ60_cln', 'NQ60_det']:
    d = load(n); p = d['plots']
    chk(all((v or 0) == 0 for v in p['p19 sweptQ']) and all((v or 0) == 0 for v in p['p19 sweptKeys']), f'{n}: swept-key memory 0 on every bar')
    chk(all((v or 0) == 0 for v in p['p19 log']) and all((v or 0) == 0 for v in p['p19 blFloats']), f'{n}: no log entry, the baseline holds no float (input on, Debug off)')
    chk(not [t for t in alive(d, 'tables') if t['position'].endswith('middle_right')], f'{n}: no middle_right table')
    same = all(p[k] == pD[k] for k in ['p19 nEng'] + INV[1:] + ['p19 cLater', 'p19 cEvict', 'p19 eTo0', 'p19 eTo1', 'p19 eCode0', 'p19 eCode1', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'DOL side −1/0/+1 [K2·L4]'])
    chk(same, f'{n}: engine counters, event codes and the target plots equal the Debug run on every bar')
sys.exit(1 if bad else 0)
PY
[ -s "$W/NQ60_dbg.json" ] || fail=1
echo "B result: $([ $fail = 0 ] && echo PASS || echo FAIL)"
exit $fail
