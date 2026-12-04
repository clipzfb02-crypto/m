"""R10 check 5 (sensitivity, NOT pre-registered): E5 with a clean RVOL baseline instead of dropping events.

Why. r10_e5_checks.py (b) dropped every event whose 20-session baseline window touched a collapsed session. That
removes 75-82% of the FX events, so "clean baseline" and "no FX" get mixed. The low-volume sessions are all
'series sits on a non-front contract' regimes (FX on M26 from 2026-03-08, before the March roll; ZC/ZW on K26 from
2026-01-20 while H26 is front; TN/UB/ZB/ZF/ZN on M26 from 2026-02-23; NG on J26 into its expiry week), the same
mechanism as X3. Such sessions sit inside later events' RVOL baselines and push RVOLmed up.

What this script does, per instrument (E5's own build/events/strata/test code):
  1. collapsed session = a session with >= 50% of the instrument's median bar count, total volume < 30% of the
     instrument's median session volume, and not an exchange holiday (2026-01-19, 2026-02-16, 2026-04-03).
     (Full-sample median: acceptable for an analysis-side data-quality filter, not for a feature.)
  2. RVOLmed_clean = V_t / median of the same HH:MM slot over the previous 20 NON-collapsed sessions (min 10).
  3. Events inside collapsed sessions are dropped; for HF2 (VPCT, a 100-bar rank) events whose 100-bar window
     contains a collapsed-session bar are dropped too.
  4. HF1-HF3 are re-run with the continuous g (as E5) and with the tick-consistent g' of r10_e5_checks.py (a).
Run: python3 -I r10_e5_cleanbase.py -> ../out/r10_e5_cleanbase.txt
"""
import json
import sys

import numpy as np
import pandas as pd

E10 = "/home/user/m/apex/validation/python/experiments/E10_volume_vwap"
sys.path.insert(0, E10)
import e10lib as L  # noqa: E402
import q1_volume_events as Q  # noqa: E402
import e5_fresh_instruments as E5  # noqa: E402

lines = []


def say(s=""):
    print(s, flush=True); lines.append(s)


E5.say = say
HOL = pd.to_datetime(["2026-01-19", "2026-02-16", "2026-04-03"])
FX = {"6A", "6B", "6C", "6E", "6J", "6N", "6S"}


def rvol_med_clean(d, bad_bar):
    v = d.volume.astype(float).values
    out = np.full(len(d), np.nan)
    for _, idx in d.groupby("slot").indices.items():
        ok = ~bad_bar[idx]
        s = pd.Series(v[idx][ok])
        base_ok = s.shift(1).rolling(20, min_periods=10).median().values      # previous 20 clean occurrences
        # carry each clean occurrence's "baseline as of the next occurrence" to every occurrence (clean or not)
        pos = np.cumsum(ok) - 1                                               # index of last clean occ. at or before
        nxt = pd.Series(v[idx][ok]).rolling(20, min_periods=10).median().values  # baseline usable AFTER that occ.
        b = np.full(len(idx), np.nan)
        for j in range(len(idx)):
            if ok[j]:
                b[j] = base_ok[pos[j]]
            elif pos[j] >= 0:
                b[j] = nxt[pos[j]]
        out[idx] = v[idx] / b
    return out


def tick_g(E, d, tick):
    A = L.atr(d)
    t = E.t.values; side = E.side.values
    a = A[t - 1]; ct = d.close.values[t]
    lvl = ct + side * (a - 2 * a * E.g.values)
    U = lvl + side * a; D = lvl - side * a
    q = lambda x: np.round(x / tick, 6)  # noqa: E731
    up_c = np.where(side > 0, np.ceil(q(U)), np.floor(q(U))) * tick
    dn_c = np.where(side > 0, np.floor(q(D)), np.ceil(q(D))) * tick
    g2 = (ct - dn_c) / (up_c - dn_c)
    return g2, a / tick


