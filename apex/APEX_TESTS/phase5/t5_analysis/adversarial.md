# S9 T5 analysis · Analyst B: adversarial alternatives and honesty

- **Question:** the S9 milestone T5 (start-point convergence) fails on ES 5m in the strict target class. "DOL Price" needs 188 bars to converge at skip 250 and 2,289 at skip 1,000. "Swept DOL Price" needs 2,290 at skip 1,000. The limit is 2·H = 120. NQ 1h passes. A second question (D2) asks how to class "DOL Dist ATR [L2]".
- **Script:** `apex/APEX_ULTIMATE.pine`, sha256 `302e40e4def633582b5f13ad85ab769adb69aeb1c3d3d3a5b9fde3367ef72cec`, unchanged. Every probe ran on byte-identical copies in scratch (Appendix A).
- **Harness:** PineTS 0.13.1 (`validation/pine/run_pinets.mjs`, `--skip`, `--append`). Data: `ES_5m.csv.gz`, first 3,400 bars, 2026-01-20 10:55 to 2026-02-05 19:10 New York time. Identity tolerance: the harness's `same()`, 1e-9 relative.
- **Results seen:** yes. Everything below was written after the S9 failure, the writer's notes and the independent review in `STEP_LOG.md` were read. No hit-rate statistic was computed (VP-0b). The analysis cites only existing evidence ids.

---

## 0. Summary

1. **The writer's diagnosis is right in kind, but its attribution rule is too loose, and it mislabels one episode.**
   - 60 of the 61 disagreeing bars at skip 1,000 have a full-run target that was confirmed before the later start. The one remaining bar (931) is a 1-bar release of the 2-bar challenger.
   - At skip 250, bars 185-187 are **not** pre-start history. The full run's target there is a post-start chart FVG (key 6,900.5, top 6,903.25), confirmed at later bar 69. Both runs held it in the same state from bar 69 to bar 150.
   - At later bar 151 the later run ejected that FVG for good. Its `atrE` was still ATR14 (the R-53 fallback, since ATR200 is na before later bar 199), so the ratio was 15.391 > 15. The full run, using ATR200, measured 5.802 and kept it.
   - `STEP_LOG.md` reads this episode as pre-start zone history. Filing it there, or as a knock-on of a pre-start candidate, is wrong: it is a second, designed start dependence (M2 below).
2. **A narrow rule ("the full-run target was confirmed before the start") does not rescue S9.**
   - At skip 250 it still fails at 188: 13 bars come from a swing low whose pivot window straddles the start, and 3 bars from M2.
   - At skip 1,000 it fails at 932, because bar 931 is excused only if selection memory is admitted.
   - The broad rule, "or a knock-on of such a candidate", rescues S9 only by absorbing mechanisms it does not name. It would also absorb a planted defect (§2.2).
3. **Recommendation: typed provenance attribution (TPA) for the target plots** (§2.4, ruling text in §6).
   - Each disagreeing bar is excused only by a named mechanism type, with exported per-bar evidence. Each type has a membership check in both directions, and pre-start levels are verified against raw OHLC.
   - The release window is limited to the 2-bar challenger, and unknown means FAIL. The ≥ 98% tail clause still binds attributed bars, as DEV-49 already does for the marker, state, stop and CRR′ plots.
   - Planted positive controls must FAIL under the rule and an unmodified copy must PASS. Both run **before** S9 is re-read under it.
   - With TPA, S9 ES 5m passes at skip 1,000. At skip 250 it passes only if M2 (the R-53 fallback ejection) is admitted as a type. That is the one design decision the ruling must make (§2.5).
4. **Alternatives** (§3):
   - (a) An age cap: reject. There is no evidence for one, and it cannot rescue strict 2·H without deleting prior-day, week and session levels.
   - (b) The episode reading: reject as a gate. It is post hoc under DEV-3, it would have passed v2, and it passes the planted defect.
   - (c) A history-length rule: use it only as a diagnostic. As a gate it is vacuous, because pools need not converge, and it hides pool-acting defects.
   - (d) Declaring targets N/A: only as an explicit fallback until S14, with the diagnostic kept.
5. **A blind spot, independent of attribution.** The skips 250 and 1,000 are both multiples of 2, 5, 10, 25, 50, 125 and 250, so any `bar_index % k` defect with such a k is invisible to T5.
   - A planted `bar_index % 5` defect produced a T5 result identical to the baseline.
   - Fix: add an odd, report-only skip (for example 1,009) and a lint (§2.6).
6. **User honesty** (§4). On TradingView the loaded history depends on the plan and on time, and APEX keeps untraded levels with no age limit. So two charts of one symbol and timeframe can show different targets.
   - The indicator should print each level's formation date and age, and say once that levels formed before the first loaded bar are not known. The docs should say the same, with typed tags.
   - The one start-dependent display value (`firstBarTime`) must stay out of the engine and out of every plot.
7. **D2** (§5). The ATR14 seed-residue argument is confirmed exactly: the measured convergence is 282 and 273 bars on NQ 1h, and the errors decay at exactly (13/14)^n.
   - 1e-9 relative is the right tolerance for identity and the wrong instrument for a ratio over a seeded RMA during the seed period.
   - Replace "reported" with a **seed-law class**: check that the difference is exactly the RMA seed law, check that the numerator |P − C| is identical, and apply strict identity once the seed gap falls below 1e-9. The class has no slack, so it still catches any other start dependence.

