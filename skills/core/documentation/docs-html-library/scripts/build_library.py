"""Render a folder of Markdown docs into a browsable static HTML library.

The Markdown stays the source of truth: the library is a mirror that can be
deleted and rebuilt at any time. Each `X.md` becomes `X.html`, each folder's
README becomes its `index.html` (with a listing of what the folder holds), and
links to anything that isn't Markdown (images, scripts, PDFs) point back at
the original file, so nothing is copied.

Usage:
    python build_library.py --src <markdown root> --out <html root> [--title NAME] [--clean]

Needs requirements.txt (markdown-it-py, mdit-py-plugins, Pygments, PyYAML); the
Build-DocsHtmlLibrary.ps1 wrapper makes a venv for them. Page assets come from
../assets (library.css, library.js, favicon.svg, fonts/).
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import logging
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

import yaml
from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.tasklists import tasklists_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

import bookmarks

log = logging.getLogger("docs-html-library")

HERE = Path(__file__).resolve().parent
ASSETS_SRC = HERE.parent / "assets"
ASSETS_DIR = "_assets"
MARKER = "library-data.js"  # in _assets/: proves an existing output folder is a library this script wrote
MD_EXTS = {".md", ".markdown"}
HTML_EXTS = {".html", ".htm"}
SKIP_DIRS = {
    "node_modules", ".git", ".venv", "venv", "__pycache__", ".obsidian",
    "site-packages", ".pytest_cache", ".mypy_cache", ".next", ".turbo",
}
SUMMARY_MAX = 180
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".bmp", ".ico"}
URL_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^//|^#")
ATTR_LINK = re.compile(r'(\s(?:href|src)=)(["\'])(.*?)\2', re.IGNORECASE | re.DOTALL)
FRONT_MATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
WIKILINK = re.compile(r"(!?)\[\[([^\[\]|#^]*)(#[^\[\]|]*)?(?:\|([^\[\]]*))?\]\]")
CALLOUT = re.compile(r"<blockquote>\s*<p>\[!([A-Za-z-]+)\]([+-]?)[ \t]*([^\n<]*)(?:\n|(?=</p>))")
HEADING = re.compile(r'<h([23]) id="([^"]+)"[^>]*>(.*?)</h\1>', re.DOTALL)
# Raw HTML in docs is rendered (READMEs use <p align>, <details>, <img>), but a <script> opener is
# escaped so it shows as text: escaping the opener needs no end-tag matching, which regexes get wrong.
# Not a sanitizer: the library is for docs you trust as much as the Markdown itself.
SCRIPT_OPEN = re.compile(r"<(?=/?script\b)", re.IGNORECASE)
TAG = re.compile(r"<[^>]+>")
BAD_PROTOCOL = re.compile(r"^(vbscript|javascript|data):")
GOOD_DATA_IMAGE = re.compile(r"^data:image/(gif|png|jpeg|webp);")


@dataclass
class Doc:
    src: Path          # absolute path of the Markdown file
    rel_md: str        # posix path relative to the source root
    rel_html: str      # posix path relative to the output root
    title: str = ""
    summary: str = ""
    tags: list[str] = field(default_factory=list)
    updated: str = ""
    kind: str = "md"   # "md", or "bookmarks" for a browser bookmark export (bookmarks.py)

    @property
    def rel_dir(self) -> str:
        return self.rel_md.rsplit("/", 1)[0] if "/" in self.rel_md else ""


@dataclass
class Folder:
    rel: str                                   # posix, "" for the root
    readme: Doc | None = None
    docs: list[Doc] = field(default_factory=list)
    subdirs: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- discovery

def html_name_for(name: str, siblings: set[str]) -> str:
    """README (or index) becomes the folder's index.html; everything else keeps its stem."""
    stem = Path(name).stem.lower()
    if stem == "index" or (stem == "readme" and "index.md" not in siblings):
        return "index.html"
    return f"{Path(name).stem}.html"


