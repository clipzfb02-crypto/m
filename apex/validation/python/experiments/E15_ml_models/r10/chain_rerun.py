"""R10 (2026-12-03): re-execute the FROZEN analysis chain (e15analyze -> e15report -> e15supp) unchanged, with only the
output directory redirected to argv[1] (which holds symlinks to the stored run_*.pkl / rows15_*.pkl). The sources are
exec'd from the original files with the single line `OUT = os.path.join(HERE, "out")` replaced, and __file__ set to the
original path, so imports and seeds are exactly those of the published run. Outputs are then diffed against out/."""
import os, sys, runpy
E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
D = sys.argv[1]
sys.path.insert(0, E15)
import e15analyze  # noqa: E402
e15analyze.OUT = D
e15analyze.main()
for mod in ("e15report.py", "e15supp.py"):
    src = open(os.path.join(E15, mod)).read()
    old = 'OUT = os.path.join(HERE, "out")'
    assert src.count(old) == 1, mod
    src = src.replace(old, f'OUT = {D!r}')
    g = {"__name__": "__main__", "__file__": os.path.join(E15, mod)}
    exec(compile(src, os.path.join(E15, mod), "exec"), g)
    print("ran", mod, flush=True)
