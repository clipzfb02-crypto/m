"""T2: conditional event study on fetched official calendars (CPI, NFP, FOMC, FOMC_MINUTES, EIA). See PREREG.md T2.
Run: python -I t2_events.py > out/t2_events.txt

Implementation notes (fixed before the first outcome run of this script; disclosed in MACROECONOMICS.md "Deviations"):
- A window sum over k one-minute returns uses the mean of the available r^2 times k (missing minutes imputed by the
  day's own window mean) and requires >= 90% of the k returns present (PREREG M2).
- Event / control bootstrap: event days and control days resampled independently with replacement, B = 2000.
- One-sided bootstrap p for H2: share of bootstrap ratios <= the threshold (2 for VR(1), 1.5 for EIA R0).
"""
import numpy as np
import pandas as pd

from k5lib import OUT, S1, S2_RANGE, S3, fmt, load_1h, load_1m, mod_of
from k5_events import load_events

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import apexstats as st  # noqa: E402

B = 2000
KS = [1, 5, 15, 30, 60, 120]
EV = load_events()
MINS = np.arange(0, 1440)


def mats(d):
    """day x minute matrices of g and r (weekdays only)."""
    x = d[d.wd < 5]
    G = x.pivot_table(index="date", columns="mod", values="g", aggfunc="first").reindex(columns=MINS)
    R = x.pivot_table(index="date", columns="mod", values="r", aggfunc="first").reindex(columns=MINS)
    return G, R


def day_sets(dates, kinds_event, kinds_excl, start, end):
    ev = EV[(EV.date >= pd.Timestamp(start)) & (EV.date <= pd.Timestamp(end))]
    e = set(ev[ev.kind.isin(kinds_event)].date)
    excl = set(ev[ev.kind.isin(kinds_excl)].date)
    evd = sorted(d for d in dates if d in e)
    ctl = sorted(d for d in dates if d not in excl)
    return evd, ctl


def win_sum(R2, m0, k, minfrac=0.9):
    """per-day sum of r^2 over minutes [m0, m0+k); NaN if < minfrac present."""
    lo, hi = m0, m0 + k
    if lo < 0 or hi > 1440:
        return np.full(R2.shape[0], np.nan)
    w = R2[:, lo:hi]
    n = np.sum(np.isfinite(w), axis=1)
    s = np.nanmean(w, axis=1) * k
    s[n < np.ceil(minfrac * k)] = np.nan
    return s


def ratio_boot(xe, xc, B=B, seed=1, stat="mean"):
    xe = xe[np.isfinite(xe)]
    xc = xc[np.isfinite(xc)]
    if len(xe) < 2 or len(xc) < 2:
        return np.nan, np.nan, np.nan, np.array([])
    f = np.nanmean if stat == "mean" else np.nanmedian
    point = f(xe) / f(xc)
    rng = np.random.default_rng(seed)
    bs = np.empty(B)
    for b in range(B):
        bs[b] = f(xe[rng.integers(0, len(xe), len(xe))]) / f(xc[rng.integers(0, len(xc), len(xc))])
    return point, np.percentile(bs, 2.5), np.percentile(bs, 97.5), bs