---

## 1. What the probes show

### 1.1 Method

A probe section was appended at run time (`--append`), so the shipped plot budget was not touched. It exports, per bar:
- the target's kind, source, key tick, formation time and `confBar`;
- an order-free count and hash of the pool and registry members confirmed at or after a given bar, and a count of those confirmed before it;
- ATR14.

A second probe exports a sorted list of post-start pool members, and a third traces one key. Runs used the full history, skip 250 and skip 1,000 on ES 5m, with 3,400 bars.

### 1.2 Target disagreements by provenance

**Skip 1,000.** The later run has 2,400 bars, from 2026-01-26 02:15 NY.
- DOL Price differs on 61 bars in 9 episodes; `bars_to_converge` is 2,289.
- Swept DOL Price differs on 7 bars (1, 7, 86-88, 931, 2,289).

| later bars | full-run target (kind / source / confBar) | later-run target | type |
|---|---|---|---|
| 0-20 | swing BSL c893, range SSL c995, imbalance FVG_DN c890 (all pre-start) | na, or a swing BSL c19 (post-start) | A1 |
| 22-27 | swing BSL c893 (pre) | na | A1 |
| 30-33 | swing SSL c951 (pre) | na, or London BSL c27 | A1 |
| 80-87 | PD BSL c582 / c834, NY PM BSL c874 (pre) | FVG_UP c79, swing SSL c52 / c82 | A1 |
| 929-930 | Asia SSL c960 (pre) | STF SSL c93 (HTF level formed pre-start, known to both runs) | A1 |
| 931 | FVG_DN c1928 (post-start, later 928) | STF SSL c93 | A3 (1-bar challenger release) |
| 1,341-1,344 · 1,368-1,377 · 2,273-2,275 · 2,287-2,288 | NY PM SSL 6,853.5, push at bar 336 (pre) | FVG_DN or range BSL (post-start) | A1 |

Totals: 60 bars are A1 (pre-start) and 1 bar is A3. The Swept differences all fall inside a DOL Price episode or no more than 1 bar after one.

**Skip 250.** The later run has 3,150 bars, from 2026-01-21 08:45 NY.
- DOL Price differs on 23 bars in 3 episodes; `bars_to_converge` is 188.
- Swept DOL Price differs on 1 bar (7).

| later bars | full-run target | later-run target | type |
|---|---|---|---|
| 0-17 | NY PM BSL c60 (pre), range SSL c243 (pre), swing SSL c253 (pivot bar 248 < 250, confirmed later bar 3) | na, or FVG_UP c13 | A1 (7 bars) / M5 straddle (part of 13) |
| 41-42 | swing SSL c253 (straddle) | FVG_DN c34 | M5 straddle |
| 185-187 | **FVG_UP key 6,900.5, top 6,903.25, confBar 319 = later 69 (post-start)** | FVG_DN c179 (6,924.25) | **M2** |

Totals: 7 bars are A1, 13 bars are M5 and 3 bars are M2.

### 1.3 The skip-250 episode 185-187 (M2)

The key trace (`probe_key.pine`) shows the following.
- The FVG keyed 6,900.5 exists in both runs with the same state from later bar 69 through 150.
- At later bar 151 the later run ejects it. There, |P − C| / `atrE` = **15.391** in the later run, where `atrE` = ATR14 because ATR200 is na until later bar 199 (ARCH R-53). In the full run the same ratio is **5.802**, with `atrE` = ATR200 = 5.214.
- Ejection beyond 15·`atrE` is terminal for chart zones (DOL §5.1, ARCH §10.4).
- At bars 185-187 price came back, and the full run selected the zone it still held. The later run no longer had it.

M2 is post-start and designed. It is not time-bounded either: the ejected zone could become the full run's target hundreds of bars later.

### 1.4 Pool and registry parity (post-start members only)

| | skip 250 | skip 1,000 |
|---|---|---|
| registry, post-start members | identical on every bar | identical on every bar |
| pool, post-start members | differ on 443 bars: [3-94], [100-448], [755-756] | differ on 158 bars: [27-79], [125-133], [135-212], [231-237], 421, 467, [493-500], 539 |
| last bar the full run still holds a pre-start object | pool: later bar 94; registry: later bar 6 | pool and registry: later bar 2,302 |

The member-level reading for skip 250 is:
- bars 3-7: the full run holds a swing SSL and an FVG that the later run lacks (consistent with M5 window straddle);
- bars 100-148: full-only SSLs, inside the fallback window (M2-consistent);
- bars 151-448: the ejected FVG 27602 and an SSL 27613 (M2, verified for 27602).

The member-level reading for skip 1,000 is:
- [27-79]: a later-only BSL, probably merged into a pre-start object in the full run (M4; *not verified*);
- [125-212]: full-only SSLs inside the fallback window (M2-consistent);
- 421-539: the full run keeps an SSL 1-8 bars longer. This is consistent with ejection timing moved by the ATR200 seed residue (M3); the ratio was not exported, so it is *not verified*.

