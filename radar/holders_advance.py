"""Advance isolated preview snapshots and ledger; never publish notifications."""
import json
import argparse
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
from .holders_preview import feed, scan
from .holders_ledger import load, save, reconcile
from .holders_assess import assess

def advance(incoming, directory, now):
    current=directory/"holders-current.json"
    ledger=directory/"holders-preview.json"
    if not current.is_file() or not ledger.is_file():
        raise ValueError("Missing baseline or ledger; refusing reset")
    old=json.loads(current.read_text())
    f,_=feed(incoming,now)
    p,_=feed(old,now,False)
    day=date.fromisoformat(f["last_completed_utc_day"])
    prior=date.fromisoformat(p["last_completed_utc_day"])
    if day==prior:
        return "same_period_preserved"
    if day-prior!=timedelta(days=1):
        raise ValueError("Nonconsecutive closed periods; manual recovery required")
    report=scan(incoming,old,now)
    state=load(ledger)
    updated,events=reconcile(report,state)
    for row in report["candidates"]:
        row["research_score"]=assess(row)
    report["preview_events"]=events
    save(directory/"holders-previous.json",old)
    save(directory/"holders-report.json",report)
    save(ledger,updated)
    save(current,incoming)
    return "advanced_preview"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("incoming",type=Path)
    p.add_argument("directory",type=Path)
    args=p.parse_args()
    print(advance(json.loads(args.incoming.read_text()),args.directory,datetime.now(timezone.utc)))
if __name__=="__main__":
    main()
