# APEX ∞ Phase 5 · step log

One entry per gate run of `apex/APEX_TESTS/phase5/step_gate.sh <k>` (BUILD_PLAN §1), appended by the script, plus the
step writer's notes (decisions, discrepancies, deviations). SHA-256 values identify the script, the gate tools and
the data each result was obtained with. PineTS, the validator and pynescript are offline tools: none of them is a
TradingView compile, and nothing here is Bar Replay, realtime alert delivery or the Profiler (NOT RUN).

## S0 gate · 2026-12-04T00:03:58Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `7b9b15a35a6a51ad20f2b794ecfbabb6eba4bf9750e3a956b1a610d93ed04751` (2700 lines); G2 baseline `indicators/dol_engine.pine` sha256 `b542af8c8f5507e495cd319166c159fe256b6b643a2a9826da2d531fc9a4c649`
- git HEAD `ca9df33`; config line (gate_steps.conf): `S0|DOL Price,DOL Score,DOL PoT %,Draw Direction D|last:5000||0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `4cd3780fd6e8cc3431d54af2bc7ebf3dce257e08f2ab2c8465541cadc05df1e0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `e88e3f2e3edc5575e88ac409b0722cfde6df9c603b46e51445d981313d9335db`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `f2a7277c88bab650a78be2b603c464dcf3b80014436c5c16d0de847adce70110`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `a2a4b327a1000497b0ab0817b2ebc1a27036dedf7ca0b2ea3fb5d1671ec1e01a`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `4094a418f0730125daf8d913d726c769f4c24e458c55c41f3eff291e2d0aeaba`
  - `apex/validation/pine/run_pinets.mjs` sha256 `90eb105cd166d26259d40582810d1bcc8010d4a9b581fb0ca656ad4cd98e2273`
  - `apex/validation/pine/repaint_test.mjs` sha256 `15797e0ef5b32b562db183a6797b6c71445653c7f5f58142943f8e32ec378fde`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 2 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 9 info | file sha256 7b9b15a35a6a51ad20f2b794ecfbabb6eba4bf9750e3a956b1a610d93ed04751
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1728: [S3] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] validator S3 L1835: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `indicators/dol_engine.pine`)
```
OK c000_L51
SUMMARY: 1 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S0)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 3 finding(s) (expected 3)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 4 finding(s) (expected 4)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S0 schedule)
  section markers: none yet | statements: 2120 | request.* calls: 8 (8 unique; 62 tuple elements; limits 8 / 60)
  L-PCT    REPORT   17 finding(s)  findings (report-only)
  L-WORDS  REPORT   11 finding(s)  findings (report-only)
  L-LBI    REPORT    3 finding(s)  findings (report-only)
  L-TIME   REPORT    0 finding(s)  pass
  L-REQ    REPORT    9 finding(s)  findings (report-only)
  L-TAG    REPORT   16 finding(s)  findings (report-only)
--- L-PCT (REPORT): 17 finding(s), first 8 shown
  L154: "%" in a string literal outside f_fmtProb (statement delivIn)
        > string delivIn   = input.string("CE 50%", "Imbalance Delivered At", options = ["Touch", "CE 50%", "Full Fil...
  L212: "%" in a string literal outside f_fmtProb (statement minPoT)
        > float  minPoT   = input.float(0.0, "Minimum PoT to Show DOL (%)", minval = 0.0, maxval = 95.0, step = 1.0, ...
  L2313: "%" in a string literal outside f_fmtProb (statement <block>)
        > "% · score " + str.tostring(activeLv.score, "0") + " · " + syminfo.ticker + " " + timeframe.period, alert...
  L2322: "%" in a string literal outside f_fmtProb (statement alertcondition)
        > alertcondition(annNow, "New DOL Target Active", 'New DOL Target Active on {{ticker}} ({{interval}}): target...
  L2425: "%" in a string literal outside f_fmtProb (statement <block>)
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2467: "%" in a string literal outside f_fmtProb (statement <block>)
        > string tTx = "Target: " + tNm + "\n" + (sweptNow ? "Swept ✓" : "PoT: " + str.tostring(activePoT * 100.0, ...
  L2483: "%" in a string literal outside f_fmtProb (statement <block>)
        > "\nPoT   " + str.tostring(activePoT * 100.0, "0.0") + "%" + (cls == "" ? "" : " · " + cls) + (na(etaHit) ?...
  L2489: "%" in a string literal outside f_fmtProb (statement <block>)
        > txt += "\nR:R   " + str.tostring(invRR, "0.0") + " · WIN≤H " + str.tostring(invWin * 100.0, "0") + "% ·...
--- L-WORDS (REPORT): 11 finding(s), first 8 shown
  L71: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L117: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Scoring, target selection and the accuracy ledger run on the most recent N bars. Levels are trac...
  L128: banned wording: L5-word
        > tooltip = "Same-side pools within this distance form a stack: the outermost one is the draw, the inner ones...
  L181: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Nudges each level family (chart liquidity, external liquidity, FVG, OB/BRK) by its own hit rate ...
  L198: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Clean: target zone with a Target / PoT label and a compact Timeframe / Bias table.\nTerminal: fu...
  L222: banned wording: accuracy/win-rate/edge outside the verdict builder
        > string accView = input.string("Compact", "Accuracy Panel", options = ["Off", "Compact", "Full"], group = G_...
  L223: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Terminal style. Grades every DOL the engine asserted on confirmed bars: hit rate, edge over a di...
  L248: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Clean style: Timeframe / Bias table. Terminal style: full panel with draw, target, PoT and accur...
--- L-LBI (REPORT): 3 finding(s)
  L1665: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  inCalc = bar_index >= last_bar_index - calcBars
  L1671: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  tailBar = bar_index >= last_bar_index - 1 or not barstate.ishistory
  L2269: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > if (accView != "Off" or useCal) and not na(activeLv) and bar_index >= math.max(0, last_bar_index - calcBars...
--- L-REQ (REPORT): 9 finding(s), first 8 shown
  L993: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L994: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L995: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L1022: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L1037: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L1038: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
  L1084: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [h1O, h1H, h1L, h1C, h1V, h1T] = request.security(syminfo.tickerid, f_tfSafe("60"), [open[1], high[1], low[...
  L1085: request.security_lower_tf cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [iO, iH, iL, iC, iV] = request.security_lower_tf(syminfo.tickerid, "60", [open, high, low, close, volume], ...
--- L-TAG (REPORT): 16 finding(s), first 8 shown
  L1396: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2311: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + (clean ? f_tgtName(activeLv.kind, activeLv.src) : f_levelName(activeLv...
  L2315: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2317: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2319: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("DOL Engine ▸ draw direction flipped " + (lastDirSide == 1 ? "▲ BUY-SIDE" : "▼ SELL-SIDE") + " ...
  L2403: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, ob.price, "◇ OBJECTIVE · " + ob.tag(), style = label.style_label_left, color = co...
  L2425: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2449: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
--- L-REQ review items (not findings): 4
  L993: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L994: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L995: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1022: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 30995 ms | 6 plots | 3434 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 7b9b15a35a6a51ad20f2b794ecfbabb6eba4bf9750e3a956b1a610d93ed04751 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 30995 ms = 4.94 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3434 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL Score" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL PoT %" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 310/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 27172 ms | 6 plots | 2762 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4988, DOL Score:4988, DOL PoT %:4988, Draw Direction D:8000, Ledger Hit %:4685, Swept DOL Price:118
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 7b9b15a35a6a51ad20f2b794ecfbabb6eba4bf9750e3a956b1a610d93ed04751 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 27172 ms = 3.40 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 2762 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4685/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 118/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 34959 ms | 6 plots | 3936 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4895, DOL Score:4895, DOL PoT %:4895, Draw Direction D:8000, Ledger Hit %:4695, Swept DOL Price:267
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 7b9b15a35a6a51ad20f2b794ecfbabb6eba4bf9750e3a956b1a610d93ed04751 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 34959 ms = 4.37 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3936 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4695/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 267/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
not required for S0 (step card; gate_steps.conf names no G5 signals)
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S0.sh`, sha256 `c6d66bf885db9e053201de86c0f9cc63ac77be78a6f3137191cbdbd17544944e`)
```
B1 · S0 vs v2 on NQ 1h (run_pinets.mjs --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
  v2 | OK PineTS 0.13.1 | 6271 bars | 30697 ms | 6 plots | 3434 alert events | 0 runtime warnings
  v2 |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  v2 |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  ref : indicators/dol_engine.pine (sha256 b542af8c8f5507e4…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
  test: apex/APEX_ULTIMATE.pine (sha256 7b9b15a35a6a51ad…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
    PLOT "DOL Price": identical on 6271 bars (4770 non-na)
    PLOT "DOL Score": identical on 6271 bars (4770 non-na)
    PLOT "DOL PoT %": identical on 6271 bars (4770 non-na)
    PLOT "Draw Direction D": identical on 6271 bars (6271 non-na)
    PLOT "Ledger Hit %": identical on 6271 bars (4698 non-na)
    PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
    ALERTS: identical (3434 events, messages included)
    DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  RESULT: IDENTICAL
B1: PASS
B2 · validator result equals v2's
  v2: 0 errors, 2 warnings, 0 info; lints 0/0/9
  S0: 0 errors, 2 warnings, 0 info; lints 0/0/9
  finding lines v2 [1710,1817,975,976,977,1004,1020,1647,1653,2293,2304] vs S0 [1728,1835,993,994,995,1022,1038,1665,1671,2311,2322]
B2: PASS (same findings; line numbers, also inside messages, are normalised: the header grew)
B3 · body byte-identical to v2 after the indicator() declaration
  lines after the 2-line indicator() call: identical (2648 lines; v2 from L35, S0 from L53)
  indicator() in S0: indicator("APEX ULTIMATE", shorttitle = "APEX", overlay = true, max_bars_back = 500,  max_boxes_count = 500, max_lines_count = 500, max_labels_count = 500, max_polylines_count = 10) 
B3: PASS
B4 · PineTS construct probe (apex/APEX_TESTS/phase5/probes/p_constructs.pine)
  probe apex/APEX_TESTS/phase5/probes/p_constructs.pine | PineTS 0.13.1 | apex/validation/data/NQ_1h.csv.gz (6271 bars) | script sha256 64363e7a0654df33…
    RUNS+MATCH     input.enum (default)
    RUNS+MATCH     input.string(options = ...) (default)
    RUNS+MATCH     input.text_area + str.split + str.tonumber + timestamp(tz, ...)
    RUNS+MATCH     polyline.new(array<chart.point>)
    RUNS+MATCH     array.binary_search_leftmost + insert/remove on a sorted array
    RUNS+MATCH     map<int, int>
    RUNS+MATCH     UDT with an array<float> field (method mutation)
    INFO           array.binary_search_leftmost, target below the first element :: PineTS returns [0]; docs mirrors disagree (jabez reference/array.md: 0; mmmy Functions.md: "next smallest element to the left", i.e. none). APEX code must guard this case explicitly.
    RUNS+MATCH     drawings at the end (polylines alive) :: drawings {"labels":0,"lines":0,"boxes":0,"linefills":0,"polylines":2,"tables":0}; expected 2 polylines (path + cone)
    RUNS+MATCH     runtime warnings :: 0 warnings
    INFO           override by variable name, enum by title :: enum is fast: [1], enum title code: [1], string is FAST: [1]
    INFO           override by variable name, enum by field name :: enum is fast: [0], enum title code: [-1], string is FAST: [1]
    INFO           override by input title, enum by title :: enum is fast: [1], enum title code: [1], string is FAST: [1]
    INFO           override by variable name, enum as OpMode.fast :: enum is fast: [0], enum title code: [-1], string is FAST: [1]
  DECISION: dropdowns use input.enum ({"enum_runs":true,"enum_override_works":true,"string_options_runs":true,"string_override_works":true,"dropdowns":"input.enum"})
B4: PASS (probe ran; verdicts above)
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=N/A B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S0.pine` sha256 `7b9b15a35a6a51ad20f2b794ecfbabb6eba4bf9750e3a956b1a610d93ed04751`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S0 GATE: PASS**

## S0 gate · 2026-12-04T00:15:30Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9` (2701 lines); G2 baseline `indicators/dol_engine.pine` sha256 `b542af8c8f5507e495cd319166c159fe256b6b643a2a9826da2d531fc9a4c649`
- git HEAD `f5ab464`; config line (gate_steps.conf): `S0|DOL Price,DOL Score,DOL PoT %,Draw Direction D|last:5000||0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `e88e3f2e3edc5575e88ac409b0722cfde6df9c603b46e51445d981313d9335db`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `1ac246627e5a069a8200828961ffc4d159bd37b7a7e5a3388447e0cec15d9642`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `cdeaedad9eb753957587b8335a3b4ebe445a201172931a322b3dc9a4e4c2776f`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `a2a4b327a1000497b0ab0817b2ebc1a27036dedf7ca0b2ea3fb5d1671ec1e01a`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `4094a418f0730125daf8d913d726c769f4c24e458c55c41f3eff291e2d0aeaba`
  - `apex/validation/pine/run_pinets.mjs` sha256 `90eb105cd166d26259d40582810d1bcc8010d4a9b581fb0ca656ad4cd98e2273`
  - `apex/validation/pine/repaint_test.mjs` sha256 `15797e0ef5b32b562db183a6797b6c71445653c7f5f58142943f8e32ec378fde`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 2 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 9 info | file sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1729: [S3] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] validator S3 L1836: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `indicators/dol_engine.pine`)
```
OK c000_L52
SUMMARY: 1 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S0) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 3 finding(s) (expected 3)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 4 finding(s) (expected 4)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S0 schedule)
  section markers: none yet | statements: 2120 | request.* calls: 8 (8 unique; 62 tuple elements; limits 8 / 60)
  L-PCT    REPORT   17 finding(s)  findings (report-only)
  L-WORDS  REPORT   11 finding(s)  findings (report-only)
  L-LBI    REPORT    3 finding(s)  findings (report-only)
  L-TIME   REPORT    0 finding(s)  pass
  L-REQ    REPORT    9 finding(s)  findings (report-only)
  L-TAG    REPORT   16 finding(s)  findings (report-only)
--- L-PCT (REPORT): 17 finding(s), first 8 shown
  L155: "%" in a string literal outside f_fmtProb (statement delivIn)
        > string delivIn   = input.string("CE 50%", "Imbalance Delivered At", options = ["Touch", "CE 50%", "Full Fil...
  L213: "%" in a string literal outside f_fmtProb (statement minPoT)
        > float  minPoT   = input.float(0.0, "Minimum PoT to Show DOL (%)", minval = 0.0, maxval = 95.0, step = 1.0, ...
  L2314: "%" in a string literal outside f_fmtProb (statement <block>)
        > "% · score " + str.tostring(activeLv.score, "0") + " · " + syminfo.ticker + " " + timeframe.period, alert...
  L2323: "%" in a string literal outside f_fmtProb (statement alertcondition)
        > alertcondition(annNow, "New DOL Target Active", 'New DOL Target Active on {{ticker}} ({{interval}}): target...
  L2426: "%" in a string literal outside f_fmtProb (statement <block>)
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2468: "%" in a string literal outside f_fmtProb (statement <block>)
        > string tTx = "Target: " + tNm + "\n" + (sweptNow ? "Swept ✓" : "PoT: " + str.tostring(activePoT * 100.0, ...
  L2484: "%" in a string literal outside f_fmtProb (statement <block>)
        > "\nPoT   " + str.tostring(activePoT * 100.0, "0.0") + "%" + (cls == "" ? "" : " · " + cls) + (na(etaHit) ?...
  L2490: "%" in a string literal outside f_fmtProb (statement <block>)
        > txt += "\nR:R   " + str.tostring(invRR, "0.0") + " · WIN≤H " + str.tostring(invWin * 100.0, "0") + "% ·...
--- L-WORDS (REPORT): 11 finding(s), first 8 shown
  L72: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L118: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Scoring, target selection and the accuracy ledger run on the most recent N bars. Levels are trac...
  L129: banned wording: L5-word
        > tooltip = "Same-side pools within this distance form a stack: the outermost one is the draw, the inner ones...
  L182: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Nudges each level family (chart liquidity, external liquidity, FVG, OB/BRK) by its own hit rate ...
  L199: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Clean: target zone with a Target / PoT label and a compact Timeframe / Bias table.\nTerminal: fu...
  L223: banned wording: accuracy/win-rate/edge outside the verdict builder
        > string accView = input.string("Compact", "Accuracy Panel", options = ["Off", "Compact", "Full"], group = G_...
  L224: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Terminal style. Grades every DOL the engine asserted on confirmed bars: hit rate, edge over a di...
  L249: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Clean style: Timeframe / Bias table. Terminal style: full panel with draw, target, PoT and accur...
--- L-LBI (REPORT): 3 finding(s)
  L1666: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  inCalc = bar_index >= last_bar_index - calcBars
  L1672: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  tailBar = bar_index >= last_bar_index - 1 or not barstate.ishistory
  L2270: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > if (accView != "Off" or useCal) and not na(activeLv) and bar_index >= math.max(0, last_bar_index - calcBars...
--- L-REQ (REPORT): 9 finding(s), first 8 shown
  L994: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L995: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L996: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L1023: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L1038: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L1039: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
  L1085: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [h1O, h1H, h1L, h1C, h1V, h1T] = request.security(syminfo.tickerid, f_tfSafe("60"), [open[1], high[1], low[...
  L1086: request.security_lower_tf cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [iO, iH, iL, iC, iV] = request.security_lower_tf(syminfo.tickerid, "60", [open, high, low, close, volume], ...
--- L-TAG (REPORT): 16 finding(s), first 8 shown
  L1397: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2312: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + (clean ? f_tgtName(activeLv.kind, activeLv.src) : f_levelName(activeLv...
  L2316: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2318: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2320: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("DOL Engine ▸ draw direction flipped " + (lastDirSide == 1 ? "▲ BUY-SIDE" : "▼ SELL-SIDE") + " ...
  L2404: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, ob.price, "◇ OBJECTIVE · " + ob.tag(), style = label.style_label_left, color = co...
  L2426: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2450: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
--- L-REQ review items (not findings): 4
  L994: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L995: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L996: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1023: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S0)
  section markers: none yet | logical lines: 2120 | functions/methods: 73 (6 history-dependent: f_structure, f_htfFvg, f_sessOpen, f_sessTrack, f_changed, f_changedT) | globals: 415
  diff-aware blocking: on, 28 new/changed line(s) vs indicators/dol_engine.pine
  plot counts: 10 of 64 (10 calls; 0 with a series colour) | transient parity plots: 0 of 31
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    50 finding(s): 0 blocking, 50 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 50 finding(s), first 8 shown (blocking first)
  L1088 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvO = array.new<float>()
  L1089 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvH = array.new<float>()
  L1090 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvL = array.new<float>()
  L1091 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvC = array.new<float>()
  L1092 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvV = array.new<float>()
  L1093 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   lvB = array.new<int>()
  L1131 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1132 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
plot rows: L2323 alertcondition=1, L2324 alertcondition=1, L2325 alertcondition=1, L2326 alertcondition=1, L2696 plot=1, L2697 plot=1, L2698 plot=1, L2699 plot=1, L2700 plot=1, L2701 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 32743 ms | 6 plots | 3434 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 32743 ms = 5.22 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3434 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL Score" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL PoT %" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 310/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 29804 ms | 6 plots | 2762 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4988, DOL Score:4988, DOL PoT %:4988, Draw Direction D:8000, Ledger Hit %:4685, Swept DOL Price:118
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 29804 ms = 3.73 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 2762 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4685/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 118/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 34937 ms | 6 plots | 3936 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4895, DOL Score:4895, DOL PoT %:4895, Draw Direction D:8000, Ledger Hit %:4695, Swept DOL Price:267
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 34937 ms = 4.37 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3936 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4695/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 267/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
not required for S0 (step card; gate_steps.conf names no G5 signals)
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S0.sh`, sha256 `c6d66bf885db9e053201de86c0f9cc63ac77be78a6f3137191cbdbd17544944e`)
```
B1 · S0 vs v2 on NQ 1h (run_pinets.mjs --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
  v2 | OK PineTS 0.13.1 | 6271 bars | 31987 ms | 6 plots | 3434 alert events | 0 runtime warnings
  v2 |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  v2 |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  ref : indicators/dol_engine.pine (sha256 b542af8c8f5507e4…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
  test: apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
    PLOT "DOL Price": identical on 6271 bars (4770 non-na)
    PLOT "DOL Score": identical on 6271 bars (4770 non-na)
    PLOT "DOL PoT %": identical on 6271 bars (4770 non-na)
    PLOT "Draw Direction D": identical on 6271 bars (6271 non-na)
    PLOT "Ledger Hit %": identical on 6271 bars (4698 non-na)
    PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
    ALERTS: identical (3434 events, messages included)
    DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  RESULT: IDENTICAL
B1: PASS
B2 · validator result equals v2's
  v2: 0 errors, 2 warnings, 0 info; lints 0/0/9
  S0: 0 errors, 2 warnings, 0 info; lints 0/0/9
  finding lines v2 [1710,1817,975,976,977,1004,1020,1647,1653,2293,2304] vs S0 [1729,1836,994,995,996,1023,1039,1666,1672,2312,2323]
B2: PASS (same findings; line numbers, also inside messages, are normalised: the header grew)
B3 · body byte-identical to v2 after the indicator() declaration
  lines after the 2-line indicator() call: identical (2648 lines; v2 from L35, S0 from L54)
  indicator() in S0: indicator("APEX ULTIMATE", shorttitle = "APEX", overlay = true, behind_chart = true, max_bars_back = 500,  max_boxes_count = 500, max_lines_count = 500, max_labels_count = 500, max_polylines_count = 10) 
B3: PASS
B4 · PineTS construct probe (apex/APEX_TESTS/phase5/probes/p_constructs.pine)
  probe apex/APEX_TESTS/phase5/probes/p_constructs.pine | PineTS 0.13.1 | apex/validation/data/NQ_1h.csv.gz (6271 bars) | script sha256 64363e7a0654df33…
    RUNS+MATCH     input.enum (default)
    RUNS+MATCH     input.string(options = ...) (default)
    RUNS+MATCH     input.text_area + str.split + str.tonumber + timestamp(tz, ...)
    RUNS+MATCH     polyline.new(array<chart.point>)
    RUNS+MATCH     array.binary_search_leftmost + insert/remove on a sorted array
    RUNS+MATCH     map<int, int>
    RUNS+MATCH     UDT with an array<float> field (method mutation)
    INFO           array.binary_search_leftmost, target below the first element :: PineTS returns [0]; docs mirrors disagree (jabez reference/array.md: 0; mmmy Functions.md: "next smallest element to the left", i.e. none). APEX code must guard this case explicitly.
    RUNS+MATCH     drawings at the end (polylines alive) :: drawings {"labels":0,"lines":0,"boxes":0,"linefills":0,"polylines":2,"tables":0}; expected 2 polylines (path + cone)
    RUNS+MATCH     runtime warnings :: 0 warnings
    INFO           override by variable name, enum by title :: enum is fast: [1], enum title code: [1], string is FAST: [1]
    INFO           override by variable name, enum by field name :: enum is fast: [0], enum title code: [-1], string is FAST: [1]
    INFO           override by input title, enum by title :: enum is fast: [1], enum title code: [1], string is FAST: [1]
    INFO           override by variable name, enum as OpMode.fast :: enum is fast: [0], enum title code: [-1], string is FAST: [1]
  DECISION: dropdowns use input.enum ({"enum_runs":true,"enum_override_works":true,"string_options_runs":true,"string_override_works":true,"dropdowns":"input.enum"})
B4: PASS (probe ran; verdicts above)
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=N/A B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S0.pine` sha256 `3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S0 GATE: PASS**

## S0 step writer notes · 2026-12-04

**Record of S0:** the gate entry of 2026-12-04T00:15:30Z above (file and snapshot sha256 `3adcb044…`). The earlier
entry (00:03:58Z, sha256 `7b9b15a3…`) was written by a first S0 attempt. A workflow sync commit (`e077759`,
"dev-notes: sync research and workflow state") took that attempt's files into git, but the "APEX Phase 5 S0" commit
was never made. This attempt checked that work against the S0 card and the architecture, finished the missing scope
(below), re-ran the gate and made the S0 commit. The first entry stays in the log as history.

### Scope delivered (S0 card)
- `apex/APEX_ULTIMATE.pine` is a byte copy of `indicators/dol_engine.pine` (sha256 `b542af8c…`, overhaul commit
  48fb4d3). Only the header comment and the `indicator()` call differ. B3 shows the remaining 2,648 lines are
  byte-identical. `indicators/dol_engine.pine` was not edited.
- Scaffolding in `apex/APEX_TESTS/phase5/`:
  - `step_gate.sh` (G1-G6, milestone, behavioural hook);
  - `lint_apex.sh`, the six ARCH §7.3 lints, each switchable;
  - `reality_apex.mjs` (new in this attempt, see decision 3);
  - `lint_selftest.sh` with `lint_controls/` (bad/good fixtures for both tools);
  - `gate_eval.mjs`, `compare_runs.mjs`, `gate_steps.conf`, `behavioural/S0.sh`, this log, `snapshots/S0.pine`;
  - `out/` (git-ignored by `phase5/.gitignore`), `ref/README.md`;
  - `probes/p_constructs.pine` with `probes/check_p_constructs.mjs` (independent JS references).
- Interfaces exported: none (the file still behaves as v2).

### Decisions
1. **Dropdowns use `input.enum`** (ARCH §17.5 allows it once this probe confirms PineTS support). In probe B4, `input.enum` and
   `input.string(options = …)` both run and both match the reference, with defaults and with harness overrides.
   - Harness note for later steps: an enum override works when it is passed by input title, or by variable name with the option's *title* (`"FAST"`).
   - Passing the enum field name (`fast`) or `OpMode.fast` silently keeps the default (B4 INFO rows).
2. **Constructs that run in PineTS 0.13.1** (all RUNS+MATCH), so none of them is "TradingView-only" for the steps that use them:
   - `input.text_area` with `str.split`, `str.tonumber` and `timestamp(tz, …)`;
   - `polyline.new(array<chart.point>)` (2 alive: path and cone);
   - `array.binary_search_leftmost` with `insert`/`remove` on a sorted array;
   - `map<int, int>`;
   - a UDT holding an `array<float>` field, mutated through a method.

   Two open points for later writers:
   - `binary_search_leftmost` with a target below the first element: PineTS returns 0, and the docs mirrors disagree (jabez `reference/array.md`: 0; mmmy `Functions.md`: "next smallest element to the left", i.e. none). APEX code must guard that case explicitly, as probe P5 does.
   - `array.binary_search_rightmost` (the S10 Draw Score, ARCH §8.4) is not on the S0 probe list and was not probed. S10 must check it in PineTS before relying on it.
3. **Pine-reality checks added to G3** (BUILD_PLAN §1 adds them "to G1/G3 at every step"; the first attempt did not implement them).
   - `reality_apex.mjs` runs five checks:
     - RC-PLOT: plot counts ≤ 64 per docs `limitations.md` "Plot limits", with a series colour counted twice and transient parity plots ≤ 31;
     - RC-GLOB: no reassignment of a non-local inside a function or method;
     - RC-HIST: `ta.*` and history-dependent function calls never inside a global if/for/while/switch block or §13; literal offsets ≤ 500 except on `time`;
     - RC-COLL: every `array.new*` / `matrix.new*` / `map.new*` states its maximum;
     - RC-DRAW: past x through `f_x`, future x ≤ `bar_index` + 500.
   - The controls in `lint_selftest.sh` prove every check can fire (bad: 2/2/3/3/2 findings) and that compliant code passes (good: 0).
   - **Blocking policy:**
     - RC-PLOT and RC-GLOB always block. v2 passes both: 10 of 64 plot counts (6 data-window plots + 4 `alertcondition`s, constant or input colours) and 0 reassignments of globals in functions.
     - RC-HIST, RC-COLL and RC-DRAW block on the lines a step adds or changes (`diff` against the previous snapshot), report inherited lines, and block everywhere from S20.
     - Reason: the S0 card forbids edits to the v2 body, and 50 inherited v2 allocations state no cap. Every later step must comply on the lines it touches, and the S20 hardening step clears the rest.
   - **Conventions for later writers:**
     - a collection's maximum is a `// cap N` comment on the allocation statement (N an integer, ≤ 100,000 elements or ≤ 50,000 map pairs);
     - transient parity plot titles start with `PARITY` (counted and listed by name in the gate log; S20 removes them all).
   - **Limits:** these are regex and indentation heuristics on lexed source: review evidence, not proof (ARCH §2 principle 12: the TradingView compile is still required).
     - Any colour the tool cannot prove to be constant or input counts as series, so the plot count is over-stated, never under-stated.
     - Unresolved drawing x values are listed as review items (0 at S0).
4. **G2 baseline at S0** is `indicators/dol_engine.pine`, since no S-1 snapshot exists.
5. **G5 is not run at S0.** The S0 card's acceptance is G1-G4 and G6. The S1 and S2 cards say the same, and `gate_steps.conf` names no G5 signals before S3.

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · `behind_chart`.**
  - ARCH §5 (§00 row and the "Z-order is script-wide" rule) states `behind_chart = true` explicitly in `indicator()`. The S0 card's call elides it ("…"), and the first attempt omitted it.
  - Added. Docs `Functions.md`: `behind_chart (const bool)`, "The default is true", so behaviour is unchanged: B1 is identical and the validator result is unchanged.
- **D2 · licence.** ARCH §5 §00 lists a licence line. The repository has no licence file and the user has not chosen one. S0 adds none rather than invent one; this stays open for S20 (header) and the user's checklist.
- **D3 · header ledgers.**
  - ARCH §5 §00 lists comment ledgers of requests, plots and drawings in the header. The S4 card writes the request ledger at §08, and S20 re-counts all of them.
  - At S0 the file is v2: 8 request calls and 62 tuple elements (L-REQ count), 10 plot counts, and v2's drawing use. So no APEX ledger is written yet; that is not a conflict with the architecture, only its timing.
- **D4 · L-WORDS switch-on (the plan disagrees with itself; the architecture sets no schedule).**
  - The S0 card says L-WORDS and L-TAG become blocking at S17. The S15 card switches L-WORDS on.
  - `lint_apex.sh` applies S15 to L-WORDS (the later, stricter card) and S17 to L-TAG.

### Acceptance evidence (S0 card)
- **G1-G4 and G6:** PASS; G5 is N/A.
- **B1:** S0 equals the v2 run of `indicators/dol_engine.pine` on NQ 1h bar for bar:
  - all 6 plots;
  - 3,434 alert events, messages included;
  - drawings alive at the end.
- **B2:** the validator result equals v2's: 0 errors and 2 warnings. Both warnings are the inherited S3 accumulator warnings on `liqEvt` and `nextId`; `liqEvt` is removed in S2.
- **B3:** the body is byte-identical to v2.
- **Cost baseline** (PineTS ms/bar, machine-dependent, for the S3 comparison): NQ 1h 5.22, ES 5m 3.73, BTC 1h 4.37.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S0 gate · 2026-12-04T09:13:12Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9` (2701 lines); G2 baseline `indicators/dol_engine.pine` sha256 `b542af8c8f5507e495cd319166c159fe256b6b643a2a9826da2d531fc9a4c649`
- git HEAD `60328b3`; config line (gate_steps.conf): `S0|DOL Price,DOL Score,DOL PoT %,Draw Direction D|last:5000||0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `8cd8cd674f85dcb9940f1f3119ed27802ca2c4678688702633d26b38dcac315c`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `328e8fc0b1b1139a65e6f54933fd50a93239c5d013a2f550e60eff5ba02fa990`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `bff4c6f8e05b02605081480cce6bd7b993cb2c057ca9b1da53bf5ff4ac39fe9e`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `4094a418f0730125daf8d913d726c769f4c24e458c55c41f3eff291e2d0aeaba`
  - `apex/validation/pine/run_pinets.mjs` sha256 `90eb105cd166d26259d40582810d1bcc8010d4a9b581fb0ca656ad4cd98e2273`
  - `apex/validation/pine/repaint_test.mjs` sha256 `15797e0ef5b32b562db183a6797b6c71445653c7f5f58142943f8e32ec378fde`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 2 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 9 info | file sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1729: [S3] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] validator S3 L1836: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `indicators/dol_engine.pine`)
```
OK c000_L52
SUMMARY: 1 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S0) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S0 schedule)
  section markers: none yet | statements: 2120 | request.* calls: 8 (8 unique; 62 tuple elements; limits 8 / 60)
  L-PCT    REPORT   17 finding(s)  findings (report-only)
  L-WORDS  REPORT   11 finding(s)  findings (report-only)
  L-LBI    REPORT    3 finding(s)  findings (report-only)
  L-TIME   REPORT    0 finding(s)  pass
  L-REQ    REPORT   17 finding(s)  findings (report-only)
  L-TAG    REPORT   16 finding(s)  findings (report-only)
--- L-PCT (REPORT): 17 finding(s), first 8 shown
  L155: "%" in a string literal outside f_fmtProb (statement delivIn)
        > string delivIn   = input.string("CE 50%", "Imbalance Delivered At", options = ["Touch", "CE 50%", "Full Fil...
  L213: "%" in a string literal outside f_fmtProb (statement minPoT)
        > float  minPoT   = input.float(0.0, "Minimum PoT to Show DOL (%)", minval = 0.0, maxval = 95.0, step = 1.0, ...
  L2314: "%" in a string literal outside f_fmtProb (statement <block>)
        > "% · score " + str.tostring(activeLv.score, "0") + " · " + syminfo.ticker + " " + timeframe.period, alert...
  L2323: "%" in a string literal outside f_fmtProb (statement alertcondition)
        > alertcondition(annNow, "New DOL Target Active", 'New DOL Target Active on {{ticker}} ({{interval}}): target...
  L2426: "%" in a string literal outside f_fmtProb (statement <block>)
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2468: "%" in a string literal outside f_fmtProb (statement <block>)
        > string tTx = "Target: " + tNm + "\n" + (sweptNow ? "Swept ✓" : "PoT: " + str.tostring(activePoT * 100.0, ...
  L2484: "%" in a string literal outside f_fmtProb (statement <block>)
        > "\nPoT   " + str.tostring(activePoT * 100.0, "0.0") + "%" + (cls == "" ? "" : " · " + cls) + (na(etaHit) ?...
  L2490: "%" in a string literal outside f_fmtProb (statement <block>)
        > txt += "\nR:R   " + str.tostring(invRR, "0.0") + " · WIN≤H " + str.tostring(invWin * 100.0, "0") + "% ·...
--- L-WORDS (REPORT): 11 finding(s), first 8 shown
  L72: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L118: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Scoring, target selection and the accuracy ledger run on the most recent N bars. Levels are trac...
  L129: banned wording: L5-word
        > tooltip = "Same-side pools within this distance form a stack: the outermost one is the draw, the inner ones...
  L182: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Nudges each level family (chart liquidity, external liquidity, FVG, OB/BRK) by its own hit rate ...
  L199: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Clean: target zone with a Target / PoT label and a compact Timeframe / Bias table.\nTerminal: fu...
  L223: banned wording: accuracy/win-rate/edge outside the verdict builder
        > string accView = input.string("Compact", "Accuracy Panel", options = ["Off", "Compact", "Full"], group = G_...
  L224: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Terminal style. Grades every DOL the engine asserted on confirmed bars: hit rate, edge over a di...
  L249: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Clean style: Timeframe / Bias table. Terminal style: full panel with draw, target, PoT and accur...
--- L-LBI (REPORT): 3 finding(s)
  L1666: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  inCalc = bar_index >= last_bar_index - calcBars
  L1672: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  tailBar = bar_index >= last_bar_index - 1 or not barstate.ishistory
  L2270: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > if (accView != "Off" or useCal) and not na(activeLv) and bar_index >= math.max(0, last_bar_index - calcBars...
--- L-REQ (REPORT): 17 finding(s), first 8 shown
  L994: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L995: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L996: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L1023: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L1038: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L1039: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
  L1085: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [h1O, h1H, h1L, h1C, h1V, h1T] = request.security(syminfo.tickerid, f_tfSafe("60"), [open[1], high[1], low[...
  L1086: request.security_lower_tf cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [iO, iH, iL, iC, iV] = request.security_lower_tf(syminfo.tickerid, "60", [open, high, low, close, volume], ...
--- L-TAG (REPORT): 16 finding(s), first 8 shown
  L1397: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2312: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + (clean ? f_tgtName(activeLv.kind, activeLv.src) : f_levelName(activeLv...
  L2316: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2318: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2320: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("DOL Engine ▸ draw direction flipped " + (lastDirSide == 1 ? "▲ BUY-SIDE" : "▼ SELL-SIDE") + " ...
  L2404: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, ob.price, "◇ OBJECTIVE · " + ob.tag(), style = label.style_label_left, color = co...
  L2426: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2450: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
--- L-REQ review items (not findings): 4
  L994: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L995: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L996: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1023: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S0)
  section markers: none yet | logical lines: 2120 | functions/methods: 73 (6 history-dependent: f_structure, f_htfFvg, f_sessOpen, f_sessTrack, f_changed, f_changedT) | globals: 415
  diff-aware blocking: on, 28 new/changed line(s) vs indicators/dol_engine.pine
  plot counts: 10 of 64 (10 calls; 0 with a series colour) | transient parity plots: 0 of 31
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    50 finding(s): 0 blocking, 50 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 50 finding(s), first 8 shown (blocking first)
  L1088 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvO = array.new<float>()
  L1089 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvH = array.new<float>()
  L1090 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvL = array.new<float>()
  L1091 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvC = array.new<float>()
  L1092 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvV = array.new<float>()
  L1093 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   lvB = array.new<int>()
  L1131 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1132 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
plot rows: L2323 alertcondition=1, L2324 alertcondition=1, L2325 alertcondition=1, L2326 alertcondition=1, L2696 plot=1, L2697 plot=1, L2698 plot=1, L2699 plot=1, L2700 plot=1, L2701 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 52455 ms | 6 plots | 3434 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 52455 ms = 8.36 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3434 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL Score" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL PoT %" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 310/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 42583 ms | 6 plots | 2762 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4988, DOL Score:4988, DOL PoT %:4988, Draw Direction D:8000, Ledger Hit %:4685, Swept DOL Price:118
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 42583 ms = 5.32 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 2762 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4685/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 118/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 56811 ms | 6 plots | 3936 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4895, DOL Score:4895, DOL PoT %:4895, Draw Direction D:8000, Ledger Hit %:4695, Swept DOL Price:267
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 56811 ms = 7.10 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3936 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4695/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 267/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
not required for S0 (step card; gate_steps.conf names no G5 signals)
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S0.sh`, sha256 `c6d66bf885db9e053201de86c0f9cc63ac77be78a6f3137191cbdbd17544944e`)
```
B1 · S0 vs v2 on NQ 1h (run_pinets.mjs --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)
  v2 | OK PineTS 0.13.1 | 6271 bars | 45734 ms | 6 plots | 3434 alert events | 0 runtime warnings
  v2 |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  v2 |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  ref : indicators/dol_engine.pine (sha256 b542af8c8f5507e4…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
  test: apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
    PLOT "DOL Price": identical on 6271 bars (4770 non-na)
    PLOT "DOL Score": identical on 6271 bars (4770 non-na)
    PLOT "DOL PoT %": identical on 6271 bars (4770 non-na)
    PLOT "Draw Direction D": identical on 6271 bars (6271 non-na)
    PLOT "Ledger Hit %": identical on 6271 bars (4698 non-na)
    PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
    ALERTS: identical (3434 events, messages included)
    DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  RESULT: IDENTICAL
B1: PASS
B2 · validator result equals v2's
  v2: 0 errors, 2 warnings, 0 info; lints 0/0/9
  S0: 0 errors, 2 warnings, 0 info; lints 0/0/9
  finding lines v2 [1710,1817,975,976,977,1004,1020,1647,1653,2293,2304] vs S0 [1729,1836,994,995,996,1023,1039,1666,1672,2312,2323]
B2: PASS (same findings; line numbers, also inside messages, are normalised: the header grew)
B3 · body byte-identical to v2 after the indicator() declaration
  lines after the 2-line indicator() call: identical (2648 lines; v2 from L35, S0 from L54)
  indicator() in S0: indicator("APEX ULTIMATE", shorttitle = "APEX", overlay = true, behind_chart = true, max_bars_back = 500,  max_boxes_count = 500, max_lines_count = 500, max_labels_count = 500, max_polylines_count = 10) 
B3: PASS
B4 · PineTS construct probe (apex/APEX_TESTS/phase5/probes/p_constructs.pine)
  probe apex/APEX_TESTS/phase5/probes/p_constructs.pine | PineTS 0.13.1 | apex/validation/data/NQ_1h.csv.gz (6271 bars) | script sha256 64363e7a0654df33…
    RUNS+MATCH     input.enum (default)
    RUNS+MATCH     input.string(options = ...) (default)
    RUNS+MATCH     input.text_area + str.split + str.tonumber + timestamp(tz, ...)
    RUNS+MATCH     polyline.new(array<chart.point>)
    RUNS+MATCH     array.binary_search_leftmost + insert/remove on a sorted array
    RUNS+MATCH     map<int, int>
    RUNS+MATCH     UDT with an array<float> field (method mutation)
    INFO           array.binary_search_leftmost, target below the first element :: PineTS returns [0]; docs mirrors disagree (jabez reference/array.md: 0; mmmy Functions.md: "next smallest element to the left", i.e. none). APEX code must guard this case explicitly.
    RUNS+MATCH     drawings at the end (polylines alive) :: drawings {"labels":0,"lines":0,"boxes":0,"linefills":0,"polylines":2,"tables":0}; expected 2 polylines (path + cone)
    RUNS+MATCH     runtime warnings :: 0 warnings
    INFO           override by variable name, enum by title :: enum is fast: [1], enum title code: [1], string is FAST: [1]
    INFO           override by variable name, enum by field name :: enum is fast: [0], enum title code: [-1], string is FAST: [1]
    INFO           override by input title, enum by title :: enum is fast: [1], enum title code: [1], string is FAST: [1]
    INFO           override by variable name, enum as OpMode.fast :: enum is fast: [0], enum title code: [-1], string is FAST: [1]
  DECISION: dropdowns use input.enum ({"enum_runs":true,"enum_override_works":true,"string_options_runs":true,"string_override_works":true,"dropdowns":"input.enum"})
B4: PASS (probe ran; verdicts above)
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=N/A B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S0.pine` sha256 `3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S0 GATE: PASS**

## S0 independent review · 2026-12-04

**Reviewer's scope:** the S0 commit `e7f812b` against the S0 card (BUILD_PLAN §2), BUILD_PLAN §1 and ARCH §5, §7.3,
§16.2, §16.3 and §17.5. I did not write S0. The gate entry just above (the reviewer's re-run) is the record of the
reviewed state. `apex/APEX_ULTIMATE.pine` and `snapshots/S0.pine` are unchanged by this review (sha256 `3adcb044…`),
and `indicators/dol_engine.pine` was not edited.

### What was checked and holds (no change)
- **The `.pine` diff against v2** is only the header comment and the `indicator()` call; B3 confirms the remaining
  2,648 lines are byte-identical.
  - `indicator("APEX ULTIMATE", shorttitle = "APEX", overlay = true, behind_chart = true, max_bars_back = 500,
    max_boxes_count = 500, max_lines_count = 500, max_labels_count = 500, max_polylines_count = 10)` matches ARCH §5
    §00.
  - Every argument exists in the docs signature (`reference/core.md` and mmmy `Functions.md`: `indicator(title,
    shorttitle, overlay, …, max_polylines_count, dynamic_requests, behind_chart)`), all `const`.
  - `behind_chart` defaults to `true` per the docs, so D1 changes no behaviour.
  - `max_bars_back(time, 5000)` (ARCH §5 §00) is inherited from v2 at L58.
- **The header honesty text** carries the NOT RUN list and makes no non-repainting claim; v2's description is
  labelled as inherited.
- **Scaffolding against the card:**
  - `step_gate.sh` runs G1-G6, the milestone gate and the behavioural hook;
  - G5 uses `--self-test --with-live`, which is what yields the 12 controls of OFFLINE_TOOLCHAIN T3 (8 without it);
  - `out/` is git-ignored and `ref/` exists;
  - the RC-PLOT counting rules match the docs `limitations.md` "Plot limits" examples;
  - the construct probe compares PineTS with independent JavaScript references (for example, Intl-based time-zone
    conversion for `timestamp(tz, …)`).
- **Writer's discrepancies D1-D4:** accepted as recorded.

### Defects found and fixed (scaffolding only; minimal)
1. **L-PCT lacked the ARCH §7.3 cone-band whitelist** (item 1; RT_pine P-12).
   - Problem: the S3 card exports `BAND_TXT` and switches L-PCT to blocking. `const string BAND_TXT = "80% range"`
     would therefore have failed the S3 gate.
   - Fix: `lint_apex.sh` exempts the constant named by `APEX_BAND_CONST` (default `BAND_TXT`), but only as a
     `const string` declaration, and only in §01 once the file has section markers.
   - Controls: `good.pine` declares it under `// §01`; `bad.pine` adds a non-const `string BAND_TXT` that must be
     flagged (L-PCT 3 → 4).
2. **L-REQ lacked the ARCH §7.3 R7 exception checks** (item 5).
   - Problem: for `request.security_lower_tf` the lint checked neither that its timeframe is not wrapped in
     `f_tfSafe()` nor that its arrays are read only in §13. It also checked `lookahead_off` only on
     `request.security`, whereas the ARCH rule is that no `request.*` uses it.
   - Fix: all three checks are added.
     - With no section markers yet, every read of an R7 result is reported.
     - At S0 that adds 8 report-only findings on v2's volume-profile reads of `iO…iV`. S2 removes that 1H profile
       feed, and S4 adds the APEX R7.
   - Controls: `bad.pine` adds an R7 call with `f_tfSafe("15")` and a read in §08 (L-REQ 4 → 6). `good.pine` adds a
     compliant R7 call that is read only in §13.
3. **RC-GLOB missed reassignment of a function's own parameters.**
   - Problem: docs `language/user_defined_functions.md` ("Cannot modify global variables or parameters", both
     mirrors) say a function body "cannot use these operators to reassign function parameters". `reality_apex.mjs`
     counted parameters as locals, so a TradingView compile error would have passed G3.
   - Fix: parameters are now tracked apart from declared locals, and `p := …` on an undeclared parameter is flagged.
     v2 has none (0 findings).
   - Controls: `reality_bad.pine` adds `f_clampLen(int len)` reassigning `len` (RC-GLOB 2 → 3); `reality_good.pine`
     adds the copy-to-local form.
4. **G1 did not catch a blanket `// apex-ignore`.**
   - Problem: `validate.cjs` `suppressed()` treats a bare `// apex-ignore` (no `: ids`) as suppressing every APX
     check on the line, with no reason. `gate_eval.mjs g1` only checked `apex-ignore: APXn` forms, so an APX1, APX3,
     APX6 or APX7 error could be silenced against the G1 pass rule.
   - Fix: a bare `// apex-ignore` now counts as a suppression without a written reason.
   - Tested on a fixture: bare form and `APX3` without a reason are flagged; a reasoned `APX2` and an `L-PCT` lint
     suppression are not. On S0 the result is 0.

`lint_selftest.sh` expected counts were updated to match the new controls. It passes, and so do G1-G4, G6 and B in
the gate entry above.

A workflow sync commit (`7bf7bdf`, "dev-notes: sync research and workflow state") took the fixed scaffolding into git
before the review commit was made. The files are:
- `gate_eval.mjs`, `lint_apex.sh`, `lint_selftest.sh`, `reality_apex.mjs`;
- `lint_controls/bad.pine`, `good.pine`, `reality_bad.pine`, `reality_good.pine`.

The committed content is the reviewed content (no diff against the working tree). The "APEX Phase 5 S0 review fixes"
commit therefore carries only this log.

### Residual (not fixed here; owner in brackets)
- **`validate.cjs` suppression parsing** (outside S0's files) [later step writers]: the id list `[A-Z0-9, ]+`
  swallows a reason that starts with capitals or digits. For example, `// apex-ignore: APX7 R7 lower-TF` reads the
  ids as `APX7 R7` and does **not** suppress.
  - It fails safe: the finding stays, so G1 fails visibly.
  - Convention: separate the reason with a dash or another character outside that set, as in
    `// apex-ignore: APX7 - reason`.
- **The S0 cost baseline** varies with machine load. The reviewer's recorded gate run above measured NQ 1h 8.36,
  ES 5m 5.32 and BTC 1h 7.10 ms/bar, with the three runs in parallel; the writer's run gave 5.22 / 3.73 / 4.37. For
  S3, compare runs made under the same load, not across sessions.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S1 gate · 2026-12-04T19:43:43Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398` (2331 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S0.pine` sha256 `3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9`
- git HEAD `fcad739`; config line (gate_steps.conf): `S0|DOL Price,DOL Score,DOL PoT %,Draw Direction D|last:5000||0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `8cd8cd674f85dcb9940f1f3119ed27802ca2c4678688702633d26b38dcac315c`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `328e8fc0b1b1139a65e6f54933fd50a93239c5d013a2f550e60eff5ba02fa990`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `bff4c6f8e05b02605081480cce6bd7b993cb2c057ca9b1da53bf5ff4ac39fe9e`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `25119a8c56c1c873e3d39dd32fe29624c6dcb95c3ce15f82655953fa1aeef94f`
  - `apex/validation/pine/run_pinets.mjs` sha256 `90eb105cd166d26259d40582810d1bcc8010d4a9b581fb0ca656ad4cd98e2273`
  - `apex/validation/pine/repaint_test.mjs` sha256 `621303e57dbf44032176ff52ee46eb1ada540144682ac4c4019f28e46b6653d8`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 2 warnings, 0 info | APEX lints APX1-7: 0 errors, 3 warnings, 8 info | file sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1626: [S3] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] validator S3 L1719: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] apex-lint APX3 L910: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L911: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L912: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S0.pine`)
```
OK c013_L77
OK c015_L79
OK c086_L203
OK c088_L205
OK c095_L219
OK c096_L221
OK c100_L228
OK c101_L233
OK c102_L234
OK c104_L239
OK c105_L242
OK c115_L257
OK c120_L262
OK c122_L264
OK c124_L268
OK c125_L269
OK c126_L270
OK c127_L271
OK c128_L272
OK c129_L273
OK c130_L274
OK c144_L292
OK c146_L334
OK c171_L561
OK c172_L565
OK c285_L999
OK c369_L1369
OK c382_L1546
OK c388_L1562
OK c390_L2166
OK c395_L2182
OK c406_L2206
OK c407_L2208
OK c408_L2212
OK c409_L2293
OK c410_L2296
SUMMARY: 36 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S1) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S1 schedule)
  section markers: none yet | statements: 1785 | request.* calls: 8 (8 unique; 62 tuple elements; limits 8 / 60)
  L-PCT    REPORT    8 finding(s)  findings (report-only)
  L-WORDS  REPORT    4 finding(s)  findings (report-only)
  L-LBI    REPORT    3 finding(s)  findings (report-only)
  L-TIME   REPORT    0 finding(s)  pass
  L-REQ    REPORT   17 finding(s)  findings (report-only)
  L-TAG    REPORT   14 finding(s)  findings (report-only)
--- L-PCT (REPORT): 8 finding(s)
  L158: "%" in a string literal outside f_fmtProb (statement delivIn)
        > string delivIn   = input.string("CE 50%", "Imbalance Delivered At", options = ["Touch", "CE 50%", "Full Fil...
  L209: "%" in a string literal outside f_fmtProb (statement minPoT)
        > float  minPoT   = input.float(0.0, "Minimum PoT to Show DOL (%)", minval = 0.0, maxval = 95.0, step = 1.0, ...
  L2185: "%" in a string literal outside f_fmtProb (statement <block>)
        > "% · score " + str.tostring(activeLv.score, "0") + " · " + syminfo.ticker + " " + timeframe.period, alert...
  L2194: "%" in a string literal outside f_fmtProb (statement alertcondition)
        > alertcondition(annNow, "New DOL Target Active", 'New DOL Target Active on {{ticker}} ({{interval}}): target...
  L2254: "%" in a string literal outside f_fmtProb (statement <block>)
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2285: "%" in a string literal outside f_fmtProb (statement <block>)
        > string tTx = "Target: " + tNm + "\n" + (sweptNow ? "Swept ✓" : "PoT: " + str.tostring(activePoT * 100.0, ...
  L2328: "%" in a string literal outside f_fmtProb (statement plot)
        > plot(activePoT * 100.0, "DOL PoT %", color = cAbove, display = display.data_window, precision = 1)
  L2330: "%" in a string literal outside f_fmtProb (statement plot)
        > plot(hitOut, "Ledger Hit %", color = cAbove, display = display.data_window)
--- L-WORDS (REPORT): 4 finding(s)
  L75: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L121: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Scoring, target selection and the accuracy ledger run on the most recent N bars. Levels are trac...
  L132: banned wording: L5-word
        > tooltip = "Same-side pools within this distance form a stack: the outermost one is the draw, the inner ones...
  L185: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Nudges each level family (chart liquidity, external liquidity, FVG, OB/BRK) by its own hit rate ...
--- L-LBI (REPORT): 3 finding(s)
  L1563: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  inCalc = bar_index >= last_bar_index - calcBars
  L1569: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  tailBar = bar_index >= last_bar_index - 1 or not barstate.ishistory
  L2141: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > if (useLedger or useCal) and not na(activeLv) and bar_index >= math.max(0, last_bar_index - calcBars) + warmup
--- L-REQ (REPORT): 17 finding(s), first 8 shown
  L910: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L911: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L912: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L939: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L954: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L955: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
  L1001: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [h1O, h1H, h1L, h1C, h1V, h1T] = request.security(syminfo.tickerid, f_tfSafe("60"), [open[1], high[1], low[...
  L1002: request.security_lower_tf cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [iO, iH, iL, iC, iV] = request.security_lower_tf(syminfo.tickerid, "60", [open, high, low, close, volume], ...
--- L-TAG (REPORT): 14 finding(s), first 8 shown
  L1311: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2183: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2187: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2189: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2191: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("DOL Engine ▸ draw direction flipped " + (lastDirSide == 1 ? "▲ BUY-SIDE" : "▼ SELL-SIDE") + " ...
  L2254: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2268: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2286: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
--- L-REQ review items (not findings): 4
  L910: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L911: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L912: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L939: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S1)
  section markers: none yet | logical lines: 1785 | functions/methods: 65 (6 history-dependent: f_structure, f_htfFvg, f_sessOpen, f_sessTrack, f_changed, f_changedT) | globals: 395
  diff-aware blocking: on, 83 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S0.pine
  plot counts: 10 of 64 (10 calls; 0 with a series colour) | transient parity plots: 0 of 31
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    47 finding(s): 0 blocking, 47 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 47 finding(s), first 8 shown (blocking first)
  L1004 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvO = array.new<float>()
  L1005 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvH = array.new<float>()
  L1006 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvL = array.new<float>()
  L1007 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvC = array.new<float>()
  L1008 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvV = array.new<float>()
  L1009 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   lvB = array.new<int>()
  L1047 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1048 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
plot rows: L2194 alertcondition=1, L2195 alertcondition=1, L2196 alertcondition=1, L2197 alertcondition=1, L2326 plot=1, L2327 plot=1, L2328 plot=1, L2329 plot=1, L2330 plot=1, L2331 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 95046 ms | 6 plots | 3434 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 95046 ms = 15.16 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3434 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL Score" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL PoT %" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 310/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 86639 ms | 6 plots | 2762 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4988, DOL Score:4988, DOL PoT %:4988, Draw Direction D:8000, Ledger Hit %:4685, Swept DOL Price:118
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 86639 ms = 10.83 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 2762 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4685/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 118/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 102409 ms | 6 plots | 3936 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4895, DOL Score:4895, DOL PoT %:4895, Draw Direction D:8000, Ledger Hit %:4695, Swept DOL Price:267
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 102409 ms = 12.80 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3936 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4695/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 267/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
not required for S1 (step card; gate_steps.conf names no G5 signals)
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S1.sh`, sha256 `b88d1fc29a413d50e4b790106d31ea2a07050bd46c059a291b030b0147c410a8`)
```
Runs (S1 = apex/APEX_ULTIMATE.pine sha256 a7147c9136a5768c…; S0 = apex/APEX_TESTS/phase5/snapshots/S0.pine sha256 3adcb044a8b57cc5…)
  reuse apex/APEX_TESTS/phase5/out/S1_NQ60.json (script a7147c9136a5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S1_BTC60.json (script a7147c9136a5…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S1_ES5.json (script a7147c9136a5…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S0_NQ60.json (script 3adcb044a8b5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S1_tog_S1_NQ60.json (script a7147c9136a5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S0_BTC60.json (script 3adcb044a8b5…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S0_ES5.json (script 3adcb044a8b5…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S1_tog_S0_NQ60.json (script 3adcb044a8b5…, data d32fe8a350e7…)
B1 · engine plots equal S0 (card: DOL Price, DOL Score, Swept DOL Price; NQ 1h and ES 5m)
  [NQ60]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
      PLOT "DOL Price": identical on 6271 bars (4770 non-na)
      PLOT "DOL Score": identical on 6271 bars (4770 non-na)
      PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
    RESULT: IDENTICAL
  [ES5]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
      PLOT "DOL Price": identical on 8000 bars (4988 non-na)
      PLOT "DOL Score": identical on 8000 bars (4988 non-na)
      PLOT "Swept DOL Price": identical on 8000 bars (118 non-na)
    RESULT: IDENTICAL
B1: PASS
B2 · drawings alive at the end <= S0's, per type (NQ 1h, ES 5m, BTC 1h)
  [NQ60] S0 {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}  S1 {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  [ES5] S0 {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}  S1 {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  [BTC60] S0 {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}  S1 {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
B2: PASS
B3 · default inputs: S1 equals S0 on every plot, alert event and drawing count (NQ 1h, ES 5m, BTC 1h)
  [NQ60]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
      PLOT "DOL Price": identical on 6271 bars (4770 non-na)
      PLOT "DOL Score": identical on 6271 bars (4770 non-na)
      PLOT "DOL PoT %": identical on 6271 bars (4770 non-na)
      PLOT "Draw Direction D": identical on 6271 bars (6271 non-na)
      PLOT "Ledger Hit %": identical on 6271 bars (4698 non-na)
      PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
      ALERTS: identical (3434 events, messages included)
      DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
  [ES5]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
      PLOT "DOL Price": identical on 8000 bars (4988 non-na)
      PLOT "DOL Score": identical on 8000 bars (4988 non-na)
      PLOT "DOL PoT %": identical on 8000 bars (4988 non-na)
      PLOT "Draw Direction D": identical on 8000 bars (8000 non-na)
      PLOT "Ledger Hit %": identical on 8000 bars (4685 non-na)
      PLOT "Swept DOL Price": identical on 8000 bars (118 non-na)
      ALERTS: identical (2762 events, messages included)
      DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
  [BTC60]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/BTC_1h.csv.gz (8000 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/BTC_1h.csv.gz (8000 bars, inputs {})
      PLOT "DOL Price": identical on 8000 bars (4895 non-na)
      PLOT "DOL Score": identical on 8000 bars (4895 non-na)
      PLOT "DOL PoT %": identical on 8000 bars (4895 non-na)
      PLOT "Draw Direction D": identical on 8000 bars (8000 non-na)
      PLOT "Ledger Hit %": identical on 8000 bars (4695 non-na)
      PLOT "Swept DOL Price": identical on 8000 bars (267 non-na)
      ALERTS: identical (3936 events, messages included)
      DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
B3: PASS
B4 · kept displays ON (invalidation, 2 secondary targets, candidate pool, ghost trail) on NQ 1h
  S0 inputs {"Show Invalidation + R:R":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true}
  S1 inputs {"Show Invalidation":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true}
    ref : apex/APEX_TESTS/phase5/snapshots/S0.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {"Show Invalidation + R:R":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {"Show Invalidation":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true})
      PLOT "DOL Price": identical on 6271 bars (4770 non-na)
      PLOT "DOL Score": identical on 6271 bars (4770 non-na)
      PLOT "DOL PoT %": identical on 6271 bars (4770 non-na)
      PLOT "Draw Direction D": identical on 6271 bars (6271 non-na)
      PLOT "Ledger Hit %": identical on 6271 bars (4698 non-na)
      PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
      ALERTS: identical (3434 events, messages included)
      DRAWINGS at end identical: {"labels":16,"lines":40,"boxes":14,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
  toggles took effect: S1 default {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} vs S1 toggled {"labels":16,"lines":40,"boxes":14,"linefills":0,"polylines":0,"tables":1} (more lines and labels)
B4: PASS
B5 · removed identifiers absent from code (comments stripped); kept elements present
  theme options: "Classic", "Custom"
  checked 48 removed identifiers/strings, 16 kept identifiers, 6 plots
B5: PASS
B6 · validator: 0 errors and no new error or warning against S0
  S0: 0 errors, 2 warnings; lints 0/3/8
  S1: 0 errors, 2 warnings; lints 0/3/8
    S1 finding L1626 validator/S3 sev 1: [S3] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bar
    S1 finding L1719 validator/S3 sev 1: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bar
    S1 finding L543 apex-lint/APX5 sev 2: time_close(tf): PineTS 0.13.1 returns the session OPEN for "D" and a UTC-grid bucket time for intraday timefra
    S1 finding L544 apex-lint/APX5 sev 2: time()/time_close() with a negative bars_back: PineTS 0.13.1 returns na on every bar for both (TradingView ret
    S1 finding L910 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S1 finding L911 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S1 finding L912 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S1 finding L939 apex-lint/APX3 sev 2: request.security(..., lookahead_on) evaluates user function 'f_htfFvg()'; every returned value carries a visib
    S1 finding L955 apex-lint/APX5 sev 2: weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the 
    S1 finding L1563 apex-lint/APX4 sev 2: last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines 1563, 1569
    S1 finding L1569 apex-lint/APX5 sev 2: barstate.isrealtime/ishistory: PineTS 0.13.1 marks the last bar of a closed historical dataset realtime (probe
    S1 finding L2183 apex-lint/APX4 sev 2: alert() (fires on realtime bars only; server-side alert history differs from the chart); lines 2183, 2187, 218
    S1 finding L2194 apex-lint/APX4 sev 2: alertcondition() (the alert is created and evaluated on TradingView servers); lines 2194, 2195, 2196, 2197
B6: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=N/A B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S1.pine` sha256 `a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S1 GATE: PASS**

## S1 step writer notes · 2026-12-04

**Record of S1:** the gate entry of 2026-12-04T19:43:43Z above (file and snapshot sha256 `a7147c91…`).
- A first S1 attempt edited `apex/APEX_ULTIMATE.pine` (sha256 `0e28b81b…`) and wrote `behavioural/S1.sh`. A workflow sync
  commit (`4942c5a`, "dev-notes: sync research and workflow state") took both into git.
- Its gate run (09:25Z) was never recorded in this log; its `out/` files show it stopped during G4 on the usage limit.
- This attempt checked that work line by line against the S1 card, ARCH §13.1 and §18, D1 §14 and DOL_V2_MIGRATION. It
  finished the missing scope (item 7 below), fixed a defect in the B6 check (decision 2), re-ran the gate and makes the
  "APEX Phase 5 S1" commit.
- The workflow's sync job committed the gated files before the step commit could: sync commit `8eff274` (19:48Z) holds
  this attempt's `.pine`, `snapshots/S1.pine`, `behavioural/S1.sh` and the gate entry above.
  - The committed `.pine` and snapshot are byte-identical to the gated file (sha256 `a7147c91…`).
  - The committed `behavioural/S1.sh` is the gated script (sha256 `b88d1fc2…`).
  - The "APEX Phase 5 S1" commit therefore carries only these notes.

### Scope delivered (S1 card; v2 anchors, DOL_V2_MIGRATION rows)
1. **Terminal HUD and panel** (v2 L2455-2474, L2541-2668; M205, M210):
   - removed the HUD label (score meter, PoT, ETA|hit, DRAW, killzone, AGE, R:R, WIN≤H, EV);
   - removed the 4 × 22 panel (PREM/DISC, DRAW meter, TARGET, PoT, R:R/WIN/EV, POOL, ACCURACY, the "✓ EDGE" verdict,
     BARS→HIT, heat, family rates, RACE, PF);
   - removed the helpers `f_grpName`, `f_meter`, `f_signed`, `f_biasTxt`, `f_kzName`, and `f_cell`, the panel's
     own cell helper (M074, M082, M083, M084; `f_cellC` and `f_biasCol` are kept for the bias table);
   - removed the inputs `uiStyle` (with `clean`) and `hudSize`, and the display part of `accView` (decision 1);
   - the table is now the Clean "Timeframe | Bias" table only (2 × 6, the rows v2's Clean branch fills); group "Bias Table".
2. **LVN zones** (L2475-2512; M206): removed the drawing and the inputs `showLVN`, `lvnThr`, `lvnN`, the colours `cLVN`
   and `uLVN`, and the group `G_LVN`.
   - `needVP` becomes `usePathVP`.
   - The VP refresh condition loses its LVN-only `tailBar` branch, which was reachable only with `showLVN` on.
   - `lvnHours` and `lvnRows` stay until S2 (discrepancy D1).
3. **HTF objective** (L1127-1128, L2378-2388; M041, M128, M199): removed
   - `showObj`, `objId` and `activeCtr`;
   - the `oI`/`oS`/`oKey` ranking inside the engine (display-only);
   - the objective line and label;
   - the `objId` exclusion in the secondary targets;
   - the " · counter-draw" note in the zone tooltip (`activeCtr`).
4. **Reach bands** (L1447-1462, L2411-2419; M043, M145, M201): removed `showReach`, `f_reachD`, `f_reachClass`,
   `reachU50/U20/D50/D20`, and the band boxes and lines.
5. **ETA|hit and WIN≤H readouts** (inside L2316-2349; M194, M195): removed
   - `medHit`, `etaHit` and the last-bar similarity scan over `dHit`/`ttHit`;
   - `invRR` and `invWin` (the `f_raceAdj` call).
   The last-bar block now computes only the invalidation price, and only when "Show Invalidation" is on. That input
   was titled "Show Invalidation + R:R"; the R:R text existed only in the HUD, so the Clean view never showed it.
6. **Themes** (L243-316; M057): Neon / Matrix / Ice / Mono removed; Classic and Custom kept, with their exact v2 colours.
   The light-background ink (`lightBg`, `inkC`, `coreC`) and the Classic table colours are unchanged.
7. **Terminal iFVG styling** (in L1756-1797): every `clean` branch collapses to the Clean path. That removes:
   - the "iFVG ▲/▼" tag text;
   - the left edge at `bornBar` instead of `createdBar`;
   - the Terminal border and fill transparencies;
   - the dashed CE line.
   This attempt also removed `Zone.ce` and its guarded uses (merge, eviction, upkeep, last-bar extension). After
   the CE line went, `Zone.ce` was never assigned, so that code was dead. S8 adds CE as a price field (M062).
8. **Alert and sweep texts** always use `f_tgtName`, the Clean naming, which is what v2 printed by default. B3 shows
   3,434 / 2,762 / 3,936 alert events identical, messages included.
- **Kept** (card "Keep"):
  - the Clean neon-zone renderer;
  - the bias table;
  - iFVG drawing;
  - the 6 data-window plots;
  - secondary targets, the candidate pool, the ghost trail and the invalidation line.
- **Interfaces:** no engine variable changes. B1/B3 show every plot and alert identical to S0 on NQ 1h, ES 5m and BTC 1h.

### Decisions
1. **`accView` → `useLedger`** (bool "DOL Ledger", default ON).
   - In v2, `accView` did two jobs: it chose the panel's accuracy display, and (`!= "Off"`) it gated the asserted-DOL
     ledger. The ledger feeds the "Ledger Hit %" plot and `useCal`.
   - The card removes only its display part, so the gate survives as a bool whose default reproduces v2's default
     ("Compact" means ledger on); B3 shows "Ledger Hit %" identical.
   - M048 replaces it with the Debug ledgers in S15/S19.
2. **B6 fix in `behavioural/S1.sh`** (a test defect, not a code defect). The first attempt's B6 keyed each validator
   finding on its flagged line's source text (`x.code`), and filtered info findings with `x.severity !== "info"`.
   - validate.cjs severities are numeric (0 error, 1 warning, ≥ 2 info), so the filter never matched.
   - S1 legitimately edits the first `alert()` line (it drops `clean ? … : …`), so the unchanged APX4 info finding on
     that line counted as "new", and B6 failed.
   - B6 now:
     - matches findings on source, check, severity and the message with its digits normalised, and counts them per key
       (a second copy of a warning is new);
     - gates errors and warnings;
     - lists info findings without gating them;
     - requires 0 validator and 0 APX-lint errors.
   - Control run outside the gate: injecting a duplicate of the `liqEvt` S3 warning and a fabricated warning into the
     S1 report made B6 FAIL with "NEW (2 vs 1)" and "NEW (1 vs 0)". The real reports PASS: S0 and S1 both show
     0 errors, 2 validator warnings and lints 0/3/8.
3. **`gate_steps.conf` unchanged.** S1 keeps S0's core plots and warm-up (`last:5000`, the v2 `calcBars` window until
   S3), and its card requires no G5, so the S0 line applies.

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · LVN inputs `lvnHours` and `lvnRows`.**
  - The S1 card removes "LVN zones and their inputs (L216-221)", and M051 lists L217-221 under S1.
  - But `lvnHours` (profile depth) and `lvnRows` (profile rows) also drive the volume-profile path cost
    (`usePathVP`, default ON), which the S2 card removes. Deleting them now would change the engine or hard-code its
    parameters, against S1's "Interfaces: no engine variable changes".
  - They stay, in group "Volume Profile" with `active = usePathVP`. **S2 must delete them** with `usePathVP`,
    `f_pathVol`, the VP cache and the 1H profile feed.
  - ARCH §18 removes both features and is silent on the order, so this is a plan-internal ordering issue.
- **D2 · `uiStyle` and `clean` are removed at S1.**
  - The card removes "the Terminal branch of `uiStyle`", which leaves a single-option input. M038 schedules the View +
    Look replacement at S17-S18, and M060 schedules `clean` for S2-S4.
  - Nothing needs either in between: `clean` was constantly true once Terminal was gone. Removing them now is the
    card's scope with the dead remainder cleared; no architecture text is affected.
- **D3 · `f_cell` is removed at S1, not S18 (M084).** It was the Terminal panel's cell helper and had no other caller
  once the panel went.

### Left for later steps (inherited engine state that the removed displays used to read; owner in brackets)
- **Ledger statistics with no reader after S1:** `ttHit`, `maeHit`, `dHit`, `roll50`, `stBars`, `stPV`, and `cluSt`
  (read only by its own update). `stMae` already had no reader in v2.
  - They are engine state, not displays, so S1 leaves them.
  - M133 replaces or removes them [S15].
- **`raceSt`** is read only by `f_raceAdj`, which has no caller since the WIN≤H readout went [S2 removes `f_raceAdj`;
  `raceSt` goes in S15].
- **`f_wilson`** has no caller since the panel went [S12 improves it, M071].
- The `G_ACC` group title "Accuracy Engine" and other L-WORDS findings are report-only until S15. S1 reduces the
  report-only counts from S0's L-PCT 17 → 8 and L-WORDS 11 → 4.

### Acceptance evidence (S1 card)
- **G1-G4 and G6:** PASS; G5 N/A (card).
  - G2: pynescript parsed all 36 changed chunks against `snapshots/S0.pine`.
  - G3: the RC-PLOT plot count is 10 of 64, unchanged.
- **B1 (card):** "DOL Price", "DOL Score" and "Swept DOL Price" are identical to S0 on every bar of NQ 1h (6,271) and ES 5m (8,000).
- **B2 (card):** the objects alive at the end equal S0's on NQ 1h, ES 5m and BTC 1h (no type over).
- **B3:** with default inputs, S1 equals S0 on all 6 plots, every alert event (messages included) and the end-state drawing counts on all three datasets.
- **B4:** with the kept displays ON (invalidation, 2 secondary targets, candidate pool, ghost trail) on NQ 1h, S1 equals S0 everywhere.
  - End-state drawings: 16 labels, 40 lines, 14 boxes.
  - Those are more than the default run's 1 / 6 / 2, so the comparison exercised the kept renderer.
- **B5:** 48 removed identifiers and strings are absent from code (comments stripped). The 16 kept identifiers and the 6 plots are present; the theme options are exactly "Classic", "Custom".
- **B6:** 0 errors; no new error or warning against S0.
- **PineTS cost (machine-dependent, not a TradingView figure).**
  - Same-load pair from the dry run: S0 vs S1 with the toggles ON on NQ 1h, 43,656 vs 43,377 ms (6.96 vs 6.92 ms/bar).
  - The G4 figures (NQ 15.16, ES 10.83, BTC 12.80 ms/bar) were taken with three runs in parallel on a loaded
    4-core machine. They are not comparable to S0's baseline.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S1 gate · 2026-12-04T20:01:28Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398` (2331 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S0.pine` sha256 `3adcb044a8b57cc5411a14cd4a727f8ada09ddca8e964ccf82d43f99bdb00fd9`
- git HEAD `0011606`; config line (gate_steps.conf): `S0|DOL Price,DOL Score,DOL PoT %,Draw Direction D|last:5000||0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `8cd8cd674f85dcb9940f1f3119ed27802ca2c4678688702633d26b38dcac315c`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `328e8fc0b1b1139a65e6f54933fd50a93239c5d013a2f550e60eff5ba02fa990`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `bff4c6f8e05b02605081480cce6bd7b993cb2c057ca9b1da53bf5ff4ac39fe9e`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `90eb105cd166d26259d40582810d1bcc8010d4a9b581fb0ca656ad4cd98e2273`
  - `apex/validation/pine/repaint_test.mjs` sha256 `9a318a3a3b6007532533d32eb176a0eb41ba59c8dd48cfec035052fd4b4b3058`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 2 warnings, 0 info | APEX lints APX1-7: 0 errors, 3 warnings, 8 info | file sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1626: [S3] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] validator S3 L1719: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] apex-lint APX3 L910: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L911: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L912: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S0.pine`)
```
OK c013_L77
OK c015_L79
OK c086_L203
OK c088_L205
OK c095_L219
OK c096_L221
OK c100_L228
OK c101_L233
OK c102_L234
OK c104_L239
OK c105_L242
OK c115_L257
OK c120_L262
OK c122_L264
OK c124_L268
OK c125_L269
OK c126_L270
OK c127_L271
OK c128_L272
OK c129_L273
OK c130_L274
OK c144_L292
OK c146_L334
OK c171_L561
OK c172_L565
OK c285_L999
OK c369_L1369
OK c382_L1546
OK c388_L1562
OK c390_L2166
OK c395_L2182
OK c406_L2206
OK c407_L2208
OK c408_L2212
OK c409_L2293
OK c410_L2296
SUMMARY: 36 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S1) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S1 schedule)
  section markers: none yet | statements: 1785 | request.* calls: 8 (8 unique; 62 tuple elements; limits 8 / 60)
  L-PCT    REPORT    8 finding(s)  findings (report-only)
  L-WORDS  REPORT    4 finding(s)  findings (report-only)
  L-LBI    REPORT    3 finding(s)  findings (report-only)
  L-TIME   REPORT    0 finding(s)  pass
  L-REQ    REPORT   17 finding(s)  findings (report-only)
  L-TAG    REPORT   14 finding(s)  findings (report-only)
--- L-PCT (REPORT): 8 finding(s)
  L158: "%" in a string literal outside f_fmtProb (statement delivIn)
        > string delivIn   = input.string("CE 50%", "Imbalance Delivered At", options = ["Touch", "CE 50%", "Full Fil...
  L209: "%" in a string literal outside f_fmtProb (statement minPoT)
        > float  minPoT   = input.float(0.0, "Minimum PoT to Show DOL (%)", minval = 0.0, maxval = 95.0, step = 1.0, ...
  L2185: "%" in a string literal outside f_fmtProb (statement <block>)
        > "% · score " + str.tostring(activeLv.score, "0") + " · " + syminfo.ticker + " " + timeframe.period, alert...
  L2194: "%" in a string literal outside f_fmtProb (statement alertcondition)
        > alertcondition(annNow, "New DOL Target Active", 'New DOL Target Active on {{ticker}} ({{interval}}): target...
  L2254: "%" in a string literal outside f_fmtProb (statement <block>)
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2285: "%" in a string literal outside f_fmtProb (statement <block>)
        > string tTx = "Target: " + tNm + "\n" + (sweptNow ? "Swept ✓" : "PoT: " + str.tostring(activePoT * 100.0, ...
  L2328: "%" in a string literal outside f_fmtProb (statement plot)
        > plot(activePoT * 100.0, "DOL PoT %", color = cAbove, display = display.data_window, precision = 1)
  L2330: "%" in a string literal outside f_fmtProb (statement plot)
        > plot(hitOut, "Ledger Hit %", color = cAbove, display = display.data_window)
--- L-WORDS (REPORT): 4 finding(s)
  L75: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L121: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Scoring, target selection and the accuracy ledger run on the most recent N bars. Levels are trac...
  L132: banned wording: L5-word
        > tooltip = "Same-side pools within this distance form a stack: the outermost one is the draw, the inner ones...
  L185: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "Nudges each level family (chart liquidity, external liquidity, FVG, OB/BRK) by its own hit rate ...
--- L-LBI (REPORT): 3 finding(s)
  L1563: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  inCalc = bar_index >= last_bar_index - calcBars
  L1569: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  tailBar = bar_index >= last_bar_index - 1 or not barstate.ishistory
  L2141: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > if (useLedger or useCal) and not na(activeLv) and bar_index >= math.max(0, last_bar_index - calcBars) + warmup
--- L-REQ (REPORT): 17 finding(s), first 8 shown
  L910: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L911: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L912: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L939: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L954: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L955: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
  L1001: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [h1O, h1H, h1L, h1C, h1V, h1T] = request.security(syminfo.tickerid, f_tfSafe("60"), [open[1], high[1], low[...
  L1002: request.security_lower_tf cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [iO, iH, iL, iC, iV] = request.security_lower_tf(syminfo.tickerid, "60", [open, high, low, close, volume], ...
--- L-TAG (REPORT): 14 finding(s), first 8 shown
  L1311: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2183: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2187: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2189: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2191: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("DOL Engine ▸ draw direction flipped " + (lastDirSide == 1 ? "▲ BUY-SIDE" : "▼ SELL-SIDE") + " ...
  L2254: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.score, "0") + " · "...
  L2268: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2286: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
--- L-REQ review items (not findings): 4
  L910: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L911: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L912: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L939: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S1)
  section markers: none yet | logical lines: 1785 | functions/methods: 65 (6 history-dependent: f_structure, f_htfFvg, f_sessOpen, f_sessTrack, f_changed, f_changedT) | globals: 395
  diff-aware blocking: on, 83 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S0.pine
  plot counts: 10 of 64 (10 calls; 0 with a series colour) | transient parity plots: 0 of 31
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    47 finding(s): 0 blocking, 47 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 47 finding(s), first 8 shown (blocking first)
  L1004 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvO = array.new<float>()
  L1005 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvH = array.new<float>()
  L1006 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvL = array.new<float>()
  L1007 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvC = array.new<float>()
  L1008 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> lvV = array.new<float>()
  L1009 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   lvB = array.new<int>()
  L1047 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1048 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
plot rows: L2194 alertcondition=1, L2195 alertcondition=1, L2196 alertcondition=1, L2197 alertcondition=1, L2326 plot=1, L2327 plot=1, L2328 plot=1, L2329 plot=1, L2330 plot=1, L2331 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 109884 ms | 6 plots | 3434 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4770, DOL Score:4770, DOL PoT %:4770, Draw Direction D:6271, Ledger Hit %:4698, Swept DOL Price:310
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 109884 ms = 17.52 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3434 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL Score" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL PoT %" non-na on 4770/5000 bars after warm-up (95.40 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 310/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 103419 ms | 6 plots | 2762 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4988, DOL Score:4988, DOL PoT %:4988, Draw Direction D:8000, Ledger Hit %:4685, Swept DOL Price:118
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 103419 ms = 12.93 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 2762 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4987/5000 bars after warm-up (99.74 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4685/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 118/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 115405 ms | 6 plots | 3936 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4895, DOL Score:4895, DOL PoT %:4895, Draw Direction D:8000, Ledger Hit %:4695, Swept DOL Price:267
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 115405 ms = 14.43 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 3936 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Score","DOL PoT %","Draw Direction D"]
  pass  core plot "DOL Price" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Score" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL PoT %" non-na on 4894/5000 bars after warm-up (97.88 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "Draw Direction D" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4695/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 267/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
not required for S1 (step card; gate_steps.conf names no G5 signals)
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S1.sh`, sha256 `b88d1fc29a413d50e4b790106d31ea2a07050bd46c059a291b030b0147c410a8`)
```
Runs (S1 = apex/APEX_ULTIMATE.pine sha256 a7147c9136a5768c…; S0 = apex/APEX_TESTS/phase5/snapshots/S0.pine sha256 3adcb044a8b57cc5…)
  reuse apex/APEX_TESTS/phase5/out/S1_NQ60.json (script a7147c9136a5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S0_NQ60.json (script 3adcb044a8b5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S1_ES5.json (script a7147c9136a5…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S1_BTC60.json (script a7147c9136a5…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S0_ES5.json (script 3adcb044a8b5…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S1_tog_S1_NQ60.json (script a7147c9136a5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S0_BTC60.json (script 3adcb044a8b5…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S1_tog_S0_NQ60.json (script 3adcb044a8b5…, data d32fe8a350e7…)
B1 · engine plots equal S0 (card: DOL Price, DOL Score, Swept DOL Price; NQ 1h and ES 5m)
  [NQ60]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
      PLOT "DOL Price": identical on 6271 bars (4770 non-na)
      PLOT "DOL Score": identical on 6271 bars (4770 non-na)
      PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
    RESULT: IDENTICAL
  [ES5]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
      PLOT "DOL Price": identical on 8000 bars (4988 non-na)
      PLOT "DOL Score": identical on 8000 bars (4988 non-na)
      PLOT "Swept DOL Price": identical on 8000 bars (118 non-na)
    RESULT: IDENTICAL
B1: PASS
B2 · drawings alive at the end <= S0's, per type (NQ 1h, ES 5m, BTC 1h)
  [NQ60] S0 {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}  S1 {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  [ES5] S0 {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}  S1 {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  [BTC60] S0 {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}  S1 {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
B2: PASS
B3 · default inputs: S1 equals S0 on every plot, alert event and drawing count (NQ 1h, ES 5m, BTC 1h)
  [NQ60]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {})
      PLOT "DOL Price": identical on 6271 bars (4770 non-na)
      PLOT "DOL Score": identical on 6271 bars (4770 non-na)
      PLOT "DOL PoT %": identical on 6271 bars (4770 non-na)
      PLOT "Draw Direction D": identical on 6271 bars (6271 non-na)
      PLOT "Ledger Hit %": identical on 6271 bars (4698 non-na)
      PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
      ALERTS: identical (3434 events, messages included)
      DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
  [ES5]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/ES_5m.csv.gz (8000 bars, inputs {})
      PLOT "DOL Price": identical on 8000 bars (4988 non-na)
      PLOT "DOL Score": identical on 8000 bars (4988 non-na)
      PLOT "DOL PoT %": identical on 8000 bars (4988 non-na)
      PLOT "Draw Direction D": identical on 8000 bars (8000 non-na)
      PLOT "Ledger Hit %": identical on 8000 bars (4685 non-na)
      PLOT "Swept DOL Price": identical on 8000 bars (118 non-na)
      ALERTS: identical (2762 events, messages included)
      DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
  [BTC60]
    ref : apex/APEX_ULTIMATE.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/BTC_1h.csv.gz (8000 bars, inputs {})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/BTC_1h.csv.gz (8000 bars, inputs {})
      PLOT "DOL Price": identical on 8000 bars (4895 non-na)
      PLOT "DOL Score": identical on 8000 bars (4895 non-na)
      PLOT "DOL PoT %": identical on 8000 bars (4895 non-na)
      PLOT "Draw Direction D": identical on 8000 bars (8000 non-na)
      PLOT "Ledger Hit %": identical on 8000 bars (4695 non-na)
      PLOT "Swept DOL Price": identical on 8000 bars (267 non-na)
      ALERTS: identical (3936 events, messages included)
      DRAWINGS at end identical: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
B3: PASS
B4 · kept displays ON (invalidation, 2 secondary targets, candidate pool, ghost trail) on NQ 1h
  S0 inputs {"Show Invalidation + R:R":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true}
  S1 inputs {"Show Invalidation":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true}
    ref : apex/APEX_TESTS/phase5/snapshots/S0.pine (sha256 3adcb044a8b57cc5…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {"Show Invalidation + R:R":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true})
    test: apex/APEX_ULTIMATE.pine (sha256 a7147c9136a5768c…) on apex/validation/data/NQ_1h.csv.gz (6271 bars, inputs {"Show Invalidation":true,"Secondary Targets":2,"Show Candidate Pool":true,"Show Ghost Trail":true})
      PLOT "DOL Price": identical on 6271 bars (4770 non-na)
      PLOT "DOL Score": identical on 6271 bars (4770 non-na)
      PLOT "DOL PoT %": identical on 6271 bars (4770 non-na)
      PLOT "Draw Direction D": identical on 6271 bars (6271 non-na)
      PLOT "Ledger Hit %": identical on 6271 bars (4698 non-na)
      PLOT "Swept DOL Price": identical on 6271 bars (310 non-na)
      ALERTS: identical (3434 events, messages included)
      DRAWINGS at end identical: {"labels":16,"lines":40,"boxes":14,"linefills":0,"polylines":0,"tables":1}
    RESULT: IDENTICAL
  toggles took effect: S1 default {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} vs S1 toggled {"labels":16,"lines":40,"boxes":14,"linefills":0,"polylines":0,"tables":1} (more lines and labels)
B4: PASS
B5 · removed identifiers absent from code (comments stripped); kept elements present
  theme options: "Classic", "Custom"
  checked 48 removed identifiers/strings, 16 kept identifiers, 6 plots
B5: PASS
B6 · validator: 0 errors and no new error or warning against S0
  S0: 0 errors, 2 warnings; lints 0/3/8
  S1: 0 errors, 2 warnings; lints 0/3/8
    S1 finding L1626 validator/S3 sev 1: [S3] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bar
    S1 finding L1719 validator/S3 sev 1: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bar
    S1 finding L543 apex-lint/APX5 sev 2: time_close(tf): PineTS 0.13.1 returns the session OPEN for "D" and a UTC-grid bucket time for intraday timefra
    S1 finding L544 apex-lint/APX5 sev 2: time()/time_close() with a negative bars_back: PineTS 0.13.1 returns na on every bar for both (TradingView ret
    S1 finding L910 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S1 finding L911 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S1 finding L912 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S1 finding L939 apex-lint/APX3 sev 2: request.security(..., lookahead_on) evaluates user function 'f_htfFvg()'; every returned value carries a visib
    S1 finding L955 apex-lint/APX5 sev 2: weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the 
    S1 finding L1563 apex-lint/APX4 sev 2: last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines 1563, 1569
    S1 finding L1569 apex-lint/APX5 sev 2: barstate.isrealtime/ishistory: PineTS 0.13.1 marks the last bar of a closed historical dataset realtime (probe
    S1 finding L2183 apex-lint/APX4 sev 2: alert() (fires on realtime bars only; server-side alert history differs from the chart); lines 2183, 2187, 218
    S1 finding L2194 apex-lint/APX4 sev 2: alertcondition() (the alert is created and evaluated on TradingView servers); lines 2194, 2195, 2196, 2197
B6: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=N/A B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S1.pine` sha256 `a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S1 GATE: PASS**

## S1 independent review · 2026-12-04

**Reviewer's scope:** the S1 change (S0 → S1 diff: 79 lines added, 449 deleted; step commit `ec37295`, the `.pine`
itself reached git in sync commit `8eff274`) against the S1 card (BUILD_PLAN §2), BUILD_PLAN §1, ARCH §13.1-13.5,
§16.3 and §18, and the DOL_V2_MIGRATION rows M041, M043, M046, M051, M057, M074, M082-M084, M128, M145, M194, M199,
M201, M205, M206 and M210. I did not write S1. The gate entry just above (2026-12-04T20:01:28Z, the reviewer's re-run)
is the record of the reviewed state. `apex/APEX_ULTIMATE.pine` and `snapshots/S1.pine` are unchanged by this review
(sha256 `a7147c91…`), and `indicators/dol_engine.pine` was not edited.

### What was checked and holds (no change)
- **Scope against the card:** every "Remove" item is gone and every "Keep" item is present.
  - Every `clean` branch collapses to its Clean side: the sweep and announce alert texts (`f_tgtName`), the iFVG
    colour, transparencies and left edge (`createdBar`), and the table colours.
  - `needVP = usePathVP` and the VP refresh condition are equivalent to S0's: the `tailBar` branch was reachable only
    with `showLVN` on.
  - Classic and Custom colours equal v2's `switch` defaults and the `u*` inputs. The light-background ink
    (`lightBg`, `inkC`, `coreC`) is unchanged.
  - `useLedger` reproduces `accView != "Off"`; its default ON is v2's "Compact".
- **Pine v6 against the docs mirror:** S1 adds no function.
  - `table.clear(table_id, start_column, start_row, end_column, end_row)` matches mmmy `Functions.md`.
  - `input.bool` defaults to `display.none` (`concepts/inputs.md`), so `useLedger` adds nothing to the legend.
  - The 2 × 6 table holds its highest cell: row 5 (header, three timeframes, the chart-TF warning, the target row)
    in column 1.
  - No forward reference: `useCal`, `usePathVP` and `classic` are declared before their new uses.
  - No `request.*` change, no history-dependent call moved, no new collection. The plot count stays 10 of 64.
- **No orphaned control:** each of the 97 inputs has a reader outside the input block.
- **Writer's D1-D3 and decisions 1-3:** accepted.
  - D1 is right: `lvnHours` caps the 1H feed (`lvV` …) and `lvnRows` sizes `f_profile`, both on the `usePathVP`
    path that S2 removes.
- **Independent behaviour checks** (fresh S0 and S1 PineTS runs with `run_pinets.mjs --drawings`, outside the gate).
  These go beyond B3 and B4, which compare only drawing counts.
  1. **NQ 1h with B4's toggles:** I compared every end-state object field by field, ids excluded.
     - The 16 labels and 40 lines are identical; so is the secondary-target choice, now that the objective
       exclusion is gone.
     - 13 of 14 boxes are identical. The other is an iFVG box for which S1 no longer passes the empty-text style
       arguments (`text_size`, `text_color`, `text_halign`, `text_font_family`); its text is "", so nothing is drawn.
     - The table's 8 non-empty cells, position and colours are identical. Its size goes from 4 × 22 to 2 × 6.
  2. **ES 5m, 2,500 bars**, with Trading Mode Custom, Execution TF 1m, auto-fit off and Minimum PoT 95. This reaches
     row 5 ("⚠ CHART TF" and "Target FILTERED").
     - The table cells are identical.
     - All 6 plots and the 684 alert events are identical.
     - 0 runtime warnings.
  3. **ES 5m, 2,500 bars, with the ledger off:** S0's "Accuracy Panel" Off against S1's "DOL Ledger" false, with
     Adaptive Calibration off, the Custom theme, Show Invalidation, 2 secondary targets and the ghost trail.
     - All plots are identical ("Ledger Hit %" na throughout in both), and so are the 1,152 alert events.
     - All labels, lines and boxes are identical (empty-text style fields excluded), and so are the table cells.

### Defects found
None in `apex/APEX_ULTIMATE.pine`, `snapshots/S1.pine` or `behavioural/S1.sh`, so this review changes no file
except this log.

### Residual (not fixed here; owner in brackets)
- **Two more write-only variables** that the writer's "Left for later steps" list does not name. Both are harmless.
  - `activeSince`: only the HUD's AGE readout read it [S10; M127 replaces the selection memory].
  - `lvB`: only the LVN zones' left edge read it [S2 removes the 1H profile feed].
- **NQ 1h G4 coverage has a thin margin:** "DOL Price" is non-na on 95.40% of bars against the 95% floor. This is
  inherited and unchanged from S0. S2's interim distance rank changes selection, so S2 should watch it.
- **The tools changed under the recorded run.** Another workflow (the R10 third pass) was editing the harness during
  this review, and those edits are uncommitted.
  - The recorded gate's G1 ran `validate.cjs` `edad34d4…`, whose new info findings appear in B6.
  - `run_pinets.mjs` changed from `90eb105c…` (hashed at the start) to `1fda93bd…` during the run. The change
    concerns CSV date/time parsing and dropped-row warnings, and does not affect these data files.
  - My dry run at 19:51Z started on the committed versions (`validate.cjs` `25119a8c…`, `run_pinets.mjs`
    `90eb105c…`, `repaint_test.mjs` `621303e5…`) and gave the same verdicts: G1-G4 and B1-B6 PASS, with the same
    plot, alert and drawing figures.
- **Cost:** PineTS ms/bar ran 17.5 / 12.9 / 14.4 (NQ / ES / BTC) in the recorded run and 44.3 / 31.7 / 35.8 in the
  dry run. Both ran with load average ≈ 6-10 on 4 cores from parallel workflows, so they are not comparable with S0's
  baseline.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S2 gate · 2026-12-05T06:56:02Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `02cef29e0d72ff03edace082bb66881871fd3c098f6ca74fec6f44d24d738d1a` (1887 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S1.pine` sha256 `a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398`
- git HEAD `1289d6a`; config line (gate_steps.conf): `S2|DOL Price,DOL Dist ATR [L2]|last:5000||0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `8cd8cd674f85dcb9940f1f3119ed27802ca2c4678688702633d26b38dcac315c`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `328e8fc0b1b1139a65e6f54933fd50a93239c5d013a2f550e60eff5ba02fa990`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `bff4c6f8e05b02605081480cce6bd7b993cb2c057ca9b1da53bf5ff4ac39fe9e`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 3 warnings, 8 info | file sha256 02cef29e0d72ff03edace082bb66881871fd3c098f6ca74fec6f44d24d738d1a
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1355: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] apex-lint APX3 L762: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L763: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L764: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S1.pine`)
```
OK c007_L68
OK c013_L74
OK c029_L114
OK c036_L125
OK c054_L154
OK c055_L159
OK c056_L160
OK c057_L161
OK c062_L169
OK c063_L173
OK c064_L175
OK c068_L182
OK c072_L193
OK c073_L196
OK c096_L225
OK c097_L229
OK c099_L231
OK c100_L235
OK c101_L236
OK c102_L237
OK c103_L241
OK c104_L242
OK c105_L250
OK c107_L287
OK c108_L296
OK c120_L410
OK c121_L426
OK c130_L496
OK c136_L521
OK c137_L528
OK c138_L531
OK c139_L542
OK c141_L652
OK c153_L741
OK c166_L759
OK c208_L819
OK c214_L830
OK c222_L848
OK c239_L868
OK c241_L872
OK c242_L873
OK c243_L874
OK c244_L875
OK c248_L879
OK c249_L883
OK c250_L884
OK c251_L885
OK c252_L886
OK c253_L887
OK c254_L892
OK c255_L898
OK c256_L919
OK c257_L940
OK c267_L1018
OK c268_L1051
OK c269_L1083
OK c270_L1099
OK c271_L1120
OK c272_L1139
OK c273_L1146
OK c274_L1175
OK c279_L1202
OK c283_L1212
OK c284_L1217
OK c285_L1733
OK c286_L1736
OK c288_L1744
OK c290_L1749
OK c291_L1752
OK c293_L1754
OK c298_L1765
OK c299_L1769
OK c301_L1850
OK c303_L1875
OK c304_L1876
OK c305_L1879
OK c306_L1880
OK c307_L1882
OK c309_L1884
OK c310_L1886
OK c311_L1887
SUMMARY: 81 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S2) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S2 schedule)
  section markers: none yet | statements: 1407 | request.* calls: 6 (6 unique; 51 tuple elements; limits 8 / 60)
  L-PCT    REPORT    2 finding(s)  findings (report-only)
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    REPORT    3 finding(s)  findings (report-only)
  L-TIME   REPORT    0 finding(s)  pass
  L-REQ    REPORT    6 finding(s)  findings (report-only)
  L-TAG    REPORT   12 finding(s)  findings (report-only)
--- L-PCT (REPORT): 2 finding(s)
  L152: "%" in a string literal outside f_fmtProb (statement delivIn)
        > string delivIn   = input.string("CE 50%", "Imbalance Delivered At", options = ["Touch", "CE 50%", "Full Fil...
  L1883: "%" in a string literal outside f_fmtProb (statement plot)
        > plot(hitOut, "Ledger Hit %", color = cAbove, display = display.data_window)
--- L-WORDS (REPORT): 1 finding(s)
  L70: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-LBI (REPORT): 3 finding(s)
  L1218: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  inCalc = bar_index >= last_bar_index - calcBars
  L1223: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  tailBar = bar_index >= last_bar_index - 1 or not barstate.ishistory
  L1718: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > if useLedger and not na(activeLv) and bar_index >= math.max(0, last_bar_index - calcBars) + warmup
--- L-REQ (REPORT): 6 finding(s)
  L762: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L763: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L764: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L791: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L806: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L807: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
--- L-TAG (REPORT): 12 finding(s), first 8 shown
  L1088: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L1745: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L1748: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L1750: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L1809: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, sl.price, f_levelName(sl.kind, sl.src) + "  " + str.tostring(sl.dAtr, "0.0") + " ATR",
  L1821: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L1840: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L1880: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
--- L-REQ review items (not findings): 4
  L762: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L763: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L764: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L791: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S2)
  section markers: none yet | logical lines: 1407 | functions/methods: 51 (4 history-dependent: f_structure, f_htfFvg, f_sessTrack, f_changedT) | globals: 297
  diff-aware blocking: on, 283 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S1.pine
  plot counts: 9 of 64 (9 calls; 0 with a series colour) | transient parity plots: 2 of 31 :: PARITY S2 DOL Price, PARITY S2 Nearest In-Band
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    25 finding(s): 0 blocking, 25 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 25 finding(s), first 8 shown (blocking first)
  L844 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L845 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L846 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L847 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L848 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L851 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L852 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L853 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L1752 alertcondition=1, L1753 alertcondition=1, L1754 alertcondition=1, L1880 plot=1, L1882 plot=1, L1883 plot=1, L1884 plot=1, L1886 plot=1, L1887 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 19281 ms | 6 plots | 5724 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:5001, DOL Dist ATR [L2]:5001, Ledger Hit %:4698, Swept DOL Price:724, PARITY S2 DOL Price:5001, PARITY S2 Nearest In-Band:5001
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 02cef29e0d72ff03edace082bb66881871fd3c098f6ca74fec6f44d24d738d1a | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 19281 ms = 3.07 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 5724 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 724/5000 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5000/5000 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 5000/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 18546 ms | 6 plots | 5444 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4998, DOL Dist ATR [L2]:4998, Ledger Hit %:4698, Swept DOL Price:554, PARITY S2 DOL Price:4998, PARITY S2 Nearest In-Band:4997
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 02cef29e0d72ff03edace082bb66881871fd3c098f6ca74fec6f44d24d738d1a | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 18546 ms = 2.32 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 5444 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 4997/5000 bars after warm-up (99.94 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 4997/5000 bars after warm-up (99.94 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 554/5000 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 4997/5000 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 4996/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 21280 ms | 6 plots | 5090 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4968, DOL Dist ATR [L2]:4968, Ledger Hit %:4680, Swept DOL Price:372, PARITY S2 DOL Price:4968, PARITY S2 Nearest In-Band:4960
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 02cef29e0d72ff03edace082bb66881871fd3c098f6ca74fec6f44d24d738d1a | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 21280 ms = 2.66 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 5090 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 4967/5000 bars after warm-up (99.34 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 4967/5000 bars after warm-up (99.34 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4680/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 372/5000 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 4967/5000 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 4959/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
not required for S2 (step card; gate_steps.conf names no G5 signals)
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S2.sh`, sha256 `2ef86dbb8df1f9df0037d10b9d7cd49c4eed651048b43f24f4cce2b94e097d4d`)
```
Runs (S2 = apex/APEX_ULTIMATE.pine sha256 02cef29e0d72ff03…; S1 = apex/APEX_TESTS/phase5/snapshots/S1.pine sha256 a7147c9136a5768c…)
  reuse apex/APEX_TESTS/phase5/out/S2_ES5.json (script 02cef29e0d72…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S2_NQ60.json (script 02cef29e0d72…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S2_BTC60.json (script 02cef29e0d72…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S1_NQ60.json (script a7147c9136a5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S1_ES5.json (script a7147c9136a5…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S1_BTC60.json (script a7147c9136a5…, data 3167d04c12a7…)
B1 · removed identifiers and display strings absent from code (comments stripped); each existed in S1
  pillar fields, evaluate, tier weight: 14 identifiers, all gone
  weights, minScore, hysteresis: 11 identifiers, all gone
  order flow, D vector, killzones: 24 identifiers, all gone
  coil and inducement: 10 identifiers, all gone
  PoT layer: 21 identifiers, all gone
  calibration and race: 5 identifiers, all gone
  VP path cost and 1H profile feed: 15 identifiers, all gone
  liquidity events, distance inputs: 5 identifiers, all gone
  display strings: 18, all gone
  checked 105 removed identifiers, 18 display strings, 15 S2 elements
B1: PASS
B2 · PARITY S2 DOL Price equals DOL Price on every bar (gated: NQ 1h, BTC 1h; also ES 5m)
  [NQ60] 6271 bars, DOL Price set on 5001: 0 mismatches; raw nearest in-band = DOL Price on 3479 of 5001 (reported)
  [BTC60] 8000 bars, DOL Price set on 4968: 0 mismatches; raw nearest in-band = DOL Price on 3403 of 4960 (reported)
  [ES5] 8000 bars, DOL Price set on 4998: 0 mismatches; raw nearest in-band = DOL Price on 3863 of 4997 (reported)
B2: PASS
B3 · plot count drops against S1 (PARITY debug plots excluded); removed plots absent
  source: S1 6 plots [DOL Price, DOL Score, DOL PoT %, Draw Direction D, Ledger Hit %, Swept DOL Price]
          S2 4 plots without PARITY [DOL Price, DOL Dist ATR [L2], Ledger Hit %, Swept DOL Price]
  [NQ60] runs: S1 6 plots, S2 4 without PARITY
  [ES5] runs: S1 6 plots, S2 4 without PARITY
  [BTC60] runs: S1 6 plots, S2 4 without PARITY
B3: PASS
B4 · New iFVG Formed alert events equal S1's (NQ 1h, ES 5m, BTC 1h)
  [NQ60] S1 1442 events, S2 1442 events: identical
  [ES5] S1 1990 events, S2 1990 events: identical
  [BTC60] S1 2022 events, S2 2022 events: identical
B4: PASS
B5 · DOL Dist ATR [L2] in (0, 6.6] whenever DOL Price is set (NQ 1h, ES 5m, BTC 1h)
  [NQ60] DOL Price set on 5001 bars: distance outside (0, 6.6] on 0; range 0.036-6.453 ATR; distance set without a DOL on 0
  [ES5] DOL Price set on 4998 bars: distance outside (0, 6.6] on 0; range 0.050-6.531 ATR; distance set without a DOL on 0
  [BTC60] DOL Price set on 4968 bars: distance outside (0, 6.6] on 0; range 0.035-6.458 ATR; distance set without a DOL on 0
B5: PASS
B6 · validator: 0 errors and no new error or warning against S1
  S1: 0 errors, 2 warnings; lints 0/3/8
  S2: 0 errors, 1 warnings; lints 0/3/8
    S2 finding L1355 validator/S3 sev 1: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bar
    S2 finding L481 apex-lint/APX5 sev 2: time_close(tf): PineTS 0.13.1 returns the session OPEN for "D" and a UTC-grid bucket time for intraday timefra
    S2 finding L482 apex-lint/APX5 sev 2: time()/time_close() with a negative bars_back: PineTS 0.13.1 returns na on every bar for both (TradingView ret
    S2 finding L762 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S2 finding L763 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S2 finding L764 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S2 finding L791 apex-lint/APX3 sev 2: request.security(..., lookahead_on) evaluates user function 'f_htfFvg()'; every returned value carries a visib
    S2 finding L807 apex-lint/APX5 sev 2: weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the 
    S2 finding L1218 apex-lint/APX4 sev 2: last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines 1218, 1223
    S2 finding L1223 apex-lint/APX5 sev 2: barstate.isrealtime/ishistory: PineTS 0.13.1 marks the last bar of a closed historical dataset realtime (probe
    S2 finding L1745 apex-lint/APX4 sev 2: alert() (fires on realtime bars only; server-side alert history differs from the chart); lines 1745, 1748, 175
    S2 finding L1752 apex-lint/APX4 sev 2: alertcondition() (the alert is created and evaluated on TradingView servers); lines 1752, 1753, 1754
    new info (not gated) vs S1 (1 vs 0): apex-lint|APX4|2|alert() (fires on realtime bars only; server-side alert history differs from the chart); lines #, #, #
    new info (not gated) vs S1 (1 vs 0): apex-lint|APX4|2|alertcondition() (the alert is created and evaluated on TradingView servers); lines #, #, #
    gone vs S1 (0 vs 1): validator|S3|1|[S#] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bars and this loop
    gone vs S1 (0 vs 1): apex-lint|APX4|2|alert() (fires on realtime bars only; server-side alert history differs from the chart); lines #, #, #, #
    gone vs S1 (0 vs 1): apex-lint|APX4|2|alertcondition() (the alert is created and evaluated on TradingView servers); lines #, #, #, #
B6: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=N/A B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S2.pine` sha256 `02cef29e0d72ff03edace082bb66881871fd3c098f6ca74fec6f44d24d738d1a`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S2 GATE: PASS**

## S2 step writer notes · 2026-12-05

**Record of S2:** the gate entry of 2026-12-05T06:56:02Z above (file and snapshot sha256 `02cef29e…`, `behavioural/S2.sh`
sha256 `2ef86dbb…`). No earlier S2 attempt existed: the working `.pine` equalled `snapshots/S1.pine` when this step started.
`indicators/dol_engine.pine` was not edited.

### Scope delivered (S2 card "Remove"; DOL_V2_MIGRATION rows)
1. **Pillars and the weighted score** (M032, M033, M072, M088, M091, M181):
   - removed the `Level` fields `prox`, `fresh`, `conf`, `dens`, `draw`, `mult`, `score`, `inner`, `coil`, `induce` and `hlMult` (also from `Ext`);
   - removed `evaluate()`, the `tier()` / `grp()` methods and `f_tierW` as a weight;
   - removed the inputs `wProx`, `wFresh`, `wConf`, `wDens`, `wDraw`, `minScore`, `hyst`, `halfLife`, `confATR`, `densLen`, and the "Scoring" group.
2. **Order flow and the D vector** (M037, M056, M083, M119, M130, M160, M178):
   - removed the "Order Flow · Draw Direction" group and its inputs: `wS`, `wM`, `wL`, `dispHL`, `liqHL`, `dGate`, `ctrMult`, `kzHx`;
   - removed `drawD`, `lastDirSide`, `dispDir`, `dispBar`, engine step 14, and step 1's `liqEvt` decay and displacement direction (the BOS bars stay);
   - removed the killzone inputs `kzAs`/`kzLo`/`kzNA`/`kzNP`, `f_kzAff` and the session-open and confluence anchors (`sessMid`, `sessLdn`, `sessNY`, `f_sessOpen`, `f_changed`; M055, M094, M097, M118).
   - The group "Sessions & Killzones" is now "Sessions", holding only `tz`.
3. **Coil and inducement** (M103):
   - removed `rngN`, `sumRng`, `overlap`, `coilScore`, `hh5`, `ll5`, `induceBar` and `indScore`;
   - removed the `coil`/`induce` arguments of `f_newLevel`.
4. **PoT and the survival surface** (M047, M106, M132, M142, M143, M159, M186):
   - removed `chg`, `potSig`/`potMu`, `f_potModel`, `f_empPoT`, `f_surv`, `f_bump`, `f_potBase`, the live PoT (`activePoT`), `dolShown`;
   - removed engine step 0 and the survival surface `sUp`/`sDn` (M132; S19 re-homes it as a Debug baseline);
   - removed the "Probability of Touch" group (`minPoT`, `potModel`, `potH`, `potLen`, `driftW`, `priorM`) and `fwdHi`/`fwdLo`.
5. **Calibration and race** (M035, M147, M148): removed `f_calMult`, `useCal`, `f_raceAdj`, the Trial fields `pBase`/`pRace`/`grp`, and the ledger states `raceSt`, `cluSt`, `stPE` and `stPV` (D5).
6. **VP path cost and the 1H profile feed** (M036, M120, M131, M150, M179):
   - removed `usePathVP`, `f_pathVol`, `f_profile`, `f_row` (D2), engine step 15 with the VP cache, and the "Volume Profile" group (`lvnHours`, `lvnRows`; S1's D1);
   - removed the 1H `request.security` feed with its `lvO/lvH/lvL/lvC/lvV/lvB` arrays.
7. **`liqEvt`** (with the raid mapping), **`minDistATR`**, **`maxATR`** and **`ejectMult`** (M028, M029, M030, M130, M165) are removed. Removing `liqEvt` also clears S1's S3 validator warning on it.
8. **"Draw Direction Flip"** is removed: both the alert() and the alertcondition (M191).
9. **Card "Change"** items:
   - **Registry eviction:** farthest in `atrE` first (M174).
   - **Interim rank:** score = −d. The nearest Active candidate overall, in 0.25 ≤ d ≤ 6, with the 2-bar challenger kept (step 19).
   - **Classic label line 2** reads "Draw Score —" ("Swept ✓" after a sweep, as before).
- **Inputs:** 97 → 59. **Plots:** 6 → 4 (plus 2 transient PARITY plots); alertconditions 4 → 3.
- **Data window:** "DOL Score", "DOL PoT %" and "Draw Direction D" are gone. "DOL Dist ATR [L2]" is added: the selected target's distance, a typed L2 measurement (ARCH §7.1), precision 2.
- **Zone tooltip:** the target tag plus "Distance x.xx ATR [L2]" and a one-line statement that S2's target is the interim nearest-level rule, with no score and no probability.
- **Secondary targets** show "name  x.x ATR" (was score · PoT %).
- **Transient parity plots** (BUILD_PLAN §1; removed by S20):
  - "PARITY S2 DOL Price": an independent re-computation of the selection. It uses raw zone edges, the lockout from raw fields, literal band edges, and its own incumbent, challenger and count; no `Level` method and no `dAtr` cache.
  - "PARITY S2 Nearest In-Band": the raw nearest in-band candidate, reported only.

### Decisions
1. **Retention band (DOL spec §8.3 item 2, §16 AI-4).** The committed target is retained while Active and 0 < d ≤ 6.6, and is ranked at d̃ = clamp(d, 0.25, 6). So below 0.25 ATR no candidate can beat it, and the overhaul P1 defect (the target swapping just before the hit) cannot return. New selections come only from the band.
2. **Interim "Active" = outside the origin lockout, which applies to zones only** (DOL spec §16 AI-3; ARCH §6.2 row 3→4). v2's ×0.25 lockout multiplier went with `mult`.
3. **`EJECT_ATRE` = 15 and `REENTRY_ATRE` = 10 are constants** (M029; M028 / migration AI-5). `ejectMult` was a multiple of `maxATR`, so the 15·`atrE` ejection, which M029 places at S7, is pulled forward to S2. The value is v2's default 10 × 1.5, so there is no change at defaults.
4. **`hyst` removed:** its unit was score points, and there is no score. M034 replaces it with challenger bars at S10; the 2-bar challenger stays.
5. **`H` = const 30** (v2's `potH` default) for the ledger window. S10 adds the Horizon input (M047).
6. **`f_srcOrder`.** It keeps v2's tier order as an attribute only (M072): which source names a merged level, and the STK count exception in `f_stackSide`. It is never a weight.
7. **Ledger after `grp` (M088).** The per-family statistics collapse to index 0 of size-1 arrays (`stN`, `stK`, `stBars`, `stMae`, each `// cap 1`). "Ledger Hit %" reads index 0.
8. **`f_trimFarthest`** serves both pool trims, the in-window trim and the out-of-window trim. Their v2 keys (score / neutral pillars) no longer exist. This is M183's farthest-first rule, pulled forward from S7.
9. **`f_invalidation`** caps at `BAND_HI` (6 ATR) instead of `maxATR`. S13 replaces it.
10. **gate_steps.conf:** an S2 line is appended, with core plots "DOL Price,DOL Dist ATR [L2]" and warm-up `last:5000`. The S0 line names three plots that no longer exist. Earlier lines are unchanged.

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · Retention below 0.25 ATR.**
  - ARCH §8.3 says only that a challenger replaces the incumbent "after leading for 2 confirmed bars … or immediately when the incumbent dies".
  - The DOL spec §8.3 / AI-4 (marked "architect to confirm") retains the incumbent for 0 < d < 0.25 and up to 6.6 ATR.
  - I followed the DOL spec, because ARCH §8.2 already clamps d̃ "with DOL §16 AI-4" for a target retained below 0.25. So the architecture assumes this retention.
- **D2 · `f_profile` and `f_row` removed at S2.**
  - M149 and M080 mark them RESEARCH for S9 (the M11 Auction Engine).
  - Their only data source was the 1H profile feed that this card removes. The S9 profile builds from chart bars ≤ 1h (ARCH §21), so S9 writes it fresh.
- **D3 · Pulled forward from S7.**
  - The fixed ejection 15·`atrE` (M029): `ejectMult`'s unit, `maxATR`, is removed here.
  - The farthest-first trim (M183): the pillars it replaced are removed here.
  - Both are resource rules. The ejection distance equals v2's default; the trim key changes from score to distance.
- **D5 · Ledger states removed before S15 (M133).** M133 replaces `cluSt` and removes `raceSt` at S15. Both are removed here, with `stPE`/`stPV`, because their only inputs (`pBase` from `f_potBase`, `pRace` from `potSig`/`potMu`) are removed by this card. S15 rebuilds the block statistics (M21/M23).
- **B1 grouping note:** `behavioural/S2.sh` lists `sUp`/`sDn` under its "VP path cost" group; they are M132's survival surface. The check (absent in S2, present in S1) is unaffected.
- **D4 · Target churn (user decision "rare + qualified markers").**
  - The card's interim rank selects the nearest candidate with no score gate. On the runs, "New DOL Target Active" fires 1,417 / 1,173 / 1,162 times (NQ 1h / ES 5m / BTC 1h), against S1's 656 / 259 / 634; "DOL Target Swept" fires 724 / 554 / 372 (S1 310 / 118 / 267).
  - This is the card's specified interim behaviour, not a marker rule. S10 (selection, Draw Score and qualification) owns rarity, and the markers are S14's.

### Left for later steps (write-only or unused after S2; owner in brackets)
- `prom`, `qual` and the Trial fields `race`, `stopR`, `rOut`, `rr0`, `mae` [S10-S15].
- `dispUp`/`dispDn`: an attribute and reason code; their D-vector use is removed [M104, S5].
- `aPDH` … `aPWL`: the confluence use is removed [M117, S18].
- `ttHit`, `maeHit`, `dHit`, `roll50`, `stBars`, `stMae` [M133, S15].
- `activeSince` [M127, S10].
- `f_pot`, `f_race`, `f_raceH`, `f_logit`, `f_sigm`, `f_wilson`: kept, with no caller [S10 / S12 / S13].
- "Ledger Hit %" still carries "%" in its title outside the formatter (L-PCT, report-only at S2) [S12 / S15].
- The 2 transient PARITY plots [S20 removes them].

### Acceptance evidence (S2 card)
- **G1-G4 and G6:** PASS; G5 N/A (card).
  - G1: validator 0 errors and 1 warning (`nextId`, inherited). APX lints 0 errors; the 3 APX3 warnings are inherited from S1.
  - G2: pynescript parsed all 81 changed chunks against `snapshots/S1.pine`.
  - G3: RC-PLOT 9 of 64 (S1 10); transient parity plots 2 of 31; 0 blocking reality findings.
  - G4: "DOL Price" is non-na on 100.00 / 99.94 / 99.34 % of the last 5,000 bars (NQ / ES / BTC). S1's NQ margin was 95.40 %.
- **B1 (card grep):**
  - 105 removed identifiers (fields included) and 18 removed display strings are absent from code, with comments stripped and string contents masked.
  - Each one is present in S1's code, so the list cannot pass vacuously.
  - The 15 S2 elements are present.
- **B2 (card parity):** "PARITY S2 DOL Price" equals "DOL Price" on every bar, with 0 mismatches:
  - NQ 1h: 6,271 bars, 5,001 set;
  - BTC 1h: 8,000 bars, 4,968 set;
  - ES 5m: 8,000 bars, 4,998 set.
  - The raw nearest in-band candidate equals DOL Price on 3,479 / 3,403 / 3,863 of those bars, so the challenger and retention rule are exercised.
- **B3 (card plot count):** S1 6 → S2 4 plots, excluding PARITY, in the source and in all three runs. "DOL Score", "DOL PoT %" and "Draw Direction D" are absent.
- **B4:** "New iFVG Formed" events (alert and alertcondition, messages and times) are identical to S1: 1,442 / 1,990 / 2,022.
- **B5:** "DOL Dist ATR [L2]" is in (0, 6.6] on every bar with a DOL:
  - range 0.036-6.453 / 0.050-6.531 / 0.035-6.458 ATR;
  - never set without a DOL.
- **B6:** 0 errors. There is no new error or warning against S1; the `liqEvt` S3 warning is gone.
- **PineTS cost (machine-dependent, not a TradingView figure):** a same-load sequential pair on NQ 1h, run twice, gave S1 40,357 / 40,064 ms against S2 18,633 / 18,872 ms (6.4 → 3.0 ms/bar). S2 removes the 1H feed, the VP path cost and the per-candidate pillar evaluation together; how the drop splits among them was not measured.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S2 gate · 2026-12-05T07:10:21Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9` (1887 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S1.pine` sha256 `a7147c9136a5768c629e65414e0641e1d66dc27f8a958c5881a032dfdd79d398`
- git HEAD `7df94e3`; config line (gate_steps.conf): `S2|DOL Price,DOL Dist ATR [L2]|last:5000||0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `8cd8cd674f85dcb9940f1f3119ed27802ca2c4678688702633d26b38dcac315c`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `328e8fc0b1b1139a65e6f54933fd50a93239c5d013a2f550e60eff5ba02fa990`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `bff4c6f8e05b02605081480cce6bd7b993cb2c057ca9b1da53bf5ff4ac39fe9e`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 3 warnings, 8 info | file sha256 4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1355: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] apex-lint APX3 L762: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L763: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L764: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S1.pine`)
```
OK c007_L68
OK c013_L74
OK c029_L114
OK c036_L125
OK c054_L154
OK c055_L159
OK c056_L160
OK c057_L161
OK c062_L169
OK c063_L173
OK c064_L175
OK c068_L182
OK c072_L193
OK c073_L196
OK c096_L225
OK c097_L229
OK c099_L231
OK c100_L235
OK c101_L236
OK c102_L237
OK c103_L241
OK c104_L242
OK c105_L250
OK c107_L287
OK c108_L296
OK c120_L410
OK c121_L426
OK c130_L496
OK c136_L521
OK c137_L528
OK c138_L531
OK c139_L542
OK c141_L652
OK c153_L741
OK c166_L759
OK c192_L794
OK c208_L819
OK c214_L830
OK c222_L848
OK c239_L868
OK c241_L872
OK c242_L873
OK c243_L874
OK c244_L875
OK c248_L879
OK c249_L883
OK c250_L884
OK c251_L885
OK c252_L886
OK c253_L887
OK c254_L892
OK c255_L898
OK c256_L919
OK c257_L940
OK c267_L1018
OK c268_L1051
OK c269_L1083
OK c270_L1099
OK c271_L1120
OK c272_L1139
OK c273_L1146
OK c274_L1175
OK c279_L1202
OK c283_L1212
OK c284_L1217
OK c285_L1733
OK c286_L1736
OK c288_L1744
OK c290_L1749
OK c291_L1752
OK c293_L1754
OK c298_L1765
OK c299_L1769
OK c301_L1850
OK c303_L1875
OK c304_L1876
OK c305_L1879
OK c306_L1880
OK c307_L1882
OK c309_L1884
OK c310_L1886
OK c311_L1887
SUMMARY: 82 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S2) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S2 schedule)
  section markers: none yet | statements: 1407 | request.* calls: 6 (6 unique; 51 tuple elements; limits 8 / 60)
  L-PCT    REPORT    2 finding(s)  findings (report-only)
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    REPORT    3 finding(s)  findings (report-only)
  L-TIME   REPORT    0 finding(s)  pass
  L-REQ    REPORT    6 finding(s)  findings (report-only)
  L-TAG    REPORT   11 finding(s)  findings (report-only)
--- L-PCT (REPORT): 2 finding(s)
  L152: "%" in a string literal outside f_fmtProb (statement delivIn)
        > string delivIn   = input.string("CE 50%", "Imbalance Delivered At", options = ["Touch", "CE 50%", "Full Fil...
  L1883: "%" in a string literal outside f_fmtProb (statement plot)
        > plot(hitOut, "Ledger Hit %", color = cAbove, display = display.data_window)
--- L-WORDS (REPORT): 1 finding(s)
  L70: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-LBI (REPORT): 3 finding(s)
  L1218: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  inCalc = bar_index >= last_bar_index - calcBars
  L1223: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > bool  tailBar = bar_index >= last_bar_index - 1 or not barstate.ishistory
  L1718: last_bar_index/last_bar_time: no // §NN section markers yet, so it cannot be shown to be outside the engine (§13)
        > if useLedger and not na(activeLv) and bar_index >= math.max(0, last_bar_index - calcBars) + warmup
--- L-REQ (REPORT): 6 finding(s)
  L762: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L763: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L764: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L791: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L806: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L807: request.security cannot be shown to sit in §08: the file has no // §NN section markers yet
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
--- L-TAG (REPORT): 11 finding(s), first 8 shown
  L1088: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L1745: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L1748: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L1750: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L1821: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L1840: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L1880: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L1883: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(hitOut, "Ledger Hit %", color = cAbove, display = display.data_window)
--- L-REQ review items (not findings): 4
  L762: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L763: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L764: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L791: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S2)
  section markers: none yet | logical lines: 1407 | functions/methods: 51 (4 history-dependent: f_structure, f_htfFvg, f_sessTrack, f_changedT) | globals: 297
  diff-aware blocking: on, 285 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S1.pine
  plot counts: 9 of 64 (9 calls; 0 with a series colour) | transient parity plots: 2 of 31 :: PARITY S2 DOL Price, PARITY S2 Nearest In-Band
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    25 finding(s): 0 blocking, 25 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 25 finding(s), first 8 shown (blocking first)
  L844 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L845 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L846 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L847 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L848 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L851 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L852 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L853 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L1752 alertcondition=1, L1753 alertcondition=1, L1754 alertcondition=1, L1880 plot=1, L1882 plot=1, L1883 plot=1, L1884 plot=1, L1886 plot=1, L1887 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 19803 ms | 6 plots | 5724 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:5001, DOL Dist ATR [L2]:5001, Ledger Hit %:4698, Swept DOL Price:724, PARITY S2 DOL Price:5001, PARITY S2 Nearest In-Band:5001
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 19803 ms = 3.16 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 5724 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5000/5000 bars after warm-up (100.00 pct; need >= 95 pct; warm-up last:5000 = first 1271 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 724/5000 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5000/5000 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 5000/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 18903 ms | 6 plots | 5444 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4998, DOL Dist ATR [L2]:4998, Ledger Hit %:4698, Swept DOL Price:554, PARITY S2 DOL Price:4998, PARITY S2 Nearest In-Band:4997
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 18903 ms = 2.36 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 5444 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 4997/5000 bars after warm-up (99.94 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 4997/5000 bars after warm-up (99.94 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4698/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 554/5000 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 4997/5000 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 4996/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 21230 ms | 6 plots | 5090 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:4968, DOL Dist ATR [L2]:4968, Ledger Hit %:4680, Swept DOL Price:372, PARITY S2 DOL Price:4968, PARITY S2 Nearest In-Band:4960
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 21230 ms = 2.65 ms/bar (machine-dependent, not a TradingView figure) | 6 plots | 5090 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 4967/5000 bars after warm-up (99.34 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 4967/5000 bars after warm-up (99.34 pct; need >= 95 pct; warm-up last:5000 = first 3000 bars)
  info  plot "Ledger Hit %" (not core): non-na 4680/5000 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 372/5000 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 4967/5000 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 4959/5000 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
not required for S2 (step card; gate_steps.conf names no G5 signals)
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S2.sh`, sha256 `2ef86dbb8df1f9df0037d10b9d7cd49c4eed651048b43f24f4cce2b94e097d4d`)
```
Runs (S2 = apex/APEX_ULTIMATE.pine sha256 4a6da50554ce522b…; S1 = apex/APEX_TESTS/phase5/snapshots/S1.pine sha256 a7147c9136a5768c…)
  reuse apex/APEX_TESTS/phase5/out/S2_ES5.json (script 4a6da50554ce…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S2_BTC60.json (script 4a6da50554ce…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S2_NQ60.json (script 4a6da50554ce…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S1_NQ60.json (script a7147c9136a5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S1_ES5.json (script a7147c9136a5…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S1_BTC60.json (script a7147c9136a5…, data 3167d04c12a7…)
B1 · removed identifiers and display strings absent from code (comments stripped); each existed in S1
  pillar fields, evaluate, tier weight: 14 identifiers, all gone
  weights, minScore, hysteresis: 11 identifiers, all gone
  order flow, D vector, killzones: 24 identifiers, all gone
  coil and inducement: 10 identifiers, all gone
  PoT layer: 21 identifiers, all gone
  calibration and race: 5 identifiers, all gone
  VP path cost and 1H profile feed: 15 identifiers, all gone
  liquidity events, distance inputs: 5 identifiers, all gone
  display strings: 18, all gone
  checked 105 removed identifiers, 18 display strings, 15 S2 elements
B1: PASS
B2 · PARITY S2 DOL Price equals DOL Price on every bar (gated: NQ 1h, BTC 1h; also ES 5m)
  [NQ60] 6271 bars, DOL Price set on 5001: 0 mismatches; raw nearest in-band = DOL Price on 3479 of 5001 (reported)
  [BTC60] 8000 bars, DOL Price set on 4968: 0 mismatches; raw nearest in-band = DOL Price on 3403 of 4960 (reported)
  [ES5] 8000 bars, DOL Price set on 4998: 0 mismatches; raw nearest in-band = DOL Price on 3863 of 4997 (reported)
B2: PASS
B3 · plot count drops against S1 (PARITY debug plots excluded); removed plots absent
  source: S1 6 plots [DOL Price, DOL Score, DOL PoT %, Draw Direction D, Ledger Hit %, Swept DOL Price]
          S2 4 plots without PARITY [DOL Price, DOL Dist ATR [L2], Ledger Hit %, Swept DOL Price]
  [NQ60] runs: S1 6 plots, S2 4 without PARITY
  [ES5] runs: S1 6 plots, S2 4 without PARITY
  [BTC60] runs: S1 6 plots, S2 4 without PARITY
B3: PASS
B4 · New iFVG Formed alert events equal S1's (NQ 1h, ES 5m, BTC 1h)
  [NQ60] S1 1442 events, S2 1442 events: identical
  [ES5] S1 1990 events, S2 1990 events: identical
  [BTC60] S1 2022 events, S2 2022 events: identical
B4: PASS
B5 · DOL Dist ATR [L2] in (0, 6.6] whenever DOL Price is set (NQ 1h, ES 5m, BTC 1h)
  [NQ60] DOL Price set on 5001 bars: distance outside (0, 6.6] on 0; range 0.036-6.453 ATR; distance set without a DOL on 0
  [ES5] DOL Price set on 4998 bars: distance outside (0, 6.6] on 0; range 0.050-6.531 ATR; distance set without a DOL on 0
  [BTC60] DOL Price set on 4968 bars: distance outside (0, 6.6] on 0; range 0.035-6.458 ATR; distance set without a DOL on 0
B5: PASS
B6 · validator: 0 errors and no new error or warning against S1
  S1: 0 errors, 2 warnings; lints 0/3/8
  S2: 0 errors, 1 warnings; lints 0/3/8
    S2 finding L1355 validator/S3 sev 1: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bar
    S2 finding L481 apex-lint/APX5 sev 2: time_close(tf): PineTS 0.13.1 returns the session OPEN for "D" and a UTC-grid bucket time for intraday timefra
    S2 finding L482 apex-lint/APX5 sev 2: time()/time_close() with a negative bars_back: PineTS 0.13.1 returns na on every bar for both (TradingView ret
    S2 finding L762 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S2 finding L763 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S2 finding L764 apex-lint/APX3 sev 1: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', '
    S2 finding L791 apex-lint/APX3 sev 2: request.security(..., lookahead_on) evaluates user function 'f_htfFvg()'; every returned value carries a visib
    S2 finding L807 apex-lint/APX5 sev 2: weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the 
    S2 finding L1218 apex-lint/APX4 sev 2: last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines 1218, 1223
    S2 finding L1223 apex-lint/APX5 sev 2: barstate.isrealtime/ishistory: PineTS 0.13.1 marks the last bar of a closed historical dataset realtime (probe
    S2 finding L1745 apex-lint/APX4 sev 2: alert() (fires on realtime bars only; server-side alert history differs from the chart); lines 1745, 1748, 175
    S2 finding L1752 apex-lint/APX4 sev 2: alertcondition() (the alert is created and evaluated on TradingView servers); lines 1752, 1753, 1754
    new info (not gated) vs S1 (1 vs 0): apex-lint|APX4|2|alert() (fires on realtime bars only; server-side alert history differs from the chart); lines #, #, #
    new info (not gated) vs S1 (1 vs 0): apex-lint|APX4|2|alertcondition() (the alert is created and evaluated on TradingView servers); lines #, #, #
    gone vs S1 (0 vs 1): validator|S3|1|[S#] Accumulator lifetime does not match its meaning. 'liqEvt' is declared with var, so it persists across bars and this loop
    gone vs S1 (0 vs 1): apex-lint|APX4|2|alert() (fires on realtime bars only; server-side alert history differs from the chart); lines #, #, #, #
    gone vs S1 (0 vs 1): apex-lint|APX4|2|alertcondition() (the alert is created and evaluated on TradingView servers); lines #, #, #, #
B6: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=N/A B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S2.pine` sha256 `4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S2 GATE: PASS**

## S2 independent review · 2026-12-05

**Reviewer's scope:** the S2 change (S1 → S2 diff: 288 lines added, 732 deleted; step commit `7df94e3`) against the
S2 card (BUILD_PLAN §2), BUILD_PLAN §1, ARCH §2 principle 7, §6.1-6.2, §7.1-7.3, §8.1-8.3 and §18, APEX_DOL_SPECIFICATION
§8.1-8.3 and §16 AI-3/AI-4, and the DOL_V2_MIGRATION S2 rows (M028-M037, M047, M055-M056, M072, M083, M088, M091,
M094, M097, M103, M106, M118-M120, M128, M130-M131, M142-M143, M147-M148, M150, M159-M160, M165, M174, M178-M179,
M181, M183, M186, M191). I did not write S2. The gate entry just above (2026-12-05T07:10:21Z, the reviewer's re-run
after the fixes below) is the record of the reviewed state: file and snapshot sha256 `4a6da505…`.
`indicators/dol_engine.pine` was not edited.

### What was checked and holds (no change)
- **Scope against the card:** every "Remove" item is gone and every "Change" item is present.
  - B1's 105 identifiers, plus a separate declaration scan: 233 names declared in S1 are no longer declared in S2,
    and none of them is still referenced in S2 code (comments and strings stripped). The only hit, `step`, is the
    named argument of `input.int`/`input.float`. This matters because the static layer misses undeclared
    identifiers (E14 B.2).
  - `Ext.new(px, isHigh, src, f_x(aB), bB, nz(prom))` matches the reduced `Ext` field order.
  - `f_srcOrder` preserves v2's `f_tierW` order exactly, ties included (src 4 = src 5). Every use is a comparison
    (`>` in `f_mergeAt`/`f_pushExt`, `>=` in `f_stackSide`), so naming on merge and the STK counts are unchanged.
    The `inner` removal leaves `f_stackSide`'s counts identical.
  - The fixed distances equal v2's defaults: ejection, HTF-FVG arrival, iFVG fade and breaker birth at 15·`atrE`
    (10 × 1.5); registry and parking re-entry at 10·`atrE` (M028, M029; ARCH §6.2 E6).
  - Registry eviction is the farthest in `atrE` (ARCH §6.1 `Ext`; M174). `xI = 0` is a safe default: every key is ≥ 0.
  - Both pool trims are farthest-first and never trim the committed target (ARCH §6.2 state 14; M183).
- **Selection against DOL spec §8.1-8.3:**
  - Eligibility is Active (zones out of origin lockout, AI-3) and 0.25 ≤ d ≤ 6, with d in chart ATR (ARCH §8.1).
  - Retention is 0 < d ≤ 6.6, and a retained incumbent ranks at the clamped d̃. Because candidates have d ≥ 0.25,
    no challenger can beat an incumbent below 0.25 ATR.
  - The challenger needs a strictly smaller d̃ for 2 consecutive confirmed bars. Incumbent death replaces at once.
    Only eligible candidates become new targets.
  - Lockout is monotone (`maxAway` only grows and `createdBar` is fixed), so an incumbent cannot fall back into it.
  - The writer's D1 (retention per DOL spec AI-4) is accepted. ARCH §8.2's clamp note assumes it.
- **Pine v6 (docs mirror):**
  - S2 adds no built-in function.
  - The UDT default `float dAtr = na` is a const default, as in `language/objects.md`.
  - `inLockout` and `f_trimFarthest` read `bar_index`/`close` with no history reference and reassign no global.
  - No forward reference: `originBars`/`awayATR` (inputs) come before `inLockout`; `BAND_*`, `EJECT_ATRE`,
    `REENTRY_ATRE` and `const int H` come before every use.
  - Requests drop from 8 to 6 (the 1H feed and its `request.security_lower_tf` are gone). Plots: 9 of 64, with 2
    parity plots.
- **Repaint:** every selection, trim, eviction, ledger and parity write is inside `if barstate.isconfirmed`. Inherited
  and unchanged: the `inCalc`/`last_bar_index` window (S3 owns it) and the intrabar sweep alert.
- **Writer's D2-D5 and decisions 1-10:** accepted. D3 and D5 pull rules forward only where this card removes their
  inputs.
- **Display paths G4 does not reach:** I ran NQ 1h with Show Invalidation, 3 Secondary Targets, Show Candidate Pool
  and Show Ghost Trail, using `--drawings`, outside the gate. The run had 0 runtime warnings, and 16 labels, 47 lines,
  14 boxes and 1 table were alive at the end. The end-state labels:
  - the target label "Target: PWH / Draw Score —", with its tooltip "Distance 0.13 ATR [L2]" (a retained incumbent
    below 0.25 ATR);
  - two secondary labels "… 4.7 ATR [L2]";
  - "⊗ INVALIDATION";
  - 12 sweep ghosts.

### Defects found and fixed (this review; `apex/APEX_ULTIMATE.pine` and `snapshots/S2.pine`, 4 lines)
1. **Untyped number on a label** (hard rule "every displayed number typed"; ARCH §7.1-7.2). S2's new secondary-target
   label printed "x.x ATR" with no tag, while the zone tooltip and the data-window title say `[L2]`. It now reads
   "x.x ATR [L2]".
2. **The zone tooltip misstated the selection rule.** It said "the nearest level 0.25-6 ATR away", but on 30-36% of
   bars the target is a retained incumbent (0-6.6 ATR) or one held during a challenger period. B2 reports that the
   raw nearest in-band candidate equals DOL Price on 3,479 of 5,001 bars (NQ). It now reads "chosen as the nearest
   level 0.25-6 ATR away, kept while 0-6.6 ATR away until a nearer one leads for 2 bars".
3. **A stale comment** at the key-level trackers cited "a tier-0.80 PDH / PDL pool" and "evict". Both were removed by
   S2: `f_tierW` is gone and eviction is now by distance. Comment only.

The engine is unchanged by these fixes. The re-run gives the same plots, alert counts, parity (0 mismatches on all
three datasets) and B5 ranges as the writer's record. `behavioural/S2.sh` and `gate_steps.conf` are unchanged.

### Residual (not fixed here; owner in brackets)
- **DOL spec §8.3 "0 < d" drops a live liquidity incumbent when the close equals its price exactly.** That is an
  equal high or low, which `touched()` treats as more resting liquidity, not a raid. The target is then replaced
  just before price may take the level, which is the P1 pattern that DOL-P3 targets.
  - Probe (DOL Price changes away from a target not swept on that bar, and price reaches the old level within 3 bars):
    0 such cases with the old target below 0.25 ATR on NQ 1h and ES 5m, and 6 on BTC 1h 2012. Those 6 all had
    close = level price, with coarse $0.01 ticks on a ≈ $10 price.
  - Kept as specified, because the spec states 0 < d.
  - [S10 / architect: decide whether d = 0 on a live level retains; DOL-P3 should count it.]
- **The interim rule swaps away from targets that price then reaches more often than v2 did**, by the same probe:
  - S2: 82 / 35 / 160 (NQ / ES / BTC); S1: 19 / 5 / 17.
  - In 41 / 25 / 103 of these, the new target is on the opposite side.
  - This comes from the card's "nearest overall" cross-side rank with the 2-bar challenger. It is specified interim
    behaviour, like the writer's D4 churn. [S10: the per-side T_σ (DOL spec §8.3) and the leading destination remove
    the cross-side swap; DOL-P3 is the acceptance.]
- **Inherited timing difference on the live bar.** The secondary-target filter in the `barstate.islast` block calls
  `inLockout()` with the live `bar_index`, while `dAtr` holds the last confirmed bar's value. A zone whose lockout
  expires on the live bar can therefore appear as secondary one bar early. This is display only. [S17 visual layer.]
- **Unchanged from the writer's list:** "Ledger Hit %" still carries "%" outside the formatter, and the "Accuracy
  Engine" group name still trips L-WORDS (both report-only until S17). The 2 PARITY plots remain [S20].
- **Cost:** PineTS ms/bar was 3.16 / 2.36 / 2.65 in the recorded re-run. This is machine-dependent, not a TradingView
  figure.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S3 gate · 2026-12-05T07:41:30Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `51c25f8fd39378557c53e60ad584736f80d05b10d05dc940347a6889b8aceece` (2194 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S2.pine` sha256 `4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9`
- git HEAD `f363eac`; config line (gate_steps.conf): `S3|DOL Price,DOL Dist ATR [L2]|513|DOL Price|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `8cd8cd674f85dcb9940f1f3119ed27802ca2c4678688702633d26b38dcac315c`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `328e8fc0b1b1139a65e6f54933fd50a93239c5d013a2f550e60eff5ba02fa990`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `bff4c6f8e05b02605081480cce6bd7b993cb2c057ca9b1da53bf5ff4ac39fe9e`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 3 warnings, 10 info | file sha256 51c25f8fd39378557c53e60ad584736f80d05b10d05dc940347a6889b8aceece
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1647: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
        [WARN] apex-lint APX3 L1019: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L1020: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
        [WARN] apex-lint APX3 L1021: request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry no visible [n>=1]
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S2.pine`)
```
OK c001_L66
OK c002_L73
OK c003_L74
OK c004_L75
OK c005_L76
OK c006_L77
OK c007_L79
OK c008_L80
OK c009_L81
OK c010_L82
OK c011_L83
OK c012_L87
OK c013_L88
OK c014_L89
OK c015_L90
OK c016_L91
OK c017_L92
OK c018_L93
OK c019_L94
OK c020_L95
OK c021_L96
OK c022_L97
OK c023_L98
OK c024_L99
OK c025_L100
OK c026_L105
OK c027_L106
OK c028_L107
OK c029_L108
OK c030_L109
OK c031_L110
OK c032_L111
OK c033_L112
OK c034_L113
OK c035_L117
OK c036_L118
OK c037_L119
OK c038_L120
OK c039_L121
OK c040_L122
OK c041_L123
OK c042_L124
OK c043_L125
OK c044_L126
OK c045_L127
OK c046_L128
OK c047_L129
OK c048_L130
OK c049_L131
OK c050_L136
OK c051_L137
OK c052_L138
OK c053_L139
OK c054_L140
OK c055_L141
OK c056_L142
OK c057_L143
OK c058_L144
OK c059_L145
OK c060_L146
OK c061_L147
OK c062_L148
OK c063_L149
OK c064_L150
OK c065_L151
OK c066_L152
OK c067_L153
OK c068_L154
OK c069_L155
OK c070_L156
OK c071_L157
OK c072_L158
OK c073_L159
OK c074_L160
OK c075_L163
OK c076_L164
OK c077_L165
OK c078_L166
OK c079_L167
OK c080_L168
OK c081_L169
OK c082_L170
OK c083_L171
OK c084_L172
OK c085_L173
OK c086_L174
OK c087_L175
OK c088_L176
OK c089_L177
OK c090_L178
OK c091_L179
OK c092_L180
OK c093_L181
OK c094_L182
OK c095_L186
OK c096_L187
OK c097_L188
OK c098_L189
OK c099_L190
OK c100_L191
OK c101_L192
OK c102_L193
OK c103_L194
OK c104_L195
OK c105_L198
OK c106_L199
OK c107_L200
OK c108_L201
OK c109_L203
OK c110_L204
OK c111_L205
OK c112_L206
OK c113_L207
OK c114_L208
OK c115_L209
OK c116_L213
OK c142_L265
OK c165_L305
OK c175_L326
OK c216_L395
OK c217_L403
OK c221_L460
OK c222_L482
OK c223_L487
OK c224_L493
OK c225_L498
OK c226_L504
OK c227_L509
OK c228_L518
OK c229_L523
OK c230_L529
OK c252_L711
OK c260_L753
OK c265_L936
OK c266_L945
OK c267_L946
OK c268_L947
OK c269_L948
OK c270_L951
OK c271_L953
OK c272_L954
OK c273_L956
OK c274_L957
OK c275_L958
OK c276_L963
OK c277_L968
OK c278_L969
OK c279_L971
OK c280_L973
OK c281_L976
OK c282_L979
OK c283_L981
OK c284_L982
OK c285_L983
OK c286_L984
OK c287_L987
OK c288_L988
OK c298_L1005
OK c302_L1011
OK c303_L1012
OK c306_L1015
OK c358_L1096
OK c359_L1103
OK c395_L1148
OK c396_L1157
OK c414_L1403
OK c415_L1422
OK c417_L1458
OK c418_L1485
OK c427_L1501
OK c428_L1509
OK c429_L2021
OK c430_L2024
OK c432_L2029
OK c438_L2046
OK c443_L2057
OK c444_L2061
OK c445_L2139
OK c446_L2142
OK c449_L2172
OK c450_L2177
OK c453_L2181
OK c456_L2185
OK c457_L2187
OK c458_L2188
OK c459_L2189
OK c460_L2190
OK c461_L2191
OK c462_L2192
OK c463_L2193
OK c464_L2194
SUMMARY: 191 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S3) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 1 finding(s) (expected 1)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S3 schedule)
  section markers: present | statements: 1595 | request.* calls: 6 (6 unique; 51 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    REPORT    6 finding(s)  findings (report-only)
  L-TAG    REPORT   10 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L224: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-REQ (REPORT): 6 finding(s)
  L1019: request.security is outside §08 (section 10)
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L1020: request.security is outside §08 (section 10)
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L1021: request.security is outside §08 (section 10)
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L1048: request.security is outside §08 (section 10)
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L1063: request.security is outside §08 (section 10)
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L1064: request.security is outside §08 (section 10)
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
--- L-TAG (REPORT): 10 finding(s), first 8 shown
  L1371: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2037: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2040: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2042: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2113: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2132: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L2178: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L2182: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 4
  L1019: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1020: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1021: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1048: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S3)
  section markers: present | logical lines: 1595 | functions/methods: 60 (4 history-dependent: f_structure, f_htfFvg, f_sessTrack, f_changedT) | globals: 432
  diff-aware blocking: on, 496 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S2.pine
  plot counts: 17 of 64 (17 calls; 0 with a series colour) | transient parity plots: 10 of 31 :: PARITY S2 DOL Price, PARITY S2 Nearest In-Band, PARITY S3 ATR14 [L2], PARITY S3 ATR100 [L2], PARITY S3 lvr [L2], PARITY S3 GAP flag [L3], PARITY S3 HOLE flag [L3], PARITY S3 integInH [L3], PARITY S3 dataOK [L2], PARITY S3 tau [L2]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1105 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1106 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1107 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1108 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1109 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1112 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1113 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1114 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L2044 alertcondition=1, L2045 alertcondition=1, L2046 alertcondition=1, L2178 plot=1, L2180 plot=1, L2181 plot=1, L2182 plot=1, L2184 plot=1, L2185 plot=1, L2187 plot=1, L2188 plot=1, L2189 plot=1, L2190 plot=1, L2191 plot=1, L2192 plot=1, L2193 plot=1, L2194 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 23180 ms | 14 plots | 6742 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:885, PARITY S2 DOL Price:6256, PARITY S2 Nearest In-Band:6255, PARITY S3 ATR14 [L2]:6258, PARITY S3 ATR100 [L2]:6172, PARITY S3 lvr [L2]:6172, PARITY S3 GAP flag [L3]:6271, PARITY S3 HOLE flag [L3]:6271, PARITY S3 integInH [L3]:6271, PARITY S3 dataOK [L2]:6271, PARITY S3 tau [L2]:6271
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 51c25f8fd39378557c53e60ad584736f80d05b10d05dc940347a6889b8aceece | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 23180 ms = 3.70 ms/bar (machine-dependent, not a TradingView figure) | 14 plots | 6742 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 829/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 24141 ms | 14 plots | 7406 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7975, DOL Dist ATR [L2]:7975, Ledger hit rate [R]:7690, Swept DOL Price:856, PARITY S2 DOL Price:7975, PARITY S2 Nearest In-Band:7973, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 51c25f8fd39378557c53e60ad584736f80d05b10d05dc940347a6889b8aceece | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 24141 ms = 3.02 ms/bar (machine-dependent, not a TradingView figure) | 14 plots | 7406 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7481/7487 bars after warm-up (99.92 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7481/7487 bars after warm-up (99.92 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 812/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7481/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7479/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 26549 ms | 14 plots | 6502 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7670, DOL Dist ATR [L2]:7670, Ledger hit rate [R]:7699, Swept DOL Price:530, PARITY S2 DOL Price:7670, PARITY S2 Nearest In-Band:7626, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 51c25f8fd39378557c53e60ad584736f80d05b10d05dc940347a6889b8aceece | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 26549 ms = 3.32 ms/bar (machine-dependent, not a TradingView figure) | 14 plots | 6502 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7299/7487 bars after warm-up (97.49 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7299/7487 bars after warm-up (97.49 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 517/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7299/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7264/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 19743 ms, 14 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S3_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 3779 ms, 14 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S3_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S3.sh`, sha256 `15cafa82221422ca0c8d115a51fd932a59590f7e857ce3f8a8a2808670135a96`)
```
B1 · removed identifiers gone, S3 foundations present (static; comments stripped, strings masked)
  §01: 14 ST_, 9 KD_, 15 SRC_, 25 RC_ bits, 20 N_ codes, 10 DQ_ states
  sections present: 00 01 02 03 04 05 06 07 10 11 12 13 14 15 16 17; interfaces checked: 29
B1: PASS
Runs (S3 = apex/APEX_ULTIMATE.pine sha256 51c25f8fd3937855…)
  reuse apex/APEX_TESTS/phase5/out/S3_NQ60.json (script 51c25f8fd393…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S3_BTC60.json (script 51c25f8fd393…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S3_ES5.json (script 51c25f8fd393…, data f3d575147e4e…)
  run   apex/APEX_TESTS/phase5/out/S3_BTC60_last8000.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/BTC_1h.csv.gz --tf 60 --symbol BTC --skip 122206
  run   apex/APEX_TESTS/phase5/out/S3_ES5_last8000.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --skip 8786
References (ref_s3_atr.py sha256 e726e343cb6372b5…)
B2 · parity with ref_s3_atr.py (atr14, atr100, lvr: 1e-9·max(1,|x|) from bar 100; GAP flag, dataOK, tau exact)
  [S3_NQ60 vs ref_s3_atr_NQ_1h, lvr column lvr] exit 0: VERDICT: MATCH (37326 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 6171 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.01e-11, max rel 1.83e-12 at bar 3665
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 6171 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 1.26e-12 at bar 1384
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 6171 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 2.81e-12, max rel 2.81e-12 at bar 2890
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_ES5 vs ref_s3_atr_ES_5m_b8000, lvr column lvr] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 4.26e-11 at bar 401
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 2.34e-11 at bar 974
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 6.24e-11, max rel 6.24e-11 at bar 1535
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_ES5_last8000 vs ref_s3_atr_ES_5m_s8786, lvr column lvr] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 4.11e-11 at bar 4683
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 1.95e-11 at bar 103
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.77e-11, max rel 5.77e-11 at bar 7518
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_BTC60 vs ref_s3_atr_BTC_1h_b8000, lvr column lvr_p10] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 5e-11 at bar 6074
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 5e-11 at bar 5127
      [OK ] 'PARITY S3 lvr [L2]' = lvr_p10 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 5e-11 at bar 4030
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_BTC60_last8000 vs ref_s3_atr_BTC_1h_s122206, lvr column lvr] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.02e-11, max rel 7.69e-13 at bar 941
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.06e-11, max rel 3.07e-13 at bar 5968
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 8.67e-13, max rel 8.26e-13 at bar 5808
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
B2: PASS
B3 · GAP flags on the E5 R10.2 CME roll bars (reported; exit 0 = every listed bar agrees with the reference)
  [S3_NQ60] exit 0
      | kind | bar open (UTC) | bar | O − C[1] | A[1] ref | A[1] Pine | ratio | GAP ref | GAP Pine | agree |
      |---|---|---|---|---|---|---|---|---|---|
      | roll | 2025-06-08T22:00:00Z | 1242 | +236.00 | 72.819339 | 72.819339 | 3.241 | 0 | 0 | yes |
      | roll | 2025-09-01T00:00:00Z | 2613 | +247.25 | 55.829474 | 55.829474 | 4.429 | 1 | 1 | yes |
      | roll | 2025-12-14T23:00:00Z | 4309 | +260.75 | 96.192790 | 96.192790 | 2.711 | 0 | 0 | yes |
      | roll | 2026-03-15T22:00:00Z | 5747 | +164.75 | 109.875195 | 109.875195 | 1.499 | 0 | 0 | yes |
      VERDICT: GAP flags agree on every listed bar
  [S3_ES5_last8000] exit 0
      | kind | bar open (UTC) | bar | O − C[1] | A[1] ref | A[1] Pine | ratio | GAP ref | GAP Pine | agree |
      |---|---|---|---|---|---|---|---|---|---|
      | roll | 2026-03-15T22:00:00Z | 1727 | +34.50 | 5.286762 | 5.286762 | 6.526 | 1 | 1 | yes |
      VERDICT: GAP flags agree on every listed bar
B3: PASS
B4 · HOLE == (dtMin - tf > 240) on every bar; integInH == integ_in_h(GAP | HOLE, 30) on every dataOK bar
  [S3_NQ60] 6271 bars: HOLE 64 expected, 64 flagged, 0 mismatches; integInH on 1820 of 6258 dataOK bars, 0 mismatches; GAP bars 3
  [S3_ES5] 8000 bars: HOLE 7 expected, 7 flagged, 0 mismatches; integInH on 210 of 7987 dataOK bars, 0 mismatches; GAP bars 2
  [S3_ES5_last8000] 8000 bars: HOLE 6 expected, 6 flagged, 0 mismatches; integInH on 180 of 7987 dataOK bars, 0 mismatches; GAP bars 4
  [S3_BTC60] 8000 bars: HOLE 0 expected, 0 flagged, 0 mismatches; integInH on 180 of 7985 dataOK bars, 0 mismatches; GAP bars 6
  [S3_BTC60_last8000] 8000 bars: HOLE 4 expected, 4 flagged, 0 mismatches; integInH on 120 of 7987 dataOK bars, 0 mismatches; GAP bars 0
B4: PASS
B5 · PARITY S2 DOL Price equals DOL Price on every bar (NQ 1h, ES 5m, BTC 1h)
  [NQ60] 6271 bars, DOL Price set on 6256: 0 mismatches
  [ES5] 8000 bars, DOL Price set on 7975: 0 mismatches
  [BTC60] 8000 bars, DOL Price set on 7670: 0 mismatches
B5: PASS
B6 · PineTS ms/bar, S3 against S2 (reported, not gated; the S3 engine runs on every bar, S2's on the last 5000)
  [NQ60] S3 3.70 ms/bar (6271 bars, 23180 ms); S2 3.16 ms/bar (6271 bars, 19803 ms)
  [ES5] S3 3.02 ms/bar (8000 bars, 24141 ms); S2 2.36 ms/bar (8000 bars, 18903 ms)
  [BTC60] S3 3.32 ms/bar (8000 bars, 26549 ms); S2 2.65 ms/bar (8000 bars, 21230 ms)
  [ES5_last8000] S3 2.67 ms/bar (8000 bars, 21343 ms); S2 no log
  [BTC60_last8000] S3 5.52 ms/bar (8000 bars, 44146 ms); S2 no log
B6: REPORTED
B7 · validator: 0 errors and no new error or warning against S2
  S2: 0 errors, 1 warnings; lints 0/3/8
  S3: 0 errors, 1 warnings; lints 0/3/10
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX4|2|barstate.isrealtime; lines #
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX4|2|timenow (wall clock); lines #
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX5|2|barstate.isrealtime/ishistory: PineTS #.#.# marks the last bar of a closed historical dataset realtime (probe P#); lines #,
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX4|2|last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines #
    gone vs S2 (0 vs 1): apex-lint|APX4|2|last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines #, #, #
    gone vs S2 (0 vs 1): apex-lint|APX5|2|barstate.isrealtime/ishistory: PineTS #.#.# marks the last bar of a closed historical dataset realtime (probe P#); lines #
B7: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S3.pine` sha256 `51c25f8fd39378557c53e60ad584736f80d05b10d05dc940347a6889b8aceece`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S3 GATE: PASS**

## S3 step writer notes · 2026-12-05

**Record of S3:** the gate entry of 2026-12-05T07:41:30Z above (file and snapshot sha256 `51c25f8f…`, `behavioural/S3.sh`
sha256 `15cafa82…`). The working `.pine` equalled `snapshots/S2.pine` when this step started. Part of the S3 work in
progress (the header, §01, the inputs, §03-§07) was swept into the session-sync commits `bdbee0f` and `dd88e14`
("dev-notes: sync research and workflow state", 07:24 UTC) when the session ran out of tokens; those were not step
commits and no gate ran on them. The S3 commit completes the step; the diff below and the gate are against
`snapshots/S2.pine`. `indicators/dol_engine.pine` was not edited.

### Scope delivered (S3 card)
1. **§01 constants** (ARCH §5, §6.1-§6.3, §7.1-§7.2, §12.3):
   - number types `NK1`-`NK4`, `NKR`; evidence levels `LV1`-`LV5`;
   - the 14 lifecycle states `ST_DISCOVERED` (1) … `ST_EXPIRED` (14) (`ST_SWEPT` = 7 is state 7b; 7a is the `…Live` flag);
   - candidate kinds `KD_*` and sources `SRC_*` (numbering below, Decision 9);
   - 25 reason-code bits `RC_*` (2^0 … 2^24; Pine has no bitwise operators, so a bit is tested as `(rc / b) % 2 == 1`);
   - abstention codes `N_WARMUP` (N0) … `N_SCEN_LIVE` (N19), in the ARCH §12.3 order;
   - data-quality states: feature `DQ_VALID` … `DQ_UNAVAILABLE` (0-5), subsystem `DQ_OK` … `DQ_BLOCKED` (10-13);
   - M01/M02 parameters `GAP_ATR` = 4, `HOLE_MS` = 4 h, `WARM_BARS` = 513, `INTEG_RING` = 120;
   - asset classes `AC_*` and TF groups `TFG_*` (MATH F-05); the one whitelisted band text `BAND_TXT` = "80% range".
2. **§04 helpers:** `f_tag(k, lvl)` ("K2·L4", "R·L2", "L2"), `f_fmtProb(p, k, hw)` (the only "%" printer: K4 or R
   only), `f_fmtNum(x, fmt, unit)` ("—" for na), `f_tau()` = floor(`time` / tf_ms), `f_assetClass`, `f_tfGroup`,
   `f_dqSub` (feature state → subsystem state, ARCH §6.3), `f_delayedLive`.
3. **§07 M02:** TR = `ta.tr(true)`; A = `ta.atr(14)` (the "ATR Length" input `atrLen` is removed); Ā = `ta.rma(TR, 100)`;
   ATR200 and `atrE`; `lvr` = ln(A/Ā) and `uBl` = sqrt(A·Ā), both guarded by A > 0 and Ā > 0; `tickVal` = mintick ×
   pointvalue; `assetClass`, `tfGroup`. v2's `atr` is renamed `atr14` everywhere (43 uses), `atrSlow` is gone.
4. **§07 M01:** `stdChart`; `gapBar` (|O − C[1]| > 4·A[1], false while A[1] is na); `holeBar` (Decision 1);
   `integFlag` (1 GAP, 2 HOLE, 3 both); `warm` (`bar_index >= 513`); `dataOK` (OHLC and `time` present, A not na and
   A > 0; no warm-up inside); feature states `dqOHLC`, `dqA`, `dqAbar`, `dqTV`; subsystem states `dqData` (WARMING
   until bar 513) and `dqChart`; `delayedLive` (§14, display only, the only `timenow` use).
5. **State object (ARCH §5 scoping rules):** `type M01State` (§03) with the integrity ring `ringBar`/`ringFlag`
   (`// cap 120 each`), `lastBar`, `nGap`, `nHole`, `integInH`; one `var M01State s01` (§11); `method stepE0` (§12),
   called as the first statement of the engine (E0). It pushes the flags of every bar since its last run (a history
   read of the global `integFlag`, at most 119 bars back), evicts entries older than 120 bars and sets `integInH` =
   any GAP / HOLE in (t − H, t] (MATH F-06; H = 30 until S10).
6. **Every-bar engine:** the engine block is `if barstate.isconfirmed and dataOK`. `calcBars`, the "Engine" group,
   `inCalc` with its wrapper around steps 16-20, and the pre-calc trim branch are removed; steps 16-20 run on every
   engine bar. The ledger starts at `bar_index >= warmup` (was: `warmup` bars after the calculation window's start).
   `tailBar` is kept for drawing refresh only and moved out of §13 (Decision 6).
7. **"%" strings:** "Ledger Hit %" → "Ledger hit rate [R]" (a ratio k/n in [0, 1], precision 3); the "Delivery Level"
   option "CE 50%" → "CE (midpoint)" (same default and the same `delivAt` = 0.5). L-PCT, L-LBI and L-TIME pass as
   blocking lints.
8. **Section markers** `// §NN` for §00-§07 and §10-§17 (ARCH §5 layout). §08 and §09 do not exist yet: the requests
   and session trackers stay in §10 until S4 and S6 move them.
9. **Display:** the bias table gains a "⚠ FEED · DELAYED" row (2 × 7 table) while `delayedLive`; the secondary-target
   label and the zone tooltip print their distance through `f_fmtNum` + `f_tag(0, LV2)` (same text, "—" for na).
- **Inputs:** 59 → 57. **Plots:** 4 (renamed "Ledger hit rate [R]") + 10 transient PARITY plots = 14, plus 3
  alertconditions (RC-PLOT 17 of 64).
- **Transient parity plots added** (BUILD_PLAN §1, constant colour, S20 removes them): "PARITY S3 ATR14 [L2]",
  "PARITY S3 ATR100 [L2]", "PARITY S3 lvr [L2]", "PARITY S3 GAP flag [L3]", "PARITY S3 HOLE flag [L3]",
  "PARITY S3 integInH [L3]", "PARITY S3 dataOK [L2]", "PARITY S3 tau [L2]". The two S2 PARITY plots remain.

### Decisions
1. **HOLE without a session template.** ARCH says "> 4 h break inside a session"; the session template (F-24) arrives
   with S6. FEATURE_REGISTRY DQ-02 sets "unknown template → every > 4 h gap is a HOLE", so S3 flags a HOLE when more
   than 4 h pass between the previous bar's close (`time_close[1]`, else `time[1]` + tf) and this bar's open. On the
   runs this equals the reference input dtMin − tf > 240 min exactly (B4), so weekends and holidays are HOLEs and
   `integInH` is true on 29 % of NQ 1h dataOK bars (1,820 of 6,258). Nothing reads `integInH` before S10; S6 narrows
   HOLE to unscheduled breaks.
2. **`atrE` keeps v2's fallback** `math.max(nz(A), nz(ATR200, nz(A)))`: A on bars 13-198, before ATR200 exists. The
   ejection and registry rules need a unit from the first engine bar. The reference reads the strict `math.max`
   (na until bar 199) and marks the difference informational (ref_s3_atr.md §5); `atrE` is not a parity column.
3. **`dataOK` requires A > 0**, not only A present (MATH §0.3: A ≤ 0 is INVALID → BLOCKED). It differs only on BTC
   2012 bars 13-14 (A = 0), where the reference reads the same way.
4. **`warm` = 0-based `bar_index >= 513`**, the bar from which the 500-bar percentile of A exists (MATH F-07).
5. **`f_fmtProb` also requires `hw` present.** ARCH §7.3's sketch guards `p` only; without the guard a missing
   interval would print "64% ±NaN". It returns "" instead, as for any non-K4/R number.
6. **`tailBar` lives in a "§14 LIVE · pre-engine part" before §13.** It is the drawing-refresh scope (ARCH §2
   principle 4) and the file's only `last_bar_index` use; it never decides state. The pre-engine live part also holds
   the live sweep, which must be read before the engine can replace the committed target on the same bar.
7. **Ledger hit rate is a ratio, not a percent.** The data window has no formatter, so the plot carries k/n with
   precision 3 and the type tag [R] in the title; `f_fmtProb` prints it as a percent only once S15 supplies its
   interval.
8. **Data-quality states are computed but have no consumer yet.** `dqData` feeds the marker gate and the chip
   (S10-S16); the ledger is not yet gated by `stdChart` (S15).
9. **`KD_*` / `SRC_*` numbering keeps v2's codes** (`Level.kind` 0-5, `Level.src` 0-7), so S7's retyping of `Level` to
   `Liq` keeps every stored value. v2's breaker kinds 6 and 7 stay reserved until S8 turns a breaker into an OB kind
   with `RC_BREAKER`; the range edges and the opening gap therefore start at 8.
10. **Registry stride** `bar_index % 5` is unchanged: τ mod 5 (ARCH P-14) is assigned to S7 (M175).
11. **`delayedLive` is shown as a bias-table row** (the only display element that exists before S15's chip and alert
    suffix); it is not read by §13 and not written to state.
12. **gate_steps.conf:** an S3 line is appended: core plots "DOL Price,DOL Dist ATR [L2]", warm-up 513 (a bar count
    now that the window is gone), G5 signal "DOL Price". Earlier lines are unchanged.

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · HOLE "inside a session"** (ARCH §3.1 row 01, BUILD_PLAN S3) cannot be evaluated before S6's template;
  FEATURE_REGISTRY DQ-02's conservative rule is used (Decision 1). The reference card requires S3's HOLE to be a
  subset of dtMin − tf > 240; it is equal.
- **D2 · Line references.** The card's `calcBars`/`inCalc` line numbers (L99, L1647, L2091-L2268) are DOL v2's; they
  were mapped to the S2 file by identifier.
- **D3 · §14 before §13.** ARCH §5 lists §14 Live after §13; the pre-engine live part (Decision 6) precedes it. The
  lints key on the marker, not the order.
- **D4 · Announcement bookkeeping writes `var` in §14.** `annNow` sets `lastAnnId`/`annPend` after the engine on the
  confirmed bar (inherited from v2). ARCH §5 says §14 never writes `var`; S15 moves the alerts into engine step E17.
- **D5 · Parity plot titles.** ref_s3_atr.md names the plots "ATR14 [L2]" etc.; they carry the "PARITY S3 " prefix of
  the transient-plot rule (S2 precedent), and `behavioural/S3.sh` maps those titles.

### Left for later steps (exported or computed, no consumer yet; owner in brackets)
- `integInH`, `nGap`, `nHole`, `warm`, the `dq*` states, `stdChart` [S10 Stale eligibility, marker gate N0-N2; S15-S16].
- `atr100`, `lvr`, `uBl` [S9 volatility regime], `tickVal` [S13 costs], `assetClass`, `tfGroup` [S10 prior cell, S13].
- `f_fmtProb` (no K4/R value yet), `BAND_TXT` (cone band) [S11-S15].
- The 10 transient PARITY plots [S20].
- L-REQ findings (requests in §10) [S4]; the "Accuracy Engine" group name trips L-WORDS (report-only) [S15/S17].
- PineTS cost is up 17-28 % per bar against S2 (B6), far from the card's "more than triples" rollback rule; the
  TradingView time limit on 20k-40k-bar charts is P6-R1's (user Profiler) [Phase 6].

### Acceptance evidence (S3 card)
- **G1-G5, B and G6:** PASS (gate entry above).
  - G1: validator 0 errors, 1 warning (`nextId`, inherited); APX lints 0 errors, the 3 APX3 warnings inherited.
  - G2: pynescript parsed every changed chunk against `snapshots/S2.pine`.
  - G3: L-PCT, L-LBI, L-TIME blocking and clean; RC-PLOT 17 of 64; 0 blocking reality findings.
  - G4: "DOL Price" non-na on 100.00 / 99.92 / 97.49 % of the bars after bar 513 (NQ / ES / BTC).
  - G5 (card "reload dependence", default inputs): 0 mismatches on "DOL Price" at all 6 cuts on NQ 1h (5771-6195) and
    GC 1h (587-1011), and 0 alert differences; self-test 12/12 on both. (v2: 186-779 changed bars.)
- **B1:** `calcBars`, `inCalc`, `atrLen`, `atrSlow`, `G_ENG` and the strings "Ledger Hit %", "Calculation Depth",
  "ATR Length" are gone (each existed in S2); `ta.atr(14)`, `ta.tr(true)`, `ta.rma(trB, 100)` are literal; the gate is
  exactly `if barstate.isconfirmed and dataOK` with E0 first; `last_bar_index` is on the `tailBar` line only and
  `timenow` in `f_delayedLive` only; §01 holds 14 ST_, 9 KD_, 15 SRC_, 25 RC_ bits, N0-N19 once each, 10 DQ_ states.
- **B2 (card parity, ref_s3_atr.py):** MATCH on all five runs (NQ 1h; ES 5m first and last 8,000; BTC 1h first and last
  8,000): atr14 / atr100 / lvr max abs ≤ 6.24e-11 (max rel ≤ 6.24e-11) from bar 100, BTC 2012 lvr against `lvr_p10`
  (5e-11); GAP flag, dataOK and tau exact on every bar.
- **B3 (card "reported"):** on NQ 1h the 4·A[1] rule flags 1 of the 4 E5 R10.2 roll switches (2025-09-01, ratio
  4.43; 3.24 / 2.71 / 1.50 on the others); ES 5m flags its 2026-03-15 roll (6.53). Pine and the reference agree on
  every listed bar. So `integInH` misses 3 of 4 NQ 1h rolls, as the reference card predicted (MATH F-06 counts a roll
  only as a GAP).
- **B4:** HOLE = reference input on every bar (64 / 7 / 6 / 0 / 4 bars); `integInH` = `integ_in_h(GAP | HOLE, 30)` on
  every dataOK bar of all five runs (0 mismatches).
- **B5:** "PARITY S2 DOL Price" still equals "DOL Price" on every bar (NQ / ES / BTC), now on all bars.
- **B6 (card cost baseline; PineTS, machine-dependent, not a TradingView figure):** NQ 1h 3.70 ms/bar (S2 3.16), ES 5m first
  8,000 3.02 (S2 2.36), BTC 1h 2012 3.32 (S2 2.65): +17 % / +28 % / +25 %, the every-bar engine against S2's last-5,000
  window. The last 8,000 bars give ES 2.67 and BTC 2025-26 5.52 ms/bar (no S2 run). The S2 figures are its recorded
  re-run, not a same-load pair. The card's rollback rule (more than triple) is not reached.
- **B7:** validator 0 errors; no new error or warning against S2 (new info items: the `timenow` / `isrealtime`
  helper and the `tailBar` line).
- Alert volume: "New iFVG Formed" events are unchanged against S2 (1,442 / 1,990 / 2,022 incl. alertconditions);
  "New DOL Target Active" and "DOL Target Swept" grow with the engine now running on all bars (NQ 1,765 vs 1,417
  alert() events), at the same per-bar rate (S2's D4 churn note stands; S10 owns rarity).
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts (the delayed-feed row), Profiler (OFFLINE_TOOLCHAIN §6).

### NOTE FOR THE S3 REVIEWER (added 2026-12-06 09:15 UTC by the orchestrator)
The S3 build (commit cad4db8) was committed just BEFORE the verification reconciliation (commit 62155b5) changed the
S3 card. Review S3 against the CURRENT card, and check in particular the two changes that landed after the build:
- E12-26: the cost root set 𝒞 applies only when syminfo.type == "futures" (cost presets by syminfo.type and exchange
  prefix, not by root);
- E13-23: L-TIME also flags barstate.ishistory.
Edits to APEX_ULTIMATE.pine, lint_apex.sh, lint_controls/{good,bad}.pine and lint_selftest.sh in sync commit
9b30110 (diff it against cad4db8 / snapshots/S3.pine) come from an earlier S3 review attempt that the usage limit stopped (ARCH RESUME NOTE applies:
verify them and continue from them).

## S3 gate · 2026-12-06T09:25:42Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c` (2197 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S2.pine` sha256 `4a6da50554ce522bb7bc1781e53afba921c540ed120867e3ab4d7c52fe94e6a9`
- git HEAD `06455bb`; config line (gate_steps.conf): `S3|DOL Price,DOL Dist ATR [L2]|513|DOL Price|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 10 info | file sha256 6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1649: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S2.pine`)
```
OK c001_L66
OK c002_L73
OK c003_L74
OK c004_L75
OK c005_L76
OK c006_L77
OK c007_L79
OK c008_L80
OK c009_L81
OK c010_L82
OK c011_L83
OK c012_L87
OK c013_L88
OK c014_L89
OK c015_L90
OK c016_L91
OK c017_L92
OK c018_L93
OK c019_L94
OK c020_L95
OK c021_L96
OK c022_L97
OK c023_L98
OK c024_L99
OK c025_L100
OK c026_L105
OK c027_L106
OK c028_L107
OK c029_L108
OK c030_L109
OK c031_L110
OK c032_L111
OK c033_L112
OK c034_L113
OK c035_L117
OK c036_L118
OK c037_L119
OK c038_L120
OK c039_L121
OK c040_L122
OK c041_L123
OK c042_L124
OK c043_L125
OK c044_L126
OK c045_L127
OK c046_L128
OK c047_L129
OK c048_L130
OK c049_L131
OK c050_L136
OK c051_L137
OK c052_L138
OK c053_L139
OK c054_L140
OK c055_L141
OK c056_L142
OK c057_L143
OK c058_L144
OK c059_L145
OK c060_L146
OK c061_L147
OK c062_L148
OK c063_L149
OK c064_L150
OK c065_L151
OK c066_L152
OK c067_L153
OK c068_L154
OK c069_L155
OK c070_L156
OK c071_L157
OK c072_L158
OK c073_L159
OK c074_L160
OK c075_L163
OK c076_L164
OK c077_L165
OK c078_L166
OK c079_L167
OK c080_L168
OK c081_L169
OK c082_L170
OK c083_L171
OK c084_L172
OK c085_L173
OK c086_L174
OK c087_L175
OK c088_L176
OK c089_L177
OK c090_L178
OK c091_L179
OK c092_L180
OK c093_L181
OK c094_L182
OK c095_L186
OK c096_L187
OK c097_L188
OK c098_L189
OK c099_L190
OK c100_L191
OK c101_L192
OK c102_L193
OK c103_L194
OK c104_L195
OK c105_L198
OK c106_L199
OK c107_L200
OK c108_L201
OK c109_L203
OK c110_L204
OK c111_L205
OK c112_L206
OK c113_L207
OK c114_L208
OK c115_L209
OK c116_L213
OK c142_L265
OK c165_L305
OK c175_L326
OK c216_L395
OK c217_L403
OK c221_L460
OK c222_L482
OK c223_L487
OK c224_L493
OK c225_L498
OK c226_L504
OK c227_L510
OK c228_L520
OK c229_L525
OK c230_L531
OK c252_L713
OK c260_L755
OK c265_L938
OK c266_L947
OK c267_L948
OK c268_L949
OK c269_L950
OK c270_L953
OK c271_L955
OK c272_L956
OK c273_L958
OK c274_L959
OK c275_L960
OK c276_L965
OK c277_L970
OK c278_L971
OK c279_L973
OK c280_L975
OK c281_L978
OK c282_L981
OK c283_L983
OK c284_L984
OK c285_L985
OK c286_L986
OK c287_L989
OK c288_L990
OK c298_L1007
OK c302_L1013
OK c303_L1014
OK c306_L1017
OK c308_L1021
OK c309_L1022
OK c310_L1023
OK c358_L1098
OK c359_L1105
OK c395_L1150
OK c396_L1159
OK c414_L1405
OK c415_L1424
OK c417_L1460
OK c418_L1487
OK c427_L1503
OK c428_L1511
OK c429_L2023
OK c430_L2026
OK c432_L2031
OK c438_L2048
OK c443_L2059
OK c444_L2063
OK c445_L2141
OK c446_L2144
OK c449_L2175
OK c450_L2180
OK c453_L2184
OK c456_L2188
OK c457_L2190
OK c458_L2191
OK c459_L2192
OK c460_L2193
OK c461_L2194
OK c462_L2195
OK c463_L2196
OK c464_L2197
SUMMARY: 194 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S3) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S3 schedule)
  section markers: present | statements: 1596 | request.* calls: 6 (6 unique; 51 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    REPORT    6 finding(s)  findings (report-only)
  L-TAG    REPORT   10 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L224: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-REQ (REPORT): 6 finding(s)
  L1021: request.security is outside §08 (section 10)
        > [htfBiasR, htfIBR, htfRH, htfRL, htfPvH, htfPvL, htfPvHT, htfPvLT, htfHV, htfLV, htfProtH, htfProtL, htfBia...
  L1022: request.security is outside §08 (section 10)
        > [stfBiasR, stfIBR, stfRH, stfRL, stfPvH, stfPvL, stfPvHT, stfPvLT, stfHV, stfLV, stfProtH, stfProtL, stfBia...
  L1023: request.security is outside §08 (section 10)
        > [exeBiasR, exeIBR, exeRH, exeRL, exePvH, exePvL, exePvHT, exePvLT, exeHV, exeLV, exeProtH, exeProtL, exeBia...
  L1050: request.security is outside §08 (section 10)
        > [hfDir, hfTop, hfBot, hfQ, hfT] = request.security(syminfo.tickerid, f_tfSafe(tfH), f_htfFvg(fvgMin, dispMu...
  L1065: request.security is outside §08 (section 10)
        > [pdHx, pdLx] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1]], lookahead = barmerge.lo...
  L1066: request.security is outside §08 (section 10)
        > [pwHx, pwLx] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1]], lookahead = barmerge.lo...
--- L-TAG (REPORT): 10 finding(s), first 8 shown
  L1373: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2039: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2042: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2044: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2115: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2134: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L2181: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L2185: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 4
  L1021: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1022: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1023: expression f_structure(biasLen) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1050: expression f_htfFvg(fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S3)
  section markers: present | logical lines: 1596 | functions/methods: 60 (4 history-dependent: f_structure, f_htfFvg, f_sessTrack, f_changedT) | globals: 432
  diff-aware blocking: on, 502 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S2.pine
  plot counts: 17 of 64 (17 calls; 0 with a series colour) | transient parity plots: 10 of 31 :: PARITY S2 DOL Price, PARITY S2 Nearest In-Band, PARITY S3 ATR14 [L2], PARITY S3 ATR100 [L2], PARITY S3 lvr [L2], PARITY S3 GAP flag [L3], PARITY S3 HOLE flag [L3], PARITY S3 integInH [L3], PARITY S3 dataOK [L2], PARITY S3 tau [L2]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1107 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1108 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1109 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1110 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1111 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1114 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1115 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1116 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L2046 alertcondition=1, L2047 alertcondition=1, L2048 alertcondition=1, L2181 plot=1, L2183 plot=1, L2184 plot=1, L2185 plot=1, L2187 plot=1, L2188 plot=1, L2190 plot=1, L2191 plot=1, L2192 plot=1, L2193 plot=1, L2194 plot=1, L2195 plot=1, L2196 plot=1, L2197 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 23892 ms | 14 plots | 6742 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:885, PARITY S2 DOL Price:6256, PARITY S2 Nearest In-Band:6255, PARITY S3 ATR14 [L2]:6258, PARITY S3 ATR100 [L2]:6172, PARITY S3 lvr [L2]:6172, PARITY S3 GAP flag [L3]:6271, PARITY S3 HOLE flag [L3]:6271, PARITY S3 integInH [L3]:6271, PARITY S3 dataOK [L2]:6271, PARITY S3 tau [L2]:6271
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 23892 ms = 3.81 ms/bar (machine-dependent, not a TradingView figure) | 14 plots | 6742 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 829/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 24504 ms | 14 plots | 7406 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7975, DOL Dist ATR [L2]:7975, Ledger hit rate [R]:7690, Swept DOL Price:856, PARITY S2 DOL Price:7975, PARITY S2 Nearest In-Band:7973, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 24504 ms = 3.06 ms/bar (machine-dependent, not a TradingView figure) | 14 plots | 7406 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7481/7487 bars after warm-up (99.92 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7481/7487 bars after warm-up (99.92 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 812/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7481/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7479/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 27596 ms | 14 plots | 6502 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7670, DOL Dist ATR [L2]:7670, Ledger hit rate [R]:7699, Swept DOL Price:530, PARITY S2 DOL Price:7670, PARITY S2 Nearest In-Band:7626, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 27596 ms = 3.45 ms/bar (machine-dependent, not a TradingView figure) | 14 plots | 6502 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7299/7487 bars after warm-up (97.49 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7299/7487 bars after warm-up (97.49 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 517/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7299/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7264/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 21411 ms, 14 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S3_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 4130 ms, 14 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S3_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S3.sh`, sha256 `0002d3caac7112ccd2f3d31035f45995b9e49ba57268c3016895ae46beb1f510`)
```
B1 · removed identifiers gone, S3 foundations present (static; comments stripped, strings masked)
  §01: 14 ST_, 9 KD_, 15 SRC_, 25 RC_ bits, 20 N_ codes, 10 DQ_ states
  sections present: 00 01 02 03 04 05 06 07 10 11 12 13 14 15 16 17; interfaces checked: 29
B1: PASS
Runs (S3 = apex/APEX_ULTIMATE.pine sha256 6d5e841199c6d375…)
  reuse apex/APEX_TESTS/phase5/out/S3_NQ60.json (script 6d5e841199c6…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S3_BTC60.json (script 6d5e841199c6…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S3_ES5.json (script 6d5e841199c6…, data f3d575147e4e…)
  run   apex/APEX_TESTS/phase5/out/S3_ES5_last8000.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --skip 8786
  run   apex/APEX_TESTS/phase5/out/S3_BTC60_last8000.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/BTC_1h.csv.gz --tf 60 --symbol BTC --skip 122206
References (ref_s3_atr.py sha256 e726e343cb6372b5…)
B2 · parity with ref_s3_atr.py (atr14, atr100, lvr: 1e-9·max(1,|x|) from bar 100; GAP flag, dataOK, tau exact)
  [S3_NQ60 vs ref_s3_atr_NQ_1h, lvr column lvr] exit 0: VERDICT: MATCH (37326 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 6171 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.01e-11, max rel 1.83e-12 at bar 3665
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 6171 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 1.26e-12 at bar 1384
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 6171 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 2.81e-12, max rel 2.81e-12 at bar 2890
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_ES5 vs ref_s3_atr_ES_5m_b8000, lvr column lvr] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 4.26e-11 at bar 401
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 2.34e-11 at bar 974
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 6.24e-11, max rel 6.24e-11 at bar 1535
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_ES5_last8000 vs ref_s3_atr_ES_5m_s8786, lvr column lvr] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 4.11e-11 at bar 4683
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 1.95e-11 at bar 103
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.77e-11, max rel 5.77e-11 at bar 7518
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_BTC60 vs ref_s3_atr_BTC_1h_b8000, lvr column lvr_p10] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 5e-11 at bar 6074
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 5e-11 at bar 5127
      [OK ] 'PARITY S3 lvr [L2]' = lvr_p10 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5e-11, max rel 5e-11 at bar 4030
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  [S3_BTC60_last8000 vs ref_s3_atr_BTC_1h_s122206, lvr column lvr] exit 0: VERDICT: MATCH (47700 values in 6 columns)
      [OK ] 'PARITY S3 ATR14 [L2]' = atr14 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.02e-11, max rel 7.69e-13 at bar 941
      [OK ] 'PARITY S3 ATR100 [L2]' = atr100 (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 5.06e-11, max rel 3.07e-13 at bar 5968
      [OK ] 'PARITY S3 lvr [L2]' = lvr (tol, warm-up 100): 7900 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 8.67e-13, max rel 8.26e-13 at bar 5808
      [OK ] 'PARITY S3 GAP flag [L3]' = gapBar (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 dataOK [L2]' = dataOK (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S3 tau [L2]' = tau (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
B2: PASS
B3 · GAP flags on the E5 R10.2 CME roll bars (reported; exit 0 = every listed bar agrees with the reference)
  [S3_NQ60] exit 0
      | kind | bar open (UTC) | bar | O − C[1] | A[1] ref | A[1] Pine | ratio | GAP ref | GAP Pine | agree |
      |---|---|---|---|---|---|---|---|---|---|
      | roll | 2025-06-08T22:00:00Z | 1242 | +236.00 | 72.819339 | 72.819339 | 3.241 | 0 | 0 | yes |
      | roll | 2025-09-01T00:00:00Z | 2613 | +247.25 | 55.829474 | 55.829474 | 4.429 | 1 | 1 | yes |
      | roll | 2025-12-14T23:00:00Z | 4309 | +260.75 | 96.192790 | 96.192790 | 2.711 | 0 | 0 | yes |
      | roll | 2026-03-15T22:00:00Z | 5747 | +164.75 | 109.875195 | 109.875195 | 1.499 | 0 | 0 | yes |
      VERDICT: GAP flags agree on every listed bar
  [S3_ES5_last8000] exit 0
      | kind | bar open (UTC) | bar | O − C[1] | A[1] ref | A[1] Pine | ratio | GAP ref | GAP Pine | agree |
      |---|---|---|---|---|---|---|---|---|---|
      | roll | 2026-03-15T22:00:00Z | 1727 | +34.50 | 5.286762 | 5.286762 | 6.526 | 1 | 1 | yes |
      VERDICT: GAP flags agree on every listed bar
B3: PASS
B4 · HOLE == (dtMin - tf > 240) on every bar; integInH == integ_in_h(GAP | HOLE, 30) on every dataOK bar
  [S3_NQ60] 6271 bars: HOLE 64 expected, 64 flagged, 0 mismatches; integInH on 1820 of 6258 dataOK bars, 0 mismatches; GAP bars 3
  [S3_ES5] 8000 bars: HOLE 7 expected, 7 flagged, 0 mismatches; integInH on 210 of 7987 dataOK bars, 0 mismatches; GAP bars 2
  [S3_ES5_last8000] 8000 bars: HOLE 6 expected, 6 flagged, 0 mismatches; integInH on 180 of 7987 dataOK bars, 0 mismatches; GAP bars 4
  [S3_BTC60] 8000 bars: HOLE 0 expected, 0 flagged, 0 mismatches; integInH on 180 of 7985 dataOK bars, 0 mismatches; GAP bars 6
  [S3_BTC60_last8000] 8000 bars: HOLE 4 expected, 4 flagged, 0 mismatches; integInH on 120 of 7987 dataOK bars, 0 mismatches; GAP bars 0
B4: PASS
B5 · PARITY S2 DOL Price equals DOL Price on every bar (NQ 1h, ES 5m, BTC 1h)
  [NQ60] 6271 bars, DOL Price set on 6256: 0 mismatches
  [ES5] 8000 bars, DOL Price set on 7975: 0 mismatches
  [BTC60] 8000 bars, DOL Price set on 7670: 0 mismatches
B5: PASS
B6 · PineTS ms/bar, S3 against S2 (reported, not gated; the S3 engine runs on every bar, S2's on the last 5000)
  [NQ60] S3 3.81 ms/bar (6271 bars, 23892 ms); S2 3.16 ms/bar (6271 bars, 19803 ms)
  [ES5] S3 3.06 ms/bar (8000 bars, 24504 ms); S2 2.36 ms/bar (8000 bars, 18903 ms)
  [BTC60] S3 3.45 ms/bar (8000 bars, 27596 ms); S2 2.65 ms/bar (8000 bars, 21230 ms)
  [ES5_last8000] S3 2.90 ms/bar (8000 bars, 23169 ms); S2 no log
  [BTC60_last8000] S3 5.88 ms/bar (8000 bars, 47045 ms); S2 no log
B6: REPORTED
B7 · validator: 0 errors and no new error or warning against S2
  S2: 0 errors, 1 warnings; lints 0/3/8
  S3: 0 errors, 1 warnings; lints 0/0/10
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX4|2|barstate.isrealtime; lines #
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX4|2|timenow (wall clock); lines #
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX5|2|barstate.isrealtime/ishistory: PineTS #.#.# marks the last bar of a closed historical dataset realtime (probe P#); lines #,
    new info (not gated) vs S2 (1 vs 0): apex-lint|APX4|2|last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines #
    gone vs S2 (0 vs 3): apex-lint|APX3|1|request.security(..., lookahead_on) evaluates user function 'f_structure()', whose returned value(s) 'bias', 'ibias' carry 
    gone vs S2 (0 vs 1): apex-lint|APX4|2|last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines #, #, #
    gone vs S2 (0 vs 1): apex-lint|APX5|2|barstate.isrealtime/ishistory: PineTS #.#.# marks the last bar of a closed historical dataset realtime (probe P#); lines #
B7: PASS
B8 · §04 helpers on fixed arguments (S3 review; probes/s3_helpers.pine appended in PineTS, NQ 1h first 600 bars):
     asset class 𝒞 root sets only for futures (card; MATH F-05; E12 R10 pass 2), f_tfGroup, f_tag, f_fmtProb, f_fmtNum,
     f_dqSub; the chart's own class on NQ1! (EQIDX) and on a stock whose root is CL (OTHER, r10c_sym_stock_cl.json)
  [NQ] 17 probe rows on 600 bars, chart assetClass expected 1: ok
  [STOCK_CL] 17 probe rows on 600 bars, chart assetClass expected 0: ok
B8: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S3.pine` sha256 `6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S3 GATE: PASS**

## S3 independent review · 2026-12-06

**Reviewer's scope:** the S3 change (S2 → S3 diff; step commit `cad4db8`, plus the two edits that an earlier,
interrupted attempt at this review left in sync commit `9b30110`) against the S3 card as reconciled after the build
(BUILD_PLAN §1-§2, commit `62155b5`), ARCH §2, §3.1 rows 01-02, §4.1-§4.2 E0, §5 (layout and scoping rules), §6.1-§6.3,
§7.1-§7.3, §8.2, §15 rules 1, 4, 8, 9, 13, §16, MATH F-01…F-07, FEATURE_REGISTRY NRM-02…NRM-09 and DQ-01…DQ-07, the DOL
spec reason-code table and E14 Addendum A. I did not write S3. The gate entry just above (2026-12-06T09:25:42Z, the
reviewer's re-run after the fixes below) is the record of the reviewed state: file and snapshot sha256 `6d5e8411…`.
`indicators/dol_engine.pine` was not edited.

### Resumed work (verified, kept)
The usage limit stopped an earlier attempt at this review; its edits were swept into sync commit `9b30110` without a
gate. I checked both against the current card and kept them:
1. **Asset class 𝒞 for futures only** (card §04 line; MATH F-05; ARCH §8.2; E12 R10 pass 2, NYSE:CL). `cad4db8`
   classified by root alone, so a stock whose root is CL was ENERGY and one whose root is ES was EQIDX. Now each root
   set requires `syminfo.type == "futures"`. B8 below tests it: on `cad4db8` the chart's class on a stock with root CL
   reads 2 (ENERGY), and on the reviewed file it reads 0 (OTHER).
2. **L-TIME includes `barstate.ishistory`** (card "Lints switched on"; ARCH §7.3 item 4, §15 rule 9; E13 R10.3).
   `lint_apex.sh` flags it, `lint_controls/bad.pine` carries one planted `barstate.ishistory` outside §14 (the
   expected L-TIME count is now 2), and `good.pine` carries the `tailBar` form inside §14 (0 expected). The self-test
   passes. The file's only use is `tailBar` in §14 (drawing refresh; see below).
3. **The delayed-feed row text** reads "DELAYED / NO TRADE": the detector cannot tell a delayed feed from a market
   with no recent trade (FEATURE_REGISTRY RI-3, DQ-07).

### What was checked and holds (no change)
- **Scope against the card:** every "Add", "Remove" and "Route" item is present, and so are the interfaces and the M01
  state object.
  - §01 holds 14 `ST_` (ARCH §6.2 numbering 1-14, with 7b as `ST_SWEPT`), N0-N19 in the ARCH §12.3 order, and 25
    `RC_` bits at the DOL spec §12.3 positions (2⁰-2²⁴). `NK*`, `LV*`, `DQ_*`, `KD_*` and `SRC_*` are also there.
  - `calcBars`, `inCalc`, the "Engine" group and the pre-calculation trim branch are gone. The engine gate is exactly
    `if barstate.isconfirmed and dataOK`, and E0 is its first statement.
- **Maths against MATH F-01…F-07 and the registry:**
  - TR is `ta.tr(true)`, A is `ta.atr(14)` = RMA(TR, 14), and Ā is `ta.rma(TR, 100)`. `atrE` is NRM-04's formula
    character for character.
  - `lvr` and `u` are na unless A > 0 and Ā > 0. TV is mintick × pointvalue.
  - GAP uses A[1] and is false while A[1] is na (DQ-01: INSUFFICIENT before bar 14).
  - HOLE follows DQ-02's unknown-template rule (see Residual).
  - `warm` = `bar_index >= 513` matches MATH F-07 (0-based) and E14's guard. `ta.percentrank(A, 500)` reads A[1..500],
    which are all valid from bar 513. The card's "bar count ≥ 513" is the looser wording.
  - `dataOK` excludes `warm`, as ARCH §4.2 E0 requires.
- **The integrity ring:**
  - E0 catches up from the global `integFlag`, at most 119 bars back, oldest first.
  - It evicts entries at or before t − 120.
  - `integInH` = (last flagged bar > t − H), which covers (t − H, t] for every H ≤ 120. B4 matches the reference on
    every dataOK bar of five runs.
- **Pine v6 against the docs mirror:**
  - Signatures: `ta.tr(handle_na)`; `math.floor` → int; `timeframe.in_seconds()` → simple int;
    `array.first/last/shift`.
  - A `for` loop counts down when from > to (Keywords.md). UDT fields with no default start as na (objects.md).
  - `stepE0` mutates only its object's fields and arrays.
  - `integFlag[k]` is a history read of a *global* series. execution-model.md says such a read stays consistent even
    in a scope that does not run on every bar. Its offset is ≤ 119, below `max_bars_back` = 500.
  - v6's lazy `and` keeps `first()` off an empty array.
  - No forward reference: `M01State` is in §03; the §04 helpers read only §01 constants and their arguments; `stepE0`
    (§12) reads `integFlag` from §07.
- **Repaint:**
  - `last_bar_index` appears only in `tailBar`, which gates nothing but `box.set_right` on iFVG boxes.
  - `timenow` and `barstate.isrealtime` appear only in `f_delayedLive`. `delayedLive` is read only by the bias table
    (§16), never by §13 or `var` state.
  - `barstate.ishistory` appears only in `tailBar` (§14).
  - Independent check outside the gate: prefix comparing **every** plot (14) on GC 1h at the 6 default cuts with
    `--alerts`: IDENTICAL on all of them, including "Ledger hit rate [R]", "PARITY S3 integInH" and "PARITY S3 HOLE
    flag", with 0 alert differences.
- **Display paths G4 does not reach:** NQ 1h with Show Invalidation, Secondary Targets 3, Show Candidate Pool and Show
  Ghost Trail, `--drawings`, outside the gate.
  - 0 runtime warnings. At the end 16 labels, 47 lines, 14 boxes and 1 table were alive, the same counts as the S2
    review's run.
  - Labels read "BULL FVG  4.7 ATR [L2]", and the zone tooltip reads "Distance 0.13 ATR [L2]" (via `f_fmtNum` +
    `f_tag`).
  - The 2 × 7 bias table shows "⚠ FEED · DELAYED / NO TRADE" on the last bar. That is expected offline: PineTS marks a
    closed dataset's last bar realtime and `timenow` is the wall clock (APX5 P6), so the bar really is stale.
- **Typed numbers:** "%" appears only in `f_fmtProb`, `BAND_TXT` and comments. The hit rate is a ratio typed [R].
  B8 checks `f_fmtProb` on K4/R (prints) and on K1, K3, L and na (empty).
- **G1 items reviewed:**
  - The APX3 info at L1050 (`f_htfFvg`) returns `dir[1], top[1], bot[1], q[1], time[2]`, every offset ≥ 1.
  - The validator warning on `nextId` is a false positive: it is an id counter that is meant to persist (inherited).
- **The writer's deviations 1-10:** accepted. Deviation 1 (HOLE) carries a residual for S6 below.

### Defects found and fixed (this review)
1. **G1 rule "from S3 on" not met, and not checked by the gate.** BUILD_PLAN §1 G1 requires every APX3 warning to be
   fixed or suppressed with a written reason from S3 on. The S3 record passed with 3 unsuppressed APX3 warnings at the
   three `f_structure` requests (L1021-L1023), because `gate_eval.mjs` g1 tested only APX2.
   - I reviewed them. Every element is `[1]`-shifted except the trailing pair (bias, ibias), which feeds only the bias
     table, through `f_tfClosed` (`barstate.isconfirmed` and the chart bar closes with the requested bar, so the
     requested bar is final).
   - Each line now carries `// apex-ignore: APX3: …` with that reason (comment only; the code is unchanged).
   - `gate_eval.mjs` g1 now fails on any unsuppressed APX3 warning. Control: on the pre-fix validator output it
     reports `unsuppressed APX3 warnings = 3` and G1 FAIL.
2. **The card's 𝒞 rule had no test.** The `cad4db8` defect (stock CL → ENERGY), fixed in `9b30110`, was caught by
   reading the code only.
   - New B8 in `behavioural/S3.sh` with `probes/s3_helpers.pine`, appended in PineTS. It checks 17 rows: `f_assetClass`
     on 9 (root, type) pairs; the chart's own class on NQ1! (EQIDX) and on E12's stock-with-root-CL symbol
     (`r10c_sym_stock_cl.json`, OTHER); `f_tfGroup`; `f_tag`; `f_fmtProb` (K4/R print, K1/K3/L/na empty); `f_fmtNum`;
     `f_dqSub`.
   - Control: on `snapshots/S3.pine` as first committed (`cad4db8`), B8 fails 3 rows on NQ and 4 on the stock run
     (chart class 2 = ENERGY).

The engine is unchanged by these fixes. The re-run gives the same parity, B4 counts and prefix results as the
dry run before the fixes.

### Residual (not fixed here; owner in brackets)
- **HOLE flags every scheduled break until S6** (writer's deviation 1, from DQ-02's unknown-template rule).
  - On NQ 1h `integInH` is true on 1,820 of 6,258 dataOK bars (29 %), mostly the H = 30 bars after each weekend.
  - On RTH-only equity charts, every 17.5 h overnight is a HOLE. On a daily stock chart that makes every bar a HOLE,
    so `integInH` would always be true and N3 would block every marker.
  - The S6 card lists the break calendar but does not say that it narrows HOLE.
  - [S6: exempt the template's scheduled breaks from HOLE (MATH F-06, F-24; DQ-02) before S10 and S14 read
    `integInH`.]
- **Roll detection:** the 4·A[1] rule flags 1 of the 4 NQ 1h roll switches (B3), as MATH F-06 and REGISTRY RI-2
  accept. [user guide: back-adjusted continuous charts; Phase 6 COLLAPSE candidate]
- **The delayed-feed row is a live value with no tag.** ARCH §15 rule 8 asks for a visible "live · provisional" tag on
  any live value that is shown. The S3 row is display only and L-TAG is report-only. [S15: the DQ chip (DEGRADED)
  replaces the row and carries the tag]
- **`tailBar` keeps `not barstate.ishistory`.** Lint-legal in §14 and drawing-only. [S16/S17 visual layer may drop it]
- **The unshifted bias-table pair** is now suppressed with a reason. [S4 rebuilds R1-R3]
- **Unchanged from the writer's list:** `bar_index % 5` stride [S7]; L-REQ (requests in §10) [S4]; L-TAG and
  L-WORDS report-only items [S15/S17]; 10 PARITY plots [S20].
- **Cost (B6, PineTS, machine-dependent, not a TradingView figure):** NQ 1h 3.81, ES 5m first 8,000 3.06 and BTC 1h first 8,000 3.45 ms/bar, against S2's recorded 3.16 / 2.36 / 2.65. The last 8,000 bars give ES 2.90 and BTC 5.88 ms/bar. The rollback rule (more than triple) is not reached. [Phase 6 P6-R1: the user Profiler]
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts (the delayed-feed row), Profiler (OFFLINE_TOOLCHAIN §6).

## S4 gate · 2026-12-06T10:25:52Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `15a6591d4a24020e55539c60c63746768b93d10f27dc79ac58974016174bff25` (2297 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S3.pine` sha256 `6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c`
- git HEAD `c60e6ea`; config line (gate_steps.conf): `S4|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 PMH [L1],PARITY S4 PML [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new M [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 15a6591d4a24020e55539c60c63746768b93d10f27dc79ac58974016174bff25
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1717: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S3.pine`)
```
OK c115_L217
OK c116_L220
OK c117_L225
OK c119_L234
OK c120_L235
OK c131_L246
OK c132_L247
OK c133_L252
OK c134_L258
OK c135_L259
OK c136_L260
OK c137_L261
OK c138_L267
OK c140_L273
OK c141_L276
OK c142_L277
OK c143_L278
OK c144_L279
OK c195_L373
OK c196_L378
OK c197_L380
OK c249_L697
OK c251_L709
OK c263_L769
OK c264_L792
OK c265_L877
OK c266_L895
OK c267_L899
OK c269_L934
OK c270_L968
OK c293_L1021
OK c294_L1046
OK c295_L1047
OK c296_L1048
OK c297_L1049
OK c298_L1050
OK c299_L1051
OK c300_L1054
OK c301_L1055
OK c302_L1056
OK c303_L1059
OK c304_L1060
OK c305_L1061
OK c306_L1069
OK c307_L1070
OK c308_L1073
OK c309_L1074
OK c310_L1077
OK c311_L1078
OK c312_L1079
OK c313_L1080
OK c314_L1081
OK c315_L1082
OK c316_L1083
OK c317_L1084
OK c318_L1085
OK c319_L1091
OK c320_L1092
OK c321_L1093
OK c322_L1094
OK c323_L1095
OK c324_L1096
OK c325_L1103
OK c326_L1104
OK c327_L1105
OK c328_L1106
OK c329_L1107
OK c330_L1108
OK c331_L1109
OK c332_L1110
OK c333_L1111
OK c334_L1116
OK c335_L1117
OK c336_L1118
OK c337_L1119
OK c338_L1120
OK c339_L1121
OK c358_L1149
OK c359_L1156
OK c360_L1157
OK c364_L1161
OK c365_L1165
OK c420_L1451
OK c421_L1473
OK c435_L1579
OK c452_L2216
OK c453_L2221
OK c471_L2280
OK c472_L2284
OK c473_L2285
OK c474_L2286
OK c475_L2287
OK c476_L2288
OK c477_L2289
OK c478_L2290
OK c479_L2291
OK c480_L2292
OK c481_L2293
OK c482_L2294
OK c483_L2295
OK c484_L2296
OK c485_L2297
SUMMARY: 102 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S4) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S4 schedule)
  section markers: present | statements: 1618 | request.* calls: 8 (8 unique; 60 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT   10 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L241: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-TAG (REPORT): 10 finding(s), first 8 shown
  L1440: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2114: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2117: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2119: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2190: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2209: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L2264: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L2268: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1054: expression f_ctxH(HTF_P, fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1055: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1056: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S4)
  section markers: present | logical lines: 1618 | functions/methods: 61 (6 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_sessTrack, f_changedT) | globals: 447
  diff-aware blocking: on, 259 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S3.pine
  plot counts: 31 of 64 (31 calls; 0 with a series colour) | transient parity plots: 24 of 31 :: PARITY S2 DOL Price, PARITY S2 Nearest In-Band, PARITY S3 ATR14 [L2], PARITY S3 ATR100 [L2], PARITY S3 lvr [L2], PARITY S3 GAP flag [L3], PARITY S3 HOLE flag [L3], PARITY S3 integInH [L3], PARITY S3 dataOK [L2], PARITY S3 tau [L2], PARITY S4 PDH [L1], PARITY S4 PDL [L1], PARITY S4 PWH [L1], PARITY S4 PWL [L1], PARITY S4 PMH [L1], PARITY S4 PML [L1], PARITY S4 new D [L1], PARITY S4 new W [L1], PARITY S4 new M [L1], PARITY S4 new HTF [L1], PARITY S4 new STF [L1], PARITY S4 HTF row [L4], PARITY S4 STF row [L4], PARITY S4 EXE row [L4]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1174 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1175 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1176 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1177 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1178 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1181 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1182 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1183 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L2121 alertcondition=1, L2122 alertcondition=1, L2123 alertcondition=1, L2264 plot=1, L2266 plot=1, L2267 plot=1, L2268 plot=1, L2270 plot=1, L2271 plot=1, L2273 plot=1, L2274 plot=1, L2275 plot=1, L2276 plot=1, L2277 plot=1, L2278 plot=1, L2279 plot=1, L2280 plot=1, L2284 plot=1, L2285 plot=1, L2286 plot=1, L2287 plot=1, L2288 plot=1, L2289 plot=1, L2290 plot=1, L2291 plot=1, L2292 plot=1, L2293 plot=1, L2294 plot=1, L2295 plot=1, L2296 plot=1, L2297 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 21208 ms | 28 plots | 6738 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:881, PARITY S2 DOL Price:6256, PARITY S2 Nearest In-Band:6255, PARITY S3 ATR14 [L2]:6258, PARITY S3 ATR100 [L2]:6172, PARITY S3 lvr [L2]:6172, PARITY S3 GAP flag [L3]:6271, PARITY S3 HOLE flag [L3]:6271, PARITY S3 integInH [L3]:6271, PARITY S3 dataOK [L2]:6271, PARITY S3 tau [L2]:6271, PARITY S4 PDH [L1]:6267, PARITY S4 PDL [L1]:6267, PARITY S4 PWH [L1]:6267, PARITY S4 PWL [L1]:6267, PARITY S4 PMH [L1]:6129, PARITY S4 PML [L1]:6129, PARITY S4 new D [L1]:6271, PARITY S4 new W [L1]:6271, PARITY S4 new M [L1]:6271, PARITY S4 new HTF [L1]:6271, PARITY S4 new STF [L1]:6271, PARITY S4 HTF row [L4]:5945, PARITY S4 STF row [L4]:6221, PARITY S4 EXE row [L4]:0
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 15a6591d4a24020e55539c60c63746768b93d10f27dc79ac58974016174bff25 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 21208 ms = 3.38 ms/bar (machine-dependent, not a TradingView figure) | 28 plots | 6738 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 825/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PMH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PML [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new M [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 22881 ms | 28 plots | 7358 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7973, DOL Dist ATR [L2]:7973, Ledger hit rate [R]:7690, Swept DOL Price:849, PARITY S2 DOL Price:7973, PARITY S2 Nearest In-Band:7971, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000, PARITY S4 PDH [L1]:7927, PARITY S4 PDL [L1]:7927, PARITY S4 PWH [L1]:7099, PARITY S4 PWL [L1]:7099, PARITY S4 PMH [L1]:5719, PARITY S4 PML [L1]:5719, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new M [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:3511, PARITY S4 STF row [L4]:7279, PARITY S4 EXE row [L4]:7783
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 15a6591d4a24020e55539c60c63746768b93d10f27dc79ac58974016174bff25 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 22881 ms = 2.86 ms/bar (machine-dependent, not a TradingView figure) | 28 plots | 7358 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7479/7487 bars after warm-up (99.89 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7479/7487 bars after warm-up (99.89 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 806/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7479/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7477/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 PMH [L1]" (not core): non-na 5719/7487 after warm-up
  info  plot "PARITY S4 PML [L1]" (not core): non-na 5719/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new M [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 3511/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7279/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 24545 ms | 28 plots | 6426 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7651, DOL Dist ATR [L2]:7651, Ledger hit rate [R]:7699, Swept DOL Price:520, PARITY S2 DOL Price:7651, PARITY S2 Nearest In-Band:7606, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000, PARITY S4 PDH [L1]:7976, PARITY S4 PDL [L1]:7976, PARITY S4 PWH [L1]:7976, PARITY S4 PWL [L1]:7976, PARITY S4 PMH [L1]:7256, PARITY S4 PML [L1]:7256, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new M [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:7472, PARITY S4 STF row [L4]:7924, PARITY S4 EXE row [L4]:0
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 15a6591d4a24020e55539c60c63746768b93d10f27dc79ac58974016174bff25 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 24545 ms = 3.07 ms/bar (machine-dependent, not a TradingView figure) | 28 plots | 6426 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7292/7487 bars after warm-up (97.40 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7292/7487 bars after warm-up (97.40 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 507/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7292/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7256/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PMH [L1]" (not core): non-na 7256/7487 after warm-up
  info  plot "PARITY S4 PML [L1]" (not core): non-na 7256/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new M [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 7472/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 PMH [L1],PARITY S4 PML [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new M [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 18511 ms, 28 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S4 PDH [L1]: 0/5771 | PARITY S4 PDL [L1]: 0/5771 | PARITY S4 PWH [L1]: 0/5771 | PARITY S4 PWL [L1]: 0/5771 | PARITY S4 PMH [L1]: 0/5771 | PARITY S4 PML [L1]: 0/5771 | PARITY S4 new D [L1]: 0/5771 | PARITY S4 new W [L1]: 0/5771 | PARITY S4 new M [L1]: 0/5771 | PARITY S4 new HTF [L1]: 0/5771 | PARITY S4 new STF [L1]: 0/5771 | PARITY S4 HTF row [L4]: 0/5771 | PARITY S4 STF row [L4]: 0/5771 | PARITY S4 EXE row [L4]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S4 PDH [L1]: 0/5861 | PARITY S4 PDL [L1]: 0/5861 | PARITY S4 PWH [L1]: 0/5861 | PARITY S4 PWL [L1]: 0/5861 | PARITY S4 PMH [L1]: 0/5861 | PARITY S4 PML [L1]: 0/5861 | PARITY S4 new D [L1]: 0/5861 | PARITY S4 new W [L1]: 0/5861 | PARITY S4 new M [L1]: 0/5861 | PARITY S4 new HTF [L1]: 0/5861 | PARITY S4 new STF [L1]: 0/5861 | PARITY S4 HTF row [L4]: 0/5861 | PARITY S4 STF row [L4]: 0/5861 | PARITY S4 EXE row [L4]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S4 PDH [L1]: 0/5938 | PARITY S4 PDL [L1]: 0/5938 | PARITY S4 PWH [L1]: 0/5938 | PARITY S4 PWL [L1]: 0/5938 | PARITY S4 PMH [L1]: 0/5938 | PARITY S4 PML [L1]: 0/5938 | PARITY S4 new D [L1]: 0/5938 | PARITY S4 new W [L1]: 0/5938 | PARITY S4 new M [L1]: 0/5938 | PARITY S4 new HTF [L1]: 0/5938 | PARITY S4 new STF [L1]: 0/5938 | PARITY S4 HTF row [L4]: 0/5938 | PARITY S4 STF row [L4]: 0/5938 | PARITY S4 EXE row [L4]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S4 PDH [L1]: 0/6028 | PARITY S4 PDL [L1]: 0/6028 | PARITY S4 PWH [L1]: 0/6028 | PARITY S4 PWL [L1]: 0/6028 | PARITY S4 PMH [L1]: 0/6028 | PARITY S4 PML [L1]: 0/6028 | PARITY S4 new D [L1]: 0/6028 | PARITY S4 new W [L1]: 0/6028 | PARITY S4 new M [L1]: 0/6028 | PARITY S4 new HTF [L1]: 0/6028 | PARITY S4 new STF [L1]: 0/6028 | PARITY S4 HTF row [L4]: 0/6028 | PARITY S4 STF row [L4]: 0/6028 | PARITY S4 EXE row [L4]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S4 PDH [L1]: 0/6104 | PARITY S4 PDL [L1]: 0/6104 | PARITY S4 PWH [L1]: 0/6104 | PARITY S4 PWL [L1]: 0/6104 | PARITY S4 PMH [L1]: 0/6104 | PARITY S4 PML [L1]: 0/6104 | PARITY S4 new D [L1]: 0/6104 | PARITY S4 new W [L1]: 0/6104 | PARITY S4 new M [L1]: 0/6104 | PARITY S4 new HTF [L1]: 0/6104 | PARITY S4 new STF [L1]: 0/6104 | PARITY S4 HTF row [L4]: 0/6104 | PARITY S4 STF row [L4]: 0/6104 | PARITY S4 EXE row [L4]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S4 PDH [L1]: 0/6195 | PARITY S4 PDL [L1]: 0/6195 | PARITY S4 PWH [L1]: 0/6195 | PARITY S4 PWL [L1]: 0/6195 | PARITY S4 PMH [L1]: 0/6195 | PARITY S4 PML [L1]: 0/6195 | PARITY S4 new D [L1]: 0/6195 | PARITY S4 new W [L1]: 0/6195 | PARITY S4 new M [L1]: 0/6195 | PARITY S4 new HTF [L1]: 0/6195 | PARITY S4 new STF [L1]: 0/6195 | PARITY S4 HTF row [L4]: 0/6195 | PARITY S4 STF row [L4]: 0/6195 | PARITY S4 EXE row [L4]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S4_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 PMH [L1],PARITY S4 PML [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new M [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 3874 ms, 28 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S4 PDH [L1]: 0/587 | PARITY S4 PDL [L1]: 0/587 | PARITY S4 PWH [L1]: 0/587 | PARITY S4 PWL [L1]: 0/587 | PARITY S4 PMH [L1]: 0/587 | PARITY S4 PML [L1]: 0/587 | PARITY S4 new D [L1]: 0/587 | PARITY S4 new W [L1]: 0/587 | PARITY S4 new M [L1]: 0/587 | PARITY S4 new HTF [L1]: 0/587 | PARITY S4 new STF [L1]: 0/587 | PARITY S4 HTF row [L4]: 0/587 | PARITY S4 STF row [L4]: 0/587 | PARITY S4 EXE row [L4]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S4 PDH [L1]: 0/677 | PARITY S4 PDL [L1]: 0/677 | PARITY S4 PWH [L1]: 0/677 | PARITY S4 PWL [L1]: 0/677 | PARITY S4 PMH [L1]: 0/677 | PARITY S4 PML [L1]: 0/677 | PARITY S4 new D [L1]: 0/677 | PARITY S4 new W [L1]: 0/677 | PARITY S4 new M [L1]: 0/677 | PARITY S4 new HTF [L1]: 0/677 | PARITY S4 new STF [L1]: 0/677 | PARITY S4 HTF row [L4]: 0/677 | PARITY S4 STF row [L4]: 0/677 | PARITY S4 EXE row [L4]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S4 PDH [L1]: 0/754 | PARITY S4 PDL [L1]: 0/754 | PARITY S4 PWH [L1]: 0/754 | PARITY S4 PWL [L1]: 0/754 | PARITY S4 PMH [L1]: 0/754 | PARITY S4 PML [L1]: 0/754 | PARITY S4 new D [L1]: 0/754 | PARITY S4 new W [L1]: 0/754 | PARITY S4 new M [L1]: 0/754 | PARITY S4 new HTF [L1]: 0/754 | PARITY S4 new STF [L1]: 0/754 | PARITY S4 HTF row [L4]: 0/754 | PARITY S4 STF row [L4]: 0/754 | PARITY S4 EXE row [L4]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S4 PDH [L1]: 0/844 | PARITY S4 PDL [L1]: 0/844 | PARITY S4 PWH [L1]: 0/844 | PARITY S4 PWL [L1]: 0/844 | PARITY S4 PMH [L1]: 0/844 | PARITY S4 PML [L1]: 0/844 | PARITY S4 new D [L1]: 0/844 | PARITY S4 new W [L1]: 0/844 | PARITY S4 new M [L1]: 0/844 | PARITY S4 new HTF [L1]: 0/844 | PARITY S4 new STF [L1]: 0/844 | PARITY S4 HTF row [L4]: 0/844 | PARITY S4 STF row [L4]: 0/844 | PARITY S4 EXE row [L4]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S4 PDH [L1]: 0/920 | PARITY S4 PDL [L1]: 0/920 | PARITY S4 PWH [L1]: 0/920 | PARITY S4 PWL [L1]: 0/920 | PARITY S4 PMH [L1]: 0/920 | PARITY S4 PML [L1]: 0/920 | PARITY S4 new D [L1]: 0/920 | PARITY S4 new W [L1]: 0/920 | PARITY S4 new M [L1]: 0/920 | PARITY S4 new HTF [L1]: 0/920 | PARITY S4 new STF [L1]: 0/920 | PARITY S4 HTF row [L4]: 0/920 | PARITY S4 STF row [L4]: 0/920 | PARITY S4 EXE row [L4]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S4 PDH [L1]: 0/1011 | PARITY S4 PDL [L1]: 0/1011 | PARITY S4 PWH [L1]: 0/1011 | PARITY S4 PWL [L1]: 0/1011 | PARITY S4 PMH [L1]: 0/1011 | PARITY S4 PML [L1]: 0/1011 | PARITY S4 new D [L1]: 0/1011 | PARITY S4 new W [L1]: 0/1011 | PARITY S4 new M [L1]: 0/1011 | PARITY S4 new HTF [L1]: 0/1011 | PARITY S4 new STF [L1]: 0/1011 | PARITY S4 HTF row [L4]: 0/1011 | PARITY S4 STF row [L4]: 0/1011 | PARITY S4 EXE row [L4]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S4_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S4.sh`, sha256 `795e5bc65a9fed32069438b8146dd693541f92e151d4a528cd8975128a121a88`)
```
B1 · S4 static checks (comments stripped, strings masked; ARCH §16.1, §17.2; ref_s4_htf_levels.md §2 static checks)
  sections: 00 01 02 03 04 05 06 07 08 10 11 12 13 14 15 16 17; 8 request calls in §08; 17 S3 identifiers gone; 59 interfaces; R8 reads (beyond the request): refC 0, refH 0, refL 0, refT 0
B1: PASS
  lint L-REQ: request.* calls: 8 (8 unique; 60 tuple elements; limits 8 / 60) - pass
Runs (S4 = apex/APEX_ULTIMATE.pine sha256 15a6591d4a24020e…)
  reuse apex/APEX_TESTS/phase5/out/S4_BTC60.json (script 15a6591d4a24…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S4_ES5.json (script 15a6591d4a24…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S4_NQ60.json (script 15a6591d4a24…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S4_ES5_s8000.json (script 15a6591d4a24…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S4_NQD.json (script 15a6591d4a24…, data 7864ae6ba6ac…)
  reuse apex/APEX_TESTS/phase5/out/S4_GC60.json (script 15a6591d4a24…, data 1e387c370647…)
  reuse apex/APEX_TESTS/phase5/out/S4_sty_swing_NQ60.json (script 15a6591d4a24…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S4_sty_scalpfit_NQ60.json (script 15a6591d4a24…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S4_sty_scalp_ES5.json (script 15a6591d4a24…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S4_sty_scalpnofit_NQ60.json (script 15a6591d4a24…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S4_sty_custom_ES5.json (script 15a6591d4a24…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S4_s3fix_NQ60.json (script c878d4ebeca2…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S4_s3fix_BTC60.json (script c878d4ebeca2…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S4_s3fix_ES5.json (script c878d4ebeca2…, data f3d575147e4e…)
References (ref_s4_htf_levels.py sha256 44fdcbc57495bbcf…)
  reuse ref_s4_htf_levels_NQ_1h
  reuse ref_s4_htf_levels_ES_5m_b8000
  reuse ref_s4_htf_levels_ES_5m_s8000
  reuse ref_s4_htf_levels_BTC_1h_b8000
  reuse ref_s4_htf_levels_GC_1h
  reuse ref_s4_htf_levels_NQ_1D
  reuse ref_s4_htf_levels_NQ_1h_b3000
  reuse ref_s4_htf_levels_ES_5m_b4000_x15
B2 · parity with ref_s4_htf_levels.py (levels, new D/W/M, new HTF = newD, new STF = new_240: exact on every bar) and row coverage
  [S4_NQ60 vs ref_s4_htf_levels_NQ_1h] exit 0: VERDICT: MATCH (68981 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 6271 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 6271 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_ES5 vs ref_s4_htf_levels_ES_5m_b8000] exit 0: VERDICT: MATCH (88000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 8000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 8000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 8000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 8000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 8000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 8000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_ES5_s8000 vs ref_s4_htf_levels_ES_5m_s8000] exit 0: VERDICT: MATCH (96646 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_BTC60 vs ref_s4_htf_levels_BTC_1h_b8000] exit 0: VERDICT: MATCH (88000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 8000 compared, 744 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 8000 compared, 744 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_GC60 vs ref_s4_htf_levels_GC_1h] exit 0: VERDICT: MATCH (11957 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 1087 compared, 8 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 1087 compared, 8 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 1087 compared, 77 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 1087 compared, 77 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 1087 compared, 192 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 1087 compared, 192 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_NQD vs ref_s4_htf_levels_NQ_1D] exit 0: VERDICT: MATCH (2493 values in 9 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 277 compared, 7 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 277 compared, 7 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 277 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 277 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 277 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  row coverage (Day Trading: HTF D, STF 240, EXE 60; EXE = the chart TF on the 1h charts)
    [S4_NQ60]
      HTF row [L4] set: ok (first 326, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 50, na after first 0, values [-1,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
    [S4_BTC60]
      HTF row [L4] set: ok (first 528, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 76, na after first 0, values [-1,0,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
    [S4_GC60]
      HTF row [L4] set: ok (first 284, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 51, na after first 0, values [-1,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
    [S4_ES5]
      HTF row [L4] set: ok (first 4489, na after first 0, values [0])
      STF row [L4] set: ok (first 721, na after first 0, values [-1,0,1])
      EXE row [L4] set: ok (first 217, na after first 0, values [-1,0,1])
    [S4_ES5_s8000]
      HTF row [L4] set: ok (first 0, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 0, na after first 0, values [-1,1])
      EXE row [L4] set: ok (first 0, na after first 0, values [-1,1])
B2: PASS
B3 · trading styles against the reference's extra timeframes (NQ 1h first 3,000 bars; ES 5m first 4,000 bars)
  [S4_sty_swing_NQ60 vs ref_s4_htf_levels_NQ_1h_b3000] exit 0: VERDICT: MATCH (33000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
    rows (HTF W, STF D, EXE 240)
      HTF row [L4] any: ok (first -1, na after first 0, values [])
      STF row [L4] set: ok (first 326, na after first 0, values [-1,0,1])
      EXE row [L4] set: ok (first 50, na after first 0, values [-1,1])
  [S4_sty_scalpfit_NQ60 vs ref_s4_htf_levels_NQ_1h_b3000] exit 0: VERDICT: MATCH (33000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
    rows (auto-fit: HTF D, STF 240, EXE 60 = chart)
      HTF row [L4] set: ok (first 326, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 50, na after first 0, values [-1,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
  [S4_sty_scalpnofit_NQ60 vs ref_s4_htf_levels_NQ_1h_b3000] exit 0: VERDICT: MATCH (27000 values in 9 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
    rows (no auto-fit: 60 / 15 / 5, all at or below the chart: discarded)
      HTF row [L4] na: ok (first -1, na after first 0, values [])
      STF row [L4] na: ok (first -1, na after first 0, values [])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
      new HTF [L1] 0: ok (first 0, na after first 0, values [0], sum 0)
      new STF [L1] 0: ok (first 0, na after first 0, values [0], sum 0)
  [S4_sty_scalp_ES5 vs ref_s4_htf_levels_ES_5m_b4000_x15] exit 0: VERDICT: MATCH (44000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = new_60 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max 
      [OK ] 'PARITY S4 new STF [L1]' = new_15 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max 
    rows (HTF 60, STF 15, EXE 5 = chart)
      HTF row [L4] set: ok (first 217, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 73, na after first 0, values [-1,0,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
  [S4_sty_custom_ES5 vs ref_s4_htf_levels_ES_5m_b4000_x15] exit 0: VERDICT: MATCH (44000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = new_240 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
      [OK ] 'PARITY S4 new STF [L1]' = new_60 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max 
    rows (Custom defaults: HTF 240, STF 60, EXE 15)
      HTF row [L4] set: ok (first 721, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 217, na after first 0, values [-1,0,1])
      EXE row [L4] set: ok (first 73, na after first 0, values [-1,0,1])
B3: PASS
B4 · prefix cuts strictly inside 240, D and W bars with the leak visible (probes/s4_cuts.py), then IDENTICAL
  [NQ60] cuts 5812,5895,5979,6043,6146,6229
      cut  5812 (last bar  5811): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (19 bars before, 5 after) | W inside True, leak visible True (65 
      cut  5895 (last bar  5894): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (9 bars before, 14 after) | W inside True, leak visible True (32 
      cut  5979 (last bar  5978): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (1 bars before, 22 after) | W inside True, leak visible True (1 b
      cut  6043 (last bar  6042): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (19 bars before, 4 after) | W inside True, leak visible True (65 
      cut  6146 (last bar  6145): ok    240 inside True, leak visible True (2 bars before, 2 after) | D inside True, leak visible True (14 bars before, 9 after) | W inside True, leak visible True (60 
      cut  6229 (last bar  6228): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (5 bars before, 18 after) | W inside True, leak visible True (28 
    cuts: 6 of 6 strictly inside a 240, D and W bucket with the leak visible
  [GC60] cuts 628,688,794,878,962,1044
      cut   628 (last bar   627): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (1 bars before, 22 after) | W inside True, leak visible True (93 
      cut   688 (last bar   687): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (15 bars before, 8 after) | W inside True, leak visible True (38 
      cut   794 (last bar   793): ok    240 inside True, leak visible True (2 bars before, 2 after) | D inside True, leak visible True (6 bars before, 17 after) | W inside True, leak visible True (29 
      cut   878 (last bar   877): ok    240 inside True, leak visible True (1 bars before, 2 after) | D inside True, leak visible True (21 bars before, 2 after) | W inside True, leak visible True (113
      cut   962 (last bar   961): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (13 bars before, 10 after) | W inside True, leak visible True (82
      cut  1044 (last bar  1043): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (3 bars before, 20 after) | W inside True, leak visible True (49 
    cuts: 6 of 6 strictly inside a 240, D and W bucket with the leak visible
  [NQ60] prefix --cuts, DOL Price + 14 S4 plots: exit 0
      prefix 5812 (2026-03-18T16:00:00Z): IDENTICAL | DOL Price: 0/5812 | PARITY S4 PDH [L1]: 0/5812 | PARITY S4 PDL [L1]: 0/5812 | PARITY S
      prefix 5895 (2026-03-24T06:00:00Z): IDENTICAL | DOL Price: 0/5895 | PARITY S4 PDH [L1]: 0/5895 | PARITY S4 PDL [L1]: 0/5895 | PARITY S
      prefix 5979 (2026-03-29T22:00:00Z): IDENTICAL | DOL Price: 0/5979 | PARITY S4 PDH [L1]: 0/5979 | PARITY S4 PDL [L1]: 0/5979 | PARITY S
      prefix 6043 (2026-04-01T16:00:00Z): IDENTICAL | DOL Price: 0/6043 | PARITY S4 PDH [L1]: 0/6043 | PARITY S4 PDL [L1]: 0/6043 | PARITY S
      prefix 6146 (2026-04-08T11:00:00Z): IDENTICAL | DOL Price: 0/6146 | PARITY S4 PDH [L1]: 0/6146 | PARITY S4 PDL [L1]: 0/6146 | PARITY S
      prefix 6229 (2026-04-14T02:00:00Z): IDENTICAL | DOL Price: 0/6229 | PARITY S4 PDH [L1]: 0/6229 | PARITY S4 PDL [L1]: 0/6229 | PARITY S
    RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
  [GC60] prefix --cuts, DOL Price + 14 S4 plots: exit 0
      prefix 628 (2026-02-26T23:00:00Z): IDENTICAL | DOL Price: 0/628 | PARITY S4 PDH [L1]: 0/628 | PARITY S4 PDL [L1]: 0/628 | PARITY S4 PW
      prefix 688 (2026-03-03T13:00:00Z): IDENTICAL | DOL Price: 0/688 | PARITY S4 PDH [L1]: 0/688 | PARITY S4 PDL [L1]: 0/688 | PARITY S4 PW
      prefix 794 (2026-03-10T03:00:00Z): IDENTICAL | DOL Price: 0/794 | PARITY S4 PDH [L1]: 0/794 | PARITY S4 PDL [L1]: 0/794 | PARITY S4 PW
      prefix 878 (2026-03-13T18:00:00Z): IDENTICAL | DOL Price: 0/878 | PARITY S4 PDH [L1]: 0/878 | PARITY S4 PDL [L1]: 0/878 | PARITY S4 PW
      prefix 962 (2026-03-19T10:00:00Z): IDENTICAL | DOL Price: 0/962 | PARITY S4 PDH [L1]: 0/962 | PARITY S4 PDL [L1]: 0/962 | PARITY S4 PW
      prefix 1044 (2026-03-25T00:00:00Z): IDENTICAL | DOL Price: 0/1044 | PARITY S4 PDH [L1]: 0/1044 | PARITY S4 PDL [L1]: 0/1044 | PARITY S
    RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
B4: PASS
B5 · leak controls on the B4 cuts (R4 unshifted at D and at 240, R5 unshifted at W): each must DIFFER at every cut
  [NQ60 D] exit 1: 6 of 6 cuts differ (5812:19 5895:18 5979:2 6043:19 6146:14 6229:5)
  [NQ60 240] exit 1: 6 of 6 cuts differ (5812:3 5895:1 5979:2 6043:3 6146:4 6229:2)
  [NQ60 W] exit 1: 6 of 6 cuts differ (5812:65 5895:32 5979:2 6043:65 6146:60 6229:28)
  [GC60 D] exit 1: 6 of 6 cuts differ (628:2 688:15 794:6 878:21 962:13 1044:3)
  [GC60 240] exit 1: 6 of 6 cuts differ (628:2 688:3 794:2 878:1 962:1 1044:3)
  [GC60 W] exit 1: 6 of 6 cuts differ (628:93 688:38 794:58 878:113 962:82 1044:49)
B5: PASS
B6 · provider bookkeeping: missing timeframes and unknown tickers (0 required on the intraday runs)
  [S4_NQ60] missing_timeframes [], unknown_tickers []
  [S4_ES5] missing_timeframes [], unknown_tickers []
  [S4_ES5_s8000] missing_timeframes [], unknown_tickers []
  [S4_BTC60] missing_timeframes [], unknown_tickers []
  [S4_GC60] missing_timeframes [], unknown_tickers []
  [S4_sty_swing_NQ60] missing_timeframes [], unknown_tickers []
  [S4_sty_scalpfit_NQ60] missing_timeframes [], unknown_tickers []
  [S4_sty_scalpnofit_NQ60] missing_timeframes [], unknown_tickers []
  [S4_sty_scalp_ES5] missing_timeframes [], unknown_tickers []
  [S4_sty_custom_ES5] missing_timeframes [], unknown_tickers []
  [S4_NQD] missing_timeframes ["60"], unknown_tickers [] (reported: R7 asks for 60 below a D chart; ignore_invalid_timeframe)
B6: PASS
B7 · regression: PARITY S2 DOL Price = DOL Price on S4 (gated); DOL Price against S3 and against S3 + the f_changedT fix (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S3 410 bars differ (first 531); vs S3 + f_changedT fix 0; ledger hit rate S4 0.7686246418338109, S3 0.7705503931379557, S3 + fix 0.7686246418338109
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S3 101 bars differ (first 227); vs S3 + f_changedT fix 3 (first 227); ledger hit rate S4 0.6976411722659042, S3 0.6981534090909091, S3 + fix 0.6976411722659042
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S3 306 bars differ (first 162); vs S3 + f_changedT fix 0; ledger hit rate S4 0.6319018404907976, S3 0.6318972033257747, S3 + fix 0.6319018404907976
B7: PASS
B8 · PineTS ms/bar, S4 against S3 (reported, not gated)
  [NQ60] S4 3.38 ms/bar (6271 bars, 21208 ms); S3 3.81 ms/bar (6271 bars, 23892 ms)
  [ES5] S4 2.86 ms/bar (8000 bars, 22881 ms); S3 3.06 ms/bar (8000 bars, 24504 ms)
  [BTC60] S4 3.07 ms/bar (8000 bars, 24545 ms); S3 3.45 ms/bar (8000 bars, 27596 ms)
B8: REPORTED
B9 · validator: 0 errors and no new error or warning against S3; f_changedT probe (probes/s4_fchanged.pine, NQ 1h, 600 bars)
  S3: 0 errors, 1 warnings; lints 0/0/10
  S4: 0 errors, 1 warnings; lints 0/0/7
    new info (not gated) vs S3 (1 vs 0): apex-lint|APX5|2|weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the Sunday-evenin
    gone vs S3 (0 vs 1): apex-lint|APX5|2|time_close(tf): PineTS #.#.# returns the session OPEN for "D" and a UTC-grid bucket time for intraday timeframes (probes P#
    gone vs S3 (0 vs 1): apex-lint|APX5|2|time()/time_close() with a negative bars_back: PineTS #.#.# returns na on every bar for both (TradingView returns the expec
    gone vs S3 (0 vs 1): apex-lint|APX3|2|request.security(..., lookahead_on) evaluates user function 'f_htfFvg()'; every returned value carries a visible [n>=#] off
    gone vs S3 (0 vs 1): apex-lint|APX5|2|weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the Sunday-evenin
  validator: ok
  probe: S4 form equals the global form on 600 / 600 of 600 bars; 33 day changes; S0-S3 form agrees on 33 of 600 (PineTS 0.13.1 defect present)
B9: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S4.pine` sha256 `15a6591d4a24020e55539c60c63746768b93d10f27dc79ac58974016174bff25`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S4 GATE: PASS**

## S4 step writer notes · 2026-12-06

**Record of S4:** the gate entry of 2026-12-06T10:25:52Z above (file and snapshot sha256 `15a6591d…`, `behavioural/S4.sh`
sha256 `795e5bc6…`). The working `.pine` equalled `snapshots/S3.pine` (= `ae3649f`, the S3 review fixes) when this
step started. The S4 code in progress (`apex/APEX_ULTIMATE.pine`, `probes/s4_cuts.py`, `probes/s4_fchanged.pine`) was
swept into the session-sync commit `e603b44` ("dev-notes: sync research and workflow state", 10:05 UTC) before the gate
ran; that was not a step commit. The S4 commit completes the step; the diff and the gate are against
`snapshots/S3.pine` (+260 / −160 lines). `indicators/dol_engine.pine` was not edited.

### Scope delivered (S4 card)
1. **§06 `f_structure`** returns its 12 `[1]`-shifted outputs (bias, internal bias, range high/low, pivot high/low and
   their print times, the two validity flags, protH/protL). The unshifted trailing pair (`biasN`, `ibN`) is gone with
   the fresh read; protH/protL are now carried by every context tuple (S5 M03 reads them).
2. **§06 `f_ctxS`** (structure + `time[1]` = 13 elements) and **`f_ctxH`** (structure + `f_htfFvg`'s 5 + `time[1]` =
   18). `time[1]` is the requested bar's own previous open, the source of the row's new-period flag and age.
3. **§08 REQUESTS** (new section; the budget ledger at its top): R1 `tfH` `f_ctxH`, R2 `tfS` `f_ctxS`, R3 `tfE`
   `f_ctxS`, R4-R6 D/W/M `[high[1], low[1], time[1]]`, R7 `request.security_lower_tf(…, ltfTf, [high, low, time],
   ignore_invalid_timeframe = true)` (not through `f_tfSafe`), R8 the reference symbol (`input.symbol`, default
   CME_MINI:ES1!, OFF: the chart's own symbol; `ignore_invalid_symbol = true`). Every `request.security` uses
   `lookahead = barmerge.lookahead_on` with `[1]` at the source. L-REQ: 8 calls (8 unique), 60 tuple elements.
4. **Validity rule** (ARCH §16.1): `okH/okS/okE = timeframe.in_seconds(tf_k) > chSec`, computed in the chart context;
   a row at or below the chart TF has q_k = 0, no new-period flag, no pivot or FVG insert. Calendar levels:
   above → the request, equal → the chart's own `high[1]`/`low[1]`/`time[1]`, below → na (no candidate).
5. **New-period flags** `newD/newW/newM/newHTF/newSTF/newEXE` from each request's own `time[1]` (the na → value step
   is not new; never `timeframe.change`).
6. **Row states and qualities:** `s_k` = the swing bias, or the internal bias while the swing is 0; `q_k` = 1 only when
   the row is valid, its read is not na, its first pivot pair exists (warm-up) and its `time[1]` changed within
   ceil(HTF_AGE · sec_k / sec_chart) chart bars (`HTF_AGE` = 1.02, the longest calendar month over
   `timeframe.in_seconds("M")`). The bias table prints "N/A" with a reason tooltip when q_k = 0.
7. **Trading Style input** (Day Trading default / Scalping / Swing / Custom) driving v2's ladder as rungs of
   HTF / STF / EXE (ARCH §17.2): 0 = 1H/15m/5m (Scalping), 1 = 4H/1H/15m, 2 = D/4H/1H (Day Trading), 3 = W/D/4H
   (Swing), 4 = M/W/D, 5 = 3M/M/W, −1 = the Custom rows (default 4H/1H/15m). Auto-fit (on by default) steps up only
   when the chart is above the style's EXE row. S3's "Trading Mode" input (`modeIn`, group `G_MODE`) becomes
   "Trading Style" (`styleIn`, Quick Setup; the same four options) and its `tfH0/tfS0/tfE0` + `fitK` tables become one
   rung table; "MTF Pivot Strength" (`biasLen`) is gone: every row uses p = `HTF_P` = 3.
8. **Removed** (card "Remove"): the separate HTF FVG request (`hfDir` …), the D/W fold with its first-period logic
   (`pdHx/pwHx`, `pdFirst`, `pdHv`, `aPDH` …), the fresh bias copies (`htfBiasN`, `htfDone`, `htfBiasT` …),
   `f_tfClosed`, `tfNaH/tfNaS`; no `timeframe.change` remains in the file. S3 made 6 requests (R1-R3 with the
   unshifted pair, the HTF FVG request, D and W); the 1H OHLCV leftovers named by the card were already gone at S3.
9. **Consumers rewired:** §13 step 10 inserts PDH/PDL and PWH/PWL from R4/R5 on `newD`/`newW` (anchor bars from the
   `f_rangeTrack` print-bar trackers keyed on the request's `time[1]`, else `f_barAtTime`); step 12 takes the HTF FVG
   from R1; MTF pivot inserts use `newHtfPv*`/`newStfPv*` gated by ok_k; `f_invalidation` reads the EXE range edge
   only when `okE`.
10. **§06 `f_changedT` copies its argument into a local** before the history reads (harness finding H-S4-1 below).
- **Inputs:** 57 → 58: "Reference Symbol" (toggle + symbol) added, "MTF Pivot Strength" removed, "Trading Mode"
  renamed "Trading Style"; the Custom rows are renamed HTF (structure) / STF (context) / EXE (confirmation) in a
  "Custom Timeframes" group. **Plots:** 31 of 64 (RC-PLOT), 24 of the 31 transient.
- **Transient parity plots added** (constant colour `cGhost`, data window only, S20 removes them): "PARITY S4 PDH [L1]",
  "PARITY S4 PDL [L1]", "PARITY S4 PWH [L1]", "PARITY S4 PWL [L1]", "PARITY S4 PMH [L1]", "PARITY S4 PML [L1]",
  "PARITY S4 new D [L1]", "PARITY S4 new W [L1]", "PARITY S4 new M [L1]", "PARITY S4 new HTF [L1]",
  "PARITY S4 new STF [L1]", "PARITY S4 HTF row [L4]", "PARITY S4 STF row [L4]", "PARITY S4 EXE row [L4]" (the row
  plots are s_k where q_k = 1, else na). The S2 and S3 PARITY plots remain.
- **gate_steps.conf:** an S4 line (core plots unchanged, warm-up 513, G5 signals DOL Price + the 14 S4 plots).

### Decisions
1. **Validity flags in the chart context.** Inside `request.security` the expression is evaluated in the requested
   context, where `timeframe.in_seconds()` reads that timeframe; so `f_ctx*` carry no flag and §08 gates every
   consumer with `ok_k`.
2. **R7 `ltfTf` = 60 capped at the chart TF** (`chSec <= 3600 ? timeframe.period : "60"`). ARCH §16.1 asks for the
   largest TF dividing every session boundary in use (30 / 15 / else 60). No boundary is resolved through R7 before S6
   builds the session template and its exactness test, so S4 declares the "else" value. A "30" or "15" request would
   also make G4 report a missing timeframe without `--lower` data. [S6]
3. **EXE row at EXE = chart is discarded** (strictly-above rule): on the 1h runs with Day Trading the EXE row (1H) reads
   N/A, and `f_invalidation` uses its no-swing fallback (1.5 ATR) when no opposite pool is in band.
4. **No partial first period.** `newD/newW` exclude the na → value step, so the data's first partial day/week is never
   inserted as PDH/PWH (S3 inserted it on ES 5m at bar 227: the 3 bars where S4 and S3 differed before H-S4-1).
5. **PM candidates are not inserted yet.** `pmH/pmL/pmT/newM` are interfaces; `useKeyM` and the PM insert in step 10
   arrive with the S7 source table (`SRC_PM` already exists in §01). [S7]
6. **Fresh read removed** (ARCH §16.1 AI-2): the table shows each row as of the last completed bar of its TF before the
   current one; the tooltip says so.
7. **Style data covers the rows only.** Liquidity-source defaults (S7), the Auto horizon (S10) and cost context (S13)
   join the style template in their steps.
8. **Parity plot titles** carry the "PARITY S4 " prefix (transient-plot rule, S2/S3 precedent); the reference card's
   bare titles are mapped with `--map` in `behavioural/S4.sh`.
9. **D chart:** on the EQUAL branch `newD` fires on every bar from bar 2 (the chart's own `time[1]` changes every bar),
   as the reference does; auto-fit moves Day Trading to M / W / D there, and the EXE row (D = chart) is N/A.

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · R7 ltfTf** (Decision 2): ARCH's session-boundary rule needs S6's template; S4 uses its "else 60" branch.
- **D2 · Card line references** (L1004, L1019-1028, L984-996, L592-595, L61-96) are DOL v2's; mapped to the S3 file by
  identifier.
- **D3 · Card "protH/protL are now consumed".** They are carried in all three tuples and exported (`htfProtH` …); their
  reader is S5's M03. No S4 logic reads them.
- **D4 · Reference card plot names** (`PDH [L1]` …) vs the "PARITY S4 " titles (Decision 8).

### Harness finding H-S4-1 (PineTS 0.13.1; affects the S0-S3 offline evidence)
PineTS evaluates a user function whose body is `not na(t) and (na(t[1]) or t != t[1])` on its parameter as true on
every bar; copying the argument into a local first (`int u = t`) gives the TradingView semantics.
`probes/s4_fchanged.pine` (B9) shows it: the S4 form equals the global-scope expression on 600 of 600 bars, the S0-S3
form on 33 of 600 (it is true on every bar). Consequences:
- Offline, every S0-S3 run re-fired the HTF FVG insert and the MTF pivot flags (`f_changedT` on their print times) on
  every bar. TradingView behaviour is unchanged by the fix (same semantics).
- S4's DOL Price therefore differs from S3's offline (B7 below); against snapshot S3 with only the local copy applied
  (`out/S4_s3fix.pine`) it differs on 0 of 6,271 NQ 1h bars, 0 of 8,000 BTC 1h bars and 3 of 8,000 ES 5m bars (Decision 4).
- [Phase 6: the S0-S3 offline evidence that involved these flags is superseded by S4's; the v2 comparison runs of
  Phase 6 must apply the same local copy or account for it.]

### Left for later steps (exported or computed, no consumer yet; owner in brackets)
- R7 `ltfH/ltfL/ltfT` [S6, read only in §13]; R8 `refC/refH/refL/refT` [the reference-symbol consumer, INT-03].
- `pmH/pmL/pmT`, `newM` [S7 PM candidates]; `newHTF/newSTF/newEXE` [S5/S6 consumers]; `qH/qS/qE`, `sH/sS/sE`
  [S5 M18 directional, S10]; protH/protL, range edges of the three rows [S5].
- `tfWarn` (auto-fit off and chart above EXE) stays the v2 warning row [S16 visual layer].
- The 24 transient PARITY plots [S20].

### Acceptance evidence (S4 card)
- **G1-G5, B and G6:** PASS (gate entry above; the dry run before it, 10:09-10:24 UTC, passed the same way).
  - G1: validator 0 errors, 1 warning (`nextId`, inherited); APX lints 0 errors, 0 warnings, 7 info. The three APX3
    findings on R1-R3 (user-function tuples) are suppressed with written reasons; S3's unshifted-pair suppressions and
    the separate `f_htfFvg` request finding are gone.
  - G2: pynescript parsed all 102 changed chunks against `snapshots/S3.pine`.
  - G3: L-REQ blocking and clean: "request.* calls: 8 (8 unique; 60 tuple elements; limits 8 / 60)" (card); L-PCT,
    L-LBI, L-TIME clean; RC-PLOT 31 of 64, 24 transient; 0 blocking reality findings.
  - G4: "DOL Price" non-na on 100.00 / 99.89 / 97.40 % of the bars after bar 513 (NQ / ES / BTC); 0 missing
    timeframes, 0 unknown tickers.
  - G5 (default cuts; signals DOL Price + the 14 S4 plots): IDENTICAL at all 6 cuts on NQ 1h (5771-6195) and GC 1h
    (587-1011), 0 alert differences; self-test 12/12 on both.
- **B1 (static):** the 17 S3 identifiers S4 replaces are gone (each existed in S3); no `timeframe.change`; all 8
  requests in §08 with lookahead_on and `[1]` at the source; tuple sizes 12 / 5 / 13 / 18; the validity, flag, q_k and
  s_k forms; R7's outputs unread; 59 interfaces defined. A mutated copy (R4 and R5 unshifted, `okS = true`, `pwL`
  without the rule, `newM` from `timeframe.change`, S3's `f_changedT`) fails 7 checks.
- **B2 (card parity, ref_s4_htf_levels.py, exact on every bar, warm-up 0):** MATCH on NQ 1h all bars (68,981 values in
  11 columns), ES 5m first 8,000 (88,000) and the remaining 8,786 (96,646) = every ES bar, BTC 1h first 8,000 (88,000),
  GC 1h (11,957) and the EQUAL branch on NQ D (2,493 values in 9 columns). This covers PDH/PDL/PWH/PWL/PMH/PML and
  the D / 240 new-period flags (card: "0 mismatches at 240 and D"). Row coverage: every row plot is in {−1, 0, 1} with
  no na after its first value; the EXE row is na throughout on the 1h charts (EXE = chart). On ES 5m's first 8,000
  bars the D row reads 0 from bar 4,489 (no D swing broken in those 30 D bars; ±1 on the later 8,786).
- **B3 (styles):** MATCH against the reference's extra timeframes: Swing on NQ 1h (new HTF = newW, new STF = newD;
  the W row has no pivot pair within 3,000 bars, so it stays N/A), Scalping with auto-fit on NQ 1h (D / 240, EXE N/A),
  Scalping without auto-fit (all three rows N/A, new HTF / STF 0 on every bar), Scalping on ES 5m (new_60 / new_15,
  EXE N/A) and Custom on ES 5m (new_240 / new_60, all three rows set).
- **B4 (card G5 cuts):** `probes/s4_cuts.py` confirms 6 of 6 cuts strictly inside a 240, D and W bar with the leak
  visible, on NQ 1h (5812, 5895, 5979, 6043, 6146, 6229) and GC 1h (628, 688, 794, 878, 962, 1044) (card: at least
  2 of 6). `repaint_test --cuts`: IDENTICAL on DOL Price and the 14 S4 plots at every cut on both.
- **B5 (planted leak controls):** R4 unshifted at D, R4 unshifted at 240 and R5 unshifted at W each DIFFER at 6 of 6
  cuts on NQ 1h and on GC 1h (exit 1).
- **B6:** 0 missing timeframes and 0 unknown tickers on all ten intraday runs, BTC 1h grid included (card). NQ D reports
  R7's "60" (PineTS has no lower-TF data; `ignore_invalid_timeframe`).
- **B7:** "PARITY S2 DOL Price" = "DOL Price" on every bar (NQ / ES / BTC). DOL Price against S3 differs on 410 / 101 /
  306 bars (first 531 / 227 / 162); against S3 with only the H-S4-1 local copy on 0 / 3 / 0 bars (ES from bar 227:
  Decision 4). Ledger hit rate S4 0.7686 / 0.6976 / 0.6319 (S3 0.7706 / 0.6982 / 0.6319; S3 + fix equal to S4).
- **B8 (PineTS, machine-dependent, not a TradingView figure; other agents' runs shared the machine):** NQ 1h
  3.38 ms/bar (S3 3.81), ES 5m 2.86 (3.06), BTC 1h 3.07 (3.45) in the recorded gate (the dry run: 3.56 / 3.07 / 3.17):
  no cost increase from the 8 requests.
- **B9:** validator 0 errors, no new error or warning against S3 (one APX5 info moves from the old D/W fold to R4-R6);
  the f_changedT probe: the S4 form equals the global-scope form on 600 of 600 bars (33 day changes), the S0-S3 form
  on 33 of 600.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6). The R8 path with the
  toggle ON is not run offline (no second symbol's data in the G4 set).

### NOTE (orchestrator, 2026-12-06 14:11 UTC)
The S4 review was stopped by the usage limit before it changed any file; APEX_ULTIMATE.pine is exactly the S4 writer commit 14231ae. The review restarts from scratch.

## S4 gate · 2026-12-06T14:24:25Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81` (2304 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S3.pine` sha256 `6d5e841199c6d375cf61bad0e87748b93a31716bac8d88366bedfcdc2a7df03c`
- git HEAD `5d20e64`; config line (gate_steps.conf): `S4|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 PMH [L1],PARITY S4 PML [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new M [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L1724: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S3.pine`)
```
OK c115_L217
OK c116_L220
OK c117_L231
OK c119_L240
OK c120_L241
OK c131_L252
OK c132_L253
OK c133_L258
OK c134_L264
OK c135_L265
OK c136_L266
OK c137_L267
OK c138_L273
OK c140_L279
OK c141_L282
OK c142_L283
OK c143_L284
OK c144_L285
OK c195_L379
OK c196_L384
OK c197_L386
OK c249_L703
OK c251_L715
OK c263_L775
OK c264_L798
OK c265_L883
OK c266_L901
OK c267_L905
OK c269_L940
OK c270_L974
OK c293_L1027
OK c294_L1052
OK c295_L1053
OK c296_L1054
OK c297_L1055
OK c298_L1056
OK c299_L1057
OK c300_L1060
OK c301_L1061
OK c302_L1062
OK c303_L1065
OK c304_L1066
OK c305_L1067
OK c306_L1075
OK c307_L1076
OK c308_L1079
OK c309_L1080
OK c310_L1083
OK c311_L1084
OK c312_L1085
OK c313_L1086
OK c314_L1087
OK c315_L1088
OK c316_L1089
OK c317_L1090
OK c318_L1091
OK c319_L1097
OK c320_L1098
OK c321_L1099
OK c322_L1100
OK c323_L1101
OK c324_L1102
OK c325_L1110
OK c326_L1111
OK c327_L1112
OK c328_L1113
OK c329_L1114
OK c330_L1115
OK c331_L1116
OK c332_L1117
OK c333_L1118
OK c334_L1123
OK c335_L1124
OK c336_L1125
OK c337_L1126
OK c338_L1127
OK c339_L1128
OK c358_L1156
OK c359_L1163
OK c360_L1164
OK c364_L1168
OK c365_L1172
OK c420_L1458
OK c421_L1480
OK c435_L1586
OK c452_L2223
OK c453_L2228
OK c471_L2287
OK c472_L2291
OK c473_L2292
OK c474_L2293
OK c475_L2294
OK c476_L2295
OK c477_L2296
OK c478_L2297
OK c479_L2298
OK c480_L2299
OK c481_L2300
OK c482_L2301
OK c483_L2302
OK c484_L2303
OK c485_L2304
SUMMARY: 102 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S4) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S4 schedule)
  section markers: present | statements: 1618 | request.* calls: 8 (8 unique; 60 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT   10 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L247: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-TAG (REPORT): 10 finding(s), first 8 shown
  L1447: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2121: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2124: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2126: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2197: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2216: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L2271: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L2275: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1060: expression f_ctxH(HTF_P, fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1061: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1062: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S4)
  section markers: present | logical lines: 1618 | functions/methods: 61 (6 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_sessTrack, f_changedT) | globals: 447
  diff-aware blocking: on, 266 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S3.pine
  plot counts: 31 of 64 (31 calls; 0 with a series colour) | transient parity plots: 24 of 31 :: PARITY S2 DOL Price, PARITY S2 Nearest In-Band, PARITY S3 ATR14 [L2], PARITY S3 ATR100 [L2], PARITY S3 lvr [L2], PARITY S3 GAP flag [L3], PARITY S3 HOLE flag [L3], PARITY S3 integInH [L3], PARITY S3 dataOK [L2], PARITY S3 tau [L2], PARITY S4 PDH [L1], PARITY S4 PDL [L1], PARITY S4 PWH [L1], PARITY S4 PWL [L1], PARITY S4 PMH [L1], PARITY S4 PML [L1], PARITY S4 new D [L1], PARITY S4 new W [L1], PARITY S4 new M [L1], PARITY S4 new HTF [L1], PARITY S4 new STF [L1], PARITY S4 HTF row [L4], PARITY S4 STF row [L4], PARITY S4 EXE row [L4]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1181 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1182 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1183 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1184 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1185 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1188 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1189 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1190 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L2128 alertcondition=1, L2129 alertcondition=1, L2130 alertcondition=1, L2271 plot=1, L2273 plot=1, L2274 plot=1, L2275 plot=1, L2277 plot=1, L2278 plot=1, L2280 plot=1, L2281 plot=1, L2282 plot=1, L2283 plot=1, L2284 plot=1, L2285 plot=1, L2286 plot=1, L2287 plot=1, L2291 plot=1, L2292 plot=1, L2293 plot=1, L2294 plot=1, L2295 plot=1, L2296 plot=1, L2297 plot=1, L2298 plot=1, L2299 plot=1, L2300 plot=1, L2301 plot=1, L2302 plot=1, L2303 plot=1, L2304 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 19963 ms | 28 plots | 6738 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:881, PARITY S2 DOL Price:6256, PARITY S2 Nearest In-Band:6255, PARITY S3 ATR14 [L2]:6258, PARITY S3 ATR100 [L2]:6172, PARITY S3 lvr [L2]:6172, PARITY S3 GAP flag [L3]:6271, PARITY S3 HOLE flag [L3]:6271, PARITY S3 integInH [L3]:6271, PARITY S3 dataOK [L2]:6271, PARITY S3 tau [L2]:6271, PARITY S4 PDH [L1]:6267, PARITY S4 PDL [L1]:6267, PARITY S4 PWH [L1]:6267, PARITY S4 PWL [L1]:6267, PARITY S4 PMH [L1]:6129, PARITY S4 PML [L1]:6129, PARITY S4 new D [L1]:6271, PARITY S4 new W [L1]:6271, PARITY S4 new M [L1]:6271, PARITY S4 new HTF [L1]:6271, PARITY S4 new STF [L1]:6271, PARITY S4 HTF row [L4]:5945, PARITY S4 STF row [L4]:6221, PARITY S4 EXE row [L4]:0
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 19963 ms = 3.18 ms/bar (machine-dependent, not a TradingView figure) | 28 plots | 6738 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 825/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PMH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PML [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new M [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 19952 ms | 28 plots | 7358 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7973, DOL Dist ATR [L2]:7973, Ledger hit rate [R]:7690, Swept DOL Price:849, PARITY S2 DOL Price:7973, PARITY S2 Nearest In-Band:7971, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000, PARITY S4 PDH [L1]:7927, PARITY S4 PDL [L1]:7927, PARITY S4 PWH [L1]:7099, PARITY S4 PWL [L1]:7099, PARITY S4 PMH [L1]:5719, PARITY S4 PML [L1]:5719, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new M [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:3511, PARITY S4 STF row [L4]:7279, PARITY S4 EXE row [L4]:7783
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 19952 ms = 2.49 ms/bar (machine-dependent, not a TradingView figure) | 28 plots | 7358 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7479/7487 bars after warm-up (99.89 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7479/7487 bars after warm-up (99.89 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 806/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7479/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7477/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 PMH [L1]" (not core): non-na 5719/7487 after warm-up
  info  plot "PARITY S4 PML [L1]" (not core): non-na 5719/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new M [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 3511/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7279/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 22569 ms | 28 plots | 6426 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7651, DOL Dist ATR [L2]:7651, Ledger hit rate [R]:7699, Swept DOL Price:520, PARITY S2 DOL Price:7651, PARITY S2 Nearest In-Band:7606, PARITY S3 ATR14 [L2]:7987, PARITY S3 ATR100 [L2]:7901, PARITY S3 lvr [L2]:7901, PARITY S3 GAP flag [L3]:8000, PARITY S3 HOLE flag [L3]:8000, PARITY S3 integInH [L3]:8000, PARITY S3 dataOK [L2]:8000, PARITY S3 tau [L2]:8000, PARITY S4 PDH [L1]:7976, PARITY S4 PDL [L1]:7976, PARITY S4 PWH [L1]:7976, PARITY S4 PWL [L1]:7976, PARITY S4 PMH [L1]:7256, PARITY S4 PML [L1]:7256, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new M [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:7472, PARITY S4 STF row [L4]:7924, PARITY S4 EXE row [L4]:0
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 22569 ms = 2.82 ms/bar (machine-dependent, not a TradingView figure) | 28 plots | 6426 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7292/7487 bars after warm-up (97.40 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7292/7487 bars after warm-up (97.40 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 507/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7292/7487 after warm-up
  info  plot "PARITY S2 Nearest In-Band" (not core): non-na 7256/7487 after warm-up
  info  plot "PARITY S3 ATR14 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 ATR100 [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 lvr [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 GAP flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 HOLE flag [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 integInH [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 dataOK [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S3 tau [L2]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PMH [L1]" (not core): non-na 7256/7487 after warm-up
  info  plot "PARITY S4 PML [L1]" (not core): non-na 7256/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new M [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 7472/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 PMH [L1],PARITY S4 PML [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new M [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 16625 ms, 28 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S4 PDH [L1]: 0/5771 | PARITY S4 PDL [L1]: 0/5771 | PARITY S4 PWH [L1]: 0/5771 | PARITY S4 PWL [L1]: 0/5771 | PARITY S4 PMH [L1]: 0/5771 | PARITY S4 PML [L1]: 0/5771 | PARITY S4 new D [L1]: 0/5771 | PARITY S4 new W [L1]: 0/5771 | PARITY S4 new M [L1]: 0/5771 | PARITY S4 new HTF [L1]: 0/5771 | PARITY S4 new STF [L1]: 0/5771 | PARITY S4 HTF row [L4]: 0/5771 | PARITY S4 STF row [L4]: 0/5771 | PARITY S4 EXE row [L4]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S4 PDH [L1]: 0/5861 | PARITY S4 PDL [L1]: 0/5861 | PARITY S4 PWH [L1]: 0/5861 | PARITY S4 PWL [L1]: 0/5861 | PARITY S4 PMH [L1]: 0/5861 | PARITY S4 PML [L1]: 0/5861 | PARITY S4 new D [L1]: 0/5861 | PARITY S4 new W [L1]: 0/5861 | PARITY S4 new M [L1]: 0/5861 | PARITY S4 new HTF [L1]: 0/5861 | PARITY S4 new STF [L1]: 0/5861 | PARITY S4 HTF row [L4]: 0/5861 | PARITY S4 STF row [L4]: 0/5861 | PARITY S4 EXE row [L4]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S4 PDH [L1]: 0/5938 | PARITY S4 PDL [L1]: 0/5938 | PARITY S4 PWH [L1]: 0/5938 | PARITY S4 PWL [L1]: 0/5938 | PARITY S4 PMH [L1]: 0/5938 | PARITY S4 PML [L1]: 0/5938 | PARITY S4 new D [L1]: 0/5938 | PARITY S4 new W [L1]: 0/5938 | PARITY S4 new M [L1]: 0/5938 | PARITY S4 new HTF [L1]: 0/5938 | PARITY S4 new STF [L1]: 0/5938 | PARITY S4 HTF row [L4]: 0/5938 | PARITY S4 STF row [L4]: 0/5938 | PARITY S4 EXE row [L4]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S4 PDH [L1]: 0/6028 | PARITY S4 PDL [L1]: 0/6028 | PARITY S4 PWH [L1]: 0/6028 | PARITY S4 PWL [L1]: 0/6028 | PARITY S4 PMH [L1]: 0/6028 | PARITY S4 PML [L1]: 0/6028 | PARITY S4 new D [L1]: 0/6028 | PARITY S4 new W [L1]: 0/6028 | PARITY S4 new M [L1]: 0/6028 | PARITY S4 new HTF [L1]: 0/6028 | PARITY S4 new STF [L1]: 0/6028 | PARITY S4 HTF row [L4]: 0/6028 | PARITY S4 STF row [L4]: 0/6028 | PARITY S4 EXE row [L4]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S4 PDH [L1]: 0/6104 | PARITY S4 PDL [L1]: 0/6104 | PARITY S4 PWH [L1]: 0/6104 | PARITY S4 PWL [L1]: 0/6104 | PARITY S4 PMH [L1]: 0/6104 | PARITY S4 PML [L1]: 0/6104 | PARITY S4 new D [L1]: 0/6104 | PARITY S4 new W [L1]: 0/6104 | PARITY S4 new M [L1]: 0/6104 | PARITY S4 new HTF [L1]: 0/6104 | PARITY S4 new STF [L1]: 0/6104 | PARITY S4 HTF row [L4]: 0/6104 | PARITY S4 STF row [L4]: 0/6104 | PARITY S4 EXE row [L4]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S4 PDH [L1]: 0/6195 | PARITY S4 PDL [L1]: 0/6195 | PARITY S4 PWH [L1]: 0/6195 | PARITY S4 PWL [L1]: 0/6195 | PARITY S4 PMH [L1]: 0/6195 | PARITY S4 PML [L1]: 0/6195 | PARITY S4 new D [L1]: 0/6195 | PARITY S4 new W [L1]: 0/6195 | PARITY S4 new M [L1]: 0/6195 | PARITY S4 new HTF [L1]: 0/6195 | PARITY S4 new STF [L1]: 0/6195 | PARITY S4 HTF row [L4]: 0/6195 | PARITY S4 STF row [L4]: 0/6195 | PARITY S4 EXE row [L4]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S4_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 PMH [L1],PARITY S4 PML [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new M [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 3824 ms, 28 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S4 PDH [L1]: 0/587 | PARITY S4 PDL [L1]: 0/587 | PARITY S4 PWH [L1]: 0/587 | PARITY S4 PWL [L1]: 0/587 | PARITY S4 PMH [L1]: 0/587 | PARITY S4 PML [L1]: 0/587 | PARITY S4 new D [L1]: 0/587 | PARITY S4 new W [L1]: 0/587 | PARITY S4 new M [L1]: 0/587 | PARITY S4 new HTF [L1]: 0/587 | PARITY S4 new STF [L1]: 0/587 | PARITY S4 HTF row [L4]: 0/587 | PARITY S4 STF row [L4]: 0/587 | PARITY S4 EXE row [L4]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S4 PDH [L1]: 0/677 | PARITY S4 PDL [L1]: 0/677 | PARITY S4 PWH [L1]: 0/677 | PARITY S4 PWL [L1]: 0/677 | PARITY S4 PMH [L1]: 0/677 | PARITY S4 PML [L1]: 0/677 | PARITY S4 new D [L1]: 0/677 | PARITY S4 new W [L1]: 0/677 | PARITY S4 new M [L1]: 0/677 | PARITY S4 new HTF [L1]: 0/677 | PARITY S4 new STF [L1]: 0/677 | PARITY S4 HTF row [L4]: 0/677 | PARITY S4 STF row [L4]: 0/677 | PARITY S4 EXE row [L4]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S4 PDH [L1]: 0/754 | PARITY S4 PDL [L1]: 0/754 | PARITY S4 PWH [L1]: 0/754 | PARITY S4 PWL [L1]: 0/754 | PARITY S4 PMH [L1]: 0/754 | PARITY S4 PML [L1]: 0/754 | PARITY S4 new D [L1]: 0/754 | PARITY S4 new W [L1]: 0/754 | PARITY S4 new M [L1]: 0/754 | PARITY S4 new HTF [L1]: 0/754 | PARITY S4 new STF [L1]: 0/754 | PARITY S4 HTF row [L4]: 0/754 | PARITY S4 STF row [L4]: 0/754 | PARITY S4 EXE row [L4]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S4 PDH [L1]: 0/844 | PARITY S4 PDL [L1]: 0/844 | PARITY S4 PWH [L1]: 0/844 | PARITY S4 PWL [L1]: 0/844 | PARITY S4 PMH [L1]: 0/844 | PARITY S4 PML [L1]: 0/844 | PARITY S4 new D [L1]: 0/844 | PARITY S4 new W [L1]: 0/844 | PARITY S4 new M [L1]: 0/844 | PARITY S4 new HTF [L1]: 0/844 | PARITY S4 new STF [L1]: 0/844 | PARITY S4 HTF row [L4]: 0/844 | PARITY S4 STF row [L4]: 0/844 | PARITY S4 EXE row [L4]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S4 PDH [L1]: 0/920 | PARITY S4 PDL [L1]: 0/920 | PARITY S4 PWH [L1]: 0/920 | PARITY S4 PWL [L1]: 0/920 | PARITY S4 PMH [L1]: 0/920 | PARITY S4 PML [L1]: 0/920 | PARITY S4 new D [L1]: 0/920 | PARITY S4 new W [L1]: 0/920 | PARITY S4 new M [L1]: 0/920 | PARITY S4 new HTF [L1]: 0/920 | PARITY S4 new STF [L1]: 0/920 | PARITY S4 HTF row [L4]: 0/920 | PARITY S4 STF row [L4]: 0/920 | PARITY S4 EXE row [L4]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S4 PDH [L1]: 0/1011 | PARITY S4 PDL [L1]: 0/1011 | PARITY S4 PWH [L1]: 0/1011 | PARITY S4 PWL [L1]: 0/1011 | PARITY S4 PMH [L1]: 0/1011 | PARITY S4 PML [L1]: 0/1011 | PARITY S4 new D [L1]: 0/1011 | PARITY S4 new W [L1]: 0/1011 | PARITY S4 new M [L1]: 0/1011 | PARITY S4 new HTF [L1]: 0/1011 | PARITY S4 new STF [L1]: 0/1011 | PARITY S4 HTF row [L4]: 0/1011 | PARITY S4 STF row [L4]: 0/1011 | PARITY S4 EXE row [L4]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S4_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S4.sh`, sha256 `795e5bc65a9fed32069438b8146dd693541f92e151d4a528cd8975128a121a88`)
```
B1 · S4 static checks (comments stripped, strings masked; ARCH §16.1, §17.2; ref_s4_htf_levels.md §2 static checks)
  sections: 00 01 02 03 04 05 06 07 08 10 11 12 13 14 15 16 17; 8 request calls in §08; 17 S3 identifiers gone; 59 interfaces; R8 reads (beyond the request): refC 0, refH 0, refL 0, refT 0
B1: PASS
  lint L-REQ: request.* calls: 8 (8 unique; 60 tuple elements; limits 8 / 60) - pass
Runs (S4 = apex/APEX_ULTIMATE.pine sha256 ce19ba4a9a179b13…)
  reuse apex/APEX_TESTS/phase5/out/S4_ES5.json (script ce19ba4a9a17…, data f3d575147e4e…)
  run   apex/APEX_TESTS/phase5/out/S4_ES5_s8000.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --skip 8000
  reuse apex/APEX_TESTS/phase5/out/S4_NQ60.json (script ce19ba4a9a17…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S4_BTC60.json (script ce19ba4a9a17…, data 3167d04c12a7…)
  run   apex/APEX_TESTS/phase5/out/S4_NQD.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1D.csv.gz --tf D --symbol NQ
  run   apex/APEX_TESTS/phase5/out/S4_GC60.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/GC_1h.csv.gz --tf 60 --symbol GC
  run   apex/APEX_TESTS/phase5/out/S4_sty_scalpfit_NQ60.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --bars 3000 --inputs {"Trading Style":"Scalping"}
  run   apex/APEX_TESTS/phase5/out/S4_sty_swing_NQ60.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --bars 3000 --inputs {"Trading Style":"Swing"}
  run   apex/APEX_TESTS/phase5/out/S4_sty_custom_ES5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --inputs {"Trading Style":"Custom"}
  run   apex/APEX_TESTS/phase5/out/S4_sty_scalpnofit_NQ60.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --bars 3000 --inputs {"Trading Style":"Scalping","Auto-Fit to Chart Timeframe":false}
  run   apex/APEX_TESTS/phase5/out/S4_sty_scalp_ES5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --inputs {"Trading Style":"Scalping"}
  reuse apex/APEX_TESTS/phase5/out/S4_s3fix_NQ60.json (script c878d4ebeca2…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S4_s3fix_ES5.json (script c878d4ebeca2…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S4_s3fix_BTC60.json (script c878d4ebeca2…, data 3167d04c12a7…)
References (ref_s4_htf_levels.py sha256 761340af86e5c614…)
  reuse ref_s4_htf_levels_NQ_1h
  reuse ref_s4_htf_levels_ES_5m_b8000
  reuse ref_s4_htf_levels_ES_5m_s8000
  reuse ref_s4_htf_levels_BTC_1h_b8000
  reuse ref_s4_htf_levels_GC_1h
  reuse ref_s4_htf_levels_NQ_1D
  reuse ref_s4_htf_levels_NQ_1h_b3000
  reuse ref_s4_htf_levels_ES_5m_b4000_x15
B2 · parity with ref_s4_htf_levels.py (levels, new D/W/M, new HTF = newD, new STF = new_240: exact on every bar) and row coverage
  [S4_NQ60 vs ref_s4_htf_levels_NQ_1h] exit 0: VERDICT: MATCH (68981 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 6271 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 6271 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 6271 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 6271 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_ES5 vs ref_s4_htf_levels_ES_5m_b8000] exit 0: VERDICT: MATCH (88000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 8000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 8000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 8000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 8000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 8000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 8000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_ES5_s8000 vs ref_s4_htf_levels_ES_5m_s8000] exit 0: VERDICT: MATCH (96646 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 8786 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_BTC60 vs ref_s4_htf_levels_BTC_1h_b8000] exit 0: VERDICT: MATCH (88000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 8000 compared, 24 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 8000 compared, 744 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 8000 compared, 744 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 8000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_GC60 vs ref_s4_htf_levels_GC_1h] exit 0: VERDICT: MATCH (11957 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 1087 compared, 8 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 1087 compared, 8 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 1087 compared, 77 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 1087 compared, 77 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 1087 compared, 192 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 1087 compared, 192 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 1087 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
  [S4_NQD vs ref_s4_htf_levels_NQ_1D] exit 0: VERDICT: MATCH (2493 values in 9 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 277 compared, 1 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 277 compared, 7 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 277 compared, 7 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 277 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 277 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 277 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
  row coverage (Day Trading: HTF D, STF 240, EXE 60; EXE = the chart TF on the 1h charts)
    [S4_NQ60]
      HTF row [L4] set: ok (first 326, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 50, na after first 0, values [-1,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
    [S4_BTC60]
      HTF row [L4] set: ok (first 528, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 76, na after first 0, values [-1,0,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
    [S4_GC60]
      HTF row [L4] set: ok (first 284, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 51, na after first 0, values [-1,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
    [S4_ES5]
      HTF row [L4] set: ok (first 4489, na after first 0, values [0])
      STF row [L4] set: ok (first 721, na after first 0, values [-1,0,1])
      EXE row [L4] set: ok (first 217, na after first 0, values [-1,0,1])
    [S4_ES5_s8000]
      HTF row [L4] set: ok (first 0, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 0, na after first 0, values [-1,1])
      EXE row [L4] set: ok (first 0, na after first 0, values [-1,1])
B2: PASS
B3 · trading styles against the reference's extra timeframes (NQ 1h first 3,000 bars; ES 5m first 4,000 bars)
  [S4_sty_swing_NQ60 vs ref_s4_htf_levels_NQ_1h_b3000] exit 0: VERDICT: MATCH (33000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
    rows (HTF W, STF D, EXE 240)
      HTF row [L4] any: ok (first -1, na after first 0, values [])
      STF row [L4] set: ok (first 326, na after first 0, values [-1,0,1])
      EXE row [L4] set: ok (first 50, na after first 0, values [-1,1])
  [S4_sty_scalpfit_NQ60 vs ref_s4_htf_levels_NQ_1h_b3000] exit 0: VERDICT: MATCH (33000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max re
      [OK ] 'PARITY S4 new STF [L1]' = new_240 (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
    rows (auto-fit: HTF D, STF 240, EXE 60 = chart)
      HTF row [L4] set: ok (first 326, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 50, na after first 0, values [-1,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
  [S4_sty_scalpnofit_NQ60 vs ref_s4_htf_levels_NQ_1h_b3000] exit 0: VERDICT: MATCH (27000 values in 9 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 3000 compared, 4 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 3000 compared, 142 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 3000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
    rows (no auto-fit: 60 / 15 / 5, all at or below the chart: discarded)
      HTF row [L4] na: ok (first -1, na after first 0, values [])
      STF row [L4] na: ok (first -1, na after first 0, values [])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
      new HTF [L1] 0: ok (first 0, na after first 0, values [0], sum 0)
      new STF [L1] 0: ok (first 0, na after first 0, values [0], sum 0)
  [S4_sty_scalp_ES5 vs ref_s4_htf_levels_ES_5m_b4000_x15] exit 0: VERDICT: MATCH (44000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = new_60 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max 
      [OK ] 'PARITY S4 new STF [L1]' = new_15 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max 
    rows (HTF 60, STF 15, EXE 5 = chart)
      HTF row [L4] set: ok (first 217, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 73, na after first 0, values [-1,0,1])
      EXE row [L4] na: ok (first -1, na after first 0, values [])
  [S4_sty_custom_ES5 vs ref_s4_htf_levels_ES_5m_b4000_x15] exit 0: VERDICT: MATCH (44000 values in 11 columns)
      [OK ] 'PARITY S4 PDH [L1]' = pdH (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PDL [L1]' = pdL (exact, warm-up 0): 4000 compared, 73 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWH [L1]' = pwH (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PWL [L1]' = pwL (exact, warm-up 0): 4000 compared, 901 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 0
      [OK ] 'PARITY S4 PMH [L1]' = pmH (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 PML [L1]' = pmL (exact, warm-up 0): 4000 compared, 2281 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new D [L1]' = newD (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new W [L1]' = newW (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new M [L1]' = newM (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max rel 
      [OK ] 'PARITY S4 new HTF [L1]' = new_240 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max
      [OK ] 'PARITY S4 new STF [L1]' = new_60 (exact, warm-up 0): 4000 compared, 0 both na; 0 value, 0 na(pine only), 0 na(ref only) mismatches; max abs 0, max 
    rows (Custom defaults: HTF 240, STF 60, EXE 15)
      HTF row [L4] set: ok (first 721, na after first 0, values [-1,0,1])
      STF row [L4] set: ok (first 217, na after first 0, values [-1,0,1])
      EXE row [L4] set: ok (first 73, na after first 0, values [-1,0,1])
B3: PASS
B4 · prefix cuts strictly inside 240, D and W bars with the leak visible (probes/s4_cuts.py), then IDENTICAL
  [NQ60] cuts 5812,5895,5979,6043,6146,6229
      cut  5812 (last bar  5811): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (19 bars before, 5 after) | W inside True, leak visible True (65 
      cut  5895 (last bar  5894): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (9 bars before, 14 after) | W inside True, leak visible True (32 
      cut  5979 (last bar  5978): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (1 bars before, 22 after) | W inside True, leak visible True (1 b
      cut  6043 (last bar  6042): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (19 bars before, 4 after) | W inside True, leak visible True (65 
      cut  6146 (last bar  6145): ok    240 inside True, leak visible True (2 bars before, 2 after) | D inside True, leak visible True (14 bars before, 9 after) | W inside True, leak visible True (60 
      cut  6229 (last bar  6228): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (5 bars before, 18 after) | W inside True, leak visible True (28 
    cuts: 6 of 6 strictly inside a 240, D and W bucket with the leak visible
  [GC60] cuts 628,688,794,878,962,1044
      cut   628 (last bar   627): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (1 bars before, 22 after) | W inside True, leak visible True (93 
      cut   688 (last bar   687): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (15 bars before, 8 after) | W inside True, leak visible True (38 
      cut   794 (last bar   793): ok    240 inside True, leak visible True (2 bars before, 2 after) | D inside True, leak visible True (6 bars before, 17 after) | W inside True, leak visible True (29 
      cut   878 (last bar   877): ok    240 inside True, leak visible True (1 bars before, 2 after) | D inside True, leak visible True (21 bars before, 2 after) | W inside True, leak visible True (113
      cut   962 (last bar   961): ok    240 inside True, leak visible True (1 bars before, 3 after) | D inside True, leak visible True (13 bars before, 10 after) | W inside True, leak visible True (82
      cut  1044 (last bar  1043): ok    240 inside True, leak visible True (3 bars before, 1 after) | D inside True, leak visible True (3 bars before, 20 after) | W inside True, leak visible True (49 
    cuts: 6 of 6 strictly inside a 240, D and W bucket with the leak visible
  [NQ60] prefix --cuts, DOL Price + 14 S4 plots: exit 0
      prefix 5812 (2026-03-18T16:00:00Z): IDENTICAL | DOL Price: 0/5812 | PARITY S4 PDH [L1]: 0/5812 | PARITY S4 PDL [L1]: 0/5812 | PARITY S
      prefix 5895 (2026-03-24T06:00:00Z): IDENTICAL | DOL Price: 0/5895 | PARITY S4 PDH [L1]: 0/5895 | PARITY S4 PDL [L1]: 0/5895 | PARITY S
      prefix 5979 (2026-03-29T22:00:00Z): IDENTICAL | DOL Price: 0/5979 | PARITY S4 PDH [L1]: 0/5979 | PARITY S4 PDL [L1]: 0/5979 | PARITY S
      prefix 6043 (2026-04-01T16:00:00Z): IDENTICAL | DOL Price: 0/6043 | PARITY S4 PDH [L1]: 0/6043 | PARITY S4 PDL [L1]: 0/6043 | PARITY S
      prefix 6146 (2026-04-08T11:00:00Z): IDENTICAL | DOL Price: 0/6146 | PARITY S4 PDH [L1]: 0/6146 | PARITY S4 PDL [L1]: 0/6146 | PARITY S
      prefix 6229 (2026-04-14T02:00:00Z): IDENTICAL | DOL Price: 0/6229 | PARITY S4 PDH [L1]: 0/6229 | PARITY S4 PDL [L1]: 0/6229 | PARITY S
    RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
  [GC60] prefix --cuts, DOL Price + 14 S4 plots: exit 0
      prefix 628 (2026-02-26T23:00:00Z): IDENTICAL | DOL Price: 0/628 | PARITY S4 PDH [L1]: 0/628 | PARITY S4 PDL [L1]: 0/628 | PARITY S4 PW
      prefix 688 (2026-03-03T13:00:00Z): IDENTICAL | DOL Price: 0/688 | PARITY S4 PDH [L1]: 0/688 | PARITY S4 PDL [L1]: 0/688 | PARITY S4 PW
      prefix 794 (2026-03-10T03:00:00Z): IDENTICAL | DOL Price: 0/794 | PARITY S4 PDH [L1]: 0/794 | PARITY S4 PDL [L1]: 0/794 | PARITY S4 PW
      prefix 878 (2026-03-13T18:00:00Z): IDENTICAL | DOL Price: 0/878 | PARITY S4 PDH [L1]: 0/878 | PARITY S4 PDL [L1]: 0/878 | PARITY S4 PW
      prefix 962 (2026-03-19T10:00:00Z): IDENTICAL | DOL Price: 0/962 | PARITY S4 PDH [L1]: 0/962 | PARITY S4 PDL [L1]: 0/962 | PARITY S4 PW
      prefix 1044 (2026-03-25T00:00:00Z): IDENTICAL | DOL Price: 0/1044 | PARITY S4 PDH [L1]: 0/1044 | PARITY S4 PDL [L1]: 0/1044 | PARITY S
    RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
B4: PASS
B5 · leak controls on the B4 cuts (R4 unshifted at D and at 240, R5 unshifted at W): each must DIFFER at every cut
  [NQ60 D] exit 1: 6 of 6 cuts differ (5812:19 5895:18 5979:2 6043:19 6146:14 6229:5)
  [NQ60 240] exit 1: 6 of 6 cuts differ (5812:3 5895:1 5979:2 6043:3 6146:4 6229:2)
  [NQ60 W] exit 1: 6 of 6 cuts differ (5812:65 5895:32 5979:2 6043:65 6146:60 6229:28)
  [GC60 D] exit 1: 6 of 6 cuts differ (628:2 688:15 794:6 878:21 962:13 1044:3)
  [GC60 240] exit 1: 6 of 6 cuts differ (628:2 688:3 794:2 878:1 962:1 1044:3)
  [GC60 W] exit 1: 6 of 6 cuts differ (628:93 688:38 794:58 878:113 962:82 1044:49)
B5: PASS
B6 · provider bookkeeping: missing timeframes and unknown tickers (0 required on the intraday runs)
  [S4_NQ60] missing_timeframes [], unknown_tickers []
  [S4_ES5] missing_timeframes [], unknown_tickers []
  [S4_ES5_s8000] missing_timeframes [], unknown_tickers []
  [S4_BTC60] missing_timeframes [], unknown_tickers []
  [S4_GC60] missing_timeframes [], unknown_tickers []
  [S4_sty_swing_NQ60] missing_timeframes [], unknown_tickers []
  [S4_sty_scalpfit_NQ60] missing_timeframes [], unknown_tickers []
  [S4_sty_scalpnofit_NQ60] missing_timeframes [], unknown_tickers []
  [S4_sty_scalp_ES5] missing_timeframes [], unknown_tickers []
  [S4_sty_custom_ES5] missing_timeframes [], unknown_tickers []
  [S4_NQD] missing_timeframes ["60"], unknown_tickers [] (reported: R7 asks for 60 below a D chart; ignore_invalid_timeframe)
B6: PASS
B7 · regression: PARITY S2 DOL Price = DOL Price on S4 (gated); DOL Price against S3 and against S3 + the f_changedT fix (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S3 410 bars differ (first 531); vs S3 + f_changedT fix 0; ledger hit rate S4 0.7686246418338109, S3 0.7705503931379557, S3 + fix 0.7686246418338109
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S3 101 bars differ (first 227); vs S3 + f_changedT fix 3 (first 227); ledger hit rate S4 0.6976411722659042, S3 0.6981534090909091, S3 + fix 0.6976411722659042
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S3 306 bars differ (first 162); vs S3 + f_changedT fix 0; ledger hit rate S4 0.6319018404907976, S3 0.6318972033257747, S3 + fix 0.6319018404907976
B7: PASS
B8 · PineTS ms/bar, S4 against S3 (reported, not gated)
  [NQ60] S4 3.18 ms/bar (6271 bars, 19963 ms); S3 3.81 ms/bar (6271 bars, 23892 ms)
  [ES5] S4 2.49 ms/bar (8000 bars, 19952 ms); S3 3.06 ms/bar (8000 bars, 24504 ms)
  [BTC60] S4 2.82 ms/bar (8000 bars, 22569 ms); S3 3.45 ms/bar (8000 bars, 27596 ms)
B8: REPORTED
B9 · validator: 0 errors and no new error or warning against S3; f_changedT probe (probes/s4_fchanged.pine, NQ 1h, 600 bars)
  S3: 0 errors, 1 warnings; lints 0/0/10
  S4: 0 errors, 1 warnings; lints 0/0/7
    new info (not gated) vs S3 (1 vs 0): apex-lint|APX5|2|weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the Sunday-evenin
    gone vs S3 (0 vs 1): apex-lint|APX5|2|time_close(tf): PineTS #.#.# returns the session OPEN for "D" and a UTC-grid bucket time for intraday timeframes (probes P#
    gone vs S3 (0 vs 1): apex-lint|APX5|2|time()/time_close() with a negative bars_back: PineTS #.#.# returns na on every bar for both (TradingView returns the expec
    gone vs S3 (0 vs 1): apex-lint|APX3|2|request.security(..., lookahead_on) evaluates user function 'f_htfFvg()'; every returned value carries a visible [n>=#] off
    gone vs S3 (0 vs 1): apex-lint|APX5|2|weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the Sunday-evenin
  validator: ok
  probe: S4 form equals the global form on 600 / 600 of 600 bars; 33 day changes; S0-S3 form agrees on 33 of 600 (PineTS 0.13.1 defect present)
B9: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S4.pine` sha256 `ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S4 GATE: PASS**

## S4 independent review · 2026-12-06

**Scope.** The S4 diff (`snapshots/S3.pine` → writer commit `14231ae`, file sha256 `15a6591d…`, +260 / −160 lines),
read against the S4 card, ARCH §3.1 row 13, §5, §15 rules 2, 3, 7, 7b, 8, §16.1, §16.2, §17.2, §17.5, MATH F-26/F-27,
FEATURE_REGISTRY HTF-01-04, DOL_V2_MIGRATION M005-M008, M076, M078, M108-M121, AI-1, AI-2, the evidence ledger §3.9
and E11 §9.2. Signatures were checked in the docs mirror: `request.security` (`ignore_invalid_symbol`),
`request.security_lower_tf` (timeframe at or below the chart, `ignore_invalid_timeframe`), `input.symbol` (`active`),
`timeframe.in_seconds` (simple string → simple int; 2,628,003 s for "1M") and `table.cell_set_tooltip`.

**Gate before any change** (dry run, `step_gate.sh 4 --no-record`, 14:13 UTC, sha256 `15a6591d…`): G1-G5 and B
PASS, matching the writer's report. B2/B3 MATCH, B4 6/6 cuts IDENTICAL, B5 all six leak controls DIFFER at 6/6 cuts,
B7 S2 parity 0 mismatches, B9 probe 600/600.

### Finding fixed
- **R-S4-1 · `HTF_AGE` missed the longest trading date (q_k false N/A).** q_k = 0 when a row's `time[1]` has not
  changed for more than ceil(HTF_AGE · sec_k / sec_chart) chart bars. Per the writer's comment, the longest HTF bar
  is a 31-day month (1.019), so HTF_AGE = 1.02. That does not hold for D bars that follow the exchange trade date. On
  a CME holiday the Globex session (17:00 CT to a 12:00-13:30 CT halt) carries the next business day's trade date, so
  one trade date holds the holiday session plus the next full session.
  - Measured in the data lab with holiday sessions merged into the next trade date:
    - NQ 1h and ES 1h: 42 bars (19 + 23) on five holidays (2025-05-26, 06-19, 09-01, 2026-01-19, 02-16);
    - ES 5m: 504 bars (2026-02-16);
    - GC 1h: 44 bars with a 13:30 CT halt (2026-02-16).
  - The 1.02 limits are 25 bars (1h) and 294 bars (5m), so on such a date the Day Trading HTF row (D) would read N/A for
    the last 16 of 42 bars (1h) and 210 of 504 bars (5m). M18 (S5) would also drop the row from A_c and n_eff.
  - Fix: `HTF_AGE = 2.0`, which gives limits of 48 and 576 bars and covers the 43.5 h maximum (20.5 + 23). The derivation
    is rewritten in §01 and the q_k comment in §08 points to it. A same-symbol read lags only on a feed fault, which is
    now flagged up to one HTF bar later.
  - Offline effect: none, as expected. The harness's `--agg session` puts each session in its own D bar, so no harness D
    bar exceeds 1.02. Every plot of the six S4 runs (NQ 1h, ES 5m first and second 8,000 bars, BTC 1h, GC 1h, NQ D) is
    identical before and after the fix: 0 of 907,788 values differ.
  - NOT RUN on TradingView. Two inputs come from general knowledge, not the knowledge base: TradingView's CME daily bars
    follow the trade date, and the holiday-session trade-date rule (CME holiday calendars). Neither has been verified.
    The fix is harmless if either premise is wrong.

### Checked and left unchanged
- **Pine v6.**
  - Qualifiers: `chSec`, `styleRung` and `rung` are simple int. `tfH`, `tfS`, `tfE` and `ltfTf` are simple string, as
    `f_tfSafe(simple string)` and `timeframe.in_seconds` need.
  - R1-R3 tuples (18 / 13 / 13): every element is shifted at its source (f_structure 12, f_htfFvg 5, `time[1]`).
    R4-R6 read `[high[1], low[1], time[1]]` and R8 reads `[close[1], high[1], low[1], time[1]]`, all with
    `lookahead_on`. R7 does not go through `f_tfSafe` and is unread.
  - Order: no forward references; `okE` (§08) is read by `f_invalidation`, which is declared later.
  - History reads: `f_changedT` is the only user function with a history read on a parameter (now through a local), and
    every call site is global. A scan finds no other function reading the history of a parameter, so H-S4-1 affects
    no other function.
  - Budgets: 8 calls and 60 elements; plots 31 of 64, 24 of them transient.
- **Repaint.**
  - New-period flags come from each request's `time[1]`.
  - q_k and s_k are fixed within a realtime bar: `htfT` is set at the bar's open under `[1]` + `lookahead_on`.
  - Table texts come from `[1]` reads, with the AI-2 disclosure in the tooltip.
  - The AI-1 insert guards are kept: `f_pushExt` `high <= px` and the HTF FVG `hOk`.
- **Honesty.** Table tooltips are typed [L4] and say "a state, not a forecast". The PARITY plots are typed [L1]/[L4].
  No new "%" and no L5 wording.

### Discrepancies recorded (the architecture wins; nothing changed in S4)
- **D5 · Auto-fit at EXE = chart.**
  - ARCH §17.2 reads "a row ≤ chart TF steps up the ladder (v2 L71-96)".
  - The kept v2 ladder (M008, ARCH §21 KEEP) maps a 1h chart to D / 4H / 1H, and ARCH §16.1 R3 reads "row discarded
    when EXE ≤ chart TF".
  - The writer kept v2's thresholds (writer Decision 3): Day Trading on 1h shows the EXE row N/A. This matches §16.1 R3
    and M008, and §17.2's own reference to v2 L71-96.
  - The literal "≤" reading would move a 1h chart to W / D / 4H. Left for the user's compile checkpoint and the S16/S18
    visual layer to confirm.
- **D6 · M117 `aPDH/aPDL/aPWH/aPWL` (KEEP for S18) were replaced by R4/R5's continuous `pdH/pdL/pwH/pwL`**, which hold
  the same last-completed-period values. S18 reads those.
- **H-S4-2 (harness, Phase 6).** `run_pinets.mjs --agg session` splits a CME holiday session into its own D bar.
  - The exchange trade date, and TradingView's CME daily bars as expected (NOT RUN), fold it into the next business day.
  - Offline PDH/PDL parity (B2) therefore does not represent TradingView on the trade date after a holiday. There,
    `newD` arrives at the holiday session's open and the next PDH spans both sessions.
  - The VALIDATION_PLAN "Exchange holiday" test (row 11) should use trade-date aggregation or state this.

### Gate after the fix
The recorded entry above (2026-12-06T14:24:25Z, file and snapshot sha256 `ce19ba4a…`) has G1-G5 and B PASS.
- G4: DOL Price non-na on 100.00 / 99.89 / 97.40 % (NQ / ES / BTC); 0 missing timeframes.
- G5: IDENTICAL at 6 cuts on NQ 1h and GC 1h; self-test 12/12 on both.
- B4: IDENTICAL at 6/6 cuts. B5: every control DIFFERS at 6/6 cuts.
- B7: S2 parity 0 mismatches.
- B9: validator 0 errors, 1 inherited warning; probe 600/600.

NOT RUN: TradingView compile, Bar Replay, Profiler.

## S5 gate · 2026-12-06T15:11:36Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `25c3e72452c1f6c40f29cd0fde70bf117a828e88af1a8b517cb5514e1d3c6a99` (2793 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S4.pine` sha256 `ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81`
- git HEAD `c5d75f5`; config line (gate_steps.conf): `S5|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4],PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S5 Ac [L4],PARITY S5 neff [L4]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 25c3e72452c1f6c40f29cd0fde70bf117a828e88af1a8b517cb5514e1d3c6a99
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L2182: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S4.pine`)
```
OK c117_L245
OK c118_L249
OK c119_L250
OK c120_L251
OK c121_L252
OK c122_L253
OK c123_L254
OK c124_L255
OK c125_L256
OK c126_L260
OK c127_L263
OK c128_L264
OK c129_L265
OK c130_L266
OK c131_L267
OK c132_L268
OK c133_L271
OK c134_L272
OK c135_L273
OK c136_L274
OK c137_L275
OK c138_L276
OK c139_L277
OK c140_L278
OK c141_L279
OK c142_L280
OK c143_L283
OK c144_L284
OK c145_L285
OK c146_L286
OK c147_L287
OK c148_L288
OK c175_L342
OK c176_L350
OK c251_L487
OK c252_L498
OK c253_L507
OK c254_L526
OK c255_L554
OK c256_L581
OK c257_L586
OK c299_L927
OK c300_L942
OK c301_L960
OK c302_L967
OK c303_L1035
OK c304_L1076
OK c379_L1375
OK c380_L1385
OK c381_L1386
OK c382_L1387
OK c383_L1388
OK c384_L1389
OK c385_L1390
OK c386_L1391
OK c387_L1392
OK c388_L1393
OK c389_L1394
OK c390_L1396
OK c391_L1397
OK c392_L1400
OK c393_L1401
OK c394_L1402
OK c395_L1403
OK c396_L1404
OK c397_L1405
OK c398_L1407
OK c399_L1413
OK c400_L1414
OK c401_L1415
OK c402_L1416
OK c403_L1417
OK c426_L1461
OK c427_L1465
OK c428_L1466
OK c429_L1467
OK c430_L1468
OK c431_L1469
OK c468_L1523
OK c469_L1545
OK c470_L1670
OK c471_L1696
OK c472_L1703
OK c504_L2041
OK c505_L2572
OK c506_L2573
OK c507_L2574
OK c508_L2575
OK c509_L2578
OK c535_L2753
OK c536_L2758
OK c547_L2772
OK c548_L2777
OK c549_L2778
OK c550_L2779
OK c551_L2780
OK c552_L2781
OK c553_L2782
OK c554_L2783
OK c555_L2784
OK c556_L2785
OK c557_L2786
OK c558_L2787
OK c559_L2788
OK c560_L2789
OK c561_L2790
OK c562_L2791
OK c563_L2792
OK c564_L2793
SUMMARY: 109 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S5) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S5 schedule)
  section markers: present | statements: 1972 | request.* calls: 8 (8 unique; 60 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT    9 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L304: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-TAG (REPORT): 9 finding(s), first 8 shown
  L1902: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2599: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2602: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2604: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2675: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2694: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L2749: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L2753: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1307: expression f_ctxH(HTF_P, fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1308: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1309: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S5)
  section markers: present | logical lines: 1972 | functions/methods: 69 (6 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_sessTrack, f_changedT) | globals: 506
  diff-aware blocking: on, 610 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S4.pine
  plot counts: 36 of 64 (36 calls; 0 with a series colour) | transient parity plots: 29 of 31 :: PARITY S2 DOL Price, PARITY S4 PDH [L1], PARITY S4 PDL [L1], PARITY S4 PWH [L1], PARITY S4 PWL [L1], PARITY S4 new D [L1], PARITY S4 new W [L1], PARITY S4 new HTF [L1], PARITY S4 new STF [L1], PARITY S4 HTF row [L4], PARITY S4 STF row [L4], PARITY S4 EXE row [L4], PARITY S5 pvH3 [L3], PARITY S5 pvL3 [L3], PARITY S5 pvH5 [L3], PARITY S5 pvL5 [L3], PARITY S5 brkI3 [L3], PARITY S5 lvlI3 [L3], PARITY S5 brkS5 [L3], PARITY S5 lvlS5 [L3], PARITY S5 sStr [L4], PARITY S5 protH [L3], PARITY S5 protL [L3], PARITY S5 trState [L4], PARITY S5 rc [L3], PARITY S5 boxTop [L3], PARITY S5 boxBot [L3], PARITY S5 Ac [L4], PARITY S5 neff [L4]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1471 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1472 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1473 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1474 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1475 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1478 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1479 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1480 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L2606 alertcondition=1, L2607 alertcondition=1, L2608 alertcondition=1, L2749 plot=1, L2751 plot=1, L2752 plot=1, L2753 plot=1, L2758 plot=1, L2762 plot=1, L2763 plot=1, L2764 plot=1, L2765 plot=1, L2766 plot=1, L2767 plot=1, L2768 plot=1, L2769 plot=1, L2770 plot=1, L2771 plot=1, L2772 plot=1, L2777 plot=1, L2778 plot=1, L2779 plot=1, L2780 plot=1, L2781 plot=1, L2782 plot=1, L2783 plot=1, L2784 plot=1, L2785 plot=1, L2786 plot=1, L2787 plot=1, L2788 plot=1, L2789 plot=1, L2790 plot=1, L2791 plot=1, L2792 plot=1, L2793 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 22579 ms | 33 plots | 6736 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:881, PARITY S2 DOL Price:6256, PARITY S4 PDH [L1]:6267, PARITY S4 PDL [L1]:6267, PARITY S4 PWH [L1]:6267, PARITY S4 PWL [L1]:6267, PARITY S4 new D [L1]:6271, PARITY S4 new W [L1]:6271, PARITY S4 new HTF [L1]:6271, PARITY S4 new STF [L1]:6271, PARITY S4 HTF row [L4]:5945, PARITY S4 STF row [L4]:6221, PARITY S4 EXE row [L4]:0, PARITY S5 pvH3 [L3]:570, PARITY S5 pvL3 [L3]:588, PARITY S5 pvH5 [L3]:361, PARITY S5 pvL5 [L3]:367, PARITY S5 brkI3 [L3]:6271, PARITY S5 lvlI3 [L3]:456, PARITY S5 brkS5 [L3]:6271, PARITY S5 lvlS5 [L3]:195, PARITY S5 sStr [L4]:6271, PARITY S5 protH [L3]:2839, PARITY S5 protL [L3]:3392, PARITY S5 trState [L4]:5751, PARITY S5 rc [L3]:6271, PARITY S5 boxTop [L3]:4251, PARITY S5 boxBot [L3]:4251, PARITY S5 Ac [L4]:6221, PARITY S5 neff [L4]:6221
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 25c3e72452c1f6c40f29cd0fde70bf117a828e88af1a8b517cb5514e1d3c6a99 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 22579 ms = 3.60 ms/bar (machine-dependent, not a TradingView figure) | 33 plots | 6736 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 825/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/5758 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 515/5758 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 539/5758 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 334/5758 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 342/5758 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 412/5758 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 184/5758 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 2653/5758 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3105/5758 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 5751/5758 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S5 Ac [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 neff [L4]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 25509 ms | 33 plots | 7348 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7972, DOL Dist ATR [L2]:7972, Ledger hit rate [R]:7690, Swept DOL Price:843, PARITY S2 DOL Price:7972, PARITY S4 PDH [L1]:7927, PARITY S4 PDL [L1]:7927, PARITY S4 PWH [L1]:7099, PARITY S4 PWL [L1]:7099, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:3511, PARITY S4 STF row [L4]:7279, PARITY S4 EXE row [L4]:7783, PARITY S5 pvH3 [L3]:761, PARITY S5 pvL3 [L3]:750, PARITY S5 pvH5 [L3]:488, PARITY S5 pvL5 [L3]:467, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:579, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:152, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:4403, PARITY S5 protL [L3]:3580, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:5794, PARITY S5 boxBot [L3]:5794, PARITY S5 Ac [L4]:7783, PARITY S5 neff [L4]:7783
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 25c3e72452c1f6c40f29cd0fde70bf117a828e88af1a8b517cb5514e1d3c6a99 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 25509 ms = 3.19 ms/bar (machine-dependent, not a TradingView figure) | 33 plots | 7348 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7478/7487 bars after warm-up (99.88 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7478/7487 bars after warm-up (99.88 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 799/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7478/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 3511/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7279/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 712/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 704/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 461/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 436/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 544/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 140/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 4294/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3193/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S5 Ac [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 neff [L4]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 25992 ms | 33 plots | 6462 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7668, DOL Dist ATR [L2]:7668, Ledger hit rate [R]:7699, Swept DOL Price:529, PARITY S2 DOL Price:7668, PARITY S4 PDH [L1]:7976, PARITY S4 PDL [L1]:7976, PARITY S4 PWH [L1]:7976, PARITY S4 PWL [L1]:7976, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:7472, PARITY S4 STF row [L4]:7908, PARITY S4 EXE row [L4]:0, PARITY S5 pvH3 [L3]:680, PARITY S5 pvL3 [L3]:714, PARITY S5 pvH5 [L3]:469, PARITY S5 pvL5 [L3]:477, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:591, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:93, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:6506, PARITY S5 protL [L3]:1472, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:6725, PARITY S5 boxBot [L3]:6725, PARITY S5 Ac [L4]:7908, PARITY S5 neff [L4]:7908
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 25c3e72452c1f6c40f29cd0fde70bf117a828e88af1a8b517cb5514e1d3c6a99 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 25992 ms = 3.25 ms/bar (machine-dependent, not a TradingView figure) | 33 plots | 6462 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7306/7487 bars after warm-up (97.58 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7306/7487 bars after warm-up (97.58 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 516/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7306/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 7472/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 654/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 692/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 446/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 460/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 563/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 74/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 6244/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 1243/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S5 Ac [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 neff [L4]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4],PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S5 Ac [L4],PARITY S5 neff [L4]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 20477 ms, 33 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S4 PDH [L1]: 0/5771 | PARITY S4 PDL [L1]: 0/5771 | PARITY S4 PWH [L1]: 0/5771 | PARITY S4 PWL [L1]: 0/5771 | PARITY S4 new D [L1]: 0/5771 | PARITY S4 new W [L1]: 0/5771 | PARITY S4 new HTF [L1]: 0/5771 | PARITY S4 new STF [L1]: 0/5771 | PARITY S4 HTF row [L4]: 0/5771 | PARITY S4 STF row [L4]: 0/5771 | PARITY S4 EXE row [L4]: 0/5771 | PARITY S5 pvH3 [L3]: 0/5771 | PARITY S5 pvL3 [L3]: 0/5771 | PARITY S5 pvH5 [L3]: 0/5771 | PARITY S5 pvL5 [L3]: 0/5771 | PARITY S5 brkI3 [L3]: 0/5771 | PARITY S5 lvlI3 [L3]: 0/5771 | PARITY S5 brkS5 [L3]: 0/5771 | PARITY S5 lvlS5 [L3]: 0/5771 | PARITY S5 sStr [L4]: 0/5771 | PARITY S5 protH [L3]: 0/5771 | PARITY S5 protL [L3]: 0/5771 | PARITY S5 trState [L4]: 0/5771 | PARITY S5 rc [L3]: 0/5771 | PARITY S5 boxTop [L3]: 0/5771 | PARITY S5 boxBot [L3]: 0/5771 | PARITY S5 Ac [L4]: 0/5771 | PARITY S5 neff [L4]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S4 PDH [L1]: 0/5861 | PARITY S4 PDL [L1]: 0/5861 | PARITY S4 PWH [L1]: 0/5861 | PARITY S4 PWL [L1]: 0/5861 | PARITY S4 new D [L1]: 0/5861 | PARITY S4 new W [L1]: 0/5861 | PARITY S4 new HTF [L1]: 0/5861 | PARITY S4 new STF [L1]: 0/5861 | PARITY S4 HTF row [L4]: 0/5861 | PARITY S4 STF row [L4]: 0/5861 | PARITY S4 EXE row [L4]: 0/5861 | PARITY S5 pvH3 [L3]: 0/5861 | PARITY S5 pvL3 [L3]: 0/5861 | PARITY S5 pvH5 [L3]: 0/5861 | PARITY S5 pvL5 [L3]: 0/5861 | PARITY S5 brkI3 [L3]: 0/5861 | PARITY S5 lvlI3 [L3]: 0/5861 | PARITY S5 brkS5 [L3]: 0/5861 | PARITY S5 lvlS5 [L3]: 0/5861 | PARITY S5 sStr [L4]: 0/5861 | PARITY S5 protH [L3]: 0/5861 | PARITY S5 protL [L3]: 0/5861 | PARITY S5 trState [L4]: 0/5861 | PARITY S5 rc [L3]: 0/5861 | PARITY S5 boxTop [L3]: 0/5861 | PARITY S5 boxBot [L3]: 0/5861 | PARITY S5 Ac [L4]: 0/5861 | PARITY S5 neff [L4]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S4 PDH [L1]: 0/5938 | PARITY S4 PDL [L1]: 0/5938 | PARITY S4 PWH [L1]: 0/5938 | PARITY S4 PWL [L1]: 0/5938 | PARITY S4 new D [L1]: 0/5938 | PARITY S4 new W [L1]: 0/5938 | PARITY S4 new HTF [L1]: 0/5938 | PARITY S4 new STF [L1]: 0/5938 | PARITY S4 HTF row [L4]: 0/5938 | PARITY S4 STF row [L4]: 0/5938 | PARITY S4 EXE row [L4]: 0/5938 | PARITY S5 pvH3 [L3]: 0/5938 | PARITY S5 pvL3 [L3]: 0/5938 | PARITY S5 pvH5 [L3]: 0/5938 | PARITY S5 pvL5 [L3]: 0/5938 | PARITY S5 brkI3 [L3]: 0/5938 | PARITY S5 lvlI3 [L3]: 0/5938 | PARITY S5 brkS5 [L3]: 0/5938 | PARITY S5 lvlS5 [L3]: 0/5938 | PARITY S5 sStr [L4]: 0/5938 | PARITY S5 protH [L3]: 0/5938 | PARITY S5 protL [L3]: 0/5938 | PARITY S5 trState [L4]: 0/5938 | PARITY S5 rc [L3]: 0/5938 | PARITY S5 boxTop [L3]: 0/5938 | PARITY S5 boxBot [L3]: 0/5938 | PARITY S5 Ac [L4]: 0/5938 | PARITY S5 neff [L4]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S4 PDH [L1]: 0/6028 | PARITY S4 PDL [L1]: 0/6028 | PARITY S4 PWH [L1]: 0/6028 | PARITY S4 PWL [L1]: 0/6028 | PARITY S4 new D [L1]: 0/6028 | PARITY S4 new W [L1]: 0/6028 | PARITY S4 new HTF [L1]: 0/6028 | PARITY S4 new STF [L1]: 0/6028 | PARITY S4 HTF row [L4]: 0/6028 | PARITY S4 STF row [L4]: 0/6028 | PARITY S4 EXE row [L4]: 0/6028 | PARITY S5 pvH3 [L3]: 0/6028 | PARITY S5 pvL3 [L3]: 0/6028 | PARITY S5 pvH5 [L3]: 0/6028 | PARITY S5 pvL5 [L3]: 0/6028 | PARITY S5 brkI3 [L3]: 0/6028 | PARITY S5 lvlI3 [L3]: 0/6028 | PARITY S5 brkS5 [L3]: 0/6028 | PARITY S5 lvlS5 [L3]: 0/6028 | PARITY S5 sStr [L4]: 0/6028 | PARITY S5 protH [L3]: 0/6028 | PARITY S5 protL [L3]: 0/6028 | PARITY S5 trState [L4]: 0/6028 | PARITY S5 rc [L3]: 0/6028 | PARITY S5 boxTop [L3]: 0/6028 | PARITY S5 boxBot [L3]: 0/6028 | PARITY S5 Ac [L4]: 0/6028 | PARITY S5 neff [L4]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S4 PDH [L1]: 0/6104 | PARITY S4 PDL [L1]: 0/6104 | PARITY S4 PWH [L1]: 0/6104 | PARITY S4 PWL [L1]: 0/6104 | PARITY S4 new D [L1]: 0/6104 | PARITY S4 new W [L1]: 0/6104 | PARITY S4 new HTF [L1]: 0/6104 | PARITY S4 new STF [L1]: 0/6104 | PARITY S4 HTF row [L4]: 0/6104 | PARITY S4 STF row [L4]: 0/6104 | PARITY S4 EXE row [L4]: 0/6104 | PARITY S5 pvH3 [L3]: 0/6104 | PARITY S5 pvL3 [L3]: 0/6104 | PARITY S5 pvH5 [L3]: 0/6104 | PARITY S5 pvL5 [L3]: 0/6104 | PARITY S5 brkI3 [L3]: 0/6104 | PARITY S5 lvlI3 [L3]: 0/6104 | PARITY S5 brkS5 [L3]: 0/6104 | PARITY S5 lvlS5 [L3]: 0/6104 | PARITY S5 sStr [L4]: 0/6104 | PARITY S5 protH [L3]: 0/6104 | PARITY S5 protL [L3]: 0/6104 | PARITY S5 trState [L4]: 0/6104 | PARITY S5 rc [L3]: 0/6104 | PARITY S5 boxTop [L3]: 0/6104 | PARITY S5 boxBot [L3]: 0/6104 | PARITY S5 Ac [L4]: 0/6104 | PARITY S5 neff [L4]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S4 PDH [L1]: 0/6195 | PARITY S4 PDL [L1]: 0/6195 | PARITY S4 PWH [L1]: 0/6195 | PARITY S4 PWL [L1]: 0/6195 | PARITY S4 new D [L1]: 0/6195 | PARITY S4 new W [L1]: 0/6195 | PARITY S4 new HTF [L1]: 0/6195 | PARITY S4 new STF [L1]: 0/6195 | PARITY S4 HTF row [L4]: 0/6195 | PARITY S4 STF row [L4]: 0/6195 | PARITY S4 EXE row [L4]: 0/6195 | PARITY S5 pvH3 [L3]: 0/6195 | PARITY S5 pvL3 [L3]: 0/6195 | PARITY S5 pvH5 [L3]: 0/6195 | PARITY S5 pvL5 [L3]: 0/6195 | PARITY S5 brkI3 [L3]: 0/6195 | PARITY S5 lvlI3 [L3]: 0/6195 | PARITY S5 brkS5 [L3]: 0/6195 | PARITY S5 lvlS5 [L3]: 0/6195 | PARITY S5 sStr [L4]: 0/6195 | PARITY S5 protH [L3]: 0/6195 | PARITY S5 protL [L3]: 0/6195 | PARITY S5 trState [L4]: 0/6195 | PARITY S5 rc [L3]: 0/6195 | PARITY S5 boxTop [L3]: 0/6195 | PARITY S5 boxBot [L3]: 0/6195 | PARITY S5 Ac [L4]: 0/6195 | PARITY S5 neff [L4]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S5_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4],PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S5 Ac [L4],PARITY S5 neff [L4]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 4032 ms, 33 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S4 PDH [L1]: 0/587 | PARITY S4 PDL [L1]: 0/587 | PARITY S4 PWH [L1]: 0/587 | PARITY S4 PWL [L1]: 0/587 | PARITY S4 new D [L1]: 0/587 | PARITY S4 new W [L1]: 0/587 | PARITY S4 new HTF [L1]: 0/587 | PARITY S4 new STF [L1]: 0/587 | PARITY S4 HTF row [L4]: 0/587 | PARITY S4 STF row [L4]: 0/587 | PARITY S4 EXE row [L4]: 0/587 | PARITY S5 pvH3 [L3]: 0/587 | PARITY S5 pvL3 [L3]: 0/587 | PARITY S5 pvH5 [L3]: 0/587 | PARITY S5 pvL5 [L3]: 0/587 | PARITY S5 brkI3 [L3]: 0/587 | PARITY S5 lvlI3 [L3]: 0/587 | PARITY S5 brkS5 [L3]: 0/587 | PARITY S5 lvlS5 [L3]: 0/587 | PARITY S5 sStr [L4]: 0/587 | PARITY S5 protH [L3]: 0/587 | PARITY S5 protL [L3]: 0/587 | PARITY S5 trState [L4]: 0/587 | PARITY S5 rc [L3]: 0/587 | PARITY S5 boxTop [L3]: 0/587 | PARITY S5 boxBot [L3]: 0/587 | PARITY S5 Ac [L4]: 0/587 | PARITY S5 neff [L4]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S4 PDH [L1]: 0/677 | PARITY S4 PDL [L1]: 0/677 | PARITY S4 PWH [L1]: 0/677 | PARITY S4 PWL [L1]: 0/677 | PARITY S4 new D [L1]: 0/677 | PARITY S4 new W [L1]: 0/677 | PARITY S4 new HTF [L1]: 0/677 | PARITY S4 new STF [L1]: 0/677 | PARITY S4 HTF row [L4]: 0/677 | PARITY S4 STF row [L4]: 0/677 | PARITY S4 EXE row [L4]: 0/677 | PARITY S5 pvH3 [L3]: 0/677 | PARITY S5 pvL3 [L3]: 0/677 | PARITY S5 pvH5 [L3]: 0/677 | PARITY S5 pvL5 [L3]: 0/677 | PARITY S5 brkI3 [L3]: 0/677 | PARITY S5 lvlI3 [L3]: 0/677 | PARITY S5 brkS5 [L3]: 0/677 | PARITY S5 lvlS5 [L3]: 0/677 | PARITY S5 sStr [L4]: 0/677 | PARITY S5 protH [L3]: 0/677 | PARITY S5 protL [L3]: 0/677 | PARITY S5 trState [L4]: 0/677 | PARITY S5 rc [L3]: 0/677 | PARITY S5 boxTop [L3]: 0/677 | PARITY S5 boxBot [L3]: 0/677 | PARITY S5 Ac [L4]: 0/677 | PARITY S5 neff [L4]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S4 PDH [L1]: 0/754 | PARITY S4 PDL [L1]: 0/754 | PARITY S4 PWH [L1]: 0/754 | PARITY S4 PWL [L1]: 0/754 | PARITY S4 new D [L1]: 0/754 | PARITY S4 new W [L1]: 0/754 | PARITY S4 new HTF [L1]: 0/754 | PARITY S4 new STF [L1]: 0/754 | PARITY S4 HTF row [L4]: 0/754 | PARITY S4 STF row [L4]: 0/754 | PARITY S4 EXE row [L4]: 0/754 | PARITY S5 pvH3 [L3]: 0/754 | PARITY S5 pvL3 [L3]: 0/754 | PARITY S5 pvH5 [L3]: 0/754 | PARITY S5 pvL5 [L3]: 0/754 | PARITY S5 brkI3 [L3]: 0/754 | PARITY S5 lvlI3 [L3]: 0/754 | PARITY S5 brkS5 [L3]: 0/754 | PARITY S5 lvlS5 [L3]: 0/754 | PARITY S5 sStr [L4]: 0/754 | PARITY S5 protH [L3]: 0/754 | PARITY S5 protL [L3]: 0/754 | PARITY S5 trState [L4]: 0/754 | PARITY S5 rc [L3]: 0/754 | PARITY S5 boxTop [L3]: 0/754 | PARITY S5 boxBot [L3]: 0/754 | PARITY S5 Ac [L4]: 0/754 | PARITY S5 neff [L4]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S4 PDH [L1]: 0/844 | PARITY S4 PDL [L1]: 0/844 | PARITY S4 PWH [L1]: 0/844 | PARITY S4 PWL [L1]: 0/844 | PARITY S4 new D [L1]: 0/844 | PARITY S4 new W [L1]: 0/844 | PARITY S4 new HTF [L1]: 0/844 | PARITY S4 new STF [L1]: 0/844 | PARITY S4 HTF row [L4]: 0/844 | PARITY S4 STF row [L4]: 0/844 | PARITY S4 EXE row [L4]: 0/844 | PARITY S5 pvH3 [L3]: 0/844 | PARITY S5 pvL3 [L3]: 0/844 | PARITY S5 pvH5 [L3]: 0/844 | PARITY S5 pvL5 [L3]: 0/844 | PARITY S5 brkI3 [L3]: 0/844 | PARITY S5 lvlI3 [L3]: 0/844 | PARITY S5 brkS5 [L3]: 0/844 | PARITY S5 lvlS5 [L3]: 0/844 | PARITY S5 sStr [L4]: 0/844 | PARITY S5 protH [L3]: 0/844 | PARITY S5 protL [L3]: 0/844 | PARITY S5 trState [L4]: 0/844 | PARITY S5 rc [L3]: 0/844 | PARITY S5 boxTop [L3]: 0/844 | PARITY S5 boxBot [L3]: 0/844 | PARITY S5 Ac [L4]: 0/844 | PARITY S5 neff [L4]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S4 PDH [L1]: 0/920 | PARITY S4 PDL [L1]: 0/920 | PARITY S4 PWH [L1]: 0/920 | PARITY S4 PWL [L1]: 0/920 | PARITY S4 new D [L1]: 0/920 | PARITY S4 new W [L1]: 0/920 | PARITY S4 new HTF [L1]: 0/920 | PARITY S4 new STF [L1]: 0/920 | PARITY S4 HTF row [L4]: 0/920 | PARITY S4 STF row [L4]: 0/920 | PARITY S4 EXE row [L4]: 0/920 | PARITY S5 pvH3 [L3]: 0/920 | PARITY S5 pvL3 [L3]: 0/920 | PARITY S5 pvH5 [L3]: 0/920 | PARITY S5 pvL5 [L3]: 0/920 | PARITY S5 brkI3 [L3]: 0/920 | PARITY S5 lvlI3 [L3]: 0/920 | PARITY S5 brkS5 [L3]: 0/920 | PARITY S5 lvlS5 [L3]: 0/920 | PARITY S5 sStr [L4]: 0/920 | PARITY S5 protH [L3]: 0/920 | PARITY S5 protL [L3]: 0/920 | PARITY S5 trState [L4]: 0/920 | PARITY S5 rc [L3]: 0/920 | PARITY S5 boxTop [L3]: 0/920 | PARITY S5 boxBot [L3]: 0/920 | PARITY S5 Ac [L4]: 0/920 | PARITY S5 neff [L4]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S4 PDH [L1]: 0/1011 | PARITY S4 PDL [L1]: 0/1011 | PARITY S4 PWH [L1]: 0/1011 | PARITY S4 PWL [L1]: 0/1011 | PARITY S4 new D [L1]: 0/1011 | PARITY S4 new W [L1]: 0/1011 | PARITY S4 new HTF [L1]: 0/1011 | PARITY S4 new STF [L1]: 0/1011 | PARITY S4 HTF row [L4]: 0/1011 | PARITY S4 STF row [L4]: 0/1011 | PARITY S4 EXE row [L4]: 0/1011 | PARITY S5 pvH3 [L3]: 0/1011 | PARITY S5 pvL3 [L3]: 0/1011 | PARITY S5 pvH5 [L3]: 0/1011 | PARITY S5 pvL5 [L3]: 0/1011 | PARITY S5 brkI3 [L3]: 0/1011 | PARITY S5 lvlI3 [L3]: 0/1011 | PARITY S5 brkS5 [L3]: 0/1011 | PARITY S5 lvlS5 [L3]: 0/1011 | PARITY S5 sStr [L4]: 0/1011 | PARITY S5 protH [L3]: 0/1011 | PARITY S5 protL [L3]: 0/1011 | PARITY S5 trState [L4]: 0/1011 | PARITY S5 rc [L3]: 0/1011 | PARITY S5 boxTop [L3]: 0/1011 | PARITY S5 boxBot [L3]: 0/1011 | PARITY S5 Ac [L4]: 0/1011 | PARITY S5 neff [L4]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S5_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S5.sh`, sha256 `3b63bb781f82238bca8cc0da498bc1d04d9b564c38cac408959fa8e02e528b58`)
```
B1 · S5 static checks (comments stripped, strings masked; ARCH §4.1, §4.2, §17.4; ref_s5_structure.md §2.5)
  5 S4 identifiers gone; F-08 pivots at p = 3 / 5 (§10) and in f_structure; 22 constants; 34 interfaces; readers: sStr 4 (1 plot), trState 2 (1 plot), f_Ac 2 (1 plot), s18.ac 1 (0 plot), s18.nEff 1 (1 plot), s03s.b 1 (0 plot), s08.trS 1 (0 plot)
B1: PASS
Runs (S5 = apex/APEX_ULTIMATE.pine sha256 25c3e72452c1f6c4…)
  built apex/APEX_TESTS/phase5/out/S5_fstruct_probe.pine: 7 blocks, 218 lines
  reuse apex/APEX_TESTS/phase5/out/S5_ES5.json (script 25c3e72452c1…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S5_BTC60.json (script 25c3e72452c1…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S5_NQ60.json (script 25c3e72452c1…, data d32fe8a350e7…)
  run   apex/APEX_TESTS/phase5/out/S5_ES5_full.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES
  reuse apex/APEX_TESTS/phase5/out/S5_fs_BTC60.json (script 558780772032…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S5_fs_ES5.json (script 558780772032…, data f3d575147e4e…)
  run   apex/APEX_TESTS/phase5/out/S5_sty_custom_ES5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --inputs {"Trading Style":"Custom"}
  reuse apex/APEX_TESTS/phase5/out/S5_fs_NQ60.json (script 558780772032…, data d32fe8a350e7…)
  run   apex/APEX_TESTS/phase5/out/S5_sty_scalp_ES5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --inputs {"Trading Style":"Scalping"}
References (ref_s5_structure.py sha256 f05002c586c9ca8f…)
  reuse ref_s5_structure_NQ_1h
  reuse ref_s5_structure_ES_5m_b8000
  reuse ref_s5_structure_ES_5m
  reuse ref_s5_structure_BTC_1h_b8000
  reuse ref_s5_structure_NQ_1h_sw3all
  reuse ref_s5_structure_ES_5m_b8000_sw3all
  reuse ref_s5_structure_BTC_1h_b8000_sw3all
B2 · parity with ref_s5_structure.py (12 gated columns + box edges + fb / mss / eq: exact on every bar, warm-up 0)
  [S5_NQ60 vs ref_s5_structure_NQ_1h] exit 0: VERDICT: MATCH (106607 values in 17 columns)
  [S5_ES5 vs ref_s5_structure_ES_5m_b8000] exit 0: VERDICT: MATCH (136000 values in 17 columns)
  [S5_ES5_full vs ref_s5_structure_ES_5m] exit 0: VERDICT: MATCH (285362 values in 17 columns)
  [S5_BTC60 vs ref_s5_structure_BTC_1h_b8000] exit 0: VERDICT: MATCH (136000 values in 17 columns)
  ties [NQ_1h]: p3 570+588 events, right-side ties 0/1, newest-wins would differ 0/2; p5 361+367 events, right-side ties 0/0, newest-wins would differ 2/0
  ties [ES_5m_b8000]: p3 761+750 events, right-side ties 105/95, newest-wins would differ 199/197; p5 488+467 events, right-side ties 73/55, newest-wins would differ 133/122
  ties [ES_5m]: p3 1624+1581 events, right-side ties 185/178, newest-wins would differ 362/362; p5 1022+1002 events, right-side ties 132/100, newest-wins would differ 253/215
  ties [BTC_1h_b8000]: p3 680+714 events, right-side ties 504/468, newest-wins would differ 980/950; p5 469+477 events, right-side ties 355/305, newest-wins would differ 683/633
B2: PASS
B3 · the reference against E7 (e7check, engine all, raw compare; NQ 1h and ES 5m)
  [NQ_1h] 29 only/mismatch counts are 0; pivots p3 1158 / p5 728 events = E7; I(3) 457 events = E7
  [ES_5m] 29 only/mismatch counts are 0; pivots p3 3205 / p5 2024 events = E7; I(3) 1199 events = E7
B3: PASS
B4 · f_structure at p = 3 (probes/s5_fstruct.py: the file's own types, machines and f_structure on the chart TF)
  [NQ60]
    S(3) breaks 248, I(3) breaks 457, bars in state +1 / -1 / 0: 3251 / 3008 / 12
    f_structure probe: MATCH
  [ES5]
    S(3) breaks 219, I(3) breaks 580, bars in state +1 / -1 / 0: 3323 / 4666 / 11
    f_structure probe: MATCH
  [BTC60]
    S(3) breaks 122, I(3) breaks 591, bars in state +1 / -1 / 0: 1741 / 6237 / 22
    f_structure probe: MATCH
B4: PASS
B5 · M18 A_c and n_eff against the S4 row plots (engine bars = the reference dataOK; held otherwise; 1e-9 · max(1, |x|))
  [S5_NQ60] day priors: A_c 0 mismatches, n_eff 0, max |diff| 0.0e+0; n_eff values {"1.0000":276,"1.6393":5945}; expected 2-row value 1.6393 on 5945 bars
  [S5_ES5] day priors: A_c 0 mismatches, n_eff 0, max |diff| 3.3e-11; n_eff values {"1.0000":504,"1.5267":3768,"2.1531":3511}; expected 3-row value 2.1531 on 3511 bars
  [S5_BTC60] day priors: A_c 0 mismatches, n_eff 0, max |diff| 0.0e+0; n_eff values {"1.0000":436,"1.6393":7472}; expected 2-row value 1.6393 on 7472 bars
  [S5_sty_scalp_ES5] scalp priors: A_c 0 mismatches, n_eff 0, max |diff| 0.0e+0; n_eff values {"1.0000":144,"1.6000":3783}; expected 2-row value 1.6000 on 3783 bars
  [S5_sty_custom_ES5] day priors: A_c 0 mismatches, n_eff 0, max |diff| 3.3e-11; n_eff values {"1.0000":144,"1.5267":504,"2.1531":3279}; expected 3-row value 2.1531 on 3279 bars
B5: PASS
B6 · regression: PARITY S2 DOL Price = DOL Price on S5 (gated); DOL Price against S4 (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S4 4 bars differ (first 949); ledger hit rate S5 0.7684587813620072, S4 0.7686246418338109
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S4 358 bars differ (first 51); ledger hit rate S5 0.6951219512195121, S4 0.6976411722659042
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S4 585 bars differ (first 64); ledger hit rate S5 0.6347626339969372, S4 0.6319018404907976
B6: PASS
B7 · provider bookkeeping: missing timeframes and unknown tickers (0 required)
  [S5_NQ60] missing_timeframes [], unknown_tickers []
  [S5_ES5] missing_timeframes [], unknown_tickers []
  [S5_ES5_full] missing_timeframes [], unknown_tickers []
  [S5_BTC60] missing_timeframes [], unknown_tickers []
  [S5_sty_scalp_ES5] missing_timeframes [], unknown_tickers []
  [S5_sty_custom_ES5] missing_timeframes [], unknown_tickers []
B7: PASS
B8 · PineTS ms/bar, S5 against S4 (reported, not gated)
  [NQ60] S5 3.60 ms/bar (6271 bars, 22579 ms); S4 3.18 ms/bar (6271 bars, 19963 ms)
  [ES5] S5 3.19 ms/bar (8000 bars, 25509 ms); S4 2.49 ms/bar (8000 bars, 19952 ms)
  [BTC60] S5 3.25 ms/bar (8000 bars, 25992 ms); S4 2.82 ms/bar (8000 bars, 22569 ms)
B8: REPORTED
B9 · validator: 0 errors and no new error or warning against S4
  S4: 0 errors, 1 warnings; lints 0/0/7
  S5: 0 errors, 1 warnings; lints 0/0/7
B9: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S5.pine` sha256 `25c3e72452c1f6c40f29cd0fde70bf117a828e88af1a8b517cb5514e1d3c6a99`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S5 GATE: PASS**

## S5 step writer notes · 2026-12-06

**Record of S5:** the gate entry of 2026-12-06T15:11:36Z above (file and snapshot sha256 `25c3e724…`,
`behavioural/S5.sh` sha256 `3b63bb78…`). When this step started, the working `.pine` equalled `snapshots/S4.pine`
(sha256 `ce19ba4a…`, the S4 review fixes `fc7d0d5`). The session-sync commit `a0f1271` ("dev-notes: sync research and
workflow state", 15:02 UTC) swept in the S5 work in progress before the gate ran: `apex/APEX_ULTIMATE.pine` at sha256
`71786ff2…` (the dry-run file), `gate_steps.conf`, `probes/s5_fstruct.py` and an earlier `behavioural/S5.sh` that does
not run (a shell-quoting error; B5 also had a 1e-12 tolerance; both fixed before the dry run). That was not a step commit. The S5 commit completes the step;
the diff and the gate are against `snapshots/S4.pine` (+610 / −121 lines). `indicators/dol_engine.pine` was not
edited.

### Scope delivered (S5 card)
1. **Chart pivots (§10)** at p = 3 (`IN_P`, internal) and p = 5 (`SW_P`, swing) in MATH F-08's form at global scope:
   `high[p] > hh[p + 1] and high[p] >= hh` with `hh = ta.highest(high, p)` (mirrored for lows). Leftmost wins on equal
   highs / lows (C-23), knowable at i + p and stamped there. `ta.pivothigh` / `ta.pivotlow` are gone from the file.
2. **Pivot events** `PivEv{price, formT, confT, p}` (§03): `s03.evH3 / evL3 / evH5 / evL5` hold the latest event of
   each order and side (formT = the pivot bar's open time, confT = the confirmation bar's).
3. **Close-rule machines** (§05 methods, §12 `stepE4`): I(3) (`StrI`; latest unbroken pivot, strict close, labels
   1 first / 2 BOS / 3 CHoCH, a bar closing beyond both references skipped) and S(5) (`StrS`; atlas 04's corrected
   machine, C-16: the leg-extreme BOS reference R^H, the FIX protected rule P_L = the lowest low over [bar(R^H), t],
   the weak level W_H, CHoCH through P_H; mirrored). Both test before they register the bar's pivots (visibility
   "prev", ref_s5_structure.md §4's negative control).
4. **protH / protL** (P_H in state −1, P_L in state +1, na otherwise) and **sStr** (= S(5)'s state) as interfaces.
5. **Reason codes** (`RS_*` bits in `s03.rc`, weight 0): failed break of I(3) (a strict re-close through the broken
   level within `FB_BARS` = 5 bars), MSS (a raid of an unswept swing (5) extreme arms with the latest internal (3)
   swing of the other side; the first close through it within `MSS_BARS` = 8 bars fires, once), EQH / EQL (a swing
   (5) extreme within `EQ_ATR`·A = 0.10·ATR14 of the previous one of its side).
6. **NR7 range box** (`bxA / bxTop / bxBot / bxT0 / bxE`): seeded on an NR7 bar over the last 10 bars, grows while
   within 7 bars of the latest NR7, ends on a close beyond an edge, expires 100 bars after its seed. State only; no
   drawing yet.
7. **f_structure fixes (§06; the M13 rows R1-R3)**: the same two machines at `HTF_P` = 3 replace v2's swing/internal
   logic: the CHoCH lag is gone (FIX rule), the internal machine no longer applies both breaks on one bar, F-08
   leftmost-wins pivots, `hValid` keeps the trade-through rule on equal prints (`hiS <= pivH`, mirrored), and the
   dealing range is [P_L, W_H] in state +1, [W_L, P_H] in state −1 (atlas 04 ICTS-4), v2's rolling range in state 0.
   The 12 outputs keep their order and their `[1]` shift.
8. **M08** (`stepE8`): ER20 and its 500-bar percentile (`ta.percentrank`, na until bar 520 per the docs: the
   `na(er20[ER_PCTN])` mask), hysteresis TREND enter > 70 / exit < 60, RANGE enter < 30 / exit > 40, dwell 5, ties
   strict. `trState` ∈ {1 TREND, 0 TRANSITION, −1 RANGE}, descriptive, drift ≡ 0.
9. **M18** (`stepE11`): A_c = Σ q_k s_k / Σ q_k toward the buy side (na when Σ q_k = 0) and `f_Ac(side)` = side·A_c;
   n_eff = (Σ q_k)² / Σ_j Σ_k q_j q_k ρ_jk with the style priors (E11 §5.4: Day 0.22 / 0.31 / 0.06, Scalping 0.25 /
   0.36 / 0.08 for HTF-STF / STF-EXE / HTF-EXE).
10. **Removed:** v2's "Swing Pivot Length" input (`pivLen`; DOL_V2_MIGRATION M011) with `ph`, `pl`, `hhR`, `llR`.
    §13 step 9 (chart swing inserts, OB swing anchors) now reads the p = 5 events `s03.evH5 / evL5`.
- **Inputs:** 58 → 57 ("Swing Pivot Length" removed). **Plots:** 36 of 64 (RC-PLOT), 29 of the 31 transient.
- **Transient parity plots added** (constant colour `cGhost`, data window only, S20 removes them): "PARITY S5 pvH3 /
  pvL3 / pvH5 / pvL5 / brkI3 / lvlI3 / brkS5 / lvlS5 / protH / protL / rc / boxTop / boxBot [L3]" and "PARITY S5 sStr
  / trState / Ac / neff [L4]" (17).
- **Transient parity plots retired** (12, to stay within the 31-plot transient cap): "PARITY S2 Nearest In-Band", the
  eight "PARITY S3 …" plots (ATR14, ATR100, lvr, GAP flag, HOLE flag, integInH, dataOK, tau) and "PARITY S4 PMH [L1]",
  "PARITY S4 PML [L1]", "PARITY S4 new M [L1]". Their gates passed at S2-S4 (this log); the S3 / S4 values are still
  exported by ref_s3_atr.py / ref_s4_htf_levels.py. behavioural/S3.sh and S4.sh read those plots from
  `apex/APEX_ULTIMATE.pine`, so they no longer pass on the S5 file; their evidence is the recorded S3 / S4 gates.
  "PARITY S2 DOL Price" stays (B6's regression check).
- **gate_steps.conf:** an S5 line (core plots and warm-up unchanged; G5 signals DOL Price, the 11 remaining S4 plots and
  the 17 S5 plots).
- **New test files:** `behavioural/S5.sh`, `probes/s5_fstruct.py` (B4).

### Decisions
1. **One candidate per side in S(5).** Candidates are added only between up breaks and never removed in between, so
   R^H in state +1 is a running best (replaced only by a strictly higher swing high, the earliest on equal prices).
   One candidate with its running extremes (seeded with the pivot bar .. confirmation bar extremes) reproduces the
   reference's list without a history read back to the pivot bar (on BTC 1h such a span reaches 4,239 bars, above
   the 500-bar history limit).
2. **ρ priors keyed on the rung, not the style name.** Rung 0 (1H / 15m / 5m, the Scalping ladder) takes the Scalping
   priors; every other rung, Custom and Swing take the Day priors. ARCH keys the priors by style and is silent on
   auto-fit; with auto-fit a Scalping style on a 1h chart reads D / 4H rows, for which the Scalping (lower-TF) priors
   were not measured. Swing has no measured priors (E11 §5.4); it uses the Day ones (untested, stated in §01).
3. **EQ tolerance as a constant.** `EQ_ATR` = 0.10 (card: "within 0.10·A") for the M03 EQH / EQL marks. v2's
   `eqTol` input (default 0.10) stays for the pool merge until S7's M04 / M05 take it over.
4. **MSS raid pool cap.** `UNSW_CAP` = 1000 unswept swing (5) extremes per side, oldest first out. A cap, not a
   parameter: the data lab's peak is 557 (BTC 1h full history, ref summary), so it never binds there.
5. **f_structure runs on every bar of the requested context** from its first bar (no ATR or dataOK gate there), as
   v2 did; the probe reference uses `engine: "all"` for that reason (B4).
6. **M18 values are computed in E11 on engine bars** and held otherwise (the q_k / s_k it reads are engine-bar values).
7. **v2's pivot prominence removed** with `pivLen` and `hhR / llR` (DOL_V2_MIGRATION M101): step 9 passes 0.
   `Level.prom` / `Ext.prom` are still merged and copied, but nothing has read them since S2 removed the pillars.
8. **Event plots gated by `e4Ran`** (`barstate.isconfirmed and dataOK`): on a bar the engine skips, the machines'
   event fields still hold the previous engine bar's events, so the plots print 0 / na there.
9. **The v2 order blocks keep reading the p = 5 pivots** (`obSwingH / obSwingL`) until S8's M07 (OB default OFF).

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · ρ priors by style** (Decision 2): ARCH §17.2 / E11 §5.4 key them by trading style; S5 keys them by the rows
  actually requested (the rung), which equals the style unless auto-fit moved it.
- **D2 · Card "A_c = s·Σ q_k s_k / Σ q_k"**: the stored value is toward the buy side and `f_Ac(side)` applies s
  (ARCH §3.1 row 18's interface name).
- **D3 · Card consumers "BALANCED abstention and the Classic table"**: neither exists yet (S14, S18); the only readers
  today are the interface definitions and the PARITY plots (B1).
- **D4 · Card line references** (L830-831 for `hValid`) are DOL v2's; mapped to the S4 file by identifier.

### Harness findings
- **PineTS rounds function returns to 10 decimals** (StatementTransformer `math._precision` on a user function's
  return; ref/README.md already records it for series and `ta.*` values). `f_Ac(1)` = 2/3 reads 0.6666666667 while the
  `s18.nEff` field read directly keeps full precision. B5 uses ref/README.md's 1e-9 · max(1, |x|) tolerance; TradingView
  is not affected.

### Left for later steps (exported or computed, no consumer yet; owner in brackets)
- `sStr`, `trState` [S17 data window, S18 "Timeframe | Bias" table]; `f_Ac(side)`, `s18.nEff` [S14 BALANCED
  abstention, S18 table]; `protH / protL` [S7 M04 range-edge sources].
- `s03.evH3 / evL3` (internal p = 3 labels, attribute only) [S7 M04]; the reason-code bits [S14 reason codes].
- The NR7 box state [S7 range edges, S17 / S18 drawing].
- The 29 transient PARITY plots [S20].

### Acceptance evidence (S5 card)
- **G1-G5, B and G6:** PASS (gate entry above; the dry run before it, 15:05-15:11 UTC, passed the same way on the file
  before a comment-only rewrap of the §00 S5 paragraph).
  - G1: validator 0 errors, 1 warning (`nextId`, inherited); APX lints 0 errors, 0 warnings, 7 info.
  - G2: pynescript parsed all 109 changed chunks against `snapshots/S4.pine`.
  - G3: L-PCT, L-LBI, L-TIME, L-REQ clean (8 requests, 60 tuple elements, unchanged); RC-PLOT 36 of 64, 29 of 31
    transient; RC-GLOB, RC-HIST, RC-DRAW clean; RC-COLL 0 blocking (the new arrays state `// cap 6` and
    `// cap 1000`; the 21 reported findings are inherited lines).
  - G4: "DOL Price" non-na on 100.00 / 99.88 / 97.58 % of the bars after bar 513 (NQ / ES / BTC); 0 missing
    timeframes, 0 unknown tickers.
  - G5 (default cuts; signals DOL Price, the 11 S4 plots and the 17 S5 plots, i.e. the card's pivot and
    structure-state plots): IDENTICAL at all 6 cuts on NQ 1h (5771-6195) and GC 1h (587-1011); self-test 12/12 on
    both.
- **B1 (static):** the 5 S4 identifiers S5 replaces (`pivLen`, `ph`, `pl`, `hhR`, `llR`) are gone (each existed in S4);
  no `ta.pivothigh` / `ta.pivotlow`; the four F-08 pivot lines at global scope in §10 and the F-08 form in
  `f_structure`; 22 constants with the card's values in §01; the ER percentile mask; the test-before-register order in
  `stepE4` and `f_structure`; no history read in `stepE4` / `stepE8` / `stepE11`; `f_structure` returns 12
  `[1]`-shifted outputs; E4 after E0 and before step 1, E8 / E11 in §13; 34 interfaces defined; the consumer check
  (card): `sStr`, `trState`, `f_Ac`, `s18.ac`, `s18.nEff`, `s03s.b`, `s08.trS` are read only by the interface
  definitions and the PARITY S5 plots. Three mutated copies fail it (B1 is not vacuous): `ta.pivothigh` restored for
  pvH5 (2 checks), `regI` moved before `testS` in `stepE4` (1), a §13 read `int mutRead = sStr` (1).
- **B2 (card: pivot events and BOS / CHoCH by close equal the reference):** `ref_s5_structure.py`, exact on every bar,
  warm-up 0, 14 gated columns + fb / mss / eq decoded from the rc bits: MATCH on NQ 1h all bars (106,607 values in 17
  columns), ES 5m first 8,000 (136,000), ES 5m all 16,786 bars (285,362), BTC 1h first 8,000 (136,000). Tie cases
  counted (card): p = 3 right-side equal highs / lows 0 / 1 (NQ 1h), 185 / 178 (ES 5m), 504 / 468 (BTC 1h first
  8,000); a newest-wins rule would differ on 0 / 2, 362 / 362 and 980 / 950 p = 3 events, and on 2 / 0, 253 / 215 and
  683 / 633 p = 5 events.
- **B3 (card: the E7 reference):** `e7check` on NQ 1h and ES 5m: all 29 only_e7 / only_ref / mismatch counts are 0;
  the pivot events (p = 3: 1,158 / 3,205; p = 5: 728 / 2,024) and the I(3) events (457 / 1,199) equal E7's
  (`apex/validation/python/experiments/E7_structure_rules/`).
- **B4 (card "Fix in f_structure"):** the probe built from this file's own types, machines and `f_structure` matches
  `ref_s5_structure.py` (S(3) and I(3) on every bar) on all 12 `[1]`-shifted outputs: NQ 1h all bars (248 S(3)
  breaks, 457 I(3) breaks), ES 5m first 8,000 (219 / 580), BTC 1h first 8,000 (122 / 591).
- **B5 (M18):** A_c and n_eff equal the formula on the S4 row plots on every bar (1e-9 · max(1, |x|); largest
  difference 3.3e-11, the PineTS rounding above): Day priors on NQ 1h (2 rows: n_eff 1.6393 = 4 / 2.44, 5,945 bars),
  ES 5m (3 rows: 2.1531 = 9 / 4.18, 3,511 bars), BTC 1h (1.6393, 7,472 bars); Scalping on ES 5m first 4,000 (2 rows,
  the Scalping priors: 1.6000 = 4 / 2.5, 3,783 bars); Custom on ES 5m first 4,000 (3 rows, Day priors: 2.1531,
  3,279 bars).
- **B6:** "PARITY S2 DOL Price" = "DOL Price" on every bar (NQ / ES / BTC). DOL Price against S4 differs on 4 / 358 /
  585 bars, first at bars 949 / 51 / 64. The first p = 5 confirmation bar where leftmost wins and newest wins disagree
  (S4's `ta.pivothigh` under PineTS is newest-wins) is 948 / 50 / 20, so the differences start with the pivot rule
  change. Ledger hit rate S5 0.7685 / 0.6951 / 0.6348 (S4 0.7686 / 0.6976 / 0.6319).
- **B7:** 0 missing timeframes and 0 unknown tickers on all six runs.
- **B8 (PineTS, machine-dependent, not a TradingView figure; other agents' runs shared the machine):** NQ 1h
  3.60 ms/bar (S4 3.18), ES 5m 3.19 (2.49), BTC 1h 3.25 (2.82) in the recorded gate (the dry run: 3.93 / 3.24 /
  3.55). S5 costs 13-28 % more per bar than S4 on these runs (not profiled).
- **B9:** validator 0 errors, no new error or warning against S4.
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S5 gate · 2026-12-06T15:29:52Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006` (2793 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S4.pine` sha256 `ce19ba4a9a179b13c45ba46267ab036eb4e0fce2b1bc582f9414e0f8282a2a81`
- git HEAD `9abb152`; config line (gate_steps.conf): `S5|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4],PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S5 Ac [L4],PARITY S5 neff [L4]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `c564b145cb20b65ed70d3c90fc4b8b37914f70bdffe28857e0062e9aee4caca0`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L2182: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S4.pine`)
```
OK c117_L245
OK c118_L249
OK c119_L250
OK c120_L251
OK c121_L252
OK c122_L253
OK c123_L254
OK c124_L255
OK c125_L256
OK c126_L260
OK c127_L263
OK c128_L264
OK c129_L265
OK c130_L266
OK c131_L267
OK c132_L268
OK c133_L271
OK c134_L272
OK c135_L273
OK c136_L274
OK c137_L275
OK c138_L276
OK c139_L277
OK c140_L278
OK c141_L279
OK c142_L280
OK c143_L283
OK c144_L284
OK c145_L285
OK c146_L286
OK c147_L287
OK c148_L288
OK c175_L342
OK c176_L350
OK c251_L487
OK c252_L498
OK c253_L507
OK c254_L526
OK c255_L554
OK c256_L581
OK c257_L586
OK c299_L927
OK c300_L942
OK c301_L960
OK c302_L967
OK c303_L1035
OK c304_L1076
OK c379_L1375
OK c380_L1385
OK c381_L1386
OK c382_L1387
OK c383_L1388
OK c384_L1389
OK c385_L1390
OK c386_L1391
OK c387_L1392
OK c388_L1393
OK c389_L1394
OK c390_L1396
OK c391_L1397
OK c392_L1400
OK c393_L1401
OK c394_L1402
OK c395_L1403
OK c396_L1404
OK c397_L1405
OK c398_L1407
OK c399_L1413
OK c400_L1414
OK c401_L1415
OK c402_L1416
OK c403_L1417
OK c426_L1461
OK c427_L1465
OK c428_L1466
OK c429_L1467
OK c430_L1468
OK c431_L1469
OK c468_L1523
OK c469_L1545
OK c470_L1670
OK c471_L1696
OK c472_L1703
OK c504_L2041
OK c505_L2572
OK c506_L2573
OK c507_L2574
OK c508_L2575
OK c509_L2578
OK c535_L2753
OK c536_L2758
OK c547_L2772
OK c548_L2777
OK c549_L2778
OK c550_L2779
OK c551_L2780
OK c552_L2781
OK c553_L2782
OK c554_L2783
OK c555_L2784
OK c556_L2785
OK c557_L2786
OK c558_L2787
OK c559_L2788
OK c560_L2789
OK c561_L2790
OK c562_L2791
OK c563_L2792
OK c564_L2793
SUMMARY: 109 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S5) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S5 schedule)
  section markers: present | statements: 1972 | request.* calls: 8 (8 unique; 60 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT    9 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L304: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-TAG (REPORT): 9 finding(s), first 8 shown
  L1902: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L2599: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L2602: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L2604: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L2675: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L2694: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L2749: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L2753: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1307: expression f_ctxH(HTF_P, fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1308: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1309: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S5)
  section markers: present | logical lines: 1972 | functions/methods: 69 (6 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_sessTrack, f_changedT) | globals: 506
  diff-aware blocking: on, 610 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S4.pine
  plot counts: 36 of 64 (36 calls; 0 with a series colour) | transient parity plots: 29 of 31 :: PARITY S2 DOL Price, PARITY S4 PDH [L1], PARITY S4 PDL [L1], PARITY S4 PWH [L1], PARITY S4 PWL [L1], PARITY S4 new D [L1], PARITY S4 new W [L1], PARITY S4 new HTF [L1], PARITY S4 new STF [L1], PARITY S4 HTF row [L4], PARITY S4 STF row [L4], PARITY S4 EXE row [L4], PARITY S5 pvH3 [L3], PARITY S5 pvL3 [L3], PARITY S5 pvH5 [L3], PARITY S5 pvL5 [L3], PARITY S5 brkI3 [L3], PARITY S5 lvlI3 [L3], PARITY S5 brkS5 [L3], PARITY S5 lvlS5 [L3], PARITY S5 sStr [L4], PARITY S5 protH [L3], PARITY S5 protL [L3], PARITY S5 trState [L4], PARITY S5 rc [L3], PARITY S5 boxTop [L3], PARITY S5 boxBot [L3], PARITY S5 Ac [L4], PARITY S5 neff [L4]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1471 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1472 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1473 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1474 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1475 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1478 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1479 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1480 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L2606 alertcondition=1, L2607 alertcondition=1, L2608 alertcondition=1, L2749 plot=1, L2751 plot=1, L2752 plot=1, L2753 plot=1, L2758 plot=1, L2762 plot=1, L2763 plot=1, L2764 plot=1, L2765 plot=1, L2766 plot=1, L2767 plot=1, L2768 plot=1, L2769 plot=1, L2770 plot=1, L2771 plot=1, L2772 plot=1, L2777 plot=1, L2778 plot=1, L2779 plot=1, L2780 plot=1, L2781 plot=1, L2782 plot=1, L2783 plot=1, L2784 plot=1, L2785 plot=1, L2786 plot=1, L2787 plot=1, L2788 plot=1, L2789 plot=1, L2790 plot=1, L2791 plot=1, L2792 plot=1, L2793 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 23848 ms | 33 plots | 6736 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:881, PARITY S2 DOL Price:6256, PARITY S4 PDH [L1]:6267, PARITY S4 PDL [L1]:6267, PARITY S4 PWH [L1]:6267, PARITY S4 PWL [L1]:6267, PARITY S4 new D [L1]:6271, PARITY S4 new W [L1]:6271, PARITY S4 new HTF [L1]:6271, PARITY S4 new STF [L1]:6271, PARITY S4 HTF row [L4]:5945, PARITY S4 STF row [L4]:6221, PARITY S4 EXE row [L4]:0, PARITY S5 pvH3 [L3]:570, PARITY S5 pvL3 [L3]:588, PARITY S5 pvH5 [L3]:361, PARITY S5 pvL5 [L3]:367, PARITY S5 brkI3 [L3]:6271, PARITY S5 lvlI3 [L3]:456, PARITY S5 brkS5 [L3]:6271, PARITY S5 lvlS5 [L3]:195, PARITY S5 sStr [L4]:6271, PARITY S5 protH [L3]:2839, PARITY S5 protL [L3]:3392, PARITY S5 trState [L4]:5751, PARITY S5 rc [L3]:6271, PARITY S5 boxTop [L3]:4251, PARITY S5 boxBot [L3]:4251, PARITY S5 Ac [L4]:6221, PARITY S5 neff [L4]:6221
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 23848 ms = 3.80 ms/bar (machine-dependent, not a TradingView figure) | 33 plots | 6736 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 825/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/5758 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 515/5758 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 539/5758 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 334/5758 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 342/5758 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 412/5758 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 184/5758 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 2653/5758 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3105/5758 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 5751/5758 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S5 Ac [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 neff [L4]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 26564 ms | 33 plots | 7348 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7972, DOL Dist ATR [L2]:7972, Ledger hit rate [R]:7690, Swept DOL Price:843, PARITY S2 DOL Price:7972, PARITY S4 PDH [L1]:7927, PARITY S4 PDL [L1]:7927, PARITY S4 PWH [L1]:7099, PARITY S4 PWL [L1]:7099, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:3511, PARITY S4 STF row [L4]:7279, PARITY S4 EXE row [L4]:7783, PARITY S5 pvH3 [L3]:761, PARITY S5 pvL3 [L3]:750, PARITY S5 pvH5 [L3]:488, PARITY S5 pvL5 [L3]:467, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:579, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:152, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:4403, PARITY S5 protL [L3]:3580, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:5794, PARITY S5 boxBot [L3]:5794, PARITY S5 Ac [L4]:7783, PARITY S5 neff [L4]:7783
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 26564 ms = 3.32 ms/bar (machine-dependent, not a TradingView figure) | 33 plots | 7348 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7478/7487 bars after warm-up (99.88 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7478/7487 bars after warm-up (99.88 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 799/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7478/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7099/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 3511/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7279/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 712/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 704/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 461/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 436/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 544/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 140/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 4294/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3193/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S5 Ac [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 neff [L4]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 27249 ms | 33 plots | 6462 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7668, DOL Dist ATR [L2]:7668, Ledger hit rate [R]:7699, Swept DOL Price:529, PARITY S2 DOL Price:7668, PARITY S4 PDH [L1]:7976, PARITY S4 PDL [L1]:7976, PARITY S4 PWH [L1]:7976, PARITY S4 PWL [L1]:7976, PARITY S4 new D [L1]:8000, PARITY S4 new W [L1]:8000, PARITY S4 new HTF [L1]:8000, PARITY S4 new STF [L1]:8000, PARITY S4 HTF row [L4]:7472, PARITY S4 STF row [L4]:7908, PARITY S4 EXE row [L4]:0, PARITY S5 pvH3 [L3]:680, PARITY S5 pvL3 [L3]:714, PARITY S5 pvH5 [L3]:469, PARITY S5 pvL5 [L3]:477, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:591, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:93, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:6506, PARITY S5 protL [L3]:1472, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:6725, PARITY S5 boxBot [L3]:6725, PARITY S5 Ac [L4]:7908, PARITY S5 neff [L4]:7908
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 27249 ms = 3.41 ms/bar (machine-dependent, not a TradingView figure) | 33 plots | 6462 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7306/7487 bars after warm-up (97.58 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7306/7487 bars after warm-up (97.58 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 516/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7306/7487 after warm-up
  info  plot "PARITY S4 PDH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PDL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWH [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 PWL [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new D [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new W [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new HTF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 new STF [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 HTF row [L4]" (not core): non-na 7472/7487 after warm-up
  info  plot "PARITY S4 STF row [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S4 EXE row [L4]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 654/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 692/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 446/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 460/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 563/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 74/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 6244/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 1243/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S5 Ac [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 neff [L4]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4],PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S5 Ac [L4],PARITY S5 neff [L4]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 21152 ms, 33 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S4 PDH [L1]: 0/5771 | PARITY S4 PDL [L1]: 0/5771 | PARITY S4 PWH [L1]: 0/5771 | PARITY S4 PWL [L1]: 0/5771 | PARITY S4 new D [L1]: 0/5771 | PARITY S4 new W [L1]: 0/5771 | PARITY S4 new HTF [L1]: 0/5771 | PARITY S4 new STF [L1]: 0/5771 | PARITY S4 HTF row [L4]: 0/5771 | PARITY S4 STF row [L4]: 0/5771 | PARITY S4 EXE row [L4]: 0/5771 | PARITY S5 pvH3 [L3]: 0/5771 | PARITY S5 pvL3 [L3]: 0/5771 | PARITY S5 pvH5 [L3]: 0/5771 | PARITY S5 pvL5 [L3]: 0/5771 | PARITY S5 brkI3 [L3]: 0/5771 | PARITY S5 lvlI3 [L3]: 0/5771 | PARITY S5 brkS5 [L3]: 0/5771 | PARITY S5 lvlS5 [L3]: 0/5771 | PARITY S5 sStr [L4]: 0/5771 | PARITY S5 protH [L3]: 0/5771 | PARITY S5 protL [L3]: 0/5771 | PARITY S5 trState [L4]: 0/5771 | PARITY S5 rc [L3]: 0/5771 | PARITY S5 boxTop [L3]: 0/5771 | PARITY S5 boxBot [L3]: 0/5771 | PARITY S5 Ac [L4]: 0/5771 | PARITY S5 neff [L4]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S4 PDH [L1]: 0/5861 | PARITY S4 PDL [L1]: 0/5861 | PARITY S4 PWH [L1]: 0/5861 | PARITY S4 PWL [L1]: 0/5861 | PARITY S4 new D [L1]: 0/5861 | PARITY S4 new W [L1]: 0/5861 | PARITY S4 new HTF [L1]: 0/5861 | PARITY S4 new STF [L1]: 0/5861 | PARITY S4 HTF row [L4]: 0/5861 | PARITY S4 STF row [L4]: 0/5861 | PARITY S4 EXE row [L4]: 0/5861 | PARITY S5 pvH3 [L3]: 0/5861 | PARITY S5 pvL3 [L3]: 0/5861 | PARITY S5 pvH5 [L3]: 0/5861 | PARITY S5 pvL5 [L3]: 0/5861 | PARITY S5 brkI3 [L3]: 0/5861 | PARITY S5 lvlI3 [L3]: 0/5861 | PARITY S5 brkS5 [L3]: 0/5861 | PARITY S5 lvlS5 [L3]: 0/5861 | PARITY S5 sStr [L4]: 0/5861 | PARITY S5 protH [L3]: 0/5861 | PARITY S5 protL [L3]: 0/5861 | PARITY S5 trState [L4]: 0/5861 | PARITY S5 rc [L3]: 0/5861 | PARITY S5 boxTop [L3]: 0/5861 | PARITY S5 boxBot [L3]: 0/5861 | PARITY S5 Ac [L4]: 0/5861 | PARITY S5 neff [L4]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S4 PDH [L1]: 0/5938 | PARITY S4 PDL [L1]: 0/5938 | PARITY S4 PWH [L1]: 0/5938 | PARITY S4 PWL [L1]: 0/5938 | PARITY S4 new D [L1]: 0/5938 | PARITY S4 new W [L1]: 0/5938 | PARITY S4 new HTF [L1]: 0/5938 | PARITY S4 new STF [L1]: 0/5938 | PARITY S4 HTF row [L4]: 0/5938 | PARITY S4 STF row [L4]: 0/5938 | PARITY S4 EXE row [L4]: 0/5938 | PARITY S5 pvH3 [L3]: 0/5938 | PARITY S5 pvL3 [L3]: 0/5938 | PARITY S5 pvH5 [L3]: 0/5938 | PARITY S5 pvL5 [L3]: 0/5938 | PARITY S5 brkI3 [L3]: 0/5938 | PARITY S5 lvlI3 [L3]: 0/5938 | PARITY S5 brkS5 [L3]: 0/5938 | PARITY S5 lvlS5 [L3]: 0/5938 | PARITY S5 sStr [L4]: 0/5938 | PARITY S5 protH [L3]: 0/5938 | PARITY S5 protL [L3]: 0/5938 | PARITY S5 trState [L4]: 0/5938 | PARITY S5 rc [L3]: 0/5938 | PARITY S5 boxTop [L3]: 0/5938 | PARITY S5 boxBot [L3]: 0/5938 | PARITY S5 Ac [L4]: 0/5938 | PARITY S5 neff [L4]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S4 PDH [L1]: 0/6028 | PARITY S4 PDL [L1]: 0/6028 | PARITY S4 PWH [L1]: 0/6028 | PARITY S4 PWL [L1]: 0/6028 | PARITY S4 new D [L1]: 0/6028 | PARITY S4 new W [L1]: 0/6028 | PARITY S4 new HTF [L1]: 0/6028 | PARITY S4 new STF [L1]: 0/6028 | PARITY S4 HTF row [L4]: 0/6028 | PARITY S4 STF row [L4]: 0/6028 | PARITY S4 EXE row [L4]: 0/6028 | PARITY S5 pvH3 [L3]: 0/6028 | PARITY S5 pvL3 [L3]: 0/6028 | PARITY S5 pvH5 [L3]: 0/6028 | PARITY S5 pvL5 [L3]: 0/6028 | PARITY S5 brkI3 [L3]: 0/6028 | PARITY S5 lvlI3 [L3]: 0/6028 | PARITY S5 brkS5 [L3]: 0/6028 | PARITY S5 lvlS5 [L3]: 0/6028 | PARITY S5 sStr [L4]: 0/6028 | PARITY S5 protH [L3]: 0/6028 | PARITY S5 protL [L3]: 0/6028 | PARITY S5 trState [L4]: 0/6028 | PARITY S5 rc [L3]: 0/6028 | PARITY S5 boxTop [L3]: 0/6028 | PARITY S5 boxBot [L3]: 0/6028 | PARITY S5 Ac [L4]: 0/6028 | PARITY S5 neff [L4]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S4 PDH [L1]: 0/6104 | PARITY S4 PDL [L1]: 0/6104 | PARITY S4 PWH [L1]: 0/6104 | PARITY S4 PWL [L1]: 0/6104 | PARITY S4 new D [L1]: 0/6104 | PARITY S4 new W [L1]: 0/6104 | PARITY S4 new HTF [L1]: 0/6104 | PARITY S4 new STF [L1]: 0/6104 | PARITY S4 HTF row [L4]: 0/6104 | PARITY S4 STF row [L4]: 0/6104 | PARITY S4 EXE row [L4]: 0/6104 | PARITY S5 pvH3 [L3]: 0/6104 | PARITY S5 pvL3 [L3]: 0/6104 | PARITY S5 pvH5 [L3]: 0/6104 | PARITY S5 pvL5 [L3]: 0/6104 | PARITY S5 brkI3 [L3]: 0/6104 | PARITY S5 lvlI3 [L3]: 0/6104 | PARITY S5 brkS5 [L3]: 0/6104 | PARITY S5 lvlS5 [L3]: 0/6104 | PARITY S5 sStr [L4]: 0/6104 | PARITY S5 protH [L3]: 0/6104 | PARITY S5 protL [L3]: 0/6104 | PARITY S5 trState [L4]: 0/6104 | PARITY S5 rc [L3]: 0/6104 | PARITY S5 boxTop [L3]: 0/6104 | PARITY S5 boxBot [L3]: 0/6104 | PARITY S5 Ac [L4]: 0/6104 | PARITY S5 neff [L4]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S4 PDH [L1]: 0/6195 | PARITY S4 PDL [L1]: 0/6195 | PARITY S4 PWH [L1]: 0/6195 | PARITY S4 PWL [L1]: 0/6195 | PARITY S4 new D [L1]: 0/6195 | PARITY S4 new W [L1]: 0/6195 | PARITY S4 new HTF [L1]: 0/6195 | PARITY S4 new STF [L1]: 0/6195 | PARITY S4 HTF row [L4]: 0/6195 | PARITY S4 STF row [L4]: 0/6195 | PARITY S4 EXE row [L4]: 0/6195 | PARITY S5 pvH3 [L3]: 0/6195 | PARITY S5 pvL3 [L3]: 0/6195 | PARITY S5 pvH5 [L3]: 0/6195 | PARITY S5 pvL5 [L3]: 0/6195 | PARITY S5 brkI3 [L3]: 0/6195 | PARITY S5 lvlI3 [L3]: 0/6195 | PARITY S5 brkS5 [L3]: 0/6195 | PARITY S5 lvlS5 [L3]: 0/6195 | PARITY S5 sStr [L4]: 0/6195 | PARITY S5 protH [L3]: 0/6195 | PARITY S5 protL [L3]: 0/6195 | PARITY S5 trState [L4]: 0/6195 | PARITY S5 rc [L3]: 0/6195 | PARITY S5 boxTop [L3]: 0/6195 | PARITY S5 boxBot [L3]: 0/6195 | PARITY S5 Ac [L4]: 0/6195 | PARITY S5 neff [L4]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S5_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, signals: DOL Price,PARITY S4 PDH [L1],PARITY S4 PDL [L1],PARITY S4 PWH [L1],PARITY S4 PWL [L1],PARITY S4 new D [L1],PARITY S4 new W [L1],PARITY S4 new HTF [L1],PARITY S4 new STF [L1],PARITY S4 HTF row [L4],PARITY S4 STF row [L4],PARITY S4 EXE row [L4],PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S5 Ac [L4],PARITY S5 neff [L4]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 4615 ms, 33 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S4 PDH [L1]: 0/587 | PARITY S4 PDL [L1]: 0/587 | PARITY S4 PWH [L1]: 0/587 | PARITY S4 PWL [L1]: 0/587 | PARITY S4 new D [L1]: 0/587 | PARITY S4 new W [L1]: 0/587 | PARITY S4 new HTF [L1]: 0/587 | PARITY S4 new STF [L1]: 0/587 | PARITY S4 HTF row [L4]: 0/587 | PARITY S4 STF row [L4]: 0/587 | PARITY S4 EXE row [L4]: 0/587 | PARITY S5 pvH3 [L3]: 0/587 | PARITY S5 pvL3 [L3]: 0/587 | PARITY S5 pvH5 [L3]: 0/587 | PARITY S5 pvL5 [L3]: 0/587 | PARITY S5 brkI3 [L3]: 0/587 | PARITY S5 lvlI3 [L3]: 0/587 | PARITY S5 brkS5 [L3]: 0/587 | PARITY S5 lvlS5 [L3]: 0/587 | PARITY S5 sStr [L4]: 0/587 | PARITY S5 protH [L3]: 0/587 | PARITY S5 protL [L3]: 0/587 | PARITY S5 trState [L4]: 0/587 | PARITY S5 rc [L3]: 0/587 | PARITY S5 boxTop [L3]: 0/587 | PARITY S5 boxBot [L3]: 0/587 | PARITY S5 Ac [L4]: 0/587 | PARITY S5 neff [L4]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S4 PDH [L1]: 0/677 | PARITY S4 PDL [L1]: 0/677 | PARITY S4 PWH [L1]: 0/677 | PARITY S4 PWL [L1]: 0/677 | PARITY S4 new D [L1]: 0/677 | PARITY S4 new W [L1]: 0/677 | PARITY S4 new HTF [L1]: 0/677 | PARITY S4 new STF [L1]: 0/677 | PARITY S4 HTF row [L4]: 0/677 | PARITY S4 STF row [L4]: 0/677 | PARITY S4 EXE row [L4]: 0/677 | PARITY S5 pvH3 [L3]: 0/677 | PARITY S5 pvL3 [L3]: 0/677 | PARITY S5 pvH5 [L3]: 0/677 | PARITY S5 pvL5 [L3]: 0/677 | PARITY S5 brkI3 [L3]: 0/677 | PARITY S5 lvlI3 [L3]: 0/677 | PARITY S5 brkS5 [L3]: 0/677 | PARITY S5 lvlS5 [L3]: 0/677 | PARITY S5 sStr [L4]: 0/677 | PARITY S5 protH [L3]: 0/677 | PARITY S5 protL [L3]: 0/677 | PARITY S5 trState [L4]: 0/677 | PARITY S5 rc [L3]: 0/677 | PARITY S5 boxTop [L3]: 0/677 | PARITY S5 boxBot [L3]: 0/677 | PARITY S5 Ac [L4]: 0/677 | PARITY S5 neff [L4]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S4 PDH [L1]: 0/754 | PARITY S4 PDL [L1]: 0/754 | PARITY S4 PWH [L1]: 0/754 | PARITY S4 PWL [L1]: 0/754 | PARITY S4 new D [L1]: 0/754 | PARITY S4 new W [L1]: 0/754 | PARITY S4 new HTF [L1]: 0/754 | PARITY S4 new STF [L1]: 0/754 | PARITY S4 HTF row [L4]: 0/754 | PARITY S4 STF row [L4]: 0/754 | PARITY S4 EXE row [L4]: 0/754 | PARITY S5 pvH3 [L3]: 0/754 | PARITY S5 pvL3 [L3]: 0/754 | PARITY S5 pvH5 [L3]: 0/754 | PARITY S5 pvL5 [L3]: 0/754 | PARITY S5 brkI3 [L3]: 0/754 | PARITY S5 lvlI3 [L3]: 0/754 | PARITY S5 brkS5 [L3]: 0/754 | PARITY S5 lvlS5 [L3]: 0/754 | PARITY S5 sStr [L4]: 0/754 | PARITY S5 protH [L3]: 0/754 | PARITY S5 protL [L3]: 0/754 | PARITY S5 trState [L4]: 0/754 | PARITY S5 rc [L3]: 0/754 | PARITY S5 boxTop [L3]: 0/754 | PARITY S5 boxBot [L3]: 0/754 | PARITY S5 Ac [L4]: 0/754 | PARITY S5 neff [L4]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S4 PDH [L1]: 0/844 | PARITY S4 PDL [L1]: 0/844 | PARITY S4 PWH [L1]: 0/844 | PARITY S4 PWL [L1]: 0/844 | PARITY S4 new D [L1]: 0/844 | PARITY S4 new W [L1]: 0/844 | PARITY S4 new HTF [L1]: 0/844 | PARITY S4 new STF [L1]: 0/844 | PARITY S4 HTF row [L4]: 0/844 | PARITY S4 STF row [L4]: 0/844 | PARITY S4 EXE row [L4]: 0/844 | PARITY S5 pvH3 [L3]: 0/844 | PARITY S5 pvL3 [L3]: 0/844 | PARITY S5 pvH5 [L3]: 0/844 | PARITY S5 pvL5 [L3]: 0/844 | PARITY S5 brkI3 [L3]: 0/844 | PARITY S5 lvlI3 [L3]: 0/844 | PARITY S5 brkS5 [L3]: 0/844 | PARITY S5 lvlS5 [L3]: 0/844 | PARITY S5 sStr [L4]: 0/844 | PARITY S5 protH [L3]: 0/844 | PARITY S5 protL [L3]: 0/844 | PARITY S5 trState [L4]: 0/844 | PARITY S5 rc [L3]: 0/844 | PARITY S5 boxTop [L3]: 0/844 | PARITY S5 boxBot [L3]: 0/844 | PARITY S5 Ac [L4]: 0/844 | PARITY S5 neff [L4]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S4 PDH [L1]: 0/920 | PARITY S4 PDL [L1]: 0/920 | PARITY S4 PWH [L1]: 0/920 | PARITY S4 PWL [L1]: 0/920 | PARITY S4 new D [L1]: 0/920 | PARITY S4 new W [L1]: 0/920 | PARITY S4 new HTF [L1]: 0/920 | PARITY S4 new STF [L1]: 0/920 | PARITY S4 HTF row [L4]: 0/920 | PARITY S4 STF row [L4]: 0/920 | PARITY S4 EXE row [L4]: 0/920 | PARITY S5 pvH3 [L3]: 0/920 | PARITY S5 pvL3 [L3]: 0/920 | PARITY S5 pvH5 [L3]: 0/920 | PARITY S5 pvL5 [L3]: 0/920 | PARITY S5 brkI3 [L3]: 0/920 | PARITY S5 lvlI3 [L3]: 0/920 | PARITY S5 brkS5 [L3]: 0/920 | PARITY S5 lvlS5 [L3]: 0/920 | PARITY S5 sStr [L4]: 0/920 | PARITY S5 protH [L3]: 0/920 | PARITY S5 protL [L3]: 0/920 | PARITY S5 trState [L4]: 0/920 | PARITY S5 rc [L3]: 0/920 | PARITY S5 boxTop [L3]: 0/920 | PARITY S5 boxBot [L3]: 0/920 | PARITY S5 Ac [L4]: 0/920 | PARITY S5 neff [L4]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S4 PDH [L1]: 0/1011 | PARITY S4 PDL [L1]: 0/1011 | PARITY S4 PWH [L1]: 0/1011 | PARITY S4 PWL [L1]: 0/1011 | PARITY S4 new D [L1]: 0/1011 | PARITY S4 new W [L1]: 0/1011 | PARITY S4 new HTF [L1]: 0/1011 | PARITY S4 new STF [L1]: 0/1011 | PARITY S4 HTF row [L4]: 0/1011 | PARITY S4 STF row [L4]: 0/1011 | PARITY S4 EXE row [L4]: 0/1011 | PARITY S5 pvH3 [L3]: 0/1011 | PARITY S5 pvL3 [L3]: 0/1011 | PARITY S5 pvH5 [L3]: 0/1011 | PARITY S5 pvL5 [L3]: 0/1011 | PARITY S5 brkI3 [L3]: 0/1011 | PARITY S5 lvlI3 [L3]: 0/1011 | PARITY S5 brkS5 [L3]: 0/1011 | PARITY S5 lvlS5 [L3]: 0/1011 | PARITY S5 sStr [L4]: 0/1011 | PARITY S5 protH [L3]: 0/1011 | PARITY S5 protL [L3]: 0/1011 | PARITY S5 trState [L4]: 0/1011 | PARITY S5 rc [L3]: 0/1011 | PARITY S5 boxTop [L3]: 0/1011 | PARITY S5 boxBot [L3]: 0/1011 | PARITY S5 Ac [L4]: 0/1011 | PARITY S5 neff [L4]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S5_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S5.sh`, sha256 `3b63bb781f82238bca8cc0da498bc1d04d9b564c38cac408959fa8e02e528b58`)
```
B1 · S5 static checks (comments stripped, strings masked; ARCH §4.1, §4.2, §17.4; ref_s5_structure.md §2.5)
  5 S4 identifiers gone; F-08 pivots at p = 3 / 5 (§10) and in f_structure; 22 constants; 34 interfaces; readers: sStr 4 (1 plot), trState 2 (1 plot), f_Ac 2 (1 plot), s18.ac 1 (0 plot), s18.nEff 1 (1 plot), s03s.b 1 (0 plot), s08.trS 1 (0 plot)
B1: PASS
Runs (S5 = apex/APEX_ULTIMATE.pine sha256 8150d5d2ede57aae…)
  built apex/APEX_TESTS/phase5/out/S5_fstruct_probe.pine: 7 blocks, 218 lines
  reuse apex/APEX_TESTS/phase5/out/S5_NQ60.json (script 8150d5d2ede5…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S5_BTC60.json (script 8150d5d2ede5…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S5_ES5.json (script 8150d5d2ede5…, data f3d575147e4e…)
  run   apex/APEX_TESTS/phase5/out/S5_ES5_full.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES
  reuse apex/APEX_TESTS/phase5/out/S5_fs_NQ60.json (script 558780772032…, data d32fe8a350e7…)
  run   apex/APEX_TESTS/phase5/out/S5_sty_scalp_ES5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --inputs {"Trading Style":"Scalping"}
  reuse apex/APEX_TESTS/phase5/out/S5_fs_ES5.json (script 558780772032…, data f3d575147e4e…)
  run   apex/APEX_TESTS/phase5/out/S5_sty_custom_ES5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000 --inputs {"Trading Style":"Custom"}
  reuse apex/APEX_TESTS/phase5/out/S5_fs_BTC60.json (script 558780772032…, data 3167d04c12a7…)
References (ref_s5_structure.py sha256 f05002c586c9ca8f…)
  reuse ref_s5_structure_NQ_1h
  reuse ref_s5_structure_ES_5m_b8000
  reuse ref_s5_structure_ES_5m
  reuse ref_s5_structure_BTC_1h_b8000
  reuse ref_s5_structure_NQ_1h_sw3all
  reuse ref_s5_structure_ES_5m_b8000_sw3all
  reuse ref_s5_structure_BTC_1h_b8000_sw3all
B2 · parity with ref_s5_structure.py (12 gated columns + box edges + fb / mss / eq: exact on every bar, warm-up 0)
  [S5_NQ60 vs ref_s5_structure_NQ_1h] exit 0: VERDICT: MATCH (106607 values in 17 columns)
  [S5_ES5 vs ref_s5_structure_ES_5m_b8000] exit 0: VERDICT: MATCH (136000 values in 17 columns)
  [S5_ES5_full vs ref_s5_structure_ES_5m] exit 0: VERDICT: MATCH (285362 values in 17 columns)
  [S5_BTC60 vs ref_s5_structure_BTC_1h_b8000] exit 0: VERDICT: MATCH (136000 values in 17 columns)
  ties [NQ_1h]: p3 570+588 events, right-side ties 0/1, newest-wins would differ 0/2; p5 361+367 events, right-side ties 0/0, newest-wins would differ 2/0
  ties [ES_5m_b8000]: p3 761+750 events, right-side ties 105/95, newest-wins would differ 199/197; p5 488+467 events, right-side ties 73/55, newest-wins would differ 133/122
  ties [ES_5m]: p3 1624+1581 events, right-side ties 185/178, newest-wins would differ 362/362; p5 1022+1002 events, right-side ties 132/100, newest-wins would differ 253/215
  ties [BTC_1h_b8000]: p3 680+714 events, right-side ties 504/468, newest-wins would differ 980/950; p5 469+477 events, right-side ties 355/305, newest-wins would differ 683/633
B2: PASS
B3 · the reference against E7 (e7check, engine all, raw compare; NQ 1h and ES 5m)
  [NQ_1h] 29 only/mismatch counts are 0; pivots p3 1158 / p5 728 events = E7; I(3) 457 events = E7
  [ES_5m] 29 only/mismatch counts are 0; pivots p3 3205 / p5 2024 events = E7; I(3) 1199 events = E7
B3: PASS
B4 · f_structure at p = 3 (probes/s5_fstruct.py: the file's own types, machines and f_structure on the chart TF)
  [NQ60]
    S(3) breaks 248, I(3) breaks 457, bars in state +1 / -1 / 0: 3251 / 3008 / 12
    f_structure probe: MATCH
  [ES5]
    S(3) breaks 219, I(3) breaks 580, bars in state +1 / -1 / 0: 3323 / 4666 / 11
    f_structure probe: MATCH
  [BTC60]
    S(3) breaks 122, I(3) breaks 591, bars in state +1 / -1 / 0: 1741 / 6237 / 22
    f_structure probe: MATCH
B4: PASS
B5 · M18 A_c and n_eff against the S4 row plots (engine bars = the reference dataOK; held otherwise; 1e-9 · max(1, |x|))
  [S5_NQ60] day priors: A_c 0 mismatches, n_eff 0, max |diff| 0.0e+0; n_eff values {"1.0000":276,"1.6393":5945}; expected 2-row value 1.6393 on 5945 bars
  [S5_ES5] day priors: A_c 0 mismatches, n_eff 0, max |diff| 3.3e-11; n_eff values {"1.0000":504,"1.5267":3768,"2.1531":3511}; expected 3-row value 2.1531 on 3511 bars
  [S5_BTC60] day priors: A_c 0 mismatches, n_eff 0, max |diff| 0.0e+0; n_eff values {"1.0000":436,"1.6393":7472}; expected 2-row value 1.6393 on 7472 bars
  [S5_sty_scalp_ES5] scalp priors: A_c 0 mismatches, n_eff 0, max |diff| 0.0e+0; n_eff values {"1.0000":144,"1.6000":3783}; expected 2-row value 1.6000 on 3783 bars
  [S5_sty_custom_ES5] day priors: A_c 0 mismatches, n_eff 0, max |diff| 3.3e-11; n_eff values {"1.0000":144,"1.5267":504,"2.1531":3279}; expected 3-row value 2.1531 on 3279 bars
B5: PASS
B6 · regression: PARITY S2 DOL Price = DOL Price on S5 (gated); DOL Price against S4 (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S4 4 bars differ (first 949); ledger hit rate S5 0.7684587813620072, S4 0.7686246418338109
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S4 358 bars differ (first 51); ledger hit rate S5 0.6951219512195121, S4 0.6976411722659042
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S4 585 bars differ (first 64); ledger hit rate S5 0.6347626339969372, S4 0.6319018404907976
B6: PASS
B7 · provider bookkeeping: missing timeframes and unknown tickers (0 required)
  [S5_NQ60] missing_timeframes [], unknown_tickers []
  [S5_ES5] missing_timeframes [], unknown_tickers []
  [S5_ES5_full] missing_timeframes [], unknown_tickers []
  [S5_BTC60] missing_timeframes [], unknown_tickers []
  [S5_sty_scalp_ES5] missing_timeframes [], unknown_tickers []
  [S5_sty_custom_ES5] missing_timeframes [], unknown_tickers []
B7: PASS
B8 · PineTS ms/bar, S5 against S4 (reported, not gated)
  [NQ60] S5 3.80 ms/bar (6271 bars, 23848 ms); S4 3.18 ms/bar (6271 bars, 19963 ms)
  [ES5] S5 3.32 ms/bar (8000 bars, 26564 ms); S4 2.49 ms/bar (8000 bars, 19952 ms)
  [BTC60] S5 3.41 ms/bar (8000 bars, 27249 ms); S4 2.82 ms/bar (8000 bars, 22569 ms)
B8: REPORTED
B9 · validator: 0 errors and no new error or warning against S4
  S4: 0 errors, 1 warnings; lints 0/0/7
  S5: 0 errors, 1 warnings; lints 0/0/7
B9: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S5.pine` sha256 `8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S5 GATE: PASS**

## S5 independent review · 2026-12-06

**Scope.** I reviewed the S5 diff from `snapshots/S4.pine` to writer commit `ce5deee` (file sha256 `25c3e724…`, +610 / −121
lines) against these sources:
- the S5 card;
- ARCH §3.1 rows 03/08/18, §4.1, §4.2 (E4, E8, E11), §6.4, §7.1-7.3, §13.6, §16.2, §16.4, §17.2 and §17.4;
- MATH F-08, F-09, F-18, F-21 and F-27;
- FEATURE_REGISTRY STR-01-STR-07 and TRD-01;
- atlas 04 (the corrected machine: defects A and B, `hValid`, dealing range), E7 S10 and E11 §5.4;
- the independent reference card `ref/ref_s5_structure.md` (written before the step from the specs, not from the `.pine`).

I checked these signatures and rules in the docs mirror:
- `ta.highest` / `ta.lowest` (series length);
- `ta.percentrank` (previous values, na rule);
- `math.sum`, `array.remove`, `array.shift`;
- descending `for` loops (`from > to` counts down, loops.md);
- int division (operators.md: `5/2 = 2.5` in v6).

**Gate before any change.** I ran a dry run (`step_gate.sh 5 --no-record`, 15:22-15:29 UTC, sha256 `25c3e724…`).
G1-G5 and B1-B9 passed, which matches the writer's report:
- B2 MATCH on NQ 1h (all bars), ES 5m (first 8,000 and all bars) and BTC 1h (first 8,000);
- B3 e7check all 0;
- B4 all 12 f_structure outputs MATCH;
- B5 PASS.

### Findings fixed (comment-only; no plotted value changes)
- **R-S5-1 · Interface rule for the reason-code bits was wrong in Pine v6.**
  - The §01 comment told consumers that "bit b is set in rc when (rc / b) % 2 == 1".
  - In v6, `/` on two ints keeps the fraction (operators.md). For rc = 5, b = 4 this gives 1.25 % 2 = 1.25, so a set bit
    reads as unset whenever a lower bit is also set.
  - The bits get their first Pine reader in S14 (reason codes) and S17 (visuals). The comment now reads
    `int(rc / b) % 2 == 1`.
- **R-S5-2 · Wrong step reference in the interface comment.** The §13 comment named "the Classic table (S16)".
  S16 is Alerts; the Classic table is S18 (BUILD_PLAN; the writer's own "Left for later" list says S18). Corrected.

**Effect of the fixes.** Every plot of the four PineTS runs is identical before and after them: 0 of 1,288,881
values differ across NQ 1h, ES 5m (first 8,000), BTC 1h (first 8,000) and ES 5m (all bars). The runs were compared by
an exact per-plot comparison of the dry-run outputs against the recorded runs.

### Checked and left unchanged
- **F-08 pivots.**
  - `high[p] > ta.highest(high, p)[p + 1] and high[p] >= ta.highest(high, p)` is strict on the left and non-strict on
    the right, so the leftmost of equal highs wins (mirrored for lows).
  - The pivots are computed at global scope, unconditionally, and stamped at i + p.
  - `PivEv{price, formT = time[p], confT = time, p}`.
  - `ta.pivothigh` and `ta.pivotlow` are gone. B3 shows the events equal E7's.
- **S(p) machine against atlas 04.**
  - R^H in state 0 is the latest swing high. In state +1 it is the running best of the swing highs whose pivot bar is
    at or after `tb` (strict >, so the earliest wins on equal prices). It is na until such a high confirms.
  - FIX rule: P_L = min low over [bar(R^H), t], from running extremes seeded with the pivot bar .. confirmation bar.
  - W_H = max high over the same span. CHoCH via P_H gives P_L = W_L and W_H = high. A bar that breaks both ways is
    skipped.
  - I checked that one candidate per side is exact: candidates are only added between breaks, so the best one is
    replaced only by a strictly higher one.
  - "Prev" visibility: test first, then register. A pivot confirmed on a break bar has its pivot bar < tb, so it is
    correctly not a candidate.
- **f_structure.**
  - It runs the same machines at `HTF_P` = 3.
  - Each object field is copied to a local before `[1]`, and all 12 outputs keep the `[1]` shift.
  - `hValid` keeps the overhaul's trade-through rule (`hiS <= pivH`, DOL_V2_MIGRATION M092 "keep … (L830, strict)").
  - The dealing range is [P_L, W_H] / [W_L, P_H] (atlas 04 ICTS-4). Its consumers are the v2 `f_invalidation` fallback
    (S13 replaces it) and the never-read registry prominence.
  - Every `ta.*` and `[]` call is unconditional at the top of the function, which is called only from the three §08
    requests (8 calls and 60 elements, unchanged).
- **M03 reason codes.**
  - Failed break: (t_b, t_b + 5], a strict re-close. The pending list is bounded at 6 entries.
  - MSS: [s, s + 8], s included, fires once and re-arms on a new raid. This is the E7 S10 rule as the reference card
    resolves it.
  - EQ within 0.10·ATR14.
  - NR7 box per STR-07.
- **M08.**
  - The F-21 thresholds use strict ties.
  - Dwell uses F-18's counter semantics (a minimum completed run of D + 1 bars).
  - The `na(er20[500])` mask keeps the documented na rule up to bar 520. Its offset of 500 is at the history limit.
- **M18.**
  - A_c = Σ q s / Σ q toward the buy side; `f_Ac(side)` applies s; na when Σ q = 0.
  - n_eff = (Σq)² / (Σq + 2 Σ_{j<k} q_j q_k ρ_jk). This is exact because q is binary.
  - The ρ values match E11 §5.4 lines 181/185 (top-mid, mid-chart, top-chart) and F-27's EX-23 (9 / 4.18 and 9 / 4.38).
- **Pine-reality checks.**
  - No global is reassigned inside a function or method (methods write fields only).
  - No history read in `stepE4` / `stepE8` / `stepE11`.
  - No new local shadows a global.
  - Declaration order is valid: `s18` is declared in §11 before `f_Ac` in §12, and the interfaces are declared after
    the engine.
  - Plots: 36 of 64, 29 of 31 transient.
  - `cond ? na : PivEv.new(…)` relies on `na` taking the other branch's type, as in the docs' `cond ? na : color.new(…)`.
    This is NOT RUN on TradingView.
- **Repaint.**
  - Every M03/M08/M18 state is written only in the confirmed-bar engine.
  - The event plots are gated by `e4Ran` and the pivot plots by `barstate.isconfirmed`.
  - `lastNR` is a global `var` and is rolled back on realtime ticks.
  - G5 is IDENTICAL on all 29 signal plots.
- **Honesty.**
  - The plot tags follow F-08, F-09, F-21 and F-27 (events and pivots [L3]; sStr, trState, A_c and n_eff [L4]).
  - There is no new "%" and no L5 wording.
  - The only readers of sStr, trState and A_c are the interface definitions and the PARITY plots (B1).

### Writer deviations reviewed
- **D1 (ρ priors keyed by rung, not by style).** Accepted as recorded.
  - The two keyings differ only for a Scalping style that auto-fit moved up the ladder.
  - Example: Scalping on a 1h chart reads D / 4H / 1H rows. E11 §5.4 measured the Day priors on exactly those rows
    and the Scalping priors on 1H / 15m / 5m.
  - ARCH §17.2 did not consider auto-fit here. Keying literally by style would apply the 1H / 15m / 5m correlations to
    D / 4H rows.
  - The value is a readout with λ = 0. The architect should confirm this as an ARCH §17.2 erratum (owner: S14 /
    S18 writer when n_eff is first displayed).
- **D2-D4 and the 12 retired transient plots.** Accepted as recorded. behavioural/S3.sh and S4.sh no longer run
  against the S5 file, and their recorded gates stand.

### Residual (not fixed; owner in brackets)
- **MSS raid-pool scans are O(pool) per side on every engine bar.** This work is not in the ARCH §16.4 table.
  - The pool is ≤ 58 on NQ / ES and 557 on BTC 1h's full history.
  - When the engine runs on every bar, the unswept lows are non-decreasing from oldest to newest (the highs are
    non-increasing). A scan from the tail could therefore stop at the first unswept entry.
  - That invariant fails after engine-skipped bars (`dataOK` false mid-series), so the exact full scan is kept for
    reference parity.
  - [S20 / P6-R1 Profiler]: add an M03 row to §16.4. Apply the early exit if the total-time limit binds.
- [S20] The PineTS ms/bar rose 13-28 % over S4 (B8: 3.80 / 3.32 / 3.41 in this run). This is not profiled.

### Gate after the fixes
- **Recorded entry:** 2026-12-06T15:29:52Z above. The file and the snapshot both have sha256 `8150d5d2…`.
- **G1-G5 and B1-B9:** PASS.
- **G4:** DOL Price is non-na on 100.00 / 99.88 / 97.58 % of bars (NQ / ES / BTC).
- **G5:** IDENTICAL at 6 cuts on NQ 1h and GC 1h; the self-test is 12/12 on both.
- **B2:** MATCH on all four runs.
- **Session-sync commit `9d2e60e`** (15:31 UTC, not a review commit) swept the two-line `.pine` comment edit in before
  this review commit. The review commit carries this entry and `snapshots/S5.pine`. The `.pine` content equals the
  snapshot.

`indicators/dol_engine.pine` was not edited. NOT RUN: TradingView compile, Bar Replay, realtime alerts, Profiler.

### NOTE (orchestrator, 2026-12-06 15:49 UTC)
The S6 writer STARTED at about 15:45 UTC (S5 reviewed, commit 101a81c). Any design ruling that touches S6 must go to the S6 REVIEWER as a FOLLOW-UP note here, not into the S6 card.

### FOLLOW-UP for step S0 (lead architect, 2026-12-06; ARCH §20.2 "Design rulings 2026-12-06")
- **R-52 · L-WORDS start date.** "edge", "win rate" and "accuracy" outside the verdict builder are blocking from
  **S15** (the S15 card), not S17 as the S0 card says. The rest of L-WORDS, and L-TAG, become blocking at S17.
  `lint_apex.sh` already does this. No code change.

### FOLLOW-UP for step S2 (lead architect, 2026-12-06)
- **R-16 · d = 0 retains (answers the S2 residual "S10 / architect: decide whether d = 0 on a live level retains").**
  The incumbent is retained while `st` ∈ {4, 5, 6, 11} and 0 ≤ d ≤ 6.6. d = 0 is included, and d na is not retained.
  Leaving that set is a "band" death (`tgtChgWhy` 5).
  - The 6 BTC 1h bars (close = level price) are the case this fixes.
  - The interim S2 rule (`qKeep`: `qCD > 0.0`) is replaced by M17 at S10, whose card now states 0 ≤ d.
  - No change to the built S2 code before S10.
- **R-54 · confirmed:**
  - S2 D3 (ejection and re-entry pulled forward to S2) is accepted.
  - `inLockout` on the live bar: S17 reads the last confirmed engine state (ARCH §4.3 V5).

### FOLLOW-UP for step S3 (lead architect, 2026-12-06)
- **R-25 · HOLE.** HOLE_t iff the gap [`time_close`_{t−1}, `time`_t), minus its overlap with the template's scheduled
  breaks, exceeds 4 h. With no template, every > 4 h gap is a HOLE. Holidays and early closes are HOLEs.
  - S3's "every > 4 h gap" is the no-template branch. S6 narrows M01's flag (MATH F-06).
- **R-53 · `atrE`** = max(A, ATR200), or A while ATR200 is na. This is as built. No change. SUT-R `sutr_types` and
  `ref_s3_atr` follow.
- **R-41 · percent formatting.**
  - `f_fmtProb(p, k, hw)` formats **K4 only** ("64% ±6").
  - R values use a new `f_fmtR(p, lo, hi, n)` ("51% [40–62] · n 80"; ARCH §7.1, §7.3).
  - The built `f_fmtProb` also accepts NKR.
  - Code follow-up for the first step that renders an R value (S15/S17): drop the NKR branch and add `f_fmtR`.
    `lint_apex.sh` already whitelists `f_fmtR`.
- **R-50 · codes and `key0`.**
  - The built KD / SRC / ST / N / alert-class codes govern, and SUT-R renumbers to them.
  - `key0` is the creation-key triple (keyTk, kind, formT). There is no hash. The S17-S19 probe exports three plots
    (VALIDATION_PLAN DEV-46).
- **R-10 · `fvgQMin`.**
  - The S3 input "Min FVG Quality" retires at S7. It becomes the fixed constant 0.45 (ARCH §17.4), applied with the
    quality formula MATH F-11b (`dispMult` 1.2, the M129 BOS tracker kept).
  - HTF FVGs carry quality as an attribute only. The BUILD_PLAN S7 card has this.

### FOLLOW-UP for step S4 (lead architect, 2026-12-06)
- **R-29 · R7.**
  - Never the tuple form. Preferred: one call in the object form (`R7Bar.new(high, low, time)`), which keeps the
    §16.1 budget at 8 calls and 60 elements.
  - Fallback: three scalar calls, only if the object form fails the S6 gate or the TradingView compile. It is then
    recorded as a deviation, and L-REQ is raised to ≤ 10.
  - `ltfTf` is the largest TF dividing every session boundary in use **and** the chart TF. S4 built only the "else
    60" branch, and S6 completes it.
  - `lint_apex.sh` keeps ≤ 8 calls unless the fallback is recorded.
- **R-54 · confirmed:**
  - S4 D5: §16.1 R3 governs. An EXE row at or below the chart TF is discarded (N/A), equality included.
  - S4 D6: R4/R5's `pdH`/`pdL`/`pwH`/`pwL` replace v2's `aPDH`… S18 reads those.
  - `HTF_AGE` = 2.0.
- **R-11 · interfaces.**
  - formT of PD/PW/PM is the R4-R6 `time[1]`. `pdT`/`pwT`/`pmT` are already built.
  - M13 pivots carry their row, and `src` comes from the row.
  - No code change in S4.
- **R-10 · HTF FVGs.** They have no quality gate. Their quality (`htfFQ`) is an attribute only.
- **H-S4-2 → R-55.**
  - APEX follows the exchange's D bar (R4).
  - Offline PDH/PDL parity on the trade date after a CME holiday is **NOT RUN**, because the harness gives the
    holiday session its own D bar. It is never counted as passed.
  - VALIDATION_PLAN test 11 now states this (DEV-45).

### FOLLOW-UP for step S5 (lead architect, 2026-12-06)
- **R-54 · the S5 writer deviations are confirmed:**
  - ρ priors are keyed by **rung**, not by style. ARCH §17.2's ρ row now says so: it is an erratum under auto-fit,
    and this answers the S5 D1 request.
  - `EQ_ATR` = 0.10 is a constant. The `eqTol` input retires at S7, because 0.10·A is universal (§17.4).
  - `UNSW_CAP` = 1,000.
  - Pivot visibility is "prev".
  - Also confirmed: the earliest R^H, W_H, and MSS raid pools against registered swings.
  - KB04's acceptance precedence is not adopted.
  - No code change.

### FOLLOW-UP for step S6, for the S6 REVIEWER (lead architect, 2026-12-06)
The S6 card was not edited, because the writer had started. Where the card's text and ARCH §20.2 differ, **the
ruling governs**. Check each of the following.
- **R-26 · break membership.**
  - The card says "a break belongs to the plan iff it starts at or after the decision bar's `time_close`". The
    ruling is: **B_e ≥ `time_close`_t** and B_s < the horizon end.
  - A break already in progress at the close counts with k = 0, N = 1.
  - Required fixture: a CME 4h bar (14:00-18:00 CT) that contains the halt start must list that day's halt with
    k = 0.
  - The NQ 5m 16:55 and NQ 1h 16:00 cases are unchanged.
  - `ref_s6_sessions` `ahead_rule` "end" governs. Its default is still "start" until the reference follow-up lands,
    so pass "end" explicitly in the parity runs.
- **R-27 · k_b in trading time.** The card's k_j = max(0, ⌈(T_b − T_e)/Δ⌉) is replaced by
  k_b = max(0, ⌈(T_b − T_e − D_b)/Δ⌉), where D_b is the summed length of the template's scheduled breaks inside
  [T_e, T_b). This is `ref_s6` `k_rule` "trading", which is already the default.
- **R-25 · HOLE.**
  - The flag is a gap net of the template's scheduled breaks > 4 h.
  - With no template, every > 4 h gap is a HOLE.
  - Holidays and early closes are HOLEs.
  - The overlap arithmetic must be exact (MATH F-06).
- **R-28 · no template.**
  - `slotIdx` = na. The card names only 30-minute home-zone slots.
  - π = pctRaw. There are no TR or volume slot tables, and RVOL and THIN are na.
  - Crypto keeps its UTC template.
- **R-30 · event parser and design-silent items.**
  - Valid lines beyond 200 **count as rejected** ("over the 200 cap"). The card says only "≤ 200 (time, tier)
    pairs", and the reference currently counts them in neither; that is a `ref_s6` code follow-up.
  - Lines are trimmed and inner spaces collapsed, and the tier letter is case-insensitive. An unknown tier is
    rejected and counted (VALIDATION_PLAN DEV-40).
  - STALE iff every listed e < the bar's **open** time, which is more precise than the card's "in the past".
  - An instance with no value finalises nothing. Two instances finalising on one bar both finalise.
  - Exactness is per bar (F-23).
  - The type → template map is the one in R-30.
- **R-29 · R7.**
  - The writer's one-call object form (`R7Bar.new(high, low, time)`) is the preferred form and keeps 8 / 60.
  - The card's tuple form is withdrawn.
  - Check that the object form runs clean in PineTS on bars without intrabars, with and without `--lower`, and that
    its h / l / t equal the scalar probe of `ref_s6` §2.7 on the fixture.
  - `ltfTf` = the largest TF dividing every session boundary in use and the chart TF. The writer computes it as a
    gcd. Check that the opening-range boundary (S + 15 or + 30 min, when OR is on) enters that gcd, and that
    `timeframe.period` is used where no session is read (sessions are OFF above 1h, R-11).
- **R-14 · `tdIdx`.** M12 exports a trading-day index `tdIdx` (the UTC date with no template). M17 sets `RC_FRESH`
  from it at S10.
- **R-42 · no-template output.** M12 must expose "no template" so that M22 (S13) sets tradeState INCOMPLETE with
  "gap risk unknown: no session template", and CRR′, CRR′_fix and gap_R na.
- After the `ref_s6_sessions` follow-ups (the `ahead_rule` default, the over-200 count), re-run its section 6 hashes
  and the `ref_s13_risk` hashes that read `break_offsets`.

### FOLLOW-UP for step S2 (independent rulings check, 2026-12-06; ARCH §20.2 R-1, R-56)
- **R-1 · built lockout differs from the ruling.** The built S2 `track()` updates `maxAway` with A_t (`atr14`), and the
  HTF FVG arrival sets `maxAway = hGap / atr14` (v2's close-based term). The ruling uses A′ = A_{t−1} (unchanged while
  A′ is na or ≤ 0), and the arrival term is the Z2 term itself (high/low based, with A′), floored at 0.
  - S7/S8 replace this code (`Liq`, M06 Z1-Z2). No change to the built S2 code before then.
  - S7/S8 reviewers must not use the S2 lockout as a parity target on HTF arrival bars or near maxAway = 1.
- **R-56 · zone test.** The built `isArray()` (kind ≥ 2) must not be reused as the zone test once `KD_RNG_H`/`KD_RNG_L`
  (8, 9) and `KD_GAP` (10) exist. Lifecycle zones and the origin lockout are KD 2-5 only.

### FOLLOW-UP for step S5 (independent rulings check, 2026-12-06; ARCH §20.2 R-58)
- **R-58 · MSS raid-pool scan budget.** ARCH §16.4 now has the row the S5 review asked for (≤ 2 × `UNSW_CAP` = 2,000
  visits per engine bar; ≈ 120 on NQ/ES, ≈ 1,100 on BTC 1h full history). The full scan stays. An early exit is an
  S20 / P6-R1 option only if the Profiler limit binds, and only with a parity check against the full scan. No code change.

### NOTE (orchestrator, 2026-12-06 19:16 UTC)
The S6 WRITER was stopped by the usage limit mid-step (about 17:00 UTC). Its partial edits (APEX_ULTIMATE.pine +/-74 lines, behavioural/S6.sh) are committed as WIP in the next sync commit after 7f20467; diff against snapshots/S5.pine. The resumed S6 writer must verify them and continue (RESUME NOTE), applying the S6 FOLLOW-UP rulings above (R-25..R-30) directly since the card predates them. Partial ref edits (ref_s3_atr*, refcommon.py, ref_s10_prior.py) belong to the rulings follow-ups workflow wf_ccd3048d-a2f.

## S6 gate · 2026-12-06T19:52:02Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `3649d830227844166b0705b19519c4c385d5068d71114a9238fa948324aea4e3` (3406 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S5.pine` sha256 `8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006`
- git HEAD `9cd1e5f`; config line (gate_steps.conf): `S6|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `8935639f6f80c99a02639ce822fa4576d4054714aad9a4f86a15477d9bbee9bc`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 3649d830227844166b0705b19519c4c385d5068d71114a9238fa948324aea4e3
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L2780: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S5.pine`)
```
OK c148_L305
OK c149_L310
OK c150_L311
OK c151_L312
OK c152_L313
OK c153_L314
OK c154_L315
OK c155_L316
OK c156_L320
OK c157_L324
OK c158_L328
OK c159_L329
OK c160_L330
OK c161_L333
OK c162_L336
OK c163_L337
OK c164_L341
OK c165_L342
OK c166_L343
OK c167_L344
OK c168_L345
OK c169_L346
OK c170_L347
OK c171_L350
OK c172_L351
OK c173_L352
OK c174_L353
OK c175_L354
OK c176_L355
OK c177_L356
OK c178_L357
OK c179_L358
OK c180_L359
OK c181_L361
OK c195_L382
OK c218_L438
OK c219_L441
OK c220_L443
OK c248_L499
OK c249_L503
OK c250_L509
OK c251_L511
OK c252_L512
OK c253_L513
OK c254_L514
OK c255_L515
OK c256_L517
OK c257_L518
OK c283_L559
OK c284_L562
OK c285_L566
OK c286_L567
OK c287_L568
OK c288_L569
OK c289_L570
OK c290_L578
OK c291_L580
OK c292_L582
OK c306_L702
OK c307_L710
OK c308_L718
OK c332_L950
OK c333_L967
OK c334_L982
OK c342_L1037
OK c343_L1045
OK c344_L1064
OK c345_L1074
OK c346_L1079
OK c347_L1094
OK c348_L1104
OK c349_L1113
OK c350_L1125
OK c351_L1164
OK c352_L1218
OK c353_L1230
OK c354_L1235
OK c355_L1237
OK c356_L1244
OK c357_L1258
OK c358_L1271
OK c375_L1553
OK c387_L1615
OK c389_L1622
OK c390_L1623
OK c400_L1642
OK c412_L1684
OK c413_L1689
OK c414_L1690
OK c415_L1691
OK c416_L1692
OK c417_L1693
OK c418_L1694
OK c419_L1695
OK c420_L1697
OK c421_L1698
OK c422_L1700
OK c423_L1707
OK c424_L1708
OK c425_L1709
OK c426_L1710
OK c427_L1712
OK c459_L1764
OK c460_L1774
OK c461_L1775
OK c462_L1776
OK c463_L1777
OK c464_L1778
OK c465_L1821
OK c466_L1823
OK c467_L1825
OK c468_L1831
OK c469_L1832
OK c470_L1833
OK c471_L1834
OK c472_L1835
OK c473_L1836
OK c474_L1837
OK c475_L1842
OK c476_L1843
OK c477_L1844
OK c478_L1847
OK c479_L1848
OK c480_L1855
OK c481_L1856
OK c482_L1858
OK c483_L1859
OK c484_L1860
OK c485_L1861
OK c486_L1862
OK c487_L1863
OK c488_L1864
OK c489_L1865
OK c490_L1866
OK c491_L1867
OK c492_L1868
OK c493_L1875
OK c494_L1876
OK c495_L1877
OK c496_L1878
OK c497_L1879
OK c498_L1880
OK c499_L1882
OK c540_L1953
OK c547_L1972
OK c548_L1974
OK c584_L2019
OK c585_L2029
OK c586_L2048
OK c587_L2057
OK c588_L2074
OK c624_L2614
OK c625_L2627
OK c626_L2628
OK c627_L2639
OK c658_L3356
OK c659_L3364
OK c674_L3383
OK c675_L3390
OK c676_L3391
OK c677_L3392
OK c678_L3393
OK c679_L3394
OK c680_L3395
OK c681_L3396
OK c682_L3397
OK c683_L3398
OK c684_L3399
OK c685_L3400
OK c686_L3401
OK c687_L3402
OK c688_L3403
OK c689_L3404
OK c690_L3405
OK c691_L3406
SUMMARY: 175 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S6) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S6 schedule)
  section markers: present | statements: 2355 | request.* calls: 8 (8 unique; 58 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT    9 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L377: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-TAG (REPORT): 9 finding(s), first 8 shown
  L2483: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L3202: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L3205: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L3207: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L3278: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L3297: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L3352: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L3356: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1677: expression f_ctxH(HTF_P, fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1678: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1679: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S6)
  section markers: present | logical lines: 2355 | functions/methods: 88 (5 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_changedT) | globals: 606
  diff-aware blocking: on, 717 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S5.pine
  plot counts: 38 of 64 (38 calls; 0 with a series colour) | transient parity plots: 31 of 31 :: PARITY S2 DOL Price, PARITY S5 pvH3 [L3], PARITY S5 pvL3 [L3], PARITY S5 pvH5 [L3], PARITY S5 pvL5 [L3], PARITY S5 brkI3 [L3], PARITY S5 lvlI3 [L3], PARITY S5 brkS5 [L3], PARITY S5 lvlS5 [L3], PARITY S5 sStr [L4], PARITY S5 protH [L3], PARITY S5 protL [L3], PARITY S5 trState [L4], PARITY S5 rc [L3], PARITY S5 boxTop [L3], PARITY S5 boxBot [L3], PARITY S6 sessIn [L3], PARITY S6 sessFinHx [L1], PARITY S6 sessFinLx [L1], PARITY S6 sessFinCode [L3], PARITY S6 slotIdx [L3], PARITY S6 thinWin [L3], PARITY S6 brkN [L3], PARITY S6 brkK1 [L3], PARITY S6 brkK2 [L3], PARITY S6 brkK3 [L3], PARITY S6 brkT [L3], PARITY S6 ev [L3], PARITY S6 evList [L3], PARITY S6 evParsed [L1], PARITY S6 evRejected [L1]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1976 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1977 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1978 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1979 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1980 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1983 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1984 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1985 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L3209 alertcondition=1, L3210 alertcondition=1, L3211 alertcondition=1, L3352 plot=1, L3354 plot=1, L3355 plot=1, L3356 plot=1, L3364 plot=1, L3369 plot=1, L3370 plot=1, L3371 plot=1, L3372 plot=1, L3373 plot=1, L3374 plot=1, L3375 plot=1, L3376 plot=1, L3377 plot=1, L3378 plot=1, L3379 plot=1, L3380 plot=1, L3381 plot=1, L3382 plot=1, L3383 plot=1, L3392 plot=1, L3393 plot=1, L3394 plot=1, L3395 plot=1, L3396 plot=1, L3397 plot=1, L3398 plot=1, L3399 plot=1, L3400 plot=1, L3401 plot=1, L3402 plot=1, L3403 plot=1, L3404 plot=1, L3405 plot=1, L3406 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 50986 ms | 35 plots | 7256 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:1003, PARITY S2 DOL Price:6256, PARITY S5 pvH3 [L3]:570, PARITY S5 pvL3 [L3]:588, PARITY S5 pvH5 [L3]:361, PARITY S5 pvL5 [L3]:367, PARITY S5 brkI3 [L3]:6271, PARITY S5 lvlI3 [L3]:456, PARITY S5 brkS5 [L3]:6271, PARITY S5 lvlS5 [L3]:195, PARITY S5 sStr [L4]:6271, PARITY S5 protH [L3]:2839, PARITY S5 protL [L3]:3392, PARITY S5 trState [L4]:5751, PARITY S5 rc [L3]:6271, PARITY S5 boxTop [L3]:4251, PARITY S5 boxBot [L3]:4251, PARITY S6 sessIn [L3]:6271, PARITY S6 sessFinHx [L1]:669, PARITY S6 sessFinLx [L1]:669, PARITY S6 sessFinCode [L3]:1087, PARITY S6 slotIdx [L3]:6271, PARITY S6 thinWin [L3]:6271, PARITY S6 brkN [L3]:6271, PARITY S6 brkK1 [L3]:6271, PARITY S6 brkK2 [L3]:6271, PARITY S6 brkK3 [L3]:3800, PARITY S6 brkT [L3]:6271, PARITY S6 ev [L3]:6271, PARITY S6 evList [L3]:6271, PARITY S6 evParsed [L1]:6271, PARITY S6 evRejected [L1]:6271
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 3649d830227844166b0705b19519c4c385d5068d71114a9238fa948324aea4e3 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 50986 ms = 8.13 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 7256 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 941/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 515/5758 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 539/5758 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 334/5758 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 342/5758 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 412/5758 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 184/5758 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 2653/5758 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3105/5758 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 5751/5758 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 998/5758 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 3488/5758 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 56180 ms | 35 plots | 7390 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7973, DOL Dist ATR [L2]:7973, Ledger hit rate [R]:7690, Swept DOL Price:849, PARITY S2 DOL Price:7973, PARITY S5 pvH3 [L3]:761, PARITY S5 pvL3 [L3]:750, PARITY S5 pvH5 [L3]:488, PARITY S5 pvL5 [L3]:467, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:579, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:152, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:4403, PARITY S5 protL [L3]:3580, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:5794, PARITY S5 boxBot [L3]:5794, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:116, PARITY S6 sessFinLx [L1]:116, PARITY S6 sessFinCode [L3]:116, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:1723, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 3649d830227844166b0705b19519c4c385d5068d71114a9238fa948324aea4e3 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 56180 ms = 7.02 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 7390 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7480/7487 bars after warm-up (99.91 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7480/7487 bars after warm-up (99.91 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 805/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 712/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 704/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 461/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 436/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 544/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 140/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 4294/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3193/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 1603/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 69266 ms | 35 plots | 6728 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7695, DOL Dist ATR [L2]:7695, Ledger hit rate [R]:7699, Swept DOL Price:566, PARITY S2 DOL Price:7695, PARITY S5 pvH3 [L3]:680, PARITY S5 pvL3 [L3]:714, PARITY S5 pvH5 [L3]:469, PARITY S5 pvL5 [L3]:477, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:591, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:93, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:6506, PARITY S5 protL [L3]:1472, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:6725, PARITY S5 boxBot [L3]:6725, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:1333, PARITY S6 sessFinLx [L1]:1333, PARITY S6 sessFinCode [L3]:1333, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:0, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 3649d830227844166b0705b19519c4c385d5068d71114a9238fa948324aea4e3 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 69266 ms = 8.66 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 6728 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7323/7487 bars after warm-up (97.81 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7323/7487 bars after warm-up (97.81 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 554/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7323/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 654/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 692/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 446/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 460/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 563/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 74/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 6244/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 1243/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/NQ_5m.csv.gz@5, signals: DOL Price,PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 45108 ms, 35 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S5 pvH3 [L3]: 0/5771 | PARITY S5 pvL3 [L3]: 0/5771 | PARITY S5 pvH5 [L3]: 0/5771 | PARITY S5 pvL5 [L3]: 0/5771 | PARITY S5 brkI3 [L3]: 0/5771 | PARITY S5 lvlI3 [L3]: 0/5771 | PARITY S5 brkS5 [L3]: 0/5771 | PARITY S5 lvlS5 [L3]: 0/5771 | PARITY S5 sStr [L4]: 0/5771 | PARITY S5 protH [L3]: 0/5771 | PARITY S5 protL [L3]: 0/5771 | PARITY S5 trState [L4]: 0/5771 | PARITY S5 rc [L3]: 0/5771 | PARITY S5 boxTop [L3]: 0/5771 | PARITY S5 boxBot [L3]: 0/5771 | PARITY S6 sessIn [L3]: 0/5771 | PARITY S6 sessFinHx [L1]: 0/5771 | PARITY S6 sessFinLx [L1]: 0/5771 | PARITY S6 sessFinCode [L3]: 0/5771 | PARITY S6 slotIdx [L3]: 0/5771 | PARITY S6 thinWin [L3]: 0/5771 | PARITY S6 brkN [L3]: 0/5771 | PARITY S6 brkK1 [L3]: 0/5771 | PARITY S6 brkK2 [L3]: 0/5771 | PARITY S6 brkK3 [L3]: 0/5771 | PARITY S6 brkT [L3]: 0/5771 | PARITY S6 ev [L3]: 0/5771 | PARITY S6 evList [L3]: 0/5771 | PARITY S6 evParsed [L1]: 0/5771 | PARITY S6 evRejected [L1]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S5 pvH3 [L3]: 0/5861 | PARITY S5 pvL3 [L3]: 0/5861 | PARITY S5 pvH5 [L3]: 0/5861 | PARITY S5 pvL5 [L3]: 0/5861 | PARITY S5 brkI3 [L3]: 0/5861 | PARITY S5 lvlI3 [L3]: 0/5861 | PARITY S5 brkS5 [L3]: 0/5861 | PARITY S5 lvlS5 [L3]: 0/5861 | PARITY S5 sStr [L4]: 0/5861 | PARITY S5 protH [L3]: 0/5861 | PARITY S5 protL [L3]: 0/5861 | PARITY S5 trState [L4]: 0/5861 | PARITY S5 rc [L3]: 0/5861 | PARITY S5 boxTop [L3]: 0/5861 | PARITY S5 boxBot [L3]: 0/5861 | PARITY S6 sessIn [L3]: 0/5861 | PARITY S6 sessFinHx [L1]: 0/5861 | PARITY S6 sessFinLx [L1]: 0/5861 | PARITY S6 sessFinCode [L3]: 0/5861 | PARITY S6 slotIdx [L3]: 0/5861 | PARITY S6 thinWin [L3]: 0/5861 | PARITY S6 brkN [L3]: 0/5861 | PARITY S6 brkK1 [L3]: 0/5861 | PARITY S6 brkK2 [L3]: 0/5861 | PARITY S6 brkK3 [L3]: 0/5861 | PARITY S6 brkT [L3]: 0/5861 | PARITY S6 ev [L3]: 0/5861 | PARITY S6 evList [L3]: 0/5861 | PARITY S6 evParsed [L1]: 0/5861 | PARITY S6 evRejected [L1]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S5 pvH3 [L3]: 0/5938 | PARITY S5 pvL3 [L3]: 0/5938 | PARITY S5 pvH5 [L3]: 0/5938 | PARITY S5 pvL5 [L3]: 0/5938 | PARITY S5 brkI3 [L3]: 0/5938 | PARITY S5 lvlI3 [L3]: 0/5938 | PARITY S5 brkS5 [L3]: 0/5938 | PARITY S5 lvlS5 [L3]: 0/5938 | PARITY S5 sStr [L4]: 0/5938 | PARITY S5 protH [L3]: 0/5938 | PARITY S5 protL [L3]: 0/5938 | PARITY S5 trState [L4]: 0/5938 | PARITY S5 rc [L3]: 0/5938 | PARITY S5 boxTop [L3]: 0/5938 | PARITY S5 boxBot [L3]: 0/5938 | PARITY S6 sessIn [L3]: 0/5938 | PARITY S6 sessFinHx [L1]: 0/5938 | PARITY S6 sessFinLx [L1]: 0/5938 | PARITY S6 sessFinCode [L3]: 0/5938 | PARITY S6 slotIdx [L3]: 0/5938 | PARITY S6 thinWin [L3]: 0/5938 | PARITY S6 brkN [L3]: 0/5938 | PARITY S6 brkK1 [L3]: 0/5938 | PARITY S6 brkK2 [L3]: 0/5938 | PARITY S6 brkK3 [L3]: 0/5938 | PARITY S6 brkT [L3]: 0/5938 | PARITY S6 ev [L3]: 0/5938 | PARITY S6 evList [L3]: 0/5938 | PARITY S6 evParsed [L1]: 0/5938 | PARITY S6 evRejected [L1]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S5 pvH3 [L3]: 0/6028 | PARITY S5 pvL3 [L3]: 0/6028 | PARITY S5 pvH5 [L3]: 0/6028 | PARITY S5 pvL5 [L3]: 0/6028 | PARITY S5 brkI3 [L3]: 0/6028 | PARITY S5 lvlI3 [L3]: 0/6028 | PARITY S5 brkS5 [L3]: 0/6028 | PARITY S5 lvlS5 [L3]: 0/6028 | PARITY S5 sStr [L4]: 0/6028 | PARITY S5 protH [L3]: 0/6028 | PARITY S5 protL [L3]: 0/6028 | PARITY S5 trState [L4]: 0/6028 | PARITY S5 rc [L3]: 0/6028 | PARITY S5 boxTop [L3]: 0/6028 | PARITY S5 boxBot [L3]: 0/6028 | PARITY S6 sessIn [L3]: 0/6028 | PARITY S6 sessFinHx [L1]: 0/6028 | PARITY S6 sessFinLx [L1]: 0/6028 | PARITY S6 sessFinCode [L3]: 0/6028 | PARITY S6 slotIdx [L3]: 0/6028 | PARITY S6 thinWin [L3]: 0/6028 | PARITY S6 brkN [L3]: 0/6028 | PARITY S6 brkK1 [L3]: 0/6028 | PARITY S6 brkK2 [L3]: 0/6028 | PARITY S6 brkK3 [L3]: 0/6028 | PARITY S6 brkT [L3]: 0/6028 | PARITY S6 ev [L3]: 0/6028 | PARITY S6 evList [L3]: 0/6028 | PARITY S6 evParsed [L1]: 0/6028 | PARITY S6 evRejected [L1]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S5 pvH3 [L3]: 0/6104 | PARITY S5 pvL3 [L3]: 0/6104 | PARITY S5 pvH5 [L3]: 0/6104 | PARITY S5 pvL5 [L3]: 0/6104 | PARITY S5 brkI3 [L3]: 0/6104 | PARITY S5 lvlI3 [L3]: 0/6104 | PARITY S5 brkS5 [L3]: 0/6104 | PARITY S5 lvlS5 [L3]: 0/6104 | PARITY S5 sStr [L4]: 0/6104 | PARITY S5 protH [L3]: 0/6104 | PARITY S5 protL [L3]: 0/6104 | PARITY S5 trState [L4]: 0/6104 | PARITY S5 rc [L3]: 0/6104 | PARITY S5 boxTop [L3]: 0/6104 | PARITY S5 boxBot [L3]: 0/6104 | PARITY S6 sessIn [L3]: 0/6104 | PARITY S6 sessFinHx [L1]: 0/6104 | PARITY S6 sessFinLx [L1]: 0/6104 | PARITY S6 sessFinCode [L3]: 0/6104 | PARITY S6 slotIdx [L3]: 0/6104 | PARITY S6 thinWin [L3]: 0/6104 | PARITY S6 brkN [L3]: 0/6104 | PARITY S6 brkK1 [L3]: 0/6104 | PARITY S6 brkK2 [L3]: 0/6104 | PARITY S6 brkK3 [L3]: 0/6104 | PARITY S6 brkT [L3]: 0/6104 | PARITY S6 ev [L3]: 0/6104 | PARITY S6 evList [L3]: 0/6104 | PARITY S6 evParsed [L1]: 0/6104 | PARITY S6 evRejected [L1]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S5 pvH3 [L3]: 0/6195 | PARITY S5 pvL3 [L3]: 0/6195 | PARITY S5 pvH5 [L3]: 0/6195 | PARITY S5 pvL5 [L3]: 0/6195 | PARITY S5 brkI3 [L3]: 0/6195 | PARITY S5 lvlI3 [L3]: 0/6195 | PARITY S5 brkS5 [L3]: 0/6195 | PARITY S5 lvlS5 [L3]: 0/6195 | PARITY S5 sStr [L4]: 0/6195 | PARITY S5 protH [L3]: 0/6195 | PARITY S5 protL [L3]: 0/6195 | PARITY S5 trState [L4]: 0/6195 | PARITY S5 rc [L3]: 0/6195 | PARITY S5 boxTop [L3]: 0/6195 | PARITY S5 boxBot [L3]: 0/6195 | PARITY S6 sessIn [L3]: 0/6195 | PARITY S6 sessFinHx [L1]: 0/6195 | PARITY S6 sessFinLx [L1]: 0/6195 | PARITY S6 sessFinCode [L3]: 0/6195 | PARITY S6 slotIdx [L3]: 0/6195 | PARITY S6 thinWin [L3]: 0/6195 | PARITY S6 brkN [L3]: 0/6195 | PARITY S6 brkK1 [L3]: 0/6195 | PARITY S6 brkK2 [L3]: 0/6195 | PARITY S6 brkK3 [L3]: 0/6195 | PARITY S6 brkT [L3]: 0/6195 | PARITY S6 ev [L3]: 0/6195 | PARITY S6 evList [L3]: 0/6195 | PARITY S6 evParsed [L1]: 0/6195 | PARITY S6 evRejected [L1]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S6_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/GC_5m.csv.gz@5, signals: DOL Price,PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 9818 ms, 35 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S5 pvH3 [L3]: 0/587 | PARITY S5 pvL3 [L3]: 0/587 | PARITY S5 pvH5 [L3]: 0/587 | PARITY S5 pvL5 [L3]: 0/587 | PARITY S5 brkI3 [L3]: 0/587 | PARITY S5 lvlI3 [L3]: 0/587 | PARITY S5 brkS5 [L3]: 0/587 | PARITY S5 lvlS5 [L3]: 0/587 | PARITY S5 sStr [L4]: 0/587 | PARITY S5 protH [L3]: 0/587 | PARITY S5 protL [L3]: 0/587 | PARITY S5 trState [L4]: 0/587 | PARITY S5 rc [L3]: 0/587 | PARITY S5 boxTop [L3]: 0/587 | PARITY S5 boxBot [L3]: 0/587 | PARITY S6 sessIn [L3]: 0/587 | PARITY S6 sessFinHx [L1]: 0/587 | PARITY S6 sessFinLx [L1]: 0/587 | PARITY S6 sessFinCode [L3]: 0/587 | PARITY S6 slotIdx [L3]: 0/587 | PARITY S6 thinWin [L3]: 0/587 | PARITY S6 brkN [L3]: 0/587 | PARITY S6 brkK1 [L3]: 0/587 | PARITY S6 brkK2 [L3]: 0/587 | PARITY S6 brkK3 [L3]: 0/587 | PARITY S6 brkT [L3]: 0/587 | PARITY S6 ev [L3]: 0/587 | PARITY S6 evList [L3]: 0/587 | PARITY S6 evParsed [L1]: 0/587 | PARITY S6 evRejected [L1]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S5 pvH3 [L3]: 0/677 | PARITY S5 pvL3 [L3]: 0/677 | PARITY S5 pvH5 [L3]: 0/677 | PARITY S5 pvL5 [L3]: 0/677 | PARITY S5 brkI3 [L3]: 0/677 | PARITY S5 lvlI3 [L3]: 0/677 | PARITY S5 brkS5 [L3]: 0/677 | PARITY S5 lvlS5 [L3]: 0/677 | PARITY S5 sStr [L4]: 0/677 | PARITY S5 protH [L3]: 0/677 | PARITY S5 protL [L3]: 0/677 | PARITY S5 trState [L4]: 0/677 | PARITY S5 rc [L3]: 0/677 | PARITY S5 boxTop [L3]: 0/677 | PARITY S5 boxBot [L3]: 0/677 | PARITY S6 sessIn [L3]: 0/677 | PARITY S6 sessFinHx [L1]: 0/677 | PARITY S6 sessFinLx [L1]: 0/677 | PARITY S6 sessFinCode [L3]: 0/677 | PARITY S6 slotIdx [L3]: 0/677 | PARITY S6 thinWin [L3]: 0/677 | PARITY S6 brkN [L3]: 0/677 | PARITY S6 brkK1 [L3]: 0/677 | PARITY S6 brkK2 [L3]: 0/677 | PARITY S6 brkK3 [L3]: 0/677 | PARITY S6 brkT [L3]: 0/677 | PARITY S6 ev [L3]: 0/677 | PARITY S6 evList [L3]: 0/677 | PARITY S6 evParsed [L1]: 0/677 | PARITY S6 evRejected [L1]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S5 pvH3 [L3]: 0/754 | PARITY S5 pvL3 [L3]: 0/754 | PARITY S5 pvH5 [L3]: 0/754 | PARITY S5 pvL5 [L3]: 0/754 | PARITY S5 brkI3 [L3]: 0/754 | PARITY S5 lvlI3 [L3]: 0/754 | PARITY S5 brkS5 [L3]: 0/754 | PARITY S5 lvlS5 [L3]: 0/754 | PARITY S5 sStr [L4]: 0/754 | PARITY S5 protH [L3]: 0/754 | PARITY S5 protL [L3]: 0/754 | PARITY S5 trState [L4]: 0/754 | PARITY S5 rc [L3]: 0/754 | PARITY S5 boxTop [L3]: 0/754 | PARITY S5 boxBot [L3]: 0/754 | PARITY S6 sessIn [L3]: 0/754 | PARITY S6 sessFinHx [L1]: 0/754 | PARITY S6 sessFinLx [L1]: 0/754 | PARITY S6 sessFinCode [L3]: 0/754 | PARITY S6 slotIdx [L3]: 0/754 | PARITY S6 thinWin [L3]: 0/754 | PARITY S6 brkN [L3]: 0/754 | PARITY S6 brkK1 [L3]: 0/754 | PARITY S6 brkK2 [L3]: 0/754 | PARITY S6 brkK3 [L3]: 0/754 | PARITY S6 brkT [L3]: 0/754 | PARITY S6 ev [L3]: 0/754 | PARITY S6 evList [L3]: 0/754 | PARITY S6 evParsed [L1]: 0/754 | PARITY S6 evRejected [L1]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S5 pvH3 [L3]: 0/844 | PARITY S5 pvL3 [L3]: 0/844 | PARITY S5 pvH5 [L3]: 0/844 | PARITY S5 pvL5 [L3]: 0/844 | PARITY S5 brkI3 [L3]: 0/844 | PARITY S5 lvlI3 [L3]: 0/844 | PARITY S5 brkS5 [L3]: 0/844 | PARITY S5 lvlS5 [L3]: 0/844 | PARITY S5 sStr [L4]: 0/844 | PARITY S5 protH [L3]: 0/844 | PARITY S5 protL [L3]: 0/844 | PARITY S5 trState [L4]: 0/844 | PARITY S5 rc [L3]: 0/844 | PARITY S5 boxTop [L3]: 0/844 | PARITY S5 boxBot [L3]: 0/844 | PARITY S6 sessIn [L3]: 0/844 | PARITY S6 sessFinHx [L1]: 0/844 | PARITY S6 sessFinLx [L1]: 0/844 | PARITY S6 sessFinCode [L3]: 0/844 | PARITY S6 slotIdx [L3]: 0/844 | PARITY S6 thinWin [L3]: 0/844 | PARITY S6 brkN [L3]: 0/844 | PARITY S6 brkK1 [L3]: 0/844 | PARITY S6 brkK2 [L3]: 0/844 | PARITY S6 brkK3 [L3]: 0/844 | PARITY S6 brkT [L3]: 0/844 | PARITY S6 ev [L3]: 0/844 | PARITY S6 evList [L3]: 0/844 | PARITY S6 evParsed [L1]: 0/844 | PARITY S6 evRejected [L1]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S5 pvH3 [L3]: 0/920 | PARITY S5 pvL3 [L3]: 0/920 | PARITY S5 pvH5 [L3]: 0/920 | PARITY S5 pvL5 [L3]: 0/920 | PARITY S5 brkI3 [L3]: 0/920 | PARITY S5 lvlI3 [L3]: 0/920 | PARITY S5 brkS5 [L3]: 0/920 | PARITY S5 lvlS5 [L3]: 0/920 | PARITY S5 sStr [L4]: 0/920 | PARITY S5 protH [L3]: 0/920 | PARITY S5 protL [L3]: 0/920 | PARITY S5 trState [L4]: 0/920 | PARITY S5 rc [L3]: 0/920 | PARITY S5 boxTop [L3]: 0/920 | PARITY S5 boxBot [L3]: 0/920 | PARITY S6 sessIn [L3]: 0/920 | PARITY S6 sessFinHx [L1]: 0/920 | PARITY S6 sessFinLx [L1]: 0/920 | PARITY S6 sessFinCode [L3]: 0/920 | PARITY S6 slotIdx [L3]: 0/920 | PARITY S6 thinWin [L3]: 0/920 | PARITY S6 brkN [L3]: 0/920 | PARITY S6 brkK1 [L3]: 0/920 | PARITY S6 brkK2 [L3]: 0/920 | PARITY S6 brkK3 [L3]: 0/920 | PARITY S6 brkT [L3]: 0/920 | PARITY S6 ev [L3]: 0/920 | PARITY S6 evList [L3]: 0/920 | PARITY S6 evParsed [L1]: 0/920 | PARITY S6 evRejected [L1]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S5 pvH3 [L3]: 0/1011 | PARITY S5 pvL3 [L3]: 0/1011 | PARITY S5 pvH5 [L3]: 0/1011 | PARITY S5 pvL5 [L3]: 0/1011 | PARITY S5 brkI3 [L3]: 0/1011 | PARITY S5 lvlI3 [L3]: 0/1011 | PARITY S5 brkS5 [L3]: 0/1011 | PARITY S5 lvlS5 [L3]: 0/1011 | PARITY S5 sStr [L4]: 0/1011 | PARITY S5 protH [L3]: 0/1011 | PARITY S5 protL [L3]: 0/1011 | PARITY S5 trState [L4]: 0/1011 | PARITY S5 rc [L3]: 0/1011 | PARITY S5 boxTop [L3]: 0/1011 | PARITY S5 boxBot [L3]: 0/1011 | PARITY S6 sessIn [L3]: 0/1011 | PARITY S6 sessFinHx [L1]: 0/1011 | PARITY S6 sessFinLx [L1]: 0/1011 | PARITY S6 sessFinCode [L3]: 0/1011 | PARITY S6 slotIdx [L3]: 0/1011 | PARITY S6 thinWin [L3]: 0/1011 | PARITY S6 brkN [L3]: 0/1011 | PARITY S6 brkK1 [L3]: 0/1011 | PARITY S6 brkK2 [L3]: 0/1011 | PARITY S6 brkK3 [L3]: 0/1011 | PARITY S6 brkT [L3]: 0/1011 | PARITY S6 ev [L3]: 0/1011 | PARITY S6 evList [L3]: 0/1011 | PARITY S6 evParsed [L1]: 0/1011 | PARITY S6 evRejected [L1]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S6_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S6.sh`, sha256 `6b9eb1c2cb10c945b9debb984f15b136c9c372082b0802ec0af2864bc684c77e`)
```
B1 · S6 static checks (comments stripped, strings masked; ARCH §3.1 rows 12/14, §5, §11.3, §15, §16.1; ref_s6_sessions.md §2.8)
  5 v2 identifiers gone; 13 timestamp() calls, all zoned; §09 series and §08 event arrays in place; 15 constants; 32 interfaces
B1: PASS
Runs (S6 = apex/APEX_ULTIMATE.pine sha256 3649d83022784416…)
  reuse apex/APEX_TESTS/phase5/out/S6_NQ5_eurex.json (script 3649d8302278…, data 7f346d7125f6…)
  reuse apex/APEX_TESTS/phase5/out/S6_ES5.json (script 3649d8302278…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S6_NQ60.json (script 3649d8302278…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_BTC60.json (script 3649d8302278…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S6_ES5_evr30.json (script 3649d8302278…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S6_NQ60_ltf_ev3.json (script 3649d8302278…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_NQ5.json (script 3649d8302278…, data 7f346d7125f6…)
  reuse apex/APEX_TESTS/phase5/out/S6_ES5_evbad.json (script 3649d8302278…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S6_ES5_ev3.json (script 3649d8302278…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S6_NQ60_nolow.json (script 3649d8302278…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_R7P_low.json (script bfb40efb4494…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_R7P_nolow.json (script bfb40efb4494…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_NQ240.json (script 3649d8302278…, data bcb818d0d381…)
  reuse apex/APEX_TESTS/phase5/out/S6_ES5_opt.json (script 3649d8302278…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S6_NQ60_opt.json (script 3649d8302278…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_TC_EUREX.json (script 02bbad17cb2f…, data 7f346d7125f6…)
  reuse apex/APEX_TESTS/phase5/out/S6_TC_NQ60_fx.json (script 02bbad17cb2f…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_TC_NQ60_eq.json (script 02bbad17cb2f…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_TC_NQ60.json (script 02bbad17cb2f…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_TC_BTC60.json (script 02bbad17cb2f…, data 3167d04c12a7…)
References (ref_s6_sessions.py sha256 81b5dad81680ad65…)
  reuse ref_s6_sessions_NQ_1h_ltf
  reuse ref_s6_sessions_ES_5m_b8000
  reuse ref_s6_sessions_BTC_1h_b8000_ltf
  reuse ref_s6_sessions_NQ_1h_ltf_ev3
  reuse ref_s6_sessions_ES_5m_ev3
  reuse ref_s6_sessions_NQ_5m
  reuse ref_s6_sessions_NQ_5m_b1500_eurex
  reuse ref_s6_sessions_ES_5m_evbad
  reuse ref_s6_sessions_NQ_1h
  reuse ref_s6_sessions_NQ_4h
  reuse ref_s6_sessions_NQ_1h_ltf_fx
  reuse ref_s6_sessions_NQ_1h_ltf_eq
B2 · parity with ref_s6_sessions.py (15 columns, exact on every bar after the sidecar warm-up)
  [S6_NQ60 vs ref_s6_sessions_NQ_1h_ltf] exit 0: VERDICT: MATCH (94065 values in 15 columns)
  [S6_ES5 vs ref_s6_sessions_ES_5m_b8000] exit 0: VERDICT: MATCH (119961 values in 15 columns)
  [S6_BTC60 vs ref_s6_sessions_BTC_1h_b8000_ltf] exit 0: VERDICT: MATCH (120000 values in 15 columns)
  [S6_NQ60_ltf_ev3 vs ref_s6_sessions_NQ_1h_ltf_ev3] exit 0: VERDICT: MATCH (94065 values in 15 columns)
  [S6_ES5_ev3 vs ref_s6_sessions_ES_5m_ev3] exit 0: VERDICT: MATCH (251751 values in 15 columns)
  [S6_NQ5 vs ref_s6_sessions_NQ_5m] exit 0: VERDICT: MATCH (251766 values in 15 columns)
  [S6_ES5_evbad vs ref_s6_sessions_ES_5m_evbad] exit 0: VERDICT: MATCH (251751 values in 15 columns)
  [S6_NQ5_eurex vs ref_s6_sessions_NQ_5m_b1500_eurex] exit 0: VERDICT: MATCH (10500 values in 7 columns)
B2: PASS
B3 · the reference against the 1-minute truth (every EXACT instance equal; NY AM / NY PM EXACT through R7 on NQ 1h)
  [NQ_1h_ltf] EXACT instances equal to the 1m truth: asia 61/61 (R7 0), london 61/61 (R7 0), nyam 60/60 (R7 60), nypm 60/60 (R7 60)
  [NQ_1h_ltf_ev3] EXACT instances equal to the 1m truth: asia 61/61 (R7 0), london 61/61 (R7 0), nyam 60/60 (R7 60), nypm 60/60 (R7 60)
  [ES_5m_b8000] EXACT instances equal to the 1m truth: asia 29/29 (R7 0), london 29/29 (R7 0), nyam 29/29 (R7 0), nypm 28/28 (R7 0)
  [ES_5m_ev3] EXACT instances equal to the 1m truth: asia 61/61 (R7 0), london 61/61 (R7 0), nyam 60/60 (R7 0), nypm 60/60 (R7 0)
B3: PASS
B4 · gap rule on the Pine's brkK1 (NQ 1h: predicted halts and weekends vs observed > 30-minute gaps, >= 99% of days)
  check-pinets S6_NQ60.json [PARITY S6 brkK1 [L3]]: days 276, matched 264, listed 11, share of unlisted days 0.9962 (required 0.99) -> PASS
    reference: share 0.9962264150943396, listed ['2025-05-26', '2025-06-19', '2025-07-03', '2025-07-04', '2025-09-01', '2025-11-27', '2025-11-28', '2025-12-24', '2026-01-19', '2026-02-16', '2026-04-03
    excused (reference-listed) days: ['2025-05-26', '2025-06-19', '2025-07-03', '2025-07-04', '2025-09-01', '2025-11-27', '2025-11-28', '2025-12-24', '2026-01-19', '2026-02-16', '2026-04-03']
    pine failing unlisted days: ['2026-03-18']
    bars where Pine and reference disagree on 'break right after this bar': 0
B4: PASS
B5 · boundary fixtures on the Pine's plots (bars closing at 17:00 ET: k1 = 0, halt Mon-Thu, weekend Fri; R-26 on NQ 4h)
  [S6_NQ5] 60 bars close at 17:00 ET (11 Fridays; expected 60 bars): 0 without k1 = 0 and the right type
  [S6_NQ60] 265 bars close at 17:00 ET (52 Fridays; expected 265 bars): 0 without k1 = 0 and the right type
  [S6_NQ240] 265 bars contain the 16:00 CT halt start (52 Fridays): 0 without k1 = 0 and the right type; other bars with k1 = 0: 0 (need 0)
  fixtures: PASS
  [S6_NQ240 vs ref_s6_sessions_NQ_4h] exit 0: VERDICT: MATCH (11459 values in 7 columns)
B5: PASS
B6 · non-CME futures (EUREX symbol info): no template, so no break plan and no thin window; CME runs have one
  [S6_NQ5_eurex] 1500 bars, symbol EUREX:FDAX1!: non-na break values 0 (need 0), thinWin bars 0 (need 0)
  [S6_NQ5] CME template: thinWin bars 721, bars with a break in the plan 3613 (both need > 0)
  [S6_NQ60] CME template: thinWin bars 266, bars with a break in the plan 6271 (both need > 0)
B6: PASS
B7 · event fixtures (bad: n 1 read, m 2 rejected; three events: the hand-derived decision / entry / horizon bars and STALE; R-30 parser: n 200, m 6)
  [s6_events_r30] reference parse_events: kept 200, rejected 6 (over the cap 5); hand count 200, 6
  [S6_ES5_evbad] evParsed 1 on 16786 of 16786 bars, evRejected 2 on 16786 of 16786
  [S6_ES5_ev3] evParsed 3 on 16786 of 16786 bars, evRejected 0 on 16786 of 16786
  [S6_NQ60_ltf_ev3] evParsed 3 on 6271 of 6271 bars, evRejected 0 on 6271 of 6271
  [S6_ES5] evParsed 0 on 8000 of 8000 bars, evRejected 0 on 8000 of 8000
  [S6_ES5_evr30] evParsed 200 on 300 of 300 bars, evRejected 6 on 300 of 300
  [S6_ES5_evbad] bars from 2026-02-12 with an event code: 0 (need 0); bars with a code before: 70
  [S6_ES5_ev3] vs s6_events3.expected.json tf 5: evDecision 0 mismatches (39 marked bars), evEntry1 0 mismatches (39 marked bars), evEntry2 0 mismatches (39 marked bars), evInH 0 mismatches (180 marked bars); evList 0 mismatches
  [S6_NQ60_ltf_ev3] vs s6_events3.expected.json tf 60: evDecision 0 mismatches (7 marked bars), evEntry1 0 mismatches (7 marked bars), evEntry2 0 mismatches (7 marked bars), evInH 0 mismatches (174 marked bars); evList 0 mismatches
B7: PASS
B8 · DST weeks: sessIn parity per switch week (from the B2 runs; Sunday evening to Saturday)
  [S6_NQ60] 2025-03-30: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2025-10-26: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2025-11-02: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2026-03-08: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2026-03-29: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]
  [S6_ES5_ev3] 2026-03-08: 1380 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2026-03-29: 1380 bars, 0 mismatches, values [0, 1, 2, 4, 8]
B8: PASS
B9 · regression: PARITY S2 DOL Price = DOL Price on S6 (gated); DOL Price against S5 (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S5 2333 bars differ (first 16); ledger hit rate S6 0.8037974683544303, S5 0.7684587813620072
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S5 252 bars differ (first 13); ledger hit rate S6 0.6958066808813077, S5 0.6951219512195121
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S5 1563 bars differ (first 80); ledger hit rate S6 0.6480286738351254, S5 0.6347626339969372
B9: PASS
B10 · provider bookkeeping: missing timeframes and unknown tickers (0 required)
  [S6_NQ60] missing_timeframes [], unknown_tickers []
  [S6_ES5] missing_timeframes [], unknown_tickers []
  [S6_BTC60] missing_timeframes [], unknown_tickers []
  [S6_NQ60_ltf_ev3] missing_timeframes [], unknown_tickers []
  [S6_ES5_ev3] missing_timeframes [], unknown_tickers []
  [S6_NQ5] missing_timeframes [], unknown_tickers []
  [S6_ES5_evbad] missing_timeframes [], unknown_tickers []
  [S6_NQ5_eurex] missing_timeframes [], unknown_tickers []
  [S6_ES5_evr30] missing_timeframes [], unknown_tickers []
  [S6_NQ240] missing_timeframes [], unknown_tickers []
  [S6_ES5_opt] missing_timeframes [], unknown_tickers []
  [S6_NQ60_opt] missing_timeframes [], unknown_tickers []
B10: PASS
B11 · PineTS ms/bar, S6 against S5 (reported, not gated; S6's 1h runs also build the R7 intrabars)
  [NQ60] S6 8.13 ms/bar (6271 bars, 50986 ms); S5 3.80 ms/bar (6271 bars, 23848 ms)
  [ES5] S6 7.02 ms/bar (8000 bars, 56180 ms); S5 3.32 ms/bar (8000 bars, 26564 ms)
  [BTC60] S6 8.66 ms/bar (8000 bars, 69266 ms); S5 3.41 ms/bar (8000 bars, 27249 ms)
B11: REPORTED
B12 · validator: 0 errors and no new error or warning against S5
  S5: 0 errors, 1 warnings; lints 0/0/7
  S6: 0 errors, 1 warnings; lints 0/0/7
B12: PASS
B13 · R7 object form (R-29): object vs scalar intrabars on NQ 1h with and without --lower; S6 without --lower vs the reference
  [S6_R7P_low] 6271 bars: equal intrabar counts on 6271, differing h / l / t 0, bars with intrabars 1401, runtime warnings 0, missing timeframes []
  [S6_R7P_nolow] 6271 bars: equal intrabar counts on 6271, differing h / l / t 0, bars with intrabars 0, runtime warnings 0, missing timeframes ["30"]
  probe: PASS
  [S6_NQ60_nolow vs ref_s6_sessions_NQ_1h] exit 0: VERDICT: MATCH (94065 values in 15 columns)
B13: PASS
B14 · custom session and opening range (OFF by default): ES 5m vs the reference's session_levels; NQ 1h + R7 EXACT vs NQ_5m
  [S6_ES5_opt] sessIn: 0 mismatches on 8000 bars (8000 reference values)
  [S6_ES5_opt] sessFinCode: 0 mismatches on 8000 bars (173 reference values)
  [S6_ES5_opt] sessFinHx: 0 mismatches on 8000 bars (173 reference values)
  [S6_ES5_opt] sessFinLx: 0 mismatches on 8000 bars (173 reference values)
  [S6_ES5_opt] finalised: custom 28, OR30 29 (reference instances {'asia': 29, 'cust': 29, 'london': 29, 'nyam': 30, 'nypm': 29, 'or30': 29})
  [S6_NQ60_opt] custom 0000-0400 Asia/Kolkata: 271 finalised (methods {0: 210, 1: 61}); EXACT from 2026-01-21 equal to the NQ_5m bars inside the instance: 54/54
  [S6_NQ60_opt] OR15: 60 finalised (methods {1: 60}); EXACT from 2026-01-21 equal to the NQ_5m bars inside the instance: 60/60
B14: PASS
B15 · HOLE (R-25), tdIdx (R-14) and the FX / Equity templates, on the test copy out/S6_tc.pine (evParsed / evRejected plots replaced)
  [S6_TC_NQ60 vs ref_s6_sessions_NQ_1h_ltf] exit 0: VERDICT: MATCH (50168 values in 8 columns)
  [S6_TC_BTC60 vs ref_s6_sessions_BTC_1h_b8000_ltf] exit 0: VERDICT: MATCH (64000 values in 8 columns)
  [S6_TC_EUREX vs ref_s6_sessions_NQ_5m_b1500_eurex] exit 0: VERDICT: MATCH (10500 values in 7 columns)
  [S6_TC_NQ60_fx vs ref_s6_sessions_NQ_1h_ltf_fx] exit 0: VERDICT: MATCH (50168 values in 8 columns)
  [S6_TC_NQ60_eq vs ref_s6_sessions_NQ_1h_ltf_eq] exit 0: VERDICT: MATCH (50168 values in 8 columns)
  [S6_TC_NQ60] template CME: tdIdx 0 mismatches on 6271 bars (steps between bars {0: 5994, 1: 273, 2: 3}); HOLE bars 5 (reference 5)
  [S6_TC_BTC60] template CRYPTO: tdIdx 0 mismatches on 8000 bars (steps between bars {0: 7666, 1: 333}); HOLE bars 0 (reference 0)
  [S6_TC_EUREX] template None: tdIdx 0 mismatches on 1500 bars (steps between bars {0: 1492, 1: 6, 2: 1}); HOLE bars 1 (reference 1)
  [S6_TC_NQ60_fx] template FX: tdIdx 0 mismatches on 6271 bars (steps between bars {0: 5994, 1: 273, 2: 3}); HOLE bars 12 (reference 12)
  [S6_TC_NQ60_eq] template EQUITY: tdIdx 0 mismatches on 6271 bars (steps between bars {0: 5994, 1: 274, 2: 2}); HOLE bars 5 (reference 5)
B15: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
- `apex/validation/data/NQ_5m.csv.gz` sha256 `7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5`
- `apex/validation/data/BTC_15m.csv.gz` sha256 `f2560b145909d201bff3f15fd6172fb1457c7df354412f621ef4e1e2babf9417`
- `apex/validation/data/GC_5m.csv.gz` sha256 `cad66268742c24be606ed263970c60579f27a4992f48de36badb82b783217e1a`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S6.pine` sha256 `3649d830227844166b0705b19519c4c385d5068d71114a9238fa948324aea4e3`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S6 GATE: PASS**

## S6 step writer notes · 2026-12-06

**Record of S6:** the gate entry of 2026-12-06T19:52:02Z above (file and snapshot sha256 `3649d830…`, `behavioural/S6.sh`
sha256 `6b9eb1c2…`). The first S6 writer was stopped by the usage limit (orchestrator NOTE, 19:16 UTC); its partial
edits were swept into the sync commits as work in progress (not a step commit). The resumed writer verified them
(the partial file already matched `ref_s6_sessions.py` on the B2 runs), added the missing scope below and applied the
S6 FOLLOW-UP rulings (R-25..R-30, R-14, R-42, R-29) directly, since the card predates them. The S6 commit completes
the step; the diff and the gate are against `snapshots/S5.pine` (+717 / −104 lines). `indicators/dol_engine.pine`
was not edited. The split point (S6a sessions | S6b breaks + events) was not needed.

### Scope delivered (S6 card, as ruled in ARCH §20.2)
1. **M12 home-zone sessions (§09, §13 E1):** Asia 0900-1300 Asia/Tokyo, London 0700-1000 Europe/London, NY AM
   0930-1200 and NY PM 1330-1600 America/New_York (inputs `sessAsia`, `sessLdn`, `sessNyAm`, `sessNyPm`), a custom
   session (`useCustS` OFF, `sessCust`, its own zone `tzCust`) and the opening range OR15 / OR30 (`orIn`, "Off" by
   default; DOL T5, OPTIONAL-OFF). Bounds per local date via `timestamp(zone, y, m, d, hh, mm)` (`f_sessOn`); an
   instance whose bounds on the bar's open date have already ended is re-read on the date of `time_close − 1`
   (`f_sessBounds`), so a session that starts at local midnight is found by the bar that opens before it. Sessions
   run on intraday charts up to 1h (`SESS_MAXSEC`, R-11).
2. **Exactness per bar (F-23, R-30):** a bar that straddles S or E makes the instance non-exact unless R7 intrabars
   resolve it (EXACT via R7); otherwise APPROX. `M12State` holds per session the running H/L, the method (`hM`:
   `SM_*`), and the finalisation fields (`fin`, `finH`, `finL`, `finCode`). An instance finalises at the close of
   the first bar with `time_close` ≥ E (fixes v2's one-bar lag); an empty instance finalises nothing; two finalising
   on one bar both finalise (R-30).
3. **R7 (§08, ARCH §16.1, R-29):** one `request.security_lower_tf(syminfo.tickerid, ltfTf, R7Bar.new(high, low,
   time), ignore_invalid_timeframe = true)`; `ltfTf` = the gcd of 60, the chart TF and every session boundary in use,
   the opening-range end included (`sessGrid`). Requests stay 8; tuple elements 60 of 60 with R7 counted as 3.
4. **Template map (R-30):** futures on a CME / CBOT / COMEX / NYMEX prefix → CME (`isCmeFut`); other futures none;
   forex FX; crypto CRYPTO; stock / fund / dr / index EQUITY; else none. "Session Template" input (Auto by default)
   overrides it. `noTpl` exposes "no template" (R-42; S13's M22 reads it).
5. **slotIdx** (30-minute home-zone slots, 60 on 1h; na above 1h and with no template, R-28) and **thinWin**
   (16:00-18:00 ET, CME only).
6. **Scheduled-break plan (F-24, R-26, R-27):** the CME daily halt, weekends, the FX weekend and the equity
   overnight; crypto none; no template na. A break belongs to the plan iff B_e ≥ `time_close` and B_s < the horizon
   end (one in progress gets k = 0); k_b = max(0, ⌈(T_b − T_e − D_b)/Δ⌉) in trading time; at most 3 listed
   (`brkK`, `brkType`, `brkN`, `brkK1-3`, `brkT`). The horizon is `hPlan` = 60 bars (20 on 15-30m), interim until
   S10's H.
7. **HOLE (R-25):** M01's `holeBar` (S3: the raw gap > 4 h) is now the gap before the bar net of the template's
   scheduled breaks (`f_brkOverlap`, exact overlap) > 4 h; with no template or crypto every > 4 h gap. Holidays and
   early closes are HOLEs. It feeds M01's integrity ring (`integFlag`) as before.
8. **tdIdx (R-14):** `f_tdIdx` = the weekday count of the New York date after the day roll (CME + 6 h, FX + 7 h,
   equity 0; Saturday and Sunday count as the next Monday); crypto and no template: the UTC date (days since 1970).
   S10's M17 reads it for RC_FRESH.
9. **M14 events (§08, §09):** `input.text_area` parsed once on `barstate.isfirst`: lines trimmed, inner spaces
   collapsed, tier case-insensitive (A-FOMC / A / B); a line that does not parse, has another tier, or is a valid line
   beyond the 200 cap is rejected and counted (R-30). Windows A-FOMC 5/120, A 5/45, B 2/15 min; POOR on
   [e − pre, e + 15); `evDecision`, `evEntry1`, `evEntry2`, `evInH` ((tc, tc + H·Δ]); list state OK / EMPTY / STALE
   (STALE iff every listed e < the bar's open time). "events: n read, m rejected" is carried as `evParsed` /
   `evRejected` (shown by the S18 table).
10. **Removed:** v2's session inputs `sessAs`, `sessLo`, `sessNA`, the single `tz` input and `f_sessTrack`.
- **Inputs:** 57 → 63 (−4: `sessAs`, `sessLo`, `sessNA`, `tz`; +10: `evText`, `sessTplIn`, `sessAsia`, `sessLdn`,
  `sessNyAm`, `sessNyPm`, `useCustS`, `sessCust`, `tzCust`, `orIn`). **Plots:** 38 of 64 (RC-PLOT), 31 of the 31 transient.
- **Transient parity plots added** (15): "PARITY S6 sessIn / sessFinCode / slotIdx / thinWin / brkN / brkK1 / brkK2 /
  brkK3 / brkT / ev / evList [L3]" and "PARITY S6 sessFinHx / sessFinLx / evParsed / evRejected [L1]".
- **Transient parity plots retired** (13, to stay within the 31-plot transient cap): the 11 "PARITY S4 …" plots (PDH,
  PDL, PWH, PWL, new D, new W, new HTF, new STF, HTF row, STF row, EXE row) and "PARITY S5 Ac / neff [L4]". Their
  gates passed at S4 / S5 (this log); behavioural/S4.sh and S5.sh B5 read those plots from `apex/APEX_ULTIMATE.pine`,
  so they no longer pass on the S6 file; their evidence is the recorded S4 / S5 gates.
- **New test files:** `behavioural/S6.sh`, `probes/s6_r7_probe.pine` (B13).

### Decisions
1. **The opening range is a session (id 6, `SRC_OR` = 11 in the level registry)** that enters the registry only when
   EXACT (method ≥ `SM_LTF`); the four home-zone sessions and the custom session (`SRC_CUSTOM` = 10) enter under
   `useSess`.
2. **Midnight-starting instances:** `f_sessBounds` re-reads the bounds on the local date of `time_close − 1` when the
   open-date instance has already ended, so a 1h bar that opens before local midnight (23:30 IST) finds the
   0000-0400 instance it overlaps (found while building B14 on NQ 1h with a custom 0000-0400 Asia/Kolkata session;
   the four default sessions never start at midnight).
3. **tdIdx reading of R-14:** R-14 names a trading-day index without a formula. S6 reads it as the weekday count of
   the trading date (the CME / FX day rolls at 18:00 / 17:00 ET), so the step from Friday to Monday is 1 and the
   previous trading day is always tdIdx − 1; a holiday still counts as a day (holidays are not predicted, as in the
   break calendar). Stated at §04 `f_tdIdx`; S10's reviewer should confirm it against RC_FRESH's use.
4. **HOLE shortcut:** a gap longer than 8 days is a HOLE without the overlap scan (no scheduled break pattern covers
   it); exact otherwise.
5. **`hPlan` interim** (60 bars, 20 on 15-30m) until S10 provides H.

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · break membership** (card: "starts at or after `time_close`"): ARCH §20.2 R-26, B_e ≥ `time_close` and
  B_s < the horizon end; a break in progress counts with k = 0. B5's NQ 4h fixture checks it.
- **D2 · k_j** (card: calendar ⌈(T_b − T_e)/Δ⌉): R-27, trading time (minus the scheduled breaks before it).
- **D3 · R7 tuple form** (card, ARCH §16.1 "[high, low, time]"): withdrawn by R-29; the object form
  `R7Bar.new(high, low, time)`. B13 checks it against the scalar form on NQ 1h.
- **D4 · STALE "in the past"** (card): R-30, every listed e < the bar's open time.
- **D5 · over-cap lines** (card: "≤ 200 pairs"): R-30, valid lines beyond 200 are rejected and counted.
- **D6 · slotIdx with no template** (card silent): R-28, na.
- **D7 · Card interface names** `sessH/L` and `evState*`: `M12State.hH / hL / hM` and `finH / finL / finCode`;
  `evDecision`, `evEntry1`, `evEntry2`, `evInH`, `evList`.
- **D8 · Card line references** (L120-122, L234-241, L898-902) are DOL v2's; mapped to the S5 file by identifier.

### Harness findings
- **L-REQ counts the object-form R7 call as 1 tuple element** (`lint_apex.sh`: 8 requests, 58 of 60 elements) where
  the §08 budget comment and S5 counted the tuple form as 3. The conservative count (3 for R7) stays 60 of 60.
- **PineTS cost:** S6 takes about 2.1 times S5's PineTS time per bar on the G4 runs (NQ 1h 8.13 vs 3.80 ms/bar, ES 5m
  7.02 vs 3.32, BTC 1h 8.66 vs 3.41; the three G4 runs share the machine). ES 5m (no `--lower`) shows the same ratio as
  the R7 runs. Not profiled; one candidate for a per-day cache, if the TradingView Profiler binds (S20 / P6-R1), is
  the per-bar session bounds (`timestamp()` with a zone, up to 6 sessions). Not a TradingView figure.
- **Without `--lower`** PineTS lists the R7 timeframe as missing (`["30"]` on NQ 1h) and runs clean with empty intrabar
  arrays: every straddled instance is APPROX (B13: equal to the reference without R7 on 15 columns). B10 therefore
  checks only the runs that are given their intrabars.
- **The B15 test copy:** the transient plot budget is full (31 of 31), so `tdIdx` and `holeBar` are checked on a copy
  whose `evParsed` / `evRejected` plots are replaced (exactly 2 changed lines, checked by the script).

### Left for later steps (exported or computed, no consumer yet; owner in brackets)
- `brkK`, `brkType`, `brkN`, `noTpl` [S13 M22 survival N(k), gap risk, tradeState INCOMPLETE]; `thinWin` [S9 thin
  flag, S13 thin multiplier]; `slotIdx` [S9 M09 TR slot table, M10 RVOL]; `tdIdx` [S10 M17 RC_FRESH]; `evDecision`,
  `evEntry1`, `evEntry2`, `evInH`, `evList` [S13 tier-A/B checks on the decision and entry bars]; `evParsed`,
  `evRejected` [S18 table "events: n read, m rejected"]; `hPlan` → H [S10].
- The 31 transient PARITY plots [S20].

### Acceptance evidence (S6 card)
- **G1-G5, B and G6:** PASS (gate entry above, 19:52-20:04 UTC). A dry run before it (19:30 UTC) passed G1-G4 and was
  stopped by its own 10-minute background limit during G5; `behavioural/S6.sh` alone then passed B1-B15 on the same
  file (5 min).
  - G1: validator 0 errors, 1 warning (`nextId`, inherited); APX lints 0 errors, 0 warnings, 7 info.
  - G2: pynescript parsed all 175 changed chunks against `snapshots/S5.pine`.
  - G3: L-PCT, L-LBI, L-TIME, L-REQ clean (8 requests; 58 of 60 tuple elements as counted, see Harness findings);
    RC-PLOT 38 of 64, 31 of 31 transient; RC-GLOB, RC-HIST, RC-DRAW clean; RC-COLL 0 blocking (21 inherited lines
    reported; the new arrays state their caps).
  - G4: "DOL Price" non-na on 100.00 / 99.91 / 97.81 % of the bars after bar 513 (NQ 1h with R7 / ES 5m / BTC 1h with
    R7); 0 runtime warnings, 0 missing timeframes, 0 unknown tickers.
  - G5 (signals DOL Price, the 15 S5 plots and the 15 S6 plots, i.e. the card's session-level plots): IDENTICAL at all
    6 cuts on NQ 1h (5771-6195, with NQ_5m intrabars) and GC 1h (587-1011, with GC_5m intrabars); self-test 12/12 on
    both.
- **B1 (static):** the 5 v2 identifiers S6 removes are gone (each existed in S5); 13 `timestamp()` calls, all with an
  IANA zone first; no `time_tradingday` / `session.isfirstbar` / `session.islastbar`; §09 holds the session series;
  the event arrays are `var` arrays in §08 parsed once under `barstate.isfirst`, cap 200; the R7 array is read only in
  §13; 15 constants with the card's values (N_SESS 6, OR_START 570); `orIn` "Off", custom session OFF; the gcd line
  includes the opening-range bounds; 32 interfaces defined; R-26 and R-30 in the code.
- **B2 (card: parity with the E8-method reference):** `ref_s6_sessions.py` (sha256 `81b5dad8…`, defaults `ahead_rule`
  "end", `over_cap` "reject", `k_rule` "trading"), exact on every bar after the sidecar warm-up, 15 columns: MATCH on
  NQ 1h with R7 (94,065 values), ES 5m first 8,000 (119,961), BTC 1h first 8,000 with R7 (120,000), NQ 1h with the
  three-event fixture (94,065), ES 5m all bars with it (251,751), NQ 5m all bars (251,766), ES 5m with the bad fixture
  (251,751); the EUREX run on sessIn, thinWin and the break plan (10,500 in 7 columns).
- **B3 (card: E8 truth):** every EXACT instance of the reference equals the 1m truth: NQ 1h asia 61/61, london 61/61,
  NY AM 60/60 and NY PM 60/60 (all 120 NY instances EXACT through R7); ES 5m first 8,000 29/29/29/28; ES 5m all bars
  61/61/60/60.
- **B4 (card: gap rule ≥ 99 %):** on the Pine's brkK1 (NQ 1h): 276 days, 264 matched, 11 holidays / early closes listed
  (2025-05-26 … 2026-04-03), share 0.9962; one unlisted failing day (2026-03-18); 0 bars where the Pine and the
  reference disagree on a break right after the bar.
- **B5 (card: boundary fixture; R-26 fixture):** NQ 5m 60 of 60 bars closing at 17:00 ET and NQ 1h 265 of 265 have
  k1 = 0 with the halt (Mon-Thu) or the weekend (Fri, 11 / 52); NQ 4h: 265 of 265 bars that contain the 16:00 CT halt
  start list it first with k = 0 (52 Fridays with the weekend), no other bar has k1 = 0; NQ 4h equals the reference on
  slotIdx, thinWin and the break plan (11,459 values).
- **B6 (card: non-CME futures):** EUREX symbol info, NQ 5m first 1,500: 0 non-na break values and 0 thinWin bars (no
  template; S13 reads `noTpl` for gap risk INCOMPLETE); the CME runs have thinWin on 721 (NQ 5m) / 266 (NQ 1h) bars.
- **B7 (card: event fixtures):** the bad fixture reads n = 1, m = 2 on every bar and applies no window for the two
  rejected lines (0 bars with an event code from 2026-02-12, where they fall; 70 around the valid event); the three-event fixture n = 3, m = 0, and evDecision / evEntry1 / evEntry2 / evInH / evList equal the
  hand-derived expected file on ES 5m (39 / 39 / 39 / 180 marked bars) and NQ 1h (7 / 7 / 7 / 174), 0 mismatches; the
  R-30 parser fixture reads n = 200, m = 6 (5 over the cap + 1 tab), as the reference's `parse_events`.
- **B8 (card: DST weeks):** sessIn parity per switch week, 0 mismatches: NQ 1h 2025-03-30, 2025-10-26, 2025-11-02,
  2026-03-08, 2026-03-29 (115 bars each); ES 5m 2026-03-08, 2026-03-29 (1,380 bars each).
- **B9:** "PARITY S2 DOL Price" = "DOL Price" on every bar (NQ / ES / BTC). DOL Price against S5 differs on 2,333 /
  252 / 1,563 bars (first at bars 16 / 13 / 80); with `useSess` off, S5 and S6 give the same DOL Price on all 6,271
  NQ 1h bars (checked after the gate), so on NQ 1h the differences come from the session levels (moved to their
  containing bar, NY PM added). Ledger hit rate [R] S6 0.8038 / 0.6958 / 0.6480 (S5 0.7685 / 0.6951 / 0.6348); not a
  quality claim.
- **B10:** 0 missing timeframes and 0 unknown tickers on the 12 runs that are given their intrabars.
- **B11 (PineTS, machine-dependent):** see Harness findings.
- **B12:** validator 0 errors, no new error or warning against S5.
- **B13 (R-29):** the object-form probe equals the three scalar calls on every NQ 1h bar (6,271 bars, 1,401 with
  intrabars; 0 differing h / l / t; 0 runtime warnings), and runs clean without `--lower` (0 intrabars); the S6 file
  without `--lower` equals the reference without R7 (94,065 values in 15 columns).
- **B14 (OFF-by-default sessions):** ES 5m with OR30 and a custom 0000-0400 Asia/Kolkata session: sessIn,
  sessFinCode, sessFinHx and sessFinLx equal `session_levels` with the two extra definitions on all 8,000 bars (173
  finalising bars; custom 28, OR30 29 codes); NQ 1h with R7, OR15 and the custom session: OR15 60 finalised, all
  EXACT through R7 (without intrabars a 1h bar holds no OR15 bar open, so the instance is empty and finalises nothing),
  60 / 60 equal to the NQ_5m bars inside the instance from 2026-01-21; custom 271 finalised (61 EXACT through R7,
  210 APPROX), 54 / 54 EXACT ones from 2026-01-21 equal.
- **B15 (R-25, R-14, R-28):** HOLE equals the reference on NQ 1h CME (5 bars), BTC 1h crypto (0), EUREX no template
  (1), NQ 1h under FX (12) and Equity (5); tdIdx equals the R-14 reading on every bar of the five runs; under FX and
  Equity slotIdx, thinWin and the break plan equal the reference (50,168 values in 8 columns each).
- **NOT RUN:** TradingView compile, Bar Replay, realtime alerts, Profiler (OFFLINE_TOOLCHAIN §6).

## S6 gate · 2026-12-06T20:22:36Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe` (3406 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S5.pine` sha256 `8150d5d2ede57aae3147987b74060d0c4aa8f7a8d3c4b8655faf4d5fe894d006`
- git HEAD `112cd14`; config line (gate_steps.conf): `S6|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `8935639f6f80c99a02639ce822fa4576d4054714aad9a4f86a15477d9bbee9bc`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 1 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
        [WARN] validator S3 L2780: [S3] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop adds to it aga
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S5.pine`)
```
OK c148_L305
OK c149_L310
OK c150_L311
OK c151_L312
OK c152_L313
OK c153_L314
OK c154_L315
OK c155_L316
OK c156_L320
OK c157_L324
OK c158_L328
OK c159_L329
OK c160_L330
OK c161_L333
OK c162_L336
OK c163_L337
OK c164_L341
OK c165_L342
OK c166_L343
OK c167_L344
OK c168_L345
OK c169_L346
OK c170_L347
OK c171_L350
OK c172_L351
OK c173_L352
OK c174_L353
OK c175_L354
OK c176_L355
OK c177_L356
OK c178_L357
OK c179_L358
OK c180_L359
OK c181_L361
OK c195_L382
OK c218_L438
OK c219_L441
OK c220_L443
OK c248_L499
OK c249_L503
OK c250_L509
OK c251_L511
OK c252_L512
OK c253_L513
OK c254_L514
OK c255_L515
OK c256_L517
OK c257_L518
OK c283_L559
OK c284_L562
OK c285_L566
OK c286_L567
OK c287_L568
OK c288_L569
OK c289_L570
OK c290_L578
OK c291_L580
OK c292_L582
OK c306_L702
OK c307_L710
OK c308_L718
OK c332_L950
OK c333_L967
OK c334_L982
OK c342_L1037
OK c343_L1045
OK c344_L1064
OK c345_L1074
OK c346_L1079
OK c347_L1094
OK c348_L1104
OK c349_L1113
OK c350_L1125
OK c351_L1164
OK c352_L1218
OK c353_L1230
OK c354_L1235
OK c355_L1237
OK c356_L1244
OK c357_L1258
OK c358_L1271
OK c375_L1553
OK c387_L1615
OK c389_L1622
OK c390_L1623
OK c400_L1642
OK c412_L1684
OK c413_L1689
OK c414_L1690
OK c415_L1691
OK c416_L1692
OK c417_L1693
OK c418_L1694
OK c419_L1695
OK c420_L1697
OK c421_L1698
OK c422_L1700
OK c423_L1707
OK c424_L1708
OK c425_L1709
OK c426_L1710
OK c427_L1712
OK c459_L1764
OK c460_L1774
OK c461_L1775
OK c462_L1776
OK c463_L1777
OK c464_L1778
OK c465_L1821
OK c466_L1823
OK c467_L1825
OK c468_L1831
OK c469_L1832
OK c470_L1833
OK c471_L1834
OK c472_L1835
OK c473_L1836
OK c474_L1837
OK c475_L1842
OK c476_L1843
OK c477_L1844
OK c478_L1847
OK c479_L1848
OK c480_L1855
OK c481_L1856
OK c482_L1858
OK c483_L1859
OK c484_L1860
OK c485_L1861
OK c486_L1862
OK c487_L1863
OK c488_L1864
OK c489_L1865
OK c490_L1866
OK c491_L1867
OK c492_L1868
OK c493_L1875
OK c494_L1876
OK c495_L1877
OK c496_L1878
OK c497_L1879
OK c498_L1880
OK c499_L1882
OK c540_L1953
OK c547_L1972
OK c548_L1974
OK c584_L2019
OK c585_L2029
OK c586_L2048
OK c587_L2057
OK c588_L2074
OK c624_L2614
OK c625_L2627
OK c626_L2628
OK c627_L2639
OK c658_L3356
OK c659_L3364
OK c674_L3383
OK c675_L3390
OK c676_L3391
OK c677_L3392
OK c678_L3393
OK c679_L3394
OK c680_L3395
OK c681_L3396
OK c682_L3397
OK c683_L3398
OK c684_L3399
OK c685_L3400
OK c686_L3401
OK c687_L3402
OK c688_L3403
OK c689_L3404
OK c690_L3405
OK c691_L3406
SUMMARY: 175 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S6) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S6 schedule)
  section markers: present | statements: 2355 | request.* calls: 8 (8 unique; 58 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    1 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT    9 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 1 finding(s)
  L377: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
--- L-TAG (REPORT): 9 finding(s), first 8 shown
  L2483: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src), style = label.styl...
  L3202: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src) + (activeLv.side == 1 ? " ▲ "...
  L3205: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L3207: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L3278: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L3297: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L3352: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L3356: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1677: expression f_ctxH(HTF_P, fvgMin, dispMult) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1678: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1679: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S6)
  section markers: present | logical lines: 2355 | functions/methods: 88 (5 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_changedT) | globals: 606
  diff-aware blocking: on, 717 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S5.pine
  plot counts: 38 of 64 (38 calls; 0 with a series colour) | transient parity plots: 31 of 31 :: PARITY S2 DOL Price, PARITY S5 pvH3 [L3], PARITY S5 pvL3 [L3], PARITY S5 pvH5 [L3], PARITY S5 pvL5 [L3], PARITY S5 brkI3 [L3], PARITY S5 lvlI3 [L3], PARITY S5 brkS5 [L3], PARITY S5 lvlS5 [L3], PARITY S5 sStr [L4], PARITY S5 protH [L3], PARITY S5 protL [L3], PARITY S5 trState [L4], PARITY S5 rc [L3], PARITY S5 boxTop [L3], PARITY S5 boxBot [L3], PARITY S6 sessIn [L3], PARITY S6 sessFinHx [L1], PARITY S6 sessFinLx [L1], PARITY S6 sessFinCode [L3], PARITY S6 slotIdx [L3], PARITY S6 thinWin [L3], PARITY S6 brkN [L3], PARITY S6 brkK1 [L3], PARITY S6 brkK2 [L3], PARITY S6 brkK3 [L3], PARITY S6 brkT [L3], PARITY S6 ev [L3], PARITY S6 evList [L3], PARITY S6 evParsed [L1], PARITY S6 evRejected [L1]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    21 finding(s): 0 blocking, 21 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 21 finding(s), first 8 shown (blocking first)
  L1976 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> pool   = array.new<Level>()
  L1977 [report]: array.new without a stated maximum ("// cap N")
        > var array<Ext>   extReg = array.new<Ext>()
  L1978 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L1979 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L1980 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L1983 [report]: array.new without a stated maximum ("// cap N")
        > var array<Level> hfReg  = array.new<Level>()
  L1984 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L1985 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
plot rows: L3209 alertcondition=1, L3210 alertcondition=1, L3211 alertcondition=1, L3352 plot=1, L3354 plot=1, L3355 plot=1, L3356 plot=1, L3364 plot=1, L3369 plot=1, L3370 plot=1, L3371 plot=1, L3372 plot=1, L3373 plot=1, L3374 plot=1, L3375 plot=1, L3376 plot=1, L3377 plot=1, L3378 plot=1, L3379 plot=1, L3380 plot=1, L3381 plot=1, L3382 plot=1, L3383 plot=1, L3392 plot=1, L3393 plot=1, L3394 plot=1, L3395 plot=1, L3396 plot=1, L3397 plot=1, L3398 plot=1, L3399 plot=1, L3400 plot=1, L3401 plot=1, L3402 plot=1, L3403 plot=1, L3404 plot=1, L3405 plot=1, L3406 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 47617 ms | 35 plots | 7256 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6256, DOL Dist ATR [L2]:6256, Ledger hit rate [R]:5970, Swept DOL Price:1003, PARITY S2 DOL Price:6256, PARITY S5 pvH3 [L3]:570, PARITY S5 pvL3 [L3]:588, PARITY S5 pvH5 [L3]:361, PARITY S5 pvL5 [L3]:367, PARITY S5 brkI3 [L3]:6271, PARITY S5 lvlI3 [L3]:456, PARITY S5 brkS5 [L3]:6271, PARITY S5 lvlS5 [L3]:195, PARITY S5 sStr [L4]:6271, PARITY S5 protH [L3]:2839, PARITY S5 protL [L3]:3392, PARITY S5 trState [L4]:5751, PARITY S5 rc [L3]:6271, PARITY S5 boxTop [L3]:4251, PARITY S5 boxBot [L3]:4251, PARITY S6 sessIn [L3]:6271, PARITY S6 sessFinHx [L1]:669, PARITY S6 sessFinLx [L1]:669, PARITY S6 sessFinCode [L3]:1087, PARITY S6 slotIdx [L3]:6271, PARITY S6 thinWin [L3]:6271, PARITY S6 brkN [L3]:6271, PARITY S6 brkK1 [L3]:6271, PARITY S6 brkK2 [L3]:6271, PARITY S6 brkK3 [L3]:3800, PARITY S6 brkT [L3]:6271, PARITY S6 ev [L3]:6271, PARITY S6 evList [L3]:6271, PARITY S6 evParsed [L1]:6271, PARITY S6 evRejected [L1]:6271
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 47617 ms = 7.59 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 7256 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 941/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 515/5758 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 539/5758 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 334/5758 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 342/5758 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 412/5758 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 184/5758 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 2653/5758 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3105/5758 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 5751/5758 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 3913/5758 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 998/5758 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 3488/5758 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 51142 ms | 35 plots | 7390 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7973, DOL Dist ATR [L2]:7973, Ledger hit rate [R]:7690, Swept DOL Price:849, PARITY S2 DOL Price:7973, PARITY S5 pvH3 [L3]:761, PARITY S5 pvL3 [L3]:750, PARITY S5 pvH5 [L3]:488, PARITY S5 pvL5 [L3]:467, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:579, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:152, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:4403, PARITY S5 protL [L3]:3580, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:5794, PARITY S5 boxBot [L3]:5794, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:116, PARITY S6 sessFinLx [L1]:116, PARITY S6 sessFinCode [L3]:116, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:1723, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 51142 ms = 6.39 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 7390 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7480/7487 bars after warm-up (99.91 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7480/7487 bars after warm-up (99.91 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 805/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 712/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 704/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 461/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 436/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 544/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 140/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 4294/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 3193/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 5435/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 1603/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 66141 ms | 35 plots | 6728 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7695, DOL Dist ATR [L2]:7695, Ledger hit rate [R]:7699, Swept DOL Price:566, PARITY S2 DOL Price:7695, PARITY S5 pvH3 [L3]:680, PARITY S5 pvL3 [L3]:714, PARITY S5 pvH5 [L3]:469, PARITY S5 pvL5 [L3]:477, PARITY S5 brkI3 [L3]:8000, PARITY S5 lvlI3 [L3]:591, PARITY S5 brkS5 [L3]:8000, PARITY S5 lvlS5 [L3]:93, PARITY S5 sStr [L4]:8000, PARITY S5 protH [L3]:6506, PARITY S5 protL [L3]:1472, PARITY S5 trState [L4]:7480, PARITY S5 rc [L3]:8000, PARITY S5 boxTop [L3]:6725, PARITY S5 boxBot [L3]:6725, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:1333, PARITY S6 sessFinLx [L1]:1333, PARITY S6 sessFinCode [L3]:1333, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:0, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 66141 ms = 8.27 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 6728 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7323/7487 bars after warm-up (97.81 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7323/7487 bars after warm-up (97.81 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 554/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7323/7487 after warm-up
  info  plot "PARITY S5 pvH3 [L3]" (not core): non-na 654/7487 after warm-up
  info  plot "PARITY S5 pvL3 [L3]" (not core): non-na 692/7487 after warm-up
  info  plot "PARITY S5 pvH5 [L3]" (not core): non-na 446/7487 after warm-up
  info  plot "PARITY S5 pvL5 [L3]" (not core): non-na 460/7487 after warm-up
  info  plot "PARITY S5 brkI3 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlI3 [L3]" (not core): non-na 563/7487 after warm-up
  info  plot "PARITY S5 brkS5 [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 lvlS5 [L3]" (not core): non-na 74/7487 after warm-up
  info  plot "PARITY S5 sStr [L4]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 protH [L3]" (not core): non-na 6244/7487 after warm-up
  info  plot "PARITY S5 protL [L3]" (not core): non-na 1243/7487 after warm-up
  info  plot "PARITY S5 trState [L4]" (not core): non-na 7480/7487 after warm-up
  info  plot "PARITY S5 rc [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S5 boxTop [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S5 boxBot [L3]" (not core): non-na 6274/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/NQ_5m.csv.gz@5, signals: DOL Price,PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 44753 ms, 35 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S5 pvH3 [L3]: 0/5771 | PARITY S5 pvL3 [L3]: 0/5771 | PARITY S5 pvH5 [L3]: 0/5771 | PARITY S5 pvL5 [L3]: 0/5771 | PARITY S5 brkI3 [L3]: 0/5771 | PARITY S5 lvlI3 [L3]: 0/5771 | PARITY S5 brkS5 [L3]: 0/5771 | PARITY S5 lvlS5 [L3]: 0/5771 | PARITY S5 sStr [L4]: 0/5771 | PARITY S5 protH [L3]: 0/5771 | PARITY S5 protL [L3]: 0/5771 | PARITY S5 trState [L4]: 0/5771 | PARITY S5 rc [L3]: 0/5771 | PARITY S5 boxTop [L3]: 0/5771 | PARITY S5 boxBot [L3]: 0/5771 | PARITY S6 sessIn [L3]: 0/5771 | PARITY S6 sessFinHx [L1]: 0/5771 | PARITY S6 sessFinLx [L1]: 0/5771 | PARITY S6 sessFinCode [L3]: 0/5771 | PARITY S6 slotIdx [L3]: 0/5771 | PARITY S6 thinWin [L3]: 0/5771 | PARITY S6 brkN [L3]: 0/5771 | PARITY S6 brkK1 [L3]: 0/5771 | PARITY S6 brkK2 [L3]: 0/5771 | PARITY S6 brkK3 [L3]: 0/5771 | PARITY S6 brkT [L3]: 0/5771 | PARITY S6 ev [L3]: 0/5771 | PARITY S6 evList [L3]: 0/5771 | PARITY S6 evParsed [L1]: 0/5771 | PARITY S6 evRejected [L1]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S5 pvH3 [L3]: 0/5861 | PARITY S5 pvL3 [L3]: 0/5861 | PARITY S5 pvH5 [L3]: 0/5861 | PARITY S5 pvL5 [L3]: 0/5861 | PARITY S5 brkI3 [L3]: 0/5861 | PARITY S5 lvlI3 [L3]: 0/5861 | PARITY S5 brkS5 [L3]: 0/5861 | PARITY S5 lvlS5 [L3]: 0/5861 | PARITY S5 sStr [L4]: 0/5861 | PARITY S5 protH [L3]: 0/5861 | PARITY S5 protL [L3]: 0/5861 | PARITY S5 trState [L4]: 0/5861 | PARITY S5 rc [L3]: 0/5861 | PARITY S5 boxTop [L3]: 0/5861 | PARITY S5 boxBot [L3]: 0/5861 | PARITY S6 sessIn [L3]: 0/5861 | PARITY S6 sessFinHx [L1]: 0/5861 | PARITY S6 sessFinLx [L1]: 0/5861 | PARITY S6 sessFinCode [L3]: 0/5861 | PARITY S6 slotIdx [L3]: 0/5861 | PARITY S6 thinWin [L3]: 0/5861 | PARITY S6 brkN [L3]: 0/5861 | PARITY S6 brkK1 [L3]: 0/5861 | PARITY S6 brkK2 [L3]: 0/5861 | PARITY S6 brkK3 [L3]: 0/5861 | PARITY S6 brkT [L3]: 0/5861 | PARITY S6 ev [L3]: 0/5861 | PARITY S6 evList [L3]: 0/5861 | PARITY S6 evParsed [L1]: 0/5861 | PARITY S6 evRejected [L1]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S5 pvH3 [L3]: 0/5938 | PARITY S5 pvL3 [L3]: 0/5938 | PARITY S5 pvH5 [L3]: 0/5938 | PARITY S5 pvL5 [L3]: 0/5938 | PARITY S5 brkI3 [L3]: 0/5938 | PARITY S5 lvlI3 [L3]: 0/5938 | PARITY S5 brkS5 [L3]: 0/5938 | PARITY S5 lvlS5 [L3]: 0/5938 | PARITY S5 sStr [L4]: 0/5938 | PARITY S5 protH [L3]: 0/5938 | PARITY S5 protL [L3]: 0/5938 | PARITY S5 trState [L4]: 0/5938 | PARITY S5 rc [L3]: 0/5938 | PARITY S5 boxTop [L3]: 0/5938 | PARITY S5 boxBot [L3]: 0/5938 | PARITY S6 sessIn [L3]: 0/5938 | PARITY S6 sessFinHx [L1]: 0/5938 | PARITY S6 sessFinLx [L1]: 0/5938 | PARITY S6 sessFinCode [L3]: 0/5938 | PARITY S6 slotIdx [L3]: 0/5938 | PARITY S6 thinWin [L3]: 0/5938 | PARITY S6 brkN [L3]: 0/5938 | PARITY S6 brkK1 [L3]: 0/5938 | PARITY S6 brkK2 [L3]: 0/5938 | PARITY S6 brkK3 [L3]: 0/5938 | PARITY S6 brkT [L3]: 0/5938 | PARITY S6 ev [L3]: 0/5938 | PARITY S6 evList [L3]: 0/5938 | PARITY S6 evParsed [L1]: 0/5938 | PARITY S6 evRejected [L1]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S5 pvH3 [L3]: 0/6028 | PARITY S5 pvL3 [L3]: 0/6028 | PARITY S5 pvH5 [L3]: 0/6028 | PARITY S5 pvL5 [L3]: 0/6028 | PARITY S5 brkI3 [L3]: 0/6028 | PARITY S5 lvlI3 [L3]: 0/6028 | PARITY S5 brkS5 [L3]: 0/6028 | PARITY S5 lvlS5 [L3]: 0/6028 | PARITY S5 sStr [L4]: 0/6028 | PARITY S5 protH [L3]: 0/6028 | PARITY S5 protL [L3]: 0/6028 | PARITY S5 trState [L4]: 0/6028 | PARITY S5 rc [L3]: 0/6028 | PARITY S5 boxTop [L3]: 0/6028 | PARITY S5 boxBot [L3]: 0/6028 | PARITY S6 sessIn [L3]: 0/6028 | PARITY S6 sessFinHx [L1]: 0/6028 | PARITY S6 sessFinLx [L1]: 0/6028 | PARITY S6 sessFinCode [L3]: 0/6028 | PARITY S6 slotIdx [L3]: 0/6028 | PARITY S6 thinWin [L3]: 0/6028 | PARITY S6 brkN [L3]: 0/6028 | PARITY S6 brkK1 [L3]: 0/6028 | PARITY S6 brkK2 [L3]: 0/6028 | PARITY S6 brkK3 [L3]: 0/6028 | PARITY S6 brkT [L3]: 0/6028 | PARITY S6 ev [L3]: 0/6028 | PARITY S6 evList [L3]: 0/6028 | PARITY S6 evParsed [L1]: 0/6028 | PARITY S6 evRejected [L1]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S5 pvH3 [L3]: 0/6104 | PARITY S5 pvL3 [L3]: 0/6104 | PARITY S5 pvH5 [L3]: 0/6104 | PARITY S5 pvL5 [L3]: 0/6104 | PARITY S5 brkI3 [L3]: 0/6104 | PARITY S5 lvlI3 [L3]: 0/6104 | PARITY S5 brkS5 [L3]: 0/6104 | PARITY S5 lvlS5 [L3]: 0/6104 | PARITY S5 sStr [L4]: 0/6104 | PARITY S5 protH [L3]: 0/6104 | PARITY S5 protL [L3]: 0/6104 | PARITY S5 trState [L4]: 0/6104 | PARITY S5 rc [L3]: 0/6104 | PARITY S5 boxTop [L3]: 0/6104 | PARITY S5 boxBot [L3]: 0/6104 | PARITY S6 sessIn [L3]: 0/6104 | PARITY S6 sessFinHx [L1]: 0/6104 | PARITY S6 sessFinLx [L1]: 0/6104 | PARITY S6 sessFinCode [L3]: 0/6104 | PARITY S6 slotIdx [L3]: 0/6104 | PARITY S6 thinWin [L3]: 0/6104 | PARITY S6 brkN [L3]: 0/6104 | PARITY S6 brkK1 [L3]: 0/6104 | PARITY S6 brkK2 [L3]: 0/6104 | PARITY S6 brkK3 [L3]: 0/6104 | PARITY S6 brkT [L3]: 0/6104 | PARITY S6 ev [L3]: 0/6104 | PARITY S6 evList [L3]: 0/6104 | PARITY S6 evParsed [L1]: 0/6104 | PARITY S6 evRejected [L1]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S5 pvH3 [L3]: 0/6195 | PARITY S5 pvL3 [L3]: 0/6195 | PARITY S5 pvH5 [L3]: 0/6195 | PARITY S5 pvL5 [L3]: 0/6195 | PARITY S5 brkI3 [L3]: 0/6195 | PARITY S5 lvlI3 [L3]: 0/6195 | PARITY S5 brkS5 [L3]: 0/6195 | PARITY S5 lvlS5 [L3]: 0/6195 | PARITY S5 sStr [L4]: 0/6195 | PARITY S5 protH [L3]: 0/6195 | PARITY S5 protL [L3]: 0/6195 | PARITY S5 trState [L4]: 0/6195 | PARITY S5 rc [L3]: 0/6195 | PARITY S5 boxTop [L3]: 0/6195 | PARITY S5 boxBot [L3]: 0/6195 | PARITY S6 sessIn [L3]: 0/6195 | PARITY S6 sessFinHx [L1]: 0/6195 | PARITY S6 sessFinLx [L1]: 0/6195 | PARITY S6 sessFinCode [L3]: 0/6195 | PARITY S6 slotIdx [L3]: 0/6195 | PARITY S6 thinWin [L3]: 0/6195 | PARITY S6 brkN [L3]: 0/6195 | PARITY S6 brkK1 [L3]: 0/6195 | PARITY S6 brkK2 [L3]: 0/6195 | PARITY S6 brkK3 [L3]: 0/6195 | PARITY S6 brkT [L3]: 0/6195 | PARITY S6 ev [L3]: 0/6195 | PARITY S6 evList [L3]: 0/6195 | PARITY S6 evParsed [L1]: 0/6195 | PARITY S6 evRejected [L1]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S6_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/GC_5m.csv.gz@5, signals: DOL Price,PARITY S5 pvH3 [L3],PARITY S5 pvL3 [L3],PARITY S5 pvH5 [L3],PARITY S5 pvL5 [L3],PARITY S5 brkI3 [L3],PARITY S5 lvlI3 [L3],PARITY S5 brkS5 [L3],PARITY S5 lvlS5 [L3],PARITY S5 sStr [L4],PARITY S5 protH [L3],PARITY S5 protL [L3],PARITY S5 trState [L4],PARITY S5 rc [L3],PARITY S5 boxTop [L3],PARITY S5 boxBot [L3],PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 9913 ms, 35 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S5 pvH3 [L3]: 0/587 | PARITY S5 pvL3 [L3]: 0/587 | PARITY S5 pvH5 [L3]: 0/587 | PARITY S5 pvL5 [L3]: 0/587 | PARITY S5 brkI3 [L3]: 0/587 | PARITY S5 lvlI3 [L3]: 0/587 | PARITY S5 brkS5 [L3]: 0/587 | PARITY S5 lvlS5 [L3]: 0/587 | PARITY S5 sStr [L4]: 0/587 | PARITY S5 protH [L3]: 0/587 | PARITY S5 protL [L3]: 0/587 | PARITY S5 trState [L4]: 0/587 | PARITY S5 rc [L3]: 0/587 | PARITY S5 boxTop [L3]: 0/587 | PARITY S5 boxBot [L3]: 0/587 | PARITY S6 sessIn [L3]: 0/587 | PARITY S6 sessFinHx [L1]: 0/587 | PARITY S6 sessFinLx [L1]: 0/587 | PARITY S6 sessFinCode [L3]: 0/587 | PARITY S6 slotIdx [L3]: 0/587 | PARITY S6 thinWin [L3]: 0/587 | PARITY S6 brkN [L3]: 0/587 | PARITY S6 brkK1 [L3]: 0/587 | PARITY S6 brkK2 [L3]: 0/587 | PARITY S6 brkK3 [L3]: 0/587 | PARITY S6 brkT [L3]: 0/587 | PARITY S6 ev [L3]: 0/587 | PARITY S6 evList [L3]: 0/587 | PARITY S6 evParsed [L1]: 0/587 | PARITY S6 evRejected [L1]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S5 pvH3 [L3]: 0/677 | PARITY S5 pvL3 [L3]: 0/677 | PARITY S5 pvH5 [L3]: 0/677 | PARITY S5 pvL5 [L3]: 0/677 | PARITY S5 brkI3 [L3]: 0/677 | PARITY S5 lvlI3 [L3]: 0/677 | PARITY S5 brkS5 [L3]: 0/677 | PARITY S5 lvlS5 [L3]: 0/677 | PARITY S5 sStr [L4]: 0/677 | PARITY S5 protH [L3]: 0/677 | PARITY S5 protL [L3]: 0/677 | PARITY S5 trState [L4]: 0/677 | PARITY S5 rc [L3]: 0/677 | PARITY S5 boxTop [L3]: 0/677 | PARITY S5 boxBot [L3]: 0/677 | PARITY S6 sessIn [L3]: 0/677 | PARITY S6 sessFinHx [L1]: 0/677 | PARITY S6 sessFinLx [L1]: 0/677 | PARITY S6 sessFinCode [L3]: 0/677 | PARITY S6 slotIdx [L3]: 0/677 | PARITY S6 thinWin [L3]: 0/677 | PARITY S6 brkN [L3]: 0/677 | PARITY S6 brkK1 [L3]: 0/677 | PARITY S6 brkK2 [L3]: 0/677 | PARITY S6 brkK3 [L3]: 0/677 | PARITY S6 brkT [L3]: 0/677 | PARITY S6 ev [L3]: 0/677 | PARITY S6 evList [L3]: 0/677 | PARITY S6 evParsed [L1]: 0/677 | PARITY S6 evRejected [L1]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S5 pvH3 [L3]: 0/754 | PARITY S5 pvL3 [L3]: 0/754 | PARITY S5 pvH5 [L3]: 0/754 | PARITY S5 pvL5 [L3]: 0/754 | PARITY S5 brkI3 [L3]: 0/754 | PARITY S5 lvlI3 [L3]: 0/754 | PARITY S5 brkS5 [L3]: 0/754 | PARITY S5 lvlS5 [L3]: 0/754 | PARITY S5 sStr [L4]: 0/754 | PARITY S5 protH [L3]: 0/754 | PARITY S5 protL [L3]: 0/754 | PARITY S5 trState [L4]: 0/754 | PARITY S5 rc [L3]: 0/754 | PARITY S5 boxTop [L3]: 0/754 | PARITY S5 boxBot [L3]: 0/754 | PARITY S6 sessIn [L3]: 0/754 | PARITY S6 sessFinHx [L1]: 0/754 | PARITY S6 sessFinLx [L1]: 0/754 | PARITY S6 sessFinCode [L3]: 0/754 | PARITY S6 slotIdx [L3]: 0/754 | PARITY S6 thinWin [L3]: 0/754 | PARITY S6 brkN [L3]: 0/754 | PARITY S6 brkK1 [L3]: 0/754 | PARITY S6 brkK2 [L3]: 0/754 | PARITY S6 brkK3 [L3]: 0/754 | PARITY S6 brkT [L3]: 0/754 | PARITY S6 ev [L3]: 0/754 | PARITY S6 evList [L3]: 0/754 | PARITY S6 evParsed [L1]: 0/754 | PARITY S6 evRejected [L1]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S5 pvH3 [L3]: 0/844 | PARITY S5 pvL3 [L3]: 0/844 | PARITY S5 pvH5 [L3]: 0/844 | PARITY S5 pvL5 [L3]: 0/844 | PARITY S5 brkI3 [L3]: 0/844 | PARITY S5 lvlI3 [L3]: 0/844 | PARITY S5 brkS5 [L3]: 0/844 | PARITY S5 lvlS5 [L3]: 0/844 | PARITY S5 sStr [L4]: 0/844 | PARITY S5 protH [L3]: 0/844 | PARITY S5 protL [L3]: 0/844 | PARITY S5 trState [L4]: 0/844 | PARITY S5 rc [L3]: 0/844 | PARITY S5 boxTop [L3]: 0/844 | PARITY S5 boxBot [L3]: 0/844 | PARITY S6 sessIn [L3]: 0/844 | PARITY S6 sessFinHx [L1]: 0/844 | PARITY S6 sessFinLx [L1]: 0/844 | PARITY S6 sessFinCode [L3]: 0/844 | PARITY S6 slotIdx [L3]: 0/844 | PARITY S6 thinWin [L3]: 0/844 | PARITY S6 brkN [L3]: 0/844 | PARITY S6 brkK1 [L3]: 0/844 | PARITY S6 brkK2 [L3]: 0/844 | PARITY S6 brkK3 [L3]: 0/844 | PARITY S6 brkT [L3]: 0/844 | PARITY S6 ev [L3]: 0/844 | PARITY S6 evList [L3]: 0/844 | PARITY S6 evParsed [L1]: 0/844 | PARITY S6 evRejected [L1]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S5 pvH3 [L3]: 0/920 | PARITY S5 pvL3 [L3]: 0/920 | PARITY S5 pvH5 [L3]: 0/920 | PARITY S5 pvL5 [L3]: 0/920 | PARITY S5 brkI3 [L3]: 0/920 | PARITY S5 lvlI3 [L3]: 0/920 | PARITY S5 brkS5 [L3]: 0/920 | PARITY S5 lvlS5 [L3]: 0/920 | PARITY S5 sStr [L4]: 0/920 | PARITY S5 protH [L3]: 0/920 | PARITY S5 protL [L3]: 0/920 | PARITY S5 trState [L4]: 0/920 | PARITY S5 rc [L3]: 0/920 | PARITY S5 boxTop [L3]: 0/920 | PARITY S5 boxBot [L3]: 0/920 | PARITY S6 sessIn [L3]: 0/920 | PARITY S6 sessFinHx [L1]: 0/920 | PARITY S6 sessFinLx [L1]: 0/920 | PARITY S6 sessFinCode [L3]: 0/920 | PARITY S6 slotIdx [L3]: 0/920 | PARITY S6 thinWin [L3]: 0/920 | PARITY S6 brkN [L3]: 0/920 | PARITY S6 brkK1 [L3]: 0/920 | PARITY S6 brkK2 [L3]: 0/920 | PARITY S6 brkK3 [L3]: 0/920 | PARITY S6 brkT [L3]: 0/920 | PARITY S6 ev [L3]: 0/920 | PARITY S6 evList [L3]: 0/920 | PARITY S6 evParsed [L1]: 0/920 | PARITY S6 evRejected [L1]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S5 pvH3 [L3]: 0/1011 | PARITY S5 pvL3 [L3]: 0/1011 | PARITY S5 pvH5 [L3]: 0/1011 | PARITY S5 pvL5 [L3]: 0/1011 | PARITY S5 brkI3 [L3]: 0/1011 | PARITY S5 lvlI3 [L3]: 0/1011 | PARITY S5 brkS5 [L3]: 0/1011 | PARITY S5 lvlS5 [L3]: 0/1011 | PARITY S5 sStr [L4]: 0/1011 | PARITY S5 protH [L3]: 0/1011 | PARITY S5 protL [L3]: 0/1011 | PARITY S5 trState [L4]: 0/1011 | PARITY S5 rc [L3]: 0/1011 | PARITY S5 boxTop [L3]: 0/1011 | PARITY S5 boxBot [L3]: 0/1011 | PARITY S6 sessIn [L3]: 0/1011 | PARITY S6 sessFinHx [L1]: 0/1011 | PARITY S6 sessFinLx [L1]: 0/1011 | PARITY S6 sessFinCode [L3]: 0/1011 | PARITY S6 slotIdx [L3]: 0/1011 | PARITY S6 thinWin [L3]: 0/1011 | PARITY S6 brkN [L3]: 0/1011 | PARITY S6 brkK1 [L3]: 0/1011 | PARITY S6 brkK2 [L3]: 0/1011 | PARITY S6 brkK3 [L3]: 0/1011 | PARITY S6 brkT [L3]: 0/1011 | PARITY S6 ev [L3]: 0/1011 | PARITY S6 evList [L3]: 0/1011 | PARITY S6 evParsed [L1]: 0/1011 | PARITY S6 evRejected [L1]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S6_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S6.sh`, sha256 `6b9eb1c2cb10c945b9debb984f15b136c9c372082b0802ec0af2864bc684c77e`)
```
B1 · S6 static checks (comments stripped, strings masked; ARCH §3.1 rows 12/14, §5, §11.3, §15, §16.1; ref_s6_sessions.md §2.8)
  5 v2 identifiers gone; 13 timestamp() calls, all zoned; §09 series and §08 event arrays in place; 15 constants; 32 interfaces
B1: PASS
Runs (S6 = apex/APEX_ULTIMATE.pine sha256 8b3a7cd3f519b3d9…)
  run   apex/APEX_TESTS/phase5/out/S6_NQ5_eurex.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_5m.csv.gz --tf 5 --symbol-info apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_eurex.json --agg session --bars 1500
  reuse apex/APEX_TESTS/phase5/out/S6_NQ60.json (script 8b3a7cd3f519…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S6_BTC60.json (script 8b3a7cd3f519…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S6_ES5.json (script 8b3a7cd3f519…, data f3d575147e4e…)
  run   apex/APEX_TESTS/phase5/out/S6_NQ60_ltf_ev3.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower apex/validation/data/NQ_5m.csv.gz@5 --inputs apex/APEX_TESTS/phase5/out/s6_events3.inputs.json
  run   apex/APEX_TESTS/phase5/out/S6_ES5_evr30.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 300 --inputs apex/APEX_TESTS/phase5/out/s6_events_r30.inputs.json
  run   apex/APEX_TESTS/phase5/out/S6_ES5_evbad.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --agg session --inputs apex/APEX_TESTS/phase5/out/s6_events_bad.inputs.json
  run   apex/APEX_TESTS/phase5/out/S6_ES5_ev3.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --agg session --inputs apex/APEX_TESTS/phase5/out/s6_events3.inputs.json
  run   apex/APEX_TESTS/phase5/out/S6_NQ5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_5m.csv.gz --tf 5 --symbol NQ --agg session
  reuse apex/APEX_TESTS/phase5/out/S6_R7P_nolow.json (script bfb40efb4494…, data d32fe8a350e7…)
  run   apex/APEX_TESTS/phase5/out/S6_NQ240.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_4h.csv.gz --tf 240 --symbol NQ --agg session
  reuse apex/APEX_TESTS/phase5/out/S6_R7P_low.json (script bfb40efb4494…, data d32fe8a350e7…)
  run   apex/APEX_TESTS/phase5/out/S6_ES5_opt.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --inputs apex/APEX_TESTS/phase5/out/s6_opt30.inputs.json
  run   apex/APEX_TESTS/phase5/out/S6_NQ60_opt.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower apex/validation/data/NQ_5m.csv.gz@5 --inputs apex/APEX_TESTS/phase5/out/s6_opt15.inputs.json
  run   apex/APEX_TESTS/phase5/out/S6_NQ60_nolow.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session
  run   apex/APEX_TESTS/phase5/out/S6_TC_EUREX.json <- apex/APEX_TESTS/phase5/out/S6_tc.pine --data apex/validation/data/NQ_5m.csv.gz --tf 5 --symbol-info apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_eurex.json --agg session --bars 1500
  run   apex/APEX_TESTS/phase5/out/S6_TC_NQ60.json <- apex/APEX_TESTS/phase5/out/S6_tc.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower apex/validation/data/NQ_5m.csv.gz@5
  run   apex/APEX_TESTS/phase5/out/S6_TC_NQ60_fx.json <- apex/APEX_TESTS/phase5/out/S6_tc.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower apex/validation/data/NQ_5m.csv.gz@5 --inputs apex/APEX_TESTS/phase5/out/s6_tplfx.inputs.json
  run   apex/APEX_TESTS/phase5/out/S6_TC_BTC60.json <- apex/APEX_TESTS/phase5/out/S6_tc.pine --data apex/validation/data/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower apex/validation/data/BTC_15m.csv.gz@15
  run   apex/APEX_TESTS/phase5/out/S6_TC_NQ60_eq.json <- apex/APEX_TESTS/phase5/out/S6_tc.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower apex/validation/data/NQ_5m.csv.gz@5 --inputs apex/APEX_TESTS/phase5/out/s6_tpleq.inputs.json
References (ref_s6_sessions.py sha256 81b5dad81680ad65…)
  reuse ref_s6_sessions_NQ_1h_ltf
  reuse ref_s6_sessions_ES_5m_b8000
  reuse ref_s6_sessions_BTC_1h_b8000_ltf
  reuse ref_s6_sessions_NQ_1h_ltf_ev3
  reuse ref_s6_sessions_ES_5m_ev3
  reuse ref_s6_sessions_NQ_5m
  reuse ref_s6_sessions_NQ_5m_b1500_eurex
  reuse ref_s6_sessions_ES_5m_evbad
  reuse ref_s6_sessions_NQ_1h
  reuse ref_s6_sessions_NQ_4h
  reuse ref_s6_sessions_NQ_1h_ltf_fx
  reuse ref_s6_sessions_NQ_1h_ltf_eq
B2 · parity with ref_s6_sessions.py (15 columns, exact on every bar after the sidecar warm-up)
  [S6_NQ60 vs ref_s6_sessions_NQ_1h_ltf] exit 0: VERDICT: MATCH (94065 values in 15 columns)
  [S6_ES5 vs ref_s6_sessions_ES_5m_b8000] exit 0: VERDICT: MATCH (119961 values in 15 columns)
  [S6_BTC60 vs ref_s6_sessions_BTC_1h_b8000_ltf] exit 0: VERDICT: MATCH (120000 values in 15 columns)
  [S6_NQ60_ltf_ev3 vs ref_s6_sessions_NQ_1h_ltf_ev3] exit 0: VERDICT: MATCH (94065 values in 15 columns)
  [S6_ES5_ev3 vs ref_s6_sessions_ES_5m_ev3] exit 0: VERDICT: MATCH (251751 values in 15 columns)
  [S6_NQ5 vs ref_s6_sessions_NQ_5m] exit 0: VERDICT: MATCH (251766 values in 15 columns)
  [S6_ES5_evbad vs ref_s6_sessions_ES_5m_evbad] exit 0: VERDICT: MATCH (251751 values in 15 columns)
  [S6_NQ5_eurex vs ref_s6_sessions_NQ_5m_b1500_eurex] exit 0: VERDICT: MATCH (10500 values in 7 columns)
B2: PASS
B3 · the reference against the 1-minute truth (every EXACT instance equal; NY AM / NY PM EXACT through R7 on NQ 1h)
  [NQ_1h_ltf] EXACT instances equal to the 1m truth: asia 61/61 (R7 0), london 61/61 (R7 0), nyam 60/60 (R7 60), nypm 60/60 (R7 60)
  [NQ_1h_ltf_ev3] EXACT instances equal to the 1m truth: asia 61/61 (R7 0), london 61/61 (R7 0), nyam 60/60 (R7 60), nypm 60/60 (R7 60)
  [ES_5m_b8000] EXACT instances equal to the 1m truth: asia 29/29 (R7 0), london 29/29 (R7 0), nyam 29/29 (R7 0), nypm 28/28 (R7 0)
  [ES_5m_ev3] EXACT instances equal to the 1m truth: asia 61/61 (R7 0), london 61/61 (R7 0), nyam 60/60 (R7 0), nypm 60/60 (R7 0)
B3: PASS
B4 · gap rule on the Pine's brkK1 (NQ 1h: predicted halts and weekends vs observed > 30-minute gaps, >= 99% of days)
  check-pinets S6_NQ60.json [PARITY S6 brkK1 [L3]]: days 276, matched 264, listed 11, share of unlisted days 0.9962 (required 0.99) -> PASS
    reference: share 0.9962264150943396, listed ['2025-05-26', '2025-06-19', '2025-07-03', '2025-07-04', '2025-09-01', '2025-11-27', '2025-11-28', '2025-12-24', '2026-01-19', '2026-02-16', '2026-04-03
    excused (reference-listed) days: ['2025-05-26', '2025-06-19', '2025-07-03', '2025-07-04', '2025-09-01', '2025-11-27', '2025-11-28', '2025-12-24', '2026-01-19', '2026-02-16', '2026-04-03']
    pine failing unlisted days: ['2026-03-18']
    bars where Pine and reference disagree on 'break right after this bar': 0
B4: PASS
B5 · boundary fixtures on the Pine's plots (bars closing at 17:00 ET: k1 = 0, halt Mon-Thu, weekend Fri; R-26 on NQ 4h)
  [S6_NQ5] 60 bars close at 17:00 ET (11 Fridays; expected 60 bars): 0 without k1 = 0 and the right type
  [S6_NQ60] 265 bars close at 17:00 ET (52 Fridays; expected 265 bars): 0 without k1 = 0 and the right type
  [S6_NQ240] 265 bars contain the 16:00 CT halt start (52 Fridays): 0 without k1 = 0 and the right type; other bars with k1 = 0: 0 (need 0)
  fixtures: PASS
  [S6_NQ240 vs ref_s6_sessions_NQ_4h] exit 0: VERDICT: MATCH (11459 values in 7 columns)
B5: PASS
B6 · non-CME futures (EUREX symbol info): no template, so no break plan and no thin window; CME runs have one
  [S6_NQ5_eurex] 1500 bars, symbol EUREX:FDAX1!: non-na break values 0 (need 0), thinWin bars 0 (need 0)
  [S6_NQ5] CME template: thinWin bars 721, bars with a break in the plan 3613 (both need > 0)
  [S6_NQ60] CME template: thinWin bars 266, bars with a break in the plan 6271 (both need > 0)
B6: PASS
B7 · event fixtures (bad: n 1 read, m 2 rejected; three events: the hand-derived decision / entry / horizon bars and STALE; R-30 parser: n 200, m 6)
  [s6_events_r30] reference parse_events: kept 200, rejected 6 (over the cap 5); hand count 200, 6
  [S6_ES5_evbad] evParsed 1 on 16786 of 16786 bars, evRejected 2 on 16786 of 16786
  [S6_ES5_ev3] evParsed 3 on 16786 of 16786 bars, evRejected 0 on 16786 of 16786
  [S6_NQ60_ltf_ev3] evParsed 3 on 6271 of 6271 bars, evRejected 0 on 6271 of 6271
  [S6_ES5] evParsed 0 on 8000 of 8000 bars, evRejected 0 on 8000 of 8000
  [S6_ES5_evr30] evParsed 200 on 300 of 300 bars, evRejected 6 on 300 of 300
  [S6_ES5_evbad] bars from 2026-02-12 with an event code: 0 (need 0); bars with a code before: 70
  [S6_ES5_ev3] vs s6_events3.expected.json tf 5: evDecision 0 mismatches (39 marked bars), evEntry1 0 mismatches (39 marked bars), evEntry2 0 mismatches (39 marked bars), evInH 0 mismatches (180 marked bars); evList 0 mismatches
  [S6_NQ60_ltf_ev3] vs s6_events3.expected.json tf 60: evDecision 0 mismatches (7 marked bars), evEntry1 0 mismatches (7 marked bars), evEntry2 0 mismatches (7 marked bars), evInH 0 mismatches (174 marked bars); evList 0 mismatches
B7: PASS
B8 · DST weeks: sessIn parity per switch week (from the B2 runs; Sunday evening to Saturday)
  [S6_NQ60] 2025-03-30: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2025-10-26: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2025-11-02: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2026-03-08: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2026-03-29: 115 bars, 0 mismatches, values [0, 1, 2, 4, 8]
  [S6_ES5_ev3] 2026-03-08: 1380 bars, 0 mismatches, values [0, 1, 2, 4, 8]; 2026-03-29: 1380 bars, 0 mismatches, values [0, 1, 2, 4, 8]
B8: PASS
B9 · regression: PARITY S2 DOL Price = DOL Price on S6 (gated); DOL Price against S5 (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S5 2333 bars differ (first 16); ledger hit rate S6 0.8037974683544303, S5 0.7684587813620072
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S5 252 bars differ (first 13); ledger hit rate S6 0.6958066808813077, S5 0.6951219512195121
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S5 1563 bars differ (first 80); ledger hit rate S6 0.6480286738351254, S5 0.6347626339969372
B9: PASS
B10 · provider bookkeeping: missing timeframes and unknown tickers (0 required)
  [S6_NQ60] missing_timeframes [], unknown_tickers []
  [S6_ES5] missing_timeframes [], unknown_tickers []
  [S6_BTC60] missing_timeframes [], unknown_tickers []
  [S6_NQ60_ltf_ev3] missing_timeframes [], unknown_tickers []
  [S6_ES5_ev3] missing_timeframes [], unknown_tickers []
  [S6_NQ5] missing_timeframes [], unknown_tickers []
  [S6_ES5_evbad] missing_timeframes [], unknown_tickers []
  [S6_NQ5_eurex] missing_timeframes [], unknown_tickers []
  [S6_ES5_evr30] missing_timeframes [], unknown_tickers []
  [S6_NQ240] missing_timeframes [], unknown_tickers []
  [S6_ES5_opt] missing_timeframes [], unknown_tickers []
  [S6_NQ60_opt] missing_timeframes [], unknown_tickers []
B10: PASS
B11 · PineTS ms/bar, S6 against S5 (reported, not gated; S6's 1h runs also build the R7 intrabars)
  [NQ60] S6 7.59 ms/bar (6271 bars, 47617 ms); S5 3.80 ms/bar (6271 bars, 23848 ms)
  [ES5] S6 6.39 ms/bar (8000 bars, 51142 ms); S5 3.32 ms/bar (8000 bars, 26564 ms)
  [BTC60] S6 8.27 ms/bar (8000 bars, 66141 ms); S5 3.41 ms/bar (8000 bars, 27249 ms)
B11: REPORTED
B12 · validator: 0 errors and no new error or warning against S5
  S5: 0 errors, 1 warnings; lints 0/0/7
  S6: 0 errors, 1 warnings; lints 0/0/7
B12: PASS
B13 · R7 object form (R-29): object vs scalar intrabars on NQ 1h with and without --lower; S6 without --lower vs the reference
  [S6_R7P_low] 6271 bars: equal intrabar counts on 6271, differing h / l / t 0, bars with intrabars 1401, runtime warnings 0, missing timeframes []
  [S6_R7P_nolow] 6271 bars: equal intrabar counts on 6271, differing h / l / t 0, bars with intrabars 0, runtime warnings 0, missing timeframes ["30"]
  probe: PASS
  [S6_NQ60_nolow vs ref_s6_sessions_NQ_1h] exit 0: VERDICT: MATCH (94065 values in 15 columns)
B13: PASS
B14 · custom session and opening range (OFF by default): ES 5m vs the reference's session_levels; NQ 1h + R7 EXACT vs NQ_5m
  [S6_ES5_opt] sessIn: 0 mismatches on 8000 bars (8000 reference values)
  [S6_ES5_opt] sessFinCode: 0 mismatches on 8000 bars (173 reference values)
  [S6_ES5_opt] sessFinHx: 0 mismatches on 8000 bars (173 reference values)
  [S6_ES5_opt] sessFinLx: 0 mismatches on 8000 bars (173 reference values)
  [S6_ES5_opt] finalised: custom 28, OR30 29 (reference instances {'asia': 29, 'cust': 29, 'london': 29, 'nyam': 30, 'nypm': 29, 'or30': 29})
  [S6_NQ60_opt] custom 0000-0400 Asia/Kolkata: 271 finalised (methods {0: 210, 1: 61}); EXACT from 2026-01-21 equal to the NQ_5m bars inside the instance: 54/54
  [S6_NQ60_opt] OR15: 60 finalised (methods {1: 60}); EXACT from 2026-01-21 equal to the NQ_5m bars inside the instance: 60/60
B14: PASS
B15 · HOLE (R-25), tdIdx (R-14) and the FX / Equity templates, on the test copy out/S6_tc.pine (evParsed / evRejected plots replaced)
  [S6_TC_NQ60 vs ref_s6_sessions_NQ_1h_ltf] exit 0: VERDICT: MATCH (50168 values in 8 columns)
  [S6_TC_BTC60 vs ref_s6_sessions_BTC_1h_b8000_ltf] exit 0: VERDICT: MATCH (64000 values in 8 columns)
  [S6_TC_EUREX vs ref_s6_sessions_NQ_5m_b1500_eurex] exit 0: VERDICT: MATCH (10500 values in 7 columns)
  [S6_TC_NQ60_fx vs ref_s6_sessions_NQ_1h_ltf_fx] exit 0: VERDICT: MATCH (50168 values in 8 columns)
  [S6_TC_NQ60_eq vs ref_s6_sessions_NQ_1h_ltf_eq] exit 0: VERDICT: MATCH (50168 values in 8 columns)
  [S6_TC_NQ60] template CME: tdIdx 0 mismatches on 6271 bars (steps between bars {0: 5994, 1: 273, 2: 3}); HOLE bars 5 (reference 5)
  [S6_TC_BTC60] template CRYPTO: tdIdx 0 mismatches on 8000 bars (steps between bars {0: 7666, 1: 333}); HOLE bars 0 (reference 0)
  [S6_TC_EUREX] template None: tdIdx 0 mismatches on 1500 bars (steps between bars {0: 1492, 1: 6, 2: 1}); HOLE bars 1 (reference 1)
  [S6_TC_NQ60_fx] template FX: tdIdx 0 mismatches on 6271 bars (steps between bars {0: 5994, 1: 273, 2: 3}); HOLE bars 12 (reference 12)
  [S6_TC_NQ60_eq] template EQUITY: tdIdx 0 mismatches on 6271 bars (steps between bars {0: 5994, 1: 274, 2: 2}); HOLE bars 5 (reference 5)
B15: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
- `apex/validation/data/NQ_5m.csv.gz` sha256 `7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5`
- `apex/validation/data/BTC_15m.csv.gz` sha256 `f2560b145909d201bff3f15fd6172fb1457c7df354412f621ef4e1e2babf9417`
- `apex/validation/data/GC_5m.csv.gz` sha256 `cad66268742c24be606ed263970c60579f27a4992f48de36badb82b783217e1a`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S6.pine` sha256 `8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S6 GATE: PASS**

## S6 independent review · 2026-12-06

**Scope.** I reviewed the S6 diff from `snapshots/S5.pine` to writer commit `4906be1` (file sha256 `3649d830…`,
+717 / −104 lines) against these sources:
- the S6 card and the S6 FOLLOW-UP for the S6 reviewer above (R-25, R-26, R-27, R-28, R-29, R-30, R-14, R-42);
- ARCH §3.1 rows 12 and 14, §3.3 E-5, §4.2 E1, §11.1-§11.3, §15 rules 1, 6, 7, 7b and 9, §16.1 R7, §17.3 (Horizon
  Auto), §17.5 ④ and ⑤, §20.2 R-11, R-14, R-25-R-30 and R-42;
- MATH F-06, F-17, F-23, F-24, F-25 (with EX-26) and F-58;
- `ref/ref_s6_sessions.py` (`break_calendar`, `trading_time`, `break_offsets`, `hole_flags`, `slot_index`,
  `thin_window`).

I checked these signatures and rules in the docs mirror:
- `request.security_lower_tf`: the timeframe is a series string, and the expression may be an object (a UDT with
  fundamental fields; other-timeframes-and-data.md);
- v6 migration notes:
  - `and` / `or` evaluate lazily, which the guards `cE.size() > 0 and cE.first() < t0`, `not na(ib) and ib.size() > 0`
    and the event-parser `str.length(s) >= 9 and str.substring(…)` rely on;
  - int division keeps the fraction, so `math.ceil(… / dt)`, `math.floor(sMin / 60)` and `int(… / DAY_MS)` are right;
  - mutable variables are series, so `ltfTf` (built from `f_gcd`'s loop) is a series string. v6 requests are dynamic by
    default, and the value is constant over bars;
- `timestamp(timezone, y, m, d, h, mi)`; `year` / `month` / `dayofmonth` / `dayofweek` / `hour` / `minute(time, timezone)`;
- `str.trim`, `str.match` (returns "" on no match), `str.replace_all`, `str.substring` (end optional), `str.split`;
- regex escapes (`"\\d"` is one `\d`, strings.md);
- `input.text_area`, `input.session`;
- `array.sort_indices`, `array.fill`, `array.first` / `last` / `shift`;
- default parameter values in user functions.

**Gate before any change.** I ran a dry run (`step_gate.sh 6 --no-record`, 20:10-20:22 UTC, sha256 `3649d830…`).
G1-G5 and B1-B15 passed (B11 reported), which matches the writer's report:
- B2 MATCH on all 8 run pairs;
- B5 265 / 265 on the R-26 NQ 4h fixture;
- B13 0 differing h / l / t;
- G5 IDENTICAL at all 6 cuts on NQ 1h and GC 1h, with the self-test 12/12 on both.

### Findings fixed (comment-only; no plotted value changes)
- **R-S6-1 · Stale ARCH reference for R7.** Two comments said "ARCH §16.1 names the tuple [high, low, time]": the
  `type R7Bar` comment in §06 and the R7 row of the §08 request budget. Since R-29, ARCH §16.1's R7 row names the
  object form and withdraws the tuple form. Both comments now cite §16.1 and R-29's object form, and the §08 row
  states that its three fields count as 3 elements.
- **R-S6-2 · Wrong session count.** The §11 comment on `s12` said "per-session arrays of N_SESS = 5". N_SESS is 6: the
  four home-zone sessions, the custom session and the opening range. Corrected.

**Effect of the fixes.** Every plot of the three G4 runs of the recorded gate below is identical to the dry run
before the edit: 0 of 779,485 values differ on NQ 1h, ES 5m (first 8,000) and BTC 1h (first 8,000), all 35 plots
each. I compared them with an exact per-plot comparison of the run JSONs.

### Checked and left unchanged
- **R-26 break membership.**
  - The `f_brkPlan` cache drops only breaks with B_e < `time_close` (`cE.first() < t0`), and the calendar scan keeps
    those with B_e ≥ `time_close`.
  - A break in progress at the close (B_s < t0 ≤ B_e) gets k = 0, and its remainder is not counted as trading time
    (`acc += be − t0`). This equals ref `ahead_rule` "end".
  - B5's NQ 4h fixture is the ruling's case at its boundary. The data's 4h bars run 13:00-17:00 CT, so each closes at
    the halt end (B_e = `time_close`). 265 / 265 bars list the halt or weekend first with k = 0, and no other bar has
    k1 = 0. The NQ 5m 16:55 and NQ 1h 16:00 cases still pass (60 / 60 and 265 / 265).
- **R-27 k in trading time.**
  - k = ⌈max(0, B_s − t0 − acc) / Δ⌉, where acc is the template break time between t0 and B_s.
  - The reference computes TT(B_s) − TT(`time_close`) with `trading_time`, which is the same quantity.
- **The `f_brkPlan` cache.**
  - The restart point, four New York days back, covers the longest break (Fri 16:00 → Mon 09:30 ET, under 4 days).
  - A scan cursor more than 5 days behind t0 implies an empty cache, so a restart cannot duplicate a break.
  - The cursor otherwise only moves forward.
  - A walk that ends on the 400 guard leaves the whole plan na, never a short count.
- **R-25 HOLE.**
  - The overlap with the template breaks is exact, and gaps are measured over [`time_close`[1], `time`).
  - The > 8-day shortcut is exact on all three break templates. An 8-day gap holds at least 32.5 h of scheduled
    trading time on EQUITY, and more on CME and FX.
  - Crypto and no template flag every gap > 4 h.
  - `holeBar` keeps S3's role in M01's integrity ring.
- **Sessions (F-23, ARCH §15 rules 6-7, R-30).**
  - [S, E) comes from `timestamp()` of the bar's own local date in the home zone, so the DST state is evaluated at
    that date (B8 DST weeks).
  - Straddle is strict on both sides (t < b < `time_close`).
  - The R7 grid test is taken relative to the bar open. Only intrabars that open inside [S, E) enter, and they are
    read only in the confirmed block.
  - An instance is final at `time_close` ≥ E. An empty instance finalises nothing. Two instances finalising on one bar
    both finalise: there is a `fin` flag per session, and `finCode` keeps the later E.
- **ltfTf (R-29).**
  - It is the gcd of 60, the custom zone's sub-hour offset, every boundary in use (the opening-range end included) and
    the chart minutes.
  - It is `timeframe.period` above 1h and on seconds charts.
  - With the default sessions it is 30 on 1h and the chart TF on 5m-30m.
- **Events (F-25, R-30).**
  - The parser: trims lines, collapses runs of spaces, upper-cases the tier, uses an anchored regex, checks that the
    date exists, and rejects and counts valid lines over the 200 cap.
  - The windows, and the POOR boundary of half-open [e − pre, e + 15 min), equal EX-26 ([14:15, 14:20) is MARGINAL).
  - STALE iff every e < the bar's open time.
  - `evInH` covers (tc, tc + H·Δ].
  - The `f_evFirst` skip bound is safe: an event with e ≤ `time` − 120 min cannot overlap [`time`, …).
- **Other outputs.** The template map equals R-30. `slotIdx` follows R-28 (na with no template; UTC on crypto).
  THIN_WINDOW follows F-24 (CME only). `noTpl` follows R-42. `hPlan` equals ARCH §17.3 Auto (60, 20 on 15m-30m).
- **Repaint and budget.**
  - Everything in §09 is a function of `time`, `time_close`, the inputs and the list parsed on the first bar.
  - The session step runs on confirmed bars only.
  - There are 8 request calls, and no `time_tradingday` / `session.isfirstbar` / `session.islastbar` / `varip`.
  - RC-PLOT is 38 / 64, with 31 / 31 transient.
  - `indicators/dol_engine.pine` is untouched.

### Writer deviations reviewed
- **D1-D6 (the rulings).** Applied as ruled; see above.
- **D7-D8 (interface names and line references).** Accepted.
- **The 13 retired transient plots.** Accepted, as at S5. behavioural/S4.sh and S5.sh no longer run against the S6
  file, and their recorded gates stand.
- **D9, recorded here (the writer did not list it).** The M12 session step runs in its own
  `if barstate.isconfirmed and m12OK` block ahead of the engine. ARCH §4.2 puts E1 inside the engine, and §15 rule 1
  says `barstate.isconfirmed and dataOK`.
  - Accepted, for three reasons:
    - it is confirmed-only, so rule 1's repaint purpose holds;
    - a session's high and low need no A, and `dataOK` would drop a session's bars before A exists (bars 0-12);
    - the registry insertion stays inside the engine block.
  - [architect] Note the placement in §4.2.

### Residual (not fixed; owner in brackets)
- **[S7 / architect] Arrival guard on a session's confirming bar.**
  - ARCH §3.3 E-5 exempts sessions because "the confirming bar lies inside the level's own window". That does not hold
    when the confirming bar straddles S or E.
  - S6 sends session levels through `f_pushExt`, whose `high <= px` guard reads the whole confirming bar.
  - For a bar that straddles E, this is the right guard: the post-E prints are a real trade-through that the lifecycle,
    which starts at t + 1, would miss.
  - For a bar that straddles S and finalises the instance (the opening range on 45m / 1h charts, or a short custom
    session), the guard also reads the pre-S prints.
    - On NQ 5m data (60 days), the 09:00-09:30 ET part of the 1h bar would block 9 of 60 OR30 highs and 15 of 60 OR30
      lows. With OR15, 7 highs and 11 lows are blocked by the pre-open part alone.
    - The effect is a missed level, never a false one.
  - Default runs are unaffected: OR and the custom session are OFF, and the default sessions on 1h / 5m charts never
    finalise on a bar that straddles S.
  - S7's insert API (it keeps `f_pushExt` and adds dead keys on guard rejection) should guard a session level on the
    part of the confirming bar at or after E only (R7 intrabars that open ≥ E), and pass the guard when there is none.
  - I left this unchanged here. The B1 static check pins the two `f_pushExt` calls, and the rule is an E-5 design
    decision.
- **[S13] Horizon end for a break that starts inside a bar.**
  - Pine and the reference both list a break while k ≤ `hPlan` − 1, that is, its reopen bar lies inside (t, t + H].
  - This equals R-26's B_s < the horizon end (in trading time) whenever breaks start on the bar grid.
  - For a mid-bar break start (CME 4h), a trading-time offset in (H − 1, H) bars is excluded.
  - S13 fixes the horizon (F-58: from the entry bar to the emission bar + H) and should state the end.
- **[architect / S13] EQUITY on extended-hours charts.** R-30 maps stock, fund, dr and index to the RTH-only template.
  On an extended-hours chart, the 16:00 ET overnight break is listed while bars still trade, so k is too small. HOLE
  is unaffected. The rulings have no extended-session rule.
- **[S7 / architect] Completeness of a session instance.**
  - An instance whose early bars are absent keeps its GRID / LTF method. Two cases: the chart's first loaded bar falls
    inside the session, or there is a data hole inside it.
  - The method speaks to straddling only. The reference does the same, so B2 cannot see it.
  - This matters for the first instance on a chart.
- **[S20] Harness findings from the writer.** `lint_apex.sh` L-REQ counts the R7 object as 1 tuple element. PineTS
  ms/bar is about 2× S5 (B11 of the recorded gate: 7.59 / 6.39 / 8.27 against 3.80 / 3.32 / 3.41). Neither is profiled.

### Gate after the fixes
- **Recorded entry:** 2026-12-06T20:22:36Z above. The file and `snapshots/S6.pine` both have sha256 `8b3a7cd3…`.
- **G1-G5 and B1-B15:** PASS (B11 reported).
- **G1:** validator 0 errors, 1 inherited warning (`nextId`); APX lints 0 / 0 / 7 info.
- **G2:** pynescript parsed every changed chunk against `snapshots/S5.pine`.
- **G3:** lints clean; 8 requests (58 of 60 elements as the lint counts them, 60 with R7 as 3); RC-PLOT clean.
- **G4:** DOL Price is non-na on 100.00 / 99.91 / 97.81 % of bars (NQ 1h with R7 / ES 5m / BTC 1h with R7).
- **G5:** IDENTICAL at 6 cuts on NQ 1h and GC 1h, with intrabars; the self-test is 12/12 on both.
- **B2:** MATCH on all 8 run pairs. **B5:** 60 / 265 / 265 (NQ 5m, NQ 1h, NQ 4h R-26).
- **B13:** 0 differing h / l / t, with and without `--lower`.

The review commit carries `apex/APEX_ULTIMATE.pine` (5 comment lines), `snapshots/S6.pine` and this log.
`indicators/dol_engine.pine` was not edited. NOT RUN: TradingView compile, Bar Replay, realtime alerts, Profiler.

### Orchestrator note: 2026-12-10 13:10 UTC (S7 writer stopped)
The S7 writer was stopped on 2026-12-06 ~21:30 UTC by the account's weekly usage limit (reset 2026-12-09 21:00 UTC) before it wrote anything: the working tree was clean and the last commit is the S6 review (c51155f). The build is resumed from the S7 writer with the same run id and args. The S7 writer starts from `snapshots/S6.pine` (= the committed `apex/APEX_ULTIMATE.pine`) and the S7 card, and must also read any STEP_LOG FOLLOW-UP addressed to S7 or to "steps not yet built".

### FOLLOW-UP for steps S2, S3 and S6, for the S6 REVIEWER and S20 (lead architect, 2026-12-10; ARCH §20.2 R-60…R-66)
S0-S6 are built and S7 has started, so the cards S0-S7 were not edited. Where a built card, an earlier FOLLOW-UP or a
writer note disagrees with ARCH §20.2, **the ruling governs**. None of the items below changes built code, and S7
needs no follow-up.
- **R-26 / R-27 / R-66 · the S6 card's break rule (S6 reviewer, S20).**
  - The S6 card's "a break belongs to the plan iff it starts at or after the decision bar's `time_close`" and its
    calendar k_j = max(0, ⌈(T_b − T_e)/Δ⌉) are superseded by R-26 (B_e ≥ `time_close`_t and B_s < the horizon end;
    a break in progress gets k = 0, N = 1) and R-27 (k_b in trading time). The built S6 code and `ref_s6` already
    follow both (writer note item 6; `ahead_rule` "end", `k_rule` "trading").
  - **Horizon end (R-66, answers the S6 review residual "[S13] Horizon end for a break that starts inside a bar"):**
    a break belongs only if its reopen bar is a held bar, so k_b ≤ H − 1 counted from the entry bar. Equivalently,
    B_s is at or before the open of the time-exit bar (the emission bar + H) in trading time. A break that starts
    inside the time-exit bar, or at its close, is not listed, because the O7 time exit closes the position at that
    bar's close (R-44). This is exactly the built `brk*` rule k ≤ `hPlan` − 1, so the mid-bar (CME 4h) case the
    reviewer flagged is correct as built. The S13 card now states R-26, R-27 and R-66; `hPlan` becomes H at S10 (writer note).
  - S20 checks the S6 card against R-26, R-27 and R-66 in the RC review, not against its own wording.
- **R-60 · HOLE wording (S3, S6; corrects the 2026-12-06 S3 and S6 FOLLOW-UPs and S6 writer note item 7).**
  - The sentence "Holidays and early closes are HOLEs" in those notes is withdrawn. HOLE is the strict test
    "unscheduled part of the gap > 4 h", not a holiday rule: a full-day closure is a HOLE, the CME holiday halt
    (13:00 ET stop, 18:00 ET reopen: exactly 4.0 h net) is not, and a 13:00 ET equity early close (3.0 h net) is not.
  - The built `holeBar` (`> 240 min`), `ref_s3`, `ref_s6` (§2.3b), `ref_s11` and SUT-R are correct and unchanged.
    The 7 NQ 1h reopens at exactly 4.0 h are expected non-HOLEs; a Pine that writes `>=` is wrong.
  - Holidays and early closes stay unpredicted in the break plan (MATH F-24, DATA_LIMITATIONS N22).
- **R-62 · `tgtChgWhy` (corrects the 2026-12-06 S2 FOLLOW-UP sentence "Leaving that set is a 'band' death").**
  5 is the d band only (`st` still in {4, 5, 6, 11}, d outside [0, 6.6] or na); a state exit is 2, 3 or 4 by its
  transition. The code lands at S10, whose card states it; no S2 change.
- **Other residual rulings (no built step affected):** R-61 (S10 T5 on RESEARCH charts: skip ≥ 1,000 **and** from
  bar 1,349), R-63 (ETA50 code 999 = "> 120 bars"), R-64 (role-1 probe = T_σ in challenger periods too) and R-65
  (VALIDATION_PLAN DEV-49: the milestone and P6-S1 2·H rule applies to unattributed marker, state, stop and CRR′
  disagreements) bind S10, S12, S14 and S20 through their cards.
- **Not ruled here (still open):** the S6 review residuals on the arrival guard for session confirming bars
  ([S7 / architect]), the completeness of a session instance ([S7 / architect]), EQUITY on extended-hours charts
  ([architect / S13]) and the S6 review's D9 note on the M12 step's placement in ARCH §4.2 ([architect]).

## S7 gate · 2026-12-10T14:06:34Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `1dae7373735eddfd3ce4ac9b536058f11539edeeb57f2057a4b07698e2a95e5c` (3843 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S6.pine` sha256 `8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe`
- git HEAD `3e43214`; config line (gate_steps.conf): `S7|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `8935639f6f80c99a02639ce822fa4576d4054714aad9a4f86a15477d9bbee9bc`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 0 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 1dae7373735eddfd3ce4ac9b536058f11539edeeb57f2057a4b07698e2a95e5c
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S6.pine`)
```
OK c132_L285
OK c133_L290
OK c134_L291
OK c135_L292
OK c136_L293
OK c137_L294
OK c138_L295
OK c139_L296
OK c140_L297
OK c141_L298
OK c142_L299
OK c143_L300
OK c144_L301
OK c145_L302
OK c146_L303
OK c147_L305
OK c148_L306
OK c149_L307
OK c150_L308
OK c151_L309
OK c205_L397
OK c226_L438
OK c227_L450
OK c228_L452
OK c229_L454
OK c230_L456
OK c231_L458
OK c232_L460
OK c233_L462
OK c234_L464
OK c235_L466
OK c236_L468
OK c237_L470
OK c238_L471
OK c239_L473
OK c240_L476
OK c241_L477
OK c242_L478
OK c243_L479
OK c244_L480
OK c245_L481
OK c246_L482
OK c247_L483
OK c248_L484
OK c249_L485
OK c250_L486
OK c251_L487
OK c255_L494
OK c326_L697
OK c330_L746
OK c331_L775
OK c332_L808
OK c333_L822
OK c334_L839
OK c335_L857
OK c336_L864
OK c357_L1035
OK c358_L1054
OK c359_L1057
OK c360_L1060
OK c361_L1064
OK c362_L1073
OK c363_L1082
OK c364_L1086
OK c365_L1090
OK c366_L1094
OK c367_L1101
OK c368_L1108
OK c369_L1121
OK c372_L1142
OK c392_L1394
OK c393_L1409
OK c394_L1412
OK c395_L1415
OK c396_L1419
OK c397_L1423
OK c398_L1426
OK c399_L1430
OK c400_L1433
OK c401_L1438
OK c402_L1441
OK c427_L1742
OK c428_L1745
OK c429_L1746
OK c430_L1749
OK c446_L1801
OK c498_L1888
OK c569_L2059
OK c570_L2060
OK c571_L2061
OK c577_L2069
OK c587_L2098
OK c588_L2103
OK c589_L2104
OK c590_L2105
OK c591_L2106
OK c592_L2107
OK c593_L2108
OK c596_L2111
OK c605_L2121
OK c626_L2156
OK c628_L2186
OK c629_L2206
OK c631_L2273
OK c634_L2433
OK c642_L2464
OK c643_L2490
OK c644_L2500
OK c645_L2513
OK c646_L2527
OK c647_L2534
OK c648_L2555
OK c649_L2568
OK c650_L2577
OK c651_L2596
OK c652_L2624
OK c653_L2639
OK c654_L2652
OK c655_L2677
OK c656_L2689
OK c657_L2702
OK c658_L2715
OK c659_L2736
OK c660_L2746
OK c661_L2766
OK c662_L2778
OK c663_L2790
OK c664_L2805
OK c665_L2822
OK c666_L2835
OK c667_L2866
OK c668_L2921
OK c669_L2940
OK c670_L2959
OK c674_L3024
OK c678_L3028
OK c681_L3037
OK c682_L3039
OK c683_L3040
OK c684_L3041
OK c685_L3042
OK c689_L3068
OK c699_L3637
OK c710_L3662
OK c720_L3798
OK c721_L3808
OK c738_L3831
OK c739_L3835
OK c740_L3836
OK c741_L3837
OK c742_L3838
OK c743_L3839
OK c744_L3840
OK c745_L3841
OK c746_L3842
OK c747_L3843
SUMMARY: 156 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S7) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S7 schedule)
  section markers: present | statements: 2653 | request.* calls: 8 (8 unique; 58 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    2 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT    9 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 2 finding(s)
  L399: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L463: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "A chart swing or range edge within 0.10 ATR of a live level on the same side merges into it. On ...
--- L-TAG (REPORT): 9 finding(s), first 8 shown
  L2926: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src, f_has(lv.rc, RC_BRE...
  L3638: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src, f_has(activeLv.rc, RC_BREAKER))...
  L3641: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L3643: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L3720: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L3739: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L3794: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L3798: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1801: expression f_ctxH(HTF_P, fvgMin, DISP_MULT) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1802: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1803: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S7)
  section markers: present | logical lines: 2653 | functions/methods: 116 (5 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_changedT) | globals: 636
  diff-aware blocking: on, 1038 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S6.pine
  plot counts: 32 of 64 (32 calls; 0 with a series colour) | transient parity plots: 25 of 31 :: PARITY S2 DOL Price, PARITY S6 sessIn [L3], PARITY S6 sessFinHx [L1], PARITY S6 sessFinLx [L1], PARITY S6 sessFinCode [L3], PARITY S6 slotIdx [L3], PARITY S6 thinWin [L3], PARITY S6 brkN [L3], PARITY S6 brkK1 [L3], PARITY S6 brkK2 [L3], PARITY S6 brkK3 [L3], PARITY S6 brkT [L3], PARITY S6 ev [L3], PARITY S6 evList [L3], PARITY S6 evParsed [L1], PARITY S6 evRejected [L1], PARITY S7 dupKeys [L1], PARITY S7 mergeViol [L1], PARITY S7 arriveViol [L1], PARITY S7 deadLive [L1], PARITY S7 nPool [L1], PARITY S7 nReg [L1], PARITY S7 nPark [L1], PARITY S7 nRegion [L1], PARITY S7 nDead [L1]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    16 finding(s): 0 blocking, 16 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 16 finding(s), first 8 shown (blocking first)
  L2109 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L2110 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L2111 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L2112 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L2113 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
  L2130 [report]: array.new without a stated maximum ("// cap N")
        > var array<Trial> openT  = array.new<Trial>()
  L2135 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   ttHit  = array.new<int>()
  L2136 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> maeHit = array.new<float>()
plot rows: L3645 alertcondition=1, L3646 alertcondition=1, L3647 alertcondition=1, L3794 plot=1, L3796 plot=1, L3797 plot=1, L3798 plot=1, L3808 plot=1, L3817 plot=1, L3818 plot=1, L3819 plot=1, L3820 plot=1, L3821 plot=1, L3822 plot=1, L3823 plot=1, L3824 plot=1, L3825 plot=1, L3826 plot=1, L3827 plot=1, L3828 plot=1, L3829 plot=1, L3830 plot=1, L3831 plot=1, L3835 plot=1, L3836 plot=1, L3837 plot=1, L3838 plot=1, L3839 plot=1, L3840 plot=1, L3841 plot=1, L3842 plot=1, L3843 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 87425 ms | 29 plots | 6782 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6251, DOL Dist ATR [L2]:6251, Ledger hit rate [R]:5970, Swept DOL Price:877, PARITY S2 DOL Price:6251, PARITY S6 sessIn [L3]:6271, PARITY S6 sessFinHx [L1]:669, PARITY S6 sessFinLx [L1]:669, PARITY S6 sessFinCode [L3]:1087, PARITY S6 slotIdx [L3]:6271, PARITY S6 thinWin [L3]:6271, PARITY S6 brkN [L3]:6271, PARITY S6 brkK1 [L3]:6271, PARITY S6 brkK2 [L3]:6271, PARITY S6 brkK3 [L3]:3800, PARITY S6 brkT [L3]:6271, PARITY S6 ev [L3]:6271, PARITY S6 evList [L3]:6271, PARITY S6 evParsed [L1]:6271, PARITY S6 evRejected [L1]:6271, PARITY S7 dupKeys [L1]:6258, PARITY S7 mergeViol [L1]:6258, PARITY S7 arriveViol [L1]:6258, PARITY S7 deadLive [L1]:6258, PARITY S7 nPool [L1]:6258, PARITY S7 nReg [L1]:6258, PARITY S7 nPark [L1]:6258, PARITY S7 nRegion [L1]:6258, PARITY S7 nDead [L1]:6258
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 1dae7373735eddfd3ce4ac9b536058f11539edeeb57f2057a4b07698e2a95e5c | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 87425 ms = 13.94 ms/bar (machine-dependent, not a TradingView figure) | 29 plots | 6782 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 818/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 998/5758 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 3488/5758 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 76329 ms | 29 plots | 7026 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7969, DOL Dist ATR [L2]:7969, Ledger hit rate [R]:7690, Swept DOL Price:772, PARITY S2 DOL Price:7969, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:116, PARITY S6 sessFinLx [L1]:116, PARITY S6 sessFinCode [L3]:116, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:1723, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000, PARITY S7 dupKeys [L1]:7987, PARITY S7 mergeViol [L1]:7987, PARITY S7 arriveViol [L1]:7987, PARITY S7 deadLive [L1]:7987, PARITY S7 nPool [L1]:7987, PARITY S7 nReg [L1]:7987, PARITY S7 nPark [L1]:7987, PARITY S7 nRegion [L1]:7987, PARITY S7 nDead [L1]:7987
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 1dae7373735eddfd3ce4ac9b536058f11539edeeb57f2057a4b07698e2a95e5c | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 76329 ms = 9.54 ms/bar (machine-dependent, not a TradingView figure) | 29 plots | 7026 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7477/7487 bars after warm-up (99.87 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7477/7487 bars after warm-up (99.87 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 731/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7477/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 1603/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 115702 ms | 29 plots | 6488 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7656, DOL Dist ATR [L2]:7656, Ledger hit rate [R]:7699, Swept DOL Price:520, PARITY S2 DOL Price:7656, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:1333, PARITY S6 sessFinLx [L1]:1333, PARITY S6 sessFinCode [L3]:1333, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:0, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000, PARITY S7 dupKeys [L1]:7985, PARITY S7 mergeViol [L1]:7985, PARITY S7 arriveViol [L1]:7985, PARITY S7 deadLive [L1]:7985, PARITY S7 nPool [L1]:7985, PARITY S7 nReg [L1]:7985, PARITY S7 nPark [L1]:7985, PARITY S7 nRegion [L1]:7985, PARITY S7 nDead [L1]:7985
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 1dae7373735eddfd3ce4ac9b536058f11539edeeb57f2057a4b07698e2a95e5c | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 115702 ms = 14.46 ms/bar (machine-dependent, not a TradingView figure) | 29 plots | 6488 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7293/7487 bars after warm-up (97.41 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7293/7487 bars after warm-up (97.41 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 509/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7293/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/NQ_5m.csv.gz@5, signals: DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 100496 ms, 29 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S6 sessIn [L3]: 0/5771 | PARITY S6 sessFinHx [L1]: 0/5771 | PARITY S6 sessFinLx [L1]: 0/5771 | PARITY S6 sessFinCode [L3]: 0/5771 | PARITY S6 slotIdx [L3]: 0/5771 | PARITY S6 thinWin [L3]: 0/5771 | PARITY S6 brkN [L3]: 0/5771 | PARITY S6 brkK1 [L3]: 0/5771 | PARITY S6 brkK2 [L3]: 0/5771 | PARITY S6 brkK3 [L3]: 0/5771 | PARITY S6 brkT [L3]: 0/5771 | PARITY S6 ev [L3]: 0/5771 | PARITY S6 evList [L3]: 0/5771 | PARITY S6 evParsed [L1]: 0/5771 | PARITY S6 evRejected [L1]: 0/5771 | PARITY S7 dupKeys [L1]: 0/5771 | PARITY S7 mergeViol [L1]: 0/5771 | PARITY S7 arriveViol [L1]: 0/5771 | PARITY S7 deadLive [L1]: 0/5771 | PARITY S7 nPool [L1]: 0/5771 | PARITY S7 nReg [L1]: 0/5771 | PARITY S7 nPark [L1]: 0/5771 | PARITY S7 nRegion [L1]: 0/5771 | PARITY S7 nDead [L1]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S6 sessIn [L3]: 0/5861 | PARITY S6 sessFinHx [L1]: 0/5861 | PARITY S6 sessFinLx [L1]: 0/5861 | PARITY S6 sessFinCode [L3]: 0/5861 | PARITY S6 slotIdx [L3]: 0/5861 | PARITY S6 thinWin [L3]: 0/5861 | PARITY S6 brkN [L3]: 0/5861 | PARITY S6 brkK1 [L3]: 0/5861 | PARITY S6 brkK2 [L3]: 0/5861 | PARITY S6 brkK3 [L3]: 0/5861 | PARITY S6 brkT [L3]: 0/5861 | PARITY S6 ev [L3]: 0/5861 | PARITY S6 evList [L3]: 0/5861 | PARITY S6 evParsed [L1]: 0/5861 | PARITY S6 evRejected [L1]: 0/5861 | PARITY S7 dupKeys [L1]: 0/5861 | PARITY S7 mergeViol [L1]: 0/5861 | PARITY S7 arriveViol [L1]: 0/5861 | PARITY S7 deadLive [L1]: 0/5861 | PARITY S7 nPool [L1]: 0/5861 | PARITY S7 nReg [L1]: 0/5861 | PARITY S7 nPark [L1]: 0/5861 | PARITY S7 nRegion [L1]: 0/5861 | PARITY S7 nDead [L1]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S6 sessIn [L3]: 0/5938 | PARITY S6 sessFinHx [L1]: 0/5938 | PARITY S6 sessFinLx [L1]: 0/5938 | PARITY S6 sessFinCode [L3]: 0/5938 | PARITY S6 slotIdx [L3]: 0/5938 | PARITY S6 thinWin [L3]: 0/5938 | PARITY S6 brkN [L3]: 0/5938 | PARITY S6 brkK1 [L3]: 0/5938 | PARITY S6 brkK2 [L3]: 0/5938 | PARITY S6 brkK3 [L3]: 0/5938 | PARITY S6 brkT [L3]: 0/5938 | PARITY S6 ev [L3]: 0/5938 | PARITY S6 evList [L3]: 0/5938 | PARITY S6 evParsed [L1]: 0/5938 | PARITY S6 evRejected [L1]: 0/5938 | PARITY S7 dupKeys [L1]: 0/5938 | PARITY S7 mergeViol [L1]: 0/5938 | PARITY S7 arriveViol [L1]: 0/5938 | PARITY S7 deadLive [L1]: 0/5938 | PARITY S7 nPool [L1]: 0/5938 | PARITY S7 nReg [L1]: 0/5938 | PARITY S7 nPark [L1]: 0/5938 | PARITY S7 nRegion [L1]: 0/5938 | PARITY S7 nDead [L1]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S6 sessIn [L3]: 0/6028 | PARITY S6 sessFinHx [L1]: 0/6028 | PARITY S6 sessFinLx [L1]: 0/6028 | PARITY S6 sessFinCode [L3]: 0/6028 | PARITY S6 slotIdx [L3]: 0/6028 | PARITY S6 thinWin [L3]: 0/6028 | PARITY S6 brkN [L3]: 0/6028 | PARITY S6 brkK1 [L3]: 0/6028 | PARITY S6 brkK2 [L3]: 0/6028 | PARITY S6 brkK3 [L3]: 0/6028 | PARITY S6 brkT [L3]: 0/6028 | PARITY S6 ev [L3]: 0/6028 | PARITY S6 evList [L3]: 0/6028 | PARITY S6 evParsed [L1]: 0/6028 | PARITY S6 evRejected [L1]: 0/6028 | PARITY S7 dupKeys [L1]: 0/6028 | PARITY S7 mergeViol [L1]: 0/6028 | PARITY S7 arriveViol [L1]: 0/6028 | PARITY S7 deadLive [L1]: 0/6028 | PARITY S7 nPool [L1]: 0/6028 | PARITY S7 nReg [L1]: 0/6028 | PARITY S7 nPark [L1]: 0/6028 | PARITY S7 nRegion [L1]: 0/6028 | PARITY S7 nDead [L1]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S6 sessIn [L3]: 0/6104 | PARITY S6 sessFinHx [L1]: 0/6104 | PARITY S6 sessFinLx [L1]: 0/6104 | PARITY S6 sessFinCode [L3]: 0/6104 | PARITY S6 slotIdx [L3]: 0/6104 | PARITY S6 thinWin [L3]: 0/6104 | PARITY S6 brkN [L3]: 0/6104 | PARITY S6 brkK1 [L3]: 0/6104 | PARITY S6 brkK2 [L3]: 0/6104 | PARITY S6 brkK3 [L3]: 0/6104 | PARITY S6 brkT [L3]: 0/6104 | PARITY S6 ev [L3]: 0/6104 | PARITY S6 evList [L3]: 0/6104 | PARITY S6 evParsed [L1]: 0/6104 | PARITY S6 evRejected [L1]: 0/6104 | PARITY S7 dupKeys [L1]: 0/6104 | PARITY S7 mergeViol [L1]: 0/6104 | PARITY S7 arriveViol [L1]: 0/6104 | PARITY S7 deadLive [L1]: 0/6104 | PARITY S7 nPool [L1]: 0/6104 | PARITY S7 nReg [L1]: 0/6104 | PARITY S7 nPark [L1]: 0/6104 | PARITY S7 nRegion [L1]: 0/6104 | PARITY S7 nDead [L1]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S6 sessIn [L3]: 0/6195 | PARITY S6 sessFinHx [L1]: 0/6195 | PARITY S6 sessFinLx [L1]: 0/6195 | PARITY S6 sessFinCode [L3]: 0/6195 | PARITY S6 slotIdx [L3]: 0/6195 | PARITY S6 thinWin [L3]: 0/6195 | PARITY S6 brkN [L3]: 0/6195 | PARITY S6 brkK1 [L3]: 0/6195 | PARITY S6 brkK2 [L3]: 0/6195 | PARITY S6 brkK3 [L3]: 0/6195 | PARITY S6 brkT [L3]: 0/6195 | PARITY S6 ev [L3]: 0/6195 | PARITY S6 evList [L3]: 0/6195 | PARITY S6 evParsed [L1]: 0/6195 | PARITY S6 evRejected [L1]: 0/6195 | PARITY S7 dupKeys [L1]: 0/6195 | PARITY S7 mergeViol [L1]: 0/6195 | PARITY S7 arriveViol [L1]: 0/6195 | PARITY S7 deadLive [L1]: 0/6195 | PARITY S7 nPool [L1]: 0/6195 | PARITY S7 nReg [L1]: 0/6195 | PARITY S7 nPark [L1]: 0/6195 | PARITY S7 nRegion [L1]: 0/6195 | PARITY S7 nDead [L1]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S7_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/GC_5m.csv.gz@5, signals: DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 19555 ms, 29 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S6 sessIn [L3]: 0/587 | PARITY S6 sessFinHx [L1]: 0/587 | PARITY S6 sessFinLx [L1]: 0/587 | PARITY S6 sessFinCode [L3]: 0/587 | PARITY S6 slotIdx [L3]: 0/587 | PARITY S6 thinWin [L3]: 0/587 | PARITY S6 brkN [L3]: 0/587 | PARITY S6 brkK1 [L3]: 0/587 | PARITY S6 brkK2 [L3]: 0/587 | PARITY S6 brkK3 [L3]: 0/587 | PARITY S6 brkT [L3]: 0/587 | PARITY S6 ev [L3]: 0/587 | PARITY S6 evList [L3]: 0/587 | PARITY S6 evParsed [L1]: 0/587 | PARITY S6 evRejected [L1]: 0/587 | PARITY S7 dupKeys [L1]: 0/587 | PARITY S7 mergeViol [L1]: 0/587 | PARITY S7 arriveViol [L1]: 0/587 | PARITY S7 deadLive [L1]: 0/587 | PARITY S7 nPool [L1]: 0/587 | PARITY S7 nReg [L1]: 0/587 | PARITY S7 nPark [L1]: 0/587 | PARITY S7 nRegion [L1]: 0/587 | PARITY S7 nDead [L1]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S6 sessIn [L3]: 0/677 | PARITY S6 sessFinHx [L1]: 0/677 | PARITY S6 sessFinLx [L1]: 0/677 | PARITY S6 sessFinCode [L3]: 0/677 | PARITY S6 slotIdx [L3]: 0/677 | PARITY S6 thinWin [L3]: 0/677 | PARITY S6 brkN [L3]: 0/677 | PARITY S6 brkK1 [L3]: 0/677 | PARITY S6 brkK2 [L3]: 0/677 | PARITY S6 brkK3 [L3]: 0/677 | PARITY S6 brkT [L3]: 0/677 | PARITY S6 ev [L3]: 0/677 | PARITY S6 evList [L3]: 0/677 | PARITY S6 evParsed [L1]: 0/677 | PARITY S6 evRejected [L1]: 0/677 | PARITY S7 dupKeys [L1]: 0/677 | PARITY S7 mergeViol [L1]: 0/677 | PARITY S7 arriveViol [L1]: 0/677 | PARITY S7 deadLive [L1]: 0/677 | PARITY S7 nPool [L1]: 0/677 | PARITY S7 nReg [L1]: 0/677 | PARITY S7 nPark [L1]: 0/677 | PARITY S7 nRegion [L1]: 0/677 | PARITY S7 nDead [L1]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S6 sessIn [L3]: 0/754 | PARITY S6 sessFinHx [L1]: 0/754 | PARITY S6 sessFinLx [L1]: 0/754 | PARITY S6 sessFinCode [L3]: 0/754 | PARITY S6 slotIdx [L3]: 0/754 | PARITY S6 thinWin [L3]: 0/754 | PARITY S6 brkN [L3]: 0/754 | PARITY S6 brkK1 [L3]: 0/754 | PARITY S6 brkK2 [L3]: 0/754 | PARITY S6 brkK3 [L3]: 0/754 | PARITY S6 brkT [L3]: 0/754 | PARITY S6 ev [L3]: 0/754 | PARITY S6 evList [L3]: 0/754 | PARITY S6 evParsed [L1]: 0/754 | PARITY S6 evRejected [L1]: 0/754 | PARITY S7 dupKeys [L1]: 0/754 | PARITY S7 mergeViol [L1]: 0/754 | PARITY S7 arriveViol [L1]: 0/754 | PARITY S7 deadLive [L1]: 0/754 | PARITY S7 nPool [L1]: 0/754 | PARITY S7 nReg [L1]: 0/754 | PARITY S7 nPark [L1]: 0/754 | PARITY S7 nRegion [L1]: 0/754 | PARITY S7 nDead [L1]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S6 sessIn [L3]: 0/844 | PARITY S6 sessFinHx [L1]: 0/844 | PARITY S6 sessFinLx [L1]: 0/844 | PARITY S6 sessFinCode [L3]: 0/844 | PARITY S6 slotIdx [L3]: 0/844 | PARITY S6 thinWin [L3]: 0/844 | PARITY S6 brkN [L3]: 0/844 | PARITY S6 brkK1 [L3]: 0/844 | PARITY S6 brkK2 [L3]: 0/844 | PARITY S6 brkK3 [L3]: 0/844 | PARITY S6 brkT [L3]: 0/844 | PARITY S6 ev [L3]: 0/844 | PARITY S6 evList [L3]: 0/844 | PARITY S6 evParsed [L1]: 0/844 | PARITY S6 evRejected [L1]: 0/844 | PARITY S7 dupKeys [L1]: 0/844 | PARITY S7 mergeViol [L1]: 0/844 | PARITY S7 arriveViol [L1]: 0/844 | PARITY S7 deadLive [L1]: 0/844 | PARITY S7 nPool [L1]: 0/844 | PARITY S7 nReg [L1]: 0/844 | PARITY S7 nPark [L1]: 0/844 | PARITY S7 nRegion [L1]: 0/844 | PARITY S7 nDead [L1]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S6 sessIn [L3]: 0/920 | PARITY S6 sessFinHx [L1]: 0/920 | PARITY S6 sessFinLx [L1]: 0/920 | PARITY S6 sessFinCode [L3]: 0/920 | PARITY S6 slotIdx [L3]: 0/920 | PARITY S6 thinWin [L3]: 0/920 | PARITY S6 brkN [L3]: 0/920 | PARITY S6 brkK1 [L3]: 0/920 | PARITY S6 brkK2 [L3]: 0/920 | PARITY S6 brkK3 [L3]: 0/920 | PARITY S6 brkT [L3]: 0/920 | PARITY S6 ev [L3]: 0/920 | PARITY S6 evList [L3]: 0/920 | PARITY S6 evParsed [L1]: 0/920 | PARITY S6 evRejected [L1]: 0/920 | PARITY S7 dupKeys [L1]: 0/920 | PARITY S7 mergeViol [L1]: 0/920 | PARITY S7 arriveViol [L1]: 0/920 | PARITY S7 deadLive [L1]: 0/920 | PARITY S7 nPool [L1]: 0/920 | PARITY S7 nReg [L1]: 0/920 | PARITY S7 nPark [L1]: 0/920 | PARITY S7 nRegion [L1]: 0/920 | PARITY S7 nDead [L1]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S6 sessIn [L3]: 0/1011 | PARITY S6 sessFinHx [L1]: 0/1011 | PARITY S6 sessFinLx [L1]: 0/1011 | PARITY S6 sessFinCode [L3]: 0/1011 | PARITY S6 slotIdx [L3]: 0/1011 | PARITY S6 thinWin [L3]: 0/1011 | PARITY S6 brkN [L3]: 0/1011 | PARITY S6 brkK1 [L3]: 0/1011 | PARITY S6 brkK2 [L3]: 0/1011 | PARITY S6 brkK3 [L3]: 0/1011 | PARITY S6 brkT [L3]: 0/1011 | PARITY S6 ev [L3]: 0/1011 | PARITY S6 evList [L3]: 0/1011 | PARITY S6 evParsed [L1]: 0/1011 | PARITY S6 evRejected [L1]: 0/1011 | PARITY S7 dupKeys [L1]: 0/1011 | PARITY S7 mergeViol [L1]: 0/1011 | PARITY S7 arriveViol [L1]: 0/1011 | PARITY S7 deadLive [L1]: 0/1011 | PARITY S7 nPool [L1]: 0/1011 | PARITY S7 nReg [L1]: 0/1011 | PARITY S7 nPark [L1]: 0/1011 | PARITY S7 nRegion [L1]: 0/1011 | PARITY S7 nDead [L1]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S7_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S7.sh`, sha256 `2b73c8ab1ec1720276792e73e700b1935b0eac0ec2f671d0585d1180fb3a4b6d`)
```
B1 · S7 static checks (comments stripped; ARCH §3.1 rows 04-05, §6.1, §6.2, §17.2, §20.2 R-2, R-4, R-7, R-56)
  29 v2 identifiers gone; 15 constants; 29 interfaces; dead ring writes in f_pushDead (6 lines), 3 call sites; E6 order 18 steps
B1: PASS
Runs (S7 = apex/APEX_ULTIMATE.pine sha256 1dae7373735eddfd…; probe apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine sha256 3b131ceb5fc6e966…)
  reuse apex/APEX_TESTS/phase5/out/S7P_NQ60.json (script 1dae7373735e…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S7_ES5.json (script 1dae7373735e…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7_NQ60.json (script 1dae7373735e…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S7_BTC60.json (script 1dae7373735e…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S7P_ES5_scalp.json (script 1dae7373735e…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7P_BTC60.json (script 1dae7373735e…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S7P_ES5.json (script 1dae7373735e…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7P_NQ60_swing.json (script 1dae7373735e…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S7P_ES5_off.json (script 1dae7373735e…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7P_ES5_custom.json (script 1dae7373735e…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7P_ES5_on.json (script 1dae7373735e…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7P_ES5_ob.json (script 1dae7373735e…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7C_mrg.json (script 6f8d862f1af0…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7C_dup.json (script 4796e66135c8…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7C_arr.json (script 378585791b11…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7C_dead.json (script 6ef1c2a739f0…, data f3d575147e4e…)
References (ref_s4_htf_levels.py sha256 761340af86e5c614…)
  reuse ref_s4_htf_levels_NQ_1h
  reuse ref_s4_htf_levels_ES_5m_b8000
  reuse ref_s4_htf_levels_BTC_1h_b8000
B2 · PARITY S7 asserts = 0 on every engine bar; B3 · caps (pool 40, registry 60, park 30, regions 40, dead ring 64)
  [S7_NQ60] nonzero/engine bars: dupKeys 0/6258, mergeViol 0/6258, arriveViol 0/6258, deadLive 0/6258; nPool max 40 (> 0 on 6256), nReg max 60 (> 0 on 6256), nPark max 4 (> 0 on 5526), nRegion max 23 (> 0 on 6256), nDead max 64 (> 0 on 6255)
  [S7_ES5] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 24 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 18 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7_BTC60] nonzero/engine bars: dupKeys 0/7985, mergeViol 0/7985, arriveViol 0/7985, deadLive 0/7985; nPool max 38 (> 0 on 7980), nReg max 60 (> 0 on 7984), nPark max 7 (> 0 on 4140), nRegion max 28 (> 0 on 7980), nDead max 64 (> 0 on 7978)
  [S7P_NQ60] nonzero/engine bars: dupKeys 0/6258, mergeViol 0/6258, arriveViol 0/6258, deadLive 0/6258; nPool max 40 (> 0 on 6256), nReg max 60 (> 0 on 6256), nPark max 4 (> 0 on 5526), nRegion max 23 (> 0 on 6256), nDead max 64 (> 0 on 6255)
  [S7P_ES5] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 24 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 18 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7P_BTC60] nonzero/engine bars: dupKeys 0/7985, mergeViol 0/7985, arriveViol 0/7985, deadLive 0/7985; nPool max 38 (> 0 on 7980), nReg max 60 (> 0 on 7984), nPark max 7 (> 0 on 4140), nRegion max 28 (> 0 on 7980), nDead max 64 (> 0 on 7978)
  [S7P_NQ60_swing] nonzero/engine bars: dupKeys 0/6258, mergeViol 0/6258, arriveViol 0/6258, deadLive 0/6258; nPool max 34 (> 0 on 6256), nReg max 60 (> 0 on 6256), nPark max 1 (> 0 on 4008), nRegion max 22 (> 0 on 6256), nDead max 64 (> 0 on 6255)
  [S7P_ES5_scalp] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 23 (> 0 on 7986), nReg max 28 (> 0 on 7892), nPark max 0 (> 0 on 0), nRegion max 17 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7P_ES5_ob] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 25 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 19 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7P_ES5_custom] nonzero/engine bars: dupKeys 0/1487, mergeViol 0/1487, arriveViol 0/1487, deadLive 0/1487; nPool max 19 (> 0 on 1486), nReg max 19 (> 0 on 1420), nPark max 1 (> 0 on 79), nRegion max 16 (> 0 on 1486), nDead max 64 (> 0 on 1483)
  [S7P_ES5_on] nonzero/engine bars: dupKeys 0/1487, mergeViol 0/1487, arriveViol 0/1487, deadLive 0/1487; nPool max 19 (> 0 on 1486), nReg max 13 (> 0 on 1392), nPark max 0 (> 0 on 0), nRegion max 16 (> 0 on 1486), nDead max 64 (> 0 on 1483)
  [S7P_ES5_off] nonzero/engine bars: dupKeys 0/1487, mergeViol 0/1487, arriveViol 0/1487, deadLive 0/1487; nPool max 0 (> 0 on 0), nReg max 0 (> 0 on 0), nPark max 0 (> 0 on 0), nRegion max 0 (> 0 on 0), nDead max 0 (> 0 on 0)
B2: PASS
B3: PASS
B4 · PD / PW / PM levels in lqReg / lqPool on the last bar against ref_s4_htf_levels.py (exact keys)
  [S7P_NQ60] last bar 6270: D: reg 5 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 26377.5 (arrival 6270, not pushed): reg 0, pool 0, 0.1 atrE; L 25933.8 (arrival 6270): reg 1, pool 0, 5.2 atrE | W: reg 2 (0 bad), pool/park 1 (0 bad), keyed objects 1 (0 inside their level); latest H 25393 (arrival 6201, traded): reg 0, pool 0, 11.4 atrE; L 23941.5 (arrival 6201): reg 1, pool 0, 28.0 atrE | merged carriers (calendar source on a chart key) 2
  [S7P_ES5] last bar 7999: D: reg 8 (0 bad), pool/park 1 (0 bad), keyed objects 1 (0 inside their level); latest H 6915.5 (arrival 7753): reg 1, pool 0, 1.0 atrE; L 6841.5 (arrival 7753, not pushed, traded): reg 0, pool 0, 9.5 atrE | W: reg 5 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 6983.75 (arrival 7753): reg 1, pool 0, 10.8 atrE; L 6828.5 (arrival 7753, not pushed, traded): reg 0, pool 0, 11.4 atrE | merged carriers (calendar source on a chart key) 1
  [S7P_BTC60] last bar 7999: D: reg 11 (0 bad), pool/park 0 (0 bad), keyed objects 3 (0 inside their level); latest H 12.74 (arrival 7992): reg 1, pool 0, 5.1 atrE; L 11.93 (arrival 7992): reg 1, pool 1, 3.9 atrE | W: reg 1 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 12.35 (arrival 7920, traded): reg 0, pool 0, 0.8 atrE; L 11.03 (arrival 7920): reg 1, pool 0, 13.9 atrE | merged carriers (calendar source on a chart key) 5
  [S7P_NQ60_swing] last bar 6270: D: reg 8 (0 bad), pool/park 1 (0 bad), keyed objects 1 (0 inside their level); latest H 26377.5 (arrival 6270, not pushed): reg 0, pool 0, 0.1 atrE; L 25933.8 (arrival 6270): reg 1, pool 1, 5.2 atrE | W: reg 2 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 25393 (arrival 6201, traded): reg 0, pool 0, 11.4 atrE; L 23941.5 (arrival 6201): reg 1, pool 0, 28.0 atrE | M: reg 2 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 25250 (arrival 6024, traded): reg 0, pool 0, 13.1 atrE; L 22961.5 (arrival 6024): reg 1, pool 0, 39.3 atrE | merged carriers (calendar source on a chart key) 2
B4: PASS
B5 · M05 region invariants and pool states (probe, every engine bar of every probe run)
  [S7P_NQ60] nonzero/engine bars: span 0/6258, prim 0/6258, count 0/6258, cover 0/6258, bits 0/6258, state 0/6258, key 0/6258; bars with fewer regions than members 6241
  [S7P_ES5] nonzero/engine bars: span 0/7987, prim 0/7987, count 0/7987, cover 0/7987, bits 0/7987, state 0/7987, key 0/7987; bars with fewer regions than members 7558
  [S7P_BTC60] nonzero/engine bars: span 0/7985, prim 0/7985, count 0/7985, cover 0/7985, bits 0/7985, state 0/7985, key 0/7985; bars with fewer regions than members 7741
  [S7P_NQ60_swing] nonzero/engine bars: span 0/6258, prim 0/6258, count 0/6258, cover 0/6258, bits 0/6258, state 0/6258, key 0/6258; bars with fewer regions than members 6029
  [S7P_ES5_scalp] nonzero/engine bars: span 0/7987, prim 0/7987, count 0/7987, cover 0/7987, bits 0/7987, state 0/7987, key 0/7987; bars with fewer regions than members 7473
  [S7P_ES5_ob] nonzero/engine bars: span 0/7987, prim 0/7987, count 0/7987, cover 0/7987, bits 0/7987, state 0/7987, key 0/7987; bars with fewer regions than members 7703
  [S7P_ES5_custom] nonzero/engine bars: span 0/1487, prim 0/1487, count 0/1487, cover 0/1487, bits 0/1487, state 0/1487, key 0/1487; bars with fewer regions than members 1342
  [S7P_ES5_on] nonzero/engine bars: span 0/1487, prim 0/1487, count 0/1487, cover 0/1487, bits 0/1487, state 0/1487, key 0/1487; bars with fewer regions than members 1328
  [S7P_ES5_off] nonzero/engine bars: span 0/1487, prim 0/1487, count 0/1487, cover 0/1487, bits 0/1487, state 0/1487, key 0/1487; bars with fewer regions than members 0
B5: PASS
B6 · style source switches (ARCH §17.2): mask on every bar and the sources present on the last bar
  [S7P_NQ60] Day: mask 2015 on 6271 of 6271 bars; last-bar sources [1, 2, 3, 4, 5, 6, 7, 9, 13]
  [S7P_ES5] Day: mask 2015 on 8000 of 8000 bars; last-bar sources [0, 1, 3, 4, 5, 6, 7, 9, 12, 13]
  [S7P_BTC60] Day: mask 2015 on 8000 of 8000 bars; last-bar sources [0, 1, 2, 3, 4, 5, 6, 7, 9, 13]
  [S7P_NQ60_swing] Swing: mask 1530 on 6271 of 6271 bars; last-bar sources [2, 3, 4, 5, 6, 7, 8, 9]
  [S7P_ES5_scalp] Scalping: mask 713 on 8000 of 8000 bars; last-bar sources [0, 3, 4, 5, 6, 9, 13]
  [S7P_ES5_ob] Day: mask 2015 on 8000 of 8000 bars; last-bar sources [0, 1, 3, 4, 5, 6, 7, 9, 12, 13]
  [S7P_ES5_custom] Custom: mask 2015 on 1500 of 1500 bars; last-bar sources [0, 1, 2, 3, 4, 5, 6, 9, 12, 13]
  [S7P_ES5_on] On: mask 2047 on 1500 of 1500 bars; last-bar sources [0, 1, 3, 4, 5, 6, 9, 12, 13]
  [S7P_ES5_off] Off: mask 0 on 1500 of 1500 bars; last-bar sources []
B6: PASS
B7 · negative controls (ES 5m, first 4,000 bars): each assert fires on its test copy
  [S7C_arr] arriveViol > 0 on 3 bars (need > 0)
  [S7C_mrg] mergeViol > 0 on 181 bars (need > 0)
  [S7C_dup] dupKeys > 0 on 3823 bars (need > 0)
  [S7C_dead] deadLive > 0 on 3983 bars (need > 0)
B7: PASS
B8 · regression: PARITY S2 DOL Price = DOL Price on S7 (gated); DOL Price against S6 (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S6 2469 bars differ (first 15); bars with a target S7 6251, S6 6256; ledger hit rate S7 0.7639275766016713, S6 0.8037974683544303
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S6 3784 bars differ (first 14); bars with a target S7 7969, S6 7973; ledger hit rate S7 0.6828703703703703, S6 0.6958066808813077
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S6 2662 bars differ (first 64); bars with a target S7 7656, S6 7695; ledger hit rate S7 0.6336109008327026, S6 0.6480286738351254
B8: PASS
B9 · provider bookkeeping: missing timeframes and unknown tickers (0 required)
  [S7_NQ60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7_ES5] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7_BTC60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_NQ60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_BTC60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_NQ60_swing] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_scalp] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_ob] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_custom] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_on] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_off] missing_timeframes [], unknown_tickers [], runtime warnings 0
B9: PASS
B10 · PineTS ms/bar, S7 against S6 (reported, not gated)
  [NQ60] S7 13.94 ms/bar (6271 bars, 87425 ms); S6 7.59 ms/bar (6271 bars, 47617 ms)
  [ES5] S7 9.54 ms/bar (8000 bars, 76329 ms); S6 6.39 ms/bar (8000 bars, 51142 ms)
  [BTC60] S7 14.46 ms/bar (8000 bars, 115702 ms); S6 8.27 ms/bar (8000 bars, 66141 ms)
B10: REPORTED
B11 · validator: 0 errors and no new error or warning against S6
  S6: 0 errors, 1 warnings; lints 0/0/7
  S7: 0 errors, 0 warnings; lints 0/0/7
    gone vs S6 (0 vs 1): validator|S3|1|[S#] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop
B11: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
- `apex/validation/data/NQ_5m.csv.gz` sha256 `7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5`
- `apex/validation/data/BTC_15m.csv.gz` sha256 `f2560b145909d201bff3f15fd6172fb1457c7df354412f621ef4e1e2babf9417`
- `apex/validation/data/GC_5m.csv.gz` sha256 `cad66268742c24be606ed263970c60579f27a4992f48de36badb82b783217e1a`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S7.pine` sha256 `1dae7373735eddfd3ce4ac9b536058f11539edeeb57f2057a4b07698e2a95e5c`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S7 GATE: PASS**

## S7 step writer notes · 2026-12-10

**Record of S7:** the gate entry of 2026-12-10T14:06:34Z above (file and snapshot sha256 `1dae7373…`,
`behavioural/S7.sh` sha256 `2b73c8ab…`, `probes/s7_pool_probe.pine` sha256 `3b131ceb…`). The S7 writer was stopped
twice (the weekly usage limit, orchestrator note above, before any edit; then a session break mid-implementation,
after which the partial file was verified with G1 and a PineTS smoke run and continued, RESUME NOTE). The S7 file,
`gate_steps.conf`'s S7 line, `behavioural/S7.sh` and the probe were swept into the sync commits 3e43214 and 2f21398
as work in progress (not step commits; the gated content is the same, sha256 `1dae7373…`). The S7 commit completes
the step with this log and `snapshots/S7.pine`. The diff and the gate are against `snapshots/S6.pine` (+1040 / −603
lines). `indicators/dol_engine.pine` was not edited. The split point (S7a `Liq` retyping | S7b sources + regions)
was not needed.

### Scope delivered (S7 card, as ruled in ARCH §20.2)
1. **`Liq` replaces `Level`** (every v2 reference; ARCH §6.1): id, kind, src, side, tfSec, price, top, bottom, formT,
   confT, anchorBar, confBar, the frozen key `keyTk` (with `oTop`, `oBot`), the window `wT0` / `wT1`, touches,
   lastTouch, eqCount, regionId, st (3 Confirmed / 4 Active at S7), stBar, maxAway, fill, rc, dAtr, dTk, pPrior,
   rank. Methods `key()` (the triple), `sameKey`, `sameAs`, `keyAbove` (the tie order), `isZone` (KD 2-5 only, R-56),
   `isPoint`, `nearEdge`, `distance`, `touched`, `tag`. `Ext` (registry entry: key, src, tfSec, window, `rcx`),
   `Region` (side, lo, hi, centre, nMembers, nIndep, srcMask, nFam, touches, dAtr, primary id and key), `M04State`
   (id counter and the per-bar counters) and `DeadRing` (the dead-keys ring as three parallel arrays of the key
   triple). Zone records (`Zone`) gained `bornT` (an OB / breaker formT without a 4,000-bar history read).
2. **Stores (§11):** `lqPool` (40), `lqReg` (60), `imPark` (30), `lqRegions` (40), `deadKeys` (64), each cap after
   E6; v2's `pool`, `extReg`, `hfReg` and the global `nextId` are gone.
3. **Insert API (§12, M04):** `f_newLiq`; `f_arrival` (dead key, HOLE window (b0, t] R-3, arrival trade-through E-5,
   invalid anchor scan / HTF FVG guard → rejection with the key pushed unless a live object holds it); merge at
   creation within 0.10·A_t (`f_mergeTarget`, `f_mergeInto`: merge classes {BSL, RNG_H} / {SSL, RNG_L}, zones never
   merge, ties to the earliest-created member, same print within 0.5 tick on j's own candle or inside its window,
   outer prints shift price and bounds but never the key, a re-merge that changes no field is not counted, R-4,
   R-11); `f_insertLiq` (points: merge or create, the R-8 creation assert); `f_insSwing` (T1), `f_insRange` (T6),
   `f_insZone` (T9 chart FVG, T10 HTF FVG, T11 OB / breaker); `f_pushExt` (T2-T5 registry, with `formT`, the anchor
   scan and the arrival guard); `f_reenterReg` (within 10·atrE, oldest first, countEq false, RC_REENTRY, the room
   rule), `f_reenterPark`, `f_promote` (3 → 4: points on the next engine bar, chart zones 3 bars and maxAway ≥ 1, HTF
   zones maxAway ≥ 1, R-1), `f_trim` (farthest first, never the committed target, ties the larger key), `f_capReg`,
   `f_capPark` (farthest); `f_pushDead` / `f_isDead` (the ring's one write path, R-2). `f_anchorScan` (≤ 300 bars,
   from the end of the window), `tfOpenBar` (display anchors) and `f_barAtTime` are kept.
4. **§13 E3 / E6 / E7:** E3 updates zone maxAway with A′ = ATR14[1] (`atrL`) before any price event (R-1), then the
   interim lifecycle on `lqPool`, the parked zones' Z2-Z4 on `imPark`, and the registry raid-drop (R-7 order). E6
   runs the DOL §3.5 order: chart swings, range edges (the NR7 box edges on the bar the box stops growing), chart
   FVGs (quality q ≥ 0.45, MATH F-11b, the M129 BOS tracker kept), HTF FVGs (ungated, R-10; the Z2 arrival term with
   A′ floored at 0; beyond 15·atrE they are parked), registry pushes (STF and HTF pivots with their row as src, PD /
   PW / PM with formT = the R4-R6 `time[1]`, the sessions and the OR from M12), registry re-entry on τ mod 5 = 0 or a
   new entry (never `bar_index % 5`), park re-entry, promotion, ejection beyond 15·atrE (an HTF zone is parked with
   st 3, keeping maxAway, fill and its key), budget trim, registry and park caps. E7 rebuilds `lqRegions`.
5. **M05 regions (E7):** per side, the pool sorted by |P − C|; a region opens at the nearest and takes each next
   member within 0.75·A_t of its first member (bounded span, no chaining); centre (lo + hi)/2; primary = the nearest
   (ties: the smaller key); nIndep = distinct formT; srcMask; source families per member (structure, calendar,
   session, range, imbalance; a zone in the imbalance family only, R-57); RC_REGION_MULTI (nIndep ≥ 2) and
   RC_CONFLUENCE (≥ 2 families), R-13; ≤ 40 regions; display and reason codes only (weight 0).
6. **Style source switches (ARCH §17.2, R-11):** ten Auto / On / Off inputs (chart swings, HTF / STF swings, PD, PW,
   PM, sessions, EQ, range edges, chart FVG, HTF FVG); Auto follows the style column (Custom = Day Trading); EQ Off
   keeps the merge de-duplication without eqCount / RC_EQ; sessions run only up to 1h (S6's `sessOK`). Order Blocks
   and Breaker Blocks are inputs defaulting OFF in every style; the opening range stays S6's OR input (OFF).
7. **Constants (§01, ARCH §17.4):** ZONE_ATR 0.20, FVG_QMIN 0.45, DISP_MULT 1.2, REGION_SPAN 0.75, SAME_TK 0.5,
   POOL_CAP 40, REG_CAP 60, PARK_CAP 30, REGION_CAP 40, DEAD_CAP 64, ANCHOR_MAX 300, LOCK_BARS 3, LOCK_ATR 1.0,
   REENTRY_TAU 5 and the family bits; EQ_ATR 0.10 (S5) is the merge tolerance.
8. **Removed:** `Level` and its methods (`isLiquidity`, `isArray`, `inLockout`, `track`), `f_newLevel`, `f_findLiq`,
   `f_mergeAt`, `f_mergeLiq`, the v2 `f_anchorScan` / `f_pushExt`, `f_stackSide`, `f_trimFarthest`, and the inputs
   `useLiq`, `useMTFLiq`, `zoneATR`, `eqTol`, `clusATR`, `testATR`, `anchorMax`, `useKeyD`, `useKeyW`, `useSess`,
   `useFVG`, `useHTFFVG`, `fvgQMin`, `dispMult`, `poolMax`, `originBars`, `awayATR`.
- **Inputs:** 63 → 56 (−17 above; +10 source switches; `useOB` / `useBRK` / `orIn` moved to the Liquidity group).
  **Plots:** 32 of 64 (RC-PLOT, alertconditions included), 25 of the 31 transient.
- **Transient parity plots added** (9): "PARITY S7 dupKeys / mergeViol / arriveViol / deadLive / nPool / nReg / nPark
  / nRegion / nDead [L1]". **Retired** (15): the "PARITY S5 …" plots (M03 pivots, range box; gate passed at S5;
  behavioural/S5.sh reads them, so it no longer passes on the S7 file and its evidence is the recorded S5 gate).
- **New test files:** `behavioural/S7.sh`, `probes/s7_pool_probe.pine` (appended in PineTS only).

### Decisions
1. **Dead keys at S7 (interim E3, M06 takes over at S8):** pushed at a point's trade-through (states 7b / 8) and at a
   zone's delivery (12), and by the arrival guard (E-5); never at an ejection, a trim, a cap eviction, a raid-drop or
   a park eviction (R-2). The committed zone target that is touched leaves the pool without a dead key (v2's interim
   rule; M06's Z-rules replace it).
2. **Arrival guards per source:** chart swings, range edges and chart FVGs read the insertion bar's high / low (a range
   edge's window is unbroken by construction, and its anchor scan only finds the print); STF / HTF pivots read the arrival bar's high / low after an anchor
   scan from the chart bar on which the current STF / HTF bar opened (`sOpenB` / `hOpenB`); PD / PW / PM read the
   arrival bar only (their window ends at its open); HTF FVGs keep the `hOk` guard (`scanOk`); session levels read
   only the finalising bar's prints at or after E (`s12.xH` / `xL`; the S6 review residual); OB and breaker arrivals
   keep v2's rule (no trade-through guard), since they are OFF by default and outside Phase 6 parity scope.
3. **Same print:** within 0.5 tick on j's own candle (`printBar == anchorBar`) or inside j's window [wT0, wT1) for
   every windowed source (DOL §3.3 step 3; SUT-R's reading).
4. **The R-8 assert** counts, at creation and with its own loop, the live members of the merge class within 0.10·A_t
   (`s04.vMerge`); later pairs from A growth or outward merges are not counted (R-8).
5. **Breakers are OB kinds with RC_BREAKER** (DOL T11), not v2's kinds 6 / 7; names come from `f_levelName(kind, src,
   brk)`.
6. **Zones are priced at their near edge** (ARCH §6.1 `price`), so DOL Price for an FVG / OB target moves from v2's
   midpoint to the edge price meets first.
7. **Selection reads `st == ST_ACTIVE`:** a point level is selectable from the engine bar after its insertion, a zone
   once its lockout clears (R-1); the interim distance rank is unchanged.
8. **"HTF / STF Swings" is one switch:** On = both rows; Auto = both (Day, Custom), HTF only (Swing), none (Scalping).
9. **HTF FVG quality is not stored on `Liq`** (ARCH §6.1 has no quality field; R-10: ungated). `htfFQ` stays in the
   HTF request tuple (unchanged budget) with no reader at S7.
10. **Range edges come from the NR7 box** (DOL T6, E7 S15): on the bar the box stops growing, both edges, formT = the
    box window's first bar; `protH` / `protL` (named as a possible S7 source in the S5 notes) are not used.

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · interface names.** Card `f_insertLiq(...)`: the point insert (merge or create); zones enter through
  `f_insZone`, registry sources through `f_pushExt` and re-entry (R-4: registry sources reach `lqPool` only by
  re-entry). Card `deadKeys`: a `DeadRing` object (the key is a triple).
- **D2 · "Keep v2 merge-at-creation (`f_findLiq` / `f_mergeAt` / `f_mergeLiq`)":** rewritten as `f_mergeTarget` /
  `f_mergeInto` to DOL §3.3 and R-4 (earliest member on ties, frozen key, same-print rule, no-op merges not counted).
- **D3 · "internal p = 3 as attribute-only labels":** they stay M03 structure labels (`s03.evH3` / `evL3`); M04 inserts
  nothing from them (DOL §3.1, AI-15).
- **D4 · "Remove `f_stackSide`'s inner ×0.70 multiplier":** the S6 `f_stackSide` had no such multiplier; the function
  is removed (M05 regions replace stacks).
- **D5 · opening gaps** (card: OFF): not built, so no input (no placeholder logic); `KD_GAP` keeps its merge class.
- **D6 · ejection** moves from v2's step 3 (E3) to E6 step 8 (R-4); the parked zones' events move to E3 (R-7).
- **D7 · registry and park caps evict the farthest** (ARCH §6.1 `Ext` row; v2's park evicted the oldest).
- **D8 · `EJECT_ATRE` / `REENTRY_ATRE`** stay where S2 put them (end of §02, with the band constants).
- **D9 · card line references** (L1183-1230, L1243-1246, L1305, L2044) are DOL v2's; mapped to the S6 file by identifier.

### Harness findings
- **PineTS cost:** the recorded G4 runs take 13.94 / 9.54 / 14.46 ms/bar (NQ 1h with R7 / ES 5m / BTC 1h with R7)
  against S6's 7.59 / 6.39 / 8.27 (B10; about 1.5-1.8 times; the three runs share the machine). The assert block is
  about 6 % of it (ES 5m, first 3,000 bars: 10.51 ms/bar with it, 9.85 without, one run each). Not profiled further;
  the per-bar work is M04's scans (merge, live-key and dead-key checks over ≤ 40 + 30 + 64 objects, re-entry of ≤ 60
  registry entries every fifth τ), the anchor scans (≤ 300 bars, on arrivals only) and M05's sort. Not a TradingView
  figure; the Profiler check stays with S20 / P6-R1.
- **`--append` probes:** the shipped file's transient plot budget has room (25 of 31), but the probe adds 10 plots and
  last-bar labels, so it is appended in PineTS only (`probes/s7_pool_probe.pine`); `run_if_stale` keys appended runs
  on the probe's SHA-256 too.
- **Negative controls:** four one-anchor test copies (B7, ES 5m first 4,000 bars) show each assert fires: arrival
  guard removed → arriveViol > 0 on 3 bars; merge removed → mergeViol on 181; merge and the live-key check removed →
  dupKeys on 3,823; a traded point kept live → deadLive on 3,983.
- **Appended runs' `script_sha256`** is the SHA-256 of the concatenated source (script + probe), so `run_if_stale`
  keys them on its sidecar (script and probe SHA-256 and the arguments).

### Left for later steps (owner in brackets)
- Touches and `lastTouch` (M06 L4), the Watch states 7b-10, delivery at CE as M06's Z-rules, the segment break on a
  HOLE bar (R-3, start of E3) [S8]; `pPrior`, `rank`, `dAtr` as M17's cache [S10]; the region display [S17].
- **The session completeness residual** (S6 review: the first instance on the chart is partial): not implemented; it
  needs a ruling (a partial instance's H/L is not the session's), and it would change S6's reference parity.
- The 25 transient PARITY plots [S20].

### Acceptance evidence (S7 card)
- **G1-G5, B and G6:** PASS (gate entry above, 14:06-14:28 UTC).
- **G1:** validator 0 errors, 0 warnings (S6's inherited `nextId` warning is gone: the counter is an `M04State` field);
  APX lints 0 / 0 / 7 info.
- **G2:** pynescript parsed all 156 changed chunks against `snapshots/S6.pine`.
- **G3:** lints clean; RC-PLOT 32 of 64, 25 of 31 transient; RC-GLOB, RC-HIST and RC-DRAW clean; RC-COLL 0 blocking
  (16 inherited lines reported).
- **G4:** DOL Price is non-na on 100.00 / 99.87 / 97.41 % of bars after warm-up (NQ 1h with R7 / ES 5m / BTC 1h with
  R7).
- **G5:** IDENTICAL at 6 cuts on NQ 1h and GC 1h with intrabars, on DOL Price, the 15 S6 plots and the 9 S7 plots;
  the self-test is 12/12 on both (the card's interim G5 is DOL Price).
- **B2 (card):** dupKeys, mergeViol (creation bars, R-8), arriveViol (X-ARRIVE preview) and deadLive are 0 on every
  engine bar of NQ 1h, ES 5m, BTC 1h and the nine probe runs.
- **B3 (card):** maxima pool 40 / 24 / 38, registry 60 / 41 / 60, park 4 / 1 / 7, regions 23 / 18 / 28, dead ring 64
  (NQ / ES / BTC); never above the caps.
- **B4 (card):** every PD / PW (and PM on the Swing run) registry entry and calendar-keyed pool level on the last
  bar carries a reference key (0 bad on 4 runs); the latest levels are in `lqReg` exactly when the rule predicts.
- **B5-B7:** region invariants 0 on every engine bar; the switch masks equal ARCH §17.2 on every bar (Day 2015,
  Scalping 713, Swing 1530, Custom = Day, all On 2047, all Off 0); the four controls fire.
- **B8:** "PARITY S2 DOL Price" = "DOL Price" on every bar; DOL Price differs from S6 on 2,469 / 3,784 / 2,662 bars
  (NQ / ES / BTC: new sources per the style table, zones at their near edge, PM off in Day Trading); the interim
  ledger hit rate reads 0.764 / 0.683 / 0.634 against S6's 0.804 / 0.696 / 0.648 (reported, not a target).

`indicators/dol_engine.pine` was not edited. NOT RUN: TradingView compile, Bar Replay, realtime alerts, Profiler.

## S7 gate · 2026-12-10T14:41:42Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `c62128ff7d06c1aa7c985cd9e8ca03cb511d4e5b5940a6cc1f71417a8b8a8c09` (3846 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S6.pine` sha256 `8b3a7cd3f519b3d9106c6279de9c3a6214836b4e4662a0cb6bc44d3631fb9cbe`
- git HEAD `070dab3`; config line (gate_steps.conf): `S7|DOL Price,DOL Dist ATR [L2]|513|DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `8935639f6f80c99a02639ce822fa4576d4054714aad9a4f86a15477d9bbee9bc`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 0 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 7 info | file sha256 c62128ff7d06c1aa7c985cd9e8ca03cb511d4e5b5940a6cc1f71417a8b8a8c09
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S6.pine`)
```
OK c132_L285
OK c133_L290
OK c134_L291
OK c135_L292
OK c136_L293
OK c137_L294
OK c138_L295
OK c139_L296
OK c140_L297
OK c141_L298
OK c142_L299
OK c143_L300
OK c144_L301
OK c145_L302
OK c146_L303
OK c147_L305
OK c148_L306
OK c149_L307
OK c150_L308
OK c151_L309
OK c205_L397
OK c226_L438
OK c227_L450
OK c228_L452
OK c229_L454
OK c230_L456
OK c231_L458
OK c232_L460
OK c233_L462
OK c234_L464
OK c235_L466
OK c236_L468
OK c237_L470
OK c238_L471
OK c239_L473
OK c240_L476
OK c241_L477
OK c242_L478
OK c243_L479
OK c244_L480
OK c245_L481
OK c246_L482
OK c247_L483
OK c248_L484
OK c249_L485
OK c250_L486
OK c251_L487
OK c255_L494
OK c326_L697
OK c330_L746
OK c331_L775
OK c332_L808
OK c333_L822
OK c334_L839
OK c335_L857
OK c336_L864
OK c357_L1035
OK c358_L1054
OK c359_L1057
OK c360_L1060
OK c361_L1064
OK c362_L1073
OK c363_L1082
OK c364_L1086
OK c365_L1090
OK c366_L1094
OK c367_L1101
OK c368_L1108
OK c369_L1121
OK c372_L1142
OK c392_L1394
OK c393_L1409
OK c394_L1412
OK c395_L1415
OK c396_L1419
OK c397_L1423
OK c398_L1426
OK c399_L1430
OK c400_L1433
OK c401_L1438
OK c402_L1441
OK c427_L1742
OK c428_L1745
OK c429_L1746
OK c430_L1749
OK c446_L1801
OK c498_L1888
OK c569_L2059
OK c570_L2060
OK c571_L2061
OK c577_L2069
OK c587_L2098
OK c588_L2103
OK c589_L2104
OK c590_L2105
OK c591_L2106
OK c592_L2107
OK c593_L2108
OK c596_L2111
OK c605_L2121
OK c626_L2156
OK c628_L2186
OK c629_L2206
OK c631_L2273
OK c634_L2433
OK c642_L2464
OK c643_L2490
OK c644_L2500
OK c645_L2513
OK c646_L2527
OK c647_L2534
OK c648_L2555
OK c649_L2568
OK c650_L2577
OK c651_L2597
OK c652_L2625
OK c653_L2640
OK c654_L2654
OK c655_L2679
OK c656_L2691
OK c657_L2704
OK c658_L2717
OK c659_L2738
OK c660_L2748
OK c661_L2768
OK c662_L2780
OK c663_L2792
OK c664_L2807
OK c665_L2824
OK c666_L2837
OK c667_L2868
OK c668_L2923
OK c669_L2942
OK c670_L2961
OK c674_L3026
OK c678_L3030
OK c681_L3039
OK c682_L3041
OK c683_L3042
OK c684_L3043
OK c685_L3044
OK c689_L3070
OK c699_L3640
OK c710_L3665
OK c720_L3801
OK c721_L3811
OK c738_L3834
OK c739_L3838
OK c740_L3839
OK c741_L3840
OK c742_L3841
OK c743_L3842
OK c744_L3843
OK c745_L3844
OK c746_L3845
OK c747_L3846
SUMMARY: 156 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S7) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S7 schedule)
  section markers: present | statements: 2653 | request.* calls: 8 (8 unique; 58 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    2 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT    9 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 2 finding(s)
  L399: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L463: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "A chart swing or range edge within 0.10 ATR of a live level on the same side merges into it. On ...
--- L-TAG (REPORT): 9 finding(s), first 8 shown
  L2928: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src, f_has(lv.rc, RC_BRE...
  L3641: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src, f_has(activeLv.rc, RC_BREAKER))...
  L3644: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L3646: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar)
  L3723: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L3742: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L3797: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
  L3801: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(sweptPx, "Swept DOL Price", color = cBelow, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1801: expression f_ctxH(HTF_P, fvgMin, DISP_MULT) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1802: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1803: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S7)
  section markers: present | logical lines: 2653 | functions/methods: 116 (5 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_changedT) | globals: 636
  diff-aware blocking: on, 1041 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S6.pine
  plot counts: 32 of 64 (32 calls; 0 with a series colour) | transient parity plots: 25 of 31 :: PARITY S2 DOL Price, PARITY S6 sessIn [L3], PARITY S6 sessFinHx [L1], PARITY S6 sessFinLx [L1], PARITY S6 sessFinCode [L3], PARITY S6 slotIdx [L3], PARITY S6 thinWin [L3], PARITY S6 brkN [L3], PARITY S6 brkK1 [L3], PARITY S6 brkK2 [L3], PARITY S6 brkK3 [L3], PARITY S6 brkT [L3], PARITY S6 ev [L3], PARITY S6 evList [L3], PARITY S6 evParsed [L1], PARITY S6 evRejected [L1], PARITY S7 dupKeys [L1], PARITY S7 mergeViol [L1], PARITY S7 arriveViol [L1], PARITY S7 deadLive [L1], PARITY S7 nPool [L1], PARITY S7 nReg [L1], PARITY S7 nPark [L1], PARITY S7 nRegion [L1], PARITY S7 nDead [L1]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    16 finding(s): 0 blocking, 16 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 16 finding(s), first 8 shown (blocking first)
  L2109 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  fvgTrk = array.new<Zone>()
  L2110 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  obTrk  = array.new<Zone>()
  L2111 [report]: array.new without a stated maximum ("// cap N")
        > var array<Zone>  ifvgs  = array.new<Zone>()
  L2112 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   ghostB = array.new<box>()
  L2113 [report]: array.new without a stated maximum ("// cap N")
        > var array<label> ghostL = array.new<label>()
  L2130 [report]: array.new without a stated maximum ("// cap N")
        > var array<Trial> openT  = array.new<Trial>()
  L2135 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   ttHit  = array.new<int>()
  L2136 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> maeHit = array.new<float>()
plot rows: L3648 alertcondition=1, L3649 alertcondition=1, L3650 alertcondition=1, L3797 plot=1, L3799 plot=1, L3800 plot=1, L3801 plot=1, L3811 plot=1, L3820 plot=1, L3821 plot=1, L3822 plot=1, L3823 plot=1, L3824 plot=1, L3825 plot=1, L3826 plot=1, L3827 plot=1, L3828 plot=1, L3829 plot=1, L3830 plot=1, L3831 plot=1, L3832 plot=1, L3833 plot=1, L3834 plot=1, L3838 plot=1, L3839 plot=1, L3840 plot=1, L3841 plot=1, L3842 plot=1, L3843 plot=1, L3844 plot=1, L3845 plot=1, L3846 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 93406 ms | 29 plots | 6782 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6251, DOL Dist ATR [L2]:6251, Ledger hit rate [R]:5970, Swept DOL Price:877, PARITY S2 DOL Price:6251, PARITY S6 sessIn [L3]:6271, PARITY S6 sessFinHx [L1]:669, PARITY S6 sessFinLx [L1]:669, PARITY S6 sessFinCode [L3]:1087, PARITY S6 slotIdx [L3]:6271, PARITY S6 thinWin [L3]:6271, PARITY S6 brkN [L3]:6271, PARITY S6 brkK1 [L3]:6271, PARITY S6 brkK2 [L3]:6271, PARITY S6 brkK3 [L3]:3800, PARITY S6 brkT [L3]:6271, PARITY S6 ev [L3]:6271, PARITY S6 evList [L3]:6271, PARITY S6 evParsed [L1]:6271, PARITY S6 evRejected [L1]:6271, PARITY S7 dupKeys [L1]:6258, PARITY S7 mergeViol [L1]:6258, PARITY S7 arriveViol [L1]:6258, PARITY S7 deadLive [L1]:6258, PARITY S7 nPool [L1]:6258, PARITY S7 nReg [L1]:6258, PARITY S7 nPark [L1]:6258, PARITY S7 nRegion [L1]:6258, PARITY S7 nDead [L1]:6258
  |   live drawings at end: {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 c62128ff7d06c1aa7c985cd9e8ca03cb511d4e5b5940a6cc1f71417a8b8a8c09 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 93406 ms = 14.89 ms/bar (machine-dependent, not a TradingView figure) | 29 plots | 6782 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5758/5758 bars after warm-up (100.00 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 818/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 998/5758 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 3488/5758 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":2,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 87906 ms | 29 plots | 7026 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7969, DOL Dist ATR [L2]:7969, Ledger hit rate [R]:7690, Swept DOL Price:772, PARITY S2 DOL Price:7969, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:116, PARITY S6 sessFinLx [L1]:116, PARITY S6 sessFinCode [L3]:116, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:1723, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000, PARITY S7 dupKeys [L1]:7987, PARITY S7 mergeViol [L1]:7987, PARITY S7 arriveViol [L1]:7987, PARITY S7 deadLive [L1]:7987, PARITY S7 nPool [L1]:7987, PARITY S7 nReg [L1]:7987, PARITY S7 nPark [L1]:7987, PARITY S7 nRegion [L1]:7987, PARITY S7 nDead [L1]:7987
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 c62128ff7d06c1aa7c985cd9e8ca03cb511d4e5b5940a6cc1f71417a8b8a8c09 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 87906 ms = 10.99 ms/bar (machine-dependent, not a TradingView figure) | 29 plots | 7026 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7477/7487 bars after warm-up (99.87 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7477/7487 bars after warm-up (99.87 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 731/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7477/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 1603/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 118236 ms | 29 plots | 6488 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7656, DOL Dist ATR [L2]:7656, Ledger hit rate [R]:7699, Swept DOL Price:520, PARITY S2 DOL Price:7656, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:1333, PARITY S6 sessFinLx [L1]:1333, PARITY S6 sessFinCode [L3]:1333, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:0, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000, PARITY S7 dupKeys [L1]:7985, PARITY S7 mergeViol [L1]:7985, PARITY S7 arriveViol [L1]:7985, PARITY S7 deadLive [L1]:7985, PARITY S7 nPool [L1]:7985, PARITY S7 nReg [L1]:7985, PARITY S7 nPark [L1]:7985, PARITY S7 nRegion [L1]:7985, PARITY S7 nDead [L1]:7985
  |   live drawings at end: {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 c62128ff7d06c1aa7c985cd9e8ca03cb511d4e5b5940a6cc1f71417a8b8a8c09 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 118236 ms = 14.78 ms/bar (machine-dependent, not a TradingView figure) | 29 plots | 6488 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7293/7487 bars after warm-up (97.41 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7293/7487 bars after warm-up (97.41 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 509/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7293/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":1,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/NQ_5m.csv.gz@5, signals: DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 82685 ms, 29 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | PARITY S6 sessIn [L3]: 0/5771 | PARITY S6 sessFinHx [L1]: 0/5771 | PARITY S6 sessFinLx [L1]: 0/5771 | PARITY S6 sessFinCode [L3]: 0/5771 | PARITY S6 slotIdx [L3]: 0/5771 | PARITY S6 thinWin [L3]: 0/5771 | PARITY S6 brkN [L3]: 0/5771 | PARITY S6 brkK1 [L3]: 0/5771 | PARITY S6 brkK2 [L3]: 0/5771 | PARITY S6 brkK3 [L3]: 0/5771 | PARITY S6 brkT [L3]: 0/5771 | PARITY S6 ev [L3]: 0/5771 | PARITY S6 evList [L3]: 0/5771 | PARITY S6 evParsed [L1]: 0/5771 | PARITY S6 evRejected [L1]: 0/5771 | PARITY S7 dupKeys [L1]: 0/5771 | PARITY S7 mergeViol [L1]: 0/5771 | PARITY S7 arriveViol [L1]: 0/5771 | PARITY S7 deadLive [L1]: 0/5771 | PARITY S7 nPool [L1]: 0/5771 | PARITY S7 nReg [L1]: 0/5771 | PARITY S7 nPark [L1]: 0/5771 | PARITY S7 nRegion [L1]: 0/5771 | PARITY S7 nDead [L1]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | PARITY S6 sessIn [L3]: 0/5861 | PARITY S6 sessFinHx [L1]: 0/5861 | PARITY S6 sessFinLx [L1]: 0/5861 | PARITY S6 sessFinCode [L3]: 0/5861 | PARITY S6 slotIdx [L3]: 0/5861 | PARITY S6 thinWin [L3]: 0/5861 | PARITY S6 brkN [L3]: 0/5861 | PARITY S6 brkK1 [L3]: 0/5861 | PARITY S6 brkK2 [L3]: 0/5861 | PARITY S6 brkK3 [L3]: 0/5861 | PARITY S6 brkT [L3]: 0/5861 | PARITY S6 ev [L3]: 0/5861 | PARITY S6 evList [L3]: 0/5861 | PARITY S6 evParsed [L1]: 0/5861 | PARITY S6 evRejected [L1]: 0/5861 | PARITY S7 dupKeys [L1]: 0/5861 | PARITY S7 mergeViol [L1]: 0/5861 | PARITY S7 arriveViol [L1]: 0/5861 | PARITY S7 deadLive [L1]: 0/5861 | PARITY S7 nPool [L1]: 0/5861 | PARITY S7 nReg [L1]: 0/5861 | PARITY S7 nPark [L1]: 0/5861 | PARITY S7 nRegion [L1]: 0/5861 | PARITY S7 nDead [L1]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | PARITY S6 sessIn [L3]: 0/5938 | PARITY S6 sessFinHx [L1]: 0/5938 | PARITY S6 sessFinLx [L1]: 0/5938 | PARITY S6 sessFinCode [L3]: 0/5938 | PARITY S6 slotIdx [L3]: 0/5938 | PARITY S6 thinWin [L3]: 0/5938 | PARITY S6 brkN [L3]: 0/5938 | PARITY S6 brkK1 [L3]: 0/5938 | PARITY S6 brkK2 [L3]: 0/5938 | PARITY S6 brkK3 [L3]: 0/5938 | PARITY S6 brkT [L3]: 0/5938 | PARITY S6 ev [L3]: 0/5938 | PARITY S6 evList [L3]: 0/5938 | PARITY S6 evParsed [L1]: 0/5938 | PARITY S6 evRejected [L1]: 0/5938 | PARITY S7 dupKeys [L1]: 0/5938 | PARITY S7 mergeViol [L1]: 0/5938 | PARITY S7 arriveViol [L1]: 0/5938 | PARITY S7 deadLive [L1]: 0/5938 | PARITY S7 nPool [L1]: 0/5938 | PARITY S7 nReg [L1]: 0/5938 | PARITY S7 nPark [L1]: 0/5938 | PARITY S7 nRegion [L1]: 0/5938 | PARITY S7 nDead [L1]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | PARITY S6 sessIn [L3]: 0/6028 | PARITY S6 sessFinHx [L1]: 0/6028 | PARITY S6 sessFinLx [L1]: 0/6028 | PARITY S6 sessFinCode [L3]: 0/6028 | PARITY S6 slotIdx [L3]: 0/6028 | PARITY S6 thinWin [L3]: 0/6028 | PARITY S6 brkN [L3]: 0/6028 | PARITY S6 brkK1 [L3]: 0/6028 | PARITY S6 brkK2 [L3]: 0/6028 | PARITY S6 brkK3 [L3]: 0/6028 | PARITY S6 brkT [L3]: 0/6028 | PARITY S6 ev [L3]: 0/6028 | PARITY S6 evList [L3]: 0/6028 | PARITY S6 evParsed [L1]: 0/6028 | PARITY S6 evRejected [L1]: 0/6028 | PARITY S7 dupKeys [L1]: 0/6028 | PARITY S7 mergeViol [L1]: 0/6028 | PARITY S7 arriveViol [L1]: 0/6028 | PARITY S7 deadLive [L1]: 0/6028 | PARITY S7 nPool [L1]: 0/6028 | PARITY S7 nReg [L1]: 0/6028 | PARITY S7 nPark [L1]: 0/6028 | PARITY S7 nRegion [L1]: 0/6028 | PARITY S7 nDead [L1]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | PARITY S6 sessIn [L3]: 0/6104 | PARITY S6 sessFinHx [L1]: 0/6104 | PARITY S6 sessFinLx [L1]: 0/6104 | PARITY S6 sessFinCode [L3]: 0/6104 | PARITY S6 slotIdx [L3]: 0/6104 | PARITY S6 thinWin [L3]: 0/6104 | PARITY S6 brkN [L3]: 0/6104 | PARITY S6 brkK1 [L3]: 0/6104 | PARITY S6 brkK2 [L3]: 0/6104 | PARITY S6 brkK3 [L3]: 0/6104 | PARITY S6 brkT [L3]: 0/6104 | PARITY S6 ev [L3]: 0/6104 | PARITY S6 evList [L3]: 0/6104 | PARITY S6 evParsed [L1]: 0/6104 | PARITY S6 evRejected [L1]: 0/6104 | PARITY S7 dupKeys [L1]: 0/6104 | PARITY S7 mergeViol [L1]: 0/6104 | PARITY S7 arriveViol [L1]: 0/6104 | PARITY S7 deadLive [L1]: 0/6104 | PARITY S7 nPool [L1]: 0/6104 | PARITY S7 nReg [L1]: 0/6104 | PARITY S7 nPark [L1]: 0/6104 | PARITY S7 nRegion [L1]: 0/6104 | PARITY S7 nDead [L1]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | PARITY S6 sessIn [L3]: 0/6195 | PARITY S6 sessFinHx [L1]: 0/6195 | PARITY S6 sessFinLx [L1]: 0/6195 | PARITY S6 sessFinCode [L3]: 0/6195 | PARITY S6 slotIdx [L3]: 0/6195 | PARITY S6 thinWin [L3]: 0/6195 | PARITY S6 brkN [L3]: 0/6195 | PARITY S6 brkK1 [L3]: 0/6195 | PARITY S6 brkK2 [L3]: 0/6195 | PARITY S6 brkK3 [L3]: 0/6195 | PARITY S6 brkT [L3]: 0/6195 | PARITY S6 ev [L3]: 0/6195 | PARITY S6 evList [L3]: 0/6195 | PARITY S6 evParsed [L1]: 0/6195 | PARITY S6 evRejected [L1]: 0/6195 | PARITY S7 dupKeys [L1]: 0/6195 | PARITY S7 mergeViol [L1]: 0/6195 | PARITY S7 arriveViol [L1]: 0/6195 | PARITY S7 deadLive [L1]: 0/6195 | PARITY S7 nPool [L1]: 0/6195 | PARITY S7 nReg [L1]: 0/6195 | PARITY S7 nPark [L1]: 0/6195 | PARITY S7 nRegion [L1]: 0/6195 | PARITY S7 nDead [L1]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S7_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/GC_5m.csv.gz@5, signals: DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 16783 ms, 29 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | PARITY S6 sessIn [L3]: 0/587 | PARITY S6 sessFinHx [L1]: 0/587 | PARITY S6 sessFinLx [L1]: 0/587 | PARITY S6 sessFinCode [L3]: 0/587 | PARITY S6 slotIdx [L3]: 0/587 | PARITY S6 thinWin [L3]: 0/587 | PARITY S6 brkN [L3]: 0/587 | PARITY S6 brkK1 [L3]: 0/587 | PARITY S6 brkK2 [L3]: 0/587 | PARITY S6 brkK3 [L3]: 0/587 | PARITY S6 brkT [L3]: 0/587 | PARITY S6 ev [L3]: 0/587 | PARITY S6 evList [L3]: 0/587 | PARITY S6 evParsed [L1]: 0/587 | PARITY S6 evRejected [L1]: 0/587 | PARITY S7 dupKeys [L1]: 0/587 | PARITY S7 mergeViol [L1]: 0/587 | PARITY S7 arriveViol [L1]: 0/587 | PARITY S7 deadLive [L1]: 0/587 | PARITY S7 nPool [L1]: 0/587 | PARITY S7 nReg [L1]: 0/587 | PARITY S7 nPark [L1]: 0/587 | PARITY S7 nRegion [L1]: 0/587 | PARITY S7 nDead [L1]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | PARITY S6 sessIn [L3]: 0/677 | PARITY S6 sessFinHx [L1]: 0/677 | PARITY S6 sessFinLx [L1]: 0/677 | PARITY S6 sessFinCode [L3]: 0/677 | PARITY S6 slotIdx [L3]: 0/677 | PARITY S6 thinWin [L3]: 0/677 | PARITY S6 brkN [L3]: 0/677 | PARITY S6 brkK1 [L3]: 0/677 | PARITY S6 brkK2 [L3]: 0/677 | PARITY S6 brkK3 [L3]: 0/677 | PARITY S6 brkT [L3]: 0/677 | PARITY S6 ev [L3]: 0/677 | PARITY S6 evList [L3]: 0/677 | PARITY S6 evParsed [L1]: 0/677 | PARITY S6 evRejected [L1]: 0/677 | PARITY S7 dupKeys [L1]: 0/677 | PARITY S7 mergeViol [L1]: 0/677 | PARITY S7 arriveViol [L1]: 0/677 | PARITY S7 deadLive [L1]: 0/677 | PARITY S7 nPool [L1]: 0/677 | PARITY S7 nReg [L1]: 0/677 | PARITY S7 nPark [L1]: 0/677 | PARITY S7 nRegion [L1]: 0/677 | PARITY S7 nDead [L1]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | PARITY S6 sessIn [L3]: 0/754 | PARITY S6 sessFinHx [L1]: 0/754 | PARITY S6 sessFinLx [L1]: 0/754 | PARITY S6 sessFinCode [L3]: 0/754 | PARITY S6 slotIdx [L3]: 0/754 | PARITY S6 thinWin [L3]: 0/754 | PARITY S6 brkN [L3]: 0/754 | PARITY S6 brkK1 [L3]: 0/754 | PARITY S6 brkK2 [L3]: 0/754 | PARITY S6 brkK3 [L3]: 0/754 | PARITY S6 brkT [L3]: 0/754 | PARITY S6 ev [L3]: 0/754 | PARITY S6 evList [L3]: 0/754 | PARITY S6 evParsed [L1]: 0/754 | PARITY S6 evRejected [L1]: 0/754 | PARITY S7 dupKeys [L1]: 0/754 | PARITY S7 mergeViol [L1]: 0/754 | PARITY S7 arriveViol [L1]: 0/754 | PARITY S7 deadLive [L1]: 0/754 | PARITY S7 nPool [L1]: 0/754 | PARITY S7 nReg [L1]: 0/754 | PARITY S7 nPark [L1]: 0/754 | PARITY S7 nRegion [L1]: 0/754 | PARITY S7 nDead [L1]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | PARITY S6 sessIn [L3]: 0/844 | PARITY S6 sessFinHx [L1]: 0/844 | PARITY S6 sessFinLx [L1]: 0/844 | PARITY S6 sessFinCode [L3]: 0/844 | PARITY S6 slotIdx [L3]: 0/844 | PARITY S6 thinWin [L3]: 0/844 | PARITY S6 brkN [L3]: 0/844 | PARITY S6 brkK1 [L3]: 0/844 | PARITY S6 brkK2 [L3]: 0/844 | PARITY S6 brkK3 [L3]: 0/844 | PARITY S6 brkT [L3]: 0/844 | PARITY S6 ev [L3]: 0/844 | PARITY S6 evList [L3]: 0/844 | PARITY S6 evParsed [L1]: 0/844 | PARITY S6 evRejected [L1]: 0/844 | PARITY S7 dupKeys [L1]: 0/844 | PARITY S7 mergeViol [L1]: 0/844 | PARITY S7 arriveViol [L1]: 0/844 | PARITY S7 deadLive [L1]: 0/844 | PARITY S7 nPool [L1]: 0/844 | PARITY S7 nReg [L1]: 0/844 | PARITY S7 nPark [L1]: 0/844 | PARITY S7 nRegion [L1]: 0/844 | PARITY S7 nDead [L1]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | PARITY S6 sessIn [L3]: 0/920 | PARITY S6 sessFinHx [L1]: 0/920 | PARITY S6 sessFinLx [L1]: 0/920 | PARITY S6 sessFinCode [L3]: 0/920 | PARITY S6 slotIdx [L3]: 0/920 | PARITY S6 thinWin [L3]: 0/920 | PARITY S6 brkN [L3]: 0/920 | PARITY S6 brkK1 [L3]: 0/920 | PARITY S6 brkK2 [L3]: 0/920 | PARITY S6 brkK3 [L3]: 0/920 | PARITY S6 brkT [L3]: 0/920 | PARITY S6 ev [L3]: 0/920 | PARITY S6 evList [L3]: 0/920 | PARITY S6 evParsed [L1]: 0/920 | PARITY S6 evRejected [L1]: 0/920 | PARITY S7 dupKeys [L1]: 0/920 | PARITY S7 mergeViol [L1]: 0/920 | PARITY S7 arriveViol [L1]: 0/920 | PARITY S7 deadLive [L1]: 0/920 | PARITY S7 nPool [L1]: 0/920 | PARITY S7 nReg [L1]: 0/920 | PARITY S7 nPark [L1]: 0/920 | PARITY S7 nRegion [L1]: 0/920 | PARITY S7 nDead [L1]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | PARITY S6 sessIn [L3]: 0/1011 | PARITY S6 sessFinHx [L1]: 0/1011 | PARITY S6 sessFinLx [L1]: 0/1011 | PARITY S6 sessFinCode [L3]: 0/1011 | PARITY S6 slotIdx [L3]: 0/1011 | PARITY S6 thinWin [L3]: 0/1011 | PARITY S6 brkN [L3]: 0/1011 | PARITY S6 brkK1 [L3]: 0/1011 | PARITY S6 brkK2 [L3]: 0/1011 | PARITY S6 brkK3 [L3]: 0/1011 | PARITY S6 brkT [L3]: 0/1011 | PARITY S6 ev [L3]: 0/1011 | PARITY S6 evList [L3]: 0/1011 | PARITY S6 evParsed [L1]: 0/1011 | PARITY S6 evRejected [L1]: 0/1011 | PARITY S7 dupKeys [L1]: 0/1011 | PARITY S7 mergeViol [L1]: 0/1011 | PARITY S7 arriveViol [L1]: 0/1011 | PARITY S7 deadLive [L1]: 0/1011 | PARITY S7 nPool [L1]: 0/1011 | PARITY S7 nReg [L1]: 0/1011 | PARITY S7 nPark [L1]: 0/1011 | PARITY S7 nRegion [L1]: 0/1011 | PARITY S7 nDead [L1]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S7_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S7.sh`, sha256 `2b73c8ab1ec1720276792e73e700b1935b0eac0ec2f671d0585d1180fb3a4b6d`)
```
B1 · S7 static checks (comments stripped; ARCH §3.1 rows 04-05, §6.1, §6.2, §17.2, §20.2 R-2, R-4, R-7, R-56)
  29 v2 identifiers gone; 15 constants; 29 interfaces; dead ring writes in f_pushDead (6 lines), 3 call sites; E6 order 18 steps
B1: PASS
Runs (S7 = apex/APEX_ULTIMATE.pine sha256 c62128ff7d06c1aa…; probe apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine sha256 3b131ceb5fc6e966…)
  run   apex/APEX_TESTS/phase5/out/S7P_NQ60.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower apex/validation/data/NQ_5m.csv.gz@5 --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  reuse apex/APEX_TESTS/phase5/out/S7_ES5.json (script c62128ff7d06…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S7_NQ60.json (script c62128ff7d06…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S7_BTC60.json (script c62128ff7d06…, data 3167d04c12a7…)
  run   apex/APEX_TESTS/phase5/out/S7P_ES5_scalp.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --inputs apex/APEX_TESTS/phase5/out/s7_scalp.inputs.json --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7P_ES5.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7P_NQ60_swing.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower apex/validation/data/NQ_5m.csv.gz@5 --inputs apex/APEX_TESTS/phase5/out/s7_swing.inputs.json --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7P_BTC60.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --lower apex/validation/data/BTC_15m.csv.gz@15 --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7P_ES5_on.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 1500 --inputs apex/APEX_TESTS/phase5/out/s7_on.inputs.json --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7P_ES5_ob.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --inputs apex/APEX_TESTS/phase5/out/s7_ob.inputs.json --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7P_ES5_custom.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 1500 --inputs apex/APEX_TESTS/phase5/out/s7_custom.inputs.json --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7P_ES5_off.json <- apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 1500 --inputs apex/APEX_TESTS/phase5/out/s7_off.inputs.json --append apex/APEX_TESTS/phase5/probes/s7_pool_probe.pine --drawings
  run   apex/APEX_TESTS/phase5/out/S7C_mrg.json <- apex/APEX_TESTS/phase5/out/S7_cmrg.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000
  run   apex/APEX_TESTS/phase5/out/S7C_dup.json <- apex/APEX_TESTS/phase5/out/S7_cdup.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000
  run   apex/APEX_TESTS/phase5/out/S7C_arr.json <- apex/APEX_TESTS/phase5/out/S7_carr.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000
  run   apex/APEX_TESTS/phase5/out/S7C_dead.json <- apex/APEX_TESTS/phase5/out/S7_cdead.pine --data apex/validation/data/ES_5m.csv.gz --tf 5 --symbol ES --bars 4000
References (ref_s4_htf_levels.py sha256 761340af86e5c614…)
  reuse ref_s4_htf_levels_NQ_1h
  reuse ref_s4_htf_levels_ES_5m_b8000
  reuse ref_s4_htf_levels_BTC_1h_b8000
B2 · PARITY S7 asserts = 0 on every engine bar; B3 · caps (pool 40, registry 60, park 30, regions 40, dead ring 64)
  [S7_NQ60] nonzero/engine bars: dupKeys 0/6258, mergeViol 0/6258, arriveViol 0/6258, deadLive 0/6258; nPool max 40 (> 0 on 6256), nReg max 60 (> 0 on 6256), nPark max 4 (> 0 on 5526), nRegion max 23 (> 0 on 6256), nDead max 64 (> 0 on 6255)
  [S7_ES5] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 24 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 18 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7_BTC60] nonzero/engine bars: dupKeys 0/7985, mergeViol 0/7985, arriveViol 0/7985, deadLive 0/7985; nPool max 38 (> 0 on 7980), nReg max 60 (> 0 on 7984), nPark max 7 (> 0 on 4140), nRegion max 28 (> 0 on 7980), nDead max 64 (> 0 on 7978)
  [S7P_NQ60] nonzero/engine bars: dupKeys 0/6258, mergeViol 0/6258, arriveViol 0/6258, deadLive 0/6258; nPool max 40 (> 0 on 6256), nReg max 60 (> 0 on 6256), nPark max 4 (> 0 on 5526), nRegion max 23 (> 0 on 6256), nDead max 64 (> 0 on 6255)
  [S7P_ES5] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 24 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 18 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7P_BTC60] nonzero/engine bars: dupKeys 0/7985, mergeViol 0/7985, arriveViol 0/7985, deadLive 0/7985; nPool max 38 (> 0 on 7980), nReg max 60 (> 0 on 7984), nPark max 7 (> 0 on 4140), nRegion max 28 (> 0 on 7980), nDead max 64 (> 0 on 7978)
  [S7P_NQ60_swing] nonzero/engine bars: dupKeys 0/6258, mergeViol 0/6258, arriveViol 0/6258, deadLive 0/6258; nPool max 34 (> 0 on 6256), nReg max 60 (> 0 on 6256), nPark max 1 (> 0 on 4008), nRegion max 22 (> 0 on 6256), nDead max 64 (> 0 on 6255)
  [S7P_ES5_scalp] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 23 (> 0 on 7986), nReg max 28 (> 0 on 7892), nPark max 0 (> 0 on 0), nRegion max 17 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7P_ES5_ob] nonzero/engine bars: dupKeys 0/7987, mergeViol 0/7987, arriveViol 0/7987, deadLive 0/7987; nPool max 25 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 19 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S7P_ES5_custom] nonzero/engine bars: dupKeys 0/1487, mergeViol 0/1487, arriveViol 0/1487, deadLive 0/1487; nPool max 19 (> 0 on 1486), nReg max 19 (> 0 on 1420), nPark max 1 (> 0 on 79), nRegion max 16 (> 0 on 1486), nDead max 64 (> 0 on 1483)
  [S7P_ES5_on] nonzero/engine bars: dupKeys 0/1487, mergeViol 0/1487, arriveViol 0/1487, deadLive 0/1487; nPool max 19 (> 0 on 1486), nReg max 13 (> 0 on 1392), nPark max 0 (> 0 on 0), nRegion max 16 (> 0 on 1486), nDead max 64 (> 0 on 1483)
  [S7P_ES5_off] nonzero/engine bars: dupKeys 0/1487, mergeViol 0/1487, arriveViol 0/1487, deadLive 0/1487; nPool max 0 (> 0 on 0), nReg max 0 (> 0 on 0), nPark max 0 (> 0 on 0), nRegion max 0 (> 0 on 0), nDead max 0 (> 0 on 0)
B2: PASS
B3: PASS
B4 · PD / PW / PM levels in lqReg / lqPool on the last bar against ref_s4_htf_levels.py (exact keys)
  [S7P_NQ60] last bar 6270: D: reg 5 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 26377.5 (arrival 6270, not pushed): reg 0, pool 0, 0.1 atrE; L 25933.8 (arrival 6270): reg 1, pool 0, 5.2 atrE | W: reg 2 (0 bad), pool/park 1 (0 bad), keyed objects 1 (0 inside their level); latest H 25393 (arrival 6201, traded): reg 0, pool 0, 11.4 atrE; L 23941.5 (arrival 6201): reg 1, pool 0, 28.0 atrE | merged carriers (calendar source on a chart key) 2
  [S7P_ES5] last bar 7999: D: reg 8 (0 bad), pool/park 1 (0 bad), keyed objects 1 (0 inside their level); latest H 6915.5 (arrival 7753): reg 1, pool 0, 1.0 atrE; L 6841.5 (arrival 7753, not pushed, traded): reg 0, pool 0, 9.5 atrE | W: reg 5 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 6983.75 (arrival 7753): reg 1, pool 0, 10.8 atrE; L 6828.5 (arrival 7753, not pushed, traded): reg 0, pool 0, 11.4 atrE | merged carriers (calendar source on a chart key) 1
  [S7P_BTC60] last bar 7999: D: reg 11 (0 bad), pool/park 0 (0 bad), keyed objects 3 (0 inside their level); latest H 12.74 (arrival 7992): reg 1, pool 0, 5.1 atrE; L 11.93 (arrival 7992): reg 1, pool 1, 3.9 atrE | W: reg 1 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 12.35 (arrival 7920, traded): reg 0, pool 0, 0.8 atrE; L 11.03 (arrival 7920): reg 1, pool 0, 13.9 atrE | merged carriers (calendar source on a chart key) 5
  [S7P_NQ60_swing] last bar 6270: D: reg 8 (0 bad), pool/park 1 (0 bad), keyed objects 1 (0 inside their level); latest H 26377.5 (arrival 6270, not pushed): reg 0, pool 0, 0.1 atrE; L 25933.8 (arrival 6270): reg 1, pool 1, 5.2 atrE | W: reg 2 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 25393 (arrival 6201, traded): reg 0, pool 0, 11.4 atrE; L 23941.5 (arrival 6201): reg 1, pool 0, 28.0 atrE | M: reg 2 (0 bad), pool/park 0 (0 bad), keyed objects 0 (0 inside their level); latest H 25250 (arrival 6024, traded): reg 0, pool 0, 13.1 atrE; L 22961.5 (arrival 6024): reg 1, pool 0, 39.3 atrE | merged carriers (calendar source on a chart key) 2
B4: PASS
B5 · M05 region invariants and pool states (probe, every engine bar of every probe run)
  [S7P_NQ60] nonzero/engine bars: span 0/6258, prim 0/6258, count 0/6258, cover 0/6258, bits 0/6258, state 0/6258, key 0/6258; bars with fewer regions than members 6241
  [S7P_ES5] nonzero/engine bars: span 0/7987, prim 0/7987, count 0/7987, cover 0/7987, bits 0/7987, state 0/7987, key 0/7987; bars with fewer regions than members 7558
  [S7P_BTC60] nonzero/engine bars: span 0/7985, prim 0/7985, count 0/7985, cover 0/7985, bits 0/7985, state 0/7985, key 0/7985; bars with fewer regions than members 7741
  [S7P_NQ60_swing] nonzero/engine bars: span 0/6258, prim 0/6258, count 0/6258, cover 0/6258, bits 0/6258, state 0/6258, key 0/6258; bars with fewer regions than members 6029
  [S7P_ES5_scalp] nonzero/engine bars: span 0/7987, prim 0/7987, count 0/7987, cover 0/7987, bits 0/7987, state 0/7987, key 0/7987; bars with fewer regions than members 7473
  [S7P_ES5_ob] nonzero/engine bars: span 0/7987, prim 0/7987, count 0/7987, cover 0/7987, bits 0/7987, state 0/7987, key 0/7987; bars with fewer regions than members 7703
  [S7P_ES5_custom] nonzero/engine bars: span 0/1487, prim 0/1487, count 0/1487, cover 0/1487, bits 0/1487, state 0/1487, key 0/1487; bars with fewer regions than members 1342
  [S7P_ES5_on] nonzero/engine bars: span 0/1487, prim 0/1487, count 0/1487, cover 0/1487, bits 0/1487, state 0/1487, key 0/1487; bars with fewer regions than members 1328
  [S7P_ES5_off] nonzero/engine bars: span 0/1487, prim 0/1487, count 0/1487, cover 0/1487, bits 0/1487, state 0/1487, key 0/1487; bars with fewer regions than members 0
B5: PASS
B6 · style source switches (ARCH §17.2): mask on every bar and the sources present on the last bar
  [S7P_NQ60] Day: mask 2015 on 6271 of 6271 bars; last-bar sources [1, 2, 3, 4, 5, 6, 7, 9, 13]
  [S7P_ES5] Day: mask 2015 on 8000 of 8000 bars; last-bar sources [0, 1, 3, 4, 5, 6, 7, 9, 12, 13]
  [S7P_BTC60] Day: mask 2015 on 8000 of 8000 bars; last-bar sources [0, 1, 2, 3, 4, 5, 6, 7, 9, 13]
  [S7P_NQ60_swing] Swing: mask 1530 on 6271 of 6271 bars; last-bar sources [2, 3, 4, 5, 6, 7, 8, 9]
  [S7P_ES5_scalp] Scalping: mask 713 on 8000 of 8000 bars; last-bar sources [0, 3, 4, 5, 6, 9, 13]
  [S7P_ES5_ob] Day: mask 2015 on 8000 of 8000 bars; last-bar sources [0, 1, 3, 4, 5, 6, 7, 9, 12, 13]
  [S7P_ES5_custom] Custom: mask 2015 on 1500 of 1500 bars; last-bar sources [0, 1, 2, 3, 4, 5, 6, 9, 12, 13]
  [S7P_ES5_on] On: mask 2047 on 1500 of 1500 bars; last-bar sources [0, 1, 3, 4, 5, 6, 9, 12, 13]
  [S7P_ES5_off] Off: mask 0 on 1500 of 1500 bars; last-bar sources []
B6: PASS
B7 · negative controls (ES 5m, first 4,000 bars): each assert fires on its test copy
  [S7C_arr] arriveViol > 0 on 3 bars (need > 0)
  [S7C_mrg] mergeViol > 0 on 181 bars (need > 0)
  [S7C_dup] dupKeys > 0 on 3823 bars (need > 0)
  [S7C_dead] deadLive > 0 on 3983 bars (need > 0)
B7: PASS
B8 · regression: PARITY S2 DOL Price = DOL Price on S7 (gated); DOL Price against S6 (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S6 2469 bars differ (first 15); bars with a target S7 6251, S6 6256; ledger hit rate S7 0.7639275766016713, S6 0.8037974683544303
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S6 3784 bars differ (first 14); bars with a target S7 7969, S6 7973; ledger hit rate S7 0.6828703703703703, S6 0.6958066808813077
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S6 2662 bars differ (first 64); bars with a target S7 7656, S6 7695; ledger hit rate S7 0.6336109008327026, S6 0.6480286738351254
B8: PASS
B9 · provider bookkeeping: missing timeframes and unknown tickers (0 required)
  [S7_NQ60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7_ES5] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7_BTC60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_NQ60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_BTC60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_NQ60_swing] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_scalp] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_ob] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_custom] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_on] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S7P_ES5_off] missing_timeframes [], unknown_tickers [], runtime warnings 0
B9: PASS
B10 · PineTS ms/bar, S7 against S6 (reported, not gated)
  [NQ60] S7 14.89 ms/bar (6271 bars, 93406 ms); S6 7.59 ms/bar (6271 bars, 47617 ms)
  [ES5] S7 10.99 ms/bar (8000 bars, 87906 ms); S6 6.39 ms/bar (8000 bars, 51142 ms)
  [BTC60] S7 14.78 ms/bar (8000 bars, 118236 ms); S6 8.27 ms/bar (8000 bars, 66141 ms)
B10: REPORTED
B11 · validator: 0 errors and no new error or warning against S6
  S6: 0 errors, 1 warnings; lints 0/0/7
  S7: 0 errors, 0 warnings; lints 0/0/7
    gone vs S6 (0 vs 1): validator|S3|1|[S#] Accumulator lifetime does not match its meaning. 'nextId' is declared with var, so it persists across bars and this loop
B11: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
- `apex/validation/data/NQ_5m.csv.gz` sha256 `7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5`
- `apex/validation/data/BTC_15m.csv.gz` sha256 `f2560b145909d201bff3f15fd6172fb1457c7df354412f621ef4e1e2babf9417`
- `apex/validation/data/GC_5m.csv.gz` sha256 `cad66268742c24be606ed263970c60579f27a4992f48de36badb82b783217e1a`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S7.pine` sha256 `c62128ff7d06c1aa7c985cd9e8ca03cb511d4e5b5940a6cc1f71417a8b8a8c09`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S7 GATE: PASS**

## S7 independent review · 2026-12-10

**Scope.** I reviewed the S7 diff from `snapshots/S6.pine` (sha256 `8b3a7cd3…`) to writer commit `070dab3` (file
sha256 `1dae7373…`, +1,040 / −603 lines) against these sources:
- the S7 card (BUILD_PLAN, S7) and the §1 gate;
- ARCH §3.3 E-5, §4.2 E3 / E6 / E7, §6.1 (`Liq`, `Ext`, `Region`), §6.2, §8.1, §16.1 (R4-R6 validity), §17.2
  (style source switches), §17.4, §17.5, §20.2 R-1-R-14, R-56 and R-57;
- DOL §3 (T1-T11, §3.3 merge, §3.4 registry, §3.5 order), §4 (regions), §5.5 invariants, §15; FEATURE_REGISTRY LIQ-02;
- SUT-R `apex/APEX_TESTS/phase6/ref/sutr_liquidity.py` (`merge_into`, `insert_point`, `arrival_ok`, `zone_arrival`,
  `push_ext`, `room_for`, `step_m04`, `step_m05`) and the rulings follow-ups of 2026-12-10 in its README.

I checked these in the docs mirror: `math.round(number)` returns an int (series int without `precision`), which the
`dTk` fix relies on; `and` / `or` evaluate lazily (`f_has`'s `b > 0 and math.floor(rc / b) % 2 == 1` never divides by 0);
int division keeps the fraction, which is why `f_has` floors; `int` UDT fields with an `na` default.

**Gate before any change.** I ran a dry run (`step_gate.sh 7 --no-record`, 14:29-14:41 UTC) on the writer's file
(sha256 `1dae7373…`). G1-G4 passed as in the writer's entry: validator 0 errors / 0 warnings, APX lints 0 / 0 / 7
info; G2 156 chunks parsed; RC-PLOT 32 / 64 with 25 / 31 transient; G4 PASS on NQ 1h, ES 5m and BTC 1h. I stopped it
at G5 to edit the file. G5 and B ran in full on this sha in the writer's recorded gate, and in full on the fixed file
in the recorded gate after the fixes (entry 2026-12-10T14:41:42Z above).

### Findings fixed
- **R-S7-1 · RC_REENTRY missing on the merge path (ARCH §20.2 R-4).**
  - R-4 sets `RC_REENTRY` "on every registry or park entrant". The rulings follow-ups (SUT-R README, R-L6; 2026-12-10)
    state that this includes the pool member a registry entry merges into, and SUT-R `merge_into` sets it.
  - The Pine set it only when a re-entry created a pool object (`f_insertLiq`) and when a parked zone returned.
  - Fix: `f_mergeInto` takes `reentry` and sets `RC_REENTRY` with its own `f_setBit` (the helper sets one bit per
    call); `f_insertLiq` passes it on the merge path. A merge that changes nothing is still not counted; the first
    re-entry merge into a member now counts, because its `rc` changes (SUT-R's rule: `rc` is in the compared fields).
  - Comments on `f_insertLiq` and `f_reenterReg` now say "on creation or merge".
- **R-S7-2 · PD / PW / PM dropped on their own timeframe (ARCH §16.1, DOL T3, FEATURE_REGISTRY LIQ-02).**
  - ARCH §16.1: "when equal, the level comes from the chart's own `high[1]`/`low[1]` (identical values); when below,
    the source is off". DOL T3 and LIQ-02 say the same. `pdH` / `pdL` / `pdT` (and W, M) already implement it.
  - E6 kept v2's `chSec < secD` (`secW`, `secM`) on the three pushes, so a daily chart had no PD candidate, a weekly
    chart no PW, a monthly chart no PM. The writer did not list this as a deviation.
  - Fix: the three guards are removed. Above the period the level is na, so `f_pushExt` (`not na(px)`) inserts
    nothing and `newD` / `newW` / `newM` are false; below it nothing changes. On the period's own timeframe the period
    tracker matches (`dTrkH` = `high[1]`, `dTrkHB` = `bar_index − 1`), so the print is the previous bar.
  - The E6 comment now states the rule.
- **R-S7-3 · `Liq.dTk` declared float.** ARCH §6.1 declares `int dTk = na`, and R-19 defines dTk = round(abs(P − C) /
  mintick). The only writer assigns `math.round(…)`, an int. The field is now `int`.
- **R-S7-4 · Interim-target tooltip incomplete.** It said a fair value gap or order block becomes Active "once price
  has left it by 1 ATR". `f_promote` also requires a chart zone to be 3 bars past its confirmation (LOCK_BARS, DOL Z1,
  R-1). The tooltip now says "(a chart one also 3 bars after it was confirmed)".

**Effect of the fixes.**
- Plots: every plotted value and alert of the recorded gate's G4 runs (NQ 1h full, ES 5m and BTC 1h first 8,000)
  and of its nine B probe runs is identical to the runs on the writer's file: 0 of 645,859 (G4) and 0 of 1,912,638
  (probe runs) values differ, alert lists equal. The only drawing differences are the tooltip text (R-S7-4) and the
  probe's last-bar pool labels: 6 labels (NQ 1h, BTC 1h × 3, the ES 5m sessions-On and custom-session runs) whose
  `rc` is 2,048 (`RC_REENTRY`) higher (R-S7-1); nothing else changed.
- RC_REENTRY (PineTS probe appended to both files, ES 5m first 3,000 bars): pool members carrying `RC_REENTRY`,
  summed over bars, 6,323 before and 12,288 after (at most 10 and 12 on one bar); 0 of 87,000 plotted values differ.
  No plot, label or selection reads `RC_REENTRY` at S7.
- PD on a daily chart (NQ 1D, 277 bars, probe appended): PD registry entries at most 0 before and 45 after; pool
  members with the PD source bit at most 0 before and 36 after (on 263 bars). PW entries stay present on both (at most
  23 and 16; the PD entries now share the registry and pool caps). The gate data (1h, 5m) is unaffected.

### Checked and left unchanged
- **Style source switches (§17.2, R-11).** The ten Auto / On / Off inputs map to the §17.2 table per style (I compared
  the mapping line by line; the behavioural script also checks the masks on every bar of its style runs).
- **Insert API and E6 order (DOL §3.5).** Chart swings, range edges, chart FVG, HTF FVG, registry pushes (STF, HTF, PD,
  PW, PM, sessions, OR), registry re-entry, park re-entry, promotion, ejection, trim, registry cap, park cap. Registry
  sources reach `lqPool` only through `f_reenterReg` (`countEq` false), on τ mod 5 = 0 or a new push, never
  `bar_index % 5`.
- **Keys and merge.** The key (kind, keyTk, formT) is fixed at creation; an outer print moves price, the bounds and
  `anchorBar`, never the key. Merge classes {BSL, RNG_H} / {SSL, RNG_L}; zones and KD_GAP never merge with points.
  The target is the nearest member within 0.10·A, ties to the smaller id. The same-print rule (0.5 tick, own candle
  or window) equals SUT-R's; its window-length condition cannot differ in practice because registry entrants never
  count EQ.
- **Room rule and trim.** A full pool admits a re-entry only when strictly nearer than the farthest member other than
  the committed target, which is then trimmed; trim and caps drop the farthest, ties to the larger key (R-4).
- **Dead keys (R-2).** One write path (`f_pushDead`), 64 entries, FIFO, unique. Pushes only at a point's
  trade-through, a zone's delivery, a park delivery and an arrival-guard rejection; never at ejection, trim, cap,
  raid-drop or park eviction.
- **Arrival guards (E-5) and HOLE (R-3).** STF / HTF pivot anchor scans start at `sOpenB` / `hOpenB` (SUT-R
  `barAt(confT)`); `f_anchorScan` equals SUT-R `anchor_scan`; the HTF FVG keeps the `hOk` guard, A′ = ATR14[1]
  floored at 0, pool or park at 15·atrE, formT = the middle candle; chart FVG HOLE window (t − 2, t]; range edges
  `rgK` = bar_index − bxT0 + 9 with the `bxFz` freeze flag; session levels read the finalising bar's prints at or
  after E only (`s12.xH` / `xL`, the S6 review residual).
- **F-11b FVG quality and the BOS tracker.** The reset is unconditional and read before the pivot update.
- **Promotion (R-1) and ejection.** Points promote on the next engine bar; chart zones need 3 bars and maxAway ≥ 1 A′,
  HTF zones maxAway ≥ 1 A′. Ejection beyond 15·atrE, at E6 step 8 (D6).
- **M05 regions (DOL §4, R-13, R-57).** Span 0.75·A from the first (nearest) member, centre (lo + hi)/2, primary the
  nearest (ties to the smaller key), nIndep = distinct formT, the family mask counts a zone in the imbalance family
  only; `RC_REGION_MULTI` / `RC_CONFLUENCE`. The algorithm equals SUT-R `step_m05`. Display only, weight 0.
- **E3 order.** Pool, park, raid-drop. `dataOK` guarantees atrE > 0 wherever it divides.
- **Repaint and budget.** All inserts run in the confirmed engine block; HTF reads use [1] with `lookahead_on`; no
  backdated pivot; RC-PLOT 32 / 64, 25 / 31 transient; RC-COLL has no blocking finding (its 16 reports are inherited
  lines); `indicators/dol_engine.pine` untouched.
- **Honesty.** The APX lints pass; the interim target shows its distance with its type tag and says that no score and
  no probability are computed.

### Writer deviations reviewed
- **Decisions 1-10.** Accepted. Decision 2 (OB and breaker arrivals keep v2's rule): E-5 names only the new-period
  arrivals (R4-R6, R1 / R2 pivots, HTF FVGs) as guarded, and OBs are OFF by default.
- **D1-D9.** Accepted as recorded.
- **D10, recorded here (the writer did not list it).** The `chSec < secD / secW / secM` guards on the PD / PW / PM
  pushes (v2's rule). Fixed as R-S7-2.

### Residual (not fixed; owner in brackets)
- **[architect / Phase 6] Display-source tie among sessions.** `f_srcOrder` ranks all five session sources equally
  (DOL §3.3 names one "session" group) and keeps the earlier member's source; SUT-R orders ASIA > LDN > NYAM > NYPM >
  CUSTOM. A member merged from two sessions can carry a different `src` in the Pine and in SUT-R. A name only, never
  a weight.
- **[S8] Trade-through after skipped bars (R-56, R-7).** The interim E3 tests the engine bar's own high / low; R-56
  replaces them with the max high / min low since the last engine bar. Non-engine bars need `dataOK` false (na OHLC or
  A ≤ 0), so the gate data has none after warm-up. M06 owns E3 at S8.
- **[S8] The committed zone target that is touched** leaves the pool without a dead key (writer decision 1, v2's
  interim rule; M06's Z-rules replace it).
- **[Phase 6 / SUT-R] Session arrival guard.** The Pine reads only the finalising bar's prints at or after E; SUT-R
  reads the whole finalising bar. They differ only for a bar that straddles both S and E (the opening range or a short
  custom session on ≥ 30m charts; both OFF by default). The Pine's reading is the S6 review's intent.
- **[S10] Incumbents.** The room rule and trim protect only the committed target (`activeId`); T± arrive with M17.
- **[architect] Session completeness** (the writer's residual: a partial first instance needs a ruling).
- **[S20] TradingView compile, Bar Replay and the Profiler** were not run; PineTS is an offline approximation.

### Gate after the fixes
- **Recorded entry:** 2026-12-10T14:41:42Z above. The file and `snapshots/S7.pine` both have sha256 `c62128ff…`
  (3,846 lines).
- **G1-G5 and B1-B11:** PASS (B10 reported).
- **G1:** validator 0 errors, 0 warnings; APX lints 0 / 0 / 7 info. **G2:** 156 chunks parsed. **G3:** RC-PLOT 32 /
  64, 25 / 31 transient.
- **G5:** IDENTICAL at all 6 cuts on NQ 1h and GC 1h; self-test 12 / 12 on both.
- **B7:** each negative control still fires (arriveViol on 3 bars, mergeViol on 181, dupKeys on 3,823, deadLive on
  3,983). **B8:** PARITY S2 DOL Price 0 mismatches on all three runs.
- **B10 (reported):** PineTS 14.89 / 10.99 / 14.78 ms/bar (NQ 1h / ES 5m / BTC 1h), against the writer's 13.94 / 9.54
  / 14.46 (the runs share a loaded machine); the fixes add no loop.
- **Commit note:** the Pine edit reached the branch in `0630b1b` ("dev-notes: sync research and workflow state", a
  concurrent workflow's commit made at 14:56 UTC while this gate ran, which staged the edited file); the file at
  that commit has sha256 `c62128ff…`, the gated one. The commit "APEX Phase 5 S7 review fixes" adds
  `snapshots/S7.pine` and this log.

### Orchestrator note: 2026-12-10 18:22 UTC (S8 writer stopped)
The S8 writer was stopped at ~17:50 UTC by the 5-hour usage limit (reset 18:00 UTC) while implementing M06 lifecycle and M07 imbalance. Its partial edit of `apex/APEX_ULTIMATE.pine` (about +540 / -70 lines against the S7 review commit feeaa2d) is committed as WIP by `dev-notes/sync.sh` in the next sync commit; no gate was run on it and `snapshots/S8.pine` does not exist yet. The resumed S8 writer must diff the file against `snapshots/S7.pine`, finish or redo the WIP against the S8 card, and run the full S8 gate before its own commit.

## S8 gate · 2026-12-10T19:13:48Z

- file: `apex/APEX_ULTIMATE.pine` sha256 `8accd73c189900ae177b2711b5ff553d26d425c7e1cd255a4b15474d1becf728` (4409 lines); G2 baseline `apex/APEX_TESTS/phase5/snapshots/S7.pine` sha256 `c62128ff7d06c1aa7c985cd9e8ca03cb511d4e5b5940a6cc1f71417a8b8a8c09`
- git HEAD `c813fe0`; config line (gate_steps.conf): `S8|DOL Price,DOL Dist ATR [L2]|513|DOL Price,Swept DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1],PARITY S8 ev [L3],PARITY S8 evAny [L3],PARITY S8 inv [L1],PARITY S8 nWatch [L1],PARITY S8 im [L3],PARITY S8 nZone [L1]|0|`
- tools: node v22.23.5, PineTS 0.13.1, validator 0.4.3
  - `apex/APEX_TESTS/phase5/step_gate.sh` sha256 `8935639f6f80c99a02639ce822fa4576d4054714aad9a4f86a15477d9bbee9bc`
  - `apex/APEX_TESTS/phase5/lint_apex.sh` sha256 `f7fa1c2c06a7603badcaf175bc2087ec8113585b2e46a05b9eaf82b87acfd393`
  - `apex/APEX_TESTS/phase5/lint_selftest.sh` sha256 `dcfcbddbf763fffdbc6fd9615bc14010f4b5eef945057bdf9d087447925bde6d`
  - `apex/APEX_TESTS/phase5/reality_apex.mjs` sha256 `12f8ba080e6e4f8350911534d23d807286e176eaa2101582a0344ce654f3162a`
  - `apex/APEX_TESTS/phase5/gate_eval.mjs` sha256 `b192560f5bc98d82102e6f67fa455a0f10da06cd645302cc14d444be67e36cf7`
  - `apex/APEX_TESTS/phase5/compare_runs.mjs` sha256 `69613b2209869bbc9c526862cb0dcebfa9d8de2a5783a53bc6600006c0ae5769`
  - `apex/validation/pine/validate.cjs` sha256 `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287`
  - `apex/validation/pine/run_pinets.mjs` sha256 `1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`
  - `apex/validation/pine/repaint_test.mjs` sha256 `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`
  - `dev-notes/tools/pine_parse.sh` sha256 `198e7850cf2df118f98394e986a446c1dab9a7241e42955d121abfce5cc681c8`

### G1 static
```
  validator 0.4.3: 0 errors, 0 warnings, 0 info | APEX lints APX1-7: 0 errors, 0 warnings, 6 info | file sha256 8accd73c189900ae177b2711b5ff553d26d425c7e1cd255a4b15474d1becf728
  pass  validator errors = 0 (need 0)
  pass  APX1/APX3 errors = 0 (need 0)
  pass  APX6/APX7 findings = 0 (need 0)
  pass  unsuppressed APX2 warnings = 0 (need 0: fix, or suppress with a written reason)
  pass  unsuppressed APX3 warnings = 0 (need 0 from S3 on: fix, or suppress with a written reason)
  pass  APX suppressions without a written reason = 0
G1: PASS
```
### G2 syntax (pynescript, changed chunks vs `apex/APEX_TESTS/phase5/snapshots/S7.pine`)
```
OK c025_L157
OK c146_L320
OK c147_L323
OK c148_L324
OK c149_L325
OK c150_L326
OK c151_L327
OK c152_L328
OK c153_L329
OK c154_L330
OK c155_L331
OK c156_L332
OK c157_L334
OK c158_L335
OK c159_L336
OK c160_L337
OK c161_L338
OK c162_L340
OK c163_L341
OK c164_L342
OK c165_L346
OK c166_L347
OK c167_L348
OK c168_L349
OK c169_L350
OK c170_L351
OK c171_L352
OK c172_L353
OK c173_L354
OK c277_L537
OK c284_L554
OK c285_L559
OK c308_L607
OK c309_L610
OK c350_L822
OK c351_L857
OK c352_L877
OK c353_L916
OK c354_L938
OK c422_L1559
OK c423_L1565
OK c424_L1569
OK c469_L1932
OK c594_L2192
OK c595_L2196
OK c596_L2197
OK c603_L2213
OK c616_L2240
OK c617_L2243
OK c618_L2244
OK c619_L2245
OK c620_L2246
OK c621_L2248
OK c622_L2249
OK c623_L2250
OK c624_L2251
OK c625_L2252
OK c626_L2253
OK c673_L2653
OK c674_L2672
OK c675_L2704
OK c676_L2728
OK c677_L2738
OK c678_L2741
OK c679_L2744
OK c680_L2747
OK c681_L2750
OK c682_L2753
OK c683_L2757
OK c684_L2761
OK c691_L2863
OK c692_L2878
OK c693_L2886
OK c697_L2950
OK c698_L2962
OK c703_L3052
OK c705_L3079
OK c706_L3098
OK c707_L3109
OK c708_L3126
OK c709_L3201
OK c710_L3244
OK c711_L3260
OK c719_L3459
OK c720_L3486
OK c721_L3487
OK c722_L3491
OK c723_L3492
OK c724_L3493
OK c725_L3494
OK c726_L3495
OK c730_L3500
OK c731_L3502
OK c735_L3528
OK c740_L4151
OK c745_L4173
OK c746_L4176
OK c747_L4179
OK c750_L4184
OK c756_L4199
OK c793_L4387
OK c794_L4402
OK c795_L4403
OK c796_L4404
OK c797_L4405
OK c798_L4406
OK c799_L4407
OK c800_L4408
OK c801_L4409
SUMMARY: 109 chunks checked; see FAIL lines above (none = all parsed)
G2: PASS
```
### G3 APEX lints (ARCH §7.3; schedule for S8) and Pine-reality checks (BUILD_PLAN §1)
```
lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)
  ok   bad.pine L-PCT: 4 finding(s) (expected 4)
  ok   bad.pine L-WORDS: 1 finding(s) (expected 1)
  ok   bad.pine L-LBI: 2 finding(s) (expected 2)
  ok   bad.pine L-TIME: 2 finding(s) (expected 2)
  ok   bad.pine L-REQ: 6 finding(s) (expected 6)
  ok   bad.pine L-TAG: 2 finding(s) (expected 2)
  ok   good.pine L-PCT: 0 finding(s) (expected 0)
  ok   good.pine L-WORDS: 0 finding(s) (expected 0)
  ok   good.pine L-LBI: 0 finding(s) (expected 0)
  ok   good.pine L-TIME: 0 finding(s) (expected 0)
  ok   good.pine L-REQ: 0 finding(s) (expected 0)
  ok   good.pine L-TAG: 0 finding(s) (expected 0)
reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)
  ok   reality_bad.pine RC-PLOT: 2 finding(s) (expected 2)
  ok   reality_bad.pine RC-GLOB: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-HIST: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-COLL: 3 finding(s) (expected 3)
  ok   reality_bad.pine RC-DRAW: 2 finding(s) (expected 2)
  ok   reality_good.pine RC-PLOT: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-GLOB: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-HIST: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-COLL: 0 finding(s) (expected 0)
  ok   reality_good.pine RC-DRAW: 0 finding(s) (expected 0)
LINT SELF-TEST: PASS
APEX lints (ARCH §7.3) on apex/APEX_ULTIMATE.pine (step S8 schedule)
  section markers: present | statements: 3062 | request.* calls: 8 (8 unique; 58 tuple elements; limits 8 / 60)
  L-PCT    BLOCK     0 finding(s)  pass
  L-WORDS  REPORT    2 finding(s)  findings (report-only)
  L-LBI    BLOCK     0 finding(s)  pass
  L-TIME   BLOCK     0 finding(s)  pass
  L-REQ    BLOCK     0 finding(s)  pass
  L-TAG    REPORT   10 finding(s)  findings (report-only)
--- L-WORDS (REPORT): 2 finding(s)
  L449: banned wording: accuracy/win-rate/edge outside the verdict builder
        > const string G_ACC   = "Accuracy Engine"
  L513: banned wording: accuracy/win-rate/edge outside the verdict builder
        > tooltip = "A chart swing or range edge within 0.10 ATR of a live level on the same side merges into it. On ...
--- L-TAG (REPORT): 10 finding(s), first 8 shown
  L3390: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > label l = label.new(bar_index, lv.price, reason + " · " + f_levelName(lv.kind, lv.src, f_has(lv.rc, RC_BRE...
  L4171: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New DOL Target Active ▸ " + f_tgtName(activeLv.kind, activeLv.src, f_has(activeLv.rc, RC_BREAKER))...
  L4174: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert("New iFVG Formed ▸ " + ifvgMsg + " · " + syminfo.ticker + " " + timeframe.period, alert.freq_once_...
  L4177: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepMsg, alert.freq_once_per_bar_close)
  L4180: alert without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > alert(sweepLiveMsg, alert.freq_once_per_bar)
  L4263: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, invL, "⊗ INVALIDATION", style = label.style_label_left, color = color.new(cPanel, ...
  L4283: label.new without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > dLb.push(label.new(xR, activeLv.price, tTx,
  L4338: plot without a tag token ([L<n>, [K<n> or [R]) or f_tag()
        > plot(dolPriceOut, "DOL Price", color = cAbove, display = display.data_window)
--- L-REQ review items (not findings): 3
  L1932: expression f_ctxH(HTF_P, FVG_MIN, DISP_MULT) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1933: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
  L1934: expression f_ctxS(HTF_P) is a function call; confirm by review that every returned value is [n]-shifted (validate.cjs APX3)
RESULT: PASS (no blocking lint has findings)
Pine-reality checks (BUILD_PLAN §1) on apex/APEX_ULTIMATE.pine (step S8)
  section markers: present | logical lines: 3062 | functions/methods: 136 (5 history-dependent: f_structure, f_htfFvg, f_ctxS, f_ctxH, f_changedT) | globals: 661
  diff-aware blocking: on, 847 new/changed line(s) vs apex/APEX_TESTS/phase5/snapshots/S7.pine
  plot counts: 38 of 64 (38 calls; 0 with a series colour) | transient parity plots: 31 of 31 :: PARITY S2 DOL Price, PARITY S6 sessIn [L3], PARITY S6 sessFinHx [L1], PARITY S6 sessFinLx [L1], PARITY S6 sessFinCode [L3], PARITY S6 slotIdx [L3], PARITY S6 thinWin [L3], PARITY S6 brkN [L3], PARITY S6 brkK1 [L3], PARITY S6 brkK2 [L3], PARITY S6 brkK3 [L3], PARITY S6 brkT [L3], PARITY S6 ev [L3], PARITY S6 evList [L3], PARITY S6 evParsed [L1], PARITY S6 evRejected [L1], PARITY S7 dupKeys [L1], PARITY S7 mergeViol [L1], PARITY S7 arriveViol [L1], PARITY S7 deadLive [L1], PARITY S7 nPool [L1], PARITY S7 nReg [L1], PARITY S7 nPark [L1], PARITY S7 nRegion [L1], PARITY S7 nDead [L1], PARITY S8 ev [L3], PARITY S8 evAny [L3], PARITY S8 inv [L1], PARITY S8 nWatch [L1], PARITY S8 im [L3], PARITY S8 nZone [L1]
  RC-PLOT     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-GLOB     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-HIST     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
  RC-COLL    11 finding(s): 0 blocking, 11 reported (inherited lines) | 0 review item(s)  pass
  RC-DRAW     0 finding(s): 0 blocking, 0 reported (inherited lines) | 0 review item(s)  pass
--- RC-COLL: 11 finding(s), first 8 shown (blocking first)
  L2270 [report]: array.new without a stated maximum ("// cap N")
        > var array<Trial> openT  = array.new<Trial>()
  L2275 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   ttHit  = array.new<int>()
  L2276 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> maeHit = array.new<float>()
  L2277 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>   roll50 = array.new<int>()
  L2278 [report]: array.new without a stated maximum ("// cap N")
        > var array<float> dHit   = array.new<float>()   // distance (ATR) of each hit in ttHit
  L2578 [report]: map.new without a stated maximum ("// cap N")
        > var map<int, int> tfOpenBar = map.new<int, int>()
  L2579 [report]: array.new without a stated maximum ("// cap N")
        > var array<int>    tfOpenQ   = array.new<int>()
  L4189 [report]: array.new without a stated maximum ("// cap N")
        > var array<box>   dB  = array.new<box>()
plot rows: L4182 alertcondition=1, L4183 alertcondition=1, L4184 alertcondition=1, L4338 plot=1, L4340 plot=1, L4341 plot=1, L4342 plot=1, L4352 plot=1, L4361 plot=1, L4362 plot=1, L4363 plot=1, L4364 plot=1, L4365 plot=1, L4366 plot=1, L4367 plot=1, L4368 plot=1, L4369 plot=1, L4370 plot=1, L4371 plot=1, L4372 plot=1, L4373 plot=1, L4374 plot=1, L4375 plot=1, L4379 plot=1, L4380 plot=1, L4381 plot=1, L4382 plot=1, L4383 plot=1, L4384 plot=1, L4385 plot=1, L4386 plot=1, L4387 plot=1, L4404 plot=1, L4405 plot=1, L4406 plot=1, L4407 plot=1, L4408 plot=1, L4409 plot=1
RESULT: PASS (no blocking finding)
G3: PASS
```
### G4 smoke (PineTS)
```
[NQ60] run_pinets exit 0
  | OK PineTS 0.13.1 | 6271 bars | 76925 ms | 35 plots | 6394 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:6222, DOL Dist ATR [L2]:6222, Ledger hit rate [R]:5970, Swept DOL Price:941, PARITY S2 DOL Price:6222, PARITY S6 sessIn [L3]:6271, PARITY S6 sessFinHx [L1]:669, PARITY S6 sessFinLx [L1]:669, PARITY S6 sessFinCode [L3]:1087, PARITY S6 slotIdx [L3]:6271, PARITY S6 thinWin [L3]:6271, PARITY S6 brkN [L3]:6271, PARITY S6 brkK1 [L3]:6271, PARITY S6 brkK2 [L3]:6271, PARITY S6 brkK3 [L3]:3800, PARITY S6 brkT [L3]:6271, PARITY S6 ev [L3]:6271, PARITY S6 evList [L3]:6271, PARITY S6 evParsed [L1]:6271, PARITY S6 evRejected [L1]:6271, PARITY S7 dupKeys [L1]:6258, PARITY S7 mergeViol [L1]:6258, PARITY S7 arriveViol [L1]:6258, PARITY S7 deadLive [L1]:6258, PARITY S7 nPool [L1]:6258, PARITY S7 nReg [L1]:6258, PARITY S7 nPark [L1]:6258, PARITY S7 nRegion [L1]:6258, PARITY S7 nDead [L1]:6258, PARITY S8 ev [L3]:6258, PARITY S8 evAny [L3]:6258, PARITY S8 inv [L1]:6258, PARITY S8 nWatch [L1]:6258, PARITY S8 im [L3]:6258, PARITY S8 nZone [L1]:6258
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/NQ_1h.csv.gz (tf 60, 6271 bars 2025-03-21 → 2026-04-15, agg session, inputs {})
  script sha256 8accd73c189900ae177b2711b5ff553d26d425c7e1cd255a4b15474d1becf728 | data sha256 d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 | PineTS 0.13.1 | node v22.23.5
  PineTS time 76925 ms = 12.27 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 6394 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 5733/5758 bars after warm-up (99.57 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 5733/5758 bars after warm-up (99.57 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 5758/5758 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 879/5758 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 5733/5758 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 625/5758 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 998/5758 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 3488/5758 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S8 ev [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S8 evAny [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S8 inv [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S8 nWatch [L1]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S8 im [L3]" (not core): non-na 5758/5758 after warm-up
  info  plot "PARITY S8 nZone [L1]" (not core): non-na 5758/5758 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 NQ60: PASS
[ES5] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 80103 ms | 35 plots | 6596 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7969, DOL Dist ATR [L2]:7969, Ledger hit rate [R]:7690, Swept DOL Price:878, PARITY S2 DOL Price:7969, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:116, PARITY S6 sessFinLx [L1]:116, PARITY S6 sessFinCode [L3]:116, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:1723, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000, PARITY S7 dupKeys [L1]:7987, PARITY S7 mergeViol [L1]:7987, PARITY S7 arriveViol [L1]:7987, PARITY S7 deadLive [L1]:7987, PARITY S7 nPool [L1]:7987, PARITY S7 nReg [L1]:7987, PARITY S7 nPark [L1]:7987, PARITY S7 nRegion [L1]:7987, PARITY S7 nDead [L1]:7987, PARITY S8 ev [L3]:7987, PARITY S8 evAny [L3]:7987, PARITY S8 inv [L1]:7987, PARITY S8 nWatch [L1]:7987, PARITY S8 im [L3]:7987, PARITY S8 nZone [L1]:7987
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/ES_5m.csv.gz (tf 5, 8000 bars 2026-01-20 → 2026-03-02, agg session, inputs {})
  script sha256 8accd73c189900ae177b2711b5ff553d26d425c7e1cd255a4b15474d1becf728 | data sha256 f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c | PineTS 0.13.1 | node v22.23.5
  PineTS time 80103 ms = 10.01 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 6596 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7477/7487 bars after warm-up (99.87 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7477/7487 bars after warm-up (99.87 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 829/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7477/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 108/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 1603/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 evAny [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 inv [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 nWatch [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 im [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 nZone [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 ES5: PASS
[BTC60] run_pinets exit 0
  | OK PineTS 0.13.1 | 8000 bars | 117323 ms | 35 plots | 5792 alert events | 0 runtime warnings
  |   non-null values per plot: DOL Price:7634, DOL Dist ATR [L2]:7634, Ledger hit rate [R]:7699, Swept DOL Price:459, PARITY S2 DOL Price:7634, PARITY S6 sessIn [L3]:8000, PARITY S6 sessFinHx [L1]:1333, PARITY S6 sessFinLx [L1]:1333, PARITY S6 sessFinCode [L3]:1333, PARITY S6 slotIdx [L3]:8000, PARITY S6 thinWin [L3]:8000, PARITY S6 brkN [L3]:8000, PARITY S6 brkK1 [L3]:0, PARITY S6 brkK2 [L3]:0, PARITY S6 brkK3 [L3]:0, PARITY S6 brkT [L3]:8000, PARITY S6 ev [L3]:8000, PARITY S6 evList [L3]:8000, PARITY S6 evParsed [L1]:8000, PARITY S6 evRejected [L1]:8000, PARITY S7 dupKeys [L1]:7985, PARITY S7 mergeViol [L1]:7985, PARITY S7 arriveViol [L1]:7985, PARITY S7 deadLive [L1]:7985, PARITY S7 nPool [L1]:7985, PARITY S7 nReg [L1]:7985, PARITY S7 nPark [L1]:7985, PARITY S7 nRegion [L1]:7985, PARITY S7 nDead [L1]:7985, PARITY S8 ev [L3]:7985, PARITY S8 evAny [L3]:7985, PARITY S8 inv [L1]:7985, PARITY S8 nWatch [L1]:7985, PARITY S8 im [L3]:7985, PARITY S8 nZone [L1]:7985
  |   live drawings at end: {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1}
  apex/APEX_ULTIMATE.pine on apex/validation/data/BTC_1h.csv.gz (tf 60, 8000 bars 2012-01-01 → 2012-11-29, agg grid, inputs {})
  script sha256 8accd73c189900ae177b2711b5ff553d26d425c7e1cd255a4b15474d1becf728 | data sha256 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f | PineTS 0.13.1 | node v22.23.5
  PineTS time 117323 ms = 14.67 ms/bar (machine-dependent, not a TradingView figure) | 35 plots | 5792 alert events
  pass  runtime warnings = 0
  pass  unknown tickers = [], missing timeframes = []
  pass  core plots declared: ["DOL Price","DOL Dist ATR [L2]"]
  pass  core plot "DOL Price" non-na on 7280/7487 bars after warm-up (97.24 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  pass  core plot "DOL Dist ATR [L2]" non-na on 7280/7487 bars after warm-up (97.24 pct; need >= 95 pct; warm-up 513 = first 513 bars)
  info  plot "Ledger hit rate [R]" (not core): non-na 7487/7487 after warm-up
  info  plot "Swept DOL Price" (not core): non-na 446/7487 after warm-up
  info  plot "PARITY S2 DOL Price" (not core): non-na 7280/7487 after warm-up
  info  plot "PARITY S6 sessIn [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 sessFinHx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinLx [L1]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 sessFinCode [L3]" (not core): non-na 1248/7487 after warm-up
  info  plot "PARITY S6 slotIdx [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 thinWin [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkN [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 brkK1 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK2 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkK3 [L3]" (not core): non-na 0/7487 after warm-up
  info  plot "PARITY S6 brkT [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evList [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evParsed [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S6 evRejected [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 dupKeys [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 mergeViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 arriveViol [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 deadLive [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPool [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nReg [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nPark [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nRegion [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S7 nDead [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 ev [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 evAny [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 inv [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 nWatch [L1]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 im [L3]" (not core): non-na 7487/7487 after warm-up
  info  plot "PARITY S8 nZone [L1]" (not core): non-na 7487/7487 after warm-up
  pass  drawings alive at end {"labels":1,"lines":6,"boxes":4,"linefills":0,"polylines":0,"tables":1} within caps {"lines":400,"boxes":400,"labels":400,"polylines":8,"tables":4}
G4 BTC60: PASS
G4: PASS
```
### G5 prefix (no-repaint)
```
[NQ60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[NQ60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/NQ_5m.csv.gz@5, signals: DOL Price,Swept DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1],PARITY S8 ev [L3],PARITY S8 evAny [L3],PARITY S8 inv [L1],PARITY S8 nWatch [L1],PARITY S8 im [L3],PARITY S8 nZone [L1]): exit 0
  | prefix test: full N=6271, prefixes 5771, 5861, 5938, 6028, 6104, 6195, excluding the last 0 bar(s) of each prefix
  |   full run: 72209 ms, 35 plots
  |   prefix 5771 (2026-03-16T22:00:00Z): IDENTICAL | DOL Price: 0/5771 | Swept DOL Price: 0/5771 | PARITY S6 sessIn [L3]: 0/5771 | PARITY S6 sessFinHx [L1]: 0/5771 | PARITY S6 sessFinLx [L1]: 0/5771 | PARITY S6 sessFinCode [L3]: 0/5771 | PARITY S6 slotIdx [L3]: 0/5771 | PARITY S6 thinWin [L3]: 0/5771 | PARITY S6 brkN [L3]: 0/5771 | PARITY S6 brkK1 [L3]: 0/5771 | PARITY S6 brkK2 [L3]: 0/5771 | PARITY S6 brkK3 [L3]: 0/5771 | PARITY S6 brkT [L3]: 0/5771 | PARITY S6 ev [L3]: 0/5771 | PARITY S6 evList [L3]: 0/5771 | PARITY S6 evParsed [L1]: 0/5771 | PARITY S6 evRejected [L1]: 0/5771 | PARITY S7 dupKeys [L1]: 0/5771 | PARITY S7 mergeViol [L1]: 0/5771 | PARITY S7 arriveViol [L1]: 0/5771 | PARITY S7 deadLive [L1]: 0/5771 | PARITY S7 nPool [L1]: 0/5771 | PARITY S7 nReg [L1]: 0/5771 | PARITY S7 nPark [L1]: 0/5771 | PARITY S7 nRegion [L1]: 0/5771 | PARITY S7 nDead [L1]: 0/5771 | PARITY S8 ev [L3]: 0/5771 | PARITY S8 evAny [L3]: 0/5771 | PARITY S8 inv [L1]: 0/5771 | PARITY S8 nWatch [L1]: 0/5771 | PARITY S8 im [L3]: 0/5771 | PARITY S8 nZone [L1]: 0/5771 | alerts differ: 0 keys, 0 with message
  |   prefix 5861 (2026-03-20T18:00:00Z): IDENTICAL | DOL Price: 0/5861 | Swept DOL Price: 0/5861 | PARITY S6 sessIn [L3]: 0/5861 | PARITY S6 sessFinHx [L1]: 0/5861 | PARITY S6 sessFinLx [L1]: 0/5861 | PARITY S6 sessFinCode [L3]: 0/5861 | PARITY S6 slotIdx [L3]: 0/5861 | PARITY S6 thinWin [L3]: 0/5861 | PARITY S6 brkN [L3]: 0/5861 | PARITY S6 brkK1 [L3]: 0/5861 | PARITY S6 brkK2 [L3]: 0/5861 | PARITY S6 brkK3 [L3]: 0/5861 | PARITY S6 brkT [L3]: 0/5861 | PARITY S6 ev [L3]: 0/5861 | PARITY S6 evList [L3]: 0/5861 | PARITY S6 evParsed [L1]: 0/5861 | PARITY S6 evRejected [L1]: 0/5861 | PARITY S7 dupKeys [L1]: 0/5861 | PARITY S7 mergeViol [L1]: 0/5861 | PARITY S7 arriveViol [L1]: 0/5861 | PARITY S7 deadLive [L1]: 0/5861 | PARITY S7 nPool [L1]: 0/5861 | PARITY S7 nReg [L1]: 0/5861 | PARITY S7 nPark [L1]: 0/5861 | PARITY S7 nRegion [L1]: 0/5861 | PARITY S7 nDead [L1]: 0/5861 | PARITY S8 ev [L3]: 0/5861 | PARITY S8 evAny [L3]: 0/5861 | PARITY S8 inv [L1]: 0/5861 | PARITY S8 nWatch [L1]: 0/5861 | PARITY S8 im [L3]: 0/5861 | PARITY S8 nZone [L1]: 0/5861 | alerts differ: 0 keys, 0 with message
  |   prefix 5938 (2026-03-26T03:00:00Z): IDENTICAL | DOL Price: 0/5938 | Swept DOL Price: 0/5938 | PARITY S6 sessIn [L3]: 0/5938 | PARITY S6 sessFinHx [L1]: 0/5938 | PARITY S6 sessFinLx [L1]: 0/5938 | PARITY S6 sessFinCode [L3]: 0/5938 | PARITY S6 slotIdx [L3]: 0/5938 | PARITY S6 thinWin [L3]: 0/5938 | PARITY S6 brkN [L3]: 0/5938 | PARITY S6 brkK1 [L3]: 0/5938 | PARITY S6 brkK2 [L3]: 0/5938 | PARITY S6 brkK3 [L3]: 0/5938 | PARITY S6 brkT [L3]: 0/5938 | PARITY S6 ev [L3]: 0/5938 | PARITY S6 evList [L3]: 0/5938 | PARITY S6 evParsed [L1]: 0/5938 | PARITY S6 evRejected [L1]: 0/5938 | PARITY S7 dupKeys [L1]: 0/5938 | PARITY S7 mergeViol [L1]: 0/5938 | PARITY S7 arriveViol [L1]: 0/5938 | PARITY S7 deadLive [L1]: 0/5938 | PARITY S7 nPool [L1]: 0/5938 | PARITY S7 nReg [L1]: 0/5938 | PARITY S7 nPark [L1]: 0/5938 | PARITY S7 nRegion [L1]: 0/5938 | PARITY S7 nDead [L1]: 0/5938 | PARITY S8 ev [L3]: 0/5938 | PARITY S8 evAny [L3]: 0/5938 | PARITY S8 inv [L1]: 0/5938 | PARITY S8 nWatch [L1]: 0/5938 | PARITY S8 im [L3]: 0/5938 | PARITY S8 nZone [L1]: 0/5938 | alerts differ: 0 keys, 0 with message
  |   prefix 6028 (2026-04-01T01:00:00Z): IDENTICAL | DOL Price: 0/6028 | Swept DOL Price: 0/6028 | PARITY S6 sessIn [L3]: 0/6028 | PARITY S6 sessFinHx [L1]: 0/6028 | PARITY S6 sessFinLx [L1]: 0/6028 | PARITY S6 sessFinCode [L3]: 0/6028 | PARITY S6 slotIdx [L3]: 0/6028 | PARITY S6 thinWin [L3]: 0/6028 | PARITY S6 brkN [L3]: 0/6028 | PARITY S6 brkK1 [L3]: 0/6028 | PARITY S6 brkK2 [L3]: 0/6028 | PARITY S6 brkK3 [L3]: 0/6028 | PARITY S6 brkT [L3]: 0/6028 | PARITY S6 ev [L3]: 0/6028 | PARITY S6 evList [L3]: 0/6028 | PARITY S6 evParsed [L1]: 0/6028 | PARITY S6 evRejected [L1]: 0/6028 | PARITY S7 dupKeys [L1]: 0/6028 | PARITY S7 mergeViol [L1]: 0/6028 | PARITY S7 arriveViol [L1]: 0/6028 | PARITY S7 deadLive [L1]: 0/6028 | PARITY S7 nPool [L1]: 0/6028 | PARITY S7 nReg [L1]: 0/6028 | PARITY S7 nPark [L1]: 0/6028 | PARITY S7 nRegion [L1]: 0/6028 | PARITY S7 nDead [L1]: 0/6028 | PARITY S8 ev [L3]: 0/6028 | PARITY S8 evAny [L3]: 0/6028 | PARITY S8 inv [L1]: 0/6028 | PARITY S8 nWatch [L1]: 0/6028 | PARITY S8 im [L3]: 0/6028 | PARITY S8 nZone [L1]: 0/6028 | alerts differ: 0 keys, 0 with message
  |   prefix 6104 (2026-04-06T15:00:00Z): IDENTICAL | DOL Price: 0/6104 | Swept DOL Price: 0/6104 | PARITY S6 sessIn [L3]: 0/6104 | PARITY S6 sessFinHx [L1]: 0/6104 | PARITY S6 sessFinLx [L1]: 0/6104 | PARITY S6 sessFinCode [L3]: 0/6104 | PARITY S6 slotIdx [L3]: 0/6104 | PARITY S6 thinWin [L3]: 0/6104 | PARITY S6 brkN [L3]: 0/6104 | PARITY S6 brkK1 [L3]: 0/6104 | PARITY S6 brkK2 [L3]: 0/6104 | PARITY S6 brkK3 [L3]: 0/6104 | PARITY S6 brkT [L3]: 0/6104 | PARITY S6 ev [L3]: 0/6104 | PARITY S6 evList [L3]: 0/6104 | PARITY S6 evParsed [L1]: 0/6104 | PARITY S6 evRejected [L1]: 0/6104 | PARITY S7 dupKeys [L1]: 0/6104 | PARITY S7 mergeViol [L1]: 0/6104 | PARITY S7 arriveViol [L1]: 0/6104 | PARITY S7 deadLive [L1]: 0/6104 | PARITY S7 nPool [L1]: 0/6104 | PARITY S7 nReg [L1]: 0/6104 | PARITY S7 nPark [L1]: 0/6104 | PARITY S7 nRegion [L1]: 0/6104 | PARITY S7 nDead [L1]: 0/6104 | PARITY S8 ev [L3]: 0/6104 | PARITY S8 evAny [L3]: 0/6104 | PARITY S8 inv [L1]: 0/6104 | PARITY S8 nWatch [L1]: 0/6104 | PARITY S8 im [L3]: 0/6104 | PARITY S8 nZone [L1]: 0/6104 | alerts differ: 0 keys, 0 with message
  |   prefix 6195 (2026-04-10T14:00:00Z): IDENTICAL | DOL Price: 0/6195 | Swept DOL Price: 0/6195 | PARITY S6 sessIn [L3]: 0/6195 | PARITY S6 sessFinHx [L1]: 0/6195 | PARITY S6 sessFinLx [L1]: 0/6195 | PARITY S6 sessFinCode [L3]: 0/6195 | PARITY S6 slotIdx [L3]: 0/6195 | PARITY S6 thinWin [L3]: 0/6195 | PARITY S6 brkN [L3]: 0/6195 | PARITY S6 brkK1 [L3]: 0/6195 | PARITY S6 brkK2 [L3]: 0/6195 | PARITY S6 brkK3 [L3]: 0/6195 | PARITY S6 brkT [L3]: 0/6195 | PARITY S6 ev [L3]: 0/6195 | PARITY S6 evList [L3]: 0/6195 | PARITY S6 evParsed [L1]: 0/6195 | PARITY S6 evRejected [L1]: 0/6195 | PARITY S7 dupKeys [L1]: 0/6195 | PARITY S7 mergeViol [L1]: 0/6195 | PARITY S7 arriveViol [L1]: 0/6195 | PARITY S7 deadLive [L1]: 0/6195 | PARITY S7 nPool [L1]: 0/6195 | PARITY S7 nReg [L1]: 0/6195 | PARITY S7 nPark [L1]: 0/6195 | PARITY S7 nRegion [L1]: 0/6195 | PARITY S7 nDead [L1]: 0/6195 | PARITY S8 ev [L3]: 0/6195 | PARITY S8 evAny [L3]: 0/6195 | PARITY S8 inv [L1]: 0/6195 | PARITY S8 nWatch [L1]: 0/6195 | PARITY S8 im [L3]: 0/6195 | PARITY S8 nZone [L1]: 0/6195 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S8_prefix_NQ60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
[GC60] self-test --with-live: exit 0, controls OK 12, FAIL 0 (need 12/12)
[GC60] prefix (6 cuts over the last 500 bars, --alerts, --lower apex/validation/data/GC_5m.csv.gz@5, signals: DOL Price,Swept DOL Price,PARITY S6 sessIn [L3],PARITY S6 sessFinHx [L1],PARITY S6 sessFinLx [L1],PARITY S6 sessFinCode [L3],PARITY S6 slotIdx [L3],PARITY S6 thinWin [L3],PARITY S6 brkN [L3],PARITY S6 brkK1 [L3],PARITY S6 brkK2 [L3],PARITY S6 brkK3 [L3],PARITY S6 brkT [L3],PARITY S6 ev [L3],PARITY S6 evList [L3],PARITY S6 evParsed [L1],PARITY S6 evRejected [L1],PARITY S7 dupKeys [L1],PARITY S7 mergeViol [L1],PARITY S7 arriveViol [L1],PARITY S7 deadLive [L1],PARITY S7 nPool [L1],PARITY S7 nReg [L1],PARITY S7 nPark [L1],PARITY S7 nRegion [L1],PARITY S7 nDead [L1],PARITY S8 ev [L3],PARITY S8 evAny [L3],PARITY S8 inv [L1],PARITY S8 nWatch [L1],PARITY S8 im [L3],PARITY S8 nZone [L1]): exit 0
  | prefix test: full N=1087, prefixes 587, 677, 754, 844, 920, 1011, excluding the last 0 bar(s) of each prefix
  |   full run: 15334 ms, 35 plots
  |   prefix 587 (2026-02-25T04:00:00Z): IDENTICAL | DOL Price: 0/587 | Swept DOL Price: 0/587 | PARITY S6 sessIn [L3]: 0/587 | PARITY S6 sessFinHx [L1]: 0/587 | PARITY S6 sessFinLx [L1]: 0/587 | PARITY S6 sessFinCode [L3]: 0/587 | PARITY S6 slotIdx [L3]: 0/587 | PARITY S6 thinWin [L3]: 0/587 | PARITY S6 brkN [L3]: 0/587 | PARITY S6 brkK1 [L3]: 0/587 | PARITY S6 brkK2 [L3]: 0/587 | PARITY S6 brkK3 [L3]: 0/587 | PARITY S6 brkT [L3]: 0/587 | PARITY S6 ev [L3]: 0/587 | PARITY S6 evList [L3]: 0/587 | PARITY S6 evParsed [L1]: 0/587 | PARITY S6 evRejected [L1]: 0/587 | PARITY S7 dupKeys [L1]: 0/587 | PARITY S7 mergeViol [L1]: 0/587 | PARITY S7 arriveViol [L1]: 0/587 | PARITY S7 deadLive [L1]: 0/587 | PARITY S7 nPool [L1]: 0/587 | PARITY S7 nReg [L1]: 0/587 | PARITY S7 nPark [L1]: 0/587 | PARITY S7 nRegion [L1]: 0/587 | PARITY S7 nDead [L1]: 0/587 | PARITY S8 ev [L3]: 0/587 | PARITY S8 evAny [L3]: 0/587 | PARITY S8 inv [L1]: 0/587 | PARITY S8 nWatch [L1]: 0/587 | PARITY S8 im [L3]: 0/587 | PARITY S8 nZone [L1]: 0/587 | alerts differ: 0 keys, 0 with message
  |   prefix 677 (2026-03-03T02:00:00Z): IDENTICAL | DOL Price: 0/677 | Swept DOL Price: 0/677 | PARITY S6 sessIn [L3]: 0/677 | PARITY S6 sessFinHx [L1]: 0/677 | PARITY S6 sessFinLx [L1]: 0/677 | PARITY S6 sessFinCode [L3]: 0/677 | PARITY S6 slotIdx [L3]: 0/677 | PARITY S6 thinWin [L3]: 0/677 | PARITY S6 brkN [L3]: 0/677 | PARITY S6 brkK1 [L3]: 0/677 | PARITY S6 brkK2 [L3]: 0/677 | PARITY S6 brkK3 [L3]: 0/677 | PARITY S6 brkT [L3]: 0/677 | PARITY S6 ev [L3]: 0/677 | PARITY S6 evList [L3]: 0/677 | PARITY S6 evParsed [L1]: 0/677 | PARITY S6 evRejected [L1]: 0/677 | PARITY S7 dupKeys [L1]: 0/677 | PARITY S7 mergeViol [L1]: 0/677 | PARITY S7 arriveViol [L1]: 0/677 | PARITY S7 deadLive [L1]: 0/677 | PARITY S7 nPool [L1]: 0/677 | PARITY S7 nReg [L1]: 0/677 | PARITY S7 nPark [L1]: 0/677 | PARITY S7 nRegion [L1]: 0/677 | PARITY S7 nDead [L1]: 0/677 | PARITY S8 ev [L3]: 0/677 | PARITY S8 evAny [L3]: 0/677 | PARITY S8 inv [L1]: 0/677 | PARITY S8 nWatch [L1]: 0/677 | PARITY S8 im [L3]: 0/677 | PARITY S8 nZone [L1]: 0/677 | alerts differ: 0 keys, 0 with message
  |   prefix 754 (2026-03-06T10:00:00Z): IDENTICAL | DOL Price: 0/754 | Swept DOL Price: 0/754 | PARITY S6 sessIn [L3]: 0/754 | PARITY S6 sessFinHx [L1]: 0/754 | PARITY S6 sessFinLx [L1]: 0/754 | PARITY S6 sessFinCode [L3]: 0/754 | PARITY S6 slotIdx [L3]: 0/754 | PARITY S6 thinWin [L3]: 0/754 | PARITY S6 brkN [L3]: 0/754 | PARITY S6 brkK1 [L3]: 0/754 | PARITY S6 brkK2 [L3]: 0/754 | PARITY S6 brkK3 [L3]: 0/754 | PARITY S6 brkT [L3]: 0/754 | PARITY S6 ev [L3]: 0/754 | PARITY S6 evList [L3]: 0/754 | PARITY S6 evParsed [L1]: 0/754 | PARITY S6 evRejected [L1]: 0/754 | PARITY S7 dupKeys [L1]: 0/754 | PARITY S7 mergeViol [L1]: 0/754 | PARITY S7 arriveViol [L1]: 0/754 | PARITY S7 deadLive [L1]: 0/754 | PARITY S7 nPool [L1]: 0/754 | PARITY S7 nReg [L1]: 0/754 | PARITY S7 nPark [L1]: 0/754 | PARITY S7 nRegion [L1]: 0/754 | PARITY S7 nDead [L1]: 0/754 | PARITY S8 ev [L3]: 0/754 | PARITY S8 evAny [L3]: 0/754 | PARITY S8 inv [L1]: 0/754 | PARITY S8 nWatch [L1]: 0/754 | PARITY S8 im [L3]: 0/754 | PARITY S8 nZone [L1]: 0/754 | alerts differ: 0 keys, 0 with message
  |   prefix 844 (2026-03-12T07:00:00Z): IDENTICAL | DOL Price: 0/844 | Swept DOL Price: 0/844 | PARITY S6 sessIn [L3]: 0/844 | PARITY S6 sessFinHx [L1]: 0/844 | PARITY S6 sessFinLx [L1]: 0/844 | PARITY S6 sessFinCode [L3]: 0/844 | PARITY S6 slotIdx [L3]: 0/844 | PARITY S6 thinWin [L3]: 0/844 | PARITY S6 brkN [L3]: 0/844 | PARITY S6 brkK1 [L3]: 0/844 | PARITY S6 brkK2 [L3]: 0/844 | PARITY S6 brkK3 [L3]: 0/844 | PARITY S6 brkT [L3]: 0/844 | PARITY S6 ev [L3]: 0/844 | PARITY S6 evList [L3]: 0/844 | PARITY S6 evParsed [L1]: 0/844 | PARITY S6 evRejected [L1]: 0/844 | PARITY S7 dupKeys [L1]: 0/844 | PARITY S7 mergeViol [L1]: 0/844 | PARITY S7 arriveViol [L1]: 0/844 | PARITY S7 deadLive [L1]: 0/844 | PARITY S7 nPool [L1]: 0/844 | PARITY S7 nReg [L1]: 0/844 | PARITY S7 nPark [L1]: 0/844 | PARITY S7 nRegion [L1]: 0/844 | PARITY S7 nDead [L1]: 0/844 | PARITY S8 ev [L3]: 0/844 | PARITY S8 evAny [L3]: 0/844 | PARITY S8 inv [L1]: 0/844 | PARITY S8 nWatch [L1]: 0/844 | PARITY S8 im [L3]: 0/844 | PARITY S8 nZone [L1]: 0/844 | alerts differ: 0 keys, 0 with message
  |   prefix 920 (2026-03-17T14:00:00Z): IDENTICAL | DOL Price: 0/920 | Swept DOL Price: 0/920 | PARITY S6 sessIn [L3]: 0/920 | PARITY S6 sessFinHx [L1]: 0/920 | PARITY S6 sessFinLx [L1]: 0/920 | PARITY S6 sessFinCode [L3]: 0/920 | PARITY S6 slotIdx [L3]: 0/920 | PARITY S6 thinWin [L3]: 0/920 | PARITY S6 brkN [L3]: 0/920 | PARITY S6 brkK1 [L3]: 0/920 | PARITY S6 brkK2 [L3]: 0/920 | PARITY S6 brkK3 [L3]: 0/920 | PARITY S6 brkT [L3]: 0/920 | PARITY S6 ev [L3]: 0/920 | PARITY S6 evList [L3]: 0/920 | PARITY S6 evParsed [L1]: 0/920 | PARITY S6 evRejected [L1]: 0/920 | PARITY S7 dupKeys [L1]: 0/920 | PARITY S7 mergeViol [L1]: 0/920 | PARITY S7 arriveViol [L1]: 0/920 | PARITY S7 deadLive [L1]: 0/920 | PARITY S7 nPool [L1]: 0/920 | PARITY S7 nReg [L1]: 0/920 | PARITY S7 nPark [L1]: 0/920 | PARITY S7 nRegion [L1]: 0/920 | PARITY S7 nDead [L1]: 0/920 | PARITY S8 ev [L3]: 0/920 | PARITY S8 evAny [L3]: 0/920 | PARITY S8 inv [L1]: 0/920 | PARITY S8 nWatch [L1]: 0/920 | PARITY S8 im [L3]: 0/920 | PARITY S8 nZone [L1]: 0/920 | alerts differ: 0 keys, 0 with message
  |   prefix 1011 (2026-03-23T13:00:00Z): IDENTICAL | DOL Price: 0/1011 | Swept DOL Price: 0/1011 | PARITY S6 sessIn [L3]: 0/1011 | PARITY S6 sessFinHx [L1]: 0/1011 | PARITY S6 sessFinLx [L1]: 0/1011 | PARITY S6 sessFinCode [L3]: 0/1011 | PARITY S6 slotIdx [L3]: 0/1011 | PARITY S6 thinWin [L3]: 0/1011 | PARITY S6 brkN [L3]: 0/1011 | PARITY S6 brkK1 [L3]: 0/1011 | PARITY S6 brkK2 [L3]: 0/1011 | PARITY S6 brkK3 [L3]: 0/1011 | PARITY S6 brkT [L3]: 0/1011 | PARITY S6 ev [L3]: 0/1011 | PARITY S6 evList [L3]: 0/1011 | PARITY S6 evParsed [L1]: 0/1011 | PARITY S6 evRejected [L1]: 0/1011 | PARITY S7 dupKeys [L1]: 0/1011 | PARITY S7 mergeViol [L1]: 0/1011 | PARITY S7 arriveViol [L1]: 0/1011 | PARITY S7 deadLive [L1]: 0/1011 | PARITY S7 nPool [L1]: 0/1011 | PARITY S7 nReg [L1]: 0/1011 | PARITY S7 nPark [L1]: 0/1011 | PARITY S7 nRegion [L1]: 0/1011 | PARITY S7 nDead [L1]: 0/1011 | PARITY S8 ev [L3]: 0/1011 | PARITY S8 evAny [L3]: 0/1011 | PARITY S8 inv [L1]: 0/1011 | PARITY S8 nWatch [L1]: 0/1011 | PARITY S8 im [L3]: 0/1011 | PARITY S8 nZone [L1]: 0/1011 | alerts differ: 0 keys, 0 with message
  | wrote apex/APEX_TESTS/phase5/out/S8_prefix_GC60.json
  | RESULT: PASS (prefix pass) | PineTS 0.13.1 | offline approximation, not TradingView
G5: PASS
```
### Behavioural acceptance (`apex/APEX_TESTS/phase5/behavioural/S8.sh`, sha256 `c960d7eb8ce4405736d7f6f21b3d81bb075722e747c3f53d9ff75c93e21f9bb5`)
```
B1 · S8 static checks (comments stripped; ARCH §3.1 rows 06-07, §3.2, §4.2, §6.1-§6.2, §14, §20.2 R-2, R-5, R-7)
  16 retired identifiers gone; 14 constants; 32 interfaces; dead ring writes in f_pushDead, 3 call sites (f_arrival 1, stepLife 2); E3-E6 order 16 steps; 4 alert() calls
B1: PASS
Runs (S8 = apex/APEX_ULTIMATE.pine sha256 8accd73c189900ae…; probe apex/APEX_TESTS/phase5/probes/s8_life_probe.pine sha256 e8d655157bbba2d1…)
  reuse apex/APEX_TESTS/phase5/out/S8_ES5.json (script 8accd73c1899…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8_BTC60.json (script 8accd73c1899…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S8_NQ60.json (script 8accd73c1899…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S8P_NQ60.json (script 8accd73c1899…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S8P_GC60.json (script 8accd73c1899…, data 1e387c370647…)
  reuse apex/APEX_TESTS/phase5/out/S8P_ES5_ob.json (script 8accd73c1899…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8P_BTC60.json (script 8accd73c1899…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S8P_ES5.json (script 8accd73c1899…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8P_BTC60_2016.json (script 8accd73c1899…, data 3167d04c12a7…)
  reuse apex/APEX_TESTS/phase5/out/S8C_keep.json (script 06f6501e3aaf…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8P_NQ60_swing.json (script 8accd73c1899…, data d32fe8a350e7…)
  reuse apex/APEX_TESTS/phase5/out/S8C_agg.json (script 1844b30c1765…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8L_NQ60.json
  reuse apex/APEX_TESTS/phase5/out/S8C_tch.json (script 36ce3f38cfda…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8C_dupw.json (script abf8a12de809…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8C_ifvg.json (script f2c335336331…, data f3d575147e4e…)
  reuse apex/APEX_TESTS/phase5/out/S8C_pri.json (script 86c3990b01cd…, data f3d575147e4e…)
B2 · invariant counters = 0 on every engine bar; B3 · caps (watch 32, FVG 60, iFVG 10; pool 40, registry 60, park 30, regions 40, dead ring 64)
  [S8_NQ60] nonzero/engine bars: S8 inv 0/6258, S7 dupKeys 0/6258, S7 mergeViol 0/6258, S7 arriveViol 0/6258, S7 deadLive 0/6258
  [S8_NQ60] nWatch max 10 (> 0 on 3716), imFvg max 22 (> 0 on 6258), imIfvg max 10 (> 0 on 6197), nPool max 40 (> 0 on 6237), nReg max 60 (> 0 on 6232), nPark max 3 (> 0 on 3338), nRegion max 23 (> 0 on 6237), nDead max 64 (> 0 on 6255)
  [S8_ES5] nonzero/engine bars: S8 inv 0/7987, S7 dupKeys 0/7987, S7 mergeViol 0/7987, S7 arriveViol 0/7987, S7 deadLive 0/7987
  [S8_ES5] nWatch max 7 (> 0 on 1904), imFvg max 21 (> 0 on 7977), imIfvg max 10 (> 0 on 7916), nPool max 24 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 16 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S8_BTC60] nonzero/engine bars: S8 inv 0/7985, S7 dupKeys 0/7985, S7 mergeViol 0/7985, S7 arriveViol 0/7985, S7 deadLive 0/7985
  [S8_BTC60] nWatch max 10 (> 0 on 4996), imFvg max 36 (> 0 on 7984), imIfvg max 10 (> 0 on 7629), nPool max 39 (> 0 on 7980), nReg max 60 (> 0 on 7984), nPark max 7 (> 0 on 4140), nRegion max 28 (> 0 on 7980), nDead max 64 (> 0 on 7978)
  [S8P_NQ60] nonzero/engine bars: S8 inv 0/6258, S7 dupKeys 0/6258, S7 mergeViol 0/6258, S7 arriveViol 0/6258, S7 deadLive 0/6258, S8 inv1 0/6258, S8 inv3 0/6258, S8 inv4 0/6258, S8 inv6 0/6258, S8 badSt 0/6258, S8 dup8 0/6258, S8 state 0/6258, S8 tgt 0/6258, S8 acct 0/6258, S8 zone 0/6258, S8 flags 0/6258
  [S8P_NQ60] nWatch max 10 (> 0 on 3716), imFvg max 22 (> 0 on 6258), imIfvg max 10 (> 0 on 6197), nPool max 40 (> 0 on 6237), nReg max 60 (> 0 on 6232), nPark max 3 (> 0 on 3338), nRegion max 23 (> 0 on 6237), nDead max 64 (> 0 on 6255)
  [S8P_ES5] nonzero/engine bars: S8 inv 0/7987, S7 dupKeys 0/7987, S7 mergeViol 0/7987, S7 arriveViol 0/7987, S7 deadLive 0/7987, S8 inv1 0/7987, S8 inv3 0/7987, S8 inv4 0/7987, S8 inv6 0/7987, S8 badSt 0/7987, S8 dup8 0/7987, S8 state 0/7987, S8 tgt 0/7987, S8 acct 0/7987, S8 zone 0/7987, S8 flags 0/7987
  [S8P_ES5] nWatch max 7 (> 0 on 1904), imFvg max 21 (> 0 on 7977), imIfvg max 10 (> 0 on 7916), nPool max 24 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 16 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S8P_GC60] nonzero/engine bars: S8 inv 0/1074, S7 dupKeys 0/1074, S7 mergeViol 0/1074, S7 arriveViol 0/1074, S7 deadLive 0/1074, S8 inv1 0/1074, S8 inv3 0/1074, S8 inv4 0/1074, S8 inv6 0/1074, S8 badSt 0/1074, S8 dup8 0/1074, S8 state 0/1074, S8 tgt 0/1074, S8 acct 0/1074, S8 zone 0/1074, S8 flags 0/1074
  [S8P_GC60] nWatch max 7 (> 0 on 594), imFvg max 16 (> 0 on 1040), imIfvg max 10 (> 0 on 1027), nPool max 36 (> 0 on 1069), nReg max 60 (> 0 on 1066), nPark max 0 (> 0 on 0), nRegion max 20 (> 0 on 1069), nDead max 64 (> 0 on 1068)
  [S8P_BTC60] nonzero/engine bars: S8 inv 0/7985, S7 dupKeys 0/7985, S7 mergeViol 0/7985, S7 arriveViol 0/7985, S7 deadLive 0/7985, S8 inv1 0/7985, S8 inv3 0/7985, S8 inv4 0/7985, S8 inv6 0/7985, S8 badSt 0/7985, S8 dup8 0/7985, S8 state 0/7985, S8 tgt 0/7985, S8 acct 0/7985, S8 zone 0/7985, S8 flags 0/7985
  [S8P_BTC60] nWatch max 10 (> 0 on 4996), imFvg max 36 (> 0 on 7984), imIfvg max 10 (> 0 on 7629), nPool max 39 (> 0 on 7980), nReg max 60 (> 0 on 7984), nPark max 7 (> 0 on 4140), nRegion max 28 (> 0 on 7980), nDead max 64 (> 0 on 7978)
  [S8P_BTC60_2016] nonzero/engine bars: S8 inv 0/7987, S7 dupKeys 0/7987, S7 mergeViol 0/7987, S7 arriveViol 0/7987, S7 deadLive 0/7987, S8 inv1 0/7987, S8 inv3 0/7987, S8 inv4 0/7987, S8 inv6 0/7987, S8 badSt 0/7987, S8 dup8 0/7987, S8 state 0/7987, S8 tgt 0/7987, S8 acct 0/7987, S8 zone 0/7987, S8 flags 0/7987
  [S8P_BTC60_2016] nWatch max 12 (> 0 on 3582), imFvg max 20 (> 0 on 7946), imIfvg max 10 (> 0 on 7210), nPool max 40 (> 0 on 7984), nReg max 60 (> 0 on 7984), nPark max 6 (> 0 on 4412), nRegion max 27 (> 0 on 7984), nDead max 64 (> 0 on 7979)
  [S8P_ES5_ob] nonzero/engine bars: S8 inv 0/7987, S7 dupKeys 0/7987, S7 mergeViol 0/7987, S7 arriveViol 0/7987, S7 deadLive 0/7987, S8 inv1 0/7987, S8 inv3 0/7987, S8 inv4 0/7987, S8 inv6 0/7987, S8 badSt 0/7987, S8 dup8 0/7987, S8 state 0/7987, S8 tgt 0/7987, S8 acct 0/7987, S8 zone 0/7987, S8 flags 0/7987
  [S8P_ES5_ob] nWatch max 7 (> 0 on 1904), imFvg max 21 (> 0 on 7977), imIfvg max 10 (> 0 on 7916), nPool max 26 (> 0 on 7986), nReg max 41 (> 0 on 7892), nPark max 1 (> 0 on 125), nRegion max 18 (> 0 on 7986), nDead max 64 (> 0 on 7983)
  [S8P_NQ60_swing] nonzero/engine bars: S8 inv 0/6258, S7 dupKeys 0/6258, S7 mergeViol 0/6258, S7 arriveViol 0/6258, S7 deadLive 0/6258, S8 inv1 0/6258, S8 inv3 0/6258, S8 inv4 0/6258, S8 inv6 0/6258, S8 badSt 0/6258, S8 dup8 0/6258, S8 state 0/6258, S8 tgt 0/6258, S8 acct 0/6258, S8 zone 0/6258, S8 flags 0/6258
  [S8P_NQ60_swing] nWatch max 10 (> 0 on 3691), imFvg max 26 (> 0 on 6258), imIfvg max 10 (> 0 on 6221), nPool max 34 (> 0 on 6232), nReg max 60 (> 0 on 6232), nPark max 1 (> 0 on 1950), nRegion max 22 (> 0 on 6232), nDead max 64 (> 0 on 6255)
B2: PASS
B3: PASS
B4 · lifecycle shares of first trade-throughs (point levels; GAP in the denominator) against E6 per TF and E6's cross-TF min-max
  [S8P_NQ60] 1h: 2240 episodes; unresolved 9 (segment break 7, evicted 0, still watched 2); bars closing at their high or low 1.4 %, flat bars 0.0 %
    vs E6 pooled 1h: gap 2.5 (E6 1.2, +1.3 pp = +3.8 SE) cross-TF 1.1-1.3 OUTSIDE; rejected 49.8 (E6 50.9, -1.1 pp = -1.0 SE) cross-TF 48.5-50.9; reclaimedK1 14.5 (E6 13.9, +0.6 pp = +0.8 SE) cross-TF 13.9-14.7; reclaimedK2 5.4 (E6 5.7, -0.3 pp = -0.7 SE) cross-TF 5.7-6.3 OUTSIDE; accepted 27.8 (E6 28.3, -0.5 pp = -0.5 SE) cross-TF 28.3-29.4 OUTSIDE; failedBreakout 13.5 (E6 12.9, +0.6 pp = +0.8 SE) cross-TF 12.9-15.1; acceptedHeld 14.0 (E6 15.4, -1.4 pp = -1.9 SE) cross-TF 14.3-15.4 OUTSIDE; reclaimedAll 33.3 (E6 32.5, +0.8 pp = +0.8 SE) cross-TF 32.5-36.1; consumed 14.0 (E6 15.4, -1.4 pp = -1.9 SE) cross-TF 14.3-15.4 OUTSIDE
    vs E6 1h NQ (same series): GAP 2.5 (E6 3.0, -0.5 pp = -1.7 SE); WP+SR 69.6 (E6 69.7, -0.1 pp = -0.1 SE); UR 27.8 (E6 27.2, +0.6 pp = +0.6 SE); LR+FB 13.5 (E6 15.6, -2.1 pp = -2.9 SE); AH 14.0 (E6 11.4, +2.6 pp = +3.6 SE)
  [S8P_ES5] 5m: 933 episodes; unresolved 1 (segment break 0, evicted 0, still watched 1); bars closing at their high or low 8.8 %, flat bars 0.0 %
    vs E6 pooled 5m: gap 1.3 (E6 1.1, +0.2 pp = +0.5 SE) cross-TF 1.1-1.3; rejected 51.2 (E6 48.5, +2.7 pp = +1.7 SE) cross-TF 48.5-50.9 OUTSIDE; reclaimedK1 12.9 (E6 14.7, -1.8 pp = -1.7 SE) cross-TF 13.9-14.7 OUTSIDE; reclaimedK2 7.0 (E6 6.3, +0.7 pp = +0.8 SE) cross-TF 5.7-6.3 OUTSIDE; accepted 27.7 (E6 29.4, -1.7 pp = -1.2 SE) cross-TF 28.3-29.4 OUTSIDE; failedBreakout 12.6 (E6 15.1, -2.5 pp = -2.3 SE) cross-TF 12.9-15.1 OUTSIDE; acceptedHeld 14.9 (E6 14.3, +0.6 pp = +0.5 SE) cross-TF 14.3-15.4; reclaimedAll 32.5 (E6 36.1, -3.6 pp = -2.4 SE) cross-TF 32.5-36.1 OUTSIDE; consumed 14.9 (E6 14.3, +0.6 pp = +0.5 SE) cross-TF 14.3-15.4
    vs E6 5m ES (same series): GAP 1.3 (E6 1.4, -0.1 pp = -0.3 SE); WP+SR 71.1 (E6 71.2, -0.1 pp = -0.1 SE); UR 27.7 (E6 27.4, +0.3 pp = +0.2 SE); LR+FB 12.6 (E6 15.0, -2.4 pp = -2.2 SE); AH 14.9 (E6 12.4, +2.5 pp = +2.1 SE)
  [S8P_GC60] 1h: 391 episodes; unresolved 2 (segment break 0, evicted 0, still watched 2); bars closing at their high or low 0.8 %, flat bars 0.0 %
    vs E6 pooled 1h: gap 1.0 (E6 1.2, -0.2 pp = -0.3 SE) cross-TF 1.1-1.3 OUTSIDE; rejected 54.5 (E6 50.9, +3.6 pp = +1.4 SE) cross-TF 48.5-50.9 OUTSIDE; reclaimedK1 12.5 (E6 13.9, -1.4 pp = -0.8 SE) cross-TF 13.9-14.7 OUTSIDE; reclaimedK2 4.6 (E6 5.7, -1.1 pp = -1.0 SE) cross-TF 5.7-6.3 OUTSIDE; accepted 27.4 (E6 28.3, -0.9 pp = -0.4 SE) cross-TF 28.3-29.4 OUTSIDE; failedBreakout 10.5 (E6 12.9, -2.4 pp = -1.6 SE) cross-TF 12.9-15.1 OUTSIDE; acceptedHeld 16.4 (E6 15.4, +1.0 pp = +0.5 SE) cross-TF 14.3-15.4 OUTSIDE; reclaimedAll 27.6 (E6 32.5, -4.9 pp = -2.2 SE) cross-TF 32.5-36.1 OUTSIDE; consumed 16.4 (E6 15.4, +1.0 pp = +0.5 SE) cross-TF 14.3-15.4 OUTSIDE
  [S8P_BTC60] 1h: 2079 episodes; unresolved 2 (segment break 0, evicted 0, still watched 2); bars closing at their high or low 90.7 %, flat bars 46.6 %
    vs E6 pooled 1h: gap 2.0 (E6 1.2, +0.8 pp = +2.7 SE) cross-TF 1.1-1.3 OUTSIDE; rejected 22.7 (E6 50.9, -28.2 pp = -30.8 SE) cross-TF 48.5-50.9 OUTSIDE; reclaimedK1 20.4 (E6 13.9, +6.5 pp = +7.4 SE) cross-TF 13.9-14.7 OUTSIDE; reclaimedK2 11.0 (E6 5.7, +5.3 pp = +7.7 SE) cross-TF 5.7-6.3 OUTSIDE; accepted 43.9 (E6 28.3, +15.6 pp = +14.3 SE) cross-TF 28.3-29.4 OUTSIDE; failedBreakout 27.1 (E6 12.9, +14.2 pp = +14.6 SE) cross-TF 12.9-15.1 OUTSIDE; acceptedHeld 16.7 (E6 15.4, +1.3 pp = +1.6 SE) cross-TF 14.3-15.4 OUTSIDE; reclaimedAll 58.5 (E6 32.5, +26.0 pp = +24.0 SE) cross-TF 32.5-36.1 OUTSIDE; consumed 16.7 (E6 15.4, +1.3 pp = +1.6 SE) cross-TF 14.3-15.4 OUTSIDE
    vs E6 1h BTC (same series): GAP 2.0 (E6 0.4, +1.6 pp = +5.3 SE); WP+SR 54.1 (E6 70.8, -16.7 pp = -15.3 SE); UR 43.9 (E6 28.8, +15.1 pp = +13.8 SE); LR+FB 27.1 (E6 14.8, +12.3 pp = +12.6 SE); AH 16.7 (E6 13.9, +2.8 pp = +3.5 SE)
  [S8P_BTC60_2016] 1h: 2686 episodes; unresolved 0 (segment break 0, evicted 0, still watched 0); bars closing at their high or low 14.7 %, flat bars 0.0 %
    vs E6 pooled 1h: gap 0.6 (E6 1.2, -0.6 pp = -4.5 SE) cross-TF 1.1-1.3 OUTSIDE; rejected 53.5 (E6 50.9, +2.6 pp = +2.7 SE) cross-TF 48.5-50.9 OUTSIDE; reclaimedK1 13.1 (E6 13.9, -0.8 pp = -1.3 SE) cross-TF 13.9-14.7 OUTSIDE; reclaimedK2 6.5 (E6 5.7, +0.8 pp = +1.7 SE) cross-TF 5.7-6.3 OUTSIDE; accepted 26.4 (E6 28.3, -1.9 pp = -2.2 SE) cross-TF 28.3-29.4 OUTSIDE; failedBreakout 11.3 (E6 12.9, -1.6 pp = -2.6 SE) cross-TF 12.9-15.1 OUTSIDE; acceptedHeld 15.1 (E6 15.4, -0.3 pp = -0.5 SE) cross-TF 14.3-15.4; reclaimedAll 30.9 (E6 32.5, -1.6 pp = -1.8 SE) cross-TF 32.5-36.1 OUTSIDE; consumed 15.1 (E6 15.4, -0.3 pp = -0.5 SE) cross-TF 14.3-15.4
    vs E6 1h BTC (same series): GAP 0.6 (E6 0.4, +0.2 pp = +1.1 SE); WP+SR 73.0 (E6 70.8, +2.2 pp = +2.6 SE); UR 26.4 (E6 28.8, -2.4 pp = -2.8 SE); LR+FB 11.3 (E6 14.8, -3.5 pp = -5.7 SE); AH 15.1 (E6 13.9, +1.2 pp = +1.7 SE)
  [S8P_ES5_ob] 5m: 933 episodes; unresolved 1 (segment break 0, evicted 0, still watched 1); bars closing at their high or low 8.8 %, flat bars 0.0 %
    vs E6 pooled 5m: gap 1.3 (E6 1.1, +0.2 pp = +0.5 SE) cross-TF 1.1-1.3; rejected 51.2 (E6 48.5, +2.7 pp = +1.7 SE) cross-TF 48.5-50.9 OUTSIDE; reclaimedK1 12.9 (E6 14.7, -1.8 pp = -1.7 SE) cross-TF 13.9-14.7 OUTSIDE; reclaimedK2 7.0 (E6 6.3, +0.7 pp = +0.8 SE) cross-TF 5.7-6.3 OUTSIDE; accepted 27.7 (E6 29.4, -1.7 pp = -1.2 SE) cross-TF 28.3-29.4 OUTSIDE; failedBreakout 12.6 (E6 15.1, -2.5 pp = -2.3 SE) cross-TF 12.9-15.1 OUTSIDE; acceptedHeld 14.9 (E6 14.3, +0.6 pp = +0.5 SE) cross-TF 14.3-15.4; reclaimedAll 32.5 (E6 36.1, -3.6 pp = -2.4 SE) cross-TF 32.5-36.1 OUTSIDE; consumed 14.9 (E6 14.3, +0.6 pp = +0.5 SE) cross-TF 14.3-15.4
    vs E6 5m ES (same series): GAP 1.3 (E6 1.4, -0.1 pp = -0.3 SE); WP+SR 71.1 (E6 71.2, -0.1 pp = -0.1 SE); UR 27.7 (E6 27.4, +0.3 pp = +0.2 SE); LR+FB 12.6 (E6 15.0, -2.4 pp = -2.2 SE); AH 14.9 (E6 12.4, +2.5 pp = +2.1 SE)
  [S8P_NQ60_swing] 1h: 2155 episodes; unresolved 9 (segment break 7, evicted 0, still watched 2); bars closing at their high or low 1.4 %, flat bars 0.0 %
    vs E6 pooled 1h: gap 2.5 (E6 1.2, +1.3 pp = +3.8 SE) cross-TF 1.1-1.3 OUTSIDE; rejected 49.9 (E6 50.9, -1.0 pp = -0.9 SE) cross-TF 48.5-50.9; reclaimedK1 14.4 (E6 13.9, +0.5 pp = +0.7 SE) cross-TF 13.9-14.7; reclaimedK2 5.2 (E6 5.7, -0.5 pp = -1.1 SE) cross-TF 5.7-6.3 OUTSIDE; accepted 27.9 (E6 28.3, -0.4 pp = -0.4 SE) cross-TF 28.3-29.4 OUTSIDE; failedBreakout 13.5 (E6 12.9, +0.6 pp = +0.8 SE) cross-TF 12.9-15.1; acceptedHeld 14.1 (E6 15.4, -1.3 pp = -1.7 SE) cross-TF 14.3-15.4 OUTSIDE; reclaimedAll 33.1 (E6 32.5, +0.6 pp = +0.6 SE) cross-TF 32.5-36.1; consumed 14.1 (E6 15.4, -1.3 pp = -1.7 SE) cross-TF 14.3-15.4 OUTSIDE
    vs E6 1h NQ (same series): GAP 2.5 (E6 3.0, -0.5 pp = -1.6 SE); WP+SR 69.6 (E6 69.7, -0.1 pp = -0.1 SE); UR 27.9 (E6 27.2, +0.7 pp = +0.7 SE); LR+FB 13.5 (E6 15.6, -2.1 pp = -2.9 SE); AH 14.1 (E6 11.4, +2.7 pp = +3.6 SE)
  destinations seen in the aggregate: [7, 8, 9, 10, 11, 12, 13]
  SE = the binomial standard error of the run's share (sampling noise of n episodes; E6's own SE is far smaller).
  Differences: E6's pooled 1h row is 62 % BTC 2016-2025 (GAP 0.4 %), so CME series sit above its GAP share; the 2012 BTC
  window is a thin market whose trade-throughs close at their extreme, so few close back inside; DOL accepts at ts + 2
  (K = N = 3) and holds to ts + 13, E6 accepted at ts + 5 (6 closes) and held to ts + 16, so E6's LR + FB window is three
  closes longer: DOL's FB share sits below E6's LR + FB and its AH share above E6's AH by about as much; the rest is the candidate
  set (APEX pool: style sources, merge at creation, budget trim, ejection; registry entries leave by raid-drop with no
  event) and the sample (one series per run; E6 pooled 21 series, 84,580 episodes).
B4: PASS (shares reported; gated: >= 50 episodes per run, destinations 7-12 seen)
B5 · live: the provisional sweep tag never reaches state (repaint_test.mjs --mode live, provSweep ON, NQ 1h)
  PROBE S8 live: confirmed mismatches 0/12, bars without a confirmed update 0, provisional ticks 48, differing from the confirmed value 2
  17 signals, 12 live bars (synthetic x4); confirmed values equal the historical run: yes
  unconfirmed ticks showing the 7a tag 2 (need > 0); alert events on unconfirmed ticks 2 (need = 2: the PROVISIONAL alert only)
B5: PASS
B6 · negative controls (ES 5m, first 4,000 bars): each counter fires on its test copy
  [S8C_keep] inv1 > 0 on 3982 bars (need > 0); PARITY S8 inv > 0 on 3983 bars
  [S8C_agg] inv3 > 0 on 1095 bars (need > 0); PARITY S8 inv > 0 on 1095 bars
  [S8C_tch] inv6 > 0 on 83 bars (need > 0); PARITY S8 inv > 0 on 83 bars
  [S8C_pri] inv4 > 0 on 117 bars (need > 0); PARITY S8 inv > 0 on 117 bars
  [S8C_dupw] dup8 > 0 on 675 bars (need > 0); PARITY S8 inv > 0 on 3983 bars
  [S8C_ifvg] zone > 0 on 3344 bars (need > 0); PARITY S8 inv > 0 on 0 bars
B6: PASS
B7 · regression: PARITY S2 DOL Price = DOL Price on S8 (gated); DOL Price against S7 (reported)
  [NQ60] 6271 bars: S2 parity 0 mismatches; vs S7 1106 bars differ (first 44); bars with a target S8 6222, S7 6251; swept-target bars S8 941, S7 877; ledger hit rate S8 0.7842069434989789, S7 0.7639275766016713
  [ES5] 8000 bars: S2 parity 0 mismatches; vs S7 1440 bars differ (first 35); bars with a target S8 7969, S7 7969; swept-target bars S8 878, S7 772; ledger hit rate S8 0.7302904564315352, S7 0.6828703703703703
  [BTC60] 8000 bars: S2 parity 0 mismatches; vs S7 428 bars differ (first 91); bars with a target S8 7634, S7 7656; swept-target bars S8 459, S7 520; ledger hit rate S8 0.633358954650269, S7 0.6336109008327026
B7: PASS
B8 · provider bookkeeping: missing timeframes, unknown tickers and runtime warnings (0 required)
  [S8_NQ60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8_ES5] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8_BTC60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8P_NQ60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8P_ES5] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8P_GC60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8P_BTC60] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8P_BTC60_2016] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8P_ES5_ob] missing_timeframes [], unknown_tickers [], runtime warnings 0
  [S8P_NQ60_swing] missing_timeframes [], unknown_tickers [], runtime warnings 0
B8: PASS
B9 · PineTS ms/bar, S8 against S7 (reported, not gated)
  [NQ60] S8 12.27 ms/bar (6271 bars, 76925 ms); S7 14.89 ms/bar (6271 bars, 93406 ms)
  [ES5] S8 10.01 ms/bar (8000 bars, 80103 ms); S7 10.99 ms/bar (8000 bars, 87906 ms)
  [BTC60] S8 14.67 ms/bar (8000 bars, 117323 ms); S7 14.78 ms/bar (8000 bars, 118236 ms)
B9: REPORTED
B10 · validator: 0 errors and no new error or warning against S7
  S7: 0 errors, 0 warnings; lints 0/0/7
  S8: 0 errors, 0 warnings; lints 0/0/6
    new info (not gated) vs S7 (1 vs 0): apex-lint|APX5|2|barstate.isrealtime/ishistory: PineTS #.#.# marks the last bar of a closed historical dataset realtime (probe P#); lines #
    new info (not gated) vs S7 (1 vs 0): apex-lint|APX4|2|alert() (fires on realtime bars only; server-side alert history differs from the chart); lines #, #, #, #
    gone vs S7 (0 vs 1): apex-lint|APX5|2|barstate.isrealtime/ishistory: PineTS #.#.# marks the last bar of a closed historical dataset realtime (probe P#); lines #,
    gone vs S7 (0 vs 1): apex-lint|APX4|2|last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity); lines #
    gone vs S7 (0 vs 1): apex-lint|APX4|2|alert() (fires on realtime bars only; server-side alert history differs from the chart); lines #, #, #
B10: PASS
B: PASS
```
### Data
- `apex/validation/data/NQ_1h.csv.gz` sha256 `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74`
- `apex/validation/data/ES_5m.csv.gz` sha256 `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c`
- `apex/validation/data/BTC_1h.csv.gz` sha256 `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f`
- `apex/validation/data/GC_1h.csv.gz` sha256 `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce`
- `apex/validation/data/NQ_5m.csv.gz` sha256 `7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5`
- `apex/validation/data/BTC_15m.csv.gz` sha256 `f2560b145909d201bff3f15fd6172fb1457c7df354412f621ef4e1e2babf9417`
- `apex/validation/data/GC_5m.csv.gz` sha256 `cad66268742c24be606ed263970c60579f27a4992f48de36badb82b783217e1a`
### Summary
- G1=PASS G2=PASS G3=PASS G4=PASS G5=PASS B=PASS
- G6 record: snapshot `apex/APEX_TESTS/phase5/snapshots/S8.pine` sha256 `8accd73c189900ae177b2711b5ff553d26d425c7e1cd255a4b15474d1becf728`; log appended to `apex/APEX_TESTS/phase5/STEP_LOG.md`
- **S8 GATE: PASS**

## S8 step writer notes · 2026-12-10

**Record of S8:** the gate entry of 2026-12-10T19:13:48Z above (19:13-19:28 UTC; file and snapshot sha256 `8accd73c…`,
4,409 lines; `behavioural/S8.sh` sha256 `c960d7eb…`, `probes/s8_life_probe.pine` sha256 `e8d65515…`). The first S8
writer was stopped by the usage limit (orchestrator note above); its partial edit (about +540 / −70 lines,
uncompilable: the engine still referenced the v2 trackers and the retired inputs) was swept into sync commit 5160125.
The resumed writer verified it against `snapshots/S7.pine` and the card, kept what matched, and finished the step
(RESUME NOTE). The finished file (sha256 `8accd73c…`), `gate_steps.conf`'s S8 line, the probe and `behavioural/S8.sh`
were swept into the sync commits 635241b and 8c1fbc7 as work in progress (not step commits; the gated content is the
same). The S8 commit completes the step with this log and `snapshots/S8.pine`. The diff and the gate are against
`snapshots/S7.pine` (+847 / −284 lines). `indicators/dol_engine.pine` was not edited. The split point (S8a lifecycle |
S8b imbalance) was not needed.

### Scope delivered (S8 card, as ruled in ARCH §20.2)
1. **M06 types and state (§03, §11):** `Watch` (key, side, P, src, liqId, ts, A_w, pen, k, j, st 7 / 10, accBar, GAP;
   `lqWatch` ≤ 32, FIFO), `M06State` (last engine bar and its time, the committed target of t−1 and its event
   destination, the per-side aggregate `selTo` / `selRank` / `selKind` / `selTk` / `selFt` / `selLab` / `selGap`,
   `evAny`, `traded`, this bar's new watches, the per-bar invariant counters and the cumulative E6 share counters),
   the first-sweep map `sweptKeys` (≤ 20,000 keys, FIFO) for invariant 1. `Liq.st` / `stBar` carry every state; the
   14 state constants `ST_*` sit in §01.
2. **stepLife (§12, a `Liq` method; ARCH §6.2):** Z2 maxAway first (zones, A′ = ATR14[1]); a trade-through (strict
   `high > P` / `low < P` on the skipped-bar window) of a point in 3/4/5/6 → 8 Rejected (close back inside; WP / SR
   by pen0 = penetration / A′ against 0.33) or 7b Swept with a `Watch`; GAP = open beyond P; the dead key at 7b and
   8; a zone → Z3 (fill ≥ 0.5 → 12 with the dead key) or Z4 (crop the near edge, P = the new near edge, 11; an empty
   range → 12); a repeated crop is an 11 → 11 event; otherwise L4 / L5 on `lqPool` only (a touch within one tick:
   4/5 → 6, episodes more than 3 bars apart, `lastTouch`, RC_TOUCHED; 6 → 4 without touch). Parked zones take Z2-Z4.
3. **stepWatch (L8-L11):** k counts engine closes after ts: a close back inside at k ≤ 2 → 9 (WP / SR by the deepest
   penetration in A_w), else at k = 2 → 10 (accBar); in 10, j counts closes: back inside → 9 FB, j = 11 → 12 AH; no
   dead key (pushed at 7b). A′ na → pen na, label NONE.
4. **E3 (§13; ARCH §4.2, R-3, R-7):** before this bar's inserts (edge E-5): the segment break (a HOLE on this bar or
   on a skipped bar since the last engine bar) sends every pool, park and watch object to 13 with an event and no
   dead key and empties `lqReg` silently; else `lqPool` (descending), `imPark`, the watches of t−1, this bar's 7b
   watches appended, the FIFO cap (eviction counted, no event), the `lqReg` raid-drop. Every price test reads the max
   high / min low since the last engine bar (≤ 500 bars back; R-56); open and close are this bar's.
5. **The aggregate (R-5; `f_lifeEv`):** one event per side and bar among destinations 7b-13: the lowest rank at t−1,
   unranked last, ties to the smaller key (kind, keyTk, formT); `evAny` keeps the any-object view; the exported flags
   `evSweep`, `evReject`, `evReclaim`, `evAccept`, `evConsume`, `evZonePartial` (`M06State` methods, side q) read the
   selected destination; `tradedBest` on L6, L7, Z3, Z4 of the committed target of t−1. Events of M04 (ejection 13,
   trim / park eviction 14) are recorded with the object's state but outside E3's aggregate (as SUT-R).
6. **Invariant counters (DOL §5.5):** 1 a second first-trade-through of a key; 2 keys shared over `lqPool`, `imPark`
   and `lqWatch` (with S7's dupKeys); 3 the aggregate against its side's events; 4 a transition that wrote pPrior,
   rank, dAtr, dTk or side; 5 S7's deadLive; 6 a live 4-6 object left traded through; plus objects in a state their
   collection cannot hold. "PARITY S8 inv [L1]" sums them.
7. **State 7a (§14):** `sweepLive`, a display value from the committed state of the last engine bar, opt-in
   (`provSweep`, OFF): the "Traded through · live · provisional" label line and an alert that starts with
   "PROVISIONAL". It is never var state, never read by §13 and never plotted.
8. **M07 (E5; R-12):** `Zone` trackers `imFvg` (≤ 60, FIFO): CE, formation ATR, mitigation 0-3 with the near-edge
   crop, the void merge (same kind, the earlier tracker extended on the previous bar, untouched and its Liq live:
   the union of the bounds, the first key kept, RC_VOID on the Liq), inversion = a strict close beyond the far edge
   (it wins over mitigation), age 500; `imIfvg` (≤ 10): the original bounds with the opposite polarity, an
   overlapping iFVG of that polarity absorbs it (union), dropped on a close back through, more than 2 closes inside
   or age 500; the newest 3 drawn (Classic colours ARCH §13.2). HTF FVGs stay `Liq` only. OB / breaker trackers
   (`imOb`, OFF) keep S7's rules with the `Zone` fields. The chart FVG `Liq` is inserted at E6 (3) from this bar's
   tracker when q ≥ 0.45 (MATH F-11b) and the source is on.
9. **Selection (step 19):** candidates and the committed target in a live-target state (4, 5, 6, 11); a target that
   leaves the pool at E3 (7b, 8, 12, 13) leaves its ghost ("✕ SWEPT" / "⊘ INVALIDATED") and the selection picks
   anew on the same bar; a partly consumed zone stays the target at its cropped near edge.
10. **Alerts (§15):** "DOL Target Swept" is confirmed (tradedBest at the bar close, `alert.freq_once_per_bar_close`),
    naming the outcome (closed back inside / closed beyond / filled to its midpoint / partly filled, still live).
- **Inputs:** 56 → 50 (removed `fvgMin`, `obLook`, `obQMin`, `delivIn`, `ifvgMaxIn`, `ifvgMax`, `trackAge`; added
  `provSweep`). **Plots:** 38 of 64 (RC-PLOT), 31 of the 31 transient.
- **Transient parity plots added** (6): "PARITY S8 ev / evAny [L3]", "PARITY S8 inv / nWatch [L1]", "PARITY S8 im
  [L3]", "PARITY S8 nZone [L1]".
- **New test files:** `behavioural/S8.sh`, `probes/s8_life_probe.pine` (appended in PineTS only; per engine bar the
  split invariants inv1 / inv3 / inv4 / inv6, badSt, dup8, state, tgt, acct, zone and flags, the cumulative episode
  counters for B4 and the every-tick 7a value for B5).

### Decisions
1. **Segment break also on a skipped HOLE:** E3 tests `holeBar` or a HOLE stamped after the last engine bar's time, so
   a HOLE on a bar where the engine did not run still breaks the segment (SUT-R reads `holeBar` of the engine bar; on
   the gate data the two agree).
2. **FVG trackers run whatever the chart-FVG source switch says** (the iFVG display needs them); the `Liq` is inserted
   only when the source is on (SUT-R tracks only when it is on; the candidate set is the same).
3. **E3 before E4** (ARCH §3.2: M06 at E3, M03 at E4; S7 had E4 first, no data dependency); the BOS tracker of the
   FVG quality moved into E5.
4. **The v2 accuracy ledger** (`f_step`) is unchanged (its zone-touch rule included); S15 replaces it.
5. **Ranks are na until S10**, so the aggregate selects by key (all candidates unranked).
6. **iFVG:** v2's "faded beyond 15·atrE" drop is removed (not in R-12); merge on any overlap (SUT-R R-L18) instead of
   v2's ≥ 50 %; drawn on the last bar from `imIfvg` instead of persistent boxes.
7. **"Swept DOL Price" and the "DOL Target Swept" alert** follow `tradedBest` (L6, L7, Z3 and Z4), so a zone target's
   partial fill is reported with "partly filled, still live".

### Discrepancies (the architecture wins; recorded per BUILD_PLAN process rules)
- **D1 · "the four invariants":** DOL §5.5 lists six; 1, 2 (over the three collections), 3, 4 and 6 are S8 counters,
  5 is S7's deadLive; all are 0 on every engine bar.
- **D2 · interface flags:** the card lists five; ARCH §20.2 R-5 adds `evZonePartial`. They are `M06State` methods of
  the selected destination (`selTo`), not stored copies.
- **D3 · "v2 L1693-1704" and other line references** are DOL v2's; mapped by identifier.

### Harness findings
- **PineTS 0.13.1:** a method call on the element variable of a `for [i, x] in array` loop fails at run time ("a.sameAs
  is not a function"); index loops with a typed `Liq a = arr.get(i)` are used (the dup8 park scan, `f_capPark`). `to`
  cannot be a variable name in the PineTS transpiler (the probe uses `dq`). The validator did not report the stale
  `fvgMin` inside the `request.security` arguments of `f_ctxH`; PineTS did ("Undeclared identifier"); it is `FVG_MIN`.
- **BTC 1h, first 8,000 bars (2012):** a thin early market: 46.6 % flat bars and 90.7 % of bars close at their high or
  low, so few trade-throughs close back inside (rejected 22.7 % against E6's 50.9 %). The lifecycle is not at fault
  (invariants 0); B4 adds the 2016 window (`--skip 34953`, 8,000 bars from 2016-01-01), where rejected is 53.5 % and
  WP + SR 73.0 % against E6 BTC 1h's 70.8 %.
- **PineTS cost (B9, reported):** 12.27 / 10.01 / 14.67 ms/bar (NQ 1h / ES 5m / BTC 1h) against S7's 14.89 / 10.99 /
  14.78 (shared, loaded machine; earlier standalone runs read 18.09 / 14.03 / 18.64). Not a TradingView figure; the
  Profiler check stays with S20 / P6-R1.
- **L-TAG (report-only until S17):** 10 findings against S7's 9; the new one is the 7a `alert(sweepLiveMsg, …)` call,
  whose message carries its "[L1]" tag inside the variable (as `sweepMsg` does).

### Left for later steps (owner in brackets)
- State 5 Approaching and the ranks at t−1 [S10]; the event codes in the Debug panel and the sweep / reclaim markers
  [S16]; the alerts' move into E17 and the ledger [S15]; L-TAG blocking (alert calls whose tag is in a message
  variable) [S17]; the 31 transient PARITY plots [S20].

### Acceptance evidence (S8 card)
- **G1-G5, B and G6:** PASS (gate entry above, 19:13-19:28 UTC).
- **G1:** validator 0 errors, 0 warnings; APX lints 0 / 0 / 6 info. **G2:** pynescript parsed all 109 changed chunks
  against `snapshots/S7.pine`. **G3:** lints clean (L-WORDS 2, L-TAG 10 report-only); RC-PLOT 38 of 64, 31 of 31
  transient; RC-GLOB, RC-HIST and RC-DRAW clean; RC-COLL 0 blocking (11 inherited lines reported).
- **G4:** DOL Price is non-na on 99.57 / 99.87 / 97.24 % of bars after warm-up (NQ 1h / ES 5m / BTC 1h).
- **G5:** IDENTICAL at 6 cuts on NQ 1h and GC 1h with intrabars, on DOL Price, Swept DOL Price, the 15 S6, 9 S7 and 6
  S8 plots, with alerts; the self-test is 12/12 on both.
- **B2 (card: the invariants 0):** "PARITY S8 inv" and S7's four asserts are 0 on every engine bar of NQ 1h (6,258),
  ES 5m (7,987), BTC 1h (7,985) and the seven probe runs (GC 1h 1,074, BTC 1h 2016, ES 5m with OB, NQ 1h Swing); so
  are the probe's split counters (inv1, inv3, inv4, inv6, badSt, dup8, state, tgt, acct, zone, flags).
- **B3 (caps):** maxima watches 10 / 7 / 10 (12 on BTC 2016), FVG trackers 22 / 21 / 36, iFVG 10 / 10 / 10, pool 40 /
  24 / 39, registry 60 / 41 / 60, park 3 / 1 / 7, regions 23 / 16 / 28, dead ring 64 (NQ / ES / BTC); never above
  the caps (32, 60, 10, 40, 60, 30, 40, 64).
- **B4 (card: shares against E6; reported, gated on ≥ 50 episodes and destinations 7-12 seen):** NQ 1h 2,240 episodes
  rejected 49.8 % (E6 pooled 1h 50.9), K1 14.5 (13.9), K2 5.4 (5.7); against E6's NQ 1h row WP + SR 69.6 (69.7), UR
  27.8 (27.2), LR + FB 13.5 (15.6), AH 14.0 (11.4); ES 5m 933 episodes WP + SR 71.1 (E6 ES 5m 71.2), UR 27.7 (27.4),
  LR + FB 12.6 (15.0), AH 14.9 (12.4); BTC 1h 2016 2,686 episodes WP + SR 73.0 (E6 BTC 1h 70.8), UR 26.4 (28.8), LR +
  FB 11.3 (14.8), AH 15.1 (13.9); GC 1h 391 episodes rejected 54.5. Destinations 7-13 are all seen. The FB / AH
  offset follows the windows: DOL accepts at ts + 2 (K = N = 3) and holds to ts + 13, E6 accepted at ts + 5 and held
  to ts + 16, so E6 has three more closes for a failure (−2.1 / +2.6 pp on NQ, −2.4 / +2.5 on ES, −3.5 / +1.2 on BTC
  2016). E6's pooled 1h row is 62 % BTC 2016-2025 (GAP 0.4 %), so the CME series sit above its GAP share (NQ 2.5 %
  against E6 NQ's own 3.0 %).
- **B5 (7a never reaches state):** live mode on NQ 1h with `provSweep` on (12 bars × 4 ticks): confirmed values equal
  the historical run on all 17 signals, 0 / 12 mismatches; the 7a tag shows on 2 unconfirmed ticks and the alert
  events on unconfirmed ticks are those 2 PROVISIONAL alerts.
- **B6 (negative controls, ES 5m first 4,000 bars; one-anchor copies):** traded points kept live (no 7b / 8, no
  removal) → inv1 on 3,982 bars; the `evAny` bit not set → inv3 on 1,095; a Touched object skipping the
  trade-through test → inv6 on 83; a touch that writes pPrior → inv4 on 117; each new watch pushed twice → dup8 on
  675; the "more than 2 closes inside" iFVG drop removed → zone on 3,344.
- **B7 (regression):** "PARITY S2 DOL Price" = "DOL Price" on every bar; DOL Price differs from S7 on 1,106 / 1,440 /
  428 bars (items 8 and 9 change the candidate set and the selection; not attributed bar by bar); swept-target
  bars 941 / 878 / 459 against S7's 877 / 772 / 520; the interim ledger hit rate reads 0.784 / 0.730 / 0.633 against
  S7's 0.764 / 0.683 / 0.634 (reported, not a target).
- **B8 / B10:** no missing timeframes, unknown tickers or runtime warnings on the ten runs; validator 0 / 0 against S7's
  0 / 0, lints 0 / 0 / 6 against 0 / 0 / 7.

`indicators/dol_engine.pine` was not edited. NOT RUN: TradingView compile, Bar Replay, realtime alerts, Profiler.
