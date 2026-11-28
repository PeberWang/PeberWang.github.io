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
├── writing/          # 文章页（静态 HTML）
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
- 项目卡片可以带 `link`（GitHub 仓库地址）：有就把项目名做成新窗口打开的链接，没有就是纯文本。卡片按 `projects.cards` 数组顺序显示，`index.html` 里有几个卡片槽就显示几张，加卡片要同时加槽
- Writing 条目有 `title`、`date`、`url`、`note`：`url` 是站内文章页（如 `writing/companionship.html`），有就把标题做成同窗口打开的链接，没有就是灰色纯文本。文章页本身是 `writing/` 下的静态 HTML，不走 JSON
- 其他链接地址（首屏 GitHub、将来的 CV）、图标、版式不算文案，仍在 `index.html` 里

## 改文案：本地编辑器

```bash
cd ~/Desktop/Code工作区/peberwang-homepage
python3 edit.py
```

终端会打印三个地址（端口每次随机）：

```
就地编辑    http://127.0.0.1:<端口>/?edit=1   ← 点页面上的字直接改
表单编辑器  http://127.0.0.1:<端口>/edit      （批量改、改结构用）
页面        http://127.0.0.1:<端口>/
```

### 就地编辑（默认入口）

打开第一个地址，页面就是读者看到的样子，顶上多一条浅黄色提示条：「编辑模式 · 点文字直接改 · 回车换行 · ⌘S 或点别处保存 · Esc 退出」，后面写着当前语言和正在改的文件。

- **怎么开**：打开 `/?edit=1`（可加 `&lang=zh` 指定语言）；或在表单编辑器右上角点「就地编辑」；或在 edit.py 打开的普通页面右下角点「就地编辑」
- **怎么改**：鼠标悬停时可改的文字出现淡淡的虚线框，点进去直接打字。每段文字都是 JSON 里的一个字段，页面上的 `data-k="about.paragraphs.0"` 就是它在 JSON 里的键路径
- **怎么保存**：点到别处（失焦）、⌘S 或 ⌘回车，就把这一个字段写回 JSON，同时同步 `index.html`，页面不刷新。提示条显示「已保存 中文 · about.now（旧版在 content/zh.json.bak）」。同一字段在页面上出现两次的（名字、目录项、邮箱），另一处跟着变
- **中英文**：提示条上「切到 English」或右上角语言按钮切换，之后改的就是 `content/en.json`。切换前会先等之前的保存完成
- **保存失败**：那段文字标红、改动留在页面上，提示条用红字写原因（比如 edit.py 被关了、文件在表单编辑器里被改过）。修好后按 ⌘S 重试；有没保存成功的改动时，Esc、切语言、撤回都会拦住，关页面会弹确认
- **退出**：Esc 或提示条上的「退出」
- 可以改的是页面上看得见的字。页面标题、搜索描述、图片替代文字、悬停提示、语言按钮上的字、卡片链接这些看不见或点了有别的作用的，去表单编辑器改
- 留空才隐藏的字段（卡片中文名、CV「待补」）在编辑模式里会显示成灰色「（空）」，点进去就能填
- 换行所见即所得：回车就是在这段里换一行（存成 JSON 里的 `\n`），不会新起一段或新的编辑框；不需要任何语法（不用空行、不用行尾两个空格）。保存时只去掉每行首尾的空格和开头结尾的空行。粘贴进来的内容只保留纯文字，换行照留
- 编辑脚本只在 edit.py 提供页面时才加进去，`index.html` 和 `assets/` 里没有，发布出去的站上 `?edit=1` 没有任何作用

### 撤销就地编辑

就地编辑每保存一个字段就备份一次，所以 `.bak` 是**最近一次保存那个字段之前**的整份文件。

- 提示条上「撤回上次保存」：当前语言的 JSON 和 `.bak` 互换，页面立刻换回去；再按一次换回来
- 想退回好几步：`git diff content/` 看改了什么，`git checkout content/zh.json && python3 edit.py --sync` 回到上次提交的版本

截图：`docs/preview/v4/inplace-1-hover.png`（悬停）、`inplace-2-editing.png`（编辑中，未保存是橙底）、`inplace-3-saved.png`（保存后）、`inplace-4-error.png`（保存失败）。

### 表单编辑器（批量改）

- 左栏选区块（首屏、简介、研究、项目……），右栏改字段；顶部切中文 / English，每个字段下面灰字是另一种语言的对照
- 改过的字段边框变橙色，左栏对应区块后面有个圆点；「保存」或 ⌘S 把两种语言里改过的都写回 JSON，并同步更新 `index.html` 里的副本
- 保存后去页面刷新即见（编辑器右上角「打开页面」）
- 编辑器打开以后文件又被改过（比如同时开着就地编辑），保存会被拒绝，免得用旧版本盖掉新改动；先把要的改动复制出来，再刷新编辑器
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
2. **项目链接**：Tact、Docket、DayPlan 已链到公开仓库；Triad 没有仓库，Cortex 的仓库（cortex，原名 context-kernel）是私有的，读者点进去会 404，都先不加
3. **「现在」那一行**：照片下的那句是代拟的，待确认
4. **Writing**：第一篇已上，中文 `writing/companionship.html`（见 `CHANGES-writing.md`），英文 `writing/companionship-en.html`（见 `CHANGES-writing-en.md`）；日期待确认
5. 其余措辞判断见 `OPENCLAW_HANDOFF.md`、`CHANGES-content.md`
