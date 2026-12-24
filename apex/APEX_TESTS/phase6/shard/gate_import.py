#!/usr/bin/env python3
"""gate_import.py: pack a gate pre-run on a helper machine, and place returned ones where the closeout chain finds them.

  pack    --dir D --variant V --dataset DS --skip S --out BASE         writes BASE.json.xz and BASE.meta.json
  import  [--remote origin] [--prefix refs/heads/claude/...-shard-gate-] [--watch MINUTES]
          fetches the shard branches and places every run file that passes the checks

A run file is placed only when all of these hold, computed here and not read from the helper:
  the key (script copy, probe, run_pinets.mjs, arguments, data files) equals the one the chain computes for that run; the
  node version and the sha256 of the installed npm packages equal this machine's; the unpacked bytes have the sha256 that the
  helper recorded; the run's own meta names the same script, data, PineTS, node, skip and probe; its log says "OK PineTS".
Order of writing: old key removed, log, run file, then the key, each by rename. The chain takes a run as finished only when
all three are there and the key matches, so it never sees half a file. A run that this machine already finished is never
replaced: the two are compared byte for byte except for the elapsed time, and a difference stops the import with exit 3.
A run that is being made here at this moment is left alone.
"""
import argparse
import hashlib
import json
import lzma
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
S = os.environ.get("GATE_S", "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad")
DIRS = {"t5_ms_S20": os.path.join(S, "t5_ms_S20"), "s20_ds": os.path.join(S, "s20_ds")}
PROBE, TOOL, DATA = "apex/APEX_TESTS/phase5/probes/S20_t5_probe.pine", "apex/validation/pine/run_pinets.mjs", "apex/validation/data"
PREFIX = "refs/heads/claude/determined-lovelace-erktyz-shard-gate-"
ELAPSED = re.compile(rb'"ms":\d+')


def sha(path):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, path), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def args_of(ds, bars=None):
    a = (f"--data {DATA}/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower {DATA}/NQ_5m.csv.gz@5" if ds == "NQ60"
         else f"--data {DATA}/ES_5m.csv.gz --tf 5 --symbol ES")
    return a + (f" --bars {bars}" if bars else "")


def key_of(d, v, ds, skip, bars=None):
    """gate_lib.sh's one(), the closeout chain's pre.sh."""
    a = args_of(ds, bars)
    files = [x.split("@")[0] for x in a.split() if os.path.isfile(os.path.join(ROOT, x.split("@")[0]))]
    rows = [sha(os.path.join(d, v + ".pine")), sha(PROBE), sha(TOOL), f"{a} {'--skip %d' % skip if skip > 0 else ''}"] + [sha(f) for f in files]
    return hashlib.sha256(("\n".join(rows) + "\n").encode()).hexdigest()


def machine():
    nm = os.path.join(ROOT, "apex/validation/pine/node_modules")
    fs = []
    for r, dd, ff in os.walk(nm):
        dd[:] = [x for x in dd if not (r == nm and x == ".bin")]
        fs += [os.path.join(r, f) for f in ff if f != ".package-lock.json"]
    rel = sorted(("./" + os.path.relpath(f, nm) for f in fs), key=lambda x: x.encode())
    txt = "".join(f"{sha(os.path.join(nm, f))}  {f}\n" for f in rel)
    return {"node": subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip(), "node_modules": hashlib.sha256(txt.encode()).hexdigest()}


def head_meta(raw):
    m = re.match(rb'\s*\{\s*"meta"\s*:\s*', raw[:200])
    return json.JSONDecoder().raw_decode(raw[m.end():m.end() + 200_000].decode("utf-8", "ignore"))[0] if m else {}


