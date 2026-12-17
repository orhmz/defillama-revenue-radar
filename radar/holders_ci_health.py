"""Read-only GitHub CI health and durable repair queue; never rerun or edit code."""
import argparse
import copy
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .holders_research_http import Client, Unavailable, digest
from .holders_transaction import locked, commit
from .holders_github_http import github_opener

REPO = 'orhmz/defillama-revenue-radar'
BRANCH = 'holders-v2-preview'
URL = f'https://api.github.com/repos/{REPO}/actions/runs?branch={BRANCH}&per_page=100'
CAPTURE = 'Holders V2 direct capture preview'
FILENAME = 'holders-ci-health.json'


def stamp(value):
    if not isinstance(value, str):
        raise ValueError('Missing GitHub timestamp')
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('Missing GitHub timestamp timezone')
    return result


def parse(raw):
    doc = json.loads(raw)
    if (not isinstance(doc, dict) or type(doc.get('total_count')) is not int
            or doc['total_count'] < 0 or not isinstance(doc.get('workflow_runs'), list)):
        raise ValueError('Malformed GitHub run list')
    runs = []
    for r in doc['workflow_runs']:
        if not isinstance(r, dict):
            raise ValueError('Malformed GitHub run')
        if r.get('head_branch') != BRANCH:
            continue
        if (r.get('head_repository') or {}).get('full_name') != REPO:
            continue
        if r.get('name') != 'Tests' and not str(r.get('name', '')).startswith('Holders V2 '):
            continue
        ident, attempt, sha = r.get('id'), r.get('run_attempt'), r.get('head_sha')
        if (type(ident) is not int or ident <= 0 or type(attempt) is not int or attempt <= 0
                or not isinstance(sha, str) or len(sha) != 40
                or any(c not in '0123456789abcdef' for c in sha)
                or r.get('html_url') != f'https://github.com/{REPO}/actions/runs/{ident}'):
            raise ValueError('Invalid GitHub run identity')
        if r.get('status') not in ('queued', 'in_progress', 'completed', 'waiting', 'pending', 'requested'):
            raise ValueError('Unknown GitHub run status')
        if r['status'] == 'completed' and r.get('conclusion') not in (
                'success', 'failure', 'cancelled', 'timed_out', 'action_required',
                'neutral', 'skipped', 'stale', 'startup_failure'):
            raise ValueError('Unknown GitHub run conclusion')
        for key in ('created_at', 'updated_at'):
            stamp(r.get(key))
        runs.append({key: r.get(key) for key in ('id', 'run_attempt', 'head_sha', 'name',
                    'event', 'html_url', 'created_at', 'updated_at', 'status', 'conclusion')})
    return {'runs': runs, 'total_count': doc['total_count'],
            'coverage': 'bounded_recent_100_runs' if doc['total_count'] > 100 else 'available_branch_history'}


def observe(previous, client, code_sha):
    if (previous.get('version') != 1 or previous.get('alerts_enabled') is not False
            or not isinstance(previous.get('repair_queue'), dict)):
        raise ValueError('Invalid CI health archive; refusing reset')
    if previous.get('checksum') != digest({k:v for k,v in previous.items() if k != 'checksum'}):
        raise ValueError('CI health checksum mismatch; refusing reset')
    result = copy.deepcopy(previous)
    now = client.now
    result.update(observed_at=now.isoformat(), code_sha=code_sha, error=None)
    try:
        proof = client.read(URL, tag='preview-ci-health-v1', parse=parse, ttl=60)
        data = proof['data']
        if any(stamp(r['updated_at']) > now + timedelta(minutes=5) for r in data['runs']):
            raise Unavailable('Future GitHub run observation')
        result['last_successful_observation'] = {k:v for k,v in proof.items() if k != 'data'}
        result['runs'], result['coverage'] = data['runs'], data['coverage']
        result['source_status'] = 'observed'
        for r in data['runs']:
            key = str(r['id']) + ':' + str(r['run_attempt'])
            if r['status'] == 'completed' and r['conclusion'] not in ('success', 'neutral', 'skipped'):
                result['repair_queue'].setdefault(key, {
                    'task_id': 'CI-' + key, 'run': r, 'first_observed_at': now.isoformat(),
                    'status': 'needs_root_cause_and_regression_test', 'automatic_fix_attempts': 0,
                    'automatic_code_changes_allowed': False,
                    'resume_condition': 'new_code_sha_or_new_run_attempt_or_reviewed_cause_change',
                    'required_gates': ['reproduce', 'regression_test', 'isolated_fix', 'tests', 'real_ci', 'evidence']})
        # New successful runs do not erase historical failures or invent a fix.
        # A newer attempt is an observation; root-cause acceptance remains separate.
        for item in result['repair_queue'].values():
            failed = item['run']
            newer = [r for r in data['runs'] if r['name'] == failed['name'] and
                     r['status'] == 'completed' and r['conclusion'] == 'success' and
                     stamp(r['updated_at']) > stamp(failed['updated_at'])]
            if newer:
                item['latest_later_success'] = max(newer, key=lambda r: stamp(r['updated_at']))
                item['root_cause_fix_verified'] = False
        successful = [r for r in data['runs'] if r['name'] == CAPTURE and r['conclusion'] == 'success'
                      and r['status'] == 'completed']
        latest = max(successful, key=lambda r: stamp(r['updated_at'])) if successful else None
        result['latest_successful_capture'] = latest
        result['scan_freshness'] = ('no_success_in_observed_window' if latest is None else
            'missed_expected_scan' if now - stamp(latest['updated_at']) > timedelta(hours=9) else 'recent_capture')
        result['current_code_failures'] = [r for r in data['runs'] if r['head_sha'] == code_sha
            and r['status'] == 'completed' and r['conclusion'] not in ('success', 'neutral', 'skipped')]
        result['status'] = 'degraded' if result['current_code_failures'] or result['scan_freshness'] != 'recent_capture' else 'observed_no_current_failure'
    except Unavailable as exc:
        # Keep the last observed run list and repair tasks, but never call stale
        # cached success a current check. Persistent breaker still survives.
        result.update(status='unavailable', source_status='unavailable', error=str(exc))
    result['checksum'] = digest({k:v for k,v in result.items() if k != 'checksum'})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    with locked(args.directory):
        path = args.directory / FILENAME
        previous = json.loads(path.read_text()) if path.exists() else {
            'version':1, 'alerts_enabled':False, 'repair_queue':{}}
        if not path.exists(): previous['checksum'] = digest(previous)
        cache_path = args.directory / 'holders-research-cache.json'
        cache = json.loads(cache_path.read_text())
        client = Client(cache, datetime.now(timezone.utc), {'api.github.com'}, budget=2,
                        opener=github_opener())
        result = observe(previous, client, os.environ['GITHUB_SHA'])
        commit(args.directory, {FILENAME:result, 'holders-research-cache.json':cache})
    print(json.dumps({k:result.get(k) for k in ('status','coverage','scan_freshness','source_status')}))


if __name__ == '__main__': main()
