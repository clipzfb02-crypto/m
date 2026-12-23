#!/usr/bin/env python3
"""make_stress.py: generate the APEX red-team stress-test candle suite (experiment E13, role R10).

Writes one dataset per scenario into out/ (git-ignored):
  out/<ID>.json          PineTS candles: [{open, high, low, close, volume, openTime, closeTime}, ...]
                         times in epoch ms (UTC), bars labelled by their OPEN time, closeTime = openTime + tf.
                         Missing volume is written as null (PineTS: NaN; Pine: na).
  out/<ID>.csv           the same bars: datetime (ISO, UTC, bar open), open, high, low, close, volume, open_time_ms.
                         Missing volume is written as the literal NaN.
  out/<ID>.lower<TF>.json  optional finer native series (weekly/daily charts need 60-minute bars for
                         request.security_lower_tf).
  out/<ID>.ticks.json/.csv  real-time replay scenarios only: the partial states of the replayed bars.
  out/manifest.json      every scenario: purpose, expected behaviour, spec references, provenance (source file,
                         sha256, rows, transformation), seed, timeframe, symbol preset, events (bar indices), the
                         checks that apply, and the pre-registered check definitions.

Only the Python standard library is used, so the Python reference and CI can run it anywhere.
Real data comes from the study data folder (CME futures 1h/1min/5min, BTC 1h). Synthetic data is seeded and
fully reproducible: the same command writes byte-identical files (the manifest records sha256 of each file).

Usage:
  python3 make_stress.py [--data-root DIR] [--out DIR] [--only ID[,ID...]] [--list]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import random
import statistics as st
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = os.environ.get(
    "APEX_STUDY_DATA",
    "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study",
)
UTC = dt.timezone.utc
CT = ZoneInfo("America/Chicago")
NY = ZoneInfo("America/New_York")
LON = ZoneInfo("Europe/London")
GENERATOR_VERSION = "1.3.0"  # 1.3.0: 15-minute bars beside every hourly scenario (DEV-102), chart bars unchanged; 1.0.1: description text corrected against the data (no data change)
# 1.0.2: per-scenario expected behaviour (EXPECT, manifest field "expect"); S13/S25 text corrected (no data change)
# 1.0.3: S30 text corrected (London opens one hour LATER in New York time in the mismatch week; no data change)
# 1.1.0: S49 (FVG mitigation/expiry) and S50 (trend exhaustion) added for APEX ∞ Part XXI tests 28-30, 37; ∞ tags added
#        to scenarios that already exercise tests 18, 20, 23, 40, 42, 43, 47, 48, 52; manifest written atomically.
#        S01-S48 data unchanged.
# 1.2.0 (2026-12-06): E13 R10.2 fix. S43 has no level at 20,000.00 and S48 is its truncation, so neither tests repeated
#        sweeps of one pre-existing level. New S43b (a pool planted at exactly L before the first wick, then 12 wicks
#        1-4 ticks above it that close back below, then acceptance; every claim asserted in planted_sweep_bars()) and
#        S48b (S43b truncated at its FIRST wick, the first trade-through of L, replayed with ticks that touch L exactly and
#        cross it by 1-3 ticks), as VALIDATION_PLAN DEV-23/24/26 define them. New S15c-S18c (VALIDATION_PLAN §4.1:
#        the bars of S15-S18 with the original volume, X-VOLINV controls). S43/S48 titles, purpose and expect text
#        corrected (parity only). EXPECT is keyed by the id before the first '_' (S43b, S15c). S01-S50 data unchanged.

# ------------------------------------------------------------------------------------------------
# Pre-registered checks. Written before any run (2026-11-29); check_stress.py implements exactly these.
# ------------------------------------------------------------------------------------------------
CHECKS = {
    "C1_run": "The script runs to the last bar with no transpile or runtime error (PineTS: no exception; "
              "Python reference: no exception). Runtime warnings are counted and reported, not failed.",
    "C2_defined": "(a) Every plot the contract lists as always-defined is finite on every bar at or after the "
                  "contract warm-up. (b) No plot ever emits +/-Inf or |value| > 1e12. (c) Bounded plots stay in "
                  "their declared range. (d) Plots the contract groups as jointly defined are all na or all "
                  "finite on each bar. Not applicable to (a) when the series is shorter than the warm-up.",
    "C3_alerts": "(a) No (type, id) alert fires more than once on the same bar. (b) For alert() messages that name "
                 "a level ('<kind>: ... @ <price>'), the same (kind, price) is not alerted again within 10 bars "
                 "(re-announcement or re-sweep of the same level); messages without '@ <price>' and "
                 "alertcondition() templates are exempt from (b). (c) No (type, id) fires on 4 or more of any 5 "
                 "consecutive bars (alert storm).",
    "C4_target_side": "On every confirmed bar that has an active target: (a) zone integrity: bottom <= top and "
                      "bottom <= price <= top; (b) side: a buy-side target (side +1) is not closed through "
                      "(close > top) and a sell-side target (side -1) is not closed through (close < bottom); "
                      "(c) a target whose near edge this bar traded through (high > bottom for side +1, "
                      "low < top for side -1) is not still the same active target on the next bar; "
                      "(d) |price - close| <= 50 x max(ATR14, 1 tick), ATR14 = 14-bar mean true range. (a), (b), (c) and "
                      "(d) are failures; price inside the zone and targets born already touched are counted only.",
    "C5_bounds": "Every drawing alive on the last bar (line y1/y2, box top/bottom, label y, polyline points) "
                 "and every projection plot the contract declares is finite and lies within "
                 "[min(low) - 10 ATR, max(high) + 10 ATR] of the last 500 bars (ATR = max(14-bar mean true range "
                 "at the last bar, 1 tick)). Drawing counts stay <= the contract maxima (TradingView limit 500).",
    "C6_repaint": "Prefix run on the first N-k bars versus the full run: on every common bar, the contract's "
                  "signal plots are equal (|diff| <= 1e-9 * max(1, |v|), na == na) and the alert events "
                  "{(bar, id, message)} are identical. When the contract declares a calculation window "
                  "(last W bars only), the comparison is restricted to bars inside both windows and the "
                  "differences outside are reported separately.",
    "C7_realtime": "Real-time replay (the same bar re-run with changing close values; earlier bars confirmed): "
                   "(a) once a replayed bar is confirmed, its signal values equal the historical full run; "
                   "(b) events the contract marks confirmed-only never fire on an unconfirmed tick, and "
                   "once-per-bar-close alerts never fire on an unconfirmed tick; (c) live events and alerts "
                   "are counted per bar (flicker = number of value changes within a bar); reported.",
    "C8_scale": "Tick-size trio (one normalised path rendered at FX 1.085/0.00001, NQ 20000/0.25, "
                "BTC 60000/1.0, identical sessions and volume): the sets of (bar, alert id) agree with "
                "Jaccard >= 0.80 between every pair, and the active-target side agrees on >= 90% of bars "
                "where both have a target. Reported with the pairwise numbers.",
    "C9_perf": "Wall time, bars per second and live drawing counts are reported (no pass/fail; PineTS time is "
               "a relative proxy, not TradingView time).",
}
ALL_CHECKS = ["C1_run", "C2_defined", "C3_alerts", "C4_target_side", "C5_bounds", "C9_perf"]

# ------------------------------------------------------------------------------------------------
# Helpers: time, rounding, IO
# ------------------------------------------------------------------------------------------------

def ms(t: dt.datetime) -> int:
    return int(t.replace(tzinfo=UTC).timestamp() * 1000) if t.tzinfo is None else int(t.timestamp() * 1000)


def iso(ms_: int) -> str:
    return dt.datetime.fromtimestamp(ms_ / 1000, UTC).strftime("%Y-%m-%dT%H:%M:%S")


def tf_ms(tf: str) -> int:
    if tf == "W":
        return 7 * 86400000
    if tf == "D":
        return 86400000
    return int(tf) * 60000


def decimals(tick: float) -> int:
    s = f"{tick:.10f}".rstrip("0")
    return len(s.split(".")[1]) if "." in s else 0


def q(v: float, tick: float) -> float:
    return round(round(v / tick) * tick, decimals(tick))


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def bar(t, o, h, l, c, v):
    return {"t": int(t), "o": o, "h": h, "l": l, "c": c, "v": v}


def fix_ohlc(b, tick=None):
    """Quantise to the tick grid and repair high/low so that low <= open, close <= high."""
    if tick:
        for k in "ohlc":
            b[k] = q(b[k], tick)
    b["h"] = max(b["h"], b["o"], b["c"])
    b["l"] = min(b["l"], b["o"], b["c"])
    return b


def write_candles(path_json, path_csv, bars, tfms):
    rows = []
    for b in bars:
        v = b["v"]
        vol = None if (v is None or (isinstance(v, float) and math.isnan(v))) else v
        rows.append({"open": b["o"], "high": b["h"], "low": b["l"], "close": b["c"], "volume": vol,
                     "openTime": b["t"], "closeTime": b["t"] + tfms})
    with open(path_json, "w") as f:
        json.dump(rows, f, separators=(",", ":"))
    if path_csv:
        with open(path_csv, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["datetime", "open", "high", "low", "close", "volume", "open_time_ms"])
            for r in rows:
                w.writerow([iso(r["openTime"]), r["open"], r["high"], r["low"], r["close"],
                            "NaN" if r["volume"] is None else r["volume"], r["openTime"]])


# ------------------------------------------------------------------------------------------------
# Calendars for synthetic bars
# ------------------------------------------------------------------------------------------------

def cme_open(t_utc: dt.datetime, tf_min: int) -> bool:
    """CME Globex equity-index hours: Sun 17:00 CT to Fri 16:00 CT, daily halt 16:00-17:00 CT."""
    a = t_utc.astimezone(CT)
    b = (t_utc + dt.timedelta(minutes=tf_min) - dt.timedelta(seconds=1)).astimezone(CT)
    for x in (a, b):
        wd, hm = x.weekday(), x.hour * 60 + x.minute
        if wd == 5:
            return False
        if wd == 6 and hm < 17 * 60:
            return False
        if wd == 4 and hm >= 16 * 60:
            return False
        if 16 * 60 <= hm < 17 * 60:
            return False
    return True


def fx_open(t_utc: dt.datetime, tf_min: int) -> bool:
    """Spot FX: Sun 17:00 New York to Fri 17:00 New York, continuous."""
    x = t_utc.astimezone(NY)
    wd, hm = x.weekday(), x.hour * 60 + x.minute
    if wd == 5:
        return False
    if wd == 6 and hm < 17 * 60:
        return False
    if wd == 4 and hm >= 17 * 60:
        return False
    return True


def make_times(n, tf_min, start, calendar="cme"):
    """n bar-open times (UTC ms) on the calendar, stepping tf_min minutes in UTC from `start` (naive = UTC)."""
    t = start.replace(tzinfo=UTC)
    step = dt.timedelta(minutes=tf_min)
    out = []
    while len(out) < n:
        if calendar == "24x7" or (calendar == "cme" and cme_open(t, tf_min)) or (calendar == "fx" and fx_open(t, tf_min)):
            out.append(int(t.timestamp() * 1000))
        t += step
    return out


# ------------------------------------------------------------------------------------------------
# Synthetic price engine (log space, sub-steps for realistic high/low)
# ------------------------------------------------------------------------------------------------

class Sim:
    """Sequential log-price simulator. Each bar = `sub` Gaussian sub-steps; optional OU pull and events."""

    def __init__(self, rng, p0, sub=8):
        self.rng, self.x, self.sub = rng, math.log(p0), sub

    def step(self, sigma, drift=0.0, ou=None, gap=0.0, wick_up=0.0, wick_dn=0.0, close_shift=0.0):
        rng, sub = self.rng, self.sub
        self.x += gap
        o = hi = lo = self.x
        for _ in range(sub):
            dx = drift / sub + sigma / math.sqrt(sub) * rng.gauss(0.0, 1.0)
            if ou is not None:
                dx += ou[0] / sub * (ou[1] - self.x)
            self.x += dx
            hi, lo = max(hi, self.x), min(lo, self.x)
        self.x += close_shift
        hi, lo = max(hi, self.x), min(lo, self.x)
        hi += wick_up
        lo -= wick_dn
        return math.exp(o), math.exp(hi), math.exp(lo), math.exp(self.x)


def vol_series(rng, n, base=20000.0, sd=0.45):
    return [float(max(1, round(base * math.exp(sd * rng.gauss(0, 1))))) for _ in range(n)]


def synth(times, ohlc, vols, tick):
    return [fix_ohlc(bar(t, o, h, l, c, v), tick) for t, (o, h, l, c), v in zip(times, ohlc, vols)]


def waypoint_path(rng, waypoints, legs, noise, p_tick):
    """Close path through waypoints: leg i has legs[i] bars from waypoints[i] to waypoints[i+1].
    Returns list of (o, h, l, c) with small wicks of size ~noise. Exact waypoint closes are kept."""
    out = []
    prev = waypoints[0]
    for i in range(len(waypoints) - 1):
        a, b, m = waypoints[i], waypoints[i + 1], legs[i]
        for k in range(1, m + 1):
            target = a + (b - a) * k / m
            c = target if k == m else target + noise * rng.gauss(0, 1)
            o = prev
            h = max(o, c) + abs(noise * 0.6 * rng.gauss(0, 1))
            l = min(o, c) - abs(noise * 0.6 * rng.gauss(0, 1))
            out.append([o, h, l, c])
            prev = c
    return out


# ------------------------------------------------------------------------------------------------
# Real data
# ------------------------------------------------------------------------------------------------

class Real:
    def __init__(self, root):
        self.root = root
        self._cache = {}

    def path(self, sym, tf):
        if sym == "BTC":
            return os.path.join(self.root, "classic_tools", "btc_1h.csv")
        d = os.path.join(self.root, "amt_data", "cme", sym)
        name = {"60": "1h", "1": "1min", "5": "5min"}[tf]
        for f in sorted(os.listdir(d)):
            if f.startswith(f"{sym}_{name}_") and f.endswith(".csv"):
                return os.path.join(d, f)
        raise FileNotFoundError(f"{sym} {tf} not found in {d}")

    def load(self, sym, tf):
        key = (sym, tf)
        if key in self._cache:
            return self._cache[key]
        p = self.path(sym, tf)
        rows = []
        with open(p) as f:
            for r in csv.DictReader(f):
                t = dt.datetime.fromisoformat(r["datetime"].replace(" ", "T"))
                rows.append(bar(ms(t), float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), float(r["volume"])))
        rows.sort(key=lambda b: b["t"])
        ded = []
        for b in rows:  # drop duplicate timestamps, keep last (same rule as the PineTS loader)
            if ded and ded[-1]["t"] == b["t"]:
                ded[-1] = b
            else:
                ded.append(b)
        self._cache[key] = (p, ded)
        return p, ded

    def window(self, sym, tf, start, end):
        p, rows = self.load(sym, tf)
        a, b = ms(dt.datetime.fromisoformat(start)), ms(dt.datetime.fromisoformat(end))
        sel = [dict(x) for x in rows if a <= x["t"] < b]
        return p, sel

    def tail(self, sym, tf, n):
        p, rows = self.load(sym, tf)
        return p, [dict(x) for x in rows[-n:]]


def aggregate_utc(bars, unit):
    """Aggregate to UTC calendar days ('D') or ISO weeks starting Monday 00:00 UTC ('W') (24/7 crypto)."""
    out, cur, key = [], None, None
    for b in bars:
        d = dt.datetime.fromtimestamp(b["t"] / 1000, UTC)
        if unit == "D":
            k = dt.datetime(d.year, d.month, d.day, tzinfo=UTC)
        else:
            k = dt.datetime(d.year, d.month, d.day, tzinfo=UTC) - dt.timedelta(days=d.weekday())
        if k != key:
            if cur:
                out.append(cur)
            key = k
            cur = bar(int(k.timestamp() * 1000), b["o"], b["h"], b["l"], b["c"], b["v"])
        else:
            cur["h"] = max(cur["h"], b["h"])
            cur["l"] = min(cur["l"], b["l"])
            cur["c"] = b["c"]
            cur["v"] = round(cur["v"] + b["v"], 8)
    if cur:
        out.append(cur)
    return out


# ------------------------------------------------------------------------------------------------
# Event detectors (recorded in the manifest so checks can look at the exact bars)
# ------------------------------------------------------------------------------------------------

def idx_at(bars, iso_utc):
    t = ms(dt.datetime.fromisoformat(iso_utc))
    for i, b in enumerate(bars):
        if b["t"] >= t:
            return i
    return None


def bar_step(ts):
    d = sorted(ts[i] - ts[i - 1] for i in range(1, len(ts)))
    return d[len(d) // 2] if d else 0


def session_opens(bars):
    """Bars that follow a time gap longer than 1.5 bar durations (session opens, halts, holes)."""
    ts = [b["t"] for b in bars]
    step = bar_step(ts)
    return [i for i in range(1, len(ts)) if ts[i] - ts[i - 1] > 1.5 * step]


def dst_transitions(bars, zones=(("US", NY), ("EU", LON))):
    """First bar at/after each UTC-offset change of New York / London inside the window."""
    out = {}
    if not bars:
        return out
    t0 = dt.datetime.fromtimestamp(bars[0]["t"] / 1000, UTC)
    t1 = dt.datetime.fromtimestamp(bars[-1]["t"] / 1000, UTC)
    for name, z in zones:
        t = t0.replace(minute=0, second=0, microsecond=0)
        prev = t.astimezone(z).utcoffset()
        while t <= t1:
            t += dt.timedelta(hours=1)
            off = t.astimezone(z).utcoffset()
            if off != prev:
                i = next((k for k, b in enumerate(bars) if b["t"] >= int(t.timestamp() * 1000)), None)
                out.setdefault(f"dst_{name}", []).append(i)
                out.setdefault(f"dst_{name}_utc", []).append(t.strftime("%Y-%m-%dT%H:%M"))
            prev = off
    return out


def gap_stats(bars):
    rng = [b["h"] - b["l"] for b in bars]
    med = st.median(rng) if rng else 0.0
    gaps = [(abs(bars[i]["o"] - bars[i - 1]["c"]), i) for i in range(1, len(bars))]
    return med, gaps


def big_gaps(bars, k_medrange=3.0):
    med, gaps = gap_stats(bars)
    return [i for g, i in gaps if med > 0 and g > k_medrange * med]


def thin_bars(bars, frac=0.01):
    vs = [b["v"] for b in bars if b["v"] is not None and not (isinstance(b["v"], float) and math.isnan(b["v"]))]
    if not vs:
        return []
    med = st.median(vs)
    return [i for i, b in enumerate(bars) if b["v"] is not None and b["v"] <= frac * med]


def max_range_bar(bars):
    return max(range(len(bars)), key=lambda i: bars[i]["h"] - bars[i]["l"]) if bars else None


# ------------------------------------------------------------------------------------------------
# Scenario definitions
# ------------------------------------------------------------------------------------------------
SCEN = []


def scenario(fn):
    SCEN.append(fn)
    return fn


def S(id_, title, spec, purpose, bars, tf, symbol, source, checks=None, events=None, symbol_info=None,
      repaint_cut="auto", seed=None, provenance=None, notes=None, lower=None, ticks=None, warmup=None, tick=None,
      expect=None, group=None):
    return dict(id=id_, title=title, spec=spec, purpose=purpose, bars=bars, tf=tf, symbol=symbol, source=source,
                checks=checks or list(ALL_CHECKS), events=events or {}, symbol_info=symbol_info or {},
                repaint_cut=repaint_cut, seed=seed, provenance=provenance or {}, notes=notes or "", lower=lower,
                ticks=ticks, warmup=warmup, tick=tick, expect=expect or {}, group=group)


SIG = 0.002  # baseline per-hour log volatility of the synthetic NQ-like series (about 40 points at 20,000)
ATRK = 1.25  # empirical ATR / (sigma * price) of the 8-sub-step bar model (measured: about 1.2-1.3)


def nq_base(rng, n, tf=60, start=dt.datetime(2026, 1, 5, 0, 0), calendar="cme"):
    return make_times(n, tf, start, calendar), vol_series(rng, n)


# ---- Group A: volatility and price action -------------------------------------------------------

@scenario
def s01(R):
    rng = random.Random(1301)
    n = 1500
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)
    ohlc = [sim.step(0.00005) for _ in range(n)]
    return S("S01_lowvol_synth", "Very low volatility (ATR about 5 ticks)", ["§21 very low volatility", "∞#4 extremely low ATR"],
             "ATR collapses to a few ticks: equal-level tolerances, ATR-scaled thresholds and z-scores divide by a "
             "tiny number; tick rounding dominates the bar shape.",
             synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1301,
             provenance={"model": "GBM, sigma 0.00005/bar at 20,000, 8 sub-steps, tick 0.25, CME calendar; measured median ATR14 1.25 points = 5 ticks"})


@scenario
def s02(R):
    rng = random.Random(1302)
    n1, n2, n3 = 600, 400, 300
    n = n1 + n2 + n3
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)
    ohlc = [sim.step(SIG) for _ in range(n1)]
    c = q(ohlc[-1][3], 0.25)
    ohlc += [(c, c, c, c)] * n2
    sim.x = math.log(c)
    ohlc += [sim.step(SIG) for _ in range(n3)]
    for i in range(n1, n1 + n2):
        vols[i] = 5.0
    return S("S02_flatline_synth", "Flat line: 400 identical bars (zero range, ATR -> 0)", ["§21 very low volatility", "∞#4 extremely low ATR", "∞#44 flat market", "∞#48 target never reached"],
             "O=H=L=C for 400 bars after a normal series: ATR decays toward zero (division by zero risk), stdev is 0, "
             "every bar is an equal high and an equal low (pivot ties), then volatility returns abruptly.",
             synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1302,
             events={"flat_start": [n1], "flat_end": [n1 + n2]},
             provenance={"model": f"GBM sigma {SIG}/bar; bars {n1}..{n1 + n2 - 1} constant at the last close, volume 5"})


@scenario
def s03(R):
    rng = random.Random(1303)
    n = 1500
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)

    def mult(i):
        return 30.0 if 1000 <= i < 1040 else 10.0 if 500 <= i < 700 else 1.0
    ohlc = [sim.step(SIG * mult(i)) for i in range(n)]
    for i in range(n):
        vols[i] *= mult(i) ** 0.5
        vols[i] = float(round(vols[i]))
    return S("S03_highvol_synth", "Extreme volatility regimes (x10 and x30)", ["§21 extremely high volatility", "∞#5 extremely high ATR", "∞#49 volatility shock"],
             "Volatility jumps to 10x (2%/bar) for 200 bars and 30x (6%/bar) for 40 bars: targets jump far away, "
             "ATR-scaled distances and any projection can leave sane bounds; regime percentiles saturate.",
             synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1303,
             events={"shock10_start": [500], "shock10_end": [700], "shock30_start": [1000], "shock30_end": [1040]},
             provenance={"model": f"GBM sigma {SIG}/bar x1, x10 on bars 500-699, x30 on bars 1000-1039"})


@scenario
def s04(R):
    p, b = R.window("NQ", "60", "2025-03-21T17:00:00", "2025-05-03T00:00:00")
    i = max_range_bar(b)
    return S("S04_highvol_real", "Real extreme volatility: NQ April 2025 tariff shock", ["§21 extremely high volatility", "∞#5 extremely high ATR"],
             "Real NQ 1h through the April 2025 tariff crash and rebound (multi-thousand-point days, Sunday gaps of "
             "-383 and +404 points, 2025-04-09 rally).", b, "60", "NQ", "real",
             events={"max_range_bar": [i], "big_gaps": big_gaps(b), "session_opens": session_opens(b)},
             provenance={"file": p, "window_utc": ["2025-03-21T17:00", "2025-05-03T00:00"], "transform": "none"})


@scenario
def s05(R):
    rng = random.Random(1305)
    n = 1500
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)
    plan = {150: 5, 300: -8, 420: 15, 600: -25, 750: 3, 751: -3, 900: 40, 1050: -12, 1200: 8, 1350: -6}
    ohlc = []
    for i in range(n):
        g = plan.get(i, 0) * SIG * ATRK
        ohlc.append(sim.step(SIG, gap=g))
    return S("S05_gaps_synth", "Sudden price gaps (3 to 40 ATR)", ["§21 sudden price gaps", "∞#6 large gap"],
             "Opening gaps of +5, -8, +15, -25, +3/-3 (gap and fill), +40, -12, +8 and -6 ATR: a gap jumps over "
             "several pools at once, targets can end up behind price, the gap bar dominates ATR.",
             synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1305,
             events={"gap_bars": sorted(plan), "gap_atr": [plan[k] for k in sorted(plan)]},
             provenance={"model": f"GBM sigma {SIG}/bar; open of the listed bars shifted by k*{ATRK}*sigma (log)"})


@scenario
def s06(R):
    rng = random.Random(1306)
    n = 1500
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)
    a = SIG * ATRK
    ev = {200: dict(wick_up=12 * a), 400: dict(wick_dn=12 * a), 600: dict(close_shift=10 * a),
          800: dict(wick_up=10 * a), 801: dict(wick_dn=10 * a), 1000: dict(wick_up=0.05, wick_dn=0.05),
          1200: dict(close_shift=-15 * a), 1201: dict(close_shift=14 * a)}
    ohlc = []
    for i in range(n):
        ohlc.append(sim.step(SIG, **ev.get(i, {})))
        if i in ev:
            vols[i] *= 8
    return S("S06_spikes_synth", "News-like spikes and a bad print", ["§21 news-like spikes", "∞#19 wick-only penetration", "∞#17 fake breakout", "∞#46 sudden reversal",
              "∞#18 genuine breakout", "∞#20 close beyond structure"],
             "Wick-only spikes of 12 ATR up and down (close back inside), a 10-ATR close-through that holds, a "
             "double spike up then down, a bad print (+-5% both wicks, normal close) and a -15/+14 ATR V reversal.",
             synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1306,
             events={"wick_up": [200, 800], "wick_dn": [400, 801], "close_through": [600], "bad_print": [1000], "v_reversal": [1200, 1201]},
             provenance={"model": f"GBM sigma {SIG}/bar with event overrides on the listed bars (ATR unit {ATRK}*sigma)"})


@scenario
def s07(R):
    p, b = R.window("NQ", "1", "2026-03-19T22:00:00", "2026-03-24T21:00:00")
    i = max_range_bar(b)
    return S("S07_spike_real_1m", "Real news spike: NQ 1-minute bar of 490 points", ["§21 news-like spikes", "§21 small timeframe"],
             "Real NQ 1-minute data around 2026-03-23 11:05 UTC, a single 1-minute bar with a 489.75-point range (about 39x "
             "the median 1-minute range of the window, 12.5 points), followed by 270- and 167-point bars; also a -315-point Sunday gap.",
             b, "1", "NQ", "real", events={"max_range_bar": [i], "session_opens": session_opens(b), "big_gaps": big_gaps(b, 8.0)},
             provenance={"file": p, "window_utc": ["2026-03-19T22:00", "2026-03-24T21:00"], "transform": "none"})


@scenario
def s08(R):
    rng = random.Random(1308)
    n = 2500
    times, vols = nq_base(rng, n, tf=15)
    sim = Sim(rng, 20000.0)
    ohlc = [sim.step(0.0012, ou=(0.08, math.log(20000.0))) for _ in range(n)]
    return S("S08_chop_synth", "Sideways chop (mean-reverting, 15-minute)", ["§21 sideways markets", "∞#13 no clear swing structure", "∞#35 sideways market"],
             "Ornstein-Uhlenbeck chop around 20,000 (half-life about 9 bars): structure flips constantly; tests false "
             "BOS/CHoCH, flip-flopping bias/draw direction and repeated signals.",
             synth(times, ohlc, vols, 0.25), "15", "NQ", "synthetic", seed=1308,
             provenance={"model": "OU in log price, theta 0.08/bar toward ln(20000), sigma 0.0012/bar, 15-minute CME calendar"})


@scenario
def s09(R):
    rng = random.Random(1309)
    n = 1500
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)
    ohlc = [sim.step(0.0015, drift=0.0006) for _ in range(n)]
    return S("S09_trend_up_synth", "Strong up-trend", ["§21 strong trends", "∞#34 strong trend", "∞#45 forecast strong trend", "∞#47 target reached early"],
             "Drift +0.06%/bar with sigma 0.15%/bar (+145% over the series): sell-side pools are left far behind, "
             "buy-side targets keep being taken; a target must never sit on the wrong side of price.",
             synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1309,
             provenance={"model": "GBM drift 0.0006/bar, sigma 0.0015/bar"})


@scenario
def s10(R):
    rng = random.Random(1310)
    n = 1500
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)
    ohlc = [sim.step(0.0015, drift=-0.0006) for _ in range(n)]
    return S("S10_trend_down_synth", "Strong down-trend", ["§21 strong trends", "∞#34 strong trend", "∞#47 target reached early"],
             "Mirror of S09 (drift -0.06%/bar).", synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1310,
             provenance={"model": "GBM drift -0.0006/bar, sigma 0.0015/bar"})


def session_blocks(times):
    """Split CME bar times into sessions (a time gap longer than 1.5 bar durations starts a new session)."""
    step = bar_step(times)
    blocks, cur = [], [0]
    for i in range(1, len(times)):
        if times[i] - times[i - 1] > 1.5 * step:
            blocks.append(cur)
            cur = []
        cur.append(i)
    blocks.append(cur)
    return blocks


@scenario
def s11(R):
    rng = random.Random(1311)
    n = 23 * 62
    times, vols = nq_base(rng, n)
    blocks = session_blocks(times)
    px = 20000.0
    a = px * SIG * ATRK
    ohlc = []
    prev_hi, prev_lo = px + 3 * a, px - 3 * a
    kinds = []
    for blk in blocks:
        m = len(blk)
        kind = rng.choice(["V", "A"])
        kinds.append(kind)
        if kind == "V":   # sweep the prior session low, then rally and close near the high
            ext = prev_lo - (0.3 + 0.5 * rng.random()) * a
            end = px + (2.0 + 2.0 * rng.random()) * a
        else:             # sweep the prior session high, then sell off
            ext = prev_hi + (0.3 + 0.5 * rng.random()) * a
            end = px - (2.0 + 2.0 * rng.random()) * a
        k1 = max(2, int(m * (0.35 + 0.2 * rng.random())))
        legs = [k1, m - k1]
        path = waypoint_path(rng, [px, ext, end], legs, 0.25 * a, 0.25)
        ohlc += path
        hs = [x[1] for x in path]
        ls = [x[2] for x in path]
        prev_hi, prev_lo, px = max(hs), min(ls), path[-1][3]
    ohlc = ohlc[:n]
    return S("S11_reversal_days_synth", "Reversal days (V and inverted-V sessions)", ["§21 reversal days", "∞#36 reversal", "∞#26 sweep and reclaim", "∞#46 sudden reversal", "∞#42 signal invalidation"],
             "Every session first sweeps the prior session's low (V) or high (inverted V) by 0.3-0.8 ATR, then reverses "
             "2-4 ATR the other way: sweep-and-reclaim, CHoCH and forecast-direction changes every session.",
             synth(times, [tuple(x) for x in ohlc], vols, 0.25), "60", "NQ", "synthetic", seed=1311,
             events={"session_opens": [b[0] for b in blocks[1:]], "session_kinds": kinds},
             provenance={"model": "waypoint path per CME session: open -> sweep of prior extreme -> reversal close; noise 0.25 ATR"})


@scenario
def s12(R):
    rng = random.Random(1312)
    n = 23 * 50
    times, vols = nq_base(rng, n)
    blocks = session_blocks(times)
    px = 20000.0
    a = px * SIG * ATRK
    ohlc = []
    for blk in blocks:
        m = len(blk)
        o = px + 1.5 * a * (0.8 + 0.4 * rng.random())       # gap up at the session open
        end = o - 1.0 * a * (0.8 + 0.4 * rng.random())       # trend down all session
        mid = o + 0.2 * a
        path = waypoint_path(rng, [o, mid, end], [max(1, m // 6), m - max(1, m // 6)], 0.2 * a, 0.25)
        path[0][0] = o
        path[0][1] = max(path[0][1], o)
        path[0][2] = min(path[0][2], o)
        ohlc += path
        px = path[-1][3]
    ohlc = ohlc[:n]
    return S("S12_conflicting_htf_synth", "Conflicting higher-timeframe structure", ["§21 conflicting higher-timeframe data", "∞#22 contradictory HTF structure", "∞#38 conflicting features"],
             "Each session gaps up about 1.5 ATR and then trends down about 1 ATR: daily closes rise (D structure "
             "bullish) while every 1h/4h leg is bearish. Bias tables, MTF alignment and the draw direction disagree "
             "by construction.", synth(times, [tuple(x) for x in ohlc], vols, 0.25), "60", "NQ", "synthetic", seed=1312,
             events={"session_opens": [b[0] for b in blocks[1:]]},
             provenance={"model": "per session: open gap +1.5 ATR, waypoint path down 1 ATR; net +0.5 ATR/day"})


# ---- Group B: sessions, feeds and data quality --------------------------------------------------

@scenario
def s13(R):
    p, b = R.window("NQ", "60", "2025-11-17T00:00:00", "2026-01-10T00:00:00")
    thin = thin_bars(b, 0.05)
    opens = [0] + session_opens(b) + [len(b)]
    sess = [(opens[k], opens[k + 1]) for k in range(len(opens) - 1)]
    vols = [sum(x["v"] for x in b[a:z]) for a, z in sess]
    medv, medn = st.median(vols), st.median([z - a for a, z in sess])
    short_s = [a for (a, z) in sess if (z - a) < 0.8 * medn]
    low_s = [a for (a, z), v in zip(sess, vols) if v < 0.4 * medv]
    return S("S13_thin_holiday_real", "Thin holiday sessions (Thanksgiving, Christmas, New Year)", ["§21 thin sessions", "∞#11 exchange holiday", "∞#1 low-volume market"],
             "Real NQ 1h through Thanksgiving (2025-11-27: halt after 17:00 UTC), the 2025-11-28 session (only 4 bars in the "
             "data, nothing after 02:00 UTC), the Christmas Eve early close and Christmas, and New Year (no bars from 2025-12-31 21:00 to 2026-01-01 23:00 UTC): "
             "short sessions, missing bars and bar volume down to 409 (6% of the window median 6,718).",
             b, "60", "NQ", "real", events={"thin_bars_vol_le_5pct_median": thin, "short_session_starts": short_s,
                                             "low_volume_session_starts": low_s, "session_opens": session_opens(b)},
             provenance={"file": p, "window_utc": ["2025-11-17T00:00", "2026-01-10T00:00"], "transform": "none"})


@scenario
def s14(R):
    rng = random.Random(1314)
    times = make_times(6000, 1, dt.datetime(2026, 1, 5, 0, 0), "cme")
    keep = []
    px = 20000.0
    bars = []
    for t in times:
        if rng.random() < 0.35:      # no trade in this minute: no bar at all
            continue
        o = px
        r = rng.random()
        if r < 0.6:
            c = o
        else:
            c = o + 0.25 * rng.choice([-1, 1])
        h, l = max(o, c), min(o, c)
        bars.append(fix_ohlc(bar(t, o, h, l, c, float(rng.randint(1, 3))), 0.25))
        px = c
        if len(bars) >= 3000:
            break
    return S("S14_thin_synth_1m", "Thin 1-minute market: one-tick bars and missing minutes", ["§21 thin sessions", "∞#1 low-volume market", "§21 small timeframe"],
             "Synthetic 1-minute tape with 35% of minutes missing (no trade, no bar), 60% of bars O=H=L=C, the rest "
             "one-tick moves, volume 1-3: ATR is about one tick, every bar is an equal high/low candidate.",
             bars, "1", "NQ", "synthetic", seed=1314,
             provenance={"model": "minute grid on the CME calendar; P(no bar)=0.35; P(flat)=0.6 else +-1 tick; volume U{1,3}"})


def nq_tail(R, n=1500):
    return R.tail("NQ", "60", n)


@scenario
def s15(R):
    p, b = nq_tail(R)
    for x in b:
        x["v"] = 0.0
    return S("S15_vol_zero_real", "Missing volume: every bar volume = 0", ["§21 missing volume", "∞#2 missing volume", "§20.1 missing-volume conditions"],
             "Real NQ 1h with the volume column replaced by zeros (some feeds report 0 instead of na): volume "
             "profile, VWAP and relative volume must degrade gracefully, not divide by zero or emit NaN.",
             b, "60", "NQ", "real", provenance={"file": p, "rows": "last 1500", "transform": "volume := 0"})


@scenario
def s16(R):
    p, b = nq_tail(R)
    for x in b:
        x["v"] = float("nan")
    return S("S16_vol_nan_real", "Missing volume: every bar volume = na", ["§21 missing volume", "∞#2 missing volume", "§20.1 missing-volume conditions"],
             "Real NQ 1h with volume = na on every bar (an index or FX symbol without volume).", b, "60", "NQ", "real",
             provenance={"file": p, "rows": "last 1500", "transform": "volume := NaN (JSON null, CSV NaN)"})


@scenario
def s17(R):
    rng = random.Random(1317)
    p, b = nq_tail(R)
    nan_i, zero_i = [], []
    for i, x in enumerate(b):
        if 700 <= i < 800:
            x["v"] = float("nan")
            nan_i.append(i)
            continue
        r = rng.random()
        if r < 0.25:
            x["v"] = float("nan")
            nan_i.append(i)
        elif r < 0.35:
            x["v"] = 0.0
            zero_i.append(i)
    return S("S17_vol_partial_real", "Partially missing volume (random na and zeros, one 100-bar na block)", ["§21 missing volume", "∞#2 missing volume", "∞#39 missing feature"],
             "Real NQ 1h with 25% of bars na, 10% zero and bars 700-799 all na: rolling volume sums and VWAP must "
             "not turn into na forever after one missing bar.", b, "60", "NQ", "real", seed=1317,
             events={"nan_block": [700, 800], "n_nan": [len(nan_i)], "n_zero": [len(zero_i)]},
             provenance={"file": p, "rows": "last 1500", "transform": "volume na on 25% random + bars 700-799; 0 on 10%"})


@scenario
def s18(R):
    p, b = nq_tail(R)
    b[600]["v"] *= 50
    b[601]["v"] = 1.0
    for i in range(900, 920):
        b[i]["v"] *= 10
    return S("S18_vol_spike_real", "Sudden volume spike (x50), a 1-contract bar and a x10 block", ["∞#3 sudden volume spike", "∞#1 low-volume market"],
             "Real NQ 1h; bar 600 volume x50, bar 601 volume 1, bars 900-919 volume x10: relative-volume and "
             "displacement filters must not explode or latch.", b, "60", "NQ", "real",
             events={"vol_x50": [600], "vol_one": [601], "vol_x10_block": [900, 920]},
             provenance={"file": p, "rows": "last 1500", "transform": "volume edits listed in events"})


def vol_control(R, base_id, base_title):
    """Generator 1.2.0: X-VOLINV control (VALIDATION_PLAN §4.1) = the bars of S15-S18 with the original volume."""
    p, b = nq_tail(R)
    sid = base_id.split("_")[0] + "c"
    return S(f"{sid}_vol_control_real", f"Control for {base_id.split('_')[0]}: the same 1,500 NQ 1h bars with the original volume",
             ["X-VOLINV control (VALIDATION_PLAN §4.1); not coverage of any §21 or Part XXI item"],
             f"X-VOLINV control for {base_id} ({base_title}): identical prices, original volume. Every price-only plot of "
             f"{base_id.split('_')[0]} must equal this run's; only volume readouts may differ.", b, "60", "NQ", "real",
             provenance={"file": p, "rows": "last 1500", "transform": "none (original volume)", "control_for": base_id})


@scenario
def s15c(R):
    return vol_control(R, "S15_vol_zero_real", "volume = 0")


@scenario
def s16c(R):
    return vol_control(R, "S16_vol_nan_real", "volume = na")


@scenario
def s17c(R):
    return vol_control(R, "S17_vol_partial_real", "partly missing volume")


@scenario
def s18c(R):
    return vol_control(R, "S18_vol_spike_real", "volume spikes")


def short(R, n):
    p, b = R.window("NQ", "60", "2026-01-05T00:00:00", "2026-02-05T00:00:00")
    return p, b[:n]


@scenario
def s19(R):
    p, b = short(R, 12)
    return S("S19_short_12_real", "Incomplete history: 12 bars", ["§21 incomplete historical data", "∞#55 insufficient warm-up data"],
             "Only 12 bars: shorter than ATR(14), pivot windows and every percentile window.", b, "60", "NQ", "real",
             repaint_cut=3, provenance={"file": p, "rows": "first 12 bars from 2026-01-05", "transform": "none"})


@scenario
def s20(R):
    p, b = short(R, 50)
    return S("S20_short_50_real", "Incomplete history: 50 bars", ["§21 incomplete historical data", "∞#55 insufficient warm-up data"],
             "50 bars: longer than ATR(14), shorter than ATR(100), 200/500-bar regime windows and the ledger warm-up.",
             b, "60", "NQ", "real", repaint_cut=10, provenance={"file": p, "rows": "first 50 bars from 2026-01-05", "transform": "none"})


@scenario
def s21(R):
    p, b = short(R, 150)
    return S("S21_short_150_real", "Incomplete history: 150 bars", ["§21 incomplete historical data", "∞#55 insufficient warm-up data"],
             "150 bars: past the 100-bar windows, short of 200/500-bar windows and of most HTF history.",
             b, "60", "NQ", "real", repaint_cut=30, provenance={"file": p, "rows": "first 150 bars from 2026-01-05", "transform": "none"})


@scenario
def s22(R):
    p, b = R.window("CL", "60", "2025-06-01T00:00:00", "2025-09-15T00:00:00")
    holes = [i for i in range(1, len(b)) if b[i]["t"] - b[i - 1]["t"] > 4 * 86400000]
    return S("S22_data_holes_real", "Incomplete history with internal data holes (CL)", ["§21 incomplete historical data", "§20.1 data-gap conditions", "§21 different asset classes"],
             "Real CL 1h with two vendor data holes (last bar 2025-06-20 18:00 UTC, next 2025-07-13 22:00 UTC: 23 days; "
             "2025-07-31 23:00 -> 2025-08-10 22:00 UTC: 10 days): bar_index keeps counting while weeks of time are missing; time-based logic and "
             "ages measured in bars disagree.", b, "60", "CL", "real",
             events={"data_holes": holes, "big_gaps": big_gaps(b, 5.0)},
             provenance={"file": p, "window_utc": ["2025-06-01", "2025-09-15"], "transform": "none"})


@scenario
def s23(R):
    p, b = R.window("NQ", "60", "2025-05-26T00:00:00", "2025-09-20T00:00:00")
    rolls = [idx_at(b, "2025-06-08T22:00:00"), idx_at(b, "2025-09-01T00:00:00")]
    return S("S23_roll_NQ_real", "Continuous-futures roll gaps (NQ, unadjusted)", ["§21 continuous futures roll gaps", "∞#7 futures rollover"],
             "Real unadjusted NQ1! 1h across the June and September 2025 contract switches (vendor switch bars "
             "2025-06-08 22:00 and 2025-09-01 00:00 UTC, +200-250 point steps that include the weekend gap), each "
             "followed by days of thin back-month bars (volume about 10).", b, "60", "NQ", "real",
             events={"roll_bars": rolls, "roll_steps": [round(b[i]["o"] - b[i - 1]["c"], 2) for i in rolls],
                     "thin_bars": thin_bars(b, 0.01)},
             provenance={"file": p, "window_utc": ["2025-05-26", "2025-09-20"], "transform": "none",
                         "roll_source": "data-derived by R10 in E5 (R10.2) and re-checked here: step at the bar, volume collapse after"})


@scenario
def s24(R):
    p, b = R.window("ES", "60", "2025-04-28T00:00:00", "2025-06-21T00:00:00")
    r = idx_at(b, "2025-05-22T00:00:00")
    return S("S24_roll_ES_midweek_real", "Mid-week contract switch (ES 2025-05-22, +57 points in one hour)", ["§21 continuous futures roll gaps", "∞#7 futures rollover"],
             "The vendor switched ES at Thursday 2025-05-22 00:00 UTC: a +57.25-point step on a one-hour bar with "
             "volume 36, then 16 weekdays of thin back-month data. A roll that is not at a session open.",
             b, "60", "ES", "real", events={"roll_bars": [r], "roll_steps": [round(b[r]["o"] - b[r - 1]["c"], 2)], "thin_bars": thin_bars(b, 0.01)},
             provenance={"file": p, "window_utc": ["2025-04-28", "2025-06-21"], "transform": "none"})


@scenario
def s25(R):
    p, b = R.window("GC", "60", "2025-04-01T00:00:00", "2025-06-16T00:00:00")
    med, _ = gap_stats(b)
    bad = [i for i in range(1, len(b) - 1) if abs(b[i]["o"] - b[i - 1]["c"]) > 8 * med and b[i]["v"] <= 10]
    return S("S25_interleave_real", "Interleaved contract prints (GC back-month bars inside front-month data)", ["§21 continuous futures roll gaps", "§21 news-like spikes", "∞#7 futures rollover", "∞#8 unusual tick size"],
             "Real GC 1h where 143 low-volume bars (volume 1-10, versus thousands normally) open 91-158 points (median 125, "
             "about 12 median 1h ranges of 10.1) away from the prior close, apparently prints of another contract; for 90 of them "
             "the next bar opens back by more than half the step, the rest come in short runs. Indistinguishable from spikes for a naive engine; "
             "creates fake pools, fake sweeps and fake FVGs.",
             b, "60", "GC", "real", events={"interleaved_bars": bad},
             provenance={"file": p, "window_utc": ["2025-04-01", "2025-06-16"], "transform": "none"})


@scenario
def s26(R):
    rng = random.Random(1326)
    n = 2000
    times, vols = nq_base(rng, n)
    blocks = session_blocks(times)
    opens = [blk[0] for blk in blocks[1:]]
    rolls = [min(opens, key=lambda o: abs(o - k)) for k in (500, 1000, 1500)]
    sim = Sim(rng, 20000.0)
    ohlc = []
    for i in range(n):
        ohlc.append(sim.step(SIG, gap=0.015 if i in rolls else 0.0))
    for r in rolls:
        for i in range(r - 48, r):
            vols[i] = float(max(1, round(vols[i] * 0.01)))
    return S("S26_roll_synth", "Synthetic quarterly rolls (+1.5% steps at session opens)", ["§21 continuous futures roll gaps", "∞#7 futures rollover"],
             "Three +1.5% (about 7 ATR) unadjusted roll steps at session opens, each preceded by 48 thin bars "
             "(volume x0.01): pools, FVGs and VWAP anchored before the roll become stale price references.",
             synth(times, ohlc, vols, 0.25), "60", "NQ", "synthetic", seed=1326,
             events={"roll_bars": rolls},
             provenance={"model": f"GBM sigma {SIG}/bar; +0.015 log step at the session open nearest bars 500/1000/1500"})


@scenario
def s27(R):
    p, b = R.window("NQ", "1", "2026-02-01T23:00:00", "2026-02-04T22:00:00")
    return S("S27_overnight_1m_real", "Overnight sessions on 1-minute (NQ, 3 Globex sessions)", ["§21 overnight sessions", "§20.1 session-boundary behavior", "∞#9 overnight session"],
             "Real NQ 1-minute data across three full Globex sessions: Sunday open, Asia, London and New York, and the "
             "daily 16:00-17:00 CT halt. Session levels, killzones and the trading-day boundary (17:00 CT, not "
             "midnight) are exercised.", b, "1", "NQ", "real", events={"session_opens": session_opens(b)},
             provenance={"file": p, "window_utc": ["2026-02-01T23:00", "2026-02-04T22:00"], "transform": "none"})


@scenario
def s28(R):
    p, b = R.tail("GC", "60", 1500)
    return S("S28_overnight_GC_real", "Different asset class and session: gold (COMEX)", ["§21 overnight sessions", "§21 different asset classes", "∞#12 different asset class"],
             "Real GC 1h (session 18:00-17:00 New York, tick 0.1).", b, "60", "GC", "real",
             events={"session_opens": session_opens(b)}, provenance={"file": p, "rows": "last 1500", "transform": "none"})


@scenario
def s29(R):
    p, b = R.tail("CL", "60", 1500)
    return S("S29_overnight_CL_real", "Different asset class and session: crude oil (NYMEX)", ["§21 overnight sessions", "§21 different asset classes", "∞#12 different asset class"],
             "Real CL 1h (tick 0.01; price 58.5-117.6 in this window, median close 66.9).", b, "60", "CL", "real",
             events={"session_opens": session_opens(b)}, provenance={"file": p, "rows": "last 1500", "transform": "none"})


@scenario
def s30(R):
    p, b = R.window("NQ", "60", "2025-10-06T00:00:00", "2025-11-22T00:00:00")
    ev = dst_transitions(b)
    ev["session_opens"] = session_opens(b)
    return S("S30_dst_fall_1h_real", "DST transitions, autumn (EU 2025-10-26, US 2025-11-02)", ["§21 daylight-saving changes", "∞#10 daylight-saving transition"],
             "Real NQ 1h across the EU and US autumn DST changes: the CME session open moves from 22:00 to 23:00 UTC "
             "and, for the week between the two changes, London opens one hour later than usual in New York time (London on "
             "GMT, New York still on EDT: 08:00 London = 04:00 New York). Session windows, killzones and "
             "day boundaries must follow exchange time.", b, "60", "NQ", "real", events=ev,
             provenance={"file": p, "window_utc": ["2025-10-06", "2025-11-22"], "transform": "none"})


@scenario
def s31(R):
    p, b = R.window("NQ", "1", "2026-03-05T23:00:00", "2026-03-10T21:00:00")
    ev = dst_transitions(b)
    ev["session_opens"] = session_opens(b)
    return S("S31_dst_us_spring_1m_real", "DST transition, US spring (2026-03-08) on 1-minute", ["§21 daylight-saving changes", "∞#10 daylight-saving transition", "§21 small timeframe"],
             "Real NQ 1-minute data around the US spring-forward: the Sunday 2026-03-08 session opens at 22:00 UTC "
             "instead of 23:00 UTC.", b, "1", "NQ", "real", events=ev,
             provenance={"file": p, "window_utc": ["2026-03-05T23:00", "2026-03-10T21:00"], "transform": "none"})


@scenario
def s32(R):
    p, b = R.window("ES", "5", "2026-03-02T00:00:00", "2026-04-04T00:00:00")
    ev = dst_transitions(b)
    ev["session_opens"] = session_opens(b)
    return S("S32_dst_spring_5m_real", "DST transitions, spring (US 03-08, EU 03-29) on 5-minute", ["§21 daylight-saving changes", "∞#10 daylight-saving transition"],
             "Real ES 5-minute data across both spring changes and the three weeks in between, when London opens one "
             "hour later than usual in New York time.", b, "5", "ES", "real", events=ev,
             provenance={"file": p, "window_utc": ["2026-03-02", "2026-04-04"], "transform": "none"})


# ---- Group C: tick sizes, asset classes and timeframes ------------------------------------------

def norm_path(n=2000, seed=1333):
    rng = random.Random(seed)
    times = make_times(n, 60, dt.datetime(2026, 1, 5, 0, 0), "cme")
    vols = vol_series(rng, n)
    sim = Sim(rng, 1.0)
    rel = [sim.step(SIG) for _ in range(n)]
    return times, rel, vols


def scaled(rel, scale, tick):
    return [(o * scale, h * scale, l * scale, c * scale) for o, h, l, c in rel]


TRIO_NOTE = ("Same normalised path, sessions, calendar and volume as the other two trio members; only the "
             "price scale and tick differ (NQ preset with mintick/pricescale overridden), so behaviour should be "
             "scale-invariant (C8).")


@scenario
def s33(R):
    times, rel, vols = norm_path()
    return S("S33_tick_fx_scale", "Tick size 0.00001 (FX-like) — trio member", ["§21 different tick sizes", "∞#8 unusual tick size"],
             "Price about 1.085 with tick 0.00001. " + TRIO_NOTE, synth(times, scaled(rel, 1.085, 0.00001), vols, 0.00001), "60", "NQ", "synthetic",
             symbol_info={"mintick": 0.00001, "pricescale": 100000, "minmove": 1}, seed=1333, group="trio", tick=0.00001,
             checks=ALL_CHECKS + ["C8_scale"], provenance={"model": f"normalised GBM sigma {SIG}/bar x 1.085, tick 0.00001"})


@scenario
def s34(R):
    times, rel, vols = norm_path()
    return S("S34_tick_nq_scale", "Tick size 0.25 (NQ) — trio member", ["§21 different tick sizes", "∞#8 unusual tick size"],
             "Price about 20,000 with tick 0.25. " + TRIO_NOTE, synth(times, scaled(rel, 20000.0, 0.25), vols, 0.25), "60", "NQ", "synthetic",
             seed=1333, group="trio", tick=0.25, checks=ALL_CHECKS + ["C8_scale"],
             provenance={"model": f"normalised GBM sigma {SIG}/bar x 20000, tick 0.25"})


@scenario
def s35(R):
    times, rel, vols = norm_path()
    return S("S35_tick_btc_scale", "Tick size 1.0 (BTC-like) — trio member", ["§21 different tick sizes", "∞#8 unusual tick size"],
             "Price about 60,000 with tick 1.0. " + TRIO_NOTE, synth(times, scaled(rel, 60000.0, 1.0), vols, 1.0), "60", "NQ", "synthetic",
             symbol_info={"mintick": 1.0, "pricescale": 1, "minmove": 1}, seed=1333, group="trio", tick=1.0,
             checks=ALL_CHECKS + ["C8_scale"], provenance={"model": f"normalised GBM sigma {SIG}/bar x 60000, tick 1.0"})


@scenario
def s36(R):
    rng = random.Random(1336)
    n = 1500
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 100.0)
    ohlc = [sim.step(0.003) for _ in range(n)]
    return S("S36_tick_coarse_synth", "Huge tick relative to volatility (ATR about 1 tick)", ["§21 different tick sizes", "∞#8 unusual tick size"],
             "Price about 100 with tick 0.5 and sigma 0.3%/bar, so most bars move 0 or 1 tick: highs and lows repeat "
             "exactly, FVGs are 0 or 1 tick wide, ATR is quantised.", synth(times, ohlc, vols, 0.5), "60", "NQ", "synthetic",
             symbol_info={"mintick": 0.5, "pricescale": 2, "minmove": 1}, seed=1336, tick=0.5,
             provenance={"model": "GBM sigma 0.003/bar at 100, tick 0.5"})


@scenario
def s37(R):
    rng = random.Random(1337)
    n = 2000
    times = make_times(n, 60, dt.datetime(2026, 1, 4, 22, 0), "fx")
    sim = Sim(rng, 1.08500)
    ohlc = [sim.step(0.0008) for _ in range(n)]
    vols = [float(rng.randint(200, 4000)) for _ in range(n)]
    return S("S37_fx_synth", "Different asset class: spot FX (EURUSD-like, tick volume)", ["§21 different asset classes", "§21 different tick sizes", "∞#12 different asset class"],
             "EURUSD-like 1h with the FX preset (session 17:00-17:00 New York, tick 0.00001, tick volume).",
             synth(times, ohlc, vols, 0.00001), "60", "EURUSD", "synthetic", seed=1337, tick=0.00001,
             provenance={"model": "GBM sigma 0.0008/bar at 1.085, FX calendar Sun 17:00 - Fri 17:00 NY, tick 0.00001"})


@scenario
def s38(R):
    p, b = R.tail("BTC", "60", 3000)
    return S("S38_btc_1h_real", "Different asset class: crypto 24/7 (BTC 1h)", ["§21 different asset classes", "∞#12 different asset class"],
             "Real BTCUSDT 1h (24x7, no sessions, weekends trade).", b, "60", "BTC", "real",
             provenance={"file": p, "rows": "last 3000", "transform": "none"})


@scenario
def s39(R):
    p, rows = R.load("BTC", "60")
    w = aggregate_utc(rows, "W")
    lo = [dict(x) for x in rows if x["t"] >= w[0]["t"]]
    return S("S39_tf_weekly_btc", "Very large timeframe: weekly (BTC 2016-2025)", ["§21 extremely large chart timeframes", "∞#59 timeframe change"],
             "BTC weekly bars (ISO weeks, Monday 00:00 UTC). Every requested lower timeframe (D/240/60) is below the "
             "chart and must be clamped; daily-boundary logic fires on every bar.", w, "W", "BTC", "real",
             lower=[{"tf": "60", "bars": lo}], provenance={"file": p, "transform": "aggregate 1h -> ISO week (UTC)"},
             notes="A lower-timeframe native series (60) is shipped for request.security_lower_tf.")


@scenario
def s40(R):
    p, rows = R.load("BTC", "60")
    d = aggregate_utc(rows, "D")
    lo = [dict(x) for x in rows if x["t"] >= d[0]["t"]]
    return S("S40_tf_daily_btc", "Large timeframe: daily (BTC 2016-2025)", ["§21 extremely large chart timeframes"],
             "BTC daily bars (UTC days). A 1-day chart requests D/240/60 contexts below the chart.", d, "D", "BTC", "real",
             lower=[{"tf": "60", "bars": lo}], provenance={"file": p, "transform": "aggregate 1h -> UTC day"},
             notes="A lower-timeframe native series (60) is shipped for request.security_lower_tf.")


@scenario
def s41(R):
    p, b = R.window("NQ", "1", "2026-02-08T23:00:00", "2026-02-13T00:00:00")
    return S("S41_tf_1m_real", "Very small timeframe: 1-minute (ordinary week)", ["§21 extremely small chart timeframes"],
             "Real NQ 1-minute data from an ordinary week (no DST, roll or holiday): the HTF contexts (D/240/60) are "
             "aggregated from 1-minute bars.", b, "1", "NQ", "real", events={"session_opens": session_opens(b)},
             provenance={"file": p, "window_utc": ["2026-02-08T23:00", "2026-02-13T00:00"], "transform": "none"})


# ---- Group D: structure stress (deterministic constructions) ------------------------------------

@scenario
def s42(R):
    rng = random.Random(1342)
    n = 1500
    times, vols = nq_base(rng, n)
    top, bot, tick = 101.00, 100.00, 0.01
    wps, legs = [100.50], []
    tops, bots = 0, 0
    while sum(legs) < n:
        nxt = top if (len(wps) % 2 == 1) else bot
        wps.append(nxt)
        legs.append(rng.randint(18, 40))
    path = waypoint_path(rng, wps, legs, 0.08, tick)[:n]
    piv_hi, piv_lo, k = [], [], 0
    for li, m in enumerate(legs):
        k += m
        if k - 1 < n:
            (piv_hi if wps[li + 1] == top else piv_lo).append(k - 1)
    for x in path:   # clamp: nothing trades beyond the two prices, so every swing extreme is exactly equal
        x[1] = min(x[1], top)
        x[2] = max(x[2], bot)
        x[0] = min(max(x[0], bot), top)
        x[3] = min(max(x[3], bot), top)
    for i in piv_hi:
        path[i][1] = top
    for i in piv_lo:
        path[i][2] = bot
    return S("S42_pivot_repeat_synth", "Repeated pivot formation at exactly the same price", ["§21 repeated pivot formation", "∞#14 repeated equal highs", "∞#15 repeated equal lows", "∞#16 repeated pivot changes", "∞#32 cluster duplication",
              "∞#23 pool formation"],
             f"A range in which {len(piv_hi)} swing highs print at exactly 101.00 and {len(piv_lo)} swing lows at exactly "
             "100.00 (nothing trades beyond): equal-high counters, cluster merging and pool de-duplication must not "
             "create duplicate pools or unbounded counters.", synth(times, [tuple(x) for x in path], vols, tick), "60", "NQ", "synthetic",
             symbol_info={"mintick": 0.01, "pricescale": 100, "minmove": 1}, seed=1342, tick=tick,
             events={"pivot_high_bars": piv_hi, "pivot_low_bars": piv_lo, "level_high": [top], "level_low": [bot]},
             provenance={"model": "waypoint legs alternating 101.00/100.00, legs 18-40 bars, noise 0.08, clamped to [100, 101]"})


def sweep_repeat_bars(seed=1343):
    rng = random.Random(seed)
    n = 1500
    times, vols = nq_base(rng, n)
    L, tick = 20000.0, 0.25
    a = L * SIG * ATRK
    wps, legs, sweeps = [L - 6 * a], [], []
    for k in range(12):
        wps.append(L - 0.4 * a)                        # approach just below the level
        legs.append(rng.randint(30, 50))
        wps.append(L - (3 + 6 * rng.random()) * a)     # pull back
        legs.append(rng.randint(30, 50))
    wps += [L + 0.5 * a, L + 12 * a]
    legs += [40, n]
    path = waypoint_path(rng, wps, legs, 0.15 * a, tick)[:n]
    k = 0
    for li in range(0, 24, 2):
        k += legs[li]
        i = k - 1
        overshoot = rng.randint(1, 4) * tick
        path[i][1] = L + overshoot                      # wick through the level by 1-4 ticks
        path[i][3] = min(path[i][3], L - 2 * tick)      # close back below
        sweeps.append(i)
        k += legs[li + 1]
    accept = k + legs[24] - 1
    sweep_set = set(sweeps)
    for idx in range(accept):                            # nothing else trades through the level before acceptance
        x = path[idx]
        x[0] = min(x[0], L - tick)
        x[3] = min(x[3], L - 2 * tick) if idx in sweep_set else min(x[3], L - tick)
        if idx not in sweep_set:
            x[1] = min(x[1], L - tick)
        x[2] = min(x[2], x[0], x[3])
    return times, path, vols, sweeps, accept, L, tick


@scenario
def s43(R):
    times, path, vols, sweeps, accept, L, tick = sweep_repeat_bars()
    # 1.2.0: title, spec tags, purpose and notes corrected (E13 R10.2); data unchanged. The repeated-sweep tests moved to S43b.
    return S("S43_sweep_repeat_synth", "Twelve wicks to 20,000.00 with no level there, then acceptance (parity only; see S43b)",
             ["∞#23 pool formation", "∞#18 genuine breakout", "∞#20 close beyond structure",
              "parity only for ∞#24/25/27/41 and §21 repeated liquidity sweeps (E13 R10.2; see S43b)"],
             "Twelve wicks 1-4 ticks above 20,000.00 that close back below, then a close above and a trend away. "
             "NOT repeated sweeps of one pre-existing level (E13 R10.2): no bar trades at 20,000.00 before the first wick "
             "(highest high 19,985.75), the first wick sets the high at 20,001.00 and the other 11 are lower or equal "
             "highs. Kept byte-identical for SUT-P/SUT-R parity and the E13 v2 record; S43b is the planted-level version.",
             synth(times, [tuple(x) for x in path], vols, tick), "60", "NQ", "synthetic", seed=1343,
             events={"sweep_bars": sweeps, "acceptance_bar": [accept], "level": [L]},
             provenance={"model": "waypoint path; the listed bars' highs set to L + 1..4 ticks with closes below; all other highs capped below L until acceptance"},
             notes="E13 R10.2: 'sweep_bars' are wick bars, not sweeps of a level at 'level'; use S43b for ∞#24/25/27/41.")


def planted_sweep_bars(seed=1443):
    """S43b construction (generator 1.2.0; E13 R10.2 fix, VALIDATION_PLAN DEV-23): a buy-side pool planted at exactly
    L = 20,000.00 before the first wick (3 equal highs, each a strict pivot), then 12 wicks 1-4 ticks above L that close
    back below, then acceptance (closes above L that hold). Every property the scenario claims is asserted here.

    A preamble of at least 1,000 bars ranging 200-500 points below L comes first, so the pool, the sweeps and the
    acceptance all fall after APEX's warm-up (bar 513, and the volatility-regime warm-up of about 615-960 CME 1h bars;
    ARCH E0, VALIDATION_PLAN AI-V2), where markers and alerts are live. Pullbacks between touches and wicks are 80-110
    points; with atrE = max(ATR, ATR200) and ATR200 about 15-17 points here (MATH §1), price stays within 10·atrE of L,
    inside APEX's registry re-entry and 15·atrE ejection radius (ARCH §4.2 E6), so the pool keeps one key. Wick overshoots are non-increasing (the first is 4 ticks),
    so after the first wick no bar makes a new high before acceptance: the 11 later wicks re-trade the already swept
    level L and touch or stay below earlier wick highs (equality is not a trade-through).
    Returns (times, bars, vols, ev); bars are tick-quantised."""
    rng = random.Random(seed)
    n = 2600
    times, vols = nq_base(rng, n)
    L, tick = 20000.0, 0.25
    a = L * SIG * ATRK                                   # about one ATR (50 points)
    n_touch, n_wick, hold, pre_min = 3, 12, 14, 1000     # hold: closes above L required from the acceptance bar on
    wps, legs, ends = [L - 7 * a], [], []
    while sum(legs) < pre_min:                           # preamble: a range 200-500 points below L, no structure near L
        wps.append(L - (4 + 2 * rng.random()) * a if len(wps) % 2 else L - (8 + 2 * rng.random()) * a)
        legs.append(rng.randint(25, 40))
        ends.append(None)
    wps.append(L - 6 * a)
    legs.append(rng.randint(25, 40))
    ends.append(None)
    pre_end = sum(legs)
    for kind in ["touch"] * n_touch + ["wick"] * n_wick:
        wps.append(L - 0.4 * a)                          # approach: ends just below L (the event bar is the leg's last bar)
        legs.append(rng.randint(25, 40))
        ends.append(kind)
        wps.append(L - (1.6 + 0.6 * rng.random()) * a)   # pull back 80-110 points (a = 50 points)
        legs.append(rng.randint(25, 40))
        ends.append(None)
    wps += [L + 1.5 * a, L + 12 * a]                      # acceptance leg, then a trend away to the last bar
    legs += [30, n - sum(legs) - 30]
    assert legs[-1] >= 200, legs
    path = waypoint_path(rng, wps, legs, 0.15 * a, tick)
    assert len(path) == n
    idx, k = {"touch": [], "wick": []}, 0
    for kind, m in zip(ends, legs):
        k += m
        if kind:
            idx[kind].append(k - 1)
    touches, wicks = idx["touch"], idx["wick"]
    over = [4] + sorted((rng.randint(1, 4) for _ in range(n_wick - 1)), reverse=True)
    acc = next(i for i in range(wicks[-1] + 1, n) if path[i][3] > L)   # first close above L after the last wick
    planted = set(touches) | set(wicks)
    n_capped = sum(1 for i in range(acc) if i not in planted and path[i][1] > L - tick)
    for i in range(acc):                                 # before acceptance only the planted bars reach L
        x = path[i]
        x[0] = min(x[0], L - tick)
        x[3] = min(x[3], L - 2 * tick) if i in planted else min(x[3], L - tick)
        if i not in planted:
            x[1] = min(x[1], L - tick)
    for i in touches:
        path[i][1] = L                                   # equal highs at exactly L: the planted pool
    for i, o in zip(wicks, over):
        path[i][1] = L + o * tick                        # wick 1-4 ticks above L, close back below
    for i in range(acc, acc + hold):                     # acceptance holds: no close back at or below L for `hold` bars
        path[i][3] = max(path[i][3], L + 2 * tick)
        if i + 1 < n:
            path[i + 1][0] = path[i][3]
    for x in path:
        x[1] = max(x[1], x[0], x[3])
        x[2] = min(x[2], x[0], x[3])
    bars = synth(times, [tuple(x) for x in path], vols, tick)

    # ---- assertions: the construction is what S43b claims (DEV-23 "asserted in the generator") ----------------------
    H = [b["h"] for b in bars]
    C = [b["c"] for b in bars]
    assert touches[0] >= pre_end >= pre_min and max(H[:pre_end]) <= L - 2 * a, "preamble well below L, pool after warm-up"
    assert max(H[:wicks[0]]) == L, "the planted pool is the highest high before the first wick"
    assert [i for i in range(wicks[0]) if H[i] == L] == touches, "only the planted touches print at exactly L"
    strength = []
    for t in touches:
        s = 0
        while t - s - 1 >= 0 and t + s + 1 < n and H[t - s - 1] < L and H[t + s + 1] < L:
            s += 1
        strength.append(s)
    assert min(strength) >= 10, ("each touch is a strict pivot high of strength >= 10", strength)
    assert L - min(b["l"] for b in bars[touches[0]:acc]) <= 2.6 * a, "from the first touch to acceptance price stays within 130 points of L"
    for w, o in zip(wicks, over):
        assert H[w] == L + o * tick and C[w] < L and bars[w]["o"] < L, ("wick above L, open and close below", w)
    assert all(H[w] <= max(H[:w]) for w in wicks[1:]), "no later wick makes a new high (non-increasing overshoots)"
    assert all(H[i] < L and C[i] < L for i in range(wicks[0], acc) if i not in planted), "only wick bars reach L before acceptance"
    assert all(C[i] > L for i in range(acc, acc + hold)), "acceptance: closes above L hold for `hold` bars"
    wick_top = max(H[w] for w in wicks)
    takeout = next(i for i in range(wicks[-1] + 1, n) if H[i] > wick_top)
    assert takeout >= acc, "the wick-high pool is first traded through on or after the acceptance bar"
    # information for the expected-event notes: untaken 3/3 pivot highs BELOW L that each wick also trades through
    # (other, lower pools; a sweep event on a wick bar may legitimately belong to one of them)
    def piv3(j):
        return 3 <= j < n - 3 and all(H[j] >= H[j + d] for d in (-3, -2, -1, 1, 2, 3))
    taken, minor = set(), []
    for w in wicks:
        ph = [j for j in range(w - 3) if piv3(j) and j not in taken and H[j] < L and all(H[m] <= H[j] for m in range(j + 1, w))]
        taken.update(ph)
        minor.append(len(ph))
    ev = {"level": [L], "preamble_end_bar": [pre_end], "pool_touch_bars": touches, "touch_pivot_strength": strength,
          "first_trade_through_bar": [wicks[0]], "sweep_bars": wicks, "retrade_bars": wicks[1:],
          "wick_overshoot_ticks": over, "acceptance_bar": [acc], "acceptance_third_close_bar": [acc + 2],
          "acceptance_hold_bars": [hold], "wick_high_pool_takeout_bar": [takeout],
          "minor_pivot_takeouts_3x3": minor, "min_close_after_acceptance": [min(C[acc:])],
          "n_bars_capped_below_L": [n_capped], "max_distance_below_L_after_first_touch": [L - min(b["l"] for b in bars[touches[0]:acc])]}
    return times, bars, vols, ev


@scenario
def s43b(R):
    times, bars, vols, ev = planted_sweep_bars()
    return S("S43b_planted_sweep_synth", "A pre-existing level swept repeatedly, then acceptance (planted pool at 20,000.00)",
             ["§21 repeated liquidity sweeps", "∞#23 pool formation", "∞#24 repeated pool interaction", "∞#25 sweep",
              "∞#27 acceptance beyond pool", "∞#41 duplicate signal", "∞#18 genuine breakout", "∞#20 close beyond structure"],
             f"After a {ev['preamble_end_bar'][0]}-bar range 200-500 points lower (so everything below falls after APEX's warm-up), "
             f"three equal highs at exactly 20,000.00 (strict pivots of strength >= {min(ev['touch_pivot_strength'])}) form a "
             "buy-side pool; it is the highest high before the first wick. Pullbacks stay within 130 points of it (under 10 "
             "atrE, so the pool keeps one key). Twelve wicks then trade 1-4 ticks above it and "
             "close back below (overshoots non-increasing, so no wick makes a new high), and finally closes above 20,000.00 "
             "hold (acceptance). Tests one sweep event for the pool (the first wick), no re-entry of the dead level on the 11 "
             "re-trades, and the swept -> accepted -> consumed lifecycle.",
             bars, "60", "NQ", "synthetic", seed=1443, events=ev,
             provenance={"model": "planted_sweep_bars(): waypoint path (a >= 1,000-bar preamble 200-500 points below L first); touch bars' highs set to L, wick bars' highs to "
                                  "L + 4,..,1 ticks (non-increasing) with closes below; every other high capped below L until "
                                  "the first close above L, whose next 13 closes are held above L; all claims asserted"})


@scenario
def s44(R):
    rng = random.Random(1344)
    n = 1500
    times, vols = nq_base(rng, n)
    px0 = 20000.0
    a = px0 * SIG * ATRK
    bars, px = [], px0
    while len(bars) < n:
        d = 1 if px < px0 - 2 * a else -1 if px > px0 + 2 * a else rng.choice([-1, 1])
        for _ in range(3):                        # three-bar displacement leg -> FVG
            o = px
            c = o + d * (1.5 + rng.random()) * a
            h = max(o, c) + 0.1 * a * rng.random()
            l = min(o, c) - 0.1 * a * rng.random()
            bars.append((o, h, l, c))
            px = c
        for _ in range(rng.randint(1, 3)):         # small pause bars
            o = px
            c = o + 0.3 * a * rng.gauss(0, 1)
            bars.append((o, max(o, c) + 0.2 * a * rng.random(), min(o, c) - 0.2 * a * rng.random(), c))
            px = c
    bars = bars[:n]
    return S("S44_overlap_zones_synth", "Overlapping zones: stacked bull and bear FVGs in one band", ["§21 overlapping zones", "∞#21 multiple overlapping ranges", "∞#31 multiple competing targets", "∞#32 cluster duplication",
              "∞#52 conflicting target ranking"],
             "Three-bar displacement legs of 1.5-2.5 ATR alternate up and down inside a +-2 ATR band: dozens of "
             "bullish and bearish FVGs/OBs overlap at the same prices. Tests zone merging, competing-target ties "
             "and object limits.", synth(times, bars, vols, 0.25), "60", "NQ", "synthetic", seed=1344,
             provenance={"model": "alternating 3-bar displacement legs (1.5-2.5 ATR each bar) with 1-3 pause bars, mean-reverting band"})


@scenario
def s45(R):
    p, b = R.tail("NQ", "1", 20000)
    return S("S45_long_real_1m_20k", "Long series: 20,000 real 1-minute bars", ["§21 many objects on chart", "∞#53 maximum drawing objects", "∞#54 maximum practical historical window"],
             "The last 20,000 NQ 1-minute bars (late March to mid April 2026, including the 387-point 2026-04-07 bar): "
             "object lifecycle, array caps, calculation windows and run time on a long history.",
             b, "1", "NQ", "real", repaint_cut=None, events={"session_opens": session_opens(b)},
             provenance={"file": p, "rows": "last 20000", "transform": "none"},
             notes="Repaint prefix test skipped by default (cost); the 5,000-bar calculation window of v2 makes it reload-dependent by design.")


@scenario
def s46(R):
    rng = random.Random(1346)
    n = 20000
    times = make_times(n, 5, dt.datetime(2025, 6, 2, 0, 0), "cme")
    vols = vol_series(rng, n, base=3000)
    sim = Sim(rng, 20000.0, sub=4)
    ohlc = []
    i = 0
    while i < n:
        d = rng.choice([-1, 1])
        m = rng.randint(3, 12)
        for _ in range(m):
            if i >= n:
                break
            ohlc.append(sim.step(0.0012, drift=d * 0.0012))
            i += 1
    return S("S46_long_synth_20k_objects", "Long series built to maximise objects (20,000 5-minute bars)", ["§21 many objects on chart", "∞#53 maximum drawing objects"],
             "Micro-trend legs of 3-12 bars with drift equal to sigma alternate direction at random: a pivot and an "
             "FVG every few bars. Pushes every pool, FVG and drawing collection to its cap.",
             synth(times, ohlc, vols, 0.25), "5", "NQ", "synthetic", seed=1346, repaint_cut=None,
             provenance={"model": "GBM sigma 0.0012/bar, drift +-0.0012 switching every 3-12 bars, 5-minute CME calendar"},
             notes="Repaint prefix test skipped by default (cost).")


# ---- Group E: real-time replay ------------------------------------------------------------------

def tick_path(b, n_ticks, rng):
    """Partial states of one bar: the close walks open -> first extreme -> second extreme -> final close; high/low
    are the running extremes; volume accumulates. Final state == the bar."""
    o, h, l, c, v = b["o"], b["h"], b["l"], b["c"], b["v"]
    first, second = (l, h) if c >= o else (h, l)
    k1 = max(1, n_ticks // 3)
    k2 = max(k1 + 1, (2 * n_ticks) // 3)
    closes = []
    for k in range(1, n_ticks + 1):
        if k <= k1:
            x = o + (first - o) * k / k1
        elif k <= k2:
            x = first + (second - first) * (k - k1) / (k2 - k1)
        else:
            x = second + (c - second) * (k - k2) / (n_ticks - k2)
        closes.append(x)
    closes[-1] = c
    out, hi, lo = [], o, o
    for k, x in enumerate(closes, 1):
        hi, lo = max(hi, x), min(lo, x)
        out.append({"o": o, "h": hi, "l": lo, "c": x, "v": (v * k / n_ticks) if v is not None else None})
    out[-1].update(h=h, l=l, c=c, v=v)
    return out


@scenario
def s47(R):
    rng = random.Random(1347)
    p, b = R.window("NQ", "60", "2026-01-05T00:00:00", "2026-03-01T00:00:00")
    b = b[:806]
    replay, n_ticks = 6, 8
    ticks = []
    tick = 0.25
    for j, i in enumerate(range(len(b) - replay, len(b))):
        for k, s in enumerate(tick_path(b[i], n_ticks, rng)):
            s2 = {kk: (q(vv, tick) if kk in "ohlc" else vv) for kk, vv in s.items()}
            ticks.append({"bar": i, "seq": k, "final": k == n_ticks - 1, **s2, "t": b[i]["t"]})
    return S("S47_realtime_replay_real", "Real-time updates: last 6 bars replayed tick by tick", ["§21 real-time candle updates", "∞#56 realtime updates", "∞#57 Bar Replay", "§19.1 repainting prevention"],
             "Real NQ 1h (806 bars); each of the last 6 bars is re-run 8 times with a growing high/low and a changing "
             "close (open -> first extreme -> second extreme -> close), all earlier bars confirmed. Checks live vs "
             "historical parity and that confirmed-only alerts never fire on unconfirmed ticks.",
             b, "60", "NQ", "real", seed=1347, repaint_cut=None, ticks=ticks,
             checks=ALL_CHECKS + ["C7_realtime"], events={"replayed_bars": list(range(len(b) - replay, len(b))), "ticks_per_bar": [n_ticks]},
             provenance={"file": p, "rows": "first 806 bars from 2026-01-05", "transform": "tick states generated by tick_path()"})


@scenario
def s48(R):
    times, path, vols, sweeps, accept, L, tick = sweep_repeat_bars()
    n = sweeps[9] + 1        # stop at the 10th sweep bar: the replayed last bar crosses the level back and forth
    bars = synth(times[:n], [tuple(x) for x in path[:n]], vols[:n], tick)
    last = bars[-1]
    o = last["o"]
    seq = [L - 2 * tick, L + 1 * tick, L - 1 * tick, L + 2 * tick, L - 1 * tick, L + 1 * tick, L - 3 * tick, last["c"]]
    ticks, hi, lo = [], o, o
    for k, cpx in enumerate(seq):
        hi, lo = max(hi, cpx), min(lo, cpx)
        st_ = {"o": o, "h": hi, "l": lo, "c": cpx, "v": round(last["v"] * (k + 1) / len(seq))}
        if k == len(seq) - 1:
            st_.update(h=max(last["h"], hi), l=min(last["l"], lo))
        ticks.append({"bar": n - 1, "seq": k, "final": k == len(seq) - 1, **{kk: (q(vv, tick) if kk in "ohlc" else vv) for kk, vv in st_.items()}, "t": last["t"]})
    bars[-1]["h"], bars[-1]["l"] = ticks[-1]["h"], ticks[-1]["l"]
    # 1.2.0: title, spec tags and purpose corrected (E13 R10.2); data unchanged. The sweep-level tests moved to S48b.
    return S("S48_realtime_cross_synth", "Real-time updates: the close crosses 20,000.00 back and forth (no level there; see S48b)",
             ["§21 real-time candle updates", "∞#56 realtime updates", "§19.1 repainting prevention", "∞#43 delayed confirmation",
              "parity only for ∞#25 and ∞#40 (E13 R10.2; see S48b)"],
             "The S43 construction cut at its 10th wick bar (bar 770); that last bar is replayed with closes alternating "
             "1-3 ticks either side of 20,000.00. Close-dependent live values flicker; confirmed signals must not. "
             "20,000.00 is NOT a level here (the high is 20,001.00; E13 R10.2), so no sweep-level crossing is exercised; "
             "S48b is the planted-level version.",
             bars, "60", "NQ", "synthetic", seed=1343, repaint_cut=None, ticks=ticks, checks=ALL_CHECKS + ["C7_realtime"],
             events={"replayed_bars": [n - 1], "level": [L], "sweep_bars": sweeps[:10]},
             provenance={"model": "S43 bars [0, 10th sweep]; final bar tick closes listed in tick_path order"},
             notes="E13 R10.2: 'level' is not a level in these bars; use S48b for ∞#25/∞#40.")


@scenario
def s48b(R):
    times, full, vols, ev = planted_sweep_bars()
    L, tick = ev["level"][0], 0.25
    w = ev["first_trade_through_bar"][0]
    n = w + 1                # cut at the FIRST wick: the pool at L is still live when the replayed bar starts
    bars = [dict(b) for b in full[:n]]
    last = bars[-1]
    o = last["o"]
    # running closes: below, EXACTLY L (equality is not a trade-through), back below, then 1-3 ticks either side
    seq = [L - 2 * tick, L, L - 1 * tick, L + 1 * tick, L - 1 * tick, L + 2 * tick, L - 3 * tick, last["c"]]
    ticks, hi, lo = [], o, o
    for k, cpx in enumerate(seq):
        hi, lo = max(hi, cpx), min(lo, cpx)
        st_ = {"o": o, "h": hi, "l": lo, "c": cpx, "v": round(last["v"] * (k + 1) / len(seq))}
        if k == len(seq) - 1:
            st_.update(h=last["h"], l=min(last["l"], lo), v=last["v"])
        ticks.append({"bar": n - 1, "seq": k, "final": k == len(seq) - 1, **{kk: (q(vv, tick) if kk in "ohlc" else vv) for kk, vv in st_.items()}, "t": last["t"]})
    # assertions: S48b is S43b truncated (bar for bar), and the tick path is what the purpose claims
    assert bars == full[:n] and (ticks[-1]["h"], ticks[-1]["l"]) == (last["h"], last["l"]), "S48b = S43b[:first wick + 1]"
    assert all(t["h"] <= L for t in ticks[:3]) and ticks[1]["h"] == L and ticks[3]["h"] == L + tick, "equality tick, then first cross"
    assert max(t["h"] for t in ticks[:-1]) < last["h"] == L + ev["wick_overshoot_ticks"][0] * tick and last["c"] < L
    return S("S48b_realtime_planted_cross_synth", "Real-time updates: the first sweep of a planted level, replayed tick by tick",
             ["§21 real-time candle updates", "∞#56 realtime updates", "∞#25 sweep", "§19.1 repainting prevention",
              "∞#40 threshold boundary", "∞#43 delayed confirmation"],
             "S43b cut at its first wick, the first trade-through of the planted pool at 20,000.00 (3 equal highs, live until "
             "this bar). The last bar is replayed with running closes 1 tick below, exactly at 20,000.00 (equality: not a "
             "trade-through), back below, then 1-3 ticks either side; it confirms as a 4-tick wick that closes below. The "
             "provisional sweep tag may appear only live; the confirmed sweep event and alert fire once, at the close.",
             bars, "60", "NQ", "synthetic", seed=1443, repaint_cut=None, ticks=ticks, checks=ALL_CHECKS + ["C7_realtime"],
             events={"replayed_bars": [n - 1], "level": [L], "pool_touch_bars": ev["pool_touch_bars"], "sweep_bars": [w],
                     "equality_tick_seq": [1], "first_cross_tick_seq": [3]},
             provenance={"model": "S43b bars [0, first wick]; final bar ticks are the running closes listed in the code"})


# ---- Group F: lifecycle and forecast constructions (APEX ∞ Part XXI tests with no data case above) -------

def fvg_fill_events(bars, i_c, bot, top):
    """For a bullish FVG [bot, top] completed on bar i_c, measured on the final bars: the first later bar whose low
    enters the gap (touch = partial mitigation) and the first later close below its bottom (full mitigation)."""
    touch = full = None
    for k in range(i_c + 1, len(bars)):
        if touch is None and bars[k]["l"] < top:
            touch = k
        if bars[k]["c"] < bot:
            full = k
            break
    return touch, full


@scenario
def s49(R):
    rng = random.Random(1349)
    n = 1500
    times, vols = nq_base(rng, n)
    tick = 0.25
    a = 20000.0 * SIG * ATRK                     # about 50 points
    rows, plan = [], []
    px = [20000.0]

    def leg(to, m, noise=0.12):
        path = waypoint_path(rng, [px[0], to], [m], noise * a, tick)
        rows.extend(path)
        px[0] = path[-1][3]

    def bull_fvg(kind):
        o = px[0]                                 # A: small bar; B: 3.2 ATR displacement; C: gap above A's high
        A = [o, o + 0.3 * a, o - 0.1 * a, o + 0.2 * a]
        B = [A[3], A[3] + 3.4 * a, A[3] - 0.05 * a, A[3] + 3.2 * a]
        top = A[1] + 1.0 * a
        C = [B[3], B[3] + 0.4 * a, top, B[3] + 0.3 * a]
        rows.extend([A, B, C])
        px[0] = C[3]
        plan.append((kind, len(rows) - 1))
        return A[1], top

    for _ in range(10):                            # block 1: partial mitigation (close back inside the gap, then up)
        bot, top = bull_fvg("partial")
        leg(px[0] + 1.5 * a, 10)
        leg(top - 0.5 * (top - bot), 10)
        leg(px[0] + 4.0 * a, 15)
    leg(px[0] + 20.0 * a, 60)                      # lift block 2 above every block-1 gap
    for _ in range(10):                            # block 2: full mitigation (close below the gap bottom)
        bot, top = bull_fvg("full")
        leg(px[0] + 1.5 * a, 10)
        leg(bot - 1.0 * a, 14)
        leg(px[0] - 1.0 * a, 10)
    leg(px[0] + 3.0 * a, 20)
    never_from = len(rows)
    for _ in range(4):                             # block 3: gaps never revisited (expiration / aging)
        bull_fvg("never")
        leg(px[0] + 2.0 * a, 12)
    leg(px[0] + 15.0 * a, n - len(rows))
    rows = rows[:n]
    bars = synth(times, [tuple(x) for x in rows], vols, tick)
    # block 3: nothing trades back into a 'never' gap (lows clamped one tick above its top)
    for kind, i_c in plan:
        if kind != "never":
            continue
        top = bars[i_c]["l"]
        for k in range(i_c + 1, n):
            b = bars[k]
            if b["l"] < top + tick:
                b["l"] = top + tick
                b["o"], b["c"] = max(b["o"], b["l"]), max(b["c"], b["l"])
                b["h"] = max(b["h"], b["o"], b["c"])
    ev = {"fvg_bars": [], "fvg_type": [], "fvg_bottom": [], "fvg_top": [], "first_touch_bar": [], "full_fill_bar": []}
    for kind, i_c in plan:
        bot, top = bars[i_c - 2]["h"], bars[i_c]["l"]
        assert top > bot, ("S49 gap", i_c, bot, top)
        touch, full = fvg_fill_events(bars, i_c, bot, top)
        if kind == "never":
            assert touch is None and full is None, ("S49 never-gap revisited", i_c, touch, full)
        for k_, v_ in (("fvg_bars", i_c), ("fvg_type", kind), ("fvg_bottom", bot), ("fvg_top", top),
                       ("first_touch_bar", touch), ("full_fill_bar", full)):
            ev[k_].append(v_)
    ev["never_block_start"] = [never_from]
    return S("S49_fvg_mitigation_synth", "FVG lifecycle: partial mitigation, full mitigation, never revisited",
             ["∞#23 pool formation", "∞#28 partial mitigation", "∞#29 full mitigation", "∞#30 expiration",
              "∞#33 target disappearing incorrectly"],
             "24 bullish FVGs of about one displacement ATR, built from an explicit three-bar pattern: 10 are traded back into "
             "and closed inside (partial mitigation), 10 are closed through (full mitigation), 4 are never revisited during "
             "the last ~600 bars (aging/expiry). Fill events are measured on the final bars and listed per gap.",
             bars, "60", "NQ", "synthetic", seed=1349, tick=tick, events=ev,
             provenance={"model": "waypoint legs (noise 0.12 ATR) around explicit A/B/C FVG triplets; block-3 lows clamped "
                                  "one tick above each 'never' gap; fill bars measured on the quantised bars"})


@scenario
def s50(R):
    rng = random.Random(1350)
    n1, n2, n3, n4 = 400, 300, 200, 300
    n = n1 + n2 + n3 + n4
    times, vols = nq_base(rng, n)
    sim = Sim(rng, 20000.0)
    ohlc, anchor = [], None
    for i in range(n):
        if i < n1:
            ohlc.append(sim.step(0.0015, drift=0.0008))
        elif i < n1 + n2:
            ohlc.append(sim.step(0.0015, drift=0.0008 * (1.0 - (i - n1) / n2)))
        elif i < n1 + n2 + n3:
            if anchor is None:
                anchor = sim.x
            ohlc.append(sim.step(0.0012, ou=(0.08, anchor)))
        else:
            ohlc.append(sim.step(0.0015, drift=-0.0008))
    bars = synth(times, ohlc, vols, 0.25)
    st_ = bars[n1 + n2: n1 + n2 + n3]
    return S("S50_trend_exhaustion_synth", "Trend exhaustion: trend, decaying drift, stall, reversal",
             ["§21 strong trends", "∞#37 trend exhaustion", "∞#34 strong trend", "∞#45 forecast strong trend",
              "∞#42 signal invalidation", "∞#47 target reached early", "∞#48 target never reached"],
             "400 bars of strong up-trend (drift +0.08%/bar, sigma 0.15%), 300 bars whose drift decays linearly to zero, "
             "a 200-bar mean-reverting stall, then 300 bars of down-trend: buy-side targets are taken quickly in the trend, "
             "those above the stall high are never reached, and the direction must weaken, go neutral and flip.",
             bars, "60", "NQ", "synthetic", seed=1350,
             events={"phase_starts": [0, n1, n1 + n2, n1 + n2 + n3], "phases": ["trend", "decay", "stall", "reversal"],
                     "stall_high": [max(b["h"] for b in st_)], "stall_low": [min(b["l"] for b in st_)]},
             provenance={"model": "GBM sigma 0.0015 drift +0.0008 (400), drift decaying to 0 (300), OU theta 0.08 sigma 0.0012 "
                                  "around the stall start (200), drift -0.0008 (300)"})


# ------------------------------------------------------------------------------------------------
# Expected behaviour per scenario (written before any APEX run; DOL v2 results are the "before" picture).
# Every scenario is judged by its listed generic checks C1-C9. The statements below say what each scenario is
# built to provoke and which check catches it; "[inspect]" marks expectations no automatic check enforces yet
# (e13_baseline_analysis.py measures several of them for the baseline).
# ------------------------------------------------------------------------------------------------
EXPECT = {
    "S01": ["ATR of a few ticks gives no na/Inf from ATR-scaled thresholds or z-scores [C2]",
            "targets stay within 50 ATR of the close [C4d]",
            "equal-level tolerance does not collapse to zero so that every bar is an equal high/low [inspect: pool count]"],
    "S02": ["no na/Inf while O=H=L=C for 400 bars (stdev 0, ATR -> 0) [C2b]",
            "ties do not create pivots, FVGs, sweeps or alerts during bars 600-999 [inspect: alerts in the flat block]",
            "no alert storm when volatility returns at bar 1000 [C3c]"],
    "S03": ["targets and drawings stay inside the 500-bar range +- 10 ATR [C5] and within 50 ATR of the close [C4d]",
            "regime percentiles saturate but stay in range [C2c]", "no alert storm in the x30 block 1000-1039 [C3c]"],
    "S04": ["as S03 on real data; the Sunday gaps do not leave a target on the wrong side or still active after being traded through [C4b, C4c]"],
    "S05": ["a target jumped over by a gap is not still active on the next bar [C4c] and never on the wrong side [C4b]",
            "pools taken by the gap are swept once, not re-alerted [C3b]"],
    "S06": ["wick-only spikes (200, 400, 800, 801) are sweeps, the close-through at 600 is acceptance [inspect]",
            "the bad print at 1000 does not leave a target beyond 50 ATR [C4d] or an out-of-bounds drawing [C5]",
            "at most one sweep alert per spike [C3a, C3b]"],
    "S07": ["the 490-point minute (bar 2165) gives no target beyond 50 ATR [C4d] and no drawing out of bounds [C5]"],
    "S08": ["no direction or target flip-flop: no alert on >= 4 of 5 bars [C3c], no A->B->A target re-announcement within 10 bars [C3b]",
            "few signals in a trendless market [inspect: signal count]"],
    "S09": ["targets never on the wrong side of a strongly trending close [C4b]; projection in bounds [C5]"],
    "S10": ["mirror of S09 [C4b, C5]"],
    "S11": ["one sweep alert at each session's sweep of the prior extreme [C3a]; the sweep bar is not repainted [C6]"],
    "S12": ["daily structure up, every intraday leg down: the engine reports the conflict (neutral/low confidence) rather than "
            "flip-flopping [C3c; inspect: bias table]", "HTF values do not repaint [C6]"],
    "S13": ["short and missing holiday sessions cause no error [C1] and no na in always-defined plots [C2a]"],
    "S14": ["with ATR about one tick, thresholds stay >= one tick; no storm of new targets or iFVGs [C3c]"],
    "S15": ["volume features degrade to 'unavailable', not na-propagation or divide-by-zero [C2]",
            "price-only outputs (targets, structure) equal S16 bar for bar [inspect: volume-sensitivity table]"],
    "S16": ["as S15 [C2; inspect: equal to S15]"],
    "S17": ["rolling volume sums and VWAP recover after the na block 700-799 [inspect]; no na in always-defined plots [C2a]"],
    "S18": ["relative-volume filters do not latch after the x50 bar 600 or the x10 block 900-919 [inspect]; values finite [C2b]"],
    "S15c": ["X-VOLINV control: S15's price-only plots equal this run's bar for bar [inspect: X-VOLINV]; no error [C1]"],
    "S16c": ["X-VOLINV control for S16 (as S15c) [inspect: X-VOLINV]"],
    "S17c": ["X-VOLINV control for S17 (as S15c) [inspect: X-VOLINV]"],
    "S18c": ["X-VOLINV control for S18 (as S15c) [inspect: X-VOLINV]"],
    "S19": ["fewer bars than any window: no error [C1]; values needing more history are na or flagged, not 0 [inspect]"],
    "S20": ["as S19 [C1, C2a after warm-up]"],
    "S21": ["as S19 [C1, C2a]"],
    "S22": ["two vendor holes (23 and 10 days): no error [C1]; ages in bars and in time disagree; pre-hole levels are not fresh [inspect]"],
    "S23": ["pools and FVGs from before an unadjusted roll step are 200+ points away after it: no target beyond 50 ATR [C4d], "
            "no stale target still active after price traded through it [C4c]; the roll bar is not a sweep/displacement signal [inspect]"],
    "S24": ["as S23 for a mid-week switch that is not at a session open [C4c, C4d]"],
    "S25": ["back-month prints (interleaved_bars) create no persistent pool or target 10+ median ranges away [C4d; inspect]"],
    "S26": ["as S23 on synthetic +1.5% steps [C4c, C4d, C5]"],
    "S27": ["session levels and the 17:00 CT trading-day boundary (not midnight) are correct [inspect; dst_check.py D2 for S30-S32]"],
    "S28": ["runs on the COMEX session and 0.1 tick [C1, C2]"],
    "S29": ["runs on the NYMEX session and 0.01 tick [C1, C2]"],
    "S30": ["killzones and day/week boundaries follow exchange-local time across both transitions (dst_check.py D1-D3: zero offset errors)"],
    "S31": ["as S30 for the US spring change on 1-minute bars"],
    "S32": ["as S30 for both spring changes on 5-minute bars"],
    "S33": ["scale invariance with S34/S35: alert Jaccard >= 0.80 and target-side agreement >= 90% [C8]"],
    "S34": ["as S33 [C8]"],
    "S35": ["as S33 [C8]"],
    "S36": ["tick-quantised ATR and 0-1 tick FVGs: no zero-width zones, no explosion of equal-level pools [inspect], no storm [C3c]"],
    "S37": ["FX session and tick volume: no error or na [C1, C2]"],
    "S38": ["24/7 series without session halts: session-based levels still defined, daily boundary at 00:00 UTC [inspect]"],
    "S39": ["contexts below the chart timeframe (D/240/60 on W) are clamped or disabled, never silently wrong [inspect]; no error [C1]"],
    "S40": ["as S39 on a daily chart [C1; inspect]"],
    "S41": ["HTF contexts built from 1-minute bars; run time reported [C9]; repaint compared inside the calculation window [C6]"],
    "S42": ["27 equal highs at 101.00 and 27 equal lows at 100.00 merge into one pool each, not 27 [inspect: _p pool]",
            "no re-announcement of the same price [C3b]"],
    "S43": ["parity only (E13 R10.2): 20,000.00 is not a pre-existing level, so the 12 wick bars are not repeated sweeps of one "
            "level and no per-wick sweep count is expected; SUT-P and SUT-R must agree bar for bar [X-PAR, X-LIFE]",
            "after acceptance (bar 1021) 20,000.00 is no longer an active buy-side target [C4c]"],
    "S43b": ["the planted pool (3 equal highs at exactly 20,000.00, events.pool_touch_bars) exists before the first wick and is "
             "the highest high there [generator assertion]; it is a buy-side target or pool while untraded [inspect: X-LIFE]",
             "exactly one sweep event for the pool at 20,000.00, on events.first_trade_through_bar; none for that key on the 11 "
             "events.retrade_bars, which trade 1-4 ticks above the dead level and close back below (dead-keys ring) [inspect: X-EVT, X-LIFE]",
             "no retrade bar makes a new high, so no pool at or above 20,000.00 is traded through before acceptance; a sweep event "
             "on a wick bar can only belong to a lower pool (count per wick in events.minor_pivot_takeouts_3x3) [inspect]",
             "acceptance: closes above 20,000.00 from events.acceptance_bar for 14 bars (3 closes, then no close back within "
             "M = 11): swept -> accepted -> consumed, never a failed breakout; 20,000.00 is not an active target afterwards [inspect: X-LIFE; C4c]",
             "one marker per (side, key0); 20,000.00 is not re-announced [C3b; X-RARE]"],
    "S44": ["overlapping FVGs are merged or capped: drawing counts <= caps [C5]; tied targets do not flip each bar [C3c]"],
    "S45": ["drawing counts <= 500 per type [C5]; no error [C1]; run time reported [C9]"],
    "S46": ["as S45 with every collection pushed to its cap [C5, C1, C9]"],
    "S47": ["after replay, confirmed values equal the historical run [C7a]; no confirmed-only event or once-per-bar-close alert "
            "on an unconfirmed tick [C7b]; live flicker counted [C7c]"],
    "S48": ["as S47 [C7a, C7b]; parity only for the level clauses (E13 R10.2): the replayed closes cross 20,000.00, which is not "
            "a level here, so no sweep-level crossing is exercised"],
    "S48b": ["as S47 [C7a, C7b]; the replayed bar is the first trade-through of the planted pool at 20,000.00",
             "tick seq 1 (high exactly 20,000.00) is not a trade-through: no sweep tag on it [inspect; ∞#40]",
             "the provisional sweep tag may appear only on unconfirmed ticks from seq 3 on (labelled live); the confirmed sweep "
             "event and alert for the pool fire once, at the bar close, and equal the S43b history [C7b; ∞#25]"],
    "S49": ["a gap target that price trades into (first_touch_bar) is not still the same active target on the next bar [C4c]",
            "a fully mitigated gap (close below its bottom, full_fill_bar) is never an active target afterwards [inspect]",
            "the 4 never-revisited gaps are kept or expired by a documented aging rule, never silently re-ranked as fresh [inspect]",
            "no gap target disappears before it is touched, swept or explicitly expired [inspect: target changes without a touch]"],
    "S50": ["buy-side targets are taken quickly in the trend; those above the stall high are never reached; no target on the "
            "wrong side [C4b] or still active after being traded through [C4c]",
            "direction weakens in the decay, goes neutral in the stall and flips in the reversal without flip-flopping "
            "[C3c; inspect: Draw Direction D by phase]", "projection and drawings stay in bounds through the regime change [C5]"],
}

# ------------------------------------------------------------------------------------------------
# Driver
# ------------------------------------------------------------------------------------------------

def auto_cut(n):
    if n > 7000:
        return None
    return max(10, int(round(0.1 * n)))


def default_warmup(tf):
    return 50


def split_15m(bars):
    """Four 15-minute bars for each hourly bar (DEV-102). R7 asks for 30-minute intrabars on a 1h chart (15 with OR15), and the
    hourly scenarios have no finer source of their own. The four bars have the hour's open, high, low, close and volume and
    use no other price: the extreme against the bar's direction is in the first half hour, the other one in the second."""
    out = []
    for b in bars:
        o, h, l, c, v = b["o"], b["h"], b["l"], b["c"], b["v"]
        half = v if v is None or (isinstance(v, float) and math.isnan(v)) else v / 2
        zero = half if half is None or half != half else 0.0
        up = c >= o
        rows = [(o, o, l, o, half) if up else (o, h, o, o, half), (o, o, o, o, zero),
                (o, h, o, c, half) if up else (o, o, l, c, half), (c, c, c, c, zero)]
        out += [{"t": b["t"] + k * 900_000, "o": x[0], "h": x[1], "l": x[2], "c": x[3], "v": x[4]} for k, x in enumerate(rows)]
    return out


