"""Own version of data rule 1 (hole filling), written day by day."""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/synth"; T=H+"/synth_filled"; os.makedirs(T,exist_ok=True)
for f in os.listdir(S):
    if f not in("NAS100.parquet","NQFUT.parquet") and not os.path.lexists(f"{T}/{f}"): os.symlink(os.path.realpath(f"{S}/{f}"),f"{T}/{f}")
c=["time_local","open","high","low","close"]; a=pd.read_parquet(S+"/NAS100.parquet",columns=c); b=pd.read_parquet(S+"/NQFUT.parquet",columns=c); new=[]; skip=0
for d in pd.date_range("2023-02-20","2023-07-28"):
    e=d+pd.Timedelta(days=1); x=a[(a.time_local>=d)&(a.time_local<e)].set_index("time_local"); y=b[(b.time_local>=d)&(b.time_local<e)].set_index("time_local"); j=x.index.intersection(y.index)
    if len(j)<30: skip+=len(y)>0; continue
    z=y.drop(j)+(x.close[j]-y.close[j]).median(); new.append(z.reset_index())
o=pd.concat([a]+new).sort_values("time_local"); o.to_parquet(T+"/NAS100.parquet",index=False); print("minutes added",len(o)-len(a),"days skipped",skip)
