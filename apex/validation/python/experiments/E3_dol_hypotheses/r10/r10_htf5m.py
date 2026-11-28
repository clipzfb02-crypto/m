# R10: independent check of the 5m HTF (clock-hour) structure bias used in H3/H6: every 5m bar must carry the
# bias of the last COMPLETED hour, never the hour it is in. Compared bar by bar with E3's cached htf_bias.
import pickle
import numpy as np, pandas as pd
import r10lib as R

E3OUT = "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses/out/"
lines = []
for ds in ("NQL", "ES", "CL"):
    df = R.load(ds, "5m")
    hk = df.t.dt.floor("h")
    code = pd.factorize(hk)[0]
    g = df.groupby(code)
    H, Lo, C = g.high.max().values, g.low.min().values, g.close.last().values
    m = len(H); b = np.zeros(m); sh = sl = np.nan; cur = 0
    for i in range(m):
        p = i - 2
        if p >= 2:
            if H[p] > max(H[p - 2], H[p - 1]) and H[p] >= max(H[p + 1], H[p + 2]):
                sh = H[p]
            if Lo[p] < min(Lo[p - 2], Lo[p - 1]) and Lo[p] <= min(Lo[p + 1], Lo[p + 2]):
                sl = Lo[p]
        if np.isfinite(sh) and C[i] > sh:
            cur = 1
        elif np.isfinite(sl) and C[i] < sl:
            cur = -1
        b[i] = cur
    mine = np.where(code >= 1, b[np.maximum(code - 1, 0)], 0.0)
    same_hour = b[code]                      # what a LOOKAHEAD (current, incomplete hour) version would give
    e3 = pickle.load(open(E3OUT + f"cache_{ds}_5m.pkl", "rb"))["df"].htf_bias.values
    assert len(e3) == len(mine)
    lines.append(f"{ds} 5m: bars {len(mine)}; mismatches vs E3 htf_bias = {(mine != e3).sum()}; "
                 f"E3 equals the lookahead (same-hour) version on {np.mean(e3 == same_hour):.3f} of bars "
                 f"(mine vs lookahead {np.mean(mine == same_hour):.3f})")
    print(lines[-1], flush=True)
open(R.OUT + "r10_htf5m.txt", "w").write("\n".join(lines))
