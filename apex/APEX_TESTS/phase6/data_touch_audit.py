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
    # CR-5 (2026-12-17): the knowledge-base check scripts (agents/checks LD1-LD3, MS1, QM1-QM4, RA*, ...; the
    # per-folder checks/) read the data lab through apexdata.py; added after the 2026-12-04 audit.
    ("supp:kbdoc", "APEX_KNOWLEDGE_BASE", True),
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
    if parts[:1] == ["APEX_KNOWLEDGE_BASE"]:
        return "KBDOC"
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
        starts = [(p, ENTRY), (p, MAIN)]
        if rec["kind"] == "test" and p.endswith(".py"):
            # unittest/pytest call every top-level test class and function by reflection, so nothing in the module
            # references them: count the whole module as run (verifier fix; test_ref_s4_htf_levels.py reads BTC_1h
            # inside a TestCase and was missed)
            starts.append((p, ALL))
        reach = set().union(*[src.get(k, set()) for k in starts])
        defines = src[(p, ALL)]
        rec["reach"] = sorted(x for x in reach if not x.startswith("ID:"))
        rec["reach_ids"] = sorted(x[3:] for x in reach if x.startswith("ID:"))
        rec["defines"] = sorted(x for x in defines if not x.startswith("ID:"))
        rec["direct"] = sorted(x for x in direct[(p, ENTRY)] | set().union(*[direct[(p, n)] for n in models[p]["nodes"]])
                               if not x.startswith("ID:"))
        rec["dynamic"] = dyn_any[p]
        # provenance: which files contribute each reached source (first hop files)
        prov = defaultdict(set)
        for (q, n) in set().union(*[_reach_nodes(graph, k) for k in starts]):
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



# ================================================================================================ windows
# Window tags. D1-D10 are the VALIDATION_PLAN 2.1 datasets. D4 is split at the boundary named in 2.2 (D4a ends
# 2025-01-07 00:00 UTC, where the BTC study file used by E1-E9, E12 and E14-E17 ends; D4b is everything after). D5 is
# the plan's tail of MES_SK/MNQ_SK after the CME data-lab end (2026-04-15 23:29 UTC). D8 is split into the synthetic
# scenarios (D8s) and the real segments cut from D1/D2/D4a (D8r). X-* are post-cut-off windows outside D1-D10 that the
# audit found in the data lab, its raw folder or the PineTS fixtures.
WINDOWS = [  # (tag, plan id, data, span)
    ("D1", "D1", "CME 1h ES NQ YM RTY GC CL (+ MES MNQ)", "2025-03-21 -> 2026-04-15 (CL from 2025-06-01)"),
    ("D2", "D2", "CME 1m/5m/15m, same roots", "2026-01-20 -> 2026-04-15 (GC 1m to 2026-03-26)"),
    ("D3", "D3", "NQL 1m -> 5m/15m/1h", "2022-12-26 -> 2025-12-12"),
    ("D4a", "D4", "BTC Bitstamp 1m/5m/1h up to the E2/E3/E17 cut", "2017-01-01 -> 2025-01-07 00:00 UTC"),
    ("D4b", "D4", "BTC Bitstamp after the cut (the plan's candidate fresh BTC window)", "2025-01-07 00:00 -> 2026-11-29 UTC"),
    ("D5", "D5", "MES_SK and MNQ_SK 1m, tail after the CME data-lab end",
     "2026-04-15 23:30 UTC -> 2026-05-04 00:45 (MES_SK) / 2026-05-01 20:59 (MNQ_SK)"),
    ("D6", "D6", "EURUSD 15m (EURUSD_15M) and 1h (EURUSD_1H)", "2022-10-09 -> 2023-10-02; 2017-04-18 -> 2018-02-07"),
    ("D7", "D7", "49 further CME roots, 1m (data lab)", "per root, earliest 2025-08 (1h) / 2026-01-20 (1m) -> 2026-04-15"),
    ("D8s", "D8", "E13 stress suite: synthetic scenarios", "generated (make_stress.py)"),
    ("D8r", "D8", "E13 stress suite: real segments", "NQ/ES/CL/GC 2025-03-21 -> 2026-04-04 (study files); BTC study file, "
     "last 3,000 bars to 2025-01-07"),
    ("D9", "D9", "E12 per-position records (gap, halt, event)", "E12 outputs built from NQL 2023-25 and CME 2025-26"),
    ("D10", "D10", "E1 cone datasets", "E1 inputs: CME 1h/5m, BTC 1h to 2025-01-07 (+ NQL per the plan)"),
]
OTHER = [  # (tag, data, span)
    ("X-MGC", "MGC_SK 1m tail (micro gold, s-k-28; a different contract month from the lab MGC)",
     "2026-04-15 23:30 -> 2026-05-01 20:59 UTC"),
    ("X-SIL", "SIL_SK 1m tail (micro silver, s-k-28; a different contract month from the lab SIL; 5.5% off-contract "
              "prints, DATA_CATALOG)", "2026-04-15 23:30 -> 2026-05-01 20:59 UTC (file starts 2026-04-12)"),
    ("X-ESNQ", "s-k-28 raw ES/NQ 2m and 5m files, not built into the lab (DATA_CATALOG 'not used')",
     "2026-04-15 23:30 -> 2026-04-28 23:35"),
    ("X-BTCV", "BTC on other venues after 2025-01-07: Binance BTCUSDC 1h/4h/1d and BTCUSDT 1d (PineTS fixtures), "
               "Coinbase BTCUSD_CB_D 1D (data lab)", "to 2025-11-20 (Binance 1h), 2026-06-25 (BTCUSDT 1d), "
                                                    "2026-05-20 (Coinbase 1D)"),
    ("X-IDX", "SPX 1D and VIX 1D after the CME data-lab end (index dailies; no APEX chart timeframe)",
     "2026-04-16 -> 2026-11-25 (SPX) / 2026-10-30 (VIX)"),
]
# Same market and time window as another window (docstring): the class is the stricter of the two.
EQUIV = {"D8r": ["D1", "D2", "D4a"], "X-ESNQ": ["D5"], "X-BTCV": ["D4b"]}
TAGS = [w[0] for w in WINDOWS] + [w[0] for w in OTHER]

# ================================================================================================ curated evidence
# One entry per (experiment pass, set of windows). use: FIT / DECIDE / DESC (module docstring).
# ds: window tags joined by "/". win: the rows read, as the report states them or, where the script applies no date
# filter, the file span. ev: report sections and code lines (file:line). src: the scan source families the entry
# covers (cross-check a).
E = []


def ent(exp, pas, ds, inst, win, use, ev, src, note=""):
    E.append(dict(exp=exp, pass_=pas, ds=ds, inst=inst, win=win, use=use, ev=ev, src=src, note=note))


R = "apex/research/experiments/"
X = "apex/validation/python/experiments/"
K = "apex/validation/python/kb/"
STUDY = ("study cache: CME files end 2026-04-15 23:30 UTC at the latest, classic_tools/btc_1h.csv ends 2025-01-07 "
         "00:00 UTC, NQL ends 2025-12-11 (first/last rows read for this audit)")

# ---- E1 forecast paths
ent("E1", "main", "D1", "NQ ES YM RTY 1h; CL 1h", "2025-03-21..2026-04-15 (CL 2025-06-01..); walk-forward dev = first "
    "half, holdout 2025-11-12..2026-04-15 (CL 2026-01-08..)", "FIT",
    R + "E1_forecast_paths.md §1 (data), §2 (dev/holdout); " + X + "E1_forecast_paths/e1_run.py:19-21 (study paths)",
    ["STUDY_CME"], "band window W, scheme (U0/U3) and method verdicts; the holdout verdicts set the cone design.")
ent("E1", "main", "D2", "NQ ES YM RTY CL GC 5m (from 1min)", "2026-01-20..2026-04-15; holdout 2026-03-09..04-15 "
    "(GC 03-02..03-26)", "FIT", R + "E1_forecast_paths.md §1, holdout table; " + X + "E1_forecast_paths/e1_run.py:19-21",
    ["STUDY_CME"])
ent("E1", "main", "D4a", "BTC 1h (study file)", "2016-01-01..2025-01-07 00:00; holdout 2020-09-03..2025-01-07", "FIT",
    R + "E1_forecast_paths.md §1 ('BTC 1h: 2016-01-01 → 2025-01-07, 79,057 bars'); " + X +
    "E1_forecast_paths/e1_run.py:21 (classic_tools/btc_1h.csv)", ["STUDY_BTC1H"])
ent("E1", "main", "D10", "E1 cone datasets (CME 1h and 5m, BTC 1h; the plan adds NQL)", "the E1 windows above (+ NQL "
    "2022-12..2025-12, FITTED by E2-E17)", "FIT", R + "E1_forecast_paths.md §1-§2 (band window, scheme and interpolation "
    "verdicts on these series); VALIDATION_PLAN 2.1 D10", ["DERIVED"],
    "D10 is the union of windows the cone design (W, scheme, sqrt-k interpolation) was chosen on.")
ent("E1", "R10", "D1/D2/D4a", "same series (raw repair, independent re-implementation, look-ahead, MC)",
    "same study files; nothing beyond the main pass", "DESC",
    R + "E1_forecast_paths.md R10 sections; " + X + "E1_forecast_paths/e1_r10_*.py, e1_r10b_*.py, e1_r10d_*.py; "
    + X + "R10_E1_forecast_paths/r10_independent.py:22-30, r10_rollcheck.py", ["STUDY_CME", "STUDY_BTC1H", "DERIVED"],
    "R10 corrections changed E1 wording; every window they read is already FITTED by the main pass.")
ent("E1", "R10", "D2", "data-lab CME 5m re-run (e1_r10c_datalab)", "data-lab CME 5m files (end 2026-04-15)", "DESC",
    X + "E1_forecast_paths/e1_r10c_datalab.py:9-12 (only the CME 5m pool), 29 (SERIES), 35-37 (other series via the "
    "original study loader)", ["LAB", "DERIVED"], "no BTC data-lab file is loaded.")
ent("E1", "R10", "D4a/D4b", "data-lab BTC 1h file and BTC.qc.json (e1_r10c_dataqc QC comparison)",
    "whole file read (2012-01-01 -> 2026-11-29; pd.read_csv, no date filter); only the rows merged on E1 timestamps "
    "(<= 2025-01-07) enter a statistic", "DESC",
    X + "E1_forecast_paths/e1_r10c_dataqc.py:31-38 (dl_frame reads the file whole), 61-87 (BTC branch: counts on the E1 "
    "file; data-lab rows only through a left merge on E1 times; qc windows clipped to the E1 holdout)", ["LAB", "DERIVED"],
    "VALIDATION_PLAN 2.2 names e1_r10c_* as a possible reader of BTC after 2025-01-07: it reads the file (touched) but "
    "no post-cut row enters any number and nothing is fitted.")

# ---- E2 signals
ent("E2", "main", "D3", "NQL 5m/15m/1h", "2022-12-26..2025-12-11; DEV/TEST chronological", "FIT",
    R + "E2_signals.md (pre-registration, data); " + X + "E2_signals/e2data.py:18 (NQ1M), 63-75", ["NQL_RAW"])
ent("E2", "main", "D1", "ES YM RTY CL 1h (NQ 1h cross-check)", "2025-03-21..2026-04-15 (CL 2025-06-01..)", "FIT",
    X + "E2_signals/e2data.py:19, 118-139", ["STUDY_CME"])
ent("E2", "main", "D4a", "BTC 1h (study file)", "2016-01-01..2025-01-07 (VALIDATION_PLAN 2.2: 'E2 ... used BTC 1h only "
    "up to 2025-01-07')", "FIT", X + "E2_signals/e2data.py:20, 140-146", ["STUDY_BTC1H"])
ent("E2", "R10", "D1/D3/D4a", "same datasets", "same files", "DESC", X + "E2_signals/r10/*.py (loaders via e2data)",
    ["NQL_RAW", "STUDY_CME", "STUDY_BTC1H", "DERIVED"])

# ---- E3 DOL hypotheses
ent("E3", "main", "D1", "NQ ES YM RTY CL 1h", "2025-03-21..2026-04-15; IS/OOS by time", "FIT",
    R + "E3_dol_hypotheses.md A (data), B.7; " + X + "E3_dol_hypotheses/e3lib.py:9-16, 49-60", ["STUDY_CME"])
ent("E3", "main", "D2", "NQ ES YM RTY CL 5m", "2026-01-20..2026-04-15", "FIT", X + "E3_dol_hypotheses/e3lib.py:16, 69-80",
    ["STUDY_CME"])
ent("E3", "main", "D3", "NQL 5m", "2022-12-26..2025-12-11", "FIT", X + "E3_dol_hypotheses/e3lib.py:10, 16", ["NQL_RAW"])
ent("E3", "main", "D4a", "BTC 1h (study file)", "2016-01-01..2025-01-07", "FIT", X + "E3_dol_hypotheses/e3lib.py:11, 15",
    ["STUDY_BTC1H"], "the RESEARCH prior curve and the lvr term are fitted here (ARCH/MATH p_prior).")
ent("E3", "R10", "D1/D2/D3/D4a", "same datasets", "same files", "DESC", X + "E3_dol_hypotheses/r10/r10lib.py:11-14, 52-75",
    ["STUDY_CME", "STUDY_BTC1H", "NQL_RAW", "DERIVED"])

# ---- E4 regime and calibration
ent("E4", "main", "D1", "NQ ES YM RTY CL 1h", "2025-03-21..2026-04-15", "FIT",
    R + "E4_regime_calibration.md (data); " + X + "E4_regime_calibration/e4lib.py:12-14", ["STUDY_CME"],
    "Hys-B thresholds, OE50 settings, calibration gate constants.")
