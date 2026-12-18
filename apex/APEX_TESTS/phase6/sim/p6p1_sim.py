"""P6-P1 / P6-P1b simulator: availability and false-label rate of the exact K4 gate (SUT-R M21) on synthetic streams.

VALIDATION_PLAN §3.4 P6-P1 and P6-P1b (frozen), Falsifier W4 as amended by DEV-61 (R-113: W_cal = max(input, 100 H)),
§2.3 as amended by DEV-56 (P6-P1 is the only pre-registered adjustment), §5 items 5 and 15; AC-11; ARCH §10; MATH
F-48 / F-53. VP §7 names apex/APEX_TESTS/phase6/sim/ as the home of this simulator, its truth table and its seeds.

Engine: SUT-R M21 (apex/APEX_TESTS/phase6/ref/sutr_calibration.py), driven through its public step API only:
init_m21, series_m21, resolve_m21 (E2) and issue_m21 (E15), with the M01 / M09 / M12 / M17 inputs it reads built
here from the synthetic stream (README "Engine harness"). The gate is not re-implemented. Two things read M21's own
exported gate statistics (M21StateX.lastGate) and are labelled as comparators: the control gate (clauses (e) / (e')
as "no proven bias", the first ARCH text, never shipped) and the P6-P1b ECE veto (ECE_obs = M21's F-54 readout).

Synthetic stream (VP §3.4): 1h bars, Gaussian close increments 0.625 A per bar, 12 Brownian-bridge sub-steps per bar
for the high and the low; A switches between three levels by a persistent Markov chain (the level index is the
tercile g); a 4-bucket session clock from the bar's UTC hour; at every issue bar each (side, bucket) cell is occupied
with probability occ[side, b] at a distance uniform inside the bucket; truth p_true(d, H | g) from a Monte Carlo of
the same simulator; p_prior = clamp(p_true + delta, 0.01, 0.99) per pattern (patterns.py); OE50 runs as built.

Usage (APEX venv python, -I):
    p6p1_sim.py run --out DIR [--H 60] [--bars 2000] [--seeds 1-20] [--patterns all] [--jobs 4]
                    [--wcal-input N] [--off 0.06] [--truth-paths 200000] [--full]
    p6p1_sim.py w4  --out DIR [...same...]       the W4 grid (W_cal input x off-threshold), seeds 1-500 vs 501-1000
    p6p1_sim.py report --out DIR                 aggregate streams.jsonl (resumable; prints the tables)
    p6p1_sim.py occupancy --out DIR --symbol NQ --tf 1h --bars 2000
                                                 (side, bucket) occupancy measured by SUT-R on a real window
A run larger than the SMOKE size (20 streams x 2,000 bars per pattern) needs --full: that is Phase 6's pre-registered
run, which the builder never starts.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import sys
import time
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, "..", "ref"))
APEXSTATS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "python"))
for _p in (HERE, REF, APEXSTATS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import patterns as PT  # noqa: E402
import sutr_calibration as C  # noqa: E402  (read-only import; the engine)
import sutr_types as T  # noqa: E402
import apexstats as AS  # noqa: E402

S12 = C.S12          # the Phase 5 statistics module M21 imports (DELTA_ON / DELTA_OFF, u_cs, ECE bins)

SIM_VERSION = "1.0.0"
TF_SEC = 3600
TF_MS = TF_SEC * 1000
SIGMA = 0.625                     # close increment sd per bar, in A
NSUB = 12                         # Brownian-bridge sub-steps per bar
LEVELS = (0.5, 1.0, 2.0)          # A levels (tercile g = 0, 1, 2)
P_SWITCH = 1.0 / 200.0            # per-bar switch probability of the level chain (mean dwell 200 bars)
T0_MS = 1704067200000             # 2024-01-01 00:00 UTC (a Monday); bar i opens at T0 + i h
PRICE0 = 10000.0
SMOKE_STREAMS, SMOKE_BARS = 20, 2000
STREAM_SEED = 6061                # master seed: stream s uses default_rng([STREAM_SEED, s, k])
TRUTH_SEED = 20261218
ECE0_SIMS = 500
TRUTH_PATHS_MIN = 1_000_000       # VP §5 item 15: the truth table of any run above SMOKE size uses >= 10^6 paths
VETO_THR = 0.05
FL_THR = 0.05                     # false label: |CITL_true| > 0.05
FL_EPS = 1e-12                    # float guard: a mean exactly at 0.05 (e.g. 28 x -0.10 over 56) is not > 0.05
AVAIL_AT = (5000, 10000, 20000)
W4_INPUTS = (5000, 10000, 20000)
W4_OFFS = (0.05, 0.06, 0.07)
W4_LAMBDA = 49.0                  # W4 utility per seed: availability - 49 x (share of decisive patterns false-labelled)
N_GRP = 8                         # CITL groups: all, g0..g2, s0..s3


def session_bucket(hour: np.ndarray) -> np.ndarray:
    """4-bucket session clock by UTC hour (T.SB_*): Asia 00-05, London 06-10, NY 11-20, other 21-23
    (shares 25 / 21 / 42 / 12.5 %)."""
    h = np.asarray(hour)
    return np.where(h < 6, T.SB_ASIA, np.where(h < 11, T.SB_LONDON, np.where(h < 21, T.SB_NY, T.SB_OTHER))).astype(int)


# =====================================================================================================================
# The price process (one generator for the streams and the truth Monte Carlo)
# =====================================================================================================================
def markov_levels(n: int, rng: np.random.Generator, s0: Optional[int] = None, p_switch: float = P_SWITCH,
                  k: int = 3) -> np.ndarray:
    """A persistent k-state chain: each bar keeps the previous state with probability 1 - p_switch, else moves to one
    of the other k - 1 states uniformly. s0 None -> uniform start (the stationary law)."""
    st = np.empty(n, dtype=np.int64)
    st[0] = rng.integers(k) if s0 is None else int(s0)
    sw = rng.random(n) < p_switch
    nxt = rng.integers(1, k, n)
    for i in range(1, n):
        st[i] = (st[i - 1] + nxt[i]) % k if sw[i] else st[i - 1]
    return st


def bridge_bars(sd: np.ndarray, rng: np.random.Generator, nsub: int = NSUB) -> Tuple[np.ndarray, np.ndarray]:
    """Bars with close increment N(0, sd^2) and `nsub` Brownian-bridge sub-steps between open and close.
    sd: (..., nbar). Returns (dC, sub) with sub (..., nbar, nsub): the sub-step points relative to the bar's open,
    sub[..., -1] = dC (the bridge is pinned at the close)."""
    sd = np.asarray(sd, dtype=np.float64)
    dC = rng.standard_normal(sd.shape) * sd
    W = np.cumsum(rng.standard_normal(sd.shape + (nsub,)) * (sd / math.sqrt(nsub))[..., None], axis=-1)
    frac = np.arange(1, nsub + 1, dtype=np.float64) / nsub
    sub = W - frac * W[..., -1:] + frac * dC[..., None]
    return dC, sub


@dataclass
class Stream:
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    g: np.ndarray            # level index = tercile
    A: np.ndarray            # level value (the sim's ATR unit)
    sess: np.ndarray
    time: np.ndarray


def gen_stream(seed: int, n: int, levels: Sequence[float] = LEVELS, p_switch: float = P_SWITCH) -> Stream:
    rng = np.random.default_rng([STREAM_SEED, int(seed), 0])
    g = markov_levels(n, rng, None, p_switch, len(levels))
    A = np.asarray(levels, dtype=np.float64)[g]
    dC, sub = bridge_bars(SIGMA * A, rng)
    dC[0] = 0.0
    sub[0] = 0.0
    close = PRICE0 + np.cumsum(dC)
    opn = np.concatenate([[PRICE0], close[:-1]])
    high = np.maximum(opn, (opn[:, None] + sub).max(axis=1))
    low = np.minimum(opn, (opn[:, None] + sub).min(axis=1))
    tm = T0_MS + np.arange(n, dtype=np.int64) * TF_MS
    sess = session_bucket((tm // 3_600_000) % 24)
    return Stream(opn, high, low, close, g, A, sess, tm)


# =====================================================================================================================
# Truth table p_true(d, H | g): Monte Carlo of the same simulator
# =====================================================================================================================
D_GRID = np.round(np.arange(0.25, 6.0 + 1e-9, 0.0025), 6)


def truth_mc(H: int, paths: int, seed: int = TRUTH_SEED, levels: Sequence[float] = LEVELS,
             p_switch: float = P_SWITCH, chunk: int = 4000) -> np.ndarray:
    """(3, len(D_GRID)) table: P(max high over bars t+1..t+H > C_t + d A_t | g_t) (strict, as M21's O5 rule), the
    up- and down-excursions pooled by symmetry (2 x paths samples per level)."""
    lv = np.asarray(levels, dtype=np.float64)
    k = len(lv)
    out = np.zeros((k, len(D_GRID)))
    edges = np.concatenate([[-np.inf], D_GRID, [np.inf]])
    for s0 in range(k):
        rng = np.random.default_rng([int(seed), int(H), s0])
        cnt = np.zeros(len(edges) - 1)
        done = 0
        while done < paths:
            m = min(chunk, paths - done)
            st = np.empty((m, H), dtype=np.int64)
            cur = np.full(m, s0)
            for j in range(H):
                sw = rng.random(m) < p_switch
                nx = rng.integers(1, k, m)
                cur = np.where(sw, (cur + nx) % k, cur)
                st[:, j] = cur
            dC, sub = bridge_bars(SIGMA * lv[st], rng)
            base = np.concatenate([np.zeros((m, 1)), np.cumsum(dC, axis=1)[:, :-1]], axis=1)
            pts = (base[:, :, None] + sub).reshape(m, -1) / lv[s0]
            U, D = pts.max(axis=1), -pts.min(axis=1)
            cnt += np.histogram(np.concatenate([U, D]), bins=edges)[0]
            done += m
        tot = cnt.sum()
        # number of samples > D_GRID[j] = counts of bins j+1 .. end (bin j+1 = [D_GRID[j], D_GRID[j+1]))
        gt = tot - np.cumsum(cnt)[:-1]
        out[s0] = gt / tot
    return out


def truth_path(out_dir: str, H: int, paths: int) -> str:
    return os.path.join(out_dir, f"truth_H{H}_P{paths}_S{TRUTH_SEED}.npy")


def load_or_build_truth(out_dir: str, H: int, paths: int, log=print) -> Tuple[np.ndarray, str]:
    """The truth table, cached with its SHA-256 (VP §5 item 15: >= 10^6 paths for the decisive run)."""
    os.makedirs(out_dir, exist_ok=True)
    p = truth_path(out_dir, H, paths)
    if os.path.exists(p):
        tab = np.load(p)
    else:
        t0 = time.time()
        log(f"truth table: H {H}, {paths} paths per level ... ")
        tab = truth_mc(H, paths)
        np.save(p, tab)
        log(f"  done in {time.time() - t0:.1f} s -> {p}")
    sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
    meta = {"file": os.path.basename(p), "sha256": sha, "H": H, "paths_per_level": paths, "seed": TRUTH_SEED,
            "levels": LEVELS, "p_switch": P_SWITCH, "sigma": SIGMA, "nsub": NSUB, "d_grid": [0.25, 6.0, 0.0025],
            "label": "SMOKE" if paths < 1_000_000 else "DECISIVE (>= 10^6 paths)"}
    with open(p + ".json", "w") as f:
        json.dump(meta, f, indent=1)
    return tab, sha


def p_true_of(tab: np.ndarray, g: int, d: float) -> float:
    return float(np.interp(d, D_GRID, tab[int(g)]))


# =====================================================================================================================
# Configuration and the off-threshold hook
# =====================================================================================================================
@dataclass(frozen=True)
class Config:
    H: int = 60
    wcal_input: Optional[int] = None     # None = Auto; else Custom input (R-113: effective max(input, 100 H))
    off: float = 0.06                    # off-hysteresis threshold (S12.DELTA_OFF as built)

    @property
    def hc(self) -> T.HorizonConst:
        if self.wcal_input is None:
            return T.derive_constants(self.H, TF_SEC, 1.0, None, "Auto")
        return T.derive_constants(self.H, TF_SEC, 1.0, int(self.wcal_input), "Custom")

    @property
    def cid(self) -> str:
        """Configuration identity at the EFFECTIVE window (DEV-61: coinciding cells are one configuration)."""
        return f"H{self.H}_W{self.hc.W_cal}_off{self.off:.2f}"


@contextlib.contextmanager
def off_threshold(off: float):
    """W4 hook: M21's off-hysteresis threshold is the module constant S12.DELTA_OFF (ARCH §10.5: 0.06), read at call
    time by sutr_calibration.evaluate_gate. SUT-R exposes no scenario switch for it (change request CR-SIM-1), so the
    W4 grid sets the constant for the duration of one stream in the worker process and restores it."""
    old = S12.DELTA_OFF
    S12.DELTA_OFF = float(off)
    try:
        yield
    finally:
        S12.DELTA_OFF = old


def load_occupancy(path: Optional[str]) -> Dict[Tuple[int, int], float]:
    """occ[(side, b)]; default 1.0 for all 14 cells (placeholder until SUT-R's D1/D2 measurement exists)."""
    occ = {(s, b): 1.0 for s in (1, -1) for b in range(1, 8)}
    if path:
        raw = json.load(open(path))
        cells = raw.get("occupancy", raw)
        for k, v in cells.items():
            s, b = (int(x) for x in k.split(","))
            if (s, b) not in occ:
                raise ValueError(f"occupancy cell {k!r} is not a (side, bucket) cell")
            v = float(v)
            if not (0.0 <= v <= 1.0):       # NaN (an unmeasured cell) fails here too: never silently 0
                raise ValueError(f"occupancy {k!r} = {v!r} is not a share in [0, 1]")
            occ[(s, b)] = v
    return occ


def measure_occupancy(symbol: str, tf: str, bars: int, log=print) -> Dict[str, Any]:
    """VP §3.4: the (side, bucket) occupancy measured by SUT-R on real data: the share of M21 issue bars at which
    M17 hands M21 a probe candidate in each cell. Runs the full SUT-R engine (sutr_engine.run_df) with M21 replaced by
    a pass-through wrapper that records bo.m17.probeCands at E15 (the provider-override mechanism of
    sutr_engine.Registry; M21 itself runs unchanged). Data: refcommon.load((symbol, tf), bars) (the harness loader)."""
    import types
    P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
    if P5 not in sys.path:
        sys.path.insert(0, P5)
    import refcommon as rc
    import sutr_engine as E
    cnt = {(s, b): 0 for s in (1, -1) for b in range(1, 8)}
    nb = [0]
    wrap = types.ModuleType("sutr_calibration")
    wrap.__dict__.update({k: v for k, v in C.__dict__.items() if not k.startswith("__")})

    def issue(ctx, es, bar, bo):
        out = C.issue_m21(ctx, es, bar, bo)
        if out.issueBar:
            nb[0] += 1
            for k in (bo.m17.probeCands or {}):
                cnt[(int(k[0]), int(k[1]))] += 1
        return out
    wrap.issue_m21 = issue
    df = rc.load((symbol, tf), bars=bars)
    t0 = time.time()
    E.run_df(df, symbol, {"1h": "60", "5m": "5", "15m": "15"}.get(tf, tf), providers={"sutr_calibration": wrap})
    occ = {f"{s},{b}": (cnt[(s, b)] / nb[0] if nb[0] else math.nan) for (s, b) in cnt}
    res = {"occupancy": occ, "issue_bars": nb[0], "symbol": symbol, "tf": tf, "bars": bars,
           "data": df.attrs.get("input", {}), "secs": round(time.time() - t0, 1),
           "label": "SMOKE (one window; not the D1/D2 measurement)"}
    log(json.dumps({k: v for k, v in res.items() if k != "data"}))
    return res


# =====================================================================================================================
# One stream through M21
# =====================================================================================================================
def _ctx(st: Stream, cfg: Config) -> T.RunContext:
    n = len(st.close)
    ctx = T.RunContext(n=n, tf="60", tfSec=TF_SEC, tfMs=TF_MS, sym=T.SYMBOL_PRESETS["BTC"], inputs=T.Inputs(),
                       mode=int(T.Mode.BALANCED), H=cfg.H, hNote="P6-P1 sim", hc=cfg.hc, time=st.time,
                       closeTime=st.time + TF_MS - 1, open=st.open, high=st.high, low=st.low, close=st.close,
                       volume=np.full(n, np.nan), confirmed=np.ones(n, dtype=bool), scenario={})
    ctx.series["holeBar"] = np.zeros(n, dtype=bool)
    ctx.series["m09_terc"] = st.g.astype(np.float64)
    ctx.series["warm"] = np.arange(n) >= T.WARMUP_BARS
    ctx.series.update(C.series_m21(ctx))
    return ctx


def ece_binned(p: np.ndarray, y: np.ndarray, bins: int = 10) -> float:
    """F-54 ECE: sum_k (n_k / n) |ybar_k - pbar_k| = sum_k |sum_{i in k} (y_i - p_i)| / n; bins floor(10 p)."""
    p = np.asarray(p, dtype=np.float64)
    k = np.minimum(np.floor(p * bins), bins - 1).astype(np.int64)
    r = np.asarray(y, dtype=np.float64) - p
    return float(np.abs(np.bincount(k, r, bins)).sum() / len(p)) if len(p) else math.nan


def ece0_median(p: np.ndarray, rng: np.random.Generator, sims: int = ECE0_SIMS, bins: int = 10,
                chunk: int = 50) -> float:
    """VP P6-P1b: ECE_0 = median ECE of `sims` perfectly calibrated streams with the same displayed values
    (y ~ Bernoulli(p_hat)), the same 10 bins and n."""
    p = np.asarray(p, dtype=np.float64)
    n = len(p)
    if n == 0:
        return math.nan
    k = np.minimum(np.floor(p * bins), bins - 1).astype(np.int64)
    order = np.argsort(k, kind="stable")
    ps, ks = p[order], k[order]
    starts = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]])
    vals = []
    done = 0
    while done < sims:
        m = min(chunk, sims - done)
        r = (rng.random((m, n)) < ps).astype(np.float64) - ps
        vals.append(np.abs(np.add.reduceat(r, starts, axis=1)).sum(axis=1) / n)
        done += m
    return float(np.median(np.concatenate(vals)))


