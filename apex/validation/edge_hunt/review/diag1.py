"""Clock, holiday, duplicate and level checks of the raw files. Prices, dates and counts only."""
import numpy as np,pandas as pd
from mydaily import D,H,cal,etf
for k,e in(("NAS100","QQQ"),("SPX500","SPY")):
    f=pd.read_parquet(f"{D}/{k}.parquet",columns=["time_local","time_utc","open","high","low","close","suspect","src"]); t=f.time_local
    print(k,"dup utc",f.time_utc.duplicated().sum(),"dup local",t.duplicated().sum(),"o/h/l/c broken",((f.high<f[["open","close"]].max(axis=1)-1e-9)|(f.low>f[["open","close"]].min(axis=1)+1e-9)).sum(),"offset hours",sorted(((t-f.time_utc).dt.total_seconds()/3600).unique()),"suspect",int(f.suspect.sum()))
    # clock: minute of the largest median range near the open, by year and for weeks when US and UK clocks differ
    m=t.dt.hour*60+t.dt.minute; rg=(f.high-f.low)/f.close; q=(m>=480)&(m<660); g=pd.DataFrame({"y":t[q].dt.year,"d":t[q].dt.normalize(),"m":m[q],"r":rg[q]})
    off=pd.Series(pd.DatetimeIndex(g.d.unique()+pd.Timedelta(hours=12)).tz_localize("America/New_York").tz_convert("Europe/London").tz_localize(None),index=g.d.unique()); gap=(off.dt.hour-12)
    g["odd"]=g.d.map(gap)!=5
    for o in(False,True): print("  peak minute, clocks",("5h apart","4h apart")[o],{int(y):f"{int(v)//60:02d}:{int(v)%60:02d}" for y,v in g[g.odd==o].groupby("y").apply(lambda z:z.groupby("m").r.median().idxmax(),include_groups=False).items()})
    b5=pd.DataFrame({"y":t.dt.year,"d":t.dt.normalize(),"m":m//15*15,"r":np.log(f.close/f.open).abs()})[(m>=480)&(m<690)]; b5["odd"]=b5.d.map(gap)!=5; pv=b5[b5.odd].groupby(["y","m"]).r.mean().unstack()*1e4; print("  clocks 4h apart, mean minute move bp per quarter hour"); print(pv.round(2).to_string())
    # daily close to close against the ETF
    c=f[(m>=570)&(m<960)].groupby(t.dt.normalize()).close.last(); a=c.pct_change(); r=pd.read_parquet(f"{D}/etf_{e}.parquet",columns=["date","close"]).set_index("date").close; b=r.pct_change()
    full=cal.index[(cal.nyse_close_et=="16:00")]; j=pd.concat([a,b],axis=1,keys=["a","b"]).dropna(); j=j[j.index.isin(full)]
    print("  corr same day by year",{int(y):round(z.a.corr(z.b),4) for y,z in j.groupby(j.index.year)}); jj=j.a.corr(j.b.shift()),j.a.corr(j.b.shift(-1)); print("  corr lag/lead",np.round(jj,3))
    w=(j.a-j.b).abs().nlargest(12); print("  largest gaps",[(str(i.date()),round(100*v,2)) for i,v in w.items()])
q=pd.read_parquet(D+"/etf_QQQ.parquet"); fl=np.array([str(v) for v in q["flags"]]); print(q[~np.isin(fl,["nan","None",""])].drop(columns=["adj_high","adj_low"]).to_string())
for k in("BTC_bitstamp_1d","ETH_coinbase_1d"):
    d=pd.read_parquet(f"{D}/{k}.parquet"); g=d.date.diff().dt.days; print(k,"holes",[(str(x.date()),int(y)) for x,y in zip(d.date[g>1],g[g>1])],"zero vol",(d.volume==0).sum(),"open vs last close max",(d.open/d.close.shift()-1).abs().nlargest(4).round(4).tolist(), "same rows",(d.close==d.close.shift()).sum())
b=pd.read_parquet(D+"/BTC_bitstamp_1d.parquet").set_index("date").close; e=pd.read_parquet(D+"/ETH_coinbase_1d.parquet").set_index("date").close
