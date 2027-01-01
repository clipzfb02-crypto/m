# honest backtest of the script's own targets on 3 years of 5m: touch rate vs shown, and trades with stops
import sys,glob,json,numpy as np,pandas as pd; sys.path.insert(0,".."); 
tag=sys.argv[1]; R=[]
for f in sorted(glob.glob(f"{tag}_c*.json")):
    d=json.load(open(f)); p=d["plots"]; g=lambda n:pd.to_numeric(pd.Series([x.get("value") if isinstance(x,dict) else x for x in (p[n] if isinstance(p[n],list) else p[n]["data"])]),errors="coerce").values
    b=pd.read_csv(f.replace(tag+"_","").replace(".json",".csv")); assert len(b)==len(g("Target")); t=pd.to_datetime(b.time,unit="ms",utc=True).dt.tz_convert("America/New_York")
    T,A,H,P0,S=[g(x) for x in("Target","Targets","Reached","P0","Expected move left")]; h,l,c=b.high.values,b.low.values,b.close.values
    for i in range(1,len(b)):
        if A[i]>A[i-1]:
            q=i-1
            while q>0 and T[q-1]==T[i-1]: q-=1
            if q<7200: continue
            e=c[q]; D=abs(T[i-1]-e); s=np.sign(T[i-1]-e); r=dict(born=t[q],px=e,D=D,up=s>0,p=P0[i-1],hit=H[i]-H[i-1])
            for m in (.5,1,2):   # stop at m x distance, same bar both = loss, otherwise close when the target ends
                o=None
                for j in range(q+1,i+1):
                    if (l[j]<=e-m*D) if s>0 else (h[j]>=e+m*D): o=-m*D; break
                    if (h[j]>=T[i-1]) if s>0 else (l[j]<=T[i-1]): o=D; break
                r[f"s{m}"]=o if o is not None else s*(c[i-1]-e)
            R.append(r)
r=pd.DataFrame(R).drop_duplicates("born"); r["y"]=r.born.dt.year; r["d"]=r.born.dt.date; r.to_pickle(f"{tag}.pkl")
print(r.groupby("y").agg(n=("hit","size"),days=("d","nunique"),said=("p","mean"),hit=("hit","mean"),dist=("D","mean")).round(3).to_string())
print(r.groupby(pd.cut(r.p,[0,.6,.7,.75,.8,.85,.9,1])).agg(n=("hit","size"),said=("p","mean"),hit=("hit","mean")).round(3).to_string())
for m in (.5,1,2):
    x=r[f"s{m}"]; g=r.assign(x=x-1.0).groupby("d").x.sum(); print(f"stop {m}x: wins {(x>0).mean()*100:.1f}%  avg {x.mean():+.2f} pts before cost, {x.mean()-1:+.2f} after 1 pt cost, t={g.mean()/g.std()*len(g)**.5:+.1f}", (x.groupby(r.y).mean()).round(2).to_dict())
