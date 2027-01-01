"""NAS makes a new 2.5 hour high (low), SPX does not make one in the same 5 minute bar, NAS moved at least 15% of its expected day that way in 30 minutes, VIX above its 60 day mean, 9:40 to 11:35: go with NAS. Stop 30% of expected day, out after 2 hours."""
import sys,os,numpy as np,pandas as pd
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); import lab
MKT="NAS"; KW={}; OTH=dict(NAS="SPX",SPX="NAS")
def signals(mkt,cut=None,N=30,quiet=1,who='alone',own=.15,vr=1.,stop=.3,hold=120,m0=580,m1=700):
    b=lab.bars(mkt,5,cut); s=b[["t"]].join(lab.bars(OTH.get(mkt,"SPX"),5,cut).set_index("t")[["h","l"]],on="t"); m=b.m.values
    v=lab.vix(); i=v.index.searchsorted(pd.DatetimeIndex(b.day).values,side="left")-1; ok=i>=60; i=np.clip(i,0,None); E=v.values[i]/100/np.sqrt(252)*(1.0 if mkt=="SPX" else 1.2)
    lo=b.l.rolling(N).min().shift(1); hi=b.h.rolling(N).max().shift(1); sl,sh=s.l.rolling(N).min().shift(1),s.h.rolling(N).max().shift(1)
    sd=(s.l<sl).astype(float).rolling(quiet,min_periods=1).max()>0; su=(s.h>sh).astype(float).rolling(quiet,min_periods=1).max()>0      # did the other market do it too (in the last `quiet` bars)
    dn=(b.l<lo)&s.l.notna(); up=(b.h>hi)&s.h.notna()
    if who=="alone": dn&=~sd; up&=~su
    if who=="both": dn&=sd; up&=su                      # only for the control test
    d=np.where(up&~dn,1,np.where(dn&~up,-1,0)); x=np.log(b.c); r=(x-x.shift(6)).values/E
    g=ok&(d!=0)&(m>=m0)&(m<m1)&(r*d>own)&((v/v.rolling(60).mean()).values[i]>vr)
    i=np.flatnonzero(g); d=d[i]; c=b.c.values[i]; return b,pd.DataFrame(dict(i=i,d=d,stop=c*(1-d*stop*E[i]),maxm=float(hold),flat=955))
NEIGHBOURS=[dict(N=20),dict(N=24),dict(N=36),dict(N=48),dict(quiet=2),dict(quiet=4),dict(own=.1),dict(own=.2),dict(vr=.9),dict(vr=1.1),dict(stop=.4),dict(stop=.5),dict(hold=60),dict(hold=180),dict(m1=670),dict(m1=730)]
