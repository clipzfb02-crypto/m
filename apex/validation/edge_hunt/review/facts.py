import numpy as np,pandas as pd
import myintra as mi
from compare import *
S,_,_=mi.days("NAS100"); full=[d for d in mi.FULL if pd.Timestamp("2010-12-06")<=d<=pd.Timestamp("2022-12-30")]; v=[d for d in full if d in S and mi.whole(S[d],960)]
print("full NYSE days",len(full),"not valid in NAS100",len(full)-len(v)); bad=sorted(set(full)-set(v)); print([str(d.date()) for d in bad if d.year in(2015,2020)])
Y={t:pd.read_parquet(f"{H}/mine_{t}.parquet").y for t in"t07 t08 t09 t10 t11 t12 t13 t14 t17 t18 t19 t20 t01 t02".split()}; c=pd.DataFrame(Y).loc["2010-12":].corr().round(2); print(c.to_string())
