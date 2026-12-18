"""RT-6 · STR-X7 (C-23 / C-16): does the FIX protected rule raise the 10-bar flip-back (whipsaw) rate against the
v2 (ENG) rule, and by how much does it advance flips? STR-X12b (TradingView's `ta.pivothigh` tie rule) needs
TradingView and is NOT RUN here (VP §3.6).

Swing machine (atlas 04 / KB06 §D, ported from the E7 `swing_structure` shape): fractal pivots p = 5, leftmost wins,
confirmed at q + 5; the latest confirmed swing high W_H and low W_L; a close beyond W_H (W_L) is a BOS when the bias
agrees or is 0 and consumes that swing. On a bullish BOS the protected low is
  FIX: P_L = min L over [bar(R^H), t_break] (bar(R^H) = the broken swing high's pivot bar);
  ENG: P_L = min L over [t_prevbreak, t_break] (includes the previous break bar's low; the first break uses FIX).
A close through the protected level is a CHoCH: the bias flips and the new protected level is the failed leg's
extreme (min L / max H since the last break), the same in both rules. Mirror for the bear side.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import numpy as np

import rtcore as R

NaN = float("nan")


def swing_machine(h: np.ndarray, l: np.ndarray, c: np.ndarray, rule: str, p: int = 5) -> Dict[str, np.ndarray]:
    if rule not in ("FIX", "ENG"):
        raise ValueError("rule must be FIX or ENG")
    n = len(c)
    ph, pl = R.pivots(h, l, p)
    bias = 0
    swH = swL = NaN
    swHb = swLb = -1
    protH = protL = NaN
    last_break = -1
    sb = np.zeros(n, dtype=np.int64)
    flip = np.zeros(n, dtype=np.int64)       # +1 / -1 on a CHoCH bar
    bos = np.zeros(n, dtype=np.int64)
    pL = np.full(n, NaN)
    pH = np.full(n, NaN)
    for t in range(n):
        q = t - p
        if q >= 0:
            if ph[q]:
                swH, swHb = h[q], q
            if pl[q]:
                swL, swLb = l[q], q
        upB = swH == swH and c[t] > swH
        dnB = swL == swL and c[t] < swL
        if bias >= 0 and upB:
            lo0 = swHb if (rule == "FIX" or last_break < 0) else last_break
            protL = float(np.min(l[lo0:t + 1]))
            bos[t] = 1
            bias, last_break, swH = 1, t, NaN
        elif bias == -1 and protH == protH and c[t] > protH:
            protL = float(np.min(l[max(last_break, 0):t + 1]))
            flip[t] = 1
            bias, last_break = 1, t
        elif bias <= 0 and dnB:
            hi0 = swLb if (rule == "FIX" or last_break < 0) else last_break
            protH = float(np.max(h[hi0:t + 1]))
            bos[t] = -1
            bias, last_break, swL = -1, t, NaN
        elif bias == 1 and protL == protL and c[t] < protL:
            protH = float(np.max(h[max(last_break, 0):t + 1]))
            flip[t] = -1
            bias, last_break = -1, t
        sb[t] = bias
        pL[t], pH[t] = protL, protH
    return {"bias": sb, "flip": flip, "bos": bos, "protL": pL, "protH": pH}


def whipsaw_flags(flip: np.ndarray, k: int = 10) -> Tuple[np.ndarray, np.ndarray]:
    """(flip bars, 1 if the next flip is the opposite one within k bars)."""
    fb = np.flatnonzero(flip != 0)
    ws = np.zeros(len(fb))
    for i in range(len(fb) - 1):
        if fb[i + 1] - fb[i] <= k and flip[fb[i + 1]] == -flip[fb[i]]:
            ws[i] = 1
    return fb, ws


def advances(eng: Dict[str, np.ndarray], fix: Dict[str, np.ndarray]) -> Tuple[List[int], int]:
    """For each ENG flip into side s at t_E: if FIX's bias is s at t_E, the advance is t_E minus the first bar of
    FIX's run in s that contains t_E (>= 0); otherwise it is unmatched."""
    bF = fix["bias"]
    out, unmatched = [], 0
    for t in np.flatnonzero(eng["flip"] != 0):
        s = eng["flip"][t]
        if bF[t] != s:
            unmatched += 1
            continue
        j = t
        while j > 0 and bF[j - 1] == s:
            j -= 1
        out.append(int(t - j))
    return out, unmatched


