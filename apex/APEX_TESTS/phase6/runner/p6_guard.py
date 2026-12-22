#!/usr/bin/env python3
"""p6_guard.py: the memory guard, the run lock and the child processes of p6_run.py.

Admission rule. Every task declares a RAM need (Task.ram_gb). A task starts only when
  1. its need plus the declared needs of the running tasks is at most the limit (default MemTotal - 1.5 GB);
  2. it is not a second heavy task: at most one task of HEAVY_GB or more runs at a time, whatever the limit is, so two
     whole-file ES 5m runs never overlap;
  3. MemAvailable, less what the running tasks have declared and not used yet, covers its need plus a margin. This
     also sees the memory that other programs hold.
A task whose need is above the limit can never start: it is NOT RUN with that reason. A task that waits for memory held
by other programs longer than the wait limit is NOT RUN too. Neither is ever a pass.

Children run in their own process group, under `nice -n 10`, with a raised oom_score_adj: if memory still runs out, the
kernel stops the test process and not the runner. Their peak RSS is recorded next to the declared need.
Standard library only (Linux /proc).
"""
import fcntl
import json
import os
import signal
import subprocess
import threading
import time

HEAVY_GB = 6.0                  # at most one task at or above this declared need runs at a time
RESERVE_GB = 1.5                # default limit = MemTotal - RESERVE_GB (runner, shell, page tables, other programs)
MARGIN_GB = 0.3                 # MemAvailable must exceed the need by this much
DRAIN_S = 600.0                 # a task blocked this long stops new tasks of DRAIN_MIN_GB or more from starting
DRAIN_MIN_GB = 1.0
MIN_FREE_DISK_GB = 2.0
HEAVY_WAIT = "another heavy task runs"
GB = 1024.0 ** 3


def meminfo():
    out = {}
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            for ln in f:
                k, _, v = ln.partition(":")
                out[k] = float(v.split()[0]) * 1024.0
    except (OSError, ValueError, IndexError):
        pass
    return out


def total_gb():
    return meminfo().get("MemTotal", 0.0) / GB


def available_gb():
    return meminfo().get("MemAvailable", 0.0) / GB


def free_disk_gb(path):
    try:
        s = os.statvfs(path)
        return s.f_bavail * s.f_frsize / GB
    except OSError:
        return float("inf")


def group_rss_gb(pgid):
    """Resident memory of every process in a process group."""
    tot = 0
    page = os.sysconf("SC_PAGE_SIZE")
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return 0.0
    for p in pids:
        try:
            with open(f"/proc/{p}/stat", encoding="utf-8", errors="replace") as f:
                rest = f.read().rpartition(")")[2].split()
            if int(rest[2]) == pgid:
                tot += int(rest[21]) * page
        except (OSError, ValueError, IndexError):
            continue
    return tot / GB


def proc_start(pid):
    """The kernel start time of a pid: a pid that was reused (or a container restart) gives another value."""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as f:
            return f.read().rpartition(")")[2].split()[19]
    except (OSError, IndexError):
        return None


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id", encoding="ascii") as f:
            return f.read().strip()
    except OSError:
        return None


class Guard:
    """The admission decision. `running` is a list of (task, rss_gb) pairs; avail is a callable for the tests."""

    def __init__(self, limit_gb=None, avail=available_gb, heavy_gb=HEAVY_GB, margin_gb=MARGIN_GB):
        tot = total_gb()
        self.limit = float(limit_gb) if limit_gb else max(1.0, tot - RESERVE_GB)
        self.avail, self.heavy, self.margin = avail, heavy_gb, margin_gb
        self.blocked_since = {}

    def never(self, t):
        """The reason a task can never start, or None."""
        if t.ram_gb > self.limit:
            return f"memory guard: declared need {t.ram_gb:.1f} GB is above the admission limit {self.limit:.1f} GB"
        return None

    def why_not(self, t, running, starting=()):
        """None when t may start now, else the reason. `starting` = tasks admitted in the same pass (no RSS yet)."""
        run = list(running) + [(x, 0.0) for x in starting]
        if t.ram_gb >= self.heavy and any(x.ram_gb >= self.heavy for x, _ in run):
            return HEAVY_WAIT
        decl = sum(x.ram_gb for x, _ in run)
        if t.ram_gb + decl > self.limit:
            return f"declared {t.ram_gb:.1f} + running {decl:.1f} GB > limit {self.limit:.1f} GB"
        free = self.avail() - sum(max(0.0, x.ram_gb - rss) for x, rss in run)
        if free < t.ram_gb + self.margin:
            return f"available {free:.1f} GB (after the running tasks' unused needs) < {t.ram_gb:.1f} + {self.margin} GB"
        return None

    def track(self, blocked, now=None):
        """blocked = {task id: (task, reason)}. Keeps the time each block for memory began. Waiting for another heavy
        task does not count: that one must finish anyway, and small tasks may use the rest meanwhile."""
        now = time.time() if now is None else now
        mem = {k for k, (_, why) in blocked.items() if why != HEAVY_WAIT and not why.startswith("memory is being freed")}
        for k in mem:
            self.blocked_since.setdefault(k, now)
        for k in [k for k in self.blocked_since if k not in mem]:
            self.blocked_since.pop(k)

    def draining(self, now=None):
        """The id of the task that has been blocked for DRAIN_S (it then gets the next free memory), or None."""
        now = time.time() if now is None else now
        old = [(s, k) for k, s in self.blocked_since.items() if now - s >= DRAIN_S]
        return min(old)[1] if old else None


