#!/usr/bin/env python3
"""T5 target attribution rule T-ATTR (analyst A proposal), evaluated on probed PineTS runs.

usage: attr_rule.py FULL.json LATER.json SKIP [--W 199] [--K 2] [--key "probe tgtFormT,probe nearF"] [--json OUT]
       --key takes one key-time plot or several (bar-wise minimum, na ignored). The proposed rule reads the two
       selection inputs that carry history: the displayed target and the nearest in-band live candidate (the probe
       plots "probe tgtFormT" and "probe nearF"; in the S9 file one exported plot, "PARITY S9 selFormT [L1]" = the
       minimum of the two formT values, na when neither exists).

Rule (per target plot X; KX = the key-time series of the run):
  T0 = open time of the later run's first bar; TW = open time of later bar W.
       W = 199: the later run's first bar with ATR200, so the pool unit atrE = max(A, ATR200) is defined in both runs
       (ARCH §20.2 R-53: before it the later run ejects at 15·A and re-enters within 10·A, the full run at 15·atrE).
  disagreement on later bar j: not same(X_F[s + j], X_L[j]) (harness tolerance, relative 1e-9; na == na).
  direct(j):     KX_F[s + j] < TW  or  KX_L[j] < TW   (a selection input formed before TW, in either run; every bar
                 j < W qualifies, since a displayed object never forms after the bar that shows it)
  attributed(j): direct(j') for some j' in [j - K, j] in the same disagreement episode as j
                 (knock-on through the selection memory: incumbent retention and the 2-bar challenger)
  An event plot that reports the committed target of t-1 (Swept DOL Price) reads direct() on j - 1 and j.
  Verdict: tail agreement >= 98 % over the last 1,000 bars on ALL disagreements, the unattributed ones have
  bars_to_converge <= 2H, and (cap) attributed disagreements on later bars j >= W are at most 2 % of the compared
  bars j >= W; attributed ones are reported (count, episodes, longest, bars_to_converge, the post-W share, causes).
Distance plot (D2): a "DOL Dist ATR [L2]" disagreement on j is ATR-explained when DOL Price agrees on j (then
  abs(P - C) agrees and only A differs: dAtr = abs(P - C) / atr14). It is attributed when ATR-explained and j < N_A,
  N_A = 13 + ceil(ln(10 / 1e-9) / ln(14/13)) = 324 (the ATR14 seed residue decays as (13/14)^n; a seed error up to 10x
  is below the harness tolerance from there), or when DOL Price's disagreement on j is attributed; otherwise it is
  unattributed. The cap counts the target-attributed D2 bars only (the ATR-explained ones are bounded by N_A).
"""
import json
import math
import sys

TOL = 1e-9
H = 60
TWO_H = 2 * H
N_A = 13 + math.ceil(math.log(1e9 * 10) / math.log(14 / 13))


def same(a, b, tol=TOL):
    if a is None:
        return b is None
    if b is None:
        return False
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def episodes(bars):
    out = []
    for b in bars:
        if out and b == out[-1][1] + 1:
            out[-1][1] = b
        else:
            out.append([b, b])
    return out


def summ(bars):
    eps = episodes(bars)
    return {"n": len(bars), "bars_to_converge": (bars[-1] + 1) if bars else 0, "episodes": len(eps),
            "longest": max((e[1] - e[0] + 1 for e in eps), default=0)}


def keymin(R, key):
    """the key-time series: one plot, or the bar-wise minimum of several (comma-separated; na ignored)."""
    cols = [R[k.strip()] for k in key.split(",")]
    out = []
    for vals in zip(*cols):
        v = [x for x in vals if x is not None]
        out.append(min(v) if v else None)
    return out


def tenure_starts(X):
    """for each bar, the first bar of the current run of equal values (the displayed target's selection bar as far
    as the plotted price shows it; a cropped zone edge restarts it, which can only narrow the attribution)."""
    st = []
    for i, x in enumerate(X):
        st.append(i if i == 0 or x is None or not same(x, X[i - 1]) else st[i - 1])
    return st


