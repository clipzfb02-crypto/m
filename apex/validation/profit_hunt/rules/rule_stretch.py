"""STRETCHED DAY, GO WITH IT. At every half hour 10:00 to 15:00 (New York): if price is more than k expected moves (close*VIX/100/sqrt(252), NAS times 1.2)
away from yesterday's 16:00 close, trade in that direction. Stop 0.25 expected moves, target rr times the stop, out 15:55, one trade at a time. Nothing fitted."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd
from model_feat import base
MKT="NAS"; KW={}
def signals(mkt,cut=None,k=1.0,stop=.25,rr=2,step=30,shift=0,t1=900):
    b=base(mkt,cut); x=((b.c-b.prc)/b.em).values; t=b.tod.values
    i=np.flatnonzero(((t-shift)%step==0)&(t>=600)&(t<=t1)&np.isfinite(b.tr60.values)&b["do"].notna().values&(np.abs(x)>k)); d=np.sign(x[i]).astype(int); c=b.c.values[i]; r=stop*b.em.values[i]
    return b,pd.DataFrame(dict(i=i,d=d,stop=c-d*r,target=c+d*rr*r,flat=955))
NEIGHBOURS=[dict(k=.85),dict(k=1.15),dict(stop=.2),dict(stop=.35),dict(rr=1.5),dict(step=60),dict(step=30,shift=15),dict(step=15),dict(t1=840)]
