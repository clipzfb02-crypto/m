# 11 · Volume analysis: what bar volume measures, how to normalise it, VWAP and profiles, and why volume enters no score

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 11. Role: knowledge-base writer, volume science (volume types and trust, relative volume,
VWAP family, volume at price, volume at levels, volume and volatility, open interest). Key: `KB11_volume`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` §12 (volume science), §12.1 (open interest: four quadrants;
never substitute volume for OI), §12.2 (VWAP: session, anchored, rolling, bands, slope, cross, reclaim, distance), and
the §3.4 warning: *"A volume spike does not prove institutional buying."*

**Governing engine documents** (they govern where this document's reading differs; §15 lists every difference):
- `apex/APEX_ARCHITECTURE.md` **[ARCH]**: M10, M11, §18 removals, §20.1 A-33…A-37, §20.2 R-28, R-33, R-34.
- `apex/APEX_MATHEMATICS.md` **[MATH]**: F-22, F-24.
- `apex/APEX_FEATURE_REGISTRY.md` **[REG]**: VLM-01…04, AUC-01, SES-01, SES-03, RI-4, RI-5, the removals line.
- `apex/APEX_DATA_LIMITATIONS.md` **[DL]**: P9, N8.
- `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n]**.

**Companion documents (cross-referenced, not repeated):**
- `02_EXCHANGE_MECHANICS` **[KB02]** §6: why volume differs between providers.
- `03_MARKET_MICROSTRUCTURE` **[KB03]**: aggressor flow, delta, absorption.
- `22_EXECUTION` **[KB22]**: the thin-window cost multiplier.
- `23_FUTURES` **[KB23]** §10: futures volume, micros, K4-T7.
- `05_AUCTION_THEORY` and atlas 07 for auction-market theory.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §12 volume definitions, quality, relative volume, spikes, expansion, thin volume, oscillators | §2-§6 |
| §12 volume at breakouts and sweeps, effort vs result, climaxes | §11 |
| §12 volume and volatility | §12 |
| §12 volume by asset class (futures rolls, micros, FX tick volume, crypto venues, equities) | §13 |
| §12.1 open interest, four quadrants | §14 |
| §12.2 session, anchored, rolling VWAP; bands; slope; cross; reclaim; distance | §7-§9 |
| volume profile, POC, value area, HVN/LVN, TPO (spec §4.2 via M11) | §10 |
| §3.4 aggressor volume, CVD | pointer: KB03 §7-§9 |

**Tags.** Same scheme as KB03:
- **[atlas 08 §x]**: `apex/MARKET_KNOWLEDGE_BASE/08_volume_vwap.md`;
- **[E10-…]**: `apex/research/experiments/E10_volume_vwap.md` with its R10 section;
- **[V1]**: the check run for this document (`11_VOLUME_ANALYSIS/checks/v1_thin_vs_clock.py`, output
  `v1_thin_vs_clock.out.txt`);
- **L1-L5**, source classes and verification tags as in KB03's header.

**What this document does not repeat.** Atlas 08 is the feature-level reference: 23 features with Pine sketches, memory
budgets, anchors per asset class and Phase 6 experiments VX-08-1…11. E10 is the experiment that tested volume's
forecasting value. This document (i) gives each volume topic one A-K treatment; (ii) adds V1, a measurement of what the
engine's RVOL-based THIN flag actually flags; (iii) brings in E10 R10's corrections (Holm, tick-grid geometry), which
the atlas and the ledger still quote in their first-pass form; and (iv) records where the atlas and the engine design
differ (§15).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | What does `volume` measure? | It depends on the feed: contracts on one central book (CME futures), share volume of uncertain venue scope (stocks), update counts (FX and CFD "tick volume"), one venue's coin quantity (crypto). Only futures volume is complete for its contract. | [atlas 08 §3.1]; [KB02 §6]; [KB23 §10] |
| 2 | Can volume be trusted on a given chart? | M10 decides with a weight: 1.0 futures, 0.6 crypto/stock/other, 0.4 tick volume or forex, 0 index/economic. It is zeroed on empty, constant or `na` volume and halved when > 10% of bars are zero. Only the *order* of the weights is supported by data. | [MATH F-22]; [E10-G1, F4b] |
| 3 | Does relative volume predict follow-through at breakouts or sweeps? | No. 1 of 4 primary cells passed on NQ (low-volume rejections re-taken; Holm within the family 0.033, not significant over all 9 primaries at 0.075). It is 91% an Asia-hours effect, and it failed a 21-instrument hold-out (−1.4 pp [−6.0, +3.2]). | [E10-Q1, X2, F5, R10] |
| 4 | Does volume add to volatility forecasting? | Barely. With the clock in the baseline it adds +0.0069 (5m) and +0.0055 (1h) out-of-sample R² at H = 12 bars, below the pre-registered 0.02 (FAIL). Deseasonalised log volume and log range correlate at ρ ≥ 0.5 on 28 of 31 futures roots. | [E10-F3]; [KB23 K4-T7] |
| 5 | Is VWAP a target or a reversion level? | No. NQ 5m deviations of \|z\| ≥ 2 flip sign between halves (OOS −0.106 ATR [−0.241, +0.023]); the effect at large ATR distances is shared by a time-weighted placebo; the E16 VWAP re-entry setup is negative after costs. | [E10-Q2]; [E16 T.1] |
| 6 | What do VWAP bands contain? | About 65% (±1σ) and 97% (±2σ) of session volume on NQ, not 68/95%. The moment-consistent σ_u keeps that coverage from 1m to 1h; the standard σ shrinks 8% on 1h. | [E10-F6] |
| 7 | Are profile levels targets? | No. Naked RTH POCs were touched at 0.179 vs 0.185 for distance-matched levels. The value area is robust to bar resolution (Jaccard ≥ 0.87 from 60-minute bars); the POC is fragile. | [E10-Q3, X1] |
| 8 | What does the THIN flag flag? | **V1 (new):** with the engine's 30-minute slot means, THIN fires on 2.80% of NQ 5m bars. 12.6% of bars in the 16:00-18:00 ET clock window are THIN, and the flag piles onto the last bars of the 16:00 slot (65% THIN at 16:25). With a per-bar (HH:MM) slot it fires on 1.74% of bars, reproducing atlas 08. The 30-minute version partly measures position inside the slot. | [V1] |
| 9 | Can open interest quadrants be read? | No. ΔOI > 0 means as many new longs as new shorts; price direction does not say who initiated. Volume is never a substitute for OI. | [atlas 08 §3.21]; [study: x1_positioning] |
| 10 | What does the engine compute from volume? | A trust weight, RVOL and THIN as readouts, and an optional session profile estimate (M11, off). Volume enters no score, no filter and no path cost. | [MATH F-22]; [REG removals]; [LEDGER rows 108-117] |

**What APEX should do**
- **INCLUDE-CORE:**
  - the trust weight wV and its zero/constant/`na` rules (M10);
  - the slot table and RVOL as a readout;
  - unit and venue labels;
  - roll-week and micro-contract awareness (documentation and flags).
- **INCLUDE-OPTIONAL (off by default, display only):**
  - THIN readout;
  - session VWAP and σ_u bands;
  - anchored, rolling and multi-session VWAP display;
  - the session profile estimate (VA band, POC band);
  - FX RVOL at ≥ 1h.
- **RESEARCH-ONLY:**
  - breakout volume as a ledger cell (`BRK_VOL`);
  - cumulative RVOL;
  - the 5m/60-bar volatility cell;
  - COLLAPSE and interleave detectors;
  - OI in the positioning track.
- **EXCLUDE:**
  - volume filters and votes;
  - VWAP distance, slope, cross and reclaim as features;
  - VWAP bands as targets;
  - naked POCs and LVN path costs;
  - stopping volume, effort-vs-result and climax weights;
  - OBV/A/D/CMF/MFI;
  - pool size from volume;
  - trade intensity;
  - OI inferred from volume.

---

## 1. Scope, notation and conventions

**Notation.**

