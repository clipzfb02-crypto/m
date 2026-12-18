#!/usr/bin/env python3
"""check_apex.py: the APEX X-assertions of VALIDATION_PLAN §4.2 (the VP §7 path), as amended by DEV-44, DEV-51,
DEV-56, DEV-57, DEV-58 and DEV-71, with VP-H2, VP-H3 and VP-R6, the VP-C5 roll-up and the red-team map of
§4.3-§4.8 (xassert/redteam_map.json).

It reads result JSONs only (the run_stress.mjs / run_python_ref.py schema, apex/validation/stress/out/results/<tag>/),
so it works on either SUT. It never reads APEX_ULTIMATE.pine. Plot titles and probe fields are mapped to roles by a
title map (DEFAULT_TITLEMAP below; --titlemap FILE merges over it). The exact strings VP-H3, X-DOL and X-WARM check,
the X-CAPS worst case and the X-DST session windows are read from apex/APEX_ARCHITECTURE.md at run time
(arch_strings()); they are not typed here.

Usage (repo root; standard library only; run with -I):
  python -I apex/APEX_TESTS/phase6/check_apex.py --tag apex_py [--only S06,S43b] [--variant default|V-ALERTS|V-FAST|...]
      [--mode BALANCED|FAST] [--class8 on|off] [--provisional on|off] [--classes 8,9,...]
      [--pair-tag TAG] [--learn-tag TAG] [--exact-trio DIR] [--titlemap FILE] [--results DIR] [--manifest FILE]
      [--json OUT] [--brief] [--redteam [--variant-tag V-ALERTS=TAG ...]]

Verdicts: PASS; FAIL; PARTIAL (every clause that could be evaluated passed, at least one could not); NOT APPLICABLE
(with its reason); NOT RUN; NOT BUILT; OUT OF SCOPE (DEV-56). Only PASS is a pass. Exit code 1 when any verdict is
FAIL, else 0.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import importlib.util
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
CAP_PER_TYPE, CAP_POLYLINES, CAP_ARRAY = 400, 8, 100000

# --------------------------------------------------------------------------------------------------------------
# title map: role -> candidate titles (first present wins). R-106 contract (DEV-56 §1.3) first, then aliases.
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
        "k4on": ["K4 gate on", "K4 gate on [—]"],
        # probe (§1.3 as amended by DEV-46, DEV-56, DEV-57, DEV-58)
        "up_top": ["_p up top"], "up_bottom": ["_p up bottom"], "up_key": ["_p up key0", "_p up keyTk"],
        "up_kind": ["_p up kind"], "up_formT": ["_p up formT"],
        "dn_top": ["_p dn top"], "dn_bottom": ["_p dn bottom"], "dn_key": ["_p dn key0", "_p dn keyTk"],
        "dn_kind": ["_p dn kind"], "dn_formT": ["_p dn formT"],
        "atr": ["_p ATR14"], "confirmed": ["_p confirmed"], "engine": ["_p engine bar", "_p eng"],
        "life_up": ["_p up life event"], "life_dn": ["_p dn life event"],
        "life_count_up": ["_p up life count"], "life_count_dn": ["_p dn life count"],
        "life_key_up": ["_p up life key0"], "life_key_dn": ["_p dn life key0"],
        "insert": ["_p insert bar"], "ins_price": ["_p insert price"], "ins_side": ["_p insert side"],
        "ins_near": ["_p insert near ATR"],
        "why_up": ["_p up tgtChgWhy"], "why_dn": ["_p dn tgtChgWhy"],
        "alert_mask": ["s16 alMask", "_p alert mask"], "alert_key": ["_p alert key"],
        "held_mask": ["s16 alHeld", "_p held mask", "_p alert held mask"],
        "ann8_side": ["_p class8 side", "_p ann8 side"], "ann8_key": ["_p class8 key0", "_p ann8 key0"],
        "lead": ["_p leadSide"], "czch": ["_p czCh"], "czch_side": ["_p czChSide"],
        "p_up": ["_p pUp"], "p_dn": ["_p pDn"],
        "cand_key_up": ["_p up cand key0"], "cand_key_dn": ["_p dn cand key0"],
        "cand_p_up": ["_p up cand pPrior"], "cand_p_dn": ["_p dn cand pPrior"],
        "sel_dest_up": ["_p up sel dest"], "sel_dest_dn": ["_p dn sel dest"],
        "sel_ranked_up": ["_p up sel ranked"], "sel_ranked_dn": ["_p dn sel ranked"],
        "tt_dest_up": ["_p up tt dest"], "tt_dest_dn": ["_p dn tt dest"],
        "rank_up": ["_p up rank"], "rank_dn": ["_p dn rank"],
        "appr_up": ["_p up approaching"], "appr_dn": ["_p dn approaching"],
        "hysb": ["_p Hys-B"], "cone_status": ["_p cone status"], "n_eff": ["_p n_eff"],
        "n_eff_pooled": ["_p n_eff pooled"], "q50": ["_p q50H"], "q10H": ["_p q10H"], "q90H": ["_p q90H"],
        "horizon": ["_p H"],
        "gap": ["_p GAP"], "hole": ["_p HOLE"], "sess": ["_p session-in"], "dnew": ["_p dnew"], "wnew": ["_p wnew"],
        "inv": ["_p invariant hits"], "dq": ["_p dqCode"], "slotmin": ["_p slotMin"],
    },
    "size_prefix": "_p n ",                 # collection sizes (X-CAPS arrays < 100,000)
    # class c is bit (c + offset) of the alert and held masks. ARCH §20.2 R-129: bit (class - 8) in "s16 alMask" and
    # "s16 alHeld"; SUT-R's record field "_p alert mask" (sutr_types classMask) keeps bit (class - 1). Per title; the
    # scalar is the fallback for a title not listed.
    "alert_mask_bit_offset": -8,
    "mask_bit_offsets": {"s16 alMask": -8, "s16 alHeld": -8, "_p alert mask": -1},
    "alertconditions": {"8": ["New DOL target"], "9": ["DOL target reached"], "10": ["Liquidity sweep"],
                        "11": ["Reclaim"], "12": ["Accepted beyond"], "13": ["Tier-A event ahead"],
                        "14": ["Data quality warning"], "15": ["New iFVG"]},
    "class_phrases": {"8": ["new target"]},  # class 8 words in a bundled message (R-106 item 6 example)
    "provisional_prefix": "PROVISIONAL",
    "cone_status_codes": {"NONE": 0, "U0": 1, "PROVISIONAL": 2, "NORMAL": 3},
    "live_states": [4, 5, 6, 11], "reached_dest": [7, 8, 12], "z4_dest": [11], "sweep_events": [7, 8],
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
    """The strings and numbers the assertions read from ARCH §20.2 R-106…R-109 and §17. A missing anchor gives None,
    and the clause that needs it reports NOT APPLICABLE (fail closed), never a pass."""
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
        "reached": grab(r106, r'– "(Reached ✓ \[L1\])"'),
        "ds_warm": grab(r106, r'"(DS — \(rank warms up\))"'),
        "label_up": grab(r106, r'line 1: "(DOL ▲) <name>"'),
        "label_dn": grab(r106, r'or "(DOL ▼) <name>"'),
    }
    m = re.search(r"Drawings, worst case ≈ (\d+) lines / (\d+) boxes / (\d+) labels / (\d+) polylines", r106)
    s["caps"] = dict(zip(("lines", "boxes", "labels", "polylines"), map(int, m.groups()))) if m else None
    m = re.search(r"\*\*Words\*\*(.*?)\*\*Why:\*\*", r106, re.S)
    words = m.group(1) if m else ""
    s["dq_words"] = {
        "chart type": [w for w in re.findall(r'"(● non-standard chart[^"]*)"', words) if not w.startswith(";")][:1],
        "volatility": re.findall(r'"(○ (?:warming <n>/513|volatility slots <k>/5 sessions|volatility warming) \[L1\])"', words),
        "events": re.findall(r'"(◐ event risk unknown \[L1\])"', words),
        "volume": re.findall(r'"(◐ volume unavailable \[L1\]|○ volume warming <n>/99 \[L1\])"', words),
        "feed": re.findall(r'"(◐ feed delayed[^"]*)"', words),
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


def clause(viol, checked, na=None, note=None, **info):
    if na:
        return {"status": NA, "reason": na}
    if checked == 0:
        return {"status": NA, "reason": note or "nothing to check on this run"}
    d = {"status": FAIL if viol else PASS, "checked": checked, "violations": len(viol), "examples": viol[:8]}
    if note:
        d["note"] = note
    d.update(info)
    return d


def combine(clauses, **info):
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


def placement(events, triggers, held):
    """events, triggers, held: sets of engine indices. Returns (misplaced, missing unflagged, held without trigger)."""
    return sorted(events - triggers), sorted(triggers - events - held), sorted(held - triggers)


# --------------------------------------------------------------------------------------------------------------
# the run wrapper
# --------------------------------------------------------------------------------------------------------------
class Run:
    def __init__(self, res, tm=None, sc=None, candles=None):
        self.res = res or {}
        self.tm = tm or DEFAULT_TITLEMAP
        F = self.res.get("full") or {}
        self.ok = bool(F.get("ok"))
        self.plots = F.get("plots") or {}
        self.times = F.get("times") or []
        self.n = len(self.times)
        self.alerts = F.get("alerts") or []
        self.draw = F.get("drawings") or {}
        self.sc = sc or {}
        self.id = self.res.get("id") or self.sc.get("id") or "?"
        self.short = sid_short(self.id)
        self.candles = candles
        self.tick = num(self.res.get("mintick")) or num(self.sc.get("tick")) or 0.0
        self.off = int(self.tm.get("alert_mask_bit_offset", -8))
        self._E = None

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

    def v(self, role, i):
        s = self.get(role)
        return num(s[i]) if s is not None and 0 <= i < len(s) else None

    def engine_bars(self):
        """Engine bars (ARCH §20.2 R-78: confirmed, dataOK and time >= start). Without an exported engine flag the
        fallback is confirmed bars with a defined ATR14 (dataOK needs it; R-32: the first engine bar is 13)."""
        if self._E is None:
            e = self.get("engine")
            if e is not None:
                self._E = [i for i in range(self.n) if num(e[i]) == 1]
            else:
                c, a = self.get("confirmed"), self.get("atr")
                self._E = [i for i in range(self.n) if (c is None or num(c[i]) == 1) and (a is None or num(a[i]) is not None)]
        return self._E

    # targets
    def tgt(self, s, i):
        return self.v("tgt_up" if s == 1 else "tgt_dn", i)

    def key(self, s, i):
        if self.tgt(s, i) is None:
            return None
        p = "up_" if s == 1 else "dn_"
        parts = [self.v(p + r, i) for r in ("kind", "key", "formT") if self.title(p + r)]
        return tuple(parts) if parts else ("price", self.tgt(s, i))

    def key_exact(self):
        return all(self.title(r) for r in ("up_key", "dn_key"))

    def side(self, i):
        v = self.v("dol_side", i)
        return int(v) if v in (1.0, -1.0) else 0

    def shown_key(self, i):
        s = self.side(i)
        k = self.key(s, i) if s else None
        return (s, k) if k is not None else None

    def mask_off(self, role):
        return int((self.tm.get("mask_bit_offsets") or {}).get(self.title(role), self.off))

    def classes(self, i, role="alert_mask"):
        m = self.v(role, i)
        off = self.mask_off(role)
        return {c for c in CLASSES if c + off >= 0 and mask_has(m, c, off)} if m is not None else set()

    # drawings
    def labels(self):
        return [l for l in (self.draw.get("labels") or []) if isinstance(l, dict)]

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
        return out

    def dol_label(self, s):
        A = arch_strings()
        pre = A["label_up"] if s == 1 else A["label_dn"]
        if not pre:
            return None
        for l in self.labels():
            if str(l.get("text", "")).split("\n")[0].startswith(pre):
                return l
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
# R-19 hold, F-30b-style counters, class 8 rule (DEV-58)
# --------------------------------------------------------------------------------------------------------------
def replay_hold(lead, has_up, has_dn, hold=2):
    """VP DEV-56 P6-S1 (iii) / X-DOL: the leading side is shown; another leading side takes over after `hold`
    consecutive engine bars, at once when nothing is shown or the shown side has no T; with no leading side the shown
    side is kept while its T exists. A bar with no leading side or with the shown side leading breaks the count."""
    shown, ch, chs, out = 0, 0, 0, []
    for L, hu, hd in zip(lead, has_up, has_dn):
        has = {1: bool(hu), -1: bool(hd)}
        L = int(L) if L in (1, -1, 1.0, -1.0) else 0
        if L:
            if shown == 0 or not has[shown]:
                shown, ch, chs = L, 0, 0
            elif L == shown:
                ch, chs = 0, 0
            else:
                ch = ch + 1 if chs == L else 1
                chs = L
                if ch >= hold:
                    shown, ch, chs = L, 0, 0
        else:
            ch, chs = 0, 0
            if shown and not has[shown]:
                shown = 0
        out.append(shown)
    return out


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


def class9_triggers(r):
    """Engine indices k (into r.engine_bars()) where the shown target of k-1 is reached (DEV-57/58): its trade-through
    destination leaves the live states (L6, L7, Z3: destinations 7, 8, 12). Probe mode reads the per-side trade-through
    destination; without it an APPROX mode reads candles (one-tick trade-through, or a zone filled to its midpoint)
    and requires the target key to change. Returns (triggers, z4_bars, keys, mode) or (None, reason)."""
    miss = r.missing("dol_side", "tgt_up", "tgt_dn")
    if miss:
        return None, f"roles missing: {', '.join(miss)}"
    E = r.engine_bars()
    probe = not r.missing("tt_dest_up", "tt_dest_dn")
    if not probe and not r.candles:
        return None, "no trade-through destination exported and no candles to approximate it"
    reached = set(r.tm.get("reached_dest", [7, 8, 12]))
    z4d = set(r.tm.get("z4_dest", [11]))
    trig, z4, keys = set(), set(), {}
    for k in range(1, len(E)):
        i, p = E[k], E[k - 1]
        s = r.side(p)
        P = r.tgt(s, p) if s else None
        if P is None:
            continue
        K = (s, r.key(s, p))
        if probe:
            d = r.v("tt_dest_up" if s == 1 else "tt_dest_dn", i)
            if d is not None and int(d) in reached:
                trig.add(k)
                keys[k] = K
            elif d is not None and int(d) in z4d:
                z4.add(k)
        else:
            c = r.candles[i]
            pre = "up_" if s == 1 else "dn_"
            top, bot = r.v(pre + "top", p), r.v(pre + "bottom", p)
            if top is not None and bot is not None and top - bot > EPS * max(1.0, abs(top)):
                lvl = (top + bot) / 2.0
                hit = c["high"] >= lvl if s == 1 else c["low"] <= lvl
            else:
                hit = (c["high"] >= P + r.tick if r.tick else c["high"] > P) if s == 1 else \
                      (c["low"] <= P - r.tick if r.tick else c["low"] < P)
            if hit and r.key(s, i) != K[1]:
                trig.add(k)
                keys[k] = K
    return (trig, z4, keys, "probe" if probe else "APPROX (candles)"), None


def class14_triggers(r):
    """Engine indices where a subsystem j in 1..4 of R-106 item 12 moves from OK/WARMING to DEGRADED/BLOCKED (price
    j = 0 and feed j = 5 never raise it); before the first engine bar every subsystem counts as OK."""
    if r.missing("dq"):
        return None
    C = r.tm["dq_codes"]
    good, bad = {C["OK"], C["WARMING"]}, {C["DEGRADED"], C["BLOCKED"]}
    E = r.engine_bars()
    out, prev = {}, None
    for k, i in enumerate(E):
        code = r.v("dq", i)
        if code is None:
            continue
        for j in (1, 2, 3, 4):
            a = C["OK"] if prev is None else dq_slot(prev, j)
            b = dq_slot(code, j)
            if a in good and b in bad:
                out.setdefault(k, []).append(j)
        prev = code
    return out


def sel_triggers(r, c):
    """Classes 10-12 (DEV-57 VP-R6): a side's selected event has destination 8 (ranked at t-1), 9, 10."""
    if r.missing("sel_dest_up", "sel_dest_dn") or (c == 10 and r.missing("sel_ranked_up", "sel_ranked_dn")):
        return None
    dest = r.tm["dest_by_class"][str(c)]
    E, out = r.engine_bars(), set()
    for k, i in enumerate(E):
        for s in ("up", "dn"):
            d = r.v(f"sel_dest_{s}", i)
            if d is not None and int(d) == dest and (c != 10 or r.v(f"sel_ranked_{s}", i) == 1):
                out.add(k)
    return out


