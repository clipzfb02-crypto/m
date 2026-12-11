"""K8 T1: signal persistence and duplicate prevention (PREREG.md section T1; spec 19.2). Outcome-free.

Score z_t = (C_t - C_{t-20}) / (ATR14_t * sqrt(20)); bull condition z >= theta, bear z <= -theta.
Seven emission policies (P0 STATE ... P6 REFRACTORY) are applied causally; reference episodes (runs merged across
gaps of <= 6 false bars) are used only for offline bookkeeping. Nothing reads bar t+1 when deciding at bar t.

Run:  nice -n 10 $APEXVENV/bin/python -I t1_persistence.py
Writes out/t1_persistence.csv, out/t1_persistence.json.
"""
import json
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import k8lib as K  # noqa: E402
import apexdata as ad  # noqa: E402

OUT = os.path.join(HERE, "out")
WARM = 50
GAP = 6          # episode merge gap, cooldown and refractory length, whipsaw window

DATASETS = [
    ("NQL_5m", dict(symbol="NQL", tf="5m", start="2022-12-26", end="2025-12-11 23:59")),
    ("NQL_1h", dict(symbol="NQL", tf="1h", start="2022-12-26", end="2025-12-11 23:59")),
    ("ES_5m", dict(symbol="ES", tf="5m", start="2026-01-20", end="2026-04-15 23:59", clean=True)),
    ("NQ_5m", dict(symbol="NQ", tf="5m", start="2026-01-20", end="2026-04-15 23:59", clean=True)),
    ("ES_1h", dict(symbol="ES", tf="1h", start="2025-03-21", end="2026-04-15 23:59", adjust="panama")),
    ("NQ_1h", dict(symbol="NQ", tf="1h", start="2025-03-21", end="2026-04-15 23:59", adjust="panama")),
    ("BTC_1h", dict(symbol="BTC", tf="1h", start="2017-01-01", end="2025-01-07 23:59")),
]


def zscore(df, n=20):
    a = K.atr_wilder(df.high.values, df.low.values, df.close.values, 14)
    c = df.close.values.astype(float)
    z = np.full(len(c), np.nan)
    z[n:] = (c[n:] - c[:-n]) / (a[n:] * math.sqrt(n))
    return z


# ------------------------------------------------------------------ policies (one side; cond is a bool array)
def p_state(cond, t0):
    return np.flatnonzero(cond[t0:]) + t0


def p_edge(cond, t0):
    e = cond[t0:] & ~cond[t0 - 1:-1]
    return np.flatnonzero(e) + t0


def p_cooldown(cond, t0, cd=GAP):
    out = []; last = -10**9
    for t in p_edge(cond, t0):
        if t - last >= cd:              # PREREG literal: >= 6 bars have passed since the last EMITTED marker
            out.append(t); last = t
    return np.array(out, dtype=int)


def p_hyst(z, side, t0, theta, width=0.5, dwell=1):
    """Enter at side*z >= theta, exit when side*z < theta - width (not before `dwell` bars in state); emit on entry."""
    x = side * z
    out = []; st = False; age = 0
    for t in range(t0, len(x)):
        v = x[t]
        if st:
            age += 1
            if (not (v >= theta - width)) and age >= dwell:   # NaN counts as "below": exits
                st = False
        if not st and v >= theta:
            st = True; age = 1; out.append(t)
    return np.array(out, dtype=int)


def p_debounce(cond, t0, k=2):
    run = 0; out = []
    for t in range(t0 - 1, len(cond)):
        run = run + 1 if cond[t] else 0
        if t >= t0 and run == k:
            out.append(t)
    return np.array(out, dtype=int)


def p_refractory(cond, t0, r=GAP):
    out = []
    for t in p_edge(cond, t0):
        lo = t - r
        if lo >= 0 and not cond[lo:t].any():
            out.append(t)
    return np.array(out, dtype=int)


def episodes(cond, t0, gap=GAP):
    """Runs of cond (t >= t0) merged across gaps of <= gap false bars -> list of (start, end)."""
    idx = np.flatnonzero(cond[t0:]) + t0
    if len(idx) == 0:
        return np.zeros((0, 2), int)
    br = np.flatnonzero(np.diff(idx) - 1 > gap)
    starts = np.r_[idx[0], idx[br + 1]]
    ends = np.r_[idx[br], idx[-1]]
    return np.column_stack([starts, ends])


