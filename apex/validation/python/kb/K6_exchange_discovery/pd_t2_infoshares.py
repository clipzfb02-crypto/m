"""PD-T2: Hasbrouck IS bounds, Gonzalo-Granger CS and ILS from a VECM with known (1,-1) cointegration on 1m log closes.
Pairs: ES vs MES, NQ vs MNQ, MBT vs BTC (Bitstamp spot). Design fixed in PREREG.md."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import ret_frame, grid_pair, vecm_bic, vecm_shares, day_codes, dump

PAIRS = [("ES", "MES"), ("NQ", "MNQ"), ("MBT", "BTC")]
out = {}
for a, b in PAIRS:
    t0 = time.time()
    fa = ret_frame(a)
    fb = ret_frame(b, start="2026-02-20", end="2026-03-29") if b == "BTC" else ret_frame(b)
    G = grid_pair(fa, fb)
    p1 = np.log(G["close_a"]); p2 = np.log(G["close_b"])
    valid = G["sync"]; run = G["run"]
    gd = G["gday_a"]
    days, codes = day_codes(np.where(np.isnat(gd), np.datetime64("1970-01-01"), gd))
    p = vecm_bic(p1, p2, valid, run, pmax=10)
    res = {"pair": f"{a} vs {b}", "var1": a, "p_bic": int(p), "n_sync": int(valid.sum())}
    res["full"] = vecm_shares(p1, p2, valid, run, p, day_code=codes, B=500)
    g = gd.astype("datetime64[D]")
    ud = np.unique(g[valid]); half = ud[len(ud) // 2]
    res["H1"] = vecm_shares(p1, p2, valid & (g < half), run, p)
    res["H2"] = vecm_shares(p1, p2, valid & (g >= half), run, p)
    em = G["etmin"]; rth = (em >= 570) & (em < 960)
    if a != "MBT":
        res["RTH"] = vecm_shares(p1, p2, valid & rth, run, p)
        res["ETH"] = vecm_shares(p1, p2, valid & ~rth, run, p)
    # how often is the bar close identical (same last-trade price) - a staleness / co-movement descriptor
    s = valid
    res["share_both_zero_return"] = float(np.mean((G["r_a"][s] == 0) & (G["r_b"][s] == 0)))
    res["share_a_zero_return"] = float(np.mean(G["r_a"][s] == 0))
    res["share_b_zero_return"] = float(np.mean(G["r_b"][s] == 0))
    res["secs"] = round(time.time() - t0, 1)
    out[res["pair"]] = res
    print(f"\n== {res['pair']} p={p} n={res['full']['n']} ({res['secs']}s)")
    for k in ("full", "H1", "H2", "RTH", "ETH"):
        if k in res:
            v = res[k]
            print(f"  [{k}] CS1={v['CS1']:.3f} IS1=[{v['IS1_lo']:.3f},{v['IS1_hi']:.3f}] mid={v['IS1_mid']:.3f} "
                  f"ILS1={v['ILS1']:.3f} (ILS at IS bounds {v['ILS1_at_IS_lo']:.3f}..{v['ILS1_at_IS_hi']:.3f}) "
                  f"corr_e={v['innov_corr']:.3f} a1={v['alpha1']:.4f} a2={v['alpha2']:.4f}")
    print("  CIs:", {k: [round(x, 3) for x in res['full'][k]] for k in res["full"] if k.endswith("_ci")})
    print("  zero-return shares:", res["share_a_zero_return"], res["share_b_zero_return"], res["share_both_zero_return"])
    dump("pd_t2_infoshares.json", out)
