"""R10 re-run harness: run the E8 scripts unchanged but redirect their output folder to a scratch dir."""
import os, sys, time
E8 = "/home/user/m/apex/validation/python/experiments/E8_session_time"
sys.path.insert(0, E8)
OUTR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "r10", "rerun_out")
os.makedirs(OUTR, exist_ok=True)
import e8data as D
D.OUT = OUTR
which = sys.argv[1]
t0 = time.time()
if which == "p3":
    import e8_p3_drive as M; M.OUT = OUTR; M.main()
elif which == "p2":
    import e8_p2_membership as M; M.OUT = OUTR; M.main()
elif which == "h2c":
    import e8_p2_h2c_cluster as M; M.OUT = OUTR; M.main()
elif which == "p1":
    import e8_p1_levels as M; M.OUT = OUTR
    sys.argv = [sys.argv[0], sys.argv[2]]
    M.main()
print("elapsed", round(time.time() - t0), "s")
