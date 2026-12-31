"""A COMMON SWEEP AND GAP SETUP (full rule: sweep_setup_rule.md). RULE FIXED BEFORE ANY RESULT, 31 Dec 2026.
In short: a level (previous day, Asia, London high/low) is swept in 02:00-05:00 or 08:30-11:00 New York and the sweep bar closes back inside; within 6 bars a
1.5 ATR body leaves a three-bar gap the other way; limit at the gap's near edge, 12 bars; stop 2 ticks beyond the sweep's extreme; target 1R (A) or 2R (B), out at 16:00.
8 tests (filters none, PD, BIAS, both x targets A, B) on Nasdaq 100 + S&P 500 pooled; find 2010-2016, confirm 2017-2022, final on futures only if confirmed. Plus question S.

READINGS, written down before any result:
 1 Trading day = New York time + 6 h, date. Previous day = the last earlier trading day that has bars (Friday for Monday). Asia = bars opening 18:00..23:55, usable from the 00:00 bar;
   London = bars opening 02:00..04:55, usable from the 05:00 bar; previous day usable from 18:00. No bars in a session = no level.
 2 "Beyond" is strict (high > level, low < level). A level is used up by the first bar beyond it, in or out of the windows. "Closes back inside" is strict (close < level for a high).
 3 If a bar takes any high level and any low level for the first time, it is ignored (all those levels are used up). Several levels on one side in one bar = one setup; it needs at least one level closed back inside.
 4 ATR of bar j = mean true range of bars j-14..j-1. Body and gap of step 4 are both measured with the ATR of the middle bar k (k = sweep+1..sweep+6; the bar before k may be the sweep bar).
   Gap complete = close of k+1. No trade if any bar sweep+1..k+1 trades strictly beyond the sweep bar's extreme.
 5 Order lives in bars k+2..k+13 of the file, same trading day, bar opening 15:50 at the latest. Near edge = high of k+1 for a short, low of k+1 for a long. Fill always at the limit price, also when the bar opens past it
   (if it opens past the sweep's extreme the order could not be cancelled in time: it counts as filled, and as a loss).
 6 "Extreme from the sweep bar to the fill" = up to the bar BEFORE the fill bar (the fill bar's own extreme is not known at the fill). As a trade beyond the sweep's extreme cancels the setup, the stop = sweep bar extreme + 2 ticks.
 7 Stop and target are hit by a touch (the target by a touch is the kinder reading). A bar that opens past the stop exits at its open. Early-close days: out at the close of the last bar opening before 16:00.
 8 PD: range of the 288 bars ending with k+1 (order placement); entry strictly above/below its middle. BIAS: 1 h bars on New York clock hours; swing = high strictly above the 3 bars on each side (mirror for lows);
   break = a 1 h CLOSE beyond the latest confirmed, not yet broken swing; only 1 h bars finished when the order is placed. No break yet = filter not met.
 9 Filters are applied first, then one trade at a time per market: an order that would fill while a trade is open, or in the bar where it ends, is dropped; same fill bar = the earlier sweep.
10 Weeks = trading weeks (Monday date); both markets of a week are drawn together; p = share of 4,000 draws with mean <= 0. Find = trading days up to 31 Dec 2016.
11 Target share = share of trades that hit the target (1R in A, 2R in B).
12 Random entry: for each unfiltered trade 20 random bars of the same market and calendar month in the same window (night or morning) as its sweep, random side, entry at the bar's open, same R in points, same exits
   (here the target may also be hit in the first bar, as the entry is at its open; stop first), same cost.
13 S: "became the target" = bar b with dol_new. With the setup = the gap of steps 1-4 (no order, stop or filter needed) completed in bar b-24..b-1 in the target's direction. Scored as in dol_long.py / z.hit (prices scaled per year to
   a median of 15,000, targets under 4 points and ties left out, 60 bars). Find = 2012, 2014, 2016; confirm = 2018, 2020, 2022. Needs p < 0.05 two-sided and 200 with-setup targets in each period, the same sign in both periods and both markets."""
