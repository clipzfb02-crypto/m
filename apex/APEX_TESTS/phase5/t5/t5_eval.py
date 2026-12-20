#!/usr/bin/env python3
"""t5_eval.py: the milestone T5 evaluator of the Phase 5 step gate for the start-point rules ruled at S9:

  * the target plots ("DOL Price", "Swept DOL Price"): typed provenance attribution, ARCH §20.2 R-67;
  * the ATR-unit float plots ("DOL Dist ATR [L2]"): the seed-law class, R-68;
  * the declared history-dependent plots ("PARITY S9 vState [L4]", "Vol percentile [L2]"): tail only, R-31;
  * the planted-control stage that must FAIL every control before the unmodified result is read (R-67).

The rule text is VALIDATION_PLAN DEV-50 as corrected by DEV-52 (S does not chain; P's presence is matched on
(src, kind, price, state), never on the key; the R-68 numerator identity per run within 1e-9 * max(1, |X|); a control
also FAILS when it leaves an unattributed target disagreement j >= 13 on a bar where the unmodified copy has none).
Pure standard library. Run it with the Phase 5 venv: python -I apex/APEX_TESTS/phase5/t5/t5_eval.py ...

Inputs. run_pinets.mjs outputs (JSON) of the script with the T5 probe appended (apex/APEX_TESTS/phase5/probes/
S10_t5_probe.pine from S10 on; S9_t5_probe.pine at S9): one full run (chart bar 0) and one later run per skip, on the
same chart file, plus that chart file (the --data CSV: time in epoch ms, open, high, low, close). The probe's plot
titles are listed in its header. The later run must be a suffix of the full run's bars (same last bar).

Probe layouts (detected per run; both runs of a pair must share one):
  R-93 (S10 probe, "t5 ruleset" = 93)  selection inputs per side sigma (ARCH §20.2 R-93): T (the shown DOL), Tu / Td
                     (T+ / T-), Cu / Cd (c+ / c-, the nearest in-band live candidate), Ku / Kd (the stored challenger
                     kappa, its fields c's); per-side near sets t5 nqU<i> / nkU<i>, t5 nqD<i> / nkD<i> (K = the smaller
                     slot count of the two sides) with n+ / n- (t5 nsUp, t5 nsDn; n_sigma > K is that side's overflow);
                     rule codes 1 registry re-entry, 2 park re-entry, 3 ejection; t5 mintick decodes nq's price ticks.
  S9 (no "t5 ruleset")  selection inputs T, N, C; one near set t5 nq<i> / nk<i> with t5 nsN; rule codes 1 ejection,
                     2 registry re-entry, 3 park re-entry.

Definitions (j is a later-run bar index; T0 is the later run's first bar time; "same" is repaint_test.mjs's
comparison: |a - b| <= 1e-9 * max(1, |a|, |b|), na equals na only):
  selection inputs   the layout's tags (R-93: T, Tu, Td, Cu, Cd, Ku, Kd; S9: T, N, C) of each run
  wS                 chart swing (src 0 or 14): the time of the chart bar SW_P = 5 bars before formT; chart FVG (src 13,
                     kind 2 or 3): one bar before formT; OB, breaker and opening gap (kind 4, 5, 10; OFF, outside
                     parity scope): none, so never P; any other object: its wT0 (R-67 "Terms", R-93 "Window start")
  W                  j < 13
  P                  an input of either run on j or j - 1 with wS < T0, (i) whose (src, kind, state, price) identity
                     (the probe's q) is absent from the OTHER run's near set on that bar, and (ii) that is live by the
                     holding run's own bars from max(confT, that run's first bar) to j (also when the input was found
                     on j - 1; R-67 "between its arrival ... and j"): a point level not traded
                     through (high > P above, low < P below), a zone not delivered at its CE (high >= CE above,
                     low <= CE below). A chart-only input (a chart swing or a chart FVG, R-67) with wS < T0 in the
                     LATER run is a defect, never P (counted and reported); a session, range, period, STF or HTF
                     level cut by the start is not (R-93 "wT0 = formT"). The other run's near set is the input's
                     side's (R-93; S9: the one set); its overflow leaves that input unusable (fail-closed).
  U                  a recorded decision on bar x0 of run R (probe records; rN > M is an overflow: unrecorded), whose
                     unit equals R's atrE recomputed from OHLC from R's first bar (1e-9 relative), with the other run
                     O's recomputed atrE > 0 and equal to O's exported atrE on that bar (1e-9 relative; a mismatch in
                     either run counts as a record unit mismatch), and whose outcomes straddle the threshold: ejection raw/unit > 15 and
                     raw/atrE_O <= 15 (the keeper is O); re-entry (registry or park, by the layout's rule codes)
                     raw/unit <= 10 and raw/atrE_O > 10 on a bar where both runs ran that re-entry pass (the keeper
                     is R). The object (its packed key hid) is then a cause on any bar j >= x0 where it is a
                     selection input of either run on j or j - 1 and the keeper holds it there (it is the keeper's
                     input, or its key is in the keeper's near-set keys nk of its side). R-93 layout: the keeper must
                     also hold it at the record's price P (tick-exact: its input price, or the price ticks of the
                     near-set slot with that key), so both runs read the same raw quantity abs(P - C) (STEP_LOG S9
                     fix-review residual 1); a hold at another price is not U (counted). Reported, not gating:
                     records on a bar whose pass flag (t5 ejRan, t5 regRan, t5 parkRan) is 0 in that run, a hook
                     inconsistency, and the keeper's t5 ejRan on x0.
  S                  a disagreement <= 2 bars after a bar of the same episode attributed by W, P or U (not by S)
  lagged plot        "Swept DOL Price" on j is attributed iff "DOL Price" on j - 1 is
  verdict (targets)  tail agreement >= 98 % over the last 1,000 bars (all disagreements); the unattributed
                     bars_to_converge (last unattributed j + 1) <= 2H; attributed bars other than W (and lag:W)
                     <= 2 % of the compared bars j >= 13
  seed law (R-68)    X = N/U. Where the target disagrees on j, X takes the target's attribution on j. Else X's
                     disagreement is attributed iff j >= the unit's seed-law start (14 for ATR14, 200 for ATR200),
                     the exported unit equals the recomputed one in both runs (1e-9 relative), X = |P - C|/U in each
                     run within 1e-9 * max(1, |X|) (P the agreed target, C the close), Delta_j = U_L - U_F satisfies
                     |Delta_j - alpha * Delta_{j-1}| <= 1e-9 * U_F (alpha 13/14, 0.995), and j < n*, the first later
                     bar (from the unit's first bar) with |Delta_j| <= 1e-9 * U_F, with n* <= 324 (ATR14) or 4,793
                     (ATR200). Verdict: the tail rule and unattributed bars_to_converge <= 2H.
  tail-only (R-31)   tail agreement >= 98 % over the last 1,000 bars; bars_to_converge and episodes are reported.
  ring (R-94)        the Draw Score ring class ("ARCHITECT RULING R-94"; VALIDATION_PLAN DEV-53): Sigma = the warm
                     later slots (u >= 513) on which a side's target price disagrees and R-67 attributes it (P, U, S);
                     the hybrid ring (F's eta* and presence on Sigma, L's elsewhere); C1 each run's DS = the brute
                     force over its own exported eta* on every bar, and (R-104 (2)) on every warm engine bar of each
                     run eta* is present iff the side's target plot is not na; C3 R-67's verdict on both targets; C4
                     the brute force over the hybrid ring = F's DS on every later bar j >= b. PASS iff C1, C3 and C4
                     (C2, eta* parity with ref_s10_prior.py, runs beside it in a behavioural script). b is derived,
                     never passed (R-104 (1)): from the pair's declared prior-cell static clause (R-100:
                     ref_s10_prior.prior_cell_static on the declared symbol, TF and H) and its skip, NONE 1,013 at any
                     skip, RESEARCH 1,349 only with skip >= 1,000 on a file whose R-61 bound is stated (ES 5m); a
                     RESEARCH pair below skip 1,000, a RESEARCH file with no stated bound, or a --ring-from that is not
                     the derived b is an input error. Checker sentinels (R-101, R-105): the raw / nine-digit split, the
                     window assert and the no-sigma count; they fail the pair, and one that fires while C1 and C4 hold
                     names a checker defect. "last attributed <= last Sigma slot + 499" is reported (implied by C1 and
                     C4), never gated. See ring_eval.
  DS controls        PC-DS1 ... PC-DS6 (R-94; t5/mk_controls.py): each must be detected while the twin passes, i.e.
                     its pair FAILS with its named clause (C1, C3, C4, presence, or C4-target: C4 on a bar whose ring
                     holds an unattributed target slot) among the failing ones (R-105); an unattributed DS difference
                     where the twin has none is reported, never a detection (ring_controls).
  where R-67 is read R-103: the tail and the cap (and the classes that carry them: the seed-law class, the ring's C3)
                     are read only when the full run F covers the whole milestone file (MILESTONE_FILES: the
                     file's name and SHA-256; F starts at the file's bar 0 and holds every row) and L is F's suffix.
                     On any other pair they are computed, reported with the break-evens (cap: n_L >=
                     ceil(nonW / 0.02) + 13; tail: n_L >= 1,000 + the later bar after the 21st-latest disagreement)
                     and read NOT APPLICABLE: such a pair can still FAIL by another clause (unattributed bars_to_
                     converge > 2H, C1, C4, a sentinel), and it never PASSES. NOT APPLICABLE has its own exit status.

Control stage (milestone mode). Every control runs on the same files and skips as the unmodified copy (its "twin":
the unmodified copy, or for PC-HD7 the unmodified copy with the same lowered pool cap). A control is DETECTED at a
(file, skip) when its verdict fails there, or when a target plot has an unattributed disagreement j >= 13 on a bar
where the twin has none. It FAILS (as required) when it is detected at one (file, skip) or more. It is NOT EXERCISED
when its selection inputs (the layout's tags: key and (src, kind, state, price); R-93 also the challenger counts
ch+ / ch-) never differ from the twin's in any of its runs. The stage passes only when every control FAILS and is exercised, and every twin and the unmodified copy PASS;
otherwise the milestone is blocked and the result goes to the architect (the rule is never widened here).

CLI:
  t5_eval.py pair FULL.json LATER.json --data CHART.csv.gz [--targets T] [--seed S] [--tail-only L] [--within 120]
             [--ring R (--symbol SYM --tf TF --H H | --prior-static NONE|RESEARCH) [--ring-from b]] [--json OUT]
  t5_eval.py dscontrols --manifest MANIFEST.json --runs DIR --data NQ60=FILE,ES5F=FILE
             --plan "NQ60:NQ/60/60:250;ES5F:ES/5/60:1000,1009" --ring R [--targets T] [--within 120] [--json OUT]
  R: the ring class (R-94), "DS@TARGET/ETA,DS@TARGET/ETA" for the up side then the down side, e.g. "Draw Score ▲
     [K2·L4]@Target ▲ price [L1]/PARITY S10 logitUp [K3·L4],Draw Score ▼ [K2·L4]@Target ▼ price [L1]/PARITY S10
     logitDn [K3·L4]"; both targets must be primary targets of T. The pair's prior-cell static clause is declared:
     SYM (a run_pinets.mjs preset), TF (as run_pinets.mjs --tf) and H give it through ref_s10_prior (R-100), or
     --prior-static states it (both given: they must agree). b is derived from it and the skip (R-104); a given
     --ring-from must equal it. A plan item is DS:DECL:skips with DECL = SYM/TF/H or NONE / RESEARCH (a bare number,
     the old b, is refused: b is derived).
  t5_eval.py milestone --manifest MANIFEST.json --runs DIR --data NQ60=FILE,ES5=FILE --skips 250,1000,1009
             [--targets T] [--seed S] [--tail-only L] [--within 120] [--json OUT]
  T: comma-separated target plots; "NAME@BASE" is a plot attributed through BASE on j - 1 (default
     "DOL Price,Swept DOL Price@DOL Price"). S: seed-law plots "NAME@TARGET/UNIT" with UNIT atr14 or atr200 (default
     "DOL Dist ATR [L2]@DOL Price/atr14"). L: tail-only plots (default none).
  The milestone reads DIR/<variant>_<dataset>_s<skip>.json (skip 0 = the full run) for every variant and dataset of
  the manifest (t5/mk_controls.py writes it). Exit 0 = PASS, 1 = FAIL or BLOCKED, 2 = usage or input error, 3 = NOT
  APPLICABLE (pair mode: R-103's tail and cap on a pair that does not cover a whole milestone file; never PASS). In
  milestone and dscontrols mode a NOT APPLICABLE pair blocks the stage (exit 1): no stage is read on it.
"""
import bisect
import csv
import gzip
import hashlib
import json
import math
import os
import sys

# ---- the ruled constants (ARCH §20.2 R-67, R-68; VALIDATION_PLAN DEV-50, DEV-52) ----
TOL = 1e-9
EXPORT_Q = 1e-10           # R-119: PineTS exports 10 decimals (Context.precision), the quantum q of E
W0 = 13                  # W: the later run's ATR14 is na on bars 0-12
CSEL = 2                 # S: the 2-bar challenger
CAP = 0.02               # attributed non-W share of the compared bars (j >= 13)
TAIL = 1000
MIN_AGREE = 0.98
SW_P = 5                 # chart swing window: formT - SW_P bars (the engine's SW_P)
K_MIN, M_MIN = 32, 16    # the probe's near-set slots and decision-record slots (FOLLOW-UP item 3)
EJECT, REENTRY = 15.0, 10.0
HID_MAX = 2.0 ** 53
SRC_SWING, SRC_IMB = 0, 13
FVG_KINDS = {2, 3}
ZONE_KINDS = {2, 3, 4, 5}
# R-67 names only chart swings and chart FVGs as chart-only: one with wS < T0 cannot exist in a later run (a defect,
# never P). Sessions, OR, NR7 range edges, periods, STF and HTF levels cut by the start are windowed (wS = wT0, R-93) and
# can be P (STEP_LOG S9 fix-review residual 2, aligned at S10). Chart FVG = src 13 with kind 2 or 3 (see chart_only).
CHART_SRC = {0, 14}
# R-112 (ARCH §20.2): the session H/L sources, which R7's intrabars build (ASIA, LDN, NYAM, NYPM, CUSTOM, OR)
SESS_SRC = {3, 4, 5, 9, 10, 11}
R7_COVERAGE = "R7 coverage"
MISSING_TF = "missing timeframe"
NO_WS_KINDS = {4, 5, 10}     # OB, breaker, opening gap: OFF, outside parity scope, no wS, never P (R-93)
INPUT_TAGS = ("T", "N", "C")                                 # the S9 probe's selection inputs
R93_TAGS = ("T", "Tu", "Td", "Cu", "Cd", "Ku", "Kd")         # the S10 probe's, per side (R-93)
ALL_TAGS = ("T", "N", "C", "Tu", "Td", "Cu", "Cd", "Ku", "Kd")
RULES_S9 = {1: "eject", 2: "reentry", 3: "park"}             # the S9 hooks' rule codes
RULES_R93 = {1: "reentry", 2: "park", 3: "eject"}            # R-93's: 1 registry re-entry, 2 park re-entry, 3 ejection
PASS_FLAG = {"eject": "t5 ejRan", "reentry": "t5 regRan", "park": "t5 parkRan"}
INPUT_FIELDS = ("hid", "q", "kind", "src", "side", "keyTk", "formT", "wT0", "price", "ce", "confT", "st")
INT_FIELDS = ("kind", "src", "side", "keyTk", "formT", "wT0", "confT", "st")
REC_FIELDS = ("rule", "hid", "raw", "unit", "px")

