#!/usr/bin/env python3
"""VP-0b data-touch audit (VALIDATION_PLAN section 2.2).

What it does
  1. Static scan. Every code file of the research experiments (E1-E17 and their R10 verification passes,
     apex/validation/python/experiments/) is parsed. For each file it lists
       - the data sources it can read (raw study-cache files, the data lab, second-source files, fixtures,
         other experiments' cached outputs), from string constants, f-string templates and loader calls;
       - the date literals and date filters it applies (start=/end= keywords, comparisons with date strings,
         epoch-millisecond bounds), with file:line;
       - the local modules it imports and the scripts it invokes (shell), so that a script inherits what its
         loaders read (closure). A script that *could* read a source through its imports counts as reading it.
     The same scan runs, as supplementary scope, over the other code that read market data before Phase 6:
     the KB atlas scripts (validation/python/kb), the E13 stress suite, the PineTS harness, the top-level
     validation libraries, the Phase 5 test support (never apex/APEX_TESTS/phase5/snapshots/, which the
     independence rule of VALIDATION_PLAN section 1.1 forbids opening) and the math references.
     Optional (--scratchpad DIR): a token-only sweep of ad-hoc scripts outside the repository for reads of
     the candidate-fresh sources.
  2. Curated classification. The windows each experiment pass read are stated in its report (section quoted
     in EVIDENCE below). Each (pass, dataset window) is classified by its use:
       FIT     parameters, options or thresholds were estimated or selected on outcomes in the window
               (in-sample, DEV, training, calibration);
       DECIDE  a held-out evaluation (OOS, TEST, hold-out, replication) in the window whose verdict set or
               confirmed a design decision, default, inclusion/exclusion or claim wording that the evidence
               ledger records;
       DESC    read by a pass that fitted nothing and decided nothing (data QC, reproductions that changed no
               decision, harness and conformance runs, unit and self tests).
     A dataset window is FITTED if any pass used it as FIT or DECIDE (VALIDATION_PLAN 2.2: "a window counts as
     fresh only if no design decision was fitted on it"; a TEST verdict that chose the design is such a use),
     DESCRIPTIVE-ONLY if only DESC passes read it, FRESH if nothing read it. Touch is per market and time window,
     not per file: a second file of the same underlying over the same time (MES_SK = MES bar for bar; Binance vs
     Bitstamp BTC 1h log-return correlation 0.9985) carries the same price path, so it shares the window (EQUIV).
  3. Cross-checks (exit 1 on failure).
     a. Coverage: every (experiment, source) pair the static scan finds must be covered by a curated entry;
        anything uncovered is reported as UNCOVERED and, conservatively, counted as touched until classified.
     b. Resolution: every file whose closure reaches a candidate-fresh source (a file or data-lab id holding CME
        rows after 2026-04-15 or BTC rows after 2025-01-07) must have a RESOLVE entry saying, with file:line, whether
        it reads those rows (POST), reads them but no such row enters any statistic (READ-UNUSED), or provably
        does not read them (NO-POST). An unresolved flag counts as a touch.
     c. Tags: every curated entry names only known window tags (D4 must be split into D4a/D4b, D8 into D8s/D8r).

Usage (from the repository root; the APEX venv python with -I):
  python -I apex/APEX_TESTS/phase6/data_touch_audit.py scan     [--scratchpad DIR]
  python -I apex/APEX_TESTS/phase6/data_touch_audit.py report   (scan + regenerate the AUTO blocks of DATA_TOUCH.md
                                                                 and data_touch_inventory.csv; sweeps the session
                                                                 scratchpad when it exists)
  python -I apex/APEX_TESTS/phase6/data_touch_audit.py check    (scan + consistency checks only; exit 1 on failure)

Outputs: apex/APEX_TESTS/phase6/out/data_touch_scan.json (full detail, git-ignored),
         apex/APEX_TESTS/phase6/data_touch_inventory.csv (one row per scanned file, committed),
         AUTO blocks inside apex/APEX_TESTS/phase6/DATA_TOUCH.md.
Written 2026-12-04 for Phase 6 preparation. Reads no market data, no APEX output and computes no Phase 6 statistic:
the only data file it opens is apex/validation/data_catalog.json (ids and file spans). It never opens the files of
the independence rule (VALIDATION_PLAN 1.1) and does not scan itself.
"""
import ast
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
APEX = os.path.normpath(os.path.join(HERE, "..", ".."))
REPO = os.path.dirname(APEX)
SP_DEFAULT = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"

# ------------------------------------------------------------------------------------------------ scope
SCOPES = [  # (label, root relative to APEX, recursive)
    ("primary", "validation/python/experiments", True),
    ("supp:kb", "validation/python/kb", True),
    ("supp:stress", "validation/stress", True),
    ("supp:pine", "validation/pine", False),
    ("supp:lib", "validation/python", False),
    ("supp:proto", "research/prototypes", True),
    ("supp:math", "APEX_TESTS/math", True),
    ("supp:phase5", "APEX_TESTS/phase5", True),
    ("supp:phase6", "APEX_TESTS/phase6", True),
]
CODE_EXT = (".py", ".mjs", ".cjs", ".js", ".sh", ".pine")
SKIP_DIRS = {"out", "results", "node_modules", "__pycache__", ".git", "snapshots", "rerun_out"}
# Independence rule (VALIDATION_PLAN 1.1): these are never opened, not even to be scanned.
NEVER_OPEN = [os.path.join(APEX, "APEX_ULTIMATE.pine"), os.path.join(APEX, "APEX_TESTS", "phase5", "snapshots"),
              os.path.join(REPO, "indicators", "dol_engine.pine")]
SELF = os.path.abspath(__file__)   # the audit names every source token itself; it reads only data_catalog.json


def never_open(path):
    p = os.path.abspath(path)
    return any(p == n or p.startswith(n + os.sep) for n in NEVER_OPEN) or p == SELF


def discover():
    files = []
    seen = set()
    for label, rel, rec in SCOPES:
        root = os.path.join(APEX, rel)
        if not os.path.isdir(root):
            continue
        if rec:
            walker = os.walk(root)
        else:
            walker = [(root, [], [f for f in os.listdir(root) if os.path.isfile(os.path.join(root, f))])]
        for d, dirs, fs in walker:
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not never_open(os.path.join(d, x)))
            for f in sorted(fs):
                p = os.path.join(d, f)
                if not f.endswith(CODE_EXT) or never_open(p) or p in seen:
                    continue
                seen.add(p)
                files.append((label, p))
    return files


# ------------------------------------------------------------------------------------------------ sources
# Each source family: id -> (regex over string constants / f-string templates / raw text, dataset ids, window,
# description). Windows are the file spans, measured on 2026-12-04 (head/tail of each file or data_catalog.json).
SOURCES = {
    "STUDY_CME": (r"amt_data/cme", ["D1", "D2"],
                  "CME vendor 1h 2025-03-21..2026-04-15 (CL from 2025-06-01); 1min/5min 2026-01-20..2026-04-15",
                  "study cache scratchpad/brief/study/amt_data/cme/<SYM>/ (ES NQ YM RTY GC CL); the vendor files the "
                  "data lab was later built from"),
    "STUDY_SMT": (r"smt_data/cme", ["D1", "D2", "D7"],
                  "1h 2025-03-21..2026-04-15; 1-15min 2026-01-20..2026-04-15; FX 2026-03-08..; MBT/MET ..2026-03-27",
                  "study cache smt_data/cme/<SYM>/ (ES NQ YM RTY GC SI 6E 6B M6E M6B MBT MET, incl. 1-second files)"),
    "STUDY_SMT_PANELS": (r"smt_b_tools|smt_tools", ["D1", "D2", "D7"], "as STUDY_SMT",
                         "study event/panel caches built from smt_data (E11 C2, C6)"),
    "STUDY_BTC1H": (r"classic_tools/btc_1h", ["D4"], "2016-01-01 00:00..2025-01-07 00:00 UTC (79,057 bars)",
                    "study cache classic_tools/btc_1h.csv (Bitstamp 1m resampled; ends 2025-01-07)"),
    "NQL_RAW": (r"Dataset_NQ_1min_2022_2025", ["D3"], "2022-12-26..2025-12-11 20:52 ET",
                "i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv (= data-lab NQL)"),
    "MNQ_2026_RAW": (r"mnq_2026_1min", ["D5"], "2026-01-02..2026-05-01 20:59 UTC (rows before 2026-03-05 synthetic)",
                     "i2/dl/data_src/data/mnq_2026_1min.csv (= data-lab MNQ_SK)"),
    "DLE8": (r"dl_e8|nqes/data", ["D5"], "MES_1min 2026-03-15..2026-05-04; MGC_1min 2026-03-22..2026-05-01; "
             "ES_2min/NQ_2min 2026-03-19..04-28; ES_5min 2026-02-17..04-28",
             "scratchpad/dl_e8/nqes/data/ (s-k-28 repository files = data-lab MES_SK, MGC_SK)"),
    "I2_NQ5": (r"NQ_5min\.csv", ["D5"], "2026-02-17..2026-04-28", "i2/dl/data_src/data/NQ_5min.csv"),
    "BINANCE_FIX": (r"compatibility/_data|BTCUSDC-|BTCUSDT-", ["D4"],
                    "BTCUSDC 1h/4h/1d 2024-01-01..2025-11-20; 15m 2020-01-01..2023-06-13; 1w ..2025-11-20; "
                    "BTCUSDT 1d ..2026-06-25", "PineTS compatibility fixtures (Binance BTC, other venue, same market)"),
    "BIAS_DATA": (r"bias_data/", ["D4", "D6"], "EURUSD.csv 2017-04..2018-02; BTCUSD.csv daily 2012-01-31..2024-12-31",
                  "study cache bias_data/ (EURUSD spot 1h, BTCUSD daily, SPX, GOOG, WTI)"),
    "LAB": (r"validation/data|\.csv\.gz|APEX_DATA|\$DATA/|qc/\{|\.flags\.csv", ["D1", "D2", "D3", "D4", "D5", "D6", "D7"],
            "data lab (built 2026-11-29): per id, see data_catalog.json; BTC to 2026-11-29; *_SK to 2026-05-01/04",
            "apex/validation/data/<ID>_<tf>.csv.gz via apexdata.load / direct reads"),
    "DERIVED": (r"(?:E\d+OUT|\bOUT\d+\b|out/r10|E1OUT|E15OUT|OUT16|rows15_|_by_dataset|\.npz|\.pkl)", [],
                "inherits the producer's windows", "cached outputs of another pass (npz/pkl/csv/json under out/)"),
}
SOURCE_RX = {k: re.compile(v[0]) for k, v in SOURCES.items()}
CANDIDATE_FRESH = {"MNQ_2026_RAW", "DLE8", "I2_NQ5", "BINANCE_FIX"}  # files that hold CME > 2026-04-15 or BTC > 2025-01-07
LAB_FRESH_IDS = {"MNQ_SK", "MES_SK", "MGC_SK", "SIL_SK", "BTC", "BTCUSD_CB_D"}

