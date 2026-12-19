# Development Workflow

## Current host plan
Windows 10 Home is the development host; Debian on WSL2 is the initial Linux build environment. WSL2 is suitable for source development and many build tasks, but it does not replace final UEFI, Secure Boot, driver, or hardware testing on a virtual machine or physical computer.

## First diagnostic
From the Debian WSL2 terminal, run:

```bash
bash scripts/harpy-doctor.sh
```

If the repository has not yet been cloned into WSL2, clone it first and run the script from the repository directory.

## Safety
The diagnostic script is read-only. Do not run partitioning, formatting, bootloader installation, or disk-erasure commands as part of initial environment setup.

## Build policy
Before adding a package to the ISO:
1. Confirm it exists in the selected Debian Stable repositories.
2. Confirm license and redistribution terms.
3. Check dependencies and maintenance status.
4. Verify package signatures through APT.
5. Add a documented test for its intended use.
