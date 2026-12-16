# APEX ∞ · Forecasting Specification

- **Status:** Phase 4 forecasting specification (APEX ∞ Part XXIX deliverable "forecast logic and uncertainty"). Written 2026-12-03 by the specification writer (forecast). It specifies Module 20 (Forecast Engine) and the forecast-facing parts of M17, M21, M22, M23 and M25.
- **R-106 (user decision 2026-12-16; ARCH §20.2 R-106):** M22 and M23 are not built, so §5 (scenario lifecycle and visible invalidation) and every scenario-colour, stop or marker clause are **REMOVED by R-106** and kept for the record. M20 stands with three changes. The path, its end label and the cone are OFF by default (② toggles). The path is always grey. Its start-point class is tail-only with the length condition of R-106 item 8 (VALIDATION_PLAN DEV-56).
- **Authority:** subordinate to `apex/APEX_ARCHITECTURE.md` (cited "ARCH §n") and to `APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (cited "row N", "C-NN"; ARCH's errata to it are "A-NN"). Formulas are shared with `apex/APEX_MATHEMATICS.md` (cited "F-nn", "EX-nn", "maths AI-n") and the DOL model with `apex/APEX_DOL_SPECIFICATION.md` ("DOL §n", "DOL AI-n").
  - Where ARCH or the ledger is silent or inconsistent I do not diverge silently. A rule I had to fill is marked **[spec-fill, FI-n]**. A change I recommend but have **not** applied is listed only in §11 (Architecture issues, FI-1 … FI-16).
- **Governing specs:** APEX ∞ (`dev-notes/brief/APEX_INFINITY_SPEC.md`) §1.3, §16-§17, §19, §23-§24, §26, §33-§35; APEX ULTIMATE §14-§15 where not overridden. Control document: `APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.
- **Evidence:** experiments `apex/research/experiments/E1 … E17` (cited "E17 B3" etc.), atlas doc `apex/MARKET_KNOWLEDGE_BASE/12_forecasting.md` ("atlas 12"), prototypes `apex/research/prototypes/P1_forward_path.pine`, `P2_residual_quantiles.pine` (E14). Numbers are quoted from those sections; "computed here" marks arithmetic I recomputed (`$SP/fcst/check.py`, scratch, pure Python), never a new experimental result.
- **Verification register (read 2026-12-03; reconciled with ARCH §1.3 on 2026-12-05):**
  - verified with corrections (VC): E1, E3, E4, E5, E6, E7, E8, E9, E10, E11, E12, E15, E16, E17 (E10 and E11 on 2026-12-04; E17 by R10 + R10b on 2026-12-04; TEST evaluated twice and the Swing "H = 60 acceptable" post-TEST judgement disclosed);
  - provisional: **[P-E2]**;
  - cleared after this document was written: [P-E17] (E17 VC after R10 + R10b, resolved 2026-12-05), [P-E11] (E11 VC, 2026-12-04), [P-E14] (E14 VC, R10 2026-12-04; PineTS only, TradingView compile and Bar Replay NOT RUN) and [NR-E13] (E13 VC on DOL v2, not yet run on APEX; no "no repaint" wording before VALIDATION_PLAN AC-4/AC-7).
  - Every rule resting on a provisional item carries its flag; §10 lists what changes if a verdict reverses.
- **Not claimed:** no TradingView compile, Bar Replay, realtime alert or Profiler run; no "non-repainting" claim before the Phase 6 audit (ARCH §15).

**Notation.** t = the last confirmed chart bar (the decision bar). C, O, hi, lo = close, open, high, low. A_t = ATR14 (Wilder RMA 14 of true range) on the chart TF. H = the selected horizon in chart bars. k = bars ahead (0 … H). τ_t = ⌊time_t / Δ⌋, Δ = bar duration in ms (ARCH principle 6). s ∈ {+1, −1} = side of a live scenario (BUY = +1). ⌊x⌉ = `math.round` (ties up), ⌈x⌉ = `math.ceil`.

---

## 0. Summary

1. **Six targets, kept apart** (spec §16.2). APEX displays a forecast number only for the two targets that showed out-of-sample skill and per-horizon calibration (liquidity touch; first passage), plus the one quantity that can be estimated honestly (the range of moves). Direction gets no forecast at any horizon. Trade outcome is shown only as realised records (§1).
2. **One forward path, flat at the last confirmed close C_t, for k = 0 … H.** It is the zero-drift Expected Path, the only path with evidence behind it: 0 of 99 pre-registered tests beat it (E1 §10), 0 of 192 (E17 T5). Trend, momentum, structure, regime, session and DOL-target shaping were each tested and made the path worse or no better (§2.1).
3. **Colour = the live qualified state, not a predicted direction.** Grey in NEUTRAL; the marker colour (green/red, or blue/red) while a marker's scenario is LIVE; grey dashed for ⌈H/6⌉ bars after invalidation (ARCH §9.1, §9.5; C-08, C-31).
4. **Length = H** on the E17 grid {20, 40, 60, 80, 100, 120} (Custom adds 5, 10). Auto = 60, or 20 on 15m-30m charts (E17 B4, VC; Swing 60 on 1h is a disclosed post-TEST judgement) (ARCH §17.3).
5. **Uncertainty = the U3 cone:** per-horizon empirical quantiles of z = (C_{s+k} − C_s)/A_s, conditioned on the volatility tercile, window W_g = 33·H per tercile, 8 native anchors, √k interpolation between anchors (NOT RUN in E1; P6-F1). Shown NORMAL at n_eff ≥ 25, PROVISIONAL at 10-25, not at all below 10 (E1 §11.4-11.5; E17 B1 T5).
6. **Coverage self-check** every S = max(1, ⌊H/12⌉) bars, scored H bars later, over the last ≈ 25 independent horizons, printed as an R number with n. It can detect only gross miscoverage on one chart (§4.2).
7. **Visible invalidation:** a scenario's defining condition is its boundary I (the structural stop). Touch → "✕", grey dashed path, status text, alert. Structure breaks, opposing sweeps, shocks and regime changes do **not** withdraw it: they appear as context codes, and the cone is re-anchored on every bar anyway (E17 B3: 0 of 16 withdraw tests significant at H = 60 on TEST). That is absence of evidence, not proof of none: I3 (shock) leans negative, and on WF-dev 10 of 48 O1 tests were significant against 1 of 48 on TEST (E17 R10).
8. **Horizon identity:** every ring, prior cell, gate, record and Draw Score ring is keyed by H; changing H recomputes the chart. Nothing calibrated at one H is used at another (E17 B2: a 5-bar touch surface at 60 bars is 42-45 pp low; a 5-bar band covers 0.28-0.30).
9. **Typed text:** the cone is L2, the path an L4 statement of a null, the range check R, FQS K1; no "%" except K4 (with ±) and R (with n) (ARCH §7).
10. **Sixteen points for the lead architect** are in §11 (FI-1 … FI-16). One is high severity: FI-1 (the cone rings drop gap windows that the calibrating evidence kept). Three are medium: FI-2 (the range check never appears at H = 40), FI-4 (shock widening dropped without an errata entry) and FI-9 (path and cone on non-standard charts).

---

## 1. The six forecast targets (APEX ∞ §16.2) and what APEX displays

### 1.1 Definitions, evidence and display

All outcomes are decided from the close of the decision bar t over bars t + 1 … t + H. The registry ids are ARCH §10.1.

