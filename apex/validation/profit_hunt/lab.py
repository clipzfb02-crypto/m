"""Shared test lab. Read README.md. Prices: 1 minute bars (BTC: 5 minute), New York clock. Fills are worked out on these small bars."""
import os,sys,time,numpy as np,pandas as pd
from numba import njit
H=os.path.dirname(os.path.abspath(__file__)); DATA=os.environ.get("LAB_DATA",H+"/find")
COST=dict(NAS=1.0,SPX=1.0,DAX=1.0,XAU=1.5,BTC=6.0)          # basis points per round trip (1 bp = 2.8 points at NQ 28,000)
WARM=pd.Timestamp({"find":"2011-01-03","confirm":"2018-01-01","last":"2023-01-01"}.get(os.path.basename(DATA),"1900-01-01"))   # trades before this day are not counted
_c={}
def raw(mkt):
    if mkt not in _c:
        d=pd.read_parquet(f"{DATA}/{mkt}.parquet"); _c[mkt]=(d.u.values.astype("M8[m]").astype(np.int64),d.o.values.astype(float),d.h.values.astype(float),d.l.values.astype(float),d.c.values.astype(float),d.t.values.astype("M8[m]").astype(np.int64))
    return _c[mkt]
def bars(mkt,tf=5,cut=None):
    """Bars of tf minutes on the New York clock (tf 240: 18:00, 22:00, 02:00 ...; 1440: one bar from 18:00 to 17:00).
    Columns: t (New York start time), o h l c, m (minute of the day at the start), day (trading day, 18:00 belongs to the next day), i1 (first small bar AFTER this bar), e (end of bar, utc minute)."""
    u,o,h,l,c,t=raw(mkt); n=len(u) if cut is None else int(np.searchsorted(u,cut)); u,o,h,l,c,t=(x[:n] for x in(u,o,h,l,c,t))
    k=(t+360)//tf if tf>60 else t//tf; s=np.flatnonzero(np.r_[True,k[1:]!=k[:-1]]); e=np.r_[s[1:],n]
    st=(k[s]*tf-360) if tf>60 else k[s]*tf
    b=pd.DataFrame(dict(t=st.astype("M8[m]"),o=o[s],h=np.maximum.reduceat(h,s),l=np.minimum.reduceat(l,s),c=c[e-1],m=st%1440,day=((st+360)//1440).astype("M8[D]"),i1=e,e=u[s]+(st+tf-t[s])))
    b.attrs=dict(mkt=mkt,n=n,tf=tf,cut=cut); return b if cut is None else b.iloc[:-1]
def vix(): d=pd.read_parquet(DATA+"/VIX.parquet"); return d.set_index("date").close   # use only the value of a day BEFORE the trading day
@njit(cache=True)
def _sim(u,t,o,h,l,c,i1,e,d,stop,tgt,lim,xm,mx,flat,trail,be,gap,mr,one):
    n=len(u); N=len(i1); out=np.full((N,9),np.nan); busy=-1
    for k in range(N):
        i=i1[k]; s=d[k]
        if i>=n or u[i]-e[k]>gap or (one and i<busy): continue
        a=i; L=lim[k]
        if L==L:
            lastu=e[k]+xm[k]; ok=False
            while a<n and u[a]<lastu:
                if (s>0 and l[a]<L) or (s<0 and h[a]>L): ok=True; break
                a+=1
            if not ok: continue
            px=min(L,o[a]) if s>0 else max(L,o[a])
        else: px=o[a]
        st=stop[k]; tg=tgt[k]; r=(px-st)*s
        if not(r>0) or r/px*1e4<mr: continue
        if tg==tg and (tg-px)*s<=0: continue
        r0=r; best=px; endu=u[a]+mx[k]; why=0; j=a; fd=-1
        if flat[k]>=0:
            fd=t[a]-(t[a]%1440)+flat[k]
            if t[a]>=fd: fd+=1440
        mfe=0.0; mae=0.0
        while True:
            if j>=n: j=n-1; ex=c[j]; why=9; break
            if j>a and (u[j]>=endu or (fd>=0 and t[j]>=fd)): ex=o[j]; why=3; break
            if j>a and (o[j]-st)*s<=0: ex=o[j]; why=1; break
            w=l[j] if s>0 else h[j]; b=h[j] if s>0 else l[j]
            if (w-st)*s<=0: ex=st; why=1; mae=max(mae,(px-w)*s); break
            lmt=(L==L and j==a)                       # on the fill bar of a limit order the good side may have come before the fill
            if not lmt:
                if tg==tg and (b-tg)*s>=0: ex=tg if (o[j]-tg)*s<0 or j==a else o[j]; why=2; mfe=max(mfe,(ex-px)*s); break
                best=b if (b-best)*s>0 else best
            mfe=max(mfe,(best-px)*s); mae=max(mae,(px-w)*s)
            if be[k]==be[k] and (best-px)*s>=be[k]*r0 and (px-st)*s>0: st=px
            if trail[k]==trail[k] and (best-s*trail[k]-st)*s>0: st=best-s*trail[k]
            j+=1
        out[k]=np.array([float(a),float(j),px,ex,r0,float(why),mfe/r0,mae/r0,float(u[j]-u[a])]); busy=j+(0 if why==3 else 1)
    return out
def run(b,sig,cost=None,one=True,gap=10,min_risk=3.0):
    """sig: DataFrame, one row per order: i (row number in b; the order is known at the END of that bar), d (+1/-1), stop (price).
    Optional: target (price), limit (price; waits expm minutes, default 60), maxm (longest hold, minutes, default 1380), flat (close at this New York minute, e.g. 955),
    trail (distance in price), be (move stop to entry after this many R), tag. Without limit the entry is the next small bar's open.
    gap: skip the order if the next small bar starts more than this many minutes later. min_risk: skip stops nearer than this many basis points.
    Stop and target in one small bar = stop. A gap through the stop fills at the open. Returns the trades."""
    mkt=b.attrs["mkt"]; u,o,h,l,c,t=(x[:b.attrs["n"]] for x in raw(mkt)); s=sig.sort_values("i",kind="stable").reset_index(drop=True); N=len(s)
    g=lambda k,v: s[k].values.astype(float) if k in s else np.full(N,v,float)
    i=s.i.values.astype(np.int64); d=s.d.values.astype(np.int64)
    r=_sim(u,t,o,h,l,c,b.i1.values[i].astype(np.int64),b.e.values[i].astype(np.int64),d,g("stop",np.nan),g("target",np.nan),g("limit",np.nan),g("expm",60),g("maxm",1380),np.nan_to_num(g("flat",-1),nan=-1).astype(np.int64),g("trail",np.nan),g("be",np.nan),gap,min_risk,one)
    k=np.isfinite(r[:,0]); r=r[k]; q=s[k]; cst=COST[mkt] if cost is None else cost; a=r[:,0].astype(int); j=r[:,1].astype(int)
    T=pd.DataFrame(dict(t=t[a].astype("M8[m]"),x=t[j].astype("M8[m]"),d=q.d.values,px=r[:,2],ex=r[:,3],risk=r[:,4]/r[:,2]*1e4,why=r[:,5].astype(int),mfe=r[:,6],mae=r[:,7],hold=r[:,8]))
    T["gross"]=(T.ex/T.px-1)*T.d*1e4; T["net"]=T.gross-cst; T["R"]=T.net/T.risk
    dr=np.log(c[-1]/c[0])*1e4/(u[-1]-u[0]); T["aR"]=(T.net-T.d*dr*T.hold)/T.risk      # R without the market's own average drift
    T["tag"]=q.tag.values if "tag" in q else ""; T.attrs["mkt"]=mkt; return T[T.t>=WARM].reset_index(drop=True)
def _t(x,day): z=x.groupby(day).sum(); m=x.mean(); n=x.groupby(day).size(); v=((z-m*n)**2).sum(); return m*len(x)/np.sqrt(v) if v>0 else 0.0
def score(T,name,fam,log=True,show=True):
    """One line of results. Every call is one TRIAL and is written to trials.csv: this count decides how strict the final test is. t: by day, so trades of one day count together."""
    if len(T)<20: r=dict(fam=fam,name=name,mkt=T.attrs.get("mkt",""),n=len(T))
    else:
        day=((T.t+pd.Timedelta(hours=6)).dt.floor("D")); y=T.groupby(T.t.dt.year).R.mean(); w=T.R>0
        r=dict(fam=fam,name=name,mkt=T.attrs["mkt"],n=len(T),win=round(100*w.mean(),1),rr=round(T.R[w].mean()/max(-T.R[~w].mean(),1e-9),2),R=round(T.R.mean(),3),aR=round(T.aR.mean(),3),t=round(_t(T.aR,day),2),bp=round(T.net.mean(),2),tbp=round(_t(T.net,day),2),yrs=f"{(y>0).sum()}/{len(y)}",top5=round(T.R.nlargest(5).sum()/max(T.R.sum(),1e-9),2))
    if log:
        with open(f"{H}/trials/{fam}.csv","a") as f: f.write(",".join(str(r.get(k,"")) for k in "fam name mkt n win rr R aR t bp tbp yrs top5".split())+"\n")
    if show: print("  ".join(f"{k} {v}" for k,v in r.items() if k!="fam"))
    return r
def placebo(b,sig,T0=None,reps=10,seed=1,**kw):
    """The same orders on other random days at the same clock time, distances kept in percent. Mean R of each repeat: your rule must beat these."""
    rng=np.random.default_rng(seed); pos={}; m=b.m.values
    for q in np.unique(m[sig.i.values]): pos[q]=np.flatnonzero(m==q)
    c=b.c.values; out=[]
    for _ in range(reps):
        s=sig.copy(); ni=np.array([rng.choice(pos[m[i]]) for i in sig.i.values]); f=c[ni]/c[sig.i.values]; s["i"]=ni
        for k in("stop","target","limit","trail"):
            if k in s: s[k]=s[k].values*f
        out.append(run(b,s,**kw).aR.mean())
    return np.array(out)
def lookahead(signals,mkt,cuts=12,seed=3):
    """signals(mkt,cut) -> (b,sig). Cuts the data right after random order bars (and at random times): all orders so far must stay exactly the same. Returns the number of differences (must be 0)."""
    u=raw(mkt)[0]; rng=np.random.default_rng(seed); b0,s0=signals(mkt,None); bad=0; cols=[k for k in("i","d","stop","target","limit","expm","maxm","flat","trail","be") if k in s0]
    si=s0.i.values[(s0.i.values>len(b0)//4)&(s0.i.values<len(b0)-2)]; at=u[b0.i1.values[rng.choice(si,min(cuts,len(si)),replace=False)].astype(int)]+1
    for cut in np.r_[at,rng.choice(u[len(u)//3:],4)]:
        b1,s1=signals(mkt,int(cut)); N=len(b1); x=s0[s0.i<N][cols].sort_values(cols).reset_index(drop=True); y=s1[s1.i<N][cols].sort_values(cols).reset_index(drop=True)
        bad+=abs(len(x)-len(y)) if len(x)!=len(y) else int((~np.isclose(x.astype(float),y.astype(float),equal_nan=True,rtol=1e-9)).any(axis=1).sum())
    return bad
