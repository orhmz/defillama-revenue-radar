import unittest
from datetime import datetime,timezone
from radar.holders_dex import market

class DexTests(unittest.TestCase):
    def setUp(self):
        self.address="0x"+"ab"*20
        self.expected={"verified":True,"source":"official fixture","chain_id":1,"address":self.address}
        self.pair={"chainId":"ethereum","baseToken":{"address":self.address},"liquidity":{"usd":50000},"volume":{"h24":20000},"marketCap":1000000,"fdv":2000000}
    def run_market(self,pairs):
        return market(self.expected,30000,fetcher=lambda url:pairs,clock=lambda:datetime(2026,12,1,tzinfo=timezone.utc))
    def test_valid(self):
        r=self.run_market([self.pair])
        self.assertAlmostEqual(r["fdv_yield_pct"],18.25)
        self.assertFalse(r["notification_eligible"])
    def test_wrong_chain(self):
        self.pair["chainId"]="base"
        with self.assertRaises(ValueError):
            self.run_market([self.pair])
    def test_wrong_contract(self):
        self.pair["baseToken"]["address"]="0x"+"cd"*20
        with self.assertRaises(ValueError):
            self.run_market([self.pair])
    def test_largest_pool(self):
        r=self.run_market([self.pair,{**self.pair,"liquidity":{"usd":100000}}])
        self.assertEqual(r["liquidity"],100000)
    def test_unsupported_chain(self):
        self.expected["chain_id"]=999999
        with self.assertRaises(ValueError):
            self.run_market([self.pair])
    def test_missing_fdv(self):
        self.pair.pop("fdv")
        self.assertIsNone(self.run_market([self.pair])["fdv_yield_pct"])
