"""Own version of tests 18, 19, 20 from the raw open files, recursions written out. No import of lib or rules."""
import sys,numpy as np,pandas as pd
from mydaily import D,H,OUT,bill
SEC={"ES":0,"ZN":1,"ZB":1,"CL":2,"NG":2,"GC":3,"SI":3,"HG":3,"6E":4,"6J":4,"6B":4,"ZC":5,"ZS":5,"ZW":5}
ESEC={"SPY":0,"IEF":1,"TLT":1,"USO":2,"GLD":3,"SLV":3,"FXE":4,"FXY":4,"UUP":4,"DBC":5}
KEEP={}
BP={"ES":1.2,"ZN":2,"ZB":3,"GC":2,"6E":2,"6J":2,"6B":2,"CL":4,"SI":4,"HG":4,"NG":8,"ZC":8,"ZS":8,"ZW":8}
def ema(x,span):                                   # weighted mean of all history, weights (1-a)^age
    a=2/(span+1); n=0.;w=0.;o=np.empty(len(x))
    for i,v in enumerate(x): n=n*(1-a)+v; w=w*(1-a)+1; o[i]=n/w
    return o
def ewsd(x,a):                                      # unbiased weighted sd, missing values skipped
    s=w=w2=m=S=0.; o=np.full(len(x),np.nan)
    for i,v in enumerate(x):
        if np.isfinite(v):
            w=w*(1-a)+1; w2=w2*(1-a)**2+1; s=s*(1-a)+v; S=S*(1-a)+v*v
        if w>0 and w*w-w2>1e-12: o[i]=np.sqrt(max(S/w-(s/w)**2,0)*w*w/(w*w-w2))
    return o
def market(k,fut):
    if fut:
        d=pd.read_parquet(f"{D}/fut_{k}.parquet",columns=["date","close_ratio_adj","roll_day","flags"]); c=d.close_ratio_adj.to_numpy(); r=np.r_[np.nan,c[1:]/c[:-1]-1]; tot=r
        fl=np.array(["roll_without_overlap" in str(v) for v in d["flags"]]); roll=d.roll_day.to_numpy(float)
    else:
        d=pd.read_parquet(f"{D}/etf_{k}.parquet",columns=["date","adj_close"]); c=d.adj_close.to_numpy(); tot=np.r_[np.nan,c[1:]/c[:-1]-1]
        g=np.diff(d.date).astype("timedelta64[D]").astype(float); r=tot-np.r_[0,bill(pd.DatetimeIndex(d.date))[:-1]*g/365]; fl=np.zeros(len(d),bool); roll=np.zeros(len(d))
    g=np.r_[0,np.diff(d.date).astype("timedelta64[D]").astype(float)]; ok=np.isfinite(r)&~fl&(g<=5)
    return dict(date=pd.DatetimeIndex(d.date),r=np.where(ok,r,0),tot=np.where(ok,tot,0),ok=ok,roll=roll,g=g)
def ewma_pos(m,sw,start):
    q=np.cumprod(1+m["tot"]); ch=np.r_[np.nan,np.diff(q)]; ch[~m["ok"]]=np.nan; sd=ewsd(ch,2/33); F=np.zeros(len(q))
    for a,b,s in((8,32,5.30),(16,64,3.75),(32,128,2.65),(64,256,1.87)): F+=np.clip(s*(ema(q,a)-ema(q,b))/np.where(sd>0,sd,np.nan),-20,20)
    F=np.clip(1.1*F/4,-20,20); full=sw*2*.12/(sd/q*np.sqrt(252)); out=[]
    for tgt in(F/10*full,full):
        h=np.zeros(len(q)); p=0.
        for i in range(start-1,len(q)):
            lo,hi=tgt[i]-.1*full[i],tgt[i]+.1*full[i]; p=lo if p<lo else hi if p>hi else p; h[i]=p
        out.append(h)
    return out
def ts_pos(m,sw,start):
    lp=np.cumsum(np.log1p(m["r"])); n=len(lp); sg=np.zeros(n); sg[252:]=np.sign(np.round(lp[252:]-lp[:-252],13)); r=np.where(m["ok"],m["r"],np.nan)
    full=sw*2*.12/(ewsd(r,1/61)*np.sqrt(252)); full[:start-1]=0; out=[]
    for t in(sg*full,full):
        sl=np.zeros(21); h=np.zeros(n)
        for i in range(start-1,n): sl[i%21]=t[i]/21; h[i]=sl.sum()
        out.append(h)
    return out
