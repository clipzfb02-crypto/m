# K6 results ledger (verdicts against PREREG.md; sha256 in out/prereg.sha256)

Run 2026-12-04. Raw outputs are in `out/*.json` and `out/*.log`. Every number below is copied from those files.
The narrative is in the three knowledge-base documents:
- `APEX_KNOWLEDGE_BASE/02_EXCHANGE_MECHANICS/EXCHANGE_MECHANICS.md`
- `04_PRICE_DISCOVERY/PRICE_DISCOVERY.md`
- `01_MARKET_FOUNDATIONS/MARKET_PARTICIPANTS_AND_INSTRUMENTS.md`

## Prediction verdicts

| ID | Prediction (short) | Result | n | Verdict |
|---|---|---|---|---|
| MATH-1 | corr(y_t, x_{t−k}) for y = x_{t−1}+e peaks at k = +1 | ρ(+1) = 0.7098 (theory 0.7071); every other \|ρ\| ≤ 0.007 | 50,000 | PASS |
| MATH-2i | p1 leads, so IS, CS and ILS of p1 > 0.8 | CS 0.998, IS [1.000, 1.000], ILS 1.000 | 199,998 | PASS |
| MATH-2ii | equal timing, noise variance ratio 4: ILS ≈ 0.5 | CS1 0.806, IS1 [0.374, 0.967], ILS1 **0.194**; post-hoc: ILS stays 0.20-0.21 for lag orders p = 1-30; ILS from the IS bounds spans 0.02-0.98 | 200k | **FAIL** (ILS is not noise-proof when IS is only set-identified) |
| MATH-3 | Σ WPC = 1, Σ VS = 1 | 1.0, 1.0 | 300 × 46 | PASS |
| MATH-4 | Epps: ρ̂ below 0.9 at 1 min and rising with Δ (Poisson trades, mean gaps 20 s / 60 s) | 0.407, 0.577, 0.753, 0.841, 0.864, 0.887 (Δ = 1, 2, 5, 15, 30, 60) | 40 days | PASS |
| P1 | ES/NQ RTH ρ(0) ≥ 0.80 | 0.954 (full sample 0.949) | 83,841 synchronous minutes | PASS |
| P2 | \|ρ(k)\| < 0.05 for all k ≠ 0 | max 0.023 (full, k = −1), 0.027 (RTH). No lag passes Holm in the full sample or in RTH; H1 has one (k = −1, ρ = −0.031) | 83,841 | PASS |
| P3 | \|A\| < 0.05; sign of A unstable, or CI includes 0 in one half | A = −0.007 [−0.018, 0.003]; H1 +0.004 [−0.012, 0.019]; H2 −0.016 [−0.029, −0.003] | 83,841 | PASS |
| P4 | OOS R² ≤ 0.002 (vs zero) and ≤ 0.001 (vs own lags); median \|forecast\| < 1 tick | ES←NQ: −0.00175 / −0.00064, median 0.19 tick. NQ←ES: −0.00082 / −0.00069, median 0.67 tick | 41,313 train / 42,165 test | PASS |
| P5 | Epps: ρ(0) at 30 min ≥ ρ(0) at 1 min | 0.949 → 0.952 → 0.955 → 0.959 → 0.961 → 0.963 | 83,841 | PASS |
| P6 | P2 holds for ES/YM, ES/RTY, NQ/RTY | max \|ρ(k ≠ 0)\| = 0.032 (RTH), 0.026, 0.031 | 82,787 / 81,760 / 81,745 | PASS |
| P7 | ES/MES ρ(0) ≥ 0.95 | 0.9916 (RTH 0.9965) | 83,856 | PASS |
| P8 | CS > 0.5 and IS midpoint > 0.5 for the E-mini vs its micro | ES: CS 0.682 [0.425, 0.937], IS midpoint 0.502 [0.499, 0.504]. NQ: CS 0.311 [0.061, 0.566], IS midpoint 0.499. CS flips across halves (ES 0.45 → 0.84; NQ 0.06 → 0.48) | 83,790 / 83,772 | **FAIL** (not identifiable at 1m) |
| P9 | IS bounds wider than 0.2 for at least one pair | ES/MES [0.004, 0.999]; NQ/MNQ [0.001, 0.997]; MBT/BTC [0.116, 0.996] | | PASS |
| P10 | 09:30-10:00 ET slot has the largest variance share | yes in NQL 2023, 2024 and 2025 and in ES and NQ 2026 (bootstrap share 0.98 / 0.98 / 1.00 / 0.92 / 0.99) | 258 / 259 / 244 / 61 / 61 days | PASS |
| P11 | RTH VS > 50% in every NQL year | 0.690, 0.661, 0.629 | | PASS |
| P12 | overnight WPC > 0.15 with CI excluding 0 | 0.262 [0.19, 0.34], 0.314 [0.23, 0.39], 0.269 [0.19, 0.36] | | PASS |
| P13 | R² checkpoints rising | 09:30 0.233, 10:00 0.376, 12:00 0.628, 15:00 0.880, 16:00 0.963 (NQL 2023-25) | 761 days | PASS |
| P14 | close equality ≥ 95% across the two vendor files | 100% (MES), 100% (MNQ) | 29,427 / 40,965 minutes | PASS |
| P15 | volume equality < 90% | **100%**. The two files are the same source on the overlap | | **FAIL** (premise false: not independent vendors) |
| P16 | ≥ 0.5% of minutes in one file only | MES 6.2% (only in the main file; median volume 609); MNQ 0.0% | | PARTIAL |
| P17 | Σ 1m volume within 1% of the vendor 1h volume in ≥ 95% of full hours | ES 100% (exact 99.86%), NQ 100% (exact 99.86%); YM, RTY, CL ≥ 99.9% | 1,397 / 1,393 hours | PASS |
| P18 | 0 bars in the 17:00-17:59 ET halt (Mon-Thu) | ES, YM, RTY, MES 0; NQ 1, MNQ 2 (single 1-lot prints stamped 17:00) | | FAIL (minor) |
| P19 | RTH missing < 0.5% (ES, NQ); ETH > RTH; MBT highest | RTH 2.37% because of two holiday sessions (2026-02-16, 2026-04-03). Post-hoc, excluding them: RTH 0.000%, ETH 0.005%. MBT ETH 12.6% is highest among the index futures and MBT; GC is higher (20%) because of vendor data holes | | FAIL as registered; post-hoc consistent |
| P20 | no ETH day reaches ±7% | worst overnight excursion vs prior 16:00 ET: NQ −6.13% (2025-04-07, unadjusted vendor 1h), ES −5.41%; NQL back-adjusted −6.06% (2024-08-05) | 735 + 265 days | PASS |
| P21 | micro notional share RTH > Asia | **Opposite**: MES/ES RTH 8.2% vs Asia 14.1%, diff −0.054 [−0.059, −0.048]; MNQ/NQ 26.0% vs 32.0%, diff −0.062 [−0.067, −0.056] | 60 days | **FAIL** |
| P22 | last-half-hour momentum b > 0 IS and OOS | NQL IS b = −0.0095 (t −0.93), OOS b = −0.0126 (t −0.46), sign-hit 0.44. ES 2026 b = +0.008 (t 0.37); NQ 2026 b = −0.007 (t −0.34) | 493 / 233 / 59 days | **FAIL** (no effect) |

