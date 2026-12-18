"""ARCH §20.2 R-142…R-149 (2026-12-18, revised after review the same day): evidence for the shown-DOL hold rule, on
SYNTHETIC data only. It is evidence for the parameter choice only; it is not a parity oracle (R-148).

Data rule (apex/APEX_TESTS/phase6/DATA_TOUCH.md; VALIDATION_PLAN §2.2): no D1-D10 market window is read. Every series
is a generated zero-drift random walk (the generator of apex/APEX_TESTS/phase6/ref/tests/test_r67_export.py `walk`,
5-minute bars), rounded to the NQ preset's tick (0.25), symbol preset NQ, Day Trading, Horizon Auto = 60; the H = 20
and H = 120 rows use Trading style Custom. Zero drift is the honest null for reach geometry (E1: no direction model
beats it), so these numbers compare selection rules; they are not market statistics.

What it does:
1. Runs SUT-R (apex/APEX_TESTS/phase6/ref, the independent Python implementation of ARCH, never the .pine) on each
   walk. Inside this process only, SUT-R's R-67 export is wrapped to also record every live lqPool object with its
   key (kind, keyTk, formT), state, near price and the E10 caches d and pPrior (the prior of the bar's own cell:
   RESEARCH on NQ 5m at H = 60). No SUT-R file is edited.
2. Scores the built rule (P0: R-19's side hold + F-30b, the engine's own shown target) and replays hold rules on the
   engine's own T₊/T₋, pool keys, d and pPrior, with R-142's four steps (outcome by one tick of the near price as of
   t−1, R-144; removal / band; rival; start) and R-144's once-only flag (a target that ended a hold as reached is
   never shown again; where T of a side is flagged, that side's candidate is its next eligible candidate).
3. Prints, per rule:
   - changes per 100 engine bars (holds started);
   - reached while shown (share of ended holds that ended reached);
   - reached within H from start, and abandoned (ended unreached, but traded through within H of its start);
   - ping-pong (the same key (side, kind, keyTk, formT) starting a hold within 10 engine bars of an earlier start);
   - per-bar reach: on each engine bar, is the target shown on that bar traded through within the next H bars;
   - the share of engine bars on which the shown target has the highest prior of {c₊, c₋, shown} ("best"), the share
     on which another candidate's prior is >= the shown target's + 0.20 ("weak"), and the mean prior shortfall;
   - median hold length and how holds ended.
   "Reached while shown" rises with any longer hold (a held target on a zero-drift walk is reached eventually), so it
   is not by itself an accuracy measure; per-bar reach and the weak share are the accuracy side of the trade-off.

Usage (APEX venv; stdlib + numpy):
  $PY -I r142_dol_hold_sim.py [--seeds 1,2,3,4] [--hseeds 1,2] [--bars 12000] [--jobs 4] [--cache DIR] [--write-csv DIR]
(about 3 minutes with 4 jobs). The committed .out.txt is the default run; --seeds 5,6,7,8 --hseeds "" gives the
fresh-seed check quoted in ARCH R-142.
--write-csv writes the walks (tick-rounded) as run_pinets.mjs CSVs (time in epoch ms) for the BUILD_PLAN S17 runs.
--cache keeps the SUT-R runs as pickles in DIR and reuses them.
"""
import argparse
import collections
import math
import os
import pickle
import statistics as S
import sys
from multiprocessing import Pool

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "APEX_TESTS",
                                    "phase6", "ref"))
M5 = 300_000
W0 = 600                       # replay start: after SUT-R warm-up (bar 513) and the Draw Score ring
ZONES = {2, 3, 4, 5}           # KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN (sutr_types LIFE_ZONE_KINDS)
LIVE = {4, 5, 6, 11}
TICK = 0.25                    # NQ preset mintick (sutr_types SYMBOLS["NQ"])
WHY = {1: "first", 2: "reached", 3: "removed", 4: "left the band", 5: "replaced", 6: "expired (rejected variant)"}


def _imports():
    sys.path[:0] = [REF, os.path.join(REF, "tests")]
    import sutr_engine as E  # noqa: E402
    import sutr_ranking as R  # noqa: E402
    from test_r67_export import walk  # noqa: E402
    return E, R, walk


def nq_walk(walk, n, seed):
    """The test walk rounded to the 0.25 tick (monotone rounding keeps low <= open, close <= high)."""
    c = walk(n, tf_ms=M5, seed=seed)
    for x in c:
        for k in ("open", "high", "low", "close"):
            x[k] = round(x[k] / TICK) * TICK
    return c


