#!/usr/bin/env python3
"""PE1: Pine v6 budget arithmetic and a read-only inventory of the committed build file.

Written for agents/09_PINE_SCRIPT_ENGINEERING.md (Agent 9, Pine Script Architect).

Part A recomputes the budget arithmetic that 09 cites, from the numbers in the cited sources
(docs mirror limitations.md, ARCH section 13.5/16, atlas 18 F7/F13/F19/F20, STEP_LOG S11). It checks
the arithmetic only; it does not re-measure the sources.

Part B reads apex/APEX_ULTIMATE.pine AT A COMMITTED REVISION through `git show <rev>:<path>`
(never the working tree, which a separate build workflow edits) and counts constructs that the
Pine engineering rules govern. It masks comments and string contents first. It is an inventory,
not a lint: the binding checks are validate.cjs (APX1-APX7), lint_apex.sh (L-*) and
reality_apex.mjs (RC-*), run by step_gate.sh. Counts are of source call SITES, not of runtime
unique calls or plot counts.

Usage:
  python3 pe1_pine_budget_check.py [--rev HEAD] [--repo /home/user/m]
Exit 0 always (report only), 2 on a usage or git error.
"""
import argparse
import hashlib
import math
import re
import subprocess
import sys

PINE_PATH = "apex/APEX_ULTIMATE.pine"


