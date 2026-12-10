#!/usr/bin/env python3
"""Academic search line: query Semantic Scholar + Crossref with no API key.

Zero third-party dependencies (Python standard library only).

Usage:
    python3 academic_search.py search "deception judgments meta-analysis" [--limit 5] [--json]
    python3 academic_search.py doi 10.1111/j.1467-9280.2008.02127.x [--json]

Politeness rules baked in:
- Descriptive User-Agent with a mailto placeholder (Crossref polite pool).
- A pause between requests.
- Semantic Scholar without a key is rate limited. On HTTP 429 the script
  reports it plainly and stops calling that API. It never retries in a loop
  and never fabricates a result to fill the gap.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "academic-search-skill/1.0 (mailto:research@example.com)"
TIMEOUT = 25
PAUSE_SECONDS = 1.0

S2_BASE = "https://api.semanticscholar.org/graph/v1"
S2_FIELDS = "title,abstract,year,authors,venue,externalIds,citationCount,openAccessPdf"
CROSSREF_BASE = "https://api.crossref.org"


class RateLimited(Exception):
    """Raised on HTTP 429 so the caller can stop, not retry."""


class LookupFailed(Exception):
    """Raised when a source cannot answer (network error, 404, bad JSON)."""


def http_get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RateLimited(f"HTTP 429 from {urllib.parse.urlparse(url).netloc}")
        raise LookupFailed(f"HTTP {e.code} from {urllib.parse.urlparse(url).netloc}")
    except urllib.error.URLError as e:
        raise LookupFailed(f"network error: {e.reason}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise LookupFailed("response was not valid JSON")


def clean_abstract(text):
    if not text:
        return None
    # Crossref abstracts often arrive as JATS XML. Strip the tags.
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip() or None


def crossref_year(item):
    for key in ("published", "published-print", "published-online", "issued", "created"):
        block = item.get(key) or {}
        parts = block.get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            return parts[0][0]
    return None


def crossref_authors(item):
    names = []
    for a in item.get("author") or []:
        name = " ".join(p for p in (a.get("given"), a.get("family")) if p).strip()
        if name:
            names.append(name)
    return names


def normalize_s2(paper, source="semantic-scholar"):
    ext = paper.get("externalIds") or {}
    oa = paper.get("openAccessPdf") or {}
    return {
        "source": source,
        "title": paper.get("title"),
        "authors": [a.get("name") for a in (paper.get("authors") or []) if a.get("name")],
        "year": paper.get("year"),
        "venue": paper.get("venue") or None,
        "doi": ext.get("DOI"),
        "abstract": clean_abstract(paper.get("abstract")),
        "citation_count": paper.get("citationCount"),
        "oa_url": oa.get("url") or None,
    }


def normalize_crossref(item, source="crossref"):
    titles = item.get("title") or []
    venues = item.get("container-title") or []
    return {
        "source": source,
        "title": titles[0] if titles else None,
        "authors": crossref_authors(item),
        "year": crossref_year(item),
        "venue": venues[0] if venues else None,
        "doi": item.get("DOI"),
        "abstract": clean_abstract(item.get("abstract")),
        "citation_count": item.get("is-referenced-by-count"),
        "oa_url": None,
    }


def search_semantic_scholar(query, limit):
    params = urllib.parse.urlencode({"query": query, "limit": limit, "fields": S2_FIELDS})
    data = http_get_json(f"{S2_BASE}/paper/search?{params}")
    return [normalize_s2(p) for p in (data.get("data") or [])]


def search_crossref(query, limit):
    params = urllib.parse.urlencode({"query": query, "rows": limit})
    data = http_get_json(f"{CROSSREF_BASE}/works?{params}")
    items = ((data.get("message") or {}).get("items")) or []
    return [normalize_crossref(it) for it in items]


def doi_semantic_scholar(doi):
    quoted = urllib.parse.quote(doi, safe="")
    fields = urllib.parse.urlencode({"fields": S2_FIELDS})
    data = http_get_json(f"{S2_BASE}/paper/DOI:{quoted}?{fields}")
    return normalize_s2(data)


def doi_crossref(doi):
    quoted = urllib.parse.quote(doi, safe="")
    data = http_get_json(f"{CROSSREF_BASE}/works/{quoted}")
    return normalize_crossref((data.get("message") or {}))


def collect(call_pairs):
    """Run (label, callable) pairs with a pause between them.

    Returns (results, notes). A 429 stops that source for this run and is
    reported in notes. A failed lookup is reported, never hidden.
    """
    results, notes = [], []
    for i, (label, fn) in enumerate(call_pairs):
        if i:
            time.sleep(PAUSE_SECONDS)
        try:
            out = fn()
            results.extend(out if isinstance(out, list) else [out])
        except RateLimited:
            notes.append(
                f"{label}: rate limited (HTTP 429). Stopped calling this source "
                "for this run. Wait a few minutes and try again, or rely on the "
                "other source's results above."
            )
        except LookupFailed as e:
            notes.append(f"{label}: lookup failed ({e}). No result from this source.")
    return results, notes


def print_text(results, notes):
    if not results:
        print("No results from either source.")
    for r in results:
        print(f"[{r['source']}] {r['title'] or '(no title)'}")
        if r["authors"]:
            print(f"  Authors: {', '.join(r['authors'])}")
        meta = []
        if r["year"]:
            meta.append(str(r["year"]))
        if r["venue"]:
            meta.append(r["venue"])
        if r["doi"]:
            meta.append(f"DOI: {r['doi']}")
        if meta:
            print(f"  {' | '.join(meta)}")
        if r["citation_count"] is not None:
            print(f"  Citations: {r['citation_count']}")
        if r["oa_url"]:
            print(f"  Open access: {r['oa_url']}")
        if r["abstract"]:
            print(f"  Abstract: {r['abstract']}")
        else:
            print("  Abstract: (none provided by this source)")
        print()
    for n in notes:
        print(f"NOTE: {n}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Search Semantic Scholar and Crossref (no API key needed)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="keyword search in both sources")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=5,
                          help="max results per source (default 5)")
    p_search.add_argument("--json", action="store_true", help="output JSON")

    p_doi = sub.add_parser("doi", help="look up one paper by DOI in both sources")
    p_doi.add_argument("doi")
    p_doi.add_argument("--json", action="store_true", help="output JSON")

    args = parser.parse_args(argv)

    if args.command == "search":
        results, notes = collect([
            ("semantic-scholar", lambda: search_semantic_scholar(args.query, args.limit)),
            ("crossref", lambda: search_crossref(args.query, args.limit)),
        ])
    else:
        doi = args.doi.strip()
        # Accept a bare DOI or a doi.org URL.
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
        results, notes = collect([
            ("semantic-scholar", lambda: doi_semantic_scholar(doi)),
            ("crossref", lambda: doi_crossref(doi)),
        ])

    if args.json:
        print(json.dumps({"results": results, "notes": notes},
                         ensure_ascii=False, indent=2))
    else:
        print_text(results, notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
