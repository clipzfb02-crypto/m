# 21 · Risk Mathematics (KB track K7)

- **Owner:** R4c, the risk-mathematics specialist (track `K7_risk_math`).
- **Written:** 2026-12-04. Status: complete draft, ready for red-team review.
- **Spec coverage:** APEX ∞ Part XII §20, §20.1, §20.2 and §20.3.
- **Code and outputs:** `apex/validation/python/kb/K7_risk_math/`.
  - The pre-registration is `PREREG.md`; its SHA-256 history is in `out/prereg.sha256`.
  - Every number below that is marked TESTED HERE comes from a file in `out/`. The file is named next to the number.

**This document builds on four sources and does not repeat them:**
- Atlas doc 17, `apex/MARKET_KNOWLEDGE_BASE/17_risk_transaction_costs.md`. It owns:
  - the cost model and presets;
  - CRR, CRR′, CMR and the tradeability gate;
  - BE, the minimum viable stop and L_real;
  - the position-size formula `q`;
  - ledger R̄ ± SE;
  - the COMPLETE / ESTIMATED / INCOMPLETE state machine.
- `APEX_ARCHITECTURE.md` §11 (M22) and §7, the typed-number grammar.
- `APEX_MATHEMATICS.md`, which owns "direction is not profitability" and F-63, the O7 fill rules.
- Evidence-ledger rows 203-211 in `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md`.

**What this document adds:**
- the mathematics of sizing, Kelly, drawdown, ruin, the performance ratios, VaR/ES and correlated risk;
- a pre-registered test programme on real data and Monte Carlo (T0-T5);
- the exact specification of the optional risk panel (§12).

**How to read the tags:**
- **[L1]-[L5]** are the APEX ∞ §1.3 evidence levels. L5 is never stated as fact.
- **Sources:**
  - [PR] peer-reviewed;
  - [WP] working paper (not peer-reviewed);
  - [OD] official documentation;
  - [ED] educational or textbook;
  - [PH] practitioner hypothesis.
- **Verification status of a source:**
  - "opened (K7)": the record or text was opened by this track;
  - "study-verified": verified by the DOL study, `trade_mgmt.final.md`;
  - "unverified": not opened; standard result only.
- **Status of a result:**
  - **TESTED HERE**: pre-registered, with the script, n and CI given;
  - **POST-HOC**: run after seeing results; descriptive; decides nothing;
  - **not tested here**.

---

## 0. The answer in brief

1. **A high win rate with negative EV is the normal case for small targets, not an edge case.** [TESTED HERE, T1]
   - **Set-up:** random-direction brackets, 12 datasets (CME 1m/1h, NQ 2022-25 1m/1h, BTC 1h), target ≤ 0.5 × stop (C1-C3), realistic costs, stop-first rule.
   - **Gross win rate:** 0.617-0.761 in all 36 cells.
   - **Net EV:** negative in all 36. The CI upper bound is < 0 in 36/36, and in both chronological halves in 36/36.
   - **Example:** NQ 1m, target 0.5 ATR, stop 1.5 ATR, n = 405,621. Net win rate 0.735. Break-even 0.825. Mean −0.123 R [−0.125, −0.121]. PF 0.59.
   - **Mechanism:** the average net win is 0.11-0.50 R against an average net loss of 0.78-1.28 R. Costs then take 0.007-0.34 R per trade.
   - **The pre-registered headline H1 is nevertheless NOT SUPPORTED.** Its "net win rate ≥ 0.60 in every cell" clause failed in 7 one-minute cells, where the cost exceeds a 0.25-ATR target and turns "wins" into net losses (§3).
2. **No sizing rule turns negative EV into growth.** [TESTED HERE, T2]
   - **Set-up:** E = −0.05 R per trade (a zero-gross-edge bracket at CRR 0.05), 1,000 trades.
   - **R:R 2:** fixed-fraction 1% loses money on 91.1% of paths and halves equity on 53.1%. Fixed-dollar 1% halves it on 64.8%.
   - **R:R 0.5:** the same 1% loses on 99.2% of paths.
   - **Drawdown-aware and floor (CPPI-like) rules** cap the drawdown at 25% / 20%. Under negative EV they do it by shrinking to a near-standstill (median final equity 0.79-0.88, S1/S2, all f).
3. **Kelly is the wrong tool for a chart.** [TESTED HERE, T0, T2-B]
   - **Exact oracle Kelly** (true p = 0.55, b = 1) has P(drawdown ≥ 50% within 1,000 trades) = 1.000.
   - **Plug-in Kelly from 50 trades** has a median growth of 0. It over-bets by more than 2× on 20% of paths.
   - **Zero-edge laws:** the plug-in bets on 44-51% of paths and ends below the start on 26-44%.
   - **Pre-registered expectations:** K1 and K2 are both supported.
4. **R-multiples are not loss caps.** [TESTED HERE, T1 H4; POST-HOC, T2b]
   - 1-minute-ATR stops held across the CME weekend lost up to **−46.3 R**. Of 103 such trades, 28.2% lost more than 2 R.
   - All 48 trades with |R| > 5 spanned a session break.
   - On 1h data the tail was milder. The p01 was −1.02 to −1.15 R on CME and −1.28 to −1.52 R on BTC. The pre-registered H4, "p01 beyond −(1 + c_R) − 0.10 in ≥ 50% of 1h cells", is NOT SUPPORTED (5/25).
5. **Parametric tail models fail in known, testable ways.** [TESTED HERE, T3, T0h]
   - **Normal 99% VaR** is breached 2.4-2.5% of days on SPX and 2.1-2.2% on BTC, against 1%.
   - **Normal ES97.5** under-predicts realised tail loss by 25-30% on SPX and 22-28% on BTC.
   - **Cornish-Fisher** fixes the long side on average. Outside its validity domain it can collapse: 95% VaR for a short BTC position was breached on 11.4-11.9% of days.
   - **Static windows** fail the independence test on SPX; EWMA-based methods pass it more often.
6. **Ratio statistics are easy to inflate.** [TESTED HERE, T4]
   - Overlapping trades inflated a naive Sharpe ratio 3.63× (expectation √12 = 3.46).
   - Counting 1-minute bars as a 6.5-hour session on a 23-hour market halves an annualised Sharpe ratio. Using 252 instead of 365 days on crypto shrinks it by 1.20×.
   - The common "sd of negative returns" Sortino is not the defined statistic.
7. **Correlated positions are one position.** [TESTED HERE, T5]
   - NQ-ES 1h correlation is 0.96, and the equity-index basket has n_eff 1.10.
   - Given NQ was stopped, ES was stopped 89.5% [83.7, 93.5] of the time in paired brackets.
8. **The risk panel** (§12) is OFF by default and arithmetic only.
   - It shows sizes and costs from the user's own inputs, the loss at the stop, and deterministic loss-sequence arithmetic.
   - It shows nothing that is a probability, a growth rate, a VaR, a Kelly fraction or a ratio.
   - Every row carries COMPLETE / est. / INCOMPLETE.

---

## 1. Conventions

**Risk unit.** O7 / ledger R = S, the stop distance from the entry (`APEX_MATHEMATICS` F-63; architecture §11.2).
- c = round-trip cost in price units, and c_R = c/S = CRR.
- net R = gross R − c_R. [L2]
- Atlas doc 17 and E12 use the unit S + c instead: R_net′ = (R_gross − c_R)/(1 + c_R), so the zero-edge drag is −CRR/(1 + CRR) instead of −CRR.
- Conversion: R_net′ = R_net/(1 + c_R). Every K7 number is in O7 units.

**Costs.** From `apexstats.SPECS` and `cost_scenario` (E12 A3).
- LOW = commission only. BASE = the spec. STRESS = spread ×2 and slippage 1.5 ticks per side (percentage specs: 3 bp per side).
- NQ BASE round trip = 3.65 ticks. BTC = 12.5 bp market round trip.
- Entries, stops and time exits are market fills. A target exit is a limit fill.
- K7 fills a target on a touch. O7 needs a trade at T + 1 tick. K7 is therefore **more optimistic** on targets, which makes every negative-EV conclusion conservative.

**Equity notation.**
- E = equity; M = running peak; DD = 1 − E/M.
- f = fraction of equity lost at the stop, including costs.
- MDD = maximum DD over a horizon.
- "Ruin" R1 = equity ≤ 50% of the start; R2 = DD ≥ 20% from the peak. These are pre-registered thresholds, not industry standards.

**Statistics.**
- Primary T1 cells use a stationary-bootstrap 95% CI of the mean: mean block 10 trades, 2,000 resamples, `k7lib.fast_stationary_mean_ci`, PREREG addendum A1.
- Secondary cells use a Newey-West HAC CI.
- Rates use Wilson CIs. All seeds are fixed in the scripts.

**Data** (`apexdata.load(..., clean=True)`):
- "NQ 2022-25" (loader key NQL) 1m: 2022-12-26 to 2025-12-11, back-adjusted, no roll jumps found. Its 1h and daily bars are derived from it. "NQ 1h" without a date is the separate CME 2025-26 file.
- CME NQ, ES, YM, RTY, CL and GC 1m: Jan-Apr 2026.
- 1h: NQ 2022-25; NQ, ES and CL (2025-2026); BTC 1h (2015-2026).
- Daily: SPX 1999-2026 (7,017 returns); IXIC 1999-2018 (5,030); BTC 2015-2026 (4,330); NQ 2022-25 (766).

---

## 2. Test programme, verdicts and deviations

Each test was pre-registered in `PREREG.md` at 09:20 UTC, before any data run. Addendum A1 (09:33) changed computation only.

| ID | Question | Script → output | Verdict |
|---|---|---|---|
| T0 a-m | Closed forms vs exact numerics / Monte Carlo (Kelly, fractional Kelly, BM drawdown, ruin, CF, Lo, Sortino, n_eff, PF sampling, integer contracts) | `t0_math.py` → `out/t0_math.txt` | All closed forms reproduced within tolerance. Three are approximations with errors reported: 0b at c ≥ 2, 0g on discrete laws, and CF in the far tail (0h). |
| T1 H1 | Small-target brackets: every cell has net win ≥ 0.60, and EV CI < 0 in ≥ 80% of cells and in both halves | `t1_hwr.py`, `t1b_report.py` → `out/t1_stdout.txt`, `out/t1b_report.txt`, `out/t1_cells.csv` | **NOT SUPPORTED.** The win clause failed: min 0.466, 7/36 cells < 0.60. The EV clauses held 36/36 and 36/36. |
| T1 H2 | Net win < realised break-even in every C1-C3 cell | same | **SUPPORTED**, 36/36 |
| T1 H3 | Target-first gross CI ≥ 0 or including 0 in ≥ 70% of cells | same | **NOT SUPPORTED**, 22/36 = 61.1% |
| T1 H4 | 1h p01 < −(1 + c_R) − 0.10 in ≥ 50% of 1h cells | same | **NOT SUPPORTED**, 5/25 (only BTC) |
| T2-A | Ruin and drawdown, 5 laws × 4 sizing rules × 4 fractions × 3 horizons, 20,000 paths | `t2_mc.py` → `out/t2_mc.txt`, `out/t2_cells.csv` | Descriptive (tables in §5, §7, §8) |
| T2-B K1 | Plug-in full Kelly grows more slowly (median) than plug-in half Kelly at n_est ≤ 100 | `t2_mc.py` → `out/t2_kelly.csv` | **SUPPORTED** |
| T2-B K2 | Zero-edge laws: P(f̂ > 0) ≈ 0.5, and positive bets lose | same | **SUPPORTED** |
| T2-C | Martingale: share of winning sessions vs mean outcome | same | Descriptive (§6) |
| T3 V1-V4 | VaR/ES backtests on SPX, IXIC, BTC, NQ 2022-25 | `t3_var.py` → `out/t3_var.txt`, `out/t3_cells.csv` | **V1, V2, V3, V4 SUPPORTED**, at both W = 250 and W = 500 |
| T4 a-d | Sharpe/Sortino/Calmar pitfalls | `t4_sharpe.py` → `out/t4_sharpe.txt` | Descriptive. The 4a expectation (√12) was met: 3.63. |
| T5 a-c | Correlation, exceedance correlation, joint stop-outs | `t5_corr.py` → `out/t5_corr.txt` | 5c expectation (≥ 0.80) **MET**: 0.895 [0.837, 0.935] |
| T1b, T2b, T3b | POST-HOC diagnostics (gross vs net win; break-spanning gap tails; CF failure mechanism) | `t1b_report.py`, `t2b_gaptails.py`, `t3b_cf_diag.py` | Decide nothing |

