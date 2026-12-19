"""Reviewed private Solana endpoint configuration and credential-safe evidence."""
import os
import re
from urllib.parse import urlsplit, parse_qsl, quote, unquote

VARIABLE='HOLDERS_V2_SOLANA_ARCHIVE_RPC'
HOSTS={'mainnet.helius-rpc.com','mainnet.global.z2.helius-rpc.com'}


def configured_endpoint():
    value=os.environ.get(VARIABLE,'')
    if not value:return None
    try:
        p=urlsplit(value)
        pairs=parse_qsl(p.query,keep_blank_values=True,strict_parsing=True)
        valid=(p.scheme=='https' and p.hostname in HOSTS and p.port in (None,443)
               and not p.username and not p.password and not p.fragment and p.path in ('','/')
               and len(pairs)==1 and pairs[0][0]=='api-key'
               and re.fullmatch(r'[A-Za-z0-9_-]{16,256}',pairs[0][1]) is not None)
    except (ValueError,TypeError):valid=False
    if not valid:raise ValueError('Archive RPC configuration is not a reviewed Helius mainnet endpoint')
    return value


def safe_source(endpoint):
    if urlsplit(endpoint).hostname in HOSTS:return 'helius_mainnet_authenticated'
    return endpoint


def redact(value, endpoint):
    if urlsplit(endpoint).hostname not in HOSTS:return value
    secrets=[endpoint,unquote(endpoint)]
    secrets += [v for _,v in parse_qsl(urlsplit(endpoint).query)]
    secrets += [quote(v,safe='') for v in secrets[:]]
    def clean(v):
        if isinstance(v,str):
            for secret in sorted(set(secrets),key=len,reverse=True):
                if secret:v=v.replace(secret,'[REDACTED]')
            return v
        if isinstance(v,list):return [clean(x) for x in v]
        if isinstance(v,dict):return {clean(k):clean(x) for k,x in v.items()}
        return v
    return clean(value)
