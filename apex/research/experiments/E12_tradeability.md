# E12_tradeability: when is a move worth trading? (R4a execution / transaction costs)

Status: **COMPLETE** (executed 2026-11-29 on resume).
- The pre-registration (section A) was written 2026-11-27 09:57 UTC and is reproduced below unchanged. Its SHA-256 was stored on resume, before any E12 computation (`apex/validation/python/experiments/E12_tradeability/results/prereg.sha256`, which explains the timing).
- Addendum A10 was written and hashed 2026-11-29 07:43 UTC, after the Part 3 result and before the confirmation run.
- Results are in B, deliverables (formula, thresholds, cost inputs, incomplete rules, gap and event design) in C, deviations in D, sources in E, reproduction in F, and NOT RUN items in G.
- **R10 red-team verification 2026-12-03: CONFIRMED WITH CORRECTIONS.** Every result file was reproduced byte for byte and the core engine independently; the corrections (wording of the gap and event rates, the event-slippage claim, B2 prose slips, the M22 sketch, a missing reproduction step) are marked **[R10 …]** inline and listed in the final section.
- **R10 second pass 2026-12-04: CONFIRMED WITH CORRECTIONS.** A fresh full re-run, a new independent re-implementation on other cells, a prefix (look-ahead) test of every decision-time feature and an independent Part 4 check all reproduce E12. Four defects in the M22 sketch were fixed, and three text slips and one look-ahead in a descriptive A10 column were corrected. The final section "Red-team verification (R10)" was still not written at the end of this pass.
- **R10 third pass 2026-12-04 (evening): CONFIRMED WITH CORRECTIONS.** Re-ran the pipeline (byte-identical) and the earlier R10 scripts (identical output), wrote a new independent re-implementation on three more P3 cells and four CMR cells (identical point estimates), and fixed a fifth Pine defect (the last bar before the 17:00 ET halt was not flagged). It wrote the final section "Red-team verification (R10)", which covers all three passes.

Spec coverage: section 16 (risk and execution intelligence), 13.1 (normalisation), 15 (outcomes), 20 (costs, OOS, CIs), 21 (gaps, thin sessions, roll gaps, DST) and 25 ("when there is no good trade").

**Bottom line:**
- The pre-registered tradeability metric TQ (reward capped by the typical move, over stop plus cost) **failed out of sample and ranks outcomes backwards**: 0 of 25 random-entry cells support H3a, and 14 of 25 are significant the other way.
- It is replaced by the **cost-to-risk gate CRR = c/S**. Its expected effect is the arithmetic zero-edge drag −c/(S + c) per trade, which realised net R tracks in large samples.
- The pre-registered confirmation on new 2026 data pointed the same way in every evaluable cell but missed its own decision rule on power (1 of 3 NQ cells).
- Costs are first-order on 1m charts (13-29% of the typical 12-bar move on index futures, 80% for BTC with taker fees), modest on 5m-15m and small on 1h.
- Weekend gaps and FOMC/NFP windows are where structural stops fail most: gapped through on 13-16% of weekends (2025-26), and hit within 30 minutes on about two thirds of FOMC and NFP days, overshooting by a median of 1.3-1.6R.
  - **[R10 correction]** Both rates are per position (long and short counted separately). A long or a short 1h stop was gapped through on 24-30% of weekends in 2025-26, but on 1 of 101 NQ weekends in 2023-24, so the rate is regime-dependent. Per day, one side's 5m stop was hit within 30 minutes on 96% of FOMC and 89% of first-Friday days. The 1.3-1.6R is the extreme of the 1m breach bar beyond the stop, an **upper bound** on slippage: no breach bar opened beyond the stop, so the fill cannot be measured from 1m bars (lower bound 0).

---

## A. PRE-REGISTRATION (frozen)

### A0. Questions
1. For each instrument, timeframe and time of day, how large is the move that is available over H bars, compared with a realistic round-trip cost? Output: a cost-to-move ratio table.
2. How far away is a structural invalidation in ticks and ATR, and is a net reward-to-risk of 1 or more toward the nearest DOL target feasible?
3. Does a precisely defined TRADEABILITY metric flag poor outcomes out of sample?
4. How often do session-open gaps and scheduled events occur, how large are they, and what do they do to stops?

Prior expectation, stated before testing, from `trade_mgmt.final.md` 1.17-1.18 and `skeptic.final.md` 1.31:
- under a near-martingale, bracket geometry carries no gross edge (optional stopping), so E[R_gross] is about 0 for any stop/target mesh;
- costs are first-order on 1-5 minute charts and small on 1h;
- any out-of-sample power of a tradeability metric should therefore come mostly through the cost channel (cost / risk), not through reward/risk geometry.

### A1. Data (inspected for format only)
| ID | Series | Source file | Period | Use | Notes |
|---|---|---|---|---|---|
| NQL | NQ 1m, back-adjusted | `$SP/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` | 2022-12-26 → 2025-12-11 | NQ and MNQ at 1m/5m/15m/1h | ET, close-labelled, shifted −1 min to open time (as in E2). No roll jumps |
| C1M | CME 1m: NQ, ES, YM, RTY, GC, CL | `amt_data/cme/<SYM>/<SYM>_1min_*.csv` | 2026-01-20 → 2026-04-15 | 1m/5m/15m (and 1h for GC, CL) | UTC → ET. Unadjusted: roll guard (A6) |
| C1H | CME 1h: ES, YM, RTY, NQ, CL | `amt_data/cme/<SYM>/<SYM>_1h_*.csv` | 2025-03-21 → 2026-04-15 (CL from 2025-06-01) | 1h for ES/MES, YM, RTY; NQ cross-check | Roll guard as in E2 A6. CL has holes of up to 23 days: hole guard |
| BTC1H | BTC spot 1h | `classic_tools/btc_1h.csv` | 2016-01-01 → 2025-01-07 | BTC 1h | UTC, converted to ET for time-of-day buckets. No gaps |
| MBT1M | CME Micro Bitcoin 1m | `smt_data/cme/MBT/MBT_1min_*.csv` | 2026-02-22 → 2026-03-27 | BTC 1m/5m/15m (prices only) | Only about 5 weeks; LOW SAMPLE. Price grid $5 |

- MNQ and MES are priced on the same index as NQ and ES. They share the price series and differ only in cost (A3).
- **GC de-interleave.** The GC 1m file interleaves two contract months: isolated bars sit about 0.75% away and revert on the next bar. Rule: keep a bar only if |open/last kept close − 1| < 0.4%. If 30 consecutive bars are rejected, accept the new level (roll) and flag that bar as a guard bar. GC is then resampled from the cleaned 1m. The GC 1h file is not used. GC is labelled LOW QUALITY throughout.
- Resampling: left-labelled on the clock in ET. The session day is the ET date of (ts + 6 h) for futures (Globex opens at 18:00 ET), and the ET date for BTC.

### A2. Instruments × timeframes
- 9 instruments: NQ, MNQ, ES, MES, YM, RTY, GC, CL, BTC.
- 4 timeframes: 1m, 5m, 15m, 1h.
- Primary source per cell:
  - NQ/MNQ: NQL at every TF;
  - ES/MES, YM, RTY: C1M at 1m-15m and C1H at 1h;
  - GC, CL: C1M at every TF;
  - BTC: MBT1M at 1m-15m and BTC1H at 1h.
- Each table states the source and n.

### A3. Cost model (round trip, RT)
RT cost in ticks = spread_RT + 2 × slip_side + 2 × commission_side / tick_value. "Spread_RT" is one full bid-ask spread, paid once over a round trip of two marketable orders (relative to mid). Slippage is the extra shortfall beyond the touch on market or stop orders.

| Instrument | Tick | Tick value | Commission all-in per side (USD) | Spread RT (ticks) | Slip per side (ticks) | **BASE RT (ticks)** | BASE RT (price) |
|---|---|---|---|---|---|---|---|
| ES | 0.25 | $12.50 | 2.88 | 1.0 | 0.5 | **2.46** | 0.615 |
| MES | 0.25 | $1.25 | 0.91 | 1.0 | 0.5 | **3.46** | 0.864 |
| NQ | 0.25 | $5.00 | 2.88 | 1.5 | 0.5 | **3.65** | 0.913 |
| MNQ | 0.25 | $0.50 | 0.91 | 1.5 | 0.5 | **6.14** | 1.535 |
| YM | 1.0 | $5.00 | 2.88 | 1.0 | 0.5 | **3.15** | 3.15 |
| RTY | 0.10 | $5.00 | 2.88 | 1.25 | 0.5 | **3.40** | 0.340 |
| GC | 0.10 | $10.00 | 3.15 | 1.5 | 0.5 | **3.13** | 0.313 |
| CL | 0.01 | $10.00 | 3.00 | 1.0 | 0.5 | **2.60** | 0.026 |
| BTC | % model | n/a | 0.05% taker per side | 0.5 bp | 1 bp | **12.5 bp** | 0.125% of price |

Scenarios:
- **LOW**: limit entry and limit exit, commission only. This understates real cost: it ignores non-fills and adverse selection.
- **BASE**: as in the table.
- **STRESS**: spread × 2, slip 1.5 ticks per side (BTC: 3 bp per side).

Sources are in section E.

### A4. Part 1: available move vs cost
- ATR = Wilder ATR(14) of the chart TF.
- For each bar t (with t ≥ 100), with a forward window t+1..t+H:
  - AM = |C_{t+H} − C_t|;
  - MFE+ = max H_{t+1..t+H} − C_t and MFE− = C_t − min L_{t+1..t+H}. MFE_dir is the pooled sample of both, i.e. the favourable excursion of a randomly directed trade.
- H ∈ {3, 12, 60} bars; **H = 12 is primary**.
- **Valid window:** no bar inside the window follows a time gap of more than 4 h (weekend, holiday or data hole; the daily 1-hour halt is allowed), and no guard bar.
- Cost-to-move ratios:
  - **CMR_AM = c_RT / median(AM)**;
  - CMR_MFE = c_RT / median(MFE_dir);
  - both in the same units (ticks; bp for BTC).
- Time of day uses the ET hour of bar t's open. Sessions:
  - ASIA [18, 02);
  - LONDON [02, 08);
  - NY_AM [08, 12);
  - NY_PM [12, 16);
  - THIN [16, 18).

  Reported per hour (CSV) and per session (report).

### A5. Part 2: structural stops and R:R
- **Pivots:** p = 3 is primary, p = 5 secondary. Bar i is a swing high if H_i > max(H_{i−p..i−1}) and H_i ≥ max(H_{i+1..i+p}). It becomes usable at bar i+p. Swing lows mirror this.
- **Swing stop (long):** take the most recent confirmed swing low with price < C_t among the last 10 confirmed lows. Stop = SwL − buf.
  - Primary buf = max(2 ticks, 0.10·ATR). Secondary buf = 0.30·ATR (beyond the typical sweep depth, `orderflow_micro.final.md`).
  - Short mirrors with swing highs. With no qualifying swing, the stop is "none" and counted as INCOMPLETE.
- **Swept-level stop:** on E2 sweep-and-reclaim events (E2 A2 definition), stop = the extreme of the bars t−2..t of that session day that traded beyond PDL (or PDH) ± buf.
- **DOL target:** E2 A2 candidates: PDH and PWH, plus the 5 most recent confirmed swing highs (p = 3) not yet traded through. The target is the nearest one above C_t for longs; shorts mirror. If there is none, the target is "none" (INCOMPLETE).
- Measures:
  - S = |C_t − stop| and D = |target − C_t|, in ticks and ATR;
  - RR_gross = D/S;
  - **RR_net = (D − c)/(S + c)**;
  - CRR = c/S;
  - shares with RR_net ≥ 1, RR_net ≥ 2, CRR ≥ 0.10 and CRR ≥ 0.25.
- Taken over all eligible bars, both directions, and at E2-C1/C2 signal bars.

### A6. Data guards
- C1M/C1H index futures: guard bars are the reopen bars at the quarterly rolls:
  - 2025-06-08 22:00, 2025-09-01 00:00, 2025-12-14 23:00 and 2026-03-15 22:00 UTC (1h, from E2);
  - in 1m data, the first bar at or after those times.
- CL: a bar whose open gap exceeds 10 robust σ of 1m open-close returns, or which follows a hole longer than 50 h.
- GC: de-interleave guards (A1).
- Windows and trades that span a guard bar are dropped.
- In gap statistics (A8), guard bars are reported separately and never counted as market gaps.

### A7. Part 3: the TRADEABILITY metric and its out-of-sample test
**Definition**, at the close of bar t, for direction d:
- c = BASE RT cost (price units).
- EM_H(t) = ATR_t × m_h. Here m_h is the in-sample median of MFE_dir/ATR at ET hour h, for that dataset and H, frozen from the IS segment. In Pine it is a rolling per-hour median of completed windows only.
- Reward Rw = min(D, EM_H). With no target, Rw = EM_H and the trade is flagged INCOMPLETE (no target).
- Risk S = primary swing-stop distance.
- **TQ = (Rw − c) / (S + c)**.
- Components: **CMR = c / EM_H** (cost-to-move) and **CRR = c / S** (cost-to-risk).

**Signal proxies** (no E2 result is used; the definitions are copied from the E2 pre-registration):
- P0: random direction, seed 12, non-overlapping entries every H bars from the first eligible bar.
- P1: E2-C1 STRUCT_MOM, FAST mode, onsets.
- P2: E2-C2 SWEEP_RECLAIM, FAST mode, onsets.
- While a trade is open, further signals are ignored.

**Trade engine:**
- Entry at O_{t+1}. Stop and target prices are fixed at bar t.
- Skip (and count) the trade if O_{t+1} is already beyond the stop or the target.
- Bracket over bars t+1..t+H:
  - stop and target both inside one bar → the shortest-path rule (bullish bar O-L-H-C, otherwise O-H-L-C) is primary; stop-first is the sensitivity case;
  - a bar that opens beyond the stop fills at its open (gap risk);
  - time exit at C_{t+H}.
- With no target, there is only a stop and a time exit.
- Outcomes:
  - R_gross = d(exit − entry)/S_e;
  - **R_net = (d(exit − entry) − c)/(S_e + c)**;
  - PnL_net in ticks;

  where S_e = |entry − stop|.
- H = 12 is primary.

**Splits:** chronological, IS = the first 60% of bars and OOS = the last 40%, with an embargo of H bars.

**Bands:**
- Relative bands: tercile cut points of TQ from the IS trades of the same proxy and dataset.
- Absolute bands: TQ < 0.5 POOR, 0.5-1.0 MARGINAL, ≥ 1.0 OK.

**Datasets:**
- NQ and MNQ at 1m, 5m, 15m and 1h (NQL);
- ES, MES, YM and RTY at 1h (C1H);
- ES, MES, YM, RTY, CL and GC at 5m and 15m (C1M);
- BTC 1h.

**Hypotheses:**
- **H3a (primary).** OOS mean R_net(bottom TQ tercile) − mean R_net(top tercile) < 0, with the 95% block-bootstrap CI excluding 0 (trade level, blocks of 10 consecutive trades, 5,000 reps).
  - Evaluated per dataset × proxy cell, with ≥ 30 OOS trades in each tercile.
  - **Supported** if it holds in ≥ 60% of the evaluable P0 cells AND in ≥ 2 instruments other than NQ/MNQ.
  - BH at q = 0.10 across all evaluable cells (one-sided bootstrap p).
- **H3b (mechanism).** The same difference for R_gross. The expectation is that its CI includes 0. A significant gross difference is reported as a finding.
- **H3c.** OOS mean R_net in the POOR band < 0, with the CI excluding 0.
- **H3d (descriptive).** OOS Spearman ρ(TQ, R_net) vs ρ(−CRR, R_net) and ρ(−CMR, R_net), with bootstrap CIs.
- Cost sensitivity: H3a re-run at the LOW and STRESS costs (descriptive).

### A8. Part 4: gaps and events
**Gaps:**
- Daily reopen gap = O(first bar at or after 18:00 ET following the 17:00-18:00 halt) − C(last bar before the halt).
- Weekend gap = Sunday reopen vs Friday last close. Holiday breaks are reported separately.
- RTH gap = O(09:30 ET bar) − C(last bar before 16:00 ET of the previous session day). This matters for RTH-only charts.
- Size is reported in ticks, in units of the 1h ATR(14) at the pre-gap bar, and as a share of the daily ATR(14).
- Frequency of |gap| ≥ 1 tick, ≥ 0.25, ≥ 0.5 and ≥ 1 ATR1h.

**Effect on stops:**
- For hypothetical long and short positions held through the break with the primary swing stop at the pre-gap bar (1h chart; 5m sensitivity):
  - P(reopen beyond the stop);
  - given a gap-through, the excess loss beyond the stop in R = |O − stop|/S.
- Compared with all non-gap bars.

**Scheduled events:**
- FOMC statement days at 14:00 ET, 2023-2025: 24 dates from the Federal Reserve calendar (section E).
- The 08:30 ET release time on all weekdays (proxy for CPI, NFP, claims, retail sales), and "first Friday" 08:30 as an NFP proxy (labelled proxy).
- Data: NQL 1m (2022-12 → 2025-12) and C1M 1m (2026; no FOMC dates used for 2026).
- Metrics:
  - ratio of mean 1m true range in [release, release + 5 min) on event days vs the same clock window on other days;
  - for 08:30, vs 08:00-08:29 on the same day;
  - P(a primary 5m swing stop set at the bar before the release is hit within 30 min), event vs non-event days at the same clock time;
  - the excess beyond the stop on the breach bar, as an upper bound on stop slippage.

**Event-window input:** a design deliverable, informed by the measured ratios. It is not a pass/fail test.

### A9. What is NOT tested
- Real bid-ask spreads, queue position and fill probability: no quote data. Spread and slippage are documented assumptions with a sensitivity range.
- News events other than FOMC and the 08:30 proxy: there is no verified calendar offline.
- Execution delay: modelled only as entry at the next bar open.
- The 2026 FOMC dates (not verified).

---

## A10. PRE-REGISTRATION ADDENDUM (written 2026-11-29 after the Part 3 result on the Part 3 datasets, before any trade outcome on the confirmation data)

Why: H3a failed with the opposite sign. TQ = (Rw - c)/(S + c) rises as the stop distance S shrinks, while the zero-edge cost drag -c/(S + c) gets worse as S shrinks. The cost channel that A0 expected is carried by CRR = c/S, not by TQ. This addendum pre-registers a confirmation test of the cost-to-risk gate on data that Part 3 never used.

Confirmation data (no Part 2 or Part 3 outcome was computed on it; Part 1 used it only as a CMR cross-check):
- Primary: NQ C1M 1m, 5m and 15m (CME 1m file, 2026-01-20 -> 2026-04-15; resampled; roll guard A6 and in-out guard D1). This is a different period from NQL (2022-12 -> 2025-12). Instruments NQ (primary) and MNQ (reported).
- Secondary (same period as the Part 3 C1M 5m/15m cells, different TF, so not independent): ES, YM, RTY, CL and GC C1M 1m.

Procedure (unchanged from A7 unless stated):
- Proxy P0 (random direction, seed 12, a grid every H = 12 bars from the first eligible bar), over the whole sample. No IS/OOS split is needed because the bands are fixed in advance.
- Engine A7 with the primary intrabar rule; BASE costs; primary swing stop (p = 3, buf = max(2 ticks, 0.10 ATR)); DOL target as in A5.
- CRR = c/S, with S = |C_t - stop| at the decision bar. Fixed bands (doc 17 defaults): OK CRR < 0.05; MARGINAL 0.05-0.10; POOR >= 0.10.

Hypotheses:
- **H3e (primary).** mean R_net(POOR) - mean R_net(OK) < 0, with the moving-block bootstrap 95% CI (blocks of 10 consecutive trades, 5,000 reps) excluding 0, in a cell with >= 30 trades in each of the two bands. **Supported** if it holds in >= 2 of the 3 NQ cells (1m, 5m, 15m).
- **H3f (calibration of the zero-edge cost drag, descriptive).** Within each band, the mean of the residual u = R_net + c/(S_e + c) (= R_gross * S_e/(S_e + c)) has a CI that includes 0. "Calibrated" if this holds in every band of every evaluable NQ cell. Otherwise the size and sign of the residual are reported.
- For the record: TQ terciles (cut points from the first 60% of the trades) on the same data. The expected sign is the Part 3 sign.

---

## B. RESULTS

Code and outputs: `apex/validation/python/experiments/E12_tradeability/` (section F). Every number below was produced by those scripts on the data in A1. Tables are generated by `e12_tables.py` from the result files; none is hand-transcribed. Costs are the A3 BASE presets unless stated. "R" means risk units of the structural stop.

### B0. Verdicts at a glance

