"""ARCH §20.2 R-142…R-149 (2026-12-18): evidence for the shown-DOL hold rule, on SYNTHETIC data only.

Data rule (apex/APEX_TESTS/phase6/DATA_TOUCH.md; VALIDATION_PLAN §2.2): no D1-D10 market window is read. Every series
is a generated zero-drift random walk (the generator of apex/APEX_TESTS/phase6/ref/tests/test_r67_export.py `walk`,
5-minute bars, symbol preset NQ, Day Trading, Horizon Auto = 60). Zero drift is the honest null for reach geometry
(E1: no direction model beats it), so these numbers compare selection rules; they are not market statistics.

What it does:
1. Runs SUT-R (apex/APEX_TESTS/phase6/ref, the independent Python implementation of ARCH, never the .pine) on each
   walk and keeps the engine's shown target (R-106 item 5 / R-19, BALANCED) and its per-bar near sets (R-67 export:
   src, kind, state, price of every live candidate with d <= 6.6).
2. Scores the built rule (P0) and replays alternative hold rules on the same near sets and OHLC.
3. Prints, per rule: target changes per 100 engine bars, the share of shown targets reached while shown (strict
   one-tick trade-through of the near price as of the previous engine bar: O1's rule, points and zones alike), the
   share abandoned although price traded through them within H bars of their start, the ping-pong share (a target
   shown again within 10 bars of an earlier showing), median episode length, and how episodes ended.

Replay limitation: the replay identifies a target by (side, src, kind, price), with zones allowed to crop outward by
< 0.5 ATR. An outward merge moves a point level's price, which the replay counts as "dead" (the engine tracks the object
id and would keep it). Replayed rules are therefore slightly pessimistic.

Usage (APEX venv, stdlib unittest style, no pytest):
  $PY -I r142_dol_hold_sim.py [--seeds 1,2,3,4] [--bars 12000] [--jobs 4] [--write-csv DIR]
--write-csv writes the walks as run_pinets.mjs CSVs (time in epoch ms) for the BUILD_PLAN S17 acceptance runs.
"""
import argparse
import collections
import math
import os
import statistics as S
import sys
from multiprocessing import Pool

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "APEX_TESTS",
                                    "phase6", "ref"))
M5 = 300_000
H = 60
W0 = 600                       # replay start: after SUT-R warm-up (bar 513) and the Draw Score ring
ZONES = {2, 3, 4, 5}           # KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN (sutr_types LIFE_ZONE_KINDS)
LIVE = {4, 5, 6, 11}


def _imports():
    sys.path[:0] = [REF, os.path.join(REF, "tests")]
    import sutr_engine as E  # noqa: E402
    from test_r67_export import walk  # noqa: E402
    return E, walk


def Phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def p0(d, h=H):
    """ARCH §8.2 NONE cell, the same monotone order as the RESEARCH cell (both decrease in d on [0.25, 6])."""
    d = min(max(d, 0.25), 6.0)
    return 2 * Phi(-d / (0.625 * math.sqrt(h)))


def through(side, p, hi, lo):
    return hi > p if side == 1 else lo < p


def run_seed(args):
    seed, n = args
    E, walk = _imports()
    c = walk(n, tf_ms=M5, seed=seed)
    out = E.run(c, {"symbol": "NQ", "tf": "5"}, True)
    r = out["records"]
    keep = ("engine", "atr14", "hH", "dolSide", "dolPx", "dolKey0", "tgtKindUp", "tgtKindDn", "r67NearUp", "r67NearDn",
            "class9")
    d = {k: r[k] for k in keep}
    d["ohlc"] = [(x["open"], x["high"], x["low"], x["close"]) for x in c]
    d["seed"] = seed
    return d


def baseline(d):
    o = d["ohlc"]
    eps, cur = [], None
    for t in range(W0, len(o)):
        if not d["engine"][t]:
            continue
        sd, px = d["dolSide"][t], d["dolPx"][t]
        key = (sd, d["dolKey0"][t]) if sd != 0 and px == px else None
        if cur and key == cur["key"]:
            cur["P"][t] = px
            continue
        if cur:
            cur["end"] = t
            eps.append(cur)
        cur = None
        if key:
            kind = int(d["tgtKindUp" if sd == 1 else "tgtKindDn"][t])
            cur = dict(key=key, side=sd, start=t, P={t: px}, p_start=px, kind=kind, why=None)
    if cur:
        cur["end"] = len(o)
        eps.append(cur)
    return eps


