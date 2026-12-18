# Part C, C0: placebo validity checks and the report numbers quoted from the JSON outputs.
import sys, json, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E6_sweep_lifecycle")
import e6lib as L
# placebo validity on ES 1h and NQL 5m
for nm, tf in (("ES", "1h"), ("NQL", "5m")):
    o = pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb")); b = o["bars"]; pl = o["pl"]; ev = o["ev"]
    H, Lo, C, Op = b["high"], b["low"], b["close"], b["open"]
    bad = 0; binbad = 0
    for r in pl.itertuples():
        t, P, s = r.ts, r.price, r.side
        if s == 1:
            ok = H[t - 10:t].max() < P and Op[t] <= P and H[t] > P
        else:
            ok = Lo[t - 10:t].min() > P and Op[t] >= P and Lo[t] < P
        bad += not ok
        binbad += L.pen_bin(r.pen0) != L.pen_bin(ev.pen0.values[r.real])
    print(nm, tf, "placebos", len(pl), "invalid", bad, "pen-bin mismatch", binbad,
          "same side", (pl.side.values == ev.side.values[pl.real.values]).all(),
          "same split", (pl.split.values == ev.split.values[pl.real.values]).mean(),
          "same sbk", (pl.sbk.values == ev.sbk.values[pl.real.values]).mean())
R = {tf: json.load(open(L.OUT + f"res_{tf}.json")) for tf in L.TFS}
for tf, r in R.items():
    c = r["cal"]["IS"]
    print(tf, "reclaimed<=20 share IS", round(c["N"]["share_reclaimed_within20"], 4), "cdf", c["N"]["cdf"][:4])
    print("  fail hazard j=1..10 real", [round(h["h_real"], 3) for h in c["M"]["hazard"]], "plac", [round(h["h_plac"], 3) for h in c["M"]["hazard"]])
    print("  reclaim hazard k=0..10 excess", [round(100 * h["excess"], 1) for h in c["haz_reclaim"]])
    d = r["double"]
    print("  both sides same bar:", {k: round(v["both_sides_same_bar"], 4) for k, v in d.items() if k != "_pooled"})
    print("  sat sum/dd:", {k: (round(v["sat_sum"], 3), round(v["sat_dd"], 3)) for k, v in d.items() if k != "_pooled"})
    print("  approach IS H10 curve:", {k: v for k, v in list(r["approach"]["IS"]["10"]["curve"].items())[:12]})
    for spl in ("IS", "OOS"):
        print("  edges", spl, {H: {k[5:]: round(100 * v["edge"], 1) for k, v in r["approach"][spl][H].items() if k.startswith("edge_")} for H in ("3", "5", "10", "20")})
    rr = r["expiry_reaction"]
    for spl in ("IS", "OOS"):
        print("  reaction within_N", spl, [(row["bucket"], round(100 * row["within_N"]["diff"], 1), [round(100 * x, 1) for x in row["within_N"]["ci"]]) for row in rr[spl] if "within_N" in row])
# merged share of candidates per TF
import re
for line in open(L.OUT + "build_log_1h_15m_5m.txt"):
    pass
log = open(L.OUT + "build_log_1h_15m_5m.txt").read().splitlines()
agg = {}
for ln in log:
    tf = ln.split()[0]; cand = int(re.search(r"cand (\d+)", ln).group(1)); m5 = int(re.search(r"5: (\d+)", ln).group(1))
    a = agg.setdefault(tf, [0, 0]); a[0] += cand; a[1] += m5
print("merged share", {k: round(v[1] / v[0], 4) for k, v in agg.items()})
for tf in L.TFS:
    u = json.load(open(L.OUT + f"unc_{tf}.json"))
    print(tf, "UNC IS", u["real_IS"], "OOS", u["real_OOS"], "pen0/penb", round(u["real_all"]["pen0_over_penb_median"], 2), "frac q", u["real_all"]["frac_q25_q50_q75"])
    print("   penb bins real_all CI:", {k: (round(v["P_reject"], 3), [round(x, 3) for x in v["ci"]]) for k, v in u["real_all"].items() if k.startswith("penb")})
    print("   penb bins placebo CI:", {k: (round(v["P_reject"], 3), [round(x, 3) for x in v["ci"]]) for k, v in u["placebo"].items() if k.startswith("penb")})
