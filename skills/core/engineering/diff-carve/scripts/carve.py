#!/usr/bin/env python3
"""Analyze an oversized git branch and carve it into dependency-ordered PR layers.

Standard library only (Python 3.10+). Runs on Windows and POSIX without installing
Node or TypeScript packages. Reads committed content via git; never modifies HEAD
or the working tree.

Usage:
    python scripts/carve.py analyze <branch> [--base HEAD] [--repo .] [--json | --markdown]
    python scripts/carve.py branches <branch> [--base HEAD] [--repo .] [--plan plan.json]
    python scripts/carve.py --self-check
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

TS_JS_EXTS = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
PY_EXTS = (".py",)
GO_EXTS = (".go",)
PS_EXTS = (".ps1", ".psm1")
CODE_EXTS = TS_JS_EXTS + PY_EXTS + GO_EXTS + PS_EXTS

WEIGHTS = {"lines": 40, "files": 20, "complexity": 25, "reverseDeps": 15}
DEFAULT_BUDGETS = {"lines": 200, "files": 10, "complexity": 20, "reverseDeps": 5}
DEFAULT_PASS = 50

# Regexes for static import extraction (comments stripped first)
TS_IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"\n]+)['"]"""
    r"""|(?:import|require)\s*\(\s*['"]([^'"\n]+)['"]\s*\)"""
)
GO_SINGLE_IMPORT_RE = re.compile(r'^\s*import\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)"', re.M)
GO_BLOCK_IMPORT_RE = re.compile(r'import\s*\(([\s\S]*?)\)')
GO_QUOTED_RE = re.compile(r'"([^"]+)"')
PS_SOURCE_RE = re.compile(
    r"""(?:^\s*\.\s+|Import-Module\s+)(?:-Name\s+)?['"]?(\$PSScriptRoot[\\/][^'"\s;]+|\.{1,2}[\\/][^'"\s;]+)['"]?""",
    re.I | re.M,
)

# Stripping comments/strings for C-like languages (TS/JS/Go)
CLIKE_TOKEN_RE = re.compile(
    r"//[^\n]*|/\*[\s\S]*?\*/|`(?:\\.|[^`\\])*`|'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\""
)
CLIKE_BRANCH_RE = re.compile(r"\b(?:if|for|while|case|catch)\b|&&|\|\||\?\?|\?(?![.?])")
PS_BRANCH_RE = re.compile(r"\b(?:if|elseif|for|foreach|while|catch)\b|-and\b|-or\b", re.I)


def run_git(cwd: Path, args: list[str], *, env: dict[str, str] | None = None, input_text: str | None = None) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        env=env,
        input=input_text.replace("\r\n", "\n").encode("utf-8") if input_text is not None else None,
        capture_output=True,
    )
    stdout = proc.stdout.decode("utf-8", errors="replace")
    stderr = proc.stderr.decode("utf-8", errors="replace")
    if proc.returncode != 0:
        msg = (stderr or stdout).strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {msg}")
    return stdout


def check_ref(ref: str) -> None:
    if not ref or ref.startswith("-"):
        raise ValueError(f"Not a valid git ref: {ref!r}")


