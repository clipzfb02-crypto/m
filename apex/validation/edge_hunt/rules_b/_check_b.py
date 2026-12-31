import sys, os, time; sys.dont_write_bytecode=True
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H, H+"/../lib"]
import numpy as np, pandas as pd, importlib, edgelib as el
for t in sys.argv[1:]:
    M=importlib.import_module(t); a=time.time(); R=M.run(); s=time.time()-a
    el.check_result(R,M.META)
    d,w=R.daily,R.weights
    print("==",t,"run s",round(s,2),"daily",d.index[0].date(),d.index[-1].date(),len(d),"weights",w.index[0].date(),w.index[-1].date(),w.shape,"NaN",int(w.isna().sum().sum()))
    print("exposure e",d.filter(like="e_").iloc[:,-1].describe().round(3).to_dict())
    o=R.extras["orders"]
    for nm,per in (("D",M.META["D"]),("C",M.META["C"])):
        q=o[el.period_mask(o.entry_time,per)]; h=d.held[el.period_mask(d.index,per)]
        print(nm,"fills",len(q),"days held",int(h.sum()),"of",len(h), "gross weight mean", round(float(w[el.period_mask(w.index,per)].abs().sum(axis=1).mean()),2))
    print("fills per market",o.groupby("market").size().to_dict())
    o.to_parquet(f"{H}/../match/b_{t}.parquet"); w.to_parquet(f"{H}/../match/b_{t}_weights.parquet")
    a=time.time(); print("lookahead failures",el.lookahead_check(M,50),round(time.time()-a,1),"s")
