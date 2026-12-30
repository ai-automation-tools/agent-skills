#!/usr/bin/env python3
"""Validate every SKILL.md under skills/ against the rules in AGENTS.md.

Standard library only, so it runs the same on Windows and in CI:

    python scripts/validate-skills.py

Checks, for every leaf skill (a folder that directly holds a SKILL.md):
  - the YAML frontmatter parses (hand-parsed: it's a small, known shape)
  - `name` is kebab-case, at most 64 characters, equals its leaf folder, is unique across all tiers, and
    is not a name Claude Code reserves (`synced`, `anthropic-skills`)
  - `description` exists and is 40-1,024 characters long
  - every skill-relative path the body names (scripts/..., references/...,
    prompts/..., evals/...) exists inside the skill
  - the skill has a table row in README.md and in its tier's README
And once for the repo:
  - every folder under resources/skill-data/ mirrors a real skills/ path
  - every Domain skill has exactly one mirrored row in docs/HARVEST.md
  - the skills-N badge on skills/core/README.md and skills/domain/README.md matches the tier
  - the `core` plugin in .claude-plugin/marketplace.json lists exactly the Core skill folders

Prints every failure, then exits 1 if there were any, 0 otherwise.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
SKILL_DATA = ROOT / "resources" / "skill-data"
TIERS = ("core", "domain")  # skills for one org repo live in that repo since 2026-11-27
LEDGER_STATUSES = ("mirrored", "declined")
BADGE = re.compile(r"badge/skills-(\d+)-")

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
TOP_KEY = re.compile(r"^([A-Za-z_][\w-]*):\s*(.*)$")
# YAML forbids ': ' and ' #' inside an unquoted value. A hand parser reads past them, but Claude
# Code's YAML parser rejects the whole frontmatter and the skill loses its description.
PLAIN_BAD = re.compile(r": |:$| #")
# Claude Code silently skips a skill with one of these folder names (code.claude.com/docs/en/skills).
RESERVED_NAMES = ("synced", "anthropic-skills")
# A skill-relative file path: not glued to a preceding path segment (so
# `site/scripts/x.ts` is someone else's file), and ending in a file extension.
BODY_PATH = re.compile(
    r"(?<![\w./-])((scripts|references|prompts|evals)/[\w./-]*\.[A-Za-z0-9]+)"
)
# The target repo's own scripts/ and evals/ are fair game for a project skill to
# name, so those two are only checked when the skill ships that folder itself.
# references/ and prompts/ are always skill-local by convention.
ALWAYS_LOCAL = ("references", "prompts")


def parse_frontmatter(text):
    """Return (fields, body) or raise ValueError. Handles `key: value`,
    quoted values, and `>`/`>-`/`|`/`|-` block scalars."""
    lines = text.lstrip("﻿").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("file does not start with a '---' frontmatter fence")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ValueError("frontmatter has no closing '---' fence")

    fields, i = {}, 1
    while i < end:
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = TOP_KEY.match(line)
        if not m:
            raise ValueError(f"frontmatter line {i + 1} is not 'key: value': {line.strip()!r}")
        key, value = m.group(1), m.group(2).strip()
        if key in fields:
            raise ValueError(f"frontmatter key {key!r} appears twice")
        i += 1
        if value in (">", ">-", "|", "|-"):
            block = []
            while i < end and (not lines[i].strip() or lines[i][:1] in " \t"):
                block.append(lines[i].strip())
                i += 1
            if value.startswith(">"):
                value = " ".join(b for b in block if b)
            else:
                value = "\n".join(block).strip("\n")
        elif value[:1] in "\"'":
            if len(value) < 2 or value[-1] != value[0]:
                raise ValueError(f"frontmatter key {key!r} has an unterminated quoted value")
            value = value[1:-1]
        elif PLAIN_BAD.search(value):
            raise ValueError(f"frontmatter key {key!r} is unquoted but contains ': ' or ' #', which YAML rejects; "
                             "quote it or use a `>-` block")
        fields[key] = value
    return fields, "\n".join(lines[end + 1:])


def table_rows(path):
    if not path.is_file():
        return None
    return [l for l in path.read_text(encoding="utf-8").splitlines() if l.lstrip().startswith("|")]


def mentions(rows, token):
    pat = re.compile(r"(?<![\w-])" + re.escape(token) + r"(?![\w-])")
    return any(pat.search(r) for r in rows)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    failures, notes = [], []
    fail = lambda where, msg: failures.append(f"{where}: {msg}")

    readme_rows = table_rows(ROOT / "README.md") or []
    seen = {}
    leaves = sorted(p.parent for p in SKILLS.rglob("SKILL.md"))

    for leaf in leaves:
        rel = leaf.relative_to(ROOT).as_posix()
        parts = leaf.relative_to(SKILLS).parts
        if len(parts) != 3 or parts[0] not in TIERS:
            fail(rel, "expected skills/<core|domain>/<group>/<skill-name>/SKILL.md")
            continue
        tier, group, folder = parts

        try:
            text = (leaf / "SKILL.md").read_text(encoding="utf-8")
            fields, body = parse_frontmatter(text)
        except (ValueError, UnicodeDecodeError) as e:
            fail(rel, f"frontmatter does not parse: {e}")
            continue

        # One line policy with agent-workspace-builder's validator: the open spec recommends
        # under 500 lines (a note, never a failure); past 1,000 fails.
        n_lines = text.count("\n") + 1
        if n_lines > 1000:
            fail(rel, f"SKILL.md is {n_lines} lines; the limit is 1,000 (move detail to references/)")
        elif n_lines > 500:
            notes.append(f"{rel}: SKILL.md is {n_lines} lines; the spec recommends under 500")

        name = fields.get("name", "")
        if not name:
            fail(rel, "frontmatter has no `name`")
        else:
            if not KEBAB.match(name):
                fail(rel, f"name {name!r} is not kebab-case")
            if len(name) > 64:  # open spec: agentskills.io/specification
                fail(rel, f"name is {len(name)} characters; the open spec caps it at 64")
            if name in RESERVED_NAMES:
                fail(rel, f"name {name!r} is reserved by Claude Code, which will not load it")
            if name != folder:
                fail(rel, f"name {name!r} does not match its folder {folder!r}")
            if name in seen:
                fail(rel, f"name {name!r} is already used by {seen[name]}")
            else:
                seen[name] = rel

        desc = fields.get("description", "")
        if not desc:
            fail(rel, "frontmatter has no `description`")
        elif not 40 <= len(desc) <= 1024:
            fail(rel, f"description is {len(desc)} characters; it must be 40-1,024")

        for m in sorted(set(BODY_PATH.findall(body))):
            path, top = m
            if top not in ALWAYS_LOCAL and not (leaf / top).is_dir():
                continue
            if not (leaf / path).exists():
                fail(rel, f"body names {path} but it does not exist in the skill")

        token = name or folder
        if tier == "domain":
            # The root README lists Domain skills by domain folder, not by name.
            if not mentions(readme_rows, f"skills/domain/{group}"):
                fail(rel, f"README.md has no row for the Domain folder {group!r}")
        elif not mentions(readme_rows, token):
            fail(rel, f"README.md has no table row naming {token!r}")

        tier_readme = SKILLS / tier / "README.md"
        rows = table_rows(tier_readme)
        tier_rel = tier_readme.relative_to(ROOT).as_posix()
        if rows is None:
            fail(rel, f"tier README {tier_rel} is missing")
        elif not mentions(rows, token):
            fail(rel, f"{tier_rel} has no table row naming {token!r}")

    # resources/skill-data/<tier>/<group>/<skill>/ must mirror skills/ exactly;
    # anything deeper is the skill's own supporting data.
    if SKILL_DATA.is_dir():
        for d in sorted(p for p in SKILL_DATA.rglob("*") if p.is_dir()):
            parts = d.relative_to(SKILL_DATA).parts
            if len(parts) > 3:
                continue
            if not (SKILLS.joinpath(*parts)).is_dir() or (len(parts) == 3 and not (SKILLS.joinpath(*parts) / "SKILL.md").is_file()):
                fail(d.relative_to(ROOT).as_posix(), f"does not mirror a real path under skills/ (no skills/{'/'.join(parts)})")

    # docs/HARVEST.md: every Domain skill has exactly one row saying where it's edited, and every
    # row with a path points at a real skill (audit AS-10).
    ledger = ROOT / "docs" / "HARVEST.md"
    by_path = {}
    for row in table_rows(ledger) or []:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[2] in ("status", ":---"):
            continue
        status, path = cells[2], cells[3].strip("`")
        if status not in LEDGER_STATUSES:
            fail("docs/HARVEST.md", f"row {cells[0]!r} has status {status!r}; use one of {', '.join(LEDGER_STATUSES)}")
        elif status != "declined":
            by_path.setdefault(path, []).append(cells[0])
            if not (ROOT / path / "SKILL.md").is_file():
                fail("docs/HARVEST.md", f"row {cells[0]!r} points at {path}, which has no SKILL.md")
    for leaf in leaves:
        rel = leaf.relative_to(ROOT).as_posix()
        if rel.startswith("skills/domain/") and len(by_path.get(rel, [])) != 1:
            fail(rel, f"needs exactly one mirrored row in docs/HARVEST.md (has {len(by_path.get(rel, []))})")

    # The skills-N badge on a tier README counts that tier's skills.
    for tier in ("core", "domain"):
        readme = SKILLS / tier / "README.md"
        m = BADGE.search(readme.read_text(encoding="utf-8")) if readme.is_file() else None
        count = sum(1 for p in leaves if p.relative_to(SKILLS).parts[0] == tier)
        if m and int(m.group(1)) != count:
            fail(readme.relative_to(ROOT).as_posix(), f"badge says {m.group(1)} skills; the tier has {count}")

    # The Claude Code plugin installs Core from an explicit list, so a Core skill added, moved or
    # removed without editing it would silently go missing from (or break) `claude plugin install`.
    market = ROOT / ".claude-plugin" / "marketplace.json"
    where = market.relative_to(ROOT).as_posix()
    try:
        plugins = json.loads(market.read_text(encoding="utf-8"))["plugins"]
        listed = next(p for p in plugins if p.get("name") == "core").get("skills", [])
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as e:
        fail(where, f"has no readable `core` plugin entry ({type(e).__name__}: {e})")
    else:
        want = {"./" + p.relative_to(ROOT).as_posix() for p in leaves if p.relative_to(SKILLS).parts[0] == "core"}
        got = set(listed)
        for s in sorted(want - got):
            fail(where, f"the core plugin's `skills` list is missing {s}")
        for s in sorted(got - want):
            fail(where, f"the core plugin's `skills` list names {s}, which is not a Core skill folder")
        if len(listed) != len(got):
            fail(where, "the core plugin's `skills` list repeats a folder")

    for n in notes:
        print(f"note  {n}")
    for f in failures:
        print(f"FAIL  {f}")
    print(f"\n{len(leaves)} skills checked, {len(failures)} failure(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
