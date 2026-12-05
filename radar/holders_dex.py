"""Preview market adapter for explicitly mapped EVM tokens using DexScreener."""
import json
import urllib.request
from datetime import datetime,timezone
from .holders_identity import evm_address
from .holders_preview import number
from .holders_market import assess_market

# Explicit mappings only; unsupported networks remain unknown.
CHAINS={1:"ethereum",56:"bsc",137:"polygon",42161:"arbitrum",8453:"base",10:"optimism",43114:"avalanche"}

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"holders-radar-preview/1.0"})
    with urllib.request.urlopen(req,timeout=25) as response:
        return json.load(response)

def market(expected,revenue_30d,fetcher=fetch,clock=lambda:datetime.now(timezone.utc),raw=False):
    chain=expected.get("chain_id")
    if expected.get("verified") is not True or not expected.get("source") or type(chain) is not int or chain not in CHAINS:
        raise ValueError("Unsupported or unverified token")
    address=evm_address(expected.get("address"))
    network=CHAINS[chain]
    url=f"https://api.dexscreener.com/token-pairs/v1/{network}/{address}"
    pairs=fetcher(url)
    if not isinstance(pairs,list):
        raise ValueError("Unexpected market response")
    matches=[]
    for pair in pairs:
        if not isinstance(pair,dict) or pair.get("chainId")!=network:
            continue
        base=pair.get("baseToken")
        if not isinstance(base,dict):
            continue
        try:
            if evm_address(base.get("address"))!=address:
                continue
        except ValueError:
            continue
        pool=pair.get("liquidity")
        if not isinstance(pool,dict):
            continue
        liquidity=pool.get("usd")
        if number(liquidity) and liquidity>0:
            matches.append((liquidity,pair))
    if not matches:
        raise ValueError("No matching liquid base-token pair")
    liquidity,pair=max(matches,key=lambda item:item[0])
    volume=pair.get("volume")
    if not isinstance(volume,dict):
        volume={}
    now=clock()
    observed={"chain_id":chain,"address":address,"source":url,"currency":"USD",
              "observed_at":now.isoformat(),"market_cap":pair.get("marketCap"),
              "fdv":pair.get("fdv"),"liquidity":liquidity,
              "volume_24h":volume.get("h24")}
    observed.update({"pair_address":pair.get("pairAddress"),"liquidity_scope":"largest matching pool only",
                   "volume_scope":"selected pool only","timestamp_type":"retrieval_time_not_provider_quote_time"})
    if raw:
        return observed
    return assess_market(expected,observed,revenue_30d,now)
