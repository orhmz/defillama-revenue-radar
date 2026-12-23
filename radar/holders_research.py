"""Incremental identity discovery, strict proof gates and mechanism change queue.

Protocol IDs, network and exact addresses join evidence. Names/tickers do not.
The entire current universe is classified; candidates never enter the reviewed
registry without a curated official binding AND a fresh independent token read.
"""
import argparse
import copy
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from .holders_identity import token_address, SOLANA
from .holders_networks import NETWORKS, capabilities, check_contract
from .holders_preview import feed, number
from .holders_research_http import Client, Unavailable, digest
from .holders_transaction import locked, commit
from .holders_coingecko import PLATFORMS
from .holders_official_table import token_table
from .holders_official_json import project_json
from .holders_official_markdown import project_markdown
from .holders_official_solidity import project_solidity
from .holders_official_article import project_article
from .holders_binding_rules import index_rules, select_rule
from .holders_discovery_queue import TokenQueue, validate_items

METADATA = 'https://api.llama.fi/protocols'
STATUSES = {'Verified', 'Pending review', 'Conflicting evidence', 'No token',
            'Unsupported network', 'Insufficient evidence', 'Deprecated or migrated'}
FILENAME = 'holders-research.json'
CACHE = 'holders-research-cache.json'
REGISTRY = 'holders-research-registry.json'


def metadata(raw):
    data = json.loads(raw)
    if not isinstance(data, list) or not data:
        raise ValueError('Invalid protocol metadata')
    result = {}
    for row in data:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str) or row['id'] in result:
            raise ValueError('Duplicate or missing metadata ID')
        result[row['id']] = {k: row.get(k) for k in (
            'id', 'name', 'address', 'symbol', 'url', 'parentProtocol', 'gecko_id')}
    return result


def candidate(address):
    if not address:
        return None
    if not isinstance(address, str):
        raise ValueError('Malformed metadata token address')
    # DeFiLlama's unprefixed token address convention is Ethereum, not the
    # protocol's execution network. A token may live on a different network.
    prefix, value = address.split(':', 1) if ':' in address else ('ethereum', address)
    if prefix not in NETWORKS:
        return {'network': prefix, 'chain_id': None, 'address': value, 'supported': False}
    network = NETWORKS[prefix]
    return {'network': prefix, 'chain_id': network['chain_id'],
            'address': token_address(network['chain_id'], value), 'supported': True}


def source_proof(client, rule):
    selection = rule.get('table_selection')
    json_selection = rule.get('json_selection')
    markdown_selection = rule.get('markdown_selection')
    solidity_selection = rule.get('solidity_selection')
    article_selection = rule.get('article_selection')
    def parse(value):
        return {'sha256': hashlib.sha256(value.encode()).hexdigest(),
                'table_projection': token_table(value, selection) if selection else None,
                'json_projection': project_json(value, json_selection) if json_selection else None,
                'markdown_projection': project_markdown(value, markdown_selection) if markdown_selection else None,
                'solidity_projection': project_solidity(value, solidity_selection) if solidity_selection else None,
                'article_projection': project_article(value, article_selection) if article_selection else None}
    cache_selection = [selection, json_selection]
    if markdown_selection: cache_selection.append(markdown_selection)
    if solidity_selection: cache_selection.append({'solidity': solidity_selection})
    if article_selection: cache_selection.append({'article':article_selection})
    proof = client.read(rule['source'], tag='official-v3:' + digest(cache_selection), parse=parse, ttl=86400)
    # This digest binds the exact manually reviewed document, including token
    # role and network context. A newly mentioned address cannot self-approve.
    projection = proof['data'].get('table_projection') if selection else proof['data'].get('json_projection')
    if markdown_selection: projection = proof['data'].get('markdown_projection')
    if solidity_selection: projection = proof['data'].get('solidity_projection')
    if article_selection: projection = proof['data'].get('article_projection')
    matches = digest(projection) == rule['projection_sha256'] if selection or json_selection or markdown_selection or solidity_selection or article_selection else proof['data']['sha256'] == rule['source_sha256']
    if not matches:
        raise ValueError('Official document changed; review new version')
    additional = [source_proof(client, source) for source in rule.get('additional_sources', [])]
    return {'source': rule['source'], 'sha256': proof['source_sha256'],
            'observed_at': proof['observed_at'], 'reviewed_context': rule['context'],
            'table_projection': proof['data'].get('table_projection'),
            'json_projection': proof['data'].get('json_projection'),
            'markdown_projection': proof['data'].get('markdown_projection'),
            'solidity_projection': proof['data'].get('solidity_projection'),
            'article_projection': proof['data'].get('article_projection'), 'additional_sources': additional}


