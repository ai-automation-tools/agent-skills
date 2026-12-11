// Docs HTML Library: theme switch, sidebar (collapse on desktop, drawer on phones), folder tree and search.
// Tree and search data come from library-data.js (window.LIBRARY), loaded with <script> so file:// works.
(() => {
  "use strict";
  const d = document.documentElement;
  const store = {
    get: (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* storage blocked: state just won't persist */ } },
  };

  // ---- theme switch. THEME_DEFAULT must equal the pre-paint default in <head>.
  const THEME_KEY = "docs-library.theme", THEME_DEFAULT = "dark";
  const themeBtns = document.querySelectorAll("#themeSw button");
  function setTheme(t) {
    d.classList.remove("light", "dark");
    d.classList.add(t);
    themeBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.theme === t)));
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", t === "light" ? "#fafafa" : "#060606");
  }
  setTheme(d.classList.contains("light") ? "light" : THEME_DEFAULT);
  themeBtns.forEach((b) => b.addEventListener("click", () => { setTheme(b.dataset.theme); store.set(THEME_KEY, b.dataset.theme); }));
  window.addEventListener("storage", (e) => { if (e.key === THEME_KEY && (e.newValue === "light" || e.newValue === "dark")) setTheme(e.newValue); });

  // ---- sidebar: desktop collapses to a strip (persisted); phones float it over the page with a scrim.
  const SIDEBAR_KEY = "docs-library.sidebar";
  const phone = matchMedia("(max-width: 600px)");
  const sbToggle = document.getElementById("sbToggle");
  const scrim = document.getElementById("scrim");
  const isOpen = () => (phone.matches ? d.classList.contains("sb-phone-open") : !d.classList.contains("sb-collapsed"));
  function syncSidebar() {
    const open = isOpen();
    const label = open ? "Close sidebar" : "Open sidebar";
    sbToggle?.setAttribute("aria-expanded", String(open));
    sbToggle?.setAttribute("aria-label", label);
    sbToggle?.setAttribute("title", label);
  }
  function setSidebar(open) {
    if (phone.matches) {
      d.classList.toggle("sb-phone-open", open);
    } else {
      d.classList.toggle("sb-collapsed", !open);
      store.set(SIDEBAR_KEY, open ? "open" : "shut");
    }
    syncSidebar();
  }
  sbToggle?.addEventListener("click", () => setSidebar(!isOpen()));
  scrim?.addEventListener("click", () => setSidebar(false));
  phone.addEventListener("change", () => { d.classList.remove("sb-phone-open"); syncSidebar(); });
  syncSidebar();

  // ---- tree: folders render their children lazily; ancestors of the current page start open.
  const data = window.LIBRARY;
  const treeEl = document.getElementById("tree");
  const input = document.getElementById("q");
  const results = document.getElementById("results");
  if (!data || !treeEl) return;

  const root = document.body.dataset.root || "./";
  const current = document.body.dataset.current || "";
  const currentDir = current.includes("/") ? current.slice(0, current.lastIndexOf("/")) : "";
  const href = (path) => root + path.split("/").map(encodeURIComponent).join("/");
  const el = (tag, props = {}, ...kids) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...kids);
    return node;
  };
  const chevron = () => {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": "2.4",
      "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" })) svg.setAttribute(k, v);
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", "m9 18 6-6-6-6");
    svg.append(path);
    return svg;
  };
  const isOpenByDefault = (folderPath) => {
    const dir = folderPath === "index.html" ? "" : folderPath.slice(0, -"/index.html".length);
    return dir === "" || currentDir === dir || currentDir.startsWith(dir + "/");
  };
  let uid = 0;

  function link(label, path) {
    const a = el("a", { href: href(path), textContent: label, title: label });
    if (path === current) a.setAttribute("aria-current", "page");
    return a;
  }

  function renderChildren(node, ul) {
    for (const sub of node.d) ul.append(folderItem(sub));
    for (const [title, path] of node.f) ul.append(el("li", { className: "leaf" }, link(title, path)));
  }

  function folderItem(node) {
    const li = el("li", { className: "dir" });
    const ul = el("ul", { id: `tree-${++uid}` });
    const row = el("div", { className: "row" });
    if (node.d.length + node.f.length > 0) {
      const btn = el("button", { type: "button" }, chevron());
      btn.setAttribute("aria-controls", ul.id);
      const setOpen = (open) => {
        if (open && !ul.childElementCount) renderChildren(node, ul);
        ul.hidden = !open;
        btn.setAttribute("aria-expanded", String(open));
        btn.setAttribute("aria-label", `${open ? "Collapse" : "Expand"} ${node.n}`);
      };
      btn.addEventListener("click", () => setOpen(ul.hidden));
      row.append(btn);
      setOpen(isOpenByDefault(node.p));
    } else {
      ul.hidden = true;
    }
    row.append(link(node.n, node.p));
    li.append(row, ul);
    return li;
  }

  const top = el("ul");
  renderChildren(data.tree, top);
  treeEl.append(top);
  treeEl.querySelector('[aria-current="page"]')?.scrollIntoView({ block: "center" });

  // ---- search over titles, paths, summaries and tags
  const index = data.search.map(([title, path, summary, tags]) => ({
    title, path, t: title.toLowerCase(), hay: `${title} ${path} ${summary} ${tags}`.toLowerCase(),
  }));

  function search(q) {
    const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    results.replaceChildren();
    if (!terms.length) {
      results.hidden = true;
      treeEl.hidden = false;
      return;
    }
    const hits = index
      .filter((doc) => terms.every((t) => doc.hay.includes(t)))
      .map((doc) => ({ doc, score: terms.reduce((s, t) => s + (doc.t.includes(t) ? 2 : 0) + (doc.t.startsWith(t) ? 1 : 0), 0) }))
      .sort((a, b) => b.score - a.score || a.doc.title.localeCompare(b.doc.title))
      .slice(0, 60);
    results.append(
      ...(hits.length
        ? hits.map(({ doc }) => el("li", {}, el("a", { href: href(doc.path) }, doc.title, el("span", { className: "path", textContent: doc.path }))))
        : [el("li", { className: "empty", textContent: "No matches" })]),
    );
    results.hidden = false;
    treeEl.hidden = true;
  }

  input?.addEventListener("input", () => search(input.value));
  input?.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { input.value = ""; search(""); }
    if (e.key === "Enter") results.querySelector("a")?.click();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && d.classList.contains("sb-phone-open")) setSidebar(false);
    if (e.key === "/" && !e.target.closest("input, textarea, [contenteditable]")) {
      e.preventDefault();
      if (!isOpen()) setSidebar(true);
      input?.focus();
    }
  });
})();
