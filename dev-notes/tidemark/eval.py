import json,sys,numpy as np,pandas as pd
def ev(j,c,show=False):
    d=json.load(open(j)); p=d["plots"]; g=lambda n:np.array([np.nan if (x if not isinstance(x,dict) else x.get("value")) is None else float(x if not isinstance(x,dict) else x.get("value")) for x in (p[n] if isinstance(p[n],list) else p[n]["data"])])
    b=pd.read_csv(c); n=len(g("Target")); b=b[b.time.isin(d["times"])].reset_index(drop=True); assert len(b)==n; t=pd.to_datetime(b.time,unit="ms",utc=True).dt.tz_convert("America/New_York")
    T,A,H,P0,S,L=[g(x) for x in("Target","Targets","Reached","P0","Expected move left","Lean")]
    r=[]
    for i in range(1,n):
        if A[i]>A[i-1]:
            k=i-1
            # birth
            q=k
            while q>0 and not np.isnan(T[q-1]) and T[q-1]==T[k]: q-=1
            r.append((t[q],t[i],b.close[q],T[k],P0[k],H[i]-H[i-1],L[q],S[q]))
    r=pd.DataFrame(r,columns="born end px tgt p hit lean S".split()); return r,d,b,T
if __name__=="__main__":
    r,d,b,T=ev(sys.argv[1],sys.argv[2]); days=r.born.dt.date.nunique()
    print("targets",len(r),"days",days,"hit",round(r.hit.mean()*100,1),"shown",round(r.p.mean()*100,1),"dist",round((r.tgt-r.px).abs().mean(),1),"k",round(((r.tgt-r.px).abs()/r.S).mean(),2)); r["up"]=r.tgt>r.px; print("share up",round(r.up.mean(),2)); 
    print(r.groupby(pd.cut(r.p,[0,.5,.6,.7,.8,.9,1])).agg(n=("hit","size"),said=("p","mean"),hit=("hit","mean")).round(3).to_string())
    h=r.born.dt.hour; print(r.groupby(pd.cut(h,[-1,8,9,11,13,15,23])).agg(n=("hit","size"),said=("p","mean"),hit=("hit","mean")).round(3).to_string())
    if len(sys.argv)>3: print(r.tail(int(sys.argv[3])).to_string())
