"""OUTER LINE, GO WITH THE DAY. Lines: yesterday's 16:00 close +/- k expected moves (close*VIX/100/sqrt(252), NAS times 1.2).
Price is above the upper line, dips below its zone (within the last W 5-minute bars), closes back above the zone: buy. Mirror at the lower line: sell.
Zone half height = hh of the last 90 bars' range. 9:45 to 15:00. Stop 0.25 expected moves, target rr times the stop, out 15:55. Nothing fitted."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd
from model_feat import base,reclaim
MKT="NAS"; KW={}
def signals(mkt,cut=None,k=1.0,stop=.25,rr=2,W=12,hh=.035,t1=900):
    b=base(mkt,cut); b["hh"]=b.hh*hh/.035; F=reclaim(b,dict(U=b.prc+k*b.em,D=b.prc-k*b.em),W=W,t1=t1); F=F[((F.lev=="U")&(F.d>0))|((F.lev=="D")&(F.d<0))]
    c=b.c.values[F.i]; r=stop*F.em.values
    return b,pd.DataFrame(dict(i=F.i.values,d=F.d.values,stop=c-F.d.values*r,target=c+F.d.values*rr*r,flat=955))
NEIGHBOURS=[dict(k=.9),dict(k=1.1),dict(stop=.2),dict(stop=.3),dict(rr=1.5),dict(W=6),dict(W=24),dict(hh=.02),dict(hh=.07),dict(t1=840)]
