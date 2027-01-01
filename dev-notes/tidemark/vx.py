import json,sys,numpy as np,pandas as pd
d=json.load(open(sys.argv[1])); p=d["plots"]; t=pd.to_datetime(d["times"],unit="ms",utc=True).tz_convert("America/New_York")
b=pd.DataFrame({k:pd.to_numeric(pd.Series(p[k]),errors="coerce").values for k in ("anchor","em","vix","delta")},index=t)
print("vix non-null by hour",b.vix.notna().groupby(b.index.hour).mean().round(2).to_dict()); b["s"]=(b.index.tz_localize(None)+pd.Timedelta(hours=6)).normalize()
g=b.groupby("s").agg(anchor=("anchor","last"),em=("em","last"),v0=("vix","first"),v1=("vix","last"),f=("vix",lambda x:x.iloc[0])); print(g.tail(16).to_string()); print("delta nonzero",(b.delta!=0).mean())