## Exploratory results (no prediction)

- **PD-T1, large moves.** After top-1% NQ minutes, ρ(1) = −0.12 (HAC t −3.2).
  - Post-hoc: controlling for ES's own lag, the NQ lag is insignificant (t 0.79). Within those minutes the two lags correlate at 0.97.
  - The effect is a common one-minute reversal, not NQ leading ES.
- **PD-T1, the symmetric ρ(±9) ≈ +0.02 bumps.** Post-hoc: ES's own ACF at lag 9 is 0.018 (t 2.9) and NQ's is 0.014 (t 2.5). ρ(0) × ACF(9) implies 0.014-0.017.
  - Every non-zero-lag cross-correlation is what own-autocorrelation × contemporaneous correlation would produce.
  - That includes ρ(±1) ≈ −0.02, which matches own ACF(1) = −0.022 / −0.026.
- **ES/RTY and NQ/RTY asymmetry.** A = −0.045 [−0.062, −0.027] and −0.033 [−0.054, −0.009]: the larger index slightly leads the small-cap.
  - The OOS R² is still negative: −0.0019 and −0.0015.
- **MBT ← BTC (Bitstamp) at 1m.** ρ(0) = 0.928. ρ(+1) = 0.027 and ρ(−1) = 0.032 are both positive.
  - OOS R² = +0.0156 (+0.0166 over own lags), sign-hit 0.559, median forecast 1.3 ticks.
  - Reading: stale or thin futures prices plus a large tick produce short-lived error correction. This is not tradeable evidence; costs are not modelled.
