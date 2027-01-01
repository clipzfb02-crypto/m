from cal import *
import pickle
res=pickle.load(open("res.pkl","rb")); w=pickle.load(open("par.pkl","rb"))[3]
def lag2(f,x): return np.array([np.log((x[x.index<s].iloc[-2]/100)**2/252) for s in f.index])
x=pd.read_csv("vxn.csv",index_col=0,parse_dates=True).iloc[:,0]
C=["d1","d5","d22","iv"]
F={n:res[n][2].assign(iv=lag2(res[n][2],x)) for n in "ABY"}
def fit(f,c): return np.linalg.lstsq(np.c_[np.ones(len(f)),f[c]],f.y,rcond=None)[0]
b=fit(F["A"],C); print("NQ VXN lag2",b.round(4).tolist())
for n in "ABY": e=F[n].y-np.c_[np.ones(len(F[n])),F[n][C]]@b; print(n,"bias",round(e.mean(),3),"sd",round(e.std(),3))
def daily(f,ivf):
    d=pd.read_csv(f); d.index=(pd.DatetimeIndex(pd.to_datetime(d.time,unit="ms",utc=True)).tz_convert("America/New_York").tz_localize(None)+pd.Timedelta(hours=6)).normalize()
    d["dv"]=np.log(d.high/d.low)**2/(4*np.log(2))+np.log(d.open/d.close.shift())**2
    v=pd.read_csv(ivf); v.index=pd.to_datetime(v.DATE); l=np.log(d.dv)
    f=pd.DataFrame({"d1":l.shift(),"d5":np.log(d.dv.rolling(5).mean()).shift(),"d22":np.log(d.dv.rolling(22).mean()).shift(),"y":l-np.log(1.14)}).replace([np.inf,-np.inf],np.nan).dropna(); return f.assign(iv=lag2(f,v.CLOSE))
e=daily("../flow/raw/es1d.csv","../flow/raw/VIX.csv"); q=daily("../flow/raw/nq1d.csv","../flow/raw/VXN.csv")
print("ES VIX lag2",fit(e,C).round(4).tolist()); print("NQ daily lag2",fit(q,C).round(4).tolist())
p=pd.concat([e,q]); c=["d1","d5","d22"]; y=p.y-p.d22; X=np.c_[np.ones(len(p)),p[["d1","d5"]].sub(p.d22,axis=0)]; print("no-iv homog",np.linalg.lstsq(X,y,rcond=None)[0].round(4).tolist())
g=res["A"][0]; sh=g.div(g.iloc[:,:44].sum(axis=1),axis=0)[g.iloc[:,:44].notna().all(axis=1)].mean(); print("46 slots",(sh*1000).round(1).tolist())
