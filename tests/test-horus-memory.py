#!/usr/bin/env python3
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_memory.py"
spec = importlib.util.spec_from_file_location("horus_memory", MODULE)
horus_memory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(horus_memory)
MemoryStore = horus_memory.MemoryStore
