import unittest
from radar.holders_score import score, WEIGHTS

class ScoreTests(unittest.TestCase):
    def test_full(self):
        self.assertEqual(score(dict.fromkeys(WEIGHTS,1))["score"],100)
    def test_unknown_not_normalized(self):
        r=score({"momentum":1})
        self.assertEqual(r["score"],20)
        self.assertEqual(r["coverage_pct"],20)
        self.assertEqual(r["maximum_possible"],100)
    def test_zero_distinct_from_unknown(self):
        r=score({"mechanism":0})
        self.assertEqual(r["coverage_pct"],25)
        self.assertEqual(r["maximum_possible"],75)
    def test_invalid(self):
        for value in (True,float("nan"),float("inf"),-1,1.1):
            with self.assertRaises(ValueError):
                score({"momentum":value})
    def test_never_notify(self):
        self.assertFalse(score(dict.fromkeys(WEIGHTS,1))["notification_eligible"])
    def test_unknown_factor(self):
        with self.assertRaises(ValueError):
            score({"unrecognized":1})
