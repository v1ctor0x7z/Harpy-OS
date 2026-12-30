#!/usr/bin/env python3
"""HPM transaction tests; subprocess calls are mocked and never touch APT."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("harpy_hpm", ROOT / "hpm" / "hpm.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class HpmTests(unittest.TestCase):
    def test_package_name_validation(self):
        self.assertEqual(MODULE.validate_packages(["htop", "python3:amd64"]), ["htop", "python3:amd64"])
        for invalid in ("-oDpkg::Options::=--force", "https://example.invalid/pkg.deb", "../evil", "pkg;touch"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                MODULE.validate_packages([invalid])

    def test_install_requires_simulation_and_exact_confirmation(self):
        calls = []
        def runner(command, **kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=0)
        result = MODULE.transaction("install", ["htop"], runner, lambda prompt: "INSTALL")
        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][:3], ["apt-get", "--simulate", "install"])
        self.assertEqual(calls[1][:3], ["sudo", "apt-get", "install"])
        self.assertIn("htop", calls[1])

    def test_wrong_confirmation_never_executes_transaction(self):
        calls = []
        def runner(command, **kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=0)
        result = MODULE.transaction("remove", ["htop"], runner, lambda prompt: "yes")
        self.assertEqual(result, 1)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1], "--simulate")

    def test_failed_simulation_blocks_transaction(self):
        calls = []
        def runner(command, **kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=100)
        result = MODULE.transaction("install", ["htop"], runner, lambda prompt: self.fail("must not ask"))
        self.assertEqual(result, 1)
        self.assertEqual(len(calls), 1)

    def test_upgrade_uses_apt_dist_upgrade_and_confirmation(self):
        calls = []
        def runner(command, **kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=0)
        result = MODULE.transaction("upgrade", [], runner, lambda prompt: "UPGRADE")
        self.assertEqual(result, 0)
        self.assertEqual(calls[0], ["apt-get", "--simulate", "dist-upgrade"])
        self.assertEqual(calls[1], ["sudo", "apt-get", "dist-upgrade"])

    def test_source_and_overlay_are_identical(self):
        source = ROOT / "hpm/hpm.py"
        overlay = ROOT / "config/includes.chroot/usr/lib/harpy/hpm/hpm.py"
        self.assertEqual(source.read_bytes(), overlay.read_bytes())


    def test_runner_receives_a_real_timeout(self):
        captured = {}
        def runner(command, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(returncode=0)
        self.assertEqual(MODULE._run(["apt-cache", "search", "htop"], runner), 0)
        self.assertEqual(captured["timeout"], MODULE.DEFAULT_COMMAND_TIMEOUT_SECONDS)

    def test_transaction_uses_longer_bounded_timeout_for_simulation_and_apply(self):
        calls = []
        def runner(command, **kwargs):
            calls.append((command, kwargs))
            return SimpleNamespace(returncode=0)
        result = MODULE.transaction("install", ["htop"], runner, lambda prompt: "INSTALL")
        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(
            call_kwargs["timeout"] == MODULE.TRANSACTION_TIMEOUT_SECONDS
            for _command, call_kwargs in calls
        ))

    def test_timeout_expiration_returns_distinct_exit_code(self):
        import subprocess
        def runner(command, **kwargs):
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        self.assertEqual(MODULE._run(["apt-get", "update"], runner, timeout=5), 124)

if __name__ == "__main__":
    unittest.main(verbosity=2)
