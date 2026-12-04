#!/usr/bin/env python3
"""Check that the hosted Cronsole catalog matches site/registry/ on this checkout.

Fetches index.json from the published copy (build-registry.HOSTED), compares every template and pack
path and sha256 with the committed site/registry/index.json, then downloads each file and hashes what
is actually served. Exits 1 on any difference. A merged catalog that never deployed looks fine from
inside the repo; this is the check that can see it. registry-drift.yml runs it daily.

    python scripts/check-registry-published.py [base-url]
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

_spec = importlib.util.spec_from_file_location("build_registry", Path(__file__).with_name("build-registry.py"))
build_registry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_registry)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "agent-skills-registry-check"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def entries(index: dict) -> dict[str, str]:
    return {e["path"]: e["sha256"] for e in index.get("templates", []) + index.get("packs", [])}


def main() -> int:
    base = (sys.argv[1] if len(sys.argv) > 1 else build_registry.HOSTED).rstrip("/") + "/"
    local = entries(json.loads((build_registry.OUT / "index.json").read_text(encoding="utf-8")))
    live = entries(json.loads(fetch(base + "index.json")))

    problems = [f"missing from the host: {p}" for p in sorted(local.keys() - live.keys())]
    problems += [f"on the host but not in site/registry/: {p}" for p in sorted(live.keys() - local.keys())]
    problems += [f"different sha256 in the hosted index: {p}" for p in sorted(local.keys() & live.keys())
                 if local[p] != live[p]]
    for path, digest in sorted(live.items()):
        if hashlib.sha256(fetch(base + path)).hexdigest() != digest:
            problems.append(f"served bytes don't match the hosted index: {path}")

    for p in problems:
        print(f"DRIFT {p}")
    print(f"{base}: {len(live)} files checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
