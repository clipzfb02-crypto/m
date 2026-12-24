"""RT-1 · VOL-X11 (C-01; DEV-11): E4 Hys-B against the deseasonalised z-hysteresis axis.

Rules compared (both computed causally, bar by bar):
  * Hys-B (E4 §6.1, MATH F-18): on charts <= 1h the 500-bar percentile of RMA14 of the time-of-day-deseasonalised
    TR (TR / mean TR of the same 30-minute slot over the last 20 sessions, slot clock in America/Chicago for CME roots
    and UTC otherwise, >= 5 sessions before use); on charts > 1h the 500-bar percentile of ATR14. Enter COMPRESSED
    <= 15, leave > 35; enter EXPANDED >= 85, leave < 65; dwell 10.
  * z-axis (atlas 09 #4 as documented, DEV-11): v = ln(L_f/L_s), L_f = EWMA span 20 and L_s = EWMA span
    max(5 days of bars, 100) of x/s^2, x = Garman-Klass + gap variance proxy, s^2 = the slot's mean x over the last
    20 sessions over the mean of all slot means; z = (v - mu_{t-1})/sigma_{t-1} with an EWMA mean and variance,
    alpha = 2/2001; enter +-0.43, leave +-0.30, dwell 3. On charts > 1h, v = ln(A5/A100). The no-dwell variant is a
    sensitivity (DEV-11).
Metrics (atlas 09 VOL-X11 + VP §3.6 "persistence and reach-level information"): state shares (DEV-11), flips per 1,000
bars, kappa at lag H minus the random-walk kappa, incremental R^2 of the state over the time-of-day mean for
y = ln(R_{t,H}/A100_t) with a day-block CI, and the out-of-sample log-loss gain of the state in a distance-only pool
reach model. H in {12, 20, 60}.
"""
from __future__ import annotations

import collections
import math
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

import rtcore as R
import rt_liq as L

NaN = float("nan")
HYS_B = dict(enter_lo=15.0, leave_lo=35.0, enter_hi=85.0, leave_hi=65.0, dwell=10)
Z_RULE = dict(enter_lo=-0.43, leave_lo=-0.30, enter_hi=0.43, leave_hi=0.30, dwell=3)
Z_RULE_NODWELL = dict(Z_RULE, dwell=0)
C, N, E = 0, 1, 2


def hys_step(st: int, dw: int, v: float, p: Dict[str, float]) -> Tuple[int, int]:
    """MATH F-18 for one bar (a copy of SUT-R `sutr_volatility.hys_step`, cross-checked in the tests):
    st -1 undefined / 0 C / 1 N / 2 E; v NaN holds."""
    if v != v:
        return st, dw
    if st == -1:
        return (C if v <= p["enter_lo"] else (E if v >= p["enter_hi"] else N)), 0
    if dw < p["dwell"]:
        return st, dw + 1
    new = st
    if st == N:
        if v <= p["enter_lo"]:
            new = C
        elif v >= p["enter_hi"]:
            new = E
    elif st == C:
        if v >= p["enter_hi"]:
            new = E
        elif v > p["leave_lo"]:
            new = N
    else:
        if v <= p["enter_lo"]:
            new = C
        elif v < p["leave_hi"]:
            new = N
    return (new, 0) if new != st else (st, dw + 1)


def classify(v: np.ndarray, p: Dict[str, float]) -> np.ndarray:
    out = np.full(len(v), -1, dtype=np.int64)
    st, dw = -1, 0
    for i, x in enumerate(v):
        st, dw = hys_step(st, dw, float(x), p)
        out[i] = st
    return out


def pct_rank(x: np.ndarray, n: int = 500) -> np.ndarray:
    """Pine ta.percentrank: 100 * #{previous n values <= current} / n; NaN until n previous values exist or when any
    of them is NaN."""
    x = np.asarray(x, dtype=np.float64)
    out = np.full(len(x), NaN)
    for t in range(n, len(x)):
        w = x[t - n:t]
        if not np.isfinite(x[t]) or not np.all(np.isfinite(w)):
            continue
        out[t] = 100.0 * np.count_nonzero(w <= x[t]) / n
    return out


