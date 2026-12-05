"""R10 check 4: robustness of the E5 instrument hold-out (F5) to two data artefacts found by R10.
 (a) TICK DISCRETENESS. On 5m bars of thin-tick contracts ATR(14) is only a few ticks. A barrier U is reached only at the
     first tick >= U (and D at the first tick <= D), so the effective barriers sit farther out than the continuous
     geometry g = (C - D)/(U - D) assumes: HOLD continuation (U) and REJECT reversal (D) are both made harder.
     Tick-consistent baseline g' = (C - D')/(U' - D') with U', D' rounded outward to the tick grid (the gambler's-ruin
     probability of a driftless walk on the grid). e' = 1[U first] - g'. The realised outcome is unchanged (h >= U is
     the same event as h >= U'), so only the baseline moves.
 (b) VENDOR CONTRACT-SWITCH VOLUME REGIMES. Sessions whose total volume is < 30% of the instrument's median session
     (excluding the 2026-02-16 and 2026-04-03 holidays) are "collapsed"; events whose session or any of the 20 sessions in
     its RVOL baseline window is collapsed are dropped, and HF1-HF3 re-run.
Uses E5's own build/test code; tick sizes from the data lab's qc.json specs.
NOTE (R10, 2026-12-04): part (b) is too blunt. It drops 75-82% of the FX events, so "clean baseline" and "no FX" get
mixed (HF3 +0.1 pp). r10_e5_cleanbase.py replaces it: rebuild RVOLmed without the collapsed sessions and keep the
events. Part (a) stands.
Run: python3 -I r10_e5_checks.py -> ../out/r10_e5_checks.txt
"""
import json
import sys

import numpy as np
import pandas as pd

E10 = "/home/user/m/apex/validation/python/experiments/E10_volume_vwap"
sys.path.insert(0, E10)
import e10lib as L  # noqa: E402
import e5_fresh_instruments as E5  # noqa: E402

lines = []


def say(s=""):
    print(s, flush=True); lines.append(s)


E5.say = say
HOL = [pd.Timestamp("2026-02-16"), pd.Timestamp("2026-04-03")]
allE = []; info = []
for sym in E5.SYMS:
    tick = json.load(open(f"/home/user/m/apex/validation/data/qc/{sym}.qc.json"))["spec"]["tick"]
    d, E = E5.build(sym)
    A = L.atr(d)
    r = E[E.res.isin(["U", "D"])].copy()
    t = r.t.values; side = r.side.values
    a = A[t - 1]; ct = d.close.values[t]
    lvl = ct + side * (a - 2 * a * r.g.values)          # invert g = (C - D)/(U - D), U - D = 2a
    U = lvl + side * a; D = lvl - side * a
    q = lambda x: np.round(x / tick, 6)                   # noqa: E731
    up_c = np.where(side > 0, np.ceil(q(U)), np.floor(q(U))) * tick     # continuation barrier rounded outward
    dn_c = np.where(side > 0, np.floor(q(D)), np.ceil(q(D))) * tick     # reversal barrier rounded outward
    g2 = (ct - dn_c) / (up_c - dn_c)
    r["g2"] = g2; r["e2"] = (r.res == "U").astype(float) - g2
    r["atr_ticks"] = a / tick
    # (b) collapsed sessions
    sv = d.groupby("sess").volume.sum()
    col = (sv < 0.3 * sv.median()) & ~sv.index.isin(HOL)
    sl = list(sv.index); bad = set()
    for k, s in enumerate(sl):
        if col.iloc[max(0, k - 20):k + 1].any():
            bad.add(s)
    r["contam"] = pd.to_datetime(d.sess.values[t]).isin(list(bad))
    info.append((sym, tick, np.median(a / tick), int(col.sum()), r.contam.mean()))
    allE.append(r)
E = pd.concat(allE, ignore_index=True)
say("R10 E5 robustness (21 instruments, E5 events and code)")
say("  per instrument: median ATR(5m) in ticks; collapsed sessions; share of resolved events in contaminated sessions")
say("  " + ", ".join(f"{s} {m:.1f}t/{c}/{f*100:.0f}%" for s, _, m, c, f in info))