def part_a():
    out = []
    p = out.append
    p("PART A · budget arithmetic (inputs are the cited source numbers)")

    # A1 requests: ARCH section 16.1 table R1-R8 (elements per call)
    elems = {"R1": 12 + 5 + 1, "R2": 12 + 1, "R3": 12 + 1, "R4": 3, "R5": 3, "R6": 3, "R7": 3, "R8": 4}
    tot = sum(elems.values())
    p(f"A1 requests: calls {len(elems)} of 40 (64 on the top plan) -> headroom {40 - len(elems)} ({64 - len(elems)}); "
      f"tuple elements {' + '.join(str(v) for v in elems.values())} = {tot} of 127 -> headroom {127 - tot}")
    p(f"   with R-29's scalar fallback for R7 (3 calls instead of 1): {len(elems) + 2} calls of 40")

    # A2 plots: ARCH section 16.2 and section 13.6/14; STEP_LOG S11 item 17 (RC-PLOT measured 48/64, 31/31 transient)
    dw, ac = 18, 15
    p(f"A2 plots (ARCH design): {dw} data-window + {ac} alertcondition = {dw + ac} of 64 -> transient budget {64 - dw - ac}")
    p("   S11 build (STEP_LOG S11 item 17, RC-PLOT): 48 of 64, transient 31 of 31 -> headroom 16, transient headroom 0")
    # R-106 reading (L4, written before the ruling): the rows that exist only for markers / scenarios / trade risk
    dw_removed_sure = [1, 2, 11, 12]      # state, marker event, stop price, CRR'
    dw_removed_maybe = [17]               # reason code N (marker eligibility)
    ac_removed = list(range(1, 8))        # classes 1-7: qualified BUY/SELL and the scenario classes
    lo = len(dw_removed_sure) + len(ac_removed)
    hi = lo + len(dw_removed_maybe)
    p(f"   R-106 reading (L4): data-window rows {dw_removed_sure} (+{dw_removed_maybe} if the reason code goes) and "
      f"alert classes {ac_removed[0]}-{ac_removed[-1]} -> frees {lo}-{hi} counts; design total {dw + ac - hi}-{dw + ac - lo} of 64")
    # ARCH section 20.2 R-106 item 10 and section 13.6/16.2 as amended: rows 1, 2, 11, 12, 17 removed, one row added
    dw106 = dw - len(dw_removed_sure) - len(dw_removed_maybe) + 1   # + "DOL side -1/0/+1"
    ac106 = ac - len(ac_removed)                                    # classes 8-15
    p(f"   ARCH R-106 (item 10): {dw} - 5 + 1 = {dw106} data-window + {ac} - 7 = {ac106} alertcondition = "
      f"{dw106 + ac106} of 64 (ARCH: 22) -> transient cap {64 - dw106 - ac106} (ARCH: 42)")

    # A3 drawings: ARCH section 16.3 worst-case rows
    lines = {"outcome traces": 50, "leading targets clean": 2, "leading targets detailed": 4, "invalidation": 1,
             "classic": 6, "iFVG": 10, "session/HTF": 14, "candidate pool": 40}
    labels = {"markers": 50, "outcome tags": 50, "path end": 1, "status": 1, "leading clean": 2, "leading detailed": 4,
              "invalidation": 1, "classic": 1, "ghosts": 12, "session/HTF": 14, "structure": 20}
    boxes = {"classic": 1, "iFVG": 10, "FVG": 10, "OB": 6, "ghosts": 12}
    L, B, Lb = sum(lines.values()), sum(boxes.values()), sum(labels.values())
    p(f"A3 drawings worst case (ARCH 16.3 rows): lines {L} (ARCH: ~127), boxes {B} (~39), labels {Lb} (~156); "
      f"script cap 400 = 80% of the declared 500")
    l2 = L - lines["outcome traces"] - lines["invalidation"]
    lb2 = Lb - labels["markers"] - labels["outcome tags"] - labels["invalidation"]
    p(f"   without the R-106 rows (markers, outcome tags/traces, invalidation): lines {l2}, labels {lb2}, boxes {B}")
    lb3 = lb2 - labels["status"]
    b3 = B + 2   # ARCH R-106: the DOL target and the other-side target may each be 1 box (zone)
    p(f"   ARCH R-106 (16.3 as amended; also removes the status line, adds 2 target boxes): lines {l2}, boxes {b3}, "
      f"labels {lb3}, polylines 2 (ARCH: ~76 / 41 / 54 / 2)")

    # A4 coordinates: ARCH 13.5; atlas 18 F7/F16; limitations.md
    hmax, margin, shift = 120, 20, 10
    p(f"A4 future x: x0 + H + {margin} <= x0 + {hmax + margin}; with the collision shift <= x0 + {hmax + margin + shift} "
      f"(< 500 documented future limit: {hmax + margin + shift < 500})")
    p(f"   past clamp bar_index - 4999 stays inside a 5,000-bar time buffer and the 10,000-bar xloc.bar_index limit")
    cme_month_1m = 23 * 60 * 21
    p(f"   1m chart: 24/7 week = {7 * 1440:,} bars; a CME month of 1m bars ~ 23 h x 60 x 21 days = {cme_month_1m:,} bars "
      f"(ARCH: ~30,000) -> both exceed 5,000 without the clamp")

    # A5 atlas 18 F7 / F12 / F20 platform arithmetic
    p(f"A5 restart demo: 162,560 / 20,320 = {162560 / 20320:.2f}x executions per bar; "
      f"merge demo: (228.3 - 340.8) / 340.8 = {(228.3 - 340.8) / 340.8 * 100:.1f}%")
    p(f"   ops estimate: 7,000 ops/bar x 40,000 bars = {7000 * 40000:.1e} (ARCH 16.4: ~3e8)")
    p(f"   after R-106 (ARCH 16.4 as amended, ~5.7k average): 5,700 x 40,000 = {5700 * 40000:.2e}")

    # A6 decayed learner (atlas 18 F19 R10): W = 1/(1-l), n_K = (1+l)/(1-l), residual l^n
    p("A6 decayed sums: lambda | W | Kish n_K | n for 5% residual | n for 1%")
    for lam in (0.99, 0.995, 0.999):
        W = 1 / (1 - lam)
        nk = (1 + lam) / (1 - lam)
        n5 = math.ceil(math.log(0.05) / math.log(lam))
        n1 = math.ceil(math.log(0.01) / math.log(lam))
        p(f"   {lam:<6} | {W:7.0f} | {nk:7.0f} | {n5:6d} | {n1:6d}")
    p(f"   lambda=0.99 after 300 events: residual {0.99 ** 300:.3f}")

    # A7 lower-timeframe sizing (atlas 18 F13 R10): k = floor(cap / 2 / window), intrabar = 60 / k minutes on 1H
    p("A7 LTF sizing on a 1H chart, k = floor(cap / 2 / window):")
    for cap, plan in ((100_000, "non-professional"), (125_000, "Expert"), (200_000, "Ultimate")):
        for win in (5_000, 10_000):
            k = cap // 2 // win
            p(f"   cap {cap:>7,} ({plan:<16}) window {win:>6,}: k <= {k:2d} -> intrabar >= {60 / k:.0f} min")
    p("   without calc_bars_count (atlas reading, unverified): ~5,000 / 60 = "
      f"{5000 / 60:.0f} chart bars of 1m intrabars on a 1H chart")
    return out


