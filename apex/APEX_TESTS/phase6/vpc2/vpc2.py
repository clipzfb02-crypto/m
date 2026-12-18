#!/usr/bin/env python3
"""vpc2: VP-C2 constructed-input fixtures for SUT-P (Phase 6 gap G9).

    $PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py --pine PINE --out OUT.json [--jobs 3] [--only primary|H60_1h,H5_4h,...]
    $PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py --pine PINE --out OUT.json --dry-run     # the runner's dry form
    $PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py --list                                    # print the fixture table

VP §3.1 VP-C2 (frozen head), as amended by DEV-56 (R-106, DOL only: "VP-C2 without the break-even example"):
    "formulas implemented as specified | constructed-input debug runs in SUT-P compared with EX values:
     p0(d, 60) = 0.5 at d = 3.265; RESEARCH curve (lvr 0) crosses 0.5 at 3.397; d_app(60) = 0.33·60^0.57 = 3.405;
     turning point d* = 0.0485; u(v) at n = 5,180, deff 5 gives u/n = 0.0500; [BE example: struck by DEV-56];
     W_blk, B_max and pending bounds of EX-21; ETA50 grid | every value within 1e-6 relative".

How a fixture runs. SUT-P is the .pine given by --pine (the S20 release candidate in Phase 6; the S12 snapshot
`phase5/snapshots/S12.pine` until then). The tool never edits it: a probe block is APPENDED at run time (VP §1.3's
probe convention), the joined text is run in PineTS 0.13.1 through `apex/validation/pine/run_pinets.mjs --append`,
and the probe evaluates the script's OWN functions, constants and per-run globals on constructed inputs on the last
bar. The bars are a seeded synthetic walk written by this tool (no file under apex/validation/data/ is opened: VP
§2.2, phase6/DATA_TOUCH.md). The per-run geometry of EX-21 (S_p, W_cal, W_blk, B_max, the pending bound) is read
from the script's globals after a run per (H, chart TF) with the H and W_cal inputs set by title.

The EX values come from apex/APEX_TESTS/math/apex_math_reference.py (the program that prints
apex_math_examples.out.txt, the EX source) imported as a module: each SUT-P value is compared with the
full-precision reference value at 1e-6 relative (integers exactly), and, where the VP prints a rounded value, the
SUT-P value rounded to the printed decimals must equal it too.

Exit status (runner plug-in contract, runner/README.md): 0 = VP-C2 PASS; 1 = FAIL; 3 = NOT RUN (no .pine, no node);
4 = usage or harness error (a PineTS run that did not finish). The --out JSON holds
{"families": {"VP-C2": status}} plus the full report; a Markdown copy is written next to it (OUT.md).
A dry run (--dry-run) runs the same synthetic fixtures (nothing here reads real data) and labels the report
"DRY RUN, not a Phase 6 result".
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime
import hashlib
import json
import math
import os
import platform
import random
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
P6 = os.path.join(ROOT, "apex", "APEX_TESTS", "phase6")
MATH_DIR = os.path.join(ROOT, "apex", "APEX_TESTS", "math")
MATH_REF = os.path.join(MATH_DIR, "apex_math_reference.py")
MATH_OUT = os.path.join(MATH_DIR, "apex_math_examples.out.txt")
RUN_PINETS = os.path.join(ROOT, "apex", "validation", "pine", "run_pinets.mjs")
DATA_DIR = os.path.join(ROOT, "apex", "validation", "data")
VP_PATH = os.path.join(ROOT, "apex", "APEX_KNOWLEDGE_BASE", "33_VALIDATION", "VALIDATION_PLAN.md")
PREREG = os.path.join(P6, "prereg.sha256")
DEFAULT_PINE = os.path.join(ROOT, "apex", "APEX_TESTS", "phase5", "snapshots", "S12.pine")
VERSION = "1.0"
TOL_REL = 1e-6                                   # VP-C2 pass rule: every value within 1e-6 relative
FAMILY = "VP-C2"
PASS, FAIL, NOT_RUN, ERROR, MISSING = "PASS", "FAIL", "NOT RUN", "ERROR", "MISSING"
OOS = "OUT OF SCOPE (DEV-56)"
DRY_LABEL = "DRY RUN, not a Phase 6 result"
RC_PASS, RC_FAIL, RC_NOT_RUN, RC_ERROR = 0, 1, 3, 4
PLOT_PREFIX = "VPC2|"

if MATH_DIR not in sys.path:
    sys.path.insert(0, MATH_DIR)
import apex_math_reference as MR  # noqa: E402  (the EX source: formulas only, `math` module, no data)


# ------------------------------------------------------------------------------------------------ SUT-P bindings
# The identifiers the probe reads, as the S12 snapshot names them (BUILD_PLAN S10, S12; MATH F-28, F-29, F-35, F-47,
# F-48, §A8). A later .pine that renames one must update this table, never the probe's arithmetic. Each entry:
# name -> "fn" (a global function `name(...) =>`) or "var" (a global variable or constant).
BINDINGS: Dict[str, str] = {
    "f_p0": "fn", "f_pPrior": "fn", "f_calU": "fn", "f_eta50": "fn",
    "CELL_NONE": "var", "CELL_RES": "var", "PR_B1": "var", "PR_B2": "var", "ETA_GT120": "var",
    "H": "var", "H_SP": "var", "H_DAPP": "var", "CAL_W": "var", "CAL_BD": "var", "CAL_WBLK": "var", "CAL_BMAX": "var",
    "CAL_QMAX": "var",
}
# Input titles (ARCH §17.5; S12 group ① and ⑪). The options are the S12 option strings.
IN_H, IN_STYLE, IN_WCMODE, IN_WCIN = "Horizon", "Trading Style", "Calibration Window", "Window Bars"
H_GRID_ALL = [5, 10, 20, 40, 60, 80, 100, 120]               # EX-21 / EX-12 rows (Custom 5 and 10, then the grid)
TFS = [("1m", 1, 1440), ("5m", 5, 288), ("15m", 15, 96), ("1h", 60, 24), ("4h", 240, 6)]   # EX-21 columns
TF_MIN = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1D": 1440}
TF_ARG = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "4h": "240", "1D": "D"}
BPD = {"1m": 1440, "5m": 288, "15m": 96, "1h": 24, "4h": 6, "1D": 1}


def h_inputs(H: int) -> Dict[str, str]:
    """The input set that makes the script's H equal H (5 and 10 need the Custom style; S12 `hIn`)."""
    if H in (5, 10):
        return {IN_STYLE: "Custom", IN_H: f"{H} (Custom style)"}
    return {IN_H: str(H)}


