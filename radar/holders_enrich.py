"""Enrich only explicitly reviewed protocol identities; never infer by ticker."""
from .holders_dex import market, CHAINS

# Explicit DeFiLlama labels; no inferred chain aliases.
PROTOCOL_CHAINS={1:"Ethereum",56:"BSC",137:"Polygon",42161:"Arbitrum",8453:"Base",10:"Optimism",43114:"Avalanche"}
from .holders_integrated import evaluate

def enrich(row, registry, now, fetch_market=market):
    ident=str(row["id"])
    record=registry.get(ident)
    evidence={"protocol_id":ident}
    error=None
    if record is not None:
        identity=record.get("identity",{})
        if (not isinstance(identity,dict) or str(record.get("protocol_id"))!=ident
                or record.get("reviewed") is not True
                or record.get("protocol_chain") not in row.get("chains",[])
                or type(identity.get("chain_id")) is not int
                or identity.get("chain_id") not in CHAINS
                or PROTOCOL_CHAINS.get(identity.get("chain_id"))!=record.get("protocol_chain")):
            error="Unreviewed or mismatched protocol mapping"
        else:
            evidence["identity"]=identity
            try:
                evidence["market"]=fetch_market(identity,row.get("rolling",{}).get("total30d"),clock=lambda:now,raw=True)
            except (ValueError,KeyError,TypeError,OSError) as exc:
                error=str(exc)
    else:
        error="No reviewed token mapping; market coverage unknown"
    result=evaluate(row,evidence,now)
    if error:
        result["errors"]["market_fetch"]=error
    result["notification_eligible"]=False
    return result