def score_policy(em, eps):
    """duplicate share, miss share, median lag (first emission - episode start)."""
    if len(eps) == 0:
        return dict(dup=np.nan, miss=np.nan, lag=np.nan)
    ep_of = np.searchsorted(eps[:, 0], em, side="right") - 1
    inside = (ep_of >= 0) & (em <= eps[np.clip(ep_of, 0, None), 1])
    ep_in = ep_of[inside]
    n_em = len(em)
    first = np.full(len(eps), -1)
    dup = 0
    for e_i, t in zip(ep_in, em[inside]):
        if first[e_i] < 0:
            first[e_i] = t
        else:
            dup += 1
    hit = first >= 0
    lag = float(np.median(first[hit] - eps[hit, 0])) if hit.any() else np.nan
    return dict(dup=dup / n_em if n_em else np.nan, miss=float(1 - hit.mean()), lag=lag,
                outside=int((~inside).sum()))


def whipsaw(em_b, em_s):
    """share of emissions followed by an opposite-side emission within 1..GAP bars."""
    def f(a, b):
        if len(a) == 0:
            return 0
        if len(b) == 0:
            return 0
        j = np.searchsorted(b, a, side="right")
        ok = j < len(b)
        nxt = np.where(ok, b[np.clip(j, 0, len(b) - 1)], 10**12)
        return int(((nxt - a) <= GAP).sum())
    n = len(em_b) + len(em_s)
    return (f(em_b, em_s) + f(em_s, em_b)) / n if n else np.nan


