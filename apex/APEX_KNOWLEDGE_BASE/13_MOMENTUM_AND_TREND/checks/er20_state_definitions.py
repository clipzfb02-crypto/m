"""KB13 check M1: how far apart are the two written ER20 trend-state definitions?

Definition P (engine, MATH F-21 / E4 sec 6.5; transition function imported from the SUT-R reference
sutr_structure.trend_next): erPct = percentrank(ER20, 500); TREND enter > 70, exit < 60; RANGE enter < 30, exit > 40;
else TRANSITION; dwell 5.
Definition A (atlas 09 recommendation #7, R6-T7; quoted by ledger row 93): absolute noise-floor thresholds.
TREND(sign s) enter ER >= 0.46, stay while ER >= 0.36 and the sign is unchanged; RANGE enter ER < 0.15, stay while
ER < 0.20; else MIXED; a change needs 2 consecutive bars of the new condition and >= 5 bars since the last change.

Reported per dataset (bars where both states exist): share TREND / RANGE / middle under each, switches per 1,000
bars, share of bars with ER20 >= 0.46, agreement on the 3-way label, and the share of P-TREND bars whose ER20 is
below 0.46 (the 10%-false-positive noise floor of a driftless random walk, atlas 09 sec "Kaufman efficiency ratio").
Control: a driftless Gaussian random walk (60,000 bars, seed below).

Run (from the repository root):
  /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python \
      apex/APEX_KNOWLEDGE_BASE/13_MOMENTUM_AND_TREND/checks/er20_state_definitions.py \
      > apex/APEX_KNOWLEDGE_BASE/13_MOMENTUM_AND_TREND/checks/er20_state_definitions.out.txt
Data: apex/validation/data (git-ignored), apexdata.load(sym, tf) as stored.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "apex", "validation", "python"))
sys.path.insert(0, os.path.join(ROOT, "apex", "APEX_TESTS", "phase6", "ref"))
import apexdata  # noqa: E402
from sutr_structure import trend_next, TR_TREND, TR_RANGE, TR_TRANSITION  # noqa: E402

SEED = 20261211
N_ER, N_PCT = 20, 500


def er20(c):
    d = np.abs(np.diff(c, prepend=np.nan))
    out = np.full(len(c), np.nan)
    cs = np.nancumsum(np.nan_to_num(d))
    for i in range(N_ER, len(c)):
        den = cs[i] - cs[i - N_ER]
        out[i] = 0.0 if den == 0 else abs(c[i] - c[i - N_ER]) / den
    sgn = np.full(len(c), 0.0)
    sgn[N_ER:] = np.sign(c[N_ER:] - c[:-N_ER])
    return out, sgn


def percentrank(x, n=N_PCT, chunk=20000):
    """Pine ta.percentrank: 100 * #{previous n values <= current} / n; na if any value in the window is na."""
    out = np.full(len(x), np.nan)
    isn = np.isnan(x)
    cs = np.r_[0, np.cumsum(isn)]
    for j0 in range(0, len(x) - n, chunk):
        j1 = min(len(x) - n, j0 + chunk)
        win = np.lib.stride_tricks.sliding_window_view(x[j0:j1 + n - 1], n)
        cur = x[j0 + n:j1 + n]
        with np.errstate(invalid="ignore"):
            k = (win <= cur[:, None]).sum(axis=1)
        idx = np.arange(j0 + n, j1 + n)
        bad = isn[idx] | ((cs[idx] - cs[idx - n]) > 0)
        out[idx] = np.where(bad, np.nan, 100.0 * k / n)
    return out


def state_pct(p):
    st, dw = None, 0
    out = np.full(len(p), -9)
    for i, v in enumerate(p):
        st, dw = trend_next(st, dw, float(v), "raw")
        if st is not None:
            out[i] = st
    return out


