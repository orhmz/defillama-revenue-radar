"""Offline regressions using archived RPC replies, not new live validation."""
import copy
import json
import unittest
from pathlib import Path
from radar.holders_solana import TOKEN_PROGRAM, verified_transfers


class Token2022Tests(unittest.TestCase):
    def setUp(self):
        observation=json.loads(Path('evidence/holders-v2/pump-transfer-verification.json').read_text())['observations'][0]
        self.calls={c['method']:c['response']['result'] for c in observation['calls']}
        self.expected=observation['result'][0]

    def check(self):
        r=self.expected
        return verified_transfers(lambda m,p:copy.deepcopy(self.calls[m]),r['signature'],r['mint'],r['destination_owner'])

    def instructions(self):
        tx=self.calls['getTransaction']
        return tx['transaction']['message']['instructions']+[i for group in tx['meta']['innerInstructions'] for i in group['instructions']]

    def target(self):
        return next(i for i in self.instructions() if i.get('parsed',{}).get('type')=='transferChecked'
                    and i['parsed']['info'].get('mint')==self.expected['mint'])

    def test_actual_archived_token2022_is_transfer_not_burn_or_funding(self):
        self.assertEqual(self.check(),[self.expected])
        self.assertFalse(self.expected['revenue_funding_verified'])
        self.assertFalse(self.expected['notification_eligible'])
        self.assertEqual(self.expected['amount_scope'],'instruction_gross_amount_not_net_receipt')

    def test_mismatched_instruction_and_destination_program_rejected(self):
        self.target()['programId']=TOKEN_PROGRAM
        self.assertEqual(self.check(),[])

    def test_unknown_program_rejected(self):
        self.target()['programId']='unknown'
        self.assertEqual(self.check(),[])

    def test_mint_case_is_not_normalized(self):
        self.target()['parsed']['info']['mint']=self.expected['mint'].lower()
        self.assertEqual(self.check(),[])

    def test_invalid_amount_and_decimals_rejected(self):
        amount=self.target()['parsed']['info']['tokenAmount']
        baseline=copy.deepcopy(amount)
        for change in ({'amount':True},{'amount':12},{'amount':'-1'},{'amount':'0'},
                       {'decimals':True},{'decimals':9},{'decimals':256}):
            amount.clear();amount.update(baseline);amount.update(change)
            self.assertEqual(self.check(),[])

    def test_future_transaction_version_fails_closed(self):
        self.calls['getTransaction']['version']=1
        with self.assertRaisesRegex(ValueError,'Unsupported'):self.check()
