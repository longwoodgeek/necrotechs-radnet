# Operation Reconciliation — decision batches 1 and 2

2026-12-03. Ratified by founding SysOp via explicit R&I. Approved for integration; not implemented or independently tested.

## Baselines
PR #9 by revjmoney: b36f682ab5b3013d67dfdcbd6430c23f310c744c; base 447ec92ad42c959afe7ac44e4d7b8fe675b09d74. Development baseline 8ec861a4b2e56c83c9bd6aba44e14e2518bf0f84 (v0.8C3A, operator-reported 203 passing tests). Direct changed-file overlap: radnet/terminal.py only; semantic interactions still require review.

## Batch 1
- REC-010: Normalize first before content length checks; retain bounded raw input handling (implementation limits TBD).
- Unicode: Accept Rev's Cc/Cf/Cs validation approach; preserve legitimate private-use and unassigned glyphs across Unicode versions.
- REC-005: Extend defensive journal-opening error handling; no silent replacement or accidental creation during inspection.
- REC-009: Explicitly distinguish simulated elapsed time and goodput from measured performance.

## Batch 2
- REC-007: Integrate malformed journal handling with explicit corruption reporting; truthful readability vs integrity wording; sanitize displayed message content and metadata; show newly created post's page. Preserve newer capability, presentation, local log and MARSHMELLO functionality and remote access restrictions.
- REC-011: Harmonize Unicode display sanitization with approved policy; suppress terminal control characters.
- REC-012: Establish shared version source; avoid hardcoded stale banners. Exact implementation and version labeling TBD.

## Other preliminary review recommendations
REC-001 read-only inspection; REC-002 write locking before sequence allocation; REC-003 lowercase hex parent identifiers; REC-004 damaged row handling; REC-006 station label sanitation; REC-008 remove or replace vacuous assertion. Validate independently, preserve fail-closed Captain's Log and contributor authorship. These recommendations are not separately ratified here.

## Validation and boundaries
Test malformed data, inaccessible databases, concurrent appends and board caps, pagination, Unicode and metadata sanitization, synthetic evidence labels, version reporting, existing remote restrictions and goose regression. Review PR #8 after #9; isolated integration branch only, separate approval before merge/deployment. No implementation or tests performed by this checkpoint. Review identifiers are local to this register; global collision check pending.
