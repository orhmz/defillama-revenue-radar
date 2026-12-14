import unittest
from datetime import datetime, timezone, timedelta
from radar.holders_preview import scan

NOW = datetime(2026,12,1,12,tzinfo=timezone.utc)
def doc(stamp="2026-12-01T10:00:00+00:00", day="2026-11-30", rows=None):
    rows = rows or []
    return {"status":"source_validated","alerts_enabled":False,"candidate_scan_performed":False,
      "feeds":{"holders_global":{"source":"https://api.llama.fi/overview/fees?dataType=dailyHoldersRevenue",
      "fetched_at_utc":stamp,"last_completed_utc_day":day,
      "coverage":{"product_protocols":len(rows)},"protocols":rows}}}
def row(value=5000, a=10000, b=0):
    series={(NOW.date()-timedelta(days=i+1)).isoformat(): (a if i<7 else b) for i in range(14)}
    series['2026-11-30']=value
    return {"id":"1","name":"Test","chains":["Test"],"daily_completed_utc":series,
      "rolling_at_fetch":{"total24h":value},"current_7d_usd":a,"previous_7d_usd":b,"complete_14d":b is not None}
def old(rows=None):
    return doc("2026-11-30T10:00:00+00:00","2026-11-29",rows)
class PreviewTests(unittest.TestCase):
    def test_no_notifications(self):
        r=scan(doc(rows=[row()]),old(),NOW)
        self.assertFalse(r["alerts_enabled"])
        self.assertFalse(r["candidates"][0]["notification_eligible"])
    def test_missing_not_zero(self):
        c=scan(doc(rows=[row(b=None)]),old(),NOW)["candidates"][0]
        self.assertNotIn("positive_after_zero_window",c["reasons"])
        self.assertIn("incomplete_history",c["flags"])
    def test_new_listing_unconfirmed(self):
        c=scan(doc(rows=[row()]),old(),NOW)["candidates"][0]
        self.assertIn("no_prior_coverage",c["flags"])
    def test_stale(self):
        with self.assertRaises(ValueError):
            scan(doc("2026-11-30T10:00:00+00:00"),old(),NOW)
    def test_threshold(self):
        self.assertEqual(scan(doc(rows=[row(40000,50000,10000)]),old(),NOW)["candidates"][0]["tier"],"very_strong")
    def test_same_period(self):
        p=doc("2026-12-01T09:00:00+00:00",rows=[row()])
        self.assertIn("same_closed_period",scan(doc(rows=[row()]),p,NOW)["candidates"][0]["flags"])
    def test_invalid_metric(self):
        d=doc()
        d["feeds"]["holders_global"]["source"]="wrong"
        with self.assertRaises(ValueError):
            scan(d,old(),NOW)

    def test_boolean_not_zero(self):
        c=scan(doc(rows=[row(b=False)]),old(),NOW)["candidates"][0]
        self.assertNotIn("positive_after_zero_window",c["reasons"])
