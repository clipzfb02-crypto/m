"""apexdata: the APEX data lab (loader, standardiser and quality checks).

Public API (import from Phase 6 code):
    load(symbol, tf, source=None, flags=False, clean=False, adjust=None, tz=None, start=None, end=None,
         allow_excluded=False, drop_thin=False)  -> pandas.DataFrame
         tf: 1m 5m 15m 1h 4h 1D (what exists: meta(id)['files']); '1h_vendor' = an EXCLUDED vendor 1h file,
         loadable only with allow_excluded=True. adjust='panama' back-adjusts confirmed contract switches.
    meta(symbol)                 -> dict  (tick size, point value, asset class, session template, timezone,
                                          roll table 'rolls' + 'roll_candidates', QC, excluded windows, files)
    datasets(kind=None)          -> list of dataset ids
    catalog()                    -> the parsed data_catalog.json
    resample(df, tf, session)    -> session-aware OHLCV resampling (bar-open timestamps)
    session_frame(time_ms, session) -> trading day / session-relative minute / segment / UTC offset
    load_aux(name)               -> auxiliary non-OHLCV series (AUX_NAMES: funding, COT, volatility indices)
    analyze_rolls(), cross_checks() -> the post-build analyses written to data/qc/analysis.json

Standardised files: apex/validation/data/<ID>_<tf>.csv.gz with columns
    time   UTC epoch milliseconds of the bar OPEN (1D bars: the nominal session open, as Pine's `time`)
    open, high, low, close, volume   (volume is NaN where the source has none)
Quality flags live in data/qc/<ID>_<tf>.flags.csv.gz (time, flags bitmask; only non-zero rows) and full QC
detail in data/qc/<ID>.qc.json. data/ is git-ignored: never commit data.

CLI (run with the scratchpad venv; -I keeps the downloaded files from shadowing modules):
    python -I apexdata.py build [--only ES,NQ,...] [--raw DIR] [--out DIR]
    python -I apexdata.py catalog          (post-build analyses + data_catalog.json, no rebuild)
    python -I apexdata.py summary
    python -I apexdata.py selftest

Honesty notes. Contract specifications (tick size, point value) and nominal session templates below come from
general knowledge of CME / exchange conventions and were NOT re-read from exchange pages in the session that
wrote this file; the tick grid and the session templates ARE checked against the data at build time (see the
`tick_check` and `template_check` QC blocks). Point values are unverified until checked against CME pages.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import hashlib
import json
import math
import os
import sys
import time as _time
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
VALID = os.path.dirname(HERE)
DATA = os.environ.get("APEX_DATA", os.path.join(VALID, "data"))
RAW = os.environ.get("APEX_RAW", os.path.join(DATA, "raw"))
CATALOG_PATH = os.path.join(VALID, "data_catalog.json")
TFS = ["1m", "5m", "15m", "1h", "4h", "1D"]
TF_MIN = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1D": 1440}
MS = 60_000

# ----------------------------------------------------------------------------------------------------------
# Quality flag bits (sidecar files). A bar can carry several.
# ----------------------------------------------------------------------------------------------------------
F_OHLC_BAD = 1          # high < max(open, close), low > min(open, close) or high < low (kept, not repaired)
F_OFF_CONTRACT = 2      # print from another contract month interleaved into the series (in-out or low-volume run)
F_LEVEL_SHIFT = 4       # bar opens with a persistent jump: roll stitch or genuine gap (see roll table)
F_GAP_BEFORE = 8        # data hole before this bar: template-open time missing beyond the threshold
F_THIN_DAY = 16         # trading day volume < 15% of the trailing 20-day median, or < 15% of the whole-file median
F_ZERO_VOL = 32         # volume == 0 (on Bitstamp: a filled flat candle, i.e. no trade or outage)
F_OUT_OF_TEMPLATE = 64  # bar outside the nominal session template
F_EXCLUDED = 128        # inside a declared excluded window (see the dataset's excluded_windows)
F_STALE = 256           # tiny-range bar followed by a large gap (E2 guard v2 'stale')
F_PARTIAL = 512         # derived bar built from < 50% of the source bars a typical bar of the file has
FLAG_NAMES = {F_OHLC_BAD: "ohlc_bad", F_OFF_CONTRACT: "off_contract", F_LEVEL_SHIFT: "level_shift",
              F_GAP_BEFORE: "gap_before", F_THIN_DAY: "thin_day", F_ZERO_VOL: "zero_vol",
              F_OUT_OF_TEMPLATE: "out_of_template", F_EXCLUDED: "excluded", F_STALE: "stale",
              F_PARTIAL: "partial"}
# clean=True drops bars carrying any of these:
CLEAN_DROP = F_OFF_CONTRACT | F_EXCLUDED | F_STALE

# Pre-declared decision rule (written before any GC result was looked at in this build): a vendor 1h file whose
# off-contract bars exceed 1% of bars is excluded and the 1h/4h/1D files are rebuilt from the cleaned 1m file.
EXCLUDE_VENDOR_1H_OFFCONTRACT_SHARE = 0.01

# POST-HOC exclusions (R10 2026-12-04). NOT pre-declared rules: each was added after a red-team check found residual
# contamination that clean=True does not remove. load() sets the 'excluded' bit (128) on these bars of the listed
# timeframes (so clean=True drops them) and write_catalog() lists them with post_hoc=True. Label any result that
# depends on them as post hoc.
POST_HOC_EXCLUDED = {
    "M2K": [{"from": "2026-03-08T22:00:00Z", "to": "2026-03-13T20:59:00Z", "tfs": ["1m", "5m", "15m"],
             "reason": "R10 post hoc: the vendor 1m series alternates between the H26 and M26 contracts in blocks of "
                       "1-5 hours with normal volume (the off-contract detector catches only the thin blocks); the "
                       "clean M2K - RTY 1m offset steps by +/-14.5..17 points 19 times between 2026-03-09 13:08 and "
                       "03-13 20:36 UTC while RTY stays on H26. The vendor 1h file (M2K 1h/4h/1D) is on M26 "
                       "throughout and is not affected."}],
}

# Roll tables that failed an R10 check (2026-12-04). load(adjust='panama') issues a warning for these. Entries:
# root -> list of (timeframes it applies to, or None for all, text). Roots with complete quarterly tables in the
# vendor-1h span that passed the sibling / reference checks: ES, NQ, MES, MNQ, MYM (MYM, and NQ/MNQ in December
# and March, carry 'jump minus beta x ES' sizes: RMS error 0.07% of price, max 0.12%, on 8 switches whose size is
# known from a reference).
PANAMA_CAVEATS = {
    "M2K": [(None, "the September 2025 switch (about 2025-08-31 22:00 UTC, about +20 points) is missing: the thin "
                   "Sunday-session bars after it are flagged off-contract, which hid the jump from the scan, while "
                   "the M2K/ES close ratio shows no step across 2025-09-01 although ES switched. Panama-adjusted "
                   "M2K 1h/4h/1D before 2025-09 are therefore about 0.85% too low.")],
    "YM": [(None, "the 2026-03-15 size (378.5) rests on one opening print: the same-bar sibling MYM gives 295.3 "
                  "and medians of the first 15-60 one-minute closes give 295-307 for both, so YM levels adjusted "
                  "across 2026-03-15 may be about 80 points (0.17%) too high."),
           (("1h_vendor",), "the 2025 entries are wrong: two September events (09-04, 09-09) and no June event, "
                            "while the raw YM - MYM offset shows YM switched with MYM on 2025-06-08/09 and "
                            "2025-08-31/09-01.")],
    "RTY": [(("1h_vendor",), "the June and September 2025 switches are missing (only December 2025 is found).")],
    "GC": [(("1h_vendor",), "the 36 'confirmed_in_excluded_file' entries are toggles between interleaved contract "
                            "months (12.9% off-contract bars), not rolls: a panama series built from them is "
                            "meaningless. Use clean=True without adjust, or the 1m-built GC files."),
           (None, "the 1m file's own G26 -> J26 switch (about 2026-01-20 19:59 UTC, about +34.9) is not in the "
                  "roll table, so the first ~5.5 hours of GC 1m stay on the old contract.")],
    "SI": [(None, "incomplete: one confirmed switch (2025-08-21) in 13 months, while silver rolls about five "
                  "times a year; SIL's 2025-06-22 switch has no SI counterpart although the SI - SIL offset shows "
                  "no step there.")],
    "SIL": [(None, "incomplete: two confirmed switches in 13 months; silver rolls about five times a year.")],
    "CL": [(None, "one confirmed switch (2026-02-01, volume evidence only; the size includes the genuine weekend "
                  "gap) and no matching MCL / QM switch, although the clean CL - MCL 1m offset has no step: one of "
                  "the tables is wrong. Monthly CL rolls are mostly below the detection threshold.")],
}

# ----------------------------------------------------------------------------------------------------------
# Session templates. segments are (start, end) local wall-clock times; start >= end means the segment starts
# on the previous calendar day. Trading day (tday) = the date on which the session ENDS (Pine time_tradingday).
# ----------------------------------------------------------------------------------------------------------
SESSIONS = {
    "CME_GLOBEX": dict(tz="America/New_York", segments=[("18:00", "17:00")], weekdays=[0, 1, 2, 3, 4],
                       desc="CME Globex 23h: Sun-Fri 18:00-17:00 New York (17:00-16:00 Chicago), daily halt "
                            "17:00-18:00 NY. Equity index, metals, energy, FX, rates, crypto. (A 24/7 CME crypto "
                            "schedule is not seen in these data: MBT/MET have 0 out-of-template bars to 2026-03-27; "
                            "its launch date is unverified.)"),
    "CME_GRAINS": dict(tz="America/Chicago", segments=[("19:00", "07:45"), ("08:30", "13:20")],
                       weekdays=[0, 1, 2, 3, 4],
                       desc="CBOT grains/oilseeds: Sun-Fri 19:00-07:45 and Mon-Fri 08:30-13:20 Chicago."),
    "CME_LIVESTOCK": dict(tz="America/Chicago", segments=[("08:30", "13:05")], weekdays=[0, 1, 2, 3, 4],
                          desc="CME livestock: Mon-Fri 08:30-13:05 Chicago, day session only."),
    "CRYPTO_24x7": dict(tz="UTC", segments=[("00:00", "24:00")], weekdays=[0, 1, 2, 3, 4, 5, 6],
                        desc="Spot crypto, 24/7; trading day = UTC calendar day."),
    "FX_NY17": dict(tz="America/New_York", segments=[("17:00", "17:00")], weekdays=[0, 1, 2, 3, 4],
                    desc="OTC FX: Sun 17:00 - Fri 17:00 New York; trading day rolls at 17:00 NY."),
    "US_CASH": dict(tz="America/New_York", segments=[("09:30", "16:00")], weekdays=[0, 1, 2, 3, 4],
                    desc="US cash equities / indices, regular hours 09:30-16:00 New York."),
}


def _hm(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def session_spec(key: str) -> dict:
    """Return the session template with derived fields: origin offset (minutes before tday 00:00 at which the
    session day starts) and segments in session-relative minutes [a, b)."""
    s = dict(SESSIONS[key])
    segs = s["segments"]
    st0, en0 = _hm(segs[0][0]), _hm(segs[0][1])
    overnight = st0 >= en0 and not (st0 == 0 and en0 == 1440)
    if segs[0] == ("00:00", "24:00"):
        overnight = False
    offset = (1440 - st0) if overnight else 0          # session-day origin O = tday 00:00 - offset
    rel = []
    for a, b in segs:
        a_m, b_m = _hm(a), _hm(b)
        ra = (a_m + offset) % 1440 if overnight else a_m
        rb = (b_m + offset) % 1440 if overnight else b_m
        if rb <= ra:
            rb += 1440
        if (a, b) == ("00:00", "24:00"):
            ra, rb = 0, 1440
        rel.append((ra, min(rb, 1440)))
    s.update(key=key, offset_min=offset, rel_segments=rel,
             open_minutes_per_day=int(sum(b - a for a, b in rel)))
    return s


# ----------------------------------------------------------------------------------------------------------
# Instrument registry. tick and point value: general knowledge of CME specs (unverified this session; the tick
# grid is verified against data at build). pv = USD per 1.0 price point.
# ----------------------------------------------------------------------------------------------------------
_I = [
    # root, name, asset_class, sector, tick, point_value, session, coincidence group
    ("ES", "E-mini S&P 500", "futures", "equity_index", 0.25, 50.0, "CME_GLOBEX", "us_index"),
    ("NQ", "E-mini Nasdaq-100", "futures", "equity_index", 0.25, 20.0, "CME_GLOBEX", "us_index"),
    ("YM", "E-mini Dow ($5)", "futures", "equity_index", 1.0, 5.0, "CME_GLOBEX", "us_index"),
    ("RTY", "E-mini Russell 2000", "futures", "equity_index", 0.10, 50.0, "CME_GLOBEX", "us_index"),
    ("MES", "Micro E-mini S&P 500", "futures", "equity_index", 0.25, 5.0, "CME_GLOBEX", "us_index"),
    ("MNQ", "Micro E-mini Nasdaq-100", "futures", "equity_index", 0.25, 2.0, "CME_GLOBEX", "us_index"),
    ("MYM", "Micro E-mini Dow", "futures", "equity_index", 1.0, 0.5, "CME_GLOBEX", "us_index"),
    ("M2K", "Micro E-mini Russell 2000", "futures", "equity_index", 0.10, 5.0, "CME_GLOBEX", "us_index"),
    ("NKD", "Nikkei 225 (USD)", "futures", "equity_index", 5.0, 5.0, "CME_GLOBEX", "nikkei"),
    ("GC", "Gold", "futures", "metals", 0.10, 100.0, "CME_GLOBEX", "gold"),
    ("MGC", "Micro Gold", "futures", "metals", 0.10, 10.0, "CME_GLOBEX", "gold"),
    ("SI", "Silver", "futures", "metals", 0.005, 5000.0, "CME_GLOBEX", "silver"),
    ("SIL", "Micro Silver (1,000 oz)", "futures", "metals", 0.005, 1000.0, "CME_GLOBEX", "silver"),
    ("HG", "Copper", "futures", "metals", 0.0005, 25000.0, "CME_GLOBEX", "copper"),
    ("MHG", "Micro Copper", "futures", "metals", 0.0005, 2500.0, "CME_GLOBEX", "copper"),
    ("PL", "Platinum", "futures", "metals", 0.10, 50.0, "CME_GLOBEX", "platinum"),
    ("CL", "Crude Oil WTI", "futures", "energy", 0.01, 1000.0, "CME_GLOBEX", "crude"),
    ("MCL", "Micro WTI Crude", "futures", "energy", 0.01, 100.0, "CME_GLOBEX", "crude"),
    ("QM", "E-mini Crude Oil", "futures", "energy", 0.025, 500.0, "CME_GLOBEX", "crude"),
    ("NG", "Natural Gas", "futures", "energy", 0.001, 10000.0, "CME_GLOBEX", "natgas"),
    ("MNG", "Micro Natural Gas", "futures", "energy", 0.001, 1000.0, "CME_GLOBEX", "natgas"),
    ("QG", "E-mini Natural Gas", "futures", "energy", 0.005, 2500.0, "CME_GLOBEX", "natgas"),
    ("HO", "NY Harbor ULSD", "futures", "energy", 0.0001, 42000.0, "CME_GLOBEX", "ho"),
    ("RB", "RBOB Gasoline", "futures", "energy", 0.0001, 42000.0, "CME_GLOBEX", "rb"),
    ("6E", "Euro FX", "futures", "fx", 0.00005, 125000.0, "CME_GLOBEX", "eur"),
    ("M6E", "E-micro EUR/USD", "futures", "fx", 0.0001, 12500.0, "CME_GLOBEX", "eur"),
    ("E7", "E-mini Euro FX", "futures", "fx", 0.0001, 62500.0, "CME_GLOBEX", "eur"),
    ("6B", "British Pound", "futures", "fx", 0.0001, 62500.0, "CME_GLOBEX", "gbp"),
    ("M6B", "E-micro GBP/USD", "futures", "fx", 0.0001, 6250.0, "CME_GLOBEX", "gbp"),
    ("6J", "Japanese Yen", "futures", "fx", 0.0000005, 12500000.0, "CME_GLOBEX", "jpy"),
    ("6C", "Canadian Dollar", "futures", "fx", 0.00005, 100000.0, "CME_GLOBEX", "cad"),
    ("6A", "Australian Dollar", "futures", "fx", 0.00005, 100000.0, "CME_GLOBEX", "aud"),
    ("M6A", "E-micro AUD/USD", "futures", "fx", 0.0001, 10000.0, "CME_GLOBEX", "aud"),
    ("6S", "Swiss Franc", "futures", "fx", 0.00005, 125000.0, "CME_GLOBEX", "chf"),
    ("6N", "New Zealand Dollar", "futures", "fx", 0.00005, 100000.0, "CME_GLOBEX", "nzd"),
    ("6M", "Mexican Peso", "futures", "fx", 0.00001, 500000.0, "CME_GLOBEX", "mxn"),
    ("ZB", "30-Year T-Bond", "futures", "rates", 1 / 32, 1000.0, "CME_GLOBEX", "ust"),
    ("UB", "Ultra T-Bond", "futures", "rates", 1 / 32, 1000.0, "CME_GLOBEX", "ust"),
    ("ZN", "10-Year T-Note", "futures", "rates", 1 / 64, 1000.0, "CME_GLOBEX", "ust"),
    ("TN", "Ultra 10-Year T-Note", "futures", "rates", 1 / 64, 1000.0, "CME_GLOBEX", "ust"),
    ("ZF", "5-Year T-Note", "futures", "rates", 1 / 128, 1000.0, "CME_GLOBEX", "ust"),
    ("ZT", "2-Year T-Note", "futures", "rates", 1 / 256, 2000.0, "CME_GLOBEX", "ust"),
    ("ZC", "Corn", "futures", "agriculture", 0.25, 50.0, "CME_GRAINS", "corn"),
    ("ZS", "Soybeans", "futures", "agriculture", 0.25, 50.0, "CME_GRAINS", "soy"),
    ("ZW", "Chicago SRW Wheat", "futures", "agriculture", 0.25, 50.0, "CME_GRAINS", "wheat"),
    ("ZL", "Soybean Oil", "futures", "agriculture", 0.01, 600.0, "CME_GRAINS", "soy"),
    ("ZM", "Soybean Meal", "futures", "agriculture", 0.10, 100.0, "CME_GRAINS", "soy"),
    ("HE", "Lean Hogs", "futures", "agriculture", 0.025, 400.0, "CME_LIVESTOCK", "hogs"),
    ("LE", "Live Cattle", "futures", "agriculture", 0.025, 400.0, "CME_LIVESTOCK", "cattle"),
    ("MBT", "Micro Bitcoin (0.1 BTC)", "futures", "crypto", 5.0, 0.1, "CME_GLOBEX", "btc"),
    ("MET", "Micro Ether (0.1 ETH)", "futures", "crypto", 0.50, 0.1, "CME_GLOBEX", "eth"),
]
SAME_UNDERLYING = [("ES", "MES"), ("NQ", "MNQ"), ("YM", "MYM"), ("RTY", "M2K"), ("GC", "MGC"), ("SI", "SIL"),
                   ("HG", "MHG"), ("CL", "MCL"), ("CL", "QM"), ("NG", "MNG"), ("NG", "QG"), ("6E", "M6E"),
                   ("6E", "E7"), ("6B", "M6B"), ("6A", "M6A")]
INSTR: Dict[str, dict] = {}
for _r in _I:
    INSTR[_r[0]] = dict(root=_r[0], name=_r[1], asset_class=_r[2], sector=_r[3], tick=_r[4], point_value=_r[5],
                        session=_r[6], group=_r[7], currency="USD", exchange_tz=SESSIONS[_r[6]]["tz"])

CME_REPO = "https://github.com/axb0306/cme-futures-ohlc"
CME_COMMIT = "60abd3fb6369c6ce0b6a4a65b0f2562fc96b1264"
SK_REPO = "https://github.com/s-k-28/nq-es-trader-5k-payout"
SK_COMMIT = "0ee4392d4e11b1ab9a110cc05122f70c3b8af667"
BS_REPO = "https://github.com/ff137/bitstamp-btcusd-minute-data"
BS_COMMIT = "e6e7ddb17b09985a85e2d6570cecc6c89efd7c88"

# Contract IDs the CME repo's updater requested from 2026-03-21 on (update_data.py at the pinned commit; never
# changed after the 2026-03-21 backfill commit 3f03a06). A contract that stops being the active month before
# the data end leaves a thin expiring-contract tail (detected by the thin-day rule, not assumed).
CME_UPDATER_CONTRACT = {
    "MNQ": "M26", "MES": "M26", "MYM": "M26", "M2K": "M26", "NQ": "M26", "ES": "M26", "YM": "M26", "RTY": "M26",
    "MGC": "J26", "GC": "J26", "SIL": "K26", "SI": "K26", "MHG": "K26", "HG": "K26", "PL": "J26", "MCL": "K26",
    "CL": "K26", "QM": "K26", "NG": "J26", "MNG": "J26", "QG": "J26", "HO": "K26", "RB": "K26", "6E": "M26",
    "6B": "M26", "6J": "M26", "6C": "M26", "6A": "M26", "6S": "M26", "6N": "M26", "6M": "M26", "M6E": "M26",
    "M6B": "M26", "M6A": "M26", "E7": "M26", "ZB": "M26", "ZN": "M26", "ZF": "M26", "ZT": "M26", "TN": "M26",
    "UB": "M26", "ZC": "K26", "ZS": "K26", "ZW": "K26", "ZL": "K26", "ZM": "K26", "HE": "M26", "LE": "M26",
    "NKD": "M26", "MBT": "H26", "MET": "H26"}

# US exchange holidays in the data spans (NYSE calendar, general knowledge; CME usually trades a shortened
# Globex session on these, Good Friday is usually closed). Used only to TAG holes and partial days.
US_HOLIDAYS = set(pd.to_datetime([
    "2022-12-26", "2023-01-02", "2023-01-16", "2023-02-20", "2023-04-07", "2023-05-29", "2023-06-19",
    "2023-07-04", "2023-09-04", "2023-11-23", "2023-12-25", "2024-01-01", "2024-01-15", "2024-02-19",
    "2024-03-29", "2024-05-27", "2024-06-19", "2024-07-04", "2024-09-02", "2024-11-28", "2024-12-25",
    "2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17", "2025-04-18", "2025-05-26", "2025-06-19",
    "2025-07-04", "2025-09-01", "2025-11-27", "2025-12-25", "2026-01-01", "2026-01-19", "2026-02-16",
    "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"]).date)


# ----------------------------------------------------------------------------------------------------------
# Small utilities
# ----------------------------------------------------------------------------------------------------------
def _ms(ts) -> np.ndarray:
    """tz-aware or naive-UTC datetimes -> int64 epoch ms."""
    s = pd.Series(ts).reset_index(drop=True)
    if s.dt.tz is None:
        s = s.dt.tz_localize("UTC")
    return s.dt.tz_convert("UTC").dt.as_unit("ms").astype("int64").to_numpy()


def _utc(ms) -> pd.DatetimeIndex:
    """int64 epoch ms -> tz-aware UTC DatetimeIndex with nanosecond unit (asi8 arithmetic below assumes ns)."""
    return pd.to_datetime(np.asarray(ms, dtype="int64"), unit="ms", utc=True).as_unit("ns")


def _iso(ms) -> Optional[str]:
    if ms is None or (isinstance(ms, float) and math.isnan(ms)):
        return None
    return _utc([int(ms)])[0].strftime("%Y-%m-%dT%H:%M:%SZ")


def _mad(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return float("nan")
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _std(df: pd.DataFrame) -> pd.DataFrame:
    """Enforce the standard schema and dtypes."""
    out = pd.DataFrame({"time": np.asarray(df["time"], dtype="int64")})
    for c in ("open", "high", "low", "close"):
        out[c] = np.asarray(df[c], dtype="float64")
    out["volume"] = np.asarray(df["volume"], dtype="float64") if "volume" in df else np.nan
    return out


def _glob1(pattern: str) -> str:
    import glob
    m = sorted(glob.glob(pattern))
    if not m:
        raise FileNotFoundError(pattern)
    return m[0]


# ----------------------------------------------------------------------------------------------------------
# Raw readers. Each returns (standard df sorted by time, info dict about what was done).
# ----------------------------------------------------------------------------------------------------------
def _dedupe(df: pd.DataFrame, info: dict) -> pd.DataFrame:
    n0 = len(df)
    df = df.drop_duplicates()
    info["dup_exact_rows_dropped"] = int(n0 - len(df))
    order_ok = bool(np.all(np.diff(df["time"].to_numpy()) >= 0))
    info["input_sorted"] = order_ok
    df = df.sort_values("time", kind="mergesort")
    d = df["time"].duplicated(keep="last")
    info["dup_time_conflicting_dropped"] = int(d.sum())     # same stamp, different values: keep the last row
    if d.any():
        info["dup_time_examples"] = [_iso(x) for x in df.loc[d, "time"].head(5)]
    return df.loc[~d].reset_index(drop=True)


def read_cme(root: str, kind: str, raw: str = None) -> (pd.DataFrame, dict):
    raw = raw or RAW
    path = _glob1(os.path.join(raw, "cme-futures-ohlc", root, f"{root}_{kind}_*.csv"))
    d = pd.read_csv(path)
    t = pd.to_datetime(d["datetime"], format="ISO8601")
    df = _std(pd.DataFrame({"time": _ms(t), "open": d.open, "high": d.high, "low": d.low, "close": d.close,
                            "volume": d.volume}))
    info = dict(path=os.path.relpath(path, raw), raw_rows=int(len(d)), timestamp="UTC, bar open (README; "
                "checked: daily halt at 17:00 New York in both DST regimes)")
    return _dedupe(df, info), info


def read_nql(raw: str = None) -> (pd.DataFrame, dict):
    """NQ 1-minute 2022-12-26 .. 2025-12-11 (s-k-28). Stamps are New York local time labelled by bar CLOSE
    (first bar of each session 18:01) -> shift -1 min to the bar open, localise America/New_York, convert to UTC.
    Sunday DST switches fall while Globex is closed, so no ambiguous stamps exist (checked: none raised)."""
    raw = raw or RAW
    path = os.path.join(raw, "nq-es-trader-5k-payout", "data", "Dataset_NQ_1min_2022_2025.csv")
    d = pd.read_csv(path, usecols=[0, 1, 2, 3, 4, 5])
    d.columns = ["ts", "open", "high", "low", "close", "volume"]
    t = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    tl = t.dt.tz_localize("America/New_York", ambiguous="raise", nonexistent="raise")
    df = _std(pd.DataFrame({"time": _ms(tl), "open": d.open, "high": d.high, "low": d.low, "close": d.close,
                            "volume": d.volume}))
    info = dict(path=os.path.relpath(path, raw), raw_rows=int(len(d)),
                timestamp="New York local, bar CLOSE label -> shifted to bar open, converted to UTC",
                note="1,048,575 data rows = the 1,048,576-row spreadsheet limit with header: file truncated, "
                     "ends 2025-12-11 20:52 NY mid-session. Continuous-contract construction undocumented; "
                     "no roll jumps found (back-adjusted).")
    return _dedupe(df, info), info


def read_sk_1m(name: str, raw: str = None) -> (pd.DataFrame, dict):
    """s-k-28 MES/MGC/SIL/mnq_2026 1-minute files (UTC, +00:00 stamps)."""
    raw = raw or RAW
    path = os.path.join(raw, "nq-es-trader-5k-payout", "data", f"{name}.csv")
    d = pd.read_csv(path)
    t = pd.to_datetime(d["datetime"], utc=True, format="ISO8601")
    df = _std(pd.DataFrame({"time": _ms(t), "open": d.open, "high": d.high, "low": d.low, "close": d.close,
                            "volume": d.volume}))
    info = dict(path=os.path.relpath(path, raw), raw_rows=int(len(d)), timestamp="UTC (+00:00), bar open")
    return _dedupe(df, info), info


def read_bitstamp(raw: str = None) -> (pd.DataFrame, dict):
    raw = raw or RAW
    base = os.path.join(raw, "bitstamp-btcusd-minute-data", "data")
    a = pd.read_csv(os.path.join(base, "historical", "btcusd_bitstamp_1min_2012-2025.csv.gz"))
    b = pd.read_csv(os.path.join(base, "updates", "btcusd_bitstamp_1min_latest.csv"))
    d = pd.concat([a, b], ignore_index=True)
    df = _std(pd.DataFrame({"time": d.timestamp.astype("int64") * 1000, "open": d.open, "high": d.high,
                            "low": d.low, "close": d.close, "volume": d.volume}))
    info = dict(path="bitstamp-btcusd-minute-data/data/{historical,updates}", raw_rows=int(len(d)),
                rows_historical=int(len(a)), rows_updates=int(len(b)),
                timestamp="UTC epoch seconds, bar open (README)",
                note="Missing minutes are filled by the source with flat zero-volume candles (README); "
                     "outages >= 60 min are listed in data/provenance/btcusd_bitstamp_1min.csv.")
    return _dedupe(df, info), info


def bitstamp_outages(raw: str = None) -> pd.DataFrame:
    raw = raw or RAW
    p = os.path.join(raw, "bitstamp-btcusd-minute-data", "data", "provenance", "btcusd_bitstamp_1min.csv")
    return pd.read_csv(p)


def read_daily_csv(path: str, date_col: str, fmt: Optional[str], session: str, cols=None,
                   raw: str = None) -> (pd.DataFrame, dict):
    """Daily bars stamped by date -> time = nominal session open of that trading day (Pine `time` convention)."""
    raw = raw or RAW
    full = path if os.path.isabs(path) else os.path.join(raw, path)
    d = pd.read_csv(full)
    cols = cols or {"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"}
    dates = pd.to_datetime(d[date_col], format=fmt) if fmt else pd.to_datetime(d[date_col])
    sp = session_spec(session)
    tz = sp["tz"]
    o_local = dates.dt.normalize() - pd.Timedelta(minutes=sp["offset_min"]) + \
        pd.Timedelta(minutes=sp["rel_segments"][0][0])
    t = o_local.dt.tz_localize(tz, ambiguous="raise", nonexistent="shift_forward")
    vol = d[cols["volume"]] if cols.get("volume") in d.columns else np.nan
    df = _std(pd.DataFrame({"time": _ms(t), "open": d[cols["open"]], "high": d[cols["high"]],
                            "low": d[cols["low"]], "close": d[cols["close"]], "volume": vol}))
    info = dict(path=os.path.relpath(full, raw), raw_rows=int(len(d)),
                timestamp=f"date -> nominal {session} session open ({tz}) converted to UTC")
    return _dedupe(df, info), info


def read_epoch_csv(path: str, unit: str = "s", raw: str = None) -> (pd.DataFrame, dict):
    raw = raw or RAW
    full = os.path.join(raw, path)
    d = pd.read_csv(full)
    mult = 1000 if unit == "s" else 1
    df = _std(pd.DataFrame({"time": d["time"].astype("int64") * mult, "open": d.open, "high": d.high,
                            "low": d.low, "close": d.close, "volume": np.nan}))
    info = dict(path=path, raw_rows=int(len(d)), timestamp="UTC epoch seconds of the TradingView bar open")
    return _dedupe(df, info), info


def read_bt_eurusd(raw: str = None) -> (pd.DataFrame, dict):
    raw = raw or RAW
    p = os.path.join(raw, "backtesting.py", "backtesting", "test", "EURUSD.csv")
    d = pd.read_csv(p)
    t = pd.to_datetime(d.iloc[:, 0])
    df = _std(pd.DataFrame({"time": _ms(t), "open": d.Open, "high": d.High, "low": d.Low, "close": d.Close,
                            "volume": d.Volume}))
    info = dict(path=os.path.relpath(p, raw), raw_rows=int(len(d)),
                timestamp="naive stamps read as UTC bar open (inferred: weekly reopen Sun 21:00/22:00 and "
                          "last bar Fri 20:00/21:00 = 17:00 New York in both DST regimes)",
                note="volume = broker tick volume (unknown source); 5,000 bars")
    return _dedupe(df, info), info


def read_mt5_eurusd15(raw: str = None) -> (pd.DataFrame, dict):
    raw = raw or RAW
    p = os.path.join(raw, "smart-money-concepts", "tests", "test_data", "EURUSD", "EURUSD_15M.csv")
    d = pd.read_csv(p)
    t = pd.to_datetime(d.Date, format="%Y.%m.%d %H:%M:%S")
    # broker server time inferred as New York + 7 h (week opens Mon 00:00, closes Fri 23:45 server time)
    tl = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT",
                                                     nonexistent="shift_forward")
    ok = tl.notna()
    df = _std(pd.DataFrame({"time": _ms(tl[ok]), "open": d.Open[ok], "high": d.High[ok], "low": d.Low[ok],
                            "close": d.Close[ok], "volume": d.Tickvol[ok]}))
    info = dict(path=os.path.relpath(p, raw), raw_rows=int(len(d)), dropped_ambiguous=int((~ok).sum()),
                timestamp="MT5 server time, inferred = New York + 7 h (week Mon 00:00 - Fri 23:45 server)",
                note="volume column = MT5 tick volume (real volume is 0 in the file)")
    return _dedupe(df, info), info


# ----------------------------------------------------------------------------------------------------------
# Session-aware framing and resampling
# ----------------------------------------------------------------------------------------------------------
def session_frame(time_ms, session: str) -> pd.DataFrame:
    """For bar-open times (UTC ms) return trading day, session-relative minute, segment id and UTC offset.
    tday = date on which the session ends; rel = minutes since the session-day origin (first segment start)."""
    sp = session_spec(session)
    t = _utc(time_ms)
    if sp["tz"] == "UTC":
        loc = t.tz_localize(None)
    else:
        loc = t.tz_convert(sp["tz"]).tz_localize(None)
    utcoff_min = ((loc.asi8 - t.tz_localize(None).asi8) // (60 * 10**9)).astype("int64")
    shifted = loc + pd.Timedelta(minutes=sp["offset_min"])
    tday = shifted.normalize()
    rel = ((shifted - tday).asi8 // (60 * 10**9)).astype("int64")
    seg = np.full(len(rel), -1, dtype="int64")
    for k, (a, b) in enumerate(sp["rel_segments"]):
        seg[(rel >= a) & (rel < b)] = k
    return pd.DataFrame({"tday": tday, "rel": rel, "seg": seg, "utcoff": utcoff_min})


def bin_start(time_ms, tf: str, session: str, anchor: str = "session") -> np.ndarray:
    """Bar-open time (UTC ms) of the tf bar that contains each input bar. anchor='session' aligns intraday bins
    at each session-segment start (assumed TradingView behaviour; 1h/4h for CME Globex start at 18:00 NY);
    anchor='clock' aligns to UTC clock multiples. 1D = one bar per trading day stamped at the nominal session
    open (Pine `time` of a daily bar)."""
    tm = np.asarray(time_ms, dtype="int64")
    step = TF_MIN[tf]
    if anchor == "clock" and tf != "1D":
        return (tm // (step * MS)) * (step * MS)
    sp = session_spec(session)
    f = session_frame(tm, session)
    rel = f["rel"].to_numpy()
    if tf == "1D":
        brel = np.full(len(rel), sp["rel_segments"][0][0], dtype="int64")
    else:
        brel = (rel // step) * step                         # fallback for out-of-template bars
        for k, (a, b) in enumerate(sp["rel_segments"]):
            m = f["seg"].to_numpy() == k
            brel[m] = a + ((rel[m] - a) // step) * step
    origin_local_ms = (f["tday"].to_numpy().astype("datetime64[ms]").astype("int64")
                       - sp["offset_min"] * MS)
    # constant UTC offset within a session day (DST switches fall on closed Sunday mornings)
    return origin_local_ms + brel * MS - f["utcoff"].to_numpy() * MS


def resample(df: pd.DataFrame, tf: str, session: str, anchor: str = "session") -> pd.DataFrame:
    """Session-aware OHLCV resampling of a standard frame (time = bar open, UTC ms)."""
    if len(df) == 0:
        return df.copy()
    b = bin_start(df["time"].to_numpy(), tf, session, anchor)
    g = pd.DataFrame({"bin": b, "open": df["open"].to_numpy(), "high": df["high"].to_numpy(),
                      "low": df["low"].to_numpy(), "close": df["close"].to_numpy(),
                      "volume": df["volume"].to_numpy()}).groupby("bin", sort=True)
    out = pd.DataFrame({"time": g["open"].first().index.to_numpy(dtype="int64"),
                        "open": g["open"].first().to_numpy(), "high": g["high"].max().to_numpy(),
                        "low": g["low"].min().to_numpy(), "close": g["close"].last().to_numpy(),
                        "volume": g["volume"].sum(min_count=1).to_numpy()})
    return out


# ----------------------------------------------------------------------------------------------------------
# Quality checks
# ----------------------------------------------------------------------------------------------------------
def _open_minute_cum(t0_ms: int, t1_ms: int, session: str):
    """Cumulative count of template-open minutes on a 1-minute UTC grid [t0, t1]. Returns (grid0_ms, cum)."""
    g0 = (t0_ms // MS) * MS
    n = int((t1_ms - g0) // MS) + 2
    grid = g0 + np.arange(n, dtype="int64") * MS
    sp = session_spec(session)
    if sp["rel_segments"] == [(0, 1440)] and len(sp["weekdays"]) == 7:
        isopen = np.ones(n, dtype=bool)
    else:
        f = session_frame(grid, session)
        isopen = (f["seg"].to_numpy() >= 0) & np.isin(f["tday"].dt.day_of_week.to_numpy(), sp["weekdays"])
    return g0, np.concatenate([[0], np.cumsum(isopen)])


def qc_frame(df: pd.DataFrame, tf: str, session: str, tick: Optional[float], name: str,
             gap_min_threshold: Optional[int] = None, futures: bool = True) -> (dict, np.ndarray):
    """Run the quality checks on one standard frame. Returns (qc dict, flags array). futures=False reports
    in-out prints but does not flag them off-contract (no contract months exist)."""
    n = len(df)
    q: dict = {"bars": int(n)}
    flags = np.zeros(n, dtype="int64")
    if n == 0:
        return q, flags
    t = df["time"].to_numpy()
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    v = df["volume"].to_numpy()
    q["start"], q["end"] = _iso(t[0]), _iso(t[-1])
    q["span_days"] = round((t[-1] - t[0]) / 86_400_000, 2)
    q["monotonic_strict"] = bool(np.all(np.diff(t) > 0))
    q["nan_prices"] = int(np.isnan(np.c_[o, h, l, c]).any(axis=1).sum())
    q["nonpositive_prices"] = int((np.c_[o, h, l, c] <= 0).any(axis=1).sum())
    bad = (h < np.maximum(o, c) - 1e-9) | (l > np.minimum(o, c) + 1e-9) | (h < l - 1e-9)
    flags[bad] |= F_OHLC_BAD
    q["ohlc_inconsistent"] = int(bad.sum())
    # timestamp alignment to the tf grid (minute-level)
    step_ms = TF_MIN[tf] * MS
    if tf in ("1m", "5m", "15m", "1h"):
        q["misaligned_to_tf_clock"] = int(((t % step_ms) != 0).sum())
    # tick grid
    if tick:
        px = np.r_[o, h, l, c]
        px = px[np.isfinite(px)]
        off = np.abs(px / tick - np.round(px / tick))
        q["tick_check"] = {"tick": tick, "share_on_grid": round(float(np.mean(off < 1e-4)), 6)}
    # volume
    has_vol = bool(np.isfinite(v).any())
    q["has_volume"] = has_vol
    if has_vol:
        z = (v == 0)
        flags[z] |= F_ZERO_VOL
        q["zero_volume_share"] = round(float(z.mean()), 6)
        # longest zero-volume run
        if z.any():
            idx = np.flatnonzero(np.diff(np.r_[0, z.astype(int), 0]))
            runs = idx[1::2] - idx[::2]
            k = int(np.argmax(runs))
            q["zero_volume_longest_run_bars"] = int(runs[k])
            q["zero_volume_longest_run_start"] = _iso(t[idx[::2][k]])
            q["zero_volume_runs_ge_60_bars"] = int((runs >= 60).sum())
        q["volume_constant"] = bool(np.nanstd(v) == 0)
        yrs = _utc(t).year
        q["zero_volume_share_by_year"] = {int(y): round(float(z[yrs == y].mean()), 4) for y in np.unique(yrs)}
    sp = session_spec(session)
    f = session_frame(t, session)
    if tf != "1D":
        out_t = (f["seg"].to_numpy() < 0) | ~np.isin(f["tday"].dt.day_of_week.to_numpy(), sp["weekdays"])
        flags[out_t] |= F_OUT_OF_TEMPLATE
        q["out_of_template_bars"] = int(out_t.sum())
        if sp["tz"] != "UTC":
            dst = f["utcoff"].to_numpy() != f["utcoff"].min()
            q["template_check"] = {
                "out_of_template_share_dst": round(float(out_t[dst].mean()), 6) if dst.any() else None,
                "out_of_template_share_std": round(float(out_t[~dst].mean()), 6) if (~dst).any() else None,
                "note": "near-zero in both regimes = timestamps and DST handling consistent with the template"}
        # coverage vs template per trading day
        exp = sum(int(math.ceil((b - a) / TF_MIN[tf])) for a, b in sp["rel_segments"])
        per = pd.Series(1, index=f["tday"]).groupby(level=0).sum()
        per = per[np.isin(per.index.day_of_week, sp["weekdays"])]
        cov = (per / exp).clip(upper=1.5)
        q["coverage"] = {"expected_bars_per_tday": exp, "tdays": int(len(per)),
                         "median": round(float(cov.median()), 4),
                         "p10": round(float(cov.quantile(0.10)), 4),
                         "tdays_below_50pct_of_median": int((cov < 0.5 * cov.median()).sum())}
        low = cov[cov < 0.5 * cov.median()]
        q["coverage"]["partial_tdays"] = [
            {"tday": str(d.date()), "coverage": round(float(x), 3), "us_holiday": d.date() in US_HOLIDAYS}
            for d, x in low.items()][:40]
        # trading days with no bars at all (template weekdays inside the span)
        alld = pd.date_range(per.index.min(), per.index.max(), freq="D")
        alld = alld[np.isin(alld.day_of_week, sp["weekdays"])]
        miss = alld.difference(per.index)
        q["coverage"]["missing_tdays"] = [{"tday": str(d.date()), "us_holiday": d.date() in US_HOLIDAYS}
                                          for d in miss][:60]
        q["coverage"]["missing_tdays_count"] = int(len(miss))
        q["coverage"]["missing_tdays_non_holiday"] = int(sum(1 for d in miss if d.date() not in US_HOLIDAYS))
        # holes: template-open minutes missing between consecutive bars
        g0, cum = _open_minute_cum(int(t[0]), int(t[-1]) + step_ms, session)
        i_end = ((t[:-1] + step_ms - g0) // MS).astype("int64")
        i_next = ((t[1:] - g0) // MS).astype("int64")
        missing_open = cum[np.maximum(i_next, i_end)] - cum[i_end]
        thr = gap_min_threshold or max(4 * TF_MIN[tf], 60)
        hole = missing_open > thr
        flags[1:][hole] |= F_GAP_BEFORE
        q["holes"] = {"threshold_open_minutes": int(thr), "count": int(hole.sum()),
                      "open_hours_missing_total": round(float(missing_open[hole].sum() / 60), 1)}
        if hole.any():
            hi = np.flatnonzero(hole)
            order = hi[np.argsort(-missing_open[hi])][:12]
            q["holes"]["largest"] = [{"after": _iso(t[i]), "next_bar": _iso(t[i + 1]),
                                      "open_hours_missing": round(float(missing_open[i] / 60), 1),
                                      "us_holiday_inside": any(
                                          d in US_HOLIDAYS for d in pd.date_range(
                                              _utc([t[i]])[0].date(), _utc([t[i + 1]])[0].date()).date)}
                                     for i in sorted(order)]
            q["holes"]["gt_1_day_open_time"] = int((missing_open > sp["open_minutes_per_day"]).sum())
    # bar-to-bar jumps in units of the day's median range (E2 guard v2 logic, extended)
    rng = h - l
    tdays = f["tday"].to_numpy()
    med_by_day = pd.Series(rng).groupby(tdays).transform("median").to_numpy()
    glob_med = float(np.nanmedian(rng[rng > 0])) if np.any(rng > 0) else 0.0
    med = np.where((med_by_day > 0) & np.isfinite(med_by_day), med_by_day, glob_med)
    if tf == "1D":
        med = np.full(n, glob_med)
    gap = np.r_[np.nan, o[1:] - c[:-1]]
    gnorm = gap / np.where(med > 0, med, np.nan)
    min_ticks = 4 * tick if tick else 0.0
    big = (np.abs(gnorm) > 2.5) & (np.abs(gap) >= min_ticks)
    nxt = np.r_[gnorm[1:], np.nan]
    inout = big & (np.abs(nxt) > 2.5) & (np.sign(nxt) == -np.sign(gnorm)) & \
        (np.abs(np.r_[gap[1:], np.nan]) >= min_ticks)
    off = inout.copy()
    # runs that leave the level and come back by about the same jump (2 .. maxrun bars) while the run's median
    # volume is thin (< 30% of the rolling 200-bar median): another contract month printed for a while
    q["off_contract_rule"] = ("in-out single bar: open gap in and out of the bar both > 2.5 median bar ranges "
                              "(and >= 4 ticks) with opposite signs (E2 guard v2); or a run of up to "
                              f"{max(24, int(240 / TF_MIN[tf]))} bars that jumps away and back by a matching "
                              "jump (within 50%) with median run volume < 30% of the rolling median")
    if has_vol and tf != "1D" and futures:
        vmed = pd.Series(v).rolling(200, min_periods=20, center=True).median().to_numpy()
        vmed = np.where(np.isfinite(vmed), vmed, np.nanmedian(v))
        maxrun = max(24, int(240 / TF_MIN[tf]))
        for i in np.flatnonzero(big):
            if off[i]:
                continue
            for j in range(i + 1, min(i + maxrun + 1, n)):
                if np.isfinite(gnorm[j]) and abs(gnorm[j] + gnorm[i]) < 0.5 * abs(gnorm[i]) and \
                        np.sign(gnorm[j]) == -np.sign(gnorm[i]) and abs(gap[j]) >= min_ticks:
                    if np.median(v[i:j]) < 0.3 * vmed[i]:
                        off[i:j] = True
                    break
    if not futures:
        q["inout_single_bars_unflagged"] = int(off.sum())
        off = np.zeros(n, bool)
    flags[off] |= F_OFF_CONTRACT
    stale = (rng < 0.15 * med) & (np.abs(np.nan_to_num(nxt)) > 2.0) & (np.abs(np.r_[gap[1:], 0.0]) >= min_ticks)
    if futures:
        flags[stale & ~off] |= F_STALE
    shift = big & ~off & ~np.r_[off[1:], False] & (np.abs(gnorm) > 4.0)
    flags[shift] |= F_LEVEL_SHIFT
    q["off_contract_bars"] = int(off.sum())
    q["off_contract_share"] = round(float(off.mean()), 6)
    q["inout_single_bars"] = int(inout.sum())
    q["stale_bars"] = int((stale & ~off).sum())
    if off.any():
        mon = pd.Series(off).groupby(_utc(t).strftime("%Y-%m")).sum()
        q["off_contract_by_month"] = {k: int(x) for k, x in mon.items() if x > 0}
        if has_vol:
            q["off_contract_median_volume"] = float(np.nanmedian(v[off]))
            q["all_bars_median_volume"] = float(np.nanmedian(v))
    sh = np.flatnonzero(shift)
    q["level_shifts"] = {"count": int(len(sh)), "rule": "|open - prev close| > 4 median bar ranges and "
                         ">= 4 ticks, not an in-out print"}
    q["level_shifts"]["events"] = [
        {"time": _iso(t[i]), "gap_points": round(float(gap[i]), 6),
         "gap_pct": round(float(100 * gap[i] / c[i - 1]), 4), "gap_med_ranges": round(float(gnorm[i]), 2),
         "hours_since_prev_bar": round(float((t[i] - t[i - 1]) / 3.6e6), 2)} for i in sh[:200]]
    # thin trading days (contract staleness) on the daily volume
    if has_vol and tf != "1D" and futures:
        dv = pd.Series(v).groupby(tdays).sum()
        base = dv.shift(1).rolling(20, min_periods=5).median()
        thin = (dv < 0.15 * base).fillna(False) | (dv < 0.15 * float(dv.median()))
        thin_days = set(dv.index[thin.to_numpy()])
        m = np.isin(tdays, list(thin_days)) if thin_days else np.zeros(n, bool)
        flags[m] |= F_THIN_DAY
        td = sorted(thin_days)
        q["thin_tdays"] = {"count": int(len(td)), "rule": "tday volume < 15% of the median of the previous "
                           "20 tdays, or < 15% of the whole-file median tday volume",
                           "days": [{"tday": str(pd.Timestamp(d).date()),
                                     "us_holiday": pd.Timestamp(d).date() in US_HOLIDAYS} for d in td][:80]}
        # runs of >= 3 consecutive thin trading days = a thin (deferred or expiring) contract segment
        runs_out = []
        if td:
            allt = pd.DatetimeIndex(sorted(dv.index))
            pos = allt.get_indexer(pd.DatetimeIndex(td))
            runs, cur = [], [pos[0]]
            for a, b in zip(pos[:-1], pos[1:]):
                if b == a + 1:
                    cur.append(b)
                else:
                    runs.append(cur)
                    cur = [b]
            runs.append(cur)
            for r in runs:
                if len(r) >= 3:
                    runs_out.append({"days": len(r), "from": str(allt[r[0]].date()), "to": str(allt[r[-1]].date()),
                                     "touches_start": bool(r[0] <= 1), "touches_end": bool(r[-1] >= len(allt) - 2),
                                     "median_volume_ratio": round(float(dv.iloc[r].median() / dv.median()), 4)})
        q["thin_tdays"]["runs_ge3"] = runs_out
    return q, flags


def vendor_consistency(fine: pd.DataFrame, vendor: pd.DataFrame, tf: str, tick: float) -> dict:
    """Compare vendor bars with bars aggregated (clock-aligned) from the finer vendor file, on the overlap."""
    agg = resample(fine, tf, "CRYPTO_24x7", anchor="clock")
    m = agg.merge(vendor, on="time", suffixes=("_a", "_v"))
    if len(m) == 0:
        return {"overlap_bars": 0}
    tol = tick / 2 if tick else 1e-9
    eq = {k: float(np.mean(np.abs(m[k + "_a"] - m[k + "_v"]) <= tol)) for k in ("open", "high", "low", "close")}
    allq = (np.abs(m[["open_a", "high_a", "low_a", "close_a"]].to_numpy()
                   - m[["open_v", "high_v", "low_v", "close_v"]].to_numpy()) <= tol).all(axis=1)
    out = {"overlap_bars": int(len(m)), "share_ohlc_equal": round(float(allq.mean()), 4),
           "share_equal_by_field": {k: round(x, 4) for k, x in eq.items()},
           "share_volume_equal": round(float(np.mean(m["volume_a"] == m["volume_v"])), 4),
           "vendor_bars_without_fine_data": int(len(vendor[(vendor.time >= agg.time.min()) &
                                                           (vendor.time <= agg.time.max())]) - len(m)),
           "fine_bins_without_vendor_bar": int(len(agg) - len(m))}
    bad = m[~allq]
    if len(bad):
        out["mismatch_by_month"] = {k: int(x) for k, x in
                                    pd.Series(1, index=_utc(bad.time).strftime("%Y-%m")).groupby(level=0)
                                    .sum().items()}
    return out


# ----------------------------------------------------------------------------------------------------------
# Dataset registry (what gets built). status: core | usable | limited | aux | excluded
# ----------------------------------------------------------------------------------------------------------
def dataset_registry() -> Dict[str, dict]:
    reg: Dict[str, dict] = {}
    for root, ins in INSTR.items():
        reg[root] = dict(id=root, symbol=root, kind="cme", source="cme-futures-ohlc (TopstepX API)",
                         url=CME_REPO, commit=CME_COMMIT, licence="none stated (repository has no LICENSE; data "
                         "from the TopstepX/ProjectX API): research use only, do not redistribute",
                         session=ins["session"], tick=ins["tick"], point_value=ins["point_value"],
                         asset_class="futures", sector=ins["sector"], name=ins["name"],
                         adjustment="unadjusted front-contract series stitched by the vendor (roll rule "
                                    "undocumented); contract IDs fixed at the 2026-03-21 backfill",
                         updater_contract=CME_UPDATER_CONTRACT.get(root))
    reg["NQL"] = dict(id="NQL", symbol="NQ", kind="nql", source="nq-es-trader-5k-payout (Dataset_NQ_1min)",
                      url=SK_REPO, commit=SK_COMMIT, licence="repository MIT licence covers code; data licence "
                      "and original vendor not stated: research use only", session="CME_GLOBEX", tick=0.25,
                      point_value=20.0, asset_class="futures", sector="equity_index",
                      name="E-mini Nasdaq-100, continuous 1m 2022-12 .. 2025-12",
                      adjustment="back-adjusted continuous (method undocumented; no roll jumps found)")
    reg["MNQ_SK"] = dict(id="MNQ_SK", symbol="MNQ", kind="sk1m", file="mnq_2026_1min",
                         source="nq-es-trader-5k-payout (mnq_2026_1min)", url=SK_REPO, commit=SK_COMMIT,
                         licence=reg["NQL"]["licence"], session="CME_GLOBEX", tick=0.25, point_value=2.0,
                         asset_class="futures", sector="equity_index", name="Micro Nasdaq-100 1m 2026",
                         adjustment="unknown (single contract period)",
                         note="rows before the first on-tick-grid session are a NDX-derived synthetic series "
                              "(identical to mnq_ndx_jan_feb_2026.csv): excluded window")
    for nm, sym, pv, tk in (("MES_1min", "MES", 5.0, 0.25), ("MGC_1min", "MGC", 10.0, 0.10),
                            ("SIL_1min", "SIL", 1000.0, 0.005)):
        rid = f"{sym}_SK"
        reg[rid] = dict(id=rid, symbol=sym, kind="sk1m", file=nm, source=f"nq-es-trader-5k-payout ({nm})",
                        url=SK_REPO, commit=SK_COMMIT, licence=reg["NQL"]["licence"], session="CME_GLOBEX",
                        tick=tk, point_value=pv, asset_class="futures", sector=INSTR[sym]["sector"],
                        name=INSTR[sym]["name"] + " 1m (second source, extends to May 2026)",
                        adjustment="unknown")
    reg["BTC"] = dict(id="BTC", symbol="BTCUSD", kind="bitstamp", source="Bitstamp BTC/USD 1m (ff137 mirror)",
                      url=BS_REPO, commit=BS_COMMIT,
                      licence="through 2025-01-07: CC BY-SA 4.0, attribution 'Zielak (mczielinski), Bitcoin "
                              "Historical Data, Kaggle'; from 2025-01-07 00:01: CC BY 4.0 (Bitstamp API via the "
                              "mirror); code MIT", session="CRYPTO_24x7", tick=None, point_value=1.0,
                      asset_class="crypto_spot", sector="crypto", name="Bitcoin / US dollar, Bitstamp spot",
                      adjustment="none (spot)")
    daily = [
        ("SPX", "S&P 500 index (cash), daily", "US_CASH", "equity_index_cash", 0.01),
        ("IXIC", "NASDAQ Composite index (cash), daily, arch dataset", "US_CASH", "equity_index_cash", 0.01),
        ("GOOG", "Alphabet (GOOG) daily, backtesting.py test data, unadjusted", "US_CASH", "equity", 0.01),
        ("VIX", "Cboe VIX index daily (no volume)", "US_CASH", "volatility_index", 0.01),
    ]
    for rid, nm, sess, ac, tk in daily:
        reg[rid] = dict(id=rid, symbol=rid, kind="daily", session=sess, tick=tk, point_value=None,
                        asset_class=ac, sector=ac, name=nm, adjustment="none")
    reg["SPX"].update(source="spliced: arch sp500 (1999-2018) + study-cache Yahoo-format g1 (2011-2023) + "
                      "spx3 (2021-2026); overlaps checked before splicing",
                      url="https://github.com/bashtage/arch (arch/data/sp500); study cache for the rest",
                      commit="d3e858fc1c99932bb6936cbaf0d1b45b136266e5",
                      licence="arch: NCSA-style (LICENSE.md, code); data licence not stated. Yahoo-format "
                              "files: provenance not recorded by the study (unverified)")
    reg["IXIC"].update(source="arch nasdaq dataset", url="https://github.com/bashtage/arch (arch/data/nasdaq)",
                       commit="d3e858fc1c99932bb6936cbaf0d1b45b136266e5", licence=reg["SPX"]["licence"])
    reg["GOOG"].update(source="backtesting.py test data", url="https://github.com/kernc/backtesting.py",
                       commit="ca2e2611621e472542ba90f7243a1fa06a7d7108",
                       licence="AGPL-3.0 (repository LICENSE.md); data licence not stated")
    reg["VIX"].update(source="study cache s_VIX.csv (Cboe daily history format)", url="study cache "
                      "(x1_implied_vol; original download URL not recorded; cdn.cboe.com blocked 2026-11-29)",
                      commit=None, licence="Cboe data terms (not reviewed): research use only", tick=0.01)
    reg["EURUSD_1H"] = dict(id="EURUSD_1H", symbol="EURUSD", kind="bt_eurusd", session="FX_NY17", tick=0.00001,
                            point_value=None, asset_class="fx_spot", sector="fx",
                            name="EUR/USD 1h 2017-2018 (backtesting.py test data, 5,000 bars)",
                            source="backtesting.py test data", url="https://github.com/kernc/backtesting.py",
                            commit="ca2e2611621e472542ba90f7243a1fa06a7d7108",
                            licence=reg["GOOG"]["licence"], adjustment="none")
    reg["EURUSD_15M"] = dict(id="EURUSD_15M", symbol="EURUSD", kind="mt5_eurusd", session="FX_NY17",
                             tick=0.00001, point_value=None, asset_class="fx_spot", sector="fx",
                             name="EUR/USD 15m 2022-10 .. 2023-10 (MT5 export in smart-money-concepts tests)",
                             source="smart-money-concepts test data",
                             url="https://github.com/joshyattridge/smart-money-concepts",
                             commit="1b62fd6c41e1f508e7ed76831a039fa4c82d42f6",
                             licence="MIT (repository LICENSE, code); data licence not stated", adjustment="none")
    reg["EURUSD_D"] = dict(id="EURUSD_D", symbol="EURUSD", kind="tv", file="pine_oanda_eurusd_1d_full_history",
                           session="FX_NY17", tick=0.00001, point_value=None, asset_class="fx_spot", sector="fx",
                           name="OANDA:EURUSD daily 2002-2026, TradingView export (OHLC only)",
                           source="lorentzian-classification parity baselines (TradingView export)",
                           url="https://github.com/artificial-intelligence-edge/lorentzian-classification",
                           commit="128c6b42664e443d159c899c797f9a09dd556cb9",
                           licence="MIT (code); TradingView/OANDA data terms apply: research use only",
                           adjustment="none")
    reg["BTCUSD_CB_D"] = dict(id="BTCUSD_CB_D", symbol="BTCUSD", kind="tv",
                              file="pine_coinbase_btcusd_1d_limited_history", session="CRYPTO_24x7", tick=0.01,
                              point_value=1.0, asset_class="crypto_spot", sector="crypto",
                              name="COINBASE:BTCUSD daily, TradingView export (OHLC only)",
                              source=reg["EURUSD_D"]["source"], url=reg["EURUSD_D"]["url"],
                              commit=reg["EURUSD_D"]["commit"], licence=reg["EURUSD_D"]["licence"],
                              adjustment="none")
    return reg


def _tfs_for(spec: dict) -> Dict[str, str]:
    """Which output timeframes to build and from what base: {tf: base}."""
    k = spec["kind"]
    if k in ("nql", "bitstamp", "sk1m"):
        return {tf: "1m" for tf in TFS}
    if k == "cme":
        sp = session_spec(spec["session"])
        on_hour = all(((a - sp["offset_min"]) % 60) == 0 for a, _ in sp["rel_segments"])
        if on_hour:
            return {"1m": "1m", "5m": "1m", "15m": "1m", "1h": "vendor_1h", "4h": "vendor_1h",
                    "1D": "vendor_1h"}
        return {"1m": "1m", "5m": "1m", "15m": "1m", "1h": "1m", "4h": "1m", "1D": "vendor_1h"}
    if k in ("bt_eurusd",):
        return {"1h": "base", "4h": "base", "1D": "base"}
    if k == "mt5_eurusd":
        return {"15m": "base", "1h": "base", "4h": "base", "1D": "base"}
    return {"1D": "base"}


# ----------------------------------------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------------------------------------
def _write(df: pd.DataFrame, path: str):
    tmp = path + ".tmp"
    df.to_csv(tmp, index=False, compression={"method": "gzip", "compresslevel": 6, "mtime": 0})
    os.replace(tmp, path)


def _write_flags(time_ms, flags, path: str):
    m = flags != 0
    _write(pd.DataFrame({"time": np.asarray(time_ms)[m], "flags": flags[m]}), path)


def _flag_summary(flags: np.ndarray) -> dict:
    return {nm: int(((flags & b) != 0).sum()) for b, nm in FLAG_NAMES.items() if ((flags & b) != 0).any()}


def _spx_splice(raw: str, log) -> (pd.DataFrame, dict):
    a, ia = read_daily_csv("arch/arch/data/sp500/sp500.csv.gz", "Date", "%m/%d/%Y", "US_CASH", raw=raw)
    b, ib = read_daily_csv("study_cache/x1_pos_data/spx/g1.csv", "Date", None, "US_CASH", raw=raw)
    c, ic = read_daily_csv("study_cache/x1_iv_data/spx3.csv", "Date", None, "US_CASH", raw=raw)
    info = {"parts": [ia, ib, ic], "overlap_checks": []}

    def ov(x, y, nm):
        m = x.merge(y, on="time", suffixes=("_x", "_y"))
        if not len(m):
            return {"pair": nm, "overlap": 0}
        d = np.abs(m[["open_x", "high_x", "low_x", "close_x"]].to_numpy()
                   - m[["open_y", "high_y", "low_y", "close_y"]].to_numpy())
        return {"pair": nm, "overlap_days": int(len(m)), "max_abs_diff": round(float(d.max()), 6),
                "share_close_within_0.01": round(float(np.mean(d[:, 3] <= 0.011)), 4)}
    o1, o2 = ov(a, b, "arch_sp500 vs g1"), ov(b, c, "g1 vs spx3")
    info["overlap_checks"] = [o1, o2]
    ok = all(x.get("share_close_within_0.01", 0) >= 0.99 for x in (o1, o2))
    info["spliced"] = bool(ok)
    if not ok:
        log(f"SPX overlap check failed {o1} {o2}: keeping arch part only")
        return a, info
    out = pd.concat([a, b[b.time > a.time.max()], c[c.time > b.time.max()]], ignore_index=True)
    # Yahoo-format files carry no real SPX volume before ~1950; here volume exists in all parts.
    return out.reset_index(drop=True), info


def build(only: Optional[List[str]] = None, raw: str = None, out: str = None, log=print) -> dict:
    raw = raw or RAW
    out = out or DATA
    os.makedirs(os.path.join(out, "qc"), exist_ok=True)
    reg = dataset_registry()
    ids = [i for i in reg if (not only or i in only)]
    results = {}
    for rid in ids:
        t0 = _time.time()
        spec = reg[rid]
        try:
            res = _build_one(spec, raw, out, log)
        except FileNotFoundError as e:
            log(f"[{rid}] SKIPPED: missing raw file {e}")
            res = {"status": "missing_raw", "error": str(e)}
        res["build_seconds"] = round(_time.time() - t0, 1)
        results[rid] = res
        with open(os.path.join(out, "qc", f"{rid}.qc.json"), "w") as f:
            json.dump(res, f, indent=1, default=str)
        log(f"[{rid}] {res.get('status')} in {res['build_seconds']} s")
    return results


def _excluded_mask(t, windows) -> np.ndarray:
    m = np.zeros(len(t), bool)
    for w in windows:
        a = pd.Timestamp(w["from"]).value // 10**6 if w.get("from") else -2**62
        b = pd.Timestamp(w["to"]).value // 10**6 if w.get("to") else 2**62
        m |= (t >= a) & (t <= b)
    return m


def _build_one(spec: dict, raw: str, out: str, log) -> dict:
    rid, kind, sess, tick = spec["id"], spec["kind"], spec["session"], spec.get("tick")
    res = {"id": rid, "spec": {k: v for k, v in spec.items()}, "files": {}, "excluded_windows": [],
           "notes": []}
    plan = _tfs_for(spec)
    bases: Dict[str, pd.DataFrame] = {}
    if kind == "cme":
        m1, i1 = read_cme(rid, "1min", raw)
        h1, ih = read_cme(rid, "1h", raw)
        bases["1m"], bases["vendor_1h"] = m1, h1
        res["read"] = {"1m": i1, "vendor_1h": ih}
        # vendor 4h / daily: alignment documentation only
        for kd in ("4h", "daily"):
            try:
                x, _ = read_cme(rid, kd, raw)
                fr = session_frame(x.time.to_numpy(), "CME_GLOBEX" if sess == "CME_GLOBEX" else sess)
                res.setdefault("vendor_alignment", {})[kd] = {
                    "bars": int(len(x)), "first": _iso(x.time.iloc[0]),
                    "modal_open_utc_hhmm": _utc(x.time).strftime("%H:%M").value_counts().head(3).to_dict(),
                    "modal_session_rel_minute": pd.Series(fr["rel"]).value_counts().head(3).to_dict()}
            except FileNotFoundError:
                pass
        res["vendor_1h_vs_1m"] = vendor_consistency(m1, h1, "1h", tick)
    elif kind == "nql":
        bases["1m"], res["read"] = read_nql(raw)
    elif kind == "bitstamp":
        bases["1m"], res["read"] = read_bitstamp(raw)
        od = bitstamp_outages(raw)
        big = od[od.duration_minutes >= 240]
        res["excluded_windows"] = [{"from": _iso(r.start_timestamp * 1000), "to": _iso(r.end_timestamp * 1000),
                                    "reason": f"source provenance: {r.flag} ({int(r.duration_minutes)} min)"}
                                   for r in big.itertuples()]
        res["notes"].append(f"{len(od)} outage/zero-volume periods >= 60 min listed by the source; the "
                            f"{len(big)} periods >= 4 h are marked excluded (flag bit 128).")
    elif kind == "sk1m":
        d, info = read_sk_1m(spec["file"], raw)
        bases["1m"], res["read"] = d, info
        if rid == "MNQ_SK":
            on = np.abs(d.close / 0.25 - np.round(d.close / 0.25)) < 1e-6
            # first trading day whose bars are all on the tick grid marks the start of real MNQ data
            fr = session_frame(d.time.to_numpy(), sess)
            share = pd.Series(on.to_numpy()).groupby(fr["tday"].to_numpy()).mean()
            real = share[share > 0.999]
            first_real = real.index.min()
            cut = d.time[(fr["tday"] >= first_real).to_numpy()].min()
            res["excluded_windows"].append({"from": _iso(d.time.min()), "to": _iso(cut - 1),
                                            "reason": "off the 0.25 tick grid: NDX-derived synthetic rows "
                                                      "(same values as mnq_ndx_jan_feb_2026.csv)"})
            res["notes"].append(f"on-grid share before {_iso(cut)}: "
                                f"{float(on[d.time < cut].mean()):.4f}; after: {float(on[d.time >= cut].mean()):.4f}")
    elif kind == "daily":
        if rid == "SPX":
            bases["base"], res["read"] = _spx_splice(raw, log)
        elif rid == "IXIC":
            bases["base"], res["read"] = read_daily_csv("arch/arch/data/nasdaq/nasdaq.csv.gz", "Date",
                                                        "%m/%d/%Y", "US_CASH", raw=raw)
        elif rid == "GOOG":
            bases["base"], res["read"] = read_daily_csv("backtesting.py/backtesting/test/GOOG.csv",
                                                        "Unnamed: 0", None, "US_CASH", raw=raw)
        elif rid == "VIX":
            bases["base"], res["read"] = read_daily_csv(
                "study_cache/x1_iv_data/s_VIX.csv", "DATE", "%m/%d/%Y", "US_CASH",
                cols={"open": "OPEN", "high": "HIGH", "low": "LOW", "close": "CLOSE", "volume": None}, raw=raw)
    elif kind == "bt_eurusd":
        bases["base"], res["read"] = read_bt_eurusd(raw)
    elif kind == "mt5_eurusd":
        bases["base"], res["read"] = read_mt5_eurusd15(raw)
    elif kind == "tv":
        bases["base"], res["read"] = read_epoch_csv(
            f"lorentzian-classification/tests/parity/baselines/{spec['file']}.csv", "s", raw)
    else:
        raise ValueError(kind)

    # QC on the bases
    is_fut = spec.get("asset_class") == "futures"
    pre_drop = CLEAN_DROP if is_fut else F_EXCLUDED     # bars removed before aggregating derived timeframes
    base_qc, base_flags = {}, {}
    for bk, bdf in bases.items():
        btf = {"1m": "1m", "vendor_1h": "1h"}.get(bk)
        if btf is None:
            btf = "1D" if kind in ("daily", "tv") else ("1h" if kind == "bt_eurusd" else "15m")
        q, fl = qc_frame(bdf, btf, sess, tick, f"{rid}:{bk}", futures=is_fut)
        base_qc[bk], base_flags[bk] = q, fl
    res["qc_base"] = base_qc

    # Data-driven exclusions: thin (deferred or expiring) contract runs touching the start or end of a file
    if is_fut:
        for bk, q in base_qc.items():
            for r in q.get("thin_tdays", {}).get("runs_ge3", []):
                if not (r["touches_start"] or r["touches_end"]):
                    continue
                bt = bases[bk].time.to_numpy()
                tdb = session_frame(bt, sess)["tday"].to_numpy()
                a = int(bt[tdb >= np.datetime64(pd.Timestamp(r["from"]))].min())
                b = int(bt[tdb <= np.datetime64(pd.Timestamp(r["to"]))].max())
                w = {"from": None if r["touches_start"] else _iso(a), "to": None if r["touches_end"] else _iso(b),
                     "reason": f"thin contract segment at the {'start' if r['touches_start'] else 'end'} of the "
                               f"{bk} file: {r['days']} consecutive thin trading days {r['from']}..{r['to']} "
                               f"(median day volume {r['median_volume_ratio']:.3f} x file median; updater "
                               f"contract {spec.get('updater_contract')})", "basis": bk}
                if w["from"] is None and w["to"] is None:
                    continue
                res["excluded_windows"].append(w)
    if kind == "cme":
        offs = base_qc["vendor_1h"].get("off_contract_share", 0.0)
        if offs > EXCLUDE_VENDOR_1H_OFFCONTRACT_SHARE:
            res["vendor_1h_status"] = "excluded"
            res["notes"].append(f"vendor 1h EXCLUDED: off-contract share {offs:.4f} > "
                                f"{EXCLUDE_VENDOR_1H_OFFCONTRACT_SHARE} (pre-declared rule); 1h/4h/1D rebuilt "
                                f"from the cleaned 1m file")
            plan = {tf: ("1m" if b == "vendor_1h" else b) for tf, b in plan.items()}
        else:
            res["vendor_1h_status"] = "used"
    res["plan"] = plan
    # Build outputs
    for tf, bk in plan.items():
        bdf = bases[bk]
        fl = base_flags[bk].copy()
        if res["excluded_windows"]:
            fl[_excluded_mask(bdf.time.to_numpy(), res["excluded_windows"])] |= F_EXCLUDED
        src_tf = {"1m": "1m", "vendor_1h": "1h"}.get(bk, None)
        if bk == "base":
            src_tf = {"daily": "1D", "tv": "1D", "bt_eurusd": "1h", "mt5_eurusd": "15m"}[kind]
        if src_tf == tf:
            odf, oflags = bdf, fl
        else:
            # drop the bars that clean=True would drop before aggregating (futures: off-contract, excluded,
            # stale; other assets: excluded windows only)
            keep = (fl & pre_drop) == 0
            src = bdf.loc[keep].reset_index(drop=True)
            odf = resample(src, tf, sess)
            qx, oflags = qc_frame(odf, tf, sess, tick, f"{rid}:{tf}", futures=is_fut)
            if res["excluded_windows"]:
                oflags[_excluded_mask(odf.time.to_numpy(), res["excluded_windows"])] |= F_EXCLUDED
            pf, pinfo = _partial_flags(src.time.to_numpy(), odf.time.to_numpy(), tf, sess, TF_MIN[src_tf])
            oflags[pf] |= F_PARTIAL
            res.setdefault("qc_derived", {})[tf] = {k: qx[k] for k in qx if k in (
                "bars", "start", "end", "ohlc_inconsistent", "coverage", "holes", "off_contract_bars",
                "out_of_template_bars")}
            res["qc_derived"][tf]["level_shift_count"] = qx["level_shifts"]["count"]
            res["qc_derived"][tf]["partial_bars"] = pinfo
        fpath = os.path.join(out, f"{rid}_{tf}.csv.gz")
        _write(odf[["time", "open", "high", "low", "close", "volume"]], fpath)
        flpath = os.path.join(out, "qc", f"{rid}_{tf}.flags.csv.gz")
        _write_flags(odf.time.to_numpy(), oflags, flpath)
        res["files"][tf] = {"path": os.path.relpath(fpath, VALID), "derived_from": bk,
                            "bars": int(len(odf)), "start": _iso(odf.time.iloc[0]) if len(odf) else None,
                            "end": _iso(odf.time.iloc[-1]) if len(odf) else None, "sha256": _sha256(fpath),
                            "flag_counts": _flag_summary(oflags)}
        if kind == "cme" and tf in ("4h", "1D"):
            res.setdefault("vendor_alignment_check", {})[tf] = _vendor_compare(rid, odf, tf, sess, tick, raw)
    if kind == "cme" and res.get("vendor_1h_status") == "excluded":
        # keep the excluded vendor 1h file loadable on request (load(id, '1h_vendor', allow_excluded=True)),
        # with its flags, so the exclusion can be audited or overridden explicitly (never by default)
        vdf, vfl = bases["vendor_1h"], base_flags["vendor_1h"].copy()
        if res["excluded_windows"]:
            vfl[_excluded_mask(vdf.time.to_numpy(), res["excluded_windows"])] |= F_EXCLUDED
        fpath = os.path.join(out, f"{rid}_1h_vendor.csv.gz")
        _write(vdf[["time", "open", "high", "low", "close", "volume"]], fpath)
        _write_flags(vdf.time.to_numpy(), vfl, os.path.join(out, "qc", f"{rid}_1h_vendor.flags.csv.gz"))
        res["files"]["1h_vendor"] = {
            "path": os.path.relpath(fpath, VALID), "derived_from": "vendor_1h", "bars": int(len(vdf)),
            "start": _iso(vdf.time.iloc[0]), "end": _iso(vdf.time.iloc[-1]), "sha256": _sha256(fpath),
            "flag_counts": _flag_summary(vfl), "status": "excluded",
            "reason": f"off-contract share {base_qc['vendor_1h'].get('off_contract_share')} > "
                      f"{EXCLUDE_VENDOR_1H_OFFCONTRACT_SHARE} (pre-declared rule); clean=True drops the flagged "
                      f"bars, but other contamination below the detection threshold may remain"}
    res["status"] = "built"
    return res


def _partial_flags(src_t, out_t, tf, sess, src_step_min):
    """Flag derived bars aggregated from < 50% of the source bars a typical bar of that file has, relative to
    the template-open time inside the bin (relative rule, so sparse products are not flagged everywhere)."""
    if len(out_t) == 0 or len(src_t) == 0:
        return np.zeros(len(out_t), bool), {}
    b = bin_start(src_t, tf, sess)
    cnt = pd.Series(1, index=b).groupby(level=0).sum().reindex(out_t).fillna(0).to_numpy()
    sp = session_spec(sess)
    if tf == "1D":
        expected = np.full(len(out_t), sp["open_minutes_per_day"] / src_step_min)
    else:
        step = TF_MIN[tf] * MS
        g0, cum = _open_minute_cum(int(out_t[0]), int(out_t[-1]) + step, sess)
        i0 = ((out_t - g0) // MS).astype("int64")
        i1 = np.minimum(i0 + TF_MIN[tf], len(cum) - 1)
        expected = (cum[i1] - cum[i0]) / src_step_min
    ratio = np.where(expected > 0, cnt / np.maximum(expected, 1e-9), np.nan)
    med = float(np.nanmedian(ratio)) if np.isfinite(ratio).any() else float("nan")
    pf = np.isfinite(ratio) & (ratio < 0.5 * med)
    return pf, {"count": int(pf.sum()), "median_source_coverage": round(med, 4),
                "rule": "source bars in the bin < 50% of the file's median source coverage"}


def _vendor_compare(rid, odf, tf, sess, tick, raw):
    """Compare our session-aware 4h / 1D bars with the vendor's own 4h / daily files (alignment evidence)."""
    try:
        v, _ = read_cme(rid, "4h" if tf == "4h" else "daily", raw)
    except FileNotFoundError:
        return {"vendor_file": None}
    tol = (tick or 1e-9) / 2
    if tf == "4h":
        m = odf.merge(v, on="time", suffixes=("_a", "_v"))
        key = "time"
    else:
        # vendor daily is stamped 00:00 UTC of a calendar date; match on our trading day
        ta = session_frame(odf.time.to_numpy(), sess)["tday"].dt.strftime("%Y-%m-%d").to_numpy()
        tv = _utc(v.time).strftime("%Y-%m-%d")
        m = odf.assign(k=ta).merge(v.assign(k=tv), on="k", suffixes=("_a", "_v"))
        key = "trading day (ours) = vendor stamp date"
    if not len(m):
        return {"matched": 0, "key": key}
    eq = (np.abs(m[["open_a", "high_a", "low_a", "close_a"]].to_numpy()
                 - m[["open_v", "high_v", "low_v", "close_v"]].to_numpy()) <= tol).all(axis=1)
    out = {"key": key, "ours": int(len(odf)), "vendor": int(len(v)), "matched": int(len(m)),
           "share_ohlc_equal": round(float(eq.mean()), 4),
           "share_volume_equal": round(float(np.mean(m["volume_a"] == m["volume_v"])), 4)}
    if (~eq).any():
        tt = m["time_a"] if "time_a" in m else m["time"]
        out["mismatch_by_month"] = {k: int(x) for k, x in pd.Series(1, index=_utc(tt[~eq].to_numpy())
                                    .strftime("%Y-%m")).groupby(level=0).sum().items()}
    return out


