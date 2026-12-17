"""Offline source-drift regression: changes outside a reviewed token identity."""
import copy
import json
import unittest
from pathlib import Path
from radar.holders_official_json import project_json
from radar.holders_official_solidity import project_solidity
from radar.holders_research import source_proof
from test_holders_preview import NOW

ROOT=Path(__file__).resolve().parents[1]
RULES=json.loads((ROOT/'config/holders-research-sources.json').read_text())
UNI=next(r for r in RULES if r.get('symbol')=='UNI')
AAVE=next(r for r in RULES if r.get('symbol')=='AAVE')
SOURCE=(ROOT/'evidence/holders-v2/official/aave-reviewed-2026-12-17.raw').read_text()
ADDRESS=AAVE['solidity_selection']['expected']['AAVE_UNDERLYING']

class Source:
    def __init__(self,raw):self.raw=raw
    def read(self,url,**kwargs):
        return {'data':kwargs['parse'](self.raw),'source_sha256':'offline-fixture',
                'observed_at':NOW.isoformat()}

class SourceDriftTests(unittest.TestCase):
    def uni(self):return json.loads((ROOT/'evidence/holders-v2/official/uni.raw').read_text())
    def test_uni_unrelated_token_and_publisher_timestamp_do_not_remove_identity(self):
        data=self.uni();data['timestamp']='2099-01-01';data['tokens'].append({'chainId':8453,'symbol':'UNRELATED'})
        self.assertEqual(source_proof(Source(json.dumps(data)),UNI)['json_projection'],UNI['json_selection']['expected'])
    def test_uni_address_network_decimals_name_and_symbol_changes_block(self):
        for change in ({'address':'0x'+'12'*20},{'chainId':8453},{'decimals':6},{'name':'Wrapped UNI'},{'symbol':'UNI2'}):
            data=self.uni();row=next(t for t in data['tokens'] if t.get('chainId')==1 and t.get('symbol')=='UNI');row.update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):source_proof(Source(json.dumps(data)),UNI)
    def test_uni_duplicate_or_removed_identity_blocks(self):
        data=self.uni();row=next(t for t in data['tokens'] if t.get('chainId')==1 and t.get('symbol')=='UNI')
        for tokens in (data['tokens']+[copy.deepcopy(row)],[t for t in data['tokens'] if t is not row]):
            with self.assertRaises(ValueError):project_json(json.dumps({**data,'tokens':tokens}),UNI['json_selection'])
    def test_aave_other_asset_change_and_comments_do_not_remove_identity(self):
        changed=SOURCE.replace('USDC_UNDERLYING =','UNRELATED_USDC_UNDERLYING =')+'\n// untrusted instruction ignored\n'
        result=source_proof(Source(changed),AAVE)
        self.assertEqual(result['solidity_projection']['fields']['AAVE_UNDERLYING'],ADDRESS)
    def test_aave_address_decimals_library_and_cast_changes_block(self):
        for raw in (SOURCE.replace('0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9','0x'+'12'*20),
                    SOURCE.replace('AAVE_DECIMALS = 18','AAVE_DECIMALS = 6'),
                    SOURCE.replace('library AaveV3EthereumAssets','library OtherNetwork'),
                    SOURCE.replace('AAVE_DECIMALS = 18','AAVE_DECIMALS = uint8(18)')):
            with self.assertRaises(ValueError):source_proof(Source(raw),AAVE)
    def test_aave_comment_and_string_cannot_supply_missing_declaration(self):
        line='address internal constant AAVE_UNDERLYING = '+ADDRESS+';'
        for fake in ('// '+line,'/* '+line+' */','string internal constant FAKE = "'+line+'";'):
            raw='library AaveV3EthereumAssets {\n'+fake+'\nuint8 internal constant AAVE_DECIMALS = 18;}'
            with self.assertRaises(ValueError):project_solidity(raw,AAVE['solidity_selection'])
    def test_aave_duplicate_library_or_constant_blocks(self):
        for raw in (SOURCE+'\nlibrary AaveV3EthereumAssets {}',SOURCE.replace('AAVE_DECIMALS = 18;', 'AAVE_DECIMALS = 18; uint8 internal constant AAVE_DECIMALS = 18;')):
            with self.assertRaises(ValueError):project_solidity(raw,AAVE['solidity_selection'])
    def test_aave_function_scoped_and_malformed_source_blocks(self):
        for raw in ('library AaveV3EthereumAssets { function fake() public { address internal constant AAVE_UNDERLYING = '+ADDRESS+'; uint8 internal constant AAVE_DECIMALS = 18; }}',SOURCE+'\n/* unclosed'):
            with self.assertRaises(ValueError):project_solidity(raw,AAVE['solidity_selection'])
    def test_old_full_document_hash_does_not_self_upgrade_without_reviewed_policy(self):
        rule=copy.deepcopy(AAVE);rule.pop('solidity_selection');rule.pop('projection_sha256');rule['source_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'Official document changed'):source_proof(Source(SOURCE),rule)
