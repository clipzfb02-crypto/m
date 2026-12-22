"""check_stress_typed.py (DEV-79): the typed bounds pass real shapes and catch planted defects; other plots keep 1e12."""
import os
import sys
import unittest

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import check_stress_typed as S  # noqa: E402

T0, H, N = 1_770_000_000_000 // 3_600_000 * 3_600_000, 3_600_000, 6
CON = {"time_fields": ["t5 T formT"], "id_fields": ["t5 T hid", "t5 nkU0"], "quote_id_fields": ["t5 T q", "t5 nqU0"]}


def key(tk, kind, t):
    return (tk * 16 + kind) * S.KEY_T + t // 60000


def quote(src, kind, st, tk):
    return ((src * 16 + kind) * 64 + st) * S.PX + tk


def run(**kw):
    t = [T0 + i * H for i in range(N)]
    ft = [None] + t[:-1]
    P = {"t5 T formT": ft, "t5 T keyTk": [None] + [80000] * 5, "t5 T kind": [None] + [2] * 5, "t5 T src": [None] + [13] * 5,
         "t5 T st": [None] + [4] * 5, "t5 T price": [None] + [20000.0] * 5, "x": [1.0] * N,
         "t5 T hid": [None] + [key(80000, 2, x) for x in ft[1:]], "t5 T q": [None] + [quote(13, 2, 4, 80000)] * 5,
         "t5 nkU0": [key(80004, 10, T0 - 6 * 86_400_000)] * N, "t5 nqU0": [quote(6, 0, 14, 80004)] * N}
    for k, v in kw.items():
        P[k.replace("_", " ")][3] = v
    return {"mintick": 0.25, "full": {"times": t, "plots": P}}


class T(unittest.TestCase):
    def st(self, con=CON, **kw):
        r = S.c2_defined(run(**kw), {}, con)
        return r["status"], sorted(r["violations"])

    def test_clean_and_counted(self):
        r = S.c2_defined(run(), {}, CON)
        self.assertEqual((r["status"], r["typed_checked"], r["violations"]), ("PASS", 5, {}))

    def test_the_plain_check_rejects_the_same_run(self):
        self.assertEqual(S._plain_c2(run(), {}, CON)["status"], "FAIL")

    def test_untyped_plot_keeps_the_bound(self):
        self.assertEqual(self.st(x=1.1e12), ("FAIL", ["b:x"]))
        self.assertEqual(self.st({**CON, "time_fields": []}), ("FAIL", ["b:t5 T formT"]))

    def test_planted_times(self):
        for v in ("Inf", float("inf"), T0 + 4 * H + 60000, T0 - S.LEAD_MS - 60000, (T0 + 2 * H) // 1000, (T0 + 2 * H) * 1000, T0 + 0.5):
            self.assertEqual(self.st(t5_T_formT=v)[0], "FAIL", v)

    def test_planted_ids(self):
        ok = key(80004, 10, T0)
        for v in ("-Inf", 1e300, 2.0 ** 53, ok + 0.5, key(80004, 7, T0), key(80004, 15, T0), key(80004, 10, T0 + 4 * H + 60000),
                  key(80004, 10, T0 - S.LEAD_MS - 120000), 80004.0, -1.0):
            self.assertEqual(self.st(t5_nkU0=v), ("FAIL", ["b:t5 nkU0"]), v)
        self.assertEqual(self.st(t5_nkU0=key(-150, 1, T0))[0], "PASS")                     # a negative price is a price

    def test_planted_quotes(self):
        for v in ("Inf", 2.0 ** 53, quote(14, 0, 4, 80000), quote(3, 6, 4, 80000), quote(3, 0, 15, 80000), quote(3, 0, 4, 80000) + 0.5, -5):
            self.assertEqual(self.st(t5_nqU0=v), ("FAIL", ["b:t5 nqU0"]), v)

    def test_identity_must_be_the_pack_of_its_parts(self):
        self.assertEqual(self.st(t5_T_hid=key(80001, 2, T0 + 2 * H)), ("FAIL", ["b:t5 T hid"]))
        self.assertEqual(self.st(t5_T_q=quote(13, 2, 4, 80001)), ("FAIL", ["b:t5 T q"]))
        self.assertEqual(self.st(t5_T_hid=None), ("FAIL", ["b:t5 T hid"]))

    def test_two_types_refused(self):
        with self.assertRaises(ValueError):
            S.c2_defined(run(), {}, {**CON, "id_fields": ["t5 T formT"]})


if __name__ == "__main__":
    unittest.main()