def validate_archive(doc):
    if (not isinstance(doc, dict) or type(doc.get('version')) is not int or doc['version'] != 1
            or doc.get('alerts_enabled') is not False or not isinstance(doc.get('protocols'), dict)
            or not isinstance(doc.get('history'), dict)):
        raise ValueError('Invalid research archive; refusing reset')
    for ident, row in doc['protocols'].items():
        if (not isinstance(row, dict) or row.get('protocol_id') != ident
                or row.get('status') not in STATUSES or row.get('notification_eligible') is not False):
            raise ValueError('Invalid identity classification')
    for key, record in doc['history'].items():
        if digest(record) != key:
            raise ValueError('Research history checksum mismatch')
    validate_items(doc.get('token_discovery', {}))
    if 'checksum' in doc and digest({k: v for k, v in doc.items() if k != 'checksum'}) != doc['checksum']:
        raise ValueError('Research archive checksum mismatch')


def discover(client, found, *, coingecko=True):
    """Gather independent exact-contract evidence and official-link candidates.

    This is deliberately not a promotion gate. Provider homepages are discovery
    hints, not permission to trust or crawl a site. The shadow pipeline reserves
    CoinGecko network quota for market/supply observations; standalone research
    can explicitly use both providers. Attempts remain bounded by TokenQueue.
    """
    chain, address = found['chain_id'], found['address']
    if chain not in PLATFORMS and not NETWORKS[found['network']]['market']:
        return {'evidence': [], 'errors': [], 'attempted': False,
                'status': 'unsupported_provider_network', 'official_binding_verified': False}
    requests_before = client.used
    evidence, errors = [], []
    if coingecko and chain in PLATFORMS:
        platform = PLATFORMS[chain]
        url = f'https://api.coingecko.com/api/v3/coins/{platform}/contract/{address}'
        def cg(raw):
            data = json.loads(raw)
            if token_address(chain, data.get('platforms', {}).get(platform)) != address:
                raise ValueError('Wrong network/contract in discovery')
            return {'coin_id': data.get('id'), 'token_name': data.get('name'),
                    'address': address, 'chain_id': chain,
                    'official_link_candidates_unverified': data.get('links', {}).get('homepage', []),
                    'platforms_unverified_other_networks': data.get('platforms')}
        try:
            proof = client.read(url, tag='discovery-cg-v1', parse=cg, ttl=86400)
            evidence.append(proof)
        except Unavailable as exc:
            errors.append(str(exc))
    network = NETWORKS[found['network']]['market']
    if network:
        url = f'https://api.dexscreener.com/token-pairs/v1/{network}/{address}'
        def dex(raw):
            data = json.loads(raw)
            if not isinstance(data, list):
                raise ValueError('Invalid discovery pair response')
            matches = []
            for pair in data:
                if not isinstance(pair, dict) or pair.get('chainId') != network:
                    continue
                try:
                    if token_address(chain, pair.get('baseToken', {}).get('address')) != address:
                        continue
                except (ValueError, AttributeError):
                    continue
                matches.append({'pair_address': pair.get('pairAddress'), 'base_token': pair['baseToken'],
                                'source_url_unverified': pair.get('url')})
            if not matches:
                raise ValueError('No exact token/network pairs')
            return {'chain_id': chain, 'address': address, 'matching_pairs': matches[:10],
                    'limitation': 'Pair existence is not official protocol ownership evidence'}
        try:
            evidence.append(client.read(url, tag='discovery-dex-v1', parse=dex, ttl=86400))
        except Unavailable as exc:
            errors.append(str(exc))
    attempted = client.used > requests_before
    return {'evidence': evidence, 'errors': errors, 'attempted': attempted,
            'status': 'independent_candidates_found' if evidence else 'sources_unavailable_or_no_exact_match' if attempted else 'deferred_without_provider_request',
            'official_binding_verified': False}