ent("E4", "main", "D2", "CME 5m (from 1min)", "2026-01-20..2026-04-15", "FIT", X + "E4_regime_calibration/e4lib.py:12-14",
    ["STUDY_CME"])
ent("E4", "main", "D4a", "BTC 1h (study file)", "2016-01-01..2025-01-07", "FIT", X + "E4_regime_calibration/e4lib.py:14",
    ["STUDY_BTC1H"])
ent("E4", "R10", "D1/D2/D4a", "same datasets (r10_*.py incl. r10_spot_btc)", "same files (BTC via e4lib.load_btc = study "
    "file)", "DESC", X + "E4_regime_calibration/r10_spot_btc.py:57, e4lib.py:14", ["STUDY_CME", "STUDY_BTC1H", "DERIVED"])

# ---- E5 stats library
ent("E5", "main", "D1", "NQ ES 1h (smoke)", "2025-03-21..2026-04-15", "DESC",
    R + "E5_statslib.md; " + X + "E5_statslib/smoke_real_data.py:12, 30-38", ["STUDY_CME"],
    "library smoke; explore_block_size.py chose a library default (block length), not an APEX parameter, on data "
    "already FITTED by E1-E4.")
ent("E5", "R10", "D1", "real-data checks", "study CME files", "DESC", X + "E5_statslib/r10/r10_realdata.py",
    ["STUDY_CME", "DERIVED"])

# ---- E6 sweep lifecycle
ent("E6", "main", "D1", "ES NQ YM RTY CL 1h", "2025-03-21..2026-04-15", "FIT",
    R + "E6_sweep_lifecycle.md (data); " + X + "E6_sweep_lifecycle/e6lib.py:19-30", ["STUDY_CME"],
    "lifecycle parameters K, N, M, ejection.")
ent("E6", "main", "D2", "CME 1min -> 5m/15m", "2026-01-20..2026-04-15", "FIT", X + "E6_sweep_lifecycle/e6lib.py:96-110",
    ["STUDY_CME", "STUDY_SMT"])
ent("E6", "main", "D3", "NQL", "2022-12-26..2025-12-11", "FIT", X + "E6_sweep_lifecycle/e6lib.py:23", ["NQL_RAW"])
ent("E6", "main", "D4a", "BTC 1h (study file)", "2016-01-01..2025-01-07", "FIT", X + "E6_sweep_lifecycle/e6lib.py:24",
    ["STUDY_BTC1H"])
ent("E6", "main", "D7", "6E 6B (smt_data)", "2026-03-08..2026-04-15", "FIT", X + "E6_sweep_lifecycle/e6lib.py:22, 105",
    ["STUDY_SMT"])
ent("E6", "R10", "D1/D2/D3/D4a/D7", "same datasets (r10_*.py, verify_*.py, unc.py)", "same files", "DESC",
    X + "E6_sweep_lifecycle/r10_independent.py:10-33, r10_dst.py:22-51",
    ["STUDY_CME", "STUDY_SMT", "STUDY_BTC1H", "NQL_RAW", "DERIVED"])

