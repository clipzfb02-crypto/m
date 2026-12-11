#!/usr/bin/env python3
"""t5_eval.py: the milestone T5 evaluator of the Phase 5 step gate for the start-point rules ruled at S9:

  * the target plots ("DOL Price", "Swept DOL Price"): typed provenance attribution, ARCH §20.2 R-67;
  * the ATR-unit float plots ("DOL Dist ATR [L2]"): the seed-law class, R-68;
  * the declared history-dependent plots ("PARITY S9 vState [L4]", "Vol percentile [L2]"): tail only, R-31;
  * the planted-control stage that must FAIL every control before the unmodified result is read (R-67).

The rule text is VALIDATION_PLAN DEV-50 as corrected by DEV-52 (S does not chain; P's presence is matched on
(src, kind, price, state), never on the key; the R-68 numerator identity per run within 1e-9 * max(1, |X|); a control
also FAILS when it leaves an unattributed target disagreement j >= 13 on a bar where the unmodified copy has none).
Pure standard library. Run it with the Phase 5 venv: python -I apex/APEX_TESTS/phase5/t5/t5_eval.py ...

Inputs. run_pinets.mjs outputs (JSON) of the script with the T5 probe appended (apex/APEX_TESTS/phase5/probes/
S10_t5_probe.pine from S10 on; S9_t5_probe.pine at S9): one full run (chart bar 0) and one later run per skip, on the
same chart file, plus that chart file (the --data CSV: time in epoch ms, open, high, low, close). The probe's plot
titles are listed in its header. The later run must be a suffix of the full run's bars (same last bar).

Probe layouts (detected per run; both runs of a pair must share one):
  R-93 (S10 probe, "t5 ruleset" = 93)  selection inputs per side sigma (ARCH §20.2 R-93): T (the shown DOL), Tu / Td
                     (T+ / T-), Cu / Cd (c+ / c-, the nearest in-band live candidate), Ku / Kd (the stored challenger
                     kappa, its fields c's); per-side near sets t5 nqU<i> / nkU<i>, t5 nqD<i> / nkD<i> (K = the smaller
                     slot count of the two sides) with n+ / n- (t5 nsUp, t5 nsDn; n_sigma > K is that side's overflow);
                     rule codes 1 registry re-entry, 2 park re-entry, 3 ejection; t5 mintick decodes nq's price ticks.
  S9 (no "t5 ruleset")  selection inputs T, N, C; one near set t5 nq<i> / nk<i> with t5 nsN; rule codes 1 ejection,
                     2 registry re-entry, 3 park re-entry.

Definitions (j is a later-run bar index; T0 is the later run's first bar time; "same" is repaint_test.mjs's
comparison: |a - b| <= 1e-9 * max(1, |a|, |b|), na equals na only):
  selection inputs   the layout's tags (R-93: T, Tu, Td, Cu, Cd, Ku, Kd; S9: T, N, C) of each run
  wS                 chart swing (src 0 or 14): the time of the chart bar SW_P = 5 bars before formT; chart FVG (src 13,
                     kind 2 or 3): one bar before formT; OB, breaker and opening gap (kind 4, 5, 10; OFF, outside
                     parity scope): none, so never P; any other object: its wT0 (R-67 "Terms", R-93 "Window start")
  W                  j < 13
  P                  an input of either run on j or j - 1 with wS < T0, (i) whose (src, kind, state, price) identity
                     (the probe's q) is absent from the OTHER run's near set on that bar, and (ii) that is live by the
                     holding run's own bars from max(confT, that run's first bar) to j (also when the input was found
                     on j - 1; R-67 "between its arrival ... and j"): a point level not traded
                     through (high > P above, low < P below), a zone not delivered at its CE (high >= CE above,
                     low <= CE below). A chart-only input (a chart swing or a chart FVG, R-67) with wS < T0 in the
                     LATER run is a defect, never P (counted and reported); a session, range, period, STF or HTF
                     level cut by the start is not (R-93 "wT0 = formT"). The other run's near set is the input's
                     side's (R-93; S9: the one set); its overflow leaves that input unusable (fail-closed).
  U                  a recorded decision on bar x0 of run R (probe records; rN > M is an overflow: unrecorded), whose
                     unit equals R's atrE recomputed from OHLC from R's first bar (1e-9 relative), with the other run
                     O's recomputed atrE > 0 and equal to O's exported atrE on that bar (1e-9 relative; a mismatch in
                     either run counts as a record unit mismatch), and whose outcomes straddle the threshold: ejection raw/unit > 15 and
                     raw/atrE_O <= 15 (the keeper is O); re-entry (registry or park, by the layout's rule codes)
                     raw/unit <= 10 and raw/atrE_O > 10 on a bar where both runs ran that re-entry pass (the keeper
                     is R). The object (its packed key hid) is then a cause on any bar j >= x0 where it is a
                     selection input of either run on j or j - 1 and the keeper holds it there (it is the keeper's
                     input, or its key is in the keeper's near-set keys nk of its side). R-93 layout: the keeper must
                     also hold it at the record's price P (tick-exact: its input price, or the price ticks of the
                     near-set slot with that key), so both runs read the same raw quantity abs(P - C) (STEP_LOG S9
                     fix-review residual 1); a hold at another price is not U (counted). Reported, not gating:
                     records on a bar whose pass flag (t5 ejRan, t5 regRan, t5 parkRan) is 0 in that run, a hook
                     inconsistency, and the keeper's t5 ejRan on x0.
  S                  a disagreement <= 2 bars after a bar of the same episode attributed by W, P or U (not by S)
  lagged plot        "Swept DOL Price" on j is attributed iff "DOL Price" on j - 1 is
  verdict (targets)  tail agreement >= 98 % over the last 1,000 bars (all disagreements); the unattributed
                     bars_to_converge (last unattributed j + 1) <= 2H; attributed bars other than W (and lag:W)
                     <= 2 % of the compared bars j >= 13
  seed law (R-68)    X = N/U. Where the target disagrees on j, X takes the target's attribution on j. Else X's
                     disagreement is attributed iff j >= the unit's seed-law start (14 for ATR14, 200 for ATR200),
                     the exported unit equals the recomputed one in both runs (1e-9 relative), X = |P - C|/U in each
                     run within 1e-9 * max(1, |X|) (P the agreed target, C the close), Delta_j = U_L - U_F satisfies
                     |Delta_j - alpha * Delta_{j-1}| <= 1e-9 * U_F (alpha 13/14, 0.995), and j < n*, the first later
                     bar (from the unit's first bar) with |Delta_j| <= 1e-9 * U_F, with n* <= 324 (ATR14) or 4,793
                     (ATR200). Verdict: the tail rule and unattributed bars_to_converge <= 2H.
  tail-only (R-31)   tail agreement >= 98 % over the last 1,000 bars; bars_to_converge and episodes are reported.

Control stage (milestone mode). Every control runs on the same files and skips as the unmodified copy (its "twin":
the unmodified copy, or for PC-HD7 the unmodified copy with the same lowered pool cap). A control is DETECTED at a
(file, skip) when its verdict fails there, or when a target plot has an unattributed disagreement j >= 13 on a bar
where the twin has none. It FAILS (as required) when it is detected at one (file, skip) or more. It is NOT EXERCISED
when its selection inputs (the layout's tags: key and (src, kind, state, price); R-93 also the challenger counts
ch+ / ch-) never differ from the twin's in any of its runs. The stage passes only when every control FAILS and is exercised, and every twin and the unmodified copy PASS;
otherwise the milestone is blocked and the result goes to the architect (the rule is never widened here).

CLI:
  t5_eval.py pair FULL.json LATER.json --data CHART.csv.gz [--targets T] [--seed S] [--tail-only L] [--within 120]
             [--json OUT]
  t5_eval.py milestone --manifest MANIFEST.json --runs DIR --data NQ60=FILE,ES5=FILE --skips 250,1000,1009
             [--targets T] [--seed S] [--tail-only L] [--within 120] [--json OUT]
  T: comma-separated target plots; "NAME@BASE" is a plot attributed through BASE on j - 1 (default
     "DOL Price,Swept DOL Price@DOL Price"). S: seed-law plots "NAME@TARGET/UNIT" with UNIT atr14 or atr200 (default
     "DOL Dist ATR [L2]@DOL Price/atr14"). L: tail-only plots (default none).
  The milestone reads DIR/<variant>_<dataset>_s<skip>.json (skip 0 = the full run) for every variant and dataset of
  the manifest (t5/mk_controls.py writes it). Exit 0 = PASS, 1 = FAIL or BLOCKED, 2 = usage or input error.
"""
import bisect
import csv
import gzip
import json
import math
import os
import sys