# ----------------------------------------------------------------------------------------------------------
# Post-build analyses: rolls, cross-source checks, catalog
# ----------------------------------------------------------------------------------------------------------
def _read_out(rid, tf, out):
    p = os.path.join(out, f"{rid}_{tf}.csv.gz")
    if not os.path.exists(p):
        return None
    d = pd.read_csv(p, dtype={"time": "int64"})
    fp = os.path.join(out, "qc", f"{rid}_{tf}.flags.csv.gz")
    fl = pd.read_csv(fp, dtype={"time": "int64", "flags": "int64"}) if os.path.exists(fp) else None
    d["flags"] = 0
    if fl is not None and len(fl):
        d = d.drop(columns="flags").merge(fl, on="time", how="left")
        d["flags"] = d["flags"].fillna(0).astype("int64")
    return d


MICRO_OF = {"MES": "ES", "MNQ": "NQ", "MYM": "YM", "M2K": "RTY", "MGC": "GC", "SIL": "SI", "MHG": "HG",
            "MCL": "CL", "QM": "CL", "MNG": "NG", "QG": "NG", "M6E": "6E", "E7": "6E", "M6B": "6B", "M6A": "6A"}
# New York clock times at which scheduled US releases / the cash open / FOMC can gap adjacent bars genuinely.
# A jump between adjacent bars opening at one of these times is not accepted as evidence of a contract switch.
NEWS_NY_HHMM = {"08:30", "09:30", "10:00", "10:30", "14:00", "14:30", "16:00"}
SWITCH_RULE = ("candidate: |open - previous close| >= 3 local median bar ranges and >= 4 ticks, neither bar "
               "off-contract or stale, and persistent (median close of the next 10 bars on the new side by >= 50% "
               "of the jump). Evidence: adjacent_bar_jump (no time gap between the bars and not at a US news / "
               "cash-open clock time; a continuous auction does not jump between adjacent bars), volume_regime "
               "(median volume of the next 46 bars / previous 46 bars > 5 or < 0.2: switch into or out of a thin "
               "contract), reference_step (ES: ES-SPX daily basis step; NQ: vendor NQ - back-adjusted NQL "
               "offset step), same_bar_as_confirmed_parent (micro / mini sibling), residual_vs_ES_market_move (US "
               "index roots), sibling_offset_step (R10: a persistent step in the close offset of two same-underlying "
               "siblings = exactly one of them switched; the step is its size). confirmed = at least one piece "
               "of evidence and not rejected by a reference; rejected_by_reference = the reference shows no step.")