def event_block(name, G, R, evd, ctl, t0, full=True):
    """Return dict of M1-M5 for one event class on one instrument."""
    dates = G.index
    ie = np.array([dates.get_loc(d) for d in evd], int)
    ic = np.array([dates.get_loc(d) for d in ctl], int)
    Gm, Rm = G.to_numpy(float), R.to_numpy(float)
    R2 = Rm ** 2
    out = dict(name=name, n_event=len(ie), n_control=len(ic))
    # M1 release-bar range ratio
    ge, gc = Gm[ie, t0], Gm[ic, t0]
    out["n_event_bar"] = int(np.isfinite(ge).sum())
    p, lo, hi, _ = ratio_boot(ge, gc, seed=2)
    out["R0"], out["R0_lo"], out["R0_hi"] = p, lo, hi
    pm, lom, him, _ = ratio_boot(ge, gc, seed=3, stat="median")
    out["R0med"], out["R0med_lo"], out["R0med_hi"] = pm, lom, him
    # M2 window variance ratios
    for k in (KS if full else [1, 5]):
        se, sc = win_sum(R2[ie], t0, k), win_sum(R2[ic], t0, k)
        p, lo, hi, bs = ratio_boot(se, sc, seed=10 + k)
        out[f"VR{k}"], out[f"VR{k}_lo"], out[f"VR{k}_hi"] = p, lo, hi
        out[f"VR{k}_n"] = int(np.isfinite(se).sum())
        if k == 1:
            out["VR1_boot"] = bs
    if not full:
        return out
    # M3 excess decay
    J = 180
    seg_e = R2[ie, t0:t0 + J]
    seg_c = R2[ic, t0:t0 + J]
    e = np.nanmean(seg_e, axis=0) - np.nanmean(seg_c, axis=0)
    tot = np.nansum(e)
    C = np.nancumsum(e) / tot if tot > 0 else np.full(J, np.nan)

    def kx(Cv, x):
        w = np.where(Cv >= x)[0]
        return int(w[0] + 1) if len(w) else np.nan

    out["C"] = C
    out["e"] = e
    out["k50"], out["k80"], out["k90"] = kx(C, .5), kx(C, .8), kx(C, .9)
    out["C1"] = C[0] if np.isfinite(C[0]) else np.nan
    # bootstrap k80
    rng = np.random.default_rng(99)
    k80s = []
    for _ in range(500):
        be = seg_e[rng.integers(0, len(ie), len(ie))]
        bc = seg_c[rng.integers(0, len(ic), len(ic))]
        eb = np.nanmean(be, axis=0) - np.nanmean(bc, axis=0)
        tb = np.nansum(eb)
        if tb > 0:
            k80s.append(kx(np.nancumsum(eb) / tb, .8))
    k80s = np.array(k80s, float)
    out["k80_lo"], out["k80_hi"] = (np.nanpercentile(k80s, 2.5), np.nanpercentile(k80s, 97.5)) if len(k80s) else (np.nan, np.nan)
    out["k80_dist"] = k80s
    # M4 pre-release windows
    for pre in (30, 5):
        se, sc = win_sum(R2[ie], t0 - pre, pre), win_sum(R2[ic], t0 - pre, pre)
        p, lo, hi, _ = ratio_boot(se, sc, seed=50 + pre)
        out[f"PRE{pre}"], out[f"PRE{pre}_lo"], out[f"PRE{pre}_hi"] = p, lo, hi
    # M5 daily share
    m7, m16 = mod_of("07:00"), mod_of("16:00")
    day_e = win_sum(R2[ie], m7, m16 - m7, minfrac=0.8)
    day_c = win_sum(R2[ic], m7, m16 - m7, minfrac=0.8)
    h_e = win_sum(R2[ie], t0, 60)
    h_c = win_sum(R2[ic], t0, 60)
    sh_e, sh_c = h_e / day_e, h_c / day_c
    out["share_e"], out["share_c"] = np.nanmean(sh_e), np.nanmean(sh_c)
    p, lo, hi, _ = ratio_boot(day_e, day_c, seed=77)
    out["dayVR"], out["dayVR_lo"], out["dayVR_hi"] = p, lo, hi
    return out


def pr_block(o, full=True):
    s = (f"  {o['name']:<34} n_ev={o['n_event']:3d} n_ctl={o['n_control']:4d} | R0 {fmt(o['R0'])} [{fmt(o['R0_lo'])}, {fmt(o['R0_hi'])}]"
         f" med {fmt(o['R0med'])} [{fmt(o['R0med_lo'])}, {fmt(o['R0med_hi'])}]")
    print(s)
    ks = KS if full else [1, 5]
    print("      VR(k): " + "; ".join(f"k={k}: {fmt(o[f'VR{k}'])} [{fmt(o[f'VR{k}_lo'])}, {fmt(o[f'VR{k}_hi'])}] n={o[f'VR{k}_n']}" for k in ks))
    if full:
        print(f"      excess-decay C(1)={fmt(o['C1'])}  k50={o['k50']} k80={o['k80']} [boot {fmt(o['k80_lo'],0)}, {fmt(o['k80_hi'],0)}] k90={o['k90']}"
              f"  | C(5)={fmt(o['C'][4])} C(15)={fmt(o['C'][14])} C(30)={fmt(o['C'][29])} C(60)={fmt(o['C'][59])} C(120)={fmt(o['C'][119])}")
        print(f"      pre-release VR [t0-30,t0) {fmt(o['PRE30'])} [{fmt(o['PRE30_lo'])}, {fmt(o['PRE30_hi'])}];"
              f" [t0-5,t0) {fmt(o['PRE5'])} [{fmt(o['PRE5_lo'])}, {fmt(o['PRE5_hi'])}]")
        print(f"      share of 07:00-16:00 variance in [t0,t0+60): event {fmt(o['share_e'],3)} vs control {fmt(o['share_c'],3)};"
              f" 07:00-16:00 total variance event/control {fmt(o['dayVR'])} [{fmt(o['dayVR_lo'])}, {fmt(o['dayVR_hi'])}]")


