# 内容更新记录（2026-11-27，按 11-27 定稿与 CONTENT-POSITIONING.md）

只改内容。版式、左侧导航、语言开关逻辑都没动；新元素（肖像、Projects 副标题、Writing 列表）在 `style.css` 里各补了几条样式。没有内容外置，没有建远端仓库，没有 push。

## 改动

1. **目录五项**：About / Research / Projects / Writing / Contact（中文：简介 / 研究 / 项目 / 写作 / 联系）。Work 改为 Projects，锚点 `#work` → `#projects`。
2. **删去「The 2.5 approach / 2.5 范式」区块和导航项**：五项目录里没有它。原文留存如下，要恢复时照抄：
   - EN：A working method for breaking research workflows into reusable parts. It is still taking shape.
   - ZH：一套把研究流程拆成可复用件的做法，仍在成形之中。
3. **Projects**：OpenClaw 卡片已删。Projects 现在只放他自己的四件，从外到内依次是 Triad、案头 Docket、日规划 DayPlan、记忆内核 Context Kernel。
   - 副标题「What I'm building / 我在做的东西」。
   - 开头一段用定位文档的一句话总述，并说明四件的层次：界面在最外层，记忆内核在最底层，两个库是记忆内核的落点。
   - 每张卡片写一句定位、一句它在做什么，状态写在小标题里。Triad 和记忆内核标「开发中」，案头和日规划标「在用」。
   - Triad 写成「我自己维护的 OpenClaw 客户端」。原卡片里的「iOS」改成「桌面端与移动端」，跟定位文档一致。
   - 没有用「生态」「赋能」「闭环」这类词。
4. **About**：第二段改成「我给自己做的工具，搭在 OpenClaw 之上——它是我日常使用的 Personal AI 基座」。原来那段描述 OpenClaw 功能的文字（多会话、分层记忆、定时任务）删掉了，免得读者以为 OpenClaw 是他写的。关于研究时间花在哪里的那几句保留。
5. **肖像**：`assets/img/portrait.jpg`（彩色定稿，600 见方）放在 About 右上，桌面 160×160，手机 112×112，文字绕排。照片下面有一行「现在在做什么」。手机上 About 正文改为左对齐，因为窄栏两端对齐会把首行撑出大空隙。
6. **Writing**：只放一条占位，标题显示「（标题待补）」，标签中文写「英文版待译」，英文写「English version pending」。没有编文章。
7. **中英两版都改了。**

## 验收

截图在 `docs/preview/v2/`，用本机 Playwright Chromium 1223 headless 截取：

| 文件 | 内容 |
|------|------|
| `desktop-1440-{en,zh}.png` | 桌面 1440 首屏 |
| `mobile-390-{en,zh}.png` | 手机 390 首屏（2x） |
| `*-about.png` | 滚到 About，看肖像 |
| `*-full.png` | 整页长图 |

脚本检查结果（四种组合都通过）：

- 导航正好五项
- 肖像渲染尺寸：桌面 160×160，手机 112×112
- 没有外部请求
- 没有横向溢出

## 仍待补

1. **「现在」那一行要他确认**：现在写的是「哈里斯硕士第一年，在做 Triad 和记忆内核」，是我按已知情况拟的（`index.html` 里有 TODO 注释）。
2. **Writing 第一篇**：标题、日期、链接，以及之后的英文版。
3. **记忆内核卡片第二句**：「垫在案头和日规划之下：两个库给它事实，它给两个库理解」直接取自定位文档。其中「有主动性」具体指什么，主页上没展开，有需要请他补一句。
4. **2.5 范式**：确认是不放了，还是以后挪进 Writing。
5. 原有待补项照旧：CV 链接、各项目的公开链接。
6. `README.md` 里还写着「Work 区」和 v1 的截图表，本轮没改，发布前一起更新。
