import numpy as np,pandas as pd
from statsmodels.stats.multitest import multipletests
from mystats import test_A
from compare import PER,mask,H,ref
L=pd.read_csv(H+"/dry.csv",low_memory=False).set_index("id"); o={}; Ls={**{t:"2025-02-04" for t in("t01","t02","t07","t08","t09")},"t20":"2025-04-05"}
for t in L.index[L.status=="OPENED"]:
    f=pd.read_parquet(f"{H}/lockmine/mine_{t}.parquet"); X=[c for c in f if c[0]=="x" and c[1:].isdigit()]; end="2026-11-13" if t in("t01","t02") else "2026-12-30"; big=t in("t18","t19","t20"); pp=365 if t=="t20" else 252; r={}
    for q,s in(("L","2023-01-01"),("Lstar",Ls.get(t,"2023-01-01"))):
        g=f[(f.index>=s)&(f.index<=end)]; r[q]=test_A(g.y,g[X],g.index,21 if big else 10,"month" if t in("t08","t09","t10") else 21 if big else 10,ppy=pp,B=20000 if q=="Lstar" else 10); r[q]["net"]=g.y.mean()*pp
    o[t]=r
ids=[t for t in o if t not in("t01","t02")]; adj=dict(zip(ids,multipletests([o[t]["Lstar"]["p"] for t in ids],method="holm")[1]))
for t,r in o.items():
    pos=all(r[q][k]>0 for q in r for k in("net","alpha")); g3=ref.loc[t].raw_p<.00135; lab="FAIL" if not pos else "CANDIDATE" if t in("t01","t02") or not(g3 and adj[t]<.05) else "PROVEN" if t=="t20" else "REPLICATED"; R=L.loc[t]
    print(t,f"L net {100*r['L']['net']:.3f}/{100*R.L_annual_return:.3f} alpha {100*r['L']['alpha_y']:.3f}/{100*R.L_alpha_annual:.3f} | L* net {100*r['Lstar']['net']:.3f}/{100*R.Lstar_annual_return:.3f} alpha {100*r['Lstar']['alpha_y']:.3f}/{100*R.Lstar_alpha_annual:.3f} t {r['Lstar']['t']:.3f}/{R.Lstar_t:.3f} p {r['Lstar']['p']:.4f}/{R.p_lstar_raw:.4f} adj {adj.get(t,np.nan):.3f}/{R.p_lstar_adj:.3f} label {lab}/{R.label}","" if lab==R.label else "LABEL DIFFERS")
