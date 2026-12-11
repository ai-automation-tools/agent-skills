# AGENTS.md — Agent Skills

> **Repo:** `github.com/ai-automation-tools/agent-skills` (public) · **Branch:** work on `mike_desktop` (the lab-wide convention since 2026-10-22), push it, and open a PR into `main`; scheduled jobs open PRs from their own branches (`roadmap/…`, `harvest/…`, `docs/…`). `main` is the deploy branch: never commit to it locally.
> **Renamed 2026-09-10** from `My-Custom-Skills`; the local clone moved to `Repos/AI-Automation-Tools/Tools/agent-skills` in the same pass. GitHub redirects the old path, but repoint any clone with `git remote set-url` — a redirect keeps pushes working and tells you nothing.
> **Ecosystem context:** this repo is one entry in a wider Agent-Skills index kept in a personal Obsidian vault, which since 2026-09-10 is no longer this repo's parent folder. That index is background; **this file is authoritative for work inside `agent-skills/`.**

## Your role

You maintain **Mike's personal collection of Agent Skills** — reusable, model-invocable capabilities packaged as `SKILL.md` files. Your job is to **manage this repo**: author new skills, validate existing ones, keep supporting resources organized, and keep the docs/index in sync. Prioritize correct, portable, well-structured skills over commentary. Be direct.

A **Skill** = a single `SKILL.md` (YAML frontmatter + instructions) that an agent loads *only when invoked*, keeping specialized knowledge out of base context until needed. In Claude Code, skills surface as `/skill-name`.

---

## Repository layout

