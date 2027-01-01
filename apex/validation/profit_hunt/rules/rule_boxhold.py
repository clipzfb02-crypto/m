"""The close back did NOT come: price has closed beyond yesterday's 16:00 close +/- one expected daily move for K+1 five-minute bars in a row (30 minutes after the first close
beyond), the bar before them was not beyond, and it is 09:30 to 15:00 New York. Follow the break at the next price. Stop: a quarter expected move back on the inner side of the level.
Out at 15:55. At most one order per side and day."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/../..")
import numpy as np,pandas as pd,lab
MKT="NAS"; KW={}
def signals(mkt,cut=None,w=1.0,K=6,sx=0.25,a=570,z=900,flat=955):
    b=lab.bars(mkt,5,cut); m=b.m.values; c=b.c.values; day=b.day.values
    r=b[(m>=570)&(m<960)].groupby("day").agg(c=("c","last"),n=("o","size"),f=("m","first")); r=r[(r.n>=30)&(r.f==570)]      # cash sessions (holidays dropped)
    dd=r.index.values.astype("M8[D]"); x=day.astype("M8[D]"); p=np.searchsorted(dd,x)-1; pc=np.where(p>=0,r.c.values[np.maximum(p,0)],np.nan)      # last cash close before this trading day
    v=lab.vix(); q=np.searchsorted(pd.DatetimeIndex(v.index).values.astype("M8[D]"),x)-1; U=pc*np.where(q>=0,v.values[np.maximum(q,0)],np.nan)/100/252**.5
    out=[]
    for s in(1,-1):
        lv=pc+s*w*U; be=(c-lv)*s>0; k=pd.Series(be.astype(float)).rolling(K+1).sum().values==K+1; k&=np.r_[np.zeros(K+1,bool),~be[:-K-1]]
        i=np.flatnonzero(k&(m>=a)&(m<z)); i=i[np.r_[True,x[i[1:]]!=x[i[:-1]]]] if len(i) else i
        out.append(pd.DataFrame(dict(i=i,d=s,stop=lv[i]-s*sx*U[i],flat=flat)))
    return b,pd.concat(out).sort_values("i",kind="stable").reset_index(drop=True)
NEIGHBOURS=[dict(w=.9),dict(w=1.1),dict(w=1.25),dict(K=3),dict(K=9),dict(sx=.15),dict(sx=.35),dict(w=.75)]
