"""Liquidity research tests on the rt pool model: RT-2 (LIQ-E3, DEV-68), RT-3 (LIQ-E12), RT-4 (LIQ-E13),
RT-12 (DOL-P1, DEV-67), RT-13 (DOL-P2, DEV-67 / R-118) and RT-14 (DOL-P4, DEV-67).

Each `rtN(...)` takes a list of `rtcore.Series` and returns a JSON-able dict
{id, title, status, reason, rows, decision, notes}. Sample collection (`collect_samples`) is shared.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

import rtcore as R

NaN = float("nan")
BLIND_ROOTS = {"YM", "RTY", "CL"}                  # RT-13 blind set (DEV-67)
NOT_BLIND_ROOTS = {"ES", "NQ", "NQL", "GC"}        # LD3's series: reported, labelled "not blind"


# =====================================================================================================================
# Sample collection
# =====================================================================================================================
def collect_samples(s: R.Series, Hs: Sequence[int], cfg: Optional[R.PoolConfig] = None, step: int = 5,
                    warm: int = 120, dmax: float = 6.0, fresh_only: bool = False) -> Tuple[pd.DataFrame, R.PoolStats]:
    """Every `step`-th bar t >= warm (A14 and A100 finite), every live pool with 0 <= d <= dmax, d = (P - C_t)/A_t
    (buy side) or (C_t - P)/A_t (sell side). Outcome hit_H (O1, strict): traded through on some bar in t+1..t+H; NaN
    when the window runs past the data. Extra columns: lvr = ln(A14/A100), mom = side*(C_t - C_{t-20})/A_t, stack =
    same-side live pools strictly nearer, nopp / nphantom = untouched opposing FVGs between price and the target /
    beyond it (capped at 2; within dmax ATR), eq / eq_lin, src, week, day, session."""
    cfg = cfg or R.PoolConfig()
    A = R.atr(s, 14)
    A100 = R.atr(s, 100)
    lvr = np.log(A / A100)
    fm = {H: R.fwd_ext(s.h, H, "max") for H in Hs}
    fn = {H: R.fwd_ext(s.l, H, "min") for H in Hs}
    fresh = s.fresh_mask()
    rows: List[tuple] = []

    def on_bar(t: int, live: List[R.Pool], zones: List[R.Zone]) -> None:
        if t < warm or t % step or not live:
            return
        if fresh_only and not fresh[t]:
            return
        at = A[t]
        if not (np.isfinite(at) and at > 0 and np.isfinite(lvr[t])):
            return
        ct = s.c[t]
        mom = (ct - s.c[t - 20]) / at if t >= 20 else NaN
        dist = [((pz.price - ct) if pz.side == 1 else (ct - pz.price)) / at for pz in live]
        for pz, d in zip(live, dist):
            if not (0 <= d <= dmax):
                continue
            stack = sum(1 for q, dq in zip(live, dist) if q.side == pz.side and q is not pz and 0 <= dq < d)
            nopp = nph = 0
            if zones:
                for z in zones:
                    if z.side != pz.side:
                        continue
                    edge = z.bot if z.side == 1 else z.top        # the zone's near edge
                    dz = ((edge - ct) if z.side == 1 else (ct - edge)) / at
                    if dz < 0 or dz > dmax:
                        continue
                    if dz < d:
                        nopp += 1
                    else:
                        nph += 1
            hits = []
            for H in Hs:
                hi, lo = fm[H][t], fn[H][t]
                if not np.isfinite(hi):
                    hits.append(NaN)
                else:
                    hits.append(float(hi > pz.price) if pz.side == 1 else float(lo < pz.price))
            rows.append((t, s.time[t], pz.key, pz.side, d, pz.src, pz.eq, pz.eq_lin, lvr[t], pz.side * mom, stack,
                         min(nopp, 2), min(nph, 2), *hits))

    st = R.walk_pools(s, A, cfg, on_bar)
    cols = ["t", "time", "key", "side", "d", "src", "eq", "eq_lin", "lvr", "mom", "stack", "nopp", "nphantom"] + \
        [f"hit{H}" for H in Hs]
    df = pd.DataFrame(rows, columns=cols)
    if len(df):
        df["week"] = R.week_id(df["time"].to_numpy())
        df["day"] = R.day_id(df["time"].to_numpy())
    return df, st


IS_FRAC = 0.60                                     # atlas 03 register: chronological 60/40 split, purge


def split_is_oos(df: pd.DataFrame, frac: float = IS_FRAC, purge: Optional[int] = None
                 ) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Chronological IS/OOS split of the sample bars (atlas 03 "Phase 6 experiment register": chronological 60/40
    split, purge and embargo). The cut is the bar at `frac` of the sampled bar span; OOS = samples at or after it.
    Purge: an IS sample whose outcome window t+1..t+H reaches the cut is dropped, with H = `purge` or, by default, the
    largest H of the frame's hitH columns (0 when it has none). Train precedes test, so the purge is the embargo."""
    if not len(df):
        return df, df
    t = df["t"].to_numpy()
    if purge is None:
        hs = [int(c[3:]) for c in df.columns if str(c).startswith("hit") and str(c)[3:].isdigit()]
        purge = max(hs) if hs else 0
    lo, hi = int(t.min()), int(t.max())
    cut = lo + frac * (hi - lo)
    return df[t + purge < cut], df[t >= cut]


