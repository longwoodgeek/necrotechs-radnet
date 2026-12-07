"""Read-only SQLite connections; opt-in budgets for unauthenticated readers.

The progress callback bounds SQLite VM work cooperatively. It cannot preempt
Python parsing/hashing, SQLite native functions, filesystem I/O or OS stalls.
"""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from time import monotonic

QUERY_SECONDS = 2.0
LOCK_SECONDS = 0.250
PROGRESS_STEPS = 1000
MAX_VM_STEPS = 2_000_000


@contextmanager
def read_connection(path, *, remote=False):
    """Always close; remote budgets span all statements and cursor fetching.

Local callers retain sqlite3's default five-second busy timeout and no progress
handler. No persistent PRAGMAs, migrations, journal-mode changes or writes.
"""
    started = monotonic() if remote else None
    db = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True,
                         timeout=LOCK_SECONDS if remote else 5.0)
    steps = 0

    def exhausted():
        nonlocal steps
        steps += PROGRESS_STEPS
        return steps >= MAX_VM_STEPS or monotonic() - started >= QUERY_SECONDS

    try:
        if remote:
            db.set_progress_handler(exhausted, PROGRESS_STEPS)
        yield db
        # Short statements may never invoke a progress callback. Do not return
        # successful results after the connection's elapsed budget was exceeded.
        if remote and monotonic() - started >= QUERY_SECONDS:
            raise sqlite3.OperationalError('Remote journal read budget exceeded')
    finally:
        db.close()
