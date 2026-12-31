"""Look-ahead check of test 9 without the two harness effects written in ../notes/LIB_BUGS_daily_b.md.
Compares signal, direction and fills of every trade whose ENTRY day lies up to the cut; in scramble mode the
entry price only from 16:00 of its day on."""
import numpy as np, pandas as pd, t09
from common_b import el
KEY=["signal_time","entry_time","direction","size"]
full=t09.run(); d=full.daily.index; rng=np.random.default_rng(el.SEED); bad=[]
last4=np.flatnonzero(full.daily.e_mkt.to_numpy()!=0)
days=np.r_[rng.integers(len(d)//20,len(d)-1,50),rng.choice(last4[:-1],50)]
def cmp(a,b,cols): return len(a)==len(b) and all((a[c].to_numpy()==b[c].to_numpy()).all() for c in cols)
for i in days:
    day=d[i]
    a=full.trades[full.trades.entry_time<day+pd.Timedelta(days=1)]; b=t09.run(end=day).trades
    if not cmp(a,b,KEY+["exit_time","entry_px","exit_px"]): bad.append(("cut",day))
    mom=day+pd.Timedelta(minutes=int(rng.integers(570,1440)))
    try:
        el._SCRAMBLE=mom; p=t09.run().trades
    finally: el._SCRAMBLE=None
    a=full.trades[full.trades.entry_time<=mom]; b=p[p.entry_time<=mom]
    k=a.exit_time<=mom
    if not (cmp(a,b,KEY) and cmp(a[k.to_numpy()],b[k.to_numpy()],["entry_px","exit_px"])): bad.append(("scramble",mom))
print("cuts",len(days),"failures",bad)
