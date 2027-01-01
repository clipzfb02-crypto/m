# 1 minute bars in New York time, cut in three: find (to 2017), confirm (2018-2022), last (2023 on)
import pandas as pd,numpy as np,sys
S="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/"; k=sys.argv[1]
if k in("NAS","SPX","DAX"):
    d=pd.read_parquet(S+"coord/unlocked/full/"+{"NAS":"NAS100","SPX":"SPX500","DAX":"DAX"}[k]+".parquet",columns=["time_utc","open","high","low","close"]); u=pd.DatetimeIndex(d.time_utc); d=d.iloc[:,1:]
elif k=="XAU":
    d=pd.read_parquet(S+"coord/orig/collect_intraday/pq/xauusd.parquet",columns=list("tohlc")); t=pd.DatetimeIndex(d.t); old=t<"2019-01-01"
    a=t[old].tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("UTC").tz_localize(None); b=(t[~old]+pd.Timedelta(hours=5)).tz_localize("Europe/London",ambiguous="NaT",nonexistent="NaT").tz_convert("UTC").tz_localize(None); u=a.append(b); d=d.iloc[:,1:]
else:
    d=pd.read_csv(S+"h4/long/BTC_5m.csv"); u=pd.to_datetime(d.time,unit="ms"); u=pd.DatetimeIndex(u); d=d[["open","high","low","close"]]; g=np.asarray(u>="2013-01-01"); d=d[g]; u=u[g]
d.columns=list("ohlc"); ok=np.asarray(~u.isna())&np.isfinite(d.values).all(1)&(d.values>0).all(1); d=d[ok]; u=u[ok]; z=u.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); d=d.assign(t=np.asarray(z),u=np.asarray(u)).sort_values("u").drop_duplicates("u")
bad=(d.h<d[["o","c","l"]].max(axis=1))|(d.l>d[["o","c"]].min(axis=1)); d=d[~bad]
for n,a,b,o in(("find","2010-11-15","2018-01-01",S+"hunt/find/"),("confirm","2017-10-01","2023-01-01",S+"hunt_keep/confirm/"),("last","2022-10-01","2027-01-01",S+"hunt_keep/last/")):
    import os; os.makedirs(o,exist_ok=True); q=d[(d.t>=a)&(d.t<b)]; q.to_parquet(o+k+".parquet",index=False); print(k,n,len(q),q.t.iloc[0],q.t.iloc[-1],"bad",int(bad.sum()))