def discover(src: Path) -> tuple[dict[str, Doc], dict[str, Folder]]:
    """Walk the source tree and map every Markdown file to its HTML path."""
    docs: dict[str, Doc] = {}
    folders: dict[str, Folder] = {}

    def on_error(err: OSError) -> None:
        log.warning("skipped unreadable path: %s", err.filename)

    for dirpath, dirnames, filenames in os.walk(src, onerror=on_error):
        dirnames[:] = sorted(
            (d for d in dirnames if d not in SKIP_DIRS and Path(dirpath, d).exists()),
            key=str.lower,
        )
        mds = sorted((f for f in filenames if Path(f).suffix.lower() in MD_EXTS), key=str.lower)
        bms = sorted((f for f in filenames if Path(f).suffix.lower() in HTML_EXTS
                      and bookmarks.is_bookmark_file(Path(dirpath, f))), key=str.lower)
        if not mds and not bms:
            continue
        rel_dir = Path(dirpath).relative_to(src).as_posix()
        rel_dir = "" if rel_dir == "." else rel_dir
        siblings = {m.lower() for m in mds}
        taken: set[str] = set()
        folder = Folder(rel=rel_dir)
        for name in mds:
            html_name = html_name_for(name, siblings)
            if html_name.lower() in taken:  # e.g. both notes.md and notes.markdown
                html_name = f"{Path(name).stem}{Path(name).suffix.replace('.', '-')}.html"
            taken.add(html_name.lower())
            prefix = f"{rel_dir}/" if rel_dir else ""
            doc = Doc(src=Path(dirpath, name), rel_md=prefix + name, rel_html=prefix + html_name)
            docs[doc.rel_md] = doc
            if html_name == "index.html":
                folder.readme = doc
            else:
                folder.docs.append(doc)
        for name in bms:  # bookmark exports get a themed page under the same name
            html_name = f"{Path(name).stem}.html"
            if html_name.lower() in taken or html_name.lower() == "index.html":
                html_name = f"{Path(name).stem}-bookmarks.html"
            taken.add(html_name.lower())
            prefix = f"{rel_dir}/" if rel_dir else ""
            doc = Doc(src=Path(dirpath, name), rel_md=prefix + name, rel_html=prefix + html_name, kind="bookmarks")
            docs[doc.rel_md] = doc
            folder.docs.append(doc)
        folders[rel_dir] = folder

    # Every ancestor of a folder with docs gets a page too.
    for rel in list(folders):
        parts = rel.split("/") if rel else []
        for i in range(len(parts)):
            ancestor = "/".join(parts[:i])
            folders.setdefault(ancestor, Folder(rel=ancestor))
    for rel in folders:
        if rel:
            folders[rel.rsplit("/", 1)[0] if "/" in rel else ""].subdirs.append(rel)
    for folder in folders.values():
        folder.subdirs.sort(key=str.lower)
    return docs, folders


# ---------------------------------------------------------------- markdown

def make_renderer() -> MarkdownIt:
    formatter = HtmlFormatter(nowrap=True)

    def highlight_code(code: str, lang: str, _attrs: str) -> str:
        try:
            lexer = get_lexer_by_name(lang) if lang else None
        except ClassNotFound:
            lexer = None
        return highlight(code, lexer, formatter) if lexer else ""

    md = (
        MarkdownIt("commonmark", {"html": True, "highlight": highlight_code})
        .enable(["table", "strikethrough"])
        .use(anchors_plugin, min_level=1, max_level=6)
        .use(tasklists_plugin)
        .use(footnote_plugin)
    )
    md.validateLink = validate_link
    default_fence = md.renderer.rules["fence"]

    def fence(self, tokens, idx, options, env):  # type: ignore[no-untyped-def]
        token = tokens[idx]
        if token.info.strip().lower() == "mermaid":
            env["mermaid"] = True
            return f'<pre class="mermaid">{html.escape(token.content)}</pre>\n'
        return default_fence(tokens, idx, options, env)

    md.add_render_rule("fence", fence)
    return md


def validate_link(url: str) -> bool:
    """markdown-it's default also rejects file: links, which these local docs use; keep the rest of its rule."""
    u = url.strip().lower()
    if BAD_PROTOCOL.match(u):
        return bool(GOOD_DATA_IMAGE.match(u))
    return True


def split_front_matter(text: str) -> tuple[dict, str]:
    match = FRONT_MATTER.match(text)
    if not match:
        return {}, text
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return {}, text
    return (meta if isinstance(meta, dict) else {}), text[match.end():]