def mask(line):
    """Remove a // comment and blank out string contents (keeps quotes and length)."""
    res, i, q = [], 0, None
    while i < len(line):
        c = line[i]
        if q:
            if c == "\\" and i + 1 < len(line):
                res.append("  ")
                i += 2
                continue
            if c == q:
                q = None
                res.append(c)
            else:
                res.append(" ")
        else:
            if c in "\"'":
                q = c
                res.append(c)
            elif c == "/" and line[i:i + 2] == "//":
                break
            else:
                res.append(c)
        i += 1
    return "".join(res)


def call_text(code_lines, li, col):
    """Return the balanced-parenthesis call text starting at code_lines[li][col] (spans lines)."""
    depth, buf = 0, []
    for j in range(li, min(li + 40, len(code_lines))):
        s = code_lines[j][col:] if j == li else code_lines[j]
        for ch in s:
            buf.append(ch)
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return "".join(buf)
        buf.append(" ")
    return "".join(buf)


def part_b(repo, rev):
    out = []
    p = out.append
    try:
        sha = subprocess.run(["git", "-C", repo, "rev-parse", "--short", rev], check=True, capture_output=True,
                             text=True).stdout.strip()
        raw = subprocess.run(["git", "-C", repo, "show", f"{rev}:{PINE_PATH}"], check=True, capture_output=True).stdout
    except subprocess.CalledProcessError as e:
        print(f"git error: {e.stderr}", file=sys.stderr)
        sys.exit(2)
    text = raw.decode("utf-8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    code = [mask(l) for l in lines]
    p(f"PART B · inventory of {PINE_PATH} at {rev} ({sha}); sha256 {hashlib.sha256(raw).hexdigest()}")
    nonblank = sum(1 for c in code if c.strip())
    p(f"B1 lines {len(lines):,}; lines with code after masking comments {nonblank:,} (ARCH 16.5 estimate: 3,600-4,000 lines)")

    # B2 indicator() declaration
    for i, c in enumerate(code):
        m = re.match(r"\s*indicator\s*\(", c)
        if m:
            t = re.sub(r"\s+", " ", call_text(code, i, c.index("indicator")))
            args = [a for a in ("max_bars_back", "max_lines_count", "max_boxes_count", "max_labels_count",
                                "max_polylines_count", "calc_bars_count", "dynamic_requests", "behind_chart",
                                "overlay") if a in t]
            vals = {a: re.search(a + r"\s*=\s*([^,)]+)", t).group(1).strip() for a in args}
            p(f"B2 indicator() at line {i + 1}: {vals}")
            break

    # B3 request sites
    sites = []
    for i, c in enumerate(code):
        for m in re.finditer(r"request\.(security_lower_tf|security|[a-z_]+)\s*\(", c):
            t = re.sub(r"\s+", " ", call_text(code, i, m.start()))
            la = "lookahead_on" if "lookahead_on" in t else ("lookahead_off" if "lookahead_off" in t else "no lookahead arg")
            sites.append((i + 1, m.group(1), la, "calc_bars_count" in t))
    kinds = {}
    for s in sites:
        kinds[s[1]] = kinds.get(s[1], 0) + 1
    p(f"B3 request.* call sites in code: {len(sites)} {kinds}")
    for ln, kind, la, cbc in sites:
        p(f"   line {ln}: request.{kind} · {la}{' · calc_bars_count' if cbc else ''}")

    # B4 constructs ARCH section 15 rules 4 and 9 forbid in decision logic (counted anywhere in code)
    pats = {
        "varip": r"\bvarip\b", "barstate.isrealtime": r"barstate\.isrealtime", "barstate.isnew": r"barstate\.isnew",
        "barstate.ishistory": r"barstate\.ishistory", "timenow": r"\btimenow\b", "time_tradingday": r"\btime_tradingday\b",
        "session.isfirstbar/islastbar": r"session\.is(first|last)bar", "last_bar_index": r"\blast_bar_index\b",
        "calc_bars_count": r"\bcalc_bars_count\b", "timeframe.change(": r"timeframe\.change\s*\(",
        "lookahead_off": r"lookahead_off", "max_bars_back(": r"(?<![\w.])max_bars_back\s*\(",
        "barstate.isconfirmed": r"barstate\.isconfirmed", "barstate.islast": r"barstate\.islast\b",
        "barstate.islastconfirmedhistory": r"barstate\.islastconfirmedhistory",
    }
    p("B4 construct counts in code (comments and strings masked):")
    for k, pat in pats.items():
        hits = [i + 1 for i, c in enumerate(code) if re.search(pat, c)]
        show = f" lines {hits[:8]}{' ...' if len(hits) > 8 else ''}" if 0 < len(hits) <= 40 else ""
        p(f"   {k:<32} {len(hits):4d}{show}")

    # B5 outputs and drawings (sites, not plot counts; RC-PLOT computes plot counts)
    fams = ["plot", "plotshape", "plotchar", "plotarrow", "plotbar", "plotcandle", "bgcolor", "barcolor", "fill",
            "hline", "alertcondition", "alert"]
    cnt = {f: sum(len(re.findall(r"(?<![\w.])" + f + r"\s*\(", c)) for c in code) for f in fams}
    p(f"B5 output call sites: {cnt}")
    news = {t: sum(len(re.findall(r"(?<![\w])" + t + r"\.new\s*\(", c)) for c in code)
            for t in ("line", "box", "label", "polyline", "table", "linefill")}
    p(f"   drawing *.new sites: {news}")
    parity = sum(1 for c, l in zip(code, lines) if re.search(r"(?<![\w.])plot\s*\(", c) and '"PARITY' in l)
    p(f"   plot() sites whose title starts with PARITY (transient): {parity}")
    loops = {k: sum(len(re.findall(pat, c)) for c in code) for k, pat in
             (("for", r"(?<![\w.])for\s"), ("while", r"(?<![\w.])while\s"))}
    p(f"   loops: {loops}")
    fns = sum(1 for c in code if re.match(r"^[A-Za-z_][\w.]*\s*\([^()]*(\([^()]*\)[^()]*)*\)\s*=>", c))
    p(f"   top-level function definitions (single-line header heuristic): {fns}")

    # B6 inputs: call sites and how many name a display argument (atlas 18 F21; ARCH 17.5 hygiene)
    inp = []
    for i, c in enumerate(code):
        for m in re.finditer(r"(?<![\w.])input(\.[a-z_]+)?\s*\(", c):
            t = call_text(code, i, m.start())
            inp.append((m.group(1) or "", "display" in t, "active" in t))
    kinds = {}
    for k, _, _ in inp:
        kinds[k or "input()"] = kinds.get(k or "input()", 0) + 1
    p(f"B6 input call sites: {len(inp)}; with a display argument {sum(1 for _, d, _ in inp if d)}; "
      f"with an active argument {sum(1 for _, _, a in inp if a)}; by kind {kinds}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--repo", default="/home/user/m")
    a = ap.parse_args()
    for line in part_a() + [""] + part_b(a.repo, a.rev):
        print(line)


if __name__ == "__main__":
    main()
