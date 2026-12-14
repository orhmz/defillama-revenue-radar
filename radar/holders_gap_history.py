"""Retain retrospective gap reviews without marking candidates as delivered."""
import hashlib
import json
from copy import deepcopy
from datetime import date


FILENAME = "holders-gap-history.json"


def review_id(review):
    raw = json.dumps(review, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def validate_review(review):
    if (not isinstance(review, dict)
            or review.get("mode") != "retrospective_revised_history"
            or review.get("alerts_enabled") is not False
            or not isinstance(review.get("days"), list)
            or not isinstance(review.get("events"), list)
            or any(not isinstance(e, dict) or e.get("notification_eligible") is not False
                   for e in review["events"])):
        raise ValueError("Invalid retrospective gap review")


def validate_recovery(recovery):
    # Legacy review files do not carry their original recovery metadata.
    if recovery is None:
        return
    if (not isinstance(recovery, dict)
            or recovery.get("mode") != "gap_rebaseline"
            or recovery.get("alerts_enabled") is not False
            or recovery.get("preview_events") != []
            or type(recovery.get("missing_days")) is not int):
        raise ValueError("Invalid gap recovery metadata")
    try:
        start = date.fromisoformat(recovery["from_day"])
        end = date.fromisoformat(recovery["to_day"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Invalid gap recovery dates") from exc
    if recovery["missing_days"] < 1 or (end - start).days - 1 != recovery["missing_days"]:
        raise ValueError("Invalid gap recovery range")


def updated_history(directory, review=None, recovery=None):
    """Return a changed archive, or None. The caller commits it with the checkpoint."""
    path = directory / FILENAME
    history = json.loads(path.read_text()) if path.exists() else {
        "version": 1, "alerts_enabled": False, "reviews": {}}
    if (not isinstance(history, dict) or type(history.get("version")) is not int
            or history["version"] != 1 or history.get("alerts_enabled") is not False
            or not isinstance(history.get("reviews"), dict)):
        raise ValueError("Invalid gap history archive")
    for ident, entry in history["reviews"].items():
        if not isinstance(entry, dict) or set(entry) != {"review", "recovery"}:
            raise ValueError("Invalid gap history entry")
        validate_review(entry["review"])
        validate_recovery(entry["recovery"])
        if ident != review_id(entry["review"]):
            raise ValueError("Gap review integrity mismatch")

    changed = False

    def append(value, metadata):
        nonlocal changed
        validate_review(value)
        validate_recovery(metadata)
        ident = review_id(value)
        if ident in history["reviews"]:
            if history["reviews"][ident]["review"] != value:
                raise ValueError("Conflicting gap review")
            return
        history["reviews"][ident] = {"review": deepcopy(value), "recovery": deepcopy(metadata)}
        changed = True

    legacy = directory / "holders-gap-review.json"
    if legacy.exists():
        append(json.loads(legacy.read_text()), None)
    if review is not None:
        append(review, recovery)
    return history if changed else None
