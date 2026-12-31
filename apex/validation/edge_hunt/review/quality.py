import os,glob,pandas as pd,numpy as np
D=os.environ.get("EDGE_DATA",os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"split/open"))
for f in sorted(glob.glob(D+"/etf_*.parquet")):
    d=pd.read_parquet(f); k=os.path.basename(f)[4:-8]
    r=d.close.pct_change(); a=d.adj_close.pct_change(); q=(d.adj_close/d.close)
    # adjusted return should equal (close+div)/prev close - 1
    e=((d.close+d.dividend)/d.close.shift()-1-a)
    fac=q/ q.shift()-1
    bad_ohlc=((d.high<d[["open","close"]].max(axis=1)-1e-6*d.close)|(d.low>d[["open","close"]].min(axis=1)+1e-6*d.close)).sum()
    adjcons=max(abs(d.adj_open/d.open/q-1).max(),abs(d.adj_low/d.low/q-1).max(),abs(d.adj_high/d.high/q-1).max())
    wk=(d.date.dt.dayofweek>4).sum()
    print(f"{k:4s} n{len(d)} {d.date.iloc[0].date()} dup{d.date.duplicated().sum()} wkend{wk} zero_ret{(r==0).sum()} hi=lo {(d.high==d.low).sum()} badohlc{bad_ohlc} adjmiss {abs(e).max():.5f} n>1bp {(abs(e)>1e-4).sum()} factorjumps w/o div {((abs(fac)>1e-5)&(d.dividend==0)).sum()} adjcons {adjcons:.1e} maxmove {a.abs().max():.3f} {d.date[a.abs().idxmax()].date()} divs{(d.dividend>0).sum()} flags {pd.Series(d["flags"].astype(object)).dropna().astype(str).replace('nan',np.nan).dropna().value_counts().to_dict() if 'flags' in d else ''}")
for f in sorted(glob.glob(D+"/fut_*.parquet")):
    d=pd.read_parquet(f); k=os.path.basename(f)[4:-8]; a=d.close_ratio_adj.pct_change(); fl=pd.Series(d["flags"].astype(object)).astype(str)
    g=d.date.diff().dt.days
    i=a.abs().nlargest(4).index
    same=d.contract==d.contract.shift()
    raw=d.close/d.close.shift()-1
    mism=(abs(raw-a)>1e-6)&same
    print(f"{k:3s} n{len(d)} {d.date.iloc[0].date()} neg{(d.close<=0).sum()} adjneg{(d.close_ratio_adj<=0).sum()} roll{int(d.roll_day.sum())} gaps>5 {int((g>5).sum())} same-contract mismatch {int(mism.sum())} flags {fl[fl!='nan'].value_counts().head(4).to_dict()} big {[(str(d.date[j].date()),round(a[j],3),d.contract[j]) for j in i]}")
