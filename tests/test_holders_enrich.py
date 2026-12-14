import unittest
from radar.holders_enrich import enrich
from test_holders_preview import NOW

class EnrichTests(unittest.TestCase):
    def setUp(self):
        self.row={"id":"1","chains":["Ethereum"],"current_7d_usd":20000,"previous_7d_usd":10000,"rolling":{"total30d":100000}}
        self.identity={"verified":True,"chain_id":1,"address":"0x"+"1"*40,"source":"fixture"}
        self.registry={"1":{"protocol_id":"1","reviewed":True,"protocol_chain":"Ethereum","identity":self.identity}}
    def fetch(self,identity,revenue,**kwargs):
        self.assertEqual(identity,self.identity)
        self.assertEqual(revenue,100000)
        self.assertTrue(kwargs["raw"])
        return {"chain_id":1,"address":identity["address"],"source":"fixture","currency":"USD","observed_at":NOW.isoformat(),"fdv":2000000,"market_cap":1000000,"liquidity":100000,"volume_24h":25000,"liquidity_scope":"largest matching pool only","volume_scope":"selected pool only","timestamp_type":"retrieval_time_not_provider_quote_time"}
    def test_reviewed(self):
        result=enrich(self.row,self.registry,NOW,self.fetch)
        self.assertIn("market",result["details"])
        self.assertEqual(result["details"]["market"]["liquidity_scope"],"largest matching pool only")
        self.assertEqual(result["details"]["market"]["volume_scope"],"selected pool only")
        self.assertEqual(result["details"]["market"]["timestamp_type"],"retrieval_time_not_provider_quote_time")
        self.assertFalse(result["notification_eligible"])
    def test_wrong_chain(self):
        self.registry["1"]["protocol_chain"]="Base"
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("market_fetch",result["errors"])
    def test_missing(self):
        result=enrich(self.row,{},NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertNotIn("market",result["details"])
    def test_failure(self):
        def fail(*a,**k):
            raise OSError("offline")
        result=enrich(self.row,self.registry,NOW,fail)
        self.assertIn("market_fetch",result["errors"])
        self.assertFalse(result["notification_eligible"])

    def test_cross_network_identity(self):
        self.identity["chain_id"]=8453
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("market_fetch",result["errors"])
    def test_unsupported_network(self):
        self.identity["chain_id"]=999999
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("market_fetch",result["errors"])
    def test_missing_coverage_explicit(self):
        result=enrich(self.row,{},NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("market_fetch",result["errors"])

    def test_malformed_registry_record(self):
        result=enrich(self.row,{"1":"invalid"},NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("Malformed",result["errors"]["market_fetch"])
        self.assertFalse(result["notification_eligible"])

    def test_invalid_chain_coverage(self):
        self.row["chains"]=None
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("Invalid protocol chain coverage",result["errors"]["market_fetch"])

    def test_unsupported_coverage_labels(self):
        self.row["chains"]=["Solana","Robinhood","Elysium"]
        result=enrich(self.row,{},NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        for chain in ("Robinhood","Elysium"):
            self.assertIn(chain,result["errors"]["market_fetch"])
        self.assertFalse(result["notification_eligible"])

    def test_unverified_identity_never_fetches(self):
        self.identity["verified"]=False
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("market_fetch",result["errors"])

    def test_blank_identity_source_never_fetches(self):
        self.identity["source"]="  "
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("market_fetch",result["errors"])

    def test_invalid_identity_address_never_fetches(self):
        self.identity["address"]="0x0"
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIn("market_fetch",result["errors"])

    def test_reviewed_multichain_coverage_remains_partial(self):
        self.row["chains"]=["Ethereum","Solana","Robinhood","Elysium"]
        result=enrich(self.row,self.registry,NOW,self.fetch)
        self.assertEqual(result["market_coverage"],{
            "unsupported_chains":["Elysium","Robinhood"],
            "assessed_chain":"Ethereum",
            "protocol_wide_verified":False,
            "protocol_execution_chains":["Ethereum","Solana","Robinhood","Elysium"],
            "assessed_token_network":"Ethereum",
        })
        self.assertFalse(result["notification_eligible"])

    def test_invalid_coverage_is_unknown(self):
        self.row["chains"]=None
        result=enrich(self.row,self.registry,NOW,lambda *a,**k:self.fail("Unexpected fetch"))
        self.assertIsNone(result["market_coverage"]["unsupported_chains"])
        self.assertIsNone(result["market_coverage"]["assessed_chain"])