# --------------------------------------------------------------------------------------------------------------
# context
# --------------------------------------------------------------------------------------------------------------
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
        self.lookup = lookup or (lambda kind, sid: None)   # kind in {"pair", "learn", "control"}
        self.exact_trio = exact_trio


# --------------------------------------------------------------------------------------------------------------
# assertions (scenario level)
# --------------------------------------------------------------------------------------------------------------
def x_band(r, ctx):
    miss = r.missing("tgt_up", "tgt_dn", "dist_up", "dist_dn")
    if miss:
        return verdict(NA, f"roles missing: {', '.join(miss)}")
    E = r.engine_bars()
    viol, retained, checked = [], 0, 0
    for k, i in enumerate(E):
        for s, dp in ((1, "dist_up"), (-1, "dist_dn")):
            if r.tgt(s, i) is None:
                continue
            checked += 1
            d = r.v(dp, i)
            if d is None:
                viol.append({"bar": i, "side": s, "why": "target shown with Dist na"})
            elif 0.25 - EPS <= d <= 6.0 + EPS:
                continue
            elif -EPS <= d <= 6.6 + EPS and k > 0 and r.key(s, E[k - 1]) == r.key(s, i):
                retained += 1     # DEV-51: an incumbent R-16 retains (d in [0, 6.6]) is reported, not a violation
            else:
                viol.append({"bar": i, "side": s, "d": d})
    cl = {"band": clause(viol, checked, retained_incumbents=retained,
                         note=None if r.key_exact() else "incumbent identity read from price (no key export)")}
    cl["no_target_label"] = end_label_clause(r)
    return combine(cl)


