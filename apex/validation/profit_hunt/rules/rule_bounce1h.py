"""Below the 50-day average, 1 hour close more than 1 ATR above its 20-bar average: buy the next minute.
Stop 3 ATR (1 hour, 20 bars) under the signal close, trailing 4 ATR under the best price, out after 5 days. Long only, one trade at a time."""
import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..",".."))
import lab,numpy as np,pandas as pd
MKT="NAS"; KW=dict(gap=4000)
def signals(mkt,cut,tf=60,slow=50,fast=20,z=1.0,sm=3.0,trail=4.0,hold=5):
    b=lab.bars(mkt,tf,cut); pc=b.c.shift(); a=(np.maximum(b.h,pc)-np.minimum(b.l,pc)).rolling(20).mean(); D=round(1380/tf)
    e=lambda n: b.c.ewm(span=n,adjust=False).mean()
    m=(b.c<e(slow*D))&((b.c-e(fast))/a>z)&a.notna(); i=np.flatnonzero(m.values); at=a.values[i]
    return b,pd.DataFrame(dict(i=i,d=1,stop=b.c.values[i]-sm*at,trail=trail*at,maxm=1440.0*hold))
NEIGHBOURS=[dict(fast=14),dict(fast=30),dict(z=0.5),dict(z=1.5),dict(slow=35),dict(slow=70),dict(trail=3.0),dict(trail=5.0),dict(hold=3),dict(hold=8),dict(sm=4.0),dict(sm=2.0)]
