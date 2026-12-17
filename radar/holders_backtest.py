"""Retrospective replay of revised daily data, not point-in-time history."""
import argparse,json
from datetime import date,timedelta
from pathlib import Path
from .holders_preview import feed, number
from .holders_ledger import reconcile

def backtest(snapshot):
    f, protocols = feed(snapshot, None, fresh=False)
    end=date.fromisoformat(f["last_completed_utc_day"])
    start=date.fromisoformat(f["coverage"]["daily_window_start"])
    state={"version":1,"last_day":None,"events":{}}
    results=[]
    for offset in range(13,(end-start).days+1):
        day=start+timedelta(days=offset)
        period=day.isoformat()
        rows=[]
        observations={}
        incomplete=[]
        for p in f["protocols"]:
            series=p["daily_completed_utc"]
            values=[series.get((day-timedelta(days=i)).isoformat()) for i in range(14)]
            if not all(number(v) for v in values):
                incomplete.append(str(p["id"]))
                continue
            a,b=sum(values[:7]),sum(values[7:])
            momentum=b>0 and a-b>=1000 and a>=1.25*b
            onset=b==0 and a>0
            ident=str(p["id"])
            observations[ident]={"weekly_momentum":momentum,"positive_after_zero_window":onset}
            reasons=[k for k,v in observations[ident].items() if v]
            if reasons:
                rows.append({"id":ident,"day":period,"reasons":reasons,"flags":[],"current_7d_usd":a})
        report={"mode":"preview","alerts_enabled":False,"day":period,"candidates":rows,"observations":observations}
        state,events=reconcile(report,state)
        _,repeat=reconcile(report,state)
        if repeat: raise AssertionError("Repeated event")
        results.append({"day":period,"complete_protocols":len(observations),
                        "expected_protocols":len(protocols),"incomplete_protocol_ids":sorted(incomplete),
                        "coverage_status":"unavailable" if not observations else "partial" if incomplete else "complete",
                        "candidate_events":sum(len(r["reasons"]) for r in rows),"new_preview_events":len(events),"repeat_events":len(repeat)})
    return {"mode":"retrospective_revised_history","alerts_enabled":False,"days":results,"events":list(state["events"].values())}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("snapshot",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    a.output.write_text(json.dumps(backtest(json.loads(a.snapshot.read_text())),indent=2))
if __name__=="__main__":
    main()
