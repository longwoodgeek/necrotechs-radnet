"""Truthful local-only startup diagnostics; no network or keys are probed."""
from pathlib import Path
import sqlite3
from contextlib import closing
from .version import VERSION

BANNER = """=========================================
       N E C R O T E C H S
             R A D N E T
========================================="""

def render_boot(db_path: str) -> str:
    path = Path(db_path)
    if path.exists():
        try:
            with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                ok = db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
                has_events = db.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='events'").fetchone()
                if not ok:
                    journal = "[FAIL] SQLite integrity check failed"
                elif not has_events:
                    journal = "[FAIL] SQLite file is not a RadNet journal (no events table)"
                else:
                    journal = "[ OK ] Existing SQLite journal readable"
        except (sqlite3.Error, OSError):
            journal = "[FAIL] Existing SQLite journal unavailable"
    else:
        journal = "[ -- ] No local journal yet (created on first post)"
    return "\n".join([
        BANNER,
        f"RADNET SYSTEM INITIALIZATION v{VERSION}",
        "[ OK ] Python runtime",
        journal,
        "[ -- ] Cryptographic identity not implemented",
        "[ -- ] Federation transport not implemented",
        "[ -- ] AXIS connector: offline bridge bundle only (no live link)",
        "",
        "NODE MODE       : LOCAL DEVELOPMENT",
        "SECURITY STATUS : EXPERIMENTAL / NOT SECURE",
        "MESSAGE NETWORK : NOT CONNECTED",
        "",
        "> WELCOME TO RADNET_",
        "> THE NETWORK REMEMBERS.",
    ])
