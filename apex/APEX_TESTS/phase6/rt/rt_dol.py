"""rt_dol: the report-only DOL rows RT-21 (DEV-73, DEV-74) and RT-22 (DEV-74) of VALIDATION_PLAN §3.6.

Input: SUT-R runs (`ref/tests/run_plain.py --dump` files or `--stream-dir` directories), read with vpd.load_run. One
run = one (dataset, TF, H, mode). Nothing here re-implements the shown-target hold for a verdict: RT-21's R-142 arm
reads the R-148 hold fields SUT-R exports, under the titles that probes/S20_t5_probe.pine and contracts/apex.json fix;
a run without them is NOT RUN ("SUT-R hold pending", VP §3.4 as amended by DEV-73/74). The R-19 arm (the S16 rule) is
R-19's side hold replayed on the same run's T₊/T₋ and `leadSide` (DEV-56 X-DOL, first bullet).

RT-21 columns (DEV-74), per run and arm, from engine bar W0 = 600 as in ARCH R-149's synthetic values:
  changes per 100 engine bars   holds started / engine bars × 100
  per-bar reach within H        the target shown on an engine bar is traded through within the next H bars
  candidate share               engine bars on which a candidate's pPrior >= the shown target's + 0.20
  prior shortfall               mean of max(0, best candidate's pPrior − the shown target's)
  reached while shown           ended holds that ended reached (R-142: `dolWhy` 2; R-19: one tick through the near price
                                as of the previous engine bar while shown)
  abandoned then reached        ended holds that ended unreached but were traded through within H bars of their start
  ping-pong                     holds whose R-148 key (kind, keyTk, formT) also started a hold within the 10 engine bars
                                before
  cause shares                  ended holds per `dolWhy` (2 reached, 3 removed, 4 left the band, 5 replaced)
RT-22: reach within H of the shown target of an engine bar, bars on which >= 2 of the 3 bias rows (D, 4H, 1H) name the
opposite side against the others, matched on d in 0.5-ATR bins, week-block bootstrap (VP §5 item 4 interval).

Both rows are report only and non-blocking: no weight, no constant and no wording in v1 depends on them.
"""
from __future__ import annotations

import math
import os
import re
import sys
from collections import deque
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

import rtcore as R

HERE = os.path.dirname(os.path.abspath(__file__))
VPD = os.path.join(R.P6, "vpd")
REF = os.path.join(R.P6, "ref")
if VPD not in sys.path:
    sys.path.insert(0, VPD)
import vpdstats as VS  # noqa: E402
import vpd as VPDM  # noqa: E402

SIM_OUT = os.path.join(R.ROOT, "apex", "APEX_KNOWLEDGE_BASE", "36_APEX_ARCHITECTURE", "checks",
                       "r142_dol_hold_sim.out.txt")
W0 = 600                         # first scored bar (r142_dol_hold_sim.py W0; ARCH R-149's values start there)
HOLD_DELTA = 0.20                # ARCH R-142 Δ_hold (the candidate share's threshold, DEV-74)
R19_BARS = 2                     # ARCH R-19: another leading side takes over after 2 consecutive engine bars
WIN_BACK = 500                   # ARCH R-56: a bar's window reaches back over skipped bars, at most 500
PING_BARS = 10                   # DEV-74: engine bars
D_BIN = 0.5                      # RT-22 distance bins [ATR]
B_BOOT = 2000                    # VP §5 item 4
SEED = 20261218
CAUSE = {1: "first", 2: "reached", 3: "removed", 4: "left the band", 5: "replaced"}
IN_SAMPLE = ("D1", "D2", "D3", "D4")
P_TOL = 1e-9                     # equality of two exported priors or prices (a guard on the export, not a rule)
DESIGN_NOTE = "design-in-sample (DATA_TOUCH §5 item 1)"

SIDE = "t5 czSide"
T_KEY = ("t5 T kind", "t5 T keyTk", "t5 T formT")
HOLD_TITLES = (SIDE,) + T_KEY + ("t5 T price", "t5 T pPrior", "t5 T dAtr", "t5 dolWhy", "t5 hStartB", "t5 dolP1",
                                 "t5 cP pPrior", "t5 cM pPrior")
R19_TITLES = ("t5 leadSide", "t5 pUp", "t5 pDn") + tuple(
    f"r67T{s}.{f}" for s in ("Up", "Dn") for f in ("kind", "keyTk", "formT", "price"))
#: M13's row states (validity q_k, state s_k) as SUT-R already records them (VP-C3); the T5 probe has no plot of them
HTF_FIELDS = ("qH", "qS", "qE", "sH", "sS", "sE")
#: probe titles whose value SUT-R has recorded since before the hold, under its own field name
SUTR_NAME = {"t5 leadSide": "leadSide", "t5 pUp": "pPriorUp", "t5 pDn": "pPriorDn"}
R67_ORDER = ("kind", "keyTk", "formT", "wS", "state", "price", "src")       # ARCH §20.2 R-93 (sutr_ranking.SEL_FIELDS)

_TITLE_TO_NAME: Optional[Dict[str, str]] = None


# =====================================================================================================================
# 1. Reading a run by the shared titles
# =====================================================================================================================
def _sutr_titles() -> Dict[str, str]:
    """plot title -> record field name, from SUT-R's own record table (a dump stores fields by name)."""
    global _TITLE_TO_NAME
    if _TITLE_TO_NAME is None:
        if REF not in sys.path:
            sys.path.insert(0, REF)
        import sutr_engine as E
        _TITLE_TO_NAME = {f.title: f.name for f in E.RECORD_FIELDS if f.title}
    return _TITLE_TO_NAME


