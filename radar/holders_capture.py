"""Capture only global holders revenue, independently of unrelated feeds."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from .source_snapshot import FEEDS, snapshot
from .holders_http import fetch
from .holders_preview import feed

def capture(now, fetcher=fetch):
    url=FEEDS["holders_global"]
    data=snapshot(fetcher(url),source=url,today=now.date(),fetched_at=now.isoformat())
    doc={"status":"source_validated","alerts_enabled":False,"candidate_scan_performed":False,"feeds":{"holders_global":data},"errors":{}}
    feed(doc,now)
    return doc

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    doc=capture(datetime.now(timezone.utc))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(doc,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps(doc["feeds"]["holders_global"]["coverage"]))
if __name__=="__main__":
    main()
