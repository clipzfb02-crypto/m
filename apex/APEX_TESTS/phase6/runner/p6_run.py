#!/usr/bin/env python3
"""p6_run.py: the Phase 6 orchestrating runner (gap G1). One .pine snapshot in, one pass/fail report out.

    PY=.../apexvenv/bin/python
    $PY -I apex/APEX_TESTS/phase6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --out apex/APEX_TESTS/phase6/out \
        [--dry-run] [--only FAMILY,...] [--jobs N] [--resume] [--runid ID] [--mem-limit-gb G] [--list | --plan]

It runs the DOL-only VALIDATION_PLAN suite registered in suite.json (stages 0-6, see README.md) under `nice -n 10`, in
parallel up to --jobs, and writes <out>/runner/<runid>/RESULTS.json and RESULTS.md: one row per family and per test
(PASS / FAIL / ERROR / NOT RUN (reason) / OUT OF SCOPE (DEV-56) / NOT BUILT / USER), the evidence path and the
command, and an acceptance-criteria roll-up in which no out-of-scope, NOT RUN, USER or dry-run item counts as a pass.

--dry-run computes no pre-registered statistic on real data (VP §2.2): a real-data test prints its exact command and
runs, at most, as plumbing on a synthetic stress file; every verdict is labelled "DRY RUN, not a Phase 6 result".

Memory: every task declares a RAM need; p6_guard.py admits a task only when it fits (README "Memory guard"). --resume
continues the latest run of the same .pine and mode and reuses every finished task whose inputs did not change.
--plan prints the wall-time plan from recorded timings (p6_plan.py) and starts nothing.

Exit: 0 = every blocking acceptance criterion passed (full run only); 1 = at least one did not; 2 = usage error;
3 = header abort (the frozen VALIDATION_PLAN hash differs); 4 = dry run finished (never a pass); 5 = another runner or
one of its processes still works in the same output root; 130 = stopped by a signal (resume with --resume).

Internal helpers (called by the runner itself): `p6_run.py _sutr_pair ...` (a synthetic SUT-R later-start pair for the
dry run) and `p6_run.py _sutr_inputs JSON` (checks SUT-R input overrides by title).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import glob as globmod
import gzip
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:                                # python -I leaves the script's folder out of sys.path
    sys.path.insert(0, HERE)
import p6_guard as G  # noqa: E402
import p6_plan as PL  # noqa: E402
import p6_reports as RP  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SUITE_PATH = os.path.join(HERE, "suite.json")

PASS, FAIL, ERROR = "PASS", "FAIL", "ERROR"
NOT_RUN, NOT_BUILT, USER, DONE = "NOT RUN", "NOT BUILT", "USER", "DONE"
OOS = "OUT OF SCOPE (DEV-56)"
DRY = "DRY RUN"
PASS_K4 = "PASS (K4 NOT RUN)"
PASS_AMENDED = "PASS (amended rule only)"       # DEV-66 / DEV-72: counts for VP-R3, never for AC-5 without the user
PASS_R14 = "PASS under R-14"                    # DEV-86: satisfies X-PAR (and VP-C4, which reads it), always under this label
PASSING = (PASS, PASS_K4, PASS_AMENDED, PASS_R14)
EXIT_OK, EXIT_NOT_PASSED, EXIT_USAGE, EXIT_ABORT, EXIT_DRY, EXIT_BUSY, EXIT_SIGNAL = 0, 1, 2, 3, 4, 5, 130
STATUS_ORDER = [FAIL, ERROR, NOT_BUILT, NOT_RUN, USER, PASS_AMENDED, PASS_R14, PASS_K4, PASS, DONE]


class Abort(Exception):
    """Header abort: the run must not start (exit 3)."""


# ---------------------------------------------------------------------------------------------------------- utilities
_SHA_CACHE = {}
_SHA_LOCK = threading.Lock()


def sha256_file(path):
    if not path or not os.path.isfile(path):
        return None
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_mtime_ns, st.st_size)
    with _SHA_LOCK:
        if key in _SHA_CACHE:
            return _SHA_CACHE[key]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    d = h.hexdigest()
    with _SHA_LOCK:
        _SHA_CACHE[key] = d
    return d


def vp_head_sha(path, n):
    """sha256 of `head -n N FILE` (the frozen part of VALIDATION_PLAN.md)."""
    with open(path, "rb") as f:
        lines = f.read().splitlines(keepends=True)[:n]
    return hashlib.sha256(b"".join(lines)).hexdigest()


def rel(p):
    if not isinstance(p, str):
        return p
    ap = os.path.abspath(p)
    return os.path.relpath(ap, ROOT) if ap.startswith(ROOT + os.sep) else p


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sh(cmd, cwd=None, timeout=60):
    try:
        r = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, "", str(e)


_PH = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def fmt(obj, v):
    """Fill {NAME} placeholders. A list element that is exactly one placeholder of a list value is spliced in."""
    if isinstance(obj, str):
        def rep(m):
            k = m.group(1)
            if k not in v:
                raise KeyError(f"unknown placeholder {{{k}}} in {obj!r}")
            x = v[k]
            return " ".join(map(str, x)) if isinstance(x, list) else str(x)
        return _PH.sub(rep, obj)
    if isinstance(obj, list):
        out = []
        for x in obj:
            m = _PH.fullmatch(x) if isinstance(x, str) else None
            if m and isinstance(v.get(m.group(1)), list):
                out.extend(str(y) for y in v[m.group(1)])
            else:
                out.append(fmt(x, v))
        return out
    if isinstance(obj, dict):
        return {k: fmt(x, v) for k, x in obj.items()}
    return obj


def truthy(x):
    return x is True or str(x).strip().lower() in ("true", "1", "yes")


def load_json(path):
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def _gz_write(path, text):
    """A .gz with no time stamp: the same rows give the same bytes, so --resume keeps the runs that read them."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "wb") as f:
        f.write(gzip.compress(text.encode("utf-8"), 6, mtime=0))
        f.flush()
        os.fsync(f.fileno())
    os.replace(path + ".tmp", path)


def _num(x):
    """An integer, or a sum such as '16786-1009' (suite.json cost fields)."""
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).replace(" ", "")
    if not re.fullmatch(r"-?\d+(?:[-+*]\d+)*", s):
        raise ValueError(f"cost field {x!r}")
    return float(sum((-1 if t[0] == "-" else 1) * _prod(t.lstrip("+-")) for t in re.findall(r"[-+]?[^-+]+", s)))


def _prod(s):
    v = 1
    for f in s.split("*"):
        v *= int(f)
    return v


# ------------------------------------------------------------------------------------------------ Pine source helpers
def _strip(src, keep_strings=True):
    """Remove // comments (string-aware); with keep_strings=False also blank out string literals."""
    out, i, n, q = [], 0, len(src), None
    while i < n:
        c = src[i]
        if q:
            if c == "\\" and i + 1 < n:
                if keep_strings:
                    out.append(src[i:i + 2])
                i += 2
                continue
            if c == q:
                q = None
                out.append(c)
            elif keep_strings or c == "\n":
                out.append(c)
            i += 1
            continue
        if c in "\"'":
            q = c
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _scan_args(src, start):
    """Top-level argument strings of a call whose '(' ends at `start`."""
    args, depth, cur, q, i = [], 1, [], None, start
    while i < len(src):
        c = src[i]
        if q:
            cur.append(c)
            if c == "\\" and i + 1 < len(src):
                cur.append(src[i + 1])
                i += 2
                continue
            if c == q:
                q = None
            i += 1
            continue
        if c in "\"'":
            q = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                args.append("".join(cur).strip())
                return args
        elif c == "," and depth == 1:
            args.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    return args


def _str_const(expr, consts):
    """The value of a string expression made of literals, const string names and '+', or None."""
    out, i, need = [], 0, True
    tok = re.compile(r"""\s*(?:(["'])((?:\\.|(?!\1).)*)\1|([A-Za-z_]\w*)|(\+))""", re.S)
    while i < len(expr.rstrip()):
        m = tok.match(expr, i)
        if not m or (m.group(4) is None) != need:
            return None
        if m.group(4) is None:
            v = m.group(2) if m.group(1) else consts.get(m.group(3))
            if v is None:
                return None
            out.append(v)
        need = not need
        i = m.end()
    return None if need else "".join(out)


def pine_inputs(src):
    """{title: {"fn": "string"|"bool"|..., "options": [..] or None}} for every input() call of a Pine source. A title may
    be a literal, a `const string` name, or both joined with '+'."""
    code = _strip(src)
    res = {}
    consts = {m.group(1): m.group(3) for m in re.finditer(r"""^\s*const\s+string\s+(\w+)\s*=\s*(["'])((?:\\.|(?!\2).)*)\2\s*$""", code, re.M)}
    for m in re.finditer(r"(?<![\w.])input(?:\.(\w+))?\s*\(", code):
        args = _scan_args(code, m.end())
        named = {}
        pos = []
        for a in args:
            mm = re.match(r"^([A-Za-z_]\w*)\s*=(?!=)\s*(.*)$", a, re.S)
            if mm:
                named[mm.group(1)] = mm.group(2)
            else:
                pos.append(a)
        t = named.get("title", pos[1] if len(pos) > 1 else None)
        title = _str_const(t, consts) if t else None
        if title is None:
            continue
        opts = None
        if "options" in named:
            opts = [x[1] for x in re.findall(r"""(["'])((?:\\.|(?!\1).)*)\1""", named["options"])]
        res[title] = {"fn": m.group(1) or "input", "options": opts}
    return res


def resolve_overrides(overrides, inputs):
    """Map override titles/values onto the script's own titles and options. Returns (resolved, notes, problems)."""
    out, notes, problems = {}, [], []
    for k, v in (overrides or {}).items():
        title = k if k in inputs else None
        if title is None:
            c = [t for t in inputs if t.lower() == k.lower()]
            if len(c) == 1:
                title = c[0]
                notes.append(f"title {k!r} -> {title!r}")
        if title is None:
            problems.append(f"input title not in script: {k!r}")
            continue
        opts, val = inputs[title]["options"], v
        if opts and isinstance(v, str) and v not in opts:
            c = [o for o in opts if o.lower() == v.lower() or o.startswith(v + " ")]
            if len(c) == 1:
                val = c[0]
                notes.append(f"{title!r} value {v!r} -> {val!r}")
            else:
                problems.append(f"value {v!r} is not an option of {title!r} {opts}")
                continue
        out[title] = val
    return out, notes, problems


PLOT_FNS = ("plot", "plotshape", "plotchar", "plotarrow", "plotcandle", "plotbar", "bgcolor", "barcolor")


def pine_counts(src):
    """Declared output calls of a Pine source (comments and string literals removed)."""
    code = _strip(src, keep_strings=False)
    cnt = {fn: len(re.findall(rf"(?<![\w.]){fn}\s*\(", code)) for fn in PLOT_FNS + ("fill", "hline", "alertcondition")}
    cnt["plots"] = sum(cnt[f] for f in PLOT_FNS)
    cnt["declared"] = cnt["plots"] + cnt["alertcondition"]
    return cnt


# -------------------------------------------------------------------------------------------------------- the context
class Ctx:
    def __init__(self, args, suite):
        self.suite, self.args = suite, args
        self.dry, self.resume = bool(args.dry_run), bool(args.resume)
        self.jobs = max(1, int(args.jobs))
        self.only = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
        self.pine = os.path.abspath(args.pine)
        self.pine_sha = sha256_file(self.pine)
        self.py = sys.executable
        self.node = shutil.which("node") or "node"
        base = os.path.join(os.path.abspath(args.out), "runner")
        self.base = base
        mode = "dry" if self.dry else "full"
        self.outd = None
        runid = getattr(args, "runid", None)
        look = bool(getattr(args, "list", False) or getattr(args, "plan", False))
        if look:                                                # --list and --plan leave nothing behind
            self.outd = os.path.join(getattr(args, "scratch", None) or tempfile.mkdtemp(prefix="p6run_look_"), f"look-{mode}")
        elif runid:
            self.outd = os.path.join(base, runid)
        elif self.resume and os.path.isdir(base):
            cands = sorted(d for d in os.listdir(base) if d.endswith(f"-{(self.pine_sha or 'nopine')[:12]}-{mode}"))
            work = [d for d in cands if os.path.isfile(os.path.join(base, d, "cache.json")) and os.path.getsize(os.path.join(base, d, "cache.json")) > 2]
            if cands:                                           # the latest run that finished a task; an empty one has nothing to reuse
                self.outd = os.path.join(base, (work or cands)[-1])
        if self.outd is None:
            stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            self.outd = os.path.join(base, f"{stamp}-{(self.pine_sha or 'nopine')[:12]}-{mode}")
        self.runid = os.path.basename(self.outd)
        os.makedirs(os.path.join(self.outd, "logs"), exist_ok=True)
        p = {k: os.path.join(ROOT, v) for k, v in suite["paths"].items()}
        self.paths = p
        dr = suite["dry_run"]
        self.vars = dict(p)
        self.vars.update({
            "ROOT": ROOT, "PINE": self.pine, "OUTD": self.outd, "PY": self.py, "NODE": self.node,
            "RUNNER": os.path.abspath(__file__), "RESULTS": os.path.join(self.outd, "stress_results"),
            "PLUMB_SC": dr["plumb_scenario"], "PLUMB_JSON": os.path.join(p["STRESS"], "out", dr["plumb_scenario"] + ".json"),
            "PLUMB_TF": dr["plumb_tf"], "PLUMB_SYM": dr["plumb_symbol"], "LATER": str(dr["later_start_skip"]),
            "PLUMB_GZ": os.path.join(self.outd, "data", "plumb.csv.gz"), "HOOKED": os.path.join(self.outd, "hooked.pine"),
            "PLUMB_30": os.path.join(self.outd, "data", "plumb_30m.csv.gz"),
            "SIM_JOBS": str(max(1, self.jobs - 1)),
        })
        self.guard = G.Guard(getattr(args, "mem_limit_gb", None))
        self.mem_wait_s = 60.0 * float(getattr(args, "mem_wait_min", None) or 120)
        self.children = G.Children(None if look else os.path.join(self.outd, "children.json"))
        self.publish = False                                    # main() turns it on for a full, complete run only
        self.stopping = False
        self.cache_path = os.path.join(self.outd, "cache.json")
        self.cache = {}
        if self.resume and os.path.isfile(self.cache_path):
            try:
                self.cache = load_json(self.cache_path)
            except (OSError, ValueError):                       # a torn cache reuses nothing: every task runs again
                self.cache = {}
        self.cache_lock = threading.Lock()
        self.window_lock = threading.Lock()
        self.header = {}
        self.notes = []
        self.remote, self.remote_meta = {}, {}                  # merge only (shard/merge.py): files that stayed on the shard's machine

    def dataset_path(self, name):
        ds = self.suite["datasets"][name]
        src = os.path.join(self.paths["DATA"], ds["file"])
        if ds.get("last"):
            return os.path.join(self.outd, "data", f"{name}.csv.gz")
        return src

    def save_cache(self):
        """Atomic and synced: a container stop leaves the old or the new cache, never half of one. Holds cache_lock."""
        tmp = self.cache_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.cache, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.cache_path)

    def plumb_csv(self):
        """The synthetic plumbing scenario as .csv.gz (the DEV-2 cut tools read CSV only). Dry runs only."""
        dst = self.vars["PLUMB_GZ"]
        with self.window_lock:
            if not os.path.isfile(dst):
                rows = ["time,open,high,low,close,volume"] + [",".join(str(b[k]) for k in ("openTime", "open", "high", "low", "close", "volume"))
                                                              for b in load_json(self.vars["PLUMB_JSON"])]
                _gz_write(dst, "\n".join(rows) + "\n")
        return dst

    def plumb_lower(self):
        """Each synthetic 60m bar as two 30m bars with the same open, high, low, close and volume, so that a plumbing run
        has the lower timeframe that R7 asks for (DEV-62). Dry runs only."""
        dst = self.vars["PLUMB_30"]
        with self.window_lock:
            if not os.path.isfile(dst):
                rows = ["time,open,high,low,close,volume"]
                for b in load_json(self.vars["PLUMB_JSON"]):
                    o, h, lo, c = (b[k] for k in ("open", "high", "low", "close"))
                    v = b["volume"] / 2 if isinstance(b.get("volume"), (int, float)) else ""
                    rows.append(",".join(map(str, (b["openTime"], o, h, o, o, v))))
                    rows.append(",".join(map(str, (b["openTime"] + 1800000, o, max(o, c), lo, c, v))))
                _gz_write(dst, "\n".join(rows) + "\n")
        return dst

    def materialise(self, name):
        """Write the dataset window (the last N rows) the first time a running command needs it."""
        ds = self.suite["datasets"][name]
        dst = self.dataset_path(name)
        if not ds.get("last"):
            return dst
        with self.window_lock:
            if not os.path.isfile(dst):
                src = os.path.join(self.paths["DATA"], ds["file"])
                op = gzip.open if src.endswith(".gz") else open
                with op(src, "rt", encoding="utf-8") as f:
                    rows = f.read().splitlines()
                _gz_write(dst, "\n".join([rows[0]] + rows[1:][-int(ds["last"]):]) + "\n")
        return dst


# ----------------------------------------------------------------------------------------------------------- the tasks
class Task:
    def __init__(self, **kw):
        self.id = kw["id"]
        fam = kw.get("family") or kw.get("families")
        self.families = list(fam) if isinstance(fam, list) else [fam]
        self.stage = kw.get("stage")
        self.cmd, self.dry_cmd = kw.get("cmd"), kw.get("dry_cmd")
        self.cwd = kw.get("cwd") or ROOT
        self.eval = kw.get("eval") or {}
        self.after = list(kw.get("after") or [])
        self.uses = kw.get("uses")
        self.real = bool(kw.get("real"))
        self.dry_mode = kw.get("dry_mode", "run")
        self.requires = list(kw.get("requires") or [])
        self.requires_grep = list(kw.get("requires_grep") or [])
        self.env_requires = list(kw.get("env_requires") or [])
        self.gap, self.note, self.dry_note = kw.get("gap"), kw.get("note"), kw.get("dry_note")
        self.data = list(kw.get("data") or [])
        self.windows = list(kw.get("windows") or [])
        self.step = bool(kw.get("step"))
        self.final = bool(kw.get("final"))
        self.timeout = kw.get("timeout_s")
        self.internal = kw.get("internal")
        self.spec = kw.get("spec") or {}
        self.preset = kw.get("preset")          # a fixed result (NOT RUN / NOT BUILT decided at build time)
        self.plugin = kw.get("plugin")
        self.soft_after = list(kw.get("soft_after") or [])   # waited for; one that failed does not block this task
        self.outputs = list(kw.get("outputs") or [])         # files the command writes: removed before, hashed after
        self.checkpoint = kw.get("checkpoint")               # a folder the tool itself resumes from (same key only)
        self.key_extra = list(kw.get("key_extra") or [])     # further input files (globs) of the --resume key
        self.cpus = int(kw.get("cpus") or 1)
        self.background = bool(kw.get("background"))         # started only when nothing else can start
        self.preflight = bool(kw.get("preflight"))           # waits for every VP-0 row; one that does not pass stops it (DEV-84)
        c = dict(kw.get("cost") or {})
        if c:
            c["bars"] = _num(c.get("bars", 0)) * _num(c.get("times", 1))
            c["span"] = _num(c.get("span", c["bars"]))       # the bars held in memory at once
        self.cost = c
        self.ram_gb = float(kw["ram_gb"]) if kw.get("ram_gb") else declared_ram(c, self.cmd or self.dry_cmd)

    @property
    def deps(self):
        return self.after + self.soft_after + ([self.uses] if self.uses else [])


