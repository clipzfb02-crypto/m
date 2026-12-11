"""Scratch evaluator of the lead architect's S9 T5 ruling (ARCH §20.2 R-67; VALIDATION_PLAN DEV-50).

Compares analyst A's T-ATTR (attribution/attr_rule.py, W = 199) with the W / P / S core of R-67 on probed PineTS runs.
"typed" marks a disagreement that the core cannot attribute: under R-67 it passes only with a recorded unit straddle
(U), which these runs do not instrument (the probe is attribution/probe_tpl.pine; no decision records). The one
baseline case, ES skip 250 bars 185-187, is analyst B's measured M2 straddle (adversarial.md). The OHLC liveness check
here covers point levels only and reads bars from the target's confirmation; R-67 reads the holding run's own bars.
This file is evidence for the ruling, not the S9 gate tool.

Runs (run1.sh, from apex/validation/pine): ES_5m.csv.gz, --bars 3400, skips 0 / 250 / 1000 / 1009, probe appended;
variants from mk_controls.py (base = APEX_ULTIMATE.pine at sha256 302e40e4..., PC-1 / PC-5 = analyst B's copies).
usage: python -I lead_eval.py RUNS_DIR base pc1 pc3 pc5 hd5 hd8   -> lead_eval.json, printed summary (lead_eval_out.txt)
"""
import json, sys, gzip, csv
sys.path.insert(0, "/home/user/m/apex/APEX_TESTS/phase5/t5_analysis/attribution")
import attr_rule as A
from attr_rule import same, episodes

KEYS = ("probe tgtFormT", "probe nearF", "probe chF")
POINT = {0: 1, 8: 1, 1: -1, 9: -1}   # kind -> side for point levels (BSL / range high above; SSL / range low below)


def load_ohlc(path, nbar):
    t, h, l = [], [], []
    with gzip.open(path, "rt") as f:
        r = csv.DictReader(f)
        for row in r:
            t.append(int(row["time"])); h.append(float(row["high"])); l.append(float(row["low"]))
    return t, h, l