def research(snapshot, previous, rules, client, signal_ids=(), *, discovery_coingecko=True):
    validate_archive(previous)
    f, rows = feed(snapshot, client.now)
    stamp = client.now.isoformat()
    metadata_proof = client.read(METADATA, tag='llama-protocols-v1', parse=metadata, ttl=21600)
    metas = metadata_proof['data']
    networks = capabilities(client)
    indexed_rules = index_rules(rules)
    token_queue = TokenQueue(previous, client.now)
    protocols, registry = {}, {}
    history = copy.deepcopy(previous['history'])
    old_rows = previous['protocols']
    def priority(item):
        ident, row = item
        revenue = row.get('current_7d_usd')
        return (ident not in signal_ids, not (number(revenue) and revenue > 0),
                -(revenue if number(revenue) else 0), ident)
    queue, discovery_work = [], []
    for ident, row in sorted(rows.items(), key=priority):
        meta = metas.get(ident, {})
        rule, binding_selection = select_rule(ident, meta, indexed_rules)
        prior = old_rows.get(ident, {})
        issues = []
        status = 'Insufficient evidence'
        try:
            found = candidate(meta.get('address'))
        except ValueError as exc:
            found = None
            issues.append(str(exc))
        fingerprint = digest({'address': meta.get('address'), 'parent': meta.get('parentProtocol'), 'project_url': meta.get('url'),
                              'rule': rule})
        changed = bool(prior and prior.get('binding_fingerprint') != fingerprint)
        address_changed = bool(prior and prior.get('candidate') != found)
        if changed:
            preserved = {k: prior.get(k) for k in ('protocol_id', 'candidate', 'status',
                         'binding_fingerprint', 'official_evidence', 'independent_evidence', 'discovery', 'last_checked_at')}
            history.setdefault(digest(preserved), preserved)
        record = {'protocol_id': ident, 'protocol_name': row['name'],
                  'token_name': rule.get('token_name') if rule else None,
                  'symbol': meta.get('symbol'), 'candidate': found,
                  'protocol_networks': row['chains'],
                  'token_form': rule.get('token_form', 'unknown') if rule else 'unknown',
                  'binding_selection': binding_selection,
                  'cross_network_market_reviewed': bool(rule and rule.get('allow_cross_network_market') is True),
                  'migration': {'official_claim': rule['migration'], 'transaction_verified': False}
                               if rule and rule.get('migration') else None,
                  'official_sources': [rule['source']] if rule else [],
                  'project_url_unverified': meta.get('url'),
                  'independent_sources': [METADATA], 'official_evidence': None,
                  'independent_evidence': None, 'verified_at': None,
                  'first_seen_at': prior.get('first_seen_at', stamp), 'last_checked_at': stamp,
                  'binding_fingerprint': fingerprint, 'binding_changed': changed,
                  'address_changed': address_changed,
                  'confidence': 'unverified', 'notification_eligible': False,
                  'in_current_universe': True,
                  'priority': 'new_signal' if ident in signal_ids else 'holders_revenue' if number(row.get('current_7d_usd')) and row['current_7d_usd'] > 0 else 'remaining_universe'}
        if rule and rule.get('disposition') in ('No token', 'Deprecated or migrated'):
            try:
                record['official_evidence'] = source_proof(client, rule)
                status = 'Conflicting evidence' if rule['disposition'] == 'No token' and found else rule['disposition']
                issues.append(rule['context'])
            except (Unavailable, ValueError) as exc:
                status = 'Pending review'
                issues.append(str(exc))
        elif not meta:
            issues.append('Protocol ID absent from token metadata')
        elif found and not found['supported']:
            status = 'Unsupported network'
            issues.append('Token network has no reviewed adapter; address is an unverified candidate')
        elif not found:
            issues.append('No address evidence; absence is not proof of no token')
        elif not rule:
            status = 'Pending review'
            issues.append('Exact metadata candidate; official protocol/token binding not reviewed')
        else:
            expected = rule.get('identity')
            try:
                if (not isinstance(expected, dict) or expected['chain_id'] != found['chain_id']
                        or token_address(expected['chain_id'], expected['address']) != found['address']):
                    status = 'Conflicting evidence'
                    raise ValueError('Official binding and independent metadata disagree')
                official = source_proof(client, rule)
                record['official_evidence'] = official
                contract = check_contract(client, networks[found['network']], found['address'])
                record['independent_evidence'] = contract
                if rule.get('expected_decimals') is not None and (
                        type(rule['expected_decimals']) is not int
                        or contract.get('decimals') != rule['expected_decimals']):
                    status = 'Conflicting evidence'
                    raise ValueError('Official decimals and RPC token data disagree')
                record['independent_sources'].append(contract['source'])
                record['confidence'] = 'official_binding_and_independent_metadata_and_rpc'
                record['verified_at'] = stamp
                status = 'Verified'
                # A separately reviewed token-network binding does not imply
                # execution, explorer or revenue-proof support on the protocol L2.
                label = networks[found['network']]['label']
                cross_network = rule.get('allow_cross_network_market') is True
                if (label in row['chains'] or cross_network) and networks[found['network']]['market']:
                    registry[ident] = {'protocol_id': ident, 'name': row['name'], 'reviewed': True,
                        'protocol_chain': label, 'identity': {'verified': True,
                        'chain_id': expected['chain_id'], 'address': found['address'], 'source': rule['source']},
                        'token_network': label, 'protocol_execution_chains': row['chains'],
                        'cross_network_binding_reviewed': cross_network,
                        'review': {'official_source_sha256': official['sha256'],
                        'retrieved_at': stamp, 'method': record['confidence']}}
                else:
                    issues.append('Token identity verified; legacy market adapter does not cover this protocol/token network relation')
            except Unavailable as exc:
                status = 'Pending review'
                issues.append(str(exc))
            except (ValueError, KeyError, TypeError) as exc:
                if status != 'Conflicting evidence':
                    status = 'Pending review'
                issues.append(str(exc))
        if changed and status not in ('Verified', 'No token', 'Deprecated or migrated'):
            issues.append('Prior binding preserved; changed metadata or review policy requires fresh evidence')
        record['status'], record['issues'] = status, issues
        prior_discovery = prior.get('discovery', {}) if not changed else {}
        if (prior_discovery and prior_discovery.get('attempt_accounting_version') != 2
                and not prior_discovery.get('evidence') and prior_discovery.get('errors')
                and all('cooling down' in e or 'budget exhausted' in e for e in prior_discovery['errors'])):
            correction = {'protocol_id': ident, 'kind': 'deferred_attempt_counter_correction',
                          'prior_discovery': prior_discovery}
            history.setdefault(digest(correction), correction)
            prior_discovery = {**prior_discovery, 'attempts': max(0, prior_discovery['attempts'] - 1),
                               'attempt_accounting_version': 2, 'attempted': False,
                               'status': 'deferred_without_provider_request', 'retry_after': stamp}
        record['discovery'] = prior_discovery
        if found and found['supported'] and not rule:
            discovery_work.append((ident, found))
        protocols[ident] = record
        if status != 'Verified':
            queue.append(ident)
    # Discovery is optional provider research. All current official bindings and
    # exact-address RPC gates run first, even for zero/missing revenue products.
    # Neither expired evidence nor an earlier Verified status bypasses a gate.
    verification_requests = client.used
    for ident, found in discovery_work:
        record = protocols[ident]
        record['discovery'], record['token_discovery_key'] = token_queue.lookup(
            found, lambda value: discover(client, value) if discovery_coingecko else discover(client, value, coingecko=False))
    # Removed protocols are retained, never silently deleted or called migrated.
    for ident in old_rows.keys() - rows.keys():
        protocols[ident] = {**old_rows[ident], 'in_current_universe': False}
        registry.pop(ident, None)
    counts = dict(Counter(protocols[i]['status'] for i in rows))
    result = {'version': 1, 'alerts_enabled': False, 'observed_at': stamp,
              'source_day': f['last_completed_utc_day'], 'metadata_evidence': {k:v for k,v in metadata_proof.items() if k != 'data'},
              'protocols': protocols, 'history': history, 'queue': queue, 'networks': networks,
              'token_discovery': token_queue.items,
              'summary': {'current_protocols': len(rows), 'classified': len(rows), 'statuses': counts,
                          'effective_market_mappings': len(registry), 'unique_verified_tokens': len({
                              (r['candidate']['chain_id'], r['candidate']['address']) for r in protocols.values()
                              if r['in_current_universe'] and r['status'] == 'Verified'}),
                          'request_count': client.used, 'cache_hits': client.hits,
                          'verification_phase_requests': verification_requests,
                          'discovery_phase_requests': client.used - verification_requests,
                          'discovery_provider_policy': 'coingecko_and_dexscreener' if discovery_coingecko else 'dexscreener_only; coingecko_reserved_for_market',
                          'discovery_jobs_this_run': token_queue.jobs,
                          'unique_token_discovery_records': len(token_queue.items),
                          'unique_tokens_with_discovery_attempt': sum(x['discovery']['attempts'] > 0 for x in token_queue.items.values()),
                          'protocols_with_discovery_attempt': sum(protocols[i].get('discovery', {}).get('attempts', 0) > 0 for i in rows),
                          'discovery_deferred': sum(protocols[i].get('discovery', {}).get('status') == 'deferred_without_provider_request' for i in rows),
                          'new_protocols': len(rows.keys() - old_rows.keys()),
                          'changed_bindings': sum(protocols[i]['binding_changed'] for i in rows)},
              'errors': client.errors, 'cache_repairs': client.repairs}
    result['checksum'] = digest(result)
    validate_archive(result)
    return result, registry


