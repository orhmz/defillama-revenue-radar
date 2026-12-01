"""Enrich only explicitly reviewed protocol identities; never infer by ticker."""
from .holders_dex import market
from .holders_integrated import evaluate

def enrich(row, registry, now, fetch_market=market):
    ident=str(row["id"])
    record=registry.get(ident)
    evidence={"protocol_id":ident}
    error=None
    if record is not None:
        identity=record.get("identity",{})
        if str(record.get("protocol_id"))!=ident or record.get("reviewed") is not True or record.get("protocol_chain") not in row.get("chains",[]):
            error="Unreviewed or mismatched protocol mapping"
        else:
            evidence["identity"]=identity
            try:
                evidence["market"]=fetch_market(identity,row.get("rolling",{}).get("total30d"),clock=lambda:now,raw=True)
            except (ValueError,KeyError,TypeError,OSError) as exc:
                error=str(exc)
    result=evaluate(row,evidence,now)
    if error:
        result["errors"]["market_fetch"]=error
    result["notification_eligible"]=False
    return result
