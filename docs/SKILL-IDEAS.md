# Skill Ideas

A running backlog of candidate skills to build. Move an idea into the [Skills table](../README.md) once it ships.

> [!NOTE]
> These are unbuilt ideas, not existing skills. Add, refine, or strike through entries freely.

## Backlog

| Idea | What it would do |
|:---|:---|
| ~~**repo-doc-structure**~~ | ~~Scaffold a repo's documentation layout — standard `docs/` tree, README/CONTRIBUTING/CHANGELOG stubs, and a consistent structure across projects.~~ Retired 2026-11-11: [`repo-docs-builder`](../skills/core/documentation/repo-docs-builder/SKILL.md) covers it (layout, docs tree, README at every level, ROADMAP and CHANGELOG). |
| ~~**commit-msg-writer**~~ | ~~Write clean, imperative-mood commit messages matched to a repo's existing log style (conventional vs. plain).~~ Shipped 2026-12-31: [`commit-msg-writer`](../skills/core/engineering/commit-msg-writer/SKILL.md). |
| **changelog-keeper** | Maintain a `CHANGELOG.md` in Keep-a-Changelog format from a range of commits. |
| **obsidian-note-author** | Author Obsidian-flavored notes with correct frontmatter, wikilinks, callouts, and tags for the AI Lab vault. |
| **pr-describer** | Generate a structured pull-request description (summary, changes, test plan) from a diff. |
| **env-doctor** | Audit a repo for missing `.env.example` entries and undocumented environment variables. |
| **api-reference-writer** | Produce REST/endpoint reference docs from route definitions, using consistent envelope conventions. |

## Notes on scope

Good skill candidates are **narrow, repeatable tasks with a clear "done" state** — the kind of thing you'd otherwise re-explain to the agent every time. If an idea is really "be a good engineer," it's too broad to be a skill.

Before building, check the existing [`repo-docs-builder`](../skills/core/documentation/repo-docs-builder/SKILL.md) skill for structure. See [Write a skill](https://agent-skills.ai-automation-tools.dev/docs/authoring.html) on the docs site for the authoring workflow.
