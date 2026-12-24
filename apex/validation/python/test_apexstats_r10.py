"""R10 red-team adversarial tests for apexstats (pre-registered in E5_statslib.md, section R10.0).

Run:
    cd apex/validation/python && nice -n 10 <venv>/bin/python -m pytest -q test_apexstats_r10.py

R1 compares ``backtest`` with an independent loop-based simulator written from the docstring only.
R3-R6 are regression tests for the defects D1-D4 that R10 found and fixed.
"""
from __future__ import annotations

import json
import math
import os
import warnings

import numpy as np
import pytest
from scipy import stats

import apexstats as ax

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "experiments", "E5_statslib", "out")
_VALUES: dict = {}


def record(key, **kw):
    _VALUES[key] = kw
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "r10_test_values.json"), "w") as f:
        json.dump(_VALUES, f, indent=1, default=float)


# ============================================================================================ R1 / R2 backtest
def _fin(x):
    return x is not None and np.isfinite(x)


def ref_backtest(o, h, l, c, sig, spec, H, sp_abs, tp_abs, sp_d, tp_d, same_bar, blocked, fx, contracts):
    """Independent re-implementation of the documented backtest rules (plain loops, no vectorisation)."""
    n = len(c)
    pv = spec.point_value
    blk = blocked | fx
    trades = []
    free = 0
    for t in range(n):
        if sig[t] == 0:
            continue
        e = t + 1
        if e >= n or e < free or blk[e]:
            continue
        side = 1.0 if sig[t] > 0 else -1.0
        entry = o[e]
        sp = sp_abs[t] if _fin(sp_abs[t]) else (entry - side * sp_d[t] if _fin(sp_d[t]) else np.nan)
        tp = tp_abs[t] if _fin(tp_abs[t]) else (entry + side * tp_d[t] if _fin(tp_d[t]) else np.nan)
        ex = None
        at_open = False
        if _fin(sp) and side * (entry - sp) <= 0:
            ex, at_open = (e, entry, "stop"), True
        elif _fin(tp) and side * (entry - tp) >= 0:
            ex, at_open = (e, entry, "target"), True
        else:
            last = n - 1 if H is None else min(e + H - 1, n - 1)
            for b in range(e, last + 1):
                if b > e and _fin(sp) and side * (o[b] - sp) <= 0:
                    ex = (b, o[b], "stop")
                    break
                if b > e and _fin(tp) and side * (o[b] - tp) >= 0:
                    ex = (b, o[b], "target")
                    break
                s_hit = _fin(sp) and ((side > 0 and l[b] <= sp) or (side < 0 and h[b] >= sp))
                t_hit = _fin(tp) and ((side > 0 and h[b] >= tp) or (side < 0 and l[b] <= tp))
                if s_hit and t_hit:
                    ex = (b, sp, "stop") if same_bar == "stop_first" else (b, tp, "target")
                    break
                if s_hit:
                    ex = (b, sp, "stop")
                    break
                if t_hit:
                    ex = (b, tp, "target")
                    break
                if fx[b]:
                    ex = (b, c[b], "forced")
                    break
            if ex is None:
                if H is not None and e + H <= n - 1:
                    ex = (e + H, o[e + H], "horizon")
                else:
                    ex = (n - 1, c[n - 1], "end_of_data")
        xb, xp, why = ex
        hi_bar = xb - 1 if why == "horizon" else xb
        if at_open:
            mfe = mae = 0.0
        else:
            hh = max(h[e:hi_bar + 1])
            ll = min(l[e:hi_bar + 1])
            mfe, mae = (hh - entry, entry - ll) if side > 0 else (entry - ll, hh - entry)
        c_in = spec.side_cost(entry, "market")
        c_out = spec.side_cost(xp, "limit" if why == "target" else "market")
        gross = side * (xp - entry)
        net = gross - c_in - c_out
        risk = abs(entry - sp) if _fin(sp) else np.nan
        trades.append(dict(signal_bar=t, entry_bar=e, exit_bar=xb, side=side, entry_price=entry, exit_price=xp,
                           exit_reason=why, stop=sp, target=tp,
                           bars_held=xb - e + (0 if why == "horizon" else 1), gross_pts=gross,
                           cost_pts=c_in + c_out, net_pts=net, net_ccy=net * pv * contracts, risk_pts=risk,
                           r_multiple=net / risk if _fin(risk) and risk > 0 else np.nan, mfe_pts=mfe, mae_pts=mae,
                           c_in=c_in))
        free = xb if why == "horizon" else xb + 1
    # equity and position, computed per bar from the trade list (not incrementally)
    eq = np.zeros(n)
    pos = np.zeros(n)
    for tr in trades:
        e, xb, side = tr["entry_bar"], tr["exit_bar"], tr["side"]
        for k in range(n):
            if e <= k < xb:
                eq[k] += (side * (c[k] - tr["entry_price"]) - tr["c_in"]) * pv * contracts
                pos[k] += side * contracts
            elif k >= xb:
                eq[k] += tr["net_ccy"]
    return trades, eq, pos


