"""T4: correlation stability by regime (S4, 1h). See PREREG.md T4.
Run: python -I t4_corr.py > out/t4_corr.txt

Implementation notes (fixed before the first outcome run of this script):
- 1h return r_t = ln(C_t / C_{t-1h}) only when the previous bar opened exactly 3,600,000 ms earlier; a pair uses the
  hours where both series have such a return (inner join on bar-open time).
- Regime of a bar = regime of its NY calendar date, from information known at the prior NY date's close:
  R-VIX: VIX close of the last VIX trading date strictly before the bar's NY date, vs terciles of VIX closes
  1990-01-02..2025-03-20. R-RV: daily ES RV = sum of squared ES 1h returns with that NY date; RV20(d) = sum of RV over
  the 20 previous NY dates with ES data; HIGH if RV20(d) > median of RV20 over the 60 previous such dates (strictly
  earlier, so known at the prior close); the first 80 ES dates are burn-in (no regime).
- Bootstrap: resample NY dates with replacement within each regime (day blocks), B = 1000.
- Forbes-Rigobon: delta = var_ES(HIGH) / var_ES(LOW) - 1 (the ES leg of the pair); rho* = rho / sqrt(1 + delta (1 - rho^2)).
  For pairs without ES the first-named leg is the source market (SI-CL, SI-BTC, CL-BTC, GC-ZN, GC-6E).
- H4b p-value per pair = max of the three regime Fisher-z two-sided p-values (intersection-union test); Holm over pairs.
- H4c paired bootstrap over blocks (iid, B = 2000); one-sided p = share of bootstrap mean differences >= 0.
"""
import os
import sys

import zlib

import numpy as np
import pandas as pd
from scipy import stats

from k5lib import OUT, fmt, load_1h

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import apexdata as ad  # noqa: E402
import apexstats as st  # noqa: E402

START, END = "2025-03-21", "2026-04-15"
SYMS = ["ES", "NQ", "MYM", "M2K", "SI", "CL", "BTC", "GC", "ZN", "6E"]
EQ = [("ES", "NQ"), ("ES", "MYM"), ("ES", "M2K")]
XA = [("ES", "SI"), ("ES", "CL"), ("ES", "BTC"), ("SI", "CL"), ("SI", "BTC"), ("CL", "BTC")]
SHORT = [("ES", "GC"), ("ES", "ZN"), ("GC", "ZN"), ("ES", "6E"), ("GC", "6E")]
B = 1000
W = 120


def returns(sym):
    h = load_1h(sym, START, END)
    t = h["time"].to_numpy(np.int64)
    c = h["close"].astype(float).to_numpy()
    r = np.full(len(h), np.nan)
    ok = np.r_[False, np.diff(t) == 3_600_000]
    r[1:] = np.log(c[1:] / c[:-1])
    r[~ok] = np.nan
    s = pd.Series(r, index=t, name=sym).dropna()
    return s


def regimes(es):
    """Return dict NY-date -> (vix_regime, rv_regime)."""
    v = ad.load("VIX", "1D")
    v["d"] = pd.to_datetime(v.ts.dt.tz_convert("America/New_York").dt.date)
    hist = v[(v.d >= "1990-01-02") & (v.d <= "2025-03-20")].close.astype(float)
    q1, q2 = np.percentile(hist, [100 / 3, 200 / 3])
    v = v.sort_values("d")
    # ES daily RV by NY date
    t = pd.to_datetime(es.index, unit="ms", utc=True).tz_convert("America/New_York")
    rv = pd.Series(es.values ** 2, index=pd.to_datetime(t.date)).groupby(level=0).sum()
    rv20 = rv.rolling(20).sum().shift(1)          # previous 20 ES dates (known at prior close)
    med60 = rv20.rolling(60).median().shift(1)    # previous 60 RV20 values
    rv_reg = pd.Series(np.where(rv20 > med60, "HIGH", "LOW"), index=rv.index)
    rv_reg[np.arange(len(rv)) < 80] = None
    rv_reg[med60.isna() | rv20.isna()] = None
    return v[["d", "close"]].rename(columns={"close": "vix"}), (q1, q2), rv_reg


