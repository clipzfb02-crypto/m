"""4h DOL targets, futures 2022-26, redone with the SHOWN target (31 Dec 2026). The first run of this test (24-31 Dec) read each side's best level instead of the held target.
Same rules as that run; nothing is chosen here. Tight stops, followed on 5m bars; 1 point of cost."""
import json,gzip,csv,sys,numpy as np
S,D=sys.argv[1:3]
L=lambda f:[np.array(z,float) for z in zip(*[(x['time'],x['open'],x['high'],x['low'],x['close']) for x in csv.DictReader(gzip.open(f"{D}/{f}",'rt'))])]
t4,o4,h4,l4,c4=L("NQL_4h.csv.gz"); t,o,h,l,c=L("NQL_5m.csv.gz")
d=json.load(open(f"{S}/f_NQL_0.json"))['plots']
def g(k):
    x=next(v for n,v in d.items() if n.startswith(k)); x=x if isinstance(x,list) else x.get('data',x.get('values')); return np.array([np.nan if v is None else v for v in x],float)
sd,dol,qi=g("DOL side"),g("SHOWN price"),g("SHOWN id"); n=len(sd)
E=[]; mis=0
for i in range(1,n-1):
    if not np.isfinite(dol[i]) or qi[i]==qi[i-1] or (dol[i]-c4[i])*sd[i]<=0: continue
    k=np.searchsorted(t,t4[i]+4*36e5)
    if k==0 or k>=len(t)-1: continue
    if abs(c[k-1]-c4[i])>.01: mis+=1; continue
    E.append((k,sd[i],c4[i],dol[i],t4[i]//(7*864e5)))
print("targets",len(E),"price mismatch skipped",mis,"dist median",np.median([abs(x[3]-x[2]) for x in E]))
rg=np.random.default_rng(1)
def run(stop,lab):
    R=[];W=[];win=amb=0
    for k,q,e,T,w in E:
        s=stop(abs(T-e)); 
        if s<5: continue
        e2=min(len(t),k+60*48); H,Lw=h[k:e2],l[k:e2]
        a=(H>=T) if q>0 else (Lw<=T); b=(Lw<=e-s) if q>0 else (H>=e+s)
        ia=a.argmax() if a.any() else 10**9; ib=b.argmax() if b.any() else 10**9
        if ia==ib==10**9:
            if k+60*48>len(t): continue
            r=(c[e2-1]-e)*q/s
        elif ia<ib: r=abs(T-e)/s; win+=1
        else: 
            amb+=ia==ib; x=o[k+ib]; r=min(-1.,(x-e)*q/s)
        R.append(r-1./s); W.append(w)
    R=np.array(R);W=np.array(W);u=np.unique(W);ix=[np.where(W==v)[0] for v in u]
    b=[R[np.concatenate([ix[j] for j in rg.integers(0,len(u),len(u))])].mean() for _ in range(2000)]
    m=0;p=0
    for r in R: p=p+1 if r<=0 else 0; m=max(m,p)
    print(f"{lab}: trades {len(R)}, win {100*win/len(R):.1f}, same candle {amb}, avg R {R.mean():+.3f} [{np.quantile(b,.025):+.3f},{np.quantile(b,.975):+.3f}], longest losing run {m}")
for p in (10,20,30,50): run(lambda x,p=p:p,f"stop {p} pts")
for f in (.1,.2,.33,.5,1): run(lambda x,f=f:f*x,f"stop {f} of distance")
