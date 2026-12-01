"""Persistent preview event ledger. No network or notification side effects."""
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from datetime import date

def event_key(protocol_id, kind, period):
    date.fromisoformat(period)
    payload = json.dumps(["holders_global", str(protocol_id), kind, period], separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()

def reconcile(report, state):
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
    for row in report["candidates"]:
        if row["day"] != day:
            raise ValueError("Inconsistent period")
        # Rolling observations and new listings alone never create events.
        for kind in ("weekly_momentum", "positive_after_zero_window"):
            if kind not in row["reasons"] or "incomplete_history" in row["flags"] or "no_prior_coverage" in row["flags"]:
                continue
            key = event_key(row["id"], kind, day)
            if key in events:
                continue
            # One ongoing episode, not one alert per overlapping weekly window.
            if any(e["protocol_id"] == str(row["id"]) and e["kind"] == kind for e in events.values()):
                continue
            event = {"event_id":key,"protocol_id":str(row["id"]),"kind":kind,"first_period":day,
                     "status":"preview_unverified","notification_eligible":False}
            events[key] = event
            new.append(event)
    return {"version":1,"last_day":day,"events":events}, new

def load(path):
    path = Path(path)
    if not path.exists():
        return {"version":1,"last_day":None,"events":{}}
    return json.loads(path.read_text(encoding="utf-8"))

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
