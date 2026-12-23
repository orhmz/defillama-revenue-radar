"""Map archived revenue evidence into conservative research scores."""
from .holders_preview import number
from .holders_score import score

def assess(row):
    a,b=row.get("current_7d_usd"),row.get("previous_7d_usd")
    flags=set(row.get("flags",[]))
    momentum=None
    if not flags.intersection({"incomplete_history","no_prior_coverage","same_closed_period"}) and number(a) and number(b) and b>0:
        growth=max(0,(a-b)/b)
        momentum=min(1,growth) if a-b>=1000 else 0
        if "concentrated_latest_day" in flags:
            momentum=min(momentum,.5)
    return score({"momentum":momentum})
