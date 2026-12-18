"""RT-5 · P3/P4 (C-06) with DEV-68's three arms: OE50 as built (m = 50), the gated online Platt challenger as
registered (atlas 13 §3.13), and OE50 with m = 50*deff (deff read causally from the same window). All three are
scored on the same O5 probes.

O5 probes (ARCH §10.2, simplified to the rt pool model): issue bars are those with tau mod S_p = 0
(tau = floor(time/tf_ms), S_p = max(1, round(H/12))) and bar >= 513; per side and bucket (edges 0.25, 0.75, 1.25,
1.75, 2.5, 3.5, 5, 6 ATR) the nearest live pool in that bucket; p_prior = p0(d, H) (the NONE cell); y = traded
through within bars t+1..t+H; resolution at t+H (cohort-delayed). A learner's prediction at issue uses only probes
resolved on or before the issue bar.
"""
from __future__ import annotations

import collections
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

import rtcore as R

NaN = float("nan")
EDGES = (0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 6.0)
NB = 7
WARM_BAR = 513


def bucket(d: float) -> int:
    """1..7 for d in [0.25, 6]; 0 outside."""
    if not (EDGES[0] <= d <= EDGES[-1]):
        return 0
    for b in range(NB):
        if d < EDGES[b + 1] or b == NB - 1:
            return b + 1
    return 0


def stride(H: int) -> int:
    return max(1, int(math.floor(H / 12 + 0.5)))


def w_cal_auto(H: int) -> int:
    return max(10_000, 1_300 * stride(H))


def w_blk(H: int, tf_min: int, W_cal: int) -> int:
    B_d = max(1, int(math.floor(1440 / tf_min + 0.5)))
    wb = max(2 * H, min(max(4 * H, B_d), W_cal / 25))
    return int(max(wb, math.ceil(W_cal / 250)))