# ---- E7 structure rules
ent("E7", "main", "D1/D2/D3/D4a", "E7 datasets via E2/E3-style loaders", "study files (" + STUDY + ")", "FIT",
    R + "E7_structure_rules.md (data); " + X + "E7_structure_rules/e7lib.py",
    ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"], "pivot p, close rule, structure states.")
ent("E7", "R10", "D1/D2/D3/D4a", "same datasets", "same files", "DESC", X + "E7_structure_rules/r10_*.py",
    ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- E8 session and time
ent("E8", "main", "D2", "CME 1m ES NQ YM RTY CL GC", "2026-01-20..2026-04-15", "FIT",
    R + "E8_session_time.md A.1; " + X + "E8_session_time/e8data.py:33-35, 131-151", ["STUDY_CME", "STUDY_SMT"])
ent("E8", "main", "D1", "CME native 1h", "2025-03-21..2026-04-15", "FIT", X + "E8_session_time/e8data.py:195-210",
    ["STUDY_CME"])
ent("E8", "main", "D3", "NQL 1m", "2022-12-26..2025-12-11 (H3a per calendar year)", "FIT",
    R + "E8_session_time.md A.4; " + X + "E8_session_time/e8data.py:78", ["NQL_RAW"])
ent("E8", "main", "D7", "6E 6B 1m (smt_data)", "2026-03-08..2026-04-15", "FIT", X + "E8_session_time/e8data.py:35, 133",
    ["STUDY_SMT"])
ent("E8", "main", "D4a", "BTC 1h (study file via E15 e2data.BTC)", "2016-01-01..2025-01-07", "FIT",
    X + "E8_session_time/e8data.py:37 (BTC = E15.e2data.BTC), 196-201, 279", ["STUDY_BTC1H"],
    "hour-of-day and session profiles include BTC as the 24x7 class.")
ent("E8", "main", "D5/X-MGC", "EXT: MNQ (mnq_2026_1min.csv = MNQ_SK), MES (dl_e8 MES_1min.csv = MES_SK), MGC "
    "(dl_e8 MGC_1min.csv = MGC_SK) 1m", "files read whole (MNQ 2026-01-02..05-01, MES 2026-03-15..05-04, MGC "
    "2026-03-22..05-01). Minute clock and the logistic null (with symbol dummies) fitted on all EXT windows of all three "
    "symbols and all dates; the 'fresh holdout' statistic is computed on days >= 2026-04-16", "DECIDE",
    R + "E8_session_time.md A.1 (EXT row: 'Part 3 fresh holdout (days >= 2026-04-16)'), A.4 H3a, B.3 ('fresh holdout ... "
    "pooled +13.38 [+2.79, +23.98]'), summary item 3, R10.3 ('Its clock and logistic are fitted on that same data'); "
    + X + "E8_session_time/e8_p3_drive.py:22-23 (paths), 381-388 (z_insample(..., np.ones(len(xs), bool)) and resid on "
    "RX = all EXT rows), 390 (fresh = RX.date >= 2026-04-16); EVIDENCE_LEDGER row 126 and FEATURE_REGISTRY SES-05 quote "
    "'holdout +13.4 [+2.8, +24.0]'", ["MNQ_2026_RAW", "DLE8"],
    "The D5 verdict is the replication evidence for ledger row 126 (US cash-open volatility window, CONTEXT-ONLY) and the "
    "shipped display SES-05. The null was fitted on these rows. No marker, target, Draw Score, cost, cone or gate "
    "parameter was chosen on them.")
ent("E8", "main", "X-MGC", "MGC_1min whole (e8_p3_explore: GC repaired vs MGC returns)", "file read whole; the statistic "
    "uses the overlap with the lab GC 1m, which ends 2026-03-26", "DESC",
    X + "E8_session_time/e8_p3_explore.py:10, 174-181", ["DLE8"])
ent("E8", "R10", "D5/X-MGC", "EXT clock rebuilt from full days (r10_ext_clock.py)", "same EXT files and split", "DESC",
    R + "E8_session_time.md R10.2 ('changes the fresh-holdout cell from +13.38 ... to +13.59 ... No correction is "
    "needed'); " + X + "E8_session_time/r10/r10_ext_clock.py:8-9, 18, run_r10.sh:16", ["MNQ_2026_RAW", "DLE8", "DERIVED"])
ent("E8", "R10", "D1/D2/D3/D4a/D7", "same datasets", "same files", "DESC", X + "E8_session_time/r10/*.py",
    ["STUDY_CME", "STUDY_SMT", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- E9 momentum factors
ent("E9", "main", "D3", "NQL 5m/15m/1h", "2022-12-26..2025-12-11", "FIT", R + "E9_momentum_factors.md (data); "
    + X + "E9_momentum_factors/e9lib.py:26-47", ["NQL_RAW"])
ent("E9", "main", "D1/D2", "CME 1h and 5m", "2025-03-21..2026-04-15; 5m 2026-01-20..04-15", "FIT",
    X + "E9_momentum_factors/e9lib.py:28, 44, 224-240", ["STUDY_CME"])
ent("E9", "main", "D7", "6E 6B 5min (smt_data)", "2026-03-08..2026-04-15", "FIT", X + "E9_momentum_factors/e9lib.py:29, 224",
    ["STUDY_SMT"])
ent("E9", "main", "D4a", "BTC 1h/4h/1d (study file)", "2016-01-01..2025-01-07", "FIT",
    X + "E9_momentum_factors/e9lib.py:30, 208-214", ["STUDY_BTC1H"])
ent("E9", "main", "D2", "data-lab 1m QC flag sidecars of the CME roots (off-contract/stale mask only)", "flags of CME 1m "
    "files (to 2026-04-15)", "DESC", X + "E9_momentum_factors/e9lib.py:84-103, 233-238", ["LAB"])
ent("E9", "R10", "D1/D2/D3/D4a/D7", "same datasets (r10_verify.py)", "same files (BTC re-read from the study file)", "DESC",
    X + "E9_momentum_factors/r10_verify.py:150-152", ["NQL_RAW", "STUDY_CME", "STUDY_SMT", "STUDY_BTC1H", "LAB", "DERIVED"])

# ---- E10 volume and VWAP
ent("E10", "main", "D3", "N1 NQ 1min -> 5m/1h", "2022-12-26..2025-12-11; IS < 2024-07-01 <= OOS", "FIT",
    R + "E10_volume_vwap.md A1 (N1), F3; " + X + "E10_volume_vwap/e10lib.py:19, 46-52", ["NQL_RAW"])
ent("E10", "main", "D1/D2", "C1 CME 1min -> 5m, C2 CME 1h (ES NQ YM RTY CL; GC as control)", "2026-01-20..2026-04-15; "
    "2025-03-21..2026-04-15", "FIT", R + "E10_volume_vwap.md A1 (C1, C2); " + X + "E10_volume_vwap/e10lib.py:20, 54-64",
    ["STUDY_CME"])
ent("E10", "main", "D4a", "B1 BTC 1h (Bitstamp study file)", "2016-01-01..2025-01-07", "FIT", R + "E10_volume_vwap.md A1 (B1)",
    ["STUDY_BTC1H"])
ent("E10", "main", "D4a/D4b/X-BTCV", "B2 Binance BTCUSDC 1h (PineTS fixture) and data-lab Bitstamp BTC 1m/1h",
    "B2 2024-01-01..2025-11-20 whole; Q4b scores delta proxies on 2024-01-01..2025-11-20 against Binance taker delta; "
    "E3(ii) 'fit 2024, test 2025-01-01 -> 2025-11-20'; Bitstamp 1m intrabars over the same hours", "DECIDE",
    R + "E10_volume_vwap.md A1 (B2 row), E2/F2 (Q4b: 'The pre-stated rule ... is not met'), E3(ii)/F3 ('BTC 1h (2025 "
    "OOS)'), G1 (feed classes cite Q5b), G3; " + X + "E10_volume_vwap/e2_delta_truth.py:121-128, e3_range_volume.py:"
    "181-192, q4_delta_proxies.py:128-129, q5_volume_quality.py:69-72", ["BINANCE_FIX", "LAB"],
    "decides the candle-delta exclusion and the crypto PARTIAL volume class (display weights [P-E10]).")
ent("E10", "main", "D4a/D4b", "Bitstamp BTC 1h and 1m from the data lab as 'known-bad' volume series (E4b gating)",
    "whole files 2012-01-01..2026-11-29 (load_lab(..., clean=False), no start/end)", "DECIDE",
    R + "E10_volume_vwap.md E4(b), F4(b) ('Bitstamp 1m: 1,060 zero runs ... 99.94% flagged'), G1 (NO-VOLUME and "
    "ZERO-HEAVY rows cite E4b); " + X + "E10_volume_vwap/e4_gating.py:109-110", ["LAB"],
    "the volume-trust gate (NO-VOLUME / ZERO-HEAVY) was validated on zero-volume runs across the whole BTC files.")
ent("E10", "main", "D5", "MNQ_SK 1m read whole as the 'known-bad' zero-volume series (E4b)",
    "whole file 2026-01-02..2026-05-01 (load_lab('MNQ_SK', '1m', clean=False), no start/end). The pre-registered "
    "sensitivity statistic uses only bars inside zero-volume runs; MNQ_SK's 16,422 zero-volume bars are exactly its "
    "16,422 excluded synthetic bars (before 2026-03-05), so no tail row enters it. Tail rows enter only one printed "
    "readout ('flagged any outside runs'), which the report does not cite and the rule does not use", "DESC",
    R + "E10_volume_vwap.md E (D3 row), F4(b) ('MNQ_SK zero stretch (16,422 bars)'); " + X +
    "E10_volume_vwap/e4_gating.py:108, 112-123 (runs = zero_runs(v, 100); s and sens_ok over inrun only), 126 (outside-"
    "runs readout), 133-134 (rule); data_catalog.json MNQ_SK 1m "
    "flag_counts zero_vol 16,422 = excluded 16,422; apexdata.py:67 (F_ZERO_VOL = volume == 0); DATA_CATALOG MNQ_SK row",
    ["LAB"], "touched (read); the tail entered one uncited descriptive readout and no decision: DESC for D5.")
ent("E10", "main", "D6", "EURUSD 15m (MT5) and 1h broker files; EURUSD spot 1h (bias_data)",
    "EURUSD_15M 2022-10-09..2023-10-02 and EURUSD_1H 2017-04-18..2018-02-07, whole files", "DECIDE",
    R + "E10_volume_vwap.md A1 (F1), F4(b) ('False flags 0.000% on all 9 clean feeds'), G1; " + X +
    "E10_volume_vwap/e4_gating.py:98-99, e10lib.py:24, 106", ["LAB", "BIAS_DATA"],
    "clean-feed false-positive check of the volume gate; Q5 FX seasonality shape.")
ent("E10", "main", "D7", "21 data-lab CME roots (E5 instrument hold-out) + 6E 6B M6E M6B MBT MET (smt_data, T1)",
    "2026-01..2026-04-15 (6x 2026-03-08..; MBT/MET ..03-27)", "DECIDE",
    R + "E10_volume_vwap.md E5 (21 roots), F5 ('failed its hold-out'); " + X +
    "E10_volume_vwap/e5_fresh_instruments.py:40, e10lib.py:66-82", ["LAB", "STUDY_SMT"])
ent("E10", "main", "D1/D2", "data-lab GC 1h/1m (repair evidence), NQ 1m conventions", "files to 2026-04-15", "DESC",
    X + "E10_volume_vwap/e4_gating.py:46-49", ["LAB"])
ent("E10", "main", "X-BTCV", "Binance fixture QC summary (qc_data.py)", "fixture span (to 2025-11-20)", "DESC",
    X + "E10_volume_vwap/qc_data.py:67-73", ["BINANCE_FIX"])
ent("E10", "R10", "D1/D2/D3/D4a/D4b/D7/X-BTCV", "r10/*.py (independent Q1, bootstrap, data conventions, E5 checks, E5 "
    "clean base)", "same files; r10_data_conventions reads data-lab BTC 1h whole and the Binance fixture for a timestamp "
    "check", "DESC", R + "E10_volume_vwap.md R10 section; " + X + "E10_volume_vwap/r10/r10_data_conventions.py:46-52",
    ["LAB", "STUDY_CME", "NQL_RAW", "BINANCE_FIX", "DERIVED"])

# ---- E11 MTF and intermarket
ent("E11", "main", "D4a/D4b", "BTC 1h (DAY), BTC 5m (SCALP), BTC 1m/5m/1h vs NQL (C1 lead-lag, C4 correlation, "
    "C5 staleness), all from the data lab",
    "DAY 2019-01-01..2026-11-29, IS < 2023-09-30 <= OOS; SCALP 2023-01-01..2026-11-29, IS < 2025-05-06 <= OOS; C1/C4/C5 "
    "2022-12-26..2025-12-13 (C5 1m: 2024)", "FIT",
    R + "E11_mtf_intermarket.md §3 (Data table), §0 design consequences 1-3 and 5 (MTF zero weight; BALANCED abstention "
    "[P-E11]; intermarket zero weight), A2 'BTC-only candidate', §9.1-9.2; " + X + "E11_mtf_intermarket/e11_mtf.py:22, 25 "
    "(BTC start, no end), e11lib.py:28-29, e11_inter.py:17 (WNB), 79, e11_c5.py:24-26", ["LAB"],
    "BTC after 2025-01-07 is in-sample for SCALP (to 2025-05-06; per-dataset IS logistic baseline) and OOS for both "
    "hierarchies. The pooled A1-A4 verdicts (DAY pool about two-thirds BTC) set MTF weight 0 and the BALANCED abstention, "
    "which gates marker emission.")
ent("E11", "main", "D3", "NQL 1h and 5m (data lab)", "2022-12-26..2025-12-12 (DAY split 2024-10-05)", "FIT",
    R + "E11_mtf_intermarket.md §3", ["LAB", "NQL_RAW"])
ent("E11", "main", "D1", "ES SI 1h; CL 1h; YM RTY 1h_vendor (sensitivity)", "2025-03-21..2026-04-15 (split 2025-11-10); "
    "CL 2025-06-01.. (split 2025-12-09)", "FIT", R + "E11_mtf_intermarket.md §3; " + X + "E11_mtf_intermarket/e11_inter.py:225",
    ["LAB"])
ent("E11", "main", "D2", "ES NQ YM RTY CL GC 5m", "2026-01-20..2026-04-15 (split 2026-03-12); GC ..03-26", "FIT",
    R + "E11_mtf_intermarket.md §3", ["LAB"])
ent("E11", "main", "D7", "C2/C6 panels (smt_data: indices, metals, 6E 6B M6E M6B, MBT MET) and C5 refs",
    "2026-01-20..2026-04-15 (1h 2025-03-24..); IS/OOS by time", "FIT",
    R + "E11_mtf_intermarket.md §0 C2 ('supported (small)' -> PoT logit +0.05), §7, C6 addendum; "
    + X + "E11_mtf_intermarket/e11_smt.py:16, e11_c6.py:17, e11_c2_dq.py:26-36", ["STUDY_SMT_PANELS", "LAB"])
ent("E11", "R10", "D1/D2/D3/D4a/D4b/D7", "r10/r10_mtf.py, r10_inter.py, r10_ci.py (independent re-implementations, CIs)",
    "same windows as main (E.load(rid, tf, st, en) with the report's spans)", "DESC",
    R + "E11_mtf_intermarket.md R10; " + X + "E11_mtf_intermarket/r10/r10_mtf.py:175, 242-249, r10_inter.py:39, 48",
    ["LAB", "NQL_RAW", "STUDY_SMT", "DERIVED"], "re-reads BTC to 2026-11-29; changes no design decision.")

# ---- E12 tradeability
ent("E12", "main", "D3", "NQL 1m/5m/15m", "2022-12-26..2025-12-11", "FIT", R + "E12_tradeability.md A (data table); "
    + X + "E12_tradeability/e12lib.py:17, 76", ["NQL_RAW"], "cost presets, CRR bands, CMR_H.")
ent("E12", "main", "D2", "C1M CME 1m NQ ES YM RTY GC CL (+ MBT from smt_data)", "2026-01-20..2026-04-15", "FIT",
    R + "E12_tradeability.md A (C1M), A10; " + X + "E12_tradeability/e12lib.py:135-145, 223", ["STUDY_CME", "STUDY_SMT"])
ent("E12", "main", "D1", "C1H CME 1h ES YM RTY NQ CL", "2025-03-21..2026-04-15", "FIT", R + "E12_tradeability.md A (C1H); "
    + X + "E12_tradeability/e12lib.py:166", ["STUDY_CME"])
ent("E12", "main", "D4a", "BTC1H (study file)", "2016-01-01..2025-01-07", "FIT", R + "E12_tradeability.md A (BTC1H); "
    + X + "E12_tradeability/e12lib.py:185-190", ["STUDY_BTC1H"])
ent("E12", "main", "D9", "per-position records: structural-stop positions crossing a daily halt, a weekend/holiday or "
    "an RTH-only overnight (T4b)", "built from E12's NQL (2023-25) and CME (2025-26) windows", "FIT",
    R + "E12_tradeability.md B T4b, break-cost table (P_thr = 2% / 15% / 33% chosen on these records)", ["DERIVED"],
    "the break-cost defaults were set on exactly these records.")
ent("E12", "R10", "D1/D2/D3/D4a", "r10/*.py, r10_pine.sh (M22 sketch on data-lab NQ 1h/5m)", "same files; data-lab CME "
    "ends 2026-04-15", "DESC", R + "E12_tradeability.md R10; " + X + "E12_tradeability/r10/r10_indep_nql.py:6-9, "
    "r10_pine.sh:5-6", ["NQL_RAW", "LAB", "STUDY_CME", "STUDY_BTC1H", "DERIVED"])
ent("E12", "R10", "D4b", "r10c_pine_symbols.sh: PineTS before/after runs of the M22 sketch on data-lab BTC 1h",
    "file parsed whole; the script runs on the first 1,500 bars only (2012-01-01 -> 2012-03-03 11:00): --bars N keeps "
    "chart bars [0, N), so no row after 2025-01-07 enters (read, unused)", "DESC",
    X + "E12_tradeability/r10/r10c_pine_symbols.sh:12-14 (--bars 1500); apex/validation/pine/run_pinets.mjs header "
    "comment and buildSeries (chart.slice(skip, end), end = bars)", ["LAB", "DERIVED"],
    "checks that a code fix changes symbol-class handling; no value chosen on outcomes.")

# ---- E13 stress suite (D8)
ent("E13", "main", "D8s/D8r/D1/D2/D4a", "S01-S50: synthetic scenarios + real segments (study CME 1h/1m/5m, BTC 1h)",
    "real segments 2025-03-21..2026-04-04 (CME) and the last 3,000 bars of the BTC study file (to 2025-01-07)", "DESC",
    "apex/validation/stress/make_stress.py:39-42 (study data folder), 278-279, R.window calls at 499-1256, s38 at "
    "1033-1038 (R.tail('BTC', '60', 3000))", ["STUDY_CME", "STUDY_BTC1H", "LAB", "DERIVED"],
    "a pre-registered conformance suite (checks C1-C9 written before any run); run on v2 only, nothing fitted.")

# ---- E14 Pine prototypes
ent("E14", "main", "D1", "NQ 1h (study vendor file) and research/prototypes P1-P6", "2025-03-21..2026-04-15 (6,271 bars)",
    "DESC", R + "E14_pine_prototypes.md (Data: 'study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv')",
    ["STUDY_CME", "LAB", "DERIVED"], "platform mechanics and Python parity; no market parameter fitted.")
ent("E14", "main", "D4a", "BTC 1h study file (p6_test.mjs, prototype P6 smoke)", "2016-01-01..2025-01-07", "DESC",
    X + "E14_pine_prototypes/p6_test.mjs", ["STUDY_BTC1H"])

# ---- E15-E17
ent("E15", "main", "D1/D2/D3/D4a", "NQL 1h/5m; ES YM RTY CL 1h; NQ ES YM RTY 5m; BTC 1h (study files)",
    "NQL 2022-12..2025-12; CME 1h 2025-03-21..2026-04-15; 5m 2026-01-20..04-15; BTC 1h 2016-01-01..2025-01-07", "FIT",
    R + "E15_ml_models.md data table, D3.3 (fresh data = CME after 2026-04-15, BTC after 2025-01-07); "
    + X + "E15_ml_models/e15data.py:70-160", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])
ent("E15", "R10", "D1/D2/D3/D4a", "r10/*.py (chain re-runs, Panama check, prefix, independent)", "same files", "DESC",
    R + "E15_ml_models.md R10.2; " + X + "E15_ml_models/r10/", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])
ent("E16", "main", "D1/D2/D3/D4a", "5m/15m ES NQ YM RTY CL; 1h ES YM RTY CL; NQL; BTC 1h (study files)",
    "CME 1min 2026-01-20..04-15; 1h 2025-03-21..2026-04-15; BTC 1h 2016-01-01..2025-01-07", "FIT",
    R + "E16_setups.md data table; " + X + "E16_setups/e16data.py:100-170", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H"],
    "setup definitions, BALANCED confirmation A.6, matched random-entry design.")
ent("E16", "R10", "D1/D2/D3/D4a", "r10/*.py and R10_E16_setups/*.py", "same files (R10_E16 reads NQL raw and the BTC "
    "study file)", "DESC", X + "R10_E16_setups/r10_independent.py:19-21, E16_setups/r10/r10_gc_coverage.py:17",
    ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])
ent("E17", "main", "D1/D2/D3/D4a", "1m ES NQ YM RTY; 5m/15m; 1h NQL ES YM RTY CL BTC (via E15 e15data)",
    "CME 1m 2026-01-20..04-15; NQL 2022-12..2025-12; CME 1h 2025-03-21..2026-04-15; BTC 1h 2016-01..2025-01-07; "
    "DEV 70% / TEST 30% (Part A)", "FIT", R + "E17_horizons_targets.md data table, Part A; "
    + X + "E17_horizons_targets/e17data.py:17-19", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"],
    "Auto H, O7 fill rules, I1-I4 reason codes.")
ent("E17", "R10", "D1/D2/D3/D4a", "r10/*.py (claims, independent, look-ahead)", "same files", "DESC",
    R + "E17_horizons_targets.md R10; " + X + "E17_horizons_targets/r10/", ["STUDY_CME", "NQL_RAW", "STUDY_BTC1H", "DERIVED"])

# ---- supplementary scope: the knowledge-base tests (their verdicts back ARCH and ledger rows) and other data readers
ent("KB", "K1/K2", "D1/D2/D3/D4a/D6", "K1 econometrics, K2 information theory (study cache via kbdata/itlib)",
    "CME 1h 2025-03-21..2026-04-15, 5m 2026-01-20..04-15, NQL, BTC 1h study file (to 2025-01-07), bias_data EURUSD",
    "FIT", K + "K1_econometrics_ts/PREREG.md:9-13, kbdata.py:10-11, 34-36; K2_information_theory/itlib.py:28, 386-389",
    ["STUDY_CME", "STUDY_BTC1H", "NQL_RAW", "STUDY_SMT", "DERIVED", "BIAS_DATA", "LAB"],
    "pre-registered IS/OOS tests (GARCH, AR, entropy); atlas evidence for volatility and feature choices.")
ent("KB", "K3", "D1/D3/D4a/D4b", "K3 ML: NQL 1h/5m, ES 1h, CL 1h, BTC 1h from the data lab",
    "BTC 1h 2017-01-01 -> end of file (2026-11-29), no end bound; NQL 2022-12-26 -> 2025-12-12", "FIT",
    K + "K3_machine_learning/PREREG.md:38-41 ('BTC 1h (2017-01-01 → end of file)'), k3lib.py:18-30 "
    "(apexdata.load(..., start=s['start']), no end)", ["LAB", "DERIVED"],
    "GBM/logistic research models trained and scored by time on these rows ('nothing tuned' for APEX); counted FIT because "
    "the K3 verdicts (leakage, no ML edge) back architecture choices.")
ent("KB", "K4-T1/T2", "D1/D2/D3/D4a/D4b/D6/D7/X-IDX", "K4 T1 scale atlas (every futures root with a 1m file + BTC, "
    "all TFs) and T2 normalisers (NQL, BTC, ES, NQ, SI, CL 1h; EURUSD_D, SPX, GOOG 1D)",
    "T1: 2026-01-20 -> 2026-04-15 23:59 for every root and BTC; T2: BTC 1h 2016-01-01 -> 2026-11-29 (no end), ES/NQ/SI/CL "
    "1h and SPX/EURUSD_D 1D whole, P2.2 1h 2025-12-01 -> 2026-04-15; MES_SK/MNQ_SK/MGC_SK/SIL_SK and NQL removed by explicit "
    "filters", "DECIDE",
    K + "K4_asset_classes/t1_scale_atlas.py:10 (W0/W1), 13-15 (ids; SK excluded; + BTC), 25; t2_normalisers.py:41-48 "
    "(SETS; BTC start 2016-01-01, no end), 66-67 (SK excluded); EVIDENCE_LEDGER row 6 (grade A) and FEATURE_REGISTRY "
    "NRM-02 cite 'KB 23 K4-T1/T2' for the CORE ATR unit", ["LAB", "DERIVED"],
    "the ATR-unit decision (ledger row 6) rests on these windows: every D7 root and BTC after 2025-01-07 are FITTED.")
ent("KB", "K4-T7", "D2/D4a/D4b/D7", "K4 T7 volume quality (log volume vs log range per root; BTC by year)",
    "CME roots 2026-01-20 -> 2026-04-15; BTC 1m/5m 2014-01-01 -> 2026-11-29 (no end)", "DECIDE",
    K + "K4_asset_classes/t7_volume_quality.py:51, 56; FEATURE_REGISTRY volume rows cite 'KB 23 K4-T7'",
    ["LAB", "DERIVED"], "supports the volume trust-gate wording (readouts only).")
ent("KB", "K4", "D1/D2/D3/D4a/D4b/D6/D7/X-BTCV", "K4 T3/T3b volatility clock, T4 gaps, T5 carry, T6 tails, T8 funding, "
    "T9-T12, T13 BTC 'CME gap', T14 seasonal ATR, T15/T16 venues, T17-T21 (pre-registered)",
    "BTC: T3/T3b 5m 2026-01-20 -> 04-15; T4 1m 2026-02-15 -> 04-01; T6 1h 2016-01-01 -> 2026-11-29; T8 1h 2019-08-01 -> "
    "2026-11-29; T13 1m Fridays 2018-01-05 -> 2026-05-22; T14 calibration 2016-2019, OOS 2020-01-01 -> 2026-11-29; "
    "T15/T16 BTC 1D/1h and BTCUSD_CB_D whole; CME roots 2026-01-20 -> 04-15 and 1h vendor 2025-03-21 -> 2026-04-15",
    "FIT", K + "K4_asset_classes/PREREG.md, PREREG2.md, PREREG3.md; t3_vol_clock.py:29-33, t3b_robust_clock.py:18-21, "
    "t4_gaps.py:45, t6_tails_limits.py:13, t8_funding.py:28, t13_cme_gap_btc.py:14, 21, t14_seasonal_atr.py:54, 82, "
    "t15_t16_crypto_venues.py:11-12, 41", ["LAB", "DERIVED", "BIAS_DATA"],
    "pre-registered verdicts that feed the KB 23/27 atlas chapters (volatility clock, normaliser k). Not every verdict was "
    "traced to an ARCH row, so the conservative class is FIT.")
ent("KB", "K4-T19", "D1/D3/D4a/D4b/D5/D7/X-MGC/X-SIL", "K4 T19 (term structure from off-contract prints): loads the 1h "
    "(or 1h_vendor) file of every catalog id whole", "every id's 1h file whole (no start/end); a statistic is computed "
    "only for files that carry off-contract flags, and no SK or BTC 1h file does", "DESC",
    K + "K4_asset_classes/t19_t22_addendum3.py:37-51 (loop over ad.datasets(); 'if not ... F_OFF_CONTRACT ... continue'); "
    "PREREG3.md:13-23 ('descriptive only'); data_catalog.json 1h flag_counts of MNQ_SK, MES_SK, MGC_SK, SIL_SK, BTC "
    "(no off_contract)", ["LAB", "DERIVED"], "SK and BTC 1h files are loaded and skipped: read, nothing computed.")
ent("KB", "K4-desc", "D1/D2/D4a/D4b/D7", "K4 T1b annualised vol, T22 weekend activity, T23 descriptive audit "
    "(descriptive by PREREG)", "T1b 2026-01-20 -> 04-15 (BTC included, SK excluded); T22 BTC 1m 2014-01-01 -> 2026-11-29; "
    "T23 BTC 1m 2012-01-01 -> 2026-11-29", "DESC",
    K + "K4_asset_classes/t1b_annvol.py:7-10 (SK excluded at line 8), t19_t22_addendum3.py:156-158, "
    "t23_descriptive_audit.py:61, PREREG3.md:44", ["LAB", "DERIVED"])
ent("KB", "K5", "D1/D2/D3/D4a/D4b/D7", "K5 macro news: S1 NQL 1m, S2 CME 1m, S3 BTC 1m, S4 1h incl. BTC",
    "S3 BTC 1m 2023-01-01 -> 2025-12-11; S4 1h 2025-03-21 -> 2026-04-15 (BTC included); S2 2026-01-20 -> 04-15", "FIT",
    K + "K5_macro_news/PREREG.md:14-19; k5lib.py:16-19", ["LAB", "DERIVED"],
    "class defaults (post-event exclusion, pre-event windows) chosen on S1/S2; BTC enters the cross-asset tests. Not "
    "separable by script output, so the conservative class is FIT.")
ent("KB", "K6", "D1/D2/D4b/D5", "K6 exchange discovery (PREREG written 2026-12-04, after the plan freeze): PD-T1 "
    "lead-lag pairs incl. MES_SK vs MNQ_SK (whole) and MBT vs BTC; EM-T1 vendor comparison; PD-T2 info shares",
    "MES_SK 2026-03-15 -> 2026-05-04 and MNQ_SK 2026-03-04 -> 2026-05-01 (clean=True; chronological halves by day, "
    "coefficients fitted on H1 and scored on H2, which holds the tail); EM-T1 trims both series to the overlap with "
    "MES/MNQ (ends 2026-04-15); BTC 2026-02-20 -> 2026-03-29", "FIT",
    K + "K6_exchange_discovery/PREREG.md:15-21 (data), 32-35 (H1/H2 split); RESULTS.md:54-65, 81 ('the MES_SK/MNQ_SK "
    "replication of PD-T1 is a different time window'); pd_t1_leadlag.py:11-19; em_tests.py:16-19; "
    "pd_t2_infoshares.py:8-13; pd_t4_t5.py:84 (PD-T5 BTC <- MBT, same BTC window; PREREG_ADDENDUM_PD_T4_T5.md); "
    "k6common.py:27-29", ["LAB", "DERIVED"],
    "no contract document (ARCH, ledger, registry, MATH, DOL, FORECASTING, BUILD_PLAN) cites K6 as of this audit; counted "
    "FIT because its fitted coefficients and verdicts may still feed the atlas.")
ent("KB", "K6-PD-T4", "X-IDX", "K6 PD-T4 (addendum, 2026-12-04): SPX 1D open vs ES 1m", "SPX 1D read whole; only days "
    "inside the ES 1m range (to 2026-04-15) enter", "DESC", K + "K6_exchange_discovery/pd_t4_t5.py:34-40, "
    "PREREG_ADDENDUM_PD_T4_T5.md", ["LAB", "DERIVED"], "SPX rows after 2026-04-15 are read and dropped.")
ent("KB", "K7", "D1/D3/D4a/D4b/X-IDX", "K7 risk maths (PREREG written 2026-12-04, after the plan freeze): NQL, NQ, ES, CL "
    "1h; BTC 1h and 1D; SPX, IXIC 1D", "BTC 1h 2015-01-01 -> 2026-11-29 (t1_hwr), BTC 1D 2015-01-01 -> 2026-11-29 (t3_var, "
    "t4_sharpe, t5_corr)", "FIT",
    K + "K7_risk_math/PREREG.md; t1_hwr.py:29, 65; t3_var.py:23, 91; t4_sharpe.py:126-135; t5_corr.py:31, 77-78",
    ["LAB", "DERIVED"], "no contract document cites K7 as of this audit; conservative class FIT.")
ent("OT", "main", "D1/D2/D4a/D4b", "PineTS harness (OFFLINE_TOOLCHAIN T1-T10) on data-lab NQ 1h, ES 5m, GC 1h, BTC 1h",
    "per command line; BTC 1h self-test on the whole file (130,206 bars); --bars N runs keep the first N bars "
    "(run_pinets.mjs header comment and buildSeries)", "DESC",
    "apex/research/OFFLINE_TOOLCHAIN.md §4.3 (BTC 1h row), §7 commands; apex/validation/pine/README.md",
    ["LAB", "DERIVED"], "harness controls and v2 baselines; nothing fitted.")
ent("P5", "main", "D1/D2/D3/D4a/D4b", "Phase 5 step gate G4/G5 and behavioural checks (run_pinets on NQ 1h full, ES 5m and BTC "
    "1h --bars 8000); Phase 5 Python references (ref/*.py) run on the file named on the command line",
    "G4 and S1: BTC 1h --bars 8000 = the first 8,000 bars (2012-01-01 -> 2012-11-29; read, unused for D4b); references "
    "and their tests on NQ 1h, ES 5m and BTC 1h: BTC whole, from bar 120,000 (after 2025-01-07) and 2025-2026", "DESC",
    "apex/APEX_TESTS/phase5/step_gate.sh:23-26, 105-110 (G4: non-na coverage of core plots); behavioural/S1.sh:2-14, "
    "44 (S1 = S0 equality checks); apex/validation/pine/run_pinets.mjs buildSeries (--bars = end index); "
    "ref/ref_s3_atr.py:84-88, 716; ref/ref_s4_htf_levels.py:814-816; ref/tests/test_ref_s3_atr.py:421; "
    "ref/tests/test_ref_s4_htf_levels.py:261, 311-312, 366", ["LAB", "DERIVED"],
    "build gates compare runs for equality and coverage; BUILD_PLAN and VALIDATION_PLAN 2.3 forbid choosing a value on "
    "outcomes. Phase 5 is still running: its STEP_LOG is the record. Real-data outcome statistics were computed here as readouts and equality checks "
    "(2026-12-22 pass, DATA_TOUCH section 9): ledger hit rate (STEP_LOG.md:4943-4945), cone coverage (ref/ref_s11_cone.py:"
    "1493; behavioural/S11.sh:256-294), M21 probe hit rate (ref/ref_s12_calib.py:1462, 2139; BTC 1h, 4h and 1D whole "
    "files), sweep outcome shares (behavioural/S8.sh:276-290), a 3-bar reach count (STEP_LOG.md:2917-2924).")
ent("P6", "prep", "D1/D2/D4a/D4b/D8s", "Phase 6 preparation: VP-0c harness controls (control probes, no APEX script) on "
    "NQ 1h, GC 1h, ES 5m, BTC 1h; VP-0d stress self-test (planted defects)", "whole files (self-test mode)", "DESC",
    "apex/APEX_TESTS/phase6/vp0/run_vp0_controls.sh, VP0_CONTROLS.md", ["LAB", "DERIVED", "STUDY_CME", "STUDY_BTC1H"],
    "controls of the harness itself; no APEX output, nothing fitted.")
ent("LIB", "main", "D1/D2/D3/D4a/D4b/D5/D6/D7/X-MGC/X-SIL/X-ESNQ/X-BTCV/X-IDX", "apexdata.py build, QC, cross-checks "
    "and catalog; apexstats tests", "every raw file and every data-lab file, whole", "DESC",
    "apex/research/DATA_CATALOG.md (sources, QC, the 'not used' table: s-k-28 ES/NQ 2m/5m); apex/validation/python/"
    "apexdata.py:805-806 (SK builds), 1739 (SK vs CME cross-checks), 2181 (summary)",
    ["LAB", "STUDY_CME", "NQL_RAW", "DERIVED", "BIAS_DATA", "STUDY_SMT", "MNQ_2026_RAW", "DLE8", "I2_NQ5"],
    "data QC and cross-checks (incl. BTC vs BTCUSD_CB_D): descriptive.")
ent("MATH", "main", "-", "math references and RT_math simulators", "synthetic only", "DESC",
    "apex/APEX_TESTS/math/", ["LAB", "DERIVED"])

# ---- CR-5 (2026-12-17): the knowledge-base check scripts (APEX_KNOWLEDGE_BASE/**/checks/), added to the scope after the
# 2026-12-04 audit (00_LEAD_ARCHITECT_SYNTHESIS.md section 6.1, CR-5; agent 03's LD checks first named the gap).
KBC = "apex/APEX_KNOWLEDGE_BASE/"
ent("KBDOC", "main", "D1/D2/D3/D4a/D4b/D6/D7", "agent and KB checks on data-lab CME 1h/5m roots (incl. MES MNQ M2K MYM), "
    "NQL 1m-1h, BTC 1h/15m/5m, EURUSD 1h/15m, and the pinned study files (I2)",
    "per script: whole files; BTC 2020-01-01..2025-12-31 (LD1-LD3, MS1, MS1b); BTC 2016-01-01..2025-01-08 exclusive "
    "(PM1); the last 60,000 BTC 1h bars (QM1, QM2, ER20); BTC 5m from 2023-01-01 (shock rule rates)", "DECIDE",
    KBC + "00_PROJECT_CONSTITUTION/agents/checks/ (FE1, FE2, LD1-LD3, MS1, MS1b, MS2, PM1, QM1, QM2, RA2-RA5, VR1); "
    "05_AUCTION_THEORY, 08_ICT_AND_SMC, 11_VOLUME_ANALYSIS, 12_VOLATILITY, 13_MOMENTUM_AND_TREND, 22_EXECUTION checks/",
    ["LAB", "NQL_RAW", "STUDY_BTC1H", "STUDY_CME", "DERIVED"],
    "conservative: no engine parameter was fitted, but the results informed the agent deliverables, the 2026-12-17 "
    "rulings R-107..R-120 (R-118 from LD3, R-114 from KB11 V1, R-112/R-119 from RA5) and MATH notes; every window "
    "listed was already FITTED, so no class changes.")
ent("KBDOC", "main", "D5/X-MGC/X-SIL", "FM1 bar-clock stretch: every *_1m.csv.gz and *_5m.csv.gz in apex/validation/data "
    "(incl. MES_SK, MNQ_SK, MGC_SK, SIL_SK); columns time and volume only", "whole files (BTC: last 365 days)", "DESC",
    KBC + "00_PROJECT_CONSTITUTION/agents/checks/fm1_bar_clock_horizon.py:37 (ROOT), 40-44 (usecols time, volume), "
    "92 (glob)", ["LAB"],
    "bar spacing only: no price column is read and nothing is fitted. The result (share of stretched 60-bar windows on "
    "the median 1m series) supports R-117's disclosure sentence, which carries no number and changes no engine rule. "
    "Judgment call recorded in DATA_TOUCH section 8: counted as DECIDE, X-SIL would become FITTED.")

# ---- 2026-12-22: the entries the unresolved readers of that day needed (DATA_TOUCH section 9)
ent("P5", "main", "D1", "Phase 5 S11 coverage acceptance criterion on NQ 1h", "data-lab NQ 1h whole (2025-03-21.."
    "2026-04-15)", "DECIDE",
    "apex/APEX_TESTS/phase5/ref/ref_s11_cone.py:123-128 (coverage at H = 60 outside 3 pp); behavioural/S11.sh:256, 289 "
    "(gated at H = 20); STEP_LOG.md:17870-17875", ["LAB"],
    "judgment call: where the build's coverage criterion is applied was settled with the real-data figure in view. No "
    "parameter of the indicator was chosen. D1 was already FITTED, so no class changes.")
ent("KB", "K8", "D1/D2/D3/D4a/D4b", "K8 signal-engineering tests T1-T4 and their red team: CME 1h/5m, BTC 1h",
    "BTC 1h 2017-01-01 -> 2025-01-07 23:59 (23 bars after the cut); other files whole or as in the dataset table", "DECIDE",
    K + "K8_signal_bt_data/t1_persistence.py:30-36; t2_rc_spa.py, r10_redteam.py:70-75, 141; "
    "apex/APEX_KNOWLEDGE_BASE/31_SIGNAL_ENGINEERING/SIGNAL_ENGINEERING.md:50-53", ["LAB", "DERIVED"],
    "conservative: the tests are outcome-free or re-test stored E16 pickles, and their verdicts informed the signal-"
    "engineering design choices; every window listed was already FITTED.")
ent("P6", "main", "D1/D2/D4a/D4b/D6/D8r/D8s", "Phase 6 preparation code: SUT-R unit suites and smoke runs (NQ, ES, BTC, "
    "EURUSD, GOOG fixtures and stress scenarios), parity, runner, shard, RT, simulator and start-point tools",
    "BTC 1h: the first 2,000-2,500 bars (2012) in the hard-coded fixtures; the last 5,000 bars in test_calibration.py; "
    "whole files or a command-line selection in run_plain.py, the runner, parity and rt --data-lab", "DESC",
    "apex/APEX_TESTS/phase6/ref/tests/test_calibration.py:133, 515, 630; run_plain.py:212-224; smoke_foundation.py:131-137; "
    "test_foundation.py:678, 776, 946-972 (NQ, ES, NQ 4h/1D, EURUSD, GOOG); runner/suite.json; shard/bootstrap.sh "
    "(builds every data file, checks sha256)", ["LAB", "DERIVED", "STUDY_CME", "STUDY_BTC1H", "NQL_RAW"],
    "equality and conformance checks that fit nothing, and data builds. The SUT-R suites and smoke runs print no reach, "
    "hit-rate, coverage or calibration value on real data. test_calibration.py computes M21 probe outcomes on real data "
    "to compare them bit for bit; run_plain.py --dump / --stream-dir can store them. rt.py --data-lab and the runner's "
    "real run are Phase 6 itself; no stored output of such a run was found.")

# ================================================================================================ resolutions
# Every file the scan flags as able to reach a candidate-fresh source (CANDIDATE_FRESH files or a data-lab id with rows
# after the cut-offs) is resolved here, keyed by its repository path:
#   POST         it reads rows after the cut-off in the listed windows (the curated entry named classifies the use);
#   READ-UNUSED  it reads such rows, but no such row enters any number (counted as a DESC touch);
#   NO-POST      it provably reads no such row (the flag comes from a dataset-name token or an import closure).
RESOLVE = {}


def res(path, status, wins, entry, why):
    RESOLVE[path] = dict(status=status, windows=wins, entry=entry, why=why)


x = X
res(x + "E1_forecast_paths/e1_r10c_datalab.py", "NO-POST", "-", "E1 R10",
    "SERIES = CME 5m only (line 29); other series go to the original study loader (35-37, BTC study file to 2025-01-07)")
res(x + "E1_forecast_paths/e1_r10c_dataqc.py", "READ-UNUSED", "D4b", "E1 R10",
    "dl_frame reads data-lab BTC 1h whole (31-38, 83); only rows merged on E1 timestamps (<= 2025-01-07) enter (84-87)")
res(x + "E8_session_time/e8_p3_drive.py", "POST", "D5, X-MGC", "E8 main",
    "EXT files read whole (22-23, 382-383); clock and logistic on all EXT rows (385-388); fresh = date >= 2026-04-16 "
    "(390). Its 'BTC' id is a token: e8data BTC = study file (e8data.py:37)")
res(x + "E8_session_time/e8_p3_explore.py", "READ-UNUSED", "X-MGC", "E8 main",
    "MGC_1min read whole (176); the GC-vs-MGC statistic uses the overlap with the lab GC 1m (ends 2026-03-26) (177-181)")
res(x + "E8_session_time/r10/r10_ext_clock.py", "POST", "D5, X-MGC", "E8 R10", "same EXT files and split (8-9, 18)")
res(x + "E8_session_time/r10/run_r10.sh", "POST", "D5, X-MGC", "E8 R10", "invokes r10_ext_clock.py (16)")
for f in ("e9analyze.py", "e9explore.py", "e9feat.py", "e9report.py", "r10_verify.py", "test_e9_causal.py"):
    res(x + "E9_momentum_factors/" + f, "NO-POST", "-", "E9",
        "BTC rows come from the study file classic_tools/btc_1h.csv (e9lib.py:30, 208-214; r10_verify.py:150-152), which "
        "ends 2025-01-07; the 'BTC_1h' tokens are dataset names")
res(x + "E10_volume_vwap/e2_delta_truth.py", "POST", "D4b, X-BTCV", "E10 main (DECIDE)",
    "Q4b: Binance 2024-01-01..2025-11-20 (122-123) and data-lab Bitstamp 1m to 2025-11-21 (124-125)")
res(x + "E10_volume_vwap/e3_range_volume.py", "POST", "D4b, X-BTCV", "E10 main (DECIDE)",
    "E3(ii): Binance 2023-10-01..2025-11-20 (182-183), data-lab BTC 1h whole merged (184-185); test = ts >= 2025-01-01 (192)")
res(x + "E10_volume_vwap/e4_gating.py", "POST", "D4b, X-BTCV; D5 descriptive", "E10 main (DECIDE for D4b; DESC for D5)",
    "BTC 1h/1m whole as known-bad (109-110), Binance whole as clean (44, 99); MNQ_SK 1m whole (108): the pre-registered "
    "statistic uses zero-volume runs only (122-123) and MNQ_SK has none after 2026-03-05 (catalog: zero_vol = excluded = "
    "16,422); tail rows enter only the uncited 'outside runs' readout (126)")
res(x + "E10_volume_vwap/q4_delta_proxies.py", "POST", "D4b, X-BTCV", "E10 main (DECIDE)",
    "Binance BTCUSDC whole (128-129): Q4 BTC truth = taker delta")
res(x + "E10_volume_vwap/q5_volume_quality.py", "POST", "D4b, X-BTCV", "E10 main (DECIDE)",
    "Binance whole (69-70, 140); the cross-venue overlap with the study file (72) ends 2025-01-07")
res(x + "E10_volume_vwap/qc_data.py", "POST", "X-BTCV", "E10 main (DESC)", "Binance fixture QC summary (67-73)")
res(x + "E10_volume_vwap/r10/r10_data_conventions.py", "POST", "D4b, X-BTCV", "E10 R10",
    "data-lab BTC 1h whole and the Binance fixture for a timestamp check (52)")
res(x + "E11_mtf_intermarket/e11_bh.py", "POST", "D4b", "E11 main",
    "reads out/mtf_L*.json (6, 23), the verdicts computed on BTC to 2026-11-29 (multiple-testing step)")
res(x + "E11_mtf_intermarket/e11_c2_dq.py", "NO-POST", "-", "E11 main",
    "SYMS = CME roots only (26), data-lab CME files end <= 2026-04-15; 'dynamic' is the loop variable (33-36)")
res(x + "E11_mtf_intermarket/e11_c5.py", "POST", "D4b", "E11 main",
    "BTC vs NQL 5m/1h on WNB = 2022-12-26..2025-12-13 (13, 25-26; e11_inter.py:17); BTC 1m 2024 only (24)")
res(x + "E11_mtf_intermarket/e11_datacheck.py", "NO-POST", "-", "E11 main",
    "BTC 1h 2024-01-01..2024-12-31 (12); the catalog read is metadata (20-26)")
res(x + "E11_mtf_intermarket/e11_flagcheck.py", "POST", "D4b", "E11 main",
    "BTC 1h from 2019-01-01 and 5m from 2023-01-01, no end (15, 19, 24): completion-flag check")
res(x + "E11_mtf_intermarket/e11_inter.py", "POST", "D4b", "E11 main",
    "C1 lead-lag NQL<->BTC 5m/1h on WNB to 2025-12-13 (17, 34-35, 79), IS/OOS by time")
res(x + "E11_mtf_intermarket/e11_mtf.py", "POST", "D4b", "E11 main",
    "DAY BTC 2019-01-01 -> end, SCALP BTC 2023-01-01 -> end (22, 25)")
res(x + "E11_mtf_intermarket/e11_posthoc.py", "POST", "D4b", "E11 main",
    "rebuilds the DAY frames (BTC to end) for the post-hoc BTC-only DAY-DOL split (9-16)")
res(x + "E11_mtf_intermarket/test_e11_prefix.py", "NO-POST", "-", "E11 main", "BTC 1h 2024-01-01..2024-12-31 (12, 19)")
res(x + "E11_mtf_intermarket/r10/r10_c2_roll.py", "NO-POST", "-", "E11 R10",
    "roll metadata (33-34) and the C2 panels via e11_smt (CME roots, to 2026-04-15)")
res(x + "E11_mtf_intermarket/r10/r10_ci.py", "POST", "D4b", "E11 R10",
    "bootstrap CIs over the stored E11 frames, which hold BTC to 2026-11-29")
res(x + "E11_mtf_intermarket/r10/r10_inter.py", "POST", "D4b", "E11 R10", "WNB = 2022-12-26..2025-12-13 (39, 48, 89, 102)")
res(x + "E11_mtf_intermarket/r10/r10_mtf.py", "POST", "D4b", "E11 R10", "E.load with the report's spans (175, 242-249)")
res(x + "E11_mtf_intermarket/r10/r10b_verify.py", "POST", "D4b", "E11 R10",
    "second R10 pass: E.load('BTC', '1h', start='2019-01-01'), no end (164); stored out/mtf_L3.json and c5.json (115, 241)")
res(x + "E12_tradeability/r10/r10c_pine_symbols.sh", "READ-UNUSED", "D4b", "E12 R10",
    "--bars 1500 of BTC_1h (13-14) = chart bars [0, 1500) = 2012-01-01..2012-03-03 (run_pinets.mjs buildSeries); the rest "
    "of the file is parsed, not run")
res(K + "K3_machine_learning/t0_math.py", "NO-POST", "-", "KB K3",
    "loads only NQL_1h (153); the BTC flag is k3lib's DATASETS table in the import closure")
res(K + "K3_machine_learning/t1_leakage.py", "POST", "D4b", "KB K3", "k3lib BTC_1h start 2017-01-01, no end (k3lib.py:22, 30)")
for f, why, ent_ in (
        ("t13_cme_gap_btc.py", "BTC 1m whole; Fridays 2018-01-05..2026-05-22 (14, 21)", "KB K4"),
        ("t14_seasonal_atr.py", "BTC 1h whole; OOS 2020-01-01..2026-11-29 (54, 82)", "KB K4"),
        ("t15_t16_crypto_venues.py", "BTCUSD_CB_D whole, BTC 1D and 1h whole (11-12, 41)", "KB K4"),
        ("t1_scale_atlas.py", "BTC in W0..W1 = 2026-01-20..04-15 (10, 15, 25); SK ids excluded (14)", "KB K4-T1/T2"),
        ("t1b_annvol.py", "BTC 2026-01-20..04-15 (8, 10); SK ids excluded (8)", "KB K4-desc"),
        ("t23_descriptive_audit.py", "BTC 1m from 2012-01-01, no end (61)", "KB K4-desc"),
        ("t2_normalisers.py", "BTC 1h from 2016-01-01, no end; SPX 1D whole (41-48); SK ids excluded (66-67)", "KB K4-T1/T2"),
        ("t3_vol_clock.py", "BTC 5m 2026-01-20..04-15 (31-33)", "KB K4"),
        ("t3b_robust_clock.py", "BTC 5m 2026-01-20..04-15 (18-21)", "KB K4"),
        ("t4_gaps.py", "BTC 1m 2026-02-15..04-01 (45)", "KB K4"),
        ("t6_tails_limits.py", "BTC 1h from 2016-01-01, no end (13)", "KB K4"),
        ("t7_volume_quality.py", "BTC 1m/5m from 2014-01-01, no end (51, 56)", "KB K4-T7"),
        ("t8_funding.py", "BTC 1h from 2019-08-01, no end (28)", "KB K4")):
    res(K + "K4_asset_classes/" + f, "POST", "D4b" + (", X-BTCV" if "CB_D" in why else "") +
        (", X-IDX" if "SPX" in why else ""), ent_, why)
res(K + "K4_asset_classes/t19_t22_addendum3.py", "POST", "D4b; D5, X-MGC, X-SIL read-unused", "KB K4-desc, KB K4-T19",
    "T22 BTC 1m from 2014-01-01 (158); T19 loads every id's 1h whole (37-45) and skips files without off-contract flags "
    "(46-47), which all SK and BTC 1h files are (data_catalog flag_counts)")
for f in ("t1_tod.py", "t2_events.py", "t4_corr.py", "t7_posthoc_months.py"):
    res(K + "K5_macro_news/" + f, "POST", "D4b", "KB K5",
        "k5lib S3 = BTC 1m 2023-01-01..2025-12-11, S4 1h to 2026-04-15 incl. BTC (k5lib.py:16-19)")
res(K + "K6_exchange_discovery/em_tests.py", "READ-UNUSED", "D5", "KB K6",
    "EM-T1 loads MES_SK/MNQ_SK whole (17, 186) and trims both series to the overlap with MES/MNQ, which ends 2026-04-15 (18-19)")
res(K + "K6_exchange_discovery/pd_t1_leadlag.py", "POST", "D5, D4b", "KB K6",
    "pair MES_SK vs MNQ_SK on the whole files (11-19); MBT vs BTC in the MBT window")
res(K + "K6_exchange_discovery/pd_t4_t5.py", "POST", "D4b; X-IDX read-unused", "KB K6, KB K6-PD-T4",
    "PD-T5 BTC 2026-02-20..2026-03-29 (84); PD-T4 loads SPX 1D whole (34) and keeps only days inside the ES 1m range, "
    "which ends 2026-04-15 (39-40)")
res(K + "K6_exchange_discovery/pd_t2_infoshares.py", "POST", "D4b", "KB K6", "BTC 2026-02-20..2026-03-29 (13)")
for f in ("t1_hwr.py", "t3_var.py", "t4_sharpe.py", "t5_corr.py"):
    res(K + "K7_risk_math/" + f, "POST", "D4b", "KB K7", "BTC 1h/1D from 2015-01-01, no end (PREREG.md; start= lines)")
res(K + "K7_risk_math/t2b_gaptails.py", "NO-POST", "-", "KB K7",
    "loads only NQL 1m (29) and the saved NQL S5 sequence (35); the BTC flag is k7lib's dataset table in the import closure")
res(K + "K7_risk_math/t3b_cf_diag.py", "POST", "D4b", "KB K7",
    "post-hoc diagnostic: BTC 1D from 2015-01-01, no end (33)")
res("apex/APEX_TESTS/phase5/ref/ref_s3_atr.py", "POST", "D4b", "P5",
    "Phase 5 reference: reads the data file named on the command line (refcommon.load(a.data, bars=...), 716); its "
    "docstring reports a run on BTC 1h 2025-2026 (88). Equality checks against the Pine build only")
res("apex/APEX_TESTS/phase5/ref/ref_s4_htf_levels.py", "POST", "D4b", "P5",
    "Phase 5 reference: reads the data file named on the command line (814-816, 889); BTC preset row (138). Equality "
    "checks against the Pine build only")
res("apex/validation/python/apexdata.py", "POST", "all", "LIB", "the data-lab builder, QC and catalog read every file whole")
res("apex/APEX_TESTS/phase5/step_gate.sh", "READ-UNUSED", "D4b", "P5",
    "G4: BTC_1h --bars 8000 (110) = chart bars [0, 8000) = 2012-01-01..2012-11-29 (run_pinets.mjs buildSeries; "
    "ref_s3_atr.py:84-85 'BTC 1h 2012 (the first 8,000 bars'); the rest of the file is parsed, not run")
res("apex/APEX_TESTS/phase5/behavioural/S1.sh", "READ-UNUSED", "D4b", "P5",
    "BT=(... BTC_1h ... --bars 8000) (44) = chart bars [0, 8000) = 2012-01-01..2012-11-29 (run_pinets.mjs buildSeries)")
# Verifier additions (2026-12-04): test modules are now scanned whole (unittest/pytest run their classes by reflection).
res("apex/APEX_TESTS/phase5/ref/tests/test_ref_s3_atr.py", "READ-UNUSED", "D4b", "P5",
    "TestPineTSProbe: run_probe(..., 'BTC_1h', bars=3000) (421) = chart bars [0, 3000) = 2012-01-01..2012-05-04 in "
    "run_pinets.mjs (buildSeries) and refcommon.load (bars = end index, refcommon.py:291); equality checks only")
res("apex/APEX_TESTS/phase5/ref/tests/test_ref_s4_htf_levels.py", "POST", "D4b", "P5",
    "BTC_1h whole in the period-level property test (CASES 256, compute 261), from bar 120,000 (311-312; the file has at "
    "most 114,120 hourly bars before 2025-01-07) and a PineTS run with --skip 128500 (366); equality and property "
    "checks only, nothing fitted")
res("apex/APEX_TESTS/phase6/vp0/run_vp0_controls.sh", "POST", "D4b", "P6 prep",
    "VP-0c BTC_1h harness self-test on the whole file (control probes only)")
# CR-5 (2026-12-17): the knowledge-base checks that reach the BTC data-lab id.
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fm1_bar_clock_horizon.py", "POST", "D4b", "KBDOC main",
    "BTC 1m/5m time and volume, last 365 days of the file (94, 43); bar spacing only")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld1_reach_boundary.py", "POST", "D4b", "KBDOC main",
    "SETS: BTC 1h and 15m 2020-01-01..2025-12-31 (50-51)")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld2_relative_equal.py", "POST", "D4b", "KBDOC main",
    "SETS: BTC 1h and 15m 2020-01-01..2025-12-31 (50-51)")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld3_p2_estimand.py", "POST", "D4b", "KBDOC main",
    "iterates ld1.SETS (48): BTC 1h and 15m 2020-01-01..2025-12-31; the dynamic id is ld1's static list")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1_burst_specificity.py", "POST", "D4b", "KBDOC main",
    "SETS: BTC 1h and 15m 2020-01-01..2025-12-31 (48-49)")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1b_burst_by_close.py", "POST", "D4b", "KBDOC main",
    "iterates ms1.SETS (65): BTC 1h and 15m 2020-01-01..2025-12-31; the dynamic id is ms1's static list")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/pm1_range_choice_race.py", "POST", "D4b", "KBDOC main",
    "BTC 1h filtered to 2016-01-01 <= ts < 2025-01-08 (318-320): the 23 hourly rows of 2025-01-07 after 00:00 are post-cut")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm1_fallback_prior.py", "POST", "D4b", "KBDOC main",
    "BTC 1h clean, last 60,000 bars (297, 247)")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm2_race_breakeven.py", "POST", "D4b", "KBDOC main",
    "BTC 1h clean, last 60,000 bars (198, 155)")
