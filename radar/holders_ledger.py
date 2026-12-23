"""Persistent preview event ledger. No network or notification side effects."""
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from datetime import date
from math import isfinite

KINDS = ("weekly_momentum", "positive_after_zero_window")


def _period(value):
    try:
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError("Noncanonical period")
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid ledger period") from exc
    return value


def validate_state(state):
    """Reject a corrupt checkpoint before same-day, gap or normal advancement."""
    if (not isinstance(state, dict) or type(state.get("version")) is not int
            or state["version"] != 1 or not isinstance(state.get("events"), dict)):
        raise ValueError("Invalid preview ledger schema or version")
    last = state.get("last_day")
    if last is not None:
        _period(last)
    if state["events"] and last is None:
        raise ValueError("Ledger events require a checkpoint day")
    for collection, historical in ((state["events"], False),
                                   (state.get("notification_history", {}), True)):
        if not isinstance(collection, dict):
            raise ValueError("Invalid ledger event collection")
        for key, event in collection.items():
            if (not isinstance(event, dict) or event.get("notification_eligible") is not False
                    or not isinstance(event.get("protocol_id"), str) or not event["protocol_id"].strip()
                    or event.get("kind") not in KINDS
                    or event.get("status") != ("historical_notification" if historical else "preview_unverified")):
                raise ValueError("Invalid or non-preview ledger event")
            period = _period(event.get("period" if historical else "first_period"))
            if event.get("event_id") != key or event_key(event["protocol_id"], event["kind"], period) != key:
                raise ValueError("Ledger event identity mismatch")
            if not historical and period > last:
                raise ValueError("Event is after ledger checkpoint")
            amount = event.get("current_7d_usd")
            if (historical and amount is None) or (amount is not None and (
                    type(amount) not in (int, float) or not isfinite(amount) or amount < 0)):
                raise ValueError("Invalid ledger amount")
            if historical and (event.get("metric") != "dailyHoldersRevenue"
                               or event.get("scope") != "holders_global"
                               or event.get("reviewed") is not True
                               or event.get("delivery_verified") is not True
                               or any(not isinstance(event.get(k), str) or not event[k].strip()
                                      for k in ("source", "chain", "delivery_reference"))):
                raise ValueError("Unverified historical notification in ledger")
    quiet = state.get("quiet", {})
    if not isinstance(quiet, dict):
        raise ValueError("Invalid quiet counters")
    for ident, counts in quiet.items():
        if (not isinstance(ident, str) or not ident.strip() or not isinstance(counts, dict)
                or not set(counts) <= set(KINDS)
                or any(type(n) is not int or n < 0 for n in counts.values())):
            raise ValueError("Invalid quiet counters")
    return state

def event_key(protocol_id, kind, period):
    _period(period)
    payload = json.dumps(["holders_global", str(protocol_id), kind, period], separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()

def reconcile(report, state):
    validate_state(state)
    if report.get("mode") != "preview" or report.get("alerts_enabled") is not False:
        raise ValueError("Preview report required")
    if state.get("version") != 1:
        raise ValueError("Unknown ledger version")
    day = report["day"]
    date.fromisoformat(day)
    if state.get("last_day") and day < state["last_day"]:
        raise ValueError("Out-of-order report")
    events = dict(state["events"])
    new = []
    quiet = dict(state.get("quiet", {}))
    consecutive = bool(state.get("last_day")) and (date.fromisoformat(day)-date.fromisoformat(state["last_day"])).days==1
    if state.get("last_day")==day:
        return state, []
    observations=report.get("observations",{})
    for ident in set(quiet) | set(observations):
        previous=quiet.get(ident,{}) if consecutive else {}
        observed=observations.get(ident,{})
        quiet[ident]={kind:previous.get(kind,0)+1 if observed.get(kind) is False else 0 for kind in ("weekly_momentum","positive_after_zero_window")}

    for row in report["candidates"]:
        if row["day"] != day:
            raise ValueError("Inconsistent period")
        # Rolling observations and new listings alone never create events.
        for kind in ("weekly_momentum", "positive_after_zero_window"):
            if kind not in row["reasons"] or "incomplete_history" in row["flags"] or "no_prior_coverage" in row["flags"] or "same_closed_period" in row["flags"]:
                continue
            key = event_key(row["id"], kind, day)
            if key in events or key in state.get("notification_history",{}):
                continue
            # One ongoing episode, not one alert per overlapping weekly window.
            prior = [e for e in list(events.values()) + [{**h,"first_period":h["period"]} for h in state.get("notification_history",{}).values()] if e["protocol_id"] == str(row["id"]) and e["kind"] == kind and e["first_period"] <= day]
            if prior:
                last = max(prior, key=lambda e: e["first_period"])
                if (date.fromisoformat(day) - date.fromisoformat(last["first_period"])).days < 7:
                    continue
                current, baseline = row.get("current_7d_usd"), last.get("current_7d_usd")
                rearmed=consecutive and state.get("quiet",{}).get(str(row["id"]),{}).get(kind,0)>=7
                if not rearmed and (kind != "weekly_momentum" or type(current) not in (int,float) or type(baseline) not in (int,float) or baseline <= 0 or current-baseline < 1000 or current < baseline*1.25):
                    continue
            event = {"event_id":key,"protocol_id":str(row["id"]),"kind":kind,"first_period":day,
                     "current_7d_usd":row.get("current_7d_usd"), "status":"preview_unverified","notification_eligible":False}
            events[key] = event
            new.append(event)
    return {**state,"version":1,"last_day":day,"events":events,"quiet":quiet}, new

def load(path):
    path = Path(path)
    if not path.exists():
        return {"version":1,"last_day":None,"events":{}}
    return validate_state(json.loads(path.read_text(encoding="utf-8")))

def save(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = f.name
        json.dump(state,f,indent=2,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
