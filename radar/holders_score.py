"""Conservative evidence-weighted research prioritization, not a trade signal."""
from math import isfinite

WEIGHTS={"mechanism":25,"valuation_yield":20,"momentum":20,"evidence":15,"liquidity":10,"tokenomics":10}

def score(factors):
    unknown=set(factors)-set(WEIGHTS)
    if unknown:
        raise ValueError("Unknown factor")
    points=0.0
    coverage=0
    missing=[]
    for name,weight in WEIGHTS.items():
        value=factors.get(name)
        if value is None:
            missing.append(name)
            continue
        if type(value) not in (int,float) or not isfinite(value) or not 0<=value<=1:
            raise ValueError("Invalid factor: "+name)
        points+=weight*value
        coverage+=weight
    # Unknown evidence cannot be normalized away.
    priority="priority_dd" if points>=90 else "strong_dd" if points>=80 else "watch" if points>=65 else "low_or_incomplete"
    return {"score":round(points,2),"coverage_pct":coverage,"missing":missing,
            "priority":priority,"notification_eligible":False,
            "model":"preview_v1","maximum_possible":round(points+100-coverage,2)}
