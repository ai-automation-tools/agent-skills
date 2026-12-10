# 🔪 diff-carve

> **Overview page.** The skill itself is [`SKILL.md`](../../../../../skills/core/engineering/diff-carve/SKILL.md) · [all Core skills](../../../../../README.md#-core-skills)

## What the skill does

[`diff-carve`](../../../../../skills/core/engineering/diff-carve/SKILL.md) carves an oversized git branch or pull request into a dependency-ordered stack of small, reviewable PRs and scores each layer 0 to 100 for reviewability. It is a hybrid skill: a zero-dependency Python helper (`scripts/carve.py`) computes the git merge-base diff, static import graph (TypeScript/JavaScript with `tsconfig` `paths` and `package.json` `imports`, Python `ast`, Go intra-module imports, PowerShell), connected components and reviewability scores, and can cut cumulative local layer branches via git plumbing without touching `HEAD` or the working tree. The skill body adds the judgment static imports miss — separating disconnected subgraphs, placing tests and migrations with the layer they belong to, and verifying each layer builds cleanly.

## About this folder

Supporting overview for the Core skill (originally a standalone CLI/Action repo, retired into `agent-skills` on 2026-12-10).
