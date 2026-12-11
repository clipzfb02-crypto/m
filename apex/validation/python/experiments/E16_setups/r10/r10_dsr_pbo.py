"""R10 (4): DSR / PBO cross-check with apexstats on an independently rebuilt T x N daily net-R matrix per family
(sum of net R of trades signalled that day, pooled over the family's datasets, zero on days without trades)."""
import json

import numpy as np
import pandas as pd
from scipy import stats

from r10_common import AS, BAS, FAMS, OUT, VARS

for mode in ("dev", "test"):
    for fam, dss in FAMS.items():
        cal = set()
        parts = []
        for ds in dss:
            m = json.load(open(f"{OUT}/meta_{ds}.json"))
            for sp in (["2"] if mode == "test" else ["0", "1"]):
                cal |= set(m["days"][sp])
            e = pd.read_pickle(f"{OUT}/events_{ds}{'_TEST' if mode == 'test' else ''}.pkl")
            parts.append(e[["setup_name", "sday"] + [f"nR_{v}" for v in VARS] + [f"st_{v}" for v in VARS]])
        E = pd.concat(parts, ignore_index=True)
        E = E[~E.setup_name.isin(BAS)]
        cal = pd.DatetimeIndex(sorted(pd.to_datetime(list(cal))))
        E["d"] = pd.to_datetime(E.sday)
        cols = {}
        for s, g in E.groupby("setup_name"):
            for v in VARS:
                if (g[f"st_{v}"] == 0).sum() == 0:
                    continue
                cols[(s, v)] = g.groupby("d")[f"nR_{v}"].sum().reindex(cal, fill_value=0.0).fillna(0.0).values
        keys = list(cols)
        M = np.column_stack([cols[k] for k in keys])
        T, N = M.shape
        sr = M.mean(0) / M.std(0, ddof=1)
        V = np.var(sr, ddof=1)

        def dsr(i, var, n):
            return AS.deflated_sharpe_ratio(sr[i], T, n, var, stats.skew(M[:, i]), stats.kurtosis(M[:, i], fisher=False))["dsr"]

        prim = [i for i, k in enumerate(keys) if k[1] == "k0_S_24"]
        ip = max(prim, key=lambda i: sr[i])
        jb = int(np.argmax(sr))
        pbo = AS.pbo_cscv(M, 16)["pbo"]
        neff = AS.effective_number_of_trials(returns=M)["n_eff"]
        print(f"{mode} {fam}: T={T} N={N} variants with daily SR>0: {int((sr > 0).sum())} | max DSR of a primary variant "
              f"{max(dsr(i, V, N) for i in prim):.4f} | best primary {keys[ip][0]} SR {sr[ip]:.3f} PSR(0) "
              f"{AS.probabilistic_sharpe_ratio(sr[ip], T, stats.skew(M[:, ip]), stats.kurtosis(M[:, ip], fisher=False)):.3f} "
              f"DSR(N=20, null V=1/(T-1)) {dsr(ip, 1.0 / (T - 1), 20):.3f} | best variant {keys[jb][0]}|{keys[jb][1]} "
              f"SR {sr[jb]:.3f} PSR(0) "
              f"{AS.probabilistic_sharpe_ratio(sr[jb], T, stats.skew(M[:, jb]), stats.kurtosis(M[:, jb], fisher=False)):.3f} "
              f"DSR {dsr(jb, V, N):.3f} DSR(null V) {dsr(jb, 1.0 / (T - 1), N):.3f} | "
              f"PBO apexstats (drops the FIRST T mod 16 days) {pbo:.3f} | effective trials {neff:.0f}", flush=True)
