"""15:55 check by hand from the minute bars: signal prices, no profit figures."""
import numpy as np, pandas as pd, importlib
from common_b import *
END="2022-12-31"
for key,tids in (("SPX500",("t11","t14","t17")),("NAS100",("t12","t13"))):
    d=el.load(key,["time_local","high","low","close"],end=END).set_index("time_local"); M=Minute(key,END); ix=M.dates
    P=lambda q,t:d.loc[q+pd.Timedelta("09:30:00"):q+pd.Timedelta(t)]
    for t in tids:
        v=importlib.import_module(t).run(end=END).variants; a,b=v["c1555"].e_mkt,v["c1559"].e_mkt
        sig=a.index[((a!=0)&(a.shift(fill_value=0)==0)).to_numpy()]; print("==",t,"entries",len(sig),"days on which 15:55 and 15:59 differ",int((a!=b).sum()))
        for r in (sig[5],sig[len(sig)//2],sig[-1]):
            i=ix.get_loc(r)-1; q=ix[i]; x=P(q,"15:54:00"); fin=[P(ix[k],"15:59:00").close.iloc[-1] for k in range(i-199,i)]; p=x.close.iloc[-1]
            s=f"  buy {q.date()} {q.day_name()[:3]} last bar {x.index[-1].time()} p1555 {p:.2f} fill {M.c[i]:.2f} next session {r.date()}"
            if t in ("t13","t14"): s+=f" H {x.high.max():.2f} L {x.low.min():.2f} IBS {(p-x.low.min())/(x.high.max()-x.low.min()):.4f}"
            elif t=="t17": s+=f" previous 15:59 close {fin[-1]:.2f}"
            else:
                ch=np.diff(np.r_[fin[-60:],p])[::-1]; w=.5**np.arange(1,61); u,dn=(np.maximum(ch,0)*w).sum(),(np.maximum(-ch,0)*w).sum()
                s+=f" RSI2 {100*u/(u+dn):.2f} SMA200 {np.mean(fin+[p]):.2f}"
            print(s)
        # Tuesdays that are not a valid session
        if t=="t17": print("  exits not on the next calendar day:",[(str(ix[ix.get_loc(r)-1].date()),str(r.date())) for r in sig if (r-ix[ix.get_loc(r)-1]).days>1])
