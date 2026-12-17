# ref_s16_alerts · usage card (BUILD_PLAN S16 behavioural reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s16_alerts.py`, a library and a CLI:
  - `run` (default) runs M24 on per-bar rows (CSV / JSON / JSONL) or a named synthetic scenario and prints the fires, the
    held events, the messages, the bundle and a rate report as JSON;
  - `probe` runs it on a `run_pinets.mjs` JSON (one row per chart bar, plots read by title) and, with
    `--compare-mask` / `--compare-held`, compares the Pine's alert class bitmask and held mask bar by bar;
  - `scan` is the card's string scan over a harness JSON's alert messages, with the data-quality suffix checked
    exactly against the probe's `dqCode` (`--dq-title`);
  - `check-records` checks X-ALERT's R1 and R2 on alert records;
  - `scenarios` lists the synthetic scenarios.
- **Tests:** `tests/test_ref_s16_alerts.py` (53 tests, about 4 s; group 6 reads the S10 T5 probe runs in
  `apex/APEX_TESTS/phase5/out/` and is skipped without them).
- **For:** the S16 step writer (S16a alerts, S16b tools and the behavioural script) and SUT-R's M24 update (card L701,
  `phase6/ref/sutr_signal.py`).
- **Written:** 2026-12-17 by the S16 test-support agent (BUILD_PLAN process rule 6), while the build is on S12.
- **Verified:** 2026-12-17 by the S16 reference verifier, from the same documents and without reading the builder's
  claims as evidence. 12 hand-worked sequences (45 checks: R1 at 10/11 engine bars across non-engine rows, R2's
  FFFHH pattern, class 8 keyed by (side, key) incl. formT-only and side-only changes, reset + R1 deferral, OFF by
  default with the flag set, class 9 on the t−1 side with destinations 7/8/12 vs 9/10/11, R-111 gating, every
  data-quality subsystem's state, words and worst-rule tie, class 14 transitions, the 1h and 5m class 13 windows,
  classes 10-12, the class 8 example verbatim) and a separate literal re-implementation of classes 9-15 under R1/R2
  (8 seeds × 3,000 bars, 0 differences) agree with `simulate()`. Four defects of the string scan were fixed (V1-V4
  below; open questions §8 Q17-Q20); `simulate()` needed no change.
  - **V1:** `check_message` allowed `lint_apex.sh`'s negations ("not an edge", "no edge", …). The card's scan "finds
    no "edge"" (L715) and R-106 item 6 says "never "edge" wording", so any "edge" now fails a message (R-51's "(not an
    edge)" is the wording R-106 replaced).
  - **V2:** `scan_harness` skipped every line starting "PROVISIONAL" unchecked. The card scans "every message"; the
    provisional sweep's message is now checked (prefix, "not a trade signal", tag, date, banned words) and its `freq`
    must be once_per_bar (L663).
  - **V3:** X-ALERT's "≤ 1 bundled `alert()` per bar" (VP L263) was checked nowhere; the scan now fails a second
    non-provisional `alert()` on one bar, a bundle whose `freq` is not once_per_bar_close (L632) and a PROVISIONAL line
    inside a bundle. On the S10 v2 run it reports 3 bundles on one bar (the v2 calls S16 removes).
  - **V4:** the card's "placeholders name surviving titles only" (L653) was not checked; each distinct
    `alertcondition` message is now checked (`check_condition_message`), and the CLI exits 1 unless `pass`.
