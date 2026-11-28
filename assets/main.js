// Content and language toggle. Text comes from content/en.json and content/zh.json and is
// written into the skeleton's slots:
//   data-k="a.b.0.c"      text of the element
//   data-ka="attr:a.b"    an attribute (comma-separate several)
//   data-mailto="a.b"     href="mailto:<value>"
//   data-link="a.b"       on an <a>: optional URL, opened in a new window; without one the <a>
//                         has no href and reads as plain text
//   data-href="a.b"       the same for a page on this site, opened in the same window
//   data-optional         hide the element when its value is empty
//   data-other-lang       mark the element as being in the other language
// index.html carries a copy of both files (the content-* blocks, kept in sync by edit.py), so
// the page renders straight away and also when opened as a file. Over http the JSON files are
// fetched as well, and win if they differ from the copy.
// The initial language is set by the inline script in <head>.
(function () {
  var root = document.documentElement;
  var button = document.getElementById("lang-toggle");
  var content = {};

  function get(obj, path) {
    return path.split(".").reduce(function (o, k) { return o == null ? undefined : o[k]; }, obj);
  }

  function each(selector, fn) {
    Array.prototype.forEach.call(document.querySelectorAll(selector), fn);
  }

  function render(lang) {
    var c = content[lang];
    var other = lang === "zh" ? "en" : "zh-Hans";
    each("[data-k]", function (el) {
      var v = get(c, el.getAttribute("data-k"));
      el.textContent = v == null ? "" : v;
      if (el.hasAttribute("data-optional")) { el.hidden = !v; }
    });
    each("[data-ka]", function (el) {
      el.getAttribute("data-ka").split(",").forEach(function (pair) {
        var i = pair.indexOf(":");
        var v = get(c, pair.slice(i + 1).trim());
        el.setAttribute(pair.slice(0, i).trim(), v == null ? "" : v);
      });
    });
    each("[data-mailto]", function (el) {
      el.setAttribute("href", "mailto:" + (get(c, el.getAttribute("data-mailto")) || ""));
    });
    each("[data-link]", function (el) {
      var v = get(c, el.getAttribute("data-link"));
      if (v) {
        el.setAttribute("href", v);
        el.setAttribute("target", "_blank");
        el.setAttribute("rel", "noopener noreferrer");
      } else {
        el.removeAttribute("href");
        el.removeAttribute("target");
        el.removeAttribute("rel");
      }
    });
    each("[data-href]", function (el) {
      var v = get(c, el.getAttribute("data-href"));
      if (v) { el.setAttribute("href", v); } else { el.removeAttribute("href"); }
    });
    each("[data-other-lang]", function (el) { el.setAttribute("lang", other); });
  }

  function current() { return root.getAttribute("data-lang") === "zh" ? "zh" : "en"; }

  function setLang(lang) {
    root.setAttribute("data-lang", lang);
    root.setAttribute("lang", lang === "zh" ? "zh-Hans" : "en");
    if (content[lang]) { render(lang); }
    try { localStorage.setItem("lang", lang); } catch (e) {}
  }

  function inline(lang) {
    var el = document.getElementById("content-" + lang);
    try { return el ? JSON.parse(el.textContent) : null; } catch (e) { return null; }
  }

  content.en = inline("en");
  content.zh = inline("zh");
  setLang(current());
  root.classList.remove("is-loading");
  button.addEventListener("click", function () {
    setLang(current() === "zh" ? "en" : "zh");
  });
  // For the in-place editor that edit.py adds to the page; unused on the published site.
  window.homepage = {
    lang: current,
    get: function (lang) { return content[lang]; },
    set: function (lang, data) { content[lang] = data; if (lang === current()) { render(lang); } },
    render: function () { render(current()); }
  };

  if (location.protocol === "file:" || !window.fetch) { return; }
  function load(lang) {
    // no-cache: revalidate with the server, so a saved edit shows on the next reload.
    return fetch("content/" + lang + ".json", { cache: "no-cache" }).then(function (r) {
      if (!r.ok) { throw new Error(r.status + " " + r.url); }
      return r.json();
    });
  }
  Promise.all([load("en"), load("zh")]).then(function (r) {
    if (JSON.stringify(r[0]) === JSON.stringify(content.en) &&
        JSON.stringify(r[1]) === JSON.stringify(content.zh)) { return; }
    content.en = r[0];
    content.zh = r[1];
    setLang(current());
    window.dispatchEvent(new Event("content-updated"));
  }).catch(function () { /* keep the copy in index.html */ });
})();

// Section navigation: highlight the entry for the section being read.
(function () {
  var nav = document.getElementById("nav");
  var links = Array.prototype.slice.call(nav.querySelectorAll('a[href^="#"]'));
  var sections = links.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
  var current = null;
  var pending = false;

  function setActive(i) {
    if (i === current) { return; }
    current = i;
    links.forEach(function (a, j) {
      a.classList.toggle("is-active", j === i);
      if (j === i) { a.setAttribute("aria-current", "true"); } else { a.removeAttribute("aria-current"); }
    });
    // On the narrow top bar, keep the active entry in view (horizontal scroll only).
    if (i !== null && nav.scrollWidth > nav.clientWidth) {
      var a = links[i];
      var left = a.offsetLeft - (nav.clientWidth - a.offsetWidth) / 2;
      nav.scrollTo({ left: Math.max(0, left), behavior: "smooth" });
    }
  }

  // After a click, keep that entry lit while the page scrolls to it: sections near the
  // bottom may never reach the reading line. Any scrolling by the reader releases it.
  var clicked = null;
  function release() { if (clicked !== null) { clicked = null; schedule(); } }

  function update() {
    pending = false;
    if (clicked !== null) { setActive(clicked); return; }
    var doc = document.documentElement;
    // At the very bottom, short final sections never reach the reading line.
    if (window.innerHeight + window.scrollY >= doc.scrollHeight - 2) {
      setActive(sections.length - 1);
      return;
    }
    var line = window.innerHeight * 0.3;
    var active = null;
    sections.forEach(function (s, i) {
      if (s.getBoundingClientRect().top <= line) { active = i; }
    });
    setActive(active);
  }

  function schedule() {
    if (!pending) { pending = true; window.requestAnimationFrame(update); }
  }

  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule);
  ["wheel", "touchstart", "keydown"].forEach(function (type) {
    window.addEventListener(type, release, { passive: true });
  });
  links.forEach(function (a, i) {
    a.addEventListener("click", function () { clicked = i; setActive(i); });
  });
  // Newer text from content/*.json can shift the sections: measure again.
  window.addEventListener("content-updated", schedule);
  update();
})();
