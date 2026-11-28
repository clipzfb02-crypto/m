"""E16_setups setup detectors (pre-registration A.3) and rule baselines (A.5).

Each detector returns a list of raw triggers (t, dir, I, T, kind) with kind 1 = structural target, 2 = "T_up/T_dn with 2R
fallback" (resolved in finalize()). Everything at t uses F[...] values at indices <= t only."""
import numpy as np
import pandas as pd

SETUPS = ["TC_PULLBACK", "TC_BREAKOUT", "TC_RETEST", "TC_MOMENTUM",
          "RV_SWEEP", "RV_FAILBO", "RV_EXHAUST", "RV_CHOCH", "RV_DIVERG",
          "RG_REJECT", "RG_VWAP", "RG_VAROT", "RG_FAILEXT",
          "EX_COMPRESS", "EX_VOLEXP", "EX_ORB", "EX_STRUCT",
          "LQ_APPROACH", "LQ_POST_CONT", "LQ_POST_REV"]
BASELINES = ["B_TREND", "B_MOM", "B_MR", "B_PDHL"]
ALL = SETUPS + BASELINES
FAMILY = {s: s.split("_")[0] for s in ALL}
WARM = 100
COOLDOWN = 6


def sh(x, k):
    """x shifted by k bars (x[t-k] at t); NaN/False padded."""
    if x.dtype == bool:
        return np.r_[np.zeros(k, bool), x[:-k]]
    return np.r_[np.full(k, np.nan), x[:-k]]


def roll_min(x, k):
    """min(x[t-k+1..t])"""
    out = x.copy()
    for j in range(1, k):
        out = np.fmin(out, sh(x, j))
    return out


def roll_max(x, k):
    out = x.copy()
    for j in range(1, k):
        out = np.fmax(out, sh(x, j))
    return out


