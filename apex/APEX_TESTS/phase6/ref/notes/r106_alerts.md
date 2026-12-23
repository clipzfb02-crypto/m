# SUT-R gap G5: R-106 M24 alerts (classes 8-15) and M25 Clean "DOL only" (2026-12-18)

Files: `sutr_signal.py` (section 9, M24; M23 left in place, unused by M24), `sutr_visual.py` (M25 rewritten, version
0.2.0), `tests/test_r106_alerts.py` (46 tests), this note. Sources: ARCH §20.2 R-106 items 5, 6, 7, 12, R-107 ... R-111,
R-115, R-122 ... R-141, R-69, R-94; VALIDATION_PLAN DEV-57 / DEV-58 (read only; hash checked below). No Pine read, no
Phase 5 ref read. `sutr_engine.py` not edited: every new engine need is a change request (CR) below.

## 1. M24 readings (ARCH silent or terse; each from ARCH / VP, never from Pine)

- A-R1 Shown DOL = `M17OutX.classicSide / classicTarget` (R-19 hold, R-106 item 5). M24 falls back to `leadSide`
  only when the M17 output has no `classicSide` (older fixtures); M25 never reads `leadSide`.
- A-R2 Scope rules counted in M24's own engine-bar counter `nEng`. R1: a key that fired is blocked while
  `n - n_fired <= 10`; `fired` entries with `n - v >= 10` are pruned. R2: a class that fired on >= 3 of the previous 4
  engine bars is held (deque of 4 frozensets). Fires at most 3 of any 5 consecutive engine bars (checker C3(c) PASS).
- A-R3 Held events: class 8 defers (keeps the change and retries while the target is still shown; held bit set each
  held bar, R-135); classes 9-15 drop (counted in `held[c]`, held bit set, never sent late). A held class 13 event is
  used up (R-128).
- A-R4 R-127: R1/R2 memory and `ann8` run on the engine flags, before R-111's AND with `stdChart` (classes 8-12 and
  15; 13 and 14 never gated). alertconditions, the bundle and `alMask` read the gated flags; `alHeld` is not gated.
  Masks use bit (class - 8) (R-129); the engine's `classMask` keeps bit (class - 1) for its class8/class9 fields.
- A-R5 Toggles only pick the bundle's lines; the eight alertconditions (R-139 texts, id `alertcondition_<c>`) fire
  on the gated flags whatever the toggles. Bundle: one `alert()` per bar, id "alert", freq once_per_bar_close, lines
  joined with "\n" in R-124 order (8 ... 15; ▲ before ▼; class 13 by event time; class 14 by j).
- A-R6 Keys: (8, side, key), key = (kind, keyTk, formT); (9, σ(t-1), key); (10|11|12, side, key); (13, event ms);
  (14, j, bar time); (15, side, formT).
- A-R7 Class 9 = the LifeEvent of the T shown at t-1 with toSt in {7 SWEPT, 8 REJECTED, 12 CONSUMED}; PARTIAL (11, Z4
  crop) is never a reach. Classes 10-12: `select_life_event` per side (R-5); destination 8 -> 10 only when `rankPrev`
  is set, 9 -> 11, 10 -> 12; name and price from the t-1 snapshot, falling back to the current objects.
- A-R8 Class 13: `0 <= e - timeClose <= max(30 min, TF)`, tier A or A-FOMC. Class 14: j in {2, 3, 4}, a move from
  OK/WARMING to DEGRADED/BLOCKED; `prevDq` starts all OK, so a slot DEGRADED on the first engine bar fires (R-74).
  Class 15: a new ZoneX in `es.m07.imIfvg` with `invBar == bar.i`, g = -z.dir; the latest formT per side.
- A-R9 R-122 parts: <tf> "30s", "1m", "1h", "90m", "1D", "1W", "1M" (month tested first); <date> NY yyyy-MM-dd;
  <clock> NY "yyyy-MM-dd HH:mm"; <d> = |P - C| / A to 1 decimal, the ATR part dropped when A is na or <= 0; BSL/SSL
  word by side; <name> = `level_name` up to " · " (the EQ / approx suffix dropped).