def cmd_pack(a):
    o = os.path.join(a.dir, "runs", f"{a.variant}_{a.dataset}_s{a.skip}")
    bars = os.environ.get("GATE_TEST_BARS") or None
    key = key_of(a.dir, a.variant, a.dataset, a.skip, bars)
    if not os.path.isfile(o + ".json") or not os.path.isfile(o + ".key") or open(o + ".key").read().strip() != key:
        print(f"pack: {o} is not a finished run of this script")
        return 1
    log = open(o + ".log", encoding="utf-8").read()
    if not re.search(r"^OK PineTS", log, re.M):
        print("pack: the log has no OK line")
        return 1
    raw = open(o + ".json", "rb").read()
    meta = {"schema": "gate-run/1", "dir": os.path.basename(a.dir), "variant": a.variant, "dataset": a.dataset, "skip": a.skip, "test_bars": bars,
            "key": key, "json_sha256": hashlib.sha256(raw).hexdigest(), "json_bytes": len(raw), "log": log, **machine()}
    tmp = a.out + ".json.xz.tmp"
    with open(tmp, "wb") as f:
        f.write(lzma.compress(raw, filters=[{"id": lzma.FILTER_LZMA2, "preset": 6, "dict_size": 64 << 20}]))
    if os.path.getsize(tmp) > 50_000_000:
        print("pack: over 50 MB compressed")
        return 1
    os.replace(tmp, a.out + ".json.xz")
    with open(a.out + ".meta.json.tmp", "w", encoding="utf-8") as f:
        json.dump(meta, f)
    os.replace(a.out + ".meta.json.tmp", a.out + ".meta.json")
    return 0


def being_made(path):
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                with open(f"/proc/{p}/cmdline", "rb") as f:
                    c = f.read().split(b"\0")
            except OSError:
                continue
            if path.encode() in c and any(x.endswith(b"run_pinets.mjs") for x in c):
                return True
    return False


def finished(o, key):
    try:
        return os.path.isfile(o + ".json") and open(o + ".key").read().strip() == key and \
            bool(re.search(r"^OK PineTS", open(o + ".log", encoding="utf-8").read(), re.M))
    except OSError:
        return False


def place(meta, raw, here, dirs=None, bars=None):
    """(status, text). PLACED, EQUAL, BUSY are fine; REFUSED and DIFFERENT are not."""
    d = (dirs or DIRS).get(meta.get("dir"))
    v, ds, sk = str(meta.get("variant")), str(meta.get("dataset")), meta.get("skip")
    if d is None or not re.fullmatch(r"[A-Za-z0-9_]+", v) or ds not in ("NQ60", "ES5", "ES5F") or not isinstance(sk, int) or sk < 0:
        return "REFUSED", "not a run of the gate's list"
    name = f"{meta['dir']}/{v}_{ds}_s{sk}"
    if (meta.get("test_bars") or None) != bars:
        return "REFUSED", f"{name}: a test run"
    if not os.path.isfile(os.path.join(d, v + ".pine")):
        return "REFUSED", f"{name}: no such script copy here"
    key = key_of(d, v, ds, sk, bars)
    if meta.get("key") != key:
        return "REFUSED", f"{name}: the key differs (script, probe, tool, arguments or data)"
    for k in ("node", "node_modules"):
        if meta.get(k) != here[k]:
            return "REFUSED", f"{name}: {k} differs"
    if hashlib.sha256(raw).hexdigest() != meta.get("json_sha256"):
        return "REFUSED", f"{name}: the run file's sha256 differs"
    m, dat = head_meta(raw), "NQ_1h" if ds == "NQ60" else "ES_5m"
    want = {"script_sha256": None, "data_sha256": sha(f"{DATA}/{dat}.csv.gz"), "node": here["node"], "pinets": "0.13.1", "skip": sk,
            "script": os.path.join(d, v + ".pine"), "appended": [PROBE], "missing_timeframes": [], "unknown_tickers": []}
    diff = [k for k, w in want.items() if w is not None and m.get(k) != w]
    if diff or not m.get("bars") or not re.search(r"^OK PineTS 0\.13\.1", str(meta.get("log")), re.M):
        return "REFUSED", f"{name}: the run's own meta differs: {diff or 'bars or log'}"
    try:
        json.loads(raw)
    except ValueError:
        return "REFUSED", f"{name}: not a complete JSON file"
    o = os.path.join(d, "runs", f"{v}_{ds}_s{sk}")
    if being_made(o + ".json"):
        return "BUSY", f"{name}: being made here now"
    if finished(o, key):
        mine = open(o + ".json", "rb").read()
        same = ELAPSED.sub(b'"ms":0', mine[:200_000], count=1) + mine[200_000:] == ELAPSED.sub(b'"ms":0', raw[:200_000], count=1) + raw[200_000:] \
            if len(mine) == len(raw) else ELAPSED.sub(b'"ms":0', mine, count=1) == ELAPSED.sub(b'"ms":0', raw, count=1)
        return ("EQUAL", f"{name}: already made here, byte-identical except the elapsed time") if same else ("DIFFERENT", f"{name}: DIFFERS from the run made here")
    if os.path.exists(o + ".key"):
        os.remove(o + ".key")
    for ext, body in ((".log", meta["log"].encode()), (".json", raw), (".key", (key + "\n").encode())):
        with open(o + ext + ".part", "wb") as f:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        os.replace(o + ext + ".part", o + ext)
    return "PLACED", name