- **MES_SK/MNQ_SK (same source, later window 2026-03-15 → 05-04).**
  - ρ(0) = 0.947, A = −0.034 [−0.052, −0.016].
  - OOS R² +0.0013, rel +0.0005, median forecast 0.14 tick.
- **PD-T2, MBT vs BTC.** α1 has the wrong sign; CS1 = 1.25 with CI [−0.75, 3.43]. Unidentified.
- **PA-T1.** Contracts ratio micro/E-mini (median daily): MES/ES 0.94, MNQ/NQ 3.71. The micro share is lowest at 15:30-16:30 ET (MES 4.7-4.9%, MNQ 18.7-19.0%).

## Deviations from PREREG

1. **EM-T1 shift window.**
   - Planned: choose the shift on 2026-01-20 → 02-28.
   - What happened: MES_SK starts 2026-03-15, so both pairs chose the shift on the first half of their overlap. The best shift is 0 for both, by a wide margin (100% vs ≤ 8%).
   - The MNQ overlap starts 2026-03-04 because `clean=True` drops MNQ_SK's excluded zero-volume window.
2. **EM-T2 for YM and RTY.** Their main 1h files are rebuilt from 1m, so the excluded vendor 1h variant was used (`'1h_vendor'`, `allow_excluded=True`).
3. **EM-T3(a)(b)** count raw bars (`clean=False`). Presence is a property of the feed, so off-contract or stale prints still count as present.
4. **EM-T3(c) "ETH" definitions.**
   - 1m version: overnight bars 18:00-09:29 ET.
   - 1h version: bars opening 18:00-08:00 ET.
   - The 16:00-17:00 hour is excluded in both.
   - The rolling 60-min statistic is the close range (max/min) inside a trailing 60-minute window. It is an upper bound on a directional move.
5. **PD-T1 scope.**
   - H1/H2/ETH splits were run for ES/NQ in both directions. Robustness pairs ran on the full sample and RTH.
   - The Epps curve was run for ES/NQ, ES/MES and MBT/BTC.
   - BTC was loaded for 2026-02-20 → 03-29.
6. **PD-T2.** ILS is also reported at each IS bound. This was added after MATH-2ii showed that the midpoint ILS is fragile.
7. **Post-hoc scripts**, labelled as such in their docstrings: `math_checks_posthoc.py`, `pd_t1_posthoc.py`, `em_posthoc_missing.py`.
8. **The "second vendor" is not independent.**
   - The data lab had already recorded `share_ohlc_equal = 1.0` (MES_SK vs MES) in `data/qc/analysis.json`. I had read only the key names before pre-registering.
   - Consequences: the MES_SK/MNQ_SK replication of PD-T1 is a different time window, not a different vendor. EM-T1 cannot measure cross-provider volume disagreement.

## Resumed attempt (2026-12-04 ~19:50-20:30 UTC)

**Reproduction.** `pd_t3_intraday.py`, `pd_t1_posthoc.py` and `pd_t2_infoshares.py` were re-run unchanged on the resumed
attempt. Every number they print matches the rows above (PD-T3 VS shares, block WPCs and R² checkpoints; PD-T2 CS, IS
bounds and CIs; post-hoc ACF and tail regression). The re-run overwrote `out/pd_t3_intraday.*`, `out/pd_t1_posthoc.*`
and `out/pd_t2_infoshares.*` with identical content (fixed seeds).

