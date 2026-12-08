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
MAX_REMOTE_ROW_BYTES = 256 * 1024
MAX_REMOTE_RESULT_BYTES = 8 * 1024 * 1024
MAX_REMOTE_ROWS = 4096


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
    rows = 0
    result_bytes = 0

    def bounded_row(cursor, row):
        nonlocal rows, result_bytes
        size = sum(len(value.encode('utf-8')) if isinstance(value, str)
                   else len(value) if isinstance(value, bytes) else 8 for value in row)
        rows += 1
        result_bytes += size
        if (size > MAX_REMOTE_ROW_BYTES or rows > MAX_REMOTE_ROWS
                or result_bytes > MAX_REMOTE_RESULT_BYTES):
            raise sqlite3.OperationalError('Remote journal materialization budget exceeded')
        return row

    def exhausted():
        nonlocal steps
        steps += PROGRESS_STEPS
        return steps >= MAX_VM_STEPS or monotonic() - started >= QUERY_SECONDS

    try:
        if remote:
            # SQLite rejects oversized values/encoded rows before Python decoding.
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_REMOTE_ROW_BYTES)
            db.row_factory = bounded_row
            db.set_progress_handler(exhausted, PROGRESS_STEPS)
        yield db
        # Short statements may never invoke a progress callback. Do not return
        # successful results after the connection's elapsed budget was exceeded.
        if remote and monotonic() - started >= QUERY_SECONDS:
            raise sqlite3.OperationalError('Remote journal read budget exceeded')
    finally:
        db.close()