import sys,os,numpy as np,pandas as pd
S="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"; OUT=S+"/notes/a"; T=.25; COST={"NQ":1.,"ES":.5}; TESTS=[(f,m) for f in("none","PD","BIAS","both") for m in(1,2)]
class M: pass
def prep(d,name):
    x=M(); x.name=name; x.t=d.time.values.astype(np.int64); x.o,x.h,x.l,x.c=[d[k].values.astype(float) for k in("open","high","low","close")]; assert (np.diff(x.t)>0).all()
    ny=pd.to_datetime(d.time,unit="ms",utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None); x.ny=ny.values; s=(ny+pd.Timedelta(hours=6)); x.day=s.values.astype("datetime64[D]"); x.m=(s.dt.hour*60+s.dt.minute).values  # minutes since 18:00
    pc=np.r_[np.nan,x.c[:-1]]; tr=np.fmax(x.h-x.l,np.fmax(abs(x.h-pc),abs(x.l-pc))); x.atr=pd.Series(tr).rolling(14).mean().shift(1).values
    x.mid=(pd.Series(x.h).rolling(288).max().values+pd.Series(x.l).rolling(288).min().values)/2
    x.win=np.where((x.m>=480)&(x.m<660),1,np.where((x.m>=870)&(x.m<1020),2,0))
    x.b=np.r_[0,np.flatnonzero(np.diff(x.day.astype(int)))+1,len(x.t)]
    x.lastday=np.zeros(len(x.t),int)
    for a,b in zip(x.b[:-1],x.b[1:]): x.lastday[a:b]=a+np.searchsorted(x.m[a:b],1320)-1
    # bias at the close of each 5 m bar
    H=pd.DataFrame(dict(k=ny.dt.floor("h").values,h=x.h,l=x.l,c=x.c)).groupby("k").agg(h=("h","max"),l=("l","min"),c=("c","last")); hh,hl,hc=H.h.values,H.l.values,H.c.values; n=len(H); B=np.zeros(n); sh=sl=np.nan; cur=0
    for j in range(n):
        if hc[j]>sh: cur=1; sh=np.nan
        if hc[j]<sl: cur=-1; sl=np.nan
        p=j-3
        if p>=3:
            if hh[p]>max(hh[p-3:p].max(),hh[p+1:p+4].max()): sh=hh[p]
            if hl[p]<min(hl[p-3:p].min(),hl[p+1:p+4].min()): sl=hl[p]
        B[j]=cur
    end=ny.values+np.timedelta64(5,"m"); j=np.searchsorted(H.index.values+np.timedelta64(1,"h"),end,side="right")-1; x.bias=np.where(j>=0,B[np.maximum(j,0)],0); return x
def setups(x):
    """steps 1-4: (sweep bar, side, middle bar, near edge, extreme, level names)"""
    out=[]; ph=pl=None
    for a,b in zip(x.b[:-1],x.b[1:]):
        h,l,m=x.h[a:b],x.l[a:b],x.m[a:b]; L=[]
        if ph is not None: L+=[(1,ph,0,"PDH"),(-1,pl,0,"PDL")]
        for n,s,e in(("Asia",0,360),("London",480,660)):
            i,j=np.searchsorted(m,[s,e])
            if j>i: L+=[(1,h[i:j].max(),j,n+"H"),(-1,l[i:j].min(),j,n+"L")]
        ph,pl=h.max(),l.min(); ev={}
        for sg,p,j,n in L:
            q=(h[j:]>p) if sg>0 else (l[j:]<p)
            if q.any(): ev.setdefault(a+j+int(q.argmax()),[]).append((sg,p,n))
        for s in sorted(ev):
            E=ev[s]; sg=E[0][0]
            if not x.win[s] or any(e[0]!=sg for e in E): continue
            N=[n for _,p,n in E if (x.c[s]-p)*sg<0]
            if not N: continue
            d=-sg; X=x.h[s] if d<0 else x.l[s]
            for k in range(s+1,s+7):
                if k+1>=b: break
                if ((x.h[s+1:k+2]>X) if d<0 else (x.l[s+1:k+2]<X)).any(): break
                g=(x.l[k-1]-x.h[k+1]) if d<0 else (x.l[k+1]-x.h[k-1])
                if (x.c[k]-x.o[k])*d>=1.5*x.atr[k] and g>0 and g>=.1*x.atr[k]: out.append((s,d,k,x.h[k+1] if d<0 else x.l[k+1],X,"+".join(N))); break
    return out
