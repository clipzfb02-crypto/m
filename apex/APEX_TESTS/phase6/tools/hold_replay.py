#!/usr/bin/env python3
"""R-142 shown-target hold: a free-running replay of ONE run from its own probe export (ARCH §20.2 R-142, R-144, R-148,
R-150; VALIDATION_PLAN DEV-73…DEV-75). Library of start_point_check.py; it reads no .pine and no other evaluator.

Written from the ARCH text only. On each engine bar t, in order:
  1. outcome  the target shown on t−1 is reached (dolWhy 2, flagged) when the highest high since the last engine bar is
              above P (buy side) or the lowest low is below P (sell side); P = `t5 dolP1` of t−1 on the tick grid,
              equality is not a hit (R-144; R-56 for the bars since the last engine bar)
  2. removal  else it ends when it is not in its side's near set (live states 4/5/6/11 with d in [0, 6.6]): removed (3)
              or left the band (4)
  3. rival    else the candidate in {c₊, c₋} other than it with the highest prior (ties: smaller d, then +1); when its
              prior is at least the shown target's + 0.20, hCh += 1, else hCh = 0; at hCh >= N_hold it replaces (5)
  4. start    with nothing shown: F-31 on c₊ and c₋ (higher prior by more than 1e-6, else the smaller d, ties +1);
              hCh = 0; code 1 on the first start and after "none", else the code that ended the last target

INPUTS (per bar, from the run's own probe): OHLC, the engine flag, ATR14, `t5 dolP1`, the near sets with keys, T_σ,
F-30b's c, c₊ / c₋ with prior and d, and the prior on t of the target shown on t−1 (`t5 Pv *`).
COMPARED, never read as inputs (DEV-74): the shown key and side, hCh, dolWhy, the start bar and the rival. c₊ / c₋ are
themselves checked: c_σ = T_σ while T_σ is unflagged (the replay's own flag set), else the nearest unflagged in-band
member of the near set (both priors fall strictly with d, F-30, so nearest = most likely; R-150 as reviewed), and
F-30b's c = the nearest in-band member (R-93).
The exported priors and distances the replay reads are checked too, because an engine that decides on a wrong prior and
exports the same wrong prior would otherwise replay clean (R-142: every prior is the E10 cache of this bar): d of the shown
target, now and as the previous bar's target, is its near price's distance; and on one bar the priors of the previous
target, the shown one, c₊ and c₋ never rise with d clamped to [0.25, 6], and are equal where it is equal (§8.2: one curve
and one cell per bar). A run with no engine bar is a mismatch: it replays nothing.
After a bar with a mismatch the replay takes the exported state and goes on, so one planted error is one mismatch.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

DELTA_HOLD = 0.20
N_CH = {"BALANCED": 2, "FAST": 1}
LEAD_EPS = 1e-6
BAND = (0.25, 6.0)
RETAIN_HI = 6.6
NEAR_K = 32
P_TIE = 1e-9                   # exported priors carry 10 decimals: a comparison this close is decided by the export
D_TIE = 1e-7
WHY = {1: "start", 2: "reached", 3: "removed", 4: "left the band", 5: "replaced"}

#: contract titles read (apex/validation/stress/contracts/apex.json; the R-148 rows and R-93's flattened near set)
HOLD_COMPARED = ("t5 T hid", "t5 czSide", "t5 hCh", "t5 dolWhy", "t5 hStartB", "t5 rivSide", "t5 riv keyTk", "t5 riv kind",
                 "t5 riv formT", "t5 rivP")
HOLD_INPUTS = ("t5 T price", "t5 T pPrior", "t5 T dAtr", "t5 dolP1", "t5 Pv hid", "t5 Pv pPrior", "t5 Pv dAtr", "t5 cP hid",
               "t5 cP pPrior", "t5 cP dAtr", "t5 cM hid", "t5 cM pPrior", "t5 cM dAtr", "t5 Tu hid", "t5 Td hid", "t5 Cu hid",
               "t5 Cd hid", "t5 nsUp", "t5 nsDn", "t5 mintick")
#: held under a record name after start_point_check's title map (R-96 exact titles)
HOLD_RECORDS = ("engine", "atr14")


def near_titles() -> List[str]:
    return [f"t5 n{x}{s}{k}" for s in ("U", "D") for x in ("q", "k") for k in range(NEAR_K)]


def required_titles() -> List[str]:
    return list(HOLD_COMPARED) + list(HOLD_INPUTS) + near_titles() + list(HOLD_RECORDS)


def missing_titles(rec: Mapping[str, Any]) -> List[str]:
    return [t for t in required_titles() if t not in rec]


def _na(v: Any) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def _int(v: Any) -> Optional[int]:
    return None if _na(v) else int(round(float(v)))


def pack_key(kind: Any, key_tk: Any, form_t: Any) -> Optional[int]:
    """The contract's key packing (`hid`): (keyTk·16 + kind)·4e7 + floor(formT / 60000)."""
    if _na(kind) or _na(key_tk) or _na(form_t):
        return None
    return (int(key_tk) * 16 + int(kind)) * 40_000_000 + int(form_t) // 60_000


