import json,pandas as pd
def L(f):
    r=json.load(open(f))["chart"]["result"][0]; q=r["indicators"]["quote"][0]
    d=pd.DataFrame({k:q[k] for k in("open","high","low","close","volume")},index=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert("America/New_York")); return d.dropna(subset=["close"])
