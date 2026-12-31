#!/usr/bin/python3
"""Diskless QEMU tests for HARPY Live. A boot is successful only on guest evidence."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

STATES = {"bios": "unknown", "uefi": "disabled", "secure": "enabled"}
FIRMWARE = {"bios": "legacy-or-unknown", "uefi": "uefi", "secure": "uefi"}
PREFIX = b"HARPY_BOOT_REPORT "


def validate(line, mode):
    if line == b"HARPY_BOOT_FAILED":
        raise ValueError("HARPY Live test failed. Check the serial log.")
    if not line.startswith(PREFIX):
        return False
    data = json.loads(line[len(PREFIX):])
    checks = data.get("checks", {})
    required = {"firewall.policies", "apparmor.enforced", "audit.enabled", "audit.watches",
                "sysctl.baseline", "timer.enabled", "network.ipv4_route", "journal.persistent",
                "NetworkManager.service", "nftables.service", "apparmor.service", "auditd.service",
                "systemd-timesyncd.service", "harpy-core-health.timer", "release", "root.free"}
    if (data.get("schema") != "harpy.core.v1" or data.get("scope") != "verify"
            or data.get("ok") is not True or data.get("firmware") != FIRMWARE[mode]
            or data.get("secure_boot") != STATES[mode] or not required <= checks.keys()
            or not all(item.get("ok") is True for item in checks.values())):
        raise ValueError("Invalid VM evidence, failed checks or unexpected Secure Boot state")
    return True


def boot(iso, mode, timeout, firmware, log_dir):
    if os.geteuid() == 0:
        raise SystemExit("Run QEMU as an unprivileged user.")
    secure = mode == "secure"
    uefi = mode in {"uefi", "secure"}
    code = firmware / ("OVMF_CODE_4M.secboot.fd" if secure else "OVMF_CODE_4M.fd")
    template = firmware / ("OVMF_VARS_4M.ms.fd" if secure else "OVMF_VARS_4M.fd")
    if uefi and (not code.is_file() or not template.is_file()):
        raise SystemExit(f"Missing OVMF files: {code}, {template}")
    if not iso.is_file() or iso.is_symlink() or not iso.stat().st_size:
        raise SystemExit("Expected a regular ISO file")
    with iso.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if Path(str(iso)+".sha256").read_text() != f"{digest}  {iso.name}\n":
        raise SystemExit("ISO checksum mismatch")
    log_dir.mkdir(parents=True, exist_ok=True)
    serial = log_dir / f"boot-{mode}.log"
    accel = "kvm" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "tcg"
    with tempfile.TemporaryDirectory() as work, serial.open("wb") as log:
        machine = f"q35,accel={accel},smm=on" if uefi else f"pc,accel={accel}"
        command = ["qemu-system-x86_64", "-machine", machine,
                   "-cpu", "host" if accel == "kvm" else "max", "-m", "4096", "-smp", "2"]
        if secure:
            command += ["-global", "driver=cfi.pflash01,property=secure,value=on"]
        if uefi:
            variables = Path(work) / "vars.fd"
            shutil.copyfile(template, variables)
            command += [
                "-drive", f"if=pflash,format=raw,readonly=on,file={str(code).replace(',', ',,')}",
                "-drive", f"if=pflash,format=raw,file={str(variables).replace(',', ',,')}",
            ]
        command += ["-smbios", "type=1,product=HARPY-Core-Test",
                    "-drive", "media=cdrom,readonly=on,format=raw,file="+str(iso).replace(",", ",,"),
                    "-boot", "d", "-nic", "user,restrict=on,model=virtio-net-pci",
                    "-display", "none", "-monitor", "none", "-no-reboot", "-serial", "stdio"]
        log.write(f"mode={mode} accelerator={accel} sha256={digest}\n".encode())
        log.write(subprocess.check_output(["qemu-system-x86_64", "--version"]))
        log.flush()
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log) as vm:
            try:
                deadline = time.monotonic() + timeout
                with serial.open("rb") as reader:
                    while time.monotonic() < deadline:
                        pos = reader.tell()
                        line = reader.readline()
                        if line.endswith(b"\n"):
                            if validate(line.strip(), mode):
                                print(f"PASS {mode} — {serial}")
                                return
                        elif vm.poll() is not None:
                            raise RuntimeError(f"QEMU exited without a report. See {serial}")
                        else:
                            reader.seek(pos)
                            time.sleep(0.25)
                raise TimeoutError(f"No valid guest evidence after {timeout}s. See {serial}")
            finally:
                if vm.poll() is None:
                    vm.terminate()
                    try:
                        vm.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        vm.kill()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("mode", choices=STATES)
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--firmware", type=Path, default=Path("/usr/share/OVMF"))
    parser.add_argument("--logs", type=Path, default=Path("logs"))
    args = parser.parse_args()
    boot(args.iso.absolute(), args.mode, args.timeout, args.firmware.absolute(), args.logs)