def end_label_clause(r):
    """X-BAND / X-DOL (b): at the end the drawn DOL is the shown side's target, or the grey no-target label."""
    A = arch_strings()
    if not A["no_target"] or not A["label_up"]:
        return clause([], 0, na="ARCH anchor for the DOL label strings not found")
    if r.missing("dol_side"):
        return clause([], 0, na="'DOL side' plot absent (pre-R-106 result or contract)")
    if r.n == 0 or not r.labels():
        return clause([], 0, na="no end-of-run labels in the result")
    E = r.engine_bars()
    e = E[-1] if E else r.n - 1
    s = r.side(e)
    P = r.tgt(s, e) if s else None
    viol = []
    if P is None:
        if r.grey_label() is None:
            viol.append({"bar": e, "why": f"no target shown but no '{A['no_target']}' label"})
        if r.dol_label(1) or r.dol_label(-1):
            viol.append({"bar": e, "why": "a DOL ▲/▼ label is drawn while nothing is shown"})
    else:
        if r.dol_label(s) is None:
            viol.append({"bar": e, "why": f"side {s} shown but no '{A['label_up'] if s == 1 else A['label_dn']}' label"})
        if r.grey_label() is not None:
            viol.append({"bar": e, "why": "grey no-target label drawn while a target is shown"})
        top = r.v("up_top" if s == 1 else "dn_top", e)
        bot = r.v("up_bottom" if s == 1 else "dn_bottom", e)
        if not drawn_at(r, P, top, bot):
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
        return verdict(NA, "candles not loaded (scenario data missing)")
    if not r.missing("insert", "ins_price", "ins_side"):
        mode, items = "probe", []
        for i in range(r.n):
            if r.v("insert", i) == 1 and r.v("ins_price", i) is not None and r.v("ins_side", i) in (1, -1):
                items.append((i, int(r.v("ins_side", i)), r.v("ins_price", i)))
    elif not r.missing("insert", "tgt_up", "tgt_dn"):
        mode, items, seen = "APPROX (first appearance of a target key on an insertion bar)", [], set()
        for i in range(r.n):
            for s in (1, -1):
                k = r.key(s, i)
                if k is not None and (s, k) not in seen:
                    seen.add((s, k))
                    if r.v("insert", i) == 1:
                        pre = "up_" if s == 1 else "dn_"
                        far = r.v(pre + ("top" if s == 1 else "bottom"), i)
                        items.append((i, s, far if far is not None else r.tgt(s, i)))
    else:
        return verdict(NA, "roles missing: insertion flag/price")
    viol = []
    for i, s, P in items:
        c = r.candles[i]
        through = (c["high"] >= P + r.tick if r.tick else c["high"] > P) if s == 1 else \
                  (c["low"] <= P - r.tick if r.tick else c["low"] < P)
        if through:
            viol.append({"bar": i, "side": s, "level": P, "high": c["high"], "low": c["low"]})
    return combine({"arrive": clause(viol, len(items), note=mode)})


def x_evt(r, ctx):
    cl = {}
    inv = r.get("inv")
    if inv is None:
        cl["invariants"] = clause([], 0, na="'invariant hits' probe field absent")
    else:
        bad = [{"bar": i, "hits": num(x)} for i, x in enumerate(inv) if (num(x) or 0) != 0]
        cl["invariants"] = clause(bad, r.n)
    if r.missing("life_count_up", "life_count_dn"):
        cl["one_event_per_side_bar"] = clause([], 0, na="the probe exports one lifecycle code per side per bar, so a "
                                                       "second event on the bar is not observable")
    else:
        bad = [{"bar": i, "side": s} for i in range(r.n) for s in ("up", "dn") if (r.v(f"life_count_{s}", i) or 0) > 1]
        cl["one_event_per_side_bar"] = clause(bad, r.n)
    if r.missing("life_up", "life_dn") or (r.missing("life_key_up", "life_key_dn") and r.missing("tgt_up", "tgt_dn")):
        cl["one_sweep_per_key"] = clause([], 0, na="lifecycle event or target roles missing")
    else:
        sw = set(r.tm.get("sweep_events", [7, 8]))
        seen, bad, n, unkeyed = {}, [], 0, 0
        for i in range(1, r.n):
            for s, role in ((1, "life_up"), (-1, "life_dn")):
                e = r.v(role, i)
                if e is None or int(e) not in sw:
                    continue
                lk = r.v("life_key_up" if s == 1 else "life_key_dn", i)
                why = r.v("why_up" if s == 1 else "why_dn", i)
                if lk is not None:
                    k = ("event key", lk)
                elif (r.key(s, i - 1) is not None and r.key(s, i - 1) != r.key(s, i)
                      and (why is None or int(why) == 2)):
                    k = r.key(s, i - 1)
                else:
                    unkeyed += 1
                    continue
                n += 1
                if (s, k) in seen:
                    bad.append({"bar": i, "side": s, "key": k, "first": seen[(s, k)]})
                else:
                    seen[(s, k)] = i
        cl["one_sweep_per_key"] = clause(bad, n, note=None if r.title("life_key_up") else "APPROX: without the event's key a sweep is keyed by the side's "
                                         "target of t-1 only when that target left on the bar by lifecycle (tgtChgWhy 2); "
                                         "other sweeps are unkeyed",
                                         unkeyed_sweeps=unkeyed)
    return combine(cl)