def strip_clike_comments(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        s = m.group(0)
        if s.startswith(("//", "/*")):
            return "\n" * s.count("\n")
        return s

    return CLIKE_TOKEN_RE.sub(repl, text)


def strip_clike_comments_and_strings(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        s = m.group(0)
        return " " + ("\n" * s.count("\n"))

    return CLIKE_TOKEN_RE.sub(repl, text)


def parse_jsonc(text: str) -> dict[str, Any]:
    cleaned = strip_clike_comments(text)
    cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def complexity_score(path: str, text: str) -> int:
    """Count branch points (McCabe without the +1 per function)."""
    lower = path.lower()
    if lower.endswith(PY_EXTS):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return 0
        count = 0
        for node in ast.walk(tree):
            if isinstance(
                node,
                (
                    ast.If,
                    ast.For,
                    ast.AsyncFor,
                    ast.While,
                    ast.ExceptHandler,
                    ast.IfExp,
                ),
            ):
                count += 1
            elif isinstance(node, ast.BoolOp):
                count += max(0, len(node.values) - 1)
            elif hasattr(ast, "match_case") and isinstance(node, ast.match_case):
                count += 1
        return count
    if lower.endswith(TS_JS_EXTS + GO_EXTS):
        cleaned = strip_clike_comments_and_strings(text)
        return len(CLIKE_BRANCH_RE.findall(cleaned))
    if lower.endswith(PS_EXTS):
        no_comments = re.sub(r"<#[\s\S]*?#>|#[^\n]*", "", text)
        return len(PS_BRANCH_RE.findall(no_comments))
    return 0


def git_show_optional(cwd: Path, rev: str, path: str) -> str | None:
    try:
        return run_git(cwd, ["show", f"{rev}:{path}"])
    except RuntimeError:
        return None


def load_ts_configs(cwd: Path, branch: str, code_files: list[str]) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Read ancestor tsconfig/jsconfig.json and package.json files from the branch."""
    dirs: set[str] = {""}
    for f in code_files:
        d = posixpath.dirname(f)
        while d:
            dirs.add(d)
            d = posixpath.dirname(d)

    all_tree = run_git(cwd, ["ls-tree", "-r", "-z", "--name-only", branch]).split("\0")
    config_set = {p for p in all_tree if p and posixpath.basename(p) in ("tsconfig.json", "jsconfig.json", "package.json")}

    ts_configs: dict[str, dict[str, Any]] = {}
    pkg_imports: dict[str, dict[str, Any]] = {}

    def load_tsconfig(path: str, seen: set[str] | None = None) -> dict[str, Any]:
        seen = seen or set()
        if path in seen:
            return {}
        seen.add(path)
        raw = git_show_optional(cwd, branch, path)
        if raw is None:
            return {}
        cfg = parse_jsonc(raw)
        opts = dict(cfg.get("compilerOptions") or {})
        ext = cfg.get("extends")
        if isinstance(ext, str) and ext.startswith("."):
            parent_path = posixpath.normpath(posixpath.join(posixpath.dirname(path), ext))
            if not parent_path.endswith(".json"):
                parent_path += ".json"
            parent_opts = load_tsconfig(parent_path, seen)
            merged = dict(parent_opts)
            merged.update(opts)
            if "paths" in parent_opts and "paths" in opts:
                p = dict(parent_opts["paths"])
                p.update(opts["paths"])
                merged["paths"] = p
            opts = merged
        base_dir = posixpath.dirname(path)
        base_url = opts.get("baseUrl")
        if isinstance(base_url, str):
            opts["_pathsBase"] = posixpath.normpath(posixpath.join(base_dir, base_url)).lstrip("./")
            if opts["_pathsBase"] == ".":
                opts["_pathsBase"] = ""
        else:
            opts["_pathsBase"] = base_dir
        return opts

    for p in sorted(config_set):
        d = posixpath.dirname(p)
        if d not in dirs:
            continue
        name = posixpath.basename(p)
        if name in ("tsconfig.json", "jsconfig.json"):
            if d not in ts_configs or name == "tsconfig.json":
                ts_configs[d] = load_tsconfig(p)
        elif name == "package.json":
            raw = git_show_optional(cwd, branch, p)
            if raw:
                pkg = parse_jsonc(raw)
                if isinstance(pkg.get("imports"), dict):
                    pkg_imports[d] = pkg["imports"]

    return ts_configs, pkg_imports


def resolve_ts_candidate(candidate: str, changed_set: set[str]) -> str | None:
    norm = posixpath.normpath(candidate).lstrip("/")
    if norm.startswith("./"):
        norm = norm[2:]
    if norm in changed_set:
        return norm
    # TypeScript allows importing .ts via .js/.mjs/.cjs extension
    stem, ext = posixpath.splitext(norm)
    alt_exts = {
        ".js": (".ts", ".tsx", ".js", ".jsx"),
        ".jsx": (".tsx", ".ts", ".jsx", ".js"),
        ".mjs": (".mts", ".mjs"),
        ".cjs": (".cts", ".cjs"),
    }
    if ext in alt_exts:
        for e in alt_exts[ext]:
            if stem + e in changed_set:
                return stem + e
    for e in TS_JS_EXTS:
        if norm + e in changed_set:
            return norm + e
    for e in TS_JS_EXTS:
        idx = posixpath.join(norm, "index" + e)
        if idx in changed_set:
            return idx
    return None


def match_wildcard(pattern: str, spec: str) -> str | None:
    if "*" not in pattern:
        return "" if pattern == spec else None
    prefix, suffix = pattern.split("*", 1)
    if spec.startswith(prefix) and spec.endswith(suffix) and len(spec) >= len(prefix) + len(suffix):
        return spec[len(prefix) : len(spec) - len(suffix) if suffix else None]
    return None


def resolve_ts_import(
    from_file: str,
    spec: str,
    changed_set: set[str],
    ts_configs: dict[str, dict[str, Any]],
    pkg_imports: dict[str, dict[str, Any]],
) -> str | None:
    from_dir = posixpath.dirname(from_file)
    if spec.startswith("."):
        return resolve_ts_candidate(posixpath.join(from_dir, spec), changed_set)

    # package.json subpath imports (#...)
    if spec.startswith("#"):
        d = from_dir
        while True:
            if d in pkg_imports:
                for pat, target in pkg_imports[d].items():
                    if isinstance(target, dict):
                        target = target.get("default") or next(iter(target.values()), None)
                    if not isinstance(target, str):
                        continue
                    star = match_wildcard(pat, spec)
                    if star is not None:
                        mapped = target.replace("*", star)
                        hit = resolve_ts_candidate(posixpath.join(d, mapped), changed_set)
                        if hit:
                            return hit
                break
            if not d:
                break
            d = posixpath.dirname(d)

    # tsconfig / jsconfig paths
    d = from_dir
    while True:
        if d in ts_configs:
            opts = ts_configs[d]
            paths = opts.get("paths") or {}
            base = opts.get("_pathsBase", d)
            if isinstance(paths, dict):
                for pat, targets in paths.items():
                    star = match_wildcard(pat, spec)
                    if star is not None and isinstance(targets, list):
                        for t in targets:
                            if not isinstance(t, str):
                                continue
                            mapped = t.replace("*", star)
                            hit = resolve_ts_candidate(posixpath.join(base, mapped), changed_set)
                            if hit:
                                return hit
            if opts.get("baseUrl"):
                hit = resolve_ts_candidate(posixpath.join(base, spec), changed_set)
                if hit:
                    return hit
            break
        if not d:
            break
        d = posixpath.dirname(d)
    return None


def extract_ts_deps(
    from_file: str,
    text: str,
    changed_set: set[str],
    ts_configs: dict[str, dict[str, Any]],
    pkg_imports: dict[str, dict[str, Any]],
) -> list[str]:
    cleaned = strip_clike_comments(text)
    deps: set[str] = set()
    for m in TS_IMPORT_RE.finditer(cleaned):
        spec = m.group(1) or m.group(2)
        if not spec:
            continue
        hit = resolve_ts_import(from_file, spec, changed_set, ts_configs, pkg_imports)
        if hit and hit != from_file:
            deps.add(hit)
    return sorted(deps)


def extract_py_deps(from_file: str, text: str, changed_set: set[str]) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    deps: set[str] = set()
    from_dir = posixpath.dirname(from_file)

    def try_module(parts: list[str], base_dir: str = "") -> str | None:
        if not parts:
            return None
        rel = posixpath.join(base_dir, *parts) if base_dir else posixpath.join(*parts)
        rel = posixpath.normpath(rel).lstrip("/")
        if rel.startswith("./"):
            rel = rel[2:]
        for cand in (rel + ".py", posixpath.join(rel, "__init__.py")):
            if cand in changed_set:
                return cand
        return None

    # Detect common top-level source prefixes (repo root or src/)
    roots = [""]
    for prefix in ("src", "lib", "app"):
        if any(f.startswith(prefix + "/") for f in changed_set):
            roots.append(prefix)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                for r in roots:
                    for cut in range(len(parts), 0, -1):
                        hit = try_module(parts[:cut], r)
                        if hit and hit != from_file:
                            deps.add(hit)
                            break
        elif isinstance(node, ast.ImportFrom):
            mod_parts = node.module.split(".") if node.module else []
            if node.level > 0:
                base = from_dir
                for _ in range(node.level - 1):
                    base = posixpath.dirname(base)
                hit = try_module(mod_parts, base)
                if hit and hit != from_file:
                    deps.add(hit)
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    hit2 = try_module([*mod_parts, alias.name], base)
                    if hit2 and hit2 != from_file:
                        deps.add(hit2)
            elif mod_parts:
                for r in roots:
                    hit = try_module(mod_parts, r)
                    if hit and hit != from_file:
                        deps.add(hit)
                    for alias in node.names:
                        if alias.name == "*":
                            continue
                        hit2 = try_module([*mod_parts, alias.name], r)
                        if hit2 and hit2 != from_file:
                            deps.add(hit2)
    return sorted(deps)


def load_go_module(cwd: Path, branch: str) -> str | None:
    raw = git_show_optional(cwd, branch, "go.mod")
    if not raw:
        return None
    m = re.search(r"^\s*module\s+(\S+)", raw, re.M)
    return m.group(1) if m else None


def extract_go_deps(from_file: str, text: str, changed_set: set[str], go_module: str | None) -> list[str]:
    if not go_module:
        return []
    cleaned = strip_clike_comments(text)
    specs: set[str] = set(GO_SINGLE_IMPORT_RE.findall(cleaned))
    for block in GO_BLOCK_IMPORT_RE.findall(cleaned):
        specs.update(GO_QUOTED_RE.findall(block))
    deps: set[str] = set()
    prefix = go_module.rstrip("/") + "/"
    for spec in specs:
        if not spec.startswith(prefix):
            continue
        pkg_dir = spec[len(prefix) :].strip("/")
        for cand in changed_set:
            if not cand.endswith(".go") or cand == from_file:
                continue
            if posixpath.dirname(cand) == pkg_dir and not cand.endswith("_test.go"):
                deps.add(cand)
    return sorted(deps)


def extract_ps_deps(from_file: str, text: str, changed_set: set[str]) -> list[str]:
    from_dir = posixpath.dirname(from_file)
    deps: set[str] = set()
    for m in PS_SOURCE_RE.finditer(text):
        raw = m.group(1).replace("\\", "/")
        raw = re.sub(r"^\$PSScriptRoot/", "", raw, flags=re.I)
        cand = posixpath.normpath(posixpath.join(from_dir, raw)).lstrip("/")
        if cand.startswith("./"):
            cand = cand[2:]
        for suffix in ("", ".ps1", ".psm1"):
            hit = cand + suffix
            if hit in changed_set and hit != from_file:
                deps.add(hit)
                break
    return sorted(deps)


def layer_graph(imports: dict[str, list[str]]) -> list[list[str]]:
    """Tarjan's SCC + longest-dependency-chain layering. Cycles share a layer."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    comp: dict[str, int] = {}
    depth: list[int] = []

    def visit(v: str) -> None:
        index[v] = len(index)
        low[v] = index[v]
        stack.append(v)
        on_stack.add(v)
        for w in imports.get(v, []):
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], index[w])
        if low[v] != index[v]:
            return
        cid = len(depth)
        members: list[str] = []
        while True:
            w = stack.pop()
            on_stack.remove(w)
            comp[w] = cid
            members.append(w)
            if w == v:
                break
        d = 0
        for m in members:
            for dep in imports.get(m, []):
                if dep in comp and comp[dep] != cid:
                    d = max(d, depth[comp[dep]] + 1)
        depth.append(d)

    for v in sorted(imports):
        if v not in index:
            visit(v)

    layers_map: dict[int, list[str]] = defaultdict(list)
    for f, cid in comp.items():
        layers_map[depth[cid]].append(f)
    return [sorted(layers_map[i]) for i in sorted(layers_map)]


