"""Selected security mutation audit; only modifies disposable git archive copies."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

CASES = [
    ("deadline boundary", "radnet/session_guard.py", "if left <= 0:", "if False:", "test_interactive_deadline.py", "test_terminator_at_deadline_not_dispatched"),
    ("remote write policy", "radnet/terminal.py", "return not self.remote and self.allow_posting", "return self.allow_posting", "test_security_integration.py", "test_remote_policy_cannot_enable_write_or_export"),
    ("remote export policy", "radnet/terminal.py", "return not self.remote and self.allow_export", "return self.allow_export", "test_security_integration.py", "test_remote_policy_cannot_enable_write_or_export"),
    ("row count budget", "radnet/sqlite_read.py", "or rows > MAX_REMOTE_ROWS", "or False", "test_remote_materialization.py", "test_row_count_exact_boundary_and_rejection"),
    ("result byte budget", "radnet/sqlite_read.py", "or result_bytes > MAX_REMOTE_RESULT_BYTES", "or False", "test_remote_materialization.py", "test_byte_count_cumulative_across_statements"),
    ("rate budget", "radnet/admission.py", "if self.tokens < 1:", "if False:", "test_admission_budget.py", "test_initial_burst_and_refill"),
    ("side-file boundary", "radnet/sidefile.py", "info.st_size > limit", "info.st_size >= limit", "test_remote_sidefiles.py", "test_exact_byte_boundary"),
]

def main():
    root = Path(__file__).resolve().parents[1]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    archive = subprocess.check_output(["git", "archive", head], cwd=root)
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    print("Audit source:", head, flush=True)
    killed = 0
    for name, path, old, new, pattern, test in CASES:
        with tempfile.TemporaryDirectory(prefix="radnet-mutation-") as directory:
            with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                tar.extractall(directory, filter="data")
            cwd = Path(directory)
            target = cwd / path
            original = target.read_text(encoding="utf-8")
            if original.count(old) != 1:
                print(name, "INVALID: mutation anchor mismatch", flush=True)
                continue
            command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", pattern, "-k", test, "-v"]
            def run():
                return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=20)
            try:
                baseline = run()
                if baseline.returncode or "Ran 1 test" not in baseline.stderr or test not in baseline.stderr:
                    print(name, "INVALID: baseline failed", baseline.stderr, flush=True)
                    continue
                target.write_text(original.replace(old, new, 1), encoding="utf-8")
                mutant = run()
                report = mutant.stdout + mutant.stderr
                if mutant.returncode == 1 and "FAIL: " + test in report and "AssertionError" in report and "Ran 1 test" in report:
                    print(name, "KILLED", flush=True)
                    killed += 1
                elif mutant.returncode == 0:
                    print(name, "SURVIVED", flush=True)
                else:
                    print(name, "INVALID/ERROR", report, flush=True)
            except subprocess.TimeoutExpired:
                print(name, "INVALID: timeout", flush=True)
    print(f"Selected mutants killed: {killed}/{len(CASES)}", flush=True)
    return 0 if killed == len(CASES) else 1

if __name__ == "__main__":
    raise SystemExit(main())
