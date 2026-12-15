"""Offline family-scope and durable exact-token queue regressions."""
import copy
import io
import json
import unittest
from datetime import timedelta
from unittest.mock import patch
from radar.holders_binding_rules import index_rules,select_rule
from radar.holders_discovery_queue import TokenQueue,key_for,validate_items
from radar.holders_research import discover
from radar.holders_research_http import Client
from test_holders_preview import NOW
from test_holders_research import ADDRESS,RULE,FakeClient
import test_holders_research as research_fixtures

FOUND={'chain_id':1,'address':ADDRESS,'network':'ethereum','supported':True}
RESULT={'attempted':True,'evidence':[],'errors':[],'official_binding_verified':False}


class FamilyRuleTests(unittest.TestCase):
    def setUp(self):
        self.rule={**copy.deepcopy(RULE),'protocol_ids':[],
                   'protocol_family':{'parent_id':'parent#reviewed','hosts':['official.example']}}

    def test_new_product_selected_by_parent_and_exact_domain_not_name(self):
        meta={'parentProtocol':'parent#reviewed','url':'https://official.example/new','name':'Anything','symbol':'OTHER'}
        selected,method=select_rule('new',meta,index_rules([self.rule]))
        self.assertIs(selected,self.rule)
        self.assertEqual(method,'reviewed_parent_and_exact_domain')

    def test_spoofed_domains_parent_and_http_never_approve(self):
        for url in ['https://official.example.evil.test','https://official.example@evil.test',
                    'http://official.example','https://unreviewed.official.example','https://official.example:444']:
            self.assertEqual(select_rule('new',{'parentProtocol':'parent#reviewed','url':url},index_rules([self.rule])),(None,None))
        self.assertEqual(select_rule('new',{'parentProtocol':'parent#other','url':'https://official.example'},index_rules([self.rule])),(None,None))

    def test_same_token_outside_parent_cannot_inherit_official_binding(self):
        meta={'address':ADDRESS,'parentProtocol':'parent#other','url':'https://official.example'}
        self.assertIsNone(select_rule('new',meta,index_rules([self.rule]))[0])

    def test_metadata_migration_cannot_auto_approve_new_address(self):
        metas={'1':{'address':'0x'+'34'*20,'parentProtocol':'parent#reviewed','url':'https://official.example'}}
        result,registry=research_fixtures.ClassificationTests().perform(FakeClient(metas),rules=[self.rule])
        self.assertEqual(result['protocols']['1']['status'],'Conflicting evidence')
        self.assertFalse(registry)

    def test_reviewed_decimals_must_match_rpc_not_just_token_address(self):
        from radar.holders_research import research
        from test_holders_preview import doc,row
        for decimals in (11,10,None,True):
            item=row();item['chains']=['Ethereum']
            with patch('radar.holders_research.capabilities',return_value={'ethereum':{'label':'Ethereum','market':'ethereum'}}), patch(
                    'radar.holders_research.check_contract',return_value={'source':'https://rpc.example','decimals':decimals}):
                result,registry=research(doc(rows=[item]),copy.deepcopy(research_fixtures.EMPTY),
                    [{**RULE,'expected_decimals':11}],FakeClient())
            self.assertEqual(bool(registry),decimals==11 and type(decimals) is int)
            if not registry:self.assertEqual(result['protocols']['1']['status'],'Conflicting evidence')

    def test_explicit_and_family_conflict_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            select_rule('1',{'parentProtocol':'parent#reviewed','url':'https://official.example'},index_rules([RULE,self.rule]))


