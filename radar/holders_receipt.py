"""Read-only receipt evidence; a transfer alone does not prove revenue funding."""
import re

def verified_log(rpc,chain_id,tx_hash,contract,topic):
    if not re.fullmatch(r"0x[0-9a-fA-F]{64}",tx_hash) or not re.fullmatch(r"0x[0-9a-fA-F]{40}",contract) or not re.fullmatch(r"0x[0-9a-fA-F]{64}",topic):
        raise ValueError("Invalid evidence identifiers")
    if type(chain_id) is not int or chain_id<=0 or int(rpc("eth_chainId",[]),16)!=chain_id:
        raise ValueError("Wrong RPC chain")
    r=rpc("eth_getTransactionReceipt",[tx_hash])
    if not r or r.get("status")!="0x1" or r.get("transactionHash","").lower()!=tx_hash.lower():
        return []
    block=rpc("eth_getBlockByNumber",["finalized",False])
    if not block or int(r["blockNumber"],16)>int(block["number"],16):
        return []
    canonical=rpc("eth_getBlockByNumber",[r["blockNumber"],False])
    if not canonical or canonical.get("hash")!=r.get("blockHash"):
        return []
    return [{"chain_id":chain_id,"tx_hash":tx_hash,"log_index":log["logIndex"],"contract":contract,"status":"finalized_log_only","notification_eligible":False}
            for log in r.get("logs",[]) if log.get("removed") is False and log.get("address","").lower()==contract.lower()
            and log.get("topics") and log["topics"][0].lower()==topic.lower() and log.get("transactionHash","").lower()==tx_hash.lower()
            and log.get("blockHash")==r.get("blockHash")]
