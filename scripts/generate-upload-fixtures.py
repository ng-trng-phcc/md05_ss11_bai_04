#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".fixtures"
OUT.mkdir(exist_ok=True)

FIXTURES = {
    "small-avatar.bin": 512 * 1024,
    "failing-avatar.bin": 3 * 1024 * 1024,
    "near-limit-avatar.bin": 9 * 1024 * 1024,
    "oversized-avatar.bin": 11 * 1024 * 1024,
}

def write_fixture(path: Path, size: int) -> str:
    block = bytes(range(256)) * 4096
    remaining = size
    h = hashlib.sha256()
    with path.open("wb") as f:
        while remaining:
            chunk = block[: min(len(block), remaining)]
            f.write(chunk)
            h.update(chunk)
            remaining -= len(chunk)
    return h.hexdigest()

metadata = {}
for name, size in FIXTURES.items():
    path = OUT / name
    sha = write_fixture(path, size)
    metadata[name] = {"size": path.stat().st_size, "sha256": sha}

(OUT / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
print(json.dumps(metadata, indent=2))
