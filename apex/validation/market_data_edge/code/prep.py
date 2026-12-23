import pandas as pd,numpy as np; W=__import__("sys").argv[1]
q=pd.read_csv(W+"/raw/qqq1m.csv"); n=pd.read_csv(W+"/raw/nq5.csv"); n["time"]=n.time.astype("int64"); n=n[n.time%300000==0].drop_duplicates("time")
def ny(t): return pd.to_datetime(t,unit="ms",utc=True).dt.tz_convert("America/New_York")
def cme(d):
    i=ny(d.time); m=i.dt.hour*60+i.dt.minute; w=i.dt.weekday; return d[~((w==5)|((w==4)&(m>=1020))|((w==6)&(m<1080))|((m>=1020)&(m<1080)))]
q["t5"]=(q.time//300000*300000).astype("int64"); g=q.groupby("t5"); f=g.agg(open=("open","first"),high=("high","max"),low=("low","min"),close=("close","last"),volume=("volume","sum"),taker=("takerbuy","sum")).reset_index().rename(columns={"t5":"time"})
m=f.merge(n[["time","close"]],on="time",suffixes=("","_nq")); r=(m.close_nq/m.close); K=round(float(r.median()),3); print("ratio",K,r.quantile([.01,.5,.99]).round(3).tolist(),"5m return corr",round(np.corrcoef(np.log(m.close).diff().fillna(0),np.log(m.close_nq).diff().fillna(0))[0,1],3))
f=cme(f); f=f[f.time>=pd.Timestamp("2026-05-19",tz="UTC").value//10**6]
for c in("open","high","low","close"): f[c]=(f[c]*K/.25).round()*.25
f["high"]=f[["open","high","close"]].max(axis=1); f["low"]=f[["open","low","close"]].min(axis=1)
n=cme(n); print("nq vol0",(n.volume==0).mean().round(3)); C=["time","open","high","low","close","volume"]
f[C].to_csv(W+"/QX_5m.csv",index=False); n[C].to_csv(W+"/NF_5m.csv",index=False); print("QX",len(f),"NF",len(n)); print((n.time.diff()/3e5).value_counts().head(8).to_dict())
# how good is the estimated delta against the true taker delta
q["est"]=np.sign(q.close-q.open)*q.volume; q["tru"]=2*q.takerbuy-q.volume; e=q[q.time>=1780272000000].groupby("t5").agg(e=("est","sum"),t=("tru","sum"),v=("volume","sum")); e=e[e.v>0]; print("est vs true delta/volume corr",round(np.corrcoef(e.e/e.v,e.t/e.v)[0,1],3),"same sign",round(float((np.sign(e.e)==np.sign(e.t)).mean()),3))
