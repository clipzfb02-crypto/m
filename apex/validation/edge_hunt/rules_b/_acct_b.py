"""Book-keeping again from the weight tables, and a run on made-up rows for 2023. Shows only differences, no returns."""
import sys, os, shutil; sys.dont_write_bytecode=True
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H, H+"/../lib"]
import numpy as np, pandas as pd, edgelib as el, t18, t19, t20
for M in (t18,t19):
    R=M.run(); D,W=R.daily,R.weights; g,cb,cs,sh=[pd.Series(0.0,D.index) for _ in range(4)]
    for m in W:
        etf=m in ("SPY","IEF","TLT","USO","GLD","SLV","FXE","FXY","UUP","DBC"); d=el.load(("etf_" if etf else "fut_")+m)
        d=d[(d.date>="2020-06-26")] if etf else d
        t=d.date.tolist(); px=d["adj_close" if etf else "close_ratio_adj"].tolist(); w=W[m].reindex(t).fillna(0).tolist()
        fl=d["flags"].fillna("").tolist(); bill=el.bill_return(d.date) if etf else np.zeros(len(t)); prev=0.0
        one={"t":(3 if etf else {"ES":1.2,"ZN":2,"ZB":3,"GC":2,"6E":2,"6J":2,"6B":2,"CL":4,"SI":4,"HG":4}.get(m,8))/1e4}["t"]
        for i in range(2,len(t)):
            h=w[i-2]; h=h if (not etf or t[i]>pd.Timestamp("2020-06-30")) else 0.0
            if t[i] not in g.index: assert h==0; continue
            gap=(t[i]-t[i-1]).days
            if gap<=5 and "roll_without" not in fl[i]: g[t[i]]+=h*(px[i]/px[i-1]-1-bill[i])
            last = (not etf) and i==len(t)-1
            nxt=0.0 if last else (w[i-1] if i<len(t)-1 else h)
            if etf and t[i]<=pd.Timestamp("2020-06-30"): nxt=0.0; h=0.0
            op=lambda a,b: abs(b) if a*b<0 else max(abs(b)-abs(a),0)         # opened when going from a to b
            c=op(prev,h)/2+op(nxt,h)/2                                        # the closing part = opening seen backwards
            if not etf: c+=d.roll_day.iloc[i]*abs(h)
            extra=.003*max(-h,0)*gap/365 if etf else 0
            cb[t[i]]+=one*c+extra; cs[t[i]]+=2*one*c+extra; prev=h
    print(M.META["id"],"largest difference gross, base, stress:",*[f"{(a-D[b]).abs().max():.1e}" for a,b in ((g,"gross"),(cb,"cost_base"),(cs,"cost_stress"))])
R=t20.run(); D,W=R.daily,R.weights; net=pd.Series(0.0,D.index)
for m,(k,f) in t20.COINS.items():
    d=el.load(k).set_index("date"); q=el.load(f); q=q.groupby(q.time_utc.dt.date).interest_1h.sum(); w=W[m]
    for i,t in enumerate(D.index):
        if t not in d.index: continue
        a=w.iloc[i-1] if i else 0.0; b=w.iloc[i]; p=d.close.shift().get(t); o,c=d.open[t],d.close[t]     # a decided the day before D.index[i-1]..; see below
        now=w.loc[:t-pd.Timedelta(days=1)].iloc[-1]; e=w.loc[:t-pd.Timedelta(days=2)]; old=e.iloc[-1] if len(e) else 0.0
        fr=.0003 if t<pd.Timestamp("2019-04-30") else q[t.date()]
        nx=w.loc[t] if t<D.index[-1] else now
        net[t]+=old*(o/p-1)+now*(c/o-1)-now*fr-1e-3*(max(now-old,0)+max(now-nx,0))
print("t20 largest difference of the net day:",f"{(net-(D.gross-D.cost_base)).abs().max():.1e}")
# made-up 2023 rows
tmp=H+"/_fake_locked"; shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp); rng=np.random.default_rng(1); days=el.calendar().loc["2023-01-01":"2023-12-31"].index
for f in os.listdir(el.OPEN_DIR):
    if not f.endswith(".parquet") or not f.startswith(("fut_","etf_","BILL","BTC","ETH")): continue
    x=pd.read_parquet(el.OPEN_DIR+"/"+f)
    if f.startswith("fut_"): y=x.iloc[:0]
    elif "funding" in f: y=pd.DataFrame({"time_utc":pd.date_range("2023-01-01","2023-12-31 23:00",freq="h",unit="us"),"interest_1h":1e-6})
    else:
        dd=pd.date_range("2023-01-01","2023-12-31",unit="us") if "_1d" in f else days; y=pd.concat([x.iloc[-1:]]*len(dd),ignore_index=True); y["date"]=dd
        if f!="BILL.parquet":
            k=np.exp(np.cumsum(rng.normal(0,.01,len(dd))))
            for c in [c for c in ("open","close","adj_open","adj_close") if c in y]: y[c]=y[c].to_numpy(float)*k
    y.to_parquet(tmp+"/"+f)
full={M.META["id"]:M.run() for M in (t18,t19,t20)}
os.environ["EDGE_DATA"]=tmp
for M in (t18,t19,t20):
    R=M.run(); el.check_result(R,M.META); o=full[M.META["id"]]
    ix=o.weights.index; same=np.allclose(R.weights.loc[ix],o.weights); g=np.allclose(R.daily.gross.loc[o.daily.index],o.daily.gross)
    print(M.META["id"],"made-up locked folder: ends",R.daily.index[-1].date(),"open weights unchanged",same,"open gross unchanged",g)
shutil.rmtree(tmp)