def _switch_scan(d: pd.DataFrame, tick: float, tf: str) -> List[dict]:
    """Persistent level jumps in an unadjusted series (time, open, high, low, close, volume, flags)."""
    n = len(d)
    if n < 30:
        return []
    t = d["time"].to_numpy()
    o, h, l, c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    v = d["volume"].to_numpy(dtype="float64")
    fl = d["flags"].to_numpy() if "flags" in d else np.zeros(n, "int64")
    rng = h - l
    gmed = float(np.nanmedian(rng[rng > 0])) if np.any(rng > 0) else 0.0
    med = pd.Series(rng).rolling(201, min_periods=20, center=True).median().to_numpy()
    med = np.where(np.isfinite(med) & (med > 0), med, gmed)
    gap = np.r_[np.nan, o[1:] - c[:-1]]
    gn = gap / np.where(med > 0, med, np.nan)
    bad = (fl & (F_OFF_CONTRACT | F_STALE)) != 0
    cand = (np.abs(gn) >= 3.0) & (np.abs(gap) >= 4 * (tick or 0.0)) & ~bad & ~np.r_[False, bad[:-1]]
    step = TF_MIN[tf] * MS
    ny = _utc(t).tz_convert("America/New_York").strftime("%H:%M")
    W, K = 46, 10
    out = []
    for i in np.flatnonzero(cand):
        if i < 2 or i > n - 3:
            continue
        pm = float(np.median(c[i:i + K]))
        if not (np.sign(pm - c[i - 1]) == np.sign(gap[i]) and abs(pm - c[i - 1]) >= 0.5 * abs(gap[i])):
            continue
        vb = float(np.nanmedian(v[max(0, i - W):i])) if np.isfinite(v[max(0, i - W):i]).any() else np.nan
        va = float(np.nanmedian(v[i:i + W])) if np.isfinite(v[i:i + W]).any() else np.nan
        vr = va / vb if (np.isfinite(vb) and vb > 0) else np.nan
        adjacent = bool(t[i] - t[i - 1] == step)
        news = ny[i] in NEWS_NY_HHMM
        # a jump across a data hole (missing template time, or > 74 h between bars) is a price change over the
        # hole; volume on either side of a hole is not comparable, so it cannot confirm a switch
        hole = bool((fl[i] & F_GAP_BEFORE) != 0 or (t[i] - t[i - 1]) > 74 * 3_600_000)
        ev = []
        if adjacent and not news:
            ev.append("adjacent_bar_jump")
        if np.isfinite(vr) and (vr > 5 or vr < 0.2) and not hole:
            ev.append("volume_regime")
        out.append({"i": int(i), "time": _iso(t[i]), "t_ms": int(t[i]), "gap_points": round(float(gap[i]), 6),
                    "gap_pct": round(float(100 * gap[i] / c[i - 1]), 4), "gap_med_ranges": round(float(gn[i]), 2),
                    "median_range_points": round(float(med[i]), 6), "adjacent": adjacent, "ny_time": ny[i],
                    "news_clock": bool(news), "across_data_hole": hole,
                    "hours_since_prev_bar": round(float((t[i] - t[i - 1]) / 3.6e6), 2),
                    "volume_ratio_after_before": None if not np.isfinite(vr) else round(vr, 4), "evidence": ev})
    return out


