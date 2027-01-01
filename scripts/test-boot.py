#!/usr/bin/python3
"""Diskless QEMU tests for HARPY Live. A boot is successful only on guest evidence."""
import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

STATES = {"bios": "unknown", "uefi": "disabled", "secure": "enabled"}
FIRMWARE = {"bios": "legacy-or-unknown", "uefi": "uefi", "secure": "uefi"}
PREFIX = b"HARPY_BOOT_REPORT "
GRUB_SERIAL_ARGUMENT = " console=ttyS0,115200"
GRUB_CHARACTER_KEYS = {" ": "spc", "=": "equal", ",": "comma"}


def grub_serial_console_keys(argument=GRUB_SERIAL_ARGUMENT):
    """Build the QEMU monitor key sequence for the selected GRUB entry."""
    keys = ["e", "down", "down", "end"]
    for character in argument:
        if character in GRUB_CHARACTER_KEYS:
            keys.append(GRUB_CHARACTER_KEYS[character])
        elif character.isupper():
            keys.append("shift-" + character.lower())
        elif character.islower() or character.isdigit():
            keys.append(character)
        else:
            raise ValueError(f"Unsupported GRUB key character: {character!r}")
    keys.append("ctrl-x")
    return keys


def grub_screen_detected(text):
    """Return true only when OCR identifies a Debian/GRUB boot editor."""
    normalized = " ".join(str(text).casefold().split())
    return any(marker in normalized for marker in ("gnu grub", "live system", "live-build", "debian"))


