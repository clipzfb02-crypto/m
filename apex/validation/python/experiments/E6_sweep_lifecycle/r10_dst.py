# R10 red-team (E6), 2026-12-03: daylight-saving audit of every raw source.
# The loaders convert UTC stamps to naive ET (sessions and the 18:00 ET Globex day are defined in ET). At the US
# fall-back the 01:00 ET hour occurs twice; if a market trades through it, the two real bars collide in naive ET and a
# sort + drop_duplicates on naive ET silently drops one of them (and, with an unstable sort, keeps an arbitrary copy).
# This script counts duplicate naive-ET stamps per source, shows which BTC bars the pre-fix loader dropped / kept, and
# counts the BTC events of the FIXED build (e6lib._finish orders BTC on UTC) whose window touches a fall-back hour.
# Output: out/r10/dst.txt
import glob, pickle
import numpy as np, pandas as pd
import e6lib as L

lines = []
P_ = lambda *a: (lines.append(" ".join(str(x) for x in a)), print(" ".join(str(x) for x in a), flush=True))


def et_naive(utc_str):
    return pd.to_datetime(utc_str).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)


P_("== duplicate naive-ET stamps per raw source (rows that a naive-ET drop_duplicates would remove)")
for sym in ("ES", "NQ", "YM", "RTY", "CL"):
    x = pd.read_csv(glob.glob(L.CME + f"{sym}/{sym}_1h_*.csv")[0])
    P_(f"  {sym:4s} 1h   raw {len(x):8d}  duplicate naive-ET stamps {int(et_naive(x.datetime).duplicated().sum())}")
for sym in ("ES", "NQ", "YM", "RTY", "CL", "6E", "6B"):
    base = L.SMT if sym in ("6E", "6B") else L.CME
    x = pd.read_csv(glob.glob(base + f"{sym}/{sym}_1min_*.csv")[0])
    P_(f"  {sym:4s} 1min raw {len(x):8d}  duplicate naive-ET stamps {int(et_naive(x.datetime).duplicated().sum())}")
x = pd.read_csv(L.NQL_FILE)
tt = pd.to_datetime(x["timestamp ET"], format="%m/%d/%Y %H:%M")
P_(f"  NQL  1min raw {len(x):8d}  duplicate ET stamps in the file {int(tt.duplicated().sum())} "
   f"(the file is naive ET; CME is closed at the Sunday 02:00 ET DST switches)")
x = pd.read_csv(L.BTC_FILE)
tu = pd.to_datetime(x.datetime); te = et_naive(x.datetime)
dup = te.duplicated(keep=False).values
P_(f"  BTC  1h   raw {len(x):8d}  duplicate naive-ET stamps {int(te.duplicated().sum())} "
   f"(rows in collision groups {int(dup.sum())}; UTC stamps duplicated {int(tu.duplicated().sum())})")

# the pre-fix loader: sort on naive ET (default, unstable) then drop_duplicates on naive ET
old = pd.DataFrame({"t": te, "tu": tu, "close": x.close}).sort_values("t").drop_duplicates("t")
lost = sorted(set(tu) - set(old.tu))
P_("== BTC fall-back hours (UTC, close): kept by the pre-fix loader | dropped")
for g in sorted(set(te[dup])):
    rows = [(str(a), b) for a, b, c in zip(tu, x.close, te) if c == g]
    kept = [r for r in rows if pd.Timestamp(r[0]) in set(old.tu)]
    gone = [r for r in rows if pd.Timestamp(r[0]) in set(lost)]
    P_(f"  {g}  kept {kept}  dropped {gone}")
P_(f"  dropped {len(lost)} of {len(x)} BTC bars ({100 * len(lost) / len(x):.3f}%)")

# fixed build: which events touch a fall-back hour (either copy)?
o = pickle.load(open(L.OUT + "obj_BTC_1h.pkl", "rb"))
df = L.load("BTC", "1h")
assert len(df) == o["n"] == len(x), (len(df), o["n"], len(x))
fb = np.flatnonzero(df.t.duplicated(keep=False).values)
ev = o["ev"]
span = np.zeros(len(ev), bool)
for i in fb:
    span |= (ev.origin.values <= i) & (ev.ts.values + L.PURGE >= i)
on_bar = np.isin(ev.ts.values, np.r_[fb, fb + 1])
P_(f"== fixed build: BTC bars {o['n']} (pre-fix 79048); events {len(ev)}; events whose origin..ts+{L.PURGE} window "
   f"contains a fall-back hour {int(span.sum())} ({100 * span.mean():.2f}%); swept on a fall-back hour or the bar after "
   f"{int(on_bar.sum())}")
open(L.OUT + "r10/dst.txt", "w").write("\n".join(lines) + "\n")