def _ref_es_spx(out: str) -> Optional[pd.DataFrame]:
    """Daily ES - SPX basis at the 16:00 New York close (ES 1h bar opening 15:00 NY vs SPX daily close)."""
    es, spx = _read_out("ES", "1h", out), _read_out("SPX", "1D", out)
    if es is None or spx is None:
        return None
    ts = _utc(es.time).tz_convert("America/New_York")
    x = es.loc[(ts.hour == 15) & (ts.minute == 0)].copy()
    x["d"] = _utc(x.time).tz_convert("America/New_York").strftime("%Y-%m-%d")
    spx = spx.assign(d=_utc(spx.time).tz_convert("America/New_York").strftime("%Y-%m-%d"))
    m = x.merge(spx[["d", "close"]], on="d", suffixes=("_f", "_c"))
    if not len(m):
        return None
    m["basis"] = m.close_f - m.close_c
    # window end = the 16:00 NY close of that day (bar open 15:00 + 1 h)
    m["t_end"] = m["time"] + 60 * MS
    return m[["d", "t_end", "close_f", "close_c", "basis"]].reset_index(drop=True)


def _ref_nq_nql(out: str) -> Optional[pd.DataFrame]:
    nq, nql = _read_out("NQ", "1h", out), _read_out("NQL", "1h", out)
    if nq is None or nql is None:
        return None
    m = nq.merge(nql, on="time", suffixes=("_v", "_l"))
    if not len(m):
        return None
    m["offset"] = m.close_v - m.close_l
    return m[["time", "close_v", "close_l", "offset"]].reset_index(drop=True)


