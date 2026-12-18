"""RT-15 · LIQ-E11 / VX-02-4 (DEV-68, V-14): is a post-sweep volatility effect more than a large-bar effect?

VP §3.6 RT-15 (added by DEV-68): "Compare forecast-band coverage and pBase calibration for probes opened within 3
bars of a bar with a large x = TR/A_{t-1} (x deciles), with and without a TR/A_{t-1} term; then test whether a sweep
or closed-through indicator adds anything over x." Series: MS1's six (NQL 5m, NQL 1h, ES 5m, GC 5m, BTC 1h,
BTC 15m) plus D2 5m. Report only: nothing changes in v1 (sigma_eff stays out; LEDGER row 75 OPTIONAL-OFF).

rt construction (the engine's band and pBase are not exported per probe, so both are rebuilt here):
  * x_j = TR_j / A_{j-1} (Wilder ATR 14). For a probe at t, j* = argmax x over t-3..t, xr = x_{j*}; sweep = 1 if a
    live rt pool (rtcore.walk_pools) was traded through on j*, closed = 1 if j*'s close is also beyond that pool's
    price. x deciles are cut on the IS part (chronological 60/40, IS samples purged H bars before the cut).
  * forecast band: |C_{t+H} - C_t| <= q * A_t * sqrt(H); q is the IS 80% quantile of z = |dC|/(A sqrt H). With the x
    term, z / xr^g with g the IS least-squares slope of ln z on ln xr, and q re-fitted the same way. Coverage OOS by
    x decile, nominal 80%.
  * pBase: the O1 reach of every rt pool sample within 6 ATR (rt_liq.collect_samples): logistic on the 5-knot RCS of
    ln d (S(d)), with and without ln xr; OOS calibration-in-the-large (mean y - mean p) by x decile and OOS log-loss.
  * sweep test: logistic on S(d)'s basis + ln xr + sweep + closed over all samples, week-cluster SEs; Holm across
    every (series, H, term) of RT-15 (VP §5 item 6).
"""
from __future__ import annotations

from typing import Dict, List, Sequence

import numpy as np
import pandas as pd

import rtcore as R
import rt_liq as L

NaN = float("nan")
NOMINAL = 0.80


def bar_x(s: R.Series) -> np.ndarray:
    A = R.atr(s, 14)
    tr = R.true_range(s.h, s.l, s.c)
    x = np.full(s.n, NaN)
    x[1:] = tr[1:] / A[:-1]
    return x


def sweep_flags(s: R.Series) -> Dict[str, np.ndarray]:
    """sweep[t] = 1 if a live rt pool was traded through on bar t; closed[t] = 1 if t's close is beyond such a
    pool's price as well."""
    A = R.atr(s, 14)
    sw = np.zeros(s.n)
    ct = np.zeros(s.n)
    prev: List[R.Pool] = []

    def on_bar(t: int, live, zones) -> None:
        nonlocal prev
        for pz in prev:
            if pz.dead == t:
                sw[t] = 1
                if (pz.side == 1 and s.c[t] > pz.price) or (pz.side == -1 and s.c[t] < pz.price):
                    ct[t] = 1
        prev = list(live)

    R.walk_pools(s, A, R.PoolConfig(), on_bar)
    return {"sweep": sw, "closed": ct}


def window_max(x: np.ndarray, k: int = 3) -> np.ndarray:
    """j*(t) = argmax x over t-k..t (earliest on ties); -1 when no finite value."""
    n = len(x)
    out = np.full(n, -1, dtype=np.int64)
    for t in range(n):
        lo = max(0, t - k)
        seg = x[lo:t + 1]
        if np.isfinite(seg).any():
            out[t] = lo + int(np.nanargmax(seg))
    return out


def deciles(v: np.ndarray, cuts: np.ndarray) -> np.ndarray:
    return np.searchsorted(cuts, v, side="right")


def band_rows(s: R.Series, H: int, step: int, jstar: np.ndarray, x: np.ndarray) -> dict:
    A = R.atr(s, 14)
    t = np.arange(120, s.n - H, step)
    t = t[np.isfinite(A[t]) & (A[t] > 0) & (jstar[t] >= 0)]
    if len(t) < 200:
        return {"status": "NOT COMPUTABLE (fewer than 200 probes)"}
    z = np.abs(s.c[t + H] - s.c[t]) / (A[t] * np.sqrt(H))
    xr = np.maximum(x[jstar[t]], 1e-3)
    # the same chronological 60/40 split with an H-bar purge as rt_liq.split_is_oos (the band reads C_{t+H})
    cut = t[0] + L.IS_FRAC * (t[-1] - t[0])
    i_is, i_oos = np.flatnonzero(t + H < cut), np.flatnonzero(t >= cut)
    if len(i_is) < 100 or len(i_oos) < 100:
        return {"status": "NOT COMPUTABLE (fewer than 100 probes IS or OOS)"}
    half = len(i_is)
    q0 = float(np.quantile(z[i_is], NOMINAL))
    lz, lx = np.log(z[i_is] + 1e-3), np.log(xr[i_is])
    g = float(np.polyfit(lx, lz, 1)[0]) if np.std(lx) > 0 else 0.0
    q1 = float(np.quantile(z[i_is] / xr[i_is] ** g, NOMINAL))
    cuts = np.quantile(xr[i_is], np.linspace(0.1, 0.9, 9))
    dec = deciles(xr[i_oos], cuts)
    cov0 = z[i_oos] <= q0
    cov1 = z[i_oos] / xr[i_oos] ** g <= q1
    by = []
    for k in range(10):
        m = dec == k
        by.append({"decile": k + 1, "n": int(m.sum()),
                   "without_x": float(cov0[m].mean()) if m.any() else NaN,
                   "with_x": float(cov1[m].mean()) if m.any() else NaN})
    dev0 = [abs(b["without_x"] - NOMINAL) for b in by if b["n"]]
    dev1 = [abs(b["with_x"] - NOMINAL) for b in by if b["n"]]
    return {"status": "ok", "probes_is": int(half), "probes_oos": int(len(i_oos)), "q_without": q0, "q_with": q1,
            "gamma": g, "by_decile": by, "mean_abs_dev_without": float(np.mean(dev0)),
            "mean_abs_dev_with": float(np.mean(dev1)), "top_decile_without": by[-1]["without_x"],
            "top_decile_with": by[-1]["with_x"]}


