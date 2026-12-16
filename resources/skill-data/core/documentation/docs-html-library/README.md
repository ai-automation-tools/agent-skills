# 🗂️ docs-html-library

> **Overview page.** The skill itself is [`SKILL.md`](../../../../../skills/core/documentation/docs-html-library/SKILL.md) · [all Core skills](../../../../../README.md#-core-skills)

## What the skill does

[`docs-html-library`](../../../../../skills/core/documentation/docs-html-library/SKILL.md) turns a folder of Markdown docs, such as a notes folder or an Obsidian vault, into a static HTML library that opens straight from disk. Every doc and every folder gets a page. A sidebar holds the folder tree and a search box, long docs get an "On this page" outline, and callouts, wikilinks, embeds, code, Mermaid diagrams and browser bookmark exports all render. The look is the [`web-house-style`](../../web/web-house-style/README.md) one: dark first, a Light / Dark switch, the content centred, a drawer on phones.

The Markdown stays the source of truth. The skill schedules a nightly rebuild (Task Scheduler, cron or launchd) that removes pages for deleted docs and only raises an alert when a run reports an issue.

It was extracted from a working library of more than 3,000 docs and 1,000 folders, which rebuilds in about 30 seconds.

| File | What it is |
|:---|:---|
| [`scripts/Build-DocsHtmlLibrary.ps1`](../../../../../skills/core/documentation/docs-html-library/scripts/Build-DocsHtmlLibrary.ps1) | The entry point: makes the venv, runs the build |
| [`scripts/build_library.py`](../../../../../skills/core/documentation/docs-html-library/scripts/build_library.py) | The builder (markdown-it-py, Pygments, PyYAML) |
| [`scripts/bookmarks.py`](../../../../../skills/core/documentation/docs-html-library/scripts/bookmarks.py) | Bookmark exports as pages; stdlib, with a `--self-check` |
| [`assets/library.css`](../../../../../skills/core/documentation/docs-html-library/assets/library.css) · [`assets/library.js`](../../../../../skills/core/documentation/docs-html-library/assets/library.js) | The stylesheet and script every library ships, with the favicon and fonts beside them |
| [`references/design.md`](../../../../../skills/core/documentation/docs-html-library/references/design.md) | Every layout and behaviour decision, and where to change it |
| [`references/scheduling.md`](../../../../../skills/core/documentation/docs-html-library/references/scheduling.md) | Setting up and checking the scheduled rebuild |

## Files

Nothing bulky is checked in here.

---

<p align="center">
  <a href="../../../../README.md">← Resources home</a> ·
  <a href="../../../../../skills/core/documentation/docs-html-library/SKILL.md">The skill →</a>
</p>