def _scenario(rng, tick=0.25):
    n = int(rng.integers(30, 160))
    steps = rng.standard_normal(n) * 2.0
    jumps = np.where(rng.random(n) < 0.08, rng.normal(0, 8, n), 0.0)
    c = 1000 + np.cumsum(steps)
    o = np.concatenate([[1000.0], c[:-1]]) + jumps + rng.normal(0, 0.3, n)
    c = c + jumps
    h = np.maximum(o, c) + rng.random(n) * 3
    lo = np.minimum(o, c) - rng.random(n) * 3
    o, h, lo, c = (np.round(x / tick) * tick for x in (o, h, lo, c))
    sig = np.where(rng.random(n) < 0.18, np.where(rng.random(n) < 0.5, 1, -1), 0).astype(float)
    H = [None, 1, 2, 5, 10][int(rng.integers(0, 5))]

    def levels(sign_side):
        mode = int(rng.integers(0, 4))  # 0 none, 1 distance, 2 absolute, 3 both (absolute wins where finite)
        d = np.full(n, np.nan)
        a = np.full(n, np.nan)
        if mode in (1, 3):
            d = np.round(rng.uniform(0.5, 8, n) / tick) * tick
            d[rng.random(n) < 0.2] = np.nan
        if mode in (2, 3):
            # around close[t]; some end up already crossed at the next open
            a = np.round((c + sign_side * rng.uniform(-2, 8, n)) / tick) * tick
            a[rng.random(n) < 0.3] = np.nan
        return a, d

    side_of = np.where(sig >= 0, 1.0, -1.0)
    sp_a, sp_d = levels(-1.0)
    tp_a, tp_d = levels(+1.0)
    # absolute levels must sit on the right side for each signal's direction (mirror for shorts)
    sp_a = np.where(np.isfinite(sp_a), c - side_of * np.abs(c - sp_a) * np.sign(rng.uniform(-0.2, 1, n)), np.nan)
    tp_a = np.where(np.isfinite(tp_a), c + side_of * np.abs(tp_a - c) * np.sign(rng.uniform(-0.2, 1, n)), np.nan)
    sp_a = np.round(sp_a / tick) * tick
    tp_a = np.round(tp_a / tick) * tick
    fx = rng.random(n) < 0.04
    blocked = rng.random(n) < 0.04
    same_bar = "stop_first" if rng.random() < 0.5 else "target_first"
    contracts = 1.0 if rng.random() < 0.7 else 2.5
    return dict(o=o, h=h, lo=lo, c=c, sig=sig, H=H, sp_a=sp_a, sp_d=sp_d, tp_a=tp_a, tp_d=tp_d, fx=fx,
                blocked=blocked, same_bar=same_bar, contracts=contracts)


