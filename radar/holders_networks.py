"""Explicit network capabilities; runtime reachability never implies token support."""
from .holders_identity import SOLANA
from .holders_research_http import Unavailable
from .holders_solana import GENESIS


NETWORKS = {
    'ethereum': {'chain_id': 1, 'label': 'Ethereum', 'rpc': ['https://ethereum-rpc.publicnode.com'], 'explorer': 'https://etherscan.io', 'market': 'ethereum'},
    'solana': {'chain_id': SOLANA, 'label': 'Solana', 'rpc': ['https://solana-rpc.publicnode.com', 'https://api.mainnet-beta.solana.com'], 'explorer': 'https://solscan.io', 'market': 'solana'},
    'base': {'chain_id': 8453, 'label': 'Base', 'rpc': ['https://base-rpc.publicnode.com'], 'explorer': 'https://basescan.org', 'market': 'base'},
    'arbitrum': {'chain_id': 42161, 'label': 'Arbitrum', 'rpc': ['https://arbitrum-one-rpc.publicnode.com'], 'explorer': 'https://arbiscan.io', 'market': 'arbitrum'},
    'bsc': {'chain_id': 56, 'label': 'BSC', 'rpc': ['https://bsc-rpc.publicnode.com'], 'explorer': 'https://bscscan.com', 'market': 'bsc'},
    'polygon': {'chain_id': 137, 'label': 'Polygon', 'rpc': ['https://polygon-bor-rpc.publicnode.com'], 'explorer': 'https://polygonscan.com', 'market': 'polygon'},
    'optimism': {'chain_id': 10, 'label': 'OP Mainnet', 'rpc': ['https://optimism-rpc.publicnode.com'], 'explorer': 'https://optimistic.etherscan.io', 'market': 'optimism'},
    'avax': {'chain_id': 43114, 'label': 'Avalanche', 'rpc': ['https://avalanche-c-chain-rpc.publicnode.com'], 'explorer': 'https://snowtrace.io', 'market': 'avalanche'},
    'robinhood': {'chain_id': 4663, 'label': 'Robinhood Chain', 'rpc': ['https://robinhood-rpc.publicnode.com'], 'explorer': None, 'market': None},
    'elysium': {'chain_id': 99901, 'label': 'Elysium', 'rpc': ['https://rpc.elysium.kinetiq.xyz', 'https://triport.io/public/elysium'], 'explorer': 'https://elysium.kinetiq.xyz', 'market': None},
}


def capabilities(client):
    result = {}
    for name, config in NETWORKS.items():
        probes = []
        verified_url = None
        for url in config['rpc']:
            try:
                method = 'getGenesisHash' if config['chain_id'] == SOLANA else 'eth_chainId'
                proof = client.rpc(url, method, [])
                observed = proof['data']
                matched = observed == GENESIS if config['chain_id'] == SOLANA else int(observed, 16) == config['chain_id']
                probes.append({'source': url, 'observed': observed,
                               'observed_at': proof['observed_at'], 'chain_verified': matched})
                if matched:
                    verified_url = url
                    break
            except (Unavailable, ValueError, TypeError):
                probes.append({'source': url, 'chain_verified': False, 'error': 'unavailable_or_invalid_chain'})
        result[name] = {**config, 'rpc_verified_url': verified_url, 'probes': probes,
                        'status': 'reachable_verified_chain' if verified_url else 'unavailable_or_unverified',
                        'market_status': 'reviewed_tokens_only' if config['market'] else 'unsupported',
                        'token_identity_verified': False,
                        'configuration_source': 'config reviewed against evidence/holders-v2/network-coverage.json; no auto-adopted RPCs'}
    return result


def check_contract(client, network, address):
    url = network.get('rpc_verified_url')
    if not url:
        raise Unavailable('No verified RPC for token network')
    chain = network['chain_id']
    if chain == SOLANA:
        proof = client.rpc(url, 'getAccountInfo', [address, {'encoding': 'jsonParsed', 'commitment': 'finalized'}])
        value = (proof['data'] or {}).get('value')
        if not isinstance(value, dict) or value.get('owner') not in (
                'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA', 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'):
            raise ValueError('Account is not a supported SPL mint')
        parsed = value.get('data', {}).get('parsed', {})
        if parsed.get('type') != 'mint' or parsed.get('info', {}).get('isInitialized') is not True:
            raise ValueError('Account is not an initialized mint')
        info = parsed['info']
        decimals = info.get('decimals')
        supply = info.get('supply')
        if type(decimals) is not int or not 0 <= decimals <= 255 or not isinstance(supply, str) or not supply.isdigit():
            raise ValueError('Invalid mint fields')
        details = {'decimals': decimals, 'total_supply_raw': supply, 'owner': value['owner']}
    else:
        proof = client.rpc(url, 'eth_getCode', [address, 'finalized'])
        code = proof['data']
        if not isinstance(code, str) or not code.startswith('0x') or len(code) < 4:
            raise ValueError('No deployed token contract')
        bytes.fromhex(code[2:])
        # Contract existence alone is NOT identity proof. Require ERC20 calls too.
        details = {}
        for name, selector in [('decimals', '0x313ce567'), ('total_supply_raw', '0x18160ddd')]:
            data = client.rpc(url, 'eth_call', [{'to': address, 'data': selector}, 'finalized'])['data']
            if not isinstance(data, str) or len(data) != 66 or not data.startswith('0x'):
                raise ValueError('Invalid ERC20 response')
            details[name] = int(data, 16) if name == 'decimals' else str(int(data, 16))
        if not 0 <= details['decimals'] <= 255:
            raise ValueError('Invalid token decimals')
    return {'source': url, 'observed_at': proof['observed_at'], 'chain_id': chain,
            'address': address, 'status': 'token_contract_observed', **details,
            'limitation': 'Existence/supply is not protocol ownership, revenue, circulating or maximum supply proof'}
