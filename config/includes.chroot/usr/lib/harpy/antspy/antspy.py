#!/usr/bin/python3
"""Installed ANTSPY module; source of truth is antspy/antspy.py."""
from pathlib import Path
import runpy

SOURCE = Path("/usr/lib/harpy/antspy/antspy.py")
runpy.run_path(str(SOURCE), run_name="__main__")
