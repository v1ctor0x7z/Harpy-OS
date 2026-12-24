#!/usr/bin/env python3
"""WINBRIDGE tests use a fake Wine runner; no Windows executable is launched."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("harpy_winbridge", ROOT / "winbridge" / "winbridge.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class WinbridgeTests(unittest.TestCase):
    def test_status_reports_missing_wine(self):
        self.assertEqual(MODULE.status(Path("/nonexistent"), lambda _: None), 1)

    def test_init_requires_exact_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "prefix"
            calls = []
            def runner(command, **kwargs):
                calls.append(command)
                return SimpleNamespace(returncode=0)
            result = MODULE.initialize(prefix, runner, lambda _: "yes", lambda _: "/usr/bin/wineboot")
            self.assertEqual(result, 1)
            self.assertFalse(prefix.exists())
            self.assertEqual(calls, [])

    def test_init_creates_private_prefix_after_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "prefix"
            calls = []
            def runner(command, **kwargs):
                calls.append((command, kwargs))
                return SimpleNamespace(returncode=0)
            result = MODULE.initialize(prefix, runner, lambda _: "CREATE", lambda _: "/usr/bin/wineboot")
            self.assertEqual(result, 0)
            self.assertTrue(prefix.is_dir())
            self.assertEqual(prefix.stat().st_mode & 0o777, 0o700)
            self.assertEqual(calls[0][0], ["/usr/bin/wineboot", "--init"])
            self.assertEqual(calls[0][1]["env"]["WINEPREFIX"], str(prefix))

    def test_run_requires_prefix_and_exe_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = root / "prefix"
            exe = root / "sample.exe"
            exe.write_text("not a real executable", encoding="utf-8")
            self.assertEqual(MODULE.run_executable(str(exe), prefix, which=lambda _: "/usr/bin/wine"), 2)
            prefix.mkdir()
            txt = root / "sample.txt"
            txt.write_text("text", encoding="utf-8")
            self.assertEqual(MODULE.run_executable(str(txt), prefix, which=lambda _: "/usr/bin/wine"), 2)

    def test_run_never_uses_shell_and_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = root / "prefix"
            prefix.mkdir()
            exe = root / "sample.exe"
            exe.write_text("not a real executable", encoding="utf-8")
            calls = []
            def runner(command, **kwargs):
                calls.append((command, kwargs))
                return SimpleNamespace(returncode=0)
            result = MODULE.run_executable(str(exe), prefix, runner, lambda _: "RUN", lambda _: "/usr/bin/wine")
            self.assertEqual(result, 0)
            self.assertEqual(calls[0][0], ["/usr/bin/wine", str(exe)])
            self.assertEqual(calls[0][1]["cwd"], str(root))
            self.assertEqual(calls[0][1]["env"]["WINEPREFIX"], str(prefix))
            self.assertNotIn("shell", calls[0][1])

    def test_init_rejects_non_directory_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "not-a-directory"
            prefix.write_text("preserve", encoding="utf-8")
            result = MODULE.initialize(prefix, lambda *a, **k: self.fail("must not run"),
                                       lambda _: "CREATE", lambda _: "/usr/bin/wine")
            self.assertEqual(result, 1)
            self.assertEqual(prefix.read_text(encoding="utf-8"), "preserve")

    def test_existing_prefix_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "prefix"
            prefix.mkdir()
            (prefix / "user-data").write_text("preserve", encoding="utf-8")
            result = MODULE.initialize(prefix, lambda *a, **k: self.fail("must not run"),
                                       lambda _: "CREATE", lambda _: "/usr/bin/wineboot")
            self.assertEqual(result, 1)
            self.assertEqual((prefix / "user-data").read_text(encoding="utf-8"), "preserve")

    def test_source_and_overlay_are_identical(self):
        overlay = ROOT / "config/includes.chroot/usr/lib/harpy/winbridge/winbridge.py"
        self.assertEqual(overlay.read_bytes(), (ROOT / "winbridge/winbridge.py").read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
