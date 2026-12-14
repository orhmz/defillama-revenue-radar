"""Offline recovery tests; these do not establish real missed notifications."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from radar.holders_advance import advance
from radar.holders_gap_history import FILENAME
from radar import holders_transaction as tx
from radar.holders_ledger import event_key
from test_holders_preview import doc, row


def snapshot(day):
    fetched = date.fromisoformat(day) + timedelta(days=1)
    result = doc(fetched.isoformat() + "T10:00:00+00:00", day, [row()])
    feed = result["feeds"]["holders_global"]
    feed["coverage"]["daily_window_start"] = "2026-11-01"
    feed["protocols"][0]["daily_completed_utc"] = {
        f"2026-11-{i:02d}": 10000 if i >= 27 else 0 for i in range(1, 31)}
    return result, datetime.combine(fetched, datetime.min.time(), timezone.utc) + timedelta(hours=12)


class GapHistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.current = self.directory / "holders-current.json"
        self.ledger = self.directory / "holders-preview.json"
        self.current.write_text(json.dumps(snapshot("2026-11-25")[0]))
        key = event_key("123", "weekly_momentum", "2026-11-25")
        self.original_events = {key: {"event_id": key, "protocol_id": "123", "kind": "weekly_momentum",
                                      "first_period": "2026-11-25", "status": "preview_unverified",
                                      "notification_eligible": False}}
        self.ledger.write_text(json.dumps({"version": 1, "last_day": "2026-11-25",
                                          "events": self.original_events, "quiet": {}}))

    def run_day(self, day):
        incoming, now = snapshot(day)
        return advance(incoming, self.directory, now)

    def read_history(self):
        return json.loads((self.directory / FILENAME).read_text())

    def assert_preserved(self):
        self.assertEqual(json.loads(self.ledger.read_text())["events"], self.original_events)
        history = self.read_history()
        self.assertFalse(history["alerts_enabled"])
        self.assertTrue(all(not entry["review"]["alerts_enabled"]
                            for entry in history["reviews"].values()))

    def test_two_gaps_retain_both_reviews_and_never_import_candidates(self):
        self.assertEqual(self.run_day("2026-11-27"), "gap_rebaseline")
        first = self.read_history()["reviews"]
        self.assertTrue(any(e["review"]["events"] for e in first.values()))
        self.assertEqual(self.run_day("2026-11-30"), "gap_rebaseline")
        history = self.read_history()["reviews"]
        self.assertEqual(len(history), 2)
        for ident, entry in first.items():
            self.assertEqual(history[ident], entry)
        self.assertEqual({e["recovery"]["missing_days"] for e in history.values()}, {1, 2})
        self.assert_preserved()

    def test_restart_and_same_day_do_not_duplicate_or_rewrite_archive(self):
        self.run_day("2026-11-27")
        before = (self.directory / FILENAME).read_bytes()
        ledger = self.ledger.read_bytes()
        for _ in range(2):
            self.assertEqual(self.run_day("2026-11-27"), "same_period_preserved")
        self.assertEqual((self.directory / FILENAME).read_bytes(), before)
        self.assertEqual(self.ledger.read_bytes(), ledger)

    def test_existing_review_is_migrated_on_same_day_without_invented_metadata(self):
        self.run_day("2026-11-27")
        original = json.loads((self.directory / "holders-gap-review.json").read_text())
        (self.directory / FILENAME).unlink()  # A checkpoint predating archive support.
        ledger = self.ledger.read_bytes()
        self.assertEqual(self.run_day("2026-11-27"), "same_period_preserved")
        entry, = self.read_history()["reviews"].values()
        self.assertEqual(entry["review"], original)
        self.assertIsNone(entry["recovery"])
        self.assertEqual(self.ledger.read_bytes(), ledger)

    def test_existing_legacy_review_is_preserved_when_next_gap_replaces_latest_file(self):
        self.run_day("2026-11-27")
        original = json.loads((self.directory / "holders-gap-review.json").read_text())
        (self.directory / FILENAME).unlink()
        self.run_day("2026-11-30")
        entries = list(self.read_history()["reviews"].values())
        self.assertEqual(len(entries), 2)
        legacy, = [e for e in entries if e["recovery"] is None]
        self.assertEqual(legacy["review"], original)
        self.assert_preserved()

    def test_corrupt_history_blocks_checkpoint_instead_of_resetting_archive(self):
        self.run_day("2026-11-27")
        history = self.read_history()
        entry = next(iter(history["reviews"].values()))
        entry["review"]["warning"] = "tampered"
        (self.directory / FILENAME).write_text(json.dumps(history))
        before = {p.name: p.read_bytes() for p in self.directory.glob("*.json")}
        with self.assertRaisesRegex(ValueError, "integrity"):
            self.run_day("2026-11-30")
        self.assertEqual({p.name: p.read_bytes() for p in self.directory.glob("*.json")}, before)

    def test_unsafe_or_malformed_legacy_review_blocks_migration(self):
        for value in ([], {"mode": "retrospective_revised_history", "alerts_enabled": True,
                           "days": [], "events": []},
                      {"mode": "retrospective_revised_history", "alerts_enabled": False,
                       "days": [], "events": [{"notification_eligible": True}]}):
            with self.subTest(value=value):
                (self.directory / "holders-gap-review.json").write_text(json.dumps(value))
                before = self.ledger.read_bytes()
                with self.assertRaisesRegex(ValueError, "gap review"):
                    self.run_day("2026-11-27")
                self.assertEqual(self.ledger.read_bytes(), before)
                self.assertFalse((self.directory / FILENAME).exists())

    def test_gap_archive_recovers_at_every_transaction_write_boundary(self):
        self.run_day("2026-11-27")
        baseline = {p.name: p.read_bytes() for p in self.directory.glob("*.json")}
        original_save = tx.save
        # Redo journal plus six files, including the archive and latest gap review.
        for fail_at in range(1, 8):
            with self.subTest(fail_at=fail_at), tempfile.TemporaryDirectory() as temp:
                directory = Path(temp)
                for name, raw in baseline.items():
                    (directory / name).write_bytes(raw)
                calls = []

                def fail(path, value):
                    calls.append(path)
                    if len(calls) == fail_at:
                        raise OSError("simulated power loss")
                    original_save(path, value)

                incoming, now = snapshot("2026-11-30")
                with patch.object(tx, "save", side_effect=fail):
                    with self.assertRaises(OSError):
                        advance(incoming, directory, now)
                advance(incoming, directory, now)
                history = json.loads((directory / FILENAME).read_text())
                self.assertEqual(len(history["reviews"]), 2)
                self.assertEqual(json.loads((directory / "holders-preview.json").read_text())["events"],
                                 self.original_events)
                self.assertFalse((directory / tx.JOURNAL).exists())
