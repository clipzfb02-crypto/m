# 32 · Backtesting: Chronological Design, Baselines, Metrics, Overfitting Controls and Realistic Fills

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 32. Role: R10b signal / backtest / data engineer. Key: `K8_signal_bt_data`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` Part XX §28 (strict historical validation: §28.1 data separation,
§28.2 baselines, §28.3 trading metrics, §28.4 forecast metrics, §28.5 overfitting controls), Part XII (execution, fills,
costs), Part XXVII (prohibitions). Companion documents: `31_SIGNAL_ENGINEERING/SIGNAL_ENGINEERING.md` (what is being
tested) and `35_DATA_ENGINEERING/DATA_ENGINEERING.md` (the bars).

Written 2026-12-10. It **builds on and does not repeat**:
- `apex/MARKET_KNOWLEDGE_BASE/11_statistical_mathematics.md` (**[atlas 11 §3.x]**): §3.19 Wilson/design effect/MDE,
  §3.20 HAC and Diebold-Mariano, §3.21 bootstrap, §3.22 Holm/BH, §3.23 Sharpe/PSR/DSR (with Monte Carlo checks),
  §3.24 PBO by CSCV, §3.25 walk-forward, §3.26 purging and embargo, §3.27 lookahead/leakage/survivorship, §3.28 cost
  sensitivity, §3.29 placebo/mirror controls. Formulas are restated here only in compact form.
- `13_probability_calibration.md` (**[atlas 13]**): number types, outcome registry, Brier/log loss/calibration.
- `16_futures_execution.md` and `17_risk_transaction_costs.md` (**[atlas 16]**, **[atlas 17]**): fills, slippage, gap risk,
  cost presets, CRR, the §20 performance statistics.
- `apex/research/experiments/E16_setups.md` (**[E16 x.y]**) and `E12_tradeability.md` (**[E12]**): the project's two
  fully pre-registered trade-level studies; every design element below was used there.
- `33_VALIDATION/VALIDATION_PLAN.md` (**[VP §x]**): Phase 6 applies all of this to APEX itself.
- Code: `apex/validation/python/apexstats.py` (**[apexstats]**); the K8 additions in
  `apex/validation/python/kb/K8_signal_bt_data/k8lib.py` (**[k8lib]**: White's Reality Check and Hansen's SPA, which
  apexstats does not have).

**Evidence tags** as in SIGNAL_ENGINEERING: **[K8-Tn]** = tests of this key (PREREG SHA-256
`fd62ecd11fbc36c9d4c6307b7dbdc355f5022b544527ce2e5e61d3263187d023`, hash written 2026-12-04T20:16:59Z before any result);
**[verified-web]** = primary text opened in this session; **[search-summary]** = only a search result title/abstract was
seen; **[general knowledge]** = no source opened. Source types: peer-reviewed, official documentation, educational,
practitioner hypothesis. Evidence levels L1-L5 (spec §1.3).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Is E16's "no setup works" verdict an artefact of testing 59 cells one by one? | **No.** A family-wide data-snooping test over every variant (228-240 per family) finds no setup that beats "no trade" on net R: Hansen SPA_c p 0.505-0.9995 in all 6 family × split cells; White RC p ≥ 0.96. | [K8-T2] L2, post-test |
| 2 | Do the RC and SPA implementations behave as the papers say? | Size at 5% with 50 null strategies: RC 0.044, SPA_c 0.060 (PASS). Power, 1 good + 49 null: SPA_c 0.898 (PASS). With 99 poor alternatives SPA_c keeps power that RC loses (0.542 vs 0.316, PASS), but it is **conservative** (0.006 vs nominal 0.05) when many alternatives are only moderately poor (pre-registered band FAILED). | [K8-T0.3] L2, 500 replications |
| 3 | How much data does a 0.05 R edge need? | **6,300-11,100 pooled trades** per family (design effect 1.4-2.2), or about **4,300-5,100 independent trades** for one setup: **17-20 years of one chart** at one trade per day. A 0.02 R edge needs 6.25× more. | [K8-T2.5] L2 |
| 4 | What do costs do? | BASE costs take 0.01-0.29 R per trade. Gross R per trade is −0.010 / −0.029 (development / test); net −0.091 / −0.105. Cost per unit of risk (CRR = c/S) predicts the drag. | [E16 B.2], [E12 via atlas 17] L2 |
| 5 | Do simple baselines do better? | No-trade (0 R) dominates every setup and every rule baseline on net R. Rule baselines are indistinguishable from random entries before costs. | [E16 B.3] L2 |
| 6 | Does selecting "what worked so far" help? | No. Walk-forward selection picks a different 1-4 setups per fold and is no better than all setups or random entries; adding past-good filters makes 5m worse than random. | [E16 B.5] L2 |
| 7 | Do DSR and PBO agree? | DSR ≤ 0.0015 for every primary variant. PBO 0.10-0.48 (< 0.5), but the stable part of the ranking is mechanical (confirmed variants trade less, lose less to costs). | [E16 B.4] L2 |
| 8 | Are the project's backtest engines consistent? | **No, in three details.** `apexstats.backtest` fills a target on a **touch** (`high ≥ T`), E16 and ARCH O7 need a **1-tick trade-through**; the time exit is `open[e + H]` vs E16's `close[e + H − 1]`; a target already reached at the entry open exits as a filled target in apexstats but is a skipped invalid fill in E16/O7. | code read, L1 |

**Decisions for APEX** (§9): INCLUDE-CORE chronological splits with purge and embargo, the full baseline set including
geometry-matched random entries, gross and net always separate, DSR + PBO + RC/SPA for any configuration search, the
trade-through target rule and stop-first ties, the MDE statement beside every null; INCLUDE-OPTIONAL the §28.3 list of
ledger statistics in the debug panel; RESEARCH-ONLY Sharpe/Sortino/Calmar/MDD/CVaR (offline reports only); EXCLUDE touch
fills for targets, MAPE on returns or distances, in-sample-only reporting, and any annualised ratio computed on overlapping
trades.

---

## 1. Scope: what a backtest can establish for APEX

APEX is an indicator whose markers are categorical qualified states with R records [SIGNAL_ENGINEERING §1]. A backtest here
answers three questions, in this order:
1. **Is the logic causal?** No bar t decision reads bars > t (atlas 11 §3.27; VP repaint tests).
2. **Does a rule beat its baselines after costs, out of sample, after accounting for everything tried?** (§2-§7)
3. **Are the displayed R records honest?** Same fill contract on the chart, in the Python reference and in the strategy twin
   (atlas 16 "strategy-twin fill contract"; VP §1.2 parity).

It does **not** establish account performance: R-multiple statistics ignore sizing, compounding, overlapping positions across
symbols and margin (atlas 17 "performance statistics"). Every statistic below is per trade or per day in R units unless
stated.

**Tool map** (the functions any APEX backtest should use; signatures in `apexstats.py`):

| Need | Function | Notes |
|---|---|---|
| chronological folds | `walk_forward_splits(n, train_size, test_size, step, horizon, embargo, anchored, t1)` | rolling or anchored; purges train rows whose label window reaches the test span |
| purge / embargo | `purge_embargo(train_idx, test_idx, t1, embargo)`, `purged_kfold_splits(...)` | embargo counted from the test's last LABEL end (E5 R10 fix D1) |
| CIs on dependent data | `block_bootstrap`, `bootstrap_mean_ci`, `stationary_bootstrap_indices`, `optimal_block_length`, `newey_west_lrv`, `hac_mean_test` | use the larger of bootstrap and HAC SE [VP §5.4] |
| proportions | `wilson_ci(k, n, alpha, deff)` | design effect for clustered outcomes |
| paired forecasts | `diebold_mariano(e1, e2, h, loss, hln=True)` | HLN small-sample correction |
| probability scoring | `brier_score`, `log_loss`, `brier_decomposition`, `reliability_table`, `expected_calibration_error`, `calibration_slope` | atlas 13 |
| Sharpe family | `sharpe_ratio`, `probabilistic_sharpe_ratio`, `deflated_sharpe_ratio`, `deflated_sharpe_from_trials`, `effective_number_of_trials`, `min_track_record_length` | atlas 11 §3.23 |
| overfitting | `pbo_cscv(M, n_blocks=16, metric, purge)` | drops the first T mod S rows |
| multiple testing | `holm`, `benjamini_hochberg` | |
| data snooping | **`k8lib.reality_check_spa(D, B, mean_block, seed)`** | added by K8; returns p_RC, p_SPA_c/l/u |
| trade engine | `InstrumentSpec`, `SPECS`, `cost_scenario`, `backtest`, `trade_summary`, `max_drawdown` | fill rules: §7 (target-touch discrepancy) |
| first passage / matched random | `first_passage`, `first_passage_at`, `distance_matched_random_levels`, `hit_rate_by_distance` | geometry baselines |

---

## 2. Chronological design: train / validation / untouched test, walk-forward, purging, embargo (§28.1)

### A. Concept
Time-series observations are not exchangeable. A model must be developed on the past, chosen on a later period, and judged
once on a final period that played no role in any choice. Where labels span several bars (a trade's outcome over H bars),
observations near a boundary share information and must be removed (purge) or separated by a gap (embargo).

### B. Foundation
- Spec §28: never shuffle bars across train and test; never tune repeatedly against the final test.
- Purged cross-validation and embargo: López de Prado (2018), *Advances in Financial Machine Learning*, ch. 7
  [search-summary + package documentation; book not opened; the apexstats implementation follows Snippet 7.3 as described in
  its docstring]. Walk-forward / prequential evaluation: atlas 11 §3.25 (educational synthesis).
- A test split is a consumable: once its result has influenced any decision, it is development data. E16's test split was
  evaluated once (2026-11-28), then re-analysed by R10 and by K8-T2; it can no longer support a positive claim
  [PREREG T2.6; VP §2.2 fresh-window rule].

### C. Mechanism
- **Leakage through labels.** An event at bar t with an H-bar outcome "knows" bars t + 1 … t + H. If t is in train and
  t + H in test, the train label contains test information.
- **Leakage through features.** Rolling windows (ATR, percentiles over 500 bars) computed across a boundary carry state; a
  warm-up skip or an embargo of at least the longest window removes this.
- **Leakage through decisions.** Each look at test results followed by a change is a fit to the test.

### D. Mathematics
- Sample i has a label window [i, t1_i] (t1_i = i + 1 + k + H for an E16 trade: signal, confirmation depth, horizon).
- **Purge:** drop train i if `i ≤ max(t1_test)` and `t1_i ≥ min(test)` (windows intersect).
- **Embargo:** also drop train i in `(max(t1_test), max(t1_test) + h]` [apexstats `purge_embargo`].
- **E16 splits** [E16 A.8]: per dataset, by bar index: train [0, 50%), validation [50%, 70%), test [70%, 100%); an event
  belongs to the split of its signal bar; events whose latest possible exit crosses into the next split are dropped (purge,
  conservatively with the longest window, 27 bars, for every variant [E16 C.3]); the first 30 bars of each split are dropped
  (embargo).
- **Walk-forward** [E16 A.8]: 5 expanding folds over the first 70% (boundaries 14/28/42/56/70%), embargo 30 bars; fold f is
  selected on folds 1 … f − 1.
- **APEX Phase 6** [VP §5.3]: DEV/TEST by time with an embargo of H + 513 bars (the 513-bar warm-up of the engine), purge by
  `purge_embargo`, learned components walk-forward.

### E. Data
- E16 walk-forward (development, folds 2-5 pooled) [E16 B.5]:

| Family | all setups, net R [CI] | WF-selected setups, net R (n) | WF-selected edge vs random | WF-selected + WF-selected filters |
|---|---|---|---|---|
| 5m | −0.120 [−0.137, −0.102] | −0.118 [−0.172, −0.059] (1,862) | −0.024 [−0.079, +0.032] | −0.182 (475); edge **−0.127 [−0.223, −0.023]** |
| 15m | −0.068 [−0.093, −0.039] | +0.011 [−0.073, +0.090] (834) | +0.031 [−0.050, +0.112] | +0.005 (274) |
| 1h | −0.127 [−0.145, −0.109] | −0.034 [−0.111, +0.048] (845) | +0.057 [−0.022, +0.139] | −0.054 (78) |

- Regression of development winners: RG_FAILEXT 5m +0.122 → −0.062, RV_EXHAUST 15m +0.156 → −0.051, RG_REJECT 1h +0.178
  → +0.010; the three test cells with p < 0.05 had negative development edges [E16 B.1]. This is the expected pattern under
  no edge and many cells.
- No K8 test changed a split. K8-T2 used E16's own loader and daily matrices so its dev/test cells are bit-identical to E16's.

### F. Implementation
- **Offline:** `apexstats.walk_forward_splits` / `purge_embargo` / `purged_kfold_splits` (k-fold only for model selection
  where training on later data is acceptable; walk-forward is the default for reporting).
- **Pine:** not applicable to the indicator's history (every on-chart learner is causal by construction and evaluated
  prequentially [VP §5.3]). The strategy twin runs on the same bars as the indicator; its date range must be set to the
  pre-registered windows.

### G. Reliability
The method is standard and the project's implementation was red-team corrected (embargo counted from the last label end,
E5 R10 fix D1). Its limit is the amount of fresh data: CME 1m/5m covers 3 months, so a 30% test is about 4 weeks.

### H. Failure
- Random K-fold on bars (shuffling) leaks through autocorrelated features and overlapping labels.
- An embargo counted from the last test *bar* rather than the last test *label end* has no effect when it is ≤ H (the bug
  apexstats fixed).
- Re-using a spent test split for a new positive claim. K8-T2 is labelled post-test for this reason and cannot promote any
  setup.
- Splitting pooled datasets by global calendar dates while datasets cover different periods leaves some datasets with no
  test data; E16 splits per dataset by bar index.

### I. Validation (pre-registered for Phase 6; not run here)
**K8-X6 · Split-boundary robustness.** For every Phase 6 headline statistic: recompute with (a) the embargo doubled,
(b) all split boundaries shifted by ±5% of the sample. *Pass:* every point estimate stays inside the original 95% CI and no
verdict changes. A change is reported as a stability failure, not re-tuned.

### J. APEX integration
Chronological splits, purge, embargo, single-use test: **INCLUDE-CORE** (Phase 6 protocol, M21 calibration windows are
prequential). Purged k-fold: **INCLUDE-OPTIONAL** (model selection only). Random shuffling of bars: **EXCLUDE**.

### K. Sources
[E16 A.8, B.1, B.5, C.3]; [VP §2.2, §5.3]; atlas 11 §3.25-3.27; `apexstats.purge_embargo` docstring; López de Prado (2018)
ch. 7 [search-summary; book not opened].

---

## 3. Baselines (§28.2)

### A. Concept
"The more complicated APEX system must demonstrate why it deserves its complexity" (spec §28.2). A result means nothing
without a baseline that shares everything except the feature being claimed.

### B. Foundation
The spec lists seven baselines: no trade, buy-and-hold where appropriate, a trend rule, a momentum rule, a mean-reversion
rule, a previous-high/low target model, and a randomized or shuffled-label benchmark "with appropriate dependence controls".
For bracket trades the decisive one is the last, implemented as **geometry-matched random entries**: it holds the stop and
target distances (in ATR) fixed and randomises only the timing [E16 A.5; atlas 13 §3.3].

### C. Mechanism
- **No trade** is the honest default when everything has negative net expectancy.
- **Buy-and-hold** measures exposure to the sample's drift (NQL +1,332 bp, BTC +15,751 bp over E16's test splits); it is not
  comparable in R units and is reported as context.
- **Rule baselines** show what a one-line rule achieves on the same engine.
- **Matched random entries** separate "the setup's timing" from "the setup's bracket": with the same D/S, hit rates match
  (within ±0.03 in 52-53 of 59 cells [E16 B.2]).
- **Placebo and mirror ledgers** in the indicator are the causal on-chart versions: placebo entries at fixed intervals with
  the setup's median geometry; mirror = the same plan in the opposite direction (atlas 11 §3.29; ARCH M23).

### D. Mathematics
- Matched random edge per event e: `edge_e = R_net(e) − (1/M) Σ_{m=1..M} R_net(e′_m)`, with e′_m drawn from the same dataset,
  split, direction, session bucket and volatility-regime state; levels copied in ATR units:
  `I′ = C_{t′} − s·(S/A_t)·A_{t′}`, `T′ = C_{t′} + s·(D/A_t)·A_{t′}`; same confirmation rule, horizon, flatten rules and costs
  [E16 A.5]. M = 10 in E16, M = 50 in R10's independent check.
- Dependence controls: CIs by day-block (or stationary) bootstrap over calendar days, clustering instruments on the same day
  [E16 A.9]; a shuffled-label benchmark must permute in blocks (or circularly shift the signal series against the outcome
  series) to preserve autocorrelation [general knowledge; atlas 11 §3.21].

### E. Data [E16 B.3] (test, net R per trade; edge vs matched random in the second column, every CI includes 0)

| Baseline | net R per trade, 5m / 15m / 1h | edge vs matched random, 5m / 15m / 1h |
|---|---|---|
| No trade | 0 (dominates every setup and every rule baseline) | — |
| B_TREND (EMA20/50 cross, 1.5 ATR stop, 2R) | −0.040 / −0.101 / −0.182 | +0.026 / −0.098 / −0.065 |
| B_MOM (48-bar momentum flip) | −0.071 / −0.030 / −0.154 | −0.007 / −0.035 / −0.029 |
| B_MR (Bollinger re-entry → SMA20) | −0.128 / −0.098 / −0.192 | −0.018 / −0.024 / +0.001 |
| B_PDHL (RTH open → nearer PDH/PDL, 1:1) | −0.230 / −0.224 / −0.213 | −0.134 / −0.131 / −0.012 |
| Buy-and-hold (context, bp over the test split) | NQL +1,332, ES +597, CL −396 (5m); BTC +15,751 (1h) | — |

In the K8-T2 universe U2 (setups + the four rule baselines × 12 variants), the best variant is never a baseline and the SPA
p-values move by ≤ 0.054 relative to U1 (RC by ≤ 0.067) [K8-T2; R10 recomputation]: adding baselines neither creates nor
removes a rejection at 5% under any of RC, SPA_c, SPA_l or SPA_u (checked by R10).

### F. Implementation
- **Offline:** E16 `e16sim.py` (baselines and matched random on the same engine); `apexstats.distance_matched_random_levels`
  for level-touch studies.
- **Pine:** a causal placebo ledger (fixed-interval entries with the setup's median S/A and D/A, resolved by the same engine)
  and a mirror ledger [ARCH M23]. Without a placebo ledger the chart may not claim "not better than random" [E16 D.2 R10].

### G. Reliability
High for the conclusion "no baseline is beaten"; the random baseline's own noise matters at the margin (R10 found
development "winners" partly produced by the M = 10 random draw).

### H. Failure
- A random baseline that ignores session or volatility regime compares a setup that fires in active hours with random bars
  in dead hours.
- A label shuffle that breaks autocorrelation gives too-narrow null distributions.
- Buy-and-hold in a trending sample makes any long-biased rule look good; report the long/short split.

### I. Validation (pre-registered for Phase 6)
**K8-X7 · Placebo-ledger equivalence.** On SUT-R, the on-chart placebo ledger's net-R distribution vs the offline matched
random distribution for the same markers: two-sample KS test and mean difference CI. *Pass:* mean difference CI within
±0.05 R and KS p > 0.05 on NQL 5m and BTC 1h. Not run here.

### J. APEX integration
No-trade, matched random, rule baselines (E2/E16), placebo and mirror: **INCLUDE-CORE** in Phase 6 [VP §3.7]. On-chart
placebo/mirror ledgers: **INCLUDE-CORE** (M23), needed before any comparative wording. Buy-and-hold: **INCLUDE-OPTIONAL**
(context only).

### K. Sources
Spec §28.2; [E16 A.5, B.2, B.3, D.2 R10]; atlas 11 §3.21, §3.29; atlas 13 §3.3; [VP §3.7]; [K8-T2] U2 rows.

---

## 4. Trading metrics (§28.3)

### A. Concept
The spec lists 20 trading metrics, gross and net separately. All are functions of the same trade outcomes; none adds
independent evidence, and several are path-dependent (atlas 17).

### B. Foundation
Definitions are standard [general knowledge; bibliographic origins of Sharpe, Sortino, Calmar not opened: unverified].
What matters for APEX is the unit (R, per trade or per day), the sampling scheme (overlapping trades, day clusters), the
guards (small n, no losses) and the comparison basis (equal n for path-dependent metrics).

### C. Mechanism
Two series are used:
- the **trade ledger** {r_i}, net R per trade in exit order (R = planned risk S at the trigger bar; atlas 17's alternative
  unit S + c gives −1 for every full loss; state which one);
- the **daily series** {d_j}, the sum of net R of trades entered on day j, zero on days without a trade, pooled over
  instruments (E16's DSR/PBO/SPA input). Daily series are what make Sharpe-type ratios and drawdowns comparable across
  setups with different frequencies.

### D. Mathematics (every metric computed for gross and for net; n = trades, J = days)

| Metric | Definition | Guards and notes |
|---|---|---|
| Trade count | n; trades per instrument-day | report skipped events by reason (risk bounds, no target, invalid fill) |
| Win rate | p̂ = #{r_i > 0}/n, Wilson CI with design effect | show beside the break-even rate p* = (S + c)/(S + D) and the geometry-matched rate S/(S + D) |
| Average win / loss | W̄ = mean(r_i ∣ r_i > 0); L̄ = mean(−r_i ∣ r_i ≤ 0) | |
| Net expectancy | Ē = (1/n)Σ r_i = p̂W̄ − (1 − p̂)L̄; CI from the day-block bootstrap and HAC, larger of the two | the decision statistic |
| Profit factor | PF = Σ_{r>0} r / ∣Σ_{r<0} r∣; PF > 1 ⇔ Ē > 0 | `na` with no losing trade ("no losses, n = …"), never ∞ |
| Maximum drawdown | Q_k = Σ_{i ≤ k} r_i; MDD = max_k (max_{m ≤ k} Q_m − Q_k) | grows with n even at zero edge (null RR 2, CRR 0.05: median 16.9 R at n = 100, 39.0 R at n = 400, 105 R at n = 1,600 [atlas 17 D6]); compare only at equal n |
| Average drawdown | mean depth over drawdown episodes (peak → recovery to that peak); also the time-average of DD_k | same caveat |
| Sharpe | SR = mean(d)/sd(d) on the daily series; annualise by √252 (CME) or √365 (BTC) only for non-overlapping daily values | per-trade SR is not annualised; overlapping trades inflate it |
| Sortino | mean(d) / √(mean(min(d, 0)²)) | `na` when no negative day |
| Calmar | annualised net R / MDD | needs ≥ 1 year of calendar span |
| Recovery factor | Σ r_i / MDD | equal-n comparisons only |
| Return distribution | quantiles q05 … q95, skewness, excess kurtosis of r_i | empirical, never normal-theory |
| Tail loss | VaR₀.₀₅ = −q₀.₀₅(r); CVaR₀.₀₅ = −mean(r ∣ r ≤ q₀.₀₅) | gap-through stops create the tail (§7) |
| Time in market | ∣∪_i [e_i, x_i]∣ / total bars (union of holding intervals) | per instrument; overlapping positions counted once |
| Turnover | entries per instrument-day; contracts per day for sized tests | |
| Consecutive losses | longest run of r_i ≤ 0 | compare with the null by simulation (iid or block-shuffled outcomes at the same p̂); a common approximation E[L_max] ≈ log_{1/(1−p̂)}(n·p̂) is general knowledge, unverified here |
| By regime / session / instrument | stratified Ē with CIs | multiple-testing control and a two-split replication rule (§6) |

### E. Data
- E16 reports win rate (Wilson), average win/loss, gross and net PF, longest losing run, q05 of net R, MFE/MAE, bars to exit
  for every cell (T.1) [E16 C.2].
- Breakdowns and the replication rule [E16 B.10]: of 605 setup × {vol regime, trend regime, session} cells with n ≥ 30 in
  both splits, 7.9% (development) and 9.4% (test) were significant against 5% nominal; **5 were significant in both splits
  with the same sign, against about 0.8 expected by chance, and all 5 were negative**. They are 4 distinct effects: E16
  counts TC_BREAKOUT 5m in regime U twice, because vol U and trend U are the same events. Of 258 instrument cells, 1 replicated
  (BTC_1h TC_RETEST, −0.158 / −0.147 R).
- Unit example (atlas 17 D6): a zero-edge RR 2 bracket (p = 1/3) has gross PF 1.000 and E 0; at CRR 0.05 net PF 0.929 and
  E −0.0476 R (unit S + c). This is the template for unit tests of any metric implementation.

### F. Implementation
- **Offline:** `apexstats.trade_summary(trades, equity, alpha)`, `max_drawdown`, `bootstrap_mean_ci`, `hac_mean_test`,
  `wilson_ci`. The strategy twin's tester reports PF, Sharpe and Sortino; Calmar is not built in [atlas 17, citing the Pine
  manual]. The tester's Sharpe and Sortino always use **monthly** return periods [Pine v6 release notes, official
  documentation, docs mirror read by R10]. They are therefore not comparable with the daily-series SR defined above; quote
  them only with that label. R10 found no mention of Calmar in the docs mirror, which agrees with "not built in".
- **Pine (indicator):** running sums over the ledger give n, p̂, W̄, L̄, Ē ± SE and PF; feasible. Sharpe/Sortino/Calmar/MDD
  are not shown on the chart [ARCH §13.1 "never shown"; atlas 17 recommendation].

### G. Reliability
Definitions are exact. As evidence they are weak at per-chart n: overlapping trades inflate n, ratios have wide sampling
error, path metrics depend on n.

### H. Failure
- Reporting win rate without the break-even and geometry rates (a 0.60 hit rate can be a losing setup with a near target).
- Annualising a per-trade Sharpe.
- Comparing MDD between setups with different trade counts.
- Reporting a regime cell because it is significant in one split; requiring same-sign replication in a second split removes
  most of them (5 of 605).

### I. Validation
Unit tests on hand-computed ledgers (atlas 17 D6, plus a ledger with no losses, one with n < 30, one with a gap-through
stop). *Pass:* exact equality; guards return `na` with the stated text. Not run here; owned by the Phase 6 harness.

### J. APEX integration
n, p̂ with p*, W̄, L̄, Ē ± CI, PF beside the ledger (M21/M26 debug panel): **INCLUDE-OPTIONAL**. Sharpe, Sortino, Calmar, MDD,
average drawdown, recovery factor, VaR/CVaR, time in market, turnover, longest losing run: **RESEARCH-ONLY** (Phase 6 and
offline reports). Annualised ratios on overlapping trades: **EXCLUDE**.

### K. Sources
Spec §28.3; atlas 17 "Performance and portfolio risk statistics" (D6); [E16 B.10, C.2]; apexstats docstrings.

---

## 5. Forecast metrics (§28.4)

### A. Concept
Every forecast target needs its own metric: point forecasts (path), probabilities (reach/touch), intervals (cone),
directions. Using a trading metric on a forecast, or a forecast metric on the wrong target, misleads.

### B. Foundation
Proper scoring rules (Brier, log loss) reward calibrated probabilities; calibration is checked by reliability tables,
calibration-in-the-large and slope; interval forecasts by coverage and width [atlas 13 §3.6-3.9, atlas 11 §3.18; general
knowledge for the interval score: Gneiting & Raftery (2007) not opened, unverified].

### C. Mechanism
APEX's Expected Path is exactly C_t (zero drift) [ARCH §0 item 7], so its MAE and RMSE equal the random walk's by
construction; reporting them as "skill" would be circular. APEX's probabilities are K3 model estimates and, where a gate
passes, K4 calibrated probabilities [atlas 13 §3.1]; its cone is an empirical quantile interval. Directional accuracy is
reported only descriptively for the scenario colour [VP §3.7].

### D. Mathematics

| Metric | Formula | Use in APEX | Caveat |
|---|---|---|---|
| Directional accuracy | (1/n)Σ 1{sign(ŷ) = sign(y)}, Wilson CI; compare with the base rate max(π, 1 − π) | descriptive only | meaningless for a zero-drift forecast; inflated by drift in the sample |
| MAE | (1/n)Σ ∣ŷ − y∣, preferably in ATR units | path vs realised | identical to the random walk by construction for C_t |
| RMSE | √((1/n)Σ (ŷ − y)²) | same | sensitive to tails |
| MAPE | (100/n)Σ ∣(ŷ − y)/y∣ | **only** for strictly positive targets far from 0 | undefined or explosive for returns, distances, P&L near 0; for price levels it is MAE scaled by price, not comparable across instruments: use MAE/ATR |
| Forecast bias | (1/n)Σ (ŷ − y) with HAC CI | any point forecast | |
| Horizon-specific error | each metric per H (e.g. 12, 24, 60 bars) | all | pooling horizons hides decay |
| Interval coverage | (1/n)Σ 1{q_lo ≤ y ≤ q_hi} vs nominal, Wilson CI with deff = V/Σp(1 − p), n_eff = n/H for overlapping windows | the U3 cone | report width (ATR) beside coverage |
| Brier score | (1/n)Σ (p_i − y_i)², Murphy decomposition | K3/K4 probabilities (outcomes O1, O5) | needs a climatology baseline (BSS) |
| Log loss | −(1/n)Σ [y ln p + (1 − y) ln(1 − p)] | same | clip p to [ε, 1 − ε] |
| Calibration | reliability table, CITL = ȳ − p̄, slope b̂ from logistic recalibration, ECE with its noise floor | K4 gate | binned ECE is biased upward at small n |
| Paired comparison | Diebold-Mariano with HAC and HLN correction | model vs baseline | overlapping horizons need h-step HAC |

### E. Data
Not tested here. Project evidence: the zero-drift path (E1, cited by ARCH: "E1 0/99" drift forecasts beat zero drift);
calibration and cone coverage (E4, E17, atlas 13 [R8-G]); VP §3.7 lists the forecast metrics per registered outcome.

### F. Implementation
`apexstats.brier_score`, `log_loss`, `brier_skill_score`, `brier_decomposition`, `reliability_table`,
`expected_calibration_error`, `calibration_slope`, `diebold_mariano`, `hac_mean_test`. On the chart: live coverage of the
cone (M20) and the K4 gate statistics (M21) [ARCH].

### G. Reliability
The metrics are exact; their sampling error with overlapping windows is large (deff 4-28 in the research [VP §5.4]).

### H. Failure
MAPE on returns; directional accuracy without the base rate; coverage without width (a huge interval always covers);
ECE without its noise floor; pooling horizons.

### I. Validation
Owned by E17/VP (coverage by H and tercile, P6 hypotheses). Not run here.

### J. APEX integration
Brier, log loss, calibration (CITL, slope, ECE) for K3/K4 outputs, interval coverage + width for the cone: **INCLUDE-CORE**
(Phase 6 and M21 gate). MAE/RMSE/bias of the path: **RESEARCH-ONLY** (identical to the random walk by construction; reported
as such). Directional accuracy: **RESEARCH-ONLY**, descriptive. MAPE on returns or distances: **EXCLUDE**.

### K. Sources
Spec §28.4; atlas 13 §3.6-3.9, §3.17; atlas 11 §3.18, §3.20; [VP §3.7, §5.4]; apexstats docstrings.

---

## 6. Overfitting controls (§28.5): multiple testing, data snooping, DSR, PBO, power

### A. Concept
"Never optimize hundreds of settings and report only the winning configuration" (spec §28.5). When N variants are tried,
the best one looks good by chance. Four complementary controls exist: (1) per-hypothesis error control (Holm, BH); (2)
family-wide tests of "does the best of N beat the benchmark" that account for the dependence between variants (White's
Reality Check, Hansen's SPA); (3) deflating the best Sharpe ratio for the number of trials (DSR); (4) checking whether the
in-sample ranking survives out of sample (PBO). A fifth, power analysis, says what a null result can rule out.

### B. Foundation
- **White (2000), "A Reality Check for Data Snooping", *Econometrica* 68(5):1097-1126** [verified-web; peer-reviewed; full
  text opened]. Null: the best of N models has no advantage over the benchmark, H₀: max_k E(f_k) ≤ 0. Statistic
  V̄ = max_k n^{1/2} f̄_k; null distribution from V̄* = max_k n^{1/2}(f̄*_k − f̄_k) under the stationary bootstrap (geometric
  block lengths with mean 1/q).
- **Hansen (2005), "A Test for Superior Predictive Ability", *Journal of Business & Economic Statistics* 23(4):365-380**
  [verified-web; peer-reviewed; text opened]. Studentizes each model and recentres only models that are not clearly poor,
  because RC's least-favourable null (all means at 0) makes it lose power when poor alternatives are included: "poor
  alternatives cannot simply be omitted" without a selection effect; the lower and upper p-values come from the choice of
  recentring threshold.
- **Kim (2021), "On the Size Control of the Hybrid Test for Predictive Ability", arXiv:2008.02318** [verified-web; preprint,
  not peer-reviewed as opened]. Summarises RC, SPA and the hybrid test (Song 2012, not opened) and shows that a later variant
  can over-reject; used here only as context for "SPA tests differ in size control".
- **Stationary bootstrap:** Politis & Romano (1994), *JASA* 89(428):1303-1313 [search-summary; not opened].
- **DSR:** Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *Journal of Portfolio Management* 40(5):94-107
  [search-summary; not opened; formula as implemented in apexstats and Monte Carlo-checked in atlas 11 §3.23].
- **PBO / CSCV:** Bailey, Borwein, López de Prado & Zhu (2017), "The Probability of Backtest Overfitting", *Journal of
  Computational Finance* 20(4) [search-summary; not opened; algorithm as implemented in `apexstats.pbo_cscv`].
- **StepM** (Romano & Wolf 2005) identifies *which* models beat the benchmark [mentioned in a secondary source only;
  unverified; not implemented].

### C. Mechanism
- Holm and BH treat each hypothesis separately; with hundreds of correlated variants they are conservative or hard to
  define (which p-value per variant?).
- RC and SPA test one family-wide hypothesis and get the dependence between variants for free from the joint bootstrap of
  all columns of the T × N matrix.
- RC compares raw means: high-variance variants dominate its maximum, and including many poor variants makes it
  conservative. SPA studentizes (each t-ratio on its own scale) and drops the recentring of variants whose t is far below
  zero.
- DSR asks whether the best Sharpe exceeds the expected maximum Sharpe of N zero-skill trials with the observed dispersion.
- PBO asks how often the in-sample best ranks below the median out of sample across all half/half block splits.

### D. Mathematics

**Data snooping (RC and SPA)** as implemented in `k8lib.reality_check_spa` (checked against both papers in this session;
one deliberate difference: the p-value counts `T* ≥ T` where Hansen writes `>`, which matters only on exact ties):
- Input: D, a T × N matrix of per-day performance relative to the benchmark (here: daily net R, benchmark 0).
  d̄_k = column means.
- Stationary bootstrap index sequences b = 1 … B (mean block 1/q); d̄*_{k,b} = resampled column means.
- **RC:** `V = max_k √T d̄_k`; `V*_b = max_k √T (d̄*_{k,b} − d̄_k)`; `p_RC = #{V*_b ≥ V}/B`.
- **SPA:** `ω̂²_k = Var_b(√T d̄*_{k,b})`; `T_SPA = max(0, max_k √T d̄_k / ω̂_k)`.
  Recentred bootstrap `Z*_{k,b} = d̄*_{k,b} − g(d̄_k)` with
  `g_u(x) = x` (upper / least favourable, RC-like), `g_c(x) = x·1{√T x/ω̂_k ≥ −√(2 ln ln T)}` (consistent),
  `g_l(x) = max(x, 0)` (lower). Equivalently the null mean used is μ̂ = x − g(x): 0, x·1{t ≤ −√(2 ln ln T)}, min(x, 0).
  `T*_b = max(0, max_k √T Z*_{k,b}/ω̂_k)`, same ω̂ as in T_SPA; `p = #{T*_b ≥ T_SPA}/B` for each g.
  `n_poor` = number of variants with t ≤ −√(2 ln ln T) (kept at their negative mean under g_c).