# ------------------------------------------------------------------------------------------------------ child processes
class Children:
    """The processes this runner started. Only these are ever signalled."""

    def __init__(self, path=None):
        self.path, self.lock, self.live = path, threading.Lock(), {}

    def _save(self):
        if not self.path:
            return
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"runner_pid": os.getpid(), "boot_id": boot_id(), "children": self.live}, f)
        os.replace(tmp, self.path)

    def add(self, tid, pid):
        with self.lock:
            self.live[tid] = {"pid": pid, "start": proc_start(pid)}
            self._save()

    def remove(self, tid):
        with self.lock:
            self.live.pop(tid, None)
            self._save()

    def pid(self, tid):
        with self.lock:
            return (self.live.get(tid) or {}).get("pid")

    def kill_all(self, grace=5.0):
        with self.lock:
            pids = [c["pid"] for c in self.live.values()]
        for p in pids:
            _signal_group(p, signal.SIGTERM)
        t0 = time.time()
        while time.time() - t0 < grace and any(proc_start(p) for p in pids):
            time.sleep(0.1)
        for p in pids:
            _signal_group(p, signal.SIGKILL)

    @staticmethod
    def orphans(path):
        """Children of an earlier runner that still live: the same boot, pid and start time as recorded."""
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            return []
        if d.get("boot_id") != boot_id():
            return []
        return [dict(c, id=k) for k, c in (d.get("children") or {}).items() if c.get("start") and proc_start(c["pid"]) == c["start"]]


def _signal_group(pid, sig):
    try:
        os.killpg(pid, sig)
    except (ProcessLookupError, PermissionError):
        pass


_WRAP = 'echo 900 > /proc/self/oom_score_adj 2>/dev/null; exec nice -n 10 "$@"'


def run_child(cmd, cwd, stdout, timeout, env=None, on_start=None):
    """Run a command in its own process group. Returns {rc, timed_out, peak_rss_gb, error}."""
    try:
        p = subprocess.Popen(["/bin/sh", "-c", _WRAP, "sh"] + list(cmd), cwd=cwd, stdout=stdout, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, env=env, start_new_session=True)
    except OSError as e:
        return {"rc": None, "timed_out": False, "peak_rss_gb": None, "error": f"could not start: {e}"}
    if on_start:
        on_start(p.pid)
    t0, step, timed_out = time.time(), 0.02, False
    while True:
        pid, status, ru = os.wait4(p.pid, os.WNOHANG)
        if pid:
            break
        if not timed_out and time.time() - t0 > timeout:
            timed_out = True
            _signal_group(p.pid, signal.SIGTERM)
            for _ in range(50):
                pid, status, ru = os.wait4(p.pid, os.WNOHANG)
                if pid:
                    break
                time.sleep(0.1)
            if pid:
                break
            _signal_group(p.pid, signal.SIGKILL)
        time.sleep(step)
        step = min(0.5, step * 1.5)
    p.returncode = os.waitstatus_to_exitcode(status)
    _signal_group(p.pid, signal.SIGKILL)             # helpers the command left behind in its own group
    return {"rc": p.returncode, "timed_out": timed_out, "peak_rss_gb": round(ru.ru_maxrss * 1024 / GB, 3), "error": None}


# ------------------------------------------------------------------------------------------------------------- run lock
class RunLock:
    """One runner per output root. The kernel drops the lock when the process ends, so a restart never finds it stale."""

    def __init__(self, path):
        self.path, self.fd = path, None

    def acquire(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(self.fd)
            self.fd = None
            return False
        os.ftruncate(self.fd, 0)
        os.write(self.fd, f"{os.getpid()}\n".encode())
        return True

    def release(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