def _run_lib(s, spec, cut=None):
    k = slice(None) if cut is None else slice(0, cut)
    return ax.backtest(s["o"][k], s["h"][k], s["lo"][k], s["c"][k], s["sig"][k], spec, horizon=s["H"],
                       stop_price=s["sp_a"][k], target_price=s["tp_a"][k], stop_dist=s["sp_d"][k],
                       target_dist=s["tp_d"][k], same_bar=s["same_bar"], entry_blocked=s["blocked"][k],
                       force_exit=s["fx"][k], contracts=s["contracts"])


COLS = ["signal_bar", "entry_bar", "exit_bar", "side", "entry_price", "exit_price", "stop", "target", "bars_held",
        "gross_pts", "cost_pts", "net_pts", "net_ccy", "risk_pts", "r_multiple", "mfe_pts", "mae_pts"]


def test_R1_backtest_vs_independent_reference():
    rng = np.random.default_rng(1010)
    spec = ax.SPECS["NQ"]
    n_trades = 0
    reasons: dict = {}
    for _ in range(400):
        s = _scenario(rng)
        lib = _run_lib(s, spec)
        ref, eq, pos = ref_backtest(s["o"], s["h"], s["lo"], s["c"], s["sig"], spec, s["H"], s["sp_a"], s["tp_a"],
                                    s["sp_d"], s["tp_d"], s["same_bar"], s["blocked"], s["fx"], s["contracts"])
        t = lib.trades
        assert len(t) == len(ref)
        for i, r in enumerate(ref):
            assert t.exit_reason.iloc[i] == r["exit_reason"], (i, t.iloc[i].to_dict(), r)
            for col in COLS:
                a, b = float(t[col].iloc[i]), float(r[col])
                assert (math.isnan(a) and math.isnan(b)) or abs(a - b) <= 1e-9, (col, a, b, r)
            reasons[r["exit_reason"]] = reasons.get(r["exit_reason"], 0) + 1
        assert np.allclose(lib.equity, eq, atol=1e-9, rtol=0)
        assert np.allclose(lib.position, pos, atol=1e-12, rtol=0)
        n_trades += len(ref)
    record("R1", scenarios=400, trades=n_trades, exit_reasons=reasons)
    # every exit path must have been exercised
    assert {"stop", "target", "horizon", "forced", "end_of_data"} <= set(reasons)


def test_R2_backtest_prefix_invariance():
    rng = np.random.default_rng(1020)
    spec = ax.SPECS["ES"]
    compared = 0
    for _ in range(200):
        s = _scenario(rng)
        n = len(s["c"])
        m = int(rng.integers(10, n))
        full = _run_lib(s, spec)
        part = _run_lib(s, spec, cut=m)
        a = full.trades[full.trades.exit_bar < m - 1].reset_index(drop=True)
        b = part.trades[part.trades.exit_bar < m - 1].reset_index(drop=True)
        assert len(a) == len(b)
        for col in COLS:
            assert np.allclose(a[col].values.astype(float), b[col].values.astype(float), equal_nan=True, atol=1e-12)
        assert list(a.exit_reason) == list(b.exit_reason)
        open_at = part.trades[part.trades.exit_bar >= m - 1]
        lim = m - 1 if open_at.empty else min(m - 1, int(open_at.entry_bar.min()))
        assert np.allclose(full.equity[:lim], part.equity[:lim], atol=1e-9)
        compared += len(a)
    record("R2", scenarios=200, trades_compared=compared)


