"""Hand checks of coder b: every number again from the raw files with plain loops. No returns of the rules."""
import sys, os, math; sys.dont_write_bytecode=True
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H, H+"/../lib"]
import numpy as np, pandas as pd, t18, t19, t20
OPEN=H+"/../split/open/"
def raw(m):
    f=m not in t18.build.__globals__["ETF"]
    d=pd.read_parquet(OPEN+("fut_" if f else "etf_")+m+".parquet"); return d, "close_ratio_adj" if f else "adj_close"
def level(d,c,etf):
    bill=pd.read_parquet(OPEN+"BILL.parquet").dropna(); L=[1.0]; ch=[None]; rr=[None]; p=d[c].tolist(); t=d.date.tolist(); fl=d["flags"].fillna("").tolist()
    bd=bill.date.tolist(); bv=bill.dtb3_bond_equiv_pct.tolist(); j=0
    for i in range(1,len(p)):
        r=p[i]/p[i-1]-1
        if etf:
            while j+1<len(bd) and np.busday_offset(np.datetime64(bd[j+1],"D"),1)<=np.datetime64(t[i-1],"D"): j+=1
            r-=bv[j]/100*(t[i]-t[i-1]).days/365
        if (t[i]-t[i-1]).days>5 or "roll_without_overlap" in fl[i]: L.append(L[-1]); ch.append(None); rr.append(None)
        else: L.append(L[-1]*(1+r)); ch.append(L[-1]-L[-2]); rr.append(r)
    return L,ch,rr
def wsd(x,lam):       # x oldest first
    x=[v for v in x if v is not None]; w=[lam**(len(x)-1-i) for i in range(len(x))]; W=sum(w); m=sum(a*b for a,b in zip(w,x))/W
    return math.sqrt(sum(a*(b-m)**2 for a,b in zip(w,x))/W*W*W/(W*W-sum(a*a for a in w)))
def wma(x,span):
    l=1-2/(span+1); w=[l**(len(x)-1-i) for i in range(len(x))]; return sum(a*b for a,b in zip(w,x))/sum(w)
R18,R19,R20=t18.run(),t19.run(),t20.run()
print("### t18")
for m,day,n_live in (("GC","1992-10-07",3),("ZN","2011-08-05",2),("USO","2021-11-30",1),("ZC","2012-07-10",3)):
    d,c=raw(m); etf=c=="adj_close"; i=d.index[d.date==day][0]; L,ch,_=level(d,c,etf)
    if m=="GC": n_live=2      # HG starts in 1995
    M=R18.extras["markets"][m]
    print(m,day,"own closes so far",i+1); print(d.loc[i-1:i+2,["date","close",c]].to_string(index=False))
    sd=wsd(ch[:i+1],1-2/33); f=[]
    for a,b,k in ((8,32,5.3),(16,64,3.75),(32,128,2.65),(64,256,1.87)):
        A,B=wma(L[:i+1],a),wma(L[:i+1],b); x=max(-20,min(20,k*(A-B)/sd)); f.append(x); print(f"  ({a},{b}) fast {A:.6f} slow {B:.6f} x {k} / sd {sd:.6f} = {x:.3f}")
    comb=max(-20,min(20,1.1*sum(f)/4)); vol=sd/L[i]*252**.5; full=1/6/n_live*2*.12/vol; tgt=comb/10*full; prev=M["dec"][i-1]
    lo,hi=tgt-.1*full,tgt+.1*full; new=lo if prev<lo else hi if prev>hi else prev
    print(f"  combined {comb:.3f} vol {vol:.4f} full {full:.5f} target {tgt:.5f} band [{lo:.5f},{hi:.5f}] before {prev:.5f} -> {new:.5f} | module {M['dec'][i]:.5f}", "OK" if abs(new-M["dec"][i])<1e-9 else "DIFF")
    o=R18.extras["orders"]; q=o[(o.market==m)&(o.signal_time.dt.normalize()==day)]; print(q.to_string(index=False)); assert len(q)==0 or q.entry_px.iloc[0]==d[c][i+1]