res("apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/vr1_vol_state_objects.py", "POST", "D4b", "KBDOC main",
    "BTC 1h whole file (278)")
res("apex/APEX_KNOWLEDGE_BASE/08_ICT_AND_SMC/checks/i2_pd_horizon_rebaseline.py", "NO-POST", "-", "KBDOC main",
    "the BTC input is pinned by SHA-256 to the study file that ends 2025-01-07 00:00 (resolve_inputs 181-197, hash test 191); the flag is the 'BTC' token")
res("apex/APEX_KNOWLEDGE_BASE/12_VOLATILITY/checks/shock_rule_rates.py", "POST", "D4b", "KBDOC main",
    "BTC 1h whole file and BTC 5m from 2023-01-01 (141, 150-151)")
res("apex/APEX_KNOWLEDGE_BASE/13_MOMENTUM_AND_TREND/checks/er20_state_definitions.py", "POST", "D4b", "KBDOC main",
    "BTC 1h, last 60,000 bars (134-138)")


# ---- 2026-12-22 (DATA_TOUCH section 9): knowledge-base scripts, Phase 5 and Phase 6 preparation code
kb = K
p5 = "apex/APEX_TESTS/phase5/"
p6 = "apex/APEX_TESTS/phase6/"
res(kb + "K3_machine_learning/redteam_R10/r10_l8_l7.py", 'POST', 'D4b', 'KB K3',
    'L7 AUC from out/t1_BTC_1h.json, computed on data-lab BTC 1h to the end of the file (98-101; k3lib.py:22, 30)')
