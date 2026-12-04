// Turn a repo's Markdown guides into a static three-pane docs section (docs-site skill).
// One-shot: after the run the HTML pages are the source; edit them by hand from then on.
//
//   cd <scratch folder>; npm install marked
//   node <skill>/scripts/build-docs.mjs <docs.config.json>
//
// marked is found from the current folder, so the skill folder stays free of node_modules.
// Paths in the config (repo.clone, out) are relative to the config file. See docs.config.example.json.
import { readFileSync, writeFileSync, mkdirSync, existsSync, cpSync } from 'node:fs';
import { resolve, dirname, posix } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

let marked, Lexer, Parser;
try { ({ marked, Lexer, Parser } = await import(pathToFileURL(createRequire(resolve('noop.js')).resolve('marked')).href)); }
catch { console.error('marked not found here: run `npm install marked` in this folder first.'); process.exit(2); }

const HERE = dirname(fileURLToPath(import.meta.url));
const ASSETS = resolve(HERE, '../assets');
const cfgPath = process.argv[2];
if (!cfgPath) { console.error('usage: node build-docs.mjs <docs.config.json>'); process.exit(2); }
const cfg = JSON.parse(readFileSync(cfgPath, 'utf8'));
const base = dirname(resolve(cfgPath));
const APP = resolve(base, cfg.repo.clone);
const OUT = resolve(base, cfg.out);
const REPO = cfg.repo.url.replace(/\/$/, '');
const GH = `${REPO}/blob/${cfg.repo.branch ?? 'main'}/`;
const ORIGIN = cfg.site.origin.replace(/\/?$/, '/') + 'docs/';

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const PICTO = /[\p{Extended_Pictographic}\u{1F1E6}-\u{1F1FF}][\u{FE0F}\u{200D}\p{Extended_Pictographic}]*\s?/gu;
const ghSlug = t => t.toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/ /g, '-');
// Plain text of inline tokens, from marked's own text renderer: never HTML-parsed by regex. Escape it to insert it.
const PLAIN = new Parser();
PLAIN.textRenderer.html = () => '';   // inline HTML adds no text
const plain = tokens => PLAIN.parseInline(tokens, PLAIN.textRenderer).replace(PICTO, '').trim();
const mySlug = t => t.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').trim().replace(/\s+/g, '-');

// Sidebar: the intro page leads the first group; ext items are links out (a repo path or a URL).
const INTRO = { file: 'index.html', href: './', title: cfg.intro?.title ?? 'Introduction', intro: true };
const GROUPS = cfg.groups.map((g, i) => ({ label: g.label, items: (i === 0 ? [INTRO] : []).concat(g.pages) }));
for (const g of GROUPS) for (const p of g.items) {
  if (p.ext && !/^https?:/.test(p.ext)) p.ext = GH + p.ext;
  if (p.file) p.href ??= p.file;
}
const PAGES = GROUPS.flatMap(g => g.items).filter(p => p.file);
const BY_SRC = new Map(PAGES.filter(p => p.src).map(p => [p.src, p]));

