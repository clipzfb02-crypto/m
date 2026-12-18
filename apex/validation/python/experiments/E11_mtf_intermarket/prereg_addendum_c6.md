# E11 · ADDENDUM C6 · SMT divergence at a liquidity sweep, chronological split · PRE-REGISTRATION

Written 2026-12-03 on resumption, before any C6 outcome was computed. Hash in `out/prereg_c6_sha256.txt`. Reason: the
assignment asks explicitly whether "an SMT divergence at liquidity sweeps" adds out-of-sample value and to extend what
smt_inter found. The original pre-registration (prereg.md) re-tested only smt_inter Q2 (C2). The study's Q1 answer
(smt_inter §2.2, B's re-analysis in smt_b_tools/out_B_extra.txt) was a pooled, unsplit null. Seen before writing this:
the event-file schema (columns, day span 2025-03-24..2026-04-15) and the study's published pooled numbers; no
split-specific outcome.

## Data
Researcher A's Q1 event files (`study/smt_tools/E_*.pkl`, built by `smt_study.py` from the raw smt_data vendor bars,
inner-joined chart/sister timestamps, pivots usable only after L right bars, decision = sweep + g).
- Primary: `E_L3_H12_g1_d1_s0` (decision one bar after the sweep; the sister read with Pine's one-bar delay).
- Secondary: `E_L5_H30_g1_d1_s0`; `E_L3_H12_g0_d0_s0` with its placebo `E_L3_H12_g0_d0_s500` (sister shifted 500 bars;
  the only placebo file A built).
- Events: typ in {smt, joint} (A's comparison; blead_then_a excluded). smt = 1 if the sister had not taken its twin by
  the decision bar.

## Split
Per timeframe at 60% of its day range (day < floor(cut) = IS, day > floor(cut) + 1 = OOS, otherwise embargo); same rule
as C2.

## Outcomes
- C6a race1 `r1`: 1 = the 1-ATR move against the sweep direction comes first (reversal), 0 = continuation first,
  within 4H bars; ties / neither dropped.
- C6b nextLiq `nl`: 1 = the nearest live opposite pivot pool is taken before the next live pool beyond the sweep extreme
  (within 5H); NaN dropped.

## Model and statistic
Logit y ~ smt + exA + C(cls) + C(tf) + C(ac) (B's "overshoot + raid class" adjustment plus timeframe and asset-class
fixed effects), cluster-robust SE with the panels' cluster id (asset class x UTC day).
- Statistic: the smt coefficient fitted on OOS rows alone (beta_OOS), and on IS rows alone (beta_IS).
- Predictive check: OOS log-loss of the IS-fitted model with smt minus without smt (cluster bootstrap, 2,000 draws,
  seed 11), negative = smt helps.
- Raw (unadjusted) rates of smt and joint events per segment with Wilson 95% CIs (descriptive).

## Pass rule (Holm over C6a, C6b)
PASS for a test = beta_OOS > 0, its 95% CI excludes 0, Holm-adjusted p < 0.05 over the two primary tests, and
beta_IS > 0. Smallest effect of practical interest: +0.10 logit (about +2.5 pp at 50%). The placebo's beta_OOS CI must
include 0. Expected from the study: null (no reversal information once overshoot and raid class are controlled).

## Sensitivities (reported, no inference beyond CIs)
- Without the 1h YM / RTY pairs (vendor 1h files excluded by the data lab).
- Without GC pairs from 2026-03-26 on (GC's declared excluded window).
- Unadjusted model y ~ smt + C(tf) + C(ac).

## Design rule (pre-declared)
SMT-at-sweep earns a weight in the Directional Bias Score, the signal state or the raid classification only if C6a or
C6b passes. Otherwise smt_inter SMT-5 stands (display / ledger only).
