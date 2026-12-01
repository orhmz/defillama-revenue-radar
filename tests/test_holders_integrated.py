import unittest
from test_holders_preview import NOW
from radar.holders_integrated import evaluate
class IntegratedTests(unittest.TestCase):
    def setUp(self):
        self.row={"id":"1","current_7d_usd":20000,"previous_7d_usd":10000,"flags":[],"rolling":{"total30d":30000}}
    def test_missing_not_inflated(self):
        r=evaluate(self.row,{"protocol_id":"1"},NOW)
        self.assertEqual(r["assessment"]["score"],20)
        self.assertEqual(r["assessment"]["coverage_pct"],20)
        self.assertFalse(r["notification_eligible"])
    def test_cross_protocol(self):
        with self.assertRaises(ValueError):
            evaluate(self.row,{"protocol_id":"2"},NOW)
    def test_invalid_market(self):
        r=evaluate(self.row,{"protocol_id":"1","identity":{},"market":{}},NOW)
        self.assertIn("market",r["errors"])
        self.assertEqual(r["assessment"]["score"],20)
    def test_reviewed_mechanism(self):
        r=evaluate(self.row,{"protocol_id":"1","mechanism":{"kind":"buyback","funding":"real_revenue","identity_verified":True,"official_source":"fixture","execution_reference":"fixture","execution_independently_reviewed":True,"automatic":True}},NOW)
        self.assertEqual(r["assessment"]["score"],45)