def base_design(d: np.ndarray, knots: np.ndarray) -> np.ndarray:
    ld = np.log(np.maximum(d, 0.05))
    return np.column_stack([np.ones(len(d)), R.rcs_basis(ld, knots)])


def fit_distance_curve(df: pd.DataFrame, ycol: str) -> Tuple[Optional[R.LogitFit], Optional[np.ndarray]]:
    """S(d): logistic on a 5-knot restricted cubic spline of ln d (E15 HEUR2's distance part)."""
    v = df[np.isfinite(df[ycol])]
    if len(v) < 50 or v[ycol].nunique() < 2:
        return None, None
    ld = np.log(np.maximum(v["d"].to_numpy(), 0.05))
    knots = R.rcs_knots(ld, 5)
    fit = R.fit_logit(base_design(v["d"].to_numpy(), knots), v[ycol].to_numpy())
    return fit, knots


def tf_ok(s: R.Series, allowed: Iterable[str]) -> bool:
    return R.tf_label(s.tf) in set(allowed)


def _status(rows: list, applicable: int, reason_none: str) -> Tuple[str, str]:
    if applicable == 0:
        return "NOT RUN", reason_none
    return "RUN", ""


# =====================================================================================================================
# RT-2 · LIQ-E3 (EQ cluster strength), DEV-68: engine merge definition + lineage arm
# =====================================================================================================================
def rt2(series: List[R.Series], Hs: Sequence[int] = (30, 60), step: int = 5) -> dict:
    out = {"id": "RT-2", "title": "LIQ-E3 EQ cluster strength (C-19); DEV-68 engine merge definition + lineage arm",
           "definition": "eqCount counted with the engine's merge at creation (DOL §3.3: an EXACT or INSIDE later "
                         "chart print within 0.10*A_t of a live pool merges, eq += 1; a BEYOND print trades the "
                         "pool through first and enters as a fresh pool). Lineage arm: a BEYOND pair's fresh pool "
                         "inherits the swept pool's count + 1. Tolerance 0.10*A_t at the confirmation bar.",
           "rows": [], "notes": []}
    tests = []
    for s in series:
        df, st = collect_samples(s, Hs, step=step)
        for count in ("engine", "lineage"):
            col = "eq" if count == "engine" else "eq_lin"
            for H in Hs:
                is_, oos = split_is_oos(df, purge=H)
                y = f"hit{H}"
                row = {"series": s.label, "tf": R.tf_label(s.tf), "count": count, "H": H,
                       "pairs": {"exact": st.pairs_exact, "inside": st.pairs_inside, "beyond": st.pairs_beyond},
                       "merge_share": st.merged / st.point_inserts if st.point_inserts else NaN}
                fit, knots = fit_distance_curve(is_, y)
                o = oos[np.isfinite(oos[y])] if len(oos) else oos
                if fit is None or len(o) < 50:
                    row["status"] = "NOT COMPUTABLE (too few samples)"
                    out["rows"].append(row)
                    continue
                S = R.predict_logit(fit, base_design(o["d"].to_numpy(), knots))
                eqi = (o[col].to_numpy() >= 1).astype(float)
                yy = o[y].to_numpy()
                row.update(n_oos=int(len(o)), n_eq=int(eqi.sum()), n_single=int((1 - eqi).sum()))
                if eqi.sum() < 10 or (1 - eqi).sum() < 10:
                    row["status"] = "NOT COMPUTABLE (fewer than 10 EQ or single samples OOS)"
                    out["rows"].append(row)
                    continue
                lf = R.fit_logit(np.column_stack([np.ones(len(o)), eqi]), yy, offset=R.logit(S),
                                 groups=o["week"].to_numpy())
                r = yy - S
                row.update(lift=float(lf.beta[1]), lift_ci=list(lf.ci(1)), p=lf.p(1), weeks=lf.n_groups,
                           edge_pp=100 * float(r[eqi == 1].mean() - r[eqi == 0].mean()),
                           rate_eq=R.rate(yy[eqi == 1]), rate_single=R.rate(yy[eqi == 0]), status="ok")
                out["rows"].append(row)
                tests.append(row)
    # Holm within each count definition (the test's own family, VP §5 item 6)
    for count in ("engine", "lineage"):
        fam = [r for r in tests if r["count"] == count]
        if fam:
            _, padj = R.holm([r["p"] for r in fam])
            for r, pa in zip(fam, padj):
                r["p_holm"] = float(pa)
                r["pass"] = bool(r["lift"] > 0 and pa < 0.05)
    dec = {}
    for count in ("engine", "lineage"):
        for H in Hs:
            fam = [r for r in tests if r["count"] == count and r["H"] == H]
            ser = {r["series"] for r in out["rows"] if r["count"] == count and r["H"] == H}
            npass = sum(r["pass"] for r in fam)
            tfs_pass = {r["tf"] for r in fam if r["pass"]}
            verdict = ("PASS" if len(ser) and npass / len(ser) >= 5 / 7 and {"1h", "5m"} <= tfs_pass else "FAIL")
            if len(ser) < 7:
                verdict += f" (only {len(ser)} datasets; the pre-registration names 7)"
            dec[f"{count}/H{H}"] = {"datasets": len(ser), "passing": npass, "tfs_passing": sorted(tfs_pass),
                                    "verdict": verdict}
    out["decision"] = {"rule": "atlas 03 LIQ-E3: lift > 0 with Holm p < 0.05 OOS on both TFs (1h and 5m) and on "
                               ">= 5/7 datasets. Consequence (VP §3.6): EQ weight stays 0 in v1 whatever the result; "
                               "only reason-code wording can change.", "by_arm": dec}
    out["status"], out["reason"] = _status(out["rows"], len(series), "no series given")
    return out


