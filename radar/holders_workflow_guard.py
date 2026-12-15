"""Fail closed if the isolated draft PR/ref changed before a state-writing job."""
import os
from .holders_http import fetch
from .holders_github_http import github_opener


def validate_pr(pr, code_sha):
    if (pr.get('state') != 'open' or pr.get('draft') is not True or pr.get('merged') is not False
            or pr.get('head', {}).get('ref') != 'holders-v2-preview'
            or pr.get('head', {}).get('sha') != code_sha
            or pr.get('head', {}).get('repo', {}).get('full_name') != 'orhmz/defillama-revenue-radar'):
        raise ValueError('PR #35 is not the expected current isolated draft')


def main():
    if (os.environ.get('GITHUB_REPOSITORY') != 'orhmz/defillama-revenue-radar'
            or os.environ.get('GITHUB_REF') != 'refs/heads/holders-v2-preview'):
        raise ValueError('State writes require the isolated preview repository/ref')
    validate_pr(fetch('https://api.github.com/repos/orhmz/defillama-revenue-radar/pulls/35',
                      opener=github_opener()),
                os.environ['GITHUB_SHA'])
    print('Open draft PR #35 and current code SHA verified')


if __name__ == '__main__':
    main()
