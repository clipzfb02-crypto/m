import sys,os; W=sys.argv[1]; s=sys.argv[2]; sys.path.insert(0,W); import orb,numpy as np,pandas as pd; orb.D=W
b=orb.load(s); n={"nsxusd":"HNQ","spxusd":"HES"}[s]; i=b.index.tz_convert("America/New_York"); m=i.hour*60+i.minute; w=i.dayofweek
b=b[~((w==5)|((w==4)&(m>=1020))|((w==6)&(m<1080))|((m>=1020)&(m<1080)))]
for c in b: b[c]=(b[c]/.25).round()*.25
b["high"]=b.max(axis=1); b["low"]=b.min(axis=1); b["volume"]=100.; b["time"]=b.index.as_unit("ms").asi8; b=b[["time","open","high","low","close","volume"]]
for y in(2012,2014,2016,2018,2020,2022):
    e=int(np.searchsorted(b.time.values,pd.Timestamp(f"{y}-01-01",tz="UTC").value//10**6)); f=int(np.searchsorted(b.time.values,pd.Timestamp(f"{y+1}-01-01",tz="UTC").value//10**6)); x=b.iloc[max(e-2000,0):f]; x.to_csv(f"{W}/{n}{y}_5m.csv",index=False); print(n,y,len(x))
    open(f"{W}/jobs_{n}{y}","w").write("".join(f"{n}{y}_5m {k*5000} {n[1:]}_{y}_{k:02d}\n" for k in range(len(x)//5000+1) if len(x)-k*5000>2300))
