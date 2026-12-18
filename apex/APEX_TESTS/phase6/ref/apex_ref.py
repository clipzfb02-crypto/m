"""apex_ref: the SUT-R entry point under the name VALIDATION_PLAN §1.1 and §4.1 use
(`run_python_ref.py --module apex_ref --tag apex_py`). It re-exports sutr_engine.run; see README.md.

run_python_ref.py imports modules from the stress directory only, and `python -I` ignores PYTHONPATH, so call it
through run_stress_sutr.py (same directory), which puts this directory on sys.path first.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from sutr_engine import run, run_df  # noqa: E402,F401
