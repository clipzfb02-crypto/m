"""Unit tests of the R-106 rewrite of M24 (sutr_signal, classes 8-15) and of M25 Clean "DOL only" (sutr_visual).

Constructed bar sequences per class; the expected strings are R-122 / R-138 / R-139's templates filled by hand.
Sources: ARCH §20.2 R-106 items 5, 6, 12, R-108, R-111, R-122 ... R-141; VALIDATION_PLAN DEV-57 / DEV-58 (X-ALERT,
X-DOL). stdlib unittest; run with `python -I`:

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_r106_alerts.py -v
"""
import os
import sys
import types
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import sutr_engine as E  # noqa: E402
import sutr_signal as SG  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_visual as V  # noqa: E402
from sutr_ranking import M17OutX  # noqa: E402

NaN = float("nan")
HOUR = 3_600_000
TICK = 0.25
T0 = int(datetime(2026, 1, 21, 14, 0, tzinfo=timezone.utc).timestamp() * 1000)     # 09:00 NY
FT = int(datetime(2026, 1, 20, 15, 0, tzinfo=timezone.utc).timestamp() * 1000)     # formed 2026-01-20 (NY)
ALL_ON = {c: True for c in SG.CLASSES}
SFX_EV = " · ◐ event risk unknown [L1]"


def liq(price, side=1, src=T.SRC_PD, kind=None, lid=1, form=FT, anchor=5, top=None, bottom=None, st=4):
    kind = kind if kind is not None else (T.KD_BSL if side > 0 else T.KD_SSL)
    x = T.new_liq(lid, kind, src, side, 3600, price, price if top is None else top, price if bottom is None else bottom,
                  form, form, anchor, anchor, TICK)
    x.st = st
    return x


def ev(x, to, rank=1, frm=6):
    return T.LifeEvent(key=x.key(), side=x.side, fromSt=frm, toSt=to, rankPrev=rank)


def ain(i, shown=None, events=(), objects=(), tier=(), dq=(0, 0, 0, 0, 0, 0), ifvg=(), std=True, toggles=None,
        close=6897.65, atr=2.0, tpl="CME"):
    return SG.AlertIn(i=i, time=T0 + i * HOUR, timeClose=T0 + (i + 1) * HOUR, tfSec=3600, tfMs=HOUR, tick=TICK,
                      ticker="NQ1!", sessTpl=tpl, toggles=dict(ALL_ON if toggles is None else toggles), std=std, close=close,
                      atr=atr, shownSide=0 if shown is None else int(shown.side), shown=shown, events=list(events),
                      objects=list(objects), tierEvents=list(tier), dq=tuple(dq), slotMin=None, newIfvg=list(ifvg))


def bundle(out):
    a = [x for x in out.alerts if x.type == "alert"]
    return a[0].message.split("\n") if a else []


def conds(out):
    return sorted(c for x in out.alerts if x.type == "alertcondition" for c in x.classes)


A = liq(6901.25, 1, T.SRC_PD, lid=1)                           # PDH
B = liq(6905.00, 1, T.SRC_PW, lid=2)                           # PWH
C_ = liq(6840.00, -1, T.SRC_NYPM, lid=3)                       # NY PM L
D = liq(6910.00, 1, T.SRC_PM, lid=4)                           # PMH
MSG_A = "APEX DOL ▲ new target · NQ1! 1h · BSL 6901.25 · PDH formed 2026-01-20 · 1.8 ATR [L2] · not a trade signal"