# Declared RAM = base GB + MB per bar, from the recorded peaks (README "Memory guard"): NQ 1h 3,287 MB shipped file and
# 3,744 MB with the S20 probe; a whole ES 5m run with the probe needs an 11,000 MB heap; SUT-R 182-338 MB per run.
# The probed runs get a larger base: with a 1,024 MB heap the probed S48b (1,243 bars, full run, 8 tick runs) ran out of
# memory on 2026-12-22, while the shipped file did 1,500 bars and 6 prefixes in 0.92 GB.
# A live run (repaint_test.mjs --mode live) keeps the last tick's run in memory while it computes the next one, so it needs
# two runs' worth. On 2026-12-22 it ran out of a 1,200 MB heap at 1,500 bars, where the prefix run peaked at 1.13 GB. At
# 600 bars the heap left after a full collection moved between 350 and 600 MB, with no growth from tick to tick.
# On 2026-12-23 S43b (2,600 bars, probe, prefix run) ran out of the 2,790 MB heap of a 1.5 GB base once it had its 15-minute
# file (DEV-102 a); with a free heap it peaked at 3.81 GB. Hence the base of 2.4 GB for the probed runs.
RAM_MODEL = {"pinets": (0.5, 0.65), "pinets_live": (0.5, 1.30), "pinets_probe": (2.4, 0.60), "sutr": (0.4, 0.015)}
RAM_DEFAULT_GB = 0.6


def declared_ram(cost, cmd=None):
    kind = str((cost or {}).get("rate") or "")
    kind = kind if kind in RAM_MODEL else kind.split("_")[0]
    if kind in RAM_MODEL and cost.get("span"):
        base, mb = RAM_MODEL[kind]
        return base + mb * float(cost["span"]) / 1024.0
    return RAM_DEFAULT_GB


def child_env(t, cmd):
    """The environment of a task: node gets a heap limit that fits the declared RAM need."""
    env = dict(os.environ)
    if cmd and os.path.basename(str(cmd[0])).startswith("node"):
        keep = [x for x in env.get("NODE_OPTIONS", "").split() if not x.startswith("--max-old-space-size")]
        env["NODE_OPTIONS"] = " ".join(keep + [f"--max-old-space-size={max(1024, int((t.ram_gb - 0.3) * 1024))}"])
    return env


def _matrix_vars(ctx, v, key, val):
    if key == "ds":
        ds = ctx.suite["datasets"][val]
        v.update({"ds": val, "ds_tf": ds["tf"], "ds_sym": ds["symbol"], "ds_prior": ds.get("prior", "none"),
                  "ds_path": ctx.dataset_path(val), "ds_file": os.path.join(ctx.paths["DATA"], ds["file"]),
                  "ds_bars": str(min(int(ds["bars"]), int(ds.get("last") or ds["bars"]))),
                  # the R7 lower-timeframe files (DEV-62); [] = the chart needs none (ES 5m)
                  "ds_lower": [x for f in ds.get("lower") or [] for x in ("--lower", os.path.join(ctx.paths["DATA"], f))]})
    elif isinstance(val, dict):
        for k2, x in val.items():
            v[f"{key}_{k2}"] = fmt(x, v) if isinstance(x, (str, list)) else x
        v[key] = val.get(key)
    else:
        v[key] = fmt(str(val), v)


FMT_KEYS = ("id", "cmd", "dry_cmd", "cwd", "eval", "after", "soft_after", "uses", "requires", "env_requires", "data", "path", "also", "glob",
            "outputs", "checkpoint", "key_extra", "cost")


def _steps_of(r):
    """{"from": a, "to": b, "step": n}: the values a, a+1, ... (no step) or the ranges "a-c", "d-f", ... of n values."""
    if not r.get("step"):
        return list(range(r["from"], r["to"] + 1))
    return [f"{x}-{min(x + r['step'] - 1, r['to'])}" for x in range(r["from"], r["to"] + 1, r["step"])]


def _each(v):
    """A list element {"each": name, "range": ..., "args": [...]} stands for its args once per value of the range."""
    out = []
    for x in v:
        out += [a.replace("{" + x["each"] + "}", str(y)) for y in _steps_of(x["range"]) for a in x["args"]] if isinstance(x, dict) and "each" in x else [x]
    return out


def build_template_tasks(ctx):
    tasks = []
    for t in ctx.suite["tests"]:
        t = {k: _each(v) if k in ("cmd", "dry_cmd", "after", "soft_after") and isinstance(v, list) else v for k, v in t.items()}
        if any(isinstance(v, dict) for v in (t.get("matrix") or {}).values()):
            t["matrix"] = {k: _steps_of(v) if isinstance(v, dict) else v for k, v in t["matrix"].items()}
        if t.get("dry_only") and not ctx.dry:
            continue
        combos = [[]]
        for key, vals in (t.get("matrix") or {}).items():
            combos = [c + [(key, x)] for c in combos for x in vals]
        globbed = None
        if "glob" in t and "internal" not in t:
            key, pat = next(iter(t["glob"].items()))
            globbed = (key, sorted(globmod.glob(fmt(pat, ctx.vars))))
            combos = [[(key, f)] for f in globbed[1]]
        for i, c in enumerate(combos):
            v = dict(ctx.vars)
            windows, data = [], []
            for key, x in c:
                if globbed and key == globbed[0]:
                    v[key], v[key + "_path"] = os.path.basename(x), x
                    continue
                _matrix_vars(ctx, v, key, x)
                if key == "ds":
                    data.append(v["ds_file"])
                    data += [os.path.join(ctx.paths["DATA"], f.split("@")[0]) for f in ctx.suite["datasets"][x].get("lower") or []]
                    if ctx.suite["datasets"][x].get("last"):
                        windows.append(x)
                if isinstance(x, dict) and "data" in x and x["data"] in ctx.suite["datasets"]:
                    e = ctx.suite["datasets"][x["data"]]
                    data += [os.path.join(ctx.paths["DATA"], f.split("@")[0]) for f in [e["file"]] + (e.get("lower") or [])]
            kw = {k: (fmt(t[k], v) if k in FMT_KEYS and k in t else t[k]) for k in t if k not in ("matrix",)}
            mode = t.get("dry", "run")
            if mode == "plumb_first":
                mode = "plumb" if i == 0 else "print"
            if ctx.dry and t.get("dry_print_if_grep") and globbed:
                with open(v[globbed[0] + "_path"], encoding="utf-8", errors="replace") as fh:
                    if re.search(t["dry_print_if_grep"], fh.read()):
                        mode = "print"          # the file reads the real data lab: printed, not run (VP §2.2)
            kw["dry_mode"] = mode
            kw["data"] = data + list(kw.get("data") or [])
            kw["windows"] = windows
            kw["spec"] = {k: kw[k] for k in ("path", "also", "glob", "budgets") if k in kw}
            kw.pop("dry_print_if_grep", None)
            if isinstance(kw.get("requires_grep"), list):
                kw["requires_grep"] = [fmt(g, v) for g in kw["requires_grep"]]
            if isinstance(kw.get("cpus"), str):
                kw["cpus"] = int(fmt(kw["cpus"], v))
            tasks.append(Task(**kw))
    return tasks


def _is_synth(sc):
    return str(sc.get("source", "")).lower() == "synthetic"


def _events_for(ctx, sc_id):
    """V-EVENTS list (DEV-40): events at 1/4, 1/2 and 3/4 of the scenario's bars (New York time, tiers A-FOMC, A,
    B), one malformed line and one line with an unknown tier letter."""
    from zoneinfo import ZoneInfo
    man = load_json(ctx.paths["MANIFEST"])
    sc = next(s for s in man["scenarios"] if s["id"] == sc_id)
    bars = load_json(os.path.join(os.path.dirname(ctx.paths["MANIFEST"]), sc["files"]["json"]))
    ny = ZoneInfo("America/New_York")

    def at(frac):
        t = bars[int(len(bars) * frac)]["openTime"] / 1000.0
        return dt.datetime.fromtimestamp(t, ny).strftime("%Y-%m-%d %H:%M")
    return "\n".join([f"{at(0.25)} A-FOMC", f"{at(0.5)} A", "2026-13-45 99:99 A", f"{at(0.6)} X", f"{at(0.75)} B"])


def build_stress_tasks(ctx):
    st, man = ctx.suite["stress"], load_json(ctx.paths["MANIFEST"])
    scen = man["scenarios"]
    by_id = {s["id"]: s for s in scen}
    if ctx.dry:
        pref = ctx.suite["dry_run"]["synthetic_stress"]
        hit = [s for s in scen if any(s["id"].startswith(p + ("_" if p[-1].isdigit() else "")) for p in pref)]
        ids = [s["id"] for s in hit if _is_synth(s)]
        dropped = [s["id"] for s in hit if not _is_synth(s)]
        if dropped:
            ctx.notes.append(f"dry run: {', '.join(dropped)} dropped from the stress plumbing set (manifest source 'real')")
    else:
        ids = [s["id"] for s in scen]
    ctx.vars["STRESS_IDS"] = ",".join(ids)
    with open(ctx.pine, encoding="utf-8") as fh:
        tasks, src = [], fh.read()
    script_inputs = pine_inputs(src)
    res = ctx.vars["RESULTS"]
    os.makedirs(os.path.join(ctx.outd, "contracts"), exist_ok=True)
    os.makedirs(os.path.join(ctx.outd, "manifests"), exist_ok=True)
    trio = [i for i in ids if any(i.startswith(p + "_") for p in st["tick_trio"])]
    ctx.stress_groups = []
    groups = [dict(st["default"], is_default=True)] + [dict(v, is_default=False) for v in st["variants"]]
    for g in groups:
        gid = g["id"]
        fam = "S4.1-RUNS"
        if g["is_default"]:
            gids = ids
        else:
            want = g.get("scenarios")
            if ctx.dry:
                gids = [i for i in ids if any(i.startswith(p + "_") for p in ctx.suite["dry_run"]["variant_scenarios"])]
            elif want:
                gids = [s["id"] for s in scen if any(s["id"].startswith(p + "_") for p in want)]
            else:
                gids = ids
        if not gids:
            continue
        tag_p = g.get("tag_p") or f"apex_{g['tag']}"
        tag_r = g.get("tag_r") or f"apex_py_{g['tag']}"
        events = _events_for(ctx, gids[0]) if g.get("events") else None
        vv = dict(ctx.vars, EVENTS=events or "")
        light = [] if (g["is_default"] or not ctx.dry) else ["--no-repaint", "--no-realtime"]
        only = ",".join(gids)
        real = any(not _is_synth(by_id[i]) for i in gids)
        # ---- SUT-P
        cp = ctx.paths["CONTRACT_P"]
        base_p = cp if os.path.isfile(cp) else (ctx.paths["CONTRACT_TEMPLATE"] if ctx.dry else None)
        pid = f"stress/P/{gid}"
        if base_p is None:
            tasks.append(Task(id=pid + "/run", family=fam, stage=4, step=True, preset=(NOT_BUILT, f"{rel(cp)} missing (G12, PHASE 6)")))
        else:
            ov, notes, probs = resolve_overrides(fmt(g.get("pine") or {}, vv), script_inputs)
            if probs:
                tasks.append(Task(id=pid + "/run", family=fam, stage=4, step=True,
                                  preset=(NOT_RUN, "variant inputs do not resolve on this script: " + "; ".join(probs))))
            else:
                con = load_json(base_p)
                con["inputs"] = dict(con.get("inputs") or {}, **ov)
                probe, pnote = resolve_probe(ctx, base_p, con.get("probe"))
                if probe is None and pnote:
                    tasks.append(Task(id=pid + "/run", family=fam, stage=4, step=True, preset=(NOT_BUILT, pnote)))
                else:
                    con["probe"] = probe
                    cpath = os.path.join(ctx.outd, "contracts", tag_p + ".json")
                    _write_same(cpath, json.dumps(con, indent=1))
                    note = ("contract template (no apex.json yet; DRY RUN plumbing)" if base_p != cp else None)
                    # the S20 probe reads the R-151 hooks: the runs take the hooked scratch copy of the build under test
                    script, dep = (ctx.vars["HOOKED"], ["R-151/hooked-copy"]) if probe else (ctx.pine, [])
                    runs = []
                    for sid in gids:
                        n, cut = int(by_id[sid]["n_bars"]), 0 if light else int(by_id[sid].get("repaint_cut") or 0)
                        runs.append(f"{pid}/run/{sid}")
                        tasks.append(Task(id=runs[-1], family=fam, stage=4, step=True, real=not _is_synth(by_id[sid]), dry_mode="run", after=dep,
                                          cmd=[ctx.node, "run_stress.mjs", "--script", script, "--contract", cpath, "--tag", tag_p, "--results", res,
                                               "--only", sid, "--jobs", "1", "--quiet"] + light,
                                          cwd=ctx.paths["STRESS"], note="; ".join(x for x in [note, pnote] + notes if x) or None,
                                          data=[ctx.paths["MANIFEST"], base_p] + ([probe] if probe else []) + _scenario_files(ctx, by_id[sid]),
                                          outputs=[os.path.join(res, tag_p, sid + ".json")],
                                          eval={"kind": "stress_run", "result": os.path.join(res, tag_p, sid + ".json")},
                                          # ticks (S47, S48, S48b) add runs that no record covers: no cost, so the plan says unknown
                                          cost=({"rate": "pinets_probe", "bars": n + (n - cut if cut else 0), "span": n} if not by_id[sid].get("ticks") or light else None),
                                          ram_gb=declared_ram({"rate": "pinets_probe", "span": n}), timeout_s=12 * 3600))
                    # DEV-89: the same scenarios once more with the second probe on the shipped script (full run only; the
                    # prefix and tick replays are the run above's). parity.py takes its plots after an identity check.
                    p2 = ctx.paths.get("PROBE2")
                    if p2 and os.path.isfile(p2):
                        c2 = os.path.join(ctx.outd, "contracts", "p2_" + tag_p + ".json")
                        _write_same(c2, json.dumps(dict(con, probe=p2), indent=1))
                        for sid in gids:
                            n = int(by_id[sid]["n_bars"])
                            o2 = os.path.join(res, "p2_" + tag_p, sid + ".json")
                            tasks.append(Task(id=f"stress/P2/{gid}/run/{sid}", family=fam, stage=4, step=True, real=not _is_synth(by_id[sid]), dry_mode="run",
                                              cmd=[ctx.node, "run_stress.mjs", "--script", ctx.pine, "--contract", c2, "--tag", "p2_" + tag_p, "--results", res,
                                                   "--only", sid, "--jobs", "1", "--quiet", "--no-repaint", "--no-realtime"],
                                              cwd=ctx.paths["STRESS"], data=[ctx.paths["MANIFEST"], base_p, p2] + _scenario_files(ctx, by_id[sid]),
                                              outputs=[o2], eval={"kind": "stress_run", "result": o2},
                                              cost={"rate": "pinets_probe", "bars": n, "span": n}, ram_gb=declared_ram({"rate": "pinets_probe", "span": n}),
                                              timeout_s=12 * 3600))
                    tasks.append(Task(id=pid + "/check", family=fam, stage=4, step=True, soft_after=runs, real=real,
                                      key_extra=[os.path.join(ctx.paths["STRESS"], "check_stress.py")],       # imported by the typed C2 (DEV-79)
                                  cmd=[ctx.py, "-I", os.path.join(ctx.paths["TOOLS"], "check_stress_typed.py"), "--tag", tag_p, "--contract", cpath, "--results", res, "--only", only],
                                      cwd=ctx.paths["STRESS"], eval={"kind": "check_run"}, outputs=[os.path.join(res, tag_p, "summary.json")], timeout_s=24 * 3600,
                                      ram_gb=_check_ram(sum(int(by_id[i]["n_bars"]) * 2 for i in gids))))
        # ---- SUT-R
        cr = ctx.paths["CONTRACT_R"]
        base_r = cr if os.path.isfile(cr) else (ctx.paths["CONTRACT_TEMPLATE"] if ctx.dry else None)
        rid = f"stress/R/{gid}"
        sutr_ov = g.get("sutr")
        if base_r is None:
            tasks.append(Task(id=rid + "/run", family=fam, stage=4, step=True, preset=(NOT_BUILT, f"{rel(cr)} missing (G4: SUT-R R-106 contract)")))
        elif sutr_ov is None:
            tasks.append(Task(id=rid + "/run", family=fam, stage=4, step=True, preset=(NOT_RUN, g.get("sutr_not_run") or "no SUT-R override set")))
        else:
            ov = fmt(sutr_ov, vv)
            ok, why = check_sutr_inputs(ctx, ov) if ov else (True, "")
            if not ok:
                tasks.append(Task(id=rid + "/run", family=fam, stage=4, step=True, preset=(NOT_RUN, "SUT-R rejects the overrides: " + why)))
            else:
                mpath = ctx.paths["MANIFEST"]
                if ov:
                    m2 = load_json(ctx.paths["MANIFEST"])
                    d0 = os.path.dirname(ctx.paths["MANIFEST"])
                    for s in m2["scenarios"]:
                        s["inputs"] = dict(s.get("inputs") or {}, **ov)
                        s["data_dir"] = d0
                        s["files"] = {k: os.path.join(d0, x) for k, x in s["files"].items()}
                        if s.get("ticks"):
                            s["ticks"] = dict(s["ticks"], **{k: os.path.join(d0, s["ticks"][k]) for k in ("json", "csv") if k in s["ticks"]})
                    mpath = os.path.join(ctx.outd, "manifests", tag_r + ".json")
                    _write_same(mpath, json.dumps(m2))
                con_r = os.path.join(ctx.outd, "contracts", tag_r + ".json")
                _write_same(con_r, _read(base_r))
                tasks.append(Task(id=rid + "/run", family=fam, stage=4, step=True, real=real,
                                  cmd=[ctx.py, "-I", os.path.join(ctx.paths["REF"], "run_stress_sutr.py"), "--tag", tag_r, "--results", res,
                                       "--manifest", mpath, "--only", only] + light,
                                  cwd=ROOT, data=[ctx.paths["MANIFEST"]] + [x for i in gids for x in _scenario_files(ctx, by_id[i])],
                                  outputs=[os.path.join(res, tag_r, i + ".json") for i in gids], ram_gb=1.5, timeout_s=24 * 3600,
                                  cost={"rate": "sutr", "bars": sum(int(by_id[i]["n_bars"]) * (1 if light or not by_id[i].get("repaint_cut") else 2)
                                                                    - (0 if light else int(by_id[i].get("repaint_cut") or 0)) for i in gids)},
                                  note=("contract template (no apex_py.json yet; DRY RUN plumbing)" if base_r != cr else None)))
                tasks.append(Task(id=rid + "/check", family=fam, stage=4, step=True, after=[rid + "/run"], real=real,
                                  key_extra=[os.path.join(ctx.paths["STRESS"], "check_stress.py")],       # imported by the typed C2 (DEV-79)
                                  cmd=[ctx.py, "-I", os.path.join(ctx.paths["TOOLS"], "check_stress_typed.py"), "--tag", tag_r, "--contract", con_r, "--results", res, "--only", only],
                                  cwd=ctx.paths["STRESS"], eval={"kind": "check_run"}, outputs=[os.path.join(res, tag_r, "summary.json")],
                                  ram_gb=_check_ram(tasks[-1].cost["bars"], 0.010)))
        # ---- verdicts read from the check summaries
        for sut, tag, cid in (("P", tag_p, pid), ("R", tag_r, rid)):
            summ = os.path.join(res, tag, "summary.json")
            dep = [cid + "/check"] if any(t.id == cid + "/check" for t in tasks) else [cid + "/run"]
            tasks.append(Task(id=f"S4.1-RUNS/{gid}/{sut}/C1-C5", family="S4.1-RUNS", stage=4, after=dep, real=real,
                              eval={"kind": "stress_checks", "summary": summ, "checks": st["ac7_checks"], "scenarios": gids}))
            if g["is_default"]:
                tasks.append(Task(id=f"RT60/stress-C1-C5/{sut}", family="RT60", stage=4, after=dep, real=real,
                                  eval={"kind": "stress_checks", "summary": summ, "checks": st["ac7_checks"], "scenarios": gids}))
                if trio:
                    tasks.append(Task(id=f"RT60/stress-C8-trio/{sut}", family="RT60", stage=4, after=dep,
                                      eval={"kind": "stress_c8", "summary": summ}))
                cut = [i for i in gids if by_id[i].get("repaint_cut")]
                tasks.append(Task(id=f"VP-R1/C6/{sut}", family="VP-R1", stage=4, after=dep, real=real,
                                  eval={"kind": "stress_checks", "summary": summ, "checks": ["C6_repaint"], "scenarios": cut}))
                c7 = ([i for i in gids if by_id[i].get("ticks")] if ctx.dry else
                      [i for i in gids if any(i.startswith(p + "_") for p in st["c7_scenarios"])])
                tasks.append(Task(id=f"VP-R4/C7/{sut}", family="VP-R4", stage=4, after=dep, real=real,
                                  eval={"kind": "stress_checks", "summary": summ, "checks": ["C7_realtime"], "scenarios": c7}))
        have = {t.id: t for t in tasks}
        ctx.stress_groups.append({
            "gid": gid, "default": bool(g["is_default"]), "ids": gids, "real": real, "extra_layers": bool(g.get("extra_layers")),
            "P": {"tag": tag_p, "runs": [i for i in have if i == pid + "/run" or i.startswith(pid + "/run/")], "check": pid + "/check"},
            "P2": {"tag": "p2_" + tag_p, "runs": [i for i in have if i.startswith(f"stress/P2/{gid}/run/")]},
            "R": {"tag": tag_r, "runs": [rid + "/run"], "check": rid + "/check"}})
        deps = [x for x in (pid + "/check", rid + "/check") if x in have]
        tasks.append(Task(id=f"VP-C4/verdicts/{gid}", family="VP-C4", stage=4, after=deps or [pid + "/run", rid + "/run"], real=real,
                          eval={"kind": "verdict_identity", "a": os.path.join(res, tag_p, "summary.json"),
                                "b": os.path.join(res, tag_r, "summary.json"), "scenarios": gids}))
    return tasks


