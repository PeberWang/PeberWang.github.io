#!/usr/bin/env python3
"""Local editor for the homepage text in content/zh.json and content/en.json.

    python3 edit.py          start the editor
    python3 edit.py --sync   only rewrite index.html from the JSON files, then exit

Serves on 127.0.0.1 at a random port and prints two addresses: the editor (/edit) and
the page itself (/). Saving writes the JSON back, keeps the previous version as
content/<lang>.json.bak, and rewrites index.html so it carries the same text: a copy of
both JSON files in <script type="application/json"> blocks (used when the page is opened
as a file), and the English text in the slots themselves (shown when JS is off).
Standard library only; works on the system Python 3.9.
"""

import html
import json
import re
import mimetypes
import os
import secrets
import shutil
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
LANGS = ("zh", "en")
TOKEN = secrets.token_urlsafe(18)
# Only these parts of the folder are served as the page; notes, backups and this script are not.
STATIC_DIRS = ("assets",)


def content_path(lang):
    return CONTENT / (lang + ".json")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def shape(value):
    """Structure without the text: the editor may change strings, never keys or list lengths."""
    if isinstance(value, dict):
        return {k: shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shape(v) for v in value]
    if isinstance(value, str):
        return "str"
    raise ValueError("only text values are allowed, got %s" % type(value).__name__)


def write_text(path, text):
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def write_json(lang, data):
    path = content_path(lang)
    bak = path.with_name(path.name + ".bak")
    shutil.copy2(path, bak)
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    sync_html()
    return bak


# index.html is the skeleton plus text filled in from the JSON. Slots are leaf elements, so
# their content is plain text. The static fill is English, matching the default language.
HTML_PATH = ROOT / "index.html"
TEXT_SLOT = re.compile(r'(<(\w+)\b[^>]*?\sdata-k="([^"]+)"[^>]*>)(.*?)(</\2>)', re.S)
MARKED_TAG = re.compile(r'<\w+\b[^>]*\sdata-(?:k|ka|mailto|optional|other-lang)\b[^>]*>')
INLINE_BLOCK = re.compile(r'(<script type="application/json" id="content-(zh|en)">)(.*?)(</script>)', re.S)


def lookup(data, path):
    for key in path.split("."):
        data = data[int(key)] if isinstance(data, list) else data[key]
    return data


def set_attr(tag, name, value):
    value = html.escape(value, quote=True)
    pattern = re.compile(r'(\s%s=")[^"]*(")' % re.escape(name))
    if pattern.search(tag):
        return pattern.sub(lambda m: m.group(1) + value + m.group(2), tag, count=1)
    return tag[:-1] + ' %s="%s">' % (name, value)


def get_attr(tag, name):
    m = re.search(r'\s%s="([^"]*)"' % re.escape(name), tag)
    return m and html.unescape(m.group(1))


def fill_tag(tag, data):
    for pair in (get_attr(tag, "data-ka") or "").split(","):
        if ":" in pair:
            name, path = pair.split(":", 1)
            tag = set_attr(tag, name.strip(), lookup(data, path.strip()))
    if get_attr(tag, "data-mailto"):
        tag = set_attr(tag, "href", "mailto:" + lookup(data, get_attr(tag, "data-mailto")))
    if re.search(r"\sdata-other-lang\b", tag):
        tag = set_attr(tag, "lang", "zh-Hans")
    if re.search(r"\sdata-optional\b", tag):
        tag = re.sub(r"\shidden(?=[\s>])", "", tag)
        if not lookup(data, get_attr(tag, "data-k")):
            tag = tag[:-1] + " hidden>"
    return tag


def inline_json(data):
    # < keeps "</script>" or "<!--" in the text from ending the block early.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def render_html(page, en, zh):
    page = TEXT_SLOT.sub(lambda m: m.group(1) + html.escape(lookup(en, m.group(3)), quote=False) + m.group(5), page)
    page = MARKED_TAG.sub(lambda m: fill_tag(m.group(0), en), page)
    found = set()

    def block(m):
        found.add(m.group(2))
        return m.group(1) + inline_json(zh if m.group(2) == "zh" else en) + m.group(4)

    page = INLINE_BLOCK.sub(block, page)
    if found != set(LANGS):
        raise ValueError("index.html is missing a content-zh or content-en block")
    return page