- **Independence:** written only from the documents below. It never reads `apex/APEX_ULTIMATE.pine` or its snapshots.
  - BUILD_PLAN `### S16 · M24 DOL alerts` (L608-724; cited below as "card L…");
  - ARCH header L13 (class 8 OFF), §7.2 L484-492, §14 R-106 note L1208, §15 rules 8, 10 and 14 (L1278, L1280,
    L1284), §20.2 R-5 L1711, R-7 L1713, R-51 L1757, R-69 L1775, R-73 L1779, R-74 L1780, R-85 L1791,
    R-92 L1798, R-106 L1812 (items 6 and 12, the 2026-12-17 amendment), R-111 L1817, R-116 L1822;
  - VALIDATION_PLAN §1.2 X-ALERT L263, DEV-57 L1429 (VP-H3 (d) L1457, X-ALERT class 14 L1460), DEV-58 L1475
    (R1/R2 L1484-1486, X-DOL L1487, simulator numbers L1499-1500), DEV-59 (g) L1518, DEV-71 L1836 (frozen head
    `head -n 482` sha256 `95f9b2da…a47f3` checked before writing);
  - DOL §5.4 (destinations 7-13, live states 4, 5, 6, 11); REG INT-01 (event list states); BUILD_PLAN S6 L244 ("STALE =
    every listed event lies in the past"); `lint_apex.sh` L-WORDS (the banned words, read only);
  - v2 `indicators/dol_engine.pine` L2290-2307, read only for what class 15 is (the card's "v2 L2296, L2305 kept":
    "an FVG was closed through and inverted").
- **Rule when documents differ:** the card and ARCH govern; every reading the documents leave open is listed in §8.

## 1. What the S16 card checks, and what this reference supplies

| Card acceptance bullet (behavioural) | Reference |
|---|---|
| L708: from the alert records, no (class, side, key) fires again on the next 10 engine bars; no class on 4 of 5 consecutive engine bars | `check_records(records)`; CLI `check-records`; also run on every simulation (`rates.x_alert_pass`) |
| L710: class 8 fires exactly where X-DOL (a)-(c) hold, incl. a key change at an unchanged price and a held-back change announced later; class 9 exactly on the trade-through of the t−1 target with destination 7, 8 or 12, less the held bars; never on 11; at most once per target | `simulate()` (incremental, as E16 builds it) and `class8_bruteforce()` (X-DOL read literally over the fire history: a second code path, agreeing on 6 × 3,000 random bars); `compare_masks()` |
| L711: classes 10, 11, 12 fire exactly on the sides whose selected destination is 8 (rank at t−1), 9, 10, less the held bars | `simulate()`; `compare_masks()` "literal" reading |
| L712: the dq suffix of every message equals the worst subsystem's words decoded from `dqCode`, counter checked against the bar index or `slotMin`; absent when all OK | `decode_dq`, `worst_subsystem`, `dq_words`; `scan --dq-title … --slot-title …` |
| L713: 1h fixture, tier-A event at 14:45 → class 13 on the bar closing 14:00 | scenario `class13_1h` |
| L714: class 14 exactly on OK/WARMING → DEGRADED/BLOCKED transitions, less held; once with the EMPTY list, never with a current list and volume, again after a recovery | `simulate()`; scenarios `class14_empty`, `class14_volume`; `dq_code` input path |
| L715: "not a trade signal", a type tag, the formation date when a target is named; no "edge", "win rate", "accuracy", "BUY", "SELL"; no "," in a price | `check_message()` (provisional messages with `provisional=True`), `scan_harness()` (also X-ALERT's ≤ 1 bundled `alert()` per bar, the alert frequencies, and `check_condition_message()` on the `alertcondition`s) |
| L717: rate report per class (fires per 1,000 engine bars, held events, deferred class 8 announcements, the longest run with the shown (side, key) ≠ the last announced) | `rates()`; every command prints it (§6 has the numbers on the S10 probe runs) |
| L649 / R-111: classes 8-12 and 15 ANDed with `stdChart`; R-111's chart-type words | `STD_GATED`, `WORDS_CHART`; scenario `nonstd` (PineTS reads `chart.is_standard` = true, so this path is reference-only) |

## 2. Inputs

### 2.1 Per-bar rows

One row per chart bar, in order. Every field is optional except `time`; a missing field takes the default shown.
CSV headers are the field names; JSON is a list of rows or `{"rows": [...], "params": {...}}`.

| Field | Meaning | Source | Default |
|---|---|---|---|
| `time` | bar open, epoch ms (UTC) | harness `times` | required |
| `time_close` | bar close, epoch ms | `time_close` | `time` + TF |
| `bar_index` | Pine `bar_index` (the warming counters, `warm`, `vWarm`) | — | row index |
| `engine` | the bar is a confirmed engine bar (`m17.nEng` advanced); non-engine rows fire nothing and are not counted | card L641 | true |
| `n_eng` | (harness adapter only) `m17.nEng`; `engine` = it advanced | card L641 | — |
| `std_chart` | `chart.is_standard` | R-111 | true |
| `t_side` | shown target side +1 ▲ / −1 ▼; 0 or empty = no shown target ("t5 T side", `DOL side`) | card L620 | none |
| `t_kind`, `t_keytk`, `t_formt` | the shown target's key (kind, keyTk, formT) ("t5 T kind/keyTk/formT") | R-106 item 6 | — |
| `t_key` / `t_hid` | opaque key, used only when the triple is absent ("t5 T hid") | — | — |
| `t_price`, `t_name`, `t_dist_atr` | message parts: P via `format.mintick`, the level name, d in ATR | R-51, R-69 | — |
| `to_up`, `to_dn` | trade-through destination of T▲(t−1) / T▼(t−1) on this bar (0 none; 7, 8, 12 reached; 11 Z4 crop). Class 9 reads the side shown at t−1 | card L621, L694 | none |
| `best_to` | fallback when `to_up`/`to_dn` are absent: the destination on the t−1 shown side | card L694 | — |
| `sel_to_up`, `sel_to_dn` | M06's selected destination per side (`selTo`) | card L622-624, R-5 | none |
| `sel_rank_up`, `sel_rank_dn` | `selRank` not na at t−1 (class 10 only) | card L622 | false |
| `sel_kind_*`, `sel_keytk_*`, `sel_formt_*` (or `sel_key_*`), `sel_price_*`, `sel_name_*` | the selected object's key and message parts as shown at t−1 | card L629, L657 | — (a missing key: §8 Q11) |
| `ifvg_up`, `ifvg_dn` | a new iFVG on the side; `ifvg_kind_*`, `ifvg_keytk_*`, `ifvg_formt_*`, `ifvg_top_*`, `ifvg_bot_*` | card L627 | false |
| `dq_code` | the probe's `dqCode`; when present the six states are decoded from it and the raw flags below are ignored | card L645 | — |
| `warm`, `vstate` (−1 = WARMUP) or `vstate_warmup` | volatility WARMING while `warm` is false or `vState` = WARMUP | card L644 | `warm` = bar_index ≥ 513 |
| `slot_min` | M09's `slotMin` (volatility words counter) | card L648 | none |
| `ev_state` | event list state OK / EMPTY / STALE | REG INT-01 | derived from `params.events` (§8 Q10) |
| `vol_avail`, or `wfeed` (0 = unavailable), `volume` (empty/na = unavailable), `novol` | volume availability | card L644, R-74 | available |
| `vwarm` | `vWarm` | card L644 | bar_index ≥ 99 |

### 2.2 Parameters (`params`, or CLI flags)

| Parameter | Meaning | Default |
|---|---|---|
| `toggles` | {class: bool}, group ⑨; gates the bundle only (card L661-662) | 8 OFF, 9 ON, 10-15 OFF (ARCH L13; R-106 amendment; DEV-71) |
| `events` | list of `{"t": ms, "tier": "A" / "A-FOMC" / "B", "name": …}`; class 13 reads tiers A and A-FOMC | empty (the default EMPTY list) |
| `tf_minutes`, `tf_label` | chart TF (class 13's max(30 min, TF); `time_close`; the message's "5m") | 5, derived |
| `symbol`, `mintick` | message parts | "MNQ1!", 0.25 |
| `rules` | `R1R2` (the rule), or `R1`, `R2`, `none` (DEV-58's simulator variants) | `R1R2` |
| `counter_base` | the warming counter prints `bar_index + counter_base` (§8 Q5) | 0 |

## 3. Outputs

`simulate(rows, params)` returns `{"bars": [...], "rates": {...}, "params": {...}}`. Each bar record:

| Key | Meaning |
|---|---|
| `i`, `time`, `engine`, `n` | row index, bar open, engine flag, engine-bar count (`m17.nEng` from 0; absent on non-engine rows) |
| `flags`, `mask` | the output flags (the `alertcondition`s): classes after R1/R2 and R-111. `mask` = Σ 2^(class−8) (§8 Q8) |
| `cand_mask` | classes whose trigger held before the scope rules (the candidates) |
| `held`, `held_n`, `held_mask` | classes with an event held back by R1/R2 (class 8: a change deferred on this bar), the count per class, Σ 2^(class−8) |
| `fires` | one entry per fired key: `cls`, `side` (+1/−1; 0 for 13 and 14), `key` ("kind:keyTk:formT", "e:<ms>", "j:<j>:<time>"), `text` |
| `bundle` | the bundled `alert()` text: the toggled classes' messages in the order 8…15, joined by "\n"; None when nothing enters |
| `ann8`, `shown`, `c8_pending` | class 8's last announced (side, key) after the bar, the shown (side, key), and whether they differ |
| `dq_code`, `dq_states`, `worst`, `suffix` | R-106 item 12: the packed code, the six states (OK 0, DEGRADED 1, BLOCKED 2, WARMING 3), the worst (j, state), its words |
| `std` | `std_chart` on this bar |

`rates`: `engine_bars`, `rows`, `bundled_alert_bars`, `x_alert_pass`, and per class `fire_bars`, `fires` (keys),
`per_1000_engine_bars`, `per_bar`, `held_bars`, `held_events`, `windows_4of5`, `refires_10`, `in_bundle_bars`,
`unknown_keys`; class 8 adds `deferred` (= `announced_late`), `episodes_candidate`, `never_announced`,
`never_announced_ge3`, `longest_unannounced_run`.

## 4. Rules implemented (each with its source)

| # | Rule | Source |
|---|---|---|
| A1 | Only confirmed engine bars evaluate; engine bars are counted with `m17.nEng`, never `bar_index` | card L619 ("on confirmed engine bars only"), L641 |
| A2 | Class 8 candidate: the shown (side, key), key = (kind, keyTk, formT), differs from the last (side, key) class 8 announced; the last one resets to none on an engine bar with no shown target | card L620; ARCH L1812 item 6 "Class 8"; VP L1487 (a) |
| A3 | A held-back class 8 change is announced on the first later engine bar on which it is still shown and R1/R2 allow it; a target no longer shown is not announced | card L620, L660; VP L1487 |
| A4 | Class 9: T_σ(t−1) exists and its trade-through destination on this bar is 7, 8 or 12 (L7, L6, Z3); 11 (Z4 crop) is not reached; independent of class 8 (no `lastAnnId` gate) | card L621, L628; ARCH L1812 item 6 "Class 9"; VP L1460-1461, L1487 |
| A5 | Class 10: selected destination 8 with a rank at t−1; class 11: 9; class 12: 10; per side; independent of the shown DOL | card L622-624, L629; R-5; R-92 |
| A6 | Class 13: the first engine bar with 0 ≤ e − `time_close` ≤ max(30 min, chart TF), once per tier-A event | card L625; R-85 L1791 |
| A7 | Class 14: a subsystem j ∈ {volatility, chart type, events, volume} is DEGRADED or BLOCKED after OK or WARMING on the previous engine bar; all OK before the first engine bar; price and feed never; key (14, j, bar time) | card L626, L657; ARCH L1812 item 6 "Class 14"; VP L1460 |
| A8 | Class 15: a new iFVG on the side | card L627 |
| A9 | Keys: (8, side, key); (class, side, level key) for 9-12 and 15; (13, event time); (14, j, transition bar time) | card L657; VP L1486 |
| A10 | R1: a key that fired does not fire on the next 10 engine bars (fires at n block n+1…n+10; n+11 is free) | card L658; VP L1484 |
| A11 | R2: a class that fired on 3 of the previous 4 engine bars does not fire (so never 4 of 5) | card L659; VP L1485 |
| A12 | Classes 9-15: a held event is counted, flagged in the held mask and never sent later | card L660; VP L1487 |
| A13 | Flags carry the rules; the ⑨ toggles choose only what enters the bundle; no alert reads a ② toggle | card L650, L661-662 |
| A14 | Bundle: one per confirmed bar, classes in the order 8, 9, 10, 11, 12, 13, 14, 15 | card L632; R-51 (9 right after 8) |
| A15 | R-111: the output flags of classes 8-12 and 15 are ANDed with `stdChart`; 13 and 14 unchanged; chart-type words "● non-standard chart: DOL off [L1]", state BLOCKED | card L649; ARCH L1817; VP L1518 |
| A16 | Six subsystems j = 0…5 price, volatility, chart type, events, volume, feed; `dqCode` = Σ c_j·4^j, feed slot 0 | card L643, L645; ARCH L1812 item 12 |
| A17 | States: price OK; volatility WARMING while `warm` false or `vState` = WARMUP; chart BLOCKED when non-standard; events DEGRADED when EMPTY or STALE; volume DEGRADED when unavailable, else WARMING while `vWarm` false; feed OK | card L644, L649; ARCH L1812 item 12 "States" |
| A18 | Worst: BLOCKED > WARMING > DEGRADED > OK; ties to the lowest j, except among DEGRADED, where the highest j wins; the alert suffix never reads the feed | card L646; ARCH L1812 item 12 "The worst subsystem" |
| A19 | Words: "○ warming <n>/513 [L1]" while `warm` false; then "○ volatility slots <k>/5 sessions [L1]" while k = `slotMin` < 5; else "○ volatility warming [L1]"; "◐ event risk unknown [L1]"; "◐ volume unavailable [L1]"; "○ volume warming <n>/99 [L1]"; R-111's chart words | card L648-649; ARCH L1812 item 12 "Words" |
| A20 | Messages: decisive words first; "not a trade signal"; a type tag; `format.mintick` without separators; U+2212; ATR to 1 decimal; New York clock; the formation date when a level is named; the dq suffix when the worst subsystem is not OK, as the message's last segment | card L633-639; R-51; R-69; VP L1457 |
| A21 | Banned wording (scan): "edge" in any form, negations included (verifier fix V1), "accuracy", "win rate", the L5 words, "high probability", "strong", "BUY", "SELL", "%", "," inside a number, an ASCII minus before a digit, the feed's words | card L715; `lint_apex.sh` L-WORDS; R-51 |

Message templates (`message()`): class 8 is R-106 item 6's worked example, part for part:

```
APEX DOL ▼ new target · MNQ1! 5m · SSL 6853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2] · not a trade signal
APEX DOL ▲ target reached · MNQ1! 5m · BSL 101.00 · NY PM low formed 2026-01-21 · traded through [L3] · not a trade signal
APEX DOL ▼ target reached · … · filled to its midpoint [L3] · not a trade signal          (destination 12)
APEX ▲ liquidity sweep · MNQ1! 5m · BSL 125.00 · PDH formed 2026-01-20 · swept and rejected [L3] · not a trade signal
APEX ▼ reclaim · … · reclaimed [L3] · not a trade signal
APEX ▲ accepted beyond · … · accepted [L3] · not a trade signal
APEX tier-A event ahead · MNQ1! 1h · CPI at 14:45 NY [L1] · not a trade signal
APEX data quality warning · MNQ1! 1h · events DEGRADED [L1] · not a trade signal · ◐ event risk unknown [L1]
APEX ▲ new iFVG · MNQ1! 5m · 100.00–101.00 · formed 2026-01-20 [L3] · not a trade signal
```

Each message gets " · <worst words>" appended when the worst subsystem is not OK. Classes 9-15 are this reference's
templates (§8 Q1): compare them by `check_message()` properties, never by exact text, unless the S16 writer adopts them.

## 5. Commands

```bash
SP=<session scratchpad>; PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; O=apex/APEX_TESTS/phase5/out
$PY $R/ref_s16_alerts.py scenarios                                   # list the synthetic scenarios
$PY $R/ref_s16_alerts.py run --scenario class13_1h --all-bars        # JSON to stdout, rate line to stderr
$PY $R/ref_s16_alerts.py run --scenario stress --n 50000 --seed 16 --out $R/out/ref_s16_stress.json
$PY $R/ref_s16_alerts.py run --input rows.csv --toggle all --tf-minutes 60 --out $R/out/x.json
$PY $R/ref_s16_alerts.py probe --harness $O/S10P_NQ60.json --out $R/out/ref_s16_probe_NQ60.json
$PY $R/ref_s16_alerts.py probe --harness $O/S10P_NQ60.json --rules none      # DEV-58's "bare rule"
$PY $R/ref_s16_alerts.py check-records --records records.json        # exit 1 on an R1/R2 violation
$PY $R/ref_s16_alerts.py scan --harness <S16 run>.json --dq-title "<dqCode title>" --slot-title "<slotMin title>"
```

`--toggle` takes `class=0/1`, `all` or `none` (repeatable). `run` prints only the bars with fires or holds unless
`--all-bars`. The output carries the input's SHA-256 (or the scenario and seed), the command line and git HEAD.
`out/` is git-ignored.

## 6. Recorded runs (2026-12-17, Python 3.13.18)

### 6.1 DEV-58 reproduced on the S10 T5 probe runs (class 8; one probe row per chart bar, as DEV-58 counted)

Inputs: `apex/APEX_TESTS/phase5/out/S10P_NQ60.json` (sha256 `d0702814b4846ad4…`; script `b46769d7…`, data
`NQ_1h.csv.gz` `d32fe8a3…`, 6,271 bars) and `S10P_ES5F.json` (`9dea134371fde11b…`; data `ES_5m.csv.gz` `f3d57514…`,
16,786 bars). Fields: "t5 T side/kind/keyTk/formT/price/hid", "DOL Dist ATR [L2]".
Every number DEV-58 reports (VP L1499-1500: the bare rule, R1 only, R2 only, R1 + R2) is reproduced exactly; `tests/…TestDev58RealData` asserts them. The late / never
figures of the R1-only and R2-only rows and both ES 5m single-rule rows are this reference's (DEV-58 does not report them).

| Run | Rules | Fires | Per bar | 4-of-5 windows | Re-fires ≤ 10 | Announced late | Never announced (≥ 3 bars) | Longest unannounced run |
|---|---|---|---|---|---|---|---|---|
| NQ 1h | none (bare) | 2,002 | 0.319 | 202 | 297 | — | — | 0 |
| NQ 1h | R1 only | 1,777 | 0.283 | 86 | 0 | 51 | 217 (74) | 8 |
| NQ 1h | R2 only | 1,961 | 0.313 | 0 | 278 | 77 | 38 (0) | 2 |
| NQ 1h | **R1 + R2** | **1,758** | **0.280** | **0** | **0** | **83** | **233 (74)** | 8 |
| ES 5m | none (bare) | 3,613 | 0.215 | 89 | 525 | — | — | 0 |
| ES 5m | R1 only | 3,305 | 0.197 | 47 | 0 | 187 | 253 (99) | 9 |
| ES 5m | R2 only | 3,599 | 0.214 | 0 | 521 | 48 | 12 (0) | 2 |
| ES 5m | **R1 + R2** | **3,299** | **0.197** | **0** | **0** | **215** | **258 (97)** | 9 |

Class 8 holds on 712 engine bars (NQ) and 1,220 (ES) under R1 + R2. Keying by "t5 T hid" alone gives the same 1,758.
With the default toggles the bundle is empty on both runs (class 8 OFF; the S10 probe has no class 9 input), as
DEV-71 requires ("On default runs, X-ALERT additionally asserts 0 class 8 messages", VP L1841). Class 14 fires once on each (the default EMPTY event list,
events DEGRADED from the first engine bar). The S10 probe has no destination, selection, iFVG or `dqCode` field, so
classes 9-13 and 15 wait for the S16b probe (DEV-58's class 9 "approximation" is not repeated here).

### 6.2 Synthetic stress (`run --scenario stress --n 50000 --seed 16`, all toggles ON, 5m)

A shown target that changes on 10% of bars (40% of changes try one of the last 6 keys; none shown on 1% of bars),
reach events on 3% of bars (destinations drawn from 7, 8, 8, 12, 11), per-side selected events (8 on 2% with a 70% rank, 9 and 10 on 1.5% each),
iFVGs on 1% per side, volume outages (0.2% start rate, 1-29 bars), 0.2%
non-engine rows, an event (tier A, A-FOMC or B) every 288 bars. 49,897 engine bars; 9,511 bars carry a bundle; X-ALERT passes (0 windows, 0 re-fires per class).

| Class | Fire bars | Per 1,000 engine bars | Fired keys | Held events |
|---|---|---|---|---|
| 8 | 4,712 | 94.4 | 4,712 | 1,547 (deferred 234; never announced 165, 77 of them ≥ 3 bars; longest unannounced run 9) |
| 9 | 1,208 | 24.2 | 1,208 | 0 |
| 10 | 1,352 | 27.1 | 1,361 | 8 |
| 11 | 1,415 | 28.4 | 1,427 | 6 |
| 12 | 1,444 | 28.9 | 1,449 | 8 |
| 13 | 118 | 2.4 | 118 | 0 |
| 14 | 88 | 1.8 | 88 | 0 |
| 15 | 1,020 | 20.4 | 1,027 | 0 |

These rates describe the synthetic generator only, never a chart.

### 6.3 Scenarios

| Scenario | What it shows |
|---|---|
| `class8_example` | R-106 item 6's message, exactly (and with " · ◐ event risk unknown [L1]" when the list is EMPTY) |
| `class8_flap` | the side flips every bar between two keys: each key is blocked for the next 10 engine bars, and the deferred change is announced when shown again (fires at engine bars 0, 1, 12, 13, 24, 25) |
| `class9_reach` | destinations 8 and 7 (point) and 12 (zone) fire; 11 (Z4 crop) does not |
| `class10_12` | class 10 needs the rank (bar 1 has none and does not fire); 11 and 12 do not; class 10 ▼ and class 12 ▲ on one bar (the two-sides-of-one-class order is in the tests) |
| `class13_1h` | the 14:45 tier-A event fires on the bar closing 14:00 (R-85); the tier-B event is ignored |
| `class14_volume` | volume drops out, returns, drops out again: class 14 on both drops |
| `class14_empty` | the EMPTY list: class 14 once, on the first engine bar |
| `warmup` | bars 0-120: "○ warming n/513 [L1]" suffix, volume WARMING, events EMPTY |
| `nonstd` | non-standard chart: classes 8-12, 15 silent; class 14 once (chart BLOCKED); every suffix is R-111's words |
| `stress` | §6.2 |

## 7. How the S16 behavioural script should call it

1. **Export.** The S16b probe exports, one row per chart bar (card L692-695): `m17.nEng`, the shown target's
   "t5 T side"/kind/keyTk/formT (already in the S10 probe), `bestToUp`/`bestToDn`, per side `selTo`, the rank flag
   and (needed for R1, §8 Q11) the selected object's key, `dqCode`, `slotMin`, the alert class bitmask, class 8's
   announced (side, key) and the held mask.
2. **Rows.** `rows, meta = rows_from_harness(run_json, {"n_eng": "<nEng title>", "to_up": "<bestToUp title>",
   "to_dn": "<bestToDn title>", "sel_to_up": …, "sel_rank_up": …, "sel_kind_up": …, …, "dq_code": "<dqCode title>",
   "slot_min": "<slotMin title>"})` (CLI: `probe --map field=title …`). `meta["missing_titles"]` must be empty.
3. **Simulate.** `res = simulate(rows, {"tf_minutes": 60, "toggles": {c: True for c in CLASSES}})` (V-ALERTS: the
   class 8 assertions are read with class 8 on, DEV-71).
4. **Compare flags.** `cmp = compare_masks(res, plots["<bitmask>"], plots["<held mask>"])`:
   - class 8 must have `exact_mismatches == 0` (X-DOL (a)-(c), L710);
   - classes 9-15 must have `literal_mismatches == 0` and `held_without_candidate == 0` (L710-711, L714: "exactly …
     less the bars the held mask lists"); `exact_mismatches == 0` additionally checks the Pine's R1/R2 bookkeeping
     when every key is exported;
   - `fires_on_non_engine_rows == 0` for every class (L707).
   The announced (side, key) plot can be checked against `bars[*]["ann8"]`.
5. **Records.** Build `[n_eng, class, side, key]` from the Pine's alert records and the probe's level key, then
   `check_records()` must pass (L708). Two runs, default toggles and V-ALERTS: on the default run assert no class 8
   message (DEV-71).
6. **Messages.** `scan_harness(run_json, dq_title="<dqCode title>", slot_title="<slotMin title>")` must report
   `pass` (`failing == 0` and `conditions_failing == 0`; L653, L712, L715; X-ALERT's one bundle per bar). It classifies each bundle line by its decisive words; a line it cannot classify fails.
   If the writer adopts other templates for classes 9-15, edit `PHRASES` in a copy, not the check rules.
7. **Rate report.** Print `res["rates"]` per class beside §6.1 (L717). No threshold.
8. **Fixtures.** The 14:45 fixture (L713) is `scenario("class13_1h")`'s rows rebuilt as a 1h data file with the event
   list `2026-01-21 14:45 A` entered in the events input; the volume drop-out fixture (L714) matches `class14_volume`.

## 8. Open questions for the S16 writer

Each is implemented in its most literal reading; the parameter or default that carries it is named.

- **Q1 · Message texts of classes 9-15.** Card L633-638 and ARCH L1812 item 6 "Messages" list the parts, and the only
  worked example is class 8's ("APEX DOL ▼ new target · MNQ1! 5m · SSL 6853.50 · NY PM low formed 2026-01-21 · 1.8 ATR
  [L2] · not a trade signal"). §4's templates for 9-15 are this reference's. `check_message` checks the properties.
- **Q2 · Where the dq suffix goes in a bundle.** Card L639: "a data-quality suffix when the worst subsystem … is not
  OK"; VP L1457 (d): "every alert message on a bar whose worst subsystem … is not OK ends with that subsystem's
  words". Read as: every class message ends with it, so a bundle carries it once per line. The bundle separator
  (card L632 gives only the order) is "\n" (`BUNDLE_SEP`).
- **Q3 · Order inside one class.** Card L632 orders classes only. Two sides of one class on one bar: ▲ then ▼;
  class 13 by event time; class 14 by j.
- **Q4 · Which side's destination class 9 reads.** Card L621: "the shown target of the previous engine bar (T_σ(t−1))";
  card L694: the probe exports "the shown target's trade-through destination (`bestToUp` / `bestToDn` on the shown
  side; 0 when none)". On a bar where the reached target hands over to the other side, "the shown side" at t is not
  σ(t−1). The reference reads `to_up`/`to_dn` for the side shown at t−1; export both sides, or the t−1 side.
- **Q5 · The warming counters.** Card L648 "○ warming <n>/513 [L1]" and L712 "with its counter checked against the
  bar index" leave n = `bar_index` or `bar_index` + 1 open (`warm` = `bar_index` ≥ 513, so n = `bar_index` ends at
  512/513). Reference: n = `bar_index` (`counter_base` 0); the same for "<n>/99".
- **Q6 · R-111 "ANDed with `stdChart` at output"** (card L649; ARCH L1817 "their flags are ANDed with `stdChart` at
  output"). Reference: R1/R2 memory and class 8's announced key run on the engine flags; only the output flags are
  gated; the held mask is not gated. `chart.is_standard` is constant per chart, so this is unobservable in Pine.
- **Q7 · A class 13 event held by R2.** Card L625 "the first engine bar with … once per event" and L660 "a held-back
  event is not sent later". Reference: the event is consumed on its first in-window engine bar, fired or held.
- **Q8 · Bitmask bit order** (card L695; VP §1.3 "alert class bitmask"): bit (class − 8). Same for the held mask.
- **Q9 · Class 14 on DEGRADED → BLOCKED.** Card L626 "becomes DEGRADED or BLOCKED after being OK or WARMING on the
  previous engine bar": a DEGRADED → BLOCKED move does not fire. Two subsystems moving on one bar give two keys and one
  fire bar. The class 14 message names the moving subsystem and state, and ends with the worst subsystem's words (they
  can differ).
- **Q10 · STALE's reference time.** BUILD_PLAN S6 L244 "STALE = every listed event lies in the past": derived here as
  every event time < the bar's `time_close` (synthetic inputs only; the S16 check decodes `dqCode`).
- **Q11 · Keys of classes 10-12.** Card L657 keys them by (class, side, level key), but the S16b probe list (card
  L694) exports per side only `selTo` and the rank flag. Without the selected object's (kind, keyTk, formT) the
  reference cannot apply R1 to them: it gives such a candidate a key unique to its bar and counts it
  (`unknown_keys`); `compare_masks`'s literal reading still checks them against the Pine's held mask.
- **Q12 · "Names a target" (R-69 date).** Card L638 "a message that names a target carries its formation date";
  L715 "the formation date in every message that names a target". Reference: classes 8, 9, 10, 11, 12 and 15 name a
  level and carry "formed YYYY-MM-DD" (NY date of formT); 13 and 14 do not.
- **Q13 · Zone prices and the liquidity word.** The example prints "SSL 6853.50" for a ▼ point level. Reference: "BSL"
  for ▲ and "SSL" for ▼ in every level message, and one price (`t_price`, the probe's "t5 T price") for zones too; class
  15 prints its bottom–top range.
- **Q14 · Class 8's held mask.** Card L660/L695 define the held mask for the scope rules; for class 8 the reference
  flags every engine bar on which a change is pending and R1 or R2 holds it (so a change deferred for 3 bars sets 3
  bits). Class 8's own acceptance (L710) does not read the mask.
- **Q15 · Episode counting in the rate report** (card L717 "deferred class 8 announcements"): an episode is a maximal
  run of engine bars with one shown (side, key) that began as a change; "deferred" counts episodes announced after
  their first bar. This definition reproduces DEV-58's 83 / 233 / 74 and 215 / 258 / 97 exactly.
- **Q16 · Rounding.** `format.mintick` ties and the "0.0" ATR format are rounded half up on the shortest decimal repr
  (DOCS-SILENT); a value that prints differently in PineTS is a rounding-mode question, not a rule failure.
- **Q17 · The provisional sweep's message in the string scan** (added by the verifier). Card L715: "a string scan
  finds "not a trade signal" and a type tag in every message, and the formation date in every message that names a
  target"; L663: "the displayed target only, message prefix "PROVISIONAL""; ARCH L1208: "Every message carries "not a
  trade signal" …, its type tag and the target's formation date". Reference: the provisional message is scanned
  like the others, with "PROVISIONAL" in place of "APEX" as its first word, and must carry the formation date (it
  names the displayed target). Its data-quality suffix is not checked: card L639's suffix rule sits under "Bundled
  `alert()`", and the provisional alert fires on the live bar, where the engine's `dqCode` is the last confirmed bar's.
- **Q18 · `alertcondition` messages in the string scan** (added by the verifier). Card L652-653: "constant messages;
  their `{{plot("…")}}` placeholders name surviving titles only" (the three titles); L715 scans "every message".
  A constant message cannot carry a target's formation date (no surviving placeholder holds one) or the bar's dq
  suffix. Reference: each distinct `alertcondition` message must use only the three titles and carry "not a trade
  signal", a type tag and no banned word; neither the date nor the suffix is required. The architect may rule the
  date out of the `alertcondition`s explicitly.
- **Q19 · `n_eng` → engine in `rows_from_harness`** (added by the verifier). Card L641: "Engine bars are counted with
  `m17.nEng` (L1192, advanced at L5511)". The adapter marks a row as an engine bar when the exported `nEng` differs
  from the previous row's; the first row counts as an engine bar whenever `nEng` is not na. If the first chart bar is
  not an engine bar, export an explicit `engine` flag (`--map engine=<title>`), which the adapter prefers.
- **Q20 · A-FOMC as tier A for class 13.** Card L625 / R-85 "tier-A event"; REG INT-01 tiers "A-FOMC / A / B".
  Reference: tiers A and A-FOMC both count (`TIER_A`); B never does.

## 9. Tests

`$SP/apexvenv/bin/python -I -m unittest discover -s apex/APEX_TESTS/phase5/ref/tests -p 'test_ref_s16*'` (53 tests):

- formatting: mintick rounding and decimals, no separators, U+2212, no minus zero, ATR 1 decimal, NY dates across
  midnight;
- dq: packing and the feed slot, every worst-rule tie, every word and counter, raw-flag states, `dq_code` path = raw
  path;
- R1 at 9 / 10 / 11 engine bars (class 15 and class 8), per side; R2 on 2 vs 3 of the previous 4, the FFFHH pattern
  and "never 4 of 5" over every window; held events never sent later; one fire bar for two sides; class independence;
  non-engine rows skipped by the count;
- class 8: OFF by default with the flag set, key change at an unchanged price (keyTk and formT), side change, reset +
  R1 deferral, R2 deferral, a target no longer shown never announced, a return to a recent key, and the brute-force
  cross-check (6 seeds × 3,000 bars);
- class 9: destinations 7/8/12 vs 0/9/10/11, the t−1 side, `best_to`, no t−1 target, independence from class 8, R2;
- classes 10-12: the rank rule, both sides and order, independence from the shown DOL;
- class 13: the 1h 14:45 fixture, the 5m first engine bar and a skipped non-engine bar, tier B, A-FOMC, the window
  bounds (0, TF, TF + 1 ms, −1 ms) and the 30-minute floor, a held event dropped;
- class 14: EMPTY once, current list never, re-degrade, WARMING → DEGRADED, no DEGRADED → BLOCKED, price and feed
  never, two subsystems on one bar, OK-before on the first bar;
- R-111 gating; the class 8 worked example exactly; every generated message passes the scan with the exact suffix;
  14 planted message faults; bundle order, mask and toggles; `check_records`; `compare_masks` exact and literal with
  planted faults; `n_eng` → engine; unknown keys; the CLI (scenario, CSV round trip, `check-records` exit code); the
  harness scan with `dqCode`;
- the verifier fixes: no "edge" at all in a message, negations included (V1); provisional messages scanned, with
  planted faults (V2); one bundled `alert()` per bar and the alert frequencies (V3); `alertcondition` placeholders
  and the CLI exit code (V4);
- DEV-58 on the S10 probe runs (§6.1).
