#!/usr/bin/env python3
"""RA1 (agent 10, independent audit): integrity of the Phase 6 pre-registration.

Question: is the frozen VALIDATION_PLAN text still intact in the current file, and how many of the
appended deviations were written after a result of the same test family had been seen?

What it does (read-only; git and the working tree only, no market data):
  1. Reads the frozen hash and the commit named in apex/APEX_TESTS/phase6/prereg.sha256.
  2. Extracts VALIDATION_PLAN.md at that commit with `git show` and checks its SHA-256 against the record.
  3. Compares the frozen text with the current file: byte prefix, else the first differing line, and the
     changed lines above the "## Deviations" heading (difflib on the part above the appendix).
  4. Parses every "### DEV-n" entry of the current file: title, the section(s) it amends, and its
     "Results seen" line, classified as yes / no / other.
  5. Lists the deviations that amend the start-point pre-registration P6-S1 (VALIDATION_PLAN §3.4).

Run from the repository root:
  python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ra1_prereg_integrity.py
Output: printed; the committed copy is ra1_prereg_integrity.out.txt next to this file.
"""
import difflib
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
PLAN = "apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md"
REC = ROOT / "apex/APEX_TESTS/phase6/prereg.sha256"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    rec = REC.read_text().splitlines()
    rec_hash = rec[0].split()[0]
    meta = dict(l.split(": ", 1) for l in rec[1:] if ": " in l)
    commit = meta.get("commit_before_freeze", "").strip()
    print(f"record: hash {rec_hash[:12]}… frozen_utc {meta.get('frozen_utc')} commit {commit[:9]}")

    frozen = subprocess.check_output(["git", "show", f"{commit}:{PLAN}"], cwd=ROOT)
    print(f"1. frozen text at {commit[:9]}: sha256 {sha(frozen)[:12]}… -> "
          f"{'MATCHES the record' if sha(frozen) == rec_hash else 'DOES NOT match the record'}")

    cur = (ROOT / PLAN).read_bytes()
    print(f"   current file: {len(cur):,} bytes, sha256 {sha(cur)[:12]}… (frozen {len(frozen):,} bytes)")
    if cur.startswith(frozen):
        print("2. the frozen text is an exact byte prefix of the current file: nothing above the appendix changed")
        changed_above = 0
    else:
        f_lines = frozen.decode().splitlines()
        c_text = cur.decode()
        cut = c_text.find("\n## Deviations")
        c_above = c_text[: cut if cut >= 0 else len(c_text)].splitlines()
        f_cut = next((i for i, l in enumerate(f_lines) if l.startswith("## Deviations")), len(f_lines))
        f_above = f_lines[:f_cut]
        diff = [d for d in difflib.unified_diff(f_above, c_above, lineterm="", n=0)
                if d.startswith(("+", "-")) and not d.startswith(("+++", "---"))]
        changed_above = len(diff)
        first = next((i for i, (a, b) in enumerate(zip(f_lines, c_text.splitlines())) if a != b), None)
        print(f"2. the frozen text is NOT a byte prefix; first differing line {None if first is None else first + 1}; "
              f"{changed_above} changed line(s) above '## Deviations'")
        for d in diff[:20]:
            print("     " + d[:160])

    text = cur.decode()
    heads = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(r"^### (DEV-\d+) · (.*)$", text, re.M)]
    rows = []
    for i, (pos, dev, title) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        body = text[pos:end]
        m = re.search(r"\*\*Results seen:\*\*\s*(.*)", body)
        seen_txt = m.group(1).strip() if m else ""
        low = seen_txt.lower()
        if low.startswith("yes"):
            seen = "yes"
        elif low.startswith("no"):
            seen = "no"
        elif not seen_txt:
            seen = "(none stated)"
        else:
            seen = "other"
        p6s1 = ("P6-S1" in title) or ("start-point" in title.lower())
        p6s1_body = (not p6s1) and ("P6-S1" in body)
        rows.append((dev, seen, p6s1, title, seen_txt, p6s1_body))

    print(f"3. deviations appended: {len(rows)}")
    from collections import Counter
    c = Counter(r[1] for r in rows)
    print("   'Results seen' classes: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    print("   entries whose 'Results seen' line starts with 'yes':")
    for dev, seen, p6s1, title, st, _ in rows:
        if seen == "yes":
            print(f"     {dev:7s} P6-S1={'Y' if p6s1 else 'n'} | {title[:110]}")
            print(f"             seen: {st[:150]}")
    print("   entries with another wording:")
    for dev, seen, p6s1, title, st, _ in rows:
        if seen in ("other", "(none stated)"):
            print(f"     {dev:7s} | {seen} | {st[:120]}")
    s1 = [r for r in rows if r[2]]
    print(f"4. deviations that amend the start-point pre-registration (title names P6-S1 or start-point): {len(s1)}")
    for dev, seen, _, title, _, _ in s1:
        print(f"     {dev:7s} results seen: {seen:5s} | {title[:120]}")
    s1b = [r for r in rows if r[5]]
    print(f"5. deviations whose title does not name P6-S1 but whose text does (read each to see whether it amends it): "
          f"{len(s1b)}")
    for dev, seen, _, title, _, _ in s1b:
        print(f"     {dev:7s} results seen: {seen:5s} | {title[:120]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