| Item | Pre-registered rule | Result | Verdict |
|---|---|---|---|
| Part 1 CMR table | descriptive | T1-T1d below | done |
| Part 2 stops and R:R | descriptive | T2-T2b below | done |
| **H3a** low TQ flags poor OOS outcomes | holds in ≥ 60% of evaluable P0 cells and in ≥ 2 non-NQ instruments | holds in **0 of 25** P0 cells. The difference has the **opposite sign** with the CI excluding 0 in **14 of 25**. P1: 1 of 23 holds (YM 1h; BH-adjusted p = 0.97). P2: 0 of 2 evaluable. BH q = 0.10: 0 of 50 cells | **NOT SUPPORTED (reversed)** |
| H3a sensitivities | LOW / STRESS cost, stop-first rule, complete-target trades only, repaired guard | 0 holds in each (13, 16, 14 and 14 of 25 and 5 of 12 reversed, respectively) | not supported |
| **H3b** the gross-R tercile gap is ≈ 0 | expectation: CI includes 0 | 17 of 25 include 0. All 8 exclusions are positive (bottom TQ better gross), all in samples of ≤ 2,200 OOS trades; the large NQ 1m/5m and BTC 1h cells are ≈ 0 | mostly as expected; a finding in 8 cells (B3.3) |
| **H3c** TQ-POOR band mean R_net < 0 | CI excludes 0 | 6 of 25 P0 cells. In 5 of those 6 cells the TQ-OK band is **worse** (e.g. NQ 1m POOR −0.063 vs OK −0.216) | formally 6 of 25; uninformative |
| **H3d** ρ(TQ, R_net) vs ρ(−CRR, R_net), ρ(−CMR, R_net) | descriptive | ρ(TQ, R_net) < 0 with CI excluding 0 in 23 of 25 P0 cells; ρ(−CRR, R_net) > 0 in 23 of 25; ρ(−CMR, R_net) > 0 in 3 of 25 (≈ 0 elsewhere) | CRR carries the cost channel; TQ inverts it |
| **H3e** (A10) CRR-POOR worse than CRR-OK, new NQ 2026 data | holds in ≥ 2 of 3 NQ cells | holds in **1 of 3** (NQ 1m: −0.108 [−0.189, −0.025]). NQ 5m: −0.168 [−0.520, 0.128]. NQ 15m: not evaluable (10 POOR trades). MNQ 1m and 5m hold; all 6 secondary 1m cells hold | **NOT SUPPORTED** by the decision rule; direction consistent in every evaluable cell |
| H3f (A10) zero-edge drag calibrated | residual CI includes 0 in every band | NQ 1m yes; NQ 5m no (OK-band residual −0.067 [−0.120, −0.017]) | partly calibrated |
| Part 4 gaps, events | descriptive | T4-T4e below | done |

**In plain words.**
1. **Costs against moves.** On 1-minute charts the BASE round trip uses up 13-29% of the typical 12-bar favourable excursion on the index and energy futures (NQ 13%, MNQ 22%, ES 21%, MES 29%, CL 22%). For BTC with taker fees (MBT 1m) it is 80%. On 5m it is 3-13%, on 15m 1.5-7%, and on 1h ≤ 4% (BTC 12%). Asian and thin hours cost 2.4-3.6× more per unit of movement than the New York morning.
2. **Structural stops sit about 1.7-2.3 ATR away** (median, every instrument and timeframe). The nearest DOL target is about 1.6-2.4 ATR away. The median net R:R toward it is 0.6-1.0 on futures (BTC 1m 0.25), and it reaches ≥ 1 on only 36-51% of futures bars. Cost-to-risk at that stop is ≥ 0.10 on 51-80% of 1m E-mini bars, 22-49% of 5m, 10-27% of 15m and 2-14% of 1h.
3. **The pre-registered TQ metric failed and ranks outcomes backwards.** TQ = (min(D, EM) − c)/(S + c) is dominated by 1/S: Spearman ρ(TQ, CRR) = +0.56 to +0.82. A tight stop raises TQ but also raises the cost paid per unit of risk.
4. **What tracks realised net R is the zero-edge cost drag −c/(S + c).** In NQ 1m OOS quintiles of CRR, realised R_net is −0.030, −0.060, −0.079, −0.133 and −0.266. The drag predicts −0.021, −0.045, −0.075, −0.125 and −0.278. On fresh 2026 data the CRR-POOR band was worse than the CRR-OK band in every evaluable cell. The pre-registered "2 of 3 NQ cells" rule was missed because NQ 15m had too few POOR trades and the NQ 5m CI crosses 0.
   - Conclusion: use CRR as a **permission gate and reason code**, never as a quality score. Show R:R only as information.
5. **Gaps and events.** A position held over a weekend with a structural 1h stop opened beyond the stop 13-16% of the time on E-minis in 2025-26 (NQ 2023-25: 3.7%), with a median overshoot of 0.9-1.6R. Over the daily halt the rate is 0-1.6%; on ordinary bars it is ≈ 0.
   - On FOMC and first-Friday (NFP-proxy) mornings, the first 5 minutes of 1m range are 3.7× and 2.7× other days.
   - A 5m structural stop is hit within 30 minutes on 69% and 68% of those days (controls 28% and 45%), with a median overshoot on the breach bar of 1.3-1.6R.
   - **[R10 correction]** "of those days" and "of weekends" above are per position. The overshoot is the breach bar's extreme, an upper bound on slippage, not a fill (R10.5).

### B1. Part 1: available move vs round-trip cost (A4)

**T1. Cost-to-move ratio, H = 12 bars, BASE cost.** Units: ticks (futures) or bp (BTC). MFE_dir = favourable excursion of a randomly directed trade. CIs: session-day cluster bootstrap (200 reps) of the median. Medians of integer-tick quantities are discrete, so some CIs touch the point estimate.

| Instr | TF | Data | n windows | unit | ATR14 med | MFE_dir med | cost RT | cost/ATR med | **CMR_MFE** [95% CI] | CMR_AM [95% CI] | P(MFE_dir < c) | P(ATR < c) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ | 1m | NQL 2022-12..2025-12 | 1,046,279 | tick | 20.0 | 28.0 | 3.65 | 0.183 | **0.130** [0.126, 0.135] | 0.135 [0.130, 0.140] | 0.086 | 0.001 |
| NQ | 5m | NQL 2022-12..2025-12 | 207,456 | tick | 48.5 | 66.0 | 3.65 | 0.075 | **0.055** [0.054, 0.056] | 0.057 [0.055, 0.059] | 0.037 | 0.000 |
| NQ | 15m | NQL 2022-12..2025-12 | 67,624 | tick | 90.6 | 122.0 | 3.65 | 0.040 | **0.030** [0.029, 0.031] | 0.031 [0.030, 0.032] | 0.022 | 0.000 |
| NQ | 1h | NQL 2022-12..2025-12 | 15,218 | tick | 194.0 | 308.0 | 3.65 | 0.019 | **0.012** [0.011, 0.012] | 0.012 [0.011, 0.013] | 0.010 | 0.000 |
| MNQ | 1m | NQL 2022-12..2025-12 | 1,046,279 | tick | 20.0 | 28.0 | 6.14 | 0.307 | **0.219** [0.212, 0.227] | 0.227 [0.219, 0.236] | 0.147 | 0.032 |
| MNQ | 5m | NQL 2022-12..2025-12 | 207,456 | tick | 48.5 | 66.0 | 6.14 | 0.127 | **0.093** [0.090, 0.096] | 0.096 [0.094, 0.099] | 0.063 | 0.000 |
| MNQ | 15m | NQL 2022-12..2025-12 | 67,624 | tick | 90.6 | 122.0 | 6.14 | 0.068 | **0.050** [0.049, 0.052] | 0.052 [0.050, 0.053] | 0.036 | 0.000 |
| MNQ | 1h | NQL 2022-12..2025-12 | 15,218 | tick | 194.0 | 308.0 | 6.14 | 0.032 | **0.020** [0.019, 0.020] | 0.020 [0.019, 0.021] | 0.015 | 0.000 |
| ES | 1m | CME 1m 2026-01..04 | 83,656 | tick | 8.4 | 12.0 | 2.46 | 0.293 | **0.205** [0.189, 0.224] | 0.224 [0.205, 0.224] | 0.135 | 0.017 |
| ES | 5m | CME 1m 2026-01..04 | 16,518 | tick | 20.0 | 27.0 | 2.46 | 0.123 | **0.091** [0.085, 0.098] | 0.091 [0.085, 0.103] | 0.058 | 0.000 |
| ES | 15m | CME 1m 2026-01..04 | 5,328 | tick | 37.6 | 50.0 | 2.46 | 0.065 | **0.049** [0.045, 0.055] | 0.049 [0.044, 0.056] | 0.032 | 0.000 |
| ES | 1h | CME 1h 2025-03..2026-04 | 5,396 | tick | 57.6 | 85.0 | 2.46 | 0.043 | **0.029** [0.027, 0.031] | 0.029 [0.026, 0.032] | 0.018 | 0.000 |
| MES | 1m | CME 1m 2026-01..04 | 83,656 | tick | 8.4 | 12.0 | 3.46 | 0.411 | **0.288** [0.266, 0.314] | 0.314 [0.266, 0.346] | 0.182 | 0.079 |
| MES | 5m | CME 1m 2026-01..04 | 16,518 | tick | 20.0 | 27.0 | 3.46 | 0.173 | **0.128** [0.119, 0.144] | 0.128 [0.119, 0.144] | 0.078 | 0.000 |
| MES | 15m | CME 1m 2026-01..04 | 5,328 | tick | 37.6 | 50.0 | 3.46 | 0.092 | **0.069** [0.063, 0.077] | 0.069 [0.062, 0.077] | 0.044 | 0.000 |
| MES | 1h | CME 1h 2025-03..2026-04 | 5,396 | tick | 57.6 | 85.0 | 3.46 | 0.060 | **0.041** [0.038, 0.043] | 0.041 [0.037, 0.044] | 0.025 | 0.000 |
| YM | 1m | CME 1m 2026-01..04 | 83,102 | tick | 12.3 | 18.0 | 3.15 | 0.256 | **0.175** [0.158, 0.186] | 0.175 [0.158, 0.185] | 0.140 | 0.025 |
| YM | 5m | CME 1m 2026-01..04 | 16,516 | tick | 31.5 | 43.0 | 3.15 | 0.100 | **0.073** [0.067, 0.081] | 0.073 [0.066, 0.081] | 0.062 | 0.000 |
| YM | 15m | CME 1m 2026-01..04 | 5,327 | tick | 61.7 | 82.0 | 3.15 | 0.051 | **0.038** [0.034, 0.043] | 0.038 [0.034, 0.043] | 0.037 | 0.000 |
| YM | 1h | CME 1h 2025-03..2026-04 | 5,396 | tick | 98.5 | 155.0 | 3.15 | 0.032 | **0.020** [0.019, 0.022] | 0.020 [0.019, 0.022] | 0.018 | 0.000 |
| RTY | 1m | CME 1m 2026-01..04 | 82,520 | tick | 10.5 | 16.0 | 3.40 | 0.323 | **0.213** [0.189, 0.227] | 0.213 [0.189, 0.227] | 0.156 | 0.056 |
| RTY | 5m | CME 1m 2026-01..04 | 16,506 | tick | 27.0 | 37.0 | 3.40 | 0.126 | **0.092** [0.085, 0.100] | 0.095 [0.085, 0.106] | 0.070 | 0.000 |
| RTY | 15m | CME 1m 2026-01..04 | 5,324 | tick | 52.8 | 70.0 | 3.40 | 0.064 | **0.049** [0.044, 0.055] | 0.049 [0.045, 0.056] | 0.041 | 0.000 |
| RTY | 1h | CME 1h 2025-03..2026-04 | 5,396 | tick | 78.6 | 124.0 | 3.40 | 0.043 | **0.027** [0.026, 0.029] | 0.028 [0.026, 0.030] | 0.022 | 0.000 |
| GC | 1m | CME 1m 2026-01..04 | 66,400 | tick | 33.4 | 52.0 | 3.13 | 0.094 | **0.060** [0.054, 0.068] | 0.063 [0.055, 0.070] | 0.064 | 0.000 |
| GC | 5m | CME 1m 2026-01..04 | 13,358 | tick | 80.9 | 122.0 | 3.13 | 0.039 | **0.026** [0.023, 0.028] | 0.028 [0.025, 0.031] | 0.029 | 0.000 |
| GC | 15m | CME 1m 2026-01..04 | 4,332 | tick | 145.9 | 213.0 | 3.13 | 0.021 | **0.015** [0.013, 0.016] | 0.016 [0.014, 0.017] | 0.017 | 0.000 |
| GC | 1h | CME 1m 2026-01..04 | 925 | tick | 313.3 | 433.0 | 3.13 | 0.010 | **0.007** [0.006, 0.008] | 0.008 [0.006, 0.010] | 0.011 | 0.000 |
| CL | 1m | CME 1m 2026-01..04 | 81,557 | tick | 8.9 | 12.0 | 2.60 | 0.291 | **0.217** [0.173, 0.260] | 0.217 [0.185, 0.260] | 0.155 | 0.108 |
| CL | 5m | CME 1m 2026-01..04 | 16,333 | tick | 22.7 | 28.0 | 2.60 | 0.114 | **0.093** [0.074, 0.113] | 0.096 [0.076, 0.118] | 0.069 | 0.000 |
| CL | 15m | CME 1m 2026-01..04 | 5,260 | tick | 45.2 | 51.0 | 2.60 | 0.057 | **0.051** [0.041, 0.062] | 0.051 [0.041, 0.062] | 0.039 | 0.000 |
| CL | 1h | CME 1m 2026-01..04 | 1,118 | tick | 105.4 | 120.0 | 2.60 | 0.025 | **0.022** [0.016, 0.028] | 0.023 [0.018, 0.028] | 0.017 | 0.000 |
| BTC | 1m | MBT 1m 2026-02..03 | 30,738 | bp | 9.2 | 15.7 | 12.50 | 1.364 | **0.798** [0.747, 0.840] | 0.779 [0.734, 0.827] | 0.418 | 0.768 |
| BTC | 5m | MBT 1m 2026-02..03 | 6,450 | bp | 24.0 | 35.6 | 12.50 | 0.521 | **0.351** [0.331, 0.372] | 0.350 [0.330, 0.378] | 0.202 | 0.010 |
| BTC | 15m | MBT 1m 2026-02..03 | 2,060 | bp | 44.9 | 65.3 | 12.50 | 0.278 | **0.191** [0.178, 0.205] | 0.207 [0.186, 0.219] | 0.122 | 0.000 |
| BTC | 1h | BTC 1h 2016..2025 | 78,945 | bp | 80.2 | 107.2 | 12.50 | 0.156 | **0.117** [0.114, 0.120] | 0.131 [0.128, 0.136] | 0.070 | 0.001 |

- **MFE_dir/ATR is close to universal:** the median over 12 bars is 1.32-1.57 ATR on every futures cell (MBT 1m 1.65, because of its coarse $5 grid). Normalising by ATR works, as spec 13.1 asks. The cost in ATR units (`cost/ATR med`) is what separates the cells.
- **P(ATR < c):** on CL 1m, 10.8% of bars have an ATR below one round trip; on MES 1m 7.9%; on MBT 1m 76.8%.
- MNQ and MES pay about 1.7× and 1.4× the cost in ticks of NQ and ES (A3: similar commission on a tenth of the tick value).

**T1b. CMR_MFE by horizon (BASE) and by cost scenario (H = 12).** CMR falls roughly as 1/√H (H = 3 → 60 divides it by ≈ 4.5-5.3; √20 = 4.47).

| Instr | TF | H=3 | H=12 | H=60 | LOW (H=12) | BASE | STRESS |
|---|---|---|---|---|---|---|---|
| NQ | 1m | 0.261 | 0.130 | 0.055 | 0.041 | 0.130 | 0.255 |
| NQ | 5m | 0.118 | 0.055 | 0.022 | 0.017 | 0.055 | 0.108 |
| NQ | 15m | 0.065 | 0.030 | 0.010 | 0.009 | 0.030 | 0.059 |
| NQ | 1h | 0.030 | 0.012 | 0.004 | 0.004 | 0.012 | 0.023 |
| MNQ | 1m | 0.439 | 0.219 | 0.093 | 0.130 | 0.219 | 0.344 |
| MNQ | 5m | 0.198 | 0.093 | 0.037 | 0.055 | 0.093 | 0.146 |
| MNQ | 15m | 0.110 | 0.050 | 0.017 | 0.030 | 0.050 | 0.079 |
| MNQ | 1h | 0.050 | 0.020 | 0.007 | 0.012 | 0.020 | 0.031 |
| ES | 1m | 0.410 | 0.205 | 0.091 | 0.038 | 0.205 | 0.455 |
| ES | 5m | 0.189 | 0.091 | 0.037 | 0.017 | 0.091 | 0.202 |
| ES | 15m | 0.107 | 0.049 | 0.019 | 0.009 | 0.049 | 0.109 |
| ES | 1h | 0.070 | 0.029 | 0.011 | 0.005 | 0.029 | 0.064 |
| MES | 1m | 0.576 | 0.288 | 0.128 | 0.121 | 0.288 | 0.538 |
| MES | 5m | 0.266 | 0.128 | 0.052 | 0.054 | 0.128 | 0.239 |
| MES | 15m | 0.150 | 0.069 | 0.026 | 0.029 | 0.069 | 0.129 |
| MES | 1h | 0.099 | 0.041 | 0.015 | 0.017 | 0.041 | 0.076 |
| YM | 1m | 0.394 | 0.175 | 0.073 | 0.064 | 0.175 | 0.342 |
| YM | 5m | 0.158 | 0.073 | 0.028 | 0.027 | 0.073 | 0.143 |
| YM | 15m | 0.088 | 0.038 | 0.013 | 0.014 | 0.038 | 0.075 |
| YM | 1h | 0.053 | 0.020 | 0.008 | 0.007 | 0.020 | 0.040 |
| RTY | 1m | 0.486 | 0.213 | 0.090 | 0.072 | 0.213 | 0.416 |
| RTY | 5m | 0.200 | 0.092 | 0.036 | 0.031 | 0.092 | 0.180 |
| RTY | 15m | 0.106 | 0.049 | 0.017 | 0.016 | 0.049 | 0.095 |
| RTY | 1h | 0.071 | 0.027 | 0.010 | 0.009 | 0.027 | 0.054 |
| GC | 1m | 0.130 | 0.060 | 0.026 | 0.012 | 0.060 | 0.128 |
| GC | 5m | 0.055 | 0.026 | 0.011 | 0.005 | 0.026 | 0.054 |
| GC | 15m | 0.031 | 0.015 | 0.007 | 0.003 | 0.015 | 0.031 |
| GC | 1h | 0.015 | 0.007 | 0.003 | 0.001 | 0.007 | 0.015 |
| CL | 1m | 0.433 | 0.217 | 0.090 | 0.050 | 0.217 | 0.467 |
| CL | 5m | 0.200 | 0.093 | 0.039 | 0.021 | 0.093 | 0.200 |
| CL | 15m | 0.108 | 0.051 | 0.019 | 0.012 | 0.051 | 0.110 |
| CL | 1h | 0.048 | 0.022 | 0.009 | 0.005 | 0.022 | 0.047 |
| BTC | 1m | 1.787 | 0.798 | 0.333 | 0.638 | 0.798 | 1.085 |
| BTC | 5m | 0.741 | 0.351 | 0.142 | 0.281 | 0.351 | 0.478 |
| BTC | 15m | 0.406 | 0.191 | 0.082 | 0.153 | 0.191 | 0.260 |
| BTC | 1h | 0.251 | 0.117 | 0.047 | 0.093 | 0.117 | 0.159 |

**T1c. CMR_MFE by ET session (H = 12, BASE, constant spread).**
- Sessions: ASIA [18, 02), LONDON [02, 08), NY_AM [08, 12), NY_PM [12, 16), THIN [16, 18).
- These ratios assume the same spread in every session. Real thin-session spreads are wider, so ASIA and THIN are understated.
- Per-hour values are in `results/p1_cmr_hour.csv`.

