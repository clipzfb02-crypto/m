"""R10b: run an unchanged e17_verify*.py with its out/verify*.txt write redirected to out/r10/rerun_verify*.txt, so the
original outputs stay untouched. Usage: r10b_runverify.py <path to e17_verify*.py>"""
import builtins, os, runpy, sys
real_open = builtins.open
def o(path, mode="r", *a, **k):
    p = str(path)
    b = os.path.basename(p)
    if "w" in mode and b.startswith("verify") and b.endswith(".txt"):
        p = os.path.join(os.path.dirname(p), "r10", "rerun_" + b)
    return real_open(p, mode, *a, **k)
builtins.open = o
script = sys.argv[1]
sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
sys.argv = [script]
runpy.run_path(script, run_name="__main__")
