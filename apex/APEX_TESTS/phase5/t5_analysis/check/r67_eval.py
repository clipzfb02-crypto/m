import os as _os
"""Independent checker's implementation of ARCH §20.2 R-67 (targets) and R-68 (seed-law class), VALIDATION_PLAN DEV-50,
read literally, on PineTS runs of hook.pine (+ a planted defect) with probe.pine appended (mk.py). Scratch only.

usage: python -I r67_eval.py FULL.json LATER.json SKIP DATA.csv.gz [--chain] [--json OUT]
  --chain : let S chain on S-attributed bars (the reading the ruling text leaves open); default: S only after W/P/U.
"""
import csv, gzip, json, math, sys

TOL = 1e-9
TWO_H = 120
NUM_MODE = _os.environ.get('T5_NUM', 'perrun')
W0 = 13
CSEL = 2
K_NS, M_REC = int(_os.environ.get('T5_K', '24')), int(_os.environ.get('T5_M', '6'))
MEMB = _os.environ.get('T5_MEMB', 'key')   # 'key' (hid+state+price) or 'keyfree' (src, kind, state, price)
SW_P = 5
CAP = 0.02
SRC_SWING, SRC_STF, SRC_HTF, SRC_PD, SRC_PW, SRC_PM, SRC_RANGE, SRC_IMB, SRC_SWING_INT = 0, 1, 2, 6, 7, 8, 12, 13, 14
CHART_SRC = {0, 3, 4, 5, 9, 10, 11, 12, 13, 14}   # swings, sessions (ASIA LDN NYAM NYPM CUSTOM OR), range, imbalance
ZONE = {2, 3, 4, 5}


def same(a, b, tol=TOL):
    if a is None:
        return b is None
    if b is None:
        return False
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def episodes(bars):
    out = []
    for b in bars:
        if out and b == out[-1][1] + 1:
            out[-1][1] = b
        else:
            out.append([b, b])
    return out


def kind_side(k):
    return 1 if k in (0, 8, 3, 5) else -1


def load_ohlc(path):
    t, o, h, l, c = [], [], [], [], []
    with gzip.open(path, "rt") as f:
        for row in csv.DictReader(f):
            t.append(int(row["time"])); o.append(float(row["open"])); h.append(float(row["high"]))
            l.append(float(row["low"])); c.append(float(row["close"]))
    return t, o, h, l, c


def rma_series(tr, n):
    out = [None] * len(tr)
    if len(tr) < n:
        return out
    v = sum(tr[:n]) / n
    out[n - 1] = v
    for i in range(n, len(tr)):
        v = (v * (n - 1) + tr[i]) / n
        out[i] = v
    return out


def units(ohlc, i0, n):
    """ATR14, ATR200 and atrE of a run whose first bar is data index i0 (Pine ta.atr: RMA of ta.tr(true))."""
    t, o, h, l, c = ohlc
    tr = []
    for i in range(i0, i0 + n):
        if i == i0:
            tr.append(h[i] - l[i])
        else:
            tr.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    a14, a200 = rma_series(tr, 14), rma_series(tr, 200)
    ae = [max(x or 0.0, y if y is not None else (x or 0.0)) for x, y in zip(a14, a200)]
    return a14, a200, ae


class Run:
    def __init__(self, J, i0, ohlc):
        self.J, self.P, self.i0 = J, J["plots"], i0
        self.n = len(J["times"])
        self.t0 = J["times"][0]
        self.a14, self.a200, self.ae = units(ohlc, i0, self.n)

    def inp(self, tag, x):
        P = self.P
        if P[f"t5 {tag} hid"][x] is None:
            return None
        d = {f: P[f"t5 {tag} {f}"][x] for f in ("hid", "hsp", "kind", "src", "formT", "wT0", "price", "ce", "confT", "st")}
        d["hsq"] = P[f"t5 {tag} hsq"][x] if f"t5 {tag} hsq" in P else None
        for f in ("kind", "src", "formT", "wT0", "confT", "st"):
            d[f] = int(d[f])
        return d

    def nearset(self, x):
        n = int(self.P["t5 nsN"][x] or 0)
        if n > K_NS:
            return None
        if MEMB == "keyfree":
            return {self.P[f"t5 nq{i}"][x] for i in range(n)}
        return {self.P[f"t5 ns{i}"][x] for i in range(n)}

    def records(self, x):
        n = int(self.P["t5 rN"][x] or 0)
        if n > M_REC:
            return None
        return [tuple(self.P[f"t5 r{i} {f}"][x] for f in ("rule", "hid", "raw", "unit", "px")) for i in range(n)]


