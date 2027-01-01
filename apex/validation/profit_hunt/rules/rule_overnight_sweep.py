"""Overnight failed break of a multi-day high or low (fade it).
Levels: high and low of the last 1, 3, 5, 10, 20 trading days (18:00-17:00) and of last calendar week. Before 09:30 New York, the first time price trades beyond a level
by at least 3% of a normal day's range (median range of the 20 earlier days) and a 5 minute bar closes back inside within 1 hour: enter the other way at the next minute.
Stop 25% of a normal day's range from the close of that bar, target 2 times the risk, out after 23 hours at the latest. One trade at a time."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,lab
from lv import prep,events
MKT="NAS"; KW={}
def signals(mkt,cut,ws=("pdFull","d3","d5","d10","d20","week"),depth=.03,K=12,stop=.25,tR=2.0,hold=1380,end=930):
    b=lab.bars(mkt,5,cut); P=prep(b); E=pd.concat([events(b,w,K,P=P) for w in ws]); E=E[E.i>=0]
    i=E.i.values; s=E.s.values; a=E.adr.values; k=((E.ex.values-E.p.values)*s/a>=depth)&(P["rel"][i]<end)&(E.di.values>=5); i,s,a=i[k],s[k],a[k]; px=b.c.values[i]
    S=pd.DataFrame(dict(i=i,d=-s,stop=px+s*stop*a,target=px-s*tR*stop*a,maxm=float(hold)))
    return b,S.drop_duplicates(["i","d"]).sort_values(["i","d"],kind="stable").reset_index(drop=True)
NEIGHBOURS=[dict(stop=.2),dict(stop=.3),dict(stop=.4),dict(tR=1.5),dict(tR=3.0),dict(depth=.02),dict(depth=.05),dict(K=6),dict(K=24),dict(ws=("pdFull","d5","week"))]