- At T = 750 the threshold is √(2 ln ln 750) = 1.94.

**Multiple testing** [atlas 11 §3.22]: Holm — order p_(1) ≤ … ≤ p_(m); reject while p_(i) ≤ α/(m − i + 1).
BH — largest k with p_(k) ≤ k q/m; reject 1 … k.

**DSR** [atlas 11 §3.23; `apexstats.deflated_sharpe_ratio`]:
`DSR = Φ( (SR̂ − SR₀)√(T − 1) / √(1 − γ̂₃ SR̂ + (γ̂₄ − 1)/4 · SR̂²) )`,
`SR₀ = SR̄ + √V[SR]·((1 − γ)Φ⁻¹(1 − 1/N) + γ Φ⁻¹(1 − 1/(N e)))`, γ ≈ 0.5772 (Euler-Mascheroni), N = number of independent
trials, `N̂ = ρ̄ + (1 − ρ̄)M` from the average correlation of M trials.

**PBO** [atlas 11 §3.24; `apexstats.pbo_cscv`]: split T rows into S equal blocks (S even); for each of C(S, S/2)
combinations c: IS = half the blocks, OOS = the rest; n* = argmax IS metric; ω̄_c = relative OOS rank of n*;
λ_c = ln(ω̄_c/(1 − ω̄_c)); `PBO = #{λ_c ≤ 0}/C(S, S/2)`.

