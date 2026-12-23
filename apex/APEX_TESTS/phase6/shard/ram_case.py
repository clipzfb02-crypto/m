#!/usr/bin/env python3
"""ram_case.py: a shard's runner command with a larger declared memory need for named tasks (VALIDATION_PLAN DEV-84).

  ram_case.py --ram TASK_ID=GB [--ram ...] -- <the arguments of p6_run.py, with --shard and --resume>
For a task that ended in ERROR because node ran out of the heap that its declared need allows. The declared need sets two things
only: when the memory guard starts the task, and node's heap limit. It is in no command, no --resume key and no verdict, so the
finished tasks stay valid and merge.py reads the result as any other. p6_run.py itself is a recorded harness file that has to be
the same on every machine; it is imported here and not changed. Start the worker again afterwards: it finds the task finished.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner"))
import p6_run as R  # noqa: E402


def parse(argv):
    ram = {}
    while argv and argv[0] == "--ram":
        tid, _, gb = argv[1].rpartition("=")
        if not tid or not float(gb) > 0:
            raise SystemExit(f"--ram wants TASK_ID=GB, not {argv[1]!r}")
        ram[tid] = float(gb)
        argv = argv[2:]
    if not ram or not argv or argv[0] != "--" or "--shard" not in argv or "--resume" not in argv:
        raise SystemExit(__doc__)
    return ram, argv[1:]


def patch(ram):
    """The declared need of the named tasks, only ever raised, after the runner built its tasks."""
    build = R.build_tasks

    def tasks_of(ctx):
        tasks = build(ctx)
        by = {t.id: t for t in tasks}
        lost = sorted(set(ram) - set(by))
        if lost:
            raise SystemExit(f"unknown task: {', '.join(lost)}")
        for i, gb in ram.items():
            if gb < by[i].ram_gb:
                raise SystemExit(f"{i} already declares {by[i].ram_gb:.1f} GB")
            print(f"ram_case: {i}: {by[i].ram_gb:.1f} -> {gb:.1f} GB", flush=True)
            by[i].ram_gb = gb
        return tasks
    R.build_tasks = tasks_of


if __name__ == "__main__":
    ram, args = parse(sys.argv[1:])
    patch(ram)
    sys.argv = [os.path.join(R.HERE, "p6_run.py")] + args
    sys.exit(R.main())
