#!/usr/bin/env python3
"""perturb.py: the T9 data-perturbation files of the S20b release-candidate dry run (OFFLINE_TOOLCHAIN §7.1 T9;
BUILD_PLAN S20 "T9 perturbation: volume → NaN, deleted bars, a spliced roll gap, DST weeks, 1m and 1D charts,
--bars 300").

  python -I perturb.py --src apex/validation/data/NQ_1h.csv.gz --bars 3000 --out-dir <scratch>/rc/data

Writes, from the first --bars rows of the source CSV (time,open,high,low,close,volume):
  <stem>_volnan.csv.gz   every volume cell empty (run_pinets reads an empty cell as NaN, OFFLINE_TOOLCHAIN H-12);
  <stem>_del.csv.gz      every 37th row from row 500 on deleted (missing bars: time gaps inside sessions);
  <stem>_roll.csv.gz     from row --roll-at on, open / high / low / close shifted by +--roll-pts (a back-adjustment
                         splice that was not applied: a one-time price gap with no volume change);
With --first-only it writes only <stem>_first<bars>.csv.gz, the first --bars rows unchanged (T4 / T6: repaint_test.mjs
has no --bars option, and its prefix runs on a whole ES 5m or BTC 1h file exceed the heap).
Prints each output with its row count and SHA-256. The edits are deterministic; nothing is sampled.
"""
import argparse
import gzip
import hashlib
import os
import sys


def write(path, header, rows):
    data = (header + "\n" + "\n".join(rows) + "\n").encode("utf-8")
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
        f.write(data)
    print(f"{path} rows {len(rows)} sha256 {hashlib.sha256(open(path, 'rb').read()).hexdigest()}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--bars", type=int, default=3000)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--roll-at", type=int, default=1500)
    ap.add_argument("--roll-pts", type=float, default=150.0)
    ap.add_argument("--first-only", action="store_true")
    a = ap.parse_args(argv)
    with gzip.open(a.src, "rt", encoding="utf-8") as f:
        lines = [x.rstrip("\n") for x in f if x.strip()]
    header, rows = lines[0], lines[1:1 + a.bars]
    if header.split(",")[:6] != ["time", "open", "high", "low", "close", "volume"]:
        print(f"unexpected header {header!r}")
        return 2
    os.makedirs(a.out_dir, exist_ok=True)
    stem = os.path.basename(a.src).replace(".csv.gz", "")
    if a.first_only:
        write(os.path.join(a.out_dir, f"{stem}_first{a.bars}.csv.gz"), header, rows)
        return 0
    cells = [r.split(",") for r in rows]
    write(os.path.join(a.out_dir, f"{stem}_volnan.csv.gz"), header, [",".join(c[:5] + [""] + c[6:]) for c in cells])
    write(os.path.join(a.out_dir, f"{stem}_del.csv.gz"), header,
          [r for i, r in enumerate(rows) if not (i >= 500 and (i - 500) % 37 == 36)])
    roll = []
    for i, c in enumerate(cells):
        if i >= a.roll_at:
            c = c[:1] + [repr(round(float(v) + a.roll_pts, 6)) for v in c[1:5]] + c[5:]
        roll.append(",".join(c))
    write(os.path.join(a.out_dir, f"{stem}_roll.csv.gz"), header, roll)
    return 0


if __name__ == "__main__":
    sys.exit(main())
