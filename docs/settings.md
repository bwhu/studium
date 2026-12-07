# 设置面板

设置面板分三页：通用、模型、关于。前两页管的是不同范围的东西，所以分开：通用只影响这台机器上的显示与操作习惯，模型决定服务端怎么调用模型，关于是只读信息。

## 三页各自的职责

| 页 | 内容 | 存放位置 |
| --- | --- | --- |
| 通用 | 外观、配色、正文字号、工具调用记录、发送键、动效 | 浏览器 `localStorage` |
| 模型 | 服务商、API Key、模型名、接口地址 | 本机数据库 `settings` 表 |
| 关于 | 版本、课程包、规模、数据位置、许可、仓库地址 | 由已有接口拼出，不新增后端接口 |

通用页的数据不出浏览器，换一台机器、换一个浏览器都是另一套；模型页的数据属于这台服务器，同一个数据库下的所有浏览器看到的是同一份。把两者放在同一页会让「保存」按钮的含义变得含混，所以拆开。

## 通用页的偏好模型

`web/prefs.js` 只有四件事：一张可选值表、一份默认值、一个 `normalize`、一个 `apply`。

```js
const OPTIONS = {
  reading: ["compact", "normal", "roomy"],
  motion: ["system", "reduced"],
  trace: ["expanded", "folded", "hidden"],
  sendKey: ["enter", "ctrl-enter"],
};
```

`normalize` 把读到的任意对象压回这张表：表里没有的键丢掉，取值不在白名单里的回落到默认值。浏览器里存的旧值、手改过的 `localStorage`、以后删掉的选项，都在这一层被吸收，界面不需要再判空。

`apply` 把四个值写到 `documentElement` 的 `data-reading`、`data-motion`、`data-trace`、`data-send-key` 上，样式层只读属性，不读 JavaScript 变量。

`prefs.js` 在 `head` 里紧跟 `palette.js` 之后同步执行，第一帧就是选定的字号与工具链形态，刷新不会先按默认值画一遍再跳。`app.js` 在 `body` 末尾加载，只负责在点击时调 `StudiumPrefs.update()` 并刷新按钮的选中态。

## 每一项的行为

正文字号三档对应 `--reading` 的 14、15、16.5 像素，只作用于 `.content`，也就是消息正文与概念正文。界面框架、侧栏、按钮不跟着放大，否则字号一大，三栏布局会先挤坏。

工具调用记录三档：

- 展开：每出现一次工具调用就在卡片顶部加一行，同时显示「正在调用某某」的流式状态。
- 折叠：面板平时不出现，第一次调用工具时露出标题行「工具调用 N 次」，步骤列表收起，点标题展开或收起。流式状态行收在列表里，因此折叠状态下看不到当前正在调哪个工具，标题行的次数会实时增加。
- 隐藏：面板整块不渲染可见内容，调用照常执行，历史回放也照常保留数据。

三种模式共用同一套 DOM，靠 `html[data-trace]` 上的 CSS 规则切换可见性，所以运行中改设置会立刻作用于已经渲染出来的卡片，不需要重新加载会话。

发送键两档：`enter` 是回车发送、Shift 与 Ctrl 回车换行；`ctrl-enter` 是 Ctrl 或 Command 回车发送、回车换行。判断里有输入法组词的守卫，组词过程中按回车只确认候选词。输入框的占位提示跟着这一项改写。

动效两档：`system` 交给 `prefers-reduced-motion`，`reduced` 由 `html[data-motion="reduced"]` 强制关掉动画与过渡。两条规则都写成 `animation: none` 与 `transition: none`，脉动点、工具链运行态的呼吸效果、折叠箭头的旋转都会停。

## 通用页的「恢复默认」

按钮把 `prefs.js` 的四项重置为默认值，同时把外观改回跟随系统、配色改回 `paper`，也就是 `DEFAULT_PALETTE`。它不动模型页的密钥与服务商，这两组数据分属不同的存储，混在一起重置容易误删密钥。

## 关于页

版本取自 `/health`，课程包与规模取自 `/courses/{id}/outline`，都是页面启动时已经请求过的数据。数据位置与许可写成固定文案：前者说明会话、作答记录与密钥存在本机 MySQL，密钥只写入 `settings` 表；后者说明源代码 MIT、课程内容 CC BY-NC-SA 4.0。

## 新增一项通用偏好

改四处：

1. `prefs.js` 的 `OPTIONS` 加白名单，`DEFAULTS` 加默认值。
2. `index.html` 在通用页按现有结构加一组 `pref-head` 与 `.seg`，按钮带 `data-<名称>` 属性。
3. `app.js` 的 `syncPrefButtons` 加一行 `markSegGroup`，再在 `bind` 里给同名属性加点击监听。
4. `style.css` 用 `html[data-<名称>="取值"]` 写样式。

`tests/test_prefs.py` 会检查默认值都在白名单里、未知取值被压回默认、缺键被补齐，所以第二到第四处漏了不会报错，第一处漏了会。

## 测试

`tests/test_prefs.py` 五项：默认值合法、未知取值被丢弃、缺键被补齐、`prefs.js` 在 `app.js` 之前加载、三个面板 id 与三个标签一一对应。前两项与第三项在 `node` 里直接调用 `normalize`，不启动浏览器。
