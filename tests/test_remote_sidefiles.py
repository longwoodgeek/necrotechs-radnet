"""Remote side-file boundaries and local preservation."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from radnet.sidefile import read_bounded
from radnet.station import initialize, load, StationError, REMOTE_IDENTITY_BYTES
from radnet.capabilities import read_evidence, CapabilityError, REMOTE_EVIDENCE_BYTES, REMOTE_RECORD_BYTES
from radnet.terminal import page, SessionPolicy
from radnet.capability_screen import evidence_listing
from radnet.interactive_doorbell import registry_body


class SideFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.identity = self.root / "radnet-station.json"
        self.evidence = self.root / "radnet-capability-evidence.jsonl"
        self.db = self.root / "absent.sqlite3"

    def test_exact_byte_boundary(self):
        self.identity.write_bytes(b"x" * 8)
        try:
            result = read_bounded(self.identity, 8)
        except ValueError as exc:
            self.fail(f"Valid exact-limit file was rejected: {exc}")
        self.assertEqual(result, b"x" * 8)
        with self.assertRaises(ValueError):
            read_bounded(self.identity, 7)

    def test_nonregular_file(self):
        with self.assertRaises(ValueError):
            read_bounded(self.root, 8)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO unavailable")
    def test_fifo_rejected_without_waiting_for_writer(self):
        os.mkfifo(self.identity)
        with self.assertRaises(ValueError):
            read_bounded(self.identity, 8)

    def test_identity_limit_preserves_local_read_and_bytes(self):
        expected = initialize(self.identity, "Test")
        raw = self.identity.read_bytes() + b" " * REMOTE_IDENTITY_BYTES
        self.identity.write_bytes(raw)
        self.assertEqual(load(self.identity), expected)
        with self.assertRaises(StationError):
            load(self.identity, remote=True)
        self.assertIn("INVALID / UNREADABLE", page("2", self.db, remote_read=True))
        self.assertIn("INVALID / UNREADABLE", page("2", self.db, SessionPolicy(remote=True)))
        self.assertEqual(self.identity.read_bytes(), raw)
        self.assertFalse(self.db.exists())

    def test_normal_and_missing_identity(self):
        self.assertIsNone(load(self.identity, remote=True))
        expected = initialize(self.identity, "Test")
        self.assertEqual(load(self.identity, remote=True), expected)

    def test_oversized_evidence_routes_fail_closed(self):
        raw = b" " * (REMOTE_EVIDENCE_BYTES + 1)
        self.evidence.write_bytes(raw)
        for result in (page("7", self.db, remote_read=True),
                       page("7", self.db, SessionPolicy(remote=True)),
                       registry_body(self.db, 36),
                       evidence_listing(self.db, remote=True)):
            self.assertIn("unreadable", result.replace("\n", " "))
        self.assertEqual(self.evidence.read_bytes(), raw)

    def test_oversized_record_preserves_local_read(self):
        record = {"schema": 1, "capability_id": "test", "result": "pass",
                  "detail": "x" * REMOTE_RECORD_BYTES}
        raw = json.dumps(record).encode() + b"\n"
        self.evidence.write_bytes(raw)
        self.assertEqual(read_evidence(self.evidence), [record])
        with self.assertRaises(CapabilityError):
            read_evidence(self.evidence, remote=True)
        self.assertEqual(self.evidence.read_bytes(), raw)

    def test_record_limit_rejects_entire_result(self):
        record = {"schema": 1, "capability_id": "test", "result": "pass"}
        raw = (json.dumps(record) + "\n").encode() * 3
        self.evidence.write_bytes(raw)
        with patch("radnet.capabilities.REMOTE_RECORDS", 2):
            with self.assertRaises(CapabilityError):
                read_evidence(self.evidence, remote=True)
        self.assertEqual(len(read_evidence(self.evidence)), 3)

    def test_malformed_last_record_no_partial_result(self):
        self.evidence.write_bytes(b'{"schema":1,"capability_id":"test","result":"pass"}\n{\n')
        with self.assertRaises(CapabilityError):
            read_evidence(self.evidence, remote=True)

    def test_empty_and_valid_evidence(self):
        self.assertEqual(read_evidence(self.evidence, remote=True), [])
        self.evidence.write_bytes(b"")
        self.assertEqual(read_evidence(self.evidence, remote=True), [])
        record = {"schema": 1, "capability_id": "test", "result": "pass"}
        self.evidence.write_text(json.dumps(record) + "\n", encoding="utf-8")
        self.assertEqual(read_evidence(self.evidence, remote=True), [record])

    def test_invalid_result_cannot_crash_dashboard(self):
        self.evidence.write_text('{"schema":1,"capability_id":"archive.local"}\n', encoding="utf-8")
        self.assertIn("unreadable", page("7", self.db, remote_read=True))
