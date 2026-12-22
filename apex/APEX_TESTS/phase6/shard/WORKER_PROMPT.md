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