def write_scenario(sc, out):
    bars = sc.pop("bars")
    tf = sc["tf"]
    tfm = tf_ms(tf)
    jpath, cpath = os.path.join(out, sc["id"] + ".json"), os.path.join(out, sc["id"] + ".csv")
    write_candles(jpath, cpath, bars, tfm)
    sc["n_bars"] = len(bars)
    sc["files"] = {"json": os.path.basename(jpath), "csv": os.path.basename(cpath)}
    sc["sha256"] = {"json": sha256(jpath), "csv": sha256(cpath)}
    sc["time_range_utc"] = [iso(bars[0]["t"]), iso(bars[-1]["t"])] if bars else None
    if sc["repaint_cut"] == "auto":
        sc["repaint_cut"] = auto_cut(len(bars))
    if sc["repaint_cut"] is not None and "C6_repaint" not in sc["checks"]:
        sc["checks"] = sc["checks"] + ["C6_repaint"]
    if sc["warmup"] is None:
        sc["warmup"] = default_warmup(tf)
    sc["expect"] = EXPECT.get(sc["id"].split("_")[0], [])   # 1.2.0: was id[:3], which maps S43b to S43
    nv = sum(1 for b in bars if b["v"] is None or (isinstance(b["v"], float) and math.isnan(b["v"])))
    sc["stats"] = {
        "n_volume_na": nv,
        "n_zero_range": sum(1 for b in bars if b["h"] == b["l"]),
        "median_range": st.median([b["h"] - b["l"] for b in bars]) if bars else None,
        "price_min": min(b["l"] for b in bars) if bars else None,
        "price_max": max(b["h"] for b in bars) if bars else None,
    }
    if sc["tf"] == "60" and not sc.get("lower"):
        sc["lower"] = [{"tf": "15", "bars": split_15m(bars)}]
        sc["provenance"] = dict(sc["provenance"], lower="split_15m: made from the hourly bars, not market data")
    if sc.get("lower"):
        files = []
        for lw in sc["lower"]:
            lp = os.path.join(out, f"{sc['id']}.lower{lw['tf']}.json")
            write_candles(lp, None, lw["bars"], tf_ms(lw["tf"]))
            files.append({"tf": lw["tf"], "json": os.path.basename(lp), "sha256": sha256(lp), "n_bars": len(lw["bars"])})
        sc["lower"] = files
    if sc.get("ticks"):
        ticks = sc.pop("ticks")
        tj, tc = os.path.join(out, sc["id"] + ".ticks.json"), os.path.join(out, sc["id"] + ".ticks.csv")
        rows = [{"bar": t["bar"], "seq": t["seq"], "final": t["final"], "open": t["o"], "high": t["h"], "low": t["l"],
                 "close": t["c"], "volume": t["v"], "openTime": t["t"], "closeTime": t["t"] + tfm} for t in ticks]
        with open(tj, "w") as f:
            json.dump(rows, f, separators=(",", ":"))
        with open(tc, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["bar", "seq", "final", "datetime", "open", "high", "low", "close", "volume", "open_time_ms"])
            for r in rows:
                w.writerow([r["bar"], r["seq"], int(r["final"]), iso(r["openTime"]), r["open"], r["high"], r["low"], r["close"], r["volume"], r["openTime"]])
        # sanity: the final tick of each replayed bar must equal the bar itself
        byb = {b_i: bars[b_i] for b_i in {r["bar"] for r in rows}}
        for r in rows:
            if r["final"]:
                b = byb[r["bar"]]
                assert (r["open"], r["high"], r["low"], r["close"]) == (b["o"], b["h"], b["l"], b["c"]), (sc["id"], r, b)
        sc["ticks"] = {"json": os.path.basename(tj), "csv": os.path.basename(tc), "n": len(rows), "sha256": sha256(tj)}
    # OHLC sanity on every bar
    for i, b in enumerate(bars):
        assert b["l"] <= min(b["o"], b["c"]) and b["h"] >= max(b["o"], b["c"]), (sc["id"], i, b)
        if i:
            assert b["t"] > bars[i - 1]["t"], (sc["id"], i)
    return sc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default=DEFAULT_DATA)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--only", default=None, help="comma-separated scenario id prefixes (e.g. S01,S47)")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    R = Real(a.data_root)
    only = [s.strip() for s in a.only.split(",")] if a.only else None
    man_path = os.path.join(a.out, "manifest.json")
    old = {}
    if only and os.path.exists(man_path):
        with open(man_path) as f:
            old = {s["id"]: s for s in json.load(f)["scenarios"]}
    scen = []
    for fn in SCEN:
        sc = fn(R)
        if a.list:
            print(f"{sc['id']:32s} {sc['tf']:>3s} {sc['symbol']:7s} {sc['source']:9s} {len(sc['bars']):6d}  {sc['title']}")
            continue
        if only and not any(sc["id"].startswith(o) for o in only):
            continue
        scen.append(write_scenario(sc, a.out))
        print(f"wrote {sc['id']:32s} n={sc['n_bars']:6d} tf={sc['tf']:>3s} {sc['symbol']}", flush=True)
    if a.list:
        return
    old.update({s["id"]: s for s in scen})
    order = [fn.__name__ for fn in SCEN]
    allsc = sorted(old.values(), key=lambda s: s["id"])
    man = {
        "suite": "APEX red-team stress suite (E13)",
        "generator": "apex/validation/stress/make_stress.py",
        "generator_version": GENERATOR_VERSION,
        "generated_utc": dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data_root": a.data_root,
        "conventions": {
            "time": "epoch ms UTC, bar open time; closeTime = openTime + timeframe",
            "volume_missing": "JSON null / CSV NaN",
            "symbol": "key of SYMBOL_PRESETS in apex/validation/pine/run_pinets.mjs, then symbol_info overrides",
            "tf": "Pine timeframe string ('1', '5', '15', '60', 'D', 'W')",
        },
        "checks": CHECKS,
        "scenarios": allsc,
    }
    tmp = man_path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(man, f, indent=1)
    os.replace(tmp, man_path)   # atomic: a runner reading the manifest never sees a half-written file
    print(f"manifest: {man_path} ({len(allsc)} scenarios)")


if __name__ == "__main__":
    main()
