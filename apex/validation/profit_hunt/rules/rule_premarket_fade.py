"""Before the cash open (08:00 to 09:30 New York) price moves fast: 3 bars of 5 minutes together more than k expected daily moves.
Trade against it at the next bar, first time up and first time down each day. Stop: 0.4 expected moves. Out at 15:55."""
import os,sys; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..")))
import lab,numpy as np,pandas as pd
MKT="NAS"; KW={}
def signals(mkt,cut=None,k=.10,q=3,lo=480,hi=570,stop=.4,flat=955):
    b=lab.bars(mkt,5,cut); m=b.m.values; day=b.day.values.astype("M8[D]"); c=b.c.values
    rth=(m>=570)&(m<960); dc=pd.Series(c[rth]).groupby(day[rth]).last(); dd=dc.index.values.astype("M8[D]")
    a=np.searchsorted(dd,day)-1; pc=np.where(a>=0,dc.values[np.clip(a,0,None)],np.nan)                      # last 16:00 close of an earlier day
    v=lab.vix(); v=v[~v.index.duplicated()].sort_index(); a=np.searchsorted(pd.DatetimeIndex(v.index).values.astype("M8[D]"),day)-1
    em=pc*np.where(a>=0,v.values[np.clip(a,0,None)],np.nan)/100/np.sqrt(252)*(1.2 if mkt=="NAS" else 1.0)  # expected daily move, VIX of an earlier day
    mv=b.c.diff(q).values/em; ok=(m>=lo)&(m<hi)&(np.abs(mv)>k)&(b.e.diff(q).values==5*q)
    i=np.flatnonzero(ok); d=-np.sign(mv[i]).astype(int); f=~pd.DataFrame(dict(a=day[i].astype("M8[s]"),d=d)).duplicated().values; i=i[f]; d=d[f]
    return b,pd.DataFrame(dict(i=i,d=d,stop=c[i]-d*stop*em[i],flat=flat))
NEIGHBOURS=[dict(k=.08),dict(k=.12),dict(q=2,k=.08),dict(q=4,k=.115),dict(stop=.3),dict(stop=.6),dict(lo=495),dict(lo=465),dict(flat=900),dict(hi=555)]
