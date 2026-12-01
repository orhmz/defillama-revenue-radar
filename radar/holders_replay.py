"""Historical replay of two archived source snapshots; never publishes."""
import json
import argparse
from datetime import datetime
from pathlib import Path
from .holders_preview import scan
from .holders_assess import assess
from .holders_ledger import reconcile, load, save

def main():
    p=argparse.ArgumentParser()
    p.add_argument("previous",type=Path)
    p.add_argument("current",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--require-ledger",action="store_true")
    args=p.parse_args()
    if args.require_ledger and not args.ledger.is_file():
        raise ValueError("Required checkpoint missing")
    previous=json.loads(args.previous.read_text())
    current=json.loads(args.current.read_text())
    now=datetime.fromisoformat(current["feeds"]["holders_global"]["fetched_at_utc"])
    report=scan(current,previous,now)
    state,events=reconcile(report,load(args.ledger))
    save(args.ledger,state)
    state=load(args.ledger)
    _,repeated=reconcile(report,state)
    assert not repeated, "Replay generated duplicates"
    for row in report['candidates']:
        row['research_score']=assess(row)
    report["historical_replay"]=True
    report["preview_events"]=events
    report["repeat_events"]=len(repeated)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({"day":report["day"],"baseline_day":report["baseline_day"],"coverage":report["coverage"],"candidates":len(report["candidates"]),"preview_events":len(events),"repeat_events":len(repeated),"selected":[r for r in report["candidates"] if any(s in r["name"].lower() for s in ("montra","eloscape"))]},ensure_ascii=False))
if __name__=="__main__":
    main()