DATE_RX = re.compile(r"(?<!\d)((?:19|20)\d\d-[01]\d-[0-3]\d(?:[ T][0-2]\d:[0-5]\d(?::[0-5]\d)?)?)(?!\d)")
DATE_KW = {"start", "end", "start_ms", "end_ms", "since", "until", "t0", "t1", "first", "last", "date_from", "date_to"}
LOADER_ATTRS = {"load", "load_lab", "load_aux", "load_cme", "load_series", "load_1m", "load_1h", "load_1h_native",
                "load_btc", "load_btc_binance", "load_btc_csv", "load_nql", "load_nq", "load_nq1m", "load_nql_1m",
                "load_c1m_1m", "load_c1h", "load_btc1h", "load_cme1h", "load_cme5m", "load_cme1m", "load_cme_1m",
                "load_1min", "load_5m", "load_ext", "load_smt_bars", "load_1s", "load_eurusd_spot", "n1", "get",
                "load_dl", "window", "read_csv", "read_parquet", "read_pickle", "datasets"}


def lab_ids():
    try:
        with open(os.path.join(APEX, "validation", "data_catalog.json")) as fh:
            return set(json.load(fh)["datasets"])
    except (OSError, KeyError, ValueError):
        return set()


LAB_IDS = lab_ids()


# ------------------------------------------------------------------------------------------------ python scan
# Module model: each top-level function, class and assigned name is a node; module-level statements that run on
# import (and the __main__ block) form the node "<entry>". A node's sources are the source families matched by its
# own string constants (docstrings excluded) plus the sources of every node it references (local names, imported
# names, attribute chains on module aliases). A script reads what its "<entry>" reaches. Dynamic access (getattr,
# importlib with a computed name, exec/eval, star imports, a module alias passed as a value) falls back to the
# whole imported module, so the result is an upper bound of what the script can read.
ENTRY = "<entry>"
MAIN = "<main>"     # the `if __name__ == "__main__":` block: runs when the file is the script, not when imported
ALL = "*"
READ_CALLS = {"read_csv", "read_parquet", "read_pickle", "load", "loadtxt", "genfromtxt", "open", "read_json", "read_table"}


def newinfo():
    return dict(strings=[], names=set(), attrs=set(), dyn=False, ids=set(), dynlab=False)


def has_read_call(node):
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            nm = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
            if nm in READ_CALLS or nm in LOADER_ATTRS:
                return True
    return False