# ------------------------------------------------------------------------------------------------ fixtures
@dataclass
class Config:
    """One PineTS run: chart TF and the inputs. `primary` also evaluates the function-level fixtures."""
    cid: str
    tf: str
    H: int
    wcal_custom: Optional[int] = None
    primary: bool = False

    def inputs(self) -> Dict[str, Any]:
        d: Dict[str, Any] = dict(h_inputs(self.H))
        if self.wcal_custom is not None:
            d[IN_WCMODE] = "Custom"
            d[IN_WCIN] = int(self.wcal_custom)
        return d


@dataclass
class Item:
    """One compared value.
    expr: the Pine expression the probe evaluates on the last bar (may call a generated helper);
    need: SUT-P identifiers it reads; ref: the full-precision EX reference (None = na expected);
    printed: (value, decimals) as the VP or EX prints it, or None; kind: "float" (1e-6 rel) or "int" (exact);
    binding: True = a VP-C2 pass-rule value, False = reported only (an EX line next to it, not listed in the VP row)."""
    iid: str
    vp: str
    what: str
    expr: str
    need: Tuple[str, ...]
    ref: Optional[float]
    cfg: str
    kind: str = "float"
    printed: Optional[Tuple[float, int]] = None
    binding: bool = True
    helper: Optional[str] = None


C_P0 = MR.Phi_inv(0.75) * MR.SIGMA1          # p0(d, h) = 0.5  <=>  d = Φ⁻¹(0.75)·σ1·√h  (EX-02, EX-12)


def ref_eta50(d: Optional[float]) -> Optional[int]:
    """ETA50 of SUT-P's spec (MATH F-35): smallest grid H' with p0(d~, H') >= 0.5 on d~ = clamp(d, 0.25, 6); 999 for
    "> 120 bars"; na for na. apex_math_reference.eta50 takes d~ (it does not clamp), so the clamp is applied here."""
    if d is None:
        return None
    r = MR.eta50(min(max(d, 0.25), 6.0))
    return 999 if r is None else int(r)


def bisect_helper(name: str, expr_x: str, lo: float, hi: float, iters: int = 80) -> str:
    """A probe helper: bisection for the 0.5 crossing of a decreasing SUT-P function (the reference's `crossing`
    rule: f(mid) >= 0.5 -> lo = mid). The search is harness code; every value it compares is SUT-P's."""
    return (f"{name}() =>\n"
            f"    float lo = {lo!r}\n"
            f"    float hi = {hi!r}\n"
            f"    for i = 1 to {iters}\n"
            f"        float x = 0.5 * (lo + hi)\n"
            f"        if {expr_x} >= 0.5\n"
            f"            lo := x\n"
            f"        else\n"
            f"            hi := x\n"
            f"    0.5 * (lo + hi)\n")


def mono_helper(name: str, expr_x: str, lo: float = 0.25, hi: float = 6.0, n: int = 1000) -> str:
    """A probe helper: the number of grid steps on [lo, hi] (n + 1 points) where the SUT-P function does not
    strictly decrease."""
    return (f"{name}() =>\n"
            f"    int bad = 0\n"
            f"    float prev = na\n"
            f"    for i = 0 to {n}\n"
            f"        float x = {lo!r} + {hi - lo!r} * i / {float(n)!r}\n"
            f"        float p = {expr_x}\n"
            f"        if i > 0 and p >= prev\n"
            f"            bad += 1\n"
            f"        prev := p\n"
            f"    bad\n")


def build_configs(full: bool = True) -> List[Config]:
    cfgs = [Config("H60_1h", "1h", 60, primary=True)]
    if not full:
        return cfgs
    for H in H_GRID_ALL:
        for tf, _m, _b in TFS:
            cid = f"H{H}_{tf}"
            if cid != "H60_1h":
                cfgs.append(Config(cid, tf, H))
    cfgs.append(Config("H5_4h_W20000", "4h", 5, wcal_custom=20000))
    cfgs.append(Config("H5_1D_W20000", "1D", 5, wcal_custom=20000))
    return cfgs


