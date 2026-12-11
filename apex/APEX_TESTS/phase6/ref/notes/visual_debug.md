# SUT-R visual and debug (M25 Visual Engine, M26 Debug & Diagnostics): notes

Provider files: `sutr_visual.py` (M25: E16 `events_m25`, Phase C `v1_m25` / `v23_m25`, end of run `drawings_m25`) and
`sutr_debug.py` (M26: E17 `step_m26`, plus `audit_m26` for tests and smokes). Tests: `tests/test_sutr_visual.py`
(38 tests) and `tests/test_sutr_debug.py` (45 tests). Smokes: `tests/smoke_sutr_visual.py` and
`tests/smoke_sutr_debug.py`. Written from ARCH §3.2, §4.3 (V1-V5), §6.1 (Marker), §6.2 (invariants 1-4), §6.4 (caps),
§7.1-§7.3, §9.1, §9.2, §9.5, §12.3-§12.7, §13.1-§13.5, §16.3 and the rulings §20.2 R-8, R-16, R-21, R-41, R-44, R-51;
DOL §5.5, §10.5, §12.1-§12.2; VALIDATION_PLAN §1.2, VP-R6, VP-H2 and the §4.2 X-* rows (X-MERGE as amended by
DEV-44); BUILD_PLAN S17 / S19. The .pine, its snapshots, `indicators/dol_engine.pine` and the Pine harness outputs
were not opened.

## What it implements

| Function | Output | Source |
|---|---|---|
| `init_m25(ctx)` | `M25StateX` (subclass of `M25State`): marker deque (50), tag deque (50), anchor, display model, polylines, op counters | §6.4, §13.5 |
| `events_m25(ctx, es, bar, bo)` | None | E16 (V4): swept display, outcome tag, then marker; then the display model of the fixed-count objects anchored at this bar |
| `v1_m25(ctx, es, bar, bo)` | None | V1: path (H + 1 points) and cone (`ref_s11_cone.cone_at`, imported unchanged) rebuilt on a signature change |
| `v23_m25(ctx, es, bar, bo)` | None | V2: the display model installed into the fixed-count objects; V3: the number of tables (contents not modelled) |
| `drawings_m25(ctx, es)` | `Drawings` | alive markers and tags, the visible fixed-count objects, path and cone; every object has a `role` |
| `f_tag`, `f_fmtProb`, `f_fmtR`, `tostr0`, `pct_ok`, `f_x` | str / bool / int | §7.3 formatters (R-41), the L-PCT rule (VP-H2), §13.5 f_x |
| `init_m26(ctx)` | `M26StateX` (subclass of `M26State`) | log ring 64, counters |
| `step_m26(ctx, es, bar, bo)` | `M26OutX` (subclass of `M26Out`): `inv` cumulative, `hits` this bar, `reports`, `logAdded` | E17 |
| `audit_m26(ctx, es)` | dict | end of run: X-PATH path end and cone shape, X-CAPS objects, the live target line kept |

Roles exported (the parity checker selects by role): labels `marker`, `tag`, `targetLabel`, `targetExtraLabel`,
`invalidationLabel`, `status`, `pathEnd`, `classicLabel`; lines `target`, `targetExtra`, `invalidation`,
`classicGlow`, `classicTether`; boxes `classicZone`; polylines `path`, `cone`. The compared sets of VALIDATION_PLAN
§1.2 are `marker`, `tag`, `target` (lines), `path` and `cone`.

