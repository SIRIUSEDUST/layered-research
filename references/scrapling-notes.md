# Scrapling operating notes (Layer 2 · Source verification)

Scrapling is the fetching component of layer 2 (upstream project: https://github.com/D4Vinci/Scrapling ). The notes below come from hands-on use (based on 0.5.3); at deployment time, the current official version's documentation governs.

## Installation

```bash
python3 -m venv <venv-dir>
<venv-dir>/bin/pip install scrapling
# Install the browser engine only when needed (it is large; on demand):
<venv-dir>/bin/scrapling install
```

Always call it with the venv's Python; do not pollute the system environment.

## Fetcher selection

- **Fetcher (HTTP fetching)**: the first choice for ordinary page body fetching — fast and light. Most tasks in this layer use it.
- **StealthyFetcher (browser rendering)**: use when JS rendering is needed or the page has strong anti-scraping. Note: 0.5.3 has **no** DynamicFetcher; both JS rendering and stealth fetching go through StealthyFetcher — do not follow old tutorials looking for DynamicFetcher.
- A local headless browser fetching the external web through some proxy exits may not connect (tunnel connection failure / empty response) — when that happens, do not retry repeatedly; switch to Fetcher, the cloud browser, or the layer 4 debug browser.

## Parameter pitfalls

- **Inconsistent timeout units**: Fetcher's timeout is in **seconds**, while the browser side's (StealthyFetcher's) timeout is in **milliseconds**. Mixing them up gives timeout behavior 1000× too fast or 1000× too slow.
- When waiting for JS-injected content, use `wait_selector` to wait for the target element to appear; `network_idle` / `load_dom` do not guarantee waiting for timer-injected content.
- Adaptive selectors (adaptive/relocate): when page-structure changes make an ordinary selector return 0 elements, adaptive mode can relocate by the saved element features — suited to fetch points maintained over the long term.
- `Response.markdown()` requires additionally installing markdownify; when it is not installed, html/text extraction is fine — do not assume it exists.

## Disciplines

- Use it only for fetching and researching ordinary public pages, not for forcibly breaking through a site's access restrictions; when clearly refused (login wall, paywall, hard robot-protocol block), stop, escalate to layer 4, or honestly report.
- Failing to fetch the body ≠ the page does not exist: report the actual error shape (timeout, 403, empty response, selector miss); do not fabricate page content.
