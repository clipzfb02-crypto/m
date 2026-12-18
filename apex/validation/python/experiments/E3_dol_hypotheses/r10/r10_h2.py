# R10: independent re-implementation of E3 H2 (sweep -> reversal race), classes W and R3, penetration = 1 tick.
# Own levels (PD/PW/SES/SW), own event logic, own exact-distance Monte Carlo baseline (no grid). Without e3lib.
# Robustness added by R10: roll-contaminated windows excluded; 50/50 second split.
import math
import numpy as np, pandas as pd
import r10lib as R

OUT = R.OUT
HR = 60
RANK = {"PW": 3, "PD": 2, "SES": 1, "SW": 0}


from r10levels import levels, first_pass   # (moved verbatim to r10levels.py; shared with r10_features.py)


rows = []
for tf, names in (("1h", ["NQ", "ES", "YM", "RTY", "CL", "BTC"]), ("5m", ["NQL", "NQ", "ES", "YM", "RTY", "CL"])):
    for nm in names:
        df = R.load(nm, tf)
        h, l, c, atr, seg, day = df.high.values, df.low.values, df.close.values, df.atr.values, df.seg.values, df.day.values
        n = len(df); nd = day.max() + 1
        L = levels(df)
        A_, S_, P_, ST_ = L.avail.values, L.side.values, L.price.values, L.stop.values
        tr = L[L.end < L.exp].copy()
        tr["rank"] = tr.kind.map(RANK)
        ev = tr.sort_values(["end", "side", "rank"], ascending=[True, True, False]).drop_duplicates(["end", "side"])
        fb = np.r_[0, np.flatnonzero(np.diff(day)) + 1]
        bpd = n / nd
        emb = int(HR + (math.ceil(HR / bpd) + 1) * bpd)
        bad = R.roll_bad_mask(df, nm, tf)
        surf = {}
        for frac in (0.6, 0.5):
            ob = fb[int(nd * frac)]
            rng = np.random.default_rng(77)
            cand = np.arange(200, ob - HR - 1)
            surf[frac] = (ob, R.MC(df, np.sort(rng.choice(cand, size=min(3000, len(cand)), replace=False)), HR, R.TICK[nm]))
        win = 2600 if tf == "5m" else 600
        for t, s, P in zip(ev.end.values, ev.side.values, ev.price.values):
            if t + 4 >= n:
                continue
            decs = {"W": t}
            for j in range(t, t + 4):
                if seg[j] != seg[t]:
                    break
                if (c[j] <= P) if s > 0 else (c[j] >= P):
                    decs["R3"] = j
                    break
            for cls, d in decs.items():
                ext = h[t:d + 1].max() if s > 0 else l[t:d + 1].min()
                i0, i1 = np.searchsorted(A_, d - win), np.searchsorted(A_, d, side="right")
                sl = slice(i0, i1)
                ok = (ST_[sl] > d) & (S_[sl] == -s)
                dist = (s * (c[d] - P_[sl])) / atr[d]
                ok &= (dist >= 0.25) & (dist <= 8)
                if not ok.any():
                    continue
                q = np.flatnonzero(ok)[np.argmin(dist[ok])]
                tgt, d_opp = P_[sl][q], dist[q]
                d_ext = abs(ext - c[d]) / atr[d]
                r = first_pass(h, l, seg, d, ext, tgt, HR) if s > 0 else first_pass(h, l, seg, d, tgt, ext, HR)
                if r == -9:
                    continue
                rev = {(-1, 1): 1, (1, 1): 0, (1, -1): 1, (-1, -1): 0}.get((r, s), np.nan)
                rec = dict(ds=nm, tf=tf, cls=cls, t=t, d=d, side=s, day=day[d], race=r, rev=rev, d_opp=d_opp, d_ext=d_ext,
                           roll_bad=bool(bad[t:min(n, d + HR + 1)].any()))
                for frac, (ob, S) in surf.items():
                    tag = f"{int(frac * 100)}"
                    if s > 0:
                        pu, _ = S.race(d_ext, d_opp)
                        prev = 1 - pu
                    else:
                        pu, _ = S.race(d_opp, d_ext)
                        prev = pu
                    rec[f"p_{tag}"] = prev
                    rec[f"oos_{tag}"] = d >= ob + emb
                    rec[f"is_{tag}"] = d + HR < ob
                rows.append(rec)
        print(nm, tf, "levels", len(L), "events", len(ev), "rows", sum(1 for r in rows if r["ds"] == nm and r["tf"] == tf), flush=True)