def connected_components(imports: dict[str, list[str]]) -> list[list[str]]:
    """Find undirected connected components over the changed-code import graph."""
    adj: dict[str, set[str]] = {f: set() for f in imports}
    for u, deps in imports.items():
        for v in deps:
            if v in adj:
                adj[u].add(v)
                adj[v].add(u)
    seen: set[str] = set()
    comps: list[list[str]] = []
    for node in sorted(adj):
        if node in seen:
            continue
        group: list[str] = []
        queue = [node]
        seen.add(node)
        while queue:
            cur = queue.pop()
            group.append(cur)
            for nxt in sorted(adj[cur]):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        comps.append(sorted(group))
    return comps


def score_layers(
    layers: list[list[str]],
    imports: dict[str, list[str]],
    lines_map: dict[str, int],
    cx_map: dict[str, int],
    budgets: dict[str, int],
    pass_score: int,
) -> list[dict[str, Any]]:
    layer_of = {f: i for i, grp in enumerate(layers) for f in grp}
    out: list[dict[str, Any]] = []
    for i, files in enumerate(layers):
        importers = {
            src
            for src, deps in imports.items()
            if layer_of.get(src) != i and any(layer_of.get(d) == i for d in deps)
        }
        inputs = {
            "lines": sum(lines_map.get(f, 0) for f in files),
            "files": len(files),
            "complexity": sum(cx_map.get(f, 0) for f in files),
            "reverseDeps": len(importers),
        }
        spent = 0.0
        for key, weight in WEIGHTS.items():
            budget = max(1, budgets[key])
            spent += weight * min(1.0, max(0, inputs[key]) / (2.0 * budget))
        score = round(100.0 - spent)
        out.append({"layer": i + 1, "score": score, "pass": score >= pass_score, "files_list": files, **inputs})
    return out


