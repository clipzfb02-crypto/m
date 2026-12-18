import json, sys
sys.path.insert(0, ".")
import lead_eval as E
R = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/t5_analystA/runs/"
res = {}
for ds, bar in (("ES5", 300000), ("GC5", 300000), ("NQ60", 3600000), ("BTC60", 3600000)):
    F = json.load(open(R + ds + "_s0.json"))
    ohlc = E.load_ohlc(F["meta"]["data"], 0)
    for s in (250, 1000):
        L = json.load(open(R + f"{ds}_s{s}.json"))
        c = E.core(F, L, s, bar, ohlc)
        res[f"{ds} s{s}"] = c
        for sig, r in c.items():
            print(ds, s, sig, {k: r[k] for k in ("n", "btc_all", "classes", "unattributed_btc", "unattributed_eps")})
            for d in r["detail"]: print("      ", d)
json.dump(res, open("lead_eval_A8.json", "w"), indent=1, default=lambda o: sorted(o))
