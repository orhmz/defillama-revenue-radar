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