def mcnemar_exact(b: int, c: int) -> float:
    """Exact (binomial) McNemar test on the discordant pairs b, c: two-sided p of Binomial(b + c, 1/2)."""
    if b + c == 0:
        return 1.0
    return float(AS.binomial_test(int(b), int(b + c), 0.5, "two-sided"))


def citl_over(n: float, s: float) -> bool:
    """VP P6-P1 false-label test of one cell: n > 0 records and |CITL_true| = |s / n| > 0.05 (strict). The sum s is
    accumulated in floating point, so a mean exactly at the threshold can land 1 ulp above it; FL_EPS keeps the
    strict comparison of the exact value (a cell with no record is not tested)."""
    return bool(n > 0 and abs(s) / n - FL_THR > FL_EPS)


def control_step(g: Dict[str, Any], prev: bool, sess_applies: bool) -> bool:
    """CONTROL (never shipped): ARCH's first §10.5 text, clauses (e) / (e') as "no PROVEN bias in the current cell"
    (|S_c|/n_c - u(V_c)/n_c > 0.05 blocks; na variance does not), the other clauses and the hysteresis taken from
    M21's own evaluation of this bar (lastGate). rt_math_gate_sim.py Part 2 form, run per resolution bar."""
    def proven(n, S, V):
        n, S, V = float(n), float(S), float(V)
        return n > 0 and V == V and abs(S) / n - S12.u_cs(V) / n > S12.DELTA_ON
    e_pr = proven(g["n_g"], g["S_g"], g["V_g"])
    e2_pr = proven(g["n_s"], g["S_s"], g["V_s"]) if sess_applies else False
    on_now = bool(g["a"] and g["c"] and g["d"] and g["f"] and not e_pr and not e2_pr)
    hold = bool(g["a"] and g["c_hold"] and g["d_hold"] and g["f"] and not e_pr and not e2_pr)
    return hold if prev else on_now