def _ref_check(root: str, e: dict, refs: dict) -> Optional[dict]:
    """Reference evidence for a candidate switch at e['t_ms']: the step of the reference spread across it."""
    if root == "ES" and refs.get("ES") is not None:
        r = refs["ES"]
        before = r[r.t_end <= e["t_ms"]]
        after = r[r.t_end > e["t_ms"]]
        if not len(before) or not len(after):
            return None
        b0, b1 = before.iloc[-1], after.iloc[0]
        if (b1.t_end - b0.t_end) > 5 * 86_400_000:
            return None
        stepv = float(b1.basis - b0.basis)
        return {"reference": "ES - SPX daily basis at the 16:00 NY close", "from_day": b0.d, "to_day": b1.d,
                "basis_before": round(float(b0.basis), 3), "basis_after": round(float(b1.basis), 3),
                "step_points": round(stepv, 3)}
    if root == "NQ" and refs.get("NQ") is not None:
        r = refs["NQ"]
        tt = r.time.to_numpy()
        k = int(np.searchsorted(tt, e["t_ms"]))
        if k < 5 or k + 5 > len(r) or abs(int(tt[k]) - e["t_ms"]) > 6 * 3_600_000:
            return None
        ob = float(np.median(r.offset.to_numpy()[k - 5:k]))
        oa = float(np.median(r.offset.to_numpy()[k:k + 5]))
        return {"reference": "vendor NQ - back-adjusted NQL, 1h closes (median of 5 bars each side)",
                "offset_before": round(ob, 3), "offset_after": round(oa, 3), "step_points": round(oa - ob, 3)}
    return None


