"""E10 Q3 (pre-registration A5): RTH volume profiles from 1-minute bars; H3.1 naked POC/VAH/VAL revisit vs
distance-matched survival baseline; H3.2 LVN crossing speed vs same-width control bands.
"""
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402

OUT = L.OUT + "q3_profiles.txt"
lines = []
ROW = {"NQ": 5.0, "ES": 1.0, "YM": 10.0, "RTY": 0.5, "CL": 0.05}


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def profile(lo, hi, v, rs):
    """Uniform spread of each bar's volume over the rows its [low, high] covers. Returns (row0, vol array)."""
    a = np.floor(lo / rs + 1e-9).astype(np.int64); b = np.floor(hi / rs + 1e-9).astype(np.int64)
    r0 = a.min(); n = int(b.max() - r0 + 1)
    prof = np.zeros(n)
    k = (b - a + 1).astype(float)
    # difference-array trick
    diff = np.zeros(n + 1)
    np.add.at(diff, a - r0, v / k); np.add.at(diff, b - r0 + 1, -v / k)
    prof = np.cumsum(diff)[:n]
    return r0, prof


def poc_va(r0, prof, rs, mid):
    mx = prof.max(); cand = np.nonzero(prof == mx)[0]
    centers = (r0 + cand + 0.5) * rs
    i = cand[np.argmin(np.abs(centers - mid))]
    tot = prof.sum(); acc = prof[i]; lo = hi = i
    while acc < 0.7 * tot:
        up = prof[hi + 1] if hi + 1 < len(prof) else -1
        dn = prof[lo - 1] if lo - 1 >= 0 else -1
        if up < 0 and dn < 0:
            break
        if up >= dn:
            hi += 1; acc += up
        else:
            lo -= 1; acc += dn
    poc = (r0 + i + 0.5) * rs
    return poc, (r0 + hi + 1) * rs, (r0 + lo) * rs, i


def sessions_frame(d):
    """Per-session info: RTH slice indices, ETH OHLC, ATR_D (Wilder 14, prior sessions only)."""
    d = d.reset_index(drop=True)
    hr = d.ts.dt.hour + d.ts.dt.minute / 60.0
    d["rth"] = (hr >= 9.5) & (hr < 16.0)
    g = d.groupby("sess")
    S = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(),
                      "i0": g.apply(lambda x: x.index[0]), "i1": g.apply(lambda x: x.index[-1])})
    pc = S.c.shift()
    tr = np.maximum(S.h - S.l, np.maximum((S.h - pc).abs(), (S.l - pc).abs()))
    tr.iloc[0] = S.h.iloc[0] - S.l.iloc[0]
    atr = np.full(len(S), np.nan); trv = tr.values
    for i in range(14, len(S)):
        atr[i] = trv[i - 14:i].mean() if np.isnan(atr[i - 1]) else atr[i - 1] + (trv[i - 1] - atr[i - 1]) / 14
    S["atrD"] = atr  # uses sessions < i only (trv[i-1] is the previous session)
    a60 = pd.Series(trv).shift(1).rolling(60, min_periods=30).mean().values
    S["vr"] = S.atrD / a60
    rth = d[d.rth]
    gr = rth.groupby("sess")
    S["r_i0"] = gr.apply(lambda x: x.index[0]); S["r_i1"] = gr.apply(lambda x: x.index[-1])
    S["r_o"] = gr.open.first(); S["r_h"] = gr.high.max(); S["r_l"] = gr.low.min()
    S["seg"] = g.seg.first() if "seg" in d else 0
    S["split"] = g.split.first()
    S = S.dropna(subset=["r_i0"])
    S["r_i0"] = S.r_i0.astype(int); S["r_i1"] = S.r_i1.astype(int)
    S = S[(S.r_i1 - S.r_i0) >= 300]  # full RTH sessions only
    return d, S


