# R10 red-team (E6), 2026-12-03: independent re-check of the headline numbers.
# Written without analyze.py / summarize.py / flags.py (e6lib is imported only for paths, the dataset list and the
# bar loader used by the availability audit). Inputs: out/E_<tf>.pkl, out/P_<tf>.pkl, out/obj_<ds>_<tf>.pkl,
# out/res_<tf>.json, out/unc_<tf>.json. Output: out/r10/recheck.txt
#  (1) taxonomy re-classified from the raw event features (N, p, K, M as calibrated) vs the pipeline labels; T2 and the
#      K = N = 3 frequencies (C9);
#  (2) T3 point estimates (N, p, K, M) from the frames, per-dataset N and p (own N and pooled N);
#  (3) the A.8 decision under a DIFFERENT dependence model: i.i.d. bootstrap of calendar weeks (2,000 reps), placebos
#      clustered on the paired real event's date (as pre-registered) and, as a stress, on their own date;
#      excess vs geometry per cell;
#  (4) claims read from the JSON: beta CIs vs 0.5, reach-edge ranges, per-dataset calibration ranges, the 124
#      p-values (own Holm / BH), T9;
#  (5) UNC coverage (events with no breach minute found);
#  (6) availability audit on ALL 21 series: chart pivots confirmed at origin + 5; HTF / day / week / session levels
#      available only at the last bar of the completed HTF bar / window; no level crossed between origin and avail; every
#      event is the FIRST strict trade-through of the level at its as-of price (merge shifts applied from the next bar).
import json, pickle
import numpy as np, pandas as pd
from scipy.stats import norm
import e6lib as L

OUT = L.OUT
TFS = ("1h", "15m", "5m")
SUBS = ["WP", "SR", "UR", "LR", "BA", "FB", "AH"]
lines = []
P_ = lambda *a: (lines.append(" ".join(str(x) for x in a)), print(" ".join(str(x) for x in a), flush=True))
pct = lambda v: f"{100 * v:.1f}"
spp = lambda v: f"{100 * v:+.1f}"


# ----------------------------------------------------------------------------------------------- helpers
def classify(D, N, p, K, M):
    """Own A.3 classification (K > N branch). Returns (level-1, level-2, level-3) label arrays."""
    gap = D.gap.values; c0 = D.c0.values; cens = D.cens.values; na = D.navail.values; mp = D.mp_rec.values
    n = len(D)
    s1 = np.full(n, "CENS", object); s2 = np.full(n, "", object); s3 = np.full(n, "", object)
    s1[gap] = "GAP"
    rec = (~gap) & (c0 < N) & (~cens)                   # first close inside at k = c0 < N
    s1[rec & (mp < p)] = "WP"; s1[rec & (mp >= p)] = "SR"
    ur = (~gap) & (c0 >= N) & (na >= N)
    s1[ur] = "UR"
    s2[ur & (c0 < K) & (~cens)] = "LR"
    ba = ur & (c0 >= K)
    s2[ba] = "BA"
    s2[ur & (c0 < K) & cens] = "CENS"
    ttf = c0 - K + 1
    s3[ba & (~cens) & (ttf <= M)] = "FB"
    s3[ba & (ttf > M) & (na >= K + M)] = "AH"
    s3[ba & ~((~cens) & (ttf <= M)) & ~((ttf > M) & (na >= K + M))] = "CENS"
    return s1, s2, s3


def mask(lbl, s_):
    s1, s2, s3 = lbl
    if s_ in ("WP", "SR", "UR"):
        return s1 == s_, "C1"
    if s_ in ("LR", "BA"):
        return s2 == s_, "C2"
    return s3 == s_, "C3"


class WeekBoot:
    """i.i.d. bootstrap of calendar weeks (Mon-Sun), pooled across the datasets of a TF family."""

    def __init__(self, dates, R=2000, seed=7):
        ud = np.unique(np.asarray(dates))
        wk = pd.to_datetime(pd.Series(ud)).dt.to_period("W").astype(str).values
        self.ud = ud
        self.uw, self.wid = np.unique(wk, return_inverse=True)
        nw = len(self.uw)
        rng = np.random.default_rng(seed)
        self.M = rng.multinomial(nw, np.full(nw, 1.0 / nw), size=R).astype(float)

    def tot(self, dates, v):
        i = self.wid[np.searchsorted(self.ud, np.asarray(dates))]
        a = np.bincount(i, weights=np.asarray(v, float), minlength=len(self.uw))
        return a.sum(), self.M @ a