| # | Spec target | Exact definition in APEX | Registry | Best tested model and result (out of sample) | Displayed? | Form · type · level | Where |
|---|---|---|---|---|---|---|---|
| T1 | **Directional**: close above/below the reference after H | y = 1{C_{t+H} > C_t} | none (not registered) | E17 T1: 0/160 tests; D6 BSS −0.020 … +0.004, AUC 0.49-0.53 at every H; E1 §5: no method beats 50% or always-up; E9 0/38; E15 (b) 0/12 | **No** | no number anywhere. Path and marker colour are the live qualified state, described as such (C-31). The Classic table shows "structure state, not a forecast" (ARCH §13.2) | — |
| T2 | **Liquidity**: the selected pool traded through within H | O1: the displayed best target T, strict trade-through (hi > T for BSL, lo < T for SSL, on the tick grid; equality is not a hit, E3 A.0). O5: every probed candidate, same rule | O1, O5 | E17 T2: per-H distance surface BSS 0.083-0.256, calibrated at all 8 H in all 4 families pooled (ECE ≤ 0.027); per dataset L2 fails in 29 of 136 TEST cells, mostly CME/CL 1h (R10.5), and the skill is distance geometry: an arbitrary level at the same distance does as well (R10.4); E3 B.6-B.7 compact curve; E15 HEUR2 best. (E17 scored a touch, hi ≥ T; APEX grades its own strict outcomes, so no E17 number is transferred to the label) | **Yes** | Draw Score "DS n (rank)" K2 · L4 always; "reach ≈0.62 est." K3 · L4 in Detailed tooltips; "PoT 60b 64% ±6" K4 · L4 only after this chart's gate for O1 at this H | Clean, Classic, Detailed (DOL §10.5) |
| T3 | **First passage**: the target before the invalidation boundary, within H | (a) O2a: the up target before the down target, among races decided within H, plus "neither within H". (b) For a live marker: T before I, as part of the O7 record | O2a; O7 | E17 T3: F3 per-H logistic calibrated in 31/32 cells pooled (per dataset it fails in 24 of 136 TEST cells, R10.5); F2 zero-drift analytic race ranks within 0.034 BSS of F3 (R10) but over-predicts +4-6 pp at short H; as a "win probability" F3 has BSS −0.30 to −0.39 at H = 5 (E17 B1 T6) | **Partly** | (a) "▲ first ≈0.64 est. (distance race, zero drift); neither within 60 bars ≈0.22", K3 · L4, never K4 in v1 (no race gate; ARCH §8.5). (b) only as a realised rate "6/14 target before stop [21-67%]" (Wilson, maths AI-12), R | Detailed status tooltip, Debug; marker tooltip (R) |
| T4 | **Magnitude**: how large the move could be, normalised | abs(z_H), z_H = (C_{t+H} − C_t)/A_t; quantiles | O6 (through z) | E17 T4: tercile-conditioned quantiles add 2-6% pinball skill only on 1h and 15m at H ≥ 40; on 1m/5m per-H unconditional quantiles are as good; the Brownian √H transfer is worse in 29 of 32 cells (−0.4 to −3.7%) and never demonstrably better (on 15m at H = 80-120 +0.002 / +0.010 / +0.004, CIs spanning 0; E17 R10) | **Yes, as a range** | cone bounds L2; EM_H (typical H-bar move) L2 in the N8 and cost tooltips; never a probability | Clean (cone), tooltips |
| T5 | **Path**: how closely the realised path follows the estimated path | PMAE_H = mean_k abs(P̂(k) − C_{t+k})/A_t | O6 (coverage of the cone) | E1: 0/99, best MAE ratio 0.997 (p 0.28); E17 T5: 0/192, no ratio below 0.9975; RW PMAE at H = 60: 3.03 (1m) / 3.14 (5m) / 3.35 (15m) / 3.23 ATR (1h) | **Yes** | the flat Expected Path, an L4 statement of a null ("no drift detected"); its honest companion is the cone; its live check is the range check (R · L2). No path-error number is shown: the drawn path *is* the baseline, so its skill against the baseline is 0 by construction | Clean |
| T6 | **Trade outcome**: positive net performance after costs | net R under the O7 fills (ARCH §12.8) | O7 | none positive: E17 T6 no positive net R in any of 32 cells, CI below 0 in 22 (5m at H ≥ 20 and 15m at H = 20-80 indistinguishable from 0), DSR ≤ 0.036; E2 C3 −0.086 R [−0.146, −0.029] [P-E2]; E16 0/59; E15 (c) 0/12 | **Only as records** | R: live marker ledger, mirror, placebo, three-way verdict; the offline tested record as static text [P-E2] | marker tooltip, alerts, Debug |

APEX ULTIMATE §15's outcome list maps here: "target reached within H" = O1; "stop before target" and "neither" = O2a / O7; "forecast direction correct after H" = T1 (measured offline, never displayed); "liquidity pool reached" = O5.

### 1.2 The firewall: what may never be used as evidence for what (spec §16.2 last line)

| Never present … | … as evidence of | Why | Enforced by |
|---|---|---|---|
| a touch estimate (K3) or calibrated PoT (K4) | a win, a trade's quality, or a direction | E17 D.2; T6 net < 0 while touch skill is large; toward-nearest travel 49.4-53.0% (E3 H1b) | no reach number on markers or alerts (ARCH §12.7; DOL §10.7) |
| the race P↑ (T3a) | direction | it is distance geometry: the nearer level wins 66-70%, within 2 pp of b/(a + b) (E8 P1c; E3 H1a) | never called "directional score" in the UI (ARCH §7.4) |
| F3/F2 first-passage numbers | a win probability | BSS −0.30 to −0.39 at H = 5 (E17 B1 T6) | not computed for markers in v1 |
| the Draw Score | a probability | it is a temporal percentile rank, K2 | "rank" visible; no "%" (ARCH §7.1, §8.4) |
| a good range check (O6) | calibrated reach (O1/O5) | different outcomes, different gates | the K4 gate reads only O1/O5 statistics (ARCH §10.5) |
| the cone's asymmetry or the target's position in it | direction or reach | quantiles of past moves carry the window's past drift (E1 §8.1: q50 exceedance 0.41-0.43 on CME 1h at k = 120), and a drift method using past mean moves failed (E1 a2, e) | tooltip wording §8.3; target percentile not built (FI-5) |
| the path or marker colour | a direction forecast | C-31; E1 R.7 #6: the structure-bias colour pointed the wrong way on CME 1h (MZ slope −0.90 [−1.48, −0.31], post hoc) | path-end tooltip (§8.1) |
| the live marker record | future profitability, or an upgrade of the tested record | spec §35.24; on one chart the difference CS is ≥ ±0.39 R wide (maths AI-10) | verdict words only through the builder, ≥ 30 markers and ≥ 20 blocks (ARCH §12.8) |
| a result at one horizon | the same result at another | E17 B2 | §6 |

---

## 2. The forward path (spec §16.3, §23.1; ULTIMATE §14)

### 2.1 Component audit: why the path is flat

Spec §16.3 and ULTIMATE §14.1-14.2 list the components a conditional path should consider. Each was tested; the path keeps only what carried information, and that information enters the **width**, never the centre.