def recognize_grub_screen(image, trace):
    """Require OCR evidence that the GRUB editor is actually visible."""
    try:
        result = subprocess.run(
            ["tesseract", str(image), "stdout"], stdin=subprocess.DEVNULL,
            capture_output=True, text=True, errors="replace", timeout=30, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Could not inspect GRUB screenshot with Tesseract: {exc}") from exc
    trace.write("GRUB editor OCR:\n")
    trace.write(result.stdout or "(no text recognized)\n")
    if result.stderr:
        trace.write("Tesseract stderr: " + result.stderr.strip() + "\n")
    trace.flush()
    if result.returncode != 0 or not grub_screen_detected(result.stdout):
        raise RuntimeError(
            f"GRUB editor was not identified in {image}; refusing to send boot-edit keys."
        )
    return result.stdout


def send_grub_serial_console(monitor, trace, delay=0.2, after_editor=None, editor_delay=2):
    """Open the default GRUB entry, verify its editor, append serial console, and boot."""
    for index, key in enumerate(grub_serial_console_keys()):
        command = f"sendkey {key}"
        trace.write(f"> {command}\n")
        trace.flush()
        monitor.sendall(command.encode("ascii") + b"\n")
        if index == 0 and after_editor is not None:
            if editor_delay:
                time.sleep(editor_delay)
            after_editor()
        elif index > 0 and delay:
            time.sleep(delay)


def connect_monitor(path, vm, trace, timeout=15):
    """Connect to QEMU's private Unix monitor socket."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if vm.poll() is not None:
            raise RuntimeError("QEMU exited before its monitor became available.")
        monitor = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            monitor.connect(str(path))
            monitor.settimeout(0.2)
            trace.write("Connected to QEMU monitor.\n")
            while True:
                try:
                    data = monitor.recv(4096)
                except socket.timeout:
                    break
                if not data:
                    break
                trace.write(data.decode("utf-8", "replace"))
            trace.flush()
            return monitor
        except OSError:
            monitor.close()
            time.sleep(0.1)
    raise TimeoutError(f"QEMU monitor did not become available: {path}")


def capture_screen(monitor, target, trace, timeout=5):
    """Best-effort QEMU framebuffer capture for firmware/GRUB diagnosis."""
    target.parent.mkdir(parents=True, exist_ok=True)
    command = f"screendump {target}"
    trace.write(f"> {command}\n")
    trace.flush()
    try:
        monitor.sendall(command.encode("utf-8") + b"\n")
    except OSError as exc:
        trace.write(f"Screen capture command failed: {exc}\n")
        return False
    deadline = time.monotonic() + timeout
    response = bytearray()
    while time.monotonic() < deadline:
        try:
            chunk = monitor.recv(4096)
        except socket.timeout:
            if response:
                break
            continue
        except OSError as exc:
            trace.write(f"Screen capture response failed: {exc}\n")
            break
        if not chunk:
            break
        response.extend(chunk)
        if b"Wrote image to" in response or b"Error" in response:
            break
    if response:
        trace.write(response.decode("utf-8", "replace"))
        if not response.endswith(b"\n"):
            trace.write("\n")
    trace.flush()
    if target.is_file() and not target.is_symlink() and target.stat().st_size > 32:
        trace.write(f"Captured QEMU screen: {target.name} ({target.stat().st_size} bytes)\n")
        trace.flush()
        return True
    trace.write(f"QEMU screen capture unavailable: {target.name}\n")
    trace.flush()
    return False


def validate(line, mode):
    if line == b"HARPY_BOOT_FAILED":
        raise ValueError("HARPY Live test failed. Check the serial log.")
    if not line.startswith(PREFIX):
        return False
    data = json.loads(line[len(PREFIX):])
    checks = data.get("checks", {})
    required = {"firewall.policies", "apparmor.enforced", "audit.enabled", "audit.watches",
                "sysctl.baseline", "timer.enabled", "network.ipv4_route", "journal.persistent",
                "apparmor.kernel_enabled", "NetworkManager.service", "nftables.service",
                "auditd.service", "systemd-timesyncd.service", "harpy-core-health.timer",
                "release", "root.free"}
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
    monitor_log = log_dir / f"boot-{mode}-monitor.log"
    accel = "kvm" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "tcg"
    with tempfile.TemporaryDirectory() as work, serial.open("wb") as log, monitor_log.open("w") as trace:
        machine = f"q35,accel={accel},smm=on" if uefi else f"pc,accel={accel}"
        command = ["qemu-system-x86_64", "-name", f"harpy-boot-{mode}",
                   "-machine", machine, "-cpu", "host" if accel == "kvm" else "max",
                   "-m", "4096", "-smp", "2"]
        if secure:
            command += ["-global", "driver=cfi.pflash01,property=secure,value=on"]
        if uefi:
            variables = Path(work) / "vars.fd"
            shutil.copyfile(template, variables)
            command += [
                "-drive", f"if=pflash,format=raw,readonly=on,file={str(code).replace(',', ',,')}",
                "-drive", f"if=pflash,format=raw,file={str(variables).replace(',', ',,')}",
            ]
        monitor_path = Path(work) / "monitor.sock"
        command += ["-smbios", "type=1,product=HARPY-Core-Test",
                    "-drive", "media=cdrom,readonly=on,format=raw,file="+str(iso).replace(",", ",,"),
                    "-boot", "order=d", "-nic", "user,restrict=on,model=virtio-net-pci",
                    "-display", "vnc=127.0.0.1:1",
                    "-monitor", f"unix:{monitor_path},server=on,wait=off",
                    "-no-reboot", "-serial", "stdio"]
        log.write(f"mode={mode} accelerator={accel} sha256={digest}\n".encode())
        log.write(subprocess.check_output(["qemu-system-x86_64", "--version"]))
        log.flush()
        trace.write(f"mode={mode} accelerator={accel} monitor={monitor_path}\n")
        trace.write("QEMU display is loopback-only; boot interaction uses the private monitor socket.\n")
        trace.flush()
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log) as vm:
            monitor = None
            try:
                monitor = connect_monitor(monitor_path, vm, trace)
                if not shutil.which("tesseract"):
                    raise RuntimeError("tesseract-ocr is required to validate the GRUB screen.")

                # Match the historical, working OVMF interaction: allow firmware
                # to reach GRUB, capture the initial display, then prove the editor
                # is visible before injecting the remaining boot arguments.
                time.sleep(1)
                time.sleep(4)
                capture_screen(monitor, log_dir / f"boot-{mode}-before-grub.ppm", trace)
                time.sleep(1)

                def confirm_grub_editor():
                    editor = log_dir / f"boot-{mode}-grub-editor.ppm"
                    if not capture_screen(monitor, editor, trace):
                        raise RuntimeError(f"Could not capture GRUB editor screenshot: {editor}")
                    recognize_grub_screen(editor, trace)

                trace.write("Sending GRUB edit sequence for console=ttyS0,115200.\n")
                trace.flush()
                send_grub_serial_console(monitor, trace, after_editor=confirm_grub_editor)
                time.sleep(1)
                capture_screen(monitor, log_dir / f"boot-{mode}-after-grub.ppm", trace)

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
                if monitor is not None:
                    capture_screen(monitor, log_dir / f"boot-{mode}-timeout.ppm", trace)
                raise TimeoutError(
                    f"No valid guest evidence after {timeout}s. "
                    f"See serial log {serial} and monitor log {monitor_log}"
                )
            finally:
                if monitor is not None:
                    monitor.close()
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