def excess(B, dates, code, g, w):
    dec = np.isin(code, (1, -1)).astype(float)
    c, cb = B.tot(dates, (code == 1) * dec * w)
    gg, gb = B.tot(dates, np.nan_to_num(g) * dec * w)
    d, db = B.tot(dates, dec * w)
    return (c - gg) / d, (cb - gb) / np.maximum(db, 1e-12), c / d, int(dec.sum())


def pnorm(est, boot):
    se = np.nanstd(boot)
    return float(2 * norm.sf(abs(est) / se)) if se > 0 else np.nan


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    adj = np.maximum.accumulate((m - np.arange(m)) * p[o]); out = np.empty(m); out[o] = np.minimum(adj, 1)
    return out


def bh(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    adj = np.minimum.accumulate((p[o] * m / (np.arange(m) + 1))[::-1])[::-1]; out = np.empty(m); out[o] = np.minimum(adj, 1)
    return out


def q80(x):
    return int(np.quantile(np.asarray(x), 0.8, method="inverted_cdf"))


# ----------------------------------------------------------------------------------------------- (1)-(3)
R = {tf: json.load(open(OUT + f"res_{tf}.json")) for tf in TFS}
a8_rows = []
for tf in TFS:
    E = pd.read_pickle(OUT + f"E_{tf}.pkl"); PL = pd.read_pickle(OUT + f"P_{tf}.pkl")
    N, p, K, M = (R[tf]["params"][k] for k in ("N", "p", "K", "M"))
    P_(f"\n===== {tf}: events {len(E)} placebos {len(PL)}; calibrated N {N} p {p:.4f} K {K} M {M}")
    le = classify(E, N, p, K, M); lp = classify(PL, N, p, K, M)
    mm = [int((le[i] != E[c].values).sum()) for i, c in enumerate(("sub", "sub2", "sub3"))]
    mp_ = [int((lp[i] != PL[c].values).sum()) for i, c in enumerate(("sub", "sub2", "sub3"))]
    P_(f"(1) own classification vs pipeline labels: real mismatches (level 1/2/3) {mm}; placebo {mp_}")
    n = len(E)
    sh = {s_: (mask(le, s_)[0].sum() / n) for s_ in SUBS}
    sh["GAP"] = (le[0] == "GAP").mean()
    P_("    T2 pooled (% of all first trade-throughs): " + " ".join(f"{k} {pct(v)}" for k, v in
                                                                 [("GAP", sh["GAP"])] + [(s_, sh[s_]) for s_ in SUBS]))
    P_(f"    same-bar close back inside (c0 = 0, all events): {pct(((~E.gap) & (E.c0 == 0)).mean())}%")
    g = E.gap.values; c0 = E.c0.values; cens = E.cens.values; na = E.navail.values
    acc3 = (~g) & (c0 >= 3) & (na >= 3)
    ttf3 = c0 - 2
    P_(f"    K = N = 3 (C9): reclaimed within 3 {pct(((~g) & (c0 < 3) & ~cens).mean())} (k=0 {pct(((~g) & (c0 == 0)).mean())}, "
       f"k=1 {pct(((~g) & (c0 == 1)).mean())}, k=2 {pct(((~g) & (c0 == 2)).mean())}); accepted {pct(acc3.mean())} = "
       f"failed within 11 {pct((acc3 & ~cens & (ttf3 <= 11)).mean())} + held {pct((acc3 & (ttf3 > 11) & (na >= 14)).mean())} "
       f"(+ censored {pct((acc3 & ~(~cens & (ttf3 <= 11)) & ~((ttf3 > 11) & (na >= 14))).mean())})")
    # (2) T3 point estimates
    EI = E[(E.split == 0) & (~E.gap)]
    r20 = EI[(EI.navail >= 20) & (EI.first_in >= 0) & (EI.first_in <= 19)]
    Nh = q80(r20.first_in) + 1
    cdf = [round(100 * (r20.first_in <= k).mean(), 1) for k in range(4)]
    rec = EI[(EI.navail >= Nh) & (EI.first_in >= 0) & (EI.first_in < Nh)]
    z = EI[np.isfinite(EI.z20)]
    J = [(z.c0[z.z20 == 1] >= k).mean() - (z.c0[z.z20 == 0] >= k).mean() for k in range(1, 7)]
    Ms = {}
    for KK in (6, 3):
        a = EI[(EI.c0 >= KK) & (EI.navail >= KK + 20)]
        t = a.c0 - KK + 1; f = (~a.cens) & (t <= 20)
        Ms[KK] = (q80(t[f]) + 1, round(100 * (t[f] <= q80(t[f])).mean(), 1), round(100 * (t[f] <= q80(t[f]) + 1).mean(), 1))
    P_(f"(2) T3 IS pooled: N {Nh} (pipeline {N}); CDF of first close inside k=0..3 {cdf}%; p (sample median) "
       f"{rec.mp_rec.median():.4f} (pipeline {p:.4f}); J c0>=1..6 {[round(x, 3) for x in J]} -> K {int(np.argmax(J)) + 1}; "
       f"M(K=6) {Ms[6][0]} (coverage q80 {Ms[6][1]}%, M {Ms[6][2]}%); M(K=3) {Ms[3][0]} ({Ms[3][1]}%, {Ms[3][2]}%)")
    pdl = []
    for ds in E.ds.unique():
        e = EI[EI.ds == ds]
        if len(e) < 100:
            continue
        rr = e[(e.navail >= 20) & (e.first_in >= 0) & (e.first_in <= 19)]
        Nd = q80(rr.first_in) + 1
        pn = e[(e.navail >= Nd) & (e.first_in >= 0) & (e.first_in < Nd)].mp_rec.median()
        p3 = e[(e.navail >= 3) & (e.first_in >= 0) & (e.first_in < 3)].mp_rec.median()
        share = round(100 * (E.ds == ds).mean())
        pdl.append(f"{ds} N {Nd} p(own N) {pn:.3f} p(N=3) {p3:.3f} [pipeline N {R[tf]['cal_ds'][ds]['N']} p "
                   f"{R[tf]['cal_ds'][ds]['p']:.3f}] {share}% of events")
    P_("    per dataset (IS): " + "; ".join(pdl))
    # (3) A.8 with an i.i.d. calendar-week bootstrap
    B = WeekBoot(np.r_[E.date.values, PL.date.values, PL.date_pair.values])
    cells = {}
    for spl, sp in (("IS", 0), ("OOS", 1)):
        er = E.split.values == sp; pr = PL.split_real.values == sp
        for s_ in SUBS:
            me, col = mask(le, s_); mpl, _ = mask(lp, s_)
            cc, gg = f"code_{col}_1.0", f"g_{col}_1.0"
            sa = er & me                                    # all real events of the cell (excess vs geometry)
            sr = sa & (E.nmatch.values > 0)                 # matched real events (placebo contrast)
            sp_ = pr & mpl
            xa, xab, Pa, na_ = excess(B, E.date.values[sa], E[cc].values[sa], E[gg].values[sa], np.ones(sa.sum()))
            xr, xrb, _, _ = excess(B, E.date.values[sr], E[cc].values[sr], E[gg].values[sr], np.ones(sr.sum()))
            xp, xpb, _, _ = excess(B, PL.date_pair.values[sp_], PL[cc].values[sp_], PL[gg].values[sp_], PL.w.values[sp_])
            xo, xob, _, _ = excess(B, PL.date.values[sp_], PL[cc].values[sp_], PL[gg].values[sp_], PL.w.values[sp_])
            d, db = xr - xp, xrb - xpb
            do_, dob = xr - xo, xrb - xob
            o = R[tf]["outcomes"][f"{s_}|{spl}|X1.0"]
            cells[(spl, s_)] = {"n": na_, "P": Pa, "geo": xa, "geo_ci": np.percentile(xab, [2.5, 97.5]), "p_geo": pnorm(xa, xab),
                                "d": d, "d_ci": np.percentile(db, [2.5, 97.5]), "p": pnorm(d, db), "p_own": pnorm(do_, dob),
                                "pipe_d": o["diff_excess"], "pipe_p": o["diff_excess_p"]}
        hp = holm([cells[(spl, s_)]["p"] for s_ in SUBS]); ho = holm([cells[(spl, s_)]["p_own"] for s_ in SUBS])
        for i, s_ in enumerate(SUBS):
            cells[(spl, s_)]["holm"] = hp[i]; cells[(spl, s_)]["holm_own"] = ho[i]
    P_("(3) A.8 under an i.i.d. calendar-week bootstrap (2,000 reps); Delta = matched real excess - placebo excess (X = 1)")
    for s_ in SUBS:
        a, b = cells[("IS", s_)], cells[("OOS", s_)]
        passed = abs(b["d"]) >= 0.02 and b["holm"] < 0.05 and np.sign(a["d"]) == np.sign(b["d"])
        passed_own = abs(b["d"]) >= 0.02 and b["holm_own"] < 0.05 and np.sign(a["d"]) == np.sign(b["d"])
        a8_rows.append((tf, s_, passed, passed_own, b["holm"], b["holm_own"]))
        P_(f"    {s_}: IS Delta {spp(a['d'])} (pipeline {spp(a['pipe_d'])}) | OOS Delta {spp(b['d'])} [{spp(b['d_ci'][0])}, "
           f"{spp(b['d_ci'][1])}] p {b['p']:.3f} Holm {b['holm']:.3f} (pipeline p {b['pipe_p']:.3f}); placebo own-date "
           f"Holm {b['holm_own']:.3f} | A.8 pass: {passed} / own-date {passed_own}")
    P_("    excess vs geometry (all real events), IS | OOS: " + "; ".join(
        f"{s_} {spp(cells[('IS', s_)]['geo'])} {spp(cells[('OOS', s_)]['geo'])}" for s_ in SUBS))
    cells_tf = cells
    R[tf]["_cells"] = cells_tf
P_("\n(3) summary: A.8 passes (paired placebo dates) " + str(sum(r[2] for r in a8_rows)) + " of " + str(len(a8_rows))
   + "; with placebo own dates " + str(sum(r[3] for r in a8_rows)) + "; smallest OOS Holm (paired) "
   + f"{min(r[4] for r in a8_rows):.3f} ({[f'{r[0]} {r[1]}' for r in a8_rows if r[4] == min(x[4] for x in a8_rows)][0]}), "
   + f"own-date {min(r[5] for r in a8_rows):.3f}")
geo = [(tf, spl, s_, c["geo"], c["geo_ci"], c["p_geo"]) for tf in TFS for (spl, s_), c in R[tf]["_cells"].items()]
nz = [x for x in geo if x[4][0] > 0 or x[4][1] < 0]
P_(f"    excess vs geometry: |max| {100 * max(abs(x[3]) for x in geo):.1f} pp; cells with week-bootstrap CI excluding 0: "
   f"{len(nz)} of {len(geo)}: " + ", ".join(f"{x[0]} {x[2]} {x[1]} {spp(x[3])}" for x in nz))

# ----------------------------------------------------------------------------------------------- (4) JSON claims
P_("\n(4) claims read from res_<tf>.json")
for tf in TFS:
    ap = R[tf]["approach"]
    bl = {spl: ap[spl]["beta_level"] for spl in ap}; bs = {spl: ap[spl]["beta_S"] for spl in ap}
    P_(f"  {tf} beta level IS {bl['IS']['beta']:.3f} {np.round(bl['IS']['ci'], 3).tolist()} OOS {bl['OOS']['beta']:.3f} "
       f"{np.round(bl['OOS']['ci'], 3).tolist()} | beta S IS {bs['IS']['beta']:.3f} {np.round(bs['IS']['ci'], 3).tolist()} "
       f"OOS {bs['OOS']['beta']:.3f} {np.round(bs['OOS']['ci'], 3).tolist()} | all CIs exclude 0.5: "
       f"{all(min(v['ci']) > 0.5 for v in list(bl.values()) + list(bs.values()))}")
for band in ("0-0.5", "0.5-1", "1-2", "2-4", "4-6"):
    v = [(tf, spl, H, ap_[f"edge_{band}"]["edge"]) for tf in TFS for spl, ap0 in R[tf]["approach"].items()
         for H, ap_ in ap0.items() if H in ("3", "5", "10", "20")]
    lo = min(v, key=lambda x: x[3]); hi = max(v, key=lambda x: x[3])
    P_(f"  reach edge (level - S), band {band} ATR, over H x TF x split: min {spp(lo[3])} ({lo[0]} {lo[1]} H{lo[2]}), "
       f"max {spp(hi[3])} ({hi[0]} {hi[1]} H{hi[2]})")
for tf in TFS:
    cd = R[tf]["cal_ds"]
    rng = lambda k: (min(v[k] for v in cd.values()), max(v[k] for v in cd.values()))
    P_(f"  {tf} per-dataset IS calibration: N {rng('N')} p ({rng('p')[0]:.3f}, {rng('p')[1]:.3f}) K {rng('K')} M {rng('M')}; "
       + ", ".join(f"{k}: N {v['N']} K {v['K']} M {v['M']}" for k, v in cd.items()))
names, ps = [], []
for tf in TFS:
    for nm, pv in R[tf]["pvals"]:
        names.append(nm); ps.append(float(pv))
ps = np.array(ps)
fam = {}
for i, nm in enumerate(names):
    pt = nm.split("|")
    f = (pt[0] + "|" + pt[1] + "|" + pt[3]) if pt[1] in ("placebo", "geometry") else (
        "WPvsSR|" + pt[2] if pt[1] == "WPvsSR" else "|".join(pt[:3]))
    fam.setdefault(f, []).append(i)
H = np.full(len(ps), np.nan)
for f, idx in fam.items():
    H[idx] = holm(ps[idx])
Q = bh(ps)
pl = [i for i, nm in enumerate(names) if "|placebo|" in nm]
P_(f"  p-values {len(ps)}, families {len(fam)}; BH q < 0.05: {int((Q < 0.05).sum())}: "
   + ", ".join(f"{names[i]} (BH {Q[i]:.3f})" for i in np.argsort(Q) if Q[i] < 0.05))
P_(f"  real-vs-placebo: {len(pl)} p-values; min family-Holm {H[pl].min():.3f} ({names[pl[int(np.argmin(H[pl]))]]}); "
   f"min BH {Q[pl].min():.3f}")
for tf in TFS:
    d = R[tf]["double"]["_pooled"]
    P_(f"  {tf} T9 pooled: raid bars {d['raid_bars']} >=2 {pct(d['share_ge2'])} >=3 {pct(d['share_ge3'])} same side >=2 "
       f"{pct(d['share_side_ge2'])} within 0.25 {pct(d['share_multi_side_within_0.25ATR'])} over-count raw "
       f"{d['overcount_raw']:.3f} realised {d['overcount_realised']:.3f}")

# ----------------------------------------------------------------------------------------------- (5) UNC coverage
P_("\n(5) UNC coverage (events with a breach minute found / non-gap real events of the covered datasets)")
for tf in ("15m", "5m"):
    U = json.load(open(OUT + f"unc_{tf}.json"))
    E = pd.read_pickle(OUT + f"E_{tf}.pkl")
    ng = int((~E.gap).sum())
    P_(f"  {tf}: analysed {U['real_all']['n']} of {ng} non-gap real events ({100 * U['real_all']['n'] / ng:.2f}%); "
       f"P(close back inside) {pct(U['real_all']['P_reject'])} block CI {np.round(100 * np.array(U['real_all']['P_reject_ci_block']), 1).tolist()}")


# ----------------------------------------------------------------------------------------------- (6) availability
def sparse(x, op):
    T = [x]; j = 1; n = len(x)
    while (1 << j) <= n:
        a = T[-1]; h = 1 << (j - 1)
        T.append(op(a[:n - (1 << j) + 1], a[h:h + n - (1 << j) + 1])); j += 1
    return T


def query(T, op, l, r):
    """op over x[l..r] (inclusive), vectorised; caller guarantees l <= r."""
    ln = r - l + 1
    k = np.floor(np.log2(ln)).astype(int)
    out = np.empty(len(l))
    for kk in np.unique(k):
        m = k == kk
        out[m] = op(T[kk][l[m]], T[kk][r[m] - (1 << kk) + 1])
    return out


P_("\n(6) availability audit (all series): violations / checked")
tot = {}
for tf in TFS:
    for ds in L.DATASETS[tf]:
        o = pickle.load(open(OUT + f"obj_{ds}_{tf}.pkl", "rb"))
        df = L.load(ds, tf)
        assert len(df) == o["n"]
        b = o["bars"]; h, l = b["high"], b["low"]; n = len(h)
        lv = o["lv"]; av = lv.avail.values; org = lv.origin.values; s0 = lv.src0.values; sd = lv.side.values
        pr0 = lv.price0.values
        run = lambda key: np.r_[0, np.cumsum(np.asarray(key)[1:] != np.asarray(key)[:-1])]
        rh4, rday, rwk = run(df.h4k.values), run(df.day.values), run(df.week.values)
        wk_ = np.where(df.win.values >= 0, df.win.values * 10**7 + df.day.values, -1); rwin = run(wk_)
        last = lambda r, i: (i < n - 1) & (r[np.minimum(i + 1, n - 1)] != r[i])
        v = {}
        m = s0 == 0; v["chart avail = origin + 5"] = (int((av[m] - org[m] != 5).sum()), int(m.sum()))
        for src, rr, lab in ((1, rh4, "4H"), (2, rday, "D")):
            m = s0 == src
            bad = (~last(rr, av[m])) | (rr[av[m]] - rr[org[m]] != 3)
            v[f"{lab} swing: avail = last bar of the 3rd HTF bar after the pivot"] = (int(bad.sum()), int(m.sum()))
        for src, rr, lab in ((6, rday, "PD"), (7, rwk, "PW")):
            m = s0 == src
            bad = (~last(rr, av[m])) | (rr[av[m]] != rr[org[m]])
            v[f"{lab}: avail = last bar of the period"] = (int(bad.sum()), int(m.sum()))
        m = np.isin(s0, (3, 4, 5))
        bad = (~last(rwin, av[m])) | (rwin[av[m]] != rwin[org[m]]) | (df.win.values[av[m]] != s0[m])
        v["session: avail = last bar of the window"] = (int(bad.sum()), int(m.sum()))
        Th, Tl = sparse(h, np.maximum), sparse(l, np.minimum)
        m = (org < av)
        lo_, hi_ = org[m] + 1, av[m]
        ex = np.where(sd[m] == 1, query(Th, np.maximum, lo_, hi_) > pr0[m], query(Tl, np.minimum, lo_, hi_) < pr0[m])
        v["no trade-through between origin and avail"] = (int(ex.sum()), int(m.sum()))
        # events: first strict trade-through at the as-of price (shift at bar t applies from bar t + 1)
        evm = lv.reason.values == 1
        sh = o["lv_shift"]
        shd = {k: g_ for k, g_ in sh.groupby("lv")}
        bad = 0; chk = 0
        idx = np.flatnonzero(evm)
        noshift = np.array([i not in shd for i in idx])
        j = idx[noshift]; a_ = av[j]; t_ = lv.end.values[j]; s_ = sd[j]; px = pr0[j]
        hitb = np.where(s_ == 1, h[t_] > px, l[t_] < px)
        okr = t_ - 1 >= a_ + 1
        pre = np.zeros(len(j), bool)
        if okr.any():
            q = np.where(s_[okr] == 1, query(Th, np.maximum, a_[okr] + 1, t_[okr] - 1) > px[okr],
                         query(Tl, np.minimum, a_[okr] + 1, t_[okr] - 1) < px[okr])
            pre[okr] = q
        bad += int((~hitb | pre).sum()); chk += len(j)
        for i in idx[~noshift]:
            g_ = shd[i]; a0 = av[i]; te = lv.end.values[i]; sgn = sd[i]
            bounds = [a0 + 1] + [int(t) + 1 for t in g_.t.values] + [te + 1]
            prices = [pr0[i]] + list(g_.px.values)
            okk = True
            for (u0, u1), pp in zip(zip(bounds[:-1], bounds[1:]), prices):
                hi2 = min(u1 - 1, te - 1)
                if hi2 >= u0:
                    seg_ = h[u0:hi2 + 1].max() > pp if sgn == 1 else l[u0:hi2 + 1].min() < pp
                    okk &= not seg_
            pend = prices[-1] if not len(g_) else prices[int(np.searchsorted(g_.t.values, te - 1, side="right"))]
            okk &= (h[te] > pend) if sgn == 1 else (l[te] < pend)
            bad += int(not okk); chk += 1
        v["event = first strict trade-through (as-of price)"] = (bad, chk)
        for k_, (bb, cc) in v.items():
            t0 = tot.setdefault(k_, [0, 0]); t0[0] += bb; t0[1] += cc
        if any(bb for bb, _ in v.values()):
            P_(f"  {tf} {ds}: " + "; ".join(f"{k_} {bb}/{cc}" for k_, (bb, cc) in v.items() if bb))
for k_, (bb, cc) in tot.items():
    P_(f"  {k_}: {bb} / {cc}")

# ----------------------------------------------------------------------------------------------- (7) failure, K = 3
# explore_K.py reports the K = 3 failure contrast through analyze.est_M, i.e. ALL real accepted events vs placebos that
# exist only for MATCHED real events (the population defect C11 corrected for K = 6). Re-done here on matched events.
P_("\n(7) failure after acceptance, K = 3 (state table), real MATCHED vs placebo (weights w), week bootstrap")
for tf in TFS:
    E = pd.read_pickle(OUT + f"E_{tf}.pkl"); PL = pd.read_pickle(OUT + f"P_{tf}.pkl")
    B = WeekBoot(np.r_[E.date.values, PL.date.values, PL.date_pair.values], seed=11)
    for KK, MM in ((3, 11), (6, None)):
        for spl, sp in (("IS", 0), ("OOS", 1)):
            out = {}
            for lab, D, dcol, w, sel in (("all", E, "date", None, E.split.values == sp),
                                         ("matched", E, "date", None, (E.split.values == sp) & (E.nmatch.values > 0)),
                                         ("placebo", PL, "date_pair", "w", PL.split_real.values == sp)):
                acc = sel & (~D.gap.values) & (D.c0.values >= KK) & (D.navail.values >= KK + 20)
                d = D[acc]; ww = d[w].values if w else np.ones(len(d))
                ttf = d.c0.values - KK + 1; fail = (~d.cens.values) & (ttf <= 20)
                f20 = B.tot(d[dcol].values, fail * ww); n0 = B.tot(d[dcol].values, ww)
                hz = []
                for j in (1, 2, 3, 5, 10):
                    a = B.tot(d[dcol].values, (ttf == j) * fail * ww); r_ = B.tot(d[dcol].values, (ttf >= j) * ww)
                    hz.append((a[0] / r_[0], a[1] / np.maximum(r_[1], 1e-12)))
                out[lab] = (f20[0] / n0[0], f20[1] / np.maximum(n0[1], 1e-12), hz, len(d))
            fa, fm, fp = out["all"], out["matched"], out["placebo"]
            dfm = fm[1] - fp[1]; dh = fm[2][0][1] - fp[2][0][1]
            P_(f"  {tf} K={KK} {spl}: n all/matched/placebo {fa[3]}/{fm[3]}/{fp[3]}; P(fail<=20) all {pct(fa[0])} matched "
               f"{pct(fm[0])} placebo {pct(fp[0])}; matched - placebo {spp(fm[0] - fp[0])} "
               f"[{spp(np.percentile(dfm, 2.5))}, {spp(np.percentile(dfm, 97.5))}]; hazard j=1 all {pct(fa[2][0][0])} "
               f"matched {pct(fm[2][0][0])} placebo {pct(fp[2][0][0])}, matched - placebo {spp(fm[2][0][0] - fp[2][0][0])} "
               f"[{spp(np.percentile(dh, 2.5))}, {spp(np.percentile(dh, 97.5))}] (all - placebo {spp(fa[2][0][0] - fp[2][0][0])}); "
               f"matched hazard j=1/2/3/5/10 {[pct(x[0]) for x in fm[2]]}")
open(OUT + "r10/recheck.txt", "w").write("\n".join(lines) + "\n")