def main():
    rows = []
    print("T2 conditional event study. Fetched calendar: events/events.csv. Bootstrap B=2000, event and control days resampled independently.")
    # ---------------- S1 primary
    d = load_1m(S1[0], S1[1], S1[2])
    G, R = mats(d)
    dates = list(G.index)
    res = {}
    print(f"\n=== S1 NQL 1m {S1[1]}..{S1[2]}: {len(dates)} weekdays")
    t0830, t1400 = mod_of("08:30"), mod_of("14:00")
    for kind, t0, excl in [("CPI", t0830, ["CPI", "NFP", "FOMC"]), ("NFP", t0830, ["CPI", "NFP", "FOMC"]),
                           ("FOMC", t1400, ["FOMC", "FOMC_MINUTES"]), ("FOMC_MINUTES", t1400, ["FOMC", "FOMC_MINUTES"])]:
        evd, ctl = day_sets(dates, [kind], excl, S1[1], S1[2])
        o = event_block(f"S1 NQL {kind}", G, R, evd, ctl, t0)
        res[kind] = o
        pr_block(o)
        rows.append({k: v for k, v in o.items() if not isinstance(v, np.ndarray)})
    # SEP vs non-SEP FOMC (descriptive)
    sep = set(EV[(EV.kind == "FOMC") & (EV.sep)].date)
    evd, ctl = day_sets(dates, ["FOMC"], ["FOMC", "FOMC_MINUTES"], S1[1], S1[2])
    for lab, sub in [("SEP", [x for x in evd if x in sep]), ("non-SEP", [x for x in evd if x not in sep])]:
        o = event_block(f"S1 NQL FOMC {lab}", G, R, sub, ctl, t1400, full=False)
        pr_block(o, full=False)
    # by year (descriptive)
    for y in [2023, 2024, 2025]:
        for kind, t0, excl in [("CPI", t0830, ["CPI", "NFP", "FOMC"]), ("NFP", t0830, ["CPI", "NFP", "FOMC"]),
                               ("FOMC", t1400, ["FOMC", "FOMC_MINUTES"])]:
            dy = [x for x in dates if x.year == y]
            evd, ctl = day_sets(dy, [kind], excl, S1[1], S1[2])
            o = event_block(f"S1 NQL {kind} {y}", G, R, evd, ctl, t0, full=False)
            pr_block(o, full=False)
    # save decay curves
    pd.DataFrame({k: res[k]["C"] for k in ["CPI", "NFP", "FOMC", "FOMC_MINUTES"]}, index=np.arange(1, 181)).to_csv(f"{OUT}/t2_decay_C.csv")
    pd.DataFrame({k: res[k]["e"] for k in ["CPI", "NFP", "FOMC", "FOMC_MINUTES"]}, index=np.arange(0, 180)).to_csv(f"{OUT}/t2_decay_e.csv")

    # ---------------- H2 verdicts (Holm within H2)
    print("\n=== H2 verdicts (S1 VR(1) CI lower > 2 for CPI/NFP/FOMC; CL S2 EIA R0 CI lower > 1.5). One-sided bootstrap p, Holm within H2.")
    pv, labs, passes = [], [], []
    for kind in ["CPI", "NFP", "FOMC"]:
        bs = res[kind]["VR1_boot"]
        pv.append((np.sum(bs <= 2.0) + 1) / (len(bs) + 1))
        labs.append(kind)
        passes.append(res[kind]["VR1_lo"] > 2)

    # ---------------- S2 EIA (CL, HO, RB)
    print(f"\n=== S2 EIA (CL, HO, RB) {S2_RANGE[0]}..{S2_RANGE[1]}")
    eia = EV[(EV.kind == "EIA") & (EV.date >= S2_RANGE[0]) & (EV.date <= S2_RANGE[1])]
    eia_res = {}
    for s in ["CL", "HO", "RB"]:
        x = load_1m(s, S2_RANGE[0], S2_RANGE[1])
        Gs, Rs = mats(x)
        ds = list(Gs.index)
        ev_days = [(r.date, mod_of(r.time_et)) for r in eia.itertuples() if r.date in set(ds)]
        evdates = set(e for e, _ in ev_days)
        ctl = [x_ for x_ in ds if x_ not in evdates]
        Gm, Rm = Gs.to_numpy(float), Rs.to_numpy(float)
        ic = np.array([Gs.index.get_loc(c) for c in ctl])
        ge = np.array([Gm[Gs.index.get_loc(e), m] for e, m in ev_days])
        gc_by_m = {m: Gm[ic, m] for m in set(m for _, m in ev_days)}
        # ratio of means: event bars vs pooled control bars at each event's minute (weighted by event count)
        gc = np.concatenate([gc_by_m[m] for _, m in ev_days])
        p, lo, hi, bs = ratio_boot(ge, gc, seed=5)
        # VR(5) with own minute
        R2 = Rm ** 2
        se = np.array([win_sum(R2[[Gs.index.get_loc(e)]], m, 5)[0] for e, m in ev_days])
        sc = np.concatenate([win_sum(R2[ic], m, 5) for _, m in ev_days])
        p5, lo5, hi5, _ = ratio_boot(se, sc, seed=6)
        eia_res[s] = (p, lo, hi, bs)
        print(f"  {s}: n_ev={len(ev_days)} (12:00 exceptions: {sum(1 for _, m in ev_days if m == 720)}) n_ctl={len(ctl)} | R0 {fmt(p)} [{fmt(lo)}, {fmt(hi)}] | VR(5) {fmt(p5)} [{fmt(lo5)}, {fmt(hi5)}]")
        rows.append(dict(name=f"S2 {s} EIA", n_event=len(ev_days), n_control=len(ctl), R0=p, R0_lo=lo, R0_hi=hi, VR5=p5, VR5_lo=lo5, VR5_hi=hi5))
    bs = eia_res["CL"][3]
    pv.append((np.sum(bs <= 1.5) + 1) / (len(bs) + 1))
    labs.append("EIA(CL)")
    passes.append(eia_res["CL"][1] > 1.5)
    h = st.holm(pv)
    rej = h["reject"] if isinstance(h, dict) else h[0]
    padj = h["p_adj"] if isinstance(h, dict) else h[1]
    for lab, p_, pa, rj, ps in zip(labs, pv, padj, rej, passes):
        print(f"  H2-{lab}: CI rule {'PASS' if ps else 'FAIL'}; one-sided p={p_:.4f} Holm p={pa:.4f} -> {'PASS' if (ps and rj) else 'FAIL'}")

    # design rule
    print("\n=== Design rule (fixed in PREREG): post window = smallest k in {5,15,30,60,90,120} with C(k) >= 0.8 on S1; pre = 5 unless [t0-5,t0) VR CI lower > 1.5 -> 15")
    for kind in ["CPI", "NFP", "FOMC"]:
        C = res[kind]["C"]
        post = next((k for k in [5, 15, 30, 60, 90, 120] if np.isfinite(C[k - 1]) and C[k - 1] >= 0.8), ">120")
        pre = 15 if res[kind]["PRE5_lo"] > 1.5 else 5
        print(f"  {kind}: post window {post} min, pre window {pre} min  (C(k): " + ", ".join(f"{k}:{fmt(C[k-1])}" for k in [5, 15, 30, 60, 90, 120]) + ")")

    # ---------------- S2 cross-asset (descriptive)
    print(f"\n=== S2 cross-asset, descriptive (n = 3 CPI, 3 NFP, 2 FOMC) {S2_RANGE[0]}..{S2_RANGE[1]}")
    for s in ["ES", "NQ", "YM", "RTY", "CL", "GC", "SI", "HG", "ZN", "ZT", "ZB", "6E", "6J", "HO", "RB"]:
        try:
            x = load_1m(s, S2_RANGE[0], S2_RANGE[1])
        except Exception as e:  # noqa
            print("  skip", s, e)
            continue
        Gs, Rs = mats(x)
        ds = list(Gs.index)
        line = f"  {s:<4}"
        for kind, t0, excl in [("CPI", t0830, ["CPI", "NFP", "FOMC"]), ("NFP", t0830, ["CPI", "NFP", "FOMC"]), ("FOMC", t1400, ["FOMC", "FOMC_MINUTES"])]:
            evd, ctl = day_sets(ds, [kind], excl, S2_RANGE[0], S2_RANGE[1])
            if len(evd) == 0:
                line += f" | {kind}: n=0"
                continue
            o = event_block(f"S2 {s} {kind}", Gs, Rs, evd, ctl, t0, full=False)
            line += f" | {kind} n={o['n_event_bar']}: R0 {fmt(o['R0'],1)} VR5 {fmt(o['VR5'],1)} [{fmt(o['VR5_lo'],1)}, {fmt(o['VR5_hi'],1)}]"
            rows.append({k: v for k, v in o.items() if not isinstance(v, np.ndarray)})
        print(line)

    # ---------------- S3 BTC (descriptive)
    print(f"\n=== S3 BTC 1m weekdays {S3[1]}..{S3[2]} (descriptive)")
    b = load_1m(S3[0], S3[1], S3[2])
    Gb, Rb = mats(b)
    ds = list(Gb.index)
    for kind, t0, excl in [("CPI", t0830, ["CPI", "NFP", "FOMC"]), ("NFP", t0830, ["CPI", "NFP", "FOMC"]), ("FOMC", t1400, ["FOMC", "FOMC_MINUTES"])]:
        evd, ctl = day_sets(ds, [kind], excl, S3[1], S3[2])
        o = event_block(f"S3 BTC {kind}", Gb, Rb, evd, ctl, t0, full=True)
        pr_block(o)
        rows.append({k: v for k, v in o.items() if not isinstance(v, np.ndarray)})

    # ---------------- M6 S4 1h replication of x1_implied_vol
    print("\n=== M6 S4 1h (2025-03-21..2026-04-15): Parkinson variance of the NY hour bar containing t0, event / control")
    for s in ["ES", "NQ"]:
        h = load_1h(s, "2025-03-21", "2026-04-15")
        h["date"] = pd.to_datetime(h.ny.dt.date)
        h["hr"] = h.ny.dt.hour
        h = h[h.ny.dt.dayofweek < 5]
        pk = np.log(h.high.astype(float) / h.low.astype(float)) ** 2 / (4 * np.log(2))
        h = h.assign(pk=pk)
        for kind, hr, excl in [("CPI", 8, ["CPI", "NFP", "FOMC"]), ("NFP", 8, ["CPI", "NFP", "FOMC"]),
                               ("CPI+NFP", 8, ["CPI", "NFP", "FOMC"]), ("FOMC", 14, ["FOMC", "FOMC_MINUTES"])]:
            kinds = ["CPI", "NFP"] if kind == "CPI+NFP" else [kind]
            hh = h[h.hr == hr]
            ds = list(hh.date.unique())
            evd, ctl = day_sets(ds, kinds, excl, "2025-03-21", "2026-04-15")
            xe = hh[hh.date.isin(evd)].pk.to_numpy()
            xc = hh[hh.date.isin(ctl)].pk.to_numpy()
            p, lo, hi, _ = ratio_boot(xe, xc, seed=8)
            pm, lom, him, _ = ratio_boot(xe, xc, seed=9, stat="median")
            print(f"  {s} {kind:<8} {hr:02d}:00 bar: n_ev={len(xe)} n_ctl={len(xc)} | mean ratio {fmt(p)} [{fmt(lo)}, {fmt(hi)}] | median ratio {fmt(pm)} [{fmt(lom)}, {fmt(him)}]")
            rows.append(dict(name=f"S4 {s} 1h {kind}", n_event=len(xe), n_control=len(xc), R0=p, R0_lo=lo, R0_hi=hi, R0med=pm, R0med_lo=lom, R0med_hi=him))
    pd.DataFrame(rows).to_csv(f"{OUT}/t2_events.csv", index=False)


if __name__ == "__main__":
    main()
