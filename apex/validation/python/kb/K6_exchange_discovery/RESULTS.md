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