def build_items(configs: Sequence[Config]) -> List[Item]:
    """The fixture table. Binding items are the VP-C2 row's values (DEV-56: no BE example); the others are the EX
    lines around them (reported, never part of the verdict: VP §5 rule 1, no pass rule is added after the freeze)."""
    items: List[Item] = []
    P = "H60_1h"
    # 1 · p0(d, 60) = 0.5 at d = 3.265 (EX-02; MATH F-28). Production path: f_pPrior in the NONE cell reads the run's H.
    r60 = MR.crossing(lambda d: MR.p0(d, 60))
    items.append(Item("p0_root_H60", "p₀(d, 60) = 0.5 at d = 3.265", "d where SUT-P's NONE-cell prior crosses 0.5 (H = 60)",
                      "vpc2_root_p0none()", ("f_pPrior", "CELL_NONE"), r60, P, printed=(3.265, 3),
                      helper=bisect_helper("vpc2_root_p0none", "f_pPrior(x, 0.0, CELL_NONE, -1)", 0.25, 6.0)))
    items.append(Item("p0_at_root_H60", "p₀(d, 60) = 0.5 at d = 3.265", "SUT-P f_pPrior(NONE) at the reference crossing",
                      f"f_pPrior({r60!r}, 0.0, CELL_NONE, -1)", ("f_pPrior", "CELL_NONE"), MR.p0(r60, 60), P,
                      printed=(0.5, 3)))
    for h in H_GRID_ALL:                                   # EX-02's other rows: f_p0 with its own h argument
        if h == 60:
            continue
        rh = MR.crossing(lambda d, h=h: MR.p0(d, h), lo=0.01, hi=10.0)
        items.append(Item(f"p0_root_H{h}", "EX-02 (extra)", f"d where SUT-P f_p0(d, {h}) crosses 0.5",
                          f"vpc2_root_p0_{h}()", ("f_p0",), rh, P, printed=(round(C_P0 * math.sqrt(h), 3), 3),
                          binding=False, helper=bisect_helper(f"vpc2_root_p0_{h}", f"f_p0(x, {h})", 0.01, 10.0)))
    # 2 · RESEARCH curve (lvr 0) crosses 0.5 at 3.397 (EX-03/EX-04; MATH F-29). Production path: f_pPrior, RESEARCH cell.
    rr0 = MR.crossing(lambda d: MR.p_curve(d, 0.0))
    items.append(Item("res_root_lvr0", "RESEARCH curve (lvr 0) crosses 0.5 at 3.397",
                      "d where SUT-P's RESEARCH-cell prior crosses 0.5 (lvr 0)", "vpc2_root_res0()",
                      ("f_pPrior", "CELL_RES"), rr0, P, printed=(3.397, 3),
                      helper=bisect_helper("vpc2_root_res0", "f_pPrior(x, 0.0, CELL_RES, -1)", 0.25, 6.0)))
    items.append(Item("res_at_root_lvr0", "RESEARCH curve (lvr 0) crosses 0.5 at 3.397",
                      "SUT-P f_pPrior(RESEARCH, lvr 0) at the reference crossing",
                      f"f_pPrior({rr0!r}, 0.0, CELL_RES, -1)", ("f_pPrior", "CELL_RES"), MR.p_curve(rr0, 0.0), P,
                      printed=(0.5, 3)))
    for tag, lv in (("m03", -0.3), ("p03", 0.3)):          # EX-04's other two lvr rows
        rl = MR.crossing(lambda d, lv=lv: MR.p_curve(d, lv))
        items.append(Item(f"res_root_lvr{tag}", "EX-04 (extra)", f"d where SUT-P's RESEARCH prior crosses 0.5 (lvr {lv:+.1f})",
                          f"vpc2_root_res{tag}()", ("f_pPrior", "CELL_RES"), rl, P, printed=(round(rl, 3), 3),
                          binding=False,
                          helper=bisect_helper(f"vpc2_root_res{tag}", f"f_pPrior(x, {lv!r}, CELL_RES, -1)", 0.25, 6.0)))
    for d, want in ((0.25, 0.9354), (6.0, 0.2896)):         # EX-03 band edges
        items.append(Item(f"res_edge_{d:g}", "EX-03 (extra)", f"SUT-P RESEARCH prior at d = {d:g}, lvr 0",
                          f"f_pPrior({d!r}, 0.0, CELL_RES, -1)", ("f_pPrior", "CELL_RES"), MR.p_curve(d, 0.0), P,
                          printed=(want, 4), binding=False))
    # 3 · d_app(H) = 0.33·H^0.57 (EX-04; ARCH §17.3): the run's global H_DAPP. H = 60 binds; the other H report.
    for c in configs:
        if c.wcal_custom is None and (c.tf == "1h"):
            items.append(Item(f"dapp_H{c.H}", "d_app(60) = 0.33·60^0.57 = 3.405" if c.H == 60 else "EX-04 (extra)",
                              f"SUT-P H_DAPP at H = {c.H}", "H_DAPP", ("H_DAPP",), MR.d_app(c.H), c.cid,
                              printed=(round(MR.d_app(c.H), 3), 3), binding=(c.H == 60)))
    # 4 · turning point d* = exp(−β1/(2β2)) of the RESEARCH curve (EX-03), from SUT-P's own coefficients
    b = MR.RESEARCH
    dstar = math.exp(-b["b1"] / (2 * b["b2"]))
    items.append(Item("dstar", "turning point d* = 0.0485", "exp(−PR_B1/(2·PR_B2)) from SUT-P's RESEARCH constants",
                      "math.exp(-PR_B1 / (2.0 * PR_B2))", ("PR_B1", "PR_B2"), dstar, P, printed=(0.0485, 4)))
    items.append(Item("res_monotone", "EX-03 (extra): d* < 0.25 ⇒ monotone on the band",
                      "grid steps on [0.25, 6] (1,001 points) where SUT-P's RESEARCH prior does not strictly decrease",
                      "vpc2_mono_res()", ("f_pPrior", "CELL_RES"), 0, P, kind="int", binding=False,
                      helper=mono_helper("vpc2_mono_res", "f_pPrior(x, 0.0, CELL_RES, -1)")))
    # 5 · u(v) at n = 5,180, deff 5: v = deff·n·p(1−p) with p(1−p) = 0.21 (EX-19), u/n = 0.0500 (ARCH §10.5, MATH §A8)
    n, deff, pq = 5180, 5, 0.21
    v = deff * n * pq
    items.append(Item("u_over_n_5180", "u(v) at n = 5,180, deff 5 gives u/n = 0.0500",
                      "SUT-P f_calU(5·5180·0.21) / 5180", f"f_calU({float(deff)!r} * {float(n)!r} * {pq!r}) / {float(n)!r}",
                      ("f_calU",), MR.u_cs(v) / n, P, printed=(0.05, 4)))
    for vv, want in ((10, 11.56), (100, 30.38), (1000, 103.50), (5439, 258.80), (10000, 359.35)):
        items.append(Item(f"u_{vv}", "EX-19 (extra)", f"SUT-P f_calU({vv})", f"f_calU({float(vv)!r})", ("f_calU",),
                          MR.u_cs(vv), P, printed=(want, 2), binding=False))
    items.append(Item("u_neg", "EX-19 (extra): v floored at 0", "SUT-P f_calU(-5) = u(0)", "f_calU(-5.0)", ("f_calU",),
                      MR.u_cs(0.0), P, binding=False))
    items.append(Item("u_na", "EX-19 (extra): na in, na out", "SUT-P f_calU(na)", "f_calU(na)", ("f_calU",), None, P,
                      binding=False))
    # 6 · W_blk, B_max and pending bounds of EX-21 (MATH F-47, F-48; ARCH §10.4; R-40): the run's globals
    for c in configs:
        wc = c.wcal_custom
        tag = f"H = {c.H}, {c.tf}" + (f", W_cal input {wc:,}" if wc else "")
        bpd = BPD[c.tf]
        items.append(Item(f"wblk_{c.cid}", "W_blk of EX-21", f"SUT-P CAL_WBLK ({tag})", "CAL_WBLK", ("CAL_WBLK",),
                          float(MR.W_blk(c.H, bpd, wc)), c.cid, kind="int"))
        items.append(Item(f"bmax_{c.cid}", "B_max of EX-21", f"SUT-P CAL_BMAX ({tag})", "CAL_BMAX", ("CAL_BMAX",),
                          float(MR.B_max(c.H, bpd, wc)), c.cid, kind="int"))
        items.append(Item(f"qmax_{c.cid}", "pending bound of EX-21", f"SUT-P CAL_QMAX ({tag})", "CAL_QMAX",
                          ("CAL_QMAX",), float(MR.pending_bound(c.H)), c.cid, kind="int"))
        items.append(Item(f"sp_{c.cid}", "EX-21 (extra): S_p", f"SUT-P H_SP ({tag})", "H_SP", ("H_SP",),
                          float(MR.S_p(c.H)), c.cid, kind="int", binding=False))
        items.append(Item(f"wcal_{c.cid}", "EX-21 (extra): W_cal", f"SUT-P CAL_W ({tag})", "CAL_W", ("CAL_W",),
                          float(wc if wc else MR.W_cal(c.H)), c.cid, kind="int", binding=False))
        items.append(Item(f"floats_{c.cid}", "EX-21 (extra): B_max·144 ≤ 36,432", f"SUT-P CAL_BMAX·144 ({tag})",
                          "CAL_BMAX * 144", ("CAL_BMAX",), float(MR.B_max(c.H, bpd, wc) * 144), c.cid, kind="int",
                          binding=False))
    # 7 · ETA50 grid (EX-12; MATH F-35; R-63). "ETA50 grid" is read as the mapping of d~ onto the grid {5, ..., 120}:
    # the six EX-12 rows, a straddle of every grid edge (EX-12's rule H′ ≥ (d/0.42156)²) and the clamp all bind;
    # the na case and the "> 120" code report.
    for d in (0.4, 1.0, 1.8, 3.0, 4.6, 4.7):
        items.append(Item(f"eta50_{d:g}", "ETA50 grid (EX-12)", f"SUT-P f_eta50({d:g})", f"f_eta50({d!r})",
                          ("f_eta50",), float(ref_eta50(d)), P, kind="int"))
    for h in H_GRID_ALL:
        edge = C_P0 * math.sqrt(h)
        for sgn, tag in ((-1, "lo"), (1, "hi")):
            d = edge * (1 + sgn * 1e-4)
            if 0.25 <= d <= 6.0:
                items.append(Item(f"eta50_edge{h}_{tag}", "ETA50 grid: edge straddle (EX-12 rule)",
                                  f"SUT-P f_eta50 at the H′ = {h} edge ×(1{sgn:+d}e-4) = {d:.6f}", f"f_eta50({d!r})",
                                  ("f_eta50",), float(ref_eta50(d)), P, kind="int"))
    for d in (0.1, 6.0, 7.5):
        items.append(Item(f"eta50_clamp_{d:g}", "ETA50 grid: d~ = clamp(d, 0.25, 6)", f"SUT-P f_eta50({d:g})",
                          f"f_eta50({d!r})", ("f_eta50",), float(ref_eta50(d)), P, kind="int"))
    items.append(Item("eta50_gt120_code", "ETA50 grid (extra): the > 120 code", "SUT-P ETA_GT120", "ETA_GT120",
                      ("ETA_GT120",), 999.0, P, kind="int", binding=False))
    items.append(Item("eta50_na", "ETA50 grid (extra): na in, na out", "SUT-P f_eta50(na)", "f_eta50(na)",
                      ("f_eta50",), None, P, kind="int", binding=False))
    # run sanity (not EX values): the inputs set the H and B_d the item references assume
    for c in configs:
        items.append(Item(f"cfg_H_{c.cid}", "run configuration", f"SUT-P H ({c.cid})", "H", ("H",), float(c.H), c.cid,
                          kind="int", binding=False))
        items.append(Item(f"cfg_BD_{c.cid}", "run configuration", f"SUT-P CAL_BD ({c.cid})", "CAL_BD", ("CAL_BD",),
                          float(BPD[c.tf]), c.cid, kind="int", binding=False))
    ids = [it.iid for it in items]
    assert len(ids) == len(set(ids)), "duplicate item ids"
    return items


