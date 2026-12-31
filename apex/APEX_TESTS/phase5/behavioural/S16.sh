#!/usr/bin/env bash
# S16 behavioural acceptance, S16a and S16b B10 (BUILD_PLAN S16 "M24 DOL alerts", split point "alerts, the DOL side plot and the
# removals (S16a) | tools work and the milestone runs (S16b)"; ARCH §14, §4.2 E16; §20.2 R-106 items 6, 9, 12, R-111,
# R-113, R-122..R-141; VALIDATION_PLAN DEV-58; the carry-forward brief briefs/S16.md), run by step_gate.sh 16 from the
# repository root. The reference is ref/ref_s16_alerts.py (usage card ref_s16_alerts.md §7), written and verified
# independently of the .pine. The probe runs append probes/S10_t5_probe.pine and probes/S16_alert_probe.pine (R-132's
# 26 titles) and run with the S12P export hook OFF (exportS12, the default). PineTS keeps every series' history (about
# 0.5 MB per bar), so the runs go one or two at a time; a run whose script, probes, tool, arguments and data (SHA-256)
# are unchanged is reused from $S16_DIR (default $SCR/s16b).
#   B1 static: the R-106 removals (no v2 sweep / new-DOL / iFVG alert plumbing, no announcement ledger, no BUY / SELL
#      text, no marker state); the eight toggles of group ⑨ (only "DOL target reached" ON); the eight R-139
#      alertconditions; one bundled alert() per engine bar (freq_once_per_bar_close) and the provisional line
#      (freq_once_per_bar); R-111: classes 8-12 and 15 ANDed with stdChart at output and the chart-type words; R-113's
#      CAL_W line and tooltips; the lsEqIn tooltip reworded (no "edge"); "DOL side −1/0/+1 [K2·L4]" plots m17.czSide.
#   B2 the reference's unit tests, unchanged: unittest discover -p 'test_ref_s16*'.
#   B3 parity (card L731-737): on NQ 1h and ES 5m (full files), default toggles and V-ALERTS (all eight ON),
#      ref_s16_alerts.py probe --preset s16 --toggle all --require-pass (pass_exact and pass_literal on every class and
#      engine bar, 0 fires / held bits on non-engine rows, 0 Pine windows with a class on 4 of 5 engine bars, 0 unknown
#      keys for classes 9-12, "s16 engine" = nEng advancing, class 8's announced key) and scan (every bundle line's
#      template, suffix and wording; one bundle per bar; the provisional line; the alertconditions). The default runs
#      carry 0 class 8 lines (class 8 is OFF by default). The rate report (DEV-58) is printed per run.
#   B4 every alert event of the runs lies on a confirmed engine bar ("s16 engine" = 1), the provisional class excepted
#      (it never fires on a historical bar).
#   B5 "DOL side" ≠ 0 exactly where "DOL Price" is non-na, on the three G4 runs of this gate (out/S16_NQ60.json,
#      S16_ES5.json, S16_BTC60.json; skipped with a note when the gate ran with --skip-g4).
#   B6 class 13 (R-85, R-141): NQ 1h with the event list "2026-01-21 14:45 A" alerts class 13 on the bar closing
#      14:00 NY with the exact line, and parity holds with --events.
#   B7 class 14 per transition: once on the V-ALERTS run with the default EMPTY list (B3); never on a run with a
#      current list ("2026-12-31 10:00 B") and volume; on a copy of NQ 1h whose volume drops out (rows 1,200-1,299),
#      returns and drops out again (rows 1,700-1,799), exactly twice, each with the words "◐ volume unavailable [L1]"
#      in its suffix; parity on both.
#   B8 R-113: Custom 5,000 at H = 120 gives CAL_W 12,000 and CAL_WBLK 480 (a two-plot probe); Auto gives CAL_W =
#      H_WCAL (S12's value) at H = 60 and 120.
#   B9 the live approximation: repaint_test.mjs --mode live --live-bars 24 --ticks 3 --alerts --live-window 600 on NQ 1h (OFFLINE_TOOLCHAIN
#      T7; reported as an approximation): 0 confirmed-class alerts on unconfirmed ticks; the provisional class only with
#      "PROVISIONAL".
#   B10 (S16b; card L702, "Draw Score per R-61 and the ring class of R-94, in the hardened form"; R-94, R-102, R-104,
#      R-105; brief items 33, 35, 36) the Draw Score ring class and its control stage, run here as behavioural/S10.sh B6c
#      did (the gate log says so; gate_steps.conf field 13 holds the R-67 controls and PC-CZ1, which step_gate.sh's
#      milestone stage runs): t5/mk_controls.py builds PC-DS1 ... PC-DS6 in $S16_DS_DIR (default $SCR/s16_ds); each runs
#      with probes/S16_t5_probe.pine on the whole NQ_1h.csv.gz (skips 0, 250) and ES_5m.csv.gz (as "ES5F": skips 0,
#      1,000, 1,009), keyed as step_gate.sh keys its milestone runs; the unmodified copy's runs are the milestone's
#      (unmod_NQ60_s* and unmod_ES5_s* of $T5_MS_DIR, default $SCR/t5_ms_S16: the same script, probe and arguments,
#      checked by key). Then t5_eval.py dscontrols with R-104's DECL plan "NQ60:NQ/60/60:250;ES5F:ES/5/60:1000,1009"
#      (b derived, never passed): every DS control FAILS by its named clause and the unmodified copy PASSES every pair.
# The S16b milestone itself (R-67 controls with PC-CZ1, the target, DOL side, seed-law, tail-only, M20 and NOT RUN
# classes) is step_gate.sh's milestone stage on the S16 line of gate_steps.conf (field 5 = 1).
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; DATA=apex/validation/data; R=$P5/ref
PINE=apex/APEX_ULTIMATE.pine; T5P=$P5/probes/S10_t5_probe.pine; ALP=$P5/probes/S16_alert_probe.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYB=$SCR/apexvenv/bin/python; PY="$PYB -I"
D=${S16_DIR:-$SCR/s16b}; mkdir -p "$D"
rc=0
sha() { sha256sum "$1" | awk '{print $1}'; }
ok() { echo "  ok    $*"; }
bad() { echo "  FAIL  $*"; rc=1; }

