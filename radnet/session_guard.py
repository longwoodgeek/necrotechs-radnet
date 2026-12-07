"""Transport-independent monotonic deadline for blocking socket operations."""
import math
import time


class SessionGuard:
    def __init__(self, idle_timeout, lifetime, *, clock=time.monotonic):
        if not all(math.isfinite(x) and x > 0 for x in (idle_timeout, lifetime)):
            raise ValueError("Session limits must be positive and finite")
        self.idle_timeout = idle_timeout
        self.clock = clock
        self.deadline = clock() + lifetime

    def remaining(self):
        left = self.deadline - self.clock()
        if left <= 0:
            raise TimeoutError("Session deadline exceeded")
        return left

    def arm(self, sock, timeout=None):
        limit = self.idle_timeout if timeout is None else min(timeout, self.idle_timeout)
        sock.settimeout(min(limit, self.remaining()))

    def recv(self, sock, size):
        self.arm(sock)
        return sock.recv(size)

    def sendall(self, sock, data):
        self.arm(sock)
        sock.sendall(data)
