"""Offline failure/restart/coverage scenarios; never delivery evidence."""
import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from radar.holders_health import inspect
from radar.holders_shadow import execute
from radar.holders_research_http import Unavailable
from radar.holders_transaction import checksum, recover
from radar.holders_ledger import save
from radar.holders_gap_recovery import recover_git
from radar.holders_coingecko import market as cg_market
from radar.holders_providers import market
from radar.holders_preview import scan
from radar.holders_ledger import reconcile
from radar.holders_workflow_guard import validate_pr
from test_holders_preview import NOW, doc, old, row

ADDRESS = '0x'+'12'*20
IDENTITY = {'chain_id': 1, 'address': ADDRESS, 'verified': True, 'source': 'offline'}


def seed(directory, rows=None):
    save(directory/'holders-current.json', old(rows or [row()]))
    save(directory/'holders-preview.json', {'version': 1, 'last_day': '2026-11-29', 'events': {}})


class SafetyTests(unittest.TestCase):
    def test_workflow_ref_and_open_draft_guard(self):
        pr = {'state': 'open', 'draft': True, 'merged': False, 'head': {
            'ref': 'holders-v2-preview', 'sha': 'abc', 'repo': {'full_name': 'orhmz/defillama-revenue-radar'}}}
        validate_pr(pr, 'abc')
        for field, value in [('state','closed'), ('draft',False), ('merged',True)]:
            with self.assertRaises(ValueError): validate_pr({**pr, field:value}, 'abc')
        with self.assertRaises(ValueError): validate_pr(pr, 'newer_head')

    def test_negative_or_missing_day_cannot_create_episode(self):
        for value in (None, -100, True):
            r = row(a=20000, b=10000)
            r['daily_completed_utc']['2026-11-25'] = value
            report = scan(doc(rows=[r]), old([row()]), NOW)
            state, events = reconcile(report, {'version': 1, 'last_day': '2026-11-29', 'events': {}})
            self.assertEqual(events, [])
            self.assertEqual(report['observations'], {})
            self.assertIn('incomplete_history', report['candidates'][0]['flags'])

    def test_health_blocks_large_universe_loss_without_reset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            rows = [{**row(), 'id': str(i)} for i in range(10)]
            seed(path, rows)
            before = (path/'holders-preview.json').read_bytes()
            result = inspect(doc(rows=rows[:7]), path, NOW)
            self.assertIn('protocol_universe_drop_over_20_percent', result['blockers'])
            self.assertEqual(before, (path/'holders-preview.json').read_bytes())

    def test_market_and_research_outage_do_not_erase_revenue_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            seed(path)
            def unavailable(*a, **k): raise Unavailable('offline metadata')
            def market_failure(*a, **k): raise HTTPError('url', 429, 'limited', {}, None)
            result = execute(path, doc(rows=[row(a=20000, b=10000)]), NOW, [],
                             research_runner=unavailable, market_validator=market_failure)
            self.assertEqual(result['advance_first'], 'advanced_preview')
            self.assertEqual(result['advance_repeat'], 'same_period_preserved')
            self.assertEqual(result['market'], 'incomplete')
            ledger = json.loads((path/'holders-preview.json').read_text())
            self.assertEqual(len(ledger['events']), 1)
            self.assertFalse(next(iter(ledger['events'].values()))['notification_eligible'])

    def test_tampered_redo_journal_does_not_write_any_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            records = {'holders-report.json': {'alerts_enabled': False}}
            payload = {'version': 2, 'records': records, 'sha256': checksum(records)}
            payload['records']['holders-report.json']['alerts_enabled'] = True
            (path/'holders-transaction.json').write_text(json.dumps(payload))
            with self.assertRaisesRegex(ValueError, 'checksum'): recover(path)
            self.assertFalse((path/'holders-report.json').exists())

    def test_legacy_journal_is_replayed_not_discarded_on_upgrade(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            records = {'holders-report.json': {'alerts_enabled': False}}
            (path/'holders-transaction.json').write_text(json.dumps(records))
            recover(path)
            self.assertEqual(json.loads((path/'holders-report.json').read_text()), records['holders-report.json'])


class ProviderTests(unittest.TestCase):
    def payload(self):
        return {'platforms': {'ethereum': ADDRESS}, 'market_data': {
            'last_updated': NOW.isoformat(), 'current_price': {'usd': 2},
            'market_cap': {'usd': 100}, 'fully_diluted_valuation': {'usd': 200},
            'total_volume': {'usd': 0}, 'circulating_supply': 50, 'max_supply': None}}

    def test_exact_provider_contract_and_zero_volume(self):
        result = cg_market(IDENTITY, NOW, fetcher=lambda u: self.payload())
        self.assertEqual(result['volume_24h'], 0)
        self.assertIsNone(result['max_supply'])
        self.assertIsNone(result['liquidity'])
        self.assertEqual(result['volume_scope'], 'provider_aggregate_token_volume')

    def test_wrong_network_address_and_stale_quote_rejected(self):
        for change in ('wrong_address', 'wrong_network', 'stale', 'malformed'):
            data = self.payload()
            if change == 'wrong_address': data['platforms']['ethereum'] = '0x'+'34'*20
            if change == 'wrong_network': data['platforms'] = {'base': ADDRESS}
            if change == 'stale': data['market_data']['last_updated'] = '2025-01-01T00:00:00Z'
            if change == 'malformed': data['market_data'] = []
            with self.subTest(change=change), self.assertRaises(ValueError):
                cg_market(IDENTITY, NOW, fetcher=lambda u: data)

    def test_verified_alternate_provider_does_not_invent_liquidity(self):
        with patch('radar.holders_providers.dex_market', side_effect=OSError('offline')), patch(
                'radar.holders_providers.cg_market', return_value=cg_market(IDENTITY, NOW, fetcher=lambda u: self.payload())):
            result = market(IDENTITY, 30, clock=lambda: NOW, raw=True)
        self.assertEqual(result['price_usd'], 2)
        self.assertIsNone(result['liquidity'])
        self.assertIn('dexscreener', result['provider_errors'])

    def test_provider_outage_circuit_stops_per_token_retry_storm(self):
        state = {}
        dex = {'source': 'dex', 'observed_at': NOW.isoformat(), 'volume_24h': 5,
               'liquidity': 20, 'volume_scope': 'selected pool only'}
        with patch('radar.holders_providers.dex_market', return_value=dex), patch(
                'radar.holders_providers.cg_market', side_effect=OSError('offline')) as cg:
            for _ in range(3): market(IDENTITY, 0, clock=lambda: NOW, raw=True, provider_state=state)
            self.assertEqual(cg.call_count, 1)


class GitHistoryRecoveryTests(unittest.TestCase):
    def test_all_old_reviews_recovered_once_without_ledger_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp); state = repo/'state'; state.mkdir()
            def git(*args): return subprocess.check_output(['git', '-C', str(repo), *args], text=True, stderr=subprocess.DEVNULL)
            git('init', '-b', 'holders-v2-state-preview')
            git('config', 'user.name', 'Offline Test'); git('config', 'user.email', 'test@example.invalid')
            for n in (1, 2):
                save(state/'holders-gap-review.json', {'mode': 'retrospective_revised_history',
                     'alerts_enabled': False, 'days': [], 'events': [], 'fixture_revision': n})
                git('add', 'state'); git('commit', '-m', 'offline review')
            result = recover_git(repo, state)
            self.assertEqual(result['unique_reviews_preserved'], 2)
            self.assertEqual(result['notifications_imported'], 0)
            before = (state/'holders-gap-history.json').read_bytes()
            recover_git(repo, state)
            self.assertEqual(before, (state/'holders-gap-history.json').read_bytes())
            self.assertFalse((state/'holders-preview.json').exists())


