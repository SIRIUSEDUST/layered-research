#!/usr/bin/env python3
"""YouTube helper for the layered-research skill: search + subtitle-to-text.

Zero third-party dependencies (Python standard library only). Requires the
yt-dlp binary (https://github.com/yt-dlp/yt-dlp), found via PATH, the
YTDLP_BIN environment variable, or --ytdlp.

Usage:
    python3 ytdlp_subs.py search "ai agent tutorial" [--limit 5]
    python3 ytdlp_subs.py subs <video-url> [--lang en] [--out transcript.txt]

Rules baked in:
- No account cookies are ever used; login-only / age-restricted videos are
  out of scope.
- If a video has no subtitles, the script says so plainly and exits non-zero
  instead of pretending the content was read.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile


def find_ytdlp(explicit=None):
    if explicit:
        return explicit
    env = os.environ.get("YTDLP_BIN")
    if env:
        return env
    return "yt-dlp"


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    return proc


def cmd_search(args):
    ytdlp = find_ytdlp(args.ytdlp)
    query = f"ytsearch{args.limit}:{args.query}"
    proc = run([ytdlp, "--flat-playlist",
                "--print", "%(id)s | %(title)s | %(channel)s | %(view_count)s views",
                query])
    if proc.returncode != 0:
        print(proc.stderr.strip(), file=sys.stderr)
        return 1
    print(proc.stdout.strip())
    return 0


def vtt_to_text(vtt):
    lines, seen = [], set()
    for raw in vtt.splitlines():
        ln = raw.strip()
        if (not ln or ln.startswith(("WEBVTT", "Kind:", "Language:"))
                or "-->" in ln or ln.isdigit()):
            continue
        ln = re.sub(r"<[^>]+>", "", ln).strip()
        if ln and ln not in seen:
            seen.add(ln)
            lines.append(ln)
    return "\n".join(lines)


def cmd_subs(args):
    ytdlp = find_ytdlp(args.ytdlp)
    with tempfile.TemporaryDirectory() as tmp:
        base = os.path.join(tmp, "subs")
        proc = run([ytdlp, "--skip-download", "--write-subs", "--write-auto-subs",
                    "--sub-langs", f"{args.lang}.*", "--sub-format", "vtt",
                    "-o", base + ".%(ext)s", args.url])
        files = [f for f in os.listdir(tmp) if f.endswith(".vtt")]
        if not files:
            print("NO_SUBTITLES: no subtitle file was downloaded for this video.",
                  file=sys.stderr)
            if proc.stderr:
                print(proc.stderr.strip()[-500:], file=sys.stderr)
            return 2
        # Prefer the shortest filename (usually the plain language track).
        files.sort(key=len)
        with open(os.path.join(tmp, files[0]), encoding="utf-8") as fh:
            text = vtt_to_text(fh.read())
    if not text:
        print("NO_SUBTITLES: subtitle track contained no text.", file=sys.stderr)
        return 2
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"Wrote {len(text.split())} words to {args.out}")
    else:
        print(text)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ytdlp", default=None,
                        help="Path to the yt-dlp binary (default: PATH / YTDLP_BIN)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search YouTube")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=5)
    p_search.set_defaults(fn=cmd_search)

    p_subs = sub.add_parser("subs", help="Download subtitles as plain text")
    p_subs.add_argument("url")
    p_subs.add_argument("--lang", default="en")
    p_subs.add_argument("--out", default=None)
    p_subs.set_defaults(fn=cmd_subs)

    args = parser.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
