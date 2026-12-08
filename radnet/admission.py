"""Fixed-state admission budget; owned by the single server accept loop."""
import math
import time


class AdmissionBudget:
    def __init__(self, rate=5.0, burst=10, *, clock=time.monotonic):
        if not math.isfinite(rate) or not 0.1 <= rate <= 100:
            raise ValueError("Admission rate must be 0.1..100")
        if type(burst) is not int or not 1 <= burst <= 1000:
            raise ValueError("Admission burst must be 1..1000")
        self.rate = rate
        self.burst = burst
        self.clock = clock
        self.tokens = float(burst)
        self.updated = clock()

    def allow(self):
        now = self.clock()
        self.tokens = min(self.burst, self.tokens + max(0, now - self.updated) * self.rate)
        self.updated = max(now, self.updated)
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True


class RefusalSummary:
    """Aggregate refusals without storing peer identities or unbounded counters."""
    def __init__(self, interval=60.0, *, clock=time.monotonic):
        if not math.isfinite(interval) or not 1 <= interval <= 3600:
            raise ValueError("Refusal log interval must be 1..3600 seconds")
        self.interval = interval
        self.clock = clock
        self.next_report = clock() + interval
        self.busy = 0
        self.rate = 0

    def record(self, *, rate_limited):
        if rate_limited:
            self.rate = min(2147483647, self.rate + 1)
        else:
            self.busy = min(2147483647, self.busy + 1)

    def flush(self, log, *, force=False):
        now = self.clock()
        if not force and now < self.next_report:
            return
        self.next_report = now + self.interval
        busy, rate = self.busy, self.rate
        self.busy = self.rate = 0
        if busy or rate:
            log(f"radnet serve: refusal summary (counts capped): busy={busy}, rate={rate}")
