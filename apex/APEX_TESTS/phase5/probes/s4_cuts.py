"""s4_cuts.py: check the S4 prefix cuts (BUILD_PLAN S4 acceptance, G5 with --cuts; E14 R10).

    python -I s4_cuts.py REF.csv.gz DATA.csv.gz CUTS [--pick SPAN]

A cut n is the prefix [0, n) of repaint_test.mjs --mode prefix; its last bar is n - 1. For each of 240, D and W the
cut must lie strictly inside a bucket of the request's own time[1]: bar n is in the same HTF bar as bar n - 1 (the
reference's idx_240 / idxD / idxW columns, from ref_s4_htf_levels.py), so the prefix run ends on a partial HTF bar.
It must also make a leak visible: the part of that HTF bar after the cut sets a new high or a new low, so a planted
`[high, low, time]` request with lookahead_on and no [1] returns a different value in the prefix run than in the full
run (a cut whose bucket remainder sets no new extreme would leave the leak control IDENTICAL, as E14 R10 found at 240).

Exit 0 when every cut passes both checks for 240, D and W; 1 otherwise; 2 on a usage error.
--pick SPAN prints the 6 cuts nearest to an even spread over the last SPAN bars that pass (how the S4 cuts were chosen).
"""
import csv
import gzip
import sys


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    ref, data = argv[0], argv[1]
    rows = list(csv.DictReader(gzip.open(ref, "rt")))
    bars = list(csv.DictReader(gzip.open(data, "rt")))
    if len(rows) != len(bars):
        print("reference rows (%d) and data rows (%d) differ: use a reference of the whole file" % (len(rows), len(bars)))
        return 2
    n_all = len(rows)
    hi = [float(r["high"]) for r in bars]
    lo = [float(r["low"]) for r in bars]
    idx = {tf: [int(float(r[col])) for r in rows] for tf, col in (("240", "idx_240"), ("D", "idxD"), ("W", "idxW"))}

    def check(n):
        out = {}
        for tf, ix in idx.items():
            b = ix[n - 1]
            inside = n < n_all and ix[n] == b
            pre = []
            i = n - 1
            while i >= 0 and ix[i] == b:
                pre.append(i)
                i -= 1
            post = []
            j = n
            while j < n_all and ix[j] == b:
                post.append(j)
                j += 1
            visible = inside and (max(hi[k] for k in post) > max(hi[k] for k in pre)
                                  or min(lo[k] for k in post) < min(lo[k] for k in pre))
            out[tf] = (inside, visible, len(pre), len(post))
        return out

    if argv[2] == "--pick":
        span = int(argv[3]) if len(argv) > 3 else 500
        good = [n for n in range(n_all - span, n_all) if all(v[0] and v[1] for v in check(n).values())]
        pick = []
        for k in range(6):
            t = n_all - span + int(span * (k + 0.5) / 6)
            pick.append(min((g for g in good if g not in pick), key=lambda g: abs(g - t)))
        print("CUTS " + ",".join(str(n) for n in sorted(pick)))
        return 0
    cuts = [int(c) for c in argv[2].split(",") if c.strip()]
    ok_all = True
    for n in cuts:
        if not 0 < n < n_all:
            print("  cut %d: outside the run (N = %d)" % (n, n_all))
            ok_all = False
            continue
        res = check(n)
        ok = all(v[0] and v[1] for v in res.values())
        ok_all = ok_all and ok
        print("  cut %5d (last bar %5d): %s  %s" % (n, n - 1, "ok  " if ok else "FAIL",
              " | ".join("%s inside %s, leak visible %s (%d bars before, %d after)" % (tf, v[0], v[1], v[2], v[3])
                         for tf, v in res.items())))
    print("cuts: %d of %d strictly inside a 240, D and W bucket with the leak visible" %
          (sum(all(v[0] and v[1] for v in check(n).values()) for n in cuts if 0 < n < n_all), len(cuts)))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