**Deviations from the pre-registration** (none changes a definition):
- **D1.** `t1_hwr.py` crashed in its secondary-table block (KeyError 'low'), so `out/t1_hwr.txt` was never written.
  - The cells CSV had already been saved. `t1b_report.py` re-derives the verdicts from the CSV; they are identical to the printed stdout.
  - It also prints the missing secondary tables.
- **D2.** T2 did not print a Wilson CI per cell. With 20,000 paths, the 95% Wilson half-width is at most 0.69 pp for any rate, which bounds every T2 rate below.
- **D3.** T3 required each V hypothesis at both window lengths (W = 250 and 500). This is stricter than the PREREG, which named no window for the verdict.
- **D4.** In T2, the closed form ("cf") is the diffusion first-passage approximation on log-wealth (FF) or on arithmetic wealth (FD), as pre-registered. It is undefined (NaN) when a single trade can lose more than 100% of equity (§8).

---

## 3. Expected value, win rate, payoff and costs (APEX ∞ §20, §20.1)

**A. Concept.** The expected net result of one trade, in R, and how it splits into hit rate and payoff. "A signal with high directional accuracy can still be unprofitable" (§20.1). [L2 as an identity; realised values are R-type records]

**B. Foundation.**
- APEX ∞ §20.1: EV = P(win)·avg win − P(loss)·avg loss − costs.
- The martingale / optional-stopping identity for brackets: study `trade_mgmt` §1.2, §1.4 (study-verified); `APEX_MATHEMATICS` "direction is not profitability".

**C. Mechanism.**
- A small target relative to the stop raises the win rate mechanically. Under zero drift the target is reached first with probability b/(a + b) for target a and stop b.
- The break-even hit rate rises by exactly the same amount.
- Costs are a fixed price amount, so they take a larger share of a small target. A "win" can be a net loss.
- Intrabar ambiguity (stop and target in one bar) and gaps through stops add asymmetric losses.

**D. Mathematics.** All in O7 net R.
```
E[R]   = p·W̄ − (1 − p)·L̄                   W̄, L̄ = average net win and |average net loss|
BE     = L̄ / (W̄ + L̄)                         E[R] > 0  ⇔  p > BE
PF     = p·W̄ / ((1 − p)·L̄)                   PF > 1  ⇔  E[R] > 0  (same information, not extra evidence)
Bracket, fixed geometry RR = D/S, market cost on both legs:
  W̄ = RR − c_R,  L̄ = 1 + c_R   ⇒   BE_net = (1 + c_R)/(1 + RR) = 1/(1 + RR_net),  RR_net = (D − c)/(S + c)
Zero drift (H → ∞): p_T = 1/(1 + RR)  ⇒  E[R_gross] = 0,  E[R_net] = −c_R   (bounded H: optional stopping, same)
```
- The spec's formula subtracts "costs" once. If avg win and avg loss are already net, subtracting costs again double-counts them; if they are gross, subtract c_R once.
- Atlas doc 17 and the architecture print BE_net as a decimal. Example check, NQ 1m C2:
  - BE_net = 1.110/1.333 = 0.8325;
  - realised BE from the average win and loss = 1.130/(0.240 + 1.130) = 0.825;
  - the small difference comes from limit-cost targets and time exits.

**E. Data.** OHLC; the stop and target rule; a cost model; enough trades (T1 n = 793-734,784 per cell).

**F. Implementation.**
- `k7lib.bracket_trades`:
  - decision at the close of t; entry at O_{t+1};
  - target k·ATR and stop m·ATR from the entry;
  - a bar opening beyond a level fills at its open;
  - same-bar stop and target resolved stop-first (primary) or target-first (sensitivity);
  - time exit at c[t+H] (H = 60 on 1m, 24 on 1h).
- `k7lib.add_costs`. Configurations (k, m): C1 (0.25, 1), C2 (0.5, 1.5), C3 (0.5, 1), C4 (1, 1), C5 (2, 1).
- Direction is a seeded coin flip, so any edge would have to come from the bracket itself.

**G. Reliability.** TESTED HERE (T1, `out/t1b_report.txt`). Coin flip, stop-first, BASE costs, full sample:

| Cell (RR) | n | Gross win | Net win | BE (net) | Avg net win / loss (R) | Mean net R [95% CI] | PF | Cost (R) |
|---|---|---|---|---|---|---|---|---|
| NQ 1m 2022-25 C2 (0.33) | 405,621 | 0.740 | 0.735 | 0.825 | 0.240 / 1.130 | −0.1229 [−0.1250, −0.1208] | 0.590 | 0.110 |
| NQ 1m 2022-25 C1 (0.25) | 734,784 | 0.751 | 0.649 | 0.866 | 0.139 / 0.896 | −0.2241 | 0.287 | 0.164 |
| ES 1m C1 (0.25) | 59,350 | 0.756 | 0.540 | 0.876 | 0.111 / 0.783 | −0.3002 | 0.167 | 0.246 |
| GC 1m C1 (0.25) | 43,900 | 0.739 | 0.739 | 0.846 | 0.204 / 1.121 | −0.1415 | 0.516 | 0.070 |
| ES 1h C2 (0.33) | 2,260 | 0.725 | 0.725 | 0.763 | 0.324 / 1.044 | −0.0526 | 0.817 | 0.021 |
| NQ 1h C1 (0.25) | 3,933 | 0.730 | 0.730 | 0.807 | 0.246 / 1.027 | −0.0979 | 0.647 | 0.011 |
| BTC 1h C2 (0.33) | 35,989 | 0.744 | 0.736 | 0.828 | 0.226 / 1.088 | −0.1207 | 0.580 | 0.114 |

Notes: the NQ 1m 2022-25 series is NQL. The NQ 1h C1 cell has a gross mean of −0.087.

- **Across all 36 C1-C3 cells:**
  - gross win ≥ 0.60 in 36/36 (min 0.617); net win ≥ 0.60 in 29/36 (min 0.466);
  - net win < BE in 36/36;
  - mean net R < 0 with CI upper < 0 in 36/36.
- **Across all 60 primary cells (C1-C5):** mean < 0 in 59/60 and CI upper < 0 in 55/60.
  - The 5 exceptions are C4/C5 on 1h, with n 793-3,095 and CIs that straddle 0.
  - The best is NQ 2022-25 1h C5, +0.018 [−0.031, +0.069] (POST-HOC listing).
- **Cost scenarios** (C1-C3):
  - At LOW cost (commission only), all 36 cells still have CI upper < 0, with net win ≥ 0.617.
  - At STRESS the losses deepen. Example: ES 1m C1 is −0.569 [−0.582, −0.557] with net win 0.232.
- **Direction:** long-only and short-only cells have CI upper < 0 in 70/72 C1-C3 cells (HAC CIs).
- **Chronological halves:** CI upper < 0 in both halves in 36/36.

**H. Failure.**
- **The intrabar rule decides the sign of gross EV on coarse bars.**
  - Stop-first gross means: −0.006 to −0.108 R.
  - Target-first gross means: −0.038 to +0.039 R (`out/t1_stdout.txt` H3 table).
  - The only full-sample cells of 360 with a CI above 0 are three target-first NQ 2022-25 1h cells: C3 +0.023, C4 +0.040, C5 +0.063 (POST-HOC).
  - So an optimistic same-bar assumption alone manufactures apparent edge.
  - H3 failed because several 1m cells are negative even under target-first: YM, RTY, CL and GC C1 have CIs entirely below 0. That loss is not explained by intrabar ambiguity. The cause is not tested here.
- **Profit factor is unstable at small n.** [TESTED HERE, T0-0l] With a true E of −0.05 R:
  - R:R 2 law: P(PF ≥ 1) = 0.413 at n = 30, 0.396 at n = 100, 0.125 at n = 1,000; P(PF ≥ 1.2) = 0.274 at n = 30.
  - R:R 0.5 law: P(PF ≥ 1) = 0.288 / 0.273 / 0.015.
  - A chart ledger of 30-100 trials cannot tell PF 0.93 from PF 1.2.
- **Win rate alone is uninformative:**
  - the R:R 0.5 law's sample win rate has a p10-p90 of 0.61-0.73 at n = 100 while its EV is negative;
  - the study's rule of thumb is that R̄ needs 50-580 independent trades for ±0.1 R, depending on R:R (study `trade_mgmt` §1.1, study-verified).

**I. Validation.** T1 as above (pre-registered). Any APEX ledger statistic must be reported:
- net of BASE costs;
- with LOW/STRESS sensitivity;
- with the stop-first rule;
- with a block-bootstrap or HAC CI;
- with n.

**J. APEX integration.**
- **M22** already computes RR_net, BE and drag = −CRR (INCLUDE-CORE, doc 17). T1 is independent support for presenting BE_net beside every target.
- **M21 / M23 ledgers** must keep O7 stop-first. They should report the target-first bound only in Debug/offline, as a sensitivity.
- **v2's model EV** (`baseline_v2.pine` L2245-2246: "EV = invWin·RR − (1 − invWin)", with a race probability and no costs) is an L4 uncalibrated number dressed as an expectation. Under zero drift it is ≈ 0 gross by construction. **Remove** (migration), as evidence-ledger row 210 already rules.
- **Win rate** never appears without BE and R̄ net. It appears only through the R-verdict builder (architecture §7.3, L-WORDS lint).

**K. Sources.**
- APEX ∞ §20.1 [OD, project spec].
- Study `trade_mgmt` §1.1, §1.2, §1.4, §1.18 [study-verified; it cites Kaminski & Lo 2014, Lo & Remorov 2017, Carr & López de Prado 2014, all PR, study-verified].
- `APEX_MATHEMATICS.md`. K7 T1 [TESTED HERE].

---

## 4. Stop distance, R:R and execution realism (APEX ∞ §20.3)