Apart from skip-250 bars 185-187, none of these pool differences changed the target.

### 1.5 Mechanisms

| code | mechanism | designed? | direction |
|---|---|---|---|
| M1 | an untraded object confirmed before the later start stays in the full pool (DOL §3.4 no age cap; §5.1 no expiry) | yes | the full run holds it; the later run cannot |
| M2 | the later run's `atrE` = ATR14 until ATR200 exists (R-53), so a chart zone 15 to about 40 ATR14 away is ejected terminally in the first 199 bars | yes (R-53, §5.1) | the later run loses a post-start object |
| M3 | the ATR200 seed residue (≥ 1e-3 relative until later bar ≈ 950-1,400 on ES 5m) moves ejection at 15·`atrE` and re-entry at 10·`atrE` | yes | either run |
| M4 | merges, trims or evictions caused by a named pre-start object (merge tolerance 0.10·A; pool cap 40, farthest evicted) | yes | either run |
| M5 | a formation window (pivot, session, FVG triple) straddles the start | yes | the later run lacks the object or holds a partial one |
| S | the selection memory: the committed target is kept until a nearer challenger leads on 2 consecutive bars (code §19) | yes | ≤ 2 bars after any other episode |
| W | later-run warm-up: ATR14 is na before later bar 13, so `dAtr` is na and there is no candidate | yes | later target na |

### 1.6 Seed residues (own RMA with Pine semantics, from the data files)

The relative gap between the later and full ATR falls below each threshold at the later bar shown.

| series | δ0 (relative, at the seed bar) | ≤ 1e-9 | ≤ 1e-6 | ≤ 1e-4 | ≤ 1e-3 |
|---|---|---|---|---|---|
| NQ 1h ATR14 skip 250 | 0.1778 | 282 | 187 | 121 | 85 |
| NQ 1h ATR14 skip 1,000 | 0.1163 | 273 | 182 | 113 | 82 |
| ES 5m ATR14 skip 250 | 0.3173 | 287 | 201 | 144 | 99 |
| ES 5m ATR14 skip 1,000 | 0.01511 | 248 | 141 | 80 | 50 |
| ES 5m ATR200 skip 250 | 0.2848 | 4,137 | 2,703 | 1,754 | 1,414 |
| ES 5m ATR200 skip 1,000 | 0.0601 | 3,709 | 2,273 | 1,327 | 947 |

The NQ 1h ATR14 rows reproduce the writer's Dist ATR convergence (282 and 273) exactly. The ES 5m skip-250 row matches the Dist ATR episodes (the last differing bar is 286).

---

## 2. Attribution risks

### 2.1 Hypothetical start-dependence defects

The rules compared:
- **Writer:** the full target is pre-start, or the bar is a knock-on of such a candidate.
- **Narrow:** the full target was confirmed before the start.
- **TPA:** §2.4.

"Excused" means the defect would be wrongly passed.

| id | planted defect (one line) | what T5 sees | writer | narrow | TPA |
|---|---|---|---|---|---|
| HD-1 | a stride on `bar_index % k` with k dividing 250 (e.g. re-entry every 5 bars); also a ring buffer written at `bar_index % N` with N dividing 250, read as "oldest" | nothing: both skips are ≡ 0 (mod k), so both runs share the phase (PC-5 below) | invisible | invisible | invisible: needs the odd skip and the lint (§2.6) |
| HD-2 | the same with k not dividing the skip (PC-1: `bar_index % 7` re-entry) | disagreements on post-start objects | **excused**: an unbounded "knock-on" covers every bar after the first pre-start episode | caught | caught (unknown, FAIL) |
| HD-3 | a first-bar phantom: `var float refHi = high` used as a BSL candidate until the first pivot | the full phantom (bar 0) is "pre-start"; the later phantom sits at later bar 0 | **excused** on every bar where the full target is the full phantom or any pre-start level: the rule never looks at the later target | **excused** on the same bars | caught: the later target is not in the full pool (membership) |
| HD-4 | array-position dependence: index 0 treated as "oldest" or as a tie-break sentinel | in the full run index 0 is a pre-start object, in the later run a post-start one | **excused** under "a named pool member is pre-start" | excused on bars where the full target is that member | caught when both targets are in both pools (unknown); bars where the target itself is the index-0 pre-start object look like M1, and the defect still shows elsewhere |
| HD-5 | a cumulative unit: `ta.cum(tr)/(bar_index+1)` as the FVG_MIN unit | later-only or full-only post-start FVGs | **excused** on every bar where the full target happens to be a pre-start level (6,853.5 was the full target on bars spread over later 1,341-2,288) | **excused** on the same bars | caught: the later target is not in the full pool |
| HD-6 | an uninitialised `var` (na previous swing) blocks the first structure event, so a post-start level never forms in the later run | the later run lacks an object whose formation window lies entirely after the start | **excused** as knock-on near an episode | caught unless the full target is pre-start at that bar | caught: M5 requires the formation window to start before the start time |
| HD-7 | capacity: oldest-first eviction at the pool cap instead of farthest-first | the full run evicts pre-start objects, the later run evicts post-start ones | **excused** under "a named pool member is pre-start" | excused when the full target is pre-start | caught: A6 needs an exported eviction event whose evicted object is the farthest by the exported distance |
| HD-8 | a sticky pre-start level: a lifecycle bug keeps a pre-start level live after a trade-through | exactly the 6,853.5 pattern, for as long as price stays near it | **excused indefinitely** | **excused indefinitely** | caught: the raw-OHLC check finds the trade-through |

