"""Bounded read-only HTTP retries for preview providers; never invent empty data."""
import json
import time
import urllib.request
from urllib.error import HTTPError, URLError


def fetch(url, *, opener=urllib.request.urlopen, sleep=time.sleep):
    request = urllib.request.Request(url, headers={"User-Agent": "holders-radar-preview/2.0"})
    for attempt in range(3):
        try:
            with opener(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            retry = exc.headers.get("Retry-After", "") if exc.headers else ""
            # Never retry earlier than requested; very long waits fail closed.
            if retry and (not retry.isdigit() or int(retry) > 30):
                raise
            sleep(int(retry) if retry else 2 ** attempt)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            sleep(2 ** attempt)
