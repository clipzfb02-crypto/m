#!/usr/bin/env python3
"""vpd: the VP-D, P6-F1 and §3.7 forecast analyser on SUT-R records (Phase 6 gap G8).

    $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps RUN1.json.gz RUN2.json.gz ... --out DIR
    $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps STREAM_DIR ... --out OUT.json     # runner form (a .json path)
    $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dry-run --out OUT.json                  # synthetic plumbing only
    APEX_VPD_DUMPS=RUN1.json.gz:RUN2.json.gz $PY -I .../vpd.py --out OUT.json        # the runner slot (no --dumps)

Inputs are SUT-R runs written by `ref/tests/run_plain.py --dump PATH` (records + meta + the run's OHLC; the
start-point checker's format, `tools/start_point_check.sutr_dump`; plus the vpd export under the key `vpdx`, on by
default with --dump) or `--stream-dir DIR` (manifest.json plus one pickle per field; with the export on, the default,
also meta.json, ohlc.json.gz and vpdx.json + vpdx_*.pkl; an older stream dir has no OHLC and no meta, so every
family that needs prices reads NOT COMPUTABLE for it).
One dump = one (dataset, TF, H, inputs) run. H in {20, 60, 120} needs one run per H.

Plan text implemented (apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md, frozen head + DEV entries):
- §3.4 P6-F1 (DEV-69 V-10 finite-sample reference); §3.5 VP-D1 (DEV-60 V-1 matched random-level arm), VP-D2, D3
  (DEV-69 V-9 splits), VP-D4 (DEV-16 capped group, DEV-69 V-9 time-of-day and V-10, DEV-70 V-5 D11 rows), VP-D5,
  VP-D6 (DEV-67), VP-D7 (DEV-63), VP-D9, VP-D10 (DEV-56 event list), VP-D12 (DEV-69 CR-2 arm); §3.7 forecast
  metrics, O6 coverage with DEV-69 V-12 (Kupiec, Christoffersen, CRPS), the path vs the random walk, the ablation
  (m17_prior_cell = none, levelLearner = Off); §3.5 last line and §5 item 6 (BH q = 0.10 over descriptive flags);
  §5 items 4 and 8 (every interval uses max(bootstrap SE, HAC SE); every rate with n and an interval; every null
  with its MDE). DEV-56 (R-106, DOL only): no BUY/SELL, marker, cost or trade family is computed here.
- A family whose input field SUT-R does not emit reads "NOT COMPUTABLE (field missing: ...)": nothing is guessed.
  VP-D2, D3, D6, D7, D12, §3.7 O5 and the CRPS need SUT-R's vpd export (ref/sutr_vpdx.py; run_plain --vpdx).

Exit status (runner plug-in contract, runner/README.md): 0 = every pass-rule family (P6-F1, VP-D1, VP-D4) PASS;
1 = any FAIL; 3 = NOT RUN (no dumps, dry run, or a pass-rule family not computable); 4 = input error. The --out JSON
holds {"families": {runner family id: {"status", "reason"}}} plus the full report.

Data-touch rule (VP §2.2, phase6/DATA_TOUCH.md): this tool never opens apex/validation/data/ (a --dumps path that
resolves inside it is refused). It computes statistics only on the dumps it is given.
"""
from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import json
import math
import os
import pickle
import platform
import shlex
import sys
from collections import OrderedDict, deque
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import vpdstats as VS  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
DATA_DIR = os.path.join(ROOT, "apex", "validation", "data")
VP_PATH = os.path.join(ROOT, "apex", "APEX_KNOWLEDGE_BASE", "33_VALIDATION", "VALIDATION_PLAN.md")
PREREG = os.path.join(ROOT, "apex", "APEX_TESTS", "phase6", "prereg.sha256")
VERSION = "1.0"
DUMPS_ENV = "APEX_VPD_DUMPS"                     # dump paths for a runner call (os.pathsep-separated)

PASS, FAIL, NOT_RUN, NC, REPORTED = "PASS", "FAIL", "NOT RUN", "NOT COMPUTABLE", "REPORTED"
D11_CUT_MS = int(datetime.datetime(2026, 12, 17, tzinfo=datetime.timezone.utc).timestamp() * 1000)   # DEV-70
WARM_BAR = 513                                   # bar_index >= 513 (ARCH; FORECAST §4.1)
H_GRID = (20, 60, 120)                           # VP-D4 / P6-F1 horizons
V1_SEED, V1_DRAWS = 20261217, 5                  # DEV-60 V-1
W5_FLOOR, W5_NEFF = 0.74, 25                     # VP-D4 W5
PROV_BAND = (0.74, 0.80)                         # E1 §11.5 band for n_eff-provisional cells
E4_SWITCH_BAND, E4_RATIO_BAND = (17.0, 22.0), (2.5, 2.7)   # VP-D5 reference (E4 R1)
BH_Q = 0.10
CONE_NONE, CONE_U0, CONE_PROV, CONE_NORMAL = 0, 1, 2, 3    # sutr_types.ConeStatus (SUT-R numbers)
VSTATE_WARMUP = -1                                          # sutr_types.vstate_code
PRIOR_NONE, PRIOR_RESEARCH = 0, 1                           # sutr_types.PriorCell

# VP-D2, D3, D6, D7, D12, §3.7 O5 and the O6 CRPS read SUT-R's vpd export (section 6b; ref/sutr_vpdx.py): per-probe O5
# rows, per-object M06 rows, session levels with EXACT/APPROX and r7From, the per-bar first-touch triple and the M20
# k = H ring push log. A run without it reads NOT COMPUTABLE for those families (MISSING_VPDX), nothing is guessed.


# =====================================================================================================================
# 1. Loading SUT-R runs
# =====================================================================================================================

class InputError(Exception):
    pass


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    if os.path.isdir(path):
        for name in sorted(os.listdir(path)):
            p = os.path.join(path, name)
            if os.path.isfile(p):
                h.update(name.encode())
                with open(p, "rb") as f:
                    for b in iter(lambda: f.read(1 << 20), b""):
                        h.update(b)
        return h.hexdigest()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _refuse_data_lab(path: str) -> None:
    p = os.path.realpath(path)
    d = os.path.realpath(DATA_DIR)
    if p == d or p.startswith(d + os.sep):
        raise InputError(f"{path}: inside apex/validation/data/ (VP §2.2 data-touch rule): refused")


def _tf_minutes(tf: Any) -> Optional[float]:
    s = str(tf or "").strip().upper()
    if not s:
        return None
    if s.isdigit():
        return float(s)
    unit = {"S": 1 / 60.0, "D": 1440.0, "W": 10080.0, "M": 43200.0}
    num, u = s[:-1], s[-1]
    if u in unit:
        return (float(num) if num else 1.0) * unit[u]
    return None


class Run:
    """One SUT-R run: records (field -> list), meta, OHLC (or None for a stream dir)."""

    def __init__(self, name: str, path: str, records: Dict[str, Sequence[Any]], meta: Dict[str, Any],
                 ohlc: Optional[Dict[str, Sequence[Any]]], kind: str, sha256: str = "",
                 vpdx: Optional[Dict[str, Any]] = None):
        self.name, self.path, self.kind, self.sha256 = name, path, kind, sha256
        self.raw, self.meta = records, dict(meta or {})
        self.n = len(next(iter(records.values()))) if records else 0
        self._cache: Dict[str, np.ndarray] = {}
        self.vpdx = vpdx                     # SUT-R's vpd export (ref/sutr_vpdx.py), or None
        self._vx: Dict[str, Any] = {}
        if vpdx is not None:
            for f, v in (vpdx.get("bars") or {}).items():
                if len(v) != self.n:
                    raise InputError(f"{path}: vpdx bar field {f} holds {len(v)} values, records {self.n}")
        self.ohlc = None
        if ohlc is not None:
            self.ohlc = {k: np.asarray(ohlc[k], dtype=float if k != "time" else np.int64)
                         for k in ("time", "open", "high", "low", "close") if k in ohlc}
            if len(self.ohlc.get("time", ())) != self.n:
                raise InputError(f"{path}: OHLC holds {len(self.ohlc.get('time', ()))} bars, records {self.n}")
        H = self.meta.get("H")
        if H is None and "hH" in records and self.n:
            H = int(records["hH"][0])
        self.H = int(H) if H is not None else None
        self.tf_min = _tf_minutes(self.meta.get("tf"))
        if self.tf_min is None and self.ohlc is not None and self.n > 2:
            self.tf_min = float(np.median(np.diff(self.ohlc["time"]))) / 60000.0
        self.symbol = str(self.meta.get("symbol") or "?")

    def pack(self) -> "Run":
        """The same run in less memory: main() holds every dump at once, about 870,000 bars of 206 fields. A field of
        numbers, booleans and None becomes the float array f() would build from it; the tuple fields (r67*, hold*),
        which f() cannot read, keep their name only. The rows of a vpdx table become the columns of vx_table()."""
        for k, v in self.raw.items():
            num = all(x is None or isinstance(x, (int, float)) for x in v)
            self.raw[k] = self.f(k) if num else None
        for k in list((self.vpdx or {}).get("tables") or {}):
            self.vx_table(k)
            self.vpdx["tables"][k] = dict(self.vpdx["tables"][k], rows=None)
        return self

    # -- fields ---------------------------------------------------------------------------------------------------
    def has(self, *names: str) -> bool:
        return all(n in self.raw for n in names)

    def missing(self, names: Sequence[str], need_ohlc: bool = False) -> List[str]:
        m = [n for n in names if n not in self.raw]
        if need_ohlc and self.ohlc is None:
            m.append("OHLC and bar times (a --stream-dir run carries none; use run_plain.py --dump)")
        if self.H is None:
            m.append("H (meta.H or the hH field)")
        return m

    def f(self, name: str) -> np.ndarray:
        """A record field as a float array (None -> nan, bool -> 0/1)."""
        if name not in self._cache:
            v = self.raw[name]
            self._cache[name] = np.array([np.nan if x is None else float(x) for x in v], dtype=float)
        return self._cache[name]

    @property
    def time(self) -> Optional[np.ndarray]:
        return None if self.ohlc is None else self.ohlc["time"]

    @property
    def weeks(self) -> np.ndarray:
        if self.ohlc is None:
            return np.full(self.n, -1, dtype=np.int64)       # one block: bootstrap SE n/a, HAC only
        return VS.week_id(self.ohlc["time"])

    @property
    def tfsec(self) -> Optional[int]:
        return None if self.tf_min is None else int(round(self.tf_min * 60))

    def engine_mask(self) -> np.ndarray:
        if "engine" in self.raw:
            return self.f("engine") > 0
        return np.ones(self.n, dtype=bool)

    # -- the vpd export (sutr_vpdx) ---------------------------------------------------------------------------
    def vx_meta(self) -> Dict[str, Any]:
        return dict((self.vpdx or {}).get("meta") or {})

    def vx_table(self, name: str) -> Optional[Dict[str, np.ndarray]]:
        """A vpdx table as columns (numbers -> float arrays with None as nan; strings -> object arrays)."""
        key = "tab:" + name
        if key not in self._vx:
            t = ((self.vpdx or {}).get("tables") or {}).get(name)
            if t is None:
                return None
            rows = list(t["rows"])
            self._vx[key] = {f: _col([r[j] for r in rows]) for j, f in enumerate(t["fields"])}
        return self._vx[key]

    def vx_bar(self, name: str) -> Optional[list]:
        """A vpdx per-bar field as a list of length n (None off engine bars), or None when absent."""
        b = ((self.vpdx or {}).get("bars") or {}).get(name)
        return None if b is None else list(b)

    def vx_barf(self, name: str) -> np.ndarray:
        key = "bar:" + name
        if key not in self._vx:
            self._vx[key] = np.array([np.nan if x is None else float(x) for x in self.vx_bar(name)], dtype=float)
        return self._vx[key]

    def header(self) -> Dict[str, Any]:
        keep = ("symbol", "tf", "H", "mode", "n", "firstTime", "sutr_version", "dsCount", "skip", "m17_prior_cell")
        h = {k: self.meta.get(k) for k in keep if k in self.meta}
        h.update({"name": self.name, "path": self.path, "kind": self.kind, "sha256": self.sha256, "bars": self.n,
                  "levelLearner": (self.meta.get("inputs") or {}).get("levelLearner"),
                  "vpdx": None if self.vpdx is None else (self.vx_meta().get("version") or "?")})
        if self.ohlc is not None and self.n:
            h["first_bar_utc"] = _utc(self.ohlc["time"][0])
            h["last_bar_utc"] = _utc(self.ohlc["time"][-1])
            h["d11_bars"] = int(np.sum(self.ohlc["time"] >= D11_CUT_MS))
        return h


def _col(vals: Sequence[Any]) -> np.ndarray:
    if all(v is None or isinstance(v, (int, float)) for v in vals):
        return np.array([np.nan if v is None else float(v) for v in vals], dtype=float)
    out = np.empty(len(vals), dtype=object)
    out[:] = list(vals)
    return out


