"""A small synthetic DOL world for the check_apex.py tests: a random walk, point levels and zones, the per-side target
with F-30b's challenger, the shown target of R-142 / R-144 and the alert classes under DEV-58's scope rules, written out
under the titles of the S20 T5 probe, the S17 hold probe and the S16 alert probe. The hold and the scope rules are
written here from ARCH §20.2 R-142 / R-144 / R-147 and VALIDATION_PLAN DEV-58 / DEV-73; only pPrior and atr100 are
shared with the tools (dol_hold_eval.prior, check_apex.atr100_of). The texts are typed out here, not read from ARCH.

`plant` names one defect (PLANTS) to build into the world. Everything is generated; no market data."""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import check_apex as ca  # noqa: E402

TICK, HOUR, T0 = 0.25, 3600000, 1704157200000
E0 = 100                       # first engine bar: atr100 exists from bar 99
PLANTS = {
    "n_hold_plus_1": "a replacement waits one bar longer than N_hold",
    "n_hold_minus_1": "a replacement comes one bar early",
    "delta_015": "the rival needs a lead of 0.15 only",
    "count_reset_on_new_rival": "hCh restarts when the rival's identity changes",
    "zone_at_midpoint": "a zone counts as reached at its midpoint",
    "equality_hit": "a touch at the level counts as reached",
    "no_dolhit": "a reached zone may start a hold or be a rival again",
    "band_6": "the hold ends beyond 6.0 ATR instead of 6.6",
    "start_not_nearest": "a new hold with equal priors takes the farther target",
    "time_exit": "the hold expires after 20 bars",
    "reads_trend": "a target against a 10-bar trend is dropped",
    "why_missing": "a change leaves dolWhy as it was",
    "class9_at_zone_midpoint": "class 9 waits for the zone's midpoint",
    "class9_twice": "class 9 fires again on the next trade-through of the same zone",
    "class9_next_bar": "class 9 is sent one engine bar late",
}


class Obj:
    def __init__(self, uid, side, kind, tk, form_t, half):
        self.uid, self.side, self.kind, self.tk, self.form_t, self.half = uid, side, kind, tk, form_t, half
        self.px, self.mid, self.hit, self.live = tk * TICK, (tk + side * half) * TICK, False, True

    @property
    def zone(self):
        return self.kind in (2, 3, 4, 5)

    @property
    def hid(self):
        return (self.tk * 16 + self.kind) * 40000000 + self.form_t // 60000


NAMES = {0: "PDH", 1: "PDL", 2: "BULL FVG", 3: "BEAR FVG"}


