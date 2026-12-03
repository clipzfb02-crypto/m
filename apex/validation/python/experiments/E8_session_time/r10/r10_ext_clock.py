"""R10: the MNQ EXT file is RTH-only (14:30-21:00 UTC) in Jan-Feb 2026 and full Globex from March. E8's z_insample
builds the MNQ minute clock from ALL dates, so the Jan-Feb RTH-only dates (normalised by an RTH-only day level) depress
the clock in RTH minutes. Re-run the EXT fresh-holdout cell with the clock built from full dates only (>= 900 bars)."""
import sys, numpy as np, pandas as pd
E8 = "/home/user/m/apex/validation/python/experiments/E8_session_time"; sys.path.insert(0, E8)
import e8_p3_drive as P3
RR = []
for path, s_ in [(P3.MNQ, "MNQ"), (P3.EXT + "MES_1min.csv", "MES"), (P3.EXT + "MGC_1min.csv", "MGC")]:
    m1 = P3.load_ext(path, s_); gg = P3.grid(m1)
    Rs, xs, lr2s, lvls, dis = P3.windows(gg, s_)
    cnt = np.bincount(dis, weights=gg["present"].astype(float))
    full = cnt[dis] >= 900
    Rs["z_all"] = P3.z_insample(Rs, xs, lvls, dis, gg["mod"], np.ones(len(xs), bool))
    Rs["z_full"] = P3.z_insample(Rs, xs, lvls, dis, gg["mod"], full)
    print(s_, "dates", len(cnt), "full dates", int((cnt >= 900).sum()))
    RR.append(Rs)
RX = pd.concat(RR, ignore_index=True)
fresh = RX.date >= np.datetime64("2026-04-16")
cash = (RX.s >= 560) & (RX.s <= 580)
for zc in ("z_all", "z_full"):
    RX["p"], RX["res"] = P3.resid(RX, RX[zc].values)
    for lab, m in (("MNQ", RX.sym == "MNQ"), ("MES", RX.sym == "MES"), ("pooled", RX.sym.isin(["MNQ", "MES"]))):
        st = P3.cl_stat(RX, fresh & m & cash)
        print(f"{zc:6s} fresh {lab:6s} 09:20-09:40 resid {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}] n={st['n']} days={st['days']}")
    st = P3.cl_stat(RX, (RX.sym == "MNQ") & (RX.s >= 640) & (RX.s <= 940))
    st2 = P3.cl_stat(RX, (RX.sym == "MNQ") & ((RX.s < 480)))
    print(f"   MNQ rest-of-RTH resid {st['resid']:+.2f} (SE {st['se']:.2f}); MNQ overnight (<08:00) resid {st2['resid']:+.2f} (SE {st2['se']:.2f})")
