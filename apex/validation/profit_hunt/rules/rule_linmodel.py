"""SMALL LEARNED SCORE (ridge regression, fitted on NAS 2011-2017, frozen). At every half hour 10:00 to 15:00 a score is worked out for a buy and for a sell:
score = A0 + sum(W*input). Inputs are in expected moves and multiplied by the trade direction (+1/-1), cut at +/-5; tod (minute of the day), vix and rng have no direction.
dC distance from yesterday's close, dX the part of it beyond 0.5, dO distance from today's open, m12/m36 move of the last 1h/3h, xday/xX same as dC/dX for the other index (SPX for NAS),
rng = today's range so far. Trade when the score is above THR (the best tenth in 2011-2017). Stop 0.25 expected moves, target rr times that, out 15:55, one trade at a time."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd
from model_feat import base,halfhour
MKT="NAS"; KW={}
W={'dC': 0.01912, 'dX': 0.14546, 'dO': -0.042853, 'm12': 0.080294, 'm36': 0.049229, 'xday': -0.077922, 'xX': 0.084248, 'tod': -0.000127, 'vix': 0.002694, 'rng': 0.025806, 'd': -0.001727}
A0=0.012458
THR=0.041
def signals(mkt,cut=None,thr=THR,stop=.25,rr=2,t1=900):
    b=base(mkt,cut); F=halfhour(b,t1=t1)
    for a,c in(("dX","dC"),("xX","xday")): F[a]=np.sign(F[c])*np.maximum(F[c].abs()-.5,0)
    s=np.full(len(F),A0)
    for n,w in W.items(): s=s+w*(F[n] if n in("tod","vix","d") else F[n].clip(-5,5)).fillna(0).values
    F=F[s>=thr]; c=b.c.values[F.i]; r=stop*F.em.values
    return b,pd.DataFrame(dict(i=F.i.values,d=F.d.values,stop=c-F.d.values*r,target=c+F.d.values*rr*r,flat=955))
NEIGHBOURS=[dict(thr=0.01279),dict(thr=0.02387),dict(thr=0.07475),dict(stop=.2),dict(stop=.35),dict(rr=1.5),dict(t1=840)]
