---
name: layered_research
description: Layered Research · a default route for research: ordinary search + academic search + recent community discussion for breadth, fetching tools and the browser to get full text and verify sources, yt-dlp to pull full video subtitles, and escalation to a logged-in debug browser for on-site searching when the earlier layers cannot reach. Trigger phrases: "look it up", "research", "search papers", "find videos", "verify the source", "do research" (「查一下」「检索」「搜论文」「找视频」「核实出处」「做调研」). Read-only retrieval is executed directly; the login step is not handled by automation; quota-consuming generation and remote code execution do not trigger automatically.
---

# Layered Research

An orchestration-type retrieval route: it does not implement a search engine itself; it is responsible for **route selection and discipline** among existing tools. Retrieval tasks run through this route by layer by default; component details are the responsibility of each component's own documentation, and this file governs only route selection and discipline. If it is not yet deployed, first deploy it following [INSTALL.md](./INSTALL.md) and accept each layer; all paths in the repository are relative to the repository root.

## Route overview

| Layer | What it does | Tools |
|---|---|---|
| 1 Breadth | Cast a wide net for leads and set direction | Web search (including news/sports/weather/finance/datetime verticals), academic search script, last30days |
| 2 Source verification | Fetch full text and verify against the original | Scrapling Fetcher, cloud browser |
| 3 Platform content | Full video text, in-platform content | **yt-dlp** (YouTube verified in practice; test Bilibili at small scale before use), official platform connectors |
| 4 On-site | The first three layers cannot reach: login required, in-site search, JS rendering, blocked by anti-scraping | Remote debug browser with a logged-in session (CDP) |

Escalation rule: if layers 1–3 cannot solve it (login wall, in-site search, JS rendering, anti-scraping) → automatically escalate to layer 4. Read-only retrieval is executed directly; **the login step is not handled by automation** (credentials never pass through an automated flow); quota-consuming generation and remote code execution do not trigger automatically by default.

## Layer 1 · Breadth

- **Web search**: question/topic-style queries; news, sports, weather, finance, and datetime questions carry the corresponding vertical. Search results come from an index and may be stale — real-time facts such as prices, stock, schedules, and account status must not be concluded from search alone; move to layer 2/4 to verify.
- **Academic search** (a dual-source Semantic Scholar + Crossref script, no API key needed, shipped with the repository at `scripts/academic_search.py`, zero third-party dependencies): use it to find papers, verify DOIs, and locate the original source of an effect size; it supports both keyword search and DOI lookup modes.
  - Discipline: the moment any source returns 429, stop that source and do not retry hard; under the keyless shared quota, Semantic Scholar may return 429 for long stretches, in which case Crossref results stand and the coverage is honestly labeled; if an abstract is missing, say it is missing — do not fabricate.
- **last30days**: check the last 30 days of community discussion, reputation, and hands-on feedback. In keyless mode the actually reachable community sources are limited (typically Reddit + Hacker News); sources without configured keys do not count as available until then; community claims are always labeled "user self-report" and kept separate from paper/official evidence.

## Layer 2 · Source verification

- **Scrapling** (deployed in its own venv): use Fetcher (HTTP) for ordinary page fetching; a local headless browser fetching the external web through a proxy does not work in some environments, so when JS rendering is needed, prefer the cloud browser or the layer 4 debug browser. Mind version differences (e.g. 0.5.3 has no DynamicFetcher) and parameter-unit differences (browser-side timeout is in milliseconds, Fetcher's is in seconds); for operating notes see [references/scrapling-notes.md](./references/scrapling-notes.md).
- **Cloud browser**: use text fetching to read the full text of a known URL; when interaction is needed (in-site clicking, pagination), open a browser task. Failing to get the full text does not mean the page does not exist; honestly report that it could not be verified.

## Layer 3 · Platform content (yt-dlp first)

- **yt-dlp** (official PyPI release, deployed in its own venv; the wrapper script ships with the repository at `scripts/ytdlp_subs.py`):
  - In-site search: `python3 scripts/ytdlp_subs.py search "keyword" --limit 5` (or call yt-dlp's `ytsearch` prefix directly)
  - Pull full subtitles: `python3 scripts/ytdlp_subs.py subs <video URL> --out transcript.txt` (the script handles downloading and stripping timestamps/tags to plain text internally; when there are no subtitles it errors explicitly and does not pretend to have read anything)
  - Verified: YouTube search and full-subtitle pulling work (the English subtitles of a 44-minute tutorial video, about 9,748 words, were successfully pulled and converted to text). For other platforms (e.g. Bilibili), run a small-scale test before use, and do not claim availability before the test passes.
  - Red lines: never use any personal account's cookies; videos requiring login or age verification are not handled; when a video has no subtitles, report only the description and metadata and state plainly "no subtitles, full text unavailable" — do not pretend to have watched the content.
  - Typical use: search first to discover who has talked about a topic → pull the full subtitles → organize to note-taking standards; it can also provide the underlying fetching capability for last30days' video sources (enable only after confirming by test).
- **Official platform connectors take priority over scraping**: platforms with an official API/CLI go through the official channel; topic discussion on platforms outside coverage falls back to social search.

## Layer 4 · On-site searching with the debug browser

- Form: a debug browser resident on a remote machine (independent dedicated profile, CDP bound only to the local loopback address), operated remotely after forwarding the CDP port through an encrypted tunnel; the logged-in sessions saved in the dedicated profile survive browser restarts, and when the process is not running it is relaunched via a system scheduled task. For the setup method and acceptance checklist see [references/debug-browser-setup.md](./references/debug-browser-setup.md).
- Use: on logged-in sites you can search on site, open pages, and take screenshots as evidence directly; the login action itself is not performed by automation; screenshots and conclusions are brought back into the conversation for summary.
- Discipline: read-only viewing is executed directly; quota-consuming generation (e.g. paid-credit image/video generation) and executing code on the remote machine do not trigger automatically by default.
- A daily-use browser that is not connected to remote control does not count as part of this route.

## Verification disciplines (all layers)

1. **Source grading**: primary sources (the paper itself, court/official documents, institutional reports, the person's own words) > authoritative media's original reporting > second-hand retelling. Self-media, Q&A sites, WeChat public accounts, and encyclopedia-type sites are not factual sources, only leads (when a specific topic has a stricter standard, the stricter one applies).
2. **Numbers go back to the original**: effect sizes, prices, dates, and statistics are checked against the original table/page before citation; if they cannot be verified, mark them "unverified" — never pad with second-hand numbers.
3. **Report failure honestly**: 429, login wall, proxy failure, no subtitles — say clearly which layer it is stuck at and how far verification got; an empty result does not mean the thing does not exist.
4. **Timeliness labeling**: volatile facts (prices, versions, policies, account status) carry the date of verification; dates attached to search results and event dates are stated separately.
5. **Components replaceable, route unchanged**: every component should be independently verifiable and independently replaceable; no dependence on a black-box "one-click installer" toolchain — what gets installed and what runs must be reviewable piece by piece.

## Relationship to other skills

- Academic search, Scrapling, and last30days are components of this route; their own documentation governs the details, and this skill governs orchestration.
- If another topic-specific skill declares that it uses this route, its own source exclusions and evidence grading take priority within that topic.
