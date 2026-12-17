"""Offline adversarial research tests. These fixtures are not live evidence."""
import copy
import hashlib
import io
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from radar.holders_research_http import Client, Unavailable, digest
from radar.holders_research import candidate, metadata, research, run, validate_archive
from radar.holders_networks import NETWORKS, check_contract, capabilities, GENESIS
from radar.holders_identity import SOLANA
from radar.holders_mechanism_watch import watch
from radar.holders_official_table import token_table
from test_holders_preview import NOW, doc, row

ADDRESS = '0x' + '12' * 20
SOURCE = 'https://official.example/token'
EMPTY = {'version': 1, 'alerts_enabled': False, 'protocols': {}, 'history': {}}
RULE = {'protocol_ids': ['1'], 'token_name': 'Test', 'symbol': 'TEST',
        'identity': {'chain_id': 1, 'address': ADDRESS}, 'source': SOURCE,
        'source_sha256': hashlib.sha256(b'official token document').hexdigest(),
        'context': 'Offline reviewed Ethereum token binding', 'token_form': 'canonical_protocol_token'}


class FakeClient:
    now = NOW
    used = hits = 0
    errors, repairs = [], []
    def __init__(self, metas=None, changed=False, unavailable=False):
        self.metas = metas if metas is not None else {'1': {'id': '1', 'address': ADDRESS, 'symbol': 'TEST'}}
        self.changed, self.unavailable = changed, unavailable
    def read(self, url, **kwargs):
        if self.unavailable:
            raise Unavailable('offline')
        data = self.metas if 'api.llama.fi' in url else {'sha256': 'changed' if self.changed else RULE['source_sha256']}
        return {'data': data, 'source_sha256': RULE['source_sha256'], 'observed_at': NOW.isoformat(), 'url': url}


class ClassificationTests(unittest.TestCase):
    def perform(self, client=None, rules=None, previous=None):
        r = row(); r['chains'] = ['Ethereum']
        networks = {k: {**v, 'rpc_verified_url': v['rpc'][0]} for k, v in NETWORKS.items()}
        with patch('radar.holders_research.capabilities', return_value=networks), patch(
                'radar.holders_research.check_contract', return_value={'source': 'https://rpc.example', 'status': 'token_contract_observed'}):
            return research(doc(rows=[r]), previous or copy.deepcopy(EMPTY), [copy.deepcopy(RULE)] if rules is None else rules,
                            client or FakeClient(), signal_ids={'1'})

    def test_three_evidence_gates_and_full_classification(self):
        result, registry = self.perform()
        self.assertEqual(result['summary']['classified'], 1)
        self.assertEqual(result['protocols']['1']['status'], 'Verified')
        self.assertEqual(registry['1']['identity']['address'], ADDRESS)
        self.assertEqual(result['protocols']['1']['priority'], 'new_signal')

    def test_same_ticker_wrong_address_is_conflict(self):
        result, registry = self.perform(FakeClient({'1': {'address': '0x' + '34' * 20, 'symbol': 'TEST'}}))
        self.assertEqual(result['protocols']['1']['status'], 'Conflicting evidence')
        self.assertFalse(registry)

    def test_metadata_without_official_binding_never_auto_promotes(self):
        result, registry = self.perform(rules=[])
        self.assertEqual(result['protocols']['1']['status'], 'Pending review')
        self.assertEqual(result['queue'], ['1'])
        self.assertFalse(registry)

    def test_missing_address_does_not_mean_no_token(self):
        result, _ = self.perform(FakeClient({'1': {'address': None, 'symbol': '-'}}), rules=[])
        self.assertEqual(result['protocols']['1']['status'], 'Insufficient evidence')

    def test_missing_metadata_not_joined_by_name(self):
        result, _ = self.perform(FakeClient({'2': {'address': ADDRESS, 'name': 'Test'}}))
        self.assertEqual(result['protocols']['1']['status'], 'Insufficient evidence')

    def test_document_change_requeues_without_mutating_review_rule(self):
        result, registry = self.perform(FakeClient(changed=True))
        self.assertEqual(result['protocols']['1']['status'], 'Pending review')
        self.assertFalse(registry)

    def test_migration_preserves_previous_identity(self):
        before, _ = self.perform()
        result, registry = self.perform(FakeClient({'1': {'address': '0x' + 'ab' * 20}}), previous=before)
        self.assertEqual(len(result['history']), 1)
        self.assertTrue(result['protocols']['1']['binding_changed'])
        self.assertEqual(next(iter(result['history'].values()))['candidate']['address'], ADDRESS)
        self.assertFalse(registry)
        repeat, _ = self.perform(FakeClient({'1': {'address': '0x' + 'ab' * 20}}), previous=result)
        self.assertEqual(result['history'], repeat['history'])

    def test_unsupported_address_network_stays_unknown(self):
        result, registry = self.perform(FakeClient({'1': {'address': 'hyperliquid:0x1234'}}))
        self.assertEqual(result['protocols']['1']['status'], 'Unsupported network')
        self.assertFalse(registry)

    def test_explicit_no_token_requires_reviewed_official_document(self):
        rule = {**RULE, 'disposition': 'No token'}
        result, registry = self.perform(FakeClient({'1': {'address': None}}), rules=[rule])
        self.assertEqual(result['protocols']['1']['status'], 'No token')
        self.assertFalse(registry)
        result, _ = self.perform(rules=[rule])
        self.assertEqual(result['protocols']['1']['status'], 'Conflicting evidence')
        result, _ = self.perform(FakeClient(changed=True), rules=[rule])
        self.assertEqual(result['protocols']['1']['status'], 'Pending review')

    def test_historical_archive_tampering_is_rejected(self):
        result, _ = self.perform()
        result['protocols']['1']['candidate']['address'] = '0x' + '34' * 20
        with self.assertRaisesRegex(ValueError, 'checksum'):
            validate_archive(result)

    def test_metadata_ids_unique_and_solana_case_preserved(self):
        with self.assertRaises(ValueError):
            metadata('[{"id":"1"},{"id":"1"}]')
        mint = '4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R'
        self.assertEqual(candidate('solana:' + mint)['address'], mint)
        self.assertNotEqual(candidate('solana:' + mint)['address'], mint.lower())


