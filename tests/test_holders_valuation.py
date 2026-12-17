import unittest
from radar.holders_valuation import valuation

class ValuationTests(unittest.TestCase):
    def test_verified(self):
        r=valuation(30000,1000000,2000000,identity_verified=True)
        self.assertAlmostEqual(r["mc_yield_pct"],36.5)
        self.assertAlmostEqual(r["fdv_yield_pct"],18.25)
    def test_unverified(self):
        self.assertIsNone(valuation(30000,1000000,identity_verified=False)["mc_yield_pct"])
    def test_missing(self):
        self.assertIsNone(valuation(None,1000000,identity_verified=True)["mc_yield_pct"])
    def test_zero_denominator(self):
        self.assertIsNone(valuation(30000,0,identity_verified=True)["mc_yield_pct"])
    def test_zero_revenue(self):
        self.assertEqual(valuation(0,1000000,identity_verified=True)["mc_yield_pct"],0)
