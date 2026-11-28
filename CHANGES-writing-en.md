# Writing 英文版：推文译文上线（2026-11-27）

底本是 `writing/companionship.html` 的 16 段正文。上一轮已逐字节核对过，和原文 md 一致，所以这次没有去读工作区外的原文。没有建远端仓库，没有 push，也没有 commit。

## 改动

1. **英文文章页 `writing/companionship-en.html`**：结构和中文页一一对应，用同一张样式表、同样的顶栏、`h1` + 日期、16 个 `<p>`、文末返回链接。`lang="en"`，正文行高和断词都按样式表里的英文规则走。顶栏写 "Mingpei Wang" 和 "← Writing"，文末写 "← Back to Writing"，页脚写 "© 2026 Mingpei Wang"。三个回首页的链接都带 `?lang=en`：读者如果之前在中文版，从英文文章返回也会回到英文站。
2. **英文列表 `content/en.json`**：标题改成 *Companionship Isn’t the Point of Personal AI*，日期 2026-11-11（与中文一致），`url` 设为 `writing/companionship-en.html`，"English translation in progress" 标签清空。已跑 `python3 edit.py --sync`，`index.html` 里的静态英文和内嵌 JSON 都已更新。
3. **README**：Roadmap 第 4 条改为中英文两篇都已上线。

## 标题

中文标题的力度在「并不是」三个字，加引号是为了否定一个流行说法。英文直译 *…Is Not the Essence of…* 读起来像教科书。*X isn’t the point* 是英文评论文章里否定流行看法的常见说法，语气和中文的反驳相当，也比 essence 短。全文的落点是「上下文承载装置」，所以标题只否定陪伴，不预告结论，这一点和中文一样。

## 意译之处及理由

| 段 | 原文 | 译文 | 理由 |
|---|---|---|---|
| 1 | 让……国内厂商眼红 | made Chinese companies green with envy | 「眼红」对应的英文习语，语气一样带点刺。「国内」对英文读者要说明是中国 |
| 1 | 布局 AI 办公赛道数月乃至数年、日活却才接近百万 | Some had spent months, some years, staking out AI office tools, and their daily users were only just approaching a million. | 中文是一个长定语，英文拆成独立一句，用 "only just" 保留「却才」的反差 |
| 2 | 本质上是一个赛道 | is at bottom the same race | 「赛道」是中文创投圈的说法，英文用 race 而不用 track，并把「本质上」挪到前面 |
| 2 | 代码化执行能力 | ability to write and run code | 英文里没有对应的现成术语，按意思展开 |
| 2 | 千问办公 | Qwen Office | 千问的英文名是 Qwen，「办公」按产品线译成 Office。brief 的保留名单里没有这一项，**请铭培确认**它有没有官方英文名 |
| 2 | 在投流推广方面都下血本 | Everyone was spending heavily on paid promotion | 「投流」即买量，英文统一叫 paid promotion。第 16 段的「推广投流」用同一个词，前后一致 |
| 3 | 如果“Muse 特殊论”不在某种意义上落成，想必大家是不会满意的 | Unless some version of “Muse exceptionalism” gets established, I doubt anyone will be satisfied. | 「特殊论」译成 exceptionalism，英文读者熟悉这个词。「想必」带作者的揣测语气，所以用 "I doubt" |
| 5 | 这应该算是一种“暗示” | it works by suggestion | 直译 "a hint" 在英文里接不上后面「没人会为云服务器兴奋」。改成说明这种宣传靠什么起作用，因果关系不变 |
| 5 | AI 管家 | AI butler | 保留「管家」的形象，不用 assistant |
| 6 | 超越过往的前沿功能 | cutting-edge feature that goes beyond what came before | 两层意思都保留 |
| 6 | 为自己的社会关系网络建立档案 | keep files on the people in your life | "social network" 在英文里容易被理解成社交平台，所以改说「身边的人」 |
| 7 | 有资格成为 Muse 的产品两只手都数不过来 | there were more products qualified to be Muse than you could count on both hands | 英文有现成的 count on both hands，直接对应 |
| 8 | 我感到的荒诞尤其深 | I find the whole thing especially absurd | 按 brief 保留 absurd，不弱化成 odd 或 uncomfortable |
| 8 | 很有……的兴致，却完全没有留下来使用的意愿 | I’m happy to … But I have no desire at all to stay | 拆成两句，用 But 起句，把「却」的转折放在句首，更有力 |
| 8 | 充斥着英文的亚马逊 | Amazon, wall-to-wall in English | 对英文读者来说「全是英文」本不算障碍，但这是作者的视角，所以保留，没有删 |
| 8 | 既简洁，又有效，还透明可编辑 | lean, effective, transparent, and editable | 中文的递进排比改成英文四个并列形容词，节奏相近 |
| 9 | 旧概念在创投圈中以新面孔示人 | old ideas in new clothes | 英文习语，对应「新面孔」 |
| 10 | 很好聊很可爱 | genuinely fun to talk to and genuinely cute | 中文靠两个「很」叠出口语感，英文用重复的 genuinely 来复现 |
| 11 | “委托-交付”关系 | delegation and delivery | 不保留连字符结构，换成英文里押头韵的并列词组 |
| 11 | 小豆丁 / 精灵 | little beans / big-eyed sprites | 按形象描述来译 |
| 12 | 收缩工作细节 / 清晰展示工作轨迹 | folded away the details / laid out every step | 两个动作分别找英文里对应的动词，括号里的举例结构保留 |
| 12 | 相信中国用户已经在豆包姐身上将这个道理体验得很深了 | Chinese users have surely learned this firsthand from Doubao, ByteDance’s chatbot. | **全文唯一的补充说明**。英文读者多半不知道豆包，所以加了同位语 "ByteDance’s chatbot"，这是事实说明，不涉及论点。「豆包姐」这个昵称没有译出来，因为直译 "Sister Doubao" 还得再解释一次。如果想保留，可以改成 *Doubao — “Sister Doubao” to many users —* |
| 13 | 只要稍加思考，这个解释就将走向其反面 | Yet give it a moment’s thought, and this explanation turns into its opposite. | 保留「走向反面」的说法，用祈使句加 and 的英文句式 |
| 14 | 为我排除障碍带我入门的学长 | the upperclassman who cleared the way for me and got me started | 学长译成 upperclassman，后文用 he，依据是「学长」本身指男性 |
| 14 | 泡在一起，无所不聊 | He all but lived with Copilot … They talked about everything. | 「泡在一起」用 all but lived with 表达，「无所不聊」单独成句 |
| 14 | “降智” | got “dumbed down” | 保留引号，和中文一样带点调侃 |
| 15 | 冲破阈值、一锤定音的节点 | a threshold: once crossed, the matter is settled | 两个四字结构合成一个冒号句 |
| 15 | 无论重复多少遍、换多少种说法、立多少种规矩……都会排除万难 | However many times they have to repeat themselves, however many ways they have to rephrase, however many rules they have to set, they will do it | 中文的三连排比在英文里也保留成三个 however。句子太长，所以把「排除万难让 Agent 记住」挪到前一句 |
| 15 | 一见如故的白月光 | the dream crush who felt like an old friend from day one | 「白月光」直译不通，换成英文里同样指理想化恋慕对象的 dream crush。「一见如故」译成 felt like an old friend from day one |
| 15 | 生活乃至生命角色 | a role in their daily lives, and even in their lives as a whole | 中文是「生活」到「生命」的递进，英文用 daily lives 到 lives as a whole 保留这层递进 |
| 16 | 用户上下文承载装置 | a vessel for user context | 「装置」如果直译成 device 或 apparatus 会显得生硬，vessel 能表达「承载」的意思 |
| 16 | 入口 | gateways | 对应中文互联网语境里的「流量入口」 |