def rt15(series: List[R.Series], Hs: Sequence[int] = (20, 60), step: int = 5) -> dict:
    out = {"id": "RT-15", "title": "LIQ-E11 / VX-02-4 post-sweep volatility vs large-bar effect (range-keyed; "
                                   "DEV-68 V-14)", "rows": [],
           "notes": [__doc__.split("rt construction")[1].strip().replace("\n", " ")]}
    tests = []
    for s in series:
        x = bar_x(s)
        js = window_max(x, 3)
        fl = sweep_flags(s)
        df, _ = L.collect_samples(s, Hs, step=step)
        if len(df):
            tt = df["t"].to_numpy()
            j = js[tt]
            ok = j >= 0
            df = df[ok].copy()
            j = j[ok]
            df["xr"] = np.maximum(x[j], 1e-3)
            df["sweep"] = fl["sweep"][j]
            df["closed"] = fl["closed"][j]
        for H in Hs:
            row = {"series": s.label, "tf": R.tf_label(s.tf), "H": H, "band": band_rows(s, H, step, js, x)}
            y = f"hit{H}"
            v = df[np.isfinite(df[y])] if len(df) else df
            if len(v) < 400:
                row["pbase"] = {"status": "NOT COMPUTABLE (fewer than 400 samples)"}
                out["rows"].append(row)
                continue
            is_, oos = L.split_is_oos(v, purge=H)
            knots = R.rcs_knots(np.log(np.maximum(is_["d"].to_numpy(), 0.05)), 5)
            X0 = lambda d: L.base_design(d["d"].to_numpy(), knots)                          # noqa: E731
            X1 = lambda d: np.column_stack([X0(d), np.log(d["xr"].to_numpy())])           # noqa: E731
            f0 = R.fit_logit(X0(is_), is_[y].to_numpy())
            f1 = R.fit_logit(X1(is_), is_[y].to_numpy())
            p0_, p1_ = R.predict_logit(f0, X0(oos)), R.predict_logit(f1, X1(oos))
            yo = oos[y].to_numpy()
            cuts = np.quantile(is_["xr"].to_numpy(), np.linspace(0.1, 0.9, 9))
            dec = deciles(oos["xr"].to_numpy(), cuts)
            by = []
            for k in range(10):
                m = dec == k
                by.append({"decile": k + 1, "n": int(m.sum()),
                           "citl_without": float(yo[m].mean() - p0_[m].mean()) if m.any() else NaN,
                           "citl_with": float(yo[m].mean() - p1_[m].mean()) if m.any() else NaN})
            l0, l1 = R.log_loss(p0_, yo), R.log_loss(p1_, yo)
            # does a sweep / closed-through indicator add anything over x?
            Xs = np.column_stack([L.base_design(v["d"].to_numpy(), knots), np.log(v["xr"].to_numpy()),
                                  v["sweep"].to_numpy(), v["closed"].to_numpy()])
            terms = {}
            if v["sweep"].nunique() > 1:
                fs = R.fit_logit(Xs, v[y].to_numpy(), groups=v["week"].to_numpy())
                k = Xs.shape[1]
                for name, jj in (("sweep", k - 2), ("closed", k - 1)):
                    if v[name].nunique() > 1:
                        terms[name] = {"coef": float(fs.beta[jj]), "ci": list(fs.ci(jj)), "p": fs.p(jj),
                                       "share": float(v[name].mean())}
                        tests.append(terms[name])
            row["pbase"] = {"status": "ok", "n_is": int(len(is_)), "n_oos": int(len(oos)), "by_decile": by,
                            "ll_without": l0, "ll_with": l1, "ll_gain_pct": 100 * (l0 - l1) / l0 if l0 else NaN,
                            "x_coef_is": float(f1.beta[-1])}
            row["sweep_test"] = terms or {"status": "NOT COMPUTABLE (no sweep variation)"}
            out["rows"].append(row)
    if tests:
        _, padj = R.holm([t["p"] for t in tests])
        for t, pa in zip(tests, padj):
            t["p_holm"] = float(pa)
            t["adds_over_x"] = bool(pa < 0.05)
    out["decision"] = {"rule": "report only (VP §3.6 RT-15): nothing changes in v1; sigma_eff stays out (LEDGER row "
                               "75 OPTIONAL-OFF). A sweep / closed-through term 'adds over x' when its Holm-adjusted "
                               "p < 0.05 (family: every series, H and term of RT-15).",
                       "terms_adding_over_x": sum(bool(t.get("adds_over_x")) for t in tests), "terms_tested": len(tests)}
    out["status"], out["reason"] = ("RUN", "") if series else ("NOT RUN", "no series given")
    return out
