# ARC 0007 — A1.3 bounded session admission design

2026-12-08 | PROPOSED scope and implementation under ratified A1 | TT-0 Uncertified

## Capacity scope
Founding SysOp asked how two devices on one board and three on another are counted. Proposed answer: four concurrent sessions per member PER STATION, not federation-wide. Two on Alpha and three on Bravo are legitimate; five across interfaces/processes of Alpha are not. Station UUID and permanent member UUID define the capacity scope, not local member number, address, transport or device fingerprint. Devices are illustrative; each connection consumes a session even if several originate on the same device. No federation dependency or synchronization for capacity. Independent station policies remain local. Imported identities and federated authentication are not implemented. Ratification of this interpretation remains pending.

## First implementation boundary
Implement a single authoritative in-memory session registry for one station in one process, with a trusted local server-owned connection context. All local listeners in that process must share the registry; do not instantiate one per listener. Default four per member, 32 per process; refuse at capacity, no eviction. This does not enforce station-wide caps across multiple processes. Before multi-process listener integration, establish a single local admission authority (preferred initial approach) or separately qualify a transactional station-local lease design with crash recovery and fencing. No network-wide session counter. Do not deploy multiple independent admission registries for one station and claim compliance.

## Admission and lifecycle
Session handles are process-local, random 256-bit opaque identifiers; no serialization or caller-supplied proof. Registry invokes Authentication.prove itself, then rechecks generation and eligible credential in a fresh authoritative transaction before admission. Use one server-owned context per live connection; prohibit duplicate context admission; no reuse of old handles. Do not hold registry lock across scrypt or SQLite waits. Document lock ordering; use independent per-thread registry DB connections or single owner execution; reject outer transaction. Reserve capacity atomically and ensure failure/commit errors cannot leave published sessions or stranded reservations. A generation change after admission invalidates at next validation. Authorization must separately check within protected operation boundary.

Use monotonic clock, 15-minute idle and 60-minute absolute deadlines; exact boundary expires. Only trusted accepted meaningful activity may renew idle, capped by absolute deadline. Logout/disconnect terminates only owning session; stale handle cannot revive. Explicit prune of expired/invalidated sessions; no unbounded state. Fail closed on registry DB failure; no cached fallback. Restore or restart invalidates all affected live sessions; coordinate registry close and admission freeze before restore. No wall clock expiry or persisted session handles.

## Qualification
Four accepted, fifth rejected with originals intact; 32 total accepted and 33rd rejected; separate members and stations; same context duplicate; wrong context/station; logout, disconnect, restart, exact idle/absolute boundary, activity renewal, no renewal on rejected operation, invalidation after lock/unlock/rotation/recovery, stale proof at admission, DB failure, rollback and cleanup. Concurrent attempts for final slot, no double admission; real scrypt and independent process tests as applicable. Test capacity across same-station processes only once authoritative mechanism exists. Scaling and safe configurable bounds remain open.

## Decision gate
Ratify station-local scope and single authoritative registry as first implementation boundary. Exact distributed admission architecture and transport integration remain separate gates. No remote credential exposure, authority grant or production deployment.
