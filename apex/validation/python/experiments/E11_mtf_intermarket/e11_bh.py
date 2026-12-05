"""BH (and Holm) over the pre-registered secondary families of E11 family A/L (OOS p-values)."""
import json
import numpy as np
import e11lib as E

R = json.load(open(f"{E.OUT}/mtf_L3.json"))
fam = {}
# per-dataset ALIGNED - rest, OOS
fam["per_dataset_delta"] = [(f"{h}-{o}-{rid}", R[h][o]["per_ds_delta"][rid]["OOS"]) for h in ("DAY", "SCALP")
                            for o in ("DIR", "DOL") for rid in R[h][o]["per_ds_delta"]]
# other secondary contrasts
sec = []
for h in ("DAY", "SCALP"):
    for o in ("DIR", "DOL"):
        sec.append((f"{h}-{o} ALIGNED-OPPOSED", R[h][o]["delta_opp"]["OOS"]))
        sec.append((f"{h}-{o} chart alone", R[h][o]["chart_alone"]["OOS"]))
    for H in ("DIR_H6", "DIR_H24"):
        sec.append((f"{h} {H}", R[h][H]["OOS"]))
    sec.append((f"{h} logloss", R[h]["DIR"]["logloss"]))
    for r in ("HI", "LO"):
        sec.append((f"{h} row {r} alone", R[h]["row_alone"][r]["OOS"]))
for L in (2, 5):
    RL = json.load(open(f"{E.OUT}/mtf_L{L}.json"))
    for h in ("DAY", "SCALP"):
        for o in ("DIR", "DOL"):
            sec.append((f"L{L} {h}-{o}", RL[h][o]["delta_rest"]["OOS"]))
fam["secondary"] = sec
fam["leak"] = [(f"{h} {k} {c}", R[h]["leak"][k]["OOS"][c]) for h in ("DAY", "SCALP") for k in R[h]["leak"]
               for c in ("LEAK_minus_CONF", "DEV_minus_CONF")]
out = {}
for name, items in fam.items():
    ps = [x["p"] for _, x in items]
    rej, q = E.AS.benjamini_hochberg(ps)[:2]
    _, ph = E.AS.holm(ps)
    out[name] = []
    print(f"\n== {name} ({len(ps)} tests): BH rejections {int(np.sum(rej))}")
    for (k, x), qq, hh, rr in zip(items, q, ph, rej):
        out[name].append(dict(k=k, est=x["est"], lo=x["lo"], hi=x["hi"], p=x["p"], q_bh=float(qq), p_holm=float(hh)))
        print(f"{k:34s} {100*x['est']:+6.2f} [{100*x['lo']:+6.2f}, {100*x['hi']:+6.2f}] p {x['p']:.3f} BH q {qq:.3f} Holm {hh:.3f}{' *' if rr else ''}")
json.dump(out, open(f"{E.OUT}/bh.json", "w"), indent=1)
