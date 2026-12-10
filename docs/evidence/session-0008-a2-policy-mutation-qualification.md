# ARC 0008 — A2 isolated policy mutation qualification

2026-12-10 | TESTED | TT-0 Uncertified

Founding SysOp #0 supplied AWS Lightsail Debian terminal screenshot from isolated development checkout ~/radnet-reconciliation-s005. Audit source and post-run HEAD both match 73aaffa8f94b8f9b7f5e61f0c9fab1b4b4e3c7df. git status --short produced no output.

Command: python3 tools/authorization_mutation_audit.py 2>&1 | tee /tmp/a2-policy-mutation.log (operator enabled pipefail).

Observed 15/15 selected mutants KILLED: M01 denial precedence, M02 exact scope, M03 session validity, M04 account lock, M05 account eligibility, M06 human-only context, M07 station binding, M08 member binding, M09 unknown action accepted, M10 malformed entries, M11 default allow, M12 truthy security flags, M13 foreign grant accepted, M14 action mismatch, M15 fixture size limit. No survivors or invalid cases in displayed output. Runner checks original targeted test passes and counts a mutant only upon targeted assertion failure in disposable Git archive. No elapsed runtime or warning audit reported for this campaign. Screenshot observed in conversation, not attached to repository.

Previous selected historical audit cases 38/38; cumulative now 53/53 across recorded campaigns, not necessarily distinct mutations, not exhaustive and not a fresh rerun of historical campaigns. Focused 28/28 in 0.114s previously recorded at afb0d3659524ac9daf26c2ac92c79605c64b9582. Mutation qualification covers synthetic policy logic only, not authoritative session/identity validation, protected operations, transaction races or real machine capabilities. Full integrated regression expected 528 tests but not yet executed.

Next proposed gate: full instrumented regression of isolated component baseline before authoritative transaction integration design. Preserve exact tested SHA and warning audit; no production deployment, remote credential exposure or First Contact changes authorized.

Operator verdict: "All tangos down!" Sentinel mutant hunt terminology is fictional shorthand for deliberate software defects.