class ProviderIsolationTests(unittest.TestCase):
    def test_resource_404_does_not_disable_unrelated_token(self):
        state={}
        dex={'source':'dex','observed_at':NOW.isoformat(),'volume_24h':5,'liquidity':20}
        cg={'source':'cg','observed_at':NOW.isoformat(),'market_cap':10,'max_supply':100,'supply_status':'offline_fixture'}
        with patch('radar.holders_providers.dex_market',return_value=dex), patch(
                'radar.holders_providers.cg_market',side_effect=[HTTPError('url',404,'missing',{},None),cg]) as provider:
            missing=market(IDENTITY,None,clock=lambda:NOW,raw=True,provider_state=state)
            self.assertEqual(missing['provider_diagnostics']['coingecko']['http_status'],404)
            present=market({**IDENTITY,'address':'0x'+'34'*20},None,clock=lambda:NOW,raw=True,provider_state=state)
            self.assertEqual(provider.call_count,2)
            self.assertEqual(present['max_supply'],100)

    def test_429_is_provider_wide_and_diagnosable(self):
        state={}
        with patch('radar.holders_providers.dex_market',return_value={'source':'dex','observed_at':NOW.isoformat()}), patch(
                'radar.holders_providers.cg_market',side_effect=HTTPError('url',429,'limited',{},None)) as cg:
            result=market(IDENTITY,None,clock=lambda:NOW,raw=True,provider_state=state)
            market(IDENTITY,None,clock=lambda:NOW,raw=True,provider_state=state)
            self.assertEqual(cg.call_count,1)
            self.assertTrue(result['provider_diagnostics']['coingecko']['provider_circuit_opened'])
            self.assertEqual(result['provider_diagnostics']['coingecko']['http_status'],429)

    def test_cached_payload_cannot_refresh_old_provider_quote_timestamp(self):
        from datetime import timedelta
        from radar.holders_research_http import Client
        import io
        payload=ProviderTests().payload()
        c=Client({'version':1,'entries':{},'failures':{}},NOW,{'provider.example'},
                 opener=lambda *a,**k:io.BytesIO(json.dumps(payload).encode()))
        c.read('https://provider.example/quote',ttl=86400)
        later=NOW+timedelta(hours=7)
        restarted=Client(c.cache,later,{'provider.example'},opener=lambda *a,**k:self.fail('cache should hit'))
        with self.assertRaisesRegex(ValueError,'Stale'):
            cg_market(IDENTITY,later,fetcher=lambda u:restarted.read('https://provider.example/quote')['data'])
        self.assertEqual(restarted.hits,1)
