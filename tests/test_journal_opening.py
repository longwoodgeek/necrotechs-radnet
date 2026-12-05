"""REC-013 Phase B: preserve existing unrecognized database files."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from radnet.core import EventStore, JournalError
from radnet.boards import Boards, BoardError
from radnet.captains_log import CaptainsLog, LogError


class JournalOpeningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "journal.sqlite3"

    def assert_unchanged(self, operation, error):
        before = self.path.read_bytes()
        filenames = set(self.path.parent.iterdir())
        with self.assertRaises(error):
            operation()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(set(self.path.parent.iterdir()), filenames)

    def test_unrelated_sqlite_is_not_modified(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE inventory (name TEXT)")
            db.execute("INSERT INTO inventory VALUES ('archive')")
            db.commit()
        self.assert_unchanged(lambda: EventStore(self.path), JournalError)
        self.assert_unchanged(lambda: Boards(self.path).create_board("General", "op"), BoardError)
        self.assert_unchanged(lambda: CaptainsLog(self.path).create("op", "title", "body"), LogError)

    def test_existing_empty_file_is_not_initialized(self):
        self.path.touch()
        self.assert_unchanged(lambda: EventStore(self.path), (JournalError, sqlite3.Error))

    def test_unrecognized_events_schema_is_not_modified(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE events (id TEXT PRIMARY KEY, envelope TEXT NOT NULL, received_seq INTEGER NOT NULL)")
            db.commit()
        self.assert_unchanged(lambda: EventStore(self.path), JournalError)
        self.assert_unchanged(lambda: EventStore(self.path, readonly=True), JournalError)

    def test_non_sqlite_file_preserved(self):
        self.path.write_bytes(b"preservation master")
        self.assert_unchanged(lambda: EventStore(self.path), (JournalError, sqlite3.Error))

    def test_missing_journal_can_be_initialized(self):
        with closing(EventStore(self.path)) as store:
            eid = store.append("message.create", "op", "original")
        with closing(EventStore(self.path, readonly=True)) as store:
            self.assertEqual(store.get(eid)["body"], "original")
            self.assertEqual(store.verify(), [])

    def test_existing_legacy_delete_mode_is_preserved(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE events (id TEXT PRIMARY KEY, envelope TEXT NOT NULL, received_seq INTEGER NOT NULL UNIQUE)")
            db.commit()
        with closing(EventStore(self.path)) as store:
            self.assertEqual(store.db.execute("PRAGMA journal_mode").fetchone()[0], "delete")
            store.append("message.create", "op", "legacy")
            self.assertEqual(store.verify(), [])
