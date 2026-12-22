#!/usr/bin/env python3
"""p6_reports.py: the VALIDATION_PLAN §7 outputs REDTEAM_60.md and FAILURES.md.

REDTEAM_60.md: one row for each of the 60 red-team tests with the verdict of each SUT, read from check_apex.py's JSON.
A test with no verdict reads NOT RUN with the reason; tests 57 and 60 are NOT RUN by design.

FAILURES.md (§4.9): one entry for each FAIL of the run. The runner writes only the region between its two markers.
Text outside the markers is never changed: that is where the triage of each failure goes, under a heading with the
test id and with the four §4.9 fields the runner cannot know:

    ### <test id>
    - Root cause: SUT-P defect | SUT-R defect | PineTS divergence R-<n> | architecture ambiguity, then the detail
    - Fix: ...
    - Re-run: ...
    - Remaining limitation: ...

A failure without a complete entry is listed as "triage open", and S7-OUTPUTS is then not PASS.
"""
import json
import os
import re

BEGIN = "<!-- p6_run: generated region, begin (rewritten by every full run) -->"
END = "<!-- p6_run: generated region, end -->"
FIELDS = ("Root cause", "Fix", "Re-run", "Remaining limitation")
CLASSES = re.compile(r"^(SUT-P defect|SUT-R defect|PineTS divergence R-(?:[1-9]|1[0-3])\b|architecture ambiguity)", re.I)
SUTS = (("SUT-P", "apex"), ("SUT-R", "apex_py"))


def _md(s, n=400):
    s = str(s if s is not None else "").replace("|", "\\|").replace("\n", " ").replace("<!--", "<! --")
    return s if len(s) <= n else s[:n - 3] + "..."


def _load(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def strip_generated(text):
    """The human part of a FAILURES.md: everything outside the generated region."""
    out, keep = [], True
    for ln in text.splitlines():
        if ln.strip() == BEGIN:
            keep = False
        elif ln.strip() == END:
            keep = True
        elif keep:
            out.append(ln)
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------------- red team
def redteam_rows(map_path, json_by_sut):
    """[{test, name, plan, SUT-P: (result, why), SUT-R: (...)}] for tests 1-60; a missing verdict is NOT RUN."""
    m = (_load(map_path) or {}).get("tests") or {}
    got = {}
    for sut, p in json_by_sut.items():
        d = _load(p) if p else None
        got[sut] = {int(r["test"]): r for r in (d or {}).get("redteam") or [] if str(r.get("test", "")).isdigit()} if d else None
    rows = []
    for n in range(1, 61):
        spec = m.get(str(n)) or {}
        row = {"test": n, "name": spec.get("name") or "(name not found in redteam_map.json)", "plan": spec.get("status") or "", "scenarios": spec.get("scenarios") or []}
        for sut in json_by_sut:
            if got[sut] is None:
                row[sut] = ("NOT RUN", "no check_apex result for this SUT")
                continue
            r = got[sut].get(n)
            if r is None:
                row[sut] = ("NOT RUN", spec.get("why_not_run") or "no verdict reported")
                continue
            st = r.get("result")
            st = st if st in ("PASS", "FAIL", "INCOMPLETE", "NOT RUN") else "NOT RUN"
            odd = [f"{c.get('id')}{'' if c.get('variant') in (None, 'default') else '@' + str(c.get('variant'))} {c.get('status')}"
                   for c in r.get("checks") or [] if c.get("status") != "PASS"]
            why = r.get("reason") or spec.get("why_not_run") or "; ".join(odd)
            if st != "PASS" and r.get("external"):
                why = "; ".join([x for x in (why,) if x] + ["external: " + ", ".join(map(str, r["external"]))])
            if spec.get("evaluate") is False:
                st = "NOT RUN"                       # tests 57 and 60: no offline harness can run them
            row[sut] = (st, why)
        rows.append(row)
    return rows


def write_redteam(path, rows, header, label=None):
    tally = {s: {} for s, _ in SUTS}
    for r in rows:
        for s, _ in SUTS:
            tally[s][r[s][0]] = tally[s].get(r[s][0], 0) + 1
    L = ["# Red-team tests 1 to 60", ""]
    if label:
        L += [f"> **{label}.** These rows are plumbing. They are not a result.", ""]
    L += [f"Run `{header.get('runid')}`, build sha256 `{(header.get('pine') or {}).get('sha256')}`, started {header.get('started_utc') or 'at an unknown time'}.",
          "SUT-P is the shipped Pine file under PineTS. SUT-R is the Python twin. Only PASS is a pass; INCOMPLETE and NOT RUN are not.", "",
          "| SUT | " + " | ".join(("PASS", "FAIL", "INCOMPLETE", "NOT RUN")) + " |", "|---|---|---|---|---|"]
    for s, _ in SUTS:
        L.append(f"| {s} | " + " | ".join(str(tally[s].get(k, 0)) for k in ("PASS", "FAIL", "INCOMPLETE", "NOT RUN")) + " |")
    L += ["", "| # | Test | Scenarios | SUT-P | SUT-R | What is not passed |", "|---|---|---|---|---|---|"]
    for r in rows:
        why = "; ".join(f"{s}: {r[s][1]}" for s, _ in SUTS if r[s][0] != "PASS" and r[s][1])
        L.append(f"| {r['test']} | {_md(r['name'])} | {_md(', '.join(r['scenarios']) or '-')} | **{r['SUT-P'][0]}** | **{r['SUT-R'][0]}** | {_md(why)} |")
    _write(path, "\n".join(L) + "\n")
    return tally


# ----------------------------------------------------------------------------------------------------------- failures
def triage(text):
    """{test id: {field: value}} from the human part of FAILURES.md."""
    out, cur = {}, None
    for ln in strip_generated(text).splitlines():
        m = re.match(r"^#{2,4}\s+`?([^`]+?)`?\s*$", ln)
        if m:
            cur = out.setdefault(m.group(1), {})
            continue
        m = re.match(r"^\s*[-*]\s*\**(" + "|".join(FIELDS) + r")\**\s*:\**\s*(.*)$", ln)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2).strip()
    return out


