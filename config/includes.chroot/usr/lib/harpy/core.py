#!/usr/bin/python3
"""Local HARPY CORE observations. No configuration edits or network requests."""
import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

SERVICES = ("NetworkManager.service", "nftables.service", "auditd.service",
            "systemd-timesyncd.service", "harpy-core-health.timer")
TOOLS = ("ip", "nft", "aa-status", "auditctl", "findmnt", "lsblk", "nmcli")
EFI_GUID = "8be4df61-93ca-11d2-aa0d-00e098032b8c"
BIN_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"


def probe(*args):
    try:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, errors="replace", timeout=6,
                                env={"PATH": BIN_PATH, "LC_ALL": "C", "SYSTEMD_PAGER": "cat"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def systemctl_probe(*args):
    """Read systemd state from the root-only verify path.

    systemctl is-active returns exit status 3 for inactive/failed units and
    is-enabled returns non-zero for disabled/static units. Preserve stdout so
    verify can report the actual state. Preserve stderr only when no state
    was returned. The DynamicUser doctor deliberately does not call systemctl.
    """
    try:
        result = subprocess.run(
            ("systemctl", *args), stdin=subprocess.DEVNULL, capture_output=True,
            text=True, errors="replace", timeout=6,
            env={"PATH": BIN_PATH, "LC_ALL": "C", "SYSTEMD_PAGER": "cat"}
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    output = result.stdout.strip()
    if output:
        return output
    error = result.stderr.strip()
    return f"systemctl error: {error}" if error else None


def read(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None


def apparmor_kernel_enabled(root):
    """Check the AppArmor LSM flag without relying on its Live-skipped unit."""
    return read(root / "sys/module/apparmor/parameters/enabled") in {"Y", "y", "1"}


def firmware(root):
    efi = root / "sys/firmware/efi"
    if not efi.is_dir():
        return {"firmware": "legacy-or-unknown", "secure_boot": "unknown"}
    flags = {}
    for name in ("SecureBoot", "SetupMode"):
        try:
            data = (efi / "efivars" / f"{name}-{EFI_GUID}").read_bytes()
            if len(data) == 5:
                flags[name] = data[4]  # efivarfs prefixes four attribute bytes
        except OSError:
            pass
    state = "unknown"
    if flags.get("SecureBoot") == 0:
        state = "disabled"
    elif flags == {"SecureBoot": 1, "SetupMode": 0}:
        state = "enabled"
    return {"firmware": "uefi", "secure_boot": state}


def firewall_ok(output):
    try:
        entries = json.loads(output)["nftables"]
        policies = {}
        for item in entries:
            chain = item.get("chain", {})
            if (chain.get("family") == "inet" and chain.get("table") == "harpy_filter"
                    and chain.get("type") == "filter" and chain.get("hook")):
                if chain["hook"] in policies:
                    return False
                policies[chain["hook"]] = chain["policy"]
        return policies == {"input": "drop", "forward": "drop", "output": "accept"}
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def inspect(root=Path("/"), *, deep=False, run=probe):
    checks = {}

    def check(key, passed, detail=""):
        checks[key] = {"ok": bool(passed), "detail": detail}

    release = read(root / "usr/share/harpy/version")
    check("release", release and re.fullmatch(r"[0-9a-zA-Z.+-]+", release))
    apparmor_state = read(root / "sys/module/apparmor/parameters/enabled")
    check("apparmor.kernel_enabled", apparmor_kernel_enabled(root),
          apparmor_state or "unavailable")
    for cmd in TOOLS:
        check("command." + cmd, shutil.which(cmd, path=BIN_PATH))
    try:
        disk = shutil.disk_usage(root)
        pct = 100 * disk.free / disk.total if disk.total else 0
        check("root.free", pct >= 5, f"{pct:.2f}%")
    except OSError:
        check("root.free", False)

    if deep:
        # This mode is root-only. The DynamicUser health service cannot use
        # PID 1's private manager socket, so doctor never queries systemctl.
        for unit in SERVICES:
            active = systemctl_probe("is-active", unit)
            check(unit, active == "active", active or "inactive/unavailable")
        enabled = systemctl_probe("is-enabled", "harpy-core-health.timer")
        check("timer.enabled", enabled == "enabled", enabled or "unavailable")

        nft = run("nft", "-j", "list", "table", "inet", "harpy_filter")
        check("firewall.policies", firewall_ok(nft))
        enforced = run("aa-status", "--enforced")
        check("apparmor.enforced", enforced and enforced.isdecimal() and int(enforced) > 0,
              enforced or "unavailable")
        audit = run("auditctl", "-s") or ""
        check("audit.enabled", re.search(r"(?m)^enabled\s+[12]\s*$", audit))
        rules = run("auditctl", "-l") or ""
        expected = read(root / "etc/audit/rules.d/70-harpy-baseline.rules") or ""
        watches = re.findall(r"(?m)^-w (\S+) -p wa -k (\S+)", expected)
        check("audit.watches", watches and all(
            any((path.rstrip("/") in line.split() or path in line.split()) and
                (key in line.split() or "key=" + key in line.split()) and "-p wa" in line
                for line in rules.splitlines())
            for path, key in watches))
        defaults = read(root / "etc/sysctl.d/70-harpy-baseline.conf") or ""
        targets = re.findall(r"(?m)^([a-z0-9_.]+)\s*=\s*(\d+)\s*$", defaults)
        drift = [key for key, value in targets
                 if read(root / "proc/sys" / key.replace(".", "/")) != value]
        check("sysctl.baseline", targets and not drift, ", ".join(drift))
        journal = root / "var/log/journal"
        check("journal.persistent", any(journal.glob("*/system.journal")))
        route = run("ip", "-4", "route", "show", "default") or ""
        check("network.ipv4_route", route.startswith("default "), "rota padrão IPv4")
    return {"schema": "harpy.core.v1", "version": release or "unknown",
            "scope": "verify" if deep else "doctor", **firmware(root),
            "ok": all(item["ok"] for item in checks.values()), "checks": checks}


def main():
    parser = argparse.ArgumentParser(prog="harpyctl")
    parser.add_argument("mode", choices=("doctor", "verify", "boot"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.mode == "boot":
        info = firmware(Path("/"))
        if args.json:
            print(json.dumps(info))
        else:
            print("Firmware:", info["firmware"], "| Secure Boot:", info["secure_boot"])
        return 0
    if args.mode == "verify" and os.geteuid() != 0:
        error = "Verificação completa requer privilégios. Use sudo harpyctl verify ou harpyctl doctor."
        print(json.dumps({"ok": False, "error": error}) if args.json else error)
        return 2
    report = inspect(deep=args.mode == "verify")
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print("HARPY CORE", report["version"], "|", report["firmware"],
              "| Secure Boot:", report["secure_boot"])
        for key, item in report["checks"].items():
            print("[OK]" if item["ok"] else "[FALHA]", key, item["detail"])
        if not report["ok"]:
            print("Consulte harpyctl recovery para orientações.")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
