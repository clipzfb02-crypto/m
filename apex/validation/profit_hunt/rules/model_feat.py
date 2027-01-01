"""Events and causal inputs. Everything in row i is known at the end of bar i. Signed inputs are multiplied by the trade direction d."""
import os,sys; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../..")))
import numpy as np,pandas as pd,lab
KEM=dict(NAS=1.2); OTHER=dict(NAS="SPX",SPX="NAS")
def base(mkt,cut=None):
    b=lab.bars(mkt,5,cut).reset_index(drop=True); at=dict(mkt=mkt,n=(len(lab.raw(mkt)[0]) if cut is None else int(np.searchsorted(lab.raw(mkt)[0],cut))),tf=5,cut=cut); b.attrs=at
    m=b.m.values; rth=(m>=570)&(m<960); day=b.day.values
    R=b[rth].groupby("day").agg(ro=("o","first"),rh=("h","max"),rl=("l","min"),rc=("c","last"),e0=("e","first"),e1=("e","last"),nb=("o","size")); R=R[R.nb>=30]
    V=lab.vix(); vi=pd.Series(V.values,index=V.index.values.astype("M8[D]"))
    D=pd.DataFrame(index=np.unique(day)); dd=D.index.values.astype("M8[D]"); k=np.searchsorted(R.index.values.astype("M8[D]"),dd)-1     # last finished day BEFORE this day
    vk=np.searchsorted(vi.index.values.astype("M8[D]"),dd)-1
    g=lambda a,j: np.where(j>=0,a[np.maximum(j,0)],np.nan)
    for c in("ro","rh","rl","rc","e1"): D["p"+c]=g(R[c].values.astype(float),k)
    D["vix"]=g(vi.values,vk); D["vix5"]=np.log(D.vix/g(vi.values,vk-5))
    D["em"]=D.prc*D.vix/100/np.sqrt(252)*KEM.get(mkt,1.0); emr=D.em/D.prc
    for q in(1,5,20,60): D[f"tr{q}"]=np.log(D.prc/g(R.rc.values,k-q))/emr/np.sqrt(q)
    lr=np.log(R.rc).diff(); D["rv"]=g(lr.rolling(10).std().values,k)/emr
    D["rng1"]=(D.prh-D.prl)/D.em; D["pos1"]=(D.prc-D.prl)/(D.prh-D.prl)-.5
    D["hi20"]=(D.prc-g(R.rh.rolling(20).max().values,k))/D.em; D["lo20"]=(D.prc-g(R.rl.rolling(20).min().values,k))/D.em
    J=D.loc[day]; 
    for c in D: b[c]=J[c].values
    on=(m>=1080)|(m<570); b["_h"]=np.where(on,b.h,np.nan); b["_l"]=np.where(on,b.l,np.nan); G=b.groupby("day")
    b["onh"]=G._h.cummax(); b["onl"]=G._l.cummin(); b[["onh","onl"]]=G[["onh","onl"]].ffill()
    b["_h"]=np.where(rth,b.h,np.nan); b["_l"]=np.where(rth,b.l,np.nan); b["_o"]=np.where(rth,b.o,np.nan); G=b.groupby("day")
    b["dh"]=G._h.cummax(); b["dl"]=G._l.cummin(); b["do"]=G._o.transform("first") if False else G._o.ffill(); b["do"]=np.where(rth,b._o.groupby([b.day,rth]).transform("first"),np.nan)
    b["hh"]=.035*(b.h.rolling(90).max()-b.l.rolling(90).min()); b["tod"]=m+5
    c=b.c.values
    for q in(1,6,12,36): b[f"m{q}"]=(b.c-b.c.shift(q))/b.em
    b["atr"]=(b.h-b.l).rolling(12).mean()/b.em
    ot=OTHER.get(mkt,"SPX"); u,_,_,_,oc,_=lab.raw(ot)
    if cut is not None: z=np.searchsorted(u,cut); u=u[:z]; oc=oc[:z]
    def P(t): t=np.nan_to_num(np.asarray(t,float),nan=0).astype(np.int64); j=np.searchsorted(u,t)-1; return np.where(j>=0,oc[np.maximum(j,0)],np.nan)
    e=b.e.values; oem=emr.loc[day].values/KEM.get(mkt,1.0)*KEM.get(ot,1.0); p=P(e)
    b["x6"]=np.log(p/P(e-30))/oem; b["xday"]=np.log(p/P(b.pe1.values))/oem; b["xo"]=np.log(p/P(e-(b.tod.values-570)))/oem
    return b.copy()
