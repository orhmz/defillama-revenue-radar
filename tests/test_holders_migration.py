import unittest
from radar.holders_migration import import_history
from radar.holders_ledger import reconcile
from test_holders_ledger import empty,report

class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.record={"metric":"dailyHoldersRevenue","scope":"holders_global","delivery_verified":True,"delivery_reference":"fixture receipt","reviewed":True,"source":"fixture","protocol_id":"123","chain":"Ethereum","kind":"weekly_momentum","period":"2026-11-30","current_7d_usd":10000}
    def test_import_idempotent(self):
        state,pending=import_history(empty(),[self.record])
        self.assertFalse(pending)
        self.assertEqual(import_history(state,[self.record])[0],state)
        self.assertFalse(state["events"])
    def test_unreviewed(self):
        self.record["reviewed"]=False
        state,pending=import_history(empty(),[self.record])
        self.assertEqual(len(pending),1)
        self.assertFalse(state["notification_history"])
    def test_history_suppresses_repeat(self):
        state,_=import_history(empty(),[self.record])
        state,events=reconcile(report(),state)
        self.assertFalse(events)
        self.assertEqual(len(state["notification_history"]),1)
        self.assertFalse(reconcile(report("2026-12-01"),state)[1])
    def test_material_new_event(self):
        state,_=import_history(empty(),[self.record])
        later=report("2026-12-07")
        later["candidates"][0]["current_7d_usd"]=14000
        self.assertEqual(len(reconcile(later,state)[1]),1)
    def test_conflict(self):
        state,_=import_history(empty(),[self.record])
        with self.assertRaises(ValueError):
            import_history(state,[{**self.record,"current_7d_usd":20000}])

    def test_different_metric_does_not_suppress_holders(self):
        self.record['metric']='dailyRevenue'
        state,pending=import_history(empty(),[self.record])
        self.assertEqual(pending,[self.record])
        self.assertEqual(len(reconcile(report(),state)[1]),1)
    def test_no_delivery_receipt_or_malformed_record(self):
        self.record.pop('delivery_reference')
        state,pending=import_history(empty(),[self.record,None,{},'bad'])
        self.assertEqual(len(pending),4)
        self.assertFalse(state['notification_history'])

    def test_invalid_provenance_and_noncanonical_period_stay_pending(self):
        for field, value in (("source", " "), ("source", True), ("chain", ["Ethereum"]),
                             ("protocol_id", 123), ("period", "20261130")):
            with self.subTest(field=field, value=value):
                record = {**self.record, field: value}
                state, pending = import_history(empty(), [record])
                self.assertEqual(pending, [record])
                self.assertEqual(state["notification_history"], {})
