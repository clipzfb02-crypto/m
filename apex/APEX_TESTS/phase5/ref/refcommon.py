"""refcommon: the shared layer of the APEX Phase 5 Python parity references (BUILD_PLAN process rule 6).

Every reference in apex/APEX_TESTS/phase5/ref/ imports this module. Phase 6 assembles those references into
the Python engine SUT-R (VALIDATION_PLAN §1.1), so the API is pure functions on numpy arrays, named as in
APEX_ARCHITECTURE.md (A = ATR14, Ā = ATR100, lvr = ln(A/Ā); ARCH §3.1) and APEX_MATHEMATICS.md (F-01, F-02,
F-16, F-46).

INDEPENDENCE. Nothing here is derived from apex/APEX_ULTIMATE.pine, its snapshots or indicators/dol_engine.pine.
The bar selection mirrors apex/validation/pine/run_pinets.mjs (the harness, read in full); every ta.* helper
follows the Pine v6 reference in the docs mirror (DOCS below) and cites the entry it follows.

Contents
    load(path_or_sym_tf, bars=None, skip=None)   bars exactly as `run_pinets.mjs --data/--bars/--skip` feeds them
    sha256_file(path)                             file hash, as run_pinets.mjs meta.data_sha256
    na, nz, fixnan, shift, pine_max, pine_min, round9, cmp9      Pine na and comparison rules
    tr, atr, rma, sma, highest, lowest, percentrank             Pine ta.* built-ins
    write_outputs(df, path, meta)                 <name>.csv.gz + <name>.meta.json (provenance sidecar)
    read_outputs(path)                            the inverse (exact float round trip)

Conventions
- A series is a 1-D numpy float64 array, one value per chart bar, bar 0 = the first bar fed to the script (Pine's
  bar_index 0; after --skip K that is file row K). Pine `na` is NaN. Every helper is causal: value i depends on
  bars 0..i only, so a reference computed on bars [skip, N) equals, on those bars, one computed on [skip, M), M >= N.
- Where the docs fully define a behaviour the helper implements it and says so. Where they are SILENT the helper
  takes an explicit parameter whose default is stated with its evidence, marked "DOCS-SILENT"; the alternative is
  kept for triage. Where PineTS 0.13.1 (the offline runtime the behavioural gates run) is known to differ from
  the docs, the docstring says so ("PineTS: ..."), with the source file of the PineTS package (npm 0.13.1, read
  from its source map) or the probe run that shows it.

DOCS (paths relative to the docs mirror /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/
scratchpad/docsrc/):
    REF  = mmmy_pine-script-doc-v6/pine-script-reference/Functions.md
    TA   = jabez4jc_pinescriptv6/reference/ta.md
    CORE = jabez4jc_pinescriptv6/reference/core.md
    TYPE = jabez4jc_pinescriptv6/language/type_system.md
    MATH = jabez4jc_pinescriptv6/reference/math.md
    DBG  = jabez4jc_pinescriptv6/writing_scripts/debugging.md

Run with the Phase 5 venv in isolated mode, inserting this directory into sys.path explicitly:
    $SP/apexvenv/bin/python -I my_ref.py      (my_ref.py: sys.path.insert(0, <this dir>); import refcommon)
"""
from __future__ import annotations

import datetime as _dt
import gzip
import hashlib
import json
import math
import os
import platform
import re
import shlex
import subprocess
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd

__all__ = [
    "REPO", "DATA_DIR", "RUN_PINETS", "load", "data_path", "sha256_file",
    "na", "nz", "fixnan", "shift", "pine_max", "pine_min", "round9", "cmp9",
    "tr", "atr", "rma", "sma", "highest", "lowest", "percentrank",
    "write_outputs", "read_outputs", "sidecar_path", "git_info", "porcelain_paths", "env_info",
]

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DATA_DIR = os.environ.get("APEX_DATA", os.path.join(REPO, "apex", "validation", "data"))
RUN_PINETS = os.path.join(REPO, "apex", "validation", "pine", "run_pinets.mjs")
SCHEMA = "apex-phase5-ref-output/1"

ArrayLike = Union[np.ndarray, pd.Series, Sequence[float]]


# =====================================================================================================
# 1. Loading: the bars run_pinets.mjs feeds
# =====================================================================================================
# run_pinets.mjs, read in full (this mirror records the harness file's SHA-256 in every input record):
#   loadCandles(file, tf)   gunzip if *.gz; text.trim().split(/\r?\n/); header = line 0 lower-cased, split on ',',
#                           trimmed; time column = the first of datetime|time|timestamp|date present, else column 0.
#                           Per line: v = l.split(','); raw = v[it].trim(); /^\d{9,13}$/ -> epoch (<= 10 digits:
#                           seconds x 1000, else ms); otherwise ISO via Date.parse (no zone suffix: ' '->'T' once,
#                           + 'Z'). open/high/low/close = +v[i] (JavaScript Number(); an EMPTY cell is 0, a missing
#                           column NaN); volume: empty or missing cell -> NaN. Rows whose openTime or close is not
#                           finite are dropped; stable sort by openTime; duplicate openTime -> keep the last.
#                           (.json files: an array of {open, high, low, close, volume, openTime, closeTime}.)
#   buildSeries(bars, skip) chart rows = chart.slice(skip, bars ? min(bars, n) : n); main() passes
#                           bars = --bars ? Number(--bars) : undefined (so --bars 0 means all) and
#                           skip = --skip ? Number(--skip) : 0, and refuses an empty selection.
# PineTS then runs bar_index 0..len-1 over exactly these rows; the output JSON `times` are their openTime.
_JS_WS = ("\u0009\u000a\u000b\u000c\u000d           "
          "       　﻿")     # ECMAScript WhiteSpace + LineTerminator
