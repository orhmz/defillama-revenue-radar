import json
import tempfile
import unittest
from pathlib import Path
from test_holders_preview import doc, row, old, NOW
from radar.holders_advance import advance
from radar.holders_ledger import event_key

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
    def test_revision_is_not_event(self):
        advance(self.incoming,self.p,NOW)
        before=self.ledger.read_bytes()
        baseline=self.current.read_bytes()
        revised=doc(rows=[row(a=25000,b=10000)])
        revised["feeds"]["holders_global"]["fetched_at_utc"]="2026-12-01T11:00:00+00:00"
        self.assertEqual(advance(revised,self.p,NOW),"same_period_preserved")
        self.assertEqual(self.ledger.read_bytes(),before)
        self.assertEqual(self.current.read_bytes(),baseline)
        audit=json.loads((self.p/"holders-revision.json").read_text())
        self.assertEqual(audit["changes"][0]["changes"]["current_7d_usd"],{"before":20000,"after":25000})
        self.assertFalse(audit["alerts_enabled"])

    def test_gap_recovery_preserves_history(self):
        self.current.write_text(json.dumps(doc("2026-11-28T10:00:00+00:00","2026-11-27",[row()])))
        self.incoming["feeds"]["holders_global"]["coverage"]["daily_window_start"]="2026-11-01"
        key=event_key("123","weekly_momentum","2026-11-27")
        event={"event_id":key,"protocol_id":"123","kind":"weekly_momentum","first_period":"2026-11-27","status":"preview_unverified","notification_eligible":False}
        state={"version":1,"last_day":"2026-11-27","events":{key:event},"quiet":{"123":{"weekly_momentum":6}}}
        self.ledger.write_text(json.dumps(state))
        self.assertEqual(advance(self.incoming,self.p,NOW),"gap_rebaseline")
        recovered=json.loads(self.ledger.read_text())
        self.assertEqual(recovered["events"],state["events"])
        self.assertEqual(recovered["quiet"],{})
        self.assertEqual(recovered["last_day"],"2026-11-30")
        report=json.loads((self.p/"holders-report.json").read_text())
        self.assertEqual(report["missing_days"],2)
        self.assertEqual(report["preview_events"],[])
        self.assertEqual(advance(self.incoming,self.p,NOW),"same_period_preserved")
