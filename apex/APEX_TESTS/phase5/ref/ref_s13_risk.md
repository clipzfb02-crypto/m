# ref_s13_risk · usage card (BUILD_PLAN S13 behavioural reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s13_risk.py`. It is a library and a CLI:
  - `compute` (default) runs M22 on the data lab with a surrogate pool stream (statistics and the report bullets);
  - `check EXPORT` is the S13 behavioural acceptance on a PineTS run (or a TradingView CSV) of the S13 script;
  - `unit` prints the 48 unit asserts (the card's N(24) assert, MATH EX-06…EX-10, the ARCH cost table).
- **Tests and twin:** `tests/test_ref_s13_risk.py` (52 tests, about 24 s including five PineTS runs: three of the twin,
  two mutated twins) and the Pine twin `tests/fixtures/s13_probe.pine` (41 plots, all with the export titles of §2.1).
- **For:**
  - the S13 step writer (BUILD_PLAN S13, M22 Risk Assessment; split S13a costs + stop + CRR | S13b breaks + events + ladder);
  - Phase 6 SUT-R (VALIDATION_PLAN §1.1): `risk_core`, `cost_model`, `cost_price`, `survival_vec`, `breaks_for_plan`
    and `event_flags` are pure functions with ARCH names (§8).
- **Written:** 2026-12-06 by the S13 test-support agent (BUILD_PLAN process rule 6); independently verified and
  amended the same day (§10); brought in line with the design rulings of 2026-12-06 (ARCH §20.2 R-26, R-27, R-42,
  R-43) the same day (§11).
- **Independence:** written only from these sources:
  - ARCH §11 (whole), §12.3 (order), §17.3 (Auto H), §17.5 / A-42 (thin window on CME only), A-21, §4.2 E0, and the
    design rulings §20.2 R-26, R-27, R-42, R-43 (2026-12-06);
  - MATH F-05, F-24, F-25, F-34, F-57, F-58, F-59, EX-06…EX-11, AI-1, AI-13 (F-24, F-58, F-59 as fixed by the rulings);
  - FEATURE_REGISTRY SES-04 and RSK-04 (as fixed by the rulings);
  - the BUILD_PLAN S13 card;
  - E12 C1-C5, A3, A5 and R10 (`e12lib.py`, `r10c_sym_stock_cl.json`, `r10c_sym_eurex.json`);
  - the Pine docs mirror (`ta.highest`, `ta.lowest`, `ta.atr`, `hour`, `timestamp`, `dayofweek`);
  - the shared layer (`refcommon.py`, `compare_pinets.py`) and the earlier references `ref_s5_structure.py` (F-08
    pivots), `ref_s6_sessions.py` (templates, break offsets, event parser), `ref_s10_prior.py` (race cross-check) and
    `ref_s11_cone.py` (EM_H);
  - `run_pinets.mjs` SYMBOL_PRESETS (the symbol fields M22 reads; a test compares them with node).

  It never reads `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.
- **Rule when documents differ:** ARCH wins over E12. The module docstring and §5 list each difference (E1-E8) and each
  choice ARCH leaves open (D1-D8, each a parameter).

## 1. What the S13 card compares, and what this reference supplies

The liquidity core (S7/S8) has no reference yet, so the check is **export-driven**: the script exports the target and
the structural stop it used on each side, and `check` recomputes everything downstream of them from the bars:
cost, thin window, ratios, break calendar, survival, events and the ladder. It also gates the stop geometry.

| S13 behavioural bullet | What the script exports | What `check` / `compute` does |
|---|---|---|
| CRR, RR and BE equal Python (E12 C1 formulas) on exported values, exact | §2.1 required plots | per-bar parity, floats 1e-9·max(1, \|ref\|), codes exact (§4) |
| unit assert: a = b = 2, σ1 = 0.625, k = 24 gives N ≈ 0.07 ± 0.02 | `PARITY S13 unitN24` (optional plot) | `unit` prints N(24) = 0.0706568; `check` compares the plot to it at 1e-9 |
| CME 1h at H = 60: share of bars with break term > 0.05 R, reported | `gapRUp/Dn` | `check` reports `P_gapR_gt_0.05_Up/Dn`; §6.4 records the lab values |
| POOR share at the structural stop on ES 1m/5m/15m/1h beside E12 C2's ranges, differences explained | `tradeCode*`, `crr*`, `stop*` | `check` reports, from the script's own exports, `stop_share_*`, `P_crr_ge_0.10_at_stop_*` (E12 C2's quantity) and `POOR_share_at_stop_*`; `compute` gives the surrogate-pool values, `e12_replication` and the explanation (§6.3) |
| an event fixture blocks the decision and entry bars exactly | ladder codes, run with the fixture in the script's event input | `check --events FILE` (rungs 2, 7, 8, 9); §6.5 |
| `--symbol EURUSD` yields INCOMPLETE; Manual costs use the percent fee | `cPx`, `costState`, codes | parity on the EURUSD runs (Auto and Manual); §6.6 |
| stock with root CL yields INCOMPLETE and 𝒞 = OTHER | same | parity with `--symbol-info r10c_sym_stock_cl.json`; §6.6 |
| BTC 1h Auto preset costs 12.5 bp BASE on every bar, including 16:00-18:00 ET | `cPx` | parity on BTC (no thin multiplier); §6.6 |
| NQ 5m: the 16:55 ET bar's CRR′ includes that day's halt with N = 1 | `crrP*`, `gapR*` | parity at 1e-9 (an exclusive boundary moves gapR by 0.02 on those bars); §6.7 |
| a CME 4h bar whose close falls inside the halt counts that halt with N = 1 (R-26) | `crrP*`, `gapR*` (run on `ES_4h`) | parity at 1e-9 (on ES 4h the pre-ruling B_s ≥ `time_close` reading moves the first break on 265 bars); `compute` reports `break_in_progress_bars`; §6.7 |
| a futures symbol with no session template (the EUREX fixture) yields INCOMPLETE "gap risk unknown" with CRR′ na (R-42) | codes, `crrP*` (run with `--symbol-info r10c_sym_eurex.json`) | parity: CRR′, CRR′_fix, gapR, L_real na and tradeCode 2 (reference rung 11) on every engine bar; §6.6 |
| parity with this reference after its D5 and break-boundary follow-ups (hashes re-run) | — | §11 (rulings follow-ups), §6.10 (output hashes) |
| G1-G6 | — | not this reference (gate scripts) |

## 2. What S13 must add to the Pine

### 2.1 The export contract (titles, units, na rules)

Every plot is per bar, on the decision bar t (the confirmed bar), `display = display.data_window` is enough. A title
must match exactly; a trailing layer tag after it (`"PARITY S13 crrUp [L2]"`) is also accepted. A CSV export may use the
canonical name as the column header. Prices are in chart price units; ratios are plain numbers (R or fraction).

| Canonical name | Title(s) accepted | Units | Req. | Compared | na when |
|---|---|---|---|---|---|
| `tgtUp`, `tgtDn` | `PARITY S13 tgtUp` / `Dn`, or `Target ▲ price [L1]` / `Target ▼ price [L1]` | price | yes | input (side gate) | no target on that side |
| `stopUp`, `stopDn` | `PARITY S13 stopUp` / `Dn` | price | yes | input + geometry gate | no pool with b in [0.5, 8] |
| `atr14` | `PARITY S13 atr14` or `PARITY S3 atr14` | price | no (recommended) | used as A | non-engine bar |
| `EM_H` | `PARITY S13 EM_H` or `PARITY S11 EM_H [L2]` | price | no (**strongly** recommended) | used for cmrH | EM_H unavailable |
| `cPx` | `PARITY S13 cPx` | price, round trip | yes | float | costState = INCOMPLETE |
| `costState` | `PARITY S13 costState` | 0 INCOMPLETE / 1 ESTIMATED / 2 MANUAL | no | exact | never on an engine bar |
| `cmrH` | `PARITY S13 cmrH` | ratio c/EM_H | yes | float | cPx or EM_H na |
| `cmr`, `cmrUp`, `cmrDn` | `PARITY S13 cmr…` | ratio (= cmrH, side-free) | no | float | as cmrH |
| `unitN24` | `PARITY S13 unitN24` | N(24; 2, 2) | no | float | non-engine bar |
| `crrUp`, `crrDn` | `PARITY S13 crrUp` / `Dn` | c/S | yes | float | no cost or no stop |
| `crrPUp`, `crrPDn` | `PARITY S13 crrPUp` / `Dn` | CRR′ = CRR + gapR | yes | float | no cost, stop or target; unknown template (R-42). Otherwise required on every engine bar (R-43 D7, §2.5) |
| `gapRUp`, `gapRDn` | `PARITY S13 gapRUp` / `Dn` | R, Σ N(k_j)·g_j | yes | float | no stop or target; unknown template (R-42). Computed with cost INCOMPLETE too (R-43 D8) |
| `rrGUp`, `rrGDn` | `PARITY S13 rrGUp` / `Dn` | D/S | yes | float | no stop or target (cost-free) |
| `rrNUp`, `rrNDn` | `PARITY S13 rrNUp` / `Dn` | (D − c)/(S + c) | yes | float | no cost, stop or target |
| `beUp`, `beDn` | `PARITY S13 beUp` / `Dn` | (1 + CRR)/(1 + D/S) | yes | float | as rrN |
| `crrPfixUp`, `crrPfixDn` | `PARITY S13 crrPfixUp` / `Dn` | (c + S·gapR)/(1.9·A) | no | float | as crrP |
| `dragUp`, `dragDn` | `PARITY S13 dragUp` / `Dn` | −CRR (O7 unit R = S) | no | float | as crr |
| `lRealUp`, `lRealDn` | `PARITY S13 lRealUp` / `Dn` | 1 + CRR + gapR (= 1 + CRR′) | no | float | as crrP |
| `tradeCodeUp`, `tradeCodeDn` | `PARITY S13 tradeCodeUp` / `Dn` | 100·tradeState + reason N | yes (†) | exact | never on an engine bar |
| `tradeStateUp/Dn`, `tradeReasonUp/Dn` | `PARITY S13 tradeState…`, `…tradeReason…` | 0 INCOMPLETE / 1 POOR / 2 MARGINAL / 3 OK; N | (†) | exact | never on an engine bar |
| `tradeRungUp/Dn`, `tradeBitsUp/Dn` | `PARITY S13 tradeRung…`, `…tradeBits…` | rung 0-11; bit (rung − 1) per failing rung (rung 11: bit 10, 1024) | no | exact | never on an engine bar |

(†) either `tradeCodeUp/Dn`, or both `tradeStateUp/Dn` and `tradeReasonUp/Dn`.

- **Warm-up and the engine gate:** a bar is an engine bar iff open, high, low, close and time are finite and
  `ta.atr(14) > 0` (S9 data_ok). That is bar 13 onwards on every lab file (BTC_1h: bar 15). Plot **na** on every
  non-engine bar (`f_e(x) => eng ? x : na` in the twin). `check` masks non-engine bars on both sides, so their values
  are never compared; there is no other warm-up.
- **Reason codes (ARCH §11.3 / MATH F-59), worst first:**

  | Rung | Condition (decision bar t, side σ) | tradeState | Reason N |
  |---|---|---|---|
  | 1 | no cost model | INCOMPLETE 0 | 2 |
  | 11 | no session template ("gap risk unknown: no session template"; ARCH §11.3 rung 1, second text; §20.2 R-42). Ordered directly after rung 1 and numbered 11 so that rungs 1-10 keep their codes | INCOMPLETE 0 | 2 |
  | 2 | the POOR part [e − pre, e + 15 min) of a tier-A window touches the decision bar [t, tc) or the entry bar [tc, tc + Δ) | POOR 1 | 4 |
  | 3 | gate ≥ 0.10 (gate = CRR′ for Risk-based sizing, CRR′_fix for Fixed contracts) | POOR 1 | 13 |
  | 4 | no structural stop | INCOMPLETE 0 | 12 |
  | 5 | no target | INCOMPLETE 0 | 9 |
  | 6 | 0.05 ≤ gate < 0.10 | MARGINAL 2 | 14 |
  | 7 | a tier-B window touches the decision or entry bar | MARGINAL 2 | 14 |
  | 8 | the rest of a tier-A window touches the decision or entry bar | MARGINAL 2 | 4 |
  | 9 | a registered event e in (tc, tc + H·Δ] | MARGINAL 2 | 14 |
  | 10 | CMR_H > 0.10 | MARGINAL 2 | 8 |
  | 0 | none | OK 3 | 0 |

  Comparisons on na are false (a na gate fails neither rung 3 nor rung 6; a na CMR_H fails no rung), as in Pine.
  Rungs 1 and 11 give the same tradeCode (2), so a script that exports only tradeCode or tradeState + tradeReason
  need not tell them apart; a script that exports tradeRung must use 11 for the template rung (or not export it).

### 2.2 The formulas (`tests/fixtures/s13_probe.pine` is a complete, running twin without events)

- **Cost c (round trip, price units), ARCH §11.1:**
  - futures preset (`syminfo.type == "futures"` and `syminfo.root` in ES, MES, NQ, MNQ, YM, RTY, GC, CL), ESTIMATED:
    c_ticks = s_RT·m + 2ε·m + 2F/TV, TV = `syminfo.mintick * syminfo.pointvalue`, c = c_ticks · mintick.

    | Root | s_RT (ticks) | ε (ticks/side) | F (cash/side) | BASE ticks | ARCH table |
    |---|---|---|---|---|---|
    | ES | 1.0 | 0.5 | 2.88 | 2.4608 | 2.46 |
    | MES | 1.0 | 0.5 | 0.91 | 3.456 | 3.46 |
    | NQ | 1.5 | 0.5 | 2.88 | 3.652 | 3.65 |
    | MNQ | 1.5 | 0.5 | 0.91 | 6.14 | 6.14 |
    | YM | 1.0 | 0.5 | 2.88 | 3.152 | 3.15 |
    | RTY | 1.25 | 0.5 | 2.88 | 3.402 | 3.40 |
    | GC | 1.5 | 0.5 | 3.15 | 3.13 | 3.13 |
    | CL | 1.0 | 0.5 | 3.00 | 2.60 | 2.60 |

    Scenarios (E12 C3): LOW = 2F/TV; BASE as above; STRESS = 2·s_RT + 2·1.5 + 2F/TV.
    **If the script hard-codes ARCH's 2-dp table instead of the components, pass `"preset_form": "rounded"`** (the two
    differ by up to 0.006 ticks, far above the 1e-9 tolerance).
  - crypto preset (`syminfo.type == "crypto"`), ESTIMATED: c = close · bp / 1e4, bp = 10 / 12.5 / 17 (LOW / BASE / STRESS).
    No thin multiplier.
  - Manual, MANUAL (scenario ignored): futures c = (s·m + 2ε·m + 2F/TV)·mintick; any other type
    c = (s·m + 2ε·m)·mintick + 2·pct/100·close (pct = percent of price per side; the cash fee is never divided by TV
    off futures).
  - anything else: INCOMPLETE, c = na. mintick or TV na / ≤ 0 is INCOMPLETE too.
  - thin multiplier m = 1.5 iff the symbol is a CME future (type futures and prefix starting CME, CBOT, COMEX or NYMEX:
    S6 `isCmeFut`) and the decision bar's **open** time is in [16:00, 18:00) America/New_York; else 1.
- **Structural stop I (input to `check`):** the nearest opposite-side pool with b = |C − I|/A ≥ 0.5, accepted iff
  b ≤ 8; a nearer pool inside 0.5 ATR is skipped; none gives na. No 1.5-ATR fallback.
- **Ratios:** S = |C − I|, D = |T − C|, a = D/A, b = S/A; CRR = c/S; RR_g = D/S; RR_n = (D − c)/(S + c);
  BE = (1 + CRR)/(1 + D/S); drag = −CRR; CRR′ = CRR + gapR; CRR′_fix = (c + S·gapR)/(1.9·A); L_real = 1 + CRR + gapR;
  CMR = CMR_H = c/EM_H.
- **Survival (MATH F-34 v2 `f_raceH`, μ = 0, σ1 = 0.625):** N(k) = max(0, 1 − Π(a, b; k) − Π(b, a; k)) with
  Π = clamp(b/L − Σ_{n=1..n_T} (2/(nπ))·(−1)^{n+1}·sin(nπb/L)·exp(−½(nπσ1/L)²·k), 0, b/L), L = a + b,
  n_T = 400 if L/(πσ1)·√(80/k) ≥ 400 else max(12, ceil(…)); a ≤ 0 gives Π = 1, b ≤ 0 gives Π = 0; **k ≤ 0 gives N = 1
  exactly** (a break before the entry bar). Twin lines 216-239.
- **Breaks (MATH F-24, F-58):** the template's breaks (S6 `break_offsets`: CME halts Mon-Thu 17:00-18:00 ET and the
  weekend; FX and EQUITY as S6; CRYPTO none). A break [B_s, B_e) belongs to the plan iff **B_e ≥ `time_close`_t** and
  it starts inside the horizon, so a break in progress at the decision bar's close (B_s < `time_close` ≤ B_e: the CME
  4h 14:00 ET bar closing at the 18:00 reopen) counts with k = 0, N = 1 (ARCH §20.2 R-26; S6 `ahead_rule` "end").
  k_FAST = ceil((TT(B_s) − TT(time_close_t))/Δ) in trading time (R-27; S6 `k_rule` "trading").
  - BALANCED (default): breaks with k_FAST ≤ H kept, k = max(0, k_FAST − 1);
  - FAST: breaks with 0 ≤ k_FAST ≤ H − 1 kept, k = k_FAST.

  g: HALT 0.02, WEEKEND 0.225, OVERNIGHT 0.33 R; at most 3 terms, in time order; terms with N < 0.005 dropped.
  Unknown template (ARCH §20.2 R-42): gapR, CRR′, CRR′_fix and L_real na, tradeState INCOMPLETE N2 "gap risk unknown:
  no session template" (rung 11); CRR, RR, BE and drag stay readouts. (The reference's first reading, CRR′ = CRR, is
  withdrawn; `no_template` "crr" keeps it for triage.)
- **Events (MATH F-25):** the event list in `YYYY-MM-DD HH:MM T` lines, New York time, T in A-FOMC / A / B (S6 parser;
  unknown tiers rejected). Windows [e − pre, e + post): A-FOMC 5/120, A 5/45, B 2/15 min.

### 2.3 Inputs and the matching `--params`

`--inputs` keys for `run_pinets.mjs` are the Pine **variable names** of YOUR inputs. The reference's parameters must
equal the script's for the same run.

| Script input (BUILD_PLAN S13) | `--params` key | Reference default |
|---|---|---|
| Mode (BALANCED / FAST) | `mode` | `"BALANCED"` |
| Horizon (Auto = 60, 20 on 15-30m) | `H` | `null` (Auto) |
| Sizing basis (Risk-based / Fixed contracts) | `sizing` (`"risk"` / `"fixed"`) | `"risk"` |
| Cost source (Auto preset / Manual) | `cost_source` (`"preset"` / `"manual"`) | `"preset"` |
| Scenario (LOW / BASE / STRESS) | `scenario` | `"BASE"` |
| Scenario also applied to Manual costs (as the E12 R10 sketch does) | `manual_scenario` (`"apply"`) | `"ignore"` (D2) |
| Spread (ticks RT), slippage (ticks/side), fee (cash/side), percent fee (% of price/side) | `manual` `{"spread", "slip", "fee", "pct"}` | 1.0, 0.5, 2.88, 0.0 |
| Thin multiplier | `thin_mult` | 1.5 |
| Event list (text area) | `--events FILE` | none |
| a no-target rule other than na (D4) | `no_target` (`"limit"` / `"crr"`) | `"na"` (R-43 D4) |
| (triage only) the withdrawn no-template reading CRR′ = CRR (D5) | `no_template` (`"crr"`) | `"incomplete"` (R-42) |
| (triage only) the withdrawn lazy survival term, na accepted where the ladder does not need it (D7) | `surv_rule` (`"ladder"`) | `"every_bar"` (R-43 D7) |

### 2.4 Harness facts found by running the twin

1. PineTS stores every series value rounded to 10 decimals, so a gate that sits on 0.05 / 0.10 (to 1e-9) can land on
   either side in a correct script (the BTC 1h twin run has 4 such bars). `check` does not compare the codes on bars
   where the gate is within 1e-9 of 0.05 / 0.10, CMR_H within 1e-9 of 0.10 or an N_j within 1e-9 of 0.005, and reports
   them as `edge_ties` (BTC twin: 1 Up, 3 Dn bars; every other run 0).
2. `float k1 = na, float ty1 = na` on one line does not compile; declare each on its own line.
3. `syminfo.prefix` for the presets: NQ, ES, MES, MNQ, RTY `CME_MINI`; YM `CBOT_MINI`; GC `COMEX`; CL `NYMEX`;
   BTC `BINANCE` (type crypto); EURUSD `FX` (type forex). The stock-CL file sets type `stock`, root `CL`.
4. `check` reads `--symbol` from the run's `meta.symbol` for the presets; a `--symbol-info` run must pass the same
   file to `check`.

### 2.5 What the reference cannot see (static checks)

- **That the stop is the nearest pool.** `check` gates only the geometry (I beyond C, 0.5 ≤ b ≤ 8, T beyond C on its
  side). Nearest-pool selection belongs to the liquidity-core references (S7/S8).
- **The 1.5-ATR fallback is gone:** grep the M22 code for `1.5 * atr` / `f_invalidation` (BUILD_PLAN S13).
- **The survival term on every engine bar (ARCH §20.2 R-43 D7; ARCH §11.2 and §12.3, MATH F-58, REG RSK-04 as
  corrected):** it is computed wherever its inputs exist, because data-window plot 12 and the placebo permission
  (R-48 `f_crrP`) need CRR′ on every bar. `survNeed` = 1 on an engine bar and side iff a stop, a target (`no_target`
  "na") and a session template exist; there gapR is required, and CRR′, CRR′_fix and L_real are required wherever the
  cost model also exists (gapR is cost-free, R-43 D8). `check` accepts **no** script na where the reference has a
  value: not on tier-A POOR bars (rung 2), not on cost-INCOMPLETE bars (gapR), not on CMR_H > 0.10 (N8) bars, not on
  the non-leading side. Before the ruling the contract was ARCH §11.2's "computed only when every earlier check
  passed", and `check` accepted a na where the ladder did not need the term (no cost model or a tier-A POOR part);
  `surv_rule` "ladder" keeps that allowance for triage only. (`TestCheck.test_survival_na_contract`.)
- **The inputs exist** with the BUILD_PLAN titles (cost source, scenario, spread, slippage, fees, percent fee, thin
  multiplier, sizing basis).

## 3. Commands

Run from the repository root. `out/` directories are git-ignored.

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data
RP=apex/validation/pine/run_pinets.mjs; S=apex/APEX_ULTIMATE.pine
SI=apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_stock_cl.json
EU=apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_eurex.json

# 1. PineTS runs of the S13 script (default inputs: Auto preset, BASE, Risk-based, BALANCED, Auto H)
node $RP --script $S --data $D/NQ_1h.csv.gz  --tf 60 --symbol NQ  --out $P5/out/S13_NQ60.json
node $RP --script $S --data $D/NQ_5m.csv.gz  --tf 5  --symbol NQ  --bars 8000 --out $P5/out/S13_NQ5.json     # 16:55 halt
node $RP --script $S --data $D/ES_1m.csv.gz  --tf 1  --symbol ES  --out $P5/out/S13_ES1.json       # POOR share (long run)
node $RP --script $S --data $D/ES_5m.csv.gz  --tf 5  --symbol ES  --bars 8000 --out $P5/out/S13_ES5.json
node $RP --script $S --data $D/ES_15m.csv.gz --tf 15 --symbol ES  --out $P5/out/S13_ES15.json      # POOR share
node $RP --script $S --data $D/ES_1h.csv.gz  --tf 60 --symbol ES  --out $P5/out/S13_ES60.json
node $RP --script $S --data $D/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --out $P5/out/S13_BTC60.json   # 12.5 bp
node $RP --script $S --data $D/EURUSD_1H_1h.csv.gz --tf 60 --symbol EURUSD --out $P5/out/S13_EUR60.json      # INCOMPLETE
node $RP --script $S --data $D/CL_1h.csv.gz  --tf 60 --symbol-info $SI --out $P5/out/S13_CLstock60.json      # OTHER
node $RP --script $S --data $D/ES_4h.csv.gz  --tf 240 --symbol ES --out $P5/out/S13_ES240.json               # R-26 halt in progress
#    inputs (keys = YOUR variable names; values in YOUR option strings):
node $RP --script $S --data $D/ES_1h.csv.gz  --tf 60 --symbol-info $EU \
     --inputs '{"<costSourceVar>": "Manual"}' --out $P5/out/S13_EUREX60_man.json                               # R-42 no template
node $RP --script $S --data $D/EURUSD_1H_1h.csv.gz --tf 60 --symbol EURUSD \
     --inputs '{"<costSourceVar>": "Manual", "<pctFeeVar>": 0.002}' --out $P5/out/S13_EUR60_man.json
node $RP --script $S --data $D/ES_15m.csv.gz --tf 15 --symbol ES \
     --inputs '{"<modeVar>": "FAST", "<sizingVar>": "Fixed contracts", "<scenarioVar>": "STRESS"}' --out $P5/out/S13_ES15_fast.json
$PY -c "import json;print(json.dumps({'<eventVar>': open('$R/tests/fixtures/s6_events3.txt').read()}))" > $P5/out/s13_ev3.inputs.json
node $RP --script $S --data $D/NQ_5m.csv.gz --tf 5 --symbol NQ --inputs $P5/out/s13_ev3.inputs.json --out $P5/out/S13_NQ5_ev3.json

# 2. the behavioural acceptance, one per run (exit 0 PASS, 1 FAIL, 2 cannot check). Data, bars, skip, TF and
#    symbol come from the run's meta. --summary writes the report numbers (state shares, P(gapR > 0.05), edge ties).
$PY $R/ref_s13_risk.py check $P5/out/S13_NQ60.json  --summary $P5/out/S13_chk_NQ60.json
$PY $R/ref_s13_risk.py check $P5/out/S13_NQ5.json   --summary $P5/out/S13_chk_NQ5.json
for t in 1 5 15 60; do $PY $R/ref_s13_risk.py check $P5/out/S13_ES$t.json --summary $P5/out/S13_chk_ES$t.json; done
#    ES 1m/5m/15m/1h: the "[report] at the exported stop" line (P(CRR >= 0.10 | stop), POOR share at stop) is the
#    S13 POOR-share bullet; put it beside E12 C2's 51-80% / 22-49% / 10-27% / 2-14% and section 6.3. A --bars run
#    covers only that span, so state the span when quoting it.
$PY $R/ref_s13_risk.py check $P5/out/S13_BTC60.json
$PY $R/ref_s13_risk.py check $P5/out/S13_EUR60.json
$PY $R/ref_s13_risk.py check $P5/out/S13_CLstock60.json --symbol-info $SI
$PY $R/ref_s13_risk.py check $P5/out/S13_EUR60_man.json --params '{"cost_source": "manual", "manual": {"pct": 0.002}}'
$PY $R/ref_s13_risk.py check $P5/out/S13_ES15_fast.json --params '{"mode": "FAST", "sizing": "fixed", "scenario": "STRESS"}'
$PY $R/ref_s13_risk.py check $P5/out/S13_NQ5_ev3.json --events $R/tests/fixtures/s6_events3.txt
$PY $R/ref_s13_risk.py check $P5/out/S13_ES240.json                                       # R-26 (in-progress halt, k = 0)
$PY $R/ref_s13_risk.py check $P5/out/S13_EUREX60_man.json --symbol-info $EU --params '{"cost_source": "manual"}'  # R-42
#    options: --params '{"preset_form": "rounded"}' (ARCH 2-dp preset table), '{"H": 20}' (a fixed Horizon input),
#    '{"compare": "tv9"}' (a TradingView CSV export: 9-digit operator rounding), --out FILE (the masked reference CSV),
#    --show N (mismatch lines per column). Without an EM_H plot the reference computes EM_H with ref_s11_cone.

# 3. the reference alone on the lab (what section 6 records; each writes out/ref_s13_<data>_<sym>.csv.gz + sidecars)
for d in ES_1m ES_5m ES_15m ES_1h NQ_1h YM_1h RTY_1h GC_1h CL_1h NQ_5m ES_4h; do $PY $R/ref_s13_risk.py --data $d; done
$PY $R/ref_s13_risk.py --data NQ_5m --events $R/tests/fixtures/s6_events3.txt --out $R/out/ref_s13_NQ_5m_events.csv.gz
$PY $R/ref_s13_risk.py --data BTC_1h --bars 8000
$PY $R/ref_s13_risk.py --data EURUSD_1H_1h --symbol EURUSD
$PY $R/ref_s13_risk.py --data EURUSD_1H_1h --symbol EURUSD --params '{"cost_source":"manual","manual":{"pct":0.002}}' \
     --out $R/out/ref_s13_EURUSD_manual.csv.gz
$PY $R/ref_s13_risk.py --data CL_1h --symbol-info $SI
$PY $R/ref_s13_risk.py --data ES_5m --params '{"mode":"FAST"}' --out $R/out/ref_s13_ES_5m_fast.csv.gz
$PY $R/ref_s13_risk.py --data ES_1h --symbol-info $EU --params '{"cost_source":"manual"}' \
     --out $R/out/ref_s13_ES_1h_eurex_manual.csv.gz                                     # R-42: INCOMPLETE rung 11
#    add --summary FILE to keep the printed summary; --params '{"pools": "extremes", "em_source": "fallback"}' is the twin's world

# 4. unit asserts (48) and self-tests (52)
$PY $R/ref_s13_risk.py unit
$PY $R/tests/test_ref_s13_risk.py

# 5. the twin end to end (what section 6.8 records; the other rows follow the same pattern, inputs as in section 6.8)
node $RP --script $R/tests/fixtures/s13_probe.pine --data $D/NQ_5m.csv.gz --tf 5 --symbol NQ --bars 3000 --out $R/out/s13probe_NQ5.json
$PY $R/ref_s13_risk.py check $R/out/s13probe_NQ5.json
node $RP --script $R/tests/fixtures/s13_probe.pine --data $D/ES_1h.csv.gz --tf 60 --symbol-info $EU --bars 2500 \
     --inputs '{"iSrc": "Manual"}' --out $R/out/s13probe_ES60_eurex_manual.json
$PY $R/ref_s13_risk.py check $R/out/s13probe_ES60_eurex_manual.json --symbol-info $EU --params '{"cost_source": "manual"}'
node $RP --script $R/tests/fixtures/s13_probe.pine --data $D/ES_4h.csv.gz --tf 240 --symbol ES --out $R/out/s13probe_ES240.json
$PY $R/ref_s13_risk.py check $R/out/s13probe_ES240.json
```

## 4. Tolerances and gates

| Gate | Rule | Fails when |
|---|---|---|
| stop geometry | every exported stop on an engine bar lies beyond C on its side with 0.5 − 1e-9 ≤ b ≤ 8 + 8e-9; every target lies beyond C on its side | any bar breaks it (`stop_geometry` in the summary names the first bars) |
| per-bar parity (`compare_pinets.compare`) | floats: \|pine − ref\| ≤ 1e-9·max(1, \|ref\|); codes (`costState`, `tradeCode/State/Reason/Rung/Bits`): exact; na must meet na | any value or na mismatch on a compared bar |

Bars and values not compared (each one is counted in the output):
- non-engine bars (both sides masked);
- nothing else for the survival columns: CRR′, gapR, CRR′_fix and L_real are compared wherever the reference has a
  value (ARCH §20.2 R-43 D7, §2.5). Only `--params '{"surv_rule": "ladder"}'` (the withdrawn contract, triage) skips
  a script na where the ladder did not need the term (`survival_na_accepted` in the reference sidecar);
- edge ties (§2.4 item 1): codes on bars with the gate within 1e-9 of 0.05 / 0.10, CMR_H within 1e-9 of 0.10 or an
  N_j within 1e-9 of 0.005; the survival columns too on an N_j tie (`edge_ties`).

Report-only bullets (no threshold): P(gapR > 0.05) on CME 1h, the POOR share and P(CRR ≥ 0.10) at the exported stop
beside E12 C2, the state shares.
Exit codes: 0 all gates pass, 1 a gate fails, 2 cannot check (a required plot is missing, the data selection differs
from the run, a non-preset symbol without `--symbol-info`).

## 5. Known differences (each one named, so it can be triaged)

**E12 versus ARCH (ARCH wins; each is an E12 R10 / red-team finding ARCH adopted):**

| ID | E12 | ARCH (the reference) |
|---|---|---|
| E1 | thin m = 1.5 on every symbol (BTC 13.75 bp) | CME futures only (A-42) |
| E2 | presets keyed on the root alone (NYSE:CL got CL futures costs) | `syminfo.type == "futures"` required |
| E3 | Manual divided the cash fee by TV for every type (EURUSD 5.76 price units) | percent fee off futures |
| E4 | stop = most recent of the last 10 p = 3 swings beyond C, minus max(2 ticks, 0.10 A), any b | nearest opposite pool with b in [0.5, 8], no buffer, no fallback; E12's stop is kept only as the `e12_replication` statistic |
| E5 | drag in the unit R = S + c (−CRR/(1 + CRR)) | −CRR in the O7 unit; gap risk separate (gapR) |
| E6 | a break in the horizon makes the bar MARGINAL; unweighted sum; `>`-exclusive boundary (missed 16:55) | survival-weighted gapR; the boundary at the decision bar's close is inclusive (k = 0, N = 1), and a break in progress at that close also counts with k = 0 (B_e ≥ `time_close`, ARCH §20.2 R-26) |
| E7 | CMR bands 0.07 / 0.135 | CMR is a readout; fixed sizing gates CRR′_fix on the CRR bands; CMR_H > 0.10 is MARGINAL |
| E8 | unknown tiers and malformed event lines read as tier A | rejected and counted |

**Choices ARCH left open (each a parameter; defaults in bold).** All eight are now ruled (ARCH §20.2 R-42, R-43;
2026-12-06): D1-D4, D6 and D8 confirm the defaults, D5 and D7 changed them (the withdrawn readings stay as triage
values).

| ID | Parameter | Values |
|---|---|---|
| D1 | `preset_form` | **`"components"`** (E12 A3 inputs; ES BASE 2.4608 ticks) or `"rounded"` (ARCH 2-dp table; LOW / STRESS rounded to 2 dp) |
| D2 | `manual_scenario` | **`"ignore"`** (Manual costs as entered) or `"apply"` (E12 C3 scenario on the Manual spread and slippage, as E12's R10 Pine sketch: LOW 0, STRESS 2s + 2·1.5 ticks; the fee term unchanged). Before the 2026-12-06 verification this row said "ignored" with no switch |
| D3 | `mode` | **BALANCED** (entry t + 2: k_FAST ≤ H kept, k = max(0, k_FAST − 1)) or FAST (entry t + 1). Events use the decision bar, the entry bar t + 1 and (tc, tc + H·Δ] in both modes |
| D4 | `no_target` | **`"na"`** (INCOMPLETE N9; a, rrG, rrN, be, gapR, crrP, crrPfix, lReal na), `"limit"` (one-barrier N = 2Φ(b/(σ1√k)) − 1), `"crr"` (gap terms 0). Consequence: under `"na"` a side with a stop but no target is INCOMPLETE N9 even when its cost part alone (CRR, or c/(1.9·A) under Fixed contracts) is ≥ 0.10, a lower bound of the gate; a script that decides rung 3 from that bound (POOR N13) matches `"crr"`. The independent verification found exactly this split on 17 / 15 NQ 5m bars under Fixed contracts + STRESS |
| D5 | `no_template` | **`"incomplete"`** (R-42: CRR′, CRR′_fix, gapR and L_real na, gapKnown = 0, tradeState INCOMPLETE N2 "gap risk unknown: no session template", rung 11 directly after rung 1; CRR a readout) or `"crr"` (withdrawn first reading, triage only: crrP = crr, crrPfix = (c + S·0)/(1.9·A), lReal = 1 + crr, gapR na, no rung 11) |
| D6 | `manual_pct_rule` | **`"per_side"`** (c adds 2·pct/100·C) or `"round_trip"` (pct/100·C) |
| D7 | `surv_rule` | **`"every_bar"`** (R-43 D7: the survival term on every engine bar where its inputs exist; `survNeed` = 1 there; `check` accepts no script na where the reference has a value) or `"ladder"` (withdrawn, triage only: `survNeed` = 1 only where the ladder needs the term, and `check` accepts the script's na on survNeed = 0 bars) |
| D8 | cost INCOMPLETE | c, CRR, RR_n, BE, CRR′, CRR′_fix, L_real, CMR na; **RR_g and gapR (cost-free) still computed** |

**Reference versus the lab (compute mode only):** the target and stop come from a surrogate pool stream (`pools`
`"pivots"`: F-08 p = 3 pivots, untaken, taken when the high trades above / the low below, cap 100, target a in
[0.25, 6]; or `"extremes"`: `ta.highest/lowest(L)[1]` for L = 10, 30, 90, 270, the twin's world). The statistics in §6
are therefore those of a plausible pool set, not of the S7/S8 pools. `check` never uses the surrogate.


### Design rulings that fix the governing setting (ARCH §20.2, 2026-12-06)

| Ruling | Governing setting |
|---|---|
| **R-43 D1** | **`preset_form` "components"** (EX-08 = their 2-dp rounding) |
| **R-43 D2** | `manual_scenario` "ignore" |
| **R-43 D3** | BALANCED k = max(0, k_FAST − 1) |
| **R-43 D4** | `no_target` "na" (INCOMPLETE N9) |
| **R-42 D5 (changed)** | unknown template → **tradeState INCOMPLETE** "gap risk unknown: no session template" (N2), **CRR′, CRR′_fix and gapR na**, CRR still a readout (ARCH §11.3 rung 1 now has it). The reference's crrP = crr is withdrawn |
| **R-43 D6** | `manual_pct_rule` "per_side" |
| **R-43 D7** | the survival term on every engine bar where its inputs exist (MATH F-58 and ARCH §11.2, §12.3 corrected) |
| **R-43 D8** | RR_g and gapR computed with cost INCOMPLETE |
| **R-26** break boundary | `break_offsets` with `ahead_rule` "end" (a break in progress at the decision close counts with k = 0) |
| **R-27** k_b | trading time (`break_offsets` `k_rule` "trading", already the reference's reading) |

Code follow-ups: `ref_s13_risk.py` D5 → INCOMPLETE with crrP, crrPfix and gapR na; re-run the section 6 hashes after the `ref_s6_sessions` default changes. **Done 2026-12-06 (§11):** D5 → `no_template` "incomplete" (rung 11), D7 → `surv_rule` "every_bar", section 6 re-run after `ref_s6_sessions` a9f695a (numbers unchanged, output hashes in §6.10).

## 6. Recorded runs (2026-12-06; PineTS 0.13.1, node v22.23.5; script SHA-256 in §9)

**Rulings 2026-12-06 (R-26, R-27, R-42, R-43):** every run below was re-run after `ref_s6_sessions` a9f695a (R-26
`ahead_rule` "end" default) and this reference's own follow-ups (§11). Every recorded number is unchanged: the
original runs had used S6's first `be ≥ time_close` reading, which R-26 adopts. The output CSVs are byte-identical
except NQ 5m with events, EURUSD Auto and CL as a stock, where only the `survNeed` column changed (R-43 D7) (§6.10).
New rows: ES 4h (R-26) and a EUREX future (R-42).

### 6.1 Inputs

| Data | Rows used | SHA-256 |
|---|---|---|
| `ES_1m.csv.gz` | 83,924 | 209a79b3cea38a26a1424b3d35e63ae1a136a9861446ca71707ba8e7c5d4aa1f |
| `ES_5m.csv.gz` | 16,786 | f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c |
| `ES_15m.csv.gz` | 5,596 | f11fae9fd43d859d8208524305b7f85ed8b362965fe6f36f5db101b822a19361 |
| `ES_1h.csv.gz` | 6,270 | fd429eb86a1b5dac8ca2f81008aa9f4b93adf25345b05c9f5cc440fe52fbbc21 |
| `ES_4h.csv.gz` | 1,637 | 8e72f9547c76299b610404a9905d7f787d0734a225e30f569fa7b19128a56aa6 |
| `NQ_5m.csv.gz` | 16,787 | 7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5 |
| `NQ_1h.csv.gz` | 6,271 | d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 |
| `YM_1h.csv.gz` | 1,400 | fa0bd3cab1b08d7e54eaea436089c792e50e0f30777ad8f47958da35bbde82e3 |
| `RTY_1h.csv.gz` | 1,400 | d1334d89ae0e73533d2b2f4eb4f451fbba2696bc69f54a070f9fc2d71eb138f5 |
| `GC_1h.csv.gz` | 1,087 | 1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce |
| `CL_1h.csv.gz` | 4,520 | eee0ca8720e89f8f1e7efdab1ea8aabb1384818b14de26e18ed295b96e78abff |
| `BTC_1h.csv.gz` (`--bars 8000`) | 8,000 | 3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f |
| `EURUSD_1H_1h.csv.gz` | 5,000 | 5aec04f880616aa2901c6629718ef30573ba0913c2cffdc5df56a400f6acbc44 |
| `tests/fixtures/s6_events3.txt` | 3 events | 0808fcb23b94e0ca26bcbad32a1b821b57c7fdf94374034a197fd5fc67908938 |
| `r10c_sym_eurex.json` (symbol info: futures, prefix EUREX, root FDAX, mintick 0.5, pointvalue 25) | — | 0bd0f53a900ffac83227d5b6df13466c572f162a4f9c94df5b667fd302f0d301 |

All runs: default parameters (BALANCED, Risk-based, BASE, components, Auto H, EM_H from `ref_s11_cone`, `pools`
`"pivots"`; since the rulings also `no_template` "incomplete" and `surv_rule` "every_bar"), except where a row says
otherwise. First engine bar 13 (BTC 15). Each run takes 0.1-11 s of compute (ES 1m the longest).

### 6.2 Key statistics (`compute`, Up / Dn)

| Run | H | Cost (ticks or bp) | Stop share | P(CRR ≥ 0.10 \| stop) | POOR | MARGINAL | OK | P(gapR > 0.05) | CMR_H > 0.10 |
|---|---|---|---|---|---|---|---|---|---|
| ES 1m | 60 | 2.4608 t (thin 3.4608, 4.3% of bars) | 0.973 / 0.974 | 0.665 / 0.669 | 0.617 / 0.621 | 0.214 / 0.204 | 0.093 / 0.094 | 0.002 / 0.002 | 0.403 |
| ES 5m | 60 | 2.4608 t | 0.963 / 0.961 | 0.278 / 0.302 | 0.262 / 0.285 | 0.282 / 0.276 | 0.353 / 0.334 | 0.010 / 0.010 | 0.020 |
| ES 15m | 20 | 2.4608 t | 0.961 / 0.949 | 0.084 / 0.105 | 0.095 / 0.113 | 0.192 / 0.207 | 0.596 / 0.554 | 0.026 / 0.024 | 0.008 |
| ES 1h | 60 | 2.4608 t | 0.959 / 0.905 | 0.012 / 0.025 | 0.134 / 0.141 | 0.205 / 0.239 | 0.520 / 0.444 | 0.198 / 0.196 | 0 |
| ES 4h (R-26 row) | 60 | 2.4608 t | 0.964 / 0.810 | 0 / 0 | 0.296 / 0.314 | 0.198 / 0.208 | 0.304 / 0.244 | 0.499 / 0.512 | 0 |
| ES 5m FAST | 60 | 2.4608 t | as ES 5m | 0.278 / 0.302 | 0.261 / 0.285 | 0.282 / 0.276 | 0.353 / 0.335 | 0.010 / 0.009 | 0.020 |
| NQ 5m | 60 | 3.652 t (thin 4.902) | 0.964 / 0.967 | 0.018 / 0.024 | 0.025 / 0.030 | 0.102 / 0.119 | 0.782 / 0.754 | 0.011 / 0.011 | 0 |
| NQ 1h | 60 | 3.652 t | 0.958 / 0.906 | 0.000 / 0.000 | 0.108 / 0.106 | 0.088 / 0.093 | 0.659 / 0.626 | 0.210 / 0.213 | 0 |
| YM 1h | 60 | 3.152 t | 0.911 / 0.964 | 0 / 0 | 0.125 / 0.122 | 0.126 / 0.136 | 0.610 / 0.601 | 0.223 / 0.220 | 0 |
| RTY 1h | 60 | 3.402 t | 0.929 / 0.968 | 0 / 0.002 | 0.118 / 0.106 | 0.172 / 0.180 | 0.580 / 0.576 | 0.228 / 0.207 | 0 |
| GC 1h | 60 | 3.13 t | 0.973 / 0.920 | 0 / 0 | 0.088 / 0.083 | 0.089 / 0.085 | 0.719 / 0.695 | 0.181 / 0.175 | 0 |
| CL 1h | 60 | 2.60 t | 0.976 / 0.932 | 0.076 / 0.109 | 0.205 / 0.248 | 0.328 / 0.325 | 0.338 / 0.307 | 0.191 / 0.199 | 0 |
| BTC 1h (8000) | 60 | 12.5 bp on every bar | 0.819 / 0.859 | 0.345 / 0.474 | 0.229 / 0.301 | 0.215 / 0.191 | 0.249 / 0.173 | 0 / 0 | 0.139 |
| EURUSD 1h | 60 | INCOMPLETE | 0.983 / 0.928 | — | 0 | 0 | 0 (INCOMPLETE 1.000, N2) | 0.174 / 0.173 | — |
| EURUSD 1h Manual 0.002 % | 60 | 0.570 bp median (6.28-7.01 ticks) | as above | 0.007 / 0.015 | 0.124 / 0.130 | 0.187 / 0.201 | 0.594 / 0.556 | 0.174 / 0.173 | 0 |
| CL 1h as a stock (`--symbol-info`) | 60 | INCOMPLETE, class OTHER, template EQUITY | 0.976 / 0.932 | — | 0 | 0 | 0 (INCOMPLETE 1.000) | 0.997 / 0.998 | — |
| ES 1h as a EUREX future (`--symbol-info r10c_sym_eurex.json`, Manual; R-42 row) | 60 | MANUAL 2.4608 t, class OTHER, no template | 0.959 / 0.905 | 0.097 / 0.163 | 0 | 0 | 0 (INCOMPLETE 1.000, N2, rung 11) | — (gapR na) | 0 |

The CL-as-stock gapR is large because the CL futures bars run overnight while the EQUITY template puts an overnight
break in every plan (9-10 breaks per plan); it is a readout only, since the cost INCOMPLETE rung wins.

### 6.3 POOR share at the structural stop on ES, beside E12 C2

| ES | ARCH stop: P(CRR ≥ 0.10 \| stop) Up / Dn | POOR (gate CRR′) Up / Dn | E12 A5 stop, replicated here (pooled) | E12 C2 published | E12 C2 range | E12 stop restricted to b ≥ 0.5 (long) |
|---|---|---|---|---|---|---|
| 1m | 0.665 / 0.669 | 0.617 / 0.621 | 0.680 | 0.680 | 51-80% | 0.665 |
| 5m | 0.278 / 0.302 | 0.262 / 0.285 | 0.361 | 0.361 | 22-49% | 0.293 |
| 15m | 0.084 / 0.105 | 0.095 / 0.113 | 0.185 | 0.183 | 10-27% | 0.095 |
| 1h | 0.012 / 0.025 | 0.134 / 0.141 | 0.086 | 0.086 | 2-14% | 0.013 |

- The replication of E12's own stop reproduces E12 C2 to 0.003 on every TF, so the cost model and data agree.
- **The difference is the b ≥ 0.5 floor of ARCH's stop.** E12's buffered swing stop lies inside 0.5 ATR on 4-9% of
  bars, and at those bars CRR = c/(b·A) is large. Restricting E12's own stop to b ≥ 0.5 gives 0.665 / 0.293 / 0.095 /
  0.013, each inside the Up-Dn spread of the ARCH-stop values. Under ARCH, CRR ≤ 2c/A, so CRR ≥ 0.10 needs A ≤ 20c: true on 99.9% of ES
  1m bars, 97% of 5m, 74% of 15m and 40% of 1h. The share of E12's POOR bars that come from b < 0.5 grows with the TF
  (6% / 23% / 48% / 79%).
- The POOR share uses the gate CRR′ = CRR + gapR. On 1m-15m it is about the CRR share (the thin and gap terms add
  0.1-2%). On 1h the weekend term moves 12.8% of bars over 0.10, so POOR (0.134) exceeds the CRR share (0.012). That
  is the gap-risk readout working as ARCH §11.2 intends; E12 C2 counts CRR alone.
- Against E12 C2's ranges: 1m POOR 62% (inside 51-80%); 5m 26-29% (inside 22-49%); 15m 9.5-11% (at the bottom of
  10-27%); 1h CRR share 1.2-2.5% (at the bottom of 2-14%), POOR 13-14% with the gap term.

### 6.4 CME 1h at H = 60: the break term

| Symbol | P(gapR > 0.05) Up / Dn | share of those with a weekend term | P(gapR > 0.05) without a weekend in the plan | mean gapR | blanket rule |
|---|---|---|---|---|---|
| ES | 0.198 / 0.196 | 1.000 / 0.999 | 0.0000 / 0.0003 | 0.036 | blocks 100% (brkN 2 on 35%, 3 on 65%) |
| NQ | 0.210 / 0.213 | 0.997 / 0.999 | 0.0009 / 0.0003 | 0.038 | 100% |
| YM | 0.223 / 0.220 | 1.000 / 1.000 | 0 / 0 | 0.040 | 100% |
| RTY | 0.228 / 0.207 | 1.000 / 1.000 | 0 / 0 | 0.039 | 100% |
| GC | 0.181 / 0.175 | 1.000 / 1.000 | 0 / 0 | 0.032 | 100% |
| CL | 0.191 / 0.199 | 0.999 / 1.000 | 0.0004 / 0 | 0.035 | 100% |

The halts alone almost never reach 0.05 R (g = 0.02 each); about 20% of 1h bars do, and essentially all of them
carry the weekend (g = 0.225) with N > 0.22: bars late in the week whose 60-bar plan spans the weekend. "Expected small"
holds for the halt terms. With the weekend it is about one bar in five, against 100% for E12's blanket rule.

### 6.5 Event fixture (NQ 5m, `s6_events3.txt`, BALANCED, H = 60)

| Event (NY) | Window | Bars blocked |
|---|---|---|
| 2026-01-28 14:00 A-FOMC | POOR part [13:55, 14:15) | rung 2 POOR N4 on decision bars 13:50, 13:55, 14:00, 14:05, 14:10 ET (the 13:50 bar by its entry bar [13:55, 14:00)) |
| same | rest [14:15, 16:00) | rung 8 MARGINAL N4 on 14:15 … 15:55 (21 bars) |
| 2026-02-11 08:30 A | POOR part [08:25, 08:45) | rung 2 on 08:20 … 08:40 (5 bars) |
| same | rest [08:45, 09:15) | rung 8 on 08:45 … 09:10 (6 bars) |
| 2026-03-11 10:00 B | [09:58, 10:15) | rung 7 MARGINAL N14 on 09:50 … 10:10 (5 bars) |
| all three | e in (tc, tc + 60·5 min] | `evInH` on 180 bars; rung 9 (no worse rung) on 166 Up |

Totals: aPoor 10, aRest 27, bWin 5 bars (both sides). POOR 0.0256 / 0.0305 and MARGINAL 0.114 / 0.130 against 0.0250 /
0.0299 and 0.102 / 0.119 without events. `tests` assert the decision and entry bars bar by bar (exclusive window ends,
both bars, both sides).

### 6.6 Symbol rules

- **EURUSD** Auto: costState 0, tradeState INCOMPLETE N2 on every engine bar, class OTHER, template FX.
  Manual, 0.002% per side: c = 2 ticks + 2·0.002/100·C, i.e. 0.57 bp of price (6.3-7.0 price ticks of 1e-5), not 5.76
  price units.
- **CL as a stock** (`r10c_sym_stock_cl.json`, type stock, root CL): INCOMPLETE on every bar, class OTHER, not CL
  futures costs.
- **BTC 1h** Auto: c/C = 12.5 bp exactly on every engine bar (12.5 ± 2e-15),
  including the 16:00-18:00 ET bars; thin 0 everywhere.
- **A EUREX future** (`r10c_sym_eurex.json`: type futures, prefix EUREX, so no CME template; ARCH §20.2 R-42) on the
  ES 1h bars with Manual costs: costState MANUAL (2.4608 ticks of 0.5), CRR a readout (P(CRR ≥ 0.10 | stop) 0.097 /
  0.163), and on every engine bar CRR′, CRR′_fix, gapR and L_real na with tradeCode 2 (INCOMPLETE N2, rung 11 "gap
  risk unknown: no session template"); thin 0. With the Auto preset (no FDAX preset) rung 1 wins (tradeBits 1 + 1024).

### 6.7 The 16:55 ET halt boundary

On NQ 5m the 49 Mon-Thu bars that close at 17:00 ET all have k1 = 0, brkT1 = HALT. N1 = 1 on every one where it is
computed (45 Up / 42 Dn; the rest have no target or stop), so CRR′ includes the full 0.02 R halt. The same holds on ES
1m / 5m / 15m (49 bars each) and on the 1h 16:00 ET bars (ES 213, NQ 213, CL 155, YM 48, RTY 48, GC 37).

**Breaks in progress (ARCH §20.2 R-26).** On ES 4h the 14:00 ET bars close at 18:00, the end of the halt (Mon-Thu) or
inside the weekend (Fri) they straddle. All 263 such engine bars (`break_in_progress_bars`) carry that break first with
k1 = 0, and N1 = 1 wherever it is computed (201 Up / 195 Dn). The pre-ruling B_s ≥ `time_close` reading (S6
`ahead_rule` "start", triage only) moves the first break on 265 ES 4h bars to the next day's halt (k = 6), and on
3,149 CL-as-stock 1h bars (EQUITY template, bars inside the overnight break), 1 NQ 5m and 2 EURUSD 1h bars. The minute
and 1h CME files have no bar whose close falls inside a halt, so R-26 changes nothing there.

### 6.8 The twin through `check` (`tests/fixtures/s13_probe.pine` in PineTS, 41 plots, 32 columns compared)

| Run | Inputs → `--params` | Result | Max rel. diff | Edge ties Up / Dn | State shares Up (I / P / M / OK) |
|---|---|---|---|---|---|
| NQ 5m, 3000 bars | defaults | PASS | 1.6e-10 | 0 / 0 | 0.111 / 0.038 / 0.152 / 0.699 |
| NQ 1h, 2500 | defaults | PASS | 6.8e-10 | 0 / 0 | 0.109 / 0.072 / 0.057 / 0.761 |
| ES 15m, 2500 | FAST, Fixed contracts, STRESS | PASS | 2.3e-10 | 0 / 0 | 0.101 / 0.449 / 0.391 / 0.059 |
| BTC 1h, 2500 | defaults | PASS | 5.0e-11 | 1 / 3 | 0.498 / 0.129 / 0.141 / 0.232 |
| EURUSD 1h, 2500 | defaults (INCOMPLETE) | PASS | 1.2e-10 | 0 / 0 | 1 / 0 / 0 / 0 |
| EURUSD 1h, 2500 | Manual, 0.002% | PASS | 3.1e-10 | 0 / 0 | 0.071 / 0.098 / 0.230 / 0.601 |
| CL 1h as a stock, 2500 | Manual, 0.01% | PASS | 5.9e-10 | 0 / 0 | 0.082 / 0.913 / 0.004 / 0 |
| ES 1h as a EUREX future, 2500 (R-42) | Manual (`--symbol-info r10c_sym_eurex.json`) | PASS | 5.0e-11 | 0 / 0 | 1 / 0 / 0 / 0 (rung 11) |
| ES 4h, full file 1,637 (R-26) | defaults | PASS | 4.0e-10 | 0 / 0 | 0.122 / 0.256 / 0.225 / 0.397 |

Rulings re-run 2026-12-06 (twin SHA-256 in §9): the first seven rows are reproduced exactly with the R-42 twin and the
R-43 D7 `check` (no survival na accepted anywhere); on the EURUSD Auto rows the twin's cost-free gapR is now compared
on every bar. The twin's `tgt`, `stop`, `brkK1`, `brkT1` and `brkN` also equal `compute(pools = "extremes")` exactly on
every run (an independent check of the break calendar in Pine against S6's offsets); the twin's calendar always used
B_e ≥ `time_close`, and on ES 4h its `brkK1` equals S6's "end" offsets on all 1,637 bars, 265 of which differ from the
"start" reading.

### 6.9 Negative controls (tests; each must and does fail)

- thin multiplier on BTC 16:00-18:00 ET (E12's 13.75 bp), in Python and in a mutated twin run through PineTS;
- the `>`-exclusive halt boundary (gapR 0.02 short at 16:55);
- drag = −CRR′ instead of −CRR;
- the unweighted break sum (E12's blanket cost);
- a stop at 0.3 ATR (geometry gate);
- MARGINAL N14 reported where the ladder says POOR N13 (ladder order);
- unitN24 = 0.0812 instead of 0.0707;
- (R-43 D7) the survival columns na on the tier-A POOR bars, where the withdrawn ladder contract did not need them
  (passes only with `surv_rule` "ladder");
- (R-42) a mutated twin with the withdrawn no-template reading (CRR′ = CRR, CRR′_fix and L_real without the gap term,
  no template rung) on the EUREX future through PineTS (passes only with `no_template` "crr").

### 6.10 Output hashes (Rulings 2026-12-06 re-run; R-26, R-27, R-42, R-43)

SHA-256 of the `out/` CSVs written by §3 part 3 (deterministic: a re-run gives the same bytes). "Before" is the first
recording of 2026-12-06; the three changed files differ only in the `survNeed` columns (R-43 D7: now 1 wherever the
survival term's inputs exist, on tier-A POOR and cost-INCOMPLETE bars too).

| Run | Output | SHA-256 | Before the rulings |
|---|---|---|---|
| ES 1m | `ref_s13_ES_1m_es.csv.gz` | e1c0ae12ac9fa6fbc7fa43292fc5d7feec7142b2559059d7080077f923ea27d6 | same |
| ES 5m | `ref_s13_ES_5m_es.csv.gz` | 65573eb219f63021d30361a92830012cb536c67090a75cc0540fa7083bf7a10b | same |
| ES 15m | `ref_s13_ES_15m_es.csv.gz` | 6981b4544d52a3c1e34dd7b412526cb9b5baeed8c1a9bb464667794b05ceb45e | same |
| ES 1h | `ref_s13_ES_1h_es.csv.gz` | 357948d8cd347eca60573ec388a30dd62f4be1c779c697a3aefe745950f3e848 | same |
| ES 4h | `ref_s13_ES_4h_es.csv.gz` | ee5f637a562a3e6a444afba2c9c4b3c580ced5505561484cd2aa00cbbf081b23 | new |
| ES 5m FAST | `ref_s13_ES_5m_fast.csv.gz` | 461b0dca493f1e7fa36c548781958f2cabd18e49ee4f76fc75dc2b9b718a750e | same |
| NQ 5m | `ref_s13_NQ_5m_nq.csv.gz` | 345378840d003f43ae8e5421f826df28507ef9bb646a6d3c53cf3ad94077940e | same |
| NQ 5m events | `ref_s13_NQ_5m_events.csv.gz` | 43d7f5aa064de68ee1808288f5c68113565eea0466594462c529436cca98a1b0 | ce7d5d4854e63d97… (survNeed) |
| NQ 1h | `ref_s13_NQ_1h_nq.csv.gz` | 3ef8b2384ba82ce10a13d9c10f85d3cabb92745f2aa7fd26c9e7d3a4b854c18f | same |
| YM 1h | `ref_s13_YM_1h_ym.csv.gz` | dfded8e83b3eff909349fc9d9159b08152d464293ca7b74c9be097208c796866 | same |
| RTY 1h | `ref_s13_RTY_1h_rty.csv.gz` | 0c8a80fdb0967da9ddbe5a30b1a91b04e513d5477057446e7e5c1dd2d5618e29 | same |
| GC 1h | `ref_s13_GC_1h_gc.csv.gz` | 2e30685d79815b6e7496186614071e6c3c2044415eb09f8d08b5efca56befbab | same |
| CL 1h | `ref_s13_CL_1h_cl.csv.gz` | 2e870b4dce9d1001792f4c85b0b510a55336b67e716ad269a3df32a32dfacae0 | same |
| BTC 1h (8000) | `ref_s13_BTC_1h_btc_b8000.csv.gz` | 7cdbbff7032d32200c19afe12b324ae8b3c86e084b779476beedc709dd05e3ae | same |
| EURUSD 1h | `ref_s13_EURUSD_1H_1h_eurusd.csv.gz` | 502e1a6a22892dabd4f938712b578362436e8b758a80c672b3a623fc6f82908a | 475eb11b50b3b2bd… (survNeed) |
| EURUSD 1h Manual | `ref_s13_EURUSD_manual.csv.gz` | f534ce96f81a5f491b8aa4d545b34a200e4b9beb7d84efc5352959147666e016 | same |
| CL 1h as a stock | `ref_s13_CL_1h_info.csv.gz` | 93f7a97867662bf3ea63bbc7bc473a51791004e96694f26f97c2d19ca8d2ee4d | 2382b228801d1186… (survNeed) |
| ES 1h as EUREX, Manual | `ref_s13_ES_1h_eurex_manual.csv.gz` | fc32959fde1bc69cccbac84fcb1260c453fc629e483f6ca167a54e8478e0d8a5 | new |

## 7. Tests

`tests/test_ref_s13_risk.py`, 52 tests, 24 s. `TestPineTSTwin` needs node and the harness; the data-lab classes need
the lab files. Both are skipped (not failed) when those are missing.

| Class | Covers |
|---|---|
| `TestSurvival` (7) | the 48 unit asserts; N(24) = 0.0707; race = `ref_s10_prior.race_pi` on a grid; the odd-n form; edges (k = 0, a or b ≤ 0); the one-barrier limit; the ratio identities (BE = 1/(1 + RR_n) = (S + c)/(D + S)) |
| `TestCosts` (8) | presets equal the harness's SYMBOL_PRESETS (node); `load_symbol_info`; the ARCH table and EX-08; thin on CME only, [16:00, 18:00) ET; the type rule and Manual; the INCOMPLETE cases; the scenarios; `manual_scenario` (D2) and the rejection of misspelt option values |
| `TestBreaksEvents` (7) | BALANCED = FAST shifted; the halt boundary; a CME 4h break in progress at the close (R-26: k = 0, N = 1, both modes); crypto and unknown templates (R-42 na and rung 11; `no_template` "crr"); the FOMC window codes against S6; the event fixture blocks the decision and entry bars; event flags equal S6's |
| `TestLadder` (6) | every rung on synthetic inputs, worst first, tradeBits (rung 11 after rung 1, bit 10); fixed sizing; the three `no_target` rules; the weekend POOR example; non-engine na; the 0.005 cut |
| `TestPools` (3) | nearest pool with the 0.5 skip and the 8 cap; the pivot take rule; causality (no future bar changes a past value) |
| `TestDataLab` (6) | NQ 5m statistics; BTC 12.5 bp on every bar; EURUSD INCOMPLETE and Manual; stock CL; ES 4h breaks in progress (R-26); the CLI |
| `TestCheck` (12) | a perfect export passes (NQ, BTC) and its at-stop report equals a direct count; layer-tagged titles; missing plots give exit 2; the survival-na contract (R-43 D7: no na accepted where the reference has a value; `surv_rule` "ladder" keeps the old allowance, §2.5); the negative controls of §6.9; edge ties are excluded and reported |
| `TestPineTSTwin` (3) | the twin through `check` on NQ 5m and BTC 1h, plus the mutated thin twin; the twin on the EUREX future (R-42) plus the mutated withdrawn-D5 twin |

## 8. Library API (for SUT-R)

```python
import ref_s13_risk as r
info = r.load_symbol_info("ES")                      # or (None, "path/to/symbol_info.json")
m = r.cost_model(info, {"scenario": "BASE"})         # CostModel(state, kind, fixed_ticks, var_ticks, tick, bp, ...)
c, c_ticks = r.cost_price(m, close, thin)            # thin: bool array (decision bar open in [16:00, 18:00) ET, CME)
N = r.survival_vec(a, b, k)                          # v2 f_raceH, sigma1 = 0.625; k <= 0 -> 1
brk = r.breaks_for_plan(time_ms, tf_min, H, "CME", "BALANCED")   # brkK1..3, brkT1..3 (1 HALT 2 WEEKEND 3 OVERNIGHT), brkN
ev = r.event_flags(time_ms, tf_min, H, events)       # aPoor, aRest, bWin, inH (+ S6 codes evDecision, evEntry1, evInH, evList)
cols = r.risk_core(time_ms, close, atr14, engine, info, tf_min, params, {"Up": tU, "Dn": tD}, {"Up": iU, "Dn": iD},
                   em_h, events)                     # every column of section 2.1 plus N/k terms and survNeed
r.RUNGS[11]                                          # (INCOMPLETE, 2, "gap risk unknown: no session template"), R-42
out = r.compute(df, tf_min, info, params, symbol="ES")   # the whole chain with the surrogate pools
res = r.check("run.json", params={...})              # CheckResult(code, lines, summary)
```

## 9. Files

| File | SHA-256 |
|---|---|
| `ref_s13_risk.py` | 2ac4ac36c51b65b55b04444bf46bef1d4b9eafc19505f54ebf5d07a67a9ce4ee |
| `tests/test_ref_s13_risk.py` | 0b9651ded7ea7fbc54cceb9dbc6218e06ddf4ab4e1e57e64709249ee48779882 |
| `tests/fixtures/s13_probe.pine` | 2e0f0fc07dfe2922cabdf26078a5ab74b43d2f512d0271ae16ea47b654627e4b |

Before the rulings follow-ups (2026-12-06, §11): `ref_s13_risk.py` 49d2a584…, tests a81d35d9…, twin b5490b60….

## 10. Independent verification (2026-12-06, a second agent; BUILD_PLAN process rule 6)

The verifier did not write this reference. It re-derived S13 from the S13 card, ARCH §11 / §12.3 and MATH F-24,
F-25, F-34, F-56…F-59, without the reference's code paths, and never opened the Pine under test.

- **Second implementation** (verifier scratch code, not committed): own Wilder ATR (Pine docs: `ta.atr` =
  `ta.rma(tr(true), 14)`, seeded by the SMA of the first 14 TRs, so the first engine bar is 13), own CME break
  calendar from `zoneinfo` (Mon-Thu 17:00-18:00 ET halts, Fri 17:00 → Sun 18:00 ET weekend) with k counted in
  trading time, survival from MATH F-58's odd-n series (up to 3,001 terms, not `f_raceH`), own cost, event-window
  and ladder code. Fed the same synthetic targets and stops (seeded, 8% na per column) and EM_H to `risk_core`:

  | Run | Result |
  |---|---|
  | NQ 5m, 6,000 bars, BALANCED, BASE, 4 events (FOMC, A, two B, one on the DST Monday) | every float column ≤ 4.4e-16 relative; codes identical |
  | NQ 5m, 6,000 bars, FAST, Fixed contracts, STRESS, same events | floats ≤ 4.4e-16; codes identical except 17 Up / 15 Dn no-target bars: D4 (§5), reproduced exactly with `no_target` "crr" |
  | NQ 1h 2,500 BALANCED; ES 15m 3,000 H = 20 LOW; GC 1h FAST; BTC 1h 3,000 | floats ≤ 8.9e-16; codes identical |

- **Hand calculations on real bars** (`compute`, pools "pivots", EM_H fallback), all equal to the reference:
  1. warm-up: bar 12 is na in every M22 column; bar 13 is the first engine bar (NQ 5m A = 46.767857, cPx 0.913).
  2. NQ 5m Wed 2026-01-21 16:55 EST: thin (open in [16:00, 18:00)), c = (1.5 + 1)·1.5 + 2·2.88/5 = 4.902 ticks =
     1.2255; that day's halt k = 0, N = 1; Up C 25,509.5, T 25,530.75, I 25,446: CRR 0.0192992, CRR′ 0.0392992,
     RR 0.334646 / 0.309376, BE 0.763723, CRR′_fix 0.048828, L_real 1.039299.
  3. NQ 5m Fri 2026-03-06 16:55 EST, before the DST weekend: the weekend with k = 0, N = 1, gapR = 0.225 exactly;
     CRR′ Up 0.2533353 → POOR N13. Next bar Sun 2026-03-08 18:00 EDT (48.08 h later): not thin (3.652 ticks), no
     break in the plan (next halt 275 bars away).
  4. NQ 5m Wed 16:45 EST: k_FAST = 2 → BALANCED k = 1; N(1; 0.765058, 2.084992) = 0.7782326 → gapR 0.0155647.
  5. NQ 1h Fri 2025-04-25 10:00 EDT (BALANCED, H = 60): weekend k = 5, halts k = 28 and 51 (trading time);
     N = 0.7399627, 0.3408527, 0.1944453 → gapR = 0.225·N₁ + 0.02·(N₂ + N₃) = 0.1771976 → POOR.
  6. BTC 1h 2012-01-05 16:00 EST: c/C = 12.5 bp exactly, thin 0, no breaks; a Dn stop with CRR 0.2006 and no
     target is INCOMPLETE N9 (D4).
- **Pine semantics** checked against the docs mirror: `ta.atr`, `ta.rma` (na ignored, alpha 1/length), `hour(time,
  timezone)`. The cost presets equal E12 A3's `e12lib.INSTR` components and E12's R10 Pine sketch (manual percent
  fee for non-futures added to spread and slippage ticks; tier-A POOR part [e − pre, e + 15 min), as MATH EX-26).
- **Runs:** `unit` 48/48; tests 49/49; `compute` CLI on NQ 5m reproduces §6.2 and §6.7 (49 halt-boundary bars, all
  k1 = 0 HALT, N1 = 1 on 45 Up / 42 Dn); the twin through PineTS and `check`: NQ 5m 3,000 bars and ES 1h full file
  (6,270 bars) PASS, 32 columns, max relative difference 1.6e-10 and 6.5e-10. ES 1h twin report: P(CRR ≥ 0.10 |
  stop) 0.024 / 0.040, POOR share at stop 0.109 / 0.130 (the twin's extremes pools, not APEX's).
- **Fixed in place:**
  1. D2 was listed as a parameter but had none; `manual_scenario` ("ignore" default | "apply", E12 R10 sketch) added.
  2. Option values were not validated (a misspelt `manual_pct_rule` silently became the round-trip rule);
     `manual_pct_rule`, `manual_scenario`, `preset_form`, `pools`, `em_source`, `cost_source` now raise on an
     unknown value.
  3. `check` did not report the S13 POOR-share bullet from the script's own stops; it now reports `stop_share_*`,
     `P_crr_ge_0.10_at_stop_*` and `POOR_share_at_stop_*` (one `[report]` line), and §3 runs ES 1m, 5m, 15m and 1h.
  4. The card said survival columns are "compared wherever the script plots a value", which hid that a script na on a
     `survNeed` = 1 bar fails; §2.5 and §4 now state the contract (a test pins it).
- **Residual (not defects; ARCH is silent):** D4 (no target) and the BALANCED horizon (D3) are the choices most
  likely to differ from a correct script; both are switches. Breaks use S6's trading-time k (S6's accepted
  interface; its `k_rule` "calendar" alternative is not exposed here because S6's gate compares `brkK1..3` exactly).

## 11. Rulings 2026-12-06 follow-ups (ARCH §20.2 R-26, R-27, R-42, R-43)

Applied by the S13 reference maintainer after the lead architect's rulings (ARCH §20.2; MATH F-24, F-58, F-59,
FEATURE_REGISTRY SES-04, RSK-04 and the BUILD_PLAN S13 card as fixed in commits 1d88d63 and 22dc926). Only this
reference's files changed: `ref_s13_risk.py`, `tests/test_ref_s13_risk.py`, `tests/fixtures/s13_probe.pine` and this card.

| Ruling | What changed | Old behaviour kept as |
|---|---|---|
| **R-42** (D5): no session template | CRR′, CRR′_fix and gapR na, and L_real = 1 + CRR′ na with them (ARCH §11.2's formula; the ruling names the first three); tradeState INCOMPLETE N2 "gap risk unknown: no session template" on every engine bar, as the new reference rung 11, ordered directly after rung 1 ("costs unknown" wins when both apply); CRR, RR, BE and drag stay readouts. The twin got the same branch, and a EUREX run proves it through PineTS (§6.6, §6.8) | `no_template` "crr" (CRR′ = CRR, no rung 11) |
| **R-43 D7**: the survival term on every engine bar where its inputs exist | `survNeed` = 1 wherever a stop, a target (`no_target` "na") and a template exist. `check` no longer accepts a script na where the reference has a value: tier-A POOR bars, gapR on cost-INCOMPLETE bars (D8), CMR_H > 0.10 bars and the non-leading side are all compared (§2.5, §4) | `surv_rule` "ladder" (the survNeed = 0 allowance) |
| **R-43 D1-D4, D6, D8** | none: they confirm the reference's defaults (`preset_form` "components", `manual_scenario` "ignore", BALANCED k = max(0, k_FAST − 1), `no_target` "na", `manual_pct_rule` "per_side", RR_g and gapR with cost INCOMPLETE) | — |
| **R-26** break in progress at the close | none in this file: `breaks_for_plan` calls `ref_s6_sessions.break_offsets` with its defaults, whose `ahead_rule` default is "end" again since a9f695a. The twin's calendar already used B_e ≥ `time_close`. New ES 4h runs (compute, `check`, twin) and the `break_in_progress_bars` summary record show it (§6.7) | S6 `ahead_rule` "start" (triage, in S6) |
| **R-27** k_b in trading time | none: already the reference's reading (S6 `k_rule` "trading") | S6 `k_rule` "calendar" |

Re-runs: `unit` 48/48; tests 52/52 (49 before, plus the R-26 4h case, the ES 4h data-lab case and the EUREX twin
case); every §3 part 3 run and the nine twin runs of §6.8 PASS. Every recorded number in §6.2-§6.8 is unchanged.
Output hashes are in §6.10; three CSVs changed, and only in their `survNeed` columns. The original S13 runs had used S6's first
`be ≥ time_close` reading. The interim "start" default (S6 verifier fix, now triage only) never reached these
numbers.

Not applied here (not this reference's follow-ups): the R-48 read API `f_crrP(side, S)` (BUILD_PLAN S13 card; the
SUT-R `sutr_signal.py` follow-up reads it). Its value for the bar's own stop is this reference's `crrP*`
(`crrPfix*` under Fixed contracts); a probe with another stop distance S is not modelled.

### SUT-R integration rulings (2026-12-11; ARCH §20.2 R-75, R-88)

These are notes for the S13 writer. No code in this reference was changed.

- **Manual costs (R-75).** The Pine's four Manual inputs default to 0, and Manual with c = 0 is INCOMPLETE ("n/a: enter costs"). The defaults of this reference's `manual` parameter (1.0, 0.5, 2.88, 0.0) are therefore triage values, not the Pine's. A Manual parity run must pass the Pine's values explicitly, as the §3 commands already do.
- **Percent fee unit (R-75).** The Pine's percent-fee input is in bp per side. Pass it here as `pct` = bp/100, because this reference reads % of price per side. c adds 2·bp/10⁴·C.
- **`f_crrP` (R-88).** The read API is `f_crrP(side, S, D)`: F-58's survival term needs the target distance D as well as S. For the bar's own plan, D is the plan target's distance, so the value equals this reference's `crrP*`. The placebo passes its own D = a·A.
