# Scrapling 使用要点（第 2 层 · 核源）

Scrapling 是第 2 层的抓取组件（上游项目：https://github.com/D4Vinci/Scrapling ）。以下要点来自实际使用经验（基于 0.5.3），部署时以当前官方版本文档为准。

## 安装

```bash
python3 -m venv <venv-dir>
<venv-dir>/bin/pip install scrapling
# 需要浏览器引擎时再装（体积较大，按需）：
<venv-dir>/bin/scrapling install
```

调用一律用 venv 里的 Python，不污染系统环境。

## Fetcher 选型

- **Fetcher（HTTP 抓取）**：普通页面正文抓取的首选，快、轻。本层大多数任务用它。
- **StealthyFetcher（浏览器渲染）**：需要 JS 渲染或页面有较强反爬时用。注意：0.5.3 **没有** DynamicFetcher，JS 渲染与隐身抓取都走 StealthyFetcher，不要按旧教程找 DynamicFetcher。
- 本地无头浏览器经某些代理出口抓外网可能不通（隧道连接失败/空响应）——遇到这种情况不要反复重试，改走 Fetcher、云端浏览器或第 4 层调试浏览器。

## 参数坑

- **timeout 单位不一致**：Fetcher 的 timeout 单位是**秒**，浏览器侧（StealthyFetcher）的 timeout 单位是**毫秒**。混用会得到快 1000 倍或慢 1000 倍的超时行为。
- 等 JS 注入内容时用 `wait_selector` 等目标元素出现；`network_idle` / `load_dom` 不保证等到定时器注入的内容。
- 自适应选择器（adaptive/relocate）：页面结构变化导致普通选择器返回 0 元素时，可用 adaptive 模式按已保存的元素特征重新定位，适合长期维护的抓取点。
- `Response.markdown()` 需要额外安装 markdownify，未装时用 html/text 提取即可，不要假设它存在。

## 纪律

- 只用于普通公开页面的抓取与研究，不用于强行突破站点的访问限制；被明确拒绝（登录墙、付费墙、机器人协议硬拦）时停手，升级到第 4 层或如实报告。
- 抓不到正文 ≠ 页面不存在：报告实际错误形态（超时、403、空响应、选择器未命中），不编造页面内容。