def git(*a, **k):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, **k)


def cmd_import(a):
    seen, tally, here = set(), {}, machine()
    until = time.time() + a.watch * 60
    while True:
        r = git("ls-remote", a.remote, a.prefix + "*")
        for line in r.stdout.decode().splitlines():
            commit, ref = line.split("\t")
            if (ref, commit) in seen:
                continue
            loc = "refs/shard-gate/" + ref.rsplit("/", 1)[-1]
            if git("fetch", "-q", "--no-tags", a.remote, f"+{ref}:{loc}").returncode:
                continue
            files = git("ls-tree", "-r", "--name-only", loc).stdout.decode().split("\n")
            busy = False
            for f in sorted(x for x in files if x.endswith(".meta.json")):
                if (ref, f) in seen:
                    continue
                try:
                    meta = json.loads(git("show", f"{loc}:{f}").stdout)
                    st, txt = place(meta, lzma.decompress(git("show", f"{loc}:{f[:-10]}.json.xz").stdout), here, bars=a.test_bars)
                except (ValueError, KeyError, lzma.LZMAError, OSError) as e:
                    st, txt = "REFUSED", f"{f}: {type(e).__name__} {e}"
                if st == "BUSY":
                    busy = True
                else:
                    seen.add((ref, f))
                    tally[st] = tally.get(st, 0) + 1
                print(time.strftime("%H:%M:%S", time.gmtime()), st, txt, flush=True)
                if st == "DIFFERENT":
                    return 3
            if not busy:
                seen.add((ref, commit))
        if time.time() >= until or sum(tally.get(k, 0) for k in ("PLACED", "EQUAL")) >= a.expect:
            break
        time.sleep(60)
    print("import:", ", ".join(f"{k} {v}" for k, v in sorted(tally.items())) or "nothing found")
    return 1 if tally.get("REFUSED") else 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="c", required=True)
    p = sp.add_parser("pack")
    for k in ("--dir", "--variant", "--dataset", "--out"):
        p.add_argument(k, required=True)
    p.add_argument("--skip", type=int, required=True)
    p = sp.add_parser("import")
    p.add_argument("--remote", default="origin")
    p.add_argument("--prefix", default=PREFIX)
    p.add_argument("--watch", type=float, default=0)
    p.add_argument("--expect", type=int, default=10 ** 9, help="stop once this many runs are here")
    p.add_argument("--test-bars", default=None)
    a = ap.parse_args()
    return cmd_pack(a) if a.c == "pack" else cmd_import(a)


if __name__ == "__main__":
    sys.exit(main())
