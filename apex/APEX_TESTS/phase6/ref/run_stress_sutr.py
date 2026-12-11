#!/usr/bin/env python3
"""Run SUT-R through the stress suite's Python runner (VALIDATION_PLAN §4.1):

    $PY -I apex/APEX_TESTS/phase6/ref/run_stress_sutr.py --tag apex_py [--only S01] [run_python_ref.py options]

It puts this directory and apex/validation/stress on sys.path, then calls run_python_ref.main with
`--module apex_ref` (unless --module is given). Results go where run_python_ref.py writes them
(apex/validation/stress/out/results/<tag>/, git-ignored). Every exception in a scenario, NotImplementedError from a
module that is not written yet included, is recorded by run_python_ref.py as a C1 failure of that scenario.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STRESS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "stress"))
for p in (STRESS, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_python_ref  # noqa: E402


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if "--module" not in args:
        args = ["--module", "apex_ref"] + args
    return run_python_ref.main(args)


if __name__ == "__main__":
    sys.exit(main())
