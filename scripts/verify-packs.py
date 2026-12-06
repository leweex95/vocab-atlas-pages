"""Reject incomplete or undiscoverable language packs before Pages deployment."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
index = json.loads((root / "index.json").read_text(encoding="utf-8"))
assert index["schema_version"] == 1, "Unsupported index schema"
items = index["packs"]
ids = [item["language_id"] for item in items]
assert len(ids) == len(set(ids)) and ids, "Duplicate or empty language index"
installed = {p.name for p in root.iterdir() if p.is_dir() and (p / "manifest.json").is_file()}
assert set(ids) == installed, f"Discovery index mismatch: unregistered={installed-set(ids)}, missing={set(ids)-installed}"
for item in items:
    lang = item["language_id"]
    assert item["manifest"] == f"{lang}/manifest.json", f"Invalid manifest location: {lang}"
    directory = root / lang
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["language_id"] == lang and manifest["schema_version"] == 1
    for name in ("entries", "clusters", "neighbors", "sources"):
        assert name in manifest["assets"], f"{lang}: missing {name}"
    for name, asset in manifest["assets"].items():
        assert asset["path"] == f"{name}.json", f"{lang}: invalid asset path"
        actual = hashlib.sha256((directory / asset["path"]).read_bytes()).hexdigest()
        assert actual == asset["sha256"], f"{lang}: checksum mismatch for {name}"
    entries = json.loads((directory / "entries.json").read_text(encoding="utf-8"))
    assert len(entries) == manifest["entry_count"], f"{lang}: entry count mismatch"
    if lang != "qaa":
        assert "synthetic" not in manifest["pack_version"].lower(), f"{lang}: synthetic production pack"
        assert any(e.get("cefr_level") and not e.get("canonical_id") for e in entries), f"{lang}: no classified map entries"
    print(f"{lang}: {len(entries)} entries; {len(manifest['assets'])} asset checksums verified")
