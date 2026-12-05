"""REC-013: log semantics protect the entire shared journal."""
import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from radnet.core import EventStore, JournalDegraded, canonical, event_id
from radnet.captains_log import CaptainsLog, LogError
from radnet.boards import Boards, BoardError
from radnet.terminal import station_status


class LogChainIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "journal.sqlite3"
        self.log = CaptainsLog(self.path)
        self.root = self.log.create("op", "Original", "body")

    def inject(self, kind, payload, parents):
        with closing(EventStore(self.path)) as store:
            seq = store.db.execute(
                "SELECT MAX(received_seq)+1 FROM events").fetchone()[0]
            envelope = {"schema": 1, "kind": kind, "author": "op",
                        "body": json.dumps(payload), "parents": parents,
                        "local_seq": seq}
            eid = event_id(envelope)
            store.db.execute("INSERT INTO events VALUES (?, ?, ?)",
                             (eid, canonical(envelope), seq))
            store.db.commit()
            return eid

    def assert_degraded(self, eid):
        with closing(EventStore(self.path)) as store:
            before = store.db.execute("SELECT * FROM events ORDER BY received_seq").fetchall()
            self.assertIn(eid, store.verify())
            with self.assertRaises(JournalDegraded):
                store.append("message.create", "op", "refused")
            with self.assertRaisesRegex(BoardError, "Journal degraded"):
                Boards(self.path).create_board("General", "op")
            with self.assertRaises(LogError):
                self.log.browse()
            self.assertEqual(store.db.execute(
                "SELECT * FROM events ORDER BY received_seq").fetchall(), before)
        self.assertIn("Journal degraded", station_status(self.path))

    def test_hash_valid_malformed_original_blocks_all_writes(self):
        payload = dict(self.log.history(self.root)[0]["data"], reason="invalid")
        self.assert_degraded(self.inject("log.create", payload, []))

    def test_orphan_correction_blocks_all_writes(self):
        payload = dict(self.log.history(self.root)[0]["data"],
                       entry_id="a"*64, previous="b"*64, reason="orphan")
        self.assert_degraded(self.inject("log.correct", payload, ["b"*64]))

    def test_conflicting_successor_blocks_all_writes(self):
        revision = self.log.correct(self.root, self.root, "op", "Revision", "body", "reason")
        payload = dict(self.log.history(self.root)[1]["data"], title="Fork")
        self.assert_degraded(self.inject("log.correct", payload, [self.root]))
        with closing(EventStore(self.path)) as store:
            self.assertIsNotNone(store.get(revision))

    def test_invalid_new_log_event_rejected_before_insert(self):
        with closing(EventStore(self.path)) as store:
            with self.assertRaises(ValueError):
                store.append("log.create", "op", "{}")
            self.assertEqual(len(store.list()), 1)
            self.assertFalse(store.db.in_transaction)

    def test_valid_multirevision_chain_allows_other_writes(self):
        original = self.log.history(self.root)[0]
        first = self.log.correct(self.root, self.root, "op", "First", "body", "reason")
        second = self.log.correct(self.root, first, "op", "Second", "body", "reason")
        board = Boards(self.path).create_board("General", "op")
        self.assertTrue(board)
        with closing(EventStore(self.path)) as store:
            self.assertEqual(store.verify(), [])
        history = self.log.history(self.root)
        self.assertEqual(history[0], original)
        self.assertEqual([r["id"] for r in history], [self.root, first, second])