## 其他统一处理

- **Personal AI 的大小写**：中文原文把 Personal AI 当专名，首字母一直大写。英文正文写成小写 personal AI，用法和 personal computer 一样，句首和标题里才大写。这样也和英文版 About 里的 "personal AI platform" 一致
- **Agent**：正文统一写小写 agent。保留 "AI agent" 的地方，是原文就写了 AI Agent
- **标点**：用弯引号和弯撇号（“ ” ’），全文不用破折号，只在 "human–AI" 里用了一个连接号（en dash）
- **没有增删的部分**：16 段对 16 段，所有数据（千万级下载、两百万日活、近百万日活、12 小时、半年多、GPT-3.5、2.0 架构）和所有产品与公司名都照原文保留。「千万级」译作 "more than ten million"，「半年多」译作 "six-odd months"

## 验收

在本地 `http.server` 上用 Playwright（chromium headless shell 1223）跑脚本，桌面 1440 和手机 390 两种视口都通过：

- 英文列表：标题 href 是 `writing/companionship-en.html`，日期 2026-11-11，标签隐藏
- 点进英文文章页：`lang=en`，有 `h1` 和 16 段正文，没有横向溢出
- 点顶栏 "← Writing"：回到 `index.html?lang=en#writing`，仍是英文
- 中文列表仍然指向 `writing/companionship.html`
- 没有外部请求

截图在 `docs/preview/v5/`，新增 `article-en-{desktop-1440,mobile-390}[-full].png`。`list-{desktop-1440,mobile-390}-en.png` 已用新列表覆盖。

## 请铭培确认

- 「千问办公」的英文名（见上表）
- 「豆包姐」昵称要不要保留
- 两篇文章页之间目前没有互链。如果需要，可以在日期行后面加 "中文原文" / "Read in English"，两页各加一个链接即可
