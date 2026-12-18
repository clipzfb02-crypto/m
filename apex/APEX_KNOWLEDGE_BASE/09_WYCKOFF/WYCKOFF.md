# 09 · Wyckoff: trading ranges, climaxes, springs and upthrusts, effort versus result, cause and effect

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 09. Role: knowledge-base writer, the Wyckoff method (and the Seiden supply/demand school
that atlas 06 treats with it): range detection, climax events, springs and upthrusts, signs of strength and weakness,
volume readings, point-and-figure counts, accumulation/distribution claims. Key: `KB09_wyckoff`.

**Governing spec:** `dev-notes/brief/APEX_ULTIMATE_SPEC.md` §6 (Wyckoff and AMT list: accumulation, distribution,
reaccumulation, redistribution, spring, upthrust, SOS, SOW, test, shakeout …; "Do not claim to identify genuine
institutional accumulation or distribution with certainty from candlestick shapes"), as extended by
`APEX_INFINITY_SPEC.md` §1.3 (evidence levels: "accumulation" and "composite operator" are Level 5). Control document:
`00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`. The spec's Agent 4 ("ICT, SMC, Wyckoff and auction specialist")
owns the methodology comparison deliverable; this document is the folder-09 knowledge base it can cite.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§10 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n]**, `apex/APEX_DOL_SPECIFICATION.md` **[DOL §n]**,
`apex/APEX_MATHEMATICS.md` **[MATH F-n]**, `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n]** (ARCH §20
supersedes the ledger where they differ).

**Companion documents (cross-referenced, not repeated):**
- `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` **[KB07]**: a spring/upthrust is a sweep of a range-edge pool; the sweep
  subtypes, reach and reaction results live there (§6).
- `08_ICT_AND_SMC/ICT_AND_SMC.md` **[KB08]**: order blocks and supply/demand zones are one object (§4); AMD/Power of
  3 is the ICT restatement of accumulation → markup (§8).
- `03_MARKET_MICROSTRUCTURE/MARKET_MICROSTRUCTURE.md` **[KB03]**: liquidity provision, inventory and the post-sweep
  burst (the mechanism a climax reversal would rest on).
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: equivalence testing (TOST), overlap-aware intervals.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| the method, the three laws, the composite operator | §2 |
| trading ranges, creek/ice, phases A-E | §3 |
| selling/buying climax, automatic rally/reaction, secondary test, PS/PSY | §4 |
| spring, shakeout, upthrust, UTAD, test | §5 |
| SOS, SOW, JAC, LPS/LPSY, BUEC | §6 |
| effort versus result, VSA, Weis waves | §7 |
| cause and effect (P&F count), measured move, partial rise/decline | §8 |
| accumulation, distribution, reaccumulation, redistribution; supply/demand zones; coil and inducement density | §9 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 06 …]**, **[atlas 00 §x]**, **[atlas 04 …]** | `apex/MARKET_KNOWLEDGE_BASE/` documents (frozen; cited, never edited). Atlas 06 is the feature-level reference (definitions, detectors, Pine form, WYK-X0…X7). Its numbers come from the study `wyckoff_sd`, which is cited here through atlas 06. |
| **[E6 …]**, **[E7 …]**, **[E10 …]**, **[E16 …]** | Experiment reports in `apex/research/experiments/`, including their R10 red-team sections. |
| **[study: x §n]** | `dev-notes/study/x.final.md`, or a lens cited through the atlas when it is not in `dev-notes/study/`. |
| **[W1-chk]** | This document's own check: `checks/w1_tost_power.py`, output `checks/w1_tost_power.out.txt` (§5 D). |
| **L1-L5** | Evidence level, spec §1.3. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[search-verified]** | Bibliographic details confirmed by a web search on 2026-12-11 for this document; content not re-read. |
| **[study-verified]**, **[unverified]** | Verification status as recorded by the citing project document. Not re-opened here. |
| **[publisher-verified 2026-12-17]**, **[source-opened 2026-12-17]** | Added by the CR-6 citation pass: the journal's own page (publisher-verified) or the arXiv record (source-opened) was opened and the record read from it. |

**What this document does not repeat.** Atlas 06 (about 750 lines) holds every Wyckoff object's definition,
detector parameters, Pine availability, recommendation (WYK-1…WYK-4) and pre-registered experiment (WYK-X0…X7).
Atlas 06 cites E7, E10 and E16 for definitions only ("results not quoted") and does not cite E6. This document
adds: (i) one A-K treatment per spec topic; (ii) what those four experiments found for the Wyckoff objects; (iii) a
power check showing what the published spring/UTAD samples can and cannot exclude; (iv) the conflicts with the
engine, which has since dropped the density pillar and kept no Wyckoff layer; (v) what is still unknown.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Do springs and upthrusts predict a move to the opposite range edge? | No detectable excess over race geometry: spring +0.7 ± 3.2 pp (n 209), +1.8 ± 2.7 (n 301), BTC +2.2 ± 4.0 (n 137); UTAD −2.4, −4.9, BTC +7.9 pp. The practitioner "spring win rate" (20-40 pp above geometry) is excluded. | [atlas 06 "Spring", "UT/UTAD"]; [E6 B.2: 0/42 sweep-subtype tests] |
| 2 | Is that "no edge" or "no evidence"? | No evidence of a small edge either way. Each cell's 90% interval is ±4.4 to ±7.2 pp wide; to show equivalence within ±3 pp at a true zero needs n > 661 decided events (771 with the null's variance), and 80% power needs ≈ 2,100-2,400. No published cell is a third of that. | **[W1-chk]** |
| 3 | Is a climax (SC/BC) followed by a reversal? | Only in one narrow cell: CME 5m selling climaxes, +6.6 ± 2.5 pp (n 359), almost all overnight (+9.2 ± 3.1, n 231), one 3-month in-sample block. Not on 1H or BTC (−2.6 to −6.5 pp). A mechanised exhaustion setup with a volume-climax bar regressed from +0.156 R (dev, 15m) to −0.051 R (test). | [atlas 06 "Climax"]; [E16 B.1] |
| 4 | Does volume (effort vs result, stopping volume, low-volume tests) add anything? | No. E10 H1.1-H1.3 fail; the one pass (H1.4: a *low*-volume poke-and-close-back is re-taken, the opposite of "a low-volume test holds") is clock-confounded and failed the 21-instrument hold-out (−1.4 pp [−6.0, +3.2]). Low-volume climaxes reverse *more* than high-volume ones in the study. | [E10 B, F5, G3]; [atlas 06 "Effort versus result"] |
| 5 | Are range edges reached more than random levels? | No: +0.1 ± 1.9 pp (high), −1.2 ± 2.0 (low), n 479. Ranges break with the prior trend 63.1% vs a geometric null of 67.8% (geometry, not continuation). | [atlas 06 "Trading range"]; [E7 Q4, S15] |
| 6 | Do SOS/SOW, measured moves, P&F counts or partial rises/declines forecast? | No. SOS −6.7, −11.1, +2.9 pp; SOW +10.1, +3.7, +2.3 (all ≤ 2 SE, signs mixed); measured move first 0.571 vs geometry 0.565; Bulkowski's 57-91% partial rise/decline rates are mostly geometry (0.71-0.81). | [atlas 06 §3] |
| 7 | What about the retest (LPS/BUEC)? | A retest of a freshly broken level on 1H did *worse* than a random entry with the same geometry (−0.132 R dev, −0.116 R test), carried by BTC. Throwbacks are reached at the random-level rate (0.870 vs 0.872). | [E16 B.1 TC_RETEST, R10]; [atlas 06 "LPS/BUEC"] |
| 8 | Can candles identify accumulation or distribution? | No. There is nothing to detect beyond the events above; the only quantitative tests (a proprietary US-stock engine, the ICT AMD restatement) show at most a multi-week drift or no information beyond the trend regime. "Composite operator" and "accumulation" are L5. | [atlas 06 "Accumulation", "Composite operator"]; [KB08 §8] |

**What APEX should do.**
- **INCLUDE-CORE:** nothing Wyckoff-specific. The objects it needs exist elsewhere: the range box (E7 S15 NR7 box, M03 →
  M04 type T6, weight 0), range-edge pools, sweep events (M06), break events (M03).
- **OPTIONAL-OFF:** the display names "Range H / Range L" for range-edge pools [LEDGER row 120; DOL §12 names].
- **RESEARCH-ONLY:** the price-only climax reversal on ≤ 5m (WYK-X2/X3), equivalence tests for springs/UTADs with
  n ≥ 2,400 (WYK-X1), volume terciles (WYK-X4).
- **EXCLUDE:** phases A-E, PS/PSY, spring/UTAD/SOS/SOW weights or votes, the "rejected raid = reversal" rule, volume
  strength terms, P&F and measured-move bonuses, partial rise/decline, S/D strength bonuses, coil and inducement
  density, the composite operator and every accumulation/distribution claim (L5) [LEDGER rows 86-87, 110, 120].

---

## 1. Scope, notation and conventions

**Modules touched** (ARCH §3.1): M03 (range box and break events; the one range object), M04 (range-edge candidates,
T6), M06 (sweep events that Wyckoff would call springs/upthrusts), M10 (relative volume as a displayed L2 value), M11
Auction Engine (OPTIONAL-OFF; ARCH gives it a session profile only, no targets — the Wyckoff layer atlas 06 proposed
for it is not built), M17 (range edges ranked like any level), M19 (setup-family tags: "range", "reversal"), M21 (no
Wyckoff feature lift; ARCH §10.6), M25/M26 (names; L5 lint).

**Notation** (atlas 06 §0; DOL §2):

| Symbol | Meaning |
|---|---|
| A, A^f | ATR14; A^f = max(A, ATR200) (atlas floor for widths) |
| X, Y | range bottom (support, "ice" in distribution) and top (resistance, "creek" in accumulation) |
| vr | relative volume, V / same-slot median of 20 sessions (atlas 06) |
| clv | close location value, (C − L)/(H − L) |
| excess | outcome (0/1) minus its geometric probability; e.g. spring: P(top Y before the spring low) vs p0 = (C_s − stop)/(Y − stop) |
| TOST | two one-sided tests for equivalence within ±δ (δ = 3 pp in WYK-X1) |

**Evidence levels for this domain.** L1: bars and volume. L2: range width in ATR, vr, clv, penetration depth. L3: "low
below X and close back above X within 3 bars" (spring), "close beyond Y + 0.5·A" (SOS). L4: "this range is
accumulation", "the spring will work", phase labels. L5: "the composite operator is absorbing supply", "smart money
accumulated", "shakeout to scare weak hands". Spec ULTIMATE §6 forbids presenting L4/L5 readings as certainty.

**How evidence is judged.** Every Wyckoff event is a race between two prices. The null is race geometry (atlas 00
N2; within H, MATH F-34) plus a time-of-day-stratified bar-permutation null for intraday cells (N10). "Both sides are
reached more after a spring" is volatility expansion, not direction; only the race measures direction [atlas 06
"Spring"].

---

## 2. The method: three laws, schematics and the composite operator

### A. Concept
Wyckoff's method (early 20th century, codified by later schools) reads price and volume through three "laws": supply
and demand (price moves when one dominates), cause and effect (a trading range builds a "cause" whose size sets the
later "effect"), and effort versus result (volume should match price progress; divergence warns of a turn). Ranges are
read as accumulation or distribution by a "composite operator", the method's personification of informed money.

### B. Foundation
[EDU] teaching texts and course material (e.g. Pruden 2007, chapters on the Wyckoff method) [search-verified]; [PH]
practitioner schools (Wyckoff Analytics method pages, StockCharts ChartSchool, Villahermosa, Fraser/Evans spring
types) as read by the study [atlas 06 §9]. No peer-reviewed test of the method as a whole was found; tests exist for
pieces (range breaks, volume-return relations, extreme-move reversals; §4, §6, §7).

### C. Mechanism
The defensible core is the market-microstructure reading of a range: a market that stops trending is one where
liquidity providers absorb order imbalance; large one-sided moves need price concessions to attract them, and those
concessions partly reverse (Grossman & Miller 1988) [PR, search-verified]; short-term reversal is a return to
liquidity provision that rises when liquidity is scarce (Nagel 2012) [PR, study-verified]. The composite operator is
a heuristic for reading the aggregate, not an actor [atlas 06 "Composite operator"].

### D. Mathematics
None for the method as a whole. Each event becomes testable only after a frozen detector (atlas 06 freezes the
study's) and a race outcome.

### E. Data
OHLC; volume (real for futures and stocks, venue volume for crypto, tick volume for spot FX — not comparable). A range
needs an anchor (a climax) or a rule (NR7 box).

### F. Implementation
No Wyckoff module. The objects are re-expressed as the engine's own: range box (M03/M04), sweeps (M06), breaks (M03),
volume level (M10). Wyckoff names are labels at most.

### G. Reliability — results
See §3-§9. In one line: every event tested is at race geometry within its error band, except one in-sample 5m climax
cell.

### H. Failure
Semantic repainting (a range relabelled "distribution" after the fact; Phase C revised to a breakdown); reading intent
into aggregate flow; tuning detector parameters (reclaim deadlines 3-8 bars, volume gates 0.7-2.5× across published
detectors) on outcomes [atlas 06 §6].

### I. Validation
WYK-X0 (detector mechanics, Pine = Python) before any outcome test [atlas 06 §8].

### J. APEX integration
Not used as a method, because no event carries information beyond geometry. M26 lints "composite operator",
"accumulation", "distribution", "absorption" as intent [LEDGER row 223].

### K. Sources
Pruden 2007 [EDU, search-verified]; Grossman & Miller 1988 [PR, search-verified]; Nagel 2012 [PR, study-verified];
[atlas 06 §1, "Composite operator", §6, §9]; [LEDGER rows 120, 223].

---

## 3. Trading ranges: detection, edges and phases

### A. Concept
A trading range (TR) is where the prior trend has stopped. In accumulation it is bounded by the selling-climax low
(and secondary-test lows) and the automatic-rally high (the "creek"); distribution mirrors it (support = "ice").
Phases A (stopping), B (building cause), C (test: spring or UTAD), D (SOS/LPS), E (trend) narrate its life.

### B. Foundation
[PH] for the schematics. Range-break rules were significant on the DJIA 1897-1986 but had no out-of-sample advantage
1987-96 (Brock, Lakonishok & LeBaron 1992; Sullivan, Timmermann & White 1999) [PR, study-verified]. Conditional return
distributions after rectangle tops/bottoms differ from unconditional ones (Lo, Mamaysky & Wang 2000) [PR,
study-verified].

### C. Mechanism
A range is a volatility-compression episode with two salient extremes; its edges are swing pools. Whether price leaves
up or down is a race from the current position.

### D. Mathematics
- Atlas 06 climax-anchored box: SC = new 20-bar low with bar range ≥ 2·A_{t−1} and a close below SMA50 (vr ≥ 2.5
  optional); AR = rebound ≥ 2·A within 10 bars, confirmed on a close 1·A back; width 2-8·A^f; confirmed 15 bars after
  AR; failure on 3 closes > 1.5·A outside, after 300 bars or a 5·A^f run; cooldown 15 bars [atlas 06 "Trading range"].
- Engine box (governs): E7 S15 — starts on an NR7 bar, box = [min L, max H] of the last 10 bars, extends while within
  7 bars of the latest NR7, then freezes; edges are T6 candidates [DOL §3.1 T6].
- Phases: not computable without hindsight.

### E. Data
OHLC; volume only for the optional SC gate.

### F. Implementation
One range object, owned by structure (M03), edges into M04 as T6 (weight 0), display name "Range H/L"; no climax
anchor, no phases [DOL §3.1 T6; LEDGER rows 33, 120].

### G. Reliability — results
- Range edges at birth are reached at random-level rates: high +0.001 ± 0.019, low −0.012 ± 0.020 (n 479, H 30)
  [atlas 06 "Trading range"].
- More touches do not make an edge a bigger magnet: reach excess +0.000 / −0.031 / −0.084 for 2 / 3 / ≥ 4 touches
  (neither "tests weaken the level" nor "tests confirm it" as a reach effect) [atlas 06 §1, from wyckoff_sd §2.3].
- NR7 box breaks follow the 20-bar trend 63.1% vs a geometric null of 67.8% (4.7 pp *less*: geometry, not
  continuation); follow-through n.s.; post-break expansion is an ATR-unit artefact (+0.20 vs null +0.16) [E7 Q4;
  LEDGER row 33]. This answers atlas 06 WYK-X6 ("ranges in a trend break with the trend") in the negative.
- Bulkowski rectangles: up-breakout 59% (bottoms) / 63% (tops), no random baseline [study-verified via atlas 06].
- Phases: "full phase detection … requires subjective judgment that is difficult to codify reliably" (MQL5 article
  22628) [PH, via atlas 06]; the study rejected phase labelling.
- **Still unknown:** how the climax-anchored box and the NR7 box would coexist on one price region (atlas 06 R10
  residual 4); moot while the engine builds only the NR7 box.

### H. Failure
Two range objects grading the same sweep twice; rolling boxes that move with price (they re-define the edge after the
fact); phase labels that repaint semantically.

### I. Validation
WYK-X0 (rates: ≥ 1 confirmed range per 2,000 bars and ≤ 1 per 50) if a climax box is ever built.

### J. APEX integration
**M03** (NR7 box), **M04** (T6 edges, weight 0), **M25** ("Range H/L" names OPTIONAL-OFF). Phases A-E: not used,
because they are not computable at the bar they describe.

### K. Sources
[atlas 06 "Trading range", "Phases A-E", §6, R10]; [E7 Q4, S15]; [DOL §3.1 T6]; [LEDGER rows 33, 120]; Brock et al.
1992, Sullivan et al. 1999, Lo et al. 2000 [PR, study-verified].

---

## 4. Climaxes: selling/buying climax, automatic rally, secondary test, preliminary support

### A. Concept
A selling climax (SC) is the panic bar of a decline: wide range, heavy volume, close off the low, where supply is said
to be "absorbed". The automatic rally (AR) follows and defines the range top; the secondary test (ST) revisits the SC
area on lower volume. Buying climax (BC) and automatic reaction mirror them. Preliminary support (PS) is the first
buying before the SC.

### B. Foundation
[PH] for the narrative. Academic analogues: returns on high-volume days reverse more (Campbell, Grossman & Wang 1993)
and hedging-driven volume reverses while informed volume continues (Llorente, Michaely, Saar & Wang 2002) [PR,
study-verified at abstract level]; intraday "drift bursts" are followed by partial reversal (Christensen, Oomen & Renò)
[PR/PRE, study-verified]; liquid stocks partly reverse after extreme intraday moves (Zawadowski, Andor & Kertész 2006)
[PR, study-verified]; reversion dominates at minutes, trend at longer scales (Safari & Schmidhuber 2025, *Physica A*
675) [PR, journal record publisher-verified 2026-12-17; finding study-verified from the arXiv version].

### C. Mechanism
A climax is a liquidity shock: one-sided flow exhausts available liquidity, the price concession attracts providers,
and part of it reverses (Grossman-Miller). That predicts the effect where liquidity is thinnest (overnight, small TF)
and weakest where it is deep (1H, RTH) — which is where the data put it.

### D. Mathematics
- Price-only SC at t: L_t < min L over 20 bars, H_t − L_t ≥ 2·A_{t−1}, clv_t ≥ 0.5 (closes off the low) [atlas 06
  "Climax"].
- Outcome: AR50 race — the 50% retracement of the climax bar traded through (strict) before L_t is retaken, within
  K = 30 bars; excess vs geometry and vs a time-of-day-stratified bar-permutation null.

### E. Data
OHLC; volume only for stratification (vr).

### F. Implementation
None in the engine. Atlas 06 WYK-3 (climax bits CLXREV/CLXEXT in M21) is RESEARCH-ONLY and, under ARCH §10.6, has no
path into M21 even if it passed (§10 row 4).

### G. Reliability — results
- CME 5m (6 instruments): SC +6.6 ± 2.5 pp (n 359; positive on all six), ToD-stratified null +6.8; BC +4.1 ± 3.2
  (n 221) [atlas 06 "Climax"].
- By clock: overnight +9.2 ± 3.1 (n 231); 08:30-09:30 +15.4 ± 9.2 (n 26); 09:30-10:00 −2.6 ± 6.8; 10:00-16:00 −1.8 ±
  6.4. The effect is an overnight effect.
- CME 1H: SC −2.6 ± 3.2 (n 219), BC +3.4 ± 4.1; BTC 1H: SC −3.5 ± 2.2 (n 443), BC −6.5 ± 2.8 (n 287).
- Volume split (CME 5m SC): vr ≥ 2.5 +4.8 ± 2.6; 1-2.5 +7.4 ± 4.2; < 1 +19.7 ± 8.2 (n 22). The "climactic volume"
  requirement points the wrong way.
- AR race: +3.4 ± 1.6 (n 831), 5m +5.4 ± 2.0 (n 555), 1H −0.5 ± 2.8, BTC −1.0 ± 1.7 — the same process as the climax
  partial reversal; count it once [atlas 06 "AR"].
- ST: the classic "ST holds" is contradicted on CME 5m; the stops under the SC are mildly a draw on 5m, not on 1H or
  BTC [atlas 06 "ST"].
- **E16 RV_EXHAUST** (stretched ≥ 2.5·A below EMA20 plus a climax bar with TR ≥ 2·A and V ≥ 2·SMA20(V) in the last 3
  bars, entry on a close above the prior high, target EMA20): development 15m gross edge +0.156 R [+0.007, +0.302]
  vs matched random entries (R10 with 50 draws: +0.147 [−0.005, +0.301]); test −0.051 R [−0.311, +0.212]; DROP on
  every timeframe [E16 B.1, R10]. This is the volume-gated, mechanised form of the climax claim, and it regressed.
- Caveats: the CME 5m set is one 3-month block (2026-01 → 04), in-sample, with a post-hoc session split; SEs √(0.22/n)
  omit the null's variance (+8%) and within-range overlap [atlas 06 R10 residuals 1-2].
- **Still unknown:** whether the overnight 5m climax reversal survives NQ 5m 2022-25 (WYK-X2), and FX in the Asian
  session (atlas 06 §8 Q1).

### H. Failure
Requiring climactic volume (it selects the weaker cases); RTH and 1H+ charts; trading it (E16); reading "absorption"
into the bar (L5).

### I. Validation
WYK-X2 (≥ +3 pp, CI > 0 overall and off-session on held-out NQ 5m; ≤ +1 pp on 1H), WYK-X3 (climax extreme vs AR
extreme). The NQ 1m 2022-25 hold-out is shared with AMT-X1/X5/X9 and other WYK tests; each run spends it once
(atlas 06 R10 residual 3).

### J. APEX integration
Not used, because the only positive cell is in-sample, session-specific and failed as a mechanised setup. If WYK-X2
passes, the result belongs to the volatility/clock path (M09) as a descriptive note, not to M21 (ARCH §10.6).

### K. Sources
[atlas 06 "Climax", "AR", "ST", "PS/PSY", R10]; [E16 B.1, R10]; Campbell, Grossman & Wang 1993; Llorente et al. 2002;
Zawadowski et al. 2006; Nagel 2012 [PR, study-verified]; Christensen, Oomen & Renò (drift burst) [study-verified];
Safari & Schmidhuber 2025 [PR, publisher-verified 2026-12-17]; Grossman & Miller 1988 [PR, search-verified].

---

## 5. Springs, shakeouts, upthrusts, UTADs and tests

### A. Concept
A spring is a move below range support that quickly reverses back into the range (a "bear trap"); a shakeout is a
deep, fast spring; an upthrust (UT) is its mirror at the top, and an upthrust after distribution (UTAD) a late one
that exceeds a prior UT. A "test" is a low-volume retest that holds above the spring low. Mechanically every one of
these is a sweep-and-reclaim of a range-edge pool (KB07 §6): 92-94% of upthrust proxies are failed 20-bar breakouts
on the same bar [atlas 00 §6 family F5].

### B. Foundation
[PH]: Wyckoff Analytics method pages, Fraser/Evans spring types, published detector rules (no code copied) [atlas
06 §9]. Related tested rules: Connors-Raschke "turtle soup" [PH]; failed breakouts [atlas 04; E7 S8].

### C. Mechanism
Stops below support are triggered; the bar's close shows whether new selling or returning buyers won that bar. The
close moves the start of the next race; that is all the data show (KB07 §6 C).

### D. Mathematics
- Spring at s: L_s < X, depth ≤ 1.5·A^f, close back above X within 3 bars, an ST gate (default on); ledger target Y,
  stop below the spring low; geometric probability p0 = (C_s − stop)/(Y − stop) [atlas 06 "Spring"].
- Excess = 1[Y before stop] − p0; SE ≈ √(0.22/n), inflated about 8% for the 6-surrogate null [atlas 06 R10].
- **[W1-chk]** (`checks/w1_tost_power.py`; no market data; inputs are the published variance, inflation and cell
  estimates). Run: `cd 09_WYCKOFF/checks && python3 w1_tost_power.py`. Output (`w1_tost_power.out.txt`):

  | Quantity (TOST, margin ±3 pp, α 0.05 each side) | SE as published | SE × 1.08 |
  |---|---|---|
  | n for TOST to pass at an estimate of exactly 0 | > 661 | > 771 |
  | n for 80% power at a true excess of 0 | ≥ 2,093 | ≥ 2,442 |
  | n for 90% power | ≥ 2,645 | ≥ 3,086 |
  | n per tercile for a tercile difference (WYK-X4) | > 1,323 | > 1,543 |

  | Cell | n | Excess ± SE | 90% CI | Smallest margin it could establish |
  |---|---|---|---|---|
  | spring, canonical A | 209 | +0.007 ± 0.032 | [−0.046, +0.060] | ±5.3 pp |
  | spring, canonical B | 301 | +0.018 ± 0.027 | [−0.026, +0.062] | ±4.4 pp |
  | spring, BTC | 137 | +0.022 ± 0.040 | [−0.044, +0.088] | ±6.6 pp |
  | UTAD, A | 149 | −0.024 ± 0.038 | [−0.087, +0.039] | ±6.3 pp |
  | UTAD, B | 210 | −0.049 ± 0.032 | [−0.102, +0.004] | ±5.3 pp |
  | UTAD, BTC | 115 | +0.079 ± 0.044 | [+0.007, +0.151] | ±7.2 pp |

  (UTAD n are from atlas 06; the script prints "-" for them because only SEs enter its computation.) The check
  reproduces atlas 06 R10's "n ≳ 700 to pass, ≈ 2,100 for 80% power, ≈ 1,300 per tercile" and adds the inflated
  values and per-cell margins.

### E. Data
OHLC on confirmed bars; volume only for the "test" variant.

### F. Implementation
The engine's sweep machine (M06) labels the same event (WP/SR/accepted/FB) with no reversal credit [DOL §6, §11]. The
v2 `liqEvt` "rejected raid = reversal" vote is dropped [LEDGER rows 67, 120, 160]. No spring/UTAD label in the engine.

### G. Reliability — results
- Canonical spring excess +0.7 / +1.8 / +2.2 pp (A / B / BTC); rolling frozen box −7.5 to +1.6 across 7 datasets;
  close-based −4.8 to +1.0; spring lows retaken at random-level rates [atlas 06 "Spring"].
- UTAD −2.4 / −4.9 / +7.9 pp; the close-based upthrust is the only cell positive in all four study settings (+9.0 to
  +16.3 pp) but settings share data, per-dataset signs are mixed (n 6-15 each) and its mirror spring is negative —
  a weak per-chart hypothesis [atlas 06 "UT/UTAD"].
- UTAD BTC's 90% interval excludes 0 ([+0.7, +15.1] pp); its 95% interval does not ([−0.7, +16.5]), and it is one of
  six cells — no correction leaves it significant [W1-chk].
- E6 (pre-registered, engine sweep subtypes): 0 of 42 subtype × TF × split tests pass; every subtype tracks the
  driftless geometry within about ±5 pp; rejected sweeps lean slightly to continuation on 1H (+1.5 ± 0.7 pp) [E6 B.2,
  R10.3; KB07 §6 G].
- Failed breakouts are the modal outcome of close breaks (49-58%), exceeding the null by +4.8 to +7.7 pp mostly on
  BTC [E7 S8; LEDGER row 27]; failed range breakout → opposite edge 1H +1.8 ± 0.8 pp, 5m −1.7 ± 0.8 [study:
  price_action B3, via atlas 06].
- Turtle soup excess −12.9 to +8.2 pp, never reliably positive [study: bias_dol §2.3, via atlas 06].
- Tests (0/1/2/≥ 3 prior tests): −1.0 / −1.1 / +0.3 / +2.7 pp [atlas 06 "Test"]. E10 H1.4: a *low*-volume
  poke-and-close-back is re-broken more often than geometry (OOS +4.2 pp [+0.8, +8.0], n 748) — the opposite of "a
  low-volume test holds" — but it is clock-confounded (91% of NQ low-volume rejections fall in Asia hours; 67% across 21 instruments) and failed the 21-instrument hold-out
  (−1.4 pp [−6.0, +3.2]) [E10 B, F5; G3].
- Practitioner "spring win rates" (≈ 72%; 22/32 on one EURUSD sample) have no method and no baseline [atlas 06].
- **Still unknown:** a small edge (2-4 pp) in either direction. The data exclude the 20-40 pp practitioner claims,
  not a small effect [W1-chk; atlas 06 R10].

### H. Failure
Calling the event a "spring" before the reclaim (the unconfirmed form repaints); scoring it as a reversal; a rolling
box (the edge moves); counting the same sweep as spring, turtle soup and liquidity grab (one event, three names).

### I. Validation
WYK-X1 as pre-registered cannot reach its own TOST: it needs ≥ 2,442 decided events per cell for 80% power at the
inflated SE. Pooling NQ 1m 2022-25 resampled to 5m/15m/1H, CME and BTC might reach it on 5m; per-chart cells never
will. The label-only design is the default whatever the TOST result.

### J. APEX integration
**M06** labels the sweep (KB07 §6); no spring/UTAD name, vote, target bonus or setup trigger. Not used, because 0/42
subtype tests and every spring/UTAD cell sit at geometry.

### K. Sources
[atlas 06 "Spring", "UT/UTAD", "Test", R10]; [atlas 00 §6 F5]; [E6 B.2, R10.3]; [E7 S8]; [E10 B, F5, G3]; [LEDGER rows
27, 67, 110, 120, 160]; [study: bias_dol §2.3; price_action B3]; Connors & Raschke 1995 [PH, as recorded in KB07].

---

## 6. Signs of strength and weakness, jump across the creek, last point of support, backup

### A. Concept
A sign of strength (SOS) is an advance on widening spread and rising volume, often after a spring; the jump across
the creek (JAC) is the SOS that breaks the range top. A sign of weakness (SOW) mirrors it. The last point of support
(LPS) or backup to the edge of the creek (BUEC) is the low-volume pullback to the broken edge — an entry in the
method, not a target. LPSY mirrors it.

### B. Foundation
[PH]. Range-break rules: see §3 B.

### C. Mechanism
An SOS is a range breakout with displacement; an LPS is a break-and-retest. Both are structure events the engine
already has (KB08 §5).

### D. Mathematics
- SOS (canonical): C_t > Y + 0.5·A_t (vr ≥ 1.5 if gated); ledger target Y + (Y − X), stop X [atlas 06 "SOS/SOW"].
- Engine form: box break C_t > top + β·A, ACCEPTED after 3 closes or FAILED within 5 (E7), plus the displacement flag.
- E16 TC_RETEST: a bullish break of level Lv in the last 12 bars, structure still +1, no close below Lv − 0.25·A since;
  entry on the first bar with L ≤ Lv + 0.15·A, C > Lv and C > O; stop below min(L, Lv) − b; target the nearest pool
  [E16 A.3].

### E. Data
OHLC; volume optional.

### F. Implementation
M03 break events and labels; M19 tags "continuation/retest" as reason codes. No SOS/SOW names in the engine.

### G. Reliability — results
- SOS −6.7 ± 4.7 (n 100), −11.1 ± 4.1 (n 132), BTC +2.9 ± 4.2; SOW +10.1 ± 5.5 (n 73), +3.7 ± 4.5, BTC +2.3 ± 4.9;
  spring + SOS (rolling box) −0.6 to −14.5 pp [atlas 06 "SOS/SOW"]. The SOS cells lean *negative* (breakouts fail
  more than geometry), consistent with E7's failed-break excess.
- BOS/CHoCH follow-through 0/10; DB2.0 displacement +0.47 ATR BTC-only, size-matched +0.17 [−0.11, +0.47] [E7 Q2-Q3].
- Throwback (BUEC) reached 0.870 vs a random level at the same distance 0.872; Bulkowski's 64-66% throwback rate is
  proximity [atlas 06 "LPS/BUEC"].
- **E16 TC_RETEST on 1h is inverse context:** gross edge vs matched random entries −0.132 R [−0.192, −0.070] (dev,
  n 2,559) and −0.116 R [−0.220, −0.010] (test, n 1,052); net R −0.314 / −0.322. R10: BTC 1h carries it (−0.158 /
  −0.142); without BTC −0.081 / −0.067 (CIs include 0); with a 2R target −0.033 / −0.046. What the data support is
  "BTC 1h retests with a nearest-pool target do worse than random", not a general LPS law [E16 B.1, R10.3].
- **Still unknown:** whether the measured move after SOS/SOW is reached before the opposite edge beyond geometry
  (WYK-X5 not run).

### H. Failure
Presenting a retest as a continuation opportunity (E16 asks for a caution reason code on BTC 1h; "no edge either way" on CME 1h); measured-move targets as
likely destinations.

### I. Validation
WYK-X5; E16's caution code for TC_RETEST on BTC 1h (D.2 as narrowed by R10) is the engine-side follow-up.

### J. APEX integration
**M03** (break, accepted/failed), **M19** (setup-family tag; TC_RETEST caution reason code on BTC 1h per E16 D.2 as narrowed by R10). SOS/SOW/LPS
names: not used, because the structure events already carry them and add nothing.

### K. Sources
[atlas 06 "SOS/SOW", "LPS/BUEC"]; [E7 Q2-Q4, S8]; [E16 A.3, B.1, R10]; [LEDGER rows 23, 27-28, 33].

---

## 7. Effort versus result, volume-spread analysis and Weis waves

### A. Concept
Effort (volume) should match result (spread and close location). High volume with little progress ("stopping
volume", "absorption") warns of a turn; low volume on a test means no supply. Volume-spread analysis (VSA) classifies
bars by these combinations; Weis waves sum volume per zig-zag swing, and "shortening of the thrust" (SOT) is waning
progress per push.

### B. Foundation
[PH] for VSA and Weis. Academic volume-return literature is mixed and mostly about days or weeks: Karpoff 1987
(survey of the volume-price relation); Campbell, Grossman & Wang 1993; Llorente et al. 2002; Gervais, Kaniel &
Mingelgrin 2001 (high-volume return premium); Conrad, Hameed & Niden 1994 vs Cooper 1999 (conflicting volume-filtered
reversal results) [PR, study-verified at abstract level].

### C. Mechanism
Volume measures participation and, with the clock, volatility. Most of what volume "predicts" intraday is the time of
day: without a clock term the volume block appears to add +0.028 (5m) and +0.095 (1h) to a model, which vanishes once
the clock is in [E10 F3].

### D. Mathematics
- Relative volume: RVOL = V / median of the same slot over 20 sessions; VPCT = percentile; vr as atlas 06.
- E10 Q1: excess of HOLD/REJECT sweeps by RVOL (≥ 1.5 vs < 0.8) and VPCT (≥ 0.8 vs ≤ 0.4), threshold ±3 pp.
- SOT: thrust T_j = side·(extreme_j − extreme_{j−2}) on an ATR zig-zag; shortening = T decreasing over 3-4 legs.

### E. Data
Real exchange volume (futures, stocks); crypto venue volume is fragmentary; FX tick volume is a proxy. Roll and
non-front-contract sessions corrupt RVOL baselines (E10 found vendor series on a non-front contract in several files)
[E10 R10].

### F. Implementation
M10 shows relative volume as an L2 value; no volume term in any score [LEDGER row 110].

### G. Reliability — results [E10]
- H1.1 HOLD by RVOL +1.7 pp [−3.7, +7.3] FAIL; H1.2 REJECT by RVOL ("stopping volume") −1.3 [−6.6, +4.4] FAIL; H1.3
  HOLD by VPCT +4.2 [−0.6, +8.8] FAIL; H1.4 REJECT by VPCT −6.3 [−11.2, −1.7] PASS within Q1, driven by low-volume
  rejections being re-taken; not significant over all 9 primaries after R10 (Holm 0.075); clock-stratified CI
  includes 0; hold-out HF2 −1.4 [−6.0, +3.2], 14/21 instruments [E10 B, F5, R10].
- Breakout volume (HF3) +4.2 pp [−0.4, +8.6] fails [LEDGER row 110].
- Study: swept pools by vr < 0.8 / 0.8-1.5 / > 1.5: REJECT −1.0 / +4.7 / +3.3 pp continuation edge; HOLD −2.4 / +0.8
  / +1.3; relative volume adds +0.003 to +0.029 OOS R² for the next-30-bar range at 1H and nothing at 5m [atlas 06
  "Effort versus result"].
- Climaxes: low-effort ≥ high-effort reversal (§4 G).
- Weis waves / SOT: no specific evidence; leg extension is memoryless [study: price_action §0.3, via atlas 06].
- **Still unknown:** whether volume terciles change any race excess (WYK-X4 needs > 1,500 events per tercile [W1-chk]).

### H. Failure
Volume without a clock (fake effects); comparing tick volume across venues; RVOL baselines contaminated by roll or
holiday sessions; reading "absorption" (L5).

### I. Validation
E10 is the pre-registered test; WYK-X4 would need a pooled multi-asset sample to reach power.

### J. APEX integration
**M10** (RVOL display, L2). Not used in M04-M06, M17 or M21, because E10's only pass failed hold-out [LEDGER row 110].

### K. Sources
[E10 A-G, R10]; [atlas 06 "Effort versus result", "Weis waves"]; [LEDGER row 110]; Karpoff 1987; Campbell et al.
1993; Llorente et al. 2002; Gervais et al. 2001; Conrad et al. 1994; Cooper 1999 [PR, study-verified at abstract
level].

---

## 8. Cause and effect: point-and-figure counts, measured moves, partial rise and decline

### A. Concept
The width of a range (the "cause", counted horizontally on a point-and-figure chart) sets the size of the move after
it (the "effect"): target = column count × box size × reversal, added to the LPS or spring. Simpler variants: the
range height projected from the breakout (measured move). Partial rises/declines are failed tests of an edge inside
a range said to predict a breakout the other way.

### B. Foundation
[PH]/[EDU]: StockCharts ChartSchool P&F objectives [EDU, as read by the study]. Eight P&F rules on S&P 500 futures
1990-98 with a bootstrap: "mixed statistical significance" (Anderson & Faff 2008) [PR, study-verified abstract].
Bulkowski rectangle targets met 79% up / 55% down (bottoms), no random baseline [PH, study-verified].

### C. Mechanism
None beyond volatility scaling: a wider or longer range usually means higher volatility, and higher volatility means
larger later moves in price units. That is why "tall patterns outperform" disappears with a volatility control.

### D. Mathematics
- Measured move: target = Y + (Y − X) after an up-break; race: target before the opposite edge X.
- P&F count: target = N_columns × box × 3 (two-thirds for bearish targets in some schools).

### E. Data
OHLC; box size in ATR for a volatility-neutral P&F.

### F. Implementation
None. Projection levels may appear as a price-discovery fallback objective elsewhere (PA-1 in the price-action study),
always with an honest reach estimate, never as a bonus [atlas 06 "Measured move"].

### G. Reliability — results
- Measured move first 0.571 vs geometry 0.565 (null-adjusted excess about +3 ± 2 pp); short vs long cause (split at
  38 bars) −0.3 / +1.5 pp; narrow vs wide (4.9 ATR) −0.9 / +2.4 pp [atlas 06 "Cause and effect"].
- Projection levels are reached at random-level rates, flat across ratios [study: price_action §0.6, via atlas 06].
- Partial decline → up-breakout 80% / 91% and partial rise → down-breakout 74% / 57% (Bulkowski), but geometry alone
  gives 0.71-0.81; excess after nulls −13.5 to +8.0 pp, mixed signs [atlas 06 "Partial rise"].
- **Still unknown:** nothing actionable; WYK-X5 covers the measured-move race.

### H. Failure
Percentage targets without a volatility control; choosing the count's start column after the fact.

### I. Validation
WYK-X5.

### J. APEX integration
Not used, because counts and projections are reached at geometry and random-level rates.

### K. Sources
[atlas 06 "Cause and effect", "Measured move", "Partial rise and decline"]; Anderson & Faff 2008 [PR,
study-verified]; Bulkowski (thepatternsite.com) [PH, study-verified]; StockCharts ChartSchool [EDU, as read by the
study].

---

## 9. Accumulation and distribution claims; supply/demand zones; coil and inducement density

### A. Concept
Accumulation is a range in which "large interests" are said to acquire inventory before a markup; distribution the
reverse; reaccumulation/redistribution are ranges inside a trend. Seiden's supply/demand school marks the base before
a strong departure as a zone with "odds enhancers" (departure strength, time at level, freshness). DOL v2 added two
Wyckoff-flavoured density terms: a pool formed after "coiling" or after repeated small sweeps ("inducement") is a
bigger draw.

### B. Foundation
[PH]. The one quantitative accumulation test found is a vendor engine on 649 survivorship-corrected US stocks
(2006-26, proprietary rules): 20-day Carhart α +0.51% per signal (t 3.7), 5-day +0.07% (n.s.) — a multi-week drift
with hidden rules and unknown search size [PH, via atlas 06]. ICT's AMD is the same concept: on NQ it has no
directional information beyond the daily trend regime (Taylor 2026) [PRE; KB08 §8].

### C. Mechanism
None observable. A range after a decline is a fact (L3); that someone accumulated in it is L5. Supply/demand zones are
displacement origins (the same object as order blocks, KB08 §4).

### D. Mathematics
- S/D zone: base candles before a departure ≥ k·A; proximal and distal edges; reach of the proximal edge within 30
  bars vs the distance surface S(d).
- v2 density: `coilScore` and `indScore` on pools and arrays (weights at v2 L683, L687).

### E. Data
OHLC; volume for some odds enhancers.

### F. Implementation
None. The engine removed `coil`, `induce` and `dens` from the level record and dropped the density pillar [DOL §3
(fields removed from the v2 `Level`) and §13;
LEDGER rows 86-87]. The range tooltip may show the neutral text "range after decline"; the words
"accumulation"/"distribution" appear only in the user guide's description of the school [atlas 06 "Accumulation"].

### G. Reliability — results
- S/D zones (15 series, 10,019 zones): reach of the proximal edge −0.7 to +3.0 pp vs S(d); first-touch reaction −0.6
  to +2.2 pp; first minus second touch +2.5 / +3.1 / 0.0 / +0.6 pp (each ≤ 2σ); departure strength and base length no
  consistent sign; continuation zones (RBR/DBD) react better than reversal zones in all four groups (+8.2, +1.3, +3.9,
  +9.1 pp; each ≤ 2σ) — the opposite of the school's claim [atlas 06 "Supply and demand zones"].
- Coil/inducement: `indScore` ≥ 2/3 on 86-98% of bars (a constant); coil at pivot birth −2.2 / −1.1 / −0.6 pp
  (low/mid/high), sign-unstable and ≤ 1.6 pp across 23 series; de-saturated sweep counts −0.7 / −1.4 / −0.7 pp
  [atlas 06 "Coiling"]. Inducement lift −0.231 logit (5m) vs +0.112 (1H) [KB08 §7].
- Reaccumulation: no Wyckoff-specific evidence; the with-trend S/D result above is the trend effect at another scale
  [atlas 06 "Reaccumulation"].
- **Still unknown:** none that the engine needs.

### H. Failure
Live "accumulation"/"distribution" states (semantic repainting and L5); S/D strength bonuses; stacking an S/D zone, an
OB and an FVG on one impulse.

### I. Validation
WYK-X7 (neutral coil/inducement does not worsen selection) is moot: the engine dropped the pillar entirely.

### J. APEX integration
Not used, because no claim is detectable and the zone family is already owned by M07 as OB/FVG with weight 0. M26
lints the words.

### K. Sources
[atlas 06 "Accumulation", "Reaccumulation", "Supply and demand zones", "Coiling", WYK-1]; [DOL §13]; [LEDGER rows
86-87, 120]; [KB08 §4, §7, §8]; Taylor 2026 [PRE, paper-index]; Online Trading Academy instructor articles [PH,
study-verified per atlas 06].

---

## 10. Definition conflicts (this document's sources vs the engine)

The architecture and the DOL spec govern the engine. Each row states both readings.

| # | Topic | Atlas / study reading | Engine reading (governs) | Note |
|---|---|---|---|---|
| 1 | Wyckoff layer | atlas 06 WYK-4: optional range layer in M11 (climax-anchored box, AR/SPRING/UTAD/SOS/SOW in words, per-chart honesty rates) | ARCH M11: session profile only, no targets; LEDGER row 120: Wyckoff events EXCLUDE, only "Range H/L" names OPTIONAL-OFF | the layer is not built |
| 2 | Range object | atlas 06: climax-anchored box (or RB-S), "one range object owned by STRUCT" (unspecified) | DOL T6 / E7 S15: NR7-seeded 10-bar box, freeze after 7 bars | one object exists, and it is not climax-anchored |
| 3 | Coil and inducement | atlas 06 WYK-1: INCLUDE-CORE as neutral constants (COIL0 0.55, IND0 0.93) with the birth-value fix | DOL §13: `coil`, `induce`, `dens` removed; density pillar dropped; rows 86-87 EXCLUDE | atlas 06 R10 residual 6 anticipated this ("WYK-1 reduces to do not port") |
| 4 | Climax bits | atlas 06 WYK-3: CLXREV/CLXEXT as gated M21 ledger bits after WYK-X2 | ARCH §10.6: M21 never learns a feature lift (only the OE50 level shift) | even a WYK-X2 pass has no path into M21 |
| 5 | Climax volume | Wyckoff: a climax has climactic volume | atlas 06: price-only detector, volume does not help (low-volume climaxes reverse more); E16 RV_EXHAUST (volume-gated) regressed | the engine has no climax detector |
| 6 | Spring = reversal | v2 `liqEvt` REJECT = −1 (the hard-coded spring rule) | DOL §11: no reversal or continuation credit beyond geometry; LEDGER rows 67, 160 | KB07 §11 row 7 |
| 7 | Low-volume test | Wyckoff/VSA: a low-volume test holds | E10 H1.4: low-volume rejections were re-taken more (in one OOS block), then failed hold-out; row 110 EXCLUDE | neither reading is supported |
| 8 | Measured move | atlas 06: RESEARCH-ONLY shadow role in CAL (M21) | ARCH §10.6 and §8: no target bonus; projections only as a labelled fallback elsewhere | weight 0 either way |
| 9 | Range "tests" | Wyckoff: more tests weaken (or confirm) a level | DOL: touch count `eqCount`/touches as attributes, weight 0 (rows 36-60) | atlas 06: +0.000 / −0.031 / −0.084 for 2/3/≥ 4 touches |

---

## 11. Conclusions for APEX

| Item | Decision | Module | Why |
|---|---|---|---|
| Range box (NR7, E7 S15), edges as T6 candidates | INCLUDE-CORE (owned by structure, not Wyckoff) | M03, M04 | edges are reached at random-level rates; they are still levels |
| Sweep labels for the spring/UT event | INCLUDE-CORE (as KB07 sweep subtypes, weight 0) | M06 | one event, one name |
| "Range H / Range L" names | OPTIONAL-OFF | M25 | naming only |
| RVOL as a displayed value | OPTIONAL (L2) | M10 | measurement, not signal |
| Climax reversal ≤ 5m off-session; spring/UTAD equivalence at n ≥ 2,400; volume terciles | RESEARCH-ONLY | — | WYK-X1, X2, X3, X4 |
| Phases A-E, PS/PSY, spring/UTAD/SOS/SOW votes, test strength, P&F and measured-move bonuses, partial rise/decline, S/D strength, coil/inducement density, volume weights, TC_RETEST as continuation | EXCLUDE | — | §3-§9 nulls |
| "Composite operator", "accumulation", "distribution", "absorption", "shakeout to scare weak hands" as live states | EXCLUDE (wording) | M26 lint | L5 |

---

## 12. Open questions

1. **Climax reversal out of sample (WYK-X2).** Does the overnight CME 5m selling-climax partial reversal (+9.2 ± 3.1
   pp in-sample, one 3-month block) survive NQ 5m 2022-25, and FX in the Asian session?
2. **Power for springs/UTADs (WYK-X1).** Can a pooled sample reach ≈ 2,400 decided events per cell, so that a ±3 pp
   equivalence statement becomes possible? If not, the honest statement stays "large edges excluded, small edges
   unknown".
3. **BTC UTAD** (+7.9 ± 4.4 pp; 90% interval excludes 0, one of six cells): noise, or a crypto-specific failed-breakout
   effect related to E7's BTC-only failed-break excess?
4. **BTC 1h retest deficit (E16 TC_RETEST).** Is the −0.14 R gross edge a property of BTC 2016-2025 or of the tight
   stop geometry (stop 0.1 ATR beyond the retested level)? E16's exploratory R10 check found the stop mechanism (X3)
   not supported: with the identical entry and stop but a 2R target the edge is not significant (−0.033 / −0.046 R), so
   the deficit depends on the nearest-pool target and on BTC; a pre-registered test is still missing.
5. **Low-volume rejection** (E10 H1.4) failed hold-out but kept its sign within Asia hours: is there a session-specific
   volume effect, once clock-stratified on a larger sample?
6. **Hold-out bookkeeping.** NQ 1m 2022-25 is the declared hold-out for WYK-X1…X4 and AMT experiments; a registry of
   which experiment has spent it is still missing (atlas 06 R10 residual 3).

---

## 13. Sources

**Peer-reviewed [PR]**
- Grossman, S. J. & Miller, M. H. (1988). Liquidity and market structure. *Journal of Finance* 43(3), 617-637.
  [search-verified]
- Nagel, S. (2012). Evaporating liquidity. *Review of Financial Studies* 25(7), 2005-2039. [study-verified]
- Campbell, J. Y., Grossman, S. J. & Wang, J. (1993). Trading volume and serial correlation in stock returns.
  *Quarterly Journal of Economics* 108(4). [study-verified at abstract level]
- Llorente, G., Michaely, R., Saar, G. & Wang, J. (2002). Dynamic volume-return relation of individual stocks.
  *Review of Financial Studies* 15(4). [study-verified at abstract level]
- Karpoff, J. M. (1987). The relation between price changes and trading volume: a survey. *Journal of Financial and
  Quantitative Analysis* 22(1), 109-126. [study-verified at abstract level]
- Gervais, S., Kaniel, R. & Mingelgrin, D. H. (2001). The high-volume return premium. *Journal of Finance* 56(3).
  [study-verified at abstract level]
- Conrad, J., Hameed, A. & Niden, C. (1994). *Journal of Finance* 49(4); Cooper, M. (1999). *Review of Financial
  Studies* 12(4). [study-verified at abstract level]
- Zawadowski, A. G., Andor, G. & Kertész, J. (2006). Short-term market reaction after extreme price changes of liquid
  stocks. *Quantitative Finance*. [study-verified, full text]
- Christensen, K., Oomen, R. & Renò, R. The drift burst hypothesis. *Journal of Econometrics*. [study-verified]
- Lo, A. W., Mamaysky, H. & Wang, J. (2000). Foundations of technical analysis. *Journal of Finance* 55(4),
  1705-1765. [study-verified]
- Brock, W., Lakonishok, J. & LeBaron, B. (1992). *Journal of Finance* 47(5); Sullivan, R., Timmermann, A. & White, H.
  (1999). *Journal of Finance* 54(5). [study-verified]
- Anderson, J. A. & Faff, R. W. (2008). *International Review of Financial Analysis* 17(1), 198-217 (point-and-figure
  rules on S&P 500 futures). [study-verified abstract]

- Safari, S. A. & Schmidhuber, C. (2025). Trends and reversion in financial markets on time scales from minutes to
  decades. *Physica A* 675, article 130796; doi:10.1016/j.physa.2025.130796; arXiv 2501.16772. [study-verified;
  journal record publisher-verified 2026-12-17; moved from the preprint list by the CR-6 pass]
- Zhu, Jiang, Li & Zhou (2015). Profitability of simple technical trading rules of Chinese
  stock exchange indexes. *Physica A* 439, 75-84; doi:10.1016/j.physa.2015.07.032; arXiv 1504.04254 (moving-average
  and trading-range-break rules on the Shanghai and Shenzhen indices, 1991-2013). [study-verified; journal record
  publisher-verified 2026-12-17; moved from the preprint list by the CR-6 pass]

**Preprints [PRE]**
- Taylor, V. (2026). arXiv 2610.35887 (ICT AMD on NQ). [paper-index, abstract; arXiv record source-opened 2026-12-17]

**Official documentation [DOC]**
- TradingView Pine Script v6 reference (local mirror): `limitations.md` (request, drawing and collection limits),
  `concepts/sessions.md`. [as cited by atlas 06 §9]

**Educational [EDU]**
- Pruden, H. O. (2007). *The Three Skills of Top Trading: Behavioral Systems Building, Pattern Recognition, and Mental
  State Management*. Wiley Trading (chapters on the Wyckoff method). [search-verified]
- StockCharts ChartSchool: Wyckoff method and point-and-figure price objectives. [as read by study wyckoff_sd; atlas 06
  §9]

**Practitioner hypotheses [PH]** (definitions only; no statistic is taken from them)
- Wyckoff Analytics method pages and spring-algorithm note; Villahermosa (tradingwyckoff.com; host blocked for the
  study); Fraser/Evans spring types. [unverified here; as read by the study]
- Bulkowski, T. (thepatternsite.com): rectangles, partial rises/declines, throwbacks, breakout volume. [study-verified]
- Online Trading Academy instructor articles (supply/demand "odds enhancers"). [study-verified]
- Published detector rules read by the study (no code copied): `tianyaphoto/wyckoff` (MIT), MQL5 article 22628 and
  others listed in atlas 06 §9. [study-verified per atlas 06]
- Connors, L. & Raschke, L. B. (1995). *Street Smarts* (turtle soup). [as recorded in KB07]

**Project sources (primary for every number above)**
- Experiments: `apex/research/experiments/E6_sweep_lifecycle.md` (B.2, R10.3), `E7_structure_rules.md` (Q2-Q4, S8,
  S15), `E10_volume_vwap.md` (A-G, R10), `E16_setups.md` (A.3, B.1, B.10, R10).
- Engine: `apex/APEX_ARCHITECTURE.md` (§3.1 M11, §10.6); `apex/APEX_DOL_SPECIFICATION.md` (§3 field list, §3.1 T6,
  §6, §11, §12, §13);
  `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (rows 23, 27-28, 33, 36-60, 67, 86-87, 110, 120, 160, 223).
- Atlas: `apex/MARKET_KNOWLEDGE_BASE/06_wyckoff.md` (§0-§9, R10; its numbers come from study `wyckoff_sd`),
  `00_METHODOLOGY_OBJECTIVITY_MATRIX.md` (§2, §3.3, §6 F5), `04_market_structure.md`.
- This document's check: `checks/w1_tost_power.py` → `checks/w1_tost_power.out.txt`.
