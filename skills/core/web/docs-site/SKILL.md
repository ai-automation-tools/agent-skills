---
name: docs-site
description: >-
  Build or extend a traditional docs section on a static org site: a three-pane reference layout
  (grouped sidebar, article, "On this page" outline) with search that needs no index file, copy
  buttons on code, an outline that tracks the scroll, a phone menu sheet and the Light | Dark theme,
  on web-house-style tokens with no build step. Includes a converter that turns a repo's Markdown
  guides into the pages and rewrites their links. Use when the user wants a docs page, docs site,
  user guide, documentation or reference section on a project site; wants docs moved out of a repo
  and onto its site; or wants a page added to, or the sidebar changed in, a docs section built this
  way. Not for a README (repo-docs-builder), a one-page landing site (web-house-style), or a site
  that already runs a docs generator.
---

# Docs site

A docs section is a `docs/` folder on a static site, next to its homepage: one HTML page per guide,
plus `docs.css` and `docs.js`. It looks like the reference docs people already know (a grouped
sidebar on the left, the article in the middle, the page's outline on the right) and it wears the
org's house style. There is no generator and no build step: after the first conversion, the HTML
pages are the source.

It was built for `houston.ai-automation-tools.dev/docs/` on 2026-12-04, when Houston's user guides
moved from its repo to its site. `scripts/docs.config.example.json` is that config.

**Pair it with `web-house-style`.** That skill owns the tokens, the theme switch, the source bar,
the accent list and the fonts; this one owns the docs layout. Read it first if the site isn't
already in the house style.

## What ships

| File | What it is |
|:---|:---|
| `assets/template.html` | The page shell: source bar, top bar (site nav, search, theme switch, menu button), the three panes, footer. `{{…}}` placeholders |
| `assets/docs.css` | The tokens (same names and values as the homepage) and every docs component |
| `assets/docs.js` | Theme switch, phone menu, copy buttons, outline scrollspy, search |
| `scripts/build-docs.mjs` | Markdown to pages, one shot. Fills the template, rewrites links, copies `docs.css`, `docs.js` and the fonts |
| `scripts/docs.config.example.json` | A real config (Houston's): sidebar groups, page sources, site details |

## The layout

- **Three columns** on a wide screen: `248px minmax(0,1fr) 216px`, capped at 1400px. Sidebar and
  outline are sticky under the top bar.
- **Below 1180px** the outline goes. **Below 900px** the sidebar becomes a sheet that opens from the
  menu button, set just under the top bar by `docs.js`, with Escape to close. **Below 600px** the phone
  rules from web-house-style apply (16px search field, 36 to 40px targets).
- **Sidebar:** 3 or 4 labelled groups of 2 to 4 pages, the Introduction first. Repo-only documents
  (roadmap, changelog, design decisions) are links out, marked with an arrow, never copied.
- **Article:** a group crumb, the `h1`, a one-sentence lede, the prose, a Previous / Next pager in
  sidebar order, and an "Open an issue" line.
- **Outline:** every `h2` and `h3` (indented). Each heading has an `id` and `tabindex="-1"`. Ids are
  the heading text, lowercased, punctuation dropped, spaces to hyphens.
- **Prose components:** a code block is `.code` with a bar naming the language and a Copy button;
  a table sits in a `.table-wrap` that scrolls sideways on its own (`tabindex="0"`, `role="region"`);
  GitHub alerts (`> [!NOTE]`) become `.callout` boxes; the intro page's guide list is `.cards`.
- **Search** fetches every sidebar link marked `data-page` on first focus, parses each page, and
  indexes its lede and its `h2`/`h3` sections. There's no index file to keep current, but it needs
  the site served over http (a `file://` preview says so). Ctrl+K or `/` focuses it.
- **Scrollspy** uses CSS `scroll-target-group: auto` with `:target-current` where the browser has it,
  an IntersectionObserver elsewhere, and keeps `aria-current` on the outline link either way.

## Rules that keep it working

1. **The sidebar is repeated in every page.** No build step means no include. Adding, renaming or
   moving a page edits the sidebar of every page and the pagers of its neighbours. Write that rule
   into the site repo's `AGENTS.md` so the next agent does it.
2. **One theme key.** `site.themeKey` is the homepage's `localStorage` key, so the switch carries
   across. Read it from the homepage's pre-paint script; don't invent a second one.
3. **One accent:** the site's, from web-house-style's per-site list, dark value and 700 shade.
4. **One copy of each guide.** Once a guide is on the site, the repo's Markdown copy is deleted and
   every link to it points at the site. Two copies drift within a week.
5. **Fonts are self-hosted** at the site's `fonts/`; the pages load `../fonts/`. The converter copies
   web-house-style's pair there when they're missing. Never Google Fonts.
6. **Docs move with code.** The source repo's `AGENTS.md` gets a *Docs site* section that says:
   - where the docs live (the site URL and the site repo's clone path);
   - **when a change needs a docs update:** a new feature or changed behaviour; a fix to a bug the
     docs describe, work around or list as a limit; a setting, env variable, file location, command,
     shortcut, menu item or API/MCP tool added, renamed or removed; a security-model change.
     Refactors, tests and changes no user can notice need none;
   - **a page map:** which area of the app each page covers;
   - **how:** edit the HTML on a `docs/<topic>` branch in the site repo, link the two PRs both
     ways, and merge the site PR when the app PR merges;
   - **a `Docs site:` line in every PR body:** the site PR's link, or `no change` with the reason.
     A scheduled run that can't reach the site clone lists the pages to change there and leaves its
     item open;
   - and its *Done means* counts the site pages among the docs that must be true.

   The site repo's `AGENTS.md` says the reverse: the docs follow the app, pages are edited by hand,
   and a docs PR links the app PR. Houston's two `AGENTS.md` files are the reference.

## Workflow: move a repo's docs onto its site

1. **Inventory.** List the repo's Markdown. User docs (setup, features, how-to, reference) move;
   project docs (roadmap, changelog, decisions, audits, `AGENTS.md`) stay in the repo and become
   links out. Note where each user doc is linked from: READMEs, other docs, code strings.
2. **Group the pages** into the sidebar and write a one-line `desc` for each (the intro page's
   cards, and the lede when a guide has none).
3. **Write the config.** Copy `scripts/docs.config.example.json` into the folder that holds both
   clones and change every value. `repo.clone` and `out` are relative to the config. Keep the config
   out of both repos.
4. **Convert.** In a scratch folder outside both repos: `npm install marked`, then
   `node <skill>/scripts/build-docs.mjs <config>`. The converter:
   - drops the repo-docs chrome (a centered title block up to the first `---`, the centered
     prev/next footer, back-to-top lines) and takes the lede from the block's `<em>` tagline;
   - strips emoji from headings and text and gives each heading its id;
   - rewrites links: a migrated page becomes its `.html` (fragments remapped from GitHub's slugs to
     these ids), any other repo path becomes a GitHub `blob/<branch>/` link;
   - fills the template, writes `docs.css` with the site's accent and `docs.js` with its theme key.
5. **Read every page.** Check for leftover `.md"` links, raw HTML that came through from the
   Markdown, headings that read badly without their emoji, and an outline that's too long (an
   outline over ~20 entries usually means `h3`s that should be `h4`s). Fix the HTML by hand; it's the
   source from now on.
6. **Wire the site.** The homepage gets a Docs link in its nav and phone menu and a Docs card where
   it lists resources; any deep link it had into the repo's guides points at the page instead. The
   site's README and `AGENTS.md` describe `docs/` and rule 1.
7. **Preview over http** (`python -m http.server` at the site root) and run the checks below.
8. **Open the source-repo PR:** delete the migrated Markdown, rewrite every link to it (grep the
   whole repo for the old paths, error messages and comments included) to
   `https://<site>/docs/<page>.html`, add rule 6's *Docs site* section to its `AGENTS.md`, and a
   changelog line.
9. **Merge the site PR first.** Wait until the new pages answer 200 on the live domain (`curl -I`),
   then merge the source-repo PR. The other order leaves the repo's links pointing at nothing.

## Workflow: change a docs section built this way

- **Edit a page:** edit its HTML. A new `h2`/`h3` needs an `id`, `tabindex="-1"` and an outline
  entry; search picks it up by itself.
- **Add a page:** copy a sibling page, replace the crumb, `h1`, lede, prose and outline, set the
  `<title>`, description, canonical and `og:` tags, then apply rule 1: the link in every page's
  sidebar (with `data-page`, and `aria-current="page"` only on its own page), the pagers either side,
  and a card on the intro page.
- **Remove or rename a page:** the same edits in reverse, plus every link to it, on the site and in
  the source repo.

## Verify

- [ ] 1400px: three panes; 1000px: no outline; 390px: the menu opens the sidebar under the top bar,
      nothing scrolls sideways, the search field is 16px.
- [ ] Both themes, and the choice carries over from and back to the homepage.
- [ ] Search finds a term from a section deep in another page, and the result lands on its heading.
- [ ] Copy puts the block's text on the clipboard and says "Copied".
- [ ] Scrolling moves the outline's highlight; Tab reaches the skip link first.
- [ ] Every sidebar is identical apart from `aria-current`: `grep -c 'data-page' docs/*.html` gives
      the same count for each page.
- [ ] No link points at a deleted Markdown file, on the site or in the source repo.
- [ ] No console errors; no request to a font host.

## Anti-patterns

- **A docs generator, bundler or framework** added to a static site to get a sidebar. Repeating the
  sidebar is cheaper than a build step.
- **A search index file** that has to be rebuilt; the pages are the index.
- **Keeping the Markdown in the repo** "for GitHub readers" beside the site copy.
- **Merging the source repo first**, or deleting its guides before the site serves the pages.
- **Re-running the converter** over pages that were hand-edited since; it overwrites them.
- **A second theme key, accent or font source** for the docs; they share the homepage's.
- **Emoji in headings**, a heading without an id, or a sidebar that differs from page to page.
