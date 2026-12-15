"""Validate timestamped market observations against independently verified identity."""
from datetime import datetime,timedelta
from .holders_identity import match_token
from .holders_preview import number
from .holders_valuation import valuation

def assess_market(expected, observed, revenue_30d, now):
    if not match_token(expected,observed):
        raise ValueError("Token identity mismatch")
    if not observed.get("source") or observed.get("currency")!="USD":
        raise ValueError("Missing source or wrong currency")
    stamp=datetime.fromisoformat(observed["observed_at"])
    if stamp.tzinfo is None or not timedelta(0)<=now-stamp<=timedelta(hours=6):
        raise ValueError("Stale or future market observation")
    values={}
    for key in ("market_cap","fdv","liquidity","volume_24h","price_usd","circulating_supply","max_supply"):
        v=observed.get(key)
        values[key]=v if number(v) else None
    if values["market_cap"] is not None and values["fdv"] is not None and values["market_cap"]>values["fdv"]:
        raise ValueError("Inconsistent valuation")
    scope={key:observed[key] for key in ("pair_address","liquidity_scope","volume_scope","timestamp_type","supply_status",
            "field_sources","provider_errors","provider_diagnostics","provider_aggregate_volume_24h","aggregate_volume_source") if key in observed}
    return {**scope,**values,**valuation(revenue_30d,values["market_cap"],values["fdv"],identity_verified=True),"source":observed["source"],"observed_at":stamp.isoformat(),"notification_eligible":False}
