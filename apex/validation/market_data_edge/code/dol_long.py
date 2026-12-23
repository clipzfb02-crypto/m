"""Frozen BEFORE any 2012-2022 DOL result (23 Dec 2026). APEX DOL records on NQ and ES cash-index 5m, years 2012,14,16,18,20,22 (data has no volume, so the price-only twins).
A big-candle push : candle body toward the DOL >= th ATR (th = the train quantile that gave the rvol>3 burst rate, printed) within the last 6 bars and none against it, signal candle toward the DOL; stop just past the signal candle; target the DOL; reward/risk >= 3.
B big-bar reversal: previous bar range > 2.5 ATR against the DOL at a 24-bar extreme, then a turn; stop past the 12-bar extreme (0.1 ATR); target the DOL; reward/risk >= 3.
Prices are scaled per year to 15,000 so the point limits mean the same; cost NQ 1.0 / ES 0.4 real points, scaled too.
PASS: average R > 0, one-sided weekly bootstrap, Holm 5% over the 4 tests, and > 0 in at least 4 of 6 years. Base accuracy of the DOL is reported beside it (no verdict)."""
import sys,glob,os,re,numpy as np,pandas as pd
L,Z=sys.argv[1:3]; S=os.path.dirname(L); sys.path.insert(0,S+"/lab"); import z
sys.argv=["x",Z]; exec(open(Z+"/build.py").read().split("x=full(")[0])
rm=lambda v,n,f:getattr(pd.Series(v).rolling(n,min_periods=1),f)().values
def A(df,th):
    d=df.dolside.values; o,h,l,c=[df[k].values for k in("open","high","low","close")]; a=(c-o)/df.atr14.values; U=rm((a>th)*1.,6,"max")>0; D=rm((a<-th)*1.,6,"max")>0
    k=np.where(d>0,U&~D,D&~U)&((c-o)*d>0); return np.where(k,d,0.),np.where(d>0,l,h)-d*.25,df.dol.values
def B(df):
    d=df.dolside.values; o,h,l,c=[df[k].values for k in("open","high","low","close")]; at=df.atr14.values; r1=(h-l)/at; bs=np.sign(c-o); out=np.zeros(len(df),bool); lo=pd.Series(l).rolling(24).min().values; hi=pd.Series(h).rolling(24).max().values
    nl=rm((l<=lo)*1.,3,"max")>0; nh=rm((h>=hi)*1.,3,"max")>0; ext=np.where(d>0,nl,nh)
    for s in(1,-1): b=(bs==-s)&(r1>2.5); out|=(d==s)&np.r_[False,b[:-1]]
    k=out&ext&((c-o)*d>0)&np.isfinite(df.dol.values); return np.where(k,d,0.),np.where(d>0,rm(l,12,"min")-.1*at,rm(h,12,"max")+.1*at),df.dol.values
t=z.load(); a=(t.close-t.open)/t.atr14; q=((t.dratio.abs()>.7)&(t.rvol>3)).mean(); TH=round(float(np.nanquantile(a.abs(),1-q)),2); print("threshold A",TH,"ATR; on train:"); z.report(t,z.trades(t,lambda x:A(x,TH))); z.report(t,z.trades(t,B))
if len(sys.argv)>1 and os.path.exists(L+"/rec/DONE"):
    P=[]
    for s,cost in(("NQ",1.),("ES",.4)):
        R={"A":[],"B":[]}; H=[]
        for y in(2012,2014,2016,2018,2020,2022):
            x=full(sorted(p for p in glob.glob(f"{L}/rec/{s}_{y}_??"))); K=15000/x.close.median()
            for c in("open","high","low","close","dol","atr14"): x[c]*=K
            k=np.ones(len(x),bool); h=z.hit(x,k,False); H.append((y,h["n"],h["target_first"],h["edge"]))
            for n,f in(("A",lambda x:A(x,TH)),("B",B)):
                g=z.trades(x,f,cost=cost*K); R[n].append(pd.DataFrame(dict(w=x.time.values[g.bar]//604800000,y=y,R=(g.pts/g.risk).values,win=(g.pts>0).values)))
        N=sum(h[1] for h in H); print("\n",s,"plain DOL accuracy: targets",N,"edge",round(sum(h[3]*h[1] for h in H)/N,4),"by year",[(h[0],float(h[2]),float(h[3])) for h in H])
        for n in"AB":
            g=pd.concat(R[n]); u,ix=np.unique(g.w,return_inverse=True); b=np.random.default_rng(7).integers(0,len(u),(20000,len(u))); m=np.bincount(ix,g.R)[b].sum(1)/np.bincount(ix)[b].sum(1); p=float((m<=0).mean()); yr=g.groupby("y").R.mean().round(3); print(s,n,"n",len(g),"win",round(g.win.mean(),3),"avg R",round(g.R.mean(),3),"95%",np.percentile(m,[2.5,97.5]).round(3).tolist(),"p",p,yr.to_dict()); P.append((p,s,n,(yr>0).sum()>=4 and g.R.mean()>0))
    P.sort(); go=True
    for i,(p,s,n,k) in enumerate(P): go=go and p<=.05/(4-i); print(s,n,"p",round(p,4),"PASS" if go and k else "not proven")