# =====================================================================================================================
# RT-3 · LIQ-E12 opposing FVGs beyond crypto (CME 1h/5m)
# =====================================================================================================================
RT3_FEATURES = ("lvr", "side", "mom", "stack", "nopp", "nphantom")


def _rt3_design(df: pd.DataFrame, knots: np.ndarray, with_opp: bool = True) -> np.ndarray:
    X = [base_design(df["d"].to_numpy(), knots)]
    for f in RT3_FEATURES:
        if f == "nopp" and not with_opp:
            continue
        v = df[f].to_numpy(dtype=float)
        X.append(np.nan_to_num(v)[:, None])
    return np.hstack(X)


def rt3(series: List[R.Series], Hs: Sequence[int] = (30, 60), step: int = 5) -> dict:
    out = {"id": "RT-3", "title": "LIQ-E12 opposing FVG beyond crypto (C-17), CME 1h/5m", "rows": [], "notes": [
        "Model: BASE (5-knot RCS of ln d) + lvr + side + momentum (20-bar, ATR, signed toward the target) + stack "
        "(nearer same-side pools) + nopp (untouched opposing FVGs between price and the target, cap 2) + nphantom "
        "(the same count beyond the target, the phantom control). 'touched' is not modelled: rt pools are untraded.",
        "Week-clustered SEs; CME only (the R10 note: report CME and crypto separately)."]}
    cme = [s for s in series if s.root in R.CME_ROOTS and tf_ok(s, ("1h", "5m"))]
    pooled: Dict[Tuple[str, int], List[pd.DataFrame]] = {}
    for s in cme:
        df, _ = collect_samples(s, Hs, cfg=R.PoolConfig(fvg=True), step=step)
        df["series"] = s.label
        for H in Hs:
            pooled.setdefault((R.tf_label(s.tf), H), []).append(df)
            out["rows"].append(_rt3_one(df, H, s.label, R.tf_label(s.tf)))
    dec = {}
    for (tf, H), parts in sorted(pooled.items()):
        df = pd.concat(parts, ignore_index=True)
        df["week"] = df["series"].astype(str) + ":" + df["week"].astype(str)
        r = _rt3_one(df, H, f"pooled CME {tf}", tf)
        out["rows"].append(r)
        dec[(tf, H)] = r
    verdict = {}
    for H in Hs:
        cells = [dec.get((tf, H)) for tf in ("1h", "5m")]
        if any(c is None or c.get("status") != "ok" for c in cells):
            verdict[f"H{H}"] = "NOT DECIDABLE (a TF missing or not computable)"
            continue
        neg = all(c["is"]["ci"][1] < 0 and c["oos"]["ci"][1] < 0 for c in cells)
        ph0 = all(c["oos_phantom"]["ci"][0] <= 0 <= c["oos_phantom"]["ci"][1] for c in cells)
        verdict[f"H{H}"] = "PASS" if (neg and ph0) else "FAIL"
    out["decision"] = {"rule": "atlas 03 LIQ-E12: the nopp coefficient < 0 (95% CI below 0) IS and OOS on both TFs "
                               "(pooled CME 1h, pooled CME 5m) and the phantom coefficient's OOS CI contains 0. "
                               "Consequence (VP §3.6): the crypto OPTIONAL-OFF term could be built in v1.x.",
                       "by_H": verdict}
    out["status"], out["reason"] = _status(out["rows"], len(cme), "no CME 1h or 5m series given")
    return out


