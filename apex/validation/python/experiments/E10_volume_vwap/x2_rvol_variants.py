"""E10 EXPLORATORY X2 (not pre-registered; written 2026-11-29 after the section-B results were known).

Purpose: two implementation questions for atlas doc 08, plus one post-hoc check of the only Q1 cell that passed.
  (a) RVOL baseline: mean (as pre-registered in E10) vs median of the same clock slot over the previous 20 sessions.
      Agreement of the two versions on N1 NQ 5m: Spearman, 3-class agreement, Cohen's kappa for RVOL >= 1.5 and < 0.8,
      and the median-baseline cut-offs that reproduce the mean-baseline class shares.
  (b) Clock composition: is a low raw volume percentile (VPCT <= 0.4, not clock-adjusted) concentrated in thin hours,
      compared with low clock-adjusted RVOL (< 0.8)?  Shares of OOS REJECT events by ET clock bucket.
  (c) Post-hoc: H1.4 (REJECT, VPCT >= 0.8 minus VPCT <= 0.4) stratified by clock bucket, and by clock bucket x range
      tercile, with the same session-block bootstrap as E10.  A post-hoc check cannot confirm anything; the
      confirmatory version is pre-registered as VX-08-1 in atlas doc 08.
Run: python3 -I x2_rvol_variants.py   -> out/x2_rvol_variants.txt
"""
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
import q1_volume_events as Q  # noqa: E402

OUT = L.OUT + "x2_rvol_variants.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def tod_rvol_median(d, slot_col="slot", lookback_days=20, min_obs=10):
    v = d.volume.astype(float).values
    out = np.full(len(d), np.nan)
    for _, idx in d.groupby(slot_col).indices.items():
        s = pd.Series(v[idx])
        m = s.shift(1).rolling(lookback_days, min_periods=min_obs).median().values
        out[idx] = v[idx] / m
    return out


def kappa(a, b):
    a = np.asarray(a, bool); b = np.asarray(b, bool)
    po = np.mean(a == b)
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def cls3(x):
    return np.where(x >= 1.5, 2, np.where(x < 0.8, 0, 1))


def bucket(ts):
    hm = ts.dt.hour * 60 + ts.dt.minute
    b = np.full(len(ts), -1)
    b[(hm >= 18 * 60) | (hm < 3 * 60)] = 0          # Asia 18:00-03:00
    b[(hm >= 3 * 60) & (hm < 9 * 60 + 30)] = 1       # London 03:00-09:30
    b[(hm >= 9 * 60 + 30) & (hm < 11 * 60)] = 2      # RTH open 09:30-11:00
    b[(hm >= 11 * 60) & (hm < 14 * 60)] = 3          # RTH mid 11:00-14:00
    b[(hm >= 14 * 60) & (hm < 16 * 60)] = 4          # RTH late 14:00-16:00
    b[(hm >= 16 * 60) & (hm < 17 * 60)] = 5          # post 16:00-17:00
    return b


NAMES = ["Asia 18-03", "London 03-09:30", "RTH open 09:30-11", "RTH mid 11-14", "RTH late 14-16", "post 16-17"]