def state_abs(er, sgn):
    """atlas 09 #7. Codes: +1 TREND (either sign), -1 RANGE, 0 MIXED; -9 undefined."""
    out = np.full(len(er), -9)
    state, ssign, since, cand, cand_n = None, 0, 10 ** 9, None, 0
    for i in range(len(er)):
        e = er[i]
        if e != e:
            continue

        def fresh():
            if e >= 0.46:
                return ("T", sgn[i])
            if e < 0.15:
                return ("R", 0)
            return ("M", 0)
        if state is None:
            state, ssign = fresh()
            since = 0
            out[i] = {"T": 1, "R": -1, "M": 0}[state]
            continue
        if state == "T" and e >= 0.36 and sgn[i] == ssign:
            new = ("T", ssign)
        elif state == "R" and e < 0.20:
            new = ("R", 0)
        else:
            new = fresh()
        since += 1
        if new != (state, ssign):
            cand_n = cand_n + 1 if cand == new else 1
            cand = new
            if cand_n >= 2 and since >= 5:
                state, ssign = new
                since, cand, cand_n = 0, None, 0
        else:
            cand, cand_n = None, 0
        out[i] = {"T": 1, "R": -1, "M": 0}[state]
    return out


def summarise(name, c):
    er, sgn = er20(c)
    p = percentrank(er)
    sp = state_pct(p)
    sp3 = np.where(sp == TR_TREND, 1, np.where(sp == TR_RANGE, -1, np.where(sp == TR_TRANSITION, 0, -9)))
    sa = state_abs(er, sgn)
    ok = (sp3 != -9) & (sa != -9)
    a, b, e = sp3[ok], sa[ok], er[ok]
    sw = lambda s: 1000.0 * np.mean(s[1:] != s[:-1])  # noqa: E731
    return {"name": name, "n": int(ok.sum()),
            "P_tr": np.mean(a == 1), "P_rg": np.mean(a == -1), "P_mid": np.mean(a == 0), "P_sw": sw(a),
            "A_tr": np.mean(b == 1), "A_rg": np.mean(b == -1), "A_mid": np.mean(b == 0), "A_sw": sw(b),
            "er46": np.mean(e >= 0.46), "agree": np.mean(a == b),
            "Ptr_below46": np.mean(e[a == 1] < 0.46) if np.any(a == 1) else float("nan"),
            "Atr_in_Ptr": np.mean(a[b == 1] == 1) if np.any(b == 1) else float("nan")}


def main():
    rows = []
    for sym, tf, last in [("NQL", "1h", None), ("ES", "1h", None), ("GC", "1h", None), ("BTC", "1h", 60000),
                          ("NQL", "5m", 60000), ("ES", "5m", None)]:
        df = apexdata.load(sym, tf).dropna(subset=["close"]).reset_index(drop=True)
        if last:
            df = df.iloc[-last:].reset_index(drop=True)
        rows.append(summarise("%s %s (last %d bars)" % (sym, tf, len(df)), df["close"].to_numpy(dtype=float)))
    rng = np.random.default_rng(SEED)
    rows.append(summarise("Gaussian random walk (60000 bars)", 10000 + np.cumsum(rng.standard_normal(60000))))
    print("KB13 check M1 - ER20 state: percentile rule P (F-21) vs absolute rule A (atlas 09 #7); seed %d" % SEED)
    print("shares are of bars where both states are defined; sw = label changes per 1,000 bars\n")
    print("%-36s %6s | %5s %5s %5s %6s | %5s %5s %5s %6s | %6s %6s %9s %9s" % (
        "dataset", "n", "P_TR", "P_RG", "P_mid", "P_sw", "A_TR", "A_RG", "A_mid", "A_sw", "ER>=.46", "agree",
        "P_TR<.46", "A_TR->P_TR"))
    for r in rows:
        print("%-36s %6d | %5.3f %5.3f %5.3f %6.1f | %5.3f %5.3f %5.3f %6.1f | %6.3f %6.3f %9.3f %9.3f" % (
            r["name"], r["n"], r["P_tr"], r["P_rg"], r["P_mid"], r["P_sw"], r["A_tr"], r["A_rg"], r["A_mid"],
            r["A_sw"], r["er46"], r["agree"], r["Ptr_below46"], r["Atr_in_Ptr"]))


if __name__ == "__main__":
    main()