def triage_gaps(entry):
    """What is still open in one triage entry (an empty list = complete)."""
    if not entry:
        return ["no entry"]
    bad = [f for f in FIELDS if not entry.get(f) or entry[f].strip(". ").lower() in ("", "tbd", "todo", "open")]
    if "Root cause" not in bad and not CLASSES.match(entry["Root cause"]):
        bad.append("Root cause class (§4.9)")
    return bad


def failure_entries(results, rt_rows=()):
    """One entry per FAIL. A row read by several families stays one entry."""
    out = []
    for r in sorted(results.values(), key=lambda r: (r.get("stage") if isinstance(r.get("stage"), int) else 9, r["id"])):
        if r.get("status") != "FAIL" or str(r["id"]).startswith("S7-OUTPUTS/"):
            continue
        det = r.get("details") or {}
        where = det.get("fail") or det.get("diff") or det.get("failed") or det.get("failures") or []
        out.append({"id": r["id"], "families": r.get("families") or [], "reason": r.get("reason"), "where": [str(x) for x in list(where)[:20]],
                    "cmd": r.get("cmd"), "evidence": (r.get("evidence") or [])[:4], "log": r.get("log")})
    for row in rt_rows:
        for s, _ in SUTS:
            if row[s][0] == "FAIL":
                out.append({"id": f"redteam/{row['test']}/{s}", "families": ["RT60"], "reason": f"test {row['test']} {row['name']}: {row[s][1]}",
                            "where": row["scenarios"], "cmd": None, "evidence": [], "log": None})
    return out


def write_failures(path, entries, header, other=(), label=None, previous=""):
    """Write the generated region, keep every other line of the file. Returns {id: open triage fields}."""
    tri = triage(previous)
    gaps = {e["id"]: triage_gaps(tri.get(e["id"])) for e in entries}
    G = [BEGIN, ""]
    if label:
        G += [f"> **{label}.** Plumbing only. Nothing below is a result.", ""]
    G += [f"Run `{header.get('runid')}`, build sha256 `{(header.get('pine') or {}).get('sha256')}`.",
          f"{len(entries)} failure(s); {sum(bool(g) for g in gaps.values())} with open triage. Errors and NOT RUN rows are not failures; they are listed at the end and are not passes.", ""]
    for e in entries:
        t = tri.get(e["id"]) or {}
        G += [f"**{e['id']}** ({', '.join(e['families'])})", "",
              f"- Observed: {_md(e['reason'], 1200)}",
              f"- Scenario, bar and both SUTs' values: {_md('; '.join(e['where']), 1500) if e['where'] else 'see the evidence files'}",
              f"- Expected: the pass rule of the family in VALIDATION_PLAN.md",
              f"- Evidence: {', '.join(f'`{x}`' for x in e['evidence']) or (('`' + e['log'] + '`') if e['log'] else 'the check_apex JSON of the run')}",
              f"- Command: {('`' + _md(e['cmd'], 1500) + '`') if e['cmd'] else 'derived from other rows'}"]
        G += [f"- {f}: {_md(t.get(f), 1200) if t.get(f) else 'open'}" for f in FIELDS]
        G += [f"- Triage: {'complete' if not gaps[e['id']] else 'open (' + ', '.join(gaps[e['id']]) + ')'}", ""]
    if not entries:
        G += ["No failure in this run.", ""]
    if other:
        G += ["Rows without a verdict:", "", "| Row | Status | Reason |", "|---|---|---|"]
        G += [f"| {_md(r['id'])} | {r['status']} | {_md(r.get('reason'))} |" for r in other] + [""]
    G.append(END)
    body = "\n".join(G)
    if BEGIN in previous and END in previous:
        head, _, rest = previous.partition(BEGIN)
        text = head + body + rest.partition(END)[2]
    elif previous.strip():
        text = previous.rstrip("\n") + "\n\n" + body + "\n"
    else:
        text = ("# Failures\n\nVALIDATION_PLAN §4.9. The marked region is written by `runner/p6_run.py`. Write the triage of each failure "
                "below it, under a `### <test id>` heading, with the lines `- Root cause:`, `- Fix:`, `- Re-run:` and `- Remaining limitation:`.\n\n"
                + body + "\n\n## Triage\n")
    _write(path, text)
    return {k: g for k, g in gaps.items() if g}


def _write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)
