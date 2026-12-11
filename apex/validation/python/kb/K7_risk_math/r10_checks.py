"""K7 red-team (R10) checks. POST-HOC: written after reading the K7 results; descriptive; decides nothing.

Run: nice -n 10 $SP/apexvenv/bin/python -I r10_checks.py  -> out/r10_checks.txt

R1  The "unexplained 1m loss" under target-first (T1 H3). k7lib.bracket_trades places target and stop at
    unrounded prices (entry +/- k*ATR) but credits the exit AT that unrounded price. On a tick grid a long target
    therefore triggers only at the next tick above it and a stop only at the next tick below it, while the credit
    is the unrounded level. Under a driftless walk this gives E[gross] = (a*B - b*A)/(A + B) ticks
    (a, b = unrounded target/stop distances in ticks; A, B = the trigger distances), about -0.5(b - a)/(a + b) ticks,
    i.e. about -0.3/b_ticks R at C1. R1 re-runs the 1m C1-C3 coin-flip cells with both levels snapped to the tick
    grid (so the trigger price equals the credited price) and compares gross means.
R2  T1 H4 on BTC 1h: is p01(net R) < -(1 + mean c_R) - 0.10 driven by gaps or by per-trade cost variation?
    (BTC costs are a percentage of price, so c_R varies with S/price.)
R3  T2-C martingale: exact session law and exact 300-session results (lattice dynamic programme), against the
    Monte Carlo in out/t2_mc.txt.
R4  T2-B oracle full Kelly P(MDD >= 50%) within 1,000 trades: independent re-simulation (3 x 20,000 paths).
"""
import math
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402
ax = K.ax

out = []


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)


def bracket_grid(o, h, l, c, atr, k, m, H, side_fn, tick, rule="target_first", t_start=20):
    """k7lib.bracket_trades with entry, target and stop snapped to the tick grid (nearest tick, >= 1 tick).
    Triggers use a quarter-tick tolerance, so a trade AT the level counts as a touch and the credited price equals
    the trigger price. Everything else (timing, gap-at-open fills, same-bar rule, time exit) is unchanged."""
    n = len(c)
    o, h, l, c, atr = (np.asarray(v, float).tolist() for v in (o, h, l, c, atr))
    eps = 0.25 * tick
    rows = []
    t = t_start
    i = 0
    while t + 1 < n:
        a = atr[t]
        if not (a == a) or a <= 0:
            t += 1
            continue
        side = side_fn(i)
        e = round(o[t + 1] / tick) * tick
        S = max(1, round(m * a / tick)) * tick
        D = max(1, round(k * a / tick)) * tick
        tgt, stp = (e + D, e - S) if side > 0 else (e - D, e + S)
        end = min(n - 1, t + H)
        if end <= t:
            break
        ex = None
        for j in range(t + 1, end + 1):
            oj, hj, lj = o[j], h[j], l[j]
            if j > t + 1:
                if side > 0:
                    if oj <= stp + eps:
                        ex, reason, te = oj, "S", j
                        break
                    if oj >= tgt - eps:
                        ex, reason, te = oj, "T", j
                        break
                else:
                    if oj >= stp - eps:
                        ex, reason, te = oj, "S", j
                        break
                    if oj <= tgt + eps:
                        ex, reason, te = oj, "T", j
                        break
            if side > 0:
                hit_s, hit_t = lj <= stp + eps, hj >= tgt - eps
            else:
                hit_s, hit_t = hj >= stp - eps, lj <= tgt + eps
            if hit_s and hit_t:
                ex, reason, te = (stp, "S", j) if rule == "stop_first" else (tgt, "T", j)
                break
            if hit_s:
                ex, reason, te = stp, "S", j
                break
            if hit_t:
                ex, reason, te = tgt, "T", j
                break
        if ex is None:
            ex, reason, te = c[end], "time", end
        rows.append((t, te, side, e, ex, S, reason))
        i += 1
        t = te
    return pd.DataFrame(rows, columns=["t_dec", "t_exit", "side", "entry", "exit", "S", "reason"])


t0 = time.time()
SIDES = np.random.default_rng(7).choice([-1, 1], size=3_000_000)      # the T1 coin sequence
coin = lambda i: int(SIDES[i])                                          # noqa: E731
CONFIGS = {"C1": (0.25, 1.0), "C2": (0.5, 1.5), "C3": (0.5, 1.0)}
t1 = pd.read_csv(os.path.join(K.OUT, "t1_cells.csv"))

# ------------------------------------------------------------------------------------------------------- R1
P("== R1 (POST-HOC): 1m coin-flip brackets, unrounded levels (T1) vs levels on the tick grid ==")
P("   gross mean R [stationary-bootstrap 95% CI, block 10, 2,000 resamples]; T1 rows are reproduced first")
R1 = [("NQL-1m", "NQL", "NQ"), ("NQ-1m", "NQ", "NQ"), ("ES-1m", "ES", "ES"), ("YM-1m", "YM", "YM"),
      ("RTY-1m", "RTY", "RTY"), ("CL-1m", "CL", "CL"), ("GC-1m", "GC", "GC")]