class ResearchCacheTests(unittest.TestCase):
    def client(self, opener, cache=None, now=NOW, budget=80):
        return Client(cache or {'version': 1, 'entries': {}, 'failures': {}}, now,
                      {'provider.example'}, opener=opener, sleep=lambda n: None, budget=budget)

    def test_restart_uses_persisted_cache(self):
        c = self.client(lambda *a, **k: io.BytesIO(b'{"value":1}'))
        first = c.read('https://provider.example/data')
        c2 = self.client(lambda *a, **k: self.fail('network called on cache hit'), copy.deepcopy(c.cache))
        self.assertEqual(c2.read('https://provider.example/data'), first)
        self.assertEqual(c2.hits, 1)

    def test_stale_cache_is_refetched_not_trusted(self):
        c = self.client(lambda *a, **k: io.BytesIO(b'1'))
        c.read('https://provider.example/data', ttl=1)
        c2 = self.client(lambda *a, **k: io.BytesIO(b'2'), c.cache, NOW + timedelta(seconds=2))
        self.assertEqual(c2.read('https://provider.example/data')['data'], 2)

    def test_corrupt_cache_rebuild_does_not_reset_ledger(self):
        c = self.client(lambda *a, **k: io.BytesIO(b'1'))
        c.read('https://provider.example/data')
        next(iter(c.cache['entries'].values()))['data'] = 99
        self.assertEqual(c.read('https://provider.example/data')['data'], 1)
        self.assertEqual(len(c.repairs), 1)

    def test_rate_limit_and_persistent_circuit_breaker(self):
        calls = []
        def limited(*a, **k):
            calls.append(1)
            raise HTTPError('url', 429, 'limited', {'Retry-After': '3600'}, None)
        c = self.client(limited)
        with self.assertRaises(Unavailable): c.read('https://provider.example/data')
        c2 = self.client(limited, c.cache)
        with self.assertRaisesRegex(Unavailable, 'cooling'): c2.read('https://provider.example/other')
        self.assertEqual(len(calls), 1)
        self.assertEqual(c.cache['failures']['provider.example']['retry_after'], (NOW+timedelta(hours=1)).isoformat())

    def test_one_missing_contract_does_not_block_another_contract(self):
        def opener(request, **kwargs):
            if request.full_url.endswith('/missing'):
                raise HTTPError('url', 404, 'not listed', {}, None)
            return io.BytesIO(b'{"ok":true}')
        c = self.client(opener)
        with self.assertRaises(Unavailable): c.read('https://provider.example/missing')
        self.assertEqual(c.read('https://provider.example/present')['data'], {'ok': True})
        with self.assertRaisesRegex(Unavailable, 'cooling'): c.read('https://provider.example/missing')

    def test_retry_after_http_date_is_persisted(self):
        def opener(*args, **kwargs):
            raise HTTPError('url',429,'limited',{'Retry-After':'Wed, 02 Dec 2026 12:00:00 GMT'},None)
        c = self.client(opener)
        with self.assertRaises(Unavailable): c.read('https://provider.example/data')
        self.assertEqual(c.cache['failures']['provider.example']['retry_after'], (NOW+timedelta(days=1)).isoformat())

    def test_timeout_retry_is_bounded(self):
        calls = []
        def offline(*a, **k):
            calls.append(1); raise URLError('offline')
        c = self.client(offline)
        with self.assertRaises(Unavailable): c.read('https://provider.example/data')
        self.assertEqual(len(calls), 2)

    def test_bad_json_never_becomes_empty_data(self):
        c = self.client(lambda *a, **k: io.BytesIO(b'not json'))
        with self.assertRaises(Unavailable): c.read('https://provider.example/data')
        self.assertFalse(c.cache['entries'])

    def test_arbitrary_and_credential_urls_are_blocked(self):
        c = self.client(lambda *a, **k: self.fail('untrusted URL fetched'))
        for url in ['http://provider.example', 'https://127.0.0.1', 'https://provider.example.evil/data',
                    'https://secret@provider.example/data', 'https://provider.example:22/data']:
            with self.subTest(url=url), self.assertRaises(Unavailable): c.read(url)

    def test_request_budget_survives_retries(self):
        c = self.client(lambda *a, **k: io.BytesIO(b'1'), budget=1)
        c.read('https://provider.example/first')
        with self.assertRaisesRegex(Unavailable, 'budget'): c.read('https://provider.example/second')

    def test_rpc_error_is_not_success_and_params_are_part_of_cache_key(self):
        c = self.client(lambda *a, **k: io.BytesIO(b'{"jsonrpc":"2.0","id":1,"error":{"code":-1}}'))
        with self.assertRaises(Unavailable): c.rpc('https://provider.example', 'eth_chainId', [])
        self.assertFalse(c.cache['entries'])


