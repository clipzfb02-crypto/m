"""R10 red-team re-run harness: runs an author script from ../ unchanged, but redirects kbdata.OUT to
redteam_R10/out_rerun so that the author's saved outputs in ../out are never overwritten.
Usage: python rerun.py <script.py> [script args...]"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AUTHOR = os.path.dirname(HERE)
sys.path.insert(0, AUTHOR)
import kbdata  # noqa: E402

kbdata.OUT = os.path.join(HERE, "out_rerun")
os.makedirs(kbdata.OUT, exist_ok=True)
script = os.path.join(AUTHOR, sys.argv[1])
sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
