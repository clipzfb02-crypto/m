#!/usr/bin/env python3
"""dol_hold_eval.py: the S17b evaluator of the shown-target hold (BUILD_PLAN S17 acceptance; ARCH §20.2 R-142…R-149;
VALIDATION_PLAN DEV-73, DEV-74). Pure standard library. Run it with the Phase 5 venv:
    python -I apex/APEX_TESTS/phase5/tools/dol_hold_eval.py <command> ...

Input: run_pinets.mjs outputs (JSON) of a script with probes/S17_hold_probe.pine appended (the "h ..." plots; titles in
the probe header). For the S16 file, probes/S16_hold_score_probe.pine (the "g ..." plots: the S16 rule's shown side,
key and prior, scored with r142_dol_hold_sim.py's baseline()).

(i) replay(run): R-142's four steps recomputed on every engine bar, in the engine's order (E3 step 1, E10 steps 2-4):
  1. outcome: the shown target of t−1 is reached when hw > round_to_mintick(dolP1 of t−1) buy-side, lw < … sell-side.
     hw / lw are the max high / min low over the bars since the previous engine bar, this bar included, at most
     WIN_BACK = 500 bars back (f_window, R-56); they are read from the probe's "h high" / "h low" (the chart's bars).
     The reached object joins the replay's OWN dolHit set (never the probe's flag events).
  2. removal: "h Pv live" = 0 (left lqPool or the live states) → 3; else d = "h Pv dAtr" na or outside [0, 6.6] → 4.
  3. rival: the candidates other than the shown target, the higher pPrior (ties: smaller d, then +1); the replay's own
     hCh counts the consecutive engine bars with pPrior(rival) >= pPrior(shown) + 0.20 (not reset on a new rival);
     replaced at hCh >= N_HOLD (BALANCED 2, FAST 1).
  4. start: F-31 on c₊ / c₋ (higher pPrior by > 1e-6, else the smaller d, ties +1); 1 when nothing was shown.
  Candidates: c_σ = T_σ ("h Tu …" / "h Td …" key and d) unless T_σ is in the replay's dolHit set; then c_σ is the
  exported "h cP …" / "h cM …", checked (a) against F-30b's c ("h Cu …" / "h Cd …", ARCH §20.2 R-150): equal to it
  when it is unflagged, else unflagged (replay set), in the band [0.25, 6] and no more likely than it; and (b, S17b
  review) equal to the first object without the replay's OWN flag, in the §8.3 order (pPrior from the exported d,
  then d, then key), of the side's eligible set exported as slots ("h sU<k> …" / "h sD<k> …", "h nU" / "h nD"); an
  export that cannot decide it fails closed. R-149's literal bound pPrior(c) <= pPrior(T_σ) is counted, not gated
  (R-150). Every pPrior the replay compares is recomputed from the exported d, H, prior cell
  and lvr (MATH F-28/F-29; the VALIDATED cell has no rows at launch and fails closed). hCh, dolWhy, the rival, the
  flag events ("h hit …"), class 9 and the hold start are only COMPARED, never read as inputs.
  Comparisons follow PineTS's float operators (|a − b| < 1e-10 counts as equal: > and < are false, >= and <= true),
  because the replayed runs are PineTS runs. A disagreement on a bar where one of the replay's decisions sits within
  1e-8 of its threshold is listed as a near tie; it still counts (nothing is excused).
  After a disagreement the replay resyncs its state to the run's (shown key, hCh) so later bars are still tested;
  the verdict is FAIL on the first disagreement.
(ii) score(): the synthetic-gate rates with r142_dol_hold_sim.py score()'s definitions (from engine bar W0 = 600).
(iii) fixture_1218(variant): the FX-NQ5-1218 bars (BUILD_PLAN S17; synthetic, seed 1218).

Commands:
  replay RUN.json [--nhold 2] [--json OUT]          replay (i); exit 0 PASS, 1 FAIL
  (--nhold 2 BALANCED, 1 FAST, LOCK = never: a rival replaces no target, R-169)
  causes RUN.json [--nhold 2]                        the structural checks (causes, switch bound, flags, class 9)
  score RUN.json [--s16]                             the rates of one run (synthetic walks only, DATA_TOUCH)
  gates --runs A,B,C,D [--s16 A,B,C,D] [--fast A,B,C,D]  the BALANCED gates (means over the walks) and the reports
  fixture --variant a|b|c [--ext N] --out CSV        write FX-NQ5-1218 (a: base, b: 1218b, c: 1218c)
  texts RUN.json                                     the HTX / HTP dumps (probe input hTxt) as JSON {bar: [text, tip]}
"""
import argparse
import collections
import json
import math
import random
import re
import statistics as S
import sys

# ── constants of the .pine (ARCH §8.2, §20.2 R-142; APEX_ULTIMATE.pine L583-618, L1062, L1103-1105) ───────────────
PR_B0, PR_B1, PR_B2, PR_BL = 1.548, -1.053, -0.174, -0.573
SIGMA1 = 0.625
CELL_NONE, CELL_RES, CELL_VAL = 0, 1, 2
LEAD_EPS = 1e-6
RETAIN_LO, RETAIN_HI = 0.0, 6.6
BAND_LO, BAND_HI = 0.25, 6.0
HOLD_DELTA = 0.20
WIN_BACK = 500
OUT_BARS = 3
DW_FIRST, DW_REACHED, DW_REMOVED, DW_BAND, DW_REPLACED = 1, 2, 3, 4, 5
ZONE_KINDS = {2, 3, 4, 5}      # KD_FVG_UP … KD_OB_DN (f_isZoneKind)
PEPS = 1e-10                   # PineTS's float comparison epsilon (math.__gt / __ge / __lt / __le / __eq)
TIE = 1e-8                     # a decision within this of its threshold is reported as a near tie
W0 = 600                       # r142_dol_hold_sim.py W0: the scores start at engine bar 600
C9_TITLE = "APEX DOL target reached"


class ValidatedCell(Exception):
    """The VALIDATED cell has no rows at launch (ARCH §8.2): the replay cannot recompute its pPrior and fails closed."""


def na(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


# PineTS float operators: na → false; |a − b| < 1e-10 is equality
def gt(a, b):
    return not (na(a) or na(b)) and abs(a - b) >= PEPS and a > b


def ge(a, b):
    return not (na(a) or na(b)) and (abs(a - b) < PEPS or a > b)


def lt(a, b):
    return not (na(a) or na(b)) and abs(a - b) >= PEPS and a < b


def le(a, b):
    return not (na(a) or na(b)) and (abs(a - b) < PEPS or a < b)


def round_to_mintick(x, mt):
    """math.round_to_mintick for the replay's tick grid (half away from zero; the grid prices of a run are exact)."""
    if na(x):
        return None
    q = abs(x) / mt
    k = math.floor(q + 0.5)
    return math.copysign(k * mt, x)


# ── the prior (MATH F-28, F-29; .pine f_dt, f_erfc, f_phi, f_p0, f_etaLin, f_pPrior) ────────────────────────────────
def f_dt(d):
    return min(max(d, BAND_LO), BAND_HI)


def erfc(x):
    z = abs(x)
    t = 1.0 / (1.0 + 0.5 * z)
    r = t * math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (
        -0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))))
    return r if x >= 0 else 2.0 - r


def phi(x):
    return 0.5 * erfc(-x / math.sqrt(2.0))


def p0(d, h):
    return 1.0 if d <= 0 else 2.0 * phi(-d / (SIGMA1 * math.sqrt(h)))


def prior(d, cell, lvr, h):
    """pPrior at raw d (na → None) in the bar's cell."""
    if na(d):
        return None
    if cell == CELL_RES:
        x = math.log(f_dt(d))
        return 1.0 / (1.0 + math.exp(-(PR_B0 + PR_B1 * x + PR_B2 * x * x + PR_BL * lvr)))
    if cell == CELL_VAL:
        raise ValidatedCell("prior cell VALIDATED: no row at launch, the replay cannot recompute pPrior")
    return p0(f_dt(d), h)


# ── run loading ────────────────────────────────────────────────────────────────────────────────────────────────────
class Run:
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        self.path, self.meta, self.times, self.plots = path, d["meta"], d["times"], d["plots"]
        self.alerts = d.get("alerts") or []
        self.n = len(self.times)

    def has(self, title):
        return title in self.plots

    def col(self, title):
        v = self.plots[title]
        return [None if na(x) else x for x in v]

    def key(self, pre, i):
        """the (kind, keyTk, formT) triple of a probe key, or None"""
        k = (self.c[pre + " kind"][i], self.c[pre + " keyTk"][i], self.c[pre + " formT"][i])
        return None if any(na(x) for x in k) else tuple(int(x) for x in k)

    def load_cols(self, titles):
        self.c = {t: self.col(t) for t in titles if t in self.plots}
        return self.c


H_TITLES = ["h engine", "h bix", "h high", "h low", "h mintick", "h nEng", "h side", "h dolP1", "h hCh", "h dolWhy",
            "h hStartB", "h chgN", "h riv side", "h riv pPrior", "h hitN", "h cell", "h lvr", "h H", "h c9raw",
            "h c9fire", "h out", "h Pv live", "h Pv dAtr", "h T dAtr", "h T pPrior", "h T price", "h T top",
            "h T bottom", "h T st", "h Tu dAtr", "h Tu pPrior", "h Tu top", "h Tu bottom", "h Td dAtr", "h Td pPrior",
            "h Td top", "h Td bottom", "h cP dAtr", "h cP pPrior", "h cM dAtr", "h cM pPrior"]
H_TITLES += ["h Cu dAtr", "h Cd dAtr", "h nU", "h nD"]
H_SLOTS = 10                   # probes/S17_hold_probe.pine H_SLOTS: the eligible-set slots per side (S17b review)
for _sd in ("U", "D"):
    for _k in range(H_SLOTS):
        H_TITLES += [f"h s{_sd}{_k} {f}" for f in ("keyTk", "kind", "formT", "dAtr")]
