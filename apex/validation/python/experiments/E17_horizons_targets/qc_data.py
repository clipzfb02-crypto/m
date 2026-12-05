import sys, glob, json
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models")
import numpy as np, pandas as pd
import e15data as D
for nm in ["NQL_1h","ES_1h","YM_1h","RTY_1h","CL_1h","BTC_1h","NQL_15m","NQL_5m","NQ_5m","ES_5m","YM_5m","RTY_5m"]:
    d, m = D.load(nm)
    print(nm, len(d), d.ts.iloc[0], d.ts.iloc[-1], "segs", d.seg.nunique(), "bad", int(d.bad.sum()), "sess", d.sess.nunique())
# 1m raw spans
for s in ["ES","NQ","YM","RTY","CL","GC"]:
    f = glob.glob(D.CME + f"{s}/{s}_1min_*.csv")[0]; x = pd.read_csv(f)
    print(s, "1min", len(x), x.datetime.iloc[0], x.datetime.iloc[-1])
x = pd.read_csv(D.e2data.NQ1M, usecols=[0]); print("NQL 1min rows", len(x), x.iloc[0,0], x.iloc[-1,0])
print(json.dumps(D.qc_gc(), indent=1))
