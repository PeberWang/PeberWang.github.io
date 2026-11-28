# peberwang-homepage

王铭培的个人主页。纯静态、无构建步骤，整个目录可直接作为 GitHub Pages 用户站 `PeberWang.github.io` 的根目录。

**状态：仅本地。** 尚未创建远端仓库、未 push、未开 Pages。发布需 OpenClaw 与铭培确认后再做。

## 目录结构

```
peberwang-homepage/
├── index.html          # 页面骨架 + edit.py 生成的文案副本（双击即可打开）
├── content/
│   ├── en.json         # 英文文案
│   └── zh.json         # 中文文案（键与 en.json 完全一致）
├── assets/
│   ├── style.css       # 样式（系统字体，无外部资源）
│   ├── main.js         # 读 JSON 填进骨架；语言开关；目录高亮
│   └── img/portrait.jpg
├── edit.py             # 本地文案编辑器（只在本机用，不必发布）
├── .nojekyll           # 告诉 GitHub Pages 跳过 Jekyll，原样发布
├── .gitignore          # 排除 .bak 与内部清单
├── docs/preview/       # 本地预览截图
├── README.md
└── OPENCLAW_HANDOFF.md # 内部清单，不进公开仓库
```

## 文案与双语

所有看得见的文字都以 `content/en.json` 和 `content/zh.json` 为准，两份的键一模一样。`index.html` 是骨架，每个放文字的地方用 `data-k="hero.tagline"` 这样的路径指向 JSON 里的字段。

`index.html` 里另有两份由 `edit.py` 自动生成的副本，**不要手改**：

- 骨架里已经填好英文文案：关掉 JS 也能看到完整的英文页
- 页尾两个 `<script type="application/json" id="content-en/zh">` 块是两份 JSON 的完整拷贝：`main.js` 先用它渲染，所以双击 `index.html`（`file://`）也能正常显示中英文、切换语言
- 经 http 打开时，`main.js` 还会 `fetch` 外部的 `content/*.json`；内容和副本不同就以外部文件为准，重新渲染。fetch 失败就继续用副本

手改了 JSON（没走编辑器）之后，跑一次 `python3 edit.py --sync` 把 `index.html` 同步过去；直接启动 `python3 edit.py` 也会先同步一次。

- 默认英文；右上角按钮切换，切换时不再请求网络
- 选择存在 `localStorage`，刷新后保留；`?lang=zh` / `?lang=en` 可以直接指定语言
- 卡片中文名、CV「待补」、Writing 标签这几处标了 `data-optional`，在编辑器里清空就不显示
- 首屏 Email 按钮和 Contact 里的邮箱共用 `contact.email`，改一处两处都变
- 链接地址（GitHub、将来的 CV）、图标、版式不算文案，仍在 `index.html` 里

## 改文案：本地编辑器

```bash
cd ~/Desktop/Code工作区/peberwang-homepage
python3 edit.py
```

终端会打印两个地址（端口每次随机）：

```
编辑器  http://127.0.0.1:<端口>/edit
页面    http://127.0.0.1:<端口>/
```

- 左栏选区块（首屏、简介、研究、项目……），右栏改字段；顶部切中文 / English，每个字段下面灰字是另一种语言的对照
- 改过的字段边框变橙色，左栏对应区块后面有个圆点；「保存」或 ⌘S 把两种语言里改过的都写回 JSON，并同步更新 `index.html` 里的副本
- 保存后去页面刷新即见（编辑器右上角「打开页面」）
- 只接受改文字：键名、条目数和另一种语言对不上时拒绝保存。要加卡片、加研究条目，需要同时改 `index.html` 骨架和两份 JSON
- 只绑定 127.0.0.1；接口要求编辑器页里的随机口令，并校验 Host 头，别的网页调用不了。只对外提供 `index.html`、`assets/` 和两份 JSON
- 只用 Python 标准库，系统自带的 python3（3.9）就能跑。Ctrl+C 退出

### 撤销

每次保存前，旧文件会复制成 `content/zh.json.bak` / `content/en.json.bak`（只留一份，下次保存会覆盖）。

- 编辑器里按「撤回上次保存」，当前语言的文件和 `.bak` 互换（`index.html` 跟着同步），再按一次就换回来
- 或者手动：`cp content/zh.json.bak content/zh.json && python3 edit.py --sync`
- 还没保存的改动，刷新编辑器页面就丢掉了

## 本地预览（不编辑时）

直接双击 `index.html` 就行。也可以起本地服务：

```bash
cd ~/Desktop/Code工作区/peberwang-homepage
python3 -m http.server 8765 --bind 127.0.0.1
# 打开 http://127.0.0.1:8765/
```

`docs/preview/` 下的截图（Playwright/Chromium headless）：`v3/` 是当前版式（顶部目录），`v2/` 是左侧轨道版，根目录下是 v1。`v3/editor.png` 是编辑器。

## 发布到 PeberWang.github.io（确认后再做）

```bash
cd ~/Desktop/Code工作区/peberwang-homepage
git init -b main
git add index.html content/en.json content/zh.json assets .nojekyll .gitignore README.md   # docs/preview 是否公开，发布前再定
git status          # 确认没有 .bak、OPENCLAW_HANDOFF.md
git commit -m "Personal homepage"
gh repo create PeberWang/PeberWang.github.io --public --source=. --push
```

然后在仓库 Settings → Pages 里确认 Source 为 `Deploy from a branch`、分支 `main`、目录 `/ (root)`。几分钟后可访问 https://peberwang.github.io 。

注意：

- 用户站仓库名必须是 `PeberWang.github.io`，且需要 public（免费账户的 Pages 要求公开仓库）。这与工作区「新仓库默认 private」的规则冲突，属于例外，需铭培明确同意
- 发布后改文案：本地用编辑器改，再 commit、push

## 还需要铭培补的内容

1. **CV 链接**：首屏 CV 按钮现在是虚线占位（`index.html` 里有 `TODO(Mingpei)` 注释）。拿到 PDF 后放到 `cv/`，在 `index.html` 里给按钮加 `href`、去掉 `is-placeholder`，并在编辑器里清空「CV 按钮小字」
2. **项目链接**：Projects 四张卡片都没有链接
3. **「现在」那一行**：照片下的那句是代拟的，待确认
4. **Writing 第一篇**：标题、日期、链接
5. 其余措辞判断见 `OPENCLAW_HANDOFF.md`、`CHANGES-content.md`