**Minimum detectable effect** (one-sided α = 0.05, power 0.80) for a per-trade mean with day clustering:
`n* = deff · ((z₀.₉₅ + z₀.₈₀)·sd/δ)²`, z₀.₉₅ = 1.645, z₀.₈₀ = 0.842, and
`deff = Σ_j S_j² / Σ_i (x_i − x̄)²` with `S_j = Σ_{i ∈ day j} (x_i − x̄)` over the J day clusters (equivalently
J·Var(S_j)/Σ_i (x_i − x̄)²; deff = 1 for independent trades) [atlas 11 §3.19; `t2_rc_spa.py` line 68].
*Correction (R10-R5):* this section and PREREG T2.5 previously wrote `n·Var(cluster sums)/Σ(x − x̄)²`. That form is larger
by exactly n/J (157 / 55 / 12.5 for 5m / 15m / 1h) and would give deff 345 / 103 / 18. The code computes the correct form
(2.197 / 1.891 / 1.446). Under an iid null with the same cluster sizes it gives 1.075 / 0.893 / 1.020, as it should. The
table numbers below are therefore right, and only the written formula was wrong. PREREG.md is hashed and is not edited;
this is a wording deviation from it.

### E. Data — results

**K8-T0.3: size and power of the implementation** (500 Monte Carlo replications, B = 999, T = 750 days, mean block 5,
iid normal strategies with equicorrelation 0.3, sd 1; rejection rate at 5%; Monte Carlo SE ≈ 0.01):

