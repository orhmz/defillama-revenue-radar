"""Offline reproduction of the anonymous GitHub guard rate-limit failure."""
import io
import json
import unittest
import urllib.request
from unittest.mock import patch
from urllib.error import HTTPError
from radar.holders_github_http import github_opener, ROOT, URLS
from radar.holders_http import fetch
from radar.holders_research_http import NoRedirect, Unavailable
from radar.holders_workflow_guard import validate_pr


class GitHubTransportTests(unittest.TestCase):
    def test_existing_workflow_credential_resolves_anonymous_rate_limit(self):
        payload = {'state':'open', 'draft':True, 'merged':False,
                   'head':{'ref':'holders-v2-preview', 'sha':'a'*40,
                           'repo':{'full_name':'orhmz/defillama-revenue-radar'}}}
        def api(request, timeout):
            if request.get_header('Authorization') != 'Bearer offline-test-value':
                raise HTTPError(request.full_url, 403, 'rate limit exceeded', {}, None)
            return io.BytesIO(json.dumps(payload).encode())
        with self.assertRaises(HTTPError):
            fetch(ROOT+'pulls/35', opener=github_opener('', api))
        result = fetch(ROOT+'pulls/35', opener=github_opener('offline-test-value', api))
        validate_pr(result, 'a'*40)
        result['draft'] = False
        with self.assertRaises(ValueError):
            validate_pr(result, 'a'*40)

    def test_unapproved_origin_endpoint_and_mutations_never_receive_token(self):
        def forbidden(*args, **kwargs): self.fail('Unapproved network call')
        send = github_opener('offline-test-value', forbidden)
        urls = ['http://api.github.com/repos/orhmz/defillama-revenue-radar/pulls/35',
                ROOT+'pulls/36', ROOT+'pulls/35#fragment',
                'https://api.github.com.evil.example/pulls/35',
                'https://api.github.com@evil.example/pulls/35']
        for url in urls:
            with self.subTest(url=url), self.assertRaises(Unavailable):
                send(urllib.request.Request(url), timeout=1)
        for method in ('POST','PATCH','DELETE'):
            with self.subTest(method=method), self.assertRaises(Unavailable):
                send(urllib.request.Request(ROOT+'pulls/35', method=method), timeout=1)

    def test_token_is_not_a_redirectable_header(self):
        calls=[]
        def api(request, timeout):
            calls.append(request)
            self.assertNotIn('Authorization', request.headers)
            self.assertEqual(request.unredirected_hdrs['Authorization'], 'Bearer offline-test-value')
            return io.BytesIO(b'{}')
        for url in URLS:
            fetch(url, opener=github_opener('offline-test-value', api))
        self.assertEqual(len(calls), 2)
        with self.assertRaises(Unavailable):
            NoRedirect().redirect_request(calls[0], None, 302, '', {}, 'https://evil.example')

    def test_default_transport_disables_redirects(self):
        with patch('radar.holders_github_http.urllib.request.build_opener') as build:
            github_opener('offline-test-value')
        self.assertIsInstance(build.call_args.args[0], NoRedirect)

    def test_auth_failure_stays_failed_and_is_not_retried_as_success(self):
        calls=[]
        def api(request, timeout):
            calls.append(1)
            raise HTTPError(request.full_url, 403, 'forbidden', {}, None)
        with self.assertRaises(HTTPError):
            fetch(ROOT+'pulls/35', opener=github_opener('offline-test-value', api))
        self.assertEqual(len(calls), 1)

    def test_missing_credential_uses_public_read_without_inventing_access(self):
        def api(request, timeout):
            self.assertIsNone(request.get_header('Authorization'))
            return io.BytesIO(b'{"public":true}')
        with patch.dict('os.environ', {}, clear=True):
            self.assertEqual(fetch(ROOT+'pulls/35', opener=github_opener(transport=api)), {'public':True})