SG=["dC","dO","m1","m6","m12","m36","x6","xday","xo","tr1","tr5","tr20","tr60","pos1","mid","vp","body"]     # signed
US=["tod","vix","vix5","rv","rng1","rng","onr","atr","roomT","roomB","risk"]
def feats(b,i,d):
    q=b.iloc[i]; d=np.asarray(d,float); em=q.em.values; c=q.c.values; F=pd.DataFrame(dict(i=i,d=d.astype(int),t=q.t.values,em=em))
    F["dC"]=(c-q.prc.values)/em*d; F["dO"]=(c-q.do.values)/em*d
    for k in("m1","m6","m12","m36","x6","xday","xo","tr1","tr5","tr20","tr60","pos1"): F[k]=q[k].values*d
    F["mid"]=((c-q.dl.values)/(q.dh.values-q.dl.values)-.5)*d; F["vp"]=F.m6-F.x6; F["body"]=(c-q.o.values)/(q.h.values-q.l.values+1e-9)*d
    for k in("tod","vix","vix5","rv","rng1","atr"): F[k]=q[k].values
    F["rng"]=(q.dh.values-q.dl.values)/em; F["onr"]=(q.onh.values-q.onl.values)/em
    F["roomT"]=np.where(d>0,q.dh.values-c,c-q.dl.values)/em; F["roomB"]=np.where(d>0,c-q.dl.values,q.dh.values-c)/em
    return F
LV=["C0","CU","CD","PDH","PDL","ONH","ONL"]
def levels(b): return dict(C0=b.prc,CU=b.prc+b.em,CD=b.prc-b.em,PDH=b.prh,PDL=b.prl,ONH=b.onh,ONL=b.onl)
def reclaim(b,L=None,W=12,t0=585,t1=900):
    """close back through a level after a spike beyond its zone within the last W bars"""
    L=levels(b) if L is None else L; out=[]; ok=(b.tod.values>=t0)&(b.tod.values<=t1)&np.isfinite(b.em.values)&np.isfinite(b.tr60.values)&(b["do"].notna().values)
    lo=b.l.rolling(W).min().values; hi=b.h.rolling(W).max().values; hh=b.hh.values; c=b.c.values; pc=b.c.shift(1).values
    for n,x in L.items():
        x=np.asarray(x,float)
        for d in(1,-1):
            ed=x+d*hh; ex=lo if d>0 else hi; dep=(x-ex)*d
            k=np.flatnonzero(ok&((c-ed)*d>0)&((pc-ed)*d<=0)&(dep>hh)); out.append(pd.DataFrame(dict(i=k,d=d,lev=n,ext=ex[k],dep=dep[k]/b.em.values[k])))
    z=pd.concat(out); z["nl"]=z.groupby(["i","d"]).lev.transform("size"); z=z.sort_values(["i","d","dep"],ascending=[True,True,False]).drop_duplicates(["i","d"]).reset_index(drop=True)
    F=feats(b,z.i.values,z.d.values); F["lev"]=z.lev; F["dep"]=z.dep; F["nl"]=z.nl; F["ext"]=z.ext
    a=np.stack([((b.l if F_d>0 else -b.h).rolling(W).apply(np.argmin,raw=True)).values for F_d in(1,-1)]); F["since"]=W-1-np.where(F.d>0,a[0][F.i],a[1][F.i]); F["spd"]=F.dep/(F.since+1)
    return F
def halfhour(b,t0=600,t1=900):
    k=np.flatnonzero((b.tod.values%30==0)&(b.tod.values>=t0)&(b.tod.values<=t1)&np.isfinite(b.em.values)&np.isfinite(b.tr60.values)&b["do"].notna().values)
    return feats(b,np.r_[k,k],np.r_[np.ones(len(k)),-np.ones(len(k))]).sort_values(["i","d"]).reset_index(drop=True)
def outcome(b,F,stop,rr,one=False):
    """stop: 'spike' or a number of expected moves. returns trades with tag = row of F"""
    c=b.c.values[F.i]; s=(F.ext.values-F.d.values*.02*F.em.values) if stop=="spike" else c-F.d.values*stop*F.em.values
    if stop=="spike": s=np.where((c-s)*F.d.values<.08*F.em.values,c-F.d.values*.08*F.em.values,s)          # no tiny stops
    return lab.run(b,pd.DataFrame(dict(i=F.i.values,d=F.d.values,stop=s,target=c+rr*(c-s),flat=955,tag=np.arange(len(F)))),one=one)