def _rt3_one(df: pd.DataFrame, H: int, label: str, tf: str) -> dict:
    y = f"hit{H}"
    row = {"series": label, "tf": tf, "H": H}
    v = df[np.isfinite(df[y])]
    is_, oos = split_is_oos(v, purge=H)
    if len(is_) < 200 or len(oos) < 200:
        row["status"] = "NOT COMPUTABLE (fewer than 200 samples IS or OOS)"
        return row
    knots = R.rcs_knots(np.log(np.maximum(is_["d"].to_numpy(), 0.05)), 5)
    j_opp = 1 + 4 + RT3_FEATURES.index("nopp")
    j_ph = 1 + 4 + RT3_FEATURES.index("nphantom")
    res = {}
    for name, part in (("is", is_), ("oos", oos)):
        f = R.fit_logit(_rt3_design(part, knots), part[y].to_numpy(), groups=part["week"].to_numpy())
        res[name] = {"coef": float(f.beta[j_opp]), "ci": list(f.ci(j_opp)), "p": f.p(j_opp), "n": f.n,
                     "weeks": f.n_groups}
        res[name + "_phantom"] = {"coef": float(f.beta[j_ph]), "ci": list(f.ci(j_ph)), "p": f.p(j_ph)}
    f1 = R.fit_logit(_rt3_design(is_, knots, True), is_[y].to_numpy())
    f0 = R.fit_logit(_rt3_design(is_, knots, False), is_[y].to_numpy())
    p1 = R.predict_logit(f1, _rt3_design(oos, knots, True))
    p0_ = R.predict_logit(f0, _rt3_design(oos, knots, False))
    yy = oos[y].to_numpy()
    db = (p0_ - yy) ** 2 - (p1 - yy) ** 2          # > 0: the nopp term lowers the Brier score
    se, lo, hi = R.group_bootstrap(oos["week"].to_numpy(), lambda idx: float(db[idx].mean()) * 1e4, n_boot=500)
    row.update(res, status="ok", n_with_opp_oos=int((oos["nopp"] > 0).sum()),
               dBrier_oos_1e4={"est": float(db.mean() * 1e4), "se": se, "ci": [lo, hi]})
    return row