| Component | Test | Out-of-sample result | Role in APEX |
|---|---|---|---|
| Current price | — | the anchor | P^E(0) = C_t |
| Trend: rolling OLS extrapolation (b50/b100/b200/bL100) | E1 b; E17 P1/P2 | 7-118% worse than the RW (E1); 3-42% worse (E17); shrink coefficients change sign across instruments | excluded (row 191) |
| Trend: Kalman local linear trend | E17 P3/P4 | MLE slope noise q_β ≈ 1e-9 to 3e-3·ATR: the slope is frozen on the 10 CME/NQL datasets (a genuine likelihood result) but interior on BTC_1h (2.6e-3) and CL_1h (1.2e-3, flat likelihood); ratios 0.9975-1.065, and the deviation from the RW is the extrapolated training-drift slope, not the level offset (E17 R10.3) | excluded |
| Momentum and momentum decay (c0, c) | E1 c0, c | c0 6-23% worse (significant); c ≈ RW with unstable fitted signs (E1 R.7 #1) | excluded |
| Structure / regime / state drift (e; P5/P6) | E1 e; E17 P5/P6 | E1 e 1-5% worse OOS, significantly in 2/9 cells (looked 6% better IS); E17 −0.2 to +0.8% | excluded |
| Volatility | E1 d (vol-scaled drift), U0-U4 | drift via volatility fails; conditioning the **band** on the tercile removes the 13-27 pp tercile mis-sizing (E1 §8.1) | width only (U3 cone, §3) |
| DOL target (target-aware bridge, f) | E1 f | 2-7% worse, significant in 8/9 cells after R10's widened CIs (E1 R.7 #4) | excluded as the path; the targets are separate labelled overlays (DOL spec) |
| Competing targets | E8 P1c; E3 H1a | geometry only (race) | K3 race in Detailed (T3a), never the path |
| Session / time of day | E1 d clock drift; U2 clock bands | clock drift fails; U2 fails CME 1h (k = 20 coverage 0.746) | none in v1 |
| Historical conditional behaviour | E1 a2, e; U3 | mean-drift baselines fail; conditional quantiles calibrate | width only |
| HTF alignment | atlas 12 §3.21 (R10); E11 (VC) | no accuracy effect | excluded |
| Shrinkage blend of all of the above (g) | E1 g | converges to the RW (best RMSE 0.995, n.s.) | excluded; the RW is the simpler equal |

Promotion rule for any future drift (E1 §11.9): it may replace zero drift only if it passes E1 §1.5 on the same harness (Holm-corrected pooled DM on a holdout, a majority of symbols better, the same sign on WF-dev, ≥ 2% MAE gain), and then on fresh data.

**Spec §23.1 "if the most likely path is non-linear, represent it using a controlled and documented method":** the conditional median path is flat; the non-linear element is the cone, whose bounds grow with k by the per-anchor empirical quantiles (§3.3-3.5).

### 2.2 Construction (ARCH §9.1; F-36)

```
x0      = bar_index of t (the last confirmed bar)
P^E(k)  = C_t                       for k = 0 … H     (Expected Path; zero drift)
points  = [chart.point.new(time_t, x0, C_t), chart.point.new(na, x0 + H, C_t)]   (2 collinear points; xloc.bar_index)
```

- It is **not** the rolling q50 of the cone. The trailing q50 carried the development period's rally (E1 §8.1), so a q50 line could slope while its label denies drift.
- Future x: x0 + H ≤ x0 + 120 < the 500-bar future limit (ARCH §13.5). `xloc.bar_index` only (OT §5 R-13 (a): PineTS returns na for a negative `bars_back`, so `bar_time` futures cannot be tested; E14's proposed "R-11" is another register entry).
- One polyline (ARCH §16.3: 2 polylines in total, path and cone). Two points are sufficient for a flat line; P1 used H + 1 collinear points, which is equivalent.

### 2.3 Colour and style (the only state the path carries)

| Scenario display state (ARCH §6.3 signal machine) | Path style | Path colour | Width | Cone fill |
|---|---|---|---|---|
| NEUTRAL (incl. BALANCED PENDING, N18) | dotted | grey #8A8F98 | 2 | grey, 92% transparency |
| LIVE BUY | dotted | bullish marker colour: #00C853 (Green/Red) or #2962FF (Blue/Red) | 3 | the path colour, 90% transparency |
| LIVE SELL | dotted | #FF1744 | 3 | as above |
| INVALIDATED, for ⌈H/6⌉ bars | **dashed** | grey #8A8F98 | 2 | grey 92% |
| TARGET, EXPIRED | dotted | grey | 2 | grey 92% |
| REPLACED | the new scenario's style | the new scenario's colour | 3 | — |

- The palette follows user decision 3 and the "Up colour: green (Western) / red (East Asian)" theme, which swaps colours only (ARCH §13.3).
- **Colour meaning** (C-31): it says a qualified liquidity-draw state is live on that side. It is never a predicted direction. A target line or Classic zone takes the **target's side** colour; marker, path and cone take the **scenario's** colour; the tooltip explains when they differ (ARCH §13.3; WI C6).
- The Classic DOL look keeps the path, cone and status line ON by default (ARCH §13.2; user question Q1 open, ARCH §22.1).

### 2.4 Length

Path length = H bars (k = 0 … H). H comes from the horizon input (§7.1): Auto | 20 | 40 | 60 | 80 | 100 | 120; Custom adds 5 and 10. Spec §23.1 "default 60, approximately 20-120" is met by the grid; the Custom 5/10 values lie below it (FI-7).

### 2.5 Update schedule (spec §23.1 "clearly defined model-update schedule"; ARCH §4.3, §13.5)

- State (rings, coverage, scenario) updates inside `if barstate.isconfirmed and dataOK`, once per confirmed bar.
- Path and cone polylines are deleted and re-created **only** on `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` and **only** when the signature changes: (x0, C_t, H, display state, cone status, the drawn quantiles rounded to the tick). Polylines have no setters (E14 P1).
- Realtime ticks move nothing on the default chart: the path stays anchored at the last confirmed close (ARCH §4.3 V5).
- The path-end label is a persistent `label` moved with setters on `barstate.islast`; its text is built from the last confirmed bar's state, never from the forming bar (ARCH §15 rule 8; E14 R10: P3's last-bar label, built from live values, changed its text within the bar on 11 of 12 bars without saying so).
- Prefix behaviour: P1 was IDENTICAL at 3 cuts, its drawn points equal the formula to 2e-15 (E14 P1; VC in PineTS, TradingView NOT RUN).

### 2.6 What is not drawn (ARCH §9.1, §18)

- No sloped "scenario bridge" toward a target or toward the median move (A-11): its slope encodes no measured information; the median abs move at H = 60 (3.2-3.6 ATR, E17 T4) overshoots typical targets of 1.6-2.4 ATR; and it would sit on a class with negative tested expectancy (E17 T6). Reopened only on user request after seeing the product (falsifier W2).
- No target-perfect straight line (spec §23.1), no zigzags, no second projection, no frozen fan (§3.9), no Gaussian or √H band (E1 U1/U4 fail; E17 B2).

---

## 3. The empirical uncertainty band (U3 cone)

### 3.1 Inputs (ARCH §9.2; F-37; E1 §11.4)

- **Standardised move:** z_k(s) = (C_{s+k} − C_s)/A_s, in ATR14 of the origin bar (L2).
- **Volatility tercile:** π_t = `ta.percentrank(A/C, 500)`; g_t = 0 if π_t < 33.33, 1 if π_t < 66.67, else 2 (E1 §1.2; implemented on ATR14/close in `e1_eval.py` L167 and in E14 P2). It is **not** deseasonalised: this is the tested U3 variable. (The Hys-B regime label uses a different, deseasonalised percentile on charts ≤ 1h; ARCH §6.3. E17 cut the raw ATR14 percentile instead, which differs only through the 500-bar price drift.)
- **Validity:** g needs 500 bars; warm-up ends at bar 513 (ARCH §4.2 E0).

### 3.2 Rings and the window rule

On every confirmed bar t and each anchor k ∈ K(H) (§3.3), with origin s = t − k:

```
skip if A_s ≤ 0 or na, or g_s is na, or a HOLE flag lies in (s, t]            (ARCH §9.2 as amended by RT_math; FI-1: GAP windows kept)
z = (close − close[k]) / atr14[k]          → push into R_{k, g[k]}
```

- Values come from Pine's own history (`close[k]`, `atr14[k]`, `g[k]`), so no origin queue is needed (E14 P2).
- Capacity **W_g = 33·H** per (anchor, tercile) ring: push until full, then overwrite the oldest; no na pre-fill (E1 §11.4).
- **Why 33·H (the window rule):** overlapping k-step moves are dependent, so a window of W origins holds only about c = W/k independent outcomes. Coverage reaches 0.776-0.799 once c ≥ 25, and tercile balance holds within 0.76-0.83 (E1 §8.3, post hoc on a seen holdout; R10 qualifier). At c = 5 an "80%" band covers 0.68-0.79. 33 gives margin above 25. Minimum pre-registered result: at W = 2000, U3 meets ±5 pp on CME 5m and CME 1h, not on BTC at k = 120 (0.744, c ≈ 5.6; E1 §8.1, §9.3).
- Memory: 8 anchors × 3 terciles = 24 `QBuf` rings ≤ 33·120 = 3,960 floats each, ≈ 95,000 in total at H = 120; every array < 100,000 elements (ARCH §6.4; maths EX-13/F-37).

### 3.3 Anchors (native per-horizon quantiles)

K(H) = {1, 3, ⌊H/6⌉, ⌊H/3⌉, ⌊H/2⌉, ⌊2H/3⌉, ⌊5H/6⌉, H}, de-duplicated (ARCH §9.2; atlas 12 §3.13 8-anchor set). Computed here:

| H | 5 | 10 | 20 | 40 | 60 | 80 | 100 | 120 |
|---|---|---|---|---|---|---|---|---|
| K(H) | 1, 2, 3, 4, 5 | 1, 2, 3, 5, 7, 8, 10 | 1, 3, 7, 10, 13, 17, 20 | 1, 3, 7, 13, 20, 27, 33, 40 | 1, 3, 10, 20, 30, 40, 50, 60 | 1, 3, 13, 27, 40, 53, 67, 80 | 1, 3, 17, 33, 50, 67, 83, 100 | 1, 3, 20, 40, 60, 80, 100, 120 |

Every anchor is its own horizon-specific empirical distribution: the cone at k = 10 inside an H = 60 cone is a native 10-bar quantile, not a rescaled 60-bar one (§6.3).

### 3.4 Per-horizon quantiles

- **Estimator:** Hazen (Hyndman-Fan type 5), Q(p) for p ∈ {10, 50, 90} (F-38; E14 P2 parity with `array.percentile_linear_interpolation` within 1e-10 in PineTS; E14 VC, TradingView NOT RUN).
- **k = H:** an incrementally maintained sorted mirror per tercile gives O(1) quantiles on every confirmed bar. They feed the coverage check (§4), M_{H,g} and EM_H (§3.7), the marker's "Range" line and data-window plots 13-14. On U0 bars plots 13-14 show the pooled band, which equals the drawn U0 polygon. It is computed every U0 bar by merging the three terciles' k = H mirrors (ARCH §20.2 R-36).
- **Other anchors:** sorted once on the last bar, O(W log W) each (A-19). BUILD_PLAN S11 checks mirror = re-sort parity on every bar of a 3,000-bar window.

### 3.5 Between anchors: √k interpolation (NOT RUN in E1; P6-F1)

For k_a < k < k_b adjacent anchors, with Q̃_0 = 0 (F-39):

```
Q̃_k(p) = Q̂_{k_a}(p) + (Q̂_{k_b}(p) − Q̂_{k_a}(p)) · (√k − √k_a) / (√k_b − √k_a)
```

- Exact for a √k law. Under a k^0.55 / k^0.7 law the relative error at k = 25 between anchors 20 and 30 is +0.06% / +0.28% (computed here; EX-14). The measured width exponent α is 0.39-0.77 (E17 B4), so the shape assumption acts only inside one anchor gap.
- Exploratory evidence (atlas 12 [R8-I], post hoc on seen data): with the 8 anchors, coverage at interpolated k is within 0.6 pp (H = 60) and 1.0 pp (H = 120) of direct per-k quantiles; a single anchor with √(k/H) scaling over-covers short k by up to 6.3 pp and fails.
- If P6-F1 fails (> 2 pp, ARCH §19.2), draw the anchors only (a polygon through the anchor points).

### 3.6 Drawn cone and status

```
lower(k) = C_t + A_t · Q̃_{k, g_t}(10),   upper(k) = C_t + A_t · Q̃_{k, g_t}(90),   k = 0 … H
polygon  = upper(0 … H) then lower(H … 0)        (one closed polyline, 2(H + 1) ≤ 242 points; limit 10,000)
```

- Re-anchored at (C_t, A_t, g_t) on every confirmed bar; never a frozen fan from a scenario origin (E17 B3: −10 to −25 pp of coverage at H = 60 after I1-I3 events, −15 to −42 pp at H = 20; VC).
- **Status** from the current tercile's k = H ring, n_eff = size(R_{H, g_t})/H (ARCH §6.3; E1 §11.5):

| Status | Condition | Drawn | Text |
|---|---|---|---|
| NORMAL | n_eff ≥ 25 | fill, no outline | — |
| PROVISIONAL | 10 ≤ n_eff < 25 | fill + dashed outline **[spec-fill, FI-16: outline in the path colour at 50% transparency, width 1]** | "range provisional (n_eff 14)"; expected coverage ≈ 0.74-0.80 (E1 §8.3, §11.5) for n_eff-provisional cones only; a capped cone (cap rows below) shows its cap text and claims no expected coverage |
| U0 | the current tercile's n_eff < 10 but the pooled count Σ_g size(R_{H,g})/H ≥ 10 (maths AI-6, adopted) | as NORMAL/PROVISIONAL on the pooled n_eff, quantiles from the three rings pooled (sorted on the last bar) | "not regime-adjusted" (at W = 2000 U0 is 2-18 pp low in the low tercile, 3.5-9 pp high in the high tercile, E1 §11.4) |
| NONE | pooled n_eff < 10 | no polygon | "not enough history for a range (needs ≈ N more bars)", N = 10·H − Σ_g size(R_{H,g}): one origin per bar, and the U0 band appears at a pooled count of 10·H. **RT_math pass 2:** the spec-fill N = 3·(10·H − size(R_{H,g_t})) (FI-16) counts the bars until the *current tercile* reaches PROVISIONAL; it overstated the wait for a band by up to 20·H bars (100 vs 1,290 bars at H = 60, 500 pooled, 170 in the tercile). That per-tercile count stays the **N7** marker reason, because the V check needs the current tercile at PROVISIONAL |
| cap | chart TF 15m-30m and H > 20 | status capped at PROVISIONAL; text "range provisional beyond 20 bars on 15m (E17)" | E17 B1 T5: on 15m terminal coverage fails at H ≥ 40 on TEST (low tercile 0.89-0.90, high 0.73-0.77; NQL_15m also per dataset, R10.5; VC); 30m is an extrapolation of a 15m-only, single-dataset result |
| cap (CME) | asset class EQIDX or ENERGY, chart TF 5m to 1h, H ≥ 40 | status capped at PROVISIONAL; text "range provisional beyond 40 bars on CME 5m-1h (E17)"; no expected coverage claimed | E17 R10.5 / R10b (descriptive, post-TEST): per-dataset DEV-fitted bands fail ±5/±8 pp on TEST in every CME 5m set at H ≥ 40-60 (0.69-0.75 at H = 120, tercile minima 0.57), YM_1h at every H (0.70-0.76), ES_1h at H = 10-80, CL_1h at H ≥ 40; Part D item 5 [R10b]: "treat the CME 5m/1h cone beyond about 40 bars as provisional". E1's trailing-window coverage is pooled and post hoc. Lifted per root and TF only when VP-D4 shows ±5 pp pooled and ±8 pp per tercile at n_eff ≥ 25 on fresh data (ARCH §6.3) |

- **Where the status text goes** **[spec-fill, FI-16]:** line 2 of the path-end label (§8.1), empty in NORMAL. Status also enters the marker check V (ARCH §12.2: NORMAL or PROVISIONAL required by default; "Full" is an input) and FQS (§4.3).
- **History needed** (≈ 75·H + 500 + H bars for NORMAL; ≈ 30·H + 500 + H for PROVISIONAL; terciles ≈ 1/3 of origins; computed here, = ARCH §9.2 and EX-15): §7.3.
- **Orientation values (not shipped; APEX computes its own per chart):** E17 B4 DEV-fitted U3 [q10, q90] of z_60 by tercile (low / mid / high): NQL 1m [−6.79, +6.84] / [−6.70, +6.91] / [−6.71, +6.59]; NQL 5m [−8.60, +8.70] / [−9.31, +9.83] / [−5.18, +5.54]; NQL 1h [−9.42, +10.33] / [−7.48, +9.19] / [−5.80, +7.40]. E1 §11.2: the 80% band at H = 60 is ≈ 14-16 ATR wide. Phase 5/6 sanity checks may compare against these.

### 3.7 Magnitude: typical move and horizon usability (T4)

- **M_{H,g}** = Hazen median of abs(z) over R_{H,g} (F-41). **EM_H = A_t·M_{H,g_t}** (ARCH §9.3; A-18). Typical value at H = 60: 3.2-3.6 ATR (E17 T4: 3.3-3.6).
- **Fallback** while the current tercile's k = H ring has n_eff < 10: EM_H = A_t·0.42156·√H, labelled "model" (0.42156 = Φ⁻¹(0.75)·0.625, the zero-drift median abs move with σ₁ = 0.625 ATR per bar; E4 R4; EX-01). It cannot decide a marker: with n_eff < 10 the V check already fails (N7 precedes N8 in ARCH §12.3).
- **Horizon usability:** CMR_H = c/EM_H; CMR_H > 0.10 prints "H too short for costs" and blocks markers (N8; E17 A7 (c), B4: below the usable ranges a round trip exceeds 10% of the median move, e.g. 1m H = 5 23-31%). The fixed-contract CMR bands are a separate cost question (maths AI-1).
- EM_H is never shown with "%" and never as a probability.

### 3.8 Wording (ARCH §9.2; E17 D.5)

- "80% of closes H bars ahead fell inside this range." This describes this chart's past (the band is the q10-q90 of past H-bar moves), not a promise: the cone tooltip adds "past coverage on this chart, not a promise: out of sample, coverage ran lower on some markets in testing (CME 5m beyond 40 bars, CME 1h: as low as 0.69; E17)", with no "%" outside the whitelisted phrase (L-PCT). Per dataset, E17's DEV-fitted bands failed the ±5/±8 pp rule on TEST in 49 of 136 dataset × H cells (R10.5). Never "the path stays inside": the share of realised paths entirely inside the pointwise band is 0.54-0.59 at H = 5 and 0.17-0.27 at H = 120 (E17 B1 T5).
- Never "80% confidence", "probability", "expected range" or "will".

### 3.9 Known limits of the cone (stated, not hidden)

| Limit | Evidence | v1 handling |
|---|---|---|
| Pointwise band, not a path envelope | E17 D.5 | wording §3.8 |
| Under-coverage after volatility shocks, even re-anchored | E17 B3 (descriptive): −11 pp (15m), −3 pp (5m) at H = 60; −17 / −9 / −6 / −1 pp at H = 20 (15m / 5m / 1m / 1h) | markers blocked ⌈H/4⌉ bars after a TR ≥ 3·A[1] bar (N6); widening OPTIONAL-OFF in the ledger but not in ARCH (FI-4) |
| Residual 1-2 pp under-coverage at k = 120 even at c = 50 | E1 §8.3 (0.781-0.787); E17 1h U3 0.785 at H = 120 (pooled) | wording kept at "80%"; FI-14 proposes a tooltip note |
| Per-instrument out-of-sample under-coverage | E17 R10.5 (descriptive; static DEV fits on short TEST windows, no multiplicity control): 49 of 136 dataset × H cells fail ±5/±8 pp; every CME 5m set at H ≥ 40-60 (0.69-0.75 at H = 120), YM_1h at every H (0.70-0.76), ES_1h at H = 10-80 (0.69 at H = 40), CL_1h at H ≥ 40; NQL_1h over-covers (0.85-0.86 at H = 20-60); all five 1m sets pass. APEX's trailing per-chart window is untested per instrument (E1's 0.776-0.799 at c ≥ 25 is pooled, post hoc) | CME 5m-1h status capped at PROVISIONAL at H ≥ 40 (§3.6 cap (CME)); tooltip caveat (§3.8); the self-check cannot detect a 0.69-0.75 shortfall at n_eff 25 (§4.2); VP-D4 reports these cells separately; DATA_LIMITATIONS N21 |
| Window drift inside the quantiles (asymmetric, possibly tilted cone) | E1 §8.1 | tooltip §8.3; FI-11 |
| Gap windows dropped from the rings | ARCH §9.2 vs E1/E17/P2 construction | FI-1 |
| One chart, one history | E1 §12 (one regime per instrument) | live self-check (§4) |