def world(n=420, seed=7, n_hold=2, plant=None, objs=None, path=None, skip=(), slope=0.0, class8_on=True, levels=True):
    """The run as {plots: {title: series}, alerts, candles, times, draw, dumps, ds}. objs: [(born bar, side, kind, tick,
    half)] and path: [(open, high, low, close)] in ticks replace the random ones. skip: bars the engine skips."""
    rnd = random.Random(seed)
    dhe = ca.hold_eval()
    # candles in ticks
    if path is None:
        path, c = [], 80000
        for _ in range(n):
            o = c
            c = o + int(round(rnd.gauss(slope, 9)))
            path.append((o, max(o, c) + rnd.randint(1, 7), min(o, c) - rnd.randint(1, 7), c))
    n = len(path)
    candles = [dict(zip(("open", "high", "low", "close"), (x * TICK for x in p)), volume=100.0) for p in path]
    atr = [4.0 + 0.3 * math.sin(i / 17.0) for i in range(n)]           # price units: 16 ticks
    a100 = ca.atr100_of(candles)
    birth = {}
    if objs is None and levels:
        objs = []
        for i in range(n):
            if i % 9 == 0 or (i % 4 == 0 and i > E0):
                side = 1 if rnd.random() < 0.5 else -1
                edge = max(path[i][1], path[i][3]) if side == 1 else min(path[i][2], path[i][3])
                objs.append((i, side, rnd.choice((0, 0, 1, 2, 3)), edge + side * rnd.randint(4, 85), rnd.randint(6, 20)))
    for k, (b, side, kind, tk, half) in enumerate(objs or []):
        birth.setdefault(b, []).append(Obj(k, side, kind, tk, T0 + HOUR * b, half))
    titles = [t for t in ca.T_NEED] + [t for t in ca.H_NEED] + list(dhe.H_TITLES)
    titles += ["Reach ▲ H [K4·L4, na until calibrated]", "Reach ▼ H [K4·L4, na until calibrated]", "t5 m20 st", "t5 T price"]
    P = {t: [None] * n for t in dict.fromkeys(titles)}
    P["t5 m20 st"] = [0] * n

    def put(t, i, v):
        P.setdefault(t, [None] * n)[i] = v

    pool, T, chal = [], {1: None, -1: None}, {1: (None, 0), -1: (None, 0)}
    cur, hch, why, start, p1, chg = None, 0, 0, None, None, None
    fired = {c: [] for c in range(8, 16)}
    seen9, ann, late9 = set(), None, False
    zone9 = {}                                      # (side, uid) of a shown target -> is it a zone (R-153)
    last_e, neng = None, 0
    alerts, dumps, ds_ser = [], {}, [None] * n
    shown_log = []
    dqcode = 64
    for i in range(n):
        o, h, l, c = path[i]
        put("t5 engine", i, 0)
        put("h engine", i, 0)
        put("s16 engine", i, 0)
        for t in ("s16 alMask", "s16 alHeld"):
            put(t, i, 0)
        engine = i >= E0 and i not in skip
        if not engine:
            for ob in birth.get(i, []):
                birth.setdefault(i + 1, []).append(ob)
            if i >= E0 or i < E0:
                continue
        neng += 1
        w = range(last_e + 1 if last_e is not None else i, i + 1)
        hw, lw = max(path[x][1] for x in w), min(path[x][2] for x in w)
        # E3 · R-144
        rch = False
        if cur is not None:
            lvl = cur.mid if plant == "zone_at_midpoint" and cur.zone else p1
            q = hw * TICK if cur.side == 1 else lw * TICK
            rch = cur.side * (q - lvl) > 0 or (plant == "equality_hit" and q == lvl)
        raw9 = rch
        if plant == "class9_at_zone_midpoint" and cur is not None and cur.zone:
            raw9 = cur.side * ((hw * TICK if cur.side == 1 else lw * TICK) - cur.mid) > 0
        # M06: a point level dies at its trade-through; a zone is cropped, and dies at its midpoint
        for ob in pool:
            q = hw * TICK if ob.side == 1 else lw * TICK
            if ob.side * (q - ob.px) > 0:
                if not ob.zone or ob.side * (q - ob.mid) >= 0:
                    ob.live = False
                else:
                    ob.px = q
        pool += birth.get(i, [])
        close, A = c * TICK, atr[i]
        lvr = math.log(A / a100[i])
        for ob in pool:
            ob.d = abs(ob.px - close) / A
            wrong = ob.side * (ob.px - close) < 0
            if wrong:
                ob.live = False
            ob.p = dhe.prior(ob.d, dhe.CELL_NONE, lvr, 20)
        prev = cur
        prev_t = dict(T)
        # E10 per side
        why_s, el, C = {}, {}, {}
        for sd in (1, -1):
            el[sd] = sorted((x for x in pool if x.live and x.side == sd and 0.25 <= x.d <= 6.0), key=lambda x: (-x.p, x.d, x.kind, x.tk, x.form_t))
            C[sd] = c0 = el[sd][0] if el[sd] else None
            inc, w_ = T[sd], 0
            if inc is not None and inc.live and inc.d <= 6.6:
                if c0 is not None and c0 is not inc and c0.p > inc.p + 1e-6:
                    k, m = chal[sd]
                    m = m + 1 if k is c0 else 1
                    chal[sd] = (c0, m)
                    if m >= (2 if n_hold == math.inf else n_hold):      # N_CH; LOCK (n_hold inf) keeps 2 (R-169)
                        T[sd], w_, chal[sd] = c0, 6, (None, 0)
                else:
                    chal[sd] = (None, 0)
            else:
                T[sd], chal[sd] = c0, (None, 0)
                w_ = (1 if inc is None else 2 if not inc.live else 5) if c0 is not None or inc is not None else 0
            why_s[sd] = w_
        # R-142
        hw_ = 0
        if cur is not None and rch:
            cur.hit, hw_ = plant != "no_dolhit", 2
        elif cur is not None:
            far = 6.0 if plant == "band_6" else 6.6
            hw_ = 3 if not cur.live else 4 if cur.d > far else 0
            if plant == "time_exit" and not hw_ and i - start >= 20:
                hw_ = 3
            if plant == "reads_trend" and not hw_ and cur.side * (path[i][3] - path[i - 10][3]) < -30:
                hw_ = 3
        cand = {sd: None if T[sd] is None else T[sd] if not T[sd].hit else next((x for x in el[sd] if not x.hit), None)
                for sd in (1, -1)}
        now, rv = (None if hw_ else cur), None
        if now is not None:
            others = [x for x in (cand[1], cand[-1]) if x is not None and x is not now]
            rv = min(others, key=lambda x: (-x.p, x.d, -x.side)) if others else None
            need = 0.15 if plant == "delta_015" else 0.20
            lead = rv is not None and rv.p >= now.p + need - 1e-10
            if plant == "count_reset_on_new_rival" and lead and rv is not world.last_rv:
                hch = 0
            hch = hch + 1 if lead else 0
            world.last_rv = rv
            nh = n_hold + (plant == "n_hold_plus_1") - (plant == "n_hold_minus_1")
            if hch >= nh:
                hw_, now = 5, rv
        if now is None:
            a, b = cand[1], cand[-1]
            if a is None or b is None:
                now = a or b
            elif abs(a.p - b.p) > 1e-6:
                now = a if a.p > b.p else b
            else:
                now = (a if a.d <= b.d else b) if plant != "start_not_nearest" else (b if a.d <= b.d else a)
            hw_ = hw_ or (1 if now is not None else 0)
        if now is not prev:
            hch = 0
            if plant != "why_missing" or hw_ != 5:
                why = hw_
            start = i if now is not None else None
            chg = (neng, prev, hw_)
        cur = now
        side = cur.side if cur else 0
        # export · S20 titles
        for t, v in (("t5 engine", 1), ("t5 czSide", side), ("t5 hCh", hch), ("t5 dolWhy", why), ("t5 dolP1", cur.px if cur else None),
                     ("t5 hStartB", start), ("t5 rivSide", rv.side if rv else 0), ("t5 rivP", rv.p if rv else None),
                     ("t5 m20 H", 20), ("t5 atr14", A), ("t5 mintick", TICK),
                     ("t5 flags", 1 + (0 if not (T[1] and T[-1]) or abs(T[1].p - T[-1].p) <= 1e-6 else 1 if T[1].p > T[-1].p else -1)),
                     ("t5 dqCode", dqcode), ("t5 whyUp", why_s[1]), ("t5 whyDn", why_s[-1])):
            put(t, i, v)

        def tgt(t5, hp, x, price_title=None, short=None):
            if x is None:
                return
            put(f"t5 {t5} hid", i, x.hid)
            for f, v in (("keyTk", x.tk), ("kind", x.kind), ("formT", x.form_t)):
                put(f"t5 {t5} {f}", i, v)
                put(f"h {hp} {f}", i, v)
            put(f"h {hp} dAtr", i, x.d)
            put(f"h {hp} pPrior", i, x.p)
            put(f"t5 {t5} dAtr", i, x.d)
            put(f"t5 {t5} pPrior", i, x.p)
            put(f"t5 {t5} price", i, x.px)
        for nm, x in (("T", cur), ("Tu", T[1]), ("Td", T[-1]), ("cP", cand[1]), ("cM", cand[-1]), ("Cu", C[1]), ("Cd", C[-1])):
            tgt(nm, nm, x)
        if rv is not None:
            for f, v in (("keyTk", rv.tk), ("kind", rv.kind), ("formT", rv.form_t)):
                put("t5 riv " + f, i, v)
                put("h riv " + f, i, v)
        if prev is not None:
            put("t5 Pv hid", i, prev.hid)
            put("t5 Pv dAtr", i, prev.d if prev.live else None)
            put("t5 Pv pPrior", i, prev.p if prev.live else None)
            put("h Pv dAtr", i, prev.d if prev.live else None)
        put("h Pv live", i, int(prev is not None and prev.live))
        for sd, S, u in ((1, "U", "Up"), (-1, "D", "Dn")):
            t = T[sd]
            for f, v in (("p", t.p if t else None), ("d", t.d if t else None)):
                put(f"t5 {f}{u}", i, v)
            put(f"t5 kT{u}", i, t.hid if t else None)
            put(f"t5 kC{u}", i, C[sd].hid if C[sd] else None)
            put(f"t5 pC{u}", i, C[sd].p if C[sd] else None)
            near = [x for x in pool if x.live and x.side == sd and x.d <= 6.6]
            put("t5 ns" + u, i, len(near))
            for k, x in enumerate(near[:32]):
                put(f"t5 nk{S}{k}", i, x.hid)
                put(f"t5 nq{S}{k}", i, ((5 * 16 + x.kind) * 64 + 4) * 10 ** 9 + int(round(x.px / TICK)))
            bynear = sorted(el[sd], key=lambda x: x.d)
            put("h n" + S, i, len(el[sd]))
            for k, x in enumerate(bynear[:10]):
                for f, v in (("keyTk", x.tk), ("kind", x.kind), ("formT", x.form_t), ("dAtr", x.d)):
                    put(f"h s{S}{k} {f}", i, v)
            arrow, tag = ("▲", "up") if sd == 1 else ("▼", "dn")
            put(f"Target {arrow} price [L1]", i, t.px if t else None)
            put(f"Dist {arrow} ATR [L2]", i, t.d if t else None)
            put(f"Draw Score {arrow} [K2·L4]", i, round(100 * t.p) if t else None)
        put("DOL side −1/0/+1 [K2·L4]", i, side)
        put("t dsDol", i, round(100 * cur.p) if cur else None)
        ds_ser[i] = P["t dsDol"][i]
        for t, v in (("h engine", 1), ("h bix", i), ("h nEng", neng), ("h high", h * TICK), ("h low", l * TICK), ("h mintick", TICK),
                     ("h side", side), ("h dolP1", cur.px if cur else None), ("h hCh", hch), ("h dolWhy", why), ("h hStartB", start),
                     ("h riv side", rv.side if rv else 0), ("h riv pPrior", rv.p if rv else None), ("h cell", dhe.CELL_NONE),
                     ("h lvr", lvr), ("h H", 20), ("h c9raw", int(rch))):
            put(t, i, v)
        if rch:
            for f, v in (("keyTk", prev.tk), ("kind", prev.kind), ("formT", prev.form_t)):
                put("h hit " + f, i, v)
        p1 = cur.px if cur else None
        # E16 · DEV-58: at most 3 of 5 engine bars per class, the same key not twice within 10
        msk = held = 0

        def scope(cl, key):
            r2 = sum(1 for k, _ in fired[cl] if neng - 4 <= k < neng) >= 3
            r1 = any(q == key and neng - k <= 10 for k, q in fired[cl])
            return not r1 and not r2
        lines = []
        k9 = (prev.side, prev.uid) if prev is not None else None
        if prev is not None:
            zone9[k9] = prev.zone
        fire9 = raw9 and k9 is not None and (k9 not in seen9 or plant == "class9_twice")
        if plant == "class9_twice" and not fire9:           # a reached zone traded through again
            z = next((x for x in pool if x.zone and x.live and (x.side, x.uid) in seen9
                      and x.px == (hw if x.side == 1 else lw) * TICK), None)
            if z is not None:
                fire9, k9 = True, (z.side, z.uid)
        if plant == "class9_next_bar":
            fire9, late9 = late9, fire9
        if fire9:
            seen9.add(k9)
            if scope(9, (k9, neng)):
                fired[9].append((neng, (k9, neng)))
                msk |= 2
                lines.append(f"APEX DOL {'▲' if k9[0] == 1 else '▼'} target reached · NQ1! 1h · "
                             f"{'zone entered' if zone9[k9] else 'traded through'} [L3] · not a trade signal")
            else:
                held |= 2
        kc = (cur.side, cur.uid) if cur is not None else None
        if kc is None:
            ann = None
        elif kc != ann:
            if scope(8, kc):
                fired[8].append((neng, kc))
                ann, msk = kc, msk | 1
                for f, v in (("side", cur.side), ("kind", cur.kind), ("keyTk", cur.tk), ("formT", cur.form_t)):
                    put("s16 ann8 " + f, i, v)
                if class8_on:
                    lines.append(f"APEX DOL {'▲' if side == 1 else '▼'} new target · NQ1! 1h · not a trade signal")
            else:
                held |= 1
        for sd, u in ((1, "up"), (-1, "dn")):
            put("s16 selTo " + u, i, 0)
            put("s16 selRanked " + u, i, 0)
            put("s16 ifvg " + u, i, 0)
        # classes 10-12 and 15: events of generated objects, some with a repeated key
        for cl, dest in ((10, 8), (11, 9), (12, 10), (15, None)):
            x = (i * 7 + cl * 13) % 23
            if x > (9 if i % 60 < 12 else 3):
                continue
            u, key = ("up", "dn")[x % 2], (0, 80000 + 4 * (i // 6), T0 + HOUR * (i // 6))
            if dest is None:
                put("s16 ifvg " + u, i, 1)
                put("s16 ifvgFt " + u, i, key[2])
                k = (u, key[2])
            else:
                if P["s16 selTo " + u][i]:
                    continue
                put("s16 selTo " + u, i, dest)
                put("s16 selRanked " + u, i, 1)
                for f, v in (("Kind", key[0]), ("Tk", key[1]), ("Ft", key[2])):
                    put(f"s16 sel{f} {u}", i, v)
                k = (u,) + key
            if scope(cl, k):
                fired[cl].append((neng, k))
                msk |= 1 << (cl - 8)
            else:
                held |= 1 << (cl - 8)
        if neng == 1:                # the events subsystem is DEGRADED from the first engine bar on: class 14 once
            msk |= 1 << 6
        put("s16 engine", i, 1)
        put("s16 dqCode", i, dqcode)
        put("s16 alMask", i, msk)
        put("s16 alHeld", i, held)
        suffix = " · ◐ event risk unknown [L1]"
        for cl in range(8, 16):
            if msk >> (cl - 8) & 1:
                alerts.append({"type": "alertcondition", "title": COND[cl][0], "message": COND[cl][1], "bar": i})
        if lines:
            alerts.append({"type": "alert", "bar": i, "message": "\n".join(x + suffix for x in lines)})
        out = outcome(chg, neng)
        dumps[i] = text(cur, ds_ser[i], out)
        shown_log.append((i, cur, prev, why))
        last_e = i
    e = shown_log[-1]
    draw = drawing(e[1], ds_ser[e[0]], outcome(chg, neng), e[0] - (start or e[0]), n_hold)
    return {"n": n, "plots": P, "alerts": alerts, "candles": candles, "times": [T0 + HOUR * i for i in range(n)],
            "draw": draw, "dumps": dumps, "log": shown_log}


world.last_rv = None
COND = {
    8: ("APEX DOL new target", 'APEX DOL new target · {{ticker}} {{interval}} · side {{plot("DOL side −1/0/+1 [K2·L4]")}} (1 above, -1 below) · price {{plot("DOL price [L1]")}} [L1] · not a trade signal'),
    9: ("APEX DOL target reached", "APEX DOL target reached · {{ticker}} {{interval}} · the target shown on the previous bar was traded through (a zone: entered) by one tick [L3] · not a trade signal"),
    10: ("APEX liquidity sweep", "APEX liquidity sweep · {{ticker}} {{interval}} · a nearby level was traded through and the bar closed back [L3] · not a trade signal"),
    11: ("APEX reclaim", "APEX reclaim · {{ticker}} {{interval}} · price closed back across a level it had closed beyond [L3] · not a trade signal"),
    12: ("APEX accepted beyond", "APEX accepted beyond · {{ticker}} {{interval}} · 3 closes beyond a level [L3] · not a trade signal"),
    13: ("APEX tier-A event ahead", "APEX tier-A event ahead · {{ticker}} {{interval}} · a tier-A event from your list is due soon [L1] · not a trade signal"),
    14: ("APEX data quality warning", "APEX data quality warning · {{ticker}} {{interval}} · a data source became unavailable [L1] · not a trade signal"),
    15: ("APEX new iFVG", "APEX new iFVG · {{ticker}} {{interval}} · a gap was closed through and flipped [L3] · not a trade signal"),
}


def outcome(chg, neng):
    if chg is None or chg[1] is None or neng - chg[0] >= 3:
        return ""
    p = "previous: " + NAMES[chg[1].kind]
    return {2: p + " reached ✓ [L1]", 5: p + " dropped, this target is much nearer [L1]", 3: p + " dropped (no longer valid) [L1]",
            4: p + " dropped (now too far away) [L1]"}[chg[2]]


def text(x, ds, out):
    if x is None:
        return "DOL: no target within 6 ATR [L2]" + ("\n" + out if out else "")
    return "\n".join(["DOL " + ("▲ " if x.side == 1 else "▼ ") + NAMES[x.kind],
                      f"{math.floor(x.d * 10 + 0.5) / 10:.1f} ATR away [L2] · Draw Score {ds}/100 (nearness vs recent targets, not a chance) [K2·L4]"]
                     + ([out] if out else []) + ["◐ event risk unknown [L1]", "not a trade signal"])


def tooltip(kind, ds, bars, n_hold=2, H=20):
    t = "Price 1 [L1]"
    if ds is not None:
        t += (f"\nDraw Score {ds}: this target's reach prior ranks at or above {ds} of every 100 leading targets this chart showed over the "
              "last 500 bars. The prior is built from distance in ATR and the volatility regime, so this is mostly a distance rank, not a "
              "probability or a strength [K2·L4]")
    t += ("\nThe nearer liquidity, not a direction call: in a test on prior-day highs and lows, the day's close moved toward the nearer one "
          "about half the time [L4]")
    t += (f"\nShown since Tue 02 Jan 2024 09:00 NY ({bars} bars) [L1]. Chances are counted over the next {H} bars from this bar (≈ {H} h) [L1]. "
          "This target stays until price reaches it, it disappears or it gets more than 6.6 ATR away"
          + (" (LOCK mode)" if n_hold == math.inf else ", or until another target is much nearer for "
             f"{n_hold} {'bar' if n_hold == 1 else 'bars'} in a row (≈ {n_hold} h)") + " [L1].")
    t += ("\nDraw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level "
          "formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1].")
    if kind in (2, 3, 4, 5):
        t += "\nA zone counts as reached when price trades into it by one tick [L1]"
    return t + "\nNot a trade signal."


def drawing(x, ds, out, bars, n_hold=2):
    lab = {"text": text(x, ds, out)}
    if x is None:
        return {"labels": [lab], "lines": [], "boxes": []}
    lab["tooltip"] = tooltip(x.kind, ds, bars, n_hold)
    if x.zone:
        return {"labels": [lab], "lines": [], "boxes": [{"top": max(x.px, x.mid), "bottom": min(x.px, x.mid)}]}
    return {"labels": [lab], "lines": [{"y1": x.px, "y2": x.px}], "boxes": []}


def result(w, source="S20", s16=True, impl="python", dumps=False, sid="S11_fixture"):
    """The world as a result JSON. source "S20": the T5 probe's titles only; "S17": the hold probe's too."""
    pl = {t: v for t, v in w["plots"].items() if (source == "S17" or not t.startswith("h ")) and (s16 or not t.startswith("s16 "))
          and not (t == "t dsDol" and source == "S20")}
    al = [dict(a) for a in w["alerts"]]
    if dumps:
        al += [{"type": "alert", "bar": i, "message": f"HTX|{i}|{t}"} for i, t in w["dumps"].items()]
    return {"id": sid, "mintick": TICK, "implementation": impl, "full": {
        "ok": True, "times": w["times"], "plots": json.loads(json.dumps(pl)), "alerts": al, "drawings": json.loads(json.dumps(w["draw"]))}}


def run(w, **kw):
    return ca.Run(result(w, **kw), None, {"id": kw.get("sid", "S11_fixture")}, w["candles"])
