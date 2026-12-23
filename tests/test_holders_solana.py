import unittest
from radar.holders_identity import SOLANA, token_address, match_token
from radar.holders_dex import market
from radar.holders_enrich import enrich
from test_holders_preview import NOW

RAY='4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R'

class SolanaTests(unittest.TestCase):
    def setUp(self):
        self.ident={'chain_id':SOLANA,'address':RAY,'verified':True,'source':'fixture'}
        self.pair={'chainId':'solana','baseToken':{'address':RAY},'liquidity':{'usd':10000},'volume':{'h24':5000},'fdv':1000000,'marketCap':900000}
    def test_exact_mint(self):
        self.assertEqual(token_address(SOLANA,RAY),RAY)
        result=market(self.ident,None,fetcher=lambda u:[self.pair],clock=lambda:NOW)
        self.assertEqual(result['liquidity'],10000)
        self.assertIsNone(result['fdv_yield_pct'])
    def test_case_sensitive(self):
        self.assertFalse(match_token(self.ident,{**self.ident,'address':RAY.lower()}))
    def test_wrong_network(self):
        self.pair['chainId']='ethereum'
        with self.assertRaises(ValueError):market(self.ident,None,fetcher=lambda u:[self.pair])
    def test_zero_and_bad_keys(self):
        for value in ['1'*32,'0'*44,'abc',None,'0x'+'a'*40]:
            with self.assertRaises(ValueError):token_address(SOLANA,value)
    def test_protocol_bound_solana_enrichment(self):
        row={'id':'214','chains':['Solana'],'rolling':{'total30d':None}}
        registry={'214':{'protocol_id':'214','reviewed':True,'protocol_chain':'Solana','identity':self.ident}}
        def fetch(identity,revenue,**kw):return market(identity,revenue,fetcher=lambda u:[self.pair],**kw)
        result=enrich(row,registry,NOW,fetch)
        self.assertIn('market',result['details'])
        self.assertEqual(result['market_coverage']['assessed_chain'],'Solana')
        self.assertFalse(result['notification_eligible'])
