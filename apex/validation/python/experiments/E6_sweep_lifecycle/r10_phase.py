# R10 red-team (E6), 2026-12-03: sampling-phase sensitivity of the approach band (A.4-5) and expiry (A.4-6 a).
# Live levels are sampled every 5 bars (t % 5 == 0). Overlapping 20-bar outcomes make the 5 possible phases different
# subsamples of the same process; the day-block bootstrap does not include the choice of phase. The BTC DST fix shifted
# BTC's phase after each fall-back and moved several 1h approach / expiry numbers. This script re-samples every dataset at
# the phases 0..4 (phase 0 = the pipeline), recomputes the A.4-5 / A.4-6(a) estimands with the pipeline's own functions
# (analyze.approach, analyze.expiry_reach) and applies the pre-registered decision rules per phase.
# Output: out/r10/phase.txt, out/r10/phase.json
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
import analyze as AN

HS = AN.HS
lines = []
P_ = lambda *a: (lines.append(" ".join(str(x) for x in a)), print(" ".join(str(x) for x in a), flush=True))


def samples(name, tf, o, phase):
    df = L.load(name, tf)
    b = o["bars"]; h, l, c, atr, seg = b["high"], b["low"], b["close"], b["atr"], b["seg"]
    n = len(c); lab = b["lab"]; day = b["day"]; dates = b["dates"]; oos_first = o["oos_first"]
    cand = L.build_candidates(df)
    cap = max(2_000_000, n * 60)
    r = L.simulate(h, l, c, atr, seg, cand.avail.values.astype(np.int64), cand.side.values.astype(np.int64),
                   cand.price.values.astype(float), cand.src.values.astype(np.int64), cand.tier.values.astype(float),
                   L.MERGE_TOL, L.EJECT_ATR, L.MAX_AGE, 5, 6.0, cap, phase)
    s_lv, s_t, s_px, s_d, s_src, ns = r[8], r[9], r[10], r[11], r[12], r[13]
    assert np.array_equal(r[4], o["lv"].reason.values)          # identical lifecycle
    s_lv, s_t, s_px, s_d, s_src = s_lv[:ns], s_t[:ns], s_px[:ns], s_d[:ns], s_src[:ns]
    lv = o["lv"]
    sm = pd.DataFrame({"lv": s_lv, "t": s_t, "px": s_px, "d": s_d.astype(np.float32)})
    sm["side"] = lv.side.values[s_lv].astype(np.int8)
    sm["src"] = s_src.astype(np.int8)
    sm["age_bars"] = (s_t - lv.avail.values[s_lv]).astype(np.int32)
    sm["age_days"] = (day[s_t] - day[lv.avail.values[s_lv]]).astype(np.int32)
    sm["date"] = dates[s_t]
    spl = lab[s_t].copy(); spl[(spl == 0) & (s_t + 20 >= oos_first)] = -2
    sm["split"] = spl.astype(np.int8)
    for H in HS:
        fmx, fmn = L.fwd_ext(h, l, seg, H)
        rr = np.where(sm.side.values == 1, fmx[s_t] > s_px, fmn[s_t] < s_px)
        sm[f"r{H}"] = np.where(np.isfinite(fmx[s_t]), rr, -1).astype(np.int8)
    return sm


def expiry_side(B, objs, sp):
    """A.4-6(a) with the PRE-REGISTERED side-specific baseline S_up / S_down (see C14, r10_sideS.py)."""
    rows = []
    for nm, o in objs.items():
        b = o["bars"]
        fmx, fmn = L.fwd_ext(b["high"], b["low"], b["seg"], 20)
        up = (fmx - b["close"]) / b["atr"]; dn = (b["close"] - fmn) / b["atr"]
        m = (b["bar_split"] == sp) & np.isfinite(up) & np.isfinite(dn)
        uu, dd = np.sort(up[m]), np.sort(dn[m])
        sm = o["sm"]
        k = (sm.split.values == sp) & (sm.d.values >= 0.25) & (sm.d.values <= 4.0) & (sm.r20.values >= 0)
        x = sm[k]; d = x.d.values.astype(float)
        S = np.where(x.side.values == 1, 1.0 - np.searchsorted(uu, d, side="right") / len(uu),
                     1.0 - np.searchsorted(dd, d, side="right") / len(dd))
        rows.append(pd.DataFrame({"edge": x.r20.values - S, "age_days": x.age_days.values, "date": x.date.values}))
    X = pd.concat(rows, ignore_index=True)
    out = {"days": []}
    for lo, hi, lab in AN.AGE_DAYS:
        mm = (X.age_days.values >= lo) & (X.age_days.values <= hi)
        if mm.sum() < 30:
            out["days"].append({"bucket": lab, "n": int(mm.sum())}); continue
        e, eb = AN.ratio(B, X.date.values[mm], X.edge.values[mm], np.ones(mm.sum()))
        out["days"].append({"bucket": lab, "n": int(mm.sum()), "edge": e, "ci": L.pci(eb)})
    return out


