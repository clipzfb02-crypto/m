"""R10: re-run the frozen E15 runner on one dataset into a scratch out/ dir (does not touch the E15 out/)."""
import os, sys
E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
sys.path.insert(0, E15)
import e15run  # RNG created at import exactly as in the original process
e15run.OUT = os.path.join(E15, "out", "r10", "rerun")
for nm in sys.argv[1:]:
    e15run.run_dataset(nm)
