"""PoT on 1h and 4h charts and the stop calculator (DEV-107). RULE FIXED BEFORE ANY 2010-2022 RESULT AT THESE TIMEFRAMES (31 Dec 2026).
Known before: on 4h NQ 2022-26 the target was touched within 60 bars for 82 of 100 new targets, and stop tests of 10-50 points looked like S/(S+D).
1. PoT(60) = 2*Phi(-d/s), d clamped 0.25-6 ATR. Two candidates: flat s = 0.625*sqrt(60); lv s = flat*(ATR14/ATR100)^-0.5 (ln ratio clipped to +-1).
   Per timeframe the candidate with the lower log loss on the 2022-26 futures files (NQ, ES) is chosen. The other is dropped.
   SHOW on a timeframe if on 2010-2022 (Nasdaq 100 and S&P 500 index CFD): |said-seen| <= 0.03 pooled and <= 0.08 in every tenth with >= 300 bars, for NQ, ES and both.
2. Stop calculator: chance of target before stop = S/(S+D). S and D are measured from the bar's close. Stops of 0.1, 0.2, 0.33, 0.5 and 1 x D, followed on
   5m prices with no time limit; both in one 5m bar = stop. Both-in-one-bar cases are printed. SHOW on a timeframe if |said-seen| <= 0.03 for each of the 5 stops
   pooled over NQ and ES, and <= 0.05 for each market. Costs are not in it. No stop below 5 (NQ) or 1.5 (ES) points.
Bars: every confirmed bar with a shown target, from the real script run in PineTS. Overlapping windows, so no p-values are claimed.
Code corrected BEFORE ANY RESULT after an independent check: the shown target is read from the script itself (shown.pine), not rebuilt from the per-side plots; NQ bars that
are in both futures files count once."""
import sys,json,glob,os,numpy as np,pandas as pd
from math import sqrt
from scipy.stats import norm
FR=(.1,.2,.33,.5,1.)
def get(files,bars):
    """target per bar from chunk runs (first 600 bars of a later chunk are warm-up)"""
    b=pd.read_csv(bars); n=len(b); T=np.full(n,np.nan); S=np.zeros(n); I=np.full(n,-1.)
    for f in files:
        k=int(f.rsplit("_",1)[1][:-5]); p=json.load(open(f))["plots"]
        g=lambda s:np.array([np.nan if v is None else v for v in next((x if isinstance(x,list) else x.get("data",x.get("values"))) for q,x in p.items() if q.startswith(s))],float)
        s,t,q=g("DOL side"),g("SHOWN price"),g("SHOWN id"); t=np.where(np.nan_to_num(s)!=0,t,np.nan); w=600 if k else 0; m=min(len(s),n-k); T[k+w:k+m]=t[w:m]; S[k+w:k+m]=np.nan_to_num(s[w:m]); I[k+w:k+m]=np.where(np.isfinite(t),q,-1)[w:m]+k*1e6
    tr=np.maximum(b.high,b.close.shift(1).fillna(b.close))-np.minimum(b.low,b.close.shift(1).fillna(b.close)); a=lambda n_:tr.ewm(alpha=1/n_,adjust=False).mean().values
    b["T"],b["S"],b["I"],b["a14"],b["lv"]=T,S,I,a(14),np.clip(np.log(a(14)/a(100)),-1,1); return b
def touch(b,H=60):
    from numpy.lib.stride_tricks import sliding_window_view as V
    h,l,n=b.high.values,b.low.values,len(b); fh=np.full(n,np.nan); fl=fh.copy(); fh[:n-H]=V(h,H)[1:].max(1); fl[:n-H]=V(l,H)[1:].min(1)
    k=(b.S.values!=0)&np.isfinite(b["T"].values)&np.isfinite(fh)&(np.arange(n)>=600)&((b["T"]-b.close).values*b.S.values>0); x=b[k]; d=np.clip(((x["T"]-x.close).abs()/x.a14).values,.25,6)
    y=np.where(x.S>0,fh[k]>x["T"],fl[k]<x["T"]).astype(float); s=.625*sqrt(H); return pd.DataFrame(dict(y=y,flat=2*norm.cdf(-d/s),lv=2*norm.cdf(-d/(s*np.exp(-.5*x.lv.values)))))