# =====================================================================================================================
# M24: formatting parts and the item 12 words
# =====================================================================================================================
class TestParts(unittest.TestCase):
    def test_tf_r122(self):
        got = [SG.tf_r122(s) for s in (30, 60, 300, 3600, 14_400, 5_400, 86_400, 604_800, 2_628_003)]
        self.assertEqual(got, ["30s", "1m", "5m", "1h", "4h", "90m", "1D", "1W", "1M"])

    def test_dq_worst_ties(self):
        self.assertEqual(SG.dq_worst((0, 3, 0, 1, 1, 0)), 1)       # WARMING beats DEGRADED
        self.assertEqual(SG.dq_worst((0, 0, 0, 1, 1, 0)), 4)       # DEGRADED tie: the highest j
        self.assertEqual(SG.dq_worst((0, 3, 2, 1, 3, 0)), 2)       # BLOCKED first
        self.assertEqual(SG.dq_worst((0, 3, 0, 0, 3, 0)), 1)       # WARMING tie: the lowest j
        self.assertIsNone(SG.dq_worst((0, 0, 0, 0, 0, 1)))         # the feed never enters the alert suffix
        self.assertEqual(SG.dq_worst((0, 0, 0, 0, 0, 1), with_feed=True), 5)

    def test_dq_words(self):
        self.assertEqual(SG.dq_words(1, 3, 412, None), "○ warming 412/513 [L1]")
        self.assertEqual(SG.dq_words(1, 3, 600, 3), "○ volatility slots 3/5 sessions [L1]")
        self.assertEqual(SG.dq_words(1, 3, 600, 7), "○ volatility warming [L1]")
        self.assertEqual(SG.dq_words(2, 2, 9, None), "● non-standard chart: DOL off [L1]")
        self.assertEqual(SG.dq_words(3, 1, 9, None), "◐ event risk unknown [L1]")
        self.assertEqual(SG.dq_words(4, 1, 9, None), "◐ volume unavailable [L1]")
        self.assertEqual(SG.dq_words(4, 3, 98, None), "○ volume warming 98/99 [L1]")

    def test_formed_date_is_the_trading_date(self):
        """R-169: +6 h on the CME template, +7 h on FX, no shift otherwise; then the New York date (crypto: the UTC date)."""
        h = HOUR
        t = 1768946400000                                          # Tue 2026-01-20 17:00 NY (22:00 UTC)
        for ms, cme, fx, plain in ((t - 1, "2026-01-20", "2026-01-20", "2026-01-20"),
                                   (t, "2026-01-20", "2026-01-21", "2026-01-20"),
                                   (t + h - 1, "2026-01-20", "2026-01-21", "2026-01-20"),
                                   (t + h, "2026-01-21", "2026-01-21", "2026-01-20"),
                                   (t + 7 * h, "2026-01-21", "2026-01-21", "2026-01-21")):
            self.assertEqual((SG.fmt_date(ms, "CME"), SG.fmt_date(ms, "FX")), (cme, fx), ms)
            for tpl in ("CRYPTO", "EQUITY", None):
                self.assertEqual(SG.fmt_date(ms, tpl), plain, (ms, tpl))
        self.assertEqual((SG.fmt_date(t + 2 * h, "CRYPTO"), SG.fmt_date(t + 2 * h, None)), ("2026-01-21", "2026-01-20"))   # the UTC day
        self.assertEqual(SG.fmt_clock(t + h), "2026-01-20 18:00")  # class 13's clock is not shifted
        self.assertEqual(SG.fmt_date(None, "CME"), "n/a")
        with self.assertRaises(KeyError):
            SG.fmt_date(t, "NYSE")
        # in the lines: class 8, class 9 and the provisional sweep (the template of the run's symbol or input)
        x = liq(6901.25, 1, T.SRC_PD, lid=1, form=t + h)
        for tpl, d in (("CME", "2026-01-21"), ("FX", "2026-01-21"), ("CRYPTO", "2026-01-20"), (None, "2026-01-20")):
            st = SG.M24StateX()
            self.assertIn(f"PDH formed {d} ·", bundle(SG.m24_core(st, ain(1, x, tpl=tpl)))[0], tpl)
            self.assertIn(f"PDH formed {d} ·", bundle(SG.m24_core(st, ain(2, None, [ev(x, 8)], [x], tpl=tpl)))[0], tpl)
        live = T.M06Live()
        live.provSweepLive[1] = True
        for typ, pre, sel, d in (("futures", "CME_MINI", "Auto", "2026-01-21"), ("forex", "FX_IDC", "Auto", "2026-01-21"),
                                 ("crypto", "BINANCE", "Auto", "2026-01-20"), ("futures", "EUREX", "Auto", "2026-01-20"),
                                 ("crypto", "BINANCE", "CME", "2026-01-21")):
            st = SG.M24StateX()
            SG.m24_core(st, ain(1, x))
            ctx = types.SimpleNamespace(inputs=types.SimpleNamespace(provSweep=True, sessTemplate=sel), tfSec=300,
                                        sym=types.SimpleNamespace(ticker="X", mintick=0.25, type=typ, prefix=pre))
            es = types.SimpleNamespace(m24=st, m17=types.SimpleNamespace(bestUp=x, bestDn=None))
            self.assertIn(f"PDH formed {d} ·", SG.live_m24(ctx, es, None, live)[0].message, (typ, pre, sel))

    def test_alertcondition_texts_r139(self):
        self.assertEqual(sorted(SG.ALERTCOND), list(range(8, 16)))
        self.assertEqual(SG.ALERTCOND[9], ("APEX DOL target reached", "APEX DOL target reached · {{ticker}} "
                                           "{{interval}} · the target shown on the previous bar was traded through (a "
                                           "zone: entered) by one tick [L3] · not a trade signal"))
        self.assertEqual(SG.ALERTCOND[8][1], 'APEX DOL new target · {{ticker}} {{interval}} · side {{plot("DOL '
                         'side −1/0/+1 [K2·L4]")}} (1 above, -1 below) · price {{plot("DOL price [L1]")}} [L1] · '
                         'not a trade signal')
        for c, (title, msg) in SG.ALERTCOND.items():
            self.assertTrue(msg.startswith(title + " · {{ticker}} {{interval}} · "), c)
            self.assertTrue(msg.endswith(" · not a trade signal"), c)
            for w in ("edge", "BUY", "SELL", "formed"):
                self.assertNotIn(w, msg, c)

    def test_defaults_and_stale_shim(self):
        self.assertEqual(SG.alert_toggles(T.Inputs().alerts), {c: c == 9 for c in SG.CLASSES})   # stale map -> {9}
        self.assertEqual(SG.alert_toggles({8: True, 9: False}), {c: c == 8 for c in SG.CLASSES})


