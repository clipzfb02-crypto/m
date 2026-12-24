"""R10: registered run (out/) vs roll-cleaned run (out/rollclean/) for the R1/R2 headline numbers."""
import json, os, sys
import numpy as np
import e4lib as E
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
fams = sys.argv[1:] or ["1h", "5m"]
L = []
def P(s): L.append(s); print(s)
for fam in fams:
    a = json.load(open(f"{BASE}/r1_{fam}.json")); b = json.load(open(f"{BASE}/rollclean/r1_{fam}.json"))
    for key in ("Y", "Ya"):
        pa = E.holm([r[f"p_{key}"] for r in a if not r["null"] and r["cls"] == "hysA"])
        pb = E.holm([r[f"p_{key}"] for r in b if not r["null"] and r["cls"] == "hysA"])
        ia = iter(pa); ib = iter(pb)
        for ra, rb in zip(a, b):
            if ra["null"] or ra["cls"] != "hysA":
                continue
            ha, hb = next(ia), next(ib)
            P(f"R1 {fam} H={ra['H']} {ra['defn']:5s} hysA R2({key}) registered {ra[f'R2_{key}']:+.3f} [{ra[f'R2_{key}_lo']:+.3f},{ra[f'R2_{key}_hi']:+.3f}] Holm {ha:.3g} "
              f"| roll-cleaned {rb[f'R2_{key}']:+.3f} [{rb[f'R2_{key}_lo']:+.3f},{rb[f'R2_{key}_hi']:+.3f}] Holm {hb:.3g} | n_oos {ra['n_oos']}->{rb['n_oos']}")
    a = json.load(open(f"{BASE}/r2_{fam}.json")); b = json.load(open(f"{BASE}/rollclean/r2_{fam}.json"))
    for ra, rb in zip(a, b):
        for k in ("P1_vs_P0", "P2_vs_P0", "P2_vs_P1", "P1_vs_P3", "P5_vs_P3"):
            ca, cb = ra["cmp"][k], rb["cmp"][k]
            P(f"R2 {fam} H={ra['H']} {k:9s} dLL% registered {ca['dLLpct']:+.2f} [{ca['lo']:+.2f},{ca['hi']:+.2f}] | roll-cleaned {cb['dLLpct']:+.2f} [{cb['lo']:+.2f},{cb['hi']:+.2f}]"
              f" ; dREL_cond {ca['dREL_cond']*1e4:+.1f} -> {cb['dREL_cond']*1e4:+.1f} e-4")
        for m in ("P0", "P1", "P3"):
            sa = ra["by_state"][m]; sb = rb["by_state"][m]
            g = lambda s, k: s[str(k)]["CITL"] if str(k) in s else s[k]["CITL"]
            P(f"   state CITL {m} registered " + "/".join(f"{100*g(sa,k):+.1f}" for k in range(3)) + " | roll-cleaned " + "/".join(f"{100*g(sb,k):+.1f}" for k in range(3)))
open(f"{BASE}/rollclean/compare.txt", "w").write("\n".join(L) + "\n")
