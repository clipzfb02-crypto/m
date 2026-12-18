"""R10 (re-run, 2026-12-01): B.7 table (unweighted means over the setups of a family) and the paired cost of waiting,
recomputed from out/{dev,test}_fast_balanced.csv; random-match coverage per family, split and confirmation depth from the
event pickles (A.5: M = 10 valid matches per traded event)."""
import numpy as np
import pandas as pd

from r10_common import FAMS, OUT, SET

for sp in ("test", "dev"):
    x = pd.read_csv(f"{OUT}/{sp}_fast_balanced.csv")
    x = x[x.setup.isin(SET)]
    for fam in FAMS:
        g = x[x.fam == fam]
        m = lambda c: g[c].astype(float).mean()   # noqa: E731
        print(f"B.7 {sp} {fam} (n cells {len(g)}): confirmed {m('conf0'):.2f}/{m('conf1'):.2f}/{m('conf2'):.2f} | hit "
              f"{m('hit0'):.3f}/{m('hit1'):.3f} | perTrade {m('perTrade0'):+.3f}/{m('perTrade1'):+.3f}/{m('perTrade2'):+.3f} | perSig "
              f"{m('perSig0'):+.3f}/{m('perSig1'):+.3f}/{m('perSig2'):+.3f} | edge {m('edge0'):+.3f}/{m('edge1'):+.3f}/{m('edge2'):+.3f} | "
              f"wait {m('wait'):+.3f} (CI<0 {int((g.wait_hi < 0).sum())}/{len(g)}) | FAST on confirmed {m('fast_on_confirmed'):+.3f}, "
              f"on rejected {m('fast_on_rejected'):+.3f} | max |perTrade1-perTrade0| {np.nanmax(np.abs(g.perTrade1 - g.perTrade0)):.2f}")
for k in (1, 2):
    v = f"k{k}_S_24"
    for fam, dss in FAMS.items():
        for suf, sp in (("", "dev"), ("_TEST", "test")):
            tot = lt = zero = 0
            for ds in dss:
                e = pd.read_pickle(f"{OUT}/events_{ds}{suf}.pkl")
                tr = e[(e[f"st_{v}"] == 0) & e.setup_name.isin(SET)]
                tot += len(tr); lt += int((tr[f"rcnt_{v}"] < 10).sum()); zero += int((tr[f"rcnt_{v}"] == 0).sum())
            print(f"coverage {v} {fam} {sp}: traded {tot}, < 10 matches {lt / tot:.1%}, none {zero}")