def _check_ram(bars, mb=0.032):
    """check_stress.py keeps every result of a tag in memory: about 1,000 plot columns x 32 bytes a bar (full + prefix) for
    SUT-P. SUT-R files are smaller: 0.147 GB was recorded for 8 scenarios of about 28,000 bars, so 0.010 MB a bar is
    about twice the measured slope."""
    return 0.5 + mb * bars / 1024.0


def split_tasks(ctx, p, entry):
    """check_apex.py and parity.py keep (or need on disk) every result file of every variant, which a full run cannot
    afford. The runner starts them once per tag and merges the parts with the tools' own roll-up functions (p6_steps.py)."""
    steps, out, tasks = os.path.join(HERE, "p6_steps.py"), os.path.join(ctx.outd, "plugins"), []
    G_ = getattr(ctx, "stress_groups", [])
    learn = next((g for g in G_ if g["gid"] == "V-LEARN"), None)
    common = ["--tool", entry, "--results", ctx.vars["RESULTS"], "--manifest", ctx.paths["MANIFEST"]]
    if p["split"] == "check_apex":
        for sut, oth in (("P", "R"), ("R", "P")):
            tag0, parts, soft = ctx.suite["stress"]["default"]["tag_" + sut.lower()], [], []
            for g in G_:
                tid, js = f"plugin/check_apex/{tag0}/part/{g['gid']}", os.path.join(out, "parts", f"check_apex_{g[sut]['tag']}.json")
                need = g[sut]["runs"] + g[oth]["runs"] + (learn[sut]["runs"] if learn and g["default"] else [])
                cmd = [ctx.py, "-I", steps, "apex-part"] + common + ["--tag", g[sut]["tag"], "--variant", "default" if g["default"] else g["gid"],
                       "--ids", ",".join(g["ids"]), "--pair-tag", g[oth]["tag"], "--out", js]
                if learn and g["default"]:
                    cmd += ["--learn-tag", learn[sut]["tag"]]
                tasks.append(Task(id=tid, families=p["families"], stage=6, step=True, real=g["real"], cmd=cmd, cwd=ROOT, after=g[sut]["runs"] if sut == "R" else [],
                                  soft_after=[x for x in need if not (sut == "R" and x in g[sut]["runs"])], outputs=[js], ram_gb=2.5, timeout_s=24 * 3600))
                parts += ["--part", js]
                soft.append(tid)
            js = os.path.join(out, f"check_apex_{tag0}.json")
            tasks.append(Task(id=f"plugin/check_apex/{tag0}", families=p["families"], stage=6, real=True, plugin=p, cwd=ROOT,
                              cmd=[ctx.py, "-I", steps, "apex-merge", "--tool", entry, "--results", ctx.vars["RESULTS"], "--out", js] + parts,
                              soft_after=soft + [g[sut]["check"] for g in G_ if any(c == g[sut]["check"] for c in ctx.stress_checks)], outputs=[js],
                              eval={"kind": "check_apex", "json": js, "family_keys": p["family_keys"]}))
        return tasks
    parts, soft, skipped = [], [], []
    for g in G_:
        if any(i == g["R"]["runs"][0] for i in ctx.stress_presets):
            skipped += ["--not-run", f"{g['P']['tag']}=the SUT-R run of {g['gid']} is not available"]
            continue
        tid, js = f"plugin/parity/part/{g['gid']}", os.path.join(out, f"parity_{g['P']['tag']}.json")
        cmd = [ctx.py, "-I", entry, "--results", ctx.vars["RESULTS"], "--manifest", ctx.paths["MANIFEST"], "--tag-p", g["P"]["tag"], "--tag-r", g["R"]["tag"],
               "--out", js] + (["--dry-run"] if ctx.dry else []) + (["--extra-layers"] if g["extra_layers"] else [])
        tasks.append(Task(id=tid, families=p["families"], stage=6, step=True, real=g["real"], cmd=cmd, cwd=ROOT, eval={"kind": "part_json", "json": js},
                          soft_after=g["P"]["runs"] + g["P2"]["runs"] + g["R"]["runs"] + [c for c in (g["P"]["check"], g["R"]["check"]) if c in ctx.stress_checks],
                          outputs=[js], ram_gb=3.0, timeout_s=48 * 3600, key_extra=[os.path.join(ctx.paths["P6"], "parity", "*.json")]))
        parts += ["--part", js]
        soft.append(tid)
    js = os.path.join(out, "parity.json")
    tasks.append(Task(id="plugin/parity", families=p["families"], stage=6, real=True, plugin=p, cwd=ROOT, soft_after=soft, outputs=[js],
                      cmd=[ctx.py, "-I", steps, "parity-merge", "--tool", entry, "--manifest", ctx.paths["MANIFEST"], "--out", js] + parts + skipped,
                      eval={"kind": "plugin", "json": js, "r14_families": ["X-PAR", "VP-C4"]}))
    return tasks


def pack_tasks(ctx, tasks):
    """One gzip step for each result folder, after its last reader: the probed results of the nine variants would fill
    the disk. A later reader (--resume after a tool change) gets the files unpacked again."""
    out = []
    for g in getattr(ctx, "stress_groups", []):
        for sut in ("P", "P2", "R"):
            runs = set(g[sut]["runs"])
            readers = [t.id for t in tasks if runs & set(t.deps)]
            if any(t.id in runs and not t.preset for t in tasks):
                out.append(Task(id=f"stress/{sut}/{g['gid']}/pack", family="S4.1-RUNS", stage=6, step=True, internal="pack",
                                soft_after=sorted(runs) + readers, spec={"runs": sorted(runs)}))
    return out


def _write_same(path, text):
    """Write a generated input only when its bytes change (its hash is part of the --resume key)."""
    if _read(path) != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


def _scenario_files(ctx, sc):
    d = os.path.dirname(ctx.paths["MANIFEST"])
    fs = [sc["files"].get("json")] + [x.get("json") for x in sc.get("lower") or []] + [(sc.get("ticks") or {}).get("json")]
    return [os.path.join(d, f) for f in fs if f]


def resolve_probe(ctx, contract, name):
    """The probe file a contract names. run_stress.mjs reads a relative name against the folder above contracts/. A name
    that finds nothing there is accepted only when the suite's registered probe (paths.PROBE) has the same file name;
    the note then says so. Returns (absolute path or None, note)."""
    if not name:
        return None, None
    p = os.path.normpath(os.path.join(os.path.dirname(contract), "..", name))
    if os.path.isfile(p):
        return p, None
    reg = ctx.paths.get("PROBE", "")
    if os.path.basename(reg) == os.path.basename(name) and os.path.isfile(reg):
        return reg, f"the contract's probe path {name!r} finds no file from {rel(os.path.dirname(os.path.dirname(contract)))}/; the registered {rel(reg)} is used"
    return None, f"the contract's probe {name!r} does not exist (G12)"


def check_sutr_inputs(ctx, ov):
    rc, out, err = sh([ctx.py, "-I", os.path.abspath(__file__), "_sutr_inputs", json.dumps(ov)], timeout=120)
    try:
        d = json.loads(out.splitlines()[-1])
        return bool(d.get("ok")), d.get("error", "")
    except (ValueError, IndexError):
        return False, f"rc {rc}: {err[-300:]}"


def plugin_inputs(ctx, p, v):
    """(extra arguments, the record-dump tasks they need, the files they read) of a plug-in's real run."""
    args, need, reads = fmt(p.get("full_args") or [], v), [], []
    dumps = {d["id"]: d for d in ctx.suite.get("dumps") or []}
    for flag, sel in (p.get("full_dumps") or {}).items():
        vals = [d for d in dumps.values() if all(d.get(k) in x for k, x in sel["where"].items())]
        for i, d in enumerate(vals):
            path = os.path.join(ctx.outd, "dumps", d["id"] + ".json.gz")
            if sel.get("style") == "one_flag":
                args += ([flag] if i == 0 else []) + [path]
            else:
                args += [flag, path + ("," + d["ds"] if sel.get("ds") else "")]
            need.append("dumps/" + d["id"])
    for name, ds in p.get("full_series") or []:
        path = os.path.join(ctx.paths["DATA"], name + ".csv.gz")
        sym, tf = name.split("_")
        args += ["--series", ",".join([path, "NQ" if sym == "NQL" else sym, tf, ds])]
        reads.append(path)
    return args, list(dict.fromkeys(need)), reads


def build_plugin_tasks(ctx, stress_ids):
    """One task per plug-in (and per matrix value). An absent plug-in is NOT BUILT for each of its families; a dry
    run appends the plug-in's dry_args (default --dry-run), which must keep it off the real data lab."""
    tasks = []
    for p in ctx.suite["plugins"]:
        entries = [fmt(e, ctx.vars) for e in p["entry"]]
        entry = next((e for e in entries if os.path.isfile(e)), None)
        if entry is None:
            for fam in p["families"]:
                tasks.append(Task(id=f"plugin/{p['id']}/{fam}", family=fam, stage=6,
                                  preset=(NOT_BUILT, f"plug-in {p['id']} absent ({', '.join(rel(e) for e in entries)}); gap {p['gap']}")))
            continue
        if p.get("split"):
            tasks += split_tasks(ctx, p, entry)
            continue
        mx = p.get("matrix") or {"_": [""]}
        key = next(iter(mx))
        for val in mx[key]:
            v = dict(ctx.vars, entry=entry, **{key: fmt(val, ctx.vars)})
            sfx = f"/{v[key]}" if key != "_" else ""
            jout = fmt(p.get("json", f"{{OUTD}}/plugins/{p['id']}.json"), v)
            cmd = fmt(p["cmd"], v)
            try:
                dry = cmd + fmt(p.get("dry_args", ["--dry-run"]), v) if ctx.dry else None
            except KeyError:                     # e.g. {STRESS_IDS} before the stress set is built: print only
                dry = None
            full, need, reads = plugin_inputs(ctx, p, v)      # the real run's inputs (record dumps, series): never in a dry run
            tasks.append(Task(id=f"plugin/{p['id']}{sfx}", families=p["families"], stage=6, cmd=cmd + full,
                              dry_cmd=dry, cwd=ROOT, plugin=p, real=True, dry_mode="plugin", data=reads,
                              after=(list(p.get("after") or []) if not ctx.dry else []) + ([] if ctx.dry else need), soft_after=list(stress_ids) if p.get("after_stress") else [],
                              requires_grep=[fmt(g, v) for g in p.get("requires_grep") or []], gap=p["gap"], key_extra=fmt(p.get("key_extra") or [], v),
                              outputs=[jout], ram_gb=p.get("ram_gb"), timeout_s=p.get("timeout_s"), note=p.get("run_note"),
                              eval={"kind": p.get("eval", "plugin"), "json": jout, "row_families": p.get("row_families", {}),
                                    "family_keys": p.get("family_keys", {})}))
    return tasks


def dump_tasks(ctx):
    """The SUT-R record dumps that vpd.py and rt.py read (suite "dumps"): one plain run per dataset and horizon."""
    out, res = [], ctx.suite.get("dumps") or []
    for d in res:
        path = os.path.join(ctx.outd, "dumps", d["id"] + ".json.gz")
        cmd = [ctx.py, "-I", os.path.join(ctx.paths["REF"], "tests", "run_plain.py"), "--data", d["data"], "--input", f"Horizon={d['H']}"]
        cmd += (["--since", d["since"]] if d.get("since") else []) + [x for lo in d.get("lower") or [] for x in ("--lower", lo)] + ["--dump", path]
        files = [d["data"]] + [lo.split("=", 1)[1] for lo in d.get("lower") or []]
        out.append(Task(id="dumps/" + d["id"], families=["VP-D-other", "RT-1..7"], stage=5, step=True, real=True, dry_mode="print", cmd=cmd, cwd=ROOT,
                        requires=[ctx.paths["CONTRACT_R"]], gap="G4", data=[os.path.join(ctx.paths["DATA"], f + ".csv.gz") for f in files],
                        outputs=[path], cost={"rate": "sutr", "bars": d["bars"]}, timeout_s=24 * 3600))
    return out


def name_symbol(cmd):
    """run_plain.py takes the symbol from the data name, and NQL (the long NQ history) is no symbol: such a run says --symbol NQ."""
    c = [str(x) for x in cmd or []]
    if any(os.path.basename(x) == "run_plain.py" for x in c) and "--data" in c and "--symbol" not in c:
        i = c.index("--data") + 2
        if c[i - 1].split("_")[0] == "NQL":
            return list(cmd[:i]) + ["--symbol", "NQ"] + list(cmd[i:])
    return cmd


def build_tasks(ctx):
    tasks = build_template_tasks(ctx)
    stress = build_stress_tasks(ctx)
    tasks += stress
    ctx.stress_checks = {t.id for t in stress if t.id.endswith("/check")}
    ctx.stress_presets = {t.id for t in stress if t.preset}
    tasks += dump_tasks(ctx)
    tasks += build_plugin_tasks(ctx, [t.id for t in stress if t.id.endswith("/check")])
    tasks += pack_tasks(ctx, tasks)
    for t in tasks:
        t.cmd = name_symbol(t.cmd)
    if not ctx.dry and any(t.id == "R-151/hooked-copy" for t in tasks) and not any("R-151/hooked-copy" in t.deps for t in tasks):
        tasks = [t for t in tasks if t.id != "R-151/hooked-copy"]
    ctx.registered = {f for t in tasks for f in t.families}   # before --only, so a skipped family reads NOT RUN
    if ctx.only:
        keep = {t.id for t in tasks if set(t.families) & ctx.only or t.stage == 0}
        changed = True
        while changed:                       # keep the dependencies of what is kept
            changed = False
            for t in tasks:
                if t.id in keep:
                    for d in t.deps:
                        if d not in keep:
                            keep.add(d)
                            changed = True
        tasks = [t for t in tasks if t.id in keep]
    if ctx.dry:                                 # the plumbing form reads the short synthetic file, not the dataset
        n = float(ctx.suite["dry_run"].get("plumb_bars", 1500))
        for t in tasks:
            if t.cost.get("span") and t.dry_mode == "plumb":
                t.cost = dict(t.cost, bars=t.cost["bars"] / t.cost["span"] * n, span=n)
                t.ram_gb = declared_ram(t.cost, t.dry_cmd)
            elif t.cmd and not str(t.cmd[0]).endswith("node"):
                t.ram_gb = min(t.ram_gb, 1.5)       # the readers get the few short synthetic scenarios only
    vp0 = [t.id for t in tasks if t.stage == 1]
    for t in tasks:
        if t.preflight:
            t.after += [i for i in vp0 if i not in t.after]
    ids = [t.id for t in tasks]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise ValueError(f"duplicate task ids: {sorted(dup)}")
    return tasks


# -------------------------------------------------------------------------------------------------------- the header
def build_header(ctx):
    s = ctx.suite
    vp = os.path.join(ROOT, s["vp"]["path"])
    got = vp_head_sha(vp, s["vp"]["head_lines"])
    if got != s["vp"]["sha256"]:
        raise Abort(f"VALIDATION_PLAN head -n {s['vp']['head_lines']} sha256 {got} != frozen {s['vp']['sha256']}: abort")
    harness = {k: {"path": v, "sha256": sha256_file(os.path.join(ROOT, v))} for k, v in s["harness_files"].items()}
    rc, git_sha, _ = sh(["git", "rev-parse", "HEAD"])
    tracked = [rel(ctx.pine)] + [v for v in s["harness_files"].values()]
    _, dirty, _ = sh(["git", "status", "--porcelain", "--"] + tracked)
    _, node_v, _ = sh([ctx.node, "--version"])
    try:
        pinets = load_json(os.path.join(ctx.paths["PINE_DIR"], "node_modules", "pinets", "package.json"))["version"]
    except (OSError, ValueError, KeyError):
        pinets = None
    try:
        import importlib.metadata as md
        pkgs = dict(sorted((d.metadata["Name"], d.version) for d in md.distributions() if d.metadata["Name"]))
    except Exception:  # noqa: BLE001
        pkgs = {}
    ctx.header = {
        "runid": ctx.runid, "started_utc": utcnow(), "dry_run": ctx.dry,
        "label": s["dry_run"]["label"] if ctx.dry else "Phase 6 run",
        "vp": {"path": s["vp"]["path"], "head_lines": s["vp"]["head_lines"], "sha256": got, "frozen": s["vp"]["sha256"], "match": True},
        "git": {"sha": git_sha if rc == 0 else None, "dirty_recorded_files": dirty.splitlines() if dirty else []},
        "pine": {"path": rel(ctx.pine), "sha256": ctx.pine_sha},
        "harness": harness, "node": node_v or None, "pinets": pinets,
        "python": sys.version.split()[0], "python_executable": ctx.py, "python_packages": pkgs,
        "data": {}, "data_declared_not_used": [], "missing_timeframes": {}, "unknown_tickers": {},
        "argv": sys.argv[1:],
    }
    return ctx.header


# ------------------------------------------------------------------------------------------------------- evaluators
def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _meta_tf(rep):
    """The two DEV-62 lists of a run's meta. None = the harness did not report the field, which is not an empty list."""
    m = rep.get("meta") or {}
    return tuple(list(m[k]) if isinstance(m.get(k), list) else None for k in ("missing_timeframes", "unknown_tickers"))


# What decides which timeframes a script asks for and which of them the data can build.
DEV62_SAME = ("script_sha256", "data_sha256", "chart_tf", "symbol", "aggregation", "inputs", "lower", "native_htf", "other_symbols", "appended")


def dev62_lists(rep, companion):
    """(missing, unknown, why) for a repaint_test.mjs report. That tool does not write missing_timeframes, so the lists come
    from a companion run_pinets.mjs run, and only when the companion had the same script, chart file, lower files, symbol
    and inputs. (None, None, why) = nothing shows that every timeframe was served."""
    mt, ut = _meta_tf(rep)
    if mt is not None and ut is not None:
        return mt, ut, ""
    if not companion or not os.path.isfile(companion):
        return None, None, "the report has no missing_timeframes field and there is no companion run"
    a, b = rep.get("meta") or {}, _head_meta(companion)

    def val(m, k):
        x = m.get(k)
        return [(y.get("tf"), y.get("sha256")) for y in x] if k in ("lower", "native_htf") and isinstance(x, list) else x
    diff = [k for k in DEV62_SAME if k not in a or k not in b or val(a, k) != val(b, k)]
    if diff or not a.get("script_sha256"):
        return None, None, f"the companion run is not of the same script and data ({', '.join(diff) or 'script_sha256'})"
    mt, ut = _meta_tf({"meta": b})
    if mt is None or ut is None:
        return None, None, "the companion run lists no missing_timeframes or unknown_tickers field"
    return mt, ut, ""