def slot_keys(s: R.Series) -> Tuple[np.ndarray, np.ndarray]:
    """(slot 0..47, trading-day id): 30-minute slots in America/Chicago for CME roots, else UTC."""
    tu = pd.to_datetime(s.time, unit="ms", utc=True)
    if s.root in R.CME_ROOTS:
        loc = tu.tz_convert("America/Chicago")
        day = R.trading_day_id(s.time, "cme")
    else:
        loc = tu
        day = R.day_id(s.time)
    slot = (loc.hour.to_numpy() * 60 + loc.minute.to_numpy()) // 30
    return slot.astype(np.int64), np.asarray(day, dtype=np.int64)


def slot_profile(x: np.ndarray, slot: np.ndarray, day: np.ndarray, sessions: int = 20, warm: int = 5
                 ) -> Tuple[np.ndarray, np.ndarray]:
    """Causal slot table: for bar t, (mean of x over the last `sessions` completed occurrences of t's slot, mean of
    all slots' current means). An occurrence is one (day, slot); its value is the mean x of its bars. A slot with
    fewer than `warm` occurrences gives NaN."""
    rings: Dict[int, collections.deque] = {}
    run_key = None
    run_slot, run_sum, run_cnt = -1, 0.0, 0
    own = np.full(len(x), NaN)
    glob = np.full(len(x), NaN)
    means: Dict[int, float] = {}
    for t in range(len(x)):
        k = (int(day[t]), int(slot[t]))
        if k != run_key:
            if run_key is not None and run_cnt > 0:
                r = rings.setdefault(run_slot, collections.deque(maxlen=sessions))
                r.append(run_sum / run_cnt)
                means[run_slot] = float(np.mean(r))
            run_key, run_slot, run_sum, run_cnt = k, int(slot[t]), 0.0, 0
        r = rings.get(int(slot[t]))
        if r is not None and len(r) >= warm:
            own[t] = means[int(slot[t])]
            glob[t] = float(np.mean(list(means.values())))
        if np.isfinite(x[t]):
            run_sum += x[t]
            run_cnt += 1
    return own, glob


def ewma(x: np.ndarray, alpha: float) -> np.ndarray:
    out = np.full(len(x), NaN)
    m = NaN
    for i, v in enumerate(x):
        if not np.isfinite(v):
            out[i] = m
            continue
        m = v if m != m else m + alpha * (v - m)
        out[i] = m
    return out


def hysb_value(s: R.Series) -> np.ndarray:
    tr = R.true_range(s.h, s.l, s.c)
    if s.tfm > 60:
        return pct_rank(R.wilder(tr, 14), 500)
    slot, day = slot_keys(s)
    own, _ = slot_profile(tr, slot, day)
    ratio = tr / own
    ratio[~np.isfinite(ratio)] = NaN
    return pct_rank(_rma_nan(ratio, 14), 500)


def _rma_nan(x: np.ndarray, n: int) -> np.ndarray:
    """ta.rma with Pine's na handling: seeded by the mean of the first n non-na values; na input gives na and keeps
    the state (SUT-R WilderRma)."""
    out = np.full(len(x), NaN)
    cnt, acc, st = 0, 0.0, NaN
    for i, v in enumerate(x):
        if v != v:
            continue
        if cnt < n:
            acc += v
            cnt += 1
            if cnt == n:
                st = acc / n
                out[i] = st
            continue
        st = st + (v - st) / n
        out[i] = st
    return out


def gk_gap(s: R.Series) -> np.ndarray:
    o, h, l, c = s.o, s.h, s.l, s.c
    pc = np.r_[NaN, c[:-1]]
    with np.errstate(divide="ignore", invalid="ignore"):
        x = 0.5 * np.log(h / l) ** 2 - (2 * math.log(2) - 1) * np.log(c / o) ** 2 + np.log(o / pc) ** 2
    if len(x):
        x[0] = 0.5 * math.log(h[0] / l[0]) ** 2 - (2 * math.log(2) - 1) * math.log(c[0] / o[0]) ** 2
    return x


