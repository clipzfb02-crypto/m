"""E12 Part 2 (A5: structural stops, R:R) and Part 3 (A7: TQ metric, out-of-sample test) for one price series.
usage: e12_part23.py SRC SERIES TF [guard_version] [--p3]
Writes results/p2/<tag>.csv and (with --p3) out/p3/<tag>.npz (trade-level, all proxies; costs applied later per instrument).
The decision statistics are computed by e12_p3_summary.py from the saved trades."""
import os
import sys
import json
import numpy as np
import pandas as pd
import e12lib as L

sys.path.insert(0, L.E2DIR)
import e2features as E2F  # noqa: E402  (E2 pre-registered C1/C2 definitions, reused unchanged)

src, ser, tf = sys.argv[1], sys.argv[2], sys.argv[3]
GV = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else 1
DO_P3 = "--p3" in sys.argv
H = 12
TICK = {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10, "GC": 0.10, "CL": 0.01, "BTC": 5.0 if src == "MBT1M" else 0.01}
INSTRS = {"NQ": ["NQ", "MNQ"], "ES": ["ES", "MES"], "YM": ["YM"], "RTY": ["RTY"], "GC": ["GC"], "CL": ["CL"], "BTC": ["BTC"]}[ser]
tag = f"{ser}_{tf}_{src}" + ("" if GV == 1 else "_g2")
os.makedirs(L.RES + "/p2", exist_ok=True)
os.makedirs(L.OUT + "/p3", exist_ok=True)

d = L.load_series(src, ser, tf, guard_version=GV)
tick = TICK[ser]
F = L.base_features(d, tick)
G = E2F.compute_features(d)
raw = E2F.raw_states(G)
o, h, l, c, atr = F["o"], F["h"], F["l"], F["c"], F["atr"]
n = len(c)
elig = (np.arange(n) >= 100) & np.isfinite(atr) & (atr > 0)


def onsets(r):
    s = np.sign(r).astype(np.int64)
    prev = np.r_[0, s[:-1]]
    return np.where((s != 0) & (s != prev), s, 0)


cand = {"P1": onsets(raw["C1_STRUCT_MOM"]), "P2": onsets(raw["C2_SWEEP_RECLAIM"])}

# ---------------------------------------------------------------- Part 2: distributions over eligible bars
sess = d.sess.values
day_start = np.zeros(n, np.int64)
for t in range(1, n):
    day_start[t] = t if sess[t] != sess[t - 1] else day_start[t - 1]
buf1 = np.maximum(2 * tick, 0.10 * np.nan_to_num(atr))
sw_stop_l = np.full(n, np.nan)
sw_stop_s = np.full(n, np.nan)
for t in np.flatnonzero(G["sw_bull"]):
    a = max(day_start[t], t - 2)
    sw_stop_l[t] = l[a:t + 1].min() - buf1[t]
for t in np.flatnonzero(G["sw_bear"]):
    a = max(day_start[t], t - 2)
    sw_stop_s[t] = h[a:t + 1].max() + buf1[t]
mfe_all = []
mx, mn = L.fwd_extremes(h, l, H)
okw = L.window_valid(d, H) & elig
m_full = np.median(np.r_[(mx[okw] - c[okw]) / atr[okw], (c[okw] - mn[okw]) / atr[okw]])  # descriptive only


def p2_measures(instr, idx_l, idx_s, stop_l, stop_s, label):
    unit = c * 1e-4 if L.INSTR[instr].get("pct") else np.full(n, L.INSTR[instr]["tick"])
    cp = L.cost_price(instr, c)
    S = np.r_[c[idx_l] - stop_l[idx_l], stop_s[idx_s] - c[idx_s]]
    D = np.r_[F["tgt_up"][idx_l] - c[idx_l], c[idx_s] - F["tgt_dn"][idx_s]]
    A = np.r_[atr[idx_l], atr[idx_s]]
    U = np.r_[unit[idx_l], unit[idx_s]]
    C = np.r_[cp[idx_l], cp[idx_s]]
    N = len(S)
    hasS = np.isfinite(S)
    hasD = np.isfinite(D)
    both = hasS & hasD
    r = dict(instr=instr, label=label, n_dir=N, inc_no_stop=1 - hasS.mean() if N else np.nan,
             inc_no_target=1 - hasD.mean() if N else np.nan)
    for nm, x in (("S_tk", S / U), ("S_atr", S / A), ("D_tk", D / U), ("D_atr", D / A)):
        r.update({f"{nm}_p{p}": v for p, v in zip((10, 25, 50, 75, 90), L.q(x))})
    rr = D[both] / S[both]
    rrn = (D[both] - C[both]) / (S[both] + C[both])
    crr = C[hasS] / S[hasS]
    r.update({f"RRg_p{p}": v for p, v in zip((25, 50, 75), L.q(rr, (25, 50, 75)))})
    r.update({f"RRn_p{p}": v for p, v in zip((25, 50, 75), L.q(rrn, (25, 50, 75)))})
    r.update({f"CRR_p{p}": v for p, v in zip((50, 90), L.q(crr, (50, 90)))})
    r.update(share_RRn_ge1=np.mean(rrn >= 1) if len(rrn) else np.nan, share_RRn_ge2=np.mean(rrn >= 2) if len(rrn) else np.nan,
             share_CRR_ge010=np.mean(crr >= 0.10) if len(crr) else np.nan,
             share_CRR_ge025=np.mean(crr >= 0.25) if len(crr) else np.nan,
             share_D_le_EM=np.mean(D[hasD] / A[hasD] <= m_full) if hasD.any() else np.nan, m_full=m_full)
    return r


