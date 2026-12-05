# 14 · Multi-Timeframe Intelligence

Author role: R7, multi-timeframe and intermarket specialist. Spec coverage: APEX_ULTIMATE_SPEC section 11, plus the parts of sections 3 (knowable bar), 4.7 (HTF relevance), 13 (scores), 15 (calibration), 19.1 (repainting) and 21 (red team) that depend on higher-timeframe data. APEX ∞ cross-reference: Module 13 (Higher-Timeframe Engine), §24.3 (timeframe adaptation), §25.3 and §25.4 (HTF and LTF requests).

**How to read the evidence tags**
- **[R7-Tn]** is a test run by the R7 role in this workflow session on the study's local CME data. Scripts and raw outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r7_tools/` (`r7_mtf.py` → `out_r7_mtf.txt` is T2, `r7_mtf_boot.py` → `out_r7_mtf_boot.txt` is T2b (week-block bootstrap CIs for T2 and a BTC replication), `r7_mtf_corr.py` → `out_r7_mtf_corr.txt` is T3, `out_r7_sessions.txt` checks the session split). These are **exploratory** tests, not pre-registered.
- **[E3 Hn]** is a pre-registered experiment of this project (`apex/research/experiments/E3_dol_hypotheses.md`, R2 role, with R10 red-team checks). Its pre-registration was written before any outcome was computed. The scratchpad can be cleared, so every number is quoted here with its method, dataset and n.
- **[study: key §x]** is a number from a combined study report (`brief/study/<key>.final.md`), replicated by that study's researcher B unless stated otherwise.
- **[docs: file:line]** quotes the official Pine v6 manual mirror `docsrc/jabez4jc_pinescriptv6/`. **[community-docs]** is the unofficial mirror `docsrc/mmmy_pine-script-doc-v6/`; it contains errors (section 6.2) and is never used as an authority.
- **[atlas: NN]** points to a sibling document in `apex/MARKET_KNOWLEDGE_BASE/`.
- **[R10]** marks a correction or re-test by the independent red-team role (R10), with its scripts in `scratchpad/r10_r7/`. See the section "Red-team review (R10)" at the end.
- **[unverified]** means I could not open the source in this session and no study report verified it. Web search was unavailable to the first pass of this document (credits exhausted) and was not used in the revision, so external literature that the studies did not verify is marked this way.
- Line numbers in the DOL Engine refer to the frozen copy `brief/baseline_v2.pine`.

**Datasets used by R7-T2 and R7-T3**
- CME futures 1-hour bars (UTC): ES, NQ, YM, RTY (2025-03-21 → 2026-04-15, about 6,270 bars each) and CL (2025-06-01 → 2026-04-15, 4,521 bars). GC 1H is excluded because its file splices contract months (study: smt_inter §1.5; atlas 09).
- BTC 1-hour bars (UTC, `brief/study/classic_tools/btc_1h.csv`), 2019-01-01 → 2025-01-07, used by T2b only. Crypto trades 24/7, so D = the UTC day and 4H = UTC 4-hour blocks.
- Sessions are split at gaps longer than 1 hour (the CME daily halt and weekends). Each session has a median of 23 bars and starts at 22:00 UTC in this mostly-CDT sample (`out_r7_sessions.txt`). D bars are sessions; 4H bars are 4-bar blocks from the session open.

**Module map.** I reuse R5's IDs from atlas 11 (M0 DATA, M1 NORM, M2 REGIME, M3 BIAS, M4 DOL, M5 SETUP, M6 FQ, M7 FCST, M8 CAL, M9 RISK, M10 INTER, MV harness) and add **M11 MTF** for the higher-timeframe engine (APEX ∞ Module 13). The architect may rename it.

---

## 1. Scope and role in APEX

The multi-timeframe (MTF) layer answers three questions for every other module:
1. **What does the higher timeframe look like, as of a bar on which that could actually be known?** This covers structure, the previous HTF candle, HTF levels and HTF zones.
2. **How much can that information be trusted right now?** This covers data quality, freshness, provisional versus confirmed state, and agreement between timeframes.
3. **Is it allowed to move a forecast at all?** The study evidence says HTF *direction* has no measured skill at DOL horizons (section 3, F6-F8). So the MTF layer's main jobs are context, target geometry and honest confidence, not a directional vote.

| APEX module | What this document gives it |
|---|---|
| **M11 MTF** (new; APEX ∞ Module 13) | The timeframe hierarchy and templates, the auto-fit ladder, the safe request patterns, provisional and confirmed state, the MTF data-quality vector q_k, and the agreement statistics m, A, C and n_eff |
| M0 DATA | MTF data-quality flags: collapsed rows (context TF ≤ chart TF), non-standard chart, feed delay, warm-up, partial HTF bars |
| M2 REGIME | The HTF volatility state (which persists) as a regime input. HTF trend labels are display-only |
| M3 BIAS (B) | HTF structure and agreement as **measured** candidates. Zero directional weight until a per-chart significance gate opens |
| M4 DOL (C/D) | HTF levels as candidate targets, the previous-HTF-candle race readout, and the HTF tier as a measured feature |
| M6 FQ (F) | The agreement and coverage factor g = C·A^γ. Disagreement lowers Forecast Quality, never the opposite |
| M8 CAL | Ledger features (HTF bias at issue, agreement class) so each chart measures the MTF claims |
| Signal engine (§13.3) | Proposed: BALANCED needs agreement A ≥ A_min and coverage C ≥ C_min, and FAST does not. Subject to E2's H-BAL verdict; the raw E2 tables show no benefit (F8) |
| Alerts (§18) | HTF candle-close events and HTF structure flips, confirmed only |
| Visual (§17) | The bias table (Timeframe / Bias), an optional "provisional" glyph, optional HTF levels |
| Repaint audit (§19.1) | The failure-mode catalogue in section 6 and the parity tests in section 8 |

### 1.1 Headline evidence: does HTF bias improve target-hit or direction forecasts?

No measured improvement was found, at the 20-120-bar horizons APEX forecasts. Every test that controls for distance (geometry) or for drift finds the HTF direction worth about 0 pp, and several find it harmful when it is used as a hard rule. The evidence, with sample sizes:

