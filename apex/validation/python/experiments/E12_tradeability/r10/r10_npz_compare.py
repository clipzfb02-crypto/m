"""R10: compare two out/p3 folders of E12 trade-level .npz files array by array. usage: r10_npz_compare.py DIR_A DIR_B"""
import glob, os, sys
import numpy as np
A, B = sys.argv[1], sys.argv[2]
bad = 0; ntr = 0; files = sorted(glob.glob(os.path.join(A, "*.npz")))
for f in files:
    za, zb = np.load(f), np.load(os.path.join(B, os.path.basename(f)))
    if set(za.files) != set(zb.files):
        bad += 1; print("KEYS DIFFER", os.path.basename(f)); continue
    for k in za.files:
        a, b = za[k], zb[k]
        same = a.shape == b.shape and (np.array_equal(a, b, equal_nan=True) if a.dtype.kind in "fc" else np.array_equal(a, b))
        if not same:
            bad += 1; print("DIFF", os.path.basename(f), k)
        if k.endswith("|tr"):
            ntr += len(a)
print(f"npz files {len(files)}, arrays differing {bad}, trade rows compared {ntr}")
