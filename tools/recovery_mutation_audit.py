"""Selected recovery mutations, using the existing disposable-archive runner."""
import security_mutation_audit as audit

# Each case has exactly one source anchor. The combined transaction guard
# is deliberately treated as one behavioral mutant because its two checks
# overlap for credential replacement; reissue separately exercises code freshness.
CASES = [
    ("issuance password", "radnet/recovery.py",
     "if not secrets.compare_digest(derive(password, before[1]), before[2]):",
     "if False:",
     "test_recovery.py", "test_wrong_password_cannot_replace_batch"),
    ("account binding", "radnet/recovery.py",
     '"SELECT 1 FROM recovery_codes_v1 WHERE member_uuid=? AND digest=?",',
     '"SELECT 1 FROM recovery_codes_v1 WHERE (? IS NOT NULL) AND digest=?",',
     "test_recovery.py", "test_wrong_account_and_malformed_codes"),
    ("security lock eligibility", "radnet/credentials.py",
     "AND i.account_status='active' AND i.security_locked=0",
     "AND i.account_status='active'",
     "test_recovery.py", "test_lock_and_suspension_reject_recovery"),
    ("combined recovery transaction recheck", "radnet/recovery.py",
     "if self._record(member) != before or not self._has_code(member, digest):",
     "if False:",
     "test_recovery.py", "test_different_keys_overlapping"),
    ("stale code recheck", "radnet/recovery.py",
     "if self._record(member) != before or not self._has_code(member, digest):",
     "if self._record(member) != before:",
     "test_recovery.py", "test_reissue_during_recovery_rejects_stale_code"),
    ("reissue invalidation", "radnet/recovery.py",
     'self.db.execute("DELETE FROM recovery_codes_v1 WHERE member_uuid=?", (member,))\n                self.db.executemany(',
     'self.db.executemany(',
     "test_recovery.py", "test_reissue_invalidates_previous_batch"),
    ("recovery audit atomicity", "radnet/recovery.py",
     'self._audit(member, "recovered")',
     'pass',
     "test_recovery.py", "test_recovery_audit_failure_rolls_back_everything"),
    ("digest representation", "radnet/recovery.py",
     "return hashlib.sha256(bytes.fromhex(code)).digest()",
     "return bytes.fromhex(code)",
     "test_recovery.py", "test_issue_digest_only"),
]

if __name__ == "__main__":
    audit.CASES = CASES
    raise SystemExit(audit.main())