| Symbol | Meaning |
|---|---|
| V_t | bar volume |
| p_t | the bar's price for weighting (hlc3 by default; the bar midpoint m_t = (H + L)/2 in the moment-consistent form) |
| W_t = Σ_{k=a}^{t} V_k | cumulative volume since anchor a |
| VWAP_t = Σ V_k·p_k / W_t | volume-weighted average price since a |
| s(t) | the slot (clock bucket) of bar t |
| B_t | the slot baseline |
| RVOL_t = V_t/B_t | relative volume |
| ℓ_t = ln RVOL_t | log relative volume |
| wV | volume-trust weight |
| A | ATR14 |
| POC | the row of maximum volume |
| VA | value area: the contiguous band around the POC holding 70% of volume |
| OI | open interest |

**Evidence levels.** `volume` is L1 on the feed's own definition. RVOL, VWAP, bands and profiles are L2. A profile
built from bars (not trades) is L2-proxy, labelled "estimate". Readings such as "institutions are buying", "stopping
volume" or "absorption" are L5 and never displayed (KB03 §9).

**Modules fed:**

| Module | What this document feeds | Status in v1 |
|---|---|---|
| M01 Data Integrity | volume-quality flags (empty, constant, zero-heavy) | CORE through wV |
| M10 Volume | wV, slot table, RVOL, THIN | CORE (wV, table); readouts CTX |
| M11 Auction | session profile estimate (VA/POC) | OPTIONAL-OFF, display only [REG AUC-01] |
| M12 Session | slot index, home zones, THIN_WINDOW | CORE |
| M22 Risk Assessment | — | not used: the cost multiplier uses the clock window, not THIN [REG RI-5] |
| M25 Visual | VWAP and profile displays, labels | OPTIONAL-OFF |
| M17/M18/M19/M20/M21 | — | **not used**: volume enters no score, ranking, setup, forecast or probability (E10 Q1-Q4; REG removals line) |

---

## 2. What bar volume is: types, provenance and venue scope

### A. Concept
`volume` is whatever the chart's data feed counts during the bar. The same word covers different quantities:

| Kind | Meaning | Typical feed |
|---|---|---|
| Contract volume | contracts matched on one exchange book | CME futures |
| Share volume | shares traded; consolidated or single-venue; with or without extended hours | US stocks/ETFs (TradingView's scope unverified) |
| Tick volume | number of price updates on the broker's feed | spot FX, CFDs (`syminfo.volumetype == "tick"`) |
| Base / quote volume | one crypto venue's quantity in coin or quote currency | crypto pairs |
| None | no volume | cash indices, many CFDs |

Open interest is a stock of open contracts, not a flow (§14). Aggressor volume is not available (KB03 §7). [atlas 08
§3.1; L1 definitions]

### B. Foundation
- Exchange and vendor documentation: KB02 §5-§6 lists the mechanisms by which providers' volumes differ:
  - block, EFRP and off-book trades;
  - spread and implied legs;
  - end-of-day vs intraday feeds;
  - consolidated vs single venue;
  - time stamping and bar alignment;
  - corrections;
  - tick count vs contract volume;
  - delayed or partial feeds.
- Pine: `syminfo.volumetype` returns "base", "quote", "tick" or "n/a", and only "on some symbols only, mostly in the
  crypto sector" [DOC, Pine reference, via atlas 08].

### C. Mechanism
- Futures trade on one central book, so the count is complete for that contract.
- FX is over the counter with no consolidated tape, so a broker can count only its own updates.
- Equities and crypto are fragmented across venues.

A volume feature therefore means different things on different charts, and comparisons across feeds are invalid unless
the feed is named.

### D. Mathematics
- Notional volume = V·P·pointvalue.
- Quote-to-base conversion on crypto: V_base ≈ V_quote/hlc3. On Binance BTCUSDC 1h (16,560 bars) the median |error| is
  0.038% (p99 0.37%), against 0.12% with the close as divisor; the error is bounded by the bar's range [atlas 08 §3.18
  R10]. L2.

### E. Data
The project holds CME futures (several vendors, which turned out to be one: KB02 found the "second vendor"
byte-identical to the first), Binance klines with taker volume, Bitstamp BTC, and EURUSD broker tick volume. A vendor's
1h volume is within 1% of the sum of its 1m volumes in 100% of full hours on ES and NQ (exact in 99.86%) [KB02
K6-EM-T2]. No
equity volume with known venue scope exists [DL N8].

### F. Implementation
M10 reads `syminfo.type` and `syminfo.volumetype` for the trust weight (§3) and labels units on crypto ("BTC" or "USD").
`syminfo.volumetype == "n/a"` must never be read as "no volume", because that would disable volume on most futures and
stocks [atlas 08 §3.1].

### G. Reliability
Definitions: strong [DOC]. Cross-provider disagreement on futures could not be measured: the two vendors are one
[KB02 §6].

### H. Failure
Comparing tick volume with contract volume; assuming a stock's volume is consolidated; reading one crypto venue as "the
market".

### I. Validation
VX-08-6 (true broker tick volume vs 6E futures volume for the same weeks) [atlas 08 §8]. Not run.

### J. APEX integration
M10 trust weight and labels (CORE). The volume kind is shown in the M10 tooltip.

### K. Sources
Atlas 08 §3.1, §3.17-§3.19; KB02 §5-§6 (K6-EM-T2); KB23 §10; Pine v6 reference `syminfo.volumetype`, `syminfo.type`
[DOC].

---

## 3. Volume trust: the wV gate

### A. Concept
One number per chart and bar that says whether volume readouts may be shown at all, and how they are labelled. It is a
permission for display, never a score weight.

### B. Foundation
Design values from atlas 01/08 (FULL 1.0, PARTIAL 0.6, PROXY 0.4, NONE 0). E10 supports their *order*, not their sizes
[E10-G1; MATH F-22].

### C. Mechanism
- A synthetic or broken volume series (all zeros, a constant, `na`) produces confident-looking RVOL and VWAP values
  that mean nothing.
- A zero-heavy series (a thin CFD) produces unstable ratios.

### D. Mathematics [MATH F-22; REG VLM-01; ARCH R-34]
- wFeed:

  | Condition (checked in this order) | wFeed |
  |---|---|
  | `syminfo.type == "futures"` | 1.0 |
  | `volumetype == "tick"` or type "forex" | 0.4 |
  | type "index", "economic" or "fundamental" | 0 |
  | every other type (crypto, stock, fund, dr, spot, commodity, swap, spread, option, unknown) | 0.6 |

  There is no "cfd" type in the v6 reference list [ARCH A-33].
- wV = 0 in any of these cases:
  - Σ_{50} nz(V) = 0;
  - volume is constant (stdev over 100 bars = 0, or ≥ 20 identical values);
  - before bar 99;
  - on any bar whose volume is `na`.
- Otherwise wV = wFeed × (0.5 if the zero-volume share over 100 bars > 10%, else 1).

### E. Data
`volume`, `syminfo.type`, `syminfo.volumetype`.

### F. Implementation
M10, O(1) running windows. Not built in v1 [ARCH A-34]:
- the COLLAPSE gate (median RVOL over the last session < 0.2, "contract switch?");
- the interleave detector (alternating contract months).

### G. Reliability — results
- On natural feeds the three rules gave 0.000% false flags on 9 clean series and flagged 99.40% of a real
  16,422-bar zero-volume stretch (MNQ) and 99.94% of Bitstamp 1-minute zero runs. That is a pre-registered PASS
  [E10-F4b, via atlas 08 §3.1]. L2.
- The ATR-scaled interleave detector failed narrowly (raw GC 1h 43.3 per 1,000 bars vs clean 1h series 0.44-2.08,
  with YM just above the bound) [E10-F4a].
- COLLAPSE caught the 2025 early-switch episodes on vendor continuous ES/NQ/YM/RTY 1h series (87-94% of their bars),
  with 0.65-1.4% false flags on vendor 1h files. It was exploratory, one setting [E10-X3].

### H. Failure
- A feed that changes its volume definition silently.
- A continuous series that starts on a non-front contract: COLLAPSE needs ≥ 10 prior sessions and cannot see it
  [ARCH A-34].

### I. Validation
Phase 6: COLLAPSE on a second vendor or TradingView's own continuous contracts; VX-08-8 for interleave.

### J. APEX integration
M10 → M25/M26 (CORE). With wV = 0 the readouts show "no volume"; nothing is scored either way.

