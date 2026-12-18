#!/usr/bin/env python3
"""vpd: the VP-D, P6-F1 and §3.7 forecast analyser on SUT-R records (Phase 6 gap G8).

    $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps RUN1.json.gz RUN2.json.gz ... --out DIR
    $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps STREAM_DIR ... --out OUT.json     # runner form (a .json path)
    $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dry-run --out OUT.json                  # synthetic plumbing only
    APEX_VPD_DUMPS=RUN1.json.gz:RUN2.json.gz $PY -I .../vpd.py --out OUT.json        # the runner slot (no --dumps)

Inputs are SUT-R runs written by `ref/tests/run_plain.py --dump PATH` (records + meta + the run's OHLC; the
start-point checker's format, `tools/start_point_check.sutr_dump`) or `--stream-dir DIR` (records only: manifest.json
plus one pickle per field; no OHLC and no meta, so every family that needs prices reads NOT COMPUTABLE for it).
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

# What the families that read NOT COMPUTABLE would need (README "Fields SUT-R does not emit").
MISSING_PROBES = ("per-probe O5 records (issue bar, side, OE50 bucket, level or d, p_prior, p_disp, outcome y); "
                  "SUT-R M21 exports only per-bar aggregates (qH/qS/qE, sH/sS/sE, calN/calK/calS/calV/calDeff/calG)")
MISSING_LIFE = ("per-object lifecycle events (M06 LifeEvent: key, side, from/to state, label) for every pool object; "
                "lifeEvUp/lifeEvDn carry one event code per side per bar; E6's range table is not encoded here")
MISSING_SESS = ("session highs/lows per session, their EXACT/APPROX flag and r7From (DEV-63); the record has only "
                "sessIn")
MISSING_FT = ("the first-touch triple Pi(a,b;H), Pi(b,a;H), N and P_up per bar (M17 computes them on the last "
              "confirmed bar only, M17LastX / Debug)")
MISSING_RING = "the M20 ring values per bar (only q10H/q50H/q90H, nH0..nH2 and nEffH are exported)"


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
                 ohlc: Optional[Dict[str, Sequence[Any]]], kind: str, sha256: str = ""):
        self.name, self.path, self.kind, self.sha256 = name, path, kind, sha256
        self.raw, self.meta = records, dict(meta or {})
        self.n = len(next(iter(records.values()))) if records else 0
        self._cache: Dict[str, np.ndarray] = {}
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

    def header(self) -> Dict[str, Any]:
        keep = ("symbol", "tf", "H", "mode", "n", "firstTime", "sutr_version", "dsCount", "skip")
        h = {k: self.meta.get(k) for k in keep if k in self.meta}
        h.update({"name": self.name, "path": self.path, "kind": self.kind, "sha256": self.sha256, "bars": self.n,
                  "levelLearner": (self.meta.get("inputs") or {}).get("levelLearner")})
        if self.ohlc is not None and self.n:
            h["first_bar_utc"] = _utc(self.ohlc["time"][0])
            h["last_bar_utc"] = _utc(self.ohlc["time"][-1])
            h["d11_bars"] = int(np.sum(self.ohlc["time"] >= D11_CUT_MS))
        return h


def _utc(ms) -> str:
    return datetime.datetime.fromtimestamp(int(ms) / 1000.0, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")


def _read_stream_dir(path: str) -> Tuple[Dict[str, list], Dict[str, Any]]:
    """run_plain.py --stream-dir layout: manifest.json {fields: [{name, file, n}], plots, chunk, sutr_version} and one
    file per field holding pickled chunks (lists) appended in bar order (run_plain.StreamField)."""
    with open(os.path.join(path, "manifest.json")) as f:
        man = json.load(f)
    rec: Dict[str, list] = {}
    for x in man["fields"]:
        vals: list = []
        fp = os.path.join(path, x["file"])
        if os.path.exists(fp):
            with open(fp, "rb") as fh:
                while True:
                    try:
                        vals.extend(pickle.load(fh))
                    except EOFError:
                        break
        if len(vals) != int(x["n"]):
            raise InputError(f"{fp}: {len(vals)} values, manifest says {x['n']}")
        rec[x["name"]] = vals
    return rec, {"sutr_version": man.get("sutr_version")}


def load_run(path: str) -> Run:
    _refuse_data_lab(path)
    if os.path.isdir(path):
        if not os.path.isfile(os.path.join(path, "manifest.json")):
            raise InputError(f"{path}: a directory without manifest.json (not a --stream-dir run)")
        rec, meta = _read_stream_dir(path)
        return Run(os.path.basename(os.path.normpath(path)), path, rec, meta, None, "stream-dir", _sha256(path))
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        d = json.load(fh)
    if "records" not in d:
        raise InputError(f"{path}: no 'records' (not a run_plain.py --dump file)")
    return run_from_dict(d, path, _sha256(path))


def run_from_dict(d: Dict[str, Any], path: str = "<memory>", sha: str = "") -> Run:
    meta = d.get("meta") or {}
    tag = f"{meta.get('symbol', '?')}_{meta.get('tf', '?')}_H{meta.get('H', '?')}"
    return Run(tag, path, d["records"], meta, d.get("ohlc"), "dump", sha)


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
    """Bar-level leading targets of both sides (VP-D1; §3.7 O1): on every engine bar, each side whose displayed
    target exists gives one observation (t, side, level, d, DS, p_prior, p_disp, reach, k4On), with the O1 label
    (strict trade-through within H; censored at the end of the data)."""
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
    LRs; CRPS (NOT RUN: the ring values are not exported)."""
    out: Dict[str, Any] = {"coverage": [], "v12": [],
                           "crps": f"{NOT_RUN} (field missing: {MISSING_RING}; DEV-69: NOT RUN for that dataset)"}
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


