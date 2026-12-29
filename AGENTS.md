# AGENTS.md — Agent Skills

> **Repo:** `github.com/ai-automation-tools/agent-skills` (public) · **Branch:** work on `mike_desktop`, push it, and open a PR into `main`; scheduled jobs open PRs from their own branches (`roadmap/…`, `harvest/…`, `docs/…`). `main` is the deploy branch: never commit to it locally. Imperative-mood subjects matching the log.

A collection of Agent Skills: `SKILL.md` folders an agent loads only when invoked. The
[`README.md`](./README.md) is the index of record; the [docs site](https://agent-skills.ai-automation-tools.dev/docs/)
covers installing, writing and testing skills.

## Where a skill goes

One question decides: **would you invoke it from a repo other than the one it was written for?**

- **`skills/core/<category>/<name>/`**: portable, assumes nothing about the cwd. A short, hand-picked
  list installed at user scope (`install-skills.ps1 -Core`, the default). **A new skill you write here is Core.**
- **`skills/domain/<domain>/<name>/`**: mirrors of the org agent workspaces' portable skills, copied byte
  for byte by the weekly Skill Harvest (`harvest/auto-<date>` PRs; schedule and ledger in
  [`docs/HARVEST.md`](./docs/HARVEST.md)). Opt-in install (`-Domain`). **Never author or edit one here**:
  edit it in its workspace repo and the next harvest re-syncs it; an edit here gets flagged, not merged
  back. `validate-skills.py` fails a Domain skill with no `mirrored` ledger row. The `engineering`
  skills are Core, edited here.
- **Not here:** a skill for one org repo (it names that repo's files, schema, commands or protocol)
  lives in that repo's `skills/` or `.claude/skills/`. A skill for *using* an org tool lives in that
  tool's repo, and `scripts/tool-skills.json` makes the installer fetch it with Core: add a row there,
  not a folder here. [`docs/CATALOG.md`](./docs/CATALOG.md) (generated) lists every skill in the org's public repos.

## Names and folders

- Skills install **flat** as `<skills-dir>/<name>/`, so `name` must be unique **across the whole repo**
  (the installer throws on a collision), and it must equal the leaf folder name. Kebab-case, no personal
  or project suffixes. Claude Code reserves `synced` and `anthropic-skills`.
- The leaf folder is the portable unit: self-contained, nothing that assumes the repo around it.
- **`resources/skill-data/<tier>/…/<name>/`** mirrors the `skills/` path and holds bulky material about
  a skill (examples, screenshots, sample reports), so the skill stays lean. Its `README.md` is the
  skill's **overview page**, which the README tables link to, so every Core skill needs one. It starts
  with `# <emoji> <name>` and a `> **Overview page.**` line linking the skill's `SKILL.md`.
- Inside a skill, `evals/` is tracked test cases; `reports/` is gitignored run output. Never mix them up.
- A path in another skill is written with that skill's name in front (`cronsole/references/task-authoring.md`)
  so the validator doesn't read it as this skill's own.

## When you add, rename, remove or recategorize a skill

Update all of these in the same change:

1. The invoke-it-anywhere test above.
2. `README.md` (for Core, the category table) and `skills/core/README.md` or `skills/domain/README.md`.
3. `docs/SKILL-IDEAS.md`, if the skill came from the backlog.
4. Leaf folder, `name:` and the `resources/skill-data/` mirror path all agree.
5. `python scripts/build-showcase.py` (CI fails if you forget). A Core skill also needs its card copy in
   `site/showcase.json`; a renamed or removed one leaves it.
6. A new category: `README.md`'s "Structure" prose and, if relevant, the docs site.
7. A Core skill added, moved, renamed or removed: the `core` plugin's `skills` list in
   `.claude-plugin/marketplace.json` (`validate-skills.py` fails when it and `skills/core/` differ).

Before finishing an edit to any skill, grep `skills/` for its `name` and update dependents in the same
commit, and refresh its `resources/skill-data/` folder when its examples or output change.

**Before editing a skill, check [`docs/UPSTREAMS.md`](./docs/UPSTREAMS.md) › Skills with an upstream
source:** several are folds of upstream sources with no automatic sync, and some (`recipe-validator`,
`automated-dev-pipeline`, `agent-workspace-builder`) are canonical here with copies elsewhere that you
update in the same change.

## Checks

```powershell
python scripts/validate-skills.py      # every SKILL.md and the indexes; run before every PR
python scripts/check-links.py          # every relative link in READMEs, docs/ and site/ (case-sensitive)
python scripts/lint-skill-safety.py    # skill text against SECURITY.md; reviewed exceptions in lint-skill-safety-allow.json
python scripts/build-registry.py; python scripts/build-registry.py --check   # after changing build-registry.py
pwsh -NoProfile -File scripts/test-install-skills.ps1                         # after changing install-skills.ps1
python scripts/test-skill-scripts.py   # after changing a script inside a skill (new helpers get checks here)
python <script> --self-check           # after changing a script that has one
python scripts/check-triggers.py --skill <name>   # local only (spends tokens): after a Core description change, reinstall first
```

All but `check-triggers.py` run in `validate.yml` on every PR. Fix the repo, never the rule. Never
hand-edit `site/registry/` (Cronsole verifies its bytes) or `docs/CATALOG.md`. What each check
asserts: [testing](https://agent-skills.ai-automation-tools.dev/docs/testing.html). A skill's own
`evals/` are its test cases; use them when validating that skill.

## Installing

Never edit an installed copy: the next install wipes it. Edit the skill here and reinstall. A
scheduled sync passes `-Ref origin/main` (after a fetch), so only reviewed, merged text reaches every session.

Markdown here must render in both GitHub and Obsidian: native Markdown, GitHub-style callouts.

## Docs site

The user docs live at **https://agent-skills.ai-automation-tools.dev/docs/**, built from `site/docs/`
in this repo, so a change and its page land in the **same PR**. Project docs (`docs/`, this file,
`SECURITY.md`) stay in the repo. Never add a user guide back to `docs/`, and link a user to a page,
never to a repo guide.

**When a change needs a docs update:** a new or changed installer flag, target folder or default;
a change to the tiers, tool skills or where a skill must live; a CLI added to or dropped from
`-AllAgents`, or a CLI's folder or call syntax that changed; a new or changed validator, test or
CI check an author runs; a change to what a new Core skill needs; the Cronsole template's command
or schedule. Skill text, showcase copy, refactors and fixes no reader would notice need none.

| Page | Covers |
|:---|:---|
| `index.html` | Introduction: the guide cards, links out to the roadmap, changelog and these rules |
| `skills-and-tiers.html` | What a skill is, Core and Domain, tool skills, the invoke-it-anywhere test, `SKILL.md` anatomy |
| `install.html` | Getting a clone, the four ways to install, the Claude Code plugin, every `install-skills.ps1` flag, what the installer protects, the Cronsole template |
| `agent-clis.html` | Where each agent CLI reads skills (`-AllAgents` targets), what follows from that, invoking a skill |
| `authoring.html` | Writing a new Core skill and every record it needs |
| `testing.html` | Every check, `check-triggers.py`, evals |

**How:** edit the HTML by hand per the `docs-site` skill; never re-run its converter over the pages.
Never touch the homepage's generated `<!-- gen:... -->` blocks from here.

**Every PR body has a `Docs site:` line:** `same PR` with the pages changed, or `no change` and why.
