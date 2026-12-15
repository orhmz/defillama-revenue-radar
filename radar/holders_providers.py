"""Compose verified market sources without disguising pool/aggregate coverage."""
from datetime import datetime, timezone
from urllib.error import HTTPError
from .holders_dex import market as dex_market
from .holders_coingecko import market as cg_market
from .holders_market import assess_market


def provider_outage(exc):
    # A missing token listing must not disable other tokens on the provider.
    if isinstance(exc, HTTPError):
        return exc.code in (401, 403, 429, 500, 502, 503, 504)
    return isinstance(exc, OSError)


def market(expected, revenue_30d, clock=lambda: datetime.now(timezone.utc), raw=False,
           provider_state=None, coingecko_fetcher=None):
    now = clock()
    errors = {}
    diagnostics = {}
    dex = cg = None
    provider_state = {} if provider_state is None else provider_state
    try:
        if provider_state.get('dexscreener'):
            raise ValueError('DexScreener circuit open for this validation')
        dex = dex_market(expected, revenue_30d, clock=lambda: now, raw=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors['dexscreener'] = type(exc).__name__
        diagnostics['dexscreener'] = {'error_type': type(exc).__name__,
            'http_status': exc.code if isinstance(exc, HTTPError) else None,
            'provider_circuit_opened': provider_outage(exc)}
        if provider_outage(exc): provider_state['dexscreener'] = True
    try:
        if provider_state.get('coingecko'):
            raise ValueError('CoinGecko circuit open for this validation')
        cg = cg_market(expected, now, **({'fetcher': coingecko_fetcher} if coingecko_fetcher else {}))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors['coingecko'] = type(exc).__name__
        diagnostics['coingecko'] = {'error_type': type(exc).__name__,
            'http_status': exc.code if isinstance(exc, HTTPError) else None,
            'provider_circuit_opened': provider_outage(exc)}
        if provider_outage(exc): provider_state['coingecko'] = True
    if dex is None and cg is None:
        raise ValueError('No verified market provider: ' + str(errors))
    result = dict(dex or cg)
    result['provider_errors'] = errors
    result['provider_diagnostics'] = diagnostics
    result['field_sources'] = {k: {'source': result['source'], 'observed_at': result['observed_at']}
                               for k in ('price_usd', 'market_cap', 'fdv', 'liquidity', 'volume_24h',
                                         'circulating_supply', 'max_supply') if result.get(k) is not None}
    if cg is not None:
        # Preserve selected-pool liquidity and volume separately. Do not add
        # pool volumes or combine valuation/supply to manufacture missing data.
        for key in ('price_usd', 'market_cap', 'fdv', 'circulating_supply', 'max_supply'):
            if cg.get(key) is not None:
                result[key] = cg[key]
                result['field_sources'][key] = {'source': cg['source'], 'observed_at': cg['observed_at']}
        result['provider_aggregate_volume_24h'] = cg.get('volume_24h')
        result['aggregate_volume_source'] = cg['source']
        result['supply_status'] = cg['supply_status']
    return result if raw else assess_market(expected, result, revenue_30d, now)
