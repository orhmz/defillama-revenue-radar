"""Single-writer redo journal for multi-file preview checkpoints (POSIX)."""
import fcntl
import json
import os
from contextlib import contextmanager
from .holders_ledger import save

JOURNAL = "holders-transaction.json"
ALLOWED = {"holders-current.json", "holders-previous.json", "holders-preview.json",
           "holders-report.json", "holders-gap-review.json", "holders-gap-history.json"}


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
    records = json.loads(journal.read_text())
    if not isinstance(records, dict) or not records or not set(records) <= ALLOWED:
        raise ValueError("Invalid checkpoint transaction")
    for name, record in records.items():
        save(directory / name, record)
    sync_directory(directory)
    journal.unlink()
    sync_directory(directory)


def commit(directory, records):
    if not records or not set(records) <= ALLOWED:
        raise ValueError("Invalid checkpoint transaction")
    save(directory / JOURNAL, records)
    sync_directory(directory)
    recover(directory)


@contextmanager
def locked(directory):
    # The lock file must not be unlinked: waiters share the same inode.
    with (directory / ".holders.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        recover(directory)
        yield
