#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "winbridge"))
import winbridge_core as wb


class WinbridgeTests(unittest.TestCase):
    def make_pe(self, directory):
        path = Path(directory) / "sample.exe"
        path.write_bytes(b"MZ" + b"\x00" * 128)
        return path

    def test_inspect_pe_without_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            info = wb.inspect_executable(self.make_pe(directory))
            self.assertEqual(info["format"], "PE candidate (MZ signature; not a malware verdict)")
            self.assertFalse(info["execution_performed"])
            self.assertEqual(len(info["sha256"]), 64)

    def test_reject_non_pe_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not-exe.bin"
            path.write_bytes(b"not a windows executable")
            with self.assertRaises(ValueError):
                wb.inspect_executable(path)

    def test_prefix_is_per_application_and_restrictive(self):
        with tempfile.TemporaryDirectory() as directory:
            info = wb.inspect_executable(self.make_pe(directory))
            prefix = wb.create_prefix(info, Path(directory) / "state")
            self.assertTrue(prefix.is_dir())
            self.assertEqual(prefix.parent.name, "prefixes")
            self.assertEqual(prefix.stat().st_mode & 0o777, 0o700)

    def test_execution_requires_explicit_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            info = wb.inspect_executable(self.make_pe(directory))
            with self.assertRaises(PermissionError):
                wb.run_executable(info, Path(directory) / "prefix", confirm=False)

    @patch("winbridge_core.shutil.which", return_value="/usr/bin/wine")
    @patch("winbridge_core.subprocess.run")
    def test_execution_uses_argument_array_and_prefix(self, run_mock, _which):
        with tempfile.TemporaryDirectory() as directory:
            info = wb.inspect_executable(self.make_pe(directory))
            run_mock.return_value.returncode = 0
            self.assertEqual(wb.run_executable(info, Path(directory) / "prefix", confirm=True), 0)
            args, kwargs = run_mock.call_args
            self.assertEqual(args[0], ["/usr/bin/wine", info["path"]])
            self.assertEqual(kwargs["env"]["WINEPREFIX"], str(Path(directory) / "prefix"))


if __name__ == "__main__":
    unittest.main()