### K. Sources
MATH F-22; REG VLM-01, RI-4; ARCH A-33, A-34, R-34; E10 G1, Q5d, F4a, F4b, X3; atlas 08 §3.1.

---

## 4. Relative volume (RVOL) and the slot clock

### A. Concept
Volume divided by the typical volume at the same time of day. Raw intraday volume is mostly a clock: it peaks at
openings and falls at lunch and overnight. Any volume feature that is not clock-adjusted measures the time of day.

### B. Foundation
- The intraday volume pattern is a robust stylised fact. It is not stationary:
  - its convexity in DJIA stocks changed after 2008 (Graczyk & Queirós 2018, arXiv 1810.12099);
  - crypto patterns grew stronger over the years (Hansen, Kim & Kimbrough 2021, arXiv 2109.12142);
  - metals volume peaks at the opens and closes of major markets (Batten et al. 2017).
  All three are [PRE, paper-index, via atlas 08 §3.2].
- Volume co-moves with absolute price change (Karpoff 1987, JFQA 22(1), a survey) [PR, study-verified, abstract].

### C. Mechanism
RVOL measures participation relative to the clock, not direction. A ratio of 2 at 10:30 ET means twice the usual 10:30
activity. That usually goes with a larger range (§12), so RVOL is partly a volatility readout.

### D. Mathematics: two slot definitions

| | Atlas 08 / E10 (per-bar slot) | ARCH R-33 / MATH F-22 (governs) |
|---|---|---|
| Slot | elapsed time from the session start, in chart-bar units (one slot per bar position) | 30-minute slots in the session's home IANA zone (60-minute on 1h charts) [REG SES-01] |
| Stored value | each session's V at that bar position | each session's **mean volume per bar** in that 30-minute slot |
| Baseline B_t | median of the last 20 sessions' values (≥ 10) | median of the last 20 stored means (≥ 10) |
| Memory | slots × 20 (5m CME: 5,520 floats) | 48 × 20 floats |
| No session template | — | RVOL and THIN `na` [ARCH R-28] |

- Both use the median, not the mean. On NQ 5m mean and median baselines agree in rank (Spearman 0.964), but the median
  RVOL is about 15% higher, so fixed thresholds move (RVOL ≥ 1.5 on 21.7% vs 14.8% of bars) [E10-X2].
- A per-slot *sum* would make RVOL ≈ 1/6 on 5m; hence the mean per bar [ARCH R-33].

### E. Data
NQL 5m (NQ continuous, back-adjusted), 2022-12 → 2025-12, 767 trading days (median 276 bars per day) for V1.

### F. Implementation
M10 slot ring, read before write (baseline from previous sessions only). V1 reimplements both definitions in Python:
- 30-minute slots in New York time;
- trading day starting 18:00 ET;
- an HH:MM per-bar slot as the stand-in for the atlas's elapsed-time slot. On CME, sessions open at 18:00 ET all year,
  so the two coincide.

Run: `python3 -I apex/APEX_KNOWLEDGE_BASE/11_VOLUME_ANALYSIS/checks/v1_thin_vs_clock.py` (output saved in
`v1_thin_vs_clock.out.txt`).

### G. Reliability — results
- RVOL has no follow-through information at breakouts or sweeps (§11) and adds little to volatility forecasts (§12).
- **Fixed cut-offs do not transfer:**
  - the NQ 5m median-baseline classes (high ≥ 1.75, low < 0.93) put the class shares outside ±3 pp on 6 of 11 other
    series (e.g. CL 5m high share 24.0% vs 32.8%);
  - κ 0.75-0.86;
  - VX-08-2 failed [E10-F4d].

  Any class labels must use per-chart quantiles from past bars.
- **V1: the two slot definitions disagree in a structured way.**
  - Spearman between the two RVOLs is 0.921; THIN agreement is 98.6%.
  - 2,512 bars are THIN only under 30-minute slots, and 324 only under per-bar slots.
  - Within a 30-minute slot, the 30-minute RVOL falls with the bar's position. Median RVOL by 5-minute position:

    | Position in slot | 1st | 2nd | 3rd | 4th | 5th | 6th |
    |---|---|---|---|---|---|---|
    | Median RVOL | 1.123 | 0.947 | 0.900 | 0.900 | 0.886 | 0.875 |

  - It is strongest where volume changes fast inside the slot. Median RVOL by minute:

    | Slot | :00 | :05 | :10 | :15 | :20 | :25 |
    |---|---|---|---|---|---|---|
    | 16:00 | 3.11 | 1.05 | 0.75 | 0.41 | 0.28 | 0.24 |
    | 18:00 | 1.93 | 1.00 | 0.85 | 0.75 | 0.70 | 0.61 |
    | 09:30 | 1.50 | 1.05 | 0.92 | 0.91 | 0.83 | 0.70 |
    | 08:30 | 1.24 | 1.02 | 0.97 | 0.89 | 0.84 | 0.82 |

    (For 09:30 and 08:30 the columns are minutes :30-:55.)

  The 30-minute slot mean is an average over a within-slot profile. On a sub-30-minute chart, RVOL against it compares
  each bar with the slot's average bar, not with bars at the same minute. L2.

### H. Failure
- **DST mismatch weeks.** The European-open volume spike moved from the 03:00 to the 04:00 ET bucket on 93% of
  US/UK mismatch days (n 15) [study: asset_specific A1]. Home-zone slots (M12 SES-01) handle London's own clock; an
  ET-fixed window would not.
- **News sessions.** They inflate a mean baseline for 20 sessions (hence the median).
- **Holidays.** They are written into the baseline because Pine has no holiday calendar; the median limits the damage
  to one value in 20 [atlas 08 §3.2].
- **Roll weeks** (§13).

### I. Validation
VX-08-2 (Pine-Python parity including DST and roll weeks). Open question §17: whether per-bar or 30-minute slots should
define RVOL on sub-30-minute charts.

### J. APEX integration
M10 readout ("volume context", Detailed view, only when wV > 0) [REG VLM-02]. Zero weight everywhere. The 30-minute slot
governs; V1's finding is reported as a definition conflict (§15 item 1), not changed here.

### K. Sources
ARCH R-28, R-33; MATH F-22; REG VLM-02, VLM-04, SES-01; E10 X2, F4d; atlas 08 §3.2; V1; Graczyk & Queirós (2018); Hansen,
Kim & Kimbrough (2021); Batten et al. (2017); Karpoff (1987).

---

## 5. Volume percentile, z-scores, spikes, expansion, contraction and the THIN flag

### A. Concept
- **Volume percentile (VPCT)** and the robust z-score rank the current bar's volume against recent bars.
- **Spike and dry-up flags** mark extremes.
- **Expansion and contraction** are persistent states of high or low clock-adjusted volume.
- **THIN** marks very low participation.

### B. Foundation
- Volume and volatility cluster together; volume helps bound near-future maximum volatility (Zheng, Qiao, Tenenbaum,
  Stanley & Li 2014, arXiv 1403.5193) [PRE, paper-index].
- Thin periods have wider spreads and less depth [atlas 09; KB03 §2].

### C. Mechanism
Un-normalised percentiles measure the clock: an intraday VPCT of 0.1 means "quiet hour", not "low conviction". A
clock-adjusted state measures unusual participation, which mostly co-moves with unusual range.

### D. Mathematics
- Atlas 08 §3.5:
  - x_t = EMA_5(ℓ_t), with ℓ_t = ln RVOL_t clipped to [−3, 3];
  - EXPANSION on x ≥ ln 1.5, exit below ln 1.2;
  - CONTRACTION on x ≤ ln 0.7, exit above ln 0.85;
  - THIN_t = RVOL_t ≤ 0.3.
- Engine: THIN_t = RVOL_t ≤ 0.3 with the 30-minute-slot RVOL [MATH F-22; REG VLM-03]; THIN_WINDOW = the decision bar's
  open lies in 16:00-18:00 ET on CME symbols [MATH F-24; REG SES-03].

### E. Data
NQL 5m 2022-12 → 2025-12 (V1); NQ 5m firing rates in atlas 08 §3.5 R10 (n 206,992).