**A. Concept.**
- A stop is a dormant market order. Its fill can be worse than its price.
- R:R and position size are both measured from the stop. Errors in the fill model therefore propagate into every risk number. [L1 fills; L2 ratios]

**B. Foundation.** APEX ∞ §20.3: "Never treat a candle touching an entry price as proof a realistic trade would have filled there." Atlas doc 17 (gap risk, minimum viable stop); E12 C5 (break-gap priors).

**C. Mechanism.**
- Through a session break (daily halt, weekend, holiday) the market reopens at a new price, and a stop is filled at the reopening price.
- The smaller the stop relative to the gap, the larger the loss in R. A 1-minute-ATR stop is a few points; a weekend gap can be dozens.

**D. Mathematics.**
- realised R = (exit − entry)·side/S, with no lower bound at −1.
- Loss per contract at the stop = (S + c)·pv.
- A gap of G points beyond the stop adds G/S R.
- L_real and E[loss | stopped] are defined in doc 17.
- Integer contracts: q = mc·floor(R_cash/((S + c)·pv)/mc). The realised risk fraction is q(S + c)·pv/E ≤ target, or 0.

**E. Data.** Bar timestamps (session breaks), gap history, `syminfo.pointvalue`, `syminfo.mincontract`, costs.

**F. Implementation.**
- `t2b_gaptails.py` re-runs the T1 NQ 1m 2022-25 C4 bracket. It asserts equality with the saved T1 sequence (True, n = 332,104).
- It then flags trades whose window [t_dec + 1, t_exit] contains a time gap of more than 5 minutes.

**G. Reliability.**

POST-HOC (T2b):
- **Break-spanning trades:** 502 of 332,104 trades (0.15%) span a break. Their mean is −0.576 R (sd 5.91), against −0.192 R (sd 1.05) for the rest.
- **Extremes:** all 48 trades with |net R| > 5 span a break, as do 84 of the 85 with |net R| > 3.
- **Weekend or holiday gaps (> 24 h):** 103 trades, mean −1.657 R, minimum −46.28 R, P(net R < −2) = 0.282.
- **Daily-halt-type gaps:** 399 trades, minimum −11.62 R, P(< −2) = 0.128.
- **Quantiles:** the 0.01% quantile of net R is −3.91 overall and −2.21 without break-spanning trades.

TESTED HERE (T0-0m), integer contracts at $25,000 equity and a 1% target:
- NQ with a 25-point stop: 0 contracts. One contract would risk 2.00% of equity.
- MNQ with an 80-point stop: 1 contract = 0.64% (the target was 1%).
- GC with a 20-point stop: 0 contracts. One contract would risk 8.00%.
- ES with an 8-point stop: 0 contracts (one = 1.60%).
- The floor always rounds risk down, never up. A user who "rounds up to one" can take 2-8× the intended risk.

**H. Failure.**
- R-multiple statistics computed without break flags understate tail risk. The 1h results (H4 NOT SUPPORTED) show that a stop sized to the bar's own ATR limits the effect on coarser bars, but does not remove it on BTC (p01 −1.28 to −1.52; all 5 cells that met the H4 condition are BTC).
- **Limit non-fill risk:** K7 and most backtests fill a target on a touch. O7 requires T + 1 tick. Queue position is unknowable from OHLC, so realised wins are over-stated. Not tested here.
- **Latency and market impact:** not tested here. For retail sizes in CME index futures, impact is assumed negligible relative to spread and slippage [unverified; doc 17].

**I. Validation.** Unit tests of the q formula on hand-computed sizes (doc 17). Break-flag replication on other symbols and stop sizes is open (§14).

**J. APEX integration.**
- **M22:** L_real / gap_R and the break warning, INCLUDE-CORE (doc 17).
- The risk panel (§12) prints "stops can fill beyond the stop price". It shows the gap allowance whenever the plan crosses a break.
- Integer flooring and the "below one contract" message: INCLUDE-OPTIONAL (panel).

| §20.3 item | Where handled |
|---|---|
| Spread, commission, slippage | doc 17 cost model; M22 presets (architecture §11.1) |
| Stop execution | O7 gap-at-open fills (F-63); T2b here |
| Limit-order non-fill | O7 T + 1 tick; K7 touch-fill noted as optimistic |
| Market impact, latency | not modelled (doc 17, user guide) |
| Gap risk | M22 gap_R / L_real, E12 C5 priors; T2b |
| Contract size | q with `syminfo.mincontract`; T0-0m |

**K. Sources.** APEX ∞ §20.3 [OD project spec]; atlas doc 17; E12 (project experiment); K7 T0-0m, T2b [TESTED HERE / POST-HOC].

---

## 5. Position sizing (APEX ∞ §20.2)

**A. Concept.** The rule that converts the risk per trade into a quantity. [L2 arithmetic]
- fixed dollar (FD); percent-of-equity / fixed fractional (FF);
- volatility sizing; drawdown-aware (DA);
- floor-protected (Grossman-Zhou style, GZ); Kelly (§6).

**B. Foundation.**
- APEX ∞ §20.2: "configurable and informational … do not promise returns"; no funded-account rule may be assumed.
- Grossman & Zhou (1993): optimal investment under a drawdown constraint is proportional to the surplus over the floor [PR, opened (K7): record and abstract].

**C. Mechanism.** Sizing changes the path (variance and drawdown) and the compounding, never the per-trade expectation in R. Under negative EV every rule loses; it only changes how fast and how visibly.

**D. Mathematics** (per trade i, risk at the stop including costs):
```
FD:  risk_i = f·E0                          equity is an arithmetic walk: E_N = E0 (1 + f Σ R_i)
FF:  risk_i = f·E_i                          log-wealth walk: ln E_N = ln E0 + Σ ln(1 + f R_i)
     log-growth per trade  g(f) = E ln(1 + fR) ≈ f·E[R] − f²·E[R²]/2     (< 0 for every f > 0 when E[R] < 0)
VOL: q ∝ R_cash / (S·pv) with S ∝ ATR  ⇒  q ∝ 1/ATR at fixed R_cash (already implied by ATR-scaled stops; doc 17)
DA:  risk_i = f·E_i·max(0, 1 − DD_i/DD_max),  DD_max = 0.25
GZ:  risk_i = f·(E_i − 0.8·M_i)/0.2          (risk ∝ surplus over a floor at 80% of the running peak; GZ-style)
```

**E. Data.** The user's equity, risk fraction or cash risk, current drawdown (DA), the stop, costs and contract specification. Pine knows none of the account values.

**F. Implementation.** `t2_mc.py`, T2-A, 20,000 paths per cell, E0 = 1. Laws (net R per trade, unit S):
- **S1** R:R 2, zero gross edge, CRR 0.05: +1.95 (p 1/3) / −1.05. E −0.05.
- **S2** R:R 0.5, zero gross edge, CRR 0.05: +0.45 (p 2/3) / −1.05. E −0.05.
- **S3** +1.45 (p 0.44) / −1.05. E +0.05.
- **S4** +0.95 (p 0.575) / −1.05. E +0.10.
- **S5** stationary bootstrap of the T1 C4 coin-flip BASE sequences (NQ 1m 2022-25 and BTC 1h).

**G. Reliability.** TESTED HERE (`out/t2_mc.txt`). N = 1,000 trades; the Wilson half-width is ≤ 0.69 pp.

| Law | Rule, f | P(R1: E ≤ 0.5) | P(R2: DD ≥ 20%) | MDD p50 / p90 | P(E_N < E0) | Median E_N |
|---|---|---|---|---|---|---|
| S1 (E −0.05) | FF 1% | 0.531 (cf 0.537) | 0.999 | 57.1% / 73.6% | 0.911 | 0.544 |
| S1 | FF 2% | 0.890 | 1.000 | 84.1% / 94.1% | 0.939 | 0.243 |
| S1 | FD 1% | 0.648 (cf 0.654) | 0.993 | 68.1% / 100% | 0.858 | 0.490 |
| S1 | DA 1% | 0.000 | 0.969 | 24.1% / 24.8% | 0.899 | 0.824 |
| S1 | GZ 1% | 0.000 | 0.000 | 19.9% / 20.0% | 0.877 | 0.858 |
| S2 (E −0.05) | FF 1% | 0.273 (cf 0.280) | 0.987 | 45.2% / 58.2% | 0.992 | 0.594 |
| S2 | FF 2% | 0.875 | 1.000 | 71.3% / 83.3% | 0.995 | 0.336 |
| S3 (E +0.05) | FF 1% | 0.007 | 0.840 | 26.8% / 40.8% | 0.148 | 1.527 |
| S3 | FF 2% | 0.137 | 1.000 | 48.2% / 67.3% | 0.196 | 2.000 |
| S3 | FF 5% | 0.627 | 1.000 | 85.8% / 96.6% | 0.384 | 1.816 |
| S3 | DA 1% | 0.000 | 0.293 | 18.2% / 22.0% | 0.201 | 1.279 |
| S3 | GZ 1% | 0.000 | 0.000 | 17.2% / 19.3% | 0.226 | 1.237 |
| S4 (E +0.10) | FF 1% | 0.000 | 0.193 | 15.5% / 22.6% | 0.002 | 2.587 |
| S4 | FF 2% | 0.002 | 0.950 | 29.2% / 41.1% | 0.002 | 6.065 |
| S4 | FF 5% | 0.117 | 1.000 | 61.1% / 77.1% | 0.009 | 43.1 |
| S4 | FD 1% | 0.000 | 0.069 | 11.4% / 18.5% | 0.001 | 2.000 |
| S4 | GZ 1% | 0.000 | 0.000 | 12.2% / 15.4% | 0.004 | 2.170 |

Readings, all TESTED HERE:
1. **Under negative EV, no rule avoids loss.**
   - FF slows the approach to ruin compared with FD at equal f: S1 R1 0.531 vs 0.648.
   - DA/GZ cap the drawdown by cutting risk towards zero as equity falls, which freezes the account below its start (S1 at 1%: median 0.82-0.86) and leaves P(loss) at 0.88-0.90.
2. **Over-betting a real edge lowers the median outcome.**
   - S3 FF 5% (about 1.5× the growth-optimal fraction f* ≈ E[R]/E[R²] = 0.032) has a lower median (1.816) than FF 2% (2.000), with MDD p50 85.8%.
3. **Even half-Kelly on a genuine +0.10 R edge** gives a median MDD of 61%. This is S4 FF 5%, with f* ≈ 0.101.
   - Its P(R1) = 0.117 matches the GBM formula x^(2/c − 1) = 0.5^3.05 = 0.12 (§6).
4. **Drawdowns last long even with an edge.** The longest stretch below a previous peak has p50 = 178 trades (S4 FF 1%) and 370 trades (S3 FF 1%).

**Real-data laws (S5), FF:**

| Law | f | Horizon | P(R1) |
|---|---|---|---|
| NQ 1m 2022-25 C4 coin, BASE (mean −0.1925 R) | 0.5% | 1,000 trades | 0.951 (cf 0.964) |
| same | 1% | 250 trades | 0.172 (cf 0.157) |
| same | 2% | 250 trades | 0.856 (cf 0.879) |
| BTC 1h C4 (mean −0.1872 R) | 1% | 250 trades | 0.128 (cf 0.116) |
| same | 1% | 1,000 trades | 1.000 |