def main():
    name, d, _ = C.datasets("primary")[0]
    d = Q.add_vol_feats(d, False)
    d["rvol_med"] = tod_rvol_median(d)
    say("E10 EXPLORATORY X2 (not pre-registered): RVOL mean vs median; clock composition of low-volume events; post-hoc H1.4 by clock")
    say(f"\n(a) {name}: RVOL baseline mean vs median (same slot, previous 20 sessions, min 10)")
    ok = np.isfinite(d.rvol.values) & np.isfinite(d.rvol_med.values) & (d.rvol_med.values > 0)
    a, b = d.rvol.values[ok], d.rvol_med.values[ok]
    rho = pd.Series(a).rank().corr(pd.Series(b).rank())
    say(f"  bars {ok.sum()}  Spearman {rho:.3f}  median ratio median/mean-version {np.median(b / a):.3f}")
    say(f"  3-class agreement {np.mean(cls3(a) == cls3(b)) * 100:.1f}%  kappa(>=1.5) {kappa(a >= 1.5, b >= 1.5):.3f}  kappa(<0.8) {kappa(a < 0.8, b < 0.8):.3f}")
    say(f"  share >=1.5: mean-version {np.mean(a >= 1.5) * 100:.1f}%, median-version {np.mean(b >= 1.5) * 100:.1f}%;"
        f" share <0.8: {np.mean(a < 0.8) * 100:.1f}% vs {np.mean(b < 0.8) * 100:.1f}%")
    q_hi = np.quantile(b, 1 - np.mean(a >= 1.5)); q_lo = np.quantile(b, np.mean(a < 0.8))
    say(f"  median-baseline cut-offs that reproduce the mean-baseline class shares: high >= {q_hi:.2f}, low < {q_lo:.2f};"
        f" with high>=1.75 / low<0.93: kappa {kappa(a >= 1.5, b >= 1.75):.3f} / {kappa(a < 0.8, b < 0.93):.3f}")

    E = Q.events(d, 24)
    E = E[E.res.isin(["U", "D"])].copy()
    E["clk"] = bucket(pd.to_datetime(pd.Series(E.ts.values)))
    say("\n(b) clock composition of REJECT events (OOS), share of events in each bucket")
    X = E[(E.split == "OOS") & (E.cls == "REJECT")]
    groups = [("all REJECT", np.ones(len(X), bool)), ("VPCT<=0.4", X.vpct.values <= 0.4), ("VPCT>=0.8", X.vpct.values >= 0.8),
              ("RVOL<0.8", X.rvol.values < 0.8), ("RVOL>=1.5", X.rvol.values >= 1.5)]
    for lab, m in groups:
        sh = [np.mean(X.clk.values[m] == k) * 100 for k in range(6)]
        say(f"  {lab:11s} n={m.sum():5d}  " + "  ".join(f"{NAMES[k]} {sh[k]:4.1f}%" for k in range(6)))

    say("\n(c) POST-HOC H1.4: REJECT, e(VPCT>=0.8) - e(VPCT<=0.4); session-block bootstrap 2000; weights n_h n_l/(n_h+n_l)")
    cuts = {}
    for cls in ["REJECT"]:
        r = E[(E.split == "IS") & (E.cls == cls)]
        cuts[cls] = tuple(np.nanpercentile(r.rng.values, [100 / 3, 200 / 3]))
    for sp in ["IS", "OOS"]:
        X = E[(E.split == sp) & (E.cls == "REJECT")].copy()
        X = X[(X.vpct >= 0.8) | (X.vpct <= 0.4)]
        X = X[X.clk >= 0]
        grp = (X.vpct.values >= 0.8).astype(int)
        terc = np.digitize(X.rng.values, cuts["REJECT"])
        for lab, strat in [("range terciles (as E10)", terc), ("clock buckets", X.clk.values),
                           ("clock x range", X.clk.values * 3 + terc)]:
            est, lo, hi, p, nh, nl = C.strat_boot(X.e.values, grp, strat, X.blk.values)
            say(f"  {sp:3s} strata={lab:24s} diff {est * 100:+.1f} pp [{lo * 100:+.1f}, {hi * 100:+.1f}] p={p:.3f} n_hi={nh} n_lo={nl}")
        for k in range(6):
            m = X.clk.values == k
            lo_m = m & (grp == 0); hi_m = m & (grp == 1)
            if lo_m.sum() >= 20 and hi_m.sum() >= 20:
                el = X.e.values[lo_m].mean() * 100; eh = X.e.values[hi_m].mean() * 100
                say(f"      {sp} {NAMES[k]:18s} low-VPCT e {el:+.1f} (n {lo_m.sum()})  high-VPCT e {eh:+.1f} (n {hi_m.sum()})")
    with open(OUT, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