def analyze_branch(
    cwd: Path,
    branch: str,
    base: str = "HEAD",
    excludes: list[str] | None = None,
    budgets: dict[str, int] | None = None,
    pass_score: int = DEFAULT_PASS,
) -> dict[str, Any]:
    check_ref(branch)
    check_ref(base)
    excludes = excludes or []
    budgets = budgets or dict(DEFAULT_BUDGETS)

    t0 = time.perf_counter()
    merge_base = run_git(cwd, ["merge-base", base, branch]).strip()
    raw_status = run_git(cwd, ["diff", "--name-status", "--no-renames", "-z", merge_base, branch]).split("\0")
    if raw_status and raw_status[-1] == "":
        raw_status.pop()

    lines_map: dict[str, int] = {}
    for row in run_git(cwd, ["diff", "--numstat", "--no-renames", "-z", merge_base, branch]).split("\0"):
        if not row:
            continue
        parts = row.split("\t")
        if len(parts) >= 3:
            added = int(parts[0]) if parts[0].isdigit() else 0
            deleted = int(parts[1]) if parts[1].isdigit() else 0
            lines_map[parts[2]] = added + deleted

    changed: list[str] = []
    outside: list[str] = []
    deleted: list[str] = []
    code_texts: dict[str, str] = {}
    cx_map: dict[str, int] = {}

    for i in range(0, len(raw_status) - 1, 2):
        kind, path = raw_status[i], raw_status[i + 1]
        changed.append(path)
        is_excluded = any(fnmatch.fnmatch(path, g) for g in excludes)
        if kind == "D":
            deleted.append(path)
            outside.append(path)
        elif is_excluded or not path.lower().endswith(CODE_EXTS):
            outside.append(path)
        else:
            text = run_git(cwd, ["show", f"{branch}:{path}"])
            code_texts[path] = text
            before_cx = 0 if kind == "A" else complexity_score(path, run_git(cwd, ["show", f"{merge_base}:{path}"]))
            cx_map[path] = complexity_score(path, text) - before_cx

    changed.sort()
    outside.sort()
    deleted.sort()
    changed_code = set(code_texts)

    ts_files = [f for f in code_texts if f.lower().endswith(TS_JS_EXTS)]
    ts_configs, pkg_imports = load_ts_configs(cwd, branch, ts_files) if ts_files else ({}, {})
    go_module = load_go_module(cwd, branch) if any(f.lower().endswith(GO_EXTS) for f in code_texts) else None

    imports: dict[str, list[str]] = {}
    for path, text in sorted(code_texts.items()):
        lower = path.lower()
        if lower.endswith(TS_JS_EXTS):
            imports[path] = extract_ts_deps(path, text, changed_code, ts_configs, pkg_imports)
        elif lower.endswith(PY_EXTS):
            imports[path] = extract_py_deps(path, text, changed_code)
        elif lower.endswith(GO_EXTS):
            imports[path] = extract_go_deps(path, text, changed_code, go_module)
        elif lower.endswith(PS_EXTS):
            imports[path] = extract_ps_deps(path, text, changed_code)
        else:
            imports[path] = []

    layers = layer_graph(imports)
    scores = score_layers(layers, imports, lines_map, cx_map, budgets, pass_score)
    comps = connected_components(imports)
    multi_comps = [c for c in comps if len(c) > 1]
    elapsed = round(time.perf_counter() - t0, 2)

    return {
        "branch": branch,
        "base": base,
        "mergeBase": merge_base,
        "totalLines": sum(lines_map.values()),
        "changedCount": len(changed),
        "changed": changed,
        "deleted": deleted,
        "outside": outside,
        "imports": imports,
        "lines": lines_map,
        "complexity": cx_map,
        "layers": scores,
        "components": comps,
        "disconnectedMultiFileStacks": len(multi_comps),
        "passScore": pass_score,
        "budgets": budgets,
        "elapsedSeconds": elapsed,
    }


