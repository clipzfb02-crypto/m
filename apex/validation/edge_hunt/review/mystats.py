"""Own statistics, written from PLAN.md section 5 only. No import of lib or rules."""
import numpy as np
from numba import njit
from scipy import stats

def ols_nw(y, X, lag):
    """alpha, se by the textbook sandwich (X'X)^-1 S (X'X)^-1 with Bartlett weights."""
    n=len(y); Z=np.column_stack([np.ones(n),X]); XX=np.linalg.inv(Z.T@Z); b=XX@(Z.T@y); e=y-Z@b
    g=Z*e[:,None]; S=g.T@g
    for l in range(1,lag+1):
        G=g[l:].T@g[:-l]; S+=(1-l/(lag+1))*(G+G.T)
    V=XX@S@XX
    return b, np.sqrt(V[0,0]), e

@njit(cache=False)
def _solve(A,b):
    n=len(b); A=A.copy(); b=b.copy()
    for i in range(n):
        p=i
        for r in range(i+1,n):
            if abs(A[r,i])>abs(A[p,i]): p=r
        if abs(A[p,i])<1e-14: return np.full(n,np.nan)
        for c in range(n): A[i,c],A[p,c]=A[p,c],A[i,c]
        b[i],b[p]=b[p],b[i]
        for r in range(i+1,n):
            f=A[r,i]/A[i,i]
            for c in range(i,n): A[r,c]-=f*A[i,c]
            b[r]-=f*b[i]
    for i in range(n-1,-1,-1):
        for c in range(i+1,n): b[i]-=A[i,c]*b[c]
        b[i]/=A[i,i]
    return b

@njit(cache=False)
def _tstat(y,Z,lag,a0,months):
    """studentised alpha; months: cluster id (>=0) or empty -> NW"""
    n,k=Z.shape
    XX=np.zeros((k,k)); Xy=np.zeros(k)
    for i in range(n):
        for a in range(k):
            Xy[a]+=Z[i,a]*y[i]
            for b in range(k): XX[a,b]+=Z[i,a]*Z[i,b]
    beta=_solve(XX,Xy)
    unit=np.zeros(k); unit[0]=1.0
    w=_solve(XX,unit)            # first row of the inverse
    u=np.empty(n)
    for i in range(n):
        f=0.0; h=0.0
        for a in range(k): f+=Z[i,a]*beta[a]; h+=Z[i,a]*w[a]
        u[i]=(y[i]-f)*h
    v=0.0
    if len(months)==0:
        for l in range(lag+1):
            c=0.0
            for i in range(l,n): c+=u[i]*u[i-l]
            v+=c if l==0 else 2*(1-l/(lag+1))*c
    else:
        s=0.0
        for i in range(n):
            s+=u[i]
            if i==n-1 or months[i+1]!=months[i]:
                v+=s*s; s=0.0
    return (beta[0]-a0)/np.sqrt(v) if v>0 else np.nan

@njit(cache=False)
def _stat_boot(y,Z,lag,L,B,a0,seed):
    np.random.seed(seed); n=len(y); out=np.empty(B); idx=np.empty(n,np.int64); no=np.empty(0,np.int64)
    for b in range(B):
        for i in range(n):
            if i==0 or np.random.random()<1.0/L: idx[i]=np.random.randint(0,n)
            else: idx[i]=(idx[i-1]+1)%n
        out[b]=_tstat(y[idx],Z[idx],lag,a0,no)
    return out

@njit(cache=False)
def _month_boot(y,Z,start,B,a0,seed):
    np.random.seed(seed); M=len(start)-1; out=np.empty(B)
    for b in range(B):
        pick=np.random.randint(0,M,M); n=0
        for m in pick: n+=start[m+1]-start[m]
        idx=np.empty(n,np.int64); mid=np.empty(n,np.int64); i=0
        for q in range(M):
            m=pick[q]
            for r in range(start[m],start[m+1]): idx[i]=r; mid[i]=q; i+=1
        out[b]=_tstat(y[idx],Z[idx],0,a0,mid)
    return out

def test_A(y, X, dates, lag=10, block=10, B=20000, seed=4711, ppy=252):
    y=np.asarray(y,float); X=np.asarray(X,float).reshape(len(y),-1)
    b,se,e=ols_nw(y,X,lag); pn=stats.norm.sf(b[0]/se); Z=np.ascontiguousarray(np.column_stack([np.ones(len(y)),X]))
    if block=="month":
        m=(dates.year*12+dates.month).to_numpy(); st=np.r_[0,np.flatnonzero(np.diff(m))+1,len(m)].astype(np.int64)
        t0=_tstat(y,Z,0,0.0,m.astype(np.int64)); tb=_month_boot(y,Z,st,B,b[0],seed)
    else:
        t0=b[0]/se; tb=_stat_boot(y,Z,lag,block,B,b[0],seed)
    tb=tb[np.isfinite(tb)]; pb=(1+(tb>=t0).sum())/(1+len(tb))
    return dict(alpha=b[0],alpha_y=b[0]*ppy,beta=b[1:],se=se,t=b[0]/se,p_nw=pn,p_boot=pb,p=max(pn,pb),ir=b[0]*np.sqrt(ppy)/e.std(ddof=Z.shape[1]))