def leave(x,i,d,e,stop,mult,first=False):
    R=(e-stop)*d; tg=e+d*mult*R; z=x.lastday[i]+1; h,l=x.h[i:z],x.l[i:z]; hs=(l<=stop) if d>0 else (h>=stop); ht=(h>=tg) if d>0 else (l<=tg)
    if not first: ht[0]=False
    a=hs|ht
    if not a.any(): return (x.c[z-1]-e)*d/R,z-1,"time"
    j=int(a.argmax())
    if hs[j]: q=stop if j==0 else (min(stop,x.o[i+j]) if d>0 else max(stop,x.o[i+j])); return (q-e)*d/R,i+j,"stop"
    return float(mult),i+j,"target"
def orders(x):
    """steps 5, 6 and the filters: every order that would fill"""
    F=[]; cnt=dict(setups=0,nofill=0,small=0,openpast=0)
    for s,d,k,e,X,n in setups(x):
        cnt["setups"]+=1; f=None; stop=X-d*2*T
        if (e-stop)*d<4*T: cnt["small"]+=1; continue
        for i in range(k+2,k+14):
            if i>=len(x.t) or x.day[i]!=x.day[s] or x.m[i]>1310: break
            if (x.l[i]<=e-T) if d>0 else (x.h[i]>=e+T): f=i; break
        if f is None: cnt["nofill"]+=1; continue
        cnt["openpast"]+=(x.o[f]-X)*d<0; F.append((f,s,d,k,e,stop,int((x.mid[k+1]-e)*d>0),int(x.bias[k+1]==d),n))
    return sorted(F),cnt
def run(x,F,flt,mult):
    free=-1; out=[]
    for f,s,d,k,e,stop,pd_,bi,n in F:
        if f<=free or (flt in("PD","both") and not pd_) or (flt in("BIAS","both") and not bi): continue
        r,j,why=leave(x,f,d,e,stop,mult); free=j; R=(e-stop)*d; out.append((x.name,x.t[s],x.t[f],d,e,stop,r,pd_,bi,r-COST[x.name]/R,R,why,x.day[s],x.win[s],n,s,k,f,j))
    return pd.DataFrame(out,columns="market sweep_time_ms fill_time_ms side entry stop r_gross pd bias r_net R why day win level s k f j".split())
def week(day): d=np.asarray(day).astype("datetime64[D]").astype(int); return (d+3)//7
def boot(v,w,seed=1): u,ix=np.unique(w,return_inverse=True); g=np.random.default_rng(seed).integers(0,len(u),(4000,len(u))); return np.bincount(ix,v)[g].sum(1)/np.bincount(ix)[g].sum(1)
def line(g):
    if not len(g): return dict(n=0)
    b=boot(g.r_net.values,week(g.day)); return dict(n=len(g),gross=round(g.r_gross.mean(),4),net=round(g.r_net.mean(),4),target_share=round((g.why=="target").mean(),4),time_exit=round((g.why=="time").mean(),4),p=float((b<=0).mean()),lo95=round(np.percentile(b,2.5),3),hi95=round(np.percentile(b,97.5),3),medR=g.R.median())
def random_entry(x,g,mult,draws=20,seed=5):
    rng=np.random.default_rng(seed); mo=x.day.astype("datetime64[M]").astype(int); key=mo*10+x.win; idx=np.flatnonzero(x.win>0); idx=idx[np.argsort(key[idx],kind="stable")]; ks=key[idx]; A=np.zeros((len(g),draws)); W=np.zeros((len(g),draws))
    for a,(dy,w,R) in enumerate(zip(g.day.values,g.win.values,g.R.values)):
        q=int(np.datetime64(dy,"M").astype(int))*10+w; i0,i1=np.searchsorted(ks,[q,q+1])
        for b in range(draws): i=idx[rng.integers(i0,i1)]; d=1 if rng.random()<.5 else -1; e=x.o[i]; r,_,why=leave(x,i,d,e,e-d*R,mult,True); A[a,b]=r; W[a,b]=why=="target"
    return A,A-(COST[x.name]/g.R.values)[:,None],W
