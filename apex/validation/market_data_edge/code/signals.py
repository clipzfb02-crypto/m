"""One test for every new outside data series (DEV-107): does it say which way price goes from a DOL target?
RULE FIXED BEFORE ANY RESULT, BEFORE THE SERIES WERE COLLECTED (31 Dec 2026). The people who collect the series never see price outcomes.
Input: ext/sig/<name>__<kind>.csv with known_at (UTC, when the public could first know it) and value. kind "series" gives two signals: (level) the 3-year trailing
percentile (at least 1 year of values), >=80 -> +1, <=20 -> -1; (change) the sign of the change over 28 days. kind "flag" (1 or 0, for example calendar rules): 1 -> +1, 0 -> -1.
A value is used until the next one, for at most 40 days. Outcome, measure, week bootstrap, find (2011-2016, p < 0.05, same sign in NQ and ES), confirm (2017-2022, Holm over all
found) and last check (NQ futures Dec 2022-2025, same sign) are those of positions.py. Only a signal that passes all three goes into the script."""
import sys,glob,os,numpy as np,pandas as pd
sys.path.insert(0,__file__.rsplit("/",1)[0]); from positions import outcomes,test,NY; from pot_htf import get
def load(f):
    n,k=os.path.basename(f)[:-4].rsplit("__",1); d=pd.read_csv(f); d.index=pd.to_datetime(d.known_at,utc=True,format="ISO8601").dt.tz_convert(NY); s=d.value.astype(float).dropna(); s=s[~s.index.duplicated(keep="last")].sort_index()
    if k=="flag": return {n:(s,pd.Series(np.where(s>0,1.,-1.),index=s.index))}
    p=s.rolling("1095D").rank(pct=True)*100; p[(s.index-s.index[0])<pd.Timedelta(days=365)]=np.nan; j=s.index.searchsorted(s.index-pd.Timedelta(days=28),side="right")-1; c=np.where(j>=0,np.sign(s.values-s.values[np.maximum(j,0)]),0.)
    return {n+" level":(s,pd.Series(np.where(p>=80,1.,np.where(p<=20,-1.,0.)),index=s.index)),n+" change":(s,pd.Series(c,index=s.index))}
def at(o,s,a,z):
    x=o[(o.t>=a)&(o.t<z)].copy(); T=pd.DatetimeIndex(x.t); k=s.index.searchsorted(T,side="right")-1; q=np.maximum(k,0); x["b"]=np.where((k>=0)&((T-s.index[q])<=pd.Timedelta(days=40)),s.values[q],0.); return x
if __name__=="__main__":
    W,X=sys.argv[1:3]; P={n:outcomes(get(sorted(glob.glob(f"{W}/out/p4_{n}_*.json")),f"{W}/{n}_4h.csv")) for n in("HNQ","HES")}; F=outcomes(get([f"{W}/out/f_NQL_0.json"],"apex/validation/data/NQL_4h.csv.gz")); R=[]; m=0
    for f in sorted(glob.glob(X+"/sig/*.csv")):
        for n,(raw,s) in load(f).items():
            m+=1; z={a:at(o,s,"2011-01-01","2017-01-01") for a,o in P.items()}; e,p,k=test(pd.concat(z.values())); g=[test(v)[0] for v in z.values()]; ok=p<.05 and all(np.sign(v)==np.sign(e) for v in g); print(f"find {n:44s} diff {100*e:+6.1f} p {p:.3f} n {k}","FOUND" if ok else "")
            if ok: q=test(pd.concat([at(o,s,"2017-01-01","2023-01-01") for o in P.values()])); u=test(at(F,s,"2022-12-01","2026-12-31")); R.append((q[1],n,e,q,u))
    print("signals tried",m,"found",len(R),"expected by luck about",round(m*.05*.75,1)); R.sort(key=lambda r:r[0]); alive=True
    for j,(p,n,e,q,u) in enumerate(R): alive&=p*(len(R)-j)<.05; print(f"confirm {n:44s} find {100*e:+.1f} | 2017-22 {100*q[0]:+.1f} p {p:.3f} | futures 2022-25 {100*u[0]:+.1f} n {u[2]}","PASS" if alive and np.sign(q[0])==np.sign(e)==np.sign(u[0]) else "FAIL")