def trend(f,start):
    J=pd.Timestamp("2020-06-30"); parts=[]; KEEP.clear()
    for sec,fut in((SEC,1),(ESEC,0)):
        M={k:market(k,fut) for k in sec}; ready={k:(m["date"][start-1] if len(m["date"])>=start else pd.Timestamp.max) for k,m in M.items()}
        for k,m in M.items():
            n=sum((m["date"]>=ready[j]).astype(int) for j in M if sec[j]==sec[k]); sw=np.where(m["date"]>=ready[k],1/6/np.maximum(n,1),0.)
            w,l=f(m,sw,start); era=(m["date"]<=J) if fut else (m["date"]>J)
            p=np.where(era,np.r_[0,0,w[:-2]],0.); q=np.where(era,np.r_[0,0,l[:-2]],0.); rt=(BP[k] if fut else 3)/1e4
            if not fut: pass
            c=np.zeros(len(p)); c1=np.r_[p,0.] if fut else np.r_[p,p[-1]]
            for i in range(len(p)+1):
                a=c1[i-1] if i else 0.; b=c1[i]
                if a==b: continue
                op,cl=(abs(b),abs(a)) if a*b<0 else (max(abs(b)-abs(a),0),max(abs(a)-abs(b),0))
                if i<len(p): c[i]+=op*rt/2
                if i: c[i-1]+=cl*rt/2
            sel=(m["date"]>="1990-01-01")&era; KEEP[k]=(pd.Series(p[sel],m["date"][sel]),pd.Series(m["r"][sel],m["date"][sel]),)
            ex=rt*abs(p)*m["roll"] if fut else .003*np.maximum(-p,0)*m["g"]/365
            parts.append(pd.DataFrame({"g":p*m["r"],"c":c+ex,"cs":2*c+(2*ex if fut else ex),"b":q*m["r"],"s":m["r"]*(k in("ES","SPY"))*era,"pos":abs(p)},index=m["date"])[(m["date"]>="1990-01-01")&era])
    a=pd.concat(parts); a=a.groupby(level=0).sum(); return pd.DataFrame({"y":a.g-a.c,"x0":a.s,"x1":a.b,"ys":a.g-a.cs,"pos":a.pos})
def donch():
    KEEP.clear()
    coin={}
    for k,f in(("BTC","BTC_bitstamp_1d"),("ETH","ETH_coinbase_1d")):
        d=pd.read_parquet(f"{D}/{f}.parquet",columns=["date","open","close"]); c=d.close.to_numpy(); o=d.open.to_numpy(); n=len(c); r=np.r_[np.nan,c[1:]/c[:-1]-1]
        cnt=np.zeros(n)
        for N in(5,10,20,30,60,90,150,250,360):
            on=False
            for t in range(359,n):
                win=c[t-N+1:t+1]; mid=(win.max()+win.min())/2
                if on:
                    if c[t]<=stop: on=False
                    else: stop=max(stop,mid)
                elif c[t]==win.max(): on=True; stop=mid
                cnt[t]+=on
        W=[]
        for sh in(cnt/9,np.r_[np.zeros(359),np.ones(n-359)]):
            h=np.zeros(n)
            for t in range(359,n):
                size=min(.25/(np.std(r[t-89:t+1],ddof=1)*np.sqrt(365)),2); tg=sh[t]*size; p=h[t-1]
                h[t]=tg if sh[t]!=sh[t-1] or abs(tg-p)>.2*p else p
            W.append(h/2)
        fu=pd.read_parquet(f"{D}/{k}_funding_1h.parquet"); fu=fu.groupby(fu.time_utc.dt.floor("D")).interest_1h.sum()
        L=lambda w,j:np.r_[np.zeros(j),w[:n-j]]
        dt=pd.DatetimeIndex(d.date); act=(np.arange(n)>=359)*.5; fr=fu.reindex(dt).ffill().to_numpy(); fr=np.where(dt<"2019-04-30",.0003,fr)
        on=lambda w:(L(w,2)*(c/np.r_[np.nan,c[:-1]]-c/o)+L(w,1)*(c/o-1)) if False else L(w,2)*np.r_[0,r[1:]]+(L(w,1)-L(w,2))*(c/o-1)
        new=L(W[0],1); tr=np.abs(np.diff(np.r_[0,W[0]]))   # trade decided at t, filled at open t+1
        cost=np.r_[0,tr[:-1]]*10e-4
        # booking of the plan's zero rule: a reduction belongs to the last day held before it
        inc=np.r_[0,np.maximum(np.diff(new),0)]; dec=np.r_[np.maximum(-np.diff(new),0),0]
        KEEP[k]=(pd.Series(L(W[0],2),dt),pd.Series(new,dt),pd.Series(np.r_[0,r[1:]]-(c/o-1),dt),pd.Series(c/o-1,dt),pd.Series(fr,dt),pd.Series(act,dt))
        coin[k]=pd.DataFrame({"g":on(W[0]),"f":new*fr,"c":(inc+dec)*10e-4,"h":on(act),"s":on(W[1])},index=dt)
    a=coin["BTC"].add(coin["ETH"],fill_value=0); a=a[a.index>="2015"]; return pd.DataFrame({"y":a.g-a.f-a.c,"x0":a.h,"x1":a.s,"ys":a.g-a.f-2*a.c})
if __name__=="__main__":
    for t in sys.argv[1:] or("t18","t19","t20"):
        (donch() if t=="t20" else trend(ewma_pos,500) if t=="t18" else trend(ts_pos,313)).to_parquet(f"{OUT}/mine_{t}.parquet"); print(t,"built",flush=True)