def eye(x,t,n=3):
    if len(t)<n: return print("no such trade")
    for _,r in t.iloc[np.linspace(0,len(t)-1,n+2).astype(int)[1:-1]].iterrows():
        print(f"\n--- {r.market} {'LONG' if r.side>0 else 'SHORT'} swept {r.level}: entry {r.entry} stop {r.stop} R {r.R} result {r.r_gross:.3f} ({r.why}) pd {r.pd} bias {r.bias}"); a=x.b[np.searchsorted(x.b,r.s,side="right")-1]; b=r.s; day=slice(a,b); prev=slice(x.b[np.searchsorted(x.b,a)-1],a); m=x.m[day]
        q=lambda k:(x.h[day][k].max(),x.l[day][k].min()) if k.any() else None; print("prev day H/L",x.h[prev].max(),x.l[prev].min(),"Asia",q(m<360),"London",q((m>=480)&(m<660)) if x.m[r.s]>=660 else "-","| day so far before the sweep",(x.h[day].max(),x.l[day].min()))
        for i in range(r.s-2,min(r.j,r.f+14)+1): print(str(x.ny[i])[:16],x.o[i],x.h[i],x.l[i],x.c[i],f"atr {x.atr[i]:.2f} body/atr {(x.c[i]-x.o[i])/x.atr[i]:+.2f}",*[n for n,k in(("SWEEP",r.s),("MIDDLE",r.k),("GAP DONE",r.k+1),("FILL",r.f),("EXIT",r.j)) if k==i])
LONG={"NQ":S+"/h4/long/HNQ_5m.csv","ES":S+"/h4/long/HES_5m.csv"}
def q_S(X):
    L=S+"/flow/long"; Z=S+"/dist/z"; C=OUT+"/dol_targets.pkl"; V=[]
    if not os.path.exists(C):
        import glob; a0=sys.argv; sys.argv=["x",Z]; ns={}; exec(open(Z+"/build.py").read().split("x=full(")[0],ns); sys.argv=a0
        for s in("NQ","ES"):
            for y in(2012,2014,2016,2018,2020,2022):
                d=ns["full"](sorted(p for p in glob.glob(f"{L}/rec/{s}_{y}_??"))); K=15000/d.close.median(); h,l,c=[(d[k]*K).values for k in("high","low","close")]; P=(d.dol*K).values; sd=d.dolside.values; n0=len(V); ndec=0
                for b in np.flatnonzero(d.dol_new.values.astype(bool)):
                    w=(P[b]-c[b])*sd[b]
                    if not w>=4 or b+61>len(c): continue
                    Mi=c[b]-sd[b]*w; H,Lo=h[b+1:b+61],l[b+1:b+61]; A=(H>=P[b]) if sd[b]>0 else (Lo<=P[b]); B=(Lo<=Mi) if sd[b]>0 else (H>=Mi); i=A.argmax() if A.any() else 60; j=B.argmax() if B.any() else 60
                    if i==j and i<60: continue
                    V.append((s,y,d.time.values[b],sd[b],(i<j)*1.-(j<i),d.close.values[b]))
                e=np.array([v[4] for v in V[n0:]]); print("targets",s,y,len(e),"edge",round(e.mean(),3),flush=True)
        pd.DataFrame(V,columns="market year time side e close".split()).to_pickle(C)
    t=pd.read_pickle(C); w=np.zeros(len(t),bool); bar=np.zeros(len(t),int)
    for s,x in X.items():
        k=np.flatnonzero(t.market.values==s); i=np.searchsorted(x.t,t.time.values[k]); assert (x.t[i]==t.time.values[k]).all(),"bars differ"; print(s,"share of targets with the same close in both files",round(float((x.c[i]==t.close.values[k]).mean()),5)); bar[k]=i
        done={d:np.array(sorted(q[2]+1 for q in setups(x) if q[1]==d)) for d in(1,-1)}
        for d in(1,-1): z=k[t.side.values[k]==d]; w[z]=np.searchsorted(done[d],bar[z],side="left")>np.searchsorted(done[d],bar[z]-24,side="left")
    t["w"]=w; dy=pd.to_datetime(t.time,unit="ms",utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)+pd.Timedelta(hours=6); t["wk"]=week(dy.values)
    for nm,q in(("find 2012/14/16",t.year<=2016),("confirm 2018/20/22",t.year>2016)):
        for mk in("NQ","ES","pooled"):
            g=t[q&((t.market==mk)|(mk=="pooled"))]; u,ix=np.unique(g.wk,return_inverse=True); G=np.random.default_rng(1).integers(0,len(u),(4000,len(u))); f=lambda k:np.bincount(ix[k],g.e.values[k],len(u))[G].sum(1)/np.maximum(np.bincount(ix[k],minlength=len(u))[G].sum(1),1); k=g.w.values; b=f(k)-f(~k); D=g.e[k].mean()-g.e[~k].mean()
            print("S",nm,mk,"with",int(k.sum()),"edge",round(g.e[k].mean(),4),"others",int((~k).sum()),"edge",round(g.e[~k].mean(),4),"difference",round(D,4),"95%",np.percentile(b,[2.5,97.5]).round(4).tolist(),"p two-sided",round(min(1,2*min((b<=0).mean(),(b>=0).mean())),4),flush=True)
