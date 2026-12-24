# S9 milestone T5: attribution rule for target plots (analyst A)

- **Scope:** the R-65 style attribution that T5 needs for the target plots. It covers "DOL Price", "Swept DOL Price" and the distance plot "DOL Dist ATR [L2]" (D2), measured on the S9 file.
- **Files left unchanged:** `APEX_ULTIMATE.pine` (sha256 302e40e4…), the snapshots, the gate tools and `indicators/dol_engine.pine`. All probes ran on a scratch copy.
- **Status:** this is a proposal. VALIDATION_PLAN is frozen, so the rule takes effect only through a ruling (draft R-67) and a Deviations entry (draft DEV-50, at the end of this file).
- **Results seen: yes.** The rule below was designed after reading the S9 gate failure and these measurements.

## 1. Why the strict rule fails: three mechanisms, each measured

1. **Pre-start levels.** DOL §3.4 and §5.1 give an untraded registry, HTF or session level no age cap.
   - The full run can therefore target a level formed before the later start T0, which the later run never sees.
   - The reverse also happens: the later run sees HTF/STF levels formed before T0, because `--skip` keeps HTF history.
   - Example, ES 5m skip 1000, bars 1341-1377 and 2273-2288: the full run targets an NY PM low (6853.50, formed 2026-01-21T18:30Z).
2. **The atrE warm-up (ARCH §20.2 R-53).** atrE = max(A, ATR200), or A while ATR200 is na.
   - So for later bars j < 199, the later run ejects at 15·A and re-enters within 10·A, while the full run uses 15·atrE.
   - Ejection of a chart FVG is terminal, so the difference stays for as long as the object would have lived.
   - Example, ES 5m skip 250, bars 185-187 (btc 188):
     - Zone A is a bullish FVG, formT 2026-01-21T19:25Z, created identically in both runs on later bar 69.
     - On bar 151 it sits 15.39·A away. The later run ejects it; the full run keeps it (state 11).
     - When price returns on bar 185 (4.16 ATR), the full run targets zone A at 6903.25. The later run targets zone B, a bearish FVG at 6924.25.
     - Both zones form after T0, so a "formed before T0" test cannot catch this.
   - Probe: `probe_keys.pine`, runs `pk_ES_s0/s250`.
3. **Selection memory reading a non-displayed object.** The selection on bar t reads three things: the incumbent (displayed on t−1), the challenger and its count (from t−1), and the best in-band candidate on t.
   - A pre-start candidate that leads in one run, but is never displayed, can reset the challenger count there. The other run then switches and this one does not.
   - Example, BTC 1h skip 250, bars 221-222 (btc 223):
     - The full run keeps an NY PM BSL at 112156 (formed 2025-10-11T17:30Z).
     - The later run switches to an IMB bearish FVG at 111463 (formed 2025-10-11T19:00Z).
     - On bar 221 the full run's nearest in-band candidate is a level formed 2025-09-28T00:00Z, before T0.
     - Both displayed targets formed after T_W, so a key built only from the displayed target leaves these two bars unattributed.

The post-start pool content (members with formT ≥ T0, compared by an order-free hash) keeps differing well past bar 199. The last bar that differs is:

| | skip 250 | skip 1000 |
|---|---|---|
| NQ | 1,581 | 659 |
| ES | 756 | 539 |
| GC 5m | 362 | 558 |
| BTC | 763 | 1,433 |

These differences reach the target plots only through the three mechanisms above.

## 2. Proposed rule T-ATTR (targets)

The rule is built from per-bar exported fields only. j is the later run's bar, and full bar s + j is the same bar.

- **Key plot.** One transient plot per run, "PARITY S9 selFormT [L1]". It is the minimum formT of the two selection inputs that carry history, and na when neither exists:
  - the displayed target `activeLv`;
  - the nearest live-target candidate in `lqPool` with BAND_LO ≤ dAtr ≤ BAND_HI (strict minimum of dAtr, first in pool order).

  These numbers were measured with the candidate recomputed at the end of the bar, as `probe nearF`. Export it the same way, or check that it equals `lqPool[bI]` at step 19.
- **Times.** T0 is the open time of the later run's first bar. T_W is the open time of later bar W, with **W = 199**: the later run's first bar with ATR200, so the first bar on which atrE has the same definition in both runs (R-53).
- **Disagreement.** As in the harness: relative tolerance 1e-9, and na equals na.
- **direct(j)** holds when K_F(s + j) < T_W or K_L(j) < T_W.
  - On every j < W, any displayed target formed before T_W, so every disagreement there is attributed.