res(kb + "K3_machine_learning/redteam_R10/r10_t2_nan.py", 'NO-POST', '-', 'E15',
    'reads only E15 pickles rows15_*.pkl (15-16; t2_online.py:18), built from the study file that ends 2025-01-07 (e15data.py:70-160)')
res(kb + "K4_asset_classes/r10/r10_provenance.py", 'READ-UNUSED', 'D4b', 'KB K4',
    'reads out/t1_scale_atlas.csv and drops its BTC row before any count (12-14); the only data load is EURUSD_D (23)')
res(kb + "K5_macro_news/r10_checks.py", 'POST', 'D4b', 'KB K5',
    't4.returns("BTC") (131-132) with START, END = 2025-03-21, 2026-04-15 (t4_corr.py:33, 42-43)')
res(kb + "K7_risk_math/r10_checks.py", 'POST', 'D4b', 'KB K7',
    'BTC 1h from 2015-01-01 with no end date (155-159); coin-flip bracket net/gross R on it')
res(kb + "K8_signal_bt_data/t1_persistence.py", 'POST', 'D4b', 'KB K8',
    'BTC_1h end "2025-01-07 23:59" includes the 23 bars of 2025-01-07 after the cut (36)')
res(kb + "K8_signal_bt_data/t1b_posthoc_crossing.py", 'POST', 'D4b', 'KB K8',
    'loops over t1_persistence.DATASETS (12, 16), the same BTC end')
