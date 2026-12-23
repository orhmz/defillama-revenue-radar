"""Enrich only explicitly reviewed protocol identities; never infer by ticker."""
from .holders_dex import CHAINS
from .holders_providers import market
from .holders_identity import token_address, SOLANA

# Explicit DeFiLlama labels; no inferred chain aliases.
PROTOCOL_CHAINS={1:"Ethereum",56:"BSC",137:"Polygon",42161:"Arbitrum",8453:"Base",10:"OP Mainnet",43114:"Avalanche",SOLANA:"Solana"}
from .holders_integrated import evaluate

def enrich(row, registry, now, fetch_market=market):
    ident=str(row["id"])
    record=registry.get(ident)
    evidence={"protocol_id":ident}
    error=None
    chains=row.get("chains")
    if not isinstance(chains,list) or any(not isinstance(chain,str) for chain in chains):
        error="Invalid protocol chain coverage; market coverage unknown"
    elif record is not None and not isinstance(record,dict):
        error="Malformed reviewed token mapping; market coverage unknown"
    elif record is not None:
        identity=record.get("identity",{})
        cross_network = (record.get('cross_network_binding_reviewed') is True
                         and record.get('protocol_execution_chains') == chains
                         and record.get('token_network') == record.get('protocol_chain'))
        if (not isinstance(identity,dict) or str(record.get("protocol_id"))!=ident
                or record.get("reviewed") is not True
                or (record.get("protocol_chain") not in chains and not cross_network)
                or not (type(identity.get("chain_id")) is int or identity.get("chain_id")==SOLANA)
                or identity.get("chain_id") not in CHAINS
                or PROTOCOL_CHAINS.get(identity.get("chain_id"))!=record.get("protocol_chain")):
            error="Unreviewed or mismatched protocol mapping"
        else:
            try:
                if identity.get("verified") is not True or not isinstance(identity.get("source"),str) or not identity["source"].strip():
                    raise ValueError("Missing verified token identity provenance")
                token_address(identity.get("chain_id"),identity.get("address"))
                evidence["identity"]=identity
                evidence["market"]=fetch_market(identity,row.get("rolling",{}).get("total30d"),clock=lambda:now,raw=True)
            except (ValueError,KeyError,TypeError,OSError) as exc:
                error=str(exc)
    else:
        unsupported=sorted(set(chains)-set(PROTOCOL_CHAINS.values()))
        error="No reviewed token mapping; market coverage unknown"
        if unsupported:
            error+="; unsupported protocol chains: "+", ".join(unsupported)
    result=evaluate(row,evidence,now)
    # A successful market lookup on one chain does not establish coverage elsewhere.
    valid_chains=isinstance(chains,list) and all(isinstance(chain,str) for chain in chains)
    result["market_coverage"]={
        "unsupported_chains": sorted(set(chains)-set(PROTOCOL_CHAINS.values())) if valid_chains else None,
        "assessed_chain": record.get("protocol_chain") if "market" in result["details"] and isinstance(record,dict) else None,
        "protocol_wide_verified": False,
        "protocol_execution_chains": chains if valid_chains else None,
        "assessed_token_network": record.get('protocol_chain') if 'market' in result['details'] and isinstance(record,dict) else None,
    }
    if error:
        result["errors"]["market_fetch"]=error
    result["notification_eligible"]=False
    return result