for _p in ("h T", "h riv", "h cP", "h cM", "h Tu", "h Td", "h hit", "h Cu", "h Cd"):
    H_TITLES += [_p + " keyTk", _p + " kind", _p + " formT"]


def load_h(path):
    r = Run(path)
    miss = [t for t in ("h engine", "h high", "h low", "h dolP1", "h Tu keyTk", "h cP keyTk") if not r.has(t)]
    if miss:
        raise SystemExit(f"{path}: not an S17 hold-probe run (missing {miss})")
    r.load_cols(H_TITLES)
    return r


# ── (i) the replay ─────────────────────────────────────────────────────────────────────────────────────────────────
class Cand:
    __slots__ = ("key", "side", "d", "p")

    def __init__(self, key, side, d, p):
        self.key, self.side, self.d, self.p = key, side, d, p


def _rival(a, b, cur):
    """f_holdRival: of a = c₊ and b = c₋ other than cur, the higher pPrior; ties: the smaller d, then +1"""
    x = None if a is None or a.key == cur else a
    y = None if b is None or b.key == cur else b
    if x is None:
        return y
    if y is None:
        return x
    return x if gt(x.p, y.p) else y if gt(y.p, x.p) else y if lt(y.d, x.d) else x


def _f31(cp, cm):
    if cp is None:
        return cm
    if cm is None:
        return cp
    if gt(cp.p, cm.p + LEAD_EPS):
        return cp
    if gt(cm.p, cp.p + LEAD_EPS):
        return cm
    return cm if lt(cm.d, cp.d) else cp


def _rank_first(a, b):
    """f_rankFirst on (key, d, p): the higher pPrior, then the smaller d, then the smaller key (PineTS != / > / <)."""
    if gt(a[2], b[2]) or lt(a[2], b[2]):
        return gt(a[2], b[2])
    if gt(a[1], b[1]) or lt(a[1], b[1]):
        return lt(a[1], b[1])
    return a[0] < b[0]


def _cand_from_slots(run, i, sd, hit, P):
    """c_σ of a side whose T_σ is in the replay's flag set (R-142 "Candidates"), recomputed from the probe's eligible-set
    slots ("h sU<k> …" / "h sD<k> …", the H_SLOTS nearest live in-band objects of the side, flagged or not, and their
    count "h nU" / "h nD"): the first object without the replay's OWN flag in the §8.3 order. Returns (key or None,
    None) or (None, reason) when the slots cannot decide it (no export, or the pick could sit beyond the exported
    slots): the caller counts a reason as a disagreement (fail closed)."""
    c = run.c
    pre = "h sU" if sd == 1 else "h sD"
    n = c["h nU" if sd == 1 else "h nD"][i]
    if na(n):
        return None, "no eligible-set export (the engine's T carries no dolHit)"
    sl = []
    for k in range(H_SLOTS):
        kk = run.key(f"{pre}{k}", i)
        if kk is not None:
            d = c[f"{pre}{k} dAtr"][i]
            sl.append((kk, d, P(d)))
    best = None
    for x in sl:
        if x[0] in hit:
            continue
        if best is None or _rank_first(x, best):
            best = x
    if int(n) > len(sl):                   # objects beyond the slots have d >= the last slot's d
        dmax = max(x[1] for x in sl) if sl else None
        if best is None or not lt(best[1], dmax):
            return None, f"overflow: {int(n)} eligible, {len(sl)} exported"
    return (None if best is None else best[0]), None


def replay(run, n_hold=2, max_report=40):
    """Replay (i) over every engine bar of a hold-probe run. Returns a dict with the verdict and the disagreements."""
    c = run.c
    eng = c["h engine"]
    hi, lo, mt = c["h high"], c["h low"], c["h mintick"]
    bix = c["h bix"]
    cur, cur_side, hch, why, start_b = None, 0, 0, 0, None   # the replay's own state
    hit = set()                                                # the replay's own dolHit set (keys)
    p1_prev = None                                             # "h dolP1" of the previous engine bar
    last = None
    bad = collections.Counter()
    first = None
    rows, ties = [], []
    n_eng = reach_n = chg_n = 0
    why_n = collections.Counter()
    tie_bars = lit149 = flagged_t = c_flagged = 0
    for i in range(run.n):
        if eng[i] != 1:
            continue
        n_eng += 1
        b = int(bix[i]) if not na(bix[i]) else i
        near = []                                              # (label, margin) of this bar's decisions
        # f_window: max high / min low since the previous engine bar, this bar included (<= WIN_BACK back)
        hw, lw = hi[i], lo[i]
        if last is not None and b - last > 1:
            for k in range(1, min(b - last - 1, WIN_BACK) + 1):
                if i - k >= 0:
                    hw = hw if na(hi[i - k]) else max(hw, hi[i - k])
                    lw = lw if na(lo[i - k]) else min(lw, lo[i - k])
        cell, lvr, H = c["h cell"][i], c["h lvr"][i], c["h H"][i]
        cell = CELL_NONE if na(cell) else int(cell)

        def P(d):
            return prior(d, cell, lvr, H)

        # step 1 · outcome (E3)
        reached = False
        if cur is not None and cur_side != 0 and not na(p1_prev):
            pR = round_to_mintick(p1_prev, mt[i])
            reached = gt(hw, pR) if cur_side == 1 else lt(lw, pR)
            near.append(("reach", (hw - pR) if cur_side == 1 else (pR - lw)))
        hwhy = 0
        flag_key = None
        if cur is not None and reached:
            hit.add(cur)
            flag_key = cur
            hwhy = DW_REACHED
            reach_n += 1
        elif cur is not None:
            live = c["h Pv live"][i]
            dpv = c["h Pv dAtr"][i]
            if live != 1:
                hwhy = DW_REMOVED
            elif na(dpv) or lt(dpv, RETAIN_LO) or gt(dpv, RETAIN_HI):
                hwhy = DW_BAND
        # candidates (E10 (5)): T_σ unless flagged in the replay's own set; then the exported c_σ, checked
        cands = {}
        for sd, tp, cp in ((1, "h Tu", "h cP"), (-1, "h Td", "h cM")):
            tk = run.key(tp, i)
            ck = run.key(cp, i)
            if tk is None:
                cands[sd] = None
                if ck is not None:
                    bad["cand"] += 1
                    rows.append((b, "cand", f"c{'+' if sd == 1 else '-'} without T", ck))
                continue
            td = c[tp + " dAtr"][i]
            tpp = P(td)
            if tk not in hit:
                cands[sd] = Cand(tk, sd, td, tpp)
                if ck != tk:
                    bad["cand"] += 1
                    rows.append((b, "cand", f"c{'+' if sd == 1 else '-'} = T expected {tk}", ck))
            else:
                flagged_t += 1
                if ck is None:
                    cpre = "h Cu" if sd == 1 else "h Cd"
                    Ck = run.key(cpre, i)
                    if Ck is not None and Ck not in hit:
                        bad["cand"] += 1
                        rows.append((b, "cand", f"c{'+' if sd == 1 else '-'} none for flagged T {tk}: C unflagged", Ck))
                    ek, why_e = _cand_from_slots(run, i, sd, hit, P)
                    if why_e is not None or ek is not None:
                        bad["cand"] += 1
                        rows.append((b, "cand", f"c{'+' if sd == 1 else '-'} none for flagged T {tk}: slots give {ek}"
                                     + (f" ({why_e})" if why_e else ""), None))
                    cands[sd] = None
                    continue
                cd = c[cp + " dAtr"][i]
                cpp = P(cd)
                # R-150: c_σ is the first unflagged object of the side's eligible set in §8.3 order. F-30b's c (rank 1
                # of that set, "h Cu" / "h Cd") bounds it: c_σ = C_σ when C_σ is unflagged, else c_σ is unflagged, in
                # the band and no more likely than C_σ. R-149's literal bound pPrior(c_σ) <= pPrior(T_σ) is counted
                # apart (it does not hold where T_σ is an incumbent that a better candidate is challenging).
                cpre = "h Cu" if sd == 1 else "h Cd"
                Ck = run.key(cpre, i)
                Cpp = P(c[cpre + " dAtr"][i]) if Ck is not None else None
                if Ck is not None and Ck not in hit:
                    ok = ck == Ck
                elif Ck is not None:
                    c_flagged += 1
                    ok = ck not in hit and ge(cd, BAND_LO) and le(cd, BAND_HI) and le(cpp, Cpp)
                else:
                    ok = False
                if not ok:
                    bad["cand"] += 1
                    rows.append((b, "cand", f"c{'+' if sd == 1 else '-'} for flagged T {tk}: C {Ck} p {Cpp}",
                                 (ck, ck in hit, cd, cpp)))
                # S17b review: c_σ recomputed exactly from the eligible-set slots with the replay's own flag set
                ek, why_e = _cand_from_slots(run, i, sd, hit, P)
                if why_e is not None or ek != ck:
                    bad["cand"] += 1
                    rows.append((b, "cand", f"c{'+' if sd == 1 else '-'} for flagged T {tk}: slots give {ek}"
                                 + (f" ({why_e})" if why_e else ""), ck))
                if not le(cpp, tpp):
                    lit149 += 1
                cands[sd] = Cand(ck, sd, cd, cpp)
        cP, cM = cands[1], cands[-1]
        hnow = None if hwhy != 0 else cur
        riv = None
        # step 3 · rival
        if hnow is not None:
            ps = P(c["h Pv dAtr"][i])
            riv = _rival(cP, cM, hnow)
            lead_ok = riv is not None and ge(riv.p, ps + HOLD_DELTA)
            if riv is not None:
                near.append(("lead", riv.p - (ps + HOLD_DELTA)))
            hch = hch + 1 if lead_ok else 0
            if hch >= n_hold:
                hwhy = DW_REPLACED
                hnow = riv.key
                new_side = riv.side
            else:
                new_side = cur_side
        # step 4 · start
        if hnow is None:
            pick = _f31(cP, cM)
            if cP is not None and cM is not None:
                near.append(("f31", abs(cP.p - cM.p) - LEAD_EPS))
            hnow = None if pick is None else pick.key
            new_side = 0 if pick is None else pick.side
            if pick is not None and hwhy == 0:
                hwhy = DW_FIRST
        if hnow != cur:
            hch = 0
            why = hwhy
            start_b = b if hnow is not None else None
            chg_n += 1
            why_n[hwhy] += 1
        cur, cur_side = hnow, (new_side if hnow is not None else 0)
        # compare (the run's values are never inputs above)
        got = {
            "key": run.key("h T", i), "side": int(c["h side"][i] or 0), "hCh": c["h hCh"][i],
            "dolWhy": c["h dolWhy"][i], "hStartB": c["h hStartB"][i],
            "riv": run.key("h riv", i), "rivSide": int(c["h riv side"][i] or 0),
            "hit": run.key("h hit", i), "c9": int(c["h c9raw"][i] or 0),
        }
        exp = {
            "key": cur, "side": cur_side, "hCh": hch, "dolWhy": why, "hStartB": start_b,
            "riv": None if riv is None else riv.key, "rivSide": 0 if riv is None else riv.side,
            "hit": flag_key, "c9": 1 if reached else 0,
        }
        # the run's pPriors against the recomputed ones (T, Tu, Td, c+, c-, rival)
        for tp in ("h T", "h Tu", "h Td", "h cP", "h cM"):
            dv, pv = c[tp + " dAtr"][i], c[tp + " pPrior"][i]
            if not na(dv):
                q = P(dv)
                if na(pv) or abs(q - pv) > 1e-9:
                    bad["pPrior"] += 1
                    rows.append((b, "pPrior", tp, (pv, q)))
        if riv is not None and (na(c["h riv pPrior"][i]) or abs(c["h riv pPrior"][i] - riv.p) > 1e-9):
            exp["rivP"], got["rivP"] = riv.p, c["h riv pPrior"][i]
        miss = [k for k in exp if not _same(exp[k], got.get(k))]
        if miss:
            tie = any(abs(m) < TIE for _, m in near)
            tie_bars += tie
            for k in miss:
                bad[k] += 1
            if first is None:
                first = b
            if len(rows) < max_report or tie:
                rows.append((b, "state" + (" NEAR-TIE" if tie else ""), ",".join(miss),
                             {k: (exp[k], got.get(k)) for k in miss}))
            if tie:
                ties.append(b)
            # resync to the run's state so later bars are still tested
            cur, cur_side = got["key"], got["side"]
            hch = int(got["hCh"] or 0)
            why = got["dolWhy"]
            start_b = got["hStartB"]
        p1_prev = c["h dolP1"][i]
        last = b
    n_bad = sum(bad.values())
    return dict(path=run.path, verdict="PASS" if n_bad == 0 else "FAIL", engine_bars=n_eng, changes=chg_n,
                reached=reach_n, why=dict(sorted(why_n.items())), disagreements=dict(bad), first_bad=first,
                near_tie_bars=tie_bars, flagged_T_bars=flagged_t, r149_literal_exceptions=lit149, c_flagged_bars=c_flagged, rows=rows[:max(max_report, len(ties))], n_hold=n_hold, hit_set=len(hit))


