"""Offline archive integrity. These tests do not fetch live sources."""
import hashlib
import json
import unittest
from pathlib import Path
from radar.holders_identity import token_address
from radar.holders_enrich import PROTOCOL_CHAINS

class RegistryTests(unittest.TestCase):
    def test_reviewed_addresses_match_archived_official_sources(self):
        registry=json.loads(Path('config/holders-identity-registry.json').read_text())
        root=Path('evidence/holders-v2')
        sources=json.loads((root/'sources.json').read_text())
        for ident,record in registry.items():
            with self.subTest(protocol=ident):
                identity=record['identity']
                self.assertEqual(record['protocol_id'],ident)
                self.assertEqual(PROTOCOL_CHAINS[identity['chain_id']],record['protocol_chain'])
                address=token_address(identity['chain_id'],identity['address'])
                source_key=next(k for k,v in sources.items() if v['source']==identity['source'])
                raw=(root/(source_key+'.raw')).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),record['review']['official_source_sha256'])
                self.assertIn(address.lower() if isinstance(identity['chain_id'],int) else address,
                              raw.decode().lower() if isinstance(identity['chain_id'],int) else raw.decode())
    def test_no_silent_unreviewed_coverage(self):
        coverage=json.loads(Path('evidence/holders-v2/identity-coverage.json').read_text())
        self.assertEqual(coverage['total'],coverage['reviewed']+coverage['unreviewed'])
        self.assertEqual(len(coverage['review_queue']),coverage['unreviewed'])
        self.assertTrue(all(r['status']=='unreviewed' and r['notification_eligible'] is False for r in coverage['review_queue']))