- A-R10 R-123 suffix " · <worst words>" on every line; feed excluded. Worst: BLOCKED > WARMING > DEGRADED; ties to the
  lowest j except DEGRADED (highest j). Slots (R-106 item 12): price, volatility, chart type, events, volume, feed;
  codes OK 0, DEG 1, BLK 2, WARM 3; the price slot has no words. Warming words while bar_index < 513.
- A-R11 Defaults: class 9 ON, all others OFF (class 8 OFF by EP-5). `sutr_types.ALERT_DEFAULT_ON` is still {1 ... 5}:
  `alert_toggles` reads an input map equal to that stale default as R-106's defaults (CR-1).
- A-R12 Provisional (R-138): `live_m24` only with inputs.provSweep, on the unconfirmed bar, when
  `live.provSweepLive[g]` and M17's best of side g is the shown key; freq once_per_bar, class 16 slot.

## 2. M25 readings

V-R1 ... V-R12 in the `sutr_visual.py` docstring (target, drawing, label lines, Reached ✓ for 3 engine bars, DQ line
in Clean only, tfWarn / hFell, no-target and R-111 labels at (x0 + 20, C), ② Show toggles, grey dotted path and cone
OFF by default, Classic on the shown DOL, tooltip sentences, R-72 operators). Extra notes:
- No markers, tags, scenario, invalidation or status-of-scenario objects; `markers` / `tags` stay empty.
- The DQ chip is folded into the label in Clean (ARCH line 519), so `count_tables` = 0 in Clean.
- Other-side target (opt-in) has no label; Detailed extras are simplified (top 3 per side, thin line + one label).
- Classic look keeps the #39FF14 neon for ▲.

## 3. Change requests (owners other than G5)

- CR-1 `sutr_types`: `ALERT_DEFAULT_ON` -> {9}; `AlertClass` names for classes 8-15 (shim `alert_toggles` until then).
- CR-2 `sutr_types.Inputs`: add the ② Show toggles (`show` dict). Done 2026-12-23: `Inputs.show` over
  `sutr_types.SHOW_DEFAULTS`; an unknown key raises.
- CR-3 `sutr_debug` M26 `xCaps_targetLost` expects a target line on both sides; under R-106 only the shown DOL is
  drawn (other side opt-in). It now counts 1-2 on real runs and makes `run_plain` report NOT OK. Fix: check the
  shown side only (`classicSide`), and a box for a zone target.
- CR-4 `sutr_debug` `xScen_tag` flags while M23 still emits scenario ends (G13 turns M23 off).
- CR-5 `sutr_debug` X-BAND / target checks skip zones (box, not line).
- CR-6 Optional engine record fields `alMask`, `alHeld`, `ann8`, `engMask` for the S16 probe (`M24OutX` has them).
- CR-7 `SymbolInfo.current_contract` (R-115 is detected by the ticker regex `\d!$`).

## 4. Pre-R-106 assertions now failing in files G5 may not edit (owner applies; nothing weakened)

Full ref loop (22 files): 15 OK, 7 FAILED. Already listed by G4 (followups §5 item 2): test_engine_plain
`test_every_record_field_and_plot`, test_engine_scaffold `test_plot_titles_are_arch_13_6`, test_r67_export
`test_fields_declared_record_only`, test_r94_export `test_declaration`, test_calibration
`test_nq_1h_with_window_eviction`. New with G5:
- test_signal.py (1 F, 10 E): TestMessages / TestM24 / TestLive / TestR72 `test_m24_distance` use the removed API
  (`AlertIn(tfText=…, m23=…)`, `msg_qualified`, `TAG`, `TESTED_TEXT`, `_dist`, `ALERTCOND[1..7]`, old M24StateX
  fields, `live_m24` toggle 16). Fix: delete them; test_r106_alerts.py covers classes 8-15 and the provisional line.