def z_value(s: R.Series) -> np.ndarray:
    if s.tfm > 60:
        v = np.log(R.wilder(R.true_range(s.h, s.l, s.c), 5) / R.wilder(R.true_range(s.h, s.l, s.c), 100))
    else:
        x = gk_gap(s)
        slot, day = slot_keys(s)
        own, glob = slot_profile(x, slot, day)
        s2 = own / glob
        y = np.where(np.isfinite(s2) & (s2 > 0), x / s2, NaN)
        bpd = max(1, round(1440 / s.tfm))
        Lf = np.maximum(ewma(y, 2 / 21), 1e-18)
        Ls = np.maximum(ewma(y, 2 / (max(5 * bpd, 100) + 1)), 1e-18)
        v = np.log(Lf / Ls)
        v[~np.isfinite(y)] = NaN
    a = 2 / 2001
    mu, var = NaN, NaN
    z = np.full(len(v), NaN)
    for i, vi in enumerate(v):
        if not np.isfinite(vi):
            continue
        if mu == mu and var == var and var > 0:
            z[i] = (vi - mu) / math.sqrt(var)
        if mu != mu:
            mu, var = vi, 0.0
        else:
            d = vi - mu
            mu = mu + a * d
            var = (1 - a) * (var + a * d * d)
    return z


def states(s: R.Series) -> Dict[str, np.ndarray]:
    hb = hysb_value(s)
    z = z_value(s)
    return {"HysB": classify(hb, HYS_B), "z": classify(z, Z_RULE), "z_nodwell": classify(z, Z_RULE_NODWELL)}


def random_walk_like(s: R.Series, seed: int = 20261218) -> R.Series:
    """An iid Gaussian random walk on the same timestamps: 4 sub-steps per bar build O/H/L/C; the per-bar sd is
    the series' median absolute log return."""
    rng = np.random.default_rng(seed)
    lr = np.diff(np.log(s.c))
    sd = float(np.nanmedian(np.abs(lr))) / 0.6745 if len(lr) else 1e-3
    steps = rng.normal(0, sd / 2, (s.n, 4))
    path = float(s.c[0]) * np.exp(np.cumsum(steps.ravel())).reshape(s.n, 4)
    o = np.r_[float(s.c[0]), path[:-1, 3]]
    h = np.maximum(o, path.max(axis=1))
    l = np.minimum(o, path.min(axis=1))
    return R.Series(symbol=s.symbol, tf=s.tf, time=s.time, o=o, h=h, l=l, c=path[:, 3])


def flips_per_1000(st: np.ndarray) -> float:
    v = st[st >= 0]
    return 1000.0 * float(np.count_nonzero(np.diff(v) != 0)) / len(v) if len(v) > 1 else NaN


def shares(st: np.ndarray) -> Dict[str, float]:
    v = st[st >= 0]
    return {k: float(np.mean(v == i)) if len(v) else NaN for i, k in enumerate(("C", "N", "E"))}


def kappa_lag(st: np.ndarray, H: int) -> float:
    return R.cohen_kappa(st[:-H].astype(float), st[H:].astype(float)) if len(st) > H else NaN


def incr_r2(y: np.ndarray, slot: np.ndarray, st: np.ndarray, days: np.ndarray) -> Dict[str, float]:
    """Incremental R^2 of the state dummies over the time-of-day (slot) mean, by Frisch-Waugh: residualise y and the
    C/E dummies on slot means, regress. Day-block bootstrap with the slot means held at their full-sample values."""
    m = np.isfinite(y) & (st >= 0)
    if m.sum() < 200:
        return {"r2": NaN, "se": NaN, "ci": [NaN, NaN], "n": int(m.sum())}
    yy, sl, ss, dd = y[m], slot[m], st[m], days[m]
    D = np.column_stack([(ss == C).astype(float), (ss == E).astype(float)])

    def resid(v: np.ndarray) -> np.ndarray:
        df = pd.DataFrame({"v": v, "s": sl})
        return v - df.groupby("s")["v"].transform("mean").to_numpy()

    ey = resid(yy)
    eD = np.column_stack([resid(D[:, 0]), resid(D[:, 1])])
    tss = float(np.sum((yy - yy.mean()) ** 2))

    def stat(idx: np.ndarray) -> float:
        a, b = eD[idx], ey[idx]
        beta = np.linalg.lstsq(a, b, rcond=None)[0]
        t = float(np.sum((yy[idx] - yy[idx].mean()) ** 2))
        return float(np.sum((a @ beta) ** 2)) / t if t > 0 else NaN

    full = stat(np.arange(len(yy)))
    se, lo, hi = R.group_bootstrap(dd, stat, n_boot=300)
    return {"r2": full, "se": se, "ci": [lo, hi], "n": int(len(yy)), "tss": tss}