def x_merge(r, ctx):
    cl = {}
    if r.missing("tgt_up", "tgt_dn", "up_key", "dn_key"):
        cl["no_duplicate_keys"] = clause([], 0, na="target key roles missing")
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
        cl["creation_pairs"] = clause([], 0, na="no per-creation candidate export (DEV-44/DEV-51 need, on each insertion "
                                                "bar, the new point candidate's distance in ATR to the nearest live "
                                                "candidate of its merge class: probe field '_p insert near ATR')")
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
        if r.missing("tgt_up", "tgt_dn") or not r.candles:
            cl["S42_pools"] = clause([], 0, na="target roles or candles missing")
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
                out.append((i, s, int(e), r.key(s, i - 1) if i else None))
    return out


def x_life(r, ctx):
    if r.short not in LIFE_SCEN:
        return verdict(NA, "X-LIFE reads the planted constructions " + ", ".join(LIFE_SCEN))
    if r.missing("life_up", "life_dn"):
        return verdict(NA, "lifecycle event roles missing")
    o = ctx.lookup("pair", r.id)
    if o is None:
        return verdict(NOTRUN, "needs the other SUT's result (--pair-tag)")
    if o.missing("life_up", "life_dn"):
        return verdict(NA, "the other SUT's result lacks the lifecycle event roles")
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
    roles = [x for x in ("tgt_up", "tgt_dn", "ds_up", "ds_dn", "dol_side", "rank_up", "rank_dn", "appr_up", "appr_dn",
                         "up_key", "dn_key") if r.title(x) and o.title(x)]
    absent = [x for x in ("tgt_up", "tgt_dn", "ds_up", "ds_dn", "dol_side", "rank_up", "rank_dn", "appr_up", "appr_dn")
              if x not in roles]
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
        cl["roles_absent"] = clause([], 0, na="not exported: " + ", ".join(absent))
    return combine(cl)


def x_volinv(r, ctx):
    if r.short not in VOLUME_SCEN:
        return verdict(NA, "X-VOLINV reads S15-S18 against their controls")
    o = ctx.lookup("control", r.id)
    cl = {}
    if o is None:
        cl["price_only_equal"] = clause([], 0, na=f"control {VOLUME_SCEN[r.short]} result missing")
    else:
        skip = {t for role in r.tm.get("volume_roles", []) for t in r.tm["plots"].get(role, [])}
        common = [t for t in r.plots if t in o.plots and t not in skip]
        viol = []
        for t in common:
            a, b = r.plots[t], o.plots[t]
            for i in range(min(len(a), len(b))):
                if not feq(a[i], b[i]):
                    viol.append({"plot": t, "bar": i, "scenario": num(a[i]), "control": num(b[i])})
                    break
        cl["price_only_equal"] = clause(viol, len(common), note="every common plot but the volume roles " + str(sorted(skip)))
        if r.title("dq") and o.title("dq"):
            bad = []
            for i in range(min(r.n, o.n)):
                a, b = r.v("dq", i), o.v("dq", i)
                if a is None or b is None:
                    continue
                if any(dq_slot(a, j) != dq_slot(b, j) for j in (0, 1, 2, 3, 5)):
                    bad.append({"bar": i})
            cl["dq_other_slots_equal"] = clause(bad[:50], min(r.n, o.n))
    C = r.tm["dq_codes"]
    if r.missing("dq"):
        cl["volume_degraded_not_blocked"] = clause([], 0, na="'dqCode' probe field absent")
    else:
        bad, n = [], 0
        for i in r.engine_bars():
            st = dq_slot(r.v("dq", i), 4)
            if st is None:
                continue
            n += 1
            vol = num(r.candles[i].get("volume")) if r.candles else 1.0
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
    if r.missing("k4on"):
        cl["reach_na_when_gate_off"] = clause([], 0, na="'K4 gate on' plot absent")
    else:
        bad, n = [], 0
        for role in ("reach_up", "reach_dn"):
            if r.title(role) is None:
                continue
            for i in range(r.n):
                if r.v("k4on", i) != 1:
                    n += 1
                    if r.v(role, i) is not None:
                        bad.append({"bar": i, "plot": r.title(role), "value": r.v(role, i)})
        cl["reach_na_when_gate_off"] = clause(bad, n, na=None if n or r.title("reach_up") else "Reach plots absent")
    S = [(w, t) for w, t in r.strings() if "%" in t]
    bad = [{"where": w, "text": t[:100]} for w, t in S if "±" not in t and "n " not in t]
    loose = sum(1 for _, t in S if "±" not in t and "n " in t and not re.search(r"(^|[^A-Za-z])n [0-9]", t))
    cl["percent_typed"] = clause(bad, len(S), note="no rendered string carries '%'" if not S else None,
                                 loose_n_matches=loose)
    if not S:
        cl["percent_typed"] = {"status": PASS, "checked": len(r.strings()), "violations": 0,
                               "note": "no rendered string carries '%' (vacuous over the captured strings)"} \
            if r.strings() else clause([], 0, na="no rendered strings captured")
    return combine(cl)


def x_warm(r, ctx):
    A = arch_strings()
    cl = {}
    W = min(WARM_BARS, r.n)
    bad, n = [], 0
    for role in ("ds_up", "ds_dn", "reach_up", "reach_dn"):
        if r.title(role) is None:
            continue
        for i in range(W):
            n += 1
            if r.v(role, i) is not None:
                bad.append({"bar": i, "plot": r.title(role), "value": r.v(role, i)})
    if r.title("k4on"):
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
        if s is None:
            continue
        for i in range(W):
            n0 += 1
            if num(s[i]) == 0:
                bad0.append({"bar": i, "plot": r.title(role)})
    cl["never_zero_while_warming"] = clause(bad0, n0)
    if r.title("dq"):
        badq = [{"bar": i} for i in r.engine_bars() if i < WARM_BARS and r.v("dq", i) is not None
                and dq_slot(r.v("dq", i), 1) != r.tm["dq_codes"]["WARMING"]]
        cl["dq_volatility_warming"] = clause(badq, len([i for i in r.engine_bars() if i < WARM_BARS]))
    E = r.engine_bars()
    e = E[-1] if E else None
    if e is None or e >= WARM_BARS:
        cl["warming_label_line"] = clause([], 0, na="the run ends after bar 513, so the end label is past warm-up")
    elif r.missing("dol_side"):
        cl["warming_label_line"] = clause([], 0, na="'DOL side' plot absent")
    else:
        pats = [words_regex(w) for w in A["dq_words"]["volatility"] if "513" in w]
        s = r.side(e)
        lab = r.dol_label(s) if s else None
        if not pats:
            cl["warming_label_line"] = clause([], 0, na="ARCH warming words not found")
        elif lab is None:
            g = r.grey_label()
            cl["warming_label_line"] = clause([], 0, na="no DOL ▲/▼ label at the end (grey label: warming line "
                                                        f"{'present' if g and re.search(pats[0], g.get('text', '')) else 'absent'}"
                                                        "; R-106 item 5 puts the line on the target label)")
        else:
            txt = lab.get("text", "")
            bad = [] if re.search(pats[0], txt) else [{"label": txt[:100], "want": A["dq_words"]["volatility"][0]}]
            if A["ds_warm"] and A["ds_warm"] not in txt:
                bad.append({"label": txt[:100], "want": A["ds_warm"]})
            cl["warming_label_line"] = clause(bad, 1)
    return combine(cl)


