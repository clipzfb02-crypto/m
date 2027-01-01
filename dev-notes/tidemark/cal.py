import pandas as pd,numpy as np,sys
from scipy.stats import norm
from scipy.optimize import minimize
sys.path.insert(0,'.')
from load import L
D="/home/user/m/apex/validation/data/"
def prep(d):
    d=d[["open","high","low","close","volume"]].astype(float).copy()
    m=(d.index.hour*60+d.index.minute-18*60)%1440
    d["m"]=m; d["slot"]=m//30; d["sess"]=(d.index.tz_localize(None)+pd.Timedelta(hours=6)).normalize()
    return d[d.slot<46]
def rd(f):
    d=pd.read_csv(f); d.index=pd.DatetimeIndex(pd.to_datetime(d.time,unit="ms",utc=True)).tz_convert("America/New_York"); return prep(d)
def sess(d):
    d=d.copy(); d["pk"]=0.0
    g=d.groupby(["sess","slot"]).agg(o=("open","first"),h=("high","max"),l=("low","min"),c=("close","last")).reset_index()
    g["v"]=np.log(g.h/g.l)**2/(4*np.log(2))
    pv=g.pivot(index="sess",columns="slot",values="v"); pc=g.groupby("sess").c.last(); po=g.groupby("sess").o.first()
    gap=np.log(po/pc.shift())**2
    day=d.groupby("sess").agg(h=("high","max"),l=("low","min"),o=("open","first"),c=("close","last"))
    day["dv"]=np.log(day.h/day.l)**2/(4*np.log(2))+gap
    rc=d[d.m<22*60].groupby("sess").close.last(); day["c16"]=rc
    return pv,day
if __name__=="__main__":
    A=rd(D+"NQL_5m.csv.gz"); B=rd(D+"NQ_5m.csv.gz"); Y=L("NQF_5m.json"); Y=prep(Y)
    import pickle; pickle.dump((A,B,Y),open("abc.pkl","wb"))
    vx=pd.read_csv(S+"/flow/raw/VXN.csv") if False else pd.read_csv("../flow/raw/VXN.csv"); vx.index=pd.to_datetime(vx.DATE); x=vx.CLOSE; y=L("VXN_1d.json"); y.index=pd.DatetimeIndex(y.index.date); x=pd.concat([x,y.close[y.index>x.index[-1]]])
    x.to_csv("vxn.csv")
    res={}
    for n,d in (("A",A),("B",B),("Y",Y)):
        pv,day=sess(d); good=pv.iloc[:,:44].notna().sum(axis=1)>=44; print(n,len(pv),good.sum(),pv.index[0],pv.index[-1])
        V=pv.iloc[:,:44].sum(axis=1)[good]
        ld=np.log(day.dv); f=pd.DataFrame({"d1":ld.shift(1),"d5":np.log(day.dv.rolling(5,min_periods=3).mean()).shift(1),"d22":np.log(day.dv.rolling(22,min_periods=10).mean()).shift(1)})
        iv=pd.Series([x[x.index<s].iloc[-1] for s in f.index],index=f.index); f["iv"]=np.log((iv/100)**2/252); f["y"]=np.log(V); res[n]=(pv,day,f.dropna())
    f=res["A"][2]; X=np.c_[np.ones(len(f)),f[["d1","d5","d22","iv"]]]; b=np.linalg.lstsq(X,f.y,rcond=None)[0]; r=f.y-X@b; print("HARIV",b.round(3),"R2",1-r.var()/f.y.var(),"sd",r.std())
    X3=np.c_[np.ones(len(f)),f[["d1","d5","d22"]]]; b3=np.linalg.lstsq(X3,f.y,rcond=None)[0]; print("HAR",b3.round(3),1-(f.y-X3@b3).var()/f.y.var())
    Xi=np.c_[np.ones(len(f)),f[["iv"]]]; bi=np.linalg.lstsq(Xi,f.y,rcond=None)[0]; print("IV",bi.round(3),1-(f.y-Xi@bi).var()/f.y.var())
    for n in "BY":
        g=res[n][2]; 
        for nm,bb,cols in(("HARIV",b,["d1","d5","d22","iv"]),("HAR",b3,["d1","d5","d22"]),("IV",bi,["iv"])):
            e=g.y-np.c_[np.ones(len(g)),g[cols]]@bb; print(n,nm,len(g),"bias",round(e.mean(),3),"sd",round(e.std(),3),"R2",round(1-(e**2).mean()/g.y.var(),3))
    pv=res["A"][0]; sh=pv.iloc[:,:44].div(pv.iloc[:,:44].sum(axis=1),axis=0).dropna(); w=sh.mean(); w/=w.sum(); print("slots",(w*1000).round(1).tolist()); w.to_csv("w.csv")
    print("median(V16/EM^2 iv)",np.exp((f.y-f.iv).median()), "mean", np.exp(f.y-f.iv).mean(),"share after 16:00", (pv[[44,45]].sum(axis=1)/pv.iloc[:,:44].sum(axis=1)).mean())
    pickle.dump((b,b3,bi,w),open("par.pkl","wb")); pickle.dump(res,open("res.pkl","wb"))
