"""E12 Part 1 (pre-registration A4): available move over H bars vs round-trip cost -> cost-to-move ratio table.
AM = |C[t+H]-C[t]|; MFE_dir = pooled {max H[t+1..t+H]-C[t], C[t]-min L[t+1..t+H]}; units ticks (futures) or bp (BTC).
CMR_AM = c/median(AM); CMR_MFE = c/median(MFE_dir). Valid windows only (A4). CIs: session-day cluster bootstrap
(200 reps) of the median, H = 12, overall cells."""
import sys
import numpy as np
import pandas as pd
import e12lib as L

GV = int(sys.argv[1]) if len(sys.argv) > 1 else 1
TFS = ["1m", "5m", "15m", "1h"]
INSTRS = ["NQ", "MNQ", "ES", "MES", "YM", "RTY", "GC", "CL", "BTC"]
HS = [3, 12, 60]
CROSS = [("NQ", "C1M", "1m"), ("NQ", "C1M", "5m"), ("NQ", "C1M", "15m"), ("NQ", "C1H", "1h"), ("MNQ", "C1H", "1h"),
         ("CL", "C1H", "1h"), ("ES", "C1M", "1h"), ("YM", "C1M", "1h"), ("RTY", "C1M", "1h"), ("NQ", "C1M", "1h")]
rng = np.random.default_rng(20261129)
_D = {}


def data(src, ser, tf):
    k = (src, ser, tf)
    if k not in _D:
        d = L.load_series(src, ser, tf, guard_version=GV)
        o, h, l, c = (d[x].values.astype(float) for x in ("open", "high", "low", "close"))
        atr, _ = L.wilder_atr(h, l, c, 14)
        fx = {H: L.fwd_extremes(h, l, H) for H in HS}
        _D[k] = (d, c, atr, fx)
    return _D[k]


def stats(instr, am, mfe2, atr_u, c_u, extra):
    r = dict(extra)
    r.update(n=len(am), atr_med=np.median(atr_u), am_med=np.median(am), am_atr_med=np.median(am / atr_u),
             mfe_med=np.median(mfe2), cost=c_u, cost_atr_med=np.median(c_u / atr_u),
             cmr_am=c_u / np.median(am), cmr_mfe=c_u / np.median(mfe2),
             p_am_lt_c=np.mean(am < c_u), p_mfe_lt_c=np.mean(mfe2 < c_u), p_atr_lt_c=np.mean(atr_u < c_u))
    return r


rows, srows, hrows = [], [], []
cells = [(i, L.primary_source(i, tf), tf, "primary") for i in INSTRS for tf in TFS] + [(i, s, tf, "cross") for i, s, tf in CROSS]
for instr, src, tf, role in cells:
    ser = L.INSTR[instr]["series"]
    d, c, atr, fx = data(src, ser, tf)
    pct = L.INSTR[instr].get("pct", False)
    unit = c * 1e-4 if pct else np.full(len(c), L.INSTR[instr]["tick"])
    for scen in ("BASE", "LOW", "STRESS"):
        c_u = L.cost_units(instr, scen)
        for H in HS:
            if scen != "BASE" and H != 12:
                continue
            ok = L.window_valid(d, H) & np.isfinite(atr) & (atr > 0)
            mx, mn = fx[H]
            idx = np.flatnonzero(ok)
            cH = np.r_[c[H:], np.full(H, np.nan)]
            am = np.abs(cH[idx] - c[idx]) / unit[idx]
            up = (mx[idx] - c[idx]) / unit[idx]
            dn = (c[idx] - mn[idx]) / unit[idx]
            atr_u = atr[idx] / unit[idx]
            mfe2 = np.r_[up, dn]
            base = dict(instr=instr, src=src, tf=tf, role=role, H=H, scen=scen, unit="bp" if pct else "tick",
                        start=str(d.ts.iloc[idx[0]].date()), end=str(d.ts.iloc[idx[-1]].date()))
            r = stats(instr, am, mfe2, atr_u, c_u, base)
            r["mfe_atr_med"] = np.median(mfe2 / np.r_[atr_u, atr_u])
            if H == 12 and scen == "BASE":
                # session-day cluster bootstrap of median(AM) and median(MFE_dir)
                sess = d.sess.values[idx]
                _, inv = np.unique(sess, return_inverse=True)
                nd = inv.max() + 1
                order = np.argsort(inv, kind="stable")
                starts = np.r_[0, np.cumsum(np.bincount(inv, minlength=nd))]
                bam, bmf = [], []
                for _ in range(200):
                    pick = rng.integers(0, nd, nd)
                    ii = np.concatenate([order[starts[k]:starts[k + 1]] for k in pick])
                    bam.append(np.median(am[ii]))
                    bmf.append(np.median(np.r_[up[ii], dn[ii]]))
                r["days"] = nd
                r["cmr_am_lo"], r["cmr_am_hi"] = c_u / np.percentile(bam, 97.5), c_u / np.percentile(bam, 2.5)
                r["cmr_mfe_lo"], r["cmr_mfe_hi"] = c_u / np.percentile(bmf, 97.5), c_u / np.percentile(bmf, 2.5)
            rows.append(r)
            if scen == "BASE":
                hrs = d.hour.values[idx]
                ses = L.session_of_hour(hrs)
                for s in ("ASIA", "LONDON", "NY_AM", "NY_PM", "THIN"):
                    m = ses == s
                    if m.sum() < 30:
                        continue
                    rr = stats(instr, am[m], np.r_[up[m], dn[m]], atr_u[m], c_u, dict(base, session=s))
                    srows.append(rr)
                for hh in range(24):
                    m = hrs == hh
                    if m.sum() < 30:
                        continue
                    rr = stats(instr, am[m], np.r_[up[m], dn[m]], atr_u[m], c_u, dict(base, hour=hh))
                    hrows.append(rr)
    print(instr, src, tf, "done", flush=True)

sfx = "" if GV == 1 else "_g2"
P = pd.DataFrame(rows)
P.to_csv(L.RES + f"/p1_cmr{sfx}.csv", index=False, float_format="%.5g")
pd.DataFrame(srows).to_csv(L.RES + f"/p1_cmr_session{sfx}.csv", index=False, float_format="%.5g")
pd.DataFrame(hrows).to_csv(L.RES + f"/p1_cmr_hour{sfx}.csv", index=False, float_format="%.5g")
m = (P.H == 12) & (P.scen == "BASE")
cols = ["instr", "src", "tf", "role", "n", "days", "unit", "atr_med", "am_med", "mfe_med", "mfe_atr_med", "cost",
        "cost_atr_med", "cmr_am", "cmr_am_lo", "cmr_am_hi", "cmr_mfe", "p_mfe_lt_c", "p_atr_lt_c"]
print(P.loc[m, cols].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
