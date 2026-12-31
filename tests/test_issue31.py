"""Issue 31: the code is the installable package letw, started with `uv run letw`."""

import ast
import unittest
from importlib.metadata import entry_points
from pathlib import Path

from test_issue5 import load_app

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "letw"


class TestPackage(unittest.TestCase):
    def test_letw_command_starts_the_menu(self):
        commands = [e.value for e in entry_points(group="console_scripts", name="letw")]
        self.assertEqual(commands, ["letw.app:main"])
        # iterdir gives the real case, which matters on Linux: letw.app does not find App.py there
        self.assertLessEqual({"__init__.py", "app.py"}, {p.name for p in PACKAGE.iterdir()})

    def test_modules_import_each_other_relatively(self):
        modules = {p.stem: p for p in PACKAGE.glob("*.py")}
        self.assertIn("Utilities", modules)
        for name, path in modules.items():
            with self.subTest(module=name):
                nodes = ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                absolute = {n.module for n in nodes if isinstance(n, ast.ImportFrom) and n.level == 0}
                self.assertEqual(absolute & modules.keys(), set())

    def test_default_workspace_is_still_in_the_project_folder(self):
        self.assertEqual(load_app().DEFAULT_WORKSPACE, ROOT / "workspace")


if __name__ == "__main__":
    unittest.main()