The reviewer's check 4 confirms that 6,853.5 is a genuine untraded level: the lowest low over bars 337-3,288 is 6,855.25, at bar 3,287. HD-8 is therefore not present in S9, but nothing in the writer's rule would have found it if it were.

### 2.2 Planted controls (run)

Both controls are one-line changes to scratch copies (Appendix A).

| control | change | full run vs baseline full run | skip 1,000 | skip 250 | outcome |
|---|---|---|---|---|---|
| PC-1 | line 4413 re-entry `f_tau() % REENTRY_TAU == 0` → `bar_index % 7 == 0` | differs on 4 of 3,400 bars | 63 bars, `bars_to_converge` 2,289; **unexplained episodes [918-919] and [931]**. At 918-919 the full target is a post-start BSL (later c910) and the later target a PD SSL (later c453) | 29 bars, `bars_to_converge` **1,674**; **unexplained [185-187] and [1,668-1,673]** | the narrow rule and TPA FAIL it (correct). It passes the episode reading (longest new episode 6 bars) and would pass an unbounded knock-on clause |
| PC-5 | the same with `bar_index % 5` | **identical on all 3,400 bars** | **identical to the baseline T5 result** | not run | invisible (HD-1) |

PC-1 is the cheapest demonstration that the reading matters. A real cadence defect that changes only 4 bars of the full run is caught by a typed rule. The same defect slips through the episode reading and the broad rule.

### 2.3 The four proposed safeguards

1. **Attribute only when the full-run target or a named pool member is pre-start.**
   - **Necessary, not sufficient.**
   - "Full-run target pre-start" alone excuses HD-3, HD-5 and HD-8.
   - "A named pool member" without an exported event linking that member to the disagreement excuses HD-4 and HD-7.
   - It also misses M2 and M5, which are designed and need their own types.
2. **A planted-defect positive control that must stay unattributed.**
   - **Adopt**, as a set rather than one control:
     - PC-1, cadence (k not dividing the skip);
     - PC-3, the first-bar phantom;
     - PC-HD5, the cumulative unit;
     - PC-HD7, oldest-first eviction;
     - PC-HD8, a sticky level: skip the sweep transition for levels with `confBar < 50`.
   - Add one negative control (the unmodified script, which must PASS) and PC-5 with the odd skip (it must FAIL there).
   - The controls run before S9 is re-read under the new rule, and their results go in the DEV entry.
3. **A cap on attributed episode length.**
   - **Reject.** No mechanism bounds M1 episodes: they last as long as price stays near an old level. The observed lengths are 10 bars here and 15 in v2 (OT §4.4c). Any cap is therefore a number tuned to the data seen.
   - Use DEV-49's existing cap instead: attributed bars still count against the ≥ 98% tail rule. By my count on 3,400 bars, the ES 5m tail (the last 1,000 full-run bars) agrees on 995 of 1,000 bars at skip 1,000 and 1,000 of 1,000 at skip 250.
4. **Disagreements end when the pre-start level leaves the pool.**
   - **Adopt.** It is implied per bar by A1's membership condition, plus the 2-bar release.
   - The gate should also print the bar b0 after which the full pool holds no pre-start object: later bar 94 at skip 250, and 2,302 at skip 1,000.
   - After b0, type A1 is impossible by construction.

### 2.4 Typed provenance attribution (TPA)

For each later bar where "DOL Price" or "Swept DOL Price" differ (identity, 1e-9), the gate reads exported provenance from both runs. The provenance comes from a probe appended at test time, never from shipped plots. The gate then assigns at most one type; a bar with no type is unknown, and unknown means FAIL.

| type | condition (all must hold) | evidence exported |
|---|---|---|
| **A1** pre-start object (M1) | (i) the full target's `confBar` < s; (ii) the full target's key is not in the later pool at that bar; (iii) the later target is na, or its key is in the full pool with the same state; (iv) raw-OHLC check: the level's price is printed in its formation window and there is no strict trade-through between `confBar` + 1 and the bar | the target key, kind, source, `formT` and `confBar` in both runs; pool keys at that bar; a verifier that reads the CSV, not the engine |
| **A2** straddled formation window (M5) | the object's formation window starts before the start time and ends after it; the later run lacks it, or holds a partial version with the same source and window identity; (ii) and (iii) as in A1 | the formation window start and end; source and window id |
| **A3** challenger release (S) | the bar falls within c_sel = 2 bars after an A1, A2, A4 or A5 episode; both targets are in both pools | the committed id and challenger count in both runs |
| **A4** fallback ejection (M2), if admitted (§2.5) | the target in one run is an object the other run ejected terminally while its `atrE` was in the R-53 fallback; at the ejection bar the ratio is > 15 in that run and ≤ 15 in the other | the ejection event with bar, key, |P − C| and `atrE` from both runs |
| **A5** slow-unit residue (M3) | the ejection or re-entry bar of the disagreeing object differs between the runs; at that bar the two ratios lie on opposite sides of 15 (or 10); the `atrE` difference satisfies the ATR200 seed law (α = 0.995) | as A4, plus `atrE` from both runs |
| **A6** named-member side effect (M4) | an exported merge, trim or eviction event links the disagreeing object to a named pre-start object, and the event obeys its rule (merge within 0.10·A; eviction of the farthest by exported distance) | the event with both keys and the distances |
| **W** warm-up | later bar < 13 and the later ATR14 is na (exported) | ATR14 from both runs |

