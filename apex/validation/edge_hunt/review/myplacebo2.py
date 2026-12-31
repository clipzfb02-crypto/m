import numpy as np,pandas as pd,mydaily as md
from compare import *
R=np.random.default_rng(5); N=10000
f=pd.read_parquet(f"{H}/mine_t07.parquet"); Z=np.column_stack([np.ones(len(f)),f.x0,f.x1]); w=np.linalg.pinv(Z)[0]; p=f.pos.to_numpy(); d=(f.x0-f.x1).to_numpy(); c=p*d-f.y.to_numpy(); n=len(f); a=np.array([w@(np.roll(p,k)*d-np.roll(c,k)) for k in R.integers(60,n-59,N)])
print("t07 whole path shifted: share below",(a<w@f.y).mean())
f=pd.read_parquet(f"{H}/mine_t17.parquet"); f=f[f.index>="1994"]; x=f.x0.to_numpy(); w=np.linalg.pinv(np.column_stack([np.ones(len(f)),x]))[0]; ng=np.r_[0,np.diff(f.index).astype("timedelta64[D]").astype(float)]
pr=np.r_[False,f.index.dayofweek.to_numpy()[:-1]==0]&(ng==1); cand=np.flatnonzero(pr); K=int(f.pos.sum()); u=w*(x-1.2e-4-(.003+4.8e-4)*ng/365); a=np.array([u[R.choice(cand,K,replace=False)].sum() for _ in range(N)])
print("t17 drawn from ALL Mondays:",len(cand),"events",K,"share below",(a<w@f.y).mean())