**H. Failure.**
- DA and GZ need the user's current drawdown and peak; with stale inputs they are wrong.
- GZ-style floors assume continuous trading. A gap through the floor breaks the guarantee, and T2b shows that gaps of tens of R exist.
- Volatility sizing through ATR stops fails when ATR is stale after a break.
- Every rule is an arithmetic statement, not evidence of anything.

**I. Validation.** T2-A, including the closed forms (§8). The panel arithmetic is checked by unit tests with hand-computed sizes (§12.7).

**J. APEX integration.**
- FD, FF and DA arithmetic: INCLUDE-OPTIONAL in the risk panel (M22 computes, M25 displays), OFF by default. Evidence-ledger row 211: "informational risk panel at most, OFF".
- VOL is implicit in ATR-scaled structural stops; no separate input.
- GZ: RESEARCH-ONLY. It needs a persistent account peak that Pine cannot know.
- No sizing output may feed any score or permission.

**K. Sources.**
- Grossman & Zhou 1993, *Mathematical Finance* 3(3):241-276, doi 10.1111/j.1467-9965.1993.tb00044.x [PR, opened (K7): record and abstract].
- APEX ∞ §20.2 [OD project spec]; doc 17 sizing; K7 T2-A [TESTED HERE].

---

## 6. Kelly and fractional Kelly with estimation error

**A. Concept.** The fraction of equity that maximises the expected log-growth per trade, and its scaled-down versions. [L4: it needs the true outcome law, which is a model]

**B. Foundation.** Kelly (1956) [PR, opened (K7): bibliographic record]. MacLean, Thorp & Ziemba, "Good and bad properties of the Kelly criterion" [ED/academic book chapter, opened (K7)].
- The chapter documents that full Kelly has large drawdowns, and that fractional Kelly trades growth for security.

**C. Mechanism.**
- Growth is concave in f. Beyond f* every extra unit of risk lowers growth, and from 2f* growth is ≤ 0.
- The optimal fraction is proportional to the edge, and on a chart the edge is unknown. Estimation noise in p maps one-for-one into over- and under-betting, and over-betting costs more than under-betting.

**D. Mathematics.**
```
Binary bet (win b·f, lose f):   g(f) = p ln(1 + f b) + q ln(1 − f),   f* = p − q/b         (0 if p ≤ 1/(1 + b))
General R law (small f):         f* ≈ E[R]/E[R²],    g(f) ≈ f E[R] − f² E[R²]/2
Fractional c:                    g(c f*) ≈ (2c − c²) g*       (c = ½ keeps ¾ of the growth)
GBM, fraction c of Kelly:        P(wealth ever ≤ x·W0) = x^(2/c − 1)     (c = 1: 0.50 at x = ½;  c = ½: 0.125)
Geometric bracket, zero drift:   p = 1/(1 + RR) = BE  ⇒  f* = 0         (study trade_mgmt §1.19)
```

**E. Data.** A calibrated p and the payoff law, which a chart does not provide (doc 17).

**F. Implementation.** `t0_math.py` (0a-0c); `t2_mc.py` T2-B.
- True laws: (p, b) = (0.55, 1) with f* = 0.10; and two zero-edge laws, (0.5, 1) and (1/3, 2).
- p is estimated from n_est ∈ {50, 100, 250, 1000} past trades.
- The bet is c·max(0, p̂ − q̂/b) with c ∈ {1, ½, ¼}, run for 1,000 further trades over 20,000 paths.

**G. Reliability.** TESTED HERE.
- **0a:** closed-form f* matches the numeric argmax within 3e-9.
- **0b:** (2c − c²) is accurate for c ≤ 1.5 (errors ≤ 0.02). At c = 2 the exact g/g* is −0.03 to −0.12 (the approximation says 0). At c = 2.5 it is −1.19 to −1.69 (the approximation says −1.25).
- **0c:** x^(2/c − 1) matches GBM Monte Carlo within about 0.3 pp (max 0.31).
  - Discrete ±1 bets at p = 0.55 fall slightly below it: 0.480 vs 0.500 at c = 1, and 0.116 vs 0.125 at c = ½, both at x = ½.

T2-B (`out/t2_mc.txt`), true (0.55, 1), 1,000 trades:

| Rule | n_est | Median g per trade | P(final < 1) | P(MDD ≥ 50%) | P(f > 2f*) |
|---|---|---|---|---|---|
| oracle f* | — | +5.01e-3 | 0.060 | 1.000 | 0 |
| oracle f*/2 | — | +3.75e-3 | 0.008 | 0.852 | 0 |
| plug-in full | 50 | +0.00e-3 | 0.262 | 0.670 | 0.20 |
| plug-in half | 50 | +2.16e-3 | 0.057 | 0.568 | 0.01 |
| plug-in quarter | 50 | +1.75e-3 | 0.007 | 0.357 | 0 |
| plug-in full | 100 | +1.96e-3 | 0.200 | 0.732 | 0.13 |
| plug-in half | 100 | +2.67e-3 | 0.032 | 0.590 | 0 |
| plug-in full | 250 | +3.33e-3 | 0.131 | 0.830 | 0.05 |
| plug-in half | 250 | +3.08e-3 | 0.018 | 0.632 | 0 |

- **K1 SUPPORTED.** At n_est ≤ 100, plug-in full Kelly has the lower median growth. The crossover comes at n_est = 250.
- **K2 SUPPORTED.**
  - For the zero-edge laws, P(f̂ > 0) = 0.44-0.51, and the plug-in ends below its start with probability 0.26-0.44 (all fractions c, all n_est).
  - The oracle (f* = 0) never bets.
  - POST-HOC: a Kelly rule on the 95% lower confidence bound of p cuts P(final < 1) to 0.027-0.046.

**The martingale (doubling) anti-pattern.** TESTED HERE (T2-C).
- **Set-up:** 0.5% base risk, doubled after each loss, reset after a win, at most 6 doublings; R:R 1, zero gross edge, CRR 0.05.
- **Per session:** 93.73% of sessions win, yet the mean session P&L is −0.00212 E0 (se 0.00014). When the cap is hit (0.84% of sessions) the loss is −0.667 E0.
- **Over 300 sessions:**
  - P(some session-end equity ≤ 0.5) = 0.675;
  - P(final < 1) = 0.717;
  - median final equity 0.645.
- A high session win rate is the purpose of the scheme and is no evidence of edge. The claim that it "works" is an L5 practitioner hypothesis, refuted here.

**H. Failure.**
- Kelly fails whenever p and the payoff law are estimated, non-stationary or fat-tailed. A single −46 R gap trade (T2b) makes ln(1 + fR) undefined at f ≥ 2.2%.
- Full Kelly guarantees deep drawdowns even when the edge is known exactly: P(MDD ≥ 50%) = 1.000 within 1,000 trades.

**I. Validation.** As above. No chart-side validation is possible, because there is no calibrated p of trade outcomes on the chart.

**J. APEX integration.**
- Kelly, fractional Kelly and "optimal f": **EXCLUDE** from the chart. This matches evidence-ledger row 210 and doc 17.
- RESEARCH-ONLY offline: Phase 6 may report the growth-optimal fraction of a strategy twin's bootstrapped R sequence, always with the lower-bound version and a warning.
- Martingale or averaging-down sizing: **EXCLUDE**. Never an input option.

**K. Sources.**
- Kelly J. L. (1956), "A New Interpretation of Information Rate", *Bell System Technical Journal* 35(4), doi 10.1002/j.1538-7305.1956.tb03809.x [PR, opened (K7): bibliographic record].
- MacLean, Thorp & Ziemba (2010), "Good and bad properties of the Kelly criterion", reprinted in *The Kelly Capital Growth Investment Criterion* (World Scientific, 2011), ch. 39 [academic chapter, opened (K7)].
- Study `trade_mgmt` §1.19 [study-verified]; K7 T0, T2-B, T2-C [TESTED HERE]. Thorp's other Kelly papers: unverified.

---

## 7. Drawdown statistics, recovery factor and profit factor

**A. Concept.**
- MDD: the largest peak-to-trough fall.
- Longest drawdown: the time spent below a prior peak.
- Recovery factor: net profit / MDD.
- Profit factor: gross wins / gross losses (§3).

[L2 on a realised series; their distributions are L4 model results]

**B. Foundation.**
- Magdon-Ismail, Atiya, Pratap & Abu-Mostafa (2004), "On the maximum drawdown of a Brownian motion" [PR, opened (K7): record and PDF].
- The drawdown-before-gain law for BM: Taylor (1975) and Lehoczky (1977) [PR, unverified; derived and checked here, 0g].

**C. Mechanism.**
- MDD is path-dependent and grows with the horizon even at zero edge. Without drift it grows like √T.
- A per-trade statistic tells little about the drawdown a user will live through; the horizon must be stated.

**D. Mathematics.**
```
Driftless BM, horizon T:             E[MDD] = √(π/2)·σ√T ≈ 1.2533·σ√T
Drift μ > 0 (T large):               E[MDD] ≈ (σ²/μ)·(0.63519 + ½ ln(μ²T/σ²))        (Magdon-Ismail et al. asymptotics)
Drift μ < 0 (T large):               E[MDD] ≈ −μT − σ²/μ
Drawdown a before a gain y (BM):     P = exp(−y/m(a)),  m(a) = σ²(e^{2μa/σ²} − 1)/(2μ)   (m = a at μ = 0)
Recovery factor = Σ net R / MDD;     comparable only at equal n
```

**E. Data.** The trade or return sequence, its order and its horizon.

**F. Implementation.** `t0_math.py` 0d, 0g; T2-A quantiles; `k7lib.max_dd_frac`, `max_dd_abs` and `longest_dd`.

**G. Reliability.** TESTED HERE.
- **0d, MDD of a random walk:**
  - E[MDD]/√n = 1.2390 (n = 10,000; se 0.0036) vs √(π/2) = 1.2533, a −1.1% finite-n bias;
  - quantiles of MDD/√n: p50 1.133, p90 1.953, p99 2.838;
  - drift asymptotics within −4.0% to +0.1% of Monte Carlo (μ = ±0.05, ±0.10; T = 4,000).
- **0g, drawdown before gain:**
  - BM: within 0.5-1.2 pp of Monte Carlo;
  - discrete trade laws: up to 3.5 pp error (S4, y = a = 10 R: diffusion 0.738 vs Monte Carlo 0.774), so it is an approximation for trades.
- **T2-A:** MDD distributions in §5. For example, S4 FF 1% has MDD p50 15.5% / p90 22.6% / p99 31.2% over 1,000 trades even with a +0.10 R edge.
- **Doc 17 D6 null ledger** (R:R 2, CRR 0.05): median MDD 16.9 R at n = 100, 39.0 R at 400, 105 R at 1,600. MDD and recovery factor are meaningless without n.

**H. Failure.**
- MDD of a ledger with overlapping trials is not the MDD of an account.
- R-unit MDD ignores sizing and compounding.
- A short sample's MDD understates the long-run MDD: the T4d SPX medians rise with the window (§9).