def core(F, L, s, bar_ms, ohlc, W0=13, c_sel=2):
    n = len(L["times"]); T0 = L["times"][0]
    PF, PL = F["plots"], L["plots"]
    tix = {tt: i for i, tt in enumerate(ohlc[0])}
    out = {}
    for sig, rl in (("DOL Price", 0), ("Swept DOL Price", 1)):
        bad = [j for j in range(n) if not same(PF[sig][s + j], PL[sig][j])]
        badset = set(bad)
        ep = {}
        for a, b in episodes(bad):
            for j in range(a, b + 1): ep[j] = a

        def traded(run, idx):
            """OHLC check on the displayed target of run at its bar idx (full-run index for F): a point level traded
            through after its confirmation bar is inadmissible (it should be dead)."""
            P = run["DOL Price"][idx]; k = run["probe tgtKind"][idx]; ct = run["probe tgtConfT"][idx]
            if P is None or k is None or ct is None or int(k) not in POINT: return False
            sd = POINT[int(k)]
            t_idx = run_time(run, idx)
            i0 = tix.get(int(ct)); i1 = tix.get(t_idx)
            if i0 is None:
                i0 = next((i for i, tt in enumerate(ohlc[0]) if tt >= ct), None)
            if i0 is None or i1 is None: return False
            for i in range(i0 + 1, i1 + 1):
                if (sd == 1 and ohlc[1][i] > P) or (sd == -1 and ohlc[2][i] < P): return True
            return False

        def run_time(run, idx):
            return (F if run is PF else L)["times"][idx]

        def prestart(j):
            ks = []
            for x in range(max(0, j - 1 - rl), j - rl + 1):
                for k in KEYS:
                    for v in (PF[k][s + x], PL[k][x]):
                        if v is not None: ks.append(v)
            return any(v - 5 * bar_ms < T0 for v in ks)

        def admissible(j):
            x = j - rl
            if x < 0: return True
            return not (traded(PF, s + x) or traded(PL, x))

        cls = {}
        direct = set()
        for j in bad:
            if j < W0: c = "W"
            elif prestart(j):
                c = "P" if admissible(j) else "P_inadmissible"
            else: c = None
            if c in ("W", "P"): direct.add(j)
            cls[j] = c
        # tenure: the displayed target of either run was selected on a directly attributed bar (no chaining)
        def selbar(run, idx):
            P = run["DOL Price"]; i = idx
            while i > 0 and P[i - 1] is not None and P[idx] is not None and same(P[i - 1], P[idx]): i -= 1
            return i
        for j in bad:
            if cls[j] is not None and cls[j] != "P_inadmissible": continue
            if cls[j] == "P_inadmissible": continue
            # release after an attributed bar in the same episode
            if any(jj in direct and ep.get(jj) == ep[j] for jj in range(j - c_sel, j)):
                cls[j] = "S_release"; continue
            x = j - rl
            ok = False
            if x >= 0 and admissible(j):
                sf = selbar(PF["DOL Price"] and PF, s + x) - s
                sl = selbar(PL, x)
                for sb in (sf, sl):
                    if sb < 0 or any(y in direct for y in (sb - 1, sb, sb + rl)): ok = True
            cls[j] = "S_tenure" if ok else "typed"
        if rl == 1 and "DOL Price" in out:
            pa = out["DOL Price"]["_att"]
            for j in bad:
                if cls[j] in ("typed", "P_inadmissible") and (j - 1) in pa:
                    cls[j] = "swept_inherits"
        counts = {}
        for c in cls.values(): counts[c] = counts.get(c, 0) + 1
        un = [j for j in bad if cls[j] in ("typed", "P_inadmissible")]
        ueps = episodes(un)
        det = []
        for a, b in ueps[:6]:
            x = a - rl
            det.append({"ep": [a, b], "cls": cls[a], "F": [PF["DOL Price"][s + x], PF["probe tgtKind"][s + x], PF["probe tgtFormT"][s + x] and (PF["probe tgtFormT"][s + x] - T0) // bar_ms],
                        "L": [PL["DOL Price"][x], PL["probe tgtKind"][x], PL["probe tgtFormT"][x] and (PL["probe tgtFormT"][x] - T0) // bar_ms]})
        out[sig] = {"n": len(bad), "btc_all": bad[-1] + 1 if bad else 0, "classes": counts,
                    "unattributed_btc": un[-1] + 1 if un else 0, "unattributed_eps": len(ueps), "detail": det,
                    "_att": set(j for j in bad if cls[j] not in ("typed", "P_inadmissible"))}
    return out


if __name__ == "__main__":
    D = sys.argv[1]
    ohlc = load_ohlc("/home/user/m/apex/validation/data/ES_5m.csv.gz", 3400)
    res = {}
    for v in sys.argv[2:]:
        F = json.load(open(f"{D}/{v}_s0.json"))
        for s in (250, 1000, 1009):
            try:
                L = json.load(open(f"{D}/{v}_s{s}.json"))
            except FileNotFoundError:
                continue
            a = A.evaluate(F, L, s)
            aa = {k: (vv["pass"], vv["unattributed"]["bars_to_converge"], vv["attributed_postW_pct"]) for k, vv in a["signals"].items()}
            c = core(F["plots"] and F, L, s, 300000, ohlc)
            res[f"{v} s{s}"] = {"A_T-ATTR(pass,unatt_btc,postW%)": aa, "lead_core": c}
            print(f"== {v} s{s}  A:", aa)
            for sig, r in c.items():
                print("   lead", sig, {k: r[k] for k in ("n", "btc_all", "classes", "unattributed_btc", "unattributed_eps")})
                for d in r["detail"]: print("      ", d)
    json.dump(res, open(f"{D}/lead_eval.json", "w"), indent=1, default=lambda o: sorted(o))
