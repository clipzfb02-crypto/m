"""TP1, a nearer first target (DEV-110). The rule and the limits are in VALIDATION_PLAN DEV-110, written before any result.
usage: tp1.py OUT_FOLDER OLD_FOLDER   OUT: f5_*, n5_*, f4_* runs of the script with probe plots; OLD: the 5m and 4h candle files of DEV-107.
Every number is rebuilt here from candles and the plotted prices; the script's own counters are only compared with it.
Not checked here (read only): that the level nearest halfway was picked, and that there was none when halfway was used."""
import sys,json,glob,os,numpy as np,pandas as pd
from scipy.stats import norm
O,L=sys.argv[1:3]
def load(f):
    p=json.load(open(f))["plots"]; g=lambda s:np.array([np.nan if v is None else v for v in next((x if isinstance(x,list) else x.get("data",x.get("values"))) for q,x in p.items() if q.startswith(s))],float)
    n=os.path.basename(f)[:-5]; k=n.split("_")[1]; c=[x for x in(f"{L}/s5_{k}.csv",f"{O}/../s5_{k}.csv",f"{L}/t4_{k}.csv") if os.path.exists(x)][0]; b=pd.read_csv(c)
    return n,b,{a:g(s) for a,s in dict(sd="DOL side",P="SHOWN price",id="SHOWN id",tp="TP1 price",hit="X tpHit",why="X why",half="X half",atr="X atr",sdv="X potSd",eN="X endN",eR="X endR",tN="X tpN",tR="X tpR").items()}
def mk(n): return "S&P 500" if n.split("_")[1][:3] in("d","e","f","l","m","n","HES") else "Nasdaq 100"
def study(f,w=600,H=60):
    n,b,x=load(f); N=min(len(b),len(x["sd"])); h,l,c=(b[q].values[:N] for q in("high","low","close")); q=np.nan_to_num(x["id"][:N],nan=-1); e=np.flatnonzero(np.r_[False,q[1:]!=q[:-1]]); T=[];R=[]; bad=0
    for j,a in enumerate(e):
        if q[a]<0: continue
        z=e[j+1] if j+1<len(e) else N; s=np.sign(x["sd"][a]); P=x["P"][a]; t=x["tp"][a]; D=(P-c[a])*s; ended=j+1<len(e)
        up=(lambda p,i,k:(h[i:k]>p).any() if s>0 else (l[i:k]<p).any())
        last=min(z+1,N); rd=any((h[i]>x["P"][i-1]) if s>0 else (l[i]<x["P"][i-1]) for i in range(a+1,last))   # the price shown on the bar before, as the script tests it
        ht=np.isfinite(t) and up(t,a+1,last); bad+=int(np.isfinite(t) and not (x["tp"][a:z]==t).all()); d=D/x["atr"][a]
        if np.isfinite(t): bad+=int(abs((t-c[a])*s-D/2)>.13 if x["half"][a] else not (D/3-1e-6<=(t-c[a])*s<=2*D/3+1e-6)); bad+=int(d<1)
        else: bad+=int(d>=1)
        if a<w: continue
        row=dict(n=n,m=mk(n),a=a,life=z-a,ended=ended,d=d,has=np.isfinite(t),half=x["half"][a],rd=rd,ht=ht,why=x["why"][z] if ended else np.nan,why0=x["why"][a])
        if np.isfinite(t) and D>0:
            g=(t-c[a])*s
            for nm,S in(("eq",D),("hf",D/2)):   # stop S: touched = lost; a target must be passed; both in one bar = lost
                i=slice(a+1,N); fa=(h[i]-c[a]) if s>0 else (c[a]-l[i]); ag=(c[a]-l[i]) if s>0 else (h[i]-c[a]); F=lambda v:(np.flatnonzero(v)[:1].tolist() or [1<<40])[0]
                so,dp,tt=F(ag>=S),F(fa>D),F(fa>g)
                row[nm+"_dol"]=np.nan if min(so,dp)>1<<39 else (D/S if dp<so else -1.); row[nm+"_tp"]=np.nan if min(so,tt)>1<<39 else (g/S if tt<so else -1.)
                row[nm+"_mix"]=(row[nm+"_dol"]+row[nm+"_tp"])/2
        T.append(row)
    for i in range(w,N-H):
        t=x["tp"][i]; s=x["sd"][i]
        if np.isfinite(t) and not x["hit"][i] and (t-c[i])*s>0 and np.isfinite(x["sdv"][i]):
            R.append((mk(n),2*norm.cdf(-np.clip(abs(t-c[i])/x["atr"][i],.25,6)/x["sdv"][i]),(h[i+1:i+H+1].max()>t) if s>0 else (l[i+1:i+H+1].min()<t)))
    k=[int(x[v][N-1]) for v in("eN","eR","tN","tR")]
    al=[]   # all ended targets from the first bar, to compare with the script's counters
    for j,a in enumerate(e):
        if q[a]>=0 and j+1<len(e):
            z=e[j+1]; s=np.sign(x["sd"][a]); t=x["tp"][a]; al.append((x["why"][z]==2,np.isfinite(t),np.isfinite(t) and ((h[a+1:z+1]>t).any() if s>0 else (l[a+1:z+1]<t).any())))
    al=np.array(al,int); first=int(q[0]>=0); mine=[len(al)+first,al[:,0].sum(),al[:,1].sum(),al[:,2].sum()]
    return pd.DataFrame(T),pd.DataFrame(R,columns=["m","p","y"]),bad,(k,mine)