def ev_unittest(ctx, t, rc, log):
    txt = _read(log)
    ran = re.findall(r"^Ran (\d+) tests?", txt, re.M)
    det = {"ran": int(ran[-1]) if ran else None}
    if rc == 0:
        return PASS, f"{det['ran']} tests OK" if ran else "rc 0", det
    m = re.findall(r"^FAILED \((.*)\)", txt, re.M)
    return FAIL, f"rc {rc}" + (f"; FAILED ({m[-1]})" if m else ""), det


def ev_selftest12(ctx, t, rc, log):
    p = t.eval["report"]
    if rc == 2 or not os.path.isfile(p):
        return ERROR, f"harness error (rc {rc}) or no report", {}
    rep = load_json(p)
    mt, ut = _meta_tf(rep)
    checks = [c for r in rep.get("results", []) for c in (r.get("checks") or [])]
    ok = sum(1 for c in checks if c.get("ok"))
    n = int(t.eval.get("n", 12))
    det = {"ok": ok, "n": len(checks), "missing_timeframes": mt, "unknown_tickers": ut}
    if mt or ut:
        return NOT_RUN, f"missing timeframe {mt}, unknown ticker {ut} (DEV-62)", det
    # The built-in controls ask for "D" only, and a "D" that was not served gives NaN plots, which fail their own checks.
    note = "" if mt is not None else "; the harness reports no missing_timeframes field for its built-in controls"
    return (PASS if ok == n == len(checks) else FAIL), f"{ok}/{len(checks)} controls (need {n}/{n}){note}", det


def ev_vp0d_log(ctx, t, rc, log):
    txt = _read(log)
    det = len(re.findall(r"^DETECTED\s", txt, re.M))
    missed = re.findall(r"^(?:MISSED|NOT DETECTED).*$", txt, re.M)
    clean = dict(re.findall(r"^clean control \S+ (C\d)\w*: (\w+)", txt, re.M))
    trio = re.search(r"\[trio C8\]\s+clean control: (\w+)", txt)
    if trio:
        clean["C8"] = trio.group(1)
    need = ["C1", "C2", "C4", "C5", "C6", "C7", "C8"]
    bad = [c for c in need if clean.get(c) != "PASS"]
    ok = rc == 0 and det == int(t.eval.get("detected", 13)) and not missed and not bad and "SELFTEST PASS" in txt
    return (PASS if ok else FAIL), f"{det} planted defects detected; clean C1, C2, C4-C8: {'PASS' if not bad else 'not PASS ' + ','.join(bad)}", \
        {"detected": det, "missed": missed, "clean": clean}


def _c7_named(r):
    """(names, cut): the plots that a C7_realtime FAIL entry names in its examples ("bar 800: leakD: hist ...", "bar 800 seq 3:
    evUnconf"). check_stress prints at most six of each kind; cut = True when it printed fewer parity mismatches than it counted,
    so a plot that is not named may still be one of them. (The second kind can only name the contract's confirmed_events.)
    The entry's "flicker" part lists every live plot of the contract, flagged or not, and is not read."""
    par, early = r.get("parity_examples") or [], r.get("early_examples") or []
    names = [m.group(1) for m in (re.match(r"bar \d+: ([^:]+): hist ", x) for x in par) if m]
    names += [m.group(1) for m in (re.match(r"bar \d+ seq \d+: (.+)$", x) for x in early) if m]
    return names, len(par) < (r.get("parity_mismatches") or 0)


def _c7_cut(summary):
    """Scenarios whose C7 FAIL entry does not name every parity mismatch: "not flagged" cannot be read from them."""
    c7 = {sid: chk.get("C7_realtime") or {} for sid, chk in (summary.get("results") or {}).items()}
    return sorted(sid for sid, r in c7.items() if r.get("status") == FAIL and _c7_named(r)[1])


def _flagged(summary, check):
    """{plot name: [scenario]} of plots named in a FAIL entry of `check`."""
    out = {}
    for sid, chk in (summary.get("results") or {}).items():
        r = chk.get(check) or {}
        if r.get("status") != FAIL:
            continue
        names = _c7_named(r)[0] if check == "C7_realtime" else re.findall(r'"([A-Za-z_][\w ]*)"', json.dumps(r))
        for name in names:
            out.setdefault(name, set()).add(sid)
    return out


def ev_r10_controls(ctx, t, rc, log):
    p = t.eval["summary"]
    if rc != 0 or not os.path.isfile(p):
        return ERROR, f"check_stress rc {rc} or no summary", {}
    s = load_json(p)
    res = s.get("results") or {}
    # a check that ran on no scenario (all n/a or absent) cannot catch anything: that expectation is NOT RUN, not FAIL
    ran = {c for chk in res.values() for c, x in chk.items() if (x or {}).get("status") in (PASS, FAIL)}
    missing, seen, unrun = [], {}, []
    for plot, checks in t.eval["expect"].items():
        for c in checks:
            if c not in ran:
                unrun.append(f"{plot}@{c}")
                continue
            f = _flagged(s, c)
            seen[f"{plot}@{c}"] = sorted(f.get(plot, []))
            if plot not in f:
                missing.append(f"{plot} not caught by {c}")
    leak = [f"{c} flags {x}" for x in t.eval.get("clean", []) for c in ("C6_repaint", "C7_realtime") if x in _flagged(s, c)]
    det = {"caught": seen, "not_evaluable": unrun, "scenarios": sorted(res)}
    if missing or leak:
        return FAIL, "; ".join(missing + leak), det
    if t.eval.get("clean") and _c7_cut(s):
        return ERROR, f"C7 names only a part of its mismatches on {', '.join(_c7_cut(s))}: whether it flags a clean plot is unknown", det
    if unrun:
        return NOT_RUN, f"not evaluable on {', '.join(sorted(res)) or 'no scenario'}: {', '.join(unrun)} (the check ran on no scenario)", det
    return PASS, "every planted Pine control caught as DEV-36 expects; cleanD clean", det


def ev_r10_devsig(ctx, t, rc, log):
    p = t.eval["summary"]
    if rc != 0 or not os.path.isfile(p):
        return ERROR, f"check_stress rc {rc} or no summary", {}
    s = load_json(p)
    caught = t.eval["plot"] in _flagged(s, t.eval["check"])
    if not caught and t.eval["check"] == "C7_realtime" and _c7_cut(s):
        return ERROR, f"C7 names only a part of its mismatches on {', '.join(_c7_cut(s))}: whether it flags {t.eval['plot']} is unknown", {}
    return (FAIL if caught else PASS), (f"{t.eval['plot']} caught by {t.eval['check']} (DEV-36 expects C7 not to see it)" if caught
                                        else f"{t.eval['plot']} not caught by {t.eval['check']}: C7's scope limit recorded (DEV-36)"), {"caught": caught}


def ev_validate(ctx, t, rc, log):
    p = t.eval["json"]
    if not os.path.isfile(p):
        return ERROR, f"validate.cjs rc {rc}, no JSON", {}
    reps = load_json(p).get("reports") or [{}]
    r = reps[0]
    ids = t.eval.get("ids", [])
    found = {}
    for f in r.get("findings") or []:
        cid = f.get("checkId")
        if cid in ids or (t.eval.get("apx2") and cid == "APX2"):
            found.setdefault(cid, []).append(f.get("line"))
    errs = (r.get("validator") or {}).get("errors", 0)
    bad = []
    if t.eval.get("no_errors", True) and errs:
        bad.append(f"{errs} validator errors")
    bad += [f"{k} x{len(v)} (lines {v[:5]})" for k, v in sorted(found.items())]
    if t.eval.get("apx2") and "APX2" in found:
        bad.append("APX2 must be fixed or justified; no justification list is registered")
    apx5 = sorted({f.get("line") for f in r.get("findings") or [] if f.get("checkId") == "APX5"}, key=lambda x: (x is None, x))
    if t.eval.get("apx5_explained") and apx5:
        # DEV-5: every APX5 note on APEX explained in FAILURES.md (by line) or removed; unexplained notes fail closed
        # the runner's own generated region quotes these findings, so only the human part of FAILURES.md can explain them
        doc = [ln for ln in RP.strip_generated(_read(t.eval["apx5_explained"])).splitlines() if "APX5" in ln]
        unexp = [n for n in apx5 if not any(re.search(rf"(?<!\d){n}(?!\d)", ln) for ln in doc)]
        if unexp:
            bad.append(f"APX5 note(s) on lines {unexp[:10]} not explained in {rel(t.eval['apx5_explained'])} (DEV-5)")
    return (PASS if not bad else FAIL), ("; ".join(bad) or f"0 validator errors; 0 {'/'.join(ids)}"), {"validator_errors": errs, "findings": found}


def ev_json_written(ctx, t, rc, log):
    p = t.eval["json"]
    ok = rc in (0, 1) and os.path.isfile(p)
    return (DONE if ok else ERROR), f"rc {rc}; {'JSON written' if os.path.isfile(p) else 'no JSON'}", {}


def _assign_lines(src, name):
    """1-based lines that assign `name`, plus an `if` line whose indented body assigns it."""
    lines = _strip(src).splitlines()
    pat = re.compile(rf"^\s*(?:var\s+|varip\s+)?(?:(?:float|int|bool|string|color)\s+)?{re.escape(name)}\s*(?:=|:=|\+=|-=|\*=|/=)(?!=)")
    out = set()
    for i, ln in enumerate(lines):
        if pat.match(ln):
            out.add(i + 1)
            j = i - 1
            ind = len(ln) - len(ln.lstrip())
            while j >= 0 and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) >= ind):
                j -= 1
            if ind and j >= 0 and re.match(r"^\s*(?:if|else|for|while|switch)\b", lines[j]):
                out.add(j + 1)
    return out


_LINT_SEC = re.compile(r"^--- (L-[A-Z]+) \((?:BLOCK|REPORT|OFF)\): \d+ finding")
_LINT_HIT = re.compile(r"^\s+L(\d+): ")


def ev_r5_control(ctx, t, rc, log):
    """DEV-5 positive control: the VP-R5 lints and validator ids must flag every planted name on the control file."""
    src = _read(t.eval["control"])
    if not src:
        return ERROR, f"control {rel(t.eval['control'])} missing", {}
    hits, cur = [], None
    for ln in _read(log).splitlines():
        m = _LINT_SEC.match(ln)
        if m:
            cur = m.group(1)
            continue
        if not ln.startswith(" "):
            cur = None
        m = _LINT_HIT.match(ln)
        if m and cur in t.eval["lints"]:
            hits.append((cur, int(m.group(1))))
    if not hits and rc not in (0, 1):
        return ERROR, f"lint_apex.sh rc {rc}; no findings parsed", {}
    if os.path.isfile(t.eval["json"]):
        for f in (load_json(t.eval["json"]).get("reports") or [{}])[0].get("findings") or []:
            if f.get("checkId") in t.eval["ids"] and isinstance(f.get("line"), int):
                hits.append((f["checkId"], f["line"]))
    else:
        return ERROR, "validator JSON on the control missing", {}
    flagged = {}
    for name in t.eval["expect"]:
        ls = _assign_lines(src, name)
        flagged[name] = sorted({k for k, n in hits if n in ls})
    miss = [n for n, ks in flagged.items() if not ks]
    det = {"flagged_by": flagged}
    if miss:
        return FAIL, f"positive control not flagged: {', '.join(miss)} (DEV-5: VP-R5 has no demonstrated sensitivity)", det
    return PASS, "control flagged: " + "; ".join(f"{n} by {'/'.join(k)}" for n, k in flagged.items()), det


_LINT = re.compile(r"^\s+(L-[A-Z]+)\s+(BLOCK|REPORT|OFF)\s+(\d+) finding", re.M)


def ev_lint(ctx, t, rc, log):
    txt = _read(log)
    counts = {m.group(1): int(m.group(3)) for m in _LINT.finditer(txt)}
    if rc == 2 or not counts:
        return ERROR, f"lint_apex.sh rc {rc}; no lint table", {}
    want = t.eval["lints"]
    miss = [l for l in want if l not in counts]
    hits = {l: counts[l] for l in want if counts.get(l)}
    if miss:
        return ERROR, f"lint(s) not reported: {miss}", {"counts": counts}
    if t.eval.get("rc0") and rc != 0 and not hits:
        return FAIL, f"lint_apex.sh rc {rc}", {"counts": counts}
    return (PASS if not hits else FAIL), ("; ".join(f"{k} {v} hit(s)" for k, v in hits.items()) or f"0 hits on {', '.join(want)}"), {"counts": counts}


def ev_pine_parse(ctx, t, rc, log):
    txt = _read(log)
    m = re.search(r"SUMMARY: (\d+) chunks checked", txt)
    fails = re.findall(r"^FAIL .*$", txt, re.M)
    if not m or int(m.group(1)) == 0:
        return ERROR, "no chunk parsed (pynescript environment?)", {}
    return (PASS if not fails else FAIL), f"{m.group(1)} chunks; {len(fails)} FAIL", {"fails": fails[:20]}


def ev_repaint(ctx, t, rc, log):
    p = t.eval["report"]
    if rc == 2 or not os.path.isfile(p):
        return ERROR, f"harness error (rc {rc}) or no report", {}
    rep = load_json(p)
    mt, ut, unproven = dev62_lists(rep, t.eval.get("dev62"))
    det = {"pass": rep.get("pass"), "modes": [r.get("mode") for r in rep.get("results", [])], "missing_timeframes": mt, "unknown_tickers": ut}
    if mt or ut:
        return NOT_RUN, f"missing timeframe {mt}, unknown ticker {ut} (DEV-62)", det
    if t.eval.get("cuts"):                                   # DEV-2: the run must have used the verified cuts, all of them
        try:
            want = load_json(t.eval["cuts"])
        except (OSError, ValueError):
            return ERROR, "no verified DEV-2 cut set", det
        got = [r.get("cuts") for r in rep.get("results", []) if r.get("mode") == "prefix"]
        det["cuts"] = got
        if not want.get("ok") or got != [want.get("verified")]:
            return ERROR, f"the prefix run used cuts {got}, not the verified set {want.get('verified')} (DEV-2)", det
    ok = rep.get("pass") is True and rc == 0 and bool(rep.get("results"))
    if ok and unproven:                                      # a FAIL stays a FAIL
        det["dev62_unproven"] = unproven
        return NOT_RUN, f"DEV-62 not shown: {unproven}; otherwise report pass=True rc=0", det
    return (PASS if ok else FAIL), f"report pass={rep.get('pass')} rc={rc}", det


def ev_dev62_control(ctx, t, rc, log):
    """DEV-62's planted control: a run without the lower-timeframe file that R7 asks for must come out NOT RUN."""
    st, why, det = ev_pinets_run(ctx, t, rc, log)
    det = {"planted": True, "run_status": st, "run_missing": det.get("missing_timeframes"), "bars": det.get("bars")}
    if st == NOT_RUN and det["run_missing"]:
        return PASS, f"the planted run reads NOT RUN: {why}", det
    if st == DONE:
        return FAIL, "the planted run without a lower-timeframe file was not caught", det
    return ERROR, f"the planted run gave {st}: {why}", det


def ev_report_only(ctx, t, rc, log):
    p = t.eval["report"]
    if rc == 2 or not os.path.isfile(p):
        return ERROR, f"harness error (rc {rc}) or no report", {}
    rep = load_json(p)
    return DONE, f"harness exact-identity start report pass={rep.get('pass')} (evidence; the P6-S1 verdict is start_point_check's)", {"pass": rep.get("pass")}


def ev_start_point(ctx, t, rc, log):
    p = t.eval["report"]
    if rc == 2 or not os.path.isfile(p):
        tail = [ln for ln in _read(log).splitlines() if ln.strip() and not ln.startswith("#")][-1:] if log else []
        msg = tail[0][:300] if tail else ""
        if "missing record fields" in msg:
            return NOT_BUILT, f"the SUT-P records lack the P6-S1 fields (probe, G12): {msg}", {}
        return ERROR, f"start_point_check rc {rc} (input error) or no report: {msg}", {}
    rep = load_json(p)
    v, inc = rep.get("verdict"), list(rep.get("incomplete") or [])
    pr = rep.get("pre_results") or {}
    two = pr.get("status")
    det = {"verdict": v, "failed": rep.get("failed"), "incomplete": inc,
           "pre_results": {"status": two, "failed": pr.get("failed"), "not_run": pr.get("not_run")}}

    def both(st, why):                                   # DEV-66: no pass without the pre-results reading beside it
        if two not in (PASS, FAIL, NOT_RUN):
            return NOT_RUN, f"{why}; but the report has no pre-results reading (DEV-66)", det
        if two == FAIL:
            return PASS_AMENDED, (f"{PASS_AMENDED}: {why}; the pre-results rule fails on {', '.join(pr.get('failed') or [])} "
                                  "(DEV-66; AC-5 needs the user's recorded acceptance, DEV-72)"), det
        return st, f"{why}; pre-results rule {two}", det
    if v == "PASS":
        return both(PASS, "PASS under the amended rule")
    if isinstance(v, str) and v.startswith("PASS ("):
        return NOT_RUN, f"{v}: a labelled verdict is never a plain PASS, and the runner does not check the label's conditions (DEV-56, DEV-64, DEV-66, DEV-72)", det
    if v == "FAIL":
        return FAIL, "failed: " + ", ".join(rep.get("failed") or []), det
    k4_only = inc and all(x.startswith("K4 identity NOT RUN") for x in inc)
    if k4_only and not truthy(t.eval.get("k4_required")):
        return both(PASS_K4, "PASS (K4 NOT RUN): the K4 identity does not bind on this pair (DEV-54)")
    return NOT_RUN, "INCOMPLETE: " + "; ".join(inc), det


def _head_meta(path, n=4_000_000):
    """The meta object of a run_pinets.mjs result without loading the whole file (it is the first key)."""
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8", errors="replace") as f:
        head = f.read(n)
    m = re.search(r'"meta"\s*:\s*', head)
    if not m:
        return {}
    try:
        return json.JSONDecoder().raw_decode(head, m.end())[0]
    except ValueError:
        return {}


def _tail_field(path, n=200_000):
    """{"missing_tfs", "unknown_tickers"} of a big run_stress.mjs result: the first occurrence of the two fields."""
    out, over = {}, ""
    with open(path, encoding="utf-8", errors="replace") as f:
        while len(out) < 2:
            buf = f.read(8_000_000)
            if not buf:
                break
            txt = over + buf
            for k in ("missing_tfs", "unknown_tickers"):
                m = re.search(rf'"{k}"\s*:\s*(\[[^\]]*\])', txt) if k not in out else None
                if m:
                    out[k] = json.loads(m.group(1))
            over = txt[-n:]
    return out


def ev_pinets_run(ctx, t, rc, log):
    """One run_pinets.mjs run: the output is there, it covers the bars it should, and no timeframe is missing (DEV-62)."""
    p = t.eval["result"]
    if rc != 0 or not os.path.isfile(p):
        return ERROR, f"run_pinets rc {rc}{'' if os.path.isfile(p) else '; no output'}", {}
    m = _head_meta(p)
    mt, ut = _meta_tf({"meta": m})
    if mt is None or ut is None:
        return ERROR, "the run's meta lists no missing_timeframes or no unknown_tickers field", {}
    det = {"bars": m.get("bars"), "skip": m.get("skip"), "ms": m.get("ms"), "missing_timeframes": mt, "unknown_tickers": ut, "script_sha256": m.get("script_sha256")}
    if mt or ut:
        return NOT_RUN, f"missing timeframe {mt}, unknown ticker {ut} (DEV-62)", det
    want = t.eval.get("bars")
    if want is not None and int(_num(want)) != m.get("bars"):
        return ERROR, f"the run covers {m.get('bars')} bars, the registry expects {int(_num(want))}", det
    return DONE, f"{m.get('bars')} bars, no missing timeframe", det


