"""Single-writer redo journal for multi-file preview checkpoints (POSIX)."""
import fcntl
import json
import os
import hashlib
from contextlib import contextmanager
from .holders_ledger import save

JOURNAL = "holders-transaction.json"
ALLOWED = {"holders-current.json", "holders-previous.json", "holders-preview.json",
           "holders-report.json", "holders-gap-review.json", "holders-gap-history.json",
           "holders-research.json", "holders-research-cache.json", "holders-research-registry.json",
           "holders-health.json", "holders-run-history.json", "holders-gap-provenance.json",
           "holders-mechanism-watch.json", "holders-ci-health.json"}


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def recover(directory):
    journal = directory / JOURNAL
    if not journal.exists():
        return
    payload = json.loads(journal.read_text())
    if isinstance(payload, dict) and 'records' in payload:
        records = payload['records']
        if payload.get('version') != 2 or payload.get('sha256') != checksum(records):
            raise ValueError('Checkpoint transaction checksum mismatch')
    else:
        # Read old in-flight journals so upgrading never discards a valid redo.
        records = payload
    if not isinstance(records, dict) or not records or not set(records) <= ALLOWED:
        raise ValueError("Invalid checkpoint transaction")
    validate_records(records)
    for name, record in records.items():
        save(directory / name, record)
    sync_directory(directory)
    journal.unlink()
    sync_directory(directory)


def checksum(records):
    return hashlib.sha256(json.dumps(records, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def validate_records(records):
    # Validate every critical record before the FIRST write, including legacy
    # journals. A checksum alone cannot make a semantically invalid ledger safe.
    if 'holders-preview.json' in records:
        from .holders_ledger import validate_state
        validate_state(records['holders-preview.json'])
    if 'holders-research.json' in records:
        from .holders_research import validate_archive
        validate_archive(records['holders-research.json'])


def commit(directory, records):
    if not records or not set(records) <= ALLOWED:
        raise ValueError("Invalid checkpoint transaction")
    validate_records(records)
    save(directory / JOURNAL, {'version': 2, 'records': records, 'sha256': checksum(records)})
    sync_directory(directory)
    recover(directory)


@contextmanager
def locked(directory):
    # The lock file must not be unlinked: waiters share the same inode.
    with (directory / ".holders.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        recover(directory)
        yield