def _utc(ms) -> str:
    return datetime.datetime.fromtimestamp(int(ms) / 1000.0, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")


def _read_pickles(fp: str, n: int) -> list:
    vals: list = []
    if os.path.exists(fp):
        with open(fp, "rb") as fh:
            while True:
                try:
                    vals.extend(pickle.load(fh))
                except EOFError:
                    break
    if len(vals) != int(n):
        raise InputError(f"{fp}: {len(vals)} values, the manifest says {n}")
    return vals


def _read_stream_dir(path: str) -> Tuple[Dict[str, list], Dict[str, Any], Optional[Dict[str, list]],
                                         Optional[Dict[str, Any]]]:
    """run_plain.py --stream-dir layout: manifest.json {fields: [{name, file, n}], plots, chunk, sutr_version} and one
    file per field holding pickled chunks (lists) appended in bar order (run_plain.StreamField). A directory written
    with the vpd export (run_plain --vpdx, the default with --stream-dir) also holds meta.json (the dump's meta keys),
    ohlc.json.gz (the run's own bars) and vpdx.json + vpdx_*.pkl (sutr_vpdx); each is optional."""
    with open(os.path.join(path, "manifest.json")) as f:
        man = json.load(f)
    rec: Dict[str, list] = {}
    for x in man["fields"]:
        rec[x["name"]] = _read_pickles(os.path.join(path, x["file"]), int(x["n"]))
    meta: Dict[str, Any] = {"sutr_version": man.get("sutr_version")}
    mp = os.path.join(path, "meta.json")
    if os.path.isfile(mp):
        with open(mp) as f:
            meta.update(json.load(f))
    ohlc = None
    op_ = os.path.join(path, "ohlc.json.gz")
    if os.path.isfile(op_):
        with gzip.open(op_, "rt", encoding="utf-8") as f:
            ohlc = json.load(f)
    vx = None
    vp = os.path.join(path, "vpdx.json")
    if os.path.isfile(vp):
        with open(vp) as f:
            vm = json.load(f)
        bars = {k: _read_pickles(os.path.join(path, x["file"]), int(x["n"])) for k, x in vm["bars"].items()}
        tables = {}
        for k, x in vm["tables"].items():
            rows = x["rows"] if "rows" in x else _read_pickles(os.path.join(path, x["file"]), int(x["n"]))
            tables[k] = {"fields": x["fields"], "rows": rows}
        vx = {"meta": vm["meta"], "bars": bars, "tables": tables}
        meta.setdefault("m17_prior_cell", (vm.get("meta") or {}).get("m17_prior_cell"))
    return rec, meta, ohlc, vx


def load_run(path: str) -> Run:
    _refuse_data_lab(path)
    if os.path.isdir(path):
        if not os.path.isfile(os.path.join(path, "manifest.json")):
            raise InputError(f"{path}: a directory without manifest.json (not a --stream-dir run)")
        rec, meta, ohlc, vx = _read_stream_dir(path)
        return Run(os.path.basename(os.path.normpath(path)), path, rec, meta, ohlc, "stream-dir", _sha256(path), vx)
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        d = json.load(fh)
    if "records" not in d:
        raise InputError(f"{path}: no 'records' (not a run_plain.py --dump file)")
    return run_from_dict(d, path, _sha256(path))


def run_from_dict(d: Dict[str, Any], path: str = "<memory>", sha: str = "") -> Run:
    meta = d.get("meta") or {}
    tag = f"{meta.get('symbol', '?')}_{meta.get('tf', '?')}_H{meta.get('H', '?')}"
    return Run(tag, path, d["records"], meta, d.get("ohlc"), "dump", sha, d.get("vpdx"))


def _unique_names(runs: List[Run]) -> None:
    seen: Dict[str, int] = {}
    for r in runs:
        seen[r.name] = seen.get(r.name, 0) + 1
    k: Dict[str, int] = {}
    for r in runs:
        if seen[r.name] > 1:
            k[r.name] = k.get(r.name, 0) + 1
            r.name = f"{r.name}#{k[r.name]}"


def _nc(missing: Sequence[str]) -> str:
    return f"{NC} (field missing: {', '.join(missing)})"


# =====================================================================================================================
# 2. Shared observation builders
# =====================================================================================================================

TARGET_FIELDS = ("tgtUp", "tgtDn", "dsUp", "dsDn", "dUp", "dDn")


def target_obs(run: Run) -> Dict[str, np.ndarray]:
    """Bar-level leading targets of both sides (VP-D1; §3.7 O1): on every engine bar, each side whose leading target
    T+ / T- exists (the plots "Target ▲/▼ price") gives one observation (t, side, level, d, DS, p_prior, p_disp, reach,
    k4On), with the O1 label (strict trade-through within H; censored at the end of the data). This is NOT the one
    shown target dolLv: ARCH R-142's hold decides dolLv, and R-142 / R-146 leave T+ / T-, their Draw Scores, reaches
    and O1's population per side, so no family here reads the shown side or any hold field. RT-21 scores dolLv."""
    eng = run.engine_mask()
    hi, lo = run.ohlc["high"], run.ohlc["low"]
    cols: Dict[str, List[np.ndarray]] = {k: [] for k in ("t", "side", "lev", "d", "ds", "pp", "pd", "rch", "k4", "pc")}
    for side, sfx in ((1, "Up"), (-1, "Dn")):
        lev, d = run.f("tgt" + sfx), run.f("d" + sfx)
        ok = eng & np.isfinite(lev) & np.isfinite(d)
        t = np.flatnonzero(ok)
        cols["t"].append(t)
        cols["side"].append(np.full(t.size, side))
        cols["lev"].append(lev[t])
        cols["d"].append(d[t])
        for key, fld in (("ds", "ds" + sfx), ("pp", "pPrior" + sfx), ("pd", "pDisp" + sfx), ("rch", "reach" + sfx)):
            cols[key].append(run.f(fld)[t] if fld in run.raw else np.full(t.size, np.nan))
        cols["k4"].append(run.f("k4On")[t] if "k4On" in run.raw else np.zeros(t.size))
        cols["pc"].append(run.f("priorCell")[t] if "priorCell" in run.raw else np.full(t.size, np.nan))
    o = {k: np.concatenate(v) for k, v in cols.items()}
    order = np.lexsort((o["side"], o["t"]))                 # time order (HAC needs it)
    o = {k: v[order] for k, v in o.items()}
    o["t"] = o["t"].astype(np.int64)
    o["side"] = o["side"].astype(np.int64)
    o["y"] = VS.strict_reach(hi, lo, o["t"], o["lev"], o["side"], int(run.H))
    o["week"] = run.weeks[o["t"]]
    return o


def decile(ds: np.ndarray) -> np.ndarray:
    """DS decile q = 1..10 from the DS value (DS is a 0-100 percentile score, M17: round(100 #{x <= eta}/#R)):
    q = min(10, floor(DS / 10) + 1). README "Open interpretations" 1."""
    return np.clip(np.floor(ds / 10.0), 0, 9).astype(int) + 1


# =====================================================================================================================
# 3. VP-D1 (claim 1) and the V-1 matched random-level arm (DEV-60)
# =====================================================================================================================

def _decile_rates(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    r = np.full(10, np.nan)
    for k in range(1, 11):
        m = q == k
        if m.any():
            r[k - 1] = y[m].mean()
    return r


def _slope_over_deciles(r: np.ndarray) -> float:
    qs = np.arange(1, 11, dtype=float)
    ok = np.isfinite(r)
    if ok.sum() < 2:
        return math.nan
    return float(np.polyfit(qs[ok], r[ok], 1)[0])


def _slope_influence(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    """psi_i such that the decile-mean OLS slope minus its value ~ mean(psi): slope = sum_q w_q r_q with
    w_q = (q - qbar) / sum (q - qbar)^2 over non-empty deciles; psi_i = N w_{q_i} (y_i - r_{q_i}) / n_{q_i}."""
    r = _decile_rates(y, q)
    ok = np.isfinite(r)
    qs = np.arange(1, 11, dtype=float)
    qb = qs[ok].mean()
    den = np.sum((qs[ok] - qb) ** 2)
    w = np.where(ok, (qs - qb) / den if den > 0 else 0.0, 0.0)
    nq = np.array([np.sum(q == k) for k in range(1, 11)], dtype=float)
    N = y.size
    return N * w[q - 1] * (y - r[q - 1]) / np.maximum(nq[q - 1], 1.0)


def v1_placebo(run: Run, o: Dict[str, np.ndarray], seed: int = V1_SEED, draws: int = V1_DRAWS) -> Dict[str, Any]:
    """DEV-60 V-1: for each leading target (t, side, d, H) draw `draws` placebo origins t' without replacement from
    the engine bars of the same dataset, in the same volatility tercile, with |t' - t| >= H (seed 20261217); the
    placebo level C_{t'} + side * d * A_{t'} (A = ATR14) is labelled with the same strict touch rule and H. Origins
    whose window would run past the data are not drawn (their outcome is undefined)."""
    miss = run.missing(("terc", "atr14"), need_ohlc=True)
    if miss:
        return {"status": _nc(miss)}
    H, n = int(run.H), run.n
    C, A, g = run.ohlc["close"], run.f("atr14"), run.f("terc")
    eng = run.engine_mask()
    elig = eng & np.isfinite(g) & np.isfinite(A) & (A > 0) & (np.arange(n) + H <= n - 1)
    pools = {k: np.flatnonzero(elig & (g == k)) for k in (0, 1, 2)}
    rng = np.random.default_rng(seed)
    m = o["t"].size
    tt = np.full((m, draws), -1, dtype=np.int64)
    short = 0
    for i in range(m):
        gi = g[o["t"][i]]
        if not np.isfinite(gi):
            continue
        pool = pools[int(gi)]
        t = int(o["t"][i])
        a = np.searchsorted(pool, t - H, side="right")          # pool[:a] <= t - H
        b = np.searchsorted(pool, t + H, side="left")           # pool[b:] >= t + H
        ne = a + (pool.size - b)
        k = min(draws, ne)
        if k < draws:
            short += 1
        if k == 0:
            continue
        pick = rng.choice(ne, size=k, replace=False)
        pick = np.where(pick < a, pick, pick - a + b)
        tt[i, :k] = pool[pick]
    flat = tt.ravel()
    okf = flat >= 0
    sides = np.repeat(o["side"], draws)
    dd = np.repeat(o["d"], draws)
    lev = np.full(flat.size, np.nan)
    lev[okf] = C[flat[okf]] + sides[okf] * dd[okf] * A[flat[okf]]
    yr = np.full(flat.size, np.nan)
    yr[okf] = VS.strict_reach(run.ohlc["high"], run.ohlc["low"], flat[okf], lev[okf], sides[okf], H)
    yr = yr.reshape(m, draws)
    cnt = np.isfinite(yr).sum(axis=1)
    ybar = np.where(cnt > 0, np.nansum(yr, axis=1) / np.maximum(cnt, 1), np.nan)
    return {"status": REPORTED, "y_rand": ybar, "short_obs": int(short), "draws": draws, "seed": seed}


def family_vp_d1(runs: List[Run], B: int, seed: int, flags: List[Dict[str, Any]]) -> Dict[str, Any]:
    """§3.5 VP-D1 (claim 1, AC-15): r_q per DS decile, Spearman rho(q, r_q) per dataset, pooled slope of r_q on q
    with a week-block bootstrap CI (the §5 item 4 interval). Pass: rho > 0 on every dataset and the pooled CI above
    0. Plus DEV-60's report-only V-1 arm."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D1; DEV-60 (V-1)", "datasets": [], "not_computable": []}
    pooled_y, pooled_q, pooled_w, pooled_ps, pooled_qp, pooled_wp = [], [], [], [], [], []
    for run in runs:
        miss = run.missing(TARGET_FIELDS, need_ohlc=True)
        if miss:
            res["not_computable"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        o = target_obs(run)
        ok = np.isfinite(o["y"]) & np.isfinite(o["ds"])
        if not ok.any():
            res["datasets"].append({"dataset": run.name, "status": f"{NOT_RUN} (no scored observation)"})
            continue
        y, q, w = o["y"][ok], decile(o["ds"][ok]), o["week"][ok]
        rows = []
        for k in range(1, 11):
            m = q == k
            rr = VS.rate_row(y[m], w[m], B, seed + k) if m.any() else {"n": 0, "rate": None, "ci": [None, None]}
            rr["decile"] = k
            rows.append(rr)
        r = _decile_rates(y, q)
        rho = VS.spearman(np.arange(1, 11), r)
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "n_obs": int(y.size), "deciles": rows,
                               "spearman_rho": VS._f(rho),
                               "rho_gt_0": (None if not np.isfinite(rho) else bool(rho > 0))}
        if not np.isfinite(rho):
            row["status"] = f"{NOT_RUN} (fewer than 3 non-empty deciles or constant rates)"
        if "priorCell" in run.raw:
            pc = o["pc"][ok]
            row["none_cell_share"] = VS._f(np.mean(pc == PRIOR_NONE)) if pc.size else None
        # V-1 arm
        pl = v1_placebo(run, {k: v[ok] for k, v in o.items()})
        if pl["status"] == REPORTED:
            yr = pl["y_rand"]
            okr = np.isfinite(yr)
            rr_q = _decile_rates(yr[okr], q[okr])
            psi = y - yr
            arm_rows = []
            for k in range(1, 11):
                mk = (q == k) & okr
                if not mk.any():
                    arm_rows.append({"decile": k, "n": 0})
                    continue
                wb = VS.WeekBoot(w[mk], B, seed + 100 + k)
                ps = psi[mk]
                bd = wb.dist(lambda ix, ps=ps: float(ps[ix].mean()))
                arm_rows.append({"decile": k, "n": int(mk.sum()), "r_q": VS._f(y[mk].mean()),
                                 "r_q_rand": VS.rate_row(yr[mk], w[mk], B, seed + 200 + k),
                                 "diff": VS.interval(float(ps.mean()), float(np.std(bd, ddof=1)) if bd.size > 1
                                                     else math.nan, VS.se_hac_mean(ps), bd, wb.G, mk.sum())})
            wb = VS.WeekBoot(w[okr], B, seed + 300)
            ps = psi[okr]
            bd = wb.dist(lambda ix: float(ps[ix].mean()))
            allrow = VS.interval(float(ps.mean()), float(np.std(bd, ddof=1)) if bd.size > 1 else math.nan,
                                 VS.se_hac_mean(ps), bd, wb.G, okr.sum())
            row["v1_arm"] = {"status": REPORTED, "draws": pl["draws"], "seed": pl["seed"],
                             "targets_with_fewer_draws": pl["short_obs"], "deciles": arm_rows,
                             "spearman_rho_rand": VS._f(VS.spearman(np.arange(1, 11), rr_q)),
                             "diff_all_deciles": allrow,
                             "note": ("report only; no pass rule (DEV-60). In the NONE cell the Draw Score is a "
                                      "strictly monotone function of distance (agent 10 RA4 §5), so any price at "
                                      "those distances gives rho > 0; only this arm, not rho, speaks to whether "
                                      "liquidity levels differ from arbitrary prices.")}
            flags.append({"family": "VP-D1 V-1", "dataset": run.name, "what": "r_q - r_q^rand (all deciles) != 0",
                          "est": allrow["est"], "se": allrow["se"], "band": [0.0, 0.0], "blocks": allrow["blocks"]})
            pooled_ps.append(ps)
            pooled_qp.append(q[okr])
            pooled_wp.append(w[okr])
        else:
            row["v1_arm"] = {"status": pl["status"]}
        res["datasets"].append(row)
        pooled_y.append(y)
        pooled_q.append(q)
        pooled_w.append(w)
    if not pooled_y:
        res["status"] = res["not_computable"][0]["status"] if res["not_computable"] else \
            f"{NOT_RUN} (no dataset with a scored target)"
        return res
    Y, Q, W = np.concatenate(pooled_y), np.concatenate(pooled_q), np.concatenate(pooled_w)
    r = _decile_rates(Y, Q)
    slope = _slope_over_deciles(r)
    wb = VS.WeekBoot(W, B, seed + 400)
    bd = wb.dist(lambda ix: _slope_over_deciles(_decile_rates(Y[ix], Q[ix])))
    sb = float(np.std(bd, ddof=1)) if bd.size > 1 else math.nan
    sh = VS.se_hac_mean(_slope_influence(Y, Q))
    res["pooled"] = {"n_obs": int(Y.size), "r_q": [VS._f(x) for x in r],
                     "slope": VS.interval(slope, sb, sh, bd, wb.G, Y.size)}
    if pooled_ps:
        P = np.concatenate(pooled_ps)
        WP = np.concatenate(pooled_wp)
        wb2 = VS.WeekBoot(WP, B, seed + 500)
        bd2 = wb2.dist(lambda ix: float(P[ix].mean()))
        res["pooled"]["v1_diff_all"] = VS.interval(float(P.mean()), float(np.std(bd2, ddof=1)) if bd2.size > 1
                                                   else math.nan, VS.se_hac_mean(P), bd2, wb2.G, P.size)
    rhos = [d.get("rho_gt_0") for d in res["datasets"] if "rho_gt_0" in d]
    lo = res["pooled"]["slope"]["ci"][0]
    if any(x is False for x in rhos) or (lo is not None and lo <= 0):
        why = []
        if any(x is False for x in rhos):
            why.append("rho <= 0 on " + ", ".join(d["dataset"] for d in res["datasets"] if d.get("rho_gt_0") is False))
        if lo is not None and lo <= 0:
            why.append(f"pooled slope CI lower bound {lo:.4g} <= 0 (MDE {res['pooled']['slope']['mde']})")
        res["status"] = f"{FAIL} ({'; '.join(why)})"
    elif any(x is None for x in rhos) or lo is None or res["not_computable"]:
        res["status"] = f"{NOT_RUN} (a dataset has no rho, no pooled CI, or is not computable)"
    elif res["pooled"]["slope"]["blocks"] < VS.MIN_BLOCKS:
        # DEV-22: a pass is a non-protective verdict; an interval on < 30 blocks supports it only after a same-shape
        # null calibration of its SE, which the plan does not specify here, so no PASS is given
        res["status"] = (f"{NOT_RUN} (rho > 0 and pooled CI above 0, but the CI rests on "
                         f"{res['pooled']['slope']['blocks']} < {VS.MIN_BLOCKS} week blocks: DEV-22 allows no "
                         "non-protective verdict before a same-shape null calibration)")
    else:
        res["status"] = PASS
    return res


# =====================================================================================================================
# 4. Cone origins: VP-D4 (W5, DEV-16, V-9, V-10, D11) and §3.7 O6 (V-12)
# =====================================================================================================================

CONE_FIELDS = ("coneStatus", "nEffH", "terc", "atr14", "q10H", "q90H", "holeBar")


def _hole_cum(run: Run) -> np.ndarray:
    h = run.f("holeBar") if "holeBar" in run.raw else np.zeros(run.n)
    return np.concatenate([[0], np.cumsum(np.nan_to_num(h) > 0)])     # holec[i] = holes on bars < i


def cone_origins(run: Run, every_bar: bool = False) -> Dict[str, np.ndarray]:
    """The live self-check's coverage origins (sutr_forecast step 4; FORECAST §4.1): tau % S == 0 with
    tau = floor(time / tf), S = max(1, round(H/12)), bar_index >= 513, status NORMAL or PROVISIONAL, A_t > 0, the
    tercile's q10/q90 valid; scored at t + H against z = (C_{t+H} - C_t) / A_t unless a HOLE lies on t+1..t+H, or the
    window runs past the data. `every_bar` drops the tau % S rule (unused by default)."""
    H, n = int(run.H), run.n
    S = max(1, VS.rhu(H / 12.0))
    st, A, g = run.f("coneStatus"), run.f("atr14"), run.f("terc")
    q10, q90, ne = run.f("q10H"), run.f("q90H"), run.f("nEffH")
    C, tm = run.ohlc["close"], run.ohlc["time"]
    tau = tm // (int(run.tfsec) * 1000)
    holec = _hole_cum(run)
    idx = np.arange(n)
    ok = run.engine_mask() & (idx >= WARM_BAR) & np.isin(st, (CONE_PROV, CONE_NORMAL)) & np.isfinite(A) & (A > 0) \
        & np.isfinite(q10) & np.isfinite(q90) & np.isfinite(g) & (idx + H <= n - 1)
    if not every_bar:
        ok &= (tau % S) == 0
    t = np.flatnonzero(ok)
    t = t[(holec[t + H + 1] - holec[t + 1]) == 0]
    z = (C[t + H] - C[t]) / A[t]
    cover = ((q10[t] <= z) & (z <= q90[t])).astype(float)
    stt = st[t]
    grp = np.where(stt == CONE_NORMAL, "NORMAL", np.where(ne[t] >= W5_NEFF, "CAPPED", "PROVISIONAL"))
    return {"t": t, "cover": cover, "group": grp, "terc": g[t].astype(int), "c": ne[t], "time": tm[t],
            "hour": ((tm[t] // 3600000) % 24).astype(int), "S": S, "H": H, "d11": tm[t] >= D11_CUT_MS,
            "week": VS.week_id(tm[t])}


def _cover_cell(cov: np.ndarray, c: np.ndarray, S: int, H: int) -> Dict[str, Any]:
    n = int(cov.size)
    if n == 0:
        return {"origins": 0, "n_eff": 0.0, "c_hat": None, "ci": [None, None]}
    p = float(cov.mean())
    ne = n * S / H
    lo, hi = VS.wilson(p * ne, ne)
    fs = VS.finite_sample_cover(c[np.isfinite(c)])
    r = {"origins": n, "n_eff": ne, "c_hat": p, "ci": [lo, hi], "ci_kind": "Wilson on n_eff = count*S/H",
         "c_mean": VS._f(np.nanmean(c)) if np.isfinite(c).any() else None,
         "finite_sample_ref": VS._f(fs.mean()) if fs.size else None}
    if ne < 30:
        r["label"] = "approximate (n_eff < 30)"
    return r


def family_vp_d4(runs: List[Run], flags: List[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """§3.5 VP-D4 as amended by DEV-16, DEV-69 (V-9 time-of-day, V-10) and DEV-70 (D11). Returns (VP-D4 report,
    the cone origins per run for §3.7 O6)."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D4; DEV-16; DEV-69 V-9, V-10; DEV-70 V-5", "cells": [], "hour_split": [],
                           "d11": [], "cap_lift": [], "not_computable": [], "engine_selfcheck": []}
    origins: Dict[str, Dict[str, np.ndarray]] = {}
    w5_eval, w5_fail = [], []
    seen_H = set()
    for run in runs:
        miss = run.missing(CONE_FIELDS, need_ohlc=True)
        if not miss and run.tfsec is None:
            miss = ["tf (meta.tf)"]
        if miss:
            res["not_computable"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        o = cone_origins(run)
        origins[run.name] = o
        seen_H.add(run.H)
        if "covHat" in run.raw:
            ch = run.f("covHat")
            last = np.flatnonzero(np.isfinite(ch))
            res["engine_selfcheck"].append({"dataset": run.name, "covHat_last": VS._f(ch[last[-1]]) if last.size
                                            else None, "covN_last": int(run.f("covN")[-1]) if "covN" in run.raw
                                            and run.n else None, "note": "the engine's own ring (last N_cov "
                                            "origins), shown beside the analyser's full-history count"})
        for part, sel in (("main", ~o["d11"]), ("D11", o["d11"])):
            if part == "D11" and not sel.any():
                continue
            for grp in ("NORMAL", "PROVISIONAL", "CAPPED"):
                for g in (0, 1, 2, "all"):
                    m = sel & (o["group"] == grp) & ((o["terc"] == g) if g != "all" else True)
                    if not m.any():
                        continue
                    cell = _cover_cell(o["cover"][m], o["c"][m], o["S"], o["H"])
                    cell.update({"dataset": run.name, "H": run.H, "group": grp, "tercile": g, "part": part})
                    if grp in ("NORMAL", "CAPPED"):
                        if cell["n_eff"] >= W5_NEFF:
                            ok = cell["c_hat"] >= W5_FLOOR
                            cell["w5"] = PASS if ok else f"RELABEL (≈ {100 * cell['c_hat']:.0f}% observed)"
                            w5_eval.append((run.H, part))
                            if not ok:
                                w5_fail.append(f"{run.name} H{run.H} {grp} terc {g} {part}: {cell['c_hat']:.3f}")
                        else:
                            cell["w5"] = f"{NOT_RUN} (n_eff {cell['n_eff']:.1f} < 25)"
                    else:
                        cell["vs_E1_band"] = "inside" if PROV_BAND[0] <= cell["c_hat"] <= PROV_BAND[1] else "outside"
                        se = math.sqrt(max(cell["c_hat"] * (1 - cell["c_hat"]), 1e-12) / max(cell["n_eff"], 1e-9))
                        if g == "all":
                            flags.append({"family": "VP-D4", "dataset": run.name, "what":
                                          f"PROVISIONAL H{run.H} {part} c_hat outside E1 §11.5 0.74-0.80",
                                          "est": cell["c_hat"], "se": se, "band": list(PROV_BAND)})
                    (res["d11"] if part == "D11" else res["cells"]).append(cell)
            # DEV-16 cap lift: fresh data only (D11)
        cap_d11 = o["d11"] & (o["group"] == "CAPPED")
        if (o["group"] == "CAPPED").any():
            if not cap_d11.any():
                res["cap_lift"].append({"dataset": run.name, "H": run.H, "status": f"{NOT_RUN} (no D11 origins: "
                                        "the lift is read on fresh data only, DEV-16)"})
            else:
                pooled = _cover_cell(o["cover"][cap_d11], o["c"][cap_d11], o["S"], o["H"])
                ters = [_cover_cell(o["cover"][cap_d11 & (o["terc"] == g)], o["c"][cap_d11 & (o["terc"] == g)],
                                    o["S"], o["H"]) for g in (0, 1, 2)]
                enough = pooled["n_eff"] >= W5_NEFF and all(t["n_eff"] >= W5_NEFF for t in ters)
                met = enough and abs(pooled["c_hat"] - 0.80) <= 0.05 and \
                    all(abs(t["c_hat"] - 0.80) <= 0.08 for t in ters)
                res["cap_lift"].append({"dataset": run.name, "H": run.H, "pooled": pooled, "terciles": ters,
                                        "status": ("lift condition met" if met else "lift condition not met")
                                        if enough else f"{NOT_RUN} (n_eff < 25 in a D11 cell)"})
        # V-9 time-of-day slot (UTC hour of origin) on 5m / 15m / 1h charts
        if run.tf_min in (5.0, 15.0, 60.0):
            for hr in range(24):
                m = (o["hour"] == hr) & ~o["d11"]
                if m.any():
                    c = _cover_cell(o["cover"][m], o["c"][m], o["S"], o["H"])
                    c.update({"dataset": run.name, "H": run.H, "utc_hour": hr})
                    res["hour_split"].append(c)
    if not res["d11"]:
        res["d11_status"] = f"{NOT_RUN} (no bars at or after 2026-12-17 00:00 UTC: no wording upgrade, DEV-70)"
    # pooled over datasets per (H, group, part)
    pooled = []
    for H in sorted(seen_H):
        for grp in ("NORMAL", "PROVISIONAL", "CAPPED"):
            cov, cc, ne = [], [], 0.0
            for name, o in origins.items():
                if o["H"] != H:
                    continue
                m = (o["group"] == grp) & ~o["d11"]
                cov.append(o["cover"][m])
                cc.append(o["c"][m])
                ne += m.sum() * o["S"] / o["H"]
            if cov and sum(x.size for x in cov):
                C1, CC = np.concatenate(cov), np.concatenate(cc)
                p = float(C1.mean())
                lo, hi = VS.wilson(p * ne, ne)
                pooled.append({"H": H, "group": grp, "origins": int(C1.size), "n_eff": ne, "c_hat": p, "ci": [lo, hi],
                               "finite_sample_ref": VS._f(VS.finite_sample_cover(CC[np.isfinite(CC)]).mean())})
    res["pooled"] = pooled
    res["H_missing"] = [h for h in H_GRID if h not in seen_H]
    if w5_fail:
        res["status"] = f"{FAIL} (W5 relabel: {'; '.join(w5_fail[:8])}{' ...' if len(w5_fail) > 8 else ''})"
    elif not w5_eval:
        res["status"] = (res["not_computable"][0]["status"] if res["not_computable"] and not origins else
                         f"{NOT_RUN} (no NORMAL or capped cell with n_eff >= 25)")
    elif res["H_missing"] or res["not_computable"]:
        res["status"] = f"{NOT_RUN} (W5 holds where read, but H {res['H_missing']} missing or a run not computable)"
    else:
        res["status"] = PASS
    return res, origins


def section37_o6(runs: List[Run], origins: Dict[str, Dict[str, np.ndarray]]) -> Dict[str, Any]:
    """§3.7 O6 interval coverage by H and tercile, and DEV-69 V-12 on non-overlapping origins (every H bars):
    Kupiec's POF LR against 0.20 and against 1 - 0.8c/(c + 1); Christoffersen's independence and conditional-coverage
    LRs. The CRPS (V-12's third item) is section37_crps, on the k = H rings replayed from the vpd export."""
    out: Dict[str, Any] = {"coverage": [], "v12": []}
    for run in runs:
        o = origins.get(run.name)
        if o is None:
            continue
        H = o["H"]
        for g in (0, 1, 2, "all"):
            m = ~o["d11"] & ((o["terc"] == g) if g != "all" else True)
            c = _cover_cell(o["cover"][m], o["c"][m], o["S"], H)
            c.update({"dataset": run.name, "H": H, "tercile": g})
            out["coverage"].append(c)
        # non-overlapping origins: greedy, every H bars
        t = o["t"]
        keep, last = [], -10 ** 12
        for i, ti in enumerate(t):
            if ti >= last + H:
                keep.append(i)
                last = ti
        keep = np.array(keep, dtype=int)
        for g in (0, 1, 2, "all"):
            kk = keep[(o["terc"][keep] == g)] if g != "all" else keep
            if kk.size == 0:
                continue
            fails = 1.0 - o["cover"][kk]
            cbar = float(np.nanmean(o["c"][kk])) if np.isfinite(o["c"][kk]).any() else math.nan
            p_fs = 1.0 - float(VS.finite_sample_cover(cbar)) if np.isfinite(cbar) else None
            out["v12"].append({"dataset": run.name, "H": H, "tercile": g, "origins": int(kk.size),
                               "kupiec_vs_0.20": VS.kupiec_pof(fails, 0.20),
                               "kupiec_vs_finite_sample": VS.kupiec_pof(fails, p_fs) if p_fs else
                               {"note": "c unknown"}, "c_mean": VS._f(cbar),
                               "christoffersen": VS.christoffersen(fails, 0.20),
                               "note": "report only, no pass rule (DEV-69 V-12)"})
    return out


# =====================================================================================================================
# 5. P6-F1: sqrt(k) interpolation between Hazen anchors (§3.4; DEV-69 V-10)
# =====================================================================================================================

def f1_core(C, A, g, hole, engine, time_ms, H: int, tfsec: int, check: Optional[Dict[str, np.ndarray]] = None,
            tol: float = 1e-9) -> Dict[str, Any]:
    """Rebuilds M20's anchor rings from the run's own series (sutr_forecast step 1: at each engine bar t and anchor k,
    s = t - k; skip s < 0, A_s na or <= 0, g_s na, a HOLE on s+1..t; push z = (C_t - C_s)/A_s into R_{k, g_s},
    capacity W_g = 33 H, oldest out), then at origins (tau % S == 0, the current tercile's k = H ring n_eff >= 25,
    A_t > 0, no HOLE on t+1..t+H, t + H inside the data) scores
      - every non-anchor k: Q~_k = Q_ka + (Q_kb - Q_ka)(sqrt k - sqrt ka)/(sqrt kb - sqrt ka) (Hazen at the anchors),
        cover_k = 1{Q~10 <= z_k <= Q~90}, z_k = (C_{t+k} - C_t)/A_t;
      - every anchor k on the same origins (c_anchor).
    `check` (optional): the run's nH0..nH2, coneStatus, q10H, q90H: the rebuilt k = H ring sizes must equal nH at
    every engine bar and its Hazen q10/q90 must equal q10H/q90H on NORMAL/PROVISIONAL bars (within tol)."""
    C, A, g = np.asarray(C, float), np.asarray(A, float), np.asarray(g, float)
    n = C.size
    holec = np.concatenate([[0], np.cumsum(np.nan_to_num(np.asarray(hole, float)) > 0)])
    eng = np.asarray(engine, bool)
    K = VS.anchors_for(H)
    Wg = 33 * H
    S = max(1, VS.rhu(H / 12.0))
    tau = np.asarray(time_ms, np.int64) // (int(tfsec) * 1000)
    rings = {(k, gg): deque(maxlen=Wg) for k in K for gg in (0, 1, 2)}
    nonanchor = [k for k in range(1, H + 1) if k not in K]
    brk = {k: (max(a for a in K if a < k), min(b for b in K if b > k)) for k in nonanchor}
    cov_i, cov_a, cs, ts = [], [], [], []
    size_mis = q_mis = checked = 0
    for t in range(n):
        if not eng[t]:
            continue
        ct = C[t]
        for k in K:
            s = t - k
            if s < 0:
                continue
            As, gs = A[s], g[s]
            if not (As > 0) or gs != gs or holec[t + 1] - holec[s + 1] > 0:
                continue
            z = (ct - C[s]) / As
            if z == z:
                rings[(k, int(gs))].append(z)
        if check is not None:
            for gg in (0, 1, 2):
                if len(rings[(H, gg)]) != int(check["nH"][gg][t]):
                    size_mis += 1
            gt = g[t]
            if gt == gt and check["status"][t] in (CONE_PROV, CONE_NORMAL):
                srt = sorted(rings[(H, int(gt))])
                checked += 1
                for p, ref in ((10, check["q10H"][t]), (90, check["q90H"][t])):
                    v = VS.hazen(srt, p)
                    if not (abs(v - ref) <= tol * max(1.0, abs(ref))):
                        q_mis += 1
                        break
        gt = g[t]
        if gt != gt or tau[t] % S != 0 or not (A[t] > 0) or t + H > n - 1 or holec[t + H + 1] - holec[t + 1] > 0:
            continue
        gi = int(gt)
        if len(rings[(H, gi)]) < 25 * H:
            continue
        Q = {}
        for k in K:
            r = rings[(k, gi)]
            if not r:
                Q[k] = None
                continue
            srt = sorted(r)
            Q[k] = (VS.hazen(srt, 10), VS.hazen(srt, 90))
        At = A[t]
        ci, ca = [], []
        for k in K:
            if Q[k] is None:
                continue
            z = (C[t + k] - ct) / At
            ca.append(1.0 if Q[k][0] <= z <= Q[k][1] else 0.0)
        for k in nonanchor:
            ka, kb = brk[k]
            if Q[ka] is None or Q[kb] is None:
                continue
            f = (math.sqrt(k) - math.sqrt(ka)) / (math.sqrt(kb) - math.sqrt(ka))
            lo = Q[ka][0] + (Q[kb][0] - Q[ka][0]) * f
            hi = Q[ka][1] + (Q[kb][1] - Q[ka][1]) * f
            z = (C[t + k] - ct) / At
            ci.append(1.0 if lo <= z <= hi else 0.0)
        if not ci or not ca:
            continue
        cov_i.append(ci)
        cov_a.append(ca)
        cs.append(len(rings[(H, gi)]) / H)
        ts.append(t)
    return {"H": H, "S": S, "anchors": K, "origins": len(ts), "t": np.array(ts, dtype=np.int64),
            "cover_interp": cov_i, "cover_anchor": cov_a, "c": np.array(cs, dtype=float),
            "check": None if check is None else {"size_mismatch_bars": size_mis, "quantile_mismatch_bars": q_mis,
                                                 "quantile_bars_checked": checked}}


def f1_verdict(c_interp: float, c_anchor: float, c_ref: Optional[float]) -> Dict[str, Any]:
    """§3.4 P6-F1 pass and fail routing, with DEV-69 V-10's label:
    clause 1 abs(c_interp - 0.80) <= 0.02; clause 2 abs(c_interp - c_anchor) <= 0.01.
    Fail: only the interpolation clause fails -> anchors only. If c_anchor misses 0.80 by as much as c_interp, the
    failure is the window's -> W5 / AC-13, and "anchors only" is not applied."""
    cl1 = abs(c_interp - 0.80) <= 0.02 + 1e-12
    cl2 = abs(c_interp - c_anchor) <= 0.01 + 1e-12
    r: Dict[str, Any] = {"c_interp": c_interp, "c_anchor": c_anchor, "clause1_abs_c_interp_minus_0.80_le_0.02": cl1,
                         "clause2_abs_c_interp_minus_c_anchor_le_0.01": cl2}
    if cl1 and cl2:
        r["verdict"], r["route"] = PASS, None
        return r
    r["verdict"] = FAIL
    if abs(c_anchor - 0.80) >= abs(c_interp - 0.80) and not cl1:
        r["route"] = "W5 / AC-13 (the window's failure: relabel or widen); anchors only NOT applied"
    else:
        r["route"] = "anchors only (draw the anchors only, ARCH §19.2)"
    if not cl1 and c_ref is not None and abs(c_interp - c_ref) <= 0.02:
        r["v10_label"] = (f"consistent with the finite-sample expectation 0.8c/(c+1) = {c_ref:.3f} (DEV-69 V-10); "
                          "still a miss, never PASS")
    return r


def family_p6_f1(runs: List[Run]) -> Dict[str, Any]:
    res: Dict[str, Any] = {"vp": "§3.4 P6-F1; DEV-69 V-10", "datasets": [], "by_H": [], "not_computable": []}
    acc: Dict[int, Dict[str, list]] = {}
    for run in runs:
        need = ("close_series", "atr14", "terc", "holeBar", "nH0", "nH1", "nH2", "coneStatus", "q10H", "q90H")
        miss = run.missing([x for x in need if x != "close_series"], need_ohlc=True)
        if not miss and run.tfsec is None:
            miss = ["tf (meta.tf)"]
        if miss:
            res["not_computable"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        chk = {"nH": [run.f(f"nH{g}") for g in (0, 1, 2)], "status": run.f("coneStatus"), "q10H": run.f("q10H"),
               "q90H": run.f("q90H")}
        out = f1_core(run.ohlc["close"], run.f("atr14"), run.f("terc"), run.f("holeBar"), run.engine_mask(),
                      run.ohlc["time"], int(run.H), int(run.tfsec), chk)
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "origins": out["origins"], "S": out["S"],
                               "anchors": out["anchors"], "ring_check": out["check"]}
        ck = out["check"]
        if ck["size_mismatch_bars"] or ck["quantile_mismatch_bars"]:
            row["status"] = (f"{NC} (ring reconstruction does not reproduce SUT-R M20: {ck['size_mismatch_bars']} "
                             f"ring-size and {ck['quantile_mismatch_bars']} k = H quantile mismatches; the per-anchor "
                             f"ring quantiles are not exported)")
            res["datasets"].append(row)
            continue
        if out["origins"] == 0:
            row["status"] = f"{NOT_RUN} (no origin with the tercile's k = H ring at n_eff >= 25)"
            res["datasets"].append(row)
            continue
        ci = float(np.mean([x for o in out["cover_interp"] for x in o]))
        ca = float(np.mean([x for o in out["cover_anchor"] for x in o]))
        row.update({"c_interp": ci, "c_anchor": ca, "c_mean": VS._f(out["c"].mean())})
        row["status"] = REPORTED
        res["datasets"].append(row)
        a = acc.setdefault(int(run.H), {"i": [], "a": [], "c": [], "S": [], "orig": []})
        a["i"].extend(x for o in out["cover_interp"] for x in o)
        a["a"].extend(x for o in out["cover_anchor"] for x in o)
        a["c"].extend(out["c"].tolist())
        a["orig"].append(out["origins"])
        a["S"].append(out["S"])
    verdicts = {}
    for H in sorted(acc):
        a = acc[H]
        ci, ca = float(np.mean(a["i"])), float(np.mean(a["a"]))
        origins = int(sum(a["orig"]))
        S = a["S"][0]
        ne = origins * S / H
        lo, hi = VS.wilson(ci * ne, ne)
        cref = VS._f(VS.finite_sample_cover(np.array(a["c"])).mean())
        v = f1_verdict(ci, ca, cref)
        v.update({"H": H, "origins": origins, "covers_interp": len(a["i"]), "covers_anchor": len(a["a"]),
                  "n_eff": ne, "n_eff_rule": "origins * S / H", "ci_interp": [lo, hi],
                  "finite_sample_ref": cref, "c_mean": VS._f(np.mean(a["c"]))})
        if ne < 30:
            v["label"] = "approximate (n_eff < 30)"
        res["by_H"].append(v)
        verdicts[H] = v["verdict"]
    missing_H = [h for h in H_GRID if h not in verdicts]
    res["H_missing"] = missing_H
    fails = [f"H{h}: {next(v['route'] for v in res['by_H'] if v['H'] == h)}" for h, s in verdicts.items() if s == FAIL]
    if fails:
        res["status"] = f"{FAIL} ({'; '.join(fails)})"
    elif not verdicts:
        nc = [x["status"] for x in res["not_computable"]] + [d["status"] for d in res["datasets"]
                                                                if str(d.get("status", "")).startswith(NC)]
        res["status"] = nc[0] if nc else f"{NOT_RUN} (no origin)"
    elif missing_H or res["not_computable"]:
        res["status"] = f"{NOT_RUN} (passed at H {sorted(verdicts)}; H {missing_H} not run or a run not computable)"
    else:
        res["status"] = PASS
    return res


# =====================================================================================================================
# 6. VP-D5, D9, D10 (computable), D2, D3, D6, D7, D12 (field missing)
# =====================================================================================================================

def family_vp_d5(runs: List[Run], B: int, seed: int, flags: List[Dict[str, Any]]) -> Dict[str, Any]:
    """§3.5 VP-D5: Hys-B switches per 1,000 bars (engine bars out of WARMUP) and the run-length ratio vs shuffled
    (mean run length observed / expected mean run length of a uniform permutation of the same states, exact:
    (E[changes] + 1) / (changes + 1)); report vs E4 R1 (17-22 per 1,000 bars; 2.5-2.7x)."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D5", "datasets": [], "reference": {"switches_per_1000": E4_SWITCH_BAND,
                                                                             "ratio": E4_RATIO_BAND}}
    for run in runs:
        miss = [m for m in run.missing(("vState",)) if not m.startswith("H ")]
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        v = run.f("vState")
        m = run.engine_mask() & np.isfinite(v) & (v != VSTATE_WARMUP)
        idx = np.flatnonzero(m)
        seq = v[idx]
        N = int(seq.size)
        if N < 2:
            res["datasets"].append({"dataset": run.name, "status": f"{NOT_RUN} (fewer than 2 bars out of WARMUP)"})
            continue
        sw = np.concatenate([[0.0], (seq[1:] != seq[:-1]).astype(float)])
        # a change across a gap in the index (WARMUP re-entry, non-engine bar) still counts as a switch of the state
        nsw = int(sw.sum())
        rate = 1000.0 * nsw / N
        E = VS.expected_changes_shuffled(seq)
        ratio = (E + 1.0) / (nsw + 1.0)
        wk = run.weeks[idx]
        wb = VS.WeekBoot(wk, B, seed)
        states = np.unique(seq)
        onehot = (seq[:, None] == states[None, :]).astype(float)

        def _rate(ix):
            return 1000.0 * sw[ix].sum() / max(ix.size, 1)

        def _ratio(ix):
            cnt = onehot[ix].sum(axis=0)
            Nn = cnt.sum()
            if Nn < 2:
                return math.nan
            Eb = (Nn - 1) * (1.0 - float(np.sum(cnt * (cnt - 1))) / (Nn * (Nn - 1)))
            return (Eb + 1.0) / (sw[ix].sum() + 1.0)
        bd_r, bd_q = wb.dist(_rate), wb.dist(_ratio)
        sh_r = 1000.0 * VS.se_hac_mean(sw)
        sh_q = ratio * (VS.se_hac_mean(sw) * N) / (nsw + 1.0)
        rr = VS.interval(rate, float(np.std(bd_r, ddof=1)) if bd_r.size > 1 else math.nan, sh_r, bd_r, wb.G, N)
        rq = VS.interval(ratio, float(np.std(bd_q, ddof=1)) if bd_q.size > 1 else math.nan, sh_q, bd_q, wb.G, N)
        row = {"dataset": run.name, "bars_out_of_warmup": N, "switches": nsw, "rate": rate, "n": N,
               "ci": rr["ci"], "switches_per_1000": rr, "expected_changes_shuffled": E,
               "run_length_ratio": rq, "status": REPORTED,
               "vs_E4": {"switches_per_1000": "inside" if E4_SWITCH_BAND[0] <= rate <= E4_SWITCH_BAND[1]
                         else "outside",
                         "run_length_ratio": "inside" if E4_RATIO_BAND[0] <= ratio <= E4_RATIO_BAND[1] else "outside"}}
        flags.append({"family": "VP-D5", "dataset": run.name, "what": "switches per 1,000 bars outside E4 R1 17-22",
                      "est": rate, "se": rr["se"], "band": list(E4_SWITCH_BAND), "blocks": rr["blocks"]})
        flags.append({"family": "VP-D5", "dataset": run.name, "what": "run-length ratio outside E4 R1 2.5-2.7",
                      "est": ratio, "se": rq["se"], "band": list(E4_RATIO_BAND), "blocks": rq["blocks"]})
        res["datasets"].append(row)
    res["status"] = _report_status(res["datasets"])
    return res


def _report_status(rows: List[Dict[str, Any]]) -> str:
    sts = [str(r.get("status", "")) for r in rows]
    if not sts:
        return f"{NOT_RUN} (no dataset)"
    if all(s == REPORTED for s in sts):
        return REPORTED
    if any(s == REPORTED for s in sts):
        return f"{REPORTED} (partial: " + "; ".join(sorted({s for s in sts if s != REPORTED}))[:300] + ")"
    return sts[0]


def family_vp_d9(runs: List[Run], B: int, seed: int) -> Dict[str, Any]:
    """§3.5 VP-D9: share of bars with K4 ON per dataset and H (engine bars at bar_index >= 513), time to first K4."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D9 (role per DEV-56: report, feeds the user guide)", "datasets": []}
    for run in runs:
        miss = run.missing(("k4On",))
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        k4 = run.f("k4On")
        idx = np.flatnonzero(run.engine_mask() & (np.arange(run.n) >= WARM_BAR))
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "status": REPORTED}
        row["share_on"] = VS.rate_row((k4[idx] > 0).astype(float), run.weeks[idx], B, seed)
        first = np.flatnonzero(k4 > 0)
        row["first_k4_bar"] = int(first[0]) if first.size else None
        if first.size and run.time is not None:
            row["first_k4_days_from_first_bar"] = float((run.time[first[0]] - run.time[0]) / 86400000.0)
        if not first.size:
            row["first_k4_bar_note"] = f"never ON in {run.n} bars"
        res["datasets"].append(row)
    res["status"] = _report_status(res["datasets"])
    return res


D10_EVENTS = ("bar 513", "Hys-B out of WARMUP", "cone PROVISIONAL", "cone NORMAL", "first Draw Score rank",
              "first K4 ON")


def family_vp_d10(runs: List[Run]) -> Dict[str, Any]:
    """§3.5 VP-D10 as amended by DEV-56: bars to bar 513, Hys-B out of WARMUP, cone PROVISIONAL, cone NORMAL, the
    first Draw Score rank, the first K4 ON; per TF; flag a TF whose typical history never leaves WARMUP."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D10 (DEV-56 list)", "datasets": [], "per_tf": []}
    need = ("warm", "vState", "coneStatus", "dsUp", "dsDn", "k4On")
    for run in runs:
        miss = [m for m in run.missing(need) if not m.startswith("H ")]
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        n = run.n

        def first(mask):
            i = np.flatnonzero(mask)
            return int(i[0]) if i.size else None
        cs = run.f("coneStatus")
        ev = OrderedDict([
            ("bar 513", first(run.f("warm") > 0)),
            ("Hys-B out of WARMUP", first(np.isfinite(run.f("vState")) & (run.f("vState") != VSTATE_WARMUP))),
            ("cone PROVISIONAL", first(np.isin(cs, (CONE_PROV, CONE_NORMAL)))),
            ("cone NORMAL", first(cs == CONE_NORMAL)),
            ("first Draw Score rank", first(np.isfinite(run.f("dsUp")) | np.isfinite(run.f("dsDn")))),
            ("first K4 ON", first(run.f("k4On") > 0))])
        row: Dict[str, Any] = {"dataset": run.name, "tf_min": run.tf_min, "H": run.H, "bars": n, "events": ev,
                               "status": REPORTED}
        if run.time is not None:
            row["days"] = {k: (None if v is None else float((run.time[v] - run.time[0]) / 86400000.0))
                           for k, v in ev.items()}
        res["datasets"].append(row)
    by_tf: Dict[Any, list] = {}
    for r in res["datasets"]:
        if r.get("status") == REPORTED:
            by_tf.setdefault(r["tf_min"], []).append(r)
    for tf, rows in sorted(by_tf.items(), key=lambda x: (x[0] is None, x[0])):
        med = {}
        for e in D10_EVENTS:
            vals = [r["events"][e] for r in rows if r["events"][e] is not None]
            med[e] = {"median_bars": VS._f(np.median(vals)) if vals else None, "never": sum(
                1 for r in rows if r["events"][e] is None), "runs": len(rows)}
        never_w = med["Hys-B out of WARMUP"]["never"]
        res["per_tf"].append({"tf_min": tf, "events": med,
                              "flag_never_leaves_warmup": bool(never_w * 2 > len(rows))})
    res["status"] = _report_status(res["datasets"])
    return res


# =====================================================================================================================
# 6b. Families on SUT-R's vpd export (ref/sutr_vpdx.py): VP-D2, VP-D3, VP-D6, VP-D7, VP-D12, §3.7 O5 and CRPS
# =====================================================================================================================

MISSING_VPDX = ("the SUT-R vpd export (dump key 'vpdx', or vpdx.json in a stream dir: ref/tests/run_plain.py "
                "--vpdx on; ref/sutr_vpdx.py)")
PROBE_KEPT, PROBE_LATE, PROBE_HOLE = 0, 1, 2                 # sutr_calibration STATUS_*
DIST_EDGES = (1.0, 2.0, 3.0)                                 # DEV-69 V-9: d >= 3 ATR is its own bucket
DIST_LABELS = ("d < 1", "1 <= d < 2", "2 <= d < 3", "d >= 3")
E3_B7_BAND = (-0.043, 0.043)                                 # VP-D2: E3 B.7 leave-one-instrument-out CITL band
SESSION_BUCKETS = OrderedDict([(0, "Asia"), (1, "London"), (2, "NY"), (3, "other")])   # MATH F-49 (sutr SB_*)
SESSION_SRCS = (3, 4, 5, 9)                                  # sutr SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_NYPM
PERIOD_SRCS = (6, 7, 8)                                      # SRC_PD, SRC_PW, SRC_PM (M13 period levels)
LIFE_ZONE_KINDS_DEFAULT = (2, 3, 4, 5)                       # FVG up/dn, OB up/dn (sutr_lifecycle.LIFE_ZONE_KINDS)
#: E6 shares of all first trade-throughs of point pools, percent, per TF (APEX_DOL_SPECIFICATION §6.1; E6 Part D.2;
#: the same table as sutr_lifecycle.E6_SHARES, copied so the analyser does not import the engine).
E6_SHARES = {
    "1h": {"gap": 1.2, "rejected": 50.9, "reclaimedK1": 13.9, "reclaimedK2": 5.7, "accepted": 28.3,
           "failedBreakout": 12.9, "acceptedHeld": 15.4},
    "15m": {"gap": 1.3, "rejected": 48.9, "reclaimedK1": 14.6, "reclaimedK2": 5.9, "accepted": 29.4,
            "failedBreakout": 14.8, "acceptedHeld": 14.6},
    "5m": {"gap": 1.1, "rejected": 48.5, "reclaimedK1": 14.7, "reclaimedK2": 6.3, "accepted": 29.4,
           "failedBreakout": 15.1, "acceptedHeld": 14.3},
}
for _v in E6_SHARES.values():
    _v["reclaimedAll"] = round(_v["reclaimedK1"] + _v["reclaimedK2"] + _v["failedBreakout"], 1)
    _v["consumed"] = _v["acceptedHeld"]
E6_KEYS = ("gap", "rejected", "reclaimedK1", "reclaimedK2", "accepted", "failedBreakout", "acceptedHeld",
           "reclaimedAll", "consumed")
E6_FLAG_KEYS = ("gap", "rejected", "reclaimedK1", "reclaimedK2", "accepted", "failedBreakout", "acceptedHeld")
E6_TF = {60.0: "1h", 15.0: "15m", 5.0: "5m"}
SIGMA1 = 0.625                                               # MATH F-34 per-bar sd in ATR14 units
CR2_GRID = np.round(np.arange(50, 201) / 100.0, 2)           # CR-2 scale s, sigma = s * 0.625 (s = 1: F-34(0.625))
CR2_MIN_RACES = 200                                          # DEV-69 CR-2: >= 200 resolved races before first use
SPLIT_SIMS = 100                                             # ECE noise-floor streams per split cell


def _vx_missing(run: Run, tables: Sequence[str] = (), bars: Sequence[str] = (), fields: Sequence[str] = (),
                need_ohlc: bool = False) -> List[str]:
    m = run.missing(fields, need_ohlc=need_ohlc)
    if run.vpdx is None:
        return m + [MISSING_VPDX]
    for t in tables:
        if run.vx_table(t) is None:
            m.append(f"vpdx table '{t}'")
    for b in bars:
        if run.vx_bar(b) is None:
            m.append(f"vpdx bar field '{b}'")
    return m


def _pm(p, y, w, B: int, seed: int, n_sim: int, slope_boot: int, min_n: int = 10) -> Dict[str, Any]:
    p, y, w = np.asarray(p, float), np.asarray(y, float), np.asarray(w)
    m = np.isfinite(p) & np.isfinite(y)
    if int(m.sum()) < min_n:
        return {"n": int(m.sum()), "status": f"{NOT_RUN} (fewer than {min_n} scored observations)"}
    return VS.prob_metrics(p[m], y[m], w[m], B, seed, n_sim, slope_boot)


def _mean_iv(x, w, B: int, seed: int) -> Dict[str, Any]:
    """The §5 interval of a time-ordered mean: est +- 1.96 max(week-block bootstrap SE, HAC SE)."""
    x = np.asarray(x, float)
    wb = VS.WeekBoot(w, B, seed)
    bd = wb.dist(lambda ix: float(x[ix].mean()) if ix.size else math.nan)
    return VS.interval(float(x.mean()), float(np.std(bd, ddof=1)) if bd.size > 1 else math.nan, VS.se_hac_mean(x),
                       bd, wb.G, x.size)


def _log_loss(p, y) -> np.ndarray:
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    y = np.asarray(y, float)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


# ---------------------------------------------------------------------------------------------------------------------
# O5 probes (VP-D2, VP-D3, §3.7 O5)
# ---------------------------------------------------------------------------------------------------------------------

def probe_obs(run: Run) -> Dict[str, Any]:
    """The kept O5 probes of a run (ARCH §10.2: status kept, y the engine's O5 label), in issue-bar order, with the
    issue bar's vState, priorCell and k4On, the UTC hour, the week and the D11 flag. Also: the row counts and the O5
    label re-derived from the dump's OHLC (VS.strict_reach on bars bar0+1 .. bar0+H) beside the engine's y."""
    t = run.vx_table("probes")
    st, y = t["status"], t["y"]
    keep = (st == PROBE_KEPT) & np.isfinite(y)
    idx = np.flatnonzero(keep)
    idx = idx[np.argsort(t["bar0"][idx], kind="mergesort")]
    o = {k: t[k][idx].astype(float) for k in ("bar", "bar0", "issueT", "side", "b", "P", "d", "pPrior", "pDisp", "g",
                                               "s", "role", "y")}
    vm = run.vx_meta().get("probes") or {}
    cnt = {"rows": int(st.size), "kept": int(keep.sum()), "late": int(np.sum(st == PROBE_LATE)),
           "hole": int(np.sum(st == PROBE_HOLE)), "pending_at_end": vm.get("pendingAtEnd"),
           "issued": vm.get("issued")}
    b0 = o["bar0"].astype(np.int64)
    if b0.size and (b0.min() < 0 or b0.max() >= run.n):
        return {"error": f"probe issue bar outside the run's {run.n} bars (bar0 {int(b0.min())}..{int(b0.max())})"}
    tms = o["issueT"].astype(np.int64)
    if run.time is not None and b0.size and np.any(run.time[b0] != tms):
        return {"error": f"{int(np.sum(run.time[b0] != tms))} probes whose issue time is not the bar time of bar0"}
    o["bar0"] = b0
    o["week"] = VS.week_id(tms) if tms.size else np.zeros(0, np.int64)
    o["hour"] = ((tms // 3600000) % 24).astype(int)
    o["d11"] = tms >= D11_CUT_MS
    for fld, key in (("vState", "vstate"), ("priorCell", "pc"), ("k4On", "k4")):
        o[key] = run.f(fld)[b0] if fld in run.raw else np.full(b0.size, np.nan)
    chk: Dict[str, Any] = {"note": "the engine's y vs the strict trade-through of P on the dump's bars bar0+1..bar0+H "
                                   "(differences: exact-tie comparisons, tv9 vs raw, or a dump not of this run)"}
    if run.ohlc is not None and run.H is not None and b0.size:
        yc = VS.strict_reach(run.ohlc["high"], run.ohlc["low"], b0, o["P"], o["side"].astype(np.int64), int(run.H))
        ok = np.isfinite(yc)
        chk.update(checked=int(ok.sum()), mismatches=int(np.sum(yc[ok] != o["y"][ok])))
    else:
        chk["checked"] = 0
    o["counts"], o["label_check"] = cnt, chk
    return o


def _cells(o: Dict[str, Any], sel: np.ndarray, spec: Sequence[Tuple[str, np.ndarray]], p: np.ndarray, B: int,
           seed: int, n_sim: int) -> List[Dict[str, Any]]:
    out = []
    for lab, m in spec:
        mm = sel & m
        if not mm.any():
            continue
        r = _pm(p[mm], o["y"][mm], o["week"][mm], B, seed, n_sim, 0)
        r["cell"] = lab
        out.append(r)
    return out


def family_vp_d2(runs: List[Run], B: int, seed: int, n_sim: int, slope_boot: int,
                 flags: List[Dict[str, Any]]) -> Dict[str, Any]:
    """§3.5 VP-D2 with DEV-69 V-9 and DEV-70 V-5: CITL, slope and ECE of p_prior on the kept O5 probes (the engine's
    own y), per dataset, tercile g, session bucket s (F-49), distance bucket (d >= 3 its own), vState and g, the
    RESEARCH cell and p0 (NONE) apart; on 1h runs the NONE-cell probes by UTC hour of origin and by session bucket.
    The RESEARCH cell's CITL is set beside E3 B.7's +-4.3 pp band (BH flag, family VP-D2). D11 probes are apart."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D2; DEV-69 V-9; DEV-70 V-5 (D11)", "datasets": [],
                           "reference": {"E3_B7_citl_band": list(E3_B7_BAND)}}
    ns = min(int(n_sim), SPLIT_SIMS)
    pool: Dict[str, List[np.ndarray]] = {"p": [], "y": [], "w": []}
    for run in runs:
        miss = _vx_missing(run, tables=("probes",))
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        o = probe_obs(run)
        if "error" in o:
            res["datasets"].append({"dataset": run.name, "status": f"{NC} ({o['error']})"})
            continue
        main = ~o["d11"]
        p = o["pPrior"]
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "probes": o["counts"], "label_check": o["label_check"],
                               "outcome": "O5 (every probed candidate traded through within H; the engine's y)",
                               "forecast": "p_prior (K3, frozen at issue)", "status": REPORTED}
        row["overall"] = _pm(p[main], o["y"][main], o["week"][main], B, seed, n_sim, slope_boot)
        gg = o["g"]
        row["by_tercile"] = _cells(o, main, [(f"g = {g}", gg == g) for g in (0, 1, 2)] +
                                   [("g na", ~np.isfinite(gg))], p, B, seed, ns)
        row["by_session"] = _cells(o, main, [(nm, o["s"] == k) for k, nm in SESSION_BUCKETS.items()], p, B, seed, ns)
        db = np.digitize(o["d"], DIST_EDGES)
        row["by_distance"] = _cells(o, main, [(lab, db == j) for j, lab in enumerate(DIST_LABELS)], p, B, seed, ns)
        vs = o["vstate"]
        row["by_vstate"] = _cells(o, main, [(f"vState = {int(v)}", vs == v) for v in np.unique(vs[np.isfinite(vs)])] +
                                  ([("vState na", ~np.isfinite(vs))] if (~np.isfinite(vs)).any() else []),
                                  p, B, seed, ns)
        pc = o["pc"]
        row["by_prior_cell"] = _cells(o, main, [("RESEARCH", pc == PRIOR_RESEARCH), ("NONE (p0)", pc == PRIOR_NONE)],
                                      p, B, seed, ns)
        row["by_vstate_and_g"] = _cells(o, main, [(f"vState = {int(v)}, g = {g}", (vs == v) & (gg == g))
                                                  for v in np.unique(vs[np.isfinite(vs)]) for g in (0, 1, 2)],
                                        p, B, seed, ns)
        if run.tf_min == 60.0:
            none = main & (pc == PRIOR_NONE)
            row["none_cell_1h"] = {
                "by_utc_hour": _cells(o, none, [(f"{h:02d} UTC", o["hour"] == h) for h in range(24)], p, B, seed, ns),
                "by_session": _cells(o, none, [(nm, o["s"] == k) for k, nm in SESSION_BUCKETS.items()], p, B, seed,
                                     ns),
                "note": "DEV-69 V-9 asks this on CME 1h (D1, D3 1h); it is computed on every 1h run. Whether clause "
                        "(e') of the K4 gate keeps K4 off while an hour bias persists is not computed (README open "
                        "interpretation 26)."}
        rc = main & (pc == PRIOR_RESEARCH)
        if rc.sum() >= 10:
            r = _pm(p[rc], o["y"][rc], o["week"][rc], B, seed, ns, 0)
            row["research_cell_vs_E3_B7"] = {"citl": r.get("citl"), "n": int(rc.sum()),
                                             "band": list(E3_B7_BAND), "note": "reproduction check, no pass rule"}
            if isinstance(r.get("citl"), dict):
                flags.append({"family": "VP-D2", "dataset": run.name,
                              "what": "RESEARCH-cell CITL of p_prior outside E3 B.7's ±4.3 pp band",
                              "est": r["citl"]["est"], "se": r["citl"]["se"], "band": list(E3_B7_BAND),
                              "blocks": r["citl"]["blocks"]})
        row["d11"] = (_pm(p[~main], o["y"][~main], o["week"][~main], B, seed, ns, 0) if (~main).any() else
                      {"status": f"{NOT_RUN} (no probe issued at or after 2026-12-17 00:00 UTC)"})
        res["datasets"].append(row)
        pool["p"].append(p[main])
        pool["y"].append(o["y"][main])
        pool["w"].append(o["week"][main])
    if pool["p"]:
        res["pooled"] = _pm(np.concatenate(pool["p"]), np.concatenate(pool["y"]), np.concatenate(pool["w"]), B, seed,
                            n_sim, slope_boot)
    res["status"] = _report_status(res["datasets"])
    return res


