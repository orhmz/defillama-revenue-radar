"""Offline credential containment and exclusive authenticated-RPC gates."""
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from radar.holders_archive_rpc import configured_endpoint, redact, VARIABLE
from radar.holders_onchain_validation import validate_endpoints, ENDPOINT, GENESIS
from radar.holders_research_http import NoRedirect, Unavailable

KEY='offline-test-key-1234567890'
URL='https://mainnet.helius-rpc.com/?api-key='+KEY

class ArchiveRPCTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{VARIABLE:URL});self.env.start();self.addCleanup(self.env.stop)
        a=json.loads(Path('evidence/holders-v2/ray-swap-verification.json').read_text())
        self.responses={c['method']:c['response'] for c in a['calls']}
        self.responses['getAccountInfo']={'jsonrpc':'2.0','id':1,'result':{'value':{
            'owner':'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA','data':{'parsed':{'type':'mint',
            'info':{'decimals':6,'isInitialized':True,'mintAuthority':None}}}}}}
        self.sig=a['result']['signature'];self.calls=[]
    def opener(self,request,timeout):
        self.assertEqual(request.full_url,URL);self.assertEqual(request.get_method(),'POST')
        method=json.loads(request.data)['method'];self.calls.append(method)
        result=copy.deepcopy(self.responses[method]);result['untrusted_echo']={KEY:[URL,quote(URL,safe='')]}
        return io.BytesIO(json.dumps(result).encode())
    def check(self,opener=None):return validate_endpoints('ray-swap',self.sig,[URL],opener=opener or self.opener)
    def test_authenticated_success_requires_complete_existing_finalized_proof(self):
        r=self.check();self.assertTrue(r['authenticated_archive_verified'])
        self.assertEqual(r['status'],'passed_bounded_execution_only')
        self.assertEqual(r['verified_source'],'helius_mainnet_authenticated')
        self.assertFalse(r['revenue_funding_verified'])
        self.assertIn('getTransaction',self.calls)
    def test_evidence_contains_no_url_key_or_encoded_secret(self):
        r=self.check();encoded=json.dumps(r)
        for forbidden in [KEY,URL,quote(URL,safe='')]:self.assertNotIn(forbidden,encoded)
        self.assertIn('[REDACTED]',encoded)
    def test_auth_failure_is_generic_and_cannot_fall_back_to_public_success(self):
        calls=[]
        def denied(request,timeout):
            calls.append(request.full_url);raise HTTPError(URL,401,'key='+KEY,None,None)
        r=self.check(denied);self.assertFalse(r['authenticated_archive_verified'])
        self.assertEqual(calls,[URL]);self.assertEqual(r['provider_failures'][0]['error'],'HTTPError status=401')
        self.assertNotIn(KEY,json.dumps(r))
    def test_timeout_url_error_and_provider_error_messages_never_leak(self):
        for error in [TimeoutError(URL),URLError(URL),ValueError(URL)]:
            def fail(request,timeout):raise error
            r=self.check(fail);self.assertNotIn(KEY,json.dumps(r));self.assertEqual(r['status'],'incomplete')
        def rpc_error(request,timeout):return io.BytesIO(json.dumps({'error':{'message':URL}}).encode())
        self.assertNotIn(KEY,json.dumps(self.check(rpc_error)))
    def test_wrong_chain_or_null_history_cannot_claim_private_verification(self):
        for method,answer in [('getGenesisHash',{'result':'wrong-genesis'}),
                              ('getSignatureStatuses',{'result':{'value':[None]}})]:
            def fail(request,timeout):
                if json.loads(request.data)['method']==method:return io.BytesIO(json.dumps(answer).encode())
                return self.opener(request,timeout)
            self.assertFalse(self.check(fail)['authenticated_archive_verified'])
    def test_private_endpoint_is_exclusive(self):
        for endpoints in [[ENDPOINT],[URL,ENDPOINT],[URL,URL]]:
            with self.assertRaises(ValueError):validate_endpoints('ray-swap',self.sig,endpoints,opener=self.opener)
        self.assertFalse(self.calls)
    def test_mismatched_jsonrpc_envelope_is_not_authenticated_evidence(self):
        for change in [{'id':2},{'id':True},{'jsonrpc':'1.0'},{'error':{'message':URL}}]:
            def bad(request,timeout):
                body=copy.deepcopy(self.responses['getGenesisHash']);body.update(change)
                return io.BytesIO(json.dumps(body).encode())
            result=self.check(bad)
            self.assertFalse(result['authenticated_archive_verified']);self.assertNotIn(KEY,json.dumps(result))
    def test_invalid_endpoint_forms_rejected_without_reflecting_credentials(self):
        for url in ['http://mainnet.helius-rpc.com/?api-key='+KEY,
                    'https://devnet.helius-rpc.com/?api-key='+KEY,
                    'https://mainnet.helius-rpc.com.evil.example/?api-key='+KEY,
                    'https://user:'+KEY+'@mainnet.helius-rpc.com/',URL+'&api-key='+KEY,
                    URL+'#fragment',URL.replace('/?','/unexpected?'),URL+'&other=x',
                    URL.replace(KEY,'short')]:
            with patch.dict(os.environ,{VARIABLE:url}):
                with self.assertRaises(ValueError) as exc:configured_endpoint()
                self.assertNotIn(KEY,str(exc.exception))
    def test_reviewed_alternative_route_and_explicit_tls_port(self):
        for url in [URL.replace('mainnet.helius-rpc.com','mainnet.global.z2.helius-rpc.com'),
                    URL.replace('.com/','.com:443/')]:
            with patch.dict(os.environ,{VARIABLE:url}):self.assertEqual(configured_endpoint(),url)
    def test_redaction_includes_execution_values_and_dictionary_keys(self):
        r=redact({KEY:[URL,KEY,quote(URL,safe='')]},URL)
        self.assertEqual(r,{'[REDACTED]':['[REDACTED]']*3})
    def test_default_transport_disables_authenticated_redirects(self):
        with patch('radar.holders_onchain_validation.urllib.request.build_opener') as build:
            validate_endpoints('ray-swap',self.sig,[URL])
        self.assertIsInstance(build.call_args.args[0],NoRedirect)
        with self.assertRaises(Unavailable):NoRedirect().redirect_request(None,None,302,'',{},'https://other.example')
    def test_require_archive_without_secret_is_incomplete_not_public_success(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'proof.json';env=dict(os.environ);env.pop(VARIABLE,None)
            r=subprocess.run([sys.executable,'-m','radar.holders_onchain_validation','--require-archive',
                '--signature',self.sig,'--output',str(output)],env=env,capture_output=True,text=True)
            self.assertEqual(r.returncode,1)
            proof=json.loads(output.read_text());self.assertFalse(proof['authenticated_archive_verified'])
            self.assertEqual(proof['status'],'incomplete')
