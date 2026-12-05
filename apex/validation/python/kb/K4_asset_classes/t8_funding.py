"""T8: Binance BTCUSDT perpetual funding (PREREG T8, P8.1, P8.2)."""
import numpy as np
import pandas as pd
from k4lib import ad, block_boot_ratio, write

f = ad.load_aux("BTCUSDT_FUNDING").sort_values("time").drop_duplicates("time").reset_index(drop=True)
f["ts"] = pd.to_datetime(f.time, unit="ms", utc=True)
lines = [f"T8 funding: n={len(f)} settlements {f.ts.min()} .. {f.ts.max()}"]
dt = f.time.diff() / 3_600_000.0
lines.append("Settlement interval (hours) counts: " + ", ".join(f"{k:.2f}h:{v}" for k, v in dt.round(2).value_counts().head(8).items()))
lines.append("Settlement hour-of-day (UTC) counts: " + ", ".join(f"{k}:{v}" for k, v in f.ts.dt.hour.value_counts().sort_index().items()))
bp = f.funding_rate * 1e4
q = bp.quantile([0.001, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 0.999])
lines.append("Funding per settlement (bp) quantiles: " + ", ".join(f"p{100*k:g}:{v:.3f}" for k, v in q.items()))
ex = float((np.abs(f.funding_rate - 1e-4) < 1e-9).mean())
lines.append(f"P8.1 share exactly +1.00 bp: {ex:.1%} (need >= 30%): {'PASS' if ex >= 0.30 else 'FAIL'}")
lines.append(f"Share negative: {(f.funding_rate < 0).mean():.1%}; share > +1 bp: {(f.funding_rate > 1e-4 + 1e-9).mean():.1%}")
f["y"] = f.ts.dt.year
yr = f.groupby("y").funding_rate.agg(n="size", mean_bp=lambda x: x.mean() * 1e4, ann_simple_pct=lambda x: x.mean() * 3 * 365 * 100,
                                     share_1bp=lambda x: (np.abs(x - 1e-4) < 1e-9).mean(), max_bp=lambda x: x.max() * 1e4,
                                     min_bp=lambda x: x.min() * 1e4)
lines.append("By year (simple annualisation assumes 3 settlements/day):")
lines.append(yr.round(3).to_string())
top = f.reindex(f.funding_rate.abs().sort_values(ascending=False).index[:10])
lines.append("Top 10 |funding| settlements: " + "; ".join(f"{r.ts:%Y-%m-%d %H:%M} {r.funding_rate*1e4:+.2f}bp" for r in top.itertuples()))

# P8.2: spike -> next-24h BTC (Bitstamp) range, second half
btc = ad.load("BTC", "1h", clean=True, start="2019-08-01")
bt = btc.set_index("time")
times = btc.time.to_numpy()
hi, lo, cl = btc.high.to_numpy(), btc.low.to_numpy(), btc.close.to_numpy()


def fwd_range(t0):
    i0 = np.searchsorted(times, t0)          # first 1h bar opening at/after settlement
    i1 = i0 + 24
    if i1 > len(times) or i0 == 0:
        return np.nan
    return (hi[i0:i1].max() - lo[i0:i1].min()) / cl[i0 - 1]


f["fr24"] = [fwd_range(t) for t in f.time]
f = f.dropna(subset=["fr24"]).reset_index(drop=True)
n = len(f)
h1, h2 = f.iloc[: n // 2], f.iloc[n // 2:]
thr = h1.funding_rate.abs().quantile(0.99)
spk = (h2.funding_rate.abs() >= thr).to_numpy()
a = h2.fr24.to_numpy()
if spk.sum() == 0:
    lines.append(f"\nP8.2 threshold |f| >= {thr*1e4:.3f} bp (first-half p99, first half {h1.ts.min():%Y-%m}..{h1.ts.max():%Y-%m}); "
                 f"second half {h2.ts.min():%Y-%m}..{h2.ts.max():%Y-%m}: spikes n=0 of {len(a)} -> NOT EVALUABLE "
                 f"(second-half max |f| = {h2.funding_rate.abs().max()*1e4:.3f} bp; the funding distribution changed)")
else:
    ratio = a[spk].mean() / a.mean()
    rng = np.random.default_rng(11)
    B, blk = 2000, 21
    rs = []
    for _ in range(B):
        st = rng.integers(0, len(a) - blk, int(np.ceil(len(a) / blk)))
        ii = (st[:, None] + np.arange(blk)).ravel()[: len(a)]
        s_ = spk[ii]
        if s_.sum() == 0:
            continue
        rs.append(a[ii][s_].mean() / a[ii].mean())
    lo95, hi95 = np.percentile(rs, [2.5, 97.5])
    lines.append(f"\nP8.2 spikes n={int(spk.sum())}: ratio {ratio:.3f} CI [{lo95:.3f},{hi95:.3f}]: {'PASS' if (ratio > 1.2 and lo95 > 1) else 'FAIL'}")

# POST-HOC (deviation): causal spike definition = |f| >= trailing-365-day p99 of |f| (strictly earlier settlements),
# evaluated on the second half; block bootstrap as pre-registered.
af = f.funding_rate.abs()
trail = af.shift(1).rolling(3 * 365, min_periods=3 * 180).quantile(0.99)
sp2 = (af >= trail).to_numpy()[n // 2:]
a2 = f.fr24.to_numpy()[n // 2:]
if sp2.sum():
    r2 = a2[sp2].mean() / a2.mean()
    rng = np.random.default_rng(12)
    rs = []
    for _ in range(2000):
        st = rng.integers(0, len(a2) - 21, int(np.ceil(len(a2) / 21)))
        ii = (st[:, None] + np.arange(21)).ravel()[: len(a2)]
        if sp2[ii].sum():
            rs.append(a2[ii][sp2[ii]].mean() / a2[ii].mean())
    l2, u2 = np.percentile(rs, [2.5, 97.5])
    lines.append(f"POST-HOC causal trailing-p99 spikes (second half): n={int(sp2.sum())}, next-24h range ratio {r2:.3f} "
                 f"[{l2:.3f}, {u2:.3f}]; pos n={int((sp2 & (f.funding_rate.to_numpy()[n//2:] > 0)).sum())}, "
                 f"neg n={int((sp2 & (f.funding_rate.to_numpy()[n//2:] < 0)).sum())}")
    sp1 = (af >= trail).to_numpy()[: n // 2]
    a1 = f.fr24.to_numpy()[: n // 2]
    lines.append(f"POST-HOC same definition, first half: n={int(sp1.sum())}, ratio {a1[sp1].mean()/a1.mean():.3f}")
# secondary (exploratory): positive vs negative spikes, and same test using the second half's own p95
lines.append(f"  exploratory: first-half spike ratio (in-sample) = {h1.fr24[h1.funding_rate.abs() >= thr].mean()/h1.fr24.mean():.3f}")
# funding cost of carry for a 1-day hold at typical vs spike
lines.append(f"\nCarry for holding a long perp 24 h (3 settlements): median {3*np.median(bp):.2f} bp, p99 {3*bp.quantile(.99):.2f} bp, max-day sum "
             f"{f.set_index('ts').funding_rate.resample('1D').sum().max()*1e4:.2f} bp")
write("t8_funding.txt", "\n".join(lines))