def active_registry(directory, now):
    """A derived registry is usable only with its intact, recent evidence archive."""
    archive = json.loads((directory/FILENAME).read_text())
    validate_archive(archive)
    age = now - datetime.fromisoformat(archive['observed_at'])
    if not timedelta(0) <= age <= timedelta(hours=24):
        return {}
    registry = json.loads((directory/REGISTRY).read_text())
    if not isinstance(registry, dict):
        raise ValueError('Invalid effective registry')
    for ident, entry in registry.items():
        row = archive['protocols'].get(ident, {})
        identity = entry.get('identity', {}) if isinstance(entry, dict) else {}
        found = row.get('candidate') or {}
        if (row.get('status') != 'Verified' or row.get('in_current_universe') is not True
                or entry.get('protocol_id') != ident or entry.get('reviewed') is not True
                or identity.get('verified') is not True or identity.get('chain_id') != found.get('chain_id')
                or identity.get('address') != found.get('address')
                or identity.get('source') != (row.get('official_evidence') or {}).get('source')):
            raise ValueError('Derived registry/evidence conflict')
        if entry.get('cross_network_binding_reviewed') is True:
            if (row.get('cross_network_market_reviewed') is not True
                    or entry.get('protocol_execution_chains') != row.get('protocol_networks')
                    or entry.get('token_network') != entry.get('protocol_chain')):
                raise ValueError('Cross-network protocol coverage conflict')
    return registry


