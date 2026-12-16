# Design decisions

Every choice the library makes, why, and where to change it. Paths are relative to the skill
folder. After any change, rebuild: assets are copied into `<output>/_assets/` on every run.

## Look: the house style

The library follows the org web house style (the `web-house-style` skill's app shell, content
sidebar variant). If that skill is installed, its `references/design-system.md` is the fuller spec.

| Decision | Where |
|:---|:---|
| Every colour is a custom property on `:root`; `html.light` redefines the same names. No literal colours in rules | `assets/library.css`, the two token blocks at the top |
| **Dark by default, whatever the OS says.** Light is opt-in | Pre-paint script in `PAGE` (`scripts/build_library.py`) and `THEME_DEFAULT` in `assets/library.js`. They must agree |
| **No flash:** an inline `<head>` script, before any stylesheet, reads `localStorage['docs-library.theme']`, adds `light`/`dark` to `<html>` and sets `<meta name="theme-color">` (`#060606` / `#fafafa`) | `PAGE` |
| **Light / Dark switch:** a two-segment pill (sun, moon) with `aria-pressed`, the last control at the right of the top bar | `PAGE` (`#themeSw`), `library.js`, `.theme-sw` in CSS |
| One accent: `--accent` `#60a5fa` dark, `#1d4ed8` light (the 700 shade, for contrast on `#fafafa`). Tints derive with `color-mix()` | Token blocks |
| Inter for text, JetBrains Mono for tags, kbd, counts and code | `FONTS` in `build_library.py`; `assets/fonts/` |
| Fonts are **inlined as base64** into `_assets/fonts.css`: Firefox blocks a font file in a parent folder over `file://` | `write_assets()` |
| Dotted background, one soft glow behind the top of the page, nothing else lit | The `body` and `main` background rules |
| Code colours follow the switch: Pygments `github-dark` under `.doc pre`, `default` under `html.light .doc pre`; only token colours are kept | `write_assets()`, `token_rules()` |
| Mermaid picks `dark` or `default` from the `html.light` class at load | `MERMAID` |
| Favicon and sidebar mark: a book glyph on a near-black tile with a thin blue ring (the shared app-icon format) | `assets/favicon.svg` |
| **No "View source" bar and no consent script.** Those are for public sites built from a repo; a docs library is usually private and local. Add them if the library is published from a public repo | Not present by design |

## Layout

| Decision | Where |
|:---|:---|
| Fixed sidebar, 296px open, 34px strip when collapsed on desktop; state in `localStorage['docs-library.sidebar']` | `--sb-open`, `--sb-shut`, `html.sb-collapsed`; `library.js` |
| Top bar, `main` and footer sit beside the sidebar (`margin-left: var(--sb-w)`) | `.topbar`, `main`, `.foot` |
| **Content centred:** the page grid is at most 1180px wide and centred in the main area; the article column is at most 860px and centred within it | `.page`, `.content, main > .doc` |
| "On this page" outline: a 220px column to the right, only when a doc has **3+** headings; hidden below 1180px | `table_of_contents()` (the `< 3` test), `.page.has-toc`, the 1180px media query |
| Breadcrumbs: folders below the root (the sidebar brand is the root crumb); hidden below 760px | `breadcrumbs()`, the 760px query |
| **Phone (≤600px):** the sidebar stays a strip; its toggle opens a drawer over the page with a scrim; tap the scrim or press Esc to close. Fields are 16px so iOS doesn't zoom | The 600px query, `html.sb-phone-open`, `#scrim` |
| Wide tables scroll inside themselves, and their border hugs the table (`width: max-content`) | `.doc table` |
| `prefers-reduced-motion` stops every transition | Last block of the CSS |

## Pages

| Decision | Where |
|:---|:---|
| `X.md` → `X.html`; `README.md` → `index.html` unless the folder also has `index.md` | `html_name_for()` |
| A folder page with a README shows **only the README**: no "In this folder" bar above or below | `folder_page()` |
| A folder page without a README shows the folder name and a card list: subfolders (doc count, README summary) then docs (title, summary) | `folder_page()`, `.folder-list` |
| Doc meta above the article: "Updated <date>" and up to 8 `#tags` from front matter; omitted when empty | `article()` |
| **No "Edit source" link.** Pages are for reading; the source is edited in the user's own editor | Not present by design |
| Title: front matter `title`, else the first `h1`, else the file name | `render_markdown()` |
| Raw HTML in a doc renders (READMEs rely on it), except `<script>`, whose opener is escaped so it shows as text. This is not a sanitizer: the library assumes docs you trust as much as the Markdown | `SCRIPT_OPEN` |
| Footer: the library name and "Rendered from Markdown <time>" | `PAGE` |
| Library name (`--title`): sidebar brand, tab titles, footer. Default: the source folder's name | `main()`, `Library.name` |

## Links

| Decision | Where |
|:---|:---|
| A link to a doc is rewritten to its page, keeping `#fragment` | `rewrite_links()` |
| A link to any other existing file points back at the original by relative path (absolute `file:///` URL when on another drive) | `rel_url()` |
| Absolute `file:///` links to a doc open its page. markdown-it rejects `file:` links by default, so `validate_link()` keeps its rule for `javascript:`, `vbscript:` and non-image `data:` but allows `file:` | `validate_link()`, `fix_file_url()` inside `rewrite_links()` |
| Site-root `/x` links and links whose target doesn't exist stay as written (they were already broken, or belong to a site) | `rewrite_links()` |
| Obsidian `[[Note]]`, `[[Note#Heading|alias]]` and `![[image.png]]` resolve by file name anywhere in the tree | `resolve_wikilink()`, `expand_wikilinks()` |

## Bookmark exports

Browser exports (`<!DOCTYPE NETSCAPE-Bookmark-file-1>`) are detected by their first bytes and
rendered by `scripts/bookmarks.py`: nested `<details>` folders (the top two levels open) with link
and folder counts, each link with its host in mono, opening in a new tab with
`rel="noopener noreferrer"`. `javascript:` bookmarklets are shown as text, never linked. The page is
`<name>.html` beside the export (`<name>-bookmarks.html` if that name is taken), tagged
`#bookmarks`. Ctrl+F searches inside closed `<details>` in current browsers.

## Search and tree data

`_assets/library-data.js` sets `window.LIBRARY = {tree, search}` and is loaded by `<script>`, not
`fetch`, so it works over `file://`. Search scores title matches over path, summary and tag
matches and shows the top 60. The tree renders lazily: folders open on the current page's path.

## Storage keys

`docs-library.theme` (`light` / `dark`) and `docs-library.sidebar` (`open` / `shut`). Every access
is wrapped in `try`, so blocked storage just means the choice doesn't persist. Two libraries served
from the same origin share them, which is usually what a user wants.