def _scan_root(root: str, out: str, refs: dict) -> dict:
    ins = INSTR[root]
    tick = ins["tick"]
    res = {"files_scanned": {}, "events": []}
    d1h, d1m = _read_out(root, "1h", out), _read_out(root, "1m", out)
    if d1h is None:
        return res
    qp = os.path.join(out, "qc", f"{root}.qc.json")
    src_1h = "1m"
    if os.path.exists(qp):
        with open(qp) as fh:
            src_1h = json.load(fh).get("files", {}).get("1h", {}).get("derived_from", "1m")
    ev = _switch_scan(d1h, tick, "1h")
    for e in ev:
        e["found_in"] = [f"1h ({'vendor 1h file' if src_1h == 'vendor_1h' else 'built from 1m'})"]
    res["files_scanned"]["1h"] = {"bars": int(len(d1h)), "source": src_1h, "candidates": len(ev)}
    # the 1m file can switch at other times than the vendor 1h file: scan it at 1h resolution as well
    if d1m is not None and src_1h == "vendor_1h":
        keep = (d1m["flags"].to_numpy() & CLEAN_DROP) == 0
        h1 = resample(d1m.loc[keep].reset_index(drop=True), "1h", ins["session"])
        h1["flags"] = 0
        e2 = _switch_scan(h1, tick, "1h")
        res["files_scanned"]["1m_as_1h"] = {"bars": int(len(h1)), "candidates": len(e2)}
        for e in e2:
            dup = [x for x in ev if abs(x["t_ms"] - e["t_ms"]) <= 3_600_000]
            if dup:
                dup[0]["found_in"].append("1m file (aggregated to 1h)")
            else:
                e["found_in"] = ["1m file (aggregated to 1h) only"]
                ev.append(e)
    dv = _read_out(root, "1h_vendor", out)
    if dv is not None:
        e3 = _switch_scan(dv, tick, "1h")
        res["files_scanned"]["1h_vendor (excluded variant)"] = {"bars": int(len(dv)), "candidates": len(e3)}
        for e in e3:
            dup = [x for x in ev if abs(x["t_ms"] - e["t_ms"]) <= 3_600_000]
            if dup:
                dup[0]["found_in"].append("vendor 1h file (excluded variant)")
            else:
                e["found_in"] = ["vendor 1h file (excluded variant) only"]
                ev.append(e)
    for e in ev:
        r = _ref_check(root, e, refs)
        e["reference"] = r
        e["status"] = "candidate"
        if r is not None:
            stp = r["step_points"]
            if np.sign(stp) == np.sign(e["gap_points"]) and abs(stp) >= 0.5 * abs(e["gap_points"]):
                e["evidence"].append("reference_step")
            elif abs(stp) < 0.3 * abs(e["gap_points"]):
                e["status"] = "rejected_by_reference"
        if e["status"] == "candidate" and e["evidence"]:
            e["status"] = "confirmed"
        # size: the reference step when there is one; else the raw jump (adjacent bars: true move ~ +/- 1 median
        # range; session-open bars: includes the genuine session gap)
        if r is not None and "reference_step" in e["evidence"]:
            e["size_points"], e["size_basis"] = r["step_points"], "reference step"
        else:
            e["size_points"] = e["gap_points"]
            e["size_basis"] = ("raw jump between adjacent bars (+/- about 1 median range)" if e["adjacent"]
                               else "raw jump at a session open (includes the genuine gap)")
    # references can show a switch the jump filter missed (e.g. a weekend open where the spread is < 3 ranges)
    if root in refs and refs[root] is not None and root == "ES":
        r = refs["ES"]
        db = r.basis.diff().to_numpy()
        thr = 0.0025 * r.close_f.to_numpy()
        t1 = d1h.time.to_numpy()
        o, c = d1h.open.to_numpy(), d1h.close.to_numpy()
        for k in np.flatnonzero(np.abs(db) >= thr):
            a, b = int(r.t_end.iloc[k - 1]), int(r.t_end.iloc[k])
            if any(a < x["t_ms"] <= b and "reference_step" in x["evidence"] for x in ev):
                continue
            idx = np.flatnonzero((t1 >= a) & (t1 < b))
            idx = idx[idx > 0]
            if not len(idx):
                continue
            g = o[idx] - c[idx - 1]
            j = int(idx[np.argmax(np.abs(g))])
            gj = float(o[j] - c[j - 1])
            e = {"i": j, "time": _iso(t1[j]), "t_ms": int(t1[j]), "gap_points": round(gj, 6),
                 "gap_pct": round(100 * gj / c[j - 1], 4), "adjacent": bool(t1[j] - t1[j - 1] == 60 * MS),
                 "hours_since_prev_bar": round(float((t1[j] - t1[j - 1]) / 3.6e6), 2),
                 "evidence": ["reference_step"], "found_in": ["ES-SPX basis step (largest jump in the window)"],
                 "reference": {"reference": "ES - SPX daily basis at the 16:00 NY close", "from_day": r.d.iloc[k - 1],
                               "to_day": r.d.iloc[k], "step_points": round(float(db[k]), 3)},
                 "status": "confirmed" if np.sign(gj) == np.sign(db[k]) and abs(gj) >= 0.5 * abs(db[k])
                 else "candidate", "size_points": round(float(db[k]), 3), "size_basis": "reference step"}
            ev.append(e)
    for e in ev:
        e.pop("i", None)
    res["events"] = sorted(ev, key=lambda x: x["t_ms"])
    return res


def _locate_1m(root: str, ev: List[dict], out: str) -> None:
    """Find, for each 1h-level event, the 1m bar of the root's 1m file that carries the jump (time_1m)."""
    d1m = _read_out(root, "1m", out)
    if d1m is None or not len(d1m):
        for e in ev:
            e["time_1m"] = None
        return
    tm, om, cm = d1m.time.to_numpy(), d1m.open.to_numpy(), d1m.close.to_numpy()
    for e in ev:
        if e["t_ms"] < tm[0] or e["t_ms"] > tm[-1]:
            e["time_1m"] = None
            continue
        # R10 2026-12-03: a switch at a session open (the 1h event follows a break) is the first 1m bar of that
        # session. The largest-jump search below can pick a later off-contract toggle when the genuine session gap
        # runs against the switch (M2K 2026-03-08: open gap -27 points, switch +13.6, search picked 22:26).
        if not e.get("adjacent", True) and (e.get("hours_since_prev_bar") or 0) > 1:
            k = int(np.searchsorted(tm, e["t_ms"]))
            if 0 < k < len(tm) and tm[k] < e["t_ms"] + 3_600_000 and (tm[k] - tm[k - 1]) > 30 * MS:
                e["gap_1m_points"] = round(float(om[k] - cm[k - 1]), 6)
                e["time_1m"] = _iso(tm[k])
                e["time_1m_rule"] = "first 1m bar of the session (switch at a session open)"
                continue
        idx = np.flatnonzero((tm >= e["t_ms"] - 3_600_000) & (tm < e["t_ms"] + 3_600_000))
        idx = idx[idx > 0]
        if not len(idx):
            e["time_1m"] = None
            continue
        g = om[idx] - cm[idx - 1]
        j = int(idx[np.argmax(g * np.sign(e["size_points"]))])     # largest jump in the switch direction
        gj = float(om[j] - cm[j - 1])
        e["gap_1m_points"] = round(gj, 6)
        e["time_1m"] = _iso(tm[j]) if (np.sign(gj) == np.sign(e["size_points"]) and
                                        abs(gj) >= 0.5 * abs(e["size_points"])) else None


US_INDEX_PEERS = ["NQ", "YM", "RTY", "MES", "MNQ", "MYM", "M2K"]
RESID_CONFIRM_PCT, RESID_REJECT_PCT = 0.45, 0.25


def _es_residual(res: dict, out: str) -> None:
    """US equity-index contracts: remove the market move measured on ES at the same bar. ES's own switch table is
    confirmed by the ES-SPX basis, so ES's genuine move at a bar = its jump minus its switch size (if any).
    residual% = jump% - beta * ES genuine move% (beta from 1h close-to-close returns). A quarterly carry is about
    0.6-1.1% of price for these contracts; genuine weekend-gap residuals measured here are <= 0.35%.
    |residual| >= RESID_CONFIRM_PCT with the jump's sign confirms; |residual| < RESID_REJECT_PCT rejects."""
    es = _read_out("ES", "1h", out)
    if es is None or "ES" not in res:
        return
    tE = es.time.to_numpy()
    oE, cE = es.open.to_numpy(), es.close.to_numpy()
    gE = pd.Series(np.r_[np.nan, 100 * (oE[1:] / cE[:-1] - 1)], index=tE)
    rE = pd.Series(np.r_[np.nan, np.diff(np.log(cE))], index=tE)
    esw = {e["t_ms"]: 100 * e["size_points"] / (e["gap_points"] / (e["gap_pct"] / 100)) for e in res["ES"]["events"]
           if e["status"] == "confirmed" and e.get("gap_pct")}

    def es_move(t):
        if t not in gE.index or not np.isfinite(gE.loc[t]):
            return None
        return float(gE.loc[t] - esw.get(t, 0.0))
    for root in US_INDEX_PEERS:
        if root not in res:
            continue
        d = _read_out(root, "1h_vendor", out)      # the longer series when the vendor 1h was excluded
        if d is None:
            d = _read_out(root, "1h", out)
        if d is None:
            continue
        d = d[(d["flags"].to_numpy() & CLEAN_DROP) == 0].reset_index(drop=True)
        t, o, c = d.time.to_numpy(), d.open.to_numpy(), d.close.to_numpy()
        rX = pd.Series(np.r_[np.nan, np.diff(np.log(c))], index=t)
        j = pd.concat([rX, rE], axis=1, join="inner").dropna()
        j = j[(j.abs() < 0.03).all(axis=1)]
        beta = float(np.cov(j.iloc[:, 0], j.iloc[:, 1])[0, 1] / np.var(j.iloc[:, 1])) if len(j) > 100 else 1.0
        res[root]["beta_vs_ES_1h"] = round(beta, 3)
        evs = res[root]["events"]
        known = {e["t_ms"] for e in evs}
        # bars where ES switched: the peers may have switched at the same bar without passing the jump filter
        pos = {int(x): k for k, x in enumerate(t)}
        for tsw in esw:
            if tsw in known or tsw not in pos or pos[tsw] == 0:
                continue
            k = pos[tsw]
            gp = 100 * (o[k] / c[k - 1] - 1)
            evs.append({"time": _iso(tsw), "t_ms": int(tsw), "gap_points": round(float(o[k] - c[k - 1]), 6),
                        "gap_pct": round(float(gp), 4), "adjacent": bool(t[k] - t[k - 1] == 3_600_000),
                        "hours_since_prev_bar": round(float((t[k] - t[k - 1]) / 3.6e6), 2), "evidence": [],
                        "found_in": ["bar of a confirmed ES switch"], "status": "candidate", "reference": None,
                        "size_points": round(float(o[k] - c[k - 1]), 6), "size_basis": "raw jump"})
        for e in evs:
            m = es_move(e["t_ms"])
            if m is None or e["status"] == "rejected_by_reference":
                continue
            resid = e["gap_pct"] - beta * m
            e["es_residual"] = {"es_genuine_move_pct": round(m, 4), "beta": round(beta, 3),
                                "residual_pct": round(resid, 4)}
            pc = e["gap_points"] / (e["gap_pct"] / 100) if e["gap_pct"] else None
            if abs(resid) >= RESID_CONFIRM_PCT and np.sign(resid) == np.sign(e["gap_pct"]):
                e["evidence"].append("residual_vs_ES_market_move")
                if e["status"] == "candidate":
                    e["status"] = "confirmed"
                if "reference_step" not in e["evidence"] and pc:
                    e["size_points"] = round(float(pc * resid / 100), 6)
                    e["size_basis"] = "jump minus beta x ES genuine move"
            elif abs(resid) < RESID_REJECT_PCT and "reference_step" not in e["evidence"]:
                e["status"] = "conflicting_evidence" if e["status"] == "confirmed" else "rejected_by_reference"
                e["reject_reason"] = "the jump is the market move measured on ES"
        res[root]["events"] = sorted(evs, key=lambda x: x["t_ms"])


SIB_STEP_PCT, SIB_K, SIB_W = 0.25, 5, 46


def _sibling_offset_steps(res: dict, out: str) -> dict:
    """R10 2026-12-03. Same-underlying siblings (SAME_UNDERLYING: e.g. RTY/M2K, GC/MGC) quote the same price. While
    both follow the same contract month their 1h closes agree within a few ticks, so a persistent step in
    offset = close_small - close_big means that exactly ONE of them changed contract at that bar, and the step is a
    clean measure of that switch's size (the other root stayed on one contract across the step). Default 1h files,
    clean bars only. Step: |median of the next SIB_K common bars - median of the previous SIB_K| >= SIB_STEP_PCT %
    of price and >= 4 ticks of the coarser contract, with the step bar itself on the new side and the bar before on
    the old side (the NQ-NQL detector).
      matched    a confirmed event of one root in (previous common bar - 1 h, step bar + 1 h] with the consistent sign
                 and 0.5-2x the size: evidence 'sibling_offset_step' is added and, unless the event already has a
                 reference-step size, the step becomes its size (size_basis 'sibling offset step vs X').
      added      no event in either root, and exactly one root's 1h volume regime changes at the step (median volume
                 of the next SIB_W bars / previous SIB_W > 5 or < 0.2): a confirmed event is added to that root.
      unattributed / ambiguous   reported only.
    Limitations: an excursion shorter than SIB_K bars (an undetected off-contract run) is not seen; a switch made by
    both siblings at the same bar leaves no step (that is the normal case and needs no reconciliation)."""
    diag: Dict[str, list] = {}
    for big, small in SAME_UNDERLYING:
        if big not in res or small not in res:
            continue
        frames = {}
        for r in (big, small):
            d = _read_out(r, "1h", out)
            if d is None or not len(d):
                break
            frames[r] = d[(d["flags"].to_numpy() & CLEAN_DROP) == 0].reset_index(drop=True)
        if len(frames) < 2:
            continue
        m = frames[big][["time", "close"]].merge(frames[small][["time", "close"]], on="time", suffixes=("_b", "_s"))
        if len(m) < 4 * SIB_K:
            continue
        tt = m.time.to_numpy()
        off = (m.close_s - m.close_b).to_numpy()
        px = m.close_b.to_numpy()
        min_step = 4 * max(INSTR[big]["tick"], INSTR[small]["tick"])     # >= 4 ticks of the coarser contract
        steps = []
        for i in range(SIB_K, len(off) - SIB_K):
            b, a = float(np.median(off[i - SIB_K:i])), float(np.median(off[i:i + SIB_K]))
            s = a - b
            if abs(s) >= max(SIB_STEP_PCT / 100 * px[i], min_step) and abs(off[i] - b) >= 0.5 * abs(s) and \
                    abs(off[i - 1] - b) < 0.5 * abs(s):
                steps.append((i, b, a, s))
        rows = []
        for i, b, a, s in steps:
            t0, t1 = int(tt[i - 1]), int(tt[i])
            row = {"time": _iso(t1), "previous_common_bar": _iso(t0), "offset_before": round(b, 4),
                   "offset_after": round(a, 4), "step_points": round(s, 4)}
            hit = {}
            for r, sg in ((big, -np.sign(s)), (small, np.sign(s))):
                hit[r] = [e for e in res[r]["events"] if e["status"] == "confirmed"
                          and t0 - 3_600_000 < e["t_ms"] <= t1 + 3_600_000 and np.sign(e["size_points"]) == sg
                          and 0.5 * abs(s) <= abs(e["size_points"]) <= 2 * abs(s)]
            if hit[big] and hit[small]:
                row["attribution"] = "ambiguous (events in both roots)"
            elif hit[big] or hit[small]:
                r = big if hit[big] else small
                e = hit[r][0]
                row["attribution"] = f"matched {r} event {e['time']}"
                e.setdefault("evidence", []).append("sibling_offset_step")
                if not str(e.get("size_basis", "")).startswith("reference step"):
                    e["own_size_estimate"] = e.get("own_size_estimate", e.get("size_points"))
                    e["size_points"] = round(float(s if r == small else -s), 6)
                    e["size_basis"] = f"sibling offset step vs {small if r == big else big}"
            else:
                vr = {}
                for r in (big, small):
                    f = frames[r]
                    ft, fv = f.time.to_numpy(), f.volume.to_numpy(dtype="float64")
                    j = int(np.searchsorted(ft, t0, side="right"))       # first own bar after the last common old bar
                    if j < SIB_W // 4 or j >= len(ft) - SIB_W // 4:
                        vr[r] = None
                        continue
                    vb, va = np.nanmedian(fv[max(0, j - SIB_W):j]), np.nanmedian(fv[j:j + SIB_W])
                    vr[r] = float(va / vb) if np.isfinite(vb) and vb > 0 and np.isfinite(va) else None
                row["volume_ratio_after_before"] = {k: (None if v is None else round(v, 4)) for k, v in vr.items()}
                reg = [r for r in (big, small) if vr[r] is not None and (vr[r] > 5 or vr[r] < 0.2)]
                if len(reg) == 1:
                    r = reg[0]
                    f = frames[r]
                    ft, fo, fc = f.time.to_numpy(), f.open.to_numpy(), f.close.to_numpy()
                    j = int(np.searchsorted(ft, t0, side="right"))
                    gp = float(fo[j] - fc[j - 1])
                    other = small if r == big else big
                    ev = {"time": _iso(ft[j]), "t_ms": int(ft[j]), "gap_points": round(gp, 6),
                          "gap_pct": round(100 * gp / fc[j - 1], 4), "adjacent": bool(ft[j] - ft[j - 1] == 3_600_000),
                          "hours_since_prev_bar": round(float((ft[j] - ft[j - 1]) / 3.6e6), 2),
                          "volume_ratio_after_before": round(vr[r], 4),
                          "evidence": ["sibling_offset_step", "volume_regime"],
                          "found_in": [f"{small} - {big} 1h close offset step (R10 sibling check)"],
                          "status": "confirmed",
                          "reference": {"reference": f"{small} - {big} 1h close offset (median of {SIB_K} common bars "
                                                     f"each side); {other} stayed on one contract",
                                        "offset_before": round(b, 4), "offset_after": round(a, 4),
                                        "step_points": round(s, 4)},
                          "size_points": round(float(s if r == small else -s), 6),
                          "size_basis": f"sibling offset step vs {other}"}
                    res[r]["events"].append(ev)
                    res[r]["events"].sort(key=lambda x: x["t_ms"])
                    row["attribution"] = f"added {r} switch {ev['time']} (volume regime one-sided)"
                else:
                    row["attribution"] = "unattributed"
            rows.append(row)
        diag[f"{big}_vs_{small}"] = rows
    return diag