# =====================================================================================================================
# M24 classes
# =====================================================================================================================
class TestClass8(unittest.TestCase):
    def test_first_target_message(self):
        st = SG.M24StateX()
        out = SG.m24_core(st, ain(1, A))
        self.assertEqual(bundle(out), [MSG_A])
        self.assertEqual(out.alMask, 1)
        self.assertEqual(out.classMask, 1 << 7)                       # sutr_types bit (class − 1) for the engine
        self.assertEqual(out.ann8, (1, A.key()))
        self.assertEqual(out.levelKey, A.key())
        self.assertEqual(conds(out), [8])

    def test_na_atr_drops_distance(self):
        out = SG.m24_core(SG.M24StateX(), ain(1, A, atr=NaN))
        self.assertEqual(bundle(out), ["APEX DOL ▲ new target · NQ1! 1h · BSL 6901.25 · PDH formed 2026-01-20 [L1] · "
                                       "not a trade signal"])

    def test_sell_side_zone_word(self):
        z = liq(6853.5, -1, T.SRC_IMB, kind=T.KD_FVG_UP, lid=9, top=6853.5, bottom=6850.0)
        out = SG.m24_core(SG.M24StateX(), ain(1, z, close=6857.1))
        self.assertTrue(bundle(out)[0].startswith("APEX DOL ▼ new target · NQ1! 1h · SSL 6853.50 · BULL FVG formed "
                                                  "2026-01-20 · 1.8 ATR [L2]"), bundle(out))

    def test_toggle_off_keeps_alertcondition(self):
        out = SG.m24_core(SG.M24StateX(), ain(1, A, toggles={c: c == 9 for c in SG.CLASSES}))
        self.assertEqual(bundle(out), [])
        self.assertEqual(conds(out), [8])

    def test_same_target_not_repeated(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, A))
        for i in range(2, 30):
            self.assertEqual(SG.m24_core(st, ain(i, A)).alMask, 0, i)

    def test_r1_defers_return_within_10(self):
        st = SG.M24StateX()
        self.assertEqual(SG.m24_core(st, ain(1, A)).alMask, 1)
        self.assertEqual(SG.m24_core(st, ain(2, B)).alMask, 1)
        for i in range(3, 12):                                         # A fired at n = 1: held while n − 1 <= 10
            o = SG.m24_core(st, ain(i, A))
            self.assertEqual((o.alMask, o.alHeld), (0, 1), i)
            self.assertEqual(o.ann8, (1, B.key()))
        o = SG.m24_core(st, ain(12, A))
        self.assertEqual((o.alMask, o.alHeld), (1, 0))
        self.assertEqual(o.ann8, (1, A.key()))
        self.assertEqual(st.held[8], 9)

    def test_reset_on_bar_without_target(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, A))
        o = SG.m24_core(st, ain(2, None))
        self.assertIsNone(o.ann8)
        o = SG.m24_core(st, ain(3, A))                                 # a change again, held by R1 (n − 1 = 2)
        self.assertEqual((o.alMask, o.alHeld), (0, 1))
        o = SG.m24_core(st, ain(4, None))                              # no longer shown: never announced late
        self.assertEqual((o.alMask, o.alHeld), (0, 0))

    def test_r2_three_of_four_defers(self):
        st = SG.M24StateX()
        seq = [A, B, C_, D, D, D]
        got = [(o.alMask, o.alHeld) for o in (SG.m24_core(st, ain(i + 1, x)) for i, x in enumerate(seq))]
        self.assertEqual(got, [(1, 0), (1, 0), (1, 0), (0, 1), (0, 1), (1, 0)])


class TestClass9(unittest.TestCase):
    def _two(self, to):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, A, toggles={}))
        return SG.m24_core(st, ain(2, B, events=[ev(A, to)], toggles={9: True}))

    def test_point_traded_through(self):
        for to in (int(T.LiqState.REJECTED), int(T.LiqState.SWEPT)):
            out = self._two(to)
            self.assertEqual(bundle(out), ["APEX DOL ▲ target reached · NQ1! 1h · BSL 6901.25 · PDH formed 2026-01-20 "
                                           "· traded through [L3] · not a trade signal"])
            self.assertEqual(out.reach["dest"], to)
            self.assertEqual(out.alMask & 2, 2)

    def test_words_by_kind_r153(self):
        # R-144 / R-153: M17's hold ends on its price; a zone (FVG, OB) is entered, a point level or an opening gap is
        # traded through
        for kind, words in ((T.KD_BSL, "traded through"), (T.KD_RNG_H, "traded through"), (T.KD_GAP, "traded through"),
                            (T.KD_FVG_UP, "zone entered"), (T.KD_FVG_DN, "zone entered"), (T.KD_OB_UP, "zone entered"),
                            (T.KD_OB_DN, "zone entered")):
            x = liq(6901.25, 1, T.SRC_IMB, kind=kind)
            st = SG.M24StateX()
            SG.m24_core(st, ain(1, x, toggles={}))
            a = ain(2, B, toggles={9: True})
            a.hold = types.SimpleNamespace(reached=True, hitKey=x.key(), prevSide=1)
            line, = bundle(SG.m24_core(st, a))
            self.assertTrue(line.endswith(f"formed 2026-01-20 · {words} [L3] · not a trade signal"), line)

    def test_zone_midpoint(self):
        out = self._two(int(T.LiqState.CONSUMED))
        self.assertIn("· filled to its midpoint [L3] · not a trade signal", bundle(out)[0])

    def test_z4_crop_is_not_reached(self):
        out = self._two(int(T.LiqState.PARTIAL))
        self.assertEqual(out.alMask & 2, 0)
        self.assertIsNone(out.reach)
        self.assertEqual(bundle(out), [])

    def test_other_key_or_side_not_reached(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, A))
        o = SG.m24_core(st, ain(2, A, events=[ev(B, int(T.LiqState.REJECTED))]))
        self.assertEqual(o.alMask & 2, 0)

    def test_independent_of_class8(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, A))
        SG.m24_core(st, ain(2, B))                                     # B announced
        SG.m24_core(st, ain(3, A))                                     # A shown again, class 8 held (R1)
        o = SG.m24_core(st, ain(4, B, events=[ev(A, int(T.LiqState.REJECTED))]))
        self.assertEqual(o.alMask & 2, 2)                              # A reached although never re-announced

    def test_r2_drop_not_sent_later(self):
        st = SG.M24StateX()
        xs = [liq(6901.25 + k, 1, T.SRC_PD, lid=10 + k) for k in range(6)]
        SG.m24_core(st, ain(0, xs[0], toggles={9: True}))
        masks = []
        for k in range(1, 5):                                          # each bar reaches the previous bar's target
            o = SG.m24_core(st, ain(k, xs[k], events=[ev(xs[k - 1], 8)], toggles={9: True}))
            masks.append((o.alMask & 2, o.alHeld & 2))
        self.assertEqual(masks, [(2, 0), (2, 0), (2, 0), (0, 2)])
        o = SG.m24_core(st, ain(5, xs[5], toggles={9: True}))
        self.assertEqual((o.alMask & 2, o.alHeld & 2, bundle(o)), (0, 0, []))   # dropped, not sent late
        self.assertEqual(st.held[9], 1)