_JS_DEC = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_JS_INF = re.compile(r"([+-]?)Infinity")
_JS_RADIX = re.compile(r"0([xXoObB])([0-9a-fA-F]+)")
_EPOCH = re.compile(r"[0-9]{9,13}")
_HAS_TZ = re.compile(r"[zZ]|[+-][0-9][0-9]:?[0-9][0-9]$")
_ISO = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})"
                  r"(?:[Tt ]([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.([0-9]+))?)?)?"
                  r"([zZ]|[+-][0-9]{2}:?[0-9]{2})?")


def _js_trim(s: str) -> str:
    return s.strip(_JS_WS)


def js_number(s: Optional[str]) -> float:
    """JavaScript `Number(s)` (the unary + in run_pinets.mjs) for a CSV cell. `None` (missing column) -> NaN.

    Mirrors ECMAScript StringToNumber for the forms that occur in data files: surrounding whitespace is ignored,
    the empty string is 0, decimal literals with optional exponent, [+-]Infinity, unsigned 0x/0o/0b integers.
    Anything else is NaN (including 'nan', 'inf', '1_000' and non-ASCII digits, which Python's float() accepts).
    """
    if s is None:
        return float("nan")
    t = _js_trim(s)
    if t == "":
        return 0.0
    if _JS_DEC.fullmatch(t):
        return float(t)
    m = _JS_INF.fullmatch(t)
    if m:
        return float("-inf") if m.group(1) == "-" else float("inf")
    m = _JS_RADIX.fullmatch(t)
    if m:
        base = {"x": 16, "o": 8, "b": 2}[m.group(1).lower()]
        try:
            return float(int(m.group(2), base))
        except ValueError:
            return float("nan")
    return float("nan")


def _js_value_number(v: Any) -> float:
    """`+v` for a value parsed from a JSON data file (JSON numbers, strings, null, booleans)."""
    if v is None:
        return 0.0                      # +null === 0
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        return js_number(v)
    raise ValueError(f"JSON value {v!r}: Number() of arrays/objects is not mirrored; fix the data file")


def _days_from_civil(y: int, m: int, d: int) -> int:
    return (_dt.date(y, m, d) - _dt.date(1970, 1, 1)).days


def js_date_parse_utc(raw: str) -> float:
    """`Date.parse` as run_pinets.mjs calls it for a non-epoch time cell (with --csv-tz UTC), epoch ms or NaN.

    run_pinets.mjs: a cell with a zone suffix (/[zZ]|[+-]dd:?dd$/) is parsed as is, else ' '->'T' (first only) and
    'Z' are applied first. Mirrored subset (checked against node 22 / V8 in tests/test_refcommon.py):
    YYYY-MM-DD, optionally [T t space]HH:mm[:ss[.fraction]] (fraction truncated to ms), optionally Z/z or +-HH:mm /
    +-HHmm; 24:00[:00[.000]] is the next midnight; hour > 24, minute or second > 59, month outside 1-12 -> NaN; the
    empty string -> NaN. Calendar-invalid days (Feb 30 ...) and every other form, which V8 handles with its
    legacy (implementation-defined) parser, raise ValueError: convert such files to epoch ms instead.
    """
    if raw == "":
        return float("nan")
    s = raw if _HAS_TZ.search(raw) else raw.replace(" ", "T", 1) + "Z"
    m = _ISO.fullmatch(s)
    if not m:
        raise ValueError(f"time cell {raw!r}: format not mirrored from V8 Date.parse; use epoch ms")
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    hh = int(m.group(4)) if m.group(4) else 0
    mi = int(m.group(5)) if m.group(5) else 0
    ss = int(m.group(6)) if m.group(6) else 0
    frac = m.group(7) or ""
    ms = int((frac + "000")[:3]) if frac else 0
    tz = m.group(8)
    if not (1 <= mo <= 12) or hh > 24 or mi > 59 or ss > 59 or (hh == 24 and (mi or ss or ms)):
        return float("nan")
    if not (1 <= d <= 31):
        return float("nan")
    try:
        days = _days_from_civil(y, mo, d)
    except ValueError:
        raise ValueError(f"time cell {raw!r}: calendar-invalid date; V8's legacy rollover is not mirrored")
    t = ((days * 24 + hh) * 60 + mi) * 60_000 + ss * 1000 + ms
    if tz and tz not in ("Z", "z"):
        sign = 1 if tz[0] == "+" else -1
        digits = tz[1:].replace(":", "")
        t -= sign * (int(digits[:2]) * 60 + int(digits[2:])) * 60_000
    return float(t)


def _parse_time_cell(raw: str) -> float:
    if _EPOCH.fullmatch(raw):
        return float(int(raw) * 1000 if len(raw) <= 10 else int(raw))
    return js_date_parse_utc(raw)


