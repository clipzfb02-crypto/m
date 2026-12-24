#!/usr/bin/env python3
"""compare_pinets: compare a run_pinets.mjs output (PineTS plots) with a Python reference output, bar by bar.

    python -I compare_pinets.py --pinets OUT.json --ref REF.csv.gz --map "Pine plot title=ref_column" [--map ...]
           [--tol-rel 1e-9] [--tol-floor 1] [--exact col,...] [--warmup N] [--report FILE.md]
           [--auto-map] [--show 20] [--no-meta-check]

Inputs
    OUT.json   written by `node apex/validation/pine/run_pinets.mjs ... --out OUT.json`: {meta, times, plots, offsets}.
               times = chart bar open times (epoch ms); plots[title] = one value per bar, null = na (run_pinets.mjs
               extractPlots also maps non-finite numbers to null).
    REF.csv.gz written by refcommon.write_outputs(): column `time` + one column per series; NaN/empty = na.
               Its sidecar REF.meta.json (if present) is checked: one of its input SHA-256 values must equal
               OUT.json meta.data_sha256 and that input's skip must equal meta.skip (else exit 2; --no-meta-check
               turns both checks into warnings).

Matching rule (VALIDATION_PLAN §1.2, the Phase 6 parity contract)
    Bars are aligned by bar time. Every PineTS bar from the warm-up on must have a reference row; reference rows
    between the first and last PineTS bar that PineTS lacks are also alignment errors; reference rows outside that
    range are ignored (a reference may cover more bars; every helper is causal).
    na == na matches. One side na and the other not = an "na mismatch" (counted separately from value mismatches).
    Float columns: |pine - ref| <= tol_rel * max(tol_floor, |ref|) (default 1e-9 * max(1, |ref|), the §1.2 rule).
      The floor matters: PineTS rounds ta.* results to 10 decimals (Context.precision), an absolute 5e-11, which a
      pure relative test (--tol-floor 0) would flag on small values (FX ATR, ratios near 0).
    --exact columns (integers, booleans, states, flags, keys, prices that must be equal): pine == ref exactly.
    A string on either side matches only an equal string. PineTS booleans count as 1/0.
--warmup N skips PineTS bars 0..N-1 (bar_index < N, counted from the first bar the script saw, i.e. after
    --skip) for every column. Without --warmup, a per-column map {column: N} under "warmup" in the sidecar is used.
Exit status: 0 every compared value matches; 1 a value, na or alignment mismatch; 2 cannot compare (usage,
    missing file, plot or column, data hash or skip differs from the reference's input).

Library: compare(pinets, ref, mapping, ...) -> CompareResult (.ok, .exit_code, .text(), .markdown()).
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as _dt
import difflib
import json
import math
import os
import shlex
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon  # noqa: E402

__all__ = ["compare", "CompareResult", "ColumnResult", "Mismatch", "parse_map", "CompareError", "main"]


class CompareError(Exception):
    """The comparison cannot be made (exit status 2)."""


@dataclasses.dataclass
class Mismatch:
    bar: int            # PineTS bar index (0 = first bar the script saw)
    time: int           # bar open, epoch ms
    plot: str
    column: str
    kind: str           # "value" | "na"
    pine: Any
    ref: Any
    abs_err: Optional[float]
    rel_err: Optional[float]   # |pine - ref| / max(tol_floor, |ref|)


@dataclasses.dataclass
class ColumnResult:
    plot: str
    column: str
    mode: str                     # "tol" | "exact"
    warmup: int
    compared: int = 0             # bars compared (after warm-up, aligned)
    both_na: int = 0
    matched: int = 0              # includes both_na
    value_mismatch: int = 0
    na_pine_only: int = 0         # PineTS na, reference has a value
    na_ref_only: int = 0          # reference na, PineTS has a value
    max_abs: float = 0.0
    max_rel: float = 0.0
    worst_bar: Optional[int] = None
    first_bad_bar: Optional[int] = None

    @property
    def na_mismatch(self) -> int:
        return self.na_pine_only + self.na_ref_only

    @property
    def ok(self) -> bool:
        return self.value_mismatch == 0 and self.na_mismatch == 0


@dataclasses.dataclass
class CompareResult:
    pinets_path: Optional[str]
    ref_path: Optional[str]
    pinets_meta: Dict[str, Any]
    ref_meta: Optional[Dict[str, Any]]
    settings: Dict[str, Any]
    columns: List[ColumnResult]
    mismatches: List[Mismatch]            # the first `keep` mismatches, bar order then column order
    alignment: Dict[str, Any]
    warnings: List[str]
    errors: List[str]                     # reasons the comparison cannot be made (exit 2)

    @property
    def n_value(self) -> int:
        return sum(c.value_mismatch for c in self.columns)

    @property
    def n_na(self) -> int:
        return sum(c.na_mismatch for c in self.columns)

    @property
    def n_align(self) -> int:
        return int(self.alignment.get("pine_bars_missing_in_ref", 0)) + int(self.alignment.get("ref_rows_missing_in_pine", 0))

    @property
    def ok(self) -> bool:
        return not self.errors and self.n_value == 0 and self.n_na == 0 and self.n_align == 0

    @property
    def exit_code(self) -> int:
        if self.errors:
            return 2
        return 0 if self.ok else 1

    # ---------------------------------------------------------------------------------------- rendering
    def verdict(self) -> str:
        if self.errors:
            return "CANNOT COMPARE: " + "; ".join(self.errors)
        if self.ok:
            return f"MATCH ({sum(c.compared for c in self.columns)} values in {len(self.columns)} columns)"
        return (f"MISMATCH ({self.n_value} value, {self.n_na} na, {self.n_align} alignment)")

    def text(self, show: int = 20) -> str:
        pm = self.pinets_meta or {}
        L = [f"compare_pinets: PineTS {self.pinets_path} (script {pm.get('script')} sha256 {str(pm.get('script_sha256'))[:12]}..., "
             f"data {pm.get('data')} sha256 {str(pm.get('data_sha256'))[:12]}..., {pm.get('bars')} bars, skip {pm.get('skip')}, "
             f"PineTS {pm.get('pinets')})",
             f"  vs reference {self.ref_path} ({self.alignment.get('ref_rows', '?')} rows)",
             f"  settings: tol_rel={self.settings['tol_rel']:g} tol_floor={self.settings['tol_floor']:g} "
             f"exact={self.settings['exact'] or '-'} warmup={self.settings['warmup_desc']}"]
        for w in self.warnings:
            L.append(f"  WARNING: {w}")
        for e in self.errors:
            L.append(f"  ERROR: {e}")
        a = self.alignment
        if a:
            L.append(f"  alignment: {a.get('pine_bars', 0)} PineTS bars, {a.get('pine_bars_after_warmup', 0)} after warm-up; "
                     f"missing in reference {a.get('pine_bars_missing_in_ref', 0)}, reference rows missing in PineTS "
                     f"{a.get('ref_rows_missing_in_pine', 0)}, reference rows outside the run {a.get('ref_rows_outside', 0)}")
            for s in a.get("examples", [])[:5]:
                L.append(f"    {s}")
        for c in self.columns:
            tag = "OK " if c.ok else "BAD"
            L.append(f"  [{tag}] {c.plot!r} = {c.column} ({c.mode}, warm-up {c.warmup}): {c.compared} compared, "
                     f"{c.both_na} both na; {c.value_mismatch} value, {c.na_pine_only} na(pine only), "
                     f"{c.na_ref_only} na(ref only) mismatches; max abs {c.max_abs:.3g}, max rel {c.max_rel:.3g}"
                     + (f" at bar {c.worst_bar}" if c.worst_bar is not None and c.max_abs > 0 else ""))
        if self.mismatches:
            total = self.n_value + self.n_na
            L.append(f"  first {min(show, len(self.mismatches))} of {total} mismatches:")
            for m in self.mismatches[:show]:
                L.append("    " + _fmt_mismatch(m))
        L.append("VERDICT: " + self.verdict())
        return "\n".join(L)

    def markdown(self, show: int = 20, command: Optional[str] = None) -> str:
        pm = self.pinets_meta or {}
        L = ["# compare_pinets report", "",
             f"- **Verdict:** {self.verdict()}",
             f"- **Created:** {_dt.datetime.now(_dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}"]
        if command:
            L.append(f"- **Command:** `{command}`")
        L += [f"- **PineTS output:** `{self.pinets_path}` (sha256 `{self.settings.get('pinets_sha256')}`); script "
              f"`{pm.get('script')}` (sha256 `{pm.get('script_sha256')}`); data `{pm.get('data')}` (sha256 "
              f"`{pm.get('data_sha256')}`); {pm.get('bars')} bars, skip {pm.get('skip')}; PineTS {pm.get('pinets')}, "
              f"node {pm.get('node')}; aggregation {pm.get('aggregation')}",
              f"- **Reference:** `{self.ref_path}` (sha256 `{self.settings.get('ref_sha256')}`; sidecar "
              f"{'present' if self.ref_meta else 'absent'})",
              f"- **Rule:** floats |pine - ref| <= {self.settings['tol_rel']:g} x max({self.settings['tol_floor']:g}, |ref|); "
              f"exact columns: {', '.join(self.settings['exact']) or 'none'}; na == na; warm-up {self.settings['warmup_desc']}",
              ""]
        if self.warnings or self.errors:
            L += ["## Notes", ""] + [f"- ERROR: {e}" for e in self.errors] + [f"- WARNING: {w}" for w in self.warnings] + [""]
        a = self.alignment
        L += ["## Alignment", "",
              f"PineTS bars {a.get('pine_bars', 0)} ({a.get('pine_bars_after_warmup', 0)} after warm-up); missing in the "
              f"reference {a.get('pine_bars_missing_in_ref', 0)}; reference rows missing in PineTS "
              f"{a.get('ref_rows_missing_in_pine', 0)}; reference rows outside the run {a.get('ref_rows_outside', 0)}.", ""]
        L += ["## Columns", "",
              "| PineTS plot | reference column | mode | warm-up | compared | both na | value mism. | na (pine only) | na (ref only) | max abs | max rel | verdict |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for c in self.columns:
            L.append(f"| {_md(c.plot)} | {_md(c.column)} | {c.mode} | {c.warmup} | {c.compared} | {c.both_na} | "
                     f"{c.value_mismatch} | {c.na_pine_only} | {c.na_ref_only} | {c.max_abs:.3g} | {c.max_rel:.3g} | "
                     f"{'OK' if c.ok else 'MISMATCH'} |")
        if self.mismatches:
            L += ["", f"## First {min(show, len(self.mismatches))} mismatches", "",
                  "| bar | time (UTC) | plot = column | kind | PineTS | reference | abs err | rel err |",
                  "|---|---|---|---|---|---|---|---|"]
            for m in self.mismatches[:show]:
                L.append(f"| {m.bar} | {_iso(m.time)} | {_md(m.plot)} = {_md(m.column)} | {m.kind} | {_v(m.pine)} | "
                         f"{_v(m.ref)} | {_e(m.abs_err)} | {_e(m.rel_err)} |")
        L.append("")
        return "\n".join(L)


def _md(s: str) -> str:
    return str(s).replace("|", "\\|")


def _iso(ms: int) -> str:
    return _dt.datetime.fromtimestamp(ms / 1000, tz=_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _v(x: Any) -> str:
    if x is None:
        return "na"
    if isinstance(x, float):
        return "na" if math.isnan(x) else repr(x)
    return repr(x)


def _e(x: Optional[float]) -> str:
    return "-" if x is None else f"{x:.3g}"


def _fmt_mismatch(m: Mismatch) -> str:
    s = f"bar {m.bar} {_iso(m.time)} {m.plot!r}={m.column} {m.kind}: pine {_v(m.pine)} ref {_v(m.ref)}"
    if m.abs_err is not None:
        s += f" abs {m.abs_err:.3g} rel {m.rel_err:.3g}"
    return s


def parse_map(specs: Iterable[str]) -> List[Tuple[str, str]]:
    """'Pine plot title=ref_column' -> (title, column). Split at the LAST '=' (titles may contain '='; reference
    column names may not). A spec without '=' maps a title to the column of the same name."""
    out = []
    for s in specs:
        if "=" in s:
            title, col = s.rsplit("=", 1)
        else:
            title, col = s, s
        title, col = title.strip(), col.strip()
        if not title or not col:
            raise CompareError(f"bad --map {s!r}: expected 'Pine plot title=ref_column'")
        out.append((title, col))
    return out


def _sha(path: str) -> str:
    return refcommon.sha256_file(path)


def _to_cell(v: Any) -> Any:
    """A PineTS JSON plot value -> float (NaN for na) or str."""
    if v is None:
        return math.nan
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        return v
    return json.dumps(v, sort_keys=True)


def compare(pinets: Union[str, Dict[str, Any]], ref: Union[str, pd.DataFrame], mapping: Sequence[Tuple[str, str]], *,
            tol_rel: float = 1e-9, tol_floor: float = 1.0, exact: Sequence[str] = (), warmup: Optional[int] = None,
            ref_meta: Optional[Dict[str, Any]] = None, meta_check: bool = True, auto_map: bool = False,
            keep: int = 1000) -> CompareResult:
    """Compare PineTS plots with reference columns (see the module docstring for the rule).

    pinets   path of a run_pinets.mjs --out JSON, or the parsed dict ({meta, times, plots, offsets}).
    ref      path of a reference .csv.gz (sidecar read automatically) or a DataFrame with a `time` column.
    mapping  [(plot title, reference column), ...]; auto_map adds every plot title equal to a reference column.
    exact    reference columns (or plot titles) compared with ==.
    warmup   skip PineTS bars with bar_index < warmup for every column; None -> the sidecar's per-column "warmup"
             map (0 for columns it does not list).
    ref_meta sidecar dict for a DataFrame `ref` (optional).
    """
    warnings: List[str] = []
    errors: List[str] = []
    settings: Dict[str, Any] = {"tol_rel": float(tol_rel), "tol_floor": float(tol_floor), "exact": list(exact)}
    if not (tol_rel >= 0 and tol_floor >= 0):
        raise CompareError("tolerances must be >= 0")
    pinets_path = None
    if isinstance(pinets, str):
        pinets_path = pinets
        if not os.path.isfile(pinets):
            raise CompareError(f"PineTS output {pinets} not found")
        settings["pinets_sha256"] = _sha(pinets)
        with open(pinets) as f:
            P = json.load(f)
    else:
        P = pinets
    for k in ("times", "plots"):
        if k not in P:
            raise CompareError(f"PineTS output has no {k!r} (not a run_pinets.mjs --out file)")
    pmeta = P.get("meta", {}) or {}
    ref_path = None
    if isinstance(ref, str):
        ref_path = ref
        if not os.path.isfile(ref):
            raise CompareError(f"reference {ref} not found")
        settings["ref_sha256"] = _sha(ref)
        R, side = refcommon.read_outputs(ref)
        ref_meta = side if ref_meta is None else ref_meta
    else:
        R = ref.copy()
        if "time" not in R.columns:
            raise CompareError("reference DataFrame has no 'time' column")
        R["time"] = R["time"].astype(np.int64)

    # ---- provenance checks
    if ref_meta:
        ins = ref_meta.get("inputs") or ([ref_meta["input"]] if "input" in ref_meta else [])
        dsha = pmeta.get("data_sha256")
        hit = [i for i in ins if i.get("sha256") == dsha]
        if dsha is None:
            warnings.append("PineTS meta has no data_sha256; the data hash cannot be checked")
        elif not hit:
            msg = (f"data hash differs: PineTS data {pmeta.get('data')} sha256 {dsha} is not an input of the reference "
                   f"({', '.join(str(i.get('path')) + ' ' + str(i.get('sha256'))[:12] for i in ins) or 'no inputs recorded'})")
            (errors if meta_check else warnings).append(msg)
        else:
            rskip, pskip = hit[0].get("skip", 0) or 0, pmeta.get("skip", 0) or 0
            if int(rskip) != int(pskip):
                msg = (f"skip differs: PineTS ran with skip {pskip}, the reference input has skip {rskip}; RMA seeds and "
                       f"warm-ups then differ (compute the reference with load(..., skip={pskip}))")
                (errors if meta_check else warnings).append(msg)
    elif ref_path:
        warnings.append("reference has no sidecar .meta.json; data hash and skip not checked")

    times = np.asarray(P["times"], dtype=np.int64)
    if len(times) > 1 and not np.all(np.diff(times) > 0):
        raise CompareError("PineTS times are not strictly increasing")
    plots: Dict[str, List[Any]] = P["plots"]
    rtimes = R["time"].to_numpy(dtype=np.int64)
    if len(rtimes) > 1 and not np.all(np.diff(rtimes) > 0):
        raise CompareError("reference times are not strictly increasing (duplicate or unsorted rows)")

    # ---- mapping
    pairs = list(mapping)
    if auto_map:
        have = {p for p, _ in pairs}
        for t in plots:
            if t in R.columns and t != "time" and t not in have:
                pairs.append((t, t))
    if not pairs:
        raise CompareError("nothing to compare: give --map 'Pine plot title=ref_column' (or --auto-map)")
    for title, col in pairs:
        if title not in plots:
            sug = difflib.get_close_matches(title, list(plots), n=3)
            errors.append(f"plot {title!r} not in the PineTS output" + (f" (close: {sug})" if sug else ""))
        if col not in R.columns:
            sug = difflib.get_close_matches(col, [c for c in R.columns if c != "time"], n=3)
            errors.append(f"column {col!r} not in the reference" + (f" (close: {sug})" if sug else ""))
    exact_set = set(exact)
    unknown = [e for e in exact_set if e not in {c for _, c in pairs} and e not in {t for t, _ in pairs}]
    if unknown:
        warnings.append(f"--exact names not in the mapping: {unknown}")
    offsets = P.get("offsets") or {}
    for title, _ in pairs:
        if offsets.get(title):
            warnings.append(f"plot {title!r} has offset {offsets[title]}: values are compared on the bar that "
                            f"{'displays' if pmeta.get('display_offsets') else 'computed'} them (run_pinets.mjs "
                            f"--display-offsets {'on' if pmeta.get('display_offsets') else 'off'})")

    # ---- warm-up per column
    wmap = (ref_meta or {}).get("warmup") if warmup is None else None
    if warmup is not None:
        if warmup < 0:
            raise CompareError("--warmup must be >= 0")
        settings["warmup_desc"] = str(warmup)
    elif isinstance(wmap, dict) and wmap:
        settings["warmup_desc"] = "per column from the sidecar"
    else:
        settings["warmup_desc"] = "0"

    def wu(col: str) -> int:
        if warmup is not None:
            return int(warmup)
        if isinstance(wmap, dict):
            return int(wmap.get(col, 0) or 0)
        return 0

    # ---- alignment
    pos = pd.Index(rtimes).get_indexer(times)             # reference row of each PineTS bar, -1 if missing
    gmin = min((wu(c) for _, c in pairs), default=0) if not errors else 0
    alignment: Dict[str, Any] = {"pine_bars": int(len(times)), "ref_rows": int(len(rtimes)),
                                 "pine_bars_after_warmup": int(max(0, len(times) - gmin))}
    miss = np.flatnonzero(pos[gmin:] < 0) + gmin
    alignment["pine_bars_missing_in_ref"] = int(len(miss))
    ex = [f"PineTS bar {int(i)} {_iso(int(times[i]))} has no reference row" for i in miss[:3]]
    if len(times):
        inside = (rtimes >= times[gmin] if gmin < len(times) else np.zeros(len(rtimes), bool)) & (rtimes <= times[-1])
        extra = np.flatnonzero(inside & ~np.isin(rtimes, times))
        alignment["ref_rows_missing_in_pine"] = int(len(extra))
        ex += [f"reference row {_iso(int(rtimes[j]))} is not a PineTS bar" for j in extra[:3]]
        alignment["ref_rows_outside"] = int(((rtimes < times[0]) | (rtimes > times[-1])).sum())
    alignment["examples"] = ex

    result = CompareResult(pinets_path, ref_path, pmeta, ref_meta, settings, [], [], alignment, warnings, errors)
    if errors:
        return result

    # ---- values
    allm: List[Mismatch] = []
    for title, col in pairs:
        mode = "exact" if (col in exact_set or title in exact_set) else "tol"
        w = wu(col)
        cr = ColumnResult(title, col, mode, w)
        pv = plots[title]
        if len(pv) != len(times):
            raise CompareError(f"plot {title!r} has {len(pv)} values for {len(times)} bars")
        rv = R[col].to_numpy()
        for i in range(w, len(times)):
            j = pos[i]
            if j < 0:
                continue                              # counted in alignment
            p = _to_cell(pv[i])
            r = rv[j]
            if isinstance(r, (np.bool_, bool)):
                r = 1.0 if r else 0.0
            elif isinstance(r, (np.integer, np.floating, int, float)):
                r = float(r)
            elif r is None or (isinstance(r, float) and math.isnan(r)):
                r = math.nan
            cr.compared += 1
            p_str, r_str = isinstance(p, str), isinstance(r, str)
            if p_str or r_str:
                if p == r:
                    cr.matched += 1
                    continue
                kind = "na" if (not p_str and math.isnan(p)) or (not r_str and math.isnan(r)) else "value"
                if kind == "na":
                    if not p_str and math.isnan(p):
                        cr.na_pine_only += 1
                    else:
                        cr.na_ref_only += 1
                else:
                    cr.value_mismatch += 1
                if cr.first_bad_bar is None:
                    cr.first_bad_bar = i
                allm.append(Mismatch(i, int(times[i]), title, col, kind, p, r, None, None))
                continue
            # PineTS cannot export +-inf (extractPlots writes null), so a non-finite reference value is na here
            if not math.isfinite(r):
                r = math.nan
            pn, rn = math.isnan(p), math.isnan(r)
            if pn and rn:
                cr.both_na += 1
                cr.matched += 1
                continue
            if pn or rn:
                if pn:
                    cr.na_pine_only += 1
                else:
                    cr.na_ref_only += 1
                if cr.first_bad_bar is None:
                    cr.first_bad_bar = i
                allm.append(Mismatch(i, int(times[i]), title, col, "na", p, r, None, None))
                continue
            d = abs(p - r)
            rel = d / max(tol_floor, abs(r)) if max(tol_floor, abs(r)) > 0 else (0.0 if d == 0 else math.inf)
            if d > cr.max_abs:
                cr.max_abs = d
                cr.worst_bar = i
            if rel > cr.max_rel:
                cr.max_rel = rel
            good = (p == r) if mode == "exact" else (d <= tol_rel * max(tol_floor, abs(r)))
            if good:
                cr.matched += 1
            else:
                cr.value_mismatch += 1
                if cr.first_bad_bar is None:
                    cr.first_bad_bar = i
                allm.append(Mismatch(i, int(times[i]), title, col, "value", p, r, d, rel))
        result.columns.append(cr)
    order = {(t, c): k for k, (t, c) in enumerate(pairs)}
    allm.sort(key=lambda m: (m.bar, order[(m.plot, m.column)]))
    result.mismatches = allm[:keep]
    return result


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Exit: 0 match, 1 mismatch, 2 cannot compare. See the module docstring.")
    ap.add_argument("--pinets", required=True, help="run_pinets.mjs --out JSON")
    ap.add_argument("--ref", required=True, help="reference .csv.gz written by refcommon.write_outputs")
    ap.add_argument("--map", action="append", default=[], metavar="'TITLE=COLUMN'",
                    help="Pine plot title = reference column (repeatable; split at the last '=')")
    ap.add_argument("--auto-map", action="store_true", help="also map every plot title equal to a reference column")
    ap.add_argument("--tol-rel", type=float, default=1e-9, help="relative tolerance (default 1e-9)")
    ap.add_argument("--tol-floor", type=float, default=1.0,
                    help="tolerance = tol_rel * max(tol_floor, |ref|) (default 1, VALIDATION_PLAN §1.2)")
    ap.add_argument("--exact", action="append", default=[], metavar="COL,...",
                    help="reference columns (or plot titles) that must be equal exactly (repeatable, comma list)")
    ap.add_argument("--warmup", type=int, default=None,
                    help="skip PineTS bars with bar_index < N (default: the sidecar's per-column warmup, else 0)")
    ap.add_argument("--report", default=None, help="also write a Markdown report to this file")
    ap.add_argument("--show", type=int, default=20, help="mismatches to print (default 20)")
    ap.add_argument("--no-meta-check", action="store_true",
                    help="a data-hash or skip difference against the sidecar is a warning, not an error")
    a = ap.parse_args(argv)
    exact = [e.strip() for s in a.exact for e in s.split(",") if e.strip()]
    cmdline = shlex.join([os.path.basename(sys.executable), "-I", os.path.relpath(__file__)] + list(argv if argv is not None else sys.argv[1:]))
    try:
        res = compare(a.pinets, a.ref, parse_map(a.map), tol_rel=a.tol_rel, tol_floor=a.tol_floor, exact=exact,
                      warmup=a.warmup, meta_check=not a.no_meta_check, auto_map=a.auto_map,
                      keep=max(a.show, 1000))
    except CompareError as e:
        print(f"compare_pinets: CANNOT COMPARE: {e}", file=sys.stderr)
        return 2
    print(res.text(show=a.show))
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w") as f:
            f.write(res.markdown(show=a.show, command=cmdline))
    return res.exit_code


if __name__ == "__main__":
    sys.exit(main())