def rt1(series: List[R.Series], Hs: Sequence[int] = (12, 20, 60), reach_H: Sequence[int] = (20, 60),
        step: int = 5) -> dict:
    out = {"id": "RT-1", "title": "VOL-X11 E4 Hys-B vs the deseasonalised z-hysteresis axis (C-01; DEV-11)",
           "rows": [], "notes": [__doc__.split("Rules compared")[1].strip()]}
    pvals = []
    for s in series:
        stt = states(s)
        rw = states(random_walk_like(s))
        slot, day = slot_keys(s)
        A100 = R.atr(s, 100)
        row = {"series": s.label, "tf": R.tf_label(s.tf), "bars": s.n, "rules": {}}
        for name, st in stt.items():
            row["rules"][name] = {"shares": shares(st), "flips_per_1000": flips_per_1000(st),
                                  "rw_flips_per_1000": flips_per_1000(rw[name]), "byH": {}}
        for H in Hs:
            fr = R.fwd_ext(s.h, H, "max") - R.fwd_ext(s.l, H, "min")
            with np.errstate(divide="ignore", invalid="ignore"):
                y = np.log(fr / A100)
            y[~np.isfinite(y)] = NaN
            ir = {}
            for name, st in stt.items():
                k = kappa_lag(st, H)
                kr = kappa_lag(rw[name], H)
                ir[name] = incr_r2(y, slot, st, day)
                row["rules"][name]["byH"][str(H)] = {"kappa": k, "kappa_rw": kr, "kappa_excess": k - kr,
                                                     "incr_r2": ir[name]}
            # paired difference z - HysB on the same day resamples
            dif = _paired_r2_diff(y, slot, stt["z"], stt["HysB"], day)
            row["rules"]["z"]["byH"][str(H)]["r2_minus_HysB"] = dif
            row["rules"]["z"]["byH"][str(H)]["choice"] = _choose(row["rules"], str(H))
            pvals.append((row, str(H), dif.get("p", NaN)))
        # reach-level information: OOS log-loss gain of the state in a distance-only pool reach model
        df, _ = L.collect_samples(s, reach_H, step=step)
        for name, st in stt.items():
            row["rules"][name]["reach"] = {str(H): _reach_gain(df, st, H) for H in reach_H}
        out["rows"].append(row)
    if pvals:
        _, padj = R.holm([p for _, _, p in pvals])
        for (row, H, _), pa in zip(pvals, padj):
            row["rules"]["z"]["byH"][H]["r2_minus_HysB"]["p_holm"] = float(pa)
    dom = []
    for row in out["rows"]:
        ok = True
        for H, b in row["rules"]["z"]["byH"].items():
            hb = row["rules"]["HysB"]["byH"][H]
            d = b["r2_minus_HysB"]
            ok &= bool(d.get("diff", NaN) > 0 and d.get("p_holm", 1.0) < 0.05
                       and b["kappa_excess"] >= hb["kappa_excess"])
        for H, g in row["rules"]["z"]["reach"].items():
            ok &= bool(g.get("gain_pct", NaN) >= row["rules"]["HysB"]["reach"][H].get("gain_pct", NaN))
        row["HysB_dominated"] = ok
        dom.append(ok)
    verdict = ("Hys-B dominated on every series" if dom and all(dom) else "Hys-B not dominated") if dom else "—"
    out["decision"] = {
        "rule": "VOL-X11 chooser per series and H: the design with the higher incremental R^2 beyond the clock (CI "
                "excluding 0); if neither clears 0, the one with fewer flips at equal kappa (|diff| <= 0.05). VP "
                "consequence: nothing changes in v1 unless Hys-B is dominated. 'Dominated' (rt reading): on every "
                "series and H the z-axis has the higher incremental R^2 (paired day-block difference, Holm p < 0.05 "
                "over the RT-1 family), kappa excess >= Hys-B's, and an OOS reach log-loss gain >= Hys-B's.",
        "verdict": verdict}
    out["status"] = "RUN" if series else "NOT RUN"
    out["reason"] = "" if series else "no series given (VP: D1-D3)"
    return out


