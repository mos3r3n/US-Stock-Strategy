"""Unit tests for the data interface, the execution switches and the config checks.

    python3 -m unittest discover tests        (about 30 seconds)

Each simulation switch is tested on a small synthetic price path where the expected fill / exit is known exactly,
and the defaults are tested to reproduce the policy in use. A switch that silently did nothing would fail here."""
import json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
from usstrat.data import load, dividends
from usstrat import execution, portfolio as PF, pit
from trainer import schema

_FR = None
def prices():
    global _FR
    if _FR is None: _FR = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))[1]
    return _FR

V3 = json.load(open(os.path.join(ROOT, 'policy.json'))); V4 = json.load(open(os.path.join(ROOT, 'policy_v4.json')))
BASE = dict(entry_a=0.5, tp_b=1.0, sl_c=3.0, hold=63, tp_fixed=0.05, sl_fixed=0.04)

def path(rows, start='2024-01-01'):
    """Synthetic daily bars: rows = [(O, H, L, C), ...]; the first row is the decision day."""
    idx = pd.bdate_range(start, periods=len(rows))
    O, H, L, C = zip(*rows)
    return pd.DataFrame({'O': O, 'H': H, 'L': L, 'C': C}, index=idx)

def limit(sg=0.01, a=0.5, days=5, close=100.0):
    return close * np.exp(-a * sg * np.sqrt(days))

def sim(P, a='2019-01-02', b='2020-12-31'):
    return PF.simulate(prices(), pd.Timestamp(a), pd.Timestamp(b), capital=90000.0, PR=P, rule=P['exclude_rule'], select=P['select'],
                       weekly_k=P['weekly_k'], monthly_max=P['monthly_max'])

class DataInterface(unittest.TestCase):
    def test_dividends_from_adjustment_factor(self):
        dv = dividends(prices()['MSFT']).loc['2024']
        self.assertEqual([str(d.date()) for d in dv.index], ['2024-02-14', '2024-05-15', '2024-08-15', '2024-11-21'])
        self.assertAlmostEqual(float(dv.sum()), 0.75 * 3 + 0.83, places=2)

    def test_no_dividends_for_non_payer(self):
        self.assertEqual(len(dividends(prices()['AMZN'])), 0)

    def test_split_adjusted_prices_are_consistent(self):
        d = prices()['NVDA']; f = d.C / d.Craw
        L, H = d.L / f, d.H / f
        self.assertTrue(((L <= d.Craw * (1 + 1e-6)) & (H >= d.Craw * (1 - 1e-6))).all())

class ExecutionSwitches(unittest.TestCase):
    def setUp(self):
        self.B = limit()

    def test_fill_buffer(self):
        d = path([(100, 100, 100, 100), (100, 100, self.B, 100)] + [(100, 100, 99.5, 100)] * 70)
        self.assertNotIn(execution.track(d, d.index[0], 0.01, BASE)['status'], ('未成交', '挂单中'))
        self.assertIn(execution.track(d, d.index[0], 0.01, dict(BASE, fill_buffer=0.001))['status'], ('未成交', '挂单中'))

    def test_stop_slip(self):
        B = self.B; sl = B * (1 - 0.04)
        d = path([(100, 100, 100, 100), (B, B, B, B), (B, B, sl * 0.99, sl * 0.995)] + [(B, B, B, B)] * 70)
        r0 = execution.track(d, d.index[0], 0.01, BASE); r1 = execution.track(d, d.index[0], 0.01, dict(BASE, stop_slip=0.005))
        self.assertEqual(r0['status'], '止损'); self.assertAlmostEqual(r1['exit'] / r0['exit'], 0.995)

    def test_fill_day_exits(self):
        B = self.B
        # fill day touches the take profit (+5%) but not the stop
        d = path([(100, 100, 100, 100), (100, B * 1.06, B, B * 1.05)] + [(B, B * 1.01, B * 0.99, B)] * 70)
        self.assertNotEqual(execution.track(d, d.index[0], 0.01, BASE)['exit_date'], d.index[1])                 # in use: no TP on the fill day
        r = execution.track(d, d.index[0], 0.01, dict(BASE, fill_day_exits='both'))
        self.assertEqual((r['status'], r['exit_date']), ('止盈', d.index[1]))
        # fill day touches the stop
        d2 = path([(100, 100, 100, 100), (B, B, B * 0.95, B * 0.96)] + [(B, B * 1.01, B * 0.99, B)] * 70)
        self.assertEqual(execution.track(d2, d2.index[0], 0.01, BASE)['exit_date'], d2.index[1])                # in use: stop on the fill day
        self.assertNotEqual(execution.track(d2, d2.index[0], 0.01, dict(BASE, fill_day_exits='none'))['exit_date'], d2.index[1])

    def test_defaults_reproduce_policy_in_use(self):
        E0, P0, _ = sim(V3)
        E1, P1, _ = sim(dict(V3, exec_prices='adjusted', fill_day_exits='sl', fill_buffer=0, stop_slip=0, apply_cash_spread=False))
        pd.testing.assert_series_equal(E0.equity, E1.equity)

    def test_exec_prices_split_credits_dividends(self):
        E0, _, _ = sim(V3); E1, P1, _ = sim(dict(V3, exec_prices='split'))
        self.assertGreater(E1.attrs['dividends'], 0); self.assertEqual(E0.attrs.get('dividends', 0), 0)
        # fills happen on as-traded prices: a lot's buy price is no higher than that day's as-traded high
        fr = prices(); p = P1.iloc[0]; d = fr[p.s]; f = d.C / d.Craw
        self.assertLessEqual(p.buy, float((d.H / f).loc[p.fill_date]) + 1e-9)

    def test_cash_spread(self):
        E0, _, _ = sim(V3); E1, _, _ = sim(dict(V3, apply_cash_spread=True))
        self.assertLess(E1.attrs['interest'], E0.attrs['interest'])

class PointInTime(unittest.TestCase):
    def test_v4_lists_reproducible(self):
        S = pit.schedule(prices(), V4['pit_rule'], V4['cats'], range(2015, 2027))
        self.assertEqual([e['picks'] for e in S], [e['picks'] for e in V4['picks_schedule']])

class ConfigChecks(unittest.TestCase):
    def test_unknown_parameter_suggests_name(self):
        self.assertIn('slot_mult', schema.check('slot_multi'))

    def test_invalid_choice(self):
        self.assertIsNotNone(schema.check('regime', 'halff'))
        self.assertIsNone(schema.check('exec_prices', 'split'))

    def test_every_policy_field_documented(self):
        for P in (V3, V4):
            for k in P: self.assertIsNotNone(schema.find(k), k)

if __name__ == '__main__':
    unittest.main()