def split_key(hid: int) -> Tuple[int, int, int]:
    """(kind, keyTk, formT minutes) of a packed key."""
    q, form = divmod(hid, 40_000_000)
    key_tk, kind = divmod(q, 16)
    return kind, key_tk, form


class HoldReplay:
    """The replay of one run. Bars are the run's own (0 = its first bar). After `run()`: `mismatch` {bar: [text]},
    `starts` the bars on which a new hold starts, `key` / `side` the exported shown target per bar."""

    def __init__(self, rec: Mapping[str, Sequence[Any]], high: Sequence[float], low: Sequence[float],
                 close: Sequence[float], mode: str):
        self.rec, self.high, self.low, self.close = rec, high, low, close
        self.n = min(len(high), len(rec["t5 T hid"]))
        self.n_hold = N_CH[mode]
        self.key = [_int(v) for v in rec["t5 T hid"]]
        self.side = [_int(v) or 0 for v in rec["t5 czSide"]]
        self.engine = [_int(v) == 1 for v in rec["engine"]]
        self.mismatch: Dict[int, List[str]] = {}
        self.starts: Set[int] = set()
        self.reached: Dict[int, int] = {}                  # bar -> key flagged by the replay
        self.flags: Set[int] = set()
        self.counts = {"engine_bars": 0, "near_tie_p": 0, "near_tie_d": 0, "why_3_or_4": 0, "flagged_side_bars": 0}
        self.causes: Dict[str, int] = {}
        self._near: Dict[Tuple[int, int], Optional[Dict[int, int]]] = {}
        self._done = False

    # ---- reads -------------------------------------------------------------------------------------------------------
    def v(self, title: str, t: int) -> Any:
        return self.rec[title][t]

    def near(self, side: int, t: int) -> Optional[Dict[int, int]]:
        """{key: near price in ticks} of the side's near set on bar t; None when it is not fully exported (fails
        closed): the count is above the 32 slots, unreadable, or differs from the filled slots."""
        if (side, t) not in self._near:
            s = "U" if side > 0 else "D"
            n = _int(self.v("t5 nsUp" if side > 0 else "t5 nsDn", t))
            out: Optional[Dict[int, int]] = None
            if n is not None and 0 <= n <= NEAR_K:
                ks = [_int(self.v(f"t5 nk{s}{k}", t)) for k in range(n)]
                qs = [_int(self.v(f"t5 nq{s}{k}", t)) for k in range(n)]
                tail_empty = n == NEAR_K or _na(self.v(f"t5 nk{s}{n}", t))
                if tail_empty and all(x is not None for x in ks + qs):
                    out = {k: q % 1_000_000_000 for k, q in zip(ks, qs)}
            self._near[(side, t)] = out
        return self._near[(side, t)]

    def dist(self, side: int, tick: int, t: int) -> float:
        a = self.rec["atr14"][t]
        return math.nan if _na(a) or a <= 0 else side * (tick * float(self.v("t5 mintick", t)) - self.close[t]) / float(a)

    # ---- one engine bar's checks -------------------------------------------------------------------------------------
    def _nearest(self, side: int, t: int, skip: Set[int]) -> Optional[Set[int]]:
        """The keys that may be the nearest in-band member outside `skip` (one key unless d ties or a band edge is
        within the export's precision); an empty set = none; None = the near set is not readable."""
        near = self.near(side, t)
        if near is None:
            return None
        # equal distances = the same near price: the smaller key as (kind, keyTk, formT) goes first (R-93, §8.3)
        rows = sorted((self.dist(side, tick, t), split_key(k), k) for k, tick in near.items() if k not in skip)
        sure = [k for d, _, k in rows if BAND[0] + D_TIE <= d <= BAND[1] - D_TIE]
        maybe = {k for d, _, k in rows if abs(d - BAND[0]) < D_TIE or abs(d - BAND[1]) < D_TIE}
        out = set(sure[:1])
        if maybe:                                          # a member on a band edge within the export's precision
            self.counts["near_tie_d"] += 1
            out |= maybe | (set() if sure else {-1})
        return out

    def _candidate(self, side: int, t: int, bad: List[str]) -> Optional[Tuple[int, float, float]]:
        """c_σ on bar t as exported (key, prior, d), after the checks of R-93 (F-30b's c) and R-142 / R-150 (c_σ)."""
        s, c = ("u", "cP") if side > 0 else ("d", "cM")
        name = "c₊" if side > 0 else "c₋"
        T, C, K = _int(self.v(f"t5 T{s} hid", t)), _int(self.v(f"t5 C{s} hid", t)), _int(self.v(f"t5 {c} hid", t))
        near = self.near(side, t)
        if near is None:
            bad.append(f"{name}: the near set is not fully exported")
        else:
            want = self._nearest(side, t, set())
            if (C if C is not None else -1) not in (want or {-1}):
                bad.append(f"{name}: F-30b's c is not the nearest in-band live object")
            if T is None or T not in self.flags:
                if K != T:
                    bad.append(f"{name}: T is unflagged but the candidate is not T")
            else:
                self.counts["flagged_side_bars"] += 1
                w2 = self._nearest(side, t, self.flags)
                if (K if K is not None else -1) not in (w2 or {-1}):
                    bad.append(f"{name}: T is flagged and the candidate is not the nearest unflagged in-band object")
            if K is not None and K not in near:
                bad.append(f"{name}: the candidate is not in the near set")
        if K is None:
            return None
        p, d = self.v(f"t5 {c} pPrior", t), self.v(f"t5 {c} dAtr", t)
        if _na(p) or _na(d):
            bad.append(f"{name}: no prior or distance exported")
            return None
        if near is not None and K in near and abs(self.dist(side, near[K], t) - float(d)) > 1e-6:
            bad.append(f"{name}: the exported d is not the near price's distance")
        return K, float(p), float(d)

    def _prior_checks(self, t: int, bad: List[str]) -> None:
        """d and pPrior of the four exported targets of bar t, against the near sets and against each other."""
        pts: List[Tuple[float, float, str]] = []
        held = (self.key[t - 1], self.side[t - 1]) if t else (None, 0)
        for tag, key, side, own in (("Pv", *held, True), ("T", self.key[t], self.side[t], True),
                                    ("cP", _int(self.v("t5 cP hid", t)), 1, False), ("cM", _int(self.v("t5 cM hid", t)), -1, False)):
            near = self.near(side, t) if side else None
            if key is None or near is None or key not in near:   # not live on t: its last values are not this bar's
                continue
            p, d = self.v(f"t5 {tag} pPrior", t), self.v(f"t5 {tag} dAtr", t)
            if _na(p) or _na(d):
                if own:                                          # a candidate's na is reported by _candidate
                    bad.append(f"{tag}: no prior or distance exported for a live target")
                continue
            if own and not abs(self.dist(side, near[key], t) - float(d)) <= 1e-6:
                bad.append(f"{tag}: the exported d is not the near price's distance")
            pts.append((min(BAND[1], max(BAND[0], float(d))), float(p), tag))
        pts.sort()
        for (d0, p0, a), (d1, p1, b) in zip(pts, pts[1:]):
            if p1 - p0 > P_TIE and d1 - d0 > P_TIE or abs(p1 - p0) > P_TIE and d0 == d1:
                bad.append(f"{a} / {b}: the exported priors do not fall with the distance")

    def run(self) -> "HoldReplay":
        if self._done:
            return self
        self._done = True
        cur: Optional[int] = None
        side = hch = why = 0
        start: Optional[int] = None
        hw, lw = -math.inf, math.inf
        prev_rows = ("t5 T hid", "t5 czSide", "t5 hCh", "t5 dolWhy", "t5 hStartB")
        for t in range(self.n):
            hw, lw = max(hw, self.high[t]), min(lw, self.low[t])
            bad: List[str] = []
            if not self.engine[t]:                         # state moves on engine bars only
                if t > 0:
                    bad += [f"{f} moved on a bar that is not an engine bar" for f in prev_rows
                            if _int(self.v(f, t)) != _int(self.v(f, t - 1))]
                elif self.key[0] is not None:
                    bad.append("a target is shown before the first engine bar")
                if bad:
                    self.mismatch[t] = bad
                    cur, side = self.key[t], self.side[t]
                    hch, why, start = _int(self.v("t5 hCh", t)) or 0, _int(self.v("t5 dolWhy", t)) or 0, None
                continue
            self.counts["engine_bars"] += 1
            ended = 0
            ended34 = False
            # 1. outcome, then 2. removal
            if cur is not None:
                P, mt = self.v("t5 dolP1", t - 1), self.v("t5 mintick", t)
                if _na(P):
                    bad.append("dolP1: na while a target is shown")
                else:
                    pt = float(P) / float(mt)
                    pt = math.floor(pt + 0.5)
                    hit = hw / mt > pt + 1e-6 if side > 0 else lw / mt < pt - 1e-6
                    if hit:
                        ended = 2
                        self.flags.add(cur)
                        self.reached[t] = cur
                if not ended:
                    near = self.near(side, t)
                    if near is None:
                        bad.append("the shown target's near set is not fully exported")
                    elif cur not in near:
                        d = self.v("t5 Pv dAtr", t)
                        ended = 3
                        ended34 = _na(d) or not 0 <= float(d) <= RETAIN_HI     # its d is out: 3 or 4, not separable here
            hw, lw = -math.inf, math.inf
            cands = [x for x in ((self._candidate(1, t, bad), 1), (self._candidate(-1, t, bad), -1)) if x[0] is not None]
            self._prior_checks(t, bad)
            alts: List[Tuple[Optional[int], int, int, int]] = []       # admissible (key, side, hCh, code); first = the rule's
            rival: Optional[Tuple[Tuple[int, float, float], int]] = None
            started = False
            if cur is not None and not ended:              # 3. rival
                p0 = self.v("t5 Pv pPrior", t)
                if _int(self.v("t5 Pv hid", t)) != cur or _na(p0):
                    bad.append("Pv: the exported prior is not the shown target's")
                    p0 = math.inf
                others = [x for x in cands if x[0][0] != cur]
                if others:
                    rival = min(others, key=lambda x: (-x[0][1], x[0][2], -x[1]))
                    close_ = [x for x in others if x is not rival and abs(x[0][1] - rival[0][1]) <= P_TIE]
                    gap = rival[0][1] - (float(p0) + DELTA_HOLD)

                    def after(over: bool, r: Tuple[Tuple[int, float, float], int]) -> Tuple[Optional[int], int, int, int]:
                        h = hch + 1 if over else 0
                        return (r[0][0], r[1], 0, 5) if h >= self.n_hold else (cur, side, h, why)
                    alts.append(after(gap >= 0, rival))
                    if abs(gap) <= P_TIE:
                        self.counts["near_tie_p"] += 1
                        alts.append(after(gap < 0, rival))
                    if close_:
                        self.counts["near_tie_p"] += 1
                        alts += [after(gap >= 0, x) for x in close_]
                else:
                    alts.append((cur, side, 0, why))
            else:                                          # 4. start
                codes = [ended or 1] + ([4] if ended34 else [])
                if ended34:
                    self.counts["why_3_or_4"] += 1
                if not cands:
                    alts += [(None, 0, 0, c) for c in ([why] if not ended else codes)]
                else:
                    pick = [cands[0]]
                    if len(cands) == 2:
                        a, b = cands
                        dp = a[0][1] - b[0][1]
                        by_d = a if a[0][2] <= b[0][2] else b
                        pick = [a if dp > LEAD_EPS else b if dp < -LEAD_EPS else by_d]
                        if abs(abs(dp) - LEAD_EPS) <= P_TIE or (abs(dp) <= LEAD_EPS and abs(a[0][2] - b[0][2]) <= P_TIE):
                            self.counts["near_tie_p"] += 1
                            pick.append(b if pick[0] is a else a)
                    alts += [(x[0][0], x[1], 0, c) for x in pick for c in codes]
            got = (self.key[t], self.side[t], _int(self.v("t5 hCh", t)), _int(self.v("t5 dolWhy", t)))
            take = next((a for a in alts if a == got), alts[0])
            for nm, w, g in zip(("shown key", "shown side", "hCh", "dolWhy"), take, got):
                if w != g:
                    bad.append(f"{nm}: replay {w}, exported {g}")
            started = take[0] is not None and (cur is None or bool(ended) or take[0] != cur)
            if started:
                start = t
            if take[0] is not None and self.key[t] is not None:
                g = _int(self.v("t5 hStartB", t))
                if start is not None and g != start:
                    bad.append(f"hStartB: replay {start}, exported {g}")
                near = self.near(take[1], t) if take[1] else None
                mt = float(self.v("t5 mintick", t))
                for f in ("t5 dolP1", "t5 T price"):       # the P the next bar tests is the object's own near price
                    x = self.v(f, t)
                    if near is not None and take[0] in near and (_na(x) or math.floor(float(x) / mt + 0.5) != near[take[0]]):
                        bad.append(f"{f} is not the shown target's near price")
            if cur is not None and not ended:
                gk = pack_key(self.v("t5 riv kind", t), self.v("t5 riv keyTk", t), self.v("t5 riv formT", t))
                gs = _int(self.v("t5 rivSide", t)) or 0
                if rival is None:
                    if gk is not None or gs:
                        bad.append("rival: exported, but no other candidate")
                else:
                    ok = [x for x in cands if x[0][0] != cur and abs(x[0][1] - rival[0][1]) <= P_TIE] if gk != rival[0][0] \
                        else [rival]
                    m = next((x for x in ok if x[0][0] == gk and x[1] == gs), None)
                    gp = self.v("t5 rivP", t)
                    if m is None:
                        bad.append(f"rival: replay {rival[0][0]} side {rival[1]}, exported {gk} side {gs}")
                    elif _na(gp) or abs(float(gp) - m[0][1]) > P_TIE:
                        bad.append("rival: rivP is not the candidate's prior")
            if bad:                                        # take the exported state and go on
                self.mismatch[t] = bad
                was = cur
                cur, side, hch, why = got[0], got[1], got[2] or 0, got[3] or 0
                g = _int(self.v("t5 hStartB", t))
                started = cur is not None and (g == t or (was is not None and was != cur) or was is None)
                start = g if cur is not None else None
            else:
                cur, side, hch, why = take
                if cur is None:
                    start = None
            if started:
                self.starts.add(t)
                k = WHY.get(why, str(why))
                self.causes[k] = self.causes.get(k, 0) + 1
        if self.n and not self.counts["engine_bars"]:
            self.mismatch.setdefault(self.n - 1, []).append("no engine bar in the run: nothing was replayed")
        return self

    def report(self) -> Dict[str, Any]:
        self.run()
        bars = sorted(self.mismatch)
        return {"n_mismatch": len(bars), "first": [{"bar": b, "what": self.mismatch[b]} for b in bars[:10]],
                "holds_started": len(self.starts), "start_codes": dict(sorted(self.causes.items())),
                "reached": len(self.reached), **self.counts}
