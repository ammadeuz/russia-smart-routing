"""Install a verified candidate in the runner checkout for one atomic Git commit."""
import json
import shutil
import sys
from pathlib import Path

candidate, public = map(Path, sys.argv[1:])


def payload(path):
    doc = json.loads((path / "manifest.json").read_text())
    doc.pop("built_at")
    return doc


def stable_files(path):
    return {p.name: p.read_bytes() for p in path.iterdir()
            if p.name not in ("manifest.json", "diff.json")}


if public.exists():
    if payload(candidate) == payload(public) and stable_files(candidate) == stable_files(public):
        sys.exit(0)
    shutil.rmtree(public)
shutil.copytree(candidate, public)
