"""R10 RED-TEAM checks on the K6 results (written by the independent red team, not by the K6 author; NOT pre-registered;
every check below is a robustness / transcription / leakage audit of an existing K6 result, reported as such).

 R1  PD-T4 roll contamination: the vendor ES series switches from the March to the June 2026 contract at the Sunday
     2026-03-15 18:00 ET open (apexdata roll table, confirmed, reference step 49.56 points). PD-T4 measures ES from the
     PREVIOUS day's 16:00 close, so the 2026-03-16 observation (x) carries the roll step; SPX (y) does not.
     Re-estimate the open and close regressions (a) as published, (b) without 2026-03-16, (c) with the step removed.
     Also report the leverage / Cook's distance of that day and a robust (Theil-Sen) slope.
 R2  PA-T2 / Gao ES-NQ 2026 rows: same roll day inside r_first; re-estimate without it.
 R3  PD-T1 lag-leak consistency: is every rho(k), k = +-1..+-10, within 2 HAC standard errors of the band
     [rho0*ACF_ES(k), rho0*ACF_NQ(k)] implied by 'own autocorrelation x contemporaneous link'?
 R4  EM-T3(c) roll Mondays: overnight excursions measured from the previous 16:00 close straddle the contract switch on
     roll days (vendor 1h, unadjusted). List them, and bracket the UNADJUSTED NQ excursion of 2024-08-05 (NQL is additively
     back-adjusted, which understates % moves) using an estimated cumulative roll offset.
 R5  Transcription checks: selected numbers quoted in the three KB documents vs the author's out/*.json.
 R6  PD-T3: does every beta_t bootstrap CI contain 1 at every reported checkpoint and sample?
Outputs: out/r10_redteam.json, out/r10_redteam.log (stdout)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import A, dump, NY, SEED, OUT

out = {}
J = lambda f: json.load(open(os.path.join(OUT, f)))


def ols(x, y):
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return b, r2, float(np.sqrt(np.mean(e ** 2)))


def boot_b(x, y, B=2000, seed=SEED):
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        i = rng.integers(0, len(x), len(x))
        bs.append(ols(x[i], y[i])[0][1])
    return [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def theil_sen(x, y):
    i, j = np.triu_indices(len(x), 1)
    dx = x[j] - x[i]
    ok = dx != 0
    return float(np.median((y[j] - y[i])[ok] / dx[ok]))


def cooks(x, y):
    X = np.column_stack([np.ones(len(x)), x])
    H = X @ np.linalg.inv(X.T @ X) @ X.T
    h = np.diag(H)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    s2 = (e @ e) / (len(x) - 2)
    return h, (e ** 2 / (2 * s2)) * h / (1 - h) ** 2


# ---------------------------------------------------------------- R1
t4 = J("pd_t4_t5.json")["PD_T4"]
D = pd.DataFrame(t4["days"])
ROLL_DAY = "2026-03-16"
roll = [r for r in A.meta("ES")["rolls"] if str(r["time"]).startswith("2026-03-15")][0]
# step in log points at the switch: reference step (points) relative to the first price of the new contract
es = A.load("ES", "1m", clean=True)
t_sw = pd.Timestamp(roll["time_1m"]).value // 10 ** 6
p_after = float(es.loc[es.time >= t_sw, "close"].iloc[0])
step_bp = 1e4 * np.log(p_after / (p_after - roll["size_points"]))
r1 = {"roll_record": {k: roll[k] for k in ("status", "time", "time_1m", "size_points", "size_basis")},
      "step_bp_est": float(step_bp), "rows": {}}
for lab, xcol, ycol in (("open_0930", "g_es_09:30", "g_spx"), ("close", "c_es", "c_spx")):
    x_all, y_all = D[xcol].to_numpy(float), D[ycol].to_numpy(float)
    rd = (D.et_date == ROLL_DAY).to_numpy()
    h, ck = cooks(x_all, y_all)
    res = {"roll_day_x_bp": float(x_all[rd][0]), "roll_day_y_bp": float(y_all[rd][0]),
           "roll_day_leverage_h": float(h[rd][0]), "roll_day_cooks_d": float(ck[rd][0]),
           "max_other_cooks_d": float(np.max(ck[~rd]))}
    for v, (xx, yy) in {"published_all59": (x_all, y_all),
                        "drop_roll_day": (x_all[~rd], y_all[~rd]),
                        "roll_step_removed": (np.where(rd, x_all - step_bp, x_all), y_all)}.items():
        (a, b), r2, rmse = ols(xx, yy)
        res[v] = {"n": int(len(xx)), "a_bp": float(a), "b": float(b), "b_ci": boot_b(xx, yy), "R2": float(r2),
                  "resid_rmse_bp": rmse, "corr": float(np.corrcoef(xx, yy)[0, 1]),
                  "theil_sen_b": theil_sen(xx, yy)}
    r1["rows"][lab] = res
# all checkpoints without the roll day
r1["open_by_tau_drop_roll_day"] = {}
for tau in ("09:25", "09:30", "09:31", "09:32", "09:35", "09:40", "09:45", "10:00"):
    d = D[(D.et_date != ROLL_DAY)][["g_es_" + tau, "g_spx"]].dropna()
    (a, b), r2, rmse = ols(d.iloc[:, 0].to_numpy(), d.iloc[:, 1].to_numpy())
    r1["open_by_tau_drop_roll_day"][tau] = {"n": int(len(d)), "b": float(b), "R2": float(r2), "resid_rmse_bp": rmse}
out["R1_pd_t4_roll"] = r1

# ---------------------------------------------------------------- R2
from pa_tests import et_cols, close_at, hac
r2o = {}
for sym in ("ES", "NQ"):
    f = et_cols(A.load(sym, "1m", clean=True))
    for form, first_bar in (("baltussen_PA_T2", 15 * 60 + 29), ("gao_posthoc", 9 * 60 + 59)):
        Dd = pd.concat(sort=True, objs=[close_at(f, first_bar).rename("cf"), close_at(f, 15 * 60 + 29).rename("c1530"),
                        close_at(f, 15 * 60 + 59).rename("c1600")], axis=1).dropna().sort_index()
        Dd["prev1600"] = Dd.c1600.shift(1)
        gap = pd.Series(Dd.index, index=Dd.index).diff().dt.days
        Dd = Dd[(gap <= 4)].dropna()
        Dd["r_first"] = np.log(Dd.cf / Dd.prev1600); Dd["r_last"] = np.log(Dd.c1600 / Dd.c1530)
        row = {}
        for v, sub in (("published", Dd), ("drop_2026-03-16", Dd[Dd.index != pd.Timestamp(ROLL_DAY)])):
            b, se = hac(sub.r_last.to_numpy(), sub.r_first.to_numpy())
            row[v] = {"n": int(len(sub)), "b": float(b[1]), "t": float(b[1] / se[1])}
        row["roll_day_r_first_bp"] = float(1e4 * Dd.loc[pd.Timestamp(ROLL_DAY), "r_first"]) \
            if pd.Timestamp(ROLL_DAY) in Dd.index else None
        r2o[f"{sym}_{form}"] = row
out["R2_pa_t2_roll"] = r2o

# ---------------------------------------------------------------- R3
p1 = J("pd_t1_leadlag.json")["ES<-NQ"]
tab = pd.DataFrame(p1["splits"]["full"]["table"]).set_index("k")
ph = J("pd_t1_posthoc.json")
rho0 = float(tab.loc[0, "rho"])
r3 = {"rho0": rho0, "rows": {}}
n_out = 0
for k in range(1, 11):
    a_es = ph["own_acf_ES"][str(k)][0] if k <= 12 else np.nan
    a_nq = ph["own_acf_NQ"][str(k)][0]
    lo, hi = sorted([rho0 * a_es, rho0 * a_nq])
    for kk in (k, -k):
        rho = float(tab.loc[kk, "rho"]); t = float(tab.loc[kk, "hac_t"])
        se = abs(rho / t) if t != 0 else np.nan          # HAC SE of the standardised slope ~ SE of rho
        dist = 0.0 if lo <= rho <= hi else min(abs(rho - lo), abs(rho - hi))
        z = dist / se if se else np.nan
        n_out += int(z > 2)
        r3["rows"][kk] = {"rho": rho, "band": [lo, hi], "hac_se": se, "z_outside_band": float(z)}
r3["n_lags_more_than_2se_outside_band"] = n_out
r3["n_lags"] = 20
out["R3_lag_leak"] = r3

# ---------------------------------------------------------------- R4
r4 = {"roll_mondays_1h": {}}
for sym in ("ES", "NQ"):
    h = A.load(sym, "1h", clean=True)
    e = pd.to_datetime(h.time, unit="ms", utc=True).dt.tz_convert(NY)
    h = h.assign(hr=e.dt.hour.to_numpy(), gday=(e + pd.Timedelta(hours=6)).dt.normalize().dt.tz_localize(None).to_numpy())
    ref = h[h.hr == 15].set_index("gday").close
    days = np.sort(h.gday.unique())
    prev = pd.Series(ref.reindex(days).to_numpy(), index=days).shift(1)
    eth = h[(h.hr >= 18) | (h.hr < 9)]
    g = eth.groupby("gday").agg(hi=("high", "max"), lo=("low", "min")); g["ref"] = prev.reindex(g.index); g = g.dropna()
    g["up_pct"] = 100 * (g.hi / g.ref - 1); g["dn_pct"] = 100 * (g.lo / g.ref - 1)
    rolls = [r for r in A.meta(sym)["rolls"] if r["status"] == "confirmed"]
    rows = {}
    for r in rolls:
        ts = pd.Timestamp(r["time"]).tz_convert(NY) if pd.Timestamp(r["time"]).tzinfo else \
            pd.Timestamp(r["time"]).tz_localize("UTC").tz_convert(NY)
        gd = (ts + pd.Timedelta(hours=6)).normalize().tz_localize(None)
        if gd in g.index:
            rows[str(gd)[:10]] = {"switch_ET": str(ts), "size_points": r["size_points"],
                                  "up_pct": round(float(g.loc[gd, "up_pct"]), 3), "dn_pct": round(float(g.loc[gd, "dn_pct"]), 3)}
    r4["roll_mondays_1h"][sym] = rows
# 2024-08-05: bracket the unadjusted excursion. NQL = raw + c (additive). c at the 2025-03..06 contract = 708.5 (measured).
# Three more rolls (Sep-24, Dec-24, Mar-25) lie between 2024-08 and 2025-03; 2025 NQ roll steps were 229-270 points
# (~1.0-1.1% of price). Bracket c(2024-08) in [708.5 + 3*150, 708.5 + 3*270].
nql = A.load("NQL", "1m", clean=True)
e = pd.DatetimeIndex(pd.to_datetime(nql.time.to_numpy(), unit="ms", utc=True)).tz_convert(NY)
nql = nql.assign(emin=(e.hour * 60 + e.minute).to_numpy(),
                 gday=(e + pd.Timedelta(hours=6)).normalize().tz_localize(None).to_numpy())
ref = float(nql[(nql.gday == pd.Timestamp("2024-08-02")) & (nql.emin == 959)].close.iloc[0])
dd = nql[(nql.gday == pd.Timestamp("2024-08-05")) & ((nql.emin >= 1080) | (nql.emin < 570))]
lo_adj = float(dd.low.min())
br = {}
for c in (708.5, 708.5 + 3 * 150, 708.5 + 3 * 200, 708.5 + 3 * 270):
    br[f"offset_{c:g}"] = round(100 * ((lo_adj - c) / (ref - c) - 1), 3)
r4["nql_2024_08_05"] = {"ref_adj_prev_1600": ref, "eth_low_adj": lo_adj,
                        "adjusted_pct": round(100 * (lo_adj / ref - 1), 3), "unadjusted_pct_by_offset": br,
                        "note": "offset bracket is an estimate (no unadjusted NQ before 2025-03 in the project)"}
out["R4_em_t3c"] = r4

# ---------------------------------------------------------------- R5 transcription spot checks
t1 = J("pd_t1_leadlag.json")
r5 = {}
f = pd.DataFrame(t1["ES<-NQ"]["splits"]["full"]["table"]).set_index("k")
r5["ES<-NQ_full_rho"] = {int(k): round(float(f.loc[k, "rho"]), 4) for k in (-9, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 9)}
r5["ES<-NQ_full_hac_t"] = {int(k): round(float(f.loc[k, "hac_t"]), 2) for k in (-9, -1, 1, 9)}
r5["ES<-NQ_max_abs_nonzero_full_all_k"] = float(f.drop(0).rho.abs().max())
for pair in t1:
    s = t1[pair]["splits"]
    r5[pair] = {"rho0_full": round(pd.DataFrame(s["full"]["table"]).set_index("k").loc[0, "rho"], 4),
                "max_abs_nonzero_full": round(pd.DataFrame(s["full"]["table"]).set_index("k").drop(0).rho.abs().max(), 4),
                "max_abs_nonzero_RTH": round(pd.DataFrame(s["RTH"]["table"]).set_index("k").drop(0).rho.abs().max(), 4),
                "A": [round(t1[pair]["splits"]["full"]["leadership"]["A"], 4)] +
                     [round(v, 3) for v in t1[pair]["splits"]["full"]["leadership"]["A_ci"]],
                "oos_vs_zero": round(t1[pair]["oos"]["OOS_R2_vs_zero"], 5),
                "oos_rel_own": round(t1[pair]["oos"]["OOS_R2_rel_own"], 5),
                "median_ticks": round(t1[pair]["oos"]["median_abs_forecast_ticks"], 2),
                "sign_hit": round(t1[pair]["oos"]["sign_hit"], 3),
                "holm_full": [int(r["k"]) for r in s["full"]["table"] if r.get("holm_reject")],
                "holm_RTH": [int(r["k"]) for r in s["RTH"]["table"] if r.get("holm_reject")]}
    if "H1" in s:
        r5[pair]["holm_H1"] = [int(r["k"]) for r in s["H1"]["table"] if r.get("holm_reject")]
        r5[pair]["holm_H2"] = [int(r["k"]) for r in s["H2"]["table"] if r.get("holm_reject")]
        r5[pair]["A_H1_H2"] = [s["H1"]["leadership"], s["H2"]["leadership"]]
    if t1[pair].get("epps"):
        r5[pair]["epps"] = {k: round(v["rho0"], 4) for k, v in t1[pair]["epps"].items()}
out["R5_transcription_pd_t1"] = r5

# ---------------------------------------------------------------- R6
t3 = J("pd_t3_intraday.json")
r6 = {}
for nm, v in t3.items():
    if nm == "guard":
        continue
    r6[nm] = {c: {"beta": round(x["beta"], 3), "ci": [round(z, 3) for z in x["beta_ci"]],
                  "contains_1": bool(x["beta_ci"][0] <= 1 <= x["beta_ci"][1])} for c, x in v["checkpoints"].items()}
r6["all_contain_1"] = bool(all(c["contains_1"] for nm, d in r6.items() if isinstance(d, dict) for c in d.values()))
out["R6_beta_ci"] = r6

dump("r10_redteam.json", out)
print(json.dumps(out, indent=1, default=str))