def rule(ex):
    """A.4-6(a): first age bucket with edge <= -2 pp and CI upper < 0 in BOTH IS and OOS."""
    for a, b in zip(ex["IS"]["days"], ex["OOS"]["days"]):
        if "edge" in a and "edge" in b and a["edge"] <= -0.02 and a["ci"][1] < 0 and b["edge"] <= -0.02 and b["ci"][1] < 0:
            return a["bucket"]
    return "none"


res = {}
for tf in (sys.argv[1:] or L.TFS):
    objs = AN.load_family(tf)
    alld = np.unique(np.concatenate([o["bars"]["dates"] for o in objs.values()]))
    B = AN.Boot(alld, 1 if tf == "5m" else 2)
    res[tf] = {}
    for ph in range(5):
        o2 = {}
        for nm, o in objs.items():
            oo = dict(o)
            oo["sm"] = o["sm"] if ph == 0 else samples(nm, tf, o, ph)
            o2[nm] = oo
        ap = {spl: AN.approach(B, o2, sp) for spl, sp in (("IS", 0), ("OOS", 1))}
        ex = {spl: AN.expiry_reach(B, o2, sp) for spl, sp in (("IS", 0), ("OOS", 1))}
        for spl in ap:
            for H in HS:
                for k in list(ap[spl][H]):
                    if k.startswith("_b_"):
                        del ap[spl][H][k]
        dec = rule(ex)
        exs = {spl: expiry_side(B, o2, sp) for spl, sp in (("IS", 0), ("OOS", 1))}
        dec_s = rule(exs)
        res[tf][ph] = {"approach": ap, "expiry": ex, "rule": dec, "expiry_side": exs, "rule_side": dec_s}
        edges = [ap[spl][H][f"edge_{bd}"]["edge"] for spl in ap for H in HS for bd in ("1-2", "2-4", "4-6")]
        mind = min((b["edge"], spl, b["bucket"], b["ci"][1]) for spl in ex for b in ex[spl]["days"] if "edge" in b)
        P_(f"{tf} phase {ph}: side-specific S (pre-registered) rule -> {dec_s}; IS " + " ".join(
            f"{b['bucket']}:{100 * b['edge']:+.1f}[{100 * b['ci'][1]:+.2f}]" for b in exs['IS']['days'] if 'edge' in b) + " | OOS " + " ".join(
            f"{b['bucket']}:{100 * b['edge']:+.1f}[{100 * b['ci'][1]:+.2f}]" for b in exs['OOS']['days'] if 'edge' in b))
        P_(f"{tf} phase {ph}: pooled-S expiry (a) rule -> {dec}; most negative age edge {100 * mind[0]:+.1f} ({mind[1]} {mind[2]}, CI upper "
           f"{100 * mind[3]:+.2f}); IS edges " + " ".join(f"{b['bucket']}:{100 * b['edge']:+.1f}[{100 * b['ci'][1]:+.1f}]" for b in ex['IS']['days'] if 'edge' in b)
           + " | OOS " + " ".join(f"{b['bucket']}:{100 * b['edge']:+.1f}[{100 * b['ci'][1]:+.1f}]" for b in ex['OOS']['days'] if 'edge' in b)
           + f" | d50 H10 IS {ap['IS'][10]['d50_level']:.3f} OOS {ap['OOS'][10]['d50_level']:.3f}; d80 H10 IS {ap['IS'][10]['d80_level']:.3f}; "
           f"d50 H20 OOS {ap['OOS'][20]['d50_level']:.3f}; beta IS {ap['IS']['beta_level']['beta']:.3f} "
           f"{np.round(ap['IS']['beta_level']['ci'], 3).tolist()} OOS {ap['OOS']['beta_level']['beta']:.3f}; "
           f"level - S beyond 1 ATR [{100 * min(edges):+.1f}, {100 * max(edges):+.1f}]")
P_("== universality (A.8: the three per-TF IS CIs share a common value) per phase")
tfs = list(res)
if len(tfs) == 3:
    for ph in range(5):
        flags = []
        for lev in (50, 80):
            for H in HS:
                cis = [res[tf][ph]["approach"]["IS"][H][f"d{lev}_level_ci"] for tf in tfs]
                ok = max(c[0] for c in cis) <= min(c[1] for c in cis)
                flags.append(f"d{lev}(H={H}) {'Y' if ok else 'N'}")
        cis = [res[tf][ph]["approach"]["IS"]["beta_level"]["ci"] for tf in tfs]
        flags.append(f"beta {'Y' if max(c[0] for c in cis) <= min(c[1] for c in cis) else 'N'}")
        P_(f"  phase {ph}: " + ", ".join(flags))
json.dump(res, open(L.OUT + "r10/phase.json", "w"), default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
open(L.OUT + "r10/phase.txt", "w").write("\n".join(lines) + "\n")