def main(mode):
    if mode=="slice":
        d=pd.read_csv(LONG["NQ"]); t0,t1=[pd.Timestamp(q,tz="UTC").value//10**6 for q in("2014-01-01","2014-04-01")]; x=prep(d[(d.time>=t0)&(d.time<t1)].reset_index(drop=True),"NQ"); F,c=orders(x); t=run(x,F,"none",1); print(len(x.t),"bars",c,"trades",len(t)); eye(x,t); return
    X={s:prep(pd.read_csv(p),s) for s,p in LONG.items()}
    if mode=="S": return q_S(X)
    F={}
    for s,x in X.items(): F[s],c=orders(x); print(s,len(x.t),"bars",str(x.ny[0])[:16],str(x.ny[-1])[:16],"trading days",len(x.b)-1,"| orders:",c)
    for s,x in X.items():  # look-ahead check: cutting the later bars must not change earlier orders
        for cut in(70001,300007,600011):
            d=pd.DataFrame(dict(time=x.t,open=x.o,high=x.h,low=x.l,close=x.c)).iloc[:cut]; G,_=orders(prep(d,s)); assert G==[f for f in F[s] if f[0]<cut],"look-ahead"
    print("look-ahead check on 6 cuts: ok"); P=[]; pd.set_option("display.width",250); pd.set_option("display.max_columns",30); allt={}
    end=np.datetime64("2016-12-31"); yrs={"find":6.13,"confirm":6.0}
    for f,m in TESTS:
        t=pd.concat([run(x,F[s],f,m) for s,x in X.items()],ignore_index=True); allt[f,m]=t
        for per,q in(("find",t.day.values<=end),("confirm",t.day.values>end)):
            for mk in("NQ","ES","pooled"): P.append(dict(test=f+(" 1R" if m==1 else " 2R"),period=per,market=mk,**line(t[q&((t.market==mk)|(mk=="pooled"))])))
    R=pd.DataFrame(P); R["per_year"]=[round(n/yrs[p],1) for n,p in zip(R.n,R.period)]; print(R.to_string()); R.to_csv(OUT+"/table.csv",index=False)
    g=lambda te,pe,mk:R[(R.test==te)&(R.period==pe)&(R.market==mk)].iloc[0]; found=[te for te in R.test.unique() if g(te,"find","pooled").p<.05 and all(g(te,"find",k).net>0 for k in("NQ","ES","pooled"))]; print("FOUND",found)
    ps=sorted((g(te,"confirm","pooled").p,te) for te in found); go=True; conf=[]
    for i,(p,te) in enumerate(ps):
        go=go and p<.05/(len(ps)-i)
        if go and all(g(te,"confirm",k).net>0 for k in("NQ","ES","pooled")) and g(te,"confirm","pooled").n>=100: conf.append(te)
    print("CONFIRMED",conf)
    t=allt["none",1]; t[["market","sweep_time_ms","fill_time_ms","side","entry","stop","r_gross","pd","bias"]].to_csv(OUT+"/trades.csv",index=False); print("trades.csv",len(t)); print("by year, net R, none 1R:",t.groupby([t.day.values.astype("datetime64[Y]").astype(int)+1970,"market"]).r_net.agg(["size","mean"]).round(3).unstack().to_string())
    for m in(1,2):
        for per,k in(("find",0),("confirm",1)):
            D={}
            for s,x in X.items(): u=allt["none",m]; u=u[(u.market==s)&((u.day.values>end)==bool(k))]; D[s]=random_entry(x,u,m)
            for mk in("NQ","ES","pooled"): A,N,W=[np.concatenate([D[s][i] for s in(("NQ","ES") if mk=="pooled" else (mk,))]) for i in range(3)]; print("random entry",f"{m}R",per,mk,"draws",A.size,"gross",round(A.mean(),4),"net",round(N.mean(),4),"target share",round(W.mean(),4),"| net of the 20 repeats: min",round(N.mean(0).min(),4),"max",round(N.mean(0).max(),4))
if __name__=="__main__": main(sys.argv[1] if len(sys.argv)>1 else "all")
