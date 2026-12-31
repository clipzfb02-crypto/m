"""Do official futures positions (CFTC, weekly) or option put/call volumes (Cboe, daily, to Oct 2019) say which way price goes from a DOL target? (DEV-107)
RULE FIXED BEFORE ANY RESULT (31 Dec 2026).
Signals, per market (NQ, ES E-mini): net position / open interest of leveraged funds, asset managers, dealers and small traders: (level) its 3-year percentile, >=80 -> +1,
<=20 -> -1; (change) the sign of its 4-week change. Put/call total, equity, index: 5-day mean, 1-year percentile, >=80 -> +1, <=20 -> -1. 11 signals.
Known from: positions of a Tuesday from the next Monday 18:00 New York (published on Friday; late weeks of government shutdowns are not corrected); put/call of day d from 18:00 on d.
Outcome: each new 4h DOL target, Nasdaq 100 and S&P 500 index CFD: did price first go up or down by the distance to the target? (both in one 4h bar: left out)
Measure: up-first share after +1 less that after -1, so a rising market gives no advantage. Errors by 4-week blocks (bootstrap, 4,000 draws).
Find: 2011-2016, p < 0.05 pooled and the same sign in both markets. Confirm: 2017-2022, same sign, Holm p < 0.05 over the signals found.
Last check: NQ futures Dec 2022 - 2025, same sign. Only a signal that passes all three goes into the script.
Corrected BEFORE ANY RESULT after an independent check: the shown target is read from the script itself; reports dated on a Monday wait 7 days, not 0; the bootstrap draws blocks of
4 weeks instead of single weeks (on random walks single weeks gave p < 0.05 for 8 of 100 signals, 4-week blocks 6.4); a target is timed at the open of the next bar at the latest."""
import sys,json,glob,numpy as np,pandas as pd
sys.path.insert(0,__file__.rsplit("/",1)[0]); from pot_htf import get
NY="America/New_York"
def sig(X,code):
    d=pd.DataFrame(json.load(open(X+"/cot.json"))); d=d[d.cftc_contract_market_code==code].copy(); t=pd.to_datetime(d.report_date_as_yyyy_mm_dd); d.index=(t+pd.to_timedelta(7-t.dt.dayofweek,unit="D")+pd.Timedelta(hours=18)).dt.tz_localize(NY); d=d.sort_index(); f=lambda a:d[a].astype(float); oi=f("open_interest_all"); o={}
    for n,a,b in(("funds","lev_money_positions_long","lev_money_positions_short"),("managers","asset_mgr_positions_long","asset_mgr_positions_short"),("dealers","dealer_positions_long_all","dealer_positions_short_all"),("small","nonrept_positions_long_all","nonrept_positions_short_all")):
        z=(f(a)-f(b))/oi; p=z.rolling(156,min_periods=52).rank(pct=True)*100; o[n+" level"]=np.where(p>=80,1.,np.where(p<=20,-1.,0)); o[n+" change"]=np.sign(z.diff(4)).fillna(0)
    o={k:pd.Series(np.asarray(v),index=d.index) for k,v in o.items()}
    for n in("total","equity","index"):
        q=pd.read_csv(f"{X}/{n}pc.csv",skiprows=2); q.columns=[c.strip() for c in q.columns]; q.index=(pd.to_datetime(q.iloc[:,0])+pd.Timedelta(hours=18)).dt.tz_localize(NY); p=q.iloc[:,-1].astype(float).rolling(5).mean().rolling(252,min_periods=120).rank(pct=True)*100; s=pd.Series(np.where(p>=80,1.,np.where(p<=20,-1.,0)),index=q.index); s[q.index[-1]+pd.Timedelta(days=7)]=np.nan; o["put/call "+n]=s
    return o
