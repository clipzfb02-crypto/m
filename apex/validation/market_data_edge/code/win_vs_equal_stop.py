# Source of "44.9 won / 48.3 lost / 6.8 neither of 100, equal stop" (README section 4). Paths point to a working folder that is not kept.
import numpy as np,pandas as pd
from scipy.special import ndtr
F="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/flow/"
fs=dict(train="lab/train",qx="hold/qx",nf="hold/nf",nq2025="../dist/z/hold/nq2025",nq2026="../dist/z/hold/nq2026",es2026="../dist/z/hold/es2026")
H=60
def calc(d):
    n=len(d);h,l,c,o=[d[k].values.astype(float) for k in("high","low","close","open")]
    T=d.dol.values.astype(float);s=d.dolside.values;A=d.atr14.values;t=d.time.values
    raw=(T-c)*s/A
    p=2*ndtr(-np.clip(raw,.25,6)/(.625*np.sqrt(H)))
    ft=np.full(n,999);fe=np.full(n,999);fs_=np.full(n,999);fm=np.full(n,999);gap=np.zeros(n,bool);et=np.full(n,999)
    S=2*c-T   # mirrored level = equal stop
    for k in range(H,0,-1):
        hh=np.r_[h[k:],np.full(k,np.nan)];ll=np.r_[l[k:],np.full(k,np.nan)]
        up=s>0
        ft[np.where(up,hh>T,ll<T)]=k      # strict target
        et[np.where(up,hh>=T,ll<=T)]=k    # touch incl. equality
        fs_[np.where(up,ll<=S,hh>=S)]=k   # stop touched
        fm[np.where(up,ll<S,hh>S)]=k      # mirror strict
    dt=np.r_[np.diff(t),0]>2*3600*1000
    cs=np.r_[0,np.cumsum(dt)]; e=np.minimum(np.arange(n)+H,n); gap=(cs[e]-cs[np.arange(n)])>0
    ok=(s!=0)&np.isfinite(T)&np.isfinite(A)&(A>0)&(np.arange(n)+H<n)
    x=pd.DataFrame(dict(time=t,ny=d.ny.values,min=d["min"].values,raw=raw,p=p,ft=ft,et=et,fs=fs_,fm=fm,gap=gap,ok=ok,s=s,new=d.dol_new.values.astype(bool),age=d.dol_age.values,
      kind=d.dolTKind.values,zone=(d.dolTop-d.dolBot).values/A,volPct=d.volPct.values,terc=d.terc.values,atrp=A/c,volh=d.volPct.values,
      wrong=raw<=0,inbar=np.where(s>0,h>=T,l<=T),edge=np.where(s>0,T-d.dolBot.values,d.dolTop.values-T)/A))
    x["y"]=ft<=H; x["win"]=(ft<=H)&(ft<fs_); x["loss"]=(fs_<=H)&(fs_<=ft); x["both"]=(fs_<=H)&(fs_==ft); x["my"]=fm<=H
    return x
if __name__=="__main__":
    X=[]
    for k,f in fs.items():
        d=pd.read_pickle(F+f+".pkl"); x=calc(d); x["f"]=k; X.append(x)
        dd=np.diff(d.time.values)/60000
        print(k,len(d),d.ny.iloc[0],d.ny.iloc[-1],"price",round(d.close.iloc[0]),round(d.close.iloc[-1]),"dup",d.time.duplicated().sum(),"gaps>2h",(dd>120).sum(),"dt",pd.Series(dd).value_counts().head(3).to_dict())
    x=pd.concat(X,ignore_index=True); x.to_pickle("x.pkl")
    tr=x[x.f=="train"]
    for k in fs: 
        q=x[x.f==k]; print(k,"share of bars whose time is in train",q.time.isin(tr.time).mean().round(3),"ok",q.ok.sum(),"wrongside",q.wrong[q.ok].sum(),"already in bar",q.inbar[q.ok].sum())
    q=x[x.ok&x.f.isin(["train","qx","nf","es2026"])]; print("bars",len(q),"won",round(100*q.win.mean(),1),"lost",round(100*q.loss.mean(),1),"neither",round(100*(~q.win&~q.loss).mean(),1),"both in one bar",round(100*q.both.mean(),1))
