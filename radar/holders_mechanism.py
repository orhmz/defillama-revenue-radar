"""Conservative classification of reviewed evidence, not an on-chain verifier."""
KINDS={"buyback","buyback_burn","fee_burn","direct_distribution","staking_revenue"}
def assess_mechanism(record):
    kind=record.get("kind")
    eligible=kind in KINDS and record.get("funding")=="real_revenue"
    documented=eligible and bool(record.get("official_source")) and record.get("identity_verified") is True
    executed=documented and bool(record.get("execution_reference")) and record.get("execution_independently_reviewed") is True
    return {"kind":kind,"status":"reviewed_execution" if executed else "documented_unconfirmed" if documented else "unverified",
            "mechanism_factor":(1 if record.get("automatic") is True else .8) if executed else .4 if documented else None,
            "notification_eligible":False}
