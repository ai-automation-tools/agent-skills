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
| **Agent Skills format (Claude Code)** | A skill is a folder with a `SKILL.md`: YAML frontmatter first, `name` (kebab-case, equal to its folder) and `description` (the validator enforces 40–1,024 characters, the open spec's cap; Claude Code itself allows 1,536 for `description` plus `when_to_use`), then Markdown instructions; Claude Code does not load a folder named `synced` or `anthropic-skills` (the validator fails both; the platform docs also bar the words `anthropic` and `claude` in an uploaded skill's `name`, which is not enforced here); optional `scripts/`, `references/` and other folders loaded on demand. Personal skills in `~/.claude/skills/<name>/`, project skills in `<repo>/.claude/skills/<name>/`; invoked as `/skill-name` | `scripts/validate-skills.py`, `site/docs/skills-and-tiers.html`, `AGENTS.md`, every `SKILL.md` | code.claude.com/docs/en/skills; docs.claude.com/en/docs/agents-and-tools/agent-skills; github.com/anthropics/claude-code/blob/main/CHANGELOG.md | 2026-12-29 |
| **Open Agent Skills spec** | The same frontmatter is portable to other agents that read the open spec, so one leaf folder installs everywhere | `site/docs/skills-and-tiers.html`, `README.md` | agentskills.io; github.com/anthropics/skills | 2026-12-29 |

## Install targets

| Upstream | What the repo assumes | Code | Check at | Last checked |
|:---|:---|:---|:---|:---|
| **Codex** | Global skills read from `~/.agents/skills` (shared); `~/.codex/skills` is Codex's legacy path | `scripts/install-skills.ps1` (`-AllAgents`), `site/docs/agent-clis.html` | learn.chatgpt.com/docs/build-skills (was developers.openai.com/codex/skills); github.com/openai/codex/releases | 2026-12-29 |
| **Kimi Code** | Reads `~/.kimi-code/skills` and `~/.agents/skills` (both, no first-one-wins rule: that was the older Kimi CLI at moonshotai.github.io/kimi-cli, whose docs still turn up in search) | `scripts/install-skills.ps1` (`-AllAgents`), `site/docs/agent-clis.html` | github.com/MoonshotAI/kimi-code (`docs/en/customization/skills.md`, releases) | 2026-12-29 |
| **Antigravity CLI (agy) and IDE** | Both read `~/.gemini/config/skills`, the `-AllAgents` target, and `~/.agents/skills`, where the former wins on a matching name; the CLI also reads `~/.gemini/antigravity-cli/skills`, a retired target `-AllAgents` cleans up | `scripts/install-skills.ps1`, `site/docs/agent-clis.html` | antigravity.google/docs; github.com/google-gemini/gemini-cli/releases | 2026-12-29 |
| **opencode** | Reads `~/.claude/skills` and `~/.agents/skills` besides its own `~/.config/opencode/skills` (a retired target `-AllAgents` cleans up) | `scripts/install-skills.ps1`, `site/docs/agent-clis.html` | opencode.ai/docs; github.com/anomalyco/opencode/releases (moved from sst/opencode, which redirects) | 2026-12-29 |
| **Kilo** | Reads `~/.agents/skills` besides its own `~/.kilo/skills` (a retired target `-AllAgents` cleans up); `~/.kilo` counts as a CLI that reads `~/.agents/skills` | `scripts/install-skills.ps1` | kilo.ai/docs; github.com/Kilo-Org/kilocode/releases | 2026-12-29 |
| **GitHub Copilot CLI** | Reads `~/.agents/skills` besides its own `~/.copilot/skills`, which wins for a duplicate name and which `-AllAgents` never writes; `~/.copilot` counts as a CLI that reads `~/.agents/skills`; project skills also load from `.copilot/skills` since 1.0.129 | `scripts/install-targets.json`, `site/docs/agent-clis.html` | docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills; github.com/github/copilot-cli/releases | 2026-12-29 |
| **GitHub CLI `gh skill`** | `gh skill install <repo>` discovers only `skills/<name>/SKILL.md`-style layouts, so this repo installs one skill at a time by its exact `SKILL.md` path (`--all` and `gh skill search` find nothing); it writes `metadata.github-*` keys into the installed frontmatter, which `gh skill update` reads, and with no tagged release it installs from `main` (checked on gh 2.106.1) | `site/docs/install.html` | cli.github.com/manual/gh_skill_install; github.com/cli/cli/releases | 2026-12-29 |
| **Claude Code plugin marketplace** | `.claude-plugin/marketplace.json`: one `core` plugin, `source: "./"`, `strict: false`, an explicit `skills` list and no `plugin.json`; neither name is reserved | `.claude-plugin/marketplace.json`, `site/docs/install.html` | code.claude.com/docs/en/plugins/marketplace-reference and manifest-reference | 2026-12-29 |

## Tooling and CI

| Upstream | What the repo assumes | Code | Check at | Last checked |
|:---|:---|:---|:---|:---|
| **Python** | `validate-skills.py` is stdlib-only (`re`, `sys`, `pathlib`); CI uses `python-version: '3.x'` | `scripts/validate-skills.py`, `.github/workflows/validate.yml` | python.org/downloads (status of each version); github.com/actions/setup-python/releases | 2026-12-29 |
| **PowerShell 7** | `install-skills.ps1` runs under `pwsh` (`#requires -Version 7`; 7.4 and 7.5 left support on 2026-11-10, 7.6 is the LTS) | `scripts/install-skills.ps1` | learn.microsoft.com/powershell/scripting/install/powershell-support-lifecycle | 2026-12-29 |
| **GitHub Actions** | `actions/checkout@v7`, `actions/setup-python@v7`, `actions/upload-pages-artifact@v5`, `actions/deploy-pages@v5` (Node 20 actions stopped running on 2026-09-23, so every pin must declare `node24`) | `.github/workflows/*.yml` | each action's GitHub releases; github.blog/changelog (label: actions) | 2026-12-29 |
| **Claude Code CLI (print mode)** | `check-triggers.py` runs `claude -p --output-format stream-json --verbose --max-turns --disallowedTools --strict-mcp-config --mcp-config --model` and reads `Skill` tool_use events | `scripts/check-triggers.py`, `site/docs/testing.html` | code.claude.com/docs/en/cli-reference | 2026-12-29 |

