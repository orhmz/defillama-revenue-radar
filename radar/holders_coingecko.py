"""Exact contract/network CoinGecko observations; no ticker or search fallback."""
from datetime import datetime, timedelta
from .holders_http import fetch
from .holders_identity import token_address, SOLANA
from .holders_preview import number

PLATFORMS = {1: 'ethereum', 56: 'binance-smart-chain', 137: 'polygon-pos',
             42161: 'arbitrum-one', 8453: 'base', 10: 'optimistic-ethereum',
             43114: 'avalanche', SOLANA: 'solana'}


def market(identity, now, fetcher=fetch):
    chain = identity.get('chain_id')
    if identity.get('verified') is not True or chain not in PLATFORMS:
        raise ValueError('Unverified or unsupported CoinGecko mapping')
    address = token_address(chain, identity.get('address'))
    platform = PLATFORMS[chain]
    url = f'https://api.coingecko.com/api/v3/coins/{platform}/contract/{address}'
    response = fetcher(url)
    if not isinstance(response, dict) or not isinstance(response.get('platforms'), dict):
        raise ValueError('Malformed CoinGecko contract response')
    if token_address(chain, response['platforms'].get(platform)) != address:
        raise ValueError('CoinGecko returned wrong token contract')
    data = response.get('market_data')
    if not isinstance(data, dict):
        raise ValueError('Missing CoinGecko market data')
    stamp = datetime.fromisoformat(data.get('last_updated', '').replace('Z', '+00:00'))
    if stamp.tzinfo is None or not timedelta(0) <= now - stamp <= timedelta(hours=6):
        raise ValueError('Stale or future CoinGecko quote')
    result = {'source': url, 'observed_at': stamp.isoformat(), 'retrieved_at': now.isoformat(),
              'chain_id': chain, 'address': address, 'currency': 'USD', 'liquidity': None,
              'liquidity_scope': 'unavailable_from_provider', 'volume_scope': 'provider_aggregate_token_volume',
              'timestamp_type': 'provider_market_data_last_updated'}
    for target, source in [('price_usd', 'current_price'), ('market_cap', 'market_cap'),
                           ('fdv', 'fully_diluted_valuation'), ('volume_24h', 'total_volume')]:
        value = data.get(source)
        value = value.get('usd') if isinstance(value, dict) else None
        result[target] = value if number(value) else None
    for key in ('circulating_supply', 'max_supply'):
        value = data.get(key)
        result[key] = value if number(value) else None
    result['supply_status'] = 'provider_reported; null is unknown, not zero or unlimited'
    return result