# =====================================================================================================================
# Probes
# =====================================================================================================================
def make_probes(s: R.Series, H: int, cfg: Optional[R.PoolConfig] = None) -> pd.DataFrame:
    cfg = cfg or R.PoolConfig()
    A = R.atr(s, 14)
    tf_ms = s.tfm * 60_000
    Sp = stride(H)
    fm = R.fwd_ext(s.h, H, "max")
    fn = R.fwd_ext(s.l, H, "min")
    rows = []

    def on_bar(t: int, live: List[R.Pool], zones) -> None:
        if t < WARM_BAR or (s.time[t] // tf_ms) % Sp or not live:
            return
        at = A[t]
        if not (np.isfinite(at) and at > 0) or not np.isfinite(fm[t]):
            return
        ct = s.c[t]
        best: Dict[Tuple[int, int], Tuple[float, int, R.Pool]] = {}
        for pz in live:
            d = ((pz.price - ct) if pz.side == 1 else (ct - pz.price)) / at
            b = bucket(d)
            if not b:
                continue
            k = (pz.side, b)
            if k not in best or (d, pz.key) < best[k][:2]:
                best[k] = (d, pz.key, pz)
        for (side, b), (d, key, pz) in sorted(best.items()):
            y = float(fm[t] > pz.price) if side == 1 else float(fn[t] < pz.price)
            rows.append((t, s.time[t], side, b, key, d, float(R.p0(d, H)), y))

    R.walk_pools(s, A, cfg, on_bar)
    df = pd.DataFrame(rows, columns=["t", "time", "side", "b", "key", "d", "p_prior", "y"])
    if len(df):
        df["day"] = R.day_id(df["time"].to_numpy())
        df["week"] = R.week_id(df["time"].to_numpy())
        df["fresh"] = df["time"].to_numpy() >= (s.fresh_from if s.fresh_from is not None else np.iinfo(np.int64).max)
    return df


# =====================================================================================================================
# Learners
# =====================================================================================================================
def pav_decreasing(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Weighted pool-adjacent-violators fit that is non-increasing in the index (ARCH §10.3: weights 50 + n_b)."""
    blocks = []                         # [value, weight, count]
    for xi, wi in zip(x, w):
        blocks.append([float(xi), float(wi), 1])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            v2, w2, c2 = blocks.pop()
            v1, w1, c1 = blocks.pop()
            ww = w1 + w2
            blocks.append([(v1 * w1 + v2 * w2) / ww if ww > 0 else (v1 + v2) / 2, ww, c1 + c2])
    out = []
    for v, _, c in blocks:
        out.extend([v] * c)
    return np.asarray(out)


@dataclass
class OEWindow:
    """OE50 over the probes resolved in the last W_cal bars (the bounded window is the forgetting, MATH F-49), with
    running sums so an issue bar costs O(7 + blocks)."""
    W_cal: int
    blk: int = 1
    m: float = 50.0
    pav: bool = True
    q: collections.deque = field(default_factory=collections.deque)   # (res_bar, b, y, p_prior, p_hat, issue_bar)
    n: np.ndarray = field(default_factory=lambda: np.zeros(NB))
    K: np.ndarray = field(default_factory=lambda: np.zeros(NB))
    E: np.ndarray = field(default_factory=lambda: np.zeros(NB))
    Sg: Dict[int, float] = field(default_factory=lambda: collections.defaultdict(float))
    Ng: Dict[int, int] = field(default_factory=lambda: collections.defaultdict(int))
    sv: float = 0.0

    def _acc(self, item, sgn: int) -> None:
        _, b, y, pp, ph, ib = item
        self.n[b - 1] += sgn
        self.K[b - 1] += sgn * y
        self.E[b - 1] += sgn * pp
        g = ib // self.blk
        self.Sg[g] += sgn * (y - ph)
        self.Ng[g] += sgn
        if self.Ng[g] == 0:
            del self.Ng[g]
            del self.Sg[g]
        self.sv += sgn * ph * (1 - ph)

    def add(self, res_bar: int, b: int, y: float, pp: float, ph: float, ib: int) -> None:
        item = (res_bar, b, y, pp, ph, ib)
        self.q.append(item)
        self._acc(item, 1)

    def trim(self, t: int) -> None:
        while self.q and t - self.q[0][0] > self.W_cal:
            self._acc(self.q.popleft(), -1)

    def shifts(self, m: Optional[float] = None) -> np.ndarray:
        m = self.m if m is None else m
        sh = (self.K - self.E) / (m + self.n)
        return pav_decreasing(sh, 50 + self.n) if self.pav else sh

    def deff(self) -> float:
        """max(1, V / sum p_hat(1 - p_hat)), V = sum over issue blocks of (S_g - N_g * S/N)^2 (F-49's between-block
        variance), S = sum(y - p_hat)."""
        N = sum(self.Ng.values())
        if N == 0 or self.sv <= 0:
            return 1.0
        S = sum(self.Sg.values())
        V = sum((self.Sg[g] - self.Ng[g] * S / N) ** 2 for g in self.Ng)
        return max(1.0, V / self.sv)


@dataclass
class GatedPlatt:
    """Online Platt scaling by Online Newton Step behind a prequential gate (atlas 13 §3.13; Gupta & Ramdas 2023):
    x = (1, logit p), theta from (0, 1), A0 = rho*I (rho 100), step 1/gamma (gamma 0.1); box a in [-1, 1],
    b in [0.5, 1.5]. Gate: use p' only after >= 200 updates while C_OPS < C_raw - 1 nat (cumulative prequential log
    loss of the predictions made at issue)."""
    rho: float = 100.0
    gamma: float = 0.1
    min_updates: int = 200
    margin: float = 1.0
    a: float = 0.0
    b: float = 1.0
    A: np.ndarray = field(default_factory=lambda: np.eye(2) * 100.0)
    updates: int = 0
    c_ops: float = 0.0
    c_raw: float = 0.0

    def map(self, p: float) -> float:
        return float(R.sigmoid(self.a + self.b * float(R.logit(p))))

    def gate_open(self) -> bool:
        return self.updates >= self.min_updates and self.c_ops < self.c_raw - self.margin

    def predict(self, p: float) -> Tuple[float, float]:
        """(shown p, the OPS prediction stored for the gate's loss)."""
        q = self.map(p)
        return (q if self.gate_open() else p), q

    def update(self, p_raw: float, q_ops: float, y: float) -> None:
        eps = 1e-15
        self.c_ops += -(y * math.log(max(q_ops, eps)) + (1 - y) * math.log(max(1 - q_ops, eps)))
        self.c_raw += -(y * math.log(max(p_raw, eps)) + (1 - y) * math.log(max(1 - p_raw, eps)))
        z = float(R.logit(p_raw))
        x = np.array([1.0, z])
        r = self.map(p_raw) - y
        g = r * x
        self.A = self.A + np.outer(g, g)
        a11, a12, a22 = self.A[0, 0], self.A[0, 1], self.A[1, 1]
        det = a11 * a22 - a12 * a12
        inv = np.array([[a22, -a12], [-a12, a11]]) / det
        th = np.array([self.a, self.b]) - (1.0 / self.gamma) * inv @ g
        self.a = float(np.clip(th[0], -1.0, 1.0))
        self.b = float(np.clip(th[1], 0.5, 1.5))
        self.updates += 1


def run_arms(pr: pd.DataFrame, H: int, tf_min: int, W_cal: Optional[int] = None) -> pd.DataFrame:
    """Prequential pass in issue order. At bar t: probes resolving at t (issue bar + H == t) update every learner,
    then probes issued at t get each arm's prediction. Adds columns p_a (OE50 m = 50), p_b (gated Platt), p_c (OE50
    m = 50*deff), deff, gate."""
    W_cal = W_cal or w_cal_auto(H)
    blk = w_blk(H, tf_min, W_cal)
    pr = pr.sort_values(["t", "side", "b"]).reset_index(drop=True)
    oe_a = OEWindow(W_cal, blk)
    pl = GatedPlatt()
    pend: collections.deque = collections.deque()    # (res_bar, row index)
    pa = np.full(len(pr), NaN)
    pb = np.full(len(pr), NaN)
    pc = np.full(len(pr), NaN)
    qb = np.full(len(pr), NaN)
    dv = np.full(len(pr), NaN)
    gt = np.zeros(len(pr), dtype=bool)
    T = pr["t"].to_numpy()
    B = pr["b"].to_numpy()
    P = pr["p_prior"].to_numpy()
    Y = pr["y"].to_numpy()
    i = 0
    n = len(pr)
    while i < n:
        t = T[i]
        while pend and pend[0][0] <= t:
            rb, j = pend.popleft()
            oe_a.add(rb, int(B[j]), Y[j], P[j], pa[j], int(T[j]))
            pl.update(P[j], qb[j], Y[j])
        oe_a.trim(t)
        sh_a = oe_a.shifts()
        de = oe_a.deff()
        sh_c = oe_a.shifts(50.0 * de)
        k = i
        while k < n and T[k] == t:
            b = int(B[k])
            pa[k] = min(0.99, max(0.01, P[k] + sh_a[b - 1]))
            pc[k] = min(0.99, max(0.01, P[k] + sh_c[b - 1]))
            shown, q = pl.predict(P[k])
            pb[k], qb[k] = shown, q
            gt[k] = pl.gate_open()
            dv[k] = de
            pend.append((t + H, k))
            k += 1
        i = k
    out = pr.copy()
    out["p_a"], out["p_b"], out["p_c"], out["deff"], out["gate"] = pa, pb, pc, dv, gt
    return out


# =====================================================================================================================
# Scoring and the RT-5 report
# =====================================================================================================================
def _ll_gain(sc: pd.DataFrame, col: str, ref: str = "p_prior") -> dict:
    if not len(sc):
        return {"n": 0}
    l0 = R.ll_terms(sc[ref].to_numpy(), sc["y"].to_numpy())
    l1 = R.ll_terms(sc[col].to_numpy(), sc["y"].to_numpy())
    dl = l0 - l1
    se, lo, hi = R.group_bootstrap(sc["day"].to_numpy(), lambda idx: 100 * float(dl[idx].sum() / l0[idx].sum()),
                                   n_boot=500)
    return {"n": int(len(sc)), "gain_pct": 100 * float(dl.sum() / l0.sum()), "se": se, "ci": [lo, hi]}


def level_error_bound(sc: pd.DataFrame) -> float:
    """DEV-61 V-11: 1/2 * c^2 / E[p(1 - p)], c = the stream's CITL of p_prior (probability units)."""
    p = sc["p_prior"].to_numpy()
    c = float(np.mean(sc["y"].to_numpy() - p))
    return 0.5 * c * c / float(np.mean(p * (1 - p)))


def prior_right_buckets(sc: pd.DataFrame) -> Dict[int, bool]:
    """Per bucket: True when the 95% week-block CI of CITL(p_prior) contains 0 (the prior is right there)."""
    out = {}
    for b, g in sc.groupby("b"):
        r = (g["y"] - g["p_prior"]).to_numpy()
        _, lo, hi = R.group_bootstrap(g["week"].to_numpy(), lambda idx: float(r[idx].mean()), n_boot=300)
        out[int(b)] = bool(lo <= 0 <= hi) if lo == lo else True
    return out


def score(sc: pd.DataFrame) -> dict:
    res = {"level_error_bound": level_error_bound(sc) if len(sc) else NaN}
    pr = prior_right_buckets(sc) if len(sc) else {}
    res["prior_right_buckets"] = sorted(b for b, v in pr.items() if v)
    right = sc[sc["b"].map(pr).fillna(True).astype(bool)] if len(sc) else sc
    wrong = sc[~sc["b"].map(pr).fillna(True).astype(bool)] if len(sc) else sc
    for arm in ("p_a", "p_b", "p_c"):
        res[arm] = {"all": _ll_gain(sc, arm), "prior_right": _ll_gain(right, arm), "prior_wrong": _ll_gain(wrong, arm)}
    for arm in ("p_b", "p_c"):
        res[arm]["vs_OE50"] = _ll_gain(sc, arm, ref="p_a")
    res["gate_open_share"] = float(sc["gate"].mean()) if len(sc) else NaN
    res["deff_median"] = float(np.nanmedian(sc["deff"])) if len(sc) else NaN
    return res


DEV_FRAC = 0.70          # VP §2.2 (frozen): DEV = the first 70% of each dataset by time, TEST = the last 30%
EMBARGO_EXTRA = 513      # VP §2.2 / §5 item 3: an embargo of H + 513 bars between DEV and TEST


def dev_test_fresh(sc: pd.DataFrame, s: R.Series, H: int) -> Tuple[Dict[str, pd.DataFrame], dict]:
    """VP §2.2's DEV/TEST split of the non-fresh bars plus the FRESH window.
    The dataset is the series' bars before its fresh window (all bars when it has none). cut = floor(0.70 * n_old)
    in bar order (bars are in time order): DEV = probes issued at t < cut; TEST = probes issued at
    t >= cut + H + 513 (the embargo); old probes whose outcome window t+1..t+H reaches the fresh window are dropped
    (it stays untouched by DEV/TEST); FRESH = probes issued inside the fresh window."""
    fm = s.fresh_mask()
    n_old = int(np.argmax(fm)) if fm.any() else s.n
    cut = int(math.floor(DEV_FRAC * n_old))
    t0 = cut + H + EMBARGO_EXTRA
    t = sc["t"].to_numpy()
    fresh = sc["fresh"].to_numpy(dtype=bool)
    old_ok = (~fresh) & (t + H < n_old)
    parts = {"DEV": sc[old_ok & (t < cut)], "TEST": sc[old_ok & (t >= t0)], "FRESH": sc[fresh]}
    info = {"rule": "VP §2.2: DEV = first 70% of the non-fresh bars, TEST = last 30% after an embargo of H + 513 bars",
            "bars_non_fresh": n_old, "dev_end_bar": cut, "test_start_bar": t0,
            "n": {k: int(len(v)) for k, v in parts.items()}}
    return parts, info


def rt5(series: List[R.Series], Hs: Sequence[int] = (30, 60), W_cal: Optional[int] = None) -> dict:
    out = {"id": "RT-5", "title": "P3/P4 gated online Platt challenger vs OE50 (C-06); DEV-68 three arms",
           "rows": [], "notes": [__doc__.strip().split("\n\n")[1].replace("\n", " ")]}
    wins = {"p_b": [], "p_c": []}
    for s in series:
        for H in Hs:
            pr = make_probes(s, H)
            row = {"series": s.label, "tf": R.tf_label(s.tf), "H": H, "probes": int(len(pr))}
            if len(pr) < 400:
                row["status"] = "NOT COMPUTABLE (fewer than 400 probes)"
                out["rows"].append(row)
                continue
            sc = run_arms(pr, H, s.tfm, W_cal)
            parts, row["split"] = dev_test_fresh(sc, s, H)
            row["parts"] = {k: score(v) if len(v) else {"n": 0} for k, v in parts.items()}
            row["status"] = "ok"
            for arm in wins:
                w = []
                for k in ("DEV", "TEST", "FRESH"):
                    g = row["parts"][k].get(arm, {}).get("vs_OE50", {}) if row["parts"][k].get("n", 1) else {}
                    w.append(bool(g.get("ci", [NaN])[0] > 0) if g.get("n") else None)
                row.setdefault("wins", {})[arm] = dict(zip(("DEV", "TEST", "FRESH"), w))
                wins[arm].append(w)
            out["rows"].append(row)
    verdict = {}
    for arm, name in (("p_b", "gated Platt"), ("p_c", "OE50 m = 50*deff")):
        ws = wins[arm]
        if not ws:
            verdict[name] = "NOT COMPUTABLE"
        elif any(w[2] is None for w in ws):
            verdict[name] = "cannot replace OE50: no fresh-data probes on at least one stream (OE50 stays)"
        elif any(w[0] is None or w[1] is None for w in ws):
            verdict[name] = "cannot replace OE50: no DEV or no TEST probes on at least one stream (OE50 stays)"
        else:
            verdict[name] = "wins on DEV, TEST and FRESH on every stream" if all(all(w) for w in ws) \
                else "does not win everywhere (OE50 stays)"
    out["decision"] = {"rule": "an arm replaces OE50 only if it wins on DEV and TEST and on fresh data (VP §3.6, DEV-68)."
                               " Win (rt reading): log-loss gain over arm (a) with the 95% day-block CI above 0. DEV/TEST as VP §2.2 "
                               "defines them (first 70% / last 30% of the non-fresh bars, embargo H + 513 bars).",
                       "verdict": verdict}
    out["status"] = "RUN" if series else "NOT RUN"
    out["reason"] = "" if series else "no series given (VP: D1-D4)"
    return out
