"""K7 T1: "high win rate but negative EV" on real data (PREREG T1, H1-H4).

Run: nice -n 10 $SP/apexvenv/bin/python t1_hwr.py  -> out/t1_hwr.txt, out/t1_cells.csv, out/t1_s5_*.npy
"""
import math
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402
ax = K.ax

DATASETS = [  # (label, id, tf, spec, H, start)
    ("NQL-1m", "NQL", "1m", "NQ", 60, None),
    ("NQ-1m", "NQ", "1m", "NQ", 60, None),
    ("ES-1m", "ES", "1m", "ES", 60, None),
    ("YM-1m", "YM", "1m", "YM", 60, None),
    ("RTY-1m", "RTY", "1m", "RTY", 60, None),
    ("CL-1m", "CL", "1m", "CL", 60, None),
    ("GC-1m", "GC", "1m", "GC", 60, None),
    ("NQL-1h", "NQL", "1h", "NQ", 24, None),
    ("NQ-1h", "NQ", "1h", "NQ", 24, None),
    ("ES-1h", "ES", "1h", "ES", 24, None),
    ("CL-1h", "CL", "1h", "CL", 24, None),
    ("BTC-1h", "BTC", "1h", "BTC", 24, "2015-01-01"),
]
CONFIGS = {"C1": (0.25, 1.0), "C2": (0.5, 1.5), "C3": (0.5, 1.0), "C4": (1.0, 1.0), "C5": (2.0, 1.0)}
RUNS = [("coin", "stop_first"), ("coin", "target_first"), ("long", "stop_first"), ("short", "stop_first")]
SIDES = np.random.default_rng(7).choice([-1, 1], size=3_000_000)

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)


def stats(tr, col, boot):
    x = tr[col].to_numpy()
    n = x.size
    if n == 0:
        return {"n": 0}
    w = x > 0
    k = int(w.sum())
    aw = float(x[w].mean()) if k else float("nan")
    al = float(-x[~w].mean()) if k < n else float("nan")
    lo, hi = (K.fast_stationary_mean_ci(x, 10.0, 2000, seed=1) if boot else
              (lambda h: (h["mean"] - 1.96 * h["se"], h["mean"] + 1.96 * h["se"]))(ax.hac_mean_test(x)))
    gw = x[w].sum(); gl = -x[~w].sum()
    wl, wh = K.wilson(k, n)
    return {"n": n, "win": k / n, "win_lo": wl, "win_hi": wh, "avg_win": aw, "avg_loss": al,
            "BE": al / (aw + al) if (k and k < n) else float("nan"), "mean": float(x.mean()), "lo": lo, "hi": hi,
            "PF": float(gw / gl) if gl > 0 else float("nan"), "p01": float(np.quantile(x, 0.01)),
            "p99": float(np.quantile(x, 0.99))}


