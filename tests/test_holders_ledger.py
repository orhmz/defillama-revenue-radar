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

    def quiet_day(self, state, day, observed=True):
        r=report(day)
        r["candidates"]=[]
        r["observations"]={"123":{"weekly_momentum":False,"positive_after_zero_window":False}} if observed else {}
        return reconcile(r,state)[0]

    def test_rearm_after_seven_quiet_days(self):
        state,_=reconcile(report(),empty())
        for i in range(1,8):
            state=self.quiet_day(state,f"2026-12-{i:02d}")
        self.assertEqual(len(reconcile(report("2026-12-08"),state)[1]),1)

    def test_missing_day_breaks_quiet_streak(self):
        state,_=reconcile(report(),empty())
        for i in range(1,8):
            state=self.quiet_day(state,f"2026-12-{i:02d}",observed=i!=4)
        self.assertEqual(reconcile(report("2026-12-08"),state)[1],[])

    def test_gap_breaks_quiet_streak(self):
        state,_=reconcile(report(),empty())
        for i in (1,2,3,5,6,7,8):
            state=self.quiet_day(state,f"2026-12-{i:02d}")
        self.assertEqual(reconcile(report("2026-12-09"),state)[1],[])

    def test_same_day_does_not_increment_quiet(self):
        state,_=reconcile(report(),empty())
        for _ in range(8):
            state=self.quiet_day(state,"2026-12-01")
        self.assertEqual(state["quiet"]["123"]["weekly_momentum"],1)

    def test_zero_window_can_rearm(self):
        state,_=reconcile(report(reasons=["positive_after_zero_window"]),empty())
        for i in range(1,8):
            state=self.quiet_day(state,f"2026-12-{i:02d}")
        self.assertEqual(len(reconcile(report("2026-12-08",reasons=["positive_after_zero_window"]),state)[1]),1)
