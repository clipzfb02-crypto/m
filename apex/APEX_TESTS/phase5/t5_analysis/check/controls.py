"""Control verdicts under the corrected R-67 (S9 T5 ruling check). Scratch only.
usage: T5_RUNS=runs2 T5_MEMB=key|keyfree python -I controls.py  -> one line per (variant, file, skip)
A control is DETECTED when its verdict FAILS, or when it leaves an unattributed disagreement ("DOL Price" or
"Swept DOL Price", j >= 13) on a bar where its unmodified twin has none at the same skip."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r67_eval as R
D = os.path.dirname(os.path.abspath(__file__)) + "/" + os.environ.get("T5_RUNS", "runs2") + "/"
DATA = {"ES34": "/home/user/m/apex/validation/data/ES_5m.csv.gz", "ES": "/home/user/m/apex/validation/data/ES_5m.csv.gz",
        "NQ": "/home/user/m/apex/validation/data/NQ_1h.csv.gz"}
PAIRS = [(v, "ES34", "hook") for v in ("pc1", "pc3", "pc5", "hd5", "hd8", "d1", "d2")] + \
        [("d1", "NQ", "hook"), ("hd7c16", "NQ", "hookc16"), ("pc3", "ES", "hook"), ("pc3", "NQ", "hook"), ("hd7", "NQ", "hook")]
PAIRS += [(a, "NQ", "hook") for a in ("hookc16",)]
base_cache = {}
def ev(v, ds, s):
    fF, fL = f"{D}{v}_{ds}_s0.json", f"{D}{v}_{ds}_s{s}.json"
    if not (os.path.exists(fF) and os.path.exists(fL)):
        return None
    return R.evaluate(json.load(open(fF)), json.load(open(fL)), s, DATA[ds], False)
for v, ds, b in PAIRS:
    for s in (250, 1000, 1009):
        key = (b, ds, s)
        if key not in base_cache:
            base_cache[key] = ev(b, ds, s)
        rb, rc = base_cache[key], ev(v, ds, s)
        if rb is None or rc is None:
            continue
        new = {}
        for sig in ("DOL Price", "Swept DOL Price", "DOL Dist ATR [L2]"):
            ub = set(rb["plots"][sig]["unatt_all"])
            new[sig] = sorted(j for j in rc["plots"][sig]["unatt_all"] if j >= 13 and j not in ub)
        nb = {sig: len(set(rc["plots"][sig]["bad_all"]) - set(rb["plots"][sig]["bad_all"])) for sig in ("DOL Price",)}
        verdict_fail = not rc["PASS"]
        cap_only = verdict_fail and all(rc["plots"][g]["unatt_btc"] <= R.TWO_H and rc["plots"][g]["tail_agree_pct"] >= 98.0 for g in rc["plots"])
        det = (verdict_fail and not (ds == "ES34" and cap_only)) or bool(new["DOL Price"] or new["Swept DOL Price"])
        eps = R.episodes(new["DOL Price"])
        print(f"{v:8s} {ds:4s} s{s:<5d} base={'PASS' if rb['PASS'] else 'FAIL'} verdict={'FAIL' if verdict_fail else 'PASS'}{'(cap only)' if cap_only else ''} "
              f"ubtc={rc['plots']['DOL Price']['unatt_btc']} newDis={nb['DOL Price']} newUnatt={len(new['DOL Price'])}/{len(new['Swept DOL Price'])} eps={eps[:5]} "
              f"-> {'DETECTED' if det else 'not detected'}", flush=True)
