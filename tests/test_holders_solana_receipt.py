"""Offline regressions against archived real RPC evidence, NOT new live validation."""
import copy
import json
import unittest
from pathlib import Path
from radar.holders_solana import verified_transfers

class SolanaReceiptTests(unittest.TestCase):
    def setUp(self):
        archive=json.loads(Path('evidence/holders-v2/ray-transfer-verification.json').read_text())
        self.calls={r['method']:r['response']['result'] for r in archive['calls']}
        r=archive['result'][0]
        self.signature=r['signature'];self.mint=r['mint'];self.owner=r['destination_owner']
    def run_check(self):
        return verified_transfers(lambda m,p:copy.deepcopy(self.calls[m]),self.signature,self.mint,self.owner)
    def test_archived_transfer_not_revenue_proof(self):
        result=self.run_check()
        self.assertEqual(result[0]['amount_raw'],'130')
        self.assertFalse(result[0]['revenue_funding_verified'])
        self.assertFalse(result[0]['notification_eligible'])
    def test_unfinalized(self):
        self.calls['getSignatureStatuses']['value'][0]['confirmationStatus']='confirmed'
        self.assertEqual(self.run_check(),[])
    def test_failure(self):
        self.calls['getTransaction']['meta']['err']={'InstructionError':[1,'InvalidArgument']}
        self.assertEqual(self.run_check(),[])
    def test_wrong_network(self):
        self.calls['getGenesisHash']='devnet'
        with self.assertRaises(ValueError):self.run_check()
    def test_wrong_mint(self):
        self.calls['getTransaction']['transaction']['message']['instructions'][1]['parsed']['info']['mint']='bad'
        self.assertEqual(self.run_check(),[])
    def test_wrong_slot(self):
        self.calls['getTransaction']['slot']+=1
        self.assertEqual(self.run_check(),[])


class CollectorSwapTests(unittest.TestCase):
    def setUp(self):
        archive=json.loads(Path('evidence/holders-v2/ray-swap-verification.json').read_text())
        self.calls={r['method']:r['response']['result'] for r in archive['calls']}
        self.expected=archive['result']
    def check(self):
        from radar.holders_solana import collector_swap
        r=self.expected
        return collector_swap(lambda m,p:copy.deepcopy(self.calls[m]),r['signature'],r['collector'],r['input_mint'],r['output_mint'])
    def test_reviewed_collector_executed_swap(self):
        self.assertEqual(self.check(),self.expected)
        self.assertFalse(self.check()['revenue_funding_verified'])
    def test_non_signing_collector_rejected(self):
        for key in self.calls['getTransaction']['transaction']['message']['accountKeys']:
            if key['pubkey']==self.expected['collector']:key['signer']=False
        self.assertIsNone(self.check())
    def test_missing_balance_is_not_zero(self):
        self.calls['getTransaction']['meta']['preTokenBalances']=[]
        with self.assertRaises(ValueError):self.check()
    def test_wrong_amount_rejected(self):
        for b in self.calls['getTransaction']['meta']['postTokenBalances']:
            if b.get('owner')==self.expected['collector'] and b['mint']==self.expected['output_mint']:
                b['uiTokenAmount']['amount']=str(int(b['uiTokenAmount']['amount'])+1)
        self.assertIsNone(self.check())