# ---- R-103: where R-67's tail and cap are read (the whole milestone files the gate names; DEV-50 "on the full files").
# Name -> SHA-256 of apex/validation/data/<name>, the files the S10 ring stage, the S14 and S20 milestones and their
# control stages read (R-102, R-103). A pair reads the tail and the cap only when its full run covers the whole file
# (bar 0 to the last row) of a name whose SHA-256 matches here; elsewhere they are NOT APPLICABLE (never PASS).
MILESTONE_FILES = {
    "NQ_1h.csv.gz": "d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74",
    "ES_5m.csv.gz": "f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c",
}
NA = "NOT APPLICABLE"
NOT_RUN = "NOT RUN"
# R-106 item 9 / R-148: the probe fields the DOL side class reads (S20; probes/S20_t5_probe.pine). S17's shown-target
# hold (R-142) replaced R-19's side hold, so the class is R-148's start-point rule with an R-142 replay (hold_replay).
SIDE_FIELDS = ("t5 engine", "t5 czSide", "t5 hCh", "t5 dolWhy", "t5 T hid", "t5 T pPrior", "t5 rivSide", "t5 riv keyTk",
               "t5 riv kind", "t5 riv formT", "t5 rivP", "t5 hStartB", "t5 dolP1", "t5 Pv hid", "t5 Pv pPrior", "t5 Pv dAtr",
               "t5 cP hid", "t5 cP pPrior", "t5 cP dAtr", "t5 cM hid", "t5 cM pPrior", "t5 cM dAtr", "t5 nsUp", "t5 nsDn",
               "t5 r7From", "t5 r7k")   # the last two: R-112 / DEV-62 (read on every S20 pair)
# R-142 (ARCH §20.2, as revised 2026-12-18): the hold's constants at the default inputs (BALANCED: N_HOLD = N_CH = 2)
HOLD_DELTA = 0.20
N_HOLD = 2
LEAD_EPS = 1e-6
RETAIN_LO, RETAIN_HI = 0.0, 6.6
DW_FIRST, DW_REACHED, DW_REMOVED, DW_BAND, DW_REPLACED = 1, 2, 3, 4, 5
# R-106 item 8: the probe's M20 fields the length condition reads
M20_FIELDS = ("t5 m20 nH0", "t5 m20 nH1", "t5 m20 nH2", "t5 m20 H", "t5 m20 WG", "t5 m20 S", "t5 m20 Ncov")


def _gt(a, b):
    """Pine's a > b with na: false when either is na."""
    return a is not None and b is not None and a > b


def _f31(cP, cM):
    """R-142 step 4: F-31 on c₊ / c₋ ((hid, pPrior, dAtr) or None): the higher pPrior by more than LEAD_EPS; equal
    priors: the smaller raw d, ties +1 (f_holdCand / the start line of the .pine)."""
    if cP is None:
        return cM
    if cM is None:
        return cP
    if _gt(cP[1], None if cM[1] is None else cM[1] + LEAD_EPS):
        return cP
    if _gt(cM[1], None if cP[1] is None else cP[1] + LEAD_EPS):
        return cM
    return cM if _gt(cP[2], cM[2]) else cP


def _rival(cP, cM, cur):
    """R-142 step 3 (f_holdRival): of c₊ / c₋ other than the shown target cur (a hid), the higher pPrior; ties: the
    smaller d, then +1. Returns (candidate, side) or (None, 0)."""
    x = None if cP is None or cP[0] == cur else cP
    y = None if cM is None or cM[0] == cur else cM
    if x is None:
        return (y, -1) if y is not None else (None, 0)
    if y is None:
        return x, 1
    if _gt(x[1], y[1]):
        return x, 1
    if _gt(y[1], x[1]):
        return y, -1
    return (y, -1) if _gt(x[2], y[2]) else (x, 1)


def t5_hid(kind, keyTk, formT):
    """The probe's key packing f_t5hid (same double arithmetic)."""
    if kind is None or keyTk is None or formT is None:
        return None
    return (int(keyTk) * 16.0 + int(kind)) * 40000000.0 + math.floor(formT / 60000.0)


def hold_replay(P, hi, lo, mintick, near=None, n_hold=N_HOLD):
    """R-148 (ii): replay R-142's four steps (outcome, removal / band, rival, start) on every engine bar of one run from
    its own probe fields and the chart's high / low (hi[x], lo[x] of the run's bar x), and compare with what the run
    exported: the shown target's key (t5 T hid), hCh, dolWhy, the rival (t5 rivSide / riv key / rivP) and the hold's
    start bar (t5 hStartB, the run's bar_index). Inputs it takes: the candidates c₊ / c₋ (their selection from the
    dolHit set is S17b's replay (i)), dolP1, the previous target's pPrior and d on this bar (t5 Pv *) and the near sets
    (near(x, side) -> set of keys or None on an overflow). It never takes hCh, dolWhy, the rival or the target as an
    input except as the previous bar's state it steps from. Returns {x: reason} for every bar where the export differs
    from the replay; a bar it cannot decide (an overflowed near set, a dolP1 half a tick off the grid) is a mismatch too
    (fail closed)."""
    n = len(P["t5 engine"])
    g = lambda k, x: P[k][x]
    iv = lambda v: 0 if v is None else int(round(v))
    bad = {}
    px = None                      # the last engine bar before x
    for x in range(n):
        T = g("t5 T hid", x)
        if iv(g("t5 engine", x)) != 1:
            if x > 0 and (T != g("t5 T hid", x - 1) or iv(g("t5 hCh", x)) != iv(g("t5 hCh", x - 1))
                          or iv(g("t5 dolWhy", x)) != iv(g("t5 dolWhy", x - 1))):
                bad[x] = "the hold changed on a bar the engine did not run"
            continue
        Tp = None if px is None else g("t5 T hid", px)
        hp = 0 if px is None else iv(g("t5 hCh", px))
        wp = 0 if px is None else iv(g("t5 dolWhy", px))
        if g("t5 Pv hid", x) != (g("t5 T hid", x - 1) if x > 0 else None):
            bad[x] = "t5 Pv hid is not the previous bar's target"
            px = x
            continue
        cP = None if g("t5 cP hid", x) is None else (g("t5 cP hid", x), g("t5 cP pPrior", x), g("t5 cP dAtr", x))
        cM = None if g("t5 cM hid", x) is None else (g("t5 cM hid", x), g("t5 cM pPrior", x), g("t5 cM dAtr", x))
        why = None
        # step 1 · outcome (R-144: traded through by one tick of dolP1 on the tick grid; hw / lw since the last engine bar)
        if Tp is not None:
            p1, sd = g("t5 dolP1", px), iv(g("t5 czSide", px))
            if p1 is not None and sd != 0:
                fr = p1 / mintick - math.floor(p1 / mintick)
                if abs(fr - 0.5) < 1e-9:
                    bad[x] = "dolP1 is half a tick off the grid (the rounding cannot be replayed)"
                    px = x
                    continue
                pR = round(p1 / mintick) * mintick
                hw, lw = max(hi[px + 1:x + 1]), min(lo[px + 1:x + 1])
                eps = mintick * 1e-6
                if (sd == 1 and hw > pR + eps) or (sd == -1 and lw < pR - eps):
                    why = {DW_REACHED}
                elif (sd == 1 and abs(hw - pR) <= eps) or (sd == -1 and abs(lw - pR) <= eps):
                    pass                   # equality is not a hit
            if why is None:
                # step 2 · removal (left lqPool or the live states) or left the band [RETAIN_LO, RETAIN_HI]
                ns = near(x, sd) if near else None
                if ns is None:
                    bad[x] = "the near set of the target's side is unrecorded (overflow)"
                    px = x
                    continue
                d = g("t5 Pv dAtr", x)
                if Tp in ns:
                    why = {DW_BAND} if d is None or d < RETAIN_LO or d > RETAIN_HI else {0}
                else:
                    # not live with d <= RETAIN_HI: removed, or live beyond the band (the probe cannot tell them apart)
                    why = {DW_REMOVED} if d is not None and RETAIN_LO <= d <= RETAIN_HI else {DW_REMOVED, DW_BAND}
        else:
            why = {0}
        T_exp, w_exp, h_exp, riv_exp, chg_rule = Tp, None, None, None, None
        if why == {0} and Tp is not None:
            # step 3 · rival and hCh
            rv, rs = _rival(cP, cM, Tp)
            riv_exp = (rs, None if rv is None else rv[0], None if rv is None else rv[1])
            pv = g("t5 Pv pPrior", x)
            lead = rv is not None and rv[1] is not None and pv is not None and rv[1] >= pv + HOLD_DELTA
            h_exp = hp + 1 if lead else 0
            if h_exp >= n_hold:
                T_exp, w_exp, h_exp = rv[0], {DW_REPLACED}, 0
            else:
                w_exp = {wp}
        else:
            # step 4 · start (no shown target after steps 1-2): F-31 on c₊ / c₋
            pick = _f31(cP, cM)
            T_exp = None if pick is None else pick[0]
            riv_exp = (0, None, None)
            if Tp is None:
                w_exp = {wp} if T_exp is None else {DW_FIRST}
                h_exp = hp if T_exp is None else 0
            else:
                w_exp, h_exp = why, 0
        chg = T_exp != Tp
        got_riv = (iv(g("t5 rivSide", x)),
                   t5_hid(g("t5 riv kind", x), g("t5 riv keyTk", x), g("t5 riv formT", x)), g("t5 rivP", x))
        hs = g("t5 hStartB", x)
        if g("t5 T hid", x) != T_exp:
            bad[x] = "the shown target is not the replay's"
        elif iv(g("t5 hCh", x)) != h_exp:
            bad[x] = f"hCh {iv(g('t5 hCh', x))} is not the replay's {h_exp}"
        elif iv(g("t5 dolWhy", x)) not in w_exp:
            bad[x] = f"dolWhy {iv(g('t5 dolWhy', x))} is not the replay's {sorted(w_exp)}"
        elif riv_exp is not None and got_riv != riv_exp:
            bad[x] = "the rival is not the replay's"
        elif chg and (hs is not None if T_exp is None else (hs is None or iv(hs) != x)):
            bad[x] = "the hold's start bar is not this bar"
        px = x
    return bad


def _ceil_nstar(first, alpha):
    # R-68: the bar by which a seed error of at most 10 x the unit decays below 1e-9 (alpha per bar)
    return first + math.ceil(math.log(10.0 / 1e-9) / math.log(1.0 / alpha))


UNITS = {
    "atr14": {"len": 14, "alpha": 13.0 / 14.0, "first": 13, "from": 14, "plot": "t5 atr14"},
    "atr200": {"len": 200, "alpha": 199.0 / 200.0, "first": 199, "from": 200, "plot": "t5 atr200"},
}
for _u in UNITS.values():
    _u["ceil"] = _ceil_nstar(_u["first"], _u["alpha"])
assert UNITS["atr14"]["ceil"] == 324 and UNITS["atr200"]["ceil"] == 4793, "R-68 ceilings"


class EvalError(Exception):
    pass


def same(a, b, tol=TOL):
    if a is None:
        return b is None
    if b is None:
        return False
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def episodes(bars):
    out = []
    for b in sorted(bars):
        if out and b == out[-1][1] + 1:
            out[-1][1] = b
        else:
            out.append([b, b])
    return out


class _Sparse:
    """O(1) range max (or min) over an inclusive index range."""

    def __init__(self, v, fn):
        self.fn, self.t = fn, [list(v)]
        k = 1
        while 2 * k <= len(v):
            p = self.t[-1]
            self.t.append([fn(p[i], p[i + k]) for i in range(len(v) - 2 * k + 1)])
            k *= 2

    def q(self, a, b):
        lv = (b - a + 1).bit_length() - 1
        r = self.t[lv]
        return self.fn(r[a], r[b - (1 << lv) + 1])


class Chart:
    """The chart series (the run's --data file): times in epoch ms and OHLC. `milestone` is True when the series is a
    whole milestone file of MILESTONE_FILES (name and SHA-256; R-103); `sha256` is the file's, None in memory."""

    def __init__(self, t, o, h, l, c, name="chart", sha256=None, milestone=False):
        if not (len(t) == len(o) == len(h) == len(l) == len(c)) or not t:
            raise EvalError("chart columns differ in length or are empty")
        self.t, self.o, self.h, self.l, self.c, self.name = list(t), list(o), list(h), list(l), list(c), name
        self.sha256, self.milestone = sha256, bool(milestone)
        self.ix = {tt: i for i, tt in enumerate(self.t)}
        self._hi, self._lo = _Sparse(self.h, max), _Sparse(self.l, min)

    @classmethod
    def load(cls, path):
        t, o, h, l, c = [], [], [], [], []
        hs = hashlib.sha256()
        with open(path, "rb") as fb:
            for blk in iter(lambda: fb.read(1 << 20), b""):
                hs.update(blk)
        op = gzip.open if path.endswith(".gz") else open
        with op(path, "rt") as f:
            for row in csv.DictReader(f):
                t.append(int(float(row["time"])))
                o.append(float(row["open"]))
                h.append(float(row["high"]))
                l.append(float(row["low"]))
                c.append(float(row["close"]))
        name, sha = os.path.basename(path), hs.hexdigest()
        return cls(t, o, h, l, c, name, sha, MILESTONE_FILES.get(name) == sha)

    def hmax(self, a, b):
        return self._hi.q(a, b)

    def lmin(self, a, b):
        return self._lo.q(a, b)

    def first_at_or_after(self, tm):
        i = bisect.bisect_left(self.t, tm)
        return i if i < len(self.t) else None


def rma(tr, n):
    out = [None] * len(tr)
    if len(tr) < n:
        return out
    v = sum(tr[:n]) / n
    out[n - 1] = v
    for i in range(n, len(tr)):
        v = (v * (n - 1) + tr[i]) / n
        out[i] = v
    return out


