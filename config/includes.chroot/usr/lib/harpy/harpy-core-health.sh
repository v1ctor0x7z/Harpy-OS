#!/bin/bash
# One source of truth for interactive and scheduled checks. No raw mount options.
set -eu
exec /usr/bin/python3 -I /usr/lib/harpy/core.py doctor
