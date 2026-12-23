"""Preview-only holders revenue comparison. Never publishes alerts."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from math import isfinite

def number(x):
    return type(x) in (int, float) and isfinite(x) and x >= 0

def feed(doc, now, fresh=True):
    if doc.get("status") != "source_validated" or doc.get("alerts_enabled") is not False or doc.get("candidate_scan_performed") is not False:
        raise ValueError("Unvalidated snapshot")
    f = doc["feeds"]["holders_global"]
    if f["source"] != "https://api.llama.fi/overview/fees?dataType=dailyHoldersRevenue":
        raise ValueError("Wrong metric")
    stamp = datetime.fromisoformat(f["fetched_at_utc"])
    if fresh and (not timedelta(0) <= now-stamp <= timedelta(hours=12) or f["last_completed_utc_day"] != (now.date()-timedelta(days=1)).isoformat()):
        raise ValueError("Stale snapshot")
    rows = {str(r["id"]): r for r in f["protocols"]}
    if len(rows) != len(f["protocols"]) or len(rows) != f["coverage"]["product_protocols"]:
        raise ValueError("Invalid coverage")
    return f, rows

def scan(current, previous, now):
    f, rows = feed(current, now)
    p, old = feed(previous, now, False)
    day = f["last_completed_utc_day"]
    if datetime.fromisoformat(p["fetched_at_utc"]) >= datetime.fromisoformat(f["fetched_at_utc"]) or p["last_completed_utc_day"] > day:
        raise ValueError("Invalid baseline order")
    candidates = []
    observations = {}
    for ident, row in rows.items():
        prior = old.get(ident)
        series = row["daily_completed_utc"]
        latest = series.get(day)
        rolling = row["rolling_at_fetch"]
        a, b = row.get("current_7d_usd"), row.get("previous_7d_usd")
        closed_day = datetime.fromisoformat(day).date()
        window_valid = row['complete_14d'] is True and all(number(series.get(
            (closed_day - timedelta(days=offset)).isoformat())) for offset in range(14))
        reasons = []
        if prior is None:
            reasons.append("new_listing_unconfirmed")
        if number(latest) and latest >= 5000:
            reasons.append("daily_threshold")
        if number(a) and number(b) and b > 0 and a-b >= 1000 and a/b >= 1.25:
            reasons.append("weekly_momentum")
        if number(a) and number(b) and b == 0 and a > 0:
            reasons.append("positive_after_zero_window")
        if number(rolling.get("total24h")) and rolling["total24h"] >= 5000:
            reasons.append("rolling_watch")
        if prior is not None and window_valid and number(a) and number(b) and p["last_completed_utc_day"] < day:
            observations[ident] = {"weekly_momentum": "weekly_momentum" in reasons, "positive_after_zero_window": "positive_after_zero_window" in reasons}
        if not reasons:
            continue
        flags = []
        if not window_valid:
            flags.append("incomplete_history")
        if number(a) and a > 0 and number(latest) and latest/a > .7:
            flags.append("concentrated_latest_day")
        if prior is None:
            flags.append("no_prior_coverage")
        if p["last_completed_utc_day"] == day:
            flags.append("same_closed_period")
        candidates.append({"id": ident, "name": row["name"], "chains": row["chains"],
            "day": day, "closed_daily_usd": latest, "rolling": rolling,
            "current_7d_usd": a, "previous_7d_usd": b, "reasons": reasons,
            "flags": flags, "prior_closed_daily_usd": prior["daily_completed_utc"].get(p["last_completed_utc_day"]) if prior else None,
            "tier": "very_strong" if number(latest) and latest >= 40000 else "strong" if number(latest) and latest >= 15000 else "watch",
            "notification_eligible": False})
    return {"mode": "preview", "alerts_enabled": False, "source": f["source"], "day": day,
            "coverage": f["coverage"], "baseline_day": p["last_completed_utc_day"], "candidates": candidates, "observations": observations}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("current", type=Path)
    parser.add_argument("previous", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = scan(json.loads(args.current.read_text()), json.loads(args.previous.read_text()), datetime.now(timezone.utc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n")

if __name__ == "__main__":
    main()