def near(d, t):
    c, a, res = d["ohlc"][t][3], d["atr14"][t], []
    for sd, k in ((1, "r67NearUp"), (-1, "r67NearDn")):
        for src, kind, st, p in (d[k][t] or ()):
            if st in LIVE:
                res.append((sd, src, kind, p, abs(p - c) / a))
    return res


def best(cands, sd):
    el = [x for x in cands if x[0] == sd and 0.25 <= x[4] <= 6.0]
    return min(el, key=lambda x: (x[4], x[3])) if el else None


def find(cands, tgt, a):
    sd, src, kind, p = tgt[:4]
    for x in cands:
        if x[0] == sd and x[1] == src and x[2] == kind:
            if x[3] == p:
                return x
            if kind in ZONES and 0 < (x[3] - p) * sd < 0.5 * a:
                return x
    return None


def hold(d, margin, n_hold, any_rival=True, expiry=True, flip_nearest=False):
    """The R-142 hold, replayed. margin <= 0 with n_hold 1 and flip_nearest=True is 'nearest every bar'."""
    o = d["ohlc"]
    eps, cur, ch, chk, ends = [], None, 0, None, collections.Counter()
    for t in range(W0, len(o)):
        if not d["engine"][t]:
            continue
        a, hi, lo = d["atr14"][t], o[t][1], o[t][2]
        cands = near(d, t)
        why = None
        if cur:
            sd = cur["side"]
            if through(sd, cur["Pl"], hi, lo):
                why = "reached"
            if not why:
                x = find(cands, cur["tgt"], a)
                if x is None:
                    why = "removed"
                elif x[4] > 6.6:
                    why = "band"
                else:
                    cur["tgt"], cur["Pl"] = x, x[3]
                    cur["P"][t] = x[3]
            if not why and expiry and t - cur["start"] >= H:
                why = "expired"
            if not why:
                pc = p0(cur["tgt"][4])
                rv = [r for r in (best(cands, 1), best(cands, -1))
                      if r and not (r[0] == sd and r[1:4] == cur["tgt"][1:4])]
                r = max(rv, key=lambda r: p0(r[4]), default=None)
                lead = r is not None and (p0(r[4]) > pc + 1e-6 if flip_nearest else p0(r[4]) >= pc + margin)
                if lead:
                    ch = ch + 1 if (any_rival or chk == r[:3]) else 1
                    chk = r[:3]
                    if ch >= n_hold:
                        why = "replaced"
                else:
                    ch, chk = 0, None
        if why or cur is None:
            if cur:
                cur["end"], cur["why"] = t, why
                eps.append(cur)
                ends[why] += 1
            cur, ch, chk = None, 0, None
            bu, bd = best(cands, 1), best(cands, -1)
            pick = bu if bu and (not bd or bu[4] < bd[4]) else bd if bd and (not bu or bd[4] < bu[4]) else None
            if pick:
                cur = dict(side=pick[0], tgt=pick, Pl=pick[3], start=t, key=pick[:4], P={t: pick[3]},
                           p_start=pick[3], kind=pick[2], why=None)
    if cur:
        cur["end"] = len(o)
        eps.append(cur)
    return eps, ends


def score(eps, d):
    o, n = d["ohlc"], len(d["ohlc"])
    nb = sum(1 for t in range(W0, n) if d["engine"][t])
    reached = ex_h = aband = ping = zone_short = zones = 0
    hist = collections.deque()
    dur = []
    for e in eps:
        sd, s, end = e["side"], e["start"], e["end"]
        lastp, hit, entered = e["P"][s], False, False
        for t in range(s + 1, min(end + 1, n)):
            if through(sd, lastp, o[t][1], o[t][2]):
                hit = True
                break
            lastp = e["P"].get(t, lastp)
        exh = any(through(sd, e["p_start"], o[t][1], o[t][2]) for t in range(s + 1, min(s + H + 1, n)))
        reached += hit
        ex_h += exh
        aband += (exh and not hit)
        dur.append(end - s)
        if e["kind"] in ZONES:
            zones += 1
        while hist and hist[0][0] < s - 10:
            hist.popleft()
        ping += any(k == e["key"] for _, k in hist)
        hist.append((s, e["key"]))
    m = max(1, len(eps))
    return dict(chg100=100 * len(eps) / nb, reached=reached / m, exH=ex_h / m, abandoned=aband / m,
                ping=ping / m, med_len=S.median(dur) if dur else 0, zone_share=zones / m)