print("### t19")
for m,day,n_live in (("CL","1995-03-15",2),("6J","2014-09-10",3),("SLV","2022-03-08",2)):
    d,c=raw(m); etf=c=="adj_close"; i=d.index[d.date==day][0]; L,_,rr=level(d,c,etf); M=R19.extras["markets"][m]
    print(m,day,"own closes so far",i+1); print(d.loc[[i-252,i-21,i-1,i,i+1],["date","close",c]].to_string(index=False))
    def slot(j):
        v=wsd(rr[:j+1],60/61)*252**.5; r=L[j]/L[j-252]-1; return (1 if r>0 else -1 if r<0 else 0),1/6/n_live*.24/v/21,v
    s_new,s_old=slot(i),slot(i-21); tot=sum(slot(j)[0]*slot(j)[1] for j in range(i-20,i+1))
    print(f"  today sign {s_new[0]} vol {s_new[2]:.4f} slice {s_new[1]:.6f}; it replaces the slice of {d.date[i-21].date()}: sign {s_old[0]} vol {s_old[2]:.4f} slice {s_old[1]:.6f}")
    print(f"  sum of 21 slices {tot:.6f} | module {M['dec'][i]:.6f}; change {s_new[0]*s_new[1]-s_old[0]*s_old[1]:+.6f} | module {M['dec'][i]-M['dec'][i-1]:+.6f}", "OK" if abs(tot-M["dec"][i])<1e-9 else "DIFF")
    o=R19.extras["orders"]; q=o[(o.market==m)&(o.signal_time.dt.normalize()==day)]; print(q.to_string(index=False)); assert q.entry_px.iloc[0]==d[c][i+1]
print("### t20")
NS=(5,10,20,30,60,90,150,250,360)
def model(c,n,upto):
    on=False
    for t in range(n-1,upto+1):
        w=c[t-n+1:t+1]; mid=(max(w)+min(w))/2
        if on:
            used=stop
            if c[t]<=stop: on=False
            else: stop=max(stop,mid)
        elif c[t]==max(w): on=True; stop=mid
        else: used=None
    return on, (stop if on else None)
o=R20.extras["orders"]; C=R20.extras["coins"]
picks=[]
for coin,frm in (("BTC","2017-03-01"),("BTC","2021-05-10"),("ETH","2020-09-01")): picks.append((coin,o[(o.market==coin)&(o.entry_time>=frm)].iloc[0]))
for coin in ("BTC","ETH"):        # one trade caused by volatility alone, and the first of each coin
    v=C[coin]; same=(v.share==v.share.shift())&(v.decided!=v.decided.shift()); picks.append((coin,o[(o.market==coin)&(o.entry_time==same[same].index[1]+pd.Timedelta(days=1))].iloc[0])); picks.append((coin,o[o.market==coin].iloc[0]))
for coin,q in picks:
    d=pd.read_parquet(OPEN+{"BTC":"BTC_bitstamp_1d","ETH":"ETH_coinbase_1d"}[coin]+".parquet"); e=d.index[d.date==q.entry_time][0]; i=e-1; c=d.close.tolist()
    r=[c[k]/c[k-1]-1 for k in range(i-89,i+1)]; mu=sum(r)/90; vol=math.sqrt(sum((x-mu)**2 for x in r)/89*365)
    a=[model(c,n,i) for n in NS]; b=[model(c,n,i-1) for n in NS]
    sh,sh0=sum(x[0] for x in a)/9,sum(x[0] for x in b)/9; goal=.5*min(.25/vol,2)*sh; before=C[coin].decided.iloc[i-1]
    print(coin,"signal",d.date[i].date(),"row",i+1); print(d.loc[i-1:e,["date","open","high","low","close"]].to_string(index=False))
    print("  long models today",[n for n,x in zip(NS,a) if x[0]],"day before",[n for n,x in zip(NS,b) if x[0]])
    for n,x,y in zip(NS,a,b):
        if x[0]!=y[0]: print(f"   n={n}: close {c[i]} highest of n closes {max(c[i-n+1:i+1])}, stop set the day before {y[1]} ->","enter" if x[0] else "exit")
    trade = sh!=sh0 or before==0 or abs(goal/before-1)>.2
    print(f"  vol {vol:.4f} share {sh:.4f} (before {sh0:.4f}) goal 0.5*min(.25/vol,2)*share = {goal:.6f}, holding {before:.6f}, difference {(goal/before-1)*100 if before else float('nan'):.1f}% -> trade {trade} | module {q.weight_after:.6f} at open {q.entry_px}", "OK" if trade and abs(goal-q.weight_after)<1e-12 and q.entry_px==d.open[e] else "DIFF")
print("### switch 2020")
for T,R in (("t18",R18),("t19",R19)):
    o=R.extras["orders"]; print(T,R.weights.loc["2020-06-25":"2020-07-01"].T.round(4).to_string())
    q=o[o.entry_time.dt.normalize()=="2020-06-30"]; print(q.groupby(q.market.isin(list(t18.build.__globals__["ETF"]))).size().to_dict()); print(o[(o.market.isin(["ZC","ZS"]))&(o.entry_time>="2020-06-26")].to_string(index=False))
    M={"t18":t18,"t19":t19}[T]
    for e in ("2020-06-25","2020-06-26","2020-06-29","2020-06-30","2020-07-01","2020-07-02"):
        w=M.run(end=e).weights; assert np.allclose(w,R.weights.loc[:e]),e
    print("cut runs around the switch give the same weights")
