import unittest
from datetime import datetime, timezone
from radar.holders_dex import market

class MalformedMarketTests(unittest.TestCase):
    def test_malformed_pairs_are_skipped_and_unknown_volume_preserved(self):
        address="0x"+"1"*40
        identity={"verified":True,"source":"fixture","chain_id":1,"address":address}
        good={"chainId":"ethereum","baseToken":{"address":address},"liquidity":{"usd":100},"volume":"invalid"}
        pairs=[None,42,{"chainId":"ethereum","baseToken":None},
               {**good,"liquidity":"invalid"},good]
        result=market(identity,None,fetcher=lambda _:pairs,clock=lambda:datetime(2026,12,2,tzinfo=timezone.utc),raw=True)
        self.assertEqual(result["liquidity"],100)
        self.assertIsNone(result["volume_24h"])

    def test_no_valid_pool_fails_closed(self):
        identity={"verified":True,"source":"fixture","chain_id":1,"address":"0x"+"1"*40}
        with self.assertRaises(ValueError):
            market(identity,None,fetcher=lambda _:[None,42],raw=True)