@dataclass
class StreamResult:
    key: str
    cid: str
    pattern: str
    seed: int
    bars: int
    H: int
    W_cal: int
    W_blk: float
    off: float
    fl_first: int = -1            # first resolution bar with a false label (gate ON, |CITL_true| > 0.05), -1 none
    flv_first: int = -1           # same with the P6-P1b veto applied
    flc_first: int = -1           # CONTROL gate (first ARCH text)
    flc_final: bool = False       # CONTROL: ON with the current cell off at the last resolution bar (rt_math form)
    fl_final: bool = False
    on_final: bool = False
    ctrl_on_final: bool = False
    veto_first: int = -1          # first resolution bar where the veto fired while the gate was ON
    res_bars: int = 0
    on_bars: int = 0
    first_on: int = -1
    avail: Dict[str, List[int]] = field(default_factory=dict)   # N -> [resolution bars >= W_cal, ON, ON and not veto]
    fl_by_cell: Dict[str, int] = field(default_factory=dict)    # which test fired first: all / terc / sess
    issued: int = 0
    resolved: int = 0
    gate_evals: int = 0
    citl_end: List[float] = field(default_factory=list)         # CITL_true at the end: all, g0..2, s0..3
    secs: float = 0.0


def run_stream(cfg: Config, pat: PT.Pattern, seed: int, bars: int, tab: np.ndarray,
               occ: Optional[Dict[Tuple[int, int], float]] = None, role1: str = "random",
               veto: bool = True, control: bool = True) -> StreamResult:
    t_start = time.time()
    occ = occ or load_occupancy(None)
    st = gen_stream(seed, bars)
    ctx = _ctx(st, cfg)
    hc = ctx.hc
    es = T.EngineState(m21=C.init_m21(ctx))
    m21 = C.state_of(es)
    rng_c = np.random.default_rng([STREAM_SEED, int(seed), 1])      # candidates: the same across patterns / configs
    rng_e = np.random.default_rng([STREAM_SEED, int(seed), 2])      # ECE_0 simulations
    edges = T.BUCKET_EDGES
    cells = [(s, b) for s in (1, -1) for b in range(1, 8)]
    occ_v = np.array([occ[c] for c in cells])
    truth_by_key: Dict[Any, float] = {}
    blk_sum: Dict[int, np.ndarray] = {}      # block idx -> (N_GRP, 2): [count, sum(p_true - p_disp)]
    blk_p: Dict[int, List[float]] = {}       # block idx -> p_disp of its records (ECE_0)
    W_blkTau = m21.W_blkTau
    res = StreamResult(key="", cid=cfg.cid, pattern=pat.name, seed=int(seed), bars=int(bars), H=cfg.H,
                       W_cal=int(hc.W_cal), W_blk=float(hc.W_blk), off=float(cfg.off))
    res.key = f"{res.cid}|{pat.name}|{seed}|{bars}"
    avail_at = sorted(set([a for a in AVAIL_AT if a <= bars] + [bars]))
    av = {N: [0, 0, 0] for N in avail_at}
    ctrl_on = False
    ece0_cache: Tuple[Any, float] = (None, math.nan)
    keyc = 0
    last_bad = False
    with off_threshold(cfg.off):
        for i in range(bars):
            bar = T.BarView(ctx, i)
            bo = T.BarOutputs(i=i)
            bo.m01 = T.M01Out(warm=bool(i >= T.WARMUP_BARS), integInH=False, integShareH=0.0)
            bo.m12 = T.M12Out(sessBucket=int(st.sess[i]))
            bo.m09 = T.M09Out(g=int(st.g[i]))
            r = C.resolve_m21(ctx, es, bar, bo)
            for rec in r.records:
                pr = rec.probe
                pt = truth_by_key.pop(pr.key)
                if rec.status != C.STATUS_KEPT:
                    continue
                idx = int(pr.tau0) // W_blkTau
                a = blk_sum.get(idx)
                if a is None:
                    a = blk_sum[idx] = np.zeros((N_GRP, 2))
                    blk_p[idx] = []
                e = pt - float(pr.pDisp)
                for gi in (0, 1 + int(pr.g), 4 + int(pr.s)):
                    a[gi, 0] += 1.0
                    a[gi, 1] += e
                blk_p[idx].append(float(pr.pDisp))
            if r.updated:
                res.gate_evals += 1
                ring_ids = [b.idx for b in m21.ring]
                lo = ring_ids[0] if ring_ids else 1 << 62
                for k_ in [k_ for k_ in blk_sum if k_ < lo or k_ not in set(ring_ids)]:
                    del blk_sum[k_]
                    del blk_p[k_]
                W = sum((blk_sum[k_] for k_ in ring_ids if k_ in blk_sum), np.zeros((N_GRP, 2)))
                gt, sb = int(st.g[i]), int(st.sess[i])
                bad_all = citl_over(W[0, 0], W[0, 1])
                bad_g = citl_over(W[1 + gt, 0], W[1 + gt, 1])
                bad_s = citl_over(W[4 + sb, 0], W[4 + sb, 1])
                bad = bool(bad_all or bad_g or bad_s)
                on = bool(r.k4On)
                vetoed = False
                if veto and on:
                    sig = (tuple(ring_ids), m21.G)
                    if ece0_cache[0] != sig:
                        pw = np.concatenate([np.asarray(blk_p[k_]) for k_ in ring_ids if k_ in blk_p])
                        ece0_cache = (sig, ece0_median(pw, rng_e))
                    ece_obs = float(m21.lastGate.get("ece", math.nan))
                    vetoed = bool(ece_obs == ece_obs and ece_obs - ece0_cache[1] > VETO_THR)
                    if vetoed and res.veto_first < 0:
                        res.veto_first = i
                if control:
                    ctrl_on = control_step(m21.lastGate, ctrl_on, m21.sessApplies)
                res.res_bars += 1
                if on:
                    res.on_bars += 1
                    if res.first_on < 0:
                        res.first_on = i
                if on and bad and res.fl_first < 0:
                    res.fl_first = i
                    res.fl_by_cell = {"all": int(bad_all), "terc": int(bad_g), "sess": int(bad_s)}
                if on and not vetoed and bad and res.flv_first < 0:
                    res.flv_first = i
                if ctrl_on and bad and res.flc_first < 0:
                    res.flc_first = i
                res.on_final, res.ctrl_on_final, last_bad = on, ctrl_on, bad
                if i >= hc.W_cal:
                    for N in avail_at:
                        if i < N:
                            av[N][0] += 1
                            av[N][1] += int(on)
                            av[N][2] += int(on and not vetoed)
            # E15: issue
            if i >= T.WARMUP_BARS and bar.tau % m21.S_p == 0:
                occd = rng_c.random(len(cells)) < occ_v
                ds = rng_c.random(len(cells))
                pick = rng_c.random(2)
                cands: Dict[Tuple[int, int], T.Liq] = {}
                gi_, si_ = int(st.g[i]), int(st.sess[i])
                C_, A_ = float(st.close[i]), float(st.A[i])
                for j, (side, b) in enumerate(cells):
                    if not occd[j]:
                        continue
                    lo_, hi_ = edges[b - 1], edges[b]
                    d = lo_ + (hi_ - lo_) * (1e-6 + (1 - 2e-6) * ds[j])
                    keyc += 1
                    P = C_ + side * d * A_
                    x = T.Liq(id=keyc, kind=0, src=0, side=side, tfSec=TF_SEC, price=P, top=P, bottom=P, formT=0,
                              confT=0, anchorBar=i, confBar=i, keyTk=keyc, st=int(T.LiqState.ACTIVE), dAtr=d)
                    cands[(side, b)] = x
                best: Dict[int, Optional[T.Liq]] = {}
                for k_, side in enumerate((1, -1)):
                    occ_b = [b for (s_, b) in cands if s_ == side]
                    if not occ_b:
                        best[side] = None
                    elif role1 == "nearest":
                        best[side] = cands[(side, min(occ_b))]
                    else:
                        best[side] = cands[(side, occ_b[min(int(pick[k_] * len(occ_b)), len(occ_b) - 1)])]
                for (side, b), x in cands.items():
                    pt = p_true_of(tab, gi_, float(x.dAtr))
                    role = 1 if best[side] is x else 0
                    x.pPrior = PT.clamp_prior(pt, pat.delta_for(gi_, si_, role))
                    truth_by_key[x.key()] = pt
                bo.m17 = T.M17Out(probeCands=cands, bestUp=best[1], bestDn=best[-1])
                C.issue_m21(ctx, es, bar, bo)
    res.fl_final = bool(res.on_final and last_bad)
    res.flc_final = bool(res.ctrl_on_final and last_bad)
    res.avail = {str(N): v for N, v in av.items()}
    res.issued = int(m21.cnt["issued"])
    res.resolved = int(m21.cnt["resolved"])
    Wf = sum((blk_sum[k_] for k_ in [b.idx for b in m21.ring] if k_ in blk_sum), np.zeros((N_GRP, 2)))
    res.citl_end = [float(Wf[j, 1] / Wf[j, 0]) if Wf[j, 0] > 0 else math.nan for j in range(N_GRP)]
    res.secs = round(time.time() - t_start, 3)
    return res


