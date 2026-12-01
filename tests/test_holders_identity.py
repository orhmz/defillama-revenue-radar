import unittest
from radar.holders_identity import match_evm

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.expected={"verified":True,"source":"official fixture","chain_id":1,"address":"0x"+"ab"*20}
        self.observed={"chain_id":1,"address":"0x"+"AB"*20}
    def test_match(self):
        self.assertTrue(match_evm(self.expected,self.observed))
    def test_wrong_chain(self):
        self.observed["chain_id"]=2
        self.assertFalse(match_evm(self.expected,self.observed))
    def test_wrong_address(self):
        self.observed["address"]="0x"+"cd"*20
        self.assertFalse(match_evm(self.expected,self.observed))
    def test_unverified(self):
        self.expected["verified"]=False
        self.assertFalse(match_evm(self.expected,self.observed))
    def test_invalid_address(self):
        self.observed["address"]="0x0"
        self.assertFalse(match_evm(self.expected,self.observed))
