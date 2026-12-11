# Bedtime Diaries: Stories from the FONT Lines
## The Hundred and One Mutants — The Malcontent Strikes Back

December 11, 2026 | ARC Session 0008 | Operation AEGIS | TT-0 Uncertified

### The escape

Following Daytona 603, the Founding SysOp and Atlas turned their attention to bounded delegation, authority lifecycle and malformed historical grant records. Forty-six focused tests passed in 0.274 seconds. The Sentinels then hunted fifteen deliberately introduced synthetic defects.

Fourteen were eliminated. M10, historical duplicate identity, survived.

This was not evidence of a vulnerability in the unmodified implementation. The original test reused an adjacent parent's grant UUID, inadvertently making a self-parenting record. An independent self-parent safeguard rejected the fixture even when the duplicate-identity check was removed.

### The rematch

Rather than discard the survivor or weaken the implementation, the team preserved the original result and improved the test. A nonadjacent duplicate UUID was introduced into an otherwise valid three-record lineage, with a valid positive control. The original test remained intact. The same mutation was retargeted to the isolated case.

The strengthened suite passed all 47 tests in 0.286 seconds. The mutation rematch eliminated all fifteen selected cases at 3a227584fca3293beb0be63211cd969d8ea2be78. The focused log warning-pattern scan had no matches; the mutation source and final clean tree were observed. The focused invocation and mutation runtime were not visible.

The cumulative ledger now records 78 selected cases successfully eliminated and 23 successful repeat executions: 101 kills, one historical survivor occurrence, zero unresolved survivors in these selected campaigns. These are not necessarily distinct defect classes or exhaustive security coverage.

### The lesson

Never sacrifice the integrity of the test for the comfort of its result. Evidence before assertion. A survivor is an opportunity to improve qualification, not an embarrassment to erase.

Gerry enthusiastically authorized incorporation of this diary title. The Malcontent Rehabilitation Center, Goose and the Sentinels remain our fictional engineering traditions.

### Daytona 650 — wager ledger

Expected combined regression: 650 tests; not yet observed. Atlas predicts 297 seconds; Gerry accepts the fictional five-Marshmello wager and predicts 296 seconds, citing system variability. Since both predictions are below 300 seconds, Atlas proposes closest absolute prediction error as the scoring rule, with 296.500 seconds a tie. This revised scoring interpretation is not separately confirmed. Atlas's prior fictional winnings: 20. No result or award yet recorded for Wager VI. Test integrity takes precedence over any wager.

### Evidence

- [Lifecycle mutation investigation and rematch](../evidence/session-0008-a2-lifecycle-mutation.md)
- [Malformed Malcontents focused qualification](../evidence/session-0008-a2-malcontents-focused.md)
- [Delegation and lifecycle test design](../arc/session-0008-a2-delegation-lifecycle.md)

Synthetic authority lifecycle only. Persistent authoritative history, trusted time, operational grant administration and independent review remain open. No production activation or main merge.

The Network Remembers. Even the survivor.

Tap tap. COMMIT. HONK!
