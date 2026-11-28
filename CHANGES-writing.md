# Writing 第一篇：推文放上网站（2026-11-27）

原文：`~/Desktop/Claw工作区/lightweight/wechat-writing/agent-productization/陪伴并不是PersonalAI的本质.md`。没有做机器翻译，也没有改原文。没有建远端仓库，没有 push，也没有 commit。

## 改动

1. **文章页 `writing/companionship.html`**：沿用首页的样式表和顶栏。白底，单栏，正文两端对齐，中文行高 1.9。顶栏左边是「王铭培」（回首页），旁边是「← 写作」（回 `index.html#writing`），文末还有一条「← 返回写作」。页面只有中文，所以不放语言按钮，也不加载 `main.js`。
2. **正文一字不改**：原文只有一级标题和 16 个段落，没有小标题，也没有引用。标题放进 `<h1>`，每段放进一个 `<p>`，只把 HTML 特殊字符转义。我用脚本把页面里的 16 段取出来，和原文逐字节对比，结果一致。原文里的空格（例如「九月初， Muse」）、中英文之间是否加空格，都保持原样。转换脚本支持 `##` 小标题和 `>` 引用，这篇没有用到。脚本放在会话 scratchpad 里，没有进项目。
3. **Writing 列表**：每一条现在有四个字段：`title`、`date`、`url`、`note`，中英文两份 JSON 的键保持一致。
   - 中文：标题「陪伴「并不是」Personal AI 的本质」，点击后在当前窗口打开 `writing/companionship.html`。日期是 2026-11-11，没有标签
   - 英文：标题 *Companionship Is Not the Essence of Personal AI*，标签是 "English translation in progress"。没有链接，标题显示为灰色纯文本，也没有日期
4. **站内链接 `data-href`**：`main.js` 和 `edit.py` 新增了这个属性。用法和项目卡片的 `data-link` 一样，区别是在当前窗口打开，不开新窗口。值为空时 `<a>` 没有 href，显示为纯文本。原来写在 `<li>` 上的 `is-placeholder` 去掉了，标题是否置灰改由「有没有 href」决定。
5. **edit.py**：本地服务现在也提供 `writing/` 下的文件，`/index.html` 和 `/` 返回同一页，所以在编辑器里打开的页面也能进入文章再返回。表单编辑器给 `date` 和 `url` 两个字段加了中文名。`edit.py`、笔记、备份仍然返回 404，这一点已实测。

## 验收

截图在 `docs/preview/v5/`，用本机 Playwright Chromium headless shell 1223 截取，已关闭平滑滚动：

| 文件 | 内容 |
|------|------|
| `article-desktop-1440.png` / `article-mobile-390.png` | 文章页首屏 |
| `article-*-full.png` | 文章页整页 |
| `list-desktop-1440-{zh,en}.png` / `list-mobile-390-{zh,en}.png` | 列表页 Writing 区 |

脚本检查结果（桌面和手机都通过）：

- 中文列表的标题 href 是 `writing/companionship.html`，日期是 2026-11-11，标签隐藏
- 英文列表的标题没有 href，日期隐藏，标签是 "English translation in progress"
- 从中文列表点进文章页，页面有 `h1` 和 16 段正文，没有横向溢出
- 点顶栏「← 写作」能回到 `index.html#writing`，语言仍然是中文
- 没有任何外部请求
- `python3 edit.py --sync` 运行正常，`index.html` 里的副本已经同步

## 请铭培确认

- **日期**：2026-11-11 取的是原文 md 文件的创建时间，不一定是推文的发布日期。如果不对，在编辑器里改 `writing.items.0.date`，文章页 `<time>` 里的日期要手动改
- **英文译名**：*Companionship Is Not the Essence of Personal AI* 是我拟的。原标题里「并不是」加了引号表示强调，英文版没有保留这层强调。如果想保留，可以写成 *Companionship Is* Not *the Essence…*，或者给 Not 加引号
- 文章页是静态 HTML，不归 JSON/编辑器管。以后要改正文，直接改 `writing/companionship.html`，或者用原文重新生成