| Instr | TF | ASIA | LONDON | NY_AM | NY_PM | THIN | ASIA / NY_AM |
|---|---|---|---|---|---|---|---|
| NQ | 1m | 0.215 | 0.135 | 0.064 | 0.073 | 0.174 | 3.35 |
| NQ | 5m | 0.091 | 0.057 | 0.026 | 0.033 | 0.070 | 3.55 |
| NQ | 15m | 0.047 | 0.027 | 0.015 | 0.021 | 0.042 | 3.19 |
| NQ | 1h | 0.013 | 0.008 | 0.010 | 0.016 | 0.020 | 1.28 |
| MNQ | 1m | 0.361 | 0.227 | 0.108 | 0.123 | 0.292 | 3.35 |
| MNQ | 5m | 0.153 | 0.096 | 0.043 | 0.055 | 0.118 | 3.55 |
| MNQ | 15m | 0.080 | 0.046 | 0.025 | 0.035 | 0.071 | 3.19 |
| MNQ | 1h | 0.022 | 0.014 | 0.017 | 0.027 | 0.034 | 1.28 |
| ES | 1m | 0.308 | 0.224 | 0.117 | 0.145 | 0.273 | 2.63 |
| ES | 5m | 0.130 | 0.095 | 0.049 | 0.068 | 0.103 | 2.63 |
| ES | 15m | 0.070 | 0.046 | 0.029 | 0.040 | 0.060 | 2.40 |
| ES | 1h | 0.032 | 0.021 | 0.025 | 0.037 | 0.045 | 1.26 |
| MES | 1m | 0.432 | 0.314 | 0.165 | 0.203 | 0.384 | 2.63 |
| MES | 5m | 0.182 | 0.133 | 0.069 | 0.096 | 0.144 | 2.63 |
| MES | 15m | 0.099 | 0.064 | 0.041 | 0.057 | 0.084 | 2.40 |
| MES | 1h | 0.045 | 0.030 | 0.036 | 0.052 | 0.063 | 1.26 |
| YM | 1m | 0.287 | 0.185 | 0.085 | 0.109 | 0.225 | 3.36 |
| YM | 5m | 0.117 | 0.075 | 0.033 | 0.049 | 0.088 | 3.54 |
| YM | 15m | 0.064 | 0.032 | 0.019 | 0.032 | 0.058 | 3.43 |
| YM | 1h | 0.022 | 0.014 | 0.018 | 0.029 | 0.037 | 1.26 |
| RTY | 1m | 0.340 | 0.227 | 0.110 | 0.142 | 0.283 | 3.10 |
| RTY | 5m | 0.142 | 0.095 | 0.045 | 0.065 | 0.103 | 3.17 |
| RTY | 15m | 0.076 | 0.044 | 0.026 | 0.042 | 0.069 | 2.91 |
| RTY | 1h | 0.030 | 0.019 | 0.025 | 0.040 | 0.047 | 1.17 |
| GC | 1m | 0.064 | 0.068 | 0.043 | 0.063 | 0.076 | 1.49 |
| GC | 5m | 0.027 | 0.028 | 0.019 | 0.027 | 0.021 | 1.46 |
| GC | 15m | 0.016 | 0.015 | 0.012 | 0.015 | 0.013 | 1.43 |
| GC | 1h | 0.007 | 0.007 | 0.007 | 0.007 | 0.008 | 1.04 |
| CL | 1m | 0.289 | 0.200 | 0.144 | 0.200 | 0.289 | 2.00 |
| CL | 5m | 0.130 | 0.081 | 0.063 | 0.087 | 0.113 | 2.05 |
| CL | 15m | 0.068 | 0.041 | 0.037 | 0.055 | 0.072 | 1.83 |
| CL | 1h | 0.020 | 0.018 | 0.023 | 0.032 | 0.029 | 0.87 |
| BTC | 1m | 0.883 | 0.918 | 0.564 | 0.712 | 1.004 | 1.57 |
| BTC | 5m | 0.396 | 0.395 | 0.232 | 0.326 | 0.360 | 1.71 |
| BTC | 15m | 0.208 | 0.202 | 0.139 | 0.199 | 0.212 | 1.49 |
| BTC | 1h | 0.120 | 0.108 | 0.112 | 0.123 | 0.124 | 1.08 |

- On index futures at 1m-15m the Asian session costs 2.4-3.6× NY_AM per unit of movement. At 1h the session spread is small (≈ 1.2-1.3×), because a 12-hour window mixes sessions.
- GC varies less across sessions (ASIA/NY_AM ≈ 1.4-1.5). CL is cheapest in NY_AM.

**T1d. Cross-check sources (different period).** NQ in 2026 had about twice the ATR in ticks of the 2022-25 average, so its CMR is about half. CL 1h in 2025-06 → 2026-04 (C1H) had a third of the 2026 Q1 ATR. **CMR is regime-dependent**, which is why the Pine module must compute it live and not use these tables.

| Instr | TF | Data | n | ATR14 med (ticks) | CMR_MFE |
|---|---|---|---|---|---|
| NQ | 1m | CME 1m 2026-01..04 | 83,651 | 39.5 | 0.066 |
| NQ | 5m | CME 1m 2026-01..04 | 16,519 | 93.5 | 0.029 |
| NQ | 15m | CME 1m 2026-01..04 | 5,329 | 172.5 | 0.015 |
| NQ | 1h | CME 1h 2025-03..2026-04 | 5,397 | 278.4 | 0.009 |
| MNQ | 1h | CME 1h 2025-03..2026-04 | 5,397 | 278.4 | 0.015 |
| CL | 1h | CME 1h 2025-03..2026-04 | 3,915 | 31.9 | 0.047 |
| ES | 1h | CME 1m 2026-01..04 | 1,145 | 83.7 | 0.021 |
| YM | 1h | CME 1m 2026-01..04 | 1,144 | 144.0 | 0.015 |
| RTY | 1h | CME 1m 2026-01..04 | 1,144 | 121.3 | 0.019 |
| NQ | 1h | CME 1m 2026-01..04 | 1,146 | 388.0 | 0.007 |

The numbers reproduce the independent atlas script R4a-T1 to the third decimal on the shared cells (e.g. ES 1m 0.205, NQ 1m NQL 0.130, BTC 1h 0.117), so two separate implementations agree.

### B2. Part 2: structural stops and R:R toward the nearest DOL target (A5)

**T2. Primary swing stop** (p = 3, buffer max(2 ticks, 0.10 ATR)) and **nearest DOL target** (E2 A2 candidates), measured over all eligible bars and both directions. "no stop" and "no target" are the INCOMPLETE shares. CRR = c/S with BASE costs.

| Instr | TF | Data | n (bar×dir) | no stop | no target | S ticks p50 | S ATR p25/p50/p75 | D ATR p50 | RR_gross p50 | RR_net p50 | P(RR_net≥1) | P(RR_net≥2) | CRR p50 | CRR p90 | P(CRR≥0.10) | P(CRR≥0.25) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ | 1m | NQL | 2,096,950 | 0.056 | 0.011 | 36.0 | 1.08/1.91/3.04 | 2.07 | 1.15 | 0.89 | 0.462 | 0.261 | 0.101 | 0.406 | 0.509 | 0.200 |
| NQ | 5m | NQL | 419,304 | 0.062 | 0.020 | 84.5 | 1.02/1.83/2.97 | 1.95 | 1.10 | 0.98 | 0.495 | 0.284 | 0.043 | 0.183 | 0.223 | 0.063 |
| NQ | 15m | NQL | 139,640 | 0.059 | 0.033 | 156.7 | 0.97/1.79/3.02 | 1.83 | 1.04 | 0.98 | 0.492 | 0.282 | 0.023 | 0.098 | 0.097 | 0.020 |
| NQ | 1h | NQL | 34,776 | 0.064 | 0.051 | 395.6 | 1.03/1.96/3.40 | 1.83 | 0.92 | 0.90 | 0.471 | 0.291 | 0.009 | 0.038 | 0.020 | 0.001 |
| MNQ | 1m | NQL | 2,096,950 | 0.056 | 0.011 | 36.0 | 1.08/1.91/3.04 | 2.07 | 1.15 | 0.75 | 0.411 | 0.221 | 0.171 | 0.682 | 0.696 | 0.363 |
| MNQ | 5m | NQL | 419,304 | 0.062 | 0.020 | 84.5 | 1.02/1.83/2.97 | 1.95 | 1.10 | 0.91 | 0.471 | 0.262 | 0.073 | 0.308 | 0.383 | 0.135 |
| MNQ | 15m | NQL | 139,640 | 0.059 | 0.033 | 156.7 | 0.97/1.79/3.02 | 1.83 | 1.04 | 0.94 | 0.480 | 0.270 | 0.039 | 0.164 | 0.197 | 0.053 |
| MNQ | 1h | NQL | 34,776 | 0.064 | 0.051 | 395.6 | 1.03/1.96/3.40 | 1.83 | 0.92 | 0.89 | 0.466 | 0.286 | 0.016 | 0.064 | 0.052 | 0.007 |
| ES | 1m | C1M | 167,648 | 0.059 | 0.011 | 16.0 | 1.26/2.10/3.28 | 2.07 | 1.00 | 0.71 | 0.401 | 0.198 | 0.154 | 0.492 | 0.680 | 0.285 |
| ES | 5m | C1M | 33,372 | 0.062 | 0.021 | 35.0 | 1.05/1.88/3.04 | 1.96 | 1.08 | 0.91 | 0.474 | 0.255 | 0.070 | 0.273 | 0.361 | 0.108 |
| ES | 15m | C1M | 10,992 | 0.057 | 0.035 | 66.2 | 1.01/1.86/3.08 | 1.87 | 1.02 | 0.93 | 0.481 | 0.267 | 0.037 | 0.157 | 0.183 | 0.046 |
| ES | 1h | C1H | 12,340 | 0.062 | 0.051 | 113.3 | 1.06/1.96/3.38 | 1.79 | 0.91 | 0.86 | 0.455 | 0.265 | 0.022 | 0.091 | 0.086 | 0.016 |
| MES | 1m | C1M | 167,648 | 0.059 | 0.011 | 16.0 | 1.26/2.10/3.28 | 2.07 | 1.00 | 0.61 | 0.359 | 0.172 | 0.216 | 0.691 | 0.803 | 0.424 |
| MES | 5m | C1M | 33,372 | 0.062 | 0.021 | 35.0 | 1.05/1.88/3.04 | 1.96 | 1.08 | 0.85 | 0.452 | 0.236 | 0.099 | 0.384 | 0.494 | 0.178 |
| MES | 15m | C1M | 10,992 | 0.057 | 0.035 | 66.2 | 1.01/1.86/3.08 | 1.87 | 1.02 | 0.90 | 0.468 | 0.255 | 0.052 | 0.221 | 0.272 | 0.082 |
| MES | 1h | C1H | 12,340 | 0.062 | 0.051 | 113.3 | 1.06/1.96/3.38 | 1.79 | 0.91 | 0.84 | 0.449 | 0.259 | 0.031 | 0.128 | 0.139 | 0.033 |
| YM | 1m | C1M | 166,540 | 0.063 | 0.010 | 24.0 | 1.23/2.17/3.49 | 2.28 | 1.11 | 0.81 | 0.431 | 0.238 | 0.131 | 0.499 | 0.600 | 0.262 |
| YM | 5m | C1M | 33,368 | 0.062 | 0.017 | 56.9 | 1.05/1.91/3.20 | 2.06 | 1.11 | 0.96 | 0.487 | 0.276 | 0.055 | 0.236 | 0.299 | 0.091 |
| YM | 15m | C1M | 10,990 | 0.052 | 0.025 | 111.5 | 0.98/1.88/3.26 | 1.95 | 1.04 | 0.97 | 0.489 | 0.289 | 0.028 | 0.127 | 0.140 | 0.033 |
| YM | 1h | C1H | 12,340 | 0.053 | 0.044 | 200.1 | 1.05/1.99/3.40 | 1.88 | 0.93 | 0.89 | 0.469 | 0.282 | 0.016 | 0.065 | 0.053 | 0.006 |
| RTY | 1m | C1M | 165,376 | 0.064 | 0.009 | 21.3 | 1.28/2.22/3.54 | 2.30 | 1.10 | 0.74 | 0.414 | 0.217 | 0.159 | 0.567 | 0.687 | 0.320 |
| RTY | 5m | C1M | 33,348 | 0.063 | 0.015 | 48.0 | 1.07/1.92/3.16 | 2.06 | 1.10 | 0.93 | 0.478 | 0.268 | 0.071 | 0.291 | 0.373 | 0.123 |
| RTY | 15m | C1M | 10,984 | 0.049 | 0.025 | 94.3 | 1.03/1.89/3.23 | 1.95 | 1.01 | 0.93 | 0.477 | 0.273 | 0.036 | 0.153 | 0.178 | 0.049 |
| RTY | 1h | C1H | 12,340 | 0.053 | 0.042 | 165.9 | 1.09/2.06/3.48 | 1.91 | 0.92 | 0.87 | 0.462 | 0.279 | 0.021 | 0.085 | 0.077 | 0.014 |
| GC | 1m | C1M | 133,260 | 0.051 | 0.016 | 65.1 | 1.10/1.97/3.13 | 2.17 | 1.17 | 1.04 | 0.514 | 0.298 | 0.048 | 0.196 | 0.238 | 0.070 |
| GC | 5m | C1M | 27,172 | 0.049 | 0.022 | 154.3 | 1.05/1.89/3.00 | 2.02 | 1.09 | 1.04 | 0.514 | 0.287 | 0.020 | 0.079 | 0.070 | 0.014 |
| GC | 15m | C1M | 9,094 | 0.054 | 0.032 | 279.5 | 1.06/1.85/2.89 | 1.87 | 1.01 | 0.99 | 0.495 | 0.277 | 0.011 | 0.041 | 0.025 | 0.002 |
| GC | 1h | C1M | 2,208 | 0.056 | 0.049 | 613.8 | 1.15/1.91/3.15 | 1.66 | 0.87 | 0.85 | 0.442 | 0.247 | 0.005 | 0.017 | 0.002 | 0.000 |
| CL | 1m | C1M | 163,474 | 0.055 | 0.013 | 17.0 | 1.38/2.30/3.59 | 2.22 | 1.00 | 0.67 | 0.375 | 0.195 | 0.153 | 0.520 | 0.646 | 0.322 |
| CL | 5m | C1M | 33,026 | 0.055 | 0.019 | 38.0 | 1.13/1.96/3.14 | 2.02 | 1.02 | 0.85 | 0.441 | 0.235 | 0.068 | 0.322 | 0.382 | 0.140 |
| CL | 15m | C1M | 10,880 | 0.052 | 0.031 | 69.8 | 1.06/1.87/3.02 | 1.89 | 1.00 | 0.90 | 0.469 | 0.245 | 0.037 | 0.177 | 0.206 | 0.061 |
| CL | 1h | C1M | 2,572 | 0.050 | 0.043 | 165.7 | 1.04/1.84/3.10 | 1.66 | 0.89 | 0.84 | 0.448 | 0.274 | 0.016 | 0.076 | 0.068 | 0.012 |
| BTC | 1m | MBT1M | 61,596 | 0.053 | 0.005 | 19.9 | 1.24/2.19/3.50 | 2.36 | 1.13 | 0.25 | 0.189 | 0.081 | 0.628 | 2.195 | 0.991 | 0.881 |
| BTC | 5m | MBT1M | 13,020 | 0.046 | 0.010 | 45.7 | 1.12/2.00/3.12 | 2.13 | 1.11 | 0.60 | 0.335 | 0.141 | 0.273 | 1.001 | 0.918 | 0.541 |
| BTC | 15m | MBT1M | 4,240 | 0.055 | 0.017 | 81.4 | 1.10/1.87/2.93 | 1.90 | 1.01 | 0.71 | 0.396 | 0.190 | 0.153 | 0.506 | 0.725 | 0.282 |
| BTC | 1h | BTC1H | 157,914 | 0.045 | 0.032 | 131.7 | 1.01/1.69/2.72 | 1.61 | 0.95 | 0.73 | 0.398 | 0.196 | 0.095 | 0.373 | 0.479 | 0.176 |

**T2b. Variants and event bars** (subset; every instrument and TF is in `results/p2_all.csv`):
- wide buffer 0.30 ATR;
- pivot p = 5;
- E2-C1 (P1) and E2-C2 (P2) signal onsets;
- E2 sweep-and-reclaim events, with the swing stop and with the swept-level stop (extreme of the sweep bars ± the primary buffer).

| Stop / bars | Instr | TF | n | no stop | S ATR p50 | D ATR p50 | RR_net p50 | P(RR_net≥1) | CRR p50 | P(CRR≥0.10) |
|---|---|---|---|---|---|---|---|---|---|---|
| all_bars · swing_p3_buf0.10 | NQ | 5m | 419304 | 0.062 | 1.83 | 1.95 | 0.98 | 0.495 | 0.043 | 0.223 |
| all_bars · swing_p3_buf0.10 | NQ | 1h | 34776 | 0.064 | 1.96 | 1.83 | 0.90 | 0.471 | 0.009 | 0.020 |
| all_bars · swing_p3_buf0.10 | ES | 5m | 33372 | 0.062 | 1.88 | 1.96 | 0.91 | 0.474 | 0.070 | 0.361 |
| all_bars · swing_p3_buf0.10 | ES | 1h | 12340 | 0.062 | 1.96 | 1.79 | 0.86 | 0.455 | 0.022 | 0.086 |
| all_bars · swing_p3_buf0.10 | CL | 5m | 33026 | 0.055 | 1.96 | 2.02 | 0.85 | 0.441 | 0.068 | 0.382 |
| all_bars · swing_p3_buf0.10 | BTC | 1h | 157914 | 0.045 | 1.69 | 1.61 | 0.73 | 0.398 | 0.095 | 0.479 |
| all_bars · swing_p3_buf0.30 | NQ | 5m | 419304 | 0.062 | 2.03 | 1.95 | 0.88 | 0.458 | 0.038 | 0.168 |
| all_bars · swing_p3_buf0.30 | NQ | 1h | 34776 | 0.064 | 2.16 | 1.83 | 0.81 | 0.436 | 0.008 | 0.001 |
| all_bars · swing_p3_buf0.30 | ES | 5m | 33372 | 0.062 | 2.04 | 1.96 | 0.84 | 0.440 | 0.063 | 0.314 |
| all_bars · swing_p3_buf0.30 | ES | 1h | 12340 | 0.062 | 2.16 | 1.79 | 0.78 | 0.421 | 0.020 | 0.040 |
| all_bars · swing_p3_buf0.30 | CL | 5m | 33026 | 0.055 | 2.10 | 2.02 | 0.80 | 0.417 | 0.061 | 0.343 |
| all_bars · swing_p3_buf0.30 | BTC | 1h | 157914 | 0.045 | 1.89 | 1.61 | 0.66 | 0.356 | 0.084 | 0.426 |
| all_bars · swing_p5_buf0.10 | NQ | 5m | 419304 | 0.063 | 2.33 | 1.95 | 0.78 | 0.421 | 0.034 | 0.170 |
| all_bars · swing_p5_buf0.10 | NQ | 1h | 34776 | 0.066 | 2.63 | 1.83 | 0.67 | 0.392 | 0.007 | 0.013 |
| all_bars · swing_p5_buf0.10 | ES | 5m | 33372 | 0.062 | 2.44 | 1.96 | 0.72 | 0.399 | 0.054 | 0.277 |
| all_bars · swing_p5_buf0.10 | ES | 1h | 12340 | 0.065 | 2.53 | 1.79 | 0.68 | 0.388 | 0.017 | 0.065 |
| all_bars · swing_p5_buf0.10 | CL | 5m | 33026 | 0.057 | 2.51 | 2.02 | 0.68 | 0.371 | 0.054 | 0.310 |
| all_bars · swing_p5_buf0.10 | BTC | 1h | 157914 | 0.049 | 2.16 | 1.61 | 0.58 | 0.327 | 0.075 | 0.388 |
| P1_onsets · swing_p3_buf0.10 | NQ | 5m | 14615 | 0.000 | 2.38 | 1.33 | 0.53 | 0.286 | 0.034 | 0.112 |
| P1_onsets · swing_p3_buf0.10 | NQ | 1h | 1182 | 0.000 | 2.57 | 1.33 | 0.53 | 0.288 | 0.007 | 0.002 |
| P1_onsets · swing_p3_buf0.10 | ES | 5m | 1099 | 0.000 | 2.48 | 1.34 | 0.47 | 0.281 | 0.056 | 0.205 |
| P1_onsets · swing_p3_buf0.10 | ES | 1h | 410 | 0.000 | 2.51 | 1.40 | 0.54 | 0.293 | 0.017 | 0.017 |
| P1_onsets · swing_p3_buf0.10 | CL | 5m | 1084 | 0.000 | 2.56 | 1.45 | 0.50 | 0.257 | 0.055 | 0.283 |
| P1_onsets · swing_p3_buf0.10 | BTC | 1h | 5691 | 0.000 | 2.17 | 1.19 | 0.45 | 0.211 | 0.079 | 0.397 |
| P2_onsets · swing_p3_buf0.10 | NQ | 5m | 212 | 0.000 | 3.31 | 2.45 | 0.70 | 0.368 | 0.017 | 0.014 |
| P2_onsets · swing_p3_buf0.10 | NQ | 1h | 189 | 0.005 | 2.81 | 2.01 | 0.80 | 0.401 | 0.006 | 0.000 |
| P2_onsets · swing_p3_buf0.10 | ES | 5m | 22 | 0.000 | 2.92 | 2.29 | 0.70 | 0.455 | 0.031 | 0.045 |
| P2_onsets · swing_p3_buf0.10 | ES | 1h | 73 | 0.000 | 3.22 | 1.33 | 0.40 | 0.229 | 0.012 | 0.000 |
| P2_onsets · swing_p3_buf0.10 | CL | 5m | 16 | 0.000 | 3.14 | 2.63 | 0.93 | 0.500 | 0.045 | 0.125 |
| P2_onsets · swing_p3_buf0.10 | BTC | 1h | 680 | 0.000 | 3.03 | 1.45 | 0.40 | 0.173 | 0.047 | 0.143 |
| sweep_events · swing_p3_buf0.10 | NQ | 5m | 716 | 0.425 | 1.53 | 3.53 | 2.15 | 0.716 | 0.051 | 0.325 |
| sweep_events · swing_p3_buf0.10 | NQ | 1h | 633 | 0.062 | 0.52 | 2.76 | 4.30 | 0.886 | 0.035 | 0.163 |
| sweep_events · swing_p3_buf0.10 | ES | 5m | 65 | 0.431 | 0.97 | 3.96 | 2.21 | 0.811 | 0.096 | 0.459 |
| sweep_events · swing_p3_buf0.10 | ES | 1h | 230 | 0.070 | 0.50 | 2.64 | 4.44 | 0.836 | 0.077 | 0.411 |
| sweep_events · swing_p3_buf0.10 | CL | 5m | 50 | 0.360 | 1.12 | 3.59 | 2.41 | 0.719 | 0.110 | 0.562 |
| sweep_events · swing_p3_buf0.10 | BTC | 1h | 2286 | 0.043 | 0.56 | 2.38 | 2.76 | 0.795 | 0.289 | 0.797 |
| sweep_events · swept_level_stop | NQ | 5m | 716 | 0.000 | 1.41 | 3.53 | 2.51 | 0.827 | 0.043 | 0.170 |
| sweep_events · swept_level_stop | NQ | 1h | 633 | 0.000 | 0.99 | 2.76 | 2.61 | 0.820 | 0.018 | 0.017 |
| sweep_events · swept_level_stop | ES | 5m | 65 | 0.000 | 1.20 | 3.96 | 2.75 | 0.846 | 0.077 | 0.431 |
| sweep_events · swept_level_stop | ES | 1h | 230 | 0.000 | 1.05 | 2.64 | 2.52 | 0.800 | 0.038 | 0.161 |
| sweep_events · swept_level_stop | CL | 5m | 50 | 0.000 | 1.39 | 3.59 | 2.19 | 0.820 | 0.096 | 0.500 |
| sweep_events · swept_level_stop | BTC | 1h | 2286 | 0.000 | 1.17 | 2.38 | 1.66 | 0.701 | 0.135 | 0.626 |

