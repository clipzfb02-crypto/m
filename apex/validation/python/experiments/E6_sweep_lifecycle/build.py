# Build per-dataset objects for E6: bars, levels (engine-faithful lifecycle), first trade-through events with path
# features, matched placebo events, sampled live levels (approach / expiry), the liqEvt replay and multi-hit counts.
# No outcome statistics are computed here.
import math, pickle, sys, time
import numpy as np, pandas as pd
import e6lib as L

HS = (3, 5, 10, 20)


def liq_replay(n, atr, close, ev_ts, ev_side, ev_P, ev_tier, ev_zone, ev_idx):
    """DOL v2 liqEvt: decay 0.5^(1/24) per confirmed bar; for each hit pool (newest created first) evt = HOLD +1 /
    REJECT -1 / else 0 (directional), liqEvt = clamp(liqEvt + evt*tier) sequentially. Dedup: one event per side
    per bar, the hit with the largest |evt*tier| (ICT-9 de-duplication), added once."""
    dec = 0.5 ** (1.0 / L.LIQ_HL)
    order = np.lexsort((-ev_idx, ev_ts))
    ts_s = ev_ts[order]
    br = np.r_[0, np.flatnonzero(np.diff(ts_s)) + 1, len(ts_s)]
    starts = {int(ts_s[br[i]]): (br[i], br[i + 1]) for i in range(len(br) - 1)}
    a = b = 0.0
    rows = []
    sumraw_all = []
    for t in range(n):
        if not (atr[t] > 0):
            continue
        a *= dec; b *= dec
        if t not in starts:
            continue
        i0, i1 = starts[t]
        a0, b0 = a, b
        evB = evS = 0.0
        raw = 0.0; nB = nS = 0; nev = 0
        for q in order[i0:i1]:
            s = ev_side[q]; P = ev_P[q]; z = ev_zone[q]
            if s == 1:
                evt = 1 if close[t] > P + z else (-1 if close[t] < P else 0)
                nB += 1
            else:
                evt = -1 if close[t] < P - z else (1 if close[t] > P else 0)
                nS += 1
            sv = evt * ev_tier[q]
            raw += sv
            nev += evt != 0
            a = min(1.0, max(-1.0, a + sv))
            if s == 1:
                if abs(sv) > abs(evB):
                    evB = sv
            else:
                if abs(sv) > abs(evS):
                    evS = sv
        b = min(1.0, max(-1.0, b + evB + evS))
        rows.append((t, nB, nS, nev, raw, evB + evS, a - a0, b - b0, a, b, a0, b0))
    return pd.DataFrame(rows, columns=["t", "nB", "nS", "nev", "raw_sum", "raw_dd", "d_sum", "d_dd", "liq_sum",
                                       "liq_dd", "pre_sum", "pre_dd"])