- test_sutr_visual.py (15 F, 22 E): markers, tags, reason texts, scenario / invalidation / swept / status labels,
  "targetLabel" roles, the Clean DQ chip table, path and cone drawn by default, `NotImplementedError` without M20
  rings while the cone is off. Fix: delete the marker / tag / scenario tests; set `inputs.show = {"path": True,
  "cone": True}` in the path / cone / R-72 cone tests; build M17 with `classicSide / classicTarget` and read role
  "dolLabel" (test_r106_alerts.py `test_k4_pot_line_bucket_edge` ports the K4 bucket edge).
- test_sutr_debug.py (3 F, 3 E): TestAudit path tests need `show` path / cone ON; `test_audit_zero` and
  `test_with_the_visual_engine` hit CR-3 / CR-4.
- test_engine_plain `test_digest_only_cli` and test_r67_export `test_engine_run_from_a_later_start`: `xCaps_targetLost`
  (CR-3) only.

## 5. Checks run (2026-12-18)

- `tests/test_r106_alerts.py`: 46 tests OK (exact strings, R1 10-bar rule, R2, class 8 defer/reset, class 9 Z4
  negative and R2 drop, 13 window / used-up, 14 recovery, 15, R-111 gating, R-123 suffix, R-124 order, R-139 texts,
  provisional, M25 end state and toggles, K4 PoT bucket edge tv9 / raw).
- Real-data smoke, NQ 1h 2,000 bars (`$SP/g5_smoke.py`, 14.4 s): alertcondition 8: 538, 9: 246, 10: 178, 11: 179,
  12: 115, 14: 1, 15: 177; bundle 246 (class 9 only by default); 0 BUY / SELL / edge texts; final drawings 1 line
  (target) + 1 label "DOL ▲ PDH / 1.4 ATR [L2] · DS 55 (rank) [K2·L4] / Reached ✓ [L1] / ◐ event risk unknown [L1] /
  not a trade signal". Example line: "APEX DOL ▼ target reached · NQ1! 1h · SSL 20308.25 · NY PM L formed
  2025-03-24 · traded through [L3] · not a trade signal · ○ warming 37/513 [L1]".
- Stress `run_stress_sutr.py --tag apex_py_g5 --only S06,S11,S43b,S45,S48b` (results in the scratchpad):
  0 alert texts with BUY / SELL / QUALIFIED, 0 marker or tag drawings (final drawings: 1 "target" line, 1
  "dolLabel"). `check_stress.py --contract contracts/apex_py.json`: C1 PASS 5, C3 PASS 5 (the class 8-15 storms G4
  saw are gone), C4 PASS 5, C6 PASS 3 (n/a 2), C7 PASS 1; C2 FAIL 5 only `_p up/dn formT` (G4 item 3, checker);
  C5 FAIL 2 (S11, S45) only Range q10/q90 projection plots (G4 item 5, owner M20); every drawing in bounds.
- VALIDATION_PLAN `head -n 482 | sha256sum` = 95f9b2da… unchanged.

## 6. Limitations (honest)

- L-1 <name> is R-155's one table (`sutr_signal.level_name`). Age has no thousands separator.
- L-2 Class 8 fires often on real data (NQ 1h 538 / 2,000 bars as alertconditions; DEV-58 measured 0.280 per bar);
  it is OFF in the bundle by default (EP-5). The rate follows M17's hold, not M24.
- L-3 "live · provisional" in the label uses the bar's confirmed flag and the input. While
  that bar has entered a shown zone it reads "Zone entered · live · provisional" (R-153), beyond a shown point level
  "Traded through · live · provisional" (R-156 (b)).
- L-4 Display-only ② toggles (session / HTF levels, structure, liquidity map, imbalance boxes, ghosts) not modelled.
- L-5 Smoke scripts (other owners): `smoke_signal.py` runs (22 s, R-106 texts, no marker statistics);
  `smoke_sutr_visual.py` stops on `KeyError: 'markersDeleted'` (ops counter of the removed markers; fix: drop the
  marker counters); `smoke_sutr_debug.py` ends "INVARIANT VIOLATIONS" only from `xCaps_targetLost` 2 (CR-3).

## 7. Independent verification (2026-12-18)

