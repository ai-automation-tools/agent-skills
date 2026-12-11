"""Render a browser bookmark export (Netscape bookmark file format) as library page content.

Chrome, Edge, Firefox and Safari all export bookmarks in this format: <DL> lists of <DT> items,
where an <H3> names a folder and the <DL> after it holds the folder's contents. The markup is
never closed properly, so this walks the tags rather than relying on a tree.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

SIGNATURE = b"<!doctype netscape-bookmark-file"
SAFE_SCHEMES = ("http://", "https://", "ftp://")  # bookmarklets (javascript:) are shown, never linked


@dataclass
class BookmarkFolder:
    name: str
    folders: list[BookmarkFolder] = field(default_factory=list)
    links: list[tuple[str, str]] = field(default_factory=list)  # (title, href)

    def count(self) -> tuple[int, int]:
        """(folders, links) below this folder, itself excluded."""
        folders, links = len(self.folders), len(self.links)
        for sub in self.folders:
            f, l = sub.count()
            folders, links = folders + f, links + l
        return folders, links


def is_bookmark_file(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            return fh.read(64).lstrip().lower().startswith(SIGNATURE)
    except OSError:
        return False


class _Parser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = BookmarkFolder("Bookmarks")
        self.stack: list[BookmarkFolder] = []
        self.pending_name: str | None = None
        self.capture: str | None = None  # "h3" or "a" while reading their text
        self.text: list[str] = []
        self.href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "dl":
            if not self.stack:
                self.stack.append(self.root)
            else:
                folder = BookmarkFolder(self.pending_name or "Untitled folder")
                self.stack[-1].folders.append(folder)
                self.stack.append(folder)
            self.pending_name = None
        elif tag in ("h3", "a"):
            self.capture, self.text = tag, []
            self.href = (dict(attrs).get("href") or "") if tag == "a" else ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "dl" and len(self.stack) > 1:
            self.stack.pop()
        elif tag == self.capture:
            text = " ".join("".join(self.text).split())
            if tag == "h3":
                self.pending_name = text
            elif self.stack:
                self.stack[-1].links.append((text or self.href, self.href))
            self.capture = None

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.text.append(data)


def parse(path: Path) -> BookmarkFolder:
    parser = _Parser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    return parser.root


def render(root: BookmarkFolder, title: str) -> str:
    """Nested, collapsible folders; the top two levels start open."""
    folders, links = root.count()

    def link_html(text: str, href: str) -> str:
        label = html.escape(text)
        if href.lower().startswith(SAFE_SCHEMES):
            return (f'<li><a href="{html.escape(href, quote=True)}" target="_blank" rel="noopener noreferrer">{label}</a>'
                    f'<span class="bm-host">{html.escape(host(href))}</span></li>')
        return f'<li><span class="bm-inert" title="{html.escape(href[:200], quote=True)}">{label}</span></li>'

    def links_html(items: list[tuple[str, str]]) -> str:
        return '<ul class="bm-links">' + "".join(link_html(t, h) for t, h in items) + "</ul>" if items else ""

    def folder_html(folder: BookmarkFolder, depth: int) -> str:
        f, l = folder.count()
        body = "".join(folder_html(sub, depth + 1) for sub in folder.folders) + links_html(folder.links)
        return (f'<details class="bm-folder"{" open" if depth < 2 else ""}><summary>{html.escape(folder.name)}'
                f'<span class="count">{l:,} link{"s" if l != 1 else ""}{f", {f:,} folders" if f else ""}</span></summary>'
                f"{body}</details>")

    top = "".join(folder_html(sub, 1) for sub in root.folders) + links_html(root.links)
    return (
        f"<h1>{html.escape(title)}</h1>"
        f'<p class="bm-lede">Browser bookmark export: {links:,} links in {folders:,} folders. '
        "Links open in a new tab. Use the browser's find (Ctrl+F) to search; it opens closed folders.</p>"
        f'<div class="bm">{top}</div>'
    )


def host(href: str) -> str:
    rest = href.split("://", 1)[-1]
    return rest.split("/", 1)[0].removeprefix("www.")


SAMPLE = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE><H1>Bookmarks</H1>
<DL><p>
    <DT><H3>Tools &amp; Docs</H3>
    <DL><p>
        <DT><H3>Nested</H3>
        <DL><p>
            <DT><A HREF="https://www.example.com/a?x=1&amp;y=2">Example A</A>
        </DL><p>
        <DT><A HREF="javascript:alert(1)">Bookmarklet</A>
        <DT><A HREF="https://docs.example.org/">  Docs  site </A>
    </DL><p>
    <DT><A HREF="http://top.example.net">Top <b>level</b></A>
</DL><p>
"""


def self_check() -> int:
    """Parse and render a fixture export; exits 1 on any wrong answer."""
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "favorites.html"
        path.write_text(SAMPLE, encoding="utf-8")
        plain = Path(d) / "page.html"
        plain.write_text("<!DOCTYPE html><html></html>", encoding="utf-8")
        checks = [("bookmark export detected", is_bookmark_file(path)),
                  ("ordinary page not detected", not is_bookmark_file(plain))]
        root = parse(path)
    tools = root.folders[0] if root.folders else BookmarkFolder("")
    out = render(root, "favorites")
    checks += [
        ("one top folder, entity decoded", [f.name for f in root.folders] == ["Tools & Docs"]),
        ("nested folder kept", [f.name for f in tools.folders] == ["Nested"]),
        ("counts: 2 folders, 4 links", root.count() == (2, 4)),
        ("whitespace collapsed", ("Docs site", "https://docs.example.org/") in tools.links),
        ("top-level link kept", root.links == [("Top level", "http://top.example.net")]),
        ("javascript: never linked", 'href="javascript' not in out and "bm-inert" in out),
        ("href escaped", "a?x=1&amp;y=2" in out),
        ("host shown without www", '<span class="bm-host">example.com</span>' in out),
        ("new tab, no opener", 'target="_blank" rel="noopener noreferrer"' in out),
    ]
    for label, ok in checks:
        print(("ok   " if ok else "FAIL ") + label)
    failed = [label for label, ok in checks if not ok]
    print("self-check ok" if not failed else f"self-check FAILED: {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    import argparse
    import sys

    ap = argparse.ArgumentParser(description="Bookmark-export renderer used by build_library.py.")
    ap.add_argument("--self-check", action="store_true", help="run the built-in fixture tests")
    if ap.parse_args().self_check:
        sys.exit(self_check())
    ap.print_help()