class TestLifeClasses(unittest.TestCase):
    def _bar(self, events, objs=(A, C_)):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, None, objects=objs))                    # the t−1 snapshot (R-92)
        return SG.m24_core(st, ain(2, None, events=events))

    def test_sweep_both_sides_order(self):
        o = self._bar([ev(C_, 8, rank=2), ev(A, 8, rank=1)])
        self.assertEqual(bundle(o), [
            "APEX ▲ liquidity sweep · NQ1! 1h · BSL 6901.25 · PDH formed 2026-01-20 · traded above and closed back "
            "below [L3] · not a trade signal",
            "APEX ▼ liquidity sweep · NQ1! 1h · SSL 6840.00 · NY PM L formed 2026-01-20 · traded below and closed back "
            "above [L3] · not a trade signal"])
        self.assertEqual(o.alMask, 4)

    def test_sweep_needs_rank_at_t_minus_1(self):
        self.assertEqual(self._bar([ev(A, 8, rank=None)]).alMask, 0)

    def test_reclaim_and_accept(self):
        o = self._bar([ev(A, 9), ev(C_, 10)])
        self.assertEqual(bundle(o), [
            "APEX ▲ reclaim · NQ1! 1h · BSL 6901.25 · PDH formed 2026-01-20 · closed back below after closing above "
            "[L3] · not a trade signal",
            "APEX ▼ accepted beyond · NQ1! 1h · SSL 6840.00 · NY PM L formed 2026-01-20 · 3 closes below [L3] · not a "
            "trade signal"])

    def test_one_selected_event_per_side(self):
        a2 = liq(6903.0, 1, T.SRC_PW, lid=7)
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, None, objects=(A, a2)))
        o = SG.m24_core(st, ain(2, None, events=[ev(a2, 9, rank=2), ev(A, 8, rank=1)]))
        self.assertEqual(o.alMask, 4)                                  # rank 1 (class 10) wins; no class 11 line

    def test_r1_key_scope(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(0, None, objects=(A,)))
        got = []
        for i in range(1, 14):
            o = SG.m24_core(st, ain(i, None, objects=(A,), events=[ev(A, 9)] if i in (1, 5, 11, 12) else []))
            got.append((i, o.alMask, o.alHeld))
        self.assertIn((1, 8, 0), got)
        self.assertIn((5, 0, 8), got)                                  # 5 − 1 <= 10: held, dropped
        self.assertIn((11, 0, 8), got)                                 # 11 − 1 = 10: still held
        self.assertIn((12, 8, 0), got)                                 # 12 − 1 = 11: fires


class TestClass13(unittest.TestCase):
    def test_window_once_and_tier_word(self):
        st = SG.M24StateX()
        e1 = T0 + 2 * HOUR + 20 * 60_000                               # bar 1 closes at T0 + 2h
        e2 = T0 + 2 * HOUR + 61 * 60_000
        tier = [(e1, int(T.EventTier.A_FOMC)), (e2, int(T.EventTier.A)), (e1, int(T.EventTier.B))]
        o = SG.m24_core(st, ain(1, None, tier=tier))
        self.assertEqual(bundle(o), ["APEX tier-A event ahead · NQ1! 1h · tier A-FOMC at 2026-01-21 11:20 NY [L1] · "
                                     "not a trade signal"])
        o = SG.m24_core(st, ain(2, None, tier=tier))
        self.assertEqual(bundle(o), ["APEX tier-A event ahead · NQ1! 1h · tier A at 2026-01-21 12:01 NY [L1] · not a "
                                     "trade signal"])
        self.assertEqual(bundle(SG.m24_core(st, ain(3, None, tier=tier))), [])

    def test_held_event_is_used_up(self):
        st = SG.M24StateX()
        st.recent.extend([frozenset({13})] * 3)
        e1 = T0 + 2 * HOUR + 10 * 60_000
        o = SG.m24_core(st, ain(1, None, tier=[(e1, int(T.EventTier.A))]))
        self.assertEqual((o.alMask, o.alHeld), (0, 32))
        o = SG.m24_core(st, ain(2, None, tier=[(e1, int(T.EventTier.A))]))
        self.assertEqual((o.alMask, o.alHeld), (0, 0))

    def test_not_gated_by_std(self):
        e1 = T0 + 2 * HOUR + 10 * 60_000
        o = SG.m24_core(SG.M24StateX(), ain(1, A, std=False, tier=[(e1, int(T.EventTier.A))]))
        self.assertEqual(conds(o), [13])


class TestClass14(unittest.TestCase):
    def test_transition_message_suffix(self):
        st = SG.M24StateX()
        o = SG.m24_core(st, ain(1, None, dq=(0, 0, 0, 1, 0, 0)))
        self.assertEqual(bundle(o), ["APEX data quality warning · NQ1! 1h · no current event list [L1] · not a trade "
                                     "signal" + SFX_EV])
        self.assertEqual(bundle(SG.m24_core(st, ain(2, None, dq=(0, 0, 0, 1, 0, 0)))), [])   # no new transition

    def test_recovery_gives_new_key(self):
        st = SG.M24StateX()
        dqs = [(0, 0, 0, 1, 0, 0), (0, 0, 0, 0, 0, 0), (0, 0, 0, 1, 0, 0)]
        outs = [SG.m24_core(st, ain(i + 1, None, dq=d)) for i, d in enumerate(dqs)]
        self.assertEqual([o.alMask for o in outs], [64, 0, 64])
        k1, k3 = outs[0].lines[0][2], outs[2].lines[0][2]
        self.assertEqual(k1, (14, 3, T0 + HOUR))
        self.assertEqual(k3, (14, 3, T0 + 3 * HOUR))

    def test_warming_to_degraded_and_price_feed_never(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, None, dq=(0, 0, 0, 0, 3, 0)))
        o = SG.m24_core(st, ain(2, None, dq=(1, 0, 0, 0, 1, 1)))
        self.assertEqual([ln[2][1] for ln in o.lines], [4])
        self.assertEqual(o.lines[0][3], "APEX data quality warning · NQ1! 1h · no volume data [L1] · not a trade "
                                        "signal · ◐ volume unavailable [L1]")

    def test_two_subsystems_by_j(self):
        o = SG.m24_core(SG.M24StateX(), ain(1, None, dq=(0, 0, 2, 1, 0, 0), std=False))
        self.assertEqual([ln[2][1] for ln in o.lines], [2, 3])
        self.assertTrue(all(ln[3].endswith(" · ● non-standard chart: DOL off [L1]") for ln in o.lines))


