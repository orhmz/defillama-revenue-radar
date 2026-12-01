import json
import tempfile
import unittest
from pathlib import Path
from test_holders_preview import doc, row, old, NOW
from radar.holders_advance import advance

class AdvanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        self.current=self.p/"holders-current.json"
        self.ledger=self.p/"holders-preview.json"
        self.current.write_text(json.dumps(old([row()])))
        self.ledger.write_text(json.dumps({"version":1,"last_day":None,"events":{}}))
        self.incoming=doc(rows=[row(a=20000,b=10000)])
    def test_advance_and_repeat(self):
        self.assertEqual(advance(self.incoming,self.p,NOW),"advanced_preview")
        state=self.ledger.read_bytes()
        self.assertEqual(len(json.loads(state)["events"]),1)
        self.assertEqual(advance(self.incoming,self.p,NOW),"same_period_preserved")
        self.assertEqual(self.ledger.read_bytes(),state)
    def test_missing_ledger(self):
        self.ledger.unlink()
        with self.assertRaises(ValueError):
            advance(self.incoming,self.p,NOW)
        self.assertFalse(self.ledger.exists())
    def test_gap(self):
        self.current.write_text(json.dumps(doc("2026-11-28T10:00:00+00:00","2026-11-27",[row()])))
        before=self.current.read_bytes()
        with self.assertRaises(ValueError):
            advance(self.incoming,self.p,NOW)
        self.assertEqual(self.current.read_bytes(),before)
    def test_invalid_source(self):
        self.incoming["status"]="incomplete"
        before=self.ledger.read_bytes()
        with self.assertRaises(ValueError):
            advance(self.incoming,self.p,NOW)
        self.assertEqual(self.ledger.read_bytes(),before)
