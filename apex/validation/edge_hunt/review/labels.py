"""Every branch of the label rule on made-up gate results, against my own reading of section 5."""
import sys,os,itertools,copy
E=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,E+"/lib")
import edgelib as el, numpy as np
from statsmodels.stats.multitest import multipletests
R=np.random.default_rng(3); bad=0; seen={}
for _ in range(20000):
    evs=[];n=R.integers(1,15)
    for i in range(n):
        g={f"{k}_x":bool(R.random()<.93) for k in "123456"}; g["5_y"]=None
        g.update({"7_net_mean_L":bool(R.random()<.9),"7_alpha_L":bool(R.random()<.9),"7_net_mean_Lstar":bool(R.random()<.9),"7_alpha_Lstar":bool(R.random()<.9),"7_p_Lstar_holm":True})
        lk=all(g[f"{k}_x"] for k in"12456") and R.random()<.95
        evs.append(dict(id=f"q{i}",gates=g,to_lock=lk,ceiling=str(R.choice(["CANDIDATE","REPLICATED","PROVEN"])),p_lstar_raw=float(R.random()**4*.2),lock_opened=True,lstar_empty=False))
    use=[e for e in evs if e["to_lock"] and e["ceiling"]!="CANDIDATE"]; adj=dict(zip([e["id"] for e in use],multipletests([e["p_lstar_raw"] for e in use],method="holm")[1])) if use else {}
    for e in el.apply_lock(copy.deepcopy(evs)):
        g=e["gates"]; pos=all(g[k] for k in g if k.startswith(("7_net","7_alpha")))
        want="FAIL" if not e["to_lock"] or not pos else e["ceiling"] if e["ceiling"]!="CANDIDATE" and g["3_x"] and adj[e["id"]]<.05 else "CANDIDATE"
        bad+=want!=e["label"] or e["k"]!=len(use); seen[want]=seen.get(want,0)+1
print("label cases",seen,"wrong",bad)