def detect(F, meta):
    o, h, l, c, A = F["o"], F["h"], F["l"], F["c"], F["atr"]
    n = len(c)
    ok = (F["segpos"] >= WARM) & np.isfinite(A) & (A > 0)
    b = 0.10 * A
    tick = float(meta["tick"])
    rng = np.where(h > l, h - l, np.nan)
    pos = (c - l) / rng          # close location in bar (NaN for zero range)
    A1 = sh(A, 1)
    out = {s: [] for s in ALL}

    def add(name, mask, d, I, T, kind):
        idx = np.flatnonzero(mask & ok)
        for t in idx:
            out[name].append((int(t), d, float(I[t]), float(T[t]) if np.ndim(T) else float(T), kind))

    nanv = np.full(n, np.nan)
    e20, e50 = F["e20"], F["e50"]
    st = F["struct"]
    for d in (1, -1):
        up = d == 1
        # ---------------- TC_PULLBACK
        if up:
            touch = l <= e20
            lpb = roll_min(l, 6)
            ctx = F["tup"] & (st == 1)
            hold = lpb > e50
            trig = (c > sh(h, 1)) & (c > e20)
            I = lpb - b
        else:
            touch = h >= e20
            lpb = roll_max(h, 6)
            ctx = F["tdn"] & (st == -1)
            hold = lpb < e50
            trig = (c < sh(l, 1)) & (c < e20)
            I = lpb + b
        t5 = np.zeros(n, bool)
        for j in range(1, 6):
            t5 |= sh(touch, j)
        add("TC_PULLBACK", ctx & t5 & hold & trig, d, I, nanv, 2)
        # ---------------- TC_BREAKOUT
        if up:
            m = (e20 > e50) & (sh(c, 1) <= sh(F["dh20"], 1)) & (c > F["dh20"])
            I = l - b
        else:
            m = (e20 < e50) & (sh(c, 1) >= sh(F["dl20"], 1)) & (c < F["dl20"])
            I = h + b
        add("TC_BREAKOUT", m, d, I, nanv, 2)
        # ---------------- TC_MOMENTUM
        z = F["z20"]
        if up:
            m = (e20 > e50) & (z >= 1.5) & (sh(z, 1) < 1.5)
            I = roll_min(l, 5) - b
        else:
            m = (e20 < e50) & (z <= -1.5) & (sh(z, 1) > -1.5)
            I = roll_max(h, 5) + b
        add("TC_MOMENTUM", m, d, I, nanv, 2)
        # ---------------- RV_SWEEP (sweep of an opposite-side pool, reclaimed within the bar or the next bar)
        if up:
            P = F["swSSL"]; P1 = sh(P, 1)
            ma = np.isfinite(P) & (c > P) & ((P - l) / A <= 1.5)
            Ia = l - b
            mb = np.isfinite(P1) & (sh(c, 1) <= P1) & (c > P1) & ((P1 - np.fmin(l, sh(l, 1))) / A <= 1.5)
            Ib = np.fmin(l, sh(l, 1)) - b
        else:
            P = F["swBSL"]; P1 = sh(P, 1)
            ma = np.isfinite(P) & (c < P) & ((h - P) / A <= 1.5)
            Ia = h + b
            mb = np.isfinite(P1) & (sh(c, 1) >= P1) & (c < P1) & ((np.fmax(h, sh(h, 1)) - P1) / A <= 1.5)
            Ib = np.fmax(h, sh(h, 1)) + b
        I = np.where(ma, Ia, Ib)
        add("RV_SWEEP", ma | mb, d, I, nanv, 2)
        # ---------------- RV_EXHAUST
        vs1 = sh(F["vsma20"], 1)
        clim = np.zeros(n, bool)
        for j in range(1, 4):
            clim |= (sh(F["tr"], j) >= 2 * sh(A, j + 1)) & (sh(F["v"], j) >= 2 * sh(F["vsma20"], j + 1))
        if up:
            stretch = (sh(e20, 1) - sh(c, 1)) / A1 >= 2.5
            m = stretch & clim & (c > sh(h, 1))
            I = roll_min(l, 4) - b
        else:
            stretch = (sh(c, 1) - sh(e20, 1)) / A1 >= 2.5
            m = stretch & clim & (c < sh(l, 1))
            I = roll_max(h, 4) + b
        add("RV_EXHAUST", m, d, I, e20, 1)
        # ---------------- RV_CHOCH and EX_STRUCT
        brk, bt = F["brk"], F["brktype"]
        lastPiv = F["lastSLbar"] if up else F["lastSHbar"]
        m = (brk == d) & (bt == 2) & (sh(st.astype(float), 1) == -d)
        idx = np.flatnonzero(m & ok)
        for t in idx:
            p0 = lastPiv[t]
            if p0 < 0 or t - p0 > 100:
                p0 = max(t - 10, 0)
            I_ = (l[p0:t + 1].min() - b[t]) if up else (h[p0:t + 1].max() + b[t])
            out["RV_CHOCH"].append((int(t), d, float(I_), np.nan, 2))
        body = np.abs(c - o)
        disp = (body >= 1.2 * A1) & (body / np.where(rng > 0, rng, np.nan) >= 0.6) & ((c > o) if up else (c < o))
        add("EX_STRUCT", (brk == d) & disp, d, (l - b) if up else (h + b), nanv, 2)
        # ---------------- RG_REJECT
        mid50 = (F["dh50"] + F["dl50"]) / 2
        rngreg = F["trreg"] == 0
        if up:
            m = rngreg & (l <= F["dl50"] + 0.25 * A) & (c > F["dl50"]) & (pos >= 0.5)
            I = l - b
        else:
            m = rngreg & (h >= F["dh50"] - 0.25 * A) & (c < F["dh50"]) & (pos <= 0.5)
            I = h + b
        add("RG_REJECT", m, d, I, mid50, 1)
        # ---------------- RG_VWAP
        vw, vsd = F["vwap"], F["vsd"]
        same = F["dayid"] == sh(F["dayid"].astype(float), 1)
        if up:
            lo1 = sh(vw - 2 * vsd, 1)
            m = same & np.isfinite(lo1) & (sh(c, 1) < lo1) & (c >= vw - 2 * vsd) & (vsd > 0)
            I = roll_min(l, 6) - b
        else:
            hi1 = sh(vw + 2 * vsd, 1)
            m = same & np.isfinite(hi1) & (sh(c, 1) > hi1) & (c <= vw + 2 * vsd) & (vsd > 0)
            I = roll_max(h, 6) + b
        add("RG_VWAP", m, d, I, vw, 1)
        # ---------------- EX_COMPRESS
        sq = sh(F["bbw_pct"], 1) <= 20
        box_mid = (F["dh20"] + F["dl20"]) / 2
        hgt = F["dh20"] - F["dl20"]
        if up:
            m = sq & (c > F["dh20"]) & (sh(c, 1) <= sh(F["dh20"], 1))
            T = F["dh20"] + hgt
        else:
            m = sq & (c < F["dl20"]) & (sh(c, 1) >= sh(F["dl20"], 1))
            T = F["dl20"] - hgt
        add("EX_COMPRESS", m, d, box_mid, T, 1)
        # ---------------- EX_VOLEXP
        wide = F["tr"] >= 2 * A1
        m = wide & ((c > o) & (pos >= 0.75) if up else (c < o) & (pos <= 0.25))
        add("EX_VOLEXP", m, d, (h + l) / 2, nanv, 2)
        # ---------------- LQ_APPROACH
        dn_ = F["dupn"] if up else F["ddnn"]
        band = (dn_ >= 0.5) & (dn_ <= 1.5)
        mv = (c - sh(c, 3)) * d >= 0.5 * A
        m = band & ~sh(band, 1) & mv
        T = c + d * dn_ * A
        I = (roll_min(l, 4) - b) if up else (roll_max(h, 4) + b)
        add("LQ_APPROACH", m, d, I, T, 1)
        # ---------------- LQ_POST (pool on side d reached: BSL for d=+1)
        P = F["hitB"] if up else F["hitS"]
        m = np.isfinite(P)
        add("LQ_POST_CONT", m, d, P - d * A, P + d * A, 1)
        add("LQ_POST_REV", m, -d, P + d * A, P - d * A, 1)
        # ---------------- baselines
        cross = (e20 > e50) & (sh(e20, 1) <= sh(e50, 1)) if up else (e20 < e50) & (sh(e20, 1) >= sh(e50, 1))
        add("B_TREND", cross, d, c - d * 1.5 * A, c + d * 3.0 * A, 1)
        mm = F["mom48"]
        on = (mm == d) & (sh(mm, 1) != d) & np.isfinite(sh(mm, 1))
        add("B_MOM", on, d, c - d * 1.5 * A, c + d * 3.0 * A, 1)
        if up:
            m = (sh(c, 1) < sh(F["bbl"], 1)) & (c >= F["bbl"])
            I = roll_min(l, 6) - b
        else:
            m = (sh(c, 1) > sh(F["bbu"], 1)) & (c <= F["bbu"])
            I = roll_max(h, 6) + b
        add("B_MR", m, d, I, F["sma20"], 1)

    # ------------------------------------------------ stateful detectors (loops)
    dh20, dl20, dh50, dl50 = F["dh20"], F["dl20"], F["dh50"], F["dl50"]
    trreg = F["trreg"]
    okidx = ok
    for t in range(4, n):
        if not okidx[t]:
            continue
        for d in (1, -1):
            # RV_FAILBO: breakdown (close below DL20) at j in [t-3, t-1], first reclaim at t
            for name, lo_arr, hi_arr, ctxreq in (("RV_FAILBO", dl20, dh20, False), ("RG_FAILEXT", dl50, dh50, True)):
                ref = lo_arr if d == 1 else hi_arr
                jj = -1
                for j in range(t - 1, t - 4, -1):
                    if np.isfinite(ref[j]) and ((c[j] < ref[j]) if d == 1 else (c[j] > ref[j])):
                        jj = j
                        break
                if jj < 0:
                    continue
                if ctxreq and trreg[jj] != 0:
                    continue
                lev = ref[jj]
                if not ((c[t] > lev) if d == 1 else (c[t] < lev)):
                    continue
                okb = True
                for j in range(jj + 1, t):
                    if (c[j] > lev) if d == 1 else (c[j] < lev):
                        okb = False
                        break
                if not okb:
                    continue
                I_ = (l[jj:t + 1].min() - 0.1 * A[t]) if d == 1 else (h[jj:t + 1].max() + 0.1 * A[t])
                if name == "RV_FAILBO":
                    out[name].append((t, d, float(I_), np.nan, 2))
                else:
                    out[name].append((t, d, float(I_), float((dh50[jj] + dl50[jj]) / 2), 1))
    # TC_RETEST: one trigger per break
    brk, lvl = F["brk"], F["brklvl"]
    for j in np.flatnonzero(brk != 0):
        d = int(brk[j]); Lv = lvl[j]
        for t in range(j + 1, min(j + 13, n)):
            if F["seg"][t] != F["seg"][j] or st[t] != d:
                break
            if not np.isfinite(A[t]):
                break
            if (c[t] < Lv - 0.25 * A[t]) if d == 1 else (c[t] > Lv + 0.25 * A[t]):
                break
            if d == 1:
                hit = (l[t] <= Lv + 0.15 * A[t]) and (c[t] > Lv) and (c[t] > o[t])
            else:
                hit = (h[t] >= Lv - 0.15 * A[t]) and (c[t] < Lv) and (c[t] < o[t])
            if hit:
                if ok[t]:
                    I_ = (min(l[t], Lv) - 0.1 * A[t]) if d == 1 else (max(h[t], Lv) + 0.1 * A[t])
                    out["TC_RETEST"].append((int(t), d, float(I_), np.nan, 2))
                break
    # RV_DIVERG
    rsi = F["rsi"]
    for d in (1, -1):
        conf = np.flatnonzero(np.isfinite(F["plv3"] if d == 1 else F["phv3"]))
        pb = F["plb3"] if d == 1 else F["phb3"]
        prev_i = -1
        prev_seg = -1
        for t0 in conf:
            i = int(pb[t0])
            if prev_i >= 0 and prev_seg == F["seg"][t0] and i - prev_i <= 60 and np.isfinite(rsi[i]) and np.isfinite(rsi[prev_i]):
                if d == 1:
                    div = (l[i] < l[prev_i]) and (rsi[i] > rsi[prev_i] + 2)
                else:
                    div = (h[i] > h[prev_i]) and (rsi[i] < rsi[prev_i] - 2)
                if div:
                    for t in range(t0, min(i + 11, n)):
                        if F["seg"][t] != F["seg"][t0]:
                            break
                        if (c[t] > h[i]) if d == 1 else (c[t] < l[i]):
                            if ok[t]:
                                I_ = (l[i] - 0.1 * A[t]) if d == 1 else (h[i] + 0.1 * A[t])
                                out["RV_DIVERG"].append((int(t), d, float(I_), np.nan, 2))
                            break
            prev_i = i
            prev_seg = F["seg"][t0]
    # RG_VAROT: re-entry into the prior-day value area after closes outside it, first per day per direction
    vah, val, day = F["vah"], F["val"], F["dayid"]
    below = False; above = False; firedL = False; firedS = False
    for t in range(1, n):
        if day[t] != day[t - 1] or F["seg"][t] != F["seg"][t - 1]:
            below = above = firedL = firedS = False
        if not (np.isfinite(vah[t]) and np.isfinite(val[t])):
            continue
        same = day[t] == day[t - 1]
        ins = (val[t] <= c[t] <= vah[t]) and same and (val[t] <= c[t - 1] <= vah[t])
        if ok[t] and ins:
            if below and not firedL:
                out["RG_VAROT"].append((t, 1, float(np.min(l[max(t - 5, 0):t + 1]) - 0.1 * A[t]), float(vah[t]), 1))
                firedL = True
            if above and not firedS:
                out["RG_VAROT"].append((t, -1, float(np.max(h[max(t - 5, 0):t + 1]) + 0.1 * A[t]), float(val[t]), 1))
                firedS = True
        # update "a close of the day outside VA happened before t" with c[t-1] (so it is strictly before t-1 at the next bar)
        if same and t - 1 >= 0:
            if c[t - 1] < val[t]:
                below = True
            if c[t - 1] > vah[t]:
                above = True
    # EX_ORB
    orh, orl, mins = F["orh"], F["orl"], F["mins"]
    if np.isfinite(orh).any():
        doneL = doneS = False
        for t in range(1, n):
            if day[t] != day[t - 1]:
                doneL = doneS = False
            if not np.isfinite(orh[t]) or not (600 <= mins[t] < 720):
                continue
            mid = (orh[t] + orl[t]) / 2; hgt = orh[t] - orl[t]
            if c[t] > orh[t] and not doneL:
                if ok[t]:
                    out["EX_ORB"].append((t, 1, float(mid), float(orh[t] + hgt), 1))
                doneL = True
            if c[t] < orl[t] and not doneS:
                if ok[t]:
                    out["EX_ORB"].append((t, -1, float(mid), float(orl[t] - hgt), 1))
                doneS = True
    # B_PDHL
    dh = pd.Series(h).groupby(day).max(); dl = pd.Series(l).groupby(day).min()
    pdh = pd.Series(day - 1).map(dh).values.astype(float); pdl = pd.Series(day - 1).map(dl).values.astype(float)
    segprev = pd.Series(F["seg"]).groupby(day).first()
    sameseg = pd.Series(day - 1).map(segprev).values == F["seg"]
    if meta["sym"] == "BTC":
        first = np.r_[True, day[1:] != day[:-1]]
    else:
        first = np.zeros(n, bool)
        prevd = -1
        for t in range(n):
            if mins[t] >= 570 and mins[t] < 960 and day[t] != prevd:
                first[t] = True; prevd = day[t]
    for t in np.flatnonzero(first & ok & sameseg & np.isfinite(pdh) & np.isfinite(pdl)):
        if not (pdl[t] < c[t] < pdh[t]):
            continue
        du, dd = pdh[t] - c[t], c[t] - pdl[t]
        if du <= dd:
            out["B_PDHL"].append((int(t), 1, float(c[t] - du), float(pdh[t]), 1))
        else:
            out["B_PDHL"].append((int(t), -1, float(c[t] + dd), float(pdl[t]), 1))
    return out


