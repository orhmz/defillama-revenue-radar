"""Conservative token valuation calculations; identity must be independently verified."""
from .holders_preview import number

def valuation(revenue_30d, market_cap=None, fdv=None, *, identity_verified=False):
    result={"annualized_revenue_usd":None,"mc_yield_pct":None,"fdv_yield_pct":None}
    if identity_verified is not True or not number(revenue_30d):
        return result
    annual=revenue_30d*365/30
    result["annualized_revenue_usd"]=annual
    for key,value in (("mc_yield_pct",market_cap),("fdv_yield_pct",fdv)):
        if number(value) and value>0:
            result[key]=annual/value*100
    return result
