"""How long should the shown target stay? (DEV-107). RULE FIXED BEFORE ANY RESULT (31 Dec 2026).
Variants of the shown-target hold: a much nearer rival (prior lead >= 0.20) replaces the target after N bars in a row.
now N=2 | N=6 | N=12 | N=24 | lock (never replaced: only reached, no longer valid, or more than 6.6 ATR away).
Files: 5m and 4h, Nasdaq 100 and S&P 500 index CFD 2010-2022 and NQ futures 2022-25, real script in PineTS, same bars for every variant.
A variant may become the default if, on 5m pooled AND on 4h pooled: (a) at least 1/3 fewer changes than now; (b) a higher share of targets reached
before they are dropped; (c) touch within 60 bars, counted from every bar, at most 5 points lower than now; (d) equal-stop win rate at most 2 points lower than now;
(e) PoT (as shipped on 5m; pot_htf.py on 4h) still within 3 points of what happened. Of those that pass: the one with the fewest changes. None passes: no change of default.
Code corrected BEFORE ANY RESULT after an independent check: the shown target is read from the script itself (shown.pine: price and id of dolLv); the first code rebuilt it from
the per-side plots, which are another level on about 3 of 10 bars. A hold ends when its target is no longer shown. Every variant must have the same files. 4h PoT uses the form that
pot_htf.py picks (argument 2: flat or lv). NQ futures pieces added, as the rule says."""
import sys,json,glob,numpy as np,pandas as pd
sys.path.insert(0,__file__.rsplit("/",1)[0])
def seg(f,bars):
    p=json.load(open(f))["plots"]; b=pd.read_csv(bars)
    g=lambda s:np.array([np.nan if v is None else v for v in next((x if isinstance(x,list) else x.get("data",x.get("values"))) for q,x in p.items() if q.startswith(s))],float)
    s,T,q=np.nan_to_num(g("DOL side")),g("SHOWN price"),g("SHOWN id"); T=np.where(s!=0,T,np.nan); return s,T,np.where(np.isfinite(T),q,-1),b
def one(s,T,q,b,k0,w=600,H=60):
    b=b.iloc[k0:k0+len(s)]; h,l,c=b.high.values,b.low.values,b.close.values; n=len(c); s,T,q=s[:n],T[:n],q[:n]
    e=np.flatnonzero(np.r_[False,q[1:]!=q[:-1]]); ix=np.array([i for i in e if i>=w and q[i]>=0],int); m=np.searchsorted(e,ix,"right"); r=dict(bars=n-w,chg=len(ix),end=0,rch=0,life=[],touch=[],eq=[],k=[])
    for a,z in ((a,e[j]) for a,j in zip(ix,m) if j<len(e)):   # hold a..z-1; reached if a bar a+1..z trades through the price stored on the bar before it
        r["end"]+=1; r["rch"]+=bool(((h[a+1:z+1]>T[a:z]) if s[a]>0 else (l[a+1:z+1]<T[a:z])).any()); r["life"].append(z-a)
    for i in range(w,n-H):
        if s[i] and (T[i]-c[i])*s[i]>0: r["touch"].append((h[i+1:i+H+1].max()>T[i]) if s[i]>0 else (l[i+1:i+H+1].min()<T[i])); r["k"].append(i)
    for a in ix:
        D=(T[a]-c[a])*s[a]
        if D<=0: continue
        up,dn=(h[a+1:]-c[a],c[a]-l[a+1:]) if s[a]>0 else (c[a]-l[a+1:],h[a+1:]-c[a]); i,j=(np.flatnonzero(up>=D)[:1],np.flatnonzero(dn>=D)[:1]); i=i[0] if len(i) else 1<<40; j=j[0] if len(j) else 1<<40
        if min(i,j)<1<<40: r["eq"].append(i<j)
    return r
S5=[float(v) for v in "5.3 5.6 5.7 5.5 5.7 8.6 9.5 8.9 9.7 7.8 4.2 3.7 4.3 4.5 3.9 3.7 3.2 3.8 3.0 3.6 3.3 3.4 3.9 4.6".split()]   # POT_S of the script
def said(b,s,T,ks,tf):
    from scipy.stats import norm
    tr=np.maximum(b.high,b.close.shift(1).fillna(b.close))-np.minimum(b.low,b.close.shift(1).fillna(b.close)); a=lambda n:tr.ewm(alpha=1/n,adjust=False).mean().values
    lv=np.clip(np.log(a(14)/a(100)),-1,1); d=np.clip(np.abs(T-b.close.values[:len(T)])/a(14)[:len(T)],.25,6); sd=np.full(len(T),.625*60**.5)
    if tf==5:
        t=pd.to_datetime(b.time+150000,unit="ms",utc=True).dt.tz_convert("America/New_York"); u=((t.dt.hour+t.dt.minute/60+t.dt.second/3600).values+23.5)%24; k=u.astype(int); f=u-k; m=np.log(S5); sd=np.exp(m[k]*(1-f)+m[(k+1)%24]*f-.5*lv)[:len(T)]
    elif sys.argv[2]=="lv": sd=sd*np.exp(-.5*lv[:len(T)])
    return (2*norm.cdf(-d/sd))[ks]
if __name__=="__main__":
    W=sys.argv[1]; out={}
    for tf in(5,4):
        print("5m" if tf==5 else "4h")
        ns={v:sorted(f.split(f"_{v}_")[1] for f in glob.glob(f"{W}/out/h{tf}_{v}_*.json")) for v in("N2","N6","N12","N24","LOCK")}; assert len(ns["N2"])==(8 if tf==5 else 7) and all(x==ns["N2"] for x in ns.values()),ns
        for v in("N2","N6","N12","N24","LOCK"):
            R=[]
            for f in sorted(glob.glob(f"{W}/out/h{tf}_{v}_*.json")):
                n=f.split(f"_{v}_")[1][:-7]; csv=f"{W}/{'s5' if tf==5 else 't4'}_{n}.csv"; s,T,q,b=seg(f,csv); r=one(s,T,q,b,0); r["said"]=said(b.iloc[:len(s)].reset_index(drop=True),s,T,r["k"],tf); R.append(r)
            c=lambda k:np.concatenate([np.asarray(r[k],float) for r in R]); q=dict(chg=100*sum(r["chg"] for r in R)/sum(r["bars"] for r in R),reached=100*sum(r["rch"] for r in R)/sum(r["end"] for r in R),life=np.median(c("life")),touch=100*c("touch").mean(),eq=100*c("eq").mean(),n=len(c("eq")),gap=100*(c("said").mean()-c("touch").mean())); out[tf,v]=q
            z=out[tf,"N2"]; ok=dict(a=q["chg"]<=2/3*z["chg"],b=q["reached"]>z["reached"],c=q["touch"]>=z["touch"]-5,d=q["eq"]>=z["eq"]-2,e=abs(q["gap"])<=3)
            print(f"  {v:5s} files {len(R)} changes/100 bars {q['chg']:.1f} | reached before dropped {q['reached']:.1f} | median life {q['life']:.0f} bars | touch in 60 from any bar {q['touch']:.1f} | equal stop {q['eq']:.1f} (n {q['n']}) | PoT said-seen {q['gap']:+.1f} |"," ".join(k+("+" if x else "-") for k,x in ok.items())); out[tf,v]["ok"]=all(ok.values())
    p=[v for v in("N6","N12","N24","LOCK") if out[5,v]["ok"] and out[4,v]["ok"]]; print("PASS",p,"-> default",min(p,key=lambda v:out[5,v]["chg"]) if p else "unchanged")
