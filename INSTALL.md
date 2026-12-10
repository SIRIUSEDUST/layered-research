# Deployment instructions (for the agent deploying this skill)

Goal: deploy this repository into a working layered-retrieval capability. After deployment, retrieval should reach the level of the four-layer route described in SKILL.md. Deploy layer by layer and accept each layer; if a layer fails acceptance, fix that layer first — do not skip acceptance and declare completion.

## Prerequisites

- An agent runtime that can read SKILL.md (a skill mechanism), with built-in basic web search capability (part of the layer 1 breadth layer).
- Python 3.10+, pip, venv.
- Layer 4 needs a machine where a browser can stay resident (it can be the same machine), and someone who can go to that machine and manually log in to the target sites.

## Step 0 · Place the skill itself

Put this repository (including SKILL.md, scripts/, references/) as a whole into your skill directory so it can be retrieved and loaded. All relative paths from here on are relative to this repository's root.

## Layer 1 · Breadth

1. **Web search**: use the agent environment's built-in search tool; confirm that vertical search for news/sports/weather/finance etc. is available (if the environment provides it).
2. **Academic search**: the script ships with the repository, has zero third-party dependencies, and needs no installation:
   ```bash
   python3 scripts/academic_search.py search "deception judgments" --limit 5
   python3 scripts/academic_search.py doi 10.1207/s15327957pspr1003_2
   ```
   Acceptance: keyword search returns a result list with DOIs. Note: in keyless mode Semantic Scholar may return 429, in which case the script reports it honestly and Crossref covers — that is expected behavior, not a deployment failure.
3. **last30days** (a third-party skill for checking the last 30 days of community discussion): install it from its upstream repository (https://github.com/mvanhorn/last30days-skill ) and deploy it following its instructions. Keyless mode can be enabled first (typically reachable: Reddit, Hacker News, and some video sources); sources that need API keys are configured only if the user decides to. Acceptance: for some topic it returns community results with a time range, or honestly reports which sources are not enabled.

## Layer 2 · Source verification (Scrapling)

```bash
python3 -m venv <tools-dir>/scrapling-venv
<tools-dir>/scrapling-venv/bin/pip install scrapling
```

Acceptance: use Fetcher to fetch a public page (e.g. https://example.org ) and get the body text. For operating notes and parameter pitfalls see [references/scrapling-notes.md](references/scrapling-notes.md); after deployment, treat that file as this layer's operating manual. Install the browser engine (StealthyFetcher) only as needed: `<venv>/bin/scrapling install`.

## Layer 3 · Platform content (yt-dlp)

```bash
python3 -m venv <tools-dir>/ytdlp-venv
<tools-dir>/ytdlp-venv/bin/pip install yt-dlp
```

Note: **install the official yt-dlp from PyPI**; do not install any third-party "all-in-one package" of the same name.

The wrapper script shipped with the repository, `scripts/ytdlp_subs.py`, provides search and subtitles-to-text:

```bash
export YTDLP_BIN=<tools-dir>/ytdlp-venv/bin/yt-dlp
python3 scripts/ytdlp_subs.py search "ai agent tutorial" --limit 5
python3 scripts/ytdlp_subs.py subs <video URL> --out transcript.txt
```

Acceptance: search returns a video list; for a public video with subtitles, subs produces plain text with a reasonable word count. For a video without subtitles, the script explicitly reports NO_SUBTITLES and exits with a non-zero code — that is expected behavior.

## Layer 4 · Debug browser (infrastructure)

Build it following [references/debug-browser-setup.md](references/debug-browser-setup.md): dedicated-profile browser + CDP bound to loopback only + encrypted tunnel forwarding + scheduled-task/service keepalive. Complete the acceptance checklist at the end of that file item by item. Logging in to target sites is done manually by a person; the agent never handles credentials.

The acceptance standard is "can read-only open a page on a logged-in site and screenshot it for summary." If this layer cannot be done, honestly mark layer 4 as not deployed, and when retrieval hits a login wall, report it per the disciplines — do not pretend it is covered.

## Post-deployment self-check table

| Layer | Acceptance action | Pass standard |
|---|---|---|
| 1 | Academic script searches one keyword | Returns results with DOIs (or honestly reports a single-source 429) |
| 1 | last30days checks one topic | Returns community results or clearly reports sources not enabled |
| 2 | Fetcher fetches one public page | Gets the body text |
| 3 | yt-dlp searches + pulls one video's subtitles | List is normal; subtitles convert to plain text |
| 4 | CDP opens a logged-in page and screenshots it | Page reachable, logged-in state visible, screenshot succeeds |

Once everything passes, set this skill as the environment's default retrieval method (if the environment supports skill preference settings). When a layer later fails, first run that layer's acceptance action to localize the problem, then fix it or honestly report the degradation.