def escape_code(text: str) -> str:
    ticks = max((len(m.group(0)) for m in re.finditer(r"`+", text)), default=0) + 1
    fence = "`" * ticks
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def format_text(res: dict[str, Any]) -> str:
    n = res["changedCount"]
    mb = res["mergeBase"][:7]
    if n == 0:
        return f"{res['branch']}: changes nothing since merge base {mb}. Nothing to partition."
    if n == 1:
        return f"{res['branch']}: changes one file ({res['changed'][0]}) since merge base {mb}. Nothing to partition."

    out = [
        f"{res['branch']}: {n} files changed ({res['totalLines']} lines) since merge base {mb}, "
        f"{len(res['layers'])} layer(s)."
    ]
    if res["disconnectedMultiFileStacks"] > 1:
        out.append(
            f"Note: {res['disconnectedMultiFileStacks']} disconnected multi-file subgraphs detected — "
            "consider splitting them into separate stacks instead of interleaving."
        )
        for idx, comp in enumerate(c for c in res["components"] if len(c) > 1):
            out.append(f"  Subgraph {idx + 1} ({len(comp)} files): {', '.join(comp[:4])}{' ...' if len(comp) > 4 else ''}")

    for ls in res["layers"]:
        verdict = "pass" if ls["pass"] else "FAIL"
        cx = f"+{ls['complexity']}" if ls["complexity"] >= 0 else str(ls["complexity"])
        out.append("")
        out.append(
            f"Layer {ls['layer']}: score {ls['score']}, {verdict} "
            f"({ls['lines']} lines, {ls['files']} files, complexity {cx}, {ls['reverseDeps']} reverse deps)"
        )
        for f in ls["files_list"]:
            deps = res["imports"].get(f, [])
            line_cnt = res["lines"].get(f, 0)
            suffix = f"  <- imports {', '.join(deps)}" if deps else ""
            out.append(f"  {f} ({line_cnt} lines){suffix}")

    if res["outside"]:
        out.append("")
        out.append("Outside the import graph (deleted, excluded, or non-code)")
        del_set = set(res["deleted"])
        for f in res["outside"]:
            tag = " [deleted]" if f in del_set else ""
            out.append(f"  {f} ({res['lines'].get(f, 0)} lines){tag}")

    out.append("")
    out.append(f"Analyzed in {res['elapsedSeconds']:.2f}s.")
    return "\n".join(out)