def zone_short(d):
    """Built rule: zone targets whose near edge was traded while shown (O1 hit) but whose midpoint (Z3, the built
    class-9 / 'Reached' rule) was never reached while shown."""
    o, n = d["ohlc"], len(d["ohlc"])
    tot = short = 0
    for e in baseline(d):
        if e["kind"] not in ZONES:
            continue
        tot += 1
        sd = e["side"]
        ks = sorted(e["P"])
        edge = e["P"][ks[0]]
        # the far boundary is not exported: a zone whose near edge was traded while shown and that stayed shown
        # with a moved (cropped) near edge was entered without counting as reached
        hit_edge = any(through(sd, edge, o[t][1], o[t][2]) for t in range(e["start"] + 1, min(e["end"] + 1, n)))
        moved = len(set(e["P"].values())) > 1
        short += hit_edge and moved
    return tot, short


def write_csv(seeds, n, outdir):
    _, walk = _imports()
    os.makedirs(outdir, exist_ok=True)
    for s in seeds:
        c = walk(n, tf_ms=M5, seed=s)
        with open(os.path.join(outdir, f"synthetic_walk_5m_seed{s}.csv"), "w") as f:
            f.write("time,open,high,low,close,volume\n")
            for x in c:
                f.write(f"{x['openTime']},{x['open']},{x['high']},{x['low']},{x['close']},{x['volume']}\n")
    print("wrote", len(seeds), "CSV files to", outdir)


RULES = [
    ("P0 built: R-19 2-bar side hold + 2-bar within-side challenger (BALANCED)", None),
    ("nearest on every bar, no hold", dict(margin=0, n_hold=1, flip_nearest=True, expiry=False)),
    ("margin 0.10, 2 bars, no expiry", dict(margin=0.10, n_hold=2, expiry=False)),
    ("hold: any rival +0.20 for 6 bars (FAST, ceil(H/10))", dict(margin=0.20, n_hold=6)),
    ("hold: any rival +0.15 for 12 bars", dict(margin=0.15, n_hold=12)),
    ("hold: any rival +0.20 for 12 bars (ADOPTED, BALANCED, ceil(H/5))", dict(margin=0.20, n_hold=12)),
    ("hold: any rival +0.30 for 12 bars", dict(margin=0.30, n_hold=12)),
    ("hold: any rival +0.20 for 20 bars", dict(margin=0.20, n_hold=20)),
    ("hold: same rival key +0.20 for 12 bars", dict(margin=0.20, n_hold=12, any_rival=False)),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1,2,3,4")
    ap.add_argument("--bars", type=int, default=12000)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--write-csv", default=None)
    a = ap.parse_args()
    seeds = [int(s) for s in a.seeds.split(",")]
    if a.write_csv:
        write_csv(seeds, a.bars, a.write_csv)
        return
    with Pool(a.jobs) as p:
        runs = p.map(run_seed, [(s, a.bars) for s in seeds])
    print(f"SYNTHETIC zero-drift 5m walks, seeds {seeds}, {a.bars} bars each, NQ preset, H = "
          f"{sorted(set(runs[0]['hH'][W0:]))}, replay from bar {W0}. No market data read.")
    for lab, kw in RULES:
        rows, ends = [], collections.Counter()
        for d in runs:
            if kw is None:
                eps = baseline(d)
            else:
                eps, e = hold(d, **kw)
                ends.update(e)
            rows.append(score(eps, d))
        agg = {k: S.mean(r[k] for r in rows) for k in rows[0]}
        tot = sum(ends.values())
        endtxt = (" | ends: " + ", ".join(f"{k} {v / tot:.3f}" for k, v in sorted(ends.items()))) if tot else ""
        print(f"- {lab}: changes/100 engine bars {agg['chg100']:.1f}; reached while shown {agg['reached']:.3f}; "
              f"reached within H from start {agg['exH']:.3f}; abandoned but reached within H {agg['abandoned']:.3f}; "
              f"ping-pong {agg['ping']:.3f}; median length {agg['med_len']:.1f} bars; zone share "
              f"{agg['zone_share']:.3f}{endtxt}")
    c9 = [sum(1 for t in range(W0, len(d['ohlc'])) if d['class9'][t]) / len(baseline(d)) for d in runs]
    print(f"- P0 built, class 9 'DOL target reached' events per shown target (zone = midpoint rule, X-ALERT holds "
          f"included as not fired): {S.mean(c9):.3f}")
    zt = [zone_short(d) for d in runs]
    print(f"- P0 built, zone targets whose near edge was traded while shown and which stayed shown with a cropped "
          f"(moved) near edge: {sum(s for _, s in zt)} of {sum(t for t, _ in zt)} zone targets "
          f"({sum(s for _, s in zt) / max(1, sum(t for t, _ in zt)):.3f})")


if __name__ == "__main__":
    main()