**Addendum pre-registration.** `PREREG_ADDENDUM_PD_T4_T5.md`, sha256 `88a9bf3c…` in `out/prereg_addendum.sha256`,
written before `pd_t4_t5.py` existed. What I had seen before writing it is listed in the file.

| ID | Prediction (short) | Result | n | Verdict |
|---|---|---|---|---|
| P23 | SPX close-to-close vs ES 16:00-to-16:00: corr ≥ 0.98, slope CI inside [0.90, 1.10] | corr 0.994 [0.983, 0.999]; slope 0.982 [0.928, 1.015]; residual RMSE 10.7 bp | 59 days (2026-01-21 → 04-15) | PASS |
| P24 | SPX daily open reflects only part of the overnight futures move: slope on ES(09:30) < 1, CI excludes 1 | **slope 0.710 [0.626, 0.767]**, R² 0.954; raw-difference RMSE 23.6 bp; median \|SPX gap\| 27 bp vs median \|ES 16:00→09:30\| 36 bp | 59 | PASS |
| P25 | R² largest at τ = 09:30 or 09:31 | largest at 09:30 (0.954); 09:25 0.949, 09:31 0.949, 09:35 0.915, 10:00 0.767 | 59 | PASS |
| P26 | OOS R² rel own for BTC ← MBT smaller than +0.0166 (MBT ← BTC) | **+0.0053** (vs zero +0.0040; sign-hit 0.534); ρ(+1) = 0.032, ρ(−1) = 0.027; A = +0.010 [−0.002, 0.021] | 27,405 sync minutes; 12,129 / 11,993 train/test | PASS (weak prediction) |

Reading of P24 (L4, consistent with the CME and S&P DJI method pages cited in PRICE_DISCOVERY.md): the vendor's SPX
"open" is an index value computed while part of the index still carries the previous close, so it captures about 71% of
the overnight move that ES had already priced. In 2005 the same vendor file has open = previous close on 97% of days, a
different (fully stale) convention.

**Post-hoc, not pre-registered** (`pa_t2_posthoc_gao.py`, written after PA-T2 was null): the Gao-Han-Li-Zhou form,
r_first = previous 16:00 → 10:00. NQL IS b = −0.0085 (t −0.56), OOS b = −0.026 (t −0.94), OOS sign-hit 0.485; ES 2026
b = +0.004 (t 0.16); NQ 2026 b = −0.008 (t −0.31). Null in both forms.

**Derivation checks** (`math_checks_resume.py` → `out/math_checks_resume.json`; verification, not hypothesis tests):
- Epps from Poisson last-trade staleness: E[ρ̂(Δ)] ≈ ρ(1 − s/Δ), s = 1/λ1 + 1/λ2 − 2/(λ1+λ2) = 50 s for the MATH-4
  design. Matches the simulation at Δ = 5/15/30/60 min (0.750/0.850/0.875/0.888 vs 0.753/0.841/0.864/0.887); fails at
  Δ ≤ 2 min, where the first-order formula ignores truncation (0.15 vs 0.41 at 1 min).
- Epps-implied effective staleness (L4): ES/NQ 0.9 s, ES/MES 0.5 s, MBT/BTC 4.3 s.
- Pure-noise CS: theory s2²/(s1²+s2²) = 0.80 vs VECM 0.806 (p = 2), 0.799-0.789 (p = 1-30).
- WPC sign form = Barclay-Hendershott form (max abs difference 3e-17).
- ILS = 0.5 exactly when IS1/IS2 = CS1/CS2; at the MATH-2ii IS midpoint ILS = 0.194; across the IS bounds 0.02-0.98.
- Put-call parity, BS gamma (closed form vs finite difference), bond DV01 (bump vs duration) agree to ≥ 7 digits.
- CME Allocation: every pro-rata allocation rounds to zero iff Q·max(q) < 2·Σq (checked on three examples).
- ES−MES 1m last-trade log difference: AR(1) 0.016, SD 0.73 ticks, 59% of synchronous minutes exactly 0 ticks, 97.8%
  within 1 tick (n = 83,790). It is bounce noise with no persistence, which is why PD-T2 cannot identify leadership.

