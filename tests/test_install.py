from __future__ import annotations

import contextlib
import importlib.util
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("prd_install", REPOSITORY_ROOT / "install.py")
assert spec is not None and spec.loader is not None
install = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = install
spec.loader.exec_module(install)

AGENT = "agents/prd-author.md"
SKILL = "skills/prd-pipeline/SKILL.md"


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source with space"
        self.home = self.root / "home"
        self.claude = self.home / ".claude"
        for name in ("agents", "skills"):
            shutil.copytree(REPOSITORY_ROOT / name, self.source / name, ignore=shutil.ignore_patterns("__pycache__"))

    def run_install(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = install.main(list(args), source=self.source, home=self.home)
        return code, output.getvalue()

    def assert_installed(self, claude: Path) -> None:
        for path in install.source_files(self.source):
            self.assertEqual((claude / path).read_bytes(), (self.source / path).read_bytes(), path)

    def test_every_component_in_the_repository_is_installed(self) -> None:
        # A new agent, skill, or file that the installer does not pick up must fail here.
        expected = {
            path.relative_to(REPOSITORY_ROOT).as_posix()
            for folder in ("agents", "skills")
            for path in (REPOSITORY_ROOT / folder).rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
        }
        self.assertEqual(set(install.source_files(REPOSITORY_ROOT)), expected)

    def test_user_install_copies_everything_and_passes_check(self) -> None:
        code, output = self.run_install()
        self.assertEqual(code, 0, output)
        self.assert_installed(self.claude)
        self.assertEqual(self.run_install("--check")[0], 0)

    def test_project_install_leaves_the_user_level_alone(self) -> None:
        project = self.root / "my project"
        project.mkdir()
        code, output = self.run_install("--project", str(project))
        self.assertEqual(code, 0, output)
        self.assert_installed(project / ".claude")
        self.assertFalse(self.claude.exists())

    def test_project_must_be_an_existing_directory(self) -> None:
        code, output = self.run_install("--project", str(self.root / "missing"))
        self.assertEqual(code, 2)
        self.assertIn("not a directory", output)

    def test_other_files_in_the_target_are_never_touched(self) -> None:
        others = (
            "CLAUDE.md",
            "settings.json",
            "history.jsonl",
            "projects/-Users-me-work/0a1b.jsonl",
            "projects/-Users-me-work/memory/MEMORY.md",
            "sessions/1234.json",
            "file-history/0a1b/file@v1",
            "agents/mine.md",
            "agents/prd-mine.md",
            "skills/other/SKILL.md",
        )
        for name in others:
            (self.claude / name).parent.mkdir(parents=True, exist_ok=True)
            (self.claude / name).write_text("mine", encoding="utf-8")
        self.assertEqual(self.run_install()[0], 0)
        (self.source / "agents/prd-figma-reader.md").unlink()
        self.assertEqual(self.run_install("--force")[0], 0)
        for name in others:
            self.assertEqual((self.claude / name).read_text(encoding="utf-8"), "mine", name)
        written = {path.relative_to(self.claude).as_posix() for path in self.claude.rglob("*") if path.is_file()}
        self.assertEqual(written - set(others), {*install.source_files(self.source), install.MANIFEST})

    def test_update_replaces_changed_files_and_removes_dropped_ones(self) -> None:
        self.run_install()
        (self.source / AGENT).write_text("new version", encoding="utf-8")
        (self.source / "agents/prd-figma-reader.md").unlink()
        code, output = self.run_install("--check")
        self.assertEqual(code, 1)
        self.assertIn(AGENT, output)
        self.assertEqual(self.run_install()[0], 0)
        self.assertEqual((self.claude / AGENT).read_text(encoding="utf-8"), "new version")
        self.assertFalse((self.claude / "agents/prd-figma-reader.md").exists())
        self.assertEqual(self.run_install("--check")[0], 0)

    def test_edits_made_in_the_installed_copy_stop_the_update(self) -> None:
        self.run_install()
        (self.claude / SKILL).write_text("edited in place", encoding="utf-8")
        (self.source / AGENT).write_text("new version", encoding="utf-8")
        code, output = self.run_install()
        self.assertEqual(code, 1)
        self.assertIn(SKILL, output)
        self.assertIn("--force", output)
        self.assertEqual((self.claude / SKILL).read_text(encoding="utf-8"), "edited in place")
        self.assertNotEqual((self.claude / AGENT).read_text(encoding="utf-8"), "new version")
        self.assertEqual(self.run_install("--force")[0], 0)
        self.assert_installed(self.claude)

    def test_dropped_file_with_local_edits_is_kept(self) -> None:
        self.run_install()
        (self.claude / AGENT).write_text("edited in place", encoding="utf-8")
        (self.source / AGENT).unlink()
        self.assertEqual(self.run_install()[0], 1)
        self.assertTrue((self.claude / AGENT).exists())

    def test_an_earlier_manual_copy_is_adopted_only_when_identical(self) -> None:
        for name in ("agents", "skills"):
            shutil.copytree(self.source / name, self.claude / name)
        self.assertEqual(self.run_install()[0], 0)
        shutil.rmtree(self.claude)
        for name in ("agents", "skills"):
            shutil.copytree(self.source / name, self.claude / name)
        (self.claude / AGENT).write_text("older or edited", encoding="utf-8")
        self.assertEqual(self.run_install()[0], 1)
        self.assertEqual((self.claude / AGENT).read_text(encoding="utf-8"), "older or edited")

    def test_check_changes_nothing(self) -> None:
        self.assertEqual(self.run_install("--check")[0], 1)
        self.assertFalse(self.claude.exists())

    def test_manifest_paths_cannot_leave_the_target(self) -> None:
        self.run_install()
        victim = self.home / "victim.txt"
        victim.write_text("keep", encoding="utf-8")
        manifest = self.claude / install.MANIFEST
        manifest.write_text(f"{install.digest(victim)}  ../victim.txt\n" + manifest.read_text(encoding="utf-8"), encoding="utf-8")
        self.run_install("--force")
        self.assertTrue(victim.exists())


if __name__ == "__main__":
    unittest.main()
