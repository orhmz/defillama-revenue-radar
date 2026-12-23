"""Recover immutable retrospective reviews from a full preview Git history.

Only the authorized preview workflow calls this on its isolated checkout.
Never imports these candidates into the event ledger or delivery history.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path
from .holders_gap_history import FILENAME, updated_history, review_id, validate_review
from .holders_transaction import locked, commit


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True)


def recover_git(repo, directory):
    if git(repo, 'branch', '--show-current').strip() != 'holders-v2-state-preview':
        raise ValueError('Historical recovery requires preview state checkout')
    if git(repo, 'rev-parse', '--is-shallow-repository').strip() != 'false':
        raise ValueError('Full Git history required; cannot claim complete recovery')
    commits = git(repo, 'log', '--format=%H', '--reverse', '--', 'state/holders-gap-review.json').splitlines()
    with locked(directory):
        archive = updated_history(directory)
        if archive is None:
            path = directory / FILENAME
            archive = json.loads(path.read_text()) if path.exists() else {'version': 1, 'alerts_enabled': False, 'reviews': {}}
        path = directory / 'holders-gap-provenance.json'
        provenance = json.loads(path.read_text()) if path.exists() else {'version': 1, 'alerts_enabled': False, 'commits': {}}
        if provenance.get('version') != 1 or provenance.get('alerts_enabled') is not False or not isinstance(provenance.get('commits'), dict):
            raise ValueError('Invalid gap provenance; refusing reset')
        for sha in commits:
            if not re.fullmatch('[0-9a-f]{40}', sha):
                raise ValueError('Invalid Git commit')
            if sha in provenance['commits']:
                continue
            try:
                raw = git(repo, 'show', f'{sha}:state/holders-gap-review.json')
                review = json.loads(raw)
                validate_review(review)
                ident = review_id(review)
                archive['reviews'].setdefault(ident, {'review': review, 'recovery': None})
                provenance['commits'][sha] = {'review_id': ident,
                    'source': f'https://github.com/orhmz/defillama-revenue-radar/blob/{sha}/state/holders-gap-review.json',
                    'status': 'retrospective_only', 'delivery_verified': False}
            except (ValueError, subprocess.CalledProcessError) as exc:
                # Keep an explicit failure. An invalid historical blob never
                # becomes a successful recovery or overwrites the current state.
                provenance['commits'][sha] = {'status': 'rejected', 'error': type(exc).__name__}
        commit(directory, {FILENAME: archive, 'holders-gap-provenance.json': provenance})
        return {'git_commits_examined': len(commits), 'unique_reviews_preserved': len(archive['reviews']),
                'rejected': sum(r['status'] == 'rejected' for r in provenance['commits'].values()),
                'notifications_imported': 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('repo', type=Path)
    args = parser.parse_args()
    print(json.dumps(recover_git(args.repo, args.repo / 'state')))


if __name__ == '__main__':
    main()
