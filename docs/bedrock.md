# Operation Bedrock · baseline qualification

2026-12-22 · TT-0 Uncertified · No remote login or file service approved

## What the evidence covers

Antigravity reported 650 tests passing in 413.718 seconds on Linux x86_64, Python 3.12.16 and SQLite 3.45.1 at [e475442](https://github.com/longwoodgeek/necrotechs-radnet/commit/e475442702eab0cf38149222d5a68382d021f0fe). Its log scan found no ResourceWarning or Exception ignored matches. This figure excludes subsequent changes and standalone mutation runs. The earlier 427-test run used different instrumentation. Do not infer a performance regression from those two times.

| Area | Scope at review | Evidence required before operational use |
|---|---|---|
| Local journal, boards, Captain’s Log, offline bridge | Implemented on main | Growth, interrupted exports, duplicate imports and corrupted journal preservation |
| Remote terminal and Doorbell previews | Read-only | CRLF, UTF-8 editing, narrow screens and bounded inspection without misleading health reports |
| A1 generation, proof and sessions | Trusted local on the authenticated-sessions branch | Deny on read failure, revalidate on retry, enforce expiry, invalidate on committed revocation and preserve station capacity |
| A2 policy, storage, execution and grant lifecycle | Synthetic fixtures and policy functions | Targeted decisions, grant administration, independent approvals, durable audit and protected-operation rechecks |
| Federation, succession, module manifests, file repository | Design or deferred | Separate review before any listener, grant, file transfer or cross-store transaction is enabled |

## Qualification sequence

1. Exercise simultaneous readers and a writer with independent SQLite connections. Verify a pending change never authorizes an action. During contention deny the request without extending idle time. Reject unknown triggers on protected tables and retain an independent audit rollback test. A restore requires a frozen registry and fresh sessions. Comparing two pathnames alone cannot identify an open file after replacement.
2. Measure growth using disposable journals. At 7d0636b the default synthetic schema exhausted the remote status row budget at 4,089 events and the log budget at 4,097. Schema rows count too. Repeat around both boundaries, vary payload size, and check local integrity separately. Preserve the row, byte and time budgets. A partial scan cannot certify journal health. Design bounded projections with explicit freshness before claiming scalable browsing.
3. Time a board append, log correction, bridge import and protected synthetic operation at increasing sizes. Record lock duration, memory, errors and input counts. Preserve transaction boundaries and fail-closed checks. The 256-row A2 fixture includes retired resources. Keep that guard in the test fixture. Require targeted production lookups tested beyond 256 retired records. Schema version alone cannot establish row integrity.
4. Keep expiry final. Record later findings in a separate append-only record with the grant ID, source, determination, reviewer and recorded time. Preserve original chronology. This is a ledger requirement, not an implemented grant writer.
5. Keep remote denials generic. Plan accessible local diagnostics for temporary contention, capacity, an incomplete inspection and confirmed integrity faults. Keep passwords, handles and credential data out of reports. Avoid disclosing account eligibility remotely.
6. Repeat on Windows MSI, ARM64 SharkDeck, Pi 5 and macOS. Record revision, Python and SQLite versions, available RAM, storage and test settings. Run full-cost credentials, warning checks and mutation controls. Record timeouts as inconclusive. Keep separate fast feedback and qualification results. Obtain independent review of the resulting revision before deployment.

The file repository stays deferred. Each module must justify its privileges and demonstrate denial, rollback, audit and recovery behavior under failure.
