import pandas as pd,numpy as np,pickle
from scipy.stats import norm
from cal import *
A,B,Y=pickle.load(open("abc.pkl","rb")); res=pickle.load(open("res.pkl","rb")); b,b3,bi,w=pickle.load(open("par.pkl","rb")); w=w.values; cw=np.r_[0,np.cumsum(w)]
def rows(d,n):
    pv,day,f=res[n]; V=np.exp(np.c_[np.ones(len(f)),f[["d1","d5","d22","iv"]]]@b); V=pd.Series(V,index=f.index); out=[]
    for s,g in d.groupby("sess"):
        if s not in V.index: continue
        g=g[g.m<1320]
        if len(g)<250: continue
        pk=pv.loc[s].values[:44]; h=g.high.values;l=g.low.values;c=g.close.values;m=g.m.values+5
        for q in range(1,44):
            i=np.searchsorted(m,q*30); 
            if i>=len(m)-1 or m[i]!=q*30: continue
            fh=np.log(h[i+1:].max()/c[i]); fl=-np.log(l[i+1:].min()/c[i]); out.append((s,q,V[s],np.nansum(pk[:q]),cw[q],1-cw[q],np.nansum(pk[q:]),fh,fl))
    return pd.DataFrame(out,columns="s q V R E rem act fh fl".split())
T={n:rows(d,n) for n,d in (("A",A),("B",B),("Y",Y))}; pickle.dump(T,open("T.pkl","wb")); print({k:len(v) for k,v in T.items()})
def S(t,k,lam): return lam*np.sqrt(t.V*t.rem*(t.R/t.V+k)/(t.E+k)) if k<1e6 else lam*np.sqrt(t.V*t.rem)
K=np.array([.1,.2,.3,.5,.75,1,1.5,2]); P=2*(1-norm.cdf(K))
def loss(t,k,lam):
    s=S(t,k,lam); L=0;n=0
    for a in (t.fh,t.fl):
        for d in (.0015,.003,.006,.01):
            p=np.clip(2*(1-norm.cdf(d/s)),.005,.995); y=(a>=d); L+=-(y*np.log(p)+(1-y)*np.log(1-p)).sum(); n+=len(p)
    return L/n
best=[]
for k in (.02,.05,.1,.2,.3,.5,1,1e9):
    r=[(loss(T["A"],k,l),l) for l in np.arange(.8,1.4,.05)]; x=min(r); best.append((x[0],k,x[1])); print(k,"A",round(x[0],5),round(x[1],2),"B",round(loss(T["B"],k,x[1]),5),"Y",round(loss(T["Y"],k,x[1]),5))
x=min(best); k,lam=x[1],x[2]
for n in "ABY":
    t=T[n]; s=S(t,k,lam); print(n,"pred",(P*100).round(1)); print("  touch",[round(50*((t.fh>=j*s).mean()+(t.fl>=j*s).mean()),1) for j in K])
    for lo,hi in((0,6),(6,20),(20,31),(31,37),(37,44)): z=(t.q>lo)&(t.q<=hi); print("   slot",lo,hi,[round(50*((t.fh[z]>=j*s[z]).mean()+(t.fl[z]>=j*s[z]).mean()),1) for j in K])