# ---- the ruled constants (ARCH §20.2 R-67, R-68; VALIDATION_PLAN DEV-50, DEV-52) ----
TOL = 1e-9
W0 = 13                  # W: the later run's ATR14 is na on bars 0-12
CSEL = 2                 # S: the 2-bar challenger
CAP = 0.02               # attributed non-W share of the compared bars (j >= 13)
TAIL = 1000
MIN_AGREE = 0.98
SW_P = 5                 # chart swing window: formT - SW_P bars (the engine's SW_P)
K_MIN, M_MIN = 32, 16    # the probe's near-set slots and decision-record slots (FOLLOW-UP item 3)
EJECT, REENTRY = 15.0, 10.0
HID_MAX = 2.0 ** 53
SRC_SWING, SRC_IMB = 0, 13
FVG_KINDS = {2, 3}
ZONE_KINDS = {2, 3, 4, 5}
# R-67 names only chart swings and chart FVGs as chart-only: one with wS < T0 cannot exist in a later run (a defect,
# never P). Sessions, OR, NR7 range edges, periods, STF and HTF levels cut by the start are windowed (wS = wT0, R-93) and
# can be P (STEP_LOG S9 fix-review residual 2, aligned at S10). Chart FVG = src 13 with kind 2 or 3 (see chart_only).
CHART_SRC = {0, 14}
NO_WS_KINDS = {4, 5, 10}     # OB, breaker, opening gap: OFF, outside parity scope, no wS, never P (R-93)
INPUT_TAGS = ("T", "N", "C")                                 # the S9 probe's selection inputs
R93_TAGS = ("T", "Tu", "Td", "Cu", "Cd", "Ku", "Kd")         # the S10 probe's, per side (R-93)
ALL_TAGS = ("T", "N", "C", "Tu", "Td", "Cu", "Cd", "Ku", "Kd")
RULES_S9 = {1: "eject", 2: "reentry", 3: "park"}             # the S9 hooks' rule codes
RULES_R93 = {1: "reentry", 2: "park", 3: "eject"}            # R-93's: 1 registry re-entry, 2 park re-entry, 3 ejection
PASS_FLAG = {"eject": "t5 ejRan", "reentry": "t5 regRan", "park": "t5 parkRan"}
INPUT_FIELDS = ("hid", "q", "kind", "src", "side", "keyTk", "formT", "wT0", "price", "ce", "confT", "st")
INT_FIELDS = ("kind", "src", "side", "keyTk", "formT", "wT0", "confT", "st")
REC_FIELDS = ("rule", "hid", "raw", "unit", "px")


def _ceil_nstar(first, alpha):
    # R-68: the bar by which a seed error of at most 10 x the unit decays below 1e-9 (alpha per bar)
    return first + math.ceil(math.log(10.0 / 1e-9) / math.log(1.0 / alpha))


UNITS = {
    "atr14": {"len": 14, "alpha": 13.0 / 14.0, "first": 13, "from": 14, "plot": "t5 atr14"},
    "atr200": {"len": 200, "alpha": 199.0 / 200.0, "first": 199, "from": 200, "plot": "t5 atr200"},
}
for _u in UNITS.values():
    _u["ceil"] = _ceil_nstar(_u["first"], _u["alpha"])
assert UNITS["atr14"]["ceil"] == 324 and UNITS["atr200"]["ceil"] == 4793, "R-68 ceilings"


class EvalError(Exception):
    pass


def same(a, b, tol=TOL):
    if a is None:
        return b is None
    if b is None:
        return False
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def episodes(bars):
    out = []
    for b in sorted(bars):
        if out and b == out[-1][1] + 1:
            out[-1][1] = b
        else:
            out.append([b, b])
    return out