rows = []
ei = np.flatnonzero(elig)
for instr in INSTRS:
    for lab, sl, ss in (("swing_p3_buf0.10", F["sl_p3"], F["ss_p3"]), ("swing_p3_buf0.30", F["sl_p3w"], F["ss_p3w"]),
                        ("swing_p5_buf0.10", F["sl_p5"], F["ss_p5"])):
        rows.append(p2_measures(instr, ei, ei, sl, ss, "all_bars|" + lab))
    for pn, cd in cand.items():
        il = np.flatnonzero(elig & (cd > 0))
        is_ = np.flatnonzero(elig & (cd < 0))
        rows.append(p2_measures(instr, il, is_, F["sl_p3"], F["ss_p3"], f"{pn}_onsets|swing_p3_buf0.10"))
    il = np.flatnonzero(elig & G["sw_bull"])
    is_ = np.flatnonzero(elig & G["sw_bear"])
    rows.append(p2_measures(instr, il, is_, sw_stop_l, sw_stop_s, "sweep_events|swept_level_stop"))
    rows.append(p2_measures(instr, il, is_, F["sl_p3"], F["ss_p3"], "sweep_events|swing_p3_buf0.10"))
P2 = pd.DataFrame(rows)
P2.insert(0, "src", src)
P2.insert(1, "tf", tf)
P2.insert(2, "series", ser)
P2["start"] = str(d.ts.iloc[100].date())
P2["end"] = str(d.ts.iloc[-1].date())
P2.to_csv(L.RES + f"/p2/{tag}.csv", index=False, float_format="%.5g")
print(P2[["instr", "label", "n_dir", "inc_no_stop", "inc_no_target", "S_tk_p50", "S_atr_p50", "D_atr_p50", "RRn_p50",
          "share_RRn_ge1", "CRR_p50", "share_CRR_ge010"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"), flush=True)

if not DO_P3:
    sys.exit(0)

# ---------------------------------------------------------------- Part 3: trades + TQ
split = int(0.6 * n)
gc = L.guard_cum(d)
hrs = d.hour.values
# m_h: IS median of MFE_dir/ATR at ET hour h, windows fully inside IS (t + H < split); fallback overall IS median
isw = okw & (np.arange(n) + H < split)
ratio_up = (mx - c) / atr
ratio_dn = (c - mn) / atr
m_all = np.median(np.r_[ratio_up[isw], ratio_dn[isw]])
m_h = np.full(24, m_all)
n_h = np.zeros(24, int)
for hh in range(24):
    s = isw & (hrs == hh)
    n_h[hh] = s.sum()
    if s.sum() >= 20:
        m_h[hh] = np.median(np.r_[ratio_up[s], ratio_dn[s]])
EM = atr * m_h[hrs]

rng = np.random.default_rng(12)
dirs = rng.choice(np.array([-1, 1]), size=n)


def grid(lo, hi):
    cnd = np.zeros(n, np.int64)
    e = np.flatnonzero(elig[lo:hi])
    if len(e) == 0:
        return cnd
    t0 = lo + e[0]
    g = np.arange(t0, hi, H)
    cnd[g] = dirs[g]
    return cnd


segs = {"IS": (100, split), "OOS": (split + H, n)}
store = {"m_h": m_h, "n_h": n_h, "split": split, "n": n, "ts0": str(d.ts.iloc[0]), "ts_split": str(d.ts.iloc[split]),
         "ts_end": str(d.ts.iloc[-1])}
for rule_name, stop_first in (("sp", False), ("sf", True)):
    for pn in ("P0", "P1", "P2"):
        for seg, (lo, hi) in segs.items():
            cd = grid(lo, hi) if pn == "P0" else cand[pn].astype(np.int64)
            tr, sk = L.run_trades(o, h, l, c, cd, F["sl_p3"], F["ss_p3"], F["tgt_up"], F["tgt_dn"], gc, H, lo, hi, stop_first)
            t = tr[:, 0].astype(int)
            dd = tr[:, 1]
            key = f"{rule_name}|{pn}|{seg}"
            store[key + "|tr"] = tr
            store[key + "|skips"] = sk
            stp = np.where(dd > 0, F["sl_p3"][t], F["ss_p3"][t])
            tgt = np.where(dd > 0, F["tgt_up"][t], F["tgt_dn"][t])
            store[key + "|S"] = np.abs(c[t] - stp)
            store[key + "|D"] = np.abs(tgt - c[t])  # nan = no target (INCOMPLETE)
            store[key + "|EM"] = EM[t]
            store[key + "|C"] = c[t]
            store[key + "|hour"] = hrs[t]
np.savez_compressed(L.OUT + f"/p3/{tag}.npz", **{k: np.asarray(v) for k, v in store.items()})
print("P3 saved", tag, "split", store["ts_split"], "m_h range", np.round(m_h.min(), 3), np.round(m_h.max(), 3), flush=True)
