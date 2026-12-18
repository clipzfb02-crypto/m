# R10: independent level construction (PD/PW/SES/SW) and first-passage race, shared by r10_h2 and r10_features.
import numpy as np, pandas as pd

def levels(df):
    h, l, seg, day = df.high.values, df.low.values, df.seg.values, df.day.values
    n = len(df)
    segend = pd.Series(np.arange(n)).groupby(seg).transform("max").values
    out = []   # (kind, side, price, avail, exp)
    # pivots L = R = 5 by explicit loop: strictly above the 5 left bars, >= the 5 right bars
    for i in range(5, n - 5):
        if seg[i - 5] != seg[i + 5]:
            continue
        if h[i] > h[i - 5:i].max() and h[i] >= h[i + 1:i + 6].max():
            out.append(("SW", 1, h[i], i + 5, min(n, i + 5 + 500)))
        if l[i] < l[i - 5:i].min() and l[i] <= l[i + 1:i + 6].min():
            out.append(("SW", -1, l[i], i + 5, min(n, i + 5 + 500)))
    hr = (df.t.dt.hour + df.t.dt.minute / 60).values
    sess = np.where((hr >= 18) | (hr < 2), 0, np.where(hr < 8, 1, 2))
    if "tu" in df:
        tu = pd.to_datetime(df.tu)
        wk = (tu.dt.normalize() - pd.to_timedelta(tu.dt.day_of_week, unit="D")).values
    else:
        td = df.tdate
        wk = (td - pd.to_timedelta(td.dt.day_of_week, unit="D")).values
    inst = {"PD": day, "PW": pd.factorize(wk)[0], "SES": np.cumsum(np.r_[0, np.diff(sess) != 0])}
    for kind, key in inst.items():
        brk = np.flatnonzero(np.diff(key)) + 1
        starts = np.r_[0, brk]; ends = np.r_[brk - 1, n - 1]
        for j in range(1, len(starts) - 1):           # skip the first (partial) and last (incomplete) instance
            a, b = starts[j], ends[j]
            if seg[a] != seg[b] or seg[b + 1] != seg[b]:
                continue
            if kind == "SES":
                later = np.flatnonzero(day[b + 1:] > day[b] + 2)
                exp = b + 1 + later[0] if len(later) else n
            else:
                exp = ends[j + 1] + 1                    # through the end of the next instance
            out.append((kind, 1, h[a:b + 1].max(), b, exp))
            out.append((kind, -1, l[a:b + 1].min(), b, exp))
    L = pd.DataFrame(out, columns=["kind", "side", "price", "avail", "exp"])
    L["exp"] = np.minimum(L.exp.values, segend[L.avail.values] + 1)
    end = np.full(len(L), n)
    for j, (s, p, a, e) in enumerate(zip(L.side.values, L.price.values, L.avail.values, L.exp.values)):
        w = np.flatnonzero(h[a + 1:e] > p) if s > 0 else np.flatnonzero(l[a + 1:e] < p)
        if len(w):
            end[j] = a + 1 + w[0]
    L["end"] = end
    L["stop"] = np.minimum(L.end.values, L.exp.values)
    return L.sort_values("avail").reset_index(drop=True)


def first_pass(h, l, seg, d, up_lvl, dn_lvl, H):
    n = len(h)
    e = d + 1
    while e < n and e <= d + H and seg[e] == seg[d]:
        e += 1
    a = np.flatnonzero(h[d + 1:e] > up_lvl); b = np.flatnonzero(l[d + 1:e] < dn_lvl)
    iu = a[0] if len(a) else 10 ** 9; ib = b[0] if len(b) else 10 ** 9
    if iu == ib == 10 ** 9:
        return 9 if e == d + H + 1 else -9
    if iu == ib:
        return 0
    return 1 if iu < ib else -1


