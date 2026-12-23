"""Scoped, read-only GitHub transport using the existing workflow credential.

No extra permissions, credential persistence, or authenticated redirects. Only
the two reviewed public API reads may receive the token.
"""
import os
import urllib.request
from .holders_research_http import NoRedirect, Unavailable

ROOT = 'https://api.github.com/repos/orhmz/defillama-revenue-radar/'
URLS = frozenset((ROOT + 'pulls/35',
    ROOT + 'actions/runs?branch=holders-v2-preview&per_page=100'))


def github_opener(token=None, transport=None):
    credential = os.environ.get('GITHUB_TOKEN', '') if token is None else token
    send = transport or urllib.request.build_opener(NoRedirect()).open

    def open_read(request, timeout):
        if (request.full_url not in URLS or request.get_method() != 'GET'
                or request.data is not None):
            raise Unavailable('Unapproved GitHub read')
        if credential:
            request.add_unredirected_header('Authorization', 'Bearer ' + credential)
        request.add_header('Accept', 'application/vnd.github+json')
        request.add_header('X-GitHub-Api-Version', '2022-11-28')
        return send(request, timeout=timeout)

    return open_read
