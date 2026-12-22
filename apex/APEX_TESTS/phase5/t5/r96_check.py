#!/usr/bin/env python3
"""r96_check.py: check a milestone run of the S20 T5 probe against ARCH §20.2 R-96 and R-93 (S20b).

usage: python -I r96_check.py RUN.json [RUN.json ...] --contract apex/validation/stress/contracts/apex.json
                                      [--spc apex/APEX_TESTS/phase6/tools] [--json OUT.json]

For each run (a PineTS export of the hooked copy t5/t5_hooks.py writes, with probes/S20_t5_probe.pine appended):
  1. every title of the contract's "R-96 exact titles" probe group is a plot of the run;
  2. phase6 start_point_check.load_run parses it with no --title-map and rebuilds R-93's tuples (r67TUp ... r67KDn,
     r67NearUp / r67NearDn, r67Dec) from the flattened plots (parse only: no checker verdict, no statistic);
  3. those tuples equal the probe's "t5 ..." rows (which t5_eval.py reads) field by field on every bar:
     selection slots T / C / K per side (kind, keyTk, formT, state, price, src; none on the same bars), the near sets
     as multisets of (src, kind, state, price ticks) with the same counts and overflow flags, the decision records in
     push order (rule, f_calKey(kind, keyTk, formT) = the t5 hid, q = raw, u = unit) with the same counts, the ran
     flags, η* (etaStarUp / Dn), engine, ETA50 and the units atr14 / atr200 / atrE, all exactly (na = na);
  4. wS follows R-93 "Window start wS": a chart swing (src 0, kind 0 / 1) the time of the run's bar 5 before formT's
     bar, a chart FVG (src 13, kind 2 / 3) the bar before, OB / breaker / opening gap (kinds 4, 5, 10) and internal
     pivots (src 14) none, every other kind the object's wT0 (the "t5 .. wT0" row); a formT that is not a bar of the
     run, or fewer bars before it than the offset, gives none.
Exit 0 when every check holds on every run, 1 otherwise, 2 on bad input. Numbers are counts of bars; nothing is
estimated.
"""
import argparse
import json
import math
import os
import sys
from collections import Counter

SIDES = (("Up", "u"), ("Dn", "d"))
SLOT = {"T": "T", "C": "C", "K": "K"}
SEL_MAP = (("kind", "kind"), ("keyTk", "keyTk"), ("formT", "formT"), ("state", "st"), ("price", "price"), ("src", "src"))
SCALARS = (("r67ReRan", "t5 regRan"), ("r67EjRan", "t5 ejRan"), ("etaStarUp", "t5 etaStarUp"), ("etaStarDn", "t5 etaStarDn"),
           ("engine", "t5 engine"), ("eta50Up", "t5 eta50Up"), ("eta50Dn", "t5 eta50Dn"), ("atr14", "t5 atr14"),
           ("atr200", "t5 atr200"), ("atrE", "t5 atrE"))
K_NEAR = 32
M_DEC = 32