def format_markdown(res: dict[str, Any]) -> str:
    if res["changedCount"] < 2:
        return format_text(res)
    out = [
        f"### DiffCarve: {len(res['layers'])} layer(s) proposed for {escape_code(res['branch'])}",
        "",
        "| Layer | Score | Lines | Files | Complexity Δ | Reverse deps |",
        "|--:|--:|--:|--:|--:|--:|",
    ]
    for ls in res["layers"]:
        mark = "✅" if ls["pass"] else "❌"
        cx = f"+{ls['complexity']}" if ls["complexity"] >= 0 else str(ls["complexity"])
        out.append(
            f"| {ls['layer']} | {ls['score']} {mark} | {ls['lines']} | {ls['files']} | {cx} | {ls['reverseDeps']} |"
        )
    for ls in res["layers"]:
        out.append("")
        out.append(f"<details><summary>Layer {ls['layer']} ({ls['files']} files, {ls['lines']} lines)</summary>")
        out.append("")
        for f in ls["files_list"]:
            out.append(f"- {escape_code(f)}")
        out.append("")
        out.append("</details>")
    if res["outside"]:
        out.append("")
        out.append("<details><summary>Outside the import graph</summary>")
        out.append("")
        for f in res["outside"]:
            out.append(f"- {escape_code(f)}")
        out.append("")
        out.append("</details>")
    b = res["budgets"]
    out.append("")
    out.append(
        f"_Pass ≥ {res['passScore']} · Budgets: {b['lines']} lines (w40), {b['files']} files (w20), "
        f"{b['complexity']} complexity Δ (w25), {b['reverseDeps']} reverse deps (w15)._"
    )
    return "\n".join(out)