class _Sparse:
    """O(1) range max (or min) over an inclusive index range."""

    def __init__(self, v, fn):
        self.fn, self.t = fn, [list(v)]
        k = 1
        while 2 * k <= len(v):
            p = self.t[-1]
            self.t.append([fn(p[i], p[i + k]) for i in range(len(v) - 2 * k + 1)])
            k *= 2

    def q(self, a, b):
        lv = (b - a + 1).bit_length() - 1
        r = self.t[lv]
        return self.fn(r[a], r[b - (1 << lv) + 1])


class Chart:
    """The chart series (the run's --data file): times in epoch ms and OHLC."""

    def __init__(self, t, o, h, l, c, name="chart"):
        if not (len(t) == len(o) == len(h) == len(l) == len(c)) or not t:
            raise EvalError("chart columns differ in length or are empty")
        self.t, self.o, self.h, self.l, self.c, self.name = list(t), list(o), list(h), list(l), list(c), name
        self.ix = {tt: i for i, tt in enumerate(self.t)}
        self._hi, self._lo = _Sparse(self.h, max), _Sparse(self.l, min)

    @classmethod
    def load(cls, path):
        t, o, h, l, c = [], [], [], [], []
        op = gzip.open if path.endswith(".gz") else open
        with op(path, "rt") as f:
            for row in csv.DictReader(f):
                t.append(int(float(row["time"])))
                o.append(float(row["open"]))
                h.append(float(row["high"]))
                l.append(float(row["low"]))
                c.append(float(row["close"]))
        return cls(t, o, h, l, c, os.path.basename(path))

    def hmax(self, a, b):
        return self._hi.q(a, b)

    def lmin(self, a, b):
        return self._lo.q(a, b)

    def first_at_or_after(self, tm):
        i = bisect.bisect_left(self.t, tm)
        return i if i < len(self.t) else None


def rma(tr, n):
    out = [None] * len(tr)
    if len(tr) < n:
        return out
    v = sum(tr[:n]) / n
    out[n - 1] = v
    for i in range(n, len(tr)):
        v = (v * (n - 1) + tr[i]) / n
        out[i] = v
    return out


