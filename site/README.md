<h1 align="center">🖥️ Showcase site</h1>

<p align="center">
  <em>The Core catalog in a browser — one card per Core skill, each with a screenshot,<br>
  its capabilities, and a one-line install command.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/stack-vanilla_HTML_·_CSS_·_JS-F59E0B?style=for-the-badge" alt="Vanilla HTML, CSS and JavaScript">
  <img src="https://img.shields.io/badge/build_step-none-2ea44f?style=for-the-badge" alt="No build step">
  <a href="../README.md"><img src="https://img.shields.io/badge/↩-repository_root-6B7280?style=for-the-badge" alt="Repository root"></a>
</p>

---

Three files, an icon and an image folder. No framework, no `package.json`, nothing to compile.

## 📁 What's in here

| File | What it is |
|:---|:---|
| [**index.html**](./index.html) | The page: hero, the Core skill cards, the Domain and Project lists, the install commands, the Schedule it list of Cronsole templates, and a Resources block linking the repo's docs and the org home. Everything renders before JavaScript runs. The cards, filter chips, lists and counts sit between `<!-- gen:… -->` markers and are **generated** — don't hand-edit inside them. |
| [**showcase.json**](./showcase.json) | The hand-written card copy: each Core skill's glyph, tagline, feature bullets and screenshot `alt` text, plus the glyph for each Domain and Project group. Card order follows this file. |
| [**styles.css**](./styles.css) | The org house style (the [`web-house-style`](../skills/core/web/web-house-style/SKILL.md) skill): its dark token block and the `html.light` block, Inter + JetBrains Mono, the dot-grid ground, and this site's amber accent. Rules below the tokens use token names only. A card takes its colour from its `data-category`, which means a new category is one `--c-<name>` variable. |
| [**favicon.svg**](./favicon.svg) | The Agent Skills icon from the shared icon set, used as the favicon and the top-bar mark. Copy it from the set again if it changes there; don't redraw it. |
| [**script.js**](./script.js) | The Light \| Dark switch (key `agent-skills.theme`, dark by default), the phone menu sheet, scroll-spy, the typewriter hero, category filters, copy buttons, and the screenshot lightbox. |
| [**assets/img/**](./assets/img/README.md) | The screenshots, plus the naming rules the page follows. |
| [**assets/diagrams/**](./assets/diagrams/task-router.html) | Sources for any diagram that ships as an image. `task-router.html` is a 1600 × 1000 page that renders to `assets/img/task-router.webp`; edit it and screenshot it again if the tiers change. Also published pages that a skill's overview links to: `automated-dev-pipeline-workflow.html` is the interactive Archify diagram, generated from its JSON source in `resources/skill-data/` (don't hand-edit). |
| [**registry/**](./registry/index.json) | The **generated** Cronsole catalog (Registry v1): `index.json`, one file per template, one pack, each with a sha256 over its exact bytes. `scripts/build-registry.py` writes it (`--check` in CI); never edit it by hand. The page's Schedule it section reads `registry/index.json` live, with a static item for no-JavaScript visitors. `registry-drift.yml` checks the hosted copy daily. |
| [**docs/**](./docs/index.html) | The user docs at `/docs/`, in the [`docs-site`](../skills/core/web/docs-site/SKILL.md) layout: six hand-written HTML pages, `docs.css` (this site's tokens and amber accent) and `docs.js` (the shared theme key, search, copy buttons, outline). The pages are the source; edit them by hand. **The sidebar is repeated in every page**, so adding or renaming a page edits all of them. `AGENTS.md` (*Docs site*) has the page map and when a change needs a page update. |
| [**CNAME**](./CNAME) | `agent-skills.ai-automation-tools.dev`. Shipped inside the published folder so the custom domain re-asserts itself on every deploy. |

## 🚀 Run it

1. Open the page directly.

   ```powershell
   start index.html
   ```

2. Or serve the folder, which is the safer bet:

   ```powershell
   python -m http.server 8080 --directory site
   ```

   Then visit `http://localhost:8080`.

> [!TIP]
> Serve it rather than double-clicking the file: the shared consent script and the fonts load from other origins, which some browsers restrict over `file://`.

## 🖼️ Adding screenshots

Name the image after the skill and drop it into `assets/img/`:

```text
site/assets/img/task-router.webp
```

Then run `python scripts/build-showcase.py`. The generator looks the images up on disk and writes their paths into the card, so the browser never guesses at a filename (a guess that misses is a 404 in the console), and CI's `--check` fails until you do. Add `-2`, `-3` or `-4` to a name for extra shots in the lightbox gallery. A card with no image shows a placeholder, so you can fill them in a few at a time.

The table of expected filenames is in [`assets/img/README.md`](./assets/img/README.md).

## ✏️ Editing the copy

The **skills/ tree decides what's on the page**; [`showcase.json`](./showcase.json) only supplies the words. After adding, renaming or removing a skill, or editing its copy:

```powershell
python scripts/build-showcase.py          # rewrites the generated regions of index.html
python scripts/build-showcase.py --check  # what CI runs: fails if index.html is out of date
```

- **A new Core skill** gets a card even with no `showcase.json` entry: the tagline is the first sentence of its `description` and there are no bullets. Add an entry (glyph, tagline, features, alt) to give it real copy.
- **An entry for a skill that no longer exists** fails the check, so stale copy can't linger.
- **Reorder** cards by reordering `showcase.json`. Skills without an entry come last, alphabetically.
- **Domain and Project lists** follow the tree, alphabetically within each group; `showcase.json` only gives each group its glyph and order.
- Text outside the markers (hero copy, install blocks, section intros) is still hand-edited. Colours come from `data-category`, so a new category needs a `--c-<name>` variable in `styles.css`, once in `:root` and once, darkened to clear 4.5:1 on paper, in `html.light`.

## 🌐 Publishing

Live at **[agent-skills.ai-automation-tools.dev](https://agent-skills.ai-automation-tools.dev)**, linked from the org landing page at [ai-automation-tools.dev](https://ai-automation-tools.dev).

[`.github/workflows/pages.yml`](../.github/workflows/pages.yml) uploads this folder to GitHub Pages on any push to `main` that touches `site/`. Nothing is compiled — the artifact is the folder.

> [!NOTE]
> **The Pages source is a workflow, not a branch folder.** Classic Pages only offers `/` or `/docs` as a source directory, and this site lives in `/site` — so the deployment runs as an Action instead. Leave the repo's Pages setting on **GitHub Actions**; switching it back to *Deploy from a branch* silently stops publishing this folder.

Any static host works the same way: serve `site/` as the document root.

## 🚧 Action items

What's left before this page is finished, in rough order of what matters most.

### 📸 Screenshots

Every card has an image now.

- [ ] Decide whether the four seeded `repo-docs-builder` images stay. They're rendered examples lifted from the skill's own `resources/` folder, so they show the output a run produces rather than the skill at work.
- [x] Compress what goes in. Every showcase image is WebP: the 13 PNGs went 967 KB to 319 KB. *(2026-11-11)*

### 🌐 Hosting

Published by [`pages.yml`](../.github/workflows/pages.yml) to `agent-skills.ai-automation-tools.dev`.

- [x] Turn on GitHub Pages, source **GitHub Actions**, publishing `site/`.
- [x] Add the URL to the repo's About panel so people can find it from GitHub.
- [x] Add an `og:image` (a 1200 × 630 crop of the hero) and a `twitter:card`: `assets/img/og.png`, `summary_large_image`. Re-capture it when the hero changes. *(2026-11-11)*

### 🔁 Copy that drifts

Since 2026-10-05 the cards, chips, group lists and counts are generated from the `skills/` tree and CI fails when the page falls behind. What's left is the wording in `showcase.json`, which is still hand-written.

- [ ] Re-read the taglines and feature lists in `showcase.json` against the current `SKILL.md` files.
- [x] Pick a sync story: `scripts/build-showcase.py` generates the cards from the tree and `showcase.json`, checked in CI. *(2026-10-05)*
- [x] Re-check the project list against `skills/projects/`: generated from the tree now, along with the Domain list. *(2026-10-05)*

### ♿ Accessibility

- [x] Give the filter chips `aria-pressed`, so the selected category is announced instead of only coloured. *(2026-10-19)*
- [x] Keep focus inside the lightbox while it's open. Closing it already hands focus back to the card that opened it. *(2026-11-11)*
- [x] Rewrite the screenshot `alt` text to describe the image itself rather than name the skill. Card images use `alt`, lightbox extras use `alts` in `showcase.json`. *(2026-11-11)*
- [x] Check the faint text colour against the card background. Gone with the house-style move: the page uses the shared `--fg-4`/`--fg-5` scale, whose light values are measured on `#fafafa`. *(2026-10-19)* Dark `--fg-4` re-measured at 3.8:1 on cards and raised to `#7e7e87` (4.6:1+). *(2026-11-11)*

### 🧹 Smaller things

- [ ] Test the breakpoints on a real phone. The house-style phone pass was checked at 390px in an emulator (no sideways scroll, nav in a menu sheet, tap targets 36px+), not on a device.
- [ ] Fill the last grid row. Ten cards in three columns leaves one card alone on the last row; `grid-column: span 3` on it, or `span 2` on two cards above it, would close the gap, or leave it as is.
- [x] Give the hero panel a no-JS fallback line, so it isn't blank when the script fails to load. It now ships with one skill's frontmatter in the markup. *(2026-10-19)*
- [x] Add `site/` to the layout diagram in `CLAUDE.md`.
- [x] Add a link check across the READMEs and the card links, so a renamed skill fails loudly instead of 404ing quietly: `scripts/check-links.py`, in CI. *(2026-10-08)*

---

<p align="center">
  <a href="../README.md">← Repository home</a> ·
  <a href="../skills/core/README.md">Core skills</a> ·
  <a href="https://agent-skills.ai-automation-tools.dev/docs/">Using skills</a>
</p>