def create_layer_branches(
    cwd: Path,
    branch: str,
    base: str = "HEAD",
    plan_path: Path | None = None,
    prefix: str | None = None,
) -> dict[str, Any]:
    """Create local stacked branches via git plumbing without touching HEAD or the working tree."""
    check_ref(branch)
    check_ref(base)
    merge_base = run_git(cwd, ["merge-base", base, branch]).strip()
    branch_tip = run_git(cwd, ["rev-parse", f"{branch}^{{commit}}"]).strip()

    if plan_path is not None:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        layer_specs = plan.get("layers", [])
        if not layer_specs:
            raise ValueError("Plan JSON contains no layers.")
    else:
        analysis = analyze_branch(cwd, branch, base)
        if len(analysis["layers"]) < 2 and not analysis["outside"]:
            raise ValueError("Nothing to stack (fewer than 2 layers).")
        layer_specs = []
        for idx, ls in enumerate(analysis["layers"]):
            files = list(ls["files_list"])
            if idx == len(analysis["layers"]) - 1:
                files.extend(analysis["outside"])
            layer_specs.append({"message": f"{branch}: layer {ls['layer']}", "files": files})
        if not layer_specs and analysis["outside"]:
            raise ValueError("All changed files are outside the import graph; pass a --plan JSON.")

    safe_branch = re.sub(r"[^A-Za-z0-9._-]+", "-", branch).strip("-") or "branch"
    branch_prefix = (prefix or f"diffcarve/{safe_branch}").rstrip("/")

    # Determine status (add/mod vs delete) for every changed path
    raw_status = run_git(cwd, ["diff", "--name-status", "--no-renames", "-z", merge_base, branch]).split("\0")
    if raw_status and raw_status[-1] == "":
        raw_status.pop()
    status_map = {raw_status[i + 1]: raw_status[i] for i in range(0, len(raw_status) - 1, 2)}

    # Check none of the target branches already exist
    target_names: list[str] = []
    for idx, spec in enumerate(layer_specs, start=1):
        name = spec.get("branch") or f"{branch_prefix}/layer-{idx}"
        check_ref(name)
        exists = subprocess.run(
            ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{name}"],
            cwd=str(cwd),
        ).returncode == 0
        if exists:
            raise RuntimeError(f"Branch already exists: {name}. Delete existing layer branches before re-carving.")
        target_names.append(name)

    created: list[dict[str, str]] = []
    parent_commit = merge_base

    with tempfile.TemporaryDirectory() as tmp:
        idx_file = Path(tmp) / "index"
        env = dict(os.environ, GIT_INDEX_FILE=str(idx_file))
        run_git(cwd, ["read-tree", merge_base], env=env)

        for name, spec in zip(target_names, layer_specs):
            files = spec.get("files", [])
            to_remove = [f for f in files if status_map.get(f) == "D"]
            to_update = [f for f in files if status_map.get(f) != "D"]

            if to_update:
                ls_out = run_git(cwd, ["ls-tree", "-r", branch_tip, "--", *to_update])
                if ls_out.strip():
                    run_git(cwd, ["update-index", "--index-info"], env=env, input_text=ls_out)
            if to_remove:
                run_git(cwd, ["update-index", "--force-remove", "--", *to_remove], env=env)

            tree = run_git(cwd, ["write-tree"], env=env).strip()
            msg = spec.get("message") or f"Carve {branch}: {name}"
            commit = run_git(cwd, ["commit-tree", tree, "-p", parent_commit, "-m", msg], env=env).strip()
            run_git(cwd, ["update-ref", f"refs/heads/{name}", commit])
            created.append({"branch": name, "commit": commit, "tree": tree})
            parent_commit = commit

    head_tree = run_git(cwd, ["rev-parse", f"{branch_tip}^{{tree}}"]).strip()
    top_matches = created[-1]["tree"] == head_tree if created else False
    gh_cmd = f"gh stack init --base {base} " + " ".join(c["branch"] for c in created)
    return {"created": created, "topTreeMatchesBranch": top_matches, "ghStackCommand": gh_cmd}


