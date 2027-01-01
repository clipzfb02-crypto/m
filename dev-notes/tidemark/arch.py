import pandas as pd,numpy as np,pickle
from scipy.stats import norm
from scipy.optimize import minimize
from cal import *
T=pickle.load(open("T.pkl","rb")); res=pickle.load(open("res.pkl","rb")); w=pickle.load(open("par.pkl","rb"))[3].values; cw=np.r_[0,np.cumsum(w)]
lag=lambda ix,x,n=2: np.array([np.log((x[x.index<s].iloc[-n]/100)**2/252) for s in ix])
xn=pd.read_csv("vxn.csv",index_col=0,parse_dates=True).iloc[:,0]; v=pd.read_csv("../flow/raw/VIX.csv"); v.index=pd.to_datetime(v.DATE); xv=v.CLOSE
NQ=[.6035,.1347,.3158,.1055,.5546]; ES=[1.6319,.1241,.1796,-.0246,.9842]
def build(pv,day,d,t,x,b):
    ld=np.log(day.dv); f=pd.DataFrame({"d1":ld.shift(1),"d5":np.log(day.dv.rolling(5,min_periods=3).mean()).shift(1),"d22":np.log(day.dv.rolling(22,min_periods=10).mean()).shift(1)}).replace([np.inf,-np.inf],np.nan).dropna()
    f["iv"]=lag(f.index,x); V=pd.Series(np.exp(np.c_[np.ones(len(f)),f]@np.array(b)),index=f.index)
    if t is None:
        out=[]
        for s,g in d.groupby("sess"):
            if s not in V.index: continue
            g=g[g.m<1320]
            if len(g)<250: continue
            pk=pv.loc[s].values[:44]; h,l,c,m=g.high.values,g.low.values,g.close.values,g.m.values+5
            for q in range(1,44):
                i=np.searchsorted(m,q*30)
                if i>=len(m)-1 or m[i]!=q*30: continue
                out.append((s,q,np.nansum(pk[:q]),cw[q],1-cw[q],np.log(h[i+1:].max()/c[i]),-np.log(l[i+1:].min()/c[i])))
        t=pd.DataFrame(out,columns="s q R E rem fh fl".split())
    t=t[t.s.isin(V.index)].copy(); t["V"]=V.reindex(t.s).values
    P=np.nan_to_num(pv.reindex(t.s).values[:,:44]); q=t.q.values; i=np.arange(len(t))
    t["r1"]=P[i,q-1]+np.where(q>1,P[i,np.maximum(q-2,0)],0); t["w1"]=w[q-1]+np.where(q>1,w[np.maximum(q-2,0)],0)
    return t[(t.q>1)].reset_index(drop=True)
t=build(*res["A"][:2],None,T["A"],xn,NQ); tr=t[t.s<"2025"].reset_index(drop=True)
E=rd(D+"ES_5m.csv.gz"); ep,ed=sess(E)
TE={"NQ 2025":t[t.s>="2025"].reset_index(drop=True),"NQ 26a":build(*res["B"][:2],None,T["B"],xn,NQ),"NQ 26b":build(*res["Y"][:2],None,T["Y"],xn,NQ),"ES 2026":build(ep,ed,E,None,xv,ES)}
TE["NQ 2026"]=pd.concat([TE.pop("NQ 26a"),TE.pop("NQ 26b")],ignore_index=True)
DD=np.array([.0015,.0025,.004,.006,.01])
def vd(t): return t.V*(t.R/t.V+.5)/(t.E+.5)
def s0(t): return .95*np.sqrt(vd(t)*t.rem)
def s1(t,g,rho,lam):
    x=vd(t); r=np.clip(t.r1/(x*t.w1),0,12)-1; q=t.q.values; add=np.zeros(len(t))
    for j in range(44): k=q+j; add+=np.where(k<44,w[np.minimum(k,43)]*rho**j,0)
    return lam*np.sqrt(x*np.maximum(t.rem+g*r*add,.1*t.rem))
N=lambda k:2*(1-norm.cdf(k))
def ev(t,s,F):
    p=np.clip(np.concatenate([F(d/s) for d in DD for _ in (0,1)]),.003,.997); y=np.concatenate([(a>=d).astype(float) for d in DD for a in (t.fh,t.fl)]); day=np.tile(t.s.values,10); return p,y,day
def ll(p,y): return -(y*np.log(p)+(1-y)*np.log(1-p))
f0=minimize(lambda z:ll(*ev(tr,z[0]*s0(tr),N)[:2]).mean(),[1.],method="Nelder-Mead"); L0=f0.x[0]
best=min((minimize(lambda z:ll(*ev(tr,s1(tr,abs(z[0]),min(max(z[1],0),1),z[2]),N)[:2]).mean(),[g,r,.95],method="Nelder-Mead",options=dict(xatol=.003,fatol=1e-6)) for g,r in((.2,.5),(.5,.9))),key=lambda o:o.fun)
g,rho,lam=abs(best.x[0]),min(max(best.x[1],0),1),best.x[2]; print("fitted g %.3f rho %.3f lam %.3f | control scale %.3f"%(g,rho,lam,.95*L0))
def bank(t,s):
    k=np.sort(np.r_[t.fh/s,t.fl/s]); return lambda x:1-np.searchsorted(k,np.asarray(x),side="left")/len(k)
B0=bank(tr,s0(tr)); B1=bank(tr,s1(tr,g,rho,lam))
M={"base":lambda t:ev(t,s0(t),N),"control":lambda t:ev(t,L0*s0(t),N),"M1 hour":lambda t:ev(t,s1(t,g,rho,lam),N),"M2 bank":lambda t:ev(t,s0(t),B0),"M3 both":lambda t:ev(t,s1(t,g,rho,lam),B1)}
acc={m:[] for m in M}
def rel(p,y): 
    b=np.digitize(p,np.arange(.1,1,.1)); return sum(abs(p[b==i].sum()-y[b==i].sum()) for i in range(10))/len(p)*100
for n,x in {"train":tr,**TE}.items():
    print(n,"days",x.s.nunique())
    for m,fn in M.items():
        p,y,day=fn(x); br=(p-y)**2; l=ll(p,y); h=(p>=.8)&(p<.97)
        if m=="base": b0,l0=br,l
        print("  %-8s brier %.5f (%+.2f%%) logloss %.5f (%+.2f%%) gap %.2f | said %.1f touched %.1f in 80-97"%(m,br.mean(),100*(br.mean()/b0.mean()-1),l.mean(),100*(l.mean()/l0.mean()-1),rel(p,y),100*p[h].mean(),100*y[h].mean()))
        if n!="train": acc[m].append(pd.Series(b0-br).groupby(n+pd.Series(day).astype(str)).mean())
for m in list(M)[1:]: a=pd.concat(acc[m]); print(m,"unseen days",len(a),"t vs base %.2f"%(a.mean()/a.std()*len(a)**.5))