**I. Validation.** As above. For APEX ledgers, any drawdown figure needs n and the cost scenario. It needs a null comparison (the placebo ledger or a zero-edge simulation at the same n).

**J. APEX integration.**
- MDD, recovery factor, PF: **EXCLUDE on chart** (evidence-ledger row 210). RESEARCH-ONLY in the Phase 6 strategy-twin report, always beside the zero-edge null at the same n.
- This tightens doc 17's "PF INCLUDE-OPTIONAL in the debug panel", which conflicts with row 210 (§14, issue 2).
- In the panel, drawdown appears only as deterministic arithmetic: "k full stop-outs in a row take equity to x" (§12).

**K. Sources.**
- Magdon-Ismail M., Atiya A., Pratap A., Abu-Mostafa Y. (2004), *Journal of Applied Probability* 41(1) (JSTOR 3215821) [PR, opened (K7)].
- Taylor 1975 and Lehoczky 1977 [PR, unverified]. Doc 17 D6. K7 T0-0d, 0g, T2-A [TESTED HERE].

---

## 8. Risk of ruin: closed forms and Monte Carlo

**A. Concept.** The probability that equity ever falls to a stated level (absolute ruin) or by a stated amount from its peak (drawdown ruin), within a horizon or ever. [L4 when computed from a model; L2 when computed by resampling a realised sequence, but it is still a forecast if read forward]

**B. Foundation.**
- Gambler's ruin and the Lundberg (Cramér-Lundberg) bound [ED, unverified; derived here].
- Brownian first passage with drift (the reflection principle) [ED, unverified; checked here].

**C. Mechanism.** Ruin depends on:
- the per-trade drift μ;
- the variance σ²;
- the distance x to the barrier, in risk units (1/f for FD);
- the horizon.

With μ < 0, ruin is certain as the horizon grows, and only its timing changes.

**D. Mathematics.**
```
Unit bets, win prob p:            P(ruin from x units) = (q/p)^x                      (p > ½)
General i.i.d. X, E[X] > 0:       θ > 0 solving E[e^{−θX}] = 1;  P(ruin from x) ≤ e^{−θx} (Lundberg; ≈ for small steps)
Diffusion (μ, σ²):                P(ever reach −x) = exp(−2μx/σ²)                     (μ > 0)
Finite horizon T (any μ):         P(min_{t≤T}(μt + σB_t) ≤ −x) = Φ((−x − μT)/(σ√T)) + e^{−2μx/σ²}·Φ((−x + μT)/(σ√T))
FD sizing at f:                   x = (1 − level)/f in R units  (R1 at f = 1%: x = 50 R)
FF sizing at f:                   apply the above to ln(1 + fR) with barrier ln(level); undefined if P(1 + fR ≤ 0) > 0
```

**E. Data.** A per-trade R law (assumed, or bootstrapped from a ledger), the sizing rule and fraction, and the barrier.

**F. Implementation.** `t0_math.py` 0e and 0f. In `t2_mc.py` the "cf" column applies the formula above. For S5 it uses a stationary bootstrap with mean block 10 trades.

**G. Reliability.** TESTED HERE.
- **0e:**
  - coin-flip laws (p 0.55): diffusion 0.3642, Lundberg 0.3666, exact (q/p)^5 = 0.3666, Monte Carlo 0.3667 at x = 5 R;
  - asymmetric S4: diffusion 0.3595, Lundberg 0.3645, Monte Carlo 0.3287 at x = 5 R. Both closed forms over-state ruin by about 3 pp for skewed trade laws at small x.
- **0f:** finite horizon within 2 pp. The worst case is S2, T = 250, x = 20 R: 0.3508 vs Monte Carlo 0.3311.
- **T2-A, cf vs Monte Carlo:** in all 141 FF/FD cells where it is defined, the closed form is within 2.6 pp of Monte Carlo. It is above Monte Carlo in 80% of cells and below it by more than 0.5 pp in 4 S5 cells (up to 1.5 pp). Example: S1 FF 1%, N = 1,000: 0.537 vs 0.531.
- **S5, real sequences:** the closed form holds where it is defined. NQ 1m 2022-25 FF 2% at N = 250: 0.879 vs Monte Carlo 0.856.
  - At f = 5% it is **undefined**, because single trades lose up to 46 R (1 + 0.05·(−46.3) < 0).
  - POST-HOC (T2b): with all trades, the chance that one trade alone loses ≥ 100% of equity within 1,000 trades is 0.018 at f = 5%. With break-spanning trades removed it is 0.
  - At f ≤ 2%, ruin probabilities with and without break-spanning trades agree to 0.008 (`out/t2b_gaptails.txt`). At realistic f the gap tail changes extreme single-trade losses, not the drift-driven ruin.

**H. Failure.**
- Every ruin number is conditional on an assumed law. Plug-in laws from short ledgers inherit the Kelly estimation problem (§6).
- A ruin probability on a chart would be read as a forecast, and it would be wrong whenever the edge is mis-estimated. With zero true edge, plug-in laws show positive drift on about half of samples (K2).

**I. Validation.** As above. The formulas are verified; their inputs cannot be on a chart.

**J. APEX integration.**
- Risk of ruin: **EXCLUDE** from the chart (evidence-ledger row 210, doc 17).
- RESEARCH-ONLY: Phase 6 strategy-twin reports, using a stationary bootstrap of the realised net-R sequence at LOW/BASE/STRESS, with the horizon and barrier stated, and with break-spanning trades flagged.

**K. Sources.** Textbook ruin results [ED, unverified]. Politis & Romano (1994), stationary bootstrap [PR, opened (K7): record and abstract]. K7 T0-0e, 0f, T2, T2b.

---

## 9. Sharpe, Sortino and Calmar: exact formulas and annualisation pitfalls

**A. Concept.**
- Sharpe: mean excess return / sd.
- Sortino: mean excess return / downside deviation below a target.
- Calmar: annualised return / MDD over a window, conventionally 36 months.

[L2 on a realised series. Annualised values are model statements (L4): they assume i.i.d. scaling.]

**B. Foundation.**
- Lo (2002), "The Statistics of Sharpe Ratios": the scale factor η(q) under autocorrelation; the √q rule can overstate the Sharpe ratio by up to 65% [PR, opened (K7): record and abstract].
- Sharpe (1966, 1994), Sortino & Price (1994), Young (1991, Calmar) [PR / practitioner, unverified].
- Mertens (2002), the SE of the Sharpe ratio under non-normal i.i.d. returns, as implemented in `apexstats.sharpe_se` [WP, unverified].

**C. Mechanism.**
- **Annualisation** multiplies by √(periods per year), which is valid only for i.i.d. returns and for the true count of observed periods.
- **Overlapping trades** share the same price moves, so per-trade returns are positively correlated, and √(trades per year) over-scales.
- **Sortino variants** differ in their denominator.
- **Calmar** depends on the window, and MDD grows with it (§7).

**D. Mathematics.**
```
SR_period = mean(r − r_f)/sd(r);   SR_ann = SR_period·√A only if i.i.d., A = OBSERVED periods per year
Lo:  SR(q) = SR_1 · η(q),  η(q) = q / √(q + 2 Σ_{k=1}^{q−1} (q − k) ρ_k)
Overlap (hold h bars, new trade every s bars):  naive per-trade SR·√(trades/yr) ≈ SR_book·√(h/s)
Downside deviation (target T):  DD_T = √( (1/N) Σ_{all i} min(r_i − T, 0)² )     (N = ALL observations)
Sortino = (mean(r) − T)/DD_T;   Calmar = CAGR / MDD over the stated window
SE(SR) ≈ √((1 + ½SR² − γ3·SR + (γ4 − 3)/4·SR²)/n)   (non-normal i.i.d.; apexstats.sharpe_se)
```

**Derivation of the overlap factor:**
- With per-bar mean μ and sd σ, a trade held h bars has mean hμ and sd σ√h. Its per-trade Sharpe is √h·μ/σ.
- Trades arrive B/s times per year, so the naive annualised figure is (μ/σ)·√(hB/s).
- The book holds h/s equal positions, so its per-bar P&L has Sharpe μ/σ and an annual Sharpe of (μ/σ)√B.
- The ratio is √(h/s).

**E. Data.** Return series with exact timestamps (to count observed periods), trade entry and exit times (to detect overlap), and a risk-free rate if excess returns are wanted.

**F. Implementation.** `t0_math.py` 0i, 0j; `t4_sharpe.py` 4a-4d.

**G. Reliability.** TESTED HERE.
- **0i, Lo's η(q)** with AR(1) returns: η(12) = 4.171 / 3.464 / 2.879 / 2.121 at ρ = −0.2 / 0 / +0.2 / +0.5, each within 0.11% of Monte Carlo.
  - These agree with the scale factors 4.17 / 3.46 / 2.88 quoted in the opened record of Lo (2002).
- **4a, overlapping trades** (NQ 1m 2022-25, long every 5th bar, 60-bar hold, n = 200,444):
  - naive per-trade SR × √(trades/yr) = **4.021**, against the book's daily SR of **1.109**;
  - ratio 3.627, expectation √12 = 3.464;
  - naive t = 6.92; HAC t = 2.20; book t = 1.93;
  - a non-overlapping subset (n = 16,705) gives 1.207.
- **4b, bar frequency** (NQ 2022-25 buy-and-hold):
  - 1m / 1h / 1D give SR 1.160 / 1.165 / 1.179 when each is scaled by its own observed bars per year (354,255 / 5,908 / 259);
  - Lo's correction changes the 1m value by a factor of 0.979;
  - counting 1m bars as a 6.5-hour session (98,280/yr) on this 23-hour series reports **0.611 instead of 1.160** (factor 0.527);
  - BTC with √365 vs √252: 0.655 vs 0.545 (factor 1.2035);
  - 95% CI of the annualised 1D Sharpe over 766 days: **[+0.05, +2.28]**. Three years of daily data cannot pin a Sharpe ratio down.
- **0j / 4c, Sortino:**
  - SPX daily: proper DD_T gives 0.458; "sd of negative returns" gives 0.413; semideviation below the mean 0.452; Sharpe 0.330.
  - BTC: 0.918 / 0.813 / 0.899 (Sharpe 0.655).
  - On two-point trade laws, sd(negatives) is 0, so that variant is undefined or explodes. For the S1 law it printed −2.2e14.
- **4d, Calmar** (SPX buy-and-hold):
  - full sample 1999-2026: CAGR 6.54% / MDD 56.8% = 0.115;
  - rolling 36-month windows: p10 −0.17, p50 +0.49, p90 +1.13; 73% of windows exceed the full-sample value;
  - median MDD by window: 1 y 12.1%, 3 y 19.8%, 5 y 33.9%, 10 y 53.3%.

**H. Failure.**
- Any annualised ratio from overlapping, irregular or session-limited data.
- Ratios compared across different windows or frequencies.
- Ratios selected as the best of many variants: a deflated or haircut Sharpe is needed. See Bailey & López de Prado [unverified here; study `trade_mgmt` cites López de Prado 2018 AFML, study-verified].

**I. Validation.** As above. Phase 6 reports must state:
- the frequency and the observed periods per year;
- the overlap treatment (book P&L or non-overlapping subset);
- the HAC t-statistic;
- the window.