def evaluate(FJ, LJ, s, data, chain=False):
    ohlc = load_ohlc(data)
    T = ohlc[0]
    tix = {tt: i for i, tt in enumerate(T)}
    fi0 = tix[FJ["times"][0]]
    F, L = Run(FJ, fi0, ohlc), Run(LJ, fi0 + s, ohlc)
    assert FJ["times"][s:s + L.n] == LJ["times"], "time axes differ"
    T0 = L.t0
    n = L.n
    rep = {"skip": s, "n_later": n, "checks": {}}

    # unit check: exported = recomputed (1e-9), per run
    worst = {}
    for R, nm in ((F, "F"), (L, "L")):
        w = 0.0
        for x in range(R.n):
            for e, r in (("t5 atr14", R.a14), ("t5 atr200", R.a200), ("t5 atrE", R.ae)):
                v = R.P[e][x]
                if v is None or r[x] is None:
                    if not (v is None and r[x] is None) and not (e == "t5 atrE"):
                        w = max(w, 1.0)
                    continue
                w = max(w, abs(v - r[x]) / max(abs(r[x]), 1e-300))
        worst[nm] = w
    rep["checks"]["unit_recompute_max_rel"] = worst

    def wS(inp):
        if inp["src"] in (SRC_SWING, SRC_SWING_INT):
            i = tix.get(inp["formT"])
            return -1 if i is None or i - SW_P < 0 else T[i - SW_P]
        if inp["src"] == SRC_IMB and inp["kind"] in (2, 3):
            i = tix.get(inp["formT"])
            return -1 if i is None or i - 1 < 0 else T[i - 1]
        return inp["wT0"]

    def live(R, inp, x):
        """(ii): no trade-through of a point level / no delivery at CE of a zone on R's own bars, arrival .. x."""
        start = max(inp["confT"], R.t0)
        i1 = R.i0 + x
        i = tix.get(start)
        if i is None:
            i = next((k for k, tt in enumerate(T) if tt >= start), None)
        if i is None:
            return False
        sd = kind_side(inp["kind"])
        lvl = inp["ce"] if inp["kind"] in ZONE else inp["price"]
        for k in range(i, i1 + 1):
            if inp["kind"] in ZONE:
                if (sd == 1 and ohlc[2][k] >= lvl) or (sd == -1 and ohlc[3][k] <= lvl):
                    return False
            else:
                if (sd == 1 and ohlc[2][k] > lvl) or (sd == -1 and ohlc[3][k] < lvl):
                    return False
        return True

    def xF(x):
        return s + x

    later_chart_pre = []

    def P_cause(j):
        for x in (j, j - 1):
            if x < 0:
                continue
            for R, O, xr, xo, nm in ((F, L, xF(x), x, "F"), (L, F, x, xF(x), "L")):
                for tag in ("T", "N", "C"):
                    inp = R.inp(tag, xr)
                    if inp is None or not (wS(inp) < T0):
                        continue
                    if nm == "L" and inp["src"] in CHART_SRC:
                        later_chart_pre.append((j, tag, inp["src"], inp["kind"]))
                        continue
                    ns = O.nearset(xo)
                    if ns is None:
                        continue          # overflow: unrecorded
                    if (inp["hsq"] if MEMB == "keyfree" else inp["hsp"]) in ns:
                        continue          # (i) fails: present in the other run, same state and price
                    if not live(R, inp, xr):
                        continue          # (ii) fails
                    return f"P:{nm}{tag}:src{inp['src']}:k{inp['kind']}"
        return None

    # U records: (rule, hid, first bar x (later index), keeper run name)
    Uobj = []
    overflow_bars = set()
    for x in range(n):
        for R, O, xr, xo, nm, onm in ((F, L, xF(x), x, "F", "L"), (L, F, x, xF(x), "L", "F")):
            recs = R.records(xr)
            if recs is None:
                overflow_bars.add(x)
                continue
            for rule, hid, raw, unit, px in recs:
                ur = R.ae[xr]
                if ur is None or abs(unit - ur) > 1e-9 * abs(ur):
                    continue
                uo = O.ae[xo]
                if uo is None or uo <= 0:
                    continue
                if rule == 1:
                    if raw / unit > 15.0 and raw / uo <= 15.0:
                        Uobj.append(("eject", hid, x, onm, raw / unit, raw / uo))
                else:
                    flag = "t5 regRan" if rule == 2 else "t5 parkRan"
                    if R.P[flag][xr] == 1 and O.P[flag][xo] == 1 and raw / unit <= 10.0 and raw / uo > 10.0:
                        Uobj.append(("reentry" if rule == 2 else "park", hid, x, nm, raw / unit, raw / uo))
    rep["U_objects"] = [list(u) for u in Uobj]

    def U_cause(j):
        for kindU, hid, x0, keeper, r1, r2 in Uobj:
            if j < x0:
                continue
            K = F if keeper == "F" else L
            for x in (j, j - 1):
                if x < x0:
                    continue
                xk = xF(x) if keeper == "F" else x
                for tag in ("T", "N", "C"):
                    inp = K.inp(tag, xk)
                    if inp is not None and inp["hid"] == hid:
                        return f"U:{kindU}@{x0}:{keeper}{tag}"
        return None

    out = {}
    for sig, lag in (("DOL Price", 0), ("Swept DOL Price", 1)):
        bad = [j for j in range(n) if not same(F.P[sig][xF(j)], L.P[sig][j])]
        ep_of = {}
        for a, b in episodes(bad):
            for j in range(a, b + 1):
                ep_of[j] = a
        cause = {}
        if lag == 0:
            for j in bad:
                if j < W0:
                    cause[j] = "W"; continue
                if j in overflow_bars or (j - 1) in overflow_bars:
                    pass
                c = P_cause(j) or U_cause(j)
                if c:
                    cause[j] = c
            direct = set(cause)
            for j in bad:
                if j in cause:
                    continue
                pool = (set(cause) if chain else direct)
                if any(jj in pool and ep_of.get(jj) == ep_of[j] for jj in range(j - CSEL, j)):
                    cause[j] = "S"
        else:
            pa = out["DOL Price"]["_cause"]
            for j in bad:
                if (j - 1) in pa:
                    cause[j] = "lag:" + pa[j - 1].split(":")[0]
        un = [j for j in bad if j not in cause]
        comp = [j for j in range(W0, n)]
        att_nonW = [j for j in bad if j in cause and cause[j] not in ("W", "lag:W")]
        tail = [j for j in range(max(0, n - 1000), n)]
        tail_bad = sum(1 for j in tail if j in set(bad))
        by = {}
        for j, c in cause.items():
            k = c.split(":")[0] if not c.startswith("lag") else c
            by[k] = by.get(k, 0) + 1
        r = {"n_dis": len(bad), "btc_all": bad[-1] + 1 if bad else 0, "by_cause": by,
             "unattributed": len(un), "unatt_btc": un[-1] + 1 if un else 0, "unatt_eps": episodes(un)[:12], "unatt_all": un, "bad_all": bad,
             "cap_share_pct": round(100.0 * len(att_nonW) / len(comp), 4) if comp else 0.0,
             "tail_agree_pct": round(100.0 * (len(tail) - tail_bad) / len(tail), 3)}
        r["pass"] = r["tail_agree_pct"] >= 98.0 and r["unatt_btc"] <= TWO_H and r["cap_share_pct"] <= 100 * CAP
        r["_cause"] = cause
        out[sig] = r

    # R-68 seed-law class for "DOL Dist ATR [L2]"
    sig = "DOL Dist ATR [L2]"
    pc = out["DOL Price"]["_cause"]
    pbad = set(j for j in range(n) if not same(F.P["DOL Price"][xF(j)], L.P["DOL Price"][j]))
    nstar = None
    for j in range(W0, n):
        uf, ul = F.a14[xF(j)], L.a14[j]
        if uf is not None and ul is not None and abs(ul - uf) <= 1e-9 * uf:
            nstar = j; break
    bad = [j for j in range(n) if not same(F.P[sig][xF(j)], L.P[sig][j])]
    cause = {}
    for j in bad:
        if j in pbad:
            if j in pc:
                cause[j] = "tgt:" + pc[j].split(":")[0]
            continue
        if j < W0:
            continue
        xf, xl = F.P[sig][xF(j)], L.P[sig][j]
        uf, ul = F.a14[xF(j)], L.a14[j]
        if None in (xf, xl, uf, ul) or j < 14:
            continue
        if abs(F.P["t5 atr14"][xF(j)] - uf) > 1e-9 * uf or abs(L.P["t5 atr14"][j] - ul) > 1e-9 * ul:
            continue
        if NUM_MODE == 'product':
            if abs(xf * uf - xl * ul) > 1e-9 * max(abs(xf * uf), 1e-300):
                continue
        else:   # corrected R-68: each run's X = abs(P - C)/U, U recomputed, harness tolerance
            pt = F.P['DOL Price'][xF(j)]
            cF, cL = ohlc[4][F.i0 + xF(j)], ohlc[4][L.i0 + j]
            if pt is None or pt != L.P['DOL Price'][j] or cF != cL:
                continue
            if not (same(xf, abs(pt - cF) / uf) and same(xl, abs(pt - cL) / ul)):
                continue
        d, dp = ul - uf, L.a14[j - 1] - F.a14[xF(j - 1)]
        if abs(d - (13.0 / 14.0) * dp) > 1e-9 * uf:
            continue
        if nstar is None or not (j < nstar) or nstar > 324:
            continue
        cause[j] = "seed"
    un = [j for j in bad if j not in cause]
    tail = range(max(0, n - 1000), n)
    tb = sum(1 for j in tail if j in set(bad))
    out[sig] = {"n_dis": len(bad), "btc_all": bad[-1] + 1 if bad else 0, "nstar": nstar,
                "by_cause": {c: sum(1 for v in cause.values() if v == c) for c in set(cause.values())},
                "unattributed": len(un), "unatt_btc": un[-1] + 1 if un else 0, "unatt_eps": episodes(un)[:12], "unatt_all": un, "bad_all": bad,
                "tail_agree_pct": round(100.0 * (len(tail) - tb) / len(tail), 3)}
    out[sig]["pass"] = out[sig]["tail_agree_pct"] >= 98.0 and out[sig]["unatt_btc"] <= TWO_H
    rep["later_chart_prestart_inputs"] = len(later_chart_pre)
    rep["later_chart_prestart_sample"] = later_chart_pre[:5]
    rep["overflow_bars"] = len(overflow_bars)
    rep["max_nsN"] = max(int(v or 0) for v in L.P["t5 nsN"] + F.P["t5 nsN"])
    rep["max_rN"] = max(int(v or 0) for v in L.P["t5 rN"] + F.P["t5 rN"])
    rep["max_pool"] = max(int(v or 0) for v in F.P["t5 nPool"])
    for k in out:
        out[k].pop("_cause", None)
    rep["plots"] = out
    rep["PASS"] = all(v["pass"] for v in out.values())
    return rep


if __name__ == "__main__":
    a = sys.argv[1:]
    chain = "--chain" in a
    jo = a[a.index("--json") + 1] if "--json" in a else None
    r = evaluate(json.load(open(a[0])), json.load(open(a[1])), int(a[2]), a[3], chain)
    print(json.dumps(r, default=str)[:20000])
    if jo:
        json.dump(r, open(jo, "w"), indent=1, default=str)
