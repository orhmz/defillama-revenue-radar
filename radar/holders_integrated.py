"""Combine reviewed, protocol-bound evidence in preview only."""
from .holders_assess import assess
from .holders_mechanism import assess_mechanism
from .holders_market import assess_market
from .holders_unlock import assess_unlock
from .holders_score import score
from .holders_preview import number

def evaluate(row, evidence, now):
    factors={}
    errors={}
    details={}
    if str(evidence.get("protocol_id"))!=str(row["id"]):
        raise ValueError("Evidence protocol mismatch")
    # Momentum is bounded by the existing assessment rules.
    m=assess(row)
    factors["momentum"]=m["score"]/20 if "momentum" not in m["missing"] else None
    for key in ("mechanism","market","unlock"):
        record=evidence.get(key)
        if record is None:
            continue
        try:
            if key=="mechanism":
                details[key]=assess_mechanism(record)
                factors["mechanism"]=details[key]["mechanism_factor"]
            elif key=="market":
                details[key]=assess_market(evidence["identity"],record,row.get("rolling",{}).get("total30d"),now)
                y=details[key]["fdv_yield_pct"]
                factors["valuation_yield"]=min(1,y/20) if number(y) else None
            else:
                details[key]=assess_unlock(record,now.date())
                factors["tokenomics"]=details[key]["tokenomics_factor"]
        except (ValueError,KeyError,TypeError) as error:
            errors[key]=str(error)
    market=details.get("market",{})
    liq,vol=market.get("liquidity"),market.get("volume_24h")
    if number(liq) and number(vol):
        factors["liquidity"]=min(1,liq/100000,vol/25000)
    mechanism=details.get("mechanism",{})
    if mechanism.get("status")=="reviewed_execution":
        factors["evidence"]=.7 if market else .5
    elif mechanism.get("status")=="documented_unconfirmed":
        factors["evidence"]=.3
    return {"protocol_id":str(row["id"]),"assessment":score(factors),"details":details,"errors":errors,"notification_eligible":False}
