"""Normalise every source to one parquet per key; write rows to open/ (date < 2023-01-01) and the full files to full/.
Prints only row counts and hashes. No price or return of a locked row is printed."""
import pandas as pd, os, sys, hashlib
E=sys.argv[1]; O=f"{E}/split/open"; F=f"{E}/split/full"; os.makedirs(O,exist_ok=True); os.makedirs(F,exist_ok=True)
LOCK=pd.Timestamp("2023-01-01"); D=f"{E}/data/daily-long"; I=f"{E}/data/intraday-other-markets"; C=f"{E}/data/crypto-and-events"
def put(k,d,date):
    d=d.reset_index(drop=True); assert d[date].is_monotonic_increasing and d[date].is_unique,k
    o=d[d[date]<LOCK]
    for p,x in((F,d),(O,o)): x.to_parquet(f"{p}/{k}.parquet",index=False)
    print(k,"full",len(d),"open",len(o),"open ends",o[date].max() if len(o) else None,hashlib.sha256(open(f"{O}/{k}.parquet","rb").read()).hexdigest()[:12],flush=True)
def old(s):
    d=pd.read_parquet(f"{E}/collect_intraday/pqold/{s}.parquet"); d=d.drop_duplicates("t",keep="first")
    a=d.t<pd.Timestamp("2019-01-01")
    u=pd.concat([d.t[a].dt.tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("UTC"),
                 (d.t[~a]+pd.Timedelta(hours=5)).dt.tz_localize("Europe/London",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("UTC")])
    n=int(u.isna().sum()); x=pd.DataFrame({"u":u,"open":d.o,"high":d.h,"low":d.l,"close":d.c}).dropna().sort_values("u").drop_duplicates("u",keep="first")
    print(s,"dropped by clock",n); return x
def one(u,x,tz,src): 
    return pd.DataFrame({"time_utc":u.dt.tz_localize(None),"time_local":u.dt.tz_convert(tz).dt.tz_localize(None),"open":x.open,"high":x.high,"low":x.low,"close":x.close,"suspect":x.get("suspect",0),"src":src})
def new(m):
    x=pd.read_csv(f"{I}/{m}_1m.csv.gz"); x["u"]=pd.to_datetime(x.time_utc).dt.tz_localize("UTC"); return x
NY="America/New_York"
for m,s in (("NAS100","nsxusd"),("SPX500","spxusd")):
    a=old(s); b=new(m); a=a[a.u<b.u.min()]
    put(m,pd.concat([one(a.u,a,NY,"old"),one(b.u,b,NY,"new")]),"time_local") if False else None
    x=pd.concat([one(a.u,a,NY,"old"),one(b.u,b,NY,"new")]).reset_index(drop=True); x["d"]=x.time_local
    # local time can repeat for one hour a year; market is closed then, so it must still be unique
    put(m,x.drop(columns="d"),"time_local")
Z={"DAX":"Europe/Berlin","CAC40":"Europe/Paris","FTSE100":"Europe/London","NIKKEI225":"Asia/Tokyo","HSI":"Asia/Hong_Kong","ASX200":"Australia/Sydney"}
for m,tz in Z.items():
    b=new(m); x=one(b.u,b,tz,"new"); n=x.time_local.duplicated().sum()
    if n: print(m,"repeated local minutes dropped",int(n)); x=x.drop_duplicates("time_local")
    x=x[x.time_local.diff().fillna(pd.Timedelta(minutes=1))>pd.Timedelta(0)] if not x.time_local.is_monotonic_increasing else x
    put(m,x,"time_local")
q=pd.read_csv("/home/user/m/apex/validation/data/NQL_1m.csv.gz"); u=pd.to_datetime(q.time,unit="ms",utc=True)
x=one(u,q,NY,"fut"); x["volume"]=q.volume; x.drop_duplicates("time_local").pipe(lambda x: x.to_parquet(f"{F}/NQFUT.parquet",index=False)); print("NQFUT full only",len(x))
for k in "SPY QQQ IEF TLT IWM EFA EEM EWJ EWG USO GLD SLV FXE FXY UUP DBC".split():
    x=pd.read_csv(f"{D}/etf/{k}.csv",parse_dates=["date"]); put(f"etf_{k}",x[["date","open","high","low","close","adj_open","adj_high","adj_low","adj_close","dividend","flags"]].astype({"flags":str}),"date")
for k in "ES ZN ZB CL NG GC SI HG 6E 6J 6B ZC ZS ZW".split():
    put(f"fut_{k}",pd.read_csv(f"{D}/futures_by_contract/{k}.csv",parse_dates=["date"]).astype({"flags":str}),"date")
put("VIX",pd.read_csv(f"{D}/index/VIX.csv",parse_dates=["date"])[["date","close"]],"date")
put("BILL",pd.read_csv(f"{D}/rates/tbill_3m_daily.csv",parse_dates=["date"])[["date","dtb3_bond_equiv_pct"]],"date")
B=f"{C}/btc_eth"
put("BTC_bitstamp_1d",pd.read_csv(f"{B}/bitstamp_btcusd_1d.csv",parse_dates=["date"]),"date")
put("ETH_coinbase_1d",pd.read_csv(f"{B}/coinbase_ETH-USD_1d.csv",parse_dates=["date"]),"date")
for c in("BTC","ETH"):
    x=pd.read_csv(f"{B}/deribit_{c}-PERPETUAL_funding_1h.csv"); x["time_utc"]=pd.to_datetime(x.time_utc).dt.tz_localize(None); put(f"{c}_funding_1h",x[["time_utc","interest_1h"]],"time_utc")
for f in("us_market_calendar","us_option_and_index_futures_expiries"):   # dates only, no prices: not locked
    x=pd.read_csv(f"{C}/events/{f}.csv"); [x.to_csv(f"{p}/{f}.csv",index=False) for p in(O,F)]; print(f,len(x))