def _same(a, b):
    if na(a) and na(b):
        return True
    if na(a) or na(b):
        return False
    if isinstance(a, tuple) or isinstance(b, tuple):
        return a == b
    return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(a)))


# ── structural checks (causes, switch bound, flags, class 9 and the outcome line) ──────────────────────────────────
def causes(run, n_hold=2):
    """BUILD_PLAN S17 'causes and switch bound' and 'class 9 and the outcome line', from the run's own exports and
    the recomputed pPriors. Returns {check: [failing bars]} plus counts; every list must be empty."""
    c = run.c
    eng = c["h engine"]
    out = collections.defaultdict(list)
    prev_key, prev_side, lead_run = None, 0, 0
    rep_bars = collections.deque()
    reached_keys = set()
    n_c9 = n_fire = n_out_reached = 0
    fires = {a["bar_index"] for a in run.alerts if a.get("type") == "alertcondition" and a.get("title") == C9_TITLE}
    for i in range(run.n):
        if eng[i] != 1:
            continue
        b = int(c["h bix"][i])
        k = run.key("h T", i)
        side = int(c["h side"][i] or 0)
        cell, lvr, H = int(c["h cell"][i] or 0), c["h lvr"][i], c["h H"][i]
        chg = k != prev_key
        why = c["h dolWhy"][i]
        if c["h hit keyTk"][i] is not None:
            reached_keys.add(run.key("h hit", i))
        rk = run.key("h riv", i)
        if rk is not None and rk in reached_keys:
            out["a reached object counts as a rival"].append(b)
        # the rival's lead this bar (the exported rival's pPrior against the recomputed pPrior of the target shown
        # before this bar's step; R-142 step 3)
        try:
            pr = prior(c["h Pv dAtr"][i], cell, lvr, H)
            rv_p = c["h riv pPrior"][i]
            lead = rk is not None and not na(pr) and not na(rv_p) and ge(rv_p, pr + HOLD_DELTA)
        except ValidatedCell:
            lead = False
            out["VALIDATED cell (fail closed)"].append(b)
        lead_run = lead_run + 1 if lead else 0
        if chg:
            if na(why) or int(why) not in (1, 2, 3, 4, 5):
                out["change without dolWhy 1-5"].append(b)
            if int(why or 0) == DW_REPLACED:
                if lead_run < n_hold:
                    out["dolWhy 5 before N_HOLD lead bars"].append(b)
                rep_bars.append(b)
            if k is not None and k in reached_keys:
                out["a reached object starts a hold"].append(b)
            lead_run = 0
        elif side != prev_side:
            out["DOL side changed without a change of the shown target"].append(b)
        # no N_HOLD consecutive engine bars hold two changes with dolWhy 5
        while rep_bars and c["h nEng"][i] - _neng_at(c, rep_bars[0]) >= n_hold:
            rep_bars.popleft()
        if len(rep_bars) >= 2:
            out["two replacements within N_HOLD engine bars"].append(b)
        # class 9 and the outcome line
        c9 = int(c["h c9raw"][i] or 0)
        reached_change = chg and int(why or 0) == DW_REACHED
        n_c9 += c9
        n_out_reached += reached_change
        if bool(c9) != bool(reached_change):
            out["class 9 != the outcome line 'reached'"].append(b)
        if reached_change and int(c["h out"][i] or 0) != 1:
            out["no outcome line on a reach"].append(b)
        f = int(c["h c9fire"][i] or 0)
        n_fire += f
        if f and not c9:
            out["class 9 alert without a reach"].append(b)
        if f != (1 if b in fires else 0):
            out["c9fire != the alertcondition"].append(b)
        prev_key, prev_side = k, side
    return dict(path=run.path, fails={k: v[:20] for k, v in out.items()}, n_fail={k: len(v) for k, v in out.items()},
                class9=n_c9, class9_fired=n_fire, held=n_c9 - n_fire, outcome_reached=n_out_reached,
                verdict="PASS" if not out else "FAIL")


_NENG = {}


def _neng_at(c, b):
    """the engine count on bar_index b (h nEng)"""
    key = id(c)
    if key not in _NENG:
        _NENG.clear()
        _NENG[key] = {int(x): c["h nEng"][j] for j, x in enumerate(c["h bix"]) if not na(x)}
    return _NENG[key].get(b, 0)


# ── (ii) the synthetic-gate scores (r142_dol_hold_sim.py score(); W0 = 600) ─────────────────────────────────────────
def through(side, p, h, l):
    return h > p if side == 1 else l < p


def episodes_h(run):
    """Episodes and per-bar tuples of the R-142 engine (S17 probe): an episode per shown key; its end cause is the
    dolWhy of the bar where the key changes away (2 reached; else 3/4/5), open at the end of the run."""
    c = run.c
    eps, cur, bars = [], None, {}
    for t in range(W0, run.n):
        if c["h engine"][t] != 1:
            continue
        k = run.key("h T", t)
        sd = int(c["h side"][t] or 0)
        key = (sd,) + k if k is not None and sd != 0 else None
        if not (cur and key == cur["key"]):
            if cur:
                cur["end"], cur["why"] = t, int(c["h dolWhy"][t] or 0)
                eps.append(cur)
            cur = None
            if key:
                cur = dict(key=key, side=sd, start=t, p_start=c["h T price"][t], kind=k[0], why=None)
        if cur:
            ps = c["h T pPrior"][t]
            best = max(x for x in (ps, c["h cP pPrior"][t], c["h cM pPrior"][t]) if not na(x))
            bars[t] = (sd, c["h T price"][t], ps, best)
        else:
            bars[t] = None
    if cur:
        cur["end"] = run.n
        eps.append(cur)
    return eps, bars


def episodes_g(run):
    """The S16 rule (snapshots/S16.pine with probes/S16_hold_score_probe.pine): r142_dol_hold_sim.py baseline()."""
    c = run.c
    hi, lo = c["g high"], c["g low"]
    eps, cur, bars = [], None, {}
    for t in range(W0, run.n):
        if c["g engine"][t] != 1:
            continue
        sd, px = int(c["g side"][t] or 0), c["g price"][t]
        k = run.key("g T", t)
        key = (sd,) + k if sd != 0 and not na(px) and k is not None else None
        if not (cur and key == cur["key"]):
            if cur:
                cur["end"], cur["why"] = t, 0
                eps.append(cur)
            cur = None
            if key:
                cur = dict(key=key, side=sd, start=t, P={}, p_start=px, kind=k[0], why=None)
        if cur:
            cur["P"][t] = px
            pu, pd = c["g pUp"][t], c["g pDn"][t]
            ps = pu if sd == 1 else pd
            bars[t] = (sd, px, ps, max(x for x in (pu, pd) if not na(x)))
        else:
            bars[t] = None
    if cur:
        cur["end"] = run.n
        eps.append(cur)
    for e in eps:
        e["hit"] = False
        lastp = e["P"][e["start"]]
        for t in range(e["start"] + 1, min(e["end"] + 1, run.n)):
            if through(e["side"], lastp, hi[t], lo[t]):
                e["hit"] = True
                break
            lastp = e["P"].get(t, lastp)
        if e["why"] == 0:
            e["why"] = 2 if e["hit"] else 5
    return eps, bars


