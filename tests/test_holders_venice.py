"""Offline VVV versus receipt/compute-token and wrong-network boundaries."""
import json
import unittest
from pathlib import Path
from radar.holders_official_table import token_table

RULE=next(r for r in json.loads(Path('config/holders-research-sources.json').read_text()) if r.get('symbol')=='VVV')
RAW='<table><tr><th>Asset</th><th>Contract (Base)</th></tr><tr><td>VVV</td><td>0xacfE6019Ed1A7Dc6f7B508C02d1b04ec88cC21bf</td></tr><tr><td>DIEM</td><td>0xF4d97F2da56e8c3098f3a8D538DB630A2606a024</td></tr></table>'

class VeniceTests(unittest.TestCase):
    def test_reviewed_vvv_base_table(self):
        self.assertEqual(token_table(RAW,RULE['table_selection'])['token_row'],RULE['table_selection']['reviewed_row'])
    def test_receipt_compute_token_wrong_network_and_duplicate_rejected(self):
        for raw in [RAW.replace('VVV','sVVV'),RAW.replace('VVV','DIEM'),RAW.replace('Contract (Base)','Contract (Ethereum)'),RAW+RAW,RAW.replace('0xacfE','0xacfF')]:
            with self.assertRaises(ValueError):token_table(raw,RULE['table_selection'])
