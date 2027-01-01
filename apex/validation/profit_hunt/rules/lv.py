"""Levels people watch, and the sweep scanner. All levels only use bars that end before 'a' (first bar the level is live)."""
import sys; sys.path.insert(0,"/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/hunt")
import numpy as np,pandas as pd,lab
from numba import njit
def prep(b):
    """per trading day: first bar, last bar, rel minute; adr = mean (h-l) of the 20 earlier days"""
    rel=((b.m.values+360)%1440); day=b.day.values.astype("M8[D]").astype(np.int64); s=np.flatnonzero(np.r_[True,day[1:]!=day[:-1]]); e=np.r_[s[1:],len(b)]
    h=np.maximum.reduceat(b.h.values,s); l=np.minimum.reduceat(b.l.values,s); rg=pd.Series(h-l); adr=rg.rolling(20,min_periods=10).median().shift(1).values
    return dict(rel=rel,day=day,s=s,e=e,h=h,l=l,adr=adr,D=day[s],b=b,nd=len(s))
def win(P,r0,r1):
    """high, low of rel window per day (nan if no bars), and first bar index with rel>=r1 in the day (-1 if none)"""
    b,rel=P["b"],P["rel"]; d=np.repeat(np.arange(P["nd"]),P["e"]-P["s"]); k=(rel>=r0)&(rel<r1); H=np.full(P["nd"],np.nan); L=H.copy()
    g=pd.DataFrame(dict(d=d[k],h=b.h.values[k],l=b.l.values[k])).groupby("d"); hh,ll=g.h.max(),g.l.min(); H[hh.index]=hh; L[ll.index]=ll
    return H,L
def first(P,r):
    d=np.repeat(np.arange(P["nd"]),P["e"]-P["s"]); k=np.flatnonzero(P["rel"]>=r); o=np.full(P["nd"],-1); dd,ix=np.unique(d[k],return_index=True); o[dd]=k[ix]; return o
def levels(P,which,end=1320):
    """-> array rows: price, side(+1 high,-1 low), a (live from bar), z (live until bar, exclusive), day index"""
    s,e,nd=P["s"],P["e"],P["nd"]; out=[]
    fe=first(P,end); fe=np.where(fe<0,e,fe)
    def add(H,L,a,z):
        for p,sd in((H,1),(L,-1)):
            k=np.isfinite(p)&(a>=0)&(a<z); out.append(np.c_[p[k],np.full(k.sum(),sd),a[k],z[k],np.flatnonzero(k)])
    sh=lambda x,n=1: np.r_[np.full(n,np.nan),x[:-n]]
    if which=="pdRTH": H,L=win(P,930,1320); add(sh(pd.Series(H).ffill().values),sh(pd.Series(L).ffill().values),s,fe)
    elif which=="pdFull": add(sh(P["h"]),sh(P["l"]),s,fe)
    elif which=="ON": H,L=win(P,0,930); add(H,L,first(P,930),fe)
    elif which=="Asia": H,L=win(P,0,360); add(H,L,first(P,360),fe)
    elif which=="London": H,L=win(P,480,660); add(H,L,first(P,660),fe)
    elif which=="OR30": H,L=win(P,930,960); add(H,L,first(P,960),fe)
    elif which=="OR60": H,L=win(P,930,990); add(H,L,first(P,990),fe)
    elif which=="pdPM": H,L=win(P,1200,1320); add(sh(H),sh(L),s,fe)
    elif which.startswith("d"):
        n=int(which[1:]); add(pd.Series(P["h"]).rolling(n).max().shift(1).values,pd.Series(P["l"]).rolling(n).min().shift(1).values,s,fe)
    elif which=="week":
        w=(P["D"]+3)//7; g=pd.DataFrame(dict(w=w,h=P["h"],l=P["l"])).groupby("w").agg(h=("h","max"),l=("l","min")); q=g.shift(1).reindex(w); add(q.h.values,q.l.values,s,fe)
    elif which=="round":
        b=P["b"]; o=b.o.values[s]; st=10**np.floor(np.log10(o))*np.where(o/10**np.floor(np.log10(o))<2.5,.025,.05); add(np.ceil(o/st)*st,np.floor(o/st)*st,s,fe)
    elif which in("swing","equal"):
        b=P["b"]; n=12; h=b.h.values; l=b.l.values; W=2*n+1
        for x,sd in((h,1),(-l,-1)):
            mx=pd.Series(x).rolling(W).max().values; c=np.arange(W-1,len(x)); pv=c[x[c-n]==mx[c]]; pr=x[pv-n]; di=np.searchsorted(s,pv,side="right")-1; tol=.03*P["adr"][di]
            if which=="swing": p,a=pr,pv+1
            else:
                k=np.zeros(len(pr),bool); val=pr.copy()
                for j in(1,2,3): q=np.abs(pr[j:]-pr[:-j])<tol[j:]; k[j:]|=q; val[j:]=np.where(q,np.maximum(val[j:],pr[:-j]),val[j:])
                p,a=val[k],pv[k]+1; 
            di=np.searchsorted(s,a,side="right")-1; z=e[np.minimum(di+2,nd-1)]; k=a<len(b); out.append(np.c_[p[k]*sd,np.full(k.sum(),sd),a[k],z[k],di[k]])
    return np.vstack(out)
@njit(cache=True)
def scan(o,h,l,c,P,S,A,Z,K):
    """first time price trades beyond a live level (it must start on the inner side): bar of sweep, first close back inside within K bars (-1: none), extreme until then"""
    n=len(P); R=np.full((n,4),np.nan)
    for q in range(n):
        p=P[q]; s=S[q]; a=int(A[q]); z=int(Z[q])
        if (o[a]-p)*s>=0: continue
        for i in range(a,z):
            x=h[i] if s>0 else l[i]
            if (x-p)*s>0:
                R[q,0]=i; ex=x; R[q,1]=-1
                for j in range(i,min(i+K,len(c))):
                    y=h[j] if s>0 else l[j]
                    if (y-ex)*s>0: ex=y
                    if (c[j]-p)*s<0: R[q,1]=j; break
                R[q,2]=ex; R[q,3]=(c[i]-p)*s; break
    return R
def events(b,which,K=6,jit=0,seed=0,end=1320,P=None):
    P=P or prep(b); V=levels(P,which,end); di=V[:,4].astype(int); adr=P["adr"][di]; V=V[np.isfinite(adr)]; adr=adr[np.isfinite(adr)]
    if jit: r=np.random.default_rng(seed); V[:,0]+=r.uniform(-jit,jit,len(V))*adr
    R=scan(b.o.values,b.h.values,b.l.values,b.c.values,V[:,0],V[:,1],V[:,2],V[:,3],K)
    E=pd.DataFrame(dict(p=V[:,0],s=V[:,1].astype(int),a=V[:,2].astype(int),di=V[:,4].astype(int),adr=adr,i0=R[:,0],i=R[:,1],ex=R[:,2],cl0=R[:,3])).dropna(subset=["i0"])
    E["i0"]=E.i0.astype(int); E["i"]=E.i.astype(int); return E
