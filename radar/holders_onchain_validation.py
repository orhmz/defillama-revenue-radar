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
    args=parser.parse_args()
    endpoint = 'https://solana-rpc.publicnode.com' if args.case == 'pump-transfer' else ENDPOINT
    calls=[]
    def rpc(method,params):
        record={'source':endpoint,'method':method,'params':params,'retrieved_at':datetime.now(timezone.utc).isoformat()}
        calls.append(record)
        req=urllib.request.Request(endpoint,data=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),headers={'Content-Type':'application/json'})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req,timeout=30) as response: body=json.load(response)
                break
            except HTTPError as exc:
                if exc.code!=429 or attempt==2:raise
                delay=exc.headers.get('Retry-After','2')
                if not delay.isdigit() or int(delay)>30:raise
                time.sleep(int(delay))
        record['response']=body
        if 'error' in body:raise ValueError('RPC error: '+str(body['error']))
        return body['result']
    result={'mode':'live_read_only_onchain','case':args.case,'alerts_enabled':False,'calls':calls,
            'revenue_funding_verified':False,'burn_verified':False,'distribution_verified':False}
    try:
        if rpc('getGenesisHash',[])!=GENESIS:raise ValueError('Wrong network')
        token, program = (PUMP,TOKEN_2022_PROGRAM) if args.case == 'pump-transfer' else (RAY,TOKEN_PROGRAM)
        mint=rpc('getAccountInfo',[token,{'encoding':'jsonParsed','commitment':'finalized'}])['value']
        if not mint or mint['owner']!=program or mint['data']['parsed']['type']!='mint':
            raise ValueError('Wrong mint program or type')
        info=mint['data']['parsed']['info']
        if type(info['decimals']) is not int or info['decimals']!=6 or info.get('isInitialized') is not True:
            raise ValueError('Mint identity changed')
        if args.case == 'ray-swap':
            if info['mintAuthority'] is not None:raise ValueError('Mint authority changed')
            result['execution']=collector_swap(rpc,args.signature,COLLECTOR,WSOL,RAY)
        else:
            result['execution']=verified_transfers(rpc,args.signature,PUMP,PUMP_WALLET)
        if not result['execution']:raise ValueError('No finalized bounded execution evidence')
        result['status']='passed_bounded_execution_only'
    except (ValueError,KeyError,TypeError,OSError) as exc:
        result['status']='incomplete';result['error']=str(exc)
    save(args.output,result)
    print(json.dumps({k:v for k,v in result.items() if k!='calls'}))
    return 1 if result['status']=='incomplete' else 0

if __name__=='__main__':raise SystemExit(main())
