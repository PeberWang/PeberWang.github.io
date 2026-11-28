#!/usr/bin/env python3
"""Local editor for the homepage text in content/zh.json and content/en.json.

    python3 edit.py          start the editor
    python3 edit.py --sync   only rewrite index.html from the JSON files, then exit

Serves on 127.0.0.1 at a random port and prints the addresses: the page in place-edit mode
(/?edit=1, click any text on the page and type), the form editor (/edit, every field in a
list, for many changes at once) and the plain page (/). Saving writes the JSON back, keeps the previous version as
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
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
LANGS = ("zh", "en")
# EDIT_TOKEN lets a restart keep the token, so pages already open can still save.
TOKEN = os.environ.get("EDIT_TOKEN") or secrets.token_urlsafe(18)
# Only these parts of the folder are served as the page; notes, backups and this script are not.
STATIC_DIRS = ("assets", "writing")
# Saves read, change and write whole files; one at a time.
WRITE_LOCK = threading.Lock()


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
MARKED_TAG = re.compile(r'<\w+\b[^>]*\sdata-(?:k|ka|mailto|link|href|optional|other-lang)\b[^>]*>')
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
    if get_attr(tag, "data-link"):
        # Optional field: a card without a link keeps an <a> with no href, i.e. plain text.
        try:
            url = lookup(data, get_attr(tag, "data-link"))
        except (KeyError, IndexError):
            url = ""
        tag = re.sub(r'\s(?:href|target|rel)="[^"]*"', "", tag)
        if url:
            tag = tag[:-1] + ' href="%s" target="_blank" rel="noopener noreferrer">' % html.escape(url, quote=True)
    if get_attr(tag, "data-href"):
        # The same for a page on this site (a Writing title), opened in the same window.
        try:
            url = lookup(data, get_attr(tag, "data-href"))
        except (KeyError, IndexError):
            url = ""
        tag = re.sub(r'\shref="[^"]*"', "", tag)
        if url:
            tag = tag[:-1] + ' href="%s">' % html.escape(url, quote=True)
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


def set_field(lang, path, value, old, force=False):
    """Change one text field, as the in-place editor does. old is the text the page showed;
    if the file has changed since (say, in the form editor), refuse rather than overwrite."""
    if not isinstance(value, str) or not isinstance(path, str):
        raise ValueError("path and value must be text")
    data = read_json(content_path(lang))
    keys = path.split(".")
    try:
        parent = lookup(data, ".".join(keys[:-1])) if len(keys) > 1 else data
        last = int(keys[-1]) if isinstance(parent, list) else keys[-1]
        current = parent[last]
    except (KeyError, IndexError, ValueError, TypeError):
        raise ValueError("no field %s in %s.json" % (path, lang))
    if not isinstance(current, str):
        raise ValueError("%s is not a text field" % path)
    if current == value:
        return None  # already stored (a retry that got through before, or no change)
    if current != old and not force:
        raise Conflict(path, current)
    parent[last] = value
    return write_json(lang, data)


class Conflict(ValueError):
    """The field changed in the file after the page loaded it. The page gets the file's text
    back and may save again on purpose (force), which overwrites it; the old file stays in .bak."""
    def __init__(self, path, current):
        ValueError.__init__(self, "%s 在文件里已被改成「%s」" % (path, current))
        self.current = current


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
        if path == "/__edit/inplace.js":
            return self.send(200, INPLACE_JS, "application/javascript; charset=utf-8")
        return self.static(path)

    def static(self, path):
        if path in ("/", "/index.html"):
            # The page as published, plus the in-place editor (it stays off until ?edit=1).
            page = HTML_PATH.read_text(encoding="utf-8")
            hook = ('<script>window.HOMEPAGE_EDIT = {token: "%s"};</script>\n'
                    '<script src="/__edit/inplace.js"></script>\n</body>' % TOKEN)
            return self.send(200, page.replace("</body>", hook, 1), "text/html; charset=utf-8")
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
            with WRITE_LOCK:
                if path == "/api/save":
                    data = req.get("data")
                    if shape(data) != shape(read_json(content_path(other(lang)))):
                        raise ValueError("fields differ from %s.json; keys and list lengths must match" % other(lang))
                    # base: the version the form editor loaded. Refuse if the file moved on since.
                    if "base" in req and req["base"] != read_json(content_path(lang)):
                        raise ValueError("%s.json 在编辑器打开后被改过（多半是就地编辑），先复制好你的改动，再刷新编辑器" % lang)
                    bak = write_json(lang, data)
                    return self.send(200, {"ok": True, "backup": str(bak.relative_to(ROOT))})
                if path == "/api/set":
                    try:
                        bak = set_field(lang, req.get("path"), req.get("value"), req.get("old"), bool(req.get("force")))
                    except Conflict as e:
                        return self.send(409, {"error": str(e), "conflict": True, "current": e.current})
                    # Read the field back from the file, so the page shows what was stored.
                    stored = lookup(read_json(content_path(lang)), req["path"])
                    return self.send(200, {"ok": True, "backup": bak and str(bak.relative_to(ROOT)), "value": stored})
                if path == "/api/restore":
                    restore_json(lang)
                    return self.send(200, {"ok": True, "data": read_json(content_path(lang))})
            return self.send(404, {"error": "not found"})
        except (ValueError, json.JSONDecodeError) as e:
            return self.send(400, {"error": str(e)})
        except OSError as e:
            return self.send(500, {"error": "写文件失败：%s" % e})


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
  <a class="btn" id="inplace" href="/?edit=1&amp;lang=zh" title="在页面上点文字直接改">就地编辑</a>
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
  cv_pending_tooltip:"CV 按钮悬停提示", portrait_alt:"照片替代文字", now:"照片下的「现在」", welcome:"简介末尾的欢迎语（留空则是一行空白）",
  paragraphs:"正文段落", items:"条目", question:"问题", method:"方法",
  subtitle:"副标题", intro:"开头一段", cards:"卡片", local_name:"名字旁的中文名（留空则不显示）",
  status:"小标题（类别 · 状态）", link:"仓库链接（名字点过去的地址）", summary:"定位", detail:"在做什么", note:"标签（留空则不显示）",
  date:"日期（留空则不显示）", venue:"发布处（留空则不显示）", url:"文章页地址（如 writing/xxx.html；留空则标题不可点）",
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
  $("#inplace").href = "/?edit=1&lang=" + lang;
  renderFields();
}

async function save() {
  const dirty = LANGS.filter((l) => isDirty(l));
  if (!dirty.length) return;
  try {
    for (const l of dirty) {
      await api("POST", "/api/save", { lang:l, data: state.data[l], base: state.saved[l] });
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


# Added to the page only when edit.py serves it (see Handler.static), never published.
# Every slot the page fills from the JSON already names its field: data-k="about.paragraphs.0".
# In edit mode those become editable; leaving a field (or ⌘S) saves that one field.
INPLACE_JS = r"""(function () {
  var cfg = window.HOMEPAGE_EDIT, hp = window.homepage;
  if (!cfg || !hp) { return; }
  var root = document.documentElement;
  var NAME = { zh: "中文", en: "English" };
  var BAR = 28;
  var on = false;
  var pending = {};            // "lang|path" -> {lang, path, value, old, el}, not yet written
  var queue = Promise.resolve();
  var bar, msg, langLabel, fab;

  var css = document.createElement("style");
  css.textContent = [
    "html.cms-on body { padding-top: " + BAR + "px; }",
    "html.cms-on .topbar { top: " + BAR + "px; }",
    ".cms-bar { position: fixed; top: 0; left: 0; right: 0; height: " + BAR + "px; z-index: 1000; display: flex;",
    "  align-items: center; gap: .9rem; padding: 0 .9rem; background: #fbf7ec; border-bottom: 1px solid #e3d8bd;",
    "  color: #5c4b22; font: 12px/1 -apple-system, BlinkMacSystemFont, 'PingFang SC', sans-serif; white-space: nowrap; }",
    ".cms-bar b { font-weight: 600; }",
    ".cms-bar .cms-msg { margin-left: auto; overflow: hidden; text-overflow: ellipsis; color: #7a6a44; }",
    ".cms-bar .cms-msg.is-dirty { color: #9a5b00; }",
    ".cms-bar .cms-msg.is-ok { color: #2e6b34; }",
    ".cms-bar .cms-msg.is-error { color: #b3261e; font-weight: 600; }",
    ".cms-bar button, .cms-bar a, .cms-fab { font: inherit; color: inherit; background: none; border: 1px solid #d8cba8;",
    "  border-radius: 3px; padding: 3px 7px; cursor: pointer; text-decoration: none; }",
    ".cms-bar button:hover, .cms-bar a:hover { border-color: #5c4b22; }",
    ".cms-fab { position: fixed; right: 14px; bottom: 14px; z-index: 1000; background: #fbf7ec; color: #5c4b22;",
    "  font: 12px/1.4 -apple-system, BlinkMacSystemFont, 'PingFang SC', sans-serif; padding: 5px 10px; }",
    "html.cms-on .cms-fab { display: none; }",
    "html.cms-on [data-cms] { white-space: pre-wrap; cursor: text; border-radius: 2px; transition: outline-color .12s; outline: 1px dashed transparent; outline-offset: 2px; }",
    "html.cms-on [data-cms]:hover { outline-color: rgba(31, 78, 121, .45); }",
    "html.cms-on [data-cms]:focus { outline: 2px solid #1f4e79; background: rgba(31, 78, 121, .05); }",
    "html.cms-on [data-cms].cms-dirty { background: rgba(214, 140, 0, .13); }",
    "html.cms-on [data-cms].cms-error { outline: 2px solid #b3261e; background: rgba(179, 38, 30, .07); }",
    // Empty optional fields are hidden on the page; in edit mode show them so they can be filled.
    "html.cms-on [data-cms][data-optional][hidden] { display: inline !important; }",
    // data-blank: a slot meant to read as empty space (about.welcome); it keeps its height instead.
    "html.cms-on [data-cms]:empty:not([data-blank])::before { content: '（空）'; color: #aaa; font-weight: 400; }",
    // ...but in edit mode an empty one still shows where it is: a faint dashed box, no text.
    // flow-root: Chrome otherwise adds a paragraph margin below an empty editable block.
    "html.cms-on [data-cms][data-blank] { display: flow-root; }",
    "html.cms-on [data-cms][data-blank]:empty { outline: 1px dashed rgba(31, 78, 121, .32); background: rgba(31, 78, 121, .035); }",
    "html.cms-on [data-cms][data-blank]:empty:hover { outline-color: rgba(31, 78, 121, .6); }"
  ].join("\n");
  document.head.appendChild(css);

  function get(obj, path) {
    return path.split(".").reduce(function (o, k) { return o == null ? undefined : o[k]; }, obj);
  }
  function put(obj, path, value) {
    var keys = path.split(".");
    var parent = keys.length > 1 ? get(obj, keys.slice(0, -1).join(".")) : obj;
    parent[keys[keys.length - 1]] = value;
  }
  function slots() {
    // Visible text only: not <title>, not the language button (clicking it switches language).
    return Array.prototype.filter.call(document.body.querySelectorAll("[data-k]"), function (el) {
      return !el.closest("#lang-toggle") && !el.closest(".cms-bar");
    });
  }
  // Line breaks are kept as "\n"; only the spaces at the ends of each line and blank lines at
  // the start or end are dropped.
  function clean(s) {
    return s.replace(/\r\n?/g, "\n").replace(/ /g, " ").split("\n")
      .map(function (line) { return line.replace(/^[ \t]+|[ \t]+$/g, ""); })
      .join("\n").replace(/^\n+|\n+$/g, "");
  }
  // The slot's text with breaks as "\n", whether the browser typed them as "\n", <br> or <div>.
  function textOf(el) {
    var out = "";
    (function walk(node) {
      Array.prototype.forEach.call(node.childNodes, function (n) {
        if (n.nodeType === 3) { out += n.data; return; }
        if (n.nodeName === "BR") { out += "\n"; return; }
        var block = /^(DIV|P|LI)$/.test(n.nodeName);
        if (block && out && out.slice(-1) !== "\n") { out += "\n"; }
        walk(n);
      });
    })(el);
    return clean(out);
  }
  function count() { return Object.keys(pending).length; }

  // Put plain text (line breaks as "\n") at the caret. A "\n" at the very end shows no new line,
  // so one more is added there; clean() drops it again on save.
  function insertPlain(el, text) {
    var sel = window.getSelection();
    if (!sel.rangeCount) { return; }
    var range = sel.getRangeAt(0);
    range.deleteContents();
    var tail = document.createRange();
    tail.selectNodeContents(el);
    tail.setStart(range.endContainer, range.endOffset);
    var pad = tail.toString() === "" && text.slice(-1) === "\n";
    var node = document.createTextNode(pad ? text + "\n" : text);
    range.insertNode(node);
    range.setStart(node, text.length);
    range.collapse(true);
    sel.removeAllRanges();
    sel.addRange(range);
    el.normalize();
    el.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function say(text, kind) {
    if (!msg) { return; }
    msg.textContent = text;
    msg.title = text;
    msg.className = "cms-msg" + (kind ? " is-" + kind : "");
  }
  function showLang() {
    if (!langLabel) { return; }
    var l = hp.lang();
    langLabel.textContent = "当前语言：" + NAME[l] + "（改的是 content/" + l + ".json）";
    switchBtn.textContent = "切到 " + NAME[l === "zh" ? "en" : "zh"];
  }

  var switchBtn;
  function buildBar() {
    bar = document.createElement("div");
    bar.className = "cms-bar";
    bar.setAttribute("role", "status");
    var hint = document.createElement("span");
    hint.innerHTML = "<b>编辑模式</b> · 点文字直接改 · 回车换行 · ⌘S 或点别处保存 · Esc 退出";
    langLabel = document.createElement("span");
    switchBtn = document.createElement("button");
    switchBtn.type = "button";
    switchBtn.onclick = function () { document.getElementById("lang-toggle").click(); };
    msg = document.createElement("span");
    var undo = document.createElement("button");
    undo.type = "button";
    undo.textContent = "撤回上次保存";
    undo.title = "把当前语言的 JSON 和 .bak 互换；再按一次换回来";
    undo.onclick = restore;
    var save = document.createElement("button");
    save.type = "button";
    save.textContent = "保存";
    save.title = "把页面上没保存的改动全部写回（⌘S）";
    // Clicking it has already taken focus off the field, which queued that field; flush the rest.
    save.onclick = function () { flush(); };
    var form = document.createElement("a");
    form.href = "/edit";
    form.textContent = "表单编辑器";
    form.title = "一栏一栏改，适合批量改";
    var quit = document.createElement("button");
    quit.type = "button";
    quit.textContent = "退出";
    quit.onclick = exit;
    [hint, langLabel, switchBtn, msg, save, undo, form, quit].forEach(function (n) { bar.appendChild(n); });
    document.body.appendChild(bar);
  }

  function enter() {
    if (on) { return; }
    on = true;
    if (!bar) { buildBar(); }
    bar.hidden = false;
    root.classList.add("cms-on");
    slots().forEach(function (el) {
      el.setAttribute("data-cms", el.getAttribute("data-k"));
      try { el.contentEditable = "plaintext-only"; } catch (e) { el.contentEditable = "true"; }
      el.spellcheck = false;
      if (el.hasAttribute("data-blank")) { el.title = el.getAttribute("data-k") + " · 点这里写，留空就是一行空白"; }
    });
    showLang();
    say("悬停看可改的字，点进去改");
    setQuery(true);
  }

  function exit() {
    if (!on) { return; }
    var a = document.activeElement;
    if (a && a.hasAttribute("data-cms")) { a.blur(); }
    queue.then(function () {
      if (count()) { say("还有 " + count() + " 处没保存成功，先处理（⌘S 重试）再退出", "error"); return; }
      on = false;
      root.classList.remove("cms-on");
      bar.hidden = true;
      slots().forEach(function (el) {
        el.removeAttribute("contenteditable");
        el.removeAttribute("data-cms");
        if (el.hasAttribute("data-blank")) { el.removeAttribute("title"); }
        el.classList.remove("cms-dirty", "cms-error");
      });
      hp.render();
      setQuery(false);
    });
  }

  function setQuery(edit) {
    try {
      var u = new URL(location.href);
      if (edit) { u.searchParams.set("edit", "1"); } else { u.searchParams.delete("edit"); }
      u.searchParams.set("lang", hp.lang());
      history.replaceState(null, "", u);
    } catch (e) {}
  }

  // Remember which language and field a slot belongs to when it is entered: switching language
  // re-renders the slots, and a save must still go to the file the text was typed for.
  function begin(el) {
    var lang = hp.lang(), path = el.getAttribute("data-cms");
    el._cms = { lang: lang, path: path };
  }

  function commit(el, focused) {
    var c = el._cms;
    if (!c) { return queue; }
    var value = textOf(el);
    var key = c.lang + "|" + c.path;
    var saved = get(hp.get(c.lang), c.path);
    if (!focused && el.textContent !== value) { el.textContent = value; }
    if (value === saved && !pending[key]) { el.classList.remove("cms-dirty", "cms-error"); return queue; }
    if (value === saved) { delete pending[key]; el.classList.remove("cms-dirty", "cms-error"); say("没有改动"); return queue; }
    pending[key] = { lang: c.lang, path: c.path, value: value, old: saved, el: el };
    el.classList.add("cms-dirty");
    return flush();
  }

  function post(url, body) {
    return fetch(url, {
      method: "POST",
      headers: { "X-Edit-Token": cfg.token, "Content-Type": "application/json" },
      body: JSON.stringify(body)
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) {
        if (!r.ok) {
          var err = new Error(j.error || ("HTTP " + r.status));
          err.status = r.status;
          err.conflict = !!j.conflict;
          err.current = j.current;
          throw err;
        }
        return j;
      });
    }, function () { throw new Error("连不上 edit.py（终端里的编辑服务是不是关了？）"); });
  }

  // Write pending fields one by one. A failure stops the run, keeps the text on the page and in
  // `pending`, and says so in the bar; ⌘S tries again.
  function flush() {
    queue = queue.then(function () {
      var keys = Object.keys(pending);
      if (!keys.length) { return; }
      say("保存中…", "dirty");
      return keys.reduce(function (p, key) {
        return p.then(function () {
          var item = pending[key];
          if (!item) { return; }
          return post("/api/set", { lang: item.lang, path: item.path, value: item.value, old: item.old, force: !!item.force })
            .then(function (j) {
              // Show what the file now holds, not what was typed.
              var stored = typeof j.value === "string" ? j.value : item.value;
              put(hp.get(item.lang), item.path, stored);
              if (pending[key] === item) { delete pending[key]; }
              item.el.classList.remove("cms-dirty", "cms-error");
              if (item.el !== document.activeElement && item.lang === hp.lang()) { item.el.textContent = stored; }
              item.value = stored;
              mirror(item);
              say("已保存 " + NAME[item.lang] + " · " + item.path + (j.backup ? "（旧版在 " + j.backup + "）" : "（文件里本来就是这样）"), "ok");
            }, function (e) {
              // The file's text for this field changed since the page loaded it. Keep what is on
              // screen; the next save (button or ⌘S) writes it over the file on purpose.
              if (e.conflict) { item.old = e.current; item.force = true; }
              throw e;
            });
        });
      }, Promise.resolve());
    }).catch(function (e) {
      Object.keys(pending).forEach(function (k) { pending[k].el.classList.add("cms-error"); });
      if (e.conflict) {
        // Keep the bar short enough to show the way out; the full text is in the tooltip.
        say("没保存：别处改过这段。点「保存」用你的版本覆盖（旧版留 .bak）", "error");
        msg.title = e.message;
      } else if (e.status === 400 && /no field/.test(e.message)) {
        say("没保存：" + e.message + "，页面结构已经变了。先把你改的字复制出来，再刷新页面重改", "error");
      } else {
        say("保存失败：" + e.message + "。改动还在页面上，先别刷新，点「保存」或 ⌘S 重试", "error");
      }
    });
    return queue;
  }

  // Other slots showing the same field (the name appears in the bar and the heading, the email
  // in two places) follow at once.
  function mirror(item) {
    if (item.lang !== hp.lang()) { return; }
    Array.prototype.forEach.call(document.querySelectorAll('[data-k="' + item.path + '"]'), function (el) {
      if (el !== item.el && el !== document.activeElement) { el.textContent = item.value; }
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-mailto="' + item.path + '"]'), function (el) {
      el.setAttribute("href", "mailto:" + item.value);
    });
    if (item.path === "meta.title") { document.title = item.value; }
  }

  function restore() {
    var lang = hp.lang();
    var a = document.activeElement;
    if (a && a.hasAttribute("data-cms")) { a.blur(); }
    queue.then(function () {
      if (count()) { say("有没保存成功的改动，先 ⌘S 重试或刷新放弃，再撤回", "error"); return; }
      if (!confirm("把 content/" + lang + ".json 换回上次保存前的版本？（再按一次可换回来）")) { return; }
      return post("/api/restore", { lang: lang }).then(function (j) {
        hp.set(lang, j.data);
        say("已撤回 " + NAME[lang] + " 的上次保存", "ok");
      });
    }).catch(function (e) { say("撤回失败：" + e.message, "error"); });
  }

  document.addEventListener("focusin", function (e) {
    if (on && e.target.hasAttribute && e.target.hasAttribute("data-cms")) { begin(e.target); }
  });
  document.addEventListener("focusout", function (e) {
    if (on && e.target._cms) { commit(e.target, false); }
  });
  document.addEventListener("input", function (e) {
    if (!on || !e.target._cms) { return; }
    e.target.classList.add("cms-dirty");
    say("未保存 · 点别处或 ⌘S 保存", "dirty");
  });
  document.addEventListener("paste", function (e) {
    var slot = on && e.target.closest && e.target.closest("[data-cms]");
    if (!slot) { return; }
    e.preventDefault();
    insertPlain(slot, clean((e.clipboardData || window.clipboardData).getData("text/plain") || ""));
  });
  document.addEventListener("keydown", function (e) {
    // Keys pressed while a Chinese input method is composing (Enter picks the candidate) are its own.
    if (!on || e.isComposing || e.keyCode === 229) { return; }
    var a = document.activeElement;
    var inSlot = a && a.hasAttribute && a.hasAttribute("data-cms");
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      if (inSlot) { commit(a, true); } else { flush(); }
    } else if (e.key === "Escape") {
      e.preventDefault();
      exit();
    } else if (e.key === "Enter" && inSlot && !e.isComposing) {
      e.preventDefault();
      if (e.metaKey || e.ctrlKey) { a.blur(); return; }
      // A line break inside the same field, never a new paragraph or a new slot.
      insertPlain(a, "\n");
    }
  });
  // Links on the page would navigate away mid-edit.
  document.addEventListener("click", function (e) {
    if (on && e.target.closest && e.target.closest("a") && !e.target.closest(".cms-bar")) { e.preventDefault(); }
  }, true);
  // Switching language re-renders every slot: wait until earlier saves are through.
  var toggle = document.getElementById("lang-toggle");
  var letThrough = false;
  toggle.addEventListener("click", function (e) {
    if (!on || letThrough) { return; }
    e.stopImmediatePropagation();
    queue.then(function () {
      if (count()) { say("有没保存成功的改动，先 ⌘S 重试，再切换语言", "error"); return; }
      letThrough = true;
      toggle.click();
      letThrough = false;
      showLang();
      setQuery(true);
      say("已切到 " + NAME[hp.lang()] + "，现在改的是 content/" + hp.lang() + ".json");
    });
  }, true);
  window.addEventListener("beforeunload", function (e) {
    var a = document.activeElement;
    var typing = a && a._cms && textOf(a) !== get(hp.get(a._cms.lang), a._cms.path);
    if (on && (count() || typing)) { e.preventDefault(); e.returnValue = ""; }
  });

  fab = document.createElement("button");
  fab.type = "button";
  fab.className = "cms-fab";
  fab.textContent = "就地编辑";
  fab.onclick = enter;
  document.body.appendChild(fab);

  if (new URLSearchParams(location.search).get("edit") === "1") { enter(); }
})();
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
    server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("EDIT_PORT", "0"))), Handler)
    port = server.server_address[1]
    print("就地编辑    http://127.0.0.1:%d/?edit=1   ← 点页面上的字直接改" % port)
    print("表单编辑器  http://127.0.0.1:%d/edit      （批量改、改结构用）" % port)
    print("页面        http://127.0.0.1:%d/" % port)
    print("Ctrl+C 退出", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
