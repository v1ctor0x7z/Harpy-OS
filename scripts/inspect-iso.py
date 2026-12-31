#!/usr/bin/python3
"""Inspect finished media without mounts. Generate a package SBOM from its dpkg database."""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote


def output(*args):
    return subprocess.check_output(args, env={**os.environ, "LC_ALL": "C"})


def source_commit():
    """Return the exact source revision used to build this image."""
    value = os.environ.get("HARPY_SOURCE_COMMIT")
    if value is None or not value.strip():
        repository = Path(__file__).resolve().parents[1]
        try:
            value = subprocess.check_output(
                ["git", "-C", str(repository), "rev-parse", "HEAD"],
                text=True, stderr=subprocess.DEVNULL
            )
        except (OSError, subprocess.CalledProcessError) as exc:
            raise RuntimeError(
                "HARPY_SOURCE_COMMIT is required when the build source has no .git directory."
            ) from exc
    value = value.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("HARPY_SOURCE_COMMIT must be a full 40-character Git commit SHA.")
    return value


def packages(status):
    result = []
    for entry in status.split("\n\n"):
        fields = dict(line.split(": ", 1) for line in entry.splitlines()
                      if ": " in line and not line.startswith((" ", "\t")))
        if fields.get("Status", "").split()[-2:] != ["ok", "installed"]:
            continue
        name, version, arch = (fields[k] for k in ("Package", "Version", "Architecture"))
        purl = f"pkg:deb/debian/{quote(name, safe='')}@{quote(version, safe='')}?arch={arch}"
        result.append({"type": "library", "name": name, "version": version,
                       "bom-ref": purl, "purl": purl})
    return sorted(result, key=lambda item: item["purl"])


def check_boot_catalog(catalog):
    for mode in ("BIOS", "UEFI"):
        if not re.search(r"El Torito boot img\s*:\s*\d+\s+" + mode + r"\s+y\b", catalog):
            raise ValueError(f"Missing bootable El Torito entry: {mode}")


def inspect(iso):
    if not iso.is_file() or not iso.stat().st_size or iso.is_symlink():
        raise ValueError("Expected a non-empty regular ISO")
    with iso.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if Path(str(iso)+".sha256").read_text() != f"{digest}  {iso.name}\n":
        raise ValueError("Checksum mismatch")
    catalog = output("xorriso", "-indev", iso, "-report_el_torito", "plain").decode()
    check_boot_catalog(catalog)
    overlay = Path(__file__).resolve().parents[1] / "config/includes.chroot"
    with tempfile.TemporaryDirectory(dir=iso.parent) as tmp:
        fs = Path(tmp) / "filesystem.squashfs"
        output("xorriso", "-osirrox", "on", "-indev", iso, "-extract",
               "/live/filesystem.squashfs", fs)
        def read_image(path):
            return output("unsquashfs", "-cat", fs, path)
        for path in ("usr/bin/harpyctl", "usr/lib/harpy/core.py", "usr/lib/harpy/boot-test.sh",
                     "usr/lib/harpy/harpy-core-health.sh", "etc/nftables.conf",
                     "usr/lib/systemd/system/harpy-core-health.timer",
                     "usr/lib/systemd/system/harpy-core-health.service",
                     "usr/lib/systemd/system/harpy-boot-test.service",
                     "etc/sysctl.d/70-harpy-baseline.conf", "etc/audit/rules.d/70-harpy-baseline.rules"):
            if read_image(path) != (overlay / path).read_bytes():
                raise ValueError("Missing or changed in image: " + path)
        components = packages(read_image("var/lib/dpkg/status").decode())
    required = {"linux-image-amd64", "live-boot", "live-config", "python3", "network-manager",
                "nftables", "apparmor", "apparmor-utils", "auditd", "systemd-timesyncd", "lightdm"}
    missing = sorted(required - {item["name"] for item in components})
    if missing:
        raise ValueError(f"Core packages missing from image: {missing}")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    source_sha = source_commit()
    bom = {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
           "metadata": {"timestamp": now, "component": {"type": "operating-system",
                        "name": "HARPY OS", "version": (overlay / "usr/share/harpy/version").read_text().strip(),
                        "hashes": [{"alg": "SHA-256", "content": digest}],
                        "properties": [{"name": "harpy:sourceCommit", "value": source_sha}]}},
           "components": components}
    record = {"time_utc": now, "media": iso.name, "bytes": iso.stat().st_size,
              "sha256": digest, "source_commit": source_sha,
              "installed_debs": len(components), "el_torito": catalog,
              "boot_tested_by_inspection": False,
              "tools": output("dpkg-query", "-W", "live-build", "debootstrap", "xorriso",
                              "squashfs-tools").decode().splitlines()}
    for suffix, data in ((".cdx.json", bom), (".build.json", record)):
        Path(str(iso)+suffix).write_text(json.dumps(data, indent=2) + "\n")
    print(f"Media verified: {len(components)} installed Debian packages, SHA-256 {digest}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 scripts/inspect-iso.py FILE.iso")
    inspect(Path(sys.argv[1]).absolute())