def vix_regime_for(dates, v, q):
    vd = v.d.to_numpy()
    vc = v.vix.astype(float).to_numpy()
    out = []
    for d in dates:
        i = np.searchsorted(vd, np.datetime64(d), side="left") - 1   # strictly before d
        if i < 0:
            out.append(None)
            continue
        x = vc[i]
        out.append("LOW" if x <= q[0] else ("MID" if x <= q[1] else "HIGH"))
    return np.array(out, dtype=object)


def corr(x, y):
    if len(x) < 10:
        return np.nan
    return np.corrcoef(x, y)[0, 1]


def boot_by_day(df, fn, B=B, seed=0):
    """df has column 'd'; fn(sub_df) -> scalar. Resample days."""
    days = df.d.unique()
    groups = {d: g for d, g in df.groupby("d")}
    rng = np.random.default_rng(seed)
    vals = np.empty(B)
    for b in range(B):
        pick = rng.choice(days, len(days), replace=True)
        sub = pd.concat([groups[d] for d in pick], ignore_index=True)
        vals[b] = fn(sub)
    return vals


def fr_adjust(rho, delta):
    return rho / np.sqrt(1 + delta * (1 - rho ** 2))


def main():
    R = {s: returns(s) for s in SYMS}
    for s in SYMS:
        t = pd.to_datetime(R[s].index, unit="ms", utc=True)
        print(f"  {s}: {len(R[s])} aligned-1h returns {t.min()} .. {t.max()}")
    v, q, rv_reg = regimes(R["ES"])
    print(f"VIX terciles 1990-01-02..2025-03-20: {q[0]:.2f}, {q[1]:.2f}")
    rows = []
    h4a, h4b, h4c = [], [], []

    def pair_df(a, b):
        j = pd.concat([R[a], R[b]], axis=1, join="inner").dropna()
        t = pd.to_datetime(j.index, unit="ms", utc=True).tz_convert("America/New_York")
        j["d"] = pd.to_datetime(t.date)
        j["vix"] = vix_regime_for(j["d"].to_numpy(), v, q)
        j["rv"] = rv_reg.reindex(j["d"]).to_numpy()
        return j

    print("\n=== Pooled correlation by regime (day-bootstrap 95% CI)")
    for fam, pairs in [("EQ", EQ), ("XA", XA), ("SHORT", SHORT)]:
        for a, b in pairs:
            j = pair_df(a, b)
            res = dict(pair=f"{a}-{b}", family=fam, n=len(j), days=j.d.nunique(),
                       start=str(j.d.min().date()), end=str(j.d.max().date()))
            res["rho_all"] = corr(j[a], j[b])
            line = f"  {a}-{b:<4} n={len(j):5d} days={j.d.nunique():3d} {res['start']}..{res['end']} rho_all={fmt(res['rho_all'])}"
            zps = {}
            for reg in ["LOW", "MID", "HIGH"]:
                s = j[j.vix == reg]
                r_ = corr(s[a], s[b])
                if len(s) >= 30:
                    bs = boot_by_day(s, lambda u: corr(u[a].to_numpy(), u[b].to_numpy()), seed=zlib.crc32(f'{a}{b}{reg}'.encode()))
                    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
                    # Fisher z p-value with day-cluster-adjusted SE from bootstrap of z
                    zb = np.arctanh(np.clip(bs, -0.9999, 0.9999))
                    se = np.nanstd(zb)
                    p = 2 * stats.norm.sf(abs(np.arctanh(r_)) / se) if se > 0 else np.nan
                else:
                    lo = hi = p = np.nan
                zps[reg] = p
                res[f"rho_{reg}"], res[f"lo_{reg}"], res[f"hi_{reg}"], res[f"n_{reg}"], res[f"p_{reg}"] = r_, lo, hi, len(s), p
                line += f" | VIX-{reg} {fmt(r_)} [{fmt(lo)}, {fmt(hi)}] n={len(s)}"
            for reg in ["LOW", "HIGH"]:
                s = j[j.rv == reg]
                res[f"rhoRV_{reg}"] = corr(s[a], s[b])
                res[f"nRV_{reg}"] = len(s)
            line += f" | RV-LOW {fmt(res['rhoRV_LOW'])} (n={res['nRV_LOW']}) RV-HIGH {fmt(res['rhoRV_HIGH'])} (n={res['nRV_HIGH']})"
            print(line)

            # H4a (equity block): raw diff and FR-adjusted diff, VIX HIGH vs LOW
            if fam in ("EQ",) or True:
                sh, sl = j[j.vix == "HIGH"], j[j.vix == "LOW"]
                if len(sh) >= 30 and len(sl) >= 30:
                    def stat_raw(u_h, u_l):
                        return corr(u_h[a].to_numpy(), u_h[b].to_numpy()) - corr(u_l[a].to_numpy(), u_l[b].to_numpy())

                    def stat_fr(u_h, u_l):
                        delta = np.var(u_h[a].to_numpy()) / np.var(u_l[a].to_numpy()) - 1
                        rh = corr(u_h[a].to_numpy(), u_h[b].to_numpy())
                        return fr_adjust(rh, delta) - corr(u_l[a].to_numpy(), u_l[b].to_numpy())
                    dh, dl = sh.d.unique(), sl.d.unique()
                    gh = {d: g for d, g in sh.groupby("d")}
                    gl = {d: g for d, g in sl.groupby("d")}
                    rng = np.random.default_rng(zlib.crc32(f'{a}{b}H4a'.encode()))
                    raw_b, fr_b = np.empty(B), np.empty(B)
                    for bb in range(B):
                        uh = pd.concat([gh[d] for d in rng.choice(dh, len(dh))], ignore_index=True)
                        ul = pd.concat([gl[d] for d in rng.choice(dl, len(dl))], ignore_index=True)
                        raw_b[bb], fr_b[bb] = stat_raw(uh, ul), stat_fr(uh, ul)
                    delta = np.var(sh[a]) / np.var(sl[a]) - 1
                    raw = stat_raw(sh, sl)
                    frd = stat_fr(sh, sl)
                    res.update(delta=delta, d_raw=raw, d_raw_lo=np.percentile(raw_b, 2.5), d_raw_hi=np.percentile(raw_b, 97.5),
                               d_fr=frd, d_fr_lo=np.percentile(fr_b, 2.5), d_fr_hi=np.percentile(fr_b, 97.5),
                               p_raw=(np.sum(raw_b <= 0) + 1) / (B + 1))
                    print(f"        HIGH-LOW: delta(var {a})={fmt(delta)}; raw diff {fmt(raw, 3)} [{fmt(res['d_raw_lo'], 3)}, {fmt(res['d_raw_hi'], 3)}];"
                          f" FR-adjusted diff {fmt(frd, 3)} [{fmt(res['d_fr_lo'], 3)}, {fmt(res['d_fr_hi'], 3)}]")
                    if fam == "EQ":
                        h4a.append((f"{a}-{b}", res["p_raw"], res["d_raw_lo"] > 0, res["d_fr_lo"] <= 0 <= res["d_fr_hi"]))
            if fam == "XA":
                same = all(np.isfinite(res[f"lo_{r}"]) for r in ["LOW", "MID", "HIGH"]) and (
                    all(res[f"lo_{r}"] > 0 for r in ["LOW", "MID", "HIGH"]) or all(res[f"hi_{r}"] < 0 for r in ["LOW", "MID", "HIGH"]))
                h4b.append((f"{a}-{b}", max(zps.values()), same))

            # H4c forecastability of block correlations (all regimes, chronological)
            x, y = j[a].to_numpy(), j[b].to_numpy()
            nb = len(x) // W
            if nb >= 14:
                z = np.array([np.arctanh(np.clip(corr(x[i * W:(i + 1) * W], y[i * W:(i + 1) * W]), -0.9999, 0.9999)) for i in range(nb)])
                lp, le, l0 = [], [], []
                for bi in range(10, nb):
                    lp.append((z[bi] - z[bi - 1]) ** 2)
                    le.append((z[bi] - z[:bi].mean()) ** 2)
                    l0.append(z[bi] ** 2)
                dlt = np.array(lp) - np.array(le)
                rng = np.random.default_rng(5)
                bm = np.array([dlt[rng.integers(0, len(dlt), len(dlt))].mean() for _ in range(2000)])
                lo, hi = np.percentile(bm, [2.5, 97.5])
                pval = (np.sum(bm >= 0) + 1) / (len(bm) + 1)
                noise = (1 / (W - 3)) / np.var(z, ddof=1)
                res.update(h4c_blocks=nb, h4c_mse_persist=np.mean(lp), h4c_mse_expmean=np.mean(le), h4c_mse_zero=np.mean(l0),
                           h4c_diff=dlt.mean(), h4c_lo=lo, h4c_hi=hi, h4c_p=pval, noise_share=noise,
                           z_sd=np.std(z, ddof=1), rho_blk_min=np.tanh(z.min()), rho_blk_max=np.tanh(z.max()))
                print(f"        blocks W={W}: nb={nb}, block rho range [{fmt(np.tanh(z.min()))}, {fmt(np.tanh(z.max()))}], sd(z)={fmt(np.std(z, ddof=1), 3)},"
                      f" noise share N={fmt(noise)}; MSE persistence {fmt(np.mean(lp), 4)} vs expanding mean {fmt(np.mean(le), 4)} vs zero {fmt(np.mean(l0), 4)};"
                      f" diff {fmt(dlt.mean(), 4)} [{fmt(lo, 4)}, {fmt(hi, 4)}]")
                if fam in ("EQ", "XA"):
                    h4c.append((f"{a}-{b}", pval, hi < 0))
            rows.append(res)
    pd.DataFrame(rows).to_csv(f"{OUT}/t4_corr.csv", index=False)

    print("\n=== H4a (equity block): raw HIGH-LOW CI > 0 AND FR-adjusted CI contains 0 -> 'volatility-induced'. Holm on raw one-sided p.")
    rej, padj = st.holm([p for _, p, _, _ in h4a])
    for (lab, p, rawpos, frzero), pa, rj in zip(h4a, padj, rej):
        print(f"  {lab}: raw diff CI>0 {rawpos} (p={p:.4f}, Holm {pa:.4f}); FR CI contains 0 {frzero} -> "
              f"{'SUPPORTS volatility-induced' if (rawpos and rj and frzero) else ('raw rise not significant' if not (rawpos and rj) else 'rise survives FR adjustment')}")
    print("\n=== H4b (cross-asset): stable sign if pooled rho CIs exclude 0 with the same sign in all three VIX regimes (IUT p, Holm)")
    rej, padj = st.holm([p for _, p, _ in h4b])
    for (lab, p, same), pa, rj in zip(h4b, padj, rej):
        print(f"  {lab}: CI rule {'stable' if same else 'unstable/insignificant'}; IUT p={p:.2e}, Holm {pa:.2e} -> {'STABLE SIGN' if (same and rj) else 'unstable or insignificant'}")
    print("\n=== H4c: persistence beats expanding mean? (paired bootstrap CI of mean loss difference < 0; Holm on one-sided p)")
    rej, padj = st.holm([p for _, p, _ in h4c])
    nwin = 0
    for (lab, p, win), pa, rj in zip(h4c, padj, rej):
        w = win and rj
        nwin += w
        print(f"  {lab}: p={p:.4f} Holm {pa:.4f} -> {'persistence WINS' if w else 'persistence does not beat expanding mean'}")
    print(f"  persistence wins on {nwin} of {len(h4c)} pairs (prediction: not on most pairs)")


if __name__ == "__main__":
    main()