**J. APEX integration.**
- Sharpe, Sortino, Calmar: **EXCLUDE** on chart (ledger row 210; doc 17).
- RESEARCH-ONLY in Phase 6, with the reporting rules above.
- The strategy twin's built-in Sharpe and Sortino in the Pine tester are not to be quoted without these checks.

**K. Sources.**
- Lo A. W. (2002), *Financial Analysts Journal* 58(4):36-52, doi 10.2469/faj.v58.n4.2453 [PR, opened (K7): record and abstract].
- Sharpe 1966/1994; Sortino & Price 1994; Young 1991; Mertens 2002 [unverified]. Newey-West HAC [ED, unverified].
- K7 T0-0i, 0j, T4 [TESTED HERE].

---

## 10. VaR, CVaR/ES, Cornish-Fisher and tail risk

**A. Concept.**
- VaR_α: the loss not exceeded with probability α over a horizon.
- ES_α (CVaR): the mean loss beyond VaR_α.
- Tail risk: the behaviour of the loss distribution beyond these levels.

[L2 when historical, on a realised series; L4 when parametric; any forward reading is a forecast]

**B. Foundation.**
- Kupiec (1995): proportion-of-failures test [PR, opened (K7): record].
- Christoffersen (1998): independence and conditional coverage; LR_cc = LR_uc + LR_ind ~ χ²(2) [PR, opened (K7): PDF].
- Acerbi & Tasche (2002): ES is coherent with the right definition [PR, opened (K7): arXiv abstract].
- Basel Framework MAR33.3: ES at a 97.5th-percentile one-tailed level [OD, opened (K7)].
- Maillard (2012): the Cornish-Fisher domain [WP, opened (K7): SSRN record].
- RiskMetrics EWMA λ = 0.94 and filtered historical simulation [unverified].

**C. Mechanism.**
- Returns are fat-tailed and volatility clusters.
- A Normal quantile from a fixed window misses both.
- A historical quantile misses the clustering.
- Cornish-Fisher bends the Normal quantile using sample skew and kurtosis, which are themselves dominated by single outliers.

**D. Mathematics.** For a loss L:
```
VaR_α = q_α(L);   ES_α = E[L | L ≥ VaR_α] = (1/(1 − α)) ∫_α^1 q_u(L) du
Normal:   VaR = μ + σ z_α;   ES = μ + σ φ(z_α)/(1 − α)
Cornish-Fisher:  z_CF = z + (z² − 1)S/6 + (z³ − 3z)K/24 − (2z³ − 5z)S²/36    (S skew, K excess kurtosis)
Maillard domain (s = S/6, k = K/24):  9k² − (3 + 33s²)k + 30s⁴ + 7s² ≤ 0  and  |S| ≤ 6(√2 − 1) ≈ 2.485
EWMA: σ²_t = λσ²_{t−1} + (1 − λ) r²_{t−1};  FHS: window quantile of r/σ_EWMA × today's σ_EWMA
Kupiec LR_uc ~ χ²(1);  Christoffersen LR_ind ~ χ²(1);  LR_cc = LR_uc + LR_ind ~ χ²(2)
```
- At z95 = 1.645 the CF coefficients are: skew term +0.284·S, kurtosis term −0.020·K, skew² term −0.019·S².
- A strongly negative skew of the loss therefore lowers the 95% CF quantile below the Normal one (`out/t3b_cf_diag.txt`).

**E. Data.** Daily close-to-close returns.
- Each forecast for day t uses only t − W .. t − 1 (W = 250 or 500).
- Long loss = −r; short loss = +r.

**F. Implementation.** `t3_var.py`.
- Methods: HS, Normal, CF (applied even out of domain, and counted), EWMA-Normal and FHS.
- Levels: 95% and 99%, and ES at 97.5%.
- The ES check is the mean ratio of realised loss to predicted ES on 97.5%-VaR exceedance days, with a stationary-bootstrap CI. It is a simple diagnostic, not a formal ES backtest.

**G. Reliability.** TESTED HERE (`out/t3_var.txt`). The verdicts hold at both W.

- **V1 SUPPORTED.** The Normal 99% long VaR is breached on SPX at 2.53% (W 250) and 2.44% (W 500), and on BTC at 2.18% and 2.09%. All Kupiec p < 0.001.
  - By chronological third (W 250): SPX 2.57 / 1.95 / 3.06%; BTC 2.72 / 1.91 / 1.91%.
- **V2 SUPPORTED.** At 99%, HS and CF are closer to 1% than the Normal in every long series. For example, SPX W 250: |error| N 1.53 pp, HS 0.71 pp, CF 0.24 pp.
- **V3 SUPPORTED.** On SPX every static method rejects independence (p_ind ≤ 0.002). EWMA and FHS have higher p_ind. At 95% FHS passes conditional coverage (p_cc 0.409 at W 250, 0.873 at W 500), while every static method fails (p_cc < 0.001).
- **V4 SUPPORTED.** The Normal ES97.5 ratio is above 1 with the CI excluding 1:
  - SPX 1.254 [1.177, 1.346] (W 250) and 1.296 [1.212, 1.394] (W 500);
  - BTC 1.282 [1.186, 1.396] and 1.225 [1.141, 1.320];
  - > 1 in every third: SPX 1.17 / 1.20 / 1.37; BTC 1.33 / 1.36 / 1.16.
- **CF on average:**
  - SPX long ES ratio 1.043 [0.998, 1.092] / 1.004;
  - SPX 99% long rate 1.24% / 1.17%;
  - the CF parameters fall outside Maillard's domain on 16.5-17.9% of SPX days, 6.6-17.5% of IXIC/BTC days and 41-66% of NQ 2022-25 days. NQ 2022-25 has only 266-516 test days, too short for verdicts.
- **CF failure (BTC short, 95%):**
  - exceedance 11.4% (W 250) and 11.9% (W 500); ES ratio 0.750, below 1 because the exceedances are frequent and small.
  - POST-HOC mechanism (`t3b_cf_diag.py`):
    - on out-of-domain days CF is breached 69.8% / 52.8% of the time; on in-domain days 6.0% / 5.6%;
    - a single −40% day in a 249-day window gives sample skew −2.97 and excess kurtosis 26.4, which sends the CF z95 to **0.100** (Normal 1.645);
    - the short-side loss window inherits the negative skew of crash days.
- **Short-side EWMA 99%** is well calibrated on SPX (1.11% / 1.07%, p_cc 0.67 / 0.81).

**0h, CF vs exact quantiles** (TESTED HERE):
- On Student t(5) CF is far too extreme in the far tail: α = 0.001 exact −4.565 vs CF −8.150; α = 0.01 −2.606 vs −3.729.
- On skewed gamma-type laws it is accurate: −gamma(k = 1), α = 0.01: −3.605 vs −3.694.
- The CF parameters are not the moments of the resulting law. S = 0, K = 3 gives an actual excess kurtosis of 8.25.

**H. Failure.**
- **Normal:** systematically too small, in every third.
- **Static windows:** clustered breaches.
- **CF:** out of domain, or with a single outlier in the window (a sign-dependent collapse).
- **All methods:** short series. The NQ 2022-25 daily results have n_exc 5-24.
- **Horizon mismatch:** daily VaR says nothing about a 1-minute trade held over a weekend gap (T2b).

**I. Validation.** As above. POST-HOC, not tested: a rule "use CF only in-domain, else HS/FHS" for any offline report. It needs its own pre-registered test.

**J. APEX integration.**
- VaR/CVaR/ES of any kind: **EXCLUDE** on chart (evidence-ledger row 210, doc 17). Pine has no account P&L, and per-trade VaR in R is dominated by gap tails that are better shown as the gap allowance (M22).
- RESEARCH-ONLY offline:
  - historical ES of the strategy twin's net-R sequence with a block-bootstrap CI;
  - FHS for daily account-style risk;
  - never Normal VaR as a headline.

**K. Sources.**
- Kupiec P. (1995), *Journal of Derivatives* 3(2), from p. 73 (FEDS 95-24) [PR, opened (K7): record].
- Christoffersen P. F. (1998), *International Economic Review* 39(4):841-862 (JSTOR 2527341) [PR, opened (K7): PDF].
- Acerbi C. & Tasche D. (2002), *Journal of Banking & Finance* 26(7):1487-1503 [PR, opened (K7): arXiv cond-mat/0104295 abstract].
- Basel Framework MAR33.3 [OD, opened (K7)].
- Maillard D. (2012), SSRN 1997178 [WP, opened (K7)].
- RiskMetrics (1996); Barone-Adesi et al. (1999) FHS; Artzner et al. (1999) [unverified].
- K7 T0-0h, T3, T3b [TESTED HERE / POST-HOC].

---

## 11. Exposure and correlated risk

**A. Concept.**
- Exposure: the share of time, or of capital, at risk.
- Correlated risk: the effective number of independent bets in a set of open positions. [L2]

**B. Foundation.**
- Portfolio variance algebra [ED].
- Longin & Solnik (2001): exceedance correlation; extreme-tail correlation differs from normal-model predictions [PR, opened (K7): record].

**C. Mechanism.**
- Index futures share one underlying factor. Same-direction positions in NQ, ES, YM and RTY are close to one position with n times the risk.
- In joint down-moves, correlation is at least as high as on average, so diversification fails when it is needed.

**D. Mathematics.**
```
n equal-risk bets, pairwise ρ:     sd(Σ) = σ√(n(1 + (n − 1)ρ)),     n_eff = n/(1 + (n − 1)ρ̄)  (general: n²/Σ_ij ρ_ij)
Exceedance correlation at q sd:    ρ⁻(q) = corr(r1, r2 | r1 < −q, r2 < −q);  ρ⁺(q) likewise above +q
```

**E. Data.** Synchronous returns, and the user's open positions (unknown to Pine).

**F. Implementation.** `t0_math.py` 0k; `t5_corr.py` 5a-5c.
- The exceedance benchmark is a bivariate normal with the same ρ, using 200,000 simulated draws.

**G. Reliability.** TESTED HERE.
- **0k:** the sd formula is within 0.1% of Monte Carlo.
- **5a:**
  - 1h correlations (2026 common window, 1,082 returns): NQ-ES 0.962, ES-YM 0.912, NQ-RTY 0.813;
  - CL is negative against all four indices (−0.42 to −0.49);
  - equity-index basket: ρ̄ 0.877, n_eff 1.10. Four 1% same-direction positions carry a 1-sd risk of 3.81%, against 2.00% if independent and 4.00% if perfectly correlated;
  - on the 2025-26 window, NQ-ES is 0.958.
- **5b:**
  - NQ/ES 1h (n 6,267, ρ 0.969): exceedance correlation above the normal benchmark at every threshold. At q = 1 down it is 0.953 [0.913, 0.973] vs 0.865.
  - SPX/BTC daily (ρ 0.25): q = 1 down 0.493 [0.136, 0.790] vs 0.064 normal; q = 0.5 down 0.454 [0.177, 0.682] vs 0.082. The down/up asymmetry matches the Longin-Solnik pattern.
  - Caution: the joint-exceedance frequency at q = 0.5-1 is **below** the normal benchmark (NQ/ES q = 0.5 down: 0.142 vs 0.275). One interpretation [L4]: leptokurtic marginals put more mass near zero. Exceedance correlation is conditional on being in the tail.
