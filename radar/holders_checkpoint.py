"""Validate and advance a durable preview checkpoint, without sending alerts."""
import argparse
import json
from pathlib import Path
from .holders_ledger import load, save, reconcile

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    p.add_argument("checkpoint",type=Path)
    args=p.parse_args()
    if not args.checkpoint.is_file():
        raise ValueError("Missing durable checkpoint; refusing to reset")
    report=json.loads(args.report.read_text())
    state=load(args.checkpoint)
    updated,events=reconcile(report,state)
    if any(e.get("notification_eligible") is not False for e in updated["events"].values()):
        raise ValueError("Non-preview event in checkpoint")
    save(args.checkpoint,updated)
    print(json.dumps({"day":updated["last_day"],"new_preview_events":len(events),"stored_events":len(updated["events"]),"alerts_enabled":False}))
if __name__=="__main__":
    main()
