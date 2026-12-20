#!/usr/bin/env python3
"""Unit tests for HPM; all package-manager calls are mocked."""
import importlib.util, pathlib, unittest
from importlib.machinery import SourceFileLoader
from unittest import mock
SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/bin/hpm"
LOADER = SourceFileLoader("harpy_hpm", str(SCRIPT))
SPEC = importlib.util.spec_from_loader("harpy_hpm", LOADER)
HPM = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(HPM)

class HPMTests(unittest.TestCase):
    @mock.patch.object(HPM.subprocess, "run")
    @mock.patch.object(HPM.os, "geteuid", return_value=0)
    @mock.patch("builtins.input", return_value="HPM")
    def test_install_simulates_then_executes(self, _input, _uid, run):
        run.side_effect = [mock.Mock(returncode=0), mock.Mock(returncode=0)]
        self.assertEqual(HPM.package_action("install", ["curl"]), 0)
        self.assertEqual(run.call_args_list[0].args[0], ["apt-get", "--simulate", "install", "curl"])
        self.assertEqual(run.call_args_list[1].args[0], ["apt-get", "--yes", "install", "curl"])
        self.assertFalse(run.call_args_list[0].kwargs.get("shell", False))

    @mock.patch.object(HPM.subprocess, "run")
    @mock.patch.object(HPM.os, "geteuid", return_value=0)
    @mock.patch("builtins.input", return_value="no")
    def test_cancel_never_runs_real_install(self, _input, _uid, run):
        run.return_value = mock.Mock(returncode=0)
        self.assertEqual(HPM.package_action("install", ["curl"]), 1)
        run.assert_called_once()

    @mock.patch.object(HPM.os, "geteuid", return_value=1000)
    def test_mutations_require_root(self, _uid):
        with self.assertRaises(HPM.HPMError): HPM.require_root()

    def test_package_name_validation(self):
        for value in ("-y", "curl;id", "curl && id", "../curl", ""):
            with self.subTest(value=value), self.assertRaises(HPM.HPMError): HPM.validate_package(value)
        for value in ("curl", "libssl3t64", "linux-image-amd64", "libc6:amd64"):
            self.assertEqual(HPM.validate_package(value), value)

    @mock.patch.object(HPM, "run", return_value=0)
    def test_search_uses_single_argument(self, run):
        self.assertEqual(HPM.do_search("text editor"), 0)
        self.assertEqual(run.call_args.args[0], ["apt-cache", "search", "text editor"])

    @mock.patch.object(HPM, "run", return_value=0)
    def test_show_uses_single_argument(self, run):
        self.assertEqual(HPM.do_show("curl"), 0)
        self.assertEqual(run.call_args.args[0], ["apt-cache", "show", "curl"])

    def test_cli_subcommands(self):
        p = HPM.build_parser()
        cases = {"install":["install","curl"], "remove":["remove","curl"], "search":["search","query"],
                 "show":["show","curl"], "list":["list"], "update":["update"], "upgrade":["upgrade"],
                 "doctor":["doctor"], "repo":["repo","status"]}
        for expected, argv in cases.items():
            with self.subTest(expected=expected):
                self.assertEqual(p.parse_args(argv).command, expected)

if __name__ == "__main__":
    unittest.main(verbosity=2)
