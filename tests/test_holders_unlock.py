import unittest
from datetime import date
from radar.holders_unlock import assess_unlock
class UnlockTests(unittest.TestCase):
    def setUp(self):
        self.today=date(2026,12,1)
        self.r={"identity_verified":True,"source":"fixture","coverage_complete":True,"circulating_supply":1000000,"as_of":"2026-12-01","coverage_end":"2027-03-15","events":[]}
    def test_complete_empty(self):
        self.assertEqual(assess_unlock(self.r,self.today)["unlock_90d_pct"],0)
    def test_incomplete(self):
        self.r["coverage_complete"]=False
        self.assertIsNone(assess_unlock(self.r,self.today)["tokenomics_factor"])
    def test_dilution(self):
        self.r["events"]=[{"id":"a","date":"2027-01-01","tokens":100000},{"id":"b","date":"2027-02-15","tokens":50000}]
        result=assess_unlock(self.r,self.today)
        self.assertEqual(result["unlock_60d_pct"],10)
        self.assertEqual(result["unlock_90d_pct"],15)
        self.assertEqual(result["tokenomics_factor"],0)
    def test_duplicate(self):
        e={"id":"a","date":"2027-01-01","tokens":100000}
        self.r["events"]=[e,e]
        self.assertEqual(assess_unlock(self.r,self.today)["status"],"unknown")
    def test_short_coverage(self):
        self.r["coverage_end"]="2027-01-01"
        self.assertEqual(assess_unlock(self.r,self.today)["status"],"unknown")
