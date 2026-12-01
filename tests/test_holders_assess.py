import unittest
from radar.holders_assess import assess

class AssessTests(unittest.TestCase):
    def test_momentum_only(self):
        r=assess({"current_7d_usd":20000,"previous_7d_usd":10000})
        self.assertEqual(r["score"],20)
        self.assertEqual(r["coverage_pct"],20)
    def test_missing(self):
        self.assertEqual(assess({"current_7d_usd":20000,"previous_7d_usd":None})["coverage_pct"],0)
    def test_concentration(self):
        self.assertEqual(assess({"current_7d_usd":20000,"previous_7d_usd":10000,"flags":["concentrated_latest_day"]})["score"],10)
    def test_zero_baseline(self):
        self.assertEqual(assess({"current_7d_usd":20000,"previous_7d_usd":0})["coverage_pct"],0)
