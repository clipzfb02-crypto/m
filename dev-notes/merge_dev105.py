#!/usr/bin/env python3
"""merge_dev105.py: merge.py with one more timing left out of the comparison of shared files (VALIDATION_PLAN DEV-105).

  merge_dev105.py join <the arguments of merge.py join>
The shared step VP-0d writes stress_results/p6_r10*/summary.json on every machine. Its C9_perf holds the machine's speed twice:
"ms", which shardlib.VOLATILE leaves out, and "bars_per_s", which it does not, so 19 machines could never agree. Here both are
left out, and the fingerprint of every shipped shared file is made again from the shipped bytes (place() has checked them against
their sha256). Every other field must still be the same on all machines.
It is a file of its own, outside apex/APEX_TESTS/phase6, because the --resume keys of finished results cover the code files of
shard/ (VP-R4/ES_1h-live) and of phase6/ itself (check_apex, with the audit script): a change there would make them stale.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P6 = os.path.join(os.path.dirname(HERE), "apex", "APEX_TESTS", "phase6")
sys.path[:0] = [os.path.join(P6, "shard"), os.path.join(P6, "runner")]
import merge as MG  # noqa: E402
import shardlib as SH  # noqa: E402

OLD, NEW = rb'"(ms|', rb'"(ms|bars_per_s|'


def patch():
    if SH.VOLATILE.pattern.count(OLD) != 1:
        raise SystemExit("shardlib.VOLATILE is not the one this file was written for")
    SH.VOLATILE = re.compile(SH.VOLATILE.pattern.replace(OLD, NEW))
    place = MG.place

    def placed(ctx, s):
        place(ctx, s)
        for p, e in s["files"].items():
            if e.get("norm") and e["ship"]:
                e["norm"] = SH._norm(ctx, os.path.join(s["dir"], "files", p[7:]))
    MG.place = placed


if __name__ == "__main__":
    if sys.argv[1:2] != ["join"]:
        raise SystemExit(__doc__)
    patch()
    sys.exit(MG.main())