def h31(name, d, S, rs, split_mode):
    lo, hi, v = d.low.values, d.high.values, d.volume.values.astype(float)
    seg = d.seg.values
    rows = []
    sess = list(S.index)
    for k, s in enumerate(sess):
        a, b = S.r_i0[s], S.r_i1[s]
        r0, prof = profile(lo[a:b + 1], hi[a:b + 1], v[a:b + 1], rs)
        poc, vah, val, _ = poc_va(r0, prof, rs, 0.5 * (S.r_h[s] + S.r_l[s]))
        for lab, p in [("POC", poc), ("VAH", vah), ("VAL", val)]:
            j0 = b + 1
            j1 = min(len(d), j0 + 20000)
            m = (lo[j0:j1] <= p) & (hi[j0:j1] >= p)
            tau = j0 + np.argmax(m) if m.any() else 10 ** 12
            for age in range(1, 11):
                if k + age >= len(sess):
                    break
                s2 = sess[k + age]
                o_i = S.r_i0[s2]
                if seg[o_i] != seg[b] or np.isnan(S.atrD[s2]) or np.isnan(S.vr[s2]):
                    continue
                if tau < o_i:
                    break  # touched before this open -> no longer naked for later sessions either
                dd = (p - S.r_o[s2]) / S.atrD[s2]
                if abs(dd) > 2 or dd == 0:
                    continue
                hit = tau <= S.r_i1[s2]
                rows.append(dict(lab=lab, age=age, d=dd, hit=float(hit), sess=s2, vr=S.vr[s2], split=S.split[s2]))
    R = pd.DataFrame(rows)
    # survival baseline by side and vol tercile within split
    S2 = S.dropna(subset=["atrD", "vr"]).copy()
    S2["up"] = (S2.r_h - S2.r_o) / S2.atrD; S2["dn"] = (S2.r_o - S2.r_l) / S2.atrD
    src = S2[S2.split == "IS"] if (S2.split == "IS").any() else S2
    cuts = np.nanpercentile(src.vr, [100 / 3, 200 / 3])
    S2["t"] = np.digitize(S2.vr, cuts); R["t"] = np.digitize(R.vr, cuts)
    base = np.empty(len(R))
    for i, r in enumerate(R.itertuples()):
        pool = S2[(S2.split == r.split) & (S2.t == r.t)]
        ex = pool.up.values if r.d > 0 else pool.dn.values
        base[i] = (ex >= abs(r.d)).mean()
    R["base"] = base; R["ex"] = R.hit - R.base
    R["blk"] = R.sess.values.astype("datetime64[D]").astype(np.int64)
    for lab in ["POC", "VAH", "VAL"]:
        for sp in sorted(R.split.unique()):
            X = R[(R.lab == lab) & (R.split == sp)]
            if len(X) < 30:
                continue
            est, a, b_, _, p = L.block_boot_mean(X.ex.values, X.blk.values, 2000)
            say(f"  {name:10s} H3.1 {lab} {sp:3s} n={len(X):5d} hit {X.hit.mean():.3f} base {X.base.mean():.3f} "
                f"excess {est*100:+.1f} pp [{a*100:+.1f}, {b_*100:+.1f}] p={p:.3f}")
    return R


def smooth(p):
    q = np.r_[p[0], p, p[-1]]
    return 0.25 * q[:-2] + 0.5 * q[1:-1] + 0.25 * q[2:]