def run_dataset(name, kw, theta):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        df = ad.load(**kw)
    z = zscore(df)
    n = len(z)
    t0 = WARM
    zz = np.where(np.isfinite(z), z, 0.0)
    bull = np.isfinite(z) & (z >= theta)
    bear = np.isfinite(z) & (z <= -theta)
    nb = n - t0
    pol = {}
    for side, cond in (("b", bull), ("s", bear)):
        sgn = 1 if side == "b" else -1
        pol.setdefault("P0_STATE", {})[side] = p_state(cond, t0)
        pol.setdefault("P1_EDGE", {})[side] = p_edge(cond, t0)
        pol.setdefault("P2_COOLDOWN6", {})[side] = p_cooldown(cond, t0)
        pol.setdefault("P2b_COOLDOWN7", {})[side] = p_cooldown(cond, t0, cd=GAP + 1)   # E16 code convention
        pol.setdefault("P3_HYST", {})[side] = p_hyst(np.where(np.isfinite(z), z, np.nan), sgn, t0, theta)
        pol.setdefault("P4_HYST_DWELL3", {})[side] = p_hyst(np.where(np.isfinite(z), z, np.nan), sgn, t0, theta,
                                                             dwell=3)
        pol.setdefault("P5_DEBOUNCE2", {})[side] = p_debounce(cond, t0)
        pol.setdefault("P6_REFRACT6", {})[side] = p_refractory(cond, t0)
    eps = {"b": episodes(bull, t0), "s": episodes(bear, t0)}
    rows = []
    for pname, d in pol.items():
        em_all = len(d["b"]) + len(d["s"])
        sc = {s: score_policy(d[s], eps[s]) for s in ("b", "s")}
        # pool the two sides weighted by counts
        n_eps = len(eps["b"]) + len(eps["s"])
        dup = ((sc["b"]["dup"] * len(d["b"]) if len(d["b"]) else 0) +
               (sc["s"]["dup"] * len(d["s"]) if len(d["s"]) else 0)) / em_all if em_all else np.nan
        miss = (sc["b"]["miss"] * len(eps["b"]) + sc["s"]["miss"] * len(eps["s"])) / n_eps
        # median lag pooled over both sides: recompute from first emissions
        lags = []
        for s in ("b", "s"):
            e = eps[s]; em = d[s]
            if len(em) == 0:
                continue
            j = np.searchsorted(em, e[:, 0], side="left")
            ok = j < len(em)
            fe = np.where(ok, em[np.clip(j, 0, len(em) - 1)], -1)
            ok &= (fe >= 0) & (fe <= e[:, 1])
            lags.append(fe[ok] - e[ok, 0])
        lag = float(np.median(np.concatenate(lags))) if lags else np.nan
        rows.append(dict(dataset=name, theta=theta, policy=pname, bars=nb, emissions=em_all,
                         per_1000=1000 * em_all / nb, dup_share=dup, miss_share=miss, median_lag=lag,
                         whipsaw=whipsaw(d["b"], d["s"]),
                         outside=sc["b"].get("outside", 0) + sc["s"].get("outside", 0)))
    zv = z[t0:][np.isfinite(z[t0:])]
    rho = float(np.corrcoef(zv[:-1], zv[1:])[0, 1])
    up_emp = len(pol["P1_EDGE"]["b"]) / nb
    up_th = K.upcross_prob(theta, rho)
    info = dict(dataset=name, theta=theta, n=n, first=str(df.ts.iloc[0]), last=str(df.ts.iloc[-1]),
                rho1=rho, sd_z=float(np.std(zv)), share_bull=float(bull[t0:].mean()),
                share_bear=float(bear[t0:].mean()), upcross_emp=up_emp, upcross_gauss=up_th,
                ratio_emp_gauss=up_emp / up_th, episodes=int(len(eps["b"]) + len(eps["s"])),
                state_edge_ratio=(sum(len(v) for v in pol["P0_STATE"].values()) /
                                  max(1, sum(len(v) for v in pol["P1_EDGE"].values()))))
    return rows, info


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []; infos = []
    for theta in (1.0, 1.5):
        for name, kw in DATASETS:
            r, i = run_dataset(name, kw, theta)
            rows += r; infos.append(i)
            print(name, theta, i["n"], round(i["rho1"], 4), round(i["state_edge_ratio"], 2), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "t1_persistence.csv"), index=False)
    p = df[df.theta == 1.0].set_index(["dataset", "policy"])
    dsn = [d for d, _ in DATASETS]
    edge_dup = p.xs("P1_EDGE", level=1).dup_share
    checks = {}
    inf1 = {i["dataset"]: i for i in infos if i["theta"] == 1.0}
    checks["H1.1_state_edge_ge3_all"] = {d: round(inf1[d]["state_edge_ratio"], 3) for d in dsn}
    checks["H1.1_pass"] = bool(all(inf1[d]["state_edge_ratio"] >= 3 for d in dsn))
    checks["H1.2_edge_dup"] = {d: round(float(edge_dup[d]), 3) for d in dsn}
    checks["H1.2_pass"] = bool(all(edge_dup[d] >= 0.20 for d in dsn))
    h13 = {}
    for pol in ("P2_COOLDOWN6", "P3_HYST", "P6_REFRACT6"):
        cut = {d: float(1 - p.loc[(d, pol)].dup_share / edge_dup[d]) for d in dsn}
        h13[pol] = dict(cuts={d: round(v, 3) for d, v in cut.items()}, n_ge_50=int(sum(v >= 0.5 for v in cut.values())))
    checks["H1.3"] = h13
    checks["H1.3_pass"] = bool(all(v["n_ge_50"] >= 6 for v in h13.values()))
    lag_db = {d: float(p.loc[(d, "P5_DEBOUNCE2")].median_lag) for d in dsn}
    miss_db = {d: float(p.loc[(d, "P5_DEBOUNCE2")].miss_share) for d in dsn}
    lag0 = {pol: {d: float(p.loc[(d, pol)].median_lag) for d in dsn} for pol in ("P2_COOLDOWN6", "P3_HYST", "P6_REFRACT6")}
    checks["H1.4"] = dict(debounce_lag=lag_db, debounce_miss=miss_db, lag_others=lag0)
    checks["H1.4_pass"] = bool(all(lag_db[d] == 1.0 and miss_db[d] > 0 for d in dsn) and
                               all(v == 0.0 for pol in lag0.values() for v in pol.values()))
    res = dict(info=infos, checks=checks)
    with open(os.path.join(OUT, "t1_persistence.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    print(df[df.theta == 1.0].round(3).to_string(index=False))
    print(json.dumps(checks, indent=1, default=float))


if __name__ == "__main__":
    main()
