#!/usr/bin/env python3
"""Run SUT-R through the stress suite's Python runner (VALIDATION_PLAN §4.1):

    $PY -I apex/APEX_TESTS/phase6/ref/run_stress_sutr.py --tag apex_py [--only S01] [run_python_ref.py options]

It puts this directory and apex/validation/stress on sys.path, then calls run_python_ref.main with
`--module apex_ref` (unless --module is given). Results go where run_python_ref.py writes them
(apex/validation/stress/out/results/<tag>/, git-ignored). Every exception in a scenario, NotImplementedError from a
module that is not written yet included, is recorded by run_python_ref.py as a C1 failure of that scenario.
`mintick` in a result is the tick SUT-R ran with (a scenario that names only a symbol gets that symbol's tick), so
check_stress.py floors the ATR at the same tick as for SUT-P.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STRESS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "stress"))
for p in (STRESS, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_python_ref  # noqa: E402
from sutr_types import symbol_info_of  # noqa: E402


class _TickJson:
    """json for run_python_ref: a dumped result gets the mintick build_context used for its scenario."""
    def __init__(self, manifest):
        with open(manifest) as f:
            self.sc = {s["id"]: s for s in json.load(f)["scenarios"]}

    load = staticmethod(json.load)

    def dump(self, res, f):
        json.dump(dict(res, mintick=float(symbol_info_of(self.sc[res["id"]]).mintick)), f)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if "--module" not in args:
        args = ["--module", "apex_ref"] + args
        ap = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
        ap.add_argument("--manifest", default=os.path.join(STRESS, "out", "manifest.json"))
        run_python_ref.json = _TickJson(ap.parse_known_args(args)[0].manifest)
    try:
        return run_python_ref.main(args)
    finally:
        run_python_ref.json = json


if __name__ == "__main__":
    sys.exit(main())