res(kb + "K8_signal_bt_data/r10_redteam.py", 'POST', 'D4b', 'KB K8',
    'r2_r3 loads every T1.DATASETS row, same BTC end (70-75)')
res(KBC + "36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.py", 'NO-POST', '-', 'KBDOC main',
    'synthetic random walks only (docstring 1-5: no D1-D10 window is read; nq_walk); the flag comes from SYMBOL_PRESETS names')
res(p5 + "behavioural/S2.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 46); the file is read whole, then cut')
res(p5 + "behavioural/S4.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 174, 218); the file is read whole, then cut')
res(p5 + "behavioural/S5.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 174, 205, 208); the file is read whole, then cut')
res(p5 + "behavioural/S6.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 206, 253); the file is read whole, then cut')
res(p5 + "behavioural/S7.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 166, 220); the file is read whole, then cut')
res(p5 + "behavioural/S9.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 168); the file is read whole, then cut')
res(p5 + "behavioural/S10.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 168); the file is read whole, then cut')
res(p5 + "behavioural/S11.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 153, 178); the file is read whole, then cut')
res(p5 + "behavioural/S17.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 116, 251); the file is read whole, then cut')
res(p5 + "behavioural/S18.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 289); the file is read whole, then cut')
res(p5 + "behavioural/S19.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'every BTC run takes --bars 8000 or 3000, the first bars of 2012 (lines 118); the file is read whole, then cut')
res(p5 + "behavioural/S8.sh", 'READ-UNUSED', 'D4b', 'P5 main',
    'BTC: --bars 8000 (166) and rows 34,953-42,953, from 2016-01-01 (169): all before the cut')
res(p5 + "behavioural/S3.sh", 'POST', 'D4b', 'P5 main',
    'BTC 1h --skip 122206 = the last 8,000 bars (135, 142, 149)')
res(p5 + "behavioural/S12.sh", 'POST', 'D4b', 'P5 main',
    'BTC 1D whole file in the stress run (195); BTC 4h capped (201)')
res(p5 + "rc/rc_tests.sh", 'POST', 'D4b', 'P5 main',
    'repaint_test.mjs self-test on the whole BTC 1h file (55)')
res(p5 + "ref/ref_s6_sessions.py", 'POST', 'D4b', 'P5 main',
    '--data is a command-line argument and loads through refcommon.load (1030, 1220); preparation runs used BTC 1h past the cut')
res(p5 + "ref/ref_s9_vol.py", 'POST', 'D4b', 'P5 main',
    '--data is a command-line argument and loads through refcommon.load (1150, 1172); preparation runs used BTC 1h past the cut')
res(p5 + "ref/ref_s10_prior.py", 'POST', 'D4b', 'P5 main',
    '--data is a command-line argument and loads through refcommon.load (1902, 1926); preparation runs used BTC 1h past the cut')
res(p5 + "ref/ref_s11_cone.py", 'POST', 'D4b', 'P5 main',
    '--data is a command-line argument and loads through refcommon.load (1362, 1383); preparation runs used BTC 1h past the cut')
res(p5 + "ref/ref_s12_calib.py", 'POST', 'D4b', 'P5 main',
    '--data is a command-line argument and loads through refcommon.load (2078, 2100); preparation runs used BTC 1h past the cut')
res(p5 + "ref/ref_s13_risk.py", 'POST', 'D4b', 'P5 main',
    '--data is a command-line argument and loads through refcommon.load (1450, 1494); preparation runs used BTC 1h past the cut')
res(p5 + "ref/ref_s15_o7.py", 'POST', 'D4b', 'P5 main',
    '--data is a command-line argument and loads through refcommon.load (1507, 1521); preparation runs used BTC 1h past the cut')
res(p5 + "ref/tests/test_ref_s5_structure.py", 'READ-UNUSED', 'D4b', 'P5 main',
    'BTC 1h only as --bars 3000 --skip 500, 2012 (653)')
res(p5 + "ref/tests/test_ref_s9_vol.py", 'READ-UNUSED', 'D4b', 'P5 main',
    'BTC 1h only with bars=8000, 2012 (500)')
res(p5 + "ref/tests/test_ref_s11_cone.py", 'READ-UNUSED', 'D4b', 'P5 main',
    'BTC 1h only with bars=8000, 2012 (687, 778)')
res(p5 + "ref/tests/test_ref_s13_risk.py", 'READ-UNUSED', 'D4b', 'P5 main',
    'BTC 1h only with bars 3000, 1500, 1000, 2012 (584, 688, 923, 934)')
res(p5 + "ref/tests/test_ref_s6_sessions.py", 'NO-POST', '-', 'P5 main',
    'every data load names NQ or ES (487-660); BTC appears as a preset name (370)')
res(p5 + "ref/tests/test_ref_s10_prior.py", 'NO-POST', '-', 'P5 main',
    'every data load names NQ_1h or ES_5m (595-711, 791, 1005, 1088, 1097-1130)')
res(p5 + "ref/tests/test_ref_s15_o7.py", 'NO-POST', '-', 'P5 main',
    'every data load is NQ_1h (304, 460, 508, 660, 678)')
res(p5 + "ref/tests/test_ref_s15_o7_verify.py", 'NO-POST', '-', 'P5 main',
    'every data load is NQ_1h or ES_5m (309, 461, 548-573)')
res(p5 + "ref/tests/test_ref_s12_calib.py", 'POST', 'D4b', 'P5 main',
    'rc.load("BTC_1D") whole, then compute with calibration (453-457)')
res(p5 + "t5/r96_check.py", 'POST', 'D4b', 'P5 main',
    '--data chart files are command-line arguments (253); not shown to exclude BTC')
res(p5 + "t5/t5_eval.py", 'POST', 'D4b', 'P5 main',
    'pair mode loads any --data chart file (2026); not shown to exclude BTC')
res(p5 + "t5/test_t5_eval.py", 'NO-POST', '-', 'P5 main',
    'tiny synthetic charts written to a temp folder (862, 1580-1595)')
res(p5 + "t5/test_t5_hooks.py", 'NO-POST', '-', 'P5 main',
    'synthetic runs; the only repository file read is contracts/apex.json (30)')
res(p6 + "ref/sutr_engine.py", 'POST', 'D4b', 'P6 main',
    "library: loads the scenario's lower-timeframe files whole (1035-1052); rows come from the caller")
res(p6 + "ref/apex_ref.py", 'POST', 'D4b', 'P6 main',
    're-exports sutr_engine.run (14); the data is whatever its caller passes')
res(p6 + "ref/sutr_vpdx.py", 'POST', 'D4b', 'P6 main',
    'export mixin in front of sutr_engine (278-305); the data is whatever its caller passes')
res(p6 + "ref/tests/run_plain.py", 'POST', 'D4b', 'P6 main',
    'rc.load(--data) whole, then --last/--since (212-224); usage lines name BTC past the cut (8, 12)')
res(p6 + "ref/tests/r120_replay.py", 'POST', 'D4b', 'P6 main',
    'the pinned controls read EURUSD only, but --spec chooses the pairs (850-865, 797)')
res(p6 + "ref/tests/smoke_foundation.py", 'READ-UNUSED', 'D4b', 'P6 main',
    'BTC 1h read whole, cut to the first 2,000 bars before use (36, 131-137)')
res(p6 + "ref/tests/smoke_calibration.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (245, 277-279); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_lifecycle.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (191-199); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_liquidity.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (354-362); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_ranking.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (170-178); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_signal.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (286-292); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_structure.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (198, 226-227); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_sutr_debug.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (167, 198-200); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_sutr_forecast.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (241, 279-281); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_sutr_htf.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (147, 172); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_sutr_risk.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (179-181); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_sutr_sessions.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (192, 220); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_sutr_visual.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (252, 283-285); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/smoke_sutr_volatility.py", 'POST', 'D4b', 'P6 main',
    'data file and --bars are command-line arguments (259, 297-299); defaults stop at bar 2,000, other arguments were not logged')
res(p6 + "ref/tests/test_calibration.py", 'POST', 'D4b', 'P6 main',
    'check("BTC", "1h", skip=-5000) = the last 5,000 bars (630, 515); probe outcomes compared bit for bit, nothing printed')
res(p6 + "ref/tests/test_sutr_htf.py", 'READ-UNUSED', 'D4b', 'P6 main',
    'BTC 1h only with bars 2,000 or 2,500, 2012 (449, 478)')
res(p6 + "ref/tests/test_sutr_sessions.py", 'READ-UNUSED', 'D4b', 'P6 main',
    'BTC 1h only with bars 2,000 or 2,500, 2012 (705, 748)')
res(p6 + "ref/tests/test_sutr_risk.py", 'READ-UNUSED', 'D4b', 'P6 main',
    'BTC 1h only with bars 2,000 or 2,500, 2012 (453, 552)')
res(p6 + "ref/tests/test_sutr_volatility.py", 'READ-UNUSED', 'D4b', 'P6 main',
    'BTC 1h only with bars 2,000 or 2,500, 2012 (486, 528)')
res(p6 + "ref/tests/test_engine_plain.py", 'NO-POST', '-', 'P6 main',
    'data loads are NQ_1h and ES_5m (61, 157, 252, 291-316)')
res(p6 + "ref/tests/test_engine_verify.py", 'NO-POST', '-', 'P6 main',
    'the data load is NQ_1h (76)')
res(p6 + "ref/tests/test_engine_scaffold.py", 'NO-POST', '-', 'P6 main',
    'synthetic frames; BTC is the preset name only (329-352)')
res(p6 + "ref/tests/test_foundation.py", 'NO-POST', '-', 'P6 main',
    'data loads are NQ, ES, EURUSD 1h and GOOG 1D (678, 776, 946-972); no BTC file')
res(p6 + "ref/tests/test_structure.py", 'NO-POST', '-', 'P6 main',
    '_check loads NQ 1h and ES 5m only (898, 950-956)')
res(p6 + "ref/tests/test_sutr_debug.py", 'NO-POST', '-', 'P6 main',
    'the data load is ES 5m (631)')
res(p6 + "ref/tests/test_sutr_forecast.py", 'NO-POST', '-', 'P6 main',
    'ref_crosscheck loads NQ and ES only (306, 346-358)')
res(p6 + "ref/tests/test_sutr_visual.py", 'NO-POST', '-', 'P6 main',
    'the data load is NQ 1h (349)')
res(p6 + "ref/tests/test_r106_engine.py", 'NO-POST', '-', 'P6 main',
    'the data load is NQ 1h (196)')
res(p6 + "ref/tests/test_types.py", 'NO-POST', '-', 'P6 main',
    'no data load; BTC is the preset name (442-483)')
res(p6 + "ref/tests/test_hold.py", 'NO-POST', '-', 'P6 main',
    'synthetic rigs only (3-7, imports 9-31); no data-lab load')
res(p6 + "ref/tests/test_hold_verify.py", 'NO-POST', '-', 'P6 main',
    'synthetic rigs only (10, imports 12-28, 316); no data-lab load')
res(p6 + "ref/tests/hold_proof.py", 'NO-POST', '-', 'P6 main',
    'R-149 synthetic walks; reads only the run files it writes (99)')
res(p6 + "ref/tests/test_lifecycle.py", 'NO-POST', '-', 'P6 main',
    'imports 10-23 are sutr modules only; synthetic fixtures, no loader is called')
res(p6 + "ref/tests/test_liquidity.py", 'NO-POST', '-', 'P6 main',
    'imports 10-26 are sutr modules only; synthetic fixtures (965), no loader is called')
res(p6 + "ref/tests/test_ranking.py", 'NO-POST', '-', 'P6 main',
    'imports 10-29; synthetic fixtures, no loader is called')
res(p6 + "ref/tests/test_signal.py", 'NO-POST', '-', 'P6 main',
    'imports 11-26; synthetic fixtures, no loader is called')
res(p6 + "ref/tests/test_r106_alerts.py", 'NO-POST', '-', 'P6 main',
    'imports 9-26; synthetic fixtures, no loader is called')
res(p6 + "ref/tests/test_r67_export.py", 'NO-POST', '-', 'P6 main',
    'synthetic walk with the BTC preset (50, 248); no data-lab load')
res(p6 + "ref/tests/test_r94_export.py", 'NO-POST', '-', 'P6 main',
    'synthetic walk (53, 131, 161); no data-lab load')
res(p6 + "ref/tests/test_vpdx_export.py", 'NO-POST', '-', 'P6 main',
    'synthetic walk (41, 138-140); reads only the dumps it writes (121)')
res(p6 + "ref/tests/test_vpc3_export.py", 'NO-POST', '-', 'P6 main',
    'synthetic walks and the 20-bar NQ parity fixture (34, 418); no BTC file')
res(p6 + "ref/tests/r120_test_replay.py", 'NO-POST', '-', 'P6 main',
    'synthetic files in a temporary APEX_DATA (575-590, 629); no data-lab load')
res(p6 + "parity/parity.py", 'POST', 'D4b', 'P6 main',
    'compare loads the --candles file of a run and recomputes SUT-R on it (1436-1449); used for BTC 1h datasets')
res(p6 + "runner/p6_run.py", 'POST', 'D4b', 'P6 main',
    'runs the registered commands, BTC 1h among them (suite.json); dry and family runs of preparation included VP-0c on BTC 1h')
res(p6 + "runner/p6_steps.py", 'POST', 'D4b', 'P6 main',
    'step helpers that run tools on the files they are handed (--tool, --data: 57-64, 97-107)')
res(p6 + "runner/tests/test_runner.py", 'POST', 'D4b', 'P6 main',
    'runs p6_run on the registry (193-206, 320); not shown to open no BTC file')
res(p6 + "runner/tests/test_guard_resume.py", 'POST', 'D4b', 'P6 main',
    'runs p6_run --dry-run, whose dry tasks include harness runs on data files (278)')
res(p6 + "runner/tests/test_verify.py", 'POST', 'D4b', 'P6 main',
    'builds the full task list, BTC_1h datasets included (298); not shown to open no BTC file')
res(p6 + "shard/merge.py", 'POST', 'D4b', 'P6 main',
    'joins shard runs; builds and runs the p6_run task list (199)')
res(p6 + "shard/plan.py", 'POST', 'D4b', 'P6 main',
    'builds the p6_run task list for a shard plan (140)')
res(p6 + "shard/ram_case.py", 'POST', 'D4b', 'P6 main',
    'starts p6_run on one shard with a larger memory need for named tasks (53); the runner opens the data')
res(p6 + "shard/fix/merge_dev105.py", 'POST', 'D4b', 'P6 main',
    'starts merge.py join with one more timing left out of the comparison of shared files; the join opens the data')
res(p6 + "shard/sim_split.py", 'POST', 'D4b', 'P6 main',
    'passes its arguments to p6p1_sim.main (130), whose occupancy command reads a chosen data file')
res(p6 + "shard/tests/merge_proof.py", 'POST', 'D4b', 'P6 main',
    'runs merge.py join over a shard plan (66-69)')
res(p6 + "shard/tests/test_shard.py", 'POST', 'D4b', 'P6 main',
    'runs p6_run and merge.py; the loads seen are ES 5m (141-144), BTC not shown absent')
res(p6 + "sim/p6p1_sim.py", 'POST', 'D4b', 'P6 main',
    'occupancy --symbol/--tf/--bars runs SUT-R on a chosen data-lab file (262-289); the other commands are synthetic')
res(p6 + "rt/rt.py", 'POST', 'D4b', 'P6 main',
    '--data-lab allows any data-lab series (368, 243); no stored preparation output of it exists')
res(p6 + "rt/rt_dol.py", 'POST', 'D4b', 'P6 main',
    'reads SUT-R dumps of whatever data run_plain was given (3)')
res(p6 + "tools/start_point_check.py", 'POST', 'D4b', 'P6 main',
    'run files and --ohlc are command-line arguments (3045); the runner feeds it BTC runs')
res(p6 + "sim/tests/test_sim.py", 'NO-POST', '-', 'P6 main',
    'synthetic streams; occupancy appears only as hand-written JSON (306-359)')
res(p6 + "rt/tests/test_rt.py", 'NO-POST', '-', 'P6 main',
    'synthetic series; the data-lab path used is a file that does not exist, to test the refusal (488)')
res(p6 + "rt/tests/test_rt_dol.py", 'NO-POST', '-', 'P6 main',
    'synthetic; the data-lab path appears only in a refusal test (527)')
res(p6 + "vpc2/vpc2.py", 'NO-POST', '-', 'P6 main',
    'writes its own synthetic bars and refuses paths inside the data lab (18, 442, 664-673)')
res(p6 + "vpc2/tests/test_vpc2.py", 'NO-POST', '-', 'P6 main',
    'synthetic only (3); the data-lab path is used to test the refusal (262)')
res(p6 + "vpd/tests/test_vpd.py", 'NO-POST', '-', 'P6 main',
    'synthetic only (2); the data-lab path is used to test a refusal (592)')
res(p6 + "vpd/tests/test_vpd_vpdx.py", 'NO-POST', '-', 'P6 main',
    'synthetic only (2, 364-383)')
res(p6 + "parity/tests/test_parity.py", 'NO-POST', '-', 'P6 main',
    'hand-made reports; no data file is opened (384 names datasets)')
res(p6 + "parity/tests/test_parity_r14.py", 'NO-POST', '-', 'P6 main',
    'synthetic (3, imports 7-15); no data file is named or opened')
res(p6 + "parity/tests/test_parity_r15.py", 'NO-POST', '-', 'P6 main',
    'synthetic bars with the BTC preset (71)')
res(p6 + "parity/both_controls.py", 'NO-POST', '-', 'P6 main',
    'one stress scenario; refuses any whose source is not synthetic')
res(p6 + "parity/tests/test_parity_both.py", 'NO-POST', '-', 'P6 main',
    'hand-made numbers (2, 13-15); no data file is named or opened')
res(p6 + "parity/tests/test_parity_titles.py", 'NO-POST', '-', 'P6 main',
    'synthetic (2, imports 10-25); no data file is named or opened')
res(p6 + "parity/tests/test_probe2.py", 'NO-POST', '-', 'P6 main',
    'runs PineTS on a synthetic s.csv it writes (255)')
res(p6 + "tools/tests/test_start_point_adversarial.py", 'NO-POST', '-', 'P6 main',
    'synthetic run records and bars (lines 5, 31-41); no data-lab file is named or opened')
res(p6 + "tools/tests/test_start_point_check.py", 'NO-POST', '-', 'P6 main',
    'synthetic run records and bars (lines 4, 115); no data-lab file is named or opened')
res(p6 + "tools/tests/test_start_point_dol.py", 'NO-POST', '-', 'P6 main',
    'synthetic run records and bars (lines 5, 32); no data-lab file is named or opened')
res(p6 + "tools/tests/test_start_point_hold.py", 'NO-POST', '-', 'P6 main',
    'synthetic run records and bars (lines 5, 639); no data-lab file is named or opened')
res(p6 + "tools/tests/test_start_point_readings.py", 'NO-POST', '-', 'P6 main',
    'synthetic run records and bars (lines 3, 8-21); no data-lab file is named or opened')
res(p6 + "tools/tests/test_start_point_ring.py", 'NO-POST', '-', 'P6 main',
    'synthetic run records and bars (lines 5, 15-34); no data-lab file is named or opened')
res(p6 + "tools/tests/test_start_point_store.py", 'NO-POST', '-', 'P6 main',
    'synthetic run records and bars (lines 3, 8-25); no data-lab file is named or opened')


# ================================================================================================ classification
def tags_of(e):
    return [d.strip() for d in e["ds"].split("/") if d.strip() not in ("", "-")]


def bad_tags():
    return [(e["exp"], e["pass_"], d) for e in E for d in tags_of(e) if d not in TAGS]


RANK = {"FRESH": 0, "DESCRIPTIVE-ONLY": 1, "FITTED": 2}


def classify():
    """tag -> dict(cls, own, via, entries). FIT/DECIDE anywhere => FITTED; only DESC => DESCRIPTIVE-ONLY; none => FRESH.
    A window with an EQUIV partner takes the stricter of its own class and the partner's."""
    by = defaultdict(list)
    for e in E:
        for d in tags_of(e):
            if d in TAGS:
                by[d].append(e)
    own = {}
    for w in TAGS:
        es = by.get(w, [])
        own[w] = "FITTED" if any(x["use"] in ("FIT", "DECIDE") for x in es) else ("DESCRIPTIVE-ONLY" if es else "FRESH")
    out = {}
    for w in TAGS:
        c, via = own[w], []
        for q in EQUIV.get(w, []):
            via.append(f"{q}: {own[q]}")
            if RANK[own[q]] > RANK[c]:
                c = own[q]
        out[w] = dict(cls=c, own=own[w], via=via, entries=by.get(w, []))
    return out


def basis(entries):
    seen = []
    for x in entries:
        if x["use"] in ("FIT", "DECIDE"):
            k = f"{x['exp']} {x['pass_']} ({x['use']})"
            if k not in seen:
                seen.append(k)
    return ", ".join(seen) or "-"


# ================================================================================================ cross-checks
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
            rs = RESOLVE.get(r["rel"])
            out.append(dict(file=r["rel"], experiment=r["experiment"], pass_=r["pass_"], kind=r["kind"],
                            sources=why, lab_ids=ids, dynamic=dyn, resolution=rs,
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
    parts = []
    for w, pid, name, span in WINDOWS:
        c = cls[w]
        extra = f" (own entries: {c['own']}; same market window as {', '.join(c['via'])})" if c["via"] else ""
        parts.append(f"#### {w} ({pid}) · {name} · {span} → **{c['cls']}**{extra}\n")
        if c["entries"]:
            rows = [(x["exp"], x["pass_"], x["inst"], x["win"], x["use"], x["ev"], x["note"]) for x in c["entries"]]
            parts.append(md_table(rows, ["exp", "pass", "series", "rows read", "use", "evidence", "note"]))
        else:
            parts.append("_No pass read this window._\n")
    blocks["DATASET_TABLES"] = "\n".join(parts)
    parts = []
    for w, name, span in OTHER:
        c = cls[w]
        extra = f" (own entries: {c['own']}; same market window as {', '.join(c['via'])})" if c["via"] else ""
        parts.append(f"#### {w} · {name} · {span} → **{c['cls']}**{extra}\n")
        if c["entries"]:
            rows = [(x["exp"], x["pass_"], x["inst"], x["win"], x["use"], x["ev"], x["note"]) for x in c["entries"]]
            parts.append(md_table(rows, ["exp", "pass", "series", "rows read", "use", "evidence", "note"]))
        else:
            parts.append("_No pass read this window._\n")
    blocks["OTHER_TABLES"] = "\n".join(parts)
    rows = [(w, pid, name, span, cls[w]["cls"], basis(cls[w]["entries"]) if cls[w]["own"] == "FITTED" else
             ("via " + ", ".join(cls[w]["via"]) if cls[w]["via"] and cls[w]["cls"] == "FITTED" else "-"))
            for w, pid, name, span in WINDOWS]
    rows += [(w, "-", name, span, cls[w]["cls"], basis(cls[w]["entries"]) if cls[w]["own"] == "FITTED" else
              ("via " + ", ".join(cls[w]["via"]) if cls[w]["via"] and cls[w]["cls"] == "FITTED" else "-"))
             for w, name, span in OTHER]
    blocks["CLASS_SUMMARY"] = md_table(rows, ["window", "plan id", "data", "span", "class",
                                              "fitted or decided by (exp pass, use)"])
    fresh = [(w, name, span, cls[w]["cls"]) for w, _, name, span in WINDOWS if cls[w]["cls"] != "FITTED"]
    fresh += [(w, name, span, cls[w]["cls"]) for w, name, span in OTHER if cls[w]["cls"] != "FITTED"]
    blocks["FRESH_LIST"] = md_table(fresh, ["window", "data", "span", "class"]) if fresh else "None.\n"
    rows = []
    for f in sorted(fresh_readers(recs), key=lambda x: x["file"]):
        rs = f["resolution"] or dict(status="UNRESOLVED (counted as a touch)", windows="?", entry="?", why="")
        rows.append((f["file"].replace("apex/validation/python/", "…/"), f["experiment"], f["pass_"],
                     ", ".join(f["sources"]) + ("; " if f["sources"] and f["lab_ids"] else "") + ", ".join(f["lab_ids"]) +
                     (" (+ dynamic id)" if f["dynamic"] else ""),
                     rs["status"], rs["windows"], rs["entry"], rs["why"]))
    blocks["FRESH_READERS"] = md_table(rows, ["file", "exp", "pass", "flag (candidate-fresh files; lab ids)", "resolution",
                                              "post-cut windows", "entry", "evidence (file:line)"])
    unc = coverage(recs)
    blocks["UNCOVERED"] = (md_table(unc, ["file", "exp", "pass", "source"]) if unc else
                           "None: every (experiment, source) pair found by the scan is covered by a curated entry.\n")
    n = defaultdict(int)
    for r in recs.values():
        n[r["scope"]] += 1
    st = [(k, v) for k, v in sorted(n.items())]
    st.append(("total", len(recs)))
    fr = fresh_readers(recs)
    st.append(("candidate-fresh readers (cross-check b)", len(fr)))
    st.append(("  of which unresolved", sum(1 for f in fr if f["resolution"] is None)))
    st.append(("uncovered (experiment, source) pairs (cross-check a)", len(unc)))
    st.append(("unknown window tags (cross-check c)", len(bad_tags())))
    st.append(("generated (UTC)", dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")))
    if sweep:
        st.append(("scratchpad sweep (token only, outside the repository)",
                   f"{sweep['files_scanned']} files, {len(sweep['hits'])} hits"))
    blocks["SCAN_STATS"] = md_table(st, ["scope", "files"])
    if sweep:
        hh = sorted({(h[0], h[1], h[2][:110]) for h in sweep["hits"]})
        blocks["SWEEP"] = md_table(hh[:120], ["scratchpad file", "line", "text"]) + (
            f"\n({len(hh)} hits; first 120 shown; full list in out/data_touch_scan.json.)\n" if len(hh) > 120 else "")
    else:
        blocks["SWEEP"] = "_Sweep not run (pass --scratchpad DIR)._\n"
    return blocks


def write_inventory(recs, path):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "scope", "experiment", "pass", "kind", "lines", "sha256_12", "direct_sources",
                    "reach_sources", "reach_lab_ids", "imports_resolved", "date_literals", "date_filters",
                    "fresh_resolution"])
        for p in sorted(recs):
            r = recs[p]
            dl = sorted({d for _, d, _ in r.get("dates", [])})
            dfl = [f"{a}:{b}:{c[:70]}" for a, b, c in r.get("date_filters", [])]
            rs = RESOLVE.get(r["rel"])
            w.writerow([r["rel"], r["scope"], r["experiment"], r["pass_"], r["kind"], r["lines"], r["sha256"][:12],
                        ";".join(r["direct"]), ";".join(r["reach"]), ";".join(r["reach_ids"]),
                        ";".join(os.path.relpath(q, APEX) for _, q in r["deps"])[:400],
                        ";".join(dl)[:300], " | ".join(dfl)[:600],
                        f"{rs['status']} {rs['windows']}" if rs else ""])


def update_md(path, blocks):
    with open(path) as fh:
        txt = fh.read()
    missing = []
    for k, v in blocks.items():
        rx = re.compile(r"(<!-- BEGIN AUTO:%s -->\n).*?(<!-- END AUTO:%s -->)" % (k, k), re.S)
        if rx.search(txt):
            txt = rx.sub(lambda m: m.group(1) + v.rstrip("\n") + "\n" + m.group(2), txt)
        else:
            missing.append(k)
    with open(path, "w") as fh:
        fh.write(txt)
    return missing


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
    cls = classify()
    fr = fresh_readers(recs)
    unc = coverage(recs)
    unresolved = [f for f in fr if f["resolution"] is None]
    stale = sorted(set(RESOLVE) - {f["file"] for f in fr})
    btags = bad_tags()
    dump = {p: {k: v for k, v in r.items() if k not in ("strings",)} for p, r in recs.items()}
    with open(os.path.join(outd, "data_touch_scan.json"), "w") as fh:
        json.dump(dict(generated_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                       files=dump, sweep=sweep, entries=E, resolutions=RESOLVE,
                       classes={k: v["cls"] for k, v in cls.items()}), fh, indent=1, default=str)
    print(f"scanned {len(recs)} files; candidate-fresh readers {len(fr)} (unresolved {len(unresolved)}); "
          f"uncovered pairs {len(unc)}; unknown window tags {len(btags)}")
    for w, pid, name, span in WINDOWS:
        print(f"  {w:5s} {cls[w]['cls']:17s} {name} ({span})")
    for w, name, span in OTHER:
        print(f"  {w:6s} {cls[w]['cls']:17s} {name[:70]} ({span})")
    if cmd == "report":
        write_inventory(recs, os.path.join(HERE, "data_touch_inventory.csv"))
        md = os.path.join(HERE, "DATA_TOUCH.md")
        if os.path.exists(md):
            miss = update_md(md, auto_blocks(recs, sweep))
            if miss:
                print("DATA_TOUCH.md has no AUTO block for:", ", ".join(miss))
    for u in unc:
        print("UNCOVERED", *u)
    for f in unresolved:
        print("UNRESOLVED", f["file"], f["sources"], f["lab_ids"], "dyn" if f["dynamic"] else "")
    for s in stale:
        print("STALE-RESOLVE (no longer flagged by the scan)", s)
    for b in btags:
        print("UNKNOWN-TAG", *b)
    if cmd == "scan":
        for f in fr:
            rs = f["resolution"]
            print("FRESH-SOURCE", f["file"], rs["status"] if rs else "UNRESOLVED", f["sources"], f["lab_ids"],
                  "dyn" if f["dynamic"] else "")
    bad = [u for u in unc if u[3] in CANDIDATE_FRESH or u[3] == "LAB"]
    if cmd in ("check", "report") and (bad or unresolved or btags):
        print(f"FAIL: {len(bad)} uncovered candidate-fresh/data-lab pairs, {len(unresolved)} unresolved candidate-fresh "
              f"readers, {len(btags)} unknown window tags")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