def not_computable_families() -> Dict[str, Dict[str, Any]]:
    return {
        "VP-D2": {"vp": "§3.5 VP-D2; DEV-69 V-9 (d >= 3 ATR bucket, CME 1h NONE cell by UTC hour and F-49 session, "
                        "vState/g split); DEV-70 (D11)",
                  "status": _nc([MISSING_PROBES]),
                  "would_compute": "CITL, slope, ECE of p_prior on O5 probes per dataset / tercile / session; the "
                                   "RESEARCH cell's CITL vs E3 B.7's ±4.3 pp band (vpdstats.prob_metrics on (p, y))"},
        "VP-D3": {"vp": "§3.5 VP-D3; DEV-69 V-9 (per OE50 bucket, MATH F-49)", "status": _nc([MISSING_PROBES]),
                  "would_compute": "log loss of p_disp vs p_prior on O5, per OE50 bucket"},
        "VP-D6": {"vp": "§3.5 VP-D6 = DOL-P5 (DEV-67)", "status": _nc([MISSING_LIFE]),
                  "would_compute": "shares rejected / reclaimed / accepted / consumed per TF vs E6's ranges"},
        "VP-D7": {"vp": "§3.5 VP-D7; DEV-63", "status": _nc([MISSING_SESS]),
                  "would_compute": "session H/L vs a reference; 0 errors at or after r7From; 0 EXACT bars before it"},
        "VP-D12": {"vp": "§3.5 VP-D12; DEV-69 CR-2 (prequential sigma-scale arm)", "status": _nc([MISSING_FT]),
                   "would_compute": "calibration of P_up against O2a and of 'neither within H'; the F-34(c_t) arm"},
    }


# =====================================================================================================================
# 7. §3.7 forecast metrics, path vs random walk, ablation
# =====================================================================================================================