def family_vp_d3(runs: List[Run], B: int, seed: int) -> Dict[str, Any]:
    """§3.5 VP-D3 with DEV-69 V-9: log loss of p_disp vs p_prior on the kept O5 probes; delta = LL(p_disp) -
    LL(p_prior) per probe (negative: OE50 helps), overall and per OE50 bucket b (MATH F-49), with §5 intervals."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D3; DEV-69 V-9 (per OE50 bucket)", "datasets": [],
                           "reference": "E4: small gain without a validated surface; 0.3-1.3% cost with a good prior"}
    pool: Dict[str, List[np.ndarray]] = {"d": [], "w": [], "b": [], "a": [], "c": []}
    for run in runs:
        miss = _vx_missing(run, tables=("probes",))
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        o = probe_obs(run)
        if "error" in o:
            res["datasets"].append({"dataset": run.name, "status": f"{NC} ({o['error']})"})
            continue
        m = ~o["d11"] & np.isfinite(o["pDisp"]) & np.isfinite(o["pPrior"])
        if m.sum() < 10:
            res["datasets"].append({"dataset": run.name, "status": f"{NOT_RUN} ({int(m.sum())} kept probes)"})
            continue
        la, lc = _log_loss(o["pPrior"][m], o["y"][m]), _log_loss(o["pDisp"][m], o["y"][m])
        d, w, b = lc - la, o["week"][m], o["b"][m]
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "n": int(d.size), "log_loss_prior": float(la.mean()),
                               "log_loss_disp": float(lc.mean()), "delta_disp_minus_prior": _mean_iv(d, w, B, seed),
                               "by_bucket": [], "status": REPORTED}
        for bb in np.unique(b[np.isfinite(b)]):
            k = b == bb
            if k.sum() < 10:
                row["by_bucket"].append({"b": int(bb), "n": int(k.sum()), "status": f"{NOT_RUN} (fewer than 10)"})
                continue
            row["by_bucket"].append({"b": int(bb), "n": int(k.sum()), "log_loss_prior": float(la[k].mean()),
                                     "log_loss_disp": float(lc[k].mean()),
                                     "delta_disp_minus_prior": _mean_iv(d[k], w[k], B, seed)})
        res["datasets"].append(row)
        for key, v in (("d", d), ("w", w), ("b", b), ("a", la), ("c", lc)):
            pool[key].append(v)
    if pool["d"]:
        D, W = np.concatenate(pool["d"]), np.concatenate(pool["w"])
        res["pooled"] = {"n": int(D.size), "log_loss_prior": float(np.concatenate(pool["a"]).mean()),
                         "log_loss_disp": float(np.concatenate(pool["c"]).mean()),
                         "delta_disp_minus_prior": _mean_iv(D, W, B, seed),
                         "note": "pooled in dataset order; the HAC SE treats the concatenation as one series"}
    res["status"] = _report_status(res["datasets"])
    return res


def section37_o5(runs: List[Run], B: int, seed: int, n_sim: int, slope_boot: int,
                 flags37: List[Dict[str, Any]]) -> Dict[str, Any]:
    """§3.7 O5 metrics: Brier, log loss, CITL, slope, ECE of p_prior (K3) and p_disp on the kept probes, per run and
    pooled; p_disp also on the probes issued while K4 was on (k4On at the issue bar)."""
    out: Dict[str, Any] = {"outcome": "O5 (ARCH §10.1)", "datasets": []}
    pool: Dict[str, List[np.ndarray]] = {"pp": [], "pd": [], "y": [], "w": [], "k4": []}
    for run in runs:
        miss = _vx_missing(run, tables=("probes",))
        if miss:
            out["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        o = probe_obs(run)
        if "error" in o:
            out["datasets"].append({"dataset": run.name, "status": f"{NC} ({o['error']})"})
            continue
        m = ~o["d11"]
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "status": REPORTED}
        for key, lab in (("pPrior", "K3 p_prior"), ("pDisp", "p_disp (OE50 output)")):
            row[lab] = _pm(o[key][m], o["y"][m], o["week"][m], B, seed, n_sim, slope_boot)
            if isinstance(row[lab].get("citl"), dict):
                flags37.append({"family": "S3.7 O5", "dataset": run.name, "what": f"{lab} CITL != 0 on O5",
                                "est": row[lab]["citl"]["est"], "se": row[lab]["citl"]["se"], "band": [0.0, 0.0],
                                "blocks": row[lab]["citl"]["blocks"]})
        mk = m & (o["k4"] > 0)
        row["p_disp, K4 on at issue"] = (_pm(o["pDisp"][mk], o["y"][mk], o["week"][mk], B, seed, n_sim, slope_boot)
                                         if mk.sum() >= 10 else
                                         {"status": f"{NOT_RUN} (K4 on at the issue of {int(mk.sum())} probes)"})
        out["datasets"].append(row)
        for key, src in (("pp", "pPrior"), ("pd", "pDisp"), ("y", "y"), ("w", "week"), ("k4", "k4")):
            pool[key].append(o[src][m])
    if pool["y"]:
        Y, W = np.concatenate(pool["y"]), np.concatenate(pool["w"])
        out["pooled"] = {lab: _pm(np.concatenate(pool[k]), Y, W, B, seed, n_sim, slope_boot)
                         for k, lab in (("pp", "K3 p_prior"), ("pd", "p_disp"))}
    out["status"] = _report_status(out["datasets"])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# VP-D6: lifecycle shares (DOL-P5)
# ---------------------------------------------------------------------------------------------------------------------

def life_episodes(run: Run) -> Dict[str, Any]:
    """First trade-through episodes of point pools from the per-object M06 rows (DOL §6.1; the rule of
    sutr_lifecycle.lifecycle_shares, re-implemented): an episode starts at L6 (rejected) or L7 (pending 7b) and
    follows its key through L8 (reclaimed at k = 1 / 2), L9 (accepted, pending 10), L10 (failed breakout), L11
    (accepted-held) and HOLE (invalidated while watched). Rows of zone kinds are skipped unless they are watch rows."""
    t = run.vx_table("life")
    zone = set(int(x) for x in ((run.vx_meta().get("life") or {}).get("zoneKinds") or LIFE_ZONE_KINDS_DEFAULT))
    eps: Dict[Tuple[int, int, int], Dict[str, Any]] = {}
    order: List[Dict[str, Any]] = []
    dup = 0
    n = t["bar"].size
    for i in range(n):
        rule, obj, kind = str(t["rule"][i]), str(t["obj"][i]), int(t["kind"][i])
        if obj != "watch" and kind in zone:
            continue
        key = (kind, int(t["keyTk"][i]), int(t["formT"][i]))
        if rule in ("L6", "L7"):
            if key in eps:
                dup += 1
            ep = {"gap": bool(t["gap"][i]), "state": "rejected" if rule == "L6" else "pending7b", "accepted": False,
                  "bar": int(t["bar"][i])}
            eps[key] = ep
            order.append(ep)
            continue
        ep = eps.get(key)
        if ep is None:
            continue
        if rule == "L8":
            ep["state"] = "reclaimedK1" if t["k"][i] == 1 else "reclaimedK2"
        elif rule == "L9":
            ep["state"], ep["accepted"] = "pending10", True
        elif rule == "L10":
            ep["state"] = "failedBreakout"
        elif rule == "L11":
            ep["state"] = "acceptedHeld"
        elif rule == "HOLE" and ep["state"] in ("pending7b", "pending10"):
            ep["state"] = "invalidated"
    ys: Dict[str, np.ndarray] = {}
    gap = np.array([e["gap"] for e in order], dtype=bool)
    stt = np.array([e["state"] for e in order], dtype=object)
    acc = np.array([e["accepted"] for e in order], dtype=bool)
    ng = ~gap
    ys["gap"] = gap
    for k in ("rejected", "reclaimedK1", "reclaimedK2", "failedBreakout", "acceptedHeld", "pending7b", "pending10",
              "invalidated"):
        ys[k] = ng & (stt == k)
    ys["accepted"] = ng & acc
    ys["reclaimedAll"] = ys["reclaimedK1"] | ys["reclaimedK2"] | ys["failedBreakout"]
    ys["consumed"] = ys["acceptedHeld"]
    return {"n": len(order), "bars": np.array([e["bar"] for e in order], dtype=np.int64), "y": ys, "dupSweep": dup,
            "counts": {k: int(v.sum()) for k, v in ys.items()}}


def family_vp_d6(runs: List[Run], B: int, seed: int, flags: List[Dict[str, Any]]) -> Dict[str, Any]:
    """§3.5 VP-D6 = DOL-P5 (DEV-67): the shares of DOL §6.1 per TF (share of all first trade-through episodes of
    point pools, E6's denominator) with n and an interval, against E6's value at the TF and E6's cross-TF range."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D6 = DOL-P5 (DEV-67)", "datasets": [], "reference": {"E6": E6_SHARES}}
    for run in runs:
        miss = _vx_missing(run, tables=("life",))
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        ep = life_episodes(run)
        if ep["n"] == 0:
            res["datasets"].append({"dataset": run.name, "status": f"{NOT_RUN} (no first trade-through episode)"})
            continue
        b = ep["bars"]
        if b.size and b.max() >= run.n:
            res["datasets"].append({"dataset": run.name, "status": f"{NC} (life row bar outside the run)"})
            continue
        weeks = VS.week_id(run.time[b]) if run.time is not None else np.full(b.size, -1, dtype=np.int64)
        tfl = E6_TF.get(run.tf_min)
        row: Dict[str, Any] = {"dataset": run.name, "tf_min": run.tf_min, "E6_tf": tfl, "episodes": ep["n"],
                               "counts": ep["counts"], "dup_sweep": ep["dupSweep"], "shares": OrderedDict(),
                               "status": REPORTED}
        outside = []
        for k in E6_KEYS:
            rr = VS.rate_row(ep["y"][k].astype(float), weeks, B, seed)
            col = [E6_SHARES[x][k] for x in E6_SHARES]
            lo, hi = min(col), max(col)
            pct = 100.0 * rr["rate"]
            ins = lo <= pct <= hi
            rr.update({"pct": pct, "e6_tf": E6_SHARES[tfl][k] if tfl else None, "e6_band_pct": [lo, hi],
                       "inside_e6_band": ins, "diff_pp_vs_e6_tf": (pct - E6_SHARES[tfl][k]) if tfl else None})
            row["shares"][k] = rr
            if not ins:
                outside.append(k)
            if k in E6_FLAG_KEYS:
                se = (rr.get("hac") or {}).get("se")
                flags.append({"family": "VP-D6", "dataset": run.name, "what": f"{k} share outside E6's cross-TF range",
                              "est": rr["rate"], "se": se, "band": [lo / 100.0, hi / 100.0],
                              "blocks": (rr.get("hac") or {}).get("blocks")})
        row["pass_rule_reading"] = ("inside E6's cross-TF range on every share" if not outside else
                                    "outside E6's cross-TF range on " + ", ".join(outside) + ": the VP-D6 rule asks "
                                    "for the difference to be explained by the candidate set (a written reading, "
                                    "not automated here)")
        res["datasets"].append(row)
    res["status"] = _report_status(res["datasets"])
    return res


# ---------------------------------------------------------------------------------------------------------------------
# VP-D7: sessions are exact (DEV-63)
# ---------------------------------------------------------------------------------------------------------------------

def _close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(b))