def build(name, tf, nrep_seed=0):
    t0 = time.time()
    df = L.load(name, tf)
    n = len(df)
    lab, oos_first = L.split_labels(df)
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    atr = df.atr.values.astype(float); seg = df.seg.values.astype(np.int64)
    day = df.day.values; dates = df.dayk.dt.strftime("%Y-%m-%d").values
    cand = L.build_candidates(df)
    cap = max(2_000_000, n * 60)
    (price, tier, src, end, reason, merged_into, nshift, nmerge, s_lv, s_t, s_px, s_d, s_src, ns,
     sh_lv, sh_t, sh_px) = L.simulate(
        h, l, c, atr, seg, cand.avail.values.astype(np.int64), cand.side.values.astype(np.int64),
        cand.price.values.astype(float), cand.src.values.astype(np.int64), cand.tier.values.astype(float),
        L.MERGE_TOL, L.EJECT_ATR, L.MAX_AGE, 5, 6.0, cap)
    if ns > cap:
        raise RuntimeError("sample capacity exceeded")
    lv = cand.copy()
    lv["price0"] = cand.price.values            # price at creation (R10: for as-of lookups; `price` is the final price)
    lv["price"] = price; lv["tier"] = tier; lv["src"] = src; lv["end"] = end; lv["reason"] = reason
    lv["merged_into"] = merged_into; lv["nshift"] = nshift; lv["nmerge"] = nmerge
    lv["src0"] = cand.src.values
    lv["zone"] = L.ZONE_ATR * atr[lv.avail.values]
    lv["idx"] = np.arange(len(lv))

    # ------------------------------------------------------------------ events (first strict trade-through)
    ev = lv[lv.reason == 1].copy()
    ev["ts"] = ev.end.values.astype(np.int64)
    ev = ev[ev.ts >= 1]
    ev["A"] = atr[ev.ts.values - 1]
    ev = ev[np.isfinite(ev.A) & (ev.A > 0)].reset_index(drop=True)
    ts = ev.ts.values; P = ev.price.values; s = ev.side.values.astype(np.int64); A = ev.A.values
    (gap, pen0, c0, cens, first_in, mp_rec, z20, dmax2, ba2, navail, mp20, wick) = L.event_paths(
        o, h, l, c, seg, ts, P, s, A, L.KMAX)
    for k, v in (("gap", gap), ("pen0", pen0), ("c0", c0), ("cens", cens), ("first_in", first_in),
                 ("mp_rec", mp_rec), ("z20", z20), ("dmax2", dmax2), ("ba2", ba2), ("navail", navail),
                 ("mp20", mp20), ("wick", wick)):
        ev[k] = v
    ev["age_bars"] = ts - ev.avail.values
    ev["age_days"] = day[ts] - day[ev.avail.values]
    ev["origin_ok"] = ev.origin.values <= ts - 10
    ev["date"] = dates[ts]
    ev["split"] = lab[ts]
    ev.loc[(ev.split == 0) & (ts + L.PURGE >= oos_first), "split"] = -2  # purged
    ev["sbk"] = df.sbk.values[ts]
    ev["a_off"] = s * (P - c[ts - 1]) / A
    # multi-hit counts on the bar (all sources, after merge), per side and total
    cnt_side = ev.groupby(["ts", "side"]).size().rename("n_side")
    ev = ev.join(cnt_side, on=["ts", "side"])
    cnt_bar = ev.groupby("ts").size().rename("n_bar")
    ev = ev.join(cnt_bar, on="ts")
    # spread of same-side pools hit on the bar (ATR units)
    spr = ev.groupby(["ts", "side"]).price.agg(lambda x: x.max() - x.min()).rename("spread_px")
    ev = ev.join(spr, on=["ts", "side"])
    ev["spread_atr"] = ev.spread_px / ev.A

    # ------------------------------------------------------------------ liqEvt replay
    lq = liq_replay(n, atr, c, ev.ts.values, ev.side.values, ev.price.values, ev.tier.values, ev.zone.values,
                    ev.idx.values)
    lq["date"] = dates[lq.t.values]; lq["split"] = lab[lq.t.values]

    # ------------------------------------------------------------------ matched placebo events
    c1 = np.r_[np.nan, c[:-1]]; A1 = np.r_[np.nan, atr[:-1]]
    hm10 = pd.Series(h).shift(1).rolling(10).max().values
    lm10 = pd.Series(l).shift(1).rolling(10).min().values
    seg_ok = np.zeros(n, bool); seg_ok[10:] = seg[10:] == seg[:-10]
    valid = seg_ok & np.isfinite(A1) & (A1 > 0)
    uh10 = np.where(valid, (hm10 - c1) / A1, np.nan); uh = np.where(valid, (h - c1) / A1, np.nan)
    uo = np.where(valid, (o - c1) / A1, np.nan)
    dl10 = np.where(valid, (c1 - lm10) / A1, np.nan); dlw = np.where(valid, (c1 - l) / A1, np.nan)
    dov = np.where(valid, (c1 - o) / A1, np.nan)
    bar_split = lab.copy()
    bar_split[(lab == 0) & (np.arange(n) + L.PURGE >= oos_first)] = -2
    sbk = df.sbk.values
    nsb = int(sbk.max()) + 1
    gkey = np.where((bar_split >= 0) & valid, bar_split * 10 + sbk, -1)
    groups = sorted(set(gkey[gkey >= 0].tolist()))
    gid = {g: i for i, g in enumerate(groups)}
    rng = np.random.default_rng(12345)
    gbars, gstart, glen = [], [], []
    pos = 0
    for g in groups:
        b = np.flatnonzero(gkey == g); rng.shuffle(b)
        gbars.append(b); gstart.append(pos); glen.append(len(b)); pos += len(b)
    gbars = np.concatenate(gbars).astype(np.int64) if gbars else np.zeros(0, np.int64)
    elig = (~ev.gap.values) & ev.origin_ok.values & (ev.split.values >= 0)
    ev["placebo_elig"] = elig
    egrp = np.array([gid.get(int(sp * 10 + sb), -1) if el else -1
                     for sp, sb, el in zip(ev.split.values, ev.sbk.values, elig)], np.int64)
    pb = np.array([L.pen_bin(x) for x in ev.pen0.values], np.int64)
    mt = L.match_placebo(ev.a_off.values.astype(float), pb, s, egrp, ts, np.array(gstart, np.int64),
                         np.array(glen, np.int64), gbars, uh10, uh, uo, dl10, dlw, dov, 3, 400000, 777)
    pl_rows = []
    for e in range(len(ev)):
        for k in range(3):
            t1 = mt[e, k]
            if t1 >= 0:
                pl_rows.append((e, t1))
    pl = pd.DataFrame(pl_rows, columns=["real", "ts"])
    pl["side"] = ev.side.values[pl.real.values]
    pl["A"] = A1[pl.ts.values]
    pl["price"] = c1[pl.ts.values] + pl.side.values * ev.a_off.values[pl.real.values] * pl.A.values
    (gap2, pen02, c02, cens2, fi2, mpr2, z202, dm22, ba22, nav2, mp202, wick2) = L.event_paths(
        o, h, l, c, seg, pl.ts.values.astype(np.int64), pl.price.values, pl.side.values.astype(np.int64),
        pl.A.values, L.KMAX)
    for k, v in (("gap", gap2), ("pen0", pen02), ("c0", c02), ("cens", cens2), ("first_in", fi2), ("mp_rec", mpr2),
                 ("z20", z202), ("dmax2", dm22), ("ba2", ba22), ("navail", nav2), ("mp20", mp202), ("wick", wick2)):
        pl[k] = v
    pl["date"] = dates[pl.ts.values]; pl["split"] = bar_split[pl.ts.values]
    pl["age_days"] = ev.age_days.values[pl.real.values]; pl["age_bars"] = ev.age_bars.values[pl.real.values]
    pl["src"] = ev.src.values[pl.real.values]; pl["tier"] = ev.tier.values[pl.real.values]
    pl["n_side"] = 1; pl["sbk"] = sbk[pl.ts.values]

    # ------------------------------------------------------------------ sampled live levels
    s_lv, s_t, s_px, s_d, s_src = s_lv[:ns], s_t[:ns], s_px[:ns], s_d[:ns], s_src[:ns]
    sm = pd.DataFrame({"lv": s_lv, "t": s_t, "px": s_px, "d": s_d.astype(np.float32)})
    sm["side"] = lv.side.values[s_lv].astype(np.int8)
    sm["src"] = s_src.astype(np.int8)          # source at sample time (no look-ahead from later merges)
    sm["src_final"] = lv.src.values[s_lv].astype(np.int8)
    sm["age_bars"] = (s_t - lv.avail.values[s_lv]).astype(np.int32)
    sm["age_days"] = (day[s_t] - day[lv.avail.values[s_lv]]).astype(np.int32)
    sm["date"] = dates[s_t]
    spl = lab[s_t].copy()
    spl[(spl == 0) & (s_t + 20 >= oos_first)] = -2
    sm["split"] = spl.astype(np.int8)
    for H in HS:
        fmx, fmn = L.fwd_ext(h, l, seg, H)
        r = np.where(sm.side.values == 1, fmx[s_t] > s_px, fmn[s_t] < s_px)
        okw = np.isfinite(fmx[s_t])
        sm[f"r{H}"] = np.where(okw, r, -1).astype(np.int8)
    # distance-matched baseline S(d, H): excursion toward each side over all bars of the split (both sides pooled)
    Sx = {}
    for H in HS:
        fmx, fmn = L.fwd_ext(h, l, seg, H)
        up = (fmx - c) / atr; dn = (c - fmn) / atr
        for sp in (0, 1):
            m = (bar_split == sp) & np.isfinite(up) & np.isfinite(dn)  # IS bars are already purged (label -2)
            Sx[(H, sp)] = {"u": np.r_[up[m], dn[m]].astype(np.float32),
                           "date": np.r_[dates[m], dates[m]]}
    obj = {"name": name, "tf": tf, "n": n, "oos_first": oos_first,
           "bars": {"open": o, "high": h, "low": l, "close": c, "atr": atr, "seg": seg, "day": day, "dates": dates,
                    "lab": lab, "bar_split": bar_split, "sbk": sbk},
           "lv": lv, "ev": ev, "pl": pl, "sm": sm, "lq": lq, "S": Sx,
           # R10: merge-driven price shifts (level index, bar, new price), sorted by level then bar
           "lv_shift": pd.DataFrame({"lv": sh_lv, "t": sh_t, "px": sh_px}).sort_values(["lv", "t"], kind="stable")
                         .reset_index(drop=True)}
    pickle.dump(obj, open(L.OUT + f"obj_{name}_{tf}.pkl", "wb"), protocol=4)
    nrs = pd.Series(reason).value_counts().sort_index().to_dict()
    msg = (f"{tf} {name}: bars {n} cand {len(cand)} reasons {nrs} events {len(ev)} (gap {int(gap.sum())}) "
           f"placebo {len(pl)} for {int(elig.sum())} eligible (matched>=1: {int((mt[:, 0] >= 0).sum())}) "
           f"samples {ns} [{time.time() - t0:.1f}s]")
    print(msg, flush=True)
    return msg


if __name__ == "__main__":
    tfs = sys.argv[1:] or L.TFS
    msgs = []
    for tf in tfs:
        for nm in L.DATASETS[tf]:
            msgs.append(build(nm, tf))
    open(L.OUT + f"build_log_{'_'.join(tfs)}.txt", "w").write("\n".join(msgs) + "\n")
