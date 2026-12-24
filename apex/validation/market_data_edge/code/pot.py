"""PoT check: for every closed bar with a shown DOL target: did price trade through it within the next H bars? Said vs seen."""
import sys,glob,numpy as np,pandas as pd
from math import sqrt
from scipy.stats import norm
F="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/flow"; Z=F+"/../dist/z"
def p0(d,H): return 2*norm.cdf(-np.clip(d,.25,6)/(.625*sqrt(H)))
def rows(x,H=60):
    h=x.high.values; l=x.low.values; n=len(x); s=x.dolside.values; P=x.dol.values; d=np.abs(P-x.close.values)/x.atr14.values
    from numpy.lib.stride_tricks import sliding_window_view as W
    fh=np.full(n,np.nan); fl=fh.copy(); fh[:n-H]=W(h,H)[1:].max(1); fl[:n-H]=W(l,H)[1:].min(1)
    k=(s!=0)&np.isfinite(fh)&np.isfinite(d); hit=np.where(s>0,fh>P,fl<P)
    return pd.DataFrame(dict(d=d,p=p0(d,H),hit=hit,wk=x.time.values//604800000,new=x.dol_new.values.astype(bool) if "dol_new" in x else False,pr=x.dolTPPrior.values if "dolTPPrior" in x else np.nan))[k]
def show(nm,r):
    ds=[]
    for q,g in (("all bars",r),("new targets",r[r.new])):
        if len(g)<50: continue
        w=g.groupby("wk").agg(e=("hit","sum"),p=("p","sum"),n=("hit","size")); b=np.random.default_rng(1).integers(0,len(w),(2000,len(w))); v=((w.e-w.p).values[b].sum(1)/w.n.values[b].sum(1)); 
        print(f"{nm:14s} {q:11s} n {len(g):6d} said {g.p.mean():.3f} seen {g.hit.mean():.3f} gap 95% [{np.percentile(v,2.5):+.3f},{np.percentile(v,97.5):+.3f}] | by said:"," ".join(f"{int(c*100)}%:{h.hit.mean()*100:.0f}({len(h)})" for c,h in g.groupby((g.p*10).astype(int)/10)))
if __name__=="__main__":
    S={"NQ 2023-24":F+"/lab/train.pkl","NQ 2025":Z+"/hold/nq2025.pkl","NQ early 26":Z+"/hold/nq2026.pkl","ES early 26":Z+"/hold/es2026.pkl","QQQ Jun-Oct26":F+"/hold/qx.pkl","NQ Oct-Dec26":F+"/hold/nf.pkl"}
    for k,v in S.items(): show(k,rows(pd.read_pickle(v)))
