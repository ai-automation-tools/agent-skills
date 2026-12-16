# The workspace standard, file by file

Every rule here is checked either by `scripts/check-structure.py` (marked **[checked]**) or by
review. A rule nobody checks is a suggestion, so the checked ones are the ones that matter most.

## Root

| File | Contract |
|:---|:---|
| `README.md` **[checked]** | House-style root README (the `repo-docs-builder` skill): hero header, what the workspace is for, the failure mode it targets, quick start, a table linking `docs/README.md`, `docs/reference/CAPABILITIES.md`, `docs/reference/RESOURCES.md`, `skills/README.md`, AGENTS.md. No hand-typed counts: link CAPABILITIES instead |
| `AGENTS.md` **[checked]** | The doctrine, and the only agent doc. Vendor-neutral: Claude Code, Codex, opencode, Antigravity and others read this file by name. Sections below |
| `CLAUDE.md` **[checked]** | Must not exist. Claude Code reads AGENTS.md directly, so a CLAUDE.md (even a bare `@AGENTS.md` import) is a second copy to drift; its presence fails the check |
| `SECURITY.md` **[checked]** | Short: how to report a problem privately, what the workspace's guardrails are (deny rules, hooks, scope gates), and that secrets never go in the repo. From `assets/SECURITY.md` |
| `LICENSE` | When the repo is or may become public. Private workspaces can skip it |
| `.env.example` **[checked]** | Every secret or setting the workspace reads, one `NAME=` per line with a comment saying what it's for and where to get it. Names only: a `*KEY*`, `*TOKEN*`, `*SECRET*` or `*PASSWORD*` name with a value fails the check, and so does a `${VAR}` in `.mcp.json` that isn't listed. From `assets/env.example` |
| `.env` | The real values. Gitignored, never committed, never read by an agent's Read tool (deny it in `settings.json`). Scripts load it with `scripts/envfile.py`; MCP servers that need a value launch through `python scripts/envfile.py -- <command>`, since `${VAR}` in `.mcp.json` only sees the process environment |
| `.gitattributes`, `.gitignore` | LF for `.md`, `.py`, `.yml`; ignore `.env` and `.env.*` but keep `!.env.example` **[checked]**, `.venv/`, caches, `artifacts/`, `.claude/settings.local.json` |

### AGENTS.md sections, in order

1. **Title**: two sentences on what the workspace delivers and what it never does, the repo,
   and "a target repo's own agent docs win on anything repo-specific".
2. **Branch and ship**: the working branch, the deploy branch, "ship by PR, never merge
   locally, never force-push". Two lines, no step table.
3. **The one rule**: the field's characteristic LLM failure (inventing a market size, acting
   outside scope, claiming a test it never ran) and the check demanded instead, naming the
   script that makes the claim. This is the reason the workspace exists; put it near the top.
4. **Work folders**: only the rules the tree doesn't show (immutable, append-only,
   gitignored). No rows for `docs/`, `skills/` or `.claude/`.
5. **Field conventions** (optional): what a strong model would get wrong untold (house tags,
   citation format, reporting guidelines). No generic working-style advice.
6. **Guardrails**: secrets, field never-dos that the one rule and the rule files don't already
   say, and one link per `.claude/rules/` file (Codex sees the rules only through these links).
7. **Pointers**: `docs/reference/CAPABILITIES.md` (never restate it), `docs/intel/`,
   `docs/reference/RESOURCES.md`, and two lines on the generated `.codex/` and `.agents/`
   pointing at `docs/reference/OTHER-CLIS.md`.
8. **Automations and standing defaults**: one line on the jobs' branch prefixes and that
   they never merge, with the per-job scope table in `docs/operations/README.md` (see
   `automations.md`); the held paths; then the decisions a job may take without asking
   (visibility, what a job may pick as a real target, how third-party tools get adopted),
   plus the five things that always wait for the owner. See `automations.md`, *Autonomy*.
   No schedules or local paths: those belong to the scheduler's own docs.
9. **Claude Code only** (optional, last): what applies to Claude Code alone, such as the
   hooks `.claude/settings.json` registers and what they need (`pwsh` on PATH, say), and a
   pointer to `.claude/settings.md`. Other CLIs skip it by its heading. Nothing here may
   restate the doctrine.

State each boundary once. If a rule file holds the mechanics, AGENTS.md gets one line and the
link, not a section of its own and a guardrail besides.

## `.claude/` (wired config)

| Path | Holds |
|:---|:---|
| `settings.json` **[checked]** | Permissions: deny destructive and outward-facing actions; ask for commits and pushes if the owner wants that; hooks registered here |
| `settings.md` | Why each allow, ask and deny is what it is. Read before fighting a prompt |
| `skills/<name>/SKILL.md` | The field's core methods. Validated by `validate-skills.py` |
| `agents/<name>.md` | At least one **read-only** reviewer whose job is to refute the workspace's own output |
| `commands/<name>.md` | One per repeatable deliverable, with `description` and `argument-hint` frontmatter |
| `rules/<name>.md` | Non-negotiables loaded as context (scope, confidentiality, immutability of originals). A rule about certain files gets `paths:` frontmatter (a YAML list of globs) so it loads only when those files are in play; leave it unscoped only when it applies to any chat. Don't open it with "AGENTS.md wins" boilerplate or restate the AGENTS.md line that links it |
| `hooks/` | Scripts the settings register. Fail open with a warning, or fail closed for guards; say which in `settings.md` |

