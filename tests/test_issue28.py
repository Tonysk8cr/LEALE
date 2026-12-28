"""Issue 28: CI blocks videos, models and big files, and a weekly audit opens an issue about vulnerable dependencies."""

import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def bash():
    # On Windows a plain "bash" can be WSL, so use the one that comes with Git
    return str(Path(git("--exec-path")).parents[2] / "bin" / "bash.exe") if sys.platform == "win32" else "bash"


class TestFileGuard(unittest.TestCase):
    """Runs the real script from the workflow in a temporary repository."""

    @classmethod
    def setUpClass(cls):
        ci = (WORKFLOWS / "python-ci.yml").read_text(encoding="utf-8")
        step = re.search(r"- name: Block videos.*?run: \|[ ]*\n(.*?)\n\n", ci, re.DOTALL)
        cls.script = textwrap.dedent(step.group(1))

    def run_guard(self, name, size=0):
        with tempfile.TemporaryDirectory() as temp:
            git("init", "-q", cwd=temp)
            (Path(temp) / name).write_bytes(b"\0" * size)
            git("add", "-f", name, cwd=temp)
            return subprocess.run([bash(), "-e", "-c", self.script], cwd=temp, capture_output=True, text=True)

    def test_normal_file_passes(self):
        result = self.run_guard("code.py", 10)
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_forbidden_files_fail_and_are_named(self):
        for name in ("a.mov", "a.MP4", "a.keras", "a.npy"):
            with self.subTest(name=name):
                result = self.run_guard(name)
                self.assertEqual(result.returncode, 1)
                self.assertIn(name, result.stdout)

    def test_file_over_5_mb_fails_and_is_named(self):
        result = self.run_guard("big.bin", 6 * 1024 * 1024)
        self.assertEqual(result.returncode, 1)
        self.assertIn("big.bin", result.stdout)


class TestWeeklyAudit(unittest.TestCase):
    def test_audit_is_weekly_pinned_and_can_open_issues(self):
        audit = (WORKFLOWS / "security-audit.yml").read_text(encoding="utf-8")
        self.assertRegex(audit, r"(?m)^permissions:\n  contents: read\n  issues: write$")
        self.assertRegex(audit, r"cron: '\d+ \d+ \* \* \d'")
        self.assertIn("pip-audit", audit)
        self.assertIn("gh issue create", audit)
        for action in re.findall(r"uses: (\S+)", audit):
            self.assertRegex(action, r"@[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
