# S003 — Reconciliation batch 5

Ratified by founding SysOp on 2026-12-03.

- REC-019: Withhold unauthenticated remote posting; retain underlying capability for future authenticated and authorized sessions.
- REC-020: Investigate shared Doorbell/Telnet session policy and resource management, retaining separate transport adapters.
- REC-021: Configurable absolute session and input-completion limits in addition to idle timeout, accommodating slow radio links. Exact limits pending.
- REC-022: Modem telemetry remains unverified advisory information; adaptive presentation permitted, no identity, authority or verified evidence conferred.

Source: PR8 head 25f6156121f0438a50ef446ab44eae5ee9440f5a, radnet/telnet.py static review. Doorbell comparison and independent tests pending. No application changes, integration, merge or deployment.

PR9 preliminary controlled integration recommendation accepted for continued review of PR8 before integration. All 22 contributor regression tests inspected; execution pending. Revise malformed-record write expectation to match REC-013, strengthen concurrency and evidence tests. No final certification.