def analyze_rolls(out: str = None) -> dict:
    """Contract-switch (roll stitch) table for every CME root, from the unadjusted vendor series.
    Rule: SWITCH_RULE. Micro / mini siblings inherit a confirmed parent switch at the same bar when their own
    jump is within 50% of the parent's in percent, and the parent's reference-step size when it has one. Then the
    sibling offset check (_sibling_offset_steps, R10) adds switches that one sibling made and the other did not.
    Also reports the reference series used (ES-SPX, NQ-NQL, sibling offsets)."""
    out = out or DATA
    refs = {"ES": _ref_es_spx(out), "NQ": _ref_nq_nql(out)}
    res: Dict[str, dict] = {"rule": SWITCH_RULE}
    for root in INSTR:
        res[root] = _scan_root(root, out, refs)
    _es_residual(res, out)
    for small, big in MICRO_OF.items():
        if small not in res or big not in res:
            continue
        pconf = [e for e in res[big]["events"] if e["status"] == "confirmed"]
        for e in res[small]["events"]:
            if e["status"] not in ("candidate", "confirmed"):
                continue
            for p in pconf:
                if abs(p["t_ms"] - e["t_ms"]) <= 3_600_000 and np.sign(p["gap_pct"]) == np.sign(e["gap_pct"]) \
                        and abs(e["gap_pct"] - p["gap_pct"]) <= 0.5 * abs(p["gap_pct"]):
                    if e["status"] == "candidate":
                        e["evidence"].append("same_bar_as_confirmed_parent")
                        e["status"] = "confirmed"
                    e["parent"] = big
                    # R10 2026-12-03: siblings that switch at the same bar switch between the same two contracts,
                    # so the parent's clean reference-step size replaces the sibling's own estimate even when the
                    # sibling was already confirmed by another rule (before: MNQ kept its 'jump minus beta x ES'
                    # sizes, about 25 points below NQ's NQL-reference sizes in June and September 2025).
                    if p.get("size_basis") == "reference step" and e.get("size_basis") != "reference step":
                        e["own_size_estimate"] = e.get("size_points")
                        e["size_points"], e["size_basis"] = p["size_points"], f"reference step of {big}"
                    break
    res["sibling_offset_steps"] = _sibling_offset_steps(res, out)
    for root in INSTR:
        _locate_1m(root, res[root]["events"], out)
        evs = res[root]["events"]
        for e in evs:
            # a jump seen only in an excluded vendor file (e.g. GC's interleaved 1h) is not a roll of any file
            # that load() serves by default; it stays available for load(id, '1h_vendor', adjust='panama')
            if e["status"] == "confirmed" and e.get("found_in") and \
                    all("excluded variant" in x for x in e["found_in"]):
                e["status"] = "confirmed_in_excluded_file"
        res[root]["summary"] = {k: int(sum(1 for e in evs if e["status"] == k))
                                for k in ("confirmed", "confirmed_in_excluded_file", "candidate",
                                          "rejected_by_reference", "conflicting_evidence")}
    # reference diagnostics
    if refs["ES"] is not None:
        r = refs["ES"]
        db = r.basis.diff()
        res["ES_vs_SPX"] = {"days": int(len(r)), "start": r.d.iloc[0], "end": r.d.iloc[-1],
                            "basis_steps_ge_0.25pct": [{"from_day": r.d.iloc[k - 1], "to_day": r.d.iloc[k],
                                                        "step_points": round(float(db.iloc[k]), 3)}
                                                       for k in np.flatnonzero(np.abs(db.to_numpy()) >=
                                                                               0.0025 * r.close_f.to_numpy())],
                            "median_abs_daily_basis_change_points": round(float(np.nanmedian(np.abs(db))), 3)}
    if refs["NQ"] is not None:
        r = refs["NQ"]
        offs = r.offset.to_numpy()
        steps = []
        for i in range(5, len(offs) - 5):
            b, a = np.median(offs[i - 5:i]), np.median(offs[i:i + 5])
            if abs(a - b) >= 0.0025 * r.close_v.iloc[i] and abs(offs[i] - b) >= 0.5 * abs(a - b) and \
                    abs(offs[i - 1] - b) < 0.5 * abs(a - b):
                steps.append({"time": _iso(r.time.iloc[i]), "offset_before": round(float(b), 2),
                              "offset_after": round(float(a), 2), "step_points": round(float(a - b), 2)})
        vend = {e["time"] for e in res["NQ"]["events"] if e["status"] == "confirmed"}
        for s in steps:
            s["vendor_switch_at_same_bar"] = s["time"] in vend
        res["NQ_vs_NQL"] = {"overlap_bars": int(len(r)), "start": _iso(r.time.iloc[0]), "end": _iso(r.time.iloc[-1]),
                            "offset_steps": steps,
                            "note": "offset = vendor NQ (unadjusted) - NQL (back-adjusted). Steps with a vendor jump "
                                    "at the same bar are vendor switches; steps without one are NQL's own roll "
                                    "dates (the back-adjustment constant changes)."}
    return res


def cross_checks(raw: str = None, out: str = None) -> dict:
    raw, out = raw or RAW, out or DATA
    cc: Dict[str, dict] = {}

    def eqshare(a, b, tick, key="time"):
        m = a.merge(b, on=key, suffixes=("_a", "_b"))
        if not len(m):
            return {"overlap": 0}
        tol = (tick or 1e-9) / 2
        e = (np.abs(m[["open_a", "high_a", "low_a", "close_a"]].to_numpy()
                    - m[["open_b", "high_b", "low_b", "close_b"]].to_numpy()) <= tol).all(axis=1)
        return {"overlap_bars": int(len(m)), "share_ohlc_equal": round(float(e.mean()), 4),
                "share_close_equal": round(float(np.mean(np.abs(m.close_a - m.close_b) <= tol)), 4),
                "median_abs_close_diff_ticks": round(float(np.median(np.abs(m.close_a - m.close_b)) / (tick or 1)), 3),
                "volume_ratio_median": round(float(np.nanmedian(m.volume_a / m.volume_b.replace(0, np.nan))), 4)}
    # second source vs CME repo (same vendor?)
    for sk, cme in (("MES_SK", "MES"), ("MGC_SK", "MGC"), ("SIL_SK", "SIL"), ("MNQ_SK", "MNQ")):
        a, b = _read_out(sk, "1m", out), _read_out(cme, "1m", out)
        if a is not None and b is not None:
            r = eqshare(a, b, INSTR[cme]["tick"])
            # daily volume after the CME file's last thin-free day (does the second source follow another contract?)
            fa = session_frame(a.time.to_numpy(), "CME_GLOBEX")["tday"]
            fb = session_frame(b.time.to_numpy(), "CME_GLOBEX")["tday"]
            va = a.volume.groupby(fa.to_numpy()).sum()
            vb = b.volume.groupby(fb.to_numpy()).sum()
            j = pd.concat({"second_source": va, "cme_repo": vb}, axis=1, sort=True).dropna()
            r["daily_volume_last_10_common_tdays"] = {str(k.date()): [int(x), int(y)] for k, (x, y) in
                                                      j.tail(10).iterrows()}
            cc[f"{sk}_vs_{cme}"] = r
    # same underlying, different contract size (symbol-change support)
    for big, small in SAME_UNDERLYING:
        a, b = _read_out(big, "1m", out), _read_out(small, "1m", out)
        if a is None or b is None:
            continue
        cc[f"{big}_vs_{small}_1m"] = eqshare(a, b, max(INSTR[big]["tick"], INSTR[small]["tick"]))
    # BTC 1h rebuilt from Bitstamp 1m vs the study's btc_1h.csv
    p = os.path.join(raw, "study_cache", "classic_tools", "btc_1h.csv")
    b1 = _read_out("BTC", "1h", out)
    if os.path.exists(p) and b1 is not None:
        s = pd.read_csv(p)
        s = pd.DataFrame({"time": _ms(pd.to_datetime(s.datetime)), "open": s.open, "high": s.high, "low": s.low,
                          "close": s.close, "volume": s.volume})
        cc["BTC_1h_vs_study_btc_1h"] = eqshare(b1, s, 0.01)
    # 1-second ('tick') files aggregated to 1m vs the vendor 1m (bar-label check)
    for sym in ("6E", "MBT"):
        try:
            tp = _glob1(os.path.join(raw, "study_cache", "smt_ticks", f"{sym}_tick_*.csv"))
        except FileNotFoundError:
            continue
        tk = pd.read_csv(tp)
        tkd = _std(pd.DataFrame({"time": _ms(pd.to_datetime(tk.datetime, format="ISO8601")), "open": tk.open,
                                 "high": tk.high, "low": tk.low, "close": tk.close, "volume": tk.volume}))
        agg = resample(tkd, "1m", "CRYPTO_24x7", anchor="clock")
        v1 = _read_out(sym, "1m", out)
        if v1 is not None:
            r = eqshare(agg, v1, INSTR[sym]["tick"])
            r["volume_share_equal"] = round(float(np.mean(agg.merge(v1, on="time").pipe(
                lambda m: m.volume_x == m.volume_y))), 4)
            agg2 = agg.assign(time=agg.time + MS)      # alternative: labels at bar close
            r["share_ohlc_equal_if_vendor_labels_were_bar_close"] = eqshare(agg2, v1, INSTR[sym]["tick"]).get(
                "share_ohlc_equal")
            cc[f"{sym}_1s_to_1m_vs_vendor_1m"] = r
    # timezone / bar-label sanity across independent sources: return correlation at lags -1, 0, +1 bars. A
    # correct alignment peaks at lag 0; a one-bar labelling or time-zone error moves the peak to +/-1.
    def lagcorr(a, b, step_ms, nm):
        if a is None or b is None:
            return
        ra = pd.Series(np.log(a.close.to_numpy() / a.open.to_numpy()), index=a.time.to_numpy())
        rb = pd.Series(np.log(b.close.to_numpy() / b.open.to_numpy()), index=b.time.to_numpy())
        res = {}
        for lag in (-1, 0, 1):
            x = pd.concat([ra, rb.rename(lambda t: t - lag * step_ms)], axis=1, join="inner").dropna()
            res[str(lag)] = round(float(x.corr().iloc[0, 1]), 4) if len(x) > 30 else None
        res["n_lag0"] = int(len(pd.concat([ra, rb], axis=1, join="inner").dropna()))
        res["peak_lag"] = max((k for k in ("-1", "0", "1") if res[k] is not None), key=lambda k: res[k],
                              default=None)
        cc[f"tz_{nm}"] = res
    lagcorr(_read_out("NQ", "1h", out), _read_out("NQL", "1h", out), 3_600_000, "NQ_vendor_vs_NQL_1h")
    lagcorr(_read_out("NQ", "1m", out), _read_out("MNQ_SK", "1m", out), MS, "NQ_vs_MNQ_SK_1m")
    lagcorr(_read_out("ES", "1m", out), _read_out("MES_SK", "1m", out), MS, "ES_vs_MES_SK_1m")
    lagcorr(_read_out("BTC", "1D", out), _read_out("BTCUSD_CB_D", "1D", out), 86_400_000,
            "BTC_bitstamp_vs_coinbase_tv_1D")
    lagcorr(_read_out("BTC", "1h", out), _read_out("MBT", "1h", out), 3_600_000, "BTC_spot_vs_MBT_1h")
    # ES daily (session open 18:00 NY) vs SPX cash (09:30 NY): same trading day key
    es, spx = _read_out("ES", "1D", out), _read_out("SPX", "1D", out)
    if es is not None and spx is not None:
        ka = session_frame(es.time.to_numpy(), "CME_GLOBEX")["tday"].dt.strftime("%Y-%m-%d").to_numpy()
        kb = _utc(spx.time).tz_convert("America/New_York").strftime("%Y-%m-%d")
        a = pd.Series(np.log(es.close.to_numpy()), index=ka).diff()
        b = pd.Series(np.log(spx.close.to_numpy()), index=kb).diff()
        x = pd.concat([a, b], axis=1, join="inner").dropna()
        cc["tz_ES_1D_vs_SPX_1D_close_to_close"] = {
            "n": int(len(x)), "corr_same_tday": round(float(x.corr().iloc[0, 1]), 4),
            "note": "close-to-close log returns keyed by trading day; rolls not removed"}
    return cc


SPEC_TESTS = {1: "Historical testing", 2: "Out-of-sample testing", 3: "Walk-forward testing",
              4: "Parameter sensitivity", 5: "Different market regimes", 6: "Different volatility conditions",
              7: "Different sessions", 8: "Different instruments", 9: "Different timeframes", 10: "Bar Replay",
              11: "Real-time behaviour", 12: "Missing-volume conditions", 13: "Data-gap conditions",
              14: "Symbol changes", 15: "Session-boundary behaviour"}


def _spec_support(rid: str, r: dict) -> dict:
    """Which spec section 20.1 tests a dataset can support (Y), support partially (P) or cannot (N)."""
    files = r.get("files", {})
    intraday = [tf for tf in files if tf in ("1m", "5m", "15m", "1h")]
    span = 0.0
    for tf in ("1m", "1h", "1D"):
        if tf in files and files[tf].get("start") and files[tf].get("end"):
            span = max(span, (pd.Timestamp(files[tf]["end"]) - pd.Timestamp(files[tf]["start"])).days)
    has_vol = any(q.get("has_volume") for q in r.get("qc_base", {}).values())
    s = {}
    s[1] = "Y"
    s[2] = "Y" if span >= 365 else ("P" if span >= 60 else "N")
    s[3] = "Y" if span >= 730 else ("P" if span >= 180 else "N")
    s[4] = "Y"
    s[5] = "Y" if span >= 1000 else ("P" if span >= 180 else "N")
    s[6] = "Y" if span >= 365 else "P"
    s[7] = "Y" if intraday else "N"
    s[8] = "P"            # meaningful only across datasets: see the catalog matrix
    s[9] = "Y" if len(files) >= 4 else ("P" if len(files) >= 2 else "N")
    s[10] = "N"           # TradingView Bar Replay cannot be reproduced from files (needs TradingView itself)
    s[11] = "P" if "1m" in files else "N"   # intrabar update simulation from 1m (1s for 6E/MBT); no live feed
    s[12] = "Y" if not has_vol else "P"
    s[13] = "Y" if any(q.get("holes", {}).get("count", 0) > 0 for q in r.get("qc_base", {}).values()) else "P"
    s[14] = "P"
    s[15] = "Y" if intraday else "N"
    return {str(k): v for k, v in s.items()}


def write_catalog(results: dict, rolls: dict, cc: dict, path: str = None) -> dict:
    path = path or CATALOG_PATH
    reg = dataset_registry()
    old = {}
    if os.path.exists(path):
        try:
            with open(path) as f:
                old = json.load(f).get("datasets", {})
        except Exception:
            old = {}
    cat = {"schema": "apexdata catalog v1",
           "generated_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "builder": "apex/validation/python/apexdata.py build",
           "file_format": "gzip CSV: time (UTC epoch ms of the bar open; 1D = nominal session open), open, high, "
                          "low, close, volume (NaN when absent). Flags sidecar data/qc/<ID>_<tf>.flags.csv.gz.",
           "flag_bits": {str(b): nm for b, nm in FLAG_NAMES.items()},
           "clean_drops": [FLAG_NAMES[b] for b in FLAG_NAMES if CLEAN_DROP & b],
           "exclusion_rules": {
               "vendor_1h_offcontract_share_gt": EXCLUDE_VENDOR_1H_OFFCONTRACT_SHARE,
               "thin_run_at_file_edge": ">= 3 consecutive thin trading days touching the start or end of a file",
               "derived_files": "built only from base bars that pass clean (futures) / outside excluded windows"},
           "sessions": {k: {kk: vv for kk, vv in session_spec(k).items() if kk != "key"} for k in SESSIONS},
           "spec_tests": {str(k): v for k, v in SPEC_TESTS.items()},
           "cross_checks": cc,
           "roll_analysis": {k: v for k, v in rolls.items() if k not in INSTR},
           "datasets": {}}
    ids = list(reg) if not results else [i for i in reg if i in results or i in old]
    for rid in ids:
        r = results.get(rid)
        if r is None:
            cat["datasets"][rid] = old.get(rid, {})
            continue
        spec = reg[rid]
        files = {}
        for tf, f in r.get("files", {}).items():
            f = dict(f)
            f["status"] = f.get("status", "ok")
            files[tf] = f
        st = "built" if files else r.get("status", "missing_raw")
        qb = r.get("qc_base", {})

        def _short(q):
            keys = ("bars", "start", "end", "span_days", "monotonic_strict", "nan_prices", "nonpositive_prices",
                    "ohlc_inconsistent", "tick_check", "has_volume", "zero_volume_share", "zero_volume_longest_run_bars",
                    "out_of_template_bars", "template_check", "off_contract_bars", "off_contract_share",
                    "inout_single_bars", "inout_single_bars_unflagged", "stale_bars", "off_contract_by_month",
                    "off_contract_median_volume", "all_bars_median_volume")
            x = {k: q[k] for k in keys if k in q}
            if "coverage" in q:
                x["coverage"] = {k: v for k, v in q["coverage"].items() if k not in ("partial_tdays", "missing_tdays")}
                x["coverage"]["missing_tdays"] = q["coverage"].get("missing_tdays", [])[:15]
                x["coverage"]["partial_tdays"] = q["coverage"].get("partial_tdays", [])[:15]
            if "holes" in q:
                x["holes"] = q["holes"]
            if "thin_tdays" in q:
                x["thin_tdays"] = {"count": q["thin_tdays"]["count"], "runs_ge3": q["thin_tdays"].get("runs_ge3")}
            if "level_shifts" in q:
                x["level_shift_count"] = q["level_shifts"]["count"]
            return x
        evs = rolls.get(rid, {}).get("events", [])
        ckeys = ("status", "time", "time_1m", "size_points", "size_basis", "gap_points", "gap_pct",
                 "gap_med_ranges", "adjacent", "ny_time", "hours_since_prev_bar", "volume_ratio_after_before",
                 "evidence", "found_in", "reference", "parent", "es_residual", "reject_reason", "own_size_estimate",
                 "time_1m_rule")
        ok_st = ("confirmed", "confirmed_in_excluded_file")
        rr = [{k: e.get(k) for k in ckeys if k in e} for e in evs if e.get("status") in ok_st]
        rc = [{k: e.get(k) for k in ckeys if k in e} for e in evs if e.get("status") not in ok_st]
        entry = {k: spec.get(k) for k in ("id", "symbol", "name", "asset_class", "sector", "source", "url", "commit",
                                          "licence", "session", "tick", "point_value", "adjustment",
                                          "updater_contract", "note")}
        entry["session_desc"] = SESSIONS[spec["session"]]["desc"]
        entry["exchange_tz"] = SESSIONS[spec["session"]]["tz"]
        ph = [dict(w, post_hoc=True) for w in POST_HOC_EXCLUDED.get(rid, [])]       # R10, applied by load()
        entry.update(status=st, files=files, excluded_windows=list(r.get("excluded_windows", [])) + ph,
                     notes=r.get("notes", []), read=r.get("read"), plan=r.get("plan"),
                     vendor_1h_status=r.get("vendor_1h_status"), vendor_1h_vs_1m=r.get("vendor_1h_vs_1m"),
                     vendor_alignment_check=r.get("vendor_alignment_check"),
                     qc={k: _short(v) for k, v in qb.items()},
                     qc_derived=r.get("qc_derived"),
                     rolls=rr, roll_candidates=rc,
                     roll_scan=rolls.get(rid, {}).get("files_scanned"),
                     spec_test_support=_spec_support(rid, r))
        cat["datasets"][rid] = entry
    with open(path, "w") as f:
        json.dump(cat, f, indent=1, default=str)
    _CAT_CACHE.pop("c", None)
    return cat


