#!/usr/bin/env python3
"""Keep standalone skills usable when only one folder is installed."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs-scaffold/references/文档编写规范.md"
for skill in ("docs-sync", "docs-maintain", "docs-check"):
    path = ROOT / skill / "references" / SOURCE.name
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(SOURCE.read_bytes())

changes = ROOT / "docs-sync/scripts/changes.py"
copy = ROOT / "docs-check/scripts/changes.py"
copy.parent.mkdir(exist_ok=True)
copy.write_bytes(changes.read_bytes())