ll=lambda y,q:-np.mean(np.where(y>0,np.log(np.clip(q,1e-4,1)),np.log(np.clip(1-q,1e-4,1))))
def chk(n,r,c):
    q=r[c]; g=r.groupby((q*10).astype(int)); z=g.size(); e=(g.y.mean()-g[c].mean())[z>=300]; ok=abs(r.y.mean()-q.mean())<=.03 and e.abs().max()<=.08
    print(f"  {n:8s} {c:4s} n {len(r):6d} said {q.mean():.3f} seen {r.y.mean():.3f} worst tenth {e[e.abs().idxmax()]:+.3f}",{int(i*10):round(float(v),2) for i,v in e.items()},"ok" if ok else "FAIL"); return ok
def stops(b,p5,sec,floor):
    """walk 5m bars from the close of each bar"""
    t,h,l=p5.time.values,p5.high.values,p5.low.values; out={f:[] for f in FR}; amb={f:0 for f in FR}
    k=np.flatnonzero((b.S.values!=0)&np.isfinite(b["T"].values)&(np.arange(len(b))>=600)); T,S,C,tm=b["T"].values,b.S.values,b.close.values,b.time.values
    for i in k:
        q=S[i]; D=(T[i]-C[i])*q
        if D<=0: continue
        j0=np.searchsorted(t,min(tm[i]+sec*1000,tm[i+1] if i+1<len(b) else 1<<62)); want={f:f*D for f in FR if f*D>=floor}; j=j0; st=512
        while want and j<len(t):
            H,L=h[j:j+st],l[j:j+st]; up=(np.maximum.accumulate(H)-C[i]) if q>0 else (C[i]-np.minimum.accumulate(L)); dn=(C[i]-np.minimum.accumulate(L)) if q>0 else (np.maximum.accumulate(H)-C[i])
            a=np.searchsorted(up,D)
            for f in list(want):
                z=np.searchsorted(dn,want[f])
                if a<len(H) or z<len(H): amb[f]+=a==z; out[f].append(float(a<z)); want.pop(f)
            j+=len(H); st*=2
    return out,amb
if __name__=="__main__":
    W=sys.argv[1]; V="apex/validation/data/"
    for tf,sec in(("4h",14400),("1h",3600)):
        print(tf); F=[]
        if tf=="4h":
            for n in("NQL","NQ","ES"):
                x=get([f"{W}/out/f_{n}_0.json"],V+n+"_4h.csv.gz")
                if n=="NQ": x.loc[x.time<=1765494000000,"S"]=0
                r=touch(x); print("  futures",n,len(r)); F.append(r)
        else:
            for n in("NQ","ES"):
                f=glob.glob(f"{W}/out/f1_{n}_*.json"); r=touch(get(f,f"{W}/{n}_1hf.csv")); print("  futures",n,len(r)); F.append(r)
        F=pd.concat(F); L={c:ll(F.y.values,F[c].values) for c in("flat","lv")}; c=min(L,key=L.get); print("  log loss 2022-26",{k:round(float(v),4) for k,v in L.items()},"-> use",c)
        B={n:get(sorted(glob.glob(f"{W}/out/p{tf[0]}_{n}_*.json")),f"{W}/{n}_{tf}.csv") for n in("HNQ","HES")}; T={n:touch(b) for n,b in B.items()}; ok=[chk(n,r,c) for n,r in T.items()]+[chk("both",pd.concat(T.values()),c)]; print("  PoT",tf,"SHOW" if all(ok) else "HIDE")
        O={}; A={}
        for n,b in B.items(): O[n],A[n]=stops(b,pd.read_csv(f"{W}/{n}_5m.csv"),sec,5 if n=="HNQ" else 1.5)
        good=True
        for f in FR:
            s=f/(1+f); m={n:np.mean(O[n][f]) for n in O if len(O[n][f])}; k=sum(len(O[n][f]) for n in O); p=sum(sum(O[n][f]) for n in O)/k; g=abs(p-s)<=.03 and all(abs(v-s)<=.05 for v in m.values()); good&=g
            print(f"  stop {f:.2f} x distance: said {s:.3f} seen {p:.3f}",{a:round(float(v),3) for a,v in m.items()},"n",k,"same bar",sum(A[n][f] for n in A),"ok" if g else "FAIL")
        print("  stop calculator",tf,"SHOW" if good else "HIDE")