**Deviations on the resumed attempt.** (9) PD-T4/PD-T5 were added after the original pre-registration, under their own
addendum. (10) `out/prereg.sha256` exists with the original hash (`f0db2b04…`, mtime 09:27, before every output file).

**Disclosure found after running PD-T4 (11).** Doc 26 §5 (`26_EQUITIES/EQUITIES.md`, test K4-T17 by the asset-class track)
had already run the same regression on the same 59 days: slope 0.710, CI 0.628-0.766. I had not read that section before
writing the addendum. P24 therefore reproduces K4-T17 from independent code on the same data and vendor. It is **not**
independent evidence. The CI differs only through the bootstrap draws.

**Instrument derivation checks** (`math_checks_instruments.py` → `out/math_checks_instruments.json`; verification only, no
market data):
- Leveraged-ETF decay: ln LETF ≈ L·ln I − L(L−1)/2·Σr². On three simulated years (Σr² = 0.108) the second-order error is
  ≤ 0.003 in log terms for L = 2, 3, −1, −2. The naive L × index error is 0.11-0.32.
- Carry: d ln F = d ln S − (r−q)dt to 2e-15. The basis converges to 0 at expiry.
- Perp funding at 0.01% per 8 h: 10.95% simple, 11.57% compounded per year.
- Margin: the initial margin is lost at a 1/L move; a 50% close-out triggers at 0.5/L (30:1 → 1.67%).
- Par swap rate on a flat 4% curve: 4.0000%.
- Conversion factor at 6% yield: 1.000 for a 6% coupon; 0.851 (4%, 10y); 1.149 (8%, 10y). CME maturity rounding is not
  implemented.
- Micro/E-mini tick-value ratio: 0.1.

## R10 red-team audit (2026-12-10; not pre-registered)

`r10_redteam.py` → `out/r10_redteam.json` and `out/r10_redteam.log`. These are robustness, transcription and leakage
audits by the independent red team. They are not new predictions.

All 13 author scripts were re-run from unchanged code in an isolated copy. Every reported value reproduced; the only
differences were runtime fields and two fields added later (deviation 6). The checks:

- **R1, PD-T4 roll day.** 2026-03-16 carries the vendor's ES March→June switch (49.56 points, about 74.5 bp) inside
  g_ES. It has Cook's D 1.50 (open) and 1.68 (close).
  - Without it: open b 0.743 [0.701, 0.774], R² 0.973; close b 1.005 [0.991, 1.019], RMSE 4.8 bp.
  - P23-P25 still pass, and the R² peak stays at 09:30.
  - K4-T17 (doc 26) shares the observation.
- **R2, PA-T2 and Gao, ES/NQ 2026, without the roll day.** b (t): ES +0.012 (0.49) and +0.010 (0.35); NQ −0.004
  (−0.19) and −0.003 (−0.10). The result stays null.
- **R3, lag leak.** All 20 lags of ES ← NQ lie within 0.74 HAC SE of the band ρ(0)·[ACF_ES(k), ACF_NQ(k)].
- **R4, EM-T3(c).**
  - Roll-Monday up-excursions include the step (0.75-1.05 pp).
  - NQL 2024-08-05 is −6.06% adjusted. Unadjusted it is about −6.28% (offset 708.5) to −6.56% (offset 1,518.5), so it
    is the closest approach to −7%, not 2025-04-07.
  - P20 still passes.
- **R5, transcription.** All PD-T1, PD-T2 and PD-T3 values match the docs. Holm rejects k = ±9 in ES ← YM, ES ← RTY,
  NQ ← RTY and ES ← MES (symmetric); the docs had not disclosed this.
- **R6, β_t CIs.** 29 of 30 contain 1. The exception is NQL 2023 at 15:00: 1.052 [1.008, 1.096].