# ============================================================================================ R3 embargo (D1)
@pytest.mark.parametrize("embargo", [3, 10, 25])
def test_R3_embargo_after_label_end(embargo):
    n, H = 1000, 10
    t1 = np.arange(n) + H
    for f in ax.purged_kfold_splits(n, 5, horizon=H, embargo=embargo):
        s1 = int(t1[f.test].max())
        assert not np.any((f.train > s1) & (f.train <= s1 + embargo)), (f.fold, embargo)
        assert not np.any((f.train <= s1) & (t1[f.train] >= f.test.min()))
        # nothing beyond the embargo is dropped needlessly
        later = np.arange(s1 + embargo + 1, n)
        later = later[(later < f.test.min()) | (later > f.test.max())]
        assert np.all(np.isin(later, f.train)), (f.fold, embargo)
    # irregular t1 too
    rng = np.random.default_rng(3)
    t1r = np.minimum(np.arange(n) + rng.integers(0, 30, n), n - 1)
    for f in ax.purged_kfold_splits(n, 4, t1=t1r, embargo=embargo):
        s1 = int(t1r[f.test].max())
        assert not np.any((f.train > s1) & (f.train <= s1 + embargo))
    record(f"R3_embargo{embargo}", ok=True)


# ============================================================================================ R4 constant series (D2)
def test_R4_constant_series_bootstrap():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = ax.bootstrap_mean_ci(np.full(300, 2.5), n_boot=200, rng=4)
        ob = ax.optimal_block_length(np.zeros(100))
    assert r.ci_low == 2.5 and r.ci_high == 2.5 and r.block == 1.0
    assert ob["stationary"] == 1.0 and ob["circular"] == 1.0
    record("R4", ci=[r.ci_low, r.ci_high], block=r.block)


# ============================================================================================ R5 NaN bar in window (D3)
def test_R5_first_passage_nan_bar_is_censored():
    h = np.array([10, 10, np.nan, 10, 10, 10, 10, 10], float)
    lo = h - 1
    lev = np.full(8, np.nan)
    lev[0] = 10.5  # no observed hit in bars 1..3 and bar 2 is missing -> unknown
    hit, k = ax.first_passage(h, lo, lev, "buy", 3)
    assert math.isnan(hit[0]) and math.isnan(k[0])
    h2 = h.copy()
    h2[1] = 11.0  # hit observed before the gap
    hit2, k2 = ax.first_passage(h2, h2 - 1, lev, "buy", 3)
    assert hit2[0] == 1 and k2[0] == 1
    h3 = h.copy()
    h3[3] = 11.0  # hit observed after the gap: the hit is certain
    hit3, _ = ax.first_passage(h3, h3 - 1, lev, "buy", 3)
    assert hit3[0] == 1
    hit4, _ = ax.first_passage(h, lo, lev, "buy", 3, censor=False)
    assert hit4[0] == 0  # censor=False keeps the old behaviour on request
    # consistency with forward_excursion (NaN propagates there too)
    up, _ = ax.forward_excursion(h, lo, h - 0.5, 3)
    assert math.isnan(up[0])
    record("R5", ok=True)


# ============================================================================================ R6 separation (D4)
def test_R6_calibration_slope_separation():
    p = np.r_[np.full(50, 0.2), np.full(50, 0.8)]
    y = np.r_[np.zeros(50), np.ones(50)]
    r = ax.calibration_slope(p, y)
    assert r["converged"] is False and math.isnan(r["slope"])
    rng = np.random.default_rng(6)
    q = rng.uniform(0.05, 0.95, 5000)
    r2 = ax.calibration_slope(q, (rng.random(5000) < q).astype(float))
    assert r2["converged"] is True and abs(r2["slope"] - 1) < 0.2
    record("R6", separated=r, calibrated_slope=r2["slope"])


# ============================================================================================ R7 PBO invariances
def test_R7_pbo_invariances():
    rng = np.random.default_rng(7)
    X = rng.standard_normal((480, 9))
    X[:, 4] += 0.05
    base = ax.pbo_cscv(X, 8)
    perm = rng.permutation(9)
    rp = ax.pbo_cscv(X[:, perm], 8)
    rs = ax.pbo_cscv(X * 3.7, 8)
    assert rp["pbo"] == base["pbo"] and np.allclose(np.sort(rp["logits"]), np.sort(base["logits"]))
    assert rs["pbo"] == base["pbo"] and np.allclose(rs["logits"], base["logits"])
    ident = ax.pbo_cscv(np.tile(X[:, :1], (1, 5)), 8)
    assert ident["pbo"] == 1.0  # degenerate: all OOS ranks tie at the median, logit 0 counts as overfit
    record("R7", pbo=base["pbo"], pbo_identical_columns=ident["pbo"])


