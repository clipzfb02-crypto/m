"""Gates rebuilt from the numbers in open.csv, and gates 1, 2, 5, 6 from my own series. QUALIFIED.json compared."""
import json,numpy as np,pandas as pd
from compare import *
R=ref; Q=json.load(open(H+"/../results/QUALIFIED.json")); got=[]
for t,r in R.iterrows():
    if r.status!="RUN": assert not r.to_lock and r.raw_p==1; continue
    A=t!="t04"; g={"1":r.D_net_mean_day>0 and r.C_net_mean_day>0,"2":r.D_alpha>0 and r.C_alpha>0 and (not A or (r.D_emd_day>0 and r.C_emd_day>0)),"3":r.raw_p<.00135,"4":r.placebo_share_below>=.95,
      "5":r.open_stress_mean_day>0 and (t not in("t07","t08","t11","t12","t13","t14","t17") or r.variant_alpha_annual_next_open>0) and (t not in("t11","t12","t13","t14","t17") or (r.variant_alpha_annual_c1555>0 and r.variant_alpha_annual_c1555>=.5*r.variant_alpha_annual_c1559)),
      "6":(r.open_trades_kind=="trades" and min(r.D_trades,r.C_trades)>=30) or min(r.D_days_held,r.C_days_held)>=250}
    assert abs(max(r.open_p_nw,r.open_p_boot)-r.raw_p)<1e-12
    csv={k:all(str(r[c])!="False" for c in R if c.startswith(f"gate_{k}_")) for k in "123456"}; ok=all(g[k] for k in"12456") and r.raw_p<.05; got+=[t]*ok
    own=""
    try:
        f=pd.read_parquet(f"{H}/mine_{t}.parquet")
        if "pos" in f and t not in("t07","t18","t19"):
            e=[f.y[m].mean()-f.pos[m].mean()*f.x0[m].mean() for m in(mask(f.index,PER[t][0]),mask(f.index,PER[t][1]))]; own=f"own exposure-matched /y {np.round([100*252*v for v in e],2)} lib {np.round([100*252*r.D_emd_day,100*252*r.C_emd_day],2)}"
        if t=="t07":
            e=[f.y[m].mean()-f.pos[m].mean()*(f.x0[m].mean()-f.x1[m].mean()) for m in(mask(f.index,PER[t][0]),mask(f.index,PER[t][1]))]; own=f"own emd {np.round([252e2*v for v in e],2)} lib {np.round([252e2*r.D_emd_day,252e2*r.C_emd_day],2)}"
    except FileNotFoundError: pass
    print(t,"gates",{k:bool(v) for k,v in g.items()}, "" if g==csv else "CSV DIFFERS","to_lock",r.to_lock,"mine",ok,"| trades D,C",r.D_trades,r.C_trades,"held",r.D_days_held,r.C_days_held,"|",own)
print("qualified same as json",got==Q["qualified"],"k",len([t for t in got if t not in("t01","t02")]),Q["k"])
from mydaily import D
b=pd.read_parquet(D+"/BILL.parquet"); b=b[b.date>="2015"]; print(b.groupby(b.date.dt.year).dtb3_bond_equiv_pct.agg(["size","count"]).T.to_string())