---

## 4. Coverage self-check and Forecast Quality

### 4.1 Origins and scoring (ARCH §9.3; F-42; registry O6)

```
S      = max(1, ⌊H/12⌉)                                    (5 at H = 60, 10 at H = 120)
origin at t  ⇔  τ_t mod S = 0  and  bar ≥ 513  and  cone status(t) ∈ {NORMAL, PROVISIONAL}      [status clause: spec-fill, FI-13]
freeze  q10 = Q_{H,g_t}(10), q90 = Q_{H,g_t}(90), g_t, status, C_t, A_t, τ_t
score   H bars later:  z = (C_{t+H} − C_t)/A_t;  cover = 1{q10 ≤ z ≤ q90};  below = 1{z < q10};  above = 1{z > q90}
ring    N_cov = ⌈25·H/S⌉ origins                         [⌈⌉ not ⌊⌉: FI-2]
ĉ       = mean(cover) over the ring (and per tercile, and per frozen status);  n_eff,cov = count·S/H
interval Wilson 95% on n_eff,cov
```

- Strides are keyed on τ, never `bar_index` (principle 6), so two charts with enough history score the same origins.
- If the engine does not run on the scoring bar (`dataOK` false), score on the first later engine bar with offset j via `close[j]`; discard and count an origin whose window holds a HOLE (maths AI-8, adopted; the GAP part is FI-1).
- Origins issued in U0 or NONE are not scored, because no per-tercile band was displayed **[spec-fill, FI-13]**. Per-status ĉ (NORMAL vs PROVISIONAL) is reported in Debug; it is the live counterpart of P6-M3.
- N_cov and n_eff,cov at full ring (computed here): H = 20: 250 / 25.0; 40: **334 / 25.05** (⌊⌉ would give 333 / 24.975 and the readout would never leave "calibrating"); 60: 300 / 25.0; 80: 286 / 25.03; 100: 313 / 25.04; 120: 300 / 25.0; Custom 5: 125; 10: 250.

### 4.2 Display and what it can detect

