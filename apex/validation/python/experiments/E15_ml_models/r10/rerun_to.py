"""R10 (2026-12-03): re-run the frozen E15 runner on datasets into a scratch dir given as argv[1] (does not touch the
E15 out/). The runner's module-level RNG is created at import, exactly as in the original process, so a dataset that
was first in its original process (YM_1h: out/log_r3.txt) must reproduce bit-for-bit, permutation draws included."""
import os, sys
E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
sys.path.insert(0, E15)
import e15run  # noqa: E402
e15run.OUT = sys.argv[1]
for nm in sys.argv[2:]:
    e15run.run_dataset(nm)
