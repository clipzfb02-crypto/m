"""Does a result hang on a few days, one crisis, or one data segment?"""
import numpy as np,pandas as pd
from mystats import ols_nw
from compare import *
from mydaily import etf
def al(f,X,lag,ppy): b,s,_=ols_nw(f.y.to_numpy(),f[X].to_numpy(),lag); return f"{100*b[0]*ppy:.2f}% (t {b[0]/s:.2f})"
for t in["t01","t02","t07","t08","t09","t10","t11","t12","t13","t14","t17","t18","t19","t20","t15"]:
    f=pd.read_parquet(f"{H}/mine_{t}.parquet"); D_,C_=PER[t]; f=f[mask(f.index,D_)|mask(f.index,C_)]; X=[c for c in f if c[0]=="x" and c[1:].isdigit()]; lag=21 if t in("t18","t19","t20") else 10; p=365 if t=="t20" else 252
    b,s,e=ols_nw(f.y.to_numpy(),f[X].to_numpy(),lag); r=pd.Series(e+b[0],f.index); top=r.nlargest(10).index; bot=r.nsmallest(5).index
    sym=r.abs().nlargest(20).index
    print(t,"all",al(f,X,lag,p),"| w/o best 5",al(f.drop(top[:5]),X,lag,p),"| w/o best 10",al(f.drop(top),X,lag,p),"| w/o 20 largest either way",al(f.drop(sym),X,lag,p),"| w/o 2008-09",al(f[~f.index.year.isin([2008,2009])],X,lag,p),"| w/o 2020",al(f[f.index.year!=2020],X,lag,p),"| 2015-22",al(f[f.index.year>=2015],X,lag,p))
    print("    best",[(str(i.date()),round(100*r[i],1)) for i in top[:5]],"worst",[(str(i.date()),round(100*r[i],1)) for i in bot[:3]])
# t14: 15:55 against 15:59
a,b=(pd.read_parquet(f"{H}/mine_t14_{v}.parquet") for v in("c1555","c1559")); d=(a.y-b.y); print("t14 15:55 minus 15:59 sum",round(100*d.sum(),2),"% ; days that differ",(d.abs()>1e-4).sum(),"; largest",[(str(i.date()),round(100*d[i],2)) for i in d.abs().nlargest(8).index])
s=pd.read_parquet(f"{H}/mine_t14.parquet").reindex(b.index); X=["x0"]; print("t14 on SPY, same days",al(s.dropna(),X,10,252),"index 15:59",al(b,X,10,252)); d=s.y-b.y; print("  SPY minus index, largest",[(str(i.date()),round(100*d[i],2)) for i in d.abs().nlargest(8).index],"days pos differ",(d.abs()>.002).sum())
# t10: roll days and IEF instead of ZN
f=pd.read_parquet(f"{H}/mine_t10.parquet"); z=pd.read_parquet(D_ if False else H+"/../split/open/fut_ZN.parquet"); roll=set(z.date[z.roll_day==1]); q=f[f.index<"2013"]; on=q.pos>0
print("t10 roll days inside a held window",sum(i in roll for i in q.index[on]),"mean gross bp on them",round(1e4*np.mean([q.x0[i] for i in q.index[on] if i in roll]),2),"other held days",round(1e4*np.mean([q.x0[i] for i in q.index[on] if i not in roll]),2),"not held",round(1e4*q.x0[~on].mean(),2))
import mydaily as md; ie=md.frame("IEF").x; g=f[(f.index<"2013")&(f.index>="2002-08")]; j=g.index.intersection(ie.index); print("t10 2002-08..2012: ZN",al(g.loc[j],["x0"],10,252),"IEF returns, same path",al(pd.DataFrame({"y":g.pos[j]*ie[j]-(g.pos[j]*g.x0[j]-g.y[j]),"x0":ie[j]}),["x0"],10,252),"corr",round(ie[j].corr(g.x0[j]),3))
