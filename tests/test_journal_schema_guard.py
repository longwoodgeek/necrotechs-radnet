"""REC-013: recheck schema at append and report unknown schema honestly."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from radnet.core import EventStore, JournalError
from radnet.terminal import station_status


class JournalSchemaGuardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.sqlite3"

    def test_schema_change_after_open_blocks_append(self):
        with closing(EventStore(self.path)) as store:
            eid = store.append("message.create", "op", "original")
            store.db.execute("ALTER TABLE events ADD COLUMN extra TEXT")
            store.db.commit()
            before = store.db.execute("SELECT * FROM events").fetchall()
            with self.assertRaises(JournalError):
                store.append("message.create", "op", "new")
            self.assertFalse(store.db.in_transaction)
            self.assertEqual(store.db.execute("SELECT * FROM events").fetchall(), before)
            self.assertEqual(store.get(eid)["body"], "original")

    def test_unknown_trigger_blocks_append_and_open(self):
        with closing(EventStore(self.path)) as store:
            eid = store.append("message.create", "op", "original")
            store.db.execute("CREATE TRIGGER unsafe AFTER INSERT ON events BEGIN DELETE FROM events WHERE id != NEW.id; END")
            store.db.commit()
            with self.assertRaises(JournalError):
                store.append("message.create", "op", "new")
            self.assertEqual(store.get(eid)["body"], "original")
            self.assertEqual(store.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 1)
        before = self.path.read_bytes()
        with self.assertRaises(JournalError):
            EventStore(self.path)
        self.assertEqual(self.path.read_bytes(), before)

    def test_status_does_not_pass_unrecognized_empty_schema(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE events (id TEXT, envelope TEXT, received_seq INTEGER)")
            db.commit()
        before = self.path.read_bytes()
        status = station_status(self.path)
        self.assertIn("schema unrecognized", status)
        self.assertNotIn("checks passed", status)
        self.assertEqual(self.path.read_bytes(), before)

    def test_caller_transaction_retained_on_schema_failure(self):
        with closing(EventStore(self.path)) as store:
            store.db.execute("BEGIN IMMEDIATE")
            store.db.execute("ALTER TABLE events ADD COLUMN extra TEXT")
            with self.assertRaises(JournalError):
                store.append("message.create", "op", "new")
            self.assertTrue(store.db.in_transaction)
            store.db.rollback()
            self.assertEqual(store.verify(), [])
