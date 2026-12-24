"""Rule fixed before the fit: p = 2*Phi(-d/s), ln s = m(hour of New York, linear between hour centres) + b*ln(ATR14/ATR100). Fit on NQ Jan 2023 - Dec 2024 only.
Adopt only if on EVERY later or other file the log loss is lower than the flat formula and the mean hourly error is lower."""
import sys,numpy as np,pandas as pd; from scipy.stats import norm; from scipy.optimize import minimize
import pot; F,Z=pot.F,pot.Z
def feat(x):
    r=pot.rows(x); i=r.index; tr=np.maximum(x.high,x.close.shift(1))-np.minimum(x.low,x.close.shift(1)); tr=np.where(np.isfinite(tr),tr,x.high-x.low)
    a=lambda n: pd.Series(tr).ewm(alpha=1/n,adjust=False).mean().values
    lv=np.log(a(14)/a(100)); t=pd.to_datetime(x.time,unit="ms",utc=True).dt.tz_convert("America/New_York"); h=(t.dt.hour+t.dt.minute/60).values+1/24
    r["lv"]=np.clip(lv[i],-1,1); r["h"]=h[i]; r["ny"]=t.dt.tz_localize(None).values[i]; r["pos"]=i; return r[r.pos>=300]
def W(h):
    u=(h-.5)%24; k=u.astype(int); f=u-k; return k,f
def sd(r,th): k,f=W(r.h.values); m=th[:24]; return np.exp(m[k]*(1-f)+m[(k+1)%24]*f+th[24]*r.lv.values)
def p(r,th): return np.clip(2*norm.cdf(-np.clip(r.d.values,.25,6)/sd(r,th)),1e-4,1-1e-4)
ll=lambda y,q:-np.mean(np.where(y,np.log(q),np.log(1-q)))
def fit(r):
    y=r.hit.values.astype(bool); d=np.clip(r.d.values,.25,6); k,f=W(r.h.values); lv=r.lv.values
    def g(th):
        m=th[:24]; s=np.exp(m[k]*(1-f)+m[(k+1)%24]*f+th[24]*lv); q=np.clip(2*norm.cdf(-d/s),1e-6,1-1e-6); dq=2*norm.pdf(d/s)*d/s; e=-(np.where(y,1/q,-1/(1-q)))*dq/len(y)
        G=np.zeros(25); np.add.at(G,k,e*(1-f)); np.add.at(G,(k+1)%24,e*f); G[24]=(e*lv).sum(); return ll(y,q),G
    o=minimize(g,np.r_[np.full(24,np.log(4.84)),0.],jac=True,method="L-BFGS-B"); return o.x
def he(r,q): g=pd.DataFrame(dict(h=r.h.astype(int).values,e=r.hit.values-q)).groupby("h").e; c=g.size(); return float(np.average(g.mean().abs(),weights=c)),float(g.mean().abs()[c>200].max())
def rep(n,r,th):
    y=r.hit.values.astype(bool); a=np.clip(r.p.values,1e-4,1-1e-4); b=p(r,th); ha,hb=he(r,a),he(r,b); ok=ll(y,b)<ll(y,a) and hb[0]<ha[0]
    print(f"{n:16s} n {len(r):6d} seen {y.mean():.3f} flat {a.mean():.3f} new {b.mean():.3f} | logloss {ll(y,a):.4f} -> {ll(y,b):.4f} | hourly error {ha[0]:.3f} (max {ha[1]:.2f}) -> {hb[0]:.3f} (max {hb[1]:.2f}) | new by said:"," ".join(f"{int(c*10)}0s:{v.y.mean()*100:.0f}/{v.b.mean()*100:.0f}" for c,v in pd.DataFrame(dict(y=y,b=b)).groupby((b*10).astype(int)/10)),"OK" if ok else "WORSE"); return ok
if __name__=="__main__":
    T=feat(pd.read_pickle(F+"/lab/train.pkl")); A=T[T.ny<"2025-01-01"]; th=fit(A); np.save(F+"/pot_th.npy",th); print("s by hour",np.exp(th[:24]).round(2).tolist(),"b",round(th[24],3)); rep("fit 2023-24",A,th)
    oks=[rep("NQ 2025-Apr26",T[T.ny>="2025-01-01"],th)]
    for n,v in {"ES Jan-Apr 26":Z+"/hold/es2026.pkl","QQQ Jun-Oct 26":F+"/hold/qx.pkl","NQ Oct-Dec 26":F+"/hold/nf.pkl"}.items(): oks.append(rep(n,feat(pd.read_pickle(v)),th))
    print("ADOPT" if all(oks) else "REJECT")
