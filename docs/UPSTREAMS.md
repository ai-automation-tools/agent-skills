# Upstreams

Every external standard, tool and platform the skill library depends on, what the repo assumes
about each, and where to check whether that assumption still holds. The biweekly **Agent-Skills
Upstream Check** routine (`upstream/auto-*` PRs) works from this file. Keep it current by hand
too: a new install target, CI action or third-party asset is a new row.

**Not in scope here:**

- Whether each skill's *advice* is still current in its field. The monthly **Agent-Skills
  Monthly Skill Review** owns that, for `skills/core`.
- `skills/domain/`. Those are byte-identical mirrors of the org agent workspaces, refreshed by the
  weekly **Skill Harvest**; fix them at the source.
- The showcase site. Its cards, lists and counts are generated from the `skills/` tree by
  `scripts/build-showcase.py`, and CI fails when the page falls behind the catalog.

**Last checked** is filled in by the routine, and only with a date it actually read the
source. `—` means never checked.

## The skill format

| Upstream | What the repo assumes | Code | Check at | Last checked |
|:---|:---|:---|:---|:---|
| **Agent Skills format (Claude Code)** | A skill is a folder with a `SKILL.md`: YAML frontmatter first, `name` (kebab-case, equal to its folder) and `description` (the validator enforces 40–1,024 characters, the open spec's cap; Claude Code itself allows 1,536 for `description` plus `when_to_use`), then Markdown instructions; optional `scripts/`, `references/` and other folders loaded on demand. Personal skills in `~/.claude/skills/<name>/`, project skills in `<repo>/.claude/skills/<name>/`; invoked as `/skill-name` | `scripts/validate-skills.py`, `site/docs/skills-and-tiers.html`, `AGENTS.md`, every `SKILL.md` | code.claude.com/docs/en/skills; docs.claude.com/en/docs/agents-and-tools/agent-skills; github.com/anthropics/claude-code/blob/main/CHANGELOG.md | 2026-12-01 |
| **Open Agent Skills spec** | The same frontmatter is portable to other agents that read the open spec, so one leaf folder installs everywhere | `site/docs/skills-and-tiers.html`, `README.md` | agentskills.io; github.com/anthropics/skills | 2026-12-01 |

## Install targets

| Upstream | What the repo assumes | Code | Check at | Last checked |
|:---|:---|:---|:---|:---|
| **Codex + Kimi** | Global skills read from `~/.agents/skills` (shared); `~/.codex/skills` is Codex's legacy path | `scripts/install-skills.ps1` (`-AllAgents`), `site/docs/agent-clis.html` | learn.chatgpt.com/docs/build-skills (was developers.openai.com/codex/skills); github.com/openai/codex/releases; Kimi CLI docs (moonshotai.github.io/kimi-cli; kimi.com/code/docs) | 2026-12-01 |
| **Antigravity CLI (agy) and IDE** | Both read `~/.gemini/config/skills`, the `-AllAgents` target; the CLI also reads `~/.gemini/antigravity-cli/skills`, a retired target `-AllAgents` cleans up | `scripts/install-skills.ps1`, `site/docs/agent-clis.html` | antigravity.google/docs; github.com/google-gemini/gemini-cli/releases | 2026-12-01 |
| **opencode** | Reads `~/.claude/skills` and `~/.agents/skills` besides its own `~/.config/opencode/skills` (a retired target `-AllAgents` cleans up) | `scripts/install-skills.ps1`, `site/docs/agent-clis.html` | opencode.ai/docs; github.com/anomalyco/opencode/releases (moved from sst/opencode, which redirects) | 2026-12-01 |
| **Kilo** | Reads `~/.agents/skills` besides its own `~/.kilo/skills` (a retired target `-AllAgents` cleans up); `~/.kilo` counts as a CLI that reads `~/.agents/skills` | `scripts/install-skills.ps1` | kilo.ai/docs; github.com/Kilo-Org/kilocode/releases | 2026-12-01 |

## Tooling and CI

| Upstream | What the repo assumes | Code | Check at | Last checked |
|:---|:---|:---|:---|:---|
| **Python** | `validate-skills.py` is stdlib-only (`re`, `sys`, `pathlib`); CI uses `python-version: '3.x'` | `scripts/validate-skills.py`, `.github/workflows/validate.yml` | python.org/downloads (status of each version); github.com/actions/setup-python/releases | 2026-12-01 |
| **PowerShell 7** | `install-skills.ps1` runs under `pwsh` | `scripts/install-skills.ps1` | learn.microsoft.com/powershell/scripting/install/powershell-support-lifecycle | 2026-12-01 |
| **GitHub Actions** | `actions/checkout@v7`, `actions/setup-python@v7`, `actions/upload-pages-artifact@v5`, `actions/deploy-pages@v5` (Node 20 actions stopped running on 2026-09-23, so every pin must declare `node24`) | `.github/workflows/*.yml` | each action's GitHub releases; github.blog/changelog (label: actions) | 2026-12-01 |

## Showcase site

| Upstream | What the site assumes | Code | Check at | Last checked |
|:---|:---|:---|:---|:---|
| **GitHub Pages** | `site/` published by the Pages workflow, custom domain `agent-skills.ai-automation-tools.dev` in `site/CNAME`, HTTPS (the `.dev` TLD is HSTS-preloaded, so no certificate means no site) | `.github/workflows/pages.yml`, `site/CNAME` | docs.github.com/en/pages; github.blog/changelog (label: pages) | 2026-12-01 |
| **Inter, JetBrains Mono (self-hosted)** | Latin WOFF2 subsets from Google Fonts (Inter v20, JetBrains Mono v24) with their OFL licences, in `site/assets/fonts/` and `web-house-style/assets/fonts/`. Nothing is fetched at runtime; refresh by downloading the `latin` files from the css2 API again | `site/styles.css`, `site/assets/diagrams/task-router.html`, the `web-house-style` starters | developers.google.com/fonts/docs/css2; github.com/rsms/inter; github.com/JetBrains/JetBrainsMono | 2026-12-01 |
| **Org consent gate** | `<script src="https://ai-automation-tools.dev/consent.js" defer>`, served by the org landing page repo; it gates any future analytics | `site/index.html` | the landing repo's `consent.js` and `docs/UPSTREAMS.md` | 2026-12-01 |

Flag breaking changes, removals, EOL runtimes and security advisories only. There's no package
manifest, so nothing here is Dependabot's.