### F. Implementation
THIN is a readout only. The M22 cost multiplier m = 1.5 uses THIN_WINDOW, not THIN [REG RI-5].

### G. Reliability — results

**Atlas 08 (per-bar slot):**
- THIN on 1.74% of bars (Asia 2.09%, London 1.68%, RTH 1.54%).
- EXPANSION holds on 23.6% of bars and CONTRACTION on 23.0%. About half of all bars are outside NORMAL, so these are
  not rare states [atlas 08 §3.5 R10].

**V1 (engine definition, 30-minute slot), NQL 5m, 206,992 of 209,752 bars with RVOL defined:**

| Statistic | 30-minute slot (engine) | Per-bar HH:MM slot (atlas/E10) |
|---|---|---|
| THIN share of bars | **2.80%** (5,797) | **1.74%** (3,609), reproducing atlas 08 |
| P(THIN \| clock window 16:00-18:00 ET) | 12.6% | 0.23% |
| P(THIN \| outside the window) | 2.37% | — |
| P(clock window \| THIN) | 18.9% | — |
| THIN share at 16h ET / 18h ET | 12.6% / 5.1% | 0.2% / 2.6% |
| THIN share at 13-15h ET | 0.1-0.6% | 0.0-0.2% |
| THIN share in other hours | 1.6-4.3% | 1.2-3.2% |
| P(short day \| THIN) | 2.8% | 4.1% |

Further V1 results, engine definition:
- **Short days.** 4 of 767 trading days have < 80% of the median bar count. P(THIN | short day) = 32.2% vs 2.7% on
  normal days, but they hold only 2.8% of THIN bars.
- **Concentration.** The top 5% of days (38) hold 44.8% of all THIN bars, so THIN clusters in a few low-activity days.
- **Clock window vs RVOL.** Median volume per bar in the clock window is 646, against 6,808 in NY AM and 620 over all
  bars. Median RVOL there is 0.844 (NY AM 0.958, all 0.934).

  The window is *absolutely* thin but *relatively* normal. That is why the RVOL flag and the cost window answer
  different questions.
- **Within the 16:00 slot.** THIN share rises from 0% on the first two bars to 26.6%, 56.6% and 65.4% on the last
  three. A volume spike at the slot's first bar raises the slot mean, and the quiet bars before the 17:00 halt fall below
  0.3 of it.

**Reading.** Under the engine's definition, 18.9% of THIN bars fall in the 16:00-17:00 clock window, almost all on the
last bars of the 16:00 slot, and the 18:00 slot shows the same within-slot rise (THIN 0% at 18:00 to 15.7% at 18:25):
a within-slot artefact on a sub-30-minute chart. They are "thin" against an average that includes the slot's own opening spike. The rest
spread across overnight hours and a few quiet days. A per-bar slot removes the 16:00 artefact (0.2%) and keeps the
overnight pattern. L2, one instrument and timeframe.

**Cost relevance** (why the engine ties costs to the clock): thin hours cost 2.4-3.6× more per unit of movement in Asia
than in NY AM on index futures 1m-15m [E12 B1, via REG VLM-03].

### H. Failure
- Reading EXPANSION as a second volatility vote next to M09 (double count).
- Reading a spike as institutional buying (spec §3.4).
- Reading THIN under 30-minute slots as low liquidity on the last bars of a slot that opened with a spike.

### I. Validation
VOL-X10 (owned by atlas 09) for the thin flag. Open question §17: per-bar vs 30-minute slot for THIN on sub-30-minute
charts.

### J. APEX integration
- THIN: M10 readout only [REG VLM-03]. ARCH governs over atlas 08's INCLUDE-CORE feed into costs and alerts and over
  the ledger's "feeds tradeability and alert suppression" (row 109) (§15 item 2).
- EXPANSION and CONTRACTION: not in v1.
- VPCT: fallback only.

### K. Sources
V1; atlas 08 §3.4-§3.5; MATH F-22, F-24; REG VLM-03, SES-03, RI-5; E12 B1; Zheng et al. (2014).

---

## 6. Volume moving averages and oscillators (OBV, A/D, CMF, MFI, PVT, NVI)

### A. Concept
Classic indicators that accumulate volume signed by the bar's direction or close location.

### B. Foundation
Practitioner indicators [PH]. No project test of the oscillators themselves.

### C. Mechanism
Each one weights volume by a function of the bar's price change or close location. That is the bar-sign or
close-location "delta proxy" of KB03 §7, accumulated.

### D. Mathematics
- OBV_t = OBV_{t−1} + sign(C_t − C_{t−1})·V_t.
- A/D_t = A/D_{t−1} + V_t·(2C − H − L)/(H − L).
- CMF_n = Σ_n V·(2C − H − L)/(H − L) / Σ_n V.

### E. Data
OHLCV.

### F. Implementation
None.

### G. Reliability
The building blocks add nothing beyond the bar's own return against true aggressor flow (ΔR² −0.020 to +0.018 on CME;
KB03 §7) [E10-Q4]. Accumulating them adds a drift, not information.

### H. Failure
"Volume confirmation" counted beside momentum, which is a double count [atlas 08 §3.6].

### I. Validation
None planned.

### J. APEX integration
**Not used**: they duplicate the delta-proxy family and momentum, and carry the forbidden reading [atlas 08 §3.6
EXCLUDE].

### K. Sources
Atlas 08 §3.6; E10-Q4; KB03 §7.

---

## 7. Session VWAP (spec §12.2)

### A. Concept
The volume-weighted average price since the session anchor. It is an execution benchmark (E): orders are judged
against it, and CME settles the E-mini S&P on a 30-second VWAP ending 15:00 CT [study-verified: classic_levels P16].

### B. Foundation
VWAP as a benchmark is official and practitioner knowledge. The figure "about half of institutional flow is
VWAP-benchmarked" is [unverified] (study graded it weak-moderate, not opened) [atlas 08 §3.7]. Forecasting the intraday
volume curve for VWAP execution is a research field of its own (Cucuringu, Li & Zhang 2025, arXiv 2505.08180)
[PRE, paper-index].

### C. Mechanism
VWAP is a filter that always moves toward price, with gain V_t/W_t, so "price returns to VWAP" is partly mechanical.
Benchmarked algorithms trade *around* VWAP, not toward it.

### D. Mathematics
- VWAP_t = Σ_{k=a}^{t} V_k p_k / W_t.
- Update identity (exact): VWAP_t − VWAP_{t−1} = (V_t/W_t)·(p_t − VWAP_{t−1}). On one NQ 5m session (276 bars) the
  identity held to 2.7e-12 points; the gain was 0.239 at bar 2 and 0.0009 at the last bar [atlas 08 §3.7 R10].
- Anchors:
  - CME ETH: `timeframe.change("D")` = 18:00 ET;
  - CME RTH: the first bar inside 09:30-16:00 New York. `session.isfirstbar_regular` fires at 18:00 on futures and
    cannot anchor RTH;
  - crypto: 00:00 UTC, by convention.
- On 1h CME charts whose bars open on the hour, a chart-bar RTH VWAP starts at 10:00 and misses the 09:30-10:00 volume
  [atlas 08 §3.7 R10].
- Validity: the anchor has occurred on this chart, ≥ 6 bars since the anchor, and W_t > 0.

### E. Data
E10's 1-minute session VWAP reproduced the vendor's ETH VWAP to 5e-6 points [E10 A1].

### F. Implementation
`ta.vwap(src, anchor, mult)` [DOC]. Parity of its band formula is unverified (§8).

### G. Reliability — results
- **As a reversion or continuation signal** [E10-Q2, NQ 5m, H = 12 bars]:
  - H2.1 (|z| ≥ 2): OOS −0.106 ATR [−0.241, +0.023] vs IS +0.119. The sign flips: FAIL.
  - H2.2 (VWAP beyond price-only references): b_vwap +0.017 [−0.047, +0.078]: FAIL.
  - H2.3 (volatility terciles): FAIL.
  - The effect at |distance| ≥ 2 ATR (+0.070) is shared by a time-weighted placebo (+0.065), so it is not a volume
    effect.
- **As a target** [study: classic_levels T4]: frozen session-VWAP reach +1.51 pp (z 2.9) on CME 1h, smaller than a
  frozen TWAP placebo (+2.89 pp).
