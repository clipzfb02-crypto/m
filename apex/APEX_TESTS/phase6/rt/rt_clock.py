"""RT-7 · E15 D3.3 (C-02, W10): HEUR2 + session clock on fresh windows only.

E15 D3 item 3 registers the follow-up: "HEUR2 + session, with hz dropped (collinear with log_d), frozen coefficients
per asset class, and fresh data as Test". Here:
  * samples: the rt pool samples (every 5th bar, 0 <= d <= 6) with O1 outcomes at H = 20 and H = 60 (E15's two
    horizons);
  * HEUR2 = logistic on a 5-knot restricted cubic spline of ln d + lvr + side (E3 BASE);
  * the clock term = MATH F-45's four session buckets (Asia, London, NY, other) as dummies (other = reference);
  * both models are fitted once ("frozen") per asset class on the bars BEFORE each series' fresh window, pooled over
    that class's series, and scored only on fresh-window samples (D11 or a window the caller marks FRESH);
  * the statistic is the fresh log-loss gain of HEUR2 + session over HEUR2, in %, with a 95% day-block CI.
Pass (rt reading of "clock term enters the level"): the CI lies above 0 for the asset class at both H. Without
fresh samples the row is NOT RUN (VP §3.6 RT-7 "run only on fresh windows").
"""
from __future__ import annotations

from typing import Dict, List, Sequence

import numpy as np
import pandas as pd

import rtcore as R
import rt_liq as L

NaN = float("nan")


def design(df: pd.DataFrame, knots: np.ndarray, clock: bool) -> np.ndarray:
    X = [L.base_design(df["d"].to_numpy(), knots), df[["lvr", "side"]].to_numpy(dtype=float)]
    if clock:
        sb = df["sess"].to_numpy()
        X.append(np.column_stack([(sb == k).astype(float) for k in range(3)]))
    return np.hstack(X)


def rt7(series: List[R.Series], Hs: Sequence[int] = (20, 60), step: int = 5) -> dict:
    out = {"id": "RT-7", "title": "E15 D3.3 HEUR2 + session clock on fresh windows (C-02, W10)", "rows": [],
           "notes": [__doc__.split("Here:")[1].split("Pass (")[0].strip().replace("\n", " ")]}
    by_class: Dict[str, List[pd.DataFrame]] = {}
    for s in series:
        if not s.fresh_mask().any():
            continue
        df, _ = L.collect_samples(s, Hs, step=step)
        if not len(df):
            continue
        df["sess"] = R.session_bucket(df["time"].to_numpy())
        df["fresh"] = df["time"].to_numpy() >= s.fresh_from
        # a fit sample's outcome window must end before the fresh window starts (no peeking)
        df["series"] = s.label
        by_class.setdefault(R.ASSET_CLASS.get(s.root, "OTHER"), []).append((s, df))
    if not by_class:
        out.update(status="NOT RUN", reason="no series with a fresh window (D11 or --fresh); VP §3.6: run only on "
                                            "fresh windows", decision={"verdict": "NOT RUN"})
        return out
    verdict = {}
    for cls, items in sorted(by_class.items()):
        for H in Hs:
            y = f"hit{H}"
            fits, tests = [], []
            for s, df in items:
                v = df[np.isfinite(df[y])]
                first_fresh = int(np.argmax(s.fresh_mask()))
                ends_before = v["t"].to_numpy() + H < first_fresh
                fits.append(v[(~v["fresh"]) & ends_before])
                tests.append(v[v["fresh"]])
            fit_df = pd.concat(fits, ignore_index=True)
            te = pd.concat(tests, ignore_index=True)
            row = {"class": cls, "H": H, "series": [s.label for s, _ in items], "n_fit": int(len(fit_df)),
                   "n_fresh": int(len(te))}
            if len(fit_df) < 500 or len(te) < 200:
                row["status"] = "NOT COMPUTABLE (fewer than 500 fit or 200 fresh samples)"
                verdict[f"{cls}/H{H}"] = row["status"]
                out["rows"].append(row)
                continue
            knots = R.rcs_knots(np.log(np.maximum(fit_df["d"].to_numpy(), 0.05)), 5)
            f0 = R.fit_logit(design(fit_df, knots, False), fit_df[y].to_numpy())
            f1 = R.fit_logit(design(fit_df, knots, True), fit_df[y].to_numpy())
            l0 = R.ll_terms(R.predict_logit(f0, design(te, knots, False)), te[y].to_numpy())
            l1 = R.ll_terms(R.predict_logit(f1, design(te, knots, True)), te[y].to_numpy())
            dl = l0 - l1
            se, lo, hi = R.group_bootstrap(te["day"].to_numpy(),
                                           lambda idx: 100 * float(dl[idx].sum() / l0[idx].sum()), n_boot=1000)
            row.update(gain_pct=100 * float(dl.sum() / l0.sum()), se=se, ci=[lo, hi], days=int(te["day"].nunique()),
                       clock_coefs=[float(b) for b in f1.beta[-3:]], status="ok")
            verdict[f"{cls}/H{H}"] = "gain (CI above 0)" if lo > 0 else "no demonstrated gain"
            out["rows"].append(row)
    out["decision"] = {"rule": "VP §3.6: the clock term enters the level (never ranking) only if HEUR2 + session beats "
                               "HEUR2 on fresh windows; rt reading: the fresh day-block CI of the gain lies above 0 "
                               "at both H for the asset class.", "by_class_H": verdict}
    out["status"], out["reason"] = "RUN", ""
    return out
