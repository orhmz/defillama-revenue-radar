"""Offline negative cases found during the final preview review."""
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from radar.holders_advance import advance
from radar.holders_backtest import backtest
from radar.holders_ledger import event_key, reconcile, validate_state
from radar.holders_live_validation import validate
from radar.holders_migration import import_history
from test_holders_preview import NOW, doc, old, row, scan


def complete_row(ident="1", missing=False):
    result = row(a=0, b=0)
    result["id"] = ident
    result["daily_completed_utc"] = {f"2026-11-{d:02d}": None if missing else 0 for d in range(1, 31)}
    result["complete_14d"] = not missing
    return result


def history_snapshot(rows):
    result = doc(rows=rows)
    result["feeds"]["holders_global"]["coverage"]["daily_window_start"] = "2026-11-01"
    return result


class LedgerValidationTests(unittest.TestCase):
    def setUp(self):
        self.incoming = doc(rows=[row(a=20000, b=10000)])
        self.state, _ = reconcile(scan(self.incoming, old([row()]), NOW),
                                  {"version": 1, "last_day": None, "events": {}})

    def test_same_day_rejects_corrupt_state_without_writing_checkpoint(self):
        mutations = [lambda s: s.update(version=2), lambda s: s.update(version=True),
                     lambda s: s.update(events=[]),
                     lambda s: next(iter(s["events"].values())).update(notification_eligible=True),
                     lambda s: next(iter(s["events"].values())).update(event_id="wrong"),
                     lambda s: s.update(quiet={"1": {"weekly_momentum": True}}),
                     lambda s: s.update(quiet={"1": {"weekly_momentum": -1}})]
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index), tempfile.TemporaryDirectory() as temp:
                directory = Path(temp)
                bad = deepcopy(self.state)
                mutate(bad)
                (directory / "holders-current.json").write_text(json.dumps(self.incoming))
                ledger = directory / "holders-preview.json"
                ledger.write_text(json.dumps(bad))
                before = ledger.read_bytes()
                with self.assertRaises(ValueError):
                    advance(self.incoming, directory, NOW)
                self.assertEqual(ledger.read_bytes(), before)
                self.assertFalse((directory / "holders-transaction.json").exists())

    def test_gap_cannot_advance_an_unknown_ledger_version(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "holders-current.json").write_text(json.dumps(
                doc("2026-11-28T10:00:00+00:00", "2026-11-27", [row()])))
            ledger = directory / "holders-preview.json"
            ledger.write_text(json.dumps({"version": 2, "last_day": "2026-11-27", "events": {}}))
            before = ledger.read_bytes()
            with self.assertRaisesRegex(ValueError, "version"):
                advance(history_snapshot([complete_row()]), directory, NOW)
            self.assertEqual(ledger.read_bytes(), before)

    def test_reconcile_itself_rejects_corrupt_existing_event(self):
        state = deepcopy(self.state)
        next(iter(state["events"].values()))["protocol_id"] = "different_protocol"
        with self.assertRaisesRegex(ValueError, "identity"):
            reconcile(scan(self.incoming, old([row()]), NOW), state)

    def test_invalid_dates_and_event_after_checkpoint_are_rejected(self):
        for change in ({"last_day": "20261130"}, {"last_day": None},
                       {"last_day": "2026-11-29"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_state({**self.state, **change})

    def test_unverified_history_cannot_suppress_future_signals(self):
        state = deepcopy(self.state)
        key = event_key("1", "weekly_momentum", "2026-11-30")
        state["notification_history"] = {key: {
            "event_id": key, "protocol_id": "1", "kind": "weekly_momentum",
            "period": "2026-11-30", "status": "historical_notification",
            "notification_eligible": False, "delivery_verified": False, "current_7d_usd": 10000}}
        with self.assertRaisesRegex(ValueError, "historical"):
            validate_state(state)

    def test_historical_entry_missing_its_revenue_baseline_is_rejected(self):
        record = {"metric": "dailyHoldersRevenue", "scope": "holders_global", "delivery_verified": True,
                  "delivery_reference": "offline fixture", "reviewed": True, "source": "offline fixture",
                  "protocol_id": "1", "chain": "Ethereum", "kind": "weekly_momentum",
                  "period": "2026-11-30", "current_7d_usd": 10000}
        state, pending = import_history(self.state, [record])
        self.assertEqual(pending, [])
        next(iter(state["notification_history"].values())).pop("current_7d_usd")
        with self.assertRaisesRegex(ValueError, "amount"):
            validate_state(state)


class RetrospectiveCoverageTests(unittest.TestCase):
    def test_partial_data_is_explicit_and_known_zero_is_complete(self):
        result = backtest(history_snapshot([complete_row("1"), complete_row("2", missing=True)]))
        for day in result["days"]:
            self.assertEqual(day["complete_protocols"], 1)
            self.assertEqual(day["expected_protocols"], 2)
            self.assertEqual(day["incomplete_protocol_ids"], ["2"])
            self.assertEqual(day["coverage_status"], "partial")
            self.assertEqual(day["candidate_events"], 0)

    def test_day_without_any_complete_protocol_is_unavailable(self):
        result = backtest(history_snapshot([complete_row(missing=True)]))
        self.assertTrue(all(d["coverage_status"] == "unavailable" for d in result["days"]))
        self.assertTrue(all(d["incomplete_protocol_ids"] == ["1"] for d in result["days"]))
        self.assertEqual(result["events"], [])

    def test_gap_does_not_claim_empty_observations_cover_the_missing_days(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "holders-current.json").write_text(json.dumps(
                doc("2026-11-28T10:00:00+00:00", "2026-11-27", [row()])))
            (directory / "holders-preview.json").write_text(json.dumps(
                {"version": 1, "last_day": "2026-11-27", "events": {}}))
            self.assertEqual(advance(history_snapshot([complete_row(missing=True)]), directory, NOW), "gap_rebaseline")
            report = json.loads((directory / "holders-gap-review.json").read_text())
            self.assertEqual(report["uncovered_days"], ["2026-11-28", "2026-11-29", "2026-11-30"])
            self.assertEqual(report["partially_covered_days"], [])
            self.assertFalse(report["alerts_enabled"])

    def test_duplicate_protocol_history_cannot_be_replayed(self):
        with self.assertRaisesRegex(ValueError, "coverage"):
            backtest(history_snapshot([complete_row(), complete_row()]))


class EnrichmentCompletenessTests(unittest.TestCase):
    def check(self, fields):
        result = {"protocol_id": "1", "details": {"market": fields}, "errors": {}}
        with patch("radar.holders_live_validation.enrich", return_value=result):
            return validate(doc(rows=[row()]), {"1": {}}, NOW)

    def test_missing_values_cannot_pass_live_validation(self):
        result = self.check({"liquidity": 10000})
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["failed_protocols"], ["1"])
        self.assertEqual(result["incomplete_market_fields"]["1"], ["market_cap", "fdv", "volume_24h"])

    def test_zero_volume_is_observed_and_does_not_mean_missing(self):
        result = self.check({"market_cap": 1000, "fdv": 2000, "liquidity": 500, "volume_24h": 0})
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["incomplete_market_fields"], {})

    def test_unknown_invalid_or_zero_valuation_does_not_pass(self):
        for value in (None, True, float("nan"), -1, 0):
            with self.subTest(value=value):
                result = self.check({"market_cap": 1000, "fdv": value, "liquidity": 500, "volume_24h": 1})
                self.assertEqual(result["status"], "incomplete")
                self.assertEqual(result["incomplete_market_fields"], {"1": ["fdv"]})
