"""At 10:00 New York, half an hour after the cash open, price is more than th expected daily moves away from yesterday's 16:00 close (gap plus opening drive, not given back).
Follow that direction at the next price. Stop half an expected move away, out at 15:55."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/../..")
import numpy as np,pandas as pd,lab
MKT="NAS"; KW={}
def signals(mkt,cut=None,T=600,th=0.75,sx=0.5,flat=955):
    b=lab.bars(mkt,5,cut); m=b.m.values; c=b.c.values; x=b.day.values.astype("M8[D]")
    r=b[(m>=570)&(m<960)].groupby("day").agg(c=("c","last"),n=("o","size"),f=("m","first")); r=r[(r.n>=30)&(r.f==570)]
    p=np.searchsorted(r.index.values.astype("M8[D]"),x)-1; pc=np.where(p>=0,r.c.values[np.maximum(p,0)],np.nan)
    v=lab.vix(); q=np.searchsorted(pd.DatetimeIndex(v.index).values.astype("M8[D]"),x)-1; U=pc*np.where(q>=0,v.values[np.maximum(q,0)],np.nan)/100/252**.5
    i=np.flatnonzero(m==T-5); zz=((c-pc)/U)[i]; k=np.abs(zz)>th; i=i[k]; d=np.sign(zz[k]).astype(int)
    return b,pd.DataFrame(dict(i=i,d=d,stop=c[i]-d*sx*U[i],flat=flat))
NEIGHBOURS=[dict(T=585),dict(T=615),dict(th=.6),dict(th=.9),dict(sx=.35),dict(sx=.7),dict(T=630)]