The verdict per plot has three parts:
- `bars_to_converge` is computed over **unattributed** disagreements only and must be ≤ 2·H;
- the tail rule (≥ 98% over the last 1,000 bars) counts **every** disagreement;
- every attributed episode is printed with its type and evidence row.

The pool-parity diagnostic is printed first (ARCH residual concern 3; S12 card: "report the pool difference first").

**What TPA gives on S9 ES 5m (by my classification):**
- skip 1,000: 60 bars A1 and 1 bar A3, so the unattributed `bars_to_converge` is 0 (PASS), provided the membership and OHLC checks hold;
- skip 250: 7 bars A1, 13 bars A2 and 3 bars M2. The result is PASS if A4 is admitted, and FAIL at 188 otherwise.

NQ 1h was not re-probed here; its gate already passes.

### 2.5 The design decision M2 forces

M2 follows the specification: R-53 chose ATR14 as the fallback unit and DOL §5.1 makes chart-zone ejection terminal. Together they let a 199-bar warm-up permanently remove post-start objects.

In this case ATR200 was 2.65 times ATR14, a quiet overnight session. A zone at 5.8 slow ATR therefore became a 15.4 "fast ATR" zone and was dropped.

The ruling has two honest options:
- **(i) Admit A4** with the evidence above, and tell users that a chart's first ≈ 200 bars can also drop a level a longer chart keeps (§4).
- **(ii) Change the design:** while `atrE` is in the R-53 fallback, park chart zones beyond 15·`atrE` instead of ejecting them, as HTF zones already are. This needs an ARCH R-entry, a DOL §5.1 change and a SUT-R mirror.

Option (ii) removes a start dependence instead of excusing it. Option (i) keeps S9 moving.

I recommend (i) for the S9 re-read, with (ii) logged as an open ARCH question to settle before S14. I do **not** recommend hiding M2 under A1 or under a "knock-on" label.

### 2.6 The skip blind spot and a lint

- Add a **report-only** third skip that is prime and shares no factor with 250, such as 1,009. A gating skip would be a plan change and needs its own DEV entry.
- Also add a TradingView-aligned start. On a 1-14 minute chart that is the first bar of a week (Pine docs, *Repainting · Starting points*), which is the realistic reload case.
- New lint **L-BIX**: in §13 (the engine), flag `bar_index %`, and `bar_index` compared with an integer literal. Strides must be keyed on τ (principle 6). The existing L-LBI covers only `last_bar_index` and `calc_bars_count`.

---

## 3. The four alternatives

### (a) An age or lookback cap

**What the documents say:**
- DOL §3.4: "Age cap: none by default (optional input in Advanced, off) · E6 B.6: no age 0-2,000 bars is reached differently from a random level at the same distance and hour".
- DOL §5.1: "Expiry: none (resource rules only)".
- EVIDENCE_LEDGER row 72: age and freshness EXCLUDE as a weight; "Expiry = resource rule".
- Row 56: pool budget and ejection are resource rules, "no age at which a level behaves differently".
- C-20 is resolved: "No stale penalty; expiry is a resource rule".

**What the evidence does and does not cover:**
- E6 B.6 tested age on a bar axis only up to 1,000-2,000 bars. On 5m its trading-day table stops at 5-9 days, with no ≥ 10 row (E6 Part D row 14: "E6 analysed levels up to 2,000 bars old").
- At its last disagreement, the S9 level 6,853.5 was 2,952 bars past its registry push: about 11 trading days (2026-01-21 15:55 to 2026-02-05 08:55 NY).
- On 5m the claim "no age effect" is therefore **extrapolated** beyond about 2,000 bars (≈ 7 trading days). Ledger row 72's wording "0 to ≥ 10 trading days" holds for 1h and 15m only.
- There is no evidence for a cap either: no robust age effect on any axis, and the 1h 5-9 day and 5m 1-day knife edges fail the hour control.

**Would it rescue strict 2·H?**
- Only if every chart-derived object expires within about 2·H − c_sel ≈ 118 bars. On 5m that is roughly 10 hours.
- That deletes Asia and London session levels before the NY session and, if applied to all levels, every prior-day and prior-week level.
- It does nothing for M2, M3 or M5.

**Verdict:** reject as a T5 fix. Keep the existing Advanced input (off). Document it as a reproducibility switch that makes two charts more alike at the cost of older levels, not as an evidence-based setting. Correct the DOL §3.4 and ledger row 72 wording to state the untested range (§4.3).

### (b) The episode reading

