# ARC D-01.1 — Journal reconstruction

**Ratified by Founding SysOp #0 · December 23, 2026 · TT-0 Uncertified**

## Requirement

Given a complete, valid Event Journal, RadNet must be able to reconstruct all retained journal-derived BBS content and its historical relationships from that journal alone, subject to privacy and retention policy. Losing every operational table, index and checkpoint must leave recovery possible.

This includes boards, threads, replies, revisions, corrections, journaled moderation history, imported provenance, Captain’s Log entries and permitted archived content. Preserve unresolved references and attribution uncertainty. Honor suppression and redaction. If publication eligibility cannot be established, keep the result private pending review.

Reconstructing a historical action never grants present authority. Credentials, private membership records, sessions and governing authority remain outside this recovery guarantee. See D-04 and D-06.

## Ratified recovery maxims

- **A system is only as recoverable as its operator's ability to recover it.**
- **You shouldn't need the person who built the damn thing to fix it.**

An operator may choose a skilled helper. The original developer’s availability must never be a prerequisite. The owner controls any transfer of evidence.

## Acceptance test to implement

1. Build a disposable station with linked records, corrections, imported origins and restricted content. Capture the expected history and permitted views independently.
2. Give the recovery process only a read-only copy of the journal. Rebuild twice into separate empty destinations without access to the expected results or the original station.
3. Compare stable IDs, ordering, parent links, revisions, provenance and visibility against the expected results and each other. Verify that the source stayed unchanged and no credentials or authority appeared.
4. Repeat with missing or damaged evidence. Report uncertainty and partial results explicitly. Never certify completeness from a partial scan.

## Still open

Storage and archival requirements are ratified in [D-01.2](d-01-2-storage-and-archives.md). [Discussion D-01](../discussions-to-have.md) remains active. See [D-01.3](d-01-3-continuity-and-repair.md) for verification and continuity policy. Exact checkpoint mechanics, scheduling and import batching remain open. RadNet Reclamation is a proposed standalone utility. No recovery implementation or passing qualification is claimed.
