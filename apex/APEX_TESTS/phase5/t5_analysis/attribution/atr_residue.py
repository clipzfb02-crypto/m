#!/usr/bin/env python3
"""Seed residue of the pool unit atrE = max(ATR14, nz(ATR200, ATR14)) between a full run and a later-start run.

usage: atr_residue.py DATA.csv.gz FULL.json SKIP [SKIP ...]
Recomputes Pine ta.atr (RMA of ta.tr(true), SMA seed) on the CSV rows aligned to the run's bar times, checks ATR14
against the probe plot "probe atr14", and prints the relative atrE difference full-vs-later on later bars.
"""
import csv
import gzip
import json
import math
import sys


def tr_series(h, l, c):
    out = []
    for i in range(len(h)):
        if i == 0:
            out.append(h[i] - l[i])
        else:
            out.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    return out


def rma(x, n):
    out, acc = [], None
    for i, v in enumerate(x):
        if i < n - 1:
            out.append(None)
        elif i == n - 1:
            acc = sum(x[:n]) / n
            out.append(acc)
        else:
            acc = (acc * (n - 1) + v) / n
            out.append(acc)
    return out


def atr_e(h, l, c):
    tr = tr_series(h, l, c)
    a14, a200 = rma(tr, 14), rma(tr, 200)
    e = []
    for x, y in zip(a14, a200):
        x0 = 0.0 if x is None else x
        e.append(max(x0, y if y is not None else x0))
    return a14, e


def main():
    data, full = sys.argv[1], json.load(open(sys.argv[2]))
    times = full["times"]
    rows = {}
    with gzip.open(data, "rt") as f:
        for r in csv.DictReader(f):
            rows[int(float(r["time"]))] = (float(r["high"]), float(r["low"]), float(r["close"]))
    h = [rows[t][0] for t in times]
    l = [rows[t][1] for t in times]
    c = [rows[t][2] for t in times]
    a14F, eF = atr_e(h, l, c)
    pa = full["plots"].get("probe atr14")
    if pa:
        bad = sum(1 for i in range(13, len(times)) if pa[i] is not None and abs(pa[i] - a14F[i]) > 1e-9 * max(1, pa[i]))
        print(f"ATR14 check vs probe plot: {bad} mismatching bars of {len(times) - 13}")
    for s in map(int, sys.argv[3:]):
        _, eL = atr_e(h[s:], l[s:], c[s:])
        rel = [abs(eF[s + j] - eL[j]) / max(eF[s + j], 1e-12) for j in range(len(eL))]
        firsts = {}
        for thr in (1e-2, 1e-3, 1e-4, 1e-6, 1e-9):
            last = max((j for j, r in enumerate(rel) if r > thr), default=-1)
            firsts[thr] = last + 1
        pts = {j: round(rel[j], 6) for j in (13, 100, 198, 199, 300, 500, 1000, 2000, 4000) if j < len(rel)}
        print(f"skip {s}: rel atrE diff at later bars {pts}")
        print("  converged (all later bars below threshold) from j = " +
              ", ".join(f"{thr:g}: {j}" for thr, j in firsts.items()))


if __name__ == "__main__":
    main()
