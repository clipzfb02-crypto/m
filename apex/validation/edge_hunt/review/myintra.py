"""Own version of tests 1, 2, 4, 15 and of the 15:55 check. Day by day, plain Python on slices of the raw minute file."""
import sys,numpy as np,pandas as pd
import mydaily as md
from mydaily import D,H,OUT,cal,rows,costs,bill
FULL=set(cal.index[(cal.nyse_status=="open")&(cal.nyse_open_et=="09:30")&(cal.nyse_close_et=="16:00")]); EARLY=set(cal.index[cal.nyse_status=="early_close"]); OPEN=[d for d in cal.index[cal.nyse_status!="closed"]]
class Day: pass
def days(key):
    f=pd.read_parquet(f"{D}/{key}.parquet",columns=["time_local","open","high","low","close"]); t=f.time_local.to_numpy().astype("datetime64[m]").astype(np.int64)
    a=f[["open","high","low","close"]].to_numpy(); dn=t//1440; mi=t%1440; cut=np.r_[0,np.flatnonzero(np.diff(dn))+1,len(dn)]; out={}
    for i in range(len(cut)-1):
        s,e=cut[i],cut[i+1]; d=pd.Timestamp(int(dn[s])*86400,unit="s")
        m=mi[s:e]; q=(m>=570)&(m<960)
        if not q.any() : continue
        x=Day(); x.d=d; x.m=m[q]; x.a=a[s:e][q]; out[d]=x
    return out,t,a
def whole(x,end):                       # data rule 2; missing minutes between two bars at most 5
    m=x.m[x.m<end]
    return len(m)>0 and m[0]<=571 and m[-1]>=end-2 and (np.diff(m).max(initial=1)-1)<=5
def at(x,T):                            # last bar ending at or before T, at most 5 minutes old
    j=np.searchsorted(x.m,T-1,side="right")-1
    return x.a[j,3] if j>=0 and T-(x.m[j]+1)<=5 else np.nan
def fill(x,T):
    j=np.searchsorted(x.m,T); return (x.a[j,0],x.m[j]) if j<len(x.m) and x.m[j]<=T+10 else (np.nan,-1)
def noise(key,vwap,rt=(1e-4,2e-4)):
    S,_,_=days(key); V=[S[d] for d in sorted(S) if d in FULL and whole(S[d],960)]; Ts=list(range(600,931,30)); hist=[]; pc=np.nan; out=[]; trades=[]
    for x in V:
        o=x.a[0,0]; cl=at(x,960); P=[at(x,T) for T in Ts]
        if len(hist)>=14:
            sg=np.mean(hist[-14:],axis=0); pos=0; g=0.; n=0
            tp=np.cumsum(x.a[:,1]+x.a[:,2]+x.a[:,3])/3
            for k,T in enumerate(Ts):
                up=max(o,pc)*(1+sg[k]); lo=min(o,pc)*(1-sg[k]); p=P[k]; f,fm=fill(x,T); j=np.searchsorted(x.m,T); vw=tp[j-1]/j
                if vwap:
                    if pos==1 and p<up or pos==1 and p<vw-1e-7: g+=f/en-1; pos=0; trades.append((x.d,k0,fm,1))
                    elif pos==-1 and (p>lo or p>vw+1e-7): g+=1-f/en; pos=0; trades.append((x.d,k0,fm,-1))
                else:
                    if pos==1 and p<lo: g+=f/en-1; pos=0; trades.append((x.d,k0,fm,1))
                    elif pos==-1 and p>up: g+=1-f/en; pos=0; trades.append((x.d,k0,fm,-1))
                if pos==0 and (p>up or p<lo): pos=1 if p>up else -1; en=f; k0=fm; n+=1
            if pos: g+=pos*(cl/en-1); trades.append((x.d,k0,960,pos))
            out.append((x.d,g-n*rt[0],g-n*rt[1],cl/o-1,n))
        hist.append([abs(p/o-1) for p in P]); pc=cl
    o=pd.DataFrame(out,columns=["d","y","ys","x0","n"]).set_index("d"); return o,trades
def letf():
    S,_,_=days("NAS100"); V=[S[d] for d in sorted(S) if d in FULL and whole(S[d],960)]; out=[]; pc=np.nan
    for x in V:
        R=at(x,885)/pc-1; f,_=fill(x,885); c=at(x,960); s=1 if R>=.02 else -1 if R<=-.02 else 0; out.append((x.d,s,c/f-1)); pc=c
    return pd.DataFrame(out,columns=["d","s","r"]).set_index("d")