OOS_ITEMS = [{"iid": "be_example", "vp": "BE example (CRR 0.03, RR_net 0.81) = 0.553",
              "status": OOS, "reason": "struck from VP-C2 by DEV-56 (R-106: no M22 cost/BE engine in the DOL scope); "
                                       "never run and never counted as a pass"}]


# ------------------------------------------------------------------------------------------------ comparison
def compare(it: Item, got: Optional[float]) -> Tuple[str, str, Optional[float]]:
    """(status, reason, rel_err). float: |got − ref| ≤ 1e-6·|ref| (|got| ≤ 1e-6 when ref = 0), plus the printed
    rounding when given; int: exact; ref None: SUT-P must give na."""
    if it.ref is None:
        return (PASS, "na as expected", None) if got is None else (FAIL, f"expected na, got {got!r}", None)
    if got is None:
        return FAIL, "SUT-P gave na", None
    if not isinstance(got, (int, float)) or isinstance(got, bool) or not math.isfinite(float(got)):
        return FAIL, f"not a finite number: {got!r}", None
    got = float(got)
    ref = float(it.ref)
    rel = abs(got - ref) / abs(ref) if ref != 0 else abs(got - ref)
    if it.kind == "int":
        if got != ref:
            return FAIL, f"expected {ref:g} exactly, got {got!r}", rel
        return PASS, "exact", rel
    if rel > TOL_REL:
        return FAIL, f"relative error {rel:.3e} > {TOL_REL:g}", rel
    if it.printed is not None:
        val, dec = it.printed
        if round(got, dec) != round(val, dec):
            return FAIL, f"rounds to {round(got, dec)} at {dec} decimals, the printed EX value is {val}", rel
    return PASS, f"relative error {rel:.2e}", rel


