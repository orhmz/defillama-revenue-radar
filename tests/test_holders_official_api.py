"""Offline official API identity and cross-network scope regression cases."""
import copy
import json
import unittest
from radar.holders_official_json import project_json
from radar.holders_enrich import enrich
from test_holders_preview import NOW

ADDRESS='0x'+'12'*20


class OfficialAPITests(unittest.TestCase):
    def test_only_identity_fields_are_pinned_not_live_prices(self):
        selection={'path':['assets'],'match':{'id':2},'expected':{'id':2,'address':ADDRESS,'decimals':18}}
        source={'assets':[{'id':2,'address':ADDRESS,'decimals':18,'price':1}]}
        first=project_json(json.dumps(source),selection)
        source['assets'][0]['price']=999
        self.assertEqual(project_json(json.dumps(source),selection),first)
        for change in ({'address':'0x'+'34'*20},{'decimals':6},{'id':'2'}):
            bad=copy.deepcopy(source);bad['assets'][0].update(change)
            with self.assertRaises(ValueError):project_json(json.dumps(bad),selection)

    def test_boolean_network_id_and_duplicate_asset_rejected(self):
        selection={'path':['chains'],'match':{'chainId':1},'expected':{'chainId':1,'networkId':1}}
        for data in ([{'chainId':True,'networkId':1}], [{'chainId':1,'networkId':True}],
                     [{'chainId':1,'networkId':1},{'chainId':1,'networkId':1}]):
            with self.assertRaises(ValueError):project_json(json.dumps({'chains':data}),selection)


class CrossNetworkTests(unittest.TestCase):
    def setUp(self):
        self.row={'id':'1','chains':['zkLighter'],'rolling':{'total30d':300},'current_7d_usd':70,'previous_7d_usd':35}
        self.record={'protocol_id':'1','reviewed':True,'protocol_chain':'Ethereum','token_network':'Ethereum',
                     'protocol_execution_chains':['zkLighter'],'cross_network_binding_reviewed':True,
                     'identity':{'verified':True,'chain_id':1,'address':ADDRESS,'source':'https://official.example'}}
        self.quote={'chain_id':1,'address':ADDRESS,'source':'https://provider.example','currency':'USD',
                    'observed_at':NOW.isoformat(),'market_cap':1000,'fdv':2000,'liquidity':100,'volume_24h':30}

    def test_explicit_binding_prices_token_without_claiming_l2_support(self):
        result=enrich(self.row,{'1':self.record},NOW,fetch_market=lambda *a,**k:self.quote)
        self.assertNotIn('market_fetch',result['errors'])
        self.assertEqual(result['market_coverage']['assessed_token_network'],'Ethereum')
        self.assertEqual(result['market_coverage']['unsupported_chains'],['zkLighter'])
        self.assertFalse(result['market_coverage']['protocol_wide_verified'])
        self.assertFalse(result['notification_eligible'])

    def test_unreviewed_cross_network_and_changed_execution_coverage_rejected(self):
        for change in ({'cross_network_binding_reviewed':False},{'protocol_execution_chains':['Base']},
                       {'token_network':'Base'}):
            record={**self.record,**change}
            result=enrich(self.row,{'1':record},NOW,fetch_market=lambda *a,**k:self.fail('unreviewed request'))
            self.assertIn('market_fetch',result['errors'])


class DerivedRegistryTrustTests(unittest.TestCase):
    def test_cross_network_flag_must_be_bound_to_checked_archive(self):
        import tempfile
        from pathlib import Path
        from test_holders_research import ClassificationTests
        from radar.holders_research import active_registry, FILENAME, REGISTRY
        archive,registry=ClassificationTests().perform()
        registry['1'].update(cross_network_binding_reviewed=True)
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d)
            (directory/FILENAME).write_text(json.dumps(archive))
            (directory/REGISTRY).write_text(json.dumps(registry))
            with self.assertRaisesRegex(ValueError,'Cross-network'):active_registry(directory,NOW)
