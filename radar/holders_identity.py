"""Match explicitly verified token identities; ticker alone is never sufficient."""
import re

def evm_address(value):
    if not isinstance(value,str) or not re.fullmatch(r"0x[0-9a-fA-F]{40}",value):
        raise ValueError("Invalid EVM address")
    if int(value,16)==0:
        raise ValueError("Zero address")
    return value.lower()

def match_evm(expected, observed):
    if not isinstance(expected,dict) or not isinstance(observed,dict):
        return False
    source=expected.get("source")
    if expected.get("verified") is not True or not isinstance(source,str) or not source.strip():
        return False
    a,b=expected.get("chain_id"),observed.get("chain_id")
    if type(a) is not int or type(b) is not int or a<=0 or a!=b:
        return False
    try:
        return evm_address(expected.get("address"))==evm_address(observed.get("address"))
    except ValueError:
        return False

# Solana addresses are case-sensitive 32-byte base58 public keys.
SOLANA = "solana:mainnet"
BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def token_address(chain, value):
    if type(chain) is int and chain > 0:
        return evm_address(value)
    if chain != SOLANA or not isinstance(value, str) or not 32 <= len(value) <= 44:
        raise ValueError("Invalid token network or address")
    n = 0
    for char in value:
        if char not in BASE58:
            raise ValueError("Invalid Solana address")
        n = n * 58 + BASE58.index(char)
    size = (n.bit_length()+7)//8 + len(value)-len(value.lstrip('1'))
    if size != 32 or n == 0:
        raise ValueError("Invalid Solana public key")
    return value


def match_token(expected, observed):
    if not isinstance(expected, dict) or not isinstance(observed, dict):
        return False
    if expected.get('chain_id') != SOLANA:
        return match_evm(expected, observed)
    source = expected.get('source')
    if (expected.get('verified') is not True or not isinstance(source, str)
            or not source.strip() or observed.get('chain_id') != SOLANA):
        return False
    try:
        return token_address(SOLANA, expected.get('address')) == token_address(SOLANA, observed.get('address'))
    except ValueError:
        return False
