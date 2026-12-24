import sys; L=sys.argv[1]; sys.path.insert(0,L); import orb,pandas as pd,numpy as np
for f in("qx","nf"):
    x=pd.read_pickle(f"{L}/../hold/{f}.pkl"); b=x.set_index(pd.to_datetime(x.time,unit="ms",utc=True))[["open","high","low","close"]]; b.index=b.index.as_unit("ns")
    for k in(1,3): t=orb.orb(b,1.0,k); print(f,f"T{k}",len(t),"win",round((t.pts>0).mean(),3),"net R",round(t.R.mean(),3),"pts",round(t.pts.mean(),2))
