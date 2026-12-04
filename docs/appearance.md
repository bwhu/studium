# 外观与配色

界面默认跟随系统深浅模式，并在七套低饱和配色里选一套。本文说明这套配色的分层、推导规则、校验方式，以及新增一套皮肤要改哪里。

## 要解决的问题

原生深色主题的背景接近纯黑，正文接近纯白，正文对比度在 15 以上。长时间读数学推导时，这种极值对比会让眼睛持续紧张；换成纯白底又会带来眩光。护眼配色的做法是把这个差距收窄到 9 至 15，同时保住层级、状态色和可读性。它不改版式，也不改组件结构，只换一层颜色变量。

## 四层结构

`web/palette.js` 分四层，每层可以单独替换。

- 配色数学层：颜色解析、混合、透明度、相对亮度与对比度五个纯函数，没有外部依赖。
- 底稿层：每套皮肤声明十四个颜色，描述这套皮肤长什么样，不关心界面里有多少个变量。
- 推导层：`schemeOf` 把底稿展开成三十二个 token，负责层级、边框、悬停、状态色这些派生关系。所有皮肤共用一套规则。
- 应用层：`boot` 在 `head` 里同步执行，把 token 写到 `documentElement` 的行内样式，并设置 `data-appearance`、`data-palette` 与 `color-scheme`。

## 底稿字段

深浅两端字段相同。

| 字段 | 含义 |
| --- | --- |
| `s0` 至 `s3` | 四级背景，从页面底色到最上浮的层 |
| `sidebar` | 侧栏与右栏底色 |
| `text` / `dim` / `faint` | 正文、次级、三级文字 |
| `accent` | 强调色，用于选中态、掌握状态点、悬停 |
| `link` | 链接与焦点环 |
| `code` | 代码块与工具链面板底色 |
| `add` / `del` | 成功与错误语义色 |
| `warn` | 中间态，用于「听过」这类状态 |

## 推导规则

背景直接映射，推导层不擅自改动层级；悬停与激活把正文色按低比例混进 `s0`，深浅两端用不同系数；边框用正文色的透明叠加，让浮层能透出下方底色；文字三档不做插值，避免出现看起来一样深的中间档；状态色接到 `add`、`del`、`accent`；主按钮在深色端把正文色向白色混 12% 得到米白，浅色端直接用正文色。

三十二个 token 分成六组。

| 组 | token |
| --- | --- |
| 背景 | `--bg` `--panel` `--panel-2` `--panel-3` `--sidebar` `--code-bg` |
| 文字 | `--text` `--muted` `--faint` |
| 强调 | `--accent` `--accent-soft` `--accent-line` `--link` `--focus` |
| 分隔 | `--line` `--line-strong` `--hover` `--active` |
| 状态 | `--ok` `--warn` `--bad` `--danger-bg` `--danger-line` `--danger-text` |
| 组件 | `--user-bg` `--user-line` `--btn-fill` `--btn-text` `--scroll` `--scroll-hover` `--shadow` `--overlay` |

`style.css` 里不再出现任何硬编码颜色，`::selection`、滚动条、工具链面板、弹层遮罩都读 token。新增界面元素时如果直接写死色值，切到浅色端就会出现一处深色残留。

## 七套皮肤

| id | 名称 | 设计意图 | 浅色 s0 | 浅色 text | 浅色 accent |
| --- | --- | --- | --- | --- | --- |
| `warm-ink` | 暖墨 | 偏暖纸墨，深色端压暗 | `#f4efe6` | `#322f29` | `#96652c` |
| `fog-pine` | 雾松 | 灰绿底，低饱和 | `#eef0e9` | `#2b322b` | `#537553` |
| `clay` | 豆沙 | 暖红褐底，接近陶土 | `#f5eeea` | `#342b27` | `#9c5f4c` |
| `celadon` | 青瓷 | 极浅青绿底，冷暖平衡 | `#eef1ef` | `#29322f` | `#467672` |
| `paper` | 纸白 | 偏暖纸白，接近旧书书页 | `#f8f2e4` | `#3a3528` | `#6b6452` |
| `sky` | 天青 | 淡蓝底，冷而不刺眼 | `#eaf1f7` | `#2b3540` | `#4a7ba8` |
| `jetbrains` | JetBrains | 还原 IntelliJ 浅色与 Darcula 深色 | `#f7f7f7` | `#2b2b2b` | `#167dba` |