def run(snapshot, directory, rules, now, *, signal_ids=(), client_factory=Client, discovery_coingecko=True):
    with locked(directory):
        path = directory / FILENAME
        previous = json.loads(path.read_text()) if path.exists() else {
            'version': 1, 'alerts_enabled': False, 'protocols': {}, 'history': {}}
        validate_archive(previous)
        path = directory / CACHE
        cache_repair = None
        try:
            cache = json.loads(path.read_text()) if path.exists() else {'version': 1, 'entries': {}, 'failures': {}}
        except json.JSONDecodeError:
            cache_repair = {'action': 'rebuild_malformed_cache_only', 'old_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            cache = {'version': 1, 'entries': {}, 'failures': {}}
        hosts = {urlsplit(url).hostname for n in NETWORKS.values() for url in n['rpc']}
        hosts |= {urlsplit(r['source']).hostname for r in rules} | {'api.llama.fi', 'api.coingecko.com', 'api.dexscreener.com'}
        hosts |= {urlsplit(s['source']).hostname for r in rules for s in r.get('additional_sources', [])}
        client = client_factory(cache, now, hosts)
        if cache_repair:
            client.repairs.append(cache_repair)
        try:
            result, registry = research(snapshot, previous, rules, client, signal_ids, discovery_coingecko=discovery_coingecko)
        except Unavailable:
            # Preserve breakers even when metadata is unavailable; never replace
            # the previous classified universe or effective registry with empty.
            commit(directory, {CACHE: cache})
            raise
        commit(directory, {FILENAME: result, CACHE: cache, REGISTRY: registry})
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--rules', type=Path, default=Path('config/holders-research-sources.json'))
    args = parser.parse_args()
    ledger = args.directory / 'holders-preview.json'
    snapshot = json.loads(args.snapshot.read_text())
    day = snapshot['feeds']['holders_global']['last_completed_utc_day']
    signals = {r['protocol_id'] for r in json.loads(ledger.read_text()).get('events', {}).values()
               if r['first_period'] == day} if ledger.exists() else set()
    result = run(snapshot, args.directory,
                 json.loads(args.rules.read_text()), datetime.now(timezone.utc), signal_ids=signals)
    print(json.dumps(result['summary']))


if __name__ == '__main__':
    main()
