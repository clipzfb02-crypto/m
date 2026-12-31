#!/usr/bin/env python3
"""check_apex.py: the APEX X-assertions of VALIDATION_PLAN §4.2 (the VP §7 path), as amended by DEV-44, DEV-51,
DEV-56 to DEV-59, DEV-71 and DEV-73 to DEV-76 (the R-142 shown-target hold and R-144's one-tick reach rule), with
VP-H2, VP-H3 and VP-R6, the VP-C5 roll-up and the red-team map of §4.3-§4.8 (xassert/redteam_map.json).

It reads result JSONs only (the run_stress.mjs / run_python_ref.py schema, apex/validation/stress/out/results/<tag>/),
so it works on either SUT. It never reads APEX_ULTIMATE.pine. Every field is read under the title the S20 T5 probe and
contracts/apex.json export ("t5 …" and the 14 data-window plots); what they lack is read from the S16 alert probe
("s16 …", ARCH §20.2 R-129, R-132) and the S17 hold and text probes ("h …", "t dsDol"; VALIDATION_PLAN DEV-75, DEV-76)
when those are appended too. A field no exported title carries has an empty list in DEFAULT_TITLEMAP. The R-142 hold
is replayed by apex/APEX_TESTS/phase5/tools/dol_hold_eval.py (replay (i), imported; DEV-74). The exact strings VP-H3,
X-DOL and X-WARM check, the X-CAPS worst case, the alertcondition titles and the X-DST session windows are read from
apex/APEX_ARCHITECTURE.md at run time (arch_strings()); they are not typed here.

Usage (repo root; standard library only; run with -I):
  python -I apex/APEX_TESTS/phase6/check_apex.py --tag apex_py [--only S06,S43b] [--variant default|V-ALERTS|V-FAST|...]
      [--mode BALANCED|FAST|LOCK] [--class8 on|off] [--provisional on|off] [--classes 8,9,...]
      [--pair-tag TAG] [--learn-tag TAG] [--exact-trio DIR] [--titlemap FILE] [--results DIR] [--manifest FILE]
      [--json OUT] [--brief] [--redteam [--variant-tag V-ALERTS=TAG ...]]

Verdicts: PASS; FAIL; PARTIAL (every clause that could be evaluated passed, at least one could not); NOT APPLICABLE
(the assertion does not read this scenario or variant, or nothing on the run is subject to it; with its reason);
NOT RUN (an input is missing: an exported field, candles, an untruncated text, an ARCH anchor or another run);
NOT BUILT; OUT OF SCOPE (DEV-56). Only PASS is a pass, and a missing field is never a pass. Exit code 1 when any
verdict is FAIL, else 0.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import importlib.util
import inspect
import json
import math
import os
import re
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STRESS = os.path.join(REPO, "apex", "validation", "stress")
ARCH_PATH = os.path.join(REPO, "apex", "APEX_ARCHITECTURE.md")
REDTEAM_MAP = os.path.join(HERE, "xassert", "redteam_map.json")
PARITY_DIR = os.path.join(HERE, "parity")
HOLD_EVAL = os.path.join(REPO, "apex", "APEX_TESTS", "phase5", "tools", "dol_hold_eval.py")

PASS, FAIL, PARTIAL, NA, NOTRUN, NOTBUILT, OOS = (
    "PASS", "FAIL", "PARTIAL", "NOT APPLICABLE", "NOT RUN", "NOT BUILT", "OUT OF SCOPE")
INCOMPLETE = "INCOMPLETE"
EPS = 1e-9            # VP §1.2 float tolerance, relative
WARM_BARS = 513       # VP X-WARM (DEV-56); ARCH R-106 item 12 WARM_BARS
DEDUPE = 10           # X-ALERT: (class, side, key) not repeated on the next 10 engine bars
STORM_K, STORM_W = 4, 5   # X-ALERT: no class on >= 4 of 5 consecutive bars
CLASSES = tuple(range(8, 16))
OOS_IDS = ("X-RARE", "X-PERM", "X-SCEN", "X-CONF", "X-REGIME", "X-NEUTRAL")
VOLUME_SCEN = {"S15": "S15c", "S16": "S16c", "S17": "S17c", "S18": "S18c"}
LIFE_SCEN = ("S06", "S11", "S43", "S43b", "S48", "S48b", "S49")
DST_SCEN = ("S27", "S30", "S31", "S32")
OUT_BARS = 3          # R-147: the outcome line shows on 3 engine bars after a change
TEXT_CAP = 80         # run_stress.mjs keeps the first 80 characters of a label
HID_MUL = 40000000    # f_calKey: hid = (keyTk*16 + kind)*40,000,000 + floor(formT/60,000)
NEAR_CAP, NEAR_ST = 32, 64   # S20 near sets: 32 slots per side; nq = ((src*16+kind)*64+st)*1e9 + round(P/mintick)
HID_MAX = 2 ** 53     # above this a hid is not an exact float
ZONE_KINDS = (2, 3, 4, 5)   # FVG and OB kinds: the lifecycle zones (R-56, R-144)
CAP_PER_TYPE, CAP_POLYLINES, CAP_ARRAY = 400, 8, 100000

# --------------------------------------------------------------------------------------------------------------
# title map: role -> candidate titles (first present wins). Sources, in this order: contracts/apex.json and
# probes/S20_t5_probe.pine; then S16_alert_probe.pine; then S17_hold_probe.pine / S17_text_probe.pine. Nothing here is a
# name of this checker's own (tests/test_check_apex.py reads those files and compares). [] = no exported title: the
# clause that needs the role is NOT RUN until a --titlemap names one.
# --------------------------------------------------------------------------------------------------------------
DEFAULT_TITLEMAP = {
    "plots": {
        "dol_side": ["DOL side −1/0/+1 [K2·L4]"],
        "tgt_up": ["Target ▲ price [L1]"], "tgt_dn": ["Target ▼ price [L1]"],
        "dist_up": ["Dist ▲ ATR [L2]"], "dist_dn": ["Dist ▼ ATR [L2]"],
        "ds_up": ["Draw Score ▲ [K2·L4]"], "ds_dn": ["Draw Score ▼ [K2·L4]"],
        "reach_up": ["Reach ▲ H [K4·L4, na until calibrated]"], "reach_dn": ["Reach ▼ H [K4·L4, na until calibrated]"],
        "q10": ["Range q10 at H [L2]"], "q90": ["Range q90 at H [L2]"],
        "coverage": ["Range coverage [R]"], "volpct": ["Vol percentile [L2]"],
        "k4on": ["K4 gate on [—]"],
        # the best target per side (T₊, T₋), not the shown one
        "up_key": ["t5 Tu hid"], "up_kind": ["t5 Tu kind"], "up_formT": ["t5 Tu formT"],
        "dn_key": ["t5 Td hid"], "dn_kind": ["t5 Td kind"], "dn_formT": ["t5 Td formT"],
        # the shown target dolLv and R-142's hold (R-148)
        "sh_side": ["t5 czSide", "h side"], "sh_key": ["t5 T hid"], "sh_kind": ["t5 T kind", "h T kind"],
        "sh_keyTk": ["t5 T keyTk", "h T keyTk"], "sh_formT": ["t5 T formT", "h T formT"],
        "sh_price": ["t5 T price", "h T price"], "sh_top": ["h T top"], "sh_bottom": ["h T bottom"],
        "dolp1": ["t5 dolP1", "h dolP1"], "dolwhy": ["t5 dolWhy", "h dolWhy"], "hch": ["t5 hCh", "h hCh"],
        "hstart": ["t5 hStartB", "h hStartB"], "sh_d": ["t5 T dAtr", "h T dAtr"],
        "ds_shown": ["t dsDol"],
        "atr": ["t5 atr14", "atr14"], "engine": ["t5 engine", "engine", "h engine", "s16 engine"],
        "life_up": [], "life_dn": [], "life_count_up": [], "life_count_dn": [], "life_key_up": [], "life_key_dn": [],
        "insert": [], "ins_price": [], "ins_side": [], "ins_near": [],
        "why_up": ["t5 whyUp"], "why_dn": ["t5 whyDn"],
        "alert_mask": ["s16 alMask"], "held_mask": ["s16 alHeld"],
        "ann8_side": ["s16 ann8 side"], "ann8_kind": ["s16 ann8 kind"], "ann8_keyTk": ["s16 ann8 keyTk"],
        "ann8_formT": ["s16 ann8 formT"],
        "p_up": ["t5 pUp"], "p_dn": ["t5 pDn"],
        "inc_key_up": ["t5 kTUp"], "inc_key_dn": ["t5 kTDn"],
        "cand_key_up": ["t5 kCUp"], "cand_key_dn": ["t5 kCDn"],
        "cand_p_up": ["t5 pCUp"], "cand_p_dn": ["t5 pCDn"],
        "sel_dest_up": ["s16 selTo up"], "sel_dest_dn": ["s16 selTo dn"],
        "sel_ranked_up": ["s16 selRanked up"], "sel_ranked_dn": ["s16 selRanked dn"],
        "sel_kind_up": ["s16 selKind up"], "sel_kind_dn": ["s16 selKind dn"],
        "sel_tk_up": ["s16 selTk up"], "sel_tk_dn": ["s16 selTk dn"],
        "sel_ft_up": ["s16 selFt up"], "sel_ft_dn": ["s16 selFt dn"],
        "ifvg_up": ["s16 ifvg up"], "ifvg_dn": ["s16 ifvg dn"],
        "ifvg_ft_up": ["s16 ifvgFt up"], "ifvg_ft_dn": ["s16 ifvgFt dn"],
        "flags": ["t5 flags"],              # (leadSide+1) + 3·approaching up + 6·approaching dn + 12·RESEARCH + 24·warm
        "cone_status": ["t5 m20 st"], "cone_raw": ["t5 m20 stRaw"], "cone_code": ["t5 m20 coneCode"],
        "terc": ["t5 terc"], "nh0": ["t5 m20 nH0"], "nh1": ["t5 m20 nH1"], "nh2": ["t5 m20 nH2"],
        "q50": ["t5 m20 q50H"], "q10H": ["t5 m20 q10H"], "q90H": ["t5 m20 q90H"], "horizon": ["t5 m20 H"],
        "gap": [], "hole": [], "sess": [], "newmask": ["t5 newMask"], "r7from": ["t5 r7From"], "r7k": ["t5 r7k"],
        "inv": [], "dq": ["t5 dqCode", "s16 dqCode"],
    },
    # X-CAPS "arrays < 100,000": the exported collection sizes. size_complete = the list covers every collection the
    # script keeps; it does not (S20 exports three), so the rest of the clause is NOT RUN.
    "size_titles": ["t5 nPool", "t5 ringN", "t5 rN"], "size_complete": False,
    "new_mask_bits": {"dnew": 0, "wnew": 1},   # t5 newMask = newD 1 + newW 2 + newM 4 + newHTF 8 + newSTF 16 + newEXE 32
    # class c is bit (c + offset) of the fired and held masks: ARCH §20.2 R-129, bit (class - 8)
    "alert_mask_bit_offset": -8,
    "class_phrases": {"8": ["new target"]},  # class 8 words of a bundled line (R-106 item 6; R-122)
    "provisional_prefix": "PROVISIONAL",
    "cone_status_codes": {"NONE": 0, "U0": 1, "PROVISIONAL": 2, "NORMAL": 3},
    "sweep_events": [7, 8],
    "dest_by_class": {"10": 8, "11": 9, "12": 10},
    "dq_codes": {"OK": 0, "DEGRADED": 1, "BLOCKED": 2, "WARMING": 3},
    "dq_slots": ["price", "volatility", "chart type", "events", "volume", "feed"],
    "volume_roles": ["dq"],                 # excluded from X-VOLINV equality (the volume slot differs by design)
    "session_bits": ["Asia", "London", "NY AM", "NY PM"],
    "htf_rows": [],                         # X-HTFQ: [{"tf_minutes": 60, "q": "<plot>"}, ...] once exported
}


def load_titlemap(path=None):
    tm = copy.deepcopy(DEFAULT_TITLEMAP)
    if path:
        with open(path, encoding="utf-8") as f:
            over = json.load(f)
        for k, v in over.items():
            if k == "plots":
                for role, titles in v.items():
                    tm["plots"][role] = list(titles) + [t for t in tm["plots"].get(role, []) if t not in titles]
            else:
                tm[k] = v
    return tm


# --------------------------------------------------------------------------------------------------------------
# ARCH strings, read at run time
# --------------------------------------------------------------------------------------------------------------
_ARCH_CACHE = {}


def _row(txt, rid):
    for line in txt.splitlines():
        if line.startswith(f"| {rid} |"):
            return line.replace("<br>", "\n").replace("&nbsp;", " ")
    return ""


def arch_strings(path=ARCH_PATH):
    """The strings and numbers the assertions read from ARCH §20.2 (R-106…R-114, R-139, R-144…R-147, R-156) and §17. A missing anchor gives None,
    and the clause that needs it reports NOT RUN (fail closed), never a pass."""
    if path in _ARCH_CACHE:
        return _ARCH_CACHE[path]
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    r106, r107, r108 = _row(txt, "R-106"), _row(txt, "R-107"), _row(txt, "R-108")

    def grab(src, pat, grp=1):
        m = re.search(pat, src)
        return m.group(grp) if m else None
    s = {
        "tested": grab(r107, r'replaced, verbatim: "([^"]+)"'),
        "tested_old": grab(r107, r'tooltip sentence "([^"]+)"'),
        "not_signal_tooltip": grab(r106, r'– "(Not a trade signal\.)"'),
        "not_signal_line": grab(r108, r'last visible line is "([^"]+)"'),
        "r94": grab(r106, r'kept verbatim: "([^"]+)"'),
        "ds_sentence": grab(r106, r'\*\(R-109\)\* "([^"]+)"'),
        "ds_old": grab(txt, r'"(Draw Score: this level\'s rank[^"]*)"'),
        "no_target": grab(r106, r'the grey label "([^"]+)"'),
        "reached_old": grab(r106, r'– "(Reached ✓ \[L1\])"'),
        "ds_warm": grab(r106, r'"(DS — \(rank warms up\))"'),
        "label_up": grab(r106, r'line 1: "(DOL ▲) <name>"'),
        "label_dn": grab(r106, r'or "(DOL ▼) <name>"'),
        "label_classic": grab(txt, r'"(Target:) <type>"'),
        # R-109's words while DS warms up are Clean's; R-156 (e) rules the Classic label's
        "ds_warm_classic": grab(_row(txt, "R-156"), r'Classic: "(Draw Score — \(rank warms up\))"'),
        "colour_old": grab(r106, r'sentence "(colour = live qualified state, not a predicted direction)"'),
        "zone_old": grab(r106, r'"(A zone counts as reached when price fills it to its midpoint[^"]*)"'),
        "zone": grab(_row(txt, "R-144"), r'zone tooltip sentence becomes "([^"]+)"'),
        "line2": grab(_row(txt, "R-146"), r'Clean line 2 reads "([^"]+)"'),
        "line2_classic": grab(_row(txt, "R-146"), r'Classic reads "([^"]+)"'),
        "line3_other": grab(_row(txt, "R-146"), r'line 3 reads "([^"]+)"'),
        "hold_tip": grab(_row(txt, "R-147"), r'\*\*Tooltip\*\* \(Clean and Classic\): "([^"]+)"'),
        # ARCH §17 L-PCT: the one whitelisted constant that names the cone band ("80% range"), a quantile definition (DEV-81)
        "band_txt": grab(txt, r'\*\*one whitelisted `const string` in §01 that names the cone band\*\* \(e\.g\. `BAND_TXT = "([^"]+)"`'),
        "cone_tip": grab(_row(txt, "R-110"), "adds after §9\\.2's sentence: \"([^\"]+)\""),
        "cone_92": grab(r106, r'"(past coverage on this chart, not a promise)'),
        "nonstd_label": grab(_row(txt, "R-111"), r'grey label at the last close, "([^"]+)"'),
        "nonstd_words": grab(_row(txt, "R-111"), r'chart-type words become "([^"]+)"'),
        "r7": grab(_row(txt, "R-112"), r'history-start cell adds "([^"]+)"'),
        "bias_tip": grab(_row(txt, "R-145"), r'zone label\'s tooltip adds "([^"]+)"'),
        "history": grab(_row(txt, "R-69"), r'Detailed panel shows once: "History starts [^\[]*\[L1\]\. ([^"]+)"'),
        "range_limits": grab(txt, r"at n_eff 25 only ĉ ≤ (0\.\d+) or ≥ 0\.\d+ is distinguishable from 0\.80"),
        "range_limits_hi": grab(txt, r"at n_eff 25 only ĉ ≤ 0\.\d+ or ≥ (0\.\d+) is distinguishable from 0\.80"),
        "vol_tip": grab(_row(txt, "R-114"), r'volume-context tooltip\*\*, verbatim: "([^"]+)"'),
    }
    # R-147's outcome line, by the hold's cause code (dolWhy 2 reached, 5 replaced, 3 removed, 4 left the band)
    r147 = _row(txt, "R-147")
    tpl = re.findall(r'"(previous: <old> [^"]+)"', r147)
    s["outcome"] = {}
    for w, pat in ((2, "reached"), (5, "much nearer"), (3, "<reason>"), (4, "too far away")):
        hit = [t for t in tpl if pat in t]
        s["outcome"][w] = hit[0] if len(hit) == 1 else None
    m = re.search(r'with <reason> "([^"]+)" \([^)]*\), "([^"]+)" \([^)]*\) or "([^"]+)"', r147)
    s["outcome_reasons"] = list(m.groups()) if m else None
    # R-139: the eight alertcondition titles and constant messages
    s["alertconditions"] = {int(c): (t, m_) for c, t, m_ in
                            re.findall(r'• (\d+) "([^"]+)": `([^`]+)`', _row(txt, "R-139").replace("\n", " "))}
    m = re.search(r"Drawings, worst case ≈ (\d+) lines / (\d+) boxes / (\d+) labels / (\d+) polylines", r106)
    s["caps"] = dict(zip(("lines", "boxes", "labels", "polylines"), map(int, m.groups()))) if m else None
    m = re.search(r"\*\*Words\*\*(.*?)\*\*Why:\*\*", r106, re.S)
    words = m.group(1) if m else ""
    s["dq_words"] = {
        "chart type": [w for w in re.findall(r'"(● non-standard chart[^"]*)"', words) if not w.startswith(";")][:1],
        "volatility": re.findall(r'"(○ (?:warming <n>/513|volatility slots <k>/5 sessions|volatility warming) \[L1\])"', words),
        "events": re.findall(r'"(◐ event risk unknown \[L1\])"', words),
        "volume": re.findall(r'"(◐ volume unavailable \[L1\]|○ volume warming <n>/99 \[L1\])"', words),
        "feed": re.findall(r'"(◐ no new candle[^"]*)"', words),
    }
    m = re.search(r"Asia (\d{4})-(\d{4}) (\S+); London (\d{4})-(\d{4}) (\S+); NY AM (\d{4})-(\d{4}) and NY PM "
                  r"(\d{4})-(\d{4}) (\S+?)[;| ]", txt)
    if m:
        g = m.groups()
        s["sessions"] = [("Asia", g[0], g[1], g[2]), ("London", g[3], g[4], g[5]), ("NY AM", g[6], g[7], g[10]),
                         ("NY PM", g[8], g[9], g[10])]
    else:
        s["sessions"] = None
    _ARCH_CACHE[path] = s
    return s


def words_regex(w):
    """An ARCH words template ("○ warming <n>/513 [L1]") as a regex with <n>/<k> = digits."""
    return re.escape(w).replace(re.escape("<n>"), r"\d+").replace(re.escape("<k>"), r"\d+")


# --------------------------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------------------------
def num(v):
    if v is None or isinstance(v, str):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if (math.isnan(f) or math.isinf(f)) else f


def feq(a, b):
    a, b = num(a), num(b)
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= EPS * max(1.0, abs(b))


def sid_short(sid):
    return (sid or "").split("_")[0]


class MissingField(Exception):
    """A role the assertion reads has no exported plot on this run: the assertion is NOT RUN, never a pass."""


def clause(viol, checked, na=None, note=None, nr=None, **info):
    """One clause's result. nr: an input is missing (NOT RUN). na: the clause does not apply to this run. A clause that
    found nothing to check is NOT APPLICABLE, never a pass; a violation found with an input missing is still a FAIL."""
    if nr and not viol:
        return {"status": NOTRUN, "reason": nr}
    if na and not viol:
        return {"status": NA, "reason": na}
    if checked == 0 and not viol:
        return {"status": NA, "reason": note or "nothing to check on this run"}
    d = {"status": FAIL if viol else PASS, "checked": checked, "violations": len(viol), "examples": viol[:8]}
    if note:
        d["note"] = note
    if nr:
        d["not_run"] = nr
    d.update(info)
    return d


def combine(clauses, **info):
    """FAIL if a clause fails; PASS only if every clause passed; PARTIAL if some passed and another is NOT RUN or NOT
    APPLICABLE (each is named in the reason); NOT RUN if none passed and one lacks an input."""
    sts = [c["status"] for c in clauses.values()]
    if any(s == FAIL for s in sts):
        st = FAIL
    elif sts and all(s == PASS for s in sts):
        st = PASS
    elif any(s == PASS for s in sts):
        st = PARTIAL
    elif any(s == NOTRUN for s in sts):
        st = NOTRUN
    else:
        st = NA
    bad = [f"{k}: {c['status']}" + (f" ({c.get('reason')})" if c.get("reason") else
                                     f" ({c.get('violations')} of {c.get('checked')})" if c["status"] == FAIL else "")
           for k, c in clauses.items() if c["status"] != PASS]
    out = {"status": st, "clauses": clauses}
    if bad:
        out["reason"] = "; ".join(bad)
    out.update(info)
    return out


def verdict(status, reason=None, **kw):
    d = {"status": status}
    if reason:
        d["reason"] = reason
    d.update(kw)
    return d


def mask_has(m, c, off=0):
    m = num(m)
    return m is not None and (int(m) >> (c + off)) & 1 == 1


# --------------------------------------------------------------------------------------------------------------
# the run wrapper
# --------------------------------------------------------------------------------------------------------------
HOLD_ROLES = ("hstart", "sh_d", "sh_side", "sh_key", "sh_kind", "sh_keyTk", "sh_formT", "sh_price", "dolp1", "dolwhy", "hch")


class Run:
    def __init__(self, res, tm=None, sc=None, candles=None):
        self.res = res or {}
        self.tm = tm or DEFAULT_TITLEMAP
        F = self.res.get("full") or {}
        self.ok = bool(F.get("ok"))
        self.plots = F.get("plots") or {}
        self.times = F.get("times") or []
        self.n = len(self.times)
        self.has_alert_list = isinstance(F.get("alerts"), list)
        # the S17 text probe dumps the shown label and its tooltip on every bar as "HTX|<bar>|…" / "HTP|<bar>|…" alert()
        # messages (input hTxt, test only): they are texts, not alerts
        self.alerts, self.dumps = [], {}
        for a in F.get("alerts") or []:
            m = str(a.get("message") or "")
            if a.get("type") == "alert" and m[:4] in ("HTX|", "HTP|"):
                tag, b, txt = m.split("|", 2)
                self.dumps.setdefault(int(b), ["", ""])[0 if tag == "HTX" else 1] = txt
            else:
                self.alerts.append(a)
        self.draw = F.get("drawings") or {}
        self.sc = sc or {}
        self.id = self.res.get("id") or self.sc.get("id") or "?"
        self.short = sid_short(self.id)
        self.python = self.res.get("implementation") == "python"
        self.candles = candles
        self.tick = num(self.res.get("mintick")) or num(self.sc.get("tick")) or 0.0
        self.off = int(self.tm.get("alert_mask_bit_offset", -8))
        self._E = self._hold = self._c9 = None

    # roles
    def title(self, role):
        for t in self.tm["plots"].get(role, []):
            if t in self.plots:
                return t
        return None

    def get(self, role):
        t = self.title(role)
        return self.plots[t] if t else None

    def missing(self, *roles):
        return [r for r in roles if self.title(r) is None]

    def why_missing(self, *roles):
        """The NOT RUN reason of the roles that have no exported plot, or None when all are there."""
        m = self.missing(*roles)
        if not m:
            return None
        s = "fields not exported: " + ", ".join(
            f"{x} ({' / '.join(self.tm['plots'].get(x, [])) or 'no exported title'})" for x in m)
        if self.python and any(x in HOLD_ROLES for x in m):
            s += "; SUT-R hold pending (VALIDATION_PLAN DEV-73)"
        return s

    def need(self, *roles):
        w = self.why_missing(*roles)
        if w:
            raise MissingField(w)

    def v(self, role, i):
        s = self.get(role)
        return num(s[i]) if s is not None and 0 <= i < len(s) else None

    def engine_bars(self):
        """Engine bars (ARCH §20.2 R-78: confirmed, dataOK and time >= start), from the exported engine flag only."""
        if self._E is None:
            self.need("engine")
            e = self.get("engine")
            self._E = [i for i in range(self.n) if num(e[i]) == 1]
        return self._E

    # targets: T₊ / T₋ (the per-side plots)
    def tgt(self, s, i):
        return self.v("tgt_up" if s == 1 else "tgt_dn", i)

    def key(self, s, i):
        p = "up_key" if s == 1 else "dn_key"
        self.need(p)
        k, none = self.v(p, i), self.tgt(s, i) is None
        if (k is None) != none:  # half an identity must not read as "no target" or as "the same target"
            raise MissingField(f"{self.title(p)} and {self.title('tgt_up' if s == 1 else 'tgt_dn')} disagree on bar {i}: one is na")
        return k

    # the shown target dolLv (R-142: not always T of its side)
    def side(self, i):
        v = self.v("dol_side", i)
        return int(v) if v in (1.0, -1.0) else 0

    def shown_key(self, i):
        """(side, key) of the shown target on bar i, or None. The key is R-93's hid, else the (kind, keyTk, formT) triple."""
        self.need("sh_side")
        s = self.v("sh_side", i)
        s = int(s) if s in (1.0, -1.0) else 0
        if self.title("sh_key"):
            k = self.v("sh_key", i)
        else:
            self.need("sh_kind", "sh_keyTk", "sh_formT")
            k = tuple(self.v(x, i) for x in ("sh_kind", "sh_keyTk", "sh_formT"))
            k = None if None in k else k
        return (s, k) if s and k is not None else None

    def shown_price(self, i):
        self.need("sh_price")
        return self.v("sh_price", i) if self.shown_key(i) else None

    # alerts
    def classes(self, i, role="alert_mask"):
        m = self.v(role, i)
        return {c for c in CLASSES if mask_has(m, c, self.off)} if m is not None else set()

    def ac_bars(self):
        """{class: bars with an alertcondition() record of its R-139 title}, or None when the run records none and cannot
        be told from one that does not capture them (run_stress.mjs always does)."""
        titles = {t: c for c, (t, _) in arch_strings()["alertconditions"].items()}
        out, any_ = {c: set() for c in CLASSES}, False
        for a in self.alerts:
            if a.get("type") == "alertcondition":
                any_ = True
                if a.get("title") in titles:
                    out[titles[a["title"]]].add(a.get("bar"))
        return out if any_ or (self.has_alert_list and not self.python) else None

    # drawings and texts
    def labels(self):
        return [l for l in (self.draw.get("labels") or []) if isinstance(l, dict)] \
            if isinstance(self.draw.get("labels"), list) else []

    def strings(self):
        out = []
        for l in self.labels():
            for k in ("text", "tooltip"):
                if isinstance(l.get(k), str) and l[k]:
                    out.append(("label." + k, l[k]))
        for t in self.draw.get("tables") or [] if isinstance(self.draw.get("tables"), list) else []:
            for c in (t.get("cells") or []) if isinstance(t, dict) else []:
                for k in ("text", "tooltip"):
                    if isinstance(c, dict) and isinstance(c.get(k), str) and c[k]:
                        out.append(("table." + k, c[k]))
        for a in self.alerts:
            if isinstance(a.get("message"), str):
                out.append((f"alert@{a.get('bar')}", a["message"]))
        for b, (tx, tp) in sorted(self.dumps.items()):
            out += [(f"dump.{k}@{b}", x) for k, x in (("text", tx), ("tooltip", tp)) if x]
        return out

    def truncated(self, txt):
        """run_stress.mjs keeps 80 characters of a label's text."""
        return len(txt) >= TEXT_CAP and not self.python

    def dol_labels(self):
        """The drawn DOL target labels: [(side or 0, look, label)]; Clean "DOL ▲ / ▼ …", Classic "Target: …" (no side)."""
        A = arch_strings()
        out = []
        for l in self.labels():
            t = str(l.get("text", ""))
            for pre, s, look in ((A["label_up"], 1, "clean"), (A["label_dn"], -1, "clean"), (A["label_classic"], 0, "classic")):
                if pre and t.startswith(pre + " "):
                    out.append((s, look, l))
        return out

    def end_label(self):
        """The shown target's label at the end of the run: {side, look, text, tooltip, cut} or None. The text and the
        tooltip come from the S17 text probe's dump of the last engine bar where there is one, else from the drawing."""
        s = self.side(self.engine_bars()[-1]) if self.engine_bars() else 0
        for ls, look, l in self.dol_labels():
            if ls in (0, s):
                t, tip = str(l.get("text", "")), l.get("tooltip") if isinstance(l.get("tooltip"), str) else None
                d = self.dumps.get(self.engine_bars()[-1]) if self.engine_bars() else None
                if d and d[0].startswith(t):
                    return {"side": s, "look": look, "text": d[0], "tooltip": tip or d[1] or None, "cut": False}
                return {"side": s, "look": look, "text": t, "tooltip": tip, "cut": self.truncated(t)}
        return None

    def grey_label(self):
        nt = arch_strings()["no_target"]
        for l in self.labels():
            if nt and str(l.get("text", "")).split("\n")[0] == nt:
                return l
        return None

    def count(self, typ):
        v = self.draw.get(typ)
        return len(v) if isinstance(v, list) else int(v) if isinstance(v, (int, float)) else 0