| Question | Test | Result | Verdict |
|---|---|---|---|
| Does the HTF swing bias call the next ±1.5 ATR move? | ict_struct B: 8 markets (NQ, GC, EURUSD, ES, RTY, YM, CL, BTC hourly), 30-bar race, against 8 matched random walks [study: ict_struct §1.15, §2.3] | 48.3-52.4% vs random walks 47.8-51.8% | No skill |
| Does choosing the **target side** by the multi-timeframe vote help target hits? | bias_dol A `sidesel.py`: D proxy = 0.5·HTF + 0.3·STF + 0.2·internal bias, gate 0.35, nearest pools ≤ 3 ATR [study: bias_dol §2.7] | First-touch accuracy 0.521-0.564 vs geometry 0.602-0.640; hit within H 0.443-0.679 vs geometry 0.514-0.705 (NQ, GC, EURUSD 1H; S&P, NASDAQ D) | **Worse** than geometry on all 5 |
| Same, with the engine's full legacy D and confidence intervals | bias_dol B2/B2b, 7 datasets with 568-1,430 resolved races each [study: bias_dol §2.7] | Geometry beats legacy D by +3.8 to +8.3 pp; every block-bootstrap 95% CI excludes 0; legacy D's Brier 15.3-24.8% worse | **Worse** (strong) |
| Does an HTF-position feature earn a stable weight in a learned side model? | bias_dol B2 prequential SGD, 7 datasets [study: bias_dol §2.8] | Learned HTF-position weight −0.32 to +0.20 (sign flips by market); the ungated learner is worse than geometry on 6 of 7 | No stable value |
| Does target proximity × HTF structure alignment raise target-hit rates? (spec §20's own example hypothesis) | **E3 H3, pre-registered**, out of sample; pools 0.25-6 ATR, hit within 60 bars; HTF = trading day (1h) or clock hour (5m), completed-bar `[1]` basis [E3 H3, B.3] | ΔBrier vs distance + volatility base +0.26×10⁻⁴ [−0.79, +1.31] (1h, OOS n 99,798) and −1.87×10⁻⁴ [−4.26, +0.45] (5m, OOS n 45,128); aligned-vs-counter coefficient −0.009 (p 0.90) and +0.064 (p 0.34). The raw +3.1 pp aligned gap is explained by distance and side | **No** (pass rule not met) |
| Does a market-structure shift work better with the HTF bias? | ict_struct B [study: ict_struct §0.4] | 50.0% with (n 2,031) vs 48.7% against (n 1,979) | No |
| Does an efficient HTF trend help the with-trend side? | quant_regime B, ER10 on completed HTF blocks, 5 timeframe pairs [study: quant_regime §0.2] | −2.4 to +4.1 pp, none beyond 2σ of its null | No |
| Does agreement of D, 4H and 1H help? | R7-T2 / T2b (exploratory): 5 CME futures 1H (n decided 4,563, 54 weeks) and BTC 1H 2019-2025 (n 8,332, 313 weeks) | All-three-agree excess over the drift baseline: CME −4.3 pp [−8.2, −0.6]; BTC +1.3 pp [−0.7, +3.6]. The sign flips with the market | No reliable effect |

**What this means for APEX.** HTF direction is never a vote with a fixed weight. HTF data still matters for three honest jobs: (1) target geometry (previous-HTF-candle levels and their first-passage race, F9; which-first is right 70-81% of the time across 17 dataset/reference combinations and 75-82% at the open of 4-bar periods, and it is calibrated); (2) the volatility state (F7, which persists); and (3) confidence, so that disagreement or missing HTF data lowers Forecast Quality (F8, F14). A directional HTF term may be learned per chart only behind a significance gate (MTF-E1). Time-series momentum is real at 1-12 months (Moskowitz, Ooi & Pedersen 2012 [study-verified]), which is a different horizon from the one APEX forecasts.

---

## 2. Classification table

E = established mechanics or exchange/platform documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests.

| Concept | E/A/D/C | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Timeframe hierarchy (execution / confirmation / primary context / HTF structure) | D | none (convention) | yes | A design convention. The specific ratios are practitioner habit, not tested law |
| Mode templates (Scalping, Day Trading, Swing, Custom) | D | none | yes | "Starting templates, not universal laws" (spec §11) |
| Auto-fit timeframe ladder (never below the chart) | E | strong (platform rule) | yes | Prevents lower-TF requests and collapsed rows on high chart TFs |
| Confirmed HTF read: `expr[1]` + `lookahead_on` | E | strong | yes | The documented non-repainting pattern [docs: other_timeframes_and_data.md:1398] |
| HTF-close fresh read (`barstate.isconfirmed and time_close == time_close(tf)`) | E | strong (mechanism) / weak (validation: logical review only, never executed) | yes | Removes one HTF bar of staleness without repainting [study: pine_eng §1.20, §5] |
| Provisional (developing) HTF value | E | strong | yes | Legitimate as a labelled display. Never feeds confirmed signals or alerts |
| `request.security()` below the chart TF | E | strong (documented failure) | yes, but excluded | Returns one intrabar; first-intrabar logic works only on history [docs: repainting.md:192-200] |
| `request.security_lower_tf()` intrabar arrays | E | strong (mechanics) | partial | The sanctioned LTF route. History is capped by the intrabar limit; it is not tick reconstruction |
| HTF structure bias as a direction forecast | C | strong (null) | yes | 48.3-52.4% on 8 markets, the same as random walks [study: ict_struct §1.15] |
| HTF trend regime (efficiency on HTF blocks) as a side predictor | C | moderate (null) | yes | No family clears 2σ against its null [study: quant_regime §0.2] |
| MTF agreement (all timeframes aligned) as a direction forecast | C | weak (null; exploratory) | yes | All-three-agree −4.3 pp [−8.2, −0.6] vs drift on CME, +1.3 pp [−0.7, +3.6] on BTC: the sign flips [R7-T2, T2b] |
| Proximity × HTF alignment as a target-hit improver | C | moderate (pre-registered null) | yes | OOS ΔBrier CIs include 0 on 1h and 5m; aligned-vs-counter p 0.90 / 0.34 [E3 H3] |
| HTF bias as the target-side chooser (the v2 draw vector D) | C | strong (negative) | yes | Costs 3.8-8.3 pp of first-touch accuracy against geometry [study: bias_dol §2.7] |
| Disagreement lowers confidence (abstention rule) | D | none for accuracy; principle from spec | yes | An honesty rule; it must be tested as calibration, not sold as edge |
| Agreement aggregation with correlation correction (n_eff) | A | strong (statistics) / weak for the measured ρ values (exploratory, one asset group) | yes | Nested timeframes are correlated: 3 timeframes are worth about 2.0-2.2 signals [R7-T3]; week-block 95% CI of n_eff 2.04-2.40 (equal weights), from only 38 D-state changes [R10] |
| Previous-HTF-candle race (P prior high first / low first / neither) | A | strong (geometry) / moderate (calibration) | yes | Which-first 70-82%, calibrated; P(decided) needs a per-TF calibration [study: bias_dol §2.9] |
| Close-location (CLV) follow-through base rate (Taylor / Raschke) | A | moderate | yes | Prior high exceeded 75-89% after CLV ≥ 0.8; next close up only 43-57% [study: bias_dol §2.10] |
| Elapsed fraction of the HTF bar (volatility clock) | A | moderate | yes | Late-period "neither" is under-predicted 0.03 vs 0.16-0.24 [study: bias_dol §2.9] |
| HTF levels as DOL candidates (PDH/PWH, HTF swings) | E (levels exist) / D (as magnets) | weak for tier beyond distance | yes | External and confluence lifts negative, not Holm-significant (0.07, 0.11) [study: calib_ml]; the level-type hierarchy is slightly worse on 1h OOS (raw CI excludes 0, Holm p 0.10) and adds nothing on 5m [E3 H6] |
| HTF FVG / zone context | D | weak / C as targets | yes | FVG reach ≈ a random level at the same distance (study headline); untouched opposing FVGs cut reach 2-3 pp |
| HTF candle-close events (close-through, sweep-and-reject / CRT) | D | none as forecasts (class lift ≈ 0) | yes | Useful as alert events carrying their measured lift [study: bias_dol BIAS-7] |
| HTF volatility state | A | strong (persistence 0.49-0.80) | yes | The HTF property that does persist [study: quant_regime §0.1] |
| Leak magnitude from an unshifted HTF read | A | moderate | yes | +10 pp for a fast feature (daily candle direction); +1.1 to +2.2 pp for a slow structure state [study: pine_eng §2.2; R7-T2b] |
| Dataset starting-point variation | E | strong | yes | Path-dependent HTF state differs by plan and reload [docs: repainting.md:268-297] |
| Session, DST and anchor alignment of HTF bars | E | strong | yes | Exchange day vs midnight vs RTH changes every "previous day" number |

---

## 3. Features

### F1 · Timeframe hierarchy, mode templates and the auto-fit ladder
- **Classification:** D (hierarchy and ratios); E (the no-lower-TF rule). Evidence grade: none for the ratios, strong for the platform rule.
- **Definition:** Four roles, from slowest to fastest:
  - **HTF structure** (H): the slowest timeframe used. It gives the large-scale swing structure, the weekly or daily dealing range and the outer liquidity.
  - **Primary context** (P): the timeframe whose previous candle and structure frame the current trading period.
  - **Confirmation** (K): the timeframe on which a setup's structure must be confirmed (for example a close through a level).
  - **Execution** (X): always the chart timeframe. Signals and markers live here.

  Templates (spec §11 suggested defaults; the v2 engine already ships the first three, lines 60-82):

  | Mode | HTF structure (H) | Primary context (P) | Confirmation (K) | Execution (X) |
  |---|---|---|---|---|
  | Scalping | 1H | 15m | 5m | chart (≤ 5m intended) |
  | Day Trading (default) | D | 4H | 1H | chart (≤ 1H intended) |
  | Swing | W | D | 4H | chart (≤ 4H intended) |
  | Custom | user (default 4H) | user (default 1H) | user (default 15m) | chart |

  The v2 table labels the rows HTF / STF / EXE and calls 1H the "execution" TF in Day mode. Under the spec, the chart is the execution TF, so the v2 EXE row is the spec's confirmation row. Rename the rows "HTF structure / Primary context / Confirmation", and keep D / 4H / 1H in the Day default, as the reference screenshot shows (workspace inspection item C9).
- **Market mechanism:** Different participants act on different horizons, so the same price path contains structure at several scales. This is a description of heterogeneous horizons. It is **not** evidence that higher-timeframe structure predicts lower-timeframe direction (F6-F8 test that and find nothing).
- **Mathematical implementation:**
  - Let sec(·) = `timeframe.in_seconds(·)`, c = the chart TF, and the ladder 𝓛 = [1, 3, 5, 15, 30, 60, 120, 240, D, W, M] (minutes, then calendar units).
  - next(x) = the smallest element of 𝓛 with sec > sec(x).
  - **Auto-fit**, given a template (t_K < t_P < t_H):
    - K_eff = t_K if sec(t_K) > sec(c), else next(c);
    - P_eff = t_P if sec(t_P) > sec(K_eff), else next(K_eff);
    - H_eff = t_H if sec(t_H) > sec(P_eff), else next(P_eff);
    - when next() runs past M, that row is **unavailable**: its data-quality weight q_k = 0 and it shows "n/a".
  - So the effective rows are strictly increasing and every row is strictly above the chart. A row is never requested below the chart, and two rows never collapse onto the same TF (v2's `f_tfSafe`, line 564, returns the *chart* TF instead, which mislabels the row; that is the overhaul's TE2 / struct-F3 defect and the `tfWarn` warning at line 1017).
  - **Shift flag:** `shifted_k = TF_eff,k ≠ t_k`. The row label shows the effective TF, and the tooltip says "shifted up from 4H because the chart is 4H".
  - **Bars per HTF bar:** r_k = sec(TF_eff,k)/sec(c). This is a wall-clock ratio and is wrong for session instruments (a CME "D" bar holds 23 one-hour bars; a US stock RTH day holds 7). Where precision matters (remaining bars in a period, elapsed fraction), count chart bars since `timeframe.change(tf)`, as BIAS-3 does with n0/n1 [study: bias_dol BIAS-3].
  - Defaults: the spec's templates. Justification: they are the user's existing settings and the spec's suggestions. I found no evidence that any other ratio is better. A factor of about 4-6 between rows is a common practitioner habit (the "triple screen" convention is usually quoted at a factor of 5 [unverified]).
  - **Knowable at:** compile time for the templates; the first bar for the ladder (all inputs are simple).
- **Required data:** chart timeframe, the mode input, and the custom timeframe inputs.
- **Pine v6 availability:** feasible, with no request. `timeframe.in_seconds()` returns a simple int and `timeframe.from_seconds()` a simple string [docs: reference/timeframe.md:132-190]. The early DOL engine already has a working ladder (`f_ladder`, `f_clampTf`, legacy `DOL_Engine_early.pine` 731-735, 852-873).
- **Proxy limitations:** none; this is configuration. The "intended chart TF" is advice: the user may load the indicator on any chart.
- **Useful when:** always. It makes the indicator usable on any chart timeframe without warnings or mislabelled rows.
- **Fails when:**
  - the chart TF is at or above the monthly (every row is unavailable; the module returns q = 0 and M3/M6 treat MTF as missing);
  - a custom template is non-monotonic (sort it, or reject it with a visible notice);
  - on tick, range or Renko charts, where `timeframe.in_seconds()` does not describe bar duration (treat as non-standard; F14).
- **Validation experiment:**
  - H0: for every chart TF in {1m, 3m, 5m, 15m, 30m, 1H, 2H, 4H, D, W} × every mode, the effective rows are strictly increasing and strictly above the chart, and no request uses a TF below the chart.
  - Outcome: a pass/fail unit test in the PineTS harness (MV) plus a static grep of every `request.*` call.
  - Sample: 10 chart TFs × 4 modes × 3 symbols (ES, EURUSD, BTCUSD).
  - Horizon: n/a. Baseline: v2's `f_tfSafe` behaviour (expected to fail on 4H/D charts in Day mode).
  - Metric: count of violations. Test: exact. Pass: 0 violations.
- **Existing evidence:** v2 defect TE2 / struct-F3 (overhaul round 1 findings, workspace inspection P23 and C9). No study tested alternative ratios.
- **APEX recommendation:** **INCLUDE-CORE** (M11). Keep the spec templates, the auto-fit ladder from the early engine, and the renamed rows. Redundancy: none.
- **Sources:** spec §11; `baseline_v2.pine` 60-82, 564, 1017; legacy `DOL_Engine_early.pine` 731-735, 852-873; [docs: reference/timeframe.md]; workspace inspection (`apex/research/WORKSPACE_INSPECTION.md` P23, C9).

### F2 · The confirmed HTF read (`expr[1]` + `lookahead_on`)
- **Classification:** E; strong.
- **Definition:** For a higher timeframe τ ≥ chart, `request.security(sym, τ, X[1], lookahead = barmerge.lookahead_on)` returns, on every chart bar inside HTF bar k, the value X_{k−1} of the last **completed** HTF bar. It behaves the same on historical and realtime bars.
- **Market mechanism:** Not a market mechanism. It is the platform rule that makes "what was knowable" equal on history and in real time.
- **Mathematical implementation:**
  - Let HTF bar k span chart bars [s_k, e_k], and let X_k be the expression's value at the close of HTF bar k. The four request variants map as follows ([docs: other_timeframes_and_data.md:192-249, 1392-1453] and [docs: repainting.md:136-220]):

    | Variant | Historical chart bars s_k … e_k | Realtime chart bars in HTF bar k | Repaints? | Leaks? |
    |---|---|---|---|---|
    | `X[1]`, `lookahead_on` (**safe**) | X_{k−1} on all of them | X_{k−1} | no | no |
    | `X`, `lookahead_off` (default) | X_{k−1} until the bar that closes period k, which shows X_k ("a new historical value at the *end* of each HTF period") | the developing, unconfirmed X_k on every tick | **yes** (after reload) | no |
    | `X`, `lookahead_on` | X_k on all of them, i.e. the final value **before it exists** | developing X_k | yes | **yes (future leak)** |
    | `X[1]`, `lookahead_off` (legacy XAUUSD 360-364) | X_{k−2} until the closing bar of period k, then X_{k−1} (derived) | X_{k−1} from the first bar of k (derived) | yes: history is one HTF bar staler than realtime | no |

    The last row is my derivation from the documented semantics (a lookahead_off historical value appears at the period's end; realtime returns the expression evaluated on the developing bar). It needs a Bar Replay or PineTS check (section 8, MTF-E3). Atlas 10 already notes the extra HTF bar of lag in that legacy pattern.
  - **Pine pattern** (the official wrapper; the manual notes that "The `[1]` offset to the series and the use of `lookahead = barmerge.lookahead_on` are interdependent. *Neither* can be removed" [docs: repainting.md:184-190]):
    ```pine
    noRepaintSecurity(symbol, timeframe, expression) =>
        request.security(symbol, timeframe, expression[1], lookahead = barmerge.lookahead_on)
    ```
  - **Tuples.** That wrapper cannot take a tuple [docs: repainting.md:190]. Put the offset inside a function that returns the tuple, as v2 does: `f_structure` returns `[bias[1], ibias[1], …]` (line 782) and `f_htfFvg` returns `[dir[1], top[1], …]` (line 796), each called inside one `request.security(..., lookahead_on)` (lines 923-925, 939).
  - **Timeframe safety.** Use F1's effective TF. The manual's own example raises a runtime error when the requested TF is below the chart [docs: other_timeframes_and_data.md:557-575]; APEX shifts the row up instead.
  - **Staleness cost.** The final state of HTF bar k first appears at s_{k+1}. When the market is closed (evenings, weekends), the table lags one HTF candle [study: pine_eng §1.1]. F3 removes this.
  - **Knowable at:** X_{k−1} at chart bar s_k; the value is constant through e_k.
- **Required data:** the chart symbol at the HTF (or a reference symbol, document 15).
- **Pine v6 availability:** feasible. Cost: one unique request per (symbol, TF, lookahead) context. Limits: 40 unique `request.*` calls (64 on Ultimate) and 127 tuple elements across all calls [docs: writing_scripts/limitations.md:202-306]. v2 uses 6 requests with 52 tuple elements [study: pine_eng §1.7]. The Pine Screener allows at most 5 requests [study: pine_eng §1.22, TradingView help via search summary].
- **Proxy limitations:** none for the chart symbol. It inherits the chart's modifiers through `syminfo.tickerid`: session, adjustment, and also Heikin Ashi or other non-standard types [study: pine_eng §1.12] (F14).
- **Useful when:** for every HTF value that drives confirmed logic: structure, previous-candle levels, HTF zones and HTF volatility.
- **Fails when:**
  - the offset is placed outside the request (`request.security(...)[1]` shifts by one *chart* bar, not one HTF bar; section 6.1, FM5);
  - the requested expression contains `barstate.isconfirmed`, which "will not work when used in a `request.security()` call" [docs: concepts/bar_states.md:102];
  - the HTF dataset's start differs between loads, so path-dependent HTF state differs (FM9).
- **Validation experiment:**
  - H0: on 3 symbols × 4 chart TFs, the confirmed outputs (structure state, HTF levels, signals) of a full historical run equal those of a stepwise run that feeds bars one at a time (PineTS prefix runs and Bar Replay "Forward").
  - Outcome: count of bars whose confirmed outputs differ. Sample: 2,000 bars per configuration. Baseline: a deliberately leaked build (`X`, `lookahead_on`), which must differ.
  - Metric: mismatch count. Test: exact. Pass: 0 mismatches for the safe build; more than 0 for the leaked build (the test has power).
- **Existing evidence:**
  - Every v2 MTF read already uses the pattern (lines 782, 796, 923-925, 939, 981) [study: pine_eng §0.1].
  - **Size of the error it prevents.** On 6 CME futures (1H, about 1 year, about 33k signals), a daily candle-direction read that leaks the current day lifts a 1-ATR/10-bar first-touch win rate from **49.6% to 59.5%** (range 0.586-0.608) [study: pine_eng §2.2].
  - **[R7-T2] Leak size depends on how fast the HTF value changes.** For a slow structure state (D bias changes about 0.14 times per 100 chart bars, 4H bias 1.08 times), the leaked read moved a ±1.5 ATR / 30-bar race only from 49.3% to 50.3% (D) and from 47.4% to 49.0% (4H), n ≈ 4,350-4,560 decided races on 5 CME futures. **[R7-T2b]** The leak gain (leaked minus safe excess over drift) is +1.1 pp [+0.3, +1.8] (D) and +1.7 pp [+0.9, +2.4] (4H) on CME (week-block bootstrap, 54 weeks), and +2.1 pp [+1.5, +2.7] and +2.2 pp [+1.8, +2.5] on BTC 1H (n 8,332, 313 weeks). It is real but small. A leak in a slow feature is therefore nearly invisible in performance numbers. It cannot be caught by "the results look too good"; only the structural test above catches it.
- **APEX recommendation:** **INCLUDE-CORE** (M11, all modules that read HTF data). This is the only pattern allowed for confirmed HTF values. Redundancy: F3 refines it on the HTF-closing bar only.
- **Sources:** [docs: other_timeframes_and_data.md:192-249, 527-578, 1378-1453]; [docs: repainting.md:136-220]; [docs: concepts/bar_states.md:88-102]; [docs: writing_scripts/limitations.md:202-306]; [study: pine_eng §1.1, §1.7, §2.2]; `baseline_v2.pine` 707-796, 923-939; legacy `XAUUSD_Fast_Balanced_Pro.pine` 360-364.

### F3 · The HTF-close fresh read
- **Classification:** E; strong (mechanism), weak (validation: a logical review only; never executed in Bar Replay or PineTS).
- **Definition:** On the one chart bar that closes HTF bar k, read the unshifted value X_k (which is final there) instead of the stale X_{k−1}. On every other bar, keep the safe `[1]` value.
- **Market mechanism:** none; it removes one HTF bar of avoidable staleness, which matters most at weekends and overnight (the table otherwise shows Friday's daily state until the Monday open).
- **Mathematical implementation:**
  ```pine
  [xPrev, xNow] = request.security(syminfo.tickerid, tfEff, [x[1], x], lookahead = barmerge.lookahead_on)
  bool  htfCloses = barstate.isconfirmed and time_close == time_close(tfEff)
  float xUse      = htfCloses ? xNow : xPrev
  ```
  - On historical bars, `lookahead_on` without an offset returns the HTF bar's final value on every chart bar of that period. Reading it **only** on the chart bar whose close equals the HTF close is legitimate, because the HTF bar is complete there [study: pine_eng §5].
  - In realtime, the closing tick of that chart bar carries the final HTF value. Non-closing ticks keep `xPrev`, so nothing flickers.
  - `time_close(timeframe)` "Returns the closing UNIX timestamp for the specified timeframe" of the bar containing the current chart bar [docs: reference/time.md:378-392]. The `==` test is false on `na`, so holidays, early closes and data gaps fall back to `[1]` (fail-closed).
  - Tuple cost: one extra element per value (v2's struct-F2 patch takes the total from 52 to 58 of 127).
  - **Knowable at:** the confirmed close of chart bar e_k.
- **Required data:** as F2.
- **Pine v6 availability:** feasible; the same request context, with no extra unique call.
- **Proxy limitations:**
  - **Residual realtime race.** The manual says the chart feed and requested feeds "are managed by *independent*, concurrent processes", so "in some *rare* cases" requested values can fall out of sync on a realtime bar [docs: other_timeframes_and_data.md:492-494]. On the closing tick, the requested HTF value could therefore lag the chart by a tick. The fallback design makes the worst case "stale by one HTF bar", not "leaked".
  - On tick, range and other price-based charts, `time_close` is `na` on the latest realtime bar [docs: reference/time.md:380], so the fresh read never fires there (correct fail-closed behaviour).
- **Useful when:** for the bias table and every HTF state on the closing bar of the session or week; on daily and weekly charts with a W/M context.
- **Fails when:** the chart's last bar of a period does not close exactly at the HTF close (irregular sessions, shortened holiday sessions, or a chart session that differs from the requested symbol's). It then falls back to F2, which is safe.
- **Validation experiment (MTF-E3):**
  - H0: the fresh-read build and the `[1]` build agree on every bar except the HTF-closing bars, and the fresh-read build shows **no** historical-vs-stepwise mismatch.
  - Sample: ES, EURUSD, BTCUSD × chart 15m/1H × HTF D/W, 2,000 bars each, PineTS prefix runs plus a manual Bar Replay check on TradingView.
  - Metric: mismatches; median staleness (bars between the HTF close and the first bar showing the new state).
  - Pass: 0 mismatches, and staleness falls from one HTF bar to 0 on closing bars.
- **Existing evidence:** overhaul findings rp-bias-done and struct-F2 (P1); validated logically by the pine_eng researcher B (three points, including the na fallback) [study: pine_eng §5]. Not yet executed in Bar Replay.
- **APEX recommendation:** **INCLUDE-CORE** (M11), for state values (bias, HTF levels, previous-candle class). Redundancy: a refinement of F2, not a separate signal.
- **Sources:** [study: pine_eng §1.1, §1.20, §5]; [docs: reference/time.md:378-411]; [docs: other_timeframes_and_data.md:473-498]; overhaul journal (rp-bias-done, struct-F2).

### F4 · Provisional (developing) HTF context
- **Classification:** E; strong.
- **Definition:** The state of the **current, unfinished** HTF bar: its running high and low, its close so far, the structure state it would have if it closed now, and whether it has taken the previous HTF bar's high or low.
- **Market mechanism:** Traders watch the developing daily or 4H candle (for example "today has already taken PDH"). That information is real and current, but it is not final.
- **Mathematical implementation:**
  - **Preferred: build it from chart bars** (no request, exact TradingView boundaries). On `timeframe.change(tf)` start a new running candle (O_0 = open, H_0 = high, L_0 = low); afterwards H_0 = max(H_0, high), L_0 = min(L_0, low), C_0 = close. The flags tookPrevHigh = H_0 > H_1 and tookPrevLow = L_0 < L_1 use the previous candle's exact values. BIAS-3's `f_candleTrack` is a complete spec [study: bias_dol BIAS-3].
  - **Provisional structure** (the state the HTF swing logic would have now) needs the developing HTF bar inside the requested function, i.e. `request.security(sym, tf, f_structure(len), lookahead = barmerge.lookahead_off)` **without** an offset. That is a second request context (one more unique call), and it repaints by construction.
  - **Labelling rule:** every provisional value carries the tag `PROV` (or a hollow glyph) and is excluded from scores, signals, alerts and the ledger. The confirmed value (F2/F3) is what everything else uses.
  - **Knowable at:** every tick (that is the point). It becomes confirmed only at the HTF close, through F3.
- **Required data:** chart OHLC (chart-built version); an extra request for provisional structure.
- **Pine v6 availability:** feasible. Chart-built: O(1) per bar, `timeframe.change()` [docs: reference/timeframe.md:109-130]. Provisional structure: +1 request.
- **Proxy limitations:** the chart-built candle equals the HTF candle only when the chart's session equals the HTF dataset's session. For stocks, D bars come from the end-of-day feed, which "do[es] not contain information from *extended hours*", and EOD highs may not match any intraday high [docs: other_timeframes_and_data.md:477-488]. On an extended-hours chart the chart-built "day" includes pre-market and the requested D bar does not. APEX should state which one a level comes from.
- **Useful when:** for display and for the live "neither side taken yet" check of F9.
- **Fails when:** used in confirmed logic or alerts. That is the classic repaint: the manual lists "scripts using `request.security()` when it behaves differently on realtime bars" among the potentially misleading cases [docs: repainting.md:16].
- **Validation experiment:**
  - H0: no confirmed output (signal, score, alert, ledger record) changes when the provisional request is removed from the build.
  - Outcome: diff of confirmed outputs between the two builds. Sample: 3 symbols × 3 TFs. Pass: 0 differences.
- **Existing evidence:** v2 already tracks running period extremes for PDH/PDL/PWH/PWL on chart bars (`f_rangeTrack` 807-833; calls at lines 945-946).
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M11 display; off by default), chart-built only. Provisional *structure* through an extra request: **RESEARCH-ONLY** (it adds a request and a repainting value for little benefit). Redundancy: F9 uses the same running candle.
- **Sources:** [docs: repainting.md:5-26, 136-190]; [docs: other_timeframes_and_data.md:473-498]; [study: bias_dol BIAS-3]; `baseline_v2.pine` 807-833, 945-946.

### F5 · Lower-timeframe intrabar data (`request.security_lower_tf`)
- **Classification:** E; strong for the mechanics. Its *uses* range from A (realised variance) to C (aggressor-volume proxies).
- **Definition:** An array of the expression's values on every available lower-timeframe bar inside the current chart bar, ordered by time [docs: other_timeframes_and_data.md:1024-1097]. The rule "never request below the chart TF" applies to `request.security()`. `request.security_lower_tf()` is the documented exception for intrabar data.
- **Market mechanism:** OHLC hides the intrabar path. Intrabars recover part of it: which extreme came first, how variance was distributed, and where volume traded.
- **Mathematical implementation:** three sanctioned uses.
  1. **Same-bar double-touch resolution** (which of two levels a bar touched first). Default rule: the candle-colour rule (bull bar = O-L-H-C). Optional: when a bar touches both, read `request.security_lower_tf(tkr, timeframe.from_seconds(math.max(60, int(timeframe.in_seconds() / 10))), [high, low], ignore_invalid_timeframe = true)` and take the first intrabar that breaches each level [study: pine_eng PENG-9].
     - *R10 correction:* the first draft passed `timeframe.in_seconds() / 10` straight into `timeframe.from_seconds()`. In v6 an `int / int` division that does not divide evenly returns a fractional value [docs: language/operators.md:57; migration_guides/to_pine_version_6.md:330-357], and `timeframe.from_seconds()` takes an `int` [docs: reference/timeframe.md:143]. The manual's own examples wrap the division in `int()` or `math.ceil()` [docs: concepts/other_timeframes_and_data.md:592, 1116]. The `math.max(60, …)` floor keeps the request out of seconds timeframes (valid only at 1, 5, 10, 15, 30 and 45 S [docs: concepts/timeframes.md:30]). A count with no exact timeframe is rounded up to the next valid one [docs: reference/timeframe.md:149]. With the floor, a 1H chart requests 360 s ("6"); a 15m chart requests 90 s, which becomes "2" (2 minutes). The exact string returned for large counts (e.g. a D chart's 8,640 s) should be checked in MV.
  2. **Realised variance:** RV_t = Σ_i r_{t,i}², with r_{t,i} the log return of intrabar i. This is a better variance estimate than the bar's range alone (realised-variance literature [unverified in this session]; atlas 09 covers estimators).
  3. **Intrabar volume distribution** for volume-at-price approximations, as v2 line 982 does (1H intrabars on charts above 1H). Label it a proxy: bar volume is spread across the intrabar's range, not traded at known prices.
  - **Coverage arithmetic.** The intrabar cap is 100k bars (Basic to Premium), 125k (Expert), 200k (Ultimate) [docs: writing_scripts/limitations.md:261-271]. Chart bars covered ≈ cap / (intrabars per chart bar):

    | Chart TF / LTF | Intrabars per bar | Chart bars covered at 100k |
    |---|---|---|
    | 5m / 1m | 5 | 20,000 |
    | 15m / 1m | 15 | 6,666 |
    | 1H / 1m | 60 | 1,666 |
    | 1H / 5m | 12 | 8,333 |
    | 4H / 15m | 16 | 6,250 |
    | D (23-hour futures session) / 60m | 23 | 4,347 |
    | D (23-hour session) / 5m | 276 | 362 |
    | any chart / chart ÷ 10 (use 1 above; R10) | about 10 | about 10,000 |

  - On bars without intrabar data the function returns an **empty array** [docs: other_timeframes_and_data.md:1094]. Every use must check `array.size() > 0` and fall back to the OHLC rule, setting a data-quality flag.
  - **Knowable at:** the chart bar's confirmed close (use only on confirmed bars).
- **Required data:** lower-TF data from the same provider.
- **Pine v6 availability:** partial. The function returns arrays and costs one unique request. It accepts a timeframe "lower than or equal to the chart's timeframe"; with `ignore_invalid_timeframe = true` it returns `na` instead of a runtime error when the chart's timeframe is smaller than the requested one [docs: reference/request.md:284-320]. A requested TF equal to the chart returns one element per bar, which is useless here, so APEX requests at most chart/10 (floor 1 minute).
- **Proxy limitations:**
  - **Not tick reconstruction.** One-minute intrabars are still bars; the order inside a 1-minute bar is unknown. The pine_eng test excluded the 3.9% (5m) to 0.5% (15m) of bars where both extremes printed in the same 1-minute bar [study: pine_eng §2.1].
  - **Realtime may still repaint slightly.** "It's still possible in some cases for minor repainting to occur due to data differences from the provider" [docs: other_timeframes_and_data.md:1503].
  - Intrabar "buy/sell volume" from candle colour is a proxy, never order flow (atlas on microstructure; spec §7).
- **Useful when:** resolving ambiguous same-bar races in the ledger; variance estimation; volume-profile approximations on HTF charts.
- **Fails when:**
  - history is short (1H chart with 1-minute intrabars covers only about 1,666 bars at the 100k cap);
  - the requested TF is higher than the chart (returns `na` with `ignore_invalid_timeframe = true`, a runtime error without it); on a 1-minute chart there is no lower minute timeframe at all;
  - spreads: "spreads … do not always return reliable data with this function" [docs: reference/request.md:308];
  - `request.security()` is used instead: on realtime bars it returns the last intrabar regardless of `lookahead`, and first-intrabar logic "will only work on historical bars" [docs: repainting.md:192-200; other_timeframes_and_data.md:1455-1475].
- **Validation experiment (MTF-E7):**
  - H1: on bars where both target and stop are touched, LTF resolution orders the touches correctly more often than the candle-colour rule.
  - Outcome: agreement with 1-minute ground truth on CME 5m/15m/1H. Sample: the pine_eng dataset (6 CME futures, Jan-Apr 2026). Baseline: the colour rule (88.1% right on which extreme came first).
  - Metric: accuracy on ambiguous races, plus coverage (% of chart bars with a non-empty array). Test: McNemar on paired races.
  - Pass: accuracy gain ≥ 3 pp with McNemar p < 0.01, **and** coverage ≥ 80% of the ledger's window. Otherwise keep the colour rule.
- **Existing evidence:** colour rule 88.1% vs TradingView's open-proximity rule 80.6% on 5m (n 97,230 bars); the colour rule is best or tied in 14 of 15 race configurations [study: pine_eng §2.1].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M8 CAL ledger resolution; M1 NORM variance; off by default). Never use `request.security()` below the chart (**EXCLUDE**). Redundancy: realised variance overlaps the ATR/range estimators of atlas 09; use one estimator per chart, chosen by out-of-sample score.
- **Sources:** [docs: other_timeframes_and_data.md:579-614, 1024-1170, 1455-1505]; [docs: repainting.md:192-200]; [docs: reference/request.md:284-320]; [docs: writing_scripts/limitations.md:261-271]; [study: pine_eng §2.1, PENG-9]; `baseline_v2.pine` 981-1015.

### F6 · HTF structure bias (swing and internal)
- **Classification:** D as context; C as a direction forecast at DOL horizons. Evidence grade: strong (null).
- **Definition:** The swing state of each HTF row from confirmed pivots: bullish after a body close above the last confirmed swing high (BOS), bearish after a close below the last confirmed swing low, with the swing CHoCH requiring a close through the protected extreme (v2 `f_structure`, lines 708-782).
- **Market mechanism:** Trend structure summarises where recent auctions found acceptance. Time-series momentum exists at 1-12 months (Moskowitz, Ooi & Pedersen 2012 [study-verified]). The DOL question, though, is the next 20-120 chart bars, where the evidence is null.
- **Mathematical implementation:**
  - s_k ∈ {−1, 0, +1} from `f_structure(p)` evaluated inside the F2/F3 request for TF_eff,k; pivot strength p = 3 (v2 `biasLen`).
  - Pivots are strict on both sides and usable p HTF bars after the pivot plus the `[1]` shift: about 4 days on D and 16 hours on 4H [study: ict_struct §1.14]. Tie-safe pivots (ICTS-9, "leftmost wins") belong to atlas doc 04.
  - **Knowable at:** the first chart bar of the HTF bar after the one in which the break closed (F2), or that break bar's own close (F3).
  - **Use in APEX:** the display value of the bias table, a ledger feature, and an input to the agreement statistics of F8. Directional weight β = 0 by default (F8).
- **Required data:** HTF OHLC of the chart symbol.
- **Pine v6 availability:** feasible; one request per row (v2 already does this, lines 923-925).
- **Proxy limitations:** pivot definitions are discretionary (p, ties, body vs wick close). The structure label is a deterministic function of past prices, not a measure of "institutional order flow".
- **Useful when:** describing context ("D bullish, 4H bearish") and choosing which HTF extreme is the weak (target) and which the protected (invalidation) one (ICTS-4, a semantic fix, not edge).
- **Fails when:** treated as a forecast. Also at regime turns, where the HTF state lags by construction (D changed about 0.14 times per 100 one-hour bars in R7-T3, i.e. about once every 30 sessions).
- **Validation experiment (MTF-E1, shared with F7/F8):**
  - H1: adding the HTF bias (and F7/F8 terms) to the zero-drift, horizon-conditioned geometric side race improves out-of-sample log-loss of "best buy-side target before best sell-side target".
  - Outcome: the BIAS-1 side trial (first touch of the finalists within H). Sample: ES, NQ, GC, EURUSD, BTCUSD at 15m and 1H, prequential.
  - Horizon: H = 30 (intraday), 10 (daily). Baseline: geometry p_geo = f_raceH conditional form with μ = 0.
  - Metric: ΔLL per trial, Brier skill. Test: one-sided lower bound with design effect 2 for overlapping trials (BIAS-1 gate).
  - Pass: lower bound > 0 on at least 3 of 5 symbols with the same sign in both halves. Expected from the studies: fail.
- **Existing evidence:**
  - HTF swing bias called the first-touched side of close ± 1.5 ATR within 30 bars **48.3-52.4%** on 8 markets (NQ, GC, EURUSD, ES, RTY, YM, CL, BTC hourly); 8 matched random walks scored 47.8-51.8% [study: ict_struct §1.15, §2.3].
  - Researcher A's 3-market test: 0.508 / 0.524 / 0.515 (NQ / gold / EURUSD) vs random walks 0.49-0.52 [study: ict_struct §2.2].
  - The learned HTF-position weight changed sign across 7 datasets (−0.32 to +0.20) [study: bias_dol §2.8].
  - ICT's MSS split by HTF bias: with 50.0% (n 2,031), against 48.7% (n 1,979) [study: ict_struct §0.4].
  - An open-source multi-timeframe SMC rule set (D1 → H1 → M5; 5 instruments 2015-2025): walk-forward pooled E[R] −0.329R (95% CI −0.416 to −0.228); 0 of 42 configurations survive BH-FDR [study: ict_struct S4c, README read by B].
  - **[R7-T2]** 5 CME futures, 1H, ±1.5 ATR within 30 bars, sampled every 6 bars (n decided 4,330-4,563): D bias 49.3% (drift-matched baseline 50.3%), 4H 47.4% (50.2%), 1H 48.8% (50.1%). Sign of the 30-bar forward change: D 51.9% (51.8%), 4H 45.9% (51.1%), 1H 47.3% (50.4%). The first pass quoted standard errors of ±1.3 pp from n/3; that understates the uncertainty, because the HTF state persists for weeks and nearby races share the same regime.
  - **[R7-T2b]** Week-block bootstrap (blocks = calendar weeks shared by all 5 symbols, 2,000 draws), excess over the drift baseline: D −1.0 pp [−3.9, +1.9], 4H −2.8 [−5.0, −0.4], 1H −1.3 [−3.7, +1.3]. **BTC 1H 2019-01 → 2025-01** (n decided 8,268-8,332, 313 weeks; D = UTC day): D +0.7 [−0.8, +2.1], 4H +1.5 [+0.1, +3.0], 1H −0.8 [−2.2, +0.7]. The 4H cell is negative on CME and positive on BTC, each barely excluding 0. *R10 correction:* across the 10 directional cells of both datasets (1H, 4H, D, vote, all-agree × CME, BTC), **three** CIs just exclude 0, not two: CME 4H (−), CME all-agree (−) and BTC 4H (+). R10 re-ran T2b with the same seed and computed two-sided week-block bootstrap p-values: 0.023, 0.025 and 0.038. Holm over the 10 cells gives a smallest adjusted p of **0.23** (`r10_r7/out_r10_mtf_holm.txt`). Sign flips between markets at this level are what noise plus market-specific drift looks like.
  - **[E3 H3]** (pre-registered, out of sample; see section 1.1): HTF structure alignment adds nothing to target-hit models once distance and volatility are in (ΔBrier CIs include 0 on 1h and 5m; p 0.90 / 0.34 for aligned vs counter). The secondary HTF definition (HTF close vs HTF EMA20) was borderline on 1h only (ΔBrier +4.65×10⁻⁴ [−0.04, +9.22], p = 0.050) and is not multiplicity-protected.
  - Weak, post-hoc hints worth measuring only: displacement leaving an FVG *with* the HTF swing continued 54.0% (n 965) vs 47.1% against (n 946), with > against in 7 of 8 markets; a HOLD sweep *against* the HTF swing reversed 56% (n 381) [study: ict_struct §2.2, §2.3].
- **APEX recommendation:** **INCLUDE-CORE as context** (bias table, ledger feature, F8 input) with **zero directional weight by default**. As a directional vote: **RESEARCH-ONLY**, applied only if MTF-E1's gate opens on that chart. Redundancy: the v2 vote sV = 0.5·htf + 0.3·stf + 0.2·exe IB, the ICT daily-bias rule and the HTF premium/discount position all reduce to this same family (section 4). Count them once.
- **Sources:** [study: ict_struct §0.1, §1.14-1.15, §2.2-2.3, S4c]; [study: bias_dol §2.7-2.8]; [study: quant_regime §0.4]; [E3 H3]; R7-T2, R7-T2b; `baseline_v2.pine` 708-782, 923-925.

### F7 · HTF regime: efficiency and volatility state
- **Classification:** C for the trend label as a side predictor (moderate, null); A for the volatility state (strong: it persists).
- **Definition:**
  - HTF efficiency: Kaufman ER_n = |C_t − C_{t−n}| / Σ|ΔC| on completed HTF bars (n = 10).
  - HTF volatility state: the HTF ATR (or realised variance) percentile with hysteresis, as in atlas 09.
- **Market mechanism:** Volatility clusters, so the HTF volatility state forecasts the next window. Trend labels describe the window that just ended.
- **Mathematical implementation:**
  - Request [ER10[1], ATRpct[1]] on the H or P row (F2 pattern). Volatility state ∈ {compressed, normal, expanded} with the hysteresis bands of atlas 09.
  - Use: the volatility state feeds M2 REGIME and M1 NORM (expected movement). The trend label is display-only and a ledger split.
  - **Knowable at:** as F2/F3.
- **Required data:** HTF OHLC.
- **Pine v6 availability:** feasible; add both values to the existing structure request tuple (no extra call).
- **Proxy limitations:** ER is noisy at chartable windows: on a driftless random walk ER20 ≥ 0.40 on 15.7% of bars [study: quant_regime §0.1].
- **Useful when:** volatility scaling of HTF-derived distances; regime-split reporting.
- **Fails when:** an "HTF trend" label is used to pick the side or add drift. Drift in side races cost 0.4-6.9% Brier on all 7 datasets [study: bias_dol §2.8].
- **Validation experiment:** part of MTF-E1 (HTF ER term), plus a calibration audit: does keying the PoT surface by HTF volatility state improve out-of-sample log-loss over the blended unit? (Atlas 09 owns this test.)
- **Existing evidence:**
  - HTF-efficient trends (ER10 on completed HTF blocks: 1H for 5m, 4H for 15m, D for 1H/BTC, W for D), with-trend excess over geometry: 5m +0.7 ± 1.2 pp (null +2.7), 15m +2.3 ± 2.4 (null −3.3), 1H −2.4 ± 2.5 (null +1.7), BTC 1H +2.9 ± 1.4 (null +0.6), D +4.1 ± 3.5 (null −4.7). **Nothing clears 2σ against its null** [study: quant_regime §0.2].
  - Volatility state correlates 0.49-0.80 between consecutive windows; ER, CHOP and Hurst about 0 [study: quant_regime §0.1].
  - Counter-trend pool handicap with an HTF trend definition does not replicate (1H +2.0 ± 2.5, 15m −2.2 ± 2.1, BTC −3.9 ± 1.3) [study: quant_regime §0.9].
- **APEX recommendation:** HTF volatility state: **INCLUDE-CORE** (M2, M1). HTF trend/efficiency label: **INCLUDE-OPTIONAL** for display and ledger splits only; zero directional weight. Redundancy: the HTF ER label overlaps F6 (both describe the same completed HTF leg). The HTF volatility state overlaps the chart's volatility state; atlas 09 decides which unit wins per chart.
- **Sources:** [study: quant_regime §0.1-0.2, §0.9, §1.1]; [study: bias_dol §2.8]; atlas 09.

### F8 · MTF agreement, disagreement and the aggregation math
- **Classification:** A for the mathematics (strong); D for "agreement should raise confidence" (no evidence that it raises accuracy; weak null in R7-T2). Calculable: yes.
- **Definition:** A summary of how far the timeframe rows point the same way, corrected for the fact that nested timeframes share most of their information. It implements the spec's "If timeframes disagree, reduce confidence or remain neutral."
- **Market mechanism:** none that is established. Agreement across nested timeframes is mostly the *same* path seen at several scales, so it is largely redundant, not independent confirmation.
- **Mathematical implementation:**
  - **Inputs** per row k ∈ {H, P, K}:
    - s_k ∈ [−1, +1]: the confirmed signal (the structure state from F6, or a calibrated per-row probability mapped to 2p − 1);
    - q_k ∈ [0, 1]: data quality from F14 (0 for unavailable or collapsed rows, reduced during warm-up, on non-standard charts or when the row's TF ratio is < 2);
    - w_k ≥ 0: a prior weight. Default: equal (1/3 each). The v2 weights (0.5 / 0.3 / 0.2) are allowed as an option; neither has evidence.
  - **Weighted mean direction:** m = Σ_k w_k q_k s_k / Σ_k w_k q_k ∈ [−1, 1] (0 when the denominator is 0).
  - **Agreement:** A = |Σ_k w_k q_k s_k| / Σ_k w_k q_k |s_k| ∈ [0, 1]. A = 1 when every non-zero row has the same sign; A = 0 when they cancel exactly.
    - *Edge case (R10):* A is undefined when Σ_k w_k q_k |s_k| = 0, i.e. every available row is 0 (structure warm-up, or no break yet). Set A = 0 there and label it "no HTF structure yet", distinct from "timeframes conflict".
    - *Granularity (R10):* with equal weights and three non-zero ±1 rows, A takes only the values 1 and 1/3. A_min = 0.5 therefore means "every non-zero row agrees". On the R7-T3 bars that held 40.8% of the time, so the neutral rule would block BALANCED on MTF grounds on about 59% of bars where all three rows are non-zero. With the 0.5/0.3/0.2 weights, D and 4H agreeing against 1H gives A = 0.6, which passes.
  - **Coverage:** C = Σ_k w_k q_k / Σ_k w_k ∈ [0, 1].
  - **Effective number of independent rows** (a Kish-type design effect): n_eff = (Σ_k w_k q_k)² / Σ_j Σ_k w_j q_j w_k q_k ρ_jk, where ρ_jk is the correlation of the row signals. [R7-T3] on 5 CME futures (n 26,672 one-hour bars with all three states non-zero): ρ(D, 4H) = 0.254, ρ(4H, 1H) = 0.285, ρ(D, 1H) = 0.009, giving **n_eff = 2.20 of 3** with equal weights and **2.03** with 0.5/0.3/0.2. P(all three agree) = 0.408. *R10 correction:* the independence baseline is not 0.25 (fair coins). With the observed marginals P(+1) = 0.669 (D), 0.597 (4H) and 0.542 (1H), independent states would agree 0.278 of the time.
    - *R10 uncertainty:* the n 26,672 bars overstate the information. The pooled sample contains only 38 D-state changes (289 for 4H). A calendar-week block bootstrap (2,000 draws, 52 weeks) gives ρ(D, 4H) 0.254 [0.145, 0.357], ρ(4H, 1H) 0.285 [0.240, 0.324], ρ(D, 1H) 0.009 [−0.060, 0.074], n_eff 2.20 [2.04, 2.40] (equal weights) and 2.03 [1.88, 2.22] (0.5/0.3/0.2) (`r10_r7/out_r10_winsor_neff.txt`). With unequal weights, part of the drop from 3 is the weighting itself: Kish's (Σw)²/Σw² is already 2.63 when ρ = 0.
  - **Confidence factor for M6 FQ:** g = C · A^γ, γ = 1 by default. It reduces Forecast Quality when rows conflict or are missing. It never raises a score above what the other evidence supports.
    - *R10 note on composition:* g ∈ [0, 1] is 0 whenever rows cancel exactly or all are 0. A bare product FQ·g would then zero Forecast Quality outright, a stronger claim than any evidence supports (MTF-E2 has not run). Until MTF-E2 passes, use a bounded form such as FQ' = FQ · (1 − κ_g · (1 − g)) with κ_g ≤ 0.5. This is an R10 suggestion; the architect sets κ_g.
  - **Neutral rule:** if A < A_min (0.5) or C < C_min (0.5), the MTF term is 0, M6 shows "timeframes conflict" or "HTF data incomplete", and BALANCED mode cannot fire on MTF context.
  - **Directional contribution to M3 BIAS** (log-odds pooling around the geometric prior):

    logit p_dir = logit p_geo + β_MTF · m · g

    - β_MTF = 0 by default ("Measure"). It is learned in a shadow model and applied only when the prequential gate opens (MTF-E1, the BIAS-1 machinery).
    - **Why not add each row's log-odds?** Naive Bayes multiplies likelihood ratios as if they were independent: logit p = logit p_0 + Σ_k ℓ_k. With correlated rows this overcounts by roughly the factor 3/n_eff (about 1.4-1.5× here). Any per-row weights must be fitted jointly (stacking) and shrunk toward 0, never set by hand.
  - **Persistence:** the agreement class (aligned / mixed / conflict) changes only after it holds for 2 confirmed chart bars (as BIAS-2 does for the side), so a single bar's flip does not toggle confidence.
  - **Knowable at:** each chart bar's close, using only F2/F3 values.
- **Required data:** the row signals of F6 (and optionally F9's per-row probabilities); q_k from F14.
- **Pine v6 availability:** feasible; O(3) arithmetic per bar; ρ_jk can be a constant prior (the R7-T3 values) or an online estimate (EWMA of products of the ±1 states).
- **Proxy limitations:** A and m summarise structure labels, which are themselves proxies (F6). An online ρ needs many state changes to estimate; the D state changes only about once per 30 sessions, so per-chart ρ estimates are noisy (use the prior).
- **Useful when:** abstaining honestly ("timeframes conflict: no confirmed context"); gating BALANCED mode; the Forecast Quality readout.
- **Fails when:** sold as accuracy. In R7-T2, agreement did not improve direction (below). It also fails if the same HTF information enters twice: through F8 and through the v2 draw vector D or the ICT daily-bias rule (section 4).
- **Validation experiment (MTF-E2):**
  - H1: Forecast Quality including g is monotonically related to realised forecast error: the Brier score of the side forecast (and |path error| of M7) is lower in the top g tercile than in the bottom tercile.
  - Outcome: per-trial Brier and |error| at H. Sample: the MTF-E1 dataset. Baseline: Forecast Quality without g.
  - Metric: difference of mean Brier between top and bottom g terciles; Spearman ρ(g, −Brier). Test: block bootstrap (blocks of 20 trials), 2,000 draws.
  - Pass: the top-minus-bottom difference < 0 with a 95% CI excluding 0 on at least 3 of 5 symbols. If it fails, g stays a display-only "timeframes conflict" flag with no effect on Forecast Quality.
- **Existing evidence:**
  - **[R7-T2]** Pooled over 5 CME futures, 1H, ±1.5 ATR / 30-bar race (n decided 4,563; P(up first) 0.508):
    - all three rows agree: **46.0%** (n 1,743) vs a drift-matched baseline of 50.3% (−4.3 pp; week-block 95% CI of the excess [−8.2, −0.6], R7-T2b);
    - the 1H bias when D or 4H disagrees: 50.5% (n 2,820) vs 49.9%;
    - the weighted vote 0.5·D + 0.3·4H + 0.2·1H: 48.7% (n 3,533) vs 50.3% (excess −1.6 pp, week-block CI [−4.6, +1.3]);
    - per symbol, "all agree" was below its baseline on all 5 (ES 0.478, NQ 0.487, YM 0.416, RTY 0.453, CL 0.457). The symbols are correlated index futures, so this is weak evidence, and it is exploratory.
  - **[R7-T2b]** With week-block CIs, all-three-agree is −4.3 pp [−8.2, −0.6] on CME but **+1.3 pp [−0.7, +3.6] on BTC 1H** (n 3,238 agreeing races, 313 weeks); the weighted vote is −1.6 [−4.6, +1.3] on CME and +0.7 [−0.9, +2.3] on BTC. The CME lean does not replicate on another asset class. It is **not** a reason to fade agreement, and it is a reason not to reward it.
  - The legacy v2 vote (structure 50% / displacement 20% / raids 30%) used as the side chooser loses 3.8-8.3 pp of first-touch accuracy against geometry, every block-bootstrap CI excluding 0; its Brier score is 15.3-24.8% worse [study: bias_dol §2.7].
  - The online draw-skill gate with a linear ramp switched on 8.2% of the time on random walks; a significance-gated version never switched on, on real data or random walks [study: ict_struct B4]. Gates must therefore be significance-based.
  - Consistent external reading: at horizons from a few hours to years, weak trends persist and strong trends tend to revert before they become statistically significant; below about 15-30 minutes the pattern reverses (Safari & Schmidhuber 2025 [study-verified, quant_regime R1]).
  - Project experiment E2 tests BALANCED (persistence K = 3 plus agreement with an HTF trend proxy) against FAST, net of costs (hypothesis H-BAL, `apex/research/experiments/E2_signals.md`). *R10 update:* E2's output tables now exist. They are dated after this document's draft and are not yet written into `E2_signals.md`: `apex/validation/python/experiments/E2_signals/out/report_tables.txt`, block T10, pooled OOS. They give BALANCED − FAST mean net R per trade of +0.004 [−0.107, +0.122] (C1), +0.203 [−0.167, +0.578] (C2), +0.022 [−0.072, +0.116] (C3) and +0.028 [−0.070, +0.126] (C4). Every CI includes 0. R10 quotes the raw table only; the E2 write-up and its own red-team verdict govern. On current evidence, the HTF-agreement requirement in BALANCED costs signals without a measured benefit. A_min and the BALANCED agreement rule should be fixed from E2's final verdict, not from this document.
- **APEX recommendation:** **INCLUDE-CORE** as a confidence and abstention mechanism (M6 FQ, signal engine, M11), with the documented math and n_eff correction. Directional use (β_MTF > 0): **RESEARCH-ONLY**, gated per chart. Redundancy: m is the same information as F6 and the v2 sV; never feed both into M3.
- **Sources:** R7-T2, R7-T2b, R7-T3; [study: bias_dol §2.7-2.8, BIAS-1/2]; [study: ict_struct §2.3 B4]; [study: quant_regime §0.11]; `E2_signals.md` (pending); spec §11, §13.2.

### F9 · Previous-HTF-candle race readout
- **Classification:** A (first-passage geometry); evidence strong for which-first, moderate for the P(decided) calibration.
- **Definition:** For each row's timeframe, at the current chart bar: P(the previous HTF candle's high is taken first), P(its low is taken first), and P(neither) by the end of the current HTF period. This is the honest form of "is today a PDH day or a PDL day?".
- **Market mechanism:** Path continuity. The next extreme reached is either the nearest above or the nearest below; with no drift, the chance of reaching the upper first is the relative distance (gambler's ruin). Taylor's "close near the high → high retested next session" is the same geometry [study: bias_dol §1.13].
- **Mathematical implementation:**
  - Previous candle (H_1, L_1, C_1) and running candle (H_0, L_0, n_0 bars so far) from F4; n_1 = the previous candle's bar count.
  - open_ = (H_0 ≤ H_1 and L_0 ≥ L_1): neither extreme taken yet. If already taken, the readout shows "taken" with the bar it happened on.
  - Remaining bars h_rem = max(1, n_1 − n_0). This counts chart bars, so it is robust to session gaps (a wall-clock estimate counts overnight hours on RTH symbols) [study: bias_dol BIAS-3, corrected].
  - σ = the per-bar volatility (`potSig` in v2, or M1's horizon unit). Drift μ = 0 (BIAS-8).
  - p_W = f_raceH(H_1 − close, close − L_1, σ, 0, h_rem); p_L = f_raceH(close − L_1, H_1 − close, σ, 0, h_rem); `f_raceH` is v2's horizon-truncated first-passage function (lines 466-482).
  - P(decided) = p_W + p_L; P(high first | decided) = p_W / (p_W + p_L). This is valid because `f_raceH(a, b, …)` returns P(+a reached first **and** within h) (`baseline_v2.pine` 463-465).
  - *Edge cases (R10):*
    - if σ is `na` or ≤ 0 (warm-up, a flat feed), `f_race` returns 0.5 and `f_raceH` skips its horizon term, so the readout would show P(decided) = 1. Show "n/a" instead.
    - if close = H_1 exactly while H_0 = H_1 (touched, not exceeded), a = 0 makes p_W = 1 although tookPrevHigh = (H_0 > H_1) is false. Use one tie convention for both (treat a touch at equality as taken, or require a ≥ 1 tick before racing). The same applies to the low.
  - **Calibration of P(decided)** per TF and elapsed third e = min(2, ⌊3·n_0/n_1⌋): p_dec,cal = σ(a_e + b_e·logit(p_dec)), online logistic with shrinkage toward (0, 1), applied only behind a ΔLL gate (≥ 50 booked periods per TF). Which-first is **not** recalibrated (it is already calibrated).
  - Shown: P(high first) = p_dec,use · p_hi; P(low first) = p_dec,use · (1 − p_hi); P(neither) = 1 − p_dec,use. These are calibrated outcome frequencies only after the per-chart ledger confirms it; until then they are labelled "geometric estimate".
  - **Knowable at:** each chart bar's close; the previous candle's values are final from the HTF period's first bar.
- **Required data:** chart OHLC (chart-built candles; no request needed).
- **Pine v6 availability:** feasible: 3 rows × 2 `f_raceH` evaluations per bar plus O(1) bookkeeping; no request [study: bias_dol BIAS-3 cost note].
- **Proxy limitations:** the "previous day" depends on the anchor (exchange day 17:00 CT, NY midnight, or RTH). v2 uses `timeframe.change("D")`, the exchange day (line 945). The tooltip must name the convention.
- **Useful when:** for the Clean table tooltip, for M4 target relevance (a geometric reach estimate), and for HTF candle-event alerts (F12).
- **Fails when:**
  - presented as directional skill: it raises raw "target hit %" but cannot raise distance-matched EDGE, because geometry *is* distance [study: bias_dol §0.6];
  - late in a short intraday period without calibration: predicted P(neither) 0.03 vs 0.16-0.24 observed [study: bias_dol §2.9].
- **Validation experiment (MTF-E6):**
  - H1: the per-TF, per-third calibration of P(decided) improves Brier over the raw readout on 4-hour and daily periods.
  - Outcome: (high first, low first, neither) at the period end. Sample: NQ, ES, GC, EURUSD, BTCUSD; periods 4H and D from 1H/15m; prequential.
  - Baseline: raw f_raceH. Metric: multi-class Brier, reliability. Test: block bootstrap by week.
  - Pass: Brier improvement CI excludes 0 on 4-hour periods (replicating B3b's −2.5 to −6.1%); on daily periods report whatever is found.
- **Existing evidence:**
  - Previous-candle which-first: the parameter-free race picks the first-taken prior extreme **70-81%** of the time across 17 dataset/reference combinations [study: bias_dol §0.1].
  - Engine-like pool races: geometry right 67-75%, calibrated within a few points (7 datasets, 568-1,430 resolved races each) [study: bias_dol §0.1].
  - Weekly from daily: which-first 76-77%, Brier skill vs base rates +0.18 to +0.31 (S&P W n 1,018; NASDAQ W n 949) [study: bias_dol §2.9].
  - 4-bar blocks from 1H at the period open: raw P(decided) 0.86-0.89 vs observed 0.79-0.83; a two-parameter calibration cut Brier by 2.5-6.1%; which-first at the open 0.75-0.82 [study: bias_dol §2.9].
  - ICT daily-bias rule scored on its own called cases: 68.8-76.3%; geometry on the same cases 71.6-80.3%, +2.0 to +6.5 pp on 12 of 13 datasets [study: bias_dol §2.2].
- **APEX recommendation:** **INCLUDE-CORE** (M4 DOL readout; Clean tooltip; M8 ledger booking). Redundancy: it is the same geometry as the DOL side race (BIAS-1). When the active target *is* the previous HTF extreme, show one number, not two.
- **Sources:** [study: bias_dol §0, §1.1-1.3, §2.1-2.2, §2.9, BIAS-3/8]; `baseline_v2.pine` 447-482, 807-833, 945.

### F10 · Close-location (CLV) base-rate table
- **Classification:** A; moderate (replicated practitioner claim).
- **Definition:** CLV = (C_1 − L_1)/(H_1 − L_1) of the previous HTF candle, bucketed in fifths, with the chart's own counts of "prior high taken / prior low taken / both" in the next candle.
- **Market mechanism:** geometry. A close near the high places the high near the next open.
- **Mathematical implementation:** bucket q = min(4, ⌊5·CLV⌋); per TF and bucket keep counts n, k_hi, k_lo, k_both (an `array<int>`), booked at each `timeframe.change(tf)` for the period that just ended [study: bias_dol BIAS-3]. *Edge case (R10):* CLV is undefined when H_1 = L_1 (a zero-range HTF bar, e.g. a holiday stub or a stale feed). Skip booking and show "n/a" for that period. Display k/n with n. Shrink toward the pooled rate with a Beta prior (weight 20) until n ≥ 50. **Knowable at:** the HTF period's first bar.
- **Required data:** chart OHLC.
- **Pine v6 availability:** feasible; O(1).
- **Proxy limitations:** none beyond F9's anchor convention.
- **Useful when:** in the tooltip next to F9, so the trader sees the chart's own history.
- **Fails when:** read as direction. After CLV ≥ 0.8 the next close is higher only 43-57% of the time (base 45-56%) [study: bias_dol §2.10].
- **Validation experiment:** none needed as a feature (it is a descriptive base rate). Check in MV that the Pine counts equal an offline recount on the same data (exact).
- **Existing evidence:** CLV ≥ 0.8 → prior high exceeded 75.3-89.0% across the study's daily, weekly, 1H and 4-bar series (e.g. NQ 1H 0.842, n 2,870; S&P 500 D 0.753, n 1,614); CLV ≥ 0.9 → 78.6-94.1% [study: bias_dol §2.10].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (tooltip only, off in Clean by default). Redundancy: fully contained in F9's geometry; it adds the chart's empirical base rate, not new information.
- **Sources:** [study: bias_dol §1.13, §2.10, BIAS-3].

### F11 · HTF levels and HTF relevance in DOL ranking
- **Classification:** E (the levels exist and are objectively defined); D for "HTF levels are stronger magnets". Evidence grade: weak (tier adds little beyond distance).
- **Definition:** Previous-period highs and lows (PDH/PDL, PWH/PWL, PMH/PML), HTF and primary-context swing highs and lows, and HTF zone edges, registered as DOL candidates with a tier attribute.
- **Market mechanism:** Widely watched reference prices attract resting orders (stops beyond extremes, breakout entries). That is plausible mechanics (Osler 2005 on stop clustering in FX, as cited and graded strong by the study [study: bias_dol §1.10, via academic_sr S6]). Whether HTF levels are reached more than a same-distance random level is an empirical question, and the studies say: not measurably.
- **Mathematical implementation:**
  - Candidates from chart-built trackers (exact print bars; v2 `f_rangeTrack` 807-833) for previous-period levels, and from F2/F3 for HTF swings (v2 registry 1779-1799).
  - Tier t ∈ {chart pivot 0.25, STF pivot 0.45, HTF pivot 0.65, PDH/PDL 0.80, PWH/PWL 0.92} (v2 `f_tierW` 506-516) is a **feature**, not a fixed score multiplier: it enters the ledger and the learned candidate model with weight 0 until measured.
  - **v2 rewards HTF levels twice.** Besides the tier weight, every HTF, daily and weekly pool gets a slower freshness decay: the half-life multiplier `hlMult` = √(TF ratio) (`hmH`, `hmS`, `hmD`, `hmW`, lines 1780-1797; used in the age term at 668 and the key-level score at 1818). Neither bonus has been measured. APEX keeps one tier attribute and one age model, and lets the ledger decide whether either matters.
  - HTF swing pivots register about p HTF bars plus the shift after the pivot (about 4 days on D). ICTS-7 proposes registering the current leg's weak extreme earlier, for correct labelling.
  - **Knowable at:** the first bar of the next period (previous-period levels); the pivot confirmation bar (swings).
- **Required data:** chart OHLC; HTF requests for HTF swings.
- **Pine v6 availability:** feasible (already in v2).
- **Proxy limitations:** a level's "importance" cannot be observed (no order-book data). It is a geometric reference only.
- **Useful when:** as the candidate set for target ranking; for display ("PDH 23,140").
- **Fails when:** a hand-set tier bonus promotes far HTF levels over nearer ones (v2 overhaul finding "key levels demoted by weaker pools stacked beyond them" is the mirror defect).
- **Validation experiment:** the candidate-ledger test of the tier feature (owned by atlas 07/12, DOL ranking): H1 "HTF-tier candidates are reached within H more often than distance-matched non-HTF candidates"; metric: distance-matched lift; test: Holm across features; pass: Holm p < 0.05 with a positive lift on ≥ 3 of 5 symbols.
- **Existing evidence:**
  - calib_ml B applied Holm to 22 feature-lift tests: external pools −0.27 logit (Holm p 0.07) and confluence −0.25 (Holm p 0.11) do not survive; the confluence, tier and draw pillars are "unsupported (no positive lift beyond distance), not proven harmful" [study: calib_ml finding 6].
  - **[E3 H6]** (pre-registered, OOS): adding the level-type hierarchy (session / PD / PW / FVG vs swing) to distance + volatility made 1h **worse** (ΔBrier −0.83×10⁻⁴ [−1.38, −0.23]) and did not help 5m (+0.99 [−0.46, +2.34]); Holm p 0.10 / 1.00. E3's summary: the "session < day < week hierarchy" adds nothing measurable out of sample beyond a random level at the same distance [E3 B.0, B.6].
  - **[E3 H1a]** the nearer previous-day extreme is taken first 72-74% OOS, but a random level pair at the same distances gives 69-76% (edge CIs include 0) [E3 B.0].
  - Prominence lowers 1H reach (high tercile −1.4 ± 0.7 vs low +1.7 ± 0.7 pp) [study: ict_liq B4]. "Distance and volatility explain almost all of which pool is hit next" (study headline, HANDOFF §4).
- **APEX recommendation:** **INCLUDE-CORE** as a candidate source (M4). The tier weight: **INCLUDE-CORE as a measured feature**, neutral by default. Redundancy: previous-period levels here are the same prices F9 races; HTF FVG edges overlap F13.
- **Sources:** [study: calib_ml finding 6, gap table]; [study: ict_liq §B4]; [study: ict_struct §1.14, ICTS-7]; [study: academic_sr via bias_dol §1.10, Osler 2005]; [E3 H1a, H6]; `baseline_v2.pine` 506-516, 668, 807-833, 1779-1799, 1818.

### F12 · HTF candle-close events and structure-flip alerts
- **Classification:** D; none as a forecast (class lift ≈ 0).
- **Definition:** At an HTF close, classify the candle that just closed against the one before it: close-through up/down; sweep-and-reject up/down (the "CRT" shape); inside; outside closing above, below or inside [study: bias_dol §1.2]. Also the HTF swing-structure flip (ICTS-6).
- **Market mechanism:** none established; these are the shapes traders watch.
- **Mathematical implementation:**
  - Class from (H_1, L_1, C_1) vs (H_2, L_2) as in `f_candleTrack` [study: bias_dol BIAS-3]. Flip: `htfShift = barstate.isconfirmed and htfBias != htfBias[1] and htfBias[1] != 0` (non-repainting through F2) [study: ict_struct ICTS-6].
  - Alert text carries F9's geometric estimate (labelled as such until the per-chart ledger calibrates it) and the class's **measured lift** (k/n − Σp/n with n), never "reversal expected" [study: bias_dol BIAS-7].
  - **Knowable at:** the first chart bar after the HTF close (F2), or the HTF-closing bar itself (F3).
- **Required data:** chart OHLC.
- **Pine v6 availability:** feasible: `alert(..., alert.freq_once_per_bar_close)` and `alertcondition`.
- **Proxy limitations:** a "CRT" or "sweep" shape says nothing about who traded (spec §4.6).
- **Useful when:** as notification events for traders who use them.
- **Fails when:** they enter the score or the side choice. CRT target-first is 39-48%, equal to a shape-shuffle null [study: bias_dol §2.3].
- **Validation experiment:** class-lift ledger per chart (k/n vs geometric Σp/n) with a binomial z; descriptive, no pass criterion for inclusion as an event.
- **Existing evidence:** CRT 39-48% = null on 12 datasets; Turtle Soup ≤ geometry; MSS with HTF 50.0% (n 2,031) [study: bias_dol §2.3; ict_struct §0.4].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (alerts, off by default; zero forecast weight). Redundancy: same event layer as ICTS-6 and WYK-4.
- **Sources:** [study: bias_dol §1.2, §2.3, BIAS-7]; [study: ict_struct ICTS-6].

### F13 · HTF zones (FVG, order blocks) requested from the HTF
- **Classification:** D; weak as context, C as targets.
- **Definition:** Imbalance zones detected on the HTF row and projected onto the chart.
- **Market mechanism:** discretionary (atlas 05, ICT/SMC). MTF-specific concerns only are covered here.
- **Mathematical implementation (engineering only):**
  - Detect inside the requested function and return `[dir[1], top[1], bot[1], q[1], time[2]]` (v2 `f_htfFvg`, 785-796), so the zone is the one completed on the last **closed** HTF bar.
  - Detect a new zone with `f_changedT(hfT)` (a change of the print time), not by value equality.
  - Anchor the drawing at the print bar for display, while the state is "knowable" only from the confirmation bar (keep both fields; section 6.1 FM10).
  - Keep far zones in the external registry (the overhaul's PD-1: HTF FVGs were dropped beyond 15 ATR).
  - **Knowable at:** the first chart bar after the HTF bar that completed the gap.
- **Required data:** HTF OHLC (one request; v2 shares the context with the structure request, so the two can merge into one call, PENG-2).
- **Pine v6 availability:** feasible.
- **Proxy limitations:** zone boundaries are definitions, not observed orders.
- **Useful when:** optional display; path-cost context.
- **Fails when:** used as a target bonus: FVG/OB reach ≈ a random level at the same distance (study headline). The one supported path claim: untouched opposing FVGs between price and a pool cut reach by 2-3 pp.
- **Validation experiment:** owned by atlas 05/07 (opposing-FVG path cost).
- **Existing evidence:** see atlas 05; HANDOFF study headlines.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display off by default; path cost per atlas 07). Redundancy: overlaps chart-TF FVGs at the same prices; count one zone per price region (spec §5).
- **Sources:** `baseline_v2.pine` 785-796, 938-942; [study: pine_eng PENG-2]; HANDOFF §4 headlines.

### F14 · MTF data-quality state and guards
- **Classification:** E; strong.
- **Definition:** A per-row quality weight q_k ∈ [0, 1] and flags that every consumer must read, so missing or degraded HTF data never contributes a normal score (spec §13.2).
- **Market mechanism:** none; data integrity.
- **Mathematical implementation:** q_k = Π of factors, each in [0, 1]:
  - **availability:** 0 if the row is unavailable (F1) or its requested values are `na`;
  - **ratio:** 0.5 if r_k = sec(TF_k)/sec(chart) < 2 (the row is nearly the chart), else 1;
  - **warm-up:** min(1, completed HTF bars / (2p + 2)) for structure rows;
  - **chart type:** 0.5 when `chart.is_standard` is false, because HA closes distort close-based rules [study: pine_eng §1.12];
  - **feed:** 0.5 on realtime bars once the *latched* delayed-feed flag of document 15 I21 is set. The instantaneous flag is intermittent on charts slower than the delay, so it must not be used directly;
  - **partial period:** for the first HTF period on the chart (a partial first week, the overhaul's "partial first-period PWH/PWL" finding) the previous-period levels are flagged and q = 0 for F9.
  - Flags are exported to the Data Window and the debug table.
  - **Knowable at:** each bar.
- **Required data:** `chart.is_standard`, `timeframe.*`, request outputs, `barstate.isrealtime`, `timenow` (delay check only).
- **Pine v6 availability:** feasible; `chart.is_standard` is a simple bool [study: pine_eng §6].
- **Proxy limitations:** the delay check uses `timenow`, which repaints by definition [docs: repainting.md:230-232]; it is used only as a realtime flag, never in historical logic.
- **Useful when:** always; it is what makes F8's coverage C and M6's quality honest.
- **Fails when:** a module ignores q_k.
- **Validation experiment:** red-team cases (section 8, MTF-E5): monthly chart, Renko chart, a symbol with 30 days of history, a holiday week. Pass: q_k behaves as specified and no row contributes with q = 0.
- **Existing evidence:** v2 has only `tfWarn` (line 1017) [study: x1_internals §3 gap table].
- **APEX recommendation:** **INCLUDE-CORE** (M0 DATA, M11). Redundancy: none.
- **Sources:** spec §13.2; [study: pine_eng §1.12, §6]; [docs: repainting.md:230-232]; `baseline_v2.pine` 1017.

---

## 4. Interactions and redundancy

**4.1 One HTF-direction family, counted once.** These all measure the same thing: the direction of the most recent completed HTF leg.

| Member | Where it appears | Measured side skill |
|---|---|---|
| HTF swing / internal bias | F6; v2 `htfBias`, `stfBias`, `exeIB` | 48.3-52.4% (8 markets) |
| v2 draw vector sV = 0.5·htf + 0.3·stf + 0.2·exe IB | v2 1892 | part of D: −3.8 to −8.3 pp vs geometry |
| MTF agreement m, A | F8 | all-agree −4.3 pp vs drift on CME (n 1,743), +1.3 pp on BTC (n 3,238): sign flips |
| HTF trend / efficiency label | F7 | no family clears 2σ |
| HTF structure alignment of a target (proximity × alignment) | M4 candidate feature | E3 H3: OOS ΔBrier CIs include 0 (1h, 5m) |
| HTF premium / discount position | atlas 04; v2 Terminal | 49.1% (HTF, n ≈ 3,000); weight sign flips −0.32 to +0.20 |
| ICT daily-bias rule (close-through / sweep-reject of the previous candle) | F12 class | geometry on the same cases is +2.0 to +6.5 pp better |
| CRT shape | F12 class | 39-48% = null |

- **Rule:** this family enters M3 BIAS as **one** candidate block in the shadow model (BIAS-1), with one jointly fitted weight vector shrunk toward 0 and a significance gate. It never enters as separate votes, and never as both "HTF bias" and "agreement".
- In M6 FQ, the family enters only through g = C·A^γ (agreement and coverage), not through its sign.

**4.2 One geometry, counted once.** F9 (previous-candle race), the DOL side race (BIAS-1 finalists), ICTS-3/4's "weak extreme first" readout and v2's `f_invalidation` race are all zero-drift first-passage geometry. When the active target is the previous HTF high, F9's P(high first) and M4's race are the same number. Show it once.

**4.3 Levels vs zones vs tiers.** A PDH, an HTF swing high at the same price and an HTF FVG edge within the clustering tolerance form **one** cluster (spec §4.4). Tier is an attribute of the cluster, not an extra confluence point. v2's self-confluence (a PDH matching its own anchor) is a known double count [study: calib_ml gap table].

**4.4 Correlation numbers to use.** [R7-T3]: ρ(D, 4H) = 0.254, ρ(4H, 1H) = 0.285, ρ(D, 1H) = 0.009 between ±1 structure states (5 CME futures, 1H). Adjacent rows share information; rows two levels apart are nearly independent in state but both are weak. With three rows, n_eff ≈ 2.0-2.2.

**4.5 Volatility, shared with atlas 09.** F7's HTF volatility state and the chart's volatility unit are correlated. Atlas 09 chooses one unit per chart by out-of-sample score; M11 supplies the HTF candidate, not a second multiplier.

**4.6 Provisional vs confirmed.** A provisional value (F4) and its confirmed value (F2/F3) must never both reach a consumer. The confirmed one wins everywhere except the labelled display.

---

## 5. Data requirements and assumptions

| Item | Source | Notes |
|---|---|---|
| Chart OHLC, time, time_close | built-ins | All chart-built HTF candles (F4, F9, F10, previous-period levels) |
| HTF state per row | `request.security(syminfo.tickerid, tf, f(...)[1]-style tuple, lookahead_on)` | 3 rows = 3 requests (v2), or fewer if contexts coincide; plus the F13 tuple merged into the H request |
| Lower-TF arrays (optional) | `request.security_lower_tf` | 1 request; capped by the intrabar limit; empty arrays where unavailable |
| Symbol metadata | `syminfo.type`, `syminfo.session`, `syminfo.timezone`, `chart.is_standard` | Session and chart-type guards |
| Calendar anchors | `timeframe.change(tf)`, `time(tf)`, `time_close(tf)` | Exchange-time boundaries |

**Request budget** (this module): at most 4 unique calls (H, P, K structure rows with the F13 tuple merged into H; optional LTF). v2 uses 6 calls and 52 tuple elements today [study: pine_eng §1.7]. The PENG-2 merge (923 + 939 → 1 call) brings v2 to 5, the Pine Screener's cap [study: pine_eng §1.7].

**Assumptions** (each one tested or flagged):
1. TradingView's HTF bar boundaries are the exchange's session boundaries for the symbol (CME futures: the 17:00 CT session; R7's split found 23 one-hour bars per session starting 22:00 UTC in CDT). For FX and crypto the daily boundary depends on the feed [unverified per broker]; APEX never hardcodes it and uses `timeframe.change()`.
2. The requested HTF dataset can begin at a different date than the chart, and its start varies with plan and alignment rules [docs: repainting.md:268-297]. Path-dependent HTF state (pivots, swing state) can therefore differ between users and between reloads (FM9).
3. HTF values used in confirmed logic are final by construction (F2/F3). Provisional values are labelled (F4).
4. No order-flow or institutional information is inferred from any timeframe.

---

## 6. Limitations and failure modes

### 6.1 Repaint and leak failure-mode catalogue (exact examples from the official manual)

**FM1 · Future leak: `lookahead_on` without an offset.** The manual's own example, marked "FUTURE LEAK! DO NOT USE!" [docs: repainting.md:202-220]:
```pine
futureHigh = request.security(syminfo.tickerid, "1D", high, lookahead = barmerge.lookahead_on)
```
"Note how the higher timeframe line is showing the timeframe's `high` value before it occurs." Publication of such scripts "will be moderated". Measured stakes: +10 pp of illusory win rate for a daily candle-direction feature [study: pine_eng §2.2]; only +1.1 to +2.2 pp for slow D/4H structure states (CME and BTC, week-block CIs excluding 0) [R7-T2b], which is exactly why it can go unnoticed.

**FM2 · Developing HTF values on realtime bars: no offset, `lookahead_off`.** From the manual's comparison script [docs: repainting.md:150-176]:
```pine
float repaintingClose = request.security(syminfo.tickerid, higherTimeframe, close)
float nonRepaintingClose = request.security(syminfo.tickerid, higherTimeframe, close[1], lookahead = barmerge.lookahead_on)
```
"The `repaintingClose` series contains values that fluctuate without confirmation from the `higherTimeframe` context, meaning the results will *repaint* after the script restarts." On historical bars it gets a new value at the *end* of each HTF period; the safe version at the *start*.

**FM3 · A stateful calculation requested without an offset.** The manual's "Avoiding HTF repainting demo" requests `ta.wma(close, length)` from a higher TF; "it fluctuates on all realtime bars since the data includes unconfirmed values from the higher timeframe" [docs: other_timeframes_and_data.md:1404-1429]. The fix offsets the *call history*: `ta.wma(close, length)[1]` with `lookahead_on` [docs: same, 1431-1451]. In APEX every requested function returns `[…][1]` values (v2 782, 796).

**FM4 · `request.security()` at a lower timeframe.** It "returns the results from only a *single* intrabar"; with `lookahead_on` it returns the first intrabar on history but "will track only the most recent intrabar on realtime bars", because realtime intrabars "are unsorted until restarting the script" [docs: other_timeframes_and_data.md:579-614, 1455-1475; repainting.md:192-200]. APEX: never; use F5.

**FM5 · The offset outside the request.** `request.security(sym, tf, close)[1]` shifts by one **chart** bar. On history (lookahead_off) the HTF value appears at the period's last chart bar, so the outer `[1]` shows it one chart bar later, which looks correct. On realtime bars the inner request returns developing values, so the outer `[1]` shows the developing value as of the previous chart close: historical and realtime disagree (derived from the documented semantics; MTF-E3 checks it). The manual's reference shows the only correct variant of this idea, which switches both offsets by bar state [docs: reference/request.md:243-245]:
```pine
indexHighTF = barstate.isrealtime ? 1 : 0
indexCurrTF = barstate.isrealtime ? 0 : 1
nonRepaintingClose = request.security(syminfo.tickerid, "1D", close[indexHighTF])[indexCurrTF]
```
APEX uses the simpler F2 pattern instead.

**FM6 · Bar-state logic inside the requested expression.** "`barstate.isconfirmed` will not work when used in a `request.security()` call" [docs: concepts/bar_states.md:102]. Confirmation gates belong in the main script (F3).

**FM7 · Stale cross-session values with `gaps_off`.** The default `gaps_off` fills gaps "with the last confirmed values on historical bars and the most recent developing values on realtime bars" [docs: other_timeframes_and_data.md:91-124]. Measured consequence: `request.security(sym, "D", close[1], lookahead_on)` on an RTH-only index returns **the day-before-yesterday's close** from 16:15 until 09:30 the next day; that costs 1-1.5 pp intraday and destroyed VIX1D's daily edge (+5.4% → +0.9% log-loss gain) [study: x1_implied_vol §0.3]. Fix: latch the fresh close on the HTF-closing bar (F3) or from an hourly `[close[1], time_close[1]]` request.

**FM8 · Mixed update rhythms.** Time-axis adaptation: "requesting 'BTCUSD' data on the 'SPY' chart … will only show new values when the 'SPY' chart has new data as well" [docs: other_timeframes_and_data.md:496-498]. Any HTF or reference value is sampled on the chart's bars, not on its own.

**FM9 · Dataset starting points.** "If the first bar changes, then the script will often not calculate the same way"; seconds charts align to a day, 1-14-minute charts to a week, 15-29 minutes to a month, 30-1439 minutes to a year, and 1440 minutes and above to the first available data point [docs: repainting.md:272, 290-295]. Path-dependent HTF state (the `var` swing state inside `f_structure`) can differ between a reload, the running server alert and Bar Replay [study: pine_eng §1.16, PENG-10]. Mitigation: bounded-memory learned state, and a start-point invariance test (MTF-E8).

**FM10 · Plotting in the past.** The manual's pivot example places a label at `bar_index[5]` "5 bars after the pivot was detected", which "can be misleading" [docs: repainting.md:238-266]. HTF pools anchored at the print bar for display are fine **only** if the object also carries the bar on which it became knowable, and no signal is drawn before that bar.

**FM11 · Chart TF at or above a context TF.** v2's `f_tfSafe` returns the chart TF, so the "4H" row on a 4H chart is just the chart (mislabelled, TE2). F1's auto-fit fixes it.

**FM12 · Alert server parity.** An alert runs "a mirror image of the script and its inputs on TradingView's servers" whose history only grows after launch, so path-dependent state can diverge from the chart [study: pine_eng §0.3, alerts.md:23]. Confirmed MTF state is deterministic given the bars; learned state is not (bounded memory, PENG-10).

**FM13 · Non-standard charts.** Requests through `syminfo.tickerid` inherit Heikin Ashi and other chart types; HA close = (O+H+L+C)/4 distorts close-based structure rules [study: pine_eng §1.12]. `ticker.new(syminfo.prefix, syminfo.ticker)` returns real OHLC but drops the chart's session and adjustment settings (defaults "can be different depending on particular instrument") [study: pine_eng §1.12]. APEX lowers q_k on non-standard charts (F14) rather than silently mixing.

### 6.2 Do not adopt patterns from unofficial mirrors without checking
The community mirror's MTF "correct" example calls `request.security(..., "60", close[1], lookahead = barmerge.lookahead_on)` inside an `if` that fires on an hour change, mixes in a 5-minute series and uses a `transp=` argument [community-docs: anti-patterns/repainting-errors.md, section 5]. `transp` is not a parameter of `bgcolor` in v6 (transparency is set through `color.new(color, transp)` [docs: reference/color.md:105-110]), and the same page claims `ta.pivothigh` "allows future data to adjust historical pivots", which misdescribes a fixed confirmation delay. Every MTF pattern in APEX is taken from the official manual text (jabez4jc mirror) only.

### 6.3 Asset-class and session differences

| Asset class | HTF boundary issues | What APEX does |
|---|---|---|
| CME futures (NQ, ES, YM, RTY, GC, SI, CL) | Session 17:00-16:00 CT; D bar = session; W opens Sunday 17:00 CT; daily halt; roll gaps on continuous contracts | Chart-built candles via `timeframe.change`; `syminfo.tickerid` inherits back-adjustment; roll gaps flagged by M0 |
| FX spot | 24/5; the daily boundary depends on the feed (often 17:00 New York) [unverified per broker]; weekend gap | Never hardcode the boundary; F9's anchor named in the tooltip |
| US equities and ETFs | RTH vs extended hours; D bars come from the EOD feed with **no** extended hours, and EOD highs may not match intraday highs [docs: other_timeframes_and_data.md:477-488]; RTH 1H bars give 7 per day | State which feed a level comes from; chart-built levels for liquidity, requested D bars for HTF state |
| Crypto spot and perpetuals | 24/7; D at 00:00 UTC on most feeds [unverified per exchange]; no session gaps, so wall-clock ratios are exact | Same code; ratios from seconds are valid here |

- **DST:** exchange boundaries are fixed in local time, so their UTC times shift twice a year (and the US and EU shift on different dates). Session strings take an IANA time zone (`America/New_York`, `America/Chicago`); never use the chart's or the user's local time (APEX ∞ §14: "Never hardcode Dubai local time").
- **Holidays and early closes:** short D bars and partial 4H bars. F3 falls back to `[1]`; F9's h_rem uses the previous candle's bar count, which over-estimates remaining bars on a shortened day (a known, small bias).
- **4H alignment:** TradingView's intraday HTF alignment for each asset class was not verified in this session. R7-T2 used 4-bar blocks from the session open as an approximation. APEX avoids the question by building candles with `timeframe.change("240")` (TradingView's own boundary) and by requesting HTF state from TradingView's own HTF bars.

### 6.4 What the MTF layer cannot know
- Which participants act on which timeframe, or "institutional intent" at any scale.
- Whether an HTF level holds resting orders.
- Intrabar order below the LTF resolution, or anything at all before the intrabar history cap.

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Use only the F2 pattern (`expr[1]` inside the requested function + `lookahead_on`) for every confirmed HTF value; add a static lint for it | INCLUDE-CORE | M11, all; Repaint audit |
| 2 | F14 data-quality vector q_k, read by every consumer; missing HTF rows contribute 0 | INCLUDE-CORE | M0, M11, M6 |
| 3 | F1 templates (Scalping 1H/15m/5m, Day D/4H/1H, Swing W/D/4H, Custom) with the auto-fit ladder and renamed rows; never request below the chart | INCLUDE-CORE | M11, UI |
| 4 | F3 fresh read on the HTF-closing bar for state values (bias, previous-candle class, HTF levels) | INCLUDE-CORE | M11 |
| 5 | F8 agreement math (m, A, C, n_eff) as a confidence and abstention input: g = C·A^γ, applied in a bounded form until MTF-E2 passes; the neutral rule. Whether BALANCED requires A ≥ 0.5 and C ≥ 0.5 is decided by E2's H-BAL verdict (raw T10: no measured benefit) | INCLUDE-CORE | M6 FQ, signal engine |
| 6 | F9 previous-HTF-candle race readout (zero drift, chart-bar h_rem, gated P(decided) calibration) in the table tooltip and as M4's geometric reach | INCLUDE-CORE | M4, UI, M8 |
| 7 | F6 HTF structure bias as context and ledger feature, **zero directional weight**; one HTF-direction family in the gated shadow model | INCLUDE-CORE (context) / RESEARCH-ONLY (direction) | M3, M8, UI |
| 8 | F7 HTF volatility state to M2/M1; HTF trend label display-only | INCLUDE-CORE (volatility) / INCLUDE-OPTIONAL (label) | M2, M1 |
| 9 | F11 HTF levels as candidates; tier as a measured, neutral feature | INCLUDE-CORE | M4, M8 |
| 10 | F5 `request.security_lower_tf` for ledger same-bar resolution and variance, with empty-array fallbacks | INCLUDE-OPTIONAL | M8, M1 |
| 11 | F4 provisional HTF candle (chart-built), labelled PROV, display only | INCLUDE-OPTIONAL | UI |
| 12 | F12 HTF candle-close and structure-flip alerts with measured lift | INCLUDE-OPTIONAL | Alerts |
| 13 | F10 CLV base-rate table in the tooltip | INCLUDE-OPTIONAL | UI |
| 14 | F13 HTF zones requested with `[1]`, merged into the H request | INCLUDE-OPTIONAL | M4 display |
| 15 | `request.security()` below the chart TF; drift in any side race; hand-set MTF vote weights | EXCLUDE | — |

---

## 8. Open questions and Phase 6 experiments

Pre-registered experiments (proposed IDs; to be added to the experiment registry):

| ID | Hypothesis | Outcome | Sample / horizon | Baseline | Metric and test | Pass criterion |
|---|---|---|---|---|---|---|
| MTF-E1 | HTF context (F6 bias, F7 ER, F8 m·g) adds side skill beyond zero-drift geometry | Best buy-side finalist before best sell-side finalist (BIAS-1 trials) | ES, NQ, GC, EURUSD, BTCUSD × 15m/1H; H = 30 (10 daily); prequential | f_raceH conditional, μ = 0 | ΔLL per trial; one-sided lower bound, design effect 2 | Lower bound > 0 on ≥ 3 of 5 symbols, same sign in both halves. Expected: fail (studies; E3 H3 already failed the target-hit version) |
| MTF-E2 | Forecast Quality with the agreement factor g ranks realised error | Brier of the side forecast; M7 path error at H | MTF-E1 data | FQ without g | Top-minus-bottom g tercile Brier; block bootstrap (20-trial blocks, 2,000 draws) | CI < 0 on ≥ 3 of 5 symbols; else g is display-only |
| MTF-E3 | The F2 and F3 builds are reload-invariant; FM5 and the `[1]`+`lookahead_off` row behave as derived | Confirmed outputs per bar | 3 symbols × 15m/1H × D/W; 2,000 bars; PineTS prefix runs + Bar Replay | Leaked build (must fail) | Mismatch count, exact | 0 for F2/F3; > 0 for the leaked build |
| MTF-E4 | The ledger detects a deliberately leaked HTF read | Ledger EDGE z with a leaked daily candle-direction feature | 6 CME futures 1H | Honest build | EDGE z difference | Leaked EDGE z ≥ 3 while the honest one is within ±2 (demonstrates detection power for fast features) |
| MTF-E5 | Auto-fit and data-quality guards hold on every chart | Violations: request below chart, collapsed rows, q > 0 on unavailable rows | 10 chart TFs × 4 modes × 3 symbols, plus Renko, monthly, a 30-day symbol, a holiday week | v2 `f_tfSafe` | Count, exact | 0 violations |
| MTF-E6 | Per-TF, per-third calibration of P(decided) improves F9 | (high first, low first, neither) at period end | NQ, ES, GC, EURUSD, BTCUSD; 4H and D periods | Raw f_raceH | Multi-class Brier; block bootstrap by week | CI excludes 0 on 4H periods |
| MTF-E7 | LTF resolution of same-bar double touches beats the colour rule | Ordering vs 1-minute ground truth | 6 CME futures, 5m/15m/1H, Jan-Apr 2026 | Colour rule (88.1%) | Accuracy; McNemar | +3 pp, p < 0.01, coverage ≥ 80% |
| MTF-E8 | HTF state is start-point invariant beyond a warm-up of W bars | Structure state and HTF levels | Runs starting at 5 different offsets | Full-history run | Mismatch rate after warm-up | 0 after W = 2p+2 HTF bars for structure; report learned-state drift separately |
| MTF-E9 | Re-run R7-T2/T2b as a confirmatory test with the APEX f_structure, tie-safe pivots and TradingView-aligned 4H bars | ±1.5 ATR / 30-bar race and 30-bar sign | 8 markets (ict_struct set, including BTC) + 8 random walks | Drift-matched baseline and random-walk null | Excess vs null with week-block bootstrap; Holm across 6 cells × markets | Report; any cell with Holm p < 0.05 and the same sign on CME and BTC becomes a gated ledger candidate, nothing more |

**Open questions**
1. TradingView's 4H and D alignment per asset class (exchange session vs UTC midnight) needs a live-chart check; it changes F9's numbers, not the safety of F2.
2. The residual realtime race in F3 (requested HTF feed vs chart feed on the closing tick) is documented as rare; MTF-E3's Bar Replay leg cannot reproduce it, so it remains a documented risk.
3. The "all three agree → below baseline" lean of R7-T2 on CME (−4.3 pp [−8.2, −0.6]) did **not** replicate on BTC (+1.3 pp [−0.7, +3.6]) in R7-T2b. It was found in exploration and must not be used. MTF-E9 decides whether anything remains on a pre-registered basis.
4. Whether a per-chart estimate of ρ_jk is ever stable enough to replace the R7-T3 prior in n_eff.
5. E2's H-BAL verdict (BALANCED with HTF-proxy agreement vs FAST, net of costs) should set A_min and whether BALANCED requires agreement at all. The raw E2 tables (T10) show no BALANCED − FAST difference whose CI excludes 0, for any of the 4 candidates (F8, R10 update). Pending the write-up, the default should be that BALANCED uses persistence, with MTF agreement shown as a confidence note, not as a hard gate.

---

## 9. Sources

**Official Pine v6 manual** (local mirror `scratchpad/docsrc/jabez4jc_pinescriptv6/`; opened in this session)
- `concepts/other_timeframes_and_data.md`: common characteristics and request budget (48-90), `gaps` (91-124), `ignore_invalid_symbol` (126-182), `lookahead` and its demo (192-249), dynamic and nested requests (251-472), data feeds (473-498), `request.security()` signature and timeframes (500-614), `request.security_lower_tf()` (1024-1170), custom contexts and `ticker.inherit()` (1247-1376), historical vs realtime behaviour and avoiding repainting (1378-1505).
- `concepts/repainting.md`: definitions and categories (5-54), repainting `request.security()` calls and the `noRepaintSecurity` wrapper (136-190), lower timeframes (192-200), future leak (202-220), `varip`, bar states and `timenow` (222-236), plotting in the past (238-266), dataset starting points (268-297), revision of historical data (299-303).
- `concepts/bar_states.md`: `barstate.isconfirmed` (88-102).
- `reference/request.md`: `request.security()` (202-283, including the bar-state switching example at 243-245), `request.security_lower_tf()` (284-328).
- Added by R10: `language/operators.md` (57, v6 `int / int` division), `migration_guides/to_pine_version_6.md` (330-357), `concepts/timeframes.md` (30, valid seconds multipliers), `reference/chart.md` (71-75, `chart.is_standard` is a simple bool).
- `reference/timeframe.md`: `timeframe.change()` (109-130), `timeframe.from_seconds()` (132-164), `timeframe.in_seconds()` (166-190).
- `reference/time.md`: `time_close()` (378-411).
- `reference/color.md`: `color.new(color, transp)` (105-110).
- `writing_scripts/limitations.md`: request calls (202-259), intrabars (261-271), tuple element limit (273-306).

**Unofficial mirror** (cited only as a counter-example): `scratchpad/docsrc/mmmy_pine-script-doc-v6/anti-patterns/repainting-errors.md`.

**Study reports** (`brief/study/`, combined A + B; numbers replicated by researcher B unless noted)
- `bias_dol.final.md`: §0, §1.1-1.3, §1.13, §2.1-2.3, §2.7-2.10, BIAS-1/2/3/7/8.
- `ict_struct.final.md`: §0, §1.14-1.15, §2.2-2.3 (B-ref, B1, B4, B6), S4c, ICTS-3/4/6/7.
- `quant_regime.final.md`: §0.1-0.2, §0.4, §0.9, §0.11, §1.1.
- `pine_eng.final.md`: §0, §1.1-1.2, §1.7, §1.12, §1.16, §1.20, §1.22, §2.1-2.2, §5, §6, PENG-2/9/10.
- `x1_implied_vol.md`: §0.3 (cross-session staleness of D requests on RTH indices).
- `x1_internals.md`: §3 gap table (v2's only data warning).
- `calib_ml.final.md`: finding 6 (external and confluence lifts, Holm p 0.07 and 0.11; tier unsupported), gap table (self-confluence).
- `ict_liq.final.md`: §B4 (prominence and reach).
- Literature verified by the studies and cited here: Moskowitz, Ooi & Pedersen (2012) *JFE* 104(2); Safari & Schmidhuber (2025) arXiv 2501.16772; Osler (2005) *JIMF* 24(2); Kurth, Eisler, Rej & Bouchaud (2026) arXiv 2607.01550.

**Project experiments** (`apex/research/experiments/`)
- `E3_dol_hypotheses.md`: pre-registration A.3 (H3 design), results B.0, B.1 (H1a), B.3 (H3), B.6 (H6), B.8 (multiplicity). Pre-registered, R10-checked.
- `E2_signals.md`: pre-registration only (H-BAL). Raw result tables in `apex/validation/python/experiments/E2_signals/out/report_tables.txt` (T10), read by R10; not yet written up.

**R7 tests in this session** (`scratchpad/r7_tools/`, exploratory)
- `r7_mtf.py` → `out_r7_mtf.txt` (R7-T2: MTF agreement and leak magnitude).
- `r7_mtf_boot.py` → `out_r7_mtf_boot.txt` (R7-T2b: week-block bootstrap CIs for T2; BTC 1H 2019-2025 replication). Run with a Python that has numpy and pandas (`venv_E3_dol_hypotheses`).
- `r7_mtf_corr.py` → `out_r7_mtf_corr.txt` (R7-T3: correlation of D/4H/1H states, n_eff, state-change rates).
- `out_r7_sessions.txt` (session-split check).
- **R10 re-checks** (`scratchpad/r10_r7/`, run from `r7_tools/`): `r10_mtf_holm.py` → `out_r10_mtf_holm.txt` (two-sided week-block p-values and Holm over the 10 T2b cells); `r10_winsor_neff.py` → `out_r10_winsor_neff.txt` (part B: week-block CIs for the R7-T3 ρ values and n_eff, the marginal-based independence baseline). R10 re-ran `r7_mtf.py`, `r7_mtf_boot.py` and `r7_mtf_corr.py`; all reproduce their stored outputs exactly.
- Data: `brief/study/amt_data/cme/{ES,NQ,YM,RTY,CL}/*_1h_*.csv`; `brief/study/classic_tools/btc_1h.csv` (T2b).

**Code**
- `brief/baseline_v2.pine` (frozen DOL Engine v2): 20-37, 58-82, 447-482, 506-516, 564-566, 700-796, 807-833, 915-1017, 1172-1190.
- `apex/legacy/DOL_Engine_early.pine` 285-306, 725-740, 850-876, 919-923, 978-1011; `apex/legacy/XAUUSD_Fast_Balanced_Pro.pine` 355-372.
- `apex/research/WORKSPACE_INSPECTION.md` (P01, P23, C9, rows 11-12 of the coverage map).

**Unverified in this session** (not opened; no study verified them): the "triple screen" factor-of-5 convention; realised-variance estimator literature (covered in atlas 09); per-broker FX and per-exchange crypto daily boundaries; TradingView's 4H alignment per asset class.

---

## Red-team review (R10)

Reviewer: R10, independent red team (did not write this document). Date: 2026-11-30. **Verdict: PASS WITH FIXES.** The core conclusions survive: HTF direction has no measured skill at DOL horizons; only the `[1]` + `lookahead_on` read is safe; disagreement and missing HTF data may only lower confidence. The fixes below correct one compile error, several overstated or miscounted statistics, missing edge cases, and stale experiment status. All edits are in place above and marked "R10".

**What R10 did**
- **Re-ran the R7 scripts.** `r7_mtf.py`, `r7_mtf_boot.py` and `r7_mtf_corr.py` (plus the T1 scripts shared with atlas 15) reproduce their stored outputs exactly; only a file path in a pandas warning differs. The scripts were also checked for leakage: the safe read maps each chart bar to the previous *completed* HTF bar, the race uses bars t+1…t+30 only, and the drift baseline is an independent caller with the same call mix. No lookahead was found.
- **Checked every study number quoted** against the reports: bias_dol §0, §2.2-2.3, §2.7-2.10; ict_struct §0, §1.15, §2.2-2.3, S4c, B4; quant_regime §0.1-0.2, §0.9, R1; pine_eng §1.7, §1.12, §1.22, §2.1-2.2; calib_ml finding 6; ict_liq B4. Also checked E3 H1a, H3 and H6 (`apex/research/experiments/E3_dol_hypotheses.md`, including its units of 1e-4 for ΔBrier). All matched except the items corrected below.
- **Checked the Pine claims** in the official mirror: limitations.md, repainting.md, other_timeframes_and_data.md, reference/request.md, time.md, timeframe.md, chart.md, operators.md and the v6 migration guide. Checked the line references in `baseline_v2.pine` (60-82, 463-482, 506-516, 564-567, 668, 708-796, 807-833, 923-982, 1017, 1780-1818, 1892) and the legacy files. The community-mirror counter-example (§6.2) was confirmed in the mmmy mirror.
- **Recomputed numerically:**
  - n_eff from the stated ρ: equal weights 9 / (3 + 2·0.548) = 2.197; 0.5/0.3/0.2 weights 1 / 0.4922 = 2.03.
  - The 3/n_eff overcount: 1.36-1.48.
  - The intrabar coverage table (100,000 ÷ intrabars per bar).
  - Kish's weight-only n_eff, 2.63.
  - Bootstrap p-values and Holm for the 10 T2b cells.
  - Week-block CIs for ρ_jk and n_eff.
  - The independence baseline for "all three agree".

**Changes made**
1. **F5 Pine snippet would not compile:** `timeframe.from_seconds(math.max(60, timeframe.in_seconds() / 10))` passes a fractional v6 division result to an `int` parameter. Wrapped in `int()`, as the manual's own examples do, and documented the rounding to the next valid timeframe.
2. **F6, cell count:** across the 10 T2b directional cells, **three** CIs exclude 0, not two. Bootstrap p 0.023 / 0.025 / 0.038; the smallest Holm-adjusted p is 0.23.
3. **F8, independence baseline:** the baseline for P(all three agree) = 0.408 is **0.278** with the observed marginals, not 0.25 (fair coins).
4. **F8, uncertainty of n_eff:** the "n 26,672 bars" hide that the sample holds only 38 D-state changes. Week-block CIs: ρ(D, 4H) 0.254 [0.145, 0.357]; n_eff 2.20 [2.04, 2.40] (equal weights) and 2.03 [1.88, 2.22] (0.5/0.3/0.2). Classification grade for the measured ρ set to weak.
5. **F8, edge case:** A is undefined when every row is 0; it is now set to 0 with its own label. Added the granularity consequence: with equal weights, A_min = 0.5 means "all non-zero rows agree", which would block BALANCED on about 59% of bars.
6. **F8, composition with FQ:** a bare FQ·g zeroes Forecast Quality whenever rows cancel. Suggested a bounded form until MTF-E2 passes (an R10 suggestion, flagged as such).
7. **F8, §1, §7 and open question 5, stale E2 status:** E2's raw output tables now exist (`E2_signals/out/report_tables.txt`, T10). BALANCED − FAST net R CIs include 0 for all 4 candidates. The BALANCED agreement gate is now marked as dependent on E2's write-up, not as settled.
8. **F3 and §2, grade:** the validation grade of the fresh read is downgraded from moderate to **weak**; it has only been reviewed logically, never executed.
9. **§1.1, range:** "70-82% which-first" corrected to 70-81% (17 combinations) and 75-82% at the 4-bar period open (bias_dol §0.1, §2.9).
10. **§2, wording:** "level-type hierarchy hurts 1h" softened to "slightly worse on 1h OOS (raw CI excludes 0, Holm p 0.10)".
11. **F9:** added the σ ≤ 0 / `na` case (the readout would show P(decided) = 1) and the a = 0 tie convention. Confirmed from `baseline_v2.pine` 463-465 that `f_raceH` returns P(first **and** within h), so P(decided) = p_W + p_L is valid.
12. **F10:** added the H_1 = L_1 (zero-range bar) case, where CLV divides by zero.
13. **F12:** "F9's odds" in alert text changed to a labelled geometric estimate, since it is uncalibrated until the ledger confirms it.
14. **F14:** the delayed-feed factor now reads atlas 15's *latched* flag. R10 found that the instantaneous flag is intermittent, not blind, above the delay (atlas 15 I21).
15. **Citations:** repainting.md:22 → :16 (with the exact quote); request.md:248-251 → 243-245; request.md:310 → 308; other_timeframes_and_data.md:1093 → 1094; 1499-1502 → 1503.
16. **FM9:** the dataset-alignment rules were misquoted ("minute charts align to a week"). Corrected to the manual's five rules.
17. **F8, Safari & Schmidhuber:** the paraphrase was qualified to its horizon (a few hours to years; reversed below about 15-30 min).
18. **Sources:** added the docs used by R10 and the R10 scripts.

**Classification check (E/A/D/C).** The classifications are appropriate. HTF direction is C/strong-null; agreement as a forecast is C/weak; the request mechanics are E/strong; the timeframe ratios are D/none. The only changes are the grade of the F3 validation and of the measured ρ (above). No probability label is attached to an uncalibrated quantity: F9's readout is labelled a "geometric estimate" until the ledger calibrates it.

**Unverifiable items (kept marked "unverified")**
- The "triple screen" factor of 5.
- Per-broker FX and per-exchange crypto daily boundaries.
- TradingView's 4H alignment per asset class.
- The realtime feed race in F3, which is documented as rare and not reproducible in Bar Replay.
- The exact string `timeframe.from_seconds()` returns for large non-standard counts.

**Residual concerns**
- **R7-T2 and T3 are exploratory.** They use one data vendor, about 13 months of CME 1H (four of the five symbols are correlated index futures), a simplified structure rule, and 4-bar blocks from the session open instead of TradingView-aligned 4H bars. MTF-E9 must re-run them pre-registered.
- **n_eff is built on correlations of the ±1 structure *states*.** The quantity that matters for pooling evidence is the correlation of the rows' *forecast errors*, which nobody has measured. Treat 2.0-2.2 as a rough prior.
- **The quant_regime "nothing clears 2σ" claim used in F7 rests on the null's own sampling error.** Using only the cell's SE, the D cell (+4.1 ± 3.5 vs null −4.7) sits about 2.5 SE from the null point estimate. The study's combined-error statement was not re-derived here.
- **E2's result tables have not been written up or red-teamed in `E2_signals.md`.** The BALANCED rule must wait for that.
- **F3 (fresh read), MTF-E3 and MTF-E8 have never been executed.** Every repaint-safety claim beyond the official manual's text is a logical derivation until PineTS or Bar Replay runs exist.
