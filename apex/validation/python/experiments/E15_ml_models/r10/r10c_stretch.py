"""R10 third pass (2026-12-04), part 4: extend the earlier independent brute-force label / onset completeness check
(r10b_indep.check_stretch, written from the A3-A4 text, no e15feat import) to the six datasets it did not cover, at a
different Test offset (T0 + OFFSET instead of T0 + 400). The function body is reused unchanged except for the offset.
Usage: python -I r10c_stretch.py OFFSET DS [DS ...]
"""
import inspect
import sys

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models/r10")
import r10b_indep as R  # noqa: E402

off = int(sys.argv[1])
src = inspect.getsource(R.check_stretch).replace("t_start = T0 + 400", f"t_start = T0 + {off}")
assert f"T0 + {off}" in src
ns = dict(vars(R))
exec(src, ns)  # noqa: S102
for ds in sys.argv[2:]:
    ns["check_stretch"](ds)