def _patch(E, R):
    """Record every live pool object with its key and E10 caches (this process only; SUT-R files are not edited)."""
    if getattr(R, "_r142_patched", False):
        return
    orig = R.r67_export

    def r67_export(st, out, pool, best, mode):
        orig(st, out, pool, best, mode)
        out.holdPool = tuple((int(x.side), int(x.kind), int(x.keyTk), int(x.formT), int(x.st), float(x.price),
                              float(x.dAtr), float(x.pPrior)) for x in pool if int(x.st) in LIVE)

    R.r67_export = r67_export
    R._r142_patched = True
    E.RECORD_FIELDS = E.RECORD_FIELDS + (
        E.RecField("holdPool", "", E.PERSIST, "E10", lambda c, e, b, o: getattr(o.m17, "holdPool", ()), (),
                   plot=False, src="r142_dol_hold_sim (process-local)"),)


def run_seed(args):
    seed, n, hz, cache = args
    path = os.path.join(cache, f"r142_{hz}_{seed}_{n}.pkl") if cache else None
    if path and os.path.isfile(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    E, R, walk = _imports()
    _patch(E, R)
    c = nq_walk(walk, n, seed)
    sc = {"symbol": "NQ", "tf": "5"}
    if hz != "auto":
        sc["inputs"] = {"style": "Custom", "horizon": hz}
    out = E.run(c, sc, True)
    r = out["records"]
    keep = ("engine", "atr14", "hH", "leadSide", "dolSide", "dolPx", "dolKey0", "tgtKindUp", "tgtKindDn",
            "pPriorUp", "pPriorDn", "r67TUp", "r67TDn", "holdPool", "class9")
    d = {k: r[k] for k in keep}
    d["ohlc"] = [(x["open"], x["high"], x["low"], x["close"]) for x in c]
    d["seed"], d["hz"] = seed, hz
    if path:
        os.makedirs(cache, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(d, f)
    return d


def through(side, p, hi, lo):
    return hi > p if side == 1 else lo < p


# ---- the built rule (P0) ------------------------------------------------------------------------------------------
def baseline(d):
    o = d["ohlc"]
    eps, cur, bars = [], None, {}
    for t in range(W0, len(o)):
        if not d["engine"][t]:
            continue
        sd, px = d["dolSide"][t], d["dolPx"][t]
        key = (sd, d["dolKey0"][t]) if sd != 0 and px == px else None
        if not (cur and key == cur["key"]):
            if cur:
                cur["end"], cur["why"] = t, 0
                eps.append(cur)
            cur = None
            if key:
                kind = int(d["tgtKindUp" if sd == 1 else "tgtKindDn"][t])
                cur = dict(key=key, side=sd, start=t, P={}, p_start=px, kind=kind, why=None)
        if cur:
            cur["P"][t] = px
            pu, pd = d["pPriorUp"][t], d["pPriorDn"][t]
            ps = pu if sd == 1 else pd
            bars[t] = (sd, px, ps, max(x for x in (pu, pd) if x == x))
        else:
            bars[t] = None
    if cur:
        cur["end"] = len(o)
        eps.append(cur)
    # reached while shown: one tick through the price as of the previous engine bar, while shown
    for e in eps:
        e["hit"] = False
        last = e["P"][e["start"]]
        for t in range(e["start"] + 1, min(e["end"] + 1, len(o))):
            if through(e["side"], last, o[t][1], o[t][2]):
                e["hit"] = True
                break
            last = e["P"].get(t, last)
        if e["why"] == 0:
            e["why"] = 2 if e["hit"] else 5
    return eps, bars


# ---- the replayed rules -------------------------------------------------------------------------------------------
class Rule:
    """kind: 'plain' (R-142: count bars with lead >= delta, reset otherwise), 'hyst' (reset only below delta/2),
    'tier' (lead >= delta for n bars, or lead >= delta2 for n2 bars), 'nearest' (the start rule on every bar)."""

    def __init__(self, label, kind="plain", delta=0.20, n=None, n_div=5, delta2=None, n2=None, flag=True,
                 expiry=False):
        self.label, self.kind, self.delta, self.n, self.n_div = label, kind, delta, n, n_div
        self.delta2, self.n2, self.flag, self.expiry = delta2, n2, flag, expiry

    def N(self, H):
        return self.n if self.n is not None else math.ceil(H / self.n_div)


def _cand(d, t, sd, pool, hit):
    """c_σ: T_σ of the engine (F-30b, retention), unless flagged; then the next eligible candidate in §8.3 order."""
    T = d["r67TUp" if sd == 1 else "r67TDn"][t]
    if T is not None:
        k = (sd, int(T[0]), int(T[1]), int(T[2]))
        if k not in hit and k in pool:
            return k
    el = [(-v[3], v[2], k) for k, v in pool.items()
          if k[0] == sd and k not in hit and 0.25 <= v[2] <= 6.0]
    return min(el)[2] if el else None


def _f31(pool, cp, cm):
    """F-31 on the two candidates: the higher prior by more than 1e-6, else the smaller raw d, ties +1."""
    if cp and cm:
        pp, pm = pool[cp][3], pool[cm][3]
        if pp > pm + 1e-6:
            return cp
        if pm > pp + 1e-6:
            return cm
        return cm if pool[cm][2] < pool[cp][2] else cp
    return cp or cm


def replay(d, rule):
    o = d["ohlc"]
    eps, cur, hit, bars = [], None, set(), {}
    c1 = c2 = 0
    for t in range(W0, len(o)):
        if not d["engine"][t]:
            continue
        H = d["hH"][t]
        N = rule.N(H)
        hi, lo = o[t][1], o[t][2]
        pool = {(s, k, tk, ft): (st, px, dd, pp) for s, k, tk, ft, st, px, dd, pp in d["holdPool"][t]}
        why, new = None, None
        if cur:
            if through(cur["side"], cur["P1"], hi, lo):                       # 1. outcome (R-144)
                why = 2
                if rule.flag:
                    hit.add(cur["key"])
            else:                                                             # 2. removal / band
                x = pool.get(cur["key"])
                if x is None:
                    why = 3
                elif not (x[2] == x[2] and 0 <= x[2] <= 6.6):
                    why = 4
                elif rule.expiry and t - cur["start"] >= H:
                    why = 6
        cp, cm = _cand(d, t, 1, pool, hit), _cand(d, t, -1, pool, hit)
        if cur and why is None:                                               # 3. rival
            ps = pool[cur["key"]][3]
            rv = [k for k in (cp, cm) if k and k != cur["key"]]
            r = max(rv, key=lambda k: (pool[k][3], -pool[k][2], k[0])) if rv else None
            lead = pool[r][3] - ps if r else -1.0
            if rule.kind == "nearest":
                pick = _f31(pool, cp, cm)
                if pick and pick != cur["key"]:
                    why, new = 5, pick
            else:
                if lead >= rule.delta - 1e-12:
                    c1 += 1
                elif rule.kind != "hyst" or lead < rule.delta / 2:
                    c1 = 0
                if rule.kind == "tier":
                    c2 = c2 + 1 if lead >= rule.delta2 - 1e-12 else 0
                if c1 >= N or (rule.kind == "tier" and c2 >= rule.n2):
                    why, new = 5, r
        if why or cur is None:
            if cur:
                cur["end"], cur["why"] = t, why
                eps.append(cur)
            if why != 5:
                new = _f31(pool, cp, cm)                                      # 4. start
            cur = None
            c1 = c2 = 0
            if new:
                cur = dict(key=new, side=new[0], kind=new[1], start=t, p_start=pool[new][1], why=None,
                           first=not eps)
        if cur:
            cur["P1"] = pool[cur["key"]][1]
            best = max(pool[k][3] for k in (cp, cm, cur["key"]) if k)
            bars[t] = (cur["side"], cur["P1"], pool[cur["key"]][3], best)
        else:
            bars[t] = None
    if cur:
        cur["end"] = len(o)
        eps.append(cur)
    return eps, bars


def score(eps, bars, d):
    o, n = d["ohlc"], len(d["ohlc"])
    H = d["hH"][W0]
    nb = sum(1 for t in range(W0, n) if d["engine"][t])
    closed = [e for e in eps if e["why"]]
    reached = sum(1 for e in closed if e["why"] == 2)
    exh = aband = 0
    for e in closed:
        s = e["start"]
        x = any(through(e["side"], e["p_start"], o[t][1], o[t][2]) for t in range(s + 1, min(s + H + 1, n)))
        exh += x
        aband += x and e["why"] != 2
    ping, hist = 0, collections.deque()
    for e in eps:
        s = e["start"]
        while hist and hist[0][0] < s - 10:
            hist.popleft()
        ping += any(k == e["key"] for _, k in hist)
        hist.append((s, e["key"]))
    pb, best, weak, short = [], [], [], []
    for t, v in bars.items():
        if v is None or t + H >= n:
            continue
        sd, P, ps, pmax = v
        pb.append(any(through(sd, P, o[u][1], o[u][2]) for u in range(t + 1, t + H + 1)))
        best.append(ps >= pmax - 1e-9)
        weak.append(pmax >= ps + 0.20 - 1e-12)
        short.append(max(0.0, pmax - ps))
    m = max(1, len(closed))
    return dict(chg100=100 * len(eps) / nb, reached=reached / m, exH=exh / m, abandoned=aband / m,
                ping=ping / max(1, len(eps)), perbar=S.mean(pb), best=S.mean(best), weak=S.mean(weak),
                short=S.mean(short), med_len=S.median([e["end"] - e["start"] for e in closed]),
                ends=collections.Counter(e["why"] for e in closed))


def zone_short(d):
    """Built rule: zone targets whose near edge was traded while shown (O1 hit) and which stayed shown with a cropped
    (moved) near edge, i.e. entered without counting as reached (the built class-9 / 'Reached' rule waits for Z3)."""
    o, n = d["ohlc"], len(d["ohlc"])
    tot = short = 0
    for e in baseline(d)[0]:
        if e["kind"] not in ZONES:
            continue
        tot += 1
        ks = sorted(e["P"])
        edge = e["P"][ks[0]]
        hit_edge = any(through(e["side"], edge, o[t][1], o[t][2]) for t in range(e["start"] + 1, min(e["end"] + 1, n)))
        short += hit_edge and len(set(e["P"].values())) > 1
    return tot, short


def write_csv(seeds, n, outdir):
    _, _, walk = _imports()
    os.makedirs(outdir, exist_ok=True)
    for s in seeds:
        c = nq_walk(walk, n, s)
        with open(os.path.join(outdir, f"synthetic_walk_5m_seed{s}.csv"), "w") as f:
            f.write("time,open,high,low,close,volume\n")
            for x in c:
                f.write(f"{x['openTime']},{x['open']},{x['high']},{x['low']},{x['close']},{x['volume']}\n")
    print("wrote", len(seeds), "CSV files to", outdir)


RULES_H60 = [
    ("P0 built: R-19 2-bar side hold + 2-bar within-side challenger (BALANCED)", None),
    ("nearest on every bar, no hold", Rule("nearest", kind="nearest")),
    ("ADOPTED (R-142 as revised), BALANCED: any rival +0.20 for N_CH = 2 bars, once-only flag",
     Rule("adopted", delta=0.20, n=2)),
    ("ADOPTED, FAST: any rival +0.20 for N_CH = 1 bar, once-only flag", Rule("fast", delta=0.20, n=1)),
    ("adopted without the once-only flag", Rule("noflag", delta=0.20, n=2, flag=False)),
    ("adopted with an H-bar expiry (not adopted)", Rule("exp", delta=0.20, n=2, expiry=True)),
    ("any rival +0.15 for 2 bars", Rule("d15", delta=0.15, n=2)),
    ("any rival +0.25 for 2 bars", Rule("d25", delta=0.25, n=2)),
    ("any rival +0.30 for 2 bars", Rule("d30", delta=0.30, n=2)),
    ("any rival +0.20 for 3 bars", Rule("n3", delta=0.20, n=3)),
    ("any rival +0.20 for 6 bars (first ruling's FAST)", Rule("n6", delta=0.20, n=6)),
    ("first ruling (rejected): any rival +0.20 for ceil(H/5) = 12 bars, once-only flag", Rule("r142f", delta=0.20)),
    ("first ruling as written (no flag)", Rule("r142", delta=0.20, flag=False)),
    ("first ruling with an H-bar expiry, no flag", Rule("r142e", delta=0.20, flag=False, expiry=True)),
    ("hysteresis: +0.20 for 12 bars, reset only below +0.10, flag", Rule("hy", kind="hyst", delta=0.20, n=12)),
    ("two-tier: +0.10 for 12 bars or +0.25 for 2 bars, flag",
     Rule("t1", kind="tier", delta=0.10, n=12, delta2=0.25, n2=2)),
]


def summarize(lab, rows):
    agg = {k: S.mean(r[k] for r in rows) for k in rows[0] if k != "ends"}
    sd = {k: (S.stdev(r[k] for r in rows) if len(rows) > 1 else 0.0) for k in ("chg100", "perbar")}
    ends = collections.Counter()
    for r in rows:
        ends.update(r["ends"])
    tot = sum(ends.values())
    endtxt = ", ".join(f"{WHY[k]} {v / tot:.3f}" for k, v in sorted(ends.items()))
    return (f"- {lab}: changes/100 engine bars {agg['chg100']:.1f} (sd {sd['chg100']:.1f}); per-bar reach within H "
            f"{agg['perbar']:.3f} (sd {sd['perbar']:.3f}); weak {agg['weak']:.3f}; best {agg['best']:.3f}; mean "
            f"shortfall {agg['short']:.3f}; reached while shown {agg['reached']:.3f}; reached within H from start "
            f"{agg['exH']:.3f}; abandoned {agg['abandoned']:.3f}; ping-pong {agg['ping']:.3f}; median length "
            f"{agg['med_len']:.1f} bars | ends: {endtxt}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1,2,3,4")
    ap.add_argument("--hseeds", default="1,2", help="seeds of the H = 20 and H = 120 report rows")
    ap.add_argument("--bars", type=int, default=12000)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--cache", default=None)
    ap.add_argument("--write-csv", default=None)
    a = ap.parse_args()
    seeds = [int(s) for s in a.seeds.split(",")]
    hseeds = [int(s) for s in a.hseeds.split(",")] if a.hseeds else []
    if a.write_csv:
        write_csv(seeds, a.bars, a.write_csv)
        return
    jobs = [(s, a.bars, "auto", a.cache) for s in seeds]
    jobs += [(s, a.bars, hz, a.cache) for hz in ("20", "120") for s in hseeds]
    with Pool(a.jobs) as p:
        allruns = p.map(run_seed, jobs)
    runs = [d for d in allruns if d["hz"] == "auto"]
    print(f"SYNTHETIC zero-drift 5m walks on the 0.25 tick, seeds {seeds}, {a.bars} bars each, NQ preset, H = "
          f"{sorted(set(runs[0]['hH'][W0:]))}, replay from bar {W0}, the engine's own T, keys, d and pPrior. "
          f"No market data read.")
    for lab, rule in RULES_H60:
        rows = []
        for d in runs:
            eps, bars = baseline(d) if rule is None else replay(d, rule)
            rows.append(score(eps, bars, d))
        print(summarize(lab, rows))
    c9 = [sum(1 for t in range(W0, len(d['ohlc'])) if d['class9'][t]) / len(baseline(d)[0]) for d in runs]
    print(f"- P0 built, class 9 'DOL target reached' events per shown target (zone = midpoint rule, X-ALERT holds "
          f"included as not fired): {S.mean(c9):.3f}")
    zt = [zone_short(d) for d in runs]
    print(f"- P0 built, zone targets whose near edge was traded while shown and which stayed shown with a cropped "
          f"(moved) near edge: {sum(s for _, s in zt)} of {sum(t for t, _ in zt)} zone targets "
          f"({sum(s for _, s in zt) / max(1, sum(t for t, _ in zt)):.3f})")
    for hz in ("20", "120"):
        hr = [d for d in allruns if d["hz"] == hz]
        if not hr:
            continue
        H = hr[0]["hH"][W0]
        print(f"H = {H} (Trading style Custom), seeds {hseeds}, report only:")
        for lab, rule in [("P0 built", None), ("nearest on every bar", Rule("nearest", kind="nearest")),
                          ("ADOPTED, BALANCED: +0.20 for 2 bars, flag", Rule("adopted", delta=0.20, n=2)),
                          ("ADOPTED, FAST: +0.20 for 1 bar, flag", Rule("fast", delta=0.20, n=1)),
                          (f"first ruling (rejected): +0.20 for ceil(H/5) = {math.ceil(H / 5)} bars, flag",
                           Rule("r142f", delta=0.20))]:
            rows = []
            for d in hr:
                eps, bars = baseline(d) if rule is None else replay(d, rule)
                rows.append(score(eps, bars, d))
            print(summarize(lab, rows))


if __name__ == "__main__":
    main()