say("\n(a) base rates with the continuous g (as E5) and the tick-consistent g'")
for cls in ["HOLD", "REJECT"]:
    Y = E[E.cls == cls]
    r1 = L.block_boot_mean(Y.e.values, Y.blk.values, 2000)
    r2 = L.block_boot_mean(Y.e2.values, Y.blk.values, 2000)
    say(f"  {cls:6s} n {len(Y)}: e(g) {r1[0]*100:+.2f} pp [{r1[1]*100:+.2f}, {r1[2]*100:+.2f}]   "
        f"e(g') {r2[0]*100:+.2f} pp [{r2[1]*100:+.2f}, {r2[2]*100:+.2f}]   mean g {Y.g.mean():.3f} g' {Y.g2.mean():.3f}")
    for lab, m in [("ATR < 10 ticks", Y.atr_ticks < 10), ("ATR 10-30 ticks", (Y.atr_ticks >= 10) & (Y.atr_ticks < 30)),
                   ("ATR >= 30 ticks", Y.atr_ticks >= 30)]:
        Z = Y[m]
        if len(Z) > 50:
            say(f"      {lab:16s} n {len(Z):5d}: e(g) {Z.e.mean()*100:+.2f}  e(g') {Z.e2.mean()*100:+.2f} pp")
# within-instrument link between RVOL class and ATR in ticks (the channel through which (a) could reach HF3)
H = E[E.cls == "HOLD"]
hi = H.rvol >= 1.75; lo = H.rvol < 0.93
rat = [np.median(H[hi & (H.sym == s)].atr_ticks) / np.median(H[lo & (H.sym == s)].atr_ticks) for s in E5.SYMS
       if (hi & (H.sym == s)).sum() > 5 and (lo & (H.sym == s)).sum() > 5]
say(f"  HOLD events, ATR in ticks, high-RVOL / low-RVOL median ratio within instrument: median {np.median(rat):.2f} "
    f"(range {min(rat):.2f}-{max(rat):.2f})")


def family(E, lab):
    E = E.copy()
    E["st_rng"] = E5.strat_codes(E, False); E["st_clk"] = E5.strat_codes(E, True)
    r1 = E5.test(E, "REJECT", "rvol", lambda x: x < 0.93, lambda x: x >= 1.75, True, f"HF1 [{lab}]", +1)
    r2 = E5.test(E, "REJECT", "vpct", lambda x: x >= 0.8, lambda x: x <= 0.4, False, f"HF2 [{lab}]", -1)
    r3 = E5.test(E, "HOLD", "rvol", lambda x: x >= 1.75, lambda x: x < 0.93, False, f"HF3 [{lab}]", +1)
    adj = L.holm([r1[3], r2[3], r3[3]])
    out = []
    for nm, r, a, sgn in [("HF1", r1, adj[0], +1), ("HF2", r2, adj[1], -1), ("HF3", r3, adj[2], +1)]:
        ok = sgn * r[0] >= 0.03 and (r[1] > 0 or r[2] < 0) and a < 0.05 and r[4] > r[5] / 2
        out.append(f"{nm} {r[0]*100:+.1f} pp [{r[1]*100:+.1f}, {r[2]*100:+.1f}] Holm {a:.3f} sign {r[4]}/{r[5]} {'PASS' if ok else 'FAIL'}")
    say(f"  SUMMARY [{lab}]: " + "; ".join(out))


say("\n(b0) E5 as run (continuous g) -- must reproduce F5")
family(E, "as E5")
say("\n(a') HF1-HF3 with the tick-consistent outcome e'")
family(E.assign(e=E.e2), "tick-consistent g'")
say("\n(b) HF1-HF3 without events in collapse-contaminated sessions")
family(E[~E.contam], "no contaminated sessions")
say("\n(a'+b) both")
family(E[~E.contam].assign(e=E.e2[~E.contam]), "tick-consistent, no contaminated sessions")
open(E10 + "/out/r10_e5_checks.txt", "w").write("\n".join(lines) + "\n")