| Scenario | RC | SPA_c | SPA_l | SPA_u | Pre-registered prediction | Verdict |
|---|---|---|---|---|---|---|
| S1 size: 50 strategies, all mean 0 | 0.044 | 0.060 | 0.072 | 0.060 | RC and SPA_c in [0.02, 0.08] | **PASS** |
| S2 poor alternatives: 1 at 0 + 99 at −0.10 | 0.000 | 0.006 | 0.018 | 0.004 | SPA_c in [0.01, 0.08]; RC ≤ SPA_c | **FAIL** (SPA_c 0.006 below the band; RC ≤ SPA_c holds) |
| S3 power, mixed: 1 at +0.10 + 99 at −0.10 | 0.316 | 0.542 | 0.812 | 0.330 | SPA_c > RC | **PASS** |
| S4 power, simple: 1 at +0.15 + 49 at 0 | 0.880 | 0.898 | 0.924 | 0.898 | SPA_c ≥ 0.80 | **PASS** |

Why S2 failed (L2, derived after the run): a poor model has t ≈ −0.10·√750 = −2.74 (± 1), and the recentring threshold is
−1.94, so P(t > −1.94) = Φ(−0.80) ≈ 0.21: about 21 of the 99 poor models are recentred to 0 in each replication and act as
extra null competitors. The test is then conservative in finite samples, which Hansen anticipates (the l/u bounds bracket
exactly this threshold choice). The pre-registered band was wrong; the implementation is not. Practical consequence: with
large universes of moderately bad variants (the APEX case), SPA_c errs towards "no rejection", and SPA_l (0.018 here) is the
liberal bound to report beside it.

