#!/usr/bin/env python3
"""Unit tests for the QEMU/GRUB serial-console boot harness."""
import importlib.util
import json
import socket
import tempfile
import sys
from pathlib import Path
from io import StringIO

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("harpy_test_boot", ROOT / "scripts/test-boot.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load scripts/test-boot.py")
BOOT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BOOT)

EXPECTED = [
    "e", "down", "down", "end", "spc", "c", "o", "n", "s", "o", "l", "e",
    "equal", "t", "t", "y", "shift-s", "0", "comma", "1", "1", "5", "2",
    "0", "0", "ctrl-x",
]
assert BOOT.grub_serial_console_keys() == EXPECTED

try:
    BOOT.grub_serial_console_keys(" invalid\nargument")
except ValueError:
    pass
else:
    raise AssertionError("Unsupported GRUB key characters must be rejected")

sender, receiver = socket.socketpair()
trace = StringIO()
try:
    BOOT.send_grub_serial_console(sender, trace, delay=0)
    sender.shutdown(socket.SHUT_WR)
    commands = receiver.makefile("r", encoding="ascii").read().splitlines()
finally:
    sender.close()
    receiver.close()
assert commands == [f"sendkey {key}" for key in EXPECTED], commands
assert trace.getvalue().count("> sendkey ") == len(EXPECTED)

assert BOOT.grub_screen_detected("GNU GRUB version 2.12")
assert BOOT.grub_screen_detected("Debian Live system")
assert BOOT.grub_screen_detected("This is the Debian live-build menu")
assert not BOOT.grub_screen_detected("UEFI Boot Manager")
assert not BOOT.grub_screen_detected("No bootable device")

sender, receiver = socket.socketpair()
trace = StringIO()
editor_verified = []
try:
    BOOT.send_grub_serial_console(
        sender, trace, delay=0, editor_delay=0,
        after_editor=lambda: editor_verified.append(True)
    )
    sender.shutdown(socket.SHUT_WR)
    commands = receiver.makefile("r", encoding="ascii").read().splitlines()
finally:
    sender.close()
    receiver.close()
assert editor_verified == [True]
assert commands[0] == "sendkey e"
assert commands[1:] == [f"sendkey {key}" for key in EXPECTED[1:]]


class FakeScreenMonitor:
    def __init__(self):
        self.commands = []
        self.responses = []

    def sendall(self, data):
        command = data.decode("utf-8").strip()
        self.commands.append(command)
        if command.startswith("screendump "):
            target = Path(command.split(" ", 1)[1])
            target.write_bytes(b"P6\n4 4\n255\n" + bytes(4 * 4 * 3))
            self.responses.append(f"Wrote image to {target}\n(qemu)".encode())

    def recv(self, size):
        if self.responses:
            return self.responses.pop(0)
        raise socket.timeout()

with tempfile.TemporaryDirectory() as tmp:
    target = Path(tmp) / "screen.ppm"
    monitor = FakeScreenMonitor()
    trace = StringIO()
    assert BOOT.capture_screen(monitor, target, trace)
    assert monitor.commands == [f"screendump {target}"]
    assert target.read_bytes().startswith(b"P6")


required = {
    "firewall.policies", "apparmor.enforced", "audit.enabled", "audit.watches",
    "sysctl.baseline", "timer.enabled", "network.ipv4_route", "journal.persistent",
    "apparmor.kernel_enabled", "NetworkManager.service", "nftables.service", "auditd.service",
    "systemd-timesyncd.service", "harpy-core-health.timer", "release", "root.free",
}
checks = {name: {"ok": True} for name in required}
for mode in BOOT.STATES:
    report = {
        "schema": "harpy.core.v1",
        "scope": "verify",
        "ok": True,
        "firmware": BOOT.FIRMWARE[mode],
        "secure_boot": BOOT.STATES[mode],
        "checks": checks,
    }
    line = BOOT.PREFIX + json.dumps(report).encode("utf-8")
    assert BOOT.validate(line, mode) is True

try:
    BOOT.validate(b"HARPY_BOOT_FAILED", "bios")
except ValueError:
    pass
else:
    raise AssertionError("The explicit guest failure marker must fail validation")

print("[PASS] GRUB serial-console key mapping, monitor sequence, and firmware evidence validation.")
