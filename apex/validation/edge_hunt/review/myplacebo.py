"""Gate 4 in own code, 10,000 draws, own random numbers. alpha = w'y with fixed w, because the benchmark never moves
(day rules, shifts and random dates all keep the market returns)."""
import sys,numpy as np,pandas as pd
import mydaily as md,myslow as ms,myintra as mi
from compare import *
N=int(sys.argv[1]); R=np.random.default_rng(99)
def wvec(X): Z=np.column_stack([np.ones(len(X)),X]); return np.linalg.pinv(Z)[0]
def say(t,o,a,y): r=w_real; print(t,"real alpha/y",round(100*y*o,3),"share of placebo below",round((a<o).mean(),4),"placebo mean alpha/y",round(100*y*a.mean(),2),flush=True)
w_real=None
def load(t): f=pd.read_parquet(f"{H}/mine_{t}.parquet"); m=mask(f.index,PER[t][0])|mask(f.index,PER[t][1]); X=f[[c for c in f if c[0]=="x" and c[1:].isdigit()]].to_numpy(); return f,m,X
def full(w,m): v=np.zeros(len(m)); v[m]=w; return v
for t in sys.argv[2:]:
    a=np.empty(N)
    if t in("t11","t12","t13","t14"):
        f,m,X=load(t); w=full(wvec(X[m]),m); p=f.pos.to_numpy(); c=p*X[:,0]-f.y.to_numpy(); n=len(f)
        for i in range(N): k=R.integers(60,n-59); a[i]=w@(np.roll(p,k)*X[:,0]-np.roll(c,k))
        say(t,w@f.y.to_numpy(),a,252)
    elif t in("t08","t09","t10","t17"):
        f,m,X=load(t); w=full(wvec(X[m]),m); p=f.pos.to_numpy(); x=X[:,0]; n=len(f); ng=np.r_[0,np.diff(f.index).astype("timedelta64[D]").astype(float)]; L={"t08":5,"t09":4,"t10":3,"t17":1}[t]
        if t=="t17":
            ok=np.array([d.dayofweek==0 for d in f.index]); nx=np.r_[ng[1:]==1,False]; pr=np.r_[False,f.index.dayofweek.to_numpy()[:-1]==0]&(ng==1); cand=np.flatnonzero(pr&(p==0)&m); K=int((p[m]>0).sum())
            for i in range(N): q=np.zeros(n); q[R.choice(cand,K,replace=False)]=1; a[i]=w@(q*x-md.costs(q,ng,"ES")) if False else w@(q*(x-1.2e-4-(.003+4.8e-4)*ng/365))
        else:
            if t=="t08": fe,_=md.month_tables(f.index); real=np.r_[False,fe[:-1]<=5]
            elif t=="t09": fe,_=md.month_tables(f.index); real=fe<=4
            else: real=p>0
            st=np.flatnonzero(real&~np.r_[False,real[:-1]]); bl=[p[s:s+L] for s in st if s+L<=n]; early=(md.cal.nyse_status=="early_close").reindex(f.index).fillna(False).to_numpy(bool) if t=="t09" else np.zeros(n,bool); free=~real&~early
            cs=np.r_[0,np.cumsum(free)]; good=np.flatnonzero(cs[L+1:]-cs[:-L-1]==L+1)
            for i in range(N):
                used=np.zeros(n+1,bool); q=np.zeros(n); j=0
                for s in R.permutation(good):
                    if not used[s:s+L+1].any(): used[s:s+L+1]=True; q[s:s+L]=bl[order[j]] if j and False else bl[j]; j+=1
                    if j==len(bl): break
                cost=np.abs(q)*1.7e-4 if t=="t09" else (np.abs(np.diff(np.r_[0,q]))+np.r_[np.abs(np.diff(q)),0]*0)*(0.6e-4 if t=="t08" else 1e-4)+((np.where(q>0,.003,0)+abs(q)*4.8e-4)*ng/365 if t=="t08" else 0)
                a[i]=w@(q*x-cost)
        say(t,w@f.y.to_numpy(),a,252)
    elif t in("t01","t02"):
        f,m,X=load(t); w=wvec(X); o,tr=mi.noise("NAS100",t=="t01"); S,_,_=mi.days("NAS100"); Ts=list(range(600,931,30)); n=len(f); G=np.empty((n,13))
        for i,d in enumerate(f.index): G[i]=[mi.fill(S[d],T)[0] for T in Ts]+[mi.at(S[d],960)]
        pos={d:i for i,d in enumerate(f.index)}; sl=lambda v:12 if v>=960 else min(max((v-600)//30,0),11); T=np.array([(pos[d],sl(u),sl(v),s) for d,u,v,s in tr]); byday=[T[T[:,0]==i] for i in range(n)]
        cnt=np.array([len(b) for b in byday]); Wd=max(cnt); A=np.zeros((n,Wd,3),int)
        for i,b in enumerate(byday): A[i,:len(b)]=b[:,1:]
        for i in range(N):
            j=R.integers(0,n-1,n); j+=j>=np.arange(n); B=A[j]; g=(B[:,:,2]*(np.take_along_axis(G,B[:,:,1],1)/np.take_along_axis(G,B[:,:,0],1)-1)).sum(1); a[i]=w@(g-cnt[j]*1e-4)
        say(t,w@f.y.to_numpy(),a,252)
    elif t in("t18","t19"):
        ms.trend(ms.ewma_pos if t=="t18" else ms.ts_pos,500 if t=="t18" else 313); f,m,X=load(t); w=full(wvec(X[m]),m)
        P=pd.concat({k:v[0] for k,v in ms.KEEP.items()},axis=1,sort=True).reindex(f.index); r=pd.concat({k:v[1] for k,v in ms.KEEP.items()},axis=1,sort=True).reindex(f.index).fillna(0).to_numpy()
        P=P.to_numpy(); P=np.nan_to_num(P); c=(P*r).sum(1)-f.y.to_numpy(); nf=(f.index<="2020-06-30").sum(); n=len(f)
        for i in range(N):
            k1,k2=R.integers(60,nf-59),R.integers(60,n-nf-59); tk=np.r_[(np.arange(nf)-k1)%nf,nf+(np.arange(n-nf)-k2)%(n-nf)]; a[i]=w@((P[tk]*r).sum(1)-c[tk])
        say(t,w@f.y.to_numpy(),a,252)
    elif t=="t20":
        ms.donch(); f,m,X=load(t); w=full(wvec(X[m]),m); n=len(f); K=[[s.reindex(f.index).fillna(0).to_numpy() for s in v] for v in ms.KEEP.values()]
        base=sum(k[0]*k[2]+k[1]*k[3]-k[1]*k[4] for k in K); c=base-f.y.to_numpy()
        for i in range(N): s=R.integers(60,n-59); a[i]=w@(sum(np.roll(k[0],s)*k[2]*(k[5]>0)+np.roll(k[1],s)*(k[3]-k[4])*(k[5]>0) for k in K)-np.roll(c,s))
        say(t,w@f.y.to_numpy(),a,365)
