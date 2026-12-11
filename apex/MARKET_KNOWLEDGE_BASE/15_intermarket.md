# 15 · Intermarket and Macro Context

Author role: R7, multi-timeframe and intermarket specialist. Spec coverage: APEX_ULTIMATE_SPEC section 12, plus the intermarket parts of sections 13.2 (missing-data weights), 16 (news and event risk) and 21 (red team). APEX ∞ cross-reference: Module 14 (Intermarket Engine), §15 (macroeconomic and intermarket analysis) and §15.1 (news and event risk).

**How to read the evidence tags**
- **[R7-Tn]** is a test run by the R7 role in this workflow session on the study's local CME data. Scripts and raw outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r7_tools/`: `r7_corr.py` → `out_r7_corr.txt` (T1, correlation, stability, lead-lag), `r7_corr_null.py` → `out_r7_corr_null.txt` (T1b, a constant-correlation null with volatility clustering), `r7_corr_robust.py` → `out_r7_corr_robust.txt` (T1c, robust estimators), `r7_corr_sup.py` → `out_r7_corr_sup.txt` (T1d, same-source 15-minute pairs including the sister pairs GC-SI, 6E-6B and micro BTC-ETH). They are **exploratory**, not pre-registered. Every number is quoted here with its method, dataset and n, because the scratchpad can be cleared.
- **[study: key §x]** is a number from a combined study report (`brief/study/<key>.final.md`), replicated by that study's researcher B unless stated otherwise.
- **[R10]** marks a correction or re-test by the independent red-team role (R10), with its scripts in `scratchpad/r10_r7/`. See the section "Red-team review (R10)" at the end.
- **[atlas: NN]** points to a sibling document in `apex/MARKET_KNOWLEDGE_BASE/`. Atlas 11 §3.9 (R5) already measured correlation instability on 15-minute data; R7-T1 extends it to 13 months of 1-hour data with a fairer null.
- **[docs: file:line]** quotes the official Pine v6 manual mirror `docsrc/jabez4jc_pinescriptv6/`.
- **[unverified]** means I could not open the source in this session and no study verified it. Web search was unavailable to the first pass of this document (credits exhausted) and was not used in the revision. In particular, **no TradingView ticker below has been checked on a live chart** (tradingview.com is blocked by the proxy). Tickers are candidates; every one is a user input with a fail-soft path.

**Datasets used by R7-T1** (1-hour log returns, UTC, local CME files)
- ES, NQ, YM, RTY 1H: 2025-03-21 → 2026-04-15 (5,993 aligned returns per pair).
- CL 1H: 2025-06-01 → 2026-04-15 (4,306 aligned returns with ES).
- GC: 15-minute bars resampled to 1H, 2026-01-20 → 2026-04-15 (1,172 aligned returns with ES). The GC 1H file is not used, because it splices contract months (study: smt_inter §1.5).
- 6E (euro FX futures) 1H: 2026-03-08 → 2026-04-15 (607 with ES). MBT (micro bitcoin futures) 1H: 2026-02-23 → 2026-03-27 (529 with ES).
- Returns are computed only between consecutive aligned hours (a gap of exactly 1 hour). No return spans a halt, a weekend or a missing bar.
- **R7-T1d** uses 15-minute bars from one source (`brief/study/smt_data/cme/`, one timestamp convention for every symbol): ES, NQ, GC, SI (2026-01-20 → 04-15), 6E, 6B (2026-03-08 → 04-15), MBT and MET (micro bitcoin and micro ether futures, 2026-02-22 → 03-27). Returns only between consecutive aligned 15-minute bars.

**Module map.** R5's IDs from atlas 11 (M0 DATA, M1 NORM, M2 REGIME, M3 BIAS, M4 DOL, M6 FQ, M8 CAL, M9 RISK, **M10 INTER**, MV harness) and M11 MTF from atlas 14.

---

## 1. Scope and role in APEX

The intermarket layer reads other instruments (the dollar, yields, metals, energy, equity indices, sector ETFs, breadth, volatility indices, bitcoin, or any user-chosen symbol) and turns them into **context with a stated reliability**. Its governing facts, from the evidence below:

1. **No reference symbol has shown directional skill at DOL horizons** (minutes to a few days) beyond the chart's own geometry: not SMT, not breadth, not lead-lag at bar scale.
2. **Correlations between instruments are unstable.** A single full-sample correlation is not a structural fact, and a correlation of price levels is meaningless for trending series.
3. **Optional data must fail soft.** A missing, delayed or misaligned reference symbol must lower data quality to 0 for that term, never contribute a normal value (spec §12 and §13.2).
4. **News cannot be detected without a calendar feed.** Pine has none for macro releases, so APEX offers user-entered event windows and labels any volatility-spike detector as exactly that.

| APEX module | What this document gives it |
|---|---|
| **M10 INTER** (APEX ∞ Module 14) | The reference registry, aligned returns, correlation and its stability gate, beta and residuals, lead-lag diagnostics, the SMT sister state, per-reference data quality |
| M0 DATA | Fail-soft symbol handling, the alignment flag, the freshness guard, the delayed-feed detector |
| M2 REGIME | Optional context: the volatility-index level and term structure (variance), correlation-regime flags. Never a trend vote |
| M3 BIAS (B) | Gated candidates only (residual relative strength, crypto funding). Zero weight by default |
| M4 DOL (C/D) | An optional, small, ledger-calibrated PoT shift for "sister-swept" pools (the only cross-asset effect that survived controls) |
| M6 FQ (F) | Coverage and stability of the intermarket term; "event window active"; "reference data missing" |
| M8 CAL | Ledger cells that measure each intermarket claim on the user's own chart |
| M9 RISK / tradeability (§16) | Manual event windows and event-variance multipliers; "news/event risk: unknown (no calendar)" when the user enters none |
| Visual (§17) | An optional intermarket panel (off by default): reference, return correlation, stability, aligned-bar share |

---

## 2. Classification table

| Concept | E/A/D/C | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Reference-symbol registry with fail-soft (`ignore_invalid_symbol`) | E | strong | yes | Documented: returns `na` instead of halting [docs: other_timeframes_and_data.md:126-130] |
| Aligned returns (log returns; Δyield for yields; no cross-gap returns) | E / A | strong | yes | The only valid input to correlation |
| Correlation of price levels | C | strong (against) | yes, but excluded | Trending levels give spurious values; ES-MBT levels −0.22 vs returns +0.53 [R7-T1] |
| Rolling correlation of returns | A | strong (method) | yes | `ta.correlation` ignores `na` and reaches further back to fill the window [docs: reference/ta.md:491-509] |
| Correlation instability | A | strong for cross-asset pairs and 1-hour index pairs over 13 months; weak for same-asset sisters over weeks | yes | 100-bar window ρ varies 1.3-2.7× more than fat-tail-preserving constant-correlation nulls on all 8 one-hour pairs (p < 0.002) [R10 re-test of R7-T1b, whose Gaussian null gave 3.2-4.0×]; GC-SI and 6E-6B (15m, 5-12 weeks) sit inside the nulls |
| Fisher-z confidence interval | A | strong (method) / weak as an iid CI for returns | yes | The iid CI is 3.5-7.8× narrower than a block bootstrap on the long hourly samples; use a block bootstrap or the dispersion test [R7-T1] |
| Robust correlation (Spearman, winsorised Pearson) | A | strong (method) | yes (proxy for Spearman in Pine) | ES-CL Pearson −0.27 vs Spearman −0.07: a few joint jump bars drive the Pearson value [R7-T1c] |
| Beta / residual relative strength | A (method) / C (as a signal) | weak (null) | yes | Continuous pair residual +0.014 logit, not significant [study: smt_inter §1.11] |
| Lead-lag at bar scale (≥ 1 min) | C | moderate (null) | yes | No liquid index pair beyond the band at 1H (at 15m ES-NQ L−1 = −0.031 is just beyond ±0.026, not Holm-significant); scattered |ρ(L)| ≤ 0.11 elsewhere, none Holm-significant at 1H [R7-T1, T1d]; tick-scale lead-lag exists but is not tradable [study: smt_inter §1.11] |
| SMT divergence as a reversal signal | C | moderate (against) | yes | 50.5% vs 50.8% reversal, n 16,258 / 16,187 [study: smt_inter §0.1] |
| Persistent "sister-swept" state as a PoT modifier | C / A | weak | yes | Δlogit +0.078 [+0.023, +0.133], about +1.5-1.9 pp; placebo +0.014 [study: smt_inter §0.3] |
| PSP, hidden (close) SMT, triad SMT, SMT × killzone | C | none | yes | No supporting statistics [study: smt_inter §2.5] |
| US Dollar Index composition | E | strong | yes | ICE weights: EUR 57.6%, JPY 13.6%, GBP 11.9%, CAD 9.1%, SEK 4.2%, CHF 3.6% [study: smt_inter §1.4] |
| Dollar / FX relationships as predictors | C / unverified | none tested | yes | EURUSD vs DXY largely compares EURUSD with itself (57.6% weight) |
| Treasury yields (US10Y, ZN) | E (price-yield inverse) | strong (definition) / none tested as a predictor | yes | Use Δy in basis points, not log returns of a yield |
| Gold, silver, crude, equity indices, sector ETFs as references | D (relationships) | none tested as predictors here | yes | Correlation signs and sizes change over time (R7-T1) |
| Breadth internals (TICK, ADD, VOLD, TRIN, % above VWAP) | E (definitions) / C (as predictors) | strong for contemporaneous description / none for prediction | yes, US index only | 36-38 sessions: no incremental forecasting value after time alignment [study: x1_internals §0.1] |
| Volatility indices (VIX, VIX1D, VIX3M) as variance inputs | A | moderate | yes | Second-order PoT input; key value is the term structure [study: x1_implied_vol §0] |
| Crypto perpetual funding (crowded side) | A | weak-moderate | yes (BTC perps) | BSL first +5.2 ± 2.1 pp above geometry when funding is negative (BTC 1h, 7,444 races) [study: x1_positioning §0.5] |
| COT positioning | C | moderate (null) | yes (weekly) | No side information for the prior week's range [study: x1_positioning §0.5] |
| Risk-on / risk-off composite | D | none | yes | Correlated components; no test |
| Manual event windows | E (the calendar facts the user enters) | strong (variance at releases) | yes | CPI/NFP 08:30 bar 3.9× (median 6.7×) the variance of the same hour on other days [study: x1_implied_vol §0.6] |
| News detection without a calendar feed | — | infeasible | no | Pine has no macro calendar; `request.economic()` returns values, not schedules |
| Volatility-spike ("abnormal move") detector | A (as a volatility event) | moderate | yes | Must be labelled an abnormal move, never "news" |
| Implied-vol term structure as an event cross-check | A | weak-moderate | yes (US indices) | AUC 0.87 for FOMC/CPI/NFP eves (2022-25); recall fell to 0.45 in 2025-26 [study: x1_implied_vol §0.7] |
| Yield curve (term spread, Δs in bp) | E (definition) | none tested | yes | Added by R10 (I22): months-to-years information, display only |
| Futures basis ln(F/S) | E (cost of carry) | none tested (index); crypto premium = I16 | yes | Added by R10 (I23): data-health and carry display; arbitrage-bound |
| Delayed-feed detection | E | strong (the problem) / moderate (the rule: derived and simulated, not run live) | yes | Delayed CME data produced a fake t = 14 internals edge [study: x1_internals §0.2]; the latched 90-s rule detects a 10-minute delay on every chart TF within one bar [R10 simulation] |

---

## 3. Features