- **As a setup** [E16 T.1]: the VWAP 2σ re-entry setup (RG_VWAP) has net R −0.14 to −0.24 in the three development
  cells (edge over matched random entries −0.015 to −0.022R) and −0.12 to −0.28 in the three test cells (edge −0.098 to
  +0.009R), every edge CI including 0; it was dropped at test. Negative after costs, no edge before.

### H. Failure
Used as a target, a magnet or a bias vote. On tick-volume feeds it is a "tick-weighted" average. On one crypto venue it
is that venue's VWAP.

### I. Validation
Done: E10-Q2, E16. Open: `ta.vwap` parity in Phase 5.

### J. APEX integration
OPTIONAL-OFF display [LEDGER row 111], labelled with feed and units. EXCLUDE as a feature [REG removals line].

### K. Sources
Atlas 08 §3.7; E10 A1, Q2; E16 (RG_VWAP); study classic_levels T4, P16; Cucuringu et al. (2025); Pine `ta.vwap` [DOC].

---

## 8. VWAP bands, distance, slope, cross and reclaim (spec §12.2)

### A. Concept
- **Bands:** VWAP ± m·σ.
- **Distance:** in ATR (d) or σ units (z).
- **Slope:** the change of VWAP.
- **Cross:** the close changes side.
- **Reclaim:** the close returns after a run on the other side.

### B. Foundation
Definitions only. There is no peer-reviewed test of reversion after a VWAP deviation [study: classic_levels §1.7, via
atlas 08 §3.8].

### C. Mechanism
- Slope is redundant: by the update identity it equals the volume share times the distance (§7 D).
- Cross and reclaim are discrete versions of the distance.

### D. Mathematics [atlas 08 §3.8, §3.11]
- **Standard form.** σ²_t = Σ V_k (p_k − VWAP_t)²/W_t.
- **Weighted Welford update** (exact, never negative):
  - W_t = W_{t−1} + V_t;
  - μ_t = μ_{t−1} + (V_t/W_t)(p_t − μ_{t−1});
  - S_t = S_{t−1} + V_t(p_t − μ_{t−1})(p_t − μ_t);
  - σ²_t = S_t/W_t;
  - skip the update when V_t ≤ 0 or `na`.
- **Moment-consistent form** (uniform volume over [L, H], law of total variance):
  - VWAP^u = Σ V_k m_k/W;
  - σ²_u = Σ V_k[(H_k − L_k)²/12 + (m_k − VWAP^u)²]/W.
- **Readouts.**
  - d_t = (C_t − VWAP_t)/A_t.
  - z_t = (C_t − VWAP_t)/σ_u, shown only when σ_u ≥ 0.25·A_t.
  - Slope: k-bar slope/(k·A), k = 5.

### E. Data
N1 NQ, 734 full ETH sessions (band coverage).

### F. Implementation
None in v1 beyond an optional display.

### G. Reliability — results [E10-F6, NQ, share of session 1-minute volume inside the band, median]

| Chart | standard ±1σ | standard ±2σ | moment-consistent ±1σ | moment-consistent ±2σ |
|---|---|---|---|---|
| 1m | 64.9% | 96.8% | 65.1% | 96.8% |
| 5m | 64.2% | 96.5% | 65.2% | 96.8% |
| 1h | 58.5% | 93.9% | 66.6% | 97.4% |

- The pre-registered hypothesis passed. The 1h-vs-5m gap at ±1σ is 1.4 pp for σ_u and 5.6 pp for the standard σ.
- The standard σ is 8% smaller on 1h than on 1m (median ratio 0.918); σ_u is stable (1.018).
- Coverage of traded volume is not the probability that price stays inside the band. L2.

### H. Failure
Bands labelled 68/95%; bands as targets or fade levels; z on the first bars of a session (σ collapse).

### I. Validation
Done for NQ (VX-08-4b). ES coverage was not run. `ta.vwap` band parity with either formula is unverified (Phase 5).

### J. APEX integration
σ_u bands: OPTIONAL-OFF (Detailed), never described as probability bands [LEDGER row 112]. Distance, slope, cross and
reclaim: **EXCLUDE as features** [LEDGER row 113; REG removals], because they are redundant with price-only measures or
null.

### K. Sources
Atlas 08 §3.8, §3.11; E10 Q2, F6; LEDGER rows 112-113; Pine `ta.vwap` [DOC].

---

## 9. Anchored, rolling and multi-session VWAP (spec §12.2)

### A. Concept
- **Anchored VWAP (AVWAP):** accumulated from an event bar (a confirmed swing, a gap, a week open).
- **Rolling VWAP:** over the last N bars.
- **Multi-session VWAP:** over weeks or months.

### B. Foundation
Practitioner tools [PH]. No project result supports them as levels.

### C. Mechanism
An AVWAP from a swing is the volume-weighted average entry of everyone who traded since then. That is a description, not
a force. A rolling VWAP of N bars is close to an N-bar moving average when volume is flat.

### D. Mathematics
The same formula as §7 with anchor a = the event bar, or a sliding window of N bars, implemented with two running sums
and subtraction of the bar leaving the window.

### E. Data
OHLCV.

### F. Implementation
None in v1.

### G. Reliability — results
Weekly and monthly VWAP as targets: BTC −2.9 / −2.8 pp vs baseline [study: classic_levels T1, via atlas 08 §3.10]. A
multi-session VWAP that spans a futures roll mixes two contracts and must be flagged [atlas 08 §3.7].

### H. Failure
Used as a level family; subjective anchors (a hand-picked bar is hindsight).

### I. Validation
None planned.

### J. APEX integration
AVWAP display OPTIONAL-OFF with objective anchors only; EXCLUDE as features [LEDGER row 113].

### K. Sources
Atlas 08 §3.9-§3.10; study classic_levels T1; LEDGER row 113.

---

## 10. Volume at price: profile, POC, value area, HVN/LVN and TPO

### A. Concept
The distribution of traded volume over price rows within a window. The **POC** is its maximum row. The **value area**
is the contiguous band holding 70% around the POC. HVN and LVN are local peaks and troughs. **TPO** is the time-at-price
fallback when there is no volume.

### B. Foundation
Auction-market theory (KB05, atlas 07) [PH/EDU]. Pine has no trade-by-price data outside the Premium-only footprint, so
any profile is an estimate built from bars [DL; atlas 08 §3.12].

### C. Mechanism
A bar's volume is spread over its range by assumption. The VA is a broad summary and survives coarse inputs. The POC is
an argmax over a flat-topped distribution, so it is sensitive to resolution.

### D. Mathematics
- Uniform allocation: an intrabar with rows r_lo…r_hi adds V/(r_hi − r_lo + 1) to each row (difference-array form).
  Close-only or hlc3-point allocation is worse: VA Jaccard 0.74 vs 0.97 [E10-X1].
- Row size ρ = k·tick at fine rows, rebinned to about 48-100 display rows; rebinning costs almost nothing (VA Jaccard
  0.96) [atlas 07 R3b-T1, via atlas 08].

### E. Data
NQ RTH 733 sessions (fidelity), 1-minute reference; 6E with 1-second bars (23 sessions).

### F. Implementation
M11 AUC-01: a session profile estimate from chart bars ≤ 1h, labelled "estimate". It feeds a display context row only:
no targets, no path cost. OPTIONAL-OFF [REG AUC-01; ARCH §3.1].

### G. Reliability — results [E10-X1, E10-Q3]

| Source → reference (NQ RTH) | POC within 1 row | VA Jaccard median |
|---|---|---|
| 5-min uniform → 1-min, 20-tick rows | 75.9% | 0.969 |
| 60-min uniform → 1-min, 20-tick rows | 20.9% | 0.875 |
| 5-min uniform → 1-min, 4-tick rows | 31.4% | 0.969 |
| 1-min close-only → 1-min uniform, 4-tick rows | 14.3% | 0.741 |

As levels:
- Naked RTH POCs were touched at 0.179 vs a distance- and volatility-matched 0.185: excess −0.6 pp [−4.5, +3.1], FAIL.
- VAH OOS −2.7 pp [−6.1, +0.7], VAL +1.6 [−2.1, +5.5] vs matched baselines.
- LVNs show no speed effect. The v2 path multipliers (×1.10 thin, ×0.85 thick) were wrong-signed or null, and 63-86%
  of the "thin" class were clamp artefacts [LEDGER row 115; study amt_profile].
