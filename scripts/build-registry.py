#!/usr/bin/env python3
"""Build the Cronsole catalog (Registry v1) that the showcase site publishes.

Writes, from TEMPLATES and PACK below:

    site/registry/templates/<id>.json   one template per file
    site/registry/packs/agent-skills.json  every template as one importable bundle
    site/registry/index.json            the manifest, with a sha256 per file

pages.yml publishes site/, so the catalog is served at HOSTED, where the Cronsole gallery and the
showcase's Schedule it section read it. Files are LF and deterministic (no timestamps), because
Cronsole checks each file's sha256 over its exact bytes; .gitattributes keeps them LF on checkout.
Never hand-edit site/registry/: edit this file and rerun it. `--check` rebuilds in memory and exits 1
if the committed catalog is stale (validate.yml runs it). Standard library only.

    python scripts/build-registry.py [--check]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "registry"
HOSTED = "https://agent-skills.ai-automation-tools.dev/registry/"

# A pull that can't fast-forward fails the run before anything installs. -Ref origin/main installs
# only merged text even if the working tree has local edits (AGENTS.md: scheduled syncs).
UPDATE_COMMAND = (
    "pwsh -NoProfile -Command \"git -C '{{clonePath}}' pull --ff-only; "
    "if ($LASTEXITCODE) { exit $LASTEXITCODE }; "
    "& '{{clonePath}}/scripts/install-skills.ps1' -AllAgents -Ref origin/main -{{tier}}; "
    "exit $LASTEXITCODE\""
)

TEMPLATES = [
    {
        "schemaVersion": "1.0",
        "id": "agent-skills-update",
        "name": "Agent Skills: Update and Install",
        "description": (
            "Pulls your agent-skills clone, then reinstalls its skills into every agent CLI on the machine. "
            "It installs what main holds into each skills folder whose CLI is present (~/.claude/skills, "
            "~/.agents/skills, ~/.gemini/config/skills): the Core tier and its tool skills by default, or "
            "the Domain tier. Each run overwrites the copies earlier installs left there, so an edit made "
            "in an installed copy is lost; edit the skill in your clone instead. A same-named skill you "
            "wrote yourself is skipped, never replaced. For Core and Domain both, apply the template "
            "twice. Needs git and PowerShell 7 (pwsh) where it runs. When the pull can't fast-forward, "
            "the run fails and installs nothing."
        ),
        "runtime": "powershell",
        "os": "cross-platform",
        "category": "dev-workflow",
        "tags": ["agent-skills", "claude-code", "git", "skills", "update"],
        "icon": "Download",
        "trigger": {"kind": "schedule", "cron": "0 9 * * *"},
        "commandTemplate": UPDATE_COMMAND,
        "parameters": [
            {
                "key": "clonePath",
                "label": "agent-skills clone",
                "type": "path",
                "required": True,
                "help": "Absolute path to your local clone of ai-automation-tools/agent-skills, checked out on main.",
            },
            {
                "key": "tier",
                "label": "Tier",
                "type": "select",
                "options": ["Core", "Domain"],
                "default": "Core",
                "required": True,
                "help": "Core: the portable skills and the tool skills. Domain: the field skills, opt-in.",
            },
        ],
        "compatibleTargets": ["windows", "cronsole-native", "linux", "macos"],
        "execution": {"timeoutSec": 600, "retries": 0},
        "author": "ai-automation-tools",
        "version": "0.1.0",
    },
]

PACK = {
    "id": "agent-skills",
    "name": "Agent Skills",
    "description": "Keep the Agent Skills library current in every agent CLI on the machine.",
}

# Mirrors cronsole backend/src/catalog/schema.ts (Registry v1), as ai-automation-recipes does.
RUNTIMES = {"powershell", "batch", "bash", "zsh", "python", "node", "applescript", "vbscript", "executable", "http", "ai-prompt"}
OS_TARGETS = {"windows", "macos", "linux", "cross-platform"}
CATEGORIES = {"backup", "cleanup", "monitoring", "dev-workflow", "data-sync", "ai-agent", "notification", "media", "system", "other"}
TARGETS = {"windows", "cronsole-native", "macos", "linux", "claude-code", "chatgpt", "gemini"}
ID_RE = re.compile(r"^[a-z0-9]+([_-][a-z0-9]+)*$")
KEY_RE = re.compile(r"^\w+$")


def validate(t: dict) -> list[str]:
    errs: list[str] = []

    def req(ok: object, msg: str) -> None:
        if not ok:
            errs.append(f"{t.get('id', '?')}: {msg}")

    req(t.get("schemaVersion") == "1.0", "schemaVersion must be '1.0'")
    req(isinstance(t.get("id"), str) and ID_RE.match(t["id"]), "invalid id")
    req(t.get("name"), "name is required")
    req(t.get("runtime") in RUNTIMES, f"runtime {t.get('runtime')!r} not allowed")
    req(t.get("os") in OS_TARGETS, f"os {t.get('os')!r} not allowed")
    req(t.get("category") in CATEGORIES, f"category {t.get('category')!r} not allowed")
    trig = t.get("trigger") or {}
    req(trig.get("kind") == "schedule" and len(str(trig.get("cron", "")).split()) == 5, "trigger must be a 5-field schedule")
    req(t.get("commandTemplate"), "commandTemplate is required")
    targets = t.get("compatibleTargets") or []
    req(targets and set(targets) <= TARGETS, f"compatibleTargets invalid: {targets}")
    keys = set()
    for p in t.get("parameters") or []:
        req(KEY_RE.match(str(p.get("key", ""))), f"bad parameter key {p.get('key')!r}")
        keys.add(p.get("key"))
        req("default" not in p or isinstance(p["default"], str), f"parameter {p.get('key')}: default must be a string")
        req(p.get("type") != "select" or p.get("default", p["options"][0]) in p.get("options", []),
            f"parameter {p.get('key')}: default not in options")
    used = set(re.findall(r"\{\{(\w+)\}\}", t.get("commandTemplate", "")))
    req(used == keys, f"placeholders and parameters differ: {sorted(used ^ keys)}")
    return errs


def dump(obj: object) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def build() -> dict[Path, bytes]:
    errors = [e for t in TEMPLATES for e in validate(t)]
    ids = [t["id"] for t in TEMPLATES]
    if len(ids) != len(set(ids)):
        errors.append(f"duplicate template ids: {ids}")
    if errors:
        raise SystemExit("Registry validation failed:\n  " + "\n  ".join(errors))

    files: dict[Path, bytes] = {}
    entries = []
    for t in sorted(TEMPLATES, key=lambda t: t["id"]):
        rel = f"templates/{t['id']}.json"
        body = dump(t)
        files[OUT / rel] = body
        entries.append({
            "id": t["id"], "name": t["name"], "description": t["description"],
            "category": t["category"], "tags": t["tags"], "runtime": t["runtime"], "os": t["os"],
            "compatibleTargets": t["compatibleTargets"],
            "path": rel, "sha256": hashlib.sha256(body).hexdigest(),
        })

    rel = f"packs/{PACK['id']}.json"
    body = dump({"cronsoleCatalogVersion": "1.0", "pack": PACK, "templates": sorted(TEMPLATES, key=lambda t: t["id"])})
    files[OUT / rel] = body
    packs = [{**PACK, "templateIds": sorted(ids), "path": rel, "sha256": hashlib.sha256(body).hexdigest()}]

    files[OUT / "index.json"] = dump({"registryVersion": "1.0", "templates": entries, "packs": packs})
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="Exit 1 if site/registry/ is out of date.")
    args = ap.parse_args()

    files = build()
    existing = set(OUT.rglob("*.json")) if OUT.exists() else set()
    stale = [p for p, b in files.items() if not p.exists() or p.read_bytes() != b]
    orphans = sorted(existing - set(files))

    if args.check:
        for p in stale + orphans:
            print(f"stale: {p.relative_to(ROOT).as_posix()} (run python scripts/build-registry.py)")
        return 1 if stale or orphans else 0

    for p in orphans:
        p.unlink()
    for p, body in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    print(f"registry: {len(TEMPLATES)} template(s), 1 pack -> {OUT.relative_to(ROOT).as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