- **"DOL Price" on j is attributed** when any of these holds:
  1. direct(j) or direct(j − 1). The selection on j reads the challenger state of j − 1.
  2. The tenure clause, for the knock-on through incumbent retention: in either run, the target displayed on j was selected on a bar σ with direct(σ − 1) or direct(σ). Also attributed when the full run selected it before the later start (σ < 0).
     - σ is the first bar of the current run of equal "DOL Price" values in that run, derived by the gate with no extra plot.
     - A cropped zone edge restarts σ, which can only narrow the attribution.
- **"Swept DOL Price" on j** reports the committed target of j − 1. It uses direct on j − 2…j, and the tenure of "DOL Price" on j − 1.
- **Verdict per skip and signal:**
  - **Tail:** at least 98% agreement over the last 1,000 bars, counting all disagreements (unchanged).
  - **Unattributed disagreements:** bars_to_converge ≤ 2·H = 120.
  - **Cap:** attributed disagreements on j ≥ W are at most 2% of the compared bars j ≥ W.
  - **Report:** attributed count, bars_to_converge, episodes, longest episode, and causes (warm-up, pre-start, warm-formed, tenure).
- **Why the rule stays bounded:**
  - After W, attribution holds only on the bars where a selection input formed before T_W is present, plus the tenure of an incumbent chosen on such a bar.
  - The exposure (the share of bars j ≥ W on which a disagreement would be attributed, whatever the plots do) measures 0.34-1.27%. The last attributable bar is ≤ 3,053.
  - Beyond that, the 2% cap and the tail rule still bind, so an unbounded disagreement fails.
- **Pool legitimacy** is not judged by T5. It stays with the full-run G5 parity against the reference and with the S7/S8 invariants ("PARITY S8 inv" = 0).

## 3. Measurements

Setup:

- Probe: `probe_tpl.pine`, appended to a scratch copy of the S9 file (38 + 20 = 58 of 64 plot slots).
- Runs: `run_pinets.mjs`, skip 0 / 250 / 1000.
- Datasets:
  - NQ 1h (6,271 bars) and ES 5m (16,786 bars), the gate datasets. The NQ probe runs omit `--lower`, but the numbers equal the gate's.
  - GC 5m (13,000 bars), because GC 1h has only 1,087 bars.
  - BTC 1h, the last 10,000 rows of `BTC_1h.csv.gz`.
- Evaluator: `attr_rule.py` (via `attr_table.py`). Full output is in `attribution/t5_attr_results.json` and `t5_attr_table.txt`.

In the tables, btc means bars_to_converge.

### Proposed rule (W = 199, key = displayed target and nearest candidate, lag 1, tenure)

| run | "DOL Price": all n / btc | attributed n (on j ≥ W: n, share, longest) | unattributed n / btc | "Swept DOL Price": all n / btc | unattributed n / btc | verdict |
|---|---|---|---|---|---|---|
| ES 5m s250 | 23 / 188 | 23 (0) | 0 / 0 | 1 / 8 | 0 / 0 | PASS |
| ES 5m s1000 | 61 / 2,289 | 61 (22, 0.14%, 10) | 0 / 0 | 7 / 2,290 | 0 / 0 | PASS |
| NQ 1h s250 | 34 / 52 | 34 (0) | 0 / 0 | 4 / 52 | 0 / 0 | PASS |
| NQ 1h s1000 | 32 / 52 | 32 (0) | 0 / 0 | 5 / 53 | 0 / 0 | PASS |
| GC 5m s250 | 40 / 1,992 | 40 (1, 0.01%, 1) | 0 / 0 | 2 / 1,993 | 0 / 0 | PASS |
| GC 5m s1000 | 69 / 1,242 | 69 (20, 0.17%, 8) | 0 / 0 | 8 / 1,243 | 0 / 0 | PASS |
| BTC 1h s250 | 30 / 332 | 30 (5, 0.05%, 2) | 0 / 0 | 7 / 333 | 0 / 0 | PASS |
| BTC 1h s1000 | 25 / 37 | 25 (0) | 0 / 0 | 6 / 38 | 0 / 0 | PASS |

- Tail agreement is 100% on every run.
- Every attributed bar on j ≥ W has a selection input formed before T0. The warm-formed and tenure causes are not needed on these data; they are there for the mechanisms of §1.2 and §1.3 once those occur after W.

### Variants (what each clause buys)

