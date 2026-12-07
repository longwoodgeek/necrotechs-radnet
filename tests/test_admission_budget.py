"""Deterministic budget and refusal aggregation regressions."""
import socketserver
import unittest
from unittest.mock import Mock, patch

from radnet.admission import AdmissionBudget, RefusalSummary
from radnet.telnet import RadnetServer


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.clock = lambda: self.now

    def test_initial_burst_and_refill(self):
        budget = AdmissionBudget(5, 10, clock=self.clock)
        self.assertTrue(all(budget.allow() for _ in range(10)))
        self.assertFalse(budget.allow())
        self.now = 1
        self.assertTrue(all(budget.allow() for _ in range(5)))
        self.assertFalse(budget.allow())

    def test_idle_refill_capped(self):
        budget = AdmissionBudget(5, 2, clock=self.clock)
        self.now = 100
        self.assertTrue(budget.allow())
        self.assertTrue(budget.allow())
        self.assertFalse(budget.allow())

    def test_backward_clock_does_not_create_tokens(self):
        budget = AdmissionBudget(1, 1, clock=self.clock)
        self.assertTrue(budget.allow())
        self.now = -10
        self.assertFalse(budget.allow())
        self.now = 0
        self.assertFalse(budget.allow())
        self.now = 1
        self.assertTrue(budget.allow())

    def test_invalid_settings(self):
        for options in ({"rate": 0}, {"rate": float("nan")},
                        {"rate": 101}, {"burst": 0}, {"burst": 1001}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                AdmissionBudget(**options)
        with self.assertRaises(ValueError):
            RefusalSummary(float("inf"))

    def test_aggregate_and_reset(self):
        summary = RefusalSummary(60, clock=self.clock)
        log = Mock()
        for _ in range(100):
            summary.record(rate_limited=False)
        summary.record(rate_limited=True)
        summary.flush(log)
        log.assert_not_called()
        self.now = 60
        summary.flush(log)
        self.assertIn("busy=100, rate=1", log.call_args.args[0])
        self.now = 120
        summary.flush(log)
        log.assert_called_once()

    def test_refusal_counters_saturate(self):
        summary = RefusalSummary(clock=self.clock)
        summary.busy = summary.rate = 2147483647
        summary.record(rate_limited=True)
        summary.record(rate_limited=False)
        self.assertEqual(summary.busy, 2147483647)
        self.assertEqual(summary.rate, 2147483647)


class ServerBudgetTests(unittest.TestCase):
    def test_rate_refusal_no_worker_and_recovery(self):
        server = RadnetServer(("127.0.0.1", 0), "unused", log=Mock())
        self.addCleanup(server.server_close)
        now = [0.0]
        server.admission = AdmissionBudget(1, 1, clock=lambda: now[0])
        self.assertTrue(server.admission.allow())
        sock = Mock()
        peer = ("127.0.0.1", 1234)
        with patch.object(socketserver.ThreadingMixIn, "process_request") as spawn, patch.object(server, "shutdown_request") as close:
            server.process_request(sock, peer)
            spawn.assert_not_called()
            self.assertIn(b"rate limited", sock.send.call_args.args[0])
            close.assert_called_once_with(sock)
            server.log.assert_not_called()
            now[0] = 1
            server.process_request(sock, peer)
            spawn.assert_called_once_with(sock, peer)
            server.slots.release()

    def test_busy_attempts_consume_global_budget(self):
        server = RadnetServer(("127.0.0.1", 0), "unused", max_sessions=1, log=Mock())
        self.addCleanup(server.server_close)
        server.admission = AdmissionBudget(1, 1, clock=lambda: 0)
        self.assertTrue(server.slots.acquire(blocking=False))
        self.addCleanup(server.slots.release)
        with patch.object(server, "shutdown_request"):
            server.process_request(Mock(), ("127.0.0.1", 1))
            server.process_request(Mock(), ("127.0.0.1", 2))
        self.assertEqual((server.refusals.busy, server.refusals.rate), (1, 1))
        server.log.assert_not_called()
