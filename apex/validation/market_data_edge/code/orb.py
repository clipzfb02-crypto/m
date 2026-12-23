"""Frozen BEFORE any 2010-2022 result was seen (23 Dec 2026). Plain opening-range breakout on NQ and ES cash-index minutes, 2010-11 to 2022.
Rule = orb_1 without the DOL/structure filter: first 5m close outside 9:30-9:45 NY, 9:45-12:00, candle closes in its breakout half; entry next open;
stop 75% back through the range; target = stop (T1) or 3x stop (T3); else flat 15:55. Stop+target in one candle = loss.
Cost per round trip: NQ 1.0, ES 0.4 index points. Risk at least 0.03% of price.
PASS for a market/target: average net R > 0 with Holm 5% over the 4 tests (one-sided, weekly blocks) AND > 0 in both halves (to 2016, from 2017).
2023-2025 was already seen for NQ and is not used for the verdict."""
import sys,glob,zipfile,numpy as np,pandas as pd
D=sys.argv[1]; COST={"nsxusd":1.0,"spxusd":.4}
def load(s):
    q=[]
    for f in sorted(glob.glob(f"{D}/hd/{s}_*.zip")):
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]
        q.append(pd.read_csv(z.open(n),sep=";",header=None,names=["t","open","high","low","close","volume"]))
    x=pd.concat(q); r=pd.to_datetime(x.t,format="%Y%m%d %H%M%S"); O=r<"2019-01-01"  # clock measured from the 9:30 jump, before any result: New York local to 2018, London minus 5 h from 2019
    x["t"]=r.dt.tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("UTC").where(O,(r+pd.Timedelta(hours=5)).dt.tz_localize("Europe/London",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("UTC")); x=x[x.t.notna()]
    x=x.drop_duplicates("t").sort_values("t").set_index("t")
    b=x.resample("5min").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna(); return b
def orb(b,cost,k):
    ny=b.index.tz_convert("America/New_York"); m=(ny.hour*60+ny.minute).values; day=ny.normalize().asi8; o,h,l,c=[b[x].values for x in("open","high","low","close")]; out=[]
    s0=np.flatnonzero(np.r_[True,day[1:]!=day[:-1]]); e0=np.r_[s0[1:],len(day)]
    for a,z in zip(s0,e0):
        mm=m[a:z]; w=np.flatnonzero((mm>=570)&(mm<585))+a
        if len(w)!=3: continue
        H,L=h[w].max(),l[w].min(); rg=H-L
        for i in np.flatnonzero((mm>=585)&(mm<720))+a:
            p=(c[i]-l[i])/max(h[i]-l[i],1e-9); s=1 if c[i]>H and c[i]>o[i] and p>=.5 else -1 if c[i]<L and c[i]<o[i] and p<=.5 else 0
            if not s: continue
            st=(H if s>0 else L)-s*.75*rg
            if (c[i]-st)*s<3e-4*c[i]: continue
            if i+1>=z or m[i+1]>=955: break
            e=o[i+1]; r=(e-st)*s
            if r<3e-4*e: break
            T=e+s*k*r; x=None
            for j in range(i+1,z):
                if m[j]>=955 : x=o[j]; break
                if (l[j]<=st) if s>0 else (h[j]>=st): x=st if j==i+1 else (min(o[j],st) if s>0 else max(o[j],st)); break
                if (h[j]>=T) if s>0 else (l[j]<=T): x=T; break
            if x is None: x=c[z-1]
            out.append((b.index[i].value,ny[i].year,s,r,((x-e)*s)/r,((x-e)*s-cost)/r,(x-e)*s-cost)); break
    return pd.DataFrame(out,columns=["t","y","s","risk","gross","R","pts"])
def boot(t):
    u,ix=np.unique(t.t.values//604800000000000,return_inverse=True); g=np.random.default_rng(7).integers(0,len(u),(20000,len(u))); q=np.bincount(ix,t.R)[g].sum(1)/np.bincount(ix)[g].sum(1); return float((q<=0).mean()),np.percentile(q,[2.5,97.5]).round(3).tolist()
if __name__=="__main__":
    P=[]
    for s in("nsxusd","spxusd"):
        b=load(s); print(s,len(b),b.index[0],b.index[-1])
        for k in(1,3):
            t=orb(b,COST[s],k); p,ci=boot(t); hv=[t.R[t.y<=2016].mean(),t.R[t.y>=2017].mean()]
            print(f" T{k} n {len(t)} win {(t.pts>0).mean():.3f} gross {t.gross.mean():+.3f}R net {t.R.mean():+.3f}R 95% {ci} p {p:.4f} halves {[round(x,3) for x in hv]} pts {t.pts.mean():+.2f}"); print("   years",t.groupby("y").R.mean().round(3).to_dict()); P.append((p,s,k,min(hv)>0 and t.R.mean()>0))
    P.sort(); go=True
    for i,(p,s,k,h) in enumerate(P): go=go and p<=.05/(4-i); print(s,f"T{k}","p",p,"PASS" if go and h else "not proven")
