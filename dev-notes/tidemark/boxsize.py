# Does a taller box catch more bounces that go on to the target? Same target price for every box size, same-candle doubt = loss, 1 point cost.
import sys,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"."); import pickle,numpy as np,pandas as pd; from cal import sess
A,B,Y=pickle.load(open("abc.pkl","rb")); x=pd.read_csv("vxn.csv",index_col=0,parse_dates=True).iloc[:,0]; rng=np.random.default_rng(7); out=[]; sw=[]; dep=[]; M=(1,1.5,2,3,4)
for nm,d in (("2023-25",A),("2026",Y)):
    pv,day=sess(d); pc=day.c16.shift(1); d=d.copy(); d["hv"]=.035*(d.high.rolling(90,1).max()-d.low.rolling(90,1).min())
    for s,g in d.groupby("sess"):
        if s not in pc.index or not np.isfinite(pc[s]) or len(x[x.index<s])<2: continue
        em=pc[s]*x[x.index<s].iloc[-2]/100/252**.5; o,h,l,c,hv=(g[k].values for k in ("open","high","low","close","hv")); n=len(c)
        lv=[("zone",pc[s]+j*em) for j in (1,0,-1)]+[("random",pc[s]+u*em) for u in rng.uniform(-1.3,1.3,12)]
        for kind,p in lv:
            for D in (.15,.3):
                for m in M:
                    i=1; cnt=0
                    while i<n-3 and cnt<3:
                        b=m*hv[i-1]; sd=1 if c[i-1]>p+b else -1 if c[i-1]<p-b else 0
                        if sd==0 or not (l[i]<=p+b if sd==1 else h[i]>=p-b): i+=1; continue
                        cnt+=1; near=p+sd*b; far=p-sd*b; tg=p+sd*D*em; ent=near if (o[i]-near)*sd>=0 else o[i]
                        if (tg-near)*sd<=2: break
                        H,LL=h[i:],l[i:]
                        if m==1:
                            g0=(H>=tg) if sd==1 else (LL<=tg); g0=g0.copy(); g0[0]=False
                            if g0.any():
                                z0=np.argmax(g0); dp=((p-LL[:z0+1].min()) if sd==1 else (H[:z0+1].max()-p))/hv[i-1]; dep.append((nm,s,kind,D,dp))
                            else: dep.append((nm,s,kind,D,np.nan))
                        bad=(LL<far) if sd==1 else (H>far); good=(H>=tg) if sd==1 else (LL<=tg); good=good.copy(); good[0]=False
                        ib=np.argmax(bad) if bad.any() else 10**6; ig=np.argmax(good) if good.any() else 10**6
                        risk=abs(ent-far)+.25; win=ig<ib; end=min(ib,ig,len(H)-1); pts=(abs(tg-ent) if win else -risk if ib<10**6 else (c[-1]-ent)*sd)-1
                        out.append((nm,s,kind,D,m,win,ib<=ig and ib<10**6,pts,pts/risk,2*b))
                        # goes through the box, then closes back out on the good side within 12 candles: buy that close, stop behind the spike
                        if ib<10**6 and ib<=ig:
                            k=i+ib; e=next((q for q in range(k,min(k+13,n-2)) if (c[q]-near)*sd>0),None)
                            if e is not None and (tg-c[e])*sd>2:
                                st=(l[i:e+1].min()-.25) if sd==1 else (h[i:e+1].max()+.25); H2,L2=h[e+1:],l[e+1:]; bd=(L2<=st) if sd==1 else (H2>=st); gd=(H2>=tg) if sd==1 else (L2<=tg)
                                a=np.argmax(bd) if bd.any() else 10**6; z=np.argmax(gd) if gd.any() else 10**6; rk=abs(c[e]-st); w=z<a; pp=(abs(tg-c[e]) if w else -rk if a<10**6 else (c[-1]-c[e])*sd)-1; sw.append((nm,s,kind,D,m,w,pp,pp/rk))
                        i+=end+1
O=pd.DataFrame(out,columns="per s kind D m win broke pts R tall".split()); S=pd.DataFrame(sw,columns="per s kind D m win pts R".split()); ns={k:O[O.per==k].s.nunique() for k in O.per.unique()}; print(ns)
def t(g): z=g.groupby("s").R.sum(); return z.sum()/np.sqrt((z**2).sum())
for nme,T in (("TOUCH",O),("SWEEP+RECLAIM",S)):
    r=T.assign(pp=T.per,kk=T.kind).groupby(["D","kind","per","m"]).apply(lambda g:pd.Series(dict(n=len(g),per_day=len(g)/ns[g.pp.iloc[0]]/(12/3 if g.kk.iloc[0]=="random" else 1),win=100*g.win.mean(),R=g.R.mean(),t=t(g),pts=g.pts.mean(),**({"tall":g.tall.median()} if "tall" in g else {})))); print(nme); print(r.round(2).to_string())
E=pd.DataFrame(dep,columns="per s kind D dp".split()); E=E[E.per=="2023-25"]
for k,g in E.groupby(["D","kind"]): q=g.dp.dropna(); print("DIP",k,"touches",len(g),"reached target later %.0f%%"%(100*len(q)/len(g)),"of those, lowest point inside a box of size x:",{m:round(100*float((q<=m).mean())) for m in M+(6,8)})
