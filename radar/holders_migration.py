"""Import reviewed historical notifications without promoting preview events."""
from .holders_ledger import event_key
from .holders_preview import number

def import_history(state, records):
    history=dict(state.get("notification_history",{}))
    pending=[]
    for record in records:
        if (not isinstance(record,dict) or record.get("metric")!="dailyHoldersRevenue"
                or record.get("scope")!="holders_global" or record.get("delivery_verified") is not True
                or not isinstance(record.get("delivery_reference"),str) or not record["delivery_reference"].strip()):
            pending.append(record)
            continue
        if record.get("reviewed") is not True or not record.get("source") or not record.get("protocol_id") or not record.get("chain") or record.get("kind") not in ("weekly_momentum","positive_after_zero_window") or not number(record.get("current_7d_usd")):
            pending.append(record)
            continue
        try:
            key=event_key(record["protocol_id"],record["kind"],record["period"])
        except (KeyError,ValueError,TypeError):
            pending.append(record)
            continue
        entry={**record,"event_id":key,"status":"historical_notification","notification_eligible":False}
        if key in history and history[key]!=entry:
            raise ValueError("Conflicting historical notification")
        history[key]=entry
    return {**state,"notification_history":history},pending
