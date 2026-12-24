"""Rule fixed before any of these results: PoT is shown for a group only if |said - seen| <= 0.03 pooled AND |said - seen| <= 0.08 in every tenth of the said value with >= 300 bars, for the group and for each of its markets.
flat = p0; hour = the pot3 formula (only tried on 5m index futures it was not made on). H = 60 bars."""
import pot2 as Q,pandas as pd,numpy as np,sys,glob,os
G=Q.F; th=np.load(G+"/pot3_th.npy"); sys.argv=["x",Q.Z]; exec(open(Q.Z+"/build.py").read().split("x=full(")[0])
def get(n): return pd.concat([Q.feat(full([p])) for p in sorted(glob.glob(f"{G}/otf/rec/{n}_?")) if os.path.isdir(p)])
def chk(n,r,q):
    d=pd.DataFrame(dict(y=r.hit.values.astype(float),q=q)); g=d.groupby((d.q*10).astype(int)); b=g.agg(["mean","size"]); e=(b.y["mean"]-b.q["mean"])[b.q["size"]>=300]; ok=abs(d.y.mean()-d.q.mean())<=.03 and e.abs().max()<=.08
    print(f"{n:22s} n {len(d):6d} said {d.q.mean():.3f} seen {d.y.mean():.3f} worst tenth {e[e.abs().idxmax()]:+.3f}",[f"{i*10}%:{v:+.2f}" for i,v in e.items()],"SHOW" if ok else "HIDE"); return ok
R={n:get(n) for n in "NQ_1m ES_1m NQL_15m NQ_15m ES_15m GC_5m GC_15m BTC_5m BTC_15m YM_5m RTY_5m".split()}
for g,ns,m in (("index 1m flat",["NQ_1m","ES_1m"],0),("index 15m flat",["NQL_15m","NQ_15m","ES_15m"],0),("gold flat",["GC_5m","GC_15m"],0),("bitcoin flat",["BTC_5m","BTC_15m"],0),("YM RTY 5m flat",["YM_5m","RTY_5m"],0),("YM RTY 5m hour",["YM_5m","RTY_5m"],1)):
    f=lambda r: Q.p(r,th) if m else r.p.values
    o=[chk("  "+n,R[n],f(R[n])) for n in ns]; x=pd.concat([R[n] for n in ns]); print(g,"->","SHOW" if chk(g,x,f(x)) and all(o) else "HIDE")
