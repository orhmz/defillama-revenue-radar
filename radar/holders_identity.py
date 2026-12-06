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
