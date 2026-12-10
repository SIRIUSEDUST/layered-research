# 部署说明（给部署本 skill 的 Agent）

目标：把本仓库部署成一套可用的分层检索能力。部署完成后，检索功能应达到 SKILL.md 描述的四层路线水平。按层部署、逐层验收；某层验收不过，先修该层，不要跳过验收宣称完成。

## 前置条件

- 一个能读 SKILL.md 的 Agent 运行环境（skill 机制），且该环境自带基础网页搜索能力（第 1 层铺面的一部分）。
- Python 3.10+、pip、venv。
- 第 4 层需要一台可常驻浏览器的机器（可以是同一台），且有人能到机器前手动登录目标站点。

## 第 0 步 · 放好 skill 本体

把本仓库（含 SKILL.md、scripts/、references/）整体放进你的 skill 目录，使其可被检索加载。后续所有相对路径都以本仓库根目录为基准。

## 第 1 层 · 铺面

1. **网页搜索**：使用 Agent 环境自带的搜索工具；确认新闻/体育/天气/金融等垂直搜索可用（若环境提供）。
2. **学术检索**：脚本已随仓库提供，零第三方依赖，无需安装：
   ```bash
   python3 scripts/academic_search.py search "deception judgments" --limit 5
   python3 scripts/academic_search.py doi 10.1207/s15327957pspr1003_2
   ```
   验收：关键词搜索能返回带 DOI 的结果列表。注意：无钥匙模式下 Semantic Scholar 可能返回 429，此时脚本会如实报告、由 Crossref 兜底——这是预期行为，不是部署失败。
3. **last30days**（第三方 skill，查近 30 天社区讨论）：从其上游仓库安装（https://github.com/mvanhorn/last30days-skill ），按其说明部署。无钥匙模式可先行启用（典型可达 Reddit、Hacker News 与部分视频源）；需要 API 钥匙的源由使用者决定是否配置。验收：对任一话题能返回带时间范围的社区结果，或如实报告哪些源未启用。

## 第 2 层 · 核源（Scrapling）

```bash
python3 -m venv <tools-dir>/scrapling-venv
<tools-dir>/scrapling-venv/bin/pip install scrapling
```

验收：用 Fetcher 抓取一个公开页面（如 https://example.org ）并取到正文文本。使用要点与参数坑见 [references/scrapling-notes.md](references/scrapling-notes.md)，部署后把该文件作为本层的操作手册。浏览器引擎（StealthyFetcher）按需再装：`<venv>/bin/scrapling install`。

## 第 3 层 · 平台内容（yt-dlp）

```bash
python3 -m venv <tools-dir>/ytdlp-venv
<tools-dir>/ytdlp-venv/bin/pip install yt-dlp
```

注意：**从 PyPI 安装官方 yt-dlp**；不要安装任何同名的第三方「整合包」。

随仓库的封装脚本 `scripts/ytdlp_subs.py` 提供搜索与字幕转文本：

```bash
export YTDLP_BIN=<tools-dir>/ytdlp-venv/bin/yt-dlp
python3 scripts/ytdlp_subs.py search "ai agent tutorial" --limit 5
python3 scripts/ytdlp_subs.py subs <视频URL> --out transcript.txt
```

验收：搜索能返回视频列表；对一条有字幕的公开视频，subs 能产出纯文本且词数合理。无字幕的视频脚本会明确报 NO_SUBTITLES 并以非零码退出——这是预期行为。

## 第 4 层 · 调试浏览器（基建）

按 [references/debug-browser-setup.md](references/debug-browser-setup.md) 搭建：专用档案浏览器 + CDP 仅绑回环 + 加密隧道转发 + 计划任务/服务保活。逐项完成该文件末尾的验收清单。登录目标站点由人手动完成，Agent 不经手凭据。

验收标准是「能只读打开已登录站点的页面并截图汇总」。做不到这一层时，如实标注第 4 层未部署，检索时遇到登录墙按纪律报告，不要假装已覆盖。

## 部署完成后的自检表

| 层 | 验收动作 | 通过标准 |
|---|---|---|
| 1 | 学术脚本搜一个关键词 | 返回带 DOI 的结果（或如实报告单源 429） |
| 1 | last30days 查一个话题 | 返回社区结果或明确报告未启用的源 |
| 2 | Fetcher 抓一个公开页 | 取到正文文本 |
| 3 | yt-dlp 搜 + 拉一条视频字幕 | 列表正常；字幕转出纯文本 |
| 4 | CDP 打开已登录页面并截图 | 页面可达、登录态可见、截图成功 |

全部通过后，把本 skill 设为该环境的默认检索方式（若环境支持 skill 偏好设置）。各层后续失效时，先跑对应层的验收动作定位，再修复或如实降级报告。