def units(chart, i0, n):
    """ATR14, ATR200 and atrE of a run whose first bar is chart index i0: Pine's ta.atr (RMA of ta.tr(true), seeded by
    the SMA of the first `length` values; the first bar's TR is high - low) and the engine's atrE = max(nz(ATR14),
    nz(ATR200, nz(ATR14))) (R-53)."""
    h, l, c = chart.h, chart.l, chart.c
    tr = [h[i0] - l[i0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(i0 + 1, i0 + n)]
    a14, a200 = rma(tr, 14), rma(tr, 200)
    ae = [max(x if x is not None else 0.0, y if y is not None else (x if x is not None else 0.0)) for x, y in zip(a14, a200)]
    return {"atr14": a14, "atr200": a200, "atrE": ae}


class Run:
    """One run_pinets.mjs output with the T5 probe appended, placed on the chart."""

    def __init__(self, J, chart, name="run"):
        self.name, self.J, self.P = name, J, J["plots"]
        self.times = J["times"]
        self.n = len(self.times)
        if self.n == 0:
            raise EvalError(f"{name}: no bars")
        i0 = chart.ix.get(self.times[0])
        if i0 is None or chart.t[i0:i0 + self.n] != list(self.times):
            raise EvalError(f"{name}: its bars are not a contiguous slice of {chart.name}")
        self.i0, self.t0 = i0, self.times[0]
        rs = next((v for v in self.P.get("t5 ruleset", []) if v is not None), None)
        self.r93 = rs is not None and int(rs) == 93
        self.layout = "R-93" if self.r93 else "S9"
        self.rules = RULES_R93 if self.r93 else RULES_S9
        self.tags = R93_TAGS if self.r93 else INPUT_TAGS
        self.mintick = next((v for v in self.P.get("t5 mintick", []) if v is not None and v > 0), None)
        self.M = 0
        while f"t5 r{self.M} rule" in self.P:
            self.M += 1
        if self.r93:
            ku = kd = 0
            while f"t5 nqU{ku}" in self.P:
                ku += 1
            while f"t5 nqD{kd}" in self.P:
                kd += 1
            self.K = min(ku, kd)
            ns_need = [f"t5 nk{sd}{i}" for sd in "UD" for i in range(self.K)] + ["t5 nsUp", "t5 nsDn", "t5 nsN", "t5 chUp",
                                                                               "t5 chDn", "t5 mintick"]
        else:
            self.K = 0
            while f"t5 nq{self.K}" in self.P:
                self.K += 1
            ns_need = [f"t5 nk{i}" for i in range(self.K)] + ["t5 nsN"]
        need = [f"t5 {t} {f}" for t in self.tags for f in INPUT_FIELDS] + ns_need + \
            ["t5 rN", "t5 regRan", "t5 parkRan", "t5 ejRan", "t5 atr14", "t5 atr200", "t5 atrE"]
        miss = [k for k in need if k not in self.P]
        if self.r93 and self.mintick is None:
            miss.append("t5 mintick (> 0)")
        if miss or self.K < K_MIN or self.M < M_MIN:
            raise EvalError(f"{name}: not a T5 probe run (K = {self.K} near-set slots, need >= {K_MIN}; M = {self.M} "
                            f"record slots, need >= {M_MIN}; missing {miss[:4]})")
        self.U = units(chart, i0, self.n)
        self._inp = {}

    def v(self, title, x):
        return self.P[title][x]

    def inp(self, tag, x):
        key = (tag, x)
        if key not in self._inp:
            d = None
            if self.P[f"t5 {tag} hid"][x] is not None:
                d = {f: self.P[f"t5 {tag} {f}"][x] for f in INPUT_FIELDS}
                for f in INT_FIELDS:
                    if d[f] is not None:
                        d[f] = int(d[f])
                d["tag"] = tag
            self._inp[key] = d
        return self._inp[key]

    def _side(self, sd, x):
        """R-93 layout: the (q, key) slots of side sd ("U" or "D") on bar x, or None on that side's overflow."""
        n = self.P["t5 nsUp" if sd == "U" else "t5 nsDn"][x]
        if n is None or int(n) > self.K:
            return None
        return [(self.P[f"t5 nq{sd}{i}"][x], self.P[f"t5 nk{sd}{i}"][x]) for i in range(int(n))]

    def slots(self, x, side=None):
        """The near-set slots (q, key) on bar x: R-93, of the given side (1 or -1; None: both sides); S9, the one set.
        None on an overflow (unrecorded; R-93: of a side read)."""
        if not self.r93:
            n = self.P["t5 nsN"][x]
            if n is None or int(n) > self.K:
                return None
            return [(self.P[f"t5 nq{i}"][x], self.P[f"t5 nk{i}"][x]) for i in range(int(n))]
        out = []
        for sd, sg in (("U", 1), ("D", -1)):
            if side in (1, -1) and side != sg:
                continue
            s = self._side(sd, x)
            if s is None:
                return None
            out += s
        return out

    def nearset(self, x, side=None):
        """(q identities, keys) of the bar's near set (R-93: of the given side), or None on an overflow (unrecorded)."""
        sl = self.slots(x, side)
        if sl is None:
            return None
        return ({q for q, _ in sl}, {k for _, k in sl})

    def overflow(self, x):
        """The bar's near set (either side) is over K."""
        if not self.r93:
            n = self.P["t5 nsN"][x]
            return n is not None and int(n) > self.K
        return any(v is not None and int(v) > self.K for v in (self.P["t5 nsUp"][x], self.P["t5 nsDn"][x]))

    def ticks(self, price):
        return None if price is None or self.mintick is None else round(price / self.mintick)

    def records(self, x):
        n = self.P["t5 rN"][x]
        n = 0 if n is None else int(n)
        if n > self.M:
            return None
        return [tuple(self.P[f"t5 r{i} {f}"][x] for f in REC_FIELDS) for i in range(n)]


def parse_targets(spec):
    out = []
    for it in [s.strip() for s in (spec or "").split(",") if s.strip()]:
        name, _, base = it.partition("@")
        out.append((name.strip(), base.strip() or None))
    return out


def parse_seed(spec):
    out = []
    for it in [s.strip() for s in (spec or "").split(",") if s.strip()]:
        name, _, rest = it.partition("@")
        tgt, _, unit = rest.partition("/")
        unit = unit.strip() or "atr14"
        if not tgt.strip() or unit not in UNITS:
            raise EvalError(f"seed-law spec {it!r}: need NAME@TARGET/UNIT with UNIT in {sorted(UNITS)}")
        out.append((name.strip(), tgt.strip(), unit))
    return out


def parse_list(spec):
    return [s.strip() for s in (spec or "").split(",") if s.strip()]


DEFAULT_TARGETS = "DOL Price,Swept DOL Price@DOL Price"
DEFAULT_SEED = "DOL Dist ATR [L2]@DOL Price/atr14"


def chart_only(inp):
    """A chart swing or a chart FVG (R-67): built from the chart's own bars, so it cannot predate a run's first bar."""
    return inp["src"] in CHART_SRC or (inp["src"] == SRC_IMB and inp["kind"] in FVG_KINDS)


def _rel_err(v, r):
    if v is None or r is None:
        return 0.0 if v is None and r is None else 1.0
    return abs(v - r) / max(abs(r), 1e-300)


def evaluate_pair(FJ, LJ, chart, targets=None, seed=None, tail_only=(), within=120, keep_bars=True):
    """R-67 / R-68 / R-31 on one (full run, later run) pair. Returns the report dict ("pass": the pair's verdict)."""
    targets = parse_targets(DEFAULT_TARGETS) if targets is None else targets
    seed = parse_seed(DEFAULT_SEED) if seed is None else seed
    F, L = Run(FJ, chart, "full"), Run(LJ, chart, "later")
    s = L.i0 - F.i0
    if s <= 0 or F.n != s + L.n:
        raise EvalError(f"the later run (first bar {L.i0}, {L.n} bars) is not a suffix of the full run (first bar {F.i0}, {F.n} bars)")
    n, T0, T = L.n, L.t0, chart.t
    for R in (F, L):
        offs = {k: v for k, v in (R.J.get("offsets") or {}).items() if v}
        gated = {x for x, _ in targets} | {x for x, _, _ in seed} | set(tail_only)
        bad_off = sorted(set(offs) & gated)
        if bad_off:
            raise EvalError(f"{R.name}: gated plots with a plot offset {bad_off} (compare at the computing bar only)")
        for t in gated:
            if t not in R.P:
                raise EvalError(f"{R.name}: plot {t!r} missing")
    if F.layout != L.layout:
        raise EvalError(f"the runs use different probe layouts ({F.layout} full, {L.layout} later)")
    if F.r93 and (F.mintick is None or L.mintick is None or not same(F.mintick, L.mintick)):
        raise EvalError(f"t5 mintick differs or is missing ({F.mintick} full, {L.mintick} later)")
    tags, rules = F.tags, F.rules
    rep = {"skip": s, "n_later": n, "T0": T0, "chart": chart.name, "within": within, "K": min(F.K, L.K), "M": min(F.M, L.M),
           "layout": F.layout, "tags": list(tags)}

    def xr(R, x):            # R-local index of later bar x
        return x + s if R is F else x

    # ---- checks reported beside the verdict ----
    ue = {}
    for R in (F, L):
        w = {}
        for u, title in (("atr14", "t5 atr14"), ("atr200", "t5 atr200"), ("atrE", "t5 atrE")):
            w[u] = max((_rel_err(R.P[title][x], R.U[u][x]) for x in range(R.n)), default=0.0)
        ue[R.name] = w
    rep["unit_recompute_max_rel"] = ue
    hid_bad = 0
    for R in (F, L):
        for x in range(R.n):
            for tg in tags:
                h = R.P[f"t5 {tg} hid"][x]
                if h is not None and abs(h) >= HID_MAX:
                    hid_bad += 1
    rep["hid_not_exact"] = hid_bad
    rep["max_nsN"] = max(int(v or 0) for R in (F, L) for v in R.P["t5 nsN"])
    rep["max_rN"] = max(int(v or 0) for R in (F, L) for v in R.P["t5 rN"])
    rep["ns_overflow_bars"] = {R.name: sum(1 for x in range(R.n) if R.overflow(x)) for R in (F, L)}
    if F.r93:
        rep["max_ns_side"] = max(int(v or 0) for R in (F, L) for k in ("t5 nsUp", "t5 nsDn") for v in R.P[k])
    rep["rec_overflow_bars"] = {R.name: sum(1 for v in R.P["t5 rN"] if v is not None and int(v) > R.M) for R in (F, L)}
    if "t5 nPool" in F.P and "t5 nPool" in L.P:
        rep["pool_size_differs_bars"] = sum(1 for x in range(n) if F.P["t5 nPool"][s + x] != L.P["t5 nPool"][x])

    def wS(inp):
        src, kind, formT = inp["src"], inp["kind"], inp["formT"]
        if kind in NO_WS_KINDS:
            return None                          # OB, breaker, opening gap: no wS, never P (R-93)
        if chart_only(inp):
            k = SW_P if src in CHART_SRC else 1
            i = chart.ix.get(formT)
            if i is None:
                return None                      # not on the chart axis: cannot be shown (fail-closed)
            return -math.inf if i - k < 0 else T[i - k]
        return inp["wT0"]

    def live(R, inp, x):
        """(ii) on R's own bars from max(confT, R's first bar) to R-local bar x."""
        if inp["confT"] is None or inp["price"] is None:
            return False
        a = chart.first_at_or_after(max(inp["confT"], R.t0))
        b = R.i0 + x
        if a is None or a > b:
            return True
        side = inp["side"]
        if side not in (1, -1):
            return False
        if inp["kind"] in ZONE_KINDS and inp["ce"] is not None:
            ce = inp["ce"]
            return chart.hmax(a, b) < ce if side == 1 else chart.lmin(a, b) > ce
        p = inp["price"]
        return chart.hmax(a, b) <= p if side == 1 else chart.lmin(a, b) >= p

    later_chart_pre = []
    p_overflow = [0]

    def P_cause(j):
        for x in (j, j - 1):
            if x < 0:
                continue
            for R, O in ((F, L), (L, F)):
                for tag in tags:
                    inp = R.inp(tag, xr(R, x))
                    if inp is None:
                        continue
                    w = wS(inp)
                    if w is None or not (w < T0):
                        continue
                    if R is L and chart_only(inp):
                        later_chart_pre.append((j, x, tag, inp["src"], inp["kind"], inp["price"]))
                        continue
                    ns = O.nearset(xr(O, x), inp["side"])
                    if ns is None:
                        p_overflow[0] += 1
                        continue
                    if inp["q"] is None or inp["q"] in ns[0]:
                        continue
                    if not live(R, inp, xr(R, j)):   # (ii) through j, also for an input found on j - 1 (R-67)
                        continue
                    return f"P:{R.name[0].upper()}{tag}:src{inp['src']}:k{inp['kind']}"
        return None

    # ---- U: recorded unit straddles ----
    Uobj, unit_mismatch, rec_overflow = [], 0, set()
    # Hook consistency (reported, not gating): a record must sit on a bar whose pass (ejection / registry re-entry /
    # park re-entry, by the layout's rule codes) ran in that run.
    rec_without_pass, rec_bad_rule = 0, 0
    for x in range(n):
        for R, O in ((F, L), (L, F)):
            recs = R.records(xr(R, x))
            if recs is None:
                rec_overflow.add(x)
                continue
            for rule, hid, raw, unit, px in recs:
                if None in (rule, hid, raw, unit) or abs(hid) >= HID_MAX:
                    continue
                kind = rules.get(int(rule))
                if kind is None:
                    rec_bad_rule += 1
                    continue
                if R.P[PASS_FLAG[kind]][xr(R, x)] != 1:
                    rec_without_pass += 1
                ur = R.U["atrE"][xr(R, x)]
                if ur is None or ur <= 0 or abs(unit - ur) > TOL * abs(ur):
                    unit_mismatch += 1
                    continue
                uo = O.U["atrE"][xr(O, x)]
                if uo is None or uo <= 0:
                    continue
                # R-67's unit check binds both runs: the other run's exported atrE must equal its recomputed one
                if _rel_err(O.P["t5 atrE"][xr(O, x)], uo) > TOL:
                    unit_mismatch += 1
                    continue
                if kind == "eject":
                    if raw / unit > EJECT and raw / uo <= EJECT:
                        Uobj.append({"rule": "eject", "hid": hid, "x0": x, "keeper": O.name, "ratio": raw / unit, "ratio_other": raw / uo,
                                     "keeper_ej_ran": O.P["t5 ejRan"][xr(O, x)] == 1, "px": px})
                else:
                    flag = PASS_FLAG[kind]
                    if R.P[flag][xr(R, x)] == 1 and O.P[flag][xr(O, x)] == 1 and raw / unit <= REENTRY and raw / uo > REENTRY:
                        Uobj.append({"rule": kind, "hid": hid, "x0": x, "keeper": R.name,
                                     "ratio": raw / unit, "ratio_other": raw / uo, "px": px})
    rep["U_objects"] = Uobj
    rep["record_unit_mismatch"] = unit_mismatch
    rep["records_without_pass_flag"] = rec_without_pass
    rep["records_unknown_rule"] = rec_bad_rule
    rep["record_overflow_later_bars"] = len(rec_overflow)

    keeper_px_bad = [0]

    def keeper_holds(u, Kp, R, inp, x):
        """The keeper holds the object on later bar x: it is the keeper's own input, or its key is in the keeper's
        near-set keys (of the input's side). R-93 layout: at the record's price P, tick-exact (residual 1)."""
        if R is Kp:
            px_ok = (not F.r93) or (u["px"] is not None and Kp.ticks(inp["price"]) == Kp.ticks(u["px"]))
            if not px_ok:
                keeper_px_bad[0] += 1
            return px_ok
        sl = Kp.slots(xr(Kp, x), inp["side"])
        if sl is None:
            return False
        held = [q for q, k in sl if k == u["hid"]]
        if not held:
            return False
        if not F.r93:
            return True
        want = Kp.ticks(u["px"]) if u["px"] is not None else None
        if want is not None and any(q is not None and round(q) % 1000000000 == want for q in held):
            return True
        keeper_px_bad[0] += 1
        return False

    def U_cause(j):
        for u in Uobj:
            Kp = F if u["keeper"] == "full" else L
            for x in (j, j - 1):
                if x < u["x0"] or x < 0:
                    continue
                for R in (F, L):
                    for tag in tags:
                        inp = R.inp(tag, xr(R, x))
                        if inp is None or inp["hid"] != u["hid"]:
                            continue
                        if keeper_holds(u, Kp, R, inp, x):
                            return f"U:{u['rule']}@{u['x0']}:{R.name[0].upper()}{tag}"
        return None

    def tail_pct(bad_set):
        tl = range(max(0, n - TAIL), n)
        nb = sum(1 for j in tl if j in bad_set)
        return round(100.0 * (len(tl) - nb) / len(tl), 3) if len(tl) else 100.0

    def summarize(name, cls, bad, cause, cap=True):
        bs = set(bad)
        un = [j for j in bad if j not in cause]
        att = [j for j in bad if j in cause]
        by = {}
        for c in cause.values():
            k = c if c.startswith("lag:") or c.startswith("tgt:") else c.split(":")[0]
            by[k] = by.get(k, 0) + 1
        comp = max(0, n - W0)
        nonW = [j for j in att if cause[j] not in ("W", "lag:W", "tgt:W")]
        r = {"class": cls, "n_dis": len(bad), "btc_all": bad[-1] + 1 if bad else 0, "by_cause": by,
             "attributed": len(att), "att_btc": att[-1] + 1 if att else 0, "unattributed": len(un),
             "unatt_btc": un[-1] + 1 if un else 0, "unatt_episodes": episodes(un)[:20], "att_episodes": episodes(att)[:20],
             "tail_agree_pct": tail_pct(bs)}
        if cap:
            r["cap_share_pct"] = round(100.0 * len(nonW) / comp, 4) if comp else 0.0
        r["pass"] = r["tail_agree_pct"] >= 100 * MIN_AGREE and r["unatt_btc"] <= within and (not cap or r["cap_share_pct"] <= 100 * CAP)
        if keep_bars:
            r["unatt_bars"], r["bad_bars"] = un, bad
            r["causes"] = {str(j): cause[j] for j in att[:400]}
        return r

    plots, causes = {}, {}
    # ---- R-67: the target plots (primary first, then the lagged ones) ----
    for name, base in sorted(targets, key=lambda t: t[1] is not None):
        bad = [j for j in range(n) if not same(F.P[name][s + j], L.P[name][j])]
        cause = {}
        if base is None:
            for j in bad:
                if j < W0:
                    cause[j] = "W"
                    continue
                c = P_cause(j) or U_cause(j)
                if c:
                    cause[j] = c
            direct = dict(cause)
            ep = {}
            for a, b in episodes(bad):
                for j in range(a, b + 1):
                    ep[j] = a
            for j in bad:
                if j not in cause and any(jj in direct and ep.get(jj) == ep[j] for jj in range(j - CSEL, j)):
                    cause[j] = "S"
        else:
            if base not in causes:
                raise EvalError(f"target {name!r}: base {base!r} is not a primary target")
            bc = causes[base]
            for j in bad:
                if (j - 1) in bc:
                    cause[j] = "lag:" + bc[j - 1].split(":")[0]
        causes[name] = cause
        plots[name] = summarize(name, "target", bad, cause)
    # ---- R-68: the seed-law plots ----
    for name, tgt, unit in seed:
        if tgt not in causes:
            raise EvalError(f"seed-law plot {name!r}: its target {tgt!r} is not a primary target plot")
        Uc = UNITS[unit]
        uF, uL = F.U[unit], L.U[unit]
        nstar = None
        for j in range(Uc["first"], n):
            a, b = uF[s + j], uL[j]
            if a is not None and b is not None and abs(b - a) <= TOL * a:
                nstar = j
                break
        tbad = {j for j in range(n) if not same(F.P[tgt][s + j], L.P[tgt][j])}
        bad = [j for j in range(n) if not same(F.P[name][s + j], L.P[name][j])]
        cause, why = {}, {}
        for j in bad:
            if j in tbad:
                if j in causes[tgt]:
                    cause[j] = "tgt:" + causes[tgt][j].split(":")[0]
                continue
            if j < Uc["from"]:
                why[j] = "before the seed-law start"
                continue
            xf, xl, pt = F.P[name][s + j], L.P[name][j], F.P[tgt][s + j]
            a, b, a1, b1 = uF[s + j], uL[j], uF[s + j - 1], uL[j - 1]
            if None in (xf, xl, pt, a, b, a1, b1) or a <= 0 or b <= 0:
                why[j] = "na operand"
                continue
            if _rel_err(F.P[Uc["plot"]][s + j], a) > TOL or _rel_err(L.P[Uc["plot"]][j], b) > TOL:
                why[j] = "exported unit != recomputed"
                continue
            cl = chart.c[L.i0 + j]
            if abs(xf - abs(pt - cl) / a) > TOL * max(1.0, abs(xf)) or abs(xl - abs(pt - cl) / b) > TOL * max(1.0, abs(xl)):
                why[j] = "numerator identity"
                continue
            if abs((b - a) - Uc["alpha"] * (b1 - a1)) > TOL * a:
                why[j] = "seed law"
                continue
            if nstar is None or nstar > Uc["ceil"] or not j < nstar:
                why[j] = "j >= n* or n* above the ceiling"
                continue
            cause[j] = "seed"
        r = summarize(name, "seed-law", bad, cause, cap=False)
        r.update({"unit": unit, "alpha": Uc["alpha"], "nstar": nstar, "nstar_ceiling": Uc["ceil"],
                  "unattributed_reasons": {k: sum(1 for v in why.values() if v == k) for k in set(why.values())}})
        plots[name] = r
    # ---- R-31: tail-only ----
    for name in tail_only:
        bad = [j for j in range(n) if not same(F.P[name][s + j], L.P[name][j])]
        eps = episodes(bad)
        r = {"class": "tail-only", "n_dis": len(bad), "btc_all": bad[-1] + 1 if bad else 0, "tail_agree_pct": tail_pct(set(bad)),
             "episodes": len(eps), "longest_episode": max((b - a + 1 for a, b in eps), default=0),
             "agree_pct_run": round(100.0 * (n - len(bad)) / n, 4)}
        r["pass"] = r["tail_agree_pct"] >= 100 * MIN_AGREE
        plots[name] = r
    rep["later_chart_prestart_inputs"] = len(later_chart_pre)
    rep["later_chart_prestart_sample"] = later_chart_pre[:8]
    rep["p_inputs_skipped_ns_overflow"] = p_overflow[0]
    rep["U_keeper_price_mismatch"] = keeper_px_bad[0]
    rep["plots"] = plots
    rep["pass"] = all(p["pass"] for p in plots.values())
    return rep


# ------------------------------------------------------------------------------------------------------------------
# the control stage and the milestone
# ------------------------------------------------------------------------------------------------------------------
def selection_diff(JA, JB):
    """Bars where the selection inputs (presence, key, (src, kind, state, price); R-93 also the challenger counts) of
    two runs on the same bars differ. Both runs must carry the same probe tags."""
    PA, PB = JA["plots"], JB["plots"]
    if JA["times"] != JB["times"]:
        raise EvalError("selection_diff: the runs cover different bars")
    ta = [t for t in ALL_TAGS if f"t5 {t} hid" in PA]
    tb = [t for t in ALL_TAGS if f"t5 {t} hid" in PB]
    if ta != tb or not ta:
        raise EvalError(f"selection_diff: the runs carry different selection inputs ({ta} vs {tb})")
    extra = [k for k in ("t5 chUp", "t5 chDn") if k in PA and k in PB]
    nb, first = 0, None
    for x in range(len(JA["times"])):
        diff = any(PA[k][x] != PB[k][x] for k in extra)
        if not diff:
            for tg in ta:
                if PA[f"t5 {tg} hid"][x] != PB[f"t5 {tg} hid"][x] or PA[f"t5 {tg} q"][x] != PB[f"t5 {tg} q"][x]:
                    diff = True
                    break
        if diff:
            nb += 1
            first = x if first is None else first
    return nb, first


def control_detection(ctrl, twin, target_names):
    """R-67 / DEV-52: detected when the control's verdict fails, or when a target plot has an unattributed disagreement
    j >= 13 on a bar where the twin has none (same file and skip)."""
    new = {}
    for sig in target_names:
        tw = set(twin["plots"][sig]["unatt_bars"])
        new[sig] = sorted(j for j in ctrl["plots"][sig]["unatt_bars"] if j >= W0 and j not in tw)
    det = (not ctrl["pass"]) or any(new.values())
    return det, new


def _load(path, cache):
    if path not in cache:
        if not os.path.exists(path):
            raise EvalError(f"missing run {path}")
        with open(path) as f:
            cache[path] = json.load(f)
    return cache[path]


def milestone(manifest, runs_dir, data, skips, targets, seed, tail_only, within, log=print):
    """The control stage, then the unmodified copy's verdict. Returns (status, report); status PASS, FAIL or BLOCKED."""
    charts = {ds: Chart.load(p) for ds, p in data.items()}
    tnames = [t for t, _ in targets]
    variants = manifest["variants"]
    res = {"skips": skips, "within": within, "targets": tnames, "seed": [x for x, _, _ in seed], "tail_only": list(tail_only),
           "variants": {}, "controls": {}, "twins": {}}
    pair_cache = {}

    def run_path(v, ds, s):
        return os.path.join(runs_dir, f"{v}_{ds}_s{s}.json")

    def pair(v, ds, s):
        key = (v, ds, s)
        if key not in pair_cache:
            cache = {}
            FJ, LJ = _load(run_path(v, ds, 0), cache), _load(run_path(v, ds, s), cache)
            pair_cache[key] = evaluate_pair(FJ, LJ, charts[ds], targets, seed, tail_only, within)
        return pair_cache[key]

    def brief(r):
        out = {"pass": r["pass"], "max_nsN": r["max_nsN"], "max_rN": r["max_rN"], "U_objects": len(r["U_objects"]),
               "later_chart_prestart_inputs": r["later_chart_prestart_inputs"], "unit_recompute_max_rel": r["unit_recompute_max_rel"],
               "ns_overflow_bars": r["ns_overflow_bars"], "rec_overflow_bars": r["rec_overflow_bars"],
               "record_unit_mismatch": r["record_unit_mismatch"], "layout": r["layout"],
               "records_without_pass_flag": r["records_without_pass_flag"], "records_unknown_rule": r["records_unknown_rule"],
               "U_keeper_price_mismatch": r["U_keeper_price_mismatch"], "plots": {}}
        for k, p in r["plots"].items():
            out["plots"][k] = {kk: vv for kk, vv in p.items() if kk not in ("unatt_bars", "bad_bars", "causes")}
        return out

    # 1. the reference copies: the unmodified copy and every twin must PASS
    refs = sorted({c.get("twin", "unmod") for c in variants.values() if c["role"] == "control"} | {"unmod"})
    blocked = []
    for v in refs:
        vv = variants[v]
        for ds in vv["datasets"]:
            for s in skips:
                r = pair(v, ds, s)
                res["twins" if v != "unmod" else "variants"].setdefault(v, {})[f"{ds} s{s}"] = brief(r)
                if v != "unmod" and not r["pass"]:
                    blocked.append(f"twin {v} FAILS on {ds} skip {s}: its control cannot be read")
    # 2. the controls (before the unmodified verdict is read)
    log("Control stage (ARCH §20.2 R-67; VALIDATION_PLAN DEV-50, DEV-52): every control must FAIL and be exercised")
    for v in sorted(k for k, c in variants.items() if c["role"] == "control"):
        c = variants[v]
        tw = c.get("twin", "unmod")
        det_at, exer, rows = [], 0, {}
        for ds in c["datasets"]:
            cache = {}
            nd, _ = selection_diff(_load(run_path(v, ds, 0), cache), _load(run_path(tw, ds, 0), cache))
            exer += nd
            for s in skips:
                rc, rt = pair(v, ds, s), pair(tw, ds, s)
                cacheL = {}
                ndl, _ = selection_diff(_load(run_path(v, ds, s), cacheL), _load(run_path(tw, ds, s), cacheL))
                exer += ndl
                det, new = control_detection(rc, rt, tnames)
                if det:
                    det_at.append(f"{ds} s{s}")
                pd = rc["plots"][tnames[0]]
                rows[f"{ds} s{s}"] = {"verdict": "PASS" if rc["pass"] else "FAIL", "detected": det,
                                      "new_unattributed": {k: len(x) for k, x in new.items()},
                                      "new_unatt_episodes": {k: episodes(x)[:6] for k, x in new.items()},
                                      "unatt_btc": pd["unatt_btc"], "cap_share_pct": pd.get("cap_share_pct"),
                                      "tail_agree_pct": pd["tail_agree_pct"], "by_cause": pd["by_cause"],
                                      "selection_diff_bars_later": ndl}
                log(f"  {c['id']:7s} ({v}) {ds:5s} skip {s:<5d} verdict {rows[f'{ds} s{s}']['verdict']:4s} "
                    f"new unattributed {rows[f'{ds} s{s}']['new_unattributed']} unatt btc {pd['unatt_btc']} "
                    f"cap {pd.get('cap_share_pct')} % -> {'DETECTED' if det else 'not detected'}")
        status = "NOT EXERCISED" if exer == 0 else ("FAILS (as required)" if det_at else "PASSES (rule too wide)")
        res["controls"][c["id"]] = {"variant": v, "twin": tw, "status": status, "detected_at": det_at,
                                    "selection_diff_bars": exer, "rows": rows}
        log(f"  {c['id']}: {status}; detected at {det_at or 'no (file, skip)'}; selection inputs differ from the twin on {exer} bar(s)")
        if status != "FAILS (as required)":
            blocked.append(f"control {c['id']} {status}")
    # 3. the unmodified copy (read after the controls)
    log("Unmodified copy (read after the control stage)")
    ok = True
    for ds in variants["unmod"]["datasets"]:
        for s in skips:
            r = pair("unmod", ds, s)
            for k, p in r["plots"].items():
                extra = (f" by {p['by_cause']} unatt {p['unattributed']} (btc {p['unatt_btc']}, eps {p['unatt_episodes'][:4]})"
                         + (f" cap {p['cap_share_pct']} %" if "cap_share_pct" in p else "")
                         + (f" n* {p['nstar']}" if "nstar" in p else "")) if p["class"] != "tail-only" else \
                    f" btc {p['btc_all']} episodes {p['episodes']} (longest {p['longest_episode']})"
                log(f"  {ds:5s} skip {s:<5d} {p['class']:9s} {k!r}: {'PASS' if p['pass'] else 'FAIL'} tail {p['tail_agree_pct']} %"
                    f" dis {p['n_dis']} btc {p['btc_all']}{extra}")
            log(f"  {ds:5s} skip {s:<5d} U objects {[(u['rule'], u['x0'], round(u['ratio'], 3), round(u['ratio_other'], 3)) for u in r['U_objects']][:6]}"
                f" | max nsN {r['max_nsN']} rN {r['max_rN']} | later chart pre-start inputs {r['later_chart_prestart_inputs']}"
                f" | records without pass flag {r['records_without_pass_flag']} | keeper price mismatches {r['U_keeper_price_mismatch']}"
                f" | layout {r['layout']} | unit max rel {r['unit_recompute_max_rel']['full']['atrE']:.1e}/{r['unit_recompute_max_rel']['later']['atrE']:.1e}")
            ok = ok and r["pass"]
    status = "BLOCKED" if blocked else ("PASS" if ok else "FAIL")
    res["blocked"] = blocked
    res["unmodified_pass"] = ok
    res["status"] = status
    for b in blocked:
        log(f"  BLOCKED: {b}")
    log(f"T5 MILESTONE (R-67/R-68/R-31): {status}")
    return status, res


def main(argv):
    if not argv or argv[0] not in ("pair", "milestone"):
        print(__doc__.split("CLI:")[1] if "CLI:" in __doc__ else __doc__, file=sys.stderr)
        return 2
    mode, rest = argv[0], argv[1:]
    opt, pos = {}, []
    i = 0
    while i < len(rest):
        if rest[i].startswith("--"):
            opt[rest[i][2:]] = rest[i + 1] if i + 1 < len(rest) else ""
            i += 2
        else:
            pos.append(rest[i])
            i += 1
    try:
        targets = parse_targets(opt.get("targets", DEFAULT_TARGETS))
        seed = parse_seed(opt.get("seed", DEFAULT_SEED))
        tail_only = parse_list(opt.get("tail-only", ""))
        within = int(opt.get("within", "120"))
        if mode == "pair":
            if len(pos) != 2 or "data" not in opt:
                raise EvalError("pair needs FULL.json LATER.json --data CHART")
            with open(pos[0]) as f0, open(pos[1]) as f1:
                FJ, LJ = json.load(f0), json.load(f1)
            r = evaluate_pair(FJ, LJ, Chart.load(opt["data"]), targets, seed, tail_only, within)
            for k, p in r["plots"].items():
                print(f"{k!r} [{p['class']}]: {'PASS' if p['pass'] else 'FAIL'} | " +
                      ", ".join(f"{kk} {vv}" for kk, vv in p.items() if kk not in ("unatt_bars", "bad_bars", "causes", "class", "pass")))
            print(f"U objects: {r['U_objects'][:8]}")
            print(f"hooks ({r['layout']} layout): record unit mismatches {r['record_unit_mismatch']}, records without their pass "
                  f"flag {r['records_without_pass_flag']}, unknown rule codes {r['records_unknown_rule']}, keeper price "
                  f"mismatches {r['U_keeper_price_mismatch']}, max nsN {r['max_nsN']}, max rN {r['max_rN']}")
            print(f"PAIR (skip {r['skip']}): {'PASS' if r['pass'] else 'FAIL'}")
            out, code = r, 0 if r["pass"] else 1
        else:
            for k in ("manifest", "runs", "data", "skips"):
                if k not in opt:
                    raise EvalError(f"milestone needs --{k}")
            data = dict(x.split("=", 1) for x in parse_list(opt["data"]))
            skips = [int(x) for x in parse_list(opt["skips"])]
            with open(opt["manifest"]) as f:
                man = json.load(f)
            status, out = milestone(man, opt["runs"], data, skips, targets, seed, tail_only, within)
            code = 0 if status == "PASS" else 1
        if "json" in opt:
            with open(opt["json"], "w") as f:
                json.dump(out, f, indent=1, default=str)
        return code
    except EvalError as e:
        print(f"t5_eval: ERROR {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
