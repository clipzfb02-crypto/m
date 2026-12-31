"""4h DOL targets, futures 2022-26, redone with the SHOWN target (31 Dec 2026). The first run of this test (24-31 Dec) read each side's best level instead of the held target.
Same rules as that run; nothing is chosen here. Equal stop: is the target or its mirror level touched first?"""
import json,gzip,csv,sys,numpy as np
S,D=sys.argv[1:3]
def go(s,frm=0):
    d=json.load(open(f"{S}/f_{s}_0.json")); p=d['plots']; g=lambda k:np.array([np.nan if v is None else v for v in next((x['data'] if isinstance(x,dict) and 'data' in x else x.get('values') if isinstance(x,dict) else x) for n,x in p.items() if n.startswith(k))],float)
    r=list(csv.DictReader(gzip.open(f"{D}/{s}_4h.csv.gz",'rt'))); n=len(r)
    h,l,c,t=[np.array([float(x[k]) for x in r]) for k in('high','low','close','time')]
    # a last forming bar may be absent from the plots
    sd,dol,qi=g("DOL side"),g("SHOWN price"),g("SHOWN id"); assert len(sd)<=n; n=len(sd); ev=[]
    for i in range(n-1):
        if not np.isfinite(dol[i]) or t[i]<frm: continue
        if i and qi[i]==qi[i-1]: continue
        T=dol[i]; m=2*c[i]-T; q=sd[i]
        if (T-c[i])*q<=0: continue
        out=None; reach=None
        for j in range(i+1,n):
            a=h[j]>=T if q>0 else l[j]<=T; b=l[j]<=m if q>0 else h[j]>=m
            if out is None and (a or b): out=(0.5 if a and b else 1. if a else 0.)
            if a and reach is None: reach=j-i
            if out is not None and (reach is not None or j-i>=60): break
        full=i+60<n
        ev.append((t[i]//(7*864e5),out,None if not full and reach is None else (reach is not None and reach<=60),abs(T-c[i])))
    return ev
def rep(nm,ev):
    o=[(w,x) for w,x,_,_ in ev if x is not None]; w=np.array([a for a,_ in o]); x=np.array([b for _,b in o]); R=[r for *_,r,_ in ev if r is not None]
    amb=(x==.5).sum(); u=np.unique(w); ix=[np.where(w==k)[0] for k in u]; rg=np.random.default_rng(1)
    b=[x[np.concatenate([ix[k] for k in rg.integers(0,len(u),len(u))])].mean() for _ in range(2000)]
    print(f"{nm}: targets {len(ev)}, decided {len(x)}, same-bar both {amb}, target first {100*x.mean():.1f} (95% {100*np.quantile(b,.025):.1f}-{100*np.quantile(b,.975):.1f}), counted as loss {100*(x==1).mean():.1f}; touched within 60 bars {100*np.mean(R):.1f} of {len(R)}; median distance {np.median([e[3] for e in ev]):.0f}")
E1=go("NQL"); E2=go("NQ",1765494000001); rep("NQ Dec22-Dec25",E1); rep("NQ Dec25-Apr26",E2); rep("NQ all",E1+E2); rep("ES",go("ES"))
