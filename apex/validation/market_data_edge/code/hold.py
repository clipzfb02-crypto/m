"""Builds flow/lab/train.pkl (2023-2025 + early 2026) and flow/hold/*.pkl (never tested before: Jun-Dec 2026) with order-flow, options and macro columns.
Every outside value is attached only from the time it was public: VIX family, yields, dollar of day d from 18:00 NY on d; GEX/DIX of day d from 06:00 NY on d+1."""
import sys,importlib.util,numpy as np,pandas as pd,os
W,Z,VAL=sys.argv[1:4]; sys.argv=["x",Z]
src=open(Z+"/build.py").read().split("x=full(")[0]; exec(src)
def day(df,h,plus=0): df=df.sort_values("date").copy(); df["av"]=(df.date+pd.Timedelta(days=plus,hours=h)).dt.tz_localize("America/New_York").astype("datetime64[ms, America/New_York]").astype("int64"); return df
def pct(s,n=252): return s.rolling(n,min_periods=120).rank(pct=True)*100
raw=W+"/raw/"; o=None
for k in("VIX","VXN","VIX9D","VIX3M","VVIX","SKEW"):
    d=pd.read_csv(raw+k+".csv"); d["date"]=pd.to_datetime(d.DATE); d=d[["date",d.columns[-2] if k not in("VVIX","SKEW") else k]].set_axis(["date",k.lower()],axis=1); o=d if o is None else o.merge(d,on="date",how="left")
o=o[o.date>="2020-01-01"].ffill(); o["vix_ts"]=o.vix/o.vix3m; o["vix_9d30"]=o.vix9d/o.vix; o["vxn_chg1"]=o.vxn.pct_change()*100; o["vxn_chg5"]=o.vxn.pct_change(5)*100
for k in("vix","vxn","skew","vvix"): o[k+"_pct"]=pct(o[k])
g=pd.read_csv(raw+"squeeze.csv"); g["date"]=pd.to_datetime(g.date); g=g[g.date>="2020-01-01"][["date","dix","gex"]]; g["gex_pct"]=pct(g.gex); g["dix_pct"]=pct(g.dix); g["gex"]/=1e9
m=None
for k in("tnx","dxy"):
    d=pd.read_csv(raw+k+".csv"); d["date"]=pd.to_datetime(d.time,unit="ms",utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize(); d=d.drop_duplicates("date")[["date","close"]].set_axis(["date",k],axis=1); m=d if m is None else m.merge(d,on="date",how="outer")
m=m.sort_values("date").ffill()
for n in(1,5,20): m[f"tnx_chg{n}"]=m.tnx.diff(n); m[f"dxy_chg{n}"]=m.dxy.pct_change(n)*100
SRC=[day(o,18),day(g,6,1),day(m,18)]
ev=pd.read_csv(VAL+"/python/kb/K5_macro_news/events/events.csv"); ev=ev[ev.kind.isin(["FOMC","CPI","NFP"])]; et=pd.to_datetime(ev.date+" "+ev.time_et).dt.tz_localize("America/New_York").astype("datetime64[ms, America/New_York]").astype("int64").values; ix=np.argsort(et); et=et[ix]; ek=ev.kind.values[ix]
def add(x,m1):
    x=x.copy(); T=x.time.values.astype("int64"); end=T+300000
    m1=m1.copy(); m1["t5"]=m1.time.astype("int64")//300000*300000; pc=m1.close.shift(1); s=np.sign(m1.close-m1.open); s=s.where(s!=0,np.sign(m1.close-pc)); m1["d"]=s.fillna(0)*m1.volume
    f=m1.groupby("t5").agg(vol=("volume","sum"),delta=("d","sum")); f=f.reindex(T); x["vol"]=f.vol.fillna(0).values; x["delta"]=f.delta.fillna(0).values
    sd=(x.ny+pd.Timedelta(hours=6)).dt.normalize(); x["dratio"]=x.delta/x.vol.where(x.vol>0)
    for n in(6,12,48): x[f"dr{n}"]=x.delta.rolling(n).sum()/x.vol.rolling(n).sum().where(lambda v:v>0)
    x["cvd_sess"]=x.delta.groupby(sd).cumsum(); vs=x.vol.groupby(sd).cumsum(); x["dr_sess"]=x.cvd_sess/vs.where(vs>0)
    x["rvol"]=x.vol/x.vol.groupby(x["min"]).transform(lambda v:v.shift(1).rolling(20,min_periods=10).mean()); p=(x.high+x.low+x.close)/3*x.vol; x["vwap"]=p.groupby(sd).cumsum()/vs.where(vs>0)
    x["_e"]=end; x=x.reset_index(drop=True)
    for d in SRC: x=pd.merge_asof(x,d.drop(columns="date").dropna(subset=["av"]).sort_values("av"),left_on="_e",right_on="av").drop(columns="av")
    j=np.searchsorted(et,end,side="left"); x["ev_next_min"]=np.where(j<len(et),(et[np.minimum(j,len(et)-1)]-end)/6e4,np.nan); x["ev_next"]=np.where(j<len(et),ek[np.minimum(j,len(et)-1)],""); j=j-1; x["ev_last_min"]=np.where(j>=0,(end-et[np.maximum(j,0)])/6e4,np.nan); x["ev_last"]=np.where(j>=0,ek[np.maximum(j,0)],"")
    return x.drop(columns="_e")
r1=lambda f:pd.read_csv(f)[["time","open","close","volume"]]


os.makedirs(W+"/hold",exist_ok=True); q1=r1(W+"/raw/qqq1m.csv"); T=pd.read_pickle(W+"/lab/train.pkl")
def keepcols(x,n): assert list(x.columns)==list(T.columns),set(x.columns)^set(T.columns); assert (x.time>T.time.iloc[-1]).all(); x.to_pickle(W+f"/hold/{n}.pkl"); print(n,len(x),x.ny.iloc[0],x.ny.iloc[-1],"new targets",int(x.dol_new.sum()),"missing",x.isna().mean().loc[lambda s:s>.03].round(2).to_dict())
nf=full([f"{W}/rec/NF_0{k}" for k in range(3)]); cut=nf.time.iloc[0]
qx=full([f"{W}/rec/QX_0{k}" for k in range(9)]); qx=qx[qx.time<cut].reset_index(drop=True)
j=add(pd.concat([qx,nf],ignore_index=True),q1); keepcols(j[j.time<cut].reset_index(drop=True),"qx"); keepcols(j[j.time>=cut].reset_index(drop=True),"nf")