def units(chart, i0, n):
    """ATR14, ATR200 and atrE of a run whose first bar is chart index i0: Pine's ta.atr (RMA of ta.tr(true), seeded by
    the SMA of the first `length` values; the first bar's TR is high - low) and the engine's atrE = max(nz(ATR14),
    nz(ATR200, nz(ATR14))) (R-53)."""
    h, l, c = chart.h, chart.l, chart.c
    tr = [h[i0] - l[i0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(i0 + 1, i0 + n)]
    a14, a200 = rma(tr, 14), rma(tr, 200)
    ae = [max(x if x is not None else 0.0, y if y is not None else (x if x is not None else 0.0)) for x, y in zip(a14, a200)]
    return {"atr14": a14, "atr200": a200, "atrE": ae}


class Run:
    """One run_pinets.mjs output with the T5 probe appended, placed on the chart."""

    def __init__(self, J, chart, name="run"):
        self.name, self.J, self.P = name, J, J["plots"]
        self.times = J["times"]
        self.n = len(self.times)
        if self.n == 0:
            raise EvalError(f"{name}: no bars")
        i0 = chart.ix.get(self.times[0])
        if i0 is None or chart.t[i0:i0 + self.n] != list(self.times):
            raise EvalError(f"{name}: its bars are not a contiguous slice of {chart.name}")
        self.i0, self.t0 = i0, self.times[0]
        rs = next((v for v in self.P.get("t5 ruleset", []) if v is not None), None)
        self.r93 = rs is not None and int(rs) == 93
        self.layout = "R-93" if self.r93 else "S9"
        self.rules = RULES_R93 if self.r93 else RULES_S9
        self.tags = R93_TAGS if self.r93 else INPUT_TAGS
        self.mintick = next((v for v in self.P.get("t5 mintick", []) if v is not None and v > 0), None)
        self.M = 0
        while f"t5 r{self.M} rule" in self.P:
            self.M += 1
        if self.r93:
            ku = kd = 0
            while f"t5 nqU{ku}" in self.P:
                ku += 1
            while f"t5 nqD{kd}" in self.P:
                kd += 1
            self.K = min(ku, kd)
            ns_need = [f"t5 nk{sd}{i}" for sd in "UD" for i in range(self.K)] + ["t5 nsUp", "t5 nsDn", "t5 nsN", "t5 chUp",
                                                                               "t5 chDn", "t5 mintick"]
        else:
            self.K = 0
            while f"t5 nq{self.K}" in self.P:
                self.K += 1
            ns_need = [f"t5 nk{i}" for i in range(self.K)] + ["t5 nsN"]
        need = [f"t5 {t} {f}" for t in self.tags for f in INPUT_FIELDS] + ns_need + \
            ["t5 rN", "t5 regRan", "t5 parkRan", "t5 ejRan", "t5 atr14", "t5 atr200", "t5 atrE"]
        miss = [k for k in need if k not in self.P]
        if self.r93 and self.mintick is None:
            miss.append("t5 mintick (> 0)")
        if miss or self.K < K_MIN or self.M < M_MIN:
            raise EvalError(f"{name}: not a T5 probe run (K = {self.K} near-set slots, need >= {K_MIN}; M = {self.M} "
                            f"record slots, need >= {M_MIN}; missing {miss[:4]})")
        self.U = units(chart, i0, self.n)
        self._inp = {}

    def v(self, title, x):
        return self.P[title][x]

    def inp(self, tag, x):
        key = (tag, x)
        if key not in self._inp:
            d = None
            if self.P[f"t5 {tag} hid"][x] is not None:
                d = {f: self.P[f"t5 {tag} {f}"][x] for f in INPUT_FIELDS}
                for f in INT_FIELDS:
                    if d[f] is not None:
                        d[f] = int(d[f])
                d["tag"] = tag
            self._inp[key] = d
        return self._inp[key]

    def _side(self, sd, x):
        """R-93 layout: the (q, key) slots of side sd ("U" or "D") on bar x, or None on that side's overflow."""
        n = self.P["t5 nsUp" if sd == "U" else "t5 nsDn"][x]
        if n is None or int(n) > self.K:
            return None
        return [(self.P[f"t5 nq{sd}{i}"][x], self.P[f"t5 nk{sd}{i}"][x]) for i in range(int(n))]

    def slots(self, x, side=None):
        """The near-set slots (q, key) on bar x: R-93, of the given side (1 or -1; None: both sides); S9, the one set.
        None on an overflow (unrecorded; R-93: of a side read)."""
        if not self.r93:
            n = self.P["t5 nsN"][x]
            if n is None or int(n) > self.K:
                return None
            return [(self.P[f"t5 nq{i}"][x], self.P[f"t5 nk{i}"][x]) for i in range(int(n))]
        out = []
        for sd, sg in (("U", 1), ("D", -1)):
            if side in (1, -1) and side != sg:
                continue
            s = self._side(sd, x)
            if s is None:
                return None
            out += s
        return out

    def nearset(self, x, side=None):
        """(q identities, keys) of the bar's near set (R-93: of the given side), or None on an overflow (unrecorded)."""
        sl = self.slots(x, side)
        if sl is None:
            return None
        return ({q for q, _ in sl}, {k for _, k in sl})

    def overflow(self, x):
        """The bar's near set (either side) is over K."""
        if not self.r93:
            n = self.P["t5 nsN"][x]
            return n is not None and int(n) > self.K
        return any(v is not None and int(v) > self.K for v in (self.P["t5 nsUp"][x], self.P["t5 nsDn"][x]))

    def ticks(self, price):
        return None if price is None or self.mintick is None else round(price / self.mintick)

    def records(self, x):
        n = self.P["t5 rN"][x]
        n = 0 if n is None else int(n)
        if n > self.M:
            return None
        return [tuple(self.P[f"t5 r{i} {f}"][x] for f in REC_FIELDS) for i in range(n)]


def parse_targets(spec):
    out = []
    for it in [s.strip() for s in (spec or "").split(",") if s.strip()]:
        name, _, base = it.partition("@")
        out.append((name.strip(), base.strip() or None))
    return out


def parse_seed(spec):
    out = []
    for it in [s.strip() for s in (spec or "").split(",") if s.strip()]:
        name, _, rest = it.partition("@")
        tgt, _, unit = rest.partition("/")
        unit = unit.strip() or "atr14"
        if not tgt.strip() or unit not in UNITS:
            raise EvalError(f"seed-law spec {it!r}: need NAME@TARGET/UNIT with UNIT in {sorted(UNITS)}")
        out.append((name.strip(), tgt.strip(), unit))
    return out


def parse_list(spec):
    return [s.strip() for s in (spec or "").split(",") if s.strip()]


TAIL_KINDS = ("m20", "notrun")


def parse_tail(items):
    """Tail-only entries (R-31): "NAME", "NAME@m20" (R-106 item 8: the M20 class, whose tail binds only under the
    length condition read from the later run's probe M20 fields; else NOT RUN) or "NAME@notrun" (R-95, DEV-48/DEV-54:
    reported, never counted as passed, e.g. the Reach and K4 gate fields). Returns [(name, kind)], kind None for R-31."""
    out = []
    for it in items:
        name, at, kind = it.rpartition("@")
        if at and kind.strip() in TAIL_KINDS:
            out.append((name.strip(), kind.strip()))
        else:
            out.append((it.strip(), None))
    return out


def side_spec(base):
    """A target entry "NAME@side:TUP/TDN" (R-106 item 9: the DOL side class over the two per-side target plots)."""
    if base is None or not base.startswith("side:"):
        return None
    up, sl, dn = base[5:].partition("/")
    if not sl or not up.strip() or not dn.strip():
        raise EvalError(f"DOL side spec {base!r}: need side:TARGET_UP/TARGET_DN")
    return up.strip(), dn.strip()


DEFAULT_TARGETS = "DOL Price,Swept DOL Price@DOL Price"
DEFAULT_SEED = "DOL Dist ATR [L2]@DOL Price/atr14"


def chart_only(inp):
    """A chart swing or a chart FVG (R-67): built from the chart's own bars, so it cannot predate a run's first bar."""
    return inp["src"] in CHART_SRC or (inp["src"] == SRC_IMB and inp["kind"] in FVG_KINDS)


def _rel_err(v, r):
    if v is None or r is None:
        return 0.0 if v is None and r is None else 1.0
    return abs(v - r) / max(abs(r), 1e-300)


# ------------------------------------------------------------------------------------------------------------------
# R-94: the Draw Score ring class (ARCH §20.2 R-94; VALIDATION_PLAN DEV-53; STEP_LOG "ARCHITECT RULING R-94")
# ------------------------------------------------------------------------------------------------------------------
RING_BARS = 500                       # ARCH §8.4: one slot per bar_index in [t - 499, t] (DS_RING)
RING_WARM = 513                       # R-18: slots from bar 513 by the run's own count (WARM_BARS)
RING_MIN = 100                        # DS_MIN: "DS —" below 100 values
RING_ENGINE = "t5 unit"               # the engine-bar mask: non-na on a bar the engine ran (S20: the probe carries it)
RING_CAUSES = ("P", "U", "S")         # Sigma takes R-67's P, U or S (W ends at j = 13)
_R9_LIMIT = 2.0 ** 53 / 1e9
# R-104 (1): the bound b is derived from the declared prior-cell static clause and the skip, never passed.
RING_B_NONE = RING_WARM + RING_BARS   # R-24: DS identical after 513 + 500 bars on a NONE chart, at any skip
RING_RESEARCH_MIN_SKIP = 1000         # R-61: a RESEARCH pair needs skip >= 1,000 AND the file's stated bound
# R-61's stated RESEARCH bounds, per file (name -> SHA-256 and b): ES 5m, from later bar 1,349. "Any other RESEARCH
# chart (EQIDX or ENERGY at <= 15m) needs a ref_s10 run on that file to state its own bound" before it is gated.
RING_STATED_BOUNDS = {
    "ES_5m.csv.gz": {"sha256": "f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c", "b": 1349},
}
PRIOR_STATIC = ("NONE", "RESEARCH")


def prior_static_of(symbol, tf, H):
    """R-100 / R-104 (1): the declared prior-cell static clause of a pair, "RESEARCH" or "NONE", by
    ref_s10_prior.prior_cell_static on the declared symbol (a run_pinets.mjs preset, ref_s3_atr.PRESETS), chart TF (as
    run_pinets.mjs --tf) and H. An unknown symbol or TF is an input error (fail-closed). Imports the references
    lazily (they need numpy); the rest of this module stays standard library."""
    ref = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref")
    if ref not in sys.path:
        sys.path.insert(0, ref)
    try:
        import ref_s3_atr as s3
        import ref_s10_prior as rp
    except ImportError as e:
        raise EvalError(f"the prior-cell static clause needs ref_s10_prior / ref_s3_atr ({e})")
    try:
        tf_ms, h = s3.tf_ms_of(tf), int(H)
    except (TypeError, ValueError):
        raise EvalError(f"prior-cell declaration: TF {tf!r} or H {H!r} not understood")
    const = s3.symbol_constants(symbol, tf_ms)
    if not const.get("preset"):
        raise EvalError(f"prior-cell declaration: unknown symbol {symbol!r} (R-100: an unknown symbol is an input error)")
    cls = rp.prior_asset_class(const.get("syminfo_root"), const.get("syminfo_type"))
    return "RESEARCH" if rp.prior_cell_static(cls, tf_ms // 1000, h) else "NONE"


def derive_ring_bound(static, skip, chart, ring_from=None):
    """R-104 (1): b from the declared static clause and the skip. NONE: 1,013 at any skip. RESEARCH: the file's
    stated R-61 bound (RING_STATED_BOUNDS, name and SHA-256), only with skip >= 1,000. Input errors (never PASS):
    an undeclared clause, a RESEARCH pair below skip 1,000, a RESEARCH file with no stated bound, a given ring_from
    that is not the derived b. Returns (b, how)."""
    if static not in PRIOR_STATIC:
        raise EvalError(f"the ring class needs the pair's declared prior-cell static clause (NONE or RESEARCH; R-100, "
                        f"R-104), got {static!r}: declare --symbol/--tf/--H or --prior-static")
    if static == "NONE":
        b, how = RING_B_NONE, "NONE: 513 + 500 (R-24)"
    else:
        st = RING_STATED_BOUNDS.get(chart.name)
        if st is None or (st.get("sha256") is not None and st["sha256"] != chart.sha256):
            raise EvalError(f"RESEARCH pair on {chart.name} (sha256 {chart.sha256}): the file has no stated R-61 bound "
                            f"(a ref_s10 run on that file must state it first; R-61, R-104)")
        if skip < RING_RESEARCH_MIN_SKIP:
            raise EvalError(f"RESEARCH pair at skip {skip}: R-61 needs skip >= {RING_RESEARCH_MIN_SKIP} (R-104)")
        b, how = int(st["b"]), f"RESEARCH: {chart.name}'s stated bound with skip >= {RING_RESEARCH_MIN_SKIP} (R-61)"
    if ring_from is not None and int(ring_from) != b:
        raise EvalError(f"--ring-from {ring_from} is not the derived b {b} ({how}; R-104: b is derived, never passed)")
    return b, how


def breakevens(bad, nonW, n):
    """R-103's break-even later-run lengths of one plot on one pair (reported beside every R-67 reading, not gated):
    cap n_L >= ceil(nonW / 0.02) + 13; tail (at most 20 disagreements in the last 1,000 bars) n_L >= 1,000 + the later
    bar after the 21st-latest disagreement (1,000 with 20 or fewer)."""
    kmax = int(round(TAIL * (1.0 - MIN_AGREE)))                    # 20
    tail = TAIL + bad[-(kmax + 1)] + 1 if len(bad) > kmax else TAIL
    cap = -(-nonW * 100 // int(round(CAP * 100))) + W0             # ceil(nonW / 0.02) + 13, exact in integers
    return {"n_later": n, "nonW": nonW, "cap_breakeven": cap, "tail_breakeven": tail}


def parse_ring(spec):
    """'DS@TARGET/LOGIT,DS@TARGET/LOGIT' (the up side, then the down side) -> [(ds, target, logit), (ds, target, logit)]."""
    out = []
    for it in parse_list(spec):
        ds, _, rest = it.partition("@")
        tgt, _, lg = rest.partition("/")
        if not ds.strip() or not tgt.strip() or not lg.strip():
            raise EvalError(f"ring spec {it!r}: need DS@TARGET/LOGIT")
        out.append((ds.strip(), tgt.strip(), lg.strip()))
    if len(out) != 2:
        raise EvalError(f"ring spec: need two sides (up, down), got {len(out)}")
    return out


def _r9(x):
    # Pine's comparison operands rounded to nine fractional digits (refcommon.round9; TYPE 'float'); |x| >= 2^53/1e9 kept
    return x if abs(x) >= _R9_LIMIT else round(x * 1e9) / 1e9


def _count9(srt, v):
    """DOL §9's Pine form of #{x <= v} with the nine-digit `<=` (R-72 class (c)): r = binary_search_rightmost(m, v);
    c = r + 1 when round9(m[r]) <= round9(v), else r."""
    j = bisect.bisect_right(srt, v)
    r = j - 1 if j > 0 and srt[j - 1] == v else j
    return r + 1 if r < len(srt) and _r9(srt[r]) <= _r9(v) else r


def ds_bruteforce(vals_u, vals_d, ring_bars=RING_BARS, ds_min=RING_MIN, tv9=False):
    """The Draw Score brute force (ARCH §8.4, R-18; R-94 C1 and C4), standard library. vals_u / vals_d[u] is the value
    side up / down pushed on bar u, None for no push (an empty slot). On bar t the ring holds every value pushed on a
    bar in [t - ring_bars + 1, t] (a sorted list: insert with bisect, remove the slots of bar t - ring_bars);
    DS_side(t) = floor(100 * #{x <= v} / #R + 0.5) with v = vals_side[t] (rounded half up, R-18), when v is pushed and
    #R >= ds_min, else None. The count is raw (#{x <= v} = bisect_right: B2's mode on PineTS). With tv9=True the bars on
    which the nine-digit form (_count9) gives another DS are listed (R-72 class (c): reported, never attributing).
    Returns (ds_u, ds_d, ring_n, tv9_bars)."""
    n = len(vals_u)
    if len(vals_d) != n:
        raise EvalError("ds_bruteforce: the two sides differ in length")
    srt, ds_u, ds_d, ring_n, t9 = [], [None] * n, [None] * n, [0] * n, []
    for t in range(n):
        old = t - ring_bars
        if old >= 0:
            for x in (vals_u[old], vals_d[old]):
                if x is not None:
                    i = bisect.bisect_left(srt, x)
                    if i >= len(srt) or srt[i] != x:
                        raise EvalError(f"ds_bruteforce: slot value {x!r} of bar {old} not in the ring")
                    del srt[i]
        for x in (vals_u[t], vals_d[t]):
            if x is not None:
                if x != x:
                    raise EvalError(f"ds_bruteforce: NaN pushed on bar {t}")
                bisect.insort_right(srt, x)
        m = len(srt)
        ring_n[t] = m
        if m < ds_min:
            continue
        for v, out in ((vals_u[t], ds_u), (vals_d[t], ds_d)):
            if v is None:
                continue
            out[t] = int(math.floor(100.0 * bisect.bisect_right(srt, v) / m + 0.5))
            if tv9 and int(math.floor(100.0 * _count9(srt, v) / m + 0.5)) != out[t]:
                t9.append(t)
    return ds_u, ds_d, ring_n, sorted(set(t9))


def _ds_eq(a, b):
    # exact (DS is an integer; na equals na only)
    return (a is None and b is None) or (a is not None and b is not None and a == b)


def _status(v):
    # a target verdict as ring_eval reads it: True / False (older callers) or "PASS" / "FAIL" / NOT APPLICABLE
    return v if isinstance(v, str) else ("PASS" if v else "FAIL")


def ring_eval(FP, LP, s, ring, b, tcause, tpass, ring_bars=RING_BARS, warm=RING_WARM, ds_min=RING_MIN,
              engine=RING_ENGINE, keep_bars=True, subst=None):
    """R-94's ring class on one pair: FP / LP are the plot dicts of the full run F and the later run L (later bar j is
    F's bar s + j); ring = parse_ring's two sides (DS plot, target plot, eta* plot); b = the bound (derived by
    derive_ring_bound: 1,013 NONE, 1,349 RESEARCH with skip >= 1,000 on ES 5m; R-104 (1)); tcause = {target: {j: R-67
    cause}} (every attributed later bar), tpass = {target: R-67 status} ("PASS" / "FAIL" / NOT APPLICABLE, or a bool).

      slot (u, side)  the eta* a run exports on its bar u, pushed when u >= warm by the run's own count, u is an engine
                      bar (`engine` not na) and the side has T (eta* not na)
      Sigma           later slots u >= warm on which the side's target plot disagrees (`same`: na equals na only) and
                      R-67 attributes that disagreement as P, U or S (a key that differs at an equal price is not a
                      disagreement of the price plot, so never in Sigma)
      hybrid ring     on Sigma slots F's exported eta* and F's presence, elsewhere L's (copied, never recomputed)
      C1              each run's exported DS (both sides) equals ds_bruteforce over its own exported eta* on every bar,
                      and (R-104 (2), the presence check) on every warm engine bar of each run, per side, eta* is
                      present iff the side's target plot is not na (eta* without a target, or a target without eta*,
                      fails C1; the bars are reported)
      C3              R-67's verdict on both target plots (NOT APPLICABLE when R-103 does not read them on this pair)
      C4              on every later bar j >= b, ds_bruteforce over the hybrid ring equals F's exported DS, both sides
      sentinels       checker sentinels (R-101, R-105), each fails the pair: the raw / nine-digit split ("tv9-sentinel");
                      the window assert ("window-assert": a DS difference at j >= b with no Sigma slot in [j - 499, j],
                      which C1 and C4 exclude, so while they hold it names a checker defect); the no-sigma count (the
                      unattributed DS bars whose ring holds no Sigma slot) is the same sentinel's count, reported
      reported        "last attributed bar <= last Sigma slot + 499" (implied by C1 and C4; R-104 (3)), never gated
      status          FAIL when C1, C3 (FAIL) or C4 fails or a sentinel fires; else NOT APPLICABLE when C3 is NOT
                      APPLICABLE; else PASS. Only PASS attributes the DS differences at j >= b (fail-closed).
    `subst` is a test hook only: the substitution set of the hybrid ring ({target: set of later slots}; default Sigma).
    A set that differs from Sigma is a faulty checker (R-105's sentinel unit tests).
    C2 (eta* parity with ref_s10_prior.py, lvr from each run's own bars) is run by a behavioural script beside this."""
    nF, nL = len(FP[engine]), len(LP[engine])
    if nF != s + nL:
        raise EvalError(f"ring class: the later run ({nL} bars) is not the full run's ({nF} bars) suffix at {s}")
    for P, nm in ((FP, "full"), (LP, "later")):
        for side in ring:
            for t in side:
                if t not in P or len(P[t]) != len(P[engine]):
                    raise EvalError(f"ring class: {nm} run lacks plot {t!r} (or its length differs)")

    def pushed(P, x0, n, lg):
        e, v = P[engine], P[lg]
        return [v[x] if x >= warm and e[x] is not None and v[x] is not None else None for x in range(x0, x0 + n)]

    (dsU, tgU, lgU), (dsD, tgD, lgD) = ring
    rep = {"class": "ring", "b": b, "ring_bars": ring_bars, "warm": warm, "ds_min": ds_min, "compared": max(0, nL - b),
           "skip": s}
    # C1: each run's DS against the brute force over its own exported eta*, and eta* presence against the target's
    c1, t9, pres = {}, {}, {}
    for nm, P, nn in (("full", FP, nF), ("later", LP, nL)):
        bu, bd, _, tt = ds_bruteforce(pushed(P, 0, nn, lgU), pushed(P, 0, nn, lgD), ring_bars, ds_min, tv9=True)
        row = {}
        for dsn, bf in ((dsU, bu), (dsD, bd)):
            mm = [x for x in range(nn) if not _ds_eq(P[dsn][x], bf[x])]
            row[dsn] = {"mismatch": len(mm), "first": mm[:8]}
        c1[nm], t9[nm] = row, len(tt)
        pr, e = {}, P[engine]
        for tg, lg in ((tgU, lgU), (tgD, lgD)):
            en = [x for x in range(warm, nn) if e[x] is not None and P[lg][x] is not None and P[tg][x] is None]
            tn = [x for x in range(warm, nn) if e[x] is not None and P[lg][x] is None and P[tg][x] is not None]
            pr[tg] = {"eta_without_target": len(en), "target_without_eta": len(tn), "first": sorted(en + tn)[:8],
                      "warm_engine_bars": sum(1 for x in range(warm, nn) if e[x] is not None)}
        pres[nm] = pr
    ok_ds = all(r["mismatch"] == 0 for w in c1.values() for r in w.values())
    ok_pres = all(r["eta_without_target"] == 0 and r["target_without_eta"] == 0 for w in pres.values() for r in w.values())
    ok1 = ok_ds and ok_pres
    # C3: R-67 on the two target plots (R-103: NOT APPLICABLE off the whole milestone files)
    st3 = {t: _status(tpass[t]) for t in (tgU, tgD)}
    c3 = "FAIL" if "FAIL" in st3.values() else (NA if NA in st3.values() else "PASS")
    # Sigma: attributed target-price disagreements on warm later slots; the unattributed ones are listed (reported)
    sig, unatt_t = {}, {}
    for tg in (tgU, tgD):
        cs = tcause[tg]
        dis = [u for u in range(warm, nL) if not same(FP[tg][s + u], LP[tg][u])]
        sig[tg] = [u for u in dis if str(cs.get(u, "")).split(":")[0] in RING_CAUSES]
        sset = set(sig[tg])
        unatt_t[tg] = [u for u in dis if u not in sset]
    sigU, sigD = set(sig[tgU]), set(sig[tgD])
    subU, subD = (sigU, sigD) if subst is None else (set(subst.get(tgU, ())), set(subst.get(tgD, ())))
    Fu, Fd, Lu, Ld = pushed(FP, s, nL, lgU), pushed(FP, s, nL, lgD), pushed(LP, 0, nL, lgU), pushed(LP, 0, nL, lgD)
    hu = [Fu[u] if u in subU else Lu[u] for u in range(nL)]
    hd = [Fd[u] if u in subD else Ld[u] for u in range(nL)]
    # C4: the hybrid ring against F's exported DS on every later bar j >= b
    bu, bd, _, th = ds_bruteforce(hu, hd, ring_bars, ds_min, tv9=True)
    t9["hybrid"] = len([j for j in th if j >= b])
    c4, c4bars = {}, set()
    for dsn, bf in ((dsU, bu), (dsD, bd)):
        mm = [j for j in range(b, nL) if not _ds_eq(FP[dsn][s + j], bf[j])]
        c4[dsn] = {"mismatch": len(mm), "first": mm[:8], "last": mm[-1] if mm else None}
        c4bars |= set(mm)
    ok4 = not c4bars
    failed = [c for c, ok in (("C1", ok1), ("C3", c3 != "FAIL"), ("C4", ok4)) if not ok]
    if not ok_pres:
        failed.append("presence")             # R-104 (2): gated inside C1, named for the control stage (R-105)
    # DS differences between the runs; the Sigma window of each later bar
    allsig = sorted(sigU | sigD)
    unatt_all = sorted(set(unatt_t[tgU]) | set(unatt_t[tgD]))

    def has_in_window(lst, j):
        i = bisect.bisect_left(lst, j - ring_bars + 1)
        return i < len(lst) and lst[i] <= j

    ds_rep, post_all = {}, set()
    for dsn in (dsU, dsD):
        dif = [j for j in range(nL) if not _ds_eq(FP[dsn][s + j], LP[dsn][j])]
        pre, post = [j for j in dif if j < b], [j for j in dif if j >= b]
        post_all |= set(post)
        ds_rep[dsn] = {"diff_post": len(post), "diff_pre": len(pre), "last_pre": pre[-1] if pre else None,
                       "last_post": post[-1] if post else None, "first_post": post[:5],
                       "nonna_post": sum(1 for j in range(b, nL) if LP[dsn][j] is not None)}
    post_all = sorted(post_all)
    no_win = [j for j in post_all if not has_in_window(allsig, j)]
    defects = []
    if any(t9.values()):
        # R-101: in C1 and C4 the ranked value is in the ring, so the nine-digit count equals the raw one; a split is a
        # checker defect and fails the pair (never class (c))
        failed.append("tv9-sentinel")
        defects.append(f"raw / nine-digit count split {t9} (R-101)")
    if ok1 and ok4 and no_win:
        # R-105: C1 and C4 imply a Sigma slot in the ring of every differing bar j >= b; a miss is a checker defect
        failed.append("window-assert")
        defects.append(f"{len(no_win)} DS difference bar(s) at j >= b with no Sigma slot in [j - {ring_bars - 1}, j] while "
                       f"C1 and C4 hold (first {no_win[:5]}; R-105)")
    status = "FAIL" if failed else (NA if c3 == NA else "PASS")
    ok = status == "PASS"
    for dsn in (dsU, dsD):
        r = ds_rep[dsn]
        r["attributed"] = r["diff_post"] if ok else 0
        r["share_pct"] = round(100.0 * r["attributed"] / rep["compared"], 4) if rep["compared"] else 0.0
    unatt_ds = [] if ok else post_all
    no_sig = [j for j in unatt_ds if not has_in_window(allsig, j)]
    last_att = (post_all[-1] if post_all else None) if ok else None
    rep.update({
        "status": status, "pass": ok, "failed": failed,
        "clauses": {"C1": ok1, "C1_ds": ok_ds, "C1_presence": ok_pres, "C3": c3, "C4": ok4},
        "C1": c1, "C1_presence": pres, "C3": st3, "C4": c4,
        "sigma": {t: len(sig[t]) for t in (tgU, tgD)}, "sigma_last": allsig[-1] if allsig else None,
        "unatt_target_slots": {t: len(unatt_t[t]) for t in (tgU, tgD)},
        "ds": ds_rep, "last_attributed": last_att,
        "unattributed_ds_bars": len(unatt_ds),
        "unatt_ds_no_sigma_bars": len(no_sig),
        "c4_bars_with_unatt_target_slot": len([j for j in c4bars if has_in_window(unatt_all, j)]),
        "diff_post_without_sigma_in_ring": len(no_win),
        "tv9_split_bars": t9,
        "sentinels": {
            "tv9-sentinel": {"class": "checker sentinel (R-101)", "fired": "tv9-sentinel" in failed, "bars": t9},
            "window-assert": {"class": "checker sentinel (R-105)", "fired": "window-assert" in failed,
                              "bars": len(no_win), "read": "only while C1 and C4 hold"},
            "no-sigma": {"class": "checker sentinel (R-105; reported)", "count": len(no_sig),
                         "checker_defect": bool(no_sig) and ok1 and ok4},
        },
        "checker_defect": "; ".join(defects) if defects else None,
        "reported": {"last attributed <= last Sigma slot + %d" % (ring_bars - 1): {
            "class": "reported (implied by C1 and C4)", "last_attributed": last_att,
            "sigma_last": allsig[-1] if allsig else None,
            "holds": None if last_att is None else (bool(allsig) and last_att <= allsig[-1] + ring_bars - 1)}},
    })
    if subst is not None:
        rep["substitution_set_differs_from_sigma"] = (subU, subD) != (sigU, sigD)
    if keep_bars:
        rep["sigma_slots"] = {t: sig[t] for t in (tgU, tgD)}
        rep["unatt_ds_bars"] = unatt_ds
        rep["unatt_ds_no_sigma"] = no_sig
        rep["diff_post_bars"] = post_all
    return rep


def missing_timeframe(J):
    """VALIDATION_PLAN DEV-62: a run is NOT RUN with the cause "missing timeframe" when its meta lists a missing
    timeframe or an unknown ticker, or when it has no --lower file on a chart where R7 requests a lower timeframe (the
    probe's t5 r7k = chart TF / ltfTf > 1). Returns the reason or None."""
    meta = J.get("meta") or {}
    if meta.get("missing_timeframes"):
        return f"meta missing_timeframes {meta['missing_timeframes']}"
    if meta.get("unknown_tickers"):
        return f"meta unknown_tickers {meta['unknown_tickers']}"
    # a probe before S20 exports no t5 r7k: only the meta is read then (the S20 gate line requires t5 r7k through the
    # DOL side class's fields, SIDE_FIELDS)
    k = next((v for v in (J.get("plots") or {}).get("t5 r7k", []) if v is not None), None)
    if k is not None and k > 1 and not meta.get("lower"):
        return f"R7 requests a lower timeframe (k = {k:g}) and the run has no --lower file"
    return None


def r7_coverage(F, L, T0):
    """ARCH §20.2 R-112: a pair's session-derived fields are compared only where both runs' r7From are at or before the
    later run's first bar (T0). Returns (ok, detail)."""
    fr = [next((v for v in R.P.get("t5 r7From", []) if v is not None), None) for R in (F, L)]
    if "t5 r7From" not in F.P or "t5 r7From" not in L.P:
        # a probe before S20 (the S20 gate line requires t5 r7From through SIDE_FIELDS)
        return True, {"why": "not exported (a probe before S20): not read", "r7From": fr, "T0": T0}
    ok = all(v is not None and v <= T0 for v in fr)
    return ok, {"r7From": fr, "T0": T0}


def evaluate_pair(FJ, LJ, chart, targets=None, seed=None, tail_only=(), within=120, keep_bars=True, ring=None,
                  ring_from=None, prior_static=None):
    """R-67 / R-68 / R-31 on one (full run, later run) pair, and with `ring` (parse_ring's two sides) R-94's ring class
    from the bound b that derive_ring_bound derives from `prior_static` (the pair's declared prior-cell static clause,
    "NONE" or "RESEARCH") and the skip; a given `ring_from` must equal it (R-104). R-103: R-67's tail and cap (and the
    seed-law class and the ring's C3 that carry them) are read only when F covers the whole milestone file
    (chart.milestone, F from bar 0 holding every row); elsewhere they are NOT APPLICABLE. Returns the report dict:
    "status" PASS / FAIL / NOT APPLICABLE, "pass" (status == PASS)."""
    targets = parse_targets(DEFAULT_TARGETS) if targets is None else targets
    seed = parse_seed(DEFAULT_SEED) if seed is None else seed
    tail = parse_tail(tail_only)
    sides = {x: side_spec(b) for x, b in targets if side_spec(b)}
    F, L = Run(FJ, chart, "full"), Run(LJ, chart, "later")
    s = L.i0 - F.i0
    if s <= 0 or F.n != s + L.n:
        raise EvalError(f"the later run (first bar {L.i0}, {L.n} bars) is not a suffix of the full run (first bar {F.i0}, {F.n} bars)")
    ring_b = derive_ring_bound(prior_static, s, chart, ring_from) if ring else None
    full_file = chart.milestone and F.i0 == 0 and F.n == len(chart.t)
    why_na = None if full_file else (
        f"{chart.name} is not a milestone file of MILESTONE_FILES (name and SHA-256)" if not chart.milestone else
        f"the full run covers chart bars {F.i0}..{F.i0 + F.n - 1} of {len(chart.t)}, not the whole file")
    n, T0, T = L.n, L.t0, chart.t
    for R in (F, L):
        offs = {k: v for k, v in (R.J.get("offsets") or {}).items() if v}
        gated = {x for x, _ in targets} | {x for x, _, _ in seed} | {x for x, _ in tail}
        for up, dn in sides.values():
            gated |= {up, dn} | set(SIDE_FIELDS)
        if any(k == "m20" for _, k in tail):
            gated |= set(M20_FIELDS)
        if ring:
            gated |= {x for side in ring for x in side} | {RING_ENGINE}
        bad_off = sorted(set(offs) & gated)
        if bad_off:
            raise EvalError(f"{R.name}: gated plots with a plot offset {bad_off} (compare at the computing bar only)")
        for t in gated:
            if t not in R.P:
                raise EvalError(f"{R.name}: plot {t!r} missing")
    if F.layout != L.layout:
        raise EvalError(f"the runs use different probe layouts ({F.layout} full, {L.layout} later)")
    if F.r93 and (F.mintick is None or L.mintick is None or not same(F.mintick, L.mintick)):
        raise EvalError(f"t5 mintick differs or is missing ({F.mintick} full, {L.mintick} later)")
    tags, rules = F.tags, F.rules
    mtf = [m for m in (missing_timeframe(FJ), missing_timeframe(LJ)) if m]
    r7ok, r7det = r7_coverage(F, L, T0)
    rep = {"skip": s, "n_later": n, "T0": T0, "chart": chart.name, "within": within, "K": min(F.K, L.K), "M": min(F.M, L.M),
           "layout": F.layout, "tags": list(tags),
           "r67_reading": {"tail_and_cap": "APPLICABLE" if full_file else NA, "why": why_na, "chart": chart.name,
                           "chart_sha256": chart.sha256, "chart_rows": len(chart.t), "milestone_file": chart.milestone,
                           "full_first_bar": F.i0, "full_bars": F.n, "rule": "R-103"}}

    def xr(R, x):            # R-local index of later bar x
        return x + s if R is F else x

    # ---- checks reported beside the verdict ----
    ue = {}
    for R in (F, L):
        w = {}
        for u, title in (("atr14", "t5 atr14"), ("atr200", "t5 atr200"), ("atrE", "t5 atrE")):
            w[u] = max((_rel_err(R.P[title][x], R.U[u][x]) for x in range(R.n)), default=0.0)
        ue[R.name] = w
    rep["unit_recompute_max_rel"] = ue
    hid_bad = 0
    for R in (F, L):
        for x in range(R.n):
            for tg in tags:
                h = R.P[f"t5 {tg} hid"][x]
                if h is not None and abs(h) >= HID_MAX:
                    hid_bad += 1
    rep["hid_not_exact"] = hid_bad
    rep["max_nsN"] = max(int(v or 0) for R in (F, L) for v in R.P["t5 nsN"])
    rep["max_rN"] = max(int(v or 0) for R in (F, L) for v in R.P["t5 rN"])
    rep["ns_overflow_bars"] = {R.name: sum(1 for x in range(R.n) if R.overflow(x)) for R in (F, L)}
    if F.r93:
        rep["max_ns_side"] = max(int(v or 0) for R in (F, L) for k in ("t5 nsUp", "t5 nsDn") for v in R.P[k])
    rep["rec_overflow_bars"] = {R.name: sum(1 for v in R.P["t5 rN"] if v is not None and int(v) > R.M) for R in (F, L)}
    if "t5 nPool" in F.P and "t5 nPool" in L.P:
        rep["pool_size_differs_bars"] = sum(1 for x in range(n) if F.P["t5 nPool"][s + x] != L.P["t5 nPool"][x])

    def wS(inp):
        src, kind, formT = inp["src"], inp["kind"], inp["formT"]
        if kind in NO_WS_KINDS:
            return None                          # OB, breaker, opening gap: no wS, never P (R-93)
        if chart_only(inp):
            k = SW_P if src in CHART_SRC else 1
            i = chart.ix.get(formT)
            if i is None:
                return None                      # not on the chart axis: cannot be shown (fail-closed)
            return -math.inf if i - k < 0 else T[i - k]
        return inp["wT0"]

    def live(R, inp, x):
        """(ii) on R's own bars from max(confT, R's first bar) to R-local bar x."""
        if inp["confT"] is None or inp["price"] is None:
            return False
        a = chart.first_at_or_after(max(inp["confT"], R.t0))
        b = R.i0 + x
        if a is None or a > b:
            return True
        side = inp["side"]
        if side not in (1, -1):
            return False
        if inp["kind"] in ZONE_KINDS and inp["ce"] is not None:
            ce = inp["ce"]
            return chart.hmax(a, b) < ce if side == 1 else chart.lmin(a, b) > ce
        p = inp["price"]
        return chart.hmax(a, b) <= p if side == 1 else chart.lmin(a, b) >= p

    later_chart_pre = []
    p_overflow = [0]

    def P_cause(j, only=None):
        for x in (j, j - 1):
            if x < 0:
                continue
            for R, O in ((F, L), (L, F)):
                for tag in (only or tags):
                    inp = R.inp(tag, xr(R, x))
                    if inp is None:
                        continue
                    w = wS(inp)
                    if w is None or not (w < T0):
                        continue
                    if R is L and chart_only(inp):
                        later_chart_pre.append((j, x, tag, inp["src"], inp["kind"], inp["price"]))
                        continue
                    ns = O.nearset(xr(O, x), inp["side"])
                    if ns is None:
                        p_overflow[0] += 1
                        continue
                    if inp["q"] is None or inp["q"] in ns[0]:
                        continue
                    if not live(R, inp, xr(R, j)):   # (ii) through j, also for an input found on j - 1 (R-67)
                        continue
                    return f"P:{R.name[0].upper()}{tag}:src{inp['src']}:k{inp['kind']}"
        return None

    # ---- U: recorded unit straddles ----
    Uobj, unit_mismatch, rec_overflow = [], 0, set()
    # Hook consistency (reported, not gating): a record must sit on a bar whose pass (ejection / registry re-entry /
    # park re-entry, by the layout's rule codes) ran in that run.
    rec_without_pass, rec_bad_rule = 0, 0
    for x in range(n):
        for R, O in ((F, L), (L, F)):
            recs = R.records(xr(R, x))
            if recs is None:
                rec_overflow.add(x)
                continue
            for rule, hid, raw, unit, px in recs:
                if None in (rule, hid, raw, unit) or abs(hid) >= HID_MAX:
                    continue
                kind = rules.get(int(rule))
                if kind is None:
                    rec_bad_rule += 1
                    continue
                if R.P[PASS_FLAG[kind]][xr(R, x)] != 1:
                    rec_without_pass += 1
                ur = R.U["atrE"][xr(R, x)]
                if ur is None or ur <= 0 or abs(unit - ur) > TOL * abs(ur):
                    unit_mismatch += 1
                    continue
                uo = O.U["atrE"][xr(O, x)]
                if uo is None or uo <= 0:
                    continue
                # R-67's unit check binds both runs: the other run's exported atrE must equal its recomputed one
                if _rel_err(O.P["t5 atrE"][xr(O, x)], uo) > TOL:
                    unit_mismatch += 1
                    continue
                if kind == "eject":
                    if raw / unit > EJECT and raw / uo <= EJECT:
                        Uobj.append({"rule": "eject", "hid": hid, "x0": x, "keeper": O.name, "ratio": raw / unit, "ratio_other": raw / uo,
                                     "keeper_ej_ran": O.P["t5 ejRan"][xr(O, x)] == 1, "px": px})
                else:
                    flag = PASS_FLAG[kind]
                    if R.P[flag][xr(R, x)] == 1 and O.P[flag][xr(O, x)] == 1 and raw / unit <= REENTRY and raw / uo > REENTRY:
                        Uobj.append({"rule": kind, "hid": hid, "x0": x, "keeper": R.name,
                                     "ratio": raw / unit, "ratio_other": raw / uo, "px": px})
    rep["U_objects"] = Uobj
    rep["record_unit_mismatch"] = unit_mismatch
    rep["records_without_pass_flag"] = rec_without_pass
    rep["records_unknown_rule"] = rec_bad_rule
    rep["record_overflow_later_bars"] = len(rec_overflow)

    keeper_px_bad = [0]

    def keeper_holds(u, Kp, R, inp, x):
        """The keeper holds the object on later bar x: it is the keeper's own input, or its key is in the keeper's
        near-set keys (of the input's side). R-93 layout: at the record's price P, tick-exact (residual 1)."""
        if R is Kp:
            px_ok = (not F.r93) or (u["px"] is not None and Kp.ticks(inp["price"]) == Kp.ticks(u["px"]))
            if not px_ok:
                keeper_px_bad[0] += 1
            return px_ok
        sl = Kp.slots(xr(Kp, x), inp["side"])
        if sl is None:
            return False
        held = [q for q, k in sl if k == u["hid"]]
        if not held:
            return False
        if not F.r93:
            return True
        want = Kp.ticks(u["px"]) if u["px"] is not None else None
        if want is not None and any(q is not None and round(q) % 1000000000 == want for q in held):
            return True
        keeper_px_bad[0] += 1
        return False

    def U_cause(j, only=None):
        for u in Uobj:
            Kp = F if u["keeper"] == "full" else L
            for x in (j, j - 1):
                if x < u["x0"] or x < 0:
                    continue
                for R in (F, L):
                    for tag in (only or tags):
                        inp = R.inp(tag, xr(R, x))
                        if inp is None or inp["hid"] != u["hid"]:
                            continue
                        if keeper_holds(u, Kp, R, inp, x):
                            return f"U:{u['rule']}@{u['x0']}:{R.name[0].upper()}{tag}"
        return None

    def tail_pct(bad_set):
        tl = range(max(0, n - TAIL), n)
        nb = sum(1 for j in tl if j in bad_set)
        return round(100.0 * (len(tl) - nb) / len(tl), 3) if len(tl) else 100.0

    def summarize(name, cls, bad, cause, cap=True):
        bs = set(bad)
        un = [j for j in bad if j not in cause]
        att = [j for j in bad if j in cause]
        by = {}
        for c in cause.values():
            k = c if c.startswith("lag:") or c.startswith("tgt:") else c.split(":")[0]
            by[k] = by.get(k, 0) + 1
        comp = max(0, n - W0)
        nonW = [j for j in att if cause[j] not in ("W", "lag:W", "tgt:W")]
        r = {"class": cls, "n_dis": len(bad), "btc_all": bad[-1] + 1 if bad else 0, "by_cause": by,
             "attributed": len(att), "att_btc": att[-1] + 1 if att else 0, "unattributed": len(un),
             "unatt_btc": un[-1] + 1 if un else 0, "unatt_episodes": episodes(un)[:20], "att_episodes": episodes(att)[:20],
             "tail_agree_pct": tail_pct(bs)}
        if cap:
            r["cap_share_pct"] = round(100.0 * len(nonW) / comp, 4) if comp else 0.0
        # R-103: the tail and the cap are read only on the whole milestone file; the break-evens are reported beside
        be = breakevens(bad, len(nonW), n)
        if not cap:
            be.pop("cap_breakeven")
        r["breakevens"] = be
        tail_cap_ok = r["tail_agree_pct"] >= 100 * MIN_AGREE and (not cap or r["cap_share_pct"] <= 100 * CAP)
        r["tail_cap"] = ("PASS" if tail_cap_ok else "FAIL") if full_file else NA
        if r["unatt_btc"] > within:
            r["status"] = "FAIL"                       # the 2H rule on unattributed bars is read on every pair
        elif not full_file:
            r["status"] = NA
        else:
            r["status"] = "PASS" if tail_cap_ok else "FAIL"
        r["pass"] = r["status"] == "PASS"
        if keep_bars:
            r["unatt_bars"], r["bad_bars"] = un, bad
            # every attributed bar with its cause (R-94 item 1(a): the ring class's Sigma needs all of them)
            r["causes"] = {str(j): cause[j] for j in att}
        return r

    def side_class(name, spec, bad, causes):
        """R-106 item 9 with R-148's start point (ARCH §20.2, 2026-12-18; S17's shown-target hold R-142 replaced
        R-19's side hold, so the S16 class is void). "DOL side" (t5 czSide) is the shown target's side. A disagreement
        on later bar j >= 13 is attributed to "hold phase (R-142)" (cause "H") only when, on the episode [a, b] of bars
        where the two runs' shown targets (t5 T hid) differ that holds j: (i) on every bar of [a, b] both runs show a
        target and each run's shown target is live in both runs' pools (a member of the near set of its side: live, d
        <= RETAIN_HI); (ii) each run's R-142 replay (hold_replay, from its own probe) reproduces its export on every
        engine bar of [a, b + 1]; and (iii) the episode ends on bar b + 1 < n where a run starts a new hold (t5 hStartB
        equal to the bar) and each run has started one in [a, b + 1]. j < 13 is W. Otherwise R-67's own causes for the
        side (side_r67: either side target plot's R-67 cause on j, else P / U on T) attribute j; a bar left over is
        "H-carry" when R-148's (i)-(iii) hold on [k + 1, b] (the starts of (iii) counted from k), k the last bar of
        the episode before j that R-67 explains (STEP_LOG S20a deviation 2). Everything else is unattributed (fail closed), and the 2H rule applies.
        A replay mismatch on any engine bar of either run fails the class (R-148: "a planted control (hCh off by one
        on one bar) must FAIL"), whatever the episodes."""
        up, dn = spec
        for t in (up, dn):
            if t not in causes or dict(targets).get(t) is not None:
                raise EvalError(f"DOL side class {name!r}: {t!r} is not a primary target plot (pass it in --targets)")
        PF, PL = F.P, L.P
        mt = F.mintick
        if mt is None:
            raise EvalError("DOL side class: t5 mintick is missing")

        def near_of(R, off):
            def f(x, side):
                ns = R.nearset(x, side) if side in (1, -1) else None
                return None if ns is None else ns[1]
            return f

        repF = hold_replay(PF, chart.h[F.i0:F.i0 + F.n], chart.l[F.i0:F.i0 + F.n], mt, near_of(F, 0))
        repL = hold_replay(PL, chart.h[L.i0:L.i0 + L.n], chart.l[L.i0:L.i0 + L.n], mt, near_of(L, s))

        def iv(v):
            return 0 if v is None else int(round(v))

        kd = [j for j in range(n) if PF["t5 T hid"][s + j] != PL["t5 T hid"][j]]
        ep_of = {}
        for a_, b_ in episodes(kd):
            for j in range(a_, b_ + 1):
                ep_of[j] = (a_, b_)
        ep_ok = {}

        def starts(j):
            return (PF["t5 hStartB"][s + j] is not None and iv(PF["t5 hStartB"][s + j]) == s + j,
                    PL["t5 hStartB"][j] is not None and iv(PL["t5 hStartB"][j]) == j)

        def judge(a_, b_, from_=None):
            for k in range(a_, b_ + 1):
                tf, tl = PF["t5 T hid"][s + k], PL["t5 T hid"][k]
                if tf is None or tl is None:
                    return "a run shows no target in the episode"
                for hid, sd in ((tf, iv(PF["t5 czSide"][s + k])), (tl, iv(PL["t5 czSide"][k]))):
                    for R, x in ((F, s + k), (L, k)):
                        ns = R.nearset(x, sd)
                        if ns is None:
                            return "(i) a near set is unrecorded (overflow)"
                        if hid not in ns[1]:
                            return "(i) a shown target is not live in both runs' pools"
            for k in range(a_, min(b_ + 1, n - 1) + 1):
                if (s + k) in repF or k in repL:
                    return "(ii) the R-142 replay does not reproduce a run's export"
            # (iii) "the disagreement ends on the first engine bar where both runs start a new hold", read as: the
            # episode ends on a bar b + 1 < n on which a run starts a new hold, and each run has started a new hold in
            # [a, b + 1] (a hold carry: in [k, b + 1], the hold it carries began on k). STEP_LOG S20a deviation 2:
            # converging runs restart on consecutive bars as often as on the same bar, and two starts on one bar can
            # differ through the hold's own memory (the dolHit set), so neither is a failure by itself.
            if b_ + 1 >= n:
                return "(iii) the episode does not end before the last bar"
            f0 = a_ if from_ is None else from_
            st = [[k for k in range(f0, b_ + 2) if starts(k)[r]] for r in (0, 1)]
            if not any(starts(b_ + 1)) or not all(st):
                return "(iii) the episode does not end where both runs have started a new hold"
            return None

        def side_r67(j):
            """R-67's own causes for the side (R-106 item 9 (a), kept beside R-148): the cause R-67 gave either side
            target plot on bar j (P, U, S or R-112's R7; the side is the side of one of the two shown targets), else
            P or U on the probe's shown-target input T."""
            for t in (up, dn):
                c = causes[t].get(j)
                if c and c != "W":
                    return c
            if "T" not in tags:
                return None
            c = P_cause(j, ("T",)) or U_cause(j, ("T",))
            if c is None and not r7ok and any(
                    (R.inp("T", xr(R, j)) or {}).get("src") in SESS_SRC and
                    (R.inp("T", xr(R, j)) or {}).get("hid") != (O.inp("T", xr(O, j)) or {}).get("hid")
                    for R, O in ((F, L), (L, F))):
                c = "R7"                           # R-112, as on the target plots: a session-sourced shown target
            return c

        cause, why, carry, att67, sub_ok = {}, {}, [], {}, {}
        for j in bad:
            if j < W0:
                cause[j] = "W"
                continue
            e = ep_of.get(j)
            if e is None:
                why[j] = "the sides differ with equal shown targets"
                continue
            if e not in ep_ok:
                ep_ok[e] = judge(*e)
            if ep_ok[e] is None:
                cause[j] = "H"
                continue
            # R-148's condition (i) excludes the bars R-67 explains from "hold phase"; they are R-67's, not the hold's
            c = side_r67(j)
            if c:
                cause[j] = c
            else:
                carry.append(j)
        for j in carry:
            # Hold carry (STEP_LOG S20a deviation 2): after the last bar of the episode on which R-67 explains a
            # shown-target difference, the runs' holds diverge from different held targets; R-148's three conditions
            # are judged on the rest of the episode [k + 1, b]. No such bar before j: the episode's own reason stands.
            a_, b_ = ep_of[j]
            for x in range(a_, j):
                if x not in att67:
                    att67[x] = x >= W0 and bool(side_r67(x))
            k = max((x for x in range(a_, j) if att67[x]), default=None)
            if k is None:
                why[j] = ep_ok[(a_, b_)]
                continue
            if (k + 1, b_) not in sub_ok:
                sub_ok[(k + 1, b_)] = judge(k + 1, b_, k)
            if sub_ok[(k + 1, b_)] is None:
                cause[j] = "H-carry"
            else:
                why[j] = "hold carry " + sub_ok[(k + 1, b_)]
        rmF = sorted(repF.items())
        rmL = sorted(repL.items())
        rep_ = {"side_targets": [up, dn], "class": "R-148",
                "unattributed_reasons": {k: sum(1 for v in why.values() if v == k) for k in set(why.values())},
                "target_key_episodes": len(episodes(kd)), "target_key_diff_bars": len(kd),
                "episodes_attributed": sum(1 for v in ep_ok.values() if v is None),
                "hold_carry": {"bars": sum(1 for v in cause.values() if v == "H-carry"),
                               "sub_episodes": [{"a": k[0], "b": k[1], "why": v} for k, v in sorted(sub_ok.items())][:40]},
                "episodes_unattributed": [{"a": k[0], "b": k[1], "why": v} for k, v in sorted(ep_ok.items()) if v is not None][:40],
                "replay_mismatch": {"full": len(rmF), "later": len(rmL),
                                    "first_full": [{"bar": x, "why": w} for x, w in rmF[:8]],
                                    "first_later": [{"bar": x, "why": w} for x, w in rmL[:8]]}}
        return cause, rep_

    plots, causes, r7bars = {}, {}, {}
    # ---- R-67: the target plots (primary first, then the lagged ones) ----
    for name, base in sorted(targets, key=lambda t: 0 if t[1] is None else 2 if side_spec(t[1]) else 1):
        bad = [j for j in range(n) if not same(F.P[name][s + j], L.P[name][j])]
        cause = {}
        if base is None:
            for j in bad:
                if j < W0:
                    cause[j] = "W"
                    continue
                c = P_cause(j) or U_cause(j)
                if c:
                    cause[j] = c
            direct = dict(cause)
            ep = {}
            for a, b in episodes(bad):
                for j in range(a, b + 1):
                    ep[j] = a
            for j in bad:
                if j not in cause and any(jj in direct and ep.get(jj) == ep[j] for jj in range(j - CSEL, j)):
                    cause[j] = "S"
            if not r7ok:
                # R-112: a disagreement whose differing input is a session H/L object is NOT RUN ("R7 coverage"): the
                # bar is not compared (cause "R7", reported per plot and in the pair verdict, never counted as agreeing)
                for j in bad:
                    if j not in cause and any(
                            (R.inp(tg, xr(R, j)) or {}).get("src") in SESS_SRC and
                            (R.inp(tg, xr(R, j)) or {}).get("hid") != (O.inp(tg, xr(O, j)) or {}).get("hid")
                            for tg in tags for R, O in ((F, L), (L, F))):
                        r7bars.setdefault(name, []).append(j)
                        cause[j] = "R7"
        elif name in sides:
            cause, side_rep = side_class(name, sides[name], bad, causes)
        else:
            if base not in causes:
                raise EvalError(f"target {name!r}: base {base!r} is not a primary target")
            bc = causes[base]
            for j in bad:
                if (j - 1) in bc:
                    cause[j] = "lag:" + bc[j - 1].split(":")[0]
        causes[name] = cause
        plots[name] = summarize(name, "target", bad, cause)
        nr7 = sum(1 for c in cause.values() if c.split(":")[-1] == "R7")
        if nr7:
            # R-112 (S20 reading, STEP_LOG S20a deviation 3): these bars are NOT RUN, excluded from the plot's verdict;
            # the pair verdict names them, so a pair that passes on the compared bars reads "PASS (R7 coverage ...)"
            plots[name]["r7_coverage_not_run_bars"] = nr7
        if name in sides:
            plots[name].update(side_rep)
            rm = side_rep["replay_mismatch"]
            if rm["full"] or rm["later"]:
                # R-148: a run whose R-142 replay does not reproduce its export fails the class (PC-HOLD1)
                plots[name]["status"], plots[name]["pass"] = "FAIL", False
                plots[name]["replay_fail"] = True
    # ---- R-68: the seed-law plots (R-119: every tolerance tau read as max(tau, E), E the 10-decimal export bound) ----
    for name, tgt, unit in seed:
        if tgt not in causes:
            raise EvalError(f"seed-law plot {name!r}: its target {tgt!r} is not a primary target plot")
        Uc = UNITS[unit]
        uF, uL = F.U[unit], L.U[unit]
        tbad = {j for j in range(n) if not same(F.P[tgt][s + j], L.P[tgt][j])}
        bad = [j for j in range(n) if not same(F.P[name][s + j], L.P[name][j])]

        def seed_class(floor):
            """R-68 with R-119's floors (floor=True) or the frozen form (V-6). Returns cause, why, n*, floor-bound bars."""
            fl = (lambda t, e: max(t, e)) if floor else (lambda t, e: t)
            binds = set()
            nstar = None
            for j in range(Uc["first"], n):
                a, b = uF[s + j], uL[j]
                if a is not None and b is not None and abs(b - a) <= fl(TOL * a, 2 * EXPORT_Q):
                    nstar = j
                    break
            cause, why = {}, {}
            for j in bad:
                if j in tbad:
                    if j in causes[tgt]:
                        cause[j] = "tgt:" + causes[tgt][j].split(":")[0]
                    continue
                if j < Uc["from"]:
                    why[j] = "before the seed-law start"
                    continue
                xf, xl, pt = F.P[name][s + j], L.P[name][j], F.P[tgt][s + j]
                a, b, a1, b1 = uF[s + j], uL[j], uF[s + j - 1], uL[j - 1]
                if None in (xf, xl, pt, a, b, a1, b1) or a <= 0 or b <= 0:
                    why[j] = "na operand"
                    continue
                eF, eL = F.P[Uc["plot"]][s + j], L.P[Uc["plot"]][j]
                if eF is None or eL is None or abs(eF - a) > fl(TOL * a, EXPORT_Q) or abs(eL - b) > fl(TOL * b, EXPORT_Q):
                    why[j] = "exported unit != recomputed"
                    continue
                cl = chart.c[L.i0 + j]
                tx = [(TOL * max(1.0, abs(x)), EXPORT_Q + EXPORT_Q * (1.0 + abs(x)) / u) for x, u in ((xf, a), (xl, b))]
                ts = (TOL * a, 2 * EXPORT_Q)
                if any(e > t for t, e in tx + [ts, (TOL * a, EXPORT_Q), (TOL * b, EXPORT_Q)]):
                    binds.add(j)
                if abs(xf - abs(pt - cl) / a) > fl(*tx[0]) or abs(xl - abs(pt - cl) / b) > fl(*tx[1]):
                    why[j] = "numerator identity"
                    continue
                if abs((b - a) - Uc["alpha"] * (b1 - a1)) > fl(*ts):
                    why[j] = "seed law"
                    continue
                if nstar is None or nstar > Uc["ceil"] or not j < nstar:
                    why[j] = "j >= n* or n* above the ceiling"
                    continue
                cause[j] = "seed"
            return cause, why, nstar, binds

        cause, why, nstar, binds = seed_class(True)
        r = summarize(name, "seed-law", bad, cause, cap=False)
        nr7 = sum(1 for c in cause.values() if c == "tgt:R7")
        if nr7:
            # R-68: X takes its target's verdict, so a target bar that is NOT RUN for R-112 is NOT RUN on X too
            r["r7_coverage_not_run_bars"] = nr7
        r.update({"unit": unit, "alpha": Uc["alpha"], "nstar": nstar, "nstar_ceiling": Uc["ceil"],
                  "unattributed_reasons": {k: sum(1 for v in why.values() if v == k) for k in set(why.values())},
                  "r119_floor_binds_bars": len(binds), "r119_floor_binds_first": sorted(binds)[:10]})
        if binds:
            # R-119 / V-6: a pair whose floor binds is also reported under the frozen form
            fc, fw, fn, _ = seed_class(False)
            fr = summarize(name, "seed-law (frozen, V-6)", bad, fc, cap=False)
            r["frozen_reading"] = {"status": fr["status"], "unattributed": fr["unattributed"], "unatt_btc": fr["unatt_btc"],
                                   "nstar": fn, "unattributed_reasons": {k: sum(1 for v in fw.values() if v == k) for k in set(fw.values())}}
        plots[name] = r
    # ---- R-106 item 8: the M20 length condition, read from the later run's probe M20 fields ----
    m20 = None
    if any(k == "m20" for _, k in tail):
        m20 = m20_length(L, n)
        rep["m20_length"] = m20
    # ---- R-31: tail-only (R-106 item 8: the M20 class binds only under the length condition; R-95: NOT RUN) ----
    for name, kind in tail:
        bad = [j for j in range(n) if not same(F.P[name][s + j], L.P[name][j])]
        eps = episodes(bad)
        r = {"class": "tail-only" if kind is None else f"tail-only ({kind})", "n_dis": len(bad), "btc_all": bad[-1] + 1 if bad else 0,
             "tail_agree_pct": tail_pct(set(bad)), "episodes": len(eps), "longest_episode": max((b - a + 1 for a, b in eps), default=0),
             "agree_pct_run": round(100.0 * (n - len(bad)) / n, 4), "last_diff_bar": bad[-1] if bad else None}
        tail_ok = r["tail_agree_pct"] >= 100 * MIN_AGREE
        if kind == "notrun" or (kind == "m20" and not m20["binds"]):
            r["tail_result"] = "PASS" if tail_ok else "FAIL"
            r["status"], r["pass"] = NOT_RUN, False   # reported, never counted as passed (R-95; R-106 item 8)
            r["why_not_run"] = "R-95 (DEV-48/DEV-54): NOT RUN on every SUT-P dataset" if kind == "notrun" else m20["why"]
        else:
            r["pass"] = tail_ok
            r["status"] = "PASS" if r["pass"] else "FAIL"   # R-31's tail: not R-67's, so R-103 does not touch it
        plots[name] = r
    rep["later_chart_prestart_inputs"] = len(later_chart_pre)
    rep["later_chart_prestart_sample"] = later_chart_pre[:8]
    rep["p_inputs_skipped_ns_overflow"] = p_overflow[0]
    rep["U_keeper_price_mismatch"] = keeper_px_bad[0]
    rep["plots"] = plots
    sts = [p["status"] for p in plots.values()]
    # ---- R-94: the Draw Score ring class (the targets' R-67 verdicts carried through the ring) ----
    if ring:
        prim = {x for x, bse in targets if bse is None}
        for _, tgt, _ in ring:
            if tgt not in prim:
                raise EvalError(f"ring class: target {tgt!r} is not a primary target plot (pass it in --targets)")
        rep["ring"] = ring_eval(F.P, L.P, s, ring, ring_b[0], {t: causes[t] for _, t, _ in ring},
                                {t: plots[t]["status"] for _, t, _ in ring}, keep_bars=keep_bars)
        rep["ring"]["b_derived"] = {"b": ring_b[0], "how": ring_b[1], "prior_static": prior_static, "skip": s,
                                    "ring_from_given": ring_from}
        sts.append(rep["ring"]["status"])
    rep["status"] = "FAIL" if "FAIL" in sts else (NA if NA in sts else "PASS")   # NOT RUN never fails nor passes a plot
    # R-112 / DEV-62: a pair with a session-derived disagreement under incomplete R7 coverage, or a run with a missing
    # timeframe, is NOT RUN, never a pass
    rep["r7_coverage"] = dict(r7det, ok=r7ok, not_run_bars={k: len(v) for k, v in r7bars.items()})
    rep["missing_timeframe"] = mtf
    if mtf:
        rep["status"], rep["why_not_run"] = NOT_RUN, f"{MISSING_TF}: {'; '.join(mtf)}"
    r7n = {k: p["r7_coverage_not_run_bars"] for k, p in plots.items() if p.get("r7_coverage_not_run_bars")}
    rep["pass"] = rep["status"] == "PASS"
    # DEV-56 (VALIDATION_PLAN, M20 class): on a pair where the M20 class does not bind, the pair verdict is
    # "PASS (M20 NOT RUN)", never reported as PASS; it carries the agreement share and the last differing bar
    nr = [(k, p) for k, p in plots.items() if p["class"] == "tail-only (m20)" and p["status"] == NOT_RUN]
    notes = []
    if nr:
        rep["m20_not_run"] = {"min_tail_agree_pct": min(p["tail_agree_pct"] for _, p in nr),
                              "last_diff_bar": max((p["last_diff_bar"] for _, p in nr if p["last_diff_bar"] is not None), default=None)}
        if rep["status"] == "PASS":
            notes.append(f"M20 NOT RUN: lowest M20 tail agreement {rep['m20_not_run']['min_tail_agree_pct']} %, "
                         f"last differing later bar {rep['m20_not_run']['last_diff_bar']}")
    if r7n:
        # R-112: the session-derived bars are NOT RUN ("R7 coverage"), never a pass; the verdict names them
        rep["r7_not_run"] = r7n
        notes.append(f"{R7_COVERAGE} NOT RUN on {sum(r7n.values())} plot bar(s): " + ", ".join(f"{k} {v}" for k, v in r7n.items()))
    rep["verdict"] = rep["status"] + (f" ({'; '.join(notes)})" if notes else "")
    return rep


def m20_length(L, n):
    """R-106 item 8's length condition on the later run L (n bars): at the first bar of the tail window t0 = max(0,
    n - 1,000), every tercile's k = H ring is full (W_g = 33·H values) and has been full on every bar of the last
    N_cov·S + H bars up to t0 (so it must have been full since bar t0 - (N_cov·S + H) of the later run, which must
    exist). Read from the probe's M20 fields ("t5 m20 nH0/nH1/nH2", "t5 m20 H/WG/S/Ncov"). Returns {"binds", "why", ...}."""
    P = L.P
    t0 = max(0, n - TAIL)
    vals = [P[k][t0] for k in ("t5 m20 H", "t5 m20 WG", "t5 m20 S", "t5 m20 Ncov")]
    if None in vals:
        return {"binds": False, "why": "the probe's M20 constants are na at the tail start", "t0": t0}
    H, WG, S, Ncov = (int(round(v)) for v in vals)
    need = Ncov * S + H
    full = [all(P[k][x] is not None and int(round(P[k][x])) >= WG for k in ("t5 m20 nH0", "t5 m20 nH1", "t5 m20 nH2")) for x in range(n)]
    x_f = None                       # the first bar of the run of full bars that reaches t0
    if full[t0]:
        x_f = t0
        while x_f > 0 and full[x_f - 1]:
            x_f -= 1
    held = None if x_f is None else t0 - x_f
    binds = x_f is not None and held >= need
    sizes = [None if P[k][t0] is None else int(round(P[k][t0])) for k in ("t5 m20 nH0", "t5 m20 nH1", "t5 m20 nH2")]
    why = None if binds else (f"at the tail start (later bar {t0}) the k = H rings hold {sizes} of W_g = {WG}" if x_f is None else
                              f"the k = H rings are full from later bar {x_f}, {held} bars before the tail start {t0} (< N_cov·S + H = {need})")
    return {"binds": binds, "why": why, "t0": t0, "H": H, "WG": WG, "S": S, "Ncov": Ncov, "need": need,
            "ring_sizes_t0": sizes, "full_from": x_f, "full_for": held,
            "first_full_bar": next((x for x in range(n) if full[x]), None)}


# ------------------------------------------------------------------------------------------------------------------
# the control stage and the milestone
# ------------------------------------------------------------------------------------------------------------------
def selection_diff(JA, JB):
    """Bars where the selection inputs (presence, key, (src, kind, state, price); R-93 also the challenger counts) of
    two runs on the same bars differ. Both runs must carry the same probe tags."""
    PA, PB = JA["plots"], JB["plots"]
    if JA["times"] != JB["times"]:
        raise EvalError("selection_diff: the runs cover different bars")
    ta = [t for t in ALL_TAGS if f"t5 {t} hid" in PA]
    tb = [t for t in ALL_TAGS if f"t5 {t} hid" in PB]
    if ta != tb or not ta:
        raise EvalError(f"selection_diff: the runs carry different selection inputs ({ta} vs {tb})")
    # R-148 (S20): the hold's state counts as a selection input, so a control that only changes hCh (PC-HOLD1) is exercised
    extra = [k for k in ("t5 chUp", "t5 chDn", "t5 hCh", "t5 T hid") if k in PA and k in PB]
    nb, first = 0, None
    for x in range(len(JA["times"])):
        diff = any(PA[k][x] != PB[k][x] for k in extra)
        if not diff:
            for tg in ta:
                if PA[f"t5 {tg} hid"][x] != PB[f"t5 {tg} hid"][x] or PA[f"t5 {tg} q"][x] != PB[f"t5 {tg} q"][x]:
                    diff = True
                    break
        if diff:
            nb += 1
            first = x if first is None else first
    return nb, first


def control_detection(ctrl, twin, target_names):
    """R-67 / DEV-52: detected when the control's verdict fails, or when a target plot has an unattributed disagreement
    j >= 13 on a bar where the twin has none (same file and skip)."""
    new = {}
    for sig in target_names:
        tw = set(twin["plots"][sig]["unatt_bars"])
        new[sig] = sorted(j for j in ctrl["plots"][sig]["unatt_bars"] if j >= W0 and j not in tw)
    if ctrl.get("status") == NA:
        raise EvalError("control detection on a NOT APPLICABLE pair (R-103: no control stage is read on it)")
    det = ctrl["status"] == "FAIL" or any(new.values())   # a NOT RUN pair (R-112, DEV-62) is no detection
    return det, new


def _load(path, cache):
    if path not in cache:
        if not os.path.exists(path):
            raise EvalError(f"missing run {path}")
        with open(path) as f:
            cache[path] = json.load(f)
    return cache[path]


def milestone(manifest, runs_dir, data, skips, targets, seed, tail_only, within, log=print):
    """The control stage, then the unmodified copy's verdict. Returns (status, report); status PASS, FAIL or BLOCKED."""
    charts = {ds: Chart.load(p) for ds, p in data.items()}
    tnames = [t for t, _ in targets]
    variants = manifest["variants"]
    res = {"skips": skips, "within": within, "targets": tnames, "seed": [x for x, _, _ in seed], "tail_only": list(tail_only),
           "variants": {}, "controls": {}, "twins": {}}
    pair_cache = {}

    def run_path(v, ds, s):
        return os.path.join(runs_dir, f"{v}_{ds}_s{s}.json")

    def pair(v, ds, s):
        key = (v, ds, s)
        if key not in pair_cache:
            cache = {}
            FJ, LJ = _load(run_path(v, ds, 0), cache), _load(run_path(v, ds, s), cache)
            pair_cache[key] = evaluate_pair(FJ, LJ, charts[ds], targets, seed, tail_only, within)
        return pair_cache[key]

    def brief(r):
        out = {"pass": r["pass"], "status": r["status"], "r67_reading": r["r67_reading"], "max_nsN": r["max_nsN"], "max_rN": r["max_rN"], "U_objects": len(r["U_objects"]),
               "later_chart_prestart_inputs": r["later_chart_prestart_inputs"], "unit_recompute_max_rel": r["unit_recompute_max_rel"],
               "ns_overflow_bars": r["ns_overflow_bars"], "rec_overflow_bars": r["rec_overflow_bars"],
               "record_unit_mismatch": r["record_unit_mismatch"], "layout": r["layout"],
               "records_without_pass_flag": r["records_without_pass_flag"], "records_unknown_rule": r["records_unknown_rule"],
               "U_keeper_price_mismatch": r["U_keeper_price_mismatch"], "plots": {}}
        for k, p in r["plots"].items():
            out["plots"][k] = {kk: vv for kk, vv in p.items() if kk not in ("unatt_bars", "bad_bars", "causes")}
        return out

    # 0. R-103: every pair of the stage must read R-67's tail and cap (the whole milestone files); a NOT APPLICABLE
    # pair is no result, so the stage is not read on it
    blocked = []
    na_pairs, why = [], None
    for v, vv in sorted(variants.items()):
        for ds in vv["datasets"]:
            for s in skips:
                r = pair(v, ds, s)
                if r["status"] == NA:
                    na_pairs.append(f"{v} {ds} skip {s}")
                    why = why or r["r67_reading"]["why"]
                elif r["status"] == NOT_RUN and (v == "unmod" or variants[v]["role"] != "control"):
                    na_pairs.append(f"{v} {ds} skip {s} (NOT RUN: {r.get('why_not_run')})")
                    why = why or r.get("why_not_run")
    if na_pairs:
        blocked.append(f"NOT APPLICABLE (R-103): {len(na_pairs)} pair(s) do not cover a whole milestone file "
                       f"({na_pairs[:4]}; {why}); no control stage or verdict is read on them")
        res["blocked"], res["status"], res["unmodified_pass"] = blocked, "BLOCKED", False
        for b in blocked:
            log(f"  BLOCKED: {b}")
        log("T5 MILESTONE (R-67/R-68/R-31): BLOCKED")
        return "BLOCKED", res
    # 1. the reference copies: the unmodified copy and every twin must PASS
    refs = sorted({c.get("twin", "unmod") for c in variants.values() if c["role"] == "control"} | {"unmod"})
    for v in refs:
        vv = variants[v]
        for ds in vv["datasets"]:
            for s in skips:
                r = pair(v, ds, s)
                res["twins" if v != "unmod" else "variants"].setdefault(v, {})[f"{ds} s{s}"] = brief(r)
                if v != "unmod" and not r["pass"]:
                    blocked.append(f"twin {v} FAILS on {ds} skip {s}: its control cannot be read")
    # 2. the controls (before the unmodified verdict is read)
    log("Control stage (ARCH §20.2 R-67; VALIDATION_PLAN DEV-50, DEV-52): every control must FAIL and be exercised")
    for v in sorted(k for k, c in variants.items() if c["role"] == "control"):
        c = variants[v]
        tw = c.get("twin", "unmod")
        det_at, exer, rows, clause_miss = [], 0, {}, []
        for ds in c["datasets"]:
            cache = {}
            nd, _ = selection_diff(_load(run_path(v, ds, 0), cache), _load(run_path(tw, ds, 0), cache))
            exer += nd
            for s in skips:
                rc, rt = pair(v, ds, s), pair(tw, ds, s)
                cacheL = {}
                ndl, _ = selection_diff(_load(run_path(v, ds, s), cacheL), _load(run_path(tw, ds, s), cacheL))
                exer += ndl
                det, new = control_detection(rc, rt, tnames)
                cl = c.get("clause")
                if cl and det:
                    # a control with a named clause (PC-CZ1, DEV-56: it "must FAIL on the "DOL side" clause with every
                    # target agreeing"): detected only by that clause, while its agreeing targets add no unattributed bar
                    by_cl = rc["plots"][cl]["status"] == "FAIL" or bool(new.get(cl))
                    agree = all(rc["plots"][t]["status"] == "PASS" and not new.get(t) for t in c.get("targets_agree", []))
                    if not (by_cl and agree):
                        det = False
                        clause_miss.append(f"{ds} s{s}: " + ("not by its clause" if not by_cl else "its targets disagree"))
                if det:
                    det_at.append(f"{ds} s{s}")
                pd = rc["plots"][tnames[0]]
                rows[f"{ds} s{s}"] = {"verdict": "PASS" if rc["pass"] else "FAIL", "detected": det,
                                      "new_unattributed": {k: len(x) for k, x in new.items()},
                                      "new_unatt_episodes": {k: episodes(x)[:6] for k, x in new.items()},
                                      "unatt_btc": pd["unatt_btc"], "cap_share_pct": pd.get("cap_share_pct"),
                                      "tail_agree_pct": pd["tail_agree_pct"], "by_cause": pd["by_cause"],
                                      "selection_diff_bars_later": ndl}
                log(f"  {c['id']:7s} ({v}) {ds:5s} skip {s:<5d} verdict {rows[f'{ds} s{s}']['verdict']:4s} "
                    f"new unattributed {rows[f'{ds} s{s}']['new_unattributed']} unatt btc {pd['unatt_btc']} "
                    f"cap {pd.get('cap_share_pct')} % -> {'DETECTED' if det else 'not detected'}")
        status = "NOT EXERCISED" if exer == 0 else ("FAILS (as required)" if det_at else "PASSES (rule too wide)")
        # a control that names the pairs it must be detected on (PC-CZ1, R-106 item 9: the (full, 1,009) pair of both
        # whole files); its other pairs' non-detections are recorded, not counted as misses
        must = c.get("must_detect") or []
        miss = [x for x in must if x not in det_at]
        if status == "FAILS (as required)" and miss:
            status = "PASSES (rule too wide)"
        res["controls"][c["id"]] = {"variant": v, "twin": tw, "status": status, "detected_at": det_at,
                                    "selection_diff_bars": exer, "rows": rows, "must_detect": must, "must_detect_missed": miss,
                                    "not_detected_recorded": [k for k in rows if k not in det_at],
                                    "clause": c.get("clause"), "clause_misses": clause_miss}
        log(f"  {c['id']}: {status}; detected at {det_at or 'no (file, skip)'}; selection inputs differ from the twin on {exer} bar(s)"
            + (f"; must be detected at {must} (missed {miss or 'none'}); not detected (recorded, not a miss): "
               f"{[k for k in rows if k not in det_at] or 'none'}" if must else "")
            + (f"; named clause {c['clause']!r} with {c.get('targets_agree', [])} agreeing (pairs detected otherwise: "
               f"{clause_miss or 'none'})" if c.get("clause") else ""))
        if status != "FAILS (as required)":
            blocked.append(f"control {c['id']} {status}")
    # 3. the unmodified copy (read after the controls)
    log("Unmodified copy (read after the control stage)")
    ok = True
    m20_bind, m20_nr_pairs, r7_nr_pairs = [], [], []
    for ds in variants["unmod"]["datasets"]:
        for s in skips:
            r = pair("unmod", ds, s)
            for k, p in r["plots"].items():
                extra = (f" by {p['by_cause']} unatt {p['unattributed']} (btc {p['unatt_btc']}, eps {p['unatt_episodes'][:4]})"
                         + (f" cap {p['cap_share_pct']} %" if "cap_share_pct" in p else "")
                         + (f" n* {p['nstar']}" if "nstar" in p else "")
                         + (f" | leadSide differs with both targets agreeing on {p['lead_diff_equal_targets']} bar(s)"
                            f" (DOL side differs on {p['lead_diff_equal_targets_side_differs']}; unattributed reasons"
                            f" {p['unattributed_reasons']})" if "lead_diff_equal_targets" in p else "")) \
                    if not p["class"].startswith("tail-only") else \
                    (f" btc {p['btc_all']} episodes {p['episodes']} (longest {p['longest_episode']})"
                     + (f" | tail {p['tail_result']} reported; NOT RUN: {p['why_not_run']}" if p["status"] == NOT_RUN else ""))
                be = p.get("breakevens")
                log(f"  {ds:5s} skip {s:<5d} {p['class']:9s} {k!r}: {p['status']} tail {p['tail_agree_pct']} %"
                    f" dis {p['n_dis']} btc {p['btc_all']}{extra}" + (f" | break-evens (R-103, reported): n_L {be['n_later']},"
                    f" nonW {be['nonW']}" + (f", cap n_L >= {be['cap_breakeven']}" if "cap_breakeven" in be else "") +
                    f", tail n_L >= {be['tail_breakeven']}" if be else ""))
            log(f"  {ds:5s} skip {s:<5d} U objects {[(u['rule'], u['x0'], round(u['ratio'], 3), round(u['ratio_other'], 3)) for u in r['U_objects']][:6]}"
                f" | max nsN {r['max_nsN']} rN {r['max_rN']} | later chart pre-start inputs {r['later_chart_prestart_inputs']}"
                f" | records without pass flag {r['records_without_pass_flag']} | keeper price mismatches {r['U_keeper_price_mismatch']}"
                f" | layout {r['layout']} | unit max rel {r['unit_recompute_max_rel']['full']['atrE']:.1e}/{r['unit_recompute_max_rel']['later']['atrE']:.1e}")
            if "m20_length" in r:
                m = r["m20_length"]
                m20_bind.append(m["binds"])
                log(f"  {ds:5s} skip {s:<5d} M20 length condition (R-106 item 8): {'BINDS' if m['binds'] else 'NOT RUN'}"
                    f" (H {m.get('H')}, W_g {m.get('WG')}, N_cov·S + H {m.get('need')}; rings at the tail start {m.get('ring_sizes_t0')},"
                    f" full from later bar {m.get('full_from')} for {m.get('full_for')} bars)" + (f": {m['why']}" if m["why"] else ""))
            log(f"  {ds:5s} skip {s:<5d} pair verdict: {r['verdict']}")
            if r["pass"] and "m20_not_run" in r:
                m20_nr_pairs.append(f"{ds} s{s}")
            if r.get("r7_not_run"):
                r7_nr_pairs.append(f"{ds} s{s}")
            ok = ok and r["pass"]
    res["m20_not_run_pairs"] = m20_nr_pairs
    res["r7_not_run_pairs"] = r7_nr_pairs
    if r7_nr_pairs:
        log(f"  R-112: unmodified pairs with session-derived bars NOT RUN (\"R7 coverage\", never a pass; counted in each pair "
            f"verdict): {len(r7_nr_pairs)} ({', '.join(r7_nr_pairs)})")
    if m20_bind and not any(m20_bind):
        # R-106 item 8 / DEV-56: the M20 clause passes only if at least one pair binds; NOT RUN everywhere is no pass
        ok = False
        log("  M20 clause (R-106 item 8): FAIL: no unmodified pair binds (NOT RUN on every pair is not a pass)")
    elif m20_bind:
        log(f"  M20 clause (R-106 item 8): {sum(m20_bind)} of {len(m20_bind)} unmodified pair(s) bind; every binding pair's verdict is in its pair result")
    res["m20_pairs_binding"] = [sum(m20_bind), len(m20_bind)]
    status = "BLOCKED" if blocked else ("PASS" if ok else "FAIL")
    res["blocked"] = blocked
    res["unmodified_pass"] = ok
    res["status"] = status
    for b in blocked:
        log(f"  BLOCKED: {b}")
    log(f"T5 MILESTONE (R-67/R-68/R-31): {status}" + (f" (unmodified pairs with the M20 class NOT RUN, DEV-56, never "
        f"reported as PASS: {len(m20_nr_pairs)} ({', '.join(m20_nr_pairs)}); the M20 clause binds on {sum(m20_bind)} pair(s))"
        if status == "PASS" and m20_nr_pairs else ""))
    return status, res


def parse_plan(spec):
    """'DS:DECL:skip,skip;DS:DECL:skip' -> {DS: {"decl": DECL, "static": NONE / RESEARCH, "skips": [skip, ...]}}
    (R-94's control datasets and skips). DECL is the dataset's declared prior-cell clause: SYMBOL/TF/H (derived by
    ref_s10_prior, R-100) or NONE / RESEARCH. A number in its place (the old caller-passed b) is refused: b is derived
    per pair from the clause and the skip (R-104)."""
    out = {}
    for it in [x.strip() for x in (spec or "").split(";") if x.strip()]:
        p = it.split(":")
        if len(p) != 3:
            raise EvalError(f"plan item {it!r}: need DS:DECL:skip[,skip] (DECL = SYMBOL/TF/H, NONE or RESEARCH)")
        decl = p[1].strip()
        if decl.isdigit():
            raise EvalError(f"plan item {it!r}: {decl} looks like a bound b; b is derived, never passed (R-104): "
                            f"declare SYMBOL/TF/H or NONE / RESEARCH")
        if decl.upper() in PRIOR_STATIC:
            static = decl.upper()
        else:
            q = decl.split("/")
            if len(q) != 3:
                raise EvalError(f"plan item {it!r}: DECL {decl!r} is not SYMBOL/TF/H, NONE or RESEARCH")
            static = prior_static_of(q[0], q[1], q[2])
        out[p[0].strip()] = {"decl": decl, "static": static, "skips": [int(x) for x in parse_list(p[2])]}
    if not out:
        raise EvalError("empty plan")
    return out


def ring_controls(manifest, runs_dir, data, plan, ring, targets, within, log=print):
    """R-94's planted-control stage for the Draw Score ring (PC-DS1 ... PC-DS6; STEP_LOG "ARCHITECT RULING R-94").
    Every variant of the manifest with role "control" runs on its datasets at plan[ds]["skips"]; the pair is the
    variant's full run (skip 0) and its later run, both with the T5 probe, read as <variant>_<ds>_s<skip>.json. The twin
    (the unmodified copy) must PASS every pair. A control is DETECTED at (ds, skip) when its pair fails, or when it
    fails (R-105), and its named clause (the manifest's "clause") must be among the failing ones:
      C1 / C3 / C4  that clause fails (C1 includes R-104's presence check);
      presence      R-104's presence check fails (inside C1);
      C4-target     C4 fails on a C4 bar whose ring holds a target slot that R-67 leaves unattributed (PC-DS6).
    An unattributed DS difference at j >= b where the twin has none is reported, never a detection (R-105: it exists
    only on a failing pair). "no-sigma" is a checker sentinel, not a clause (R-105; PC-DS5 is named for C1): a
    manifest that names it is refused. b is derived per pair from plan[ds]["static"] and the skip (R-104).
    NOT EXERCISED: DS and eta* (both sides) equal the twin's on every bar >= b of the control's runs. A control that
    passes, is not exercised or is detected only by another clause BLOCKS the stage (the step stops for the architect;
    the rule is never widened), and so does any NOT APPLICABLE pair (R-103). Returns (status, report): PASS or BLOCKED."""
    charts = {ds: Chart.load(p) for ds, p in data.items()}
    variants = manifest["variants"]
    watch = [t for side in ring for t in (side[0], side[2])]
    pairs, slim = {}, {}

    def run_path(v, ds, s):
        return os.path.join(runs_dir, f"{v}_{ds}_s{s}.json")

    def pair(v, ds, s):
        key = (v, ds, s)
        if key not in pairs:
            cache = {}
            FJ, LJ = _load(run_path(v, ds, 0), cache), _load(run_path(v, ds, s), cache)
            for t in watch:
                if t not in FJ["plots"] or t not in LJ["plots"]:
                    raise EvalError(f"{v} {ds}: plot {t!r} missing")
            slim[(v, ds, 0)] = {t: FJ["plots"][t] for t in watch}
            slim[(v, ds, s)] = {t: LJ["plots"][t] for t in watch}
            pairs[key] = evaluate_pair(FJ, LJ, charts[ds], targets, [], (), within, ring=ring, prior_static=plan[ds]["static"])
        return pairs[key]

    res = {"plan": plan, "ring": ring, "controls": {}, "twins": {}}
    blocked = []
    log("DS control stage (ARCH §20.2 R-94): every control must be detected by its named clause; the twin must PASS")
    twins = sorted({c.get("twin", "unmod") for c in variants.values() if c["role"] == "control"})
    for tw in twins:
        for ds in variants[tw]["datasets"]:
            for s in plan[ds]["skips"]:
                r = pair(tw, ds, s)
                g = r["ring"]
                res["twins"].setdefault(tw, {})[f"{ds} s{s}"] = {k: g[k] for k in ("status", "pass", "failed", "sigma", "sigma_last",
                                                                                   "ds", "last_attributed", "C4", "C1", "C1_presence",
                                                                                   "b", "b_derived", "sentinels", "reported")}
                log(f"  twin {tw:6s} {ds:6s} skip {s:<5d} {r['status']} (b {g['b']}, derived: {g['b_derived']['how']}) failed "
                    f"{g['failed']} sigma {g['sigma']} DS diff >= b {[v['diff_post'] for v in g['ds'].values()]} attributed "
                    f"{[v['attributed'] for v in g['ds'].values()]}")
                if r["status"] == NA:
                    blocked.append(f"twin {tw} NOT APPLICABLE on {ds} skip {s} (R-103: {r['r67_reading']['why']})")
                elif not r["pass"]:
                    blocked.append(f"twin {tw} FAILS on {ds} skip {s} ({g['failed']})")
    for v in sorted(k for k, c in variants.items() if c["role"] == "control"):
        c = variants[v]
        tw, clause = c.get("twin", "unmod"), c.get("clause")
        rows, det_at, named_at, exer = {}, [], [], 0
        if clause == "no-sigma":
            raise EvalError(f"control {c['id']}: 'no-sigma' is a checker sentinel, not a clause (R-105: PC-DS5 is named "
                            f"for C1); rebuild the manifest with t5/mk_controls.py")
        if clause not in ("C1", "C3", "C4", "presence", "C4-target"):
            raise EvalError(f"control {c['id']}: unknown clause {clause!r}")
        for ds in c["datasets"]:
            for s in plan[ds]["skips"]:
                rc, rt = pair(v, ds, s), pair(tw, ds, s)
                gc, gt = rc["ring"], rt["ring"]
                b = gc["b"]
                if rc["status"] == NA:
                    blocked.append(f"control {c['id']} NOT APPLICABLE on {ds} skip {s} (R-103: {rc['r67_reading']['why']})")
                new = sorted(set(gc["unatt_ds_bars"]) - set(gt["unatt_ds_bars"]))
                nosig = sorted(set(gc["unatt_ds_no_sigma"]) & set(new))
                det = rc["status"] == "FAIL"           # R-105: the pair fails; new unattributed DS bars are reported
                for key in ((v, ds, 0), (v, ds, s)):    # the full run's bars >= b and the later run's j >= b
                    a, bb = slim[key], slim[(tw, ds, key[2])]
                    for t in watch:
                        exer += sum(1 for x in range(b, len(a[t])) if not same(a[t][x], bb[t][x]))
                if clause == "C4-target":
                    named = "C4" in gc["failed"] and gc["c4_bars_with_unatt_target_slot"] > 0
                else:
                    named = clause in gc["failed"]
                if det:
                    det_at.append(f"{ds} s{s}")
                    if named:
                        named_at.append(f"{ds} s{s}")
                rows[f"{ds} s{s}"] = {"verdict": rc["status"], "failed": gc["failed"], "detected": det, "b": b,
                                      "named": named and det, "new_unattributed_ds": len(new), "new_unatt_no_sigma": len(nosig),
                                      "C1_presence": {k: {t: (x["eta_without_target"], x["target_without_eta"]) for t, x in w.items()}
                                                      for k, w in gc["C1_presence"].items()},
                                      "sentinels": gc["sentinels"],
                                      "c4_bars_with_unatt_target_slot": gc["c4_bars_with_unatt_target_slot"],
                                      "C1": {k: {d: x["mismatch"] for d, x in w.items()} for k, w in gc["C1"].items()},
                                      "C4": {d: x["mismatch"] for d, x in gc["C4"].items()}, "C3": gc["C3"], "sigma": gc["sigma"],
                                      "unatt_target_slots": gc["unatt_target_slots"]}
                log(f"  {c['id']:7s} ({v}) {ds:6s} skip {s:<5d} {rows[f'{ds} s{s}']['verdict']:4s} failed {gc['failed']} "
                    f"C1 {rows[f'{ds} s{s}']['C1']} C4 {rows[f'{ds} s{s}']['C4']} new unattributed DS {len(new)} (reported; no "
                    f"Sigma in ring {len(nosig)}: checker sentinel) -> {'DETECTED' if det else 'not detected'}"
                    f"{' by ' + clause if named and det else ''}")
        if exer == 0:
            status = "NOT EXERCISED"
        elif not det_at:
            status = "PASSES (rule too wide)"
        elif not named_at:
            status = f"DETECTED, NOT BY ITS NAMED CLAUSE ({clause})"
        else:
            status = "FAILS (as required)"
        res["controls"][c["id"]] = {"variant": v, "twin": tw, "clause": clause, "status": status, "detected_at": det_at,
                                    "named_at": named_at, "ds_eta_diff_values": exer, "rows": rows}
        log(f"  {c['id']}: {status}; detected at {det_at or '-'}; by {clause} at {named_at or '-'}; "
            f"DS / eta* differ from the twin on {exer} value(s) at bars >= b")
        if status != "FAILS (as required)":
            blocked.append(f"control {c['id']} {status}")
    status = "BLOCKED" if blocked else "PASS"
    res["blocked"], res["status"] = blocked, status
    for x in blocked:
        log(f"  BLOCKED: {x}")
    log(f"R-94 DS CONTROL STAGE: {status}")
    return status, res


def main(argv):
    if not argv or argv[0] not in ("pair", "milestone", "dscontrols"):
        print(__doc__.split("CLI:")[1] if "CLI:" in __doc__ else __doc__, file=sys.stderr)
        return 2
    mode, rest = argv[0], argv[1:]
    opt, pos = {}, []
    i = 0
    while i < len(rest):
        if rest[i].startswith("--"):
            opt[rest[i][2:]] = rest[i + 1] if i + 1 < len(rest) else ""
            i += 2
        else:
            pos.append(rest[i])
            i += 1
    try:
        targets = parse_targets(opt.get("targets", DEFAULT_TARGETS))
        seed = parse_seed(opt.get("seed", DEFAULT_SEED))
        tail_only = parse_list(opt.get("tail-only", ""))
        within = int(opt.get("within", "120"))
        if mode == "pair":
            if len(pos) != 2 or "data" not in opt:
                raise EvalError("pair needs FULL.json LATER.json --data CHART")
            with open(pos[0]) as f0, open(pos[1]) as f1:
                FJ, LJ = json.load(f0), json.load(f1)
            ring = parse_ring(opt["ring"]) if opt.get("ring") else None
            rfrom = int(opt["ring-from"]) if opt.get("ring-from") else None
            static = None
            decl = [k for k in ("symbol", "tf", "H") if opt.get(k)]
            if decl and len(decl) != 3:
                raise EvalError("the prior-cell declaration needs all of --symbol, --tf and --H")
            if decl:
                static = prior_static_of(opt["symbol"], opt["tf"], opt["H"])
            if opt.get("prior-static"):
                ps = opt["prior-static"].upper()
                if ps not in PRIOR_STATIC or (static is not None and ps != static):
                    raise EvalError(f"--prior-static {opt['prior-static']!r}: need NONE or RESEARCH, equal to the clause "
                                    f"derived from --symbol/--tf/--H ({static})")
                static = ps
            if (rfrom is not None or static is not None) and not ring:
                raise EvalError("--ring-from / the prior-cell declaration belong to the ring class (--ring)")
            r = evaluate_pair(FJ, LJ, Chart.load(opt["data"]), targets, seed, tail_only, within, ring=ring, ring_from=rfrom,
                              prior_static=static)
            rr = r["r67_reading"]
            print(f"R-67 tail and cap (R-103): {rr['tail_and_cap']}" + (f" ({rr['why']})" if rr["why"] else "") +
                  f"; chart {rr['chart']} sha256 {rr['chart_sha256']} rows {rr['chart_rows']}; full run bars "
                  f"{rr['full_first_bar']}..{rr['full_first_bar'] + rr['full_bars'] - 1}")
            for k, p in r["plots"].items():
                print(f"{k!r} [{p['class']}]: {p['status']} | " +
                      ", ".join(f"{kk} {vv}" for kk, vv in p.items() if kk not in ("unatt_bars", "bad_bars", "causes", "class", "pass", "status")))
            if ring:
                g = r["ring"]
                print(f"ring class (R-94) from later bar {g['b']} (derived, R-104: {g['b_derived']['how']}): {g['status']} "
                      f"(failed {g['failed']}); C1 {g['C1']}; C1 presence (R-104) {g['C1_presence']}; C3 {g['C3']}; "
                      f"C4 {g['C4']}; Sigma {g['sigma']} (last {g['sigma_last']}); DS {g['ds']}; last attributed "
                      f"{g['last_attributed']}")
                print(f"  checker sentinels (R-101, R-105; each fails the pair): " +
                      "; ".join(f"{k} {v}" for k, v in g["sentinels"].items()) +
                      (f"; CHECKER DEFECT: {g['checker_defect']}" if g["checker_defect"] else ""))
                print("  reported (not gated): " + "; ".join(f"{k}: {v}" for k, v in g["reported"].items()))
            print(f"U objects: {r['U_objects'][:8]}")
            print(f"hooks ({r['layout']} layout): record unit mismatches {r['record_unit_mismatch']}, records without their pass "
                  f"flag {r['records_without_pass_flag']}, unknown rule codes {r['records_unknown_rule']}, keeper price "
                  f"mismatches {r['U_keeper_price_mismatch']}, max nsN {r['max_nsN']}, max rN {r['max_rN']}")
            print(f"PAIR (skip {r['skip']}): {r['verdict']}")
            out, code = r, {"PASS": 0, "FAIL": 1}.get(r["status"], 3)
        elif mode == "dscontrols":
            for k in ("manifest", "runs", "data", "plan", "ring"):
                if k not in opt:
                    raise EvalError(f"dscontrols needs --{k}")
            data = dict(x.split("=", 1) for x in parse_list(opt["data"]))
            with open(opt["manifest"]) as f:
                man = json.load(f)
            status, out = ring_controls(man, opt["runs"], data, parse_plan(opt["plan"]), parse_ring(opt["ring"]), targets, within)
            code = 0 if status == "PASS" else 1
        else:
            for k in ("manifest", "runs", "data", "skips"):
                if k not in opt:
                    raise EvalError(f"milestone needs --{k}")
            data = dict(x.split("=", 1) for x in parse_list(opt["data"]))
            skips = [int(x) for x in parse_list(opt["skips"])]
            with open(opt["manifest"]) as f:
                man = json.load(f)
            status, out = milestone(man, opt["runs"], data, skips, targets, seed, tail_only, within)
            code = 0 if status == "PASS" else 1
        if "json" in opt:
            with open(opt["json"], "w") as f:
                json.dump(out, f, indent=1, default=str)
        return code
    except EvalError as e:
        print(f"t5_eval: ERROR {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
