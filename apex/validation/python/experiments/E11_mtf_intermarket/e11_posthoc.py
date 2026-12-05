"""E11 POST-HOC (not pre-registered, labelled exploratory): the DAY-DOL alignment statistic split into futures-only
and BTC-only, at pivot lengths 2, 3 and 5, to see whether the pooled positive sign is one market's."""
import json
import pandas as pd
import e11lib as E
from e11_mtf import dol_rows, delta

out = {}
for L in (2, 3, 5):
    F = pd.read_pickle(f"{E.OUT}/frames_DAY_L{L}.pkl") if L == 3 else None
    if F is None:
        import e11_mtf as M
        fr = [E.build_frame(r, "1h", M.HIER["DAY"]["rows"], s, e, L=L, R=L, block="week")[0] for r, s, e in M.HIER["DAY"]["ds"]]
        F = pd.concat(fr, ignore_index=True)
    D, _ = dol_rows(F)
    for name, sub in (("futures", D[D.rid != "BTC"]), ("BTC", D[D.rid == "BTC"])):
        out[f"L{L}_{name}"] = {s: delta(sub, s, "rest") for s in ("IS", "OOS")}
        o = out[f"L{L}_{name}"]
        print(L, name, " ".join(f"{s} {100*o[s]['est']:+.1f} [{100*o[s]['lo']:+.1f}, {100*o[s]['hi']:+.1f}] p {o[s]['p']:.3f} n {o[s]['n1']}/{o[s]['n2']}" for s in ("IS", "OOS")), flush=True)
json.dump(out, open(f"{E.OUT}/posthoc_daydol.json", "w"), indent=1)
