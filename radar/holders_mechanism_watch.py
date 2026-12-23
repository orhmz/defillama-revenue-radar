"""Version official mechanism documents without turning prose into chain proof."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from .holders_research_http import Client, Unavailable, digest
from .holders_transaction import locked, commit

KINDS = {'protocol_revenue', 'holders_revenue', 'buyback', 'buyback_and_burn',
         'staking_revenue', 'revenue_sharing', 'treasury_accumulation',
         'fee_distribution', 'token_emissions', 'incentive_yield'}


def watch(previous, sources, client):
    if (previous.get('version') != 1 or previous.get('alerts_enabled') is not False
            or not isinstance(previous.get('documents'), dict) or not isinstance(previous.get('queue'), dict)):
        raise ValueError('Invalid mechanism archive; refusing reset')
    result = json.loads(json.dumps(previous))
    for source in sources:
        if source['kind'] not in KINDS:
            raise ValueError('Unknown mechanism kind')
        key = digest([source['source'], source['protocol_ids'], source['kind']])
        previous_doc = result['documents'].get(key)
        try:
            proof = client.read(source['source'], tag='mechanism-doc-v1', ttl=86400,
                                parse=lambda raw: {'sha256': hashlib.sha256(raw.encode()).hexdigest()})
            sha = proof['source_sha256']
            job_id = digest([key, sha])
            unchanged_reviewed = sha == source['reviewed_sha256']
            record = {'source': source['source'], 'protocol_ids': source['protocol_ids'],
                      'kind': source['kind'], 'sha256': sha, 'checked_at': proof['observed_at'],
                      'status': 'documented_claim_only' if unchanged_reviewed else 'changed_document_needs_review',
                      'official_claim': source['claim'] if unchanged_reviewed else None,
                      'funding_verified': False, 'execution_verified': False,
                      'burn_verified': False, 'distribution_verified': False,
                      'notification_eligible': False}
            if previous_doc and previous_doc.get('sha256') != sha:
                result.setdefault('history', {}).setdefault(digest(previous_doc), previous_doc)
            result['documents'][key] = record
            result['queue'].setdefault(job_id, {'document': key, 'source_sha256': sha,
                'status': 'needs_funding_and_execution_proof' if unchanged_reviewed else 'needs_official_claim_review',
                'reason': 'A token transfer or swap alone is not revenue-funded buyback proof',
                'created_at': client.now.isoformat()})
        except Unavailable as exc:
            # Do not replace the last observed document with an empty document.
            result.setdefault('errors', {})[key] = {'error': str(exc), 'observed_at': client.now.isoformat()}
    result['observed_at'] = client.now.isoformat()
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--sources', type=Path, default=Path('config/holders-mechanism-sources.json'))
    args = parser.parse_args()
    sources = json.loads(args.sources.read_text())
    with locked(args.directory):
        path = args.directory / 'holders-mechanism-watch.json'
        previous = json.loads(path.read_text()) if path.exists() else {'version': 1, 'alerts_enabled': False, 'documents': {}, 'queue': {}}
        cache_path = args.directory / 'holders-research-cache.json'
        cache = json.loads(cache_path.read_text()) if cache_path.exists() else {'version': 1, 'entries': {}, 'failures': {}}
        client = Client(cache, datetime.now(timezone.utc), {urlsplit(s['source']).hostname for s in sources}, budget=12)
        result = watch(previous, sources, client)
        commit(args.directory, {'holders-mechanism-watch.json': result, 'holders-research-cache.json': cache})
        print(json.dumps({'documents': len(result['documents']), 'pending_evidence_jobs': len(result['queue']),
                          'complete_mechanisms_verified': 0, 'errors': len(result.get('errors', {}))}))


if __name__ == '__main__':
    main()