| Condition | Detailed info table / tooltip | Data window plot 15 |
|---|---|---|
| n_eff,cov < 25 | "range check: calibrating (n_eff 14)" | na **[spec-fill, FI-16]** |
| n_eff,cov ≥ 25 | "range check: 77% [58-89%] inside the 80% band (last 25 horizons) [R]" with the Wilson interval inline; the tooltip adds the below/above tail rates and the detection limit ("at 25 horizons only a share ≤ 0.64 or ≥ 0.96 is distinguishable from 0.80") | ĉ |
| Debug | ĉ overall, per tercile, per status; tail rates; n_eff | — |

- **Detection power on one chart (computed here):** at n_eff,cov = 25 the 95% Wilson interval excludes 0.80 only if ĉ ≤ 0.643 or ĉ ≥ 0.957 (at 50: ≤ 0.689 / ≥ 0.911). E.g. 0.77 → [0.576, 0.892] (EX-29). The self-check therefore catches gross failures only; calibration claims rest on E1's and E17's pooled results and P6-F1, not on this readout. Per instrument, E17's out-of-sample shortfalls (0.69-0.75 on CME 5m beyond 40 bars, R10.5) lie inside this blind zone, so a reading near 80% does not confirm calibration there. The user guide must say so.
- Falsifier W5 (ARCH §23.2): live coverage < 0.74 at n_eff ≥ 25 on fresh data → label that pool "≈ x% observed" or widen by a documented factor. This is a Phase 6 decision on pooled data, not an on-chart automatic rule (FI-11 discusses an on-chart wording option).

### 4.3 Forecast Quality Score (spec §33 "forecast score"; ARCH §9.3; F-43; C-29)

```
FQS    = 100 · Q_n · Q_cov · Q_data · Q_reg                                  (K1 · L4)
Q_n    = min(1, n_eff,cone / 25)                     n_eff,cone = size(R_{H,g_t})/H        [which n_eff: FI-3]
ĉ_s    = (n_eff,cov · ĉ + 25 · 0.80) / (n_eff,cov + 25)                          (shrunk toward nominal)
Q_cov  = max(0, 1 − abs(ĉ_s − 0.80)/0.10)
Q_data = 1 − (share of the last H bars carrying an M01 integrity flag)
Q_reg  = 1 if g has been unchanged for ≥ ⌈H/6⌉ bars, else 0.8
```

- Shown as "forecast quality 50 (score)" in the Detailed tooltip and Debug, never with "%", never on markers. It never uses directional or MTF agreement (C-29; E1 §11.7). It does not gate anything.
- Its meaning is unvalidated: no test shows that it ranks future coverage error (atlas 12 F10 is not in ARCH §19.2; FI-15).

---

## 5. Scenario lifecycle and visible invalidation (spec §16.4, §23.1; ARCH §9.5, §12.6-12.8)

### 5.1 What a scenario is, and its defining condition

- A **scenario** exists only while a marker's record is LIVE (ARCH §9.5). It holds (s, key(T), T, I, C_decision, emit time, H) frozen at the decision bar (BALANCED: decision t, emission t + 1; ARCH §12.4).
- **Defining condition = the boundary I**, the structural stop: the nearest opposite-side Active pool at 0.5-8 ATR (ARCH §11.1; E17 A3 geometry, VC; A12 §3.14 floor). When I is touched before T, the first-passage scenario has resolved against itself (E17 B4 rule 1: definitional, not a test).
- In NEUTRAL there is no scenario. The flat path then states only "no drift detected"; its defining conditions are valid confirmed data and a valid A_t (§5.5).

### 5.2 Events and what the trader sees (all decided at a confirmed close; O7 conventions so the display matches the ledger)

| Event (scenario side s = +1 shown; SELL mirrored) | Rule | Display | Alert class (ARCH §14) |
|---|---|---|---|
| Emission | ARCH §12.2-12.4 | marker; path and cone in the marker colour; target line solid; invalidation line "INVALIDATION 21,346.25 · 2.1 ATR"; status "▲ BUY STATE · not an edge"; status line 2 "stop 21,346 · CRR′ 0.03 · 80% range 21,180-21,620" | 1 / 2 |
| **Invalidated** | lo ≤ I on a bar from the entry bar on (a gap through I counts) | "✕" tag at I on this bar; path grey **dashed** for ⌈H/6⌉ bars; status "✕ BUY state invalidated at 21,346.25"; plan lines removed | 3 |
| Target reached | hi ≥ T + tick (one-tick trade-through; a gap through counts) | "✓" tag at T; path grey; target label "PDH ✓ swept" for 3 bars | 4 |
| Both on one bar | stop first (E17 T6; O7) | as Invalidated | 3 |
| Expired | no T or I by the close of the emission bar + H | "EXP" tag at that close; path grey | 6 (OFF) |
| Replaced | an opposite marker emits | "↺" tag; the new scenario takes over the display; the old O7 record keeps resolving | 5 |
| Invalid fill | the entry open is already beyond I or T | the display resolves by the same price event (✕ or ✓) and the tag tooltip adds "no fill: opened beyond the stop/target (ledger: invalid fill, counted)" **[spec-fill, FI-16]** | 3 / 4 |

- **Why touch for I and trade-through for T:** these are E17 T6's fill rules, so the live record is comparable with the quoted tested record; the strict-stop/close-entry variant flattered the live record (ARCH §12.8).
- The dashed grey window ⌈H/6⌉ (10 bars at H = 60) makes the invalidation visible after the fact, satisfying "do not continue displaying a forecast after its defining conditions have clearly failed" (spec §16.4) without deleting the history of what was shown.

### 5.3 The spec §16.4 examples: re-anchor, never withdraw (E17 B3, VC; C-09; rows 186, 195-196)

| Spec example | APEX event (E17 A6) | TEST result at H = 60 | APEX action while LIVE |
|---|---|---|---|
| Confirmed structural break against the scenario | I1: the length-5 structure bias flips to −s | O1 excess reach over geometry +0.007 / −0.023 / +0.039 / +0.021 (1m / 5m / 15m / 1h), every CI includes 0; fires on 15% of pending scenarios within 5 bars, 72-76% within 30 | context code SC1 **[spec-fill, FI-12]**; no withdrawal |
| Opposing sweep with confirmed displacement | I2 | −0.009 / −0.011 / −0.003 / −0.007, n.s. | SC2; no withdrawal |
| Volatility shock | I3: TR ≥ 3·A[u−1] | −0.029 / −0.008 / −0.043 / −0.039, n.s. (WF-dev passed on 15m/1h under the SE p only; did not replicate on TEST; E17 C4) | SC3; no withdrawal; the shock window ⌈H/4⌉ blocks new markers (N6) |
| Regime change | I4: Hys-B state differs from the origin's | +0.004 / −0.029 / −0.014 / −0.002, n.s.; no coverage effect | SC4; no withdrawal |
| Loss of directional persistence | I5 (exploratory): EMA20 falls 3 bars | fires on 38-42% within 5 bars, 93-95% within 30; O1 n.s.; O2 mixed | not computed |

- Pre-registered totals: O1 1 of 48 significant (15m, H = 120, I2), **0 of 16 at H = 60**; O2 0 of 48. **No rule justifies withdrawal** (E17 B3, A6 rule).
- Invalidated scenarios do reach their target less often in raw terms (−5 to −15 pp), but no evidence of information beyond the new geometry at the landmark was found (none passes the pre-registered withdraw test; I3 leans negative, E17 R10); APEX's per-bar recomputation of distance-based numbers already absorbs it (E17 B4 rule 2).
- **Re-anchoring** passes for I1, I2, I3 in 4/4 families: a cone from the scenario origin under-covers by 10-25 pp; a re-anchored cone restores 0.74-0.81. APEX re-anchors on every bar regardless, so no event-specific action is needed.
- **Context codes SC1-SC4** **[spec-fill, FI-12]:** one bit each on the live `Scen`, set on the first confirmed bar the event occurs after emission. Shown in the status tooltip and the Detailed info table as "context: structure broke against the BUY state at 14:50 · no reach effect beyond distance found in testing (E17) [L3]". Never in Clean text, never in alerts, never a score.

### 5.4 Spec ULTIMATE §14 Q4 "What could invalidate that scenario?"

Answered in Clean by the invalidation line and price while LIVE (L3), and in Detailed by the leading side's invalidation line even in NEUTRAL (ARCH §13.1). The marker tooltip states the stop rule in words: "structural: nearest sell-side pool ≥ 0.5 ATR" (ARCH §12.7).

### 5.5 The NEUTRAL path's validity **[spec-fill, FI-9]**

- Path and cone are drawn only when the last confirmed bar ran the engine (`dataOK` true, A_t valid) on a standard chart (`chart.is_standard`).
- Otherwise both are hidden and the status line shows the data-quality reason ("forecast off: non-standard chart", or the DQ chip reason). On Heikin Ashi, Renko and similar charts `close` is synthetic, so a flat line at it and a cone of its z values would describe prices that never traded (ARCH §15 rule 14 already removes markers and ledgers there).

---

## 6. Multi-horizon behaviour (spec §16.1: "never transfer a 5-bar calibration result to a 60-bar prediction")

### 6.1 Horizon identity (ARCH §9.4; E17 D.1)

One H is active per chart. Everything learned or shipped is keyed by it:

