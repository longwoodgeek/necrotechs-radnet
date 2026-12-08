# ARC 0007 — System application registry research

2026-12-07 | PROPOSED / OPEN | TT-0 Uncertified

Founding SysOp raised the need to enumerate reserved system applications and determine necessary helpers. This is a research/design work item, not authorization to provision identities or expand privileges.

Existing governance: negative system identities are non-login; Goose is reserved at -1. Founder is human member #0. Verify canonical reservation policy before assigning any additional numbers. Existing Members.register_system supports negative numbers but does not itself enforce function-scoped authorization.

Proposed inventory categories (not assignments): station notifications (Goose), archive integrity checking, backup/restore reporting, transport/connection status, capability evidence, and future SentinelLink integration. Determine whether each actually needs a distinct durable identity; prefer ordinary functions without separate principals where possible.

For each approved application define stable identifier/UUID, reserved number if necessary, purpose, permitted operations, prohibited operations, execution context, credential prohibition for interactive login, audit attribution, lifecycle and disabling policy, and owner. No implied administrative privileges from a negative number. Separate human roles from machine capabilities. Never expose secrets through public profiles or status screens. Do not assign additional reserved numbers until SysOp ratification.

Priority: finish membership lifecycle qualification, then recover canonical governance and design system capability enforcement alongside authorization. No production changes, no main merge.
