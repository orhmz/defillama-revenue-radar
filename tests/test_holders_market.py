import unittest
from datetime import datetime,timezone
from radar.holders_market import assess_market

class MarketTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,1,12,tzinfo=timezone.utc)
        self.expected={"verified":True,"source":"official fixture","chain_id":1,"address":"0x"+"ab"*20}
        self.observed={"source":"market fixture","chain_id":1,"address":"0x"+"ab"*20,"currency":"USD","observed_at":"2026-12-01T10:00:00+00:00","market_cap":1000000,"fdv":2000000}
    def test_valid(self):
        self.assertAlmostEqual(assess_market(self.expected,self.observed,30000,self.now)["fdv_yield_pct"],18.25)
    def test_stale(self):
        self.observed["observed_at"]="2026-11-30T10:00:00+00:00"
        with self.assertRaises(ValueError):
            assess_market(self.expected,self.observed,30000,self.now)
    def test_wrong_chain(self):
        self.observed["chain_id"]=2
        with self.assertRaises(ValueError):
            assess_market(self.expected,self.observed,30000,self.now)
    def test_missing(self):
        self.observed["fdv"]=None
        self.assertIsNone(assess_market(self.expected,self.observed,30000,self.now)["fdv_yield_pct"])
    def test_inconsistent(self):
        self.observed["fdv"]=1
        with self.assertRaises(ValueError):
            assess_market(self.expected,self.observed,30000,self.now)
