"""Issue 27: CI lints in its own blocking job, caches uv, and uses the same Ruff as pre-commit and uv.lock."""

import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestCIOverhaul(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ci = (ROOT / ".github" / "workflows" / "python-ci.yml").read_text(encoding="utf-8")

    def test_lint_job_runs_both_ruff_checks(self):
        lint = re.search(r"(?ms)^  lint:\n(.*?)(?=^  \w+:|\Z)", self.ci)
        self.assertIsNotNone(lint, "there is no lint job")
        for command in ("check", "format --check"):
            self.assertRegex(lint.group(1), rf"(?m)run: uv run --no-sync ruff {command} \.$")

    def test_no_check_is_ignored_and_old_linters_are_gone(self):
        for text in ("|| true", "continue-on-error", "pylint", "flake8", "isort", "black"):
            with self.subTest(text=text):
                self.assertNotIn(text, self.ci)

    def test_every_job_uses_setup_uv_with_cache(self):
        jobs = self.ci.count("runs-on:")
        self.assertEqual(self.ci.count("uses: astral-sh/setup-uv@"), jobs)
        self.assertEqual(self.ci.count("enable-cache: true"), jobs)

    def test_pre_commit_ruff_matches_the_lockfile(self):
        hooks = (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        hook_version = re.search(r"ruff-pre-commit.*?rev: v([\d.]+)", hooks, re.DOTALL).group(1)
        lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
        locked = next(p["version"] for p in lock["package"] if p["name"] == "ruff")
        self.assertEqual(hook_version, locked)


if __name__ == "__main__":
    unittest.main()