class TestToggles(unittest.TestCase):
    def test_json_keys(self):
        self.assertEqual(SG.alert_toggles({"8": True, "9": False}), SG.alert_toggles({8: True, 9: False}))
        self.assertTrue(SG.alert_toggles({"8": True})[8])


class TestClass15(unittest.TestCase):
    def test_latest_per_side(self):
        # R-156 (a): a gap absorbed on the same bar widened the record to 6886.75; the line keeps the dated gap's range
        z1 = types.SimpleNamespace(dir=-1, oBot=6880.0, oTop=6886.75, invBot=6880.0, invTop=6884.5, formT=FT)
        z0 = types.SimpleNamespace(dir=-1, invBot=6870.0, invTop=6872.0, formT=FT - HOUR)
        z2 = types.SimpleNamespace(dir=1, invBot=6820.0, invTop=6822.25, formT=FT)
        o = SG.m24_core(SG.M24StateX(), ain(1, None, ifvg=[z0, z2, z1]))
        self.assertEqual(bundle(o), [
            "APEX ▲ new iFVG · NQ1! 1h · 6880.00–6884.50 · gap formed 2026-01-20 · closed through [L3] · not a trade "
            "signal",
            "APEX ▼ new iFVG · NQ1! 1h · 6820.00–6822.25 · gap formed 2026-01-20 · closed through [L3] · not a trade "
            "signal"])
        self.assertEqual([ln[2] for ln in o.lines], [(15, 1, FT), (15, -1, FT)])


class TestBundleAndGating(unittest.TestCase):
    def test_order_and_suffix_every_line(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, A, objects=(A, C_), toggles={}))
        z = types.SimpleNamespace(dir=-1, invBot=6880.0, invTop=6884.5, formT=FT)
        o = SG.m24_core(st, ain(2, B, objects=(B, C_), events=[ev(A, 8), ev(C_, 9)], ifvg=[z],
                                dq=(0, 0, 0, 1, 0, 0)))
        lines = bundle(o)
        self.assertEqual([ln.split(" · ")[0] for ln in lines],
                         ["APEX DOL ▲ new target", "APEX DOL ▲ target reached", "APEX ▲ liquidity sweep",
                          "APEX ▼ reclaim", "APEX data quality warning", "APEX ▲ new iFVG"])
        self.assertTrue(all(ln.endswith(" · not a trade signal" + SFX_EV) for ln in lines))
        self.assertEqual(sum(1 for x in o.alerts if x.type == "alert"), 1)
        self.assertEqual(conds(o), [8, 9, 10, 11, 14, 15])
        for ln in lines:
            for w in ("edge", "BUY", "SELL", "%"):
                self.assertNotIn(w, ln)

    def test_r111_and_engine_flags(self):
        st = SG.M24StateX()
        o = SG.m24_core(st, ain(1, A, std=False, dq=(0, 0, 2, 0, 0, 0)))
        self.assertEqual(o.engMask, 1 | 64)                            # class 8 ran (bookkeeping), class 14 too
        self.assertEqual(o.alMask, 64)                                 # only 14 leaves the AND
        self.assertEqual(conds(o), [14])
        self.assertEqual(o.ann8, (1, A.key()))                         # R-127: announced on the engine flag
        self.assertIsNone(o.levelKey)
        o = SG.m24_core(st, ain(2, B, std=False, dq=(0, 0, 2, 0, 0, 0), events=[ev(A, 8)]))
        self.assertEqual((o.engMask, o.alMask, conds(o)), (7, 0, []))   # 8, 9 (A reached) and 10 (A swept, ranked)
        self.assertTrue(all(x.type != "alert" for x in o.alerts))

    def test_no_window_of_4_in_5_and_no_repeat_key(self):
        st = SG.M24StateX()
        xs = [liq(6900.0 + k, 1, T.SRC_PD, lid=20 + k) for k in range(12)]
        fires, keys = [], []
        for i in range(60):
            o = SG.m24_core(st, ain(i, xs[i % 12]))
            fires.append(o.engMask & 1)
            keys += [(i, ln[2]) for ln in o.lines]
        for j in range(len(fires) - 4):
            self.assertLessEqual(sum(fires[j:j + 5]), 3, j)
        for (i1, k1) in keys:
            self.assertFalse(any(k1 == k2 and 0 < i2 - i1 <= 10 for (i2, k2) in keys), (i1, k1))


