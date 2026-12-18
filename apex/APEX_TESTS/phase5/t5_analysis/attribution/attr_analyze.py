#!/usr/bin/env python3
"""T5 target attribution: measure candidate attribution rules on probed full / later-start PineTS runs.

usage: attr_analyze.py FULL.json LATER.json SKIP [--tf-ms MS] [--json OUT.json] [--detail]

FULL / LATER are run_pinets.mjs outputs of the S9 copy with probe_tpl.pine appended (scratch only). LATER was run
with --skip SKIP, so later bar j is full bar SKIP + j. A disagreement is the harness's: same(a, b) with a relative
tolerance 1e-9 (repaint_test.mjs), na == na.
"""
import json
import sys
from datetime import datetime, timezone

TOL = 1e-9
SIGS = ["DOL Price", "Swept DOL Price", "DOL Dist ATR [L2]"]
H = 60
TWO_H = 2 * H


def same(a, b):
    if a is None:
        return b is None
    if b is None:
        return False
    return abs(a - b) <= TOL * max(1.0, abs(a), abs(b))


def iso(ms):
    if ms is None:
        return "na"
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def load(p):
    with open(p) as f:
        return json.load(f)


def episodes(bars):
    out = []
    for b in bars:
        if out and b == out[-1][1] + 1:
            out[-1][1] = b
        else:
            out.append([b, b])
    return out


def summarise(bars):
    eps = episodes(bars)
    return {
        "n": len(bars),
        "bars_to_converge": (bars[-1] + 1) if bars else 0,
        "episodes": len(eps),
        "longest": max((e[1] - e[0] + 1 for e in eps), default=0),
    }


