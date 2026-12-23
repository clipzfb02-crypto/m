import sys,glob; P="/home/user/m/apex/APEX_TESTS/phase6"; sys.path[:0]=[P+"/rt",P+"/vpd",P+"/ref"]; Z=sys.argv[1]
import rt_dol as D, vpd as V, numpy as np, pandas as pd
F="dolSide dolPx dolTop dolBot dolTKind dolTPPrior dolTFormT dolTSrc dolTSt dolWhy dsShown sStr trState protH protL leadSide volPct terc shockAge sessIn atr14 q10H q50H q90H emH class8 class9 tgtUp tgtDn pPriorUp pPriorDn".split()
def one(p,raw):
    d=D.DolRun(V.load_run(p)); r=d.run; n=r.n; a=D.holds_r142(d); x=pd.DataFrame({k:np.asarray(r.ohlc[k]) for k in("time","open","high","low","close")})
    for k in F: x[k]=r.f(k)
    t=a["t"]; m=np.zeros(n,bool); m[t]=True; x["dol"]=np.nan; x["dolside"]=0.; x.loc[m,"dol"]=a["P"][t]; x.loc[m,"dolside"]=a["side"][t]; hs=r.f("hStartB"); x["dol_new"]=np.where(m,hs==np.arange(n),False); x["dol_age"]=np.where(m,np.arange(n)-hs,np.nan)
    k=n-2000; x=x.iloc[2000:]; tm=x.time.values.astype(np.int64); assert np.all(np.diff(tm)>0); return x
def full(ps): 
    x=pd.concat([one(p,0) for p in ps],ignore_index=True); x["time"]=x.time.astype(np.int64); assert (x.time.diff().dropna()>0).all()
    i=pd.to_datetime(x.time,unit="ms",utc=True).dt.tz_convert("America/New_York"); x["ny"]=i.dt.tz_localize(None); x["min"]=i.dt.hour*60+i.dt.minute; x["dow"]=i.dt.dayofweek
    return x.drop(columns=["dolPx","dolSide"])
x=full([f"{Z}/N_{k:02d}" for k in range(42)]); print(len(x)); y=x.ny<"2025-01-01"; x[y].reset_index(drop=True).to_pickle(Z+"/lab/train.pkl"); x[~y].reset_index(drop=True).to_pickle(Z+"/hold/nq2025.pkl"); print("train",y.sum(),"hold",(~y).sum())
for s in("NQ","ES"): q=full([f"{Z}/X{s}_{k:02d}" for k in range(3)]); q.to_pickle(f"{Z}/hold/{s.lower()}2026.pkl"); print(s,len(q),q.ny.iloc[0],q.ny.iloc[-1])
