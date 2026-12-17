import unittest
from radar.holders_mechanism import assess_mechanism
class MechanismTests(unittest.TestCase):
    def setUp(self):
        self.r={"kind":"buyback_burn","funding":"real_revenue","official_source":"fixture","identity_verified":True,"execution_reference":"fixture","execution_independently_reviewed":True,"automatic":True}
    def test_reviewed(self):
        self.assertEqual(assess_mechanism(self.r)["mechanism_factor"],1)
        self.assertFalse(assess_mechanism(self.r)["notification_eligible"])
    def test_emissions(self):
        self.r["funding"]="emissions"
        self.assertIsNone(assess_mechanism(self.r)["mechanism_factor"])
    def test_treasury(self):
        self.r["funding"]="treasury_reserves"
        self.assertIsNone(assess_mechanism(self.r)["mechanism_factor"])
    def test_document_only(self):
        self.r["execution_independently_reviewed"]=False
        self.assertEqual(assess_mechanism(self.r)["status"],"documented_unconfirmed")
    def test_wrong_identity(self):
        self.r["identity_verified"]=False
        self.assertEqual(assess_mechanism(self.r)["status"],"unverified")
