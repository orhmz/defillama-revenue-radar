import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from radar.holders_ledger import reconcile, load, save

def report(day="2026-11-30", reasons=None, flags=None):
    return {"mode":"preview","alerts_enabled":False,"day":day,"candidates":[
        {"id":"123","day":day,"reasons":reasons or ["weekly_momentum"],"flags":flags or []}]}
def empty():
    return {"version":1,"last_day":None,"events":{}}

class LedgerTests(unittest.TestCase):
    def test_repeat(self):
        state, events = reconcile(report(),empty())
        self.assertEqual(len(events),1)
        self.assertEqual(reconcile(report(),state)[1],[])
    def test_overlapping_episode(self):
        state,_ = reconcile(report(),empty())
        self.assertEqual(reconcile(report("2026-12-01"),state)[1],[])
    def test_rolling_only(self):
        self.assertEqual(reconcile(report(reasons=["rolling_watch"]),empty())[1],[])
    def test_missing(self):
        self.assertEqual(reconcile(report(flags=["incomplete_history"]),empty())[1],[])
    def test_no_baseline(self):
        self.assertEqual(reconcile(report(flags=["no_prior_coverage"]),empty())[1],[])
    def test_persistence(self):
        state,_ = reconcile(report(),empty())
        with TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"
            save(p,state)
            self.assertEqual(load(p),state)
    def test_out_of_order(self):
        state,_ = reconcile(report(),empty())
        with self.assertRaises(ValueError):
            reconcile(report("2026-11-29"),state)
    def test_never_notify(self):
        _,events = reconcile(report(),empty())
        self.assertFalse(events[0]["notification_eligible"])

    def test_material_new_week(self):
        first=report()
        first["candidates"][0]["current_7d_usd"]=10000
        state,_=reconcile(first,empty())
        later=report("2026-12-07")
        later["candidates"][0]["current_7d_usd"]=14000
        self.assertEqual(len(reconcile(later,state)[1]),1)
    def test_small_new_week(self):
        first=report()
        first["candidates"][0]["current_7d_usd"]=10000
        state,_=reconcile(first,empty())
        later=report("2026-12-07")
        later["candidates"][0]["current_7d_usd"]=11000
        self.assertEqual(reconcile(later,state)[1],[])

    def test_same_closed_period_not_event(self):
        self.assertEqual(reconcile(report(flags=["same_closed_period"]),empty())[1],[])