def score(eps, bars, hi, lo, H, nb):
    """r142_dol_hold_sim.py score(), with the chart's high / low and the engine-bar count nb from W0."""
    n = len(hi)
    closed = [e for e in eps if e["why"]]
    reached = sum(1 for e in closed if e["why"] == 2)
    exh = aband = 0
    for e in closed:
        s = e["start"]
        x = any(through(e["side"], e["p_start"], hi[t], lo[t]) for t in range(s + 1, min(s + H + 1, n)))
        exh += x
        aband += x and e["why"] != 2
    ping, hist = 0, collections.deque()
    for e in eps:
        s = e["start"]
        while hist and hist[0][0] < s - 10:
            hist.popleft()
        ping += any(k == e["key"] for _, k in hist)
        hist.append((s, e["key"]))
    pb, best, weak, short = [], [], [], []
    for t, v in bars.items():
        if v is None or t + H >= n:
            continue
        sd, P, ps, pmax = v
        pb.append(any(through(sd, P, hi[u], lo[u]) for u in range(t + 1, t + H + 1)))
        best.append(ps >= pmax - 1e-9)
        weak.append(pmax >= ps + 0.20 - 1e-12)
        short.append(max(0.0, pmax - ps))
    m = max(1, len(closed))
    mean = lambda v: S.mean(v) if v else float("nan")  # noqa: E731
    return dict(chg100=100 * len(eps) / max(1, nb), reached=reached / m, exH=exh / m, abandoned=aband / m,
                ping=ping / max(1, len(eps)), perbar=mean(pb), best=mean(best), weak=mean(weak), short=mean(short),
                episodes=len(eps), engine_bars=nb)


def zone_short_h(run):
    """Zone targets traded into while shown but not counted reached (R-144; gate = 0): a zone shown on t−1 and on t
    (same key) whose near price of t−1 (dolP1, on the tick grid) is traded through by one tick on t's window."""
    c = run.c
    zones, short, prev = set(), set(), None
    last = None
    for t in range(run.n):
        if c["h engine"][t] != 1:
            continue
        b = int(c["h bix"][t])
        k = run.key("h T", t)
        sd = int(c["h side"][t] or 0)
        if k is not None and k[0] in ZONE_KINDS and t >= W0:
            zones.add((sd,) + k)
        if prev is not None and k is not None and prev[0] == k and not na(prev[2]):
            hw, lw = c["h high"][t], c["h low"][t]
            kw = min(b - last - 1, WIN_BACK) if last is not None else 0
            for j in range(1, kw + 1):
                hw, lw = max(hw, c["h high"][t - j]), min(lw, c["h low"][t - j])
            pR = round_to_mintick(prev[2], c["h mintick"][t])
            if k[0] in ZONE_KINDS and (gt(hw, pR) if prev[1] == 1 else lt(lw, pR)) and t >= W0:
                short.add((sd,) + k)
        prev = (k, sd, c["h dolP1"][t]) if k is not None else None
        last = b
    return len(zones), len(short)


def run_scores(run, s16=False):
    c = run.c
    pre = "g" if s16 else "h"
    eps, bars = (episodes_g if s16 else episodes_h)(run)
    nb = sum(1 for t in range(W0, run.n) if c[pre + " engine"][t] == 1)
    H = int(c[pre + " H"][W0])
    sc = score(eps, bars, c[pre + " high"], c[pre + " low"], H, nb)
    sc["H"] = H
    if not s16:
        nz, ns = zone_short_h(run)
        sc["zone_targets"], sc["zone_short"] = nz, ns
        sc["zone_short_share"] = ns / nz if nz else 0.0
    else:
        sc["zone_targets"], sc["zone_short"], sc["zone_short_share"] = zone_short_g(run)
    return sc


def zone_short_g(run):
    """r142_dol_hold_sim.py zone_short() on the S16 rule: zone episodes whose near edge was traded while shown and
    whose near price moved (a crop) while shown, i.e. entered without counting as reached."""
    c = run.c
    eps, _ = episodes_g(run)
    tot = short = 0
    for e in eps:
        if e["kind"] not in ZONE_KINDS:
            continue
        tot += 1
        ks = sorted(e["P"])
        edge = e["P"][ks[0]]
        hit_edge = any(through(e["side"], edge, c["g high"][t], c["g low"][t])
                       for t in range(e["start"] + 1, min(e["end"] + 1, run.n)))
        short += hit_edge and len(set(e["P"].values())) > 1
    return tot, short, (short / tot if tot else 0.0)


G_TITLES = ["g engine", "g high", "g low", "g side", "g price", "g pUp", "g pDn", "g H", "g T keyTk", "g T kind",
            "g T formT"]


def load_g(path):
    r = Run(path)
    if not r.has("g engine"):
        raise SystemExit(f"{path}: not an S16 score-probe run")
    r.load_cols(G_TITLES)
    return r


# the gates (BUILD_PLAN S17 / ARCH R-149; brackets: SUT-R's R-19 hold; parentheses: the SUT-R replay of R-142)
GATES = [("chg100", "changes per 100 engine bars", "<=", 18.0, 23.9, 14.7),
         ("perbar", "per-bar reach within H", ">=", 0.66, 0.745, 0.699),
         ("weak", "share of bars a candidate's pPrior >= shown + 0.20", "<=", 0.15, 0.031, 0.094),
         ("abandoned", "abandoned then reached within H", "<=", 0.24, 0.312, 0.175),
         ("ping", "ping-pong (same key restarts within 10 engine bars)", "<=", 0.08, 0.172, 0.035),
         ("zone_short_share", "zone targets traded into but not reached", "==", 0.0, 0.239, None)]
REPORTED = [("reached", "reached while shown", 0.443, 0.585), ("best", "shown target has the highest prior", 0.837,
                                                                0.628),
            ("short", "mean prior shortfall", 0.019, 0.054)]


def gate_table(rows_bal, rows_s16=None, rows_fast=None):
    mean = lambda rows, k: S.mean(r[k] for r in rows)  # noqa: E731
    lines, ok = [], True
    hdr = f"{'rate':<55} {'gate':>9} {'S17 BAL':>9} {'S16 file':>9} {'S17 FAST':>9} {'[S16 SUT-R]':>11} {'(replay)':>9}"
    lines.append(hdr)
    for k, lab, op, thr, br, par in GATES:
        v = mean(rows_bal, k)
        p = v <= thr + 1e-12 if op == "<=" else v >= thr - 1e-12 if op == ">=" else abs(v - thr) < 1e-12
        ok &= p
        s16 = f"{mean(rows_s16, k):9.3f}" if rows_s16 else f"{'-':>9}"
        fa = f"{mean(rows_fast, k):9.3f}" if rows_fast else f"{'-':>9}"
        lines.append(f"{lab:<55} {op + ' ' + format(thr, 'g'):>9} {v:9.3f} {s16} {fa} {br:11.3f} "
                     f"{('(' + format(par, '.3f') + ')') if par is not None else '-':>9}  {'PASS' if p else 'FAIL'}")
    for k, lab, br, par in REPORTED:
        v = mean(rows_bal, k)
        s16 = f"{mean(rows_s16, k):9.3f}" if rows_s16 else f"{'-':>9}"
        fa = f"{mean(rows_fast, k):9.3f}" if rows_fast else f"{'-':>9}"
        lines.append(f"{lab + ' (reported)':<55} {'-':>9} {v:9.3f} {s16} {fa} {br:11.3f} {'(' + format(par, '.3f') + ')':>9}")
    return ok, lines


# ── (iii) the FX-NQ5-1218 fixture (BUILD_PLAN S17; synthetic) ───────────────────────────────────────────────────────
TICK = 0.25
M5 = 300_000
T0 = 1_699_930_800_000        # the walks' first bar (r142_dol_hold_sim.py --write-csv): 2023-11-14 03:00 UTC


def _q(x):
    return round(x / TICK) * TICK


def atr14(rows):
    """ta.atr(14) at the last row (RMA seeded with the SMA of the first 14 true ranges)."""
    tr = []
    for j, r in enumerate(rows):
        if j == 0:
            tr.append(r[1] - r[2])
        else:
            pc = rows[j - 1][3]
            tr.append(max(r[1] - r[2], abs(r[1] - pc), abs(r[2] - pc)))
    a = sum(tr[:14]) / 14
    for x in tr[14:]:
        a = (a * 13 + x) / 14
    return a


