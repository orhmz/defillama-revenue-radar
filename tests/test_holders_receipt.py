import unittest
from radar.holders_receipt import verified_log

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tx="0x"+"ab"*32
        self.contract="0x"+"cd"*20
        self.topic="0x"+"ef"*32
        self.block="0x"+"12"*32
        self.receipt={"status":"0x1","transactionHash":self.tx,"blockNumber":"0x10","blockHash":self.block,"logs":[{"removed":False,"address":self.contract,"topics":[self.topic],"transactionHash":self.tx,"blockHash":self.block,"logIndex":"0x0"}]}
        self.chain="0x1"
        self.finalized="0x20"
        self.canonical=self.block
    def rpc(self,method,params):
        if method=="eth_chainId": return self.chain
        if method=="eth_getTransactionReceipt": return self.receipt
        if params[0]=="finalized": return {"number":self.finalized}
        return {"hash":self.canonical}
    def check(self):
        return verified_log(self.rpc,1,self.tx,self.contract,self.topic)
    def test_finalized(self):
        result=self.check()
        self.assertEqual(result[0]["status"],"finalized_log_only")
        self.assertFalse(result[0]["notification_eligible"])
    def test_failed(self):
        self.receipt["status"]="0x0"
        self.assertEqual(self.check(),[])
    def test_unfinalized(self):
        self.finalized="0xf"
        self.assertEqual(self.check(),[])
    def test_reorg(self):
        self.canonical="0x"+"34"*32
        self.assertEqual(self.check(),[])
    def test_wrong_network(self):
        self.chain="0x2"
        with self.assertRaises(ValueError): self.check()
    def test_wrong_topic(self):
        self.receipt["logs"][0]["topics"]=["0x"+"11"*32]
        self.assertEqual(self.check(),[])
    def test_removed(self):
        self.receipt["logs"][0]["removed"]=True
        self.assertEqual(self.check(),[])