## Showcase site

| Upstream | What the site assumes | Code | Check at | Last checked |
|:---|:---|:---|:---|:---|
| **GitHub Pages** | `site/` published by the Pages workflow, custom domain `agent-skills.ai-automation-tools.dev` in `site/CNAME`, HTTPS (the `.dev` TLD is HSTS-preloaded, so no certificate means no site) | `.github/workflows/pages.yml`, `site/CNAME` | docs.github.com/en/pages; github.blog/changelog (label: pages) | 2026-12-29 |
| **Inter, JetBrains Mono (self-hosted)** | Latin WOFF2 subsets from Google Fonts (Inter v20, JetBrains Mono v24) with their OFL licences, in `site/assets/fonts/` and `web-house-style/assets/fonts/`. Nothing is fetched at runtime; refresh by downloading the `latin` files from the css2 API again (it served Inter v21 on 2026-12-29; the vendored v20 still works) | `site/styles.css`, `site/assets/diagrams/task-router.html`, the `web-house-style` starters | developers.google.com/fonts/docs/css2; github.com/rsms/inter; github.com/JetBrains/JetBrainsMono | 2026-12-29 |
| **Org consent gate** | `<script src="https://ai-automation-tools.dev/consent.js" defer>`, served by the org landing page repo; it gates any future analytics | `site/index.html` | the landing repo's `consent.js` and `docs/UPSTREAMS.md` | 2026-12-29 |

## Skills with an upstream source

Several Core skills are folds of material that lives elsewhere, and some are canonical here with
copies elsewhere. **None of these sync automatically.** Before editing one of these skills, read its
row; when the upstream changes, fold the relevant part in by hand. A new fold or copy is a new row.

| Skill | Upstream source | Direction | How to sync |
|:---|:---|:---|:---|
| `business-plan-builder` | The eight skills in a private Claude Code project template's `.claude/skills/` (`business-analysis`, `competitive-intel`, `roi-modeling`, `decision-memos`, `product-spec`, `technical-architecture`, `build-estimation`, `shipping-discipline`), kept outside this repo; plus `repo-docs-builder`'s header, tree and voice rules | Folded in: the passes live in `references/analysis-passes.md`, the docs rules in `references/output-templates.md` (the skill defers to `repo-docs-builder` when it is installed) | When either upstream changes, fold the relevant parts in by hand |
| `web-house-style` | The org's live front ends: `index.html` and `docs/MAINTAINING.md` in `ai-automation-tools.github.io` (the reference, and the source-bar rule in its README), `src/web/assets.py` in `roundtable` (icon sidebar), `hub/index.html` in `project-hub` (drawer variant) | Extracted from the sites | When the landing page's tokens, the accent list or the source-bar convention change, fold the change into `references/design-system.md` and both `assets/` starters |
| `docs-site` | Houston's docs in `houston-site` (`docs/`), the first site built with it; `scripts/docs.config.example.json` rebuilds the assets. Its tokens are `web-house-style`'s | Extracted from the site; tokens follow `web-house-style` | A token or theme-switch change in `web-house-style` lands in `assets/docs.css` and `assets/template.html` in the same change; an improvement made to a live docs section is folded back by hand |
| `docs-html-library` | `web-house-style`'s tokens, theme switch, pre-paint script and content-sidebar drawer; its fonts are copies of that skill's `assets/fonts/` | Follows `web-house-style` | A token, accent or theme-switch change there lands in `assets/library.css`, `library.js` and the page template in `scripts/build_library.py` in the same change |
| `automated-dev-pipeline` | The live `ai-automation-tools` pipeline (stage prompts and runner in `~/.claude/routines/jobs/_org-pipeline/`, publish and security scripts in `GitHub-Org-Security/`). Its paths and parameter values stay out of this repo, in that folder's `reference-implementation.md`, which the skill points to | **Canonical here** | Edit here and reinstall (`install-skills.ps1 -AllAgents -Skill automated-dev-pipeline`), never in an installed copy. When the pipeline learns a new rule, fold it in by hand |
| `agent-workspace-builder` | Its `scripts/` are the canonical copies of the checks the org agent workspaces carry in their own `scripts/`; its `assets/upkeep-prompt.md` is the portable form of the live shared upkeep prompt in `~/.claude/routines/jobs/_workspace-refresh-prompt.md` | **Canonical here** for the scripts; folded from the live prompt | When a script changes here, copy it into each workspace by PR; when the live prompt learns something portable, fold it into the asset |
| `repo-docs-builder` §0 | The external `humanizer` skill, kept outside this repo | Folded in, condensed and docs-scoped (drops the essay examples, adds the §0.1 carve-outs for emoji headers, bold leftmost links and badges, keeps hyphens in technical compounds) | When the humanizer gains new patterns, fold the docs-relevant ones into §0.2 |
| `recipe-validator` | Copied to `ai-automation-recipes` (`.claude/skills/recipe-validator/`) so that repo works without this library | **Canonical here** | Copy the folder there in the same change; `scripts/check-copies.py` (weekly, `copies.yml`) fails on drift |

Flag breaking changes, removals, EOL runtimes and security advisories only. There's no package
manifest, so nothing here is Dependabot's.