def sha256_file(path: str) -> str:
    """SHA-256 of the file bytes (as stored, e.g. the .gz), equal to run_pinets.mjs meta.data_sha256."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


_SYM_TF = re.compile(r"[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*_(?:1m|5m|15m|1h|4h|1D)(?:_vendor)?")


def data_path(path_or_sym_tf: Union[str, Tuple[str, str]], data_dir: Optional[str] = None) -> str:
    """Resolve 'NQ_1h', ('NQ', '1h'), 'NQ_1h.csv.gz' (data lab, $APEX_DATA or apex/validation/data) or a file path."""
    if isinstance(path_or_sym_tf, (tuple, list)):
        sym, tf = path_or_sym_tf
        path_or_sym_tf = f"{sym}_{tf}"
    s = str(path_or_sym_tf)
    if os.path.isfile(s):
        return os.path.abspath(s)
    base = data_dir or DATA_DIR
    for cand in (s, s + ".csv.gz"):
        p = os.path.join(base, cand)
        if os.path.isfile(p):
            return p
    if _SYM_TF.fullmatch(s):
        raise FileNotFoundError(f"data lab file {s}.csv.gz not found in {base}")
    raise FileNotFoundError(f"{s}: not a file and not a data lab id like 'NQ_1h'")


def _read_text(path: str) -> str:
    with open(path, "rb") as f:
        buf = f.read()
    if path.endswith(".gz"):
        buf = gzip.decompress(buf)
    return buf.decode("utf-8", errors="replace")


def _parse_csv_rows(text: str) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
    lines = _js_trim(text).split("\n")
    lines = [l[:-1] if l.endswith("\r") else l for l in lines]       # == split(/\r?\n/)
    hdr = [_js_trim(h) for h in lines[0].lower().split(",")]

    def ix(name: str) -> int:
        return hdr.index(name) if name in hdr else -1

    it = next((i for i in (ix("datetime"), ix("time"), ix("timestamp"), ix("date")) if i >= 0), 0)
    cols = {"open": ix("open"), "high": ix("high"), "low": ix("low"), "close": ix("close"), "volume": ix("volume")}
    n = len(lines) - 1
    t = np.empty(n, dtype=np.float64)
    vals = {k: np.empty(n, dtype=np.float64) for k in cols}
    num_re = _JS_DEC
    for r, line in enumerate(lines[1:]):
        v = line.split(",")
        if it >= len(v):
            # JavaScript: v[it] is undefined and undefined.trim() throws, so run_pinets.mjs fails on this file
            raise ValueError(f"data line {r + 2}: no field {it} (run_pinets.mjs would throw a TypeError)")
        t[r] = _parse_time_cell(_js_trim(v[it]))
        for k, i in cols.items():
            if i < 0 or i >= len(v):
                vals[k][r] = np.nan                                   # +undefined (missing column / field)
                continue
            cell = v[i]
            if k == "volume" and _js_trim(cell) == "":
                vals[k][r] = np.nan                                   # empty volume = missing (R10 rule)
                continue
            c = cell if (cell and cell[0] not in _JS_WS and cell[-1] not in _JS_WS) else _js_trim(cell)
            vals[k][r] = float(c) if num_re.fullmatch(c) else js_number(cell)
    return t, vals


def _parse_json_rows(text: str) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
    rows = json.loads(text)
    n = len(rows)
    t = np.empty(n)
    vals = {k: np.empty(n) for k in ("open", "high", "low", "close", "volume")}
    for r, row in enumerate(rows):
        t[r] = _js_value_number(row["openTime"]) if "openTime" in row else np.nan
        for k in ("open", "high", "low", "close"):
            vals[k][r] = _js_value_number(row[k]) if k in row else np.nan
        vv = row.get("volume")
        vals["volume"][r] = np.nan if (vv is None or vv == "") else _js_value_number(vv)
    return t, vals


def load(path_or_sym_tf: Union[str, Tuple[str, str]], bars: Optional[int] = None, skip: Optional[int] = None, *,
         data_dir: Optional[str] = None, csv_tz: str = "UTC", verify_apexdata: bool = False) -> pd.DataFrame:
    """The chart bars that `node run_pinets.mjs --data FILE [--bars N] [--skip K]` feeds to the script.

    Returns a DataFrame with columns time (int64 epoch ms of the bar OPEN, UTC; = the PineTS output `times`),
    open, high, low, close, volume (float64; volume NaN where missing) and a RangeIndex 0..len-1 = Pine bar_index.
    df.attrs["input"] is the provenance record that write_outputs() stores (path, sha256 = run_pinets.mjs
    meta.data_sha256, bars, skip, row counts, first/last time, the SHA-256 of the run_pinets.mjs mirrored).

    bars  --bars: END index (exclusive) into the parsed file, as in run_pinets.mjs (NOT a count after skip);
          None or 0 = all rows (`--bars 0` is falsy in run_pinets.mjs).
    skip  --skip: drop the first `skip` rows; None = 0. Negative values follow JavaScript Array.slice, as the
          harness does. An empty selection raises, as the harness does.
    csv_tz  only 'UTC' (the run_pinets.mjs default) is mirrored; --csv-tz with a zone is not.
    verify_apexdata  for data lab files: also load the file with apexdata.load() and require identical values
          on the selected rows (a consistency check with the data lab loader; costs a second read).
    """
    if csv_tz != "UTC":
        raise NotImplementedError("--csv-tz other than UTC (pinets localTimeToUTC) is not mirrored")
    path = data_path(path_or_sym_tf, data_dir)
    text = _read_text(path)
    base = path[:-3] if path.endswith(".gz") else path
    if base.endswith(".json"):
        t, vals = _parse_json_rows(text)
    else:
        t, vals = _parse_csv_rows(text)
    n_lines = len(t)
    keep = np.isfinite(t) & np.isfinite(vals["close"])
    dropped_nonfinite = int((~keep).sum())
    t = t[keep]
    vals = {k: v[keep] for k, v in vals.items()}
    order = np.argsort(t, kind="stable")                      # Array.prototype.sort is stable (ES2019)
    t = t[order]
    vals = {k: v[order] for k, v in vals.items()}
    last_of_run = np.ones(len(t), dtype=bool)
    if len(t) > 1:
        last_of_run[:-1] = t[1:] != t[:-1]                     # duplicate openTime: keep the last
    dropped_dups = int((~last_of_run).sum())
    t = t[last_of_run]
    vals = {k: v[last_of_run] for k, v in vals.items()}
    n_file = len(t)

    b = 0 if bars is None else int(bars)
    k = 0 if skip is None else int(skip)
    if (bars is not None and b != bars) or (skip is not None and k != skip):
        raise ValueError("bars and skip must be integers")
    end = min(b, n_file) if b else n_file
    sl = slice(k, end)                                         # Python slicing == JavaScript Array.slice
    times = t[sl]
    if len(times) == 0:
        raise ValueError("no chart bars left after --skip/--bars (run_pinets.mjs refuses this run)")
    if np.any(times != np.floor(times)) or np.any(np.abs(times) > 2 ** 53):
        raise ValueError("non-integer or out-of-range bar times")
    df = pd.DataFrame({"time": times.astype(np.int64)})
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = np.ascontiguousarray(vals[c][sl], dtype=np.float64)
    rel = os.path.relpath(path, REPO)
    df.attrs["input"] = {
        "path": rel if not rel.startswith("..") else path,
        "sha256": sha256_file(path),
        "bars": None if bars is None else b,
        "skip": k,
        "rows": int(len(df)),
        "rows_in_file": int(n_file),
        "data_lines": int(n_lines),
        "dropped_nonfinite": dropped_nonfinite,
        "dropped_duplicate_times": dropped_dups,
        "first_index": int(range(n_file)[sl][0]),
        "first_time": int(df["time"].iat[0]),
        "last_time": int(df["time"].iat[-1]),
        "first_time_iso": _iso(int(df["time"].iat[0])),
        "last_time_iso": _iso(int(df["time"].iat[-1])),
        "loader": "refcommon.load (mirrors run_pinets.mjs loadCandles + buildSeries)",
        "run_pinets_sha256": sha256_file(RUN_PINETS) if os.path.isfile(RUN_PINETS) else None,
    }
    if verify_apexdata:
        _verify_with_apexdata(df, path)
    return df


def _verify_with_apexdata(df: pd.DataFrame, path: str) -> None:
    name = os.path.basename(path)
    m = re.fullmatch(r"(.+?)_(1m|5m|15m|1h|4h|1D|1h_vendor)\.csv\.gz", name)
    if not m:
        raise ValueError(f"{name}: verify_apexdata needs a data lab file <ID>_<tf>.csv.gz")
    sys.path.insert(0, os.path.join(REPO, "apex", "validation", "python"))
    import apexdata  # noqa: E402  (the data lab loader)
    rid, tf = m.group(1), m.group(2)
    a = apexdata.load(rid, tf, data_dir=os.path.dirname(path), allow_excluded=tf.endswith("vendor"))
    a = a.set_index("time").reindex(df["time"].to_numpy())
    for c in ("open", "high", "low", "close", "volume"):
        x, y = df[c].to_numpy(), a[c].to_numpy(dtype=np.float64)
        same = (x == y) | (np.isnan(x) & np.isnan(y))
        if not same.all():
            i = int(np.flatnonzero(~same)[0])
            raise AssertionError(f"apexdata.load({rid!r}, {tf!r}) differs on {c} at bar {i}: {x[i]!r} vs {y[i]!r}")


def _iso(ms: int) -> str:
    return _dt.datetime.fromtimestamp(ms / 1000, tz=_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# =====================================================================================================
# 2. Pine na and comparison rules
# =====================================================================================================
def _f(x: ArrayLike) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    if a.ndim != 1:
        raise ValueError("series must be 1-D")
    return a


def na(x: ArrayLike) -> np.ndarray:
    """Pine `na(x)`: True where x is na (NaN). CORE '### na()'."""
    return np.isnan(_f(x))


def nz(x: ArrayLike, replacement: Union[float, ArrayLike] = 0.0) -> np.ndarray:
    """Pine `nz(source, replacement)`: source where not na, else replacement (default 0.0). CORE '### nz()'."""
    a = _f(x)
    r = np.broadcast_to(np.asarray(replacement, dtype=np.float64), a.shape)
    return np.where(np.isnan(a), r, a)


def fixnan(x: ArrayLike) -> np.ndarray:
    """Pine `fixnan(source)`: na replaced by the previous nearest non-na value (leading na stay na). CORE '### fixnan()'."""
    s = pd.Series(_f(x))
    return s.ffill().to_numpy(dtype=np.float64)


def shift(x: ArrayLike, k: int = 1) -> np.ndarray:
    """Pine history reference `x[k]` (k >= 0): the value k bars back, na on the first k bars."""
    a = _f(x)
    if k < 0:
        raise ValueError("Pine's [] operator takes k >= 0 (no future reference)")
    out = np.full_like(a, np.nan)
    if k == 0:
        return a.copy()
    if k < len(a):
        out[k:] = a[:-k]
    return out


def pine_max(*xs: ArrayLike) -> np.ndarray:
    """Pine `math.max(...)`: na if any argument is na (TYPE '`na` values' section: 'math.max() ... returns na if at
    least one argument is na'). numpy.maximum propagates NaN the same way; never use np.fmax for Pine maths."""
    out = _f(xs[0]) if np.ndim(xs[0]) else np.float64(xs[0])
    for x in xs[1:]:
        out = np.maximum(out, x)
    return out


def pine_min(*xs: ArrayLike) -> np.ndarray:
    """Pine `math.min(...)`, na-propagating like pine_max."""
    out = _f(xs[0]) if np.ndim(xs[0]) else np.float64(xs[0])
    for x in xs[1:]:
        out = np.minimum(out, x)
    return out


_R9_LIMIT = 2.0 ** 53 / 1e9


def round9(x: ArrayLike) -> np.ndarray:
    """Round to nine fractional digits, as Pine's comparison operators do with float operands.

    TYPE §'float': "comparison operators automatically round 'float' operands to nine fractional digits".
    DOCS-SILENT: the rounding mode. Implemented as numpy round-half-even on x * 1e9; |x| >= 2^53/1e9 (about 9.0e6)
    is returned unchanged, because such a double has no ninth fractional digit to round (the same guard as PineTS's
    Context.precision). PineTS 0.13.1 does NOT apply this rounding to comparisons (it rounds stored values to 10
    decimals instead), so a TradingView-vs-PineTS difference is possible when operands differ by < 5e-10.
    """
    a = np.asarray(x, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        big = ~(np.abs(a) < _R9_LIMIT)
    return np.where(big, a, np.round(a, 9))


_OPS = {"<": np.less, "<=": np.less_equal, ">": np.greater, ">=": np.greater_equal, "==": np.equal, "!=": np.not_equal}


def cmp9(a: ArrayLike, op: str, b: ArrayLike) -> np.ndarray:
    """A Pine comparison `a op b` on floats: False where either operand is na (TYPE '`na` values': "The ==, != operators,
    and all other comparison operators always return false if at least one of the operands is ... na" - so `!=`
    is False too), else the comparison of round9(a) and round9(b) (see round9 for the documented rounding)."""
    fa, fb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    ok = ~(np.isnan(fa) | np.isnan(fb))
    with np.errstate(invalid="ignore"):
        res = _OPS[op](round9(fa), round9(fb))
    return np.asarray(res & ok, dtype=bool)


# =====================================================================================================
# 3. ta.* built-ins
# =====================================================================================================
def _len(length: int) -> int:
    n = int(length)
    if n != length or n < 1:
        raise ValueError(f"length must be an integer >= 1, got {length!r}")
    return n


def tr(high: ArrayLike, low: ArrayLike, close: ArrayLike, handle_na: bool = False) -> np.ndarray:
    """Pine `ta.tr(handle_na)` / the variable `ta.tr` (= `ta.tr(false)`).

    REF '### ta.tr()' (line 15344) and TA '### ta.tr' (line 117): TR = math.max(high - low, math.abs(high - close[1]),
    math.abs(low - close[1])). "If [handle_na is] true, the function returns the bar's high - low value [when the
    previous bar's close is na]. If false, it returns na." `ta.tr` "is exactly the same as ta.tr(false)".
    MATHEMATICS F-01 (A's TR) is ta.tr(true): bar 0 gives high - low. math.max propagates na (pine_max).
    PineTS 0.13.1 (src/namespaces/ta/methods/tr.ts): the VARIABLE `ta.tr` defaults to handle_na = true, so on
    bar 0 (and after an na close) PineTS gives high - low where the docs give na (probe plot "tr_var").
    """
    h, l, c = _f(high), _f(low), _f(close)
    pc = shift(c, 1)
    with np.errstate(invalid="ignore"):
        hl = h - l
        t = pine_max(hl, np.abs(h - pc), np.abs(l - pc))
    if handle_na:
        t = np.where(np.isnan(pc), hl, t)
    return t


def rma(src: ArrayLike, length: int, na_bar: str = "na") -> np.ndarray:
    """Pine `ta.rma(source, length)`: Wilder's moving average, alpha = 1/length, seeded by an SMA.

    REF '### ta.rma()' (line 14893), TA '### ta.rma()' (line 1322):
      pine_rma: alpha = 1/length; sum := na(sum[1]) ? ta.sma(src, length) : alpha * src + (1 - alpha) * nz(sum[1])
      Remarks: "na values in the source series are ignored; the function calculates on the length quantity of
      non-na values."
    Implemented: the seed is the mean of the FIRST `length` non-na values (output on the bar that brings the count
    to `length`; na before); after it, each non-na value updates s = alpha * x + (1 - alpha) * s, in that operand
    order (the docs' formula, and PineTS's). MATHEMATICS F-02: first valid A (length 14 on a TR without na) at bar 13.
    na_bar (DOCS-SILENT: the OUTPUT on a bar whose source is na; the state never changes there):
        'na'   (default) na on that bar. Evidence: the docs' pine_rma gives na on such a bar; PineTS 0.13.1 rma.ts
               returns NaN and keeps its state ("An na bar returns na and leaves the average as it was").
        'hold' the previous average. This is E4's e4lib.rma convention (research code), kept for triage.
    """
    x = _f(src)
    n = _len(length)
    if na_bar not in ("na", "hold"):
        raise ValueError("na_bar must be 'na' or 'hold'")
    a = 1.0 / n
    b = 1.0 - a
    out = np.full(len(x), np.nan)
    cnt = 0
    acc = 0.0
    s = math.nan
    hold = na_bar == "hold"
    for i, v in enumerate(x.tolist()):
        if v != v:                       # na source bar: state unchanged
            if hold:
                out[i] = s
            continue
        if cnt < n:
            acc += v
            cnt += 1
            if cnt == n:
                s = acc / n
                out[i] = s
            continue
        s = a * v + b * s
        out[i] = s
    return out


def atr(high: ArrayLike, low: ArrayLike, close: ArrayLike, length: int) -> np.ndarray:
    """Pine `ta.atr(length)` = ta.rma(ta.tr(true), length).

    REF '### ta.atr()' (line 13460), TA '### ta.atr()' (line 219): "returns the RMA of true range"; the docs' pine_atr
    uses `na(high[1]) ? high-low : max(...)` "(true range can be also calculated with ta.tr(true))". MATHEMATICS F-02
    states ta.atr(n) = ta.rma(ta.tr(true), n), which is what this computes (bar 0's TR = high - low; first ATR at
    bar length - 1 when no TR is na). A = atr(.., 14); Ā = rma(tr(.., handle_na=True), 100) (ARCH §3.1 M02).
    PineTS 0.13.1 (atr.ts) updates with (prev * (n - 1) + tr) / n, which differs from alpha * tr + (1 - alpha) *
    prev by rounding only (relative 1e-15 level), and skips a bar whose high, low OR close is na (the docs' TR does
    not read the current close). run_pinets.mjs drops rows whose close is not finite, so chart data never has an
    na close.
    """
    return rma(tr(high, low, close, handle_na=True), length)


def _nonna_index(x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    ok = ~np.isnan(x)
    pos = np.flatnonzero(ok)
    # rank[i] = number of non-na values in x[0..i] minus 1 (-1 before the first non-na value)
    rank = np.cumsum(ok) - 1
    return pos, rank


def sma(src: ArrayLike, length: int, na_bar: str = "hold") -> np.ndarray:
    """Pine `ta.sma(source, length)`: the mean of the last `length` NON-NA values.

    REF '### ta.sma()' (line 15102), TA '### ta.sma()' (line 1497): "the sum of last y values of x, divided by y";
    Remarks: "na values in the source series are ignored". DBG ('Pine Logs' example): `ta.sma(ratio, 10)` is
    "The average `ratio` over 10 *non-na* values" and a bar with an na ratio is "excluded from the average".
    Implemented: na until `length` non-na values have been seen; then the mean of the last `length` of them.
    The window sum is numpy's pairwise sum of the window (error ~1e-16 relative; the docs' pine_sma sums x[i]/y,
    other orders differ by rounding only).
    na_bar (DOCS-SILENT: the output on a bar whose source is na):
        'hold' (default) the mean of the unchanged window, i.e. the previous value. Evidence: DBG's "excluded from
               the average" reading, and PineTS 0.13.1 (utils/nonNaWindow.ts: "a bar whose value is na leaves the
               window as it was"; probe plot "sma_na5").
        'na'   na on that bar.
    """
    x = _f(src)
    n = _len(length)
    if na_bar not in ("na", "hold"):
        raise ValueError("na_bar must be 'na' or 'hold'")
    pos, rank = _nonna_index(x)
    vals = x[pos]
    comp = np.full(len(vals), np.nan)
    if len(vals) >= n:
        comp[n - 1:] = np.lib.stride_tricks.sliding_window_view(vals, n).sum(axis=1) / n
    out = np.full(len(x), np.nan)
    has = rank >= 0
    out[has] = comp[rank[has]]
    if na_bar == "na":
        out[np.isnan(x)] = np.nan
    return out


def _extreme(src: ArrayLike, length: int, window: str, fn: str) -> np.ndarray:
    x = _f(src)
    n = _len(length)
    if window not in ("bars", "nonna"):
        raise ValueError("window must be 'bars' or 'nonna'")
    out = np.full(len(x), np.nan)
    if window == "bars":
        r = pd.Series(x).rolling(window=n, min_periods=1)
        res = (r.max() if fn == "max" else r.min()).to_numpy(dtype=np.float64)
        out[n - 1:] = res[n - 1:]
        return out
    pos, rank = _nonna_index(x)
    vals = pd.Series(x[pos]).rolling(window=n, min_periods=1)
    comp = (vals.max() if fn == "max" else vals.min()).to_numpy(dtype=np.float64)
    has = rank >= 0
    full = np.full(len(x), np.nan)
    full[has] = comp[rank[has]]
    out[n - 1:] = full[n - 1:]
    return out


def highest(src: ArrayLike, length: int, window: str = "nonna") -> np.ndarray:
    """Pine `ta.highest(source, length)` (one-argument form: source = high): the highest of the last `length` values,
    the CURRENT bar included.

    REF '### ta.highest()' (line 14087), TA '### ta.highest()' (line 696): "Highest value for a given number of bars
    back"; Remarks: "na values in the source series are ignored". MATHEMATICS F-46: `ta.highest(high, H)` on bar
    t0 + H covers exactly (t0, t0 + H] ("includes the current bar and ignores na").
    On a source without na (high, low, close of chart data) every reading gives the same value: na before
    bar_index length - 1, then the max of bars [i - length + 1, i].
    window (which values the window holds when the source has na):
        'nonna' (default) the last `length` NON-NA values, reaching further back over na bars. The docs use the same
                remark "na values in the source series are ignored" for ta.sma, where DBG spells it out as an
                average "over 10 *non-na* values", and ta.rma/ta.atr say "calculates on the length quantity of non-na
                values"; this reads ta.highest/ta.lowest the same way. DOCS-SILENT part: the first value comes at
                bar_index length - 1, over the fewer non-na values seen so far (na if none). Both parts are PineTS
                0.13.1's rule (utils/nonNaWindow.ts, gate 'bars'), verified on the probe (plots hh_na5, ll_na5,
                hh_lead10: 0 differences).
        'bars'  the `length` most recent BARS, na skipped (na if all are na), same gate; the literal "number of bars
                back" reading, kept for triage (it differs from PineTS on 142 of 750 probe bars of hh_na5).
    """
    return _extreme(src, length, window, "max")


def lowest(src: ArrayLike, length: int, window: str = "nonna") -> np.ndarray:
    """Pine `ta.lowest(source, length)` (one-argument form: source = low); mirror image of highest().
    REF '### ta.lowest()' (line 14326), TA '### ta.lowest()' (line 882). Same rules and DOCS-SILENT `window` choice."""
    return _extreme(src, length, window, "min")


def percentrank(src: ArrayLike, length: int, na_rule: str = "docs", round9_compare: bool = False,
                chunk: int = 20000) -> np.ndarray:
    """Pine `ta.percentrank(source, length)`: 100 * #{i = 1..length : x[i] <= x[0]} / length.

    REF '### ta.percentrank()' (line 14679), TA '### ta.percentrank()' (line 1155): "Percent rank is the percents of
    how many previous values was less than or equal to the current value"; Remarks: "na values in the source
    series are included in calculations and will produce an na result." MATHEMATICS F-16: counts PREVIOUS values
    only; "valid from bar 513" for x = ATR14, length 500.
    na_rule:
        'docs'   (default) na when the current value or any of the `length` previous values is na; this includes
                 bars 0..length-1, whose window reaches before bar 0. E4 e4lib.pct_rank and E7 e7lib.percentrank
                 use the same rule.
        'pinets' PineTS 0.13.1 (percentrank.ts): na before bar_index `length`; then an na value compares false (not
                 counted) and an na CURRENT value gives 0; always divided by `length`. Differs from the docs on
                 every window that holds an na (e.g. bars 50-62 of ta.percentrank(ta.atr(14), 50): probe
                 "pr_atr50"). Kept for triage of divergence class (c) (VALIDATION_PLAN §1.2).
    The value is computed as 100.0 * k / length (one rounding of the exact rational). PineTS returns
    round((k / length) * 100, 10 decimals): equal when 100k/length has <= 10 decimals (length 500: multiples of
    0.2), else within 5e-11.
    round9_compare (DOCS-SILENT whether the built-in applies the operators' nine-digit rounding, see round9):
        False (default; PineTS and the research code compare raw doubles) / True compare round9(x[i]) <= round9(x[0]).
    """
    x = _f(src)
    n = _len(length)
    if na_rule not in ("docs", "pinets"):
        raise ValueError("na_rule must be 'docs' or 'pinets'")
    N = len(x)
    out = np.full(N, np.nan)
    if N <= n:
        return out
    xc = round9(x) if round9_compare else x
    isn = np.isnan(x)
    # count of na among the `length` previous values of bar i (i >= n): cs[i] - cs[i - n]
    cs = np.concatenate([[0], np.cumsum(isn)])
    for j0 in range(0, N - n, chunk):
        j1 = min(N - n, j0 + chunk)
        win = np.lib.stride_tricks.sliding_window_view(xc[j0:j1 + n - 1], n)      # previous values of bars j0+n ..
        cur = xc[j0 + n:j1 + n]
        with np.errstate(invalid="ignore"):
            k = (win <= cur[:, None]).sum(axis=1)
        res = 100.0 * k / n
        idx = np.arange(j0 + n, j1 + n)
        if na_rule == "docs":
            bad = isn[idx] | ((cs[idx] - cs[idx - n]) > 0)
            res = np.where(bad, np.nan, res)
        else:
            res = np.where(isn[idx], 0.0, res)
        out[j0 + n:j1 + n] = res
    return out


# =====================================================================================================
# 4. Outputs with a provenance sidecar
# =====================================================================================================
def sidecar_path(path: str) -> str:
    """out/ref_x.csv.gz -> out/ref_x.meta.json (also for .csv)."""
    for ext in (".csv.gz", ".csv"):
        if path.endswith(ext):
            return path[: -len(ext)] + ".meta.json"
    raise ValueError("reference outputs are .csv.gz (or .csv) files")


def porcelain_paths(out: Optional[str]) -> List[str]:
    """The paths of `git status --porcelain` (v1) output, one "XY PATH" line each. X is a space for an unstaged
    change (" M apex/..."), so the output must not be stripped before slicing: a strip would turn the first line into
    "M apex/..." and cut the path's first character ("pex/...")."""
    return [l[3:] for l in out.splitlines() if len(l) > 3] if out else []


def git_info(repo: str = REPO) -> Dict[str, Any]:
    """HEAD, branch, and the uncommitted paths under apex/APEX_TESTS/phase5/ref (what ran may differ from HEAD)."""
    def run(*a: str, strip: bool = True) -> Optional[str]:
        try:
            out = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, timeout=30,
                                 check=True).stdout
            return out.strip() if strip else out
        except Exception:
            return None
    dirty = run("status", "--porcelain", "--", os.path.relpath(HERE, repo), strip=False)
    return {"head": run("rev-parse", "HEAD"), "branch": run("rev-parse", "--abbrev-ref", "HEAD"),
            "dirty_ref_paths": porcelain_paths(dirty)}


def env_info() -> Dict[str, Any]:
    return {"python": sys.version.split()[0], "executable": sys.executable, "numpy": np.__version__,
            "pandas": pd.__version__, "platform": platform.platform()}


def _jsonable(o: Any) -> Any:
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return [_jsonable(v) for v in o.tolist()]
    if isinstance(o, float) and not math.isfinite(o):
        return None if math.isnan(o) else ("inf" if o > 0 else "-inf")
    return o


def write_outputs(df: pd.DataFrame, path: str, meta: Optional[Dict[str, Any]] = None, *,
                  argv: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Write a reference's per-bar outputs to `path` (.csv.gz) and the provenance sidecar <stem>.meta.json.

    df     column `time` (int64 epoch ms bar open, unique, increasing; the join key of compare_pinets.py) plus one
           column per exported series. Floats are written with numpy's shortest round-trip repr, so read_outputs()
           (or pandas.read_csv: exact by default from pandas 3; float_precision='round_trip' before) returns the
           identical doubles; NaN is written as an empty cell. bool columns are written as 0/1 (int8). The gzip
           stream has mtime 0, so equal content gives equal bytes (output SHA-256 recorded in the sidecar).
    meta   free-form dict stored as is (e.g. "reference", "step", "params", "formulas", "warmup", "notes").
           Provenance it must provide: the input record(s), as meta["input"] (one df.attrs["input"] from load())
           or meta["inputs"] (a list); if absent, df.attrs["input"] is used; none at all raises.
           "warmup": {column: first bar to compare} is read by compare_pinets.py when --warmup is not given.
    The sidecar adds: schema, output {path, sha256, rows, columns, dtypes}, command {argv, cwd, executable,
    shell, script_sha256}, refcommon_sha256, git {head, branch, dirty_ref_paths}, env {python, numpy, pandas,
    platform}, created_utc. Returns the sidecar dict.
    """
    meta = dict(meta or {})
    if "time" not in df.columns:
        raise ValueError("df needs a 'time' column (epoch ms of the bar open)")
    out = df.copy()
    t = out["time"].to_numpy()
    if not np.issubdtype(t.dtype, np.integer):
        if not np.all(np.isfinite(t)) or np.any(t != np.floor(t)):
            raise ValueError("'time' must be integer epoch ms")
    out["time"] = t.astype(np.int64)
    tt = out["time"].to_numpy()
    if len(tt) > 1 and not np.all(np.diff(tt) > 0):
        raise ValueError("'time' must be strictly increasing (one row per bar)")
    col_types: Dict[str, str] = {}
    for c in out.columns:
        if out[c].dtype == bool:
            out[c] = out[c].astype(np.int8)
            col_types[c] = "bool"
    out = out[["time"] + [c for c in out.columns if c != "time"]]
    inputs: List[Dict[str, Any]] = []
    if "input" in meta:
        inputs.append(meta.pop("input"))
    if "inputs" in meta:
        inputs.extend(meta.pop("inputs"))
    if not inputs and df.attrs.get("input"):
        inputs.append(df.attrs["input"])
    if not inputs:
        raise ValueError("write_outputs needs the input record(s): meta['input'] = loaded_df.attrs['input']")
    if not (path.endswith(".csv.gz") or path.endswith(".csv")):
        raise ValueError("path must end with .csv.gz (or .csv)")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    comp = {"method": "gzip", "mtime": 0, "compresslevel": 6} if path.endswith(".gz") else None
    out.to_csv(path, index=False, compression=comp, lineterminator="\n", na_rep="")
    argv = list(sys.argv if argv is None else argv)
    script = os.path.abspath(argv[0]) if argv and argv[0] and os.path.isfile(argv[0]) else None
    rel = os.path.relpath(os.path.abspath(path), REPO)
    side = {
        "schema": SCHEMA,
        "output": {"path": rel if not rel.startswith("..") else os.path.abspath(path), "sha256": sha256_file(path),
                   "rows": int(len(out)), "columns": list(out.columns),
                   "dtypes": {c: (col_types.get(c) or str(out[c].dtype)) for c in out.columns},
                   "first_time": int(tt[0]) if len(tt) else None, "last_time": int(tt[-1]) if len(tt) else None},
        "inputs": inputs,
        "command": {"argv": argv, "cwd": os.getcwd(), "executable": sys.executable,
                    "shell": shlex.join([sys.executable, "-I"] + argv) if argv else None,
                    "script_sha256": sha256_file(script) if script else None},
        "refcommon_sha256": sha256_file(os.path.abspath(__file__)),
        "git": git_info(),
        "env": env_info(),
        "created_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    for k, v in meta.items():
        if k in side:
            raise ValueError(f"meta key {k!r} is reserved")
        side[k] = v
    with open(sidecar_path(path), "w") as f:
        json.dump(_jsonable(side), f, indent=2, sort_keys=False)
        f.write("\n")
    return side


# pandas >= 3 parses floats exactly by default and deprecates float_precision; older pandas needs 'round_trip'.
_EXACT_CSV = {} if int(pd.__version__.split(".")[0]) >= 3 else {"float_precision": "round_trip"}


def read_outputs(path: str) -> Tuple[pd.DataFrame, Optional[Dict[str, Any]]]:
    """Read a reference output (exact doubles; the test suite checks the bitwise round trip) and its sidecar
    (None if absent)."""
    df = pd.read_csv(path, keep_default_na=False, na_values=[""], **_EXACT_CSV)
    if "time" not in df.columns:
        raise ValueError(f"{path}: no 'time' column")
    df["time"] = df["time"].astype(np.int64)
    sp = sidecar_path(path)
    meta = None
    if os.path.isfile(sp):
        with open(sp) as f:
            meta = json.load(f)
    return df, meta