def na(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def eq(a, b):
    return (na(a) and na(b)) or (not na(a) and not na(b) and float(a) == float(b))


def cal_key(kind, key_tk, form_t):
    return (key_tk * 16.0 + kind) * 40000000.0 + math.floor(form_t / 60000.0)


def ws_offset(src, kind):
    """The probe's f_r96wS order: -1 none, 0 wT0, k > 0 the bar k before formT's bar."""
    if kind in (4, 5, 10):
        return -1
    if src == 0 and kind in (0, 1):
        return 5
    if src == 13 and kind in (2, 3):
        return 1
    if src == 14:
        return -1
    return 0


def r96_titles(contract):
    with open(contract, encoding="utf-8") as f:
        c = json.load(f)
    groups = c.get("probe_titles") or {}
    for name, titles in groups.items():
        if name.startswith("R-96 exact titles"):
            return list(titles)
    raise SystemExit(f"{contract}: no probe_titles group named 'R-96 exact titles ...'")


def check(path, titles, spc):
    out = {"run": path, "fails": {}, "counts": {}}
    fails = out["fails"]

    def fail(k, i, msg):
        lst = fails.setdefault(k, [])
        if len(lst) < 5:
            lst.append(f"bar {i}: {msg}")
        out["counts"][k + "_bad"] = out["counts"].get(k + "_bad", 0) + 1

    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    P = d["plots"]
    times = d["times"]
    n = len(times)
    miss = [t for t in titles if t not in P]
    out["counts"]["titles"] = len(titles)
    out["counts"]["titles_missing"] = len(miss)
    if miss:
        fails["titles"] = miss[:5]
        return out
    run = spc.load_run(d, label=os.path.basename(path))
    R = run.rec
    out["counts"]["bars"] = n
    tix = {t: i for i, t in enumerate(times)}
    mt = P["t5 mintick"]
    # selection slots
    nsel = Counter()
    for s, sl in SIDES:
        for x in ("T", "C", "K"):
            f = f"r67{x}{s}"
            tag = f"t5 {x}{sl}"
            for i in range(n):
                tup = R[f][i]
                none_t5 = na(P[f"{tag} kind"][i])
                if tup is None or none_t5:
                    if (tup is None) != none_t5:
                        fail("sel", i, f"{f} none={tup is None}, {tag} none={none_t5}")
                    continue
                nsel[f] += 1
                rec = dict(zip(("kind", "keyTk", "formT", "wS", "state", "price", "src"), tup))
                for a, b in SEL_MAP:
                    if not eq(rec[a], P[f"{tag} {b}"][i]):
                        fail("sel", i, f"{f}.{a} {rec[a]} != {tag} {b} {P[f'{tag} {b}'][i]}")
                k = ws_offset(rec["src"], rec["kind"])
                if k < 0:
                    want = None
                elif k == 0:
                    want = P[f"{tag} wT0"][i]
                else:
                    j = tix.get(rec["formT"])
                    want = times[j - k] if j is not None and j >= k else None
                if not eq(rec["wS"], want):
                    fail("wS", i, f"{f} src {rec['src']} kind {rec['kind']} formT {rec['formT']}: wS {rec['wS']} != {want}")
                else:
                    nsel[f"wS_k{k}"] += 1
    out["counts"]["sel_nonnone"] = dict(nsel)
    # near sets
    mx = 0
    for s, sl in SIDES:
        f, cnt, ovf, ns = f"r67Near{s}", f"r67NearN{s}", f"r67NearOvf{s}", f"t5 ns{s}"
        for i in range(n):
            c = P[cnt][i]
            if not eq(c, P[ns][i]):
                fail("near", i, f"{cnt} {c} != {ns} {P[ns][i]}")
                continue
            c = int(c)
            mx = max(mx, c)
            if (c > K_NEAR) != bool(P[ovf][i]) or (R[f][i] is None) != (c > K_NEAR):
                fail("near", i, f"{f} overflow flag {P[ovf][i]} with count {c}")
                continue
            if c > K_NEAR:
                continue
            a = Counter((int(x[0]), int(x[1]), int(x[2]), round(x[3] / mt[i])) for x in R[f][i])
            b = Counter()
            for k in range(c):
                q = P[f"t5 nq{sl.upper()}{k}"][i]
                hi = math.floor(q / 1e9)
                tk = round(q - hi * 1e9)
                st = hi % 64
                sk = hi // 64
                b[(int(sk // 16), int(sk % 16), int(st), tk)] += 1
            if a != b:
                fail("near", i, f"{f} {sorted(a.items())[:3]} != t5 nq{sl.upper()} {sorted(b.items())[:3]}")
    out["counts"]["near_max"] = mx
    # decision records
    nrec, rules, mxd = 0, Counter(), 0
    for i in range(n):
        c = P["r67DecN"][i]
        if not eq(c, P["t5 rN"][i]):
            fail("dec", i, f"r67DecN {c} != t5 rN {P['t5 rN'][i]}")
            continue
        c = int(c)
        mxd = max(mxd, c)
        if (c > M_DEC) != bool(P["r67DecOvf"][i]) or (R["r67Dec"][i] is None) != (c > M_DEC):
            fail("dec", i, f"r67DecOvf {P['r67DecOvf'][i]} with count {c}")
            continue
        if c > M_DEC:
            continue
        for k, x in enumerate(R["r67Dec"][i]):
            kind, ktk, ft, rule, q, u = x
            want = (P[f"t5 r{k} rule"][i], P[f"t5 r{k} hid"][i], P[f"t5 r{k} raw"][i], P[f"t5 r{k} unit"][i])
            got = (rule, cal_key(kind, ktk, ft), q, u)
            if not all(eq(g, w) for g, w in zip(got, want)):
                fail("dec", i, f"r67Dec.{k} {got} != t5 r{k} {want}")
            nrec += 1
            rules[int(rule)] += 1
    out["counts"]["dec_records"] = nrec
    out["counts"]["dec_max"] = mxd
    out["counts"]["dec_rules"] = {str(k): v for k, v in sorted(rules.items())}
    # scalars
    for a, b in SCALARS:
        for i in range(n):
            if not eq(P[a][i], P[b][i]):
                fail("scalar", i, f"{a} {P[a][i]} != {b} {P[b][i]}")
    out["counts"]["engine_bars"] = sum(1 for v in P["engine"] if not na(v) and v)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--contract", required=True)
    ap.add_argument("--spc", default="apex/APEX_TESTS/phase6/tools")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.abspath(a.spc))
    try:
        import start_point_check as spc  # noqa: E402
    except ImportError as e:
        print(f"cannot import start_point_check from {a.spc}: {e}")
        return 2
    titles = r96_titles(a.contract)
    res, bad = [], 0
    for p in a.runs:
        if not os.path.isfile(p):
            print(f"  FAIL  {p}: no such run")
            bad += 1
            continue
        try:
            r = check(p, titles, spc)
        except spc.InputError as e:
            print(f"  FAIL  {p}: start_point_check.load_run refused it: {e}")
            bad += 1
            continue
        res.append(r)
        c = r["counts"]
        name = os.path.basename(p)
        if r["fails"]:
            bad += 1
            print(f"  FAIL  {name}: " + "; ".join(f"{k} ({c.get(k + '_bad', len(v))} bars): {v[0]}" for k, v in r["fails"].items()))
        else:
            print(f"  ok    {name}: {c['bars']} bars, all {c['titles']} R-96 titles, load_run rebuilt R-93's tuples; selection "
                  f"slots equal the t5 rows ({sum(v for k, v in c['sel_nonnone'].items() if k.startswith('r67'))} non-none "
                  f"slot-bars; wS by rule: swing {c['sel_nonnone'].get('wS_k5', 0)}, FVG {c['sel_nonnone'].get('wS_k1', 0)}, "
                  f"wT0 {c['sel_nonnone'].get('wS_k0', 0)}, none {c['sel_nonnone'].get('wS_k-1', 0)}); near sets equal "
                  f"(max {c['near_max']} of {K_NEAR}); {c['dec_records']} decision records equal (max {c['dec_max']} per bar, "
                  f"rules {c['dec_rules']}); ran flags, η*, engine ({c['engine_bars']} engine bars), ETA50 and units equal")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
