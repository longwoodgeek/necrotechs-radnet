# Transport independence — research stewardship note
2026-12-06. Sanitized public-repository note. TT-0 for new capabilities; no release claim. Source: maintainer-approved cross-project architectural discussion. No new empirical tests.

## DECIDED direction
Keep logical packet, identity, transport, routing, policy, acceptance/reclamation, hardware and application responsibilities distinct. Preserve logical message identity across compatible routes. Extend through adapters, not transport-specific core redesign. Authenticated intended-recipient acceptance belongs to the logical message, not the route; reclaim eligible redundant delivery copies without deleting permanent evidence. Human reading remains distinct from acceptance.

These directions align with [ratified communications addendum](../protocol/2026-11-29-transfer-addendum.md) (BPT and PRT) and [multiband addendum](../protocol/2026-12-01-multiband-legacy-addendum.md). No new POP IDs or protocol changes: exact canonical POP document identifiers and semantics remain OPEN.

## PROPOSED
Further investigate embedded transport adapters, overlapping local and extended IP coverage, multi-radio coexistence, persistent per-interface propagation budgets, and transport-independent diagnostics. Exact framing, authentication/replay, retry, expiry, storage, lawful RF policy and resource limits remain qualification work. Never equate raw LoRa with Reticulum or successful logical delivery with verified physical path. Existing transport evidence retains its original scope.

## Priority
RadNet S005 remains active on isolated integration/pr8-pr9; no production acceptance. Standalone LinkProbe polishing and contributor modem qualification precede new transport adapters. Research follows SOP-002 DPIVRRI and CIDERTEA; no purchases, firmware changes, deployment, new requirements or release authorization. Private detailed research is maintained separately; no private repository paths or household details included here.

## Documentation quality
Populated repositories should provide navigable current status, scope and limitations, architecture, reproducible setup and verification, evidence provenance (including failures), roadmap and exact resume point, contribution/licensing and certification boundaries. Record missing information honestly rather than inventing a capability. This is a stewardship quality criterion, not evidence of a completed audit of every repository.
