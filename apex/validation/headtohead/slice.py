#!/usr/bin/env python3
"""Head-to-head test of the project's indicators on the same NQ 5m bars, one slice per call.
Slice k scores bars [2000 + 5000k, 2000 + 5000(k+1)) of NQL_5m; every script starts 2000 bars earlier (warm-up).
Outcomes are read from the full file, so a trade may end after the slice. Writes sums and counts only, never prices.
  slice.py run K [--only NAME] [--work DIR]     slice.py report
"""
import sys, os, json, subprocess, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + "/../../..")
P = ROOT + "/apex/APEX_TESTS/phase6"; sys.path[:0] = [P + "/rt", P + "/vpd", P + "/ref"]
DATA = ROOT + "/apex/validation/data/"; WARM, STEP, MAXB, COST = 2000, 5000, 1200, 1.0
PINE = {"early": "DOL_Engine_early", "v2": "dol_engine_v2_00a405a", "xau": "XAUUSD_Fast_Balanced_Pro", "lfp": "liquidity-flow-pro"}
NAMES = ["early", "v2", "xau", "lfp", "apex"]; WEEK = 604800000
fa = lambda x: np.array([np.nan if v is None else float(v) for v in x])

def bars():
    import pandas as pd
    d = pd.read_csv(DATA + "NQL_5m.csv.gz")
    return d.time.values.astype(np.int64), d.open.values, d.high.values, d.low.values, d.close.values

def first(b, s, sd, T, st):
    """Bars s+1.. : 1 target first, 0 stop first, 2 both in one candle (counted as a loss), 3 still open after MAXB bars."""
    _, op, hi, lo, cl = b; e = min(s + 1 + MAXB, len(hi))
    for j in range(s + 1, e):
        tp = hi[j] >= T if sd > 0 else lo[j] <= T; sl = lo[j] <= st if sd > 0 else hi[j] >= st
        if sl: return (2 if tp else 0), (min(op[j], st) if sd > 0 else max(op[j], st)), j
        if tp: return 1, T, j
    return 3, cl[e - 1], e - 1

def add(o, k, week, pts, r, code):
    w = o["trades"].setdefault(k, {}).setdefault(str(week), [0, 0, 0, 0.0, 0.0, 0.0])
    w[0] += 1; w[1] += pts > 0; w[2] += code == 2; w[3] += pts; w[4] += pts * pts; w[5] += r