Findings:
- **Stop distance is about 1.9 ATR at the median everywhere** (range of medians 1.7-2.3; p25 ≈ 1.0-1.4, p75 ≈ 2.9-3.6). The structural stop scales with volatility, so in R units the cost burden is set by the timeframe's cost/ATR (T1).
  - The wide buffer adds ≈ 0.2 ATR; p = 5 adds ≈ 0.5 ATR. Both lower CRR by 10-20% and the net R:R by about the same amount.
    - **[R10 correction]** Median CRR falls by 4-12% (median 10%) with the wide buffer and by 13-26% (median 22%) with p = 5 (`results/r10/counts.txt`).
- **The nearest DOL target is closer than the stop on about half the bars** (median RR_gross ≈ 0.87-1.17). RR_net ≥ 2 on only 17-30% of futures bars (BTC 1m 8%). This is the geometry, not a defect: the nearest of 7 candidate levels is usually near.
- **Signal onsets** (E2-C1 FAST) have wider stops (2.3-3.0 ATR, because a structure break just happened above the last swing low) and nearer targets (1.0-1.7 ATR). Their RR_net (median 0.36-0.68 on futures; BTC 1m 0.04) is lower than at random bars, and their CRR is slightly lower than at random bars.
  - **[R10 correction]** Over all cells in `p2_all.csv`: stops 2.2-3.0 ATR and RR_net 0.30-0.68 on futures. CRR is lower than at random bars in 36 of 36 cells.
- **Sweep events:**
  - On 15m and 1h the swing stop often sits just beyond the sweep low (S ≈ 0.4-0.7 ATR), which gives an attractive-looking net RR (3.2-5.2) and about twice the CRR of the swept-level stop.
    - **[R10 correction]** The net RR range is 2.6-5.2. The CRR ratio is 1.4-3.3 (median 2.0).
  - On 1m and 5m there is often **no** confirmed swing low below the sweep extreme ("no stop" 0.33-0.55), so the swing-stop estimate is INCOMPLETE there.
  - The swept-level stop (1.0-2.2 ATR) always exists at a sweep and is the natural invalidation for sweep setups.
- **INCOMPLETE rates:** no swing stop on 4.5-6.4% of bars, no target on 0.5-5.1% (more on 1h, where PDH/PWH are often already traded through).

### B3. Part 3: the TQ metric out of sample (A7)

Definition used, exactly as registered:
- TQ = (min(D, EM_H) − c)/(S + c), with EM_H = ATR14 · m_h, where m_h is the IS median of MFE_dir/ATR at the ET hour (range 0.58-5.0 across datasets and hours);
- S = primary swing-stop distance, D = nearest DOL target distance, c = BASE round trip;
- trades: entry O[t+1], bracket over t+1..t+12, time exit C[t+12], gap fills at the open beyond the stop;
- terciles from the IS trades of each proxy and dataset; IS = first 60% of bars, OOS = last 40% after an embargo of 12 bars.

#### B3.1 Primary result (P0 random direction, BASE cost, shortest-path intrabar rule, registered guard)

**T3. P0 cells, OOS.**
- d_net = mean R_net(bottom TQ tercile) − mean R_net(top tercile). H3a needed d_net < 0 with the CI excluding 0.
- CIs: moving-block bootstrap of trades, blocks of 10, 5,000 reps (H3d: 2,000 reps).

| Dataset | n OOS | n bot/top | R_net bottom TQ | R_net top TQ | **d_net** [95% CI] | d_gross [95% CI] | R_net POOR (TQ<0.5) [CI] | ρ(TQ,R_net) | ρ(−CRR,R_net) | ρ(−CMR,R_net) | mean R_net | mean R_gross |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ_1m_NQL | 32853 | 8818/13137 | -0.060 | -0.176 | **0.115** [0.090, 0.141] | -0.002 [-0.036, 0.032] | -0.063 [-0.072, -0.054] | -0.236 | 0.218 | 0.023 | -0.114 | -0.004 |
| MNQ_1m_NQL | 32853 | 7378/14324 | -0.110 | -0.231 | **0.121** [0.098, 0.144] | 0.003 [-0.029, 0.034] | -0.115 [-0.124, -0.107] | -0.221 | 0.244 | 0.046 | -0.166 | -0.004 |
| NQ_5m_NQL | 6510 | 2009/2369 | -0.025 | -0.096 | **0.071** [-0.007, 0.142] | -0.016 [-0.111, 0.074] | -0.023 [-0.043, -0.005] | -0.250 | 0.197 | -0.007 | -0.047 | 0.012 |
| MNQ_5m_NQL | 6510 | 1906/2496 | -0.041 | -0.144 | **0.104** [0.034, 0.169] | -0.015 [-0.108, 0.071] | -0.036 [-0.056, -0.018] | -0.250 | 0.208 | 0.002 | -0.079 | 0.012 |
| NQ_15m_NQL | 2198 | 717/723 | 0.021 | -0.168 | **0.189** [0.073, 0.313] | 0.151 [0.027, 0.292] | 0.016 [-0.013, 0.047] | -0.253 | 0.212 | -0.038 | -0.046 | -0.018 |
| MNQ_15m_NQL | 2198 | 702/742 | 0.007 | -0.205 | **0.211** [0.108, 0.329] | 0.155 [0.032, 0.294] | 0.010 [-0.019, 0.043] | -0.254 | 0.219 | -0.033 | -0.063 | -0.018 |
| NQ_1h_NQL | 541 | 190/181 | 0.000 | 0.047 | **-0.047** [-0.266, 0.166] | -0.065 [-0.297, 0.151] | -0.034 [-0.086, 0.012] | -0.224 | 0.196 | -0.010 | -0.029 | -0.017 |
| MNQ_1h_NQL | 541 | 189/182 | 0.002 | 0.027 | **-0.025** [-0.237, 0.197] | -0.054 [-0.279, 0.171] | -0.037 [-0.088, 0.011] | -0.225 | 0.198 | -0.009 | -0.036 | -0.017 |
| ES_1h_C1H | 196 | 66/59 | -0.106 | -0.031 | **-0.074** [-0.596, 0.146] | -0.101 [-0.659, 0.123] | -0.075 [-0.145, -0.003] | -0.121 | 0.123 | 0.014 | -0.056 | -0.033 |
| MES_1h_C1H | 196 | 65/60 | -0.100 | -0.062 | **-0.038** [-0.548, 0.199] | -0.074 [-0.636, 0.167] | -0.062 [-0.123, 0.005] | -0.122 | 0.127 | 0.017 | -0.065 | -0.033 |
| YM_1h_C1H | 198 | 60/67 | -0.036 | -0.471 | **0.435** [0.060, 0.576] | 0.418 [0.021, 0.577] | 0.014 [-0.077, 0.105] | -0.361 | 0.303 | 0.057 | -0.197 | -0.181 |
| RTY_1h_C1H | 191 | 63/65 | -0.015 | -0.138 | **0.124** [-0.155, 0.391] | 0.105 [-0.195, 0.391] | -0.030 [-0.118, 0.051] | -0.304 | 0.197 | -0.055 | -0.091 | -0.067 |
| ES_5m_C1M | 520 | 164/186 | -0.057 | -0.034 | **-0.023** [-0.231, 0.199] | -0.188 [-0.465, 0.099] | -0.053 [-0.115, 0.021] | -0.183 | 0.222 | 0.032 | -0.049 | 0.062 |
| MES_5m_C1M | 520 | 164/187 | -0.075 | -0.075 | **0.000** [-0.182, 0.205] | -0.203 [-0.474, 0.072] | -0.055 [-0.118, 0.015] | -0.181 | 0.234 | 0.041 | -0.083 | 0.062 |
| ES_15m_C1M | 172 | 56/64 | -0.039 | -0.343 | **0.304** [0.079, 0.487] | 0.276 [0.035, 0.469] | -0.036 [-0.145, 0.099] | -0.309 | 0.296 | -0.081 | -0.140 | -0.101 |
| MES_15m_C1M | 172 | 55/64 | -0.079 | -0.348 | **0.268** [0.052, 0.446] | 0.230 [0.002, 0.428] | -0.032 [-0.138, 0.103] | -0.309 | 0.307 | -0.075 | -0.154 | -0.101 |
| YM_5m_C1M | 521 | 162/192 | -0.031 | -0.024 | **-0.006** [-0.243, 0.252] | -0.133 [-0.405, 0.166] | -0.047 [-0.117, 0.045] | -0.195 | 0.195 | 0.039 | -0.031 | 0.055 |
| YM_15m_C1M | 171 | 52/62 | -0.069 | -0.085 | **0.016** [-0.314, 0.470] | -0.110 [-0.452, 0.456] | -0.055 [-0.135, 0.044] | -0.197 | 0.231 | 0.075 | -0.062 | 0.002 |
| RTY_5m_C1M | 529 | 163/175 | 0.037 | -0.319 | **0.355** [0.106, 0.573] | 0.270 [-0.040, 0.531] | -0.004 [-0.075, 0.070] | -0.336 | 0.286 | -0.009 | -0.119 | -0.038 |
| RTY_15m_C1M | 159 | 37/70 | 0.043 | -0.187 | **0.230** [0.031, 0.509] | 0.205 [-0.020, 0.510] | -0.016 [-0.174, 0.143] | -0.329 | 0.272 | -0.056 | -0.104 | -0.067 |
| CL_5m_C1M | 518 | 111/245 | 0.068 | -0.225 | **0.293** [0.120, 0.461] | 0.277 [0.085, 0.458] | 0.032 [-0.028, 0.092] | -0.322 | 0.265 | -0.027 | -0.101 | -0.057 |
| CL_15m_C1M | 171 | 51/64 | -0.009 | -0.401 | **0.392** [0.165, 0.524] | 0.385 [0.150, 0.528] | -0.008 [-0.059, 0.086] | -0.274 | 0.306 | 0.158 | -0.126 | -0.108 |
| GC_5m_C1M | 422 | 142/136 | -0.031 | -0.164 | **0.132** [-0.048, 0.323] | 0.098 [-0.095, 0.298] | -0.040 [-0.115, 0.047] | -0.217 | 0.170 | 0.001 | -0.078 | -0.052 |
| GC_15m_C1M | 143 | 51/52 | 0.059 | -0.372 | **0.430** [0.157, 0.732] | 0.422 [0.142, 0.728] | 0.079 [-0.012, 0.188] | -0.364 | 0.298 | -0.097 | -0.161 | -0.150 |
| BTC_1h_BTC1H | 2523 | 933/788 | -0.079 | -0.233 | **0.153** [0.070, 0.248] | 0.001 [-0.121, 0.131] | -0.103 [-0.131, -0.075] | -0.209 | 0.215 | 0.037 | -0.144 | -0.001 |