def map_outside_code(text: str, fn) -> str:  # type: ignore[no-untyped-def]
    """Apply fn to text outside fenced code blocks and inline code spans."""
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines(keepends=True):
        m = FENCE.match(line)
        if fence:
            out.append(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            out.append(line)
            continue
        pieces = INLINE_CODE.split(line)  # [text, ticks, code, text, ticks, code, ..., text]
        rebuilt = []
        for i in range(0, len(pieces), 3):
            rebuilt.append(fn(pieces[i]))
            if i + 2 < len(pieces):
                rebuilt.append(pieces[i + 1] + pieces[i + 2] + pieces[i + 1])
        out.append("".join(rebuilt))
    return "".join(out)


class Library:
    def __init__(self, src: Path, out: Path, name: str) -> None:
        self.src = src
        self.name = name
        self.out = out
        self.docs, self.folders = discover(src)
        self.docs_lower = {k.lower(): v for k, v in self.docs.items()}
        self.by_stem: dict[str, list[Doc]] = {}
        for doc in self.docs.values():
            self.by_stem.setdefault(Path(doc.rel_md).stem.lower(), []).append(doc)
        self.files_by_name: dict[str, Path] | None = None
        self.md = make_renderer()
        self.built: set[str] = set()
        self.issues = 0

    def _inside(self, path: Path) -> bool:
        return path == self.src or self.src in path.parents

    # ---- Obsidian wikilinks and embeds

    def resolve_wikilink(self, target: str, from_doc: Doc) -> str | None:
        """Return the source-relative path an Obsidian [[target]] points at."""
        target = target.strip()
        if not target:
            return from_doc.rel_md
        path = target if Path(target).suffix else f"{target}.md"
        near = Path(os.path.normpath(self.src / from_doc.rel_dir / path))
        if near.exists() and self._inside(near):
            return near.relative_to(self.src).as_posix()
        if path.lower() in self.docs_lower:
            return self.docs_lower[path.lower()].rel_md
        if Path(path).suffix.lower() in MD_EXTS:
            candidates = self.by_stem.get(Path(path).stem.lower(), [])
            if candidates:  # Obsidian resolves by name; prefer the closest file
                here = from_doc.rel_dir
                best = sorted(candidates, key=lambda d: (not d.rel_md.startswith(here), len(d.rel_md)))
                return best[0].rel_md
        if self.files_by_name is None:
            self.files_by_name = {}
            for dirpath, dirnames, filenames in os.walk(self.src, onerror=lambda e: None):
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
                for f in filenames:
                    self.files_by_name.setdefault(f.lower(), Path(dirpath, f))
        hit = self.files_by_name.get(Path(path).name.lower())
        return hit.relative_to(self.src).as_posix() if hit else None

    def expand_wikilinks(self, text: str, doc: Doc) -> str:
        def sub(m: re.Match[str]) -> str:
            embed, target, heading, alias = m.group(1), m.group(2), m.group(3) or "", m.group(4)
            resolved = self.resolve_wikilink(target, doc)
            label = (alias or target or heading.lstrip("#")).strip()
            if resolved is None:
                return f'<span class="wikilink-missing" title="Not found">{html.escape(label)}</span>'
            href = quote(os.path.relpath(resolved, doc.rel_dir or ".").replace(os.sep, "/"))
            if embed and Path(resolved).suffix.lower() in IMAGE_EXTS:
                width = f' width="{alias}"' if alias and alias.isdigit() else ""
                return f'<img src="{href}" alt="{html.escape(Path(resolved).stem)}"{width}>'
            frag = "#" + slugify(heading[1:]) if heading else ""
            return f'<a href="{href}{frag}">{html.escape(label)}</a>'

        return map_outside_code(text, lambda s: WIKILINK.sub(sub, s) if "[[" in s else s)

    # ---- links

    def rewrite_links(self, body: str, doc_rel_dir: str, html_rel_dir: str) -> str:
        """Point links at the rendered library where possible, else at the original file."""
        src_dir = self.src / doc_rel_dir
        out_dir = self.out / html_rel_dir

        def fix(url: str) -> str:
            raw = html.unescape(url).strip()
            if raw.lower().startswith("file:///"):
                return fix_file_url(url, raw)
            if not raw or URL_SCHEME.match(raw):
                return url
            path, _, frag = raw.partition("#")
            path, _, query = path.partition("?")
            if not path or path.startswith(("/", "\\")):
                return url  # site-root URLs belong to whatever site the doc was written for
            target = Path(os.path.normpath(src_dir / unquote(path)))
            page = self._library_page(target)
            if page is not None:
                href = rel_url(page, out_dir)
            elif target.exists():
                href = rel_url(target, out_dir)
            else:
                return url  # broken in the source too: leave it alone
            if query:
                href += "?" + query
            if frag:
                href += "#" + frag
            return html.escape(href, quote=True)

        def fix_file_url(url: str, raw: str) -> str:
            """An absolute file:/// link to a doc in the library opens its page; anything else stays."""
            path, _, frag = raw[len("file:///"):].partition("#")
            page = self._library_page(Path(os.path.normpath(unquote(path.partition("?")[0]))))
            if page is None:
                return url
            href = rel_url(page, out_dir) + (f"#{frag}" if frag else "")
            return html.escape(href, quote=True)

        return ATTR_LINK.sub(lambda m: f"{m.group(1)}{m.group(2)}{fix(m.group(3))}{m.group(2)}", body)

    def _library_page(self, target: Path) -> Path | None:
        if not self._inside(target):
            return None
        rel = target.relative_to(self.src).as_posix()
        rel = "" if rel == "." else rel
        doc = self.docs.get(rel) or self.docs_lower.get(rel.lower())
        if doc:
            return self.out / doc.rel_html
        if rel in self.folders:
            return self.out / rel / "index.html"
        return None

    # ---- rendering

    def render_markdown(self, doc: Doc) -> tuple[str, bool]:
        text = doc.src.read_text(encoding="utf-8", errors="replace").lstrip("﻿")
        meta, body = split_front_matter(text)
        body = self.expand_wikilinks(body, doc)
        env: dict = {}
        rendered = self.md.render(body, env)
        rendered = SCRIPT_OPEN.sub("&lt;", rendered)
        rendered = CALLOUT.sub(callout_open, rendered)
        doc.title = clip(str(meta.get("title") or first_heading(rendered) or Path(doc.rel_md).stem))
        doc.summary = clip(str(meta.get("summary") or meta.get("description") or ""))
        tags = meta.get("tags") or []
        doc.tags = [str(t) for t in (tags if isinstance(tags, list) else [tags])]
        doc.updated = str(meta.get("updated") or meta.get("date") or "")
        return rendered, bool(env.get("mermaid"))

    def render_bookmarks(self, doc: Doc) -> tuple[str, bool]:
        root = bookmarks.parse(doc.src)
        folders, links = root.count()
        doc.title = Path(doc.rel_md).stem  # the #bookmarks tag marks it; a prefix would hide the name in the tree
        doc.summary = f"Browser bookmark export: {links:,} links in {folders:,} folders."
        doc.tags = ["bookmarks"]
        return bookmarks.render(root, doc.title), False

    def build(self) -> None:
        started = time.perf_counter()
        rendered: dict[str, tuple[str, bool]] = {}
        for rel, doc in self.docs.items():
            try:
                rendered[rel] = self.render_bookmarks(doc) if doc.kind == "bookmarks" else self.render_markdown(doc)
            except Exception:  # one bad file must not stop the library
                log.exception("failed to render %s", rel)
                self.issues += 1
                rendered[rel] = (f"<p>Could not render <code>{html.escape(rel)}</code>.</p>", False)
                doc.title = Path(rel).stem

        self.write_assets()
        for rel, doc in self.docs.items():
            if self.folders[doc.rel_dir].readme is doc:
                continue  # rendered as part of its folder page
            body, mermaid = rendered[rel]
            self.write_page(doc.rel_html, doc.title, self.article(doc, body), doc.rel_dir, mermaid)
        for rel, folder in self.folders.items():
            body, mermaid = rendered[folder.readme.rel_md] if folder.readme else ("", False)
            title = folder.readme.title if folder.readme else (Path(rel).name or self.name)
            page_rel = f"{rel}/index.html" if rel else "index.html"
            self.write_page(page_rel, title, self.folder_page(folder, body), rel, mermaid)
        self.write_data()
        removed = self.remove_stale()
        # Scheduled runs key their alerting off this line: "0 issue(s)" means a clean run.
        print(
            f"RUN SUMMARY: {len(self.built)} pages ({len(self.docs)} docs, {len(self.folders)} folders), "
            f"{removed} stale removed, {self.issues} issue(s), {time.perf_counter() - started:.1f}s -> {self.out}",
            flush=True,
        )

    def folder_page(self, folder: Folder, body: str) -> str:
        """A folder's README, or a plain list of its contents when it has none."""
        if folder.readme:
            return self.article(folder.readme, body)
        items: list[str] = []
        for sub in folder.subdirs:
            sub_folder = self.folders[sub]
            name = Path(sub).name
            summary = sub_folder.readme.summary if sub_folder.readme else ""
            count = sum(1 for d in self.docs if d.startswith(sub + "/"))
            items.append(
                f'<li class="entry dir"><a href="{quote(name)}/index.html">{html.escape(name)}/</a>'
                f' <span class="count">{count} doc{"s" if count != 1 else ""}</span>'
                + (f"<p>{html.escape(summary)}</p>" if summary else "") + "</li>"
            )
        for d in sorted(folder.docs, key=lambda d: d.title.lower()):
            items.append(
                f'<li class="entry"><a href="{quote(Path(d.rel_html).name)}">{html.escape(d.title)}</a>'
                + (f"<p>{html.escape(d.summary)}</p>" if d.summary else "") + "</li>"
            )
        title = Path(folder.rel).name or self.name
        return (
            f'<article class="doc"><h1>{html.escape(title)}</h1>'
            f'<ul class="folder-list">{"".join(items)}</ul></article>'
        )

    def article(self, doc: Doc, body: str) -> str:
        meta_bits = []
        if doc.updated:
            meta_bits.append(f'<span class="updated">Updated {html.escape(doc.updated)}</span>')
        meta_bits += [f'<span class="tag">#{html.escape(t)}</span>' for t in doc.tags[:8]]
        toc = table_of_contents(body)
        meta = f'<div class="doc-meta">{"".join(meta_bits)}</div>' if meta_bits else ""
        return (
            f'<div class="page{" has-toc" if toc else ""}"><div class="content">{meta}'
            f'<article class="doc">{body}</article></div>{toc}</div>'
        )

    def write_page(self, rel_html: str, title: str, main: str, src_rel_dir: str, mermaid: bool) -> None:
        out_file = self.out / rel_html
        out_file.parent.mkdir(parents=True, exist_ok=True)
        html_rel_dir = rel_html.rsplit("/", 1)[0] if "/" in rel_html else ""
        main = self.rewrite_links(main, src_rel_dir, html_rel_dir)
        root = "../" * rel_html.count("/") or "./"
        page = PAGE.format(
            title=html.escape(title),
            lib=html.escape(self.name),
            root=root,
            assets=f"{root}{ASSETS_DIR}",
            current=html.escape(rel_html),
            crumbs=breadcrumbs(rel_html),
            main=main,
            mermaid=MERMAID if mermaid else "",
            built=time.strftime("%Y-%m-%d %H:%M"),
        )
        out_file.write_text(page, encoding="utf-8")
        self.built.add(rel_html.lower())

    def write_assets(self) -> None:
        dest = self.out / ASSETS_DIR
        dest.mkdir(parents=True, exist_ok=True)
        for asset in ASSETS_SRC.iterdir():
            if asset.is_file():
                shutil.copy2(asset, dest / asset.name)
        fonts_src, fonts_dest = ASSETS_SRC / "fonts", dest / "fonts"
        fonts_dest.mkdir(exist_ok=True)
        for licence in fonts_src.glob("OFL-*.txt"):
            shutil.copy2(licence, fonts_dest / licence.name)
        # Fonts are inlined: a font file in a parent folder is blocked over file:// in Firefox.
        (dest / "fonts.css").write_text(
            "".join(FONT_FACE.format(family=family, weight=weight, data=base64.b64encode(
                (fonts_src / file).read_bytes()).decode("ascii")) for family, weight, file in FONTS),
            encoding="utf-8",
        )
        # Code colours follow the house theme switch: dark by default, html.light opt-in.
        dark = token_rules(HtmlFormatter(style="github-dark").get_style_defs(".doc pre"))
        light = token_rules(HtmlFormatter(style="default").get_style_defs("html.light .doc pre"))
        (dest / "pygments.css").write_text(dark + "\n" + light + "\n", encoding="utf-8")

    def write_data(self) -> None:
        """Tree and search data, loaded by <script> so the library works from file://."""
        def node(rel: str) -> dict:
            folder = self.folders[rel]
            return {
                "n": Path(rel).name or self.name,
                "p": f"{rel}/index.html" if rel else "index.html",
                "d": [node(s) for s in folder.subdirs],
                "f": [[d.title, d.rel_html] for d in sorted(folder.docs, key=lambda d: d.title.lower())],
            }

        search = [[d.title, d.rel_html, d.summary, " ".join(d.tags)] for d in self.docs.values()]
        payload = json.dumps({"tree": node(""), "search": search}, ensure_ascii=False, separators=(",", ":"))
        (self.out / ASSETS_DIR / "library-data.js").write_text(f"window.LIBRARY={payload};\n", encoding="utf-8")

    def remove_stale(self) -> int:
        """Delete pages a previous build wrote for docs that no longer exist."""
        removed = 0
        for path in self.out.rglob("*.html"):
            rel = path.relative_to(self.out).as_posix()
            if rel.startswith(ASSETS_DIR + "/") or rel.lower() in self.built:
                continue
            path.unlink()
            removed += 1
        for path in sorted(self.out.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()
        return removed


# ---------------------------------------------------------------- helpers

def slugify(text: str) -> str:
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def clip(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= SUMMARY_MAX else text[: SUMMARY_MAX - 1].rstrip() + "…"


def first_heading(rendered: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", rendered, re.DOTALL)
    return html.unescape(TAG.sub("", m.group(1))).strip() if m else ""


def callout_open(m: re.Match[str]) -> str:
    kind = m.group(1).lower()
    title = m.group(3).strip() or kind.capitalize()
    return (
        f'<blockquote class="callout callout-{html.escape(kind)}">'
        f'<p><strong class="callout-title">{title}</strong><br>'
    )


def table_of_contents(body: str) -> str:
    heads = HEADING.findall(body)
    if len(heads) < 3:
        return ""
    items = "".join(
        f'<li class="lvl{lvl}"><a href="#{hid}">{html.escape(html.unescape(TAG.sub("", text)).strip())}</a></li>'
        for lvl, hid, text in heads
    )
    return f'<nav class="toc" aria-label="On this page"><p>On this page</p><ul>{items}</ul></nav>'


def rel_url(target: Path, from_dir: Path) -> str:
    try:
        rel = os.path.relpath(target, from_dir)
    except ValueError:  # different drive on Windows
        return "file:///" + quote(target.as_posix(), safe="/:")
    return quote(rel.replace(os.sep, "/"), safe="/")


def token_rules(css: str) -> str:
    """Keep only Pygments' per-token colours; the page's own tokens style the block itself."""
    return "\n".join(line for line in css.splitlines() if re.match(r"^(html\.light )?\.doc pre \.\w", line))


def breadcrumbs(rel_html: str) -> str:
    """Folder trail below the root; the brand link in the top bar is the root crumb."""
    parts = rel_html.split("/")
    depth = len(parts) - 1
    crumbs = []
    for i, part in enumerate(parts[:-1]):
        href = ("../" * (depth - i - 1) or "./") + "index.html"
        crumbs.append(f'<a href="{href}">{html.escape(part)}</a>')
    return '<span class="sep" aria-hidden="true">/</span>'.join(crumbs)


MERMAID = (
    '<script type="module">import m from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
    'm.initialize({startOnLoad:false,theme:document.documentElement.classList.contains("light")?"default":"dark"});'
    "await m.run({querySelector:\"pre.mermaid\"});</script>"
)

FONTS = [("Inter", "100 900", "inter-latin.woff2"), ("JetBrains Mono", "400 800", "jetbrains-mono-latin.woff2")]
FONT_FACE = (
    '@font-face {{ font-family: "{family}"; font-style: normal; font-weight: {weight}; font-display: swap; '
    'src: url(data:font/woff2;base64,{data}) format("woff2"); unicode-range: U+0000-00FF, U+0131, U+0152-0153, '
    "U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, "
    "U+2212, U+2215, U+FEFF, U+FFFD; }}\n"
)

# House style: dark by default, Light | Dark switch top right, pre-paint script before any
# stylesheet so a light choice never flashes dark. THEME_KEY/THEME_DEFAULT in library.js match.
PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title} · {lib}</title>
<link rel="icon" type="image/svg+xml" href="{assets}/favicon.svg">
<meta name="theme-color" content="#060606">
<script>
  (function () {{
    var d = document.documentElement, t = 'dark';
    try {{
      var s = localStorage.getItem('docs-library.theme'); if (s === 'light' || s === 'dark') t = s;
      if (localStorage.getItem('docs-library.sidebar') === 'shut') d.classList.add('sb-collapsed');
    }} catch (e) {{}}
    d.classList.add(t);
    if (t === 'light') document.querySelector('meta[name="theme-color"]').setAttribute('content', '#fafafa');
  }})();
</script>
<link rel="stylesheet" href="{assets}/fonts.css">
<link rel="stylesheet" href="{assets}/library.css">
<link rel="stylesheet" href="{assets}/pygments.css">
</head>
<body data-root="{root}" data-current="{current}">
<a class="skip" href="#main">Skip to content</a>

<aside id="sidebar" class="sidebar" aria-label="Library">
  <div class="sb-head">
    <a class="brand" href="{root}index.html"><img src="{assets}/favicon.svg" alt=""><span>{lib}</span></a>
    <button class="sb-toggle" id="sbToggle" type="button" aria-controls="sbBody" aria-expanded="true" aria-label="Collapse sidebar" title="Collapse sidebar">
      <svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/></svg>
    </button>
  </div>
  <div class="sb-body" id="sbBody">
    <search class="find">
      <label for="q" class="visually-hidden">Search the library</label>
      <input id="q" type="search" placeholder="Search titles, tags, summaries" autocomplete="off">
      <kbd aria-hidden="true">/</kbd>
    </search>
    <ol id="results" class="results" hidden></ol>
    <nav id="tree" class="tree" aria-label="Folders"></nav>
  </div>
</aside>
<button class="scrim" id="scrim" type="button" tabindex="-1" aria-label="Close sidebar"></button>

<header class="topbar">
  <nav class="crumbs" aria-label="Breadcrumb">{crumbs}</nav>
  <div class="topbar-right">
    <div class="theme-sw" id="themeSw" role="group" aria-label="Theme">
      <button type="button" data-theme="light" aria-pressed="false" aria-label="Light theme" title="Light theme"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg></button>
      <button type="button" data-theme="dark" aria-pressed="true" aria-label="Dark theme" title="Dark theme"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"/></svg></button>
    </div>
  </div>
</header>

<main id="main">{main}</main>
<footer class="foot"><span>{lib}</span><span>Rendered from Markdown {built}</span></footer>
<script src="{assets}/library-data.js"></script>
<script src="{assets}/library.js"></script>
{mermaid}
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--title", help="library name in the sidebar, tab titles and footer (default: source folder name)")
    parser.add_argument("--clean", action="store_true", help="delete the output folder first")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)

    src, out = args.src.resolve(), args.out.resolve()
    if not src.is_dir():
        log.error("source folder not found: %s", src)
        return 1
    if out == src or src in out.parents or out in src.parents:
        log.error("output must sit outside the source tree and must not contain it")
        return 1
    # Each run deletes .html files it didn't write, so never run over a folder that isn't a library.
    if out.is_dir() and any(out.iterdir()) and not (out / ASSETS_DIR / MARKER).is_file():
        log.error("output folder exists, is not empty and is not a docs library: %s", out)
        return 1
    if args.clean and out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    Library(src, out, args.title or src.name).build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
