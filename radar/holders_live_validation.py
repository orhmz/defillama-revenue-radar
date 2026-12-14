"""Real-provider enrichment audit. Exit nonzero on incomplete reviewed coverage."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from .holders_capture import capture
from .holders_enrich import enrich
from .holders_preview import feed, number
from .holders_ledger import save


def validate(snapshot, registry, now):
    _, rows = feed(snapshot, now)
    results = []
    for ident, record in registry.items():
        if ident not in rows:
            raise ValueError(f"Reviewed protocol absent from feed: {ident}")
        row = {**rows[ident], "rolling": rows[ident]["rolling_at_fetch"]}
        results.append(enrich(row, registry, now))
    incomplete = {}
    for result in results:
        market = result['details'].get('market', {})
        missing = [key for key in ('market_cap', 'fdv', 'liquidity', 'volume_24h')
                   if not number(market.get(key)) or (key != 'volume_24h' and market[key] <= 0)]
        if missing:
            incomplete[result['protocol_id']] = missing
    failed = [r['protocol_id'] for r in results if r['errors'] or r['protocol_id'] in incomplete]
    return {'mode':'live_provider_read_only','observed_at':now.isoformat(),
            'source_day':snapshot['feeds']['holders_global']['last_completed_utc_day'],
            'reviewed_count':len(registry),'failed_protocols':failed,'incomplete_market_fields':incomplete,'results':results,
            'alerts_enabled':False,'status':'passed' if registry and not failed else 'incomplete'}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--registry',type=Path,default=Path('config/holders-identity-registry.json'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    now=datetime.now(timezone.utc)
    result=validate(capture(now),json.loads(args.registry.read_text()),now)
    save(args.output,result)
    print(json.dumps({k:v for k,v in result.items() if k!='results'}))
    return 0 if result['status']=='passed' else 1

if __name__=='__main__':
    raise SystemExit(main())