- DEV-3 fixed the strict reading "before any result is seen" because the alternative "prevents choosing it afterwards". BUILD_PLAN's milestone rule says "A change of reading is declared before the run … Target plots keep the strict rule".
- Adopting episodes now would be exactly the post hoc choice DEV-3 rules out.
- It is also uninformative. v2 DOL Price passes it at start 250 (154 bars in 34 episodes, longest 15; OT §4.4c) although "a second path-dependent component remains". PC-1 passes it too (§2.2).

**Verdict:** reject as a gate. Keep reporting episode statistics, as DEV-3 already requires.

### (c) A history-length rule (measure from the first bar where both pools agree)

- **As a gate it is vacuous.** The pools need not agree in finite time. At skip 1,000 the full run holds pre-start objects until later bar 2,302, and with no expiry a level like 6,853.5 can survive indefinitely. The rule then compares 98 bars, or none.
- It also exempts exactly the defects that act on the pool (PC-1 changes re-entry, so the pools never agree; HD-7).
- **As a diagnostic it is what the documents already ask for:**
  - ARCH residual concern 3: "Start-point parity is not guaranteed by construction … P6-S1 must compare pools first";
  - S12 card: "If the pools differ between the two runs, report the pool difference first";
  - principle 2: "agree, once their liquidity pools agree".

**Verdict:** adopt post-start pool and registry parity, and the pre-start-clear bar b0, as **reported diagnostics** printed before the target verdict. Do not adopt them as the window that decides the verdict.

### (d) Declaring the T5 strict class N/A for targets

- T5 and P6-S1 are the only offline evidence for chart-reload stability. VP row 60 says "Chart reload … NOT RUN as a UI action; proxy RUN".
- Making targets N/A removes the only check that a pool defect changes what a user sees after a reload.
- DEV-49 already weighed this risk and kept targets strict ("Targets are not changed"). It disclosed that the ref_s10 surrogate converged only after 265 bars and that "Whether APEX's pool memory does the same is unknown until S14". Declaring N/A now, after the failure, reverses that decision on the strength of the result.

**Verdict:** only as an explicit, time-boxed fallback (until S14), if TPA tooling cannot be built in time. It must keep the pool diagnostic and the tail clause, and carry a DEV entry that says so.

---

## 4. User honesty on TradingView

### 4.1 Facts to rely on

- **Plan bar limits** (Pine docs, *Repainting · Dataset variations · Starting points*): Ultimate 40,000; Expert 25,000; Premium 20,000; Essential and Plus 10,000; other plans 5,000. These match APEX_DATA_LIMITATIONS §6.
- **Start alignment:**
  - 1-14 minute charts align to the beginning of a week;
  - 15-29 minute charts to the beginning of a month;
  - 30-1,439 minute charts to the beginning of a year;
  - daily and above to the first available bar.
- The docs add: "As time goes by, these factors cause your chart's history to start at different points in time." The history of one 5m chart therefore moves forward by about a week at a time, and two users on different plans see different starts.
- **APEX:**
  - It keeps untraded levels with no age limit (DOL §3.4, §5.1).
  - It knows chart-derived levels only from loaded bars. HTF and prior-period levels come through `request.security` and have deeper history.
  - The anchor scan checks at most 300 chart bars, and "older bars are assumed untraded" (DOL §3, R-11). For a higher-timeframe level formed before the first loaded bar, trades before that bar are therefore not checked. This follows from the stated rule; *it was not probed here*.
  - In its first ≈ 200 bars a chart can drop a zone that a longer chart keeps (M2).
- **Offline proxy:** on ES 5m under PineTS, an NY PM session low formed about 11 trading days earlier was the target on the long history. It was unknown on a run whose history starts 4.5 days after the level formed. This is a PineTS replay, not TradingView (VP row 60).

### 4.2 In the indicator

| where | text (example) | tag | note |
|---|---|---|---|
| target tooltip | "formed Wed 21 Jan 13:45 NY [L1] · age 2,978 bars [L2]" | L1 time, L2 arithmetic | the age is a bar difference on the loaded chart, so it is the same in any two runs that both hold the level |
| target tooltip, only when `formT` < the first loaded bar | "Formed before this chart's first bar (Tue 20 Jan 10:55 NY): trades before that bar are not checked [L1]" | L1 | covers the HTF and prior-period case |
| Detailed panel or info line, once | "History starts Tue 20 Jan 10:55 NY [L1]. Levels that formed before it are not known; a chart with more history can show an older untraded level as the target [L1]." | L1 | no "%", no L5 words, no claim that older levels are stronger or weaker |
| alert text | "DOL SSL 6,853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2]" | L1/L2 | ATR to 1 decimal (R-51) |
| data window (optional, if the plot budget allows) | "DOL age (bars) [L2]" | L2 | display only |

**Containment.**
- `var int firstBarTime = time` is the one sanctioned start-dependent value. It is a first-bar phantom by construction (HD-3).
- It may be read only by the display or tooltip section. It must never be read in §13 or used as a `plot()` argument.
- Add it to the L-LBI or L-BIX lint as a named exception with that restriction, and list it in ARCH §20.2.

### 4.3 In the documents