- TPO on 30-minute periods: POC error 45 ticks median, VA Jaccard 0.87 vs the volume reference [atlas 07 R3b-T1].

### H. Failure
Naked POCs as magnets; LVN "fast travel"; a POC line drawn without its error band; a VA from a coverage-poor intrabar
request.

### I. Validation
Done (E10 Q3, X1). TradingView's own profile resolution is undocumented [atlas 08 §8].

### J. APEX integration
M11 OPTIONAL-OFF display (VA zone, POC as a band). EXCLUDE naked POCs as a level family and LVN path costs [LEDGER
rows 114-115; ARCH §18]. Atlas 08 ranks the profile engine INCLUDE-CORE; ARCH governs (§15 item 4).

### K. Sources
Atlas 08 §3.12-§3.14, §3.23; E10 Q3, X1; atlas 07 R3b-T1; study amt_profile; REG AUC-01; LEDGER rows 114-115.

---

## 11. Volume at breakouts and sweeps; effort vs result; climaxes; pool size

### A. Concept
Practitioner readings [PH]:
- high volume on a breakout confirms it;
- "stopping volume" on a rejection reverses it;
- "effort without result" means absorption;
- a low-volume poke is a test that holds;
- volume at a swing measures the size of its liquidity pool.

### B. Foundation
- Volume spikes when price crosses a 52-week extreme (Huddart, Lang & Yetman 2009) [PR, study-verified].
- At minutes, negative drift bursts revert most when volume is high (Christensen, Oomen & Renò 2022) [PR,
  study-verified, search-verified].
- Pattern statistics claim heavy breakout volume helps, without a baseline (Bulkowski) [PH, study-verified].

### C. Mechanism
Volume at a level crossing is a *consequence* of triggered stops and new orders (KB03 §11). Whether it predicts what
follows is an empirical question.

### D. Mathematics [E10 A3]
- Events: trade-through of the prior-session high/low or the most recent confirmed p = 5 swing.
- HOLD (close beyond) or REJECT (close back inside).
- Outcome: a race over H = 24 bars between ±1·A_{t−1}. Continuation excess e = 1[U first] − g, with g the driftless
  geometry.
- **R10 correction:** on contracts with < 10 ticks of ATR, g must be computed on the tick grid (g′, barriers rounded
  outward). Otherwise base rates carry a tick-discreteness bias of up to −6 pp [E10 R10].

### E. Data
NQ 5m (Q1); 5 CME futures (C1 replications); 21 further CME instruments, 2026-01 → 04-15 (E5 hold-out).

### F. Implementation
None.

### G. Reliability — results

| Hypothesis | Result | Status |
|---|---|---|
| H1.1 breakout, high vs low RVOL (NQ OOS) | +1.7 pp [−3.7, +7.3] | FAIL [E10-Q1] |
| H1.3 breakout, high vs low VPCT | +4.2 pp [−0.6, +8.8] | FAIL [E10-Q1] |
| H1.4 rejection, high vs low VPCT | −6.3 pp [−11.2, −1.7]; Holm within Q1 0.033 (50,000 resamples), 0.077 with ISO-week blocks; Holm over 9 primaries 0.075 | passes only its within-family rule; 91% Asia hours [E10 R10, X2] |
| HF2 (H1.4 on 21 new instruments) | −1.4 pp [−6.0, +3.2] | FAIL [E10-F5] |
| HF1 low − high RVOL at rejections | +1.7 pp [−3.2, +6.6] | FAIL [E10-F5] |
| HF3 breakout volume on 21 new instruments | first pass +4.2 pp [−0.4, +8.6]; **R10: +3.4 pp [−1.5, +8.0]**, Holm 0.573 (tick-grid geometry, clean baseline); lean in FX +10.1 pp [+0.4, +19.3] on 6/7 FX contracts (post hoc) | FAIL [E10 R10; ARCH A-36] |
| E5 HOLD base rate on the 21 instruments | first pass −4.8 pp; **R10: −0.95 pp [−2.34, +0.38]** on the tick grid (artefact) | — [ARCH A-36] |

Other evidence:
- **Effort vs result at swept pools** (daily and EURUSD 1h): REJECT continuation edge −0.010 / +0.047 / +0.033 by
  volume ratio < 0.8 / 0.8-1.5 / > 1.5. Null [study: wyckoff_sd §2.6].
- **Climaxes** (CME 5m selling climax → 50% retrace). High-effort bars do not strengthen the reversal: +0.048 ± 0.026
  (vr ≥ 2.5, n 239) vs +0.197 ± 0.082 (vr < 1, n 22) [study: wyckoff_sd §2.7c].
- **True delta at sweeps** leans continuation, not reversal (KB03 §9).
- **Pool size from volume.**
  - Pivot-bar RVOL high − low tercile −1.5 pp; zone volume −0.5 pp.
  - Signs differ by market: daily equities +4.2 to +8.9 pp, BTC −0.7 to −3.6.
  - Source tier is the only robust size proxy [study: orderflow_micro §1.6, via atlas 08 §3.22].
- **External benchmark.** Fourteen intraday OHLCV signal families on MNQ 5m 2021-2025, including volume rules, show
  gross content 0.07-1.50 points vs a 2-point friction floor; none passes walk-forward (Mesfin 2026, arXiv 2605.11423)
  [PRE, paper-index via atlas 08].

**Reading.** Breakout volume has leaned positive in several samples but never passed a confirmatory test. Its
remaining hold-out lean (+3.4 pp, CI includes 0) is concentrated in FX after a post-hoc split. The time hold-out on
index futures after 2026-04-15 is the only open test. L2.

### H. Failure
Volume as a filter, vote or alert gate; "stopping volume" as a reversal signal; pool size by volume.

### I. Validation
VX-08-5 time hold-out (data after 2026-04-15), the only open test. VX-08-1 failed (HF1).

### J. APEX integration
**Not used** [LEDGER row 110 EXCLUDE; REG removals]. A `BRK_VOL` ledger cell is RESEARCH-ONLY. M06's post-sweep labels
are geometry only (KB03 §9).

### K. Sources
E10 A3, Q1, X2, F1, F5, R10; ARCH A-35, A-36; atlas 08 §3.15-§3.16, §3.22; study wyckoff_sd §2.6-§2.7; study
orderflow_micro §1.6; Huddart, Lang & Yetman (2009); Christensen, Oomen & Renò; Mesfin (2026).

---

## 12. Volume and volatility

### A. Concept
Volume and range move together: both measure activity. The question is whether volume adds information about *future*
range beyond what price already gives.

### B. Foundation
- Karpoff (1987) [PR, study-verified].
- Persistence of volume is mostly persistence of the number of trades (Gopikrishnan, Plerou, Gabaix & Stanley 2000,
  cond-mat/0008113) [PRE, paper-index].
- Amihud's illiquidity ratio ILLIQ = |r|/(P·V) relates return to dollar volume (Amihud 2002, *Journal of Financial
  Markets* 5(1)) [PR, search-verified].

### C. Mechanism
More participants means more trades and larger moves. Once the clock and recent range are known, volume's extra
information is small.

### D. Mathematics
- Deseasonalised association: Spearman ρ between log volume and log range after removing each 30-minute slot's mean
  [KB23 K4-T7].
- Incremental forecast test: OOS R² of next-H-bar range with a volume block (ln RVOL, 5-bar RVOL, cumulative RVOL)
  added to clock and ATR terms [E10 E3].
- ILLIQ_t = |ln(C_t/C_{t−1})|/(C_t·V_t·pointvalue), undefined on zero-volume bars.

### E. Data
31 liquid futures roots 5m (K4-T7); NQ 2022-25 5m and 1h (E10 E3).

### F. Implementation
None. M09 uses ATR-based measures only.

### G. Reliability — results
- **Same-bar association.** Deseasonalised log volume vs log range: ρ ≥ 0.5 on 28 of 31 roots, median 0.587 (equity
  index 0.74, metals 0.73, energy 0.67, rates 0.56, FX 0.51) [KB23 K4-T7]. corr(log RVOL, range/ATR) = 0.33 at NQ 5m
  events [E10-Q1].