def score_targets(b, g0, lev, side, key, o, k0, k1):
    import rt_dol as D
    t0, op, hi, lo, cl = b; n = len(lev); g = np.arange(g0, g0 + n)
    pc = np.r_[cl[0], cl[:-1]]; tr = np.maximum(hi, pc) - np.minimum(lo, pc)
    atr = np.convolve(tr, np.ones(14) / 14)[:len(tr)]
    ok = np.isfinite(lev) & (side != 0); inn = (g >= k0) & (g < k1)
    o["bars"] += int(inn.sum()); o["shown"] += int((ok & inn).sum())
    i = np.flatnonzero(ok & inn); good = (lev[i] - cl[g[i]]) * side[i] > 0; o["wrong"] += int((~good).sum()); i = i[good]; t = g[i]
    d = np.abs(lev[i] - cl[t]); da = d / atr[t]; a = np.digitize(da, [1, 2, 3, 5])
    for H in (20, 60):
        h, f = D.reach(hi, lo, t, lev[i], side[i], H); m, _ = D.reach(hi, lo, t, 2 * cl[t] - lev[i], -side[i], H)
        for z in range(5):
            q = f & (a == z); c = o["reach"].setdefault("%d/%d" % (H, z), [0, 0, 0]); c[0] += int(q.sum()); c[1] += int(h[q].sum()); c[2] += int(m[q].sum())
    for v in d: x = str(int(min(v, 999) // 5) * 5); o["dist"][x] = o["dist"].get(x, 0) + 1
    for j in i:
        if j and ok[j - 1] and key[j] == key[j - 1]: continue
        s = g[j]; o["new"] += 1
        if s + 61 > len(hi): continue
        sd = side[j]; dd = (lev[j] - cl[s]) * sd
        for nm, q in (("1:1", 1.), ("3:1", 3.), ("6:1", 6.)):
            c, x, _ = first(b, s, sd, lev[j], cl[s] - sd * dd / q); p = (x - cl[s]) * sd - COST
            add(o, nm, t0[s] // WEEK, p, p / (dd / q), c)

def run(k, only, work):
    b = bars(); N = len(b[0]); g0 = STEP * k; k0 = g0 + WARM; k1 = min(k0 + STEP, N); L = k1 - g0
    if k0 >= N: sys.exit("no such slice")
    for nm in only:
        out = "%s/results/%s_%02d.json" % (HERE, nm, k); w = "%s/%s_%02d" % (work, nm, k); t = time.time()
        if os.path.exists(out): continue
        o = dict(name=nm, slice=k, bars=0, shown=0, wrong=0, new=0, reach={}, dist={}, trades={})
        if nm == "apex":
            subprocess.run([sys.executable, "-I", P + "/ref/tests/run_plain.py", "--data", "NQL_5m", "--symbol", "NQ", "--skip", str(g0), "--bars", str(L), "--stream-dir", w],
                           check=True, stdout=open(w + ".log", "w"), stderr=subprocess.STDOUT)
            import rt_dol as D, vpd as V
            d = D.DolRun(V.load_run(w)); a = D.holds_r142(d); n = d.run.n; tm = np.asarray(d.run.ohlc["time"], np.int64)
            off = int(np.searchsorted(b[0], tm[0])); assert np.array_equal(b[0][off:off + n], tm)
            lev = np.full(n, np.nan); sd = np.zeros(n); lev[a["t"]] = a["P"][a["t"]]; sd[a["t"]] = a["side"][a["t"]]
            score_targets(b, off, lev, sd, np.nan_to_num(d.col("t5 hStartB"), nan=-1), o, k0, k1)
        else:
            src = "%s/apex/legacy/%s.pine" % (ROOT, PINE[nm])
            if nm == "xau":  # PineTS has no broker: its position is always 0, so the "nothing in the market" purge would close every trade after 2 bars
                txt = open(src).read(); old = "if bar_index - tb >= 2 and strategy.position_size == 0"; assert txt.count(old) == 1
                src = w + ".pine"; open(src, "w").write(txt.replace(old, "if false"))
            c = ["node", "--max-old-space-size=3000", ROOT + "/apex/validation/pine/run_pinets.mjs", "--script", src,
                 "--data", DATA + "NQL_5m.csv.gz", "--tf", "5", "--symbol", "MNQ", "--skip", str(g0), "--bars", str(k1), "--append", "%s/%s.pine_append" % (HERE, nm), "--out", w + ".json", "--max-loops", "0"]
            if nm == "early": c += ["--lower", DATA + "NQL_1m.csv.gz@1"]
            subprocess.run(c, check=True, stdout=open(w + ".log", "w"), stderr=subprocess.STDOUT)
            j = json.load(open(w + ".json")); q = {x: fa(v) for x, v in j["plots"].items() if x.startswith("X_")}
            assert np.array_equal(np.array(j["times"], np.int64), b[0][g0:k1]); os.remove(w + ".json"); g = np.arange(g0, k1); inn = g >= k0
            if nm == "xau":
                o["bars"] = int(inn.sum()); cl = b[4]; op = b[1]
                for i in np.flatnonzero(np.nan_to_num(q["X_sig"]) * inn):
                    s = g[i]; sd = q["X_sig"][i]
                    if s + 61 > N: continue
                    en = op[s + 1]; rk = (en - q["X_sl"][i]) * sd; o["new"] += 1
                    if rk <= 0: o["wrong"] += 1; continue
                    for z in (1., 2., 3.):
                        cd, x, _ = first(b, s, sd, en + sd * rk * z, q["X_sl"][i]); p = (x - en) * sd - COST; add(o, "stop, target %gR" % z, b[0][s] // WEEK, p, p / rk, cd)
                rk = np.nan; dR = np.diff(np.nan_to_num(q["X_sumR"]), prepend=0.0); dC = np.diff(np.nan_to_num(q["X_cntR"]), prepend=0.0)
                for i in range(len(g)):  # the script's own exits (partials, break-even, trailing); one trade at a time, a close comes before a new signal
                    if dC[i] and inn[i]: assert dC[i] == 1 and rk > 0; p = dR[i] * rk - COST; add(o, "own exits", b[0][g[i]] // WEEK, p, p / rk, 0)
                    if np.nan_to_num(q["X_sig"][i]): rk = abs(cl[g[i]] - q["X_sl"][i])
            else:
                T, I = q["X_trig"], q["X_id"]; cl = b[4][g0:k1]
                if nm == "early":
                    sd = np.nan_to_num(q["X_side"]); o["flow_ok"] = [float(np.nanmean(q["X_ofb"][inn])), float(np.nanmean(q["X_ofs"][inn]))]; o["cost_ticks"] = q["X_cost"][-1]
                    for i in np.flatnonzero(np.isfinite(q["X_exR"]) & inn): r = q["X_exR"][i]; add(o, "own R", b[0][g[i]] // WEEK, r, r, 0)
                elif nm == "lfp":
                    sd = np.nan_to_num(q["X_dom"]); T = np.where(sd != 0, T, np.nan)
                else:
                    sd = np.zeros(len(T))
                    for i in range(len(T)):
                        if np.isfinite(T[i]): sd[i] = sd[i - 1] if i and I[i] == I[i - 1] and sd[i - 1] else np.sign(T[i] - cl[i])
                score_targets(b, g0, T, sd, I, o, k0, k1)
        o["sec"] = round(time.time() - t); json.dump(o, open(out + ".tmp", "w"), default=float, sort_keys=True); os.replace(out + ".tmp", out); print("done", nm, k, o["sec"], "s", flush=True)

def report():
    import glob
    fs = {}
    for f in sorted(glob.glob(HERE + "/results/*.json")): o = json.load(open(f)); fs.setdefault(o["name"], []).append(o)
    for nm, L in fs.items():
        S = lambda k: sum(o[k] for o in L)
        print("\n== %s: slices %d missing %s bars %d" % (nm, len(L), sorted(set(range(42)) - {o["slice"] for o in L}), S("bars")), "shown %.3f wrong %.4f new/100 %.1f" % (S("shown") / S("bars"), S("wrong") / max(1, S("shown") or S("new")), 100 * S("new") / S("bars")))
        for H in (20, 60):
            c = np.array([[o["reach"].get("%d/%d" % (H, z), [0, 0, 0]) for z in range(5)] for o in L], float).sum(0)
            if c.sum(): print("  reach %d bars: %.3f mirror %.3f | by ATR distance" % (H, c[:, 1].sum() / c[:, 0].sum(), c[:, 2].sum() / c[:, 0].sum()), [tuple(float(round(v, 3)) for v in (x[0] / c[:, 0].sum(), x[1] / x[0], x[2] / x[0])) for x in c if x[0]])
        d = {}
        for o in L:
            for x, v in o["dist"].items(): d[int(x)] = d.get(int(x), 0) + v
        if d: ks = sorted(d); cs = np.cumsum([d[x] for x in ks]); print("  median distance about", ks[int(np.searchsorted(cs, cs[-1] / 2))] + 2.5)
        if nm == "early": print("  cost ticks", {o["cost_ticks"] for o in L}, "flow", np.mean([o["flow_ok"] for o in L], 0).round(3))
        for k in sorted({k for o in L for k in o["trades"]}):
            W = {}
            for o in L:
                for w, v in o["trades"].get(k, {}).items(): W[int(w)] = W.get(int(w), 0) + np.array(v, float)
            a = np.array([W[w] for w in sorted(W)]); T = a.sum(0); g = np.random.default_rng(1).integers(0, len(a), (4000, len(a)))
            B = a[g].sum(1); lo, hi = np.percentile(B[:, 3] / B[:, 0], [2.5, 97.5]); yr = np.array([1970 + (w * 7 + 3) / 365.2425 for w in sorted(W)]).astype(int)
            print("  %-16s n %d win %.3f tie %.3f avg %.3f 95%% [%.2f, %.2f] avgR %.3f by year" % (k, T[0], T[1] / T[0], T[2] / T[0], T[3] / T[0], lo, hi, T[5] / T[0]), {int(y): float(round(a[yr == y, 3].sum() / a[yr == y, 0].sum(), 3)) for y in sorted(set(yr))})

if __name__ == "__main__":
    if sys.argv[1] == "report": report()
    else:
        a = sys.argv; only = a[a.index("--only") + 1].split(",") if "--only" in a else NAMES; w = a[a.index("--work") + 1] if "--work" in a else "/tmp/h2h"; os.makedirs(w, exist_ok=True); run(int(a[2]), only, w)