def x_gap(r, ctx):
    if not r.candles:
        return verdict(NA, "candles not loaded")
    if r.missing("gap", "atr"):
        return verdict(NA, "roles missing: " + ", ".join(r.missing("gap", "atr")))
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
        return verdict(NA, "no HTF row fields exported (title map 'htf_rows' empty; the bias table is OFF by default)")
    try:
        chart = {"W": 10080, "D": 1440}.get(str(r.sc.get("tf")), None) or int(r.sc.get("tf"))
    except (TypeError, ValueError):
        return verdict(NA, "chart TF unknown")
    bad, n = [], 0
    for row in rows:
        tfm, q = row.get("tf_minutes"), r.plots.get(row.get("q"))
        if q is None or tfm is None or tfm > chart:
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
        return verdict(NA, "ARCH §17 session windows not found")
    names = r.tm.get("session_bits", [])
    order = [next(w for w in wins if w[0] == nm) for nm in names if any(w[0] == nm for w in wins)]
    cl = {}
    if r.missing("sess"):
        cl["D1_offset_errors"] = clause([], 0, na="'session-in' probe field absent")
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
    if r.missing("dnew", "wnew"):
        cl["D2_D3_boundaries"] = clause([], 0, na="'dnew'/'wnew' probe fields absent (dst_check.py D2/D3)")
    else:
        sys.path.insert(0, STRESS)
        try:
            import dst_check as dc
        finally:
            sys.path.remove(STRESS)
        exp_d = dc.change([dc.trading_date(t) for t in r.times])
        exp_w = dc.change([dc.trading_date(t).isocalendar()[:2] for t in r.times])
        bad = [{"bar": i, "dnew": r.v("dnew", i), "expected": exp_d[i]} for i in range(1, r.n)
               if int(r.v("dnew", i) or 0) != exp_d[i]]
        badw = [{"bar": i, "wnew": r.v("wnew", i), "expected": exp_w[i]} for i in range(1, r.n)
                if int(r.v("wnew", i) or 0) != exp_w[i]]
        cl["D2_D3_boundaries"] = clause(bad + badw, max(r.n - 1, 0))
    return combine(cl)


def x_path(r, ctx):
    cl = {}
    paths = [p for p in (r.draw.get("polylines") or []) if isinstance(p, dict) and
             (p.get("role") == "path" or (not p.get("closed") and len({num(q.get("price")) for q in p.get("points", [])}) == 1))]
    E = r.engine_bars()
    if not paths:
        cl["path_end"] = clause([], 0, na="no path drawn (the path is OFF by default, R-106)")
    elif not r.candles or not E:
        cl["path_end"] = clause([], 0, na="candles not loaded")
    else:
        c = r.candles[E[-1]]["close"]
        bad = [{"end": num(p["points"][-1].get("price")), "close": c} for p in paths if p.get("points")
               and not feq(p["points"][-1].get("price"), c)]
        cl["path_end"] = clause(bad, len(paths))
    if r.missing("q10", "q90"):
        cl["quantile_order"] = clause([], 0, na="range plots absent")
    else:
        bad, n = [], 0
        # q50 is the probe's q50H (a move at H, not a price): it is ordered against the probe's q10H/q90H when they are
        # exported, else against the plotted range (same units assumed); the plotted q10 <= q90 is always checked
        probe_q = not r.missing("q10H", "q90H")

        def ordered(lo, mid, hi):
            return lo - EPS * max(1, abs(lo)) <= mid <= hi + EPS * max(1, abs(hi))
        for i in range(r.n):
            a, b, m = r.v("q10", i), r.v("q90", i), r.v("q50", i)
            lo, hi = (r.v("q10H", i), r.v("q90H", i)) if probe_q else (a, b)
            if a is None or b is None:
                continue
            n += 1
            if a > b + EPS * max(1, abs(b)) or (m is not None and lo is not None and hi is not None and not ordered(lo, m, hi)):
                bad.append({"bar": i, "q10": a, "q90": b, "q50": m} if not probe_q else
                           {"bar": i, "q10": a, "q90": b, "q10H": lo, "q50H": m, "q90H": hi})
        cl["quantile_order"] = clause(bad, n, note="q50 not exported: q10 <= q90 only" if not r.title("q50") else
                                      "q10H <= q50H <= q90H (probe) and plotted q10 <= q90" if probe_q else None)
    if r.missing("cone_status", "n_eff"):
        cl["cone_status"] = clause([], 0, na="cone status / n_eff probe fields absent")
    else:
        C = r.tm["cone_status_codes"]
        sym = str((r.sc.get("symbol") or "")).upper()
        tf = str(r.sc.get("tf"))
        H = ctx.horizon or r.v("horizon", r.n - 1 if r.n else 0)
        cme = sym.rstrip("!1") in ("NQ", "ES", "MNQ", "MES", "YM", "MYM", "RTY", "M2K", "CL", "MCL", "NG", "RB", "HO")
        cap_possible = (tf in ("15", "30") and (H is None or H > 20)) or (cme and tf in ("5", "15", "30", "60") and
                                                                           (H is None or H >= 40))
        bad, n, capped = [], 0, 0
        for i in range(r.n):
            st, ne = r.v("cone_status", i), r.v("n_eff", i)
            if st is None:
                continue
            n += 1
            pooled = r.v("n_eff_pooled", i)
            exp = None if ne is None else C["NORMAL"] if ne >= 25 else C["PROVISIONAL"] if ne >= 10 else C["NONE"]
            st = int(st)
            if st == C["U0"]:
                if ne is not None and ne >= 10 or (pooled is not None and pooled < 10):
                    bad.append({"bar": i, "status": "U0", "n_eff": ne, "pooled": pooled})
                continue
            if exp is None:
                if st != C["NONE"]:
                    bad.append({"bar": i, "status": st, "n_eff": None})
                continue
            if st == exp:
                continue
            if exp == C["NORMAL"] and st == C["PROVISIONAL"] and cap_possible:
                capped += 1
                continue
            bad.append({"bar": i, "status": st, "expected": exp, "n_eff": ne})
        cl["cone_status"] = clause(bad, n, capped_reported=capped,
                                   note=None if r.title("n_eff_pooled") else "pooled n_eff not exported: U0 checked on the tercile n_eff only")
    return combine(cl)


def x_why(r, ctx):
    miss = r.missing("tgt_up", "tgt_dn", "why_up", "why_dn")
    if miss:
        return verdict(NA, "roles missing: " + ", ".join(miss))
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
    return combine({"cause_codes": clause(bad, n, code_counts={str(k): v for k, v in codes.items()},
                                          note=None if r.key_exact() else "APPROX: target identity read from price")})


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
    cl["object_counts"] = clause(bad, 4, note=None if caps else "ARCH worst case not found: 400 per type only")
    pre = r.tm.get("size_prefix", "_p n ")
    sz = [t for t in r.plots if t.startswith(pre)]
    if not sz:
        cl["arrays"] = clause([], 0, na="no collection-size probe fields")
    else:
        bad = [{"plot": t, "bar": i, "size": num(x)} for t in sz for i, x in enumerate(r.plots[t])
               if (num(x) or 0) >= CAP_ARRAY]
        cl["arrays"] = clause(bad[:20], len(sz))
    if r.missing("dol_side"):
        cl["live_target_drawn"] = clause([], 0, na="'DOL side' plot absent")
    else:
        E = r.engine_bars()
        e = E[-1] if E else None
        s = r.side(e) if e is not None else 0
        P = r.tgt(s, e) if s else None
        if P is None:
            cl["live_target_drawn"] = clause([], 0, na="no target shown at the end")
        else:
            pre2 = "up_" if s == 1 else "dn_"
            ok = drawn_at(r, P, r.v(pre2 + "top", e), r.v(pre2 + "bottom", e))
            cl["live_target_drawn"] = clause([] if ok else [{"side": s, "price": P}], 1)
    return combine(cl)


def class_events(r, c):
    E = r.engine_bars()
    return {k for k, i in enumerate(E) if c in r.classes(i)}


def held_events(r, c):
    if r.missing("held_mask"):
        return set()
    E = r.engine_bars()
    return {k for k, i in enumerate(E) if c in r.classes(i, "held_mask")}