| Keyed by H | How |
|---|---|
| cone rings, anchors, sorted mirrors | K(H), W_g = 33·H |
| coverage ring | S(H), N_cov(H) |
| prior cell | RESEARCH only at H = 60 (EQIDX/ENERGY ≤ 15m); p₀(d, H) elsewhere (ARCH §8.2) |
| OE50 shifts, calibration blocks, the K4 gate | per (outcome, H); W_cal(H), W_blk(H) (ARCH §10) |
| Draw Score ring | emptied when H changes (ARCH §8.4) |
| marker ledger, mirror, placebo | time exit at the emission bar + H |
| derived windows | shock window ⌈H/4⌉, invalidated display ⌈H/6⌉, d_app(H), CMR_H |

Changing the H input makes Pine recompute the whole chart from history, so no state crosses horizons by construction.

### 6.2 Where a cross-horizon shortcut could creep in, and the rule for each

| Mechanism | Risk | Rule |
|---|---|---|
| A fitted touch surface or band used at another H | −42 to −45 pp touch bias; 0.28-0.30 band coverage (E17 B2); still 0.71-0.78 after √(H_eval/H_fit) rescaling, failing the tercile criterion on 5m/15m/1h | never; every table is per H (ARCH §8.2) |
| The RESEARCH curve (fitted at H = 60) | none if confined to 60 | used only at H = 60 |
| p₀(d, H) = 2Φ(−d/(0.625·√H)) | it is a √H theory prior, not a transferred calibration; E17 T2 L1: +4-6 pp too high at H ≤ 20, calibrated only at long H on 1m/5m/15m, never on 1h | K3 only, OE50 ON, K4 only from this chart's gate at this H |
| EM_H fallback 0.42156·√H·A_t | Brownian magnitude is worse than per-H quantiles in 29 of 32 cells and never demonstrably better (E17 T4 G1, R10) | labelled "model"; cannot decide a marker (§3.7) |
| √k interpolation inside one cone | shape assumption between two native anchors | bounded by the anchor gap; P6-F1 |
| ETA50 (DOL §10.6) | reads p₀ at grid H′ ≠ H | K3 "model, unconditional"; never uses this H's OE50/K4 state |
| Quoted offline records | E2 C3 was measured at H = 12, E17 T6 over H = 5-120 | every quoted record prints its own H; never re-labelled to the chart's H (ARCH §12.7) |
| A K4 label after the user changes H | the old gate state would belong to another H | impossible: recompute empties every block; K4 must be re-earned at the new H |

### 6.3 Within one horizon (k < H)

The cone at k < H reads native per-k rings (anchors) or interpolates between two native anchors; it never scales the k = H quantiles by √(k/H) (atlas 12 [R8-I]: single-anchor scaling over-covers short k by up to 6.3 pp, interval-score ratio up to 1.18). There is no per-k probability: K3/K4 numbers refer only to "within H".

### 6.4 How behaviour changes with H (what the user should expect)

| Quantity | Behaviour across H | Evidence |
|---|---|---|
| Direction | no skill at any H; only the base rate drifts (0.506-0.533 at H = 5 → 0.529-0.572 at H = 120) | E17 T1 |
| Touch | base rate 0.20-0.22 (H = 5) → 0.63-0.65 (60) → 0.73-0.75 (120); BSS falls 0.256 → 0.083; AUC 0.78-0.83 → 0.69-0.73 | E17 T2 |
| First passage | F3 BSS 0.19-0.26 at H = 5, 0.17-0.19 at 120; b/(a + b) is right only at long H (+35 pp wrong at H = 5) | E17 T3 |
| Magnitude | median abs move 0.79-0.91 ATR (5) → 3.3-3.6 (60) → 4.8-5.4 (120); width exponent 0.39-0.77; tercile conditioning matters more at long H (low-vol origins realise larger moves in ATR units) | E17 T4, B4 |
| Path | RW unbeaten at every H | E1; E17 T5 |
| Trade | no positive net R at any H (CI below 0 in 22 of 32 cells, the rest indistinguishable from 0); the cost in R is flat across H | E17 T6 [R10b] |
| Costs vs horizon | short H fails the 10% cost rule on 1m (H ≤ 40) and 5m (H = 5) | E17 B4; live CMR_H |

The A7 "default" rule picks the shortest usable H because BSS vs climatology falls as the base rate rises: **the default is a convention, not a quality ranking** (E17 B4). Any usable H is equally honest when its own tables are used.

---

## 7. Per-style defaults (spec §33: "not cosmetic"; ARCH §17.2-17.4)

### 7.1 Style table

