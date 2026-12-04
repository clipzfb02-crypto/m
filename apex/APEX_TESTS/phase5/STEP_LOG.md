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
