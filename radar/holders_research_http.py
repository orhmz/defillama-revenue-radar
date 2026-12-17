"""Bounded, allowlisted research reads with persistent cache and circuit breakers.

Only cache entries may be rebuilt. Ledger/identity history is never reset here.
Remote content is data: no evaluation, shell commands or discovered URL crawling.
"""
import hashlib
import json
import time
import urllib.request
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


class Unavailable(ValueError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Unavailable("Redirect requires source review")


class Client:
    def __init__(self, cache, now, allowed_hosts, budget=80, opener=None, sleep=time.sleep):
        if (not isinstance(cache, dict) or cache.get('version') != 1
                or not isinstance(cache.get('entries'), dict)
                or not isinstance(cache.get('failures'), dict)):
            raise ValueError('Invalid research cache envelope')
        self.cache, self.now, self.allowed_hosts = cache, now, set(allowed_hosts)
        self.budget, self.used, self.hits = budget, 0, 0
        self.opener = opener or urllib.request.build_opener(NoRedirect()).open
        self.sleep, self.errors, self.repairs = sleep, [], []

    def read(self, url, *, body=None, ttl=21600, tag='json', parse=json.loads):
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.hostname not in self.allowed_hosts
                or parsed.username or parsed.password or parsed.port not in (None, 443)
                or parsed.fragment):
            raise Unavailable('Unapproved research URL')
        key = digest([url, body, tag])
        entry = self.cache['entries'].get(key)
        if entry:
            try:
                if entry['data_sha256'] != digest(entry['data']):
                    raise ValueError('checksum')
                observed = datetime.fromisoformat(entry['observed_at'])
                expires = datetime.fromisoformat(entry['expires_at'])
                if observed <= self.now < expires:
                    self.hits += 1
                    return entry
            except (KeyError, TypeError, ValueError):
                self.repairs.append({'cache_key': key, 'action': 'discard_corrupt_cache_only'})
                self.cache['entries'].pop(key, None)
        resource_key = 'request:' + key
        provider_failure = self.cache['failures'].get(parsed.hostname)
        # Token-specific 404/schema/RPC errors must not stop unrelated tokens.
        # Older cache versions stored all errors at host scope; ignore those
        # legacy non-transient host breakers without discarding their evidence.
        if provider_failure and not (provider_failure.get('scope') == 'provider' or
                provider_failure.get('http_status') in (429, 500, 502, 503, 504) or
                provider_failure.get('error') in ('URLError', 'TimeoutError', 'ConnectionError')):
            provider_failure = None
        failure = provider_failure or self.cache['failures'].get(resource_key)
        if failure and self.now < datetime.fromisoformat(failure['retry_after']):
            raise Unavailable('Provider cooling down: ' + parsed.hostname)
        raw_body = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(url, data=raw_body, headers={
            'User-Agent': 'holders-radar-preview/2.0', 'Content-Type': 'application/json'})
        for attempt in range(2):
            if self.used >= self.budget:
                raise Unavailable('Research request budget exhausted')
            self.used += 1
            try:
                with self.opener(request, timeout=15) as response:
                    raw = response.read(16_000_001)
                if len(raw) > 16_000_000:
                    raise ValueError('Oversize research response')
                data = parse(raw.decode('utf-8'))
                entry = {'url': url, 'observed_at': self.now.isoformat(),
                         'expires_at': (self.now + timedelta(seconds=ttl)).isoformat(),
                         'source_sha256': hashlib.sha256(raw).hexdigest(),
                         'data_sha256': digest(data), 'data': data}
                self.cache['entries'][key] = entry
                self.cache['failures'].pop(parsed.hostname, None)
                self.cache['failures'].pop(resource_key, None)
                return entry
            except (OSError, ValueError, URLError) as exc:
                retryable = isinstance(exc, (URLError, TimeoutError, ConnectionError))
                delay = 2 ** attempt
                requested_wait = 0
                if isinstance(exc, HTTPError):
                    retryable = exc.code in (429, 500, 502, 503, 504)
                    retry = exc.headers.get('Retry-After', '') if exc.headers else ''
                    if retry:
                        retryable = retryable and retry.isdigit() and int(retry) <= 4
                        delay = int(retry) if retry.isdigit() and int(retry) <= 4 else delay
                        if retry.isdigit():
                            requested_wait = min(int(retry), 86400 * 365)
                        else:
                            try:
                                retry_date = parsedate_to_datetime(retry)
                                requested_wait = max(0, (retry_date - self.now).total_seconds())
                            except (TypeError, ValueError, OverflowError):
                                pass
                if attempt == 0 and retryable:
                    self.sleep(delay)
                    continue
                provider_wide = isinstance(exc, (URLError, TimeoutError, ConnectionError))
                if isinstance(exc, HTTPError):
                    provider_wide = exc.code in (429, 500, 502, 503, 504)
                failure_key = parsed.hostname if provider_wide else resource_key
                prior = self.cache['failures'].get(failure_key, {})
                attempts = min(prior.get('attempts', 0) + 1, 8)
                failure = {'attempts': attempts, 'error': type(exc).__name__,
                           'scope': 'provider' if provider_wide else 'resource',
                           'http_status': exc.code if isinstance(exc, HTTPError) else None,
                           'observed_at': self.now.isoformat(),
                           'retry_after': (self.now + timedelta(seconds=max(requested_wait, min(86400, 600 * 2**attempts)))).isoformat()}
                self.cache['failures'][failure_key] = failure
                self.errors.append({'url': url, **failure})
                raise Unavailable(type(exc).__name__ + ' reading ' + url) from exc

    def rpc(self, url, method, params, ttl=21600):
        def parse(raw):
            data = json.loads(raw)
            if (not isinstance(data, dict) or data.get('jsonrpc') != '2.0'
                    or data.get('id') != 1 or 'error' in data or 'result' not in data):
                raise ValueError('Invalid JSON-RPC response')
            return data['result']
        return self.read(url, body={'jsonrpc': '2.0', 'id': 1, 'method': method,
                                   'params': params}, tag='rpc-v1', parse=parse, ttl=ttl)