def session_reference(run: Run, S: int, E: int) -> Dict[str, Any]:
    """The reference H/L of the window [S, E): chart bars wholly inside give their own high/low; a chart bar that
    straddles S or E gives the R7 intrabars of the export (tables.ltf, open time in [max(S, t0), min(E, t0 + tf)))
    when the run shipped them, else the window is unverifiable."""
    tm, hi, lo = run.ohlc["time"], run.ohlc["high"], run.ohlc["low"]
    tf_ms = int(run.tfsec) * 1000
    j0 = int(np.searchsorted(tm, S - tf_ms, side="right"))
    j1 = int(np.searchsorted(tm, E, side="left"))
    hs, ls = [], []
    aligned, verifiable = True, True
    ltf = run.vx_table("ltf")
    for j in range(j0, j1):
        t0 = int(tm[j])
        if t0 >= S and t0 + tf_ms <= E:
            hs.append(hi[j])
            ls.append(lo[j])
            continue
        aligned = False
        if ltf is None or ltf["time"].size == 0:
            verifiable = False
            continue
        a0, a1 = max(S, t0), min(E, t0 + tf_ms)
        q0, q1 = int(np.searchsorted(ltf["time"], a0, side="left")), int(np.searchsorted(ltf["time"], a1, side="left"))
        if q1 <= q0:
            verifiable = False
            continue
        hs.append(float(np.max(ltf["high"][q0:q1])))
        ls.append(float(np.min(ltf["low"][q0:q1])))
    if not hs:
        verifiable = False
    return {"aligned": aligned, "verifiable": verifiable, "high": max(hs) if hs else None,
            "low": min(ls) if ls else None, "chart_bars": j1 - j0}


