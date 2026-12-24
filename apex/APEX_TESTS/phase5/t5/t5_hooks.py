#!/usr/bin/env python3
"""t5_hooks.py: re-inserts the R-93 T5 probe hooks into a scratch copy of the release-candidate engine file (ARCH §20.2
R-67, R-93, R-151; BUILD_PLAN S20; STEP_LOG "S20b step writer notes").

S9 put the hooks into apex/APEX_ULTIMATE.pine itself (STEP_LOG S9 FOLLOW-UP item 3): an array of the R-53 re-entry and
ejection decisions of each engine bar and R-93's three "ran" flags, read only by the T5 probe. S20b removed them from
the shipped file (S9 FOLLOW-UP: "removed at S20 after its milestone"). R-96 still needs the decision records and the
ran flags in the S20 probe, so the milestone (step_gate.sh, gate_steps.conf field 14) and behavioural/S20.sh apply
this patch to a scratch copy and run the copy (R-151). The patch only adds code that writes four new variables that
nothing in the engine reads: every shipped plot and alert of the hooked copy equals the file's (the S20b identity
proof, behavioural/S20.sh B9).

The hooks are the S20a text (snapshots/S20.pine L3474-3515, L4430-4431, L4448, L5665-5669, L6149-6151, L6167), with
two changes: the record key is f_calKey, the engine's own key packing (the identical expression S20a's f_t5hid used),
so the copy defines no f_t5hid; and each record's exact key triple also goes to t5RK (three ints per record, for R-96's
r67Dec.<k>.kind / keyTk / formT rows, which the packed key cannot give back exactly). Each insertion is anchored on text that must occur exactly once in the base; a base
that already holds a hook (t5R) or misses an anchor is refused.

  python -I t5_hooks.py --base apex/APEX_ULTIMATE.pine --out <scratch>/hooked.pine

Prints the output path and its SHA-256. Exit 0 on success, 2 on a refused base.
"""
import argparse
import hashlib
import sys

HOOK_TAG = '  // T5 probe hook (test-time patch t5_hooks.py; R-151)'

# (name, anchor, insertion, where) with where in {"after", "before"}: the insertion goes right after or right before
# the single occurrence of the anchor.
EDITS = [
    ('globals', 'var int           c13Last  = na\n',
     '// T5 probe hooks (ARCH §20.2 R-67, R-93, R-151; test-time patch, never in the shipped file): the R-53 re-entry and\n'
     '// ejection decisions of this engine bar, five floats per record (R-93 rule 1 registry re-entry, inserted or merged\n'
     '// with a field change; 2 park re-entry; 3 ejection; the key f_calKey; abs(P − C); the engine\'s atrE; P), and R-93\'s\n'
     '// ran flags; t5RK holds each record\'s exact key triple (kind, keyTk, formT) for R-96\'s r67Dec rows. Cleared at E0,\n'
     '// read only by the T5 probe.\n'
     'var array<float> t5R = array.new<float>()' + HOOK_TAG + '; cap 1,500 (5 per record; <= 300 records a bar)\n'
     'var array<int> t5RK = array.new<int>()' + HOOK_TAG + '; cap 900 (3 per record)\n'
     'var bool t5RegRan  = false' + HOOK_TAG + '\n'
     'var bool t5ParkRan = false' + HOOK_TAG + '\n'
     'var bool t5EjRan   = false' + HOOK_TAG + '\n', 'after'),
    ('f_t5rec', '// E1 · M12 session step (ARCH §4.2 E1',
     'f_t5rec(float rule, int kind, int keyTk, int formT, float raw, float unit, float px) =>' + HOOK_TAG + '\n'
     '    t5R.push(rule)\n'
     '    t5R.push(f_calKey(kind, keyTk, formT))\n'
     '    t5R.push(raw)\n'
     '    t5R.push(unit)\n'
     '    t5R.push(px)\n'
     '    t5RK.push(kind)\n'
     '    t5RK.push(keyTk)\n'
     '    t5RK.push(formT)\n'
     '    true\n', 'before'),
    ('rule1', '            int r = f_insertLiq(e.kind, e.src, e.tfSec, e.price, e.formT, e.confT, e.confBar, e.anchorBar, na, '
              'e.wT0, e.wT1, false, e.rcx, e.keyTk, true, keepA, keepB)\n'
              '            if r == 1\n'
              '                n += 1\n',
     '            if r == 1 or r == 3\n'
     '                f_t5rec(1.0, e.kind, e.keyTk, e.formT, math.abs(e.price - close), atrE, e.price)' + HOOK_TAG + '\n',
     'after'),
    ('rule2', '            z.rc    := f_setBit(z.rc, RC_REENTRY)\n            lqPool.push(z)\n',
     '            f_t5rec(2.0, z.kind, z.keyTk, z.formT, d, atrE, z.price)' + HOOK_TAG + '\n', 'after'),
    ('clear', 'if barstate.isconfirmed and dataOK\n    // ── E0 · M01 data integrity',
     'if barstate.isconfirmed' + HOOK_TAG + '\n'
     '    t5R.clear()\n'
     '    t5RK.clear()\n'
     '    t5RegRan  := false\n'
     '    t5ParkRan := false\n'
     '    t5EjRan   := false\n', 'before'),
    ('ran', '    if lqReg.size() > 0 and (f_tau() % REENTRY_TAU == 0 or regNew)\n',
     '    t5RegRan  := f_tau() % REENTRY_TAU == 0 or regNew' + HOOK_TAG + ': R-93 reRan\n'
     '    t5ParkRan := true' + HOOK_TAG + ': park re-entry runs on every engine bar\n'
     '    t5EjRan   := true' + HOOK_TAG + ': R-93 ejRan, every engine bar\n', 'before'),
    ('rule3', '            if math.abs(lv.price - close) / atrE > EJECT_ATRE\n',
     '                f_t5rec(3.0, lv.kind, lv.keyTk, lv.formT, math.abs(lv.price - close), atrE, lv.price)' + HOOK_TAG + '\n',
     'after'),
]


def apply_hooks(src):
    """Returns the hooked text; raises ValueError on a refused base."""
    if 't5R' in src or 't5RK' in src or 'f_t5rec' in src:
        raise ValueError('the base already holds T5 hooks (t5R / f_t5rec): give the shipped file, not a hooked copy')
    if 'f_calKey(int kind, int keyTk, int formT) =>' not in src:
        raise ValueError('the base has no f_calKey: the hook key needs it')
    out = src
    for name, anchor, ins, where in EDITS:
        n = out.count(anchor)
        if n != 1:
            raise ValueError(f'hook {name}: anchor found {n} times (need exactly 1): {anchor[:70]!r}')
        i = out.index(anchor)
        j = i + len(anchor) if where == 'after' else i
        out = out[:j] + ins + out[j:]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--base', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    src = open(a.base, encoding='utf-8').read()
    try:
        out = apply_hooks(src)
    except ValueError as e:
        print(f't5_hooks: REFUSED: {e}', file=sys.stderr)
        return 2
    with open(a.out, 'w', encoding='utf-8') as f:
        f.write(out)
    print(f'{a.out} sha256 {hashlib.sha256(out.encode("utf-8")).hexdigest()} '
          f'({len(EDITS)} hook insertions into {a.base} sha256 {hashlib.sha256(src.encode("utf-8")).hexdigest()})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