def sync_html():
    """Rewrite index.html from the JSON files. Returns True if anything changed."""
    page = HTML_PATH.read_text(encoding="utf-8")
    new = render_html(page, read_json(content_path("en")), read_json(content_path("zh")))
    if new != page:
        write_text(HTML_PATH, new)
    return new != page


def restore_json(lang):
    """Swap the file with its .bak, so pressing it twice gets back to where you were."""
    path = content_path(lang)
    bak = path.with_name(path.name + ".bak")
    if not bak.exists():
        raise ValueError("no backup for %s yet" % lang)
    data = read_json(bak)
    if shape(data) != shape(read_json(content_path(other(lang)))):
        raise ValueError("%s has a different structure from %s.json" % (bak.name, other(lang)))
    write_json(lang, data)


def other(lang):
    return "en" if lang == "zh" else "zh"


class Handler(BaseHTTPRequestHandler):
    server_version = "homepage-edit"

    def log_message(self, fmt, *args):
        if not self.path.startswith(("/assets/", "/content/")):
            sys.stderr.write("  %s %s\n" % (self.command, self.path))

    # Reject requests addressed to any other host name (guards against DNS rebinding).
    def host_ok(self):
        port = self.server.server_address[1]
        return self.headers.get("Host") in ("127.0.0.1:%d" % port, "localhost:%d" % port)

    def send(self, status, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.host_ok():
            return self.send(403, {"error": "bad host"})
        path = urlsplit(self.path).path
        if path in ("/edit", "/edit/"):
            return self.send(200, EDITOR_HTML.replace("__TOKEN__", TOKEN), "text/html; charset=utf-8")
        if path == "/api/content":
            if self.headers.get("X-Edit-Token") != TOKEN:
                return self.send(403, {"error": "bad token"})
            return self.send(200, {lang: read_json(content_path(lang)) for lang in LANGS})
        return self.static(path)

    def static(self, path):
        if path == "/":
            target = ROOT / "index.html"
        elif path in ("/content/zh.json", "/content/en.json"):
            target = ROOT / path.lstrip("/")
        elif path.startswith(tuple("/%s/" % d for d in STATIC_DIRS)):
            target = (ROOT / path.lstrip("/")).resolve()
            if not any(str(target).startswith(str(ROOT / d) + os.sep) for d in STATIC_DIRS):
                return self.send(404, {"error": "not found"})
        else:
            return self.send(404, {"error": "not found"})
        if not target.is_file():
            return self.send(404, {"error": "not found"})
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/json", "application/javascript"):
            ctype += "; charset=utf-8"
        return self.send(200, target.read_bytes(), ctype)

    def do_POST(self):
        if not self.host_ok() or self.headers.get("X-Edit-Token") != TOKEN:
            return self.send(403, {"error": "forbidden"})
        path = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(length).decode("utf-8"))
            lang = req.get("lang")
            if lang not in LANGS:
                raise ValueError("unknown language")
            if path == "/api/save":
                data = req.get("data")
                if shape(data) != shape(read_json(content_path(other(lang)))):
                    raise ValueError("fields differ from %s.json; keys and list lengths must match" % other(lang))
                bak = write_json(lang, data)
                return self.send(200, {"ok": True, "backup": str(bak.relative_to(ROOT))})
            if path == "/api/restore":
                restore_json(lang)
                return self.send(200, {"ok": True, "data": read_json(content_path(lang))})
            return self.send(404, {"error": "not found"})
        except (ValueError, json.JSONDecodeError) as e:
            return self.send(400, {"error": str(e)})