def dq_slot(code, j):
    c = num(code)
    return None if c is None else (int(c) // (4 ** j)) % 4


# --------------------------------------------------------------------------------------------------------------
# R-142's hold (dol_hold_eval.py replay (i)), the DEV-58 scope rules, class 9 (R-144) and the other class triggers
# --------------------------------------------------------------------------------------------------------------
_DHE = []


def hold_eval():
    """apex/APEX_TESTS/phase5/tools/dol_hold_eval.py, imported by path (VALIDATION_PLAN DEV-74 names it)."""
    if not _DHE:
        spec = importlib.util.spec_from_file_location("apex_dol_hold_eval", HOLD_EVAL)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _DHE.append(mod)
    return _DHE[0]


H_KEYS = ("h T", "h Tu", "h Td", "h Cu", "h Cd", "h cP", "h cM", "h riv")
# what replay (i) reads of an S17 hold-probe run (dol_hold_eval.py replay(); a run that lacks one is not replayed)
H_NEED = ["h engine", "h bix", "h high", "h low", "h mintick", "h side", "h dolP1", "h hCh", "h dolWhy", "h hStartB",
          "h riv side", "h riv pPrior", "h cell", "h lvr", "h H", "h c9raw", "h Pv live", "h Pv dAtr", "h T dAtr",
          "h T pPrior", "h Tu dAtr", "h Tu pPrior", "h Td dAtr", "h Td pPrior", "h cP dAtr", "h cP pPrior",
          "h cM dAtr", "h cM pPrior", "h Cu dAtr", "h Cd dAtr", "h nU", "h nD"] + \
         [f"{p} {f}" for p in H_KEYS + ("h hit",) for f in ("kind", "keyTk", "formT")]
T_NEED = ["t5 engine", "t5 czSide", "t5 dolP1", "t5 hCh", "t5 dolWhy", "t5 hStartB", "t5 T hid", "t5 T pPrior",
          "t5 T dAtr", "t5 rivSide", "t5 riv keyTk", "t5 riv kind", "t5 riv formT", "t5 rivP", "t5 Pv hid", "t5 Pv dAtr",
          "t5 Pv pPrior", "t5 cP hid", "t5 cP pPrior", "t5 cP dAtr", "t5 cM hid", "t5 cM pPrior", "t5 cM dAtr",
          "t5 Tu hid", "t5 Td hid", "t5 pUp", "t5 pDn", "t5 dUp", "t5 dDn", "t5 Cu hid", "t5 Cu price", "t5 Cd hid",
          "t5 Cd price", "t5 nsUp", "t5 nsDn", "t5 flags", "t5 m20 H", "t5 atr14"] + \
         [f"t5 {p}{s}{k}" for p in ("nq", "nk") for s in "UD" for k in range(NEAR_CAP)]


def hid_key(h):
    """R-93's hid as (kind, keyTk, floor(formT / 60,000)); a hid above 2^53 is not exact and gives MissingField."""
    if h is None:
        return None
    if abs(h) >= HID_MAX:
        raise MissingField(f"t5 hid {h} is above 2^53: the key cannot be decoded exactly")
    h = int(h)
    ks, m = divmod(h, HID_MUL)
    return ks % 16, ks // 16, m


def atr100_of(candles):
    """ARCH F-01 / F-02: RMA(TR, 100) with TR of the first bar = high − low, seeded by the mean of the first 100."""
    out, acc, prev, r = [], 0.0, None, None
    for i, c in enumerate(candles):
        tr = c["high"] - c["low"] if prev is None else max(c["high"] - c["low"], abs(c["high"] - prev), abs(c["low"] - prev))
        prev = c["close"]
        if i < 100:
            acc += tr
            r = acc / 100.0 if i == 99 else None
        else:
            r = (tr + 99.0 * r) / 100.0
        out.append(r)
    return out


UNDECIDED_3_4 = "the previous target left the near set beyond 6.6 ATR: removed (3) and left the band (4) cannot be told apart"


def cause_3_4_clause(cl, info):
    """Adds the NOT RUN clause of the changes whose cause 3 or 4 the export cannot decide (the S20 T5 probe alone)."""
    if info["cause_3_4_undecided"]:
        cl["cause_3_or_4"] = clause([], 0, nr=f"{info['cause_3_4_undecided']} changes: {UNDECIDED_3_4} (h Pv live: S17 hold probe)")


class HoldView:
    """The columns replay (i) reads ("h …", dol_hold_eval.py Run) of one result. source "S17": the hold probe's own
    plots. source "S20": rebuilt from the S20 T5 probe's fields and the scenario's candles; it lacks the flag events
    ("h hit …") and the raw class 9 flag. undecided: bars where a rebuilt input cannot be decided from the export."""

    def __init__(self, r):
        dhe = hold_eval()
        mh = [t for t in H_NEED + [f"h s{s}{k} {f}" for s in "UD" for k in range(dhe.H_SLOTS)
                                   for f in ("keyTk", "kind", "formT", "dAtr")] if t not in r.plots]
        mt = [t for t in T_NEED if t not in r.plots]
        self.undecided, self.near_max = {}, 0
        if not mh:
            self.source = "S17"
            cols = {t: [num(x) for x in r.plots[t]] for t in dhe.H_TITLES if t in r.plots}
        elif not mt:
            if not r.candles or len(r.candles) != r.n:
                raise MissingField("candles not loaded: the S20 probe exports no high, low, close or lvr")
            if not r.tick:
                raise MissingField("mintick unknown")
            self.source, cols = "S20", self._from_s20(r, dhe)
        else:
            some = any(t in r.plots for t in ("t5 T hid", "t5 dolWhy"))
            raise MissingField("hold replay fields not exported: " + ", ".join((mt if some else ["the S20 T5 probe's R-148 fields"])[:6])
                               + ("; SUT-R hold pending (VALIDATION_PLAN DEV-73)" if r.python else ""))
        self.n = r.n
        self.run = dhe.Run.__new__(dhe.Run)
        self.run.path, self.run.meta, self.run.times, self.run.plots = r.id, {}, r.times, {}
        self.run.alerts, self.run.n, self.run.c = r.alerts, r.n, cols
        self.c = cols

    def key(self, pre, i):
        return self.run.key(pre, i)

    def _from_s20(self, r, dhe):
        n, P = r.n, {t: [num(x) for x in r.plots[t]] for t in T_NEED}
        na = lambda: [None] * n
        C = {t: na() for t in dhe.H_TITLES}
        eng = P["t5 engine"]
        C["h engine"], C["h bix"] = eng, list(range(n))
        C["h high"], C["h low"] = [num(c["high"]) for c in r.candles], [num(c["low"]) for c in r.candles]
        C["h mintick"] = [r.tick] * n
        a100 = atr100_of(r.candles)
        neng = 0
        for a, b in (("h side", "t5 czSide"), ("h dolP1", "t5 dolP1"), ("h hCh", "t5 hCh"), ("h dolWhy", "t5 dolWhy"),
                     ("h hStartB", "t5 hStartB"), ("h riv side", "t5 rivSide"), ("h riv pPrior", "t5 rivP"),
                     ("h H", "t5 m20 H"), ("h Pv dAtr", "t5 Pv dAtr"), ("h T dAtr", "t5 T dAtr"), ("h T pPrior", "t5 T pPrior"),
                     ("h Tu dAtr", "t5 dUp"), ("h Tu pPrior", "t5 pUp"), ("h Td dAtr", "t5 dDn"), ("h Td pPrior", "t5 pDn"),
                     ("h cP dAtr", "t5 cP dAtr"), ("h cP pPrior", "t5 cP pPrior"), ("h cM dAtr", "t5 cM dAtr"),
                     ("h cM pPrior", "t5 cM pPrior")):
            C[a] = P[b]

        def put(pre, i, k):
            if k is not None:
                C[pre + " kind"][i], C[pre + " keyTk"][i], C[pre + " formT"][i] = k
        for i in range(n):
            if eng[i] == 1:
                neng += 1
            C["h nEng"][i] = neng
            if eng[i] != 1:
                continue
            for pre, t in (("h T", "t5 T hid"), ("h Tu", "t5 Tu hid"), ("h Td", "t5 Td hid"), ("h Cu", "t5 Cu hid"),
                           ("h Cd", "t5 Cd hid"), ("h cP", "t5 cP hid"), ("h cM", "t5 cM hid")):
                put(pre, i, hid_key(P[t][i]))
            rk = [P["t5 riv " + f][i] for f in ("kind", "keyTk", "formT")]
            if None not in rk:
                put("h riv", i, (rk[0], rk[1], int(rk[2]) // 60000))
            fl = P["t5 flags"][i]
            C["h cell"][i] = None if fl is None else dhe.CELL_RES if int(fl) // 12 % 2 else dhe.CELL_NONE
            A, cl = P["t5 atr14"][i], num(r.candles[i]["close"])
            C["h lvr"][i] = math.log(A / a100[i]) if A and a100[i] else None
            dist = lambda px: None if px is None or not A else abs(px - cl) / A
            C["h Cu dAtr"][i], C["h Cd dAtr"][i] = dist(P["t5 Cu price"][i]), dist(P["t5 Cd price"][i])
            live = set()
            for sd, nn in (("U", "t5 nsUp"), ("D", "t5 nsDn")):
                cnt = int(P[nn][i] or 0)
                self.near_max = max(self.near_max, cnt)
                el = []
                for k in range(min(cnt, NEAR_CAP)):
                    h, q = P[f"t5 nk{sd}{k}"][i], P[f"t5 nq{sd}{k}"][i]
                    if h is None or q is None:
                        self.undecided[i] = f"near set of side {sd} has an empty slot {k} of {cnt}"
                        continue
                    live.add(h)
                    code, tk = divmod(int(q), 10 ** 9)
                    if tk >= 5 * 10 ** 8:            # a negative tick count borrows from the state code
                        code, tk = code + 1, tk - 10 ** 9
                    d = dist(tk * r.tick)
                    if d is not None and dhe.ge(d, dhe.BAND_LO) and dhe.le(d, dhe.BAND_HI):
                        el.append((d, hid_key(h)))
                el.sort()
                C["h n" + sd][i] = len(el) + max(0, cnt - NEAR_CAP)
                for k, (d, kk) in enumerate(el[:dhe.H_SLOTS]):
                    put(f"h s{sd}{k}", i, kk)
                    C[f"h s{sd}{k} dAtr"][i] = d
                if cnt > NEAR_CAP:
                    self.undecided[i] = f"near set of side {sd}: {cnt} objects, {NEAR_CAP} exported"
            pv, dpv = P["t5 Pv hid"][i], P["t5 Pv dAtr"][i]
            if pv is None:
                C["h Pv live"][i] = 0
            elif pv in live:
                C["h Pv live"][i] = 1
            else:                                # not in the near set: gone, or alive beyond 6.6 ATR (the near set's limit)
                far = dpv is None or dhe.gt(dpv, dhe.RETAIN_HI)
                C["h Pv live"][i] = 1 if far else 0
                if far:
                    self.undecided.setdefault(i, UNDECIDED_3_4)
        return C


def hold_view(r):
    """The run's HoldView, or MissingField with the reason (cached)."""
    if r._hold is None:
        try:
            r._hold = HoldView(r)
        except MissingField as ex:
            r._hold = ex
    if isinstance(r._hold, MissingField):
        raise r._hold
    return r._hold


def hold_replay(r, n_hold):
    """Replay (i) of dol_hold_eval.py on this run. Returns (bad, flag_bad, info): the disagreements of the hold's state and
    of the recomputed pPriors, those of the flag events and the raw class 9 flag (None when they are not exported)."""
    dhe, H = hold_eval(), hold_view(r)
    # dol_hold_eval.py skips the pPrior check where d is na and reads an na cell as NONE: those inputs must be there
    for i in r.engine_bars():
        C, held = H.c, [p for p in ("h T", "h Tu", "h Td", "h cP", "h cM") if H.key(p, i) is not None]
        lost = [p + " dAtr" for p in held if C[p + " dAtr"][i] is None]
        if held:
            lost += [t for t in ("h cell", "h H") if C[t][i] is None] + \
                    (["h lvr"] if C["h cell"][i] == dhe.CELL_RES and C["h lvr"][i] is None else [])
        if lost:
            raise MissingField(f"replay input na on engine bar {i}: {', '.join(lost)}")
    try:
        R = dhe.replay(H.run, n_hold, max_report=10 ** 9)
    except dhe.ValidatedCell as ex:
        raise MissingField(f"the hold cannot be replayed: {ex}")
    bad, flag_bad, open_ = [], [], []
    for b, what, detail, val in R["rows"]:
        if what.startswith("state"):
            keys = set(val)
            fl = {k: val[k] for k in keys & {"hit", "c9"}}
            st_ = {k: val[k] for k in keys - {"hit", "c9"}}
            if fl:
                flag_bad.append({"bar": b, "expected, exported": str(fl)})
            if st_:
                und = H.undecided.get(b)
                if und and set(st_) == {"dolWhy"} and {int(x or 0) for x in st_["dolWhy"]} == {3, 4}:
                    pass                         # counted below with every other undecided change
                else:
                    bad.append({"bar": b, "what": what, "expected, exported": str(st_), **({"undecided": und} if und else {})})
        else:
            bad.append({"bar": b, "what": what, "detail": str(detail), "exported": str(val)})
    E = r.engine_bars()
    open_ = [E[k] for k, _, _, w in shown_changes(r) if w in (3, 4) and H.undecided.get(E[k]) == UNDECIDED_3_4] \
        if H.source == "S20" else []
    info = {"source": H.source, "engine_bars": R["engine_bars"], "changes": R["changes"], "causes": R["why"],
            "flagged_T_bars": R["flagged_T_bars"], "cause_3_4_undecided": len(open_), "cause_3_4_undecided_bars": open_[:20], "n_hold": bars_txt(n_hold)}
    return bad, flag_bad if H.source == "S17" else None, info


def replay_class8(shown_keys):
    """DEV-58 X-DOL third bullet: per engine bar, whether class 8 fires. shown_keys[t] = (side, key) or None."""
    last, fired, exp = None, [], []
    for t, sk in enumerate(shown_keys):
        if sk is None:
            last = None
            exp.append(False)
            continue
        if sk == last:
            exp.append(False)
            continue
        same = any(fk == sk and 1 <= t - ft <= DEDUPE for ft, fk in fired)
        n4 = sum(1 for ft, _ in fired if 1 <= t - ft <= STORM_W - 1)
        ok = (not same) and n4 <= STORM_K - 2
        if ok:
            fired.append((t, sk))
            last = sk
        exp.append(ok)
    return exp


def scope_rules(cands):
    """DEV-58 R1 and R2 for one class of events that are never sent later (9-12, 14, 15). cands: {k: [keys]}. Returns
    (fires, held): the engine indices on which the class fires, and on which at least one of its events is held back."""
    fires, held, seen = set(), set(), {}
    for k in sorted(cands):
        r2 = sum(1 for x in range(k - STORM_W + 1, k) if x in fires) >= STORM_K - 1
        for key in cands[k]:
            if r2 or (key in seen and k - seen[key] <= DEDUPE):
                held.add(k)
            else:
                seen[key] = k
                fires.add(k)
    return fires, held


def class9_triggers(r):
    """R-144 (VP DEV-73): {k: (side, key)} for the engine indices k on which the target shown on engine bar k−1 is traded
    through by one tick of its near price as of k−1 (dolP1), at most once per object, with the violations found on the way.
    The prices are compared on the tick grid (equality is not a hit); a bar's high / low include the bars skipped since the
    previous engine bar (R-56). Zones count at their first entry, as every other target."""
    if r._c9 is None:
        r.need("sh_side", "dolp1")
        dhe, E = hold_eval(), r.engine_bars()
        if r.candles and len(r.candles) == r.n:
            hi, lo = [num(c["high"]) for c in r.candles], [num(c["low"]) for c in r.candles]
        elif "h high" in r.plots and "h low" in r.plots:
            hi, lo = [num(x) for x in r.plots["h high"]], [num(x) for x in r.plots["h low"]]
        else:
            raise MissingField("candles not loaded")
        if not r.tick:
            raise MissingField("mintick unknown")
        trig, seen, bad = {}, set(), []
        for k in range(1, len(E)):
            p, i = E[k - 1], E[k]
            K = r.shown_key(p)
            if K is None:
                continue
            P = dhe.round_to_mintick(r.v("dolp1", p), r.tick)
            if P is None:
                bad.append({"bar": p, "why": "dolP1 is na while a target is shown"})
                continue
            w = range(max(p + 1, i - dhe.WIN_BACK), i + 1)
            hit = dhe.gt(max(hi[x] for x in w), P) if K[0] == 1 else dhe.lt(min(lo[x] for x in w), P)
            if hit and K not in seen:
                seen.add(K)
                trig[k] = K
        r._c9 = (trig, bad)
    return r._c9


def class14_triggers(r):
    """Engine indices where a subsystem j in 1..4 of R-106 item 12 moves from OK/WARMING to DEGRADED/BLOCKED (price
    j = 0 and feed j = 5 never raise it); before the first engine bar every subsystem counts as OK."""
    r.need("dq")
    C = r.tm["dq_codes"]
    good, bad = {C["OK"], C["WARMING"]}, {C["DEGRADED"], C["BLOCKED"]}
    E = r.engine_bars()
    out, prev = {}, None
    for k, i in enumerate(E):
        code = r.v("dq", i)
        if code is None:
            raise MissingField(f"{r.title('dq')} is na on engine bar {i}")
        for j in (1, 2, 3, 4):
            a = C["OK"] if prev is None else dq_slot(prev, j)
            b = dq_slot(code, j)
            if a in good and b in bad:
                out.setdefault(k, []).append(j)
        prev = code
    return out


def class_triggers(r, c):
    """{k: [keys]} of class c's events before the scope rules (9 R-144; 10-12 the selected event's destination 8 ranked at
    t−1, 9, 10 per side, DEV-58 VP-R6; 14 R-106 item 12; 15 per side, R-132). Raises MissingField."""
    if c == 9:
        return {k: [K] for k, K in class9_triggers(r)[0].items()}
    if c == 14:
        return {k: [(j, k) for j in js] for k, js in class14_triggers(r).items()}
    out, E = {}, r.engine_bars()
    if c in (10, 11, 12):
        r.need(*[f"sel_{f}_{s}" for f in ("dest", "kind", "tk", "ft") for s in ("up", "dn")],
               *([f"sel_ranked_{s}" for s in ("up", "dn")] if c == 10 else []))
        dest = r.tm["dest_by_class"][str(c)]
        for k, i in enumerate(E):
            for s in ("up", "dn"):
                if r.v(f"sel_dest_{s}", i) == dest and (c != 10 or r.v(f"sel_ranked_{s}", i) == 1):
                    key = tuple(r.v(f"sel_{f}_{s}", i) for f in ("kind", "tk", "ft"))
                    if None in key:
                        raise MissingField(f"class {c}: the selected event's key is na on bar {i} (R1 needs it)")
                    out.setdefault(k, []).append((s,) + key)
        return out
    if c == 15:
        r.need("ifvg_up", "ifvg_dn", "ifvg_ft_up", "ifvg_ft_dn")
        for k, i in enumerate(E):
            for s in ("up", "dn"):
                if r.v(f"ifvg_{s}", i) == 1:
                    if r.v(f"ifvg_ft_{s}", i) is None:
                        raise MissingField(f"class 15: the iFVG's formation time is na on bar {i} (R1 needs it)")
                    out.setdefault(k, []).append((s, r.v(f"ifvg_ft_{s}", i)))
        return out
    raise MissingField(f"class {c}: its trigger (the user's event list) is not exported")


def class_events(r, c):
    """(engine indices on which class c fired, bars it fired on that are not engine bars). From the fired mask, else from
    the alertcondition() records of its R-139 title. Raises MissingField when neither is there."""
    E = r.engine_bars()
    if r.title("alert_mask"):
        mask_known(r, "alert_mask")
        bars = {i for i in range(r.n) if c in r.classes(i)}
    else:
        ac = r.ac_bars()
        if ac is None:
            raise MissingField("no fired mask (" + " / ".join(r.tm["plots"]["alert_mask"]) + ") and no alertcondition() record")
        bars = ac[c]
    pos = {i: k for k, i in enumerate(E)}
    return {pos[i] for i in bars if i in pos}, sorted(i for i in bars if i not in pos)


def mask_known(r, role):
    """A mask that is na on an engine bar says nothing about that bar: NOT RUN, never "no event"."""
    na_ = [i for i in r.engine_bars() if r.v(role, i) is None]
    if na_:
        raise MissingField(f"{r.title(role)} is na on {len(na_)} engine bars (first: bar {na_[0]})")


def held_events(r, c):
    """Engine indices with class c's bit in the held mask, or None when it is not exported."""
    if r.missing("held_mask"):
        return None
    mask_known(r, "held_mask")
    return {k for k, i in enumerate(r.engine_bars()) if c in r.classes(i, "held_mask")}


def class_clause(r, c, extra=(), note=None):
    """Placement of a class 9-12, 14 or 15 (DEV-58 VP-R6, DEV-73): it fires exactly on its triggers that R1 and R2 let
    through (recomputed), every held trigger is flagged in the held mask and nothing else is. Without the mask the clause
    is NOT RUN when R1 or R2 holds an event back."""
    trig = class_triggers(r, c)
    ev, stray = class_events(r, c)
    held = held_events(r, c)
    fires, hexp = scope_rules(trig)
    E = r.engine_bars()
    bad = list(extra) + [{"bar": i, "why": f"class {c} on a bar that is not an engine bar"} for i in stray]
    bad += [{"bar": E[k], "why": f"class {c} off its trigger bar (misplaced or sent late)"} for k in sorted(ev - set(trig))]
    bad += [{"bar": E[k], "why": f"class {c} fired although R1 or R2 holds it back"} for k in sorted((ev & set(trig)) - fires)]
    bad += [{"bar": E[k], "why": "trigger without its event, not explained by R1 or R2"} for k in sorted(fires - ev)]
    if held is not None:
        bad += [{"bar": E[k], "why": "held flag that R1 and R2 do not explain"} for k in sorted(held - hexp)]
        bad += [{"bar": E[k], "why": "event held back and not flagged held"} for k in sorted(hexp - held)]
    # DEV-58: a trigger without its event must be flagged held; without the mask that cannot be seen
    nr = f"{len(hexp)} held-back events must carry their held flag; " + r.why_missing("held_mask") if held is None and hexp else None
    return clause(bad, len(E), note=note, nr=nr, triggers=len(trig), fired=len(ev), held=len(hexp),
                  held_mask="exported" if held is not None else "not exported: no event was held back" if not hexp else "not exported")


def run_clause(fn, *a, **kw):
    """fn's clause, or NOT RUN with the missing field."""
    try:
        return fn(*a, **kw)
    except MissingField as ex:
        return clause([], 0, nr=str(ex))


# --------------------------------------------------------------------------------------------------------------
# context
# --------------------------------------------------------------------------------------------------------------
NEVER = math.inf                       # LOCK's N_hold (R-169): no count of bars lets a rival replace the shown target


def bars_txt(n):
    """N_hold as a JSON-safe value for the report."""
    return "never (LOCK)" if n == NEVER else n


class Ctx:
    def __init__(self, variant="default", mode=None, class8=None, provisional=None, classes=None, horizon=None,
                 lookup=None, exact_trio=None):
        self.variant = variant or "default"
        va = self.variant.upper() == "V-ALERTS"
        self.mode = (mode or ("FAST" if self.variant.upper() == "V-FAST" else "BALANCED")).upper()
        self.class8_on = va if class8 is None else class8
        self.provisional_on = va if provisional is None else provisional
        if classes is not None:
            self.enabled = set(classes)
        else:
            self.enabled = set(CLASSES) if va else ({9} | ({8} if self.class8_on else set()))
        self.horizon = horizon
        self.n_ch = {"FAST": 1, "BALANCED": 2, "LOCK": 2}.get(self.mode)      # MATH F-30b; R-169: LOCK keeps N_CH 2
        self.n_hold = {"FAST": 1, "BALANCED": 2, "LOCK": NEVER}.get(self.mode)   # R-142: N_hold = N_CH; R-169: never in LOCK
        self.lookup = lookup or (lambda kind, sid: None)   # kind in {"pair", "learn", "control"}
        self.exact_trio = exact_trio


# --------------------------------------------------------------------------------------------------------------
# assertions (scenario level)
# --------------------------------------------------------------------------------------------------------------
def x_band(r, ctx):
    r.need("tgt_up", "tgt_dn", "dist_up", "dist_dn")
    E = r.engine_bars()
    viol, retained, unkeyed, checked = [], 0, 0, 0
    for k, i in enumerate(E):
        for s, dp in ((1, "dist_up"), (-1, "dist_dn")):
            if r.tgt(s, i) is None:
                if r.v("up_key" if s == 1 else "dn_key", i) is not None:
                    viol.append({"bar": i, "side": s, "why": "the side has a target (its key is exported) but the Target plot is na"})
                continue
            checked += 1
            d = r.v(dp, i)
            if d is None:
                viol.append({"bar": i, "side": s, "why": "target shown with Dist na"})
            elif 0.25 - EPS <= d <= 6.0 + EPS:
                continue
            elif not (-EPS <= d <= 6.6 + EPS and k > 0):
                viol.append({"bar": i, "side": s, "d": d})
            elif None in [r.v("up_key" if s == 1 else "dn_key", x) for x in (E[k - 1], i) if x == i or r.tgt(s, x) is not None]:
                unkeyed += 1
            elif r.key(s, E[k - 1]) == r.key(s, i):
                retained += 1     # DEV-51: an incumbent R-16 retains (d in [0, 6.6]) is reported, not a violation
            else:
                viol.append({"bar": i, "side": s, "d": d})
    cl = {"band": clause(viol, checked, retained_incumbents=retained,
                         nr=f"{unkeyed} targets in [0, 0.25) or (6, 6.6] ATR need their identity to be read as incumbents; "
                            + (r.why_missing("up_key", "dn_key") or "the key is na there") if unkeyed else None)}
    cl["no_target_label"] = run_clause(end_label_clause, r)
    return combine(cl)


def end_label_clause(r):
    """X-BAND / X-DOL second bullet (DEV-73): at the end the drawn DOL is the shown target (R-142's dolLv, which need not
    be T of its side), or the grey no-target label."""
    A = arch_strings()
    if not (A["no_target"] and A["label_up"] and A["label_dn"] and A["label_classic"]):
        return clause([], 0, nr="ARCH anchor for the DOL label strings not found")
    r.need("dol_side", "sh_side", "sh_price")
    E = r.engine_bars()
    if not E or not isinstance(r.draw.get("labels"), list):
        return clause([], 0, nr="no end-of-run drawings in the result" if E else None, note="no engine bar on this run")
    e = E[-1]
    s, P = r.side(e), r.shown_price(e)
    viol = []
    if P is None:
        if r.grey_label() is None:
            viol.append({"bar": e, "why": f"no target shown but no '{A['no_target']}' label"})
        if r.dol_labels():
            viol.append({"bar": e, "why": "a DOL target label is drawn while nothing is shown"})
    else:
        if r.end_label() is None:
            viol.append({"bar": e, "why": f"side {s} shown but no '{A['label_up'] if s == 1 else A['label_dn']}' label"})
        if len(r.dol_labels()) > 1:
            viol.append({"bar": e, "why": "more than one DOL target label"})
        if r.grey_label() is not None:
            viol.append({"bar": e, "why": "grey no-target label drawn while a target is shown"})
        if not drawn_at(r, P, r.v("sh_top", e), r.v("sh_bottom", e)):
            viol.append({"bar": e, "why": f"no line or box at the shown target {P}"})
    return clause(viol, 1)


def drawn_at(r, P, top=None, bot=None):
    for l in r.draw.get("lines") or [] if isinstance(r.draw.get("lines"), list) else []:
        if feq(l.get("y1"), P) or feq(l.get("y2"), P):
            return True
    for b in r.draw.get("boxes") or [] if isinstance(r.draw.get("boxes"), list) else []:
        t, bo = num(b.get("top")), num(b.get("bottom"))
        if t is not None and bo is not None and (bo - EPS <= P <= t + EPS or (feq(t, top) and feq(bo, bot))):
            return True
    return False


def x_arrive(r, ctx):
    if not r.candles:
        raise MissingField("candles not loaded (scenario data missing)")
    r.need("insert", "ins_price", "ins_side")
    items = [(i, int(r.v("ins_side", i)), r.v("ins_price", i)) for i in range(r.n)
             if r.v("insert", i) == 1 and r.v("ins_price", i) is not None and r.v("ins_side", i) in (1, -1)]
    viol = []
    for i, s, P in items:
        c = r.candles[i]
        through = (c["high"] >= P + r.tick if r.tick else c["high"] > P) if s == 1 else \
                  (c["low"] <= P - r.tick if r.tick else c["low"] < P)
        if through:
            viol.append({"bar": i, "side": s, "level": P, "high": c["high"], "low": c["low"]})
    return combine({"arrive": clause(viol, len(items), note=None if items else "no insertion on this run")})


def x_evt(r, ctx):
    cl = {}
    inv = r.get("inv")
    if inv is None:
        cl["invariants"] = clause([], 0, nr=r.why_missing("inv"))
    else:
        bad = [{"bar": i, "hits": num(x)} for i, x in enumerate(inv) if (num(x) or 0) != 0]
        cl["invariants"] = clause(bad, r.n)
    if r.missing("life_count_up", "life_count_dn"):
        cl["one_event_per_side_bar"] = clause([], 0, nr=r.why_missing("life_count_up", "life_count_dn"))
    else:
        bad = [{"bar": i, "side": s} for i in range(r.n) for s in ("up", "dn") if (r.v(f"life_count_{s}", i) or 0) > 1]
        cl["one_event_per_side_bar"] = clause(bad, r.n)
    w = r.why_missing("life_up", "life_dn", "life_key_up", "life_key_dn")
    if w:
        cl["one_sweep_per_key"] = clause([], 0, nr=w)
    else:
        sw = set(r.tm.get("sweep_events", [7, 8]))
        seen, bad, n = {}, [], 0
        for i in range(1, r.n):
            for s, role in ((1, "life_up"), (-1, "life_dn")):
                e = r.v(role, i)
                if e is None or int(e) not in sw:
                    continue
                k = r.v("life_key_up" if s == 1 else "life_key_dn", i)
                n += 1
                if k is None:
                    bad.append({"bar": i, "side": s, "why": "sweep event without its key"})
                elif (s, k) in seen:
                    bad.append({"bar": i, "side": s, "key": k, "first": seen[(s, k)]})
                else:
                    seen[(s, k)] = i
        cl["one_sweep_per_key"] = clause(bad, n, note=None if n else "no sweep event on this run")
    return combine(cl)


def x_merge(r, ctx):
    cl = {}
    if r.missing("tgt_up", "tgt_dn", "up_key", "dn_key"):
        cl["no_duplicate_keys"] = clause([], 0, nr=r.why_missing("tgt_up", "tgt_dn", "up_key", "dn_key"))
    else:
        bad, n = [], 0
        for i in r.engine_bars():
            ku, kd = r.key(1, i), r.key(-1, i)
            if ku is not None and kd is not None:
                n += 1
                if ku == kd:
                    bad.append({"bar": i, "key": ku})
        cl["no_duplicate_keys"] = clause(bad, n, note="only the two shown targets are exported; live pool lists are not")
    if r.missing("insert", "ins_near"):
        cl["creation_pairs"] = clause([], 0, nr=r.why_missing("insert", "ins_near") + "; DEV-44/DEV-51 need, on each "
                                      "insertion bar, the new point candidate's distance in ATR to the nearest live candidate "
                                      "of its merge class")
    else:
        bad, n = [], 0
        for i in range(r.n):
            d = r.v("ins_near", i)
            if r.v("insert", i) != 1 or d is None:
                continue
            n += 1
            if d < 0.10 - EPS:
                bad.append({"bar": i, "nearest_live_same_class_atr": d})
        cl["creation_pairs"] = clause(bad, n, note="DEV-44/DEV-51: judged on creation bars at insertion prices; pairs "
                                                   "that fall within 0.10*A later are not violations")
    if r.short == "S42":
        if r.missing("tgt_up", "tgt_dn", "up_key", "dn_key") or not r.candles:
            cl["S42_pools"] = clause([], 0, nr=r.why_missing("tgt_up", "tgt_dn", "up_key", "dn_key") or "candles not loaded")
        else:
            bad, n = [], 0
            for s, lvl in ((1, 101.00), (-1, 100.00)):
                keys, untraded = set(), True
                for i in range(r.n):
                    c = r.candles[i]
                    if (s == 1 and c["high"] >= lvl + (r.tick or EPS)) or (s == -1 and c["low"] <= lvl - (r.tick or EPS)):
                        untraded = False
                    if untraded and feq(r.tgt(s, i), lvl):
                        keys.add(r.key(s, i))
                if keys:
                    n += 1
                    if len(keys) != 1:
                        bad.append({"side": s, "level": lvl, "keys": sorted(map(str, keys))[:5]})
            cl["S42_pools"] = clause(bad, n, note="read through the shown targets: one key at the level while untraded")
    return combine(cl)


def life_seq(r):
    out = []
    for i in range(r.n):
        for s, role in ((1, "life_up"), (-1, "life_dn")):
            e = r.v(role, i)
            if e:
                out.append((i, s, int(e), r.v("life_key_up" if s == 1 else "life_key_dn", i)))
    return out


def x_life(r, ctx):
    if r.short not in LIFE_SCEN:
        return verdict(NA, "X-LIFE reads the planted constructions " + ", ".join(LIFE_SCEN))
    r.need("life_up", "life_dn", "life_key_up", "life_key_dn")
    o = ctx.lookup("pair", r.id)
    if o is None:
        return verdict(NOTRUN, "needs the other SUT's result (--pair-tag)")
    w = o.why_missing("life_up", "life_dn", "life_key_up", "life_key_dn")
    if w:
        return verdict(NOTRUN, "the other SUT's result: " + w)
    a, b = life_seq(r), life_seq(o)
    viol = []
    if a != b:
        for x, y in zip(a, b):
            if x != y:
                viol.append({"this": x, "other": y})
                break
        if len(a) != len(b):
            viol.append({"len_this": len(a), "len_other": len(b)})
    return combine({"sequence": clause(viol, max(len(a), len(b), 1))})


def x_learn(r, ctx):
    o = ctx.lookup("learn", r.id)
    if o is None:
        return verdict(NOTRUN, "needs the V-LEARN run of this scenario (--learn-tag)")
    # targets, Draw Scores, the shown target and its hold, the ranking (F-30b's rank-1 candidate per side and the pPriors)
    # and leadSide / approaching (packed in the probe's flags): the learner may change none of them
    want = ("tgt_up", "tgt_dn", "ds_up", "ds_dn", "dol_side", "up_key", "dn_key", "sh_key", "sh_price", "dolwhy", "hch",
            "cand_key_up", "cand_key_dn", "p_up", "p_dn", "flags")
    roles = [x for x in want if r.title(x) and o.title(x)]
    absent = [x for x in want if x not in roles]
    viol = []
    for role in roles:
        a, b = r.get(role), o.get(role)
        for i in range(min(len(a), len(b))):
            if num(a[i]) != num(b[i]):
                viol.append({"role": role, "bar": i, "default": num(a[i]), "learn_off": num(b[i])})
                break
        if len(a) != len(b):
            viol.append({"role": role, "len": [len(a), len(b)]})
    cl = {"bit_identical": clause(viol, len(roles))}
    if absent:
        cl["roles_absent"] = clause([], 0, nr=r.why_missing(*absent) or "the V-LEARN run: " + str(o.why_missing(*absent)))
    return combine(cl)


def x_volinv(r, ctx):
    if r.short not in VOLUME_SCEN:
        return verdict(NA, "X-VOLINV reads S15-S18 against their controls")
    o = ctx.lookup("control", r.id)
    cl = {}
    if o is None:
        cl["price_only_equal"] = clause([], 0, nr=f"control {VOLUME_SCEN[r.short]} result missing")
    else:
        # the packed data-quality words carry the volume state in one digit: their other digits are compared below
        words = [t for t in r.plots if t in o.plots and t.endswith("dqCode")]
        skip = {t for role in r.tm.get("volume_roles", []) for t in r.tm["plots"].get(role, [])} | set(words)
        common = [t for t in r.plots if t in o.plots and t not in skip]
        viol = []
        for t in common:
            a, b = r.plots[t], o.plots[t]
            for i in range(min(len(a), len(b))):
                if not feq(a[i], b[i]):
                    viol.append({"plot": t, "bar": i, "scenario": num(a[i]), "control": num(b[i])})
                    break
        cl["price_only_equal"] = clause(viol, len(common), note="every common plot but the volume roles " + str(sorted(skip)))
        cl["fields_equal_sets"] = clause([{"plot": t} for t in sorted(set(r.plots) ^ set(o.plots))], len(common) + len(skip))
        if r.missing("dq") or o.missing("dq"):
            cl["dq_other_slots_equal"] = clause([], 0, nr=r.why_missing("dq") or o.why_missing("dq"))
        else:
            bad = []
            for t in words:
                for i, (a, b) in enumerate(zip(r.plots[t], o.plots[t])):
                    a, b = num(a), num(b)
                    if (a is None) != (b is None) or (a is not None and
                                                      any(dq_slot(a, j) != dq_slot(b, j) for j in (0, 1, 2, 3, 5))):
                        bad.append({"plot": t, "bar": i})
            cl["dq_other_slots_equal"] = clause(bad[:50], min(r.n, o.n))
    C = r.tm["dq_codes"]
    if r.missing("dq"):
        cl["volume_degraded_not_blocked"] = clause([], 0, nr=r.why_missing("dq"))
    elif not r.candles:
        cl["volume_degraded_not_blocked"] = clause([], 0, nr="candles not loaded")
    else:
        bad, n = [], 0
        for i in r.engine_bars():
            st = dq_slot(r.v("dq", i), 4)
            if st is None:
                continue
            n += 1
            vol = num(r.candles[i].get("volume"))
            if st == C["BLOCKED"] or (vol is None and st != C["DEGRADED"]):
                bad.append({"bar": i, "volume_state": st})
        cl["volume_degraded_not_blocked"] = clause(bad, n)
    txt = [t for _, t in r.strings() if "volume" in t.lower()]
    if not txt:
        cl["volume_readouts"] = clause([], 0, na="no rendered string mentions volume (readouts OFF or not captured)")
    else:
        bad = [t[:80] for t in txt if not re.search(r"n/a|UNAVAILABLE|unavailable|warming", t)]
        cl["volume_readouts"] = clause(bad, len(txt))
    return combine(cl)


def x_k4(r, ctx):
    """X-K4 = VP-H2."""
    cl = {}
    w = r.why_missing("k4on", "reach_up", "reach_dn")
    if w:
        cl["reach_na_when_gate_off"] = clause([], 0, nr=w)
    else:
        bad, n = [], 0
        for role in ("reach_up", "reach_dn"):
            for i in range(r.n):
                if r.v("k4on", i) != 1:
                    n += 1
                    if r.v(role, i) is not None:
                        bad.append({"bar": i, "plot": r.title(role), "value": r.v(role, i)})
        cl["reach_na_when_gate_off"] = clause(bad, n)
    # DEV-81: ARCH's one whitelisted band name is taken out as a whole word, then every "%" left must be typed. An anchor that
    # ARCH no longer carries gives None: nothing is taken out.
    band = arch_strings()["band_txt"]
    cut = re.compile(r"(?<![\w.,%±−+-])" + re.escape(band) + r"(?!\w)") if band else None
    S = [(w, t, cut.sub("", t) if cut else t) for w, t in r.strings()]
    named = sum(1 for _, t, u in S if t != u)
    S = [(w, u) for w, _, u in S if "%" in u]
    bad = [{"where": w, "text": t[:100]} for w, t in S if "±" not in t and "n " not in t]
    loose = sum(1 for _, t in S if "±" not in t and "n " in t and not re.search(r"(^|[^A-Za-z])n [0-9]", t))
    cl["percent_typed"] = clause(bad, len(S), note="no rendered string carries '%'" if not S else None,
                                 loose_n_matches=loose, band_names=named)
    if not S:
        cl["percent_typed"] = {"status": PASS, "checked": len(r.strings()), "violations": 0,
                               "band_names": named,
                               "note": "no rendered string carries '%' outside the band name (vacuous over the captured strings)"} \
            if r.strings() else clause([], 0, nr="no rendered strings captured")
    return combine(cl)


def x_warm(r, ctx):
    A = arch_strings()
    cl = {}
    W = min(WARM_BARS, r.n)
    bad, n = [], 0
    r.need("ds_up", "ds_dn", "reach_up", "reach_dn", "k4on", "volpct", "coverage", "dq")
    for role in ("ds_up", "ds_dn", "reach_up", "reach_dn"):
        for i in range(W):
            n += 1
            if r.v(role, i) is not None:
                bad.append({"bar": i, "plot": r.title(role), "value": r.v(role, i)})
    for i in range(W):
        n += 1
        if r.v("k4on", i) == 1:
            bad.append({"bar": i, "plot": r.title("k4on"), "value": 1})
    cl["no_rank_no_k4_before_513"] = clause(bad[:50] if bad else [], n, note=None)
    if bad:
        cl["no_rank_no_k4_before_513"]["violations"] = len(bad)
    bad0, n0 = [], 0
    for role in ("ds_up", "ds_dn", "reach_up", "reach_dn", "volpct", "coverage"):
        s = r.get(role)
        for i in range(W):
            n0 += 1
            if num(s[i]) == 0:
                bad0.append({"bar": i, "plot": r.title(role)})
    cl["never_zero_while_warming"] = clause(bad0, n0)
    badq = [{"bar": i} for i in r.engine_bars() if i < WARM_BARS
            and dq_slot(r.v("dq", i), 1) != r.tm["dq_codes"]["WARMING"]]
    cl["dq_volatility_warming"] = clause(badq, len([i for i in r.engine_bars() if i < WARM_BARS]))
    E = r.engine_bars()
    e = E[-1] if E else None
    if e is None or e >= WARM_BARS:
        cl["warming_label_line"] = clause([], 0, na="the run ends after bar 513, so the end label is past warm-up")
    elif r.missing("dol_side"):
        cl["warming_label_line"] = clause([], 0, nr=r.why_missing("dol_side"))
    else:
        want = next((w for w in A["dq_words"]["volatility"] if "513" in w), None)
        lab = r.end_label() if r.side(e) else None
        if not want or not A["ds_warm"] or not A["ds_warm_classic"]:
            cl["warming_label_line"] = clause([], 0, nr="ARCH warming words not found")
        elif lab is None:
            cl["warming_label_line"] = clause([], 0, na="no DOL target label at the end; R-106 item 5 puts the line on it")
        elif lab["cut"]:
            cl["warming_label_line"] = clause([], 0, nr="label text cut at 80 characters by the runner and no HTX dump")
        else:
            txt = lab["text"]
            bad = [] if re.search(words_regex(want), txt) else [{"label": txt[:100], "want": want}]
            words = A["ds_warm_classic"] if lab["look"] == "classic" else A["ds_warm"]
            if words not in txt:
                bad.append({"label": txt[:100], "want": words})
            cl["warming_label_line"] = clause(bad, 1)
    return combine(cl)


def x_gap(r, ctx):
    if not r.candles:
        raise MissingField("candles not loaded")
    r.need("gap", "atr")
    bad, ties, n, fired = [], 0, 0, []
    for i in range(1, r.n):
        A1 = r.v("atr", i - 1)
        g = r.v("gap", i)
        if A1 is None or g is None:
            continue
        n += 1
        lhs = abs(r.candles[i]["open"] - r.candles[i - 1]["close"])
        exp = lhs > 4.0 * A1
        if int(g == 1) != int(exp):
            if abs(lhs - 4.0 * A1) <= EPS * max(1.0, lhs):
                ties += 1
            else:
                bad.append({"bar": i, "flag": g, "expected": int(exp), "gap": lhs, "4A": 4.0 * A1})
        if g == 1:
            fired.append(i)
    listing = {}
    for name, bars in (r.sc.get("events") or {}).items() if isinstance(r.sc.get("events"), dict) else []:
        if name in ("gap_bars", "roll_bars") and isinstance(bars, list) and all(isinstance(b, int) for b in bars):
            listing[name] = {b: (r.v("gap", b) == 1) for b in bars if 0 <= b < r.n}
    hole = [i for i in range(r.n) if r.v("hole", i) == 1] if r.title("hole") else None
    return combine({"gap_oracle": clause(bad, n, near_ties=ties, gap_bars=fired[:20])},
                   planted_listing=listing, hole_bars=None if hole is None else hole[:50])


def x_htfq(r, ctx):
    rows = r.tm.get("htf_rows") or []
    if not rows:
        raise MissingField("no HTF row validity field exported (title map 'htf_rows' is empty)")
    try:
        chart = {"W": 10080, "D": 1440}.get(str(r.sc.get("tf")), None) or int(r.sc.get("tf"))
    except (TypeError, ValueError):
        raise MissingField("chart TF unknown")
    bad, n = [], 0
    for row in rows:
        tfm, q = row.get("tf_minutes"), r.plots.get(row.get("q"))
        if q is None or tfm is None:
            raise MissingField(f"HTF row field not exported: {row.get('q')}")
        if tfm > chart:
            continue
        for i in range(r.n):
            n += 1
            if num(q[i]) not in (0.0, None):
                bad.append({"row_tf": tfm, "bar": i, "q": num(q[i])})
                break
    return combine({"rows_at_or_below_chart_tf": clause(bad, n)})


def expected_sessions(ms, wins, shift_h=0):
    out = 0
    for b, (name, S, E_, zone) in enumerate(wins):
        t = dt.datetime.fromtimestamp(ms / 1000 + shift_h * 3600, dt.timezone.utc).astimezone(ZoneInfo(zone))
        m = t.hour * 60 + t.minute
        if int(S[:2]) * 60 + int(S[2:]) <= m < int(E_[:2]) * 60 + int(E_[2:]):
            out |= 1 << b
    return out


def bit_runs(bits):
    out, st = [], None
    for i, x in enumerate(bits + [0]):
        if x == 1 and st is None:
            st = i
        elif x != 1 and st is not None:
            out.append((st, i - 1))
            st = None
    return out


def x_dst(r, ctx):
    if r.short not in DST_SCEN:
        return verdict(NA, "X-DST reads S27 (session flags) and S30-S32")
    wins = arch_strings()["sessions"]
    if not wins:
        raise MissingField("ARCH §17 session windows not found")
    names = r.tm.get("session_bits", [])
    order = [next(w for w in wins if w[0] == nm) for nm in names if any(w[0] == nm for w in wins)]
    cl = {}
    if r.missing("sess"):
        cl["D1_offset_errors"] = clause([], 0, nr=r.why_missing("sess"))
    else:
        off, tokyo, other, n = [], [], [], 0
        T = r.times
        for b, (nm, S, E_, zone) in enumerate(order):
            got = [None if r.v("sess", i) is None else (int(r.v("sess", i)) >> b) & 1 for i in range(r.n)]
            exp = [(expected_sessions(T[i], order) >> b) & 1 for i in range(r.n)]
            day = lambda i: dt.datetime.fromtimestamp(T[i] / 1000, dt.timezone.utc).astimezone(ZoneInfo(zone)).date()
            er = {day(s0): (s0, e0) for s0, e0 in bit_runs(exp)}
            for s0, e0 in bit_runs(got):
                n += 1
                m = er.get(day(s0))
                if m is None:
                    (tokyo if nm == "Asia" else other).append({"session": nm, "bar": s0, "why": "window on a day with none expected"})
                    continue
                # a window cut by the file start/end (or a start-up gate at bar 0) is compared on its inner edge only
                d0 = 0 if (s0 == 0 or m[0] == 0) else T[s0] - T[m[0]]
                d1 = 0 if (e0 == r.n - 1 or m[1] == r.n - 1) else T[e0] - T[m[1]]
                if d0 == 0 and d1 == 0:
                    continue
                item = {"session": nm, "bar": s0, "start_shift_min": d0 / 60000, "end_shift_min": d1 / 60000}
                if nm == "Asia":
                    tokyo.append(item)
                elif 3600000 in (abs(d0), abs(d1)):
                    off.append(item)
                else:
                    other.append(item)
        cl["D1_offset_errors"] = clause(off, n, other_mismatches=len(other), other_examples=other[:5],
                                        note="window by window: a probe window shifted by one hour of clock against the "
                                             "home-zone window of its local date (dst_check.py D1 rule, APEX sessions)")
        cl["D1_tokyo_fixed"] = clause(tokyo, n)
    if r.missing("newmask"):
        cl["D2_D3_boundaries"] = clause([], 0, nr=r.why_missing("newmask"))
    else:
        sys.path.insert(0, STRESS)
        try:
            import dst_check as dc
        finally:
            sys.path.remove(STRESS)
        exp_d = dc.change([dc.trading_date(t) for t in r.times])
        exp_w = dc.change([dc.trading_date(t).isocalendar()[:2] for t in r.times])
        bad = []
        for nm, exp in (("dnew", exp_d), ("wnew", exp_w)):
            b = r.tm["new_mask_bits"][nm]
            for i in range(1, r.n):
                m = r.v("newmask", i)
                got = None if m is None else (int(m) >> b) & 1
                if got != exp[i]:
                    bad.append({"bar": i, nm: got, "expected": exp[i]})
        cl["D2_D3_boundaries"] = clause(bad, max(r.n - 1, 0))
    return combine(cl)


def x_path(r, ctx):
    cl = {}
    paths = [p for p in (r.draw.get("polylines") or []) if isinstance(p, dict) and
             (p.get("role") == "path" or (not p.get("closed") and len({num(q.get("price")) for q in p.get("points", [])}) == 1))]
    E = r.engine_bars()
    if not paths:
        cl["path_end"] = clause([], 0, na="no path drawn (the path is OFF by default, R-106)")
    elif not r.candles or not E:
        cl["path_end"] = clause([], 0, nr="candles not loaded or no engine bar")
    else:
        c = r.candles[E[-1]]["close"]
        bad = [{"end": num(p["points"][-1].get("price")), "close": c} for p in paths if p.get("points")
               and not feq(p["points"][-1].get("price"), c)]
        cl["path_end"] = clause(bad, len(paths))
    if r.missing("q10", "q90", "q50", "q10H", "q90H"):
        cl["quantile_order"] = clause([], 0, nr=r.why_missing("q10", "q90", "q50", "q10H", "q90H"))
    else:
        # q50H is a move at H, not a price: it is ordered against q10H / q90H; the plotted q10 <= q90 is checked as well
        bad, n = [], 0
        le = lambda a, b: a <= b + EPS * max(1, abs(b))
        for i in range(r.n):
            a, b = r.v("q10", i), r.v("q90", i)
            lo, m, hi = r.v("q10H", i), r.v("q50", i), r.v("q90H", i)
            if a is None and b is None and lo is None and m is None and hi is None:
                continue
            n += 1
            if (a is None) != (b is None) or (a is not None and not le(a, b)) or \
                    len({x is None for x in (lo, m, hi)}) != 1 or (lo is not None and not (le(lo, m) and le(m, hi))):
                bad.append({"bar": i, "q10": a, "q90": b, "q10H": lo, "q50H": m, "q90H": hi})
        cl["quantile_order"] = clause(bad, n, note="q10H <= q50H <= q90H and plotted q10 <= q90" if n else
                                      "the range is na on the whole run")
    need = ("cone_status", "cone_raw", "cone_code", "terc", "nh0", "nh1", "nh2", "horizon")
    if r.missing(*need):
        cl["cone_status"] = clause([], 0, nr=r.why_missing(*need))
    else:
        # n_eff = nH[tercile] / H, pooled = the sum of nH / H (ARCH §9.2, R-32): NORMAL >= 25, PROVISIONAL >= 10, U0 below 10 with
        # pooled >= 10, else NONE; a cap (coneCode's thousands digit) shows NORMAL as PROVISIONAL and changes nothing else
        C = r.tm["cone_status_codes"]
        bad, n, capped = [], 0, 0
        for i in r.engine_bars():
            st, raw, code, g, H = (r.v(x, i) for x in ("cone_status", "cone_raw", "cone_code", "terc", "horizon"))
            nh = [r.v(f"nh{k}", i) for k in range(3)]
            if st is None and raw is None:
                continue
            n += 1
            if g is None:
                exp = C["NONE"]
            elif not H or None in nh or code is None:
                bad.append({"bar": i, "why": "n_eff, H or coneCode na with a tercile"})
                continue
            else:
                ne, pooled = nh[int(g)], sum(nh)
                exp = C["NORMAL"] if ne >= 25 * H else C["PROVISIONAL"] if ne >= 10 * H else C["U0"] if pooled >= 10 * H else C["NONE"]
            cap = int(code or 0) // 1000 % 10
            shown = C["PROVISIONAL"] if cap and exp == C["NORMAL"] else exp
            capped += shown != exp
            if raw != exp or st != shown:
                bad.append({"bar": i, "status": st, "raw": raw, "expected": [shown, exp], "cap": cap, "nH": nh, "tercile": g, "H": H})
        cl["cone_status"] = clause(bad, n, capped_reported=capped)
    return combine(cl)


def x_why(r, ctx):
    r.need("tgt_up", "tgt_dn", "up_key", "dn_key", "why_up", "why_dn")
    E = r.engine_bars()
    bad, n, codes = [], 0, {}
    for k in range(1, len(E)):
        p, i = E[k - 1], E[k]
        for s, role in ((1, "why_up"), (-1, "why_dn")):
            w = r.v(role, i)
            if w == 7:
                bad.append({"bar": i, "side": s, "why": 7, "note": "code 7 = unexplained"})
            if r.key(s, p) != r.key(s, i):
                n += 1
                codes[w] = codes.get(w, 0) + 1
                if w is None or int(w) not in (1, 2, 3, 4, 5, 6):
                    bad.append({"bar": i, "side": s, "why": w, "from": r.key(s, p), "to": r.key(s, i)})
    return combine({"cause_codes": clause(bad, n, code_counts={str(k): v for k, v in codes.items()})})


def x_caps(r, ctx):
    A = arch_strings()
    cl = {}
    caps = A["caps"]
    bad = []
    for t in ("lines", "boxes", "labels", "polylines"):
        c = r.count(t)
        if c > CAP_PER_TYPE:
            bad.append({"type": t, "count": c, "cap": CAP_PER_TYPE})
        if caps and c > caps[t]:
            bad.append({"type": t, "count": c, "arch_worst_case": caps[t]})
    if r.count("polylines") > CAP_POLYLINES:
        bad.append({"type": "polylines", "count": r.count("polylines"), "cap": CAP_POLYLINES})
    cl["object_counts"] = clause(bad, 4, nr=None if caps else "ARCH worst case not found")
    if not isinstance(r.draw.get("labels"), list):
        cl["object_counts"] = clause([], 0, nr="no end-of-run drawings in the result")
    sz = [t for t in r.tm.get("size_titles", []) if t in r.plots]
    if not sz:
        cl["arrays"] = clause([], 0, nr="collection sizes not exported (" + " / ".join(r.tm.get("size_titles", [])) + ")")
    else:
        bad = [{"plot": t, "bar": i, "size": num(x)} for t in sz for i, x in enumerate(r.plots[t])
               if (num(x) or 0) >= CAP_ARRAY]
        cl["arrays"] = clause(bad[:20], len(sz), read=sz)
        if not r.tm.get("size_complete"):
            cl["arrays_not_exported"] = clause([], 0, nr="only " + ", ".join(sz) + " are exported; the script's other "
                                               "collections have no size field")
    cl["live_target_drawn"] = run_clause(live_target_clause, r)
    return combine(cl)


def live_target_clause(r):
    r.need("sh_side", "sh_price")
    E = r.engine_bars()
    P = r.shown_price(E[-1]) if E else None
    if P is None:
        return clause([], 0, na="no target shown at the end")
    if not isinstance(r.draw.get("lines"), list):
        return clause([], 0, nr="no end-of-run drawings in the result")
    ok = drawn_at(r, P, r.v("sh_top", E[-1]), r.v("sh_bottom", E[-1]))
    return clause([] if ok else [{"bar": E[-1], "price": P}], 1)


def not_run_list(pairs):
    """[(class, reason)] as one NOT RUN reason, or None."""
    return "; ".join(f"class {c}: {w}" for c, w in pairs) or None


def fired_keys(r, c, ev):
    """[(k, keys)]: per engine bar k on which class c fired, the keys (DEV-58 R1) of its events on that bar."""
    E = r.engine_bars()
    if c == 8:
        if not r.missing("ann8_side", "ann8_kind", "ann8_keyTk", "ann8_formT"):
            return [(k, [tuple(r.v("ann8_" + f, E[k]) for f in ("side", "kind", "keyTk", "formT"))]) for k in sorted(ev)]
        return [(k, [r.shown_key(E[k])]) for k in sorted(ev)]
    if c == 9:
        return [(k, [r.shown_key(E[k - 1]) if k else None]) for k in sorted(ev)]
    if c == 13 and ev:
        raise MissingField("the event's time (its R1 key) is not exported")
    trig = class_triggers(r, c) if ev else {}
    return [(k, trig.get(k, [])) for k in sorted(ev)]


def class8_clause(r):
    """DEV-58 X-DOL third bullet: class 8 fires on the first engine bar on which the shown (side, key) differs from the
    last announced one and R1 / R2 allow it; a change that waits is flagged held where the held mask is exported."""
    E = r.engine_bars()
    keys = [r.shown_key(i) for i in E]
    exp = replay_class8(keys)
    ev, stray = class_events(r, 8)
    bad = [{"bar": i, "why": "class 8 on a bar that is not an engine bar"} for i in stray]
    bad += [{"bar": E[k], "event": k in ev, "expected": x} for k, x in enumerate(exp) if (k in ev) != x]
    held = held_events(r, 8)
    if held is not None:
        last = None
        for k, sk in enumerate(keys):
            wait = sk is not None and sk != last and not exp[k]
            last = None if sk is None else sk if exp[k] else last
            if wait != (k in held):
                bad.append({"bar": E[k], "why": "class 8 change waiting" if wait else "no class 8 change waiting",
                            "held_flag": k in held})
    return clause(bad, len(E), events=len(ev), held_mask="exported" if held is not None else "not exported")


def class9_clause(r):
    """DEV-73: class 9 fires exactly on the first one-tick trade-through of the shown target's near price as of the
    previous engine bar, once per object, except where R2 holds it back."""
    return class_clause(r, 9, extra=class9_triggers(r)[1],
                        note="R-144: high > dolP1 / low < dolP1 on the tick grid since the previous engine bar, once per object")


def class13_clause(r):
    """Class 13 reads the user's event list, which no result exports. With the events subsystem DEGRADED (list empty or
    stale: "event risk unknown", R-131) on every engine bar no event can be ahead, so any class 13 event is a defect."""
    r.need("dq")
    E = r.engine_bars()
    unknown = all(r.v("dq", i) is not None and dq_slot(r.v("dq", i), 3) == r.tm["dq_codes"]["DEGRADED"] for i in E)
    if not unknown:
        raise MissingField("class 13: the event list is in use and its times are not exported")
    ev, stray = class_events(r, 13)
    return clause([{"bar": i, "why": "class 13 without an event list"} for i in stray + [E[k] for k in sorted(ev)]], len(E),
                  note="event list empty or stale on every engine bar")


def x_alert(r, ctx):
    cl = {}
    E = r.engine_bars()
    msgs = [a for a in r.alerts if a.get("type") == "alert"]
    # (a) one bundled alert() per bar
    pref = str(r.tm.get("provisional_prefix", "PROVISIONAL"))
    prov = [a for a in msgs if "provisional" in str(a.get("message", "")).lower()]
    # only a message that starts with the prefix is the separate provisional alert() (R-106 item 6, R-138); any other
    # message stays in the bundle count, so a mislabelled second alert() on a bar still fails (a)
    pids = {id(a) for a in prov if str(a.get("message", "")).startswith(pref)}
    no_list = None if r.has_alert_list else "the result has no alert records"
    per = {}
    for a in msgs:
        if id(a) not in pids:
            per[a.get("bar")] = per.get(a.get("bar"), 0) + 1
    cl["one_bundle_per_bar"] = clause([{"bar": b, "alerts": c} for b, c in per.items() if c > 1], r.n, nr=no_list)
    try:
        evs = {c: class_events(r, c)[0] for c in CLASSES}
    except MissingField as ex:
        evs = None
        for k in ("dedupe_10", "no_4_of_5"):
            cl[k] = clause([], 0, nr=str(ex))
    if evs is not None:
        # (b) R1: the same key not twice within 10 engine bars. A fired bar whose every event repeats a key is a defect
        bad, n, open_ = [], 0, []
        for c in CLASSES:
            try:
                fk = fired_keys(r, c, evs[c])
            except MissingField as ex:
                open_.append((c, str(ex)))
                continue
            last = {}
            for k, keys in fk:
                if c == 14 or not keys or None in keys:   # 14: (subsystem, bar time) never repeats; no key: see late_events
                    n += c == 14
                    continue
                n += 1
                rep = [q for q in keys if q in last and k - last[q] <= DEDUPE]
                if len(rep) == len(keys):
                    bad.append({"class": c, "bar": E[k], "key": str(keys[0]), "previous_bar": E[last[keys[0]]]})
                for q in keys:
                    if q not in rep:
                        last[q] = k
        cl["dedupe_10"] = clause(bad, n, nr=not_run_list(open_), note=None if n else "no event on this run")
        # (c) R2 on engine and chart bars
        bad, n = [], 0
        for c in CLASSES:
            on = {E[k] for k in evs[c]}
            for name, seq in (("engine", [i in on for i in E]), ("chart", [i in on for i in range(r.n)])):
                for j in range(0, max(0, len(seq) - STORM_W + 1)):
                    n += 1
                    if sum(seq[j:j + STORM_W]) >= STORM_K:
                        bad.append({"class": c, "bars": name, "window_start": j})
                        break
        cl["no_4_of_5"] = clause(bad, n)
        # the two outputs of one event: the fired mask and the alertcondition() records
        ac = r.ac_bars()
        if r.title("alert_mask") and ac is not None:
            m = {c: {E[k] for k in evs[c]} | set(class_events(r, c)[1]) for c in CLASSES}
            bad = [{"class": c, "bar": b, "mask": b in m[c], "alertcondition": b in ac[c]}
                   for c in CLASSES for b in sorted(m[c] ^ ac[c])]
            cl["alertcondition_matches_mask"] = clause(bad, len(CLASSES))
    # (f) held-back events of classes 9-15 are counted, never sent late; class 14's transitions (R-106 item 12)
    for c in range(9, 16):
        name = "class14_transitions" if c == 14 else f"late_events_{c}"
        cl[name] = run_clause(class9_clause, r) if c == 9 else run_clause(class13_clause, r) if c == 13 \
            else run_clause(class_clause, r, c)
    # (d) class 8: on default runs 0 class 8 messages (DEV-71; its flag and alertcondition() are not gated by the toggle);
    # with class 8 on, keyed by the shown (side, key) at the event bar
    phrases = [p.lower() for p in r.tm.get("class_phrases", {}).get("8", [])]
    msgs8 = [a for a in msgs if any(p in str(a.get("message", "")).lower() for p in phrases)]
    if not ctx.class8_on:
        cl["class8_off_default"] = clause([{"bar": a.get("bar"), "message": str(a.get("message"))[:80]} for a in msgs8],
                                          max(len(msgs), 1), nr=no_list)
    elif evs is not None:
        cl["class8_key"] = run_clause(class8_key_clause, r, evs[8])
    # (g) provisional sweep
    if not ctx.provisional_on:
        cl["provisional_opt_in"] = clause([{"bar": a.get("bar"), "message": str(a.get("message"))[:80]} for a in prov],
                                          max(len(r.alerts), 1), nr=no_list)
    else:
        bad = [{"bar": a.get("bar"), "message": str(a.get("message"))[:80]} for a in prov if id(a) not in pids]
        cl["provisional_prefix"] = clause(bad, len(prov), note="no provisional alert on this run" if not prov else None, nr=no_list)
    return combine(cl)


def class8_key_clause(r, ev):
    r.need("ann8_side", "ann8_kind", "ann8_keyTk", "ann8_formT", "sh_side", "sh_kind", "sh_keyTk", "sh_formT")
    E, bad = r.engine_bars(), []
    for k in sorted(ev):
        i = E[k]
        ann = [r.v("ann8_" + f, i) for f in ("side", "kind", "keyTk", "formT")]
        shown = [r.v("sh_" + f, i) for f in ("side", "kind", "keyTk", "formT")]
        if ann != shown:
            bad.append({"bar": i, "announced": ann, "shown": shown})
    return clause(bad, len(ev), note="no class 8 event on this run" if not ev else None)


def shown_changes(r):
    """[(k, previous (side, key) or None, new (side, key) or None, dolWhy)] over the engine bars: every change of the shown
    target. The same key shown again after its own hold ended is a change too where hStartB says the hold restarted."""
    r.need("dolwhy", "hstart")
    E, out, prev = r.engine_bars(), [], None
    for k, i in enumerate(E):
        cur = r.shown_key(i)
        restart = cur is not None and cur == prev and k and r.v("hstart", i) != r.v("hstart", E[k - 1])
        if cur != prev or restart:
            w = r.v("dolwhy", i)
            out.append((k, prev, cur, None if w is None else int(w)))
        prev = cur
    return out


def outcome_regex(why):
    """R-147's outcome line for a cause code, as a regex; None when an ARCH anchor is missing."""
    A = arch_strings()
    t, rs = A["outcome"].get(why), A["outcome_reasons"]
    if not t or (why == 3 and not rs):
        return None
    return "^" + re.escape(t).replace(re.escape("<old>"), ".+").replace(
        re.escape("<reason>"), "(?:" + "|".join(map(re.escape, rs or [])) + ")") + "$"


def x_dol_outcome(r):
    """R-147: for 3 engine bars after a change of the shown target the label carries the ended target's outcome line,
    by dolWhy; at any other time it carries none. On the last engine bar's label (the grey label included) and, where the
    S17 text probe dumped them, on every engine bar's label text."""
    E, ch = r.engine_bars(), shown_changes(r)
    if not E:
        return clause([], 0)
    rx = {w: outcome_regex(w) for w in (2, 3, 4, 5)}
    if None in rx.values():
        return clause([], 0, nr="ARCH anchor for R-147's outcome lines not found")
    texts, cut = {}, None
    for k, i in enumerate(E):
        if i in r.dumps and r.dumps[i][0]:
            texts[k] = r.dumps[i][0]
    e = len(E) - 1
    if e not in texts:
        lab = r.end_label() if r.shown_key(E[e]) else None
        g = r.grey_label() if r.shown_key(E[e]) is None else None
        if lab:
            texts[e], cut = lab["text"], lab["cut"]
        elif g:
            texts[e], cut = str(g.get("text", "")), r.truncated(str(g.get("text", "")))
    if not texts:
        return clause([], 0, nr=None if isinstance(r.draw.get("labels"), list) else "no end-of-run drawings in the result",
                      note="no DOL label at the end of the run")
    bad = []
    for k, txt in sorted(texts.items()):
        c = [x for x in ch if x[0] <= k]
        want = c[-1][3] if c and c[-1][1] is not None and k - c[-1][0] < OUT_BARS else None
        got = [x for x in txt.split("\n") if x.startswith("previous:")]
        part = bool(cut) and k == e
        if want is None:
            if got:
                bad.append({"bar": E[k], "why": "outcome line without a change in the last 3 engine bars", "line": got[0]})
        elif want not in rx:
            bad.append({"bar": E[k], "why": f"the ended target has no cause of its own (dolWhy {want})"})
        elif part and not got:
            continue
        elif len(got) != 1 or not (re.match(rx[want], got[0]) or (part and txt.endswith(got[0]))):
            bad.append({"bar": E[k], "dolWhy": want, "lines": got, "want": arch_strings()["outcome"][want]})
    # the line is judged only where a label text was captured within 3 engine bars of a change, and class 9's line on the
    # bar of a reach: a run whose captured texts miss all of them has not shown that the line is ever drawn
    full = {k for k in texts if not (cut and k == e)}
    ends = [(k, w) for j, (k, old, _, w) in enumerate(ch) if old is not None]
    nr = None
    if cut and len(texts) == 1:
        nr = "the end label is cut at 80 characters by the runner and has no HTX dump"
    elif any(w == 2 for _, w in ends) and not any(k in full for k, w in ends if w == 2):
        nr = "no label text captured on a bar where the shown target was reached (the S17 text probe dumps every bar)"
    elif ends and not any(k in full for k, _ in ends):
        nr = "no label text captured on a bar where the shown target changed (the S17 text probe dumps every bar)"
    return clause(bad, len(texts) - bool(cut), label_texts=len(texts), nr=nr)


def x_dol(r, ctx):
    """X-DOL (DEV-73, DEV-74): the shown target and "DOL side" are R-142's hold (replay (i) of dol_hold_eval.py), the drawn
    DOL is that target or the grey label, class 8 / class 9 sit where DEV-58 and R-144 put them, R-147's outcome line."""
    cl = {}
    if ctx.n_hold is None:
        return verdict(NOTRUN, f"mode {ctx.mode!r} unknown: N_hold not known")
    try:
        bad, fl, info = hold_replay(r, ctx.n_hold)
        cl["hold_replay"] = clause(bad, info["engine_bars"], replay=info)
        cause_3_4_clause(cl, info)
        cl["hold_flag_events"] = clause([], 0, nr="dolHit events and the raw class 9 flag not exported (h hit kind / keyTk / "
                                        "formT, h c9raw: S17 hold probe)") if fl is None else clause(fl, info["engine_bars"])
    except MissingField as ex:
        cl["hold_replay"] = clause([], 0, nr=str(ex))
        cl["hold_flag_events"] = clause([], 0, nr=str(ex))
    cl["dol_side"] = run_clause(dol_side_clause, r)
    cl["drawn_dol"] = run_clause(end_label_clause, r)
    cl["class8_placement"] = run_clause(class8_clause, r) if ctx.class8_on else \
        clause([], 0, na="class 8 is OFF on this run (DEV-71: read on V-ALERTS or with class 8 on)")
    cl["class9_placement"] = run_clause(class9_clause, r)
    cl["outcome_line"] = run_clause(x_dol_outcome, r)
    return combine(cl)


def dol_side_clause(r):
    r.need("dol_side", "sh_side")
    bad = []
    for i in r.engine_bars():
        k, a, b = r.shown_key(i), r.v("dol_side", i), r.v("sh_side", i)
        if a != b or (a not in (0.0, 1.0, -1.0)) or (a != 0) != (k is not None):
            bad.append({"bar": i, "DOL side": a, "czSide": b, "shown": str(k)})
    return clause(bad, len(r.engine_bars()))


def x_hold(r, ctx):
    """X-HOLD (DEV-73): the hold's invariants, read from the exported state itself (not from the replay)."""
    if ctx.n_hold is None:
        return verdict(NOTRUN, f"mode {ctx.mode!r} unknown: N_hold not known")
    N, dhe, cl = ctx.n_hold, hold_eval(), {}
    E = r.engine_bars()
    # every change of the shown target carries a cause 1-5 that fits it; cause 2 exactly on R-144's trade-through bars
    trig, no_trig = {}, None
    try:
        trig = class9_triggers(r)[0]
    except MissingField as ex:
        no_trig = f"cause 2 against price: {ex}"
    try:
        ch = shown_changes(r)
        bad = []
        if no_trig is None:
            two = {k for k, _, _, w in ch if w == 2}
            bad += [{"bar": E[k], "why": "cause 2 (reached) without a one-tick trade-through of the shown near price"}
                    for k in sorted(two - set(trig))]
            bad += [{"bar": E[k], "why": "the shown target was traded through and the hold did not end with cause 2"}
                    for k in sorted(set(trig) - two)]
        for k, old, new, w in ch:
            why = "unexplained (no cause 1-5)" if w not in (1, 2, 3, 4, 5) else \
                "cause 1 (first) although a target was shown" if w == 1 and old is not None else \
                f"cause {w} although nothing was shown" if w != 1 and old is None else \
                "cause 5 (replaced) without a new target" if w == 5 and new is None else None
            if why:
                bad.append({"bar": E[k], "dolWhy": w, "from": str(old), "to": str(new), "why": why})
        at = {k for k, *_ in ch}
        for k in range(1, len(E)):
            if k not in at and r.v("dolwhy", E[k]) != r.v("dolwhy", E[k - 1]):
                bad.append({"bar": E[k], "why": "dolWhy moved without a change of the shown target"})
        cl["causes"] = clause(bad, len(ch), by_cause={str(w): sum(1 for x in ch if x[3] == w) for w in (1, 2, 3, 4, 5)},
                              note=None if ch or bad else "no target shown on this run", nr=no_trig)
        rep = [k for k, _, _, w in ch if w == 5]
        bad = [{"bar": E[k], "why": "cause 5 (replaced) in LOCK mode"} for k in rep] if N == NEVER else \
            [{"bars": [E[a], E[b]], "n_hold": N} for a, b in zip(rep, rep[1:]) if b - a < N]
        cl["no_two_replacements"] = clause(bad, len(rep), n_hold=bars_txt(N), note=None if rep else "no cause-5 change on this run")
    except MissingField as ex:
        ch = None
        cl["causes"] = cl["no_two_replacements"] = clause([], 0, nr=str(ex))
    # the pPrior lead of the best other target over the shown one, per engine bar, before the hold's step 3 acted
    try:
        H = hold_view(r)
        lead, C = [], H.c
        ended = {k: (old, new, w) for k, old, new, w in ch or []}
        for k, i in enumerate(E):
            pv, own = H.key("h T", E[k - 1]) if k else None, None
            live = pv is not None and (k not in ended or ended[k][2] == 5)
            if live:
                own = C["h T pPrior"][i] if k not in ended else pv_prior(r, H, pv, i)
            ps = [C[p + " pPrior"][i] for p in ("h cP", "h cM") if H.key(p, i) not in (None, pv) and C[p + " pPrior"][i] is not None]
            lead.append(None if not live else False if not ps else None if own is None else dhe.ge(max(ps), own + dhe.HOLD_DELTA))
            if live and ps and own is None:
                lead[-1] = "?"
        unknown = [E[k] for k, x in enumerate(lead) if x == "?"]
        if ch is None:
            raise MissingField(cl["causes"]["reason"])
        bad, run = [], 0
        for k, x in enumerate(lead):
            w = ended[k][2] if k in ended else None
            if w == 5 and N == NEVER:                    # R-169: whatever the lead was
                bad.append({"bar": E[k], "why": "cause 5 (replaced) in LOCK mode", "n_hold": bars_txt(N)})
                run = 0
                continue
            if x == "?" or (w == 5 and "?" in lead[max(0, k - N + 1):k + 1]):
                run = 0
                continue
            run = run + 1 if x is True else 0
            if w == 5:
                if run != N:
                    bad.append({"bar": E[k], "why": "cause 5 not on the last of N_hold bars of a 0.20 lead", "lead_bars": run, "n_hold": N})
                run = 0
        cl["replaced_after_n_hold"] = clause(bad, sum(1 for x in ch if x[3] == 5), n_hold=bars_txt(N),
                                             note=None if any(x[3] == 5 for x in ch) or bad else "no cause-5 change on this run",
                                             nr=f"the shown target's own pPrior is not exported on {len(unknown)} bars" if unknown else None)
        # with the replacement bar excluded: it is the bar the wait ends on
        bad, run = [], 0
        for k, x in enumerate(lead):
            run = run + 1 if x is True and not (k in ended and ended[k][2] == 5) else 0
            if run > N - 1:
                bad.append({"bar": E[k], "bars_behind": run, "allowed": N - 1})
        dark = [E[k] for k, x in enumerate(lead) if x == "?" and k not in ended]
        cl["bars_behind"] = clause([], 0, na="LOCK mode: a rival may lead for any number of bars (R-169)") if N == NEVER else \
            clause(bad, len(E), n_hold=N, nr=f"the shown target's own pPrior is na on {len(dark)} engine bars "
                                   f"(first: bar {dark[0]})" if dark else None)
        # a target reached while shown (cause 2, or R-144's trade-through read from price) never starts a hold and never
        # counts as a rival or candidate again
        dead, bad, n = {}, [], 0
        for k, i in enumerate(E):
            if (k in ended and ended[k][2] == 2) or k in trig:
                o = H.key("h T", E[k - 1])
                n += 1
                if o is not None:
                    dead.setdefault((int(r.v("sh_side", E[k - 1]) or 0), o), i)
            if not dead:
                continue
            sh = r.v("sh_side", i)
            for nm, s_, key in (("shown", int(sh or 0), H.key("h T", i)), ("rival", int(C["h riv side"][i] or 0), H.key("h riv", i)),
                                ("candidate", 1, H.key("h cP", i)), ("candidate", -1, H.key("h cM", i))):
                if key is not None and (s_, key) in dead:
                    bad.append({"bar": i, "as": nm, "side": s_, "key": str(key), "reached_on_bar": dead[(s_, key)]})
        cl["reached_never_again"] = clause(bad, n, nr=no_trig, note=None if n else "no target reached while shown on this run")
        rb, _, info = hold_replay(r, N)
        cause_3_4_clause(cl, info)
        cl["reads_only_its_inputs"] = clause(rb, info["engine_bars"], replay=info, note="DEV-73: replay equality over d, pPrior, "
                                             "live state and dolHit alone, so no DS, K4, HTF, structure or trend value is read")
    except MissingField as ex:
        for k in ("replaced_after_n_hold", "bars_behind", "reached_never_again", "reads_only_its_inputs"):
            cl.setdefault(k, clause([], 0, nr=str(ex)))
    return combine(cl)


def pv_prior(r, H, key, i):
    """pPrior on bar i of the target shown before bar i (key): "t5 Pv pPrior", else that of T_σ or of the side's own rank
    entry when it is the same object, else recomputed from "h Pv dAtr" by dol_hold_eval.py's prior()."""
    if "t5 Pv pPrior" in r.plots:
        return num(r.plots["t5 Pv pPrior"][i])
    C = H.c
    for p in ("h Tu", "h Td", "h cP", "h cM"):
        if H.key(p, i) == key and C[p + " pPrior"][i] is not None:
            return C[p + " pPrior"][i]
    try:
        return hold_eval().prior(C["h Pv dAtr"][i], C["h cell"][i], C["h lvr"][i], C["h H"][i])
    except hold_eval().ValidatedCell:
        return None


def x_chal(r, ctx):
    """X-CHAL (DEV-56; MATH F-30b): a challenger replaces a live T of its side only after leading it for N_CH confirmed
    engine bars (1 FAST, 2 BALANCED and LOCK); at once only when T dies (tgtChgWhy 2-5). It reads per side T_σ (not the shown
    target of R-142), the rank-1 candidate c with its prior, T's prior and tgtChgWhy."""
    n_ch = ctx.n_ch
    if n_ch is None:
        return verdict(NOTRUN, f"mode {ctx.mode!r} unknown: N_CH not known")
    r.need("tgt_up", "tgt_dn", "cand_key_up", "cand_key_dn", "cand_p_up", "cand_p_dn", "p_up", "p_dn", "why_up", "why_dn", "up_key",
           "dn_key")
    E = r.engine_bars()
    bad, n, lost = [], 0, []
    for s, sd in ((1, "up"), (-1, "dn")):
        streak, cur = 0, None
        for k in range(1, len(E)):
            p, i = E[k - 1], E[k]
            Tp, Ti = r.key(s, p), r.key(s, i)
            c, why = r.v(f"cand_key_{sd}", i), r.v(f"why_{sd}", i)
            if Ti != Tp and why is None:                          # a takeover (6) cannot be told from a death (2-5)
                lost.append(f"{r.title('why_' + sd)} is na on bar {i}, where T of side {s} changed")
            if Tp is not None and Ti != Tp and why == 6:          # within-side takeover
                n += 1
                st_t = streak + 1 if cur == c else 1
                if c != Ti or st_t < n_ch:
                    bad.append({"bar": i, "side": s, "led_bars": st_t, "n_ch": n_ch, "challenger": c, "new": Ti})
                streak, cur = 0, None
                continue
            if Ti != Tp:                                          # T died or first target: no wait applies
                streak, cur = 0, None
                continue
            pc, pT = r.v(f"cand_p_{sd}", i), r.v(f"p_{sd}", i)
            if c is not None and Tp is not None and c != Tp and (pc is None or pT is None):
                lost.append(f"the pPrior of side {s}'s challenger or target is na on bar {i}")
            if c is not None and Tp is not None and c != Tp and pc is not None and pT is not None and pc > pT + 1e-6:
                streak = streak + 1 if cur == c else 1
                cur = c
                if streak >= n_ch:
                    n += 1
                    bad.append({"bar": i, "side": s, "led_bars": streak, "n_ch": n_ch, "why": "no takeover"})
                    streak, cur = 0, None
            else:
                streak, cur = 0, None
    return combine({"n_ch": clause(bad, n, note=f"mode {ctx.mode}, N_CH = {n_ch}",
                                   nr=f"{lost[0]} ({len(lost)} such bars)" if lost else None)})


# --------------------------------------------------------------------------------------------------------------
# VP-H3 (DEV-59 with R-138, R-139, R-144, R-146, R-147): the exact strings
# --------------------------------------------------------------------------------------------------------------
def shown_is_T(r, i):
    """Whether the shown target of bar i is T of its side (R-146: only then are its DS and its chance T's)."""
    K = r.shown_key(i)
    if K is None:
        return False
    if r.title("sh_key") and not r.missing("up_key", "dn_key"):
        return r.key(K[0], i) == K[1]
    H = hold_view(r)
    return H.key("h T", i) == H.key("h Tu" if K[0] == 1 else "h Td", i)


def shown_ds(r, i):
    """The shown target's Draw Score (R-146) on bar i: "t dsDol", else the side's DS plot while the target is T of its side."""
    if r.title("ds_shown"):
        return r.v("ds_shown", i)
    if not shown_is_T(r, i):
        raise MissingField("t dsDol not exported and the shown target is not T of its side: its Draw Score is not known")
    r.need("ds_up", "ds_dn")
    return r.v("ds_up" if r.shown_key(i)[0] == 1 else "ds_dn", i)


def template(t, **kw):
    """An ARCH text template as a regex: <n>-style slots by name, every other character literal."""
    x = re.escape(t)
    for k, v in kw.items():
        x = x.replace(re.escape("<" + k + ">"), v)
    return x


def h3_line2(r, lab, e):
    """R-146: line 2 is the ruled text with the shown target's d and Draw Score (Classic: the Draw Score text)."""
    A = arch_strings()
    if not (A["line2"] and A["line2_classic"] and A["ds_warm"] and A["ds_warm_classic"]):
        return clause([], 0, nr="ARCH anchor for R-146's line 2 or R-109's warm-up words not found")
    ds = shown_ds(r, e)
    lines = lab["text"].split("\n")
    got = lines[1] if len(lines) > 1 else ""
    if lab["look"] == "classic":
        want = A["line2_classic"].replace("<n>", str(int(round(ds)))) if ds is not None else A["ds_warm_classic"]
        full = [want, want + " [K2·L4]"]
    else:
        r.need("sh_d")
        d = r.v("sh_d", e)
        tail = A["line2"][A["line2"].index("·"):].replace("<n>", str(int(round(ds)))) if ds is not None else "· " + A["ds_warm"]
        m = re.match(r"(\d+\.\d) ATR away", got)
        if d is None or m is None or abs(float(m.group(1)) - d) > 0.05 + 1e-6:
            return clause([{"line": got, "d": d, "why": "distance"}], 1)
        full = [A["line2"][:A["line2"].index("·")].replace("<d>", m.group(1)) + tail]
    cut = lab["cut"] and len(lines) == 2
    ok = got in full or (cut and any(f.startswith(got) for f in full))
    return clause([] if ok else [{"line": got, "want": full[0]}], 1,
                  nr="line 2 is cut at 80 characters by the runner: only its start is checked" if cut else None)


def h3_line3(r, lab, e):
    """R-146: line 3 is the K4 chance while the shown target is T of its side, the ruled words when the chance exists for
    that side's T but another target is shown, and absent when the side has no K4 chance. The chance reads "Est(<H>) …"
    (R-169 (h)); its old name "PoT(" is still read as a chance line, so it fails wherever it stands."""
    A = arch_strings()
    if not A["line3_other"]:
        return clause([], 0, nr="ARCH anchor for R-146's line 3 not found")
    r.need("reach_up", "reach_dn")
    s = r.shown_key(e)[0]
    p = r.v("reach_up" if s == 1 else "reach_dn", e)
    lines = lab["text"].split("\n")[2:]
    pot, oth = [x for x in lines if x.startswith(("PoT(", "Est("))], [x for x in lines if x == A["line3_other"]]
    want = None if p is None else "Est" if shown_is_T(r, e) else "words"
    bad = []
    if want != "Est" and pot or want != "words" and oth:
        bad.append({"why": "line 3 shown where it must not be", "line": (pot + oth)[0], "Reach": p})
    elif not lab["cut"] and (want == "Est" and not (len(pot) == 1 and lines[0] == pot[0] and pot[0].startswith("Est(") and pot[0].endswith("[K4·L4]"))
                             or want == "words" and not (len(oth) == 1 and lines[0] == oth[0])):
        bad.append({"why": f"line 3 ({want}) missing or not third", "lines": lines[:2], "Reach": p})
    return clause(bad, 1, nr="label text cut at 80 characters by the runner" if lab["cut"] else None)


def h3_tooltip(r, lab, e, n_hold=None):
    """The target tooltip: R-107, R-108, R-94, R-109 (absent while DS warms up), R-144 (zones only), R-147's hold sentence."""
    A, tip, bad = arch_strings(), lab["tooltip"], []
    for k in ("tested", "not_signal_tooltip", "r94", "ds_sentence", "zone", "hold_tip", "ds_warm"):
        if not A[k]:
            return clause([], 0, nr=f"ARCH anchor {k} not found")
    for k in ("tested", "r94"):
        if A[k] not in tip:
            bad.append({"want": A[k][:60]})
    if tip.split("\n")[-1].strip() != A["not_signal_tooltip"]:
        bad.append({"why": f"the last line is not {A['not_signal_tooltip']!r}", "last": tip.split(chr(10))[-1][:60]})
    open_ = []
    try:
        ds = shown_ds(r, e)
        if ds is None:
            if re.search(template(A["ds_sentence"].split(". ")[0], n=r"\d+"), tip):
                bad.append({"why": "Draw Score sentence while DS warms up"})
        elif A["ds_sentence"].replace("<n>", str(int(round(ds)))) not in tip:
            bad.append({"want": A["ds_sentence"].replace("<n>", str(int(round(ds))))[:60]})
    except MissingField as ex:
        open_.append(str(ex))
    if r.missing("sh_kind"):
        open_.append(r.why_missing("sh_kind"))
    elif (r.v("sh_kind", e) in ZONE_KINDS) != (A["zone"] in tip):
        bad.append({"why": "R-144's zone sentence", "kind": r.v("sh_kind", e), "present": A["zone"] in tip})
    # R-147's sentence in the words of the run's mode: "1 bar in a row" on FAST, "(LOCK mode)" without a wait on LOCK (R-169)
    wait = ", or until another target is much nearer for <N_hold> bars in a row (≈ <N_hold × TF>)"
    if wait not in A["hold_tip"]:
        return clause([], 0, nr="ARCH anchor for the N_hold part of R-147's hold sentence not found")
    one = A["hold_tip"].replace("<N_hold> bars in a row", "<N_hold> bar in a row")
    forms = {None: [A["hold_tip"], one], 1: [one], NEVER: [A["hold_tip"].replace(wait, " (LOCK mode)")]}.get(n_hold, [A["hold_tip"]])
    m = next((x for x in (re.search(template(f, **{"time NY": ".+? NY", "k": r"(\d+)", "H": r"(\d+)", "H × TF": ".+?",
                                                   "N_hold": r"(\d+)", "N_hold × TF": ".+?"}), tip) for f in forms) if x), None)
    if m is None:
        bad.append({"want": forms[0][:60], "mode's end of it": forms[0][forms[0].index("6.6 ATR away"):][:90]})
    elif r.missing("hstart", "horizon"):
        open_.append(r.why_missing("hstart", "horizon"))
    else:
        got = [int(x) for x in m.groups()]
        if None in (r.v("hstart", e), r.v("horizon", e)):
            raise MissingField(f"hStartB or H is na on bar {e}")
        want = [e - int(r.v("hstart", e)), int(r.v("horizon", e))] + ([] if n_hold == NEVER else [n_hold])
        if n_hold is None:
            open_.append("N_hold not known (mode)")
            want[2] = got[2]
        if got != want:
            bad.append({"why": "R-147's hold sentence: bars shown, H, N_hold", "got": got, "want": want})
    return clause(bad, 1, nr="; ".join(open_) or None)


def h3_suffix(r):
    """(d) every line of a bundled message on a bar whose worst subsystem (R-106 item 12) is not OK ends with its words."""
    A = arch_strings()
    r.need("dq")
    if not r.has_alert_list:
        raise MissingField("the result has no alert records")
    W, C = A["dq_words"], r.tm["dq_codes"]
    rank = {C["BLOCKED"]: 13, C["WARMING"]: 12, C["DEGRADED"]: 11, C["OK"]: 10}
    slot_words = {(2, C["BLOCKED"]): W["chart type"], (1, C["WARMING"]): W["volatility"], (3, C["DEGRADED"]): W["events"],
                  (4, C["DEGRADED"]): [w for w in W["volume"] if "unavailable" in w],
                  (4, C["WARMING"]): [w for w in W["volume"] if "warming" in w]}
    known = [w for ws in W.values() for w in ws]
    bad, n, unk = [], 0, []
    pref = str(r.tm.get("provisional_prefix", "PROVISIONAL"))
    for a in r.alerts:
        if a.get("type") != "alert" or not isinstance(a.get("message"), str) or a["message"].startswith(pref):
            continue                                     # R-138: the provisional sweep carries no data-quality suffix
        i = a.get("bar")
        code = r.v("dq", i) if isinstance(i, int) else None
        if any(f.split(" ·")[0] in a["message"] for f in W["feed"]):
            bad.append({"bar": i, "why": "feed words in a message"})
        if code is None:
            unk.append(i)
            continue
        st = [dq_slot(code, j) for j in range(5)]
        top = max(rank[x] for x in st)
        js = [j for j in range(5) if rank[st[j]] == top]
        j = max(js) if top == 11 else min(js)
        ws = [] if top == 10 else slot_words.get((j, st[j]))
        if ws is None:
            unk.append(i)
            continue
        for line in a["message"].split("\n"):            # R-123: every line of the bundle ends with the worst words
            n += 1
            if top == 10:
                if any(re.search(words_regex(w) + r"\s*$", line) for w in known):
                    bad.append({"bar": i, "why": "suffix although every subsystem is OK", "line_end": line[-60:]})
            elif not any(re.search(words_regex(w) + r"\s*$", line) for w in ws):
                bad.append({"bar": i, "worst": r.tm["dq_slots"][j], "line_end": line[-60:]})
    return clause(bad, n, nr=f"{len(unk)} alert bars whose dqCode is na or whose words ARCH does not list" if unk else None,
                  note=None if n else "no bundled alert on this run")


def h3_conditions(r):
    """R-139: every captured alertcondition() record has one of the eight titles and its constant message."""
    ac = arch_strings()["alertconditions"]
    if len(ac) != 8:
        return clause([], 0, nr="ARCH R-139's eight alertcondition texts not found")
    want = {t: m for t, m in ac.values()}
    rec = [a for a in r.alerts if a.get("type") == "alertcondition"]
    bad = {}
    for a in rec:
        t, m = a.get("title"), a.get("message")
        if t not in want or (m is not None and m != want[t]):
            bad.setdefault((t, m), {"title": t, "message": str(m)[:80], "want": want.get(t, "no such title in R-139")[:80]})
    return clause(list(bad.values()), len(rec), note=None if rec else "no alertcondition record on this run")


def vp_h3(r, ctx):
    A = arch_strings()
    cl = {}
    S = r.strings()
    E = r.engine_bars()
    e = E[-1] if E else None
    tips = any(w in ("label.tooltip", "table.tooltip") or w.startswith("dump.tooltip") for w, _ in S)
    for key in ("tested_old", "ds_old", "reached_old", "zone_old", "colour_old"):
        if not A[key]:
            cl[f"absent:{key}"] = clause([], 0, nr="ARCH anchor not found")
        else:
            in_tip = key not in ("reached_old",)
            cl[f"absent:{key}"] = clause([{"where": w} for w, t in S if A[key] in t], len(S),
                                         nr="no tooltip captured (run_stress.mjs keeps none and there is no HTP dump)"
                                         if in_tip and not tips else None, note=None if S else "no rendered strings")
    msgs = [a for a in r.alerts if isinstance(a.get("message"), str)]
    if not A["not_signal_line"]:
        cl["alerts_not_a_trade_signal"] = clause([], 0, nr="ARCH R-108 anchor not found")
    else:
        # R-122: every line of a bundle says it, not only the message as a whole
        bad = [{"bar": a.get("bar"), "message": ln[:80]} for a in msgs for ln in a["message"].split("\n")
               if A["not_signal_line"] not in ln]
        cl["alerts_not_a_trade_signal"] = clause(bad, len(msgs), note=None if msgs else "no alerts on this run",
                                                 nr=None if r.has_alert_list else "the result has no alert records")
    cl["alertcondition_texts"] = h3_conditions(r)
    cl["alert_suffix"] = run_clause(h3_suffix, r)
    # the shown target's label at the end of the run
    label_clauses = ("label_last_line", "label_line2", "label_line3", "tooltip")
    try:
        r.need("sh_side", "dol_side")
        shown = r.shown_key(e) if e is not None else None
        lab = r.end_label() if shown else None
        have = isinstance(r.draw.get("labels"), list)
        if lab is None:
            for k in label_clauses:
                cl[k] = clause([], 0, nr=None if have else "no end-of-run drawings in the result",
                               na="no DOL target label at the end of the run" if have else None)
        else:
            cut = "label text cut at 80 characters by the runner and no HTX dump" if lab["cut"] else None
            last = lab["text"].split("\n")[-1]
            cl["label_last_line"] = clause([], 0, nr=cut) if cut else clause(
                [] if last == A["not_signal_line"] else [{"label": lab["text"][-80:]}], 1, look=lab["look"])
            cl["label_line2"] = run_clause(h3_line2, r, lab, e)
            cl["label_line3"] = run_clause(h3_line3, r, lab, e)
            cl["tooltip"] = run_clause(h3_tooltip, r, lab, e, ctx.n_hold) if lab["tooltip"] else clause(
                [], 0, nr="no DOL label tooltip captured (run_stress.mjs keeps none and there is no HTP dump)")
    except MissingField as ex:
        for k in label_clauses:
            cl.setdefault(k, clause([], 0, nr=str(ex)))
    g = r.grey_label()
    if g is not None and A["not_signal_line"]:
        cl["grey_label_no_line"] = clause([{"label": g.get("text")}] if A["not_signal_line"] in str(g.get("text", "")) else [], 1,
                                          nr="label text cut at 80 characters" if r.truncated(str(g.get("text", ""))) else None)
    # (b) the cone's end-label tooltip
    if not (A["cone_92"] and A["cone_tip"]):
        cl["cone_tooltip"] = clause([], 0, nr="ARCH anchors §9.2 / R-110 not found")
    elif r.missing("cone_status"):
        cl["cone_tooltip"] = clause([], 0, nr=r.why_missing("cone_status"))
    elif e is not None and r.v("cone_status", e) is None:
        cl["cone_tooltip"] = clause([], 0, nr=f"{r.title('cone_status')} is na on the last engine bar")
    elif e is None or r.v("cone_status", e) == 0:
        cl["cone_tooltip"] = clause([], 0, na="no range at the end of the run")
    else:
        ct = [t for w, t in S if w == "label.tooltip" and (A["cone_92"] in t or A["cone_tip"] in t)]
        cl["cone_tooltip"] = clause([{"tooltip": t[-120:]} for t in ct if A["cone_92"] not in t or A["cone_tip"] not in t
                                     or t.index(A["cone_tip"]) < t.index(A["cone_92"])], len(ct),
                                    nr=None if ct else "no captured tooltip carries §9.2's words; whether the range's end label is "
                                    "drawn is not exported")
    # (g) no other non-standard-chart wording; (i) the volume-context tooltip
    if not (A["nonstd_label"] and A["nonstd_words"] and A["vol_tip"]):
        cl["nonstandard_words"] = clause([], 0, nr="ARCH anchor R-111 or R-114 not found")
    else:
        head = A["nonstd_label"].split(":")[0].lstrip("● ")
        hit = [(w, t) for w, t in S if head in t]
        cl["nonstandard_words"] = clause([{"where": w, "text": t[:80]} for w, t in hit
                                          if head in t.replace(A["nonstd_label"], "").replace(A["nonstd_words"], "")], len(hit),
                                         note="no non-standard-chart text (offline runs read chart.is_standard = true: the display "
                                         "stays NOT RUN until the user's Heikin-Ashi check, DEV-59 (g))")
        vt = [(w, t) for w, t in S if A["vol_tip"][:30] in t]
        cl["volume_tooltip"] = clause([{"where": w, "text": t[:80]} for w, t in vt if A["vol_tip"] not in t], len(vt),
                                      nr=None if tips else "no tooltip captured", note="no volume-context text on this run")
    # (h) R-112's history-start sentence, on the Detailed layers
    if ctx.variant.upper() != "V-MAXOBJ":
        cl["r7_sentence"] = clause([], 0, na="read on V-MAXOBJ (DEV-59 (h))")
        cl["history_cell"] = clause([], 0, na="read on V-MAXOBJ (DEV-57 (a))")
        cl["range_check_tooltip"] = clause([], 0, na="read on V-MAXOBJ (DEV-57 (b))")
    else:
        cl["r7_sentence"] = run_clause(h3_r7, r, S, e)
        cl["history_cell"] = run_clause(h3_history, S)
        cl["range_check_tooltip"] = run_clause(h3_range, S)
    cl["bias_sentence"] = run_clause(h3_bias, r, S)
    # DEV-59's conditional texts: with no subject on the run they are named apart, not judged
    none = {k: cl.pop(k)["reason"] for k in ("cone_tooltip", "nonstandard_words", "volume_tooltip", "r7_sentence", "history_cell",
                                                 "range_check_tooltip", "bias_sentence")
            if cl[k]["status"] == NA}
    return combine(cl, no_subject=none, external=["DEV-59 (e), (g): the user's phone and Heikin-Ashi checks", "DEV-59 (j): the header words, and "
                                 "R-147's mode tooltip, an input's text (source lint; this tool never reads the .pine)"])


def table_strings(S):
    T = [t for w, t in S if w.startswith("table.")]
    if not T:
        raise MissingField("no table cell text captured (run_stress.mjs keeps only a count)")
    return T


def h3_history(S):
    """DEV-57 (a): the Detailed history-start cell carries R-69's Detailed sentence and R-94's sentence verbatim."""
    A = arch_strings()
    if not (A["history"] and A["r94"]):
        raise MissingField("ARCH anchor R-69 or R-94 not found")
    T = [t for t in table_strings(S) if re.search(r"History starts .+? \[L1\]\. ", t)]
    return clause([{"want": A[k][:60]} for k in ("history", "r94") if not any(A[k] in t for t in T)], 2)


def h3_range(S):
    """DEV-57 (b): the range check's tooltip states §9.3's detection limits in decimals. ARCH gives the numbers, no
    verbatim sentence, so the numbers are what is checked."""
    A = arch_strings()
    lim = (A["range_limits"], A["range_limits_hi"])
    if None in lim:
        raise MissingField("ARCH §9.3's detection limits not found")
    T = table_strings(S)
    if not any(t.startswith("range check") for t in T):
        return clause([{"why": "no range check cell on V-MAXOBJ"}], 1)
    return clause([] if any(all(x in t for x in lim) and "0.80" in t for t in T) else [{"want": lim}], 1,
                  note="the two limits and 0.80 in one text; ARCH has no verbatim sentence")


def h3_bias(r, S):
    """R-145: the Classic label's tooltip adds the bias sentence, verbatim, while at least 2 of the bias table's 3 rows oppose the
    target. The rows are not exported, so its presence is NOT RUN on a Classic label; its words are checked wherever it stands."""
    A = arch_strings()
    if not A["bias_tip"]:
        raise MissingField("ARCH anchor R-145 not found")
    hit = [(w, t) for w, t in S if A["bias_tip"][:27] in t]
    looks = {look for _, look, _ in r.dol_labels()}
    bad = [{"where": w, "text": t[-120:]} for w, t in hit if A["bias_tip"] not in t]
    if looks == {"clean"}:
        bad += [{"where": w, "why": "the sentence is the Classic tooltip's (R-145)"} for w, t in hit if w == "label.tooltip"]
    return clause(bad, len(hit), nr="whether 2 of the 3 bias rows oppose the target is not exported" if "classic" in looks else None,
                  note="no Classic label on this run")


def h3_r7(r, S, e):
    A = arch_strings()
    if not A["r7"]:
        raise MissingField("ARCH R-112 anchor not found")
    r.need("r7from", "r7k")
    if not any(w.startswith("table.") for w, _ in S):
        raise MissingField("no table cell text captured (run_stress.mjs keeps only a count)")
    f, k = r.v("r7from", e), r.v("r7k", e)
    want = k is not None and k > 1 and f is not None and f > r.times[0]
    rx = template(A["r7"], date=".+?")
    got = any(re.search(rx, t) for w, t in S if w.startswith("table."))
    return clause([] if got == want else [{"r7From": f, "first_bar": r.times[0], "k": k, "sentence": got}], 1)


def vp_r6(r, ctx):
    """VP-R6 (DEV-58, DEV-73): placement of classes 8-12 and 15. The fired flags are read whatever the toggles, which only
    choose the lines of the bundled message."""
    cl = {"class8": run_clause(class8_clause, r), "class9": run_clause(class9_clause, r)}
    for c in (10, 11, 12, 15):
        cl[f"class{c}"] = run_clause(class_clause, r, c)
    return combine(cl)


def x_par(r, ctx):
    """X-PAR through apex/APEX_TESTS/phase6/parity: parity.py's compare_runs(SUT-P, SUT-R, title map) (its x_par verdict), or
    a package entry x_par(a, b). No raw re-run is made here, so a difference the nine-digit rule of DEV-51 class (c) could
    explain stays a FAIL; parity.py's own CLI makes that re-run."""
    pkg, mod_py = os.path.join(PARITY_DIR, "__init__.py"), os.path.join(PARITY_DIR, "parity.py")
    p = pkg if os.path.isfile(pkg) else mod_py
    if not os.path.isfile(p):
        return verdict(NOTBUILT, "apex/APEX_TESTS/phase6/parity is not built")
    try:
        mod = _parity_module(p)
    except Exception as ex:  # noqa: BLE001
        return verdict(NOTBUILT, f"parity module not importable: {type(ex).__name__}: {ex}")
    entry = getattr(mod, "x_par", None)
    if not callable(entry) and not all(callable(getattr(mod, n, None)) for n in ("load_side", "load_map", "compare_runs")):
        return verdict(NOTBUILT, "the parity module has neither x_par nor load_side / load_map / compare_runs")
    o = ctx.lookup("pair", r.id)
    if o is None:
        return verdict(NOTRUN, "needs the other SUT's result (--pair-tag)")
    if callable(entry):
        out = entry(r.res, o.res)
        return out if isinstance(out, dict) and "status" in out else verdict(NOTRUN, f"parity returned {type(out).__name__}")
    if r.python == o.python:
        return verdict(NOTRUN, "both results come from the same SUT; X-PAR compares SUT-P with SUT-R")
    P, R = (o, r) if r.python else (r, o)
    try:
        with open(os.path.join(STRESS, "contracts", "apex.json"), encoding="utf-8") as f:
            contract = json.load(f)
        kw = {"contract": contract} if "contract" in inspect.signature(mod.compare_runs).parameters else {}
        rep = mod.compare_runs(mod.load_side(P.res, "SUT-P"), mod.load_side(R.res, "SUT-R"), mod.load_map(), **kw)
    except (OSError, getattr(mod, "ParityError", OSError)) as ex:
        return verdict(NOTRUN, f"parity could not compare the two results: {ex}")
    st_ = {PASS: PASS, FAIL: FAIL, INCOMPLETE: PARTIAL}.get(rep.get("x_par"), NOTRUN)
    bad = [x["id"] for x in rep["series"] if x.get("verdict") == FAIL]
    why = "; ".join((rep.get("pass_blocked_by") or []) + ([] if kw else ["the contract's titles were not checked by parity.py"]))
    if st_ == PASS and not kw:
        st_ = PARTIAL
    why = (f"{len(bad)} series differ: {', '.join(bad[:8])}" + ("; " + why if why else "")) if bad else why
    return verdict(st_, None if st_ == PASS else why or f"parity verdict {rep.get('x_par')}", bars=rep.get("bars"),
                   alerts=(rep.get("alerts") or {}).get("verdict"), drawings=(rep.get("drawings") or {}).get("verdict"))


_PARITY = {}


def _parity_module(p):
    if p not in _PARITY:
        spec = importlib.util.spec_from_file_location("apex_phase6_parity", p)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["apex_phase6_parity"] = mod
        spec.loader.exec_module(mod)
        _PARITY[p] = mod
    return _PARITY[p]


SCENARIO_ASSERTIONS = [
    ("X-PAR", x_par), ("X-BAND", x_band), ("X-ARRIVE", x_arrive), ("X-EVT", x_evt), ("X-MERGE", x_merge),
    ("X-LIFE", x_life), ("X-LEARN", x_learn), ("X-VOLINV", x_volinv), ("X-K4", x_k4), ("X-WARM", x_warm),
    ("X-GAP", x_gap), ("X-HTFQ", x_htfq), ("X-DST", x_dst), ("X-PATH", x_path), ("X-WHY", x_why),
    ("X-CAPS", x_caps), ("X-ALERT", x_alert), ("X-DOL", x_dol), ("X-HOLD", x_hold), ("X-CHAL", x_chal),
    ("VP-H2", x_k4), ("VP-H3", vp_h3), ("VP-R6", vp_r6),
]
VPC5 = ("X-EVT", "X-MERGE", "X-ARRIVE", "X-CAPS", "X-LEARN", "X-VOLINV")


def check_scenario(r, ctx):
    out = {}
    if not r.ok:
        reason = (r.res.get("full") or {}).get("error") or "full run failed or absent"
        return {k: verdict(NOTRUN, f"run not ok: {reason}") for k, _ in SCENARIO_ASSERTIONS}
    for name, fn in SCENARIO_ASSERTIONS:
        try:
            out[name] = fn(r, ctx)
        except MissingField as ex:   # a missing input is never a pass
            out[name] = verdict(NOTRUN, str(ex))
        except Exception as ex:  # noqa: BLE001  (a checker crash is reported, never a pass)
            out[name] = verdict(FAIL, f"checker error: {type(ex).__name__}: {ex}")
    for k in OOS_IDS:
        out[k] = verdict(OOS, "user scope decision 2026-12-16 (VALIDATION_PLAN DEV-56)")
    sub = {k: out[k] for k in VPC5}
    out["VP-C5"] = combine({k: {"status": v["status"], **({"reason": v.get("reason")} if v.get("reason") else {})}
                            for k, v in sub.items()}, note="X-PERM struck (DEV-56)")
    return out


# --------------------------------------------------------------------------------------------------------------
# run-level: X-SCALE
# --------------------------------------------------------------------------------------------------------------
def ident(r, s, i):
    if r.tgt(s, i) is None:
        return None
    p = "up_" if s == 1 else "dn_"
    k = tuple(r.v(p + x, i) for x in ("kind", "formT"))
    if None in k:
        raise MissingField(f"the target's kind or formT is na on bar {i} of {r.id}")
    return k


def trio_compare(runs, exact):
    ids = sorted(runs)
    for x in ids:
        runs[x].need("tgt_up", "tgt_dn", "up_kind", "up_formT", "dn_kind", "dn_formT", "ds_up", "ds_dn", "dol_side")
    pairs, bad = [], []
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            A_, B_ = runs[ids[a]], runs[ids[b]]
            n = min(A_.n, B_.n)
            same_id = ds_ok = side_ok = side_n = 0
            diffs = []
            for i in range(n):
                ia = (ident(A_, 1, i), ident(A_, -1, i))
                ib = (ident(B_, 1, i), ident(B_, -1, i))
                if ia == ib:
                    same_id += 1
                else:
                    diffs.append({"bar": i, "kind": "presence" if [x is None for x in ia] != [x is None for x in ib]
                                  else "identity"})
                dok = True
                for role in ("ds_up", "ds_dn"):
                    x, y = A_.v(role, i), B_.v(role, i)
                    if (x is None) != (y is None) or (x is not None and abs(x - y) > (0 if exact else 1) + EPS):
                        dok = False
                ds_ok += dok
                if not dok:
                    diffs.append({"bar": i, "kind": "DS"})
                if A_.title("dol_side") and B_.title("dol_side"):
                    side_n += 1
                    if A_.side(i) == B_.side(i):
                        side_ok += 1
                    else:
                        diffs.append({"bar": i, "kind": "DOL side"})
            row = {"pair": f"{ids[a]} vs {ids[b]}", "bars": n, "target_identity": round(same_id / n, 4) if n else None,
                   "ds_within": round(ds_ok / n, 4) if n else None,
                   "side_agreement": round(side_ok / side_n, 4) if side_n else None,
                   "differences": len(diffs),
                   # DEV-56 X-SCALE exact trio: "every difference listed and classified" (no cap there)
                   "first_differences": diffs if exact else diffs[:10]}
            if exact:
                ok = n and same_id == n and ds_ok == n and (side_n == 0 or side_ok == side_n)
            else:
                ok = n and same_id / n >= 0.99 and ds_ok / n >= 0.99
            if not ok:
                bad.append(row["pair"])
            pairs.append(row)
    return pairs, bad


def x_scale(results, man, ctx, tm):
    def trio_clause(runs, exact, **kw):
        pairs, bad = trio_compare(runs, exact)
        return clause(bad, len(pairs), pairs=pairs, **kw)
    cl = {}
    trio = {s["id"]: results[s["id"]] for s in man.get("scenarios", []) if s.get("group") == "trio" and s["id"] in results}
    if len(trio) < 2:
        cl["tick_trio"] = clause([], 0, nr="trio results (S33-S35) missing")
    else:
        cl["tick_trio"] = run_clause(trio_clause, trio, False)
    if not ctx.exact_trio:
        cl["exact_trio"] = verdict(NOTRUN, "--exact-trio DIR not given (r10_e13_checks.py --write-exact-trio, then run)")
    else:
        ex = {}
        for fn in sorted(os.listdir(ctx.exact_trio)):
            if re.match(r"X3[345]e_.*\.json$", fn):
                with open(os.path.join(ctx.exact_trio, fn), encoding="utf-8") as f:
                    rr = json.load(f)
                if (rr.get("full") or {}).get("ok"):
                    ex[fn[:-5]] = Run(rr, tm)
        if len(ex) < 2:
            cl["exact_trio"] = verdict(NOTRUN, f"exact-trio results missing in {ctx.exact_trio}")
        else:
            cl["exact_trio"] = run_clause(trio_clause, ex, True, note="every difference listed in pairs[].first_differences "
                                      "(presence / identity / DS / DOL side); on the exact trio any difference is a scale defect")
    return combine(cl)


# --------------------------------------------------------------------------------------------------------------
# red-team rows
# --------------------------------------------------------------------------------------------------------------
C_NAMES = {"C1": "C1_run", "C2": "C2_defined", "C3": "C3_alerts", "C4": "C4_target_side", "C5": "C5_bounds",
           "C6": "C6_repaint", "C7": "C7_realtime", "C8": "C8_scale", "C9": "C9_perf"}
RUNLEVEL = {"X-SCALE"}


def _agg(sts):
    if not sts:
        return NOTRUN
    if FAIL in sts:
        return FAIL
    if all(s == PASS for s in sts):
        return PASS
    if any(s in (PASS, PARTIAL, INCOMPLETE) for s in sts):
        return PARTIAL
    return NOTRUN if NOTRUN in sts or NOTBUILT in sts else NA


def check_status(cid, scen, tag, verdicts, summaries, runlevel):
    """One check over its scenarios on one tag -> (status, detail)."""
    if cid in OOS_IDS:
        return OOS, "struck (DEV-56)"
    if tag is None:
        return NOTRUN, "variant not run (no --variant-tag)"
    m = re.match(r"^(C\d)([a-d]?)$", cid)
    if m:
        summ = summaries.get(tag)
        if summ is None:
            return NOTRUN, f"no check_stress summary.json for tag {tag}"
        name = C_NAMES[m.group(1)]
        if name == "C8_scale":
            st = (summ.get("C8_scale") or {}).get("status", NOTRUN)
            return {"n/a": NA, "info": PASS}.get(st, st), "run-level"
        sts = []
        there = {sid_short(x) for x, chk in summ.get("results", {}).items() if name in chk}
        gone = sorted(set(scen) - there)
        for sid, chk in summ.get("results", {}).items():
            if scen and sid_short(sid) not in scen:
                continue
            st = (chk.get(name) or {}).get("status", NOTRUN)
            sts.append({"n/a": NA, "info": PASS}.get(st, st))
        note = f"{name}" + (f" (sub-clause {m.group(2)} read from the main check)" if m.group(2) else "")
        return _agg(sts + [NOTRUN] * bool(gone)), note + (f"; no result for {', '.join(gone)}" if gone else "")
    if cid in RUNLEVEL:
        v = (runlevel.get(tag) or {}).get(cid)
        return (v or {}).get("status", NOTRUN), "run-level"
    base = cid.split(" ")[0]
    vt = verdicts.get(tag)
    if vt is None or not any(base in v for v in vt.values()):
        return NOTRUN, "external check (verdict from another tool)" if not base.startswith(("X-", "VP-H", "VP-R6")) \
            else f"no check_apex verdicts for tag {tag}"
    sts = [v[base]["status"] for sid, v in vt.items() if base in v and (not scen or sid_short(sid) in scen)]
    # a listed scenario without a verdict is NOT RUN: it keeps the check from passing on the others alone
    gone = sorted(set(scen) - {sid_short(sid) for sid, v in vt.items() if base in v})
    return _agg(sts + [NOTRUN] * bool(gone)), f"no verdict for {', '.join(gone)}" if gone else ""


def redteam_rows(rmap, tags, verdicts, summaries, runlevel):
    rows = []
    for tnum in sorted(rmap["tests"], key=int):
        t = rmap["tests"][tnum]
        row = {"test": int(tnum), "name": t["name"], "vp_status": t["status"]}
        if not t.get("evaluate", True):
            row.update(result=NOTRUN, reason=t.get("why_not_run", "not run by design"))
            rows.append(row)
            continue
        checks = []
        for c in t["checks"]:
            if c.get("struck"):
                continue
            scen = c.get("scenarios") or t.get("scenarios") or []
            tag = tags.get(c.get("variant", "default"))
            st, note = check_status(c["id"], set(scen), tag, verdicts, summaries, runlevel)
            checks.append({"id": c["id"], "variant": c.get("variant", "default"), "status": st, "note": note})
        sts = [c["status"] for c in checks if c["status"] != OOS]
        res = FAIL if FAIL in sts else PASS if sts and all(s == PASS for s in sts) and not t.get("external") else \
            NOTRUN if not any(s in (PASS, FAIL, PARTIAL) for s in sts) else INCOMPLETE
        row.update(result=res, checks=checks, external=t.get("external", []))
        if t.get("proxy"):
            row["scope"] = "proxy only; the UI action itself is NOT RUN (no TradingView)"
        rows.append(row)
    return rows


# --------------------------------------------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------------------------------------------
def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def make_loader(results_root, man, tm, data_dir):
    cache = {}
    by_short = {sid_short(s["id"]): s for s in man.get("scenarios", [])}

    def load(tag, sid):
        if not tag:
            return None
        k = (tag, sid)
        if k not in cache:
            p = os.path.join(results_root, tag, sid + ".json")
            sc = next((s for s in man.get("scenarios", []) if s["id"] == sid), {"id": sid})
            cand = None
            if os.path.exists(p):
                cp = os.path.join(data_dir, (sc.get("files") or {}).get("json", ""))
                if sc.get("files") and os.path.exists(cp):
                    cand = load_json(cp)
                cache[k] = Run(load_json(p), tm, sc, cand)
            else:
                cache[k] = None
        return cache[k]
    return load, by_short


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--results", default=os.path.join(STRESS, "out", "results"))
    ap.add_argument("--manifest", default=os.path.join(STRESS, "out", "manifest.json"))
    ap.add_argument("--only", default=None)
    ap.add_argument("--variant", default="default")
    ap.add_argument("--mode", default=None)
    ap.add_argument("--class8", choices=("on", "off"), default=None)
    ap.add_argument("--provisional", choices=("on", "off"), default=None)
    ap.add_argument("--classes", default=None)
    ap.add_argument("--horizon", type=float, default=None)
    ap.add_argument("--pair-tag", default=None)
    ap.add_argument("--learn-tag", default=None)
    ap.add_argument("--exact-trio", default=None)
    ap.add_argument("--titlemap", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--redteam", action="store_true")
    ap.add_argument("--variant-tag", action="append", default=[], help="VARIANT=TAG, e.g. V-ALERTS=apex_py_valerts")
    a = ap.parse_args(argv)
    tm = load_titlemap(a.titlemap)
    man = load_json(a.manifest)
    data_dir = os.path.dirname(os.path.abspath(a.manifest))
    load, by_short = make_loader(a.results, man, tm, data_dir)

    def lookup_for(tag):
        def lookup(kind, sid):
            if kind == "pair":
                return load(a.pair_tag, sid)
            if kind == "learn":
                return load(a.learn_tag, sid)
            if kind == "control":
                c = by_short.get(VOLUME_SCEN.get(sid_short(sid), ""))
                return load(tag, c["id"]) if c else None
            return None
        return lookup

    tags = {"default": a.tag}
    for vt in a.variant_tag:
        k, _, v = vt.partition("=")
        tags[k] = v
    only = set(a.only.split(",")) if a.only else None
    verdicts, runlevel, any_fail = {}, {}, False
    for vname, tag in tags.items():
        if not a.redteam and vname != "default":
            continue
        ctx = Ctx(variant=a.variant if vname == "default" else vname, mode=a.mode,
                  class8=None if a.class8 is None else a.class8 == "on",
                  provisional=None if a.provisional is None else a.provisional == "on",
                  classes=[int(x) for x in a.classes.split(",")] if a.classes else None,
                  horizon=a.horizon, lookup=lookup_for(tag), exact_trio=a.exact_trio)
        rdir = os.path.join(a.results, tag)
        if not os.path.isdir(rdir):
            print(f"[{vname}] results directory missing: {rdir}")
            continue
        vt, runs = {}, {}
        for sc in man.get("scenarios", []):
            if only and sid_short(sc["id"]) not in only and sc["id"] not in only:
                continue
            r = load(tag, sc["id"])
            if r is None:
                continue
            runs[sc["id"]] = r
            vt[sc["id"]] = check_scenario(r, ctx)
        verdicts[tag] = vt
        runlevel[tag] = {"X-SCALE": x_scale(runs, man, ctx, tm)}
        print(f"\n=== check_apex · tag {tag} · variant {ctx.variant} · mode {ctx.mode} · class 8 "
              f"{'on' if ctx.class8_on else 'off'} · provisional {'on' if ctx.provisional_on else 'off'} · "
              f"{len(vt)} scenarios (a smoke of the checker, not a Phase 6 result unless run on the frozen build)")
        for sid, v in vt.items():
            any_fail |= any(x["status"] == FAIL for x in v.values())
            if a.brief:
                print(f"{sid:34s} " + " ".join(f"{k}={short(x['status'])}" for k, x in v.items()))
                continue
            print(f"\n{sid}")
            for k, x in v.items():
                print(f"  {k:9s} {x['status']}" + (f": {x['reason']}" if x.get("reason") else ""))
        for k, x in runlevel[tag].items():
            any_fail |= x["status"] == FAIL
            print(f"\n[run-level] {k} {x['status']}" + (f": {x['reason']}" if x.get("reason") else ""))
    out = {"tags": tags, "verdicts": verdicts, "runlevel": runlevel}
    if a.redteam:
        rmap = load_json(REDTEAM_MAP)
        summaries = {}
        for tag in tags.values():
            p = os.path.join(a.results, tag, "summary.json")
            if os.path.exists(p):
                summaries[tag] = load_json(p)
        rows = redteam_rows(rmap, tags, verdicts, summaries, runlevel)
        out["redteam"] = rows
        print("\n=== red-team tests 1-60 (PASS only when every listed check passes on every listed scenario; "
              "INCOMPLETE and NOT RUN are not passes)")
        for row in rows:
            bad = [f"{c['id']}[{c['variant']}]={c['status']}" for c in row.get("checks", []) if c["status"] != PASS]
            print(f"{row['test']:>2} {row['name'][:30]:30s} {row['result']:10s} (VP: {row['vp_status'][:40]})"
                  + (f" · {'; '.join(bad)[:200]}" if bad else "") + (f" · {row.get('reason')}" if row.get("reason") else ""))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, default=str)
    return 1 if any_fail else 0


def short(st):
    return {PASS: "P", FAIL: "F", PARTIAL: "p", NA: "-", NOTRUN: "NR", NOTBUILT: "NB", OOS: "OOS"}.get(st, st)


if __name__ == "__main__":
    sys.exit(main())