def _paired_r2_diff(y, slot, sz, sb, day) -> dict:
    m = np.isfinite(y) & (sz >= 0) & (sb >= 0)
    if m.sum() < 200:
        return {"diff": NaN, "p": NaN}
    yy, sl, dd = y[m], slot[m], day[m]
    Dz = np.column_stack([(sz[m] == C), (sz[m] == E)]).astype(float)
    Db = np.column_stack([(sb[m] == C), (sb[m] == E)]).astype(float)
    df = pd.DataFrame({"s": sl})

    def res(v):
        return v - pd.Series(v).groupby(df["s"].to_numpy()).transform("mean").to_numpy()

    ey = res(yy)
    ez = np.column_stack([res(Dz[:, 0]), res(Dz[:, 1])])
    eb = np.column_stack([res(Db[:, 0]), res(Db[:, 1])])

    def r2(a, idx):
        b = np.linalg.lstsq(a[idx], ey[idx], rcond=None)[0]
        t = float(np.sum((yy[idx] - yy[idx].mean()) ** 2))
        return float(np.sum((a[idx] @ b) ** 2)) / t

    stat = lambda idx: r2(ez, idx) - r2(eb, idx)   # noqa: E731
    full = stat(np.arange(len(yy)))
    se, lo, hi = R.group_bootstrap(dd, stat, n_boot=300)
    from scipy.special import ndtr
    p = float(2 * ndtr(-abs(full / se))) if se and se > 0 else NaN
    return {"diff": full, "se": se, "ci": [lo, hi], "p": p}


def _choose(rules: dict, H: str) -> str:
    a, b = rules["z"]["byH"][H]["incr_r2"], rules["HysB"]["byH"][H]["incr_r2"]
    za, zb = a["ci"][0] > 0 if a["ci"][0] == a["ci"][0] else False, b["ci"][0] > 0 if b["ci"][0] == b["ci"][0] else False
    if za or zb:
        if za and zb:
            return "z" if a["r2"] > b["r2"] else "HysB"
        return "z" if za else "HysB"
    ka, kb = rules["z"]["byH"][H]["kappa_excess"], rules["HysB"]["byH"][H]["kappa_excess"]
    if abs(ka - kb) <= 0.05:
        return "z" if rules["z"]["flips_per_1000"] < rules["HysB"]["flips_per_1000"] else "HysB"
    return "z" if ka > kb else "HysB"


def _reach_gain(df: pd.DataFrame, st: np.ndarray, H: int) -> dict:
    y = f"hit{H}"
    if not len(df):
        return {"gain_pct": NaN}
    v = df[np.isfinite(df[y])].copy()
    v["state"] = st[v["t"].to_numpy()]
    v = v[v["state"] >= 0]
    is_, oos = L.split_is_oos(v, purge=H)
    if len(is_) < 200 or len(oos) < 200:
        return {"gain_pct": NaN, "status": "NOT COMPUTABLE (fewer than 200 samples IS or OOS)"}
    knots = R.rcs_knots(np.log(np.maximum(is_["d"].to_numpy(), 0.05)), 5)

    def X(part, with_state):
        b = L.base_design(part["d"].to_numpy(), knots)
        if not with_state:
            return b
        return np.hstack([b, np.column_stack([(part["state"] == C), (part["state"] == E)]).astype(float)])

    f0 = R.fit_logit(X(is_, False), is_[y].to_numpy())
    f1 = R.fit_logit(X(is_, True), is_[y].to_numpy())
    l0 = R.ll_terms(R.predict_logit(f0, X(oos, False)), oos[y].to_numpy())
    l1 = R.ll_terms(R.predict_logit(f1, X(oos, True)), oos[y].to_numpy())
    dl = l0 - l1
    se, lo, hi = R.group_bootstrap(oos["week"].to_numpy(), lambda idx: 100 * float(dl[idx].sum() / l0[idx].sum()),
                                   n_boot=300)
    return {"gain_pct": 100 * float(dl.sum() / l0.sum()), "se": se, "ci": [lo, hi], "n_oos": int(len(oos))}