rows = []
s5 = {}
t0 = time.time()
for label, did, tf, sp, H, start in DATASETS:
    df = K.load(did, tf, start=start)
    o, h, l, c = (df[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    atr = K.wilder_atr(h, l, c, 14)
    spec = ax.SPECS[sp]
    P(f"\n### {label}: {len(df)} bars {pd.to_datetime(df.time.iloc[0], unit='ms').date()} .. "
      f"{pd.to_datetime(df.time.iloc[-1], unit='ms').date()}  spec {sp} H={H}  ({time.time()-t0:.0f}s)")
    for cfg, (k, m) in CONFIGS.items():
        for dirn, rule in RUNS:
            if dirn == "coin":
                fn = lambda i: int(SIDES[i])
            elif dirn == "long":
                fn = lambda i: 1
            else:
                fn = lambda i: -1
            tr = K.bracket_trades(o, h, l, c, atr, k, m, H, fn, rule=rule)
            primary = dirn == "coin" and rule == "stop_first"
            for scen in (["base", "low", "stress"] if primary else ["base"]):
                trc = K.add_costs(tr, ax.cost_scenario(spec, scen))
                if primary and scen == "base" and cfg == "C4" and label in ("NQL-1m", "BTC-1h"):
                    np.save(os.path.join(K.OUT, f"t1_s5_{label}.npy"), trc.net_R.to_numpy())
                parts = [("all", trc)]
                if primary and scen == "base":
                    mid = len(trc) // 2
                    parts += [("h1", trc.iloc[:mid]), ("h2", trc.iloc[mid:])]
                for part, sub in parts:
                    boot = primary and scen == "base"
                    sn = stats(sub, "net_R", boot)
                    sg = stats(sub, "gross_R", boot and part == "all") if part == "all" else {}
                    row = {"ds": label, "tf": tf, "cfg": cfg, "k": k, "m": m, "dir": dirn, "rule": rule,
                           "cost": scen, "part": part, "cR_mean": float(sub.cost_R.mean()) if len(sub) else np.nan,
                           "share_T": float((sub.reason == "T").mean()) if len(sub) else np.nan,
                           "share_S": float((sub.reason == "S").mean()) if len(sub) else np.nan,
                           **{f"net_{a}": b for a, b in sn.items()},
                           **{f"gross_{a}": b for a, b in sg.items() if a in ("mean", "lo", "hi", "win")}}
                    rows.append(row)
            r0 = [r for r in rows if r["ds"] == label and r["cfg"] == cfg and r["dir"] == dirn and r["rule"] == rule
                  and r["cost"] == "base" and r["part"] == "all"][-1]
            P(f"{cfg} RR {k/m:.2f} {dirn:5s} {rule:12s} n={r0['net_n']:6d} win {r0['net_win']:.3f} "
              f"avgW {r0['net_avg_win']:.3f} avgL {r0['net_avg_loss']:.3f} BE {r0['net_BE']:.3f} "
              f"netR {r0['net_mean']:+.4f} [{r0['net_lo']:+.4f},{r0['net_hi']:+.4f}] grossR {r0['gross_mean']:+.4f} "
              f"[{r0['gross_lo']:+.4f},{r0['gross_hi']:+.4f}] cR {r0['cR_mean']:.4f} PF {r0['net_PF']:.3f} p01 {r0['net_p01']:+.2f}")

cells = pd.DataFrame(rows)
cells.to_csv(os.path.join(K.OUT, "t1_cells.csv"), index=False)

# ------------------------------------------------------------------------------------------- hypotheses
P("\n================ HYPOTHESES (coin flip, stop first, BASE; evaluable n >= 100) ================")
pr = cells[(cells.dir == "coin") & (cells.rule == "stop_first") & (cells.cost == "base")]
full = pr[pr.part == "all"]
ev = full[(full.cfg.isin(["C1", "C2", "C3"])) & (full.net_n >= 100)]
P(f"H1: evaluable C1-C3 cells {len(ev)}; min win rate {ev.net_win.min():.3f} (all >= 0.60: {bool((ev.net_win >= 0.60).all())}); "
  f"CI upper < 0 in {int((ev.net_hi < 0).sum())}/{len(ev)} = {(ev.net_hi < 0).mean():.1%}")
both = 0
for _, r in ev.iterrows():
    hh = pr[(pr.ds == r.ds) & (pr.cfg == r.cfg) & (pr.part.isin(["h1", "h2"]))]
    both += int((hh.net_hi < 0).all() and len(hh) == 2)
P(f"H1 halves: both halves CI upper < 0 in {both}/{len(ev)} = {both/len(ev):.1%}")
h1 = bool((ev.net_win >= 0.60).all()) and (ev.net_hi < 0).mean() >= 0.80 and both / len(ev) >= 0.70
P(f"H1 verdict: {'SUPPORTED' if h1 else 'NOT SUPPORTED'}")
h2n = int((ev.net_win < ev.net_BE).sum())
P(f"H2: win < BE in {h2n}/{len(ev)} -> {'SUPPORTED' if h2n == len(ev) else 'NOT SUPPORTED'}")
tf_ = cells[(cells.dir == "coin") & (cells.rule == "target_first") & (cells.cost == "base") & (cells.part == "all")
            & cells.cfg.isin(["C1", "C2", "C3"]) & (cells.net_n >= 100)]
h3n = int((tf_.gross_hi >= 0).sum())
P(f"H3: target-first gross CI includes 0 or above in {h3n}/{len(tf_)} = {h3n/len(tf_):.1%} -> "
  f"{'SUPPORTED' if h3n/len(tf_) >= 0.70 else 'NOT SUPPORTED'}")
P("   stop-first vs target-first gross mean R by cell (C1-C3):")
for _, r in ev.iterrows():
    t2 = tf_[(tf_.ds == r.ds) & (tf_.cfg == r.cfg)].iloc[0]
    P(f"   {r.ds:8s} {r.cfg}: stop-first gross {r.gross_mean:+.4f} [{r.gross_lo:+.4f},{r.gross_hi:+.4f}]  "
      f"target-first gross {t2.gross_mean:+.4f} [{t2.gross_lo:+.4f},{t2.gross_hi:+.4f}]  cost {r.cR_mean:.4f}  "
      f"net {r.net_mean:+.4f}  win {r.net_win:.3f} BE {r.net_BE:.3f}")
h4c = full[(full.tf == "1h") & (full.net_n >= 100)]
h4n = int((h4c.net_p01 < -(1 + h4c.cR_mean) - 0.10).sum())
P(f"H4: 1h cells with p01 < -(1+cR)-0.10: {h4n}/{len(h4c)} = {h4n/len(h4c):.1%} -> "
  f"{'SUPPORTED' if h4n/len(h4c) >= 0.5 else 'NOT SUPPORTED'}")
P("   p01 by 1h cell: " + "; ".join(f"{r.ds} {r.cfg} {r.net_p01:+.2f}" for _, r in h4c.iterrows()))

P("\n================ cost scenarios (coin, stop first), C1-C3 mean net R LOW / BASE / STRESS ================")
for (ds, cfg), g in pr[(pr.part == "all") & pr.cfg.isin(["C1", "C2", "C3"])].groupby(["ds", "cfg"], sort=False):
    d = {r.cost: r for _, r in g.iterrows()}
    P(f"{ds:8s} {cfg}: LOW {d['low'].net_mean:+.4f} (win {d['low'].net_win:.3f}) BASE {d['base'].net_mean:+.4f} "
      f"STRESS {d['stress'].net_mean:+.4f} [{d['stress'].net_lo:+.4f},{d['stress'].net_hi:+.4f}]")
P("\n================ long-only / short-only (stop first, BASE) mean net R ================")
for (ds, cfg), g in cells[(cells.rule == "stop_first") & (cells.cost == "base") & (cells.part == "all")
                          & cells.dir.isin(["long", "short"])].groupby(["ds", "cfg"], sort=False):
    d = {r.dir: r for _, r in g.iterrows()}
    P(f"{ds:8s} {cfg}: long {d['long'].net_mean:+.4f} win {d['long'].net_win:.3f} | short {d['short'].net_mean:+.4f} "
      f"win {d['short'].net_win:.3f}")
P(f"\nrun time {time.time()-t0:.0f}s")
open(os.path.join(K.OUT, "t1_hwr.txt"), "w").write("\n".join(out) + "\n")
