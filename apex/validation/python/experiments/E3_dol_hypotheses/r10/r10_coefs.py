# R10: dependence-robust SEs for the IS coefficients that E3 quotes in B.6 / B.3 / B.4 and uses in Part D.
# E3 clusters by calendar date, but a 60-bar outcome window spans ~2.5 days on 1h, and the same level re-enters the
# table on many consecutive sampled bars (SW life = 500 bars). One GLM fit per model; the cluster-robust sandwich
# covariance is then recomputed for date, calendar-week and 20-day clusters from the per-row score contributions.
# Also refits each model on CME-only rows (1h) to see whether BTC (78% of 1h rows) drives the coefficient.
import sys
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses")
import e3lib as L, models as M
import r10lib as R

out = []


def log(s):
    print(s, flush=True); out.append(s)


def sandwich(X, y, beta, groups):
    p = 1 / (1 + np.exp(-(X @ beta)))
    Hm = (X * (p * (1 - p))[:, None]).T @ X
    Hi = np.linalg.inv(Hm)
    sc = X * (y - p)[:, None]
    g = pd.factorize(groups)[0]
    G = np.zeros((g.max() + 1, X.shape[1]))
    np.add.at(G, g, sc)
    nc = G.shape[0]
    meat = G.T @ G * nc / max(nc - 1, 1)
    return np.sqrt(np.diag(Hi @ meat @ Hi)), nc


def report(tag, X, names, y, groups_by, keys):
    r = M.fit(X, y)                              # point estimates (identical under any clustering)
    b = r.params
    cells = {k: [] for k in keys}
    for lab, g in groups_by:
        se, nc = sandwich(X, y, b, g)
        for k in keys:
            j = names.index(k)
            cells[k].append(f"{lab}({nc}) se {se[j]:.4f} p {2 * (1 - norm.cdf(abs(b[j] / se[j]))):.4g}")
    for k in keys:
        log(f"  {tag:28s} {k:18s} b={b[names.index(k)]:+.4f} | " + " | ".join(cells[k]))


if __name__ == "__main__":
  for tf in ("1h", "5m"):
      Rr, T, Lb = M.load_tf(tf)
      for scope in (("ALL",) if tf == "5m" else ("ALL", "CME only")):
          D = Rr if scope == "ALL" else Rr[Rr.ds != "BTC"]
          D = D.reset_index(drop=True)
          log(f"\n##### {tf} [{scope}] IS coefficients, cluster choice (date = E3, week, 20-day block)")
          for rowset in ("all", "pools"):
              Dx = D if rowset == "all" else D[D.kind != L.FVG].reset_index(drop=True)
              ism = Dx.is_.values
              S = Dx[ism].reset_index(drop=True)
              y = S.hit60.values.astype(float)
              dk = S.dk.values
              gb = (("date", dk), ("week", (dk + 3) // 7), ("20d", dk // 20))
              des = M.Design(S, np.ones(len(S), bool)); X0, n0 = des.base()
              if rowset == "all":
                  for fk in ("kind", "prior_sweeps", "stack", "session"):
                      e, en = M.factor(S, fk)
                      X1, n1 = des.add(X0, n0, [(e, en)])
                      report(f"H6 +{fk}", X1, n1, y, gb, en)
              else:
                  e, en = M.factor(S, "htf")
                  X1, n1 = des.add(X0, n0, [(e, en)])
                  report("H3 +htf (ref counter)", X1, n1, y, gb, ["htf=1"])
                  em, emn = M.factor(S, "mom"); es, esn = M.factor(S, "stack")
                  X2, n2 = des.add(X0, n0, [(em, emn), (es, esn), (S.n_opp.values.astype(float), ["n_opp_fvg"])])
                  report("H4b +n_opp", X2, n2, y, gb, ["n_opp_fvg"])
  open(R.OUT + "r10_coefs.txt", "w").write("\n".join(out))
