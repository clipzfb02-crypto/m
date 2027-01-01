"""Before the US open (bars starting 8:25 to 9:20 New York) the US index has moved more than 15% of its expected daily move in 30 minutes,
and DAX moved less (in percent) in the same 30 minutes: trade against the move. Stop half an expected daily move, out after 2 hours. First signal of the day only."""
import sys,os,numpy as np,pandas as pd
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); import lab
MKT="NAS"; KW={}
def signals(mkt,cut=None,q=.15,k=6,ratio=1.,stop=.5,hold=120,m0=505,m1=565):
    b=lab.bars(mkt,5,cut); v=lab.vix(); i=v.index.searchsorted(pd.DatetimeIndex(b.day).values,side="left")-1      # last VIX close of an earlier day
    E=v.values[np.clip(i,0,None)]/100/np.sqrt(252)*(1.0 if mkt=="SPX" else 1.2); E[i<0]=np.nan
    D=lab.bars("DAX",5,cut).set_index("t").c; f=lambda x:(x-x.shift(k)).values/E
    r=f(np.log(b.c)); rd=f(np.log(b.t.map(D))); d=-np.sign(np.nan_to_num(r)); same=(b.day==b.day.shift(k)).values
    g=same&(np.abs(r)>q)&(-rd*d<ratio*np.abs(r))&(b.m>=m0).values&(b.m<m1).values
    i=np.flatnonzero(g); dy=b.day.values[i]
    if len(i): i=i[np.r_[True,dy[1:]!=dy[:-1]]]
    c=b.c.values[i]; d=d[i].astype(int); return b,pd.DataFrame(dict(i=i,d=d,stop=c*(1-d*stop*E[i]),maxm=float(hold)))
NEIGHBOURS=[dict(q=.12),dict(q=.18),dict(q=.2),dict(q=.25),dict(k=4),dict(k=5),dict(k=8),dict(ratio=.8),dict(ratio=1.25),dict(stop=.35),dict(stop=.75),dict(hold=60),dict(hold=90),dict(hold=180),dict(m0=510),dict(m0=535),dict(m1=550)]