**K8-T2: RC and SPA on E16's variant universes** (post-test re-analysis; E16's daily matrices, daily net/gross R pooled over
each family's datasets, benchmark 0; U1 = 20 setups × 12 variants, N = 240 / 240 / 228; stationary bootstrap mean block 5
days, B = 2,000, seed 20261204). "edge" = daily sum of (net R − mean net R of the event's matched random entries), finite
values only. Means are R per day.

| Family, split (T days) | Statistic | Best variant (SPA argmax, largest t) | mean | t | n_poor | p_RC | p_SPA_c | p_SPA_l | p_SPA_u |
|---|---|---|---|---|---|---|---|---|---|
| 5m dev (581) | net R | RG_VAROT k1_R2_24 | 0.026 | 0.71 | 147 | 1.000 | 0.9995 | 0.958 | 1.000 |
| 5m dev | gross R | LQ_APPROACH k1_R2_24 | 0.394 | 2.41 | 19 | 0.263 | 0.505 | 0.353 | 0.529 |
| 5m dev | edge | RG_FAILEXT k0_S_12 | 0.159 | 2.39 | 0 | 0.431 | 0.559 | 0.437 | 0.559 |
| 5m test (251) | net R | RV_EXHAUST k2_S_24 | 0.050 | 1.87 | 97 | 0.994 | 0.814 | 0.539 | 0.879 |
| 5m test | gross R | TC_PULLBACK k0_R2_12 | 0.474 | 2.17 | 25 | 0.558 | 0.727 | 0.545 | 0.746 |
| 5m test | edge | RV_SWEEP k2_S_12 | 0.901 | 2.55 | 11 | 0.196 | 0.429 | 0.291 | 0.434 |
| 15m dev (581) | net R | EX_ORB k1_R2_12 | 0.081 | 2.36 | 55 | 0.960 | 0.505 | 0.346 | 0.570 |
| 15m dev | gross R | EX_ORB k1_R2_12 | 0.092 | 2.66 | 7 | 0.585 | 0.341 | 0.255 | 0.348 |
| 15m dev | edge | EX_ORB k1_R2_12 | 0.082 | 2.30 | 0 | 0.796 | 0.659 | 0.537 | 0.659 |
| 15m test (252) | net R | TC_MOMENTUM k1_R2_24 | 0.061 | 1.98 | 58 | 0.980 | 0.765 | 0.629 | 0.841 |
| 15m test | gross R | TC_MOMENTUM k1_R2_24 | 0.067 | 2.17 | 30 | 0.549 | 0.660 | 0.538 | 0.709 |
| 15m test | edge | LQ_APPROACH k1_R2_24 | 0.280 | 2.16 | 22 | 0.681 | 0.713 | 0.591 | 0.735 |
| 1h dev (3,058) | net R | EX_COMPRESS k1_R2_24 | 0.022 | 2.14 | 101 | 0.986 | 0.642 | 0.362 | 0.802 |
| 1h dev | gross R | EX_COMPRESS k1_R2_24 | 0.035 | 3.33 | 20 | **0.026** | 0.054 | **0.041** | 0.060 |
| 1h dev | edge | LQ_POST_CONT k1_R2_12 | 0.040 | 3.52 | 7 | 0.305 | **0.029** | **0.023** | **0.031** |
| 1h test (1,305) | net R | TC_MOMENTUM k1_R2_24 | 0.019 | 1.86 | 109 | 1.000 | 0.795 | 0.484 | 0.924 |
| 1h test | gross R | EX_COMPRESS k1_R2_12 | 0.032 | 3.02 | 5 | 0.861 | 0.152 | 0.087 | 0.154 |
| 1h test | edge | EX_COMPRESS k1_R2_12 | 0.038 | 3.22 | 5 | 0.628 | 0.087 | 0.065 | 0.088 |

Pre-registered checks:
- **H2.1 PASS (6 of 6):** net R, RC p > 0.10 and SPA_c p > 0.10 in every cell (RC 0.96-1.00, SPA_c 0.505-0.9995).
- **H2.2 PASS (6 of 6):** gross R, SPA_c p > 0.05 in every cell. The 1h development cell passes the pre-registered criterion
  but is not merely borderline: RC (0.0255) and SPA_l (0.041) both **reject** at 5%, and only SPA_c (0.0535) and SPA_u (0.060)
  do not. The column "Best variant" is the SPA argmax (largest t). RC's statistic is the largest *mean*, whose argmax in this
  cell is LQ_APPROACH k0_R2_24 (mean 0.083, t 3.01) [R10-R6]. The best gross variant on 1h test is EX_COMPRESS with the
  12-bar horizon, SPA_c 0.152, RC 0.86: no replication. This is gross R before costs; the same cell on net R has SPA_c 0.642.
- **H2.3 PASS (5 of 6):** edge vs random, SPA_c p > 0.05 except 1h development (SPA_c 0.029; LQ_POST_CONT k1_R2_12,
  t = 3.52, 0.040 R per day). On 1h test the best edge variant is a different setup (EX_COMPRESS k1_R2_12) with SPA_c
  0.087. A development rejection that does not replicate is what a 6-cell family at 5% produces about a quarter of the
  time (1 − 0.95⁶ = 0.26, treating cells as independent). Across all 18 statistic cells the figure is 1 − 0.95¹⁸ = 0.60. Under
  the PREREG (T2.6) it promotes nothing and is reported to the red team.
- **Sensitivity:** mean block 10 days gives the same picture (1h dev edge SPA_c 0.022; 1h dev gross RC 0.0285, SPA_c 0.059).
  U2 (adding the 4 rule baselines × 12 variants, N = 288 / 288 / 276) changes p-values by at most 0.067 (RC, 1h test edge 0.628 → 0.694; SPA_c at most
  0.054, 15m test gross) [R10 recomputation from t2_rc_spa.csv]. The 1h dev edge SPA_c becomes 0.034, and the 1h dev gross
  RC 0.029.
- **RC vs SPA in practice:** in the 1h dev edge cell RC gives 0.30 but SPA_c 0.029: the best t-ratio belongs to a
  low-variance variant whose raw mean is not the largest. This is the studentization effect Hansen describes, on real data.
- Caveat: the edge statistic uses only events with a finite matched-random value; matched-random coverage for k = 1 and
  k = 2 variants is incomplete [E16 B.0 R10 note], so the edge universe is not identical to the net-R universe.

**E16 DSR and PBO** [E16 B.4] (N = 240 / 240 / 228 variants per family):
- Largest DSR of a primary variant: 0.0007 (development), 0.0015 (test). Best variant per family differs between splits;
  their undeflated PSR(SR > 0) is 0.75-0.99, the gap deflation exists to close. With the null SR spread 1/√T instead of the
  observed spread, best-variant DSR rises to 0.015-0.28, still far below 0.95.
- PBO (CSCV, S = 16): development 0.20 / 0.41 / 0.19, test 0.32 / 0.48 / 0.10 (5m / 15m / 1h). With apexstats' drop-first
  convention: 0.15 / 0.33 / 0.19 and 0.44 / 0.48 / 0.08. PBO < 0.5 here means the ranking is partly stable, and the stable
  part is mechanical (confirmed, 2R variants trade 60-80% less and lose less to costs), not that a profitable variant exists.
- Multiple testing: 0 of 59 primary tests pass BH (q = 0.10) or Holm; smallest development p 0.010; 3 nominal p < 0.05 =
  59 × 0.05 [E16 B.1].

**K8-T2.5: minimum detectable edge** (development, primary variant k0_S_24, all setups pooled; δ in R per trade):

| Family | n trades | sd (R) | deff | trades per instrument-day | n* (δ = 0.02) | n* (0.05) | n* (0.10) |
|---|---|---|---|---|---|---|---|
| 5m | 91,186 | 1.428 | 2.20 | 120.5 | 69,302 | 11,088 | 2,772 |
| 15m | 31,539 | 1.440 | 1.89 | 41.7 | 60,617 | 9,699 | 2,425 |
| 1h | 37,792 | 1.324 | 1.45 | 10.6 | 39,176 | 6,268 | 1,567 |

For a single setup at about one trade per instrument-day (deff ≈ 1), n* for δ = 0.05 R is
(2.487 × 1.32-1.44 / 0.05)² ≈ 4,300-5,100 trades, i.e. **17-20 years of one chart**; δ = 0.02 R needs 6.25× more. Small,
real edges in single setups are therefore undetectable on the data that exists; only pooled or cross-instrument designs
reach the required n, and they reintroduce selection across instruments.

**Other §28.5 items** (evidence from the project):
- *Parameter instability:* the best variant per family differs between development and test in all three families
  [E16 B.4]; walk-forward picks different setups in every fold [E16 B.5].
- *Hyperparameter search bias:* E16 declared 708 variants plus 12 baseline cells, 21 abstention tests and 59 FAST/BALANCED
  comparisons before any outcome [E16 A.11, B.4]. DSR's N counts only the setup variants (240 / 240 / 228 per family); the
  baseline cells, abstention tests and FAST/BALANCED comparisons are not in N. E16's BH/Holm step covers the 59 primary
  setup tests only (60 declared, EX_ORB 1h n.a.) [E16 A.9, B.1]; the other comparisons rely on their own pre-registered criteria, without a family-wide
  correction [R10 correction].
- *Regime dependence:* stratified cells need two-split same-sign replication; 5 of 605 replicate, all negative
  [E16 B.10].
- *Selection bias:* every dataset is reported, including failures; exclusions are the pre-listed DATA_CATALOG ones
  [VP §5.11]; post-hoc exclusions are labelled (DATA_ENGINEERING §3).
- *Survivorship bias:* DATA_ENGINEERING §7.

### F. Implementation
- **Offline:** `k8lib.reality_check_spa(D, B=2000, mean_block=5, seed)` returns `p_rc`, `p_spa_c`, `p_spa_l`, `p_spa_u`,
  `best`, `best_t`, `n_poor`; `apexstats.deflated_sharpe_from_trials`, `pbo_cscv`, `holm`, `benjamini_hochberg`,
  `effective_number_of_trials`, `min_track_record_length`. Recommended: move `reality_check_spa` into apexstats (not done
  here; apexstats is shared research code and was not edited by this key).
- **Pine:** not applicable (no configuration search happens on the chart). Phase 6 runs these on any re-tuned value
  [VP §5.7].

### G. Reliability
RC and SPA: correct size and power in T0.3 except the known finite-sample conservativeness of SPA_c with many moderately
poor alternatives. On real data their conclusions agree with E16's DSR/BH results. All four controls point the same way.

### H. Failure
- Leaving poor variants out of the universe after seeing them (selection) — Hansen's warning; K8-T2 kept every variant.
- Using T = number of trades instead of days with clustered trades; daily aggregation handles intraday clustering, the block
  bootstrap handles serial dependence.
- Interpreting PBO < 0.5 as "a good strategy exists".
- Counting only the variants of the final study: earlier studies on the same data (E2: 0 of 8 signal families; E4; E16)
  add to the effective N. The data are now heavily mined; any future positive claim needs fresh data.
- SPA_c's conservativeness with large universes (T0.3 S2) can hide a real winner; report SPA_l beside it.

### I. Validation (pre-registered for Phase 6)
**K8-X8 · Data-snooping control for any Phase 6 configuration search.** Every re-tuned APEX value (VP P6-M2, M3, P1) reports:
the number of configurations tried; the T × N daily matrix; p_RC, p_SPA_c, p_SPA_l (B = 2,000, block from
`optimal_block_length`); DSR with N̂; PBO (S = 16, purge ≥ H). *Decision:* a configuration is "better than the default"
only if SPA_c p < 0.05 with the default as the benchmark (D = configuration minus default) **and** PBO < 0.5 **and** the
fresh-window replication holds. Not run here.

### J. APEX integration
Holm/BH within declared families, DSR, PBO, RC/SPA for any search, MDE beside every null: **INCLUDE-CORE** (Phase 6
protocol, M21 for the on-chart gates' own n requirements). StepM: **RESEARCH-ONLY** (not implemented, unverified source).

### K. Sources
White (2000) [verified-web, peer-reviewed]; Hansen (2005) [verified-web, peer-reviewed]; Kim (2021) arXiv:2008.02318
[verified-web, preprint]; Politis & Romano (1994), Bailey & López de Prado (2014), Bailey, Borwein, López de Prado & Zhu
(2017), Romano & Wolf (2005) [search-summary / secondary mention; not opened]. [K8-T0.3] `t0_synthetic.py` →
`out/t0_synthetic.json`; [K8-T2] `t2_rc_spa.py` → `out/t2_rc_spa.{csv,json,log}`, `out/t2_mde.csv`. [E16 A.11, B.1, B.4,
B.5, B.10]; atlas 11 §3.19, §3.22-3.24.

---

## 7. Realistic fills, costs and gross vs net (§20.3 via §28)

### A. Concept
"Never treat a candle touching an entry price as proof a realistic trade would have filled there" (spec, quoted by
atlas 16). A bar shows only O, H, L, C: it cannot show queue position, the order of high and low, or what traded at a level.
A fill contract states what the backtest assumes and must be identical across the chart ledger, the Python reference and the
strategy twin.

### B. Foundation
- Market orders fill at the next available price plus half the spread plus slippage; stop orders become market orders when
  triggered and fill at the trigger price or worse, at the open when price gaps through; limit orders are price-guaranteed
  but not execution-guaranteed: a certain fill needs a trade-through [atlas 16 order-type model; general market mechanics,
  educational].
- Exact-touch share at a level falls with the number of ticks per ATR: P(exact touch) ≈ 2.1/G for G ≥ 8 [atlas 16, R4a-T5:
  ES 1m 24.6%, ES 5m 11.0%, NQ 1m 5.4%].
- Touch vs trade-through hit-rate gap for random levels: +0.05 to +0.82 pp (largest where the tick is coarse relative to the
  range) [atlas 16, study x1_tv_validation].
- Same-bar ambiguity: when both stop and target lie inside one bar, the order is unknown; stop-first is conservative; even the
  best rule misorders about 11% of double-touch bars [atlas 16 "intrabar path rule"].

### C. Mechanism
Optimistic fills (touch targets, signal-close entries, no slippage, target-first ties) inflate hit rates and R; pessimistic
ones understate them. Because APEX's expected net R is near −c/S, a fill bias of a few hundredths of an R decides the sign of
a marginal result.

### D. Mathematics — the fill contract (long; short mirrors)

| Element | E16 / ARCH O7 (reference) | `apexstats.backtest` (current code) | Recommended for APEX |
|---|---|---|---|
| Entry | market at O_{t+1+k}; skipped and counted if that open is at/beyond I or T, or if a flatten point lies between | market at open[t+1]; if an absolute stop is breached at the entry open → immediate exit at that open; if an absolute target is reached at the entry open → exits as a filled **target** | E16/O7: skip and count invalid fills |
| Target | H_b ≥ T + 1 tick (trade-through), fill at T; gap beyond T → fill at the open | **touch**: `hh >= tp` (line 1410), fill at T, limit cost | trade-through (≥ 1 tick) |
| Stop | L_b ≤ I → fill at I (cost model carries slippage); gap beyond I → fill at the open | fill at I plus market cost; gap → open | fill at the worse of I and the bar's open, minus ε slippage ticks: `fill = min(I, O_b) − ε·tick` for a long stop (O_b < I only on a gap) [atlas 16] |
| Same bar | stop first (ties counted) | `same_bar='stop_first'` default | stop first; report tie count |
| Time exit | close of bar e + H − 1 | market at open[e + H] | either, stated; E16 convention for comparability with project results |
| Breaks | flatten at gaps > 4 h and at segment breaks (rolls, holes) | `force_exit[j]` at close[j]; `entry_blocked` | flatten before a declared break or flag hold-through risk (§7.E) |
| Costs | round trip once per trade: BASE ES 0.615, NQ 0.913, YM 3.15, RTY 0.340, CL 0.026 points; BTC 12.5 bp. STRESS ES 1.365, NQ 1.788, YM 6.15, RTY 0.665, CL 0.056; BTC 17 bp [E12 A3] | `InstrumentSpec` per side; market vs limit cost; `cost_scenario(spec, 'base'/'stress'/'low')` | BASE primary, LOW and STRESS as sensitivity |
| Limit entries | not tested (non-fill risk unmeasurable from OHLC) | not supported | if offered: conservative mode = unfilled on exact touch; report both modes [atlas 16] |

Cost per unit of risk and the zero-edge drag [atlas 17]: `CRR = c/S`; `drag_R = −c/(S + c)`; bands OK < 0.05, MARGINAL
0.05-0.10, POOR ≥ 0.10. Gross vs net: `R_net = R_gross − c/S` per trade (unit S).

### E. Data
- **Gross vs net** [E16 B.2]: gross −0.010 / −0.029 R per trade (development / test, cell averages), net −0.091 / −0.105.
  Costs take 0.01-0.29 R per trade (more for tight stops: RV_SWEEP 0.80 ATR, TC_RETEST 0.81 ATR). 4 of 59 cells have a
  positive test mean at STRESS cost. In K8-T2 the gross universe comes closest to a rejection: on 1h development RC rejects
  (p 0.026) and SPA_l rejects (0.041), but the pre-registered SPA_c does not (0.054), and test does not replicate. The net
  universe is nowhere near (SPA_c ≥ 0.505). Costs are what separate "close to random" from "clearly negative".
- **Cost drag predicts net R; the "trade quality" ratio failed** [E12 via atlas 17]: TQ ranked outcomes backwards because a
  tight stop raises TQ and the cost per unit of risk together.
- **Gap risk** [E12 B0/T4b via atlas 16]: a 1h structural stop held over a weekend was jumped on 13-16% of weekends on the
  E-minis in 2025-26 (NQ 2023-25: 3.7%), median overshoot 0.9-1.6 R; over the daily halt 0-1.6%. 5m-type stops: weekend
  18-41%.
- **Event bars** [E12 via ARCH N4]: release-minute ranges were 3.7× (FOMC) and 2.7× (NFP) normal; tier-A windows block
  markers.
- **Touch vs trade-through:** +0.05 to +0.82 pp hit rate on random levels [atlas 16]. The size of the apexstats-vs-E16
  discrepancy on E16's own events is **not tested here** (K8-X9).

### F. Implementation
- **Offline:** E16 `e16sim.py` implements the reference contract; `apexstats.backtest` needs a target-rule parameter
  (`'touch'` / `'through'` with a tick count) and an `invalid_entry='skip'` option to match it (recommended; not changed by
  this key).
- **Pine (indicator ledger, M23):** stop on touch (`low ≤ I`), target on `high ≥ T + syminfo.mintick`, gap fills at the
  open, stop first on ties [ARCH §12.1 row 7; VP test 40 "equality is not a trade-through"].
- **Pine strategy twin (trade mode):**
  - `process_orders_on_close = false`, so entry is at the next open. `true` belongs to atlas 16's *forecast* mode only and
    is the signal-close entry that §7.H lists as a failure for trade statistics.
  - `slippage` is a const int number of ticks applied to market and stop fills; the fractional remainder and the
    half-spread are carried as commission.
  - Target limit **at T** with `backtest_fill_limits_assumption = 1`. Per the reference manual, limit orders "are only
    filled if the market price exceeds the order's limit level by the specified number of ticks", and the concepts page
    says the fill is "at that level". That is exactly E16's H ≥ T + 1 tick with a fill at T.
  - The alternative atlas 16 lists, a limit at `T + side·mintick` with default limit fills, triggers on the same bars but
    fills one tick better than the E16 contract. Do not use it for parity.

  Sources: atlas 16 "strategy-twin fill contract", corrected here; Pine v6 reference manual `strategy()` and concepts
  "Strategies", official documentation, docs mirror read by R10. Not compiled here (no TradingView compiler in this
  environment).

### G. Reliability
The contract is conservative and explicit. Slippage magnitudes are assumptions (no quote data exists locally or in Pine)
until users enter measured fills [atlas 16].

### H. Failure
- Touch-filled targets and target-first ties overstate hit rates; the overstatement is largest on coarse-tick instruments and
  short timeframes.
- Entering at the signal close (`process_orders_on_close` in a forecast twin) uses a price the decision could not have
  obtained.
- Holding through weekends with intraday stops without the gap term understates tail loss.
- Mixing engines with different contracts inside one comparison (apexstats touch vs E16 trade-through).

### I. Validation (pre-registered; not run here)
**K8-X9 · Fill-rule sensitivity.** Re-run E16's primary-variant events through `apexstats.backtest` with (a) its current touch
rule and (b) a 1-tick trade-through rule, same entries, stops, horizon and costs. *Prediction:* hit rate (a) − (b) between
0 and +1 pp per family; mean net R difference ≤ 0.01 R; E16's per-cell net R reproduced within 0.005 R under (b) once the
time-exit and invalid-entry conventions are aligned. *Data:* E16 event pickles. A larger difference is a defect to fix
before Phase 6 uses apexstats for R records.

### J. APEX integration
Trade-through targets, stop on touch with slippage, gap fills at the open, stop-first ties, invalid fills skipped and counted,
BASE/LOW/STRESS cost scenarios, gross and net always both: **INCLUDE-CORE** (M22, M23 ledgers; Phase 6). Hold-through-break
flag with measured gap probability: **INCLUDE-CORE** (M22) [atlas 16]. Limit-entry fills: **RESEARCH-ONLY** (both modes
reported). Touch-filled targets: **EXCLUDE**.

### K. Sources
Spec Part XII, §28; atlas 16 (order types, exact-touch law, slippage model, gap risk, intrabar path rule, strategy twin);
atlas 17 (CRR, presets); [E12 A3, B0, C5 via atlas 16/17]; [E16 A.4, B.2]; `apexstats.backtest` code (lines 1310-1460,
read in this session).

---

## 8. Reproducibility and reporting contract

Every backtest result in APEX reports, in this order [VP §5.14 extended]:
1. **Pre-registration:** hypothesis, population, event time, features, outcome, horizon, benchmark, costs, exclusions,
   statistical test, split (spec §27.2) — written and hashed before results.
2. **Data:** dataset ids, windows, `apexdata` version, data SHA-256 (DATA_ENGINEERING §2).
3. **Code:** script SHA-256, package versions, seeds, exact command.
4. **Counts:** events, skipped events by reason, trades, days, instruments.
5. **Results:** gross and net, BASE and STRESS, CIs (bootstrap and HAC), n, MDE.
6. **Multiplicity:** number of variants tried (including earlier studies on the same data), BH/Holm, DSR, PBO, RC/SPA.
7. **Deviations:** every change after the freeze, with both texts and whether it happened before or after the test was read.
8. **Negative results** in full (spec Part XXVII 11).

K8's own compliance: PREREG hashed 2026-12-04 before results; scripts and outputs in
`apex/validation/python/kb/K8_signal_bt_data/`; seeds fixed (T0.3 per-scenario seeds, T2 seed 20261204); deviations in
SIGNAL_ENGINEERING §8 and DATA_ENGINEERING §10.

---

## 9. Ranked recommendations for APEX

| # | Feature | Decision | Module | Evidence | Rationale |
|---|---|---|---|---|---|
| 1 | Chronological train/validation/test, purge + embargo from label end, single-use test | INCLUDE-CORE | Phase 6, M21 | L2 [E16 A.8, B.5] | leakage and test re-use are the main sources of false edges |
| 2 | Geometry-matched random entries, placebo and mirror ledgers as primary baselines | INCLUDE-CORE | M23, Phase 6 | L2 [E16 A.5, B.2] | separates timing from bracket geometry |
| 3 | Gross and net always separate; BASE/LOW/STRESS | INCLUDE-CORE | M22, Phase 6 | L2 [E16 B.2, E12] | costs decide the sign |
| 4 | RC + SPA (c, l) on every configuration search, beside DSR and PBO | INCLUDE-CORE | Phase 6 (k8lib) | L2 [K8-T0.3, T2] | family-wide control with dependence; SPA has power RC lacks |
| 5 | MDE stated beside every null | INCLUDE-CORE | Phase 6, ledger text | L2 [K8-T2.5] | a null on 3 months of data cannot exclude 0.05 R |
| 6 | Trade-through targets, stop-first ties, invalid fills skipped | INCLUDE-CORE | M23, Phase 6 | L2 [atlas 16], L1 code read | conservative, consistent contract |
| 7 | Align `apexstats.backtest` with the E16/O7 contract (target rule, invalid entry, time exit) | INCLUDE-CORE (research tooling) | Phase 6 tooling | L1 code read | current touch rule overstates targets |
| 8 | Ledger statistics n, p̂ with p*, W̄, L̄, Ē ± CI, PF | INCLUDE-OPTIONAL | M21/M26 | L3 definitions | descriptive, per-chart |
| 9 | Sharpe/Sortino/Calmar/MDD/CVaR/time in market/turnover | RESEARCH-ONLY | offline | L3 | path-dependent, n-dependent, not chart material |
| 10 | Brier/log loss/calibration/coverage + width | INCLUDE-CORE | M20, M21, Phase 6 | atlas 13 | proper scoring for probabilities and intervals |
| 11 | MAE/RMSE of the zero-drift path; directional accuracy | RESEARCH-ONLY | offline | L2 | identical to random walk by construction; descriptive |
| 12 | MAPE on returns/distances; annualised ratios on overlapping trades; touch-filled targets | EXCLUDE | — | L2 | mathematically inappropriate or optimistic |
| 13 | StepM (which variants beat the benchmark) | RESEARCH-ONLY | — | unverified source | not implemented |

---

## 10. Open issues

1. SPA_c is conservative with many moderately poor variants (T0.3 S2: 0.006); report SPA_l beside it; consider Romano-Wolf
   StepM after verifying the primary source.
2. The 1h development edge-vs-random SPA rejection (LQ_POST_CONT k1_R2_12, SPA_c 0.029) did not replicate on test; it is
   post-test and promotes nothing; flagged to the red team.
3. Matched-random coverage for k = 1 / k = 2 variants is incomplete [E16 B.0 R10], so the edge universe differs from the net
   universe.
4. `apexstats.backtest` vs E16 fill contract (touch target, entry-open exits, time-exit bar): quantify with K8-X9 and align.
5. `reality_check_spa` lives in `k8lib.py`; move into apexstats with unit tests.
6. Primary texts of Politis-Romano, DSR and PBO papers not opened in this session (formulas rely on apexstats and atlas 11's
   Monte Carlo checks).
7. No TradingView compiler or platform access: the strategy-twin contract is specified, not executed.
8. (R10) The 1h development gross-R cell is rejected by RC (0.026) and SPA_l (0.041) but not by the pre-registered SPA_c
   (0.054). It is before costs and did not replicate on test, so it promotes nothing. Any future study that re-uses the
   E16 1h development window must count it as a seen result.

---

## 11. Sources

| Source | Type | How verified |
|---|---|---|
| White, H. (2000). A Reality Check for Data Snooping. *Econometrica* 68(5), 1097-1126 | peer-reviewed | opened (full text, university-hosted copy) by the author R10b; not re-opened by the red team R10 |
| Hansen, P. R. (2005). A Test for Superior Predictive Ability. *Journal of Business & Economic Statistics* 23(4), 365-380 | peer-reviewed | opened (full text) by the author R10b; not re-opened by R10. R10 checked that `k8lib` implements the g_l / g_c / g_u recentring and the √(2 ln ln T) threshold as stated in §6.D |
| Kim, D. (2021). On the Size Control of the Hybrid Test for Predictive Ability. arXiv:2008.02318 | preprint | opened by the author R10b; not re-opened by R10 |
| Politis, D. N. & Romano, J. P. (1994). The Stationary Bootstrap. *JASA* 89(428), 1303-1313 | peer-reviewed | search-summary only; not opened |
| Bailey, D. H. & López de Prado, M. (2014). The Deflated Sharpe Ratio. *J. Portfolio Management* 40(5), 94-107 | peer-reviewed | search-summary only; formula via apexstats and atlas 11 MC checks |
| Bailey, Borwein, López de Prado & Zhu (2017). The Probability of Backtest Overfitting. *J. Computational Finance* 20(4) | peer-reviewed | search-summary only; algorithm via apexstats |
| López de Prado, M. (2018). *Advances in Financial Machine Learning*, ch. 7 | book (educational/practitioner) | search-summary and package documentation only |
| Romano, J. P. & Wolf, M. (2005). StepM | peer-reviewed | secondary mention only; unverified |
| Gneiting & Raftery (2007), interval/proper scoring | peer-reviewed | not opened; unverified |
| `apex/research/experiments/E16_setups.md`, `E12_tradeability.md` | project experiments | read in this session (E12 A3/B0 sections) |
| `apex/MARKET_KNOWLEDGE_BASE/11, 13, 16, 17` | project atlas | relevant sections read in this session |
| `apex/validation/python/apexstats.py` | project code | functions and docstrings read in this session |
| [K8-T0.3, T2, T2.5] | tests of this key | `apex/validation/python/kb/K8_signal_bt_data/` |

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10. Verdict for this document: **pass with fixes**. The K8 numbers reproduce
and the RC/SPA implementation is correct. The MDE formula was written wrongly, although the code is right. One rejection was
described as "borderline", one coverage claim about DSR overreached, and the strategy-twin settings conflicted with §7.H and
with the E16 fill. New tests were pre-registered in `apex/validation/python/kb/K8_signal_bt_data/R10_PREREG.md` (sha256
`738bed4a…`, hashed 2026-12-10T18:49:47Z before running). Code is in `r10_redteam.py` and `r10_redteam_e16.py`, with
outputs in `out/r10_redteam*.{json,log}`.

### Changes made
1. **§6.D MDE formula:** `deff = n·Var(cluster sums)/Σ(x − x̄)²` is replaced by `Σ_j S_j²/Σ(x − x̄)²`, which is what
   `t2_rc_spa.py` line 68 computes. R10-R5 shows the written form is larger by exactly n/J (157.2 / 54.6 / 12.5): it would
   give deff 345 / 103 / 18 instead of the published 2.197 / 1.891 / 1.446. Under an iid null with the same day clusters
   the code's form gives 1.075 / 0.893 / 1.020, as it should. The table is correct. The PREREG T2.5 wording is the same
   error; it is hashed, so it is not edited, and it is recorded as a deviation (SIGNAL §8 item 6).
2. **§6.E H2.2 and §7.E:** the 1h development gross-R cell is now described as rejected by RC (0.0255) and SPA_l (0.041),
   not by the pre-registered SPA_c (0.0535). It is still a PASS under the pre-registered criterion. The table header now
   says "Best variant" is the SPA argmax. In that cell RC's argmax is LQ_APPROACH k0_R2_24 [R10-R6].
3. **§6.E sensitivity and §3.E:** U2 moves p-values by at most 0.067 (RC, 1h test edge 0.628 → 0.694), not "0.06". For
   SPA_c the maximum is 0.054. R10 checked that no p-value crosses 0.05 between U1 and U2, and that no baseline is ever the
   argmax.
4. **§6.E:** "DSR's N counts them" is removed. N is the 240 / 240 / 228 setup variants. The baselines, the 21 abstention
   tests and the 59 FAST/BALANCED comparisons are outside N and outside E16's BH/Holm step [E16 A.9].
5. **§6.E:** the "about a quarter" chance is made explicit (1 − 0.95⁶ = 0.26), and the 18-cell figure is added
   (1 − 0.95¹⁸ = 0.60), both assuming independence.
6. **§7.D stop row:** "fill at max(I, …)" contradicted its own formula. It now reads: the worse of I and the open, minus
   ε ticks, i.e. `min(I, O_b) − ε·tick` for a long.
7. **§7.F strategy twin:**
   - Trade mode is `process_orders_on_close = false`; `true` is atlas 16's forecast mode only and is the failure §7.H
     names.
   - Target limit at T with `backtest_fill_limits_assumption = 1` reproduces E16's "H ≥ T + 1 tick, fill at T". The
     alternative, a limit at T + mintick, fills one tick better.
   - Both points are supported by quotes from the reference manual and the Strategies page.
8. **§4.F:** the Strategy Tester's Sharpe/Sortino use monthly periods (release notes), so they are not the daily SR of §4.D.
9. **§0 row 3:** 4,300-5,000 → 4,300-5,100 independent trades ((2.487·1.44/0.05)² = 5,130). **§4.E:** the 5 replicated
   regime cells are 4 distinct effects. **§10:** added item 8. **§11:** White, Hansen and Kim are marked as opened by the
   author, not re-opened by R10.

### Reproduced
- **T0.3 and T2 re-run** in a scratch copy (apexvenv: Python 3.13.18, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1):
  - All four T0.3 scenarios are identical. S1: 0.044 / 0.060 / 0.072 / 0.060. S2: 0 / 0.006 / 0.018 / 0.004.
    S3: 0.316 / 0.542 / 0.812 / 0.330. S4: 0.880 / 0.898 / 0.924 / 0.898.
  - `t2_rc_spa.csv` and `t2_mde.csv` are identical except the run-time column.
  - Every cell of the §6.E table matches.
- **`k8lib.reality_check_spa` read against Hansen's construction:**
  - g_l = max(d̄, 0); g_c = d̄·1{t > −√(2 ln ln T)}; g_u = d̄.
  - Studentised statistic; stationary bootstrap. Correct as specified.
  - Threshold at T = 750 is 1.944; P(poor model recentred) = Φ(−0.80) = 0.213 (R10-R1). The S2 explanation holds.
- **MDE re-derived:** 2.20 × ((1.645 + 0.842)·1.428/0.05)² = 11,099 vs the table's 11,088 (the table uses the unrounded
  deff 2.1972 and sd 1.4282). Single setup: 4,337-5,130 trades.
- **`apexstats` read:**
  - `backtest` lines 1310-1460: touch target `hh >= tp` (line 1410); horizon exit at `o[e + H]`; a target reached at the
    entry open exits as "target". §0 row 8 is correct.
  - `purge_embargo` counts the embargo from the label end. DSR at line 838.
  - All 35 function names in the §1 tool map exist.
- **E16 and atlas citations checked:** B.1-B.5 and B.10 figures; atlas 16 R4a-T5 (2.1/G, 24.6% / 11.0% / 5.4%) and the
  x1_tv_validation +0.05 to +0.82 pp; atlas 17 D6 (net PF 0.929, E −0.0476 R; null MDD 16.9 / 39.0 / 105 R). All match.
- **Lookahead:** T2 uses E16's already-computed daily matrices and is a declared post-test re-analysis. No new selection on
  test data.

### Residual concerns
- White (2000), Hansen (2005) and Kim (2021) were opened by the author. R10 did not re-open them; only the implementation
  was checked against the formulas stated here. Politis-Romano, DSR and PBO primary texts remain unopened (search summaries).
- Atlas 16's forecast-mode line still lists the limit at `edge + side·mintick` as equivalent to
  `backtest_fill_limits_assumption = 1`. It is one tick more favourable, so atlas 16 should be corrected by its owner.
- The strategy twin is still not compiled or executed (no platform). K8-X9 (apexstats touch vs trade-through on E16 events)
  is not run, so the size of the engine discrepancy is unknown.
- All T2 evidence is on spent splits. The 1h gross RC rejection must be carried as a seen result.
