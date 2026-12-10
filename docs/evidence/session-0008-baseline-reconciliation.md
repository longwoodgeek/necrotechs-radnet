# ARC 0008 — AWS baseline reconciliation

2026-12-10 | TESTED (repository synchronization only) | TT-0 Uncertified

Operator screenshots show AWS Lightsail Debian checkout ~/radnet-reconciliation-s005 initially clean at 72f9b611a8aa7091b9e29f961b60e6d63d11cb1e. Ordinary git fetch origin left the remote-tracking ref unchanged. Explicit git fetch origin refs/heads/feature/authenticated-sessions retrieved the requested branch into FETCH_HEAD, exact SHA 394771808a8a4b99ad2d24cc57eeb13069e6d26b. Under a clean-tree guard the operator switched detached HEAD to that SHA; git rev-parse HEAD matched and git status --short produced no output. Root cause of ordinary fetch behavior remains unconfirmed; use explicit branch fetch in subsequent commands.

GitHub comparison against last tested SHA reported 24 ahead and ten Markdown files only in cumulative diff. No executable/configuration/test changes identified. Carry forward 500/500 instrumented regression in 247.586 seconds at the original tested SHA only; no fresh regression run. S008-01 resume gate satisfied at observed checkout. First Contact and production untouched. Screenshots observed in conversation, not uploaded to repository.

Next: isolated local policy decision experiment per session-0008-a2-requirements-register.md; no runtime authorization integration or actual role grants.
