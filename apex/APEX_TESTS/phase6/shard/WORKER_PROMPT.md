# Prompts for helper cloud sessions

Give each helper a different K. The branch in the prompt is the only one it may push to; create the session with that branch as
its outcome branch, because a cloud session can usually push only there.

## A. Gate pre-runs (Phase 5, step 20)

> You are a helper machine. Do only this, in the repository checkout, on branch `claude/determined-lovelace-erktyz`:
> 1. `git pull -q`, then run `bash apex/APEX_TESTS/phase6/shard/gate_worker.sh --slice K/N --pine-sha SHA`. It returns at once.
> 2. Run `bash apex/APEX_TESTS/phase6/shard/gate_worker.sh --wait` as a background command with a timeout of 7200000 ms and end
>    your turn. Do not poll, do not read logs, do not start anything else.
> 3. When it ends, answer with its one output line. If it says the worker stopped (a container restart), repeat steps 1 and 2 once:
>    it goes on where it was. If it says FAILED, answer with that line and stop.
> The script commits and pushes its own results to `claude/determined-lovelace-erktyz-shard-gate-K`. Change no file, make no other
> commit, touch no other branch, open no pull request.

On the main machine, once, in the background:

    python3 -I apex/APEX_TESTS/phase6/shard/gate_import.py import --watch 240

## B. The real Phase 6 run

First on the main machine, on the final commit: `bash apex/APEX_TESTS/phase6/shard/bootstrap.sh --for run`, then
`.apexvenv/bin/python -I apex/APEX_TESTS/phase6/shard/plan.py --pine apex/APEX_ULTIMATE.pine --machines N --out PLAN.json`.
It runs `data_touch_audit.py check` first and refuses the plan unless that exits 0 (DEV-96). It prints the plan's sha256 (PLANSHA) and the expected time of each machine. No commit may follow until all helpers have pulled.

**Sealed run (DEV-99).** The shards may run while the Phase 5 gate still runs on the same bytes. Until `STEP_LOG.md` holds GATE: PASS for
exactly the plan's .pine sha256, nobody opens a shard's branch, log or folder, and `merge.py` refuses (`merge.py gate --plan PLAN.json` says
whether the record is there). If the gate fails or the script changes, the run is stopped: its
branches stay unread (they cannot be deleted from here), the helper sessions are archived, and the new run gets a new plan and a new branch
prefix PREFIX, for example `claude/determined-lovelace-erktyz-shardb-`. `merge.py` and the worker refuse, by name, a branch that was made for
another .pine or plan sha256. The first run's PREFIX is `claude/determined-lovelace-erktyz-shard-`.

> You are a helper machine. Do only this, in the repository checkout, on branch `claude/determined-lovelace-erktyz`:
> 1. `git pull -q`, then run `bash apex/APEX_TESTS/phase6/shard/worker.sh --shard K/N --pine-sha SHA --plan-sha PLANSHA --branch PREFIXK --real-run`.
>    It returns at once.
> 2. Run `bash apex/APEX_TESTS/phase6/shard/worker.sh --wait` as a background command with a timeout of 7200000 ms and end your
>    turn. Do not poll, do not read logs, do not start anything else. If the command ends only because of its time limit, start
>    the same --wait again and end your turn.
> 3. When it prints a line, answer with that line. If it says the worker stopped (a container restart), repeat steps 1 and 2 once:
>    it goes on where it was. If it says FAILED, answer with that line and stop.
> The script commits and pushes its own results to `PREFIXK`. Change no file, make no other
> commit, touch no other branch, open no pull request, and do not open, read or judge any result or log.

When every shard says DONE and the gate record is committed, on the main machine:

    .apexvenv/bin/python -I apex/APEX_TESTS/phase6/shard/merge.py join --plan PLAN.json --pine apex/APEX_ULTIMATE.pine \
      --out apex/APEX_TESTS/phase6/out --branches PREFIX --real-run

## C. The rehearsal on synthetic data

> You are a helper machine. Do only this, in the repository checkout, on branch `claude/determined-lovelace-erktyz`:
> 1. `git pull -q`, then run `bash apex/APEX_TESTS/phase6/shard/rehearsal.sh --branch claude/determined-lovelace-erktyz-rehearsal`. It returns at once.
> 2. Run `bash apex/APEX_TESTS/phase6/shard/rehearsal.sh --wait` as a background command with a timeout of 7200000 ms and end your
>    turn. Do not poll, do not read logs, do not start anything else. If the command ends only because of its time limit, start
>    the same --wait again and end your turn.
> 3. When it prints a line, answer with that line. If it says the rehearsal stopped (a container restart), repeat steps 1 and 2 once.
>    If it says FAILED, answer with that line and stop.
> The script commits and pushes its own result file to that branch. Change no file, make no other commit, touch no other branch, open no pull request.
