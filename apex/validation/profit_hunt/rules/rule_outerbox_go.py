"""Outer box, go with the day. When a 5 minute bar between 09:30 and 14:00 is the first to close at least 0.9 expected daily moves away
from yesterday's 16:00 close (just before our outer grey box), enter in that direction. Stop a quarter of an expected move behind. Out at 15:55."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np,pandas as pd,lab
MKT="NAS"; KW={}
def signals(mkt,cut,x=.9,st=.25,m0=570,m1=840,tf=5):
    b=lab.bars(mkt,tf,cut); D=lambda a: pd.DatetimeIndex(a).as_unit("s")
    q=b[(b.m>=570)&(b.m<960)].groupby("day").c.last(); v=lab.vix(); days=D(b.day.values)     # last cash price of each day; VIX
    p=np.searchsorted(D(q.index),days)-1; w=np.searchsorted(D(v.index),days)-1                # both from a day before the trading day
    P=np.where(p>=0,q.values[np.maximum(p,0)],np.nan); E=P*v.values[w]/100/np.sqrt(252)*(1.2 if mkt in("NAS","DAX") else 1.0)
    c=b.c.values; m=b.m.values; z=(c-P)/E; zp=np.r_[np.nan,z[:-1]]
    i=np.flatnonzero((np.abs(z)>=x)&(np.abs(zp)<x)&(m>=m0)&(m<m1)); d=np.sign(z[i]).astype(int)
    return b,pd.DataFrame(dict(i=i,d=d,stop=c[i]-d*st*E[i],flat=955))
NEIGHBOURS=[dict(x=.7),dict(x=.8),dict(x=1.0),dict(x=1.1),dict(st=.2),dict(st=.35),dict(m1=720),dict(m1=900),dict(tf=15)]