# ----------------------------------------------------------------------------------------------------------
# Loader API
# ----------------------------------------------------------------------------------------------------------
_CAT_CACHE: dict = {}


def catalog() -> dict:
    if "c" not in _CAT_CACHE:
        with open(CATALOG_PATH) as f:
            _CAT_CACHE["c"] = json.load(f)
    return _CAT_CACHE["c"]


def datasets(kind: Optional[str] = None) -> List[str]:
    c = catalog()["datasets"]
    return [k for k, v in c.items() if kind is None or v.get("asset_class") == kind or v.get("sector") == kind]


def meta(symbol: str) -> dict:
    """Metadata of a dataset id (e.g. 'ES', 'NQL', 'BTC', 'SPX')."""
    c = catalog()["datasets"]
    if symbol not in c:
        raise KeyError(f"unknown dataset {symbol!r}; known: {sorted(c)}")
    m = dict(c[symbol])
    m["session_template"] = session_spec(m["session"]) if m.get("session") else None
    return m


def load(symbol: str, tf: str, source: Optional[str] = None, flags: bool = False, clean: bool = False,
         adjust: Optional[str] = None, tz: Optional[str] = None, start=None, end=None,
         allow_excluded: bool = False, data_dir: Optional[str] = None, drop_thin: bool = False) -> pd.DataFrame:
    """Load a standardised OHLCV frame.

    symbol  dataset id from datasets() ('ES', 'NQL', 'BTC', 'GC', 'SPX', ...). source='SK' selects the
            second-source id f'{symbol}_SK' where one exists.
    tf      one of 1m 5m 15m 1h 4h 1D (what exists for the id: see meta(id)['files']).
    flags   add the 'flags' bitmask column (see FLAG_NAMES).
    clean   drop bars flagged off_contract, excluded or stale (implies flags). 'excluded' includes the R10
            post-hoc windows in POST_HOC_EXCLUDED (applied here, not in the flag sidecar files). The flags are
            OFFLINE quality filters: off_contract / stale use the next bar, thin_day uses the whole trading day's
            and the whole file's volume. Use them to select a sample, never as real-time features.
    adjust  None (raw, default) or 'panama': add each confirmed switch's size (new - old contract, see
            meta(id)['rolls']) to all earlier bars. Uses the switch minute found in the 1m file for files built
            from 1m and the 1h switch bar for files built from the vendor 1h file. Sizes from a reference step
            (ES-SPX basis, NQ-NQL offset, a sibling's offset) are clean; raw-jump sizes carry about +/- 1 median
            bar range of genuine movement; 'jump minus beta x ES' sizes disagreed between same-bar siblings by up to
            about 0.2% of price (R10: YM/MYM 83 points on 2026-03-15), so adjusted levels far before such a switch
            can be off by that much. On '1h_vendor' files (excluded) the roll table is NOT validated: R10 found
            YM's wrong (see DATA_CATALOG.md section 5.5), so a warning is issued. Roots in PANAMA_CAVEATS (M2K,
            YM, RTY 1h_vendor, GC, SI, SIL, CL) have tables that are incomplete or doubtful: a warning names the
            problem. The adjustment is additive in points, so it shifts levels but distorts percentage returns
            of the old segments (use raw data within one contract for return or round-number tests).
    drop_thin  also drop bars of thin trading days (deferred or expiring contract followed by the vendor).
    tz      add a 'ts' column in this time zone (default UTC). 'time' stays UTC epoch ms of the bar open.
    allow_excluded  required to load a file whose catalog status is 'excluded'.
    """
    rid = f"{symbol}_{source}" if source else symbol
    m = meta(rid)
    fi = m.get("files", {}).get(tf)
    if fi is None:
        raise KeyError(f"{rid} has no {tf} file; available: {sorted(m.get('files', {}))}")
    if fi.get("status") == "excluded" and not allow_excluded:
        raise PermissionError(f"{rid} {tf} is excluded: {fi.get('reason')}. Pass allow_excluded=True.")
    base = data_dir or DATA
    df = pd.read_csv(os.path.join(base, f"{rid}_{tf}.csv.gz"), dtype={"time": "int64"})
    if flags or clean or drop_thin:
        fp = os.path.join(base, "qc", f"{rid}_{tf}.flags.csv.gz")
        fl = pd.read_csv(fp, dtype={"time": "int64", "flags": "int64"}) if os.path.exists(fp) else \
            pd.DataFrame({"time": [], "flags": []})
        df = df.merge(fl, on="time", how="left")
        df["flags"] = df["flags"].fillna(0).astype("int64")
        ph = [w for w in POST_HOC_EXCLUDED.get(rid, []) if tf in w["tfs"]]
        if ph:              # R10 post-hoc exclusions: flagged 'excluded' here, so clean=True drops them
            mk = _excluded_mask(df["time"].to_numpy(), ph)
            df.loc[mk, "flags"] = df.loc[mk, "flags"].to_numpy() | F_EXCLUDED
        if clean:
            df = df[(df["flags"] & CLEAN_DROP) == 0].reset_index(drop=True)
        if drop_thin:
            df = df[(df["flags"] & F_THIN_DAY) == 0].reset_index(drop=True)
    if adjust == "panama":
        import warnings
        if tf == "1h_vendor":
            warnings.warn(f"{rid} 1h_vendor: roll table of an excluded vendor file is not validated (R10 found "
                          f"YM's 2025 entries wrong); treat panama-adjusted levels as unreliable", stacklevel=2)
        for tfs, txt in PANAMA_CAVEATS.get(rid, []):
            if tfs is None or tf in tfs:
                warnings.warn(f"{rid} {tf} adjust='panama' (R10 caveat): {txt}", stacklevel=2)
        st_ok = ("confirmed", "confirmed_in_excluded_file") if tf == "1h_vendor" else ("confirmed",)
        rolls = [r for r in m.get("rolls", []) if r.get("status") in st_ok]
        if not rolls:
            raise ValueError(f"{rid}: no confirmed roll table; adjust='panama' unavailable")
        from_1m = fi.get("derived_from") == "1m"
        adj = np.zeros(len(df))
        for r in rolls:
            when = r.get("time_1m") if from_1m else r.get("time")
            if when is None:      # this switch is not present in the file this timeframe was built from
                continue
            rt = pd.Timestamp(when).value // 10**6
            tfb = tf.split("_")[0]                      # '1h_vendor' -> '1h'
            if not (tfb == "1m" or (tfb == "1h" and not from_1m)):
                # bin containing the switch: earlier bins are adjusted; that bin itself is mixed and is left as is
                rt = int(bin_start(np.array([rt], dtype="int64"), tfb, m["session"])[0])
            adj[df["time"].to_numpy() < rt] += r["size_points"]
        for c in ("open", "high", "low", "close"):
            df[c] = df[c] + adj
    elif adjust is not None:
        raise ValueError("adjust must be None or 'panama'")
    def _bound_ms(x) -> int:          # naive = UTC; tz-aware Timestamps are converted (R10: these used to raise)
        ts = pd.Timestamp(x)
        ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
        return int(ts.value // 10**6)
    if start is not None:
        df = df[df["time"] >= _bound_ms(start)]
    if end is not None:
        df = df[df["time"] <= _bound_ms(end)]
    df = df.reset_index(drop=True)
    ts = _utc(df["time"].to_numpy())
    df["ts"] = ts.tz_convert(tz) if tz else ts
    df.attrs["meta"] = {k: m.get(k) for k in ("id", "symbol", "tick", "point_value", "session", "asset_class",
                                              "status", "adjustment")}
    return df


AUX_NAMES = ["BTCUSDT_FUNDING", "COT_ES", "COT_NQ", "VOL_INDICES"]
_VOL_FILES = {"VIX": "s_VIX", "VIX1D": "s_VIX1D", "VIX9D": "s_VIX9D", "VIX3M": "s_VIX3M", "VVIX": "s_VVIX",
              "SKEW": "s_SKEW", "OVX": "s_OVX", "GVZ": "s_GVZ"}


def load_aux(name: str, raw: str = None) -> pd.DataFrame:
    """Auxiliary non-OHLCV series read from the raw study cache (AUX_NAMES):
    'BTCUSDT_FUNDING'  Binance BTCUSDT perpetual funding, 8-hourly, 2019-09 .. 2026-06 (public GitHub CSV)
    'COT_ES'           CFTC legacy Commitments of Traders, E-mini S&P 500, weekly 2006-2026 (as-of Tuesday,
                       published the following Friday). 'time' = the as-of date; join on 'time_available'
                       (conservative: the Monday after the as-of Tuesday, 00:00 New York) to avoid look-ahead
    'COT_NQ'           CFTC Traders in Financial Futures rows, NASDAQ-100 consolidated, weekly 2022-2026 (same
                       'time' / 'time_available' convention as COT_ES). 'time_available' follows the normal
                       schedule only: during US government shutdowns (2018-12 .. 2019-01 and 2025-10 .. 2025-11;
                       general knowledge, unverified) reports were published weeks late, so those weeks must be
                       dropped or lagged further (R10).
    'VOL_INDICES'      daily closes of VIX, VIX1D, VIX9D, VIX3M, VVIX, SKEW, OVX, GVZ (Cboe history format) and
                       Deribit DVOL (BTC). Column 'time' = 16:15 New York of the date for Cboe series = the earliest
                       time the close is known; use it, not the date, to avoid look-ahead."""
    raw = raw or RAW
    if name == "VOL_INDICES":
        base = os.path.join(raw, "study_cache", "x1_iv_data")
        cols = []
        for nm, fn in _VOL_FILES.items():
            fp = os.path.join(base, fn + ".csv")
            if not os.path.exists(fp):
                continue
            d = pd.read_csv(fp)
            cc = "CLOSE" if "CLOSE" in d.columns else nm
            cols.append(pd.Series(d[cc].astype(float).to_numpy(),
                                  index=pd.to_datetime(d["DATE"], format="%m/%d/%Y"), name=nm))
        fp = os.path.join(base, "dvol2.csv")
        if os.path.exists(fp):
            d = pd.read_csv(fp)
            cols.append(pd.Series(d["Deribit_DVOL_4pm_ET"].astype(float).to_numpy(),
                                  index=pd.to_datetime(d["Date"]), name="DVOL_4pm_ET"))
        w = pd.concat(cols, axis=1).sort_index()
        avail = (w.index + pd.Timedelta(hours=16, minutes=15)).tz_localize("America/New_York")
        w.insert(0, "time", _ms(pd.Series(avail)))
        w.index.name = "date"
        return w.reset_index()
    def _cot_available(asof) -> np.ndarray:
        # R10: 'time' is the as-of Tuesday (00:00 UTC), NOT when the report could be known. CFTC normally publishes
        # on the Friday after (15:30 New York; general knowledge, unverified; holiday weeks later), so a
        # conservative availability time is the following Monday 00:00 New York (as-of + 6 days).
        loc = (pd.to_datetime(asof).dt.normalize() + pd.Timedelta(days=6)).dt.tz_localize("America/New_York")
        return _ms(loc)
    if name == "COT_NQ":
        d = pd.read_csv(os.path.join(raw, "study_cache", "x1_pos_data", "cot", "ac7255_cot.csv"))
        d["time"] = _ms(pd.to_datetime(d.iloc[:, 0]))
        d["time_available"] = _cot_available(d.iloc[:, 0])
        return d
    if name == "BTCUSDT_FUNDING":
        d = pd.read_csv(os.path.join(raw, "study_cache", "x1_pos_data", "crypto",
                                     "VivekWar_Crypto-Funding-Rate-Arbitrage.csv"))
        t = pd.to_datetime(d.fundingTime, format="mixed", utc=True)
        return pd.DataFrame({"time": _ms(t), "funding_rate": d.fundingRate.astype(float),
                             "mark_price": pd.to_numeric(d.markPrice, errors="coerce")})
    if name == "COT_ES":
        d = pd.read_csv(os.path.join(raw, "study_cache", "x1_pos_data", "cot", "23bde3_cot.csv"))
        d["time"] = _ms(pd.to_datetime(d.report_date_as_yyyy_mm_dd))
        d["time_available"] = _cot_available(d.report_date_as_yyyy_mm_dd)
        return d
    raise KeyError(name)


# ----------------------------------------------------------------------------------------------------------
# Self-test (synthetic, no data needed)
# ----------------------------------------------------------------------------------------------------------
def selftest() -> None:
    # 1) CME Globex: a winter and a summer session, 4h bins start 18:00, 22:00, ... New York
    t = pd.date_range("2026-01-12 23:00", "2026-01-13 21:59", freq="1min", tz="UTC")   # Mon 18:00 EST
    df = pd.DataFrame({"time": _ms(t), "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 1.0})
    r4 = resample(df, "4h", "CME_GLOBEX")
    hh = list(_utc(r4.time).tz_convert("America/New_York").strftime("%H:%M"))
    assert hh == ["18:00", "22:00", "02:00", "06:00", "10:00", "14:00"], hh
    assert int(r4.volume.sum()) == len(df)
    d1 = resample(df, "1D", "CME_GLOBEX")
    assert len(d1) == 1 and _utc(d1.time)[0].tz_convert("America/New_York").strftime("%H:%M") == "18:00"
    ts = pd.date_range("2026-07-13 22:00", "2026-07-14 20:59", freq="1min", tz="UTC")  # Mon 18:00 EDT
    dfs = pd.DataFrame({"time": _ms(ts), "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 1.0})
    f = session_frame(dfs.time.to_numpy(), "CME_GLOBEX")
    assert (f.seg >= 0).all() and f.tday.nunique() == 1 and str(f.tday.iloc[0].date()) == "2026-07-14"
    # 2) grains: 08:30 day segment anchors 1h bins at :30
    tg = pd.date_range("2026-01-13 14:30", "2026-01-13 19:19", freq="1min", tz="UTC")  # 08:30-13:19 CST
    dg = pd.DataFrame({"time": _ms(tg), "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0})
    rg = resample(dg, "1h", "CME_GRAINS")
    assert list(_utc(rg.time).tz_convert("America/Chicago").strftime("%H:%M"))[:2] == ["08:30", "09:30"]
    # 3) crypto 4h at UTC multiples
    tc = pd.date_range("2024-03-01 00:00", periods=24 * 60, freq="1min", tz="UTC")
    dc = pd.DataFrame({"time": _ms(tc), "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 0.0})
    rc = resample(dc, "4h", "CRYPTO_24x7")
    assert list(_utc(rc.time).strftime("%H")) == ["00", "04", "08", "12", "16", "20"]
    # 4) QC detects an interleaved print and a hole
    n = 600
    tt = _ms(pd.date_range("2026-01-13 14:00", periods=n, freq="1min", tz="UTC"))
    px = 5000 + np.cumsum(np.r_[0, np.random.default_rng(1).choice([-0.25, 0, 0.25], n - 1)])
    o = np.r_[px[0], px[:-1]]
    qdf = pd.DataFrame({"time": tt, "open": o, "high": np.maximum(o, px) + 0.25, "low": np.minimum(o, px) - 0.25,
                        "close": px, "volume": 100.0})
    k = 300
    qdf.loc[k, ["open", "high", "low", "close"]] = qdf.loc[k, "close"] + 40.0
    qdf.loc[k, "high"] += 0.25
    qdf.loc[k, "low"] -= 0.25
    qdf.loc[k, "volume"] = 2.0
    qdf = qdf.drop(index=range(100, 190)).reset_index(drop=True)
    q, fl = qc_frame(qdf, "1m", "CME_GLOBEX", 0.25, "selftest")
    kk = int(np.flatnonzero(qdf.volume.to_numpy() == 2.0)[0])
    assert q["off_contract_bars"] >= 1 and (fl[kk] & F_OFF_CONTRACT), q["off_contract_bars"]
    assert q["holes"]["count"] == 1, q["holes"]
    print("selftest OK")


def summary() -> None:
    c = catalog()
    for k, v in c["datasets"].items():
        fs = v.get("files", {})
        print(f"{k:12s} {v.get('status', ''):9s} " + " ".join(
            f"{tf}:{fs[tf]['bars']}" for tf in TFS if tf in fs))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["build", "catalog", "summary", "selftest"])
    ap.add_argument("--only", default=None)
    ap.add_argument("--raw", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        selftest()
    elif a.cmd == "summary":
        summary()
    elif a.cmd == "catalog":
        # post-build only: roll analysis, cross-checks and catalog from the existing files and qc/*.qc.json
        out = a.out or DATA
        results = {}
        for f in sorted(os.listdir(os.path.join(out, "qc"))):
            if f.endswith(".qc.json"):
                with open(os.path.join(out, "qc", f)) as fh:
                    results[f[:-8]] = json.load(fh)
        rolls = analyze_rolls(out)
        cc = cross_checks(a.raw, out)
        with open(os.path.join(out, "qc", "analysis.json"), "w") as fh:
            json.dump({"rolls": rolls, "cross_checks": cc}, fh, indent=1, default=str)
        write_catalog(results, rolls, cc)
        print("catalog written:", CATALOG_PATH)
    else:
        only = a.only.split(",") if a.only else None
        results = build(only=only, raw=a.raw, out=a.out)
        out = a.out or DATA
        if only:   # merge with previously built results
            for f in os.listdir(os.path.join(out, "qc")):
                if f.endswith(".qc.json") and f[:-8] not in results:
                    with open(os.path.join(out, "qc", f)) as fh:
                        results[f[:-8]] = json.load(fh)
        rolls = analyze_rolls(out)
        cc = cross_checks(a.raw, out)
        with open(os.path.join(out, "qc", "analysis.json"), "w") as fh:
            json.dump({"rolls": rolls, "cross_checks": cc}, fh, indent=1, default=str)
        write_catalog(results, rolls, cc)
        print("catalog written:", CATALOG_PATH)


if __name__ == "__main__":
    main()