def ev_dev2(ctx, t, rc, log):
    """DEV-2: (a) every cut is verified strictly inside 240, D and W; (b) the planted per-HTF leak differs for each HTF at
    every cut and its [1]-shifted twin is identical; (c) the build's prefix run used the same cuts."""
    try:
        cuts, leak, main_ = (load_json(t.eval[k]) for k in ("cuts", "leak", "main"))
    except (OSError, ValueError) as e:
        return ERROR, f"cut set, leak report or prefix report missing: {e}", {}
    if rc not in (0, 1):
        return ERROR, f"leak control run rc {rc}", {}
    want, bad, det = cuts.get("verified") or [], [], {"cuts": cuts.get("verified"), "leak": {}, "clean": {}}
    if not cuts.get("ok") or len(want) < 2:
        return FAIL, f"{len(want)} verified cut(s) (DEV-2 needs at least 2 strictly inside 240, D and W)", det
    for name, rep in (("leak control", leak), ("build", main_)):
        got = [r.get("cuts") for r in rep.get("results", []) if r.get("mode") == "prefix"]
        if got != [want]:
            bad.append(f"the {name} ran cuts {got}, not {want}")
    runs = next((r.get("runs") or [] for r in leak.get("results", []) if r.get("mode") == "prefix"), [])
    for tf in ("240", "D", "W"):
        for r in runs:
            sig = r.get("signals") or {}
            lk = [sig.get(f"leak {tf} {x}") or {"error": "absent"} for x in ("high", "low")]
            cl = [sig.get(f"clean {tf} {x}") or {"error": "absent"} for x in ("high", "low")]
            if any("error" in x for x in lk + cl):
                bad.append(f"{tf} control plot missing at cut {r.get('prefix')}")
                continue
            det["leak"].setdefault(tf, []).append(sum(x["mismatches"] for x in lk))
            det["clean"].setdefault(tf, []).append(sum(x["mismatches"] for x in cl))
        if len(det["leak"].get(tf) or []) != len(want) or not all(det["leak"][tf]):
            bad.append(f"the planted {tf} leak is not visible at every cut {det['leak'].get(tf)}")
        if any(det["clean"].get(tf) or [1]):
            bad.append(f"the shifted {tf} request differs {det['clean'].get(tf)}")
    if bad:
        return FAIL, "; ".join(bad), det
    return PASS, f"{len(want)} cuts inside 240, D and W; the planted leak differs for each HTF at every cut, its shifted twin at none", det


def ev_hook(ctx, t, rc, log):
    p = t.eval["report"]
    if rc != 0 or not os.path.isfile(p):
        tail = [ln for ln in _read(log).splitlines() if ln.strip() and not ln.startswith("#")][-1:]
        return ERROR, f"t5_hooks.py rc {rc}: {(tail or [''])[0][:240]}", {}
    d = load_json(p)
    if not d.get("ok") or d.get("base_sha256") != ctx.pine_sha:
        return ERROR, "the hooked copy does not belong to the build under test", {}
    with ctx.cache_lock:
        ctx.header["hooked_copy"] = {k: d.get(k) for k in ("base_sha256", "hooked_sha256", "t5_hooks_sha256", "lines_added")}
    return DONE, f"base {d['base_sha256'][:12]}, hooked {d['hooked_sha256'][:12]}: {d['lines_added']} lines added, none changed (R-151)", ctx.header["hooked_copy"]


def ev_blind_build(ctx, t, rc, log):
    """DEV-66: the three blind controls are copies of the build under test, and their hashes stand in the header now."""
    p = t.eval["report"]
    if rc != 0 or not os.path.isfile(p):
        tail = [ln for ln in _read(log).splitlines() if ln.strip() and not ln.startswith("#")][-1:]
        return ERROR, f"blind controls: rc {rc}: {(tail or [''])[0][:240]}", {}
    d = load_json(p)
    if d.get("base_sha256") != ctx.pine_sha or len(d.get("controls") or {}) < 3 or len({x["control_sha256"] for x in d["controls"].values()} | {ctx.pine_sha}) != len(d["controls"]) + 1:
        return ERROR, "blind controls: not three different copies of the build under test", {}
    with ctx.cache_lock:
        ctx.header["blind_controls"] = {k: {n: x[n] for n in ("script_sha256", "control_sha256", "hooked_sha256")} for k, x in d["controls"].items()}
        with open(os.path.join(ctx.outd, "HEADER_BLIND.json"), "w", encoding="utf-8") as f:
            json.dump({"pine": ctx.header.get("pine"), "blind_controls": ctx.header["blind_controls"], "written_utc": utcnow()}, f, indent=1)
    return DONE, f"{len(d['controls'])} blind controls built on {ctx.pine_sha[:12]}; hashes in the header (DEV-66)", ctx.header["blind_controls"]


def ev_blind_control(ctx, t, rc, log):
    """DEV-66: a blind control must FAIL under the amended rule and under the pre-results rule. Nothing else counts."""
    p = t.eval["report"]
    if rc not in (0, 1, 3) or not os.path.isfile(p):
        return ERROR, f"start_point_check rc {rc} or no report on the blind control", {}
    if not ctx.header.get("blind_controls"):
        return ERROR, "the control's hashes were not in the header before this evaluation (DEV-66)", {}
    rep = load_json(p)
    v, two = rep.get("verdict"), (rep.get("pre_results") or {}).get("status")
    det = {"verdict": v, "failed": rep.get("failed"), "pre_results": two, "pre_results_failed": (rep.get("pre_results") or {}).get("failed")}
    if v == "FAIL" and two == FAIL:
        return PASS, "blind control FAILS under both readings, as it must: " + ", ".join(rep.get("failed") or []), det
    if any(isinstance(x, str) and x.startswith("PASS") for x in (v, two)):
        return FAIL, f"EVALUATOR GAP: the blind control reads {v} (amended) and {two} (pre-results); a P6-S1 PASS is blocked (DEV-66)", det
    return NOT_RUN, f"the blind control has no two verdicts: {v} (amended), {two} (pre-results)", det


def ev_control_detected(ctx, t, rc, log):
    """A planted P6-S1 control judged by start_point_check.py --clean: rc 0 = detected, 1 = the control passes."""
    p = t.eval["report"]
    tail = ([ln for ln in _read(log).splitlines() if ln.strip() and not ln.startswith("#")] or [""])[-1][:300]
    if rc == 0 and os.path.isfile(p):
        return PASS, "planted control DETECTED", {}
    if rc == 1:
        return FAIL, f"the planted control was not detected: the checker shows no sensitivity to it. {tail}", {}
    return ERROR, f"start_point_check rc {rc}: {tail}", {}


def ev_json_verdict(ctx, t, rc, log):
    """dol_hold_eval.py: rc 0 and, where a JSON verdict is printed, PASS."""
    m = re.findall(r'"verdict"\s*:\s*"(\w+)"', _read(log))
    ok = rc == 0 and (not t.eval.get("need_verdict") or (m and all(x == "PASS" for x in m)))
    if rc not in (0, 1):
        return ERROR, f"rc {rc}", {"verdicts": m}
    return (PASS if ok else FAIL), f"rc {rc}" + (f", verdict {', '.join(m)}" if m else ""), {"verdicts": m}


def ev_part_json(ctx, t, rc, log):
    """A part of a split tool: its JSON is there. The verdict is made by the merge step."""
    if not os.path.isfile(t.eval["json"]) or rc not in (0, 1, 3):
        return ERROR, f"rc {rc}{'' if os.path.isfile(t.eval['json']) else '; no JSON'}", {}
    return DONE, f"rc {rc}", {}


def ev_stress_run(ctx, t, rc, log):
    """One scenario of run_stress.mjs. A scenario that raised leaves its own failure record, which check_stress reads as a
    C1 FAIL. A process that died without a record is an ERROR: no verdict is made up for it."""
    p = t.eval["result"]
    if not os.path.isfile(p):
        return ERROR, f"run_stress rc {rc}; no result file", {}
    m = _head_field_ok(p)
    if rc != 0 and m is not False:
        return ERROR, f"run_stress rc {rc}", {}
    if m is False:
        return DONE, "the scenario raised: recorded for C1", {"full_ok": m}
    tf = _tail_field(p)
    det = {"full_ok": m, "missing_timeframes": tf.get("missing_tfs"), "unknown_tickers": tf.get("unknown_tickers")}
    if tf.get("missing_tfs") is None:
        return ERROR, "the result lists no missing_tfs field", det
    return DONE, "ran", det


