"""Frozen before any 2012-2022 PoT result. s = the equal-weight mean (in logs) of the five 2023-2026 file fits, rounded to 0.1; b likewise, rounded to 0.05.
Test on the untouched NQ and ES cash-index records 2012,14,16,18,20,22. ADOPT only if, against the flat formula, log loss AND mean hourly error are lower on NQ pooled and on ES pooled, and log loss is lower in at least 9 of the 12 market-years."""
import pot2 as Q,pandas as pd,numpy as np,glob,sys,os
F,Z=Q.F,Q.Z
if not os.path.exists(F+"/pot3_th.npy"):
    T=Q.feat(pd.read_pickle(F+"/lab/train.pkl")); S=[T[T.ny<"2025"],T[T.ny>="2025"]]+[Q.feat(pd.read_pickle(p)) for p in (Z+"/hold/es2026.pkl",F+"/hold/qx.pkl",F+"/hold/nf.pkl")]
    m=np.mean([Q.fit(r) for r in S],0); th=np.r_[np.log(np.exp(m[:24]).round(1)),round(m[24]*20)/20]; np.save(F+"/pot3_th.npy",th)
    for n,r in zip(("23-24","25-26","ES26","qx","nf"),S): Q.rep(n+" (used)",r,th)
th=np.load(F+"/pot3_th.npy"); print("s",np.exp(th[:24]).round(1).tolist(),"b",th[24])
if os.path.exists(F+"/long/rec/DONE"):
    sys.argv=["x",Z]; G=F; exec(open(Z+"/build.py").read().split("x=full(")[0]); ok=[]; ys=0
    for s in("NQ","ES"):
        R=[]
        for y in(2012,2014,2016,2018,2020,2022): r=Q.feat(full(sorted(p for p in glob.glob(f"{G}/long/rec/{s}_{y}_??") if os.path.isdir(p)))); R.append(r); k=r.hit.values.astype(bool); ys+=Q.ll(k,Q.p(r,th))<Q.ll(k,np.clip(r.p.values,1e-4,1-1e-4)); Q.rep(f"{s} {y}",r,th)
        ok.append(Q.rep(s+" pooled",pd.concat(R),th))
    print("market-years better",ys,"of 12","ADOPT" if all(ok) and ys>=9 else "REJECT")
