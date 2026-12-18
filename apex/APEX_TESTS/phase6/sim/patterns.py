"""P6-P1 injected-miscalibration patterns (VALIDATION_PLAN §3.4 P6-P1, frozen text).

p_prior = clamp(p_true + delta, 0.01, 0.99), with delta set per probe by the pattern:

    calibrated                 delta = 0
    uniform                    delta in {+-0.02, +-0.05, +-0.07, +-0.10} on every probe
    tercile-only (3 x 2)       delta = +-0.10 on probes issued in one tercile g (0, 1, 2), 0 elsewhere
    session-only (4 x 2)       delta = +-0.10 on probes issued in one session bucket s (0..3), 0 elsewhere
    role-1-only  (2)           delta = +-0.10 on the role-1 probes (the selected targets), 0 elsewhere
                               (reported, not decisive: clause (f) is still a fail-open "not proven" guard)

Decisive for the P6-P1 pass rule: every pattern with |delta| = 0.10 except role-1-only. availability is reported for
delta = 0 and |delta| = 0.02.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

P_CLAMP = (0.01, 0.99)


@dataclass(frozen=True)
class Pattern:
    name: str
    kind: str                   # calibrated | uniform | tercile | session | role1
    delta: float
    cell: Optional[int] = None  # tercile g or session bucket s for the cell patterns

    @property
    def decisive(self) -> bool:
        return self.kind in ("uniform", "tercile", "session") and abs(abs(self.delta) - 0.10) < 1e-12

    @property
    def availability(self) -> bool:
        """availability is reported for delta = 0 and |delta| = 0.02 (uniform)."""
        return self.kind == "calibrated" or (self.kind == "uniform" and abs(abs(self.delta) - 0.02) < 1e-12)

    @property
    def miscalibrated(self) -> bool:
        return self.kind != "calibrated"

    def delta_for(self, g: Optional[int], s: int, role: int) -> float:
        """delta of one probe issued in tercile g, session bucket s, with role (1 = selected target)."""
        k = self.kind
        if k == "calibrated":
            return 0.0
        if k == "uniform":
            return self.delta
        if k == "tercile":
            return self.delta if g is not None and int(g) == self.cell else 0.0
        if k == "session":
            return self.delta if int(s) == self.cell else 0.0
        if k == "role1":
            return self.delta if int(role) == 1 else 0.0
        raise ValueError(f"unknown pattern kind {k!r}")


def clamp_prior(p_true: float, delta: float) -> float:
    return min(max(p_true + delta, P_CLAMP[0]), P_CLAMP[1])


def _sgn(x: float) -> str:
    return ("p" if x > 0 else "m") + f"{abs(x):.2f}"[2:]


def all_patterns() -> List[Pattern]:
    out = [Pattern("calibrated", "calibrated", 0.0)]
    for a in (0.02, 0.05, 0.07, 0.10):
        for sg in (1, -1):
            out.append(Pattern(f"uniform_{_sgn(sg * a)}", "uniform", sg * a))
    for g in range(3):
        for sg in (1, -1):
            out.append(Pattern(f"tercile{g}_{_sgn(sg * 0.10)}", "tercile", sg * 0.10, g))
    for s in range(4):
        for sg in (1, -1):
            out.append(Pattern(f"session{s}_{_sgn(sg * 0.10)}", "session", sg * 0.10, s))
    for sg in (1, -1):
        out.append(Pattern(f"role1_{_sgn(sg * 0.10)}", "role1", sg * 0.10))
    return out


PATTERNS: Dict[str, Pattern] = {p.name: p for p in all_patterns()}


def select(names: Optional[str]) -> List[Pattern]:
    """'all', 'decisive', 'avail', 'cells' (tercile + session), a kind, or a comma list of names."""
    if not names or names == "all":
        return list(PATTERNS.values())
    if names == "decisive":
        return [p for p in PATTERNS.values() if p.decisive]
    if names == "avail":
        return [p for p in PATTERNS.values() if p.availability]
    if names == "cells":
        return [p for p in PATTERNS.values() if p.kind in ("tercile", "session")]
    kinds = {p.kind for p in PATTERNS.values()}
    if names in kinds:
        return [p for p in PATTERNS.values() if p.kind == names]
    out = []
    for n in names.split(","):
        n = n.strip()
        if n not in PATTERNS:
            raise KeyError(f"unknown pattern {n!r}; known: {sorted(PATTERNS)}")
        out.append(PATTERNS[n])
    return out