# =====================================================================================================================
# RT-4 · LIQ-E13 gamma expected-reach selector (UX metric: ATR delivered per target)
# =====================================================================================================================
SELECTORS = ("NEAREST", "DS_g1", "DS_g2", "RUNNER-UP")


def select_targets(g: pd.DataFrame, H: int) -> Dict[str, int]:
    """Row index chosen by each selector among one bar-side's candidates (0 < d <= 6). DS_gamma ranks by
    d^gamma * p0(d, H) (atlas 03 F22, ER = d^gamma * p~; p~ = the NONE prior). DS_g0 equals NEAREST because p0
    falls with d; MAX-ER equals DS_g1."""
    d = g["d"].to_numpy()
    idx = g.index.to_numpy()
    order = np.lexsort((g["key"].to_numpy(), d))
    pr = R.p0(d, H)
    out = {"NEAREST": int(idx[order[0]])}
    if len(d) >= 2:
        out["RUNNER-UP"] = int(idx[order[1]])
    for gam, name in ((1, "DS_g1"), (2, "DS_g2")):
        sc = d ** gam * pr
        best = np.lexsort((g["key"].to_numpy(), d, -sc))[0]
        out[name] = int(idx[best])
    return out


def rt4(series: List[R.Series], Hs: Sequence[int] = (20, 60), step: int = 5) -> dict:
    out = {"id": "RT-4", "title": "LIQ-E13 gamma expected-reach objective (C-07): ATR delivered per target",
           "rows": [], "notes": [
               "Selectors per bar and side over live pools with 0 < d <= 6: NEAREST (= DS gamma 0, since p0 falls "
               "with d), DS gamma 1 (= MAX-ER), DS gamma 2, RUNNER-UP. The v2 hand score and GEO are not rebuilt "
               "here (v2's five pillars are not in the rt pool model); the comparison is against NEAREST.",
               "ATR delivered = d * 1{traded through within H}; edge = hit - p0(d, H). Week-block bootstrap."]}
    for s in series:
        df, _ = collect_samples(s, Hs, step=step)
        df = df[df["d"] > 0]
        for H in Hs:
            y = f"hit{H}"
            v = df[np.isfinite(df[y])]
            picks = {k: [] for k in SELECTORS}
            grp = []
            for (t, side), g in v.groupby(["t", "side"], sort=True):
                if len(g) < 2:
                    continue
                ch = select_targets(g, H)
                for k in SELECTORS:
                    picks[k].append(ch[k])
                grp.append(g["week"].iloc[0])
            row = {"series": s.label, "tf": R.tf_label(s.tf), "H": H, "bar_sides": len(grp)}
            if len(grp) < 30:
                row["status"] = "NOT COMPUTABLE (fewer than 30 bar-sides with >= 2 candidates)"
                out["rows"].append(row)
                continue
            wk = np.asarray(grp)
            res = {}
            base = None
            for k in SELECTORS:
                r = v.loc[picks[k]]
                atr_d = (r["d"] * r[y]).to_numpy()
                edge = (r[y] - R.p0(r["d"].to_numpy(), H)).to_numpy()
                res[k] = {"hit": float(r[y].mean()), "atr_delivered": float(atr_d.mean()),
                          "edge_pp": 100 * float(edge.mean()), "mean_d": float(r["d"].mean())}
                if k == "NEAREST":
                    base = (atr_d, edge)
                else:
                    da = atr_d - base[0]
                    de = edge - base[1]
                    _, lo, hi = R.group_bootstrap(wk, lambda idx: float(da[idx].mean()), n_boot=500)
                    _, elo, ehi = R.group_bootstrap(wk, lambda idx: float(de[idx].mean()) * 100, n_boot=500)
                    res[k]["vs_nearest"] = {"atr_delivered_diff": float(da.mean()), "ci": [lo, hi],
                                            "edge_diff_pp": float(de.mean() * 100), "edge_ci": [elo, ehi],
                                            "criterion": bool(lo > 0 and de.mean() * 100 >= -1.0)}
            row.update(selectors=res, status="ok")
            out["rows"].append(row)
    ok = [r for r in out["rows"] if r.get("status") == "ok"]
    summary = {}
    for k in ("DS_g1", "DS_g2"):
        for H in Hs:
            cells = [r for r in ok if r["H"] == H]
            n = sum(r["selectors"][k]["vs_nearest"]["criterion"] for r in cells)
            summary[f"{k}/H{H}"] = {"series": len(cells), "meeting": n,
                                    "reads": "meets on >= 4/6" if cells and n / len(cells) >= 4 / 6 else "does not"}
    out["decision"] = {"rule": "atlas 03 LIQ-E13 adapted (no v2 score): ATR delivered above NEAREST (CI lower bound "
                               "> 0) and edge >= NEAREST - 1 pp, on >= 4/6 series. Consequence (VP §3.6): at most "
                               "an OPTIONAL-OFF gamma input; the default rank stays the reach estimate.",
                       "by_selector": summary}
    out["status"], out["reason"] = _status(out["rows"], len(series), "no series given")
    return out


