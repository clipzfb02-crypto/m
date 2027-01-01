"""Noon trend in a lively market. "Daily move" = mean size of the last 20 cash-close to cash-close moves x 1.25, known before the day.
Only when the daily move is above its own median of the last 250 days. At 12:00 New York: price more than 0.5 daily moves away from yesterday's 16:00 close -> market order the same way, stop 0.3 daily moves, out at 15:55."""
import numpy as np,pandas as pd,lab
MKT="NAS"; KW={}
def signals(mkt,cut=None,T=720,k=.5,ss=.3,nv=250,ns=20,flat=955):
    b=lab.bars(mkt,5,cut).reset_index(drop=True)
    cs=b[(b.m>=570)&(b.m<960)].groupby("day"); cl=cs.c.last()[cs.size()>=60]
    sd=np.log(cl).diff().abs().rolling(ns).mean()*1.25; hv=sd>sd.rolling(nv,min_periods=60).median().shift(1)
    days=pd.Index(b.day.unique()); pos=cl.index.searchsorted(days,side="left")-1          # last finished cash day strictly before this trading day
    f=lambda x:b.day.map(pd.Series(np.where(pos>=0,x.values.astype(float)[np.clip(pos,0,None)],np.nan),days))
    pc,sg,hv=f(cl),f(sd),f(hv); z=np.log(b.c/pc)/sg; d=np.sign(z).fillna(0)
    i=np.flatnonzero((b.m==T-5)&(z.abs()>k)&(hv==1)); stop=b.c*(1-d*ss*sg)
    return b,pd.DataFrame(dict(i=i,d=d.values[i].astype(int),stop=stop.values[i],flat=flat))
NEIGHBOURS=[dict(ss=.2),dict(ss=.25),dict(ss=.35),dict(ss=.4),dict(k=.3),dict(k=.4),dict(k=.6),dict(k=.7),dict(T=690),dict(T=705),dict(T=735),dict(T=750),dict(nv=120),dict(nv=500),dict(ns=10),dict(ns=40)]
