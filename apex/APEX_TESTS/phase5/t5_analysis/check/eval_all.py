"""Evaluates every finished (variant, dataset) run set under r67_eval (and the S-chaining reading). Scratch only.
usage: python -I eval_all.py [variant_ds ...]   -> eval_all.json and a printed summary"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r67_eval as R

D = os.path.dirname(os.path.abspath(__file__)) + "/" + os.environ.get("T5_RUNS", "runs") + "/"
DATA = {"ES34": "/home/user/m/apex/validation/data/ES_5m.csv.gz", "ES": "/home/user/m/apex/validation/data/ES_5m.csv.gz",
        "NQ": "/home/user/m/apex/validation/data/NQ_1h.csv.gz"}
want = sys.argv[1:] or sorted({f.rsplit("_s", 1)[0] for f in os.listdir(D) if f.endswith(".json") and "_s" in f})
res = json.load(open(D + "../eval_" + os.environ.get("T5_RUNS", "runs") + "_" + R.MEMB + ".json")) if os.path.exists(D + "../eval_" + os.environ.get("T5_RUNS", "runs") + "_" + R.MEMB + ".json") else {}
for vd in want:
    v, ds = vd.rsplit("_", 1)
    fpath = f"{D}{vd}_s0.json"
    if not os.path.exists(fpath):
        continue
    FJ = json.load(open(fpath))
    for s in (250, 1000, 1009):
        lp = f"{D}{vd}_s{s}.json"
        if not os.path.exists(lp):
            continue
        LJ = json.load(open(lp))
        for chain in (False, True):
            r = R.evaluate(FJ, LJ, s, DATA[ds], chain)
            res[f"{vd} s{s}{' chain' if chain else ''}"] = r
            p = r["plots"]
            line = f"{vd:10s} s{s:<5d}{'chain' if chain else '     '} PASS={r['PASS']!s:5s} "
            for sig in ("DOL Price", "Swept DOL Price", "DOL Dist ATR [L2]"):
                q = p[sig]
                line += f"| {sig[:6]} n={q['n_dis']} btc={q['btc_all']} by={q['by_cause']} un={q['unattributed']} ubtc={q['unatt_btc']} " \
                        + (f"cap={q.get('cap_share_pct')} " if 'cap_share_pct' in q else f"n*={q.get('nstar')} ") + f"tail={q['tail_agree_pct']} "
            print(line)
            if not chain:
                print("      unatt eps DOL Price:", p["DOL Price"]["unatt_eps"], " Swept:", p["Swept DOL Price"]["unatt_eps"],
                      " Dist:", p["DOL Dist ATR [L2]"]["unatt_eps"][:6])
                print("      U:", r["U_objects"][:6], " units:", r["checks"]["unit_recompute_max_rel"], " laterChartPre:",
                      r["later_chart_prestart_inputs"], r["later_chart_prestart_sample"][:3], " ovf:", r["overflow_bars"],
                      " max nsN/rN/pool:", r["max_nsN"], r["max_rN"], r["max_pool"])
json.dump(res, open(D + "../eval_" + os.environ.get("T5_RUNS", "runs") + "_" + R.MEMB + ".json", "w"), indent=1, default=str)