def target_attr(F, L, s, n, sig, lag, TW, K, key, W, L_times0, tenure=True, ref_lag=0):
    """(bad, attributed, unattributed, causes) later-bar lists for one target plot. ref_lag: the plot reports the
    committed target of t - ref_lag (Swept DOL Price: 1), whose tenure is read from "DOL Price" on j - ref_lag."""
    A, B = F[sig], L[sig]
    KF, KL = keymin(F, key), keymin(L, key)
    PF, PL = F["DOL Price"], L["DOL Price"]
    stF, stL = tenure_starts(PF), tenure_starts(PL)
    bad = [j for j in range(n) if not same(A[s + j], B[j])]
    badset = set(bad)
    ep_of = {}
    for e0, e1 in episodes(bad):
        for j in range(e0, e1 + 1):
            ep_of[j] = e0

    def direct(j):
        x, y = KF[s + j], KL[j]
        return (x is not None and x < TW) or (y is not None and y < TW)

    T0 = None

    def cause(j):
        """why a bar is attributed: 'warm' (j < W), 'prestart' (a displayed target formed before T0), 'warmform'
        (formed in [T0, TW)), 'knockon' (within K bars after such a bar in the same episode)."""
        if j < W:
            return "warm"
        for x in range(max(0, j - lag), j + 1):
            ks = [k for k in (KF[s + x], KL[x]) if k is not None]
            if any(k < T0 for k in ks):
                return "prestart"
        for x in range(max(0, j - lag), j + 1):
            if direct(x):
                return "warmform"
        return "knockon"

    def tenure_ok(j):
        """the displayed target (of t - ref_lag) of either run was selected on a bar sigma whose inputs (sigma - 1,
        sigma) were direct in either run; a full-run selection before the later start counts as direct."""
        r = j - ref_lag
        if r < 0:
            return False
        xs = []
        if PF[s + r] is not None:
            sf = stF[s + r] - s
            if sf < 0:
                return True
            xs += [sf - 1, sf]
        if PL[r] is not None:
            xs += [stL[r] - 1, stL[r]]
        return any(direct(x) for x in xs if x >= 0)

    att, un, via_ten = [], [], set()
    for j in bad:
        ok = any(jj in badset and ep_of[jj] == ep_of[j] and any(direct(x) for x in range(max(0, jj - lag), jj + 1))
                 for jj in range(max(0, j - K), j + 1))
        if not ok and tenure and tenure_ok(j):
            ok = True
            via_ten.add(j)
        (att if ok else un).append(j)
    T0 = L_times0
    causes = {}
    for j in att:
        c = "tenure" if j in via_ten else cause(j)
        causes[c] = causes.get(c, 0) + 1
    return bad, att, un, causes


def verdict(bad, att, un, n, W, tail=1000, cap=0.02):
    """Pass: unattributed bars_to_converge <= 2H, tail agreement >= 98 % on all disagreements, and the cap:
    attributed disagreements on later bars j >= W are at most 2 % of the compared bars j >= W."""
    t0 = max(0, n - tail)
    tail_bad = sum(1 for j in bad if j >= t0)
    tail_pct = round(100 * (1 - tail_bad / (n - t0)), 4)
    u = summ(un)
    post = [j for j in att if j >= W]
    post_pct = round(100 * len(post) / max(1, n - W), 4)
    return {"all": summ(bad), "attributed": summ(att), "attributed_postW": summ(post), "attributed_postW_pct": post_pct,
            "unattributed": u, "tail_agree_pct": tail_pct,
            "pass": u["bars_to_converge"] <= TWO_H and tail_pct >= 98.0 and post_pct <= 100 * cap,
            "unattributed_bars": un[:40], "attributed_postW_bars": post[:60]}


def evaluate(full, later, s, W=199, K=0, key="probe tgtFormT,probe nearF", lag_price=1, tenure=True):
    F, L = full["plots"], later["plots"]
    n = len(later["times"])
    assert len(full["times"]) == s + n and full["times"][s] == later["times"][0]
    TW = later["times"][min(W, n - 1)]
    out = {"skip": s, "W": W, "K": K, "lag_price": lag_price, "tenure": tenure, "key": key, "N_A": N_A, "signals": {}}
    sets = {}
    for sig, lag, rl in (("DOL Price", lag_price, 0), ("Swept DOL Price", lag_price + 1, 1)):
        bad, att, un, causes = target_attr(F, L, s, n, sig, lag, TW, K, key, W, later["times"][0], tenure, rl)
        sets[sig] = (set(bad), set(att))
        out["signals"][sig] = verdict(bad, att, un, n, W)
        out["signals"][sig]["attributed_by_cause"] = causes
    D_F, D_L = F["DOL Dist ATR [L2]"], L["DOL Dist ATR [L2]"]
    pbad, patt = sets["DOL Price"]
    bad = [j for j in range(n) if not same(D_F[s + j], D_L[j])]
    att = [j for j in bad if (j not in pbad and j < N_A) or (j in pbad and j in patt)]
    un = [j for j in bad if j not in set(att)]
    v = verdict(bad, att, un, n, W)
    # the cap counts the target-attributed bars only: the ATR-explained ones are bounded by N_A
    post = [j for j in att if j >= W and j in pbad]
    v["attributed_postW"] = summ(post)
    v["attributed_postW_pct"] = round(100 * len(post) / max(1, n - W), 4)
    v["attributed_postW_bars"] = post[:60]
    v["pass"] = (v["unattributed"]["bars_to_converge"] <= TWO_H and v["tail_agree_pct"] >= 98.0
                 and v["attributed_postW_pct"] <= 2.0)
    v["atr_only"] = summ([j for j in bad if j not in pbad])
    v["atr_explained_attributed"] = summ([j for j in bad if j not in pbad and j < N_A])
    out["signals"]["DOL Dist ATR [L2]"] = v
    return out


def main():
    a = sys.argv[1:]
    full, later, s = json.load(open(a[0])), json.load(open(a[1])), int(a[2])
    W = int(a[a.index("--W") + 1]) if "--W" in a else 199
    K = int(a[a.index("--K") + 1]) if "--K" in a else 0
    key = a[a.index("--key") + 1] if "--key" in a else "probe tgtFormT,probe nearF"
    lagp = int(a[a.index("--lag") + 1]) if "--lag" in a else 1
    r = evaluate(full, later, s, W, K, key, lagp, "--no-tenure" not in a)
    txt = json.dumps(r, indent=1)
    if "--json" in a:
        open(a[a.index("--json") + 1], "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