def _head_field_ok(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        m = re.search(r'"full"\s*:\s*\{\s*"ok"\s*:\s*(true|false)', f.read(200_000))
    return None if not m else m.group(1) == "true"


def ev_check_run(ctx, t, rc, log):
    return (DONE if rc == 0 else ERROR), f"check_stress rc {rc}", {}


def ev_stress_checks(ctx, t, rc, log):
    p = t.eval["summary"]
    if not os.path.isfile(p):
        return ERROR, "no check_stress summary", {}
    s = load_json(p).get("results") or {}
    scen = t.eval["scenarios"]
    if not scen:
        return NOT_RUN, "no scenario in this run carries the check", {}
    tally, fails, notrun = {}, [], []
    for sid in scen:
        if sid not in s:                                    # a scenario the summary does not hold was never checked
            notrun.append(f"{sid} (not in the summary)")
            continue
        for c in t.eval["checks"]:
            st = ((s.get(sid) or {}).get(c) or {}).get("status", "n/a")
            tally[st] = tally.get(st, 0) + 1
            if st == FAIL:
                fails.append(f"{sid} {c}")
            elif st == NOT_RUN:
                notrun.append(f"{sid} {c}")
    det = {"tally": tally, "fail": fails[:50], "not_run": notrun[:50]}
    if fails:
        return FAIL, f"{len(fails)} FAIL: " + ", ".join(fails[:6]) + (" ..." if len(fails) > 6 else ""), det
    if notrun:
        return NOT_RUN, f"{len(notrun)} NOT RUN: " + ", ".join(notrun[:6]), det
    if not tally.get(PASS):
        return NOT_RUN, "no applicable check ran", det
    return PASS, f"{tally.get(PASS)} PASS, {tally.get('n/a', 0)} n/a", det


def ev_stress_c8(ctx, t, rc, log):
    p = t.eval["summary"]
    if not os.path.isfile(p):
        return ERROR, "no check_stress summary", {}
    c8 = load_json(p).get("C8_scale") or {}
    st = c8.get("status")
    return (PASS if st == PASS else FAIL if st == FAIL else NOT_RUN), f"C8_scale {st}", {"C8": c8}


def ev_verdict_identity(ctx, t, rc, log):
    a, b = t.eval["a"], t.eval["b"]
    if not (os.path.isfile(a) and os.path.isfile(b)):
        return NOT_RUN, "both SUTs' check summaries are needed", {}
    sa, sb = load_json(a).get("results") or {}, load_json(b).get("results") or {}
    diff = []
    absent = [i for i in t.eval["scenarios"] if i not in sa or i not in sb]
    idle = [f"{i} {c}" for i in t.eval["scenarios"] for c in (set(sa.get(i) or {}) | set(sb.get(i) or {})) - {"C9_perf"}
            if NOT_RUN in (((sa.get(i) or {}).get(c) or {}).get("status"), ((sb.get(i) or {}).get(c) or {}).get("status"))]
    for sid in t.eval["scenarios"]:
        ca, cb = sa.get(sid) or {}, sb.get(sid) or {}
        for c in sorted(set(ca) | set(cb)):
            if c == "C9_perf":
                continue
            x, y = (ca.get(c) or {}).get("status"), (cb.get(c) or {}).get("status")
            if x != y:
                diff.append(f"{sid} {c}: P {x} / R {y}")
    diff = [d for d in diff if NOT_RUN not in d]
    if not diff and (absent or idle):                       # two missing verdicts are not an identical verdict
        return NOT_RUN, f"{len(absent)} scenario(s) without a summary, {len(idle)} check(s) NOT RUN: " + ", ".join((absent + sorted(idle))[:6]), {"absent": absent}
    return (PASS if not diff else FAIL), (f"{len(diff)} differing verdicts: " + "; ".join(diff[:6]) if diff else "identical check verdicts"), {"diff": diff[:100]}


EVAL = {k[3:]: v for k, v in globals().items() if k.startswith("ev_")}


# -------------------------------------------------------------------------------------------- internal tests (no cmd)
def in_vp_hash(ctx, t, done):
    h = ctx.header["vp"]
    return PASS, f"head -n {h['head_lines']} sha256 = frozen {h['frozen'][:12]}…", {}, []


def in_prereg(ctx, t, done):
    p = os.path.join(ROOT, ctx.suite["vp"]["prereg"])
    if not os.path.isfile(p):
        return FAIL, f"{rel(p)} missing", {}, []
    tok = (_read(p).split() or [""])[0]
    return (PASS if tok == ctx.suite["vp"]["sha256"] else FAIL), f"prereg.sha256 holds {tok[:12]}…", {}, [p]


def in_file_present(ctx, t, done):
    paths = [t.spec["path"]] + list(t.spec.get("also") or [])
    miss = [rel(x) for x in paths if not os.path.isfile(x)]
    if miss:
        return (NOT_BUILT if t.gap else FAIL), f"missing: {', '.join(miss)}" + (f" ({t.gap})" if t.gap else ""), {}, []
    return PASS, "present", {"sha256": {rel(x): sha256_file(x) for x in paths}}, paths


DATA_AUDIT = os.path.join(HERE, "..", "data_touch_audit.py")
IN_SAMPLE = ("Every result on D1-D7, D9 and D10 is design-in-sample (DATA_TOUCH §5 item 1): these tests can show conformance and harm, "
             "never a new edge.")


def data_audit():
    """(exit code, last line) of `data_touch_audit.py check`: 0 only when every reader of real data has its entry."""
    r = subprocess.run([sys.executable, "-I", DATA_AUDIT, "check"], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, ((r.stderr or r.stdout).strip().splitlines() or ["no output"])[-1][:200]


def in_data_touch(ctx, t, done):
    """DEV-96: DATA_TOUCH.md is there and its audit is clean on this very checkout. Run again at every start, never reused."""
    st, why, det, ev = in_file_present(ctx, t, done)
    if st != PASS:
        return st, why, det, ev
    rc, last = data_audit()
    return (PASS, "data-use audit clean", det, ev) if rc == 0 else (FAIL, f"data_touch_audit.py check exits {rc}: {last}", det, ev)


def in_file_glob(ctx, t, done):
    hits = sorted(globmod.glob(t.spec["glob"]))
    if not hits:
        return NOT_BUILT, f"nothing at {rel(t.spec['glob'])} ({t.gap})", {}, []
    return NOT_RUN, f"{len(hits)} file(s) present; the runner has no evaluator for them yet ({t.gap}): fail-closed", {}, hits


def in_gated_build(ctx, t, done):
    sys.path.insert(0, os.path.join(ctx.paths["P6"], "shard"))
    import shardlib as SH
    ok, why = SH.gate_record(_read(ctx.paths["STEP_LOG"]), ctx.pine_sha)          # DEV-99: a passed gate of this build, not a mention of its sha256
    return (PASS if ok else FAIL), (f"STEP_LOG.md: gate PASS of this build, {why}" if ok else f"{why} (DEV-62: a result on it is not read)"), {}, []


def in_budgets(ctx, t, done):
    b = t.spec["budgets"]
    cnt = pine_counts(_read(ctx.pine))
    lint = done.get("VP-C1/lint-all") or {}
    txt = _read(os.path.join(ROOT, lint["log"])) if lint.get("log") else ""
    m = re.search(r"request\.\* calls: (\d+) \((\d+) unique; (\d+) tuple elements", txt)
    req = {"calls": int(m.group(1)), "unique": int(m.group(2)), "tuple_elements": int(m.group(3))} if m else None
    bad = []
    if cnt["plots"] != b["plots"]:
        bad.append(f"{cnt['plots']} plot calls (R-106: {b['plots']})")
    if cnt["alertcondition"] != b["alertconditions"]:
        bad.append(f"{cnt['alertcondition']} alertcondition (R-106: {b['alertconditions']})")
    if cnt["declared"] > b["max_plot_counts"]:
        bad.append(f"{cnt['declared']} declared > {b['max_plot_counts']}")
    if req is None:
        bad.append("request counts not read (lint log missing)")
    else:
        if req["unique"] > b["requests"]:
            bad.append(f"{req['unique']} request.* > {b['requests']}")
        if req["tuple_elements"] > b["tuple_elements"]:
            bad.append(f"{req['tuple_elements']} tuple elements > {b['tuple_elements']}")
    det = {"counts": cnt, "requests": req, "budgets": b}
    return (PASS if not bad else FAIL), ("; ".join(bad) or f"{cnt['plots']} plots + {cnt['alertcondition']} alertcondition = {cnt['declared']}; "
                                         f"{req['unique']} requests, {req['tuple_elements']} tuple elements"), det, [ctx.pine]


def in_probe_budget(ctx, t, done):
    p = ctx.paths["PROBE"]
    cnt = pine_counts(_read(p))
    lim = t.spec["budgets"]["max_plot_counts"]
    if cnt["declared"] <= lim:
        return PASS, f"probe declares {cnt['declared']} plot counts (<= {lim})", {"counts": cnt}, [p]
    # DEV-57 §1.3: the bound holds for a probed file that is compiled on TradingView. The S20 probe is a PineTS-only file.
    return DONE, (f"probe declares {cnt['declared']} plot counts; the bound of {lim} holds only for a probe compiled on TradingView (DEV-57), "
                  "and this one runs under PineTS only: recorded, no verdict"), {"counts": cnt}, [p]


def in_missing_tf(ctx, t, done):
    seen, bad_tf, bad_tk, unproven = 0, {}, {}, []
    for r in done.values():
        det = r.get("details") or {}
        if det.get("planted"):                                 # DEV-62's own control: its timeframe is missing on purpose
            continue
        if det.get("dev62_unproven"):
            unproven.append(r["id"])
        if "full_ok" in det:                                   # a stress run: read when it finished (its file may be packed)
            if det.get("missing_timeframes") is not None:
                seen += 1
                if det["missing_timeframes"]:
                    bad_tf[r["id"]] = det["missing_timeframes"]
                if det.get("unknown_tickers"):
                    bad_tk[r["id"]] = det["unknown_tickers"]
            continue
        if r["id"].startswith(("stress/R/", "plugin/")):
            continue
        for ev in r.get("evidence") or []:
            p = os.path.join(ROOT, ev)
            if not (p.endswith(".json") and (os.path.isfile(p) or ev in ctx.remote_meta)):
                continue
            try:
                if ev in ctx.remote_meta and not os.path.isfile(p):      # read on the machine that made it (shard/shardlib.py)
                    d = ctx.remote_meta[ev]
                else:
                    # a run file with the probe is 40 MB and more: its meta is the first key
                    d = load_json(p) if os.path.getsize(p) < 20_000_000 else {"meta": _head_meta(p), "full": _tail_field(p)}
            except (OSError, ValueError):
                continue
            metas = []
            if isinstance(d, dict) and isinstance(d.get("meta"), dict):
                metas.append(d["meta"])
            for k in ("full", "prefix"):
                if isinstance(d, dict) and isinstance(d.get(k), dict):
                    metas.append(d[k])
            for m in metas:
                if "missing_timeframes" in m or "missing_tfs" in m or "unknown_tickers" in m:
                    seen += 1
                    mt = list(m.get("missing_timeframes") or m.get("missing_tfs") or [])
                    ut = list(m.get("unknown_tickers") or [])
                    if mt:
                        bad_tf[ev] = mt
                    if ut:
                        bad_tk[ev] = ut
    ctx.header["missing_timeframes"], ctx.header["unknown_tickers"] = bad_tf, bad_tk
    if not seen:
        return NOT_RUN, "no run meta read (no harness result in this run)", {}, []
    if bad_tf or bad_tk:
        return FAIL, f"{len(bad_tf)} result(s) with missing timeframes, {len(bad_tk)} with unknown tickers", {"missing": bad_tf, "unknown": bad_tk}, []
    if unproven:
        return NOT_RUN, f"{len(unproven)} result(s) do not show that every timeframe was served", {"unproven": unproven}, []
    return PASS, f"missing_timeframes = [] and unknown_tickers = [] on {seen} run meta(s)", {}, []


def in_header(ctx, t, done):
    h = ctx.header
    miss = [k for k, v in h["harness"].items() if not v["sha256"]]
    bad = ([f"harness file(s) missing: {miss}"] if miss else []) + ([] if h["pine"]["sha256"] else ["no .pine hash"]) + \
          ([] if h["node"] else ["node version unknown"]) + ([] if h["pinets"] else ["PineTS version unknown"]) + \
          ([] if h["git"]["sha"] else ["git SHA unknown"])
    return (PASS if not bad else FAIL), ("; ".join(bad) or f"git {h['git']['sha'][:10]}, {len(h['harness'])} harness files, "
                                         f"{len(h['data'])} data files hashed, node {h['node']}, PineTS {h['pinets']}"), {}, []


def in_pack(ctx, t, done):
    n = 0
    for i in t.spec["runs"]:
        for p in (done.get(i) or {}).get("outputs_sha") or {}:
            f = os.path.join(ROOT, p)
            if os.path.isfile(f):
                with open(f, "rb") as a, gzip.open(f + ".gz.tmp", "wb", 4) as b:
                    shutil.copyfileobj(a, b, 1 << 20)
                os.replace(f + ".gz.tmp", f + ".gz")
                os.remove(f)
                n += 1
    return DONE, f"{n} result file(s) packed as .json.gz (their hashes above are those of the unpacked files)", {}, []


def in_pre_results(ctx, t, done):
    """DEV-66: both readings of every P6-S1 pair in one table (a report row; the labels count on the pairs' own rows)."""
    rows, lack = {}, []
    for d in t.deps:
        x = (done.get(d) or {}).get("details") or {}
        two = (x.get("pre_results") or {}).get("status")
        rows[d] = {"amended": x.get("verdict"), "pre_results": two, "pre_results_failed": (x.get("pre_results") or {}).get("failed")}
        if not x.get("verdict") or not two:
            lack.append(d)
    only = [d for d, x in rows.items() if x["pre_results"] == FAIL and (done.get(d) or {}).get("status") == PASS_AMENDED]
    det = {"pairs": rows, "amended_rule_only": only}
    if lack or not rows:
        return NOT_RUN, f"{len(lack)} of {len(rows)} pair(s) have no two readings: {', '.join(lack[:4])}", det, []
    return PASS, f"{len(rows)} pair(s) reported under both rules; {len(only)} pass only under the amended rule", det, []


def in_vp7_reports(ctx, t, done):
    """REDTEAM_60.md and FAILURES.md (VP §7, §4.9). A full run of every family also publishes them to phase6/."""
    jd = {sut: next((r["evidence"] for i, r in done.items() if i == f"plugin/check_apex/{tag}"), None) for sut, tag in RP.SUTS}
    js = {sut: next((os.path.join(ROOT, e) for e in ev or [] if e.endswith(f"check_apex_{tag}.json")), None)
          for (sut, tag), ev in zip(RP.SUTS, jd.values())}
    rows = RP.redteam_rows(os.path.join(ctx.paths["P6"], "xassert", "redteam_map.json"), js)
    for sut, tag in RP.SUTS:
        mt = (done.get(f"plugin/check_apex/{tag}") or {}).get("dev62")
        for row in rows if mt else []:
            if row[sut][0] == PASS:
                row[sut] = (NOT_RUN, f"missing timeframe {', '.join(mt)} in the runs behind it (DEV-62)")
    ent = RP.failure_entries(done, rows)
    other = [r for r in done.values() if r["status"] in (ERROR, NOT_RUN, NOT_BUILT)]
    label = ctx.suite["dry_run"]["label"] if ctx.dry else ("PARTIAL RUN (--only)" if ctx.only else None)
    prev = _read(os.path.join(ctx.paths["P6"], "FAILURES.md"))
    paths, open_ = [], {}
    for d in [ctx.outd] + ([ctx.paths["P6"]] if ctx.publish else []):
        a, b = os.path.join(d, "REDTEAM_60.md"), os.path.join(d, "FAILURES.md")
        tally = RP.write_redteam(a, rows, ctx.header, label)
        open_ = RP.write_failures(b, ent, ctx.header, other, label, prev)
        paths += [a, b]
    det = {"redteam": tally, "failures": len(ent), "triage_open": open_, "published": ctx.publish}
    if len(rows) != 60 or any(r["name"].startswith("(name not") for r in rows):
        return ERROR, "the red-team map does not hold 60 tests", det, paths
    if open_:
        return NOT_RUN, f"written; {len(open_)} of {len(ent)} failure(s) have no complete triage entry in FAILURES.md (§4.9)", det, paths
    return PASS, f"written: 60 red-team rows for each SUT, {len(ent)} failure(s) with their triage", det, paths


def in_results_written(ctx, t, done):
    return PASS, "RESULTS.json and RESULTS.md written by this run", {}, [os.path.join(ctx.outd, "RESULTS.json"), os.path.join(ctx.outd, "RESULTS.md")]


INTERNAL = {k[3:]: v for k, v in globals().items() if k.startswith("in_")}


# ------------------------------------------------------------------------------------------------------- execution
def _safe(tid):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", tid)


def _requirements(ctx, t):
    miss = [rel(p) for p in t.requires if not os.path.exists(p)]
    for path, pat, what in t.requires_grep:
        if not os.path.isfile(path) or not re.search(pat, _read(path)):
            miss.append(what)
    if miss:
        return NOT_BUILT, "missing: " + "; ".join(miss) + (f" (gap {t.gap})" if t.gap else "")
    env = [rel(p) for p in t.env_requires if not os.path.exists(p)]
    if env:
        return NOT_RUN, "environment: " + ", ".join(env) + " absent"
    return None


_CODE_EXT = (".py", ".mjs", ".cjs", ".js", ".sh")
_SHA_MEMO, _SHA_LOCK = {}, threading.Lock()


def _sha_memo(path):
    """sha256 of a file, remembered per (path, size, mtime) inside this process: the key of each task reads its inputs."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    k = (os.path.abspath(path), st.st_size, st.st_mtime_ns)
    with _SHA_LOCK:
        if k in _SHA_MEMO:
            return _SHA_MEMO[k]
    h = sha256_file(path)
    with _SHA_LOCK:
        _SHA_MEMO[k] = h
    return h


def _arg_files(x, cwd):
    """The files a command element names: PATH, PATH@TF, PATH,SYMBOL,TF[,DS] (relative names against the cwd)."""
    out = []
    for c in dict.fromkeys([x, x.split("@")[0], x.split(",")[0]]):
        fp = c if os.path.isabs(c) else os.path.join(cwd, c)
        if c and os.path.isfile(fp):
            out.append(os.path.abspath(fp))
    return out


def _cache_key(ctx, t, cmd, deps):
    """The --resume key: everything the command reads, and nothing else. A change in a file that this task does not use
    (another tool, the suite, this runner) must not throw away a finished multi-hour run; a change in any file it does
    use must. The verdict itself is never reused: the evaluator runs again on the stored outputs."""
    files, dirs = set(), set()
    own = {os.path.abspath(x) for x in t.outputs}                 # what the command writes is not one of its inputs
    for x in [str(c) for c in cmd]:
        for fp in _arg_files(x, t.cwd):
            if fp in own:
                continue
            if fp.startswith(ctx.outd + os.sep) and fp not in (ctx.vars.get("HOOKED"),):
                if os.path.dirname(fp) not in (os.path.join(ctx.outd, "contracts"), os.path.join(ctx.outd, "manifests"), os.path.join(ctx.outd, "data")):
                    continue                                  # another task's output: covered by the dependency part
            files.add(fp)
            if fp.endswith(_CODE_EXT) and not fp.startswith(HERE + os.sep):
                # the sources a script imports: its own folder (and the parent of a tests/ folder)
                d = os.path.dirname(fp)
                dirs.add(d)
                if os.path.basename(d) == "tests":
                    dirs.add(os.path.dirname(d))
                if fp.endswith(".py") and d.startswith(ctx.paths["P6"] + os.sep) or d == ctx.paths["P6"]:
                    dirs.update({ctx.paths["REF"], ctx.paths["TOOLS"], ctx.paths["MATH"], os.path.join(ROOT, "apex/APEX_TESTS/phase5/ref")})
                if d == ctx.paths["STRESS"]:
                    dirs.add(ctx.paths["PINE_DIR"])
    for x in t.data:
        files.update(_arg_files(x, t.cwd))
    for pat in t.key_extra:
        files.update(os.path.abspath(f) for f in globmod.glob(pat, recursive=True) if os.path.isfile(f))
    for d in dirs:
        if os.path.isdir(d) and not d.startswith(ctx.outd):
            files.update(os.path.join(d, fn) for fn in os.listdir(d) if fn.endswith(_CODE_EXT) and os.path.isfile(os.path.join(d, fn)))
    h = ctx.header or {}
    # the same task has the same key in another checkout (DEV-84): the repository, the interpreters and the run folder get names
    def name(x):
        for a, b in ((ctx.outd, "{OUTD}"), (ctx.py, "{PY}"), (ctx.node, "{NODE}"), (ROOT, "{ROOT}")):
            x = x.replace(a, b)
        return x
    files -= {os.path.abspath(ctx.py), os.path.abspath(ctx.node)}      # their versions are under "tools"
    blob = {"id": t.id, "cmd": [name(str(x)) for x in cmd], "cwd": rel(t.cwd), "files": {name(f): _sha_memo(f) for f in sorted(files)}, "dry": ctx.dry,
            "tools": [h.get("node"), h.get("pinets"), h.get("python"), h.get("python_packages")],
            "deps": {d: {"key": r.get("key"), "outputs": {name(os.path.join(ROOT, p)): x for p, x in (r.get("outputs_sha") or {}).items()}}
                     for d, r in sorted(deps.items())}}
    return hashlib.sha256(json.dumps(blob, sort_keys=True).encode()).hexdigest()


def _substitute(cmd):
    """@read:FILE in a command becomes the one line an earlier step wrote to FILE (the DEV-2 cut list)."""
    out = []
    for x in cmd:
        if isinstance(x, str) and x.startswith("@read:"):
            txt = _read(x[6:]).split()
            if len(txt) != 1:
                raise ValueError(f"{rel(x[6:])} does not hold one value")
            x = txt[0]
        out.append(x)
    return out


def _intact(path, sha):
    """The file still has its recorded hash; a packed one is hashed unpacked."""
    if os.path.isfile(path):
        return sha256_file(path) == sha
    if not os.path.isfile(path + ".gz"):
        return False
    h = hashlib.sha256()
    try:
        with gzip.open(path + ".gz", "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
    except (OSError, EOFError):
        return False
    return h.hexdigest() == sha


def _unpack(ctx, deps):
    """Give a reader back the packed files of the runs it depends on."""
    for r in deps.values():
        for p in r.get("outputs_sha") or {}:
            f = os.path.join(ROOT, p)
            with ctx.window_lock:
                if not os.path.isfile(f) and os.path.isfile(f + ".gz"):
                    with gzip.open(f + ".gz", "rb") as a, open(f + ".tmp", "wb") as b:
                        shutil.copyfileobj(a, b, 1 << 20)
                    os.replace(f + ".tmp", f)


def _rm(path):
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def execute(ctx, t, done, cached_only=False):
    """Run one task (or read its fixed, derived or stored result). With cached_only=True nothing is started: the return
    value is None when the task needs a process of its own."""
    base = {"id": t.id, "families": t.families, "stage": t.stage, "step": t.step, "dry": ctx.dry, "real": t.real,
            "note": t.note, "gap": t.gap, "cmd": None, "cwd": rel(t.cwd), "rc": None, "seconds": 0.0, "evidence": [],
            "log": None, "mode": None, "resumed": False, "details": {}}
    if t.preset:
        return dict(base, status=t.preset[0], reason=t.preset[1], mode="preset")
    deps = {d: done.get(d) for d in t.deps}
    hard = {d: r for d, r in deps.items() if d not in t.soft_after}
    soft = {d: r for d, r in deps.items() if d in t.soft_after}
    for d, r in hard.items():
        if r is None:
            return dict(base, status=NOT_RUN, reason=f"dependency {d} not in this run", mode="skipped")
        if r["status"] == NOT_BUILT:
            return dict(base, status=NOT_BUILT, reason=f"dependency {d}: {r['reason']}", mode="skipped")
        if r["status"] in (ERROR, NOT_RUN) or (r["status"] == FAIL and r.get("step")):
            return dict(base, status=NOT_RUN, reason=f"dependency {d} {r['status']}: {r['reason']}", mode="skipped")
        if t.preflight and r["status"] not in PASSING + (DONE, DRY):
            return dict(base, status=NOT_RUN, reason=f"VP-0 is not clean: {d} {r['status']} (VP §3.0, DEV-84)", mode="skipped")
    if soft and not hard and all(r is None or r["status"] in (ERROR, NOT_RUN, NOT_BUILT) for r in soft.values()):
        d, r = next(iter(soft.items()))
        return dict(base, status=NOT_BUILT if r and r["status"] == NOT_BUILT else NOT_RUN, mode="skipped",
                    reason=f"none of the {len(soft)} runs it reads finished ({d}: {(r or {}).get('reason')})")
    deps = {d: r for d, r in deps.items() if r is not None}
    req = _requirements(ctx, t)
    if req:
        return dict(base, status=req[0], reason=req[1], mode="skipped",
                    cmd=shlex.join(t.cmd) if t.cmd else None)
    # mode: a dry run never runs a command that reads the real data lab (VP §2.2)
    mode, cmd = "run", t.cmd
    if ctx.dry:
        dep_print = [d for d, r in hard.items() if r.get("mode") == "print"]
        printed = None
        if t.dry_mode == "print" or dep_print:
            printed = "real data: command printed, not run (VP §2.2)" if not dep_print else f"real data: not run in a dry run (needs {dep_print[0]})"
        else:
            if t.dry_mode == "plumb":
                mode, cmd = "plumb", (t.dry_cmd or t.cmd)
            elif t.dry_mode == "plugin":
                mode, cmd = "plumb", t.dry_cmd
                if not cmd:
                    printed = "plug-in has no dry-run arguments here: command printed, not run"
            if not printed and cmd and _touches_real(ctx, cmd, t.cwd):
                printed = "safety: the command reads apex/validation/data; printed, not run (VP §2.2)"
        if printed:
            shown = shlex.join(t.cmd) if t.cmd else (deps[t.uses].get("cmd") if t.uses else None)
            data = [rel(x) for x in t.data if os.path.abspath(x).startswith(ctx.paths["DATA"] + os.sep)]
            with ctx.cache_lock:
                for x in data:
                    if x not in ctx.header["data_declared_not_used"]:
                        ctx.header["data_declared_not_used"].append(x)
            return dict(base, status=DRY, reason=printed, mode="print", cmd=shown, data_declared=data)
    t0 = time.time()
    if t.internal:
        st, why, det, ev = INTERNAL[t.internal](ctx, t, done)
        evr = [rel(p) for p in ev]
        return dict(base, status=st, reason=why, details=det, evidence=evr, mode="internal", seconds=round(time.time() - t0, 3))
    if t.uses and not cmd:
        used = done[t.uses]
        rc, log = used.get("rc"), os.path.join(ROOT, used["log"]) if used.get("log") else None
        st, why, det = EVAL[t.eval["kind"]](ctx, t, rc if rc is not None else -1, log)
        ev = sorted(set(used.get("evidence") or []))
        return dict(base, status=st, reason=why, details=det, evidence=ev, mode=used.get("mode"), cmd=used.get("cmd"),
                    log=used.get("log"), rc=rc, resumed=used.get("resumed", False))
    if not cmd:
        st, why, det = EVAL[t.eval["kind"]](ctx, t, 0, None)
        ev = [rel(t.eval[k]) for k in ("summary", "report", "json", "a", "b") if isinstance(t.eval.get(k), str) and os.path.isfile(t.eval[k])]
        return dict(base, status=st, reason=why, details=det, evidence=ev, mode="derived")
    try:
        cmd = _substitute(cmd)
    except ValueError as e:
        return dict(base, status=ERROR, reason=str(e), mode="skipped", cmd=shlex.join(cmd))
    for w in t.windows:
        if not ctx.dry:
            ctx.materialise(w)
    if ctx.dry and ctx.vars["PLUMB_GZ"] in cmd:
        ctx.plumb_csv()
    if ctx.dry and any(ctx.vars["PLUMB_30"] in str(x) for x in cmd):
        ctx.plumb_lower()
    for x in t.data + [ctx.dataset_path(w) for w in t.windows]:
        if os.path.isfile(x) and (not ctx.dry or not os.path.abspath(x).startswith(ctx.paths["DATA"] + os.sep)):
            h = _sha_memo(x)
            with ctx.cache_lock:
                ctx.header["data"].setdefault(rel(x), h)
    log = os.path.join(ctx.outd, "logs", _safe(t.id) + ".log")
    key = _cache_key(ctx, t, cmd, deps)
    # files this command writes: the declared outputs and each evaluator path that the command line names. (An evaluator
    # path the command does not name belongs to another task and is only read.)
    line = "\n".join(map(str, cmd))
    read = [t.eval[k] for k in ("report", "json", "summary") if isinstance(t.eval.get(k), str)]
    outs = list(dict.fromkeys(t.outputs + [x for x in read if x in line]))
    if ctx.resume:
        with ctx.cache_lock:
            c = ctx.cache.get(t.id)
        if c and c.get("key") == key and all(ctx.remote.get(p) == h or _intact(os.path.join(ROOT, p), h) for p, h in (c.get("files") or {}).items()):
            res = _judge(ctx, t, base, c, cmd, mode, log, read, outs, key)
            if res["status"] != ERROR:
                return dict(res, resumed=True)
    if cached_only:
        return None
    free = G.free_disk_gb(ctx.outd)
    if free < G.MIN_FREE_DISK_GB:
        return dict(base, status=NOT_RUN, reason=f"disk guard: {free:.1f} GB free, {G.MIN_FREE_DISK_GB:g} GB needed", mode="skipped", cmd=shlex.join(cmd))
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with ctx.cache_lock:
        if ctx.cache.pop(t.id, None):                          # the stored result is about to be overwritten
            ctx.save_cache()
    try:
        for x in outs:                                         # a stale file must never be read as this run's output
            _rm(x)
            _rm(x + ".gz") if x.endswith(".json") else None
            os.makedirs(os.path.dirname(x), exist_ok=True)
        if t.checkpoint:
            mark = os.path.join(t.checkpoint, ".p6_key")
            if _read(mark) != key:
                if not os.path.abspath(t.checkpoint).startswith(ctx.outd + os.sep):
                    raise OSError(f"checkpoint folder {t.checkpoint} is outside the run folder")
                _rm(t.checkpoint)
                os.makedirs(t.checkpoint)
                with open(mark, "w", encoding="utf-8") as f:
                    f.write(key)
    except OSError as e:
        return dict(base, status=ERROR, reason=f"outputs of an earlier run could not be cleared: {e}", mode="skipped", cmd=shlex.join(cmd))
    _unpack(ctx, deps)
    timeout = t.timeout or (2700 if ctx.dry else 6 * 3600)
    if ctx.pine_sha and (not os.path.isfile(ctx.pine) or sha256_file(ctx.pine) != ctx.pine_sha):
        return dict(base, status=ERROR, reason="the .pine is not the build in the header (it changed since the runner started): nothing was run", mode="skipped",
                    cmd=shlex.join(map(str, cmd)))
    if ctx.stopping:
        return dict(base, status=ERROR, reason="stopped with the runner", mode="skipped")

    def started(pid):
        ctx.children.add(t.id, pid)
        if ctx.stopping:                                       # the stop signal came while this child was starting
            G._signal_group(pid, signal.SIGTERM)
    with open(log, "w", encoding="utf-8") as lf:
        lf.write(f"# {utcnow()} cwd={rel(t.cwd)}\n# {shlex.join(map(str, cmd))}\n")
        lf.flush()
        run = G.run_child([str(x) for x in cmd], t.cwd, lf, timeout, env=child_env(t, cmd), on_start=started)
        ctx.children.remove(t.id)
    c = {"key": key, "rc": run["rc"], "seconds": round(time.time() - t0, 1), "peak_rss_gb": run["peak_rss_gb"], "ended_utc": utcnow()}
    broken = (run["error"] or (f"timeout after {timeout} s" if run["timed_out"] else None) or ("stopped with the runner" if ctx.stopping else None)
              or (f"stopped by signal {-run['rc']}" + (" (out of memory?)" if run["rc"] == -9 else "") if run["rc"] is not None and run["rc"] < 0 else None))
    if not broken and ctx.pine_sha and (not os.path.isfile(ctx.pine) or sha256_file(ctx.pine) != ctx.pine_sha):
        broken = "the .pine changed while the runner worked: this result is not of the build in the header"
    if broken:
        return dict(base, status=ERROR, reason=broken, rc=run["rc"], seconds=c["seconds"], peak_rss_gb=run["peak_rss_gb"], ram_gb=round(t.ram_gb, 1),
                    log=rel(log), evidence=[rel(log)], mode=mode, cmd=shlex.join(map(str, cmd)))
    c["files"] = {rel(x): sha256_file(x) for x in [log] + outs if os.path.isfile(x)}
    res = _judge(ctx, t, base, c, cmd, mode, log, read, outs, key)
    c["verdict"] = [res["status"], res["reason"], res["details"]]
    if res["status"] != ERROR:                                 # an ERROR is never stored: --resume runs it again
        with ctx.cache_lock:
            ctx.cache[t.id] = c
            ctx.save_cache()
    return res


def _judge(ctx, t, base, c, cmd, mode, log, read, outs, key):
    """The result row of a finished command. It runs for new and for stored runs, so a changed evaluator is applied."""
    kind, rc = t.eval.get("kind"), c["rc"]
    lost = [rel(x) for x in t.outputs if not os.path.exists(x) and not os.path.exists(x + ".gz") and rel(x) not in ctx.remote]
    if c.get("verdict") and any(not os.path.isfile(x) and (os.path.isfile(x + ".gz") or rel(x) in ctx.remote) for x in t.outputs + outs):
        st, why, det = c["verdict"]                            # a packed output was judged before it was packed
    elif kind:
        try:
            st, why, det = EVAL[kind](ctx, t, rc, log)
        except Exception as e:  # noqa: BLE001 - an evaluator crash is an ERROR row, never a pass
            st, why, det = ERROR, f"evaluator {kind}: {type(e).__name__}: {e}", {}
    else:
        st, why, det = (DONE if rc == 0 else ERROR), f"rc {rc}", {}
    if lost and st in (DONE, PASS):
        st, why = ERROR, f"rc {rc}, but the command did not write {', '.join(lost[:3])}"
    evidence = [rel(x) for x in dict.fromkeys([log] + read + outs) if os.path.isfile(x) or os.path.isfile(x + ".gz") or rel(x) in ctx.remote]
    return dict(base, status=st, reason=why, details=det, evidence=evidence, log=rel(log), rc=rc, seconds=c["seconds"], mode=mode,
                cmd=shlex.join(map(str, cmd)), dry_note=t.dry_note if mode == "plumb" else None, key=key, ram_gb=round(t.ram_gb, 1),
                peak_rss_gb=c.get("peak_rss_gb"), outputs_sha={k: h for k, h in (c.get("files") or {}).items() if k != rel(log)})


def _touches_real(ctx, cmd, cwd):
    d = ctx.paths["DATA"] + os.sep
    for x in cmd:
        s = str(x).split("@")[0]
        if "/" in s and os.path.abspath(os.path.join(cwd, s)).startswith(d):
            return True
    return False


def ev_plugin(ctx, t, rc, log):
    """Generic plug-in contract (README): rc 0 PASS, 1 FAIL, 3 NOT RUN; an optional JSON {"families": {id: status}}."""
    if ctx.dry and rc == 2:
        return DRY, "plug-in rejected its dry-run arguments (rc 2): command printed only", {}
    fam = {}
    p = t.eval.get("json")
    if p and os.path.isfile(p):
        try:
            fam = (load_json(p).get("families") or {})
        except (OSError, ValueError):
            fam = {}
    rows = {}
    if p and os.path.isfile(p) and t.eval.get("row_families"):
        try:
            rows = load_json(p).get("rows") or {}
        except (OSError, ValueError, AttributeError):
            rows = {}
    for f, row in (t.eval.get("row_families") or {}).items():
        # a report-only row (DEV-75, DEV-76): PASS means that the report was made, there is no pass rule on its numbers
        x = rows.get(row) or {}
        st = {"RUN": PASS, "NOT RUN": NOT_RUN, "ERROR": ERROR}.get(x.get("status"), NOT_RUN)
        fam[f] = {"status": st, "reason": "reported; report-only, no pass rule" if st == PASS else (x.get("reason") or f"row {row} not in the report")}
    base, why = {0: PASS, 1: FAIL, 3: NOT_RUN}.get(rc, ERROR), f"plug-in rc {rc}"
    if p and os.path.isfile(p):                          # R-157: the rows of a family per verdict, NOT APPLICABLE among them
        for f, txt in (load_json(p).get("tallies") or {}).items():
            if f in fam:
                x = fam[f] if isinstance(fam[f], dict) else {"status": fam[f], "reason": why}
                fam[f] = dict(x, reason="; ".join(y for y in (x.get("reason"), "rows: " + txt) if y))
    ok14 = set(t.eval.get("r14_families") or []) if rc == 3 else set()
    st_of = lambda x: x.get("status") if isinstance(x, dict) else x                                          # noqa: E731
    if ok14 and any(st_of(fam.get(f)) == PASS_R14 for f in ok14):
        # DEV-86: exit 3 also means this label. It counts only with both counts of the alert comparison beside it.
        al = [r.get("alerts") or {} for r in load_json(p).get("runs") or []]
        n = [sum(int(x.get(k) or 0) for x in al) for k in ("n_common", "n_equal_r14")]
        if n[1] > 0:
            note = f"alerts equal as printed: {n[0]}, equal under R-14: {n[1]}"
            why += "; " + note
            for f in ok14:
                if st_of(fam.get(f)) == PASS_R14:
                    old = (fam[f].get("reason") or "") if isinstance(fam[f], dict) else ""
                    fam[f] = {"status": PASS_R14, "reason": "; ".join([note] + [y for y in old.split("; ") if y.startswith("rows: ")])}
            if all(st_of(x) in (PASS, PASS_R14) for x in fam.values()):
                base = PASS_R14
    return base, why, {"families": fam}


def _combine(sts):
    """Worst-first roll-up of checker verdicts. OUT OF SCOPE is dropped; NOT APPLICABLE is neutral; PASS needs at
    least one PASS and nothing else."""
    sts = [s for s in sts if not str(s).startswith("OUT OF SCOPE")]
    if not sts:
        return NOT_RUN, "no in-scope verdict reported"
    for bad in (FAIL, ERROR):
        if bad in sts:
            return FAIL, f"{sts.count(bad)} {bad}"
    if any(s not in (PASS, "NOT APPLICABLE") for s in sts):
        odd = sorted({s for s in sts if s not in (PASS, "NOT APPLICABLE")})
        return NOT_RUN, "not passed: " + ", ".join(f"{sts.count(s)} {s}" for s in odd)
    if PASS not in sts:
        return NOT_RUN, "only NOT APPLICABLE verdicts"
    return PASS, f"{sts.count(PASS)} PASS"


def ev_check_apex(ctx, t, rc, log):
    """check_apex.py JSON: {verdicts: {tag: {scenario: {check: {status}}}}, runlevel, redteam}. Each family maps to
    check ids (suite family_keys; 'X-*' = every X- check, '!X-PAR' = without that one, 'redteam' = the red-team rows).
    X-PAR has its own family from parity.py, which knows R-14 and the DEV-98 re-run; check_apex.py's copy knows neither."""
    p = t.eval.get("json")
    if rc not in (0, 1) or not p or not os.path.isfile(p):
        return ERROR, f"check_apex rc {rc}; no JSON at {rel(p) if p else '-'}", {}
    d = load_json(p)
    flat = []
    for tag, scen in (d.get("verdicts") or {}).items():
        for sid, chk in scen.items():
            for k, x in chk.items():
                flat.append((k, x.get("status")))
    for tag, chk in (d.get("runlevel") or {}).items():
        for k, x in chk.items():
            flat.append((k, x.get("status")))
    absent = d.get("absent") or []
    fams = {}
    for fam, keys in t.eval.get("family_keys", {}).items():
        sts = [NOT_RUN] * len(absent) if keys != ["redteam"] else []   # a scenario or a part without a verdict
        out = {k[1:] for k in keys if k.startswith("!")}
        for k in keys:
            if k == "redteam":
                # tests 57 and 60 are the separate family RT60-57,60 (NOT RUN by design, listed)
                sts += [r.get("result") for r in d.get("redteam") or [] if r.get("test") not in (57, 60)]
            elif k.endswith("*"):
                sts += [s for kk, s in flat if kk.startswith(k[:-1]) and kk not in out]
            else:
                sts += [s for kk, s in flat if kk == k]
        st, why = _combine(sts)
        fams[fam] = {"status": st, "reason": why}
    worst = _combine([f["status"] for f in fams.values()])[0] if fams else NOT_RUN
    judged = {k[1:] for keys in t.eval.get("family_keys", {}).values() for k in keys if k.startswith("!")}     # by another plug-in
    fails = {k for k, x in flat if x == FAIL} | {"redteam" for r in d.get("redteam") or [] if r.get("result") == FAIL}
    if rc == 1 and worst != FAIL and not (fails and fails <= judged):
        worst = FAIL
    return worst, "; ".join(f"{k} {v['status']} ({v['reason']})" for k, v in fams.items())[:600], {"families": fams}


EVAL["plugin"] = ev_plugin
EVAL["check_apex"] = ev_check_apex


def _est_seconds(ctx):
    """Per-task wall seconds from the latest finished run of the same mode (any .pine), for longest-first scheduling.
    Scheduling only: it changes the order tasks start in, never a command, input or verdict."""
    base = os.path.dirname(ctx.outd)
    mode = "-dry" if ctx.dry else "-full"
    try:
        runs = sorted(d for d in os.listdir(base) if d.endswith(mode) and os.path.join(base, d) != ctx.outd
                      and os.path.isfile(os.path.join(base, d, "RESULTS.json")))
    except OSError:
        runs = []
    for d in reversed(runs):
        try:
            with open(os.path.join(base, d, "RESULTS.json"), encoding="utf-8") as f:
                rows = json.load(f).get("tests") or []
            return {r["id"]: float(r.get("seconds") or 0) for r in rows if not r.get("resumed")}
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return {}


LONG_S = 60.0                                            # a task expected to take longer is "long" for scheduling


def _priority(t, est):
    """Longest expected task first; with no history, stress runs (the critical path) before everything else."""
    if t.id in est:
        return est[t.id]
    if re.match(r"^stress/(P2?|R)/[^/]+/run(/|$)", t.id):
        return 600.0 if "/default/" in t.id else 120.0
    if "live" in t.id or "repaint" in t.id or t.id.startswith(("VP-R1/", "VP-R2/", "VP-R4/")):
        return 100.0
    return 1.0


def pick_tasks(ready, running, jobs, est, admit=None):
    """The ready tasks to start now: as many as there are free workers, longest first, but while a short task waits
    the long ones hold at most jobs - 1 workers, and the kept worker takes the shortest waiting task (so the quick
    static and VP-0 rows come in early). A background task starts only when no other ready task can. `admit(t, out)`
    is the memory guard: a task it refuses stays ready. Deterministic; dependencies are already met for every task."""
    ready = sorted(ready, key=lambda t: (t.background, -_priority(t, est)))   # stable: registry order among equals
    n_long = sum(1 for x in running if _priority(x, est) >= LONG_S)
    free = jobs - sum(x.cpus for x in running)
    out = []
    while free > 0 and ready:
        t = ready[0]
        if _priority(t, est) >= LONG_S and n_long >= max(1, jobs - 1):
            short = [x for x in ready if _priority(x, est) < LONG_S]
            t = min(short, key=lambda x: _priority(x, est)) if short else ready[0]
        ready.remove(t)
        if t.cpus > free and (running or out):
            continue
        if admit and not admit(t, out):
            continue
        n_long += _priority(t, est) >= LONG_S
        free -= t.cpus
        out.append(t)
    return out


FREED = "memory is being freed for"


def _needs_memory(t):
    return bool((t.cmd or t.dry_cmd) and not t.preset and not t.internal)


def apply_dev62(t, res, done):
    """DEV-62: a run whose meta lists a missing timeframe is NOT RUN, never a pass. A row that reads such a run, directly
    or through its checks and plug-ins, cannot PASS either. Its FAIL stays a FAIL."""
    det = res.get("details") or {}
    miss = set(det.get("missing_timeframes") or []) if "full_ok" in det else set()
    for d in t.deps:
        miss |= set((done.get(d) or {}).get("dev62") or [])
    if miss:
        res = dict(res, dev62=sorted(miss, key=str))
        if res["status"] in PASSING:
            res.update(status=NOT_RUN, reason=f"missing timeframe {', '.join(res['dev62'])} in a run this row reads (DEV-62); otherwise {res.get('reason')}")
    return res


def run_all(ctx, tasks, progress=True, given=None):
    """`given`: rows that are finished already (the merge step's)."""
    est = _est_seconds(ctx)
    tm = PL.load()
    for t in tasks:                                            # a task without history: the recorded rate, if there is one
        e = PL.estimate(t, tm) if t.id not in est and _needs_memory(t) else None
        if e and e[1] > 0:
            est[t.id] = e[1]
    done, pending = dict(given or {}), [t for t in tasks if not t.final and t.id not in (given or {})]
    finals = [t for t in tasks if t.final]
    ids = {t.id for t in tasks}
    missing_dep = {d for t in pending for d in t.deps if d not in ids}   # reported by execute(), never waited on
    futs, guard, looked, idle_since, said = {}, ctx.guard, set(), None, 0.0

    def finish(t, res):
        done[t.id] = res = apply_dev62(t, res, done)
        if progress:
            print(f"[{utcnow()}] {res['status']:<10} {t.id} ({res.get('seconds', 0)} s{', resumed' if res.get('resumed') else ''}) "
                  f"{str(res.get('reason') or '')[:110]}", flush=True)

    def row(t, status, reason):
        return {"id": t.id, "families": t.families, "stage": t.stage, "status": status, "reason": reason, "evidence": [], "cmd": None,
                "mode": "skipped", "dry": ctx.dry, "step": t.step, "seconds": 0.0}

    with cf.ThreadPoolExecutor(max_workers=max(1, ctx.jobs)) as ex:
        while (pending or futs) and not ctx.stopping:
            ready = [t for t in pending if all(d in done or d in missing_dep for d in t.deps)]
            running = [(t, G.group_rss_gb(ctx.children.pid(t.id)) if ctx.children.pid(t.id) else 0.0) for t in futs.values() if _needs_memory(t)]
            blocked = {}
            drain = guard.draining()

            def admit(t, out):
                if not _needs_memory(t):
                    return True
                if t.background and any(x is not t and not x.background and x.ram_gb >= G.DRAIN_MIN_GB and _needs_memory(x) for x in pending):
                    return False                               # the multi-hour live runs must not hold the heavy runs back
                why = guard.never(t) or guard.why_not(t, running, [x for x in out if _needs_memory(x)])
                if not why and drain and drain != t.id and t.ram_gb >= G.DRAIN_MIN_GB:
                    why = f"{FREED} {drain}"
                if why:
                    blocked[t.id] = (t, why)
                return not why
            started = pick_tasks(ready, list(futs.values()), ctx.jobs, est, admit)
            for t in started:
                pending.remove(t)
                futs[ex.submit(execute, ctx, t, done)] = t
            again = False
            for t, why in list(blocked.values()):              # a stored, printed or skipped row needs no memory
                if t.id not in looked:
                    looked.add(t.id)
                    res = execute(ctx, t, done, cached_only=True)
                    if res is None and guard.never(t):
                        res = row(t, NOT_RUN, guard.never(t))
                    if res is not None:
                        pending.remove(t)
                        finish(t, res)
                        again = True
            if again:
                continue
            guard.track(blocked)
            if not futs:
                bg = [t for t in ready if t.background and t in pending] if not blocked else []
                if bg:                                         # everything else that is left waits for a background task
                    t = bg[0]
                    why = guard.never(t) or guard.why_not(t, [], [])
                    if not why:
                        pending.remove(t)
                        futs[ex.submit(execute, ctx, t, done)] = t
                        continue
                    res = execute(ctx, t, done, cached_only=True) if t.id not in looked else None
                    looked.add(t.id)
                    if res is None and guard.never(t):
                        res = row(t, NOT_RUN, guard.never(t))
                    if res is not None:
                        pending.remove(t)
                        finish(t, res)
                        continue
                    blocked[t.id] = (t, why)                   # it waits below, like every other task
                if not blocked:
                    for t in pending:
                        finish(t, row(t, NOT_RUN, "dependency cycle"))
                    pending = []
                    break
                idle_since = idle_since or time.time()         # nothing of ours runs: other programs hold the memory
                waited = time.time() - idle_since
                if waited >= ctx.mem_wait_s:
                    # a task held back only for the task that gets the next memory was never refused itself: it stays
                    real = [x for x in blocked.values() if not x[1].startswith(FREED)] or list(blocked.values())
                    for t, why in real:
                        pending.remove(t)
                        finish(t, row(t, NOT_RUN, f"memory guard: waited {waited / 60:.0f} min for memory that other programs hold; {why}"))
                    idle_since = None
                    continue
                if progress and time.time() - said > 60:
                    said = time.time()
                    print(f"[{utcnow()}] waiting for memory: " + "; ".join(f"{t.id}: {w}" for t, w in list(blocked.values())[:2]), flush=True)
                time.sleep(min(5.0, max(0.05, ctx.mem_wait_s - waited)))
                continue
            idle_since = None
            fin, _ = cf.wait(list(futs), timeout=15.0 if blocked else 60.0, return_when=cf.FIRST_COMPLETED)
            for f in fin:
                t = futs.pop(f)
                try:
                    res = f.result()
                except Exception as e:  # noqa: BLE001
                    res = dict(row(t, ERROR, f"runner: {type(e).__name__}: {e}"), mode="error")
                finish(t, res)
    done = {t.id: done[t.id] for t in tasks if t.id in done} | done      # every report lists rows in registry order, not as they finished
    if ctx.stopping:
        return done
    for t in finals:
        done[t.id] = execute(ctx, t, done)
    return done


# ---------------------------------------------------------------------------------------------------------- roll-up
def _agg(statuses):
    s = [x for x in statuses if x != DONE]
    if not s:
        return None
    for k in STATUS_ORDER:
        if k in s and k not in (PASS, PASS_K4):          # a labelled pass keeps its label (DEV-72)
            return k
    return PASS


def family_rows(ctx, results):
    by_fam = {}
    for r in results.values():
        if r.get("step") and r["status"] in (DONE, PASS):
            continue
        fams = r.get("families") or []
        fst = (r.get("details") or {}).get("families") or {}
        for f in fams:
            st = r["status"]
            if r.get("id", "").startswith("plugin/") and f in fst and r["status"] not in (DRY, ERROR, NOT_BUILT):
                x = fst[f]
                st = x.get("status") if isinstance(x, dict) else x
                if st == "REPORTED":                      # DEV-87: a row that can fail this family and never pass it
                    continue
                r14 = st == PASS_R14 and isinstance(x, dict) and x.get("reason")      # only as ev_plugin admits it
                st = st if st in (PASS, FAIL, NOT_RUN, NOT_BUILT, ERROR) or r14 else NOT_RUN
                st = NOT_RUN if st in (PASS, PASS_R14) and r.get("dev62") else st
            elif st == PASS_R14:                          # the label without its counts
                st = NOT_RUN
            by_fam.setdefault(f, []).append((r["id"], st, r))
    rows = []
    for fam in ctx.suite["families"]:
        fid, scope = fam["id"], fam["scope"]
        tests = by_fam.get(fid, [])
        if scope == "IN":
            agg = _agg([s for _, s, _ in tests])
            unsel = ctx.only and fid not in ctx.only and fid in (getattr(ctx, "registered", None) or ())
            if unsel and agg in (None, *PASSING):
                # rows that ran only as dependencies of a selected family are a subset of this family: never a pass
                agg, why = f"{NOT_RUN} (not selected by --only)", ("tests registered but not selected; never counted as a pass" if not tests else
                                                                   f"only {len(tests)} dependency row(s) ran ({', '.join(i for i, _, _ in tests)}); never counted as a pass")
            elif agg is None:
                agg = f"{DRY} ({NOT_BUILT})" if ctx.dry else NOT_BUILT
                why = "no test registered or run"
            elif ctx.dry:
                ran = [r for _, _, r in tests if r.get("mode") in ("run", "plumb", "internal", "derived")]
                nb = [s for _, s, _ in tests if s == NOT_BUILT]
                if ran:
                    agg = DRY
                    pl = {}
                    for _, s, r in tests:
                        pl[s] = pl.get(s, 0) + 1
                    why = "plumbing/dry statuses: " + ", ".join(f"{k} {v}" for k, v in sorted(pl.items()))
                elif nb and len(nb) == len(tests):
                    agg, why = f"{DRY} ({NOT_BUILT})", "every test NOT BUILT"
                else:
                    pl = {}
                    for _, s, r in tests:
                        pl[s] = pl.get(s, 0) + 1
                    agg, why = DRY, "dry statuses: " + ", ".join(f"{k} {v}" for k, v in sorted(pl.items()))
            else:
                why = ", ".join(f"{s} {n}" for s, n in sorted({s: sum(1 for _, x, _ in tests if x == s) for _, s, _ in tests}.items()))
                why += "".join(f"; {r['details']['families'][fid]['reason']}" for _, x, r in tests if x == PASS_R14)
            status = agg
        elif scope == "USER":
            status, why = "USER (NOT RUN here)", "TradingView only; no in-platform access (VP §6.3)"
        elif scope.startswith("NOT RUN"):
            status, why = scope, "listed with its reason; never counted as a pass"
        else:
            status, why = OOS, "not run; never counted as a pass (DEV-56)"
        rows.append({"family": fid, "title": fam["title"], "vp": fam["vp"], "dev": fam.get("dev", []), "scope": scope, "stage": fam.get("stage"),
                     "ac": fam.get("ac", []), "status": status, "why": why, "tests": [i for i, _, _ in tests]})
    return rows


def ac_rows(ctx, fam_rows):
    fst = {r["family"]: r for r in fam_rows}
    pre_ok = all(fst.get(f, {}).get("status") == PASS for f in next(a for a in ctx.suite["acs"] if a["id"] == "PRE")["families"])
    rows = []
    for a in ctx.suite["acs"]:
        scope = a.get("scope", "IN")
        fams = a["families"]
        sts = {f: fst.get(f, {}).get("status", NOT_BUILT) for f in fams}
        if scope != "IN":
            st = OOS if scope.startswith("OUT OF SCOPE") else "NOT RUN (USER)"
            why = "never counted as a pass"
        elif ctx.dry:
            st, why = "NOT PASSED (DRY RUN)", ctx.suite["dry_run"]["label"]
        else:
            ok_nr = set(a.get("not_run_ok") or [])
            bad = {f: s for f, s in sts.items() if s not in (PASS, PASS_R14) and f not in ok_nr}
            r14 = [f for f, s in sts.items() if s == PASS_R14]
            listed = [f for f in ok_nr if sts.get(f) != PASS]
            if any(s in (FAIL, PASS_AMENDED) for s in bad.values()):      # DEV-72: AC-5 = FAIL until the user accepts
                st = FAIL
            elif bad:
                st = "NOT PASSED"
            else:
                st = PASS_R14 if r14 else PASS
            why = "; ".join(f"{f}: {s}" for f, s in bad.items()) or ("all source families PASS" + (f"; listed NOT RUN: {', '.join(listed)}" if listed else ""))
            why += "".join(f"; {f}: {PASS_R14}, {next(r['why'] for r in fam_rows if r['family'] == f)}" for f in r14)
            if a["id"] != "PRE" and not pre_ok and st in (PASS, PASS_R14):
                st, why = "NOT PASSED", "VP-0 pre-flight not passed: no other test is read (§3.0)"
            elif a["id"] != "PRE" and not pre_ok:
                why = "VP-0 pre-flight not passed (§3.0); " + why
        rows.append({"ac": a["id"], "title": a["title"], "blocking": bool(a.get("blocking")) and scope == "IN", "scope": scope,
                     "families": sts, "status": st, "why": why})
    return rows


def exit_code(ctx, acs):
    if ctx.dry:
        return EXIT_DRY
    return EXIT_OK if all(r["status"] in (PASS, PASS_R14) for r in acs if r["blocking"]) else EXIT_NOT_PASSED


# ---------------------------------------------------------------------------------------------------------- report
def _md(s):
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ")


def _show(r, dry):
    """In a dry run every verdict is labelled DRY RUN (OUT OF SCOPE stays as it is: it is never run)."""
    st = r["status"]
    if not dry or st == OOS or st == DRY:
        return st
    if r.get("mode") in ("run", "plumb", "internal", "derived"):
        return f"DRY RUN (plumbing: {st})"
    return f"DRY RUN ({st})"


def write_report(ctx, results, fam, acs, code):
    lab = ctx.suite["dry_run"]["label"]
    ctx.header["finished_utc"] = utcnow()
    ctx.header["data_declared_not_used"].sort()                # tasks add to it in the order they ran
    tests = sorted(results.values(), key=lambda r: (r.get("stage") if isinstance(r.get("stage"), int) else 9, r["id"]))
    out = {"label": lab if ctx.dry else "Phase 6 run", "header": ctx.header, "exit_code": code, "notes": ctx.notes,
           "acceptance": acs, "families": fam,
           "tests": [dict({k: v for k, v in r.items() if k != "outputs_sha"}, shown=_show(r, ctx.dry), label=lab if ctx.dry else None) for r in tests]}
    with open(os.path.join(ctx.outd, "RESULTS.json"), "w") as f:
        json.dump(out, f, indent=1, default=str)
    h = ctx.header
    L = [f"# Phase 6 RESULTS · {ctx.runid}", ""]
    if ctx.dry:
        L += [f"> **{lab}.** Every verdict below is plumbing on synthetic inputs or a printed command. No pre-registered "
              "statistic was computed on real data (VALIDATION_PLAN §2.2).", ""]
    L += [IN_SAMPLE, "", "## Header (VP-0a, DEV-35, DEV-62)", "",
          "| Item | Value |", "|---|---|",
          f"| VALIDATION_PLAN head -n {h['vp']['head_lines']} sha256 | `{h['vp']['sha256']}` (frozen: match) |",
          f"| git SHA | `{h['git']['sha']}`" + (f" (uncommitted changes in: {', '.join(h['git']['dirty_recorded_files'])})" if h['git']['dirty_recorded_files'] else "") + " |",
          f"| build | `{h['pine']['path']}` sha256 `{h['pine']['sha256']}` |",
          f"| node / PineTS / Python | {h['node']} / {h['pinets']} / {h['python']} |"]
    for k, v in h["harness"].items():
        L.append(f"| {k} | `{v['path']}` sha256 `{v['sha256']}` |")
    for k, v in sorted(h["data"].items()):
        L.append(f"| data | `{k}` sha256 `{v}` |")
    L.append(f"| missing_timeframes / unknown_tickers | {json.dumps(h['missing_timeframes']) or '{}'} / {json.dumps(h['unknown_tickers']) or '{}'} |")
    L += ["", f"Started {h['started_utc']}, finished {h['finished_utc']}. Exit code {code} "
          f"({'dry run: never a pass' if ctx.dry else ('every blocking AC passed' if code == 0 else 'a blocking AC did not pass')}).", ""]
    if ctx.notes:
        L += ["Notes:", ""] + [f"- {n}" for n in ctx.notes] + [""]
    L += ["## Acceptance criteria (§6.1 as restated by DEV-56)", "",
          "No OUT OF SCOPE, NOT RUN, USER or DRY RUN item counts as a pass. PRE is the VP-0 pre-flight (§3.0).", "",
          "| AC | Criterion | Blocking | Status | Source families | Why |", "|---|---|---|---|---|---|"]
    for a in acs:
        L.append(f"| {a['ac']} | {_md(a['title'])} | {'yes' if a['blocking'] else 'no'} | **{a['status']}** | "
                 f"{_md(', '.join(f'{k} {v}' for k, v in a['families'].items()))} | {_md(a['why'])} |")
    L += ["", "## Families", "", "| Family | VP ref | DEV | Scope | Status | AC | Detail |", "|---|---|---|---|---|---|---|"]
    for r in fam:
        L.append(f"| {r['family']} | {_md(r['vp'])} | {_md(', '.join(r['dev']))} | {_md(r['scope'])} | **{r['status']}** | {_md(', '.join(r['ac']))} | {_md(r['why'])} |")
    for p in sorted(globmod.glob(os.path.join(ctx.outd, "plugins", "*.json"))):              # DEV-98: listed line by line, never only counted
        try:
            md = load_json(p).get("explained_md")
        except (OSError, ValueError, AttributeError):
            continue
        if md:
            L += ["", f"## {os.path.basename(p)}: rows that only PineTS's own arithmetic explains (DEV-98)"] + md
    L += ["", "## Tests", "", "| Test | Family | Status | Reason | Evidence | Command |", "|---|---|---|---|---|---|"]
    for r in tests:
        ev = ", ".join(f"`{e}`" for e in (r.get("evidence") or [])[:3]) or (f"`{r['log']}`" if r.get("log") else "")
        cmd = f"`{_md(r['cmd'])}`" if r.get("cmd") else ""
        reason = r.get("reason") or ""
        if r.get("dry_note"):
            reason += f" [{r['dry_note']}]"
        if r.get("resumed"):
            reason += " [resumed: same inputs and output hashes]"
        if r.get("peak_rss_gb"):
            reason += f" [{r.get('seconds')} s, peak {r['peak_rss_gb']:.1f} GB of {r.get('ram_gb')} GB declared]"
        L.append(f"| {_md(r['id'])} | {_md(', '.join(r.get('families') or []))} | {_md(_show(r, ctx.dry))} | {_md(reason)} | {ev} | {cmd} |")
    with open(os.path.join(ctx.outd, "RESULTS.md"), "w") as f:
        f.write("\n".join(L) + "\n")


# ------------------------------------------------------------------------------------------------- internal helpers
def cmd_sutr_inputs(argv):
    ov = json.loads(argv[0])
    sys.path.insert(0, os.path.join(ROOT, "apex/APEX_TESTS/phase6/ref"))
    try:
        from sutr_types import Inputs  # noqa: E402
        Inputs().with_overrides(ov)
        print(json.dumps({"ok": True}))
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
    return 0


def cmd_sutr_pair(argv):
    """A synthetic SUT-R later-start pair (dry-run plumbing only): refuses any scenario the manifest marks real."""
    ap = argparse.ArgumentParser(prog="p6_run.py _sutr_pair")
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--skip", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", default=os.path.join(ROOT, "apex/validation/stress/out/manifest.json"))
    a = ap.parse_args(argv)
    sys.path[:0] = [os.path.join(ROOT, "apex/APEX_TESTS/phase6", x) for x in ("ref", "ref/tests", "tools")]
    import sutr_engine  # noqa: E402
    import run_plain as RP_  # noqa: E402  (the real SUT-R pairs are dumped by the same writer)
    man = load_json(a.manifest)
    sc = next((s for s in man["scenarios"] if s["id"] == a.scenario), None)
    if sc is None or not _is_synth(sc):
        print(f"refused: {a.scenario} is not a synthetic manifest scenario", file=sys.stderr)
        return 2
    bars = load_json(os.path.join(os.path.dirname(a.manifest), sc["files"]["json"]))
    os.makedirs(a.out, exist_ok=True)
    for skip in (0, a.skip):
        out = sutr_engine.run(bars, sc, skip=skip)
        RP_.write_dump(out, bars, skip, os.path.join(a.out, f"dry_R_s{skip}.json.gz"))      # with the R-148 hold titles
        print(f"SUT-R {a.scenario} skip {skip}: {out['meta'].get('n')} bars -> dry_R_s{skip}.json.gz")
    return 0


# ------------------------------------------------------------------------------------------------------------ main
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "_sutr_inputs":
        return cmd_sutr_inputs(argv[1:])
    if argv and argv[0] == "_sutr_pair":
        return cmd_sutr_pair(argv[1:])
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pine", required=True, help="the .pine snapshot under test (SUT-P)")
    ap.add_argument("--out", required=True, help="output root; results go to OUT/runner/<runid>/")
    ap.add_argument("--dry-run", action="store_true", help="plumbing only: no pre-registered statistic on real data")
    ap.add_argument("--only", default=None, help="comma list of family ids (stage 0 and dependencies always run)")
    ap.add_argument("--jobs", type=int, default=max(1, min(4, os.cpu_count() or 1)))
    ap.add_argument("--resume", action="store_true", help="continue the latest run of this .pine and mode; tasks whose inputs and evidence hashes match are reused")
    ap.add_argument("--suite", default=SUITE_PATH)
    ap.add_argument("--runid", default=None, help="name of the run folder; with --resume, the run to continue")
    ap.add_argument("--mem-limit-gb", type=float, default=None, help=f"admission limit for the sum of declared RAM needs (default MemTotal - {G.RESERVE_GB:g})")
    ap.add_argument("--mem-wait-min", type=float, default=120, help="how long to wait for memory that other programs hold before a task is NOT RUN")
    ap.add_argument("--list", action="store_true", help="list the expanded tasks and exit")
    ap.add_argument("--plan", action="store_true", help="print the wall-time plan from recorded timings and exit")
    ap.add_argument("--shard", default=None, help="run one machine's part of a shard plan (shard/plan.py); it writes SHARD.json, never a verdict file")
    ap.add_argument("--shard-plan", default=None, help="the plan file of --shard")
    ap.add_argument("--real-run", action="store_true", help="a shard on real data starts only with this flag")
    a = ap.parse_args(argv)
    if a.shard:
        if not a.shard_plan or not os.path.isfile(a.shard_plan) or a.only or a.runid:
            print("--shard needs --shard-plan FILE, and takes neither --only nor --runid", file=sys.stderr)
            return EXIT_USAGE
        if not a.dry_run and not a.real_run:
            print("refused: a shard computes statistics on real data; that needs --real-run", file=sys.stderr)
            return EXIT_USAGE
        a.runid = load_json(a.shard_plan)["runid"]
    if a.jobs < 1 or a.runid and not re.fullmatch(r"[A-Za-z0-9_.-]*[A-Za-z0-9_-][A-Za-z0-9_.-]*", a.runid):
        print("--jobs must be 1 or more; --runid takes letters, digits, '.', '_' and '-'", file=sys.stderr)
        return EXIT_USAGE
    if not os.path.isfile(a.pine):
        print(f"no such .pine: {a.pine}", file=sys.stderr)
        return EXIT_USAGE
    suite = load_json(a.suite)
    if a.list or a.plan:
        with tempfile.TemporaryDirectory(prefix="p6run_look_") as tmp:
            a.scratch = tmp
            return _main(a, suite)
    lock = G.RunLock(os.path.join(os.path.abspath(a.out), "runner", ".lock"))
    if not lock.acquire():
        print(f"another p6_run.py works in {rel(os.path.join(os.path.abspath(a.out), 'runner'))}; nothing started", file=sys.stderr)
        return EXIT_BUSY
    try:
        return _main(a, suite)
    finally:
        lock.release()


def _orphans(base):
    """Processes of an earlier runner in this output root that still work (it was killed, they were not)."""
    out = []
    for d in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        out += [dict(c, run=d) for c in G.Children.orphans(os.path.join(base, d, "children.json"))]
    return out


def _main(a, suite):
    look = a.list or a.plan
    if not look:
        orph = _orphans(os.path.join(os.path.abspath(a.out), "runner"))
        if orph:
            print("processes of an earlier run still work; stop them or wait, then start again: "
                  + ", ".join(f"pid {c['pid']} ({c['run']}: {c['id']})" for c in orph), file=sys.stderr)
            return EXIT_BUSY
    ctx = Ctx(a, suite)
    try:
        build_header(ctx)
    except Abort as e:
        print(f"ABORT: {e}", file=sys.stderr)
        with open(os.path.join(ctx.outd, "ABORT.txt"), "w") as f:
            f.write(f"{utcnow()} {e}\n")
        return EXIT_ABORT
    tasks = build_tasks(ctx)
    if getattr(a, "shard", None):
        sys.path.insert(0, os.path.join(ROOT, "apex/APEX_TESTS/phase6/shard"))
        import shardlib as SH
        try:
            tasks = SH.begin(sys.modules[__name__], ctx, tasks, load_json(a.shard_plan), a.shard)
        except SH.Refused as e:
            print(f"refused: {e}", file=sys.stderr)
            return EXIT_ABORT
    if a.plan:
        print(PL.text(PL.plan([t for t in tasks if not (ctx.dry and t.dry_mode == "print")], ctx.jobs, ctx.guard.limit, ctx.guard.heavy)))
        big = [t for t in tasks if ctx.guard.never(t)]
        if big:
            print("\nAbove the admission limit on this machine (NOT RUN): " + ", ".join(f"{t.id} {t.ram_gb:.1f} GB" for t in big))
        return 0
    if a.list:
        for t in tasks:
            print(f"{t.stage}\t{','.join(t.families)}\t{t.id}\t{t.dry_mode}\t{shlex.join(t.cmd) if t.cmd else (t.internal or t.uses or (t.preset and t.preset[0]) or '')}")
        return 0
    ctx.publish = not ctx.dry and not ctx.only and not getattr(a, "shard", None)
    print(f"p6_run {ctx.runid}: {len(tasks)} tasks, jobs {ctx.jobs}{', DRY RUN' if ctx.dry else ''}; out {rel(ctx.outd)}; admission limit "
          f"{ctx.guard.limit:.1f} GB, one task of {ctx.guard.heavy:g} GB or more at a time", flush=True)
    ctx.header["memory_guard"] = {"limit_gb": round(ctx.guard.limit, 1), "heavy_gb": ctx.guard.heavy, "total_gb": round(G.total_gb(), 1)}

    def stop(sig, frame):
        ctx.stopping = True
        threading.Thread(target=ctx.children.kill_all, daemon=True).start()
    old = {x: signal.signal(x, stop) for x in (signal.SIGTERM, signal.SIGINT)} if threading.current_thread() is threading.main_thread() else {}
    try:
        results = run_all(ctx, tasks)
    finally:
        for x, h in old.items():
            signal.signal(x, h)
        ctx.children.kill_all(grace=1.0)
    if ctx.stopping:
        print(f"stopped by a signal after {len(results)} of {len(tasks)} tasks; continue with --resume --runid {os.path.basename(ctx.outd)}", file=sys.stderr)
        return EXIT_SIGNAL
    if getattr(a, "shard", None):
        return SH.end(sys.modules[__name__], ctx, tasks, results, load_json(a.shard_plan), a.shard)
    fam = family_rows(ctx, results)
    acs = ac_rows(ctx, fam)
    code = exit_code(ctx, acs)
    write_report(ctx, results, fam, acs, code)
    print(f"RESULTS: {rel(os.path.join(ctx.outd, 'RESULTS.md'))} (exit {code})")
    return code


if __name__ == "__main__":
    sys.exit(main())