class TestProvisional(unittest.TestCase):
    def _ctx(self, on):
        return types.SimpleNamespace(inputs=types.SimpleNamespace(provSweep=on, sessTemplate="Auto"), tfSec=300,
                                     sym=types.SimpleNamespace(ticker="MNQ1!", mintick=0.25, type="futures",
                                                               prefix="CME_MINI"))

    def _shown(self, x):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, x))
        return st

    def test_text_and_gate(self):
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, A))
        es = types.SimpleNamespace(m24=st, m17=types.SimpleNamespace(bestUp=A, bestDn=None))
        live = T.M06Live()
        live.provSweepLive[1] = True
        out = SG.live_m24(self._ctx(True), es, None, live)
        self.assertEqual([a.message for a in out], [
            "PROVISIONAL APEX DOL ▲ target traded through · MNQ1! 5m · BSL 6901.25 · PDH formed 2026-01-20 · bar not "
            "closed · live · provisional [L1] · not a trade signal"])
        self.assertEqual(out[0].freq, "once_per_bar")
        # R-153: a zone is entered
        z = liq(6901.25, 1, T.SRC_IMB, kind=T.KD_FVG_DN, lid=9, top=6905.0, bottom=6901.25)
        st = SG.M24StateX()
        SG.m24_core(st, ain(1, z))
        es = types.SimpleNamespace(m24=st, m17=types.SimpleNamespace(bestUp=z, bestDn=None))
        self.assertEqual([a.message for a in SG.live_m24(self._ctx(True), es, None, live)], [
            "PROVISIONAL APEX DOL ▲ target zone entered · MNQ1! 5m · BSL 6901.25 · BEAR FVG formed 2026-01-20 · bar not "
            "closed · live · provisional [L1] · not a trade signal"])
        es = types.SimpleNamespace(m24=self._shown(A), m17=types.SimpleNamespace(bestUp=A, bestDn=None))
        self.assertEqual(SG.live_m24(self._ctx(False), es, None, live), [])
        self.assertEqual(SG.live_m24(self._ctx(True), es, None, T.M06Live()), [])


# =====================================================================================================================
# M25 Clean "DOL only"
# =====================================================================================================================
def mk_ctx(n=40, close=100.0):
    rows = [{"openTime": T0 + i * HOUR, "closeTime": T0 + (i + 1) * HOUR, "open": close, "high": close + 1.0,
             "low": close - 1.0, "close": close, "volume": 10.0} for i in range(n)]
    return E.build_context(rows, {"symbol": "NQ", "tf": "60"}, True, None, E.Registry())


def mk_bo(i, shown=None, other=None, events=(), std=True, dq=None, ds=74, a=2.0):
    side = 0 if shown is None else int(shown.side)
    up = shown if side > 0 else other
    dn = shown if side < 0 else other
    m17 = M17OutX(bestUp=up, bestDn=dn, dsUp=ds, dsDn=ds, classicSide=side, classicTarget=shown)
    return T.BarOutputs(i=i, m02=T.M02Out(tr=a, atr14=a, atr100=a, atrE=a, lvr=0.0, uBl=a, tickVal=5.0, assetClass=1,
                                          tfGroupLe15=False),
                        m17=m17, m06=T.M06Out(events=list(events)), m21r=T.M21ResolveOut(k4On=False), m20=None,
                        m01=T.M01Out(warm=True, integInH=False, integShareH=0.0, dq=dict(dq or {}), stdChart=std))