class PyScan:
    def __init__(self, src, path):
        self.src, self.path = src, path
        self.lines = src.splitlines()
        self.blines = [x.encode("utf-8") for x in src.split("\n")]   # col offsets are UTF-8 byte offsets
        self.nodes = defaultdict(newinfo)
        self.entry = newinfo()
        self.aliases = {}          # local name -> (module dotted name, attribute or None)
        self.strings = []          # (line, text) non-docstring constants and f-string templates
        self.imports = []          # (line, module dotted name)
        self.syspath = []          # (line, expression source)
        self.calls = []            # (line, func, args, kwargs) of loader-like calls
        self.dates = []            # (line, literal, source line)
        self.epoch_bounds = []     # (line, value, iso)
        self.date_filters = []     # (line, kind, source)
        self.dynamic_lab = []      # (line, why)
        self.n_docstrings = 0

    def seg(self, node):
        # ast.get_source_segment re-splits the whole source on every call (quadratic on large files)
        try:
            l0, c0, l1, c1 = node.lineno, node.col_offset, node.end_lineno, node.end_col_offset
        except AttributeError:
            return ""
        if l0 is None or l1 is None:
            return ""
        if l0 == l1:
            s = self.blines[l0 - 1][c0:c1]
        else:
            s = self.blines[l0 - 1][c0:] + b" " + b" ".join(self.blines[l0:l1 - 1]) + b" " + self.blines[l1 - 1][:c1]
        return s.decode("utf-8", "replace").replace("\n", " ")[:160]

    # -- building
    def build(self, tree):
        for st in tree.body:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                self.fill(st, self.nodes[st.name])
            elif isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                tg = st.targets if isinstance(st, ast.Assign) else [st.target]
                names = [n.id for t in tg for n in ast.walk(t) if isinstance(n, ast.Name)]
                info = newinfo()
                self.fill(st, info)
                for nm in names or ["<anon>"]:
                    merge(self.nodes[nm], info)
                if has_read_call(st.value if st.value is not None else st):
                    merge(self.entry, info)
            elif isinstance(st, ast.If) and "__name__" in self.seg(st.test) and "__main__" in self.seg(st.test):
                self.fill(st, self.nodes[MAIN])
            else:
                self.fill(st, self.entry)

    def fill(self, root, info):
        doc = set()
        for n in ast.walk(root):
            body = getattr(n, "body", None)
            if isinstance(body, list):
                for b in body:
                    if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str):
                        doc.add(id(b.value))
        attr_bases = set()
        for n in ast.walk(root):
            if isinstance(n, ast.Attribute):
                chain, base = [], n
                while isinstance(base, ast.Attribute):
                    chain.append(base.attr)
                    base = base.value
                if isinstance(base, ast.Name):
                    attr_bases.add(id(base))
                    if isinstance(n.ctx, ast.Load):
                        info["attrs"].add(tuple([base.id] + chain[::-1])[:4])
        for n in ast.walk(root):
            if isinstance(n, ast.Constant):
                if id(n) in doc:
                    self.n_docstrings += 1
                    continue
                if isinstance(n.value, str):
                    self.add_string(n.lineno, n.value, info)
                elif isinstance(n.value, int) and not isinstance(n.value, bool) and \
                        946_684_800_000 <= n.value <= 1_893_456_000_000:
                    iso = dt.datetime.fromtimestamp(n.value / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
                    self.epoch_bounds.append((n.lineno, n.value, iso))
            elif isinstance(n, ast.JoinedStr):
                parts = []
                for v in n.values:
                    if isinstance(v, ast.Constant) and isinstance(v.value, str):
                        parts.append(v.value)
                    else:
                        parts.append("{" + self.seg(getattr(v, "value", v)) + "}")
                info["strings"].append((n.lineno, "".join(parts)))
                self.strings.append((n.lineno, "".join(parts)))
            elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and id(n) not in attr_bases:
                info["names"].add(n.id)
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                self.record_import(n)
                if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
                    info["dyn"] = True
            elif isinstance(n, ast.Call):
                self.call(n, info)
            elif isinstance(n, ast.Compare):
                txt = self.seg(n)
                if DATE_RX.search(txt) or re.search(r"\b1[5-9]\d{11}\b", txt):
                    self.date_filters.append((n.lineno, "compare", txt))
            elif isinstance(n, ast.Subscript):
                txt = self.seg(n)
                if DATE_RX.search(txt):
                    self.date_filters.append((n.lineno, "slice", txt))

    def add_string(self, line, s, info):
        info["strings"].append((line, s))
        self.strings.append((line, s))
        for m in DATE_RX.finditer(s):
            ln = self.lines[line - 1].strip()[:160] if line <= len(self.lines) else ""
            self.dates.append((line, m.group(1), ln))

    def record_import(self, n):
        if isinstance(n, ast.Import):
            for a in n.names:
                self.imports.append((n.lineno, a.name))
                self.aliases[a.asname or a.name.split(".")[0]] = (a.name, None)
        elif n.level == 0 and n.module:
            self.imports.append((n.lineno, n.module))
            for a in n.names:
                if a.name == "*":
                    continue
                self.imports.append((n.lineno, f"{n.module}.{a.name}"))
                self.aliases[a.asname or a.name] = (n.module, a.name)
        else:
            for a in n.names:
                mod = n.module or a.name
                self.imports.append((n.lineno, mod))
                self.aliases[a.asname or a.name] = (mod, None if not n.module else a.name)

    def call(self, n, info):
        f = n.func
        name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
        owner = self.seg(f.value) if isinstance(f, ast.Attribute) else ""
        if name in ("insert", "append") and owner.endswith("sys.path") and n.args:
            self.syspath.append((n.lineno, self.seg(n.args[-1])))
        if name == "import_module" and n.args:
            a0 = n.args[0]
            if isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                self.imports.append((n.lineno, a0.value))
                self.aliases.setdefault("__dyn_" + a0.value, (a0.value, None))
            else:
                info["dyn"] = True
        if name in ("getattr", "exec", "eval", "__import__") and not (name == "getattr" and len(n.args) >= 2 and
                                                                    isinstance(n.args[1], ast.Constant)):
            info["dyn"] = True
        if name in LOADER_ATTRS or name in READ_CALLS:
            kws = {k.arg: self.seg(k.value) for k in n.keywords if k.arg}
            self.calls.append((n.lineno, f"{owner + '.' if owner else ''}{name}",
                               ", ".join(self.seg(a) for a in n.args)[:160], kws))
            for k, v in kws.items():
                if k in DATE_KW:
                    self.date_filters.append((n.lineno, f"{name}({k}=)", v))
        if name == "datasets" and (owner in ("ad", "AD", "apexdata") or owner.endswith(".AD")):
            self.dynamic_lab.append((n.lineno, "apexdata.datasets() enumeration"))
            info["dynlab"] = True


def merge(a, b):
    a["strings"] += b["strings"]
    a["names"] |= b["names"]
    a["attrs"] |= b["attrs"]
    a["dyn"] = a["dyn"] or b["dyn"]
    a["dynlab"] = a["dynlab"] or b["dynlab"]


def tags_of_strings(strings):
    t = set()
    for _, s in strings:
        for k, rx in SOURCE_RX.items():
            if rx.search(s):
                t.add(k)
        if s in LAB_IDS:
            t.add("ID:" + s)
        for m in re.finditer(r"(?<![A-Za-z0-9])([A-Z0-9]{1,6}(?:_SK|_D|_1H|_15M|_CB_D)?)_(1m|5m|15m|1h|4h|1D|1h_vendor)\b", s):
            if m.group(1) in LAB_IDS:
                t.add("ID:" + m.group(1))
    return t


# apexdata.py: catalog and registry functions name raw files but read no bars; load/load_aux read the data lab.
APEXDATA_NOREAD = {"dataset_registry", "meta", "catalog", "datasets", "session_spec", "_tfs_for", "SESSIONS", "_I",
                   "SAME_UNDERLYING", "CME_UPDATER_CONTRACT", "US_HOLIDAYS", "MICRO_OF", "AUX_NAMES", "_VOL_FILES"}
APEXDATA_LAB = {"load", "load_aux", "build", "_build_one", "_read_out", "_scan_root", "_ref_es_spx", "_ref_nq_nql",
                "_locate_1m", "_es_residual", "_sibling_offset_steps"}


def scan_python(path, src):
    try:
        tree = ast.parse(src, filename=path)
    except SyntaxError as e:
        return None, f"syntax error: {e}"
    v = PyScan(src, path)
    v.build(tree)
    return v, None


# ------------------------------------------------------------------------------------------------ other scans
JS_IMPORT = re.compile(r"""(?:import\s[^'"]*from\s*|import\(|require\()\s*['"]([^'"]+)['"]""")
SH_CALL = re.compile(r"""(?:^|[\s;&|(])(?:\$PY|\$\{PY\}|python3?|\$VENV/bin/python3?|node)\s+(?:-[IuB]\s+)*"""
                     r"""(?:"?\$\{?\w+\}?/)?([\w./-]+\.(?:py|mjs|cjs))""")
CLI_DATE = re.compile(r"--(?:from|to|start|end|since|until|bars|tail|skips|cut|window)[ =]([^\s\"']+)")


def scan_text(path, src):
    """Regex scan for .mjs/.cjs/.js/.sh/.pine: strings (comment lines dropped), dates, imports/invocations, CLI bounds."""
    out = dict(strings=[], imports=[], dates=[], date_filters=[], calls=[])
    for i, line in enumerate(src.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("//") or (s.startswith("#") and not s.startswith("#!")):
            continue
        out["strings"].append((i, line))
        for m in DATE_RX.finditer(line):
            out["dates"].append((i, m.group(1), s[:160]))
        for m in JS_IMPORT.finditer(line):
            out["imports"].append((i, m.group(1)))
        for m in SH_CALL.finditer(line):
            out["imports"].append((i, m.group(1)))
        for m in CLI_DATE.finditer(line):
            out["date_filters"].append((i, "cli", s[:160]))
        if re.search(r"--data\b|--csv\b|--ticks-from|\$DATA/|\.csv\.gz", line):
            out["calls"].append((i, "cli-data", s[:160], {}))
    return out


# ------------------------------------------------------------------------------------------------ resolution
def module_index(files):
    idx = defaultdict(list)
    for _, p in files:
        if p.endswith(".py"):
            idx[os.path.splitext(os.path.basename(p))[0]].append(p)
    return idx


def eval_syspath(expr, path):
    """Best-effort evaluation of a sys.path entry: string constants and os.path joins of HERE/__file__."""
    here = os.path.dirname(os.path.abspath(path))
    e = expr
    e = re.sub(r"os\.path\.dirname\(os\.path\.abspath\(__file__\)\)", repr(here), e)
    e = re.sub(r"os\.path\.dirname\(__file__\)", repr(here), e)
    env = {"HERE": here, "__file__": path, "os": os, "EXP": os.path.dirname(here), "ROOT": os.path.dirname(here)}
    try:
        val = eval(e, {"__builtins__": {}}, env)  # noqa: S307 - constant folding of repository code
        if isinstance(val, str):
            return os.path.normpath(val if os.path.isabs(val) else os.path.join(here, val))
    except Exception:
        pass
    m = re.search(r"['\"]([^'\"]*(?:experiments|validation|E\d+_\w+|kb|K\d_\w+)[^'\"]*)['\"]", expr)
    if m:
        v = m.group(1).strip("/")
        if m.group(1).startswith("/"):
            return os.path.normpath(m.group(1))
        for base in (here, os.path.dirname(here), os.path.join(APEX, "validation", "python", "experiments"),
                     os.path.join(APEX, "validation", "python")):
            c = os.path.normpath(os.path.join(base, v))
            if os.path.isdir(c):
                return c
    return None


def search_dirs(rec):
    path = rec["path"]
    here = os.path.dirname(path)
    dirs = [here, os.path.dirname(here)]
    for _, expr in rec.get("syspath", []):
        d = eval_syspath(expr, path)
        if d:
            dirs.append(d)
    dirs.append(os.path.join(APEX, "validation", "python"))
    return dirs


def resolve_module(mod, rec, idx):
    """Dotted module name -> file path in the scanned universe (None if external)."""
    if rec["path"].endswith((".mjs", ".cjs", ".js", ".sh")):
        here = os.path.dirname(rec["path"])
        cand = os.path.normpath(os.path.join(here, re.sub(r"^\$\{?HERE\}?/", "", mod)))
        if os.path.isfile(cand):
            return cand
        b = os.path.basename(mod)
        for d in search_dirs(rec):
            c = os.path.join(d, b)
            if os.path.isfile(c):
                return os.path.normpath(c)
        return None
    base = mod.split(".")[-1]
    hits = idx.get(base, [])
    if not hits:
        return None
    for d in search_dirs(rec):
        for h in hits:
            if os.path.dirname(h) == os.path.normpath(d):
                return h
    return hits[0] if len(hits) == 1 else None


# ------------------------------------------------------------------------------------------------ attribution
def experiment_of(path):
    rel = os.path.relpath(path, APEX)
    parts = rel.split(os.sep)
    if parts[:3] == ["validation", "python", "experiments"] and len(parts) > 3:
        top = parts[3]
        m = re.match(r"R10_(E\d+)_", top) or re.match(r"(E\d+)_", top)
        return m.group(1) if m else top
    if parts[:3] == ["validation", "python", "kb"]:
        return "KB:" + parts[3].split("_")[0]
    if parts[:2] == ["validation", "stress"]:
        return "E13"
    if parts[:2] == ["validation", "pine"]:
        return "OT"
    if parts[:2] == ["validation", "python"]:
        return "LIB"
    if parts[:2] == ["research", "prototypes"]:
        return "E14"
    if parts[:2] == ["APEX_TESTS", "math"]:
        return "MATH"
    if parts[:2] == ["APEX_TESTS", "phase5"]:
        return "P5"
    if parts[:2] == ["APEX_TESTS", "phase6"]:
        return "P6"
    return "?"


def pass_of(path):
    rel = os.path.relpath(path, APEX).replace(os.sep, "/")
    b = os.path.basename(rel)
    if re.search(r"/R10_E\d+_|/r10/", rel) or re.match(r"(?:e\d+_)?r10", b) or "_r10" in b:
        return "R10"
    return "main"


def kind_of(path, rec):
    b = os.path.basename(path)
    if b.startswith("test_") or b.endswith("_test.mjs") or "selftest" in b:
        return "test"
    if re.match(r"(qc|check_data|qc_data|qc_nqlong|e\d+_datacheck|e\d+_flagcheck)", b) or "dataqc" in b:
        return "qc"
    if re.search(r"summar|report|tables|build_report|_bh\.py|holm9|doc_tables|markdown", b):
        return "summary"
    if b.endswith(".pine"):
        return "pine"
    if rec.get("is_lib"):
        return "lib"
    return "script"


# ------------------------------------------------------------------------------------------------ scan driver
def scan(scratchpad=None):
    files = discover()
    idx = module_index(files)
    recs, models = {}, {}
    for label, p in files:
        with open(p, encoding="utf-8", errors="replace") as fh:
            src = fh.read()
        rec = dict(path=p, rel=os.path.relpath(p, REPO), scope=label, sha256=hashlib.sha256(src.encode()).hexdigest(),
                   lines=src.count("\n") + 1, experiment=experiment_of(p), pass_=pass_of(p))
        v = None
        if p.endswith(".py"):
            v, err = scan_python(p, src)
            if v is None:
                rec["error"] = err
        if v is not None:
            rec.update(imports=v.imports, syspath=v.syspath, calls=v.calls, dates=v.dates, epoch_bounds=v.epoch_bounds,
                       date_filters=v.date_filters, dynamic_lab=v.dynamic_lab, docstrings=v.n_docstrings)
            rec["strings_n"] = len(v.strings)
            nodes = {k: dict(x) for k, x in v.nodes.items()}
            nodes[ENTRY] = v.entry
            rec["is_lib"] = not any(x["strings"] or x["names"] or x["attrs"] for x in [v.entry]) or \
                (not _has_main(src) and len(v.nodes) > 2)
            models[p] = dict(nodes=nodes, aliases=v.aliases)
        else:
            t = scan_text(p, src)
            rec.update(imports=t["imports"], dates=t["dates"], date_filters=t["date_filters"], calls=t["calls"],
                       syspath=[], dynamic_lab=[])
            rec["strings_n"] = len(t["strings"])
            info = newinfo()
            info["strings"] = t["strings"]
            models[p] = dict(nodes={ENTRY: info}, aliases={})
            rec["is_lib"] = False
        rec["kind"] = kind_of(p, rec)
        recs[p] = rec
    # resolve aliases and imports to files
    for p, rec in recs.items():
        m = models[p]
        m["alias_paths"] = {}
        for local, (mod, attr) in m["aliases"].items():
            q = resolve_module(mod, rec, idx)
            if q is None and attr is not None:           # from package import module
                q2 = resolve_module(attr, rec, idx)
                if q2 is not None and q2 != p:
                    m["alias_paths"][local] = (q2, None)
                continue
            if q is not None and q != p:
                m["alias_paths"][local] = (q, attr)
        deps = []
        for line, mod in rec["imports"]:
            q = resolve_module(mod, rec, idx)
            if q is not None and q != p and q in recs:
                deps.append((line, q))
        rec["deps"] = sorted(set(deps))
    # direct tags per node
    direct = {}
    for p, m in models.items():
        base = os.path.basename(p)
        for nm, info in m["nodes"].items():
            t = tags_of_strings(info["strings"])
            if base == "apexdata.py" and os.path.dirname(p) == os.path.join(APEX, "validation", "python"):
                # ids named inside apexdata are registry/metadata; a caller reads the ids it passes itself
                t = {x for x in t if not x.startswith("ID:")}
                if nm in APEXDATA_NOREAD:
                    t = set()
                if nm in APEXDATA_LAB or info["names"] & {"DATA", "RAW"}:
                    t.add("LAB")
                    if nm in ("build", "_scan_root"):      # these walk the whole registry
                        t.add("ID:*")
            if info.get("dynlab"):
                t.add("ID:*")
            direct[(p, nm)] = t
    # reference graph
    def refs(p, nm):
        m = models[p]
        info = m["nodes"][nm]
        out = set()
        ap = m["alias_paths"]
        for n in info["names"]:
            if n in m["nodes"] and n != nm:
                out.add((p, n))
            elif n in ap:
                q, attr = ap[n]
                out.add((q, ENTRY))
                out.add((q, attr) if attr else (q, ALL))      # a module object used as a value: whole module
        for ch in info["attrs"]:
            b = ch[0]
            if b in ap:
                q, attr = ap[b]
                out.add((q, ENTRY))
                if attr:
                    out.add((q, attr))
                else:
                    out.add(member(q, ch[1:]))
            elif b in m["nodes"] and b != nm:
                out.add((p, b))
        if info["dyn"]:
            for q, _ in ap.values():
                out.add((q, ALL))
        # importing a scanned module runs its entry
        if nm == ENTRY:
            for _, q in recs[p]["deps"]:
                out.add((q, ENTRY))
        return {(q, n) for q, n in out if q in models}

    def member(q, rest):
        mq = models.get(q)
        if mq is None or not rest:
            return (q, ALL)
        a = rest[0]
        if a in mq["nodes"]:
            return (q, a)
        if a in mq["alias_paths"]:
            q2, a2 = mq["alias_paths"][a]
            if a2:
                return (q2, a2)
            return member(q2, rest[1:]) if len(rest) > 1 else (q2, ALL)
        return (q, ALL)

    graph = {}
    for p, m in models.items():
        for nm in m["nodes"]:
            graph[(p, nm)] = refs(p, nm)
        graph[(p, ALL)] = {(p, nm) for nm in m["nodes"] if nm != MAIN}
        direct[(p, ALL)] = set()
    for k in list(graph):
        for r in list(graph[k]):
            if r not in graph:                      # unknown member of a scanned module: whole module
                graph[k].discard(r)
                graph[k].add((r[0], ALL))
    # fixed point
    src = {k: set(direct.get(k, set())) for k in graph}
    changed = True
    while changed:
        changed = False
        for k, rs in graph.items():
            before = len(src[k])
            for r in rs:
                src[k] |= src.get(r, set())
            if len(src[k]) != before:
                changed = True
    dyn_any = {}
    for p, m in models.items():
        dyn_any[p] = any(x["dyn"] for x in m["nodes"].values())
    for p, rec in recs.items():
        reach = src[(p, ENTRY)] | src.get((p, MAIN), set())
        defines = src[(p, ALL)]
        rec["reach"] = sorted(x for x in reach if not x.startswith("ID:"))
        rec["reach_ids"] = sorted(x[3:] for x in reach if x.startswith("ID:"))
        rec["defines"] = sorted(x for x in defines if not x.startswith("ID:"))
        rec["direct"] = sorted(x for x in direct[(p, ENTRY)] | set().union(*[direct[(p, n)] for n in models[p]["nodes"]])
                               if not x.startswith("ID:"))
        rec["dynamic"] = dyn_any[p]
        # provenance: which files contribute each reached source (first hop files)
        prov = defaultdict(set)
        for (q, n) in _reach_nodes(graph, (p, ENTRY)) | _reach_nodes(graph, (p, MAIN)):
            for t in direct.get((q, n), ()):
                prov[t].add(os.path.relpath(q, REPO) + ("" if n in (ENTRY, ALL) else f"::{n}"))
        rec["provenance"] = {k: sorted(v)[:6] for k, v in prov.items()}
    sweep = sweep_scratchpad(scratchpad) if scratchpad else None
    return recs, sweep


def _has_main(src):
    return "__main__" in src


def _reach_nodes(graph, start):
    seen, stack = set(), [start]
    while stack:
        k = stack.pop()
        if k in seen:
            continue
        seen.add(k)
        stack.extend(graph.get(k, ()))
    return seen


SWEEP_RX = re.compile(r"mnq_2026_1min|dl_e8|nqes/data|(?:ES|NQ)_[25]min|(?:MES|MGC|SIL)_1min|"
                      r"BTCUSDC-1h|BTCUSDC-4h|BTCUSDC-1d-1704|BTCUSDT-1d|"
                      r"\b(?:MNQ|MES|MGC|SIL)_SK\b|BTC_(?:1m|5m|15m|1h|4h|1D)\.csv\.gz|load\(\s*['\"]BTC['\"]|"
                      r"load_lab\(\s*['\"]BTC['\"]|BTCUSD_CB_D")
SWEEP_SKIP = {"apexvenv", "node_modules", "site-packages", "__pycache__", ".git", "venv"}


def sweep_scratchpad(root):
    """Token-only sweep of scripts outside the repository (ad-hoc probes, the pre-APEX study tools)."""
    hits = []
    n = 0
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SWEEP_SKIP and not x.startswith("venv") and not x.startswith(".")]
        for f in fs:
            if not f.endswith((".py", ".mjs", ".cjs", ".sh")):
                continue
            p = os.path.join(d, f)
            n += 1
            try:
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for i, line in enumerate(fh, 1):
                        if SWEEP_RX.search(line):
                            hits.append((os.path.relpath(p, root), i, line.strip()[:160]))
            except OSError:
                continue
    return dict(root=root, files_scanned=n, hits=hits)


# ================================================================================================ curated evidence
# One entry per (experiment pass, dataset window). use: FIT / DECIDE / DESC (module docstring).
# win: the window read, as stated in the report (or the file span where the script applies no date filter).
# ev: report section(s) and code lines that establish the window and the use. src: the scan source families the
# entry covers (the cross-check requires every scanned (experiment, source) pair to be covered).
E = []


def ent(exp, pas, ds, inst, win, use, ev, src, note=""):
    E.append(dict(exp=exp, pass_=pas, ds=ds, inst=inst, win=win, use=use, ev=ev, src=src, note=note))


R = "apex/research/experiments/"
X = "apex/validation/python/experiments/"

# ---- E1 forecast paths (report sections 1, 2, 8; R10 passes)
ent("E1", "main", "D1", "NQ ES YM RTY 1h; CL 1h", "2025-03-21..2026-04-15 (CL 2025-06-01..); walk-forward dev = first half, "
    "holdout 2025-11-12..2026-04-15 (CL 2026-01-08..)", "FIT",
    R + "E1_forecast_paths.md §1 (data), §2 (dev/holdout), table 'holdout period'; " + X + "E1_forecast_paths/e1_run.py:20-21,45-60",
    ["STUDY_CME"], "band window W, scheme choice (U0/U3), method verdicts; holdout verdicts set the cone design (DECIDE).")
ent("E1", "main", "D2", "NQ ES YM RTY CL GC 5m (from 1min)", "2026-01-20..2026-04-15; holdout 2026-03-09..04-15 "
    "(GC 03-02..)", "FIT", R + "E1_forecast_paths.md §1, holdout table; " + X + "E1_forecast_paths/e1_run.py:51-56", ["STUDY_CME"])
ent("E1", "main", "D4", "BTC 1h", "2016-01-01..2025-01-07 00:00; holdout 2020-09-03..2025-01-07", "FIT",
    R + "E1_forecast_paths.md §1 ('BTC 1h: 2016-01-01 → 2025-01-07, 79,057 bars'), holdout table; "
    + X + "E1_forecast_paths/e1_run.py:21 (classic_tools/btc_1h.csv)", ["STUDY_BTC1H"])
ent("E1", "R10", "D1/D2/D4", "same series as main (raw repair, independent re-implementation, look-ahead, MC)",
    "same files; no window beyond the main pass", "DESC",
    R + "E1_forecast_paths.md R10 corrections; " + X + "E1_forecast_paths/e1_r10_*.py, e1_r10b_*.py, e1_r10c_indep_d.py, "
    "e1_r10d_*.py (CME = amt_data, BTC = classic_tools/btc_1h.csv)", ["STUDY_CME", "STUDY_BTC1H", "DERIVED"],
    "R10 corrections changed wording of E1 claims; every window they read is already FITTED by the main pass.")
ent("E1", "R10", "D2", "NQ ES YM RTY CL GC 5m from the data lab (e1_r10c_datalab)", "data-lab files end 2026-04-15 "
    "(data_catalog.json); only CME 5m re-run, BTC not re-run", "DESC",
    X + "E1_forecast_paths/e1_r10c_datalab.py:2-15,29 (SERIES = CME 5m only; the docstring's 'BTC 1h ... no excluded "
    "window' is prose)", ["LAB", "DERIVED"],
    "e1_r10c_datalab re-fits nothing on BTC: no BTC id is loaded.")
ent("E1", "R10", "D4", "data-lab BTC 1h file and BTC.qc.json (e1_r10c_dataqc, QC comparison)",
    "whole file read (2012-01-01 -> 2026-11-29, pd.read_csv, no date filter); rows used only through a left merge on the "
    "E1 timestamps (<= 2025-01-07); excluded windows filtered to the E1 holdout span", "DESC",
    X + "E1_forecast_paths/e1_r10c_dataqc.py:31-38 (dl_frame reads the file whole), 61-90 (BTC branch: zero-volume and "
    "flat-hour counts on the E1 file; merge on E1 times; qc windows overlapping the holdout)", ["LAB", "DERIVED"],
    "VALIDATION_PLAN 2.2 named e1_r10c_* as a possible reader of BTC after 2025-01-07. The file is read whole, so the "
    "window is touched, but only E1-range rows enter a statistic and nothing is fitted: DESCRIPTIVE.")
ent("E1", "main", "D10", "E1 cone datasets (CME 1h and 5m, BTC 1h; the plan adds NQL)", "the E1 windows above (+ NQL "
    "2022-12..2025-12, FITTED by E2-E17)", "FIT", R + "E1_forecast_paths.md §1-§2 (band window, scheme and interpolation "
    "verdicts on these series); VALIDATION_PLAN 2.1 D10", ["DERIVED"],
    "D10 is the union of windows already FITTED; the cone design (W, scheme, sqrt-k interpolation) was chosen on it.")
ent("E1", "R10", "D1/D2/D4", "R10_E1_forecast_paths/ independent verification", "study files (CME to 2026-04-15, BTC 1h "
    "to 2025-01-07)", "DESC", X + "R10_E1_forecast_paths/r10_independent.py:22-30, r10_rollcheck.py:17-36",
    ["STUDY_CME", "STUDY_BTC1H", "DERIVED"])

# ---- E2 signals (pre-registration in the report; data in e2data.py)
ent("E2", "main", "D3", "NQ (NQL) 5m/15m/1h", "2022-12-26..2025-12-11; DEV/TEST chronological", "FIT",
    R + "E2_signals.md (pre-registration, data); " + X + "E2_signals/e2data.py:18,63-75,155", ["NQL_RAW"])
ent("E2", "main", "D1", "ES YM RTY CL 1h (NQ 1h cross-check)", "2025-03-21..2026-04-15 (CL 2025-06-01..)", "FIT",
    X + "E2_signals/e2data.py:19,118-139,155", ["STUDY_CME"])
ent("E2", "main", "D4", "BTC 1h", "2016-01-01..2025-01-07 (VALIDATION_PLAN 2.2: 'E2 ... used BTC 1h only up to 2025-01-07')",
    "FIT", X + "E2_signals/e2data.py:20,140-146", ["STUDY_BTC1H"])
ent("E2", "R10", "D1/D3/D4", "same datasets", "same files", "DESC", X + "E2_signals/r10/*.py (D.load via e2data); "
    "out/r10/", ["NQL_RAW", "STUDY_CME", "STUDY_BTC1H", "DERIVED"])

# ---- E3 DOL hypotheses
ent("E3", "main", "D1", "NQ ES YM RTY CL 1h", "2025-03-21..2026-04-15; IS/OOS by time", "FIT",
    R + "E3_dol_hypotheses.md A (data), B.7; " + X + "E3_dol_hypotheses/e3lib.py:9-16,49-60", ["STUDY_CME"])
ent("E3", "main", "D2", "NQ ES YM RTY CL 5m", "2026-01-20..2026-04-15", "FIT", X + "E3_dol_hypotheses/e3lib.py:16,69-80",
    ["STUDY_CME"])
ent("E3", "main", "D3", "NQL 5m", "2022-12-26..2025-12-11", "FIT", X + "E3_dol_hypotheses/e3lib.py:10,16", ["NQL_RAW"])
ent("E3", "main", "D4", "BTC 1h", "2016-01-01..2025-01-07", "FIT", X + "E3_dol_hypotheses/e3lib.py:11,15", ["STUDY_BTC1H"],
    "the RESEARCH prior curve (EQIDX/ENERGY <= 15m, H = 60) and the lvr term are fitted here (ARCH/MATH p_prior).")
ent("E3", "R10", "D1/D2/D3/D4", "same datasets", "same files", "DESC",
    X + "E3_dol_hypotheses/r10/r10lib.py:11-14,52-75", ["STUDY_CME", "STUDY_BTC1H", "NQL_RAW", "DERIVED"])

# ---- E4 regime and calibration
ent("E4", "main", "D1", "NQ ES YM RTY CL 1h", "2025-03-21..2026-04-15", "FIT",
    R + "E4_regime_calibration.md (data section); " + X + "E4_regime_calibration/e4lib.py:12-14,33-40,420-440",
    ["STUDY_CME"], "Hys-B thresholds, OE50 settings, calibration gate constants.")
ent("E4", "main", "D2", "CME 5m (from 1min)", "2026-01-20..2026-04-15", "FIT", X + "E4_regime_calibration/e4lib.py:430",
    ["STUDY_CME"])
ent("E4", "main", "D4", "BTC 1h", "2016-01-01..2025-01-07", "FIT", X + "E4_regime_calibration/e4lib.py:14,118",
    ["STUDY_BTC1H"])
ent("E4", "R10", "D1/D2/D4", "same datasets (r10_*.py incl. r10_spot_btc)", "same files (BTC via e4lib.load_btc = "
    "classic_tools/btc_1h.csv)", "DESC", X + "E4_regime_calibration/r10_spot_btc.py:57, e4lib.py:14",
    ["STUDY_CME", "STUDY_BTC1H", "DERIVED"])

# ---- E5 stats library
ent("E5", "main", "D1", "NQ ES 1h (smoke)", "2025-03-21..2026-04-15", "DESC",
    R + "E5_statslib.md; " + X + "E5_statslib/smoke_real_data.py:12,30-38", ["STUDY_CME"],
    "library smoke on real data; block-length exploration (explore_block_size.py) chose a library default, not an APEX "
    "parameter, on data already FITTED by E1-E4.")
ent("E5", "R10", "D1", "real-data checks", "study CME files", "DESC", X + "E5_statslib/r10/r10_realdata.py",
    ["STUDY_CME", "DERIVED"])

# ---- E6 sweep lifecycle
ent("E6", "main", "D1", "ES NQ YM RTY CL 1h", "2025-03-21..2026-04-15", "FIT",
    R + "E6_sweep_lifecycle.md (data); " + X + "E6_sweep_lifecycle/e6lib.py:19-30,113-127", ["STUDY_CME"],
    "lifecycle parameters K, N, M, ejection.")
ent("E6", "main", "D2", "CME 1min -> 5m/15m (+ 6E 6B from smt_data)", "2026-01-20..2026-04-15 (FX 2026-03-08..)", "FIT",
    X + "E6_sweep_lifecycle/e6lib.py:96-110", ["STUDY_CME", "STUDY_SMT"])
ent("E6", "main", "D3", "NQL", "2022-12-26..2025-12-11", "FIT", X + "E6_sweep_lifecycle/e6lib.py:23", ["NQL_RAW"])
ent("E6", "main", "D4", "BTC 1h", "2016-01-01..2025-01-07", "FIT", X + "E6_sweep_lifecycle/e6lib.py:24", ["STUDY_BTC1H"])
ent("E6", "main", "D7", "6E 6B (smt_data)", "2026-03-08..2026-04-15", "FIT", X + "E6_sweep_lifecycle/e6lib.py:105, "
    "r10_independent.py:32", ["STUDY_SMT"])
ent("E6", "R10", "D1/D2/D3/D4/D7", "same datasets (r10_*.py, verify_*.py, unc.py)", "same files", "DESC",
    X + "E6_sweep_lifecycle/r10_independent.py:10-33, r10_dst.py:22-51", ["STUDY_CME", "STUDY_SMT", "STUDY_BTC1H",
                                                                          "NQL_RAW", "DERIVED"])

# ---- E7 structure rules
ent("E7", "main", "D1/D2/D3/D4", "E7 datasets via E2/E3-style loaders", "study files (CME to 2026-04-15, NQL, BTC 1h "
    "to 2025-01-07)", "FIT", R + "E7_structure_rules.md (data); " + X + "E7_structure_rules/e7lib.py", ["STUDY_CME", "NQL_RAW",
                                                                                                   "STUDY_BTC1H", "DERIVED"],
    "pivot p, close rule, structure states.")
ent("E7", "R10", "D1/D2/D3/D4", "same datasets", "same files", "DESC", X + "E7_structure_rules/r10_*.py",
    ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- E8 session and time
ent("E8", "main", "D2", "CME 1m ES NQ YM RTY CL GC (+ FX smt_data)", "2026-01-20..2026-04-15", "FIT",
    R + "E8_session_time.md A.1; " + X + "E8_session_time/e8data.py:33-35,131-151", ["STUDY_CME", "STUDY_SMT"])
ent("E8", "main", "D1", "CME native 1h", "2025-03-21..2026-04-15", "FIT", X + "E8_session_time/e8data.py:195-210",
    ["STUDY_CME"])
ent("E8", "main", "D3", "NQL 1m", "2022-12-26..2025-12-11 (H3a per calendar year)", "FIT",
    R + "E8_session_time.md A.4; " + X + "E8_session_time/e8data.py:78", ["NQL_RAW"])
ent("E8", "main", "D7", "6E 6B 1m (smt_data)", "2026-03-08..2026-04-15", "FIT", X + "E8_session_time/e8data.py:35,133",
    ["STUDY_SMT"])
ent("E8", "main", "D4", "BTC 1h (classic_tools/btc_1h.csv via e15data.e2data.BTC)", "2016-01-01..2025-01-07 (study file "
    "end)", "FIT", X + "E8_session_time/e8data.py:31,37,196-201,279", ["STUDY_BTC1H"],
    "hour-of-day and session profiles include BTC as the 24x7 class.")
ent("E8", "main", "D5", "MNQ_SK (mnq_2026_1min.csv), MES_SK (dl_e8 MES_1min.csv); MGC_SK cross-check",
    "files read whole (MNQ 2026-01-02..05-01, MES 2026-03-15..05-04, MGC 2026-03-22..05-01); clock and logistic fitted "
    "on all EXT windows including days >= 2026-04-16; the 'fresh holdout' statistic is computed on days >= 2026-04-16",
    "DECIDE",
    R + "E8_session_time.md A.1 (EXT row: 'Part 3 fresh holdout (days >= 2026-04-16)'), A.4 H3a, B.3 ('The fresh holdout "
    "(days >= 2026-04-16 ...) gives MNQ +10.74 ..., MES +16.38 ..., pooled +13.38 [+2.79, +23.98]'), R10.2 (EXT clock); "
    + X + "E8_session_time/e8_p3_drive.py:22-23,380-396 (z_insample(..., np.ones(len(xs), bool)) = all windows; "
    "fresh = RX.date >= 2026-04-16); EVIDENCE_LEDGER row 126 and FEATURE_REGISTRY SES-05 quote the holdout",
    ["MNQ_2026_RAW", "DLE8"],
    "The hold-out verdict is evidence for ledger row 126 (US cash-open volatility window, CONTEXT-ONLY, SES-05 display). "
    "Nuisance clock + logistic were fitted on these days. No marker, target, Draw Score, cost, cone or gate parameter was "
    "chosen on it.")
ent("E8", "R10", "D5", "EXT clock rebuilt from full days (r10_ext_clock.py)", "same EXT files", "DESC",
    R + "E8_session_time.md R10.2 ('changes the fresh-holdout cell from +13.38 ... to +13.59 ... No correction is "
    "needed'); " + X + "E8_session_time/r10/r10_ext_clock.py", ["MNQ_2026_RAW", "DLE8", "DERIVED"])
ent("E8", "R10", "D1/D2/D3/D4/D7", "same datasets", "same files (BTC 1h study file to 2025-01-07)", "DESC",
    X + "E8_session_time/r10/*.py", ["STUDY_CME", "STUDY_SMT", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- E9 momentum factors
ent("E9", "main", "D3", "NQL 5m/15m/1h", "2022-12-26..2025-12-11", "FIT", R + "E9_momentum_factors.md (data); "
    + X + "E9_momentum_factors/e9lib.py:26-47,198", ["NQL_RAW"])
ent("E9", "main", "D1/D2", "CME 1h and 5m (NQ_5m26 ES YM RTY 5m)", "2025-03-21..2026-04-15; 5m 2026-01-20..04-15", "FIT",
    X + "E9_momentum_factors/e9lib.py:28,44,224-228", ["STUDY_CME"])
ent("E9", "main", "D7", "6E 6B 5min (smt_data)", "2026-03-08..2026-04-15", "FIT", X + "E9_momentum_factors/e9lib.py:29,224",
    ["STUDY_SMT"])
ent("E9", "main", "D4", "BTC 1h", "2016-01-01..2025-01-07", "FIT", X + "E9_momentum_factors/e9lib.py:30", ["STUDY_BTC1H"])
ent("E9", "main", "D2", "data-lab 1m QC flag sidecars (off-contract/stale mask only)", "flags of the same CME 1m files "
    "(to 2026-04-15)", "DESC", X + "E9_momentum_factors/e9lib.py:9,86-103 (qc_frame / flags only)", ["LAB"])
ent("E9", "R10", "D1/D2/D3/D4/D7", "same datasets (r10_verify.py)", "same files", "DESC",
    X + "E9_momentum_factors/r10_verify.py", ["NQL_RAW", "STUDY_CME", "STUDY_SMT", "STUDY_BTC1H", "LAB", "DERIVED"])

# ---- E10 volume and VWAP
ent("E10", "main", "D3", "N1 NQ 1min -> 5m/1h", "2022-12-26..2025-12-11; IS < 2024-07-01 <= OOS", "FIT",
    R + "E10_volume_vwap.md A1 (N1), E3; " + X + "E10_volume_vwap/e10lib.py:19,46-52", ["NQL_RAW"])
ent("E10", "main", "D1/D2", "C1 CME 1min -> 5m, C2 CME 1h (ES NQ YM RTY CL; GC as control)", "2026-01-20..2026-04-15; "
    "2025-03-21..2026-04-15", "FIT", R + "E10_volume_vwap.md A1 (C1, C2); " + X + "E10_volume_vwap/e10lib.py:20,54-64",
    ["STUDY_CME"])
ent("E10", "main", "D4", "B1 BTC 1h (Bitstamp study file)", "2016-01-01..2025-01-07", "FIT", R + "E10_volume_vwap.md A1 (B1)",
    ["STUDY_BTC1H"])
ent("E10", "main", "D4", "B2 Binance BTCUSDC 1h (pinets fixture) and data-lab Bitstamp BTC 1m/1h",
    "B2 2024-01-01..2025-11-20 whole; Q4b fits M0/M1 on the first half and scores the second half (into 2025); E3(ii) "
    "'fit 2024, test 2025-01-01 -> 2025-11-20'; Bitstamp 1m intrabars over the same hours", "DECIDE",
    R + "E10_volume_vwap.md A1 (B2 row), E2 (Q4b/Q4c, 'Fit on the first half in time, ... second half'), E3 (ii) "
    "('BTC 1h: fit 2024, test 2025-01-01 → 2025-11-20'), F (results feed the volume wording/weights); "
    + X + "E10_volume_vwap/e10lib.py:23,92-104, e2_delta_truth.py:121-125, e3_range_volume.py:184",
    ["BINANCE_FIX", "LAB"],
    "Decides the candle-delta and substitute-volume rules (volume features are display-only / down-weighted [P-E10]).")
ent("E10", "main", "D4", "Bitstamp BTC 1h and 1m from the data lab as 'known-bad' volume series (E4b gating)",
    "whole files 2012-01-01..2026-11-29 (load_lab(..., clean=False), no start/end)", "DECIDE",
    R + "E10_volume_vwap.md E4 (b) ('Known-bad: ... Bitstamp 1m and 1h'; pass rule on detection share), F; "
    + X + "E10_volume_vwap/e4_gating.py:108-110", ["LAB"],
    "Volume data-quality gate (NO-VOLUME / ZERO-HEAVY) evaluated on zero-volume runs across the whole BTC file.")
ent("E10", "main", "D5", "MNQ_SK 1m whole file as 'known-bad' (zero-volume stretch) series (E4b gating)",
    "whole file 2026-01-02..2026-05-01 (load_lab('MNQ_SK','1m', clean=False), no start/end): the post-2026-04-15 tail "
    "enters the false-positive denominator of the gate", "DECIDE",
    R + "E10_volume_vwap.md E (D3 row: 'MNQ 1-minute 2026-01-02 → 05-01 (MNQ_SK_1m)'), E4 (b); "
    + X + "E10_volume_vwap/e4_gating.py:108", ["LAB"],
    "Data-quality decision only (volume gate); no price outcome is used. Counted as FITTED under the conservative rule.")
ent("E10", "main", "D6", "EURUSD 15m (MT5) and 1h broker files; EURUSD spot 1h (bias_data)",
    "EURUSD_15M 2022-10-09..2023-10-02; EURUSD_1H 2017-04-18..2018-02-07; bias_data EURUSD 2017-04..2018-02", "DECIDE",
    R + "E10_volume_vwap.md A1 (F1), E4 (b) clean series; " + X + "E10_volume_vwap/e4_gating.py:98-99, e10lib.py:24,106",
    ["LAB", "BIAS_DATA"], "volume-gate false-positive check and Q5 seasonality shape.")
ent("E10", "main", "D7", "21 data-lab CME roots (E5 instrument hold-out) + 6E 6B M6E M6B MBT MET 1-second (T1)",
    "2026-01..2026-04-15 (6x 2026-03-08..; MBT/MET ..03-27)", "DECIDE",
    R + "E10_volume_vwap.md E5 ('6A, 6B, 6C, 6E, 6J, 6N, 6S, HG, HO, NG, SI, TN, UB, ZB, ZF, ZN, ZT, ZC, ZM, ZS, ZW (21)'), "
    "F5 ('failed its hold-out'); " + X + "E10_volume_vwap/e5_fresh_instruments.py:40, e10lib.py:66-82", ["LAB", "STUDY_SMT"])
ent("E10", "main", "D1/D2", "data-lab GC 1h/1m (repair evidence), NQ 1m conventions", "files to 2026-04-15", "DESC",
    X + "E10_volume_vwap/e4_gating.py:46-49 (descriptive rows)", ["LAB"])
ent("E10", "R10", "D1/D2/D3/D4/D7", "r10/*.py (independent Q1, bootstrap, data conventions, E5 checks, E5 clean base)",
    "same files; r10_data_conventions reads data-lab BTC 1h whole and the Binance fixture for a timestamp check", "DESC",
    R + "E10_volume_vwap.md R10 section; " + X + "E10_volume_vwap/r10/r10_data_conventions.py:46-52, r10_e5_checks.py, "
    "r10_e5_cleanbase.py", ["LAB", "STUDY_CME", "NQL_RAW", "BINANCE_FIX", "DERIVED"])

# ---- E11 MTF and intermarket
ent("E11", "main", "D4", "BTC 1h (DAY) and BTC 5m (SCALP) from the data lab",
    "DAY 2019-01-01..2026-11-29, IS < 2023-09-30 <= OOS; SCALP 2023-01-01..2026-11-29, IS < 2025-05-06 <= OOS", "FIT",
    R + "E11_mtf_intermarket.md §3 (Data table: 'BTC 2019-01-01..2026-11-29 (split 2023-09-30; 68,943)', 'BTC "
    "2023-01-01..2026-11-2[9] (split 2025-05-06; 406,648)'), §0 design consequences 1, 3 (MTF zero weight; BALANCED "
    "abstention [P-E11]), A2 BTC-only candidate; " + X + "E11_mtf_intermarket/e11lib.py:29 (AD.load(..., start, end)), "
    "e11_inter.py:35", ["LAB"],
    "BTC after 2025-01-07 is IS for SCALP (2025-01-07..2025-05-06) and OOS for both hierarchies; the A1-A4 and C1/C4/C5 "
    "verdicts that set the MTF design pool it (DAY pool is about two-thirds BTC).")
ent("E11", "main", "D3", "NQL 1h and 5m (data lab; raw NQL through apexdata.read_nql)", "2022-12-26..2025-12-12 "
    "(DAY split 2024-10-05)", "FIT", R + "E11_mtf_intermarket.md §3", ["LAB", "NQL_RAW"])
ent("E11", "main", "D1", "ES SI 1h; CL 1h; YM RTY 1h_vendor (sensitivity)", "2025-03-21..2026-04-15 (split 2025-11-10); "
    "CL 2025-06-01.. (split 2025-12-09)", "FIT", R + "E11_mtf_intermarket.md §3; " + X + "E11_mtf_intermarket/e11_inter.py:225",
    ["LAB"])
ent("E11", "main", "D2", "ES NQ YM RTY CL GC 5m", "2026-01-20..2026-04-15 (split 2026-03-12); GC ..03-26", "FIT",
    R + "E11_mtf_intermarket.md §3", ["LAB"])
ent("E11", "main", "D7", "C2/C6 panels (smt_data: indices, metals, 6E 6B M6E M6B, MBT MET) and C5 refs",
    "2026-01-20..2026-04-15 (1h 2025-03-24..); IS/OOS by time", "FIT",
    R + "E11_mtf_intermarket.md §0 C2 ('supported (small)' -> PoT logit +0.05), §7, C6 addendum; "
    + X + "E11_mtf_intermarket/e11_smt.py:16, e11_c6.py:17, e11_c2_dq.py:36", ["STUDY_SMT_PANELS", "LAB"])
ent("E11", "R10", "D1/D2/D3/D4/D7", "r10/r10_mtf.py (independent MTF re-implementation)", "same windows as main "
    "(E.load(rid, tf, st, en) with the report's spans)", "DESC",
    R + "E11_mtf_intermarket.md R10; " + X + "E11_mtf_intermarket/r10/r10_mtf.py:175,246-249, r10_inter.py (data_checks "
    "reads smt_data)", ["LAB", "NQL_RAW", "STUDY_SMT", "DERIVED"],
    "re-reads BTC to 2026-11-29; changes no design decision beyond the main pass.")

# ---- E12 tradeability
ent("E12", "main", "D3", "NQL 1m/5m/15m", "2022-12-26..2025-12-11", "FIT", R + "E12_tradeability.md A (data table); "
    + X + "E12_tradeability/e12lib.py:17,76", ["NQL_RAW"], "cost presets, CRR bands, CMR_H.")
ent("E12", "main", "D2", "C1M CME 1m NQ ES YM RTY GC CL (+ MBT from smt_data)", "2026-01-20..2026-04-15", "FIT",
    R + "E12_tradeability.md A (C1M), A10 confirmation; " + X + "E12_tradeability/e12lib.py:135-145,223",
    ["STUDY_CME", "STUDY_SMT"])
ent("E12", "main", "D1", "C1H CME 1h ES YM RTY NQ CL", "2025-03-21..2026-04-15", "FIT", R + "E12_tradeability.md A (C1H); "
    + X + "E12_tradeability/e12lib.py:166", ["STUDY_CME"])
ent("E12", "main", "D4", "BTC1H", "2016-01-01..2025-01-07", "FIT", R + "E12_tradeability.md A (BTC1H); "
    + X + "E12_tradeability/e12lib.py:185-190", ["STUDY_BTC1H"])
ent("E12", "R10", "D1/D2/D3/D4", "r10/*.py, r10_pine.sh (M22 sketch on data-lab NQ 1h/5m)", "same files; data-lab CME "
    "ends 2026-04-15", "DESC", R + "E12_tradeability.md R10; " + X + "E12_tradeability/r10/r10_indep_nql.py:6-9, "
    "r10_pine.sh:5-6", ["NQL_RAW", "LAB", "STUDY_CME", "STUDY_BTC1H", "DERIVED"])

ent("E12", "R10", "D4", "r10c_pine_symbols.sh: PineTS before/after runs of the M22 sketch on data-lab BTC 1h",
    "last 1,500 bars of BTC_1h (about 2026-10 -> 2026-11-29)", "DESC",
    X + "E12_tradeability/r10/r10c_pine_symbols.sh:1-3,13-14 (--bars 1500; code-fix conformance)", ["LAB", "DERIVED"],
    "checks that a code fix changes symbol-class handling; no value chosen on outcomes.")
ent("E12", "main", "D9", "per-position records: hypothetical long and short structural-stop positions crossing a daily "
    "halt, a weekend/holiday or an RTH-only overnight (T4b)", "built from E12's NQL (2023-25) and CME (2025-26) 1h/5m "
    "windows", "FIT", R + "E12_tradeability.md B T4b (line 758), break-cost table P_thr/E[excess] (lines 988-1001: "
    "defaults P_thr = 2% / 15% / 33% chosen from these records)", ["DERIVED"],
    "the break-cost defaults were set on exactly these records.")

# ---- E13 stress suite (D8)
ent("E13", "main", "D8", "S01-S50: synthetic + real segments (study CME 1h/1m/5m, BTC 1h)", "real segments inside "
    "2025-03-21..2026-04-15 (CME) and <= 2025-01-07 (BTC)", "DESC",
    "apex/validation/stress/make_stress.py:18,277-313 (study data folder), segment windows at lines 499-948",
    ["STUDY_CME", "STUDY_BTC1H", "LAB", "DERIVED"], "a test suite: v2 baseline runs only; nothing fitted.")

# ---- E14 Pine prototypes
ent("E14", "main", "D1", "NQ 1h (study vendor file)", "2025-03-21..2026-04-15 (6,271 bars)", "DESC",
    R + "E14_pine_prototypes.md (Data: 'CME NQ 1h, study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv')",
    ["STUDY_CME", "LAB", "DERIVED"], "platform mechanics and Python parity; no market parameter fitted.")
ent("E14", "main", "D4", "BTC 1h study file (p6_test.mjs, prototype P6 smoke)", "2016-01-01..2025-01-07 (file end)", "DESC",
    X + "E14_pine_prototypes/p6_test.mjs", ["STUDY_BTC1H"])

# ---- E15 ML models
ent("E15", "main", "D1/D2/D3/D4", "NQL 1h/5m; ES YM RTY CL 1h; NQ ES YM RTY 5m; BTC 1h",
    "study files: NQL 2022-12..2025-12; CME 1h 2025-03-21..2026-04-15; 5m 2026-01-20..04-15; BTC 1h 2016-01-01..2025-01-07",
    "FIT", R + "E15_ml_models.md data table (lines 92-95), D3.3 (fresh data = CME after 2026-04-15, BTC after "
    "2025-01-07); " + X + "E15_ml_models/e15data.py:70-160", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])
ent("E15", "R10", "D1/D2/D3/D4", "r10/*.py (chain re-runs, Panama check, prefix, independent)", "same files", "DESC",
    R + "E15_ml_models.md R10.2; " + X + "E15_ml_models/r10/", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- E16 setups
ent("E16", "main", "D1/D2/D3/D4", "5m/15m ES NQ YM RTY CL; 1h ES YM RTY CL; NQL; BTC 1h", "CME 1min 2026-01-20..04-15; "
    "1h 2025-03-21..2026-04-15; BTC 1h 2016-01-01..2025-01-07", "FIT",
    R + "E16_setups.md data table (lines 39-43); " + X + "E16_setups/e16data.py:100-170", ["STUDY_CME", "NQL_RAW",
                                                                                         "STUDY_BTC1H"],
    "setup definitions, BALANCED confirmation A.6, matched random-entry design.")
ent("E16", "R10", "D1/D2/D3/D4", "r10/*.py and R10_E16_setups/*.py", "same files (R10_E16 reads NQL raw and "
    "classic_tools/btc_1h.csv)", "DESC", X + "R10_E16_setups/r10_independent.py:19-47, E16_setups/r10/r10_gc_coverage.py:17",
    ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- E17 horizons and targets
ent("E17", "main", "D1/D2/D3/D4", "1m ES NQ YM RTY; 5m/15m; 1h NQL ES YM RTY CL BTC (via E15 e15data)",
    "CME 1m 2026-01-20..04-15; NQL 2022-12..2025-12; CME 1h 2025-03-21..2026-04-15; BTC 1h 2016-01..2025-01-07; "
    "DEV 70% / TEST 30% (Part A)", "FIT", R + "E17_horizons_targets.md data table (lines 45-48), Part A; "
    + X + "E17_horizons_targets/e17data.py:17,61,92", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"],
    "Auto H, O7 fill rules, I1-I4 reason codes.")
ent("E17", "R10", "D1/D2/D3/D4", "r10/*.py (claims, independent, look-ahead)", "same files", "DESC",
    R + "E17_horizons_targets.md R10; " + X + "E17_horizons_targets/r10/", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- supplementary scope (not E1-E17, read because they shaped the design or will run in Phase 6)
K = "apex/validation/python/kb/"
ent("KB", "main", "D1/D2/D3/D4/D6", "K1 econometrics, K2 information theory (study cache via kbdata/itlib)",
    "CME 1h 2025-03-21..2026-04-15, 5m 2026-01-20..04-15, NQL, BTC 1h 2016-01-01..2025-01-07 (classic_tools file end)",
    "FIT", K + "K1_econometrics_ts/PREREG.md:9-13; K1_econometrics_ts/kbdata.py:11,15,35; K2_information_theory/PREREG.md:22-24",
    ["STUDY_CME", "STUDY_BTC1H", "NQL_RAW", "STUDY_SMT", "DERIVED", "BIAS_DATA", "LAB"],
    "pre-registered IS/OOS tests (GARCH, AR, entropy); atlas evidence for volatility and feature choices.")
ent("KB", "K3", "D3/D1/D4", "K3 ML: NQL 1h/5m, ES 1h, CL 1h, BTC 1h from the data lab",
    "BTC 1h 2017-01-01 -> end of file (2026-11-29), no end bound; NQL 2022-12-26 -> 2025-12-12", "FIT",
    K + "K3_machine_learning/PREREG.md:40-42 ('BTC 1h (2017-01-01 -> end of file)'), k3lib.py:22,28-30 "
    "(apexdata.load(..., start=s['start']) with no end)", ["LAB", "DERIVED"],
    "GBM / logistic research models are trained and scored by time on these rows ('nothing tuned' for APEX). Counted as "
    "FIT because the K3 verdicts (leakage, no ML edge) back architecture choices and the rows include BTC after 2025-01-07.")
ent("KB", "K4-T1/T2", "D1/D2/D4/D7", "K4 T1 scale atlas (every futures root with a 1m file + BTC) and T2 normalisers "
    "(NQL, BTC, ES, NQ, SI, CL 1h; EURUSD_D, SPX, GOOG 1D)",
    "T1: 2026-01-20 -> 2026-04-15 23:59 for every root and BTC (all TFs); T2: BTC 1h 2016-01-01 -> 2026-11-29 (no end), "
    "P2.2 1h 2025-12-01 -> 2026-04-15; MES_SK/MNQ_SK/MGC_SK/SIL_SK and NQL removed by explicit filters", "DECIDE",
    K + "K4_asset_classes/t1_scale_atlas.py:10,13-15,25 (W0/W1; SK ids excluded), t2_normalisers.py:41-48 (BTC start "
    "2016-01-01, no end), 66-73 (SK excluded); EVIDENCE_LEDGER row 6 and FEATURE_REGISTRY NRM-02 cite 'KB 23 "
    "K4-T1/T2' for the CORE ATR unit", ["LAB", "DERIVED"],
    "the ATR-unit decision (ledger row 6, CORE) rests on these windows: every D7 root and BTC after 2025-01-07 are FITTED.")
ent("KB", "K4-T7", "D4/D7", "K4 T7 volume quality (log volume vs log range per root; BTC by year)",
    "CME roots 2026-01-20 -> 2026-04-15; BTC 1m/5m 2014-01-01 -> 2026-11-29 (no end)", "DECIDE",
    K + "K4_asset_classes/t7_volume_quality.py:51,56; FEATURE_REGISTRY RG-5 and VLM rows cite 'KB 23 K4-T7'",
    ["LAB", "DERIVED"], "supports the volume trust-gate wording (readouts only).")
ent("KB", "K4", "D1/D2/D3/D4/D6/D7", "K4 T3/T3b volatility clock, T4 gaps, T5 carry, T6 tails, T8 funding, T9-T12, "
    "T13 BTC 'CME gap', T14 seasonal ATR, T15/T16 venues, T17-T22 (pre-registered)",
    "BTC: T3/T3b 2026-01-20 -> 04-15 (and T3 BTC 5m 2016-01-01 -> 2026-11-29); T4 1m 2026-02-15 -> 04-01; T6 1h "
    "2016-01-01 -> 2026-11-29; T8 1h 2019-08-01 -> 2026-11-29; T13 1m weekends 2018-01-05 -> 2026-05-22; T14 calibration "
    "2016-2019, OOS 2020-01-01 -> 2026-11-29; T15/T16 BTC 1D/1h and BTCUSD_CB_D whole; T19-T22 BTC 1m 2014-01-01 -> "
    "2026-11-29; CME roots 2026-01-20 -> 04-15 and 1h vendor 2025-03-21 -> 2026-04-15", "FIT",
    K + "K4_asset_classes/PREREG.md, PREREG2.md:34-60, PREREG3.md; t3_vol_clock.py:29-32,81, t3b_robust_clock.py:18-19, "
    "t4_gaps.py:45, t6_tails_limits.py:9-13, t8_funding.py:28, t13_cme_gap_btc.py:14, t14_seasonal_atr.py:54,82, "
    "t15_t16_crypto_venues.py:11-12,41, t19_t22_addendum3.py:158", ["LAB", "DERIVED", "BIAS_DATA"],
    "pre-registered verdicts that feed the KB 23/27 atlas chapters (volatility clock, normaliser calibration k). Not every "
    "verdict was traced to an ARCH row, so the conservative class is FIT.")
ent("KB", "K4-desc", "D1/D2/D4/D7", "K4 T1b annualised vol, T22 weekend activity, T23 descriptive audit, T24 WASDE "
    "(descriptive by PREREG)", "T1b 2026-01-20 -> 04-15 (BTC included, SK excluded); T23 BTC 1m 2012-01-01 -> 2026-11-29",
    "DESC", K + "K4_asset_classes/t1b_annvol.py:1-10 (SK excluded at line 8), t23_descriptive_audit.py:61, PREREG3.md:44",
    ["LAB", "DERIVED"])
ent("KB", "K5", "D2/D3/D4/D7", "K5 macro news: S1 NQL 1m, S2 CME 1m (ES NQ YM RTY CL GC SI HG ...), S3 BTC 1m, S4 1h incl. BTC",
    "S3 BTC 1m 2023-01-01 -> 2025-12-11; S4 1h 2025-03-21 -> 2026-04-15 (BTC included); S2 2026-01-20 -> 04-15", "FIT",
    K + "K5_macro_news/PREREG.md:16-19,49,68-71,94; k5lib.py:16-19", ["LAB", "DERIVED"],
    "class defaults (post-event exclusion and pre-event windows) are chosen on S1/S2; BTC enters the cross-asset "
    "descriptives and the correlation tests (t4_corr). Not separable by script output, so the conservative class is FIT.")
ent("KB", "K6", "D1/D2/D4/D5", "K6 exchange discovery (PREREG written 2026-12-04 09:27 UTC, after the plan freeze; "
    "running during this audit): MES_SK, MNQ_SK 1m whole; BTC 1m for the MBT window",
    "MES_SK 2026-03-15 -> 2026-05-04 and MNQ_SK 2026-03-04 -> 2026-05-01 (clean=True; the PD-T1 replication is 'a "
    "different time window', i.e. the post-2026-04-15 tail is used); BTC 2026-02-20 -> 2026-03-29", "DECIDE",
    K + "K6_exchange_discovery/PREREG.md:18-21,135-138; RESULTS.md:54-65,76,81; em_tests.py:186; pd_t1_leadlag.py:11,"
    "103; k6common.py:27-29", ["LAB", "DERIVED"],
    "pre-registered verdicts (lead-lag, EM-T1) computed on D5. Their downstream use is not yet decided, so they count as "
    "touching D5 with a possible decision (conservative).")
ent("KB", "K7", "D1/D3/D4", "K7 risk maths (PREREG written 2026-12-04 09:33 UTC, after the plan freeze; running during "
    "this audit): NQL, NQ, ES, CL 1h; BTC 1h and 1D; SPX, IXIC 1D",
    "BTC 1h 2015-01-01 -> 2026-11-29 (t1_hwr), BTC 1D 2015-01-01 -> 2026-11-29 (t3_var, t4_sharpe, t5_corr)", "FIT",
    K + "K7_risk_math/PREREG.md:34-35,98; t1_hwr.py:29,65; t3_var.py:23,91; t4_sharpe.py:126-135; t5_corr.py:77-78",
    ["LAB", "DERIVED"], "R-unit, VaR and Sharpe checks whose use in the risk displays is open; conservative class FIT.")
ent("OT", "main", "D1/D2/D4", "PineTS harness (OFFLINE_TOOLCHAIN T1-T10) on data-lab NQ 1h, ES 5m, GC 1h, BTC 1h",
    "per command line; BTC 1h --bars N takes the last N bars (to 2026-11-29)", "DESC",
    "apex/research/OFFLINE_TOOLCHAIN.md; apex/validation/pine/README.md", ["LAB", "DERIVED"],
    "harness controls and v2 baselines; nothing fitted.")
ent("P5", "main", "D1/D2/D4", "Phase 5 step gate G4/G5 (run_pinets on NQ 1h full, ES 5m and BTC 1h --bars 8000)",
    "BTC 1h last 8,000 bars (about 2026-01..2026-11-29)", "DESC",
    "apex/APEX_TESTS/phase5/step_gate.sh:23-26,108-110,128-151 (conformance smoke: non-na coverage, prefix identity)",
    ["LAB", "DERIVED"], "build gates; no parameter is chosen on outcomes (BUILD_PLAN). Phase 5 is still running.")
ent("LIB", "main", "D1-D7", "apexdata.py build/catalog/QC; apexstats tests", "every data-lab file", "DESC",
    "apex/research/DATA_CATALOG.md; apex/validation/python/apexdata.py", ["LAB", "STUDY_CME", "NQL_RAW", "DERIVED",
                                                                         "BIAS_DATA", "STUDY_SMT"],
    "data QC and cross-checks (incl. BTC vs BTCUSD_CB_D lag correlation): descriptive.")
ent("E14", "main", "D1", "research/prototypes P1-P6 (Pine)", "run by E14 on NQ 1h", "DESC",
    R + "E14_pine_prototypes.md", ["LAB", "DERIVED"])
ent("MATH", "main", "-", "math references and RT_math simulators", "synthetic only", "DESC",
    "apex/APEX_TESTS/math/", ["LAB", "DERIVED"])


# ================================================================================================ windows per dataset
# The dataset windows of VALIDATION_PLAN 2.1, split at the candidate-fresh boundaries.
WINDOWS = [
    ("D1", "CME 1h ES NQ YM RTY GC CL (+MES MNQ)", "2025-03-21 -> 2026-04-15"),
    ("D2", "CME 1m/5m/15m same roots", "2026-01-20 -> 2026-04-15"),
    ("D3", "NQL 1m -> 5m/15m/1h", "2022-12-26 -> 2025-12-11"),
    ("D4a", "BTC Bitstamp 1h/5m", "2017-01-01 -> 2025-01-07 00:00"),
    ("D4b", "BTC (any venue)", "2025-01-07 00:00 -> 2026-11-29"),
    ("D5", "MES_SK, MNQ_SK 1m", "2026-04-15 -> 2026-05-01/04"),
    ("D6", "EURUSD 15m / 1h", "2017-04 -> 2018-02; 2022-10 -> 2023-10"),
    ("D7", "49 further CME roots, 1m", "2026-01/03 -> 2026-04-15"),
    ("D8", "E13 stress suite S01-S50", "synthetic + real segments"),
    ("D9", "E12 per-position records", "E12 outputs"),
    ("D10", "E1 cone datasets", "E1 inputs"),
]


def classify():
    """Window -> (class, entries). FIT/DECIDE anywhere => FITTED; only DESC => DESCRIPTIVE-ONLY; none => FRESH."""
    by = defaultdict(list)
    for e in E:
        for d in re.split(r"[/,]", e["ds"]):
            d = d.strip()
            if d == "D4":
                # split D4 by the 2025-01-07 boundary using the stated window
                late = bool(re.search(r"2026|2025-(0[2-9]|1[0-2])|2025-01-(0[8-9]|[1-3]\d)|2025-11|to 2026|-> 2026|\.\.2026|"
                                      r"test 2025|into 2025", e["win"]))
                early = bool(re.search(r"20(1[0-9]|2[0-4])|2025-01-07", e["win"])) or not late
                if early:
                    by["D4a"].append(e)
                if late:
                    by["D4b"].append(e)
            elif d == "D1-D7":
                for k in ("D1", "D2", "D3", "D4a", "D4b", "D5", "D6", "D7"):
                    by[k].append(dict(e, use="DESC"))
            elif d in {"D1", "D2", "D3", "D5", "D6", "D7", "D8", "D9", "D10"}:
                by[d].append(e)
    out = {}
    for w, _, _ in WINDOWS:
        es = by.get(w, [])
        if any(x["use"] in ("FIT", "DECIDE") for x in es):
            c = "FITTED"
        elif es:
            c = "DESCRIPTIVE-ONLY"
        else:
            c = "FRESH"
        out[w] = (c, es)
    return out


# ================================================================================================ cross-check
def coverage(recs):
    """Every (experiment, source) pair seen by the scan must be covered by a curated entry of that experiment."""
    cov = defaultdict(set)
    for e in E:
        for s in e["src"]:
            cov[(e["exp"], e["pass_"])].add(s)
            cov[(e["exp"], "*")].add(s)
    unc = []
    for p, r in recs.items():
        exp = r["experiment"].split(":")[0]
        for s in r["reach"]:
            if s == "DERIVED" or s in cov[(exp, r["pass_"])] or s in cov[(exp, "*")]:
                continue
            unc.append((r["rel"], exp, r["pass_"], s))
    return unc


def fresh_readers(recs):
    """Files whose closure reaches a candidate-fresh source (a file, or a data-lab id with post-cutoff data)."""
    out = []
    for p, r in recs.items():
        why = [s for s in r["reach"] if s in CANDIDATE_FRESH]
        ids = [i for i in r["reach_ids"] if i in LAB_FRESH_IDS]
        dyn = "*" in r["reach_ids"]
        if why or (("LAB" in r["reach"]) and (ids or dyn)):
            out.append(dict(file=r["rel"], experiment=r["experiment"], pass_=r["pass_"], kind=r["kind"],
                            sources=why, lab_ids=ids, dynamic=dyn,
                            date_filters=[f"{a}:{c[:90]}" for a, _, c in r.get("date_filters", [])][:6]))
    return out


# ================================================================================================ outputs
def md_table(rows, head):
    s = "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
    for r in rows:
        s += "| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in r) + " |\n"
    return s


def auto_blocks(recs, sweep):
    cls = classify()
    blocks = {}
    # per-dataset tables
    parts = []
    for w, name, span in WINDOWS:
        c, es = cls[w]
        parts.append(f"#### {w} · {name} · {span} → **{c}**\n")
        if es:
            rows = [(x["exp"], x["pass_"], x["inst"], x["win"], x["use"], x["ev"], x["note"]) for x in es]
            parts.append(md_table(rows, ["exp", "pass", "series", "window read", "use", "evidence", "note"]))
        else:
            parts.append("_No pass read this window._\n")
    blocks["DATASET_TABLES"] = "\n".join(parts)
    # fresh list
    fr = [(w, name, span, cls[w][0]) for w, name, span in WINDOWS]
    blocks["CLASS_SUMMARY"] = md_table(fr, ["window", "data", "span", "class"])
    # candidate-fresh readers from the scan
    rows = []
    for f in sorted(fresh_readers(recs), key=lambda x: x["file"]):
        rows.append((f["file"], f["experiment"], f["pass_"], f["kind"], ", ".join(f["sources"]) or "-",
                     ", ".join(f["lab_ids"]) + (" (+ dynamic id)" if f["dynamic"] else ""),
                     "; ".join(f["date_filters"]) or "none found"))
    blocks["FRESH_READERS"] = md_table(rows, ["file", "exp", "pass", "kind", "candidate-fresh files", "data-lab ids "
                                              "with post-cutoff data (closure)", "date filters (file:line)"])
    # uncovered
    unc = coverage(recs)
    blocks["UNCOVERED"] = (md_table(unc, ["file", "exp", "pass", "source"]) if unc else
                           "None: every (experiment, source) pair found by the scan is covered by a curated entry.\n")
    # scan stats
    n = defaultdict(int)
    for r in recs.values():
        n[r["scope"]] += 1
    st = [(k, v) for k, v in sorted(n.items())]
    if sweep:
        st.append(("scratchpad sweep (token only)", f"{sweep['files_scanned']} files, {len(sweep['hits'])} hits"))
    blocks["SCAN_STATS"] = md_table(st, ["scope", "files"])
    if sweep:
        hh = sorted({(h[0], h[1], h[2][:110]) for h in sweep["hits"]})
        blocks["SWEEP"] = md_table(hh[:200], ["scratchpad file", "line", "text"]) + (
            f"\n({len(hh)} hits; first 200 shown.)\n" if len(hh) > 200 else "")
    else:
        blocks["SWEEP"] = "_Sweep not run (pass --scratchpad DIR)._\n"
    return blocks


def write_inventory(recs, path):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "scope", "experiment", "pass", "kind", "lines", "sha256_12", "direct_sources",
                    "reach_sources", "reach_lab_ids", "imports_resolved", "date_literals", "date_filters"])
        for p in sorted(recs):
            r = recs[p]
            dl = sorted({d for _, d, _ in r.get("dates", [])})
            dfl = [f"{a}:{b}:{c[:70]}" for a, b, c in r.get("date_filters", [])]
            w.writerow([r["rel"], r["scope"], r["experiment"], r["pass_"], r["kind"], r["lines"], r["sha256"][:12],
                        ";".join(r["direct"]), ";".join(r["reach"]), ";".join(r["reach_ids"]),
                        ";".join(os.path.relpath(q, APEX) for _, q in r["deps"])[:400],
                        ";".join(dl)[:300], " | ".join(dfl)[:600]])


def update_md(path, blocks):
    with open(path) as fh:
        txt = fh.read()
    for k, v in blocks.items():
        rx = re.compile(r"(<!-- BEGIN AUTO:%s -->\n).*?(<!-- END AUTO:%s -->)" % (k, k), re.S)
        if rx.search(txt):
            txt = rx.sub(lambda m: m.group(1) + v.rstrip("\n") + "\n" + m.group(2), txt)
    with open(path, "w") as fh:
        fh.write(txt)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "scan"
    sp = None
    if "--scratchpad" in argv:
        sp = argv[argv.index("--scratchpad") + 1]
    elif cmd == "report" and os.path.isdir(SP_DEFAULT):
        sp = SP_DEFAULT
    recs, sweep = scan(sp)
    outd = os.path.join(HERE, "out")
    os.makedirs(outd, exist_ok=True)
    dump = {p: {k: v for k, v in r.items() if k not in ("strings",)} for p, r in recs.items()}
    with open(os.path.join(outd, "data_touch_scan.json"), "w") as fh:
        json.dump(dict(generated_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                       files=dump, sweep=sweep, entries=E,
                       classes={k: v[0] for k, v in classify().items()}), fh, indent=1, default=str)
    unc = coverage(recs)
    fr = fresh_readers(recs)
    cls = classify()
    print(f"scanned {len(recs)} files; candidate-fresh readers {len(fr)}; uncovered pairs {len(unc)}")
    for w, name, span in WINDOWS:
        print(f"  {w:4s} {cls[w][0]:17s} {name} ({span})")
    if cmd == "report":
        write_inventory(recs, os.path.join(HERE, "data_touch_inventory.csv"))
        md = os.path.join(HERE, "DATA_TOUCH.md")
        if os.path.exists(md):
            update_md(md, auto_blocks(recs, sweep))
    bad = [u for u in unc if u[3] in CANDIDATE_FRESH or u[3] == "LAB"]
    if cmd == "check" or cmd == "report":
        for u in unc:
            print("UNCOVERED", *u)
        if bad:
            print(f"FAIL: {len(bad)} uncovered reads of a candidate-fresh or data-lab source")
            return 1
    if cmd == "scan":
        for f in fr:
            print("FRESH-SOURCE", f["file"], f["sources"], f["lab_ids"], "dyn" if f["dynamic"] else "", f["date_filters"][:2])
        for u in unc:
            print("UNCOVERED", *u)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
