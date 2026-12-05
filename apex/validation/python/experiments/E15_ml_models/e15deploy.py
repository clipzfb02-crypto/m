"""E15 deployment exporter (pre-registration A9, DEPLOYMENT rule).

Writes deploy_candidate.json (frozen LR15-UNI coefficients + feature definitions + Pine computation notes) IF AND ONLY
IF out/verdicts.json says the deployment rule passed for a target. Otherwise it writes nothing to the experiment folder,
removes a stale deploy_candidate.json if one exists, and records the reasons in out/deploy_decision.json.
Usage: python -I e15deploy.py
"""
import json
import os
import pickle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
V = json.load(open(os.path.join(OUT, "verdicts.json")))
A = pickle.load(open(os.path.join(OUT, "analysis.pkl"), "rb"))
dep = V["deployment"]
target = os.path.join(HERE, "deploy_candidate.json")

FEATURE_DEFS = {
    "hz": "logit(clip(2*(1-Phi(d/(sigma50*sqrt(H)))), 0.005, 0.995)); d = |level - close|, sigma50 = stdev(close-close[1], 50) (population)",
    "log_d": "ln(d / ATR14), ATR14 = ta.rma(ta.tr(true), 14)",
    "is_pd": "1 if the level is PDH/PDL, 0 if it is the nearest untaken confirmed swing (pivot 5/5)",
    "side": "+1 for a level above the close, -1 below",
    "ld_opp": "ln(clip(distance to nearest untaken level on the opposite side / ATR14, 0.001, 10)), 10 if none",
    "path_stack": "count of other untaken levels strictly between close and the level",
    "path_fvg": "count of untouched opposing FVGs (fvgMin 0.15 ATR, life 500) whose near edge lies between close and the level",
    "lvr": "ln(ATR14 / ATR100), both Wilder RMA of true range",
    "rvr": "ln(rv20 / rv100), rv = sqrt(mean of squared log returns)",
    "trend": "side * mean(n(EMA-stack), n((EMA50-EMA200)/ATR), n(EMA50 5-bar slope/ATR), n(t-stat of 50-bar regression), n(roc40/ATR)), n(x) = clip(x / sqrt(sma(x^2, 500)), -3, 3)",
    "stretch": "side * mean(n((close-EMA20)/ATR), n(RSI14-50))",
    "struct": "side * structure state (+1 after a close above the last confirmed swing high, -1 after a close below the last swing low)",
    "rvol_tod": "ln((volume+1)/(mean volume at the same clock time over the previous 20 sessions + 1))",
    "sess_asia": "1 if the ET bar-open hour is in [18, 2)",
    "sess_lon": "1 if the ET bar-open hour is in [2, 8)",
}


def main():
    passed = [t for t, d in dep.items() if d["deploy"]]
    rec = dict(deployment=dep, passed_targets=passed)
    if not passed:
        if os.path.exists(target):
            os.remove(target)
        rec["action"] = "no deploy_candidate.json written: the A9 deployment rule failed for every target"
    else:
        cand = {}
        for t in passed:
            rk = {"a": "a20", "b": "b20", "c": "c12"}[t]
            U = A["uni"][rk]
            cand[t] = dict(run=rk, features=U["cols"], coef_raw=U["coef_raw"], intercept_raw=U["intercept_raw"],
                           impute_median=U["med"], mu=U["mu"], sd=U["sd"], coef_std=U["coef_std"],
                           intercept_std=U["intercept_std"], n_dev=U["n_dev"],
                           feature_definitions={k: FEATURE_DEFS.get(k, "see E15 report A5") for k in U["cols"]},
                           pine="p = 1/(1+exp(-(b0 + sum_j b_j * x_j))) with x_j computed on confirmed bars only")
        with open(target, "w") as fh:
            json.dump(cand, fh, indent=1)
        rec["action"] = f"deploy_candidate.json written for targets {passed}"
    with open(os.path.join(OUT, "deploy_decision.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