- **Incremental forecast** [E10-F3]:
  - with the clock in the baseline, the volume block adds +0.0069 [+0.0032, +0.0102] (5m) and +0.0055
    [+0.0026, +0.0085] (1h) at H = 12, below the 0.02 bar: H9.1 FAIL;
  - at 1h it adds nothing beyond the last two true ranges: H9.2 FAIL, +0.0014 [−0.0001, +0.0029];
  - without the clock term it *appears* to add +0.028 / +0.095, so clock-free tests overstate volume;
  - one secondary cell remains (5m, H = 60: +0.0215 [+0.0104, +0.0313]), a Phase 6 confirmatory candidate only.

### H. Failure
Adding volume as a separate "volatility expansion" vote; testing volume without the clock.

### I. Validation
The 5m/H = 60 cell (Phase 6, confirmatory).

### J. APEX integration
**Not used** in M09: the gain is below the pre-registered bar, and the dominant part of volume's information is the
clock and the range already measured [REG RG-5]. ILLIQ: **not used** (it overlaps ATR and RVOL).

### K. Sources
E10 Q1, E3/F3; KB23 K4-T7; Karpoff (1987); Gopikrishnan et al. (2000); Amihud (2002); REG RG-5.

---

## 13. Volume by asset class: futures rolls and micros, FX tick volume, crypto venues, equities

### A. Concept
The same RVOL or VWAP means different things on different feeds (§2). This section collects the feed-specific failure
modes.

### B. Foundation
Exchange mechanics (KB02, KB23); feed documentation [DOC]; atlas 08 §3.17-§3.20.

### C. Mechanism
- **Futures.** Volume migrates between expiries in roll week, and a continuous chart switches contract.
- **Micros.** They trade the same exposure in a separate book.
- **FX.** Tick counts track activity, not quantity.
- **Crypto.** Each venue has its own participants and fees.
- **Equities.** Venue scope and auctions.

### D. Mathematics
- **Roll effect.** Median-baseline RVOL in the switch session plus 2, and in the 2 sessions before.
- **Tick-volume substitute rule** (pre-stated): Spearman(RVOL) ≥ 0.8 and κ(RVOL ≥ 1.5) ≥ 0.6.
- **Venue agreement.** Agreement of RVOL classes between two BTC sources at event bars.

### E. Data
Vendor ES/NQ/YM/RTY (16 switches, 2025-06 → 2026-03); CME 1-second bars for tick analogues; Binance vs Bitstamp BTC;
EURUSD broker tick volume 2017-18.

### F. Implementation
- No roll detector in v1 (A-34).
- Units labelled on crypto.
- FX gets PROXY trust (wFeed 0.4).

### G. Reliability — results
- **Rolls** [atlas 08 §3.20, E10-F4c]:

  | Switches | PRE median RVOL | POST median RVOL |
  |---|---|---|
  | All 16, pooled | 0.986 | 0.698 (other bars 1.02) |
  | Dec/Mar, 8 normal | 1.051 | 0.800 |
  | Jun/Sep 2025, early switches | — | ≈ 0.005 (series sat on an illiquid contract) |

  The 8 normal switches sit on the ≤ 0.8 boundary, so excluding post-roll sessions is not robust. Pine has no
  historical roll marker [ARCH A-34].
- **Micros.**
  - The micro/parent 1-minute volume ratio is 0.23 (NQ vs MNQ) to 0.85 (ES vs MES) in the loader's cross-check.
  - Metal micros carry 35-70% of the parent's notional flow in the window studied.
  - A micro chart is a different book, not a scaled copy [KB23 §10 K4-T12].
- **FX tick volume** [E10-Q5a, Q5c]:
  - at 5m, tick count fails the substitute rule on 6 of 6 symbols;
  - at 1h it passes on 3 of 6 (6B at the threshold: κ 0.602);
  - the clock profile transfers well (EURUSD broker tick volume vs 6E real volume by UTC hour, Pearson 0.945, same peak
    and trough).
- **Crypto venues** [E10-Q5b]:
  - Binance vs Bitstamp BTC: corr(log V) 0.593, Spearman(RVOL) 0.666, κ(RVOL ≥ 1.5) 0.472;
  - the RVOL class differs at 38.5% of E10 event bars (high↔low 4.4%).
- **Equities.** TradingView's venue scope and extended-hours treatment were not verified. Closing-auction share
  figures are [unverified] [atlas 08 §3.19].

### H. Failure
- RVOL classes on FX below 1h.
- A multi-session VWAP across a roll.
- One crypto venue labelled "BTC volume".
- Micro and parent volumes compared as if equal.

### I. Validation
- VX-08-6 (broker tick volume vs 6E);
- VX-08-11 (roll window);
- K4-X07 (ES vs MES z-scores within 0.2 on ≥ 90% of bars).

None run.

### J. APEX integration
- M10 trust classes and labels (CORE).
- FX RVOL at ≥ 1h only (OPTIONAL).
- Roll handling: GAP only in v1. Atlas 08 recommends post-switch exclusion INCLUDE-CORE; ARCH governs (§15 item 5).

### K. Sources
Atlas 08 §3.17-§3.20; E10 Q5a-c, F4c; KB23 §10 (K4-T7, K4-T12); KB02 §6; ARCH A-34.

---

## 14. Open interest (spec §12.1)

### A. Concept
Open interest is the number of contracts open at the end of a period: a stock, not a flow. ΔOI is the net number of
positions opened.

### B. Foundation
Exchange definitions (E). The quadrant folklore is a practitioner reading [PH]:

| Price | OI | Folklore |
|---|---|---|
| up | up | new longs, strong |
| up | down | short covering |
| down | up | new shorts |
| down | down | long liquidation |

### C. Mechanism
- Every contract has one long and one short. ΔOI > 0 means equally many new longs and new shorts; ΔOI < 0 means
  equally many closed longs and closed shorts.
- Price direction says who was more *aggressive*, which OI does not record.
- So the four quadrants are not identifiable from price and OI; the same path can come from different participant
  mixes [atlas 08 §3.21; study: x1_positioning §1.7].

### D. Mathematics
- ΔOI_t = (opening trades on both sides) − (closing trades on both sides).
- Volume ≥ |ΔOI| always.
- Volume carries no information about the sign of ΔOI. That is why volume is never a substitute for OI (spec §12.1).

### E. Data
- CME: daily `_OI` symbols via `request.security(… + "_OI", "1D", close[2], lookahead_on)`. OI is end-of-day and
  published the next morning, so `close[2]` is the publication-safe read.
- Crypto perpetuals: intraday `_OI` per venue [atlas 08 §3.21].

### F. Implementation
None in the volume engine.

### G. Reliability — results
BTC OI at sweeps (n 217) [study: x1_positioning X1P-T4]:
- "flush" bars close back inside 0.54 ± 0.08 vs 0.62 ± 0.04 for flat OI;
- breakout-first 0.58 ± 0.08 after a build vs 0.44 ± 0.04 flat.

"Flush = spent pool = reversal" is not supported; the test is underpowered. L2.

### H. Failure
Reading quadrants as direction; inferring OI from volume; intraday CME OI (not available).

### I. Validation
In the positioning track only.

### J. APEX integration
**Not used** in v1: the volume engine never derives or labels OI. RESEARCH-ONLY in the intermarket and positioning
track (M14 scope).

### K. Sources
Atlas 08 §3.21; study x1_positioning §1.7-§1.8, X1P-T4; spec §12.1.

---

## 15. Definition conflicts

The architecture governs the engine. Each row states both readings and the governing one.