// Strip the repo-docs chrome: a centered header block (title, tagline, badges) up to the first rule,
// a centered prev/next footer, back-to-top paragraphs and bare anchors. A plain file loses its # title.
function parse(page) {
  let md = readFileSync(resolve(APP, page.src), 'utf8').replace(/\r\n/g, '\n');
  let lede = page.lede ?? '';
  const rule = md.indexOf('\n---\n');
  if (rule !== -1 && /align="center"|<a id=/.test(md.slice(0, rule))) {
    lede ||= (md.slice(0, rule).match(/<em>([\s\S]*?)<\/em>/) || [])[1]?.trim() ?? '';
    md = md.slice(rule + 5);
  } else md = md.replace(/^\s*# .+\n/, '');
  const last = md.lastIndexOf('\n---\n');
  if (last !== -1 && /align="center"/.test(md.slice(last))) md = md.slice(0, last);
  md = md.replace(/<p align="right">[\s\S]*?<\/p>/g, '').replace(/<a id="[^"]*"><\/a>/g, '');
  return { lede: lede || page.desc || '', md };
}

// Pass 1: GitHub heading slug -> our slug, per page, so cross-page #fragments still land.
const anchors = new Map();
for (const p of PAGES.filter(p => p.src)) {
  const map = new Map();
  for (const m of parse(p).md.matchAll(/^#{2,4} (.+)$/gm)) {
    const raw = m[1].replace(/`/g, '');
    map.set(ghSlug(raw), mySlug(raw.replace(PICTO, '')));
  }
  anchors.set(p.src, map);
}

// A link to a migrated page becomes its .html; any other repo path goes to GitHub.
function rewriteHref(href, page) {
  if (/^(https?:|mailto:)/.test(href)) return href;
  const [path, frag] = href.split('#');
  const target = path ? posix.normalize(posix.join(posix.dirname(page.src), path)) : page.src;
  const local = BY_SRC.get(target);
  if (local) {
    const f = frag ? '#' + (anchors.get(target).get(frag) ?? frag) : '';
    return (local === page && f ? '' : local.href) + f;
  }
  return GH + target + (frag ? '#' + frag : '');
}

function render(page) {
  const { lede, md } = parse(page);
  const tokens = marked.lexer(md, { gfm: true });
  // Heading text from the tokens, in document order, which is the order the <h2-4> tags render in.
  const heads = [];
  marked.walkTokens(tokens, t => { if (t.type === 'heading' && t.depth >= 2 && t.depth <= 4) heads.push(plain(t.tokens)); });
  let html = marked.parser(tokens);
  const toc = [];
  html = html.replace(/<h([234])>([\s\S]*?)<\/h\1>/g, (_, n, inner) => {
    const text = heads.shift(), id = mySlug(text);
    if (n !== '4') toc.push({ n, id, text });
    return `<h${n} id="${id}" tabindex="-1">${inner.replace(PICTO, '').trim()}</h${n}>`;
  });
  html = html.replace(PICTO, '');
  html = html.replace(/href="([^"]+)"/g, (_, h) => `href="${esc(rewriteHref(h.replace(/&amp;/g, '&'), page))}"`);
  html = html.replace(/<blockquote>\s*<p>\[!(\w+)\]\s*([\s\S]*?)<\/blockquote>/g, (_, kind, body) =>
    `<div class="callout callout-${kind.toLowerCase()}" role="note"><p><strong>${kind[0] + kind.slice(1).toLowerCase()}.</strong> ${body}</div>`);
  html = html.replace(/<pre><code(?: class="language-([\w-]+)")?>/g, (_, lang = 'text') =>
    `<div class="code"><div class="code-bar"><span>${lang}</span><button type="button" class="copy" aria-label="Copy ${lang} code">Copy</button></div><pre tabindex="0"><code>`);
  html = html.replace(/<\/code><\/pre>/g, '</code></pre></div>');
  html = html.replace(/<table>/g, '<div class="table-wrap" tabindex="0" role="region" aria-label="Table, scrolls sideways"><table>').replace(/<\/table>/g, '</table></div>');
  return { lede: lede.replace(PICTO, ''), html, toc };
}

// The intro page: the configured opening, then one card grid per group.
function intro() {
  const cards = GROUPS.map(g => {
    const items = g.items.filter(p => p.file && !p.intro);
    if (!items.length) return '';
    const id = mySlug(g.label);
    return `<h2 id="${id}" tabindex="-1">${esc(g.label)}</h2>\n<div class="cards">\n` +
      items.map(p => `<a class="card" href="${p.href}"><h3>${esc(p.title)}</h3><p>${marked.parseInline(p.desc ?? '')}</p></a>`).join('\n') + '\n</div>';
  }).filter(Boolean);
  return {
    lede: cfg.intro?.lede ?? '',
    html: [cfg.intro?.html ?? '', ...cards, cfg.intro?.after ?? ''].filter(Boolean).join('\n'),
    toc: GROUPS.filter(g => g.items.some(p => p.file && !p.intro)).map(g => ({ n: '2', id: mySlug(g.label), text: g.label })),
  };
}

const EXT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>';
const nav = current => GROUPS.map((g, i) => `
      <div class="nav-group">
        <p class="nav-label" id="nav-g${i}">${esc(g.label)}</p>
        <ul aria-labelledby="nav-g${i}">
${g.items.map(p => p.ext
    ? `          <li><a href="${esc(p.ext)}" class="ext">${esc(p.title)}${EXT}</a></li>`
    : `          <li><a href="${p.href}" data-page${p === current ? ' aria-current="page"' : ''}>${esc(p.title)}</a></li>`).join('\n')}
        </ul>
      </div>`).join('');

const top = cfg.site.topNav ?? [{ title: 'Overview', href: '../' }, { title: 'Docs', href: './' }];
const topNav = top.map(l => `<a href="${esc(l.href)}"${l.href === './' ? ' aria-current="true"' : ''}>${esc(l.title)}</a>`).join('');
const navSite = top.filter(l => l.href !== './').map(l => `<a href="${esc(l.href)}">${esc(l.title)}</a>`).join('');
const footer = (cfg.site.footer ?? []).map(l => `<a href="${esc(l.href)}"${l.attr ? ' ' + l.attr : ''}>${esc(l.title)}</a>`).join('\n      ');
const scripts = (cfg.site.scripts ?? []).map(s => `\n<script src="${esc(s)}" defer></script>`).join('');
const domain = new URL(cfg.site.origin).host;
const themeKey = cfg.site.themeKey;
if (!themeKey) { console.error('site.themeKey is required: the homepage\'s localStorage key, so both share one theme.'); process.exit(2); }

const tpl = readFileSync(resolve(ASSETS, 'template.html'), 'utf8')
  .replaceAll('{{SITE_NAME}}', esc(cfg.site.name)).replace('{{OG_SITE}}', esc(cfg.site.ogSiteName ?? cfg.site.name)).replaceAll('{{REPO_URL}}', REPO)
  .replaceAll('{{FAVICON}}', cfg.site.favicon ?? '../favicon.svg').replaceAll('{{THEME_KEY}}', themeKey)
  .replace('{{SRC_NOTE}}', cfg.site.srcNote).replace('{{TOPNAV}}', topNav).replace('{{NAV_SITE}}', navSite)
  .replace('{{DOMAIN}}', domain).replace('{{FOOTER}}', footer).replace('{{SCRIPTS}}', scripts);

mkdirSync(OUT, { recursive: true });
for (const [i, p] of PAGES.entries()) {
  const r = p.intro ? intro() : render(p);
  const prev = PAGES[i - 1], next = PAGES[i + 1];
  const group = GROUPS.find(g => g.items.includes(p)).label;
  const pager = `<nav class="pager" aria-label="Previous and next page">${prev ? `<a class="prev" href="${prev.href}"><span>Previous</span>${esc(prev.title)}</a>` : '<span></span>'}${next ? `<a class="next" href="${next.href}"><span>Next</span>${esc(next.title)}</a>` : ''}</nav>`;
  const toc = r.toc.map(t => `<li${t.n === '3' ? ' class="sub"' : ''}><a href="#${t.id}">${esc(t.text)}</a></li>`).join('\n          ');
  const out = tpl
    .replaceAll('{{TITLE}}', p.intro ? `${esc(cfg.site.name)} docs` : `${esc(p.title)} · ${esc(cfg.site.name)} docs`)
    .replaceAll('{{DESC}}', esc(plain(Lexer.lexInline(r.lede))))
    .replaceAll('{{URL}}', ORIGIN + (p.intro ? '' : p.file))
    .replace('{{NAV}}', nav(p)).replace('{{GROUP}}', esc(group)).replace('{{H1}}', esc(p.title))
    .replace('{{LEDE}}', marked.parseInline(r.lede)).replace('{{BODY}}', r.html.trim()).replace('{{PAGER}}', pager).replace('{{TOC}}', toc);
  writeFileSync(resolve(OUT, p.file), out);
  console.log(p.file.padEnd(28), String(r.toc.length).padStart(3), 'outline entries');
}

// docs.js gets the theme key; docs.css gets the site's accent (dark, then light).
writeFileSync(resolve(OUT, 'docs.js'), readFileSync(resolve(ASSETS, 'docs.js'), 'utf8').replace('{{THEME_KEY}}', themeKey));
let css = readFileSync(resolve(ASSETS, 'docs.css'), 'utf8');
let mode = 0;
css = css.replace(/--accent: [^;]+; --accent-hover: [^;]+; --accent-ink: [^;]+;/g, m => {
  const a = cfg.site.accent?.[['dark', 'light'][mode++]];
  return a ? `--accent: ${a[0]}; --accent-hover: ${a[1]}; --accent-ink: ${a[2]};` : m;
});
writeFileSync(resolve(OUT, 'docs.css'), css);

// Fonts: the pages load ../fonts/; copy web-house-style's pair there if the site has none.
const fonts = resolve(OUT, '../fonts');
const houseFonts = resolve(HERE, '../../web-house-style/assets/fonts');
if (!existsSync(resolve(fonts, 'inter-latin.woff2'))) {
  if (existsSync(houseFonts)) { cpSync(houseFonts, fonts, { recursive: true }); console.log('copied fonts ->', fonts); }
  else console.warn('WARN: no', fonts, '- copy web-house-style/assets/fonts there.');
}
console.log(`${PAGES.length} pages -> ${OUT}`);