def finalize(raw, F, meta):
    """Cooldown (on raw triggers), risk bounds, targets. Returns a DataFrame of events and skip counts."""
    c, A = F["c"], F["atr"]
    rows = []
    skips = {}
    for si, name in enumerate(ALL):
        trig = sorted(raw[name], key=lambda r: (r[0], -r[1]))
        last = {1: -10 ** 9, -1: -10 ** 9}
        sk = dict(raw=len(trig), cooldown=0, risk_too_wide=0, no_target=0, bad_side=0, kept=0)
        seen = set()
        for (t, d, I, T, kind) in trig:
            if (t, d) in seen:
                continue
            seen.add((t, d))
            if t - last[d] <= COOLDOWN:
                sk["cooldown"] += 1
                continue
            last[d] = t
            Ct, At = c[t], A[t]
            if not np.isfinite(I) or d * (Ct - I) <= 0:
                sk["bad_side"] += 1
                continue
            S = d * (Ct - I)
            if S > 4 * At:
                sk["risk_too_wide"] += 1
                continue
            if S < 0.25 * At:
                I = Ct - d * 0.25 * At
                S = 0.25 * At
            fb = 0
            if kind == 2:
                T = F["Tup"][t] if d == 1 else F["Tdn"][t]
                if not np.isfinite(T):
                    T = Ct + d * 2 * S
                    fb = 1
            if not np.isfinite(T) or d * (T - Ct) < 0.25 * At:
                sk["no_target"] += 1
                continue
            rows.append((si, t, d, I, T, Ct + d * 2 * S, fb, Ct, At, S, d * (T - Ct)))
            sk["kept"] += 1
        skips[name] = sk
    ev = pd.DataFrame(rows, columns=["setup", "t", "dir", "I", "T", "T2R", "fb", "C", "A", "S", "D"])
    return ev, skips