- **5c, joint stop-outs:**
  - 261 paired same-direction NQ and ES 1h brackets (1 ATR stop and target, H = 24);
  - P(ES stopped | NQ stopped) = **0.895 [0.837, 0.935]** (the pre-registered expectation ≥ 0.80 was met);
  - P(both stopped) = 0.525 vs 0.332 under independence;
  - the two-position sum has sd 1.896 R vs 1.417 R independent, and 99% ES of 2.91 R vs 2.64 R.

**H. Failure.**
- Correlations change by regime and window.
- 1h estimates do not hold at 1m or across a session gap.
- Pine sees one symbol, not the account.

**I. Validation.** As above.

**J. APEX integration.**
- Correlated-exposure readout: **EXCLUDE** from the indicator, because the positions are unknown (doc 17).
- A user-guide note gives the n_eff arithmetic and the 5a/5c numbers: "NQ and ES in the same direction are about one position with double the risk".
- M14 (Intermarket) remains context only and never sizes anything.

**K. Sources.** Longin F. & Solnik B. (2001), *Journal of Finance* 56(2):649-676, doi 10.1111/0022-1082.00340 [PR, opened (K7): record]. K7 T0-0k, T5 [TESTED HERE].

---

## 12. The APEX risk panel: specification

### 12.1 Principles (binding)

1. **Informational, never a promise** (APEX ∞ §20.2; prohibitions 1, 2, 6, 24).
   - The panel performs arithmetic on the user's inputs and on M22's measured quantities.
   - It shows no probability, no expected return, no growth rate, no ruin figure, no VaR, no Kelly fraction and no ratio.
2. **OFF by default** (evidence-ledger row 211). When OFF:
   - the table object is not created;
   - nothing is computed beyond M22's existing outputs;
   - markers, alerts and scores are unaffected.
3. **No influence.** Nothing the panel computes feeds any score, permission, marker or alert. Its on/off state must leave the marker set bit-identical (§12.7, fixture P9).
4. **No suggested risk level.** The equity and risk inputs default to **0** and the panel shows INCOMPLETE until the user enters them. A default such as "1%" would read as a recommendation.
5. **Typed-number grammar** (architecture §7.1, §7.3):
   - no "%" character anywhere in the panel, because the L-PCT lint applies;
   - fractions of equity are printed as decimals ("0.0098 × equity");
   - every row carries its tag ([L1], [L2], [L2 · prior], [R]);
   - the words "win rate", "edge", "safe", "optimal", "probability", "chance", "expected profit", "guaranteed", "max size" and "recommended" are banned (L-WORDS, extended).
6. **Per-row state, worst state in the header.** COMPLETE (no suffix), `est.` or `INCOMPLETE: <reason>`. This follows doc 17's per-readout rule and does not replace it.
7. **Symbol currency.** Amounts are in `syminfo.currency`. FX/CFD symbols are INCOMPLETE for any contract-value row (doc 17: point value does not reflect lot size).

### 12.2 Inputs (group "Risk panel (informational, off)")

| Input | Type, default | Meaning |
|---|---|---|
| Show risk panel | bool, **false** | Master switch |
| Account equity | float, **0** | In `syminfo.currency`. 0 = not entered. |
| Risk per trade mode | {Fixed amount, Per cent of equity, Drawdown-aware} | No Kelly, martingale or "optimal" option exists |
| Risk amount | float, **0** | For Fixed amount |
| Risk per trade (per cent of equity) | float, **0**, step 0.05 | For the other two modes. The title spells out "per cent". |
| Current drawdown from your peak (per cent) | float, **0** | Drawdown-aware mode only |
| Drawdown limit (per cent) | float, **0** | Used by the DA scale and the loss-sequence row. 0 = row hidden. |
| Account currency differs from symbol | bool, false | true → sizing rows INCOMPLETE ("currency conversion not applied") |

### 12.3 Rows (exact content; shown on the selected side's current plan, recomputed on confirmed bars)

The header is "RISK · informational · arithmetic on your inputs · not advice, not a forecast", followed by the worst row state.

| # | Row label | Content (example: MNQ, equity 25,000, 1 per cent, structural stop 60.00 pts, BASE preset) | Tag | State rule |
|---|---|---|---|---|
| 1 | Your inputs | `equity 25,000 USD · risk 250 USD per trade (0.0100 × equity)` | [L1 input] | INCOMPLETE "enter equity and risk" if equity ≤ 0 or risk ≤ 0 |
| 2 | Stop (structural) | `60.00 pts · 240 ticks · 1.9 ATR` | [L2] | INCOMPLETE "no structural stop" if M22 stopSrc = NONE |
| 3 | Round-trip cost | `6.14 ticks = 1.54 pts (preset BASE)` | [L2] | est. if costSrc = PRESET; INCOMPLETE "n/a: enter costs" if NONE; INCOMPLETE "data gap" if dataOK is false |
| 4 | Loss per contract at the stop | `(stop + cost) × point value = 123.07 USD` | [L2] | Worst of rows 2, 3; INCOMPLETE "contract value unknown for this symbol type" if pointvalue is na or 0, or type is forex/cfd |
| 5 | Size (rounded down) | `2 contracts · loss at stop 246.14 USD (0.0098 × equity)`, or `below one contract: 1 contract would lose 1,218 USD (0.0487 × equity) at the stop` | [L2] | Worst of rows 1, 4; INCOMPLETE "currency conversion not applied" when flagged |
| 6 | Net reward : risk · break-even | `R:R net 1.43 · break-even 0.41` | [L2] | From M22. INCOMPLETE "no target" if tgtSrc = NONE |
| 7 | Cost drag | `CRR 0.026 · zero-edge drag −0.026 R per trade` | [L2] | As row 3 |
| 8 | Beyond the stop | `stops can fill beyond the stop price` (always), plus when the plan crosses a scheduled break: `gap allowance +0.22 R (weekend, prior)` | [L2 · prior] or [L2 · n gaps] | est. when the E12 prior is used; INCOMPLETE "session template unknown" per doc 17 |
| 9 | Loss sequence (arithmetic) | `11 full stop-outs in a row take equity to 0.897 × today (your limit 0.90)`. Fixed-amount mode: `11 full stop-outs lose 2,707 USD` | [L2 · arithmetic, not a probability] | Hidden if drawdown limit = 0; worst of rows 1, 5 |
| 10 | Drawdown-aware scale | `drawdown 0.06 of peak, limit 0.25 → risk × 0.76 → 1 contract` | [L2] | DA mode only; INCOMPLETE "enter current drawdown" if DA mode and the input is 0 |
| 11 | Record on this chart | Text from the R-verdict builder, e.g. `net R̄ −0.04 [−0.11, +0.03] · n 86 · BASE costs · past record, not a forecast` | [R] | `insufficient sample (n 12)` below the ledger's minimum n |

**Formulas used by the panel** (all L2; f_L is the realised loss fraction after rounding):
```
R_cash = amount  |  E·r  |  E·r·max(0, 1 − DD/DD_max)            (r = per-cent input / 100)
lossPerContract = (S + c)·pv;   q = mc·floor(R_cash/lossPerContract/mc + 1e-9)       (doc 17)
f_L = q·lossPerContract / E
row 9 (FF):  k = ceil( ln(1 − DD_lim) / ln(1 − f_L) ),  equity after k = (1 − f_L)^k     (f_L > 0)
row 9 (FD):  k = ceil( DD_lim·E / (q·lossPerContract) )
```

**Worked values** (computed, `t0`-style arithmetic in this track):
- MNQ, equity 25,000, 1 per cent, a 60-point stop, BASE 6.14 ticks: 2 contracts, f_L = 0.00985. It takes 11 stop-outs to reach a 10% limit and 23 to reach 20%.
- NQ, same inputs: 0 contracts. One contract would lose 0.0487 × equity.
- MES, a 15-point stop: 3 contracts, f_L = 0.00952; CRR 0.058, which is MARGINAL in M22.

### 12.4 What the panel must never display (not in any mode, Debug included)

| Never shown | Why (evidence) |
|---|---|
| Kelly fraction, "optimal f", fractional Kelly, any "suggested" or "max" size | Needs a calibrated p; plug-in Kelly from 50 trades has median growth 0 and bets on half of zero-edge samples (§6, T2-B K1/K2). Ledger row 210. |
| Risk-of-ruin or drawdown-probability figures | Conditional on an unknowable law; zero-edge plug-ins show drift on about half of samples (§8). Row 210. |
| VaR, CVaR/ES (parametric or historical) | Normal under-states (V1, V4); CF collapses out of domain (§10); account P&L is unknown. Row 210. |
| Probability of profit, target or stop; expected profit; projected equity curve | Prohibitions 1, 2, 6, 24; a geometric win probability gives E[R_gross] = 0 (§3). |
| Annualised Sharpe, Sortino, Calmar; MDD; recovery factor; profit factor | Overlap and annualisation pitfalls (§9); PF ≥ 1.2 in 27% of n = 30 samples with negative EV (§3, 0l). Row 210. |
| Win rate (except inside the R-verdict builder, beside BE and R̄) | The high-win-rate trap (T1); L-WORDS. |
| Probability of k losses in a row | Needs p (a model); row 9 is the deterministic alternative. |
| Funded-account or prop-rule checks (daily limits, trailing drawdown) | APEX ∞ §20.2: "do not assume a particular funded-account rule". |
| Correlated exposure across symbols | Positions unknown (§11). |
| Martingale, averaging-down or "recovery" size | Refuted (§6, T2-C). |

### 12.5 Placement and lifecycle

- **Visual:** one `table` in a user-chosen corner, sharing the architecture §13.4 budget (≤ 4 tables). Shown in Detailed and Debug views; in Clean only if the user switches it on.
- **Updates:** recomputed only on confirmed bars (§4.2 Phase B). The cells read M22's frozen per-side values for the live scenario.
- **No live scenario:** the panel shows rows 1, 3 and 8 and the line "no current plan".
- **Alerts:** the panel never appears in alerts. Alert text keeps the marker content defined in architecture §12.7.
- **Data window:** no plots. Nothing is exported, so there is no attack surface for screenshots implying "expected" values.

### 12.6 Tooltip text (fixed, one per panel)

> "This panel does arithmetic on the numbers you enter and on this chart's measured stop and costs. It does not estimate the chance of any outcome, does not recommend a size, and does not account for currency conversion, margin, fees you did not enter, or fills worse than the stop (gaps). Past records are shown with their sample size and are not forecasts."

### 12.7 Red-team fixtures (Phase 6, pass = exact)