def x_alert(r, ctx):
    cl = {}
    E = r.engine_bars()
    # (a) one bundled alert() per bar
    pref = str(r.tm.get("provisional_prefix", "PROVISIONAL"))
    prov = [a for a in r.alerts if a.get("type") == "alert" and "provisional" in str(a.get("message", "")).lower()]
    # only a message that starts with the prefix is the separate provisional alert() (R-106 item 6, R-138); any other
    # message stays in the bundle count, so a mislabelled second alert() on a bar still fails (a)
    pids = {id(a) for a in prov if str(a.get("message", "")).startswith(pref)}
    per = {}
    for a in r.alerts:
        if a.get("type") == "alert" and id(a) not in pids:
            per[a.get("bar")] = per.get(a.get("bar"), 0) + 1
    cl["one_bundle_per_bar"] = {"status": PASS, "checked": r.n, "violations": 0} if not [b for b, c in per.items() if c > 1] \
        else clause([{"bar": b, "alerts": c} for b, c in per.items() if c > 1], r.n)
    have_mask = not r.missing("alert_mask")
    if not have_mask:
        for k in ("dedupe_10", "no_4_of_5", "late_events"):
            cl[k] = clause([], 0, na="'alert mask' probe field absent")
    else:
        evs = {c: class_events(r, c) for c in CLASSES}
        # (b) R1 keys
        bad, n, unkeyed = [], 0, set()
        for c in CLASSES:
            last = {}
            for k in sorted(evs[c]):
                i = E[k]
                if c == 8:
                    key = r.shown_key(i) if not r.title("ann8_key") else (r.v("ann8_side", i), r.v("ann8_key", i))
                elif c == 9:
                    key = r.shown_key(E[k - 1]) if k else None
                elif c == 14:
                    key = ("t", r.times[i] if i < len(r.times) else i)
                else:
                    key = r.v("alert_key", i) if r.title("alert_key") else None
                if key is None:
                    unkeyed.add(c)
                    continue
                n += 1
                kk = (c, key)
                if kk in last and k - last[kk] <= DEDUPE:
                    bad.append({"class": c, "bar": i, "key": str(key), "previous_bar": E[last[kk]]})
                last[kk] = k
        cl["dedupe_10"] = clause(bad, n, unkeyed_classes=sorted(unkeyed))
        # (c) R2 on engine and chart bars
        bad, n = [], 0
        for c in CLASSES:
            seq_e = [1 if k in evs[c] else 0 for k in range(len(E))]
            seq_c = [1 if c in r.classes(i) else 0 for i in range(r.n)]
            for name, seq in (("engine", seq_e), ("chart", seq_c)):
                for j in range(0, max(0, len(seq) - STORM_W + 1)):
                    n += 1
                    if sum(seq[j:j + STORM_W]) >= STORM_K:
                        bad.append({"class": c, "bars": name, "window_start": j})
                        break
        cl["no_4_of_5"] = clause(bad, n)
        # (f) held-back events of classes 9-15 counted, not sent late (where the trigger is derivable)
        bad, n, notes = [], 0, []
        t9, _why = class9_triggers(r)
        trig = {9: t9[0] if t9 else None, 14: None}
        c14 = class14_triggers(r)
        trig[14] = set(c14) if c14 is not None else None
        for c in (10, 11, 12):
            trig[c] = sel_triggers(r, c)
        for c, tg in trig.items():
            if tg is None:
                notes.append(f"class {c}: trigger not derivable")
                continue
            if c not in ctx.enabled and c != 9:
                notes.append(f"class {c}: OFF in this variant")
                continue
            mis, miss, spur = placement(evs[c], tg, held_events(r, c))
            n += len(tg | evs[c])
            bad += [{"class": c, "bar": E[k], "why": "event off its trigger bar (sent late or misplaced)"} for k in mis]
            bad += [{"class": c, "bar": E[k], "why": "trigger without event and not flagged held"} for k in miss]
            bad += [{"class": c, "bar": E[k], "why": "held flag without trigger"} for k in spur]
        cl["late_events"] = clause(bad, n, note="; ".join(notes) or None)
        # class 14 key and trigger detail
        if c14 is None:
            cl["class14_transitions"] = clause([], 0, na="'dqCode' probe field absent")
        else:
            mis, miss, spur = placement(evs[14], set(c14), held_events(r, 14))
            cl["class14_transitions"] = clause([{"bar": E[k], "why": "class 14 without a transition"} for k in mis] +
                                               [{"bar": E[k], "subsystems": c14[k], "why": "transition without class 14 or held flag"}
                                                for k in miss if 14 in ctx.enabled], max(len(c14), len(evs[14]), 1)
                                               if (c14 or evs[14]) else 0,
                                               note="no transition and no class 14 event" if not (c14 or evs[14]) else None)
    # (d) class 8: on default runs 0 class 8 messages; with class 8 on, keyed by the shown (side, key)
    phrases = [p.lower() for p in r.tm.get("class_phrases", {}).get("8", [])]
    msgs8 = [a for a in r.alerts if a.get("type") == "alert" and any(p in str(a.get("message", "")).lower() for p in phrases)]
    if not ctx.class8_on:
        # DEV-71: 0 class 8 messages on default runs; the probe's (gated) class 8 flag counts as one where exported
        flag8 = [{"bar": E[k], "why": "class 8 flag in the alert mask"} for k in sorted(class_events(r, 8))] if have_mask else []
        cl["class8_off_default"] = clause([{"bar": a.get("bar"), "message": str(a.get("message"))[:80]} for a in msgs8]
                                          + flag8, max(len([a for a in r.alerts if a.get("type") == "alert"]), 1))
    elif have_mask and r.title("ann8_key"):
        bad = []
        for k in sorted(class_events(r, 8)):
            i = E[k]
            sk = r.shown_key(i)
            ann = (r.v("ann8_side", i), r.v("ann8_key", i))
            if sk is None or ann[0] != sk[0] or ann[1] != r.v("up_key" if sk[0] == 1 else "dn_key", i):
                bad.append({"bar": i, "announced": ann, "shown": str(sk)})
        cl["class8_key"] = clause(bad, len(class_events(r, 8)) or 0, note="no class 8 event" if not class_events(r, 8) else None)
    # (g) provisional sweep
    if not ctx.provisional_on:
        cl["provisional_opt_in"] = clause([{"bar": a.get("bar"), "message": str(a.get("message"))[:80]} for a in prov],
                                          max(len(r.alerts), 1))
    else:
        bad = [{"bar": a.get("bar"), "message": str(a.get("message"))[:80]} for a in prov
               if not str(a.get("message", "")).startswith(pref)]
        cl["provisional_prefix"] = clause(bad, len(prov), note="no provisional alert on this run" if not prov else None)
    return combine(cl)