| variant | runs with an unattributed btc > 120 |
|---|---|
| Proposed, but W = 13 (engine warm-up only) | ES 5m s250: bars 185-187, btc 188 (mechanism 2) |
| W = 199, key = displayed target only, lag 0, K = 2 bars of knock-on within the episode, no tenure | BTC 1h s250: bars 221-222, btc 223 (mechanism 3) |
| j < 13 or displayed-target formT < T0, no knock-on (the first reading) | ES 5m s250, btc 188. NQ 1h leaves 14 / 5 bars unattributed, btc 52 / 50, within 120. GC and BTC were not run under this reading |
| Proposed (W = 199 and the candidate in the key) | none |

### atrE residue after W

atr_residue.py recomputes Pine `ta.atr` from OHLC; ATR14 matches the probe plot on every bar. The table gives the relative difference in atrE (full run against later run), and the bar from which it stays below each threshold.

| run | at j = 199 | < 1% from | < 1e-3 from | < 1e-9 from |
|---|---|---|---|---|
| ES s250 / s1000 | 0.285 / 0.060 | 906 / 611 | 1,361 / 915 | 4,137 / 3,675 |
| NQ s250 / s1000 | 0.260 / 0.045 | 986 / 461 | 1,503 / 1,048 | 4,191 / 3,753 |
| GC s250 / s1000 | 0.077 / 0.035 | 657 / 482 | 1,113 / 849 | 3,831 / 3,676 |
| BTC s250 / s1000 | 0.000 (0.014 at 500) / 0.109 | 598 / 694 | 992 / 1,183 | 3,819 / 3,993 |

### Plot slots

- **S9 needs one transient plot,** "PARITY S9 selFormT [L1]". That makes 31/31 transient and 39/64 in total.
- **Nothing else is plotted:**
  - T0, T_W and j come from the bar times;
  - σ comes from "DOL Price";
  - D2 uses DOL Price agreement and j.
- **From S10,** when the targets go per side (ARCH §13.6 plots 3-4), the key is per side: 2 transient plots ▲/▼, with σ from each side's target price plot. The 31 transient budget then needs one retirement. The S7 assert plots, or the three S9 auction plots that are na unless Auction Context is ON, are candidates.

## 4. D2 ("DOL Dist ATR [L2]")

dAtr = |P − C| / atr14 (pine line 4547). When DOL Price agrees on a bar, D2 can differ only through atr14, and the ATR14 RMA seed residue decays as (13/14)ⁿ.

| run | D2 all n / btc | price agrees: ATR-only n / btc | ATR14 rel diff at j = 13 | rel 1e-3: btc | 0.5 tick: btc |
|---|---|---|---|---|---|
| ES s250 / s1000 | 285 / 287; 268 / 2,289 | 262 / 287; 207 / 247 | 0.317; 0.015 | 188; 2,289 | 188; 2,289 |
| NQ s250 / s1000 | 272 / 282; 272 / 273 | 238 / 282; 240 / 273 | 0.178; 0.116 | 81; 82 | 93; 86 |
| GC s250 / s1000 | 263 / 1,992; 271 / 1,242 | 223 / 263; 202 / 253 | 0.059; 0.044 | 1,992; 1,242 | 1,992; 1,242 |
| BTC s250 / s1000 | 257 / 332; 258 / 260 | 227 / 258; 233 / 260 | 0.113; 0.172 | 332; 77 | 332; 158 |

- **Recommended class: strict with a seed-residue bound** (strict-attributed).
- **Attributed** when either holds:
  - (a) DOL Price agrees on j and j < **N_A = 324**, where N_A = 13 + ceil(ln(10 / 1e-9) / ln(14/13)). Up to N_A the ATR14 residue of a seed error up to 10× can still exceed the 1e-9 harness tolerance; from N_A on it cannot.
  - (b) DOL Price disagrees on j and that disagreement is attributed under T-ATTR.
- **Unattributed:** everything else, gated at btc ≤ 2·H.
- **Measured:**
  - ATR-only btc is 247-287, under 324. The worst margin is 37 bars, and exceeding the bound would need a seed error about 15 times the largest observed.
  - Unattributed is 0 on all 8 runs.
  - The cap counts only the target-attributed D2 bars.
- **Rejected alternatives:**
  - A tick tolerance (|Δd|·A ≤ 0.5 tick) needs A per bar (one more plot, or OHLC in the gate). It still has to rely on the target attribution, because the tick reading of the price-disagreement bars is the DOL Price btc.
  - Relative 1e-3 stays within 2·H only while the seed error is below about 2.8.
  - Tail-only would pass a real D2 defect that clears in fewer than 20 tail bars.
