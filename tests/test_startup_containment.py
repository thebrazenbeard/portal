"""Reject checked-in editor autostart and the unintended CLI startup imports."""
from pathlib import Path
import ast
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINTS = ["portal/cli.py","portal/_runner/cli.py"]

def has_folder_open(value):
    if isinstance(value, dict):
        return any(
            (str(key).casefold() == "runon" and isinstance(item, str)
             and item.casefold() == "folderopen") or has_folder_open(item)
            for key, item in value.items()
        )
    return isinstance(value, list) and any(has_folder_open(item) for item in value)

class StartupContainmentTests(unittest.TestCase):
    def test_editor_configuration(self):
        workspace = ROOT / ".vscode"
        settings = json.loads((workspace / "settings.json").read_text(encoding="utf-8"))
        tasks = json.loads((workspace / "tasks.json").read_text(encoding="utf-8"))
        self.assertNotIn("task.allowAutomaticTasks", settings)
        self.assertNotIn("tasks", settings)
        self.assertFalse(has_folder_open(tasks))
        self.assertEqual(tasks["tasks"], [])
        for name in ("inq", "ini"):
            self.assertFalse((workspace / name).exists())

    def test_cli_import_boundary(self):
        for relative in ENTRYPOINTS:
            path = ROOT / relative
            self.assertFalse((path.parent / "utils" / "session.py").exists())
            module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for item in ast.walk(module):
                if isinstance(item, ast.Import):
                    self.assertFalse(any(alias.name in {"utils.session", "utils.transport"}
                                         for alias in item.names))
                elif isinstance(item, ast.ImportFrom):
                    self.assertNotIn(item.module, {"utils.session", "utils.transport"})
                    if item.module == "utils":
                        self.assertFalse(any(alias.name in {"session", "transport"}
                                             for alias in item.names))

if __name__ == "__main__":
    unittest.main()