# =====================================================================================================================
# RT-12 · DOL-P1 cluster stability
# =====================================================================================================================
def rt12(series: List[R.Series], span: float = 0.75, tol: float = 0.10) -> dict:
    out = {"id": "RT-12", "title": "DOL-P1 cluster stability: region-membership churn and merge share",
           "rows": [], "notes": [
               "Churn: a pool live on bars t-1 and t whose M05 region (identified by its first member's key, DOL "
               "§4.2, span 0.75*A_t) differs between the two bars counts one membership change. Reported per "
               "1,000 bars over all bars, and per 1,000 bars inside each lvr tercile (the series' own lvr "
               "terciles).",
               "Merge share: chart-swing prints merged at creation (DOL §3.3, 0.10*A_t) over prints offered.",
               "Report only (VP §3.6 RT-12): no pass rule; a tolerance change needs its own pre-registered rule."]}
    for s in series:
        A = R.atr(s, 14)
        A100 = R.atr(s, 100)
        lvr = np.log(A / A100)
        ok = np.isfinite(lvr)
        cuts = np.nanpercentile(lvr[ok], [100 / 3, 200 / 3]) if ok.any() else [NaN, NaN]
        terc = np.where(ok, np.digitize(lvr, cuts), -1)
        churn = np.zeros(s.n)
        prev: Dict[int, int] = {}

        def on_bar(t: int, live: List[R.Pool], zones) -> None:
            nonlocal prev
            if not (np.isfinite(A[t]) and A[t] > 0):
                prev = {}
                return
            cur = {}
            for side in (1, -1):
                cur.update(R.regions(live, side, s.c[t], A[t], span))
            churn[t] = sum(1 for k, r in cur.items() if k in prev and prev[k] != r)
            prev = cur

        st = R.walk_pools(s, A, R.PoolConfig(tol=tol), on_bar)
        mb = np.asarray(st.merge_bars, dtype=int)
        ib = np.asarray(st.insert_bars, dtype=int)
        by = {}
        for k, name in enumerate(("low", "mid", "high")):
            m = terc == k
            nb = int(m.sum())
            by[name] = {"bars": nb, "churn_per_1000": 1000 * float(churn[m].sum()) / nb if nb else NaN,
                        "merge_share": (float(np.sum(terc[mb] == k)) / max(1, int(np.sum(terc[ib] == k))))
                        if ib.size else NaN, "prints": int(np.sum(terc[ib] == k)) if ib.size else 0}
        out["rows"].append({"series": s.label, "tf": R.tf_label(s.tf), "bars": s.n,
                            "churn_per_1000": 1000 * float(churn.sum()) / s.n if s.n else NaN,
                            "merge_share": st.merged / st.point_inserts if st.point_inserts else NaN,
                            "prints": st.point_inserts, "merged": st.merged, "lvr_terciles": by,
                            "lvr_cuts": [float(c) for c in cuts], "status": "ok"})
    out["decision"] = {"rule": "report only (DEV-67): nothing changes in v1."}
    out["status"], out["reason"] = _status(out["rows"], len(series), "no series given")
    return out