### I1 · Reference-symbol registry, auto-defaults and graceful degradation
- **Classification:** E; strong.
- **Definition:** A small, user-configurable list of reference symbols (default: none enabled), each with a role, an expected correlation sign (Auto / Positive / Inverse), and a data-quality state. When a symbol is invalid, unavailable on the user's plan, misaligned or stale, its term is removed (quality 0) and the indicator keeps working.
- **Market mechanism:** none; robustness. TradingView does not guarantee every symbol, exchange prefix or delay status on every plan.
- **Mathematical implementation:**
  - **Inputs** (group "Intermarket", every input `display = display.none`, the overhaul's legend fix):
    ```pine
    bool   imOn   = input.bool(false, "Enable intermarket context", group = G_IM, display = display.none)
    string imSym1 = input.symbol("", "Reference 1 (blank = auto)", group = G_IM, display = display.none)
    string imSgn1 = input.string("Auto", "Expected sign", options = ["Auto", "Positive", "Inverse"], group = G_IM, display = display.none)
    ```
    `input.symbol("", …)` with an empty default is used by an open-source v6 script [study: smt_inter SMT-2].
  - **Auto-defaults by asset class** (`syminfo.type`, `syminfo.root`; both simple strings [docs: reference/syminfo.md:829-833, 467]). Candidate defaults, **all unverified on a live chart**:

    | Chart | Default reference(s) | Role |
    |---|---|---|
    | ES / MES | NQ (same prefix and contract suffix) | sister index (SMT) |
    | NQ / MNQ | ES | sister index |
    | YM, RTY and micros | ES | sister index |
    | GC | SI; optionally a dollar proxy | metals pair; dollar |
    | SI | GC | metals pair |
    | CL | ES (risk proxy) | context only |
    | EURUSD / 6E | GBPUSD / 6B | FX sister (DXY carries 57.6% EUR, so it is a poor sister) |
    | BTC spot / perps | ETH | crypto sister |
    | US stocks and ETFs | SPY or ES; optionally the sector ETF | market / sector |
    | Anything else | none | — |

    Build the auto ticker from the chart's own prefix and contract suffix (`syminfo.prefix`, `syminfo.ticker`, `str.replace`), as smt_inter's corrected spec does; its finding was that a hard-coded exchange prefix for micro contracts would silently return `na` [study: smt_inter SMT-2].
  - **Request:** one unique call per reference, inheriting the chart's modifiers so sessions and roll handling match:
    ```pine
    string imSym = imSym1 != "" ? imSym1 : autoRef   // autoRef = the asset-class default below, "" if none
    string tk    = imOn and imSym != "" ? ticker.inherit(syminfo.tickerid, imSym) : ""
    [rH, rL, rC, rT] = request.security(tk, timeframe.period, [high[1], low[1], close[1], time[1]],
      lookahead = barmerge.lookahead_on, ignore_invalid_symbol = true)
    ```
    - `ticker.inherit()` builds a ticker "with the same modifiers as the `from_tickerid`, including session, dividend adjustment, currency conversion, non-standard chart type, back-adjustment, settlement-as-close" [docs: other_timeframes_and_data.md:1253-1258].
    - An empty symbol requests the chart's own symbol [docs: reference/request.md:210], so a disabled module performs an inert, non-failing request. The module then forces q_r = 0, so the self-request (correlation 1 with itself) never feeds a statistic.
    - `ignore_invalid_symbol = true`: "the function returns `na` values in such a case instead of raising an error" [docs: other_timeframes_and_data.md:126-130].
    - `[1]` with `lookahead_on` at the chart timeframe is listed as a safe lookahead case [docs: other_timeframes_and_data.md:200-205].
  - **Quality state** per reference r: q_r = 0 if `na`; else q_r = aligned-bar share over the last 100 bars × freshness flag (I2) × stability gate (I4). The panel shows "Reference: no data", "misaligned (61% bars aligned)" or "unstable correlation".
  - **Graceful-degradation states** (evaluated on each confirmed bar, in this order; the first that applies wins):

    | State | Condition | q_r | What the user sees | Effect on the rest of APEX |
    |---|---|---|---|---|
    | OFF | module disabled, or no reference (blank and no auto default) | 0 | nothing (row hidden) | none; identical to a build without M10 |
    | NO DATA | requested values `na` (invalid symbol, not on the plan, before the reference's history starts) | 0 | "Reference: no data" | term removed; M6 notes "reference data missing" only if the user enabled it |
    | CLOSED | reference not trading on this chart bar (I2 session rule) | 0 for this bar, state frozen | "Reference closed" | last valid state held for display, not used |
    | MISALIGNED | aligned-bar share over the last 100 bars < 80% | 0 | "Misaligned (61% bars aligned)" | term removed |
    | STALE / AHEAD | freshness guard fails (I2), e.g. delayed chart with a real-time reference | 0 on realtime bars | "Reference out of sync" | term removed live; history unaffected |
    | INSUFFICIENT HISTORY | fewer than K·W aligned returns for the I4 gate | 0 | "Warming up (n/1,000)" | term removed |
    | UNSTABLE | I4 gate fails | 0 | "Unstable correlation" | display of the current window only, labelled |
    | OK | all checks pass | aligned share × 1 × 1 | correlation, stability, span | only the uses this document allows (display; I8 shift if enabled) |

    The 80% aligned-share threshold is a judgement default, not a measured one; it only decides when the term is shown as usable.
  - **Knowable at:** the chart bar after the reference bar closes (the `[1]` read). The state is updated on confirmed bars only.
- **Required data:** the reference symbol at the chart timeframe on the user's plan.
- **Pine v6 availability:** feasible. Each reference is one unique `request.security` call; the cap is 40 (64 on Ultimate), with 127 tuple elements across all calls [docs: writing_scripts/limitations.md:202-306]. Budget: v2 uses 6 calls. The reference registry adds at most 3 (4 with the optional I21 probe); the whole intermarket layer adds at most 11-12 (section 5). *Unverified:* whether `ignore_invalid_symbol = true` also returns `na`, rather than an error or a delayed series, for a symbol that exists but is not available on the user's plan.
- **Proxy limitations:** a reference symbol's data can come from a different provider with different hours, delays and revisions. "The chart's data feeds and feeds requested from providers by the script are managed by *independent*, concurrent processes" [docs: other_timeframes_and_data.md:492-494].
- **Useful when:** always, as the safe entry point for any second symbol.
- **Fails when:** a reference symbol exists but its values are stale or ahead in time (delayed chart vs real-time reference). I2's freshness guard handles this; `ignore_invalid_symbol` alone does not.
- **Validation experiment (IM-E5):**
  - H0: with each reference set to (a) a valid symbol, (b) a nonsense string, (c) a symbol with different hours (BTC on an ES chart), (d) blank, every non-intermarket output is identical to the module-off build, and the intermarket term has q = 0 in (b) and is frozen outside common hours in (c).
  - Sample: ES 15m, EURUSD 1H, BTCUSD 1H. Metric: diff of outputs. Pass: 0 differences outside the intermarket term; no runtime error.
- **Existing evidence:** the documented `ignore_invalid_symbol` behaviour; smt_inter's prefix finding for micro contracts.
- **APEX recommendation:** **INCLUDE-CORE** as infrastructure in M10 and M0 (off by default; the indicator never depends on it). Redundancy: none.
- **Sources:** [docs: other_timeframes_and_data.md:48-90, 126-182, 200-205, 473-498, 1247-1376]; [docs: reference/request.md:202-283]; [docs: writing_scripts/limitations.md:202-306]; [study: smt_inter SMT-2].

### I2 · Aligned returns and the freshness guard
- **Classification:** E (time-axis mechanics) / A (return definitions); strong.
- **Definition:** For a chart symbol A and a reference B, the per-bar returns used by every intermarket statistic, computed only where both bars exist, are consecutive, and belong to the same timestamp.
- **Market mechanism:** none; measurement. Requested data "adapt the returned series to the chart's time axis", so "requesting 'BTCUSD' data on the 'SPY' chart … will only show new values when the 'SPY' chart has new data", and gaps are otherwise filled with old values by `gaps_off` [docs: other_timeframes_and_data.md:91-124, 496-498].
- **Mathematical implementation:**
  - **Alignment flag:** bAl_t = not na(rT_t) and rT_t == time[1] (the reference's previous bar is the chart's previous bar) [study: smt_inter SMT-2].
  - **Returns:**
    - prices: r_t = ln(C_t / C_{t−1}), computed only when bAl_t and bAl_{t−1};
    - **yields: Δy_t = y_t − y_{t−1} in basis points.** A log return of a yield is undefined at or below 0 and scales with the yield level, so it is the wrong unit. For a bond future (ZN) use its price log return (its sign is opposite to the yield's).
    - spreads or indices that can be negative: first differences.
  - **Inverse normalisation** (for SMT twin logic only): high′ = −low, low′ = −high when the pair is inverse [study: smt_inter §1.4].
  - **Freshness guard** (needed whenever the chart and the reference can have different delays): fresh = not na(t_ref) and t_ref < time and time − t_ref ≤ 2·tf_ms. On realtime bars, if the reference's bar time is ahead (t_ref ≥ time, e.g. a delayed chart with a real-time reference) the term is excluded [study: x1_internals INT-1].
  - **Session rule:** where the reference does not trade (RTH-only indices overnight, CME halts vs 24/7 crypto), the term is frozen, not interpolated.
  - **Knowable at:** the chart bar after both bars close.
- **Required data:** reference OHLC and bar time.
- **Pine v6 availability:** feasible (part of I1's tuple).
- **Proxy limitations:**
  - **Asynchronous closes.** Two instruments' "1-hour closes" are their last trades in the hour, which may be minutes apart for a thin contract. That biases correlation toward 0 at short sampling intervals and produces artificial lagged correlation (the Epps effect [unverified; atlas 11 also marks it unverified]). R7-T1 shows a possible symptom: micro bitcoin futures (MBT) exceeded the uncorrected iid band against NQ at **both** lag −1 (+0.102) and lag +1 (+0.112), band ±0.085 (n 529). That two-sided pattern is consistent with non-synchronous closes and inconsistent with a one-way lead. With n 529 and no value surviving Holm (I6), plain noise is an equally good explanation. *R10 correction:* the first draft called MBT "often tens of contracts per bar". In the study's MBT 1-hour file the median is 1,857 contracts per hour (10th percentile 417, minimum 48). That is thinner than ES/NQ in notional terms, but not tens.
  - **Delayed feeds.** On TradingView, CME data is free "in 10-minute-delay mode"; in the internals study, ES/NQ/YM were 585 s late and VIX 930 s late relative to real-time internals, and the unaligned data manufactured a t = +14.3 "predictive" coefficient that fell to t = −0.4 after alignment [study: x1_internals §0.2, §2.2].
- **Useful when:** for every intermarket statistic.
- **Fails when:** returns are allowed to span gaps (a weekend return correlates with nothing on the other side), or levels are used instead of returns.
- **Validation experiment:** the alignment unit test in IM-E5, plus a synthetic check: a reference equal to the chart symbol shifted by one bar must show ρ(lag 0) ≈ autocorrelation and ρ(lag −1) = 1 when the shift is undone.
- **Existing evidence:** R7-T1 (returns only on consecutive aligned hours); x1_internals' timestamp artefact.
- **APEX recommendation:** **INCLUDE-CORE** (M10, M0). Redundancy: none.
- **Sources:** [docs: other_timeframes_and_data.md:91-124, 473-498]; [study: smt_inter §1.4, SMT-2]; [study: x1_internals §0.2, §2.2, INT-1]; R7-T1.

### I3 · Rolling correlation of returns
- **Classification:** A; strong (method).
- **Definition:** The correlation of aligned returns over the last W aligned bars, by a stated estimator.
- **Market mechanism:** co-movement from shared factors (equity beta, the dollar, rates, risk appetite) and from arbitrage between related contracts. Correlation describes co-movement; it does not show which instrument moves which, or that one causes the other (spec §12: "Never assume correlation proves causation").
- **Mathematical implementation:**
  - **Pearson:** ρ̂ = Σ(x − x̄)(y − ȳ) / √(Σ(x − x̄)² Σ(y − ȳ)²) over the window; in Pine `ta.correlation(rA, rB, W)`.
    - `ta.correlation` "calculates on the `length` quantity of non-`na` values" [docs: reference/ta.md:491-509]. With many unaligned bars the window therefore reaches further back in time than W bars. Report the window's time span, or use a fixed-time window by counting aligned bars.
  - **Winsorised Pearson** (default): clip each return at its rolling 1st/99th percentile (or at ±4 robust z, z = (r − median)/(1.4826·MAD)) before `ta.correlation`. Cheap and robust to joint jump bars. Compute the clip bounds from past bars only (a trailing window ending at the previous bar) or from the current window, never from the full sample.
    - *R10 check (`r10_r7/r10_winsor_neff.py`):* R7-T1c's "winsor" column clipped at **full-sample** 1%/99% quantiles, which are not knowable in real time and are a different estimator from the Pine rule. R10 compared per-100-bar-window estimators with that window's Spearman ρ on 1-hour returns. Clipping at the window's own 1/99% (which clips the single extreme value per tail per series), at trailing-500-bar 1/99%, or at ±4 robust z (trailing 500) all close about a quarter of the Pearson-Spearman gap. For example, ES-CL mean |ρ̂ − ρ_S| goes from 0.076 to 0.056-0.057, and NQ-CL from 0.084 to 0.063-0.067. None reproduces Spearman. The three Pine variants are equivalent on this evidence, so pick the cheapest.
  - **Spearman** (offline reference): Pearson on ranks inside a ring buffer; O(W log W) per scoring bar in Pine, so use it only on scoring bars or offline [atlas 11 §3.9].
  - **EWMA correlation** (optional, faster response): c_xy ← λc_xy + (1 − λ)x̃ỹ, likewise c_xx and c_yy; ρ_t = c_xy/√(c_xx c_yy), λ = 1 − 2/(W + 1).
  - **Default W = 100 bars** of the chart timeframe (atlas 11's default). Rationale: the iid standard error of z is 1/√97 ≈ 0.10, so even under iid sampling a sign is only defensible when |ρ| ≳ 0.2; longer windows react too slowly to the instability shown in I4. *R10:* market returns are not iid. Under the fat-tail-preserving FHS null, the sampling SD of a 100-bar z is 1.5-2.6× the iid value at 1H (I4). The practical threshold is therefore |ρ| ≳ 0.3-0.5, which is why the I4 gate uses |tanh z̄| ≥ 0.3 over 10 windows rather than one window.
  - **Knowable at:** the chart bar after the last return in the window is confirmed.
- **Required data:** I2's aligned returns.
- **Pine v6 availability:** feasible; `ta.correlation` is built in. Winsorising needs `ta.percentile_linear_interpolation` or a MAD (both built in or O(W)).
- **Proxy limitations:** Pearson on fat-tailed returns is dominated by a few joint jumps (below). Correlation can be high while one series' moves are irrelevant to a trade's outcome.
- **Useful when:** describing whether a reference currently co-moves with the chart (display), and setting the sign for SMT twin logic.
- **Fails when:** a single full-sample value is treated as structural (I4); levels are correlated (below); a joint jump dominates the window.
- **Validation experiment:** part of IM-E1 (atlas 11's S8): does a stability-gated intermarket feature improve out-of-sample log-loss of the direction-at-H model over zero-drift geometry?
- **Existing evidence:**
  - **Returns vs levels [R7-T1]:**

    | Pair | n | Return ρ (Pearson) | Level ρ (same timestamps) |
    |---|---|---|---|
    | ES-NQ | 5,993 | +0.964 | +0.994 |
    | ES-CL | 4,306 | −0.266 | −0.146 |
    | ES-GC | 1,172 | +0.431 | +0.669 |
    | GC-CL | 1,174 | −0.176 | −0.537 |
    | ES-6E | 607 | +0.646 | +0.790 |
    | GC-6E | 441 | +0.502 | +0.083 |
    | ES-MBT | 529 | +0.528 | **−0.218** |
    | NQ-MBT | 529 | +0.528 | +0.102 |

    Level correlations are larger, smaller, or of the **opposite sign**: ES and micro bitcoin futures co-moved hour by hour (+0.53) while their levels drifted apart (−0.22). Level correlation measures shared trends over the window, which is the spurious-regression problem (Granger & Newbold 1974 [unverified; atlas 11 marks it the same]).
  - **Robust estimators [R7-T1c]:** ES-CL Pearson −0.266, Spearman −0.074, winsorised −0.197; without the top 1% of joint bars −0.111. NQ-CL: −0.244 / −0.082 / −0.191 / −0.114. ES-NQ is unaffected (0.964 / 0.938 / 0.955 / 0.943). This replicates atlas 11's 15-minute finding (ES-CL Pearson −0.49 vs Spearman −0.24, driven by joint jump bars on 2026-03-23).
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M10 display and SMT sign; off by default), with winsorised Pearson as the Pine default and returns only. Price-level correlation: **EXCLUDE**. Redundancy: I4 is computed on the same windows; I5's beta uses the same moments.
- **Sources:** [docs: reference/ta.md:491-509]; [atlas: 11 §3.9]; R7-T1, R7-T1c.

### I4 · Correlation stability: Fisher-z intervals, rolling dispersion and the use gate
- **Classification:** A; strong (method and fact).
- **Definition:** A measure of whether the current correlation is a stable relationship or a passing episode, and a gate that decides whether any correlation-based term may be shown or used.
- **Market mechanism:** correlations move with regimes. Past up-trends lowered and down-trends raised instantaneous correlations across 84 futures (Karami, Benichou, Benzaquen & Bouchaud 2019 [study-verified, smt_inter §1.5]); cross-correlations and lead-lag between stocks drifted over decades (Tóth & Kertész 2005 [study-verified]).
- **Mathematical implementation:**
  - **Fisher transform:** z = atanh(ρ̂); under iid bivariate normal returns SE(z) ≈ 1/√(n − 3); CI = tanh(z ± 1.96/√(n − 3)).
    - **This iid CI is far too narrow for market returns** (volatility clustering, fat tails, overlap). In R7-T1 the moving-block bootstrap (24-bar blocks, 1,000 draws) CI of the full-sample ρ was 3.5-7.8× wider on the six pairs with 4,300-6,000 returns (ES-YM iid [0.882, 0.893] vs block [0.836, 0.922]; ES-CL iid [−0.294, −0.238] vs block [−0.367, −0.160]), 2.4-2.5× wider on the GC pairs (about 1,170 returns), and 1.2-1.9× on the five-week 6E and MBT samples, where 24-bar blocks are few and the bootstrap itself is less reliable. The reason is that the sampling variance of ρ̂ depends on fourth moments, which volatility clustering and fat tails inflate; the 1/√(n − 3) formula assumes bivariate normality. Never display the iid interval as "the" uncertainty.
  - **Window dispersion** over K non-overlapping windows of W bars: z_k = atanh(ρ̂_k), z̄ = mean, s_z = sd.
    - Instability ratio IR = s_z·√(W − 3) (1 for a stable correlation under iid sampling) [atlas 11 §3.9].
    - Homogeneity statistic Q = (W − 3)·Σ_k (z_k − z̄)² ~ χ²(K − 1) under a constant correlation and iid sampling.
    - **Null [R7-T1b]:** simulate x_t = σ_A,t·e_1, y_t = σ_B,t·(ρ e_1 + √(1 − ρ²) e_2) with each series' own EWMA volatility (λ = 0.94) and the full-sample ρ; compare s_z with the null distribution of s_z. This keeps volatility clustering, but its **Gaussian** innovations remove the fat-tailed joint jumps that inflate the sampling variance of ρ̂.
    - **Fairer null (R10; use this one):** filtered historical simulation (FHS). Keep the same EWMA volatility paths, but resample the empirical standardised joint residual pairs (x_t/σ_A,t, y_t/σ_B,t) iid with replacement. This keeps volatility clustering and fat-tailed joint innovations; the correlation is constant by construction. A time-shuffled null (the observed pairs, time order permuted) is a simpler check that keeps fat tails but loses clustering. Atlas 11 §3.9's R10 used it.
  - **Use gate** (atlas 11's gate, adopted unchanged so the atlas has one rule): over the last K = 10 windows of W = 100 bars,
    - |tanh(z̄)| ≥ 0.3, and
    - |z̄|/s_z ≥ 2, and
    - sign-flip share ≤ 10%.
    If any fails, the term's quality is 0: it is shown as "unstable" and contributes nothing.
  - **Persistence check:** corr(z_k, z_{k+1}) across consecutive windows says whether "the correlation now" forecasts "the correlation next window". It is reported, not gated.
  - **Knowable at:** the close of the last bar of the latest window.
- **Required data:** I2's aligned returns; at least K·W aligned bars (1,000 by default; fewer → "insufficient history", q = 0).
- **Pine v6 availability:** feasible. A ring buffer of the last K window z-values (`array<float>`), updated every W aligned bars; O(K) per update.
- **Proxy limitations:** the Gaussian-innovation null of R7-T1b understates jump-driven dispersion by roughly half. Against it the pairs look 3.2-4.0× unstable; against fat-tail-preserving nulls they look 1.3-2.7× (evidence below). The FHS null is the one to use (I3's robust estimators also reduce the jump effect).
- **Useful when:** deciding whether a reference relationship is worth showing; preventing a stale "gold is inverse to the dollar" assumption from silently entering a forecast.
- **Fails when:** history is short (new contract, new symbol); the relationship changes faster than K·W bars.
- **Validation experiment (IM-E2):**
  - H1: window correlations are no more dispersed than the volatility-clustered constant-correlation null.
  - Outcome: s_z. Sample: all R7-T1 pairs plus DXY/yields/sector ETFs when data are obtained; 1H and 15m.
  - Baseline: the FHS null (EWMA volatility paths × iid resampled empirical standardised joint residuals; 500 draws). Report the Gaussian and time-shuffled nulls alongside for comparison. Metric: s_z / median null s_z; p = share of null draws ≥ observed.
  - Pass (for "stable"): p > 0.05. Expected: unstable for cross-asset pairs and 1-hour index pairs over a year; possibly stable for same-asset sisters over a few weeks (R10's 15-minute check). The design consequence is the gate, not a feature.
- **Existing evidence [R7-T1, R7-T1b]** (W = 100, 1H returns):

  | Pair | Full ρ | Rolling p10 / p50 / p90 | Windows with sign opposite to full ρ | K | s_z observed | s_z null (median, 95th) | Ratio | Persistence corr(z_k, z_{k+1}) |
  |---|---|---|---|---|---|---|---|---|
  | ES-NQ | +0.964 | 0.883 / 0.949 / 0.981 | 0% | 59 | 0.378 | 0.120, 0.142 | 3.16 | 0.52 |
  | ES-YM | +0.888 | 0.636 / 0.864 / 0.959 | 0% | 59 | 0.475 | 0.127, 0.145 | 3.75 | 0.44 |
  | ES-RTY | +0.853 | 0.559 / 0.824 / 0.933 | 0.3% | 59 | 0.421 | 0.118, 0.135 | 3.58 | 0.47 |
  | NQ-YM | +0.796 | 0.358 / 0.708 / 0.907 | 0% | 59 | 0.453 | 0.115, 0.135 | 3.93 | 0.40 |
  | ES-CL | −0.266 | −0.629 / **+0.066** / +0.352 | **59%** | 43 | 0.400 | 0.105, 0.127 | 3.81 | 0.81 |
  | NQ-CL | −0.244 | −0.634 / +0.050 / +0.327 | 57% | 43 | 0.392 | 0.104, 0.124 | 3.77 | 0.82 |
  | ES-GC | +0.431 | 0.112 / 0.432 / 0.708 | 5% | 11 | 0.352 | 0.108, 0.152 | 3.27 | 0.44 |
  | GC-CL | −0.176 | −0.602 / 0.002 / 0.373 | 50% | 11 | 0.400 | 0.101, 0.143 | 3.98 | 0.84 |

  - Against R7-T1b's Gaussian-innovation null, every pair is 3.2-4.0× more dispersed (p < 0.002 in all 8, 500 draws).
  - **R10 correction:** that null is too narrow. R10 re-ran the same 8 pairs and windows against fat-tail-preserving constant-correlation nulls (500 draws each; `r10_r7/r10_null_check.py`, `out_r10_null_check.txt`):

    | Pair | s_z obs / time-shuffled null median (p) | s_z obs / FHS null median (p) |
    |---|---|---|
    | ES-NQ | 1.26 (< 0.002) | 1.50 (< 0.002) |
    | ES-YM | 1.44 (< 0.002) | 1.83 (< 0.002) |
    | ES-RTY | 1.49 (< 0.002) | 1.77 (< 0.002) |
    | NQ-YM | 1.52 (< 0.002) | 1.75 (< 0.002) |
    | ES-CL | 1.86 (< 0.002) | 2.28 (< 0.002) |
    | NQ-CL | 1.96 (< 0.002) | 2.23 (< 0.002) |
    | ES-GC | 2.34 (< 0.002) | 2.15 (< 0.002) |
    | GC-CL | 2.69 (< 0.002) | 2.54 (< 0.002) |

    - The instability survives: all 8 one-hour pairs over 13 months stay beyond both nulls. Its size is **1.3-2.7×, not 3.2-4.0×**; about half of the reported excess was fat tails.
    - The index sister pairs are the least unstable (1.3-1.8×) and the index-vs-commodity pairs the most (1.9-2.7×). ES-NQ is significant at 1H here, while atlas 11's R10 found it borderline on 15-minute data (1.18×).
    - On the short same-source 15-minute samples of R7-T1d, the sister pairs are mostly **inside** the fat-tail nulls: GC-SI (FHS ratio 1.19, p 0.13), 6E-6B (1.19, p 0.16) and GC-6E (1.17, p 0.22). ES-NQ (1.11, p 0.22) and MBT-MET (1.39, p 0.052) are borderline; ES-GC (1.75, p < 0.002) is beyond (`out_r10_null_15m.txt`).
  - **ES-CL is the cautionary case:** the full-sample correlation is −0.27, but the median 100-hour window is +0.07 and 59% of windows have the opposite sign. A few episodes (and a few joint jump bars, I3) make the full-sample number. Yet the correlation regime is persistent from one window to the next (0.81), which supports showing the *current* window with its stability, never a fixed sign.
  - Atlas 11 found the same on 15-minute data (IR 2.8-5.3; ES-CL sign-flip share 0.40; CL-GC 0.49).
- **APEX recommendation:** **INCLUDE-CORE** as the gate that every correlation-based term must pass (M10, M6); the displayed stability is **INCLUDE-OPTIONAL**. Redundancy: shares windows with I3.
- **Sources:** [atlas: 11 §3.9]; [study: smt_inter §1.5]; R7-T1, R7-T1b; Fisher (1921) [unverified; standard method].

### I5 · Beta and residual relative strength
- **Classification:** A (method; strong) / C (as a directional signal; weak null).
- **Definition:** β = Cov(r_A, r_B)/Var(r_B) over the window; the residual ε_t = r_A,t − β·r_B,t; relative strength RS = Σ ε over the last n bars, standardised by its rolling SD.
- **Market mechanism:** if A has moved less than its beta-implied share of B's move, practitioners expect A to "catch up" (laggard) or to fail (weakness). Pairs convergence at daily-to-monthly horizons in equities is documented (Gatev, Goetzmann & Rouwenhorst 2006 [study-verified]; Do & Faff 2010: profitability declining [study-verified]); the literature does not say which leg moves.
- **Mathematical implementation:** rolling β from the I3 moments (or `ta.correlation` × stdev ratio); RS_n = Σ_{i=0}^{n−1} ε_{t−i}; z_RS = RS_n / (σ_ε √n). Defaults n = 12, W = 100. For inverse pairs β < 0 is natural. The √n scaling assumes serially uncorrelated residuals. Asynchronous closes (I2) induce residual autocorrelation, so z_RS is a display scale, not a test statistic. **Knowable at:** chart bar close after the window.
- **Required data:** I2's aligned returns.
- **Pine v6 availability:** feasible; O(1) with `ta.*` built-ins.
- **Proxy limitations:** β is as unstable as ρ (I4); a residual partly reflects asynchronous closes (I2).
- **Useful when:** display ("NQ leading ES by 0.4σ this session") and as a gated ledger candidate.
- **Fails when:** used as a vote. In smt_inter's own-path-controlled panel, B's continuous pair residual (its 12-bar move minus the chart's, signed toward the pool, in ATR units) added **+0.014 [−0.004, +0.031] logit** to pool-hit odds, not significant [study: smt_inter §1.11, §2.3]. The practitioner rule "long the strongest, short the weakest" has no quantitative support [study: smt_inter §1.11]. In the internals study, an "NQ leadership" proxy (NQ minus ES 30-minute return) had no effect [study: x1_internals §1.9].
- **Validation experiment:** inside IM-E1 (as one gated candidate feature).
- **Existing evidence:** above.
- **APEX recommendation:** **RESEARCH-ONLY** (M10 display optional; M3 candidate only through the gated shadow model). Redundancy: the residual and I8's sister state both measure "the reference moved, the chart did not"; I8 is the event form, I5 the continuous form. Do not use both in M4.
- **Sources:** [study: smt_inter §1.11-1.12, §2.3]; [study: x1_internals §1.9].

### I6 · Lead-lag
- **Classification:** A at tick scale (strong but not tradable); C at bar scale (moderate null).
- **Definition:** The cross-correlation ρ(L) = corr(r_A,t, r_B,t+L) at small lags L; L > 0 means A leads B.
- **Market mechanism:** price discovery concentrates in the most liquid venue, which leads related instruments by milliseconds to seconds; index futures once led the cash index by 20-45 minutes (1984-85) and by about 5 minutes by 1990 [study: x1_internals L3, Kawaller, Koch & Koch 1987; Stoll & Whaley 1990].
- **Mathematical implementation:** ρ(L) for L ∈ {−2, −1, +1, +2} on I2's returns; significance band ±1.96/√n; Holm correction across lags × pairs. In Pine, with k ≥ 1, only history references are used:
  - `ta.correlation(rA[k], rB, W)` estimates ρ(+k), "A leads B by k";
  - `ta.correlation(rA, rB[k], W)` estimates ρ(−k), "B leads A by k".
  - *R10 correction:* the first draft gave only the second form, under the heading "for L ≥ 1". Under this document's definition, that form computes the **negative** lags.
  - **Knowable at:** the close of the current bar; both forms pair the current return with an older return of the other series.
- **Required data:** I2's aligned returns.
- **Pine v6 availability:** feasible (diagnostic only).
- **Proxy limitations:** asynchronous closes create symmetric spurious lagged correlation (I2); one-hour bars hide second-scale leads entirely.
- **Useful when:** as a diagnostic that a reference is *not* a usable lead at the chart's timeframe.
- **Fails when:** a significant single lag is read as a tradable lead without multiple-testing correction, or when both lags ±1 are significant (non-synchronous trading, not leadership).
- **Validation experiment (IM-E3):** H1: |ρ(±1)| exceeds the Holm-corrected band for at least one liquid pair at 5m/15m/1H. Sample: CME index futures, GC, CL, 6E; DXY and yields if data are obtained. Metric: ρ(L); test: Holm over pairs × lags. Pass: report only; any surviving pair becomes a gated ledger candidate, never a direct input.
- **Existing evidence:**
  - **[R7-T1]** 12 pairs × 4 lags = 48 tests on 1H returns. No liquid index pair exceeds its ±1.96/√n band (ES-NQ: −0.003 to +0.023, band ±0.025). **8 of 48** values exceed the uncorrected iid band, against 2.4 expected by chance: ES-GC at L−2, L+1, L+2 (−0.064, +0.066, −0.067; band ±0.057; alternating signs), GC-CL at L−1 (−0.058; ±0.057), GC-6E at L−1 (+0.099; ±0.093), ES-MBT at L−1 (+0.103) and NQ-MBT at **both** L−1 and L+1 (+0.102, +0.112; band ±0.085). Two-sided significance at ±1 is the signature of stale prices in a thin contract (MBT), not of leadership. The largest single value, NQ-MBT L+1, has z = 2.58 (raw p ≈ 0.010), so **none survives Holm across 48 tests** (threshold p < 0.00104), and the iid band is itself too narrow for clustered returns (I4). The GC 1H series here was resampled from 15-minute bars of a different file, so a timestamp-convention mismatch could add spurious lag structure; T1d removes that doubt.
  - **[R7-T1d]** Same-source 15-minute pairs (one timestamp convention), 6 pairs × 4 lags = 24 tests (L > 0: the first symbol leads): ES-NQ −0.031 to +0.011 (L−1 −0.031 just beyond the ±0.026 band), GC-SI +0.007 to +0.042 (L−1 +0.042, band ±0.029), 6E-6B +0.055 at L+1 (band ±0.039), MBT-MET +0.048 at L+2 (±0.042), ES-GC +0.048 at L+2 (±0.029), GC-6E all inside ±0.049. Five raw exceedances vs 1.2 expected; the smallest Holm-adjusted p is 0.028 (ES-GC at L+2: ES leading GC by 30 minutes, ρ = 0.048), computed under the too-narrow iid band. A lagged correlation of 0.05 explains 0.25% of the follower's 15-minute variance, before costs, and it was found in a 12-week sample. It is a diagnostic curiosity, not a usable lead.
  - Tick-level asymmetric lead-lag exists (liquid futures lead stocks); predicting the lagger's next mid-quote move is right 60.3-63.6% vs 56.7-59% from its own autocorrelation, but all profit is lost to the spread (−2.73 to −3.44 bp per trade), and accuracy decays with the time scale (Huth & Abergel 2014 [study-verified]). One-minute FX lead-lag is mostly absent (Basnarkov et al. 2019 [study-verified]).
  - Internals lag futures: market-wide order-imbalance predictability lasted ≤ 30 minutes in 1996, ≤ 10 in 1999 and ≤ 5 in 2002 (Chordia, Roll & Subrahmanyam 2005 [study-verified, x1_internals L2]).
- **APEX recommendation:** **RESEARCH-ONLY** (diagnostic in MV; optional panel line "no lead at this timeframe"). Redundancy: none.
- **Sources:** R7-T1, R7-T1d; [study: smt_inter §1.11]; [study: x1_internals §0.1, L2-L5].

### I7 · SMT divergence as a reversal signal
- **Classification:** D (practitioner theory); C as a reversal signal, moderate evidence against.
- **Definition:** Bearish SMT: the chart trades through its prior swing high while a positively correlated reference fails to trade through its **time-matched** swing high (bullish: the mirror at lows; inverse pairs after sign normalisation) [study: smt_inter §1.1].
- **Market mechanism (as claimed):** the sweep was a stop run, so expect reversal toward the opposite liquidity. ICT also applies it at retracement lows inside a trend, where "reversal of the sweep leg" means HTF continuation [study: smt_inter §1.1].
- **Mathematical implementation:** swing on A at bar T (strict pivot, usable from T + L); twin on B: R_B = max(high_B[T − w … T + w]), w ≤ 2; B must be intact at A's confirmation; A sweeps with a strict trade-through; divergence if B has not exceeded R_B by the decision bar. With the `[1]` reference read, B's state is known one bar late, so the classification of a chart sweep as "SMT" or "joint" is deferred one confirmed bar (non-repainting) [study: smt_inter §1.1, SMT-2]. **Knowable at:** one confirmed bar after the chart's sweep.
- **Required data:** reference OHLC at the chart TF (I1, I2); pivot logic (atlas 04).
- **Pine v6 availability:** feasible (one request; O(1) twin computation for chart swings) [study: smt_inter SMT-2].
- **Proxy limitations:** "failure to confirm" says nothing about who traded or why (spec §4.6).
- **Useful when:** as a labelled event and a per-chart ledger cell, so users can see whether the reversal reading holds on their pair.
- **Fails when:** used as a reversal vote, or computed at the swing bar instead of the confirmation bar. A public study's divergence win rates fell from 55-62% to 49.4-50.8% once events were moved to the confirmation bar: "every earlier divergence result was an artifact of the look-ahead" [study: smt_inter §1.1].
- **Validation experiment:** the SMT-3 ledger race per chart (SMT-reversal vs joint-reversal 1-ATR race) with z ≥ 2.5, n ≥ 100 per arm and the same sign in both halves before any "reversal (ledger-gated)" mode may act [study: smt_inter SMT-5].
- **Existing evidence:**
  - 1-ATR race reversal: SMT 50.5% vs joint 50.8%, n 16,258 / 16,187, difference CI [−2.2, +1.5] pp; with Pine's 1-bar delay 49.7% vs 50.7%, CI [−2.8, +0.7] (CME 1h Mar 2025-Apr 2026 plus 5m/15m Jan-Apr 2026, 14 pair orientations) [study: smt_inter §2.2].
  - The small "opposite pool first" tilt (+1.2 to +5.3 pp) is geometric: with overshoot and raid class controlled the coefficient falls from +0.140 to +0.016 [−0.064, +0.096] logit [study: smt_inter §0.1, §2.2].
  - Public studies: ES/NQ win rates 49.5-51.8% at 5-60 bars; "fading the leader's take won 47-51% of 1σ races in every pair and session (88 tests, none beyond chance)"; an ES/NQ SMT + FVG system at −0.10 to −0.17 R [study: smt_inter §2.1].
  - At PDH/PDL: 2-ATR reversal SMT 41.6% vs joint 59.2% (g = 0), i.e. if anything SMT sweeps reverse less [study: smt_inter §1.10].
  - Breadth divergence at a new high/low (the internals analogue) continued **more**, not less (−5.3 pp [−12.2, +2.4] confirm-minus-diverge) [study: x1_internals §0.3].
  - PSP 50.4% vs 49.8% (n 6,039 / 41,481); hidden SMT, FVG SMT, triad increment: no evidence [study: smt_inter §1.6-1.9].
- **APEX recommendation:** as a reversal input: **EXCLUDE** (it never touches D, the raid classification or the side choice). As a labelled event plus ledger cell: **INCLUDE-OPTIONAL** (off by default). Redundancy: shares I8's twin machinery; breadth divergence (I14) is the same claim with a different reference.
- **Sources:** [study: smt_inter §0-2, SMT-2/3/5/6]; [study: x1_internals §0.3, §2.6].

### I8 · Persistent "sister-swept" state (laggard pool)
- **Classification:** C / A; weak.
- **Definition:** For a liquidity pool on the chart with a time-matched twin on the reference: the reference has traded through its twin 2-31 bars ago while the chart's pool is still intact.
- **Market mechanism:** consistent with convergence between closely related instruments (pairs convergence at longer horizons); no causal claim.
- **Mathematical implementation:**
  - Pool fields twin, sis ∈ {0 untracked, 1 twin intact, 2 sister swept first, 3 chart swept and sister failed}, sisBar [study: smt_inter SMT-2].
  - Age a = bar_index − sisBar. Weight f(a) = 1 for 2 ≤ a ≤ 31, linear decay to 0 at 47, 0 otherwise (the measured plateau, not an 8-bar half-life) [study: smt_inter SMT-4].
  - PoT shift: logit p′ = logit p + β·f(a), β learned per chart with prior +0.08 and prior weight 50 records, calibrated against the engine's **own** PoT model (not a driftless base, so other credits do not leak into β), clamped to [−0.2, +0.3] [study: smt_inter SMT-3].
  - Score: mult × clamp(1 + 0.5·β·f(a), 0.95, 1.10), i.e. about ×1.04 at the prior: a tie-breaker only.
  - **Knowable at:** one bar after the reference's sweep bar (the `[1]` read).
- **Required data:** I1/I2 reference feed; pool registry (atlas 07).
- **Pine v6 availability:** feasible; one request; O(pool size) per confirmed bar [study: smt_inter SMT-2 cost].
- **Proxy limitations:** the fresh effect (ages 0-1) that looked large is the chart's own wick proximity and range burst, which the engine can see without a second symbol [study: smt_inter §0.2].
- **Useful when:** index futures and metals pairs; the measured lift was largest for metals (1.085-1.106) and smallest for indices (1.026) [study: smt_inter §2.3].
- **Fails when:** pairs decouple (the I4 gate closes the term); different trading hours freeze the state; it is put into D or the side choice (it is target-specific).
- **Validation experiment (IM-E4):** the SMT-3 ledger: per chart, booked sister-state records vs the engine's own PoT; pass to keep β > 0 on that chart: z ≥ 2 after ≥ 200 records with the same sign in both halves; otherwise β shrinks toward 0 automatically.
- **Existing evidence:** persistent state Δlogit **+0.078 [+0.023, +0.133]** (L3 H12, n 52,355 pool-bars) and **+0.085 [+0.007, +0.163]** (L5 H30); lift 1.035-1.042 (about +1.5 to +1.9 pp); placebo (reference shifted 500 bars) +0.014 [−0.066, +0.095]; positive in all four asset classes; fades after about 32 bars. Daily S&P/Nasdaq 1999-2018 is mixed (L5 +0.30 [+0.15, +0.44]; L3 +0.02 n.s.) [study: smt_inter §0.3, §2.3]. Grade: weak (small effect, CI lower bounds near 0, one dataset).
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M4 PoT shift, off by default; ledger-calibrated). Build own-path range-burst conditioning first (SMT-1, atlas 09/12), which is larger and needs no second symbol. Redundancy: I5 residual (continuous form) and SMT-1 (own-path burst explains the fresh effect).
- **Sources:** [study: smt_inter §0.2-0.4, §1.3, §2.3-2.4, SMT-1/2/3/4].

### I9 · US Dollar Index and FX
- **Classification:** E (index definition; strong); D/C for dollar-based predictions (none tested here).
- **Definition:** The ICE US Dollar Index is a geometric weighted average of six currencies against the dollar: USDX = 50.14348112 × EURUSD^−0.576 × USDJPY^0.136 × GBPUSD^−0.119 × USDCAD^0.091 × USDSEK^0.042 × USDCHF^0.036 (weights: EUR 57.6%, JPY 13.6%, GBP 11.9%, CAD 9.1%, SEK 4.2%, CHF 3.6%) [study: smt_inter §1.4, from the ICE methodology].
- **Market mechanism:** dollar moves enter dollar-priced commodities, US multinational earnings and FX pairs; the size and sign of those links change over time (APEX ∞ §15: "gold and the dollar may exhibit an inverse relationship over some periods but that relationship can weaken or change").
- **Mathematical implementation:** reference returns r_DXY from I2; I3/I4 statistics against the chart; optional "dollar context" display: the sign of the 1-day DXY change with its correlation stability. For FX charts, a synthetic DXY can be built from the six pairs (six requests) but is rarely worth the budget. **Knowable at:** as I1.
- **Required data:** a DXY series. Candidate tickers [unverified on a live chart]: `TVC:DXY` (index), `ICEUS:DX1!` (futures). Index and spot FX keep different hours from CME products.
- **Pine v6 availability:** feasible (one request).
- **Proxy limitations:**
  - EURUSD vs DXY largely compares EURUSD with itself (57.6% weight); GBPUSD or USDCHF carry more independent information for an EURUSD chart [study: smt_inter §1.4].
  - Vendor correlation figures (EURUSD-DXY ≈ −0.97) are unverified vendor numbers; a quoted −0.93 was against the Broad Trade-Weighted Dollar, not DXY [study: smt_inter §1.4].
  - DXY and spot FX trading hours differ; unaligned bars must freeze the state.
- **Useful when:** display for gold, FX and US equity charts. For an FX chart a sister pair is cleaner than DXY: **[R7-T1d]** 6E-6B (euro and pound futures) 15-minute returns correlated 0.881 (Spearman 0.850; n 2,530, five weeks; 100-bar windows p10-p90 0.82-0.91, no sign flips). Its window dispersion (IR 1.97) is inside fat-tail-preserving constant-correlation nulls (FHS p 0.16; time-shuffled p 0.71) [R10].
- **Fails when:** a fixed sign is assumed. R7-T1 has no DXY data; its closest proxy, 6E (euro futures; a rising 6E means a weaker dollar), correlated **+0.50 with GC** (n 441, 2026-03-08 → 04-15; 4 windows, too few for a stability verdict) and +0.65 with ES (n 607). These are five-week numbers and say nothing about other periods.
- **Validation experiment:** inside IM-E1 (a gated candidate) and IM-E2 (stability), once a DXY series is available.
- **Existing evidence:** composition (strong); predictive value: none tested in the studies.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M10 display; off by default; I4-gated). Redundancy: on FX charts the DXY term mostly repeats the chart (EUR weight).
- **Sources:** [study: smt_inter §1.4]; R7-T1, R7-T1d (6E-6B); APEX ∞ spec §15.

### I10 · Treasury yields and bond futures
- **Classification:** E (price-yield inverse relation; strong); none tested as a predictor.
- **Definition:** The 10-year Treasury yield y (in %), or the 10-year note future (ZN) whose price moves opposite to yield.
- **Market mechanism:** discount rates, growth and inflation expectations reach equity valuations and the dollar; the stock-bond correlation is known to change sign across decades [unverified in this session; not tested by the studies], so APEX treats the sign as unknown and estimates it (I3/I4).
- **Mathematical implementation:** use Δy in basis points (yields) or ln(P_t/P_{t−1}) (bond futures) as the return (I2); never log returns of a yield. Report the sign with stability. **Knowable at:** as I1.
- **Required data:** candidate tickers [unverified on a live chart]: `TVC:US10Y`, `TVC:US02Y` (yields), `CBOT:ZN1!` (10-year note futures). `TVC:US10Y` is named in the official manual as "the TVC:US10Y bond yield dataset", whose `syminfo.currency` is "NONE" [docs: concepts/chart_information.md:250; concepts/strings.md:1313]. That confirms the ticker exists, not its hours or delay. Cash yields are often derived from dealer quotes with different hours and possible delays.
- **Pine v6 availability:** feasible (one request each).
- **Proxy limitations:** yield series on TradingView may be computed or delayed [unverified]; cash Treasury hours differ from CME equity futures.
- **Useful when:** display of rates context for index futures and gold.
- **Fails when:** a fixed relationship is hard-coded (APEX ∞ §15: "Do not hardcode economic relationships as permanent truths").
- **Validation experiment:** IM-E1 and IM-E2 once data are obtained (no local yield data in this session).
- **Existing evidence:** none in the studies or R7-T1.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M10 display; I4-gated). Redundancy: ZN and US10Y are the same information; use one.
- **Sources:** APEX ∞ spec §15; I2 method.

### I11 · Gold and silver
- **Classification:** D (relationships); C for metals SMT as reversal; weak positive for the metals sister state.
- **Definition:** Gold (GC, XAUUSD) and silver (SI, XAGUSD) as a sister pair; optionally the gold/silver ratio.
- **Market mechanism:** shared drivers (dollar, real rates, risk demand); silver also has industrial demand, so the pair decouples at times.
- **Mathematical implementation:** I3/I4 on returns; I8 twins for SMT state; ratio R = GC/SI with returns ln R_t − ln R_{t−1} if displayed. **Knowable at:** as I1.
- **Required data:** candidate tickers [unverified on a live chart]: `COMEX:GC1!`, `COMEX:SI1!`, `OANDA:XAUUSD`, `OANDA:XAGUSD`. CFD/spot and futures differ in hours and in roll handling.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** continuous-futures roll gaps differ between GC and SI months; `ticker.inherit` carries the chart's back-adjustment setting to the reference [docs: other_timeframes_and_data.md:1253-1258].
- **Useful when:** XAU and XAG charts (the user's earlier XAUUSD project); metals had the largest persistent sister lift (1.085-1.106) [study: smt_inter §2.3].
- **Fails when:** the pair decouples (A measured GC-SI ρ 0.78-0.80 at 5m/15m; the 1h figure 0.22 came from a broken file) [study: smt_inter §1.5]. **[R7-T1d]** GC-SI 15-minute returns, 2026-01-20 → 04-15 (n 4,589): Pearson 0.798, Spearman 0.752, block-bootstrap CI [0.773, 0.824]; 100-bar windows p10 / p50 / p90 = 0.69 / 0.79 / 0.86, no sign flips, IR 1.79. *R10 correction:* the draft judged IR 1.79 against the iid value of 1, but fat-tailed returns alone push IR above 1. Against fat-tail-preserving constant-correlation nulls on the same data, GC-SI is inside both: FHS median IR 1.50, p 0.13; time-shuffled median 1.97, p 0.86. This 12-week sample shows no measurable instability.
- **Validation experiment:** IM-E4 (sister-state ledger) on XAUUSD/XAGUSD and GC/SI at 5m-1H.
- **Existing evidence:** above; MQL5 blog snippet on XAU/XAG and BTC/ETH SMT: "9 out of 108 is not far from 5", i.e. at the false-positive rate (weak; page unreachable) [study: smt_inter §2.1].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M10, M4 via I8; off by default). Redundancy: the gold/silver ratio is a function of the same two series.
- **Sources:** [study: smt_inter §1.5, §2.1, §2.3]; R7-T1 (GC rows); R7-T1d (GC-SI).

### I12 · Crude oil
- **Classification:** D; none tested as a predictor.
- **Definition:** WTI crude (CL) as a reference for energy-sensitive charts or as a macro context line.
- **Market mechanism:** energy prices affect inflation expectations and sector earnings; the equity-oil link is episodic.
- **Mathematical implementation:** I3/I4 on returns; robust estimator mandatory (jumps). **Knowable at:** as I1.
- **Required data:** candidate tickers [unverified on a live chart]: `NYMEX:CL1!` (used as an example symbol in the official manual [docs: concepts/strings.md:1313]), `TVC:USOIL`.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** inventory-report jumps (EIA Wednesday 10:30 ET [study: asset_specific ASSET-5]) dominate correlation windows.
- **Useful when:** display for CL charts (sister: none clean) and as context for index futures in energy-shock periods.
- **Fails when:** the full-sample sign is trusted. R7-T1: ES-CL full ρ −0.266 but rolling median +0.066 and 59% of 100-hour windows of the opposite sign; Spearman −0.074 [R7-T1, T1c].
- **Validation experiment:** IM-E2 (stability).
- **Existing evidence:** R7-T1; atlas 11 (ES-CL Pearson −0.49 vs Spearman −0.24 on 15m).
- **APEX recommendation:** **RESEARCH-ONLY** as a reference for non-energy charts (its correlation is too unstable to show by default); **INCLUDE-OPTIONAL** as a user-chosen reference. Redundancy: none.
- **Sources:** R7-T1, T1b, T1c; [atlas: 11 §3.9]; [study: asset_specific ASSET-5].

### I13 · Equity indices and sector ETFs
- **Classification:** D (relationships; risk appetite); C for "leadership" signals.
- **Definition:** Index futures (ES, NQ, YM, RTY) as sisters for each other; broad and sector ETFs as market and sector references for single stocks.
- **Market mechanism:** a common equity factor (ES-NQ hourly ρ 0.96); sector rotation is real but its intraday predictive value is untested here. NQ is concentrated: the Magnificent Seven were about 35% of the capped Nasdaq-100 on 2026-06-30 [study-verified, x1_internals §1.9].
- **Mathematical implementation:** I3/I4/I5; I8 for SMT state between index futures. For a stock: β to its sector ETF and to SPY. **Knowable at:** as I1.
- **Required data:** candidate tickers [unverified on a live chart]: `CME_MINI:ES1!`, `CME_MINI:NQ1!`, `CBOT_MINI:YM1!`, `CME_MINI:RTY1!` (micros may use different prefixes [study: smt_inter SMT-2]); `AMEX:SPY` and `SP:SPX` (both named in the official manual [docs: concepts/strings.md:1313; concepts/chart_information.md:270]), `NASDAQ:QQQ`; sector SPDR ETFs (`XLK`, `XLF`, `XLE`, `XLU`, …) with an exchange prefix to be checked. Prefer building the ticker from the chart's own prefix (I1).
- **Pine v6 availability:** feasible; "generals" tracking needs one request per stock (seven for the megacaps) [study: x1_internals §1.9].
- **Proxy limitations:** ETFs trade RTH plus extended hours; index futures nearly 23 hours. Equity correlations rise through the trading day; the open is idiosyncratic (Allez & Bouchaud 2010 [study-verified, x1_internals L18]).
- **Useful when:** sister-index SMT state (I8) and market context for stocks.
- **Fails when:** "leadership" is read as a lead (I6: no 1H lead between index futures; NQ-minus-ES leadership proxy null [study: x1_internals §1.9]).
- **Validation experiment:** IM-E4 for index sisters; IM-E1 for a stock's sector residual (gated).
- **Existing evidence:** R7-T1 index rows (ρ 0.80-0.96; window dispersion 1.3-1.8× fat-tail-preserving nulls, p < 0.002 [R10]; NQ-YM p10 0.36); R7-T1d ES-NQ 15-minute 0.961 (n 5,533; IR 2.97, borderline against the nulls: shuffled 1.27×, p < 0.002; FHS 1.11×, p 0.22 [R10]); smt_inter's index sister lift 1.026.
- **APEX recommendation:** index sisters: **INCLUDE-OPTIONAL** (I8 infrastructure); sector ETFs and generals: **RESEARCH-ONLY**. Redundancy: ES, SPY and the S&P cash index are one factor; pick one.
- **Sources:** R7-T1; [study: smt_inter §2.3, SMT-2]; [study: x1_internals §1.9, L18].

### I14 · Market breadth and internals (TICK, ADD, VOLD, TRIN, % above VWAP)
- **Classification:** E (definitions; contemporaneous description is strong); C as predictors (none at DOL horizons).
- **Definition** [study: x1_internals §1.1-1.6]:
  - **TICK:** issues whose last trade was an uptick minus downticks (NYSE, Nasdaq, Dow).
  - **ADD:** advancing minus declining issues (cumulative through the day).
  - **VOLD:** up volume minus down volume; ratio UVOL/DVOL.
  - **TRIN (Arms):** (ADV/DEC)/(UVOL/DVOL).
  - **% above VWAP:** share of stocks above their own session VWAP.
- **Availability on TradingView** (from TradingView's USI symbol list as mirrored by the study; **verify on a live chart**) [study: x1_internals §1.1-1.7]:

  | Measure | NYSE | Nasdaq | Dow | All US |
  |---|---|---|---|---|
  | TICK | `USI:TICK`, `USI:TICK.NY` | `USI:TICKQ`, `USI:TICK.NQ` | `USI:TICKI`, `USI:TICK.DJ` | `USI:TICK.US` |
  | ADD | `USI:ADD`, `USI:ADVDEC.NY` | `USI:ADDQ`, `USI:ADVDEC.NQ` | `USI:ADVDEC.DJ` | `USI:ADVDEC.US` |
  | VOLD | `USI:VOLD`, `USI:ADVDECV.NY` | `USI:VOLDQ`, `USI:ADVDECV.NQ` | — | `USI:ADVDECV.US` |
  | TRIN | `USI:TRIN.NY` | `USI:TRIN.NQ` | `USI:TRIN.DJ` | `USI:TRIN.US` |
  | % above VWAP | `USI:PCTABOVEVWAP.NY` | `.NQ` | `.DJ` | `.US` |

  There is no exact S&P-500-only advance/decline in the list. Put/call ratios (`USI:PCC`, `USI:PCCE`, `USI:PCCI`, `USI:PCSPX`) should be treated as daily [study: x1_internals §1.7]. USI data exist 09:30-16:00 ET only.
- **Market mechanism:** internals describe concurrent trading across the listing universe: uptick-minus-downtick counts, advancing-minus-declining issues and up-minus-down volume. They are counts of trade prints, not observed order flow (spec §7). 5-minute correlation with ΔES: ΔADD +0.52, ΔVOLD +0.46, TICK mean +0.41; ΔlogTRIN −0.19 [study: x1_internals §2.2]. Index futures lead the cash market, so stock-based internals mostly lag ES.
- **Mathematical implementation** (INT-1): applicability auto-on only for US index futures, US stocks/ETFs/indices on intraday charts ≤ 1H (`syminfo.type`, `syminfo.root`, `syminfo.country`); universe by symbol (Nasdaq for NQ/QQQ, Dow for YM/DIA, NYSE otherwise); three requests (TICK, breadth, TRIN) with `[1]` + `lookahead_on` and `ignore_invalid_symbol = true`; the freshness guard of I2 plus `inRTH`; a 30-minute TICK mean classified as balanced (|mean| ≤ 65), mild, or one-sided (≥ 145), defaults being NYSE terciles from the study's sample [study: x1_internals INT-1]. **Knowable at:** the chart bar after the internals bar closes; never on the 09:30 bar (the `[1]` value is yesterday's last bar).
- **Required data:** USI feeds (RTH only).
- **Pine v6 availability:** partial (US equity-index charts only; +3 requests).
- **Proxy limitations:** vendor TICK definitions differ (a few hundred points between feeds; Barchart uses a 10,000 baseline) [study: x1_internals §1.1]; fixed thresholds are not portable between NYSE, Nasdaq and Dow TICK.
- **Useful when:** optional display ("tape one-sided / balanced"), and the C2 ledger cell: a balanced TICK tape had **+6.2 pp [+1.1, +12.5]** more "both nearest pools raided within 60 minutes" than geometry, clock and volatility predicted (base 9%). It is the only internals effect that survived controls, at one-of-many-tests strength [study: x1_internals §0.3]. *R10 caveat from the same table:* the pattern is not monotone. The mid tercile is −3.2 pp [−5.6, −0.9] and the strong tercile −3.4 [−6.5, +0.2], and as a continuous feature the leave-one-out log-loss gain is +2.3% [−3.2, +6.7], not significant [study: x1_internals §2.7]. Grade: weak.
- **Fails when:** used as a direction or target input; used on a delayed chart without the freshness guard (the fake t = +14.3 edge); used outside RTH or outside US equities.
- **Validation experiment:** the INT-2 ledger cells per chart (C1 and C2 by breadth class) with a 2σ criterion before any adjustment (INT-3) is enabled.
- **Existing evidence** [study: x1_internals §0, §2.3-2.8], 35-37 sessions (Jul-Aug and Oct-Nov 2026; 1,571 race events, 511 sweeps, 10.6k minute observations), after correct time alignment:
  - none of TICK, ADD, VOLD, TRIN, S&P 500 breadth, NQ-vs-ES leadership or ΔVIX predicts which nearest pool is taken first beyond driftless geometry and price momentum (race residual correlations: ΔADD −0.011 [−0.111, +0.089]; TICK 30-minute mean +0.050 [−0.074, +0.160]; TRIN −0.099 [−0.221, +0.031]); leave-one-day-out log-loss gets worse (−0.1% to −1.0%) when any internals feature is added;
  - TICK extreme at a level: no effect on continuation vs failure (−3.2 pp [−13.7, +7.8], n 103 vs 408);
  - day type from ADD/VOLD by 10:00-10:30: unrelated to the trend-day score (Spearman −0.12 … +0.13, n 33);
  - literature: imbalance predictability ≤ 5 minutes by 2002 (Chordia, Roll & Subrahmanyam 2005); sentiment measures (A/D, put/call, Arms) do not predict near-term returns (Brown & Cliff 2004); put/call and A/D are caused by past returns (Wang, Keswani & Taylor 2006) [all study-verified].
  - Limits: one calm-to-moderate regime (VIX 14.8-28.0), no 80%/90% volume days; effects of ±5 pp cannot be excluded.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M10 feed with guards, ledger cells; display row off by default; US index charts only). Never in D, the draw pillar, scoring or selection. Redundancy: ADD, VOLD and % above VWAP are one breadth level family (pick one, INT-1's "Breadth Source"); TICK and TRIN are separate tape measures.
- **Sources:** [study: x1_internals §0-2, §4 INT-1/2/3/6, §5].

### I15 · Volatility indices as variance inputs
- **Classification:** A; moderate.
- **Definition:** VIX (30-day implied volatility of SPX options), VIX1D, VIX9D, VIX3M; their levels and ratios (term structure).
- **Market mechanism:** option prices embed expected variance plus a variance risk premium; implied volatility forecasts realised variance. A third-party estimate of dealer gamma (SqueezeMetrics GEX, not observable in Pine) was associated with next-day range in ATR units, and Pine proxies (VIX/VIX3M plus VIX-implied σ) recovered about 75% of that gain [study: x1_positioning §0.1]. Dealer positioning itself is not observed.
- **Mathematical implementation:** owned by atlas 09 and the forecasting docs (x1_implied_vol X1-1/X1-2): a geometric blend σ² = L^(1−w)·(κ·IV²)^w with w = 0.25-0.5, VRP scale κ ≈ 0.70 for VIX and 0.83 for VIX1D, keyed by VIX/VIX3M; latch the fresh RTH close from an hourly `[close[1], time_close[1]]` request [study: x1_implied_vol §0]. **Knowable at:** after the latched close.
- **Required data:** `CBOE:VIX` and siblings (Cboe indices are commonly 15-minute delayed on TradingView; the study measured VIX 930 s behind real-time internals [study: x1_internals §2.2]).
- **Pine v6 availability:** feasible (1-3 requests).
- **Proxy limitations:** US index options only; mapping to other assets needs a beta; daily staleness on RTH indices (the "day-before-yesterday's close" trap) [study: x1_implied_vol §0.3].
- **Useful when:** variance scaling for US index charts; event-day variance.
- **Fails when:** used as a direction input (ΔVIX had zero predictive correlation, 0.000, and forward |t| < 1 [study: x1_internals §2.8]); used raw (it overstates touch probability: predicted 0.37 vs 0.25 observed for 1-day touches with VIX) [study: x1_implied_vol §0.4].
- **Validation experiment:** owned by x1_implied_vol / atlas 09 (log-loss of H-bar touch with the blended σ vs the realised-only clock).
- **Existing evidence:** against a good realised clock, IV alone makes H-bar touch log-loss 1.5-6% worse; the blend improves it by 0.3-1.6% on ES/RTY/CL/BTC 1H; at daily horizons VIX1D **reduces** 1-day touch log-loss by 5.4% vs ATR14 on SPX 2022-26 [study: x1_implied_vol §0.1-0.2]. (The study writes both "worse: −1.5 to −6%" and "VIX1D −5.4%" with a minus sign; the second means a log-loss reduction, i.e. a gain.)
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M1/M2 variance input; US index charts). Redundancy: the dealer-gamma regime proxy (VIX/VIX3M) of x1_positioning is the same term-structure information.
- **Sources:** [study: x1_implied_vol §0]; [study: x1_internals §2.2, §2.8]; [study: x1_positioning §0.1].

### I16 · Bitcoin and crypto references
- **Classification:** D (BTC as a risk proxy); A (weak-moderate) for perpetual funding as a crowding variable on BTC.
- **Definition:** BTC as a sister for ETH and altcoins, and as a risk-appetite reference; perpetual-futures funding, premium and open interest as positioning context.
- **Market mechanism:** shared crypto factor. Perpetual funding is a periodic payment between longs and shorts that tracks the perp's premium over its index: positive funding means longs pay shorts. It is commonly read as a sign of which side is crowded; that is an interpretation, not observed positioning.
- **Mathematical implementation:** I3/I4/I8 against ETH or BTC. Funding: a rolling rank of the funding rate (or of the perp premium) over 30 days; candidate feature "funding rank < 30%" for the side model, gated (x1_positioning). **Knowable at:** funding settles at discrete times; use the last settled value.
- **Required data:** candidate tickers [study: x1_positioning §0.7; unverified on a live chart]: `BINANCE:BTCUSDT`, `BINANCE:BTCUSDT.P` (perpetual), `BINANCE:BTCUSDT_PREMIUM` (premium index), `BINANCE:BTCUSDT.P_OI` (open interest, intraday); CME `MBT`/`BTC` futures for regulated exposure.
- **Pine v6 availability:** feasible (1-2 requests).
- **Proxy limitations:** 24/7 crypto vs session-based charts (on an ES chart, BTC appears only on ES bars [docs: other_timeframes_and_data.md:496-498]); exchange-specific funding.
- **Useful when:** crypto charts (ETH with BTC as sister; BTC perps with funding).
- **Fails when:** used on non-crypto charts as a lead (R7-T1: ES-MBT and NQ-MBT lag correlations look like stale-price artefacts, not leads).
- **Validation experiment:** the x1_positioning ledger cell (funding rank × side first, vs calibrated geometry) per BTC chart, gated like BIAS-1.
- **Existing evidence:** crypto sister pair **[R7-T1d]**: micro bitcoin vs micro ether futures (MBT-MET) 15-minute returns correlated 0.865 (Spearman 0.817; n 2,138, five weeks; 100-bar windows p10-p90 0.79-0.92; dispersion borderline against fat-tail nulls, FHS 1.39×, p 0.052 [R10]). Negative funding (shorts crowded): BSL run first **+5.2 ± 2.1 pp** above calibrated geometry (Binance BTC 1h, 2019-09 to 2025-01, 7,444 decided races), sign holding in both halves; crowded longs show a weaker mirror (−1.9 to −4.8 pp, n.s.) [study: x1_positioning §0.5]. R7-T1: ES-MBT return ρ +0.53 (n 529, 5 weeks).
- **APEX recommendation:** BTC/ETH sister: **INCLUDE-OPTIONAL**. Funding as a gated side-model candidate on BTC perps: **RESEARCH-ONLY → INCLUDE-OPTIONAL** once the per-chart ledger confirms it. Redundancy: the perp premium and funding rate are the same crowding information.
- **Sources:** [study: x1_positioning §0.5, §0.7]; R7-T1; R7-T1d (MBT-MET).

### I17 · Risk-on / risk-off composite
- **Classification:** D; none.
- **Definition:** A single score from several references (equities up, yields up, dollar down, VIX down, gold down = "risk-on").
- **Market mechanism:** narrative grouping of correlated macro moves.
- **Mathematical implementation (if ever built):** first principal component of standardised aligned returns of the stability-gated references, with its sign fixed to equities; its loadings must be re-estimated in rolling windows (I4 shows relationships change). **Knowable at:** bar close after all components.
- **Required data:** 4-6 references (4-6 requests).
- **Pine v6 availability:** partial (a PCA on a covariance matrix is possible with `matrix.*` eigen functions, but costly and unstable).
- **Proxy limitations:** the components are correlated with each other and with the chart; the composite double counts the equity factor on equity charts.
- **Useful when:** narrative display only.
- **Fails when:** it enters a score: it repeats I3-I15 with unstable loadings and no test.
- **Validation experiment:** none planned; it would have to pass IM-E1 as one candidate.
- **Existing evidence:** none in the studies.
- **APEX recommendation:** **RESEARCH-ONLY** (not built in v1). Redundancy: total overlap with its components.
- **Sources:** APEX ∞ spec §15 (topic list); I4 evidence.

### I18 · Manual event windows and event variance
- **Classification:** E (the calendar facts are entered by the user); A for event-time variance (moderate).
- **Definition:** User-entered dated events (YYYY-MM-DD HH:MM in a named time zone) and recurring time presets, each opening a window [t − pre, t + post] that tags bars as "event risk" and, optionally, scales expected variance.
- **Market mechanism:** scheduled releases concentrate price discovery: the 08:30 CPI/NFP bar carries 3.9× (median 6.7×) the variance of the same hour on other days, the FOMC 14:00 bar 4.8× (median 8×) [study: x1_implied_vol §0.6]; GC reacts far more than CL at FOMC (4.9× vs 1.3×, ES 2.7×; n = 8 meetings) [study: asset_specific ASSET-5]. A sweep inside a release window carries news, not raid information [study: asset_specific ASSET-5].
- **Mathematical implementation:**
  - Parse once on the first bar: `str.split`, `str.trim`, `str.substring`, `str.tonumber`, then `timestamp(tz, y, m, d, h, mi)`, which handles DST through the IANA zone [study: asset_specific ASSET-5; legacy `DOL_Engine_early.pine` 981-999].
  - Window test per bar: event e is active if time < e1 and time + bar_ms > e0, with e0 = t_e − pre, e1 = t_e + post (defaults 15 / 60 minutes; a date without a time blocks the day) [legacy `DOL_Engine_early.pine` 1000-1011].
  - Recurring presets are labelled "possible", not "scheduled" (08:30 ET weekdays, 10:00 ET weekdays, EIA Wednesday 10:30 ET for energy, the LBMA and WM/R fixes for metals/FX), with small σ multipliers (1.05-1.15) [study: asset_specific ASSET-5].
  - Uses: (1) M9 tradeability: "event window: no new signals" option (default: tag only); (2) M1 variance: add event-hour variance with a realised level, or redistribute the day's variance toward the release bar with an implied (VIX1D) level [study: x1_implied_vol §0.6]; (3) M8: ledger trials opened in a window are tagged, so their statistics are reported separately.
  - **Knowable at:** before the event, by construction (the user entered it).
- **Required data:** user input only. Earnings for stocks: `earnings.future_time` (the expected next earnings time, "only fetched once during the script's initial calculation") [docs: reference/earnings.md:45-57].
- **Pine v6 availability:** feasible (`input.text_area`, string functions, `timestamp`).
- **Proxy limitations:** the list is only as good as the user's entries. Dates change (the study recorded three NFP shifts in four months and an FOMC calendar revision) [study: asset_specific ASSET-5]. **APEX ships no pre-filled dates it cannot verify** (workspace inspection R19; the early engine pre-filled FOMC dates 2025-2027 "from federalreserve.gov", which this session could not re-check). The study recorded that the Fed revised its 2027 calendar on 2026-11-12 (December moved to November 17) [study: asset_specific ASSET-5], so such a list goes stale silently.
- **Useful when:** traders who know their calendar; variance and cost realism around releases.
- **Fails when:** empty (then the state is "event risk: unknown", never "no events"), or wrong (stale dates).
- **Validation experiment (IM-E6):** H1: on bars inside correctly entered CPI/NFP/FOMC windows, realised variance exceeds the clock's forecast by the documented multiple, and the event-aware σ improves H-bar touch log-loss inside windows (x1_implied_vol: a 7.6% log-loss reduction with an additive rule; the study writes it "−7.6%"). Sample: ES/NQ/GC 5m-1H 2022-2026 with a verified event list. Pass: log-loss improvement inside windows with a block-bootstrap CI excluding 0.
- **Existing evidence:** above.
- **APEX recommendation:** **INCLUDE-CORE** as infrastructure (M9, M1, M8), empty by default, with "possible" recurring presets off by default. Redundancy: I20 (term-structure flag) is a cross-check, not a replacement.
- **Sources:** [study: x1_implied_vol §0.6-0.7]; [study: asset_specific ASSET-5]; [docs: reference/earnings.md:45-57]; legacy `DOL_Engine_early.pine` 288-305, 978-1011; workspace inspection R19.

### I19 · News detection without a calendar (and the abnormal-move detector)
- **Classification:** infeasible as news detection; A (moderate) as a volatility-event detector.
- **Definition:** The claim "the indicator detects news" requires knowing that a scheduled or unscheduled information event occurred. Pine has no macro calendar or news feed.
- **Market mechanism:** large, fast moves can come from news, from liquidity gaps, from stop cascades or from a single large order; price alone cannot tell which.
- **Mathematical implementation (what *is* possible):** an **abnormal-move detector**: z_TR = (TR_t − E_clock[TR])/MAD_clock (true range vs the time-of-day expectation from atlas 09), optionally with volume z; flag when z_TR ≥ 4 (or TR ≥ k·ATR and volume ≥ m·average, the early engine's "spike" rule: 2.5× ATR and 3× volume, pause 10 bars [legacy `DOL_Engine_early.pine` 299-302]). Label: "abnormal move", never "news".
  - On symbols with no volume (many FX and index feeds), drop the volume leg, and state that the detector is then range-only. MAD_clock = 0 (a flat clock bucket) must give "n/a", not a division by zero.
  - **Knowable at:** the confirmed close of the bar whose true range is tested (added by R10; the draft had no "knowable at" for this feature). The pause starts on the next bar, so it can never pre-empt the move that triggers it.
- **Why a calendar cannot be inferred:**
  - `request.economic()` returns economic **values** (GDP, inflation, …) as a series [docs: other_timeframes_and_data.md:2033-2076]. The manual does not say that a value appears at its release timestamp, and it provides no schedule of upcoming releases. Whether its update timing matches the release time is unverified; it cannot warn *before* an event.
  - `earnings.future_time` exists only for stocks with earnings data [docs: reference/earnings.md:45-57].
  - Unscheduled news has no observable precursor in OHLCV.
- **Required data:** chart OHLCV (detector); a calendar the user supplies (I18).
- **Pine v6 availability:** detector feasible; news detection infeasible.
- **Proxy limitations:** a volatility spike after a release is detected **after** the move (useless for avoiding it); false positives at session opens unless the clock is used.
- **Useful when:** as a post-hoc "abnormal conditions" flag that lowers Forecast Quality and pauses signals for a few bars.
- **Fails when:** labelled "news", or used to claim event awareness (spec §12: "Do not claim to detect economic news without an actual calendar data source").
- **Validation experiment:** the detector's precision/recall against a verified event list (IM-E6 data), reported honestly; no pass criterion for calling it news.
- **Existing evidence:** event-bar variance multiples (I18); the early engine's change log notes that requiring both range and volume reduced false pauses at normal breakouts and session opens (its own comment, untested here).
- **APEX recommendation:** news detection: **EXCLUDE** (infeasible). Abnormal-move detector: **INCLUDE-OPTIONAL** (M0/M6 flag, named "abnormal move"). Redundancy: overlaps atlas 09's shock z; use that one statistic.
- **Sources:** spec §12; [docs: other_timeframes_and_data.md:2033-2076]; [docs: reference/earnings.md:45-57]; legacy `DOL_Engine_early.pine` 288-300.

### I20 · Implied-vol term structure as an event cross-check
- **Classification:** A; weak-moderate.
- **Definition:** log(VIX1D/VIX) at the prior close, minus its 20-day median, as a flag that the market prices an event tomorrow.
- **Market mechanism:** 1-day implied volatility rises before scheduled high-impact releases.
- **Mathematical implementation:** flag if log(VIX1D/VIX) − median_20 ≥ 0.20 [study: x1_implied_vol §0.7]. **Knowable at:** the prior RTH close (latched).
- **Required data:** VIX1D and VIX (2 requests).
- **Pine v6 availability:** feasible (US index charts).
- **Proxy limitations:** US index events only; recall unstable.
- **Useful when:** as a reminder to check the manual calendar ("the options market prices an event tomorrow; is it in your list?").
- **Fails when:** it drives variance on its own ("it hurt when it did") [study: x1_implied_vol §0.7].
- **Validation experiment:** precision/recall per year against a verified list (included in IM-E6).
- **Existing evidence:** AUC 0.87 separating FOMC/CPI/NFP eves (2022-25); relative detector precision 0.45-0.58, recall 0.70 (2022-25), recall 0.45 in 2025-26 [study: x1_implied_vol §0.7].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (UI cross-check for US index charts). Redundancy: I15 shares the requests.
- **Sources:** [study: x1_implied_vol §0.7].

### I21 · Delayed-feed detector
- **Classification:** E; strong for the problem (documented delays, a measured 585 s lag); moderate for this detection rule (derived and simulated, not yet run on a live delayed feed).
- **Definition:** A realtime flag that the chart's own feed is delayed (for example CME data in 10-minute-delay mode on TradingView).
- **Market mechanism:** none; data integrity. On a delayed chart, every realtime readout and every cross-symbol comparison with a real-time reference is out of sync.
- **Mathematical implementation:**
  - INT-6's rule [study: x1_internals INT-6]: `feedDelayed = barstate.isrealtime and timenow > time_close + 90000`; latch `everDelayed := everDelayed or feedDelayed`. On a live feed the developing bar's `time_close` is in the future, so the test is false.
  - **How the rule behaves (R7 derivation, corrected by R10).** The instantaneous test fires only while the delayed bar shown has already closed in wall-clock time by more than the margin m. With delay d and margin m:
    - it fires during the last (d − m) seconds of every delayed bar, i.e. on a share min(1, (d − m)/tf) of realtime ticks;
    - with d = 10 min and m = 90 s that share is 100% on 1-5 minute charts, 57% on 15m, 28% on 30m, 14% on 1H and 3.5% on 4H (`r10_r7/r10_delay_sim.py`, `out_r10_delay_sim.txt`; analytic and simulated values agree).
    - The first draft said it "**never** [fires] on 30-minute or higher charts" and set the flag to "n/a" above 5 minutes. **That was wrong.** The rule is intermittent on charts slower than d − m, not blind.
    - So the **latched** flag `everDelayed` detects a 10-minute delay on every chart TF. Its worst-case latency after going realtime is tf − (d − m): 6.5 min on 15m, 21.5 min on 30m, 51.5 min on 1H. On a live feed (d = 0) neither form fires.
  - **The margin stays at 90 s.** INT-6's suggested false-positive guard `max(90000, tf_ms)` needs the bar to have closed more than one full bar ago, which is impossible when tf ≥ d. It is therefore blind on every chart TF ≥ d (simulation: never fires on 15m-4H with d = 10 min). R7 was right about this part.
  - **Display:** "delay check: pending" from the first realtime tick until a realtime bar transition has passed without the flag firing (then "live"), or until the latch fires (then "⚠ delayed feed"). Consumers use the latch, never the intermittent instantaneous value.
  - Optional faster probe (one more request; design only, not tested): read the last element of `request.security_lower_tf(syminfo.tickerid, "1", time_close)` on realtime bars; flag when `timenow − lastClose > 180000` on two consecutive realtime updates (the persistence guards against illiquid minutes with no trades). It cuts the latency on slow charts to about a minute. It is a realtime-only flag and never touches history.
  - Effects: show "⚠ delayed feed"; set q_r = 0 for every reference on realtime bars once the latch is set; tag ledger trials opened on delayed realtime bars.
  - **Knowable at:** each realtime tick (it uses `timenow`, which repaints by definition [docs: repainting.md:230-232]); never used on historical bars.
- **Required data:** `timenow`, `time_close`, `barstate.isrealtime`.
- **Pine v6 availability:** feasible and O(1) on every chart TF (latched). Detection latency is up to one chart bar on charts slower than the delay; the optional 1-minute probe (one more request) shortens it.
- **Proxy limitations:** the study names sparse ticks on illiquid symbols as a false-positive risk for the 90-s margin [study: x1_internals INT-6]. That mechanism is **unverified**: on a live feed a new bar opens with the next tick, so a quiet minute alone should not fire. Clock skew between `timenow` and exchange time is another candidate; also unverified. The detector cannot tell *how* delayed a feed is beyond "more than the margin".
- **Useful when:** always, whenever any reference symbol is enabled; also for the user's own awareness.
- **Fails when:** applied to history (meaningless there); a consumer reads the instantaneous flag instead of the latch on charts slower than the delay (it flickers); the `max(90000, tf_ms)` margin is used (blind for tf ≥ d).
- **Validation experiment:** a manual check on a delayed and a real-time feed at 1m, 5m, 15m and 1H.
  - Pass: on the delayed feed the latch sets within the derived latency (≤ 1 chart bar), and the instantaneous share matches min(1, (d − 90 s)/tf) within sampling error. On the real-time feed neither fires during one full session.
  - With the optional probe enabled, it must flag only the delayed feed.
- **Existing evidence:** the 585 s ES lag and the t = +14.3 artefact [study: x1_internals §2.2]; TradingView's statement that CME data are free in 10-minute-delay mode (via the study).
- **APEX recommendation:** **INCLUDE-CORE** (M0). Redundancy: none.
- **Sources:** [study: x1_internals §0.2, §2.2, INT-6]; [docs: repainting.md:230-232]; [docs: reference/time.md:378-392] (`time_close`); the I21 analysis is derived in this document, and R10's simulation is in `r10_r7/r10_delay_sim.py`.

*I22 and I23 were added by R10. APEX ∞ §15 lists "yield curves" and "futures basis" among the research topics, and the first draft covered neither. Neither was tested by any study or by R7, so both are design notes with no evidence.*

### I22 · Yield curve (term spread)
- **Classification:** E (the definition); none tested as a predictor at any horizon in this project.
- **Definition:** The term spread s_t = y10_t − y2_t in basis points (10-year minus 2-year Treasury yield), and its change Δs_t.
- **Market mechanism:** the spread reflects the expected path of policy rates plus a term premium. Its widely cited link to later recessions works at horizons of months to years [unverified in this session; not tested by the studies]. That is far outside the DOL horizon of minutes to days.
- **Mathematical implementation:**
  - Two yield requests (I1 pattern, `[1]` + `lookahead_on`, `ignore_invalid_symbol = true`). Form s_t only on bars where both are aligned (I2). Use Δs in bp as the "return" (I2's yield rule), never a log return of the spread, which can be ≤ 0.
  - Display only: the current spread, its sign, and its 20-day change. Any correlation with the chart goes through I3/I4 on Δs.
  - **Knowable at:** the chart bar after both yield bars close (the `[1]` read).
- **Required data:** candidate tickers `TVC:US10Y` (named in the manual [docs: concepts/chart_information.md:250]) and `TVC:US02Y` [unverified on a live chart]. A spread string such as "TVC:US10Y-TVC:US02Y" would save one request, but spread symbols do not work in Bar Replay [docs: other_timeframes_and_data.md:517] and "do not always return reliable data" with lower-timeframe requests [docs: reference/request.md:308].
- **Pine v6 availability:** feasible (two requests, or one spread request with the caveats above).
- **Proxy limitations:** cash Treasury yields on TradingView may be computed from dealer quotes with their own hours and delays [unverified]; they do not share CME equity hours.
- **Useful when:** macro context display on index, gold and FX charts.
- **Fails when:** used as an intraday direction or target input. Its information horizon does not match the forecast horizon, and no test supports it.
- **Validation experiment:** none planned beyond entering IM-E1 as one gated candidate if a user requests it. Expected: no skill at H = 12 one-hour bars.
- **Existing evidence:** none in the studies, R7 or R10.
- **APEX recommendation:** **RESEARCH-ONLY** (optional display through a reference slot; never scored). Redundancy: shares the yield feed with I10.
- **Sources:** APEX ∞ spec §15; I2 and I10 methods; [docs: concepts/chart_information.md:250; other_timeframes_and_data.md:517; reference/request.md:308].

### I23 · Futures basis (future vs cash or spot)
- **Classification:** E (cost-of-carry definition; arbitrage bounds); none tested as a predictor. For crypto perpetuals, the premium is covered by I16.
- **Definition:** b_t = ln(F_t / S_t) for a future F and its underlying cash index or spot S (e.g. ES vs SPX), in basis points. Annualised carry = b_t / τ, with τ the time to expiry in years.
- **Market mechanism:** for an index future, cost of carry gives F ≈ S·e^{(r − q)τ}, with r the financing rate and q the dividend yield. Arbitrage keeps b_t near that value, so its changes mostly reflect rates, dividends, time decay to expiry, and asynchronous cash-index prints. That is standard futures pricing; no study here tested it.
- **Mathematical implementation:**
  - One request for S on the chart of F (I1 pattern), formed only where both are aligned (I2).
  - τ comes from `syminfo.expiration_date`, which is a simple int and returns `na` on continuous contracts [docs: reference/syminfo.md:76-80]. On a continuous chart (`ES1!`), show the unannualised b_t in bp and flag roll dates (b jumps at each roll).
  - **Knowable at:** the chart bar after both bars close, and only inside the cash session (S is RTH-only for US indices).
- **Required data:** candidate cash tickers such as `SP:SPX` (named in the manual [docs: concepts/chart_information.md:270]); spot FX or crypto spot for FX/crypto futures [unverified on a live chart].
- **Pine v6 availability:** feasible (one request).
- **Proxy limitations:**
  - The cash index's opening prints are stale (not every component has traded), so b_t is noisy at the open.
  - Dividends and the financing rate are not available as series in this design, so "fair basis" cannot be computed. Only the observed basis can be shown.
  - On back-adjusted continuous contracts F is shifted, so b_t is meaningless there. Use `ticker.inherit` and the unadjusted contract.
- **Useful when:** data-integrity checks (roll jumps, adjustment mismatches between chart and reference, FMI-5); display for users who track carry.
- **Fails when:** read as directional "premium/discount pressure" on index futures (arbitrage-bound; no test); used on back-adjusted series.
- **Validation experiment:** a data check only. On ES vs SPX 1H, b_t stays inside a few bp of its 20-day median except at rolls and in the first RTH bar. Pass: roll dates are flagged correctly.
- **Existing evidence:** none for index futures in the studies. For crypto, the perp premium and funding are the same crowding information as I16 (x1_positioning §0.5, weak-moderate).
- **APEX recommendation:** **RESEARCH-ONLY** for index futures (data-health use only). Crypto premium: see I16. Redundancy: crypto premium = I16.
- **Sources:** APEX ∞ spec §15; [docs: reference/syminfo.md:76-80; concepts/chart_information.md:270]; [study: x1_positioning §0.5, §0.7]; FMI-5 (smt_inter §3).

---

## 4. Interactions and redundancy

**4.1 One "reference moved, chart did not" family.** I5 (residual relative strength), I7 (SMT at the chart's sweep), I8 (sister-swept state), I13's "leadership" and I14's breadth divergence all measure the same thing: a divergence between the chart and a reference. Evidence: reversal reading null (I7, I14); continuous residual null (I5); only the persistent pool-level state (I8) survived, at +1.5-1.9 pp. **Rule:** M4 receives at most the I8 shift; M3 receives at most one gated divergence candidate; I7 is an event label.

**4.2 Own-path information comes first.** The "fresh sister" effect was the chart's own wick proximity and range burst [study: smt_inter §0.2]. Range-burst conditioning of PoT (SMT-1: pools hit 1.13× the distance-matched rate when the 3-bar mean TR exceeds 1.25 × ATR14, 0.93× when below 0.8) needs no reference and is larger than any cross-asset effect found. Build it first (atlas 09/12); then any reference term is measured **after** it, so the same information is not credited twice.

**4.3 One equity factor.** On index charts, ES, NQ, SPY, sector ETFs and breadth all load on the same factor (ES-NQ 0.96; internals correlate +0.3 to +0.5 with ΔES). Treat them as one block; n_eff for pooled evidence across correlated symbols is k/(1 + (k − 1)ρ̄): 6 CME symbols were worth 3.1 effective symbols, the 4 equity indices 1.9 [study: x1_tv_validation via atlas 11 §3.9]. Those two figures come from 149 common grid points of one trend-side picker, so the study calls them indicative. Check: 6/(1 + 5·0.18) = 3.16 and 4/(1 + 3·0.37) = 1.90.

**4.4 Volatility information is shared.** I15 (implied volatility), the dealer-gamma proxy (VIX/VIX3M), I18's event multipliers and atlas 09's realised clock all describe expected variance. One variance model owns them (atlas 09); M10 only supplies inputs.

**4.5 Correlation statistics are inputs to other statistics, not evidence.** A high correlation does not add confidence to a forecast by itself; it only makes the reference's state *interpretable*. The I4 gate decides whether any reference term is admissible.

**4.6 Event layer vs forecast layer.** I18 windows and I19's abnormal-move flag change tradeability and Forecast Quality (and variance, through atlas 09), never direction.

---

## 5. Data requirements and assumptions

**Request budget** (unique `request.*` calls; cap 40, or 64 on Ultimate [docs: writing_scripts/limitations.md:204]):

| Component | Requests | Default |
|---|---|---|
| v2 baseline (structure ×3, HTF FVG, 1H OHLCV, LTF) | 6 (5 after the PENG-2 merge) | — |
| M11 MTF (atlas 14) | within the above | on |
| I1 reference 1 (sister / SMT / context) | 1 | off |
| I1 references 2-3 (DXY, yields, metals, crude, sector) | up to 2 | off |
| I14 internals (TICK, breadth, TRIN) | 3 | off (US index charts only) |
| I15/I20 volatility indices (VIX, VIX1D, VIX3M) | up to 3 | off |
| I16 crypto funding / premium | up to 2 | off |
| I21 optional 1-minute delay probe | 1 | off |
| I22 yield curve / I23 futures basis (if not using reference slots 2-3) | up to 2 / 1 | off |
| **Sum of every row** | **21 (20 after the merge)** | — |
| **Largest set that can apply to one chart** (US index future: 3 references, with I22/I23 inside those slots; internals; volatility indices; probe; funding never applies there) | **16 (15 after the merge)** | — |

The Pine Screener allows at most 5 requests [study: pine_eng §1.22], so the screener build must keep every intermarket component off.

**Tuple elements:** each reference uses 4 ([high[1], low[1], close[1], time[1]]); worst case adds about 40 to v2's 52-58, under the 127 cap [docs: writing_scripts/limitations.md:273-306].

**Assumptions:**
1. Reference data may come from different providers with different hours, delays and revisions (independent feeds) [docs: other_timeframes_and_data.md:473-498].
2. No ticker in this document is verified on a live chart; each is an input with a fail-soft path.
3. Correlation signs are estimated, never assumed (APEX ∞ §15).
4. No macro calendar exists in Pine; event information is user-supplied.
5. No causation is inferred from correlation, lead-lag or divergence.

---

## 6. Limitations and failure modes

**6.1 Failure modes specific to cross-symbol data**
- **FMI-1 · Invalid or unavailable symbol:** without `ignore_invalid_symbol = true` the script halts with a runtime error [docs: other_timeframes_and_data.md:126-130]. With it, values are `na`, and every consumer must treat `na` as "missing" (q = 0), not as 0.
- **FMI-2 · Time-axis sampling:** references are sampled on the chart's bars; `gaps_off` carries old values forward (historical) or developing values (realtime) [docs: other_timeframes_and_data.md:91-124]. An RTH index's daily close requested with `[1]` stays two days old overnight [study: x1_implied_vol §0.3].
- **FMI-3 · Delays:** a delayed chart with a real-time reference sees the reference "from the future" on realtime bars; historical bars are aligned, so the problem appears only live [study: x1_internals §0.2]. I2's freshness guard and I21 handle it.
- **FMI-4 · Asynchronous closes and thin contracts:** artificial lagged correlation and attenuated contemporaneous correlation (R7-T1 MBT rows).
- **FMI-5 · Roll and adjustment mismatches:** without `ticker.inherit`, an ETH chart can compare against an RTH or unadjusted reference and fake sweeps at rolls [study: smt_inter §3].
- **FMI-6 · Non-standard charts:** `ticker.inherit` also carries Heikin Ashi and other chart types into the reference request [docs: other_timeframes_and_data.md:1253-1258]; lower q_r on non-standard charts (atlas 14 F14).
- **FMI-7 · Look-ahead in divergence statistics:** firing events at the swing bar instead of the confirmation bar inflates win rates from about 50% to 55-62% [study: smt_inter §1.1].
- **FMI-8 · Multiple testing:** 48 lead-lag tests produce about 2.4 false positives at 5%; R7-T1 saw 8 raw exceedances under the too-narrow iid band and none after Holm; 88 SMT tests found none beyond chance [study: smt_inter §2.1]. Any per-chart intermarket "edge" needs Holm or a stricter z (SMT-5 uses z ≥ 2.5).
- **FMI-9 · Correlation measured on levels:** sign flips (ES-MBT) and inflated values (GC-CL levels −0.54 vs returns −0.18) [R7-T1].
- **FMI-10 · Bar Replay:** spread symbols do not work in Bar Replay [docs: other_timeframes_and_data.md:517]; synthetic references built as spreads cannot be replay-tested.

**6.2 Asset-class differences**

| Asset class | Typical references | Specific issues |
|---|---|---|
| CME index futures | sister index (NQ/ES/YM/RTY), VIX, internals (RTH), yields | 23-hour session vs RTH internals and Cboe indices (delayed); roll weeks |
| Metals (GC, SI, XAU, XAG) | the sister metal, a dollar proxy, yields | spot/CFD vs futures hours; GC 1H data splice in the study data |
| Energy (CL) | ES as risk context only | inventory-release jumps dominate correlation; unstable sign |
| FX spot | sister pair (EURUSD/GBPUSD), not DXY for EUR pairs | 24/5; broker-specific daily boundary; DXY composition |
| US equities and ETFs | SPY/ES, sector ETF, internals | RTH vs extended hours; EOD feeds without extended hours [docs: other_timeframes_and_data.md:477-488] |
| Crypto spot and perps | BTC or ETH sister; funding/premium | 24/7 vs session-based references (BTC on an ES chart only on ES bars); exchange-specific funding |

**6.3 Session and DST issues**
- References in other time zones change their UTC offsets on different dates (US vs EU DST), so "common hours" shift for a few weeks a year; the alignment flag (I2) handles this automatically because it compares bar times, not clock hours.
- Event windows must be entered in a named IANA zone; `timestamp(tz, …)` applies DST [study: asset_specific ASSET-5].

**6.4 What the intermarket layer cannot know**
- Causation, intent or flows behind a co-movement.
- Whether a news event happened, unless the user entered it.
- Correlations outside the sample it has seen; the next window's correlation is only weakly predictable (persistence of window correlations 0.40-0.84 on the 8 pairs with at least 11 windows, R7-T1; the short 6E and MBT samples have too few windows to say).

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | I1 registry with `ticker.inherit`, `[1]` + `lookahead_on`, `ignore_invalid_symbol = true`; off by default; the indicator never depends on it | INCLUDE-CORE | M10, M0 |
| 2 | I2 aligned returns (no cross-gap returns; Δy for yields) and the freshness guard | INCLUDE-CORE | M10, M0 |
| 3 | I21 delayed-feed detector | INCLUDE-CORE | M0 |
| 4 | I4 stability gate (atlas 11's gate: |tanh z̄| ≥ 0.3, |z̄|/s_z ≥ 2, sign flips ≤ 10%) for every correlation-based term; block-bootstrap, not iid, uncertainty | INCLUDE-CORE | M10, M6 |
| 5 | I18 manual event windows (empty by default; "possible" presets off; no unverified pre-filled dates); event state shown as "unknown" when empty | INCLUDE-CORE | M9, M1, M8 |
| 6 | I3 rolling return correlation, winsorised Pearson by default, with its time span shown | INCLUDE-OPTIONAL | M10 display |
| 7 | I8 sister-swept PoT shift (prior +0.08 logit, ledger-calibrated against the engine's own PoT), after own-path burst conditioning exists | INCLUDE-OPTIONAL | M4, M8 |
| 8 | I14 internals with INT-1 guards, ledger cells only, US index charts | INCLUDE-OPTIONAL | M10, M8 |
| 9 | I15 volatility indices as variance inputs (owned by atlas 09) and I20 as a calendar cross-check | INCLUDE-OPTIONAL | M1, M2, UI |
| 10 | I9-I13, I16 references (DXY, yields, metals, crude, indices/sectors, BTC) as user-chosen, gated display context | INCLUDE-OPTIONAL | M10 display |
| 11 | I7 SMT as a labelled event and ledger cell; never a reversal input | INCLUDE-OPTIONAL (event) / EXCLUDE (reversal) | Alerts, M8 |
| 12 | I19 abnormal-move flag (named as such) | INCLUDE-OPTIONAL | M0, M6 |
| 13 | I5 residual relative strength, I6 lead-lag, crypto funding, I17 risk-on/off composite, I22 yield curve, I23 futures basis (data-health use only) | RESEARCH-ONLY | MV, M8, M0 |
| 14 | Price-level correlation; news detection; any fixed-sign macro relationship; intermarket terms in D or the side choice | EXCLUDE | — |

---

## 8. Open questions and Phase 6 experiments

| ID | Hypothesis | Outcome | Sample / horizon | Baseline | Metric and test | Pass criterion |
|---|---|---|---|---|---|---|
| IM-E1 (= atlas 11 S8) | A stability-gated intermarket feature (I3/I5/I9/I10 candidates) improves direction-at-H log-loss over zero-drift geometry | sign(r_H) and the BIAS-1 side trial | ES, NQ, RTY, YM, CL, GC (+ DXY and yields when obtained); walk-forward by month; H = 12 (1H) | Geometry-only model | ΔLL; Diebold-Mariano with HAC lag H − 1 plus block bootstrap; Holm across candidates | ΔLL ≥ 0.25% with CI > 0 (atlas 11's S8 threshold), same sign in both halves. Expected: fail → display-only |
| IM-E2 | Window correlations are as stable as a volatility-clustered constant-correlation null | s_z over K windows | All pairs, 1H and 15m | Simulated null (500 draws) | Ratio and simulation p | p > 0.05 means "stable". Expected: unstable everywhere (R7-T1b) |
| IM-E3 | Some liquid pair has a Holm-significant lag ±1 at 5m/15m/1H | ρ(L) | CME futures, 6E, GC; DXY/yields if obtained | ±1.96/√n band | Holm over pairs × lags; both-sided lags flagged as asynchronous | Report only; a survivor becomes a gated ledger candidate |
| IM-E4 | The persistent sister-swept state lifts pool hits beyond the engine's own PoT, per chart | Pool hit within H | ES/NQ, GC/SI, BTC/ETH, EURUSD/GBPUSD; 5m-1H | Engine PoT (`f_potModel`), placebo with a 500-bar shift | Δlogit with symbol-day clusters | Δlogit > 0 with z ≥ 2 after ≥ 200 records, same sign in both halves; placebo n.s. |
| IM-E5 | Fail-soft: invalid, misaligned, blank and delayed references never change non-intermarket outputs | Output diffs; runtime errors | ES 15m, EURUSD 1H, BTCUSD 1H × 4 reference cases | Module-off build | Exact diff | 0 differences; 0 errors |
| IM-E6 | Event-aware variance improves touch log-loss inside verified release windows | H-bar touch | ES/NQ/GC 5m-1H, 2022-2026, verified CPI/NFP/FOMC list | Realised clock without events | ΔLL inside windows; block bootstrap | CI excludes 0 (replicating the 7.6% log-loss reduction of the additive rule) |
| IM-E7 | Spearman (offline) and winsorised Pearson (Pine) give materially different correlations on jump-prone pairs | ρ estimates | ES-CL, NQ-CL, GC-CL, 15m/1H | Pearson | Difference and its block-bootstrap CI | Confirms the estimator choice; report |

**Open questions**
1. Live-chart verification of every candidate ticker (DXY, yields, USI internals, crypto perps, micro futures prefixes) and of each one's delay status on common plans.
2. Whether DXY or yield references add anything for gold and index charts once data are available (no local data in this session).
3. Whether the sister-swept effect survives on longer and non-index samples (the daily S&P/Nasdaq result disagreed between pivot lengths).
4. Whether `request.economic()` value updates align with release times closely enough to be a post-hoc event marker; unverified, and it could never warn ahead of time.

---

## 9. Sources

**Official Pine v6 manual** (local mirror `scratchpad/docsrc/jabez4jc_pinescriptv6/`; opened in this session)
- `concepts/other_timeframes_and_data.md`: common characteristics (48-90), `gaps` (91-124), `ignore_invalid_symbol` (126-182), `lookahead` safe cases (192-205), data feeds and time-axis adaptation (473-498), `request.security()` and spread symbols in Bar Replay (500-526), custom contexts and `ticker.inherit()` (1247-1376), `request.economic()` (2033-2076).
- `concepts/repainting.md`: `timenow` (230-232).
- `reference/request.md`: `request.security()` (202-283).
- `reference/ta.md`: `ta.correlation()` (491-509).
- `reference/syminfo.md`: `syminfo.type` (829-833), `syminfo.root` (467).
- `reference/earnings.md`: `earnings.future_time` (45-57).
- Added by R10: `reference/syminfo.md` (76-80, `syminfo.expiration_date`), `concepts/chart_information.md` (250, 270: `TVC:US10Y`, `SP:SPX`), `concepts/strings.md` (1313: example symbol list), `reference/request.md` (308, spreads).
- `writing_scripts/limitations.md`: request calls (202-259), tuple element limit (273-306).

**Study reports** (`brief/study/`, combined A + B)
- `smt_inter.final.md`: §0-3, SMT-1/2/3/4/5/6 (SMT evidence, sister state, DXY composition and correlation corrections, correlation regime, lead-lag literature).
- `x1_internals.md`: §0-2, §4 (INT-1/2/3/6), §5 (internals availability, tests, delays, literature L1-L18). INT-6's delayed-feed rule is analysed in I21: R7's draft said it was blind above the delay; R10 showed that the latched 90-s rule detects the delay on every chart TF within one bar, and that only INT-6's `max(90000, tf_ms)` margin variant is blind.
- `x1_implied_vol.md`: §0 (implied volatility as a variance input; event variance; term-structure detector; cross-session staleness).
- `x1_positioning.md`: §0.1, §0.5, §0.7 (gamma regime; crypto funding; COT null; TradingView positioning tickers).
- `asset_specific.final.md`: §0 item 6 and ASSET-5 (FOMC bar multiples by asset, n = 8; NFP date shifts; the 2027 FOMC calendar revision; recurring presets; calendar breakage).
- `pine_eng.final.md`: §1.22 (Pine Screener request cap).
- `bias_dol.final.md`: §1.10 (stop-run cascades, Osler 2005, via academic_sr).
- Literature verified by those studies and cited here: Karami, Benichou, Benzaquen & Bouchaud (2019) arXiv 1912.12354; Tóth & Kertész (2005) arXiv physics/0506071; Huth & Abergel (2014) arXiv 1111.7103; Basnarkov et al. (2019) arXiv 1906.10388; Gatev, Goetzmann & Rouwenhorst (2006) *RFS* 19(3); Do & Faff (2010) *FAJ* 66(4); Chordia, Roll & Subrahmanyam (2002, 2005) *JFE*; Brown & Cliff (2004) *JEF* 11; Wang, Keswani & Taylor (2006) *IJF* 22; Allez & Bouchaud (2010) arXiv 1009.4785; Kawaller, Koch & Koch (1987); Stoll & Whaley (1990); ICE USDX methodology (via smt_inter).

**Atlas:** `apex/MARKET_KNOWLEDGE_BASE/11_statistical_mathematics.md` §3.9 (correlation and its instability; the use gate; n_eff across symbols); `14_multi_timeframe.md` (safe request patterns, data-quality vector).

**R7 tests in this session** (`scratchpad/r7_tools/`, exploratory)
- `r7_corr.py` → `out_r7_corr.txt` (R7-T1: return vs level correlation, iid vs block-bootstrap CIs, rolling dispersion, homogeneity, persistence, lead-lag).
- `r7_corr_null.py` → `out_r7_corr_null.txt` (R7-T1b: constant-correlation null with EWMA volatility clustering, 500 draws).
- `r7_corr_robust.py` → `out_r7_corr_robust.txt` (R7-T1c: Pearson, Spearman, winsorised, top-1% removal).
- `r7_corr_sup.py` → `out_r7_corr_sup.txt` (R7-T1d: same-source 15-minute pairs ES-NQ, GC-SI, 6E-6B, MBT-MET, ES-GC, GC-6E; correlation, stability, lead-lag with Holm). Run with a Python that has numpy and pandas (`venv_E3_dol_hypotheses`); the header label "Holm-p(48)" in that output is a typo for 24 tests, and the summary line is correct.
- **R10 re-checks** (`scratchpad/r10_r7/`, exploratory; run from `r7_tools/` with `venv_E3_dol_hypotheses`): `r10_null_check.py` → `out_r10_null_check.txt` (1-hour pairs vs Gaussian, time-shuffled and FHS nulls); `r10_null_15m.py` → `out_r10_null_15m.txt` (T1d pairs vs the same nulls); `r10_winsor_neff.py` → `out_r10_winsor_neff.txt` (per-window winsorisation vs Spearman); `r10_delay_sim.py` → `out_r10_delay_sim.txt` (I21 firing share and latency). All seven R7 scripts were re-run by R10 and reproduce their stored outputs exactly.
- Data: `brief/study/amt_data/cme/{ES,NQ,YM,RTY,CL}/*_1h_*.csv`; `brief/study/smt_data/cme/GC/GC_15min_*.csv`, `6E/6E_1h_*.csv`, `MBT/MBT_1h_*.csv`; T1d: `brief/study/smt_data/cme/{ES,NQ,GC,SI,6E,6B,MBT,MET}/*_15min_*.csv`.

**Code:** `apex/legacy/DOL_Engine_early.pine` 285-306 (news-guard inputs), 978-1011 (event parser and window test); `brief/baseline_v2.pine` 923-925, 939, 981-982 (all v2 requests are same-symbol); `apex/research/WORKSPACE_INSPECTION.md` R19 and coverage-map row 12.

**Unverified in this session** (not opened; no study verified them): every TradingView ticker string above on a live chart; the stock-bond correlation sign history; Fisher (1921); Epps (1979); Granger & Newbold (1974); the update timing of `request.economic()` values relative to release times; Cboe/ICE/USI delay status per TradingView plan.

---

## Red-team review (R10)

Reviewer: R10, independent red team (did not write this document). Date: 2026-11-30. **Verdict: PASS WITH FIXES.** The design conclusions survive:
- no reference symbol has shown directional skill;
- returns, never levels;
- fail-soft references with q = 0;
- SMT is not a reversal signal;
- only the small sister-swept PoT shift survives;
- user-entered events; no news detection.

R10 corrected three substantive errors:
- the size of correlation instability was overstated about 2×;
- the "correction" to the delayed-feed rule was itself wrong, and would have switched off a working detector on every chart above 5 minutes;
- a lead-lag Pine formula had the wrong sign.

R10 also corrected a false data statement and several smaller items, and added the two §15 topics the draft omitted (I22, I23).

**What R10 did**
- **Re-ran the R7 scripts.** `r7_corr.py`, `r7_corr_null.py`, `r7_corr_robust.py` and `r7_corr_sup.py` reproduce their stored outputs exactly (only a path in a warning differs). Then re-checked every table value against them: return vs level ρ, iid vs block CI widths (3.5-7.8× on the long pairs, 2.4-2.5× on GC, 1.2-1.9× on the short pairs), the 8/48 lead-lag exceedances, NQ-MBT z = 2.58, the Holm threshold 0.05/48 = 0.00104, and T1d's 5 of 24 exceedances with a smallest Holm-adjusted p of 0.028.
- **Checked the study numbers** against smt_inter §0-2 and SMT-2/3/4, x1_internals §0-2 and INT-1/6, x1_implied_vol §0, x1_positioning §0.1/0.5/0.7, asset_specific ASSET-5, x1_tv_validation §2.4 and atlas 11 §3.9. Checked the legacy event parser (`DOL_Engine_early.pine` 978-1011) and the spike inputs (296-303). Checked the Pine claims in the official mirror.
- **New tests** (exploratory; scripts and outputs in `scratchpad/r10_r7/`):
  - fat-tail-preserving nulls for window-correlation dispersion, at 1H and 15m;
  - per-window winsorisation vs Spearman;
  - a simulation of the delayed-feed rule;
  - the MBT volume distribution.
- **Recomputed numerically:**
  - the R7-T1b ratios (s_z obs / null median), e.g. ES-CL 0.400 / 0.105 = 3.81;
  - n_eff across symbols, 6/(1 + 5·0.18) = 3.16 and 4/(1 + 3·0.37) = 1.90;
  - the I21 firing share (d − m)/tf and latency tf − (d − m);
  - the iid SE 1/√97 = 0.10;
  - the I8 tie-break multiplier 1 + 0.5·0.08 = 1.04;
  - a lagged ρ of 0.05, which explains 0.25% of variance;
  - the request budget, recounted from 6 + 3 + 3 + 3 + 1 = 16 for a US index chart.

**Changes made**
1. **I4, §2, IM-E2: instability overstated.** R7-T1b's null used Gaussian innovations and was too narrow. Against a time-shuffled null and an FHS null, both of which keep the fat tails, the 8 one-hour pairs are **1.3-2.7×** more dispersed, not 3.2-4.0×. All are still p < 0.002, so instability is real but about half the reported excess was fat tails. The index sisters are least unstable (1.3-1.8×). FHS is now the prescribed null for IM-E2; the "Even ES-NQ is not stable" sentence was replaced with the measured ratios. This agrees with atlas 11 §3.9's own R10 correction on 15-minute data.
2. **I9, I11, I13, I16: sister-pair stability misjudged.** On the T1d 15-minute samples the draft judged IR against the iid value 1. Against the fat-tail nulls, GC-SI, 6E-6B and GC-6E show **no** measurable instability; ES-NQ (FHS p 0.22) and MBT-MET (p 0.052) are borderline; ES-GC is unstable. The classification grade is split accordingly.
3. **I21 and §2: delayed-feed detector.** The draft said INT-6's 90-s rule "never" fires on 30-minute or higher charts and set it to "n/a" above 5 minutes. **Wrong.** It fires during the last (d − m) seconds of every delayed bar, i.e. on 57% / 28% / 14% / 3.5% of realtime ticks on 15m / 30m / 1H / 4H with d = 10 min. The latched flag therefore detects the delay on every TF within one bar: worst case 6.5 / 21.5 / 51.5 min. R7's point that the `max(90000, tf_ms)` margin is blind for tf ≥ d is correct and kept. The display, validation, feasibility and grade were updated; consumers must read the latch. The "sparse ticks" false-positive mechanism is marked unverified.
4. **I6: Pine sign error.** `ta.correlation(rA, rB[k], W)` estimates ρ(−k) (B leads), not the positive lags. Added `ta.correlation(rA[k], rB, W)` for ρ(+k).
5. **I2: false data statement.** "MBT, often tens of contracts per bar" is false: in the study file the median is 1,857 contracts per hour (10th percentile 417, minimum 48). "Significant" was changed to "beyond the uncorrected iid band". The stale-price reading was softened, since noise explains the pattern equally well (n 529, no Holm survivor).
6. **I3, winsorised Pearson.** R7-T1c winsorised at full-sample quantiles, which are not knowable in real time. R10 measured the Pine variants per window: window 1/99%, trailing-500 1/99% and ±4 robust z each close about a quarter of the Pearson-Spearman gap, and none equals Spearman. Added that clip bounds must come from past data, and that the practical |ρ| threshold for a sign is about 0.3-0.5, not 0.2.
7. **I5:** the √n scaling of z_RS assumes uncorrelated residuals, so it is now marked a display scale, not a test statistic.
8. **I14 and I15, overclaims softened.**
   - I14: internals described "concurrent order flow"; they are counts of trade prints, not order flow.
   - I14: the balanced-TICK cell got the non-monotone tercile pattern (mid −3.2 pp [−5.6, −0.9]) and the non-significant continuous gain [study: x1_internals §2.7].
   - I15: "dealers' positioning shifts the range distribution" now states that dealer gamma is a third-party estimate, not observed.
9. **I15, I18, IM-E6: ambiguous signs.** The study writes "VIX1D −5.4%" and "−7.6%" for log-loss reductions, i.e. gains, and "−1.5 to −6%" for losses. The direction is now stated in words.
10. **I16:** "funding indicates which side is crowded" was rewritten as the mechanical definition plus "commonly read as" crowding.
11. **I19:** added the missing "Knowable at" field, the volume-less fallback and the MAD = 0 guard.
12. **§4.3:** the 3.1 and 1.9 effective-symbol counts come from 149 grid points; marked "indicative", as the study does.
13. **§5 and I1, request budget.** "≈ 17-19" was replaced with a recount: 21 if every row were on, and 16 on the largest chart that can use them (a US index future). I1's "adds at most 3-4" was clarified. Whether `ignore_invalid_symbol` returns `na` for plan-restricted symbols is marked unverified.
14. **§2, lead-lag row:** added that at 15m ES-NQ's L−1 is just beyond the raw band.
15. **Tickers:** `TVC:US10Y`, `SP:SPX`, `AMEX:SPY` and `NYMEX:CL1!` are named in the official manual. They are now cited as such, still "unverified on a live chart".
16. **Spec coverage:** added I22 (yield curve) and I23 (futures basis), both listed in APEX ∞ §15 and absent from the draft. Each has all 13 fields; both are RESEARCH-ONLY, with no evidence claimed. Added classification rows and recommendation rank 13.
17. **Sources:** added the docs used by R10, the R10 scripts, and a corrected INT-6 note.

**Classification check (E/A/D/C).** Appropriate throughout:
- SMT, PSP and leadership are C;
- the sister state is C/A weak;
- internals are E as definitions and C as predictors;
- funding is A weak-moderate (single exchange, single asset);
- event windows are E/A;
- news detection is infeasible.

The grade changes are those in items 1-3 above. No score is labelled a probability.

**Unverifiable items (kept "unverified")**
- Every ticker string on a live chart, and its delay status per plan.
- Epps (1979), Granger & Newbold (1974) and Fisher (1921).
- The stock-bond sign history; the recession link of the yield curve.
- The timing of `request.economic()` updates.
- The study's sparse-tick false-positive mechanism for INT-6.
- What `timenow` is synchronised to.
- `ignore_invalid_symbol` on plan-restricted symbols.

**Residual concerns**
- **R7-T1 is exploratory and short for several pairs:** GC 12 weeks; 6E, MBT and MET about 5 weeks. The 1H GC series was resampled from a different file than the T1d one, and the lead-lag code pairs consecutive *aligned* returns, so about 4% of lag pairs straddle a session gap; the effect on the conclusions is negligible. IM-E2 and IM-E3 should be re-run on longer same-source data, with FHS nulls and gap-aware lags.
- **The FHS null assumes EWMA(0.94) removes the volatility clustering** and that the standardised joint residuals are iid. Time-varying tail dependence would still inflate s_z, so even the 1.3-2.7× may slightly overstate instability.
- **The I21 "pending → live" rule assumes ticks arrive in the last (d − m) seconds of a bar.** On an illiquid symbol a delayed feed could be declared "live" by mistake. The rule has not been run on a real delayed feed.
- **The x1_implied_vol figure "3.9× (median 6.7×)"** (the median of ratios above the ratio of means) is quoted as the study gives it and was not re-derived.
- **The internals study is internally inconsistent on its sample:** 35-37 days per test vs 36-38 sessions in its limits.
- **I22 and I23 are R10 additions with no evidence.** They are design notes only and must not be scored.