```
agent-skills/
├── README.md                       # public index — Skills table by category + Docs table
├── AGENTS.md                       # this file: the rules every agent CLI reads (Claude Code included; no CLAUDE.md)
├── SECURITY.md                     # how to report a vulnerability, what's in scope, the secret-scan command
├── .gitignore
├── .gitattributes                  # keeps site/registry/ LF on every checkout (Cronsole hashes its bytes)
├── .claude-plugin/marketplace.json # Claude Code marketplace `ai-automation-tools`: plugin `core` lists every Core skill folder
├── .github/workflows/
│   ├── pages.yml                   # publishes site/ to agent-skills.ai-automation-tools.dev
│   ├── copies.yml                  # weekly: scripts/check-copies.py and scan-org-skills.py --check, fail when a copy in another repo drifted
│   ├── registry-drift.yml          # daily: scripts/check-registry-published.py, fails when the hosted Cronsole catalog isn't main's
│   └── validate.yml                # runs validate-skills.py, build-showcase.py --check, build-registry.py --check, check-links.py, every shipped --self-check, test-install-skills.ps1 and test-skill-scripts.py/.ps1 on every push to main and every PR; a windows-latest job reruns the PowerShell tests
├── site/                           # the showcase page — vanilla HTML/CSS/JS, no build step
│   ├── index.html · styles.css · script.js   # cards, chips, lists and counts are GENERATED (see below)
│   ├── docs/                       # the user docs (docs-site skill): hand-written HTML pages, sidebar repeated in each; see *Docs site*
│   ├── showcase.json               # hand-written card copy keyed by skill name, plus tool-skill glyphs and one-liners
│   ├── CNAME                       # agent-skills.ai-automation-tools.dev
│   ├── registry/                   # GENERATED Cronsole catalog (Registry v1): index.json, templates/, packs/; never edit by hand
│   ├── favicon.svg                 # the shared Agent Skills icon (house style: web-house-style skill)
│   └── assets/img/ · assets/diagrams/
├── scripts/
│   ├── install-skills.ps1          # mirror leaf skills into a skills dir (repo tooling, not a skill); -Ref installs a commit
│   ├── install-targets.json        # the folders -AllAgents writes and the retired ones it cleans; one list for every installer
│   ├── tool-skills.json            # tool skills installed with Core from their tool's repo (project-hub-scaffold, the cronsole job skills)
│   ├── test-install-skills.ps1     # smoke test: installs into a temp dir, asserts the flat layout and that a name collision throws
│   ├── test-skill-scripts.py       # stdlib-only tests for recipe-validator's scanner, on fixture recipes
│   ├── check-triggers.py           # live auto-invocation test: does each Core skill load unprompted? (not CI: needs `claude`)
│   ├── trigger-cases.json          # its cases: two requests that should load each Core skill, one near miss that shouldn't (all 14)
│   ├── validate-skills.py          # stdlib-only check of every SKILL.md + the indexes (run before a PR)
│   ├── build-showcase.py           # stdlib-only: regenerates the showcase and site/catalog.json from skills/, tool-skills.json + site/showcase.json; --check in CI (offline)
│   ├── build-registry.py           # stdlib-only: writes site/registry/ (the Cronsole catalog) from the templates it defines; --check in CI
│   ├── check-registry-published.py # stdlib-only: the hosted catalog vs site/registry/, byte for byte; daily in registry-drift.yml
│   ├── check-links.py              # stdlib-only: every relative link in READMEs, docs/, site/index.html and site/docs/ resolves (case-sensitive)
│   ├── check-copies.py             # stdlib-only: hand-kept copies in other repos (copies.json) vs the source here; weekly in copies.yml
│   ├── copies.json                 # those copies: source, repo, path, ref
│   ├── scan-org-skills.py          # stdlib-only: every SKILL.md in the org's public repos -> docs/CATALOG.md; --check fails on a drifted copy; weekly in copies.yml
│   ├── lint-skill-safety.py        # stdlib-only: skill text against SECURITY.md's scope (unfenced bypass, ungated outward steps, private data, secret shapes); in CI
│   └── lint-skill-safety-allow.json  # its reviewed exceptions: {path, rule, match, why}
├── docs/
│   ├── README.md                   # index of docs/
│   ├── SKILL-IDEAS.md              # backlog of candidate skills
│   ├── HARVEST.md                  # ledger of workspace skills mirrored into skills/domain
│   ├── CATALOG.md                  # GENERATED by scripts/scan-org-skills.py: every skill in the org's public repos; never edit by hand
│   ├── ROADMAP.md                  # repo work queue — worked weekly by a roadmap routine
│   ├── CHANGELOG.md                # what changed, newest first — tick a roadmap item and log it together
│   └── OPEN-QUESTIONS.md           # decisions scheduled runs need from Mike, and his answers
├── skills/
│   ├── core/                       # TIER 1 — portable, installs to ~/.claude/skills
│   │   ├── README.md
│   │   └── <category>/             # e.g. Business, Cooking, Documentation, Image-Gen
│   │       └── <skill-name>/       # the LEAF folder — this is the portable unit
│   │           ├── SKILL.md        # required: frontmatter + instructions
│   │           ├── scripts/        # optional: deterministic helpers (Python, etc.)
│   │           ├── references/     # optional: standards/knowledge the body cites
│   │           ├── prompts/        # optional: prompt templates the skill follows
│   │           ├── evals/          # optional: TRACKED test-case definitions
│   │           └── reports/        # optional: gitignored RUN OUTPUT (never committed)
│   └── domain/                     # TIER 2 — portable FIELD skills mirrored from the six org
│       ├── README.md               #   agent workspaces by the weekly harvest. Opt-in install
│       └── <domain>/<skill-name>/  #   (-Domain). Security · Business · Media · API ·
│                                   #   Science · Religion
└── resources/
    ├── skill-data/
    │   └── core/<category>/<skill-name>/     # per-skill supporting data, MIRRORS the Skills tree
    │       ├── README.md                     #   (examples, screenshots, sample outputs, notes)
    │       └── examples/ · images/           #   heavy assets that shouldn't bloat the skill
    └── links/                                # curated external references for skill-building
```

### The tiers

One question decides where a skill goes: **would you invoke it from a repo other than the one it
was written for?**

| | `skills/core/` | `skills/domain/<domain>/` | Not here: that repo |
|:---|:---|:---|:---|
| **Holds** | Portable — assumes nothing about the cwd. A short, hand-picked list | Portable **field** skills mirrored from the org's agent workspaces. Never authored here | Skills for **one org repo**: they name its files, schema, commands or protocol |
| **Installs to** | User scope, `~/.claude/skills` | User scope, **opt-in** | That repo's own `skills/` or `.claude/skills/`, so it loads only there |
| **Command** | `install-skills.ps1 -Core` (the default) | `install-skills.ps1 -Domain` | None: the repo ships it |

