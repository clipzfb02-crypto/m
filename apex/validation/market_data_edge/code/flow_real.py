"""Does REAL buy/sell volume or REAL order-book depth say which way the index goes next? (DEV-107). RULE FIXED BEFORE ANY RESULT (31 Dec 2026).
Data: public files of a crypto venue for contracts that track QQQ and SPY, 6 Apr to 30 Dec 2026, by hour: taker buys and sells, and average depth on each side within 1% of price
(level 2 totals). Not CME and not level 3 (single orders). Nine months is short: a pass would still need new data.
Signals at the end of an hour: flow = (buys - sells) / all, book = (bids - asks) / all, each over the last 1, 4 and 24 hours; rank within the last 480 hours,
>=80 -> +1 (up), <=20 -> -1 (down). Outcome: return of the next 1, 4 and 24 hours. 18 tests per market. Measure: half of (mean return after +1 less that after -1),
in hundredths of a percent, so drift gives no advantage. Errors: bootstrap of blocks of 5 days, 4,000 draws.
Find: April to August, p < 0.05 pooled and the same sign in QQQ and SPY. Confirm: September to December, same sign, Holm p < 0.05, and more than 1 (a hundredth of a percent) of cost."""
import sys,numpy as np,pandas as pd
def load(X,s):
    f=pd.read_csv(f"{X}/flow_BINANCE_{s}USDT_1h.csv"); b=pd.read_csv(f"{X}/book_BINANCE_{s}USDT_1h.csv"); d=f.merge(b[["time","bid_1pct","ask_1pct"]],on="time",how="left"); d.index=pd.to_datetime(d.time,utc=True); return d.asfreq("h")
def table(d):
    o={}; c=d.close.ffill()
    for k in(1,4,24):
        r=lambda a:d[a].rolling(k,min_periods=k).sum()
        for n,a,b in(("flow","buy","sell"),("book","bid_1pct","ask_1pct")):
            p=((r(a)-r(b))/(r(a)+r(b))).rolling(480,min_periods=240).rank(pct=True)*100; g=np.where(p>=80,1.,np.where(p<=20,-1.,0.))
            for h in(1,4,24): o[n,k,h]=pd.DataFrame(dict(b=g,r=(c.shift(-h)/c-1)*1e4),index=d.index).dropna()
    return o
def test(x,seed=1):
    x=x[x.b!=0]; w=(x.index-pd.Timestamp("2026-04-06",tz="UTC")).days//5; g=pd.DataFrame(dict(u=x.r*(x.b>0),n=(x.b>0)*1.,d=x.r*(x.b<0),m=(x.b<0)*1.)).groupby(np.asarray(w)).sum().values; s=g.sum(0)
    if min(s[1],s[3])<30: return np.nan,1.
    e=(s[0]/s[1]-s[2]/s[3])/2; q=g[np.random.default_rng(seed).integers(0,len(g),(4000,len(g)))].sum(1); v=q[:,0]/q[:,1]-q[:,2]/q[:,3]; return e,max(1/4000,2*min(np.mean(v<=0),np.mean(v>=0)))
if __name__=="__main__":
    T={s:table(load(sys.argv[1],s)) for s in("QQQ","SPY")}; cut=pd.Timestamp("2026-09-01",tz="UTC"); R=[]
    for k in T["QQQ"]:
        A=[v[k][v[k].index<cut-pd.Timedelta(hours=k[2])] for v in T.values()]; e,p=test(pd.concat(A)); m=[test(a)[0] for a in A]; ok=p<.05 and all(np.sign(v)==np.sign(e) for v in m); print(f"find    {k[0]} last {k[1]:2d}h -> next {k[2]:2d}h: {e:+6.2f} p {p:.3f} QQQ {m[0]:+.2f} SPY {m[1]:+.2f}","FOUND" if ok else "")
        if ok: q=test(pd.concat([v[k][v[k].index>=cut] for v in T.values()])); R.append((q[1],k,e,q[0]))
    R.sort(); alive=True; print("tried",len(T["QQQ"]),"found",len(R))
    for j,(p,k,e,q) in enumerate(R): alive&=p*(len(R)-j)<.05; print("confirm",k,f"{q:+.2f} p {p:.3f}","PASS" if alive and np.sign(q)==np.sign(e) and abs(q)>1 else "FAIL")
