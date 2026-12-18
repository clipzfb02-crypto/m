"""Agent-08 check FE1: do contract rolls on an unadjusted continuous chart escape the engine's GAP flag?

Question. On an unadjusted continuous futures chart (the TradingView default for ES1!, NQ1! ...; KB23 §5 B) every
contract switch prints a price jump that nobody traded. The engine has no roll detector: "a roll counts only as a GAP"
(MATH F-06; ARCH §12.2 N3; REGISTRY RI-2), and GAP_t = |O_t - C_{t-1}| > 4 * A_{t-1} with A = Wilder ATR14 of the
chart. HOLE excludes the scheduled weekend, so a switch at the Sunday reopen is not a HOLE. This check measures, for
every confirmed switch in the data lab's roll table (DATA_CATALOG §5.5), on every chart timeframe the files allow:

  J/A      the raw open jump at the switch bar in units of the chart's ATR14 at the previous bar (what the engine sees);
  D/A      the reference roll size (new - old contract) in the same units (the artefact part of J);
  (J-D)/A  the genuine move (what a back-adjusted chart would show);
  GAP      whether |J| > 4 A, i.e. whether the engine's only roll defence fires;
  mode     "open" when the switch is the bar's open (an open gap), "intra" when it falls inside the chart bar (on 4h/1D
           the switches at 20:00 ET sit inside the 18:00-22:00 ET bin or the trading day): an intrabar jump is in the
           bar's range, and an open-gap rule cannot see it at all;
  O7 effect the R booked by an O7 record open across the switch at the median E12 geometry (stop b = 1.9 ATR,
           target a = 2.0 ATR; E12 T2). Open gap: a short is gapped through its stop when J/A > b (loss = -(J/A)/b R,
           filled at the open), a long through its target when J/A >= a (gain = (J/A)/b R, filled at the open).
           Intrabar: the stop or target is touched when D/A > b (or >= a) and filled at its level (-1 R or +a/b R),
           ignoring whatever else the bar did (a lower bound on how often the artefact decides the record).

Index-futures rolls are in contango (D > 0), so the artefact always pushes price up: longs gain and shorts lose.

Data: apexdata (DATA_CATALOG §1), raw (unadjusted) files with clean=True. Roots with a complete or reference-checked
switch table: ES, NQ, MES, MNQ, MYM (four switches 2025-05 .. 2026-03 in the vendor 1h files), M2K (three; its
September 2025 switch is missing from the table), YM and RTY (2026-03-15 only, files built from 1m). 1m/5m/15m files
start 2026-01-20, so only the March 2026 switches (and M2K's 2026-03-08) are measurable below 1h.

Context column: the percentile of |J|/A among all weekend-reopen bars (previous bar > 24 h earlier) of the same file
and timeframe, i.e. how unusual the switch bar looks next to ordinary weekend gaps.

Run (from the repository root):
  $SP/apexvenv/bin/python -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe1_roll_gap_blindspot.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe1_roll_gap_blindspot.out.txt
where $SP is the session scratchpad holding the project venv (DATA_CATALOG §2).
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "apex", "validation", "python"))
import apexdata as ad  # noqa: E402

ROOTS = ["ES", "NQ", "MES", "MNQ", "MYM", "M2K", "YM", "RTY"]
TFS = ["1m", "5m", "15m", "1h", "4h", "1D"]
B_STOP, A_TGT = 1.9, 2.0          # E12 T2 median structural stop and nearest target, ATR units
GAP_K = 4.0                       # MATH F-06


def wilder_atr(df: pd.DataFrame, n: int = 14) -> np.ndarray:
    h, l, c = df["high"].to_numpy(float), df["low"].to_numpy(float), df["close"].to_numpy(float)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.where(np.isnan(pc), h - l, np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc))))
    atr = np.full(len(tr), np.nan)
    if len(tr) < n:
        return atr
    atr[n - 1] = tr[:n].mean()                    # Pine ta.atr: RMA seeded with the SMA of the first n values
    for i in range(n, len(tr)):
        atr[i] = (atr[i - 1] * (n - 1) + tr[i]) / n
    return atr


def switch_index(df: pd.DataFrame, when_ms: int, tf: str, session: str, from_1m: bool) -> (int, bool):
    """Index of the bar that contains the switch, and whether the switch is that bar's open (an open gap) or lies
    inside it (an intrabar jump: the artefact is in the bar's range, and an open-gap rule cannot see it)."""
    t = df["time"].to_numpy("int64")
    if tf == "1m" or (tf == "1h" and not from_1m):
        key = when_ms
    else:
        key = int(ad.bin_start(np.array([when_ms], dtype="int64"), tf, session)[0])
    idx = np.searchsorted(t, key)
    if idx < len(t) and t[idx] == key:
        return int(idx), key == when_ms
    return -1, False


def main():
    rows = []
    for root in ROOTS:
        m = ad.meta(root)
        sess = m["session"]
        rolls = [r for r in m["rolls"] if r.get("status") == "confirmed"]
        for tf in TFS:
            fi = m["files"].get(tf)
            if fi is None or fi.get("status") == "excluded":
                continue
            from_1m = fi.get("derived_from") == "1m"
            df = ad.load(root, tf, clean=True)
            a = wilder_atr(df)
            t = df["time"].to_numpy("int64")
            o, c = df["open"].to_numpy(float), df["close"].to_numpy(float)
            # weekend reopen bars of this file: previous bar more than 24 h earlier
            dt_h = np.r_[np.nan, np.diff(t) / 3.6e6]
            wk = np.where((dt_h > 24) & ~np.isnan(np.r_[np.nan, a[:-1]]))[0]
            wk_gap = np.abs(o[wk] - c[wk - 1]) / a[wk - 1]
            for r in rolls:
                when = r.get("time_1m") if from_1m else r.get("time")
                if when is None:
                    continue
                wms = pd.Timestamp(when).value // 10**6
                i, at_open = switch_index(df, wms, tf, sess, from_1m)
                if i <= 0 or np.isnan(a[i - 1]):
                    continue
                A = a[i - 1]
                J = o[i] - c[i - 1]
                D = float(r["size_points"])
                ja, da = J / A, D / A
                pct = float((wk_gap < abs(ja)).mean() * 100) if len(wk_gap) else float("nan")
                if at_open:
                    # open gap: O7 fills a gapped stop or target at the open
                    short_r = -ja / B_STOP if ja > B_STOP else None
                    long_r = ja / B_STOP if ja >= A_TGT else None
                    beyond = ja > B_STOP
                else:
                    # intrabar jump of size D: the stop or target is reached by touch and filled at its level
                    short_r = -1.0 if da > B_STOP else None
                    long_r = A_TGT / B_STOP if da >= A_TGT else None
                    beyond = da > B_STOP
                rows.append(dict(root=root, tf=tf, switch=str(when)[:16], mode="open" if at_open else "intra",
                                 hrs=round(float(dt_h[i]), 1), A_pts=A, J_pts=J, D_pts=D, JA=ja, DA=da,
                                 gen=(J - D) / A, gap=bool(at_open and abs(ja) > GAP_K), beyond=bool(beyond),
                                 wk_pct=pct, n_wk=len(wk_gap), short_r=short_r, long_r=long_r))
    out = pd.DataFrame(rows)
    pd.set_option("display.width", 220)
    pd.set_option("display.max_rows", 400)
    print("FE1 roll steps vs the engine GAP flag (|O - C[1]| > 4 ATR14[1]); unadjusted raw files, clean=True")
    print(f"O7 effect at median geometry b = {B_STOP} ATR stop, a = {A_TGT} ATR target (E12 T2)\n")
    fmt = out.copy()
    for col in ["A_pts", "J_pts", "D_pts"]:
        fmt[col] = fmt[col].map(lambda x: f"{x:.2f}")
    for col in ["JA", "DA", "gen"]:
        fmt[col] = fmt[col].map(lambda x: f"{x:+.2f}")
    fmt["wk_pct"] = fmt["wk_pct"].map(lambda x: f"{x:.0f}")
    fmt["short_r"] = fmt["short_r"].map(lambda x: "-" if x is None or pd.isna(x) else f"{x:.2f}R")
    fmt["long_r"] = fmt["long_r"].map(lambda x: "-" if x is None or pd.isna(x) else f"+{x:.2f}R")
    print(fmt.to_string(index=False))

    print("\nSummary by timeframe (all root-switch cells):")
    for tf in TFS:
        s = out[out.tf == tf]
        if s.empty:
            continue
        n = len(s)
        print(f"  {tf:>3}: n = {n:2d}; median J/A {s.JA.median():+.2f} (range {s.JA.min():+.2f} .. {s.JA.max():+.2f}); "
              f"median D/A {s.DA.median():+.2f}; intrabar switches {int((s['mode'] == 'intra').sum())}/{n}; "
              f"GAP fires {int(s.gap.sum())}/{n}; artefact beyond b ({B_STOP}): {int(s.beyond.sum())}/{n}; "
              f"undetected AND beyond b: {int(((~s.gap) & s.beyond).sum())}/{n}; "
              f"median weekend-gap percentile {s.wk_pct.median():.0f}")
    print("\nE-mini parents only (ES, NQ, YM, RTY):")
    for tf in TFS:
        s = out[(out.tf == tf) & out.root.isin(["ES", "NQ", "YM", "RTY"])]
        if s.empty:
            continue
        print(f"  {tf:>3}: n = {len(s)}; GAP fires {int(s.gap.sum())}/{len(s)}; undetected AND beyond b "
              f"{int(((~s.gap) & s.beyond).sum())}/{len(s)}; J/A median {s.JA.median():+.2f}")


if __name__ == "__main__":
    main()
