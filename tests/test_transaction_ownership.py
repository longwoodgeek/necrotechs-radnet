"""REC-038: transaction ownership and durable caller writes."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing

from radnet.core import EventStore
from radnet.boards import Boards
from radnet.captains_log import CaptainsLog


class TransactionOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "journal.sqlite3"
        self.store = EventStore(self.path)
        self.addCleanup(self.store.close)

    def count(self):
        with closing(sqlite3.connect(self.path)) as reader:
            return reader.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def test_standalone_append_commits(self):
        self.store.append("message.create", "operator", "standalone")
        self.assertFalse(self.store.db.in_transaction)
        self.assertEqual(self.count(), 1)

    def test_caller_can_rollback_multiple_appends(self):
        self.store.db.execute("BEGIN IMMEDIATE")
        self.store.append("message.create", "operator", "first")
        self.store.append("message.create", "operator", "second")
        self.assertTrue(self.store.db.in_transaction)
        self.assertEqual(self.count(), 0)
        self.store.db.rollback()
        self.assertEqual(self.count(), 0)

    def test_caller_can_commit_multiple_appends(self):
        self.store.db.execute("BEGIN IMMEDIATE")
        first = self.store.append("message.create", "operator", "first")
        second = self.store.append("message.create", "operator", "second")
        self.store.db.commit()
        self.assertEqual(self.count(), 2)
        self.assertEqual(self.store.get(first)["local_seq"], 1)
        self.assertEqual(self.store.get(second)["local_seq"], 2)
        self.assertEqual(self.store.verify(), [])

    def test_failed_append_does_not_rollback_caller(self):
        self.store.db.execute("BEGIN IMMEDIATE")
        self.store.append("message.create", "operator", "first")
        with self.assertRaises(UnicodeError):
            self.store.append("message.create", "operator", "\ud800")
        self.assertTrue(self.store.db.in_transaction)
        self.store.db.commit()
        self.assertEqual(self.count(), 1)

    def test_failed_standalone_append_rolls_back(self):
        with self.assertRaises(UnicodeError):
            self.store.append("message.create", "operator", "\ud800")
        self.assertFalse(self.store.db.in_transaction)
        self.assertEqual(self.count(), 0)

    def test_invalid_parent_is_value_error(self):
        with self.assertRaises(ValueError):
            self.store.append("message.create", "operator", "body", [[]])

    def test_board_and_log_callers_commit(self):
        boards = Boards(self.path)
        board = boards.create_board("General", "operator")
        post = boards.post(board, "operator", "Title", "Body")
        log = CaptainsLog(self.path)
        root = log.create("operator", "Original", "Body")
        revision = log.correct(root, root, "operator", "Corrected", "Body", "Reason")
        self.assertEqual(self.count(), 4)
        self.assertEqual(boards.messages(board)[0]["id"], post)
        self.assertEqual(log.history(root)[-1]["id"], revision)
        self.assertEqual(self.store.verify(), [])
