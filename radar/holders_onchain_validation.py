"""Replay explicit read-only on-chain checks against a real public Solana RPC."""
import argparse
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from .holders_ledger import save
from .holders_solana import collector_swap, verified_transfers, GENESIS, TOKEN_PROGRAM, TOKEN_2022_PROGRAM
from .holders_archive_rpc import configured_endpoint, safe_source, redact
from .holders_research_http import NoRedirect

ENDPOINT='https://api.mainnet-beta.solana.com'
RAY='4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R'
COLLECTOR='PNLCQcVCD26aC7ZWgRyr5ptfaR7bBrWdTFgRWwu2tvF'
WSOL='So11111111111111111111111111111111111111112'
PUMP='pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn'
PUMP_WALLET='2ifjKjqtETDeHXKsrRxeKWUuwUtXxNS4HepT6eftj6Qz'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--signature',required=True)
    parser.add_argument('--case',choices=['ray-swap','pump-transfer'],default='ray-swap')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--require-archive',action='store_true')
    args=parser.parse_args()
    try:
        private=configured_endpoint()
        if args.require_archive and not private:raise ValueError('Archive RPC secret is missing')
        endpoints = ([private] if private else ['https://solana-rpc.publicnode.com', ENDPOINT]
                     if args.case == 'pump-transfer' else [ENDPOINT, 'https://solana-rpc.publicnode.com'])
        result = validate_endpoints(args.case, args.signature, endpoints)
    except ValueError as exc:
        result={'mode':'live_read_only_onchain','case':args.case,'alerts_enabled':False,
                'status':'incomplete','execution':None,'error':str(exc),
                'authenticated_archive_verified':False,'revenue_funding_verified':False,
                'burn_verified':False,'distribution_verified':False}
    save(args.output,result)
    print(json.dumps({k:v for k,v in result.items() if k!='calls'}))
    return 1 if result['status']=='incomplete' else 0


def validate_endpoints(case, signature, endpoints, opener=None, sleep=time.sleep):
    # These are the same two reviewed mainnet RPCs used by identity research.
    allowed = {ENDPOINT, 'https://solana-rpc.publicnode.com'}
    private=configured_endpoint()
    if private:allowed.add(private)
    # A configured private endpoint is tested exclusively. Public fallback must
    # never hide a missing/invalid key or be credited as authenticated success.
    if private and endpoints != [private]:raise ValueError('Archive validation requires the configured endpoint exclusively')
    if not endpoints or len(endpoints)>2 or len(set(endpoints))!=len(endpoints) or any(e not in allowed for e in endpoints):
        raise ValueError('Unreviewed RPC fallback')
    calls, failures = [], []
    opener=opener or urllib.request.build_opener(NoRedirect()).open
    for endpoint in endpoints:
        try:
            execution = validate_one(case, signature, endpoint, calls, opener, sleep)
            return {'mode':'live_read_only_onchain','case':case,'alerts_enabled':False,
                    'calls':calls,'provider_failures':failures,'verified_source':safe_source(endpoint),
                    'authenticated_archive_verified':endpoint==private,
                    'revenue_funding_verified':False,'burn_verified':False,'distribution_verified':False,
                    'execution':redact(execution,endpoint),'status':'passed_bounded_execution_only'}
        except (ValueError,KeyError,TypeError,OSError) as exc:
            error=(('HTTPError status='+str(exc.code)) if isinstance(exc,HTTPError)
                   else type(exc).__name__) if endpoint==private else str(exc)
            failures.append({'source':safe_source(endpoint),'error':error})
    return {'mode':'live_read_only_onchain','case':case,'alerts_enabled':False,'calls':calls,
            'provider_failures':failures,'revenue_funding_verified':False,'burn_verified':False,
            'distribution_verified':False,'execution':None,'status':'incomplete',
            'authenticated_archive_verified':False,
            'error':'No reviewed provider supplied complete finalized evidence'}


def validate_one(case, signature, endpoint, calls, opener, sleep):
    def rpc(method,params):
        if method not in {'getGenesisHash','getAccountInfo','getSignatureStatuses','getTransaction'}:
            raise ValueError('Unapproved read-only Solana method')
        record={'source':safe_source(endpoint),'method':method,'params':params,'retrieved_at':datetime.now(timezone.utc).isoformat()}
        calls.append(record)
        req=urllib.request.Request(endpoint,data=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),headers={'Content-Type':'application/json'})
        for attempt in range(3):
            try:
                with opener(req,timeout=30) as response: body=json.load(response)
                break
            except HTTPError as exc:
                if exc.code!=429 or attempt==2:raise
                delay=exc.headers.get('Retry-After','2')
                if not delay.isdigit() or int(delay)>30:raise
                sleep(int(delay))
        record['response']=redact(body,endpoint)
        if safe_source(endpoint)=='helius_mainnet_authenticated' and (
                not isinstance(body,dict) or body.get('jsonrpc')!='2.0'
                or type(body.get('id')) is not int or body['id']!=1
                or ('result' in body)==('error' in body)):
            raise ValueError('Invalid archive JSON-RPC envelope')
        if 'error' in body:raise ValueError('RPC error: '+str(body['error']))
        return body['result']
    if rpc('getGenesisHash',[])!=GENESIS:raise ValueError('Wrong network')
    token, program = (PUMP,TOKEN_2022_PROGRAM) if case == 'pump-transfer' else (RAY,TOKEN_PROGRAM)
    mint=rpc('getAccountInfo',[token,{'encoding':'jsonParsed','commitment':'finalized'}])['value']
    if not mint or mint['owner']!=program or mint['data']['parsed']['type']!='mint':
        raise ValueError('Wrong mint program or type')
    info=mint['data']['parsed']['info']
    if type(info['decimals']) is not int or info['decimals']!=6 or info.get('isInitialized') is not True:
        raise ValueError('Mint identity changed')
    if case == 'ray-swap':
        if info['mintAuthority'] is not None:raise ValueError('Mint authority changed')
        execution=collector_swap(rpc,signature,COLLECTOR,WSOL,RAY)
    else:
        execution=verified_transfers(rpc,signature,PUMP,PUMP_WALLET)
    if not execution:raise ValueError('No finalized bounded execution evidence')
    return execution

if __name__=='__main__':raise SystemExit(main())
