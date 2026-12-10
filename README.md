# Layered Research

> English edition · [中文版](README.zh-CN.md)

An orchestration-type Agent Skill: it does not implement a search engine itself; it is responsible for **route selection and discipline** among existing retrieval tools, providing AI agents with a default route for research.

The problem it solves is concrete: agents usually do not lack tools — they lack **order**. Which route should a given question take first? When you get a second-hand account, do you go back to the original source to verify it? When one route is blocked, which one do you switch to? And when should you stop and honestly say "not found"? This skill writes that order down as an executable four-layer route plus five verification disciplines.

## The four-layer route

| Layer | What it does | Tools |
|---|---|---|
| 1 Breadth | Cast a wide net for leads and set direction | Web search (including verticals), academic search lane (Semantic Scholar + Crossref), last30days |
| 2 Source verification | Fetch full text and verify against the original | Scrapling, cloud browser |
| 3 Platform content | Full video text, in-platform content | yt-dlp (YouTube search + full subtitles), official platform connectors |
| 4 On-site | When login walls / in-site search / JS rendering / anti-scraping get in the way, search on site | Remote debug browser (read-only retrieval on logged-in sites) |

The layers form an **escalation relationship**: if a lower layer cannot solve the problem, automatically escalate to a higher one, instead of retrying repeatedly within one layer or giving up outright.

## Why layer it this way

**1. Don't put all your eggs in one basket.** A single search tool's index goes stale, a single site deploys anti-scraping, a single API rate-limits. With layering, whenever one route fails, the next layer catches it: search can't get the full text → the fetching layer steps in; fetching is blocked by anti-scraping → open it on site with the debug browser; a paper database rate-limits → switch to another source and keep going, instead of the whole task stalling.

**2. Cheap routes first, expensive routes later.** Search and academic APIs cost almost nothing, so use them first to pin down the direction; operating a browser on site is the slowest and heaviest option, and you only escalate to it when the earlier layers genuinely cannot reach. The result is that most questions are resolved in the first two layers, and compute and time are spent on the truly hard ones.

**3. Conclusions come with sources, not with tone.** The second layer, "source verification," exists to separate the first layer's leads from the final conclusions: search snippets, second-hand articles, and community claims count only as leads; key facts (numbers, dates, policies, original wording) must be verified against the primary source before they are written into a conclusion. This directly suppresses the agent's most common failure — treating retellings as facts and impressions as evidence.

**4. Video content goes from "invisible" to "fully searchable."** Much first-hand explanation exists only in video (tutorials, interviews, launch events). The third layer uses yt-dlp to pull the full subtitles as text, so the agent can genuinely "read through" a long video: take notes, extract viewpoints, check what the speaker claimed, and locate by timestamp, instead of guessing from the title and description.

**5. Failure is reportable, not silent.** Every layer has a clear failure shape (rate limit, login wall, proxy failure, no subtitles), and the discipline requires honestly reporting which layer you are stuck at and how far verification got. "Not found" and "does not exist" are strictly distinguished — this makes retrieval results trustworthy, and tells people what to fill in next.

**6. Components are replaceable; the route is not torn down.** Every layer is an independent tool: the academic source can be swapped, the fetching tool can be swapped, the video tool can be swapped; replace any one component and the four-layer structure and the disciplines stay unchanged. Likewise, there is no dependence on a black-box "one-click installer" toolchain — what gets installed and what runs can be reviewed piece by piece.

**7. Boundaries are written into the route, not left to in-the-moment self-restraint.** Read-only retrieval can be executed directly; the login step is not handled by automation (credentials never pass through an automated flow); quota-consuming generation and code execution on a remote machine do not trigger automatically by default. Safety boundaries are part of the route, not an after-the-fact patch.

## A typical flow

Take "verify the true effect size of some psychological effect" as an example:

1. **Breadth**: academic search by keyword finds candidate papers and DOIs; ordinary search fills in background and points of controversy
2. **Source verification**: open the paper itself (or the publisher's page) and check the effect size, confidence interval, and sample size against the original tables — numbers circulating in second-hand articles are often wrong, and this step exists specifically to catch that
3. **Platform content** (optional): if the researcher has given a talk on video, pull the full subtitles and compare against the paper's framing
4. **On-site** (optional): when the original is behind a login wall, use the debug browser with its logged-in session to open the institutional subscription page and get the full text

The final output states clearly: which paper and which table each number came from, which claims have only second-hand sources, and which could not be verified.

## Disciplines (summary)

- Source grading: primary source > authoritative media's original reporting > second-hand retelling; self-media and aggregator sites count only as leads
- Numbers are verified against the original; if they cannot be verified, mark them "unverified" — never pad with second-hand numbers
- Report failure honestly, naming the layer where it got stuck; an empty result does not mean the thing does not exist
- For volatile facts (prices, versions, policies), note the date of verification
- Community-discussion sources are kept separate from academic/official evidence and never cited mixed together

For the full route, commands, and each channel's known limitations, see [SKILL.md](./SKILL.md).

## Repository contents and deployment

This repository is organized as "download and deploy": after an agent deploys it layer by layer and accepts each layer following [INSTALL.md](./INSTALL.md), it gains retrieval capability matching what this route describes:

| File | Role |
|---|---|
| `SKILL.md` | The route itself: four-layer route-selection rules and verification disciplines |
| `INSTALL.md` | Installation and acceptance instructions for the deploying agent |
| `scripts/academic_search.py` | Layer 1 academic search script (Semantic Scholar + Crossref, zero dependencies, works out of the box) |
| `scripts/ytdlp_subs.py` | Layer 3 wrapper: YouTube search + subtitles to plain text |
| `references/scrapling-notes.md` | Layer 2 Scrapling operating notes and parameter pitfalls |
| `references/debug-browser-setup.md` | Layer 4 infrastructure setup guide (dedicated-profile browser + CDP + tunnel + keepalive) |

Only three components need external installation, all of them public tools: Scrapling (pip), yt-dlp (pip — be sure to use the official PyPI version), and last30days (its upstream repository). Layer 4 is infrastructure you build once following the guide, and logging in to the target sites is done by the user in person — that is a design boundary, not a gap: nobody's account session can or should be packaged into a downloadable repository.
