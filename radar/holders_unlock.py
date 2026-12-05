"""Assess independently reviewed unlock schedules, not predicted selling."""
from datetime import date,timedelta
from .holders_preview import number

def assess_unlock(record,today):
    unknown={"status":"unknown","unlock_60d_pct":None,"unlock_90d_pct":None,"tokenomics_factor":None}
    if record.get("identity_verified") is not True or not record.get("source") or record.get("coverage_complete") is not True:
        return unknown
    supply=record.get("circulating_supply")
    if not number(supply) or supply<=0:
        return unknown
    stamp=date.fromisoformat(record["as_of"])
    if not timedelta(0)<=today-stamp<=timedelta(days=7) or date.fromisoformat(record["coverage_end"])<today+timedelta(days=90):
        return unknown
    totals={60:0,90:0}
    seen=set()
    for event in record["events"]:
        ident=event.get("id")
        amount=event.get("tokens")
        if not ident or ident in seen or not number(amount):
            return unknown
        seen.add(ident)
        day=date.fromisoformat(event["date"])
        for horizon in totals:
            if today<=day<=today+timedelta(days=horizon):
                totals[horizon]+=amount
    a,b=(100*totals[h]/supply for h in (60,90))
    return {"status":"reviewed_schedule","unlock_60d_pct":a,"unlock_90d_pct":b,
            "tokenomics_factor":1 if b<=2 else .7 if a<=2 and b<=5 else .4 if a<=5 and b<=10 else 0,
            "notification_eligible":False}
