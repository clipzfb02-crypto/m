"""R10 red-team verification of E11 C6 (SMT divergence at a liquidity sweep, chronological split).

1. Reproduce the two primary OOS coefficients by re-running e11_c6.run on the stored event file.
2. Wording check (NEW). The C6 addendum and report call the primary file 'decision one bar after the sweep; the sister
   read with Pine's one-bar delay'. In researcher A's smt_study.build, `dly` is only used for the Q2 'blead' events;
   the Q1 smt/joint label is `u <= s` (sister through the DECISION bar itself, no delay). Rebuild the Q1 events with A's
   own helpers, keeping u, verify the rebuild equals E_L3_H12_g1_d1_s0.pkl row by row, then relabel with a true Pine
   [1] read (sister known through s - 1) and re-run the pre-registered C6 primary on the relabelled events.
Outputs r10/out/r10_c6.json and r10/out/E_L3_H12_g1_pine1.pkl.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e11_c6 as C6  # noqa: E402

sys.path.insert(0, C6.ST)
import smt_study as A  # noqa: E402  (researcher A's helpers: load, atr, pivots, first_cross, nearest_pool, race_pools)

OUT = os.path.join(HERE, "out")
T0 = time.time()
PAIRS = {'index': [('ES', 'NQ'), ('NQ', 'ES'), ('ES', 'YM'), ('YM', 'ES'), ('NQ', 'YM'), ('YM', 'NQ'), ('ES', 'RTY'),
                   ('RTY', 'ES')],
         'metals': [('GC', 'SI'), ('SI', 'GC')], 'fx': [('6E', '6B'), ('6B', '6E')],
         'crypto': [('MBT', 'MET'), ('MET', 'MBT')]}


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def q1_events(Asym, Bsym, tf, L=3, w=2, maxAge=300, H=12, g=1, zone=0.2, k=1.0):
    """Q1 part of smt_study.build, verbatim logic, plus u_rel = u - t (sister crossing bar relative to the sweep)."""
    a = A.load(Asym, tf); b = A.load(Bsym, tf)
    if a is None or b is None:
        return None
    j = a.join(b, how='inner', lsuffix='A', rsuffix='B')
    if len(j) < 500:
        return None
    hA, lA, cA = j.highA.values, j.lowA.values, j.closeA.values
    hB, lB = j.highB.values, j.lowB.values
    aA = A.atr(hA, lA, cA)
    day = j.index.values.astype('datetime64[D]').astype(np.int64)
    n = len(j)
    ev = []
    for side in (1, -1):
        up = side == 1
        xA = hA if up else lA
        xB = hB if up else lB
        pv = A.pivots(xA, L, up)
        pvo = A.pivots(lA if up else hA, L, not up)
        for T in np.flatnonzero(pv):
            c = T + L
            if c + 2 >= n or T - w < 0:
                continue
            P = xA[T]
            RB = xB[T - w:T + w + 1].max() if up else xB[T - w:T + w + 1].min()
            if T + w + 1 <= c:
                seg = xB[T + w + 1:c + 1]
                if (up and seg.max() > RB) or ((not up) and seg.min() < RB):
                    continue
            end = min(n, c + 1 + maxAge)
            t = A.first_cross(xA, c + 1, end, P, up)
            u = A.first_cross(xB, c + 1, end, RB, up)
            if t < 0:
                continue
            s = t + g
            if s + H >= n:
                continue
            typ = 'smt' if (u == -1 or u > s) else 'joint'
            if u >= 0 and u < t:
                typ = 'blead_then_a'
            # Pine [1]: at the decision bar s the sister is known through s - 1
            typ1 = 'smt' if (u == -1 or u > s - 1) else 'joint'
            if u >= 0 and u < t:
                typ1 = 'blead_then_a'
            top = P + side * zone * aA[t]
            cls = 'hold' if side * (cA[t] - top) > 0 else ('reject' if side * (cA[t] - P) < 0 else 'mid')
            C, at = cA[s], aA[s]
            rev = A.first_cross(lA if up else hA, s + 1, min(n, s + 1 + 4 * H), C - side * k * at, not up)
            con = A.first_cross(hA if up else lA, s + 1, min(n, s + 1 + 4 * H), C + side * k * at, up)
            if rev < 0 and con < 0:
                r1 = np.nan
            elif con < 0 or (rev >= 0 and rev < con):
                r1 = 1.0
            elif rev < 0 or con < rev:
                r1 = 0.0
            else:
                r1 = np.nan
            ext = (hA[t:s + 1].max() if up else lA[t:s + 1].min())
            opp = A.nearest_pool(pvo, lA if up else hA, s, L, C, -side, at)
            nxt = A.nearest_pool(pv, xA, s, L, ext, side, at)
            nl = A.race_pools(hA, lA, s, opp, nxt, up, 5 * H)
            exA = side * (ext - P) / aA[t]
            ev.append(dict(typ=typ, typ_pine1=typ1, u_rel=(u - t) if u >= 0 else -999, cls=cls, side=side, r1=r1,
                           nl=nl, day=day[s], exA=exA))
    return pd.DataFrame(ev)


def main():
    res = {}
    # 1. reproduce the stored primary
    r = C6.run("L3H12_g1", C6.FILES["L3H12_g1"], with_ll=False)
    stored = json.load(open(os.path.join(EXP, "out", "c6.json")))["runs"][0]
    res["reproduce"] = {k: {s: dict(b=r[k][s]["b"], lo=r[k][s]["lo"], hi=r[k][s]["hi"], p=r[k][s]["p"],
                                    match=bool(abs(r[k][s]["b"] - stored[k][s]["b"]) < 1e-9))
                            for s in ("IS", "OOS")} for k in C6.OUTC}
    log("reproduce", res["reproduce"])
    # 2. rebuild with u kept
    parts = []
    for ac, prs in PAIRS.items():
        for tf in ('5min', '15min', '1h'):
            if ac in ('fx', 'crypto') and tf == '1h':
                continue
            for a_, b_ in prs:
                e = q1_events(a_, b_, tf)
                if e is None or len(e) == 0:
                    continue
                e['pair'] = f'{a_}/{b_}'; e['tf'] = tf; e['ac'] = ac
                e['clu'] = e['ac'] + '_' + e['day'].astype(str)
                parts.append(e)
        log("built", ac)
    R = pd.concat(parts, ignore_index=True)
    E0 = pd.read_pickle(C6.FILES["L3H12_g1"])
    same = len(R) == len(E0)
    chk = {"n_rebuilt": len(R), "n_stored": len(E0)}
    if same:
        for col in ("typ", "cls", "side", "day", "pair", "tf"):
            chk[f"eq_{col}"] = bool((R[col].to_numpy() == E0[col].to_numpy()).all())
        for col in ("r1", "nl", "exA"):
            a_, b_ = R[col].to_numpy(float), E0[col].to_numpy(float)
            chk[f"eq_{col}"] = bool(np.all((a_ == b_) | (np.isnan(a_) & np.isnan(b_))))
    res["rebuild_check"] = chk
    log("rebuild check", chk)
    # 3. relabel and re-run the primary
    Q = R[R.typ.isin(["smt", "joint"])]
    res["u_rel_of_joint_events"] = Q[Q.typ == "joint"].u_rel.value_counts().sort_index().to_dict()
    res["switched_joint_to_smt"] = int(((Q.typ == "joint") & (Q.typ_pine1 == "smt")).sum())
    res["n_joint"] = int((Q.typ == "joint").sum()); res["n_smt"] = int((Q.typ == "smt").sum())
    R1 = R.copy()
    R1["typ"] = R1["typ_pine1"]
    p1 = os.path.join(OUT, "E_L3_H12_g1_pine1.pkl")
    R1.drop(columns=["typ_pine1", "u_rel"]).to_pickle(p1)
    rp = C6.run("L3H12_g1_pine1", p1)
    res["pine1_primary"] = {k: {s: {x: rp[k][s][x] for x in ("b", "lo", "hi", "p", "n", "n_smt", "rate_smt",
                                                             "rate_joint")} for s in ("IS", "OOS")}
                            for k in C6.OUTC}
    for k in C6.OUTC:
        res["pine1_primary"][k]["oos_ll"] = rp[k]["oos_ll"]
    ps = [rp[k]["OOS"]["p"] for k in C6.OUTC]
    res["pine1_holm"] = C6.holm(ps)
    log("pine1", json.dumps(res["pine1_primary"], default=str)[:1200], res["pine1_holm"])
    json.dump(res, open(os.path.join(OUT, "r10_c6.json"), "w"), indent=1, default=str)
    log("done")


if __name__ == "__main__":
    main()
