# Layer 4 infrastructure: a debug browser with logged-in sessions

Layer 4 solves the pages the first three layers cannot reach: sites that need login, in-site search, heavy JS rendering, or that block scrapers. Its form is **a dedicated-profile browser kept resident on one machine, operated remotely by the agent over CDP (Chrome DevTools Protocol)**. This is not a downloadable file; it is infrastructure you build once following these instructions.

## How it works

1. The browser uses an **independent dedicated profile**, completely separate from the daily-use browser; neither affects the other.
2. The browser starts in remote-debugging mode, with the CDP port **bound only to 127.0.0.1**, never exposed directly on the network.
3. Between the agent machine and the browser machine, an encrypted tunnel (SSH port forwarding or a mesh-networking tool) forwards the CDP port, and the agent operates pages through `connect_over_cdp` (open, search, click, screenshot).
4. Sites that need login are **logged in manually by a person at the browser, once**; the session is stored in the dedicated profile's cookies and survives browser restarts. The agent never handles any account password.

## Setup notes (using a Chromium-family browser as the example)

**Launch parameters**

```text
--remote-debugging-port=9223
--remote-debugging-address=127.0.0.1
--user-data-dir=<dedicated profile directory>
```

**Resident keepalive (the key pitfall)**: do not launch the browser directly from an SSH session — on Windows, when the SSH session ends it takes down the browser processes that session started with it (the Job object mechanism). The correct approach is to launch the browser with a **scheduled task** (triggered at logon, in the interactive session) or an equivalent resident mechanism, so it lives independently of any temporary session. On Linux/macOS, a systemd user service / launchd equivalent works.

**Tunnel forwarding**

```bash
ssh -L 9223:127.0.0.1:9223 <user>@<browser-host>
```

Open the tunnel only when you need to operate; closing the tunnel does not affect the browser itself or the tabs already open in it.

**Acceptance checklist**

1. CDP is reachable over an independent connection: `curl http://127.0.0.1:9223/json/version` returns the browser version.
2. With Playwright `connect_over_cdp("http://127.0.0.1:9223")`, open a public site, type into a search box once, and take a screenshot.
3. After closing the tunnel, the browser and its tabs are still there; reopening the tunnel lets you keep operating.
4. After a person manually logs in to a target site, the agent read-only opens the page and verifies the logged-in state is visible.

## Operating disciplines

- Read-only viewing (searching, opening, screenshotting, summarizing) can be executed directly.
- **Write operations** such as liking, commenting, following, publishing, and ordering, as well as any quota/credit-consuming generation, must be confirmed by the account owner first.
- Agent-type tools that execute code on the remote machine carry higher risk; confirm separately before running them.
- The login action is always performed by a person; during login the agent disconnects and does not touch credentials.
