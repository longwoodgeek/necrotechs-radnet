# ARC 0007 — Testing integrity maxim

2026-12-08 | RATIFIED by Founding SysOp #0 | TT-0 Uncertified

**Never sacrifice the integrity of the test for the comfort of its result.**

The SysOp explicitly ratified this maxim following the Operation Phoenix post-merge regression screenshot: 427 tests in 150.823 seconds, OK. Approximately 2.5 minutes is considered practical for frequent full regression while maintaining rigorous qualification. Preserve real cryptographic derivations, independent-process races, negative paths, rollback and resource-warning checks; do not weaken assertions or replace real qualification merely to improve pass counts or runtime. Faster focused developer feedback may supplement but not substitute for required full qualification. Runtime attribution remains unprofiled.

Expected canonical main: eea364cc9dfec800b3f3df39290b48aef5a4d8e6. GitHub main independently verified. Local SHA, clean tree and final resource-warning grep remain to be attested for this post-merge execution. Prior integration qualification and CI remain accepted in their scope.

This records the ratified maxim in RadNet's ARC documentation; wider NecroTechs maxim catalog synchronization remains outstanding. No production deployment or authentication implementation authorized by this record.