class NetworkProofTests(unittest.TestCase):
    def test_full_solana_genesis_hash_is_recognized(self):
        class Fake:
            def rpc(self, url, method, params):
                return {'data': '5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d' if method == 'getGenesisHash' else '0x539', 'observed_at': NOW.isoformat()}
        result = capabilities(Fake())
        self.assertEqual(result['solana']['rpc_verified_url'], NETWORKS['solana']['rpc'][0])

    def test_wrong_chain_never_selected(self):
        class Fake:
            def rpc(self, *args): return {'data': '0x539', 'observed_at': NOW.isoformat()}
        result = capabilities(Fake())
        self.assertFalse(result['ethereum']['rpc_verified_url'])
        self.assertEqual(result['elysium']['chain_id'], 99901)
        self.assertIsNone(result['elysium']['market'])

    def test_rpc_account_must_be_initialized_mint(self):
        class Fake:
            def rpc(self, *args): return {'data': {'value': {'owner': 'arbitrary', 'data': {}}}, 'observed_at': NOW.isoformat()}
        with self.assertRaises(ValueError):
            check_contract(Fake(), {'rpc_verified_url': 'https://rpc.example', 'chain_id': SOLANA}, 'mint')

    def test_rpc_eoa_is_not_token_contract(self):
        class Fake:
            def rpc(self, *args): return {'data': '0x', 'observed_at': NOW.isoformat()}
        with self.assertRaises(ValueError):
            check_contract(Fake(), {'rpc_verified_url': 'https://rpc.example', 'chain_id': 1}, ADDRESS)


class AttemptAccountingTests(unittest.TestCase):
    perform = ClassificationTests.perform
    def test_deferred_attempt_does_not_exhaust_budget_and_old_counter_is_preserved(self):
        class Cooling(FakeClient):
            def read(self, url, **kwargs):
                if 'api.llama.fi' in url:
                    return super().read(url, **kwargs)
                raise Unavailable('Provider cooling down: offline.example')
        first, _ = self.perform(Cooling(), rules=[])
        d = first['protocols']['1']['discovery']
        self.assertEqual(d['attempts'], 0)
        self.assertFalse(d['attempted'])
        self.assertEqual(first['summary']['protocols_with_discovery_attempt'], 0)
        d.pop('attempt_accounting_version')
        d['attempts'] = 1
        first.pop('checksum')
        first['checksum'] = digest(first)
        corrected, _ = self.perform(Cooling(), rules=[], previous=first)
        self.assertEqual(corrected['protocols']['1']['discovery']['attempts'], 0)
        self.assertEqual(next(iter(corrected['history'].values()))['prior_discovery']['attempts'], 1)


class OfficialTableTests(unittest.TestCase):
    def test_only_reviewed_table_row_and_explicit_network_context_can_match(self):
        selection = {'address': ADDRESS, 'network_clause': 'All assets are on Ethereum.',
                     'reviewed_row': 'TEST Native ' + ADDRESS}
        html = '<p>All assets are on Ethereum.</p><table><tr><td>TEST</td><td>Native</td><td>'+ADDRESS+'</td></tr></table>'
        self.assertEqual(token_table(html+'<script>do not execute</script>', selection)['token_row'], selection['reviewed_row'])
        for bad in (html.replace('Ethereum','Base'), html.replace(ADDRESS,ADDRESS.upper()),
                    html.replace('Native','Bridged'), html+html):
            with self.assertRaises(ValueError): token_table(bad, selection)


class MechanismWatchTests(unittest.TestCase):
    def test_claim_is_not_execution_and_queue_is_idempotent(self):
        source = {'source': SOURCE, 'protocol_ids': ['1'], 'kind': 'buyback',
                  'reviewed_sha256': RULE['source_sha256'], 'claim': 'Offline policy'}
        previous = {'version': 1, 'alerts_enabled': False, 'documents': {}, 'queue': {}}
        first = watch(previous, [source], FakeClient())
        second = watch(first, [source], FakeClient())
        self.assertEqual(len(second['queue']), 1)
        record = next(iter(second['documents'].values()))
        self.assertEqual(record['status'], 'documented_claim_only')
        self.assertFalse(record['execution_verified'])
        self.assertFalse(record['funding_verified'])
