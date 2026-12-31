import numpy as np,pandas as pd
from mystats import test_A
from compare import *
for t in("t11","t12","t13","t14","t17"):
    s=[]
    for v in("c1555","c1559"):
        f=pd.read_parquet(f"{H}/mine_{t}_{v}.parquet"); l=pd.read_parquet(f"{H}/libdump/{t}_{v}.parquet"); b=f.index.intersection(l.index)
        a=test_A(f.y,f[["x0"]],f.index,B=10)["alpha_y"]; s.append(f"{v} alpha {100*a:.3f}/{100*ref.loc[t]['variant_alpha_annual_'+v]:.3f} days off {(abs(f.y[b]-l.net[b])>1e-7).sum()}, only-one {len(f)+len(l)-2*len(b)}")
    print(t,"; ".join(s))
f=pd.read_parquet(f"{H}/mine_t04.parquet"); e=f[f.s!=0]; c=f[f.s==0]; y=e.s*e.r-1e-4; z=y-e.s*c.r.mean(); a=z.mean()
v1=(y-e.s*c.r.mean()).var(ddof=1)/len(e); v2=e.s.mean()**2*c.r.var(ddof=1)/len(c)
print("t04 events",len(e),"alpha per event bp",a*1e4,"t",a/np.sqrt(v1+v2),"lib",ref.loc["t04"].open_trades,ref.loc["t04"].open_alpha*1e4,ref.loc["t04"].open_t)