- **H3a: 0 of 25 cells support it; 14 of 25 reject it in the opposite direction.**
  - Reversed cells: NQ 1m, MNQ 1m, MNQ 5m, NQ 15m, MNQ 15m, YM 1h, ES 15m, MES 15m, RTY 5m, RTY 15m, CL 5m, CL 15m, GC 15m, BTC 1h.
  - Every sensitivity agrees: LOW cost (13 reversed), STRESS (16), stop-first intrabar rule (14), trades with a complete target only (14), and E2's repaired CME guard (0 of 12 hold; ES/MES 15m, RTY 5m/15m and YM 1h still reversed).
    - **[R10 2026-12-04, strength]** Only the cost scenarios perturb much (mean OOS R_net moves by up to ±0.09R and the IS tercile cut points move). The stop-first rule changes 0-51 exits per cell (at most 1.1% of a cell's trades), complete-only drops 0.6-6.1% of trades, and the repaired guard removes 0-8 trades in 4 of 12 cells and changes no exit. Their agreement is therefore close to automatic, not independent evidence (`results/r10/r10c_sens.txt`).
  - **[R10 note]** NQ/MNQ and ES/MES share every trade and differ only in cost, so the 25 cells are 18 price-series × TF cells: H3a holds in 0 of 18 and is reversed in 11 of 18 under at least one of the two costs (10 of 18 under both; NQ 5m is reversed at MNQ cost only, **[R10 pass 3]**). The C1M cells also share one quarter (2026 Q1). The verdict is unchanged.
- **Mean R_gross ≈ 0** in the large samples (NQ 1m −0.004, NQ 5m +0.012, BTC 1h −0.001). Random-direction brackets have no gross edge (A0 prior confirmed). **Mean R_net** is −0.03 to −0.20 per trade: the cost drag.

**T3b. P1 (E2-C1 STRUCT_MOM FAST onsets) and P2 (E2-C2 SWEEP_RECLAIM FAST onsets), OOS.** P2 has too few onsets for terciles in most cells. As with P0, ρ(TQ, R_net) is negative or ≈ 0 and ρ(−CRR, R_net) positive in most cells. The single P1 "hold" (YM 1h) does not survive BH (adjusted p 0.97).

| Proxy | Dataset | n OOS | d_net [95% CI] | ρ(TQ,R_net) | ρ(−CRR,R_net) | mean R_net | mean R_gross |
|---|---|---|---|---|---|---|---|
| P1 | NQ_1m_NQL | 21828 | 0.054 [0.030, 0.076] | -0.046 | 0.111 | -0.082 | -0.009 |
| P1 | MNQ_1m_NQL | 21828 | 0.038 [0.017, 0.059] | -0.031 | 0.152 | -0.122 | -0.009 |
| P1 | NQ_5m_NQL | 4411 | 0.032 [-0.022, 0.091] | -0.031 | 0.083 | -0.051 | -0.019 |
| P1 | MNQ_5m_NQL | 4411 | 0.047 [-0.002, 0.102] | -0.030 | 0.102 | -0.071 | -0.019 |
| P1 | NQ_15m_NQL | 1458 | 0.059 [-0.056, 0.176] | -0.023 | 0.040 | -0.028 | -0.011 |
| P1 | MNQ_15m_NQL | 1458 | 0.051 [-0.056, 0.165] | -0.024 | 0.050 | -0.040 | -0.011 |
| P1 | NQ_1h_NQL | 382 | 0.143 [-0.050, 0.334] | -0.094 | 0.081 | -0.037 | -0.030 |
| P1 | MNQ_1h_NQL | 382 | 0.153 [-0.039, 0.344] | -0.094 | 0.084 | -0.042 | -0.030 |
| P1 | ES_1h_C1H | 122 | 0.005 [-0.209, 0.109] | 0.023 | 0.182 | -0.085 | -0.070 |
| P1 | MES_1h_C1H | 122 | 0.023 [-0.198, 0.115] | 0.023 | 0.187 | -0.090 | -0.070 |
| P1 | YM_1h_C1H | 119 | -0.201 [-0.440, -0.014] | 0.028 | -0.002 | 0.111 | 0.129 |
| P1 | RTY_1h_C1H | 120 | -0.063 [-0.339, 0.446] | 0.002 | 0.087 | 0.063 | 0.083 |
| P1 | ES_5m_C1M | 334 | 0.022 [-0.170, 0.155] | -0.035 | 0.031 | -0.059 | 0.002 |
| P1 | MES_5m_C1M | 334 | 0.051 [-0.154, 0.185] | -0.035 | 0.050 | -0.081 | 0.002 |
| P1 | ES_15m_C1M | 116 | -0.130 [-0.512, 0.137] | 0.057 | 0.098 | 0.043 | 0.081 |
| P1 | MES_15m_C1M | 116 | -0.143 [-0.541, 0.147] | 0.060 | 0.115 | 0.029 | 0.081 |
| P1 | YM_5m_C1M | 357 | 0.005 [-0.181, 0.197] | 0.034 | -0.009 | -0.024 | 0.026 |
| P1 | YM_15m_C1M | 121 | -0.305 [-0.794, 0.088] | 0.068 | -0.069 | 0.055 | 0.087 |
| P1 | RTY_5m_C1M | 348 | 0.121 [-0.115, 0.311] | -0.050 | 0.131 | -0.047 | 0.008 |
| P1 | RTY_15m_C1M | 114 | not evaluable | 0.028 | 0.083 | 0.131 | 0.175 |
| P1 | CL_5m_C1M | 340 | 0.002 [-0.172, 0.145] | -0.017 | 0.013 | 0.007 | 0.048 |
| P1 | CL_15m_C1M | 111 | -0.169 [-0.525, 0.194] | 0.156 | -0.140 | 0.120 | 0.152 |
| P1 | GC_5m_C1M | 278 | 0.023 [-0.170, 0.279] | -0.030 | 0.074 | -0.059 | -0.042 |
| P1 | GC_15m_C1M | 94 | not evaluable | -0.227 | 0.128 | -0.074 | -0.065 |
| P1 | BTC_1h_BTC1H | 1758 | 0.079 [-0.011, 0.163] | -0.038 | 0.143 | -0.121 | -0.029 |
| P2 | NQ_1m_NQL | 97 | -0.047 [-0.184, 0.047] | -0.035 | 0.207 | -0.047 | -0.018 |
| P2 | MNQ_1m_NQL | 97 | not evaluable | -0.011 | 0.233 | -0.066 | -0.018 |
| P2 | NQ_5m_NQL | 69 | not evaluable | -0.049 | 0.162 | -0.032 | -0.018 |
| P2 | MNQ_5m_NQL | 69 | not evaluable | -0.038 | 0.170 | -0.041 | -0.018 |
| P2 | NQ_15m_NQL | 95 | not evaluable | -0.126 | 0.120 | -0.071 | -0.062 |
| P2 | MNQ_15m_NQL | 95 | not evaluable | -0.127 | 0.127 | -0.076 | -0.062 |
| P2 | NQ_1h_NQL | 65 | not evaluable | 0.158 | -0.010 | 0.087 | 0.093 |
| P2 | MNQ_1h_NQL | 65 | not evaluable | 0.157 | -0.007 | 0.082 | 0.093 |
| P2 | ES_1h_C1H | 29 | not evaluable | – | – | 0.091 | 0.110 |
| P2 | MES_1h_C1H | 29 | not evaluable | – | – | 0.084 | 0.110 |
| P2 | YM_1h_C1H | 26 | not evaluable | – | – | -0.058 | -0.048 |
| P2 | RTY_1h_C1H | 24 | not evaluable | – | – | 0.061 | 0.079 |
| P2 | ES_5m_C1M | 10 | not evaluable | – | – | 0.148 | 0.189 |
| P2 | MES_5m_C1M | 10 | not evaluable | – | – | 0.132 | 0.189 |
| P2 | ES_15m_C1M | 9 | not evaluable | – | – | -0.040 | -0.024 |
| P2 | MES_15m_C1M | 9 | not evaluable | – | – | -0.046 | -0.024 |
| P2 | YM_5m_C1M | 5 | not evaluable | – | – | -0.165 | -0.136 |
| P2 | YM_15m_C1M | 4 | not evaluable | – | – | 0.196 | 0.209 |
| P2 | RTY_5m_C1M | 7 | not evaluable | – | – | 0.130 | 0.162 |
| P2 | RTY_15m_C1M | 4 | not evaluable | – | – | 0.698 | 0.733 |
| P2 | CL_5m_C1M | 7 | not evaluable | – | – | -0.032 | -0.005 |
| P2 | CL_15m_C1M | 8 | not evaluable | – | – | 0.146 | 0.158 |
| P2 | GC_5m_C1M | 2 | not evaluable | – | – | 0.036 | 0.041 |
| P2 | GC_15m_C1M | 3 | not evaluable | – | – | 0.270 | 0.278 |
| P2 | BTC_1h_BTC1H | 331 | 0.092 [-0.028, 0.190] | -0.049 | 0.097 | -0.061 | -0.001 |

#### B3.2 Why TQ fails (structure)
- TQ rises as S falls. Over the OOS trades, **ρ(TQ, CRR) = +0.56 to +0.82** in every dataset (T3c), so high TQ largely means "tight stop".
  - **[R10 2026-12-04]** T3c lists the 18 price series. Over all 25 cells, including the micros (own TQ under their own cost), the range is +0.44 to +0.82 (MNQ 1m +0.44, MES 5m +0.59; `results/r10/r10c_rho.txt`).
- Under zero edge, E[R_net | S] = −c/(S + c), which is most negative for tight stops.
- The A0 prior was right that any power would come through the cost channel. The registered metric's cost term (c in both numerator and denominator) is too weak against its 1/S geometry term, so it ranks the cost channel backwards.
- This is the R:R fallacy documented in the study (trade_mgmt §1.2-1.4): under a near-martingale, a higher R:R is not a better trade.

#### B3.3 Diagnosis of the gross effect (EXPLORATORY, post hoc)

**T3c.** Spearman ρ(TQ, CRR) and the gross tercile gap under three engine variants, P0 OOS:
- V1: target gap-fill at the open (symmetric price improvement);
- V2: V1 plus gap-through stop exits filled at the stop (no gap excess);
- V3: V2 without trades whose window spans a > 4 h break.

| Dataset | ρ(TQ,CRR) | share spanning a break | d_gross V0 primary | V1 target gap fill at open | V2 + no gap-through excess | V3 + no break-spanning trades |
|---|---|---|---|---|---|---|
| NQ_1m_NQL | 0.558 | 0.002 | -0.002 [-0.036, 0.032] | -0.001 [-0.038, 0.035] | 0.003 [-0.031, 0.038] | -0.000 [-0.035, 0.034] |
| NQ_5m_NQL | 0.665 | 0.008 | -0.016 [-0.111, 0.074] | -0.015 [-0.108, 0.070] | -0.015 [-0.108, 0.074] | -0.009 [-0.106, 0.075] |
| NQ_15m_NQL | 0.688 | 0.028 | 0.151 [0.021, 0.294] | 0.149 [0.013, 0.290] | 0.144 [0.018, 0.283] | 0.145 [0.014, 0.287] |
| NQ_1h_NQL | 0.793 | 0.118 | -0.065 [-0.290, 0.150] | -0.066 [-0.288, 0.153] | -0.082 [-0.294, 0.130] | -0.075 [-0.327, 0.199] |
| ES_1h_C1H | 0.750 | 0.117 | -0.101 [-0.656, 0.103] | -0.101 [-0.653, 0.119] | -0.283 [-0.651, -0.026] | -0.323 [-0.814, 0.012] |
| YM_1h_C1H | 0.801 | 0.121 | 0.418 [0.021, 0.565] | 0.418 [-0.004, 0.571] | 0.302 [-0.057, 0.480] | 0.265 [-0.156, 0.454] |
| RTY_1h_C1H | 0.734 | 0.115 | 0.105 [-0.203, 0.381] | 0.105 [-0.204, 0.398] | 0.105 [-0.172, 0.390] | 0.049 [-0.281, 0.334] |
| ES_5m_C1M | 0.636 | 0.004 | -0.188 [-0.464, 0.094] | -0.186 [-0.453, 0.106] | -0.186 [-0.471, 0.099] | -0.199 [-0.482, 0.093] |
| ES_15m_C1M | 0.721 | 0.012 | 0.276 [0.044, 0.464] | 0.276 [0.037, 0.460] | 0.276 [0.029, 0.462] | 0.247 [0.007, 0.423] |
| YM_5m_C1M | 0.660 | 0.008 | -0.133 [-0.397, 0.162] | -0.133 [-0.411, 0.150] | -0.133 [-0.400, 0.159] | -0.147 [-0.418, 0.151] |
| YM_15m_C1M | 0.675 | 0.018 | -0.110 [-0.444, 0.438] | -0.076 [-0.415, 0.493] | -0.076 [-0.424, 0.503] | -0.152 [-0.493, 0.409] |
| RTY_5m_C1M | 0.675 | 0.008 | 0.270 [-0.029, 0.541] | 0.270 [-0.036, 0.522] | 0.270 [-0.042, 0.528] | 0.263 [-0.049, 0.536] |
| RTY_15m_C1M | 0.699 | 0.013 | 0.205 [-0.012, 0.504] | 0.205 [-0.023, 0.512] | 0.205 [-0.012, 0.512] | 0.193 [-0.049, 0.493] |
| CL_5m_C1M | 0.757 | 0.000 | 0.277 [0.083, 0.463] | 0.277 [0.084, 0.454] | 0.273 [0.087, 0.458] | 0.273 [0.081, 0.461] |
| CL_15m_C1M | 0.735 | 0.000 | 0.385 [0.154, 0.521] | 0.385 [0.158, 0.522] | 0.385 [0.156, 0.519] | 0.385 [0.151, 0.522] |
| GC_5m_C1M | 0.757 | 0.012 | 0.098 [-0.100, 0.289] | 0.089 [-0.097, 0.293] | 0.084 [-0.094, 0.291] | 0.099 [-0.101, 0.298] |
| GC_15m_C1M | 0.818 | 0.042 | 0.422 [0.134, 0.729] | 0.426 [0.130, 0.717] | 0.422 [0.140, 0.743] | 0.401 [0.141, 0.728] |
| BTC_1h_BTC1H | 0.568 | 0.000 | 0.001 [-0.125, 0.133] | 0.001 [-0.121, 0.132] | 0.001 [-0.119, 0.127] | 0.001 [-0.122, 0.133] |

- The gross gap is ≈ 0 in the large samples (NQ 1m, NQ 5m, BTC 1h).
- Where it is positive (NQ 15m, ES 15m, CL 5m/15m, GC 15m, YM 1h), **none of the fill conventions explains it**: V1-V3 change it by < 0.05R except YM 1h (0.42 → 0.27).
- On ES 1h the opposite holds: removing the gap-through excess (V2) moves the gross gap from −0.10 to −0.28, because on 1h weekend gaps hit tight stops hardest.
- So tight-stop random entries also did worse gross in these smaller samples, mostly one correlated quarter (2026 Q1) of CME data. Possible causes are short-horizon reversal around swing levels or sampling noise. Not tested further; this is not a pre-registered claim.

**T3d. OOS mean R_net vs the zero-edge drag −c/(S_e + c) by CRR quintile** (P0, BASE; cell = "median CRR: realised R_net / predicted drag"):

| Dataset | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| NQ_1m_NQL | 0.022: -0.030 / -0.021 | 0.047: -0.060 / -0.045 | 0.079: -0.079 / -0.075 | 0.140: -0.133 / -0.125 | 0.312: -0.266 / -0.278 |
| NQ_5m_NQL | 0.009: -0.013 / -0.009 | 0.020: -0.053 / -0.020 | 0.035: -0.031 / -0.034 | 0.060: -0.074 / -0.059 | 0.142: -0.064 / -0.161 |
| NQ_15m_NQL | 0.005: 0.023 / -0.005 | 0.011: 0.034 / -0.011 | 0.018: -0.053 / -0.018 | 0.031: -0.029 / -0.032 | 0.077: -0.203 / -0.090 |
| NQ_1h_NQL | 0.002: -0.044 / -0.002 | 0.004: -0.049 / -0.004 | 0.007: 0.052 / -0.008 | 0.013: 0.017 / -0.013 | 0.028: -0.120 / -0.035 |
| ES_1h_C1H | 0.006: -0.007 / -0.006 | 0.012: -0.043 / -0.012 | 0.021: -0.079 / -0.021 | 0.032: 0.238 / -0.032 | 0.065: -0.382 / -0.080 |
| YM_1h_C1H | 0.005: 0.059 / -0.005 | 0.009: -0.064 / -0.009 | 0.015: -0.153 / -0.015 | 0.026: -0.298 / -0.026 | 0.059: -0.530 / -0.070 |
| RTY_1h_C1H | 0.006: -0.105 / -0.006 | 0.012: 0.015 / -0.012 | 0.021: -0.213 / -0.020 | 0.033: 0.284 / -0.033 | 0.073: -0.427 / -0.077 |
| ES_5m_C1M | 0.021: 0.045 / -0.021 | 0.039: -0.089 / -0.038 | 0.072: 0.064 / -0.067 | 0.112: -0.254 / -0.106 | 0.273: -0.013 / -0.236 |
| ES_15m_C1M | 0.011: 0.109 / -0.011 | 0.024: -0.115 / -0.023 | 0.040: -0.056 / -0.038 | 0.067: 0.071 / -0.064 | 0.164: -0.699 / -0.167 |
| YM_5m_C1M | 0.015: 0.045 / -0.015 | 0.032: -0.008 / -0.031 | 0.050: -0.281 / -0.048 | 0.085: 0.107 / -0.081 | 0.231: -0.016 / -0.204 |
| YM_15m_C1M | 0.008: -0.015 / -0.008 | 0.015: -0.063 / -0.015 | 0.026: 0.012 / -0.025 | 0.041: -0.126 / -0.044 | 0.103: -0.118 / -0.118 |
| RTY_5m_C1M | 0.018: 0.054 / -0.018 | 0.037: -0.060 / -0.035 | 0.059: -0.126 / -0.058 | 0.108: -0.184 / -0.099 | 0.243: -0.278 / -0.243 |
| RTY_15m_C1M | 0.012: -0.082 / -0.011 | 0.020: -0.091 / -0.020 | 0.033: -0.110 / -0.033 | 0.054: 0.088 / -0.052 | 0.102: -0.324 / -0.109 |
| CL_5m_C1M | 0.013: 0.014 / -0.012 | 0.024: -0.025 / -0.023 | 0.035: -0.021 / -0.035 | 0.061: -0.031 / -0.058 | 0.131: -0.438 / -0.150 |
| CL_15m_C1M | 0.007: -0.020 / -0.007 | 0.012: 0.089 / -0.012 | 0.018: 0.024 / -0.018 | 0.032: 0.001 / -0.031 | 0.070: -0.706 / -0.083 |
| GC_5m_C1M | 0.007: -0.048 / -0.007 | 0.012: -0.129 / -0.012 | 0.019: 0.102 / -0.019 | 0.031: -0.115 / -0.031 | 0.071: -0.200 / -0.093 |
| GC_15m_C1M | 0.003: -0.042 / -0.004 | 0.008: -0.051 / -0.008 | 0.012: -0.094 / -0.012 | 0.019: -0.237 / -0.020 | 0.040: -0.381 / -0.058 |
| BTC_1h_BTC1H | 0.034: -0.039 / -0.032 | 0.068: -0.127 / -0.064 | 0.110: -0.077 / -0.100 | 0.185: -0.206 / -0.159 | 0.425: -0.270 / -0.341 |

- In the largest cell (NQ 1m, n ≈ 6,570 per quintile) realised R_net follows the drag within 0.015R in every quintile.
- BTC 1h (n ≈ 505 per quintile) follows it within ≈ 0.07R.
- Smaller cells scatter around it, with the top quintile usually the worst (ES 1h Q5 −0.38, CL 5m Q5 −0.44, RTY 5m Q5 −0.28).

#### B3.4 Confirmation of the replacement gate on unused data (A10, pre-registered after B3.1)

**T3e. P0 trades on CME 2026 1m data** (NQ primary; never used in Part 3). Repaired guard; CRR bands fixed in advance (OK < 0.05, POOR ≥ 0.10). Residual u = R_net + c/(S_e + c) (0 means the drag fully explains R_net).

| Cell | n trades | n OK/MARG/POOR | R_net OK | R_net POOR | **d POOR−OK** [95% CI] | drag OK / POOR | residual u OK [CI] | residual u POOR [CI] | R_net TQ bottom / top |
|---|---|---|---|---|---|---|---|---|---|
| NQ 1m (primary) | 6554 | 3148/1660/1746 | -0.036 | -0.144 | **-0.108** [-0.189, -0.025] | -0.027 / -0.184 | -0.009 [-0.032, 0.014] | 0.040 [-0.036, 0.123] | -0.072 / -0.121 |
| MNQ 1m (primary) | 6554 | 1759/1849/2946 | -0.040 | -0.175 | **-0.136** [-0.188, -0.081] | -0.030 / -0.205 | -0.009 [-0.034, 0.015] | 0.030 [-0.016, 0.077] | -0.105 / -0.184 |
| NQ 5m (primary) | 1286 | 1005/170/111 | -0.086 | -0.255 | **-0.168** [-0.520, 0.128] | -0.019 / -0.165 | -0.067 [-0.120, -0.017] | -0.089 [-0.440, 0.207] | 0.011 / -0.250 |
| MNQ 5m (primary) | 1286 | 773/288/225 | -0.048 | -0.301 | **-0.254** [-0.468, -0.054] | -0.023 / -0.179 | -0.025 [-0.077, 0.023] | -0.123 [-0.330, 0.064] | 0.006 / -0.281 |
| NQ 15m (primary) | 431 | 402/19/10 | 0.023 | -0.429 | not evaluable (<30 POOR) | -0.013 / -0.139 | 0.036 [-0.066, 0.142] | -0.290 [-0.290, -0.290] | -0.017 / -0.291 |
| MNQ 15m (primary) | 431 | 361/52/18 | 0.004 | -0.702 | not evaluable (<30 POOR) | -0.018 / -0.173 | 0.021 [-0.076, 0.114] | -0.528 [-0.846, -0.309] | 0.008 / -0.296 |
| ES 1m (secondary) | 6529 | 659/1420/4450 | -0.011 | -0.232 | **-0.221** [-0.262, -0.179] | -0.034 / -0.212 | 0.023 [-0.012, 0.056] | -0.021 [-0.045, 0.004] | -0.128 / -0.236 |
| MES 1m (secondary) | 6529 | 309/951/5269 | -0.014 | -0.261 | **-0.248** [-0.290, -0.198] | -0.035 / -0.244 | 0.021 [-0.023, 0.060] | -0.017 [-0.038, 0.004] | -0.194 / -0.271 |
| YM 1m (secondary) | 6414 | 1062/1543/3809 | -0.033 | -0.200 | **-0.167** [-0.213, -0.120] | -0.032 / -0.220 | -0.001 [-0.033, 0.031] | 0.020 [-0.012, 0.054] | -0.128 / -0.145 |
| RTY 1m (secondary) | 6349 | 738/1265/4346 | -0.025 | -0.209 | **-0.184** [-0.227, -0.138] | -0.032 / -0.231 | 0.007 [-0.026, 0.039] | 0.022 [-0.007, 0.051] | -0.135 / -0.144 |
| CL 1m (secondary) | 6332 | 956/1289/4087 | -0.046 | -0.233 | **-0.187** [-0.227, -0.146] | -0.031 / -0.228 | -0.015 [-0.045, 0.014] | -0.005 [-0.031, 0.020] | -0.079 / -0.165 |
| GC 1m (secondary) | 5159 | 2681/1258/1220 | -0.026 | -0.200 | **-0.173** [-0.279, -0.056] | -0.026 / -0.183 | -0.000 [-0.026, 0.027] | -0.017 [-0.121, 0.098] | -0.023 / -0.118 |

- **H3e decision: NOT SUPPORTED** (1 of 3 NQ cells; the rule needed 2).
  - The direction is the same in every evaluable cell, and in the non-evaluable NQ 15m cell (POOR −0.43 vs OK +0.02, n = 10).
  - It is significant in NQ 1m, MNQ 1m, MNQ 5m and all six secondary 1m cells (ES, MES, YM, RTY, CL, GC: −0.17 to −0.25R).
  - The secondary cells cover the same quarter as the Part 3 C1M cells at another timeframe, so they are not independent confirmation.
- **H3f: partly calibrated.** NQ 1m residuals ≈ 0 in all bands. NQ 5m OK band −0.067R [−0.120, −0.017] (a gross loss beyond the drag in a 1,005-trade sample).
- **TQ on the same new data ranks backwards again:** R_net of the bottom TQ tercile is higher than the top in 12 of 12 rows.
  - **[R10 2026-12-04, leakage]** This record computes EM with the median MFE/ATR of the *full* 2026 sample (`tq_note` in `h3e_confirmation.csv`), a look-ahead in a descriptive column. With m taken only from windows that end before the 60% cut, or with the 1.4 prior, the bottom tercile is still higher in 12 of 12 rows (`results/r10/r10c_a10tq.txt`). H3e itself uses no EM.
- **Honest summary:** the cost-to-risk gate points the right way wherever there are enough tight-stop trades to measure, and its expected size is arithmetic (−c/(S + c)). Its primary pre-registered confirmation still failed on power. It is adopted as a **documented-arithmetic gate with partial empirical confirmation**, not as a validated predictor.

### B4. Part 4: gaps, events and stops (A8)

**T4. Session-break gaps** (holiday breaks are in `results/p4_gap_summary.csv`):
- size in ticks, in ATR14 of the 1h series at the pre-gap bar, and as a share of the daily ATR14;
- "roll(guard)" rows are the registered guard bars, reported separately and never counted as market gaps;
- caveat: **the CL 10σ guard also catches large genuine CL reopen gaps** (31 CL weekend gaps against 50 for the equity indices over a similar span), so the CL figures understate CL gap risk.

| Data | Break | n | period | |gap| ticks p50/p90 | |gap| ATR1h p50/p90 | |gap| / daily ATR p50 | ≥1 tick | ≥0.25 ATR1h | ≥0.5 | ≥1 |
|---|---|---|---|---|---|---|---|---|---|---|
| C1H CL 1h | daily | 149 | 2025-06-09..2026-04-15 | 3/19 | 0.08/0.21 | 0.014 | 0.79 | 0.06 | 0.03 | 0.01 |
| C1H CL 1h | roll(guard) | 10 | 2025-06-13..2026-04-10 | 371/681 | 2.86/13.45 | 0.768 | 1.00 | 1.00 | 0.90 | 0.70 |
| C1H CL 1h | weekend | 31 | 2025-06-06..2026-03-27 | 12/142 | 0.42/1.27 | 0.079 | 1.00 | 0.68 | 0.42 | 0.26 |
| C1H ES 1h | daily | 207 | 2025-03-31..2026-04-15 | 5/24 | 0.08/0.30 | 0.014 | 0.93 | 0.14 | 0.04 | 0.00 |
| C1H ES 1h | roll(guard) | 3 | 2025-06-06..2026-03-13 | 138/208 | 1.37/2.76 | 0.317 | 1.00 | 1.00 | 0.67 | 0.67 |
| C1H ES 1h | weekend | 50 | 2025-03-28..2026-04-10 | 50/250 | 0.64/3.06 | 0.135 | 1.00 | 0.82 | 0.58 | 0.34 |
| C1H NQ 1h | daily | 206 | 2025-03-31..2026-04-15 | 21/112 | 0.07/0.32 | 0.014 | 0.95 | 0.13 | 0.04 | 0.02 |
| C1H NQ 1h | roll(guard) | 3 | 2025-06-06..2026-03-13 | 944/1023 | 2.71/3.13 | 0.565 | 1.00 | 1.00 | 1.00 | 1.00 |
| C1H NQ 1h | weekend | 50 | 2025-03-28..2026-04-10 | 170/1099 | 0.49/2.85 | 0.090 | 0.98 | 0.74 | 0.48 | 0.34 |
| C1H RTY 1h | daily | 207 | 2025-03-31..2026-04-15 | 7/27 | 0.08/0.25 | 0.015 | 0.87 | 0.10 | 0.03 | 0.01 |
| C1H RTY 1h | roll(guard) | 3 | 2025-06-06..2026-03-13 | 168/193 | 2.17/2.26 | 0.387 | 1.00 | 1.00 | 1.00 | 0.67 |
| C1H RTY 1h | weekend | 50 | 2025-03-28..2026-04-10 | 42/312 | 0.42/2.99 | 0.082 | 0.96 | 0.66 | 0.46 | 0.32 |
| C1H YM 1h | daily | 207 | 2025-03-31..2026-04-15 | 11/38 | 0.09/0.29 | 0.017 | 0.96 | 0.14 | 0.04 | 0.02 |
| C1H YM 1h | roll(guard) | 3 | 2025-06-06..2026-03-13 | 296/325 | 2.73/2.97 | 0.473 | 1.00 | 1.00 | 1.00 | 1.00 |
| C1H YM 1h | weekend | 50 | 2025-03-28..2026-04-10 | 58/372 | 0.45/2.74 | 0.078 | 0.98 | 0.66 | 0.46 | 0.30 |
| C1M CL 5m | daily | 45 | 2026-01-21..2026-04-15 | 6/29 | 0.06/0.19 | 0.018 | 0.84 | 0.02 | 0.00 | 0.00 |
| C1M CL 5m | roll(guard) | 12 | 2026-01-30..2026-04-10 | 153/614 | 1.09/4.57 | 0.213 | 1.00 | 1.00 | 0.92 | 0.58 |
| C1M CL 5m | weekend | 2 | 2026-01-23..2026-02-13 | 20/32 | 0.57/0.88 | 0.165 | 1.00 | 0.50 | 0.50 | 0.00 |
| C1M ES 5m | daily | 48 | 2026-01-21..2026-04-15 | 7/24 | 0.08/0.28 | 0.012 | 0.96 | 0.12 | 0.04 | 0.00 |
| C1M ES 5m | roll(guard) | 1 | 2026-03-13..2026-03-13 | 138/138 | 1.37/1.37 | 0.313 | 1.00 | 1.00 | 1.00 | 1.00 |
| C1M ES 5m | weekend | 11 | 2026-01-23..2026-04-10 | 91/314 | 0.90/3.04 | 0.142 | 1.00 | 1.00 | 0.82 | 0.45 |
| C1M GC 1h | daily | 37 | 2026-01-27..2026-04-14 | 20/72 | 0.05/0.19 | 0.011 | 1.00 | 0.03 | 0.00 | 0.00 |
| C1M GC 1h | roll(guard) | 7 | 2026-01-30..2026-04-13 | 1187/1678 | 3.47/7.34 | 0.639 | 1.00 | 1.00 | 1.00 | 1.00 |
| C1M GC 1h | weekend | 7 | 2026-02-06..2026-03-27 | 69/143 | 0.20/0.47 | 0.036 | 1.00 | 0.43 | 0.14 | 0.00 |
| NQL NQ 1h | daily | 582 | 2023-01-03..2025-12-11 | 15/86 | 0.07/0.27 | 0.013 | 0.95 | 0.12 | 0.04 | 0.01 |
| NQL NQ 1h | weekend | 149 | 2023-01-06..2025-12-05 | 52/362 | 0.22/1.33 | 0.040 | 0.99 | 0.45 | 0.26 | 0.13 |
| NQL NQ 5m | daily | 585 | 2022-12-27..2025-12-11 | 15/86 | 0.07/0.27 | 0.013 | 0.95 | 0.11 | 0.04 | 0.01 |
| NQL NQ 5m | weekend | 149 | 2023-01-06..2025-12-05 | 52/362 | 0.22/1.33 | 0.040 | 0.99 | 0.45 | 0.26 | 0.13 |

**T4b. Gap-through of the primary structural stop set at the pre-gap bar** (hypothetical long and short held through the break), against all ordinary consecutive bars.
- Caveat: the YM and RTY "ordinary bar" gap-throughs on C1H are mostly the interleaved-contract defects that the registered guard misses (E2 deviation D2; E12 D1). On clean series (NQL, C1H NQ/ES) the ordinary-bar rate is 0-0.0002.

| Data | Bar type | positions | gap-throughs | P(open beyond stop) [Wilson 95%] | excess beyond stop (R) median / mean |
|---|---|---|---|---|---|
| NQL NQ 1h | ordinary bar | 31160 | 0 | 0.0000 [0.0000, 0.0001] | – / – |
| C1H NQ 1h | ordinary bar | 11010 | 0 | 0.0000 [-0.0000, 0.0003] | – / – |
| C1H ES 1h | ordinary bar | 11074 | 0 | 0.0000 [0.0000, 0.0003] | – / – |
| C1H YM 1h | ordinary bar | 11180 | 21 | 0.0019 [0.0012, 0.0029] | 0.53 / 1.38 |
| C1H RTY 1h | ordinary bar | 11181 | 12 | 0.0011 [0.0006, 0.0019] | 0.40 / 0.92 |
| C1H CL 1h | ordinary bar | 7972 | 3 | 0.0004 [0.0001, 0.0011] | 0.22 / 1.48 |
| C1M GC 1h | ordinary bar | 1955 | 2 | 0.0010 [0.0003, 0.0037] | 1.62 / 1.62 |
| NQL NQ 5m | ordinary bar | 391856 | 59 | 0.0002 [0.0001, 0.0002] | 0.13 / 0.24 |
| C1M ES 5m | ordinary bar | 31166 | 0 | 0.0000 [0.0000, 0.0001] | – / – |
| C1M CL 5m | ordinary bar | 31088 | 9 | 0.0003 [0.0002, 0.0006] | 0.25 / 0.24 |
| C1H CL 1h | daily | 281 | 0 | 0.0000 [-0.0000, 0.0135] | – / – |
| C1H CL 1h | roll(guard) | 19 | 6 | 0.3158 [0.1536, 0.5399] | 7.49 / 6.00 |
| C1H CL 1h | weekend | 60 | 1 | 0.0167 [0.0029, 0.0886] | 1.30 / 1.30 |
| C1H ES 1h | daily | 381 | 6 | 0.0157 [0.0072, 0.0339] | 0.85 / 1.09 |
| C1H ES 1h | roll(guard) | 6 | 0 | 0.0000 [0.0000, 0.3903] | – / – |
| C1H ES 1h | weekend | 92 | 13 | 0.1413 [0.0845, 0.2269] | 1.58 / 2.18 |
| C1H NQ 1h | daily | 380 | 4 | 0.0105 [0.0041, 0.0267] | 0.63 / 0.95 |
| C1H NQ 1h | roll(guard) | 6 | 1 | 0.1667 [0.0301, 0.5635] | 0.78 / 0.78 |
| C1H NQ 1h | weekend | 91 | 15 | 0.1648 [0.1025, 0.2543] | 1.23 / 1.45 |
| C1H RTY 1h | daily | 377 | 2 | 0.0053 [0.0015, 0.0191] | 2.12 / 2.12 |
| C1H RTY 1h | roll(guard) | 6 | 1 | 0.1667 [0.0301, 0.5635] | 6.51 / 6.51 |
| C1H RTY 1h | weekend | 99 | 15 | 0.1515 [0.0940, 0.2350] | 1.26 / 1.44 |
| C1H YM 1h | daily | 387 | 5 | 0.0129 [0.0055, 0.0299] | 0.55 / 0.78 |
| C1H YM 1h | roll(guard) | 6 | 1 | 0.1667 [0.0301, 0.5635] | 0.90 / 0.90 |
| C1H YM 1h | weekend | 94 | 12 | 0.1277 [0.0746, 0.2100] | 0.92 / 1.37 |
| C1M CL 5m | daily | 89 | 5 | 0.0562 [0.0242, 0.1249] | 0.40 / 0.38 |
| C1M CL 5m | roll(guard) | 24 | 11 | 0.4583 [0.2789, 0.6492] | 9.82 / 14.66 |
| C1M CL 5m | weekend | 4 | 1 | 0.2500 [0.0456, 0.6994] | 4.00 / 4.00 |
| C1M ES 5m | daily | 94 | 3 | 0.0319 [0.0109, 0.0897] | 1.11 / 0.91 |
| C1M ES 5m | roll(guard) | 1 | 1 | 1.0000 [0.2065, 1.0000] | 1.81 / 1.81 |
| C1M ES 5m | weekend | 22 | 9 | 0.4091 [0.2326, 0.6127] | 4.11 / 4.94 |
| C1M GC 1h | daily | 68 | 0 | 0.0000 [0.0000, 0.0535] | – / – |
| C1M GC 1h | roll(guard) | 11 | 3 | 0.2727 [0.0975, 0.5656] | 0.39 / 0.34 |
| C1M GC 1h | weekend | 12 | 3 | 0.2500 [0.0889, 0.5323] | 0.50 / 0.93 |
| NQL NQ 1h | daily | 1047 | 8 | 0.0076 [0.0039, 0.0150] | 0.57 / 0.81 |
| NQL NQ 1h | weekend | 271 | 10 | 0.0369 [0.0202, 0.0666] | 1.29 / 1.98 |
| NQL NQ 5m | daily | 1148 | 58 | 0.0505 [0.0393, 0.0648] | 0.69 / 1.63 |
| NQL NQ 5m | weekend | 291 | 53 | 0.1821 [0.1420, 0.2305] | 2.31 / 4.66 |

**T4c. RTH-session gaps** (O 09:30 minus the last close before 16:00 of the previous weekday), which matter for RTH-only charts. The fixed-stop columns assume a random-direction position with a stop 1 ATR1h away.

| Data | n | period | |gap| ATR1h p50/p90 | ≥0.5 ATR1h | ≥1 | ≥2 | P(through) 1-ATR1h stop, random dir | excess R median (1 ATR1h stop) |
|---|---|---|---|---|---|---|---|---|
| C1M ES | 58 | 2026-01-21..2026-04-15 | 1.41/3.36 | 0.88 | 0.69 | 0.33 | 0.345 | 0.89 |
| C1M NQ | 58 | 2026-01-21..2026-04-15 | 1.32/3.45 | 0.88 | 0.64 | 0.36 | 0.319 | 1.10 |
| C1M RTY | 58 | 2026-01-21..2026-04-15 | 1.65/3.26 | 0.84 | 0.74 | 0.36 | 0.371 | 1.00 |
| C1M YM | 58 | 2026-01-21..2026-04-15 | 1.68/3.85 | 0.84 | 0.74 | 0.41 | 0.371 | 1.35 |
| NQL NQ | 732 | 2022-12-28..2025-12-11 | 1.49/3.98 | 0.80 | 0.65 | 0.39 | 0.325 | 1.27 |

**T4d. Scheduled events on 1m data.**
- FOMC: 24 decision days 2023-2025 at 14:00 ET, NQL only (no 2026 dates were used, A9).
- 08:30 ET: first Friday (NFP proxy, labelled proxy), Thursday (jobless claims), and all weekdays.
- "ratio vs other days": mean 1m true range in [t, t + 5 min) on event days ÷ the same clock window on the control days (non-event weekdays; for Thursday, Mon-Wed). Day-level bootstrap CI.
- Stop test: the primary 5m swing stop at the bar that closes at the release time, both directions; a hit within 30 minutes on 1m bars; the excess beyond the stop on the breach bar (an upper bound on stop slippage).

| Data | Event | event days | TR [t,t+5) ticks | ratio vs other days [95% CI] | ratio vs same-day 08:00-08:29 (or 13:00-13:29) median | P(5m stop hit ≤30 min) event [CI] | control | excess beyond stop, R median event / control | excess ticks median / p90 (event) |
|---|---|---|---|---|---|---|---|---|---|
| NQL NQ | FOMC 14:00 | 24 | 158.7 | 3.66 [3.16, 4.27] | 5.34 | 0.69 [0.55, 0.80] | 0.28 [0.25, 0.30] | 1.26 / 0.18 | 94 / 171 |
| NQL NQ | 08:30 first Friday (NFP proxy) | 36 | 145.8 | 2.69 [2.12, 3.26] | 6.44 | 0.68 [0.56, 0.78] | 0.45 [0.42, 0.47] | 1.56 / 0.36 | 133 / 374 |
| NQL NQ | 08:30 Thursday (claims) | 155 | 76.3 | 1.70 [1.47, 1.96] | 2.81 | 0.57 [0.52, 0.63] | 0.41 [0.37, 0.44] | 0.52 / 0.31 | 32 / 152 |
| NQL NQ | 08:30 all weekdays | 765 | 58.5 | – | 1.45 | 0.46 [0.43, 0.48] | – | 0.40 / – | 17 / 184 |
| C1M ES | 08:30 first Friday (NFP proxy) | 3 | 42.7 | 2.72 [1.02, 4.48] | 5.31 | 0.67 [0.30, 0.90] | 0.35 [0.26, 0.44] | 0.88 / 0.19 | 41 / 88 |
| C1M ES | 08:30 Thursday (claims) | 12 | 15.3 | 1.09 [0.79, 1.48] | 1.67 | 0.41 [0.23, 0.61] | 0.33 [0.24, 0.45] | 0.23 / 0.14 | 4 / 13 |
| C1M ES | 08:30 all weekdays | 61 | 17.0 | – | 1.40 | 0.36 [0.28, 0.45] | – | 0.23 / – | 7 / 53 |
| C1M NQ | 08:30 first Friday (NFP proxy) | 3 | 186.0 | 2.61 [1.27, 4.39] | 4.58 | 0.67 [0.30, 0.90] | 0.44 [0.35, 0.53] | 0.99 / 0.20 | 170 / 266 |
| C1M NQ | 08:30 Thursday (claims) | 12 | 70.2 | 1.15 [0.83, 1.56] | 1.60 | 0.48 [0.29, 0.67] | 0.44 [0.33, 0.55] | 0.13 / 0.23 | 16 / 45 |
| C1M NQ | 08:30 all weekdays | 61 | 77.0 | – | 1.33 | 0.45 [0.36, 0.54] | – | 0.24 / – | 22 / 150 |
| C1M YM | 08:30 first Friday (NFP proxy) | 3 | 64.8 | 2.82 [0.79, 4.55] | 5.43 | 0.67 [0.30, 0.90] | 0.34 [0.25, 0.43] | 1.25 / 0.18 | 73 / 167 |
| C1M YM | 08:30 Thursday (claims) | 12 | 21.2 | 0.99 [0.73, 1.32] | 1.51 | 0.32 [0.16, 0.53] | 0.33 [0.24, 0.45] | 0.11 / 0.17 | 7 / 9 |
| C1M YM | 08:30 all weekdays | 61 | 25.0 | – | 1.30 | 0.35 [0.27, 0.44] | – | 0.23 / – | 8 / 94 |
| C1M RTY | 08:30 first Friday (NFP proxy) | 3 | 66.7 | 2.99 [0.66, 4.88] | 6.80 | 0.60 [0.23, 0.88] | 0.29 [0.21, 0.38] | 1.47 / 0.36 | 130 / 170 |
| C1M RTY | 08:30 Thursday (claims) | 12 | 19.2 | 0.98 [0.71, 1.32] | 1.48 | 0.35 [0.19, 0.55] | 0.27 [0.18, 0.39] | 0.36 / 0.36 | 4 / 16 |
| C1M RTY | 08:30 all weekdays | 61 | 24.5 | – | 1.24 | 0.30 [0.22, 0.39] | – | 0.39 / – | 7 / 106 |
| C1M GC | 08:30 first Friday (NFP proxy) | 2 | 128.7 | – | 2.42 | 0.33 [0.06, 0.79] | 0.37 [0.28, 0.48] | 1.94 / 0.34 | 270 / 270 |
| C1M GC | 08:30 Thursday (claims) | 11 | 60.9 | 0.89 [0.59, 1.33] | 1.19 | 0.47 [0.27, 0.68] | 0.37 [0.26, 0.50] | 0.66 / 0.17 | 32 / 78 |
| C1M GC | 08:30 all weekdays | 52 | 69.8 | – | 1.11 | 0.37 [0.28, 0.47] | – | 0.36 / – | 28 / 135 |
| C1M CL | 08:30 first Friday (NFP proxy) | 2 | 17.1 | – | 1.10 | 0.75 [0.30, 0.95] | 0.32 [0.24, 0.41] | 0.56 / 0.15 | 9 / 21 |
| C1M CL | 08:30 Thursday (claims) | 12 | 15.3 | 1.05 [0.61, 1.64] | 1.09 | 0.33 [0.17, 0.55] | 0.29 [0.20, 0.41] | 0.07 / 0.18 | 1 / 7 |
| C1M CL | 08:30 all weekdays | 60 | 14.3 | – | 0.98 | 0.34 [0.25, 0.43] | – | 0.15 / – | 3 / 26 |

**T4e. Decay** (descriptive, not pre-registered): the median ratio of 1m true range at each offset from the release to the same day's baseline (08:00-08:29 for 08:30 events, 13:00-13:29 for FOMC), NQ 2022-25.
- For the 08:30 rows, the jump at +60 min is the 09:30 cash open, not the release.

| Event (NQ 2022-25) | -1 min | +0 min | +1 min | +5 min | +10 min | +15 min | +30 min | +45 min | +60 min | +90 min | +120 min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FOMC 14:00 | 1.54 | 10.04 | 6.12 | 4.50 | 3.02 | 2.27 | 2.78 | 4.35 | 4.16 | 3.01 | 2.71 |
| 08:30 first Friday (NFP proxy) | 1.74 | 14.83 | 4.72 | 2.96 | 2.58 | 2.01 | 1.88 | 1.21 | 4.78 | 4.87 | 3.17 |
| 08:30 Thursday (claims) | 1.04 | 4.94 | 2.58 | 1.87 | 1.53 | 1.39 | 1.50 | 1.17 | 4.50 | 3.63 | 2.46 |
| 08:30 all weekdays | 0.96 | 1.92 | 1.61 | 1.31 | 1.26 | 1.24 | 1.39 | 1.13 | 4.59 | 3.92 | 2.64 |

- **Weekend gaps** are the main gap risk for intraday stops:
  - E-minis 1h, 2025-26: median |gap| 0.42-0.64 ATR1h; ≥ 1 ATR1h on 30-34% of weekends.
  - NQ 2023-25: median 0.22 ATR1h; ≥ 1 ATR1h on 13%.
  - A structural 1h stop held over the weekend was gapped through on 13-16% of weekends (2025-26) and 3.7% (NQ 2023-25). A structural 5m stop was gapped through on 18-41%. Median overshoot 0.9-1.6R (1h) and 2.3-4.1R (5m).
  - **[R10 correction]** These are rates per position (T4b counts long and short separately). Per weekend, one side's 1h stop was gapped through on 24-30% of weekends in 2025-26.
  - **[R10 note]** The two NQ sources agree on all 34 overlapping weekends (identical gaps and gap-throughs), so the 2023-25 vs 2025-26 difference is regime, not data: NQ weekends with a gap-through were 0 of 50 in 2023, 1 of 51 in 2024, 10 of 50 in 2025 and 7 of 14 in 2026 (`results/r10/gaps.txt`).
- **Daily halt:** median |gap| ≈ 0.08 ATR1h. Gapped through 0-1.6% of the time (1h stops) and 3-6% (5m stops).
- **RTH-only charts:** the overnight gap is ≥ 1 ATR1h on 64-74% of days. A 1-ATR1h stop on a random-direction position is gapped through on about a third of nights.
- **Events:**
  - FOMC 14:00: 3.7× [3.2, 4.3] the 1m range of other days in the first 5 minutes. Still ≥ 2.7× the pre-event baseline at +120 min (the press conference starts at +30).
  - First Friday 08:30: 2.7× [2.1, 3.3]. Decays below 1.5× at about +39 min.
  - Thursday 08:30: 1.7× [1.47, 1.96]. Below 1.5× at +11 min.
  - The all-weekday 08:30 slot is only 1.45× its same-day baseline (median).
  - Inside FOMC and NFP windows a 5m structural stop is hit within 30 minutes about 2/3 of the time, overshooting by a median 1.3-1.6R (94-133 NQ ticks; p90 171-374 ticks), against 0.2-0.4R on control days.
    - **[R10 correction]** "Overshoot" is the extreme of the breach bar beyond the stop, an upper bound on slippage. 27 of 33 FOMC hits and 37 of 47 first-Friday hits occur inside the release minute, and no breach bar opened beyond the stop. A 1m-resolution fill estimate is therefore 0 and the true slippage lies between 0 and these values. "2/3" is per position; per day, one side's stop was hit on 96% (FOMC) and 89% (first Friday) of days (`results/r10/events.txt`).
  - The 2026 CME 1m data has only 3 first Fridays, so its event CIs are wide.
  - **[R10 note]** The first-Friday proxy dilutes NFP. By the reviewer's recollection of the BLS calendar (not verifiable offline), 8 of the 36 first Fridays were not NFP release days: 2023-03-03, 2023-12-01, 2024-03-01, 2025-01-03, 2025-07-04, 2025-10-03, 2025-11-07 and 2025-12-05. On the 34 recalled actual dates the ratio is **3.50× [3.01, 4.04]** (proxy 2.69×), the per-position hit rate is 0.76 and the decay to < 1.5× is unchanged (+39 min). The 8 non-NFP first Fridays run at 0.57×. The tier-A design in C5 is unaffected.

---

## C. DELIVERABLES (design, for M22 Risk Assessment / M23 signal veto / doc 17)

### C1. The tradeability formula (replaces the registered TQ)

Inputs at the confirming bar t:
- c = round-trip cost in price units (C3);
- S = |entry − structural stop| (the primary swing stop, or the swept-level stop for sweep setups);
- D = |target − entry| (nearest DOL target);
- EM_H = ATR14 · m_h(H) (rolling per-hour median of completed windows; prior 1.4 until a slot has ≥ 20 windows).

| Quantity | Formula | Role | Evidence |
|---|---|---|---|
| **Cost-to-risk** | CRR = c / S | **The gate.** It is the expected zero-edge cost drag per trade in R: E₀[R_net] = −c/(S + c) = −CRR/(1 + CRR) | T3d (realised net R tracks it in large samples); H3d ρ(−CRR, R_net) > 0 in 23 of 25 cells; A10: POOR worse than OK in every evaluable cell, significant in 9 of 10 evaluable rows (primary decision rule missed on power) |
| Zero-edge drag shown to the user | drag_R = −c/(S + c) | Reason code, e.g. "COST −0.09R/trade" | arithmetic |
| Cost-to-move | CMR = c / EM_H | **Context**: how expensive this timeframe/session is. Used instead of CRR when there is no structural stop | T1-T1c; does **not** rank trades within a chart (ρ ≈ 0 in 22 of 25 cells) |
| Net R:R | RR_net = (D − c)/(S + c) | **Display only** | T2; never evidence (B3.2) |
| Net breakeven win rate | BE_net = (S + c)/(D + S) = (1 + CRR)/(1 + D/S) = 1/(1 + RR_net) | Display beside R:R | arithmetic (**[R10 2026-12-04]** the RR here is the gross D/S, not RR_net; wording clarified) |
| ~~TQ~~ | ~~(min(D, EM) − c)/(S + c)~~ | **Withdrawn**: ranks outcomes backwards (H3a reversed in 14 of 25 cells) | B3 |

**[R10 qualifier]**
- The gate's value is in R units, so it assumes risk-based sizing: with a fixed risk per trade, contracts scale with 1/S and the cost per trade in R is c/S. With a fixed number of contracts the expected zero-edge cost per trade is c whatever the stop, and the relevant ratio is CMR.
- Given E[R_gross] ≈ 0 (the A0 prior), the H3a reversal and the H3e direction follow largely from arithmetic, since R_net = R_gross·S_e/(S_e + c) − c/(S_e + c). Their empirical content is that tight stops show no offsetting gross edge.

State, worst reason wins, recomputed only at a confirming bar:
1. **INCOMPLETE (no cost model):** unknown symbol class and no manual costs. Show no CRR or CMR and say so.
2. **POOR (event):** inside a tier-A event window [e − pre, e + 15 min] (C5).
3. **POOR (cost/risk):** CRR ≥ 0.10.
4. **INCOMPLETE (no structural stop):** show CMR with its band and say "no structural stop".
5. **MARGINAL:** 0.05 ≤ CRR < 0.10, or inside a tier-B window, or inside the rest of a tier-A window, or a scheduled break inside the plan horizon (C5).
6. **OK:** CRR < 0.05.

**[R10 amendment, design only, not tested on data]**
- Test the event windows on the decision bar *and* the entry bar. Testing the decision bar alone rates OK a plan decided at the 13:55 close of a 5m chart that enters 5 minutes before a 14:00 release.
- Add "an event inside the plan horizon" to the MARGINAL reasons, as for scheduled breaks.
- Both are implemented in the revised sketch (R10.4).

Use:
- Tradeability is a **permission, never evidence of direction**. Good tradeability never raises a BUY/SELL score.
- BALANCED mode: POOR turns BUY/SELL into NEUTRAL, with the reason "cost/risk" or "event window".
- FAST mode: the signal stays, with a POOR warning.
- This is spec 16's "identify poor trade locations and conditions where expected movement is insufficient relative to execution costs" and spec 25's "when there is no good trade".

### C2. Thresholds (ratios) and where they sit (percentiles)

- **CRR bands** (absolute ratios, because the drag in R is absolute): OK < 0.05 (drag < 0.048R); MARGINAL 0.05-0.10; POOR ≥ 0.10 (drag ≥ 0.091R per trade).
  - The tested signals' gross edges are ≈ 0 (E2; B3.1), so a 0.09R drag has nothing to pay for it.
  - User inputs, defaults as stated.
- **CMR bands, derived from the CRR bands** (not separately tested): at the measured median structural stop S ≈ 1.9 ATR and m ≈ 1.4, CRR ≈ 0.74 · CMR. So OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135.
  - These replace doc 17's provisional 0.10/0.25, which were not derived from any risk unit.
- **Percentile view** (share of bars where the structural stop would be POOR at BASE cost, from T2):
  - E-mini 1m: 51% (NQ) to 80% (MES);
  - 5m: 22-49%;
  - 15m: 10-27%;
  - 1h: 2-14%;
  - GC: 24% / 7% / 2.5% / 0.2% (1m / 5m / 15m / 1h);
  - BTC with taker fees: 99% / 92% / 73% / 48%.
- **Relative (rolling-percentile) thresholds are not recommended.** A chart where every bar is expensive should not be told that 80% of its bars are OK.

### C3. Per-instrument cost defaults (inputs, never hardcoded to one symbol)

Pine inputs (sketch: `apex/validation/python/experiments/E12_tradeability/m22_tradeability_sketch.pine`; static validator 0 errors / 0 warnings and pynescript parse OK; **not a TradingView compile**):
- **[R10]** The sketch was revised by R10 (R10.4) to match A5, C1 and C5.
- The revised file passes the validator with 0 errors and 0 warnings and parses as a whole file with pynescript.
- It runs in PineTS 0.13.1 on NQ 5m and passes the prefix and live repaint tests.
- Its structural stops equal E12's `sl_p3` on all 15,518 comparable bars.
- It is still not a TradingView compile.
- **[R10 fixes 2026-12-04]** (R10.4) Four defects reproduced in PineTS and fixed:
  - the thin-window multiplier applied to every symbol (BTC cost 13.75 bp instead of 12.5 bp at 16:00-18:00 ET), and the 17:00 ET halt flag to every futures symbol (712 of 1,500 bars on a EUREX test symbol). Both now apply to CME Globex prefixes only (C4 rule 7);
  - in Manual mode a non-futures symbol divided the per-side commission in account currency by its tick value (EURUSD cost 5.76 price units, about 500% of price). Non-futures symbols now use the % fee;
  - futures presets applied by `syminfo.root` alone, so a stock with root CL or ES (e.g. NYSE:CL) got CL futures costs (7.8-9.9% of price). Presets now need `syminfo.type == "futures"`;
  - "event risk unknown" ignored a list whose events are all in the past (C4 rule 6).
  - Also: a tier F (FOMC) with its own 120-minute MARGINAL tail, so FOMC and NFP can share one list (C5), and the CMR is labelled "EM prior" (C4 rule 5). The sketch's EM is the 1.4 prior only, not the per-hour median of C1.
- **[R10 pass 3 fix]** (R10.4c) The bar that closes at 17:00 ET (the last bar before the halt; 16:55 on 5m, 16:00 on 1h) did not count the halt in its horizon, although its plan is entered at the 18:00 reopen. In PineTS NQ 5m, 60 of 720 expected bars were unflagged. Fixed (`time_close > haltToday`): 720 of 720.
- cost source "Auto preset | Manual";
- scenario "LOW | BASE | STRESS";
- spread RT (ticks), slippage per side (ticks), commission and fees per side (account currency), fee per side (%) for percent-fee symbols;
- thin-window multiplier (default 1.5, assumption).

Tick value = `syminfo.mintick × syminfo.pointvalue`, so one formula serves every futures symbol:

c_ticks = s_RT·m + 2·ε·m + 2·F/TV,

with m = 1.5 in thin windows (CME 16:00-18:00 ET) and 1.0 otherwise.

| Preset (by `syminfo.root`) | Tick / TV | Comm. + fees per side | Spread RT | Slip per side | LOW / **BASE** / STRESS RT (ticks) | BASE $ per RT | Status |
|---|---|---|---|---|---|---|---|
| ES | 0.25 / $12.50 | $2.88 | 1.0 | 0.5 | 0.46 / **2.46** / 5.46 | $30.76 | fee [search-summary], spread/slip assumption |
| MES | 0.25 / $1.25 | $0.91 | 1.0 | 0.5 | 1.46 / **3.46** / 6.46 | $4.32 | same |
| NQ | 0.25 / $5.00 | $2.88 | 1.5 | 0.5 | 1.15 / **3.65** / 7.15 | $18.26 | same |
| MNQ | 0.25 / $0.50 | $0.91 | 1.5 | 0.5 | 3.64 / **6.14** / 9.64 | $3.07 | same |
| YM | 1.00 / $5.00 | $2.88 | 1.0 | 0.5 | 1.15 / **3.15** / 6.15 | $15.76 | same |
| RTY | 0.10 / $5.00 | $2.88 | 1.25 | 0.5 | 1.15 / **3.40** / 6.65 | $17.01 | same |
| GC | 0.10 / $10.00 | $3.15 | 1.5 | 0.5 | 0.63 / **3.13** / 6.63 | $31.30 | fee [search-summary: $6.20 RT on one Tradovate table; A3 $6.30] |
| CL | 0.01 / $10.00 | $3.00 | 1.0 | 0.5 | 0.60 / **2.60** / 5.60 | $26.00 | fee [search-summary: $6.00 RT] |
| BTC / crypto (percent fee) | % of price | 5 bp taker | 0.5 bp | 1 bp | 10 / **12.5** / 17 bp | – | fee level [unverified, general knowledge]. **[R10 2026-12-04]** 5 bp fits perpetual-futures base tiers; spot base tiers are higher (about 10 bp per side at the largest venue, general knowledge, unverified), so on spot the preset understates cost. The MBT 1m-15m rows use this model on CME Micro Bitcoin prices, whose per-contract fees differ (not checked) |
| Any other symbol | `syminfo` | Manual only | Manual | Manual | – | – | **INCOMPLETE** until the user enters costs |

- Every preset is labelled **ESTIMATED** until the user switches to Manual.
- The BTC STRESS value follows A3 exactly (spread × 2 = 1 bp + 2 × 3 bp + 10 bp = 17 bp). Doc 17 lists 16.5 bp; doc 17 should be corrected.
- Extensions for micros not in A3 (MYM, M2K, MGC, MCL), spot crypto, FX and stocks stay as doc 17 lists them [unverified].

### C4. The "incomplete estimate" rules (spec 16: "where necessary inputs are unavailable, label the estimate as incomplete")

1. **No cost model** (no preset for `syminfo.root` and Manual not chosen): every cost-based number is "n/a: enter costs". Never assume zero cost.
2. **Preset costs:** append "ESTIMATED". Spread and slippage are assumptions: no quote data exists in Pine, and bar-based spread estimators fail (R4a-T4).
3. **No structural stop** (4.5-6.4% of bars; up to half of 1m/5m sweep events): CRR, drag and R:R are INCOMPLETE. Show CMR with "no structural stop". For sweep setups use the swept-level stop.
4. **No DOL target** (0.5-5%): R:R and BE are INCOMPLETE. CRR is unaffected (it needs no target).
5. **EM warm-up** (an hour slot with < 20 completed windows): use the 1.4 prior and label "EM prior". Fewer than 100 bars of history: INCOMPLETE. Windows spanning a > 4 h break do not enter the medians.
6. **Event list empty or older than the chart's last bar:** "event risk unknown". Never imply "no event".
7. **Unknown session template** (non-CME, or `syminfo.session` irregular): gap risk is INCOMPLETE. The thin-window multiplier is off and labelled so.
8. **Data-quality flags** (roll bar, interleaved bar, a hole > 4 h inside the horizon): the plan's numbers are INCOMPLETE for that horizon.

### C5. Gaps and the manual event-window input

**Gap rule.** When the plan horizon (H bars × timeframe) crosses a scheduled break (the daily halt at 17:00 ET, the weekend from Friday 17:00, or an exchange holiday), add the flag "GAP RISK" and a realistic worst-case loss:

L_real = 1R + CRR + P_thr·E[excess]

with conservative defaults from T4b:

| Break | P_thr, 1h-type structural stop | P_thr, 5m-type stop | E[excess] (R) | Default (as input) |
|---|---|---|---|---|
| Daily halt | 0-1.6% | 3-6% | 0.6-2.1 (median) | P_thr = 2%, excess = 1R |
| Weekend | 13-16% (2025-26), 3.7% (NQ 2023-25) | 18-41% | 0.9-1.6 (1h), 2.3-4.1 (5m) | P_thr = 15%, excess = 1.5R |
| RTH-only chart, overnight | about 1/3 at a 1-ATR1h stop | – | 0.9-1.35 (median) | P_thr = 33%, excess = 1R |

The weekend default adds ≈ 0.22R of expected extra loss, more than double the POOR cost threshold. A swing hold over a weekend is therefore at least MARGINAL on any chart.

**[R10 note]**
- The P_thr values are per position, which is the right unit for a held position.
- The weekend default of 15% reflects the 2025-26 regime. In 2023-24 the NQ rate was about 1% of weekends (1 of 101), so 15% is a conservative default, not a typical value.
- The 5m column comes from 2-11 weekends (CME 1m) plus the NQL 5m series. It is reliable for NQL only.

**Event-window input** (no calendar feed exists in Pine; APEX never invents event times):
- **Input:** `input.text_area`, one event per line `YYYY-MM-DD HH:MM T` in America/New_York, with tier T ∈ {A, B} (**[R10 2026-12-04]** the sketch also accepts F = A-FOMC, with its own 120-minute MARGINAL tail). It is parsed once on `barstate.isfirst` with `str.split`, `str.substring`, `str.tonumber` and `timestamp("America/New_York", …)`, which handles DST.
  - A bar is inside a window when its interval overlaps [e − pre, e + post).
  - Sketch in the .pine file above.

| Tier | Typical events | pre | post | POOR part | Basis (T4d, T4e) |
|---|---|---|---|---|---|
| A-FOMC | FOMC statement and press conference | 5 min | **120 min** | e − 5 → e + 15 | 3.7× [3.2, 4.3] other days; still ≥ 2.7× the baseline at +120 min |
| A | NFP, CPI, other tier-1 releases | 5 min | **45 min** | e − 5 → e + 15 | NFP proxy 2.7× [2.1, 3.3]; below 1.5× at +39 min. CPI not measured: no verified dates offline (NOT RUN) |
| B | weekly claims, other 08:30, 10:00 data, EIA (CL) | 2 min | **15 min** | none (MARGINAL only) | Thursday 1.7× [1.5, 2.0]; below 1.5× at +11 min |
| optional recurring "possible" | 08:30 every weekday | 0 | 5 min | none | all-weekday ratio 1.45×: weak, off by default |

- **Effects inside a window:**
  1. the tradeability state (C1);
  2. the stop-slippage assumption rises to STRESS plus "may fill ≥ 1R beyond the stop" in tier A (measured median 1.3-1.6R on NQ 5m structural stops);
     - **[R10 correction]** The 1.3-1.6R is the extreme of the 1m breach bar beyond the stop, an upper bound. No breach bar opened beyond the stop, so the fill is not measurable from 1m bars (between 0 and that bound). Word the warning as "the release minute moved a median 1.3-1.6R beyond such stops; fills can slip by up to that", not "may fill ≥ 1R".
  3. sweep evidence on the release bars gets weight 0 (doc 17, study ASSET-5);
  4. ledger trials are tagged `news`;
  5. optional alert "event inside horizon".
- The window object feeds these consumers and adds no "news score" of its own.

### C6. Consequences for other documents and modules

- **Doc 17** ("CMR, CRR and the tradeability metric TQ"):
  - replace TQ with the C1 formulas;
  - withdraw the TQ bands;
  - CMR bands → C2;
  - crypto STRESS → 17 bp;
  - the "Existing evidence" block → B1-B4.
  - The EM_H feature stays (its pinball-loss validation R4A-X13 remains NOT RUN).
- **M22/M23:** one tradeability feature group (CRR gate + CMR context + event and gap flags). R:R is display only and must not feed Setup Quality.
- **E2 cooperation:** E2's engine has no stops. E12 shows that once APEX attaches structural stops to E2-type signals, tight-stop setups pay the highest cost per R. C1 onsets have wider stops than random bars (CRR lower), so the gate removes fewer C1 signals than random entries.
- **DOL target reachability:** the reward cap min(D, EM) was only part of TQ and was not tested on its own. "Target within EM" stays context, not evidence.

---

## D. DEVIATIONS (from section A) and interpretations

| # | What | Why | Effect |
|---|---|---|---|
| D1 | Added an objective "in-out bar" guard for the CME 1m files: a bar from the other contract month, \|O−C_prev\| and \|O_next−C\| both > 8 median 1m ranges with opposite signs; that bar and the next are marked. For the CME 1h files, E2's repaired guard (E2 D2) is used. Both are run as sensitivity "g2"; the registered guard stays primary in Part 3. A10 registered g2 as primary for the confirmation. | QC found 13 RTY and 3 YM interleaved bars around the March 2026 roll (2026-03-15 to 03-18), e.g. RTY 2504.3 → 2489.1 → 2504.3 within two minutes. They trigger stops falsely. Detected without reference to outcomes. | H3a verdict unchanged (0 of 12 g2 cells hold). |
| D2 | CL guard: 10σ of the guarded series' own open-close log returns (A6 says "of 1m returns"; for the 1h file no 1m data covers that period). | 1m data covers only 2026. | CL 1h gap stats only. |
| D3 | The P0 grid restarts at the first eligible bar of each segment (IS, OOS). | A7 is silent on segments. | none material |
| D4 | Candidate trades with no qualifying swing stop are skipped and counted (`skips`). | A7 defines no stop-less trade. | 4.5-6.4% of P0 candidates |
| D5 | A target touched by a gap open is filled at the target price (no price improvement). The symmetric variant (fill at the open) is in B3.3. | conservative choice | changes gross gaps by ≤ 0.01R except YM 1h |
| D6 | "≥ 2 instruments other than NQ/MNQ" counted by price series (ES and MES as one). | conservative | moot (0 holds) |
| D7 | H3d CIs use 2,000 moving-block reps, with Spearman computed on the original ranks; Part 1 CIs use a session-day cluster bootstrap with 200 reps. | A4/A7 do not fix these. | CI widths only |
| D8 | BTC LOW = 10 bp (commission only); STRESS = 17 bp, per A3's rule. | A3 gives the rule, not the number. | BTC rows |
| D9 | Part 4 first run used a break threshold that missed the 2-hour step of the daily halt on 1h series. Fixed (threshold 1.5 bar lengths) and re-run before any result was used. | bug | none in the final tables |
| D10 | RTH gap = O(09:30 bar) − C(last 1m bar before 16:00 of the previous weekday, which must be after 15:00). | defines "last bar before 16:00" concretely | – |
| D11 | Section A's hash was stored on resume (2026-11-29 07:31 UTC), not on 2026-11-27. | The original attempt was interrupted before any E12 computation. Part 1 and Part 4 were not blind (the R4a atlas scripts T1-T3 computed similar descriptives on 2026-11-28); Parts 2 and 3 were blind. | stated in `results/prereg.sha256` |
| D12 | Added analyses not in A: the event decay profile (T4e), the CRR-quintile calibration (T3d), the engine-variant diagnosis (T3c) and the A10 confirmation (pre-registered as an addendum before it ran). | needed to interpret the H3a reversal and to design C1/C5 | labelled exploratory or addendum |
| D13 | Pre-registered terciles include trades with no target (Rw = EM, 0.6-6% of trades); complete-only is a sensitivity. | as registered | – |

---

## E. SOURCES

**Contract specifications** (tick and tick value: ES 0.25 = $12.50; MES $1.25; NQ $5.00; MNQ $0.50; YM 1.0 = $5.00; RTY 0.10 = $5.00; GC 0.10 = $10.00; CL 0.01 = $10.00): CME Group contract-spec pages opened by the R4a atlas role on 2026-11-28 [verified-web], listed in `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md` (e.g. [E-mini S&P 500 contract specs](https://www.cmegroup.com/markets/equities/sp/e-mini-sandp500.contractSpecs.html)). The data's price grids confirm the ticks (QC: 100% on grid).

**Commissions and fees** (all-in per side = commission + exchange + NFA + clearing). Search-summary grade: the pages could not be opened from this session, because `intercom.help` is outside the session's network allowlist and the scraping service had no credits on 2026-11-29.
- Tradeify help center: ES, NQ, YM and RTY $5.76 round trip all-in (= $2.88 per side); MES and MNQ $1.82 (= $0.91 per side). [Tradeify trading commission fees](https://intercom.help/tradeify/en/articles/10468315-trading-commission-fees); copy at [help.tradeify.co](https://help.tradeify.co/en/articles/10468315-trading-commission-fees) and [tradeify-test](https://intercom.help/tradeify-test/en/articles/11809351-trading-commission-fees).
- **[R10 upgrade to verified-web, 2026-12-03]** R10 opened the Tradeify page through the Firecrawl scraper (cached 2026-12-02; page dated 2026-10-17). It lists round trip all-in: ES, NQ, YM and RTY $5.76; MES and MNQ $1.82; GC $6.20; CL $5.98; MGC and MCL $2.12. A3's GC $6.30 and CL $6.00 differ by at most $0.10 (≤ 0.01 tick), which is immaterial.
  - **[R10 2026-12-04]** Not re-verified in the second pass: the scraper had no credits and the help-center hosts are outside this session's network allowlist. The figures rest on the 2026-12-03 scrape.
- Another firm's Tradovate-account table: GC $6.20 and CL $6.00 round trip. [Top One Futures commissions on Tradovate accounts](https://intercom.help/top-one-futures/en/articles/12829687-top-one-futures-commissions-and-fees-on-tradovate-accounts). A3 uses GC $6.30, CL $6.00.
- Range context: ES 2026 round trip $2.80 (exchange + NFA only) to $5.76 all-in, from study trade_mgmt §1.18 / P16, citing [NexusFi futures trading costs](https://nexusfi.com/a/risk-management/futures-trading-costs), the Topstep and Top One pages, and the [CME fee schedule (2026-09-14)](https://www.cmegroup.com/company/files/cme-fee-schedule-2026-09-14.pdf).
- Tradovate breakdown context (third-party review, November 2026): exchange + NFA about $1.39 per side for ES/NQ and $0.36 for MES/MNQ, plus clearing $0.19 ([QuantVPS Tradovate review](https://www.quantvps.com/blog/tradovate-review); [Tradovate all-in rates PDF, 2025](https://www.tradovate.com/TradovateAllInRates050925.pdf); [Tradovate community fee explainer](https://community.tradovate.com/t/understanding-futures-regulatory-fees-exchange-fees-and-tradovates-commission-plans/2100)). The A3 E-mini figure ($2.88 per side) sits at the top of the published all-in range, so it is conservative for most retail accounts.

**Spread and slippage:** assumptions (no quote data). The scenario range (LOW, STRESS) is the sensitivity. Bar-based spread estimators fail on these data (R4a-T4, doc 17). Typical one-tick quoted spreads for ES in regular hours are general knowledge, not verified here.

**BTC fees:** a 5 bp taker per side for major perpetual venues' base tier is general knowledge [unverified].

**FOMC decision dates 2023-2025:** the 24 dates in `e12_part4.py`, taken from the R4a atlas WebSearch summary of the Federal Reserve calendar [search-summary; federalreserve.gov unreachable]. They agree with the author's own knowledge (including the Thursday 2024-11-07 decision).

**Study and project references:**
- study `trade_mgmt.final.md` §1.2-1.4, §1.17-1.18, P16; `skeptic.final.md` §1.31; `asset_specific.final.md` §1.6, ASSET-5; `orderflow_micro.final.md` §1.4-1.5;
- E2 pre-registration A2-A6 (feature and signal definitions reused unchanged through `e2features.py`);
- `apex/MARKET_KNOWLEDGE_BASE/16_futures_execution.md`, `17_risk_transaction_costs.md`.

---

## F. REPRODUCTION

Python: `$SP/venv_E12_tradeability` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, numba 0.68.1), where `$SP` = the session scratchpad. Folder: `apex/validation/python/experiments/E12_tradeability/`.

| Step | Command | Output (`results/` unless stated) |
|---|---|---|
| QC: numba levels vs E2's reference (ATR, pivots, DOL targets identical on 3 datasets); guards, holes, in-out bars | `python e12_qc.py` | `qc.txt` |
| Part 1 | `python e12_part1.py 1` | `p1_cmr.csv`, `p1_cmr_session.csv`, `p1_cmr_hour.csv` |
| Parts 2 and 3 (one job per price series, 3 in parallel) | `./run_p23.sh` | `p2/*.csv` (merged `p2_all.csv`), `out/p3/*.npz` (trade level) |
| Part 3 decisions | `python e12_p3_summary.py` | `p3_cells.csv`, `p3_summary.txt` |
| Part 3 diagnosis (exploratory) | `python e12_p3_diag.py` | `p3_diag.csv`, `p3_diag_crr_quintiles.csv` |
| A10 confirmation | `python e12_h3e.py` | `h3e_confirmation.csv`, `h3e_summary.txt` |
| Part 4 | `python e12_part4.py` | `p4_*.csv`, `p4_summary.txt` |
| Report tables | `python e12_tables.py` | `report_tables.md` |
| Pre-registration hashes | – | `prereg.sha256`, `prereg_frozen_secA.md`, `prereg_addendum_A10.md` |

Shared code: `e12lib.py` (loaders, A3 cost model, numba kernels for pivots, stops, targets and the bracket engine, bootstrap helpers). The trade engine replays exactly: `e12_p3_diag.py` asserts that its re-run reproduces the stored decision bars.

**[R10 fix]**
- No script wrote `results/p2_all.csv`, which `e12_tables.py` reads, so a clean re-run stopped at the tables step.
- `run_p23.sh` now merges the registered-guard `results/p2/*.csv` into it as its last step. The output is byte-identical to the committed file.
- R10's checks are in `r10/` (see `r10/README.md`), with outputs in `results/r10/`.

---

## G. NOT RUN / limitations

- **Real spreads, queue position and fill probability:** NOT RUN (no quote data). LOW assumes limit fills with no adverse selection, so it understates cost.
- **Execution delay below one bar:** NOT RUN. The only delay modelled is entry at the next bar's open.
- **News other than FOMC and the 08:30 proxies** (CPI dates, EIA, earnings): NOT RUN, because no verified offline calendar exists. The 2026 FOMC dates were not used.
- **Thin-session spread multiplier (1.5×):** an assumption. NOT RUN (needs quotes; R4A-X15).
- **Single chronological split** (60/40) per dataset; no walk-forward re-estimation of the terciles. The verdict (reversed sign in 14 of 25 cells, in every sensitivity, and again on new 2026 data) does not depend on this choice.
- **Sample limits:**
  - CME 1m covers one quarter (2026 Q1), and its instruments are strongly correlated, so its cells are not independent.
  - GC 1h has 925 windows; MBT 1m-15m covers 5 weeks; CL 1h data has holes of up to 23 days.
- **The value of the CRR gate on a real APEX signal is NOT RUN:** P1 and P2 are E2 proxies, and E2 found no signal with an edge after costs. The gate's demonstrated value is avoiding the cost drag, not producing an edge.
- **EM_H calibration** (hour-slot medians vs a constant 1.4, pinball loss; doc 17 R4A-X13): NOT RUN.

---

## Red-team verification (R10)

**Verdict: CONFIRMED WITH CORRECTIONS.** Every E12 result reproduces from the raw data, and independent code written from the pre-registration text reproduces the core engine exactly. The pre-registered verdicts (H3a not supported and reversed, H3e not supported by its rule but consistent in direction) stand. The corrections are wording and scope fixes in the text and fixes to the M22 Pine sketch (pass 1's revision, four defects in pass 2, one in pass 3). None changes a pre-registered verdict.

Three R10 passes:
- **Pass 1 (2026-12-03)** and **pass 2 (2026-12-04 morning)** made the inline **[R10 …]** corrections above, but stopped before writing this section.
- **Pass 3 (2026-12-04 evening)** wrote this section. It did not take the earlier passes on trust: it re-ran the pipeline and the earlier R10 scripts, wrote new independent code for cells neither earlier pass covered, and checked the Pine sketch against the v6 docs mirror.

Scripts: `apex/validation/python/experiments/E12_tradeability/r10/` (index in `r10/README.md`). Outputs: `results/r10/` (pass 3 files are prefixed `r10d_`). Python: `$SP/venv_E12_tradeability` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, numba 0.68.1). Pine: `apex/validation/pine/` (pinets 0.13.1, pinescript-v6-validator 0.4.3) and pynescript (`$SP/tools/parse_one.py`).

### R10.1 Re-run from raw data
- **Pass 3:** `bash r10/r10_rerun.sh SCRATCH` (QC, Parts 1-4, A10, diagnosis, tables in a clean copy).
  - 57 result files are byte-identical. `qc.txt` differs only in its timing lines.
  - The 27 trade-level `.npz` files are array-identical (430,730 trade rows).
  - Output: `results/r10/r10d_rerun.txt`. Passes 1 and 2 got the same result (`rerun.txt`, `r10c_rerun.txt`).
- **Pre-registration integrity:**
  - Section A in this report is byte-identical to `results/prereg_frozen_secA.md` (apart from the closing `---` separator), and that file hashes to the stored SHA-256 `15bb79ed…`.
  - The A10 text is identical to `results/prereg_addendum_A10.md` (`ef433399…`).
  - Ordering: the file mtimes (addendum 07:43, A10 results 07:44) agree with "hashed before the confirmation ran". Git cannot prove it, because all of E12 was committed at once (30ee4d6).
  - No Part 3 or diagnosis script reads the A10 data (NQ C1M). Their dataset lists contain only NQL for NQ.

### R10.2 Independent re-implementations
Each pass wrote code that does not import `e12lib`, `e2features` or `apexstats`: its own loaders, guards, ATR, pivots, stops, DOL targets, bracket engine, m_h, TQ and bootstrap.

| Pass | Script | Cells | Result |
|---|---|---|---|
| 1 | `r10_indep_nql.py` | NQL 5m, 15m, 1h | trades and d_net match (`indep_nql.txt`; not re-run in pass 3) |
| 2 | `r10c_indep.py` | NQ 1m, ES/MES 15m, BTC 1h, the A10 cells, CMR for NQ 1m / ES 1m / BTC 1h | match (`r10c_indep.txt`; not re-run in pass 3) |
| 3 | `r10d_indep.py` | P0 primary: CL 15m C1M, RTY 5m C1M, ES 1h C1H. CMR_MFE (H = 12, BASE): CL 1m, RTY 5m, ES 1h, GC 15m | **identical n and point estimates**; CIs differ only by bootstrap seed (`r10d_indep.txt`) |

Pass 3 detail:
- CL 15m: d_net +0.3918 (E12 +0.3918), d_gross +0.3845 (E12 +0.3845).
- RTY 5m: d_net +0.3552 (E12 +0.3552), d_gross +0.2702 (E12 +0.2702).
- ES 1h: d_net −0.0742 (E12 −0.0742), d_gross −0.1010 (E12 −0.1010).
- Spearman ρ values agree to 3 decimals. CMR_MFE agrees to 4 decimals with the same window counts.

Part 1 also matches the earlier atlas script R4a-T1 (`$SP/r4a_tools/out_t1_cmr.csv`): ES 1m 0.205, NQ 1m NQL 0.1304, BTC 1h 0.1166.

### R10.3 Verdict counts (`r10d_counts.py`, own code on the result files)
These reproduce exactly:
- **H3a:** 0 of 25 P0 cells hold; 14 of 25 are reversed with the CI excluding 0. P1: 1 of 23 holds (YM 1h, BH p 0.97). P2: 0 of 2. BH: 0 of 50.
- **Sensitivities:** reversed in 13 / 16 / 14 / 14 of 25 and 5 of 12, with 0 holds in each.
- **H3b:** 17 of 25 CIs include 0. The 8 exclusions are all positive, all with ≤ 2,198 OOS trades.
- **H3c:** 6 of 25, with the OK band worse in 5 of those 6.
- **H3d:** 23 / 23 / 3 of 25. ρ(−CMR, R_net) is never significantly negative, so "≈ 0 in 22 of 25" holds.
- **ρ(TQ, CRR):** +0.558 to +0.818 over the 18 diagnosis cells, and +0.442 to +0.817 with the micros (`r10c_rho.py` re-run: identical).
- **A10:** POOR is below OK in 10 of 10 evaluable cells, with the CI excluding 0 in 9. 1 of 3 NQ cells holds. The TQ record is reversed in 12 of 12 rows.
- **B0, B2 and C2 prose ranges** checked against `p2_all.csv`:
  - stops 1.69-2.30 ATR; DOL distance 1.61-2.36 ATR;
  - futures median RR_net 0.61-1.04, with RR_net ≥ 1 on 36-51% of bars;
  - CRR ≥ 0.10 on E-minis: 51-80% (1m), 22-49% (5m), 10-27% (15m), 2-14% (1h);
  - Asian/NY_AM CMR ratio 2.40-3.55 (index futures, 1m-15m).

One wording fix. The pass 1 note "reversed in 11 of 18" price-series × TF cells counts a series as reversed if either of its costs is. NQ 5m is reversed at MNQ cost only, so the count under both costs is 10 of 18. The note is amended in place.

### R10.4 M22 Pine sketch (`m22_tradeability_sketch.pine`)
- **v6 correctness, checked against the docs mirror (`$SP/docsrc/mmmy_pine-script-doc-v6`):**
  - The signatures match: `str.substring(source, begin_pos[, end_pos])`, `timestamp(timezone, y, m, d, hh, mm)` (series overload), `dayofweek(time, timezone)`, `timeframe.in_seconds()` (default = chart TF), `str.split`, `array.max`, and `plotchar` with an empty `char` for data-window-only output.
  - A `for` loop whose `from` exceeds its `to` counts down, as the swing search assumes.
  - There are no `xloc`, future bar indices, polylines, labels, lines, boxes or alerts, so the polyline, future-index and alert-frequency limits do not apply.
  - The only drawing object is one `var` table, created once and written on `barstate.islast`. PineTS confirms that 1 table and no other drawings exist at the end.
- **Repaint safety:**
  - Swing buffers are pushed only on `barstate.isconfirmed`. The displayed state, CRR, drag and CMR are latched on confirmed bars.
  - Pass 3 re-ran `r10_pine.sh`. The PineTS prefix test was identical on 6 prefixes. In the live test on real 1m ticks, 0 of 60 ticks moved the displayed values intrabar (the pre-R10 original: 60 of 60).
  - The stops equal E12's `sl_p3` on 15,518 of 15,518 comparable NQ 5m bars. Cost is 0.913 points (NQ BASE 3.652 ticks) and 1.2255 points in the thin window.
- **Earlier fixes reproduced:**
  - Pass 1's revision (A5 stop rule, C1 reason order, C5 windows, entry-bar exposure, event-in-horizon).
  - Pass 2's four fixes and tier F. `r10c_pine_symbols.sh` re-run gives the same summary byte for byte (`r10d_pine_symbols.txt`).
- **New defect, fixed in pass 3 (R10.4c):**
  - The scheduled-break flag missed the last bar before the 17:00 ET halt. A bar whose `time_close` is exactly 17:00 took the *next day's* halt, so its plan (entered at the 18:00 reopen, with the reopen gap acting on the stop and target set at that bar) showed no gap risk.
  - In PineTS on NQ 5m, 60 of 720 expected bars were unflagged, all of them the 16:55 bar (on 1h charts, the 16:00 bar).
  - Fix: `time_close > haltToday` instead of `>=`. After the fix, 720 of 720 bars are flagged with 0 mismatches. Weekend flags rose from 121 to 132 bars, all on Fridays.
- **Re-verified after the fix** (`results/r10/r10d_pine.txt`, before and after):
  - validator 0 errors / 0 warnings; whole-file pynescript parse OK;
  - PineTS NQ 5m: stop parity 15,518 of 15,518; break flag 720 of 720;
  - prefix test identical on 6 prefixes; live test 0 of 60 intrabar moves.
- **Open limitations (not fixed, design notes for the Pine author):**
  - CME holiday early closes are not modelled; the flag assumes a 17:00 ET halt every weekday.
  - An unknown tier letter in the event list is silently read as tier A, and malformed lines are skipped silently. Showing a parse count would make both visible.
  - EM is the constant 1.4 prior.
  - Still **not a TradingView compile**.

### R10.5 Part 4 gaps and events
- **Independent code (`r10d_events.py`, own NQL loader):**
  - FOMC 14:00 TR ratio 3.663 [3.17, 4.26] (E12 3.66 [3.16, 4.27]).
  - First-Friday 08:30 TR ratio 2.693 [2.19, 3.26] (E12 2.69 [2.12, 3.26]).
- **Weekend gap-through of the primary 1h stop (C1H)**, recounted with R10's own features:
  - NQ 15/91, ES 13/92, YM 12/94 and RTY 15/99 positions, exactly E12's T4b counts.
  - Per weekend: 30%, 26%, 24% and 30% (pass 1's correction confirmed).
- **Earlier-pass checks re-run in pass 3, with identical output:**
  - `r10_events.py`: per day, one side's 5m stop was hit within 30 minutes on 95.8% of FOMC and 88.9% of first-Friday days. No breach bar opened beyond the stop, so the "overshoot" is an upper bound with a 1m-resolution lower bound of 0.
  - `r10_gaps.py`: the NQL and C1H weekend gaps agree on all overlapping weekends.
- **Checked by pass 3: are the T4b CIs too narrow?** No.
  - The Wilson CIs count the long and short position of one weekend as two trials.
  - A gap moves against one side only, so the two outcomes are mutually exclusive. The per-position count therefore has a smaller variance than a binomial (p(1 − 2p) vs p(1 − p) per pair), and the intervals are slightly conservative, not too narrow.
  - For a per-weekend rate, use a CI over weekends, e.g. NQ C1H 15/50 = 30% [Wilson 19%, 44%].
- **Not re-verifiable offline:**
  - The FOMC dates agree with the reviewer's own knowledge.
  - Pass 1's list of 8 first Fridays that were not NFP days is the reviewer's recollection, consistent with pass 3's.

### R10.6 Cost assumptions
- **A3 arithmetic:** every BASE value recomputes (ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60 ticks; BTC 12.5 bp), as do the LOW and STRESS columns of C3. `cost_units` implements A3 exactly. Tick sizes and values match the CME specs cited in E.
- **Commissions:** pass 1 opened the Tradeify table (verified-web, cached 2026-12-02). Pass 3 did not re-open it.
- **Spreads and slippage:** assumptions, labelled as such and bracketed by LOW/STRESS. The one-tick ES and 1-2 tick NQ spreads are plausible for regular hours, but no quote data exists.
- **Constant cost by session:** T1c's ASIA/THIN ratios assume one spread for every session, which understates thin-session cost. The report says so, and the Pine sketch adds a 1.5× thin-window multiplier as an untested assumption.
- **MBT (BTC 1m-15m):**
  - The rows apply a crypto taker-fee model (5 bp per side) to CME Micro Bitcoin prices. At the sample's median price ($70,025) that is $3.50 per contract per side, the same order as a per-contract all-in fee, but the actual MBT fee was not checked.
  - The 0.5 bp spread is below MBT's 1-tick minimum ($5 ≈ 0.71 bp). A one-tick spread would raise BASE from 12.5 to about 12.7 bp (CMR_MFE 0.798 → about 0.81). This is immaterial and is not corrected.
  - For BTC spot, pass 2's note stands: 5 bp per side understates the base-tier fees of the largest spot venue.
- **Sizing (pass 1 qualifier):** CRR is the cost per trade in R only under risk-based sizing.

### R10.7 Leakage
Code review of `e12lib.py`, `e12_part23.py`, `e12_p3_summary.py`, `e12_h3e.py`, `e12_part1.py` and `e12_part4.py`:
- **Decision-time features use bars ≤ t.** Pivots are usable at i + p. PDH and PWH come from the previous session or ISO week.
  - Pass 2's prefix test (21 features on 7 datasets, full series vs truncated prefixes) was re-run in pass 3: identical on every prefix (`r10d_prefix.txt`).
- **m_h** comes from IS windows that end before the split (t + H < split).
- **TQ tercile cut points** come from IS trades of the same proxy, dataset and cost.
- **Segments:** the OOS segment starts after an H-bar embargo. The engine stops a segment's trades at its end, so no IS trade runs into OOS. P0 directions come from a fixed seed.
- **Part 4:** gap stops are taken at the pre-gap bar. ATR scalings use values known at the pre-gap close or at the previous session.
- **Residual items, outcome-blind or descriptive only:**
  - The CL guard (robust σ) and the D1 in-out guard (median bar range) use full-sample statistics for data repair.
  - The A10 "TQ for the record" used the full-sample EM; pass 2 corrected this with pre-cut EM, and the reversal remains 12 of 12.
  - Part 2's unreported `share_D_le_EM` column uses a full-sample m.
- None affects a pre-registered test.

### R10.8 Scope notes
- **Stress suite:** none in E12 (that is E13), so the scenario check does not apply here. The nearest equivalents, the H3a sensitivities, each do what they claim:
  - LOW and STRESS change c;
  - `sf` changes the intrabar tie rule;
  - complete-only drops no-target trades;
  - g2 swaps in the repaired guard.
  - Pass 2 measured how little the non-cost variants perturb the trades. Its `r10c_sens.py` was not re-run in pass 3.
- **What CRR's confirmation means:** with E[R_gross] ≈ 0, a POOR-vs-OK gap in R_net follows largely from arithmetic (pass 1 qualifier). The empirical content is the absence of an offsetting gross edge at tight stops, which pass 3's re-run confirms (H3f residuals, T3d quintiles).

### R10.9 Corrections made, all passes
- **Pass 1:**
  - gap and event rates are per position;
  - the overshoot is an upper bound;
  - B2 prose slips;
  - the M22 sketch revision and the event-window design amendment;
  - the missing `p2_all.csv` merge step in `run_p23.sh`;
  - the sizing qualifier;
  - the Tradeify upgrade to verified-web;
  - the NFP actual-date sensitivity.
- **Pass 2:**
  - the sensitivity-strength note;
  - ρ(TQ, CRR) including the micros;
  - the look-ahead in the A10 TQ record;
  - BE_net wording;
  - the BTC fee note;
  - four Pine fixes plus tier F and the "EM prior" label.
- **Pass 3:**
  - Pine fix R10.4c (halt boundary);
  - "11 of 18" reworded to "11 of 18 under at least one cost, 10 under both";
  - a per-weekend CI for the gap-through rate (R10.5);
  - the MBT spread and fee note (R10.6);
  - the header status line now points to this section.