# =====================================================================================================================
# RT-13 · DOL-P2 Approaching threshold, the at-threshold estimand (R-118)
# =====================================================================================================================
def thresholds(H: int) -> Dict[str, float]:
    return {"p0": R.K_HALF * math.sqrt(H), "E6": 0.33 * H ** 0.57}


def blind_parts(s: R.Series, df: pd.DataFrame) -> List[Tuple[str, pd.DataFrame]]:
    """Split one series' samples by blindness (DEV-67): a YM/RTY/CL series is blind on all its bars; D11 bars of
    any root are blind; ES/NQ/NQL/GC bars before D11 are 'not blind'; other roots are 'outside the plan set'."""
    if s.root in BLIND_ROOTS:
        return [("blind", df)]
    rest = "not blind" if s.root in NOT_BLIND_ROOTS else "outside the plan set"
    if len(df) and s.root in R.CME_ROOTS:
        # the estimand is CME only; D11 is a date cut (DEV-70), not the series' fresh mark: a --fresh window that starts earlier or later
        # must not move it
        d11 = df["time"].to_numpy() >= R.D11_CUT_MS
        if d11.any():
            return [("blind (D11)", df[d11]), (rest, df[~d11])]
    return [(rest, df)]


def at_threshold(df: pd.DataFrame, H: int, band: float = 0.10) -> Dict[str, dict]:
    y = f"hit{H}"
    v = df[np.isfinite(df[y])]
    out = {}
    for r, x in thresholds(H).items():
        m = np.abs(v["d"].to_numpy() - x) <= band + 1e-12
        out[r] = {"threshold": x, **R.rate(v[y].to_numpy()[m])}
    return out


def rt13(series: List[R.Series], step: int = 5, Hs: Sequence[int] = (20, 120)) -> dict:
    out = {"id": "RT-13", "title": "DOL-P2 Approaching threshold: p0's 0.42156*sqrt(H) vs E6's 0.33*H^0.57 (R-118)",
           "rows": [], "notes": [
               "Estimand (fixed by DEV-67 before the run): the realised O1 reach rate of levels whose distance lies "
               "within +-0.10 ATR of each threshold, at H = 20 and H = 120, on CME 5m, 15m and 1h. Levels: the rt "
               "pool model (chart swings p = 5 with the engine merge, 40-candidate budget), sampled every 5th bar.",
               "Blind set: YM, RTY, CL, and any D11 bars. ES, NQ, NQL and GC are reported, labelled 'not blind'. "
               "The decision pools the blind series of each TF."]}
    cme = [s for s in series if s.root in R.CME_ROOTS and tf_ok(s, ("5m", "15m", "1h"))]
    pool: Dict[Tuple[str, int], List[pd.DataFrame]] = {}
    for s in cme:
        dfa, _ = collect_samples(s, Hs, step=step)
        for cls, df in blind_parts(s, dfa):
            if not len(df):
                continue
            for H in Hs:
                res = at_threshold(df, H)
                out["rows"].append({"series": s.label, "tf": R.tf_label(s.tf), "H": H, "class": cls, "rates": res})
                if cls.startswith("blind"):
                    pool.setdefault((R.tf_label(s.tf), H), []).append(df)
    cells = {}
    adopt = True
    missing = []
    for tf in ("5m", "15m", "1h"):
        for H in Hs:
            parts = pool.get((tf, H))
            if not parts:
                missing.append(f"{tf} H{H}")
                adopt = False
                continue
            res = at_threshold(pd.concat(parts, ignore_index=True), H)
            e6, p0r = res["E6"]["rate"], res["p0"]["rate"]
            closer = (abs(e6 - 0.5) < abs(p0r - 0.5)) if (e6 == e6 and p0r == p0r) else None
            cells[f"{tf}/H{H}"] = {"rates": res, "E6_closer": closer}
            if closer is not True:
                adopt = False
    if missing:
        verdict = "NOT DECIDABLE: blind set incomplete (" + ", ".join(missing) + "); p0's threshold stays"
    else:
        verdict = "ADOPT E6's law on NONE cells" if adopt else "p0's threshold stays"
    out["decision"] = {"rule": "E6's law is adopted on NONE cells only if its at-threshold rate is closer to 0.5 than "
                               "p0's at both H on each of 5m, 15m and 1h of the blind set; otherwise p0's threshold "
                               "stays (DEV-67).", "blind_cells": cells, "verdict": verdict}
    out["status"], out["reason"] = _status(out["rows"], len(cme), "no CME 5m/15m/1h series given")
    return out