class DolRun:
    """A vpd.Run read by the shared titles. `ds` is the plan dataset id the caller states (D1..D11, or a free label)."""

    def __init__(self, run: "VPDM.Run", ds: str = ""):
        self.run, self.ds = run, ds
        self._c: Dict[str, Optional[np.ndarray]] = {}

    def _find(self, title: str) -> Optional[np.ndarray]:
        raw = self.run.raw
        if title in raw:
            return self.run.f(title)
        if "." in title:                                              # an R-93 tuple field, e.g. r67TUp.keyTk
            base, fld = title.split(".", 1)
            if base in raw and fld in R67_ORDER:
                j = R67_ORDER.index(fld)
                return np.array([np.nan if v is None or v[j] is None else float(v[j]) for v in raw[base]], dtype=float)
            return None
        name = SUTR_NAME.get(title)
        if name is None:
            name = _sutr_titles().get(title)
        return self.run.f(name) if name is not None and name in raw else None

    def col(self, title: str) -> np.ndarray:
        if title not in self._c:
            self._c[title] = self._find(title)
        v = self._c[title]
        if v is None:
            raise KeyError(title)
        return v

    def missing(self, titles: Sequence[str]) -> List[str]:
        m = []
        for t in titles:
            try:
                self.col(t)
            except KeyError:
                m.append(t)
        if self.run.ohlc is None:
            m.append("OHLC")
        if self.run.H is None:
            m.append("H")
        return m

    def slim(self) -> "DolRun":
        """Keep only the columns the two rows read, as arrays under their titles. A 5m dump holds every SUT-R field
        of up to 210,000 bars, and rt.py loads all runs before it scores the first."""
        keep: Dict[str, np.ndarray] = {}
        for t in HOLD_TITLES + R19_TITLES + HTF_FIELDS + ("engine", "t5 mintick", "priorCell"):
            v = self._find(t)
            if v is not None:
                keep[t] = v
        self.run.raw, self.run._cache, self.run.vpdx, self._c = keep, {}, None, {}
        return self

    @property
    def H(self) -> int:
        return int(self.run.H)

    @property
    def mode(self) -> str:
        return str(self.run.meta.get("mode") or "?")

    @property
    def tf(self) -> str:
        m = self.run.tf_min
        return "?" if m is None else R.tf_label(str(int(round(m))))

    def engine(self) -> np.ndarray:
        if "engine" not in self.run.raw:
            raise KeyError("engine")
        return self.run.f("engine") > 0

    def segments(self) -> List[Tuple[str, str, int, int]]:
        """(label, class, first bar, end bar): D11 (DEV-70) is a date cut, so a run can hold both parts."""
        t, n = self.run.time, self.run.n
        cut = int(np.searchsorted(t, R.D11_CUT_MS))
        out = []
        if cut > W0:
            cls = DESIGN_NOTE if self.ds in IN_SAMPLE else (
                "outside the row's dataset list (D1-D4, D11)" + (f": {self.ds}" if self.ds else ": no dataset id given"))
            out.append((self.ds or "?", cls, W0, cut))
        if n > max(cut, W0):
            out.append(("D11", "FRESH (DEV-70)", max(cut, W0), n))
        return out

    def id(self) -> Dict[str, Any]:
        inp = self.run.meta.get("inputs") or {}
        return {"run": self.run.name, "symbol": self.run.symbol, "tf": self.tf, "H": self.H, "mode": self.mode,
                "style": inp.get("style"), "horizon_input": inp.get("horizon"), "bars": self.run.n,
                "sha256": self.run.sha256}


# =====================================================================================================================
# 2. Holds of the two arms
# =====================================================================================================================
def _keys(a: Sequence[np.ndarray], ok: np.ndarray) -> List[Optional[Tuple[int, int, int]]]:
    k, tk, ft = a
    return [(int(k[i]), int(tk[i]), int(ft[i])) if ok[i] else None for i in range(len(k))]


def _new_hold(key, side, t, p) -> Dict[str, Any]:
    return {"key": key, "side": side, "start": t, "p_start": p, "end": None, "why": None, "hit": False}


