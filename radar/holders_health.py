"""Independent fail-closed preview health checks and immutable run manifests."""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .holders_ledger import load, save
from .holders_preview import feed, number
from .holders_research import validate_archive
from .holders_research_http import digest
from .holders_transaction import locked, commit


def history_quality(rows, day):
    days = [(datetime.fromisoformat(day).date() - timedelta(days=i)).isoformat() for i in range(14)]
    incomplete, invalid = [], {}
    for ident, row in rows.items():
        series = row.get('daily_completed_utc')
        if not isinstance(series, dict):
            raise ValueError('Invalid daily history schema')
        if not all(number(series.get(d)) for d in days):
            incomplete.append(ident)
        bad = {d: series[d] for d in days if series.get(d) is not None and not number(series[d])}
        if bad:
            invalid[ident] = bad
    return {'complete_protocols': len(rows) - len(incomplete),
            'incomplete_protocol_ids': sorted(incomplete), 'invalid_observations': invalid}


def inspect(snapshot, directory, now):
    ledger = load(directory / 'holders-preview.json')
    if not (directory / 'holders-preview.json').is_file():
        raise ValueError('Missing ledger; health recovery cannot bootstrap it')
    f, rows = feed(snapshot, now)
    prior_f, prior_rows = feed(json.loads((directory / 'holders-current.json').read_text()), now, fresh=False)
    if ledger['last_day'] != prior_f['last_completed_utc_day']:
        raise ValueError('Inconsistent durable state')
    quality = history_quality(rows, f['last_completed_utc_day'])
    prior_quality = history_quality(prior_rows, prior_f['last_completed_utc_day'])
    blockers, warnings = [], []
    if not rows or len(rows) < len(prior_rows) * .8:
        blockers.append('protocol_universe_drop_over_20_percent')
    if quality['complete_protocols'] < prior_quality['complete_protocols'] * .8:
        blockers.append('usable_history_drop_over_20_percent')
    if quality['incomplete_protocol_ids']:
        warnings.append('partial_history')
    if quality['invalid_observations']:
        warnings.append('invalid_or_negative_observations')
    if (datetime.fromisoformat(f['last_completed_utc_day']) - datetime.fromisoformat(ledger['last_day'])).days > 1:
        warnings.append('missed_scan_gap_requires_retrospective_review')
    research_path = directory / 'holders-research.json'
    if research_path.exists():
        research = json.loads(research_path.read_text())
        validate_archive(research)
        if research['summary']['statuses'].get('Conflicting evidence', 0):
            warnings.append('token_identity_conflicts_quarantined')
        if research['summary']['statuses'].get('Verified', 0) < len(rows):
            warnings.append('identity_coverage_partial')
        if now - datetime.fromisoformat(research['observed_at']) > timedelta(hours=24):
            warnings.append('research_stale')
    else:
        warnings.append('research_not_run')
    return {'version': 1, 'alerts_enabled': False, 'observed_at': now.isoformat(),
            'status': 'blocked' if blockers else 'degraded' if warnings else 'healthy_preview',
            'source_day': f['last_completed_utc_day'], 'source': f['source'],
            'total_protocols': len(rows), 'quality': quality,
            'ledger_events': len(ledger['events']), 'ledger_sha256': digest(ledger),
            'blockers': blockers, 'warnings': warnings,
            'delivery_status': 'disabled_preview; device_delivery_unverified'}


def record_run(directory, health, run_id, code_sha, previous_state_sha, step_results, started_at):
    with locked(directory):
        path = directory / 'holders-run-history.json'
        history = json.loads(path.read_text()) if path.exists() else {'version': 1, 'alerts_enabled': False, 'runs': {}}
        if history.get('version') != 1 or history.get('alerts_enabled') is not False or not isinstance(history.get('runs'), dict):
            raise ValueError('Invalid run history')
        ledger = load(directory / 'holders-preview.json')
        report_path = directory / 'holders-report.json'
        report = json.loads(report_path.read_text()) if report_path.exists() else {}
        research_path = directory / 'holders-research.json'
        research = json.loads(research_path.read_text()) if research_path.exists() else {}
        # Only a normal advance in THIS run creates new events; an old persisted
        # report on a same-day rescan must never be counted again.
        new = len(report.get('preview_events', [])) if step_results.get('advance_first') == 'advanced_preview' else 0
        record = {'run_id': run_id, 'code_sha': code_sha, 'previous_state_sha': previous_state_sha,
                  'run_url': f'https://github.com/orhmz/defillama-revenue-radar/actions/runs/{run_id}',
                  'started_at': started_at, 'finished_at': health['observed_at'],
                  'state_sha_resolution': 'Containing state commit; exact resulting SHA is in workflow commit-receipt artifact',
                  'source_day': ledger['last_day'], 'health': health,
                  'research_summary': research.get('summary'), 'steps': step_results,
                  'new_events': new, 'ledger_events': len(ledger['events']),
                  'same_period_repeat_preserved': step_results.get('advance_repeat') == 'same_period_preserved',
                  'notification_eligible_count': 0, 'delivery_status': 'disabled_preview',
                  'notification_event_id_is_not_delivery_id': True}
        # A retry of the same GitHub attempt is idempotent. GitHub run_attempt
        # is part of the key, so a later independent attempt remains auditable.
        key = str(run_id) + ':' + os.environ.get('GITHUB_RUN_ATTEMPT', '1')
        history['runs'].setdefault(key, record)
        commit(directory, {'holders-health.json': health, 'holders-run-history.json': history})
        return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    health = inspect(json.loads(args.snapshot.read_text()), args.directory, datetime.now(timezone.utc))
    if args.record:
        steps = json.loads(Path(os.environ['HOLDERS_STEP_RESULTS']).read_text())
        record_run(args.directory, health, os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_SHA'],
                   os.environ['HOLDERS_PREVIOUS_STATE_SHA'], steps, os.environ['HOLDERS_STARTED_AT'])
    else:
        save(Path('out/holders-preflight.json'), health)
    print(json.dumps({k: v for k, v in health.items() if k != 'quality'}))
    return 1 if health['blockers'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