Counters of `inv` (all must stay 0; the engine's `invHits` = their sum): the M06 counters by name (`m06_inv1_…` to
`m06_inv6_…`, ARCH §6.2 1-4 and DOL §5.5 5-6, from `M06Out.invariantHits`; registered at 0 from the first bar),
`m17_rankViol`, `xEvt_sweepTwice`, `xEvt_aggFlags`, `xMerge_dupKey`, `xMerge_creation`, `xArrive`, `xCaps_<15
collections, arrays, objects>`, `xWhy`, `xRare_dupKey`, `xRare_cooldown`, `xRare_live`, `xWarm_marker`, `xWarm_probe`,
`xWarm_ledger`, `xRegime`, `xPath_order`, `xPath_status`, `xBand`, `xK4_reach`, `xK4_pct`, `xScen_end`, `xScen_tag`,
`xConf`, `xGap`, `xAlert_bundles`. Reports (not violations): `mergePairsLater` (R-8), `xBandRetained` (R-16),
`gapUnchecked`, `xPathUnchecked`, `xConfUnchecked`. Not checked per bar: X-LIFE, X-PERM, X-LEARN, X-VOLINV, X-SCALE,
X-HTFQ, X-DST (two runs or planted scenarios), X-NEUTRAL (a marker rate, pre-registered), X-ALERT dedupe scopes
(M24's own smoke).

## Phase 5 reference and cross-checks

- `ref_s11_cone.cone_at` is imported unchanged for the drawn cone (every anchor ring of the current tercile, U0
  pooled, Hazen, √k interpolation, closed polygon). M25 adapts only M20's ring layout (`_RingView`).
- `test_sutr_visual.TestRealCone`: the whole engine with every provider file on 2,000 NQ 1h bars; the drawn cone
  polygon equals, bit-identically, a rebuild from `ref_s11_cone.ring_origins` over the engine-bar mask, `m09_terc`
  and `holeBar` (last W_g origins per tercile), Hazen `quantile_sorted` and `sqrtk_interp`; every M20 ring of the
  current tercile equals the independent ring (as a multiset). Also: path at the last confirmed close; every alive
  marker label sits on a bar whose plot 2 has its sign (VP-R6); `invHits` 0 on every bar.
- `test_sutr_debug.TestRealRun`: the whole engine on 2,000 ES 5m bars; every counter 0, `audit_m26` 0.
- No Phase 5 reference exists for M26 or for the marker / tag / label layer.

## Readings (ARCH silent or contradictory; also in the module docstrings)

| Id | Section | Reading |
|---|---|---|
| AI-V1 | §6.1, §13.5 vs §13.1 "outcome tags: label pool (50, FIFO)" | A tag belongs to its Marker record; the 51st marker deletes the oldest record with its label and its tag. Tags are created in marker order, so the tag pool is FIFO and ≤ 50 by construction. |
| AI-V2 | §9.5, R-44 | Tag source = M23's scenario end (`M23OutX.ended`), not the O7 ledger. x = f_x(endBar); y: ✓ = T, ✕ = I, EXP = close[endBar], ↺ = close of the replacing bar (ARCH gives no price for ↺). The tag is created before the new marker on one bar. |
| AI-V3 | §12.5 | Marker: x = emission bar, yloc belowbar / abovebar, text exactly "▲ BUY" / "▼ SELL"; y exported as na (Pine ignores y under these ylocs; ARCH names none). |
| AI-V4 | §4.3 V5 | Anchor x0 = the last engine bar (confirmed and dataOK); Phase C on a non-engine bar uses it. If the last confirmed bar fails dataOK the path ends at the last engine close (X-PATH says "last confirmed close"; `audit_m26.anchorNotLastConfirmed` flags it). |
| AI-V5 | §9.1 | Path: H + 1 points at C_t; marker colour, width 3, dotted while LIVE; grey width 2 dashed for ceil(H/6) bars after an INVALIDATED end; else grey width 2 dotted. |
| AI-V6 | §4.3 V1, S17 | V1 signature (x0, H, path style, cone status, cone points rounded to the tick). |
| AI-V7 | §13.1, §12.6 | Target lines x0 → x0 + H. While LIVE the side shows the scenario's frozen T (solid, marker colour) even after T_σ changed; its label then gives "rank r of N" / "unranked". |
| AI-V8 | §9.5 row 3, DOL §10.5 | "✓ swept" for 3 bars when the previous bar's T_σ traded through and left the live set {4, 5, 6, 11} (a zone partially consumed by Z4 stays a target), or when a scenario ends TARGET (precedence on its side). |
| AI-V9 | §13.1, DOL §10.5, §12.1, MATH F-53 | Label "<name> ▲ 1.8 ATR · DS 74" ("DS —" while M17's ds is None); after K4 "· PoT 60b 64% ±6" replaces "· DS 74" (p = pDisp, hw = M21 `k4_half(es, O1, bucket(d), p)`); empty f_fmtProb falls back to DS. "no target within 6 ATR" at y = C ± 6 A (ARCH gives no y). |
| AI-V10 | R-16 vs X-BAND | R-16 retains an incumbent with d in [0, 6.6]; X-BAND says 0.25 ≤ d ≤ 6. M25 draws M17's T_σ as given; M26 counts a retained incumbent in `xBandRetained` (report), anything else outside [0.25, 6] in `xBand`. |
| AI-V11 | §7.2 vs §12.5 quoted texts | Markers and outcome tags carry exactly the §12.5 glyph texts (tags in the tooltip, §12.7); every other label appends the f_tag token in brackets ("[K2·L4]", "[K4·L4]", "[L3]", "[L2]", "[L4]"). |
| AI-V12 | R-51 vs the "21,346.25" examples of §9.5 / §13.1 | Prices with format.mintick and no thousands separator; ATR 1 decimal; CRR′ 2 decimals; str.tostring(x, "0") half away from zero. |
| AI-V13 | §13.3 | Right-edge labels at x0 + 15; one closer than 0.5 A_t in price to an already placed one moves once to x0 + 25 (priority status > live target > targets > invalidation > Detailed extras); the boundary 0.5 A is not a collision. |
| AI-V14 | §9.5, §13.1 | Invalidation line at the frozen I while LIVE; Detailed / Debug in NEUTRAL at the leading side's M22 stop; label b = abs(C_t − I) / A_t now. |
| AI-V15 | §13.1, §12.3 | Status line 1 "NEUTRAL · 60 bars" / "▲ BUY STATE · not an edge" / "✕ BUY state invalidated at <I>" for ceil(H/6) bars; line 2 the §12.3 text of M23's reason code, or "stop · CRR′ · 80% range" while live. N4 and N11 texts lack numbers no module exports (IG-1, IG-2). |
| AI-V16 | DOL §12.2, §13.2 | Detailed top 3: M17's rank order, skipping T_σ and regions already shown, ≤ 2 extra per side. Classic: Clean target lines hidden; zone box f_x(anchorBar) → x0 + 20, 5 glow lines, tether, label "Target: <name>" / "Draw Score 74 (rank)" / "PoT(60): …" / "Swept ✓". Ghosts, traces, session/HTF lines, FVG/OB/iFVG boxes, structure labels, Debug candidate lines and table contents are not modelled (outside the compared sets; README Scope). |
| AI-V17 | §13.5 | Past x of objects created after their bar goes through f_x (outcome tags, the Classic zone's left edge). |
| AI-D1 | §13.1 Debug | Log ring: 64 FIFO strings, one per notable event (marker, scenario end, T change with its R-21 cause, lifecycle aggregate, invariant hits); text is SUT-R's and not compared. |
| AI-D2 | §6.4, X-RARE | "One marker per (side, key0)" uses the marked set of 200; a key marked again after 200 later markers is not counted. |
| AI-D3 | X-GAP | Checked on engine bars against M01's `gapBar` with raw doubles; A_{i−1} na is reported (`gapUnchecked`), not checked. |
| AI-D4 | R-8, DEV-44 | `xMerge_creation`: a point candidate inserted this bar within 0.10 A_t (`<=`, raw doubles, A of this bar, the same comparison as `sutr_liquidity.merge_target`) of a live candidate of its merge class. Later pairs are reported (`mergePairsLater`), never counted. M06's `inv2_mergeTol` (next bar, A_conf, M06's own comparison) is passed through separately. |
| AI-D5 | §9.5, R-44, X-SCEN | Resolution oracle from emitBar + 1: stop touch (low ≤ I / high ≥ I) first, then one-tick target (high ≥ T + tick / low ≤ T − tick), then emitBar + H; REPLACED must be on the bar of an opposite marker with the scenario not yet resolved. A tag must exist at x = f_x(endBar). |
| AI-D6 | X-RARE live | A same-side marker while that side's scenario was LIVE at the previous engine bar counts, unless that scenario ended on this bar (M23OutX.ended). |
| AI-D7 | X-CONF, §12.4 | FAST: decision bar = emission bar. BALANCED: decision bar = emission − 1, close beyond C_t in the marker's direction, and the emission bar strictly inside (I, T). |
| AI-D8 | MATH F-40, X-PATH | Cone status oracle from M20OutX.nH: n_T ≥ 25H NORMAL, ≥ 10H PROVISIONAL, pooled ≥ 10H U0, else NONE; a cap turns NORMAL into PROVISIONAL; no tercile → NONE. Without nH: `xPathUnchecked`. |
| AI-D9 | X-BAND | Only the Clean target line in state "target" (M17's T_σ) is checked; a live plan line or a swept line is not T_σ. |

## Architecture issues recorded (class (d) candidates)

1. R-16 retention range [0, 6.6] vs X-BAND [0.25, 6] (AI-V10). On the smokes the retained case occurs on every
   dataset that has engine bars (reported, never counted).
2. §7.2 "every label carries its tag" vs the exact §12.5 marker / tag texts (AI-V11).
3. No price for the "↺" tag (AI-V2) and no y for markers under belowbar / abovebar (AI-V3).
4. "21,346.25" examples with a thousands separator vs R-51 format.mintick (AI-V12).
5. Detailed "one per region" (DOL §12.2) does not say how T_σ's own region counts (AI-V16: it blocks its region).
6. Classic geometry (§13.2) gives no left edge, glow spans or tether ends (AI-V16).
7. Status texts N4 and N11 quote numbers no module output carries (AI-V15; IG-1, IG-2).
8. X-PATH "path end = last confirmed close" vs V5's anchor on the last engine bar when the last confirmed bar fails
   dataOK (AI-V4).

## Interface gaps

- **IG-1** `M14Out` has no event name or minutes-to-event, needed by the N4 text "event: <name> in <x> min".
- **IG-2** `M17Out` has no approach threshold, needed by the N11 text "target not yet approaching (needs ≤ x ATR)".
- **IG-3** `M23Out.scenEnd` is (side, state) only; outcome tags need T, I, emitBar and endBar. M25 reads
  `M23OutX.ended` (sutr_signal); without it `events_m25` raises NotImplementedError.
- **IG-4** The drawn cone needs M20's rings, which are state (`M20StateX.rings`, `anchors`, `H`), not output.
- **IG-5** M21's `k4_half` needs the displayed p (README signature has none; calibration ECR-2). M25 calls
  `ctx.api("M21", "k4_half")(es, O1, b, p)`.
- **IG-6** `retained` (R-16), `rankViol` and `classicTarget` exist only on `M17OutX`; M25 / M26 read them with
  `getattr` (absent: not retained, 0, no Classic target).

## Engine and checker change requests

- **ECR-V1, parity checker (VALIDATION_PLAN §1.2).** SUT-R exports only visible objects; SUT-P's hidden fixed-count
  objects (transparent, na coordinates) must be dropped before the set comparison, and only the compared roles
  (`marker`, `tag`, lines `target`, polylines `path`, `cone`) compared.
- **ECR-V2, parity checker.** For labels with yloc belowbar / abovebar compare (x, yloc, text), not y.
- **ECR-V3, `sutr_engine.Engine.run`.** No end-of-run hook for M26: `audit_m26(ctx, es)` runs only in tests and
  smokes. Request an optional `final_m26(ctx, es) -> Dict[str, int]` call after `drawings_m25`, stored in
  `output["meta"]["audit"]`.
- **ECR-V4, `sutr_types.M23Out`.** Add `ended: Optional[Scen] = None` (IG-3).
- **ECR-V5, `sutr_types.M17Out`.** Add `retained: Dict[int, bool]`, `rankViol: int` and `classicTarget: Optional[Liq]`
  (IG-6).
- **ECR-V6, README "Function signatures" M20 row.** Name `M20StateX.rings` / `anchors` / `H` as the contract M25
  reads, or add a read API `cone_rings(es)` (IG-4).
- **ECR-V7, `sutr_types.M14Out` / `M17Out`.** `evName`, `evMinutes` and the N11 threshold (IG-1, IG-2).
- **ECR-V8, README M21 row and `sutr_engine.PROVIDERS["M21"]`.** `k4_half(es, outcome, b, p)` (as calibration ECR-2).

No change was made to `sutr_engine.py`, `README.md`, `sutr_types.py` or the four module-writer files.

## NotImplementedError (each names the gap)

- `events_m25`: a scenario end without `M23OutX.ended` (IG-3).
- `v1_m25` / `cone_state`: a cone status other than NONE while M20 has no ring state (IG-4).

## Results

Unit tests: 38 (visual) and 45 (debug), all pass. Smokes (full engine, every provider file, no stand-ins; 2,000 NQ 1h
and 2,000 ES 5m bars, NQ 1h under Detailed, Classic and Debug + Blue / Red with an unconfirmed last bar, and the
stress scenarios S05 gaps, S19 12 bars, S22 data holes, S24 ES roll, S30 DST fall 1h): every invariant counter 0,
every smoke check 0, prefix (causality) runs identical, `audit_m26` 0. Code paths not reached on real data and
covered by fixtures only: the K4 "PoT" readout, the FIFO eviction of the 51st marker.

Disclosure: during development a scratch run (not committed) printed M25's operation counters, including the number
of markers and tags created on the NQ 1h 2,000-bar window. No rate, outcome or pre-registered statistic was computed
from it; the committed smokes print only code-path-reached flags (which show whether at least one marker or tag
occurred) and never a marker or tag count.
