# ARC D-01.4 — Partial bridge imports and Bubble Pop

**Option C selected by Founding SysOp #0 · December 23, 2026 · TT-0 Uncertified**

## A damaged record in a transfer

Preserve the original transfer under applicable privacy and retention controls. If the transfer can be processed safely and individual record boundaries are reliable, quarantine malformed records and unresolved dependencies. Continue importing independently valid records. If boundaries become uncertain, stop processing the affected portion. Never guess where the next message begins.

Produce a reconciliation report identifying the transfer and its provenance, records committed, duplicates, quarantined records and reasons, unresolved relationships, and any unprocessed remainder. Distinguish durable progress from attempted work. Preserve the original parent references for later reconciliation. See [D-01.3](d-01-3-continuity-and-repair.md).

## Existing protocol boundary

The RadNet Protocol Manual, Volume II, 0.1.0-draft (November 27, 2026), §08.01, p. 10, ratifies Bubble Pop. The companion requirement registry lists POP-001 through POP-010. The following summarizes those requirements.

- **POP-001–002** — Use a permanent unique message ID. Only successful acceptance by the intended recipient generates a delivery POP.
- **POP-003–005** — Receipts can travel by store-and-forward. Validate authenticity before recording delivery. Repeated receipts must be harmless.
- **POP-006–007** — A verified receipt permits release of queued copies while retaining minimal delivery evidence. A human read acknowledgment is separate.
- **POP-008–010** — Bound receipt propagation, prevent delayed duplicates from reviving delivered messages and preserve delivery records across normal restarts.

A bridge checkpoint answers “What has this station committed?” A verified POP answers “Which message did its intended recipient accept?” An intermediate import, a duplicate, a quarantine entry or a reconciliation report alone cannot establish delivery. A POP does not authorize deletion of archival history.

## Proposed test and open work

Import a valid post, a malformed record, a reply dependent on that record and an unrelated valid post. Verify that both independent posts survive, the damage and dependency appear in the report and no delivery is inferred. Interrupt and retry the import. Check for duplicates and report any unprocessed records.

The selected policy covers partial failure. Batch size, checkpoint mechanics and the mapping of bridge destinations to intended recipients remain open. The manual leaves receipt encoding, authentication details, retention, propagation details, LXMF reuse and compact reconciliation summaries open. This record claims no implementation or test pass.