# =====================================================================================================================
# Jobs, checkpoint and resume
# =====================================================================================================================
def parse_seeds(spec: str) -> List[int]:
    out: List[int] = []
    for part in str(spec).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def done_keys(path: str) -> set:
    keys = set()
    if os.path.exists(path):
        with open(path) as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    keys.add(json.loads(ln)["key"])
                except (ValueError, KeyError):
                    continue       # a torn last line from an interrupted run is ignored and redone
    return keys


def load_results(path: str) -> List[Dict[str, Any]]:
    out, seen = [], set()
    if os.path.exists(path):
        with open(path) as f:
            for ln in f:
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if d["key"] not in seen:
                    seen.add(d["key"])
                    out.append(d)
    return out


_W: Dict[str, Any] = {}


def _winit(tabs: Dict[int, np.ndarray], occ, role1, veto, control):
    _W.update(tabs=tabs, occ=occ, role1=role1, veto=veto, control=control)


def _wrun(job):
    cfg, pname, seed, bars = job
    r = run_stream(cfg, PT.PATTERNS[pname], seed, bars, _W["tabs"][cfg.H], _W["occ"], _W["role1"], _W["veto"],
                   _W["control"])
    return asdict(r)


def run_jobs(jobs: List[Tuple[Config, str, int, int]], out_dir: str, tabs: Dict[int, np.ndarray], n_jobs: int,
             occ, role1: str, veto: bool, control: bool, log=print) -> None:
    ck = os.path.join(out_dir, "streams.jsonl")
    have = done_keys(ck)
    todo = [j for j in jobs if f"{j[0].cid}|{j[1]}|{j[2]}|{j[3]}" not in have]
    log(f"jobs: {len(jobs)} total, {len(jobs) - len(todo)} already in {ck} (resume), {len(todo)} to run")
    if not todo:
        return
    t0 = time.time()
    if os.path.exists(ck) and os.path.getsize(ck) > 0:
        with open(ck, "rb") as f:
            f.seek(-1, os.SEEK_END)
            torn = f.read(1) != b"\n"
        if torn:                      # an interrupted write: close the torn line so it stays a lone invalid line
            with open(ck, "a") as f:
                f.write("\n")
    with open(ck, "a") as f:
        def put(d):
            f.write(json.dumps(d) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if n_jobs <= 1:
            _winit(tabs, occ, role1, veto, control)
            for k, j in enumerate(todo, 1):
                put(_wrun(j))
                if k % 10 == 0 or k == len(todo):
                    log(f"  {k}/{len(todo)} streams, {time.time() - t0:.0f} s")
        else:
            import multiprocessing as mp
            with mp.get_context("fork").Pool(n_jobs, _winit, (tabs, occ, role1, veto, control)) as pool:
                for k, d in enumerate(pool.imap_unordered(_wrun, todo, chunksize=1), 1):
                    put(d)
                    if k % 10 == 0 or k == len(todo):
                        log(f"  {k}/{len(todo)} streams, {time.time() - t0:.0f} s")


def estimate(cfgs: Sequence[Config], tabs, occ, n_streams: int, bars: int, n_jobs: int, log=print) -> float:
    """Run-time estimate: one 1,500-bar calibrated stream per H, scaled to bars and streams / jobs (the per-bar cost
    grows mildly with the window; the estimate is a lower bound for long streams, x1.3 margin applied)."""
    per_bar = {}
    for H in sorted({c.H for c in cfgs}):
        cfg = next(c for c in cfgs if c.H == H)
        t0 = time.time()
        nb = min(1500, bars)
        run_stream(cfg, PT.PATTERNS["calibrated"], 999_999, nb, tabs[H], occ)
        per_bar[H] = (time.time() - t0) / nb
    tot = sum(per_bar[c.H] for c in cfgs) / max(1, len(cfgs)) * len(cfgs) * n_streams * bars * 1.3 / max(1, n_jobs)
    log(f"run-time estimate: {tot / 60:.1f} min ({len(cfgs)} configs x {n_streams} streams x {bars} bars, "
        f"{n_jobs} jobs; per-bar cost {', '.join(f'H{h} {v * 1e3:.2f} ms' for h, v in per_bar.items())})")
    return tot


# =====================================================================================================================
# Aggregation
# =====================================================================================================================
def _wil(k: int, n: int) -> List[float]:
    if n == 0:
        return [math.nan, math.nan, math.nan]
    lo, hi = AS.wilson_ci(int(k), int(n))
    return [k / n, float(lo), float(hi)]


def summarize(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    by: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for d in rows:
        by.setdefault((d["cid"], d["pattern"]), []).append(d)
    table = {}
    for (cid, pn), L in sorted(by.items()):
        n = len(L)
        k = sum(d["fl_first"] >= 0 for d in L)
        kv = sum(d["flv_first"] >= 0 for d in L)
        kc = sum(d["flc_first"] >= 0 for d in L)
        kcf = sum(bool(d["flc_final"]) for d in L)
        kf = sum(bool(d["fl_final"]) for d in L)
        av = {}
        for N in sorted({N for d in L for N in d["avail"]}, key=int):
            rb = sum(d["avail"].get(N, [0, 0, 0])[0] for d in L)
            on = sum(d["avail"].get(N, [0, 0, 0])[1] for d in L)
            onv = sum(d["avail"].get(N, [0, 0, 0])[2] for d in L)
            av[N] = {"res_bars": rb, "avail": on / rb if rb else math.nan, "avail_veto": onv / rb if rb else math.nan}
        b = sum((d["fl_first"] >= 0) and not (d["flv_first"] >= 0) for d in L)
        c = sum(not (d["fl_first"] >= 0) and (d["flv_first"] >= 0) for d in L)
        table[f"{cid}|{pn}"] = {
            "cid": cid, "pattern": pn, "streams": n, "bars": sorted({d["bars"] for d in L}),
            "decisive": PT.PATTERNS[pn].decisive,
            "FLR_ever": _wil(k, n), "FLR_ever_veto": _wil(kv, n), "FLR_final": _wil(kf, n),
            "CONTROL_FLR_ever": _wil(kc, n), "CONTROL_FLR_final": _wil(kcf, n),
            "veto_ever_while_on": _wil(sum(d["veto_first"] >= 0 for d in L), n),
            "on_ever": _wil(sum(d["first_on"] >= 0 for d in L), n),
            "availability": av, "mcnemar_b_c": [b, c],
            "streams_never_on": sum(d["first_on"] < 0 for d in L),
        }
    return table


def p1b_verdict(rows: List[Dict[str, Any]], cid: str) -> Dict[str, Any]:
    """P6-P1b: adopt iff ever-false-veto on calibrated streams <= 2% and the veto lowers FLR_ever on miscalibrated
    streams (paired over streams, exact McNemar p < 0.05). Pairs: every miscalibrated stream of this configuration."""
    cal = [d for d in rows if d["cid"] == cid and d["pattern"] == "calibrated"]
    mis = [d for d in rows if d["cid"] == cid and PT.PATTERNS[d["pattern"]].miscalibrated]
    fv = sum(d["veto_first"] >= 0 for d in cal)
    b = sum((d["fl_first"] >= 0) and not (d["flv_first"] >= 0) for d in mis)
    c = sum(not (d["fl_first"] >= 0) and (d["flv_first"] >= 0) for d in mis)
    p = mcnemar_exact(b, c)
    fvr = _wil(fv, len(cal))
    adopt = bool(len(cal) > 0 and fvr[0] <= 0.02 and b > c and p < 0.05)
    return {"cid": cid, "false_veto_ever": fvr, "calibrated_streams": len(cal), "pairs": len(mis),
            "b_veto_removes_FL": b, "c_veto_adds_FL": c, "mcnemar_p": p, "adopt": adopt}


def p1_verdict(table: Dict[str, Any], cid: str) -> Dict[str, Any]:
    rows = [v for v in table.values() if v["cid"] == cid]
    dec = [v for v in rows if v["decisive"]]
    worst = max(dec, key=lambda v: v["FLR_ever"][0]) if dec else None
    n_dec = sum(p.decisive for p in PT.PATTERNS.values())
    complete = len(dec) == n_dec
    passed = complete and all(v["FLR_ever"][0] <= 0.02 for v in dec)
    return {"cid": cid, "decisive_patterns": f"{len(dec)}/{n_dec}", "complete": complete, "pass_FLR": passed,
            "worst": None if worst is None else [worst["pattern"], worst["FLR_ever"]]}


def flr_vs_windows(rows: List[Dict[str, Any]], cid: str) -> Dict[str, Any]:
    """VP §5 item 5: the 'ever' false-label rate against the number of windows elapsed (first FL bar / W_cal)."""
    out = {}
    for pn in sorted({d["pattern"] for d in rows if d["cid"] == cid}):
        L = [d for d in rows if d["cid"] == cid and d["pattern"] == pn]
        if not L:
            continue
        W = L[0]["W_cal"]
        kmax = max(1, int(math.ceil(max(d["bars"] for d in L) / W)))
        out[pn] = [sum(0 <= d["fl_first"] < (j + 1) * W for d in L) / len(L) for j in range(kmax)]
    return out


def w4_analysis(rows: List[Dict[str, Any]], select_seeds: Sequence[int], confirm_seeds: Sequence[int]) -> Dict[str, Any]:
    """W4 (DEV-61): per configuration (effective W_cal, off-threshold): FLR_ever per decisive pattern and calibrated
    availability on the selection seeds; passing = every decisive FLR <= 2% and availability > 0; choose the passing
    configuration with the highest availability; confirm on the confirmation seeds; PBO (pbo_cscv, 16 blocks, metric
    'mean') on the per-seed utility u = availability - 49 x (share of decisive patterns with a false label), rows =
    selection seeds. A configuration with PBO > 0.5 is rejected. Coinciding cells are one configuration (cid)."""
    cids = sorted({d["cid"] for d in rows})
    dec = [p.name for p in PT.PATTERNS.values() if p.decisive]

    def stats(cid, seeds):
        S = set(seeds)
        L = [d for d in rows if d["cid"] == cid and d["seed"] in S]
        flr = {}
        for pn in dec:
            M = [d for d in L if d["pattern"] == pn]
            if M:
                flr[pn] = _wil(sum(d["fl_first"] >= 0 for d in M), len(M))
        cal = [d for d in L if d["pattern"] == "calibrated"]
        rb = sum(d["avail"][str(d["bars"])][0] for d in cal)
        on = sum(d["avail"][str(d["bars"])][1] for d in cal)
        av = on / rb if rb else 0.0
        complete = len(flr) == len(dec) and len(cal) > 0
        ok = complete and all(v[0] <= 0.02 for v in flr.values()) and av > 0
        return {"FLR": flr, "avail": av, "pass": ok, "complete": complete, "n_cal": len(cal)}

    sel = {cid: stats(cid, select_seeds) for cid in cids}
    conf = {cid: stats(cid, confirm_seeds) for cid in cids}
    # per-seed utility matrix on the selection seeds
    seeds = sorted(set(select_seeds) & {d["seed"] for d in rows})
    M = np.full((len(seeds), len(cids)), np.nan)
    for j, cid in enumerate(cids):
        for i, s in enumerate(seeds):
            L = [d for d in rows if d["cid"] == cid and d["seed"] == s]
            cal = [d for d in L if d["pattern"] == "calibrated"]
            dd = [d for d in L if d["pattern"] in dec]
            if not cal or not dd:
                continue
            a = cal[0]["avail"][str(cal[0]["bars"])]
            av = a[1] / a[0] if a[0] else 0.0
            M[i, j] = av - W4_LAMBDA * np.mean([d["fl_first"] >= 0 for d in dd])
    pbo = None
    good = ~np.isnan(M).any(axis=1)
    if len(cids) >= 2 and good.sum() >= 32:
        try:
            r = AS.pbo_cscv(M[good], n_blocks=16, metric="mean")
            pbo = float(r["pbo"])
        except Exception as ex:   # noqa: BLE001  (reported, never hidden)
            pbo = f"error: {ex}"
    else:
        pbo = f"n/a ({int(good.sum())} complete seed rows, {len(cids)} configurations; needs >= 32 rows and >= 2)"
    passing = [c for c in cids if sel[c]["pass"]]
    chosen = max(passing, key=lambda c: sel[c]["avail"]) if passing else None
    rejected_pbo = isinstance(pbo, float) and pbo > 0.5
    return {"configurations": len(cids), "cids": cids, "select": sel, "confirm": conf, "pbo": pbo,
            "chosen": chosen, "confirmed": bool(chosen and conf[chosen]["pass"]) and not rejected_pbo,
            "k4_disabled": not (chosen and conf[chosen]["pass"]) or rejected_pbo}


def w4_configs(H: int) -> List[Config]:
    """The 3 x 3 grid at the effective window (R-113); coinciding cells collapse to one configuration."""
    seen, out = set(), []
    for w in W4_INPUTS:
        for off in W4_OFFS:
            c = Config(H=H, wcal_input=w, off=off)
            if c.cid not in seen:
                seen.add(c.cid)
                out.append(c)
    return out


def format_report(rows: List[Dict[str, Any]], smoke: bool, label: Optional[str] = None) -> str:
    tab = summarize(rows)
    lab = "SMOKE (engineering check; not a P6-P1 result)" if smoke else (label or "FULL")
    L = [f"P6-P1 simulator report [{lab}], sim {SIM_VERSION}, {len(rows)} streams"]
    L.append("cid | pattern | n | bars | FLR_ever [Wilson] | FLR_ever+veto | CONTROL FLR_ever | CONTROL final | "
             "on_ever | avail@N (res bars)")
    for v in tab.values():
        f = lambda w: f"{w[0]:.3f} [{w[1]:.3f},{w[2]:.3f}]" if w[0] == w[0] else "na"
        av = "; ".join(f"{N}: {a['avail']:.3f} ({a['res_bars']})" if a["res_bars"] else f"{N}: na (0)"
                       for N, a in v["availability"].items())
        L.append(f"{v['cid']} | {v['pattern']}{' *' if v['decisive'] else ''} | {v['streams']} | {v['bars']} | "
                 f"{f(v['FLR_ever'])} | {f(v['FLR_ever_veto'])} | {f(v['CONTROL_FLR_ever'])} | "
                 f"{f(v['CONTROL_FLR_final'])} | {f(v['on_ever'])} | {av}")
    for cid in sorted({d["cid"] for d in rows}):
        L.append(f"P6-P1 {json.dumps(p1_verdict(tab, cid))}")
        L.append(f"P6-P1b {json.dumps(p1b_verdict(rows, cid))}")
    L.append("(* = decisive pattern, |delta| = 0.10 uniform / tercile / session)")
    return "\n".join(L)


# =====================================================================================================================
# CLI
# =====================================================================================================================
def _guard(n_streams: int, bars: int, full: bool) -> bool:
    smoke = n_streams <= SMOKE_STREAMS and bars <= SMOKE_BARS
    if not smoke and not full:
        raise SystemExit(f"{n_streams} streams x {bars} bars exceeds the SMOKE size ({SMOKE_STREAMS} x {SMOKE_BARS}); "
                         "the decisive run is Phase 6's pre-registered run: pass --full only there")
    return smoke


def run_label(n_streams: int, bars: int, truth_paths: int, occupancy: Optional[str]) -> str:
    """Above the SMOKE size: 'DECISIVE' only with VP §3.4's decisive inputs (>= 400 streams per pattern, minimum of
    the 1,000; 20,000 bars; >= 10^6 truth paths; the measured occupancy file), else 'FULL (not decisive: ...)'."""
    why = []
    if n_streams < 400:
        why.append(f"{n_streams} < 400 streams per pattern")
    if bars < 20000:
        why.append(f"{bars} < 20,000 bars")
    if truth_paths < TRUTH_PATHS_MIN:
        why.append(f"{truth_paths} < 10^6 truth paths")
    if not occupancy:
        why.append("occupancy placeholder 1.0 (no --occupancy from SUT-R on D1/D2)")
    return "DECISIVE" if not why else "FULL (not decisive: " + "; ".join(why) + ")"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["run", "w4", "report", "occupancy"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--H", type=int, default=60)
    ap.add_argument("--bars", type=int, default=SMOKE_BARS)
    ap.add_argument("--seeds", default="1-20")
    ap.add_argument("--confirm-seeds", default=None, help="w4: confirmation seeds (default: the second half)")
    ap.add_argument("--patterns", default="all")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--wcal-input", type=int, default=None, help="Custom W_cal input (R-113); default Auto")
    ap.add_argument("--off", type=float, default=0.06)
    ap.add_argument("--truth-paths", type=int, default=200_000)
    ap.add_argument("--occupancy", default=None, help="JSON {'side,b': rate}; default 1.0 in all 14 cells")
    ap.add_argument("--role1", choices=["random", "nearest"], default="random")
    ap.add_argument("--no-veto", action="store_true")
    ap.add_argument("--no-control", action="store_true")
    ap.add_argument("--full", action="store_true", help="allow more than the SMOKE size (Phase 6 only)")
    ap.add_argument("--estimate-only", action="store_true")
    ap.add_argument("--symbol", default="NQ", help="occupancy: dataset symbol")
    ap.add_argument("--tf", default="1h", help="occupancy: dataset timeframe")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.cmd == "occupancy":
        res = measure_occupancy(a.symbol, a.tf, a.bars)
        with open(os.path.join(a.out, f"occupancy_{a.symbol}_{a.tf}_{a.bars}.json"), "w") as f:
            json.dump(res, f, indent=1, default=str)
        return 0
    ck = os.path.join(a.out, "streams.jsonl")
    if a.cmd == "report":
        rows = load_results(ck)
        smoke = all(d["bars"] <= SMOKE_BARS for d in rows) and \
            max([sum(1 for e in rows if (e["cid"], e["pattern"]) == (d["cid"], d["pattern"])) for d in rows] or [0]) \
            <= SMOKE_STREAMS
        meta = json.load(open(os.path.join(a.out, "meta.json"))) if os.path.exists(os.path.join(a.out, "meta.json")) \
            else {}
        print(format_report(rows, smoke, meta.get("label")))
        if meta.get("cmd") == "w4":
            w4 = w4_analysis(rows, parse_seeds(meta["seeds"]), parse_seeds(meta["confirm_seeds"]))
            print("W4 " + json.dumps(w4, default=str))
        for cid in sorted({d["cid"] for d in rows}):
            print(f"FLR_ever vs windows elapsed [{cid}]: " + json.dumps(
                {k: [round(x, 3) for x in v] for k, v in flr_vs_windows(rows, cid).items()}))
        return 0
    pats = PT.select(a.patterns)
    if a.cmd == "w4":
        sel = parse_seeds(a.seeds)
        conf = parse_seeds(a.confirm_seeds) if a.confirm_seeds else []
        seeds = sel + conf
        cfgs = w4_configs(a.H)
        need = {p.name for p in PT.PATTERNS.values() if p.decisive} | {"calibrated"}
        pats = [p for p in pats if p.name in need] or [PT.PATTERNS[n] for n in sorted(need)]
    else:
        sel, conf = parse_seeds(a.seeds), []
        seeds = sel
        cfgs = [Config(H=a.H, wcal_input=a.wcal_input, off=a.off)]
    smoke = _guard(len(seeds), a.bars, a.full)
    if not smoke and a.truth_paths < TRUTH_PATHS_MIN:
        raise SystemExit(f"--truth-paths {a.truth_paths} < {TRUTH_PATHS_MIN}: a run above the SMOKE size needs the "
                         ">= 10^6-path truth table (VP §3.4 P6-P1, §5 item 15)")
    occ = load_occupancy(a.occupancy)
    tabs = {H: load_or_build_truth(a.out, H, a.truth_paths)[0] for H in sorted({c.H for c in cfgs})}
    truth_sha = {H: load_or_build_truth(a.out, H, a.truth_paths)[1] for H in tabs}
    label = "SMOKE" if smoke else run_label(len(sel), a.bars, a.truth_paths, a.occupancy)
    meta = {"cmd": a.cmd, "sim_version": SIM_VERSION, "label": label, "H": a.H,
            "bars": a.bars, "seeds": a.seeds, "confirm_seeds": a.confirm_seeds or "", "patterns": [p.name for p in pats],
            "configs": [{"cid": c.cid, "wcal_input": c.wcal_input, "W_cal": c.hc.W_cal, "W_blk": c.hc.W_blk,
                         "W_blkTau": c.hc.W_blkTau, "B_max": c.hc.B_max, "S_p": c.hc.S_p, "off": c.off}
                        for c in cfgs],
            "truth_sha256": truth_sha, "truth_paths": a.truth_paths, "occupancy": {f"{k[0]},{k[1]}": v
                                                                                   for k, v in occ.items()},
            "role1": a.role1, "veto": not a.no_veto, "control": not a.no_control, "stream_seed": STREAM_SEED,
            "levels": LEVELS, "p_switch": P_SWITCH, "sigma": SIGMA, "nsub": NSUB,
            "numpy": np.__version__, "python": sys.version.split()[0],
            "sutr_calibration": C.SUTR_CALIBRATION_VERSION}
    with open(os.path.join(a.out, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1, default=str)
    print(f"[{meta['label']}] {a.cmd}: {len(cfgs)} configuration(s) {[c.cid for c in cfgs]}, {len(pats)} patterns, "
          f"{len(seeds)} seeds, {a.bars} bars")
    estimate(cfgs, tabs, occ, len(pats) * len(seeds), a.bars, a.jobs)
    if a.estimate_only:
        return 0
    jobs = [(c, p.name, s, a.bars) for c in cfgs for p in pats for s in seeds]
    run_jobs(jobs, a.out, tabs, a.jobs, occ, a.role1, not a.no_veto, not a.no_control)
    rows = load_results(ck)
    rep = format_report(rows, smoke, label)
    print(rep)
    if a.cmd == "w4":
        print("W4 " + json.dumps(w4_analysis(rows, sel, conf), default=str))
    with open(os.path.join(a.out, "report.txt"), "w") as f:
        f.write(rep + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
