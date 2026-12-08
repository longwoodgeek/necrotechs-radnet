"""REC-013: refuse writes to damaged journals without destroying evidence."""
import json
import tempfile
import unittest
from pathlib import Path
from radnet.core import EventStore, JournalDegraded, canonical, event_id
from radnet.boards import Boards, BoardError
from radnet.terminal import station_status


class JournalProtectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "journal.sqlite3"
        self.store = EventStore(self.path)
        self.addCleanup(self.store.close)

    def rows(self):
        return self.store.db.execute(
            "SELECT * FROM events ORDER BY received_seq").fetchall()

    def test_hash_damage_blocks_append_and_preserves_rows(self):
        eid = self.store.append("message.create", "op", "original")
        self.store.db.execute("UPDATE events SET envelope=? WHERE id=?", ("{}", eid))
        self.store.db.commit()
        before = self.rows()
        with self.assertRaises(JournalDegraded):
            self.store.append("message.create", "op", "new")
        self.assertEqual(self.rows(), before)
        self.assertFalse(self.store.db.in_transaction)
        self.assertIn("Journal degraded", station_status(self.path))

    def test_matching_hash_does_not_excuse_invalid_schema(self):
        event = {"schema": True, "kind": "message.create", "author": "op",
                 "body": "body", "parents": [], "local_seq": 1}
        eid = event_id(event)
        self.store.db.execute("INSERT INTO events VALUES (?, ?, ?)",
                              (eid, canonical(event), 1))
        self.store.db.commit()
        self.assertEqual(self.store.verify(), [eid])
        with self.assertRaisesRegex(BoardError, "Journal degraded"):
            Boards(self.path).create_board("General", "op")
        self.assertEqual(len(self.rows()), 1)

    def test_reject_new_malformed_board_record(self):
        with self.assertRaises(ValueError):
            self.store.append("board.create", "op", json.dumps([]))
        self.assertEqual(self.rows(), [])
        self.assertFalse(self.store.db.in_transaction)

    def test_sequence_mismatch_detected(self):
        eid = self.store.append("message.create", "op", "original")
        self.store.db.execute("UPDATE events SET received_seq=2 WHERE id=?", (eid,))
        self.store.db.commit()
        self.assertEqual(self.store.verify(), [eid])
