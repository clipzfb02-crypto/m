"""Gap that the first half hour confirms. All sizes in "daily moves" (mean size of the last 20 cash-close to cash-close moves x 1.25, known before the day).
At 10:00 New York: 09:30 open at least 0.2 daily moves away from yesterday's 16:00 close AND price at least 0.2 daily moves further the same way since the open -> market order that way, stop 0.4 daily moves, out at 15:55."""
import numpy as np,pandas as pd,lab
MKT="NAS"; KW={}
def signals(mkt,cut=None,k=.2,c=.2,wait=30,ss=.4,ns=20,flat=955,side=0):
    b=lab.bars(mkt,5,cut).reset_index(drop=True)
    cs=b[(b.m>=570)&(b.m<960)].groupby("day"); cl=cs.c.last()[cs.size()>=60]
    sd=np.log(cl).diff().abs().rolling(ns).mean()*1.25
    days=pd.Index(b.day.unique()); pos=cl.index.searchsorted(days,side="left")-1          # last finished cash day strictly before this trading day
    pc=pd.Series(np.where(pos>=0,cl.values[np.clip(pos,0,None)],np.nan),days); sg=pd.Series(np.where(pos>=0,sd.values[np.clip(pos,0,None)],np.nan),days)
    op=b.day.map(b[b.m==570].set_index("day").o).where(b.m>=570); pc=b.day.map(pc); sg=b.day.map(sg)
    g=np.log(op/pc)/sg; d=np.sign(g).fillna(0); s=np.log(b.c/op)/sg*d
    q=(b.m==570+wait-5)&(g.abs()>k)&(s>c)&((d==side) if side else True)
    i=np.flatnonzero(q); stop=b.c*(1-d*ss*sg)
    return b,pd.DataFrame(dict(i=i,d=d.values[i].astype(int),stop=stop.values[i],flat=flat))
NEIGHBOURS=[dict(k=.1),dict(k=.3),dict(c=.1),dict(c=.15),dict(c=.25),dict(c=.3),dict(wait=15),dict(wait=20),dict(wait=45),dict(wait=60),dict(ss=.3),dict(ss=.5),dict(ss=.6),dict(ns=10),dict(ns=40)]
