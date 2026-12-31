"""Dumps the library's daily frames and trades on open data, for comparison only. Prints nothing about returns."""
import os,sys
E=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0]=[E,E+"/lib",E+"/rules_a"]
import run_open as ro, edgelib as el, pandas as pd
for t in (sys.argv[1:] or ["t07","t08","t09","t10","t11","t12","t13","t14","t17","t18","t19","t20","t01","t02","t04","t15"]):
    ro.clear_cache(); r=ro.get_rule(t).run(end=el.OPEN_END); d=r.daily.copy(); d["net"]=el.net(d); d["net_s"]=el.net(d,True)
    d.to_parquet(f"libdump/{t}_daily.parquet")
    for v,f in r.variants.items():
        f=f.copy(); f["net"]=el.net(f); f.to_parquet(f"libdump/{t}_{v}.parquet")
    if r.trades is not None: r.trades.to_parquet(f"libdump/{t}_trades.parquet")
    if r.weights is not None: r.weights.to_parquet(f"libdump/{t}_weights.parquet")
    if r.events is not None: r.events.to_parquet(f"libdump/{t}_events.parquet"); r.controls.to_parquet(f"libdump/{t}_controls.parquet")
    print(t,len(d),flush=True)