- **USER_GUIDE (Limitations), and a new APEX_DATA_LIMITATIONS §6.1 "Where history starts, and what that does to the target".** Suggested text:
  > TradingView loads at most 5,000 / 10,000 / 20,000 / 25,000 / 40,000 bars, depending on the plan, and aligns the first bar (1-14 min: start of a week; 15-29 min: start of a month; 30-1,439 min: start of a year; daily and above: first available). APEX knows only the levels it saw form on the loaded chart, plus prior-period and higher-timeframe levels. A level stays a target until it is traded, however old it is. Two charts of the same symbol and timeframe with different history (another plan, or the same chart after its start moved) can therefore show a different target. The shorter chart does not know the older level. Shortly after the first bar, a prior-period level can be shown as untraded although it traded before that bar, and in its first ≈ 200 bars a chart can drop a far zone that a longer chart keeps. The target tooltip shows when the level formed and when this chart's history starts; compare targets only between charts with the same start.
- **DOL §3.4 evidence cell:** "E6 B.6: no age 0-2,000 bars is reached differently … ; older levels (5m: beyond ≈ 7 trading days) were not tested. There is no evidence for a cap, and a cap would remove prior-day, week and session levels."
- **EVIDENCE_LEDGER row 72:** "0 to ≥ 10 trading days (1h, 15m); 5m to 5-9 days".
- **ARCH:** add "target start-point dependence (M1, M2, M5)" to the known-limitations list. Add to the VP §6.3 user checklist: "note the first-bar time in the tooltip; reload; a target formed before the first bar may change".

### 4.4 What not to say

- Do not say "all liquidity", "complete pool" or that the target "will be the same after a reload".
- Do not call older levels "stale" or "fresh" (C-20: no stale penalty).
- Do not attach any "%" to an age or a distance.
- Do not use any L5 words ("institutional", "stop hunt" and the like) in the disclosure.

---

## 5. D2: the Dist ATR seed residue

### 5.1 The law

ATR14 is an RMA: A_t = (13·A_{t−1} + TR_t)/14.
- Both runs use the same TR from later bar 1 onward. At later bar 0 the later run's TR is high − low, because it has no previous close.
- The later run seeds A with the mean of its first 14 TRs at later bar 13.
- Let e_k = A_later,k − A_full,k. From later bar 14 on, e_k = (13/14)·e_{k−1} **exactly**, so |e_k| = |δ0|·(13/14)^(k−13).

With the same target (same |P − C|), D = |P − C|/A. The relative difference is |D_l − D_f|/D_f = |e_k|/A_l ≈ ρ0·(13/14)^(k−13), where ρ0 = |δ0|/A_f.

For a general RMA of length L, the gap falls below τ at n_τ = (L − 1) + ln(ρ0/τ) / (−ln(1 − 1/L)), with −ln(13/14) = 0.07411.

### 5.2 Measured

- With ρ0 constant, the closed form gives 269 and 264 bars on NQ 1h, against 282 and 273 measured. The difference comes from A_f drifting.
- The seed law holds:
  - in my own RMA, to a deviation of 3.5e-16 relative;
  - on the probe's ATR14 plots, to 8.7e-11;
  - with A recovered from the plots as |P − C|/D (204 and 134 bar pairs where the targets agree), to at most 9.6e-10, with none above 1e-9.

### 5.3 Is 1e-9 relative right?

- **For identity, yes.** Equal inputs through the same arithmetic agree to about 1e-15. The 1e-9 bound leaves room for summation order and serialisation and still catches any real defect.
- **For a ratio over a seeded RMA inside the seed period, no tolerance is right.**
  - At 2·H the residue is ρ0·(13/14)^(2H−13): 3.6e-4·ρ0 at H = 60, 0.135·ρ0 at H = 20, and 4.9e-8·ρ0 at H = 120.
  - ρ0 is not bounded in advance (measured 0.015-0.32).
  - A tolerance loose enough for H = 20 (≈ 0.05) is meaningless.
  - One tuned to H = 60 (≈ 1e-3) would also accept a 0.1-0.2% multiplier defect.
- A display tolerance (half a unit at 2 decimals, so 0.005 ATR with D ≤ 6.6, i.e. ρ ≤ 7.6e-4) is reached by later bar 110 for ρ0 = 1. It is meaningful to users but blind to small defects.

### 5.4 Recommendation: a seed-law class (replacing "reported")

For an output Y = N/A_L that is linear in 1/A_L (distances in ATR):
1. **Warm-up:** before later bar L − 1, the later Y is na.
2. **Seed law:** from later bar L on, |e_k − α·e_{k−1}| ≤ ε·A_f,k with α = (L − 1)/L, where e_k = A_l − A_f.
   - ε = 1e-9 if A is exported by the probe.
   - ε = 1e-8 if A is recovered as N/Y from the plots and the CSV. The measured maximum was 9.6e-10, which leaves a 10× margin.
3. **Numerator identity:** on bars where the targets agree, |Y_l·A_l − Y_f·A_f| ≤ 1e-9·max(1, N).
4. **Strict after the seed:** from the computed bar n* where |e_k| ≤ 1e-9·A_f (printed), Y is strict identity at 1e-9.
5. **With the target:** where the targets differ, Y takes the target bar's TPA type and is never excused separately.

The class has no slack. Any start-dependent defect in Y other than the RMA seed fails check 2 or 3.

**Generalisation:**