X = pd.DataFrame(rows)
X.to_pickle(OUT + "r10_h2_rows.pkl")
CODES = {k: i for i, k in enumerate(sorted(X.ds.unique()))}


def blk(s):
    return s.ds.map(CODES).values * 100000 + s.day.values


def diff_boot(a, ba, b, bb, L=3, nrep=2000, seed=5):
    ub = np.unique(np.r_[ba, bb]); ia = np.searchsorted(ub, ba); ib = np.searchsorted(ub, bb); nb = len(ub)
    sa, ca = np.bincount(ia, a, nb), np.bincount(ia, minlength=nb).astype(float)
    sb, cb = np.bincount(ib, b, nb), np.bincount(ib, minlength=nb).astype(float)
    rng = np.random.default_rng(seed); k = math.ceil(nb / L)
    st = rng.integers(0, nb - L + 1, size=(nrep, k)); ids = np.minimum(st[:, :, None] + np.arange(L), nb - 1).reshape(nrep, -1)
    dd = sa[ids].sum(1) / ca[ids].sum(1) - sb[ids].sum(1) / cb[ids].sum(1)
    return a.mean() - b.mean(), np.percentile(dd, 2.5), np.percentile(dd, 97.5)


lines = []
for tag in ("60", "50"):
    for tf in ("1h", "5m"):
        for part in ("IS", "OOS"):
            for filt in (("ALL", "no-roll") if (tag == "60" and part == "OOS") else ("ALL",)):
                P = X[(X.tf == tf) & X[f"{part.lower()}_{tag}"] & X.race.isin([1, -1])]
                if filt == "no-roll":
                    P = P[~P.roll_bad]
                e = {}
                for cls in ("W", "R3"):
                    s = P[P.cls == cls]
                    m, lo, hi, _ = R.boot_mean(s.rev.values - s[f"p_{tag}"].values, blk(s))
                    e[cls] = s
                    lines.append(f"split {tag} {tf} {part:3s} {filt:7s} {cls:2s} res={len(s):6d} REV {100*s.rev.mean():.1f}% base {100*s[f'p_{tag}'].mean():.1f}% "
                                 f"edge {100*m:+.2f} [{100*lo:+.2f},{100*hi:+.2f}]")
                a, w = e["R3"], e["W"]
                m, lo, hi = diff_boot((a.rev - a[f"p_{tag}"]).values, blk(a), (w.rev - w[f"p_{tag}"]).values, blk(w))
                lines.append(f"split {tag} {tf} {part:3s} {filt:7s} R3-W edge diff {100*m:+.2f} [{100*lo:+.2f},{100*hi:+.2f}]")
                if tag == "60" and part == "OOS" and filt == "ALL":
                    for ds in sorted(P.ds.unique()):
                        s = P[(P.cls == "R3") & (P.ds == ds)]
                        if len(s) < 30:
                            continue
                        m, lo, hi, _ = R.boot_mean(s.rev.values - s.p_60.values, s.day.values)
                        s2 = s[~s.roll_bad]
                        m2, lo2, hi2, _ = R.boot_mean(s2.rev.values - s2.p_60.values, s2.day.values)
                        lines.append(f"      R3 {ds:4s} res={len(s):5d} edge {100*m:+.2f} [{100*lo:+.2f},{100*hi:+.2f}] | no-roll res={len(s2)} edge {100*m2:+.2f} [{100*lo2:+.2f},{100*hi2:+.2f}]")
txt = "\n".join(lines)
print(txt)
open(OUT + "r10_h2_results.txt", "w").write(txt)
