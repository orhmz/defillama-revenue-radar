"""Run V2 maintenance separately from revenue durability; no message transport."""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from .holders_capture import capture
from .holders_advance import advance
from .holders_health import inspect, record_run
from .holders_research import run as research_run, active_registry
from .holders_research_http import Unavailable, Client
from .holders_live_validation import validate
from .holders_ledger import save, load
from .holders_transaction import locked, commit


def execute(directory, incoming, now, rules, *, research_runner=research_run, market_validator=validate):
    health = inspect(incoming, directory, now)
    save(Path('out/holders-preflight.json'), health)
    if health['blockers']:
        raise ValueError('Preflight blocked: ' + ','.join(health['blockers']))
    steps = {}
    registry = {}
    try:
        # Optional token discovery must not consume the supply provider's quota
        # before market enrichment. Existing breakers still expire naturally;
        # no cache or retry-after is reset to force a request.
        result = research_runner(incoming, directory, rules, now, discovery_coingecko=False,
            signal_ids={e['protocol_id'] for e in load(directory/'holders-preview.json')['events'].values()
                        if e['first_period'] == incoming['feeds']['holders_global']['last_completed_utc_day']})
        steps['research'] = 'classified_current_universe'
        steps['research_summary'] = result['summary']
        registry = active_registry(directory, now)
    except Unavailable as exc:
        steps['research'] = 'unavailable; previous_research_preserved; enrichment_disabled'
        steps['research_error'] = str(exc)
    # Revenue events survive provider failure. Research/enrichment never sends
    # notifications, and a partial enrichment is not an acceptance success.
    steps['advance_first'] = advance(incoming, directory, now, enrichment_enabled=False)
    before = (directory/'holders-preview.json').read_bytes()
    steps['advance_repeat'] = advance(incoming, directory, now, enrichment_enabled=False)
    if before != (directory/'holders-preview.json').read_bytes():
        raise ValueError('Same-period repeat mutated ledger')
    with locked(directory):
        cache_path = directory/'holders-research-cache.json'
        cache = json.loads(cache_path.read_text()) if cache_path.exists() else {'version':1,'entries':{},'failures':{}}
        client = Client(cache, now, {'api.coingecko.com'}, budget=24)
        def coingecko_fetch(url):
            # Cache raw CG data only: its own quote timestamp is still validated
            # on every use. Never stamp cached Dex pool data as a fresh quote.
            return client.read(url, tag='market-coingecko-v1', ttl=1800)['data']
        try:
            market = market_validator(incoming, registry, now, coingecko_fetcher=coingecko_fetch)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            market = {'status': 'incomplete', 'acceptance_status': 'incomplete',
                      'alerts_enabled': False, 'error': str(exc), 'observed_at': now.isoformat()}
        market['persistent_provider_cache'] = {'requests':client.used, 'cache_hits':client.hits,
            'errors':client.errors, 'repairs':client.repairs,
            'scope':'CoinGecko raw responses; provider quote timestamps still checked'}
        commit(directory, {'holders-research-cache.json':cache})
    save(directory/'holders-market-audit.json', market)
    steps['market'] = market['status']
    steps['market_acceptance'] = market['acceptance_status']
    return steps


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--rules', type=Path, default=Path('config/holders-research-sources.json'))
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    incoming = capture(now)
    save(Path('out/next.json'), incoming)
    steps = execute(args.directory, incoming, now, json.loads(args.rules.read_text()))
    # Independent interpreter reloads state. Its stdout is evidence, not assumed.
    process = subprocess.run([sys.executable, '-m', 'radar.holders_advance', 'out/next.json',
                              str(args.directory)], check=True, capture_output=True, text=True)
    if process.stdout.strip() != 'same_period_preserved':
        raise ValueError('Unexpected independent restart result')
    steps['independent_restart'] = process.stdout.strip()
    tests = json.loads(Path('out/test-result.json').read_text())
    if tests.get('successful') is not True:
        raise ValueError('Missing successful regression evidence')
    steps['tests'] = tests
    health = inspect(incoming, args.directory, datetime.now(timezone.utc))
    if steps['market_acceptance'] != 'complete':
        health['warnings'].append('market_extended_fields_incomplete')
        health['status'] = 'degraded'
    if steps['market'] != 'passed' or steps['research'] != 'classified_current_universe':
        health['warnings'].append('provider_failure_partial_run')
        health['status'] = 'degraded'
    record_run(args.directory, health, os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_SHA'],
               os.environ['HOLDERS_PREVIOUS_STATE_SHA'], steps, now.isoformat())
    result = {'steps': steps, 'health_status': health['status'], 'alerts_enabled': False,
              'critical_provider_failure': steps['market'] != 'passed' or steps['research'] != 'classified_current_universe'}
    save(Path('out/completion.json'), result)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
