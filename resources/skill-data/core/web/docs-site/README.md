# 📚 docs-site

> **Overview page.** The skill itself is [`SKILL.md`](../../../../../skills/core/web/docs-site/SKILL.md) · [all Core skills](../../../../../README.md#-core-skills)

## What the skill does

[`docs-site`](../../../../../skills/core/web/docs-site/SKILL.md) builds a traditional docs section on a static site: a grouped sidebar, the article, and an "On this page" outline that follows the scroll. Search covers every page without an index file, code blocks get Copy buttons, and on a phone the sidebar opens as a sheet. It uses the [`web-house-style`](../web-house-style/README.md) tokens and theme switch, with no build step. Its converter turns a repo's Markdown guides into the pages and rewrites their links, so a project's docs can move off GitHub and onto its site.

![A docs-site page: grouped sidebar, the Setup article with a code block, and the On this page outline](../../../../../site/assets/img/docs-site.webp)

The first site built with it is [Houston's docs](https://houston.ai-automation-tools.dev/docs/), shown above. The skill ships that config as [`docs.config.example.json`](../../../../../skills/core/web/docs-site/scripts/docs.config.example.json).

| File | What it is |
|:---|:---|
| [`assets/template.html`](../../../../../skills/core/web/docs-site/assets/template.html) | The page shell, with `{{…}}` placeholders |
| [`assets/docs.css`](../../../../../skills/core/web/docs-site/assets/docs.css) · [`assets/docs.js`](../../../../../skills/core/web/docs-site/assets/docs.js) | The layout and components; theme, menu, copy, scrollspy and search |
| [`scripts/build-docs.mjs`](../../../../../skills/core/web/docs-site/scripts/build-docs.mjs) | The one-shot Markdown-to-pages converter (Node, needs `marked`) |

## Files

Nothing bulky is checked in here. The screenshot is the showcase site's, in [`site/assets/img/`](../../../../../site/assets/img/README.md).

---

<p align="center">
  <a href="../../../../README.md">← Resources home</a> ·
  <a href="../../../../../skills/core/web/docs-site/SKILL.md">The skill →</a>
</p>
