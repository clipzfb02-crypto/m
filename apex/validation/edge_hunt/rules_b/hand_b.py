"""Cross checks and hand checks. Prices, dates and signals only."""
import numpy as np, pandas as pd
from common_b import *
import t07, t08, t09, t10, t11, t12, t13, t14, t17
END="2022-12-31"
for k in ("SPX500","NAS100"):
    M=Minute(k,END); S=el.session_matrix(k,END); v=S.valid
    print(k,"valid days mine",len(M.dates),"library",int(v.sum()),"same dates",M.dates.equals(S.dates[v]) or (M.dates==S.dates[v]).all(),
      "15:59 close diff",np.abs(M.c-el.price_at(S,"16:00")[v]).max(),"15:55 diff",np.abs(M.p-el.price_at(S,"15:55")[v]).max(),"min bars", M.bars[0].min(), M.bars[1].min())
    print("  by year",pd.Series(1,index=M.dates).groupby(M.dates.year).sum().to_dict())
for k in ("etf_SPY","etf_QQQ","etf_IEF"):
    f=Etf(k,END); print(k,"bill diff",np.abs(f.bill-el.etf_returns(k,END).bill.to_numpy()).max())
    raw=el.load(k,end=END); a=(f.c-f.l)/np.where(f.h>f.l,f.h-f.l,np.nan); r=((raw.close-raw.low)/(raw.high-raw.low).where(raw.high>raw.low)).to_numpy()
    print("   IBS: adj vs raw signal differs on",int(((a<=.2)!=(r<=.2)).sum()),"days; |IBS-0.2|<1e-4:",int((abs(a-.2)<1e-4).sum()),"of them signal",int(((abs(a-.2)<1e-4)&(a<=.2)).sum()), "rounded raw cents/64ths would differ:",
      int(((a<=.2)!=(np.round(r,4)<=.2)).sum()), "days high=low", int((f.h==f.l).sum()))
    q=np.flatnonzero((a<=.2)!=(r<=.2))[:6]; print("   ",[(str(f.dates[i].date()),a[i],r[i]) for i in q])
f=Etf("etf_SPY",END); mine=rsi_dip(f.c,f.c,250); print("RSI close to 10 (1e-3):",int((abs(el.wilder_rsi(f.c)-10)<1e-3).sum()))
print("\nT10 dates where a fill is not on the NYSE day")
r=t10.run(end=END).trades; cal=el.calendar().index; m=np.asarray(cal.year*12+cal.month); e=np.flatnonzero(np.diff(m,append=-1)); 
want=pd.DataFrame({"a":cal[e-3],"b":cal[e]},index=cal[e].to_period("M"))
g=r.set_index(r.entry_time.dt.to_period("M")); j=g.join(want); bad=j[(j.entry_time.dt.normalize()!=j.a)|(j.exit_time.dt.normalize()!=j.b)]
print(bad[["entry_time","exit_time","a","b"]].to_string()); print("months without trade",want.loc["1982-09":"2022-12"].index.difference(g.index).tolist())
z=el.load("fut_ZN",["date"],end="2012-12-31"); zd=pd.DatetimeIndex(z.date); own=pd.Series(zd,index=zd).groupby(zd.to_period("M")).apply(lambda s:(s.iloc[-4],s.iloc[-1]) if len(s)>3 else None).dropna()
print("months where the file's own days give other dates:",[(str(p),str(x[0].date()),str(x[1].date())) for p,x in own.items() if p in want.index and (x[0]!=want.a[p] or x[1]!=want.b[p])])