class TokenQueueTests(unittest.TestCase):
    def test_two_protocols_share_one_discovery_without_ownership_promotion(self):
        q=TokenQueue({},NOW);calls=[]
        def discover(found):calls.append(found);return copy.deepcopy(RESULT)
        a,k=q.lookup(FOUND,discover);b,k2=q.lookup(FOUND,discover)
        self.assertEqual(k,k2);self.assertEqual(len(calls),1);self.assertEqual(q.jobs,1)
        self.assertFalse(a['official_binding_verified']);self.assertEqual(a,b)
        a['attempts']=2
        self.assertEqual(q.items[k]['discovery']['attempts'],1)

    def test_restart_retains_budget_and_maximum_two_attempts(self):
        q=TokenQueue({},NOW);q.lookup(FOUND,lambda f:copy.deepcopy(RESULT))
        q=TokenQueue({'token_discovery':q.items},NOW+timedelta(hours=1))
        q.lookup(FOUND,lambda f:self.fail('not due'));self.assertEqual(q.jobs,0)
        q=TokenQueue({'token_discovery':q.items},NOW+timedelta(days=2))
        q.lookup(FOUND,lambda f:copy.deepcopy(RESULT));self.assertEqual(q.jobs,1)
        q=TokenQueue({'token_discovery':q.items},NOW+timedelta(days=4))
        q.lookup(FOUND,lambda f:self.fail('two attempts exhausted'));self.assertEqual(q.jobs,0)

    def test_new_token_address_keeps_old_evidence_and_starts_new_work(self):
        q=TokenQueue({},NOW);q.lookup(FOUND,lambda f:copy.deepcopy(RESULT))
        q.lookup({**FOUND,'address':'0x'+'34'*20},lambda f:copy.deepcopy(RESULT))
        self.assertEqual(len(q.items),2)

    def test_legacy_upgrade_keeps_max_attempts_not_sum_or_zero(self):
        rows={str(n):{'candidate':FOUND,'discovery':{**RESULT,'attempts':n,'attempt_accounting_version':2}} for n in [1,2]}
        q=TokenQueue({'protocols':rows},NOW)
        result,key=q.lookup(FOUND,lambda f:self.fail('legacy exhausted'))
        self.assertEqual(result['attempts'],2);self.assertEqual(q.items[key]['seed_protocol_ids'],['1','2'])

    def test_no_provider_adapter_does_not_repeat_forever(self):
        found={**FOUND,'chain_id':99901,'network':'elysium'}
        class NoRequest:
            def read(self,*a,**k):self.fail('unsupported network must not call provider')
        result=discover(NoRequest(),found)
        self.assertEqual(result['status'],'unsupported_provider_network')
        q=TokenQueue({},NOW);q.lookup(found,lambda f:result)
        restarted=TokenQueue({'token_discovery':q.items},NOW+timedelta(days=30))
        restarted.lookup(found,lambda f:self.fail('unsupported network retried'))
        self.assertEqual(restarted.jobs,0)

    def test_cooldown_does_not_count_network_attempt(self):
        q=TokenQueue({},NOW)
        result,_=q.lookup(FOUND,lambda f:{**RESULT,'attempted':False})
        self.assertEqual(result['attempts'],0)

    def test_cached_discovery_does_not_count_a_new_provider_attempt(self):
        def opener(request,**kwargs):
            payload=({'platforms':{'ethereum':ADDRESS}} if 'coingecko' in request.full_url else
                     [{'chainId':'ethereum','baseToken':{'address':ADDRESS},'pairAddress':'offline'}])
            return io.BytesIO(json.dumps(payload).encode())
        c=Client({'version':1,'entries':{},'failures':{}},NOW,{'api.coingecko.com','api.dexscreener.com'},opener=opener)
        self.assertTrue(discover(c,FOUND)['attempted'])
        result=discover(c,FOUND)
        self.assertFalse(result['attempted']);self.assertTrue(result['evidence']);self.assertEqual(c.used,2)

    def test_tampered_queue_identity_and_ownership_flag_rejected(self):
        q=TokenQueue({},NOW);_,key=q.lookup(FOUND,lambda f:copy.deepcopy(RESULT))
        bad=copy.deepcopy(q.items);bad[key]['identity']['address']='0x'+'34'*20
        with self.assertRaises(ValueError):validate_items(bad)
        bad=copy.deepcopy(q.items);bad[key]['discovery']['official_binding_verified']=True
        with self.assertRaises(ValueError):validate_items(bad)

    def test_reviewed_policy_change_preserves_old_record_and_can_resume(self):
        q=TokenQueue({},NOW);_,oldkey=q.lookup(FOUND,lambda f:copy.deepcopy(RESULT))
        # This simulates a future explicitly reviewed provider policy revision.
        with patch('radar.holders_discovery_queue.POLICY','future-reviewed-policy'):
            new=TokenQueue({'token_discovery':q.items},NOW)
            result,newkey=new.lookup(FOUND,lambda f:copy.deepcopy(RESULT))
            self.assertNotEqual(oldkey,newkey)
            self.assertEqual(len(new.items),2)
            self.assertEqual(new.items[oldkey],q.items[oldkey])
            self.assertEqual(result['attempts'],1)