def pot(nm,r):
    g=r.p.mean()-r.y.mean(); t=r.groupby(np.minimum((r.p*10).astype(int),9)).agg(n=("p","size"),p=("p","mean"),y=("y","mean")); t=t[t.n>=300]; w=(t.p-t.y).abs().max(); ok=abs(g)<=.03 and w<=.08; print(f"  PoT {nm:11s} bars {len(r):6d} said {r.p.mean():.3f} seen {r.y.mean():.3f} worst tenth {w:.2f} {'pass' if ok else 'FAIL'}"); return ok
if __name__=="__main__":
    for g,t in(("f5","5m, the 8 pieces"),("n5","5m, 6 new pieces"),("f4","4h, 7 pieces")):
        S=[study(f) for f in sorted(glob.glob(f"{O}/{g}_*.json"))]; assert len(S)==dict(f5=8,n5=6,f4=7)[g],len(S); A=pd.concat([s[0] for s in S]); R=pd.concat([s[1] for s in S]); E=A[A.ended&A.has]; p=100*E.ht.mean(); q=100*E.rd.mean()
        print(f"{t}: targets {len(A)}, with TP1 {A.has.mean():.0%}, halfway price used {A[A.has].half.mean():.0%} | rule breaks {sum(s[2] for s in S)} | counters script/mine {[s[3] for s in S if s[3][0]!=s[3][1]]}")
        print(f"  same {len(E)} ended targets: TP1 reached {p:.1f}, target reached {q:.1f}, gap {p-q:+.1f} (needs +10) {'PASS' if p-q>=10 else 'FAIL'} | all ended targets reached {100*A[A.ended].rd.mean():.1f} (n {A.ended.sum()})")
        for m,v in E.groupby("m"): print(f"    {m}: TP1 {100*v.ht.mean():.1f}, target {100*v.rd.mean():.1f} (n {len(v)})")
        for s in("eq","hf"):
            for k in("dol","tp","mix"):
                v=A[f"{s}_{k}"].dropna(); print(f"  stop {'= target distance' if s=='eq' else '= half of it     '} {dict(dol='all at the target',tp='all at TP1',mix='half and half')[k]:18s} won {100*(v>0).mean():.1f} of 100, average {v.mean():+.3f} R (± {1.96*v.std()/len(v)**.5:.3f}, too narrow: trades overlap), n {len(v)}")
        u=A[A.ended]; print("  why ended:",{k:f"{100*(u.why==i).mean():.0f}" for k,i in dict(reached=2,removed=3,band=4,replaced=5).items()}); print("  reached by start distance:",{str(k):(f"{100*v.rd.mean():.0f}",len(v)) for k,v in u.groupby(pd.cut(u.d,[0,.5,1,1.5,2,3,4,7]),observed=True)})
        if g!="f4": ok=[pot(m,v) for m,v in R.groupby("m")]+[pot("both",R)]; print("  PoT on TP1:","SHOW" if all(ok) else "HIDE")
