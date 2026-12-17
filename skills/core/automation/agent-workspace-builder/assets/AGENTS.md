# AGENTS.md: ⟨Workspace name⟩

⟨Two sentences: what this workspace delivers, and what it never does.⟩ Repo: `⟨owner/repo⟩`.
Inside a target repo with its own agent docs, those win on anything repo-specific.

## Branch and ship

Work on `⟨working-branch⟩` (in your own clone or fork, any branch but `⟨deploy-branch⟩`). Push it and open a PR
into `⟨deploy-branch⟩`; ⟨owner⟩ merges. Never merge into `⟨deploy-branch⟩` locally, never force-push.

## The one rule

**⟨The failure an LLM is most likely to commit in this field, in one line.⟩**

⟨One or two sentences on how the failure looks, so the agent spots it in its own output.⟩ So:

- ⟨What is demanded instead, as a check the agent runs. Name the script and its command: the script is the claim.⟩
- ⟨…⟩

If you couldn't check it, say so. ⟨One field example of an honest gap.⟩

## Work folders

| Path | Rule |
|:---|:---|
| ⟨`work-folder/`⟩ | ⟨Only what the tree doesn't show: immutable, append-only, gitignored, one file per source⟩ |

## Field conventions

⟨Only what a strong model would get wrong untold: house tags, citation format, reporting guidelines, terminology.
No generic advice. Delete the section if empty.⟩

## Guardrails

- Secrets: values in `.env` (gitignored), names in `.env.example`; scripts load it with `scripts/envfile.py`.
  Never read `.env` yourself.
- ⟨Field never-dos not already in the one rule or a rule file. Confirm before deleting anything in ⟨record folders⟩.⟩
- Detail: ⟨[`.claude/rules/<rule>.md`](.claude/rules/<rule>.md), one link per rule⟩. Codex sees the rules only
  through these links.

## Pointers

- Commands, skills, agents: [`docs/reference/CAPABILITIES.md`](docs/reference/CAPABILITIES.md) (generated; don't
  restate it).
- Check [`docs/intel/`](docs/intel/README.md) before ⟨version / pricing / threat / platform⟩ advice; start web
  research at [`docs/reference/RESOURCES.md`](docs/reference/RESOURCES.md).
- `.codex/` and `.agents/` are generated from `.claude/` and `.mcp.json` by `scripts/gen-vendor-configs.py`: edit
  the source and rerun. What doesn't carry over: [`docs/reference/OTHER-CLIS.md`](docs/reference/OTHER-CLIS.md).

## Automations and standing defaults

Scheduled jobs open PRs on `roadmap/auto-*` and `⟨workspace/refresh-*⟩` and never merge (scopes:
[`docs/operations/README.md`](docs/operations/README.md)). Changes to `.claude/settings.json`, `.claude/hooks/` and
`.mcp.json` wait for a person.

A job decides these without asking, by a proposal in
[`docs/operations/OPEN-QUESTIONS.md`](docs/operations/OPEN-QUESTIONS.md) that proceeds after seven days unless
⟨owner⟩ says no:

- **Visibility:** ⟨private / headed public⟩. Only ⟨owner⟩ changes it.
- **Real targets:** ⟨what a job may pick on its own⟩.
- **Third-party skills, MCP servers, tools:** written up first, adopted by proposal, never installed silently.

Always wait for ⟨owner⟩: spending money; accounts, keys or credentials; making anything public; outward actions
⟨posting, emailing, scanning⟩; widening what an agent may do.

## Claude Code only

⟨Optional. The hooks `.claude/settings.json` registers, what they need (`pwsh` on PATH) and whether they fail open.
Why each permission is what it is: [`.claude/settings.md`](.claude/settings.md).⟩
