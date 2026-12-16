---
name: docs-html-library
description: >-
  Turn a folder of Markdown docs (a notes folder, an Obsidian vault, a docs tree) into a static HTML
  library that opens straight from disk: one page per doc, a page per folder, a sidebar folder tree
  with search, an "On this page" outline, callouts, wikilinks, code highlighting, Mermaid, browser
  bookmark exports rendered as pages, and the dark-first Light | Dark house look. Keeps the Markdown
  as the source of truth and schedules a nightly rebuild so the HTML follows every edit. Use when the
  user wants their docs, notes or vault as HTML, a browsable or offline HTML copy of a Markdown
  folder, an HTML mirror kept in sync with the source, a scheduled or automatic rebuild of one, or a
  library built this way restyled, fixed or extended. Not for a docs section on a project website
  (docs-site), a single page or README, or a site that already runs a static site generator.
---

# Docs HTML library

Renders a Markdown folder into a mirror of static HTML pages that works from `file://` with no
server, then keeps it current on a schedule. The Markdown is never touched: the library can be
deleted and rebuilt at any time, so "keep both" is the default and switching the source of truth to
HTML is a separate decision for the user.

Everything ships in the skill:

| File | What it is |
|:---|:---|
| `scripts/Build-DocsHtmlLibrary.ps1` | The entry point (PowerShell 7). Makes a venv on first run, then calls the builder |
| `scripts/build_library.py` | The builder: discovery, Markdown rendering, link rewriting, pages, tree and search data |
| `scripts/bookmarks.py` | Renders browser bookmark exports (Netscape format) as pages. Stdlib only; `--self-check` |
| `scripts/requirements.txt` | markdown-it-py, mdit-py-plugins, Pygments, PyYAML |
| `assets/` | `library.css`, `library.js`, `favicon.svg`, `fonts/` (Inter, JetBrains Mono, OFL licences) |
| `references/design.md` | Every layout and behaviour decision, and how to change each |
| `references/scheduling.md` | Nightly rebuild on Windows Task Scheduler, cron or launchd, with alerting |

## What the library does

- **One page per doc.** `X.md` becomes `X.html` beside it; a folder's `README.md` (or `index.md`)
  becomes its `index.html`. Every folder that holds docs, and every ancestor, gets a page.
- **Folder pages.** With a README, the README alone. Without one, the folder name and a card list
  of its subfolders (with doc counts and summaries) and docs. No extra "In this folder" bar.
- **Navigation.** A fixed sidebar with the library name, a search box (`/` focuses it) over titles,
  paths, summaries and tags, and a lazy folder tree that opens to the current page. Breadcrumbs in
  the top bar. Docs with 3+ headings get an "On this page" outline to the right.
- **Rendering.** Front matter shows as an "Updated" date and `#tags`; GitHub and Obsidian callouts,
  `[[wikilinks]]` and `![[embeds]]`, task lists, footnotes, Pygments highlighting, Mermaid (CDN).
- **Links.** Links to docs go to their pages. Links to anything else (images, PDFs, scripts) point
  back at the original file by relative path, so nothing is copied. Absolute `file:///` links to a
  doc in the library open its page. Site-root `/x` links and links already broken in the source are
  left as written.
- **Bookmark exports.** An `.html` file starting `<!DOCTYPE NETSCAPE-Bookmark-file` gets a themed
  page of collapsible folders; the raw export stays put for browser import. Other `.html` files are
  linked as-is.
- **Look.** Dark by default whatever the OS says, a Light | Dark switch top right that persists and
  never flashes, Inter + JetBrains Mono inlined into CSS, blue accent, the content column centred.
  No "Edit source" link. Phones get a drawer sidebar over a scrim.
- **Safe re-runs.** Each run deletes pages for docs that no longer exist. It refuses an output
  folder that is non-empty and wasn't written by it, and one inside the source or containing it.

## Workflow

1. **Survey the source** before building. Count the Markdown files and folder size, and look for:
   dependency folders (skipped automatically: `node_modules`, `.git`, `.venv`, `__pycache__`,
   `.obsidian` and similar), standalone `.html` files, bookmark exports, Obsidian syntax (wikilinks,
   callouts, embeds) and Mermaid. Tell the user anything surprising, for example code projects
   whose READMEs will become pages.
2. **Pick the output folder** beside the source, never inside it: `<Source>-HTML` is the convention.
   If the source is an Obsidian vault and the output lands inside the vault, mention that Obsidian
   lists `.html` files only with "Detect all file extensions" on.
3. **Build:**
   ```powershell
   pwsh -File <skill>/scripts/Build-DocsHtmlLibrary.ps1 -Source <docs> -Destination <docs>-HTML -Open
   ```
   `-Title` names the library (default: the source folder's name); `-Clean` wipes the output first;
   `-VenvPath` overrides the venv location (default `%LOCALAPPDATA%\docs-html-library\.venv`, or
   `~/.cache/docs-html-library/.venv`, outside the skill folder so a skill reinstall doesn't wipe
   it). Needs Python 3.10+ on PATH. The last line is `RUN SUMMARY: N pages (...), M stale removed,
   K issue(s), Ts -> <out>`; any `ERROR` line names a doc that failed to render.
4. **Check the links.** Walk every `href`/`src` inside `<main>` of the output and resolve it against
   the page's folder. Sort each broken one into *broken in the source too* (exists in neither
   tree: report, don't fix) or *introduced by the build* (fix the builder). The build must
   introduce zero.
5. **Look at it in a browser**, served over `http://127.0.0.1` (most browser automation refuses
   `file://`): the root page, a deep doc with an outline, a page with Mermaid, search, both themes,
   and a 390px-wide viewport (drawer opens and closes, nothing scrolls sideways). Check the console
   is clean. Stop the server afterwards.
6. **Schedule the rebuild** if the user wants the HTML to follow edits: see
   `references/scheduling.md`. Trigger the task once by hand and confirm the summary line.
7. **Tell the user** where the library is, how to rebuild by hand, when it rebuilds itself, and the
   caveats that apply: Chrome and Edge show no favicon on `file://` pages (hosting fixes it);
   Mermaid needs a network connection; a host must serve the source folder too, beside the
   library, for links to non-doc files to work.

## Changing the look or behaviour

Edit the skill's copy in its source repo, not an installed copy, and rebuild. `references/design.md`
lists every decision with the file and rule that implements it: tokens, the accent, the content
width, the outline threshold, what the folder page shows, the storage keys, the fonts. Keep the
house-style rules it lists (dark default, the switch, no flash, tokens not literals) unless the
user asks otherwise.

## Anti-patterns

- **Writing the library inside the source folder**, or over a folder holding anything else: the
  stale-page sweep deletes every `.html` it didn't write. The builder refuses both; don't work
  around it.
- **Editing the generated HTML.** The next run overwrites it. Change the Markdown or the builder.
- **Copying images and attachments into the library.** Links point back at the originals; a copy
  doubles the size and goes stale.
- **Following the OS colour scheme by default**, or a single sun/moon toggle: the library is dark
  first with a two-segment switch.
- **Linking fonts as files.** Firefox blocks a font in a parent folder over `file://`; they are
  inlined into `_assets/fonts.css` on purpose.
- **A venv inside the skill folder.** A skill reinstall wipes it, and some agent CLIs scan their
  skills folder.
- **Scheduling without alerting**, or alerting on every run. Alert only when the summary line
  doesn't say `0 issue(s)` or the run exits non-zero.
- **Calling a broken link the build's fault without checking the source.** Many docs carry links
  that were already broken; report them, don't "fix" the Markdown unasked.
