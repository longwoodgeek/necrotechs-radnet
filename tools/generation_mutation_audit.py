"""Selected A1.1 mutations; disposable git archives only."""
import security_mutation_audit as audit

# Mutate the source that generates both installed and expected DDL, so the
# behavioral tests must detect the failure rather than merely compare schemas.
CASES = [
    ("lock transition", "radnet/security_generation.py",
     " OR NEW.security_locked IS NOT OLD.security_locked", "",
     "test_security_generation.py", "test_lock_unlock_never_restore"),
    ("suspension transition", "radnet/security_generation.py",
     "NEW.account_status IS NOT OLD.account_status OR ", "",
     "test_security_generation.py", "test_suspend_resume_never_restore"),
    ("credential insertion", "radnet/security_generation.py",
     '"credentials_v1", "NEW.member_uuid", "1")',
     '"credentials_v1", "NEW.member_uuid", "0")',
     "test_security_generation.py", "test_credential_enrollment_rotation_and_deletion"),
    ("credential deletion", "radnet/security_generation.py",
     '"credentials_v1", "OLD.member_uuid", "1")',
     '"credentials_v1", "OLD.member_uuid", "0")',
     "test_security_generation.py", "test_credential_enrollment_rotation_and_deletion"),
    ("login alteration", "radnet/security_generation.py",
     "NEW.login_name IS NOT OLD.login_name AND EXISTS",
     "0 AND EXISTS",
     "test_security_generation.py", "test_login_change_and_profile_reinsert"),
    ("profile deletion", "radnet/security_generation.py",
     '"profile_delete", "AFTER DELETE", "member_profiles", "OLD.member_uuid",',
     '"profile_delete", "AFTER DELETE", "member_profiles", "OLD.member_uuid", "0 AND "',
     "test_security_generation.py", "test_login_change_and_profile_reinsert"),
    ("noop account changes", "radnet/security_generation.py",
     "NEW.identity_type='human' AND (NEW.account_status IS NOT OLD.account_status OR NEW.security_locked IS NOT OLD.security_locked)",
     "NEW.identity_type='human'",
     "test_security_generation.py", "test_noop_display_recognition_and_other_account"),
]

if __name__ == "__main__":
    audit.CASES = CASES
    raise SystemExit(audit.main())