class TestM25(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx()
        self.es = T.EngineState()
        self.es.m25 = V.init_m25(self.ctx)
        self.es.m04 = T.M04State()

    def step(self, bo):
        V.events_m25(self.ctx, self.es, T.BarView(self.ctx, bo.i), bo)
        return self.es.m25.disp

    def finish(self, i):
        bar = T.BarView(self.ctx, i)
        V.v1_m25(self.ctx, self.es, bar, None)
        V.v23_m25(self.ctx, self.es, bar, None)
        return V.drawings_m25(self.ctx, self.es)

    def test_point_level_line_and_label(self):
        p = liq(103.5, 1, T.SRC_PD, anchor=7)
        d = self.step(mk_bo(10, p))
        self.assertEqual(len(d["lines"]), 1)
        ln = d["lines"][0]
        self.assertEqual((ln["role"], ln["state"], ln["x1"], ln["x2"], ln["y1"], ln["style"], ln["width"],
                          ln["colour"]), ("target", "target", 7, 30, 103.5, "dashed", 2, "#00C853"))
        self.assertEqual(d["boxes"], [])
        lab = d["labels"][0]
        self.assertEqual((lab["role"], lab["x"], lab["y"]), ("dolLabel", 30, 103.5))
        self.assertEqual(lab["text"], "DOL ▲ PDH\n1.8 ATR away [L2] · Draw Score 74/100 (nearness vs recent "
                                      "targets, not a chance) [K2·L4]\nnot a trade signal")     # R-146, R-147
        tt = lab["tooltip"]
        self.assertNotIn("%", tt)
        for s in (V.TT_R107, V.TT_R94, V.TT_R115, "Not a trade signal.", V.TT_R109.format(n=74)):
            self.assertIn(s, tt)
        self.assertNotIn(V.TT_ZONE, tt)

    def test_k4_pot_line_bucket_edge(self):
        # ARCH §13 item 5 line 3: "Est(<H>) <p> ±<h> [K4·L4]" under k4On for the bucket b(clamp(d, 0.25, 6)); the
        # bucket edge is an R-72 operator: d = 1.75 - 3e-10 is bucket 4 under tv9 and 3 under raw
        e = 3e-10
        for mode, want in (("tv9", 4), ("raw", 3)):
            calls = []

            def k4_half(es, outcome, b, p):
                calls.append(b)
                return 0.06

            rows = [{"openTime": T0 + i * HOUR, "closeTime": T0 + (i + 1) * HOUR, "open": 100.0, "high": 101.0,
                     "low": 99.0, "close": 100.0, "volume": 10.0} for i in range(40)]
            ctx = E.build_context(rows, {"symbol": "NQ", "tf": "60"}, True, None,
                                  E.Registry(overrides={"sutr_calibration": types.SimpleNamespace(k4_half=k4_half)}))
            ctx.scenario = dict(ctx.scenario or {}, m25_compare=mode)
            es = T.EngineState()
            es.m25 = V.init_m25(ctx)
            es.m04 = T.M04State()
            bo = mk_bo(20, liq(100.0 + 2.0 * (1.75 - e)))
            bo.m17.pDispUp = 0.64
            bo.m21r = T.M21ResolveOut(k4On=True)
            V.events_m25(ctx, es, T.BarView(ctx, 20), bo)
            self.assertEqual(calls, [want], mode)
            text = es.m25.disp["labels"][0]["text"].split("\n")
            self.assertEqual(text[2], f"Est({ctx.H}) 64% ±6 [K4·L4]", mode)
            self.assertEqual(text[-1], "not a trade signal", mode)
        bo.m21r = T.M21ResolveOut(k4On=False)                 # k4 off: no PoT line, no read
        calls.clear()
        V.events_m25(ctx, es, T.BarView(ctx, 21), bo)
        self.assertEqual(calls, [])
        for w in ("Est(", "PoT", "%"):
            self.assertNotIn(w, es.m25.disp["labels"][0]["text"])

    def test_ds_warming_and_sell_zone(self):
        z = liq(98.0, -1, T.SRC_IMB, kind=T.KD_FVG_UP, top=98.0, bottom=96.0, anchor=3)
        d = self.step(mk_bo(10, z, ds=None))
        self.assertEqual(d["lines"], [])
        bx = d["boxes"][0]
        self.assertEqual((bx["role"], bx["left"], bx["right"], bx["top"], bx["bottom"], bx["transp"], bx["style"],
                          bx["colour"]), ("targetZone", 3, 30, 98.0, 96.0, 92, "dashed", "#FF1744"))
        self.assertEqual(d["labels"][0]["text"],
                         "DOL ▼ BULL FVG\n1.0 ATR away [L2] · DS — (rank warms up)\nnot a trade signal")
        self.assertIn(V.TT_ZONE, d["labels"][0]["tooltip"])

    def test_no_target_label(self):
        d = self.step(mk_bo(10, None))
        self.assertEqual([(o["role"], o["text"], o["x"], o["y"]) for o in d["labels"]],
                         [("dolNone", "DOL: no target within 6 ATR [L2]", 30, 100.0)])
        self.assertEqual((d["lines"], d["boxes"]), ([], []))

    def test_r111_notice_only(self):
        d = self.step(mk_bo(10, liq(103.5), std=False))
        self.assertEqual([(o["role"], o["text"]) for o in d["labels"]],
                         [("nonStandard", "● non-standard chart: DOL off; use standard candles or bars [L1]")])
        self.assertEqual((d["lines"], d["boxes"]), ([], []))
        self.ctx.inputs.show = {"path": True, "cone": True, "otherTarget": True}
        dr = self.finish(10)
        self.assertEqual(dr.polylines, [])

    def test_dq_line_in_clean(self):
        d = self.step(mk_bo(10, liq(103.5), dq={"events": 1}))
        self.assertEqual(d["labels"][0]["text"].split("\n")[-2:], ["◐ event risk unknown [L1]", "not a trade signal"])

    def test_reached_three_engine_bars(self):
        a, b = liq(103.5, 1, lid=1), liq(105.0, 1, T.SRC_PW, lid=2)
        self.step(mk_bo(10, a))
        texts = []
        for i, evs in ((11, [ev(a, 8)]), (12, []), (13, []), (14, [])):
            texts.append(self.step(mk_bo(i, b, events=evs))["labels"][0]["text"])
        self.assertEqual(["Reached ✓ [L1]" in t for t in texts], [True, True, True, False])
        self.assertTrue(texts[0].endswith("Reached ✓ [L1]\nnot a trade signal"))

    def test_z4_crop_no_reached(self):
        a = liq(103.5, 1, lid=1)
        self.step(mk_bo(10, a))
        t = self.step(mk_bo(11, a, events=[ev(a, int(T.LiqState.PARTIAL))]))["labels"][0]["text"]
        self.assertNotIn("Reached", t)

    def test_end_state_default_and_toggles(self):
        a, o = liq(103.5, 1, lid=1), liq(97.0, -1, T.SRC_PD, lid=2)
        self.step(mk_bo(10, a, other=o))
        dr = self.finish(10)
        roles = sorted(x["role"] for k in ("lines", "boxes", "labels") for x in getattr(dr, k))
        self.assertEqual(roles, ["dolLabel", "target"])
        self.assertEqual(dr.polylines, [])
        self.assertFalse(any("BUY" in x["text"] or "SELL" in x["text"] for x in dr.labels))
        self.assertEqual(V.object_counts(self.es.m25), {"labels": 1, "lines": 1, "boxes": 0, "polylines": 0})
        self.ctx.inputs.show = {"otherTarget": True, "path": True}
        self.step(mk_bo(10, a, other=o))
        dr = self.finish(10)
        other = [x for x in dr.lines if x.get("state") == "other"]
        self.assertEqual((len(other), other[0]["transp"], other[0]["side"]), (1, 60, -1))
        self.assertEqual([(p["role"], p["colour"], p["style"], p["width"], len(p["points"])) for p in dr.polylines],
                         [("path", "#8A8F98", "dotted", 2, int(self.ctx.H) + 1)])
        pe = [x for x in dr.labels if x["role"] == "pathEnd"]
        self.assertEqual(pe[0]["text"], "no-drift scenario · not a forecast")
        self.assertEqual((pe[0]["x"], pe[0]["y"]), (10 + int(self.ctx.H), 100.0))

    def test_live_provisional_line(self):
        self.ctx.inputs.provSweep = True
        self.step(mk_bo(10, liq(103.5)))
        self.ctx.confirmed[-1] = False
        dr = self.finish(len(self.ctx.close) - 1)
        self.assertEqual(dr.labels[0]["text"].split("\n")[-2:], ["live · provisional", "not a trade signal"])
        self.assertIn(V.TT_PROV, dr.labels[0]["tooltip"])

    def test_live_tag_words_by_kind(self):
        # once the unconfirmed bar is one tick beyond the shown price: R-153 for a zone, R-156 (b) for a point level
        self.ctx.inputs.provSweep = True
        self.ctx.confirmed[-1] = False
        for z, words in ((liq(103.5, 1, T.SRC_IMB, kind=T.KD_FVG_DN, top=106.0, bottom=103.5), "Zone entered"),
                         (liq(103.5, 1, T.SRC_PD), "Traded through")):
            for look in ("APEX", "Classic (v1 style)"):
                self.ctx.inputs.look = look
                self.es.m24, self.es.m17 = None, None
                self.step(mk_bo(10, z))
                self.es.m24 = types.SimpleNamespace(prevShown={"side": 1, "key": z.key()})
                self.es.m17 = types.SimpleNamespace(bestUp=z, bestDn=None)
                for hi, want in ((103.5, "live · provisional"), (103.75, words + " · live · provisional")):
                    self.ctx.high[-1] = hi
                    self.assertIn(want, self.finish(len(self.ctx.close) - 1).labels[0]["text"].split("\n"), (look, hi))

    def test_classic_words_while_the_rank_warms_up(self):
        self.ctx.inputs.look = "Classic (v1 style)"                          # R-156 (e)
        self.step(mk_bo(10, liq(103.5, 1, T.SRC_PD), ds=None))
        self.assertEqual(self.finish(10).labels[0]["text"].split("\n")[1], "Draw Score — (rank warms up)")

    def texts_r165(self, look, target, k4, not_t=False):
        """The label's lines on an unconfirmed bar with an outcome, a data-quality and two settings warnings due."""
        self.ctx.inputs.look, self.ctx.inputs.provSweep = look, True
        self.ctx.hNote = "x"
        self.es.m25 = V.init_m25(self.ctx)
        a = liq(103.5, 1, lid=1)
        self.step(mk_bo(10, a))
        bo = mk_bo(11, target, events=[ev(a, 8)], dq={"events": 1})
        p3, V.pot_line = V.pot_line, lambda *x: "Est(60) 71% ±6 [K4·L4]" if k4 else ""
        sd, V._shown_ds = V._shown_ds, (lambda *x: (74, False)) if not_t else V._shown_ds
        try:
            self.step(bo)
        finally:
            V.pot_line, V._shown_ds = p3, sd
        self.ctx.confirmed[-1] = False
        return self.finish(len(self.ctx.close) - 1).labels[0]["text"].split("\n")

    def test_classic_label_lines_r165(self):
        # R-165 (d): Draw Score always, line 3 below it (both forms), outcome, live tag; no quality line, no warnings
        b, look = liq(105.0, 1, T.SRC_PW, lid=2), "Classic DOL look"
        head = ["Target: PWH", "Draw Score 74/100 (nearness, not a chance) [K2·L4]"]
        tail = ["Reached ✓ [L1]", "live · provisional", "not a trade signal"]
        self.assertEqual(self.texts_r165(look, b, True), head + ["Est(60) 71% ±6 [K4·L4]"] + tail)
        self.setUp()
        self.assertEqual(self.texts_r165(look, b, False), head + tail)
        self.setUp()
        self.assertEqual(self.texts_r165(look, b, True, not_t=True), head + [V.NOT_T] + tail)
        self.setUp()
        got = self.texts_r165("APEX", b, True)                            # the APEX label keeps its lines
        self.assertEqual((got[2:6], len(got)), (["Est(60) 71% ±6 [K4·L4]"] + tail[:2] + ["◐ event risk unknown [L1]"], 8))

    def test_no_target_label_lines_r165(self):
        # R-165 (e): below the grey text only the outcome line, in both looks
        for look in ("APEX", "Classic DOL look"):
            self.setUp()
            self.assertEqual(self.texts_r165(look, None, False), ["DOL: no target within 6 ATR [L2]", "Reached ✓ [L1]"])

    def test_hold_sentence_r147_r169(self):
        # R-147's hold sentence as the script prints it: "bar" for one bar, LOCK's own words, dates with the year
        import sutr_ranking as RK
        end = {"BALANCED": ", or until another target is much nearer for 2 bars in a row (≈ 2h) [L1].",
               "FAST": ", or until another target is much nearer for 1 bar in a row (≈ 1h) [L1].", "LOCK": " (LOCK mode) [L1]."}
        for mode, tail in end.items():
            self.setUp()
            self.ctx.mode = int(T.Mode[mode])
            x = liq(103.5)
            bo = mk_bo(10, x)
            bo.m17.hold = RK.HoldOut(target=x, side=1, why=RK.DW_FIRST, startB=10, startN=1)
            self.step(bo)
            tt = self.es.m25.disp["labels"][0]["tooltip"]
            self.assertIn("6.6 ATR away" + tail, tt, mode)
            self.assertRegex(tt, r"Shown since \w{3} \d\d Jan 2026 \d\d:\d\d NY \(")
            self.assertRegex(tt, r"formed \w{3} \d\d Jan 2026 \d\d:\d\d NY \[L1\]")

    def test_live_provisional_order_item5(self):
        # item 5 order: ..., "Reached ✓ [L1]", "live · provisional", the data-quality line, ..., "not a trade signal"
        self.ctx.inputs.provSweep = True
        a, b = liq(103.5, 1, lid=1), liq(105.0, 1, T.SRC_PW, lid=2)
        self.step(mk_bo(10, a))
        self.step(mk_bo(11, b, events=[ev(a, 8)], dq={"events": 1}))
        self.ctx.confirmed[-1] = False
        dr = self.finish(len(self.ctx.close) - 1)
        self.assertEqual(dr.labels[0]["text"].split("\n")[2:], ["Reached ✓ [L1]", "live · provisional",
                                                                "◐ event risk unknown [L1]", "not a trade signal"])


if __name__ == "__main__":
    unittest.main()