| | Scalping | **Day Trading** (default) | Swing | Custom |
|---|---|---|---|---|
| Typical chart | 1m-3m | 5m-30m | 1h-4h | any |
| Horizon Auto | 60 | 60; **20 on 15m-30m** (E17 B4, VC) | 60 (on 1h a disclosed post-TEST judgement: H = 60 lies outside E17's frozen WF-dev Swing set by a knife-edge L2 CITL, E17 R10) | user (grid incl. 5, 10) |
| E17 usable H on the tested TF (informational; enforced live by CMR_H) | 1m: 60-120 (H ≤ 40 fails cost) | 5m: 10-120 pooled (per instrument the CME 5m bands fail at H ≥ 40-60, R10.5: cone capped); 15m: 5-20 (H ≥ 40 fails band calibration on TEST) | 1h: 20-120 on TEST (H = 10 fails the cost rule on BTC_1h, 0.154; frozen WF-dev set {10, 20, 40, 80, 100, 120}: H = 60 excluded there by a knife-edge CITL −0.0303 vs ±0.03, so "60 acceptable" is a post-TEST judgement, E17 R10) | — |
| E17 frozen "default" (convention) | 60 | 5m 10; 15m 5 | 20 | — |
| Cone status cap | — (1m passes per instrument) | PROVISIONAL beyond H = 20 on 15m-30m; PROVISIONAL at H ≥ 40 on CME (EQIDX/ENERGY) 5m-30m, so at Auto 60 on CME 5m | PROVISIONAL at H ≥ 40 on CME (EQIDX/ENERGY) 1h, so at Auto 60 | same TF and asset-class rules |
| Bars for NORMAL / PROVISIONAL at Auto H | ≈ 5,060 / 2,360 | 5m ≈ 5,060 / 2,360; 15m (H = 20) ≈ 2,020 / 1,120 | ≈ 5,060 / 2,360 | §7.3 |
| Cost context for CMR_H | thin-window m = 1.5 matters most | as Scalping | weekend inside the horizon via CRR′ | user |
| TF note | — | — | 4h: "TF not tested" | — |

- **Auto rule [spec-fill, FI-6]:** Auto is chart-TF-based for every style: H = 20 when the chart TF is 15-30 minutes, else 60 (ARCH §1.2 #6 and §17.3 state it TF-based; §17.2 shows it only in the Day column). On a TF E17 did not test (anything other than 1m, 5m, 15m, 1h) the Detailed horizon tooltip adds "horizon rules not tested on this timeframe (E17 tested 1m, 5m, 15m, 1h)".
- **Outside the evidence:** manual values outside E17's usable range are allowed with an amber note, e.g. 60 on 15m: "range provisional beyond 20 bars on 15m (E17)" (ARCH §17.3).
- **Style changes data, not code:** it sets Auto H and the context rows; the cone method, window rule, thresholds and invalidation rules are universal (§7.2). That is why styles are not cosmetic yet share one tested engine.

### 7.2 Universal forecast parameters (not changed by style)

| Parameter | Value | Evidence |
|---|---|---|
| Path | flat at C_t | E1; E17 T5 |
| Cone | U3, Hazen q10/q50/q90, 8 anchors, √k between | E1 §11.4; atlas 12 §3.13 |
| Window | W_g = 33·H per tercile | E1 §8.3 (post hoc) |
| Status thresholds | n_eff 25 / 10 | E1 §11.5 |
| Coverage | stride S = max(1, ⌊H/12⌉), ring ⌈25·H/S⌉ | ARCH §9.3; FI-2 |
| Shock | TR ≥ 3·A[1]; window ⌈H/4⌉ | E17 A6 I3, B3 |
| Invalidation | boundary touch only; ⌈H/6⌉ dashed display | E17 B3-B4 (VC; no withdrawal rule passes the pre-registered test) |
| Horizon usability | CMR_H ≤ 0.10 | E17 A7 (c) |

### 7.3 Derived constants per H (computed here; ARCH §9.2, §9.3, §10.4, §17.3)

| H | S = S_p | anchors | W_g | N_cov | NORMAL bars | PROVISIONAL bars | ⌈H/4⌉ | ⌈H/6⌉ | 0.42156·√H (ATR) | W_cal |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 (Custom) | 1 | 5 | 165 | 125 | 880 | 655 | 2 | 1 | 0.94 | 10,000 |
| 10 (Custom) | 1 | 7 | 330 | 250 | 1,260 | 810 | 3 | 2 | 1.33 | 10,000 |
| 20 | 2 | 7 | 660 | 250 | 2,020 | 1,120 | 5 | 4 | 1.89 | 10,000 |
| 40 | 3 | 8 | 1,320 | 334 | 3,540 | 1,740 | 10 | 7 | 2.67 | 10,000 |
| 60 | 5 | 8 | 1,980 | 300 | 5,060 | 2,360 | 15 | 10 | 3.27 | 10,000 |
| 80 | 7 | 8 | 2,640 | 286 | 6,580 | 2,980 | 20 | 14 | 3.77 | 10,000 |
| 100 | 8 | 8 | 3,300 | 313 | 8,100 | 3,600 | 25 | 17 | 4.22 | 10,400 |
| 120 | 10 | 8 | 3,960 | 300 | 9,620 | 4,220 | 30 | 20 | 4.62 | 13,000 |

(The 0.42156·√H column is both the EM_H fallback and the distance at which p₀ = 0.5, EX-01/EX-02.)

---

## 8. Honest labelling

### 8.1 Strings (exact text; tags per ARCH §7.2-7.3)

| Element | Text | Type · level |
|---|---|---|
| Path-end label, line 1 | "no-drift scenario · not a forecast" | L4 statement |
| Path-end label, line 2 | empty (NORMAL) · "range provisional (n_eff 14)" · "range provisional beyond 20 bars on 15m (E17)" · "range provisional beyond 40 bars on CME 5m-1h (E17)" · "range not regime-adjusted" · "not enough history for a range (needs ≈ 1,240 more bars)" · "forecast off: non-standard chart" | L2 / data state |
| Path tooltip | "Scenario, not a forecast · drift: none detected (E1, 0 of 99 tests) · colour = live qualified state, not a predicted direction [L4]" | L4 |
| Cone tooltip | "80% of closes 60 bars ahead fell inside this range on this chart (vol tercile: mid; n_eff 31). Not a path envelope: most paths leave it at some point. Past coverage on this chart, not a promise: out of sample, coverage ran lower on some markets in testing (CME 5m beyond 40 bars, CME 1h: as low as 0.69; E17). Its asymmetry reflects past moves in this window, not a drift forecast (E1). [L2]" (asymmetry sentence: FI-11) | L2 |
| Status line (NEUTRAL) | "NEUTRAL · 60 bars" / line 2 = first failing check (ARCH §12.3) | — |
| Status line (LIVE) | "▲ BUY STATE · not an edge" / "stop 21,346 · CRR′ 0.03 · 80% range 21,180-21,620" | L4 / L2 |
| Status line (invalidated) | "✕ BUY state invalidated at 21,346.25" | L3 |
| Range check | "range check: 77% [58-89%] inside the 80% band (last 25 horizons)", tooltip "at 25 horizons only a share ≤ 0.64 or ≥ 0.96 is distinguishable from 0.80; a reading near 0.80 does not confirm calibration" · "range check: calibrating (n_eff 14)" | R · L2 |
| Forecast quality | "forecast quality 50 (score)" | K1 · L4 |
| Typical move | "typical 60-bar move here: 3.4 ATR (median)" or "… 3.27 ATR (model)" in the fallback | L2 |
| N7 / N8 | "not enough history for a range (needs ≈ 1,240 more bars)"; "H too short for costs" with tooltip "the round trip exceeds 10% of the typical 60-bar move here" | — |
| Race (Detailed) | "▲ first ≈0.50 · ▼ first ≈0.28 · neither within 60 bars ≈0.22 est. (distance race, zero drift)": the joint triple, which sums to 1 (RT_math pass 2, ARCH §8.5) | K3 · L4 |
| Marker "Range" line | "Range 80% of closes in 60 bars: 21,180 – 21,620 (provisional, n_eff 14) [L2]" (frozen at creation) | L2 |
| Context codes | "context: <event> at <time> · no reach effect beyond distance found in testing (E17) [L3]" | L3 |

### 8.2 Grammar rules (ARCH §7.1, §7.3 lints)

- "%" appears only through `f_fmtProb`: K4 (always with ± and H) and R (always with n). The cone says "80% of closes … fell inside" as a **definition of the band** (the 10th/90th percentiles); the lint must whitelist this one fixed phrase or the band must be written "q10-q90 range" **[note: FI-10]**.
- Banned in every forecast string (L-WORDS and §4.2 of the ledger): "predict(ed/ion)" for the path or cone, "projected target", "expected to reach", "will", "bullish/bearish forecast", "probability of up/down", "confidence", "accuracy", "high probability", "strong", "edge" outside the verdict builder, and every L5 word.
- No forecast number on a marker or alert except the L2 range and L2 cost arithmetic (ARCH §12.7).
- Every displayed learned number prints its n (spec §17.2; ARCH §15 rule 12).
- Evidence-level tags on every label, tooltip, alert builder and data-window title (L-TAG).

### 8.3 Data window (ARCH §13.6, forecast rows)

| # | Title | Value |
|---|---|---|
| 1 | `APEX state −1/0/+1 [L4]` | live scenario side |
| 13 | `Range q10 at H [L2]` | C_t + A_t·Q_{H,g_t}(10) in NORMAL/PROVISIONAL; C_t + A_t·Q_{H,pooled}(10) in U0 (the drawn band; ARCH §20.2 R-36); na when status NONE |
| 14 | `Range q90 at H [L2]` | C_t + A_t·Q_{H,g_t}(90) in NORMAL/PROVISIONAL; pooled in U0 (ARCH §20.2 R-36); na when NONE |
| 15 | `Range coverage [R]` | ĉ; na while n_eff,cov < 25 **[spec-fill, FI-16]** |
| 16 | `Vol percentile [L2]` | Hys-B input (not the cone tercile) |

---

## 9. Interfaces, acceptance and Phase 6

### 9.1 M20 interface (BUILD_PLAN S11 names)

| Call | Returns | Unit · type |
|---|---|---|
| `coneQ(k, p)` | Q̃_{k,g_t}(p), p ∈ {10, 50, 90} (interpolated between anchors) | ATR · L2 |
| `coneStatus` | NORMAL / PROVISIONAL / U0 / NONE (after the 15m-30m cap and the CME 5m-1h cap at H ≥ 40, ARCH §6.3) | state |
| `nEffH` | size(R_{H,g_t})/H | count |
| `M_Hg`, `EM_H` | median abs z; A_t·M_Hg (or the labelled fallback) | ATR; price · L2 |
| `covHat` | ĉ, n_eff,cov, tails, per tercile/status | R |
| `fqs` | FQS and its four factors | K1 |

M20 takes no input from M17 (ARCH §3.2). M23 reads `coneStatus`, `EM_H`; M22 reads `EM_H`; M25 reads the scenario state from M23 (edge E-3).

### 9.2 Phase 5 acceptance (add to BUILD_PLAN S11 and S17)

1. S11's own list (U3 parity with `e1_eval.py` to ≤ 1e-9 ATR; mirror = re-sort; Pine full-history coverage = the S11 reference exactly; NQ 1h at H = 20 (uncapped) within 3 pp of 0.80 with Wilson on n_eff reported; NQ 1h at H = 60 (A-44 cap, no coverage claim) and NQL_1h at H = 60 reported, not gated (ARCH §20.2 R-35); status change bar counts; rebuild count ≤ signature changes; G5 IDENTICAL on plots 13-14).
2. N_cov = ⌈25·H/S⌉ and n_eff,cov reaches 25 at every grid H, including 40 (FI-2).
3. On a Heikin Ashi chart no path or cone object exists (FI-9).
4. S17: path colour per §2.3 for each display state; dashed grey exactly ⌈H/6⌉ bars after a stop touch; "✕/✓/EXP/↺" tags at the resolution bar; the same-bar case resolves as Invalidated.
5. Lints: the cone phrase is the only "%" outside `f_fmtProb` (FI-10).
6. Caps: on ES 5m and NQ 1h at H = 60 the status is PROVISIONAL with "range provisional beyond 40 bars on CME 5m-1h (E17)" even at n_eff ≥ 25; on ES 5m at H = 20 and on BTC 1h at H = 60 NORMAL is reached at n_eff ≥ 25; the cone tooltip contains "not a promise"; the range check shows its Wilson interval inline.

### 9.3 Phase 6 tests that bear on this document

| Test | Question | Source |
|---|---|---|
| **P6-F1** | U3 + 8 anchors + √k + W_g = 33·H on fresh data: within ±3 pp at every k, terciles ±5 pp, interpolated within 1.5-2 pp of direct | ARCH §19.2; atlas 12 F1 |
| P6-M3 | markers with PROVISIONAL allowed vs "Full" | ARCH §19.2 |
| atlas F2 / F7 | Pine cone = Python; on-chart coverage = offline | BUILD_PLAN S11; atlas 12 |
| atlas F8 | no repainting of stored forecasts and path parameters | G5 prefix; E13 stress suite on APEX in Phase 6 (VC on DOL v2 only) plus the static lints, because E13's C7 replay cannot see commit-vs-reload divergence (E13 R10.3) |
| atlas F9 | cone in shock windows (CL Mar 2026, roll gaps, weekend gaps) | E13 stress suite on APEX in Phase 6 (VC on DOL v2 only) |
| W5 | live coverage < 0.74 at n_eff ≥ 25 on fresh data | ARCH §23.2 |
| CME cap lift (VP-D4) | per root and TF, capped cells (EQIDX/ENERGY 5m-1h, H ≥ 40): live coverage within ±5 pp pooled and ±8 pp per tercile at n_eff ≥ 25 on fresh data → lift the cap there; reported beside E17 R10.5's per-dataset values | ARCH §6.3; E17 R10.5 |
| FI-1 variant | GAP-skip vs GAP-kept rings on 1m/5m | proposed (§11) |
| FI-15 | does FQS rank later coverage error (atlas 12 F10)? | proposed (§11) |

Not needed in v1 (no corresponding output): atlas F3 (bridge shape), F5 (gated directional Expected Path), F6 (race calibration; needed before O2a could ever become K4, ARCH §22.2).

---

## 10. Provisional dependencies

| Flag | What in this document changes if the verdict reverses |
|---|---|
| [P-E17] (resolved 2026-12-05: E17 VC after R10 + R10b) | nothing pending. Stand: invalidation = boundary only (§5.3, absence of evidence; I3 leans negative); the shock window ⌈H/4⌉ (descriptive evidence, B4 rule 4 minimum); Auto H = 20 on 15m-30m and the 15m cone cap; the stop geometry. Corrected: the usable-H table (§7.1: 1h 20-120 on TEST); the T6 sentence (CI below 0 in 22 of 32; 1h vs random also at H = 40); the transfer numbers in §6 are the unrescaled transfer; per-instrument coverage added (§3.6 cap (CME), §3.9) |
| [P-E2] | only the E2 C3 sentence in the marker record |
| E14 (cleared: VC in PineTS, 2026-12-04) | the Pine mechanics of rings, Hazen parity and polylines (P1, P2) remain unverified on TradingView; fixed after the user's compile and Bar Replay |
| E13 (cleared on DOL v2; APEX not yet run) | any "no repaint" wording (VALIDATION_PLAN AC-4, AC-7); the stress behaviour of the cone (atlas F9) |
| exploratory (not R10 items) | the window rule 33·H (E1 §8.3 post hoc); √k interpolation (NOT RUN; P6-F1); the 8-anchor set (atlas 12 R8-I, post hoc); FQS (unvalidated) |

---

## 11. Architecture issues

Each item names the ARCH or ledger text, what I found, and the resolution. "Applied" = the body uses it as a marked spec-fill; "proposed" = the body follows ARCH and the change awaits the lead architect. Severity: **H** behaviour or a displayed number's calibration; **M** a rule a builder could get wrong or an output that never appears; **L** wording or completeness.

| # | Sev. | Where | Finding | Resolution |
|---|---|---|---|---|
| FI-1 | **H** | ARCH §9.2 ring append "skip … if a GAP/HOLE lies in (s, t]"; BUILD_PLAN S11; maths F-37, AI-8 | GAP = abs(O − C[1]) > 4·A[1] (ARCH M01). The evidence that calibrates U3 did **not** drop such windows: E1 has no gap filter (`e1_eval.py`), E14 P2 none, and E17 dropped only windows crossing data holes (> 80 h CME, > 3 h BTC), roll bars and bad prints (E17 A1). Genuine gaps (weekend and daily-halt reopens) are part of the move distribution; on 1m-5m a reopen often exceeds 4 ATR of the chart TF (likely, not measured), so the rings would systematically omit the windows that carry gap risk and the cone would be narrower than the tested U3. If coverage origins are discarded the same way (maths AI-8), the self-check cannot see it | **Applied by RT_math in ARCH §9.2/§10.2 (rings and probes skip only HOLE windows; GAP stays the N3 marker check).** Pine has no roll or bad-print flag (ARCH P-15), so those are not skipped either, as in E1. Run both variants in P6-F1 on 1m/5m and report the GAP-skip variant's coverage as the comparator |
| FI-2 | M | ARCH §9.3 "ring of the last 25·H/S origins"; maths F-42 ⌊25·H/S⌉ | At H = 40 (S = 3) ⌊⌉ gives 333 origins → n_eff,cov = 24.975 < 25, so the "range check" never leaves "calibrating" and Q_cov never uses full data at that grid H (computed here) | **Applied:** N_cov = ⌈25·H/S⌉ (334 at H = 40); acceptance item §9.2 #2 |
| FI-3 | L | ARCH §9.3 FQS uses one symbol n_eff in Q_n and in ĉ_s; maths EX-22 the same | Two different samples exist: the cone's n_eff (size(R_{H,g})/H, up to 33) and the coverage n_eff (count·S/H, up to 25) | **Applied:** Q_n reads the cone n_eff; ĉ_s shrinks with the coverage n_eff |
| FI-4 | M | ledger row 195 "shock widening OPTIONAL-OFF"; E17 B4 rule 4; ARCH §9.2, §9.5, §17.5, §20 | ARCH has no widening option and no errata entry for dropping it. E17 shows the re-anchored cone still under-covers after shocks (−11 pp 15m at H = 60; −17 / −9 / −6 pp at H = 20 on 15m / 5m / 1m), descriptively | **Proposed:** keep v1 geometry (the widening is untested), add an errata entry, and during the ⌈H/4⌉ shock window append "range may be too narrow after a ≥ 3 ATR bar (E17)" to the cone tooltip (wording only). Pre-register the widening in atlas F9 |
| FI-5 | L | ledger row 201 "target percentile inside the cone" OPTIONAL-OFF; E1 §11.3; atlas 12 §3.15(b) | absent from ARCH inputs and errata | **Proposed:** not built in v1 (as ARCH); add an errata entry. If added later: Detailed tooltip only, with "end-of-horizon quantile, not a touch probability" |
| FI-6 | L | ARCH §1.2 #6 and §17.3 (Auto TF-based) vs §17.2 (only in the Day column); 4h-only "TF not tested" | Swing or Scalping on a 15m chart is undefined; E17's 15m result concerns the chart TF. 30m is an extrapolation of one 15m dataset | **Applied:** Auto is TF-based for every style; a "TF not tested" note on any TF other than 1m, 5m, 15m, 1h (Detailed tooltip only) |
| FI-7 | L | ARCH §17.3 Custom H ∈ {5, 10} vs spec ∞ §23.1/§23.4 "approximately 20-120" | the path can be shorter than the spec range; not listed in ARCH §20 | **Proposed:** keep (E17 grid; 15m usable 5-20) with the existing amber note; add an errata entry |
| FI-8 | L | ARCH §9.1 calls the flat line "the zero-drift forecast and the only path that is scored"; its label says "not a forecast" | The flat line *is* the best tested point forecast (median ≈ last close); "not a forecast" means "no direction call". A trader may read it as decoration | **Proposed:** keep ARCH's label in v1 (conservative); the user guide says "the last close is the best tested estimate of where price ends; no method beat it (E1); the line carries no direction" |
| FI-9 | M | ARCH §15 rule 14 (non-standard charts: no markers, no ledgers); §4.3 V1 | silent on path and cone. On Heikin Ashi/Renko `close` is synthetic, so the flat line and the z rings describe untraded prices; also silent when the last bar fails `dataOK` | **Applied:** §5.5: hide path and cone, show the reason |
| FI-10 | L | ARCH §7.3 lint L-PCT ("%" only inside `f_fmtProb`) vs §9.2 wording "80% of closes …" | the mandated cone phrase contains "%" outside `f_fmtProb` | **Proposed:** whitelist the one fixed phrase in the lint (it defines the q10-q90 band, not a probability), or write "q10-q90 range of closes" |
| FI-11 | L | ARCH §9.1-9.2 | the cone is not de-meaned: quantiles of z carry the window's past drift (E1 §8.1), so the cone can be asymmetric or tilted around the flat path, which reads as a direction; and sampling noise between anchors can make a bound narrow with k (spec §23.1 "no zigzags"). Both were tested as is (E1 U3 RW-centred) | **Proposed:** no geometry change in v1; the cone tooltip states the asymmetry sentence of §8.1; P6-F1 also reports (i) a de-meaned variant's coverage and (ii) how often a running-max/min display envelope would bind |
| FI-12 | L | ARCH §9.5 "reason code only" for I1-I4 | codes unnamed (N-codes cover NEUTRAL only) | **Applied:** SC1-SC4 bits on `Scen`, Detailed and tooltip only (§5.3) |
| FI-13 | L | ARCH §9.3 coverage origins | silent on origins issued while the cone is NONE or U0 | **Applied:** origins only in NORMAL/PROVISIONAL; status frozen; per-status ĉ in Debug |
| FI-14 | L | E1 §8.3, §11.6 (1-2 pp under-coverage at k = 120; suggests "≈ 78%" wording or a documented widening) | ARCH keeps "80%" without the caveat | **Proposed:** at H ≥ 100 the cone tooltip adds "expected ≈ 78-79% at 120 bars in testing (E1)"; widening only after W5 |
| FI-15 | L | atlas 12 F10 (does FQS rank reliability?) not in ARCH §19.2 | FQS is a K1 score with no validation of its meaning | **Proposed:** add P6-F10; until it passes, FQS stays in the Detailed tooltip and Debug with "(unvalidated score)" |
| FI-16 | L | ARCH §9.2, §9.5, §13.6 | small gaps: where the cone status text goes; the PROVISIONAL outline style; the "needs ≈ N more bars" formula; the invalid-fill display; plot 15 before n_eff 25 | **Applied:** §3.6 (path-end label line 2; outline in the path colour at 50%, width 1; N = 3·(10·H − size(R_{H,g_t}))); §5.2 invalid fill; §8.3 plot 15 na below 25 |

**Adopted from the companion documents (not re-listed):** maths AI-6 (U0 trigger), AI-8 (resolution when the engine skips a bar), AI-1 (CMR bands are a cost question, separate from CMR_H), AI-12 (mock-up numbers come from the formatter).

**Checked and consistent (no issue):** the anchor sets; W_g memory (≈ 95,000 floats at H = 120); the NORMAL/PROVISIONAL history (75·H + 500 + H; 30·H + 500 + H); the 0.4216 constant; p₀ = 0.5 at 0.42156·√H; W_cal per H; the 15m cap evidence; the O7 conventions against E17 T6; the shock definition against E17 I3; "re-anchor every bar" against E17 B3; the Wilson example 0.77 at n_eff 25 → [0.576, 0.892].

*End of APEX_FORECASTING_SPECIFICATION.md. Every number is quoted from the cited report sections or computed here from published formulas. No new experimental result is claimed.*