# ------------------------------------------------------------------------------------------------ the .pine side
def strip_comments(src: str) -> str:
    """Drop // comments outside string literals (line by line; Pine has no block comments)."""
    out = []
    for line in src.splitlines():
        res, q = [], None
        i = 0
        while i < len(line):
            ch = line[i]
            if q:
                res.append(ch)
                if ch == "\\" and i + 1 < len(line):
                    res.append(line[i + 1])
                    i += 2
                    continue
                if ch == q:
                    q = None
            elif ch in "\"'":
                q = ch
                res.append(ch)
            elif ch == "/" and line[i + 1:i + 2] == "/":
                break
            else:
                res.append(ch)
            i += 1
        out.append("".join(res).rstrip())
    return "\n".join(out)


_TYPE = r"(?:(?:simple|series|const)\s+)?(?:int|float|bool|string|color|array<[^>]*>|map<[^>]*>|matrix<[^>]*>|[A-Z]\w*)"


def find_bindings(src: str, names: Sequence[str] = tuple(BINDINGS)) -> Dict[str, bool]:
    """Which binding identifiers the .pine defines at global scope (comments stripped): a function `name(...) =>`
    starting in column 0, or a global variable/constant `[var|varip] [const] [type] name =` in column 0."""
    s = strip_comments(src)
    found = {}
    for nm in names:
        kind = BINDINGS.get(nm, "var")
        if kind == "fn":
            pat = rf"^{re.escape(nm)}\s*\([^\n]*\)\s*=>"
        else:
            pat = rf"^(?:(?:var|varip)\s+)?(?:const\s+)?(?:{_TYPE}\s+)?{re.escape(nm)}\s*=(?!=)"
        found[nm] = re.search(pat, s, flags=re.M) is not None
    return found


def probe_text(items: Sequence[Item], have: Dict[str, bool], cfg: Config) -> Tuple[str, List[Item]]:
    """The appended probe for one run: helpers, then on the last bar one `var float` per item, then one plot per
    item titled VPC2|<iid>. Items whose identifiers are absent are left out (they read MISSING)."""
    mine = [it for it in items if it.cfg == cfg.cid and all(have.get(n, False) for n in it.need)]
    lines = ["", "", "// ── VP-C2 probe (phase6/vpc2/vpc2.py, appended at run time; never shipped, never compiled on TradingView)"]
    for it in mine:
        if it.helper:
            lines.append(it.helper)
    for k, it in enumerate(mine):
        lines.append(f"var float vpc2_v{k} = na")
    lines.append("if barstate.islast")
    for k, it in enumerate(mine):
        lines.append(f"    vpc2_v{k} := {it.expr}")
    if not mine:
        lines.append("    int vpc2_none = 0")
    for k, it in enumerate(mine):
        lines.append(f'plot(vpc2_v{k}, "{PLOT_PREFIX}{it.iid}", display = display.none)')
    return "\n".join(lines) + "\n", mine


def synthetic_bars(tf: str, n: int, seed: int = 20261218) -> List[Dict[str, Any]]:
    """A seeded random walk of n chart bars (UTC, 24x7 grid from Monday 2026-01-05 00:00): synthetic data only."""
    rng = random.Random(f"{seed}:{tf}:{n}")
    step = TF_MIN[tf] * 60_000
    t0 = int(datetime.datetime(2026, 1, 5, tzinfo=datetime.timezone.utc).timestamp() * 1000)
    p, out = 20000.0, []
    for i in range(n):
        o = p
        c = round(o + rng.choice([-1, 1]) * rng.randint(1, 40) * 0.25, 2)
        hi = round(max(o, c) + rng.randint(0, 12) * 0.25, 2)
        lo = round(min(o, c) - rng.randint(0, 12) * 0.25, 2)
        out.append({"open": o, "high": hi, "low": lo, "close": c, "volume": 100 + rng.randint(0, 900),
                    "openTime": t0 + i * step, "closeTime": t0 + (i + 1) * step - 1})
        p = c
    return out


