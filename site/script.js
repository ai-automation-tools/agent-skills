/* ============================================================
   Agent Skills — Core catalog
   Theme switch · menu · typewriter hero · lightbox · filters · copy
   ============================================================ */
(function () {
  "use strict";

  document.documentElement.classList.add("js");

  // Archify diagrams under assets/diagrams/ (same origin) open Still unless localStorage
  // says "live"; a card's diagram link should open them Live. Reduced motion still wins.
  try { localStorage.setItem("archify-motion", "live"); } catch (e) {}

  /* ---------------------------------------------------------
     0. Theme switch (Light | Dark), stored in localStorage.
        THEME_DEFAULT must match the pre-paint script in index.html.
     --------------------------------------------------------- */
  var THEME_KEY = "agent-skills.theme";
  var THEME_DEFAULT = "dark";
  var THEME_COLOR = { dark: "#060606", light: "#fafafa" };
  var themeBtns = document.querySelectorAll("#themeSw button");

  function setTheme(t) {
    var root = document.documentElement;
    root.classList.remove("light", "dark");
    root.classList.add(t);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", THEME_COLOR[t]);
    themeBtns.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-theme") === t)); });
    // The shared consent banner (ai-automation-tools.dev/consent.js) samples the
    // page colour once when it opens; re-skin it if it's on screen. Its shadow
    // root is open, and its wrapper carries a "dark" or "light" class.
    var consent = document.querySelector("[data-ail-consent-root]");
    var wrap = consent && consent.shadowRoot && consent.shadowRoot.querySelector(".wrap");
    if (wrap) { wrap.classList.toggle("dark", t === "dark"); wrap.classList.toggle("light", t === "light"); }
  }

  setTheme(document.documentElement.classList.contains("light") ? "light" : THEME_DEFAULT);
  themeBtns.forEach(function (b) {
    b.addEventListener("click", function () {
      var t = b.getAttribute("data-theme");
      setTheme(t);
      try { localStorage.setItem(THEME_KEY, t); } catch (e) {}
    });
  });

  /* Phone menu sheet: the top-bar links collapse into it below 760px. */
  var menuBtn = document.getElementById("menuBtn");
  var sheet = document.getElementById("mobileNav");
  if (menuBtn && sheet) {
    menuBtn.addEventListener("click", function () {
      var open = sheet.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(open));
    });
    sheet.addEventListener("click", function (e) {
      if (e.target.closest("a")) { sheet.classList.remove("open"); menuBtn.setAttribute("aria-expanded", "false"); }
    });
  }

  /* Scroll-spy: mark the nav link for the section in view. */
  var navLinks = document.querySelectorAll("#nav a");
  if ("IntersectionObserver" in window && navLinks.length) {
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        navLinks.forEach(function (a) { a.setAttribute("aria-current", String(a.getAttribute("href") === "#" + en.target.id)); });
      });
    }, { rootMargin: "-40% 0px -55% 0px" });
    document.querySelectorAll("main section[id]").forEach(function (sec) { spy.observe(sec); });
  }

  /* Card spotlight: a wash in the card's colour follows the pointer. */
  var grid = document.getElementById("skillGrid");
  if (grid) {
    grid.addEventListener("pointermove", function (e) {
      var card = e.target.closest(".card");
      if (!card) return;
      var r = card.getBoundingClientRect();
      card.style.setProperty("--mx", (e.clientX - r.left) + "px");
      card.style.setProperty("--my", (e.clientY - r.top) + "px");
    });
  }

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------------------------------------------------------
     1. Hero typewriter — cycles the frontmatter of each skill
     --------------------------------------------------------- */
  var TYPED = [
    { name: "repo-docs-builder",    line: ["A repository that reads", "like somebody meant it."] },
    { name: "recipe-validator",     line: ["A script does the maths.", "You supply the judgment."] },
    { name: "task-router",          line: ["Size the job first,", "then pick the model."] },
    { name: "business-plan-builder",line: ["Eight passes, one gate,", "and every number sourced."] },
    { name: "news-images",          line: ["Cartoon-editorial news,", "eight ways."] },
    { name: "html-email-templates", line: ["Emails that survive the", "clients that strip CSS."] }
  ];

  function tokensFor(entry) {
    return [
      { t: "---\n", c: "c" },
      { t: "name: ", c: "k" }, { t: entry.name, c: "v" }, { t: "\n", c: "" },
      { t: "description: >-\n", c: "k" },
      { t: "  " + entry.line[0] + "\n", c: "s" },
      { t: "  " + entry.line[1] + "\n", c: "s" },
      { t: "---", c: "c" }
    ];
  }

  function escapeHtml(s) {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function renderTokens(tokens, count) {
    var out = "", left = count;
    for (var i = 0; i < tokens.length && left > 0; i++) {
      var tok = tokens[i];
      var take = Math.min(left, tok.t.length);
      var slice = escapeHtml(tok.t.slice(0, take));
      out += tok.c ? '<span class="' + tok.c + '">' + slice + "</span>" : slice;
      left -= take;
    }
    return out;
  }

  function totalLength(tokens) {
    return tokens.reduce(function (n, t) { return n + t.t.length; }, 0);
  }

  var typer = document.getElementById("typer");
  if (typer) {
    var index = 0, count = 0, dir = 1;

    var paint = function (tokens, n) { typer.innerHTML = renderTokens(tokens, n); };

    if (reduceMotion) {
      paint(tokensFor(TYPED[0]), totalLength(tokensFor(TYPED[0])));
    } else {
      var step = function () {
        var tokens = tokensFor(TYPED[index]);
        var total = totalLength(tokens);

        if (dir === 1) {
          count += 1;
          paint(tokens, count);
          if (count >= total) { dir = -1; return setTimeout(step, 2100); }
          return setTimeout(step, 26 + Math.random() * 26);
        }

        count -= 3;
        if (count <= 0) {
          count = 0; dir = 1;
          index = (index + 1) % TYPED.length;
          return setTimeout(step, 340);
        }
        paint(tokens, count);
        return setTimeout(step, 14);
      };
      paint(tokensFor(TYPED[0]), 0);
      setTimeout(step, 420);
    }
  }

  /* ---------------------------------------------------------
     2. Screenshots: build-showcase.py writes each card's image paths
        into data-shots (primary first), so nothing is guessed at and
        no request 404s.
     --------------------------------------------------------- */
  var gallery = {}; // skill name -> array of urls
  var galleryAlts = {}; // skill name -> alt per url: the card's own alt, then data-alts
  document.querySelectorAll(".card-media[data-shots]").forEach(function (media) {
    var img = media.querySelector(".shot");
    var name = img && img.getAttribute("data-name");
    if (!name) return;
    gallery[name] = media.getAttribute("data-shots").split(/\s+/).filter(Boolean);
    var rest = [];
    try { rest = JSON.parse(media.getAttribute("data-alts") || "[]"); } catch (e) {}
    galleryAlts[name] = [img.alt].concat(rest);
  });

  /* ---------------------------------------------------------
     3. Lightbox
     --------------------------------------------------------- */
  var lb = document.getElementById("lightbox");
  var lbImg = document.getElementById("lbImg");
  var lbCap = document.getElementById("lbCap");
  var lbPrev = lb && lb.querySelector(".lb-prev");
  var lbNext = lb && lb.querySelector(".lb-next");
  var lbState = { items: [], index: 0, name: "" };
  var lbOpener = null;

  function showLightbox(name, index) {
    var items = gallery[name] || [];
    if (!items.length) return;
    lbState = { items: items, index: index || 0, name: name };
    paintLightbox();
    lb.hidden = false;
    document.body.style.overflow = "hidden";
    lb.querySelector(".lb-close").focus();
  }

  function paintLightbox() {
    var url = lbState.items[lbState.index];
    lbImg.src = url;
    lbImg.alt = (galleryAlts[lbState.name] || [])[lbState.index] || lbState.name + " — image " + (lbState.index + 1);
    lbCap.textContent = lbState.name + "  ·  " + (lbState.index + 1) + " / " + lbState.items.length;
    var multi = lbState.items.length > 1;
    if (lbPrev) lbPrev.hidden = !multi;
    if (lbNext) lbNext.hidden = !multi;
  }

  function closeLightbox() {
    lb.hidden = true;
    lbImg.removeAttribute("src");
    document.body.style.overflow = "";
    if (lbOpener) { lbOpener.focus(); lbOpener = null; }
  }

  function stepLightbox(delta) {
    var n = lbState.items.length;
    if (n < 2) return;
    lbState.index = (lbState.index + delta + n) % n;
    paintLightbox();
  }

  if (lb) {
    document.querySelectorAll(".card-media").forEach(function (media) {
      media.addEventListener("click", function () {
        if (!media.classList.contains("has-shot")) return;
        var name = media.querySelector(".shot").getAttribute("data-name");
        lbOpener = media.closest(".card").querySelector(".link");
        showLightbox(name, 0);
      });
    });

    lb.querySelector(".lb-close").addEventListener("click", closeLightbox);
    if (lbPrev) lbPrev.addEventListener("click", function (e) { e.stopPropagation(); stepLightbox(-1); });
    if (lbNext) lbNext.addEventListener("click", function (e) { e.stopPropagation(); stepLightbox(1); });
    lb.addEventListener("click", function (e) { if (e.target === lb) closeLightbox(); });

    document.addEventListener("keydown", function (e) {
      if (lb.hidden) return;
      if (e.key === "Tab") {
        // Trap focus: cycle through the lightbox's visible buttons only.
        var btns = Array.prototype.filter.call(lb.querySelectorAll("button"), function (b) { return !b.hidden; });
        var i = btns.indexOf(document.activeElement);
        var next = e.shiftKey ? (i <= 0 ? btns.length - 1 : i - 1) : (i + 1) % btns.length;
        e.preventDefault();
        btns[next].focus();
      }
      else if (e.key === "Escape") closeLightbox();
      else if (e.key === "ArrowLeft") stepLightbox(-1);
      else if (e.key === "ArrowRight") stepLightbox(1);
    });
  }

  /* ---------------------------------------------------------
     4. Category filters
     --------------------------------------------------------- */
  var chips = document.querySelectorAll(".chip");
  var cards = document.querySelectorAll("#skillGrid .card");

  function applyFilter(value) {
    cards.forEach(function (card) {
      var match = value === "all" || card.getAttribute("data-category") === value;
      card.classList.toggle("is-hidden", !match);
      if (match && !reduceMotion && card.animate) {
        card.animate(
          [{ opacity: 0, transform: "translateY(12px)" }, { opacity: 1, transform: "none" }],
          { duration: 340, easing: "cubic-bezier(.2,.7,.2,1)" }
        );
      }
    });
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      chips.forEach(function (c) { c.setAttribute("aria-pressed", String(c === chip)); });
      applyFilter(chip.getAttribute("data-filter"));
    });
  });

  /* ---------------------------------------------------------
     5. Copy-to-clipboard
     --------------------------------------------------------- */
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); } catch (e) {}
      document.body.removeChild(ta);
      resolve();
    });
  }

  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    var original = btn.querySelector(".cmd-icon");
    var originalText = original ? original.textContent : null;

    btn.addEventListener("click", function () {
      copyText(btn.getAttribute("data-copy")).then(function () {
        btn.classList.add("is-copied");
        if (original) original.textContent = "copied";
        else btn.textContent = "copied";

        setTimeout(function () {
          btn.classList.remove("is-copied");
          if (original) original.textContent = originalText;
          else btn.textContent = "copy";
        }, 1400);
      });
    });
  });

  /* ---------------------------------------------------------
     Cronsole catalog: rebuild the Schedule list from registry/index.json,
     so the page lists whatever scripts/build-registry.py published. On any
     failure the static fallback item in index.html stays.
     --------------------------------------------------------- */
  var registryList = document.getElementById("registryList");
  if (registryList && window.fetch) {
    fetch("registry/index.json").then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function (index) {
      var templates = (index && index.templates) || [];
      if (!templates.length) return;
      function el(tag, cls, text) {
        var n = document.createElement(tag);
        if (cls) n.className = cls;
        if (text) n.textContent = text;
        return n;
      }
      registryList.textContent = "";
      templates.forEach(function (t) {
        var a = el("a", "proj");
        a.href = "registry/" + t.path;
        a.setAttribute("download", "");
        var glyph = el("span", "proj-glyph", "⏱️");
        glyph.setAttribute("aria-hidden", "true");
        var main = el("span", "proj-main");
        main.appendChild(el("span", "proj-name", t.name));
        var meta = el("span", "proj-skills");
        meta.appendChild(el("code", "", t.id));
        meta.appendChild(el("span", "", String(t.description || "").split(". ")[0].replace(/\.$/, "") + "."));
        main.appendChild(meta);
        var go = el("span", "proj-go", "↓");
        go.setAttribute("aria-hidden", "true");
        a.appendChild(glyph);
        a.appendChild(main);
        a.appendChild(go);
        var li = el("li");
        li.appendChild(a);
        registryList.appendChild(li);
      });
    }).catch(function () {});
  }

  /* ---------------------------------------------------------
     6. Scroll reveal
     --------------------------------------------------------- */
  var revealables = document.querySelectorAll(".reveal");
  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealables.forEach(function (el) { el.classList.add("is-in"); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });

    revealables.forEach(function (el, i) {
      el.style.transitionDelay = Math.min(i % 4, 3) * 60 + "ms";
      io.observe(el);
    });
  }
})();