Re-read ARCH §14 R-106 note, §20.2 R-106 items 5, 6, 12, R-107, R-108, R-111, R-122 ... R-141, header EP-5, and VP
DEV-57 / DEV-58 / DEV-71 (frozen head unchanged). No Pine opened.
- Hand checks (scratch script, values computed by hand): <tf> 30 s / 5 m / 90 m / 2 h / 4 h / 1 D / 1 W; <d> |6901.25 −
  6900| / 3 = 0.4166 → "0.4"; A = 0 drops the ATR part ("formed <date> [L1]"); <date> 03:00 UTC 21 Jan → NY
  "2026-01-20"; class 13 window max(30 min, 1 h) after timeClose: +60 min in, +61 min and −1 ms out; class 14
  DEG / OK / DEG / DEG → keys at bars 1 and 3 only (new key after recovery); worst slot (events DEG, volume DEG) → j 4,
  WARMING beats DEGRADED, BLOCKED beats WARMING, feed only with `with_feed`; "−1.50" for −1.5 at tick 0.25; R1 class 10
  same key at engine bars 1, 11, 12 → fire, held, fire; R2 class 15 new key each bar → 1 1 1 0 0 1 1 1. All match.
- Stress (`--tag apex_py_g5v --only S06,S11,S43b,S45,S48b`, 4 m 37 s): all ok; 0 messages with BUY / SELL /
  QUALIFIED / " edge"; ≤ 1 bundled alert per bar; bundle lines class 9 only (default toggles, so 0 class 8 lines,
  DEV-71); every line carries "not a trade signal"; final drawings 1 "target" line + 1 "dolLabel", 0 polylines; per
  alertcondition class, 0 windows of ≥ 4 fires in 5 consecutive chart bars; 0 class 9 lines repeating a level within
  10 bars. NQ 1h 2,000-bar smoke reproduces §5's counts.
- Fixes: (1) M25 "live · provisional" was inserted just before the last line; item 5 lists it right after
  "Reached ✓" (before the data-quality line and the warnings). Now inserted there (test
  `test_live_provisional_order_item5`). (2) M24 / M25: an M17 output carrying `classicTarget` but side 0 (no
  `classicSide`, old fixtures) took the target as side 0 (M24 treated it as no target, M25 drew ▼ / sell colour);
  the side now falls back to the target's own `side`.
- Not changed (readings, recorded): alertconditions fire on the gated flags whatever the ⑨ toggles (R-106 item 6
  "the toggles only choose which flags enter the bundle"), so the default run has alertcondition 8 events but 0
  class 8 bundle messages; a checker that counts alertcondition events as "messages" for DEV-71's "0 class 8
  messages" would need that distinction. The path-end text carried "[L4]" after item 5's words until R-164.
- Ref loop after the fixes: same 7 files fail with the same counts as §4 (all in files G5 may not edit); no new failure.

## 8. R-165 (2026-12-23)

Written from ARCH §20.2 R-165, R-12, R-146, R-147, R-156, §13.2 and DOL §3.3. No Pine opened.
- (a) `sutr_sessions.print_bars` finds the chart bar that printed a session high / low (Phase A columns `m12_finHB`,
  `m12_finLB`; `SessionLevel.hiBar`, `loBar`; not exported); M04 takes it as `anchorBar` instead of the scan's bar, so
  the scan's 300-bar limit no longer applies to a session. Ties at nine digits (R-72). Effect on merges: the chart
  swing of a printing bar that opened before S is now the same print (DOL §3.3), so `eqCount` and `RC_EQ` of such a
  level can be one lower / unset; no exported series reads either.
- (b) As R-165 was made exact: the shown target, the side's best and every target flagged `dolHit` are left out of
  `M17OutX.ranks`, then the first two are drawn (refill). A na: no distance part.
- (d), (e) `outcome_lines` is the only status part of the Classic and the no-target label; the live tag goes on the
  DOL label only.
- (f) Left edge = the bar that confirmed the original FVG, the earliest after a merge (`ZoneX.gapBar`, display only);
  "newest" = the order of the inversions, a merged record keeping its place. The boxes follow the look alone: not the DOL target toggle, not the imbalance toggle; none on a
  non-standard chart.
- `run_stress_sutr.py` writes the tick of the run (`symbol_info_of(scenario).mintick`) as `mintick`.
