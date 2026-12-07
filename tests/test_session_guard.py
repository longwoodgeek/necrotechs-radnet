"""Deterministic socket deadline and Doorbell boundary regressions."""
import socket
import unittest
from unittest.mock import Mock, patch

from radnet.session_guard import SessionGuard
from radnet.doorbell import handle_client, MAX_RESPONSE


class SessionGuardTests(unittest.TestCase):
    def test_traffic_does_not_extend_deadline(self):
        now = [0.0]
        guard = SessionGuard(15, 30, clock=lambda: now[0])
        sock = Mock()
        for stamp, expected in ((0, 15), (14, 15), (28, 2)):
            now[0] = stamp
            guard.recv(sock, 1)
            sock.settimeout.assert_called_with(expected)
        now[0] = 30
        with self.assertRaises(TimeoutError):
            guard.recv(sock, 1)
        self.assertEqual(sock.recv.call_count, 3)

    def test_send_uses_remaining_budget(self):
        now = [0.0]
        guard = SessionGuard(15, 30, clock=lambda: now[0])
        now[0] = 29
        sock = Mock()
        guard.sendall(sock, b"reply")
        sock.settimeout.assert_called_with(1)
        sock.sendall.assert_called_once_with(b"reply")

    def test_invalid_limits(self):
        for value in (0, -1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                SessionGuard(value, 30)
            with self.assertRaises(ValueError):
                SessionGuard(15, value)


class DoorbellBoundaryTests(unittest.TestCase):
    def test_incomplete_selection_is_not_dispatched(self):
        sock = Mock()
        sock.recv.side_effect = [b"2", b""]
        with patch("radnet.doorbell.page") as page:
            handle_client(sock, "unused")
            page.assert_not_called()

    def test_invalid_utf8_is_not_dispatched(self):
        sock = Mock()
        sock.recv.side_effect = [b"\xff", b"\n"]
        with patch("radnet.doorbell.page") as page:
            handle_client(sock, "unused")
            page.assert_not_called()

    def test_response_byte_limit_and_utf8(self):
        sock = Mock()
        sock.recv.side_effect = [b"2", b"\n"]
        with patch("radnet.doorbell.page", return_value="é" * MAX_RESPONSE):
            handle_client(sock, "unused")
        reply = sock.sendall.call_args.args[0]
        self.assertLessEqual(len(reply), MAX_RESPONSE)
        self.assertTrue(reply.decode("utf-8").endswith("\n"))

    def test_greeting_failure_does_not_escape_handler(self):
        sock = Mock()
        sock.sendall.side_effect = BrokenPipeError()
        handle_client(sock, "unused")

    def test_idle_timeout_does_not_escape_handler(self):
        sock = Mock()
        sock.recv.side_effect = socket.timeout()
        handle_client(sock, "unused")

    def test_drain_stops_at_deadline(self):
        sock = Mock()
        now = [0.0]
        def receive(size):
            now[0] += 0.1 if size == 1 else 12
            return b"A" * size
        sock.recv.side_effect = receive
        guard = SessionGuard(15, 30, clock=lambda: now[0])
        with patch("radnet.doorbell.SessionGuard", return_value=guard), patch("radnet.doorbell.page") as page:
            handle_client(sock, "unused")
            page.assert_not_called()
        self.assertLess(sock.recv.call_count, 82)
        self.assertEqual(sock.sendall.call_count, 1)
