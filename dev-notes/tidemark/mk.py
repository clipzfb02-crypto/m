from cal import *
import pickle
Y=L("NQF_5m.json"); M=L("NQF_1m.json"); A=pd.read_csv(D+"NQL_5m.csv.gz")
def w(d,n):
    d=d.copy(); d=d[["open","high","low","close","volume"]]; d=d[(d.index.hour!=17)]; d.insert(0,"time",d.index.tz_convert("UTC").as_unit("ms").astype("int64")); d.to_csv(n,index=False); print(n,len(d))
w(Y,"y5.csv"); w(M,"y1.csv"); w(Y.resample("15min").agg({"open":"first","high":"max","low":"min","close":"last","volume":"sum"}).dropna(),"y15.csv")
o=Y.copy(); o=o[["open","high","low","close","volume"]]; o.index=o.index+pd.Timedelta(hours=6); q=o.tz_localize(None).resample("240min").agg({"open":"first","high":"max","low":"min","close":"last","volume":"sum"}).dropna(); q.index=(q.index-pd.Timedelta(hours=6)).tz_localize("America/New_York"); w(q,"y240.csv")
A.tail(40000).to_csv("a5.csv",index=False)
for nm,src in(("vxn",pd.read_csv("vxn.csv",index_col=0,parse_dates=True).iloc[:,0]),("vix",(lambda v:v.set_index(pd.to_datetime(v.DATE)).CLOSE)(pd.read_csv("../flow/raw/VIX.csv")))):
    r=[]
    for t,c in src[src.index>="2025-01-01"].items():
        for h in range(78):
            ts=(t+pd.Timedelta(minutes=570+5*h)).tz_localize("America/New_York"); r.append((int(ts.timestamp()*1000),c,c,c,c,1))
    for m in (5,): pd.DataFrame(r,columns="time open high low close volume".split()).to_csv(f"{nm}{m}.csv",index=False)
