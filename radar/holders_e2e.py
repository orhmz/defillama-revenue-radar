"""Real-source, isolated restart verification. Never writes the supplied baseline."""
import argparse
import hashlib
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from .holders_capture import capture
from .holders_advance import advance
from .holders_ledger import save


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('baseline',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    now=datetime.now(timezone.utc)
    incoming=capture(now)
    with tempfile.TemporaryDirectory() as tmp:
        directory=Path(tmp)/'state'
        shutil.copytree(args.baseline,directory)
        before=json.loads((directory/'holders-preview.json').read_text())
        first=advance(incoming,directory,now)
        ledger=(directory/'holders-preview.json').read_bytes()
        second=advance(incoming,directory,now)
        if ledger != (directory/'holders-preview.json').read_bytes():
            raise AssertionError('Restart changed ledger')
        after=json.loads(ledger)
        for key,event in before['events'].items():
            if after['events'].get(key)!=event:raise AssertionError('Historical event changed')
        if any(e.get('notification_eligible') is not False for e in after['events'].values()):
            raise AssertionError('Preview event became eligible')
        result={'mode':'real_source_isolated_restart','status':'passed','observed_at':now.isoformat(),
                'first_result':first,'repeat_result':second,'ledger_sha256':hashlib.sha256(ledger).hexdigest(),
                'source_day':after['last_day'],'events_before':len(before['events']),
                'events_after':len(after['events']),'alerts_enabled':False}
        save(args.output,result)
        print(json.dumps(result))

if __name__=='__main__':main()
