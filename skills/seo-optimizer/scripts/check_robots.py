#!/usr/bin/env python3
"""Show which search and AI crawlers may fetch a URL, and which rule decides it.

    python check_robots.py https://example.com/blog/post
    python check_robots.py https://example.com/blog/post --file ./public/robots.txt
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from seolib import HttpFetcher, Robots, normalize_url, origin_of, use_utf8_output

# (robots.txt token, what blocking it affects)
CRAWLERS = [
    ("Googlebot", "search", "Google Search, including AI Overviews and AI Mode"),
    ("Bingbot", "search", "Bing Search and Copilot"),
    ("Applebot", "search", "Siri, Spotlight and Safari suggestions"),
    ("DuckDuckBot", "search", "DuckDuckGo"),
    ("YandexBot", "search", "Yandex Search"),
    ("OAI-SearchBot", "ai-search", "ChatGPT search results"),
    ("Claude-SearchBot", "ai-search", "Claude search results"),
    ("PerplexityBot", "ai-search", "Perplexity search results"),
    ("ChatGPT-User", "ai-user", "pages ChatGPT opens for a user (may ignore robots.txt)"),
    ("Claude-User", "ai-user", "pages Claude opens for a user"),
    ("Perplexity-User", "ai-user", "pages Perplexity opens for a user (may ignore robots.txt)"),
    ("GPTBot", "ai-training", "OpenAI model training"),
    ("ClaudeBot", "ai-training", "Anthropic model training"),
    ("Google-Extended", "ai-training", "Gemini training and grounding; no effect on Google Search"),
    ("Applebot-Extended", "ai-training", "Apple model training"),
    ("CCBot", "ai-training", "Common Crawl, used in many training sets"),
    ("Meta-ExternalAgent", "ai-training", "Meta AI training"),
    ("Bytespider", "ai-training", "ByteDance model training"),
]


def main(argv=None) -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--file", help="test a local robots.txt instead of the live one")
    parser.add_argument("--json", action="store_true", help="print machine-readable output")
    args = parser.parse_args(argv)

    url = normalize_url(args.url if "://" in args.url else f"https://{args.url}")
    if not url:
        parser.error("not a valid http(s) URL")
    note = ""
    if args.file:
        try:
            text = Path(args.file).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
            return 2
    else:
        response = HttpFetcher().fetch(origin_of(url) + "/robots.txt")
        if response.status == 0 or response.status >= 500 or response.status == 429:
            reason = response.error or f"HTTP {response.status}"
            print(f"error: robots.txt is unreachable ({reason}). Google may stop crawling the site.", file=sys.stderr)
            return 2
        text = response.text() if response.status == 200 else ""
        if response.status != 200:
            note = f"robots.txt returned HTTP {response.status}, so everything is allowed"
        elif response.is_html:
            note = "robots.txt is served as HTML; the site probably returns its app shell for unknown paths"

    robots = Robots(text)
    rows = []
    for token, group, purpose in CRAWLERS:
        allowed, rule = robots.match(token, url)
        rows.append(
            {
                "crawler": token,
                "category": group,
                "allowed": allowed,
                "rule": rule,
                "matched_group": robots.group_for(token),
                "affects": purpose,
            }
        )
    if args.json:
        print(json.dumps({"url": url, "note": note, "sitemaps": robots.sitemaps, "crawlers": rows}, indent=2))
        return 0
    print(f"robots.txt check for {url}")
    if note:
        print(f"Note: {note}")
    for row in rows:
        why = f"{row['rule']} (group {row['matched_group']})" if row["rule"] else "no matching rule"
        print(f"  {'ALLOW' if row['allowed'] else 'BLOCK'}  {row['crawler']:19}{row['category']:13}{why}")
    print("Sitemaps: " + (", ".join(robots.sitemaps) or "none declared"))
    for number, line in robots.unknown_lines:
        print(f"Line {number} is not a supported rule: {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
