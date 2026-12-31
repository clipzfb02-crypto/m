"""Invented prices from 2023 on, joined to the open files. No real price after 2022 is used."""
import os,numpy as np,pandas as pd
from mydaily import H,cal
O=os.path.join(H,"../split/open"); S=H+"/synth"; os.makedirs(S,exist_ok=True); R=np.random.default_rng(77)
td=cal.index[(cal.nyse_status!="closed")&(cal.index>="2023")&(cal.index<="2026-12-30")]
for f in os.listdir(O):
    k=f.split(".")[0]; p=f"{S}/{f}"
    if os.path.lexists(p): os.remove(p)
    if k.startswith("etf_"):
        d=pd.read_parquet(f"{O}/{f}"); l=d.iloc[-1]; n=len(td); sig=d.close.pct_change().tail(500).std()
        r=R.standard_t(4,n)*sig/1.4+.0004; 
        if k in("etf_SPY","etf_QQQ"): r[1:]-=.15*r[:-1]           # some reversal, so that not every test fails
        c=l.close*np.cumprod(1+r); pc=np.r_[l.close,c[:-1]]; o=pc*(1+R.normal(0,sig/2,n)); hi=np.maximum(o,c)*(1+abs(R.normal(0,sig/2,n))); lo=np.minimum(o,c)*(1-abs(R.normal(0,sig/2,n))); q=l.adj_close/l.close
        x=pd.DataFrame({"date":td.as_unit("us"),"open":o,"high":hi,"low":lo,"close":c,"adj_open":o*q,"adj_high":hi*q,"adj_low":lo*q,"adj_close":c*q,"dividend":0.}); x["flags"]=None; pd.concat([d.astype({"flags":object}),x]).astype({"flags":str}).to_parquet(p,index=False)
    elif k=="BILL":
        d=pd.read_parquet(f"{O}/{f}"); x=pd.DataFrame({"date":td.as_unit("us"),"dtb3_bond_equiv_pct":4+np.cumsum(R.normal(0,.03,len(td)))}); pd.concat([d,x]).to_parquet(p,index=False)
    elif k.endswith("_1d"):
        d=pd.read_parquet(f"{O}/{f}"); t=pd.date_range("2023-01-01","2026-12-30",unit="us"); c=d.close.iloc[-1]*np.cumprod(1+R.standard_t(4,len(t))*.02+.001); o=np.r_[d.close.iloc[-1],c[:-1]]; pd.concat([d,pd.DataFrame({"date":t,"open":o,"high":np.maximum(o,c),"low":np.minimum(o,c),"close":c,"volume":1.})]).to_parquet(p,index=False)
    elif k.endswith("_1h"):
        d=pd.read_parquet(f"{O}/{f}"); t=pd.date_range("2023-01-01","2026-12-31",freq="h",unit="us"); pd.concat([d,pd.DataFrame({"time_utc":t,"interest_1h":R.normal(1e-5,2e-5,len(t))})]).to_parquet(p,index=False)
    elif k!="NAS100": os.symlink(os.path.realpath(f"{O}/{f}"),p)
d=pd.read_parquet(f"{O}/NAS100.parquet"); days=td[td<="2026-11-13"]; m=np.arange(500,1000); n=len(days)
t=(days.to_numpy().astype("datetime64[m]")[:,None]+m).ravel(); r=R.standard_t(4,(n,len(m)))*.0003; r+=np.cumsum(R.normal(0,2e-6,(n,len(m))),1)
c=np.round(d.close.iloc[-1]*np.exp(np.cumsum(r.ravel())),1); o=np.r_[d.close.iloc[-1],c[:-1]]; h=np.maximum(o,c)+.5; l=np.minimum(o,c)-.5
tl=pd.DatetimeIndex(t).as_unit("us"); tu=tl.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
x=pd.DataFrame({"time_utc":tu,"time_local":tl,"open":o,"high":h,"low":l,"close":c,"suspect":0,"src":"new"})
dn=np.repeat(np.arange(n),len(m)); mm=np.tile(m,n); shift=np.repeat(R.uniform(2000,3500,n),len(m)); noise=np.round(R.normal(0,1,len(x)),2)
fut=x.copy(); 
for q in("open","high","low","close"): fut[q]=fut[q]+shift+noise
fut["volume"]=R.integers(1,900,len(x)); fut["src"]="fut"; fut[fut.time_local<"2025-12-11"].to_parquet(S+"/NQFUT.parquet",index=False)
hole=np.asarray((days>="2023-02-20")&(days<="2023-07-28")); kind=R.integers(0,4,n); drop=np.zeros(len(x),bool)
hd=hole[dn]; kd=kind[dn]; drop|=hd&(kd==0); drop|=hd&(kd==1)&(mm>=600); drop|=hd&(kd==2)&~((mm>=700)&(mm<720)); y=x[~drop]      # full hole, hole after 10:00, only 20 shared minutes, complete day
pd.concat([d,y]).to_parquet(S+"/NAS100.parquet",index=False); print("hole days",hole.sum(),"kinds",np.bincount(kind[hole]))
