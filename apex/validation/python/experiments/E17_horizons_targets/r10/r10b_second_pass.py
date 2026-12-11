"""R10 second pass (2026-12-04): independent checks of the FIRST R10 pass and of the E17 headline claims.

Written by a second red-team verifier who did not trust the first R10 pass. Nothing here reuses r10_*.py code; the
E17 production modules are used only for data loading (e17data.load) and for the stored per-dataset arrays
out/<name>.npz (shown bit-identical to a fresh e17run.py rerun for all 17 datasets).

  A. claims     : headline numbers of Parts B/D and of the R10 corrections, re-read from results_{dev,test}.json,
                  decisions_test.json and dev_choices.json with plain dict access.
  B. per-dataset: TEST ECE / CITL of L2 and F3 and U3 terminal coverage per dataset, own code (10 equal-width bins,
                  A7 bounds), to recount the R10.5 failure counts (29 / 24 / 49 of 136).
  C. kalman     : own numpy local-linear-trend filter with the stored TEST-fit (r, q_mu, q_beta); TEST P3 forecast
                  split into level part (mu - C)/ATR and slope part k*beta/ATR; PMAE ratios vs the RW (R10.3).
  D. generic    : own pivot / structure-bias engine (plain Python loops, written from Part A3) and own forward
                  excursions; GEN_bias = training survival of side- and bias-matched maximum excursions; BSS of L2 and
                  GEN_bias vs L0 on TEST, 1h and 15m families (R10.4).
Usage: r10b_second_pass.py [A] [B] [C] [D]   -> out/r10/second_pass_<part>.txt
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e17data  # noqa: E402

OUT = os.path.join(EXP, "out")
OUTD = os.path.join(OUT, "r10")
HS = [5, 10, 20, 40, 60, 80, 100, 120]
FAMS = ["1m", "5m", "15m", "1h"]
LINES = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LINES.append(s)


def J(stage):
    return json.load(open(os.path.join(OUT, f"results_{stage}.json")))


# ------------------------------------------------------------------------------------------------ A. claims
def part_a():
    R, D = J("test"), J("dev")
    dec = json.load(open(os.path.join(OUT, "decisions_test.json")))
    ev = {f: R[f]["eval"] for f in FAMS}
    rng = lambda xs: f"{min(xs):+.4f} .. {max(xs):+.4f}"  # noqa: E731
    # T1 directional
    dm = ["D2_trend", "D3_mom", "D4_meanrev", "D5_bias", "D6_logit"]
    bss = [ev[f]["dir"][str(H)][m]["bss"] for f in FAMS for H in HS for m in dm]
    auc_all = [ev[f]["dir"][str(H)][m]["auc"] for f in FAMS for H in HS for m in dm]
    auc6 = [ev[f]["dir"][str(H)]["D6_logit"]["auc"] for f in FAMS for H in HS]
    bss_rule = [ev[f]["dir"][str(H)][m]["bss"] for f in FAMS for H in HS for m in dm[:4]]
    say("T1 dir BSS all models", rng(bss), "| rule baselines D2-D5", rng(bss_rule))
    say("T1 AUC D6", rng(auc6), "| all models", rng(auc_all))
    for k in ("dir", "liq", "fp", "mag", "path"):
        d = dec[k]
        say(f"decisions {k}: n={len(d)} present(SE)={sum(bool(v['present']) for v in d.values())} "
            f"present(literal)={sum(bool(v['present_literal']) for v in d.values())} "
            f"meaningful={sum(bool(v.get('meaningful')) for v in d.values())} "
            f"calibrated={sum(bool(v.get('calibrated')) for v in d.values()) if k != 'path' else 'n/a'}")
    # which fp tests fail
    fails = [k for k, v in dec["fp"].items() if not v["meaningful"]]
    say("fp not meaningful:", fails)
    # T2 / T3
    for key, m in (("liq", "L2_surface"), ("liq", "L3_logit"), ("fp", "F3_logit"), ("fp", "F1_martingale"),
                   ("fp", "F2_brownian_race"), ("liq", "L1_brownian")):
        b5 = [ev[f][key]["5"][m]["bss"] for f in FAMS]
        b120 = [ev[f][key]["120"][m]["bss"] for f in FAMS]
        eces = [ev[f][key][str(H)][m]["ece"] for f in FAMS for H in HS]
        citl = [ev[f][key][str(H)][m]["citl"] for f in FAMS for H in HS]
        auc5 = [ev[f][key]["5"][m]["auc"] for f in FAMS]
        auc120 = [ev[f][key]["120"][m]["auc"] for f in FAMS]
        cal = sum(dec[key][f"{f}|{H}|{m}"]["calibrated"] for f in FAMS for H in HS)
        say(f"{m}: BSS H5 {rng(b5)} H120 {rng(b120)} | ECE max {max(eces):.4f} | CITL {rng(citl)} | "
            f"AUC H5 {rng(auc5)} H120 {rng(auc120)} | calibrated {cal}/32")
    g = [ev[f]["liq"][str(H)]["L2_surface"]["bss"] - ev[f]["liq"][str(H)]["L1_brownian"]["bss"]
         for f in FAMS for H in (5,)]
    g20 = [ev[f]["liq"][str(H)]["L2_surface"]["bss"] - ev[f]["liq"][str(H)]["L1_brownian"]["bss"]
           for f in FAMS for H in (5, 10, 20)]
    say("L2 - L1 BSS gap H5", rng(g), "H<=20", rng(g20))
    gF = [ev[f]["fp"][str(H)]["F3_logit"]["bss"] - ev[f]["fp"][str(H)]["F2_brownian_race"]["bss"]
          for f in FAMS for H in HS]
    say("F3 - F2 BSS gap all cells", rng(gF))
    for f in FAMS:
        say(f"  L2 H60 {f}: bss {ev[f]['liq']['60']['L2_surface']['bss']:.4f} ci {ev[f]['liq']['60']['L2_surface']['bss_ci']}"
            f" | F3 H60 ci {ev[f]['fp']['60']['F3_logit']['bss_ci']} | D6 H60 ci {ev[f]['dir']['60']['D6_logit']['bss_ci']}")
    # T4
    g1 = [(f, H, ev[f]["mag"][str(H)]["G1_brownian"]["skill"]) for f in FAMS for H in HS]
    say("G1 worse than G0 in", sum(x[2] < 0 for x in g1), "of 32; non-negative:",
        [(f, H, round(s, 4)) for f, H, s in g1 if s >= 0])
    mag_pm = [(k, v["skill"]) for k, v in dec["mag"].items() if v["meaningful"]]
    say("mag meaningful cells:", len(mag_pm), "skill range", rng([x[1] for x in mag_pm]))
    # T5
    pr = [ev[f]["path"][str(H)][m]["pmae_ratio"] for f in FAMS for H in HS for m in
          ["P1_OLS_raw", "P2_OLS_shrunk", "P3_Kalman_raw", "P4_Kalman_shrunk", "P5_regime_raw", "P6_regime_shrunk"]]
    say("path min PMAE ratio", f"{min(pr):.4f}", "| P1 range",
        rng([ev[f]["path"][str(H)]["P1_OLS_raw"]["pmae_ratio"] for f in FAMS for H in HS]))
    say("P5 range", rng([ev[f]["path"][str(H)]["P5_regime_raw"]["pmae_ratio"] for f in FAMS for H in HS]),
        "P6 range", rng([ev[f]["path"][str(H)]["P6_regime_shrunk"]["pmae_ratio"] for f in FAMS for H in HS]))
    say("PBO path_H60", {f: round(R[f]["pbo"]["path_H60"].get("pbo", np.nan), 3) for f in FAMS},
        "dir_H60", {f: round(R[f]["pbo"]["dir_H60"].get("pbo", np.nan), 3) for f in FAMS})
    # bands
    ub = dec["bands"]
    for f in FAMS:
        say(f"U3 terminal calibrated {f}:", [H for H in HS if ub[f"{f}|{H}|U3"]["cal"]],
            "path-mean:", [H for H in HS if ub[f"{f}|{H}|U3"]["cal_path"]])
    ins = [ev[f]["bands"][str(H)]["U3"]["whole_path_inside"] for f in FAMS for H in (5,)]
    ins120 = [ev[f]["bands"][str(H)]["U3"]["whole_path_inside"] for f in FAMS for H in (120,)]
    say("U3 whole-path-inside H5", rng(ins), "H120", rng(ins120))
    # T6
    nets = [ev[f]["trade"][str(H)]["net_R"] for f in FAMS for H in HS]
    gross_lo = [(f, H, ev[f]["trade"][str(H)]["gross_R"][1][0]) for f in FAMS for H in HS]
    net_hi = [(f, H, ev[f]["trade"][str(H)]["net_R_ci"][1]) for f in FAMS for H in HS]
    say("trade net R", rng(nets), "| gross CI lower > 0 in", sum(x[2] > 0 for x in gross_lo), "cells",
        "| net CI upper > 0 in", sum(x[2] > 0 for x in net_hi), "cells")
    dsr = R["dsr_trade"]
    dv = {k: (v if not isinstance(v, dict) else v.get("dsr", v.get("psr"))) for k, v in dsr.items()}
    say("DSR max", max(dv.items(), key=lambda kv: kv[1]))
    w5 = [ev[f]["trade"]["5"]["F3_as_win_prob"] for f in FAMS]
    say("F3-as-win H5 BSS", rng([x["bss"] for x in w5]), "ECE", rng([x["ece"] for x in w5]),
        "share time exit H5", rng([ev[f]["trade"]["5"]["share_time"] for f in FAMS]))
    w60 = [ev[f]["trade"][str(H)]["F3_as_win_prob"]["bss"] for f in FAMS for H in (60, 80, 100, 120)]
    say("F3-as-win H>=60 BSS", rng(w60))
    edge1h = [(H, round(ev["1h"]["trade"][str(H)]["edge_vs_random"], 4), ev["1h"]["trade"][str(H)]["edge_ci"])
              for H in HS]
    say("1h edge vs random", edge1h)
    # transfer
    for f in FAMS:
        t = R[f]["transfer"]
        say(f"transfer {f}: L2 5->60 ece {t['L2']['5->60']['ece']:.3f} citl {t['L2']['5->60']['citl']:+.3f} | native "
            f"{t['L2']['60->60']['ece']:.3f} | U3 raw {t['U3band']['5->60']['cov_raw']:.3f} sqrt "
            f"{t['U3band']['5->60']['cov_sqrt_rescaled']:.3f} terc "
            f"{[round(v, 2) for v in t['U3band']['5->60']['cov_rescaled_terc'].values()]}")
    # style choices and TEST re-check
    ch = json.load(open(os.path.join(OUT, "dev_choices.json")))
    for f in FAMS:
        say(f"dev_choices {f}: usable {ch[f]['usable']} default {ch[f]['default']}")
        tst = []
        for H in HS:
            b = ev[f]["bands"][str(H)]["U3"]
            a_ok = abs(b["cov_terminal"] - .8) <= .05 and all(abs(v - .8) <= .08 for v in b["cov_terminal_terc"].values())
            l2 = ev[f]["liq"][str(H)]["L2_surface"]
            b_ok = l2["ece"] <= .05 and abs(l2["citl"]) <= .03
            cb = ev[f]["trade"][str(H)]["cost_burden"]
            c_ok = all(v <= .10 for v in cb.values())
            if a_ok and b_ok and c_ok:
                tst.append(H)
            elif f == "1h" and H in (5, 10, 60):
                say(f"   1h TEST H={H}: band {a_ok} L2 {b_ok} (citl {l2['citl']:+.4f}) cost {c_ok} "
                    f"{ {k: round(v, 3) for k, v in cb.items() if v > .09} }")
        say(f"   TEST re-check (a)-(c) pass: {tst}")
        if f == "1h":
            dcb = D[f]["eval"]["trade"]["10"]["cost_burden"]["BTC_1h"]
            say(f"   1h WF-dev BTC cost burden H=10 {dcb:.3f}; WF-dev L2 CITL H=60 "
                f"{D[f]['eval']['liq']['60']['L2_surface']['citl']:+.4f}")
    # invalidation
    dinv = json.load(open(os.path.join(OUT, "decisions_dev.json"))).get("inval", {})
    tinv = dec.get("inval", {})
    for nm, dd in (("WF-dev", dinv), ("TEST", tinv)):
        o1 = [k for k, v in dd.items() if isinstance(v, dict) and "O1" in k and v.get("sig")]
        say(f"inval {nm}: keys sample {list(dd)[:3]}")
        break
    for H in (120,):
        for f in ("1m", "5m", "15m", "1h"):
            c = ev[f]["inval"][str(H)]["I3_vol_shock"]["O1_excess"]
            say(f"I3 O1 H120 {f}: {c['diff']:+.4f} {c['ci']}")


# ------------------------------------------------------------------------------------------------ B. per-dataset
def ece_citl(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    bins = np.minimum((p * 10).astype(int), 9)
    e = sum(abs(p[bins == b].sum() - y[bins == b].sum()) for b in range(10)) / len(p)
    return e, p.mean() - y.mean()


def part_b():
    tot = {"L2": 0, "F3": 0, "U3": 0}
    detail = {"L2": [], "F3": [], "U3": []}
    for f in FAMS:
        for nm in e17data.FAMILIES[f]:
            z = np.load(os.path.join(OUT, f"{nm}.npz"))
            te = z["split"] == 4
            for key, yk, pk, mi in (("L2", "yliq", "pliq", 2), ("F3", "yfp", "pfp", 3)):
                bad = []
                for hi, H in enumerate(HS):
                    y = z[yk][:, hi]
                    p = z[pk][:, hi, mi]
                    m = te & np.isfinite(y) & np.isfinite(p) & np.isfinite(z[pk][:, hi, 0])
                    e, c = ece_citl(p[m], y[m])
                    if e > 0.05 or abs(c) > 0.03:
                        bad.append(H)
                tot[key] += len(bad)
                detail[key].append((nm, bad))
            bad = []
            for hi, H in enumerate(HS):
                v = z["interm"][:, hi, 1]
                m = te & np.isfinite(v)
                cov = v[m].mean()
                tc = [v[m & (z["terc"] == g)].mean() for g in range(3)]
                if abs(cov - 0.8) > 0.05 or any(abs(x - 0.8) > 0.08 for x in tc):
                    bad.append(H)
            tot["U3"] += len(bad)
            detail["U3"].append((nm, bad))
    for k in ("U3", "L2", "F3"):
        say(f"{k}: failing dataset x H cells on TEST = {tot[k]} of 136")
        for nm, b in detail[k]:
            if b:
                say(f"   {nm}: {len(b)} {b}")


# ------------------------------------------------------------------------------------------------ C. kalman
def own_llt(y, A, bad, r, qm, qb):
    """Local linear trend filter, written from Part A4 (P3): obs var (r*ATR_t)^2, level var (qm*ATR_{t-1})^2,
    slope var (qb*ATR_{t-1})^2; same diffuse start as Part A leaves open (P0 = 1e2*ATR_0^2, 1e-2 of that for slope)."""
    n = len(y)
    mu = np.empty(n)
    be = np.empty(n)
    x = np.array([y[0], 0.0])
    a0 = A[0] if A[0] > 0 else 1.0
    P = np.array([[1e2 * a0 ** 2, 0.0], [0.0, 1.0 * a0 ** 2]])
    F = np.array([[1.0, 1.0], [0.0, 1.0]])
    ap = A[0]
    for t in range(n):
        at = A[t] if (np.isfinite(A[t]) and A[t] > 0) else ap
        if t > 0:
            x = F @ x
            P = F @ P @ F.T + np.diag([(qm * ap) ** 2, (qb * ap) ** 2])
        if not bad[t]:
            S = P[0, 0] + (r * at) ** 2
            K = P[:, 0] / S
            v = y[t] - x[0]
            x = x + K * v
            P = P - np.outer(K, P[0, :])
        mu[t], be[t] = x
        ap = at
    return mu, be


def part_c(names=("NQL_1h", "YM_1h", "BTC_1h", "NQ_5m")):
    for nm in names:
        df, meta = e17data.load(nm)
        c = df.close.values
        h, l = df.high.values, df.low.values
        pc = np.r_[np.nan, c[:-1]]
        tr = np.where(np.isnan(pc), h - l, np.maximum(h, pc) - np.minimum(l, pc))
        atr = np.full(len(c), np.nan)
        atr[13] = tr[:14].mean()
        for i in range(14, len(c)):
            atr[i] = atr[i - 1] + (tr[i] - atr[i - 1]) / 14
        A = atr.copy()
        A[~np.isfinite(A)] = A[np.isfinite(A)][0]
        z = np.load(os.path.join(OUT, f"{nm}.npz"))
        kp = z["kalman"]
        row = [r for r in kp if r[0] == "test"][0]
        r_, qm, qb = float(row[1]), float(row[2]), float(row[3])
        mu, be = own_llt(c, A, df.bad.values.astype(bool), r_, qm, qb)
        te = np.flatnonzero(z["split"] == 4)
        t = z["t"][te]
        at = z["atr"][te]
        assert np.allclose(at, atr[t]), "ATR differs"
        vk = z["validk"][te]
        lev = (mu[t] - c[t]) / at
        slp = be[t] / at
        out = []
        for hi, H in ((2, 20), (4, 60), (7, 120)):
            m = vk >= H
            k = np.arange(1, H + 1)
            Zk = (c[t[m][:, None] + k[None, :]] - c[t[m]][:, None]) / at[m][:, None]
            e0 = np.abs(Zk).mean(1).sum()
            el = np.abs(lev[m][:, None] - Zk).mean(1).sum()
            es = np.abs(k[None, :] * slp[m][:, None] - Zk).mean(1).sum()
            ef = np.abs(lev[m][:, None] + k[None, :] * slp[m][:, None] - Zk).mean(1).sum()
            st = z["pmae"][te[m], hi, 3].sum() / z["pmae"][te[m], hi, 0].sum()
            out.append(f"H={H}: level-only {el / e0:.4f} slope-only {es / e0:.4f} full {ef / e0:.4f} stored {st:.4f}")
        say(f"{nm}: q_beta {qb:.3g}; TEST sd(beta/ATR) {slp.std():.4f}; " + " | ".join(out))


# ------------------------------------------------------------------------------------------------ D. generic
def own_bias(h, l, c, L=5):
    """Part A3 structure bias written as plain loops: pivot at p (strict left, non-strict right, length L) usable from
    p + L; +1 after a close above the most recent confirmed swing high (once per pivot), -1 below the low."""
    n = len(c)
    out = np.zeros(n, np.int64)
    last_ph = last_pl = None
    ph_used = pl_used = True
    b = 0
    for t in range(n):
        p = t - L
        if p >= L:
            left_h = h[p - L:p]
            right_h = h[p + 1:t + 1]
            if (left_h < h[p]).all() and (right_h <= h[p]).all():
                last_ph, ph_used = h[p], False
            left_l = l[p - L:p]
            right_l = l[p + 1:t + 1]
            if (left_l > l[p]).all() and (right_l >= l[p]).all():
                last_pl, pl_used = l[p], False
        if not ph_used and c[t] > last_ph:
            b, ph_used = 1, True
        if not pl_used and c[t] < last_pl:
            b, pl_used = -1, True
        out[t] = b
    return out


def part_d(fams=("15m", "1h")):
    SPL = [(0.3, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 1.0)]
    for fam in fams:
        acc = []
        for nm in e17data.FAMILIES[fam]:
            df, meta = e17data.load(nm)
            h, l, c = df.high.values, df.low.values, df.close.values
            n = len(c)
            pc = np.r_[np.nan, c[:-1]]
            tr = np.where(np.isnan(pc), h - l, np.maximum(h, pc) - np.minimum(l, pc))
            atr = np.full(n, np.nan)
            atr[13] = tr[:14].mean()
            for i in range(14, n):
                atr[i] = atr[i - 1] + (tr[i] - atr[i - 1]) / 14
            bad = df.bad.values.astype(bool)
            seg = df.seg.values
            # own window validity: first u > t that is bad or in another segment
            nxt = np.full(n, n)
            cur = n
            for t in range(n - 1, -1, -1):
                nxt[t] = cur
                if bad[t] or (t > 0 and seg[t] != seg[t - 1]):
                    cur = t
            tt = np.arange(n)
            vk = np.minimum(120, np.minimum(nxt - tt - 1, n - 1 - tt))
            orig = tt[(tt >= 600) & ~bad & (vk >= 1) & np.isfinite(atr) & (atr > 0)]
            vko = vk[orig]
            z = np.load(os.path.join(OUT, f"{nm}.npz"))
            N = len(orig)
            e0 = int(0.7 * N)
            te = np.flatnonzero(z["split"] == 4)
            same = len(te) == N - e0 and np.array_equal(orig[e0:], z["t"][te])
            bias = own_bias(h, l, c)
            # forward max excursions in ATR_t units, only for complete windows
            XU = np.full((N, 8), np.nan)
            XD = np.full((N, 8), np.nan)
            hmax = h.copy()
            lmin = l.copy()
            for kk in range(1, 121):
                sh = np.r_[h[kk:], np.full(kk, np.nan)]
                sl = np.r_[l[kk:], np.full(kk, np.nan)]
                hmax = np.fmax(hmax, sh) if kk > 1 else sh.copy()
                lmin = np.fmin(lmin, sl) if kk > 1 else sl.copy()
                if kk in HS:
                    j = HS.index(kk)
                    ok = vko >= kk
                    XU[ok, j] = (hmax[orig[ok]] - c[orig[ok]]) / atr[orig[ok]]
                    XD[ok, j] = (c[orig[ok]] - lmin[orig[ok]]) / atr[orig[ok]]
            trn = np.flatnonzero(orig + 121 <= orig[e0])
            a = z["a"][te]
            s = z["s"][te]
            yl = z["yliq"][te]
            # label identity on own excursions
            own = np.where(s[:, None] == 1, XU[e0:], XD[e0:])
            mm = np.isfinite(yl)
            ident = np.array_equal(yl[mm], (own[mm] >= np.repeat(a[:, None], 8, 1)[mm]).astype(float))
            pb = np.full((len(te), 8), np.nan)
            for j in range(8):
                for sg, X in ((1, XU), (-1, XD)):
                    E = np.sort(X[trn[bias[orig[trn]] == sg], j])
                    E = E[np.isfinite(E)]
                    rows = s == sg
                    pb[rows, j] = np.clip(1 - np.searchsorted(E, a[rows], side="left") / len(E), 1e-4, 1 - 1e-4)
            g = os.path.join(OUTD, f"generic_{nm}.npz")
            rg = np.load(g)["pb"][te] if os.path.exists(g) else None
            mdiff = np.nanmax(np.abs(rg - pb)) if rg is not None else np.nan
            say(f"{nm}: own TEST origins == E17 origins: {same}; label identity on own excursions: {ident}; "
                f"max |own GEN_bias - R10 GEN_bias| = {mdiff:.2e}")
            acc.append(dict(y=yl, p0=z["pliq"][te, :, 0], p2=z["pliq"][te, :, 2], pb=pb))
        cat = {k: np.concatenate([d[k] for d in acc]) for k in acc[0]}
        for j, H in enumerate(HS):
            y = cat["y"][:, j]
            m = np.isfinite(y) & np.isfinite(cat["p2"][:, j]) & np.isfinite(cat["pb"][:, j])
            yy = y[m]
            b0 = ((cat["p0"][m, j] - yy) ** 2).mean()
            b2 = 1 - ((cat["p2"][m, j] - yy) ** 2).mean() / b0
            bb = 1 - ((cat["pb"][m, j] - yy) ** 2).mean() / b0
            say(f"  [{fam} TEST H={H}] n={m.sum()} BSS L2 {b2:.4f} GEN_bias {bb:.4f} diff {b2 - bb:+.4f} "
                f"CITL L2 {cat['p2'][m, j].mean() - yy.mean():+.4f} GEN_bias {cat['pb'][m, j].mean() - yy.mean():+.4f}")


def part_e(names=("YM_1h", "RTY_5m", "NQ_1m"), n_pick=500, seed=20261204):
    """Brute-force scenario geometry from Part A3 for random TEST origins of datasets NOT covered by the first R10
    pass (r10_indep: NQL_1h, ES_5m, RTY_1m, CL_1h, NQL_15m, BTC_1h). For origin t: pivots p <= t - 5 (strict left,
    non-strict right); a swing high is untaken iff max(high[p+1..t]) <= high[p]; prior-session high = max high of the
    previous session, untaken iff no high of the current session (up to t) exceeds it. Target = nearest untaken pool
    on side s at distance in [0.25, 8] ATR (swing or prior-session extreme); boundary = nearest untaken swing pool on
    side -s in [0.25, 8]. Then the touch times and labels y_liq, y_fp (same-bar tie = invalidation first) at all H."""
    rng = np.random.default_rng(seed)
    for nm in names:
        df, meta = e17data.load(nm)
        h, l, c = df.high.values, df.low.values, df.close.values
        n = len(c)
        pc = np.r_[np.nan, c[:-1]]
        tr = np.where(np.isnan(pc), h - l, np.maximum(h, pc) - np.minimum(l, pc))
        atr = np.full(n, np.nan)
        atr[13] = tr[:14].mean()
        for i in range(14, n):
            atr[i] = atr[i - 1] + (tr[i] - atr[i - 1]) / 14
        sess = df.sess.values.astype("datetime64[D]").astype(np.int64)
        isph = np.zeros(n, bool)
        ispl = np.zeros(n, bool)
        for p in range(5, n - 5):
            isph[p] = (h[p - 5:p] < h[p]).all() and (h[p + 1:p + 6] <= h[p]).all()
            ispl[p] = (l[p - 5:p] > l[p]).all() and (l[p + 1:p + 6] >= l[p]).all()
        z = np.load(os.path.join(OUT, f"{nm}.npz"))
        te = np.flatnonzero((z["split"] == 4) & z["scen"])
        pick = rng.choice(te, size=min(n_pick, len(te)), replace=False)
        mism = {"a": 0, "b": 0, "yliq": 0, "yfp": 0}
        nlab = 0
        for r in pick:
            t = int(z["t"][r])
            s = int(z["s"][r])
            A_, C_ = atr[t], c[t]
            ps = np.arange(5, t - 4)
            # running max of high over (p, t] for every p, by reverse cumulative max
            hm = np.maximum.accumulate(h[t:4:-1])[::-1]       # hm[i] = max(h[5+i .. t])
            lm = np.minimum.accumulate(l[t:4:-1])[::-1]
            after_h = np.r_[hm[1:], -np.inf][: len(ps)]       # max(h[p+1 .. t])
            after_l = np.r_[lm[1:], np.inf][: len(ps)]
            up_sw = h[ps][isph[ps] & (after_h <= h[ps])]
            dn_sw = l[ps][ispl[ps] & (after_l >= l[ps])]
            cur = np.flatnonzero(sess[: t + 1] == sess[t])[0]
            prev = np.flatnonzero(sess[:cur] == sess[cur - 1]) if cur > 0 else np.array([], int)
            pdh = h[prev].max() if len(prev) else np.nan
            pdl = l[prev].min() if len(prev) else np.nan
            pdh_alive = len(prev) > 0 and not (h[cur:t + 1] > pdh).any()
            pdl_alive = len(prev) > 0 and not (l[cur:t + 1] < pdl).any()

            def near_up(vals):
                v = vals[(vals >= C_ + 0.25 * A_)]
                return v.min() if len(v) and v.min() <= C_ + 8 * A_ else np.nan

            def near_dn(vals):
                v = vals[(vals <= C_ - 0.25 * A_)]
                return v.max() if len(v) and v.max() >= C_ - 8 * A_ else np.nan
            sw_up, sw_dn = near_up(up_sw), near_dn(dn_sw)
            if s == 1:
                T = sw_up
                if pdh_alive and C_ + 0.25 * A_ <= pdh <= C_ + 8 * A_ and (np.isnan(T) or pdh < T):
                    T = pdh
                I = sw_dn
            else:
                T = sw_dn
                if pdl_alive and C_ - 8 * A_ <= pdl <= C_ - 0.25 * A_ and (np.isnan(T) or pdl > T):
                    T = pdl
                I = sw_up
            a_ = s * (T - C_) / A_
            b_ = s * (C_ - I) / A_
            mism["a"] += not np.isclose(a_, z["a"][r], rtol=0, atol=1e-9)
            mism["b"] += not np.isclose(b_, z["b"][r], rtol=0, atol=1e-9)
            vk = int(z["validk"][r])
            for hi, H in enumerate(HS):
                if vk < H:
                    continue
                nlab += 1
                hh, ll = h[t + 1:t + H + 1], l[t + 1:t + H + 1]
                hitT = (hh >= T) if s == 1 else (ll <= T)
                hitI = (ll <= I) if s == 1 else (hh >= I)
                tT = np.argmax(hitT) + 1 if hitT.any() else 999
                tI = np.argmax(hitI) + 1 if hitI.any() else 999
                mism["yliq"] += float(tT <= H) != z["yliq"][r, hi]
                mism["yfp"] += float(tT <= H and tT < tI) != z["yfp"][r, hi]
        say(f"{nm}: {len(pick)} random TEST scenario origins, {nlab} (origin, H) labels; mismatches {mism}")


if __name__ == "__main__":
    parts = sys.argv[1:] or ["A", "B", "C", "D", "E"]
    for p in parts:
        LINES.clear()
        say(f"===== part {p}")
        {"A": part_a, "B": part_b, "C": part_c, "D": part_d, "E": part_e}[p]()
        with open(os.path.join(OUTD, f"second_pass_{p}.txt"), "w") as fh:
            fh.write("\n".join(LINES) + "\n")