| # | Topic | Other reading | Engine reading (governs) | Note |
|---|---|---|---|---|
| 1 | RVOL slot | atlas 08 §3.2 / E10: per-bar elapsed-time slot, V_t vs median of the same bar position over 20 sessions (5m: 5,520 floats) | ARCH R-33: 30-minute home-zone slots storing each session's mean volume per bar (48 × 20) | **V1:** THIN 2.80% vs 1.74%; the two flags disagree on 1.4% of bars (2,512 THIN only under 30-minute slots, 324 only under per-bar slots), mostly on the last bars of the 16:00 slot (65% THIN at 16:25 vs 0.2% at 16h under per-bar slots). Report to the architecture owner; not changed here |
| 2 | THIN role | atlas 08 §3.5 and LEDGER row 109: CORE input to costs, M09 hysteresis and alert suppression | REG VLM-03 / RI-5: readout only; the cost multiplier uses the 16:00-18:00 ET clock window (CME only) | V1 shows the window is relatively normal by RVOL (median 0.844), so the two answer different questions |
| 3 | H1.4 significance | atlas 08 §3.16 and LEDGER row 108: "Holm 0.045" over 9 | E10 R10 / ARCH A-35: Holm over 9 = 0.075 (not significant); within Q1 0.033 (0.077 with ISO-week blocks) | the decision (CONTEXT-ONLY, failed hold-out) is unchanged |
| 4 | Breakout-volume hold-out | atlas 08 §3.15 and LEDGER row 110: HF3 +4.2 pp [−0.4, +8.6]; HOLD base rate −4.8 pp | ARCH A-36 / E10 R10: +3.4 pp [−1.5, +8.0] (tick-grid g′, clean baseline); base rate −0.95 pp (artefact) | EXCLUDE unchanged |
| 5 | Profile engine | atlas 08 rank 5: INCLUDE-CORE (M10 compute → M11) | M11 AUC-01 OPTIONAL-OFF, display only | — |
| 6 | Roll handling | atlas 08 §3.20: post-switch exclusion INCLUDE-CORE (ASSET-4 detector, COLLAPSE backstop) | ARCH A-34: no roll or COLLAPSE detector in v1; post-roll median 0.80 sits on the boundary | roll weeks enter the RVOL baseline in v1 |
| 7 | Trust weight for CFDs | atlas 08 / E10 G1 sketch: `syminfo.type == "cfd"` → 0.4 | ARCH A-33: no "cfd" type exists; tick volume caught by `volumetype`; other types 0.6 | user check RI-4 |
| 8 | VWAP and AVWAP | atlas 08: session VWAP INCLUDE-OPTIONAL, d_t optional display | ARCH/REG: OPTIONAL-OFF display; all VWAP features removed | consistent in effect |

---

## 16. Conclusions for APEX

| Item | Decision | Module |
|---|---|---|
| wV trust weight; empty/constant/`na` rules | INCLUDE-CORE | M10 |
| Slot table; RVOL readout (wV > 0) | INCLUDE-CORE (readout) | M10, M12 |
| THIN readout | INCLUDE-OPTIONAL (readout; definition question open) | M10 |
| Unit and venue labels; micro/roll awareness | INCLUDE-CORE (labels) | M10, M25 |
| Session VWAP, σ_u bands, AVWAP display | INCLUDE-OPTIONAL (off) | M25 |
| Session profile estimate (VA band, POC band) | INCLUDE-OPTIONAL (off) | M11 |
| BRK_VOL ledger cell; 5m/H60 volatility cell; COLLAPSE; OI | RESEARCH-ONLY | — |
| Volume filters/votes; VWAP features; bands as targets; naked POC; LVN path cost; stopping volume; oscillators; pool size; trade intensity | EXCLUDE | — |

---

## 17. Open questions

1. **Which slot should define RVOL on sub-30-minute charts?** V1 shows the 30-minute mean per bar creates a within-slot
   gradient (median RVOL 1.12 on the first 5m bar of a slot, 0.88 on the last) and a THIN cluster before the 17:00
   halt. A per-bar slot costs 5,520 floats on 5m (27,600 on 1m) instead of 960. Does the THIN readout need the per-bar
   version?
2. **Breakout volume, time hold-out** (VX-08-5) on index futures after 2026-04-15.
3. **`ta.vwap` band parity** with either σ formula; whether `array.median` ignores `na` (atlas 08 sketch note).
4. **ES band coverage** (VX-08-4b was NQ only).
5. **TradingView stock volume scope** (consolidated or not; extended hours).
6. **Roll detection** in Pine for historical bars, and TradingView's own roll timing.
7. **Holiday sessions** in the slot baseline without a calendar input.
8. **Same-venue BTC volume comparisons**: two venues disagree on 38.5% of RVOL classes; the multi-venue composite is
   untested.

---

## 18. Sources

**Peer-reviewed [PR]**
- Karpoff, J. (1987). The relation between price changes and trading volume: a survey. *Journal of Financial and
  Quantitative Analysis* 22(1). [study-verified, abstract, via atlas 08]
- Amihud, Y. (2002). Illiquidity and stock returns: cross-section and time-series effects. *Journal of Financial Markets*
  5(1). [search-verified]
- Huddart, S., Lang, M. & Yetman, M. (2009). Volume and price patterns around a stock's 52-week highs and lows: theory
  and evidence. *Management Science* 55(1), 16-31. [study-verified via study academic_sr S13; bibliographic details
  search-verified 2026-12-11 by the verifier]
- Christensen, K., Oomen, R. & Renò, R. (2022). The drift burst hypothesis. *Journal of Econometrics* 227(2), 461-497.
  [study-verified via study wyckoff_sd W8; bibliographic details and the volume finding (reversals stronger after
  negative bursts with heavy volume) search-verified 2026-12-11 by the verifier, abstract-level]

**Preprints [PRE] (status as recorded by atlas 08)**
- Graczyk, M. & Queirós, S. (2018), arXiv 1810.12099; Hansen, P. R., Kim, C. & Kimbrough, W. (2021), arXiv 2109.12142;
  Batten, J. et al. (2017), PMC5407636; Gopikrishnan, P., Plerou, V., Gabaix, X. & Stanley, H. E. (2000),
  cond-mat/0008113; Zheng, Z., Qiao, Z., Tenenbaum, J., Stanley, H. E. & Li, B. (2014), arXiv 1403.5193; Cucuringu, M.,
  Li, Z. & Zhang, Y. (2025), arXiv 2505.08180; Mesfin (2026), arXiv 2605.11423. [paper-index]

**Official documentation [DOC]**
- TradingView Pine Script v6 reference: `syminfo.type`, `syminfo.volumetype`, `ta.vwap`, `request.security_lower_tf`,
  `request.footprint`, collection limits (100,000 elements per collection; 50,000 map pairs). [as cited by atlas 08]
- CME E-mini S&P settlement procedure (30-second VWAP ending 15:00 CT). [study-verified: classic_levels P16]

**Practitioner hypotheses [PH]** (tested or excluded here, never stated as fact)
- Volume confirms breakouts; stopping volume; effort vs result; low-volume test; volume oscillators as confirmation;
  VWAP and POC as magnets; LVN fast travel; OI quadrants. Pattern statistics on breakout volume (Bulkowski)
  [study-verified, practitioner].

**Unverified (named, not opened)**
- The claim that about half of institutional flow is VWAP-benchmarked; closing-auction volume share 9-12% [atlas 08].

**Project sources**
- Atlas: `08_volume_vwap.md` (§3.1-§3.23, §7-§8, R10), `07` R3b-T1, `09`.
- Experiments: E10 (`E10_volume_vwap.md`: A1-A4, Q1-Q5, X1-X3, E3/F3, F4a-d, F5, F6, G1, R10), E12 B1, E16 T.1.
- Studies: classic_levels (T1, T4, T7, P16), wyckoff_sd (§2.6-§2.7), orderflow_micro §1.6, amt_profile, asset_specific
  (A1, §1.1-§1.12), x1_positioning (§1.7-§1.8, X1P-T4).
- KB: 02_EXCHANGE_MECHANICS §5-§6 (K6-EM-T2), 23_FUTURES §10 (K4-T7, K4-T12), 03_MARKET_MICROSTRUCTURE, 22_EXECUTION.
- Engine: ARCH §3.1, §18, A-33…A-37, R-28, R-33, R-34; MATH F-22, F-24; REG VLM-01…04, AUC-01, SES-01, SES-03, RI-4,
  RI-5, RG-5; DL P9, N8; LEDGER rows 108-117.
- Check: V1 (`checks/v1_thin_vs_clock.py`, `checks/v1_thin_vs_clock.out.txt`).