def _window(hi, lo, eng_idx: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """per engine bar: the max high / min low since the previous engine bar, that bar excluded (ARCH R-56)."""
    hw, lw = hi[eng_idx].copy(), lo[eng_idx].copy()
    for j in np.flatnonzero(np.diff(eng_idx) > 1) + 1:
        t = eng_idx[j]
        a = max(eng_idx[j - 1] + 1, t - WIN_BACK)
        hw[j], lw[j] = np.nanmax(hi[a:t + 1]), np.nanmin(lo[a:t + 1])
    return hw, lw


def holds_r142(d: DolRun) -> Dict[str, Any]:
    """The shown target's holds from the R-148 export, with the export's own consistency counts (fail closed in
    `shown`): a key that changes without a new `hStartB`, an end or start whose `dolWhy` does not fit, a `dolWhy` 2
    that R-144's one-tick rule on `dolP1` of the previous engine bar does not confirm (or misses), a shown target
    without price, prior or d, a price that is not `dolP1`, a hold that starts on a target that is not its side's
    candidate (R-142 steps 3 and 4 start on c_σ, so the priors are equal), and a candidate that leads by more than
    0.20 on N_hold consecutive engine bars of one hold (step 3 replaces the target on that bar). Without the last
    four, an empty prior or candidate column would read as a candidate share and a shortfall of 0."""
    eng = np.flatnonzero(d.engine())
    side, P, ps = d.col(SIDE), d.col("t5 T price"), d.col("t5 T pPrior")
    why, hs, p1 = d.col("t5 dolWhy"), d.col("t5 hStartB"), d.col("t5 dolP1")
    ka = [d.col(t) for t in T_KEY]
    cand = {1: d.col("t5 cP pPrior"), -1: d.col("t5 cM pPrior")}
    dd = d.col("t5 T dAtr")
    n_hold = {"BALANCED": 2, "FAST": 1}.get(d.mode)
    shown = np.isfinite(side) & (side != 0) & np.isfinite(ka[0]) & np.isfinite(ka[1]) & np.isfinite(ka[2])
    keys = _keys(ka, shown)
    best = np.fmax(ps, np.fmax(cand[1], cand[-1]))
    try:
        mt = d.col("t5 mintick")
    except KeyError:
        mt = None                                    # near prices of a run sit on the grid; without the tick: raw
    hi, lo = d.run.ohlc["high"], d.run.ohlc["low"]
    hw, lw = _window(hi, lo, eng)
    bad = {"side_without_key": int(np.sum((np.nan_to_num(side[eng]) != 0) & ~shown[eng])),
           "target_without_price_prior_or_d": int(np.sum(shown[eng] & ~(np.isfinite(P) & np.isfinite(ps)
                                                                        & np.isfinite(dd) & (dd >= 0))[eng])),
           "price_not_dolP1": int(np.sum(shown[eng] & ~(np.abs(P - p1) <= P_TOL)[eng])),
           "key_vs_hStartB": 0, "hStartB_not_this_bar": 0, "cause": 0, "reached_vs_ohlc": 0,
           "start_not_a_candidate": 0, "margin_kept_past_N_hold": 0}
    weak = 0
    out: List[Dict[str, Any]] = []
    cur, prev = None, None                           # prev: the previous engine bar
    for j, t in enumerate(eng):
        t = int(t)
        k = keys[t]
        w = int(why[t]) if np.isfinite(why[t]) else 0
        thr = False
        if prev is not None and keys[prev] is not None:
            p = p1[prev]
            if mt is not None and np.isfinite(mt[t]) and mt[t] > 0 and np.isfinite(p):
                p = math.floor(p / mt[t] + 0.5) * mt[t]
            thr = bool(hw[j] > p + 1e-9) if side[prev] > 0 else bool(lw[j] < p - 1e-9)
        kch = prev is not None and k != keys[prev]
        sch = prev is not None and k is not None and keys[prev] is not None and hs[t] != hs[prev]
        if prev is not None and k is not None and keys[prev] is not None and kch and not sch:
            bad["key_vs_hStartB"] += 1
        ended = prev is not None and keys[prev] is not None and (kch or sch)
        started = k is not None and (prev is None or keys[prev] is None or kch or sch)
        if started and hs[t] != t:
            bad["hStartB_not_this_bar"] += 1
        if ended and w not in (2, 3, 4, 5):
            bad["cause"] += 1
        if started and not ended and w != 1:
            bad["cause"] += 1
        if thr != (ended and w == 2):
            bad["reached_vs_ohlc"] += 1
        if started and not abs(cand[1 if side[t] > 0 else -1][t] - ps[t]) <= P_TOL:      # na: not a candidate
            bad["start_not_a_candidate"] += 1
        weak = weak + 1 if k is not None and not started and best[t] - ps[t] >= HOLD_DELTA + P_TOL else 0
        if n_hold is not None and weak >= n_hold:
            bad["margin_kept_past_N_hold"] += 1
        if t >= W0:                                  # W0: the hold in progress is opened here, as R-149's scorer does
            if cur is not None and (ended or k is None):
                cur["end"], cur["why"], cur["hit"] = t, w, w == 2
                out.append(cur)
                cur = None
            if cur is None and k is not None:
                cur = _new_hold(k, int(side[t]), t, P[t])
        prev = t
    if cur is not None:
        cur["end"] = d.run.n
        out.append(cur)
    m = np.zeros(d.run.n, bool)
    m[eng] = True
    m &= shown & (np.arange(d.run.n) >= W0)
    return {"holds": out, "t": np.flatnonzero(m), "side": side, "P": P, "ps": ps, "best": best, "bad": bad}


def r19_side(lead: np.ndarray, up: np.ndarray, dn: np.ndarray, eng: np.ndarray) -> np.ndarray:
    """ARCH §20.2 R-19 on every engine bar: the shown side shows its T; another leading side takes over after 2
    consecutive engine bars, at once when nothing is shown or the shown side has no T; with no leading side the
    shown side is kept while its T exists."""
    out = np.zeros(len(lead), dtype=np.int64)
    s, cand, cnt = 0, 0, 0
    for t in np.flatnonzero(eng):
        ld = int(lead[t]) if np.isfinite(lead[t]) else 0
        has = (up[t] if s > 0 else dn[t]) if s != 0 else False
        if not has:
            s, cand, cnt = ld, 0, 0
        elif ld == 0 or ld == s:
            cand, cnt = 0, 0
        else:
            cnt = cnt + 1 if cand == ld else 1
            cand = ld
            if cnt >= R19_BARS:
                s, cand, cnt = ld, 0, 0
        if s != 0 and not (up[t] if s > 0 else dn[t]):
            s = 0
        out[t] = s
    return out


def holds_r19(d: DolRun) -> Dict[str, Any]:
    """The S16 rule: R-19's side hold, the target being T of the shown side (F-30b holds it within the side). An
    ended hold is 'reached' when price traded one tick through the near price as of the previous engine bar while it
    was shown (the scorer of ARCH R-149's bracketed values); R-19 has no cause codes, so the rest is 'not reached'."""
    e = d.engine()
    k = {s: [d.col(f"r67T{n}.{f}") for f in ("kind", "keyTk", "formT")] for s, n in ((1, "Up"), (-1, "Dn"))}
    px = {1: d.col("r67TUp.price"), -1: d.col("r67TDn.price")}
    pp = {1: d.col("t5 pUp"), -1: d.col("t5 pDn")}
    has = {s: np.isfinite(px[s]) & np.isfinite(k[s][0]) for s in (1, -1)}
    side = r19_side(d.col("t5 leadSide"), has[1], has[-1], e)
    keys = {s: _keys(k[s], has[s]) for s in (1, -1)}
    n = d.run.n
    P = np.where(side > 0, px[1], np.where(side < 0, px[-1], np.nan))
    ps = np.where(side > 0, pp[1], np.where(side < 0, pp[-1], np.nan))
    best = np.fmax(pp[1], pp[-1])
    hi, lo = d.run.ohlc["high"], d.run.ohlc["low"]
    out: List[Dict[str, Any]] = []
    cur, last = None, None                           # last: (bar, near price) of the previous engine bar
    for t in np.flatnonzero(e & (np.arange(n) >= W0)):
        t = int(t)
        s = int(side[t])
        key = keys[s][t] if s != 0 else None
        if cur is not None:
            a = max(last[0] + 1, t - WIN_BACK)
            if (np.nanmax(hi[a:t + 1]) > last[1]) if cur["side"] > 0 else (np.nanmin(lo[a:t + 1]) < last[1]):
                cur["hit"] = True
            if key != cur["key"] or s != cur["side"]:
                cur["end"], cur["why"] = t, 2 if cur["hit"] else 0
                out.append(cur)
                cur = None
        if cur is None and key is not None:
            cur = _new_hold(key, s, t, P[t])
        last = (t, P[t]) if key is not None else None
    if cur is not None:
        cur["end"] = n
        out.append(cur)
    m = e & (side != 0) & (np.arange(n) >= W0)
    no_p = sum(int(np.sum(e & has[s] & ~np.isfinite(pp[s]))) for s in (1, -1))
    return {"holds": out, "t": np.flatnonzero(m), "side": side.astype(float), "P": P, "ps": ps, "best": best,
            "bad": {}, "T_without_prior": no_p}


# =====================================================================================================================
# 3. Scores
# =====================================================================================================================
def reach(hi, lo, t, lev, side, H: int) -> Tuple[np.ndarray, np.ndarray]:
    """(traded through strictly within bars t+1..t+H as far as the data goes, the whole window lies in the data)."""
    n = len(hi)
    t = np.asarray(t, np.int64)
    lev, side = np.asarray(lev, float), np.asarray(side, float)
    hit = np.zeros(t.size, bool)
    for k in range(1, H + 1):
        ix = np.flatnonzero(~hit & (t + k < n))
        if not ix.size:
            break
        j = t[ix] + k
        hit[ix[np.where(side[ix] > 0, hi[j] > lev[ix], lo[j] < lev[ix])]] = True
    return hit, t + H <= n - 1


def week_boot_means(y: np.ndarray, w: np.ndarray, B: int, seed: int) -> Tuple[np.ndarray, int]:
    """vpdstats.WeekBoot's distribution of a mean (same resampled weeks for a seed), from per-week sums."""
    u, inv = np.unique(w, return_inverse=True)
    G = u.size
    if G < 2:
        return np.zeros(0), G
    s, c = np.bincount(inv, weights=y, minlength=G), np.bincount(inv, minlength=G).astype(float)
    rng = np.random.default_rng(seed)
    v = np.array([(lambda p: s[p].sum() / c[p].sum())(rng.integers(0, G, G)) for _ in range(B)])
    return v, G


def mean_row(y, w, B: int, seed: int, scale: float = 1.0) -> Dict[str, Any]:
    """n, the mean and its VP §5 item 4 interval (the larger of the week-block bootstrap SE and the HAC SE)."""
    y, w = np.asarray(y, float), np.asarray(w)
    ok = np.isfinite(y)
    y, w = y[ok] * scale, w[ok]
    if not y.size:
        return {"n": 0, "est": None, "ci": [None, None], "note": "no observations"}
    bd, G = week_boot_means(y, w, B, seed)
    r = VS.interval(float(y.mean()), float(np.std(bd, ddof=1)) if bd.size > 1 else math.nan, VS.se_hac_mean(y), bd, G)
    r["n"] = int(y.size)
    return r


def score(a: Dict[str, Any], d: DolRun, lo_bar: int, hi_bar: int, B: int, seed: int) -> Dict[str, Any]:
    """DEV-74's columns of one arm on the bars [lo_bar, hi_bar). A hold belongs to the part its start lies in."""
    H, n = d.H, d.run.n
    hi, lo = d.run.ohlc["high"], d.run.ohlc["low"]
    wk = d.run.weeks
    e = d.engine()
    eng = np.flatnonzero(e[lo_bar:hi_bar]) + lo_bar
    nth = np.cumsum(e)                                                 # engine-bar count, for the ping-pong window
    hs = a["holds"]
    # ping-pong needs the starts before lo_bar too, so it is computed over all holds
    recent: deque = deque()
    ping = {}
    for h in hs:
        c = nth[h["start"]]
        while recent and recent[0][0] < c - PING_BARS:
            recent.popleft()
        ping[h["start"]] = any(k == h["key"] for _, k in recent)
        recent.append((c, h["key"]))
    hs = [h for h in hs if lo_bar <= h["start"] < hi_bar]
    closed = [h for h in hs if h["why"] is not None]
    starts = np.zeros(n)
    starts[[h["start"] for h in hs]] = 1.0
    t = a["t"][(a["t"] >= lo_bar) & (a["t"] < hi_bar)]
    y, full = reach(hi, lo, t, a["P"][t], a["side"][t], H)
    t, y = t[full], y[full]                                            # a window cut by the end of the data is dropped
    lead = np.maximum(0.0, a["best"][t] - a["ps"][t])
    cs = np.array([h["start"] for h in closed], np.int64)
    x, whole = reach(hi, lo, cs, [h["p_start"] for h in closed], [h["side"] for h in closed], H)
    rch = np.array([h["why"] == 2 for h in closed], bool)
    aband = x & ~rch
    cw = wk[cs] if cs.size else np.zeros(0, np.int64)
    res: Dict[str, Any] = {
        "engine_bars": int(eng.size), "holds_started": len(hs), "holds_ended": len(closed),
        "bars_with_target": int(np.sum((a["t"] >= lo_bar) & (a["t"] < hi_bar))),
        "changes_per_100": mean_row(starts[eng], wk[eng], B, seed, 100.0),
        "per_bar_reach": mean_row(y.astype(float), wk[t], B, seed + 1),
        "candidate_share": mean_row((lead >= HOLD_DELTA - 1e-12).astype(float), wk[t], B, seed + 2),
        "prior_shortfall": mean_row(lead, wk[t], B, seed + 3),
        "reached_while_shown": mean_row(rch.astype(float), cw, B, seed + 4),
        "abandoned_then_reached": mean_row(aband.astype(float), cw, B, seed + 5),
        "ping_pong": mean_row([float(ping[h["start"]]) for h in hs], wk[[h["start"] for h in hs]] if hs else [], B,
                              seed + 6),
        "median_hold_bars": float(np.median([h["end"] - h["start"] for h in closed])) if closed else None,
        "ended_holds_with_cut_window": int(np.sum(~whole & ~rch & ~x))}
    if a["bad"]:                                                       # the R-142 arm: cause codes exist
        res["cause_shares"] = {CAUSE[c]: (float(np.mean([h["why"] == c for h in closed])) if closed else None)
                               for c in (2, 3, 4, 5)}
    else:
        res["cause_shares"] = {"reached": float(rch.mean()) if rch.size else None,
                               "not reached (R-19 has no cause codes)": float(1 - rch.mean()) if rch.size else None}
    res["_bar_t"], res["_bar_y"], res["_starts"], res["_eng"] = t, y.astype(float), starts, eng
    return res


def arch_values(H: int, mode: str) -> Dict[str, Any]:
    """ARCH R-149's synthetic values for this H and mode, read from the committed output of r142_dol_hold_sim.py
    (zero-drift 5m walks, NQ preset). The built rule was run in BALANCED only."""
    res: Dict[str, Any] = {"source": os.path.relpath(SIM_OUT, R.ROOT), "note": "synthetic zero-drift 5m walks, the null "
                           "for reach geometry; not a target and not a market statistic"}
    try:
        with open(SIM_OUT, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return {**res, "status": "source not found"}
    res["source_sha256"] = R.sha256_file(SIM_OUT)
    pat = {"changes_per_100": r"changes/100 engine bars ([\d.]+)", "per_bar_reach": r"per-bar reach within H ([\d.]+)",
           "candidate_share": r"; weak ([\d.]+)", "prior_shortfall": r"mean shortfall ([\d.]+)",
           "reached_while_shown": r"reached while shown ([\d.]+)", "abandoned_then_reached": r"abandoned ([\d.]+)",
           "ping_pong": r"ping-pong ([\d.]+)", "median_hold_bars": r"median length ([\d.]+)"}
    cur_h = None
    for ln in lines:
        m = re.search(r"H = \[(\d+)\]", ln) or re.match(r"H = (\d+) ", ln)
        if m:
            cur_h = int(m.group(1))
        if cur_h != int(H) or not ln.startswith("- "):
            continue
        arm = None
        if ln.startswith("- P0 built") and "changes/100" in ln:
            arm = "R-19"
        elif ln.startswith("- ADOPTED") and mode in ("BALANCED", "FAST") and mode in ln.split(":")[0]:
            arm = "R-142"
        if arm and arm not in res:
            res[arm] = {k: float(re.search(p, ln).group(1)) for k, p in pat.items()}
            if arm == "R-19" and mode != "BALANCED":
                res[arm]["mode"] = "BALANCED (no FAST run of the built rule exists)"
    if mode == "FAST" and "R-142" in res:
        res["R-142"]["mode"] = ("FAST's N_hold = 1 replayed on a BALANCED engine run; a FAST run also shortens the "
                                "within-side challenger (F-30b), so it changes targets more often than this value")
    if "R-142" not in res:
        res["status"] = f"no synthetic value at H = {H}, {mode} (tested: H 20, 60, 120)"
    return res


def _datasets_missing(runs: Sequence[DolRun], tf: Optional[str] = None) -> List[str]:
    have = {s[0] for d in runs if tf is None or d.tf == tf for s in d.segments()}
    return [x for x in IN_SAMPLE + ("D11",) if x not in have]


def _pending(d: DolRun, miss: List[str]) -> str:
    hold = [m for m in miss if m in HOLD_TITLES]
    if hold:
        return f"NOT RUN (SUT-R hold pending: {len(hold)} R-148 title(s) missing: {', '.join(hold)})"
    return f"NOT RUN (field missing: {', '.join(miss)})"


def _hold_gate(d: DolRun, a: Dict[str, Any]) -> Optional[str]:
    """Why the exported hold of a run cannot be scored, or None."""
    if any(a["bad"].values()):
        return ("NOT RUN (the exported hold fields contradict each other or the bars, so they are not R-142's: "
                + ", ".join(f"{k} {v}" for k, v in a["bad"].items() if v) + ")")
    if d.run.n > W0 and not a["t"].size:                               # e.g. SUT-R run under "m17_hold" = "r19"
        return "NOT RUN (SUT-R hold pending: the R-148 titles exist but no bar shows a target)"
    return None


def _strip(x: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in x.items() if not k.startswith("_")}


def rt21(runs: Sequence[DolRun], B: int = B_BOOT, seed: int = SEED) -> Dict[str, Any]:
    res: Dict[str, Any] = {
        "id": "RT-21", "title": "DOL-H: the shown target's hold, R-142 against R-19 (DEV-73, DEV-74)",
        "blocking": False, "runs": [], "scored_from_bar": W0,
        "definitions": __doc__.split("RT-21 columns")[1].split("RT-22:")[0].strip(),
        "decision": "report only: nothing changes in v1; any change of Δ_hold 0.20 or N_hold needs its own "
                    "pre-registered rule and a FRESH window (DEV-73)"}
    done = 0
    for d in runs:
        row: Dict[str, Any] = {**d.id(), "parts": []}
        res["runs"].append(row)
        miss = [] if "engine" in d.run.raw else ["engine"]
        miss += d.missing(HOLD_TITLES) + [m for m in d.missing(R19_TITLES) if m not in ("OHLC", "H")]
        if miss:
            row["status"] = _pending(d, miss)
            continue
        a142 = holds_r142(d)
        why = _hold_gate(d, a142)
        if why:
            row["status"] = why
            continue
        a19 = holds_r19(d)
        if a19["T_without_prior"]:
            row["status"] = f"NOT RUN (T+/T- without a prior on {a19['T_without_prior']} side-bars: R-19 arm)"
            continue
        parts = d.segments()
        if not parts:
            row["status"] = f"NOT RUN (fewer than {W0 + 1} bars)"
            continue
        row["status"] = "RUN"
        row["arch_r149_synthetic"] = arch_values(d.H, d.mode)
        for lab, cls, b0, b1 in parts:
            s142, s19 = score(a142, d, b0, b1, B, seed), score(a19, d, b0, b1, B, seed + 50)
            wk = d.run.weeks
            both, i1, i2 = np.intersect1d(s142["_bar_t"], s19["_bar_t"], return_indices=True)
            eng = s142["_eng"]
            diff = {"per_bar_reach (same bars)": mean_row(s142["_bar_y"][i1] - s19["_bar_y"][i2], wk[both], B,
                                                          seed + 90),
                    "changes_per_100": mean_row(s142["_starts"][eng] - s19["_starts"][eng], wk[eng], B, seed + 91,
                                                100.0)}
            row["parts"].append({"dataset": lab, "class": cls, "bars": [int(b0), int(b1)], "R-142": _strip(s142),
                                 "R-19": _strip(s19), "R-142 minus R-19": diff})
        done += 1
    _finish(res, runs, done, None)
    return res


# =====================================================================================================================
# 4. RT-22
# =====================================================================================================================
def rows_in_force(run: "VPDM.Run") -> Optional[Tuple[str, str, str]]:
    """The three bias rows of the run (ARCH §17.2, R-81), from its recorded inputs; None when they are not recorded."""
    inp = run.meta.get("inputs")
    if not isinstance(inp, dict) or run.tf_min is None or "style" not in inp:
        return None
    _sutr_titles()                                                     # puts SUT-R on the path
    import types
    import sutr_htf as M13
    return M13.resolve_rows(types.SimpleNamespace(**inp), str(int(round(run.tf_min))))[0]


def matched_diff(y, opp, b, w, B: int, seed: int) -> Dict[str, Any]:
    """Σ_b n1_b (r1_b − r0_b) / Σ_b n1_b over the distance bins that hold both groups: the opposed bars' reach rate
    minus the not-opposed bars' at the opposed bars' own distances. Interval: VP §5 item 4 (whole calendar weeks
    resampled, or the HAC SE of the estimate's influence values if larger)."""
    y, opp = np.asarray(y, float), np.asarray(opp, bool)
    b, w = np.asarray(b, np.int64), np.asarray(w)
    K = int(b.max(initial=0)) + 1
    u, g = np.unique(w, return_inverse=True)
    G = u.size

    def tab(mask, v=None):
        return np.bincount(g[mask] * K + b[mask], weights=None if v is None else v[mask],
                           minlength=G * K).reshape(G, K).astype(float)
    N1, N0, S1, S0 = tab(opp), tab(~opp), tab(opp, y), tab(~opp, y)

    def est(n1, n0, s1, s0):
        ok = (n1 > 0) & (n0 > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            q = np.where(ok, s1 - n1 * np.where(ok, s0 / np.where(ok, n0, 1), 0.0), 0.0)
        m = np.sum(np.where(ok, n1, 0.0), axis=-1)
        return np.where(m > 0, q.sum(axis=-1) / np.where(m > 0, m, 1), np.nan)
    n1, n0, s1, s0 = (x.sum(axis=0) for x in (N1, N0, S1, S0))
    ok = (n1 > 0) & (n0 > 0)
    m1 = float(n1[ok].sum())
    if m1 == 0:
        return {"est": None, "note": "no distance bin holds both groups", "n_opposed": int(n1.sum()),
                "n_not_opposed": int(n0.sum())}
    e = float(est(n1, n0, s1, s0))
    r0 = np.where(ok, s0 / np.where(n0 > 0, n0, 1), np.nan)
    psi = np.zeros(y.size)
    use1, use0 = opp & ok[b], ~opp & ok[b]
    psi[use1] = (y[use1] - r0[b[use1]] - e) * y.size / m1
    psi[use0] = -(n1[b[use0]] / n0[b[use0]]) * (y[use0] - r0[b[use0]]) * y.size / m1
    bd = np.zeros(0)
    if G >= 2:
        rng = np.random.default_rng(seed)
        C = np.stack([np.bincount(rng.integers(0, G, G), minlength=G) for _ in range(B)]).astype(float)
        bd = est(C @ N1, C @ N0, C @ S1, C @ S0)
        bd = bd[np.isfinite(bd)]
    r = VS.interval(e, float(np.std(bd, ddof=1)) if bd.size > 1 else math.nan, VS.se_hac_mean(psi), bd, G)
    r.update({"n": int(y.size), "n_opposed": int(n1.sum()), "n_not_opposed": int(n0.sum()), "n_opposed_matched": int(m1),
              "opposed_reach_matched": float(s1[ok].sum() / m1),
              "not_opposed_reach_matched": float((n1[ok] * r0[ok]).sum() / m1)})
    return r


def _bins(o: Dict[str, np.ndarray]) -> List[Dict[str, Any]]:
    out = []
    for k in np.unique(o["b"]):
        r: Dict[str, Any] = {"d_atr": [float(k * D_BIN), float((k + 1) * D_BIN)]}
        for lab, m in (("opposed", o["opp"]), ("not_opposed", ~o["opp"])):
            q = m & (o["b"] == k)
            r[lab] = {"n": int(q.sum()), "reach": float(o["y"][q].mean()) if q.any() else None,
                      "mean_d": float(o["d"][q].mean()) if q.any() else None}
        out.append(r)
    return out


def _report22(o: Dict[str, np.ndarray], B: int, seed: int) -> Dict[str, Any]:
    r: Dict[str, Any] = {"n": int(o["y"].size), "opposed_share": float(o["opp"].mean()) if o["y"].size else None,
                         "unmatched_reach": {
                             "opposed": float(o["y"][o["opp"]].mean()) if o["opp"].any() else None,
                             "not_opposed": float(o["y"][~o["opp"]].mean()) if (~o["opp"]).any() else None},
                         "difference_matched": matched_diff(o["y"], o["opp"], o["b"], o["w"], B, seed) if o["y"].size
                         else {"est": None, "note": "no observations"},
                         "bins": _bins(o)}
    m = r["difference_matched"]
    ci = m.get("ci") or [None, None]
    if m.get("est") is None or ci[0] is None:
        r["reading"] = "no difference can be computed"
    elif ci[1] < 0:
        r["reading"] = "opposed targets were reached less often at the same distance (CI below 0)"
    elif ci[0] > 0:
        r["reading"] = "opposed targets were reached more often at the same distance (CI above 0)"
    else:
        r["reading"] = f"no gap shown (CI contains 0; MDE {m['mde']:.4f})"
    if "label" in m:                                                   # DEV-22: such an interval supports no claim
        r["reading"] = f"no claim, {m['blocks']} week blocks: " + r["reading"] + "; " + str(m["label"])
    return r


def rt22(runs: Sequence[DolRun], B: int = B_BOOT, seed: int = SEED) -> Dict[str, Any]:
    res: Dict[str, Any] = {
        "id": "RT-22", "title": "DOL-HTF: reach of the shown target with >= 2 of the 3 bias rows opposed (DEV-74)",
        "blocking": False, "runs": [], "pooled": [], "scored_from_bar": W0, "bin_atr": D_BIN,
        "decision": "report only: nothing in v1 (ARCH R-145: no weight without a passed pre-registered test); a gap "
                    "would only route a pre-registered test on a FRESH window (DEV-74)"}
    pool: Dict[Tuple[str, int, str], List[Dict[str, np.ndarray]]] = {}
    seen: Dict[Tuple, str] = {}                                        # one run per window in the pools (vpd item 18)
    done = 0
    for d in runs:
        row: Dict[str, Any] = {**d.id(), "parts": []}
        res["runs"].append(row)
        if d.tf != "5m":
            row["status"] = "NOT APPLICABLE (the row is 5m only)"
            continue
        need = HOLD_TITLES + HTF_FIELDS
        miss = ([] if "engine" in d.run.raw else ["engine"]) + d.missing(need)
        if miss:
            row["status"] = _pending(d, miss)
            continue
        rows = rows_in_force(d.run)
        row["bias_rows"] = rows
        if rows != ("D", "240", "60"):
            row["status"] = ("NOT RUN (the run's bias rows are not recorded: meta.inputs.style)" if rows is None else
                             f"NOT APPLICABLE (bias rows {'/'.join(rows)}, the row needs D/4H/1H)")
            continue
        why = _hold_gate(d, holds_r142(d))                             # the shown target is R-142's here as well
        if why:
            row["status"] = why
            continue
        n = d.run.n
        side, P, dd = d.col(SIDE), d.col("t5 T price"), d.col("t5 T dAtr")
        q = np.stack([d.col(x) for x in ("qH", "qS", "qE")]) > 0
        s = np.stack([d.col(x) for x in ("sH", "sS", "sE")])
        no_s = int(np.sum((q & ~np.isfinite(s))[:, d.engine()]))
        if no_s:                                                       # never read a missing state as "not opposed"
            row["status"] = f"NOT RUN (a valid bias row has no state on {no_s} row-bars)"
            continue
        s = np.where(q, s, 0.0)
        shown = d.engine() & (np.nan_to_num(side) != 0) & np.isfinite(P) & np.isfinite(dd) & (dd >= 0)
        nopp = np.sum(s * np.nan_to_num(side) < 0, axis=0)
        valid = q.sum(axis=0)
        parts = d.segments()
        win = (d.run.symbol, d.H, d.mode, n, int(d.run.time[0]))
        if (d.run.meta.get("inputs") or {}).get("levelLearner") == "Off" or VPDM._prior_arm(d.run) == "none":
            row["pooling"] = "not pooled: ablation arm (levelLearner Off or prior none)"
        elif win in seen:
            row["pooling"] = f"not pooled: the same window as {seen[win]}"
        else:
            row["pooling"], seen[win] = "pooled", d.run.name
        for lab, cls, b0, b1 in parts:
            at = np.arange(n)
            m = shown & (at >= b0) & (at < b1)
            few = m & (valid < 2)                                      # opposition is impossible by construction there
            t = np.flatnonzero(m & (valid >= 2))
            y, full = reach(d.run.ohlc["high"], d.run.ohlc["low"], t, P[t], side[t], d.H)
            t, y = t[full], y[full]
            o = {"y": y.astype(float), "opp": nopp[t] >= 2, "d": dd[t], "b": np.floor(dd[t] / D_BIN).astype(np.int64),
                 "w": d.run.weeks[t]}
            row["parts"].append({"dataset": lab, "class": cls, "bars": [int(b0), int(b1)],
                                 "dropped_fewer_than_2_valid_rows": int(few.sum()), **_report22(o, B, seed)})
            grp = "D11, FRESH (DEV-70)" if lab == "D11" else ("D1-D4, " + DESIGN_NOTE if lab in IN_SAMPLE else None)
            if grp and t.size and row["pooling"] == "pooled":
                pool.setdefault((grp, d.H, d.mode), []).append(o)
        obs = sum(p["n"] for p in row["parts"])
        row["status"] = (f"NOT RUN (fewer than {W0 + 1} bars)" if not parts else "RUN" if obs else
                         "NOT RUN (no bar with a shown target, 2 valid bias rows and a whole window)")
        done += bool(obs)
    for (grp, H, mode), os_ in sorted(pool.items()):
        o = {k: np.concatenate([x[k] for x in os_]) for k in os_[0]}
        res["pooled"].append({"group": grp, "H": H, "mode": mode, "runs": len(os_), **_report22(o, B, seed + 1)})
    _finish(res, runs, done, "5m")
    return res


def _finish(res: Dict[str, Any], runs: Sequence[DolRun], done: int, tf: Optional[str]) -> None:
    res["status"] = "RUN" if done else "NOT RUN"
    if not done:
        res["reason"] = "no SUT-R dump given (--dumps)" if not runs else "; ".join(
            f"{r['run']}: {r['status']}" for r in res["runs"])[:900]
    elif done < len(runs):
        res["reason"] = f"{done} of {len(runs)} runs scored; the others carry their reason"
    ok = [d for d, r in zip(runs, res["runs"]) if r.get("status") == "RUN"]
    res["plan_datasets_without_a_scored_run"] = _datasets_missing(ok, tf)


def _cell(x: Any) -> str:
    if x is None:
        return "—"
    if not isinstance(x, dict):
        return f"{x:.3f}" if isinstance(x, float) else str(x)
    if x.get("est") is None:
        return "—"
    lo, hi = x.get("ci") or (None, None)
    ci = f" [{lo:.3f}, {hi:.3f}]" if lo is not None and hi is not None else ""
    return f"{x['est']:.3f}{ci}, n {x.get('n', '')}"


COLUMNS = (("changes_per_100", "changes per 100 engine bars"), ("per_bar_reach", "per-bar reach within H"),
           ("candidate_share", "candidate pPrior >= shown + 0.20"), ("prior_shortfall", "mean prior shortfall"),
           ("reached_while_shown", "reached while shown"), ("abandoned_then_reached", "abandoned then reached"),
           ("ping_pong", "ping-pong"), ("median_hold_bars", "median hold [bars]"))


def markdown(rows: Dict[str, Any]) -> List[str]:
    """The two tables of the report's .md twin."""
    L: List[str] = []
    a = rows.get("RT-21") or {}
    if a.get("runs"):
        L += ["", "## RT-21: the shown target's hold (report only)", ""]
        for r in a["runs"]:
            if r["status"] != "RUN":
                L.append(f"- {r['run']} {r['tf']} H {r['H']} {r['mode']}: {r['status']}")
                continue
            ref = r["arch_r149_synthetic"]
            for p in r["parts"]:
                L += ["", f"**{r['run']}, {p['dataset']}, {r['tf']}, H {r['H']}, {r['mode']}** ({p['class']})", "",
                      "| column | R-142 | R-19 | ARCH R-149 synthetic: R-142 | R-19 |", "|---|---|---|---|---|"]
                for k, lab in COLUMNS:
                    L.append(f"| {lab} | {_cell(p['R-142'][k])} | {_cell(p['R-19'][k])} | "
                             f"{_cell(ref.get('R-142', {}).get(k))} | {_cell(ref.get('R-19', {}).get(k))} |")
                L.append("")
                L.append("Causes, R-142: " + ", ".join(f"{k} {_cell(v)}" for k, v in
                                                       p["R-142"]["cause_shares"].items()) + ". R-142 minus R-19: "
                         + "; ".join(f"{k} {_cell(v)}" for k, v in p["R-142 minus R-19"].items()) + ".")
    b = rows.get("RT-22") or {}
    if b.get("runs"):
        L += ["", "## RT-22: reach of the shown target with >= 2 of the 3 bias rows opposed (report only)", "",
              "| run or pool | part | H | mode | n | opposed share | matched difference in reach | reading |",
              "|---|---|---|---|---|---|---|---|"]
        for r in b["runs"]:
            if r["status"] != "RUN":
                L.append(f"| {r['run']} | — | {r['H']} | {r['mode']} | — | — | — | {r['status']} |")
            for p in r["parts"]:
                L.append(f"| {r['run']} | {p['dataset']}, {p['class']} | {r['H']} | {r['mode']} | {p['n']} | "
                         f"{_cell(p['opposed_share'])} | {_cell(p['difference_matched'])} | {p['reading']} |")
        for p in b["pooled"]:
            L.append(f"| pooled ({p['runs']} runs) | {p['group']} | {p['H']} | {p['mode']} | {p['n']} | "
                     f"{_cell(p['opposed_share'])} | {_cell(p['difference_matched'])} | {p['reading']} |")
    return L


# =====================================================================================================================
# 5. A toy run for --dry-run and the tests (no SUT-R, no data)
# =====================================================================================================================
def toy_run(n: int = 4000, seed: int = 1, H: int = 60, mode: str = "BALANCED", tf_min: int = 5,
            start: str = "2026-06-01", drift_against: float = 0.0, n_hold: Optional[int] = None) -> "VPDM.Run":
    """A tick-grid random walk with a pool of price levels, R-142's four steps on the nearest level of each side, and
    persistent random bias rows, exported under the shared titles. A traded level changes sides under a new key. ATR is
    fixed at 1 point. `drift_against` moves price away from the shown target on bars whose rows oppose it (RT-22's
    planted effect). Test equipment only: it is not SUT-R and proves nothing about the engine."""
    rng = np.random.default_rng(seed)
    N = n_hold or (1 if mode == "FAST" else 2)
    tick = 0.25
    t0, ms = R.parse_time_ms(start), tf_min * 60_000
    lev = {float(p): (0, 0) for p in np.arange(50, 150, 1.25) if rng.random() < 0.6}
    rec: Dict[str, List[Any]] = {k: [] for k in HOLD_TITLES + HTF_FIELDS + ("engine", "t5 leadSide", "t5 pUp", "t5 pDn",
                                                                            "r67TUp", "r67TDn", "t5 mintick")}
    o_, h_, l_, c_ = [], [], [], []
    c = 100.0
    rows = [1, 1, 1]
    cur: Optional[Tuple[int, float]] = None                            # (side, price)
    hch, why, hstart, p1 = 0, 0, None, None
    pr = lambda x: float(R.p0(min(max(x, 0.25), 6.0), H))              # noqa: E731
    lev = {p: (1 if p > c else -1, 0) for p in lev if abs(p - c) > 0.3}
    for t in range(n):
        rows = [int(rng.integers(-1, 2)) if rng.random() < 0.01 else r for r in rows]
        push = 0.0
        if cur is not None and sum(r * cur[0] < 0 for r in rows) >= 2:
            push = -cur[0] * drift_against
        nc = round((c + rng.normal(push, 0.6)) / tick) * tick
        if abs(nc - 100) > 45:                                         # keep the walk inside the level grid
            nc = c
        hi = max(c, nc) + tick * int(rng.integers(0, 3))
        lo = min(c, nc) - tick * int(rng.integers(0, 3))
        o_.append(c), h_.append(hi), l_.append(lo), c_.append(nc)
        c = nc
        for p, (s, _) in list(lev.items()):                            # a traded level flips under a new key
            if (hi > p) if s > 0 else (lo < p):
                lev[p] = (1 if p > c else -1, t0 + t * ms)
        cand = {}
        for s in (1, -1):
            x = [(abs(p - c), p) for p, (sd, _) in lev.items() if sd == s and 0.25 <= abs(p - c) <= 6.0
                 and (p - c) * s > 0]
            cand[s] = (s, min(x)[1]) if x else None
        w = 0
        hold = cur
        if cur is not None:
            if (hi > p1) if cur[0] > 0 else (lo < p1):
                w, hold = 2, None
            elif not 0 <= abs(cur[1] - c) <= 6.6:
                w, hold = 4, None
        if hold is not None:
            rv = [x for x in cand.values() if x is not None and x != hold]
            r = max(rv, key=lambda x: (pr(abs(x[1] - c)), x[0])) if rv else None
            hch = hch + 1 if r is not None and pr(abs(r[1] - c)) >= pr(abs(hold[1] - c)) + HOLD_DELTA else 0
            if hch >= N:
                w, hold = 5, r
        pu, pd = (pr(abs(cand[s][1] - c)) if cand[s] else np.nan for s in (1, -1))
        lead = 0 if not (cand[1] or cand[-1]) else (1 if not cand[-1] else -1 if not cand[1] else
                                                    1 if pu > pd + 1e-6 else -1 if pd > pu + 1e-6 else 0)
        if hold is None:
            hold = cand[lead] if lead else cand[1]
            w = w or (1 if hold is not None else 0)
        if w:
            why, hch, hstart = w, 0, t
        cur = hold
        p1 = cur[1] if cur else None
        key = (0 if cur[0] > 0 else 1, int(round(cur[1] / tick)), lev[cur[1]][1]) if cur else (None,) * 3
        vals = {SIDE: cur[0] if cur else 0, "t5 T kind": key[0], "t5 T keyTk": key[1], "t5 T formT": key[2],
                "t5 T price": p1, "t5 T pPrior": pr(abs(p1 - c)) if cur else None,
                "t5 T dAtr": abs(p1 - c) if cur else None, "t5 dolWhy": why, "t5 hStartB": hstart if cur else None,
                "t5 dolP1": p1, "t5 cP pPrior": pu, "t5 cM pPrior": pd, "engine": 1, "t5 leadSide": lead,
                "t5 pUp": pu, "t5 pDn": pd, "t5 mintick": tick, "qH": 1, "qS": 1, "qE": 1, "sH": rows[0],
                "sS": rows[1], "sE": rows[2]}
        for s, f in ((1, "r67TUp"), (-1, "r67TDn")):
            x = cand[s]
            vals[f] = [0 if s > 0 else 1, int(round(x[1] / tick)), lev[x[1]][1], None, 4, x[1], 0] if x else None
        for k, v in vals.items():
            rec[k].append(v)
    ohlc = {"time": (t0 + np.arange(n, dtype=np.int64) * ms).tolist(), "open": o_, "high": h_, "low": l_, "close": c_}
    meta = {"symbol": "TOY", "tf": str(tf_min), "H": H, "mode": mode, "n": n,
            "inputs": {"style": "Day Trading", "horizon": "Auto", "autoFit": True}}
    return VPDM.run_from_dict({"records": rec, "meta": meta, "ohlc": ohlc}, "<toy>")
