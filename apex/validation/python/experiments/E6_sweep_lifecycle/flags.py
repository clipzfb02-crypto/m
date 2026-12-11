# A.8 decision flags: stable = OOS point inside IS 95% CI; universal = per-TF IS CIs share a common value.
import json
import e6lib as L
R = {tf: json.load(open(L.OUT + f"res_{tf}.json")) for tf in L.TFS}
def flag(name, get):
    rows = {tf: get(R[tf]) for tf in L.TFS}
    st = {tf: (r[1][0] - 1e-9 <= r[2] <= r[1][1] + 1e-9) for tf, r in rows.items()}
    lo = max(r[1][0] for r in rows.values()); hi = min(r[1][1] for r in rows.values())
    uni = lo <= hi + 1e-9
    print(f"{name:28s} " + " | ".join(f"{tf}: IS {r[0]:.3f} [{r[1][0]:.3f},{r[1][1]:.3f}] OOS {r[2]:.3f} stable={'Y' if st[tf] else 'N'}" for tf, r in rows.items())
          + f" | universal={'Y' if uni else 'N'}" + (f" common [{lo:.3f},{hi:.3f}]" if uni else ""))
c = lambda r, s: r["cal"][s]
flag("N", lambda r: (c(r,"IS")["N"]["N"], c(r,"IS")["N"]["N_ci"], c(r,"OOS")["N"]["N"]))
flag("p", lambda r: (c(r,"IS")["p"]["p"], c(r,"IS")["p"]["p_ci"], c(r,"OOS")["p"]["p"]))
flag("p50x", lambda r: (c(r,"IS")["p50x"]["p50x"], c(r,"IS")["p50x"]["ci"], c(r,"OOS")["p50x"]["p50x"]))
flag("K", lambda r: (c(r,"IS")["K"]["K"], c(r,"IS")["K"]["K_ci"], c(r,"OOS")["K"]["K"]))
flag("M", lambda r: (c(r,"IS")["M"]["M"], c(r,"IS")["M"]["M_ci"], c(r,"OOS")["M"]["M"]))
for H in ("3", "5", "10", "20"):
    for q in ("d50", "d80"):
        flag(f"{q}(H={H}) level", lambda r: (r["approach"]["IS"][H][f"{q}_level"], r["approach"]["IS"][H][f"{q}_level_ci"], r["approach"]["OOS"][H][f"{q}_level"]))
flag("beta level", lambda r: (r["approach"]["IS"]["beta_level"]["beta"], r["approach"]["IS"]["beta_level"]["ci"], r["approach"]["OOS"]["beta_level"]["beta"]))