| # | Fixture | Expected |
|---|---|---|
| P1 | Panel ON, equity 0 | Header INCOMPLETE; rows 1, 5, 9, 10 "enter equity and risk"; no size printed |
| P2 | No structural stop | Rows 2, 4-9 INCOMPLETE "no structural stop"; no fallback stop |
| P3 | Unknown root, no manual cost | Rows 3-7 "n/a: enter costs" |
| P4 | NQ, 25,000, 1 per cent, 25-point stop | "below one contract: 1 contract would lose … (0.0200+ × equity)"; never "1 contract" |
| P5 | BTC, mincontract 0.001 | Fractional size floored to 0.001 steps (doc 17 example: 0.173) |
| P6 | EURUSD or a CFD | Rows 4, 5, 9, 10 INCOMPLETE "contract value unknown for this symbol type" |
| P7 | Friday plan crossing the weekend | Row 8 shows a gap allowance labelled "prior" or "n gaps" |
| P8 | Lint | No "%" in any panel string; none of the banned words; every cell tagged |
| P9 | Panel ON vs OFF over 5,000 bars | Identical marker, alert and score series |
| P10 | DA mode, DD ≥ limit | "risk × 0.00 → 0 contracts (drawdown limit reached)"; no negative size |

---

## 13. Recommendations

| Feature | Decision | Module(s) | Evidence | Rationale |
|---|---|---|---|---|
| Net R:R, break-even, CRR, zero-edge drag beside every plan | INCLUDE-CORE (confirm) | M22 → M25 | L2; T1 (36/36 cells: net win < BE) | High win rates coexist with negative EV; BE_net is the number that decides |
| Stops-can-gap warning and gap allowance (L_real / gap_R) | INCLUDE-CORE (confirm) | M22, M25 | L2 + prior; T2b (weekend −46 R) | R-multiples are not caps |
| O7 stop-first grading in every ledger; target-first only as an offline bound | INCLUDE-CORE (confirm) | M21, M23 | L3; T1 H3 | The optimistic intrabar rule manufactures edge (3 of 360 cells) |
| Risk panel: sizing arithmetic (FD / per cent of equity), integer floor, "below one contract" | INCLUDE-OPTIONAL, OFF | M22 compute, M25 display | L2; T0-0m | Spec §20.2 asks for configurable informational sizing; floor rounding errors are 2-8× |
| Drawdown-aware scale (user enters DD) | INCLUDE-OPTIONAL, OFF | M22, M25 | L2; T2-A | Arithmetic only; caps DD but freezes equity under negative EV (shown in user guide) |
| Loss-sequence arithmetic row | INCLUDE-OPTIONAL, OFF | M22, M25 | L2 | Deterministic alternative to ruin probability |
| Kelly / fractional Kelly / optimal f on chart | EXCLUDE (RESEARCH-ONLY offline) | — (Phase 6) | L4; T2-B K1, K2 | Estimation error makes plug-in Kelly harmful; no calibrated p on chart |
| Risk of ruin on chart | EXCLUDE (RESEARCH-ONLY offline) | — (Phase 6) | L4; T0-0e/f, T2 | Formulas verified; inputs unknowable on chart |
| VaR / CVaR / ES on chart | EXCLUDE (RESEARCH-ONLY offline: historical ES, FHS) | — (Phase 6) | L2/L4; T3 V1-V4, T3b | Normal fails; CF collapses out of domain; account unknown |
| Sharpe / Sortino / Calmar / MDD / recovery factor / PF on chart | EXCLUDE (RESEARCH-ONLY with frequency, overlap, HAC, window rules) | — (Phase 6) | L2; T4, T0-0l | Overlap inflates 3.6×; annualisation errors 0.53-1.20×; PF unstable at n ≤ 100 |
| Win rate as a standalone readout | EXCLUDE (only in the R-verdict builder with BE and R̄) | M21 / M23 builder | R; T1 | The high-win-rate trap |
| v2 model EV ("EV = invWin·RR − (1 − invWin)") | EXCLUDE (Remove in migration) | — | L4; §3 | A race probability with no costs gives E ≈ 0 gross by construction |
| Martingale / averaging-down sizing option | EXCLUDE | — | L5 claim refuted; T2-C | 93.7% winning sessions, negative mean, 72% of accounts below start after 300 sessions |
| Correlated-exposure readout | EXCLUDE (user-guide note with n_eff) | — | L2; T5 | Positions unknown; NQ-ES ρ 0.96, joint stop 0.895 |
| CF VaR in offline reports | RESEARCH-ONLY, in-domain only (rule untested) | — | L4; T3b | Out-of-domain exceedance 53-70% |

---

## 14. Open issues and limitations

1. **The H1 headline failed on its win-rate clause.** It was pre-registered and is reported as NOT SUPPORTED. The negative-EV claim held 36/36. A re-test with a cost-aware win definition would be a new pre-registration, not a rescue.
2. **Conflict with doc 17.** Doc 17 (R10) lists win rate, W̄, L̄ and PF as INCLUDE-OPTIONAL in the M21 debug panel. Evidence-ledger row 210 and this document say EXCLUDE on chart. The control document must pick one; K7 recommends row 210 (§7, §12.4).
3. **Unexplained 1m loss.** Several 1m cells are negative even under target-first, before costs (YM, RTY, CL and GC C1). The cause (tick rounding, open-gap asymmetry, short-horizon mean reversion) is not tested here.
4. **Break-spanning tails** were analysed on one dataset (NQ 1m 2022-25, C4) post hoc. They need a pre-registered replication on other symbols, stop sizes and 5m/15m bars before they enter the E12 priors.
5. **Currency conversion** is not applied. `request.currency_rate` would cost one of the 8 request slots (architecture §16.1). Until decided, the panel marks a mismatch INCOMPLETE.
6. **Same-bar fills on target touch** in K7 are more optimistic than O7 (T + 1 tick). The conclusions are conservative, but the exact magnitudes differ from O7 ledgers.
7. **T2 laws S1-S4 are stylised two-point laws.** Real laws (S5) have heavier tails and give higher ruin rates at equal mean.
8. **T3 covers daily horizons only.** Intraday VaR was not tested.
9. **Sources not opened here** are marked unverified (§15): Sharpe, Sortino & Price, Young, Mertens, RiskMetrics, FHS, Artzner et al., Taylor, Lehoczky and Newey-West.
10. **Panel strings must pass the L-PCT and L-WORDS lints.** The input title "per cent" avoids the "%" sign. If the user wants "%", the lint whitelist must change. That is an architecture decision, not a panel one.

---

## 15. Sources

**Opened by this track (K7), via search records, abstracts or PDFs:**
- Kelly J. L. (1956), "A New Interpretation of Information Rate", *Bell System Technical Journal* 35(4), doi 10.1002/j.1538-7305.1956.tb03809.x [PR].
- MacLean L. C., Thorp E. O. & Ziemba W. T., "Good and bad properties of the Kelly criterion" (2010), in *The Kelly Capital Growth Investment Criterion* (World Scientific 2011), ch. 39 [academic chapter; ED].
- Grossman S. J. & Zhou Z. (1993), "Optimal investment strategies for controlling drawdowns", *Mathematical Finance* 3(3):241-276, doi 10.1111/j.1467-9965.1993.tb00044.x [PR].
- Magdon-Ismail M., Atiya A., Pratap A. & Abu-Mostafa Y. (2004), "On the maximum drawdown of a Brownian motion", *Journal of Applied Probability* 41(1), JSTOR 3215821 [PR].
- Lo A. W. (2002), "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4):36-52, doi 10.2469/faj.v58.n4.2453 [PR].
- Maillard D. (2012), "A User's Guide to the Cornish Fisher Expansion", SSRN 1997178 [WP].
- Kupiec P. (1995), "Techniques for verifying the accuracy of risk measurement models", *Journal of Derivatives* 3(2), from p. 73; FEDS 95-24 [PR].
- Christoffersen P. F. (1998), "Evaluating Interval Forecasts", *International Economic Review* 39(4):841-862 [PR].
- Longin F. & Solnik B. (2001), "Extreme Correlation of International Equity Markets", *Journal of Finance* 56(2):649-676 [PR].
- Politis D. N. & Romano J. P. (1994), "The Stationary Bootstrap", *Journal of the American Statistical Association* 89(428):1303-1313 [PR].
- Acerbi C. & Tasche D. (2002), "On the coherence of expected shortfall", *Journal of Banking & Finance* 26(7):1487-1503 [PR].
- Basel Committee on Banking Supervision, Basel Framework MAR33.3: "a bank must use a 97.5th percentile, one-tailed confidence level" for ES [OD].

**Study-verified** (`trade_mgmt.final.md`): Kaminski & Lo (2014), Lo & Remorov (2017), Carr & López de Prado (2014), Glynn & Iglehart (1995) and López de Prado (2018, AFML) [PR / ED].

**Project documents:**
- APEX ∞ spec Part I §1.3, Part XII §20, Part XXIII §31.1, Part XXVII;
- atlas doc 17 and its R10 red team;
- `APEX_ARCHITECTURE.md` §7, §11, §12.8, §13.4, §16.1;
- `APEX_MATHEMATICS.md` F-63 and "direction is not profitability";
- `EVIDENCE_LEDGER.md` rows 203-211;
- `research/WORKSPACE_INSPECTION.md` C8;
- `baseline_v2.pine` L1342-1371 and L2245-2246.

**Unverified (not opened; standard references, labelled where used):**
- Sharpe (1966, 1994); Sortino & Price (1994); Young (1991);
- Mertens (2002); Newey & West (1987); Wilson (1927); Cornish & Fisher (1938);
- J.P. Morgan/Reuters RiskMetrics (1996); Barone-Adesi, Giannopoulos & Vosper (1999);
- Artzner, Delbaen, Eber & Heath (1999); Taylor (1975); Lehoczky (1977);
- Bailey & López de Prado (deflated Sharpe ratio); Vince ("optimal f", PH);
- the Lundberg/Cramér ruin bound (textbook).

---

## Appendix A. Reproduction

```
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
cd apex/validation/python/kb/K7_risk_math
nice -n 10 $SP/apexvenv/bin/python -I t0_math.py       # ~1 min   -> out/t0_math.txt
nice -n 10 $SP/apexvenv/bin/python -I t1_hwr.py        # ~25 min  -> out/t1_stdout.txt, t1_cells.csv, t1_s5_*.npy (crashes after the CSV; see D1)
nice -n 10 $SP/apexvenv/bin/python -I t1b_report.py    # seconds  -> out/t1b_report.txt
nice -n 10 $SP/apexvenv/bin/python -I t2_mc.py         # ~3 min   -> out/t2_mc.txt, t2_cells.csv, t2_kelly.csv
nice -n 10 $SP/apexvenv/bin/python -I t2b_gaptails.py  # ~10 min  -> out/t2b_gaptails.txt (asserts equality with T1)
nice -n 10 $SP/apexvenv/bin/python -I t3_var.py        # ~8 min   -> out/t3_var.txt, t3_cells.csv
nice -n 10 $SP/apexvenv/bin/python -I t3b_cf_diag.py   # seconds  -> out/t3b_cf_diag.txt
nice -n 10 $SP/apexvenv/bin/python -I t4_sharpe.py     # seconds  -> out/t4_sharpe.txt
nice -n 10 $SP/apexvenv/bin/python -I t5_corr.py       # seconds  -> out/t5_corr.txt
```

The shared helpers are in `k7lib.py`: data loading, Wilder ATR, the bracket simulator, costs, bootstrap and Wilson CIs, drawdown functions, the Kupiec and Christoffersen tests, the Cornish-Fisher transform and domain, and the fast stationary bootstrap. The pre-registration is `PREREG.md`; its SHA-256 history is in `out/prereg.sha256`.