def rt6(series: List[R.Series], k: int = 10) -> dict:
    out = {"id": "RT-6", "title": "STR-X7 structure fixes whipsaw (FIX vs ENG protected rule); STR-X12b NOT RUN",
           "rows": [], "notes": [__doc__.split("Swing machine")[1].strip().replace("\n", " "),
                                 "STR-X12b: NOT RUN (needs TradingView; VP §3.6)."]}
    for s in series:
        res = {r: swing_machine(s.h, s.l, s.c, r) for r in ("ENG", "FIX")}
        wk = R.week_id(s.time)
        per = {}
        for r, m in res.items():
            fb, ws = whipsaw_flags(m["flip"], k)
            per[r] = {"flips": int(len(fb)), "flips_per_1000": 1000 * len(fb) / s.n if s.n else NaN,
                      "whipsaw_rate": float(ws.mean()) if len(fb) else NaN, "_fb": fb, "_ws": ws}
        adv, unm = advances(res["ENG"], res["FIX"])
        fbF, wsF = per["FIX"]["_fb"], per["FIX"]["_ws"]
        fbE, wsE = per["ENG"]["_fb"], per["ENG"]["_ws"]
        weeks = np.union1d(wk[fbF], wk[fbE]) if (len(fbF) + len(fbE)) else np.array([])
        row = {"series": s.label, "tf": R.tf_label(s.tf), "bars": s.n,
               "ENG": {k2: v for k2, v in per["ENG"].items() if not k2.startswith("_")},
               "FIX": {k2: v for k2, v in per["FIX"].items() if not k2.startswith("_")},
               "advance": {"matched": len(adv), "unmatched_eng_flips": unm,
                           "median": float(np.median(adv)) if adv else NaN,
                           "mean": float(np.mean(adv)) if adv else NaN,
                           "share_earlier": float(np.mean(np.asarray(adv) > 0)) if adv else NaN}}
        if len(fbF) >= 20 and len(fbE) >= 20 and len(weeks) >= 5:
            wF, wE = wk[fbF], wk[fbE]
            groups = np.r_[wF, wE]
            isF = np.r_[np.ones(len(wF)), np.zeros(len(wE))]
            wsall = np.r_[wsF, wsE]

            def stat(idx):
                f = isF[idx] == 1
                if f.sum() == 0 or (~f).sum() == 0:
                    return NaN
                return float(wsall[idx][f].mean() - wsall[idx][~f].mean())

            se, lo, hi = R.group_bootstrap(groups, stat, n_boot=1000)
            d = float(wsF.mean() - wsE.mean())
            row["whipsaw_increase"] = {"diff": d, "se": se, "ci": [lo, hi]}
            row["pass"] = bool(row["advance"]["median"] > 0 and hi <= 0.02)
            row["status"] = "ok"
        else:
            row["status"] = "NOT COMPUTABLE (fewer than 20 flips per rule or 5 weeks)"
        out["rows"].append(row)
    ok = [r for r in out["rows"] if r.get("status") == "ok"]
    out["decision"] = {"rule": "atlas 04 STR-X7: earlier-flip median > 0 and whipsaw increase <= 2 pp (upper 95% "
                               "week-block CI). Consequence (VP §3.6): documentation only.",
                       "passing": f"{sum(r['pass'] for r in ok)} of {len(ok)} computable series",
                       "STR-X12b": "NOT RUN (TradingView)"}
    out["status"] = "RUN" if series else "NOT RUN"
    out["reason"] = "" if series else "no series given"
    return out