# =====================================================================================================================
# RT-14 · DOL-P4 the 5m PD/PW deficit, fresh data only
# =====================================================================================================================
def rt14(series: List[R.Series], Hs: Sequence[int] = (20, 60), step: int = 5) -> dict:
    out = {"id": "RT-14", "title": "DOL-P4 the 5m PD/PW deficit (E3 R10.4 candidate), fresh data only",
           "rows": [], "notes": [
               "Runs only on bars of a fresh window: D11 (DEV-70, bars >= 2026-12-17 00:00 UTC) or a window the "
               "caller marks FRESH (DATA_TOUCH class) with --fresh. Otherwise NOT RUN (VP §3.6 RT-14).",
               "Deficit = mean(y - S(d)) over PD (and PW) samples, S(d) the 5-knot RCS logistic of ln d fitted on "
               "the chart-swing samples of the same fresh window; 95% CI by UTC-day block bootstrap. "
               "Trading days roll at 17:00 America/Chicago. "
               "PD/PW levels do not merge with swing pools (registry sources, DOL §3.3)."]}
    elig = [s for s in series if R.tf_label(s.tf) == "5m" and s.fresh_mask().any()]
    for s in elig:
        df, _ = collect_samples(s, Hs, cfg=R.PoolConfig(pdpw=True), step=step, fresh_only=True)
        for H in Hs:
            y = f"hit{H}"
            v = df[np.isfinite(df[y])] if len(df) else df
            row = {"series": s.label, "H": H, "fresh_from": R._iso(s.fresh_from), "fresh_reason": s.fresh_reason}
            sw = v[v["src"] == "swing"] if len(v) else v
            fit, knots = fit_distance_curve(sw, y) if len(sw) else (None, None)
            if fit is None:
                row["status"] = "NOT COMPUTABLE (too few swing samples in the fresh window)"
                out["rows"].append(row)
                continue
            for tag in ("pd", "pw"):
                g = v[v["src"] == tag]
                if len(g) < 20:
                    row[tag] = {"n": int(len(g)), "status": "NOT COMPUTABLE (fewer than 20 samples)"}
                    continue
                S = R.predict_logit(fit, base_design(g["d"].to_numpy(), knots))
                r = g[y].to_numpy() - S
                # day blocks: a fresh window is days to weeks long (D11 opened 2026-12-17)
                se, lo, hi = R.group_bootstrap(g["day"].to_numpy(), lambda idx: float(r[idx].mean()) * 100,
                                               n_boot=1000)
                row[tag] = {"n": int(len(g)), "deficit_pp": 100 * float(r.mean()), "se": se, "ci": [lo, hi],
                            "days": int(g["day"].nunique()), "weeks": int(g["week"].nunique())}
            row["status"] = "ok"
            out["rows"].append(row)
    out["decision"] = {"rule": "report only: documentation of the deficit; no v1 change (DEV-67)."}
    if not elig:
        out["status"] = "NOT RUN"
        out["reason"] = "no 5m series with a fresh window (D11 or --fresh); VP §3.6 RT-14: otherwise NOT RUN"
    else:
        out["status"], out["reason"] = "RUN", ""
    return out