def self_check() -> int:
    """Verify analyzer, scorer, multi-language deps, components, and git plumbing in a temp repo."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        env = dict(
            os.environ,
            GIT_AUTHOR_NAME="Test",
            GIT_AUTHOR_EMAIL="test@example.com",
            GIT_COMMITTER_NAME="Test",
            GIT_COMMITTER_EMAIL="test@example.com",
        )
        run_git(repo, ["init", "-b", "main"], env=env)
        run_git(repo, ["config", "user.name", "Test"], env=env)
        run_git(repo, ["config", "user.email", "test@example.com"], env=env)
        (repo / "README.md").write_text("# Fixture\n", encoding="utf-8")
        (repo / "tsconfig.json").write_text(
            '{\n  // path alias\n  "compilerOptions": { "paths": { "@/*": ["src/*"] } }\n}\n',
            encoding="utf-8",
        )
        run_git(repo, ["add", "."], env=env)
        run_git(repo, ["commit", "-m", "initial"], env=env)

        run_git(repo, ["checkout", "-b", "feature"], env=env)
        # Disconnected subgraph 1: TS backend with @/ alias + cycle
        (repo / "src").mkdir()
        (repo / "src" / "types.ts").write_text("export type Item = { id: string };\n", encoding="utf-8")
        (repo / "src" / "repo.ts").write_text(
            "import type { Item } from '@/types';\nexport function load(x: Item) { return x ? x.id : ''; }\n",
            encoding="utf-8",
        )
        (repo / "src" / "service.ts").write_text(
            "import { load } from './repo';\nimport { helper } from './helper';\n"
            "export function run(a: any) { if (a && helper(a)) return load(a); return ''; }\n",
            encoding="utf-8",
        )
        (repo / "src" / "helper.ts").write_text(
            "import { run } from './service';\nexport function helper(a: any) { return Boolean(a) || Boolean(run); }\n",
            encoding="utf-8",
        )
        # Disconnected subgraph 2: Python package
        (repo / "pyapp").mkdir()
        (repo / "pyapp" / "model.py").write_text("class User:\n    pass\n", encoding="utf-8")
        (repo / "pyapp" / "api.py").write_text(
            "from .model import User\ndef get_user(ok):\n    return User() if ok else None\n",
            encoding="utf-8",
        )
        # Outside file
        (repo / "NOTES.md").write_text("Release notes\n", encoding="utf-8")
        run_git(repo, ["add", "."], env=env)
        run_git(repo, ["commit", "-m", "big feature"], env=env)

        run_git(repo, ["checkout", "main"], env=env)
        # Dirty working tree file to confirm branches plumbing never touches it
        (repo / "README.md").write_text("# Fixture\nlocal edit\n", encoding="utf-8")

        res = analyze_branch(repo, "feature", "main")
        layer_files = [l["files_list"] for l in res["layers"]]
        assert "src/types.ts" in layer_files[0], f"types.ts should be in layer 1: {layer_files}"
        assert "pyapp/model.py" in layer_files[0], f"model.py should be in layer 1: {layer_files}"
        assert "src/repo.ts" in layer_files[1], f"repo.ts (@/ alias) should be in layer 2: {layer_files}"
        assert "pyapp/api.py" in layer_files[1], f"api.py (py ast) should be in layer 2: {layer_files}"
        assert set(layer_files[2]) == {"src/helper.ts", "src/service.ts"}, f"cycle should share layer 3: {layer_files}"
        assert res["outside"] == ["NOTES.md"], res["outside"]
        assert res["disconnectedMultiFileStacks"] == 2, res["components"]
        assert "### DiffCarve:" in format_markdown(res)
        assert "Layer 1:" in format_text(res)

        head_before = run_git(repo, ["rev-parse", "HEAD"]).strip()
        br = create_layer_branches(repo, "feature", "main")
        assert len(br["created"]) == 3, br
        assert br["topTreeMatchesBranch"] is True, br
        assert run_git(repo, ["rev-parse", "HEAD"]).strip() == head_before
        assert "local edit" in (repo / "README.md").read_text(encoding="utf-8")
        assert br["ghStackCommand"].startswith("gh stack init --base main ")

    print("self-check ok")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Carve an oversized git branch into dependency-ordered PR layers.")
    ap.add_argument("--self-check", action="store_true", help="Run built-in verification in a temp git repo.")
    sub = ap.add_subparsers(dest="cmd")

    p_an = sub.add_parser("analyze", help="Analyze a branch against its merge base.")
    p_an.add_argument("branch", help="Git ref to analyze (local branch, origin/x, tag, SHA).")
    p_an.add_argument("--base", default="HEAD", help="Target base ref (default: HEAD).")
    p_an.add_argument("--repo", type=Path, default=Path("."), help="Path to the git repository (default: .).")
    p_an.add_argument("--exclude", action="append", default=[], help="Glob to keep outside the import graph (repeatable).")
    p_an.add_argument("--json", action="store_true", help="Emit structured JSON.")
    p_an.add_argument("--markdown", action="store_true", help="Emit PR-comment markdown.")
    p_an.add_argument("--pass-score", type=int, default=DEFAULT_PASS)
    p_an.add_argument("--lines-budget", type=int, default=DEFAULT_BUDGETS["lines"])
    p_an.add_argument("--files-budget", type=int, default=DEFAULT_BUDGETS["files"])
    p_an.add_argument("--complexity-budget", type=int, default=DEFAULT_BUDGETS["complexity"])
    p_an.add_argument("--reverse-deps-budget", type=int, default=DEFAULT_BUDGETS["reverseDeps"])

    p_br = sub.add_parser("branches", help="Create local stacked branches via git plumbing without touching HEAD.")
    p_br.add_argument("branch", help="Git ref to carve.")
    p_br.add_argument("--base", default="HEAD", help="Target base ref (default: HEAD).")
    p_br.add_argument("--repo", type=Path, default=Path("."), help="Path to the git repository (default: .).")
    p_br.add_argument("--plan", type=Path, default=None, help="JSON file defining custom layers.")
    p_br.add_argument("--prefix", default=None, help="Branch prefix (default: diffcarve/<branch>).")

    args = ap.parse_args()
    if args.self_check:
        return self_check()
    if not args.cmd:
        ap.print_help()
        return 1

    try:
        if args.cmd == "analyze":
            budgets = {
                "lines": args.lines_budget,
                "files": args.files_budget,
                "complexity": args.complexity_budget,
                "reverseDeps": args.reverse_deps_budget,
            }
            res = analyze_branch(
                args.repo.resolve(),
                args.branch,
                base=args.base,
                excludes=args.exclude,
                budgets=budgets,
                pass_score=args.pass_score,
            )
            if args.json:
                print(json.dumps(res, indent=2))
            elif args.markdown:
                print(format_markdown(res))
            else:
                print(format_text(res))
            return 0
        if args.cmd == "branches":
            out = create_layer_branches(
                args.repo.resolve(),
                args.branch,
                base=args.base,
                plan_path=args.plan,
                prefix=args.prefix,
            )
            print(json.dumps(out, indent=2))
            return 0
    except Exception as exc:
        print(f"diff-carve: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
