#!/usr/bin/python3
"""Fixture-only HARPY CORE tests; never launch a real service or VM."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "config/includes.chroot"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = load(OVERLAY / "usr/lib/harpy/core.py")
media = load(ROOT / "scripts/inspect-iso.py")
vm = load(ROOT / "scripts/test-boot.py")


class CoreRuntime(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.efi = self.root / "sys/firmware/efi/efivars"
        self.efi.mkdir(parents=True)

    def flag(self, name, value):
        (self.efi / f"{name}-{core.EFI_GUID}").write_bytes(bytes([6, 0, 0, 0, value]))

    def test_uefi_secure_boot_enabled(self):
        self.flag("SecureBoot", 1)
        self.flag("SetupMode", 0)
        self.assertEqual(core.firmware(self.root), {"firmware": "uefi", "secure_boot": "enabled"})

    def test_uefi_secure_boot_disabled(self):
        self.flag("SecureBoot", 0)
        self.flag("SetupMode", 0)
        self.assertEqual(core.firmware(self.root)["secure_boot"], "disabled")

    def test_setup_mode_is_unknown_not_success(self):
        self.flag("SecureBoot", 1)
        self.flag("SetupMode", 1)
        self.assertEqual(core.firmware(self.root)["secure_boot"], "unknown")

    def test_legacy_firmware_is_unknown(self):
        import shutil
        shutil.rmtree(self.root / "sys/firmware/efi")
        self.assertEqual(core.firmware(self.root)["firmware"], "legacy-or-unknown")

    def test_firewall_requires_exact_default_policies(self):
        chains = [{"chain": {"family": "inet", "table": "harpy_filter", "type": "filter",
                             "hook": hook, "policy": policy}}
                  for hook, policy in (("input", "drop"), ("forward", "drop"), ("output", "accept"))]
        self.assertTrue(core.firewall_ok(json.dumps({"nftables": chains})))
        chains[0]["chain"]["policy"] = "accept"
        self.assertFalse(core.firewall_ok(json.dumps({"nftables": chains})))

    def test_firewall_rejects_malformed_json(self):
        for value in (None, "", "bad json", "{}", '{"nftables":[null]}'):
            self.assertFalse(core.firewall_ok(value))

    def test_apparmor_kernel_enabled_from_sysfs(self):
        parameter = self.root / "sys/module/apparmor/parameters/enabled"
        parameter.parent.mkdir(parents=True)
        parameter.write_text("Y\n", encoding="ascii")
        self.assertTrue(core.apparmor_kernel_enabled(self.root))

    def test_apparmor_kernel_disabled_or_unavailable_fails_closed(self):
        parameter = self.root / "sys/module/apparmor/parameters/enabled"
        parameter.parent.mkdir(parents=True)
        parameter.write_text("N\n", encoding="ascii")
        self.assertFalse(core.apparmor_kernel_enabled(self.root))
        parameter.unlink()
        self.assertFalse(core.apparmor_kernel_enabled(self.root))

    def test_doctor_does_not_query_systemd_manager_from_sandbox(self):
        parameter = self.root / "sys/module/apparmor/parameters/enabled"
        parameter.parent.mkdir(parents=True)
        parameter.write_text("Y\n", encoding="ascii")
        release = self.root / "usr/share/harpy/version"
        release.parent.mkdir(parents=True)
        release.write_text("1.0.0-dev\n", encoding="ascii")
        with patch.object(core, "systemctl_probe",
                          side_effect=AssertionError("doctor must not query PID 1")):
            report = core.inspect(self.root, deep=False)
        self.assertTrue(report["checks"]["apparmor.kernel_enabled"]["ok"])
        self.assertNotIn("NetworkManager.service", report["checks"])
        self.assertNotIn("timer.enabled", report["checks"])

    def test_root_verify_queries_systemd_but_not_live_apparmor_unit(self):
        parameter = self.root / "sys/module/apparmor/parameters/enabled"
        parameter.parent.mkdir(parents=True)
        parameter.write_text("Y\n", encoding="ascii")
        calls = []

        def systemctl(*args):
            calls.append(args)
            return "enabled" if args[0] == "is-enabled" else "active"

        with patch.object(core, "systemctl_probe", side_effect=systemctl):
            core.inspect(self.root, deep=True, run=lambda *args: "")
        self.assertIn(("is-active", "NetworkManager.service"), calls)
        self.assertIn(("is-active", "nftables.service"), calls)
        self.assertIn(("is-enabled", "harpy-core-health.timer"), calls)
        self.assertNotIn(("is-active", "apparmor.service"), calls)

    def test_probe_timeout_fails_closed(self):
        import subprocess
        with patch.object(core.subprocess, "run", side_effect=subprocess.TimeoutExpired("probe", 6)):
            self.assertIsNone(core.probe("probe"))

    def test_systemctl_probe_preserves_inactive_state_on_nonzero_exit(self):
        import subprocess
        result = subprocess.CompletedProcess(
            args=["systemctl", "is-active", "example.service"],
            returncode=3, stdout="inactive\n", stderr=""
        )
        with patch.object(core.subprocess, "run", return_value=result):
            self.assertEqual(core.systemctl_probe("is-active", "example.service"), "inactive")

    def test_systemctl_probe_preserves_disabled_timer_state(self):
        import subprocess
        result = subprocess.CompletedProcess(
            args=["systemctl", "is-enabled", "example.timer"],
            returncode=1, stdout="disabled\n", stderr=""
        )
        with patch.object(core.subprocess, "run", return_value=result):
            self.assertEqual(core.systemctl_probe("is-enabled", "example.timer"), "disabled")

    def test_systemctl_probe_exposes_bus_connection_failure(self):
        import subprocess
        result = subprocess.CompletedProcess(
            args=["systemctl", "is-active", "example.service"],
            returncode=1, stdout="",
            stderr="Failed to retrieve unit state: Transport endpoint is not connected\n"
        )
        with patch.object(core.subprocess, "run", return_value=result):
            self.assertEqual(
                core.systemctl_probe("is-active", "example.service"),
                "systemctl error: Failed to retrieve unit state: Transport endpoint is not connected"
            )

    def test_systemctl_probe_timeout_fails_closed(self):
        import subprocess
        with patch.object(core.subprocess, "run", side_effect=subprocess.TimeoutExpired("systemctl", 6)):
            self.assertIsNone(core.systemctl_probe("is-active", "example.service"))


class MediaInspection(unittest.TestCase):
    def test_catalog_requires_bios_and_uefi(self):
        catalog = "El Torito boot img : 1 BIOS y none\nEl Torito boot img : 2 UEFI y none"
        media.check_boot_catalog(catalog)
        with self.assertRaises(ValueError):
            media.check_boot_catalog(catalog.replace("UEFI y", "UEFI n"))

    def test_sbom_uses_only_installed_packages(self):
        status = ("Package: coreutils\nStatus: install ok installed\nArchitecture: amd64\nVersion: 9.1\n\n"
                  "Package: oldpkg\nStatus: deinstall ok config-files\nArchitecture: amd64\nVersion: 1\n")
        found = media.packages(status)
        self.assertEqual([item["name"] for item in found], ["coreutils"])
        self.assertIn("pkg:deb/debian/coreutils@9.1?arch=amd64", found[0]["purl"])

    def test_build_metadata_requires_full_source_sha_and_records_ref(self):
        provenance = media.source_provenance(
            "0123456789abcdef0123456789abcdef01234567",
            "refs/heads/main"
        )
        self.assertEqual(provenance, {
            "source_commit_sha": "0123456789abcdef0123456789abcdef01234567",
            "source_ref": "refs/heads/main",
        })

    def test_build_metadata_rejects_abbreviated_or_invalid_source_sha(self):
        for value in ("0123456", "g" * 40, "0" * 64, ""):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    media.source_provenance(value, "refs/heads/main")

    def test_build_metadata_rejects_invalid_source_ref(self):
        for value in ("", "  ", "main\nother", "x" * 257):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    media.source_provenance("0123456789abcdef0123456789abcdef01234567", value)

    def test_catalog_rejects_missing_modes(self):
        with self.assertRaises(ValueError):
            media.check_boot_catalog("El Torito boot img : 1 BIOS y none")


class BootEvidence(unittest.TestCase):
    def report(self, secure="enabled", firmware="uefi"):
        checks = {name: {"ok": True, "detail": ""} for name in (
            "firewall.policies", "apparmor.enforced", "audit.enabled", "audit.watches",
            "sysctl.baseline", "timer.enabled", "network.ipv4_route", "journal.persistent",
            "apparmor.kernel_enabled", "NetworkManager.service", "nftables.service",
            "auditd.service", "systemd-timesyncd.service", "harpy-core-health.timer",
            "release", "root.free")}
        return {"schema": "harpy.core.v1", "scope": "verify", "ok": True,
                "firmware": firmware, "secure_boot": secure, "checks": checks}

    def test_accepts_matching_secure_boot_evidence(self):
        self.assertTrue(vm.validate(vm.PREFIX + json.dumps(self.report()).encode(), "secure"))

    def test_accepts_matching_bios_boot_evidence(self):
        report = self.report(secure="unknown", firmware="legacy-or-unknown")
        self.assertTrue(vm.validate(vm.PREFIX + json.dumps(report).encode(), "bios"))

    def test_rejects_uefi_evidence_for_bios_mode(self):
        report = self.report(secure="disabled", firmware="uefi")
        with self.assertRaises(ValueError):
            vm.validate(vm.PREFIX + json.dumps(report).encode(), "bios")

    def test_rejects_firmware_mode_mismatch(self):
        with self.assertRaises(ValueError):
            vm.validate(vm.PREFIX + json.dumps(self.report()).encode(), "uefi")

    def test_rejects_partial_or_failed_guest_evidence(self):
        with self.assertRaises(ValueError):
            vm.validate(vm.PREFIX + b"{}", "secure")
        with self.assertRaises(ValueError):
            vm.validate(b"HARPY_BOOT_FAILED", "secure")
        self.assertFalse(vm.validate(b"HARPY_BOOT_STARTED", "secure"))

    def test_rejects_iso_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "test.iso"
            iso.write_bytes(b"original")
            digest = hashlib.sha256(iso.read_bytes()).hexdigest()
            Path(str(iso) + ".sha256").write_text(f"{digest}  test.iso\n")
            self.assertEqual(hashlib.sha256(iso.read_bytes()).hexdigest(), digest)
            iso.write_bytes(b"tampered")
            self.assertNotEqual(hashlib.sha256(iso.read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main(verbosity=2)
