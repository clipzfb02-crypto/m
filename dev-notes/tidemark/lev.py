# do real levels get touched more than the formula says (matched distance)? do zones hold more than random prices?
import os,sys,warnings; warnings.filterwarnings("ignore"); os.chdir(".."); sys.path.insert(0,"."); import pickle,numpy as np,pandas as pd; from scipy.stats import norm; from cal import sess
A,B,Y=pickle.load(open("abc.pkl","rb")); F=pd.read_pickle("lab/F.pkl"); F=F[F.left>.08]; x=pd.read_csv("vxn.csv",index_col=0,parse_dates=True).iloc[:,0]
P2=lambda k:2*(1-norm.cdf(k)); out=[]; zz=[]; rng=np.random.default_rng(1)
for nm,d in (("A",A),("B",B),("Y",Y)):
    pv,day=sess(d); ph=day.h.shift(1); pl=day.l.shift(1); pc=day.c16.shift(1); G=dict(list(d.groupby("sess"))); Q=F[F["set"]==nm]; w=(day.h.rolling(5).max().shift(1),day.l.rolling(5).min().shift(1))
    tr=np.maximum(day.h-day.l,0).rolling(14).mean().shift(1)
    for s,q in Q.groupby("sess"):
        g=G[s]; m=g.m.values;h=g.high.values;l=g.low.values;c=g.close.values;o=g.open.values
        iv=x[x.index<s].iloc[-2]; em=pc[s]*iv/100/252**.5; mid=pc[s]
        base={"prev high":ph[s],"prev low":pl[s],"prev close":pc[s],"top zone":mid+em,"bottom zone":mid-em,"half up":mid+em/2,"half down":mid-em/2,"18:00 open":o[0],"5-day high":w[0].get(s),"5-day low":w[1].get(s)}
        on=m<930; 
        if on.any() and (~on).any(): onh,onl,ro=h[on].max(),l[on].min(),o[~on][0]
        for r in q.itertuples():
            i=np.searchsorted(m,r.k*30)-1; L=dict(base)
            if r.k>=31: L.update({"overnight high":onh,"overnight low":onl,"09:30 open":ro})
            L["day high"]=h[:i+1].max(); L["day low"]=l[:i+1].min()
            for st in (50,100): L[f"round {st} up"]=np.floor(r.c/st)*st+st; L[f"round {st} dn"]=np.ceil(r.c/st)*st-st
            vp=(np.add.accumulate((h+l+c)[:i+1]/3*g.volume.values[:i+1]))[-1]/max(g.volume.values[:i+1].sum(),1); L["vwap"]=vp
            for n,p in L.items():
                if p is None or not np.isfinite(p): continue
                k=(p-r.c)/r.S
                if .1<abs(k)<1.3: out.append((nm,s,r.k,n,abs(k),P2(abs(k)*1/.95),(r.U if k>0 else r.D)>=abs(k)*r.S))
        # zones: first touch from outside; then which comes first, a*em back or a*em through
        for n,p in (("L1",mid+em),("L2",mid),("L3",mid-em),*((f"R{j}",mid+em*u) for j,u in enumerate(rng.uniform(-1.3,1.3,12)))):
            hw=.00018*p; t=np.where((l<=p+hw)&(h>=p-hw))[0]; t=t[t>0]
            if not len(t): continue
            i=t[0]; sd=1 if c[i-1]>p+hw else -1 if c[i-1]<p-hw else 0
            if sd==0 or i>len(c)-6: continue
            for a in (.12,.25):
                D=a*em; H=h[i+1:];LL=l[i+1:]; good=(H>=p+D) if sd==1 else (LL<=p-D); bad=(LL<=p-D) if sd==1 else (H>=p+D)
                ig=np.argmax(good) if good.any() else 10**6; ib=np.argmax(bad) if bad.any() else 10**6
                if ig==ib: continue
                zz.append((nm,s,n[0]+(n[1:] if n[0]=="L" else ""),a,sd,m[i]>=930,ig<ib))
O=pd.DataFrame(out,columns="set sess k lev dist p hit".split()); O["x"]=O.hit-O.p; O["per"]=np.where(O["set"]!="A","2026",np.where(O.sess<"2025","train","2025"))
def t(g): z=g.groupby("sess").x.sum(); return pd.Series({"n":len(g),"said":g.p.mean()*100,"hit":g.hit.mean()*100,"t":z.sum()/np.sqrt((z**2).sum())})
R=O.groupby(["lev","per"]).apply(t).unstack("per"); a=R["hit"]-R["said"]; a.columns=["d_"+c for c in a.columns]; print(pd.concat([a.round(1),R["t"].round(1),R["n"]],axis=1).to_string())
Z=pd.DataFrame(zz,columns="set sess z a side rth hold".split()); Z["per"]=np.where(Z["set"]!="A","2026",np.where(Z.sess<"2025","train","2025"))
print((Z.groupby(["a","z","per"]).hold.agg(["mean","size"]).unstack("per")).round(3).to_string())
O.to_pickle("lab/O.pkl"); Z.to_pickle("lab/Z.pkl")