def sha256_file(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def inside_data_lab(path: str) -> bool:
    a = os.path.realpath(path)
    d = os.path.realpath(DATA_DIR)
    return a == d or a.startswith(d + os.sep)


@dataclass
class RunResult:
    cid: str
    ok: bool
    values: Dict[str, Optional[float]] = field(default_factory=dict)
    error: str = ""
    cmd: str = ""
    ms: Optional[float] = None
    warnings: int = 0
    data_sha256: str = ""
    probe_sha256: str = ""
    script_sha256: str = ""


def synthetic_file(work: str, tf: str, bars: int) -> str:
    """Write (once) the synthetic chart file of a TF. run_all creates every file before the parallel runs start."""
    os.makedirs(work, exist_ok=True)
    data = os.path.join(work, f"syn_{tf}_{bars}.json")
    if not os.path.isfile(data):
        tmp = data + f".{os.getpid()}.tmp"
        with open(tmp, "w") as fh:
            json.dump(synthetic_bars(tf, bars), fh)
        os.replace(tmp, data)
    return data


def run_config(cfg: Config, pine: str, probe: str, work: str, node: str, bars: int, timeout: float) -> RunResult:
    os.makedirs(work, exist_ok=True)
    data = synthetic_file(work, cfg.tf, bars)
    probe_path = os.path.join(work, f"probe_{cfg.cid}.pine")
    with open(probe_path, "w") as fh:
        fh.write(probe)
    out = os.path.join(work, f"run_{cfg.cid}.json")
    if os.path.exists(out):
        os.remove(out)
    cmd = [node, RUN_PINETS, "--script", pine, "--data", data, "--tf", TF_ARG[cfg.tf], "--symbol", "BTC",
           "--append", probe_path, "--inputs", json.dumps(cfg.inputs(), sort_keys=True), "--out", out, "--quiet"]
    rr = RunResult(cid=cfg.cid, ok=False, cmd=shlex.join(cmd), data_sha256=sha256_file(data),
                   probe_sha256=sha256_text(probe))
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        rr.error = f"PineTS run timed out after {timeout:.0f} s"
        return rr
    with open(os.path.join(work, f"run_{cfg.cid}.log"), "w") as fh:
        fh.write(p.stdout + p.stderr)
    if p.returncode != 0 or not os.path.isfile(out):
        rr.error = f"run_pinets rc {p.returncode}: {(p.stderr or p.stdout).strip()[-600:]}"
        return rr
    with open(out) as fh:
        res = json.load(fh)
    plots = res.get("plots", {})
    for title, arr in plots.items():
        if title.startswith(PLOT_PREFIX):
            rr.values[title[len(PLOT_PREFIX):]] = arr[-1] if arr else None
    meta = res.get("meta", {})
    rr.ms = meta.get("ms")
    rr.script_sha256 = meta.get("script_sha256", "")
    rr.warnings = sum(int(w.get("count", 0)) for w in res.get("warnings", []))
    rr.ok = True
    return rr


# ------------------------------------------------------------------------------------------------ report
def vp_header() -> Dict[str, Any]:
    h = None
    if os.path.isfile(VP_PATH):
        with open(VP_PATH, "rb") as fh:
            head = b"".join(fh.readlines()[:482])
        h = hashlib.sha256(head).hexdigest()
    pre = None
    if os.path.isfile(PREREG):
        with open(PREREG) as fh:
            first = fh.readline().split()
        pre = first[0] if first else None
    return {"vp_head482_sha256": h, "prereg": pre, "frozen_head_matches": (h == pre) if (h and pre) else None}


def tool_version(cmd: List[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def pinets_version(node: str) -> str:
    pj = os.path.join(ROOT, "apex", "validation", "pine", "node_modules", "pinets", "package.json")
    try:
        with open(pj) as fh:
            return json.load(fh).get("version", "unknown")
    except (OSError, ValueError):
        return "unknown"


def evaluate(items: Sequence[Item], have: Dict[str, bool], runs: Dict[str, RunResult]) -> List[Dict[str, Any]]:
    rows = []
    for it in items:
        row = {"iid": it.iid, "vp": it.vp, "what": it.what, "binding": it.binding, "cfg": it.cfg, "expr": it.expr,
               "ref": it.ref, "printed": list(it.printed) if it.printed else None, "kind": it.kind}
        miss = [n for n in it.need if not have.get(n, False)]
        rr = runs.get(it.cfg)
        if miss:
            row.update(status=MISSING, reason=f"identifier(s) absent in the .pine: {', '.join(miss)}", sutp=None)
        elif rr is None:
            row.update(status=NOT_RUN, reason=f"run {it.cfg} not selected", sutp=None)
        elif not rr.ok:
            row.update(status=ERROR, reason=f"run {it.cfg} failed: {rr.error}", sutp=None)
        elif it.iid not in rr.values:
            row.update(status=ERROR, reason="probe plot absent from the run output", sutp=None)
        else:
            got = rr.values[it.iid]
            st, why, rel = compare(it, got)
            row.update(status=st, reason=why, sutp=got, rel_err=rel)
        rows.append(row)
    # a run whose H or B_d is not the configured one (an input title that no longer matches, say) tested the wrong
    # case: every other value of that run is an ERROR of the harness, never a PASS or a FAIL of SUT-P
    bad_cfg = {r["cfg"]: r for r in rows if r["iid"].startswith("cfg_") and r["status"] not in (PASS, NOT_RUN)}
    for r in rows:
        if r["cfg"] in bad_cfg and not r["iid"].startswith("cfg_") and r["status"] in (PASS, FAIL):
            c = bad_cfg[r["cfg"]]
            r.update(status=ERROR, reason=f"run {r['cfg']} configuration mismatch ({c['iid']}: {c['reason']}); "
                                          f"value {r['sutp']!r} not judged")
    return rows


def verdict(rows: Sequence[Dict[str, Any]], selected_all: bool) -> Tuple[str, str]:
    """VP-C2 = PASS iff every binding item is PASS. MISSING (formula absent) is a FAIL. A harness ERROR makes the
    family ERROR (not a FAIL of SUT-P) unless a binding FAIL is already present. Items not run (--only) make the
    family NOT RUN."""
    b = [r for r in rows if r["binding"]]
    fails = [r for r in b if r["status"] in (FAIL, MISSING)]
    errs = [r for r in b if r["status"] == ERROR]
    nr = [r for r in b if r["status"] == NOT_RUN]
    if fails:
        return FAIL, f"{len(fails)} of {len(b)} binding values fail (first: {fails[0]['iid']}: {fails[0]['reason']})"
    if errs:
        return ERROR, f"{len(errs)} binding values not computed (first: {errs[0]['iid']}: {errs[0]['reason']})"
    if nr or not selected_all:
        return NOT_RUN, f"{len(nr)} binding values not run (partial selection)"
    return PASS, f"all {len(b)} binding values within {TOL_REL:g} relative (integers exact)"


def write_md(rep: Dict[str, Any], path: str) -> None:
    h = rep["header"]
    L = [f"# VP-C2 constructed-input fixtures: {rep['families'][FAMILY]}", ""]
    if rep.get("dry_run"):
        L += [f"**{DRY_LABEL}.**", ""]
    L += [f"- Verdict: **{rep['families'][FAMILY]}**: {rep['reason']}",
          f"- SUT-P: `{h['pine']}` sha256 `{h['pine_sha256']}`",
          f"- PineTS {h['pinets']}, node {h['node']}, Python {h['python']}; run_pinets.mjs `{h['run_pinets_sha256'][:12]}…`;"
          f" vpc2.py `{h['vpc2_sha256'][:12]}…`; EX source apex_math_reference.py `{h['math_ref_sha256'][:12]}…`",
          f"- VP head (482 lines) `{(h['vp']['vp_head482_sha256'] or '')[:12]}…`, matches prereg: {h['vp']['frozen_head_matches']}",
          f"- Synthetic bars only ({h['bars']} per run, seeded walk; no file under apex/validation/data/ opened)",
          f"- UTC {h['utc']}; command `{h['command']}`", ""]
    c = rep["counts"]
    L += [f"Binding: {c['binding_pass']}/{c['binding']} PASS. Reported (extra EX lines): {c['extra_pass']}/{c['extra']} PASS.", ""]
    L += ["| item | VP / EX | SUT-P value | reference | rel. error | status |", "|---|---|---|---|---|---|"]
    for r in rep["items"]:
        if not r["binding"] and r["status"] == PASS and r["iid"].startswith(("cfg_", "floats_", "sp_", "wcal_")):
            continue
        rel = r.get("rel_err")
        L.append(f"| {r['iid']}{'' if r['binding'] else ' (extra)'} | {r['vp']} | {r.get('sutp')!r} | {r['ref']!r} | "
                 f"{'' if rel is None else f'{rel:.1e}'} | {r['status']} |")
    L += ["", "Rows hidden above (all PASS): the per-run S_p, W_cal, B_max·144 and configuration checks; they are in the JSON.", ""]
    for o in rep["out_of_scope"]:
        L.append(f"- {o['vp']}: {o['status']}: {o['reason']}")
    L.append("")
    L += ["Runs:", "", "| run | ok | ms | warnings | error |", "|---|---|---|---|---|"]
    for r in rep["runs"]:
        L.append(f"| {r['cid']} | {r['ok']} | {r['ms']} | {r['warnings']} | {r['error'][:120]} |")
    with open(path, "w") as fh:
        fh.write("\n".join(L) + "\n")


def select_configs(only: Optional[Sequence[str]]) -> Tuple[List[Config], bool]:
    """The runs to make: all of them (None), or the named config ids ("primary" = H60_1h). Returns (configs, all)."""
    every = build_configs(full=True)
    if not only:
        return every, True
    want = set()
    for o in only:
        want |= {"H60_1h"} if o == "primary" else {o}
    unknown = want - {c.cid for c in every}
    if unknown:
        raise ValueError(f"unknown run id(s): {', '.join(sorted(unknown))}")
    return [c for c in every if c.cid in want], False


def run_all(pine: str, out: str, *, jobs: int = 3, only: Optional[Sequence[str]] = None, bars: int = 60,
            dry: bool = False, node: Optional[str] = None, timeout: float = 600.0, work: Optional[str] = None,
            argv: Optional[Sequence[str]] = None) -> Tuple[int, Dict[str, Any]]:
    node = node or shutil.which("node")
    configs, selected_all = select_configs(only)
    items = build_items(build_configs(full=True))
    keep = None if selected_all else {c.cid for c in configs}
    hdr: Dict[str, Any] = {
        "tool": "phase6/vpc2/vpc2.py", "version": VERSION, "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "command": shlex.join([sys.executable, "-I", os.path.relpath(os.path.abspath(__file__), ROOT)] + list(argv or [])),
        "pine": os.path.relpath(os.path.abspath(pine), ROOT) if pine else None, "python": platform.python_version(),
        "vpc2_sha256": sha256_file(os.path.abspath(__file__)), "math_ref_sha256": sha256_file(MATH_REF),
        "run_pinets_sha256": sha256_file(RUN_PINETS) if os.path.isfile(RUN_PINETS) else None,
        "node": tool_version([node, "--version"]) if node else None, "pinets": pinets_version(node) if node else None,
        "vp": vp_header(), "bars": bars, "tolerance_rel": TOL_REL, "symbol": "BTC preset (24x7), synthetic bars",
        "dry_run": dry,
    }
    rep: Dict[str, Any] = {"header": hdr, "dry_run": dry, "out_of_scope": OOS_ITEMS}
    if not pine or not os.path.isfile(pine):
        hdr["pine_sha256"] = None
        rep.update(families={FAMILY: NOT_RUN}, reason=f"no .pine at {pine!r}", items=[], runs=[],
                   counts={"binding": 0, "binding_pass": 0, "extra": 0, "extra_pass": 0})
        return RC_NOT_RUN, rep
    if node is None or not os.path.isfile(RUN_PINETS):
        hdr["pine_sha256"] = sha256_file(pine)
        rep.update(families={FAMILY: NOT_RUN}, reason="node or run_pinets.mjs absent", items=[], runs=[],
                   counts={"binding": 0, "binding_pass": 0, "extra": 0, "extra_pass": 0})
        return RC_NOT_RUN, rep
    if inside_data_lab(pine) or inside_data_lab(out):
        raise SystemExit("refused: a path inside apex/validation/data/ (VP §2.2)")
    with open(pine) as fh:
        src = fh.read()
    hdr["pine_sha256"] = sha256_text(src)
    have = find_bindings(src)
    hdr["bindings"] = have
    work = work or (os.path.splitext(out)[0] + "_work")
    if inside_data_lab(work):
        raise SystemExit("refused: a work dir inside apex/validation/data/ (VP §2.2)")
    probes = {c.cid: probe_text(items, have, c)[0] for c in configs}
    for tf in sorted({c.tf for c in configs}):            # before the pool: no two threads write one file
        synthetic_file(work, tf, bars)
    runs: Dict[str, RunResult] = {}
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        futs = {ex.submit(run_config, c, os.path.abspath(pine), probes[c.cid], work, node, bars, timeout): c.cid
                for c in configs}
        for f in cf.as_completed(futs):
            r = f.result()
            runs[r.cid] = r
    rows = evaluate(items, have, runs)
    if keep is not None:
        for r in rows:
            if r["cfg"] not in keep:
                r.update(status=NOT_RUN, reason=f"run {r['cfg']} not selected (--only)")
    st, why = verdict(rows, selected_all)
    b = [r for r in rows if r["binding"]]
    e = [r for r in rows if not r["binding"]]
    rep.update(families={FAMILY: st}, reason=why, items=rows,
               runs=[{"cid": r.cid, "ok": r.ok, "ms": r.ms, "warnings": r.warnings, "error": r.error, "cmd": r.cmd,
                      "data_sha256": r.data_sha256, "probe_sha256": r.probe_sha256, "script_sha256": r.script_sha256}
                     for r in sorted(runs.values(), key=lambda x: x.cid)],
               counts={"binding": len(b), "binding_pass": sum(r["status"] == PASS for r in b),
                       "extra": len(e), "extra_pass": sum(r["status"] == PASS for r in e)},
               extra_failures=[r["iid"] for r in e if r["status"] != PASS])
    rc = {PASS: RC_PASS, FAIL: RC_FAIL, NOT_RUN: RC_NOT_RUN}.get(st, RC_ERROR)
    return rc, rep


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description="VP-C2 constructed-input fixtures for SUT-P (G9)")
    ap.add_argument("--pine", default=None, help=f"SUT-P .pine (default: the S12 snapshot {os.path.relpath(DEFAULT_PINE, ROOT)})")
    ap.add_argument("--out", default=os.path.join(P6, "out", "vpc2", "vpc2.json"), help="report JSON (an .md copy is written next to it)")
    ap.add_argument("--jobs", type=int, default=3, help="parallel PineTS runs (default 3)")
    ap.add_argument("--only", default=None,
                    help="comma list of run ids (see --list; primary = H60_1h): a smoke, VP-C2 then reads NOT RUN at best")
    ap.add_argument("--bars", type=int, default=60, help="synthetic chart bars per run (default 60)")
    ap.add_argument("--timeout", type=float, default=600.0, help="seconds per PineTS run")
    ap.add_argument("--work", default=None, help="work dir for synthetic data, probes and run JSONs (default OUT_work/)")
    ap.add_argument("--dry-run", action="store_true", help="the runner's dry form: same synthetic fixtures, report labelled DRY RUN")
    ap.add_argument("--list", action="store_true", help="print the fixture table (id, binding, run, reference) and exit")
    a = ap.parse_args(argv)
    if a.list:
        for it in build_items(build_configs(True)):
            print(f"{it.iid:28s} {'B' if it.binding else '-'} {it.cfg:14s} {it.ref!r:>24}  {it.vp}")
        for o in OOS_ITEMS:
            print(f"{o['iid']:28s} {o['status']}")
        return 0
    pine = a.pine or DEFAULT_PINE
    rc, rep = run_all(pine, a.out, jobs=a.jobs, only=(a.only.split(",") if a.only else None), bars=a.bars, dry=a.dry_run, timeout=a.timeout,
                      work=a.work, argv=argv)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    with open(a.out, "w") as fh:
        json.dump(rep, fh, indent=1, default=str)
    md = os.path.splitext(a.out)[0] + ".md"
    write_md(rep, md)
    st = rep["families"][FAMILY]
    print(f"VP-C2 {st}{' (' + DRY_LABEL + ')' if a.dry_run else ''}: {rep['reason']}")
    c = rep["counts"]
    print(f"  binding {c['binding_pass']}/{c['binding']} PASS; extra {c['extra_pass']}/{c['extra']} PASS; report {a.out} and {md}")
    for r in rep["items"]:
        if r["status"] not in (PASS, NOT_RUN):
            print(f"  {r['status']:8s} {r['iid']}: {r['reason']}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
