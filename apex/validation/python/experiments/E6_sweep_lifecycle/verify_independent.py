# Part C, C0: independent plain-Python re-derivation of levels, event features, races, liqEvt. Usage: verify_independent.py SYM TF
# Independent plain-python re-derivation of E6 event features, classification, races and liqEvt on one dataset.
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E6_sweep_lifecycle")
import e6lib as L
nm, tf = sys.argv[1], sys.argv[2]
o = pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))
b = o["bars"]; O, H, Lo, C, A, seg = b["open"], b["high"], b["low"], b["close"], b["atr"], b["seg"]
lv, ev = o["lv"], o["ev"]
n = len(C)
# (1) live-status check: no strict trade-through between avail+1 and ts-1; trade-through at ts
bad = 0
for r in ev.itertuples():
    P, s = r.price, r.side
    for t in range(r.avail + 1, r.ts):
        if (s == 1 and H[t] > P) or (s == -1 and Lo[t] < P):
            bad += 1; break
    if not ((s == 1 and H[r.ts] > P) or (s == -1 and Lo[r.ts] < P)):
        bad += 1
print("live-status violations:", bad, "of", len(ev))
# merged levels may have shifted price outward; verify price never placed beyond a bar between its creation and ts
# (2) path features
mism = {"gap": 0, "pen0": 0, "c0": 0, "first_in": 0, "mp_rec": 0}
for r in ev.itertuples():
    ts, P, s, a = r.ts, r.price, r.side, r.A
    gap = (O[ts] > P) if s == 1 else (O[ts] < P)
    pen0 = ((H[ts] - P) if s == 1 else (P - Lo[ts])) / a
    na = 0
    while na < L.KMAX and ts + na < n and seg[ts + na] == seg[ts]:
        na += 1
    c0 = 0
    while c0 < na and s * (C[ts + c0] - P) > 0:
        c0 += 1
    fi = c0 if c0 < na else -1
    mp = max(((H[ts + k] - P) if s == 1 else (P - Lo[ts + k])) / a for k in range(fi + 1)) if fi >= 0 else np.nan
    mism["gap"] += gap != r.gap; mism["pen0"] += abs(pen0 - r.pen0) > 1e-9; mism["c0"] += c0 != r.c0
    mism["first_in"] += fi != r.first_in
    mism["mp_rec"] += (fi >= 0) and abs(mp - r.mp_rec) > 1e-9
print("feature mismatches:", mism)
# (3) PD levels equal prior-day extremes
day = b["day"]
pd_ = lv[(lv.src0 == 6) & (lv.reason != 7)]
okc = 0; badc = 0
for r in pd_.itertuples():
    dd = day[r.avail]; m = day == dd
    ext = H[m].max() if r.side == 1 else Lo[m].min()
    if r.reason == 5 or r.nshift > 0:
        continue
    if abs(ext - r.price) < 1e-9 and day[r.avail + 1] != dd if r.avail + 1 < n else True:
        okc += 1
    else:
        badc += 1
print("PD levels: match prior-day extreme & avail = last bar of day:", okc, "bad:", badc)
# (4) race recomputation on the pooled E file (classification bar C1, X = 1)
E = pd.read_pickle(L.OUT + f"E_{tf}.pkl"); E = E[E.ds == nm]
rng = np.random.default_rng(1); idx = rng.choice(np.flatnonzero(E.td1.values >= 0), size=min(400, (E.td1.values >= 0).sum()), replace=False)
# opposite level from scratch
keep = ~lv.reason.isin([5, 7]).values
LV = lv[keep]
diff = 0
for i in idx:
    r = E.iloc[i]; td = int(r.td1); s = int(r.side); P = r.price; a = r.A; c = C[td]
    cand = LV[(LV.side == -s) & (LV.avail <= td) & ((LV.end < 0) | (LV.end > td))]
    # as-of price (R10): creation price plus merge shifts at or before td
    sh = o["lv_shift"]; sh = sh[(sh.t <= td) & sh.lv.isin(cand.index)]
    px = cand.price0.copy()
    if len(sh):
        lastpx = sh.groupby("lv").px.last()
        px.loc[lastpx.index] = lastpx.values
    d = (c - px.values) if s == 1 else (px.values - c)
    d = d[d >= 0.25 * a]
    Oo = (c - d.min() if s == 1 else c + d.min()) if len(d) and d.min() <= 6 * a else P - s * 3 * a
    U = P + s * a
    if s * (c - U) >= 0: code = 1
    elif s * (c - Oo) <= 0: code = -1
    else:
        code = 2
        for k in range(1, 61):
            j = td + k
            if j >= n or seg[j] != seg[td]: code = 3; break
            up = H[j] >= U if s == 1 else Lo[j] <= U
            dn = Lo[j] <= Oo if s == 1 else H[j] >= Oo
            if up and dn: code = 0; break
            if up: code = 1; break
            if dn: code = -1; break
    diff += code != r["code_C1_1.0"]
print("race code mismatches (C1, X=1):", diff, "of", len(idx))
# (5) liqEvt replay, independent loop
lq = o["lq"]
dec = 0.5 ** (1 / 24); liq = 0.0; raw_tot = 0.0; dd_tot = 0.0; flips = 0; nraid = 0
evs = ev.sort_values(["ts", "idx"], ascending=[True, False])
g = {t: grp for t, grp in evs.groupby("ts")}
for t in range(n):
    if not (A[t] > 0): continue
    liq *= dec
    if t not in g: continue
    pre = liq; raw = 0.0; best = {1: 0.0, -1: 0.0}
    for r in g[t].itertuples():
        P = r.price; z = r.zone
        if r.side == 1: e = 1 if C[t] > P + z else (-1 if C[t] < P else 0)
        else: e = -1 if C[t] < P - z else (1 if C[t] > P else 0)
        sv = e * r.tier; raw += sv; liq = min(1, max(-1, liq + sv))
        if abs(sv) > abs(best[r.side]): best[r.side] = sv
    raw_tot += abs(raw); dd_tot += abs(best[1] + best[-1]); nraid += 1
    flips += (np.sign(pre) * np.sign(liq)) < 0
rb = lq[(lq.nB + lq.nS) > 0]
print(f"liqEvt independent: raid bars {nraid} (pipeline {len(rb)}), overcount raw {raw_tot / dd_tot:.4f} (pipeline {rb.raw_sum.abs().sum() / rb.raw_dd.abs().sum():.4f}), flip share {flips / nraid:.4f} (pipeline {((np.sign(rb.pre_sum) * np.sign(rb.liq_sum)) < 0).mean():.4f})")
