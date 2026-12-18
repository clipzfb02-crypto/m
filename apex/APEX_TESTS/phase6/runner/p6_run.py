#!/usr/bin/env python3
"""p6_run.py: the Phase 6 orchestrating runner (gap G1). One .pine snapshot in, one pass/fail report out.

    PY=.../apexvenv/bin/python
    $PY -I apex/APEX_TESTS/phase6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --out apex/APEX_TESTS/phase6/out \
        [--dry-run] [--only FAMILY,...] [--jobs N] [--resume] [--list]

It runs the DOL-only VALIDATION_PLAN suite registered in suite.json (stages 0-6, see README.md) under `nice -n 10`, in
parallel up to --jobs, and writes <out>/runner/<runid>/RESULTS.json and RESULTS.md: one row per family and per test
(PASS / FAIL / ERROR / NOT RUN (reason) / OUT OF SCOPE (DEV-56) / NOT BUILT / USER), the evidence path and the
command, and an acceptance-criteria roll-up in which no out-of-scope, NOT RUN, USER or dry-run item counts as a pass.

--dry-run computes no pre-registered statistic on real data (VP §2.2): a real-data test prints its exact command and
runs, at most, as plumbing on a synthetic stress file; every verdict is labelled "DRY RUN, not a Phase 6 result".

Exit: 0 = every blocking acceptance criterion passed (full run only); 1 = at least one did not; 2 = usage error;
3 = header abort (the frozen VALIDATION_PLAN hash differs); 4 = dry run finished (never a pass).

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
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SUITE_PATH = os.path.join(HERE, "suite.json")

PASS, FAIL, ERROR = "PASS", "FAIL", "ERROR"
NOT_RUN, NOT_BUILT, USER, DONE = "NOT RUN", "NOT BUILT", "USER", "DONE"
OOS = "OUT OF SCOPE (DEV-56)"
DRY = "DRY RUN"
PASS_K4 = "PASS (K4 NOT RUN)"
PASSING = (PASS, PASS_K4)
EXIT_OK, EXIT_NOT_PASSED, EXIT_USAGE, EXIT_ABORT, EXIT_DRY = 0, 1, 2, 3, 4
STATUS_ORDER = [FAIL, ERROR, NOT_BUILT, NOT_RUN, USER, PASS_K4, PASS, DONE]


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


_STR = re.compile(r"""^\s*(["'])(.*)\1\s*$""", re.S)


def pine_inputs(src):
    """{title: {"fn": "string"|"bool"|..., "options": [..] or None}} for every input() call of a Pine source."""
    code = _strip(src)
    res = {}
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
        sm = _STR.match(t) if t else None
        if not sm:
            continue
        opts = None
        if "options" in named:
            opts = [x[1] for x in re.findall(r"""(["'])((?:\\.|(?!\1).)*)\1""", named["options"])]
        res[sm.group(2)] = {"fn": m.group(1) or "input", "options": opts}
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
        mode = "dry" if self.dry else "full"
        self.outd = None
        if self.resume and os.path.isdir(base):
            cands = sorted(d for d in os.listdir(base) if d.endswith(f"-{(self.pine_sha or 'nopine')[:12]}-{mode}"))
            if cands:
                self.outd = os.path.join(base, cands[-1])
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
        })
        self.cache_path = os.path.join(self.outd, "cache.json")
        self.cache = load_json(self.cache_path) if (self.resume and os.path.isfile(self.cache_path)) else {}
        self.cache_lock = threading.Lock()
        self.window_lock = threading.Lock()
        self.header = {}
        self.notes = []

    def dataset_path(self, name):
        ds = self.suite["datasets"][name]
        src = os.path.join(self.paths["DATA"], ds["file"])
        if ds.get("last"):
            return os.path.join(self.outd, "data", f"{name}.csv")
        return src

    def materialise(self, name):
        """Write the dataset window (the last N rows) the first time a running command needs it."""
        ds = self.suite["datasets"][name]
        dst = self.dataset_path(name)
        if not ds.get("last"):
            return dst
        with self.window_lock:
            if not os.path.isfile(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                src = os.path.join(self.paths["DATA"], ds["file"])
                op = gzip.open if src.endswith(".gz") else open
                with op(src, "rt", encoding="utf-8") as f:
                    rows = f.read().splitlines()
                with open(dst + ".tmp", "w", encoding="utf-8") as f:
                    f.write("\n".join([rows[0]] + rows[1:][-int(ds["last"]):]) + "\n")
                os.replace(dst + ".tmp", dst)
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

    @property
    def deps(self):
        return self.after + ([self.uses] if self.uses else [])


def _matrix_vars(ctx, v, key, val):
    if key == "ds":
        ds = ctx.suite["datasets"][val]
        v.update({"ds": val, "ds_tf": ds["tf"], "ds_sym": ds["symbol"], "ds_prior": ds.get("prior", "none"),
                  "ds_path": ctx.dataset_path(val), "ds_file": os.path.join(ctx.paths["DATA"], ds["file"])})
    elif isinstance(val, dict):
        for k2, x in val.items():
            v[f"{key}_{k2}"] = fmt(x, v) if isinstance(x, (str, list)) else x
        v[key] = val.get(key)
    else:
        v[key] = fmt(str(val), v)


FMT_KEYS = ("id", "cmd", "dry_cmd", "cwd", "eval", "after", "uses", "requires", "env_requires", "data", "path", "also", "glob")


def build_template_tasks(ctx):
    tasks = []
    for t in ctx.suite["tests"]:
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
                    if ctx.suite["datasets"][x].get("last"):
                        windows.append(x)
                if isinstance(x, dict) and "data" in x and x["data"] in ctx.suite["datasets"]:
                    data.append(os.path.join(ctx.paths["DATA"], ctx.suite["datasets"][x["data"]]["file"]))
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
                if con.get("probe"):
                    con["probe"] = os.path.join(ROOT, "apex/validation/stress", con["probe"])
                cpath = os.path.join(ctx.outd, "contracts", tag_p + ".json")
                with open(cpath, "w") as f:
                    json.dump(con, f, indent=1)
                note = ("contract template (no apex.json yet; DRY RUN plumbing)" if base_p != cp else None)
                tasks.append(Task(id=pid + "/run", family=fam, stage=4, step=True, real=real, dry_mode="run",
                                  cmd=[ctx.node, "run_stress.mjs", "--script", ctx.pine, "--contract", cpath, "--tag", tag_p, "--results", res,
                                       "--only", only, "--jobs", str(min(2, ctx.jobs)), "--quiet"] + light,
                                  cwd=ctx.paths["STRESS"], note="; ".join(x for x in [note] + notes if x) or None,
                                  data=[ctx.paths["MANIFEST"], base_p]))
                tasks.append(Task(id=pid + "/check", family=fam, stage=4, step=True, after=[pid + "/run"], real=real,
                                  cmd=[ctx.py, "-I", "check_stress.py", "--tag", tag_p, "--contract", cpath, "--results", res, "--only", only],
                                  cwd=ctx.paths["STRESS"], eval={"kind": "check_run"}))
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
                    with open(mpath, "w") as f:
                        json.dump(m2, f)
                con_r = os.path.join(ctx.outd, "contracts", tag_r + ".json")
                shutil.copyfile(base_r, con_r)
                tasks.append(Task(id=rid + "/run", family=fam, stage=4, step=True, real=real,
                                  cmd=[ctx.py, "-I", os.path.join(ctx.paths["REF"], "run_stress_sutr.py"), "--tag", tag_r, "--results", res,
                                       "--manifest", mpath, "--only", only] + light,
                                  cwd=ROOT, data=[ctx.paths["MANIFEST"]],
                                  note=("contract template (no apex_py.json yet; DRY RUN plumbing)" if base_r != cr else None)))
                tasks.append(Task(id=rid + "/check", family=fam, stage=4, step=True, after=[rid + "/run"], real=real,
                                  cmd=[ctx.py, "-I", "check_stress.py", "--tag", tag_r, "--contract", con_r, "--results", res, "--only", only],
                                  cwd=ctx.paths["STRESS"], eval={"kind": "check_run"}))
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
        deps = [x for x in (pid + "/check", rid + "/check") if any(t.id == x for t in tasks)]
        tasks.append(Task(id=f"VP-C4/verdicts/{gid}", family="VP-C4", stage=4, after=deps or [pid + "/run", rid + "/run"], real=real,
                          eval={"kind": "verdict_identity", "a": os.path.join(res, tag_p, "summary.json"),
                                "b": os.path.join(res, tag_r, "summary.json"), "scenarios": gids}))
    return tasks


def check_sutr_inputs(ctx, ov):
    rc, out, err = sh([ctx.py, "-I", os.path.abspath(__file__), "_sutr_inputs", json.dumps(ov)], timeout=120)
    try:
        d = json.loads(out.splitlines()[-1])
        return bool(d.get("ok")), d.get("error", "")
    except (ValueError, IndexError):
        return False, f"rc {rc}: {err[-300:]}"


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
            tasks.append(Task(id=f"plugin/{p['id']}{sfx}", families=p["families"], stage=6, cmd=cmd,
                              dry_cmd=dry, cwd=ROOT, plugin=p, real=True, dry_mode="plugin",
                              after=list(stress_ids) if p.get("after_stress") else [],
                              eval={"kind": p.get("eval", "plugin"), "json": jout,
                                    "family_keys": p.get("family_keys", {})}))
    return tasks


def build_tasks(ctx):
    tasks = build_template_tasks(ctx)
    stress = build_stress_tasks(ctx)
    tasks += stress
    tasks += build_plugin_tasks(ctx, [t.id for t in stress if t.id.endswith("/check")])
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
    m = rep.get("meta") or {}
    return list(m.get("missing_timeframes") or []), list(m.get("unknown_tickers") or [])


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
    det = {"ok": ok, "n": len(checks), "missing_timeframes": mt}
    if mt:
        return NOT_RUN, f"missing timeframe {mt} (DEV-62)", det
    return (PASS if ok == n == len(checks) else FAIL), f"{ok}/{len(checks)} controls (need {n}/{n})", det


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


def _flagged(summary, check):
    """{plot name: [scenario]} of plots named in a FAIL entry of `check`."""
    out = {}
    for sid, chk in (summary.get("results") or {}).items():
        r = chk.get(check) or {}
        if r.get("status") != FAIL:
            continue
        txt = json.dumps(r)
        for name in re.findall(r'"([A-Za-z_][\w ]*)"', txt):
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
    if unrun:
        return NOT_RUN, f"not evaluable on {', '.join(sorted(res)) or 'no scenario'}: {', '.join(unrun)} (the check ran on no scenario)", det
    return PASS, "every planted Pine control caught as DEV-36 expects; cleanD clean", det


def ev_r10_devsig(ctx, t, rc, log):
    p = t.eval["summary"]
    if rc != 0 or not os.path.isfile(p):
        return ERROR, f"check_stress rc {rc} or no summary", {}
    caught = t.eval["plot"] in _flagged(load_json(p), t.eval["check"])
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
        doc = [ln for ln in _read(t.eval["apx5_explained"]).splitlines() if "APX5" in ln]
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
    mt, ut = _meta_tf(rep)
    det = {"pass": rep.get("pass"), "modes": [r.get("mode") for r in rep.get("results", [])], "missing_timeframes": mt, "unknown_tickers": ut}
    if mt:
        return NOT_RUN, f"missing timeframe {mt} (DEV-62)", det
    return (PASS if rep.get("pass") and rc == 0 else FAIL), f"report pass={rep.get('pass')} rc={rc}", det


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
    det = {"verdict": v, "failed": rep.get("failed"), "incomplete": inc}
    if v == "PASS":
        return PASS, "PASS", det
    if v == "FAIL":
        return FAIL, "failed: " + ", ".join(rep.get("failed") or []), det
    k4_only = inc and all(x.startswith("K4 identity NOT RUN") for x in inc)
    if k4_only and not truthy(t.eval.get("k4_required")):
        return PASS_K4, "PASS (K4 NOT RUN): the K4 identity does not bind on this pair (DEV-54)", det
    return NOT_RUN, "INCOMPLETE: " + "; ".join(inc), det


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
    for sid in t.eval["scenarios"]:
        ca, cb = sa.get(sid) or {}, sb.get(sid) or {}
        for c in sorted(set(ca) | set(cb)):
            if c == "C9_perf":
                continue
            x, y = (ca.get(c) or {}).get("status"), (cb.get(c) or {}).get("status")
            if x != y:
                diff.append(f"{sid} {c}: P {x} / R {y}")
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


def in_file_glob(ctx, t, done):
    hits = sorted(globmod.glob(t.spec["glob"]))
    if not hits:
        return NOT_BUILT, f"nothing at {rel(t.spec['glob'])} ({t.gap})", {}, []
    return NOT_RUN, f"{len(hits)} file(s) present; the runner has no evaluator for them yet ({t.gap}): fail-closed", {}, hits


def in_gated_build(ctx, t, done):
    log = _read(ctx.paths["STEP_LOG"])
    ok = bool(ctx.pine_sha) and ctx.pine_sha in log
    return (PASS if ok else FAIL), ("build sha256 recorded in STEP_LOG" if ok else
                                    "build sha256 not recorded as a gated build in STEP_LOG.md (DEV-62: a result on it is not read)"), {}, []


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
    return (PASS if cnt["declared"] <= lim else FAIL), f"probe declares {cnt['declared']} plot counts (<= {lim})", {"counts": cnt}, [p]


def in_missing_tf(ctx, t, done):
    seen, bad_tf, bad_tk = 0, {}, {}
    for r in done.values():
        for ev in r.get("evidence") or []:
            p = os.path.join(ROOT, ev)
            if not (p.endswith(".json") and os.path.isfile(p)) or os.path.getsize(p) > 50_000_000:
                continue
            try:
                d = load_json(p)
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
    return PASS, f"missing_timeframes = [] and unknown_tickers = [] on {seen} run meta(s)", {}, []


def in_header(ctx, t, done):
    h = ctx.header
    miss = [k for k, v in h["harness"].items() if not v["sha256"]]
    bad = ([f"harness file(s) missing: {miss}"] if miss else []) + ([] if h["pine"]["sha256"] else ["no .pine hash"]) + \
          ([] if h["node"] else ["node version unknown"]) + ([] if h["pinets"] else ["PineTS version unknown"]) + \
          ([] if h["git"]["sha"] else ["git SHA unknown"])
    return (PASS if not bad else FAIL), ("; ".join(bad) or f"git {h['git']['sha'][:10]}, {len(h['harness'])} harness files, "
                                         f"{len(h['data'])} data files hashed, node {h['node']}, PineTS {h['pinets']}"), {}, []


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


_SRC_EXT = (".py", ".mjs", ".cjs", ".js", ".pine", ".sh")


def _cache_key(ctx, t, cmd, deps):
    inputs = {rel(ctx.pine): ctx.pine_sha}
    for v in ctx.header.get("harness", {}).values():
        inputs[v["path"]] = v["sha256"]
    for x in list(cmd) + t.data:
        if isinstance(x, str) and os.path.isfile(x) and not os.path.abspath(x).startswith(ctx.outd):
            inputs[rel(x)] = sha256_file(x)
        elif isinstance(x, str) and os.path.isfile(os.path.join(t.cwd, x)):
            inputs[x] = sha256_file(os.path.join(t.cwd, x))
    # sources the command imports (e.g. the SUT-R modules under ref/ for ref/tests/test_*.py): every code file in the
    # cwd and in the directory (and its parent) of each file the command names, so --resume never reuses a stale PASS
    dirs = {os.path.abspath(t.cwd)}
    for x in list(cmd):
        if isinstance(x, str):
            fp = x if os.path.isabs(x) else os.path.join(t.cwd, x)
            if os.path.isfile(fp) and not os.path.abspath(fp).startswith(ctx.outd):
                d = os.path.dirname(os.path.abspath(fp))
                dirs.update({d, os.path.dirname(d)})
    src = {}
    for d in sorted(dirs):
        if os.path.abspath(d).startswith(ctx.outd) or not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            fp = os.path.join(d, fn)
            if fn.endswith(_SRC_EXT) and os.path.isfile(fp) and os.path.getsize(fp) < 20_000_000:
                src[rel(fp)] = sha256_file(fp)
    dep = {d: (r.get("evidence_sha") or {}) for d, r in deps.items()}
    blob = json.dumps({"id": t.id, "cmd": cmd, "cwd": rel(t.cwd), "inputs": inputs, "src": src, "deps": dep, "dry": ctx.dry}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def _evidence_sha(paths):
    return {p: sha256_file(os.path.join(ROOT, p)) for p in paths}


def execute(ctx, t, done):
    base = {"id": t.id, "families": t.families, "stage": t.stage, "step": t.step, "dry": ctx.dry, "real": t.real,
            "note": t.note, "gap": t.gap, "cmd": None, "cwd": rel(t.cwd), "rc": None, "seconds": 0.0, "evidence": [],
            "log": None, "mode": None, "resumed": False, "details": {}}
    if t.preset:
        return dict(base, status=t.preset[0], reason=t.preset[1], mode="preset")
    deps = {d: done.get(d) for d in t.deps}
    for d, r in deps.items():
        if r is None:
            return dict(base, status=NOT_RUN, reason=f"dependency {d} not in this run", mode="skipped")
        if r["status"] == NOT_BUILT:
            return dict(base, status=NOT_BUILT, reason=f"dependency {d}: {r['reason']}", mode="skipped")
        if r["status"] in (ERROR, NOT_RUN) or (r["status"] == FAIL and r.get("step")):
            return dict(base, status=NOT_RUN, reason=f"dependency {d} {r['status']}: {r['reason']}", mode="skipped")
    req = _requirements(ctx, t)
    if req:
        return dict(base, status=req[0], reason=req[1], mode="skipped",
                    cmd=shlex.join(t.cmd) if t.cmd else None)
    # mode: a dry run never runs a command that reads the real data lab (VP §2.2)
    mode, cmd = "run", t.cmd
    if ctx.dry:
        dep_print = [d for d, r in deps.items() if r.get("mode") == "print"]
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
    for w in t.windows:
        if not ctx.dry:
            ctx.materialise(w)
    for x in t.data:
        if os.path.isfile(x) and (not ctx.dry or not os.path.abspath(x).startswith(ctx.paths["DATA"] + os.sep)):
            h = sha256_file(x)
            with ctx.cache_lock:
                ctx.header["data"].setdefault(rel(x), h)
    for w in t.windows:
        if not ctx.dry:
            p = ctx.dataset_path(w)
            with ctx.cache_lock:
                ctx.header["data"].setdefault(rel(p), sha256_file(p))
    log = os.path.join(ctx.outd, "logs", _safe(t.id) + ".log")
    key = _cache_key(ctx, t, cmd, deps)
    ev_paths = [log] + [t.eval[k] for k in ("report", "json", "summary") if isinstance(t.eval.get(k), str)]
    if ctx.resume:
        with ctx.cache_lock:
            c = ctx.cache.get(t.id)
        if c and c.get("key") == key:
            r = c["result"]
            if all(os.path.isfile(os.path.join(ROOT, p)) and sha256_file(os.path.join(ROOT, p)) == s for p, s in (r.get("evidence_sha") or {}).items()):
                return dict(r, resumed=True)
    os.makedirs(os.path.dirname(log), exist_ok=True)
    for p in ev_paths[1:]:
        os.makedirs(os.path.dirname(p), exist_ok=True)
    timeout = t.timeout or (2700 if ctx.dry else 6 * 3600)
    with open(log, "w") as lf:
        lf.write(f"# {utcnow()} cwd={rel(t.cwd)}\n# {shlex.join(cmd)}\n")
        lf.flush()
        try:
            p = subprocess.run(["nice", "-n", "10"] + cmd, cwd=t.cwd, stdout=lf, stderr=subprocess.STDOUT, timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = -9
            lf.write(f"\n# TIMEOUT after {timeout} s\n")
        except OSError as e:
            rc = -1
            lf.write(f"\n# OSError {e}\n")
    secs = round(time.time() - t0, 1)
    kind = t.eval.get("kind")
    if rc in (-9, -1):
        st, why, det = ERROR, ("timeout" if rc == -9 else "could not start"), {}
    elif kind:
        try:
            st, why, det = EVAL[kind](ctx, t, rc, log)
        except Exception as e:  # noqa: BLE001 - an evaluator crash is an ERROR row, never a pass
            st, why, det = ERROR, f"evaluator {kind}: {type(e).__name__}: {e}", {}
    else:
        st, why, det = (DONE if rc == 0 else ERROR), f"rc {rc}", {}
    evidence = [rel(p) for p in ev_paths if os.path.isfile(p)]
    res = dict(base, status=st, reason=why, details=det, evidence=evidence, log=rel(log), rc=rc, seconds=secs,
               mode=mode, cmd=shlex.join(cmd), dry_note=t.dry_note if mode == "plumb" else None)
    res["evidence_sha"] = _evidence_sha(evidence)
    with ctx.cache_lock:
        ctx.cache[t.id] = {"key": key, "result": res}
        tmp = ctx.cache_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(ctx.cache, f)
        os.replace(tmp, ctx.cache_path)
    return res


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
    base = {0: PASS, 1: FAIL, 3: NOT_RUN}.get(rc, ERROR)
    return base, f"plug-in rc {rc}", {"families": fam}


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
    check ids (suite family_keys; 'X-*' = every X- check, 'redteam' = the red-team rows)."""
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
    fams = {}
    for fam, keys in t.eval.get("family_keys", {}).items():
        sts = []
        for k in keys:
            if k == "redteam":
                sts += [r.get("result") for r in d.get("redteam") or []]
            elif k.endswith("*"):
                sts += [s for kk, s in flat if kk.startswith(k[:-1])]
            else:
                sts += [s for kk, s in flat if kk == k]
        st, why = _combine(sts)
        fams[fam] = {"status": st, "reason": why}
    worst = _combine([f["status"] for f in fams.values()])[0] if fams else NOT_RUN
    if rc == 1 and worst != FAIL:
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
    if t.id.startswith("stress/") and t.id.endswith("/run"):
        return 600.0 if "/default/" in t.id else 120.0
    if "live" in t.id or "repaint" in t.id or t.id.startswith(("VP-R1/", "VP-R2/", "VP-R4/")):
        return 100.0
    return 1.0


def pick_tasks(ready, running, jobs, est):
    """The ready tasks to start now: as many as there are free workers, longest first, but while a short task waits
    the long ones hold at most jobs - 1 workers, and the kept worker takes the shortest waiting task (so the quick
    static and VP-0 rows come in early). Deterministic; dependencies are already met for every ready task."""
    ready = sorted(ready, key=lambda t: -_priority(t, est))   # stable: registry order among equals
    n_long = sum(1 for x in running if _priority(x, est) >= LONG_S)
    out = []
    for _ in range(max(0, jobs - len(running))):
        if not ready:
            break
        t = ready[0]
        if _priority(t, est) >= LONG_S and n_long >= max(1, jobs - 1):
            short = [x for x in ready if _priority(x, est) < LONG_S]
            t = min(short, key=lambda x: _priority(x, est)) if short else ready[0]
        ready.remove(t)
        n_long += _priority(t, est) >= LONG_S
        out.append(t)
    return out


def run_all(ctx, tasks, progress=True):
    est = _est_seconds(ctx)
    done, pending = {}, [t for t in tasks if not t.final]
    finals = [t for t in tasks if t.final]
    ids = {t.id for t in tasks}
    missing_dep = {d for t in pending for d in t.deps if d not in ids}   # reported by execute(), never waited on
    futs = {}
    with cf.ThreadPoolExecutor(max_workers=ctx.jobs) as ex:
        while pending or futs:
            ready = [t for t in pending if all(d in done or d in missing_dep for d in t.deps)]
            for t in pick_tasks(ready, list(futs.values()), ctx.jobs, est):
                pending.remove(t)
                futs[ex.submit(execute, ctx, t, done)] = t
            if not futs:
                for t in pending:
                    done[t.id] = {"id": t.id, "families": t.families, "stage": t.stage, "status": NOT_RUN, "reason": "dependency cycle",
                                  "evidence": [], "cmd": None, "mode": "skipped", "dry": ctx.dry, "step": t.step}
                break
            fin, _ = cf.wait(list(futs), return_when=cf.FIRST_COMPLETED)
            for f in fin:
                t = futs.pop(f)
                try:
                    done[t.id] = f.result()
                except Exception as e:  # noqa: BLE001
                    done[t.id] = {"id": t.id, "families": t.families, "stage": t.stage, "status": ERROR,
                                  "reason": f"runner: {type(e).__name__}: {e}", "evidence": [], "cmd": None, "mode": "error", "dry": ctx.dry, "step": t.step}
                if progress:
                    r = done[t.id]
                    print(f"[{utcnow()}] {r['status']:<10} {t.id} ({r.get('seconds', 0)} s) {str(r.get('reason') or '')[:110]}", flush=True)
    for t in finals:
        done[t.id] = execute(ctx, t, done)
    return done


# ---------------------------------------------------------------------------------------------------------- roll-up
def _agg(statuses):
    s = [x for x in statuses if x != DONE]
    if not s:
        return None
    for k in STATUS_ORDER:
        if k in s and k not in (PASS, PASS_K4):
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
                st = st if st in (PASS, FAIL, NOT_RUN, NOT_BUILT, ERROR) else NOT_RUN
            by_fam.setdefault(f, []).append((r["id"], st, r))
    rows = []
    for fam in ctx.suite["families"]:
        fid, scope = fam["id"], fam["scope"]
        tests = by_fam.get(fid, [])
        if scope == "IN":
            agg = _agg([s for _, s, _ in tests])
            unsel = ctx.only and fid not in ctx.only and fid in (getattr(ctx, "registered", None) or ())
            if unsel and agg in (None, PASS, PASS_K4):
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
            bad = {f: s for f, s in sts.items() if s != PASS and f not in ok_nr}
            listed = [f for f in ok_nr if sts.get(f) != PASS]
            if any(s == FAIL for s in bad.values()):
                st = FAIL
            elif bad:
                st = "NOT PASSED"
            else:
                st = PASS
            why = "; ".join(f"{f}: {s}" for f, s in bad.items()) or ("all source families PASS" + (f"; listed NOT RUN: {', '.join(listed)}" if listed else ""))
            if a["id"] != "PRE" and not pre_ok and st == PASS:
                st, why = "NOT PASSED", "VP-0 pre-flight not passed: no other test is read (§3.0)"
            elif a["id"] != "PRE" and not pre_ok:
                why = "VP-0 pre-flight not passed (§3.0); " + why
        rows.append({"ac": a["id"], "title": a["title"], "blocking": bool(a.get("blocking")) and scope == "IN", "scope": scope,
                     "families": sts, "status": st, "why": why})
    return rows


def exit_code(ctx, acs):
    if ctx.dry:
        return EXIT_DRY
    return EXIT_OK if all(r["status"] == PASS for r in acs if r["blocking"]) else EXIT_NOT_PASSED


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
    tests = sorted(results.values(), key=lambda r: (r.get("stage") if isinstance(r.get("stage"), int) else 9, r["id"]))
    out = {"label": lab if ctx.dry else "Phase 6 run", "header": ctx.header, "exit_code": code, "notes": ctx.notes,
           "acceptance": acs, "families": fam,
           "tests": [dict({k: v for k, v in r.items() if k != "evidence_sha"}, shown=_show(r, ctx.dry), label=lab if ctx.dry else None) for r in tests]}
    with open(os.path.join(ctx.outd, "RESULTS.json"), "w") as f:
        json.dump(out, f, indent=1, default=str)
    h = ctx.header
    L = [f"# Phase 6 RESULTS · {ctx.runid}", ""]
    if ctx.dry:
        L += [f"> **{lab}.** Every verdict below is plumbing on synthetic inputs or a printed command. No pre-registered "
              "statistic was computed on real data (VALIDATION_PLAN §2.2).", ""]
    L += ["## Header (VP-0a, DEV-35, DEV-62)", "",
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
    L += ["", "## Tests", "", "| Test | Family | Status | Reason | Evidence | Command |", "|---|---|---|---|---|---|"]
    for r in tests:
        ev = ", ".join(f"`{e}`" for e in (r.get("evidence") or [])[:3]) or (f"`{r['log']}`" if r.get("log") else "")
        cmd = f"`{_md(r['cmd'])}`" if r.get("cmd") else ""
        reason = r.get("reason") or ""
        if r.get("dry_note"):
            reason += f" [{r['dry_note']}]"
        if r.get("resumed"):
            reason += " [resumed: same inputs and evidence hash]"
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
    sys.path[:0] = [os.path.join(ROOT, "apex/APEX_TESTS/phase6/ref"), os.path.join(ROOT, "apex/APEX_TESTS/phase6/tools")]
    import sutr_engine  # noqa: E402
    import start_point_check as S  # noqa: E402
    man = load_json(a.manifest)
    sc = next((s for s in man["scenarios"] if s["id"] == a.scenario), None)
    if sc is None or not _is_synth(sc):
        print(f"refused: {a.scenario} is not a synthetic manifest scenario", file=sys.stderr)
        return 2
    bars = load_json(os.path.join(os.path.dirname(a.manifest), sc["files"]["json"]))
    os.makedirs(a.out, exist_ok=True)
    for skip in (0, a.skip):
        out = sutr_engine.run(bars, sc, skip=skip)
        S.sutr_dump(out, skip, path=os.path.join(a.out, f"dry_R_s{skip}.json.gz"), candles=bars)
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
    ap.add_argument("--list", action="store_true", help="list the expanded tasks and exit")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.pine):
        print(f"no such .pine: {a.pine}", file=sys.stderr)
        return EXIT_USAGE
    suite = load_json(a.suite)
    ctx = Ctx(a, suite)
    try:
        build_header(ctx)
    except Abort as e:
        print(f"ABORT: {e}", file=sys.stderr)
        with open(os.path.join(ctx.outd, "ABORT.txt"), "w") as f:
            f.write(f"{utcnow()} {e}\n")
        return EXIT_ABORT
    tasks = build_tasks(ctx)
    if a.list:
        for t in tasks:
            print(f"{t.stage}\t{','.join(t.families)}\t{t.id}\t{t.dry_mode}\t{shlex.join(t.cmd) if t.cmd else (t.internal or t.uses or (t.preset and t.preset[0]) or '')}")
        return 0
    print(f"p6_run {ctx.runid}: {len(tasks)} tasks, jobs {ctx.jobs}{', DRY RUN' if ctx.dry else ''}; out {rel(ctx.outd)}", flush=True)
    results = run_all(ctx, tasks)
    fam = family_rows(ctx, results)
    acs = ac_rows(ctx, fam)
    code = exit_code(ctx, acs)
    write_report(ctx, results, fam, acs, code)
    print(f"RESULTS: {rel(os.path.join(ctx.outd, 'RESULTS.md'))} (exit {code})")
    return code


if __name__ == "__main__":
    sys.exit(main())