def fixture_1218(variant="a", ext=None, warm=9000, drift_bars=5000, seed=1218):
    """FX-NQ5-1218 as (time, open, high, low, close, volume) rows. Warm-up: the walk of test_r67_export.py's law
    (steps N(0, 40), wicks U(0, 30); stdlib random, seed 1218) on the 0.25 tick, the last drift_bars bars with a drift
    of −0.04·A_w per bar (A_w = ATR14 of the drift-free part). Then, in units of A = ATR14 at the end of the warm-up
    and C0 = its close: S0 a p = 5 swing high X at C0 + 3.5·A; S1 a 14-bar rally to C0 + 3.2·A with two p = 5 swing
    lows near C0 + 0.5·A and C0 + 1.0·A; S2 a 12-bar range 2.4-3.0·A ending in an NR7 bar; S3 a 10-bar drop to
    C0 − 0.3·A with one bearish candle (body >= 1.2·A) leaving a bearish FVG 1.6-1.9·A, through both swing lows;
    S4 a 4-bar bounce to C0 + 0.9·A, then (variants a, b) a quiet 13-bar tail near 0.85·A for (i). Variant b: S1's top trades X by one tick. Variant c: S4 is extended (ext bars of
    a slow drift down then up, <= 60) and one bar trades one tick into the FVG's near edge and reverses, then later
    bars enter the zone (the Z4 / Z3 bars). Returns (rows, marks) with the segment boundaries and key prices."""
    rng = random.Random(seed)
    rows = []
    c = 30_000.0
    free = warm - drift_bars
    for j in range(warm):
        o = c
        c = c + rng.gauss(0, 40.0)
        rows.append([o, max(o, c) + rng.uniform(0, 30), min(o, c) - rng.uniform(0, 30), c])
    aw = atr14([[_q(x) for x in r] for r in rows[:free]])
    for j in range(free, warm):
        s = -0.04 * aw * (j - free + 1)
        rows[j] = [x + s for x in rows[j]]
    rows = [[_q(x) for x in r] for r in rows]
    for j in range(1, warm):          # chain opens to the previous close after rounding
        rows[j][0] = rows[j - 1][3]
        rows[j][1] = max(rows[j][1], rows[j][0], rows[j][3])
        rows[j][2] = min(rows[j][2], rows[j][0], rows[j][3])
    A = atr14(rows)
    C0 = rows[-1][3]
    marks = dict(A=A, C0=C0, warm=warm, aw=aw)
    seg = []

    def bar(o, h, l, cl):
        o, h, l, cl = _q(C0 + o * A), _q(C0 + h * A), _q(C0 + l * A), _q(C0 + cl * A)
        seg.append([o, max(h, o, cl), min(l, o, cl), cl])

    def path(o, h, l, cl):  # in A units, chained opens
        bar(o, h, l, cl)

    # S0: up 8 bars to X = 3.5·A, then down 8 bars to 0.65·A (lows strictly falling, all above 0.5·A)
    marks["S0"] = warm
    up = [0.0, 0.45, 0.9, 1.35, 1.8, 2.25, 2.7, 3.1]
    for k in range(8):
        o = up[k]
        cl = up[k + 1] if k + 1 < 8 else 3.3
        path(o, cl + 0.1 if k < 7 else 3.5, o - 0.08, cl)
    dn = [3.3, 3.0, 2.6, 2.2, 1.8, 1.45, 1.1, 0.85, 0.7]
    for k in range(8):
        path(dn[k], dn[k] + 0.05, dn[k + 1] - 0.06, dn[k + 1])
    xi = warm + 7
    marks["X_bar"], marks["X"] = xi, _q(C0 + 3.5 * A)
    # S1: 14 bars; swing low 1 on its first bar (0.5·A), swing low 2 on its 7th (1.0·A), top 3.2·A on its last
    marks["S1"] = warm + len(seg)
    top = 3.5 + TICK / A if variant == "b" else 3.2
    s1 = [(0.7, 1.2, 0.5, 1.15), (1.15, 1.3, 1.12, 1.25), (1.25, 1.55, 1.15, 1.5), (1.5, 1.7, 1.4, 1.6),
          (1.6, 1.65, 1.3, 1.35), (1.35, 1.4, 1.1, 1.15), (1.15, 1.25, 1.0, 1.2), (1.2, 1.55, 1.12, 1.5),
          (1.5, 1.9, 1.45, 1.85), (1.85, 2.3, 1.8, 2.25), (2.25, 2.65, 2.2, 2.6), (2.6, 2.95, 2.55, 2.9),
          (2.9, 3.1, 2.8, 3.05), (3.05, top, 2.95, 3.0)]
    for b in s1:
        path(*b)
    marks["S1_top_bar"] = warm + len(seg) - 1
    # S2: 12 bars between 2.4·A and 3.0·A, the last an NR7 bar
    marks["S2"] = warm + len(seg)
    s2 = [(3.0, 3.0, 2.6, 2.7), (2.7, 2.95, 2.45, 2.9), (2.9, 2.98, 2.5, 2.55), (2.55, 2.9, 2.4, 2.85),
          (2.85, 2.97, 2.5, 2.6), (2.6, 2.9, 2.42, 2.8), (2.8, 2.96, 2.55, 2.65), (2.65, 2.92, 2.45, 2.88),
          (2.88, 2.95, 2.5, 2.58), (2.58, 2.85, 2.44, 2.8), (2.8, 2.9, 2.55, 2.7), (2.7, 2.78, 2.66, 2.72)]
    for b in s2:
        path(*b)
    # S3: 10 bars down to −0.3·A; bar 3 is the big bearish candle (open 2.05, close 0.8: body 1.25·A); the FVG is
    # [high of bar 4, low of bar 2] = [1.6·A, 1.9·A]
    marks["S3"] = warm + len(seg)
    s3 = [(2.72, 2.75, 2.3, 2.35), (2.35, 2.4, 1.9, 2.05), (2.05, 2.08, 0.78, 0.8), (0.8, 1.6, 0.6, 0.7),
          (0.7, 0.75, 0.3, 0.4), (0.4, 0.45, 0.05, 0.1), (0.1, 0.2, -0.15, -0.1), (-0.1, 0.0, -0.3, -0.2),
          (-0.2, -0.05, -0.28, -0.1), (-0.1, 0.05, -0.2, 0.0)]
    for b in s3:
        path(*b)
    marks["FVG"] = (_q(C0 + 1.6 * A), _q(C0 + 1.9 * A))
    marks["S3_low"] = _q(C0 - 0.3 * A)
    # S4: a 4-bar bounce to 0.9·A
    marks["S4"] = warm + len(seg)
    s4 = [(0.0, 0.35, -0.05, 0.3), (0.3, 0.6, 0.25, 0.55), (0.55, 0.8, 0.5, 0.75), (0.75, 0.9, 0.7, 0.85)]
    for b in s4:
        path(*b)
    marks["S4_last"] = warm + len(seg) - 1
    if variant != "c":                  # (i) reads the last S4 bar and the next 12 engine bars: a quiet 13-bar tail
        lvl = 0.85
        for k in range(13):
            nl = 0.85 + (0.06 if k % 2 == 0 else -0.04)
            path(lvl, max(lvl, nl) + 0.05, min(lvl, nl) - 0.05, nl)
            lvl = nl
        marks["tail"] = (marks["S4_last"] + 1, warm + len(seg) - 1)
    if variant == "c":
        n_ext = 30 if ext is None else ext
        marks["ext"] = n_ext
        dn_n = min(20, n_ext // 2)
        lvl = 0.85
        for k in range(dn_n):           # slow drift down
            nl = 0.85 - 0.6 * (k + 1) / dn_n
            path(lvl, lvl + 0.05, nl - 0.05, nl)
            lvl = nl
        up_n = n_ext - dn_n
        for k in range(up_n):           # slow drift up toward the FVG's near edge (1.6·A), staying below 1.45·A
            nl = lvl + (1.45 - lvl) / (up_n - k)
            path(lvl, nl + 0.03, lvl - 0.04, nl)
            lvl = nl
        marks["entry_bar"] = warm + len(seg)
        e = 1.6 + TICK / A               # one tick into the near edge, then a reversal
        path(lvl, e, lvl - 0.1, 1.25)
        for b in [(1.25, 1.3, 1.0, 1.05), (1.05, 1.15, 0.95, 1.1), (1.1, 1.5, 1.05, 1.45), (1.45, 1.75, 1.4, 1.7),
                  (1.7, 2.0, 1.65, 1.95), (1.95, 2.1, 1.9, 2.05)]:
            path(*b)                     # later bars: into the zone (Z4) and through it (Z3)
        marks["zone_later"] = (marks["entry_bar"] + 1, warm + len(seg) - 1)
    rows += seg
    out = []
    for j, r in enumerate(rows):
        out.append((T0 + j * M5, r[0], max(r[0], r[1], r[3]), min(r[0], r[2], r[3]), r[3], 1000.0))
    marks["n"] = len(out)
    return out, marks


def write_csv(rows, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("time,open,high,low,close,volume\n")
        for r in rows:
            f.write(f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]},{r[5]}\n")


# ── the label / tooltip dumps (probe input hTxt) ───────────────────────────────────────────────────────────────────
def texts(run):
    """{bar_index: [label text, tooltip]} from the probe's HTX / HTP alert() messages."""
    out = {}
    for a in run.alerts:
        m = a.get("message") or ""
        if a.get("type") != "alert" or not (m.startswith("HTX|") or m.startswith("HTP|")):
            continue
        tag, b, txt = m.split("|", 2)
        out.setdefault(int(b), ["", ""])[0 if tag == "HTX" else 1] = txt
    return out


# ── the label rebuild and the string scans (BUILD_PLAN S17 acceptance; probes S17_hold + S17_text, hTxt on) ──────
T_TITLES = ["t dsDol", "t slotMin", "t dqWj", "t warm", "t firstBarT", "t T confBar", "t sweepLive", "t dqWs", "t tfWarn",
            "t hFell", "t bias H", "t bias S", "t bias E", "h T src", "h T brk", "Reach ▲ H [K4·L4, na until calibrated]",
            "Reach ▼ H [K4·L4, na until calibrated]"]
R94 = ("Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another "
       "target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1].")
R107 = ("The nearer liquidity, not a direction call: in a test on prior-day highs and lows, the day's close moved toward "
        "the nearer one about half the time [L4]")
R109 = "this target's reach prior ranks at or above"
ZONE_S = "A zone counts as reached when price trades into it by one tick [L1]"
S7A = "provisional: in testing, a live breach closed back inside"
R115 = "Continuous futures: use the chart's back-adjustment setting."
FIRST_S = "Formed before this chart's first bar"
BANNED = re.compile(r"\bBUY\b|\bSELL\b|\bstop\b|R:R|\bedge\b|win rate|accuracy|marker|qualified|scenario colour")
DQ_DEGRADED, WARM_BARS, SLOT_WARM, WV_FROM = 11, 513, 5, 99
WHY_TXT = {1: "the most reachable target when none was shown", 2: "the previous target was reached",
           3: "the previous target was removed", 4: "the previous target got more than 6.6 ATR away"}
C9_TITLE = "APEX DOL target reached"


def level_name(kind, src, brk, or_in="Off"):
    """f_levelName (pine L2132) for the default inputs (Opening Range "Off")."""
    k = 0 if kind == 8 else 1 if kind == 9 else kind
    hs = {3: "ASIA", 4: "LDN", 5: "NY AM", 9: "NY PM", 10: "SESS", 11: or_in, 6: None, 7: None, 8: None}
    if k in (0, 1):
        if src in (3, 4, 5, 9, 10, 11):
            base = hs[src] + (" H" if k == 0 else " L")
        else:
            base = {6: ("PDH", "PDL"), 7: ("PWH", "PWL"), 8: ("PMH", "PML"), 2: ("HTF BSL", "HTF SSL"),
                    1: ("STF BSL", "STF SSL"), 12: ("RANGE H", "RANGE L")}.get(src, ("BSL", "SSL"))[k]
    else:
        base = {2: "BULL FVG", 3: "BEAR FVG", 4: "BULL BRK" if brk else "BULL OB",
                5: "BEAR BRK" if brk else "BEAR OB"}.get(k, "LEVEL")
    return "HTF " + base if kind in ZONE_KINDS and src == 2 else base


def _ny(ms):
    """formT (epoch ms) as the tooltip prints it: "Wed 21 Jan 2026 13:45" in America/New_York"""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    t = datetime.fromtimestamp(ms / 1000, ZoneInfo("America/New_York"))
    return f"{('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')[t.weekday()]} {t.day:02d} " \
           f"{('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')[t.month - 1]} " \
           f"{t.year} {t.hour:02d}:{t.minute:02d}"


def _kind_names(kind):
    """every name f_levelName can give an object of this kind (any src, breaker or not; default inputs)"""
    return {level_name(kind, src, brk) for src in range(0, 16) for brk in (False, True)}


def fmt1(x):
    """the strings str.tostring(x, "0.0") may print: both roundings when x sits on a half step (no fixed rule assumed)"""
    lo = math.floor(x * 10) / 10
    if abs(x * 10 - math.floor(x * 10) - 0.5) < 1e-9:
        return {f"{lo:.1f}", f"{lo + 0.1:.1f}"}
    return {f"{round(x, 1):.1f}"}


def dq_words(j, ws, warm, bix, slot):
    if j == 1:
        if not warm:
            return f"○ warming {bix}/{WARM_BARS} [L1]"
        if slot is not None and slot < SLOT_WARM:
            return f"○ volatility slots {int(slot)}/{SLOT_WARM} sessions [L1]"
        return "○ volatility warming [L1]"
    if j == 2:
        return "● non-standard chart: DOL off [L1]"
    if j == 3:
        return "◐ event risk unknown [L1]"
    if j == 4:
        return "◐ volume unavailable [L1]" if ws == DQ_DEGRADED else f"○ volume warming {bix}/{WV_FROM} [L1]"
    return ""


def labels(run, n_hold=2, max_report=30):
    """Rebuild every dumped label from the exported plots, line by line, and run the string scans on label and
    tooltip; check class 9 against the bars where the label gains "previous: … reached ✓ [L1]" (R-147, R-144)."""
    run.load_cols(H_TITLES + T_TITLES)
    for t in H_TITLES + T_TITLES:          # a title the run lacks reads na
        run.c.setdefault(t, [None] * run.n)
    c, tx = run.c, texts(run)
    if not tx:
        raise SystemExit(f"{run.path}: no HTX/HTP alert dump (run with --inputs '{{\"hTxt\":true}}')")
    rowof = {int(b): i for i, b in enumerate(c["h bix"]) if b is not None}
    c9 = {int(a["bar_index"]) for a in run.alerts if a.get("type") == "alertcondition" and a.get("title") == C9_TITLE}
    fails, cnt = [], {"labels": 0, "targets": 0, "zone": 0, "ds_warm": 0, "line3": 0, "outcome": 0, "dq": 0,
                      "first_bar": 0, "r115": 0, "sweep": 0, "c9": len(c9), "c9_gain": 0, "held": 0, "no_target": 0}

    def bad(b, m):
        if len(fails) < max_report:
            fails.append(f"bar {b}: {m}")
        cnt["fail"] = cnt.get("fail", 0) + 1

    prev_name, prev_b, prev_kind, out_ref = None, None, None, None
    gains = set()
    for b in sorted(tx):
        lab, tip = tx[b]
        i = rowof.get(b)
        if i is None:
            bad(b, "no probe row")
            continue
        cnt["labels"] += 1
        L = lab.split("\n")
        g = lambda t: c[t][i]
        side, kind = g("h side"), g("h T kind")
        why, chg, neng = g("h dolWhy"), g("h chgN"), g("h nEng")
        out_on = bool(g("h out"))
        exp = []
        if kind is None:                       # no target (or the hold is empty)
            cnt["no_target"] += 1
            exp.append({"DOL: no target within 6 ATR [L2]"})
        else:
            cnt["targets"] += 1
            nm = level_name(int(kind), int(g("h T src")), bool(g("h T brk")))
            exp.append({"DOL " + ("▲ " if g("h side") == 1 else "▼ ") + nm})
            ds = g("t dsDol")
            dsp = "DS — (rank warms up)" if ds is None else \
                f"Draw Score {int(ds)}/100 (nearness vs recent targets, not a chance) [K2·L4]"
            exp.append({f + " ATR away [L2] · " + dsp for f in fmt1(g("h T dAtr"))})
            reach = g("Reach ▲ H [K4·L4, na until calibrated]" if side == 1 else "Reach ▼ H [K4·L4, na until calibrated]")
            tk = run.key("h Tu" if side == 1 else "h Td", i)
            l3 = None
            if reach is not None and tk is not None:
                l3 = re.compile(r"Est\(%d\) %d%% ±\d+ \[K4·L4\]$" % (int(g("h H")), round(100 * reach))) \
                    if tk == run.key("h T", i) else {"chance shown only for this side's nearest target [L1]"}
        k = 1 if kind is None else 2
        rest = L[k:]
        if kind is not None:
            if l3 is not None and rest and (l3.match(rest[0]) if hasattr(l3, "match") else rest[0] in l3):
                cnt["line3"] += 1
                rest = rest[1:]
            elif rest and (rest[0].startswith(("PoT(", "Est(")) or rest[0].startswith("chance shown only")):
                bad(b, f"line 3 {rest[0]!r} while the Reach plot is {reach!r}")
                rest = rest[1:]
        # the outcome line
        if out_on:
            cnt["outcome"] += 1
            w = int(why) if why is not None else None
            nm_old = ".+"   # f_levelName of the old object as of the change bar: its src may change on that bar
            pat = {2: r"previous: (%s) reached ✓ \[L1\]$", 5: r"previous: (%s) dropped, this target is much nearer \[L1\]$",
                   4: r"previous: (%s) dropped \(now too far away\) \[L1\]$",
                   3: r"previous: (%s) dropped \((data gap|too many levels nearby|no longer valid)\) \[L1\]$"}.get(w)
            mo = re.match(pat % nm_old, rest[0]) if (rest and pat is not None) else None
            if mo is None:
                bad(b, f"outcome line {rest[:1]!r} (dolWhy {w}, previous name {prev_name!r})")
            else:
                if chg == neng:
                    # S17b review: the old name is a name of the previous target's kind (its src may be retyped on
                    # the change bar, its kind never: the kind is part of the key), and the line is kept as built
                    if prev_kind is not None and mo.group(1) not in _kind_names(prev_kind):
                        bad(b, f"outcome line names {mo.group(1)!r}, not a name of the previous target's kind {prev_kind}")
                    if prev_name is not None and mo.group(1) != prev_name:
                        cnt["old_name_retyped"] = cnt.get("old_name_retyped", 0) + 1
                    out_ref = (chg, rest[0])
                elif out_ref is not None and out_ref[0] == chg and rest[0] != out_ref[1]:
                    bad(b, f"outcome line {rest[0]!r} differs from the change bar's {out_ref[1]!r}")
                if w == 2 and chg == neng:
                    gains.add(b)
            rest = rest[1:]
        elif rest and rest[0].startswith("previous: "):
            bad(b, f"outcome line {rest[0]!r} while h out = 0")
            rest = rest[1:]
        tail = []
        if kind is not None:
            if g("t sweepLive"):
                cnt["sweep"] += 1
                tail.append("Traded through · live · provisional")
            j = g("t dqWj")
            j = -1 if j is None else int(j)
            if j >= 0 and j != 2:
                wds = dq_words(j, g("t dqWs"), bool(g("t warm")), b, g("t slotMin"))
                if wds:
                    cnt["dq"] += 1
                    tail.append(wds)
            if g("t tfWarn"):
                tail.append("⚠ chart TF above the execution TF (auto-fit off) [L1]")
            if g("t hFell"):
                tail.append(re.compile(r"⚠ Horizon .+ applies only with Trading Style = Custom, so this chart uses 20 bars \[L1\]$"))
            tail.append("not a trade signal")
        if kind is not None and len(rest) != len(tail):
            bad(b, f"label tail {rest!r} != {tail!r}")
        elif kind is not None:
            for a_, e_ in zip(rest, tail):
                if not (e_.match(a_) if hasattr(e_, "match") else a_ == e_):
                    bad(b, f"label line {a_!r} != {e_!r}")
        if kind is None and rest:
            bad(b, f"no-target label carries {rest!r}")
        for a_, e_ in zip(L, exp):
            if a_ not in e_:
                bad(b, f"label line {a_!r} not in {sorted(e_)!r}")
        if kind is not None and len(L) < 2:
            bad(b, f"label too short {L!r}")
        # the target tooltip scans
        if kind is not None:
            ds = g("t dsDol")
            if R94 not in tip:
                bad(b, "R-94 sentence missing")
            if tip.count(R107) != 1:
                bad(b, "R-107 sentence missing or repeated")
            if (R109 in tip) != (ds is not None):
                bad(b, f"R-109 sentence {'present' if R109 in tip else 'absent'} with DS {ds}")
            cnt["ds_warm"] += ds is not None
            zone = int(kind) in ZONE_KINDS
            cnt["zone"] += zone
            if (ZONE_S in tip) != zone:
                bad(b, f"zone sentence {'present' if ZONE_S in tip else 'absent'} on kind {kind}")
            if (S7A in tip) != bool(g("t sweepLive")):
                bad(b, "7a sentence does not follow the provisional tag")
            mf = re.search(r"\nformed (\w{3} \d\d \w{3} \d{4} \d\d:\d\d) NY \[L1\] · age ([\d,]+) bars \[L2\]", tip)
            if not mf:
                bad(b, "'formed … · age …' missing")
            else:
                # S17b review (brief item 18): age = bar_index − confBar, formed = formT in New York time
                cb, ftv = g("t T confBar"), g("h T formT")
                if cb is not None and int(mf.group(2).replace(",", "")) != b - int(cb):
                    bad(b, f"age {mf.group(2)} != bar_index − confBar = {b - int(cb)}")
                if ftv is not None and mf.group(1) != _ny(ftv):
                    bad(b, f"formed {mf.group(1)!r} != formT in New York {_ny(ftv)!r}")
                cnt["age_checked"] = cnt.get("age_checked", 0) + (cb is not None)
            fb = (FIRST_S in tip)
            cnt["first_bar"] += fb
            ft, fbt = g("h T formT"), g("t firstBarT")
            if fb != (ft is not None and fbt is not None and ft < fbt):
                bad(b, f"first-bar sentence {fb} with formT {ft} firstBarTime {fbt}")
            if "Shown since " not in tip:
                bad(b, "'Shown since' missing")
            w = int(why) if why is not None else None
            wt = WHY_TXT.get(w) if w != 5 else None if n_hold == math.inf else ("it was much nearer than the previous target for %d %s" %
                                                (n_hold, "bar" if n_hold == 1 else "bars in a row"))
            if wt is None or ("\nWhy this target: " + wt + " [L1]") not in tip:
                bad(b, f"'Why this target' does not read dolWhy {w}")
            cnt["r115"] += R115 in tip
            if not tip.endswith("\nNot a trade signal."):
                bad(b, "tooltip does not end with 'Not a trade signal.'")
        # the scans over every text
        for t_ in (lab, tip):
            if BANNED.search(t_):
                bad(b, f"banned word {BANNED.search(t_).group(0)!r}")
            if "%" in t_ and not re.search(r"Est\(\d+\) \d+% ±\d+ \[K4", t_):
                bad(b, "'%' outside a K4 value")
            if "colour = live qualified state" in t_ or "fills it to its midpoint" in t_:
                bad(b, "retired wording")
            if t_.count("The nearer liquidity") != t_.count(R107) or "H1b" in t_:
                bad(b, "another wording of the R-107 sentence, or its retired experiment code")
        if kind is not None and c["t dsDol"][i] is not None and "not a chance" not in (L[1] if len(L) > 1 else ""):
            bad(b, "'not a chance' missing on line 2")   # (h); while DS warms up line 2 reads "DS — (rank warms up)"
        cnt["no_chance_ds_na"] = cnt.get("no_chance_ds_na", 0) + (kind is not None and c["t dsDol"][i] is None)
        prev_name = L[0][6:] if kind is not None and L[0].startswith("DOL ") else None
        prev_kind = None if kind is None else int(kind)
        prev_b = b
    # class 9 ⇔ the label gains the reached outcome line (except held bars)
    held = {int(c["h bix"][i]) for i in range(run.n) if c["h c9raw"][i] and not c["h c9fire"][i]}
    cnt["held"] = len(held)
    cnt["c9_gain"] = len(gains)
    for b in sorted(c9 - gains):
        bad(b, "class 9 without the label gaining 'previous: … reached ✓'")
    for b in sorted(gains - c9 - held):
        bad(b, "label gains 'previous: … reached ✓' without class 9")
    return {"path": run.path, "counts": cnt, "fails": fails, "verdict": "PASS" if not cnt.get("fail") else "FAIL"}


# ── FX-NQ5-1218 assertions (a)-(i) (BUILD_PLAN S17; run on the fixture CSVs of fixture_1218) ───────────────────
def _rows_csv(path):
    with open(path, encoding="utf-8") as f:
        next(f)
        return [[float(x) for x in ln.split(",")[1:5]] for ln in f if ln.strip()]


def _eng(run, eng_title):
    return [i for i in range(run.n) if run.c[eng_title][i]]


def _fvg_holds(c, pre, i, lo, hi, tick):
    """True when the probe row pre (h T / h Tu / h Td) on bar i is a bearish FVG zone (kind 3) whose near edge is lo
    and whose top covers hi: the zone holding the marked gap [lo, hi], after any void merge (R-12)."""
    k, tp, bt = c[pre + " kind"][i], c[pre + " top"][i], c[pre + " bottom"][i]
    return k == 3 and tp is not None and bt is not None and abs(bt - lo) < tick / 2 and tp >= hi - tick / 2


def fx_report(a17, a16, b17, c17, ma, mb, mc, csv_a=None, n_hold=2):
    """FX-NQ5-1218 (a)-(i). a17/b17/c17: S17 runs (hold + text probes, hTxt) on variants a, b, c; a16: the S16 file
    with probes/S16_hold_score_probe.pine on variant a; m*: the fixture marks. Returns {item: {...,"ok": bool}}."""
    R = {}
    tick = TICK
    for r in (a17, b17, c17):
        r.load_cols(H_TITLES + T_TITLES)
    a16.load_cols(G_TITLES)

    def key_at(r, i, pre="h T"):
        return r.key(pre, i)

    def is_x(r, i, m):
        p = r.c["h T price"][i]
        return p is not None and r.c["h side"][i] == 1 and abs(p - m["X"]) < tick / 2

    # bias rows (asserted BEAR over S1-S4, recorded)
    rows_b = {}
    for t in ("t bias H", "t bias S", "t bias E"):
        v = [a17.c[t][i] for i in range(ma["S1"], ma["S4_last"] + 1)]
        rows_b[t] = {"bear_share": sum(1 for x in v if x == -1) / len(v), "states": sorted(set(v), key=str)}
    R["bias"] = {"rows": rows_b, "ok": all(x["bear_share"] == 1.0 for x in rows_b.values())}
    # (a) the S16 file: X shown, then left before X reached or removed; changes over S1-S4 recorded
    g = a16.c
    gk = [None if g["g T kind"][i] is None else (g["g T kind"][i], g["g T keyTk"][i], g["g T formT"][i])
          for i in range(a16.n)]
    seg = range(ma["S1"], ma["S4_last"] + 1)
    shown_x = [i for i in seg if g["g price"][i] is not None and abs(g["g price"][i] - ma["X"]) < tick / 2]
    left = [i for i in seg if shown_x and i > shown_x[0] and i not in shown_x]
    chg16 = sum(1 for i in seg if gk[i] != gk[i - 1])
    xh = max(a16.c["g high"][i] for i in range(ma["X_bar"] + 1, ma["S4_last"] + 1))
    R["a"] = {"x_shown_bars": len(shown_x), "first_x": shown_x[0] if shown_x else None,
              "left_x_at": left[0] if left else None, "x_reached": xh > ma["X"], "changes_S1_S4": chg16,
              "ok": bool(shown_x) and bool(left) and not xh > ma["X"]}
    # (b) the S17 file keeps X from the S1 top through S2, and it ends only with an R-142 cause
    c = a17.c
    span = range(ma["S1_top_bar"], ma["S3"])
    held = [i for i in span if c["h engine"][i] and is_x(a17, i, ma)]
    eng_span = [i for i in span if c["h engine"][i]]
    end = next((i for i in range(ma["S1_top_bar"], a17.n) if c["h engine"][i] and not is_x(a17, i, ma)), None)
    end_why = c["h dolWhy"][end] if end is not None else None
    end_chg = end is not None and c["h chgN"][end] == c["h nEng"][end]
    R["b"] = {"engine_bars": len(eng_span), "x_shown": len(held), "end_bar": end, "end_why": end_why,
              "end_is_change": end_chg,
              "ok": len(held) == len(eng_span) > 0 and end is not None and end_chg and end_why in (2, 3, 4, 5)}
    # (c) over S3: changes only by dolWhy 2-5 under the switch bound (causes() checks the bound on every bar)
    cz = causes(a17, n_hold)
    s3 = [i for i in range(ma["S3"], ma["S4"]) if c["h engine"][i] and c["h chgN"][i] == c["h nEng"][i]
          and key_at(a17, i) != key_at(a17, i - 1)]
    R["c"] = {"changes": [(i, c["h dolWhy"][i]) for i in s3], "causes": cz["verdict"], "cause_fails": cz["n_fail"],
              "ok": cz["verdict"] == "PASS" and all(c["h dolWhy"][i] in (2, 3, 4, 5) for i in s3)}
    # (d) every hold start in S1-S4 is the candidate with the highest pPrior on its start bar (R-143)
    st, badd = [], []
    for i in range(ma["S1"], ma["S4_last"] + 1):
        if c["h engine"][i] and c["h chgN"][i] == c["h nEng"][i] and key_at(a17, i) is not None:
            ps = [x for x in (c["h cP pPrior"][i], c["h cM pPrior"][i]) if x is not None]
            pt = c["h T pPrior"][i]
            st.append((i, c["h dolWhy"][i], pt, max(ps) if ps else None))
            if ps and pt is not None and pt < max(ps) - 1e-9:
                badd.append(i)
    R["d"] = {"starts": st, "not_best": badd, "ok": not badd}
    # (e) the S3 FVG not shown (nor T) before its Z1 clearance; the S3 low not before its p = 5 confirmation
    # The engine holds the S3 gap in the zone that contains it: S2's last bar and S3 bars 0-3 print three consecutive
    # bearish gaps, which the void merge (R-12) joins into one zone [S3 gap low, S2 last low] keyed and confirmed at
    # the first gap (confBar frozen at creation, formT = its middle candle). The S3 FVG is therefore the kind-3 zone
    # whose near edge is the marked gap low and whose top covers the marked gap high; its Z1 clock runs from the
    # bar after its formT bar (the engine's confBar).
    lo_f, hi_f = ma["FVG"]
    first_fvg, fz = None, None
    for i in range(ma["S3"], a17.n):
        for pre in ("h T", "h Tu", "h Td"):
            if _fvg_holds(c, pre, i, lo_f, hi_f, tick):
                first_fvg, fz = i, (c[pre + " kind"][i], c[pre + " keyTk"][i], c[pre + " formT"][i],
                                    c[pre + " bottom"][i], c[pre + " top"][i])
                break
        if first_fvg is not None:
            break
    rows_a = _rows_csv(csv_a) if csv_a else None
    conf = ma["S3"] + 3                     # the marked gap's third candle (S3 bar 4), used only without the CSV
    if fz is not None and rows_a:
        with open(csv_a, encoding="utf-8") as f:
            next(f)
            times = [int(float(ln.split(",")[0])) for ln in f if ln.strip()]
        conf = times.index(int(fz[2])) + 1
    ok_e1 = first_fvg is None or first_fvg - conf >= 3
    if rows_a and first_fvg is not None:
        rows = rows_a
        ma_away = max((lo_f - rows[j][2]) for j in range(conf, first_fvg + 1)) / atr14(rows[:first_fvg])
    else:
        ma_away = None
    low_bar = ma["S3"] + 7
    first_low = next((i for i in range(ma["S3"], a17.n) for pre in ("h T", "h Td")
                      if c[pre + " kind"][i] == 1 and c[pre + " price" if pre == "h T" else "h Td bottom"][i] is not None
                      and abs(c[pre + " price" if pre == "h T" else "h Td bottom"][i] - ma["S3_low"]) < tick / 2), None)
    R["e"] = {"fvg_zone": fz, "fvg_conf_bar": conf, "fvg_first_T_or_shown": first_fvg, "max_away_atr_approx": ma_away,
              "s3_low_bar": low_bar, "s3_low_first_T_or_shown": first_low,
              "ok": first_fvg is not None and ok_e1 and ma_away is not None and ma_away >= 1.0
              and (first_low is None or first_low >= low_bar + 5),
              "debug_candidate_lines": "NOT RUN (Debug view not exported by the probes)"}
    # (f) variant b: S1 trades X by one tick: class 9 and "previous: <X name> reached ✓ [L1]" on that bar
    tb = mb["S1_top_bar"]
    tx_b = texts(b17)
    c9b = {int(a["bar_index"]) for a in b17.alerts if a.get("type") == "alertcondition" and a.get("title") == C9_TITLE}
    xb_shown = b17.c["h T price"][tb - 1] is not None and abs(b17.c["h T price"][tb - 1] - mb["X"]) < tick / 2
    lab = tx_b.get(tb, ["", ""])[0]
    name = tx_b.get(tb - 1, ["", ""])[0].split("\n")[0][6:]
    R["f"] = {"x_bar": tb, "x_shown_before": xb_shown, "class9": tb in c9b, "label_line": [ln for ln in lab.split("\n")
              if ln.startswith("previous: ")], "x_name": name,
              "ok": xb_shown and tb in c9b and ("previous: " + name + " reached ✓ [L1]") in lab.split("\n")}
    # (g) variant c: the S3 FVG shown before the entry; class 9 + reached line on the entry bar; none on later bars
    cc = c17.c
    eb = mc["entry_bar"]
    lo_c, hi_c = mc["FVG"]
    fv = lambda i: _fvg_holds(cc, "h T", i, lo_c, hi_c, tick)
    c9c = {int(a["bar_index"]) for a in c17.alerts if a.get("type") == "alertcondition" and a.get("title") == C9_TITLE}
    tx_c = texts(c17)
    later = range(mc["zone_later"][0], mc["zone_later"][1] + 1)
    labc = tx_c.get(eb, ["", ""])[0]
    R["g"] = {"ext": mc.get("ext", 30), "entry_bar": eb, "fvg_shown_before_entry": fv(eb - 1),
              "fvg_shown_bars_before": sum(1 for i in range(mc["S4"], eb) if fv(i)), "class9_entry": eb in c9c,
              "reached_line_entry": any(ln.startswith("previous: ") and "reached ✓" in ln for ln in labc.split("\n")),
              "class9_later": sorted(c9c & set(later)),
              "ok": fv(eb - 1) and eb in c9c and not (c9c & set(later))
              and any(ln.startswith("previous: ") and "reached ✓" in ln for ln in labc.split("\n"))}
    # (h) string scans on the fixture (the labels() rebuild and scans)
    R["h"] = {}
    for nm, r in (("a", a17), ("b", b17), ("c", c17)):
        lb = labels(r, n_hold)
        R["h"][nm] = {"verdict": lb["verdict"], "counts": lb["counts"], "fails": lb["fails"][:5]}
    R["h"]["ok"] = all(R["h"][k]["verdict"] == "PASS" for k in ("a", "b", "c"))
    # (i) what the trader sees: the last S4 bar and the next 12 engine bars
    eng = [i for i in range(ma["S4_last"], a17.n) if c["h engine"][i]][:13]
    rows_i, run_w, worst = [], 0, 0
    for i in eng:
        cands = [(pre, key_at(a17, i, pre), c[pre + " dAtr"][i], c[pre + " pPrior"][i]) for pre in ("h cP", "h cM")]
        best = max([x[3] for x in cands if x[3] is not None], default=None)
        pt = c["h T pPrior"][i]
        weak = best is not None and pt is not None and pt <= best - HOLD_DELTA
        run_w = run_w + 1 if weak else 0
        worst = max(worst, run_w)
        rows_i.append({"bar": i, "shown": key_at(a17, i), "side": c["h side"][i], "d": c["h T dAtr"][i], "p": pt,
                       "label": (texts(a17).get(i, ["", ""])[0].split("\n")[0]),
                       "cands": [(x[0], x[1], x[2], x[3]) for x in cands], "weak": weak})
    R["i"] = {"rows": rows_i, "max_consecutive_weak": worst, "ok": len(eng) == 13 and worst <= n_hold - 1}
    R["verdict"] = "PASS" if all(R[k]["ok"] for k in ("bias", "b", "c", "d", "e", "f", "g", "h", "i")) else "FAIL"
    return R


# ── CLI ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _print_replay(r):
    print(f"replay (i) {r['path']}: {r['verdict']} · {r['engine_bars']} engine bars · {r['changes']} changes "
          f"{r['why']} · {r['reached']} reached · N_HOLD {r['n_hold']} · disagreements {r['disagreements']} · "
          f"first {r['first_bad']} · near-tie bars {r['near_tie_bars']} · flagged-T side-bars {r['flagged_T_bars']} "
          f"(c_σ more likely than T_σ on {r['r149_literal_exceptions']}: R-150; F-30b's c flagged on "
          f"{r.get('c_flagged_bars', 0)}, c_σ recomputed from the slots)")
    for row in r["rows"][:12]:
        print("   ", row)


def _nhold(txt):
    """--nhold: the bars a rival must lead (R-142); LOCK = never (R-169)"""
    return math.inf if txt == "LOCK" else int(txt)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("replay")
    p.add_argument("run")
    p.add_argument("--nhold", type=_nhold, default=2)
    p.add_argument("--json")
    p = sub.add_parser("causes")
    p.add_argument("run")
    p.add_argument("--nhold", type=_nhold, default=2)
    p = sub.add_parser("score")
    p.add_argument("run")
    p.add_argument("--s16", action="store_true")
    p = sub.add_parser("gates")
    p.add_argument("--runs", required=True)
    p.add_argument("--s16")
    p.add_argument("--fast")
    p = sub.add_parser("fixture")
    p.add_argument("--variant", default="a", choices=["a", "b", "c"])
    p.add_argument("--ext", type=int)
    p.add_argument("--out", required=True)
    p = sub.add_parser("texts")
    p.add_argument("run")
    p = sub.add_parser("fx")
    p.add_argument("--a17", required=True)
    p.add_argument("--a16", required=True)
    p.add_argument("--b17", required=True)
    p.add_argument("--c17", required=True)
    p.add_argument("--marks", required=True, help="dir with marks_a.json, marks_b.json, marks_c.json")
    p.add_argument("--csv-a")
    p = sub.add_parser("labels")
    p.add_argument("run")
    p.add_argument("--nhold", type=_nhold, default=2)
    a = ap.parse_args(argv)
    if a.cmd == "replay":
        r = replay(load_h(a.run), a.nhold)
        _print_replay(r)
        if a.json:
            with open(a.json, "w", encoding="utf-8") as f:
                json.dump(r, f, default=str)
        return 0 if r["verdict"] == "PASS" else 1
    if a.cmd == "causes":
        r = causes(load_h(a.run), a.nhold)
        print(json.dumps(r, default=str))
        return 0 if r["verdict"] == "PASS" else 1
    if a.cmd == "score":
        r = run_scores(load_g(a.run) if a.s16 else load_h(a.run), a.s16)
        print(json.dumps(r))
        return 0
    if a.cmd == "gates":
        bal = [run_scores(load_h(x)) for x in a.runs.split(",")]
        s16 = [run_scores(load_g(x), True) for x in a.s16.split(",")] if a.s16 else None
        fast = [run_scores(load_h(x)) for x in a.fast.split(",")] if a.fast else None
        for lab, rows in (("BALANCED", bal), ("S16", s16), ("FAST", fast)):
            for r in rows or []:
                print(lab, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}))
        ok, lines = gate_table(bal, s16, fast)
        print("\n".join(lines))
        print("GATES", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    if a.cmd == "fixture":
        rows, marks = fixture_1218(a.variant, a.ext)
        write_csv(rows, a.out)
        print(json.dumps(marks))
        return 0
    if a.cmd == "fx":
        mk = lambda v: json.load(open(f"{a.marks}/marks_{v}.json", encoding="utf-8"))
        r = fx_report(Run(a.a17), Run(a.a16), Run(a.b17), Run(a.c17), mk("a"), mk("b"), mk("c"), a.csv_a)
        print(json.dumps(r, ensure_ascii=False, default=str, indent=1))
        return 0 if r["verdict"] == "PASS" else 1
    if a.cmd == "labels":
        r = labels(Run(a.run), a.nhold)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["verdict"] == "PASS" else 1
    if a.cmd == "texts":
        print(json.dumps(texts(Run(a.run))))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