- **Cross-check:** on every price-agreeing D2 bar, d·A agreed within 1e-9 relative. The one exception, BTC s1000 bar 124, is 1.6e-9: rounding of the plotted values to 10 significant digits. The rule itself does not use this product.

## 5. Gate tooling changes (for the S9 fixer; none applied here)

1. **`validation/pine/repaint_test.mjs`, start mode (`testStart`).**
   - Add `--keep "PLOT,..."`. For each skip, store the aligned series `run.series[name] = { ref: ref.plots[name].slice(s), test: t.plots[name] }` for the attributed signals, the key plot, "DOL Price" (for σ) and the D2 plot, plus `run.times` (the later run's bar times).
   - The comparison and summary stay unchanged. The size is about 4 series × 2 × 16.5k × 2 skips on ES.
2. **`APEX_TESTS/phase5/gate_eval.mjs ms`.**
   - Add class `--strict-attr "DOL Price,Swept DOL Price"` with these options:
     - `--attr-key "PARITY S9 selFormT [L1]"`
     - `--attr-w 199`
     - `--attr-lag 1` (the swept plot gets lag + 1 and ref lag 1 through `--attr-ref-lag "Swept DOL Price=1"`)
     - `--attr-tenure "DOL Price"`
     - `--attr-cap 0.02`
   - Add `--seed-bound "DOL Dist ATR [L2]=DOL Price@324"`.
   - Port `attribution/attr_rule.py` `evaluate()` one to one. The 8 probe pairs in `t5_attr_results.json` are its fixture: a JS port must reproduce every count.
   - Per skip and signal, print:
     - all n / btc;
     - attributed n / btc / episodes / longest / causes;
     - the share on j ≥ W;
     - unattributed n / btc.
   - Gate on three conditions: tail ≥ 98% over all disagreements, unattributed btc ≤ `--within`, and the share ≤ cap.
   - Relax `strict.length > 0` to "strict or strict-attr declared". The key plot is class `reported`.
3. **`gate_steps.conf`.**
   - Append a second `S9|` line rather than editing line 65, which the S9 failure log cites. awk keeps the later line on a tie (`s >= best`).
   - Field 4 (G5) adds "PARITY S9 selFormT [L1]".
   - Field 7 strict becomes empty.
   - Field 9 reported becomes "PARITY S9 selFormT [L1]".
   - New fields:
     - 10 strict-attr = "DOL Price,Swept DOL Price"
     - 11 key = "PARITY S9 selFormT [L1]"
     - 12 W = 199
     - 13 lag = 1
     - 14 tenure plot = "DOL Price"
     - 15 cap = 0.02
     - 16 seed-bound = "DOL Dist ATR [L2]=DOL Price@324"
   - Update the comment block.
4. **`step_gate.sh`.**
   - Change line 60 to `read -r C_STEP … C_MSR C_MSA C_AKEY C_AW C_ALAG C_ATEN C_ACAP C_SEED`.
   - Add C_MSA, C_AKEY and the seed plot to MSIG.
   - Pass `--keep "$C_MSA,$C_AKEY,DOL Price,DOL Dist ATR [L2]"` to repaint_test.
   - Pass the attribution options to `gate_eval.mjs ms`.
   - The datasets and `--lower` are unchanged.
5. **Pine (S9 fixer).** Add the one transient plot (§2). This is the only change to the indicator.

## 6. What SUT-R / start_point_check (P6-S1, VP-R3) needs

- **Run semantics:** the full run from bar 0, and a later run on chart bars [s, N) with HTF and lower series unchanged (`--skip` semantics). Without that, the pre-start HTF/STF levels of mechanism 1 do not appear.
- **Per bar, per side:**
  - the displayed target's formT (`tgtFormTUp/Dn`, already exported, DEV-46);
  - **a new export,** the formT of the selection's best in-band candidate;
  - the target price, to derive σ.
- **Constants:** W = 199 from its own ATR200, matching R-53, which `sutr_foundation` already implements; N_A = 324 for D2; and the same tail, 2·H and cap rules.
- **Order:** compare pools first (ARCH residual concern 3). SUT-R can name the pool members that differ, which T5 cannot. Use that to confirm, at S14/S20, that every attributed episode traces to a pre-T_W object or an ejection decided under the atrE fallback.

## 7. Risks

- The rule was designed after the results were seen. The variants that fail (W = 13; a key without the candidate) are reported beside it, and the four datasets are the evidence.
- **atrE residue after W.** atrE still differs by more than 1% until bars 461-986, and by more than 1e-3 until bars 849-1,503 (table above). An object formed after T_W can still be ejected or re-entered differently there, and later become a target. That case is unattributed and **fails closed** (none in 8 runs). The fallback is a ruling, not a wider W.
- **From S10/S14**, M17 ranking adds memory (scores, hysteresis). The key must then cover every object that M17's memory can read: the top challenger per side. The tenure clause covers incumbent retention, but other memory needs its own clause.
- **The rule can excuse a real selection defect** while a pre-T_W input is present. That happens on at most 1.27% of post-W bars in these runs. Full-run parity (G5 against the Python twins) and SUT-R cover that exposure; T5 does not.
- **σ from "DOL Price"** treats two different targets at the same price as one tenure. That is rare. It can widen or narrow the window by the tenure of a level that happens to sit at the same price.

## 8. Draft text for the ruling (to be applied by the lead / S9 fixer)

**ARCH §20.2 R-67** (draft)

- **Issue:** S9 milestone T5 fails the strict target rule by design:
  - ES 5m "DOL Price" btc 188 / 2,289;
  - "Swept DOL Price" btc 2,290;
  - limit 2·H = 120.
- **Causes:**
  - DOL §3.4 gives untraded levels no age cap;
  - the R-53 atrE fallback makes the later run eject at 15·A before bar 199;
  - the selection memory reads candidates that are never displayed.
- **Ruling:** targets follow T-ATTR (§2 above), with these parameters:
  - key = min formT of the displayed target and the best in-band candidate;
  - W = 199;
  - lag 1;
  - tenure;
  - cap 2%.

  D2 is strict with the seed bound N_A = 324. The tail ≥ 98% rule binds on all disagreements.
- **Reason:**
  - The three mechanisms are measured.
  - The rule passes 8 of 8 runs with 0 unattributed disagreements.
  - Each narrower variant fails one run.
  - Exposure is ≤ 1.27%.
- **Scope:** M04, M06, M17; S9, S14, S20; VP P6-S1 (DEV-50).

**VALIDATION_PLAN DEV-50** (draft, appended after DEV-49)

- **Title:** P6-S1: the 2·H rule for targets applies to unattributed disagreements (§3.4 as amended by DEV-3, DEV-49).
- **Old:** "For targets, disagreements vanish within 2·H bars: …"
- **New:**
  - For targets, the strict rule applies to unattributed disagreements, as attributed by ARCH §20.2 R-67 (T-ATTR).
  - Attributed target disagreements on later bars ≥ 199 must not exceed 2% of the compared bars.
  - The distance plot is attributed while the target price agrees and the later bar is < 324, or when its target disagreement is attributed.
  - Attributed disagreements are reported (count, bars_to_converge, episodes, longest, causes).
  - The same rule binds VP-R3, AC-5 and the milestone gate after S9, S14 and S20.
- **Reason:** ARCH §20.2 R-67.
- **Results seen: yes.** The S9 milestone T5 result on NQ 1h and ES 5m, and this analysis (`apex/APEX_TESTS/phase5/t5_analysis/attribution.md`, including GC 5m and BTC 1h probe runs of the S9 file), were seen before this entry.

**BUILD_PLAN line 37:** replace "Target plots keep the strict rule." with: "For target plots the 2·H rule applies to disagreements not attributed under ARCH §20.2 R-67 (VALIDATION_PLAN DEV-50); the distance plot uses its seed bound."

## 9. Files (`attribution/`)

| file | role |
|---|---|
| `probe_tpl.pine` | the 20-plot probe (target fields, nearest candidate, challenger, band and pool minima, post-start pool hashes, atr14) |
| `probe_keys.pine` | the zone A / zone B key probe (ES 5m skip 250) |
| `run_probe.sh` | runs skip 0 / 250 / 1000 of a scratch S9 copy with the probe (`PROBE_DIR`) |
| `attr_rule.py` | the proposed rule (the reference for the gate port) |
| `attr_table.py` | all runs and variants into `t5_attr_results.json` and `t5_attr_table.txt` |
| `attr_analyze.py` | the exploratory clause flags and the D2 readings |
| `attr_bars.py` | lists each disagreeing bar with both runs' target provenance |
| `atr_residue.py` | the ATR14 check and the atrE residue |
| `exposure.py` | how many bars the rule could excuse |

**To reproduce:**
1. `PROBE_DIR=<scratch> attribution/run_probe.sh NQ60 apex/validation/data/NQ_1h.csv.gz 60 NQ 1744034400000 1747976400000`.
2. Likewise ES5, with ES_5m, tf 5, and T0 values 1769003100000 / 1769411700000.
3. Then run `python -I attribution/attr_table.py <scratch>/runs out.json`.