def outcomes(b):
    T,S,c,h,l=b["T"].values,b.S.values,b.close.values,b.high.values,b.low.values; r=[]
    for i in np.flatnonzero((S!=0)&np.isfinite(T)&np.r_[False,b.I.values[1:]!=b.I.values[:-1]]):
        D=abs(T[i]-c[i])
        if i<600 or (T[i]-c[i])*S[i]<=0: continue
        u,d=np.flatnonzero(h[i+1:]>=c[i]+D)[:1],np.flatnonzero(l[i+1:]<=c[i]-D)[:1]; u,d=(x[0] if len(x) else 1<<40 for x in(u,d))
        if u!=d: r.append((min(b.time.values[i]+14400000,b.time.values[i+1]),u<d,S[i]))
    x=pd.DataFrame(r,columns=["t","up","side"]); x["t"]=pd.to_datetime(x.t,unit="ms",utc=True).dt.tz_convert(NY); return x
def test(x,seed=1):
    x=x[x.b!=0]; w=(x.t.dt.tz_localize(None)-pd.Timestamp("2010-01-04")).dt.days//28; g=pd.DataFrame(dict(w=w,up=x.up*(x.b>0),n=x.b>0,dn=x.up*(x.b<0),m=x.b<0)).groupby("w").sum().values.astype(float); s=g.sum(0)
    if min(s[1],s[3])<30: return np.nan,1.,len(x)
    e=s[0]/s[1]-s[2]/s[3]; r=np.random.default_rng(seed).integers(0,len(g),(4000,len(g))); q=g[r].sum(1); v=q[:,0]/q[:,1]-q[:,2]/q[:,3]; return e,max(1/4000,2*min((v<=0).mean(),(v>=0).mean())),len(x)
if __name__=="__main__":
    W,X,H4=sys.argv[1:4]; P={}
    for n,c in(("HNQ","209742"),("HES","13874A")): P[n]=(outcomes(get(sorted(glob.glob(f"{W}/out/p4_{n}_*.json")),f"{W}/{n}_4h.csv")),sig(X,c))
    F=(outcomes(get([f"{W}/out/f_NQL_0.json"],"apex/validation/data/NQL_4h.csv.gz")),sig(X,"209742"))
    def at(o,s,a,z): x=o[(o.t>=a)&(o.t<z)].copy(); ts=s.sort_index(); k=ts.index.searchsorted(x.t.values if False else pd.DatetimeIndex(x.t),side="right")-1; x["b"]=np.where(k>=0,ts.values[np.maximum(k,0)],0); return x[np.isfinite(x.b)]
    print("targets",{n:len(v[0]) for n,v in P.items()},"futures",len(F[0])); found=[]
    for k in P["HNQ"][1]:
        z={n:at(o,s[k],"2011-01-01","2017-01-01") for n,(o,s) in P.items()}; e,p,n=test(pd.concat(z.values())); m={a:test(v)[0] for a,v in z.items()}; ok=p<.05 and all(np.sign(v)==np.sign(e) for v in m.values()); print(f"find    {k:18s} diff {100*e:+.1f} points p {p:.3f} n {n}",{a:round(100*float(v),1) for a,v in m.items()},"FOUND" if ok else ""); found+=[(k,e)] if ok else []
    R=[]
    for k,e in found: q=test(pd.concat([at(o,s[k],"2017-01-01","2023-01-01") for o,s in P.values()])); R.append((q[1],k,e,q))
    R.sort(); alive=True
    for j,(p,k,e,q) in enumerate(R): alive&=p*(len(R)-j)<.05; ok=alive and np.sign(q[0])==np.sign(e); f=test(at(F[0],F[1][k],"2022-12-01","2026-12-31")); print(f"confirm {k:18s} diff {100*q[0]:+.1f} p {p:.3f} n {q[2]} | futures 2022-25 {100*f[0]:+.1f} n {f[2]}","PASS" if ok and np.sign(f[0])==np.sign(e) else "FAIL")
    if not R: print("nothing found, so nothing to confirm")
