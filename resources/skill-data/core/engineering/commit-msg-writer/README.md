# ✍️ commit-msg-writer

> **Overview page.** The skill itself is [`SKILL.md`](../../../../../skills/core/engineering/commit-msg-writer/SKILL.md) · [all Core skills](../../../../../README.md#-core-skills)

## What the skill does

[`commit-msg-writer`](../../../../../skills/core/engineering/commit-msg-writer/SKILL.md) writes a commit message in the style a repo already uses. It reads the written rules (a contributing guide, a commitlint config) and `git log` first, settles whether the repo is Conventional Commits or plain, and then describes the staged diff. It doesn't invent a reason the diff doesn't give, and it commits only when asked.

## Example

The same change, an uploader that retries on a timeout, in two repos:

| The repo's log reads | The message's subject |
|:---|:---|
| `Cache the parsed config`, `Drop Node 18`, `Handle empty playlists` | `Retry uploads that time out` |
| `feat(cli): add --json`, `fix(upload): reject empty files` | `fix(upload): retry on timeout` |

## About this folder

Supporting overview for the Core skill. The skill is a single `SKILL.md` with no scripts; its test cases are in [`evals/`](../../../../../skills/core/engineering/commit-msg-writer/evals/evals.json).