## `skills/` (portable)

Vendor-neutral `SKILL.md` folders that install into any agent CLI, plus `skills/README.md`
**[checked]**: a catalog table (skill, what it's for) and an install note. A portable
skill must not depend on this repo's paths. It is not loaded by this workspace's own
sessions unless someone installs it.

## `docs/`

| Path | Contract |
|:---|:---|
| `docs/README.md` **[checked]** | Index: one row per subfolder and per root document, each linked |
| `docs/ROADMAP.md` **[checked]** | The backlog, in the roadmap standard that ships with `repo-docs-builder` (phases, `- [ ]` items, a Go-live split, `🔒 Needs <owner>` for human-only items, `small` tags for batchable checks). The split heading is the visibility intent: `## After public release` for a workspace headed public (its last phase is `## 🚦 Public release`), `## After go-live` for one that stays private. See *Going public* in `automations.md` |
| `docs/CHANGELOG.md` **[checked]** | Newest first, dated; a ticked roadmap item and its changelog line land in the same commit |
| *nothing else* **[checked]** | No other file sits directly in `docs/` |
| `docs/reference/CAPABILITIES.md` **[checked]** | Generated by `scripts/gen-capabilities.py`. Never hand-edited; CI runs `--check` |
| `docs/reference/OTHER-CLIS.md` **[checked]** | Generated by `scripts/gen-vendor-configs.py`: what Codex and Antigravity get, and every guardrail that doesn't carry over, per CLI. Never hand-edited |
| `docs/reference/RESOURCES.md` **[checked]** | Curated resource list, format below |
| `docs/reference/<other>.md` | Durable reference: attributions, glossaries, field references |
| `docs/intel/README.md` **[checked]** | Index of the intel files. Each intel file: newest-first dated entries with **What**, **Why it matters here**, **Source** (URL + retrieved date); entries older than 90 days move to `docs/intel/archive/<yyyy>-Q<n>.md` |
| `docs/<topic>/` | Anything else: `methodology/`, `guides/`, `plans/`, `development/`, `operations/` (open questions, runbooks) |

### RESOURCES.md format

```markdown
# 🔗 Resources: <field>

> Curated starting points for agents and people working in this field. Every link was
> opened on the date in its row. Kept current by the weekly upkeep run, which re-checks
> links, retires dead ones and adds what's new. Last updated: YYYY-MM-DD.

## 📘 Official docs and standards
| Resource | What it's for | Source | Verified |
|:---|:---|:---|:---|
| [Name](https://…) | one line: when an agent should reach for it | first-party | YYYY-MM-DD |

## 🛠️ Tools and CLIs
## 🔌 MCP servers and APIs
## 🧩 Skills, agents and prompts
## 📚 Learning and community
## 🪦 Retired
| Resource | Why it left | Date |
```

- **Source** is `first-party` (the vendor, a standards body, the maintainer's own repo) or
  `community`. Community entries need a reason to trust them: maintained in the last
  year, real adoption, a known author.
- **Cap around 60 rows.** A long list nobody reads is a junk drawer. Add the better
  resource, retire the weaker one.
- **Retire, don't delete.** A dead or superseded link moves to Retired with the reason,
  so the next run doesn't re-add it.
- **Never a download link, an install script, or anything you'd have to run to evaluate.**

## Other agent CLIs (generated)

`.claude/` and `.mcp.json` are the only setup anyone edits. `scripts/gen-vendor-configs.py`
derives the rest, and CI fails when it's stale:

| Generated | For | From |
|:---|:---|:---|
| `.agents/skills/` | Codex and Antigravity (one shared copy) | `.claude/skills/` |
| `.agents/rules/` (`trigger: glob` with `globs` for a rule with `paths:`, else `trigger: always_on`) and `.agents/mcp_config.json` | Antigravity | `.claude/rules/`, `.mcp.json` |
| `.codex/rules/workspace.rules`, `.codex/hooks.json`, `.codex/config.toml`, `.codex/agents/` | Codex | Bash allow/ask/deny, `PreToolUse` Bash hooks, `.mcp.json`, `.claude/agents/` |
| `docs/reference/OTHER-CLIS.md` | People and agents | Everything that didn't map |

AGENTS.md's *Pointers* section has two lines pointing at `OTHER-CLIS.md` (from
`assets/AGENTS.md`). The generated permission files are held paths: they change what another
CLI may do. Codex loads a project's `.codex/` only after the user trusts it, which is
a per-user setting, never something the repo does. opencode needs nothing generated: it
reads `AGENTS.md` and `.claude/skills/` as they are, so it only gets a section of gaps in
`OTHER-CLIS.md`. Gemini CLI is no longer a target; the generator still owns
`.gemini/` and `.geminiignore` so the next run deletes what an older version wrote.

## `scripts/` and CI

All seven from this skill's `scripts/` (the four checks, `gen-vendor-configs.py`, `envfile.py` and `usage.py`), unchanged except
a workspace-specific capability generator if the workspace has one. `ci.yml` (from `assets/ci.yml`) runs on push to the
working and deploy branches and on PRs:

```text
python scripts/check-structure.py
python scripts/validate-skills.py --strict
python scripts/gen-capabilities.py --check
python scripts/check-links.py
python scripts/gen-vendor-configs.py --check
every scripts/*.py that has a --self-check
```

Pin action versions (`actions/checkout@v7` or a SHA), give the workflow
`permissions: contents: read`, and never give CI a secret it doesn't use.