def section37(runs: List[Run], origins: Dict[str, Dict[str, np.ndarray]], B: int, seed: int, n_sim: int,
              slope_boot: int, flags37: List[Dict[str, Any]], all_runs: Optional[List[Run]] = None) -> Dict[str, Any]:
    res: Dict[str, Any] = {"vp": "§3.7 (forecast metrics + ablation; DEV-56: trade baselines out of scope); DEV-69 V-12",
                           "o1": [], "o5": {"status": _nc([MISSING_PROBES])}, "path": [], "ablation": [],
                           "not_computable": []}
    pooled: Dict[str, List[np.ndarray]] = {"pp": [], "pd": [], "rch": [], "y": [], "w": [], "k4": []}
    for run in runs:
        miss = run.missing(TARGET_FIELDS + ("pPriorUp", "pPriorDn", "pDispUp", "pDispDn"), need_ohlc=True)
        if miss:
            res["not_computable"].append({"dataset": run.name, "status": _nc(miss)})
            continue
        o = target_obs(run)
        ok = np.isfinite(o["y"])
        row: Dict[str, Any] = {"dataset": run.name, "H": run.H, "outcome": "O1 (displayed target traded through "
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
    res["ablation"] = ablation(all_runs if all_runs is not None else runs, B, seed)
    parts = ["O5 metrics " + res["o5"]["status"], "O6 CRPS " + res["o6"]["crps"]]
    if not pooled["y"]:
        res["status"] = res["not_computable"][0]["status"] if res["not_computable"] else f"{NOT_RUN} (no dataset)"
    else:
        res["status"] = f"{NOT_RUN} (partial: O1, O6 coverage, V-12 LR tests, path and ablation reported; " + \
                        "; ".join(parts) + ")"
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
    in arm A minus arm B, on the (bar, side) pairs whose displayed target is the same price in both arms; interval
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
    rep.update(not_computable_families())
    rep["S3.7"] = section37(runs, origins, B, seed, n_sim, slope_boot, flags37, all_runs)
    rep["run_roles"] = roles
    rep["bh_vpd"] = apply_bh(flags)
    rep["bh_s37"] = apply_bh(flags37)
    rep["S5"] = audit_s5(rep)
    other = ("VP-D2", "VP-D3", "VP-D5", "VP-D6", "VP-D7", "VP-D9", "VP-D10", "VP-D12")
    nc = [k for k in other if not str(rep[k]["status"]).startswith(REPORTED)]
    fam = OrderedDict()
    for k in ("P6-F1", "VP-D1", "VP-D4"):
        fam[k] = {"status": _runner_status(rep[k]["status"]), "reason": str(rep[k]["status"])[:600]}
    fam["VP-D-other"] = {"status": NOT_RUN if nc else PASS,
                         "reason": ("report-only members; not complete: " + "; ".join(
                             f"{k} {str(rep[k]['status'])[:120]}" for k in nc)) if nc else
                         "report-only members all reported (no pass rule)"}
    fam["S3.7-FORECAST"] = {"status": _runner_status(rep["S3.7"]["status"]),
                            "reason": str(rep["S3.7"]["status"])[:600]}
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
                   increments: Optional[np.ndarray] = None) -> Dict[str, Any]:
    """A SUT-R-shaped dump (meta, records, ohlc) of a synthetic stream with KNOWN answers (no SUT-R run, no data):
    - walk 'coin': closes a simple +-1 random walk (high = low = close); targets at C_t +- (m - 0.5), m in 1..8, so
      a strict trade-through within H happens iff the walk's max (min) reaches +-m, whose exact probability is
      coin_reach_prob: p_prior = p_disp = reach = that value (+ p_shift) is perfectly calibrated when p_shift = 0;
    - walk 'gauss': Gaussian N(0, 1) increments; the cone band q10H/q90H = +-1.2815516 sqrt(H) * cone_scale
      (A = 1), so the self-check coverage is 0.80 at cone_scale 1; cone_from_ring instead sets the band to the
      Hazen q10/q90 of the rebuilt k = H ring (what SUT-R M20 shows), so P6-F1's ring cross-check holds;
    - increments: explicit per-bar close changes (e.g. a drift, for the P6-F1 'anchors only' case);
    - DS = 100 - 12 (m - 0.5) (monotone in distance) when ds_informative, else uniform noise;
    - terc cycles in blocks of 200 bars from bar 513; status PROVISIONAL from 513, NORMAL once 25H windows exist."""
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
    return {"meta": meta, "records": rec, "ohlc": {"time": time.tolist(), "open": close.tolist(),
                                                   "high": close.tolist(), "low": close.tolist(),
                                                   "close": close.tolist()}}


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
        runs = [load_run(p) for p in a.dumps]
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