def x_dol(r, ctx):
    cl = {}
    miss = r.missing("dol_side", "lead", "tgt_up", "tgt_dn")
    E = r.engine_bars()
    if miss:
        cl["side_hold"] = clause([], 0, na="roles missing: " + ", ".join(miss))
    else:
        lead = [r.v("lead", i) for i in E]
        exp = replay_hold(lead, [r.tgt(1, i) is not None for i in E], [r.tgt(-1, i) is not None for i in E])
        bad = [{"bar": i, "dol_side": r.side(i), "replayed": x} for i, x in zip(E, exp) if r.side(i) != x]
        cl["side_hold"] = clause(bad, len(E))
    cl["drawn_dol"] = end_label_clause(r)
    # class 8 placement (DEV-58 (a)-(c)); read with class 8 on (DEV-71)
    if not ctx.class8_on:
        cl["class8_placement"] = clause([], 0, na="class 8 is OFF on this run (DEV-71: read on V-ALERTS or with class 8 on)")
    elif r.missing("alert_mask", "dol_side", "tgt_up", "tgt_dn"):
        cl["class8_placement"] = clause([], 0, na="alert mask or target roles missing")
    else:
        exp = replay_class8([r.shown_key(i) for i in E])
        ev = class_events(r, 8)
        bad = [{"bar": E[k], "event": k in ev, "expected": x} for k, x in enumerate(exp) if (k in ev) != x]
        cl["class8_placement"] = clause(bad, len(E))
    # class 9
    t9, why = class9_triggers(r)
    if t9 is None or r.missing("alert_mask"):
        cl["class9_placement"] = clause([], 0, na=why or "'alert mask' probe field absent")
        cl["reached_label"] = clause([], 0, na=why or "'alert mask' probe field absent")
    else:
        trig, z4, keys, mode = t9
        ev, held = class_events(r, 9), held_events(r, 9)
        mis, missing_, spur = placement(ev, trig, held)
        bad = [{"bar": E[k], "why": "class 9 on a Z4 crop" if k in z4 else "class 9 off a reached bar"} for k in mis]
        bad += [{"bar": E[k], "why": "reached without class 9 and not flagged held"} for k in missing_]
        bad += [{"bar": E[k], "why": "held flag without a reached bar"} for k in spur]
        per = {}
        for k in sorted(ev):
            K = keys.get(k) or ((r.side(E[k - 1]), r.key(r.side(E[k - 1]), E[k - 1])) if k else None)
            if K in per:
                bad.append({"bar": E[k], "why": "second class 9 for the same target", "first": E[per[K]]})
            per.setdefault(K, k)
        cl["class9_placement"] = clause(bad, len(trig | ev | z4) or len(E), note=mode)
        A = arch_strings()
        e = len(E) - 1
        s = r.side(E[e]) if E else 0
        lab = r.dol_label(s) if s else None
        if not A["reached"]:
            cl["reached_label"] = clause([], 0, na="ARCH 'Reached ✓' anchor not found")
        elif lab is None:
            cl["reached_label"] = clause([], 0, na="no DOL ▲/▼ label at the end")
        else:
            want = any(e - 2 <= k <= e for k in trig)
            has = A["reached"] in lab.get("text", "")
            cl["reached_label"] = clause([] if want == has else [{"end_bar": E[e], "want": want, "label": lab.get("text", "")[:80]}], 1)
    return combine(cl)


def x_chal(r, ctx):
    """X-CHAL (DEV-56; MATH F-30b): a challenger replaces a live incumbent only after leading its side for N_CH
    confirmed engine bars (1 FAST, 2 BALANCED); at once only when the incumbent dies (tgtChgWhy 2-5). Reads the F-30b
    inputs the probe exports per side: the rank-1 candidate's key and prior, and the incumbent's prior (pUp/pDn)."""
    n_ch = {"FAST": 1, "BALANCED": 2}.get(ctx.mode)
    if n_ch is None:
        return verdict(NA, f"mode {ctx.mode!r} unknown")
    need = ("cand_key_up", "cand_key_dn", "cand_p_up", "cand_p_dn", "p_up", "p_dn", "why_up", "why_dn", "up_key", "dn_key")
    miss = r.missing(*need)
    if miss:
        return verdict(NA, "challenger fields not exported (F-30b inputs: rank-1 candidate key and prior per side): "
                           + ", ".join(miss))
    E = r.engine_bars()
    bad, n = [], 0
    for s, sd in ((1, "up"), (-1, "dn")):
        streak, cur = 0, None
        for k in range(1, len(E)):
            p, i = E[k - 1], E[k]
            Tp, Ti = r.v(f"{sd}_key", p) if r.tgt(s, p) is not None else None, \
                r.v(f"{sd}_key", i) if r.tgt(s, i) is not None else None
            c, why = r.v(f"cand_key_{sd}", i), r.v(f"why_{sd}", i)
            if Tp is not None and Ti != Tp and why == 6:          # within-side takeover
                n += 1
                st_t = streak + 1 if cur == c else 1
                if c != Ti or st_t < n_ch:
                    bad.append({"bar": i, "side": s, "led_bars": st_t, "n_ch": n_ch, "challenger": c, "new": Ti})
                streak, cur = 0, None
                continue
            if Ti != Tp:                                          # incumbent died or first target: no wait applies
                streak, cur = 0, None
                continue
            pc, pT = r.v(f"cand_p_{sd}", i), r.v(f"p_{sd}", i)
            if c is not None and Tp is not None and c != Tp and pc is not None and pT is not None and pc > pT + 1e-6:
                streak = streak + 1 if cur == c else 1
                cur = c
                if streak >= n_ch:
                    n += 1
                    bad.append({"bar": i, "side": s, "led_bars": streak, "n_ch": n_ch, "why": "no takeover"})
                    streak, cur = 0, None
            else:
                streak, cur = 0, None
    return combine({"n_ch": clause(bad, n, note=f"mode {ctx.mode}, N_CH = {n_ch}")})


def vp_h3(r, ctx):
    A = arch_strings()
    cl = {}
    S = r.strings()
    for key, label in (("tested_old", "replaced tested sentence"), ("ds_old", "R-106 Draw Score sentence")):
        if not A[key]:
            cl[f"absent:{key}"] = clause([], 0, na="ARCH anchor not found")
        else:
            bad = [{"where": w} for w, t in S if A[key] in t]
            cl[f"absent:{key}"] = clause(bad, len(S), note=None if S else "no rendered strings")
    msgs = [a for a in r.alerts if isinstance(a.get("message"), str)]
    if not A["not_signal_line"]:
        cl["alerts_not_a_trade_signal"] = clause([], 0, na="ARCH R-108 anchor not found")
    else:
        bad = [{"bar": a.get("bar"), "message": a["message"][:80]} for a in msgs if A["not_signal_line"] not in a["message"]]
        cl["alerts_not_a_trade_signal"] = clause(bad, len(msgs), note=None if msgs else "no alerts on this run")
    E = r.engine_bars()
    e = E[-1] if E else None
    s = r.side(e) if e is not None and r.title("dol_side") else 0
    lab = r.dol_label(s) if s else None
    if lab is None:
        cl["label_last_line"] = clause([], 0, na="no DOL ▲/▼ label at the end")
    else:
        txt = str(lab.get("text", ""))
        if len(txt) == 80 and r.res.get("implementation") != "python":
            cl["label_last_line"] = clause([], 0, na="label text truncated at 80 characters by the runner")
        else:
            cl["label_last_line"] = clause([] if txt.split("\n")[-1].strip() == A["not_signal_line"] else
                                           [{"label": txt[-80:]}], 1)
    g = r.grey_label()
    if g is not None and A["not_signal_line"]:
        cl["grey_label_no_line"] = clause([{"label": g.get("text")}] if A["not_signal_line"] in g.get("text", "") else [], 1)
    tip = lab.get("tooltip") if lab else None
    if lab is None or not isinstance(tip, str):
        cl["tooltip"] = clause([], 0, na="no DOL label tooltip captured (run_stress.mjs keeps no tooltip)" if lab else
                               "no DOL ▲/▼ label at the end")
    else:
        bad = []
        for k in ("tested", "not_signal_tooltip", "r94"):
            if not A[k]:
                bad.append({"missing_arch_anchor": k})
            elif A[k] not in tip:
                bad.append({"want": A[k][:60]})
        ds = r.v("ds_up" if s == 1 else "ds_dn", e)
        if A["ds_sentence"]:
            if ds is None:
                first = words_regex(A["ds_sentence"].split(". ")[0])   # "Draw Score <n>: ... last 500 bars"
                if re.search(first, tip):
                    bad.append({"why": "Draw Score sentence while DS warms up"})
                if A["ds_warm"] and A["ds_warm"] not in lab.get("text", ""):
                    bad.append({"want_label": A["ds_warm"]})
            else:
                want = A["ds_sentence"].replace("<n>", str(int(round(ds))))
                if want not in tip:
                    bad.append({"want": want[:60]})
        cl["tooltip"] = clause(bad, 1)
    # (d) alert suffix
    if r.missing("dq"):
        cl["alert_suffix"] = clause([], 0, na="'dqCode' probe field absent")
    else:
        W = A["dq_words"]
        C = r.tm["dq_codes"]
        rank = {C["BLOCKED"]: 13, C["WARMING"]: 12, C["DEGRADED"]: 11, C["OK"]: 10}
        slot_words = {(2, C["BLOCKED"]): W["chart type"], (1, C["WARMING"]): W["volatility"],
                      (3, C["DEGRADED"]): W["events"],
                      (4, C["DEGRADED"]): [w for w in W["volume"] if "unavailable" in w],
                      (4, C["WARMING"]): [w for w in W["volume"] if "warming" in w]}
        bad, n, unk = [], 0, 0
        pref = str(r.tm.get("provisional_prefix", "PROVISIONAL"))
        for a in r.alerts:
            if a.get("type") != "alert" or not isinstance(a.get("message"), str):
                continue
            if a["message"].startswith(pref):         # R-138: the provisional sweep carries no data-quality suffix
                continue
            i = a.get("bar")
            code = r.v("dq", i) if isinstance(i, int) else None
            if W["feed"] and any(f.split(" ·")[0] in a["message"] for f in W["feed"]):
                bad.append({"bar": i, "why": "feed words in a message"})
            if code is None:
                continue
            st = [dq_slot(code, j) for j in range(5)]
            top = max(rank[x] for x in st)
            if top == 10:
                continue
            js = [j for j in range(5) if rank[st[j]] == top]
            j = max(js) if top == 11 else min(js)
            ws = slot_words.get((j, st[j]))
            if not ws:
                unk += 1
                continue
            for line in a["message"].split("\n"):    # R-123: every line of the bundle ends with the worst words
                n += 1
                if not any(re.search(words_regex(w) + r"\s*$", line) for w in ws):
                    bad.append({"bar": i, "worst": r.tm["dq_slots"][j], "line_end": line[-60:]})
        cl["alert_suffix"] = clause(bad, n, unknown_state_words=unk,
                                    note=None if n else "no bundled alert on a bar with a non-OK subsystem")
    return combine(cl)