def family_vp_d7(runs: List[Run]) -> Dict[str, Any]:
    """§3.5 VP-D7 as amended by DEV-63: per run k, r7From and the share of bars before it; each session level M12
    finalised (Asia, London, NY AM, NY PM) against a reference built from the dump's bars and the shipped R7
    intrabars (session_reference); 0 errors at or after r7From (every window when k = 1), and before r7From no EXACT
    level on a window that straddles a chart bar. A window that opens before the run's first bar is a partial
    instance (the session trackers take every valid bar, ARCH §20.2 R-154, but nothing before the chart): it is counted and listed apart, outside the checks (README
    open interpretation 23). PD / PW / PM levels are checked the same way and reported apart."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D7; DEV-63 (R-112)", "datasets": []}
    for run in runs:
        miss = _vx_missing(run, tables=("sessions",), need_ohlc=True)
        if not miss and run.tfsec is None:
            miss = ["tf (meta.tf)"]
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        sm = run.vx_meta().get("sessions") or {}
        k, r7 = sm.get("k"), sm.get("r7From")
        t = run.vx_table("sessions")
        row: Dict[str, Any] = {"dataset": run.name, "tf_min": run.tf_min, "k": k, "ltfMin": sm.get("ltfMin"),
                               "r7From": r7, "r7From_utc": _utc(r7) if r7 is not None else None,
                               "intrabars_shipped": bool(sm.get("intrabarsShipped")), "note": sm.get("note")}
        if k is None:
            row["status"] = f"{NOT_RUN} (no session template on this chart: {sm.get('note') or 'k unknown'})"
            res["datasets"].append(row)
            continue
        tm = run.time
        row["share_bars_before_r7From"] = 0.0 if k == 1 else (1.0 if r7 is None else float(np.mean(tm < r7)))
        t_first = int(tm[0])
        partial: List[Dict[str, Any]] = []
        sess = {"levels": 0, "exact": 0, "approx": 0, "aligned": 0, "nonaligned": 0, "in_coverage": 0,
                "before_coverage": 0, "exact_before_r7From": 0, "exact_aligned_before_r7From": 0,
                "exact_nonaligned_before_r7From": 0, "approx_in_coverage": 0, "verified_in_coverage": 0,
                "unverifiable_in_coverage": 0, "errors_in_coverage": 0, "exact_errors_anywhere": 0}
        per = {"levels": 0, "verified": 0, "errors": 0, "unverifiable": 0}
        by_src: Dict[str, Dict[str, int]] = OrderedDict()
        examples: List[Dict[str, Any]] = []
        for i in range(t["src"].size):
            src, S, E = int(t["src"][i]), int(t["startT"][i]), int(t["endT"][i])
            H_, L_, ex = float(t["high"][i]), float(t["low"][i]), bool(t["exact"][i] > 0)
            ref = session_reference(run, S, E)
            ok = ref["verifiable"] and _close(H_, ref["high"]) and _close(L_, ref["low"])
            if src in PERIOD_SRCS:
                per["levels"] += 1
                if not ref["verifiable"]:
                    per["unverifiable"] += 1
                else:
                    per["verified"] += 1
                    per["errors"] += int(not ok)
                continue
            if src not in SESSION_SRCS:
                continue
            if S < t_first:
                partial.append({"src": src, "startT": S, "endT": E, "start_utc": _utc(S), "high": H_, "low": L_,
                                "exact": ex, "ref_verifiable": ref["verifiable"], "ref_aligned": ref["aligned"],
                                "matches_ref": bool(ok) if ref["verifiable"] else None})
                continue
            c = by_src.setdefault(str(src), {"levels": 0, "exact": 0, "errors_in_coverage": 0})
            c["levels"] += 1
            c["exact"] += int(ex)
            sess["levels"] += 1
            sess["exact" if ex else "approx"] += 1
            sess["aligned" if ref["aligned"] else "nonaligned"] += 1
            in_cov = k == 1 or (r7 is not None and S >= int(r7))
            if in_cov:
                sess["in_coverage"] += 1
                sess["approx_in_coverage"] += int(not ex)
                if ref["verifiable"]:
                    sess["verified_in_coverage"] += 1
                    if not ok:
                        sess["errors_in_coverage"] += 1
                        c["errors_in_coverage"] += 1
                        if len(examples) < 5:
                            examples.append({"src": src, "startT": S, "endT": E, "high": H_, "low": L_,
                                             "ref_high": ref["high"], "ref_low": ref["low"], "exact": ex})
                else:
                    sess["unverifiable_in_coverage"] += 1
            else:
                sess["before_coverage"] += 1
                if ex:
                    sess["exact_before_r7From"] += 1
                    sess["exact_aligned_before_r7From" if ref["aligned"] else "exact_nonaligned_before_r7From"] += 1
            if ex and ref["verifiable"] and not ok:
                sess["exact_errors_anywhere"] += 1
        row.update({"sessions": sess, "by_src": by_src, "period_levels": per, "error_examples": examples,
                    "partial_first_instances": {"n": len(partial), "exact": sum(1 for x in partial if x["exact"]),
                                                "rows": partial[:5], "note": "window opens before the run's first "
                                                "bar: outside the checks (open interpretation 23)"}})
        bad = []
        if sess["errors_in_coverage"]:
            bad.append(f"{sess['errors_in_coverage']} session level(s) differ from the reference at or after r7From")
        if sess["exact_nonaligned_before_r7From"]:
            bad.append(f"{sess['exact_nonaligned_before_r7From']} EXACT level(s) on a straddled window before r7From")
        if sess["exact_errors_anywhere"]:
            bad.append(f"{sess['exact_errors_anywhere']} EXACT level(s) differ from the reference")
        row["checks"] = {"zero_errors_from_r7From": sess["errors_in_coverage"] == 0,
                         "no_exact_straddled_before_r7From": sess["exact_nonaligned_before_r7From"] == 0,
                         "exact_levels_match_reference": sess["exact_errors_anywhere"] == 0,
                         "dev59h_sentence": f"{NC} (the display text on those bars is not exported)"}
        row["status"] = f"{FAIL} ({'; '.join(bad)})" if bad else REPORTED
        res["datasets"].append(row)
    sts = [str(r.get("status", "")) for r in res["datasets"]]
    fails = [s for s in sts if s.startswith(FAIL)]
    res["status"] = fails[0] if fails else _report_status(res["datasets"])
    return res


# ---------------------------------------------------------------------------------------------------------------------
# VP-D12: first-touch geometry (O2a) and the CR-2 prequential sigma arm
# ---------------------------------------------------------------------------------------------------------------------

def race_pi_grid(a, b, H: float, s) -> np.ndarray:
    """MATH F-34 Pi(a, b; H) (zero drift, v2 f_raceH term rule: nT = 400 when L/(pi s) sqrt(80/H) >= 400, else
    max(12, ceil(.))), vectorised: a, b of shape (N,), s of shape (G,) -> (N, G). An independent implementation
    (cross-checked against the engine's exported triple, the Phase 5 ref_s10_prior.race_pi)."""
    A = np.asarray(a, float)[:, None]
    Bv = np.asarray(b, float)[:, None]
    Sg = np.asarray(s, float)[None, :]
    with np.errstate(divide="ignore", invalid="ignore"):
        L = A + Bv
        pinf = Bv / L
        nX = L / (math.pi * Sg) * math.sqrt(80.0 / H)
        nT = np.where(nX >= 400.0, 400, np.maximum(12, np.ceil(np.where(np.isfinite(nX), nX, 12))))
        tail = np.zeros(np.broadcast_shapes(A.shape, Sg.shape))
        for n in range(1, int(np.max(nT, initial=12)) + 1):
            lam = 0.5 * (n * math.pi * Sg / L) ** 2
            c = 2.0 / (n * math.pi) * (1.0 if n % 2 == 1 else -1.0) * np.sin(n * math.pi * Bv / L)
            tail += np.where(n <= nT, c * np.exp(-lam * H), 0.0)
        out = np.minimum(np.maximum(pinf - tail, 0.0), pinf)
    out = np.where(A <= 0, 1.0, np.where(Bv <= 0, 0.0, out))
    return np.where(np.isfinite(A) & np.isfinite(Bv), out, np.nan)


def o2a_labels(high, low, t, up_px, dn_px, H: int) -> Tuple[np.ndarray, np.ndarray]:
    """O2a (ARCH §10.1): for each origin t, the first bar of t+1 .. t+H whose high > T+ (up) or low < T- (down),
    strict trade-through. Codes: 0 up first, 1 down first, 2 neither within H, 3 both on the same bar (tie), nan
    censored (the window runs past the data before a barrier). Also the resolution bar (first barrier bar, or t + H)."""
    hi, lo = np.asarray(high, float), np.asarray(low, float)
    n = hi.size
    t = np.asarray(t, np.int64)
    U, D = np.asarray(up_px, float), np.asarray(dn_px, float)
    code = np.full(t.size, np.nan)
    rbar = np.full(t.size, -1, dtype=np.int64)
    open_ = np.ones(t.size, dtype=bool)
    for k in range(1, int(H) + 1):
        j = t + k
        act = open_ & (j < n)
        if not act.any():
            break
        jj = j[act]
        u, d = hi[jj] > U[act], lo[jj] < D[act]
        hit = u | d
        ix = np.flatnonzero(act)[hit]
        code[ix] = np.where(u[hit] & d[hit], 3, np.where(u[hit], 0, 1))
        rbar[ix] = jj[hit]
        open_[ix] = False
    nei = open_ & (t + H <= n - 1)
    code[nei] = 2
    rbar[nei] = t[nei] + H
    return code, rbar


def cr2_prequential(PU: np.ndarray, PD: np.ndarray, cls: np.ndarray, t: np.ndarray, rbar: np.ndarray,
                    fit_ok: np.ndarray, min_races: int = CR2_MIN_RACES) -> np.ndarray:
    """DEV-69 CR-2: at each origin t the grid index of the sigma scale that maximises the multinomial log-likelihood
    (up first, down first, neither within H) of the races resolved before t (rbar < t; ties and censored races are
    not fitted), expanding window, -1 while fewer than `min_races` are resolved. PU, PD: (N, G) race probabilities."""
    N = t.size
    out = np.full(N, -1, dtype=np.int64)
    fi = np.flatnonzero(fit_ok)
    if fi.size < min_races:
        return out
    o = fi[np.argsort(rbar[fi], kind="mergesort")]
    c = cls[o].astype(int)
    pu, pdn = PU[o], PD[o]
    P = np.where(c[:, None] == 0, pu, np.where(c[:, None] == 1, pdn, 1.0 - pu - pdn))
    ll = np.cumsum(np.log(np.clip(P, 1e-12, 1.0)), axis=0)
    m = np.searchsorted(rbar[o], t, side="left")             # races resolved strictly before t
    ok = m >= min_races
    out[ok] = np.argmax(ll[m[ok] - 1], axis=1)
    return out


def family_vp_d12(runs: List[Run], B: int, seed: int, n_sim: int, slope_boot: int) -> Dict[str, Any]:
    """§3.5 VP-D12 with DEV-69 CR-2: on every engine bar with both targets, the exported F-34 triple (Pi(a,b;H),
    Pi(b,a;H), neither; P_up of races decided) against O2a labelled on the dump's bars; calibration of P_up on the
    decided races (ties excluded) and of 'neither within H' on every uncensored race; the CR-2 arm F-34(sigma_t)
    beside F-34(0.625) on the origins where sigma_t exists. Report only; never K4 in v1."""
    res: Dict[str, Any] = {"vp": "§3.5 VP-D12; DEV-69 CR-2", "datasets": []}
    need = ("ftA", "ftB", "ftPxUp", "ftPxDn", "ftUp", "ftDn", "ftNeither", "ftPUp")
    for run in runs:
        miss = _vx_missing(run, bars=need, need_ohlc=True)
        if miss:
            res["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        H = int(run.H)
        a, b = run.vx_barf("ftA"), run.vx_barf("ftB")
        U, D = run.vx_barf("ftPxUp"), run.vx_barf("ftPxDn")
        t = np.flatnonzero(np.isfinite(a) & np.isfinite(b) & np.isfinite(U) & np.isfinite(D))
        if t.size < 10:
            res["datasets"].append({"dataset": run.name, "status": f"{NOT_RUN} ({t.size} bars with both targets)"})
            continue
        code, rbar = o2a_labels(run.ohlc["high"], run.ohlc["low"], t, U[t], D[t], H)
        wk = run.weeks[t]
        eu, ed, en, ep = (run.vx_barf(f)[t] for f in ("ftUp", "ftDn", "ftNeither", "ftPUp"))
        own = race_pi_grid(np.concatenate([a[t], b[t]]), np.concatenate([b[t], a[t]]), H, np.array([SIGMA1]))[:, 0]
        ou, od = own[:t.size], own[t.size:]
        unc = np.isfinite(code)
        dec = unc & ((code == 0) | (code == 1))
        row: Dict[str, Any] = {"dataset": run.name, "H": H, "races": int(t.size), "censored": int((~unc).sum()),
                               "up_first": int(np.sum(code == 0)), "down_first": int(np.sum(code == 1)),
                               "neither": int(np.sum(code == 2)), "ties_same_bar": int(np.sum(code == 3)),
                               "formula_check": {"max_abs_diff_up": VS._f(np.nanmax(np.abs(ou - eu))),
                                                 "max_abs_diff_dn": VS._f(np.nanmax(np.abs(od - ed))),
                                                 "note": "vpd's own F-34 at sigma 0.625 vs the exported triple"},
                               "status": REPORTED}
        yu = (code == 0).astype(float)
        yn = (code == 2).astype(float)
        row["P_up (decided races, ties excluded)"] = _pm(ep[dec], yu[dec], wk[dec], B, seed, n_sim, slope_boot)
        row["neither within H (uncensored races)"] = _pm(en[unc], yn[unc], wk[unc], B, seed, n_sim, slope_boot)
        # CR-2: the prequential sigma arm
        sig = CR2_GRID * SIGMA1
        ti, ci, ri = t[unc], code[unc], rbar[unc]
        PU = race_pi_grid(a[ti], b[ti], H, sig)
        PD = race_pi_grid(b[ti], a[ti], H, sig)
        gi = cr2_prequential(PU, PD, ci, ti, ri, ci != 3)
        use = gi >= 0
        cr2: Dict[str, Any] = {"grid": f"sigma = s x 0.625, s in [{CR2_GRID[0]}, {CR2_GRID[-1]}] step 0.01",
                               "min_races": CR2_MIN_RACES, "origins_with_fit": int(use.sum())}
        if use.sum() >= 10:
            rows_ = np.flatnonzero(use)
            pu_t, pd_t = PU[rows_, gi[rows_]], PD[rows_, gi[rows_]]
            g0 = int(np.flatnonzero(CR2_GRID == 1.0)[0])
            pu_0, pd_0 = PU[rows_, g0], PD[rows_, g0]
            cc, ww = ci[rows_], run.weeks[ti[rows_]]
            dd = (cc == 0) | (cc == 1)
            with np.errstate(invalid="ignore", divide="ignore"):
                pup_t, pup_0 = pu_t / (pu_t + pd_t), pu_0 / (pu_0 + pd_0)
            yy, yn2 = (cc == 0).astype(float), (cc == 2).astype(float)
            st_ = sig[gi[rows_]]
            cr2.update({
                "sigma_t": {"first_use_bar": int(ti[rows_[0]]), "first": float(st_[0]), "last": float(st_[-1]),
                            "min": float(st_.min()), "max": float(st_.max()), "mean": float(st_.mean())},
                "P_up F-34(sigma_t)": _pm(pup_t[dd], yy[dd], ww[dd], B, seed, n_sim, slope_boot),
                "P_up F-34(0.625)": _pm(pup_0[dd], yy[dd], ww[dd], B, seed, n_sim, slope_boot),
                "neither F-34(sigma_t)": _pm(1.0 - pu_t - pd_t, yn2, ww, B, seed, n_sim, slope_boot),
                "neither F-34(0.625)": _pm(1.0 - pu_0 - pd_0, yn2, ww, B, seed, n_sim, slope_boot)})
        else:
            cr2["status"] = f"{NOT_RUN} (fewer than {CR2_MIN_RACES} races resolved before every origin but " \
                            f"{int(use.sum())})"
        row["CR-2 arm"] = cr2
        res["datasets"].append(row)
    res["status"] = _report_status(res["datasets"])
    return res


# ---------------------------------------------------------------------------------------------------------------------
# §3.7 O6 CRPS (DEV-69 V-12) from the replayed k = H rings
# ---------------------------------------------------------------------------------------------------------------------

def crps_sample(x_sorted: np.ndarray, y: float) -> float:
    """CRPS of the empirical distribution of the sample x (sorted) at the outcome y:
    mean|X - y| - 0.5 mean|X - X'| (Gneiting & Raftery 2007, eq. 21), with the pair term in O(m) from the order
    statistics: mean|X - X'| = (2 / m^2) sum_i (2i - m - 1) x_(i)."""
    x = np.asarray(x_sorted, float)
    m = x.size
    if m == 0:
        return math.nan
    i = np.arange(1, m + 1, dtype=float)
    return float(np.mean(np.abs(x - y)) - np.sum((2 * i - m - 1) * x) / (m * m))


def replay_rings(run: Run) -> Dict[str, Any]:
    """The k = H rings R_{H,g} of every bar, replayed from the export's push log (m20PushG / m20PushZ: what the bar
    pushed, FIFO of capacity meta.m20.W_g); yields per bar the ring sizes and, on request, the sorted contents."""
    W = int((run.vx_meta().get("m20") or {}).get("W_g") or 33 * int(run.H))
    G, Z = run.vx_bar("m20PushG"), run.vx_bar("m20PushZ")
    return {"W": W, "G": G, "Z": Z}


def _pushes(g: Any, z: Any) -> List[Tuple[int, float]]:
    if g is None:
        return []
    if isinstance(g, (list, tuple)):
        return [(int(a), float(b)) for a, b in zip(g, z)]
    return [(int(g), float(z))]


def section37_crps(runs: List[Run], origins: Dict[str, Dict[str, np.ndarray]], B: int, seed: int) -> Dict[str, Any]:
    """DEV-69 V-12 CRPS: on the greedy non-overlapping cone origins (every >= H bars, as for Kupiec), the CRPS of
    the current tercile's k = H ring (the replayed R_{H,g_t}) at z = (C_{t+H} - C_t)/A_t, beside the CRPS of the
    pooled ring (the merge of the three tercile rings, ARCH §20.2 R-36), per dataset, H and tercile; and the replay
    cross-check against the records (ring sizes vs nH0..nH2; Hazen q10/q90 vs q10H/q90H on NORMAL/PROVISIONAL bars)."""
    out: Dict[str, Any] = {"vp": "§3.7 O6; DEV-69 V-12 (CRPS)", "datasets": []}
    for run in runs:
        miss = _vx_missing(run, bars=("m20PushG", "m20PushZ"), fields=CONE_FIELDS + ("nH0", "nH1", "nH2"),
                           need_ohlc=True)
        o = origins.get(run.name)
        if not miss and o is None:
            miss = ["cone origins (VP-D4 not computable for this run)"]
        if miss:
            out["datasets"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        rp = replay_rings(run)
        H, W = int(run.H), rp["W"]
        t = o["t"]
        keep, last = [], -10 ** 12
        for i, ti in enumerate(t):
            if ti >= last + H:
                keep.append(i)
                last = ti
        keep = np.array(keep, dtype=int)
        want = {int(t[i]): j for j, i in enumerate(keep)}
        C, A, g = run.ohlc["close"], run.f("atr14"), run.f("terc")
        nH = [run.f(f"nH{k}") for k in (0, 1, 2)]
        st, q10, q90 = run.f("coneStatus"), run.f("q10H"), run.f("q90H")
        eng = run.engine_mask()
        rings = {k: deque(maxlen=W) for k in (0, 1, 2)}
        size_mis = q_mis = checked = 0
        cr_t, cr_p = np.full(keep.size, np.nan), np.full(keep.size, np.nan)
        for i in range(run.n):
            for gg, zz in _pushes(rp["G"][i], rp["Z"][i]):
                rings[gg].append(zz)
            if not eng[i]:
                continue
            for gg in (0, 1, 2):
                if len(rings[gg]) != int(nH[gg][i]):
                    size_mis += 1
            gt = g[i]
            if gt == gt and st[i] in (CONE_PROV, CONE_NORMAL) and np.isfinite(q10[i]):
                srt = sorted(rings[int(gt)])
                checked += 1
                if srt and not (_close(VS.hazen(srt, 10), q10[i]) and _close(VS.hazen(srt, 90), q90[i])):
                    q_mis += 1
            j = want.get(i)
            if j is not None:
                y = (C[i + H] - C[i]) / A[i]
                cr_t[j] = crps_sample(np.sort(np.fromiter(rings[int(gt)], float)), y)
                cr_p[j] = crps_sample(np.sort(np.concatenate([np.fromiter(rings[k], float) for k in (0, 1, 2)])), y)
        row: Dict[str, Any] = {"dataset": run.name, "H": H, "W_g": W, "origins": int(keep.size), "unit": "ATR14",
                               "replay_check": {"size_mismatch_bars": size_mis, "quantile_mismatch_bars": q_mis,
                                                "quantile_bars_checked": checked},
                               "cells": [], "status": REPORTED}
        if size_mis or q_mis:
            row["status"] = f"{NC} (the replayed rings do not reproduce the records: {size_mis} size and {q_mis} " \
                            "quantile mismatches)"
            out["datasets"].append(row)
            continue
        wk = o["week"][keep]
        for gsel in (0, 1, 2, "all"):
            m = (o["terc"][keep] == gsel) if gsel != "all" else np.ones(keep.size, bool)
            m &= np.isfinite(cr_t) & np.isfinite(cr_p)
            if m.sum() < 2:
                continue
            row["cells"].append({"tercile": gsel, "origins": int(m.sum()),
                                 "crps_tercile_ring": _mean_iv(cr_t[m], wk[m], B, seed),
                                 "crps_pooled_ring": _mean_iv(cr_p[m], wk[m], B, seed),
                                 "diff_tercile_minus_pooled": _mean_iv(cr_t[m] - cr_p[m], wk[m], B, seed),
                                 "note": "report only, no pass rule (DEV-69 V-12); lower is better"})
        out["datasets"].append(row)
    out["status"] = _report_status(out["datasets"])
    return out


# =====================================================================================================================
# 7. §3.7 forecast metrics, path vs random walk, ablation
# =====================================================================================================================

def section37(runs: List[Run], origins: Dict[str, Dict[str, np.ndarray]], B: int, seed: int, n_sim: int,
              slope_boot: int, flags37: List[Dict[str, Any]], all_runs: Optional[List[Run]] = None) -> Dict[str, Any]:
    res: Dict[str, Any] = {"vp": "§3.7 (forecast metrics + ablation; DEV-56: trade baselines out of scope); DEV-69 V-12",
                           "o1": [], "o5": section37_o5(runs, B, seed, n_sim, slope_boot, flags37), "path": [],
                           "ablation": [], "not_computable": []}
    pooled: Dict[str, List[np.ndarray]] = {"pp": [], "pd": [], "rch": [], "y": [], "w": [], "k4": []}
    for run in runs:
        miss = run.missing(TARGET_FIELDS + ("pPriorUp", "pPriorDn", "pDispUp", "pDispDn"), need_ohlc=True)
        if miss:
            res["not_computable"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        o = target_obs(run)
        ok = np.isfinite(o["y"])
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "outcome": "O1 (leading target T of each side traded through "
                               "within H, strict)", "overlap_note": "overlapping windows: n_eff ~ n/H (VP §5 item 4)"}
        for key, lab in (("pp", "K3 p_prior"), ("pd", "p_disp (OE50 output, all bars)")):
            m = ok & np.isfinite(o[key])
            row[lab] = VS.prob_metrics(o[key][m], o["y"][m], o["week"][m], B, seed, n_sim, slope_boot)
            if isinstance(row[lab].get("citl"), dict):
                flags37.append({"family": "S3.7 O1", "dataset": run.name, "what": f"{lab} CITL != 0",
                                "est": row[lab]["citl"]["est"], "se": row[lab]["citl"]["se"], "band": [0.0, 0.0],
                                "blocks": row[lab]["citl"]["blocks"]})
        mk = ok & (o["k4"] > 0) & np.isfinite(o["rch"])
        row["K4 reach (k4On bars)"] = (VS.prob_metrics(o["rch"][mk], o["y"][mk], o["week"][mk], B, seed, n_sim,
                                                       slope_boot) if mk.sum() >= 10 else
                                       {"status": f"{NOT_RUN} (K4 on for {int(mk.sum())} scored targets)"})
        res["o1"].append(row)
        for key in ("pp", "pd", "rch", "k4"):
            pooled[key].append(o[key][ok])
        pooled["y"].append(o["y"][ok])
        pooled["w"].append(o["week"][ok])
        # path vs random walk (ARCH: the Expected Path is flat at the last confirmed close; it is not exported)
        C, A = run.ohlc["close"], run.f("atr14") if "atr14" in run.raw else None
        if A is not None:
            H = int(run.H)
            t = np.flatnonzero(run.engine_mask() & np.isfinite(A) & (A > 0) & (np.arange(run.n) + H <= run.n - 1))
            e_path = (C[t + H] - C[t]) / A[t]               # path forecast C_t (flat)
            e_rw = (C[t + H] - C[t]) / A[t]                 # random-walk forecast C_t
            res["path"].append({"dataset": run.name, "H": H, "n": int(t.size), "unit": "ATR14 at origin",
                                "path_mae": VS._f(np.mean(np.abs(e_path))), "path_rmse": VS._f(np.sqrt(np.mean(e_path ** 2))),
                                "rw_mae": VS._f(np.mean(np.abs(e_rw))), "rw_rmse": VS._f(np.sqrt(np.mean(e_rw ** 2))),
                                "note": "identical by construction: the Expected Path is flat at the last confirmed "
                                        "close (ARCH §1 item 7), i.e. the random-walk forecast; not exported by "
                                        "SUT-R, taken from ARCH"})
    if pooled["y"]:
        Y, W = np.concatenate(pooled["y"]), np.concatenate(pooled["w"])
        pr = {}
        for key, lab in (("pp", "K3 p_prior"), ("pd", "p_disp")):
            P = np.concatenate(pooled[key])
            m = np.isfinite(P)
            pr[lab] = VS.prob_metrics(P[m], Y[m], W[m], B, seed, n_sim, slope_boot)
        R, K4 = np.concatenate(pooled["rch"]), np.concatenate(pooled["k4"])
        m = (K4 > 0) & np.isfinite(R)
        pr["K4 reach"] = VS.prob_metrics(R[m], Y[m], W[m], B, seed, n_sim, slope_boot) if m.sum() >= 10 else \
            {"status": f"{NOT_RUN} (K4 on for {int(m.sum())} scored targets)"}
        res["o1_pooled"] = pr
    res["o6"] = section37_o6(runs, origins)
    res["o6"]["crps"] = section37_crps(runs, origins, B, seed)
    res["ablation"] = ablation(all_runs if all_runs is not None else runs, B, seed)
    abl_ok = any(a.get("status") == REPORTED for a in res["ablation"])
    parts = [("O5 metrics", res["o5"]["status"]), ("O6 CRPS", res["o6"]["crps"]["status"]),
             ("ablation", REPORTED if abl_ok else str(res["ablation"][0].get("status")))]
    if not pooled["y"]:
        res["status"] = res["not_computable"][0]["status"] if res["not_computable"] else f"{NOT_RUN} (no dataset)"
    elif all(str(v).startswith(REPORTED) for _, v in parts) and not res["not_computable"]:
        res["status"] = REPORTED
    else:
        res["status"] = f"{NOT_RUN} (partial: O1, O6 coverage, V-12 LR tests and path reported; " + \
                        "; ".join(f"{k} {str(v)[:200]}" for k, v in parts) + ")"
    return res


def _prior_arm(run: Run) -> Optional[str]:
    sc = run.meta.get("scenario") or {}
    v = sc.get("m17_prior_cell", run.meta.get("m17_prior_cell"))
    if v is not None:
        return str(v)
    if "priorCell" in run.raw and np.any(run.f("priorCell") == PRIOR_RESEARCH):
        return "arch"
    return None


def ablation(runs: List[Run], B: int, seed: int) -> List[Dict[str, Any]]:
    """§3.7 ablation: OE50 on vs off (levelLearner = Off) and the prior with vs without the RESEARCH cell
    (m17_prior_cell = none), on runs of the same window (symbol, tf, H, n, firstTime). Delta = O1 log loss of p_disp
    in arm A minus arm B, on the (bar, side) pairs whose leading target T is the same price in both arms; interval
    per VP §5 item 4. Arms: levelLearner from meta.inputs; the prior arm from meta (scenario m17_prior_cell) when
    recorded, else 'arch' when the run shows RESEARCH-cell bars (priorCell == 1), else unknown."""
    groups: Dict[Tuple, List[Run]] = {}
    for r in runs:
        if r.ohlc is None or not r.has(*TARGET_FIELDS, "pDispUp", "pDispDn"):
            continue
        groups.setdefault(window_key(r), []).append(r)
    out = []
    for key, rs in groups.items():
        if len(rs) < 2:
            continue
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, b = rs[i], rs[j]
                la = (a.meta.get("inputs") or {}).get("levelLearner")
                lb = (b.meta.get("inputs") or {}).get("levelLearner")
                pa, pb = _prior_arm(a), _prior_arm(b)
                what = None
                if la != lb and "Off" in (la, lb):
                    what = f"OE50 on ({la if lb == 'Off' else lb}) vs off (levelLearner = Off)"
                    if la == "Off":
                        a, b = b, a
                elif la == lb and pa != pb:
                    what = f"prior arm {pa} vs {pb} (m17_prior_cell)"
                    if pa is None or pb is None:
                        out.append({"window": list(map(str, key)), "pair": [a.name, b.name], "status":
                                    f"{NC} (field missing: the prior arm is not recorded in the dump meta, and the "
                                    "run shows no RESEARCH-cell bar)"})
                        continue
                if what is None:
                    continue
                oa, ob = target_obs(a), target_obs(b)
                ka = {(int(t), int(s)): k for k, (t, s) in enumerate(zip(oa["t"], oa["side"]))}
                pairs = [(ka[(int(t), int(s))], k) for k, (t, s) in enumerate(zip(ob["t"], ob["side"]))
                         if (int(t), int(s)) in ka]
                ia = np.array([p[0] for p in pairs], dtype=int)
                ib = np.array([p[1] for p in pairs], dtype=int)
                same = (np.abs(oa["lev"][ia] - ob["lev"][ib]) <= 1e-12 * np.maximum(1, np.abs(oa["lev"][ia]))) \
                    if ia.size else np.zeros(0, bool)
                ia, ib = ia[same], ib[same]
                y = oa["y"][ia]
                pa_, pb_ = np.clip(oa["pd"][ia], 1e-6, 1 - 1e-6), np.clip(ob["pd"][ib], 1e-6, 1 - 1e-6)
                m = np.isfinite(y) & np.isfinite(pa_) & np.isfinite(pb_)
                if m.sum() < 10:
                    out.append({"window": list(map(str, key)), "comparison": what, "status":
                                f"{NOT_RUN} ({int(m.sum())} paired targets)"})
                    continue
                y, pa_, pb_, w = y[m], pa_[m], pb_[m], oa["week"][ia][m]
                lla = -(y * np.log(pa_) + (1 - y) * np.log(1 - pa_))
                llb = -(y * np.log(pb_) + (1 - y) * np.log(1 - pb_))
                d = lla - llb
                wb = VS.WeekBoot(w, B, seed + 7)
                bd = wb.dist(lambda ix: float(d[ix].mean()))
                out.append({"window": list(map(str, key)), "comparison": what, "arm_a": a.name, "arm_b": b.name,
                            "paired_targets": int(d.size), "log_loss_a": float(lla.mean()),
                            "log_loss_b": float(llb.mean()),
                            "delta_a_minus_b": VS.interval(float(d.mean()), float(np.std(bd, ddof=1)) if bd.size > 1
                                                           else math.nan, VS.se_hac_mean(d), bd, wb.G, d.size),
                            "status": REPORTED})
    if not out:
        out.append({"status": f"{NOT_RUN} (no pair of dumps of the same window that differ in levelLearner "
                              "(Off) or in the prior arm)"})
    return out


# =====================================================================================================================
# 8. Multiplicity, the §5 audit, the report
# =====================================================================================================================

def apply_bh(flags: List[Dict[str, Any]], q: float = BH_Q) -> Dict[str, Any]:
    """BH at q within each family (VP §5 item 6: "within VP-D families, BH q = 0.10 for flags"; §3.5 last line:
    the flags of a family across datasets). A flag that is not raised on an interval of fewer than 30 blocks is not
    a cleared flag (DEV-22: no non-protective reading before a same-shape null calibration)."""
    ps = [VS.band_flag_p(f.get("est"), f.get("se"), f["band"][0], f["band"][1]) for f in flags]
    rej: List[bool] = [False] * len(flags)
    adj: List[Optional[float]] = [None] * len(flags)
    fams: Dict[str, List[int]] = OrderedDict()
    for i, f in enumerate(flags):
        fams.setdefault(str(f.get("family")), []).append(i)
    per_family = {}
    for fam, ix in fams.items():
        r_, a_ = VS.bh([ps[i] for i in ix], q)
        for i, r, a in zip(ix, r_, a_):
            rej[i], adj[i] = r, a
        per_family[fam] = {"m": sum(1 for i in ix if ps[i] is not None), "flagged": int(sum(r_))}
    for f, p, r, a in zip(flags, ps, rej, adj):
        f["p"] = p
        f["p_bh"] = a
        f["flagged"] = bool(r)
        if not r:
            se = f.get("se")
            f["mde"] = VS._f(VS.Z_MDE * se) if se is not None and np.isfinite(se) else None
            f["null_note"] = "not flagged; the MDE is the shift from the band this test detects with 80% power"
            b = f.get("blocks")
            if b is not None and 0 < b < VS.MIN_BLOCKS:
                f["cleared"] = False
                f["null_note"] += (f"; the interval rests on {b} < {VS.MIN_BLOCKS} blocks, so this is not a cleared "
                                   "flag before a same-shape null calibration (DEV-22)")
    return {"q": q, "bh_scope": "within each family", "families": per_family,
            "m": sum(1 for p in ps if p is not None), "flagged": int(sum(rej)), "flags": flags}


def audit_s5(report: Dict[str, Any]) -> Dict[str, Any]:
    """§5 items 4, 6, 8 on this report: every dict with a 'rate' has 'n' and 'ci'; every dict with 'c_hat' has an
    effective n and 'ci'; every interval dict with an estimate has 'se_boot', 'se_hac' and 'mde'; every descriptive
    flag has a BH-adjusted p and, when not flagged, its MDE."""
    issues: List[str] = []
    counted = {"rates": 0, "coverages": 0, "intervals": 0, "flags": 0}

    def walk(x, path):
        if isinstance(x, dict):
            if "rate" in x and x.get("rate") is not None:
                counted["rates"] += 1
                if "n" not in x or "ci" not in x:
                    issues.append(f"{path}: rate without n or interval")
            if "c_hat" in x and x.get("c_hat") is not None:
                counted["coverages"] += 1
                if not any(k in x for k in ("n_eff", "origins")) or "ci" not in x:
                    issues.append(f"{path}: coverage without n or interval")
            if "se_hac" in x and "est" in x and x.get("est") is not None:
                counted["intervals"] += 1
                if "mde" not in x or "se_boot" not in x:
                    issues.append(f"{path}: interval without MDE or bootstrap SE")
            for k, v in x.items():
                walk(v, f"{path}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
    walk({k: v for k, v in report.items() if k not in ("bh_vpd", "bh_s37")}, "report")
    for key in ("bh_vpd", "bh_s37"):
        for f in report.get(key, {}).get("flags", []):
            counted["flags"] += 1
            if f.get("p") is not None and ("p_bh" not in f or (not f.get("flagged") and "mde" not in f)):
                issues.append(f"{key}: flag {f.get('what')} without BH p or MDE")
    total = sum(counted.values())
    if issues:
        st = f"{FAIL} ({len(issues)} issue(s): {issues[0]})"
    elif total == 0:
        st = f"{NOT_RUN} (nothing computed)"
    else:
        st = PASS
    return {"vp": "§5 items 4, 6, 8 (items 9, 10 out of scope, DEV-56)", "counted": counted, "issues": issues[:50],
            "status": st}


def _runner_status(s: str) -> str:
    s = str(s)
    if s == PASS:
        return PASS
    if s.startswith(FAIL):
        return FAIL
    return NOT_RUN


def _vp_head_sha() -> Dict[str, Any]:
    try:
        with open(VP_PATH, "rb") as f:
            head = b"".join(f.readlines()[:482])
        h = hashlib.sha256(head).hexdigest()
        pre = open(PREREG).read().split()[0] if os.path.isfile(PREREG) else None
        return {"vp_head482_sha256": h, "prereg": pre, "frozen_head_matches": (h == pre) if pre else None}
    except OSError as e:
        return {"vp_head482_sha256": None, "error": str(e)}


def window_key(r: Run) -> Tuple:
    return (r.symbol, str(r.meta.get("tf")), r.H, r.n, r.meta.get("firstTime"))


def split_arms(runs: List[Run]) -> Tuple[List[Run], List[Dict[str, str]]]:
    """The primary runs (default arms) for every family but the ablation: a run with levelLearner = Off or a recorded
    prior arm 'none' is an ablation arm only; of several default runs of the same window (symbol, tf, H, bars, first
    bar) the first is kept, so no window is counted twice in a pooled statistic."""
    prim, seen, notes = [], set(), []
    for r in runs:
        ll = (r.meta.get("inputs") or {}).get("levelLearner")
        if ll == "Off" or _prior_arm(r) == "none":
            notes.append({"run": r.name, "role": "ablation arm only (levelLearner Off or prior none)"})
            continue
        k = window_key(r)
        if r.ohlc is not None and k in seen:
            notes.append({"run": r.name, "role": "duplicate window of an earlier run: excluded from the families"})
            continue
        seen.add(k)
        prim.append(r)
    return prim, notes


def analyse(runs: List[Run], B: int = 2000, seed: int = 20261218, n_sim: int = 500, slope_boot: int = 200
            ) -> Dict[str, Any]:
    _unique_names(runs)
    all_runs = runs
    runs, roles = split_arms(all_runs)
    flags: List[Dict[str, Any]] = []
    flags37: List[Dict[str, Any]] = []
    rep: Dict[str, Any] = OrderedDict()
    rep["P6-F1"] = family_p6_f1(runs)
    rep["VP-D1"] = family_vp_d1(runs, B, seed, flags)
    d4, origins = family_vp_d4(runs, flags)
    rep["VP-D4"] = d4
    rep["VP-D5"] = family_vp_d5(runs, B, seed, flags)
    rep["VP-D9"] = family_vp_d9(runs, B, seed)
    rep["VP-D10"] = family_vp_d10(runs)
    rep["VP-D2"] = family_vp_d2(runs, B, seed, n_sim, slope_boot, flags)
    rep["VP-D3"] = family_vp_d3(runs, B, seed)
    rep["VP-D6"] = family_vp_d6(runs, B, seed, flags)
    rep["VP-D7"] = family_vp_d7(runs)
    rep["VP-D12"] = family_vp_d12(runs, B, seed, n_sim, slope_boot)
    rep["S3.7"] = section37(runs, origins, B, seed, n_sim, slope_boot, flags37, all_runs)
    rep["run_roles"] = roles
    rep["bh_vpd"] = apply_bh(flags)
    rep["bh_s37"] = apply_bh(flags37)
    rep["S5"] = audit_s5(rep)
    other = ("VP-D2", "VP-D3", "VP-D5", "VP-D6", "VP-D7", "VP-D9", "VP-D10", "VP-D12")
    nc = [k for k in other if not str(rep[k]["status"]).startswith(REPORTED)]
    fl = [k for k in other if str(rep[k]["status"]).startswith(FAIL)]
    fam = OrderedDict()
    for k in ("P6-F1", "VP-D1", "VP-D4"):
        fam[k] = {"status": _runner_status(rep[k]["status"]), "reason": str(rep[k]["status"])[:600]}
    fam["VP-D-other"] = {"status": FAIL if fl else (NOT_RUN if nc else PASS),
                         "reason": ("a member with a pass rule fails: " + "; ".join(
                             f"{k} {str(rep[k]['status'])[:200]}" for k in fl)) if fl else
                         ("report-only members; not complete: " + "; ".join(
                             f"{k} {str(rep[k]['status'])[:120]}" for k in nc)) if nc else
                         "members all reported; no member with a pass rule fails (VP-D7's checks found no error; "
                         "its DEV-59 (h) sentence check is not computable; the rest have no pass rule)"}
    s37 = str(rep["S3.7"]["status"])
    fam["S3.7-FORECAST"] = {"status": PASS if s37 == REPORTED else _runner_status(s37),
                            "reason": "report only (no pass rule): O1, O5, O6 coverage, V-12 LR tests, CRPS, path "
                                      "and ablation all reported" if s37 == REPORTED else s37[:600]}
    fam["S5-PROTECT"] = {"status": _runner_status(rep["S5"]["status"]), "reason": str(rep["S5"]["status"])[:600]}
    rep["families"] = fam
    return rep


def exit_code(rep: Dict[str, Any]) -> int:
    fam = rep["families"]
    if any(v["status"] == FAIL for v in fam.values()):
        return 1
    if all(fam[k]["status"] == PASS for k in ("P6-F1", "VP-D1", "VP-D4")):
        return 0
    return 3


# --------------------------------------------------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------------------------------------------------

def _p(x, d=3):
    if x is None:
        return "—"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    try:
        return f"{float(x):.{d}f}"
    except (TypeError, ValueError):
        return str(x)


def _ci(c):
    if not c or c[0] is None:
        return "—"
    return f"[{_p(c[0])}, {_p(c[1])}]"


def markdown(rep: Dict[str, Any], header: Dict[str, Any]) -> str:
    L = ["# VP-D / P6-F1 / §3.7 analyser report (vpd.py)", ""]
    L.append(f"- Generated {header['utc']} · vpd {VERSION} · command `{header['command']}`")
    L.append(f"- VP head 482 lines SHA-256 `{header['vp'].get('vp_head482_sha256')}` "
             f"(matches prereg: {header['vp'].get('frozen_head_matches')})")
    L.append(f"- Scripts: " + ", ".join(f"{k} `{v[:12]}…`" for k, v in header["scripts"].items()))
    L.append(f"- Python {header['python']}, numpy {header['numpy']}, scipy {header['scipy']}; bootstrap B = "
             f"{header['B']}, seed {header['seed']}")
    L.append("")
    L.append("## Runs")
    L.append("| run | kind | symbol | tf | H | bars | first bar | last bar | D11 bars | sha256 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in header["runs"]:
        L.append(f"| {r['name']} | {r['kind']} | {r.get('symbol', '—')} | {r.get('tf', '—')} | {r.get('H', '—')} | "
                 f"{r['bars']} | {r.get('first_bar_utc', '—')} | {r.get('last_bar_utc', '—')} | "
                 f"{r.get('d11_bars', '—')} | `{r['sha256'][:12]}` |")
    L.append("")
    L.append("## Family statuses (runner)")
    L.append("| family | status | reason |")
    L.append("|---|---|---|")
    for k, v in rep["families"].items():
        L.append(f"| {k} | **{v['status']}** | {v['reason'].replace('|', '/')} |")
    L.append("")
    L.append("## Member statuses")
    for k in ("P6-F1", "VP-D1", "VP-D2", "VP-D3", "VP-D4", "VP-D5", "VP-D6", "VP-D7", "VP-D9", "VP-D10", "VP-D12",
              "S3.7", "S5"):
        L.append(f"- **{k}**: {rep[k]['status']}")
    L.append("")
    f1 = rep["P6-F1"]
    if f1.get("by_H"):
        L.append("## P6-F1 by H")
        L.append("| H | origins | n_eff | ĉ_interp [Wilson] | ĉ_anchor | 0.8c/(c+1) | clause 1 | clause 2 | verdict | route |")
        L.append("|---|---|---|---|---|---|---|---|---|---|")
        for v in f1["by_H"]:
            L.append(f"| {v['H']} | {v['origins']} | {_p(v['n_eff'], 1)} | {_p(v['c_interp'])} {_ci(v['ci_interp'])} | "
                     f"{_p(v['c_anchor'])} | {_p(v['finite_sample_ref'])} | "
                     f"{v['clause1_abs_c_interp_minus_0.80_le_0.02']} | {v['clause2_abs_c_interp_minus_c_anchor_le_0.01']}"
                     f" | {v['verdict']} | {v.get('route') or '—'}{' · ' + v['v10_label'] if v.get('v10_label') else ''} |")
        L.append("")
    d1 = rep["VP-D1"]
    for d in d1.get("datasets", []):
        if "deciles" not in d:
            continue
        L.append(f"## VP-D1 {d['dataset']} (H {d['H']}): ρ = {_p(d['spearman_rho'])}")
        L.append("| decile | n | r_q [Wilson n_eff] | r_q rand | diff [§5 CI] |")
        L.append("|---|---|---|---|---|")
        arm = {x["decile"]: x for x in (d.get("v1_arm") or {}).get("deciles", [])}
        for x in d["deciles"]:
            a = arm.get(x["decile"], {})
            rr = (a.get("r_q_rand") or {})
            df = a.get("diff") or {}
            L.append(f"| {x['decile']} | {x['n']} | {_p(x.get('rate'))} {_ci(x.get('ci'))} | {_p(rr.get('rate'))} | "
                     f"{_p(df.get('est'))} {_ci(df.get('ci'))} |")
        L.append("")
    if d1.get("pooled"):
        s = d1["pooled"]["slope"]
        L.append(f"VP-D1 pooled slope {_p(s['est'], 4)} CI {_ci(s['ci'])} (SE boot {_p(s['se_boot'], 4)}, HAC "
                 f"{_p(s['se_hac'], 4)}, MDE {_p(s['mde'], 4)}, {s['blocks']} week blocks)")
        L.append("")
    d4 = rep["VP-D4"]
    if d4.get("cells"):
        L.append("## VP-D4 cells (W5 on NORMAL and CAPPED at n_eff ≥ 25)")
        L.append("| run | H | group | terc | origins | n_eff | ĉ [Wilson] | 0.8c/(c+1) | W5 / band |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for c in d4["cells"] + d4["d11"]:
            L.append(f"| {c['dataset']}{' D11' if c['part'] == 'D11' else ''} | {c['H']} | {c['group']} | "
                     f"{c['tercile']} | {c['origins']} | {_p(c['n_eff'], 1)} | {_p(c['c_hat'])} {_ci(c['ci'])} | "
                     f"{_p(c.get('finite_sample_ref'))} | {c.get('w5') or c.get('vs_E1_band')} |")
        L.append("")
        L.append(f"D11: {d4.get('d11_status', 'rows above')}. Cap lift: "
                 + ("; ".join(f"{x['dataset']} H{x['H']}: {x['status']}" for x in d4["cap_lift"]) or "no capped cell"))
        L.append("")
    L.extend(_md_vpdx(rep))
    for key, title in (("bh_vpd", "VP-D descriptive flags (BH q = 0.10)"), ("bh_s37", "§3.7 flags (BH q = 0.10)")):
        b = rep[key]
        if b["flags"]:
            L.append(f"## {title}: {b['flagged']} of {b['m']} flagged")
            L.append("| family | dataset | flag | est | SE | p | p BH | flagged | MDE |")
            L.append("|---|---|---|---|---|---|---|---|---|")
            for f in b["flags"]:
                L.append(f"| {f['family']} | {f['dataset']} | {f['what']} | {_p(f.get('est'), 4)} | {_p(f.get('se'), 4)}"
                         f" | {_p(f.get('p'), 4)} | {_p(f.get('p_bh'), 4)} | {f.get('flagged')} | {_p(f.get('mde'), 4)} |")
            L.append("")
    L.append("Full numbers: the JSON report beside this file.")
    return "\n".join(L) + "\n"


def _cal(m: Dict[str, Any]) -> str:
    if not isinstance(m, dict) or "citl" not in m:
        return (m or {}).get("status", "—") if isinstance(m, dict) else "—"
    c = m["citl"]
    sl = (m.get("slope") or {}).get("est")
    return (f"n {m['n']} · CITL {_p(c.get('est'), 4)} {_ci(c.get('ci'))} · slope {_p(sl)} · ECE {_p(m.get('ece'), 4)} "
            f"(floor {_p(m.get('ece0'), 4)})")


def _md_vpdx(rep: Dict[str, Any]) -> List[str]:
    """Markdown rows of the families on the vpd export (VP-D2, D3, D6, D7, D12, §3.7 O5 and CRPS)."""
    L: List[str] = []
    d2 = rep.get("VP-D2") or {}
    if any("overall" in d for d in d2.get("datasets", [])):
        L += ["## VP-D2 (p_prior on O5 probes)", "| run | cell | calibration |", "|---|---|---|"]
        for d in d2["datasets"]:
            if "overall" not in d:
                continue
            L.append(f"| {d['dataset']} | all (main) | {_cal(d['overall'])} |")
            for key in ("by_tercile", "by_session", "by_distance", "by_prior_cell"):
                for c in d.get(key, []):
                    L.append(f"| {d['dataset']} | {c['cell']} | {_cal(c)} |")
        L.append("")
    d3 = rep.get("VP-D3") or {}
    if any("delta_disp_minus_prior" in d for d in d3.get("datasets", [])):
        L += ["## VP-D3 (log loss p_disp − p_prior on O5; < 0: OE50 helps)", "| run | b | n | LL prior | LL disp | Δ [§5 CI] |",
              "|---|---|---|---|---|---|"]
        for d in d3["datasets"]:
            if "delta_disp_minus_prior" not in d:
                continue
            x = d["delta_disp_minus_prior"]
            L.append(f"| {d['dataset']} | all | {d['n']} | {_p(d['log_loss_prior'], 4)} | {_p(d['log_loss_disp'], 4)} | "
                     f"{_p(x['est'], 4)} {_ci(x['ci'])} |")
            for b in d["by_bucket"]:
                x = b.get("delta_disp_minus_prior") or {}
                L.append(f"| {d['dataset']} | {b['b']} | {b['n']} | {_p(b.get('log_loss_prior'), 4)} | "
                         f"{_p(b.get('log_loss_disp'), 4)} | {_p(x.get('est'), 4)} {_ci(x.get('ci'))} |")
        L.append("")
    d6 = rep.get("VP-D6") or {}
    if any("shares" in d for d in d6.get("datasets", [])):
        L += ["## VP-D6 (DOL §6.1 shares vs E6)", "| run | TF | share | n | % [Wilson] | E6 at TF | E6 range | inside |",
              "|---|---|---|---|---|---|---|---|"]
        for d in d6["datasets"]:
            for k, r in (d.get("shares") or {}).items():
                ci = r.get("ci") or [None, None]
                L.append(f"| {d['dataset']} | {d['E6_tf'] or '—'} | {k} | {r['n']} | {_p(r['pct'], 1)} "
                         f"[{_p(None if ci[0] is None else 100 * ci[0], 1)}, {_p(None if ci[1] is None else 100 * ci[1], 1)}]"
                         f" | {_p(r['e6_tf'], 1)} | {r['e6_band_pct'][0]}-{r['e6_band_pct'][1]} | {r['inside_e6_band']} |")
        L.append("")
    d7 = rep.get("VP-D7") or {}
    if any("sessions" in d for d in d7.get("datasets", [])):
        L += ["## VP-D7 (sessions; DEV-63)", "| run | k | r7From | bars before | levels | exact | errors ≥ r7From | "
              "EXACT straddled before | status |", "|---|---|---|---|---|---|---|---|---|"]
        for d in d7["datasets"]:
            if "sessions" not in d:
                continue
            x = d["sessions"]
            L.append(f"| {d['dataset']} | {d['k']} | {d.get('r7From_utc') or '—'} | {_p(d['share_bars_before_r7From'])} | "
                     f"{x['levels']} | {x['exact']} | {x['errors_in_coverage']} | {x['exact_nonaligned_before_r7From']} | "
                     f"{d['status']} |")
        L.append("")
    d12 = rep.get("VP-D12") or {}
    if any("races" in d for d in d12.get("datasets", [])):
        L += ["## VP-D12 (O2a; CR-2)", "| run | races | up / down / neither / tie / censored | P_up | neither | CR-2 σ_t |",
              "|---|---|---|---|---|---|"]
        for d in d12["datasets"]:
            if "races" not in d:
                continue
            st = (d["CR-2 arm"].get("sigma_t") or {})
            L.append(f"| {d['dataset']} | {d['races']} | {d['up_first']} / {d['down_first']} / {d['neither']} / "
                     f"{d['ties_same_bar']} / {d['censored']} | {_cal(d['P_up (decided races, ties excluded)'])} | "
                     f"{_cal(d['neither within H (uncensored races)'])} | "
                     f"{_p(st.get('last')) if st else d['CR-2 arm'].get('status', '—')} |")
        L.append("")
    s37 = rep.get("S3.7") or {}
    o5 = s37.get("o5") or {}
    if any("K3 p_prior" in d for d in o5.get("datasets", [])):
        L += ["## §3.7 O5", "| run | forecast | calibration |", "|---|---|---|"]
        for d in o5["datasets"]:
            for k in ("K3 p_prior", "p_disp (OE50 output)", "p_disp, K4 on at issue"):
                if k in d:
                    L.append(f"| {d['dataset']} | {k} | {_cal(d[k])} |")
        L.append("")
    cr = ((s37.get("o6") or {}).get("crps") or {})
    if any(d.get("cells") for d in cr.get("datasets", [])):
        L += ["## §3.7 O6 CRPS (V-12, non-overlapping origins; ATR units)",
              "| run | H | terc | origins | CRPS tercile ring | CRPS pooled ring | Δ [§5 CI] |", "|---|---|---|---|---|---|---|"]
        for d in cr["datasets"]:
            for c in d.get("cells", []):
                x = c["diff_tercile_minus_pooled"]
                L.append(f"| {d['dataset']} | {d['H']} | {c['tercile']} | {c['origins']} | "
                         f"{_p(c['crps_tercile_ring']['est'], 4)} | {_p(c['crps_pooled_ring']['est'], 4)} | "
                         f"{_p(x['est'], 4)} {_ci(x['ci'])} |")
        L.append("")
    return L


# =====================================================================================================================
# 9. Synthetic streams (dry run; unit tests)
# =====================================================================================================================

def coin_reach_prob(m: np.ndarray, H: int) -> np.ndarray:
    """P(max_{1..H} S_k >= m) for a simple +-1 random walk (reflection): P(S_H >= m) + P(S_H > m), m >= 1."""
    from scipy.stats import binom
    m = np.asarray(m, dtype=float)
    # S_H = 2X - H with X ~ Bin(H, 1/2): S_H >= m <=> X >= (H + m)/2
    ge = binom.sf(np.ceil((H + m) / 2.0) - 1, H, 0.5)
    gt = binom.sf(np.floor((H + m) / 2.0), H, 0.5)
    return ge + gt


def synthetic_dump(n: int = 3000, H: int = 20, seed: int = 1, walk: str = "coin", tf_min: int = 60,
                   ds_informative: bool = True, p_shift: float = 0.0, k4_from: int = 1500, cone_scale: float = 1.0,
                   start_ms: Optional[int] = None, symbol: str = "SYN", level_learner: str = "Auto",
                   vstate: Optional[np.ndarray] = None, cone_from_ring: bool = False,
                   increments: Optional[np.ndarray] = None, vpdx: bool = False, disp_shift: float = 0.0,
                   sess_defects: bool = False, r7_bar: Optional[int] = None) -> Dict[str, Any]:
    """A SUT-R-shaped dump (meta, records, ohlc) of a synthetic stream with KNOWN answers (no SUT-R run, no data):
    - walk 'coin': closes a simple +-1 random walk (high = low = close); targets at C_t +- (m - 0.5), m in 1..8, so
      a strict trade-through within H happens iff the walk's max (min) reaches +-m, whose exact probability is
      coin_reach_prob: p_prior = p_disp = reach = that value (+ p_shift) is perfectly calibrated when p_shift = 0;
    - walk 'gauss': Gaussian N(0, 1) increments; the cone band q10H/q90H = +-1.2815516 sqrt(H) * cone_scale
      (A = 1), so the self-check coverage is 0.80 at cone_scale 1; cone_from_ring instead sets the band to the
      Hazen q10/q90 of the rebuilt k = H ring (what SUT-R M20 shows), so P6-F1's ring cross-check holds;
    - increments: explicit per-bar close changes (e.g. a drift, for the P6-F1 'anchors only' case);
    - DS = 100 - 12 (m - 0.5) (monotone in distance) when ds_informative, else uniform noise;
    - terc cycles in blocks of 200 bars from bar 513; status PROVISIONAL from 513, NORMAL once 25H windows exist;
    - vpdx: also the vpd export (synthetic_vpdx: probes, planted lifecycle episodes, session levels, first-touch
      triple, M20 push log; disp_shift, sess_defects and r7_bar steer it)."""
    rng = np.random.default_rng(seed)
    t0 = start_ms if start_ms is not None else int(datetime.datetime(2025, 1, 6, tzinfo=datetime.timezone.utc)
                                                   .timestamp() * 1000)
    step = tf_min * 60000
    time = t0 + step * np.arange(n, dtype=np.int64)
    if increments is not None:
        inc = np.asarray(increments, dtype=float).copy()
    elif walk == "coin":
        inc = rng.choice([-1.0, 1.0], size=n)
    else:
        inc = rng.standard_normal(n)
    inc[0] = 0.0
    close = 1000.0 + np.cumsum(inc)
    idx = np.arange(n)
    eng = (idx >= 13).astype(int)
    warm = (idx >= WARM_BAR).astype(int)
    terc = np.where(idx >= WARM_BAR, ((idx - WARM_BAR) // 200) % 3, np.nan)
    mu = rng.integers(1, 9, size=n).astype(float)
    md = rng.integers(1, 9, size=n).astype(float)
    pu = np.clip(coin_reach_prob(mu, H) + p_shift, 0.001, 0.999)
    pdn = np.clip(coin_reach_prob(md, H) + p_shift, 0.001, 0.999)
    if ds_informative:
        dsu, dsd = np.clip(np.round(100 - 12 * (mu - 0.5)), 0, 100), np.clip(np.round(100 - 12 * (md - 0.5)), 0, 100)
    else:
        dsu, dsd = rng.integers(0, 101, size=n).astype(float), rng.integers(0, 101, size=n).astype(float)
    k4 = (idx >= k4_from).astype(int)
    # cone: ring size of the k = H ring of the current tercile grows by one per bar spent in it
    nH = np.zeros((3, n))
    cnt = np.zeros(3)
    for t in range(n):
        if t >= WARM_BAR + H:
            g = int(terc[t - H]) if np.isfinite(terc[t - H]) else -1
            if g >= 0:
                cnt[g] = min(cnt[g] + 1, 33 * H)
        nH[:, t] = cnt
    gi = np.where(np.isfinite(terc), terc, 0).astype(int)
    nT = nH[gi, idx]
    neff = np.where(np.isfinite(terc), nT / H, np.nan)
    status = np.where(~np.isfinite(terc), CONE_NONE, np.where(nT >= 25 * H, CONE_NORMAL,
                                                              np.where(nT >= 10 * H, CONE_PROV, CONE_U0)))
    live = np.isin(status, (CONE_PROV, CONE_NORMAL))
    if cone_from_ring:
        # the band SUT-R would show: Hazen q10/q90 of the k = H ring of the current tercile (same rule as f1_core)
        q10, q90 = np.full(n, np.nan), np.full(n, np.nan)
        ring = {gg: deque(maxlen=33 * H) for gg in (0, 1, 2)}
        for t in range(13, n):
            s = t - H
            if s >= 13 and np.isfinite(terc[s]):
                ring[int(terc[s])].append(close[t] - close[s])
            if live[t]:
                srt = sorted(ring[int(terc[t])])
                q10[t], q90[t] = VS.hazen(srt, 10), VS.hazen(srt, 90)
    else:
        zq = 1.2815515655446004 * math.sqrt(H) * cone_scale
        q10 = np.where(live, -zq, np.nan)
        q90 = np.where(live, zq, np.nan)
    if vstate is None:
        vs = np.where(idx < 600, VSTATE_WARMUP, (idx // 50) % 3)
    else:
        vs = np.asarray(vstate)

    def L(a, mask=None):
        a = np.asarray(a, dtype=float)
        if mask is not None:
            a = np.where(mask, a, np.nan)
        return [None if not np.isfinite(x) else float(x) for x in a]
    on = eng > 0
    rec = {
        "engine": eng.tolist(), "warm": warm.tolist(), "dataOK": eng.tolist(), "hH": [H] * n,
        "tgtUp": L(close + mu - 0.5, on), "tgtDn": L(close - md + 0.5, on), "dUp": L(mu - 0.5, on),
        "dDn": L(md - 0.5, on), "dsUp": L(dsu, on & (idx >= 200)), "dsDn": L(dsd, on & (idx >= 200)),
        "pPriorUp": L(pu, on), "pPriorDn": L(pdn, on), "pDispUp": L(pu, on), "pDispDn": L(pdn, on),
        "reachUp": L(pu, on & (k4 > 0)), "reachDn": L(pdn, on & (k4 > 0)), "k4On": k4.tolist(),
        "priorCell": [PRIOR_NONE] * n, "atr14": L(np.ones(n), idx >= 13), "terc": L(terc),
        "coneStatus": status.astype(int).tolist(), "nEffH": L(neff), "q10H": L(q10), "q90H": L(q90),
        "nH0": nH[0].astype(int).tolist(), "nH1": nH[1].astype(int).tolist(), "nH2": nH[2].astype(int).tolist(),
        "holeBar": [0] * n, "vState": vs.astype(int).tolist(), "covHat": [None] * n, "covN": [0] * n,
    }
    meta = {"symbol": symbol, "tf": str(tf_min), "H": H, "n": n, "firstTime": int(time[0]), "mode": "BALANCED",
            "sutr_version": "synthetic", "inputs": {"levelLearner": level_learner}}
    d = {"meta": meta, "records": rec, "ohlc": {"time": time.tolist(), "open": close.tolist(),
                                                "high": close.tolist(), "low": close.tolist(),
                                                "close": close.tolist()}}
    if vpdx:
        d["vpdx"] = synthetic_vpdx(d, mu, md, pu, pdn, terc, disp_shift=disp_shift, sess_defects=sess_defects,
                                   r7_bar=r7_bar)
        meta["m17_prior_cell"] = "arch"
    return d


#: The planted lifecycle episodes of synthetic_vpdx: (category, count); expected VP-D6 counts are these, with the
#: zone-kind pool rows excluded and the zone-kind watch episode counted (reclaimedK1).
SYN_LIFE = (("rejected", 50), ("reclaimedK1", 14), ("reclaimedK2", 6), ("failedBreakout", 13), ("acceptedHeld", 15),
            ("gap", 2), ("pending7b", 3), ("invalidated", 1))


def synthetic_vpdx(d: Dict[str, Any], mu: np.ndarray, md: np.ndarray, pu: np.ndarray, pdn: np.ndarray,
                   terc: np.ndarray, disp_shift: float = 0.0, sess_defects: bool = False,
                   r7_bar: Optional[int] = None) -> Dict[str, Any]:
    """The vpd export (ref/sutr_vpdx.py layout) of a synthetic_dump stream, with known answers:
    - probes: one per side per engine bar t in [13, n - H), the leading targets (d = m - 0.5, P = C_t +- d) with
      p_prior = the exact coin-walk reach probability (calibrated on walk 'coin'), p_disp = p_prior + disp_shift, y
      the strict trade-through on bars t+1..t+H; every 97th probe is a HOLE discard and every 89th a late one;
    - life: the SYN_LIFE episodes (L6 / L7 starts, L8 k = 1/2, L9 + L10 / L11, HOLE), plus 5 zone-kind pool rows
      (excluded) and one zone-kind watch episode reclaimed at k = 1 (counted);
    - sessions (60-minute charts): per day an aligned window 08:00-12:00 (src 4) and a straddled one 13:30-16:00
      (src 5); r7From = the time of r7_bar (default n // 2), k = 2, R7 intrabars (two 30-minute rows per chart bar,
      high = low = close) shipped from r7From; the straddled window is APPROX before r7From and EXACT after;
      sess_defects plants one EXACT straddled level before r7From and one wrong high (+5) after it;
    - bars: the F-34 triple at sigma 0.625 on a = d(T+), b = d(T-) (race_pi_grid), and the M20 push log of the k = H
      ring (z = C_t - C_{t-H}, A = 1, into the tercile of t - H), the same rings synthetic_dump's cone uses."""
    meta, rec, oh = d["meta"], d["records"], d["ohlc"]
    n, H = int(meta["n"]), int(meta["H"])
    time = np.asarray(oh["time"], dtype=np.int64)
    close = np.asarray(oh["close"], dtype=float)
    tf_min = int(meta["tf"])
    edges = (0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 6.0)
    hour = (time // 3600000) % 24
    sbk = np.where(hour < 7, 0, np.where(hour < 13, 1, np.where(hour < 21, 2, 3)))
    probes = []
    k = 0
    for t in range(13, n - H):
        for side, m, p in ((1, mu[t], pu[t]), (-1, md[t], pdn[t])):
            k += 1
            dd = float(m - 0.5)
            P = float(close[t] + side * dd)
            w = close[t + 1:t + H + 1]
            y = int(np.any(w > P)) if side > 0 else int(np.any(w < P))
            st = 2 if k % 97 == 0 else (1 if k % 89 == 0 else 0)
            g = None if not np.isfinite(terc[t]) else int(terc[t])
            probes.append((t + H, t, int(time[t]), side, int(np.digitize(dd, edges)), 0, 1000 + k, int(time[t]), P, dd,
                           float(p), float(np.clip(p + disp_shift, 0.001, 0.999)), g, int(sbk[t]), 1, st,
                           y if st == 0 else None, 0 if st != 1 else 401))
    life = []
    j = 0

    def ev(bar, kind, tk, rule, gap=0, kk=None, obj="pool"):
        life.append((bar, kind, tk, tk, 1, obj, rule, 4, 5, 0, gap, kk, None, None, 0))
    for cat, cnt in SYN_LIFE:
        for _ in range(cnt):
            b0, tk = 600 + 3 * j, 5000 + j
            j += 1
            if cat == "rejected":
                ev(b0, 0, tk, "L6")
            elif cat == "gap":
                ev(b0, 0, tk, "L6", gap=1)
            else:
                ev(b0, 0, tk, "L7")
                if cat in ("reclaimedK1", "reclaimedK2"):
                    ev(b0 + 1, 0, tk, "L8", kk=1 if cat == "reclaimedK1" else 2)
                elif cat in ("failedBreakout", "acceptedHeld"):
                    ev(b0 + 1, 0, tk, "L9")
                    ev(b0 + 2, 0, tk, "L10" if cat == "failedBreakout" else "L11")
                elif cat == "invalidated":
                    ev(b0 + 1, 0, tk, "HOLE")
    for z in range(5):                                       # zone-kind pool rows: excluded
        ev(1500 + z, 2, 9000 + z, "L6")
    ev(1510, 3, 9100, "L7", obj="watch")                     # zone-kind watch episode: counted
    ev(1511, 3, 9100, "L8", kk=1, obj="watch")
    sessions, ltf = [], []
    r7b = n // 2 if r7_bar is None else int(r7_bar)
    r7 = int(time[r7b]) if tf_min == 60 else None
    if tf_min == 60:
        for j_ in range(r7b, n):
            for h in (0, 1800000):
                ltf.append((int(time[j_]) + h, float(close[j_]), float(close[j_])))
        day0 = int(time[0]) // 86400000 * 86400000
        planted_exact = planted_wrong = False
        for dday in range(int((time[-1] - day0) // 86400000)):
            base = day0 + dday * 86400000
            for src, S, E in ((4, base + 8 * 3600000, base + 12 * 3600000),
                              (5, base + 13 * 3600000 + 1800000, base + 16 * 3600000)):
                fin = int(np.searchsorted(time, E, side="left"))
                if fin >= n:
                    continue
                inside = (time >= S) & (time + 3600000 <= E)
                strad = (time < E) & (time + 3600000 > S) & ~inside
                after = S >= r7
                hs = list(close[inside]) + list(close[strad])
                if not hs:
                    continue
                hv, lv = float(max(hs)), float(min(hs))
                ex = int(src == 4 or after)
                if sess_defects and not planted_exact and src == 5 and not after:
                    ex, planted_exact = 1, True
                if sess_defects and not planted_wrong and src == 4 and after:
                    hv, planted_wrong = hv + 5.0, True
                sessions.append((fin, src, S, E, hv, lv, ex))
    # bars: first-touch triple and the M20 push log
    a_, b_ = mu - 0.5, md - 0.5
    eng = np.asarray(rec["engine"]) > 0
    tt = np.flatnonzero(eng)
    up = race_pi_grid(a_[tt], b_[tt], H, np.array([SIGMA1]))[:, 0]
    dn = race_pi_grid(b_[tt], a_[tt], H, np.array([SIGMA1]))[:, 0]
    bars: Dict[str, list] = {f: [None] * n for f in ("ftA", "ftB", "ftPxUp", "ftPxDn", "ftUp", "ftDn", "ftNeither",
                                                     "ftPUp", "m20PushG", "m20PushZ")}
    for i, t in enumerate(tt):
        bars["ftA"][t], bars["ftB"][t] = float(a_[t]), float(b_[t])
        bars["ftPxUp"][t], bars["ftPxDn"][t] = float(close[t] + a_[t]), float(close[t] - b_[t])
        bars["ftUp"][t], bars["ftDn"][t] = float(up[i]), float(dn[i])
        bars["ftNeither"][t] = float(1.0 - up[i] - dn[i])
        bars["ftPUp"][t] = float(up[i] / (up[i] + dn[i]))
        s_ = t - H
        if s_ >= 13 and np.isfinite(terc[s_]):
            bars["m20PushG"][t], bars["m20PushZ"][t] = int(terc[s_]), float(close[t] - close[s_])
    vm = {"version": "synthetic", "m17_prior_cell": "arch", "H": H, "tfSec": tf_min * 60,
          "m20": {"W_g": 33 * H}, "probes": {"pendingAtEnd": 0, "issued": len(probes)},
          "life": {"zoneKinds": [2, 3, 4, 5]},
          "sessions": {"ltfMin": 30 if tf_min == 60 else tf_min, "k": 2 if tf_min == 60 else 1, "r7From": r7,
                       "intrabarsShipped": bool(ltf), "note": "synthetic"}}
    tables = {"probes": {"fields": ["bar", "bar0", "issueT", "side", "b", "kind", "keyTk", "formT", "P", "d", "pPrior",
                                    "pDisp", "g", "s", "role", "status", "y", "lag"], "rows": probes},
              "life": {"fields": ["bar", "kind", "keyTk", "formT", "side", "obj", "rule", "fromSt", "toSt", "label",
                                  "gap", "k", "j", "pen", "wasBest"], "rows": life},
              "sessions": {"fields": ["bar", "src", "startT", "endT", "high", "low", "exact"], "rows": sessions}}
    if ltf:
        tables["ltf"] = {"fields": ["time", "high", "low"], "rows": ltf}
    return {"meta": vm, "bars": bars, "tables": tables}


# =====================================================================================================================
# 10. CLI
# =====================================================================================================================

def _script_hashes() -> Dict[str, str]:
    out = {}
    for p in (os.path.abspath(__file__), os.path.join(HERE, "vpdstats.py"), os.path.join(VS.STATS_DIR, "apexstats.py")):
        if os.path.isfile(p):
            out[os.path.relpath(p, ROOT)] = _sha256(p)
    return out


def _out_paths(out: str) -> Tuple[str, str, str]:
    if out.endswith(".json"):
        d = os.path.dirname(os.path.abspath(out)) or "."
        base = os.path.splitext(os.path.basename(out))[0]
        return out, os.path.join(d, base + "_report.json"), os.path.join(d, base + "_report.md")
    return os.path.join(out, "vpd.json"), os.path.join(out, "vpd_report.json"), os.path.join(out, "vpd_report.md")


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, np.ndarray):
        return [_jsonable(v) for v in x.tolist()]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return v if math.isfinite(v) else None
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def write_outputs(out: str, rep: Dict[str, Any], header: Dict[str, Any], extra: Optional[Dict[str, Any]] = None
                  ) -> Tuple[str, str, str]:
    fj, rj, md = _out_paths(out)
    for p in (fj, rj, md):
        os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    fam = {"families": rep["families"], "header": header, "report": os.path.basename(rj)}
    if extra:
        fam.update(extra)
    with open(fj, "w") as f:
        json.dump(_jsonable(fam), f, indent=1)
    with open(rj, "w") as f:
        json.dump(_jsonable({"header": header, **{k: v for k, v in rep.items()}}), f, indent=1)
    with open(md, "w") as f:
        f.write(markdown(rep, header))
    return fj, rj, md


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--dumps", nargs="*", default=[], help="run_plain.py --dump files (.json/.json.gz) or --stream-dir "
                                                          "directories")
    ap.add_argument("--out", required=True, help="output directory, or a .json path (runner form)")
    ap.add_argument("--boot", type=int, default=2000, help="week-block bootstrap replicates (VP §5: >= 2000)")
    ap.add_argument("--seed", type=int, default=20261218)
    ap.add_argument("--ece-sims", type=int, default=500, help="calibrated streams for the ECE noise floor (P6-P1b: 500)")
    ap.add_argument("--slope-boot", type=int, default=200, help="bootstrap replicates for the calibration slope CI")
    ap.add_argument("--dry-run", action="store_true", help="synthetic plumbing only; reads no dump and no data")
    a = ap.parse_args(argv)
    argv_list = list(sys.argv[1:] if argv is None else argv)
    if not a.dumps and not a.dry_run and os.environ.get(DUMPS_ENV):
        # the phase6 runner's vpd slot passes only --out: the dumps can come from this variable (os.pathsep list)
        a.dumps = [x for x in os.environ[DUMPS_ENV].split(os.pathsep) if x]
        argv_list.append(f"[{DUMPS_ENV}={os.environ[DUMPS_ENV]}]")
    header: Dict[str, Any] = {"utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                              "tool": "vpd.py", "version": VERSION,
                              "command": shlex.join([sys.executable, "-I", os.path.relpath(__file__, ROOT)] + argv_list),
                              "python": platform.python_version(), "numpy": np.__version__,
                              "scipy": __import__("scipy").__version__, "scripts": _script_hashes(),
                              "vp": _vp_head_sha(), "B": a.boot, "seed": a.seed, "d11_cut_utc": "2026-12-17 00:00",
                              "runs": []}
    if a.dry_run:
        syn = [run_from_dict(synthetic_dump(2600, 20, 1, "coin"), "<synthetic coin>"),
               run_from_dict(synthetic_dump(2600, 20, 2, "gauss"), "<synthetic gauss>")]
        rep = analyse(syn, B=min(a.boot, 50), seed=a.seed, n_sim=20, slope_boot=0)
        header["runs"] = [r.header() for r in syn]
        header["dry_run"] = "synthetic plumbing only: no SUT-R dump and no data-lab file was read"
        ok = all("Traceback" not in str(v) for v in rep["families"].values())
        rep["families"] = OrderedDict((k, {"status": NOT_RUN, "reason": f"dry run (synthetic plumbing {'ok' if ok else 'FAILED'}; "
                                           f"synthetic status would be {v['status']})"})
                                      for k, v in rep["families"].items())
        paths = write_outputs(a.out, rep, header)
        print(f"vpd dry run: synthetic plumbing ok; wrote {paths[0]}")
        return 3
    if not a.dumps:
        rep = {"families": OrderedDict((k, {"status": NOT_RUN, "reason": "no --dumps given and APEX_VPD_DUMPS unset "
                                                                          "(SUT-R runs are Phase 6 inputs)"})
                                       for k in ("P6-F1", "VP-D1", "VP-D4", "VP-D-other", "S3.7-FORECAST",
                                                 "S5-PROTECT"))}
        fj, rj, md = _out_paths(a.out)
        os.makedirs(os.path.dirname(os.path.abspath(fj)), exist_ok=True)
        with open(fj, "w") as f:
            json.dump({"families": rep["families"], "header": header}, f, indent=1)
        print("vpd: no --dumps given: every family NOT RUN")
        return 3
    try:
        runs = [load_run(p).pack() for p in a.dumps]
    except (InputError, OSError, ValueError, json.JSONDecodeError) as e:
        print(f"vpd: input error: {e}", file=sys.stderr)
        return 4
    rep = analyse(runs, B=a.boot, seed=a.seed, n_sim=a.ece_sims, slope_boot=a.slope_boot)
    header["runs"] = [r.header() for r in runs]
    paths = write_outputs(a.out, rep, header)
    for k, v in rep["families"].items():
        print(f"{k:14s} {v['status']:8s} {v['reason'][:150]}")
    print(f"wrote {', '.join(paths)}")
    return exit_code(rep)


if __name__ == "__main__":
    sys.exit(main())