默认是 `warm-ink`。`jetbrains` 的深色端保持 Darcula 原值 `#2b2b2b` / `#a9b7c6`，正文对比度只有 6.9，低于其余皮肤的 9 至 13，因此它单独声明了放宽后的区间。

## 对比度区间

每套皮肤可以声明自己的区间，不声明时用默认值。

```js
{ text: [9, 15], secondary: [5, 9.5], tertiary: 3.5, code: 6, accent: 3 }
```

`jetbrains` 的区间是 `{ text: [6.2, 15], secondary: [4.5, 9.5], tertiary: 3.1, code: 6, accent: 3 }`。

区间不参与运行时渲染，只用于校验。`scripts/palette_check.cjs` 读取 `palette.js` 的皮肤数据，算出正文、次级、三级、代码块、强调色与链接的对比度，输出 JSON；`tests/test_palette.py` 按各皮肤的区间断言。链接单独卡 4.5，因为它是可点击文本。

调色时先改底稿，再跑 `pytest tests/test_palette.py`，越界的值会被指名到皮肤与字段。

## 纸纹

`paper` 皮肤额外叠一层纸纹，其余皮肤保持纯平色。纹理由两段 SVG 湍流生成，不引入图片文件：粗纤维用 `baseFrequency="0.06 0.19"` 拉出横向长条，细颗粒用 `0.9` 补质地。两层叠在 `body::before` 上，`pointer-events: none` 保证不挡交互，浅色端 `multiply` 压暗、深色端 `screen` 提亮，不透明度分别是 0.33 与 0.187。

纹理只在 `html[data-paper]` 存在时渲染，切换皮肤时该属性随之增删。

## 外观与配色正交

外观是三档：跟随系统、浅色、深色，控制取底稿的哪一端；配色只提供 `light` 与 `dark` 两份底稿，本身不决定深浅。系统模式用 `matchMedia('(prefers-color-scheme: dark)')` 判断，并监听它的变化，外观跟随系统时切换系统主题会立即重新上色。

## 存储与首帧

选择写在 `localStorage` 的 `studium.appearance` 与 `studium.palette`。`palette.js` 在 `head` 里同步加载并立即执行 `boot`，在浏览器首次绘制之前就把变量写好，刷新不会出现先白后暗或先深后浅的闪动。`<meta name="theme-color">` 同时被改成当前 `s0`。

## 新增一套皮肤

在 `PALETTES` 里加一个对象，写 `id`、`name`、`note`、`paper`、`band` 与 `light`、`dark` 两份底稿，其余不用改。设置面板的色板由 `PALETTES` 遍历生成，输入校验会自动覆盖新皮肤。

底稿的七个字段是下限：`s0` 至 `s3`、`text`、`dim`、`faint`、`accent`。`code`、`link`、`add`、`del`、`warn` 缺失时推导仍会产出值，但对应界面会退回默认色，`palette_check.cjs` 会把这些皮肤列进 `missing`。

## 已知约束

对比度区间保证不比某个值更差，不保证观感，改完颜色仍要实际看一眼。`jetbrains` 深色端的用户气泡与正文对比为 5.6，达得到 AA 正文标准，低于其余皮肤的设计目标，这是 Darcula 原值决定的。纸纹首次渲染要实时计算 SVG 湍流，低端设备上可能有一帧延迟，纹理尺寸控制在 200 像素以内可以缓解。