r1rows = []
for label, did, sp in R1:
    df = K.load(did, "1m")
    o, h, l, c = (df[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    atr = K.wilder_atr(h, l, c, 14)
    tick = ax.SPECS[sp].tick_size
    px = np.concatenate([o, h, l, c])
    off = np.abs(px / tick - np.round(px / tick))
    a_t = np.nanmedian(atr[20:]) / tick
    P(f"\n{label}: {len(df)} bars; tick {tick}; OHLC off the tick grid (> 1e-6 tick): {np.mean(off > 1e-6):.2e}; "
      f"median ATR14 {a_t:.1f} ticks  ({time.time()-t0:.0f}s)")
    for cfg, (k, m) in CONFIGS.items():
        tr = K.bracket_trades(o, h, l, c, atr, k, m, 60, coin, rule="target_first")
        g = (tr.side * (tr.exit - tr.entry) / tr.S).to_numpy()
        ref = t1[(t1.ds == label) & (t1.cfg == cfg) & (t1.dir == "coin") & (t1.rule == "target_first")
                 & (t1.cost == "base") & (t1.part == "all")].iloc[0]
        same = len(g) == int(ref.net_n) and abs(g.mean() - ref.gross_mean) < 1e-12
        # driftless-walk prediction for the unrounded simulator, per trade, in R
        a_tk = (k * tr.S / m) / tick
        b_tk = tr.S / tick
        A, B = np.ceil(a_tk - 1e-9), np.ceil(b_tk - 1e-9)
        pred = float(np.mean((a_tk * B - b_tk * A) / (A + B) / b_tk))
        res = {}
        for rule in ("target_first", "stop_first"):
            tg = bracket_grid(o, h, l, c, atr, k, m, 60, coin, tick, rule=rule)
            x = (tg.side * (tg.exit - tg.entry) / tg.S).to_numpy()
            lo, hi = K.fast_stationary_mean_ci(x, 10.0, 2000, seed=1)
            res[rule] = (len(x), float(x.mean()), lo, hi)
        n_tf, m_tf, lo_tf, hi_tf = res["target_first"]
        n_sf, m_sf, lo_sf, hi_sf = res["stop_first"]
        P(f"  {cfg}: T1 target-first {ref.gross_mean:+.4f} [{ref.gross_lo:+.4f},{ref.gross_hi:+.4f}] (reproduced: {same}); "
          f"walk prediction of the rounding bias {pred:+.4f} | GRID target-first n={n_tf} {m_tf:+.4f} "
          f"[{lo_tf:+.4f},{hi_tf:+.4f}] | GRID stop-first {m_sf:+.4f} [{lo_sf:+.4f},{hi_sf:+.4f}]")
        r1rows.append({"ds": label, "cfg": cfg, "t1_tf": ref.gross_mean, "t1_tf_hi": ref.gross_hi, "pred_bias": pred,
                       "grid_tf": m_tf, "grid_tf_lo": lo_tf, "grid_tf_hi": hi_tf, "grid_sf": m_sf, "grid_sf_hi": hi_sf})
r1 = pd.DataFrame(r1rows)
P(f"\nR1 summary: T1 target-first gross CI entirely < 0 in {int((r1.t1_tf_hi < 0).sum())}/{len(r1)} 1m cells; "
  f"on the grid {int((r1.grid_tf_hi < 0).sum())}/{len(r1)}; grid target-first CI entirely > 0 in "
  f"{int((r1.grid_tf_lo > 0).sum())}/{len(r1)}; corr(predicted bias, T1 target-first mean) "
  f"{np.corrcoef(r1.pred_bias, r1.t1_tf)[0, 1]:+.3f}; mean shift grid - T1 {np.mean(r1.grid_tf - r1.t1_tf):+.4f} R")
P(f"R1 grid stop-first gross CI upper < 0 in {int((r1.grid_sf_hi < 0).sum())}/{len(r1)} cells")

# ------------------------------------------------------------------------------------------------------- R2
P("\n== R2 (POST-HOC): 1h coin-flip stop-first BASE cells: net p01 vs gross p01 and per-trade cost spread ==")
for label, did, sp, start in [("NQL-1h", "NQL", "NQ", None), ("NQ-1h", "NQ", "NQ", None), ("ES-1h", "ES", "ES", None),
                              ("CL-1h", "CL", "CL", None), ("BTC-1h", "BTC", "BTC", "2015-01-01")]:
    df = K.load(did, "1h", start=start)
    o, h, l, c = (df[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    atr = K.wilder_atr(h, l, c, 14)
    for cfg, (k, m) in {**CONFIGS, "C4": (1.0, 1.0), "C5": (2.0, 1.0)}.items():
        tr = K.add_costs(K.bracket_trades(o, h, l, c, atr, k, m, 24, coin, rule="stop_first"), ax.SPECS[sp])
        cr = tr.cost_R.to_numpy()
        thr = -(1 + cr.mean()) - 0.10
        net_p01 = float(np.quantile(tr.net_R, 0.01))
        alt = tr.gross_R.to_numpy() - cr.mean()
        P(f"{label} {cfg}: n {len(tr)}; net p01 {net_p01:+.3f} vs threshold {thr:+.3f} -> H4 cell {net_p01 < thr}; "
          f"gross p01 {np.quantile(tr.gross_R, 0.01):+.3f}; share gross R < -1.10: {np.mean(tr.gross_R < -1.10):.4f}; "
          f"c_R mean {cr.mean():.3f} p50 {np.median(cr):.3f} p99 {np.quantile(cr, 0.99):.3f} max {cr.max():.3f}; "
          f"net p01 with c_R fixed at its mean {np.quantile(alt, 0.01):+.3f} -> {np.quantile(alt, 0.01) < thr}")

# ------------------------------------------------------------------------------------------------------- R3
P("\n== R3: T2-C martingale, exact ==")
base = 0.005
units = np.array([19, 17, 13, 5, -11, -43, -107, -2667])   # session P&L in units of 0.05 * base (j = 0..6, cap)
prob = np.array([0.5 ** (j + 1) for j in range(7)] + [0.5 ** 7])
u = 0.05 * base
vals = units * u
P(f"session law: P&L / base = {[round(v / base, 2) for v in vals]}, probs {[round(p, 6) for p in prob]} "
  f"(sum {prob.sum():.6f})")
P(f"P(session P&L > 0) = {prob[units > 0].sum():.6f}; P(cap) = {prob[-1]:.6f}; mean = {np.dot(prob, vals):+.6f} E0 "
  f"(= {np.dot(prob, vals) / base:+.3f} x base); loss at cap {vals[-1]:+.4f} E0")
# exact 300-session distribution of the sum (lattice convolution), with and without absorption at equity <= 0.5
S = 300


def sessions_exact(probs):
    """Exact distribution of the 300-session sum on the lattice, with absorption at equity <= 0.5."""
    lo_u, hi_u = units.min() * S, units.max() * S
    off = -lo_u
    dist = np.zeros(hi_u - lo_u + 1)
    dist[off] = 1.0
    alive = dist.copy()
    barrier = int(round(-0.5 / u))             # equity 1 + s*u <= 0.5  <=>  s <= -2000
    hit = 0.0
    for _ in range(S):
        nd = np.zeros_like(dist)
        na = np.zeros_like(alive)
        for du, p in zip(units, probs):
            if du >= 0:
                nd[du:] += p * dist[:len(dist) - du]
                na[du:] += p * alive[:len(alive) - du]
            else:
                nd[:du] += p * dist[-du:]
                na[:du] += p * alive[-du:]
        dist = nd
        idx_b = np.arange(len(na)) - off <= barrier
        hit += na[idx_b].sum()
        na[idx_b] = 0.0
        alive = na
    s_vals = np.arange(len(dist)) - off
    med = s_vals[np.searchsorted(np.cumsum(dist), 0.5)]
    return hit, dist[s_vals < 0].sum(), 1 + med * u, dist.sum()


hit, pl, md, mass = sessions_exact(prob)
P(f"over {S} sessions (fixed base 0.005 E0): P(any session-end equity <= 0.5) = {hit:.4f}; "
  f"P(final < 1) = {pl:.4f}; median final = {md:.4f}; mass {mass:.6f}")
P("   (out/t2_mc.txt Monte Carlo: 0.9373, mean -0.00212 (se 0.00014), cap share 0.0084; 0.675 / 0.717 / 0.645)")
# the T2-C Monte Carlo pool (same seed and draw order as t2_mc.py): its outcome frequencies, then the same exact
# computation with those frequencies, to show where the Monte Carlo differs from the exact law
rngm = np.random.default_rng(99)
Lm = rngm.random((200000, 7)) < 0.5
fw = np.where((~Lm).any(1), np.argmax(~Lm, axis=1), 7)
freq = np.bincount(fw, minlength=8) / 200000
hit2, pl2, md2, _ = sessions_exact(freq)
P(f"T2-C pool frequencies {np.round(freq, 5).tolist()} (cap {freq[-1]:.5f} vs exact {prob[-1]:.5f}, "
  f"{(freq[-1] - prob[-1]) / math.sqrt(prob[-1] * (1 - prob[-1]) / 200000):+.1f} binomial SE); "
  f"exact 300-session values with the pool frequencies: {hit2:.4f} / {pl2:.4f} / {md2:.4f}")

# ------------------------------------------------------------------------------------------------------- R4
P("\n== R4: oracle full Kelly (p 0.55, b 1, f 0.10), 1,000 trades: P(MDD >= 50%) ==")
rr = np.random.default_rng(123)
for rep in range(3):
    W = rr.random((20000, 1000)) < 0.55
    cum = np.cumsum(np.where(W, math.log1p(0.1), math.log1p(-0.1)), axis=1)
    dd = K.max_dd_abs(cum)
    P(f"rep {rep}: P(MDD >= 50%) {np.mean(dd >= math.log(2)):.5f}; smallest MDD on any path {1 - math.exp(-dd.min()):.3f}")

P(f"\nrun time {time.time()-t0:.0f}s")
open(os.path.join(K.OUT, "r10_checks.txt"), "w").write("\n".join(out) + "\n")
