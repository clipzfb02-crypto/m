#!/usr/bin/env python3
"""Inventory of the failure records FAILURE_ANALYSIS.md indexes. Read-only.

  1. ARCH §20 errata rows A-n (table rows of §20 and §20.1): count, first, last, gaps.
  2. ARCH §20.2 design rulings R-n (table rows only): count, first, last, gaps, and whether R-106 has a row yet.
     ARCH §23.1 risks reuse the ids R-1…R-15; they are counted apart (they sit after the "## 21." heading).
  3. The DOL v2 overhaul round-1 findings (dev-notes/runs/overhaul-r1-findings.md): count by priority.
  4. E13's failure modes FM1-FM10 as listed in its summary table.

Run from the repository root:
    python3 -I apex/APEX_KNOWLEDGE_BASE/38_FAILURE_ANALYSIS/checks/rulings_inventory.py
"""
import re
import sys

ARCH = "apex/APEX_ARCHITECTURE.md"
FIND = "dev-notes/runs/overhaul-r1-findings.md"
E13 = "apex/research/experiments/E13_stress_suite.md"


def ids(lines, pat):
    out = []
    for ln in lines:
        m = re.match(pat, ln)
        if m:
            out.append(int(m.group(1)))
    return out


def describe(name, xs):
    if not xs:
        print(f"{name}: none")
        return
    s = sorted(set(xs))
    gaps = [i for i in range(s[0], s[-1] + 1) if i not in s]
    dups = sorted({x for x in xs if xs.count(x) > 1})
    print(f"{name}: {len(s)} distinct ids, {s[0]}..{s[-1]}, gaps {gaps or 'none'}, duplicates {dups or 'none'}")


def main():
    lines = open(ARCH, encoding="utf-8").read().splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("## 20."))
    r202 = next(i for i, ln in enumerate(lines) if ln.startswith("### 20.2"))
    end = next(i for i, ln in enumerate(lines) if ln.startswith("## 21."))
    risks = next(i for i, ln in enumerate(lines) if ln.startswith("### 23.1"))
    risks_end = next(i for i, ln in enumerate(lines) if ln.startswith("### 23.2"))
    describe("ARCH §20/§20.1 errata A-n", ids(lines[start:r202], r"^\| A-(\d+) \|"))
    rulings = ids(lines[r202:end], r"^\| R-(\d+) \|")
    describe("ARCH §20.2 rulings R-n", rulings)
    print("R-106 row in ARCH §20.2:", "present" if 106 in rulings else "absent")
    print("R-106 mentioned anywhere in ARCH:", "yes" if any("R-106" in ln for ln in lines) else "no")
    describe("ARCH §23.1 risks R-n (a different list)", ids(lines[risks:risks_end], r"^\| R-(\d+) \|"))

    f = open(FIND, encoding="utf-8").read().splitlines()
    heads = [ln for ln in f if re.match(r"^## P[12] ", ln)]
    print(f"overhaul round-1 findings: {len(heads)} headings, "
          f"P1 {sum(h.startswith('## P1') for h in heads)}, P2 {sum(h.startswith('## P2') for h in heads)}")

    e = open(E13, encoding="utf-8").read().splitlines()
    fm = ids(e, r"^\| FM(\d+) \|")
    describe("E13 failure modes FM-n (summary table)", fm)
    return 0


if __name__ == "__main__":
    sys.exit(main())