**Skills for one repo live in that repo.** Until 2026-11-27 a third tier, `skills/projects/<repo>/`,
kept copies for roundtable, cronsole, edge-radar, edge-spectrum and project-hub and installed them
into each clone. Two editable copies drifted, so each repo now owns its skills (org skills landscape
audit, decision D1; a skill for *using* a tool from anywhere lives in that tool's repo, D2). Don't add
one here. [`docs/CATALOG.md`](./docs/CATALOG.md), generated by `scripts/scan-org-skills.py`, lists
every skill in every public org repo.

**Domain is the harvest's tier, not an authoring choice.** A new skill you write here is Core. Domain holds only what the weekly Skill Harvest mirrors from the workspaces, grouped by
field (`security`, `business`, `media`, `api`, `science`, `religion`), so Core stays short and highlighted.

The test is **where you invoke it**, not what it is about. `project-hub-scaffold` is named for an
org product but you run it from whatever repo is *getting* a hub, so it installs at user scope. It is
a **tool skill**, though: a skill for using an org tool lives in that tool's repo (decision D2), and
`scripts/tool-skills.json` makes the installer fetch it from there with Core. Add a row there, not a
folder here, for the next one.

Skills install **flat** as `<skills-dir>/<name>/`, so the nesting vanishes at install time. That
has two consequences: names must be unique **across the whole repo** (the install script throws on
a collision rather than silently overwriting), and every Domain skill at user scope would follow
you into every session — which is why a bare install run covers Core only.

**Current Core categories:** `automation`, `business`, `cooking`, `documentation`, `image-gen`, `web` (folders are lowercase-kebab, per the org layout standard). Add a new one only when a skill genuinely fits none of these.

### Two folders people confuse

- **`skills/<tier>/…/<name>/`** — the skill itself. This LEAF folder is the unit that gets copied into an agent's skills directory; it must be **self-contained and portable** (tier and category levels are a repo convenience, not part of the skill).
- **`resources/skill-data/<tier>/…/<name>/`** — bulky supporting material *about* a skill (example runs, screenshots, sample reports, design notes). Keep it here, **not** inside the skill folder, so the portable skill stays lean. The Skill-Data tree mirrors the `skills/` path exactly. Its `README.md` is the skill's **overview page**: the skill-name links in the root README's and `skills/core/README.md`'s Core tables open it, so every Core skill needs one. It starts with `# <emoji> <name>` and a `> **Overview page.**` line linking the skill's `SKILL.md`, then shows any diagram or screenshot before the file list.
- Inside a skill: **`evals/`** = tracked test cases (committed); **`reports/`** = local run output (gitignored). Never mix them up.

---

## Anatomy of a `SKILL.md`

```markdown
---
name: skill-name
description: One line that tells the agent WHEN to load this. Lead with capability, then triggers.
---

Instructions the agent loads on invocation…
```

- **`name`** — kebab-case, unique across the repo, and **must match the leaf folder name**. Every skill follows this now; `News-Images` was the last PascalCase holdout and was renamed to `news-images` on 2026-08-17. **No personal or project-specific suffixes** — the `-mfs` suffix four skills carried was dropped on 2026-09-11 when the repo went public, and names should read plainly to a stranger.
- **`description`** — the single most important line: the agent reads *only* this to decide whether to load the skill. State the trigger conditions explicitly ("Use when…", "Use whenever the user wants to…"). A vague description = a skill that never auto-invokes. May use YAML block scalar (`>-`) when long.
- **Body** — loaded only after invocation, so it can be detailed. Aim for: **purpose → when-to-use → principles → a concrete execution checklist → explicit anti-patterns.** Concrete examples beat abstract advice. Must be **self-contained** — the agent won't have the surrounding conversation when the skill loads; don't reference "as discussed above" or repo state that isn't stated in the skill.

**Reference implementations to match:** [`repo-docs-builder`](./skills/core/documentation/repo-docs-builder/SKILL.md) (clean frontmatter + when-to-use + numbered principle sections + workflow + audit + anti-patterns), and [`recipe-validator`](./skills/core/cooking/recipe-validator/SKILL.md) (a **hybrid** skill: a deterministic `scripts/` scanner does the repeatable checks, `references/` hold the standards, the body applies judgment).

---

## Standing instructions (keep things in sync)

Whenever you **add, rename, remove, or recategorize a skill**, update *all* of:

1. **Check it belongs here** — apply the invoke-it-anywhere test. A skill for one org repo goes in that repo, not here; getting this wrong puts a repo-specific skill in every session's catalog.
2. **`README.md`** → for Core, the matching category table (create the `### Category` section if new). Row = linked skill name + one-line description.
3. **`skills/core/README.md`** or **`skills/domain/README.md`** → the tier's own catalog.
4. **`docs/SKILL-IDEAS.md`** → if the skill came from the backlog, remove/strike its idea row.
5. **The leaf folder name, the `name:` frontmatter, and the `resources/skill-data/` mirror path** must all agree.
6. **The showcase** → run `python scripts/build-showcase.py`. It rebuilds the cards, filter chips, Domain list and every count in `site/index.html` from the tree; CI fails if you forget. For a **Core** skill, also add its copy to `site/showcase.json` (glyph, tagline, features, alt) — without it the card falls back to the first sentence of `description`. A renamed or removed Core skill must leave `showcase.json` too, or the check fails.
7. **The Claude Code plugin** → a Core skill added, moved, renamed or removed changes the `core` plugin's `skills` list in `.claude-plugin/marketplace.json` (one `./skills/core/<category>/<name>` path per Core skill). `validate-skills.py` fails when the list and `skills/core/` differ.

For a **new category**, also mention it in `README.md`'s "Structure" prose and (if relevant) the docs site's pages (`site/docs/`, see *Docs site*).

The public **`README.md`**, **`docs/`** and the docs site (**`site/docs/`**) are the source of truth for *what skills exist and how to use them* — never let them drift from the actual `skills/` tree.

### Cross-skill references — keep dependents in sync

Before finishing an edit to any skill, check whether another skill *references* it (grep the `skills/` tree for the skill's `name`), and update those dependents in the same commit. Also refresh the skill's Skill-Data folder under `resources/skill-data/<tier>/…/<skill-name>/` when its examples or target output change.

**One hand-kept copy exists.** `recipe-validator` ships in `ai-automation-recipes` too (`.claude/skills/recipe-validator/`), so the recipe repo works without this library installed. This repo is canonical: copy the folder there in the same change. `scripts/check-copies.py` (weekly, `copies.yml`) fails on drift. Until 2026-11-27 `project-hub-scaffold` was the other copy; it lives in `project-hub` now.

> [!IMPORTANT]
> **Harvested skills are mirrors. Don't edit them here.** Since 2026-09-22 a weekly Skill Harvest job (Sun 08:00, `\AI-Automation-Tools-Org\Integrate-Projects\`) copies portable skills from the six org agent workspaces (`api-agent`, `business-agent`, `security-agent`, `media-agent`, `science-agent`, `religion-agent`) into `skills/domain/<domain>/`, byte for byte, by `harvest/auto-<date>` PR. [`docs/HARVEST.md`](./docs/HARVEST.md) lists every one with its source. Edit the skill in its workspace repo and the next harvest re-syncs it. An edit made here gets flagged, not merged back. The roadmap routine follows the same rule. The four `engineering` skills came from `fullstack-agent`, archived 2026-11-16; since 2026-11-22 they are Core (`skills/core/engineering/`), edited here by PR. `validate-skills.py` fails a Domain skill with no `mirrored` ledger row.

> [!NOTE]
> **Prefer one self-contained skill over a composite.** [`repo-docs-builder`](./skills/core/documentation/repo-docs-builder/SKILL.md) used to be an orchestrator that referenced three source skills (`readme-builder-mfs`, `readme-header-mfs`, `repo-docs-mfs`); on 2026-08-05 all four were merged into it and the three sources retired. The composite kept drifting out of sync with its sources, and the split forced a reader to load three files to build one README. If you're tempted to build a new "mega" skill that composes others, prefer folding the content into one skill with clear sections — and if you do build a composite, add a "keep synced" note here naming its sources.

> [!NOTE]
> **Keep synced — `business-plan-builder`.** Added 2026-08-17. Its eight analysis passes are condensed from the eight skills in a private Claude Code project template (its `.claude/skills/` folder, kept outside this repo): `business-analysis`, `competitive-intel`, `roi-modeling`, `decision-memos`, `product-spec`, `technical-architecture`, `build-estimation`, `shipping-discipline`. Per the note above this is a **fold-in, not a composite** — the content lives in `references/analysis-passes.md` so the skill is portable and doesn't need those eight files present. It also carries a travel copy of the `repo-docs-builder` header/tree/voice rules in `references/output-templates.md`, for the same reason; if `repo-docs-builder` is installed the skill defers to it. When either upstream changes, fold the relevant parts in by hand. There is no automatic sync.

> [!NOTE]
> **Keep synced — `web-house-style`.** Added 2026-10-13. Its tokens, components and phone rules were extracted from the org's live front ends: `index.html` and `docs/MAINTAINING.md` in `ai-automation-tools.github.io` (the reference, and the source-bar rule in its README), `src/web/assets.py` in `roundtable` (the icon sidebar), `hub/index.html` in `project-hub` (the drawer variant), and the 2026-10-13 mobile-polish commits in Roundtable, Cronsole, Edge-Radar, Edge Spectrum and Project Hub. No automatic sync: when the landing page's tokens, the accent list or the source-bar convention change, fold the change into `references/design-system.md` and both `assets/` starters by hand.

> [!NOTE]
> **Keep synced — `docs-site`.** Added 2026-12-04. Its `assets/` (`template.html`, `docs.css`, `docs.js`) and `scripts/build-docs.mjs` were extracted from Houston's docs in `houston-site` (`docs/`), the first site built with it; `scripts/docs.config.example.json` is the config that rebuilds them. Its tokens are `web-house-style`'s, so a token or theme-switch change there lands in `assets/docs.css` and `assets/template.html` in the same change. No automatic sync: an improvement made to a live docs section is folded back here by hand.

> [!NOTE]
> **Keep synced — `automated-dev-pipeline`.** Added 2026-09-23. A general skill for building, publishing and keeping repos current with scheduled agents, for a personal account or an organization. Its design rules, stage contracts, keep-current guidance and audit checklist were written from the live `ai-automation-tools` pipeline (stage prompts and runner in `~/.claude/routines/jobs/_org-pipeline/`, publish and security scripts in `GitHub-Org-Security/`). That pipeline's paths and parameter values are deliberately **not** in this repo: they're in `~/.claude/routines/jobs/_org-pipeline/reference-implementation.md`, which the skill points to. **This repo's copy is canonical.** Edit it here and reinstall with `install-skills.ps1 -AllAgents -Skill automated-dev-pipeline` (Claude Code, Codex + Kimi, agy, the Antigravity IDE and opencode; Kilo when installed), never in an installed copy, because the install wipes those folders. When the pipeline learns a new rule, fold it into the skill by hand. There is no automatic sync.

> [!NOTE]
> **Keep synced — `agent-workspace-builder`.** Added 2026-10-20. Its `scripts/` are the canonical copies of the checks the six Org_Agents workspaces (`api-agent`, `business-agent`, `security-agent`, `media-agent`, `science-agent`, `religion-agent`) carry in their own `scripts/`, and its `assets/upkeep-prompt.md` is the portable form of the live shared upkeep prompt in `~/.claude/routines/jobs/_workspace-refresh-prompt.md`. **This repo's copy is canonical.** When a script changes here, copy it into each workspace by PR; when the live prompt learns something portable, fold it into the asset by hand. There is no automatic sync.

> [!NOTE]
> **Keep synced — `repo-docs-builder` §0.** On 2026-08-05 the voice rules from the external `humanizer` skill (kept outside this repo) were adapted into `repo-docs-builder` §0 rather than referenced, so the builder needs one file to write a README. The copy is **condensed and docs-scoped**, not verbatim: it drops the essay-writing examples, adds §0.1 carve-outs so the house-style emoji headers / bold leftmost links / badges survive the pass, and softens the humanizer's blanket de-hyphenation rule (technical compounds like `end-to-end` keep their hyphens). If the upstream humanizer gains new patterns, fold the docs-relevant ones into §0.2 by hand — there is no automatic sync.

---

## Authoring a new skill

1. Apply the invoke-it-anywhere test (yes → Core here; no → the repo it's for, not this one), then create `skills/core/<category>/<skill-name>/SKILL.md`.
2. Write frontmatter: unique kebab-case `name` (== folder), and a trigger-rich `description` (capability first, then "Use when…").
3. Write the body: purpose, when-to-use, principles, a concrete step-by-step checklist, and explicit anti-patterns. Keep it self-contained.
4. Add optional assets only if they earn their place: `scripts/` for deterministic/repeatable work, `references/` for standards the body cites, `prompts/` for templates, `evals/` for tracked test cases. Put bulky examples/screenshots under the matching `resources/skill-data/` mirror path, not in the skill.
5. Update `README.md` (+ `SKILL-IDEAS.md`) per the standing instructions above.
6. The `skill-writer` skill, where your CLI has it installed, is the canonical guide for authoring — prefer it for structure/frontmatter questions.

**Good skill candidates** are narrow, repeatable tasks with a clear "done" state — the thing you'd otherwise re-explain every time. "Be a good engineer" is too broad to be a skill.

---

## Validating a skill

When asked to validate / review / audit skills, check:

- **Frontmatter** — parses as YAML; `name` present, kebab-case, unique, and equal to the leaf folder name; `description` present and **trigger-rich** (would the agent know *when* to load it from the description alone?).
- **Portability** — the leaf `<skill-name>/` folder is self-contained: no reference to conversation state, and any `scripts/`/`references/`/`prompts/` it cites actually exist at the paths named in the body.
- **Body quality** — has when-to-use, principles, a concrete checklist, and anti-patterns; no dangling "see above"; examples are concrete.
- **Scripts** — run on Windows with the repo's Python; paths are relative to the skill; no hardcoded secrets or machine-specific absolute paths.
- **Sync** — the skill appears in `README.md`'s category table; no stale row points at a moved/removed skill.
- **Live test** — invoke `/<skill-name>` on a real task and confirm the output follows the skill's own rules. Then test **auto-invocation**: phrase a request that should match the `description` and see whether the agent loads it unprompted; if not, tighten the description's trigger wording.

**Run `python scripts/validate-skills.py` first.** It's stdlib-only and checks every skill in both tiers: the frontmatter parses; `name` is kebab-case, matches its folder and is unique; `description` is 40–1,024 characters; every `references/…` and `prompts/…` path the body names exists (plus `scripts/…` and `evals/…` when the skill ships that folder, since a skill may name another repo's `scripts/`); the skill has a row in `README.md` (Domain: its domain folder's row) and in its tier README; every `resources/skill-data/` folder mirrors a real `skills/` path; and the `core` plugin in `.claude-plugin/marketplace.json` lists exactly the Core skill folders. It prints every failure and exits 1 if there are any. `.github/workflows/validate.yml` runs it on every push to `main` and every pull request, so a failing PR shows a red check. Fix the repo, never the rule. A path in another skill should be written with that skill's name in front (`cronsole/references/task-authoring.md`) so it isn't read as this skill's own.

**Then run `python scripts/check-links.py`.** Also stdlib-only, and also in `validate.yml`. It checks every relative link in every `README.md`, every `docs/*.md`, `site/index.html` and every `site/docs/*.html` page — Markdown links, `href`/`src` attributes, and the showcase's `github.com/ai-automation-tools/agent-skills/blob|tree/main/…` links back into this repo — and fails on any that don't resolve. It matches case exactly, as git and Linux CI do, so a `Docs/` link to `docs/` fails on Windows too. Web links and `#anchors` are skipped.

**If you changed `scripts/build-registry.py`, run `python scripts/build-registry.py`, then `--check`.** It writes the Cronsole catalog the site publishes (`site/registry/`: `index.json`, one file per template, one pack), checks each template against Cronsole's Registry v1 rules, and records a sha256 per file. Cronsole verifies those hashes over the exact bytes, so never edit a file in `site/registry/` by hand; `.gitattributes` keeps them LF. `validate.yml` runs `--check`. After a merge, `registry-drift.yml` runs `python scripts/check-registry-published.py` daily and fails when the hosted copy isn't the one on `main`: re-run the Showcase site workflow.

**If you changed `scripts/install-skills.ps1`, run `pwsh -NoProfile -File scripts/test-install-skills.ps1`.** Also in `validate.yml`. It installs every tier into a temp directory (never `~/.claude`) and asserts one `<dir>/<name>/SKILL.md` per leaf skill, that a bare run installs Core only, that `-Skill` narrows and `reports/` is dropped, and — in a scratch copy of `skills/` with one name duplicated — that the install throws and writes nothing. It also runs `-AllAgents` against a fake home in the temp directory: the three shared folders get Core, an absent CLI gets nothing, and an old copy in a folder `-AllAgents` no longer writes is removed while the user's own skills there stay. Then the safety cases: a hand-made same-named skill survives without `-Force`, a previous install (marked, or an unmarked copy of a shipped `SKILL.md`) is replaced, a retired folder linked to `~/.claude/skills` isn't deleted through, a locked file (Windows) leaves the old copy whole while the other skill installs and the run exits 1, and `-Ref` in a scratch git repo ships no untracked file and records the commit in the marker.

**If you changed a script inside a skill, run `python scripts/test-skill-scripts.py`.** It is in `validate.yml`. The Python file covers `recipe-validator/scripts/scan_recipes.py` (parsing, nutrition thresholds, the allergen cross-check and its false friends, the doneness check, the danger patterns, the CLI over a fixture folder). It works in a temp directory. The PowerShell helper tests moved with their skills on 2026-11-27 (`project-hub-scaffold` to project-hub, `cronsole-windows-jobs` to cronsole). A new helper script in a skill gets its checks added here, or a `.ps1` sibling for PowerShell.

**Then run `python scripts/lint-skill-safety.py`.** Also in `validate.yml`. It reads every text file under `skills/` for what `SECURITY.md` calls a vulnerability: a code block that runs `--dangerously-skip-permissions` without `--settings` (a deny file); a merge, visibility change, repo delete, force-push, `DRY_RUN=false` or money move with no gate (owner marker, confirm, never, stop…) within three lines; a real user folder (`C:\Users\<name>`), the maintainer's workspace root, a `*.ts.net` host or a non-placeholder email; a well-known credential shape (GitHub, Anthropic, OpenAI, AWS, Slack, Google, Resend keys, PEM private keys), printed redacted; and a skill that prescribes an unattended run without saying fetched content is data. Fix the skill. When a hit is a reviewed exception, add `{path, rule, match, why}` to `scripts/lint-skill-safety-allow.json`; an entry that matches nothing fails the run, so the list can't rot. A Domain skill's hit is fixed in its source workspace (`python scripts/lint-skill-safety.py <workspace>/skills` checks one before the harvest).

**Every Python script that has a `--self-check` runs it in `validate.yml`** (the `agent-workspace-builder` scripts, `check-org-layout.py`, `check-triggers.py`). The step finds them by grep, so a new one is covered without a workflow edit. Run `python <script> --self-check` after changing one.

**If you changed a Core skill's `description`, reinstall it and run `python scripts/check-triggers.py --skill <name>`.** It sends each request in `scripts/trigger-cases.json` to a fresh headless `claude -p` session in an empty folder and checks which skill loads. It tests the installed copy and spends tokens, so it's a local check, not CI. A new Core skill gets its cases added to the JSON.

Beyond that there is no test runner. Skill-specific `evals/` (e.g. `recipe-validator/evals/evals.json`) define that skill's test cases — use them when validating that skill. Ten Core skills ship them: `recipe-validator`, `task-router`, `html-email-templates`, `repo-docs-builder`, `business-plan-builder`, `news-images`, `agent-workspace-builder`, `automated-dev-pipeline`, `web-house-style` and `docs-site` (`project-hub-scaffold`'s went to project-hub with it).

---

## Conventions & hygiene

- **Windows-first.** PowerShell 7+ for shell work; forward slashes in paths/JSON work fine. Invoke Python scripts explicitly (`python skills/<name>/scripts/<script>.py …`).
- **Markdown.** These docs target both GitHub and Obsidian rendering — pure native markdown, GitHub-style callouts (`> [!NOTE]`), diagrams sparingly and only when they earn their place, never by default (matches the `repo-docs-builder` philosophy).
- **Never commit:** secrets (`.env*`, `*.key`), OS cruft, and per-skill `reports/` run output (all covered by `.gitignore` — verify before committing).
- **Git.** Remote is `ai-automation-tools/agent-skills`; changes reach `main` only through a PR, from `mike_desktop` or a job's own branch (moved from `michaelschecht/` 2026-09-09, renamed from `My-Custom-Skills` 2026-09-10; both old paths redirect, but repoint any clone with `git remote set-url`). Commit/push **only when Mike asks.** Imperative-mood subjects matching the existing log ("Organize skills into category folders"). Small, focused commits.
- **Read before editing.** Match the style and structure of the skill/doc you're changing. When a task targets one skill, read its `SKILL.md` (and its `references/`) first.

---

## Docs site

The user docs (installing, invoking, writing and testing skills) live at
**https://agent-skills.ai-automation-tools.dev/docs/**, built from `site/docs/` in this repo, so a
change and its page land in the **same PR**. They moved there from `docs/USING-SKILLS.md` on
2026-12-08 (org docs-site playbook). Project docs (`docs/ROADMAP.md`, `CHANGELOG.md`,
`SKILL-IDEAS.md`, `HARVEST.md`, `CATALOG.md`, `UPSTREAMS.md`, `OPEN-QUESTIONS.md`, this file,
`SECURITY.md`) stay in the repo; the docs sidebar links out to the first three and `SECURITY.md`.
Never add a user guide back to `docs/`, and link a user to a page, never to a repo guide.

**When a change needs a docs update:** a new or changed installer flag, target folder or default;
a change to the tiers, tool skills or where a skill must live; a CLI added to or dropped from
`-AllAgents`, or a CLI's folder or call syntax that changed; a new or changed validator, test or
CI check an author runs; a change to what a new Core skill needs; the Cronsole template's command
or schedule. Skill text, showcase copy, refactors and fixes no reader would notice need none.

**Page map:**

| Page | Covers |
|:---|:---|
| `index.html` | Introduction: the guide cards, links out to the roadmap, changelog and these rules |
| `skills-and-tiers.html` | What a skill is, Core and Domain, tool skills, the invoke-it-anywhere test, `SKILL.md` anatomy |
| `install.html` | Getting a clone, the four ways to install, the Claude Code plugin, every `install-skills.ps1` flag, what the installer protects, the Cronsole template |
| `agent-clis.html` | Where each agent CLI reads skills (`-AllAgents` targets), what follows from that, invoking a skill |
| `authoring.html` | Writing a new Core skill and every record it needs |
| `testing.html` | `validate-skills.py`, `check-links.py`, the installer and script tests, `check-triggers.py`, evals |

**How:** edit the HTML by hand; the pages are the source (the `docs-site` skill's converter ran once and
must not run over them again). A new `h2`/`h3` needs an `id`, `tabindex="-1"` and an outline entry.
**The sidebar is repeated in every page:** adding, renaming or removing a page edits every page's
sidebar, its neighbours' pagers and the intro's cards; `grep -c 'data-page' site/docs/*.html` must
give the same count for each. Never touch the homepage's generated `<!-- gen:... -->` blocks from
here. `check-links.py` checks every link in the pages.

**Every PR body has a `Docs site:` line:** `same PR` with the pages changed, or `no change` and why.

---

## Claude Code notes

Claude Code reads this file directly, so the repo has no `CLAUDE.md`. Keep every rule here; don't add one back.

- **Skills surface as `/skill-name`.** Use that to live-test a skill (`/<skill-name>` on a real task),
  then phrase a request that should match its `description` and check that Claude loads it unprompted.
- **`/skill-writer`** is the canonical authoring guide for structure and frontmatter questions, where it's installed.
- **User scope is `~/.claude/skills`.** `install-skills.ps1 -Core` writes there; never edit an installed
  copy, because the next install wipes it. Edit the skill here and reinstall. A scheduled sync should
  pass `-Ref origin/main` (after a fetch), so only reviewed, merged text reaches every session.

---

## When in doubt

- On skill structure/authoring: read the [docs site](https://agent-skills.ai-automation-tools.dev/docs/) (source: `site/docs/`), then the reference skills above, or use `/skill-writer`.
- On what to build next: [`docs/ROADMAP.md`](./docs/ROADMAP.md) for repo work, [`docs/SKILL-IDEAS.md`](./docs/SKILL-IDEAS.md) for skill ideas.
- On where a skill lives / how it's grouped: [`README.md`](./README.md) is the index of record.
- For ambiguous tasks (which category, rename vs new skill, edit vs review), ask one clarifying question rather than guess — a wrong assumption here means a multi-file rename.