def family(E, lab):
    E = E.copy()
    E["st_rng"] = E5.strat_codes(E, False); E["st_clk"] = E5.strat_codes(E, True)
    r1 = E5.test(E, "REJECT", "rvol", lambda x: x < 0.93, lambda x: x >= 1.75, True, f"HF1 [{lab}]", +1)
    E2 = E[~E.vp_bad]
    r2 = E5.test(E2, "REJECT", "vpct", lambda x: x >= 0.8, lambda x: x <= 0.4, False, f"HF2 [{lab}]", -1)
    r3 = E5.test(E, "HOLD", "rvol", lambda x: x >= 1.75, lambda x: x < 0.93, False, f"HF3 [{lab}]", +1)
    adj = L.holm([r1[3], r2[3], r3[3]])
    out = []
    for nm, r, a, sgn in [("HF1", r1, adj[0], +1), ("HF2", r2, adj[1], -1), ("HF3", r3, adj[2], +1)]:
        ok = sgn * r[0] >= 0.03 and (r[1] > 0 or r[2] < 0) and a < 0.05 and r[4] > r[5] / 2
        out.append(f"{nm} {r[0]*100:+.1f} pp [{r[1]*100:+.1f}, {r[2]*100:+.1f}] Holm {a:.3f} sign {r[4]}/{r[5]} "
                   f"{'PASS' if ok else 'FAIL'}")
    say(f"  SUMMARY [{lab}]: " + "; ".join(out))
    return r3


say("R10 E5 clean-baseline sensitivity (21 instruments; E5 code; not pre-registered)")
allE = []
for sym in E5.SYMS:
    tick = json.load(open(f"/home/user/m/apex/validation/data/qc/{sym}.qc.json"))["spec"]["tick"]
    d, E_raw = E5.build(sym)
    g = d.groupby("sess").agg(v=("volume", "sum"), n=("volume", "size"))
    full = g.n >= 0.5 * g.n.median()
    col = full & (g.v < 0.3 * g.v[full].median()) & ~g.index.isin(HOL)
    bad_bar = d.sess.isin(col[col].index).values
    rv_old = d.rvol.values.copy()
    d["rvol"] = rvol_med_clean(d, bad_bar)
    near = pd.Series(bad_bar.astype(float)).rolling(100, min_periods=1).max().values > 0   # VPCT window touches it
    E = Q.events(d, 24)
    E["sym"] = sym
    E["clk"] = E5.clock3(pd.Series(pd.to_datetime(E.ts.values)))
    E = E[E.res.isin(["U", "D"])].copy()
    E["in_col"] = bad_bar[E.t.values]
    E["vp_bad"] = near[E.t.values]
    E["rvol_old"] = rv_old[E.t.values]
    E["g2"], E["atr_ticks"] = tick_g(E, d, tick)
    E["e2"] = (E.res == "U").astype(float) - E.g2
    n0 = len(E)
    E = E[~E.in_col]
    m = ~np.isnan(E.rvol) & ~np.isnan(E.rvol_old)
    ratio = np.median(E.rvol_old[m] / E.rvol[m]) if m.any() else np.nan
    hi_old = np.mean(E.rvol_old[m] >= 1.75); hi_new = np.mean(E.rvol[m] >= 1.75)
    say(f"  {sym:3s}: collapsed sessions {int(col.sum())} "
        f"({', '.join(s.strftime('%m-%d') for s in col[col].index)}); resolved events {n0}, in collapsed sessions "
        f"{n0 - len(E)}; median RVOL old/clean {ratio:.3f}; share >= 1.75 old {hi_old*100:.1f}% clean {hi_new*100:.1f}%")
    allE.append(E)
E = pd.concat(allE, ignore_index=True)

say("\n  base rates after dropping collapsed sessions: continuous g vs tick-consistent g'")
for cls in ["HOLD", "REJECT"]:
    Y = E[E.cls == cls]
    r1 = L.block_boot_mean(Y.e.values, Y.blk.values, 2000)
    r2 = L.block_boot_mean(Y.e2.values, Y.blk.values, 2000)
    say(f"    {cls:6s} n {len(Y)}: e(g) {r1[0]*100:+.2f} [{r1[1]*100:+.2f}, {r1[2]*100:+.2f}]  "
        f"e(g') {r2[0]*100:+.2f} [{r2[1]*100:+.2f}, {r2[2]*100:+.2f}]")

say("\n(c1) clean RVOL baseline, continuous g")
family(E, "clean baseline, g")
say("\n(c2) clean RVOL baseline, tick-consistent g'")
family(E.assign(e=E.e2), "clean baseline, g'")
say("\n(c3) descriptive: HF3 by asset group (clean baseline, g'), and per-instrument link of high RVOL to ATR in ticks")
for lab, mm in [("FX (6A-6S)", E.sym.isin(FX)), ("non-FX", ~E.sym.isin(FX))]:
    Z = E[mm].assign(e=E[mm].e2)
    Z["st_rng"] = E5.strat_codes(Z, False); Z["st_clk"] = E5.strat_codes(Z, True)
    E5.test(Z, "HOLD", "rvol", lambda x: x >= 1.75, lambda x: x < 0.93, False, f"HF3 {lab}", +1)
open(E10 + "/out/r10_e5_cleanbase.txt", "w").write("\n".join(lines) + "\n")