def ibs1800():
    S,t,a=days("NAS100"); first,last=min(S),max(S); td=[d for d in OPEN if first<=d<=last]; out=[]
    dt=lambda d:int(d.timestamp())//60
    prev=None
    for u,d in zip(td[:-1],td[1:]):
        xs,xe=S.get(u),S.get(d)
        sig=0
        if xs is not None and u in FULL and whole(xs,960):
            q=xs.m<955; h,l=xs.a[q,1].max(),xs.a[q,2].min(); c=at(xs,955); sig=int(h>l and (c-l)/(h-l)<=.2)
        if xe is None: continue
        if d in FULL and whole(xe,960): p,_=fill(xe,955)
        elif d in EARLY and whole(xe,780): p,_=fill(xe,775)
        else: continue
        j=np.searchsorted(t,dt(u)+1080); lim=dt(d)
        while j<len(t) and t[j]<lim and t[j]%1440<1080: j+=1
        if j>=len(t) or t[j]>=lim or not np.isfinite(p): continue
        ed=pd.Timestamp(int(t[j]//1440)*86400,unit="s"); nights=(d-ed).days; br=bill(pd.DatetimeIndex([ed]))[0]
        out.append((d,sig,p/a[j,0]-1,max(br-.008,0)*nights/365,nights))
    f=pd.DataFrame(out,columns=["d","s","raw","cfd","n"]).set_index("d"); x=f.raw-f.cfd
    c=lambda rt:rt+.5e-4+(.003+4*rt)*f.n/365
    return rows(f.index,f.s*(x-c(1e-4)),[x.to_numpy()],{"ys":f.s*(x-c(2e-4))})
def check55(key,rule,m):
    S,_,_=days(key); V=[S[d] for d in sorted(S) if d in FULL and whole(S[d],960)]; n=len(V); idx=pd.DatetimeIndex([x.d for x in V])
    c59=np.array([at(x,960) for x in V]); c55=np.array([at(x,955) for x in V]); ng=np.r_[0,np.diff(idx).astype("timedelta64[D]").astype(float)]; x=np.r_[0,c59[1:]/c59[:-1]-1]; res={}
    for nm,q,E_ in(("c1555",c55,955),("c1559",c59,960)):
        sig=np.zeros(n); on=False
        for i in range(250,n):
            if rule=="rsi":
                z=np.r_[c59[max(0,i-400):i],q[i]]; r=md.rsi(z)[-1]
                if on: on=not q[i]>z[-5:].mean()
                else: on=q[i]>z[-200:].mean() and r<10
                sig[i]=on
            elif rule=="ibs":
                g=V[i].m<E_; h,l=V[i].a[g,1].max(),V[i].a[g,2].min(); sig[i]=h>l and round((q[i]-l)/(h-l),5)<=.2
            else: sig[i]=idx[i].dayofweek==0 and (idx[i]+pd.Timedelta(days=1)) in FULL and q[i]<c59[i-1]
        pos=np.r_[0,sig[:-1]]; res[nm]=rows(idx,pos*x-costs(np.r_[pos,sig[-1]],np.r_[ng,0],m)[:-1],[x]).iloc[250:]
    return res
if __name__=="__main__":
    w=sys.argv[1:] or ["t01","t02","t04","t15","c"]
    for t in w:
        if t in("t01","t02"):
            f,tr=noise("NAS100",t=="t01"); f.to_parquet(f"{OUT}/mine_{t}.parquet"); print(t,"trades",len(tr),"days",len(f),flush=True)
        elif t=="t04": letf().to_parquet(f"{OUT}/mine_t04.parquet")
        elif t=="t15": ibs1800().to_parquet(f"{OUT}/mine_t15.parquet")
        else:
            for tt,k,r,m in(("t11","SPX500","rsi","ES"),("t12","NAS100","rsi","NQ"),("t13","NAS100","ibs","NQ"),("t14","SPX500","ibs","ES"),("t17","SPX500","tt","ES")):
                for nm,f in check55(k,r,m).items(): f.to_parquet(f"{OUT}/mine_{tt}_{nm}.parquet")
                print(tt,"check built",flush=True)