# ---- cached PineTS run: run NAME DATAFILE -- run_pinets args (the probes appended) ----
run() {
  local name=$1 data=$2; shift 2
  local key; key=$(printf '%s\n' "$(sha $PINE)" "$(sha $T5P)" "$(sha $ALP)" "$(sha $VP/run_pinets.mjs)" "$(sha $data)" "$*" | sha256sum | awk '{print $1}')
  if [ -f "$D/$name.json" ] && [ "$(cat "$D/$name.key" 2>/dev/null)" = "$key" ]; then echo "  run $name: reused"; return 0; fi
  node --max-old-space-size=12000 $VP/run_pinets.mjs --script $PINE --append $T5P --append $ALP --data "$data" "$@" --out "$D/$name.json" > "$D/$name.log" 2>&1
  local e=$?; if [ $e -eq 0 ]; then echo "$key" > "$D/$name.key"; echo "  run $name: exit 0 ($(grep -o '"ms":[0-9]*' "$D/$name.json" | head -1))"
  else echo "  run $name: exit $e"; tail -3 "$D/$name.log" | sed 's/^/    | /'; fi
  return $e
}
VAL='"New DOL target":true,"DOL target reached":true,"Liquidity sweep":true,"Reclaim":true,"Accepted beyond":true,"Tier-A event ahead":true,"Data quality warning":true,"New iFVG":true'
NQ=(--tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
ES=(--tf 5 --symbol ES)

echo "== B1 static =="
SRC=$(sed 's://.*$::' $PINE)
for w in sweepAlert newDolEvent newIfvgEvent ifvgMsg sweepMsg annNow annPend lastAnnId evInH evPack f_evInH; do
  n=$(grep -cw "$w" <<< "$SRC"); [ "$n" -eq 0 ] && ok "removed: $w" || bad "$w still present ($n lines)"; done
n=$(grep -c '"[^"]*\b\(BUY\|SELL\|win rate\|accuracy\)\b[^"]*"' <<< "$SRC"); [ "$n" -eq 0 ] && ok "no BUY / SELL / win rate / accuracy text" || bad "$n string lines with BUY / SELL / win rate / accuracy"
n=$(grep -c 'input.bool(.*group = G_ALR' $PINE); [ "$n" -eq 8 ] && ok "group ⑨ has 8 toggles" || bad "group ⑨ has $n toggles (need 8)"
n=$(grep -c 'input.bool(true,.*group = G_ALR' $PINE); t=$(grep 'input.bool(true,.*group = G_ALR' $PINE | grep -c '"DOL target reached"')
{ [ "$n" -eq 1 ] && [ "$t" -eq 1 ]; } && ok "only \"DOL target reached\" is ON by default" || bad "default-ON toggles: $n (DOL target reached: $t)"
for c in 'alC8, "APEX DOL new target"' 'alC9, "APEX DOL target reached"' 'alC10, "APEX liquidity sweep"' 'alC11, "APEX reclaim"' 'alC12, "APEX accepted beyond"' 'alC13, "APEX tier-A event ahead"' 'alC14, "APEX data quality warning"' 'alC15, "APEX new iFVG"'; do
  grep -qF "alertcondition($c," $PINE && ok "alertcondition($c)" || bad "missing alertcondition($c)"; done
n=$(grep -c '^alertcondition(' $PINE); [ "$n" -eq 8 ] && ok "8 alertconditions" || bad "$n alertconditions (need 8)"
grep -q 'alert(alBundle, alert.freq_once_per_bar_close)' $PINE && ok "one bundled alert() per bar close" || bad "bundled alert() missing"
grep -q 'alert(sweepLiveMsg, alert.freq_once_per_bar)' $PINE && ok "provisional line freq_once_per_bar" || bad "provisional alert() missing"
# R-111: the class 8-12 and 15 flags are ANDed with stdChart at output; the chart-type words
for c in 8 9 10 11 12 15; do
  grep -q "alC$c *:= *.*stdChart" $PINE && ok "R-111: alC$c gated by stdChart" || bad "R-111: alC$c not gated by stdChart"; done
for c in 13 14; do
  grep "alC$c *:=" $PINE | grep -q stdChart && bad "R-111: alC$c must not be gated by stdChart" || ok "R-111: alC$c not gated"; done
grep -q '"● non-standard chart: DOL off \[L1\]"' $PINE && ok "R-111 chart-type words" || bad "R-111 chart-type words missing"
grep -q '^int    CAL_W    = wCalMode == "Custom" ? math.max(wCalIn, 100 \* H) : H_WCAL' $PINE && ok "R-113 CAL_W line" || bad "R-113 CAL_W line"
grep -q 'raised to 100 × the horizon when smaller (6,000 at 60 bars, 12,000 at 120), so that calibration blocks span at least 4 horizons.' $PINE && ok "R-113 wCalMode tooltip" || bad "R-113 wCalMode tooltip"
grep -q 'Custom calibration window, 5,000 to 20,000 bars; raised to 100 × the horizon when smaller.' $PINE && ok "R-113 wCalIn tooltip" || bad "R-113 wCalIn tooltip"
grep -q 'A chart swing or range boundary within 0.10 ATR of a live level on the same side merges into it.' $PINE && ok "lsEqIn tooltip reworded" || bad "lsEqIn tooltip not reworded"
grep -q '^plot(m17.czSide, "DOL side −1/0/+1 \[K2·L4\]"' $PINE && ok "DOL side plot" || bad "DOL side plot missing"

echo "== B2 reference unit tests =="
$PY -m unittest discover -s $R/tests -p 'test_ref_s16*' > "$D/unittest.txt" 2>&1 && ok "test_ref_s16*: $(tail -1 "$D/unittest.txt")" || { bad "test_ref_s16* failed"; tail -5 "$D/unittest.txt"; }

echo "== B3 parity and scan (NQ 1h, ES 5m full; default and V-ALERTS) =="
parity() {  # parity NAME TFMIN TEMPLATE [extra probe args, e.g. --events]; TEMPLATE = the symbol's session template (R-169 dates)
  local name=$1 tfm=$2 tpl=$3; shift 3
  $PY $R/ref_s16_alerts.py probe --harness "$D/$name.json" --preset s16 --toggle all --tf-minutes $tfm --sess-tpl $tpl --require-pass "$@" --out "$D/${name}_ref_s16.json" > "$D/${name}_ref.txt" 2>&1 \
    && ok "$name parity: $(head -1 "$D/${name}_ref.txt")" || { bad "$name parity"; head -5 "$D/${name}_ref.txt"; }
  sed -n 2p "$D/${name}_ref.txt" | sed 's/^/        rates: /'
  $PY $R/ref_s16_alerts.py scan --harness "$D/$name.json" --dq-title "s16 dqCode" --slot-title "s16 slotMin" > "$D/${name}_scan.json" 2>&1 \
    && ok "$name scan: $($PYB -c 'import json,sys; d=json.load(open(sys.argv[1])); print("messages", d["messages"], "per class", d["per_class"], "provisional", d["provisional"], "failing", d["failing"], "conditions", d["conditions"], "max bundles per bar", d["max_bundles_per_bar"])' "$D/${name}_scan.json" 2>/dev/null)" \
    || { bad "$name scan"; tail -20 "$D/${name}_scan.json"; }
}
run nq_def $DATA/NQ_1h.csv.gz "${NQ[@]}" || rc=1
run nq_val $DATA/NQ_1h.csv.gz "${NQ[@]}" --inputs "{$VAL}" || rc=1
run es_def $DATA/ES_5m.csv.gz "${ES[@]}" || rc=1
run es_val $DATA/ES_5m.csv.gz "${ES[@]}" --inputs "{$VAL}" || rc=1
for n in nq_def nq_val; do [ -f "$D/$n.json" ] && parity $n 60 CME; done
for n in es_def es_val; do [ -f "$D/$n.json" ] && parity $n 5 CME; done
for n in nq_def es_def; do
  [ -f "$D/$n.json" ] || continue
  c=$($PYB -c 'import json,sys; d=json.load(open(sys.argv[1])); print(sum(1 for a in d["alerts"] if a.get("type")=="alert" and "APEX DOL" in a["message"] and "new target" in a["message"]))' "$D/$n.json")
  [ "$c" -eq 0 ] && ok "$n: 0 class 8 lines with default toggles" || bad "$n: $c class 8 lines with default toggles"
done

echo "== B4 alerts on confirmed engine bars =="
for n in nq_def nq_val es_def es_val; do
  [ -f "$D/$n.json" ] || continue
  $PYB -c '
import json, sys
d = json.load(open(sys.argv[1])); e = d["plots"]["s16 engine"]
bad = [a for a in d["alerts"] if not a["message"].startswith("PROVISIONAL") and not e[a["bar_index"]]]
prov = sum(1 for a in d["alerts"] if a["message"].startswith("PROVISIONAL"))
print(len(d["alerts"]), len(bad), prov); sys.exit(1 if bad else 0)' "$D/$n.json" > "$D/${n}_b4.txt" 2>&1 \
    && ok "$n: every alert event (n, off-engine, provisional) = $(cat "$D/${n}_b4.txt")" || bad "$n: alert off an engine bar: $(cat "$D/${n}_b4.txt")"
done

echo "== B5 DOL side ≠ 0 exactly where DOL Price is non-na (G4 runs) =="
for g in NQ60 ES5 BTC60; do
  f=$OUT/S16_$g.json; [ -f "$f" ] || { echo "  note  $f absent (gate run with --skip-g4); not checked"; continue; }
  $PYB -c '
import json, sys
p = json.load(open(sys.argv[1]))["plots"]; s = p["DOL side −1/0/+1 [K2·L4]"]; q = p["DOL Price"]
m = [i for i in range(len(q)) if ((s[i] not in (None, 0)) != (q[i] is not None))]
print(len(q), len(m), m[:5]); sys.exit(1 if m else 0)' "$f" > "$D/b5_$g.txt" 2>&1 \
    && ok "$g: bars, mismatches = $(cat "$D/b5_$g.txt")" || bad "$g: DOL side vs DOL Price: $(cat "$D/b5_$g.txt")"
done

echo "== B6 class 13 fixture (2026-01-21 14:45 A) =="
I13=$($PYB -c '
import gzip, sys
from datetime import datetime, timezone
rows = gzip.open(sys.argv[1], "rt").read().splitlines()[1:]
t = datetime(2026, 1, 21, 19, 0, tzinfo=timezone.utc).timestamp() * 1000   # 14:00 NY (EST) = the bar opening 13:00 + 1h
for i, r in enumerate(rows):
    if float(r.split(",")[0]) >= t - 3600000: print(i); break' $DATA/NQ_1h.csv.gz)
EV='"Event List":"2026-01-21 14:45 A"'
run nq_c13 $DATA/NQ_1h.csv.gz "${NQ[@]}" --skip $((I13 - 900)) --bars $((I13 + 30)) --inputs "{$VAL,$EV}" || rc=1
if [ -f "$D/nq_c13.json" ]; then
  parity nq_c13 60 CME --events "2026-01-21 14:45 A"
  $PYB -c '
import json, sys
from datetime import datetime, timezone
d = json.load(open(sys.argv[1]))
hits = [(a["time"], l) for a in d["alerts"] if a.get("type") == "alert" for l in a["message"].split("\n") if "tier-A event ahead" in l]
want = "APEX tier-A event ahead · NQ1! 1h · tier A at 2026-01-21 14:45 NY [L1] · not a trade signal"
t0 = datetime(2026, 1, 21, 18, 0, tzinfo=timezone.utc).timestamp() * 1000   # the bar opening 13:00 NY, closing 14:00
okb = len(hits) == 1 and hits[0][0] == t0 and hits[0][1].startswith(want) and (hits[0][1] == want or hits[0][1].startswith(want + " · "))
print(len(hits), hits[:2]); sys.exit(0 if okb else 1)' "$D/nq_c13.json" > "$D/b6.txt" 2>&1 \
    && ok "class 13 once, on the bar closing 14:00 NY: $(cat "$D/b6.txt" | cut -c1-200)" || bad "class 13 fixture: $(cat "$D/b6.txt" | cut -c1-300)"
fi

echo "== B7 class 14 per transition =="
c14() { $PYB -c '
import json, sys
p = json.load(open(sys.argv[1]))["plots"]; m = p["s16 alMask"]
print(sum(1 for v in m if v and int(v) & 64))' "$1"; }
[ -f "$D/nq_val.json" ] && { n=$(c14 "$D/nq_val.json"); [ "$n" -eq 1 ] && ok "default EMPTY list: class 14 once" || bad "default EMPTY list: class 14 $n times (need 1)"; }
CUR='"Event List":"2026-12-31 10:00 B"'
run nq_cur $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 2200 --inputs "{$VAL,$CUR}" || rc=1
[ -f "$D/nq_cur.json" ] && { parity nq_cur 60 CME --events "2026-12-31 10:00 B"; n=$(c14 "$D/nq_cur.json"); [ "$n" -eq 0 ] && ok "current list and volume: class 14 never" || bad "current list and volume: class 14 $n times (need 0)"; }
VOLF=$D/NQ_1h_voldrop.csv.gz
$PYB -c '
import gzip, sys
src, dst = sys.argv[1], sys.argv[2]
L = gzip.open(src, "rt").read().splitlines(); out = [L[0]]
for i, r in enumerate(L[1:2201]):
    f = r.split(",")
    if 1200 <= i < 1300 or 1700 <= i < 1800: f[5] = "0"
    out.append(",".join(f))
with open(dst, "wb") as fh, gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as g:   # deterministic bytes (run cache key)
    g.write(("\n".join(out) + "\n").encode())' $DATA/NQ_1h.csv.gz "$VOLF"
run nq_vol "$VOLF" "${NQ[@]}" --inputs "{$VAL,$CUR}" || rc=1
if [ -f "$D/nq_vol.json" ]; then
  parity nq_vol 60 CME --events "2026-12-31 10:00 B"
  $PYB -c '
import json, sys
d = json.load(open(sys.argv[1])); m = d["plots"]["s16 alMask"]
bars = [i for i, v in enumerate(m) if v and int(v) & 64]
lines = [l for a in d["alerts"] if a.get("type") == "alert" for l in a["message"].split("\n") if l.startswith("APEX data quality warning")]
okb = len(bars) == 2 and 1200 <= bars[0] < 1300 and 1700 <= bars[1] < 1800 and all("volume unavailable" in l for l in lines) and len(lines) == 2
print(bars, lines[:2]); sys.exit(0 if okb else 1)' "$D/nq_vol.json" > "$D/b7.txt" 2>&1 \
    && ok "volume drop-out, return, drop-out: class 14 twice: $(cut -c1-260 "$D/b7.txt")" || bad "volume fixture: $(cut -c1-400 "$D/b7.txt")"
fi

echo "== B8 R-113 =="
CALP=$D/cal_probe.pine
printf '%s\n' 'plot(CAL_W, "b8 CAL_W", display = display.data_window)' 'plot(CAL_WBLK, "b8 CAL_WBLK", display = display.data_window)' 'plot(H_WCAL, "b8 H_WCAL", display = display.data_window)' 'plot(H, "b8 H", display = display.data_window)' > "$CALP"
b8() {  # b8 NAME INPUTS -> "CAL_W CAL_WBLK H_WCAL H" on the last bar
  node $VP/run_pinets.mjs --script $PINE --append "$CALP" --data $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 300 --inputs "$2" --out "$D/b8_$1.json" > "$D/b8_$1.log" 2>&1 || { echo "run failed"; return; }
  $PYB -c 'import json,sys; p=json.load(open(sys.argv[1]))["plots"]; print(*[p[t][-1] for t in ("b8 CAL_W","b8 CAL_WBLK","b8 H_WCAL","b8 H")])' "$D/b8_$1.json"; }
v=$(b8 c120 '{"Calibration Window":"Custom","Window Bars":5000,"Horizon":"120"}'); set -- $v
{ [ "${1:-}" = 12000 ] && [ "${2:-}" = 480 ]; } && ok "Custom 5,000 at H = 120: CAL_W 12000, CAL_WBLK 480 (H = ${4:-?})" || bad "Custom 5,000 at H = 120: CAL_W ${1:-?}, CAL_WBLK ${2:-?} (need 12000, 480)"
for h in 60 120; do v=$(b8 a$h "{\"Horizon\":\"$h\"}"); set -- $v
  [ -n "${1:-}" ] && [ "$1" = "${3:-x}" ] && ok "Auto at H = $h: CAL_W = H_WCAL = $1" || bad "Auto at H = $h: CAL_W ${1:-?} vs H_WCAL ${3:-?}"; done

echo "== B9 live approximation (reported; OFFLINE_TOOLCHAIN T7) =="
B9A=(--data $DATA/NQ_1h.csv.gz "${NQ[@]}" --live-window 600 --mode live --live-bars 24 --ticks 3 --alerts)
k9=$(printf '%s\n' "$(sha $PINE)" "$(sha $VP/repaint_test.mjs)" "$(sha $VP/run_pinets.mjs)" "${B9A[*]}" | sha256sum | awk '{print $1}')
if [ -f "$D/b9_live.json" ] && [ "$(cat "$D/b9_live.key" 2>/dev/null)" = "$k9" ]; then e=$(cat "$D/b9_live.exit"); echo "  run b9_live: reused"
else node $VP/repaint_test.mjs --script $PINE "${B9A[@]}" --out "$D/b9_live.json" > "$D/b9_live.txt" 2>&1; e=$?; echo $e > "$D/b9_live.exit"; echo "$k9" > "$D/b9_live.key"; fi
tail -8 "$D/b9_live.txt" | sed 's/^/  | /'
$PYB -c '
import json, sys
d = json.load(open(sys.argv[1]))
res = d.get("results", [])
lv = next((v for v in (res if isinstance(res, list) else res.values()) if isinstance(v, dict) and v.get("mode") == "live"), {})
al = lv.get("alerts", {}); sm = al.get("sample", [])
badc = sum(1 for v in lv.get("signals", {}).values() if v["confirmed_mismatches"] or v["bars_without_confirmed_update"])
uns = [e for e in sm if e.get("confirmed") is False and not str(e.get("message", "")).startswith("PROVISIONAL")]
print("pass", lv.get("pass"), "| signals with a confirmed mismatch", badc, "| alert events", al.get("events"), "| on unconfirmed ticks", al.get("on_unconfirmed_ticks"),
      "| unconfirmed non-PROVISIONAL in the sample of", len(sm), ":", len(uns))' "$D/b9_live.json" > "$D/b9.txt" 2>&1
echo "  note  live (exit $e): $(cut -c1-400 "$D/b9.txt") (approximation, reported; the report keeps a sample of 5 events, so the PROVISIONAL-only rule on unconfirmed ticks is read from the code path: the bundle and the alertconditions are set only inside the confirmed engine block)"

echo "== B10 Draw Score ring class and the DS control stage (R-94, R-104, R-105; S16b) =="
DSD=${S16_DS_DIR:-$SCR/s16_ds}; MSD=${T5_MS_DIR:-$SCR/t5_ms_S16}; T5P16=$P5/probes/S16_t5_probe.pine; mkdir -p "$DSD/runs"
RING="Draw Score ▲ [K2·L4]@Target ▲ price [L1]/PARITY S10 logitUp [K3·L4],Draw Score ▼ [K2·L4]@Target ▼ price [L1]/PARITY S10 logitDn [K3·L4]"
RTGT="Target ▲ price [L1],Target ▼ price [L1]"
b10=0
if $PY $P5/t5/mk_controls.py --base $PINE --out $DSD --controls PC-DS1,PC-DS2,PC-DS3,PC-DS4,PC-DS5,PC-DS6 > $DSD/build.txt 2>&1; then
  echo "  $(cat $DSD/build.txt)"
else cat $DSD/build.txt; b10=1; fi
# the run key of step_gate.sh's milestone stage: script, probe, tool, arguments and the SHA-256 of every data file
dsargs() { case "$1" in NQ60) echo "--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5" ;; *) echo "--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES" ;; esac; }
dskey() {  # dskey SCRIPT DATASET SKIP
  local da sk dsh=() a; da=$(dsargs "$2"); sk=$([ "$3" -gt 0 ] && echo "--skip $3")
  for a in $da; do [ -f "${a%@*}" ] && dsh+=("$(sha "${a%@*}")"); done
  printf '%s\n' "$(sha $1)" "$(sha $T5P16)" "$(sha $VP/run_pinets.mjs)" "$da $sk" "${dsh[@]}" | sha256sum | awk '{print $1}'; }
if [ $b10 -eq 0 ]; then
  # the unmodified copy: the milestone's runs (same script bytes, probe and arguments), checked by key
  for x in NQ60:NQ60:0 NQ60:NQ60:250 ES5F:ES5:0 ES5F:ES5:1000 ES5F:ES5:1009; do IFS=: read -r d md s <<< "$x"
    k=$(dskey $DSD/unmod.pine $d $s); src=$MSD/runs/unmod_${md}_s$s
    if [ -f $src.json ] && [ "$(cat $src.key 2>/dev/null)" = "$(dskey $MSD/unmod.pine $md $s)" ] && [ "$k" = "$(cat $src.key)" ] && grep -q '^OK PineTS' $src.log; then
      ln -sf $src.json $DSD/runs/unmod_${d}_s$s.json; echo "$k" > $DSD/runs/unmod_${d}_s$s.key; cp -f $src.log $DSD/runs/unmod_${d}_s$s.log
    else bad "unmodified run unmod_${md}_s$s missing or stale in $MSD (run step_gate.sh 16's milestone first)"; b10=1; fi; done
  pids=(); dsruns=()
  for v in ds1 ds2 ds3 ds4 ds5 ds6; do
    for d in $($PYB -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['variants'][sys.argv[2]]['datasets']))" $DSD/manifest.json $v); do
      SK="0 1000 1009"; [ $d = NQ60 ] && SK="0 250"
      for s in $SK; do o=$DSD/runs/${v}_${d}_s$s; k=$(dskey $DSD/$v.pine $d $s); dsruns+=("${v}_${d}_s$s")
        if [ -f $o.json ] && [ "$(cat $o.key 2>/dev/null)" = "$k" ] && grep -q '^OK PineTS' $o.log 2>/dev/null; then continue; fi
        rm -f $o.json $o.key
        ( NODE_OPTIONS=--max-old-space-size=11000 node $VP/run_pinets.mjs --script $DSD/$v.pine --append $T5P16 $(dsargs $d) $([ $s -gt 0 ] && echo "--skip $s") --out $o.json > $o.log 2>&1 && echo $k > $o.key ) & pids+=($!)
        if [ ${#pids[@]} -ge ${S16_DS_JOBS:-2} ]; then wait ${pids[0]} || b10=1; pids=("${pids[@]:1}"); fi
      done
    done
  done
  for p in "${pids[@]}"; do wait $p || b10=1; done
  echo "  ${#dsruns[@]} control-stage runs: $(cd $DSD/runs && for r in "${dsruns[@]}"; do grep -q '^OK PineTS' $r.log 2>/dev/null || echo "$r FAILED"; done | tr '\n' ' ')"
fi
if [ $b10 -eq 0 ]; then
  $PY $P5/t5/t5_eval.py dscontrols --manifest $DSD/manifest.json --runs $DSD/runs --data NQ60=$DATA/NQ_1h.csv.gz,ES5F=$DATA/ES_5m.csv.gz \
    --plan "NQ60:NQ/60/60:250;ES5F:ES/5/60:1000,1009" --ring "$RING" --targets "$RTGT" --within 120 --json $OUT/S16_dsctl.json > $OUT/S16_dsctl.txt 2>&1; e=$?
  sed 's/^/    /' $OUT/S16_dsctl.txt
  [ $e -eq 0 ] && ok "B10: every DS control FAILS by its named clause; the unmodified copy's ring class PASSES every pair" || { bad "B10: the DS control stage or the unmodified ring class (exit $e)"; }
else bad "B10: a control-stage build or run failed"; fi

echo "S16 BEHAVIOURAL (S16a + S16b B10): $([ $rc -eq 0 ] && echo PASS || echo FAIL)"
exit $rc