def h32(name, d, S, rs, seed=5):
    rng = np.random.default_rng(seed)
    lo, hi, cl, v = d.low.values, d.high.values, d.close.values, d.volume.values.astype(float)
    seg = d.seg.values
    A1 = L.atr(d)
    hr = (d.ts.dt.hour + d.ts.dt.minute / 60.0).values
    sess = list(S.index)
    rows = []
    for k, s in enumerate(sess):
        a, b = S.r_i0[s], S.r_i1[s]
        r0, prof = profile(lo[a:b + 1], hi[a:b + 1], v[a:b + 1], rs)
        sm = smooth(prof); pv = prof.max(); n = len(sm)
        low_m = sm <= 0.30 * pv
        bands = []
        i = 0
        while i < n:
            if low_m[i]:
                j = i
                while j + 1 < n and low_m[j + 1]:
                    j += 1
                if i >= 2 and j <= n - 3 and (j - i + 1) <= 6:
                    bands.append((i, j))
                i = j + 1
            else:
                i += 1
        if not bands:
            continue
        lvn_mask = np.zeros(n, bool)
        for i, j in bands:
            lvn_mask[i:j + 1] = True
        ctrl_ok = (sm >= 0.5 * pv) & (sm <= 1.0 * pv) & ~lvn_mask
        end = b + 1
        # end of the 5th following session
        if k + 5 < len(sess):
            stop = int(S.i1[sess[k + 5]]) + 1
        else:
            stop = len(d)
        for (i, j) in bands:
            w = j - i + 1
            starts = [st for st in range(2, n - 2 - w + 1) if ctrl_ok[st:st + w].all()]
            rng.shuffle(starts)
            chosen = []
            for st in starts:
                if all(abs(st - c) >= w for c in chosen):
                    chosen.append(st)
                if len(chosen) == 3:
                    break
            for typ, (ri, rj) in [("LVN", (i, j))] + [("CTRL", (c, c + w - 1)) for c in chosen]:
                bl = (r0 + ri) * rs; bh = (r0 + rj + 1) * rs
                seg_lo = end
                m = (lo[seg_lo:stop] <= bh) & (hi[seg_lo:stop] >= bl)
                outside_prev = (cl[seg_lo - 1:stop - 1] > bh) | (cl[seg_lo - 1:stop - 1] < bl)
                ent = np.nonzero(m & outside_prev)[0]
                if not len(ent):
                    continue
                t = seg_lo + ent[0]
                if seg[t] != seg[b] or np.isnan(A1[t]):
                    continue
                from_above = cl[t - 1] > bh
                far = bl if from_above else bh
                near_out = bh + rs if from_above else bl - rs
                t15 = min(t + 15, len(d))
                crossed = (lo[t:t15] <= far).any() if from_above else (hi[t:t15] >= far).any()
                # secondary: cross before retreat one row beyond near edge
                u1 = min(t + 600, len(d))
                fc = (lo[t:u1] <= far) if from_above else (hi[t:u1] >= far)
                rt = (hi[t:u1] >= near_out) if from_above else (lo[t:u1] <= near_out)
                anyv = fc | rt
                sec = np.nan
                if anyv.any():
                    q = np.argmax(anyv)
                    if fc[q] and not rt[q]:
                        sec = 1.0
                    elif rt[q] and not fc[q]:
                        sec = 0.0
                h = hr[t]
                hb = 0 if (h >= 18 or h < 3) else 1 if h < 9.5 else 2 if h < 11 else 3 if h < 14 else 4 if h < 16 else 5
                rows.append(dict(typ=typ, sess=s, w=(bh - bl) / A1[t], hb=hb, cr=float(crossed), sec=sec,
                                 split=S.split[s]))
    R = pd.DataFrame(rows)
    if R.empty:
        say(f"  {name:10s} H3.2 no bands"); return R
    src = R[R.split == "IS"] if (R.split == "IS").any() else R
    cuts = np.nanpercentile(src.w, [100 / 3, 200 / 3])
    R["st"] = np.digitize(R.w, cuts) * 6 + R.hb
    R["g"] = (R.typ == "LVN").astype(int)
    R["blk"] = R.sess.values.astype("datetime64[D]").astype(np.int64)
    for sp in sorted(R.split.unique()):
        X = R[R.split == sp]
        est, a, b_, p, nh, nl = C.strat_boot(X.cr.values, X.g.values, X.st.values, X.blk.values)
        Y = X.dropna(subset=["sec"])
        e2 = C.strat_boot(Y.sec.values, Y.g.values, Y.st.values, Y.blk.values)
        say(f"  {name:10s} H3.2 {sp:3s} cross<=15min: LVN {X[X.g==1].cr.mean():.3f} (n {nh}) vs CTRL {X[X.g==0].cr.mean():.3f} (n {nl}); "
            f"stratified diff {est*100:+.1f} pp [{a*100:+.1f}, {b_*100:+.1f}] p={p:.3f}; "
            f"secondary cross-before-retreat diff {e2[0]*100:+.1f} pp [{e2[1]*100:+.1f}, {e2[2]*100:+.1f}]")
    return R


def main():
    say("E10 Q3 volume-at-price from 1-minute data (RTH profiles, uniform spread)")
    d = L.load_nq1m()[["ts", "open", "high", "low", "close", "volume", "sess"]]
    d["seg"] = 0
    d["split"] = np.where(d.sess < C.N1_SPLIT, "IS", "OOS")
    d, S = sessions_frame(d)
    say(f"\n== N1 NQ 1min: full RTH sessions {len(S)}")
    R1 = h31("N1 NQ", d, S, ROW["NQ"], "split")
    R2 = h32("N1 NQ", d, S, ROW["NQ"])
    say("\n== C1 replication (1-minute, roll-guarded)")
    for sym in ["ES", "NQ", "YM", "RTY", "CL"]:
        c = L.load_cme(sym, "1min")
        c = c.sort_values("ts").reset_index(drop=True)
        if sym == "CL":
            c["seg"] = C._segments_gap(c)
        else:
            c["seg"] = C._segments_roll(c, ["2026-03-15 22:00"])
        c["split"] = "REP"
        c, Sc = sessions_frame(c)
        say(f"-- C1 {sym}: full RTH sessions {len(Sc)}")
        h31(f"C1 {sym}", c, Sc, ROW[sym], "REP")
        h32(f"C1 {sym}", c, Sc, ROW[sym])
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
