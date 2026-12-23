"""Advance isolated preview snapshots and ledger; never publish notifications."""
import json
import argparse
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
from .holders_preview import feed, scan
from .holders_ledger import load, save, reconcile
from .holders_enrich import enrich
from .holders_transaction import locked, commit
from .holders_backtest import backtest
from .holders_gap_history import FILENAME as GAP_HISTORY, updated_history


def _persist(directory, records):
    history = updated_history(directory, records.get("holders-gap-review.json"),
                              records.get("holders-report.json"))
    if history is not None:
        records[GAP_HISTORY] = history
    if records:
        commit(directory, records)

def advance(incoming, directory, now, *, enrichment_enabled=True):
    with locked(directory):
        return _advance(incoming, directory, now, enrichment_enabled=enrichment_enabled)

def _advance(incoming, directory, now, *, enrichment_enabled=True):
    current=directory/"holders-current.json"
    ledger=directory/"holders-preview.json"
    if not current.is_file() or not ledger.is_file():
        raise ValueError("Missing baseline or ledger; refusing reset")
    old=json.loads(current.read_text())
    f,_=feed(incoming,now)
    p,_=feed(old,now,False)
    day=date.fromisoformat(f["last_completed_utc_day"])
    prior=date.fromisoformat(p["last_completed_utc_day"])
    state=load(ledger)
    if state.get("last_day") not in (None, prior.isoformat()):
        raise ValueError("Inconsistent checkpoint")
    if day==prior:
        changes=[]
        _,old_rows=feed(old,now,False)
        _,new_rows=feed(incoming,now)
        for ident in sorted(old_rows.keys() & new_rows.keys()):
            before,after=old_rows[ident],new_rows[ident]
            fields={}
            for key in ("current_7d_usd","previous_7d_usd","daily_completed_utc"):
                if before.get(key)!=after.get(key):
                    fields[key]={"before":before.get(key),"after":after.get(key)}
            if fields:
                changes.append({"id":ident,"changes":fields})
        if changes:
            save(directory/"holders-revision.json",{"day":day.isoformat(),"fetched_at":f["fetched_at_utc"],"changes":changes,"alerts_enabled":False})
        _persist(directory, {})
        return "same_period_preserved"
    if day-prior!=timedelta(days=1):
        if day<prior:
            raise ValueError("Out-of-order snapshot")
        state=load(ledger)
        if state.get("last_day")!=prior.isoformat():
            raise ValueError("Inconsistent checkpoint")
        # A gap is not evidence of a new event. Preserve history and reset
        # consecutive quiet counters; resume from a fresh validated baseline.
        recovery={"mode":"gap_rebaseline","from_day":prior.isoformat(),
                  "to_day":day.isoformat(),"missing_days":(day-prior).days-1,
                  "alerts_enabled":False,"preview_events":[]}
        review=backtest(incoming)
        review["events"]=[e for e in review["events"] if prior.isoformat()<e["first_period"]<=day.isoformat()]
        review["days"]=[d for d in review["days"] if prior.isoformat()<d["day"]<=day.isoformat()]
        review["warning"]="Revised history only; not point-in-time signals or missed deliveries. Not merged into ledger."
        review["requested_from_day"]=(prior+timedelta(days=1)).isoformat()
        review["uncovered_days"]=[(prior+timedelta(days=i)).isoformat() for i in range(1,(day-prior).days+1)
                                  if (prior+timedelta(days=i)).isoformat() not in {d["day"] for d in review["days"] if d["complete_protocols"] > 0}]
        review["partially_covered_days"]=[d["day"] for d in review["days"] if d["coverage_status"]=="partial"]
        _persist(directory,{"holders-previous.json":old,"holders-report.json":recovery,
                          "holders-preview.json":{**state,"last_day":day.isoformat(),"quiet":{}},
                          "holders-current.json":incoming,"holders-gap-review.json":review})
        return "gap_rebaseline"
    report=scan(incoming,old,now)
    state=load(ledger)
    updated,events=reconcile(report,state)
    registry_path=directory/"holders-research-registry.json"
    if registry_path.exists():
        from .holders_research import active_registry
        registry = active_registry(directory, now)
    else:
        registry_path=directory/"holders-identity-registry.json"
        registry=json.loads(registry_path.read_text()) if registry_path.is_file() else {}
    if not isinstance(registry,dict):
        raise ValueError("Invalid identity registry")
    for row in report["candidates"]:
        if not enrichment_enabled:
            row['enrichment_status'] = 'separate_market_audit; revenue_event_preserved'
            continue
        assessment=enrich(row,registry,now)
        row["research_score"]=assessment["assessment"]
        row["research_evidence"]=assessment
        row["notification_eligible"]=False
    report["preview_events"]=events
    _persist(directory,{"holders-previous.json":old,"holders-report.json":report,
                      "holders-preview.json":updated,"holders-current.json":incoming})
    return "advanced_preview"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("incoming",type=Path)
    p.add_argument("directory",type=Path)
    args=p.parse_args()
    print(advance(json.loads(args.incoming.read_text()),args.directory,datetime.now(timezone.utc)))
if __name__=="__main__":
    main()
