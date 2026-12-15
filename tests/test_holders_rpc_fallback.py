"""Offline historical-RPC coverage failure reproduced with archived RPC responses."""
import copy
import io
import json
import unittest
from pathlib import Path
from radar.holders_onchain_validation import validate_endpoints, ENDPOINT, GENESIS

ALT='https://solana-rpc.publicnode.com'

class RPCFallbackTests(unittest.TestCase):
    def setUp(self):
        archive=json.loads(Path('evidence/holders-v2/ray-swap-verification.json').read_text())
        self.responses={r['method']:r['response'] for r in archive['calls']}
        self.responses['getAccountInfo']={'result':{'value':{'owner':'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA','data':{'parsed':{'type':'mint','info':{'decimals':6,'isInitialized':True,'mintAuthority':None}}}}}}
        self.signature=archive['result']['signature']
        self.seen=[]
    def opener(self,request,timeout):
        method=json.loads(request.data)['method'];source=request.full_url
        self.seen.append((source,method))
        response=copy.deepcopy(self.responses[method])
        if source==ENDPOINT and method=='getSignatureStatuses':response['result']['value']=[None]
        return io.BytesIO(json.dumps(response).encode())
    def test_null_historical_status_falls_back_with_full_independent_checks(self):
        result=validate_endpoints('ray-swap',self.signature,[ENDPOINT,ALT],opener=self.opener)
        self.assertEqual(result['status'],'passed_bounded_execution_only')
        self.assertEqual(result['verified_source'],ALT)
        self.assertEqual(len(result['provider_failures']),1)
        for method in ['getGenesisHash','getAccountInfo','getSignatureStatuses','getTransaction']:
            self.assertIn((ALT,method),self.seen)
        self.assertFalse(result['revenue_funding_verified'])
    def test_both_incomplete_never_reuse_previous_execution(self):
        def no_history(request,timeout):
            method=json.loads(request.data)['method']
            if method=='getSignatureStatuses':return io.BytesIO(b'{"result":{"value":[null]}}')
            return self.opener(request,timeout)
        result=validate_endpoints('ray-swap',self.signature,[ENDPOINT,ALT],opener=no_history)
        self.assertEqual(result['status'],'incomplete');self.assertIsNone(result['execution'])
    def test_wrong_network_alternative_is_rejected(self):
        def wrong(request,timeout):
            if request.full_url==ALT:return io.BytesIO(b'{"result":"wrong-genesis"}')
            return self.opener(request,timeout)
        result=validate_endpoints('ray-swap',self.signature,[ENDPOINT,ALT],opener=wrong)
        self.assertEqual(result['status'],'incomplete')
        self.assertEqual(result['provider_failures'][1]['error'],'Wrong network')
    def test_unreviewed_or_repeated_provider_is_rejected(self):
        for urls in [[ENDPOINT,ENDPOINT],['https://example.org'],[]]:
            with self.assertRaises(ValueError):validate_endpoints('ray-swap',self.signature,urls)
