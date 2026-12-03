# Source Recipes

## MIT OpenCourseWare

```bash
course-pack intake --course-id linalg --out _sources \
  --source ocw1806=https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/18.06sc-fall-2011.zip \
  --license ocw1806=CC-BY-NC-SA-4.0
course-pack index _sources/linalg/manifest.json
```

课程页面的 `/download` 路径提供整包压缩包，比逐页抓取更适合归档：一次下载得到全部讲义、习题、解答、字幕与讲次页面，包级 SHA-256 覆盖整体内容，`intake` 会自动解包到 `unpacked/` 并逐文件登记哈希。

整包内的讲义按 `MIT18_06SCF11_Ses{单元}.{讲}{sum|prob|sol}.pdf` 命名，`index` 命令据此把文件名解析成讲次号，再与讲次页面里的 `ses{单元}-{讲}` 标记、`resources/*/data.json` 的视频 id 对齐，生成 `index.json` 与 `sources.yaml` 的 `lectures` 段。视频只登记 `video_id` 与时间戳，不下载整段视频。

## 开放教材

确认教材页面明确写出 CC、GFDL 或公有领域许可。记录教材版本、访问日期和章节号。习题与解答分别登记 `problem_set` 和 `solution`。

## PDF 与讲义

只下载课程页面直接提供的 PDF。下载后运行 `extract`，保留页码标记。概念来源写到具体页码，题目来源写到题号所在页。

## 网页与交互教材

网页正文用 `extract` 转成纯文本。交互图无法转成文本时，在概念正文中说明交互入口，并在 `sources` 中登记 URL，不复制图形代码。

## 许可不明

只登记 `resource` 的 URL、标题和 `license: see-source`，不把正文复制进课程包。需要讲解时由模型依据已授权资料重新撰写，并在审核记录中标注。
