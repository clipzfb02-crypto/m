import pandas as pd,sys,glob,os
O=sys.argv[1]
for f in sorted(glob.glob(O+"/*.parquet")):
    k=os.path.basename(f)
    import pyarrow.parquet as pq
    p=pq.ParquetFile(f); print(k,p.metadata.num_rows,p.schema_arrow.names)
for k in ["etf_SPY","etf_IEF","fut_ZN","BILL","BTC_bitstamp_1d","ETH_coinbase_1d","BTC_funding_1h"]:
    d=pd.read_parquet(f"{O}/{k}.parquet"); print(k); print(d.head(3).to_string()); print(d.tail(2).to_string())
    if "flags" in d: print(d.flags.value_counts().head(12))