# ============================================================================================ R8 SB uniformity
def test_R8_stationary_bootstrap_marginal_uniform():
    n, B = 50, 20000
    idx = ax.stationary_bootstrap_indices(n, 5.0, B, rng=8)
    ps = []
    for pos in (0, 37):
        cnt = np.bincount(idx[:, pos], minlength=n)
        ps.append(float(stats.chisquare(cnt).pvalue))
    record("R8", chisq_p=ps)
    assert min(ps) > 0.001


# ============================================================================================ R9 deff sanity
def test_R9_deff_estimator_sanity():
    rng = np.random.default_rng(9)
    n = 20000
    c = np.cumsum(rng.standard_normal(n))
    o = np.concatenate([[0.0], c[:-1]])
    h = np.maximum(o, c) + 0.1
    lo = np.minimum(o, c) - 0.1
    sc = np.ones(n)
    t1 = ax.hit_rate_by_distance(h, lo, c, sc, 1, [0.5], "buy", n_boot=1000, block=2, rng=9)
    t20 = ax.hit_rate_by_distance(h, lo, c, sc, 20, [2.0], "buy", n_boot=1000, rng=10)
    d1, d20 = float(t1.deff.iloc[0]), float(t20.deff.iloc[0])
    record("R9", deff_H1=d1, deff_H20=d20)
    assert 0.8 <= d1 <= 1.25
    assert d20 > 4


# ============================================================================================ R10-R12 small identities
def test_R10_dm_antisymmetry_and_loss_none():
    rng = np.random.default_rng(10)
    e1, e2 = rng.standard_normal(400), rng.standard_normal(400) * 1.1
    for kern in ("bartlett", "uniform"):
        a = ax.diebold_mariano(e1, e2, h=3, kernel=kern)
        b = ax.diebold_mariano(e2, e1, h=3, kernel=kern)
        c = ax.diebold_mariano(e1 ** 2, e2 ** 2, h=3, kernel=kern, loss="none")
        assert abs(a["stat"] + b["stat"]) <= 1e-12 and abs(a["p_value"] - b["p_value"]) <= 1e-12
        assert abs(a["stat"] - c["stat"]) <= 1e-12


def test_R11_dsr_monotone_and_n1():
    sr, T, V = 0.08, 1000, 0.001
    vals = [ax.deflated_sharpe_ratio(sr, T, N, V, -0.5, 5.0)["dsr"] for N in (1, 2, 5, 10, 50, 100, 1000)]
    assert all(a > b for a, b in zip(vals, vals[1:]))
    assert abs(vals[0] - ax.probabilistic_sharpe_ratio(sr, T, -0.5, 5.0, 0.0)) <= 1e-12


def test_R12_wilson_bounds():
    for n in (1, 3, 10, 57, 1000):
        k = np.arange(n + 1)
        lo, hi = ax.wilson_ci(k, np.full(n + 1, n))
        assert np.all(lo >= 0) and np.all(hi <= 1)
        # extra containment check (not in the pre-registered criterion). As first written, with no tolerance,
        # it failed by float rounding only: hi = 0.9999999999999998 at k = n = 57, and lo = 2.2e-19 at
        # k = 0, n = 1000, identical to statsmodels. Tolerance 1e-12 since then (a test bug, reported in R10.3).
        assert np.all(lo <= k / n + 1e-12) and np.all(hi >= k / n - 1e-12)
        assert np.all(np.diff(lo) >= -1e-15)
        lo4, hi4 = ax.wilson_ci(k, np.full(n + 1, n), deff=4.0)
        assert np.all(hi4 - lo4 >= hi - lo - 1e-15)
