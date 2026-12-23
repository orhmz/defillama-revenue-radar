"""Offline budget starvation regressions; these are not live identity proofs."""
import copy
import io
import json
import unittest
from unittest.mock import patch
from test_holders_preview import NOW, doc, row
from test_holders_research import EMPTY, RULE, SOURCE, ADDRESS
from radar.holders_research import research, METADATA
from radar.holders_research_http import Client, Unavailable
from radar.holders_networks import NETWORKS


class PriorityTests(unittest.TestCase):
    def perform(self, *, fail_rpc=False, budget=5):
        calls=[]
        unknown=row(a=999999); unknown['id']='2'; unknown['chains']=['Ethereum']
        reviewed=row(a=0); reviewed['chains']=['Ethereum']
        metas=[{'id':'1','address':ADDRESS},{'id':'2','address':'0x'+'34'*20}]
        def opener(request, **kwargs):
            calls.append(request.full_url)
            if request.full_url==METADATA: return io.BytesIO(json.dumps(metas).encode())
            if request.full_url==SOURCE: return io.BytesIO(b'official token document')
            return io.BytesIO(b'1')
        client=Client({'version':1,'entries':{},'failures':{}},NOW,
                      {'api.llama.fi','official.example','rpc.example','discovery.example'},budget=budget,
                      opener=opener,sleep=lambda _:None)
        networks={k:{**v,'rpc_verified_url':v['rpc'][0]} for k,v in NETWORKS.items()}
        def contract(c,network,address):
            for n in range(3): c.read('https://rpc.example/'+str(n))
            if fail_rpc: raise ValueError('Wrong token RPC data')
            return {'source':'https://rpc.example','decimals':18}
        def discovery(c,found):
            attempted=False
            try:
                before=c.used;c.read('https://discovery.example/token');attempted=c.used>before
            except Unavailable: pass
            return {'attempted':attempted,'official_binding_verified':False,'evidence':[], 'status':'deferred_without_provider_request'}
        with patch('radar.holders_research.capabilities',return_value=networks),patch(
                'radar.holders_research.check_contract',side_effect=contract),patch(
                'radar.holders_research.discover',side_effect=discovery):
            result,registry=research(doc(rows=[unknown,reviewed]),copy.deepcopy(EMPTY),[copy.deepcopy(RULE)],client,signal_ids={'2'})
        return result,registry,calls

    def test_high_revenue_new_signal_discovery_cannot_starve_zero_revenue_review(self):
        result,registry,calls=self.perform()
        self.assertEqual(result['protocols']['1']['status'],'Verified')
        self.assertIn('1',registry)
        self.assertEqual(result['summary']['verification_phase_requests'],5)
        self.assertEqual(result['summary']['discovery_phase_requests'],0)
        self.assertFalse(any('discovery.example' in x for x in calls))
        self.assertEqual(result['protocols']['2']['discovery']['attempts'],0)

    def test_discovery_runs_after_all_proof_reads_with_only_remaining_budget(self):
        result,_,calls=self.perform(budget=6)
        self.assertEqual(calls[-1],'https://discovery.example/token')
        self.assertEqual(result['summary']['request_count'],6)
        self.assertEqual(result['summary']['discovery_phase_requests'],1)
        self.assertEqual(result['protocols']['2']['discovery']['attempts'],1)

    def test_actual_rpc_failure_is_not_hidden_by_priority(self):
        result,registry,_=self.perform(fail_rpc=True)
        self.assertFalse(registry)
        self.assertEqual(result['protocols']['1']['status'],'Pending review')
        self.assertIn('Wrong token RPC data',result['protocols']['1']['issues'])

    def test_insufficient_verification_budget_stays_pending_not_verified(self):
        result,registry,_=self.perform(budget=4)
        self.assertFalse(registry)
        self.assertIsNone(result['protocols']['1']['verified_at'])
        self.assertIn('Research request budget exhausted',result['protocols']['1']['issues'])

class ProviderReservationTests(unittest.TestCase):
    def test_optional_discovery_does_not_spend_market_provider_quota(self):
        from radar.holders_research import discover
        calls=[]
        found={'chain_id':1,'network':'ethereum','address':ADDRESS,'supported':True}
        def opener(request, **kwargs):
            calls.append(request.full_url)
            if 'coingecko' in request.full_url: raise AssertionError('Market provider quota spent by optional discovery')
            return io.BytesIO(json.dumps([{'chainId':'ethereum','baseToken':{'address':ADDRESS},'pairAddress':'offline','url':'https://untrusted.example'}]).encode())
        c=Client({'version':1,'entries':{},'failures':{}},NOW,{'api.coingecko.com','api.dexscreener.com'},opener=opener)
        result=discover(c,found,coingecko=False)
        self.assertEqual(len(calls),1)
        self.assertTrue(result['evidence'])
        self.assertFalse(result['official_binding_verified'])
        self.assertEqual(c.cache['failures'],{})

    def test_existing_provider_retry_after_is_never_reset_by_reservation(self):
        from radar.holders_research import discover
        from datetime import timedelta
        cache={'version':1,'entries':{},'failures':{'api.coingecko.com':{'scope':'provider','http_status':429,'retry_after':(NOW+timedelta(hours=1)).isoformat()}}}
        c=Client(cache,NOW,{'api.coingecko.com','api.dexscreener.com'},opener=lambda *a,**k:io.BytesIO(b'[]'))
        found={'chain_id':1,'network':'ethereum','address':ADDRESS,'supported':True}
        discover(c,found,coingecko=False)
        self.assertEqual(cache['failures']['api.coingecko.com']['http_status'],429)
        with self.assertRaisesRegex(Unavailable,'cooling'): c.read('https://api.coingecko.com/token')
