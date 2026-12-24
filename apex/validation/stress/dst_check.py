#!/usr/bin/env python3
"""dst_check.py: harness-validity check for the DST scenarios (E13, exploratory; written 2026-11-30 before its run).

Question: across the US and EU DST transitions, do the session-dependent values of DOL Engine v2 follow exchange
clock time when run in PineTS? If they do not, results on S30-S32 cannot be read as "the script handles DST".

Inputs: out/results/<tag>/S30*,S31*,S32*.json written by
  node run_stress.mjs --script baseline_v2.pine --contract contracts/dol_v2_dst.json --tag baseline_v2_dst \
       --only S30,S31,S32 --no-repaint
(the probe exposes `_p kz`, the killzone code, and `_p dnew` / `_p wnew`, the timeframe.change("D"/"W") flags).

Definitions (fixed before the run):
  D1 killzones. Expected code from the bar OPEN time in America/New_York with the v2 default inputs:
     London 02:00-05:00 -> 2, NY AM 07:00-10:00 -> 3, NY PM 13:30-16:00 -> 4, Asia 20:00-24:00 -> 1, else 0,
     priority London > NY AM > NY PM > Asia (as in the script). Primary rule: a bar is in a session when its open
     time is inside [start, end). Reported also: the "any overlap" rule (bar interval intersects the session).
     A mismatch is an OFFSET error when the probe's code equals the expected code at open time +-1 hour (the probe
     used the other UTC offset). PASS (harness valid for DST) = zero offset errors; rule-type mismatches are
     reported and must occur equally before and after each transition.
  D2 trading-day boundary. Expected `timeframe.change("D")` = the CME trading date changes: trading date =
     America/Chicago calendar date, plus one day when local time >= 17:00 (session 1700-1600). Agreement is also
     reported for two alternative rules (UTC midnight; Chicago midnight) to identify the rule PineTS applies.
  D3 week boundary. Expected `timeframe.change("W")` = ISO week of the trading date changes. Reported.
Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
NY, CH, UTC = ZoneInfo("America/New_York"), ZoneInfo("America/Chicago"), dt.timezone.utc
KZ = [(2, 2 * 60, 5 * 60), (3, 7 * 60, 10 * 60), (4, 13 * 60 + 30, 16 * 60), (1, 20 * 60, 24 * 60)]  # priority order


def kz_open(ms):
    t = dt.datetime.fromtimestamp(ms / 1000, UTC).astimezone(NY)
    m = t.hour * 60 + t.minute
    for code, a, b in KZ:
        if a <= m < b:
            return code
    return 0


def kz_overlap(ms, dur_ms):
    t0 = dt.datetime.fromtimestamp(ms / 1000, UTC).astimezone(NY)
    m0 = t0.hour * 60 + t0.minute
    m1 = m0 + dur_ms / 60000.0
    for code, a, b in KZ:
        for off in (0, 1440):     # a bar may wrap past midnight
            if m0 < b + off and m1 > a + off:
                return code
    return 0


def trading_date(ms):
    t = dt.datetime.fromtimestamp(ms / 1000, UTC).astimezone(CH)
    d = t.date()
    if t.hour * 60 + t.minute >= 17 * 60:
        d += dt.timedelta(days=1)
    return d


def utc_date(ms):
    return dt.datetime.fromtimestamp(ms / 1000, UTC).date()


def chi_date(ms):
    return dt.datetime.fromtimestamp(ms / 1000, UTC).astimezone(CH).date()


def change(keys):
    return [0] + [1 if keys[i] != keys[i - 1] else 0 for i in range(1, len(keys))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="baseline_v2_dst")
    a = ap.parse_args()
    man = json.load(open(os.path.join(HERE, "out", "manifest.json")))
    rdir = os.path.join(HERE, "out", "results", a.tag)
    rows = []
    for sc in man["scenarios"]:
        if not sc["id"].startswith(("S30", "S31", "S32")):
            continue
        p = os.path.join(rdir, sc["id"] + ".json")
        if not os.path.exists(p):
            print(f"{sc['id']}: NOT RUN (no result)")
            continue
        r = json.load(open(p))
        F = r.get("full") or {}
        if not F.get("ok"):
            print(f"{sc['id']}: run failed: {F.get('error')}")
            continue
        T = F["times"]
        n = len(T)
        dur = {"1": 60000, "5": 300000, "15": 900000, "60": 3600000}[sc["tf"]]
        kz = F["plots"]["_p kz"]
        dnew = F["plots"]["_p dnew"]
        wnew = F["plots"]["_p wnew"]
        trans = sorted((v[0], k) for k, v in sc["events"].items() if k in ("dst_US", "dst_EU"))
        # D1
        mis_open, mis_ovl, offset_err = [], [], []
        for i in range(n):
            got = kz[i]
            e0 = kz_open(T[i])
            if got != e0:
                mis_open.append(i)
                # offset error: the probe's value is what a clock shifted by one hour would give, and the
                # overlap rule does not explain it either
                if got in (kz_open(T[i] + 3600000), kz_open(T[i] - 3600000)) and got != kz_overlap(T[i], dur):
                    offset_err.append(i)
            if got != kz_overlap(T[i], dur):
                mis_ovl.append(i)

        def split(idx):
            out = []
            bounds = [0] + [t for t, _ in trans] + [n]
            for k in range(len(bounds) - 1):
                out.append(sum(1 for i in idx if bounds[k] <= i < bounds[k + 1]))
            return out
        # D2 / D3
        exp_d = change([trading_date(t) for t in T])
        exp_u = change([utc_date(t) for t in T])
        exp_c = change([chi_date(t) for t in T])
        exp_w = change([trading_date(t).isocalendar()[:2] for t in T])
        got_d = [int(x or 0) for x in dnew]
        got_w = [int(x or 0) for x in wnew]

        def agree(e, g):
            return sum(1 for i in range(1, n) if e[i] == g[i]), n - 1, [i for i in range(1, n) if e[i] != g[i]]
        d2 = {name: agree(e, got_d) for name, e in (("CME trading date (17:00 CT)", exp_d), ("UTC midnight", exp_u), ("Chicago midnight", exp_c))}
        d3 = agree(exp_w, got_w)
        segs = ["before " + trans[0][1]] + [f"after {k}" for _, k in trans] if trans else ["all"]
        rows.append(sc["id"])
        print(f"\n### {sc['id']} ({n} bars, tf {sc['tf']}; transitions: " + ", ".join(f"{k} at bar {t} ({sc['events'][k + '_utc'][0]} UTC)" for t, k in trans) + ")")
        print(f"- D1 killzone code, open-time rule: {n - len(mis_open)}/{n} bars agree; mismatches by segment {dict(zip(segs, split(mis_open)))}")
        print(f"- D1 killzone code, any-overlap rule: {n - len(mis_ovl)}/{n} bars agree; mismatches by segment {dict(zip(segs, split(mis_ovl)))}")
        print(f"- D1 offset errors (probe matches the other UTC offset, not explained by the overlap rule): {len(offset_err)} {offset_err[:10]}")
        if mis_open:
            ex = mis_open[:6]
            print("  examples: " + "; ".join(f"bar {i} {dt.datetime.fromtimestamp(T[i]/1000, UTC).astimezone(NY).strftime('%a %m-%d %H:%M')} NY got {kz[i]} exp(open) {kz_open(T[i])} exp(overlap) {kz_overlap(T[i], dur)}" for i in ex))
        for name, (ok, tot, bad) in d2.items():
            print(f"- D2 timeframe.change('D') vs {name}: {ok}/{tot} bars agree; {sum(got_d)} flags, {sum(e for e in (exp_d if name.startswith('CME') else exp_u if name.startswith('UTC') else exp_c))} expected; first mismatches {bad[:5]}")
        ok, tot, bad = d3
        print(f"- D3 timeframe.change('W') vs ISO week of the trading date: {ok}/{tot} agree; first mismatches {bad[:5]}")
        dd = [i for i in d2['CME trading date (17:00 CT)'][2]][:4]
        if dd:
            print("  D2 examples: " + "; ".join(f"bar {i} {dt.datetime.fromtimestamp(T[i]/1000, UTC).strftime('%a %m-%d %H:%M')} UTC got {got_d[i]} exp {exp_d[i]}" for i in dd))
    if not rows:
        print("no DST results")


if __name__ == "__main__":
    main()