| unit | α | n(1e-9), ρ0 = 1 | n(1e-3), ρ0 = 1 |
|---|---|---|---|
| ATR14 | 13/14 | 293 | 106 |
| ATR100 | 0.99 | 2,161 | 786 |
| ATR200 | 0.995 | 4,333 | 1,577 |

The class applies only to outputs linear in 1/A. The Draw Score is a rank over a ring and is non-linear in `atrE`, so its R-24/R-61 rule ("compare DS from bar 1,349") stays.

---

## 6. Draft ruling text and the DEV entry

**Rule (for the S9+ milestone gate and P6-S1, target plots):**

> "DOL Price" and "Swept DOL Price" keep strict identity at 1e-9 and the ≥ 98% tail rule over the last 1,000 bars, counting every disagreement. The 2·H convergence rule applies to disagreements not attributed by typed provenance.
>
> A disagreeing bar is attributed only as one of:
> - A1, a pre-start object: membership both ways, and a raw-OHLC untraded check;
> - A2, a straddled formation window;
> - A3, a release of the 2-bar challenger within 2 bars after an attributed episode;
> - A4, a terminal ejection during the R-53 fallback (if the ruling admits it);
> - A5, a slow-unit seed residue at the ejection or re-entry threshold;
> - A6, a merge, trim or eviction event named and checked against its rule;
> - W, the later-run warm-up (ATR14 na).
>
> Each attribution is proved by per-bar evidence that a probe appended at test time exports from both runs. Any other disagreement is unknown and fails.
>
> Before the rule is applied to APEX, the planted positive controls (PC-1 cadence, PC-3 first-bar phantom, PC-HD5 cumulative unit, PC-HD7 oldest-first eviction, PC-HD8 sticky level) must FAIL and the unmodified copy must PASS on NQ 1h and ES 5m.
>
> The gate prints post-start pool and registry parity and the pre-start-clear bar b0 first. A prime report-only skip (1,009) and lint L-BIX are added.
>
> "DOL Dist ATR [L2]" moves from "reported" to the seed-law class (§5.4).

**DEV entry (appended after DEV-49 as DEV-50):** title "P6-S1 and the milestone gate: typed provenance attribution for target plots; seed-law class for ATR-normalised distances (§3.4 as amended by DEV-3 and DEV-49)". It must state:
- **Results seen: yes.** It must name:
  - the S9 ES 5m failure (188 and 2,289; Swept 2,290);
  - that NQ 1h passes;
  - that this analysis classified the disagreements before the rule was written;
  - that DEV-49 had disclosed the ref_s10 265-bar surrogate and ARCH residual concern 3 and kept targets strict.
- That the controls were run before the re-read, with their results.
- That BUILD_PLAN's milestone sentence "Target plots keep the strict rule" changes with it.

---

## 7. Limits of this analysis

- **Coverage:**
  - PineTS 0.13.1 semantics, not TradingView. No reload, plan or week-aligned start was run in the platform (VP row 60).
  - ES 5m only, first 3,400 bars, skips 250 and 1,000. NQ 1h target provenance was not probed (its ATR seed rows were).
- **Not verified:**
  - M3 and M4 rest on pool-membership inspection, not exported event ratios.
  - The pre-start anchor-scan consequence (§4.1) follows from the stated rule and was not probed.
  - The A1 counts assume the membership and OHLC checks pass. Only 6,853.5 was checked against OHLC, by the reviewer.
- **Not computed:** the controls PC-3, PC-HD5, PC-HD7 and PC-HD8 are proposed, not run. Only PC-1 and PC-5 ran.
- **No new statistics:** no hit-rate or age statistic was computed. §3(a) argues only from E6 B.6, ledger rows 56 and 72, and C-20.

---

## Appendix A · Reproduction (scratch, not tracked)

Directory: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/t5_analystB/`.

| file | what it is |
|---|---|
| `S9_copy.pine` | byte copy of `APEX_ULTIMATE.pine` (sha256 `302e40e4…`) |
| `PC1_mod7.pine` | line 4413 → `if lqReg.size() > 0 and (bar_index % 7 == 0 or regNew)  // PLANTED PC-1 (scratch only)` |
| `PC5_mod5.pine` | the same with `bar_index % 5` |
| `probe_pool.pine` | appended probe: target kind, source, `formT`, `confBar`, key; pool and registry post-start count and hash and pre-start count (input "probe s"); ATR14 |
| `probe_members.pine` / `probe_key.pine` | sorted post-start pool members (45 slots) / trace of one key |
| `classify.py`, `classify_pc.py`, `members.py`, `members1000.py`, `eject151.py`, `fvg319.py` | classification, controls, pool-member differences, the M2 ejection check |
| `seed_residue.py`, `seed_law.py` | RMA seed residues and the seed-law check |

Command pattern, run from `apex/validation/pine`:

```
node run_pinets.mjs --script $D/S9_copy.pine --data ../data/ES_5m.csv.gz --tf 5 --symbol ES --bars 3400 \
  [--skip K] --append $D/probe_pool.pine --inputs '{"probe s": S}' --out $D/<tag>.json
python -I classify.py $D ; python -I classify_pc.py $D
```

Full runs use `"probe s"` equal to the skip; later runs use 0.
