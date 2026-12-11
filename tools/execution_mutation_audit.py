"""Selected A2 execution mutations; disposable Git archives only."""
import security_mutation_audit as audit

CASES = [
    ("M01 default authorization bypass", "radnet/authorization_execution.py",
     "if not evaluate(Context(sessions.station,member,row[0],row[1],False,True),",
     "if False and not evaluate(Context(sessions.station,member,row[0],row[1],False,True),",
     "test_authorization_execution.py", "test_default_deny"),
    ("M02 denial precedence bypass", "radnet/authorization_policy.py",
     "if target in policy.denials:", "if False:",
     "test_authorization_execution.py", "test_denial_overrides"),
    ("M03 precommit session revalidation omitted", "radnet/authorization_execution.py",
     "if sessions._revalidate_locked(members,context,handle,captured) != member:",
     "if False:",
     "test_authorization_execution.py", "test_expiry_after_mutation_rolls_back"),
    ("M04 silent audit skip accepted", "radnet/authorization_execution.py",
     "if audit.rowcount != 1:", "if False:",
     "test_authorization_concurrency.py", "test_silently_skipped_audit_rolls_back"),
    ("M05 audit insertion omitted", "radnet/authorization_execution.py",
     'audit = db.execute("INSERT INTO aegis_audit_v1 VALUES(?,?,?,?,?,?,?)",\n                    (operation,sessions.station,member,ACTION,resource,value,now()))',
     'audit = changed',
     "test_authorization_execution.py", "test_commit_and_attribution"),
    ("M06 duplicate status bypass", "radnet/authorization_execution.py",
     'return Result("duplicate", operation)', 'return Result("committed", operation)',
     "test_authorization_execution.py", "test_duplicate_operation"),
    ("M07 uncertain outcome misclassified", "radnet/authorization_execution.py",
     '"uncertain" if attempted_commit else "denied"', '"denied"',
     "test_authorization_concurrency.py", "test_commit_fault_after_commit"),
    ("M08 audit attribution replaced", "radnet/authorization_execution.py",
     "(operation,sessions.station,member,ACTION,resource,value,now())",
     "(operation,sessions.station,member,ACTION,resource,value+1,now())",
     "test_authorization_execution.py", "test_commit_and_attribution"),
    ("M09 protected update scope broadened", "radnet/authorization_execution.py",
     'WHERE resource_uuid=?", (value,resource))',
     'WHERE resource_uuid<>?", (value,resource))',
     "test_authorization_execution.py", "test_commit_and_attribution"),
    ("M10 stale incarnation accepted", "radnet/sessions.py",
     "or current.incarnation is not captured.incarnation",
     "or False",
     "test_authorization_concurrency.py", "test_replacement_before_transaction"),
]

if __name__ == "__main__":
    audit.CASES = CASES
    raise SystemExit(audit.main())
