"""Admission control: no worker creation for rejected connections."""
import socketserver
import unittest
from unittest.mock import Mock, patch

from radnet.telnet import RadnetServer


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.server = RadnetServer(("127.0.0.1", 0), "unused", max_sessions=1,
                                   log=lambda message: None)
        self.addCleanup(self.server.server_close)
        self.peer = ("127.0.0.1", 1234)

    def assert_slot_available(self):
        self.assertTrue(self.server.slots.acquire(blocking=False))
        self.server.slots.release()

    def test_saturated_connection_never_starts_worker(self):
        self.assertTrue(self.server.slots.acquire(blocking=False))
        self.addCleanup(self.server.slots.release)
        sock = Mock()
        with patch.object(socketserver.ThreadingMixIn, "process_request") as spawn, patch.object(self.server, "shutdown_request") as close:
            self.server.process_request(sock, self.peer)
            spawn.assert_not_called()
            sock.setblocking.assert_called_once_with(False)
            sock.send.assert_called_once()
            self.assertIn(b"all lines busy", sock.send.call_args.args[0])
            close.assert_called_once_with(sock)

    def test_failed_busy_send_still_closes_without_worker(self):
        self.assertTrue(self.server.slots.acquire(blocking=False))
        self.addCleanup(self.server.slots.release)
        sock = Mock()
        sock.send.side_effect = BlockingIOError()
        with patch.object(socketserver.ThreadingMixIn, "process_request") as spawn, patch.object(self.server, "shutdown_request") as close:
            self.server.process_request(sock, self.peer)
            spawn.assert_not_called()
            close.assert_called_once_with(sock)

    def test_slot_reserved_before_worker_creation(self):
        sock = Mock()
        def spawn(request, peer):
            self.assertFalse(self.server.slots.acquire(blocking=False))
        with patch.object(socketserver.ThreadingMixIn, "process_request", side_effect=spawn):
            self.server.process_request(sock, self.peer)
        self.server.slots.release()
        self.assert_slot_available()

    def test_worker_start_failure_releases_slot(self):
        with patch.object(socketserver.ThreadingMixIn, "process_request", side_effect=RuntimeError("start failed")):
            with self.assertRaises(RuntimeError):
                self.server.process_request(Mock(), self.peer)
        self.assert_slot_available()

    def test_worker_completion_releases_slot(self):
        self.assertTrue(self.server.slots.acquire(blocking=False))
        with patch.object(socketserver.ThreadingMixIn, "process_request_thread"):
            self.server.process_request_thread(Mock(), self.peer)
        self.assert_slot_available()

    def test_worker_cleanup_failure_releases_slot(self):
        self.assertTrue(self.server.slots.acquire(blocking=False))
        with patch.object(socketserver.ThreadingMixIn, "process_request_thread", side_effect=RuntimeError("cleanup failed")):
            with self.assertRaises(RuntimeError):
                self.server.process_request_thread(Mock(), self.peer)
        self.assert_slot_available()