def main():
    a = sys.argv[1:]
    full, later, s = load(a[0]), load(a[1]), int(a[2])
    tf_ms = int(a[a.index("--tf-ms") + 1]) if "--tf-ms" in a else None
    detail = "--detail" in a
    F, L = full["plots"], later["plots"]
    N = len(full["times"])
    n = len(later["times"])
    assert N == s + n, (N, s, n)
    assert full["times"][s] == later["times"][0]
    T0 = later["times"][0]
    if tf_ms is None:
        tf_ms = later["times"][1] - later["times"][0]
    hk = ("probe nA", "probe hA") if s == 250 else ("probe nB", "probe hB")

    def g(P, name, i):
        v = P[name][i]
        return v

    # per-bar target records
    def tgt(P, i):
        if P["probe tgtKind"][i] is None:
            return None
        return {
            "kind": int(P["probe tgtKind"][i]), "tk": int(P["probe tgtTk"][i]), "formT": int(P["probe tgtFormT"][i]),
            "confT": int(P["probe tgtConfT"][i]), "src": int(P["probe tgtSrc"][i]), "rc": int(P["probe tgtRc"][i]),
            "selT": None if P["probe tgtSelT"][i] is None else int(P["probe tgtSelT"][i]), "px": P["DOL Price"][i],
        }

    res = {"skip": s, "T0": iso(T0), "N": N, "signals": {}}
    # direct-cause flags per later bar j
    flags = []
    for j in range(n):
        i = s + j
        tf, tl = tgt(F, i), tgt(L, j)
        fl = {
            "warm": L["probe e4Ran"][j] == 0,                       # later run has no engine yet (atr14 na)
            "noTgtL": tl is None,
            "fForm": tf is not None and tf["formT"] < T0,           # full-run target formed before the later start
            "fConf": tf is not None and tf["confT"] < T0,           # ... became knowable before the later start
            "fLook": tf is not None and tf["formT"] - 5 * tf_ms < T0,  # ... or its 5-bar pivot lookback reaches before
            "lForm": tl is not None and tl["formT"] < T0,           # later-run target formed before its own start (HTF)
            "fSelPre": tf is not None and tf["selT"] is not None and tf["selT"] < T0,
            "near": F["probe nearF"][i] is not None and F["probe nearF"][i] < T0,
            "band": F["probe bandF"][i] is not None and F["probe bandF"][i] < T0,
            "pool": F["probe poolF"][i] is not None and F["probe poolF"][i] < T0,
            "chal": F["probe chF"][i] is not None and F["probe chF"][i] < T0,
            "hashEq": F[hk[0]][i] == L[hk[0]][j] and same(F[hk[1]][i], L[hk[1]][j]),
            "atrEq": same(F["probe atr14"][i], L["probe atr14"][j]),
        }
        flags.append(fl)

    for sig in SIGS:
        A, B = F[sig], L[sig]
        bad = [j for j in range(n) if not same(A[s + j], B[j])]
        info = {"all": summarise(bad)}
        # for "Swept DOL Price" the swept level is the committed target of t-1: read the flags on j-1 and j
        lag = 1 if sig == "Swept DOL Price" else 0

        def fl_any(j, key):
            return any(flags[k][key] for k in range(max(0, j - lag), j + 1))

        def direct(j, keys):
            return any(fl_any(j, k) for k in keys)

        rules = {
            "R0 none": lambda j: False,
            "R1 warm|fForm|lForm": lambda j: direct(j, ["warm", "fForm", "lForm"]),
            "R1c warm|fConf|lForm": lambda j: direct(j, ["warm", "fConf", "lForm"]),
            "R2 warm|fLook|lForm": lambda j: direct(j, ["warm", "fLook", "lForm"]),
            "R3 R1|near": lambda j: direct(j, ["warm", "fForm", "lForm", "near"]),
            "R4 R1|band": lambda j: direct(j, ["warm", "fForm", "lForm", "band"]),
            "R5 R1|pool": lambda j: direct(j, ["warm", "fForm", "lForm", "pool"]),
        }
        out = {}
        for name, fn in rules.items():
            att = [j for j in bad if fn(j)]
            un = [j for j in bad if not fn(j)]
            out[name] = {"attributed": summarise(att), "unattributed": summarise(un)}
        # knock-on by window: a disagreement within K bars after a directly attributed one (R1 / R2 base)
        for base, keys in (("R1", ["warm", "fForm", "lForm"]), ("R2", ["warm", "fLook", "lForm"])):
            dset = [j for j in bad if direct(j, keys)]
            for K in (2, 3, 5, H + 1):
                ds = set()
                for d in dset:
                    for k in range(d, d + K + 1):
                        ds.add(k)
                att = [j for j in bad if j in ds]
                un = [j for j in bad if j not in ds]
                out[f"{base}+win{K}"] = {"attributed": summarise(att), "unattributed": summarise(un)}
            # episode linking: the whole run of consecutive disagreeing bars that holds a direct bar
            eps = episodes(bad)
            att, un = [], []
            for e0, e1 in eps:
                rng = list(range(e0, e1 + 1))
                (att if any(j in set(dset) for j in rng) else un).extend(rng)
            out[f"{base}+episode"] = {"attributed": summarise(att), "unattributed": summarise(un)}
        info["rules"] = out
        if detail:
            rows = []
            for e0, e1 in episodes(bad):
                for j in (e0, e1) if e1 > e0 else (e0,):
                    i = s + j
                    tf, tl = tgt(F, i), tgt(L, j)
                    fl = flags[j]
                    rows.append({
                        "ep": f"{e0}-{e1}", "j": j, "full_bar": i, "time": iso(full["times"][i]),
                        "full": None if tf is None else f"k{tf['kind']} s{tf['src']} {tf['px']} form {iso(tf['formT'])} conf {iso(tf['confT'])} sel {iso(tf['selT'])} rc {tf['rc']}",
                        "later": None if tl is None else f"k{tl['kind']} s{tl['src']} {tl['px']} form {iso(tl['formT'])} conf {iso(tl['confT'])} sel {iso(tl['selT'])} rc {tl['rc']}",
                        "sigF": A[i], "sigL": B[j],
                        "flags": ",".join(k for k, v in fl.items() if v),
                    })
            info["detail"] = rows
        res["signals"][sig] = info
    # D2: "DOL Dist ATR [L2]" under alternative readings
    mt = float(a[a.index("--mintick") + 1]) if "--mintick" in a else 0.25
    D_F, D_L = F["DOL Dist ATR [L2]"], L["DOL Dist ATR [L2]"]
    P_F, P_L = F["DOL Price"], L["DOL Price"]
    A_F, A_L = F["probe atr14"], L["probe atr14"]

    def rel_bad(tol):
        out = []
        for j in range(n):
            x, y = D_F[s + j], D_L[j]
            if x is None or y is None:
                if not (x is None and y is None):
                    out.append(j)
            elif abs(x - y) > tol * max(1.0, abs(x), abs(y)):
                out.append(j)
        return out

    d2 = {f"rel {t:g}": summarise(rel_bad(t)) for t in (1e-9, 1e-6, 1e-4, 1e-3)}
    # in ticks: |d_F - d_L| * A_F (the distance error in price) <= 0.5 tick
    tk = []
    expl, unexpl = [], []
    for j in range(n):
        x, y = D_F[s + j], D_L[j]
        if x is None or y is None:
            if not (x is None and y is None):
                tk.append(j)
                unexpl.append(j)
            continue
        if A_F[s + j] is not None and abs(x - y) * A_F[s + j] > 0.5 * mt:
            tk.append(j)
        if not same(x, y):
            # explained by ATR14 alone: same target price, and d*A (= |P - C|) equal in both runs
            if same(P_F[s + j], P_L[j]) and A_L[j] is not None and abs(x * A_F[s + j] - y * A_L[j]) <= 1e-9 * max(1.0, abs(x * A_F[s + j])):
                expl.append(j)
            else:
                unexpl.append(j)
    d2["ticks 0.5"] = summarise(tk)
    d2["atr-explained (attributed)"] = summarise(expl)
    d2["not atr-explained (unattributed before target attribution)"] = summarise(unexpl)
    # the ATR14 residue itself
    ar = [j for j in range(n) if not same(A_F[s + j], A_L[j])]
    d2["atr14 differs (rel 1e-9)"] = summarise(ar)
    if n > 20 and A_F[s + 13] is not None and A_L[13] is not None:
        d2["atr14 rel diff at later bar 13"] = abs(A_F[s + 13] - A_L[13]) / A_F[s + 13]
    res["d2"] = d2
    # whole-run flag shares (how broad each candidate clause is)
    res["flag_counts"] = {k: sum(1 for f in flags if f[k]) for k in flags[0]}
    res["hash_differs_bars"] = summarise([j for j in range(n) if not flags[j]["hashEq"]])
    res["atr_differs_bars"] = summarise([j for j in range(n) if not flags[j]["atrEq"]])
    out = json.dumps(res, indent=1)
    if "--json" in a:
        with open(a[a.index("--json") + 1], "w") as f:
            f.write(out)
    print(out)


if __name__ == "__main__":
    main()