def vp_r6(r, ctx):
    cl = {}
    E = r.engine_bars()
    if r.missing("alert_mask"):
        return verdict(NA, "'alert mask' probe field absent")
    if 8 in ctx.enabled and ctx.class8_on and not r.missing("dol_side", "tgt_up", "tgt_dn"):
        exp = replay_class8([r.shown_key(i) for i in E])
        ev = class_events(r, 8)
        cl["class8"] = clause([{"bar": E[k], "event": k in ev, "expected": x} for k, x in enumerate(exp) if (k in ev) != x], len(E))
    else:
        cl["class8"] = clause([], 0, na="class 8 OFF on this run (DEV-71)" if not ctx.class8_on else "DOL side/target roles missing")
    t9, why = class9_triggers(r)
    if t9 is None:
        cl["class9"] = clause([], 0, na=why)
    else:
        trig, z4, keys, mode = t9
        mis, missing_, spur = placement(class_events(r, 9), trig, held_events(r, 9))
        cl["class9"] = clause([{"bar": E[k], "why": "misplaced"} for k in mis] +
                              [{"bar": E[k], "why": "missing, not flagged held"} for k in missing_] +
                              [{"bar": E[k], "why": "held without trigger"} for k in spur], len(E), note=mode)
    for c in (10, 11, 12):
        tg = sel_triggers(r, c)
        if c not in ctx.enabled:
            cl[f"class{c}"] = clause([], 0, na=f"class {c} OFF in this variant")
        elif tg is None:
            cl[f"class{c}"] = clause([], 0, na="selected-event destination fields not exported")
        else:
            mis, missing_, spur = placement(class_events(r, c), tg, held_events(r, c))
            cl[f"class{c}"] = clause([{"bar": E[k], "why": "misplaced"} for k in mis] +
                                     [{"bar": E[k], "why": "missing, not flagged held"} for k in missing_] +
                                     [{"bar": E[k], "why": "held without trigger"} for k in spur], len(E))
    return combine(cl)


def x_par(r, ctx):
    if not (os.path.isfile(os.path.join(PARITY_DIR, "__init__.py")) or os.path.isfile(PARITY_DIR + ".py")):
        return verdict(NOTBUILT, "apex/APEX_TESTS/phase6/parity is not built")
    try:
        p = os.path.join(PARITY_DIR, "__init__.py") if os.path.isdir(PARITY_DIR) else PARITY_DIR + ".py"
        spec = importlib.util.spec_from_file_location("apex_phase6_parity", p, submodule_search_locations=
                                                      [PARITY_DIR] if os.path.isdir(PARITY_DIR) else None)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as ex:  # noqa: BLE001
        return verdict(NOTBUILT, f"parity module not importable: {type(ex).__name__}: {ex}")
    fn = next((getattr(mod, n) for n in ("x_par", "check_pair", "compare") if callable(getattr(mod, n, None))), None)
    if fn is None:
        return verdict(NOTBUILT, "parity module has no x_par/check_pair/compare entry point")
    o = ctx.lookup("pair", r.id)
    if o is None:
        return verdict(NOTRUN, "needs the other SUT's result (--pair-tag)")
    out = fn(r.res, o.res)
    return out if isinstance(out, dict) and "status" in out else verdict(NA, f"parity returned {type(out).__name__}")


SCENARIO_ASSERTIONS = [
    ("X-PAR", x_par), ("X-BAND", x_band), ("X-ARRIVE", x_arrive), ("X-EVT", x_evt), ("X-MERGE", x_merge),
    ("X-LIFE", x_life), ("X-LEARN", x_learn), ("X-VOLINV", x_volinv), ("X-K4", x_k4), ("X-WARM", x_warm),
    ("X-GAP", x_gap), ("X-HTFQ", x_htfq), ("X-DST", x_dst), ("X-PATH", x_path), ("X-WHY", x_why),
    ("X-CAPS", x_caps), ("X-ALERT", x_alert), ("X-DOL", x_dol), ("X-CHAL", x_chal),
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
    k = tuple(r.v(p + x, i) for x in ("kind", "formT") if r.title(p + x))
    return k or ("d", round(r.v("dist_up" if s == 1 else "dist_dn", i) or 0, 6))


def trio_compare(runs, exact):
    ids = sorted(runs)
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
    cl = {}
    trio = {s["id"]: results[s["id"]] for s in man.get("scenarios", []) if s.get("group") == "trio" and s["id"] in results}
    if len(trio) < 2:
        cl["tick_trio"] = clause([], 0, na="trio results (S33-S35) missing")
    else:
        pairs, bad = trio_compare(trio, False)
        cl["tick_trio"] = clause(bad, len(pairs), pairs=pairs)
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
            pairs, bad = trio_compare(ex, True)
            cl["exact_trio"] = clause(bad, len(pairs), pairs=pairs, note="every difference listed in pairs[].first_differences "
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
    return NOTRUN if NOTRUN in sts else NA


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
        for sid, chk in summ.get("results", {}).items():
            if scen and sid_short(sid) not in scen:
                continue
            st = (chk.get(name) or {}).get("status", NOTRUN)
            sts.append({"n/a": NA, "info": PASS}.get(st, st))
        note = f"{name}" + (f" (sub-clause {m.group(2)} read from the main check)" if m.group(2) else "")
        return _agg(sts), note
    if cid in RUNLEVEL:
        v = (runlevel.get(tag) or {}).get(cid)
        return (v or {}).get("status", NOTRUN), "run-level"
    base = cid.split(" ")[0]
    vt = verdicts.get(tag)
    if vt is None or not any(base in v for v in vt.values()):
        return NOTRUN, "external check (verdict from another tool)" if not base.startswith(("X-", "VP-H", "VP-R6")) \
            else f"no check_apex verdicts for tag {tag}"
    sts = [v[base]["status"] for sid, v in vt.items() if base in v and (not scen or sid_short(sid) in scen)]
    return _agg(sts), ""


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