EDITOR_HTML = r"""<!doctype html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>主页文案编辑器</title>
<style>
  :root { --fg:#1a1a1a; --muted:#6b6b6b; --line:#d9d9d9; --accent:#1f3f63; --warn:#9a5b00;
          font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",sans-serif; color:var(--fg); }
  * { box-sizing:border-box; }
  body { margin:0; display:grid; grid-template-rows:auto 1fr; height:100vh; }
  header { display:flex; align-items:center; gap:.75rem; padding:.6rem 1rem; border-bottom:1px solid var(--line); }
  header h1 { font-size:1rem; font-weight:600; margin:0 auto 0 0; }
  button, .btn { font:inherit; font-size:.88rem; padding:.3rem .8rem; border:1px solid var(--line); background:#fff;
                 border-radius:3px; cursor:pointer; color:var(--fg); text-decoration:none; }
  button:hover, .btn:hover { border-color:var(--fg); }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  button:disabled { opacity:.45; cursor:default; }
  .seg { display:inline-flex; }
  .seg button { border-radius:0; }
  .seg button:first-child { border-radius:3px 0 0 3px; }
  .seg button:last-child { border-radius:0 3px 3px 0; border-left:0; }
  .seg button[aria-pressed="true"] { background:var(--fg); border-color:var(--fg); color:#fff; }
  #status { font-size:.82rem; color:var(--muted); min-width:10rem; text-align:right; }
  #status.dirty { color:var(--warn); }
  main { display:grid; grid-template-columns:12rem 1fr; min-height:0; }
  nav { border-right:1px solid var(--line); overflow:auto; padding:.5rem 0; }
  nav button { display:block; width:100%; text-align:left; border:0; border-radius:0; padding:.5rem 1rem; }
  nav button[aria-current="true"] { background:#f0f0f0; font-weight:600; }
  nav button.dirty::after { content:" ●"; color:var(--warn); }
  nav small { color:var(--muted); margin-left:.3rem; font-weight:400; }
  #fields { overflow:auto; padding:1rem 1.5rem 4rem; max-width:52rem; }
  fieldset { border:1px solid var(--line); border-radius:3px; margin:0 0 1rem; padding:.6rem 1rem .2rem; }
  legend { font-size:.85rem; color:var(--muted); padding:0 .3rem; }
  .field { margin:0 0 1rem; }
  .field label { display:block; font-size:.86rem; font-weight:600; margin-bottom:.25rem; }
  .field label code { font-weight:400; color:var(--muted); font-size:.75rem; margin-left:.4rem; }
  textarea { width:100%; font:inherit; font-size:.95rem; line-height:1.55; padding:.4rem .55rem; border:1px solid var(--line);
             border-radius:3px; resize:vertical; }
  textarea:focus { outline:none; border-color:var(--accent); }
  textarea.changed { border-color:var(--warn); background:#fffaf0; }
  .ref { font-size:.8rem; color:var(--muted); margin-top:.2rem; white-space:pre-wrap; }
  .ref b { font-weight:500; }
</style>
</head>
<body>
<header>
  <h1>主页文案编辑器</h1>
  <span class="seg" role="group" aria-label="语言">
    <button type="button" data-lang="zh" aria-pressed="true">中文</button>
    <button type="button" data-lang="en" aria-pressed="false">English</button>
  </span>
  <span id="status">载入中…</span>
  <button type="button" id="restore" title="把当前语言换回上次保存前的版本（.bak）">撤回上次保存</button>
  <button type="button" id="save" class="primary" disabled title="⌘S / Ctrl+S">保存</button>
  <a class="btn" id="view" href="/" target="homepage-preview">打开页面</a>
</header>
<main>
  <nav id="blocks" aria-label="区块"></nav>
  <section id="fields"></section>
</main>
<script>
const TOKEN = "__TOKEN__";
const BLOCKS = { meta:"页面信息", nav:"目录", hero:"首屏", about:"简介", research:"研究",
                 projects:"项目", writing:"写作", contact:"联系", footer:"页脚" };
const LABELS = {
  title:"标题", description:"页面描述（搜索结果里显示）", lang_toggle:"语言按钮文字", lang_toggle_aria:"语言按钮读屏说明",
  about:"简介", research:"研究", projects:"项目", writing:"写作", contact:"联系",
  name:"名字", alt_name:"另一种语言的名字", tagline:"一句话介绍", affiliation:"身份",
  link_email:"Email 按钮", link_github:"GitHub 按钮", link_cv:"CV 按钮", cv_pending:"CV 按钮小字（留空则不显示）",
  cv_pending_tooltip:"CV 按钮悬停提示", portrait_alt:"照片替代文字", now:"照片下的「现在」",
  paragraphs:"正文段落", items:"条目", question:"问题", method:"方法",
  subtitle:"副标题", intro:"开头一段", cards:"卡片", local_name:"名字旁的中文名（留空则不显示）",
  status:"小标题（类别 · 状态）", summary:"定位", detail:"在做什么", note:"标签（留空则不显示）",
  email_label:"邮箱标签", email:"邮箱地址（也用于首屏 Email 按钮）", github_label:"GitHub 标签",
  github_handle:"GitHub 显示名", copyright:"版权行"
};
const LANGS = ["zh", "en"];
const LANG_NAME = { zh:"中文", en:"English" };

const state = { lang:"zh", block:"meta", saved:{}, data:{} };
const $ = (s) => document.querySelector(s);
const clone = (x) => JSON.parse(JSON.stringify(x));
const get = (o, path) => path.reduce((v, k) => v == null ? undefined : v[k], o);
function set(o, path, value) { get(o, path.slice(0, -1))[path[path.length - 1]] = value; }
const other = (l) => l === "zh" ? "en" : "zh";
const isDirty = (lang, block) => JSON.stringify(block ? state.data[lang][block] : state.data[lang]) !==
                                 JSON.stringify(block ? state.saved[lang][block] : state.saved[lang]);

async function api(method, url, body) {
  const r = await fetch(url, { method, headers:{ "X-Edit-Token":TOKEN, "Content-Type":"application/json" },
                               body: body ? JSON.stringify(body) : undefined });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.status);
  return j;
}

function el(tag, props, ...kids) {
  const e = document.createElement(tag);
  Object.assign(e, props || {});
  kids.forEach((k) => e.append(k));
  return e;
}

function renderBlocks() {
  const nav = $("#blocks");
  nav.replaceChildren();
  Object.keys(state.data[state.lang]).forEach((b) => {
    const btn = el("button", { type:"button", textContent: BLOCKS[b] || b });
    btn.append(el("small", { textContent:b }));
    btn.setAttribute("aria-current", String(b === state.block));
    if (isDirty("zh", b) || isDirty("en", b)) btn.classList.add("dirty");
    btn.onclick = () => { state.block = b; renderBlocks(); renderFields(); };
    nav.append(btn);
  });
}

function fieldFor(path) {
  const key = path[path.length - 1];
  const label = typeof key === "number" ? "第 " + (key + 1) + " 段" : (LABELS[key] || key);
  const ta = el("textarea", { value: get(state.data[state.lang], path), rows: 1 });
  const fit = () => { ta.style.height = "auto"; ta.style.height = ta.scrollHeight + 2 + "px"; };
  const mark = () => ta.classList.toggle("changed", ta.value !== get(state.saved[state.lang], path));
  ta.oninput = () => { set(state.data[state.lang], path, ta.value); fit(); mark(); refresh(); };
  requestAnimationFrame(fit);
  mark();
  const ref = get(state.data[other(state.lang)], path);
  return el("div", { className:"field" },
    el("label", {}, label, el("code", { textContent: path.join(".") })),
    ta,
    el("div", { className:"ref" }, el("b", { textContent: LANG_NAME[other(state.lang)] + "：" }), ref === "" ? "（空）" : ref));
}

function build(value, path, into) {
  if (typeof value === "string") { into.append(fieldFor(path)); return; }
  if (Array.isArray(value) && value.length && typeof value[0] === "object") {
    value.forEach((v, i) => {
      const fs = el("fieldset", {}, el("legend", { textContent: (LABELS[path[path.length - 1]] || "") + " " + (i + 1) }));
      build(v, path.concat(i), fs);
      into.append(fs);
    });
    return;
  }
  const keys = Array.isArray(value) ? value.map((_, i) => i) : Object.keys(value);
  keys.forEach((k) => build(value[k], path.concat(k), into));
}

function renderFields() {
  const box = $("#fields");
  box.replaceChildren();
  build(state.data[state.lang][state.block], [state.block], box);
  box.scrollTop = 0;
}

function refresh(msg) {
  const dirty = LANGS.filter((l) => isDirty(l));
  $("#save").disabled = dirty.length === 0;
  const s = $("#status");
  s.classList.toggle("dirty", dirty.length > 0);
  s.textContent = msg || (dirty.length ? "未保存：" + dirty.map((l) => LANG_NAME[l]).join("、") : "已是最新");
  document.querySelectorAll("#blocks button").forEach((b) => {
    const key = b.querySelector("small").textContent;
    b.classList.toggle("dirty", isDirty("zh", key) || isDirty("en", key));
  });
}

function setLang(lang) {
  state.lang = lang;
  document.querySelectorAll(".seg button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  $("#view").href = "/?lang=" + lang;
  renderFields();
}

async function save() {
  const dirty = LANGS.filter((l) => isDirty(l));
  if (!dirty.length) return;
  try {
    for (const l of dirty) {
      await api("POST", "/api/save", { lang:l, data: state.data[l] });
      state.saved[l] = clone(state.data[l]);
    }
    renderFields();
    refresh("已保存 " + dirty.map((l) => LANG_NAME[l]).join("、") + "，index.html 已同步（旧版在 content/*.json.bak），刷新页面即见");
  } catch (e) { refresh("保存失败：" + e.message); }
}

async function restore() {
  const l = state.lang;
  if (isDirty(l) && !confirm("当前" + LANG_NAME[l] + "有未保存的改动，撤回会丢掉它们。继续？")) return;
  if (!confirm("把 " + l + ".json 换回上次保存前的版本？（再按一次可换回来）")) return;
  try {
    const j = await api("POST", "/api/restore", { lang:l });
    state.saved[l] = clone(j.data); state.data[l] = clone(j.data);
    renderFields();
    refresh("已撤回 " + LANG_NAME[l] + " 的上次保存");
  } catch (e) { refresh("撤回失败：" + e.message); }
}

document.querySelectorAll(".seg button").forEach((b) => b.onclick = () => setLang(b.dataset.lang));
$("#save").onclick = save;
$("#restore").onclick = restore;
addEventListener("keydown", (e) => { if ((e.metaKey || e.ctrlKey) && e.key === "s") { e.preventDefault(); save(); } });
addEventListener("beforeunload", (e) => { if (LANGS.some((l) => isDirty(l))) { e.preventDefault(); e.returnValue = ""; } });

api("GET", "/api/content").then((j) => {
  LANGS.forEach((l) => { state.saved[l] = clone(j[l]); state.data[l] = clone(j[l]); });
  renderBlocks(); setLang("zh"); refresh();
}).catch((e) => refresh("载入失败：" + e.message));
</script>
</body>
</html>
"""


def main():
    for lang in LANGS:
        if not content_path(lang).is_file():
            sys.exit("missing %s" % content_path(lang))
    if shape(read_json(content_path("zh"))) != shape(read_json(content_path("en"))):
        sys.exit("content/zh.json and content/en.json have different fields; fix that first")
    if sync_html():
        print("index.html 已按 content/*.json 更新")
    if "--sync" in sys.argv[1:]:
        return
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    print("编辑器  http://127.0.0.1:%d/edit" % port)
    print("页面    http://127.0.0.1:%d/" % port)
    print("Ctrl+C 退出", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
