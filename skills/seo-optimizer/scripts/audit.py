#!/usr/bin/env python3
"""Crawl a site, or read a static build folder, and report SEO problems.

    python audit.py https://example.com --max-pages 100
    python audit.py ./dist --base-url https://example.com
    python audit.py https://example.com --format json --output audit.json
    python audit.py ./dist --fail-on error          # for CI

Exit codes: 0 done, 1 findings at or above --fail-on, 2 the site could not be read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set
from urllib.parse import urlsplit

from seolib import (
    ROBOTS_TOKEN,
    DirectoryFetcher,
    HttpFetcher,
    Page,
    Response,
    Robots,
    host_of,
    normalize_url,
    origin_of,
    parse_sitemap,
    use_utf8_output,
)
from validate_schema import RETIRED, validate_block

SEVERITIES = ("error", "warning", "info")
MAX_SITEMAPS = 20

# id -> (severity, title, how to fix)
CHECKS = {
    # Access and indexing
    "robots-unreachable": ("error", "robots.txt cannot be fetched", "Return 200 or 404. On 5xx Google may stop crawling the whole site."),
    "robots-blocks-site": ("error", "robots.txt blocks Googlebot from the home page", "Remove the Disallow rule unless this is a staging site."),
    "robots-is-html": ("warning", "robots.txt returns an HTML page", "Serve a plain text file, or a 404 if you do not need one."),
    "robots-unsupported": ("info", "robots.txt has lines that crawlers ignore", "Remove them. In particular, noindex does not work in robots.txt."),
    "blocked-by-robots": ("warning", "Linked pages are blocked for Googlebot", "Fine for filters and carts. Unblock pages that should rank. Google cannot see a noindex on a blocked page."),
    "sitemap-missing": ("warning", "No XML sitemap found", "Publish one and declare it in robots.txt."),
    "sitemap-invalid": ("error", "Sitemap cannot be read", "Return a valid <urlset> or <sitemapindex> with status 200."),
    "sitemap-unreachable": ("warning", "Sitemap did not download during this audit", "Try again with a longer --timeout before treating it as broken."),
    "sitemap-undeclared": ("info", "Sitemap is not declared in robots.txt", "Add a line: Sitemap: https://your-domain/sitemap.xml"),
    "sitemap-bad-url": ("error", "Sitemap lists URLs that should not be indexed", "List only canonical, indexable URLs that return 200."),
    "http-not-redirected": ("error", "HTTP does not redirect to HTTPS", "Add a permanent redirect from http:// to https://."),
    "no-https": ("error", "Site is served over HTTP", "Install a certificate and redirect HTTP to HTTPS."),
    "host-duplicate": ("warning", "www and non-www both serve the site", "Pick one host and 301 the other to it."),
    "soft-404": ("warning", "Missing pages return 200", "Return a real 404 status for unknown URLs."),
    "page-error": ("error", "Pages return an error", "Restore the page, redirect it to a close match, or remove links to it."),
    "broken-link": ("error", "Internal links point to broken pages", "Update or remove the link."),
    "redirect-chain": ("warning", "Redirect chains", "Point the first URL straight at the final one."),
    "redirected-link": ("info", "Internal links go through a redirect", "Link to the final URL."),
    "noindex": ("warning", "Pages are set to noindex", "Remove noindex from any page that should appear in search."),
    "nosnippet": ("warning", "Snippets are disabled", "nosnippet and max-snippet:0 also remove the page from AI Overviews."),
    "orphan": ("warning", "Pages have no internal links", "Link to them from a relevant page. Sitemaps do not replace links."),
    # Canonical and hreflang
    "canonical-missing": ("info", "No canonical tag", "Add a self-referencing canonical with an absolute URL."),
    "canonical-multiple": ("error", "Several different canonical tags", "Keep one. Google may ignore all of them."),
    "canonical-relative": ("warning", "Canonical is not an absolute URL", "Use the full https:// URL."),
    "canonical-offsite": ("warning", "Canonical points to another host", "Correct only for syndicated content. Check that it is intended."),
    "canonical-to-home": ("error", "Canonical points to the home page", "Usually a tag hard-coded in a shared layout. It asks Google to drop the page. Use the page's own URL."),
    "canonical-elsewhere": ("info", "Canonical points to another page", "Correct for duplicates. Otherwise use the page's own URL."),
    "canonical-broken": ("error", "Canonical points to a page that cannot be indexed", "Point it at an indexable URL that returns 200."),
    "hreflang-invalid": ("error", "Invalid hreflang codes", "Use ISO 639-1 plus optional ISO 3166-1, such as en-GB. UK is not a valid region."),
    "hreflang-no-self": ("warning", "hreflang set does not include the page itself", "Every page must list itself and all its alternates."),
    "hreflang-no-return": ("error", "hreflang alternates do not link back", "Add the return link, or Google ignores the pair."),
    # On-page
    "title-missing": ("error", "No title", "Write a unique, descriptive <title>."),
    "title-multiple": ("warning", "Several <title> tags", "Keep one."),
    "title-long": ("info", "Title may be cut off (over 60 characters)", "Put the key words first. Length itself is not a ranking factor."),
    "title-duplicate": ("warning", "Several pages share a title", "Make each title describe its own page."),
    "description-missing": ("warning", "No meta description", "Summarize the page in one or two sentences."),
    "description-long": ("info", "Meta description may be cut off (over 160 characters)", "Put the main point first."),
    "description-duplicate": ("info", "Several pages share a meta description", "Write one per page, or leave it out."),
    "h1-missing": ("warning", "No H1", "Add one visible main heading."),
    "h1-multiple": ("info", "Several H1 headings", "Allowed by Google. One main heading is clearer for readers."),
    "lang-missing": ("info", "No lang attribute on <html>", "Add it for screen readers and browsers. Google does not use it."),
    "viewport-missing": ("error", "No viewport meta tag", 'Add <meta name="viewport" content="width=device-width, initial-scale=1">.'),
    "js-shell": ("warning", "Almost no text without JavaScript", "Render on the server or prerender. Most AI crawlers do not run JavaScript."),
    "thin-content": ("info", "Very little text (under 100 words)", "Check that the page answers its query. There is no minimum word count."),
    "alt-missing": ("warning", "Images have no alt attribute", 'Describe the image, or use alt="" if it is decorative.'),
    "img-no-dimensions": ("info", "Images have no width and height", "Set both to prevent layout shift."),
    "og-missing": ("info", "Open Graph tags are incomplete", "Add og:title, og:description and og:image for link previews."),
    "link-no-text": ("warning", "Internal links have no text", "Add text, or alt text for a linked image."),
    "mixed-content": ("warning", "HTTPS pages load HTTP resources", "Load every resource over HTTPS."),
    "slow-response": ("info", "Slow server response (over 0.8 s)", "Cache HTML or use a CDN. Confirm with core_web_vitals.py."),
    # Structured data
    "schema-invalid": ("error", "Structured data has errors", "Fix it, then confirm with Google's Rich Results Test."),
    "schema-retired": ("info", "Structured data for a retired rich result", "Harmless. Do not expect a rich result from it."),
}

LANGUAGE = re.compile(r"[a-z]{2}(-[a-z]{4})?(-(?:[a-z]{2}|\d{3}))?|x-default", re.I)
# Country codes often used by mistake as languages, and regions that do not exist.
WRONG_LANGUAGES = {"jp", "cn", "ua", "gr", "dk", "cz", "us"}
WRONG_REGIONS = {"uk", "eu"}


@dataclass
class Record:
    """What the audit knows about one URL."""

    url: str
    response: Response
    page: Optional[Page] = None
    directives: Set[str] = field(default_factory=set)
    canonical: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.response.status == 200 and not self.response.chain

    @property
    def indexable(self) -> bool:
        return self.ok and "noindex" not in self.directives


class Audit:
    def __init__(self, fetcher, start: str, max_pages: int, workers: int, ignore_robots: bool = False):
        self.fetcher = fetcher
        self.start = start
        self.host = host_of(start)
        self.max_pages = max_pages
        self.workers = workers
        self.ignore_robots = ignore_robots
        self.robots = Robots()
        self.records: Dict[str, Record] = {}
        self.blocked: Set[str] = set()
        self.inlinks: Dict[str, Set[str]] = defaultdict(set)
        self.sitemap_urls: Set[str] = set()
        self.findings: Dict[str, Dict[str, str]] = defaultdict(dict)  # id -> url -> detail
        self.complete = False

    def add(self, check: str, url: str, detail: str = "") -> None:
        assert check in CHECKS, check
        self.findings[check].setdefault(url, detail)

    def resolve(self, href: str, base: str) -> Optional[str]:
        """Absolute URL for a link. In a folder, /about and /about.html are one page."""
        url = normalize_url(href, base)
        return self.fetcher.alias(url) if url else None

    # ------------------------------------------------------------------ run

    def run(self) -> None:
        self._read_robots()
        self._read_sitemaps()
        self._crawl()
        if self.start in self.records and not self.fetcher.is_local:
            self._check_server()
        for record in self.records.values():
            self._check_response(record)
            if record.page and record.ok:
                self._check_page(record)
        self._check_site()

    def _read_robots(self) -> None:
        url = origin_of(self.start) + "/robots.txt"
        response = self.fetcher.fetch(url)
        if response.status == 0 or response.status >= 500 or response.status == 429:
            self.add("robots-unreachable", url, response.error or f"HTTP {response.status}")
        elif response.status == 200 and response.is_html:
            self.add("robots-is-html", url)
        elif response.status == 200:
            self.robots = Robots(response.text())
            for number, line in self.robots.unknown_lines:
                self.add("robots-unsupported", url, f"line {number}: {line}")
        delay = self.robots.delays.get(self.robots.group_for(ROBOTS_TOKEN), 0)
        if delay and not self.fetcher.is_local and not self.ignore_robots:
            self.fetcher.delay = max(self.fetcher.delay, delay)
            self.workers = 1
            print(f"note: robots.txt asks for {delay:g} s between requests; crawling slowly", file=sys.stderr)
        allowed, rule = self.robots.match("Googlebot", self.start)
        if not allowed:
            self.add("robots-blocks-site", self.start, rule)

    def _same_site(self, url: str) -> bool:
        """True for the same host or a sibling subdomain."""
        ours, theirs = urlsplit(self.start).hostname or "", urlsplit(url).hostname or ""
        parent = ours[4:] if ours.startswith("www.") else ours
        return host_of(url) == self.host or ("." in parent and theirs.endswith("." + parent)) or theirs == parent

    def _read_sitemaps(self) -> None:
        declared = [u for u in (normalize_url(s, self.start) for s in self.robots.sitemaps) if u]
        queue = list(declared) or [origin_of(self.start) + "/sitemap.xml", origin_of(self.start) + "/sitemap_index.xml"]
        seen: Set[str] = set()
        found = False
        while queue and len(seen) < MAX_SITEMAPS:
            url = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            if not self._same_site(url):  # do not let a site send requests elsewhere
                found = True
                print(f"note: skipped a sitemap on another site: {url}", file=sys.stderr)
                continue
            response = self.fetcher.fetch(url, same_host_only=True)
            kind, entries = parse_sitemap(response.body) if response.status == 200 else ("", [])
            if response.status == 0:
                self.add("sitemap-unreachable", url, response.error)
                found = True
                continue
            if not kind:
                if declared or (response.status == 200 and not response.is_html):
                    self.add("sitemap-invalid", url, response.error or f"HTTP {response.status}, {response.content_type}")
                    found = True
                continue
            found = True
            if not declared:
                self.add("sitemap-undeclared", url)
                queue = []
            for loc, _ in entries:
                target = self.resolve(loc, url)
                if target and kind == "sitemapindex":
                    queue.append(target)
                elif target:
                    self.sitemap_urls.add(target)
        if not found:
            self.add("sitemap-missing", origin_of(self.start) + "/")

    def _crawl(self) -> None:
        seeds = [self.start]
        if self.fetcher.is_local:
            seeds += self.fetcher.page_urls()
        seeds += sorted(u for u in self.sitemap_urls if host_of(u) == self.host)
        queue = list(dict.fromkeys(seeds))
        queued = set(queue)
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            while queue and len(self.records) < self.max_pages:
                batch: List[str] = []
                while queue and len(batch) < min(self.workers * 4, self.max_pages - len(self.records)):
                    url = queue.pop(0)
                    if not self.ignore_robots and not self.robots.allowed(ROBOTS_TOKEN, url):
                        self.blocked.add(url)
                    else:
                        batch.append(url)
                for response in pool.map(lambda u: self.fetcher.fetch(u, same_host_only=True), batch):
                    for target in self._store(response):
                        if target not in queued:
                            queued.add(target)
                            queue.append(target)
        self.complete = not queue

    def _store(self, response: Response) -> List[str]:
        """Save a response and return the internal URLs it leads to."""
        record = Record(response.url, response)
        self.records[response.url] = record
        header = response.headers.get("x-robots-tag", "")
        if response.chain:
            final = response.final_url
            if host_of(final) != self.host:
                return []
            self.inlinks[final].add(response.url)
            return [final]
        if response.status != 200 or not response.is_html:
            return []
        page = Page(response.text(), response.url)
        record.page = page
        record.directives = page.robots_directives(header)
        if page.canonicals:
            record.canonical = self.resolve(page.canonicals[0], page.base)
        targets = []
        for link in page.links:
            target = self.resolve(link.href, page.base)
            if not target or host_of(target) != self.host:
                continue
            if target != response.url:
                self.inlinks[target].add(response.url)
            targets.append(target)
        return targets

    # --------------------------------------------------------------- checks

    def _check_server(self) -> None:
        parts = urlsplit(self.start)
        if parts.hostname in ("localhost", "127.0.0.1", "::1"):
            pass
        elif parts.scheme == "http":
            self.add("no-https", self.start)
        elif not parts.port:
            insecure = self.fetcher.fetch(f"http://{parts.netloc}/")
            if insecure.status == 200 and insecure.final_url.startswith("http://"):
                self.add("http-not-redirected", f"http://{parts.netloc}/")
            bare = parts.netloc[4:] if parts.netloc.startswith("www.") else None
            twin = bare or (f"www.{parts.netloc}" if parts.netloc.count(".") == 1 else None)
            if twin:
                other = self.fetcher.fetch(f"https://{twin}/")
                if other.status == 200 and host_of(other.final_url) == twin:
                    self.add("host-duplicate", f"https://{twin}/")
        probe = origin_of(self.start) + "/seo-optimizer-missing-page-check"
        missing = self.fetcher.fetch(probe)
        if missing.status == 200:
            self.add("soft-404", probe, "redirected to " + missing.final_url if missing.chain else "")

    def _check_response(self, record: Record) -> None:
        response, url = record.response, record.url
        if response.status == 0 or response.status >= 400:
            reason = response.error or f"HTTP {response.status}"
            sources = sorted(self.inlinks.get(url, ()))
            self.add("page-error", url, reason)
            for source in sources[:20]:
                if self.records[source].page:
                    self.add("broken-link", f"{source} -> {url}", reason)
        elif len(response.chain) > 1:
            hops = " -> ".join([hop for hop, _ in response.chain] + [response.final_url])
            self.add("redirect-chain", url, hops)
        if response.chain and any(self.records[s].page for s in self.inlinks.get(url, ())):
            self.add("redirected-link", url, f"{response.chain[0][1]} to {response.final_url}")

    def _check_page(self, record: Record) -> None:
        page, url = record.page, record.url
        assert page is not None
        if "noindex" in record.directives:
            self.add("noindex", url)
            return  # other advice is moot for a page kept out of search
        if record.directives & {"nosnippet", "max-snippet:0"}:
            self.add("nosnippet", url)

        # A page that names another URL as canonical is judged through that URL.
        self._check_canonical(record)
        self._check_hreflang(record)
        self._check_schema(record)

        if not page.titles or not page.titles[0]:
            self.add("title-missing", url)
        elif len(page.titles[0]) > 60:
            self.add("title-long", url, f"{len(page.titles[0])} characters")
        if len(page.titles) > 1:
            self.add("title-multiple", url, f"{len(page.titles)} tags")
        description = page.meta("description")
        if not description:
            self.add("description-missing", url)
        elif len(description) > 160:
            self.add("description-long", url, f"{len(description)} characters")
        h1 = [text for level, text in page.headings if level == 1]
        if not h1:
            self.add("h1-missing", url)
        elif len(h1) > 1:
            self.add("h1-multiple", url, f"{len(h1)} headings")
        if not page.lang:
            self.add("lang-missing", url)
        if page.meta("viewport") is None:
            self.add("viewport-missing", url)
        if page.word_count < 50 and page.script_count:
            self.add("js-shell", url, f"{page.word_count} words in the HTML")
        elif page.word_count < 100:
            self.add("thin-content", url, f"{page.word_count} words")

        no_alt = [img.get("src", "")[:80] for img in page.images if "alt" not in img]
        if no_alt:
            self.add("alt-missing", url, f"{len(no_alt)} of {len(page.images)}, first: {no_alt[0]}")
        unsized = [img for img in page.images if not (img.get("width") and img.get("height"))]
        if unsized:
            self.add("img-no-dimensions", url, f"{len(unsized)} of {len(page.images)}; ignore if CSS reserves the space")
        absent = [tag for tag in ("og:title", "og:description", "og:image") if not page.meta(tag)]
        if absent:
            self.add("og-missing", url, "missing " + ", ".join(absent))
        silent = [
            link.href
            for link in page.links
            if not link.text and host_of(normalize_url(link.href, page.base) or "") == self.host
        ]
        if silent:
            self.add("link-no-text", url, f"{len(silent)}, first: {silent[0][:80]}")
        if url.startswith("https://"):
            insecure = [r for r in page.resources if r.lower().startswith("http://")]
            if insecure:
                self.add("mixed-content", url, f"{len(insecure)}, first: {insecure[0][:80]}")
        if record.response.seconds > 0.8:
            self.add("slow-response", url, f"{record.response.seconds:.1f} s")

    def _check_canonical(self, record: Record) -> None:
        page, url = record.page, record.url
        assert page is not None
        if not page.canonicals:
            self.add("canonical-missing", url)
            return
        if len({self.resolve(c, page.base) for c in page.canonicals}) > 1:
            self.add("canonical-multiple", url, ", ".join(page.canonicals[:3]))
        if not re.match(r"https?://", page.canonicals[0], re.I):
            self.add("canonical-relative", url, page.canonicals[0] or "(empty)")
        target = record.canonical
        if not target or target == url:
            return
        if host_of(target) != self.host:
            self.add("canonical-offsite", url, target)
        elif target in self.records and not self.records[target].indexable:
            other = self.records[target]
            reason = (
                "redirects" if other.response.chain
                else "noindex" if other.response.status == 200
                else f"HTTP {other.response.status}"
            )
            self.add("canonical-broken", url, f"{target} ({reason})")
        elif target == self.start and urlsplit(url).path not in ("/", "/index.html", "/index.php"):
            self.add("canonical-to-home", url, target)
        else:
            self.add("canonical-elsewhere", url, target)

    def _check_hreflang(self, record: Record) -> None:
        page, url = record.page, record.url
        assert page is not None
        if not page.hreflangs:
            return
        targets = set()
        for code, href in page.hreflangs:
            parts = code.lower().split("-")
            wrong_region = len(parts) > 1 and code.lower() != "x-default" and parts[-1] in WRONG_REGIONS
            if not LANGUAGE.fullmatch(code) or parts[0] in WRONG_LANGUAGES or wrong_region:
                self.add("hreflang-invalid", url, code)
            target = self.resolve(href, page.base)
            if target:
                targets.add(target)
        if url not in targets:
            self.add("hreflang-no-self", url)
        for target in sorted(targets - {url}):
            other = self.records.get(target)
            if other and other.page and other.ok:
                back = {self.resolve(href, other.page.base) for _, href in other.page.hreflangs}
                if url not in back:
                    self.add("hreflang-no-return", f"{url} -> {target}")

    def _check_schema(self, record: Record) -> None:
        assert record.page is not None
        problems, retired = [], set()
        for raw in record.page.json_ld:
            types, issues = validate_block(raw)
            problems += [f"{issue.path}: {issue.message}" for issue in issues if issue.severity == "error"]
            retired |= set(types) & set(RETIRED)
        if problems:
            more = f" (+{len(problems) - 1} more)" if len(problems) > 1 else ""
            self.add("schema-invalid", record.url, problems[0] + more)
        if retired:
            self.add("schema-retired", record.url, ", ".join(sorted(retired)))

    def _check_site(self) -> None:
        for check, read in (
            ("title-duplicate", lambda p: p.titles[0] if p.titles else ""),
            ("description-duplicate", lambda p: p.meta("description") or ""),
        ):
            groups = defaultdict(list)
            for url, record in self.records.items():
                canonical_here = record.canonical in (None, url)
                if record.page and record.indexable and canonical_here and read(record.page):
                    groups[read(record.page)].append(url)
            for value, urls in groups.items():
                if len(urls) > 1:
                    for url in urls:
                        self.add(check, url, f'"{value[:70]}" on {len(urls)} pages')

        for url in sorted(self.sitemap_urls):
            record = self.records.get(url)
            if host_of(url) != self.host:
                self.add("sitemap-bad-url", url, "different host")
            elif not self.robots.allowed("Googlebot", url):
                self.add("sitemap-bad-url", url, "blocked by robots.txt")
            elif record is None:
                continue
            elif record.response.chain:
                self.add("sitemap-bad-url", url, f"redirects to {record.response.final_url}")
            elif not record.ok:
                self.add("sitemap-bad-url", url, record.response.error or f"HTTP {record.response.status}")
            elif "noindex" in record.directives:
                self.add("sitemap-bad-url", url, "noindex")
            elif record.canonical and record.canonical != url:
                self.add("sitemap-bad-url", url, f"canonical is {record.canonical}")

        if self.complete:  # with a partial crawl, "no links found" would be a guess
            for url, record in self.records.items():
                if url != self.start and record.page and record.indexable and not self.inlinks.get(url):
                    self.add("orphan", url)
        for url in self.blocked | set(self.records):
            allowed, rule = self.robots.match("Googlebot", url)
            if not allowed and url != self.start and self.inlinks.get(url):
                self.add("blocked-by-robots", url, rule)

    # --------------------------------------------------------------- output

    def result(self) -> dict:
        order = {name: index for index, name in enumerate(SEVERITIES)}
        findings = []
        for check, places in self.findings.items():
            severity, title, fix = CHECKS[check]
            findings.append(
                {
                    "id": check,
                    "severity": severity,
                    "title": title,
                    "fix": fix,
                    "count": len(places),
                    "items": [{"url": url, "detail": detail} for url, detail in sorted(places.items())],
                }
            )
        findings.sort(key=lambda f: (order[f["severity"]], -f["count"], f["id"]))
        totals = Counter(f["severity"] for f in findings)
        return {
            "start_url": self.start,
            "urls_checked": len(self.records),
            "html_pages": sum(1 for r in self.records.values() if r.page),
            "indexable_pages": sum(1 for r in self.records.values() if r.page and r.indexable),
            "sitemap_urls": len(self.sitemap_urls),
            "crawl_complete": self.complete,
            "totals": {name: totals.get(name, 0) for name in SEVERITIES},
            "findings": findings,
        }


def to_markdown(result: dict, limit: int = 10) -> str:
    def cell(value) -> str:
        return " ".join(str(value).split()).replace("|", "\\|").replace("`", "'")

    totals = result["totals"]
    lines = [
        f"# SEO audit: {result['start_url']}",
        "",
        f"Checked {result['urls_checked']} URLs: {result['html_pages']} HTML pages, "
        f"{result['indexable_pages']} indexable. The sitemap lists {result['sitemap_urls']} URLs.",
    ]
    if not result["crawl_complete"]:
        lines += ["", "**Partial crawl.** The page limit was reached. Raise --max-pages for full coverage."]
    lines += [
        "",
        f"Distinct problems: **{totals['error']}** errors, **{totals['warning']}** warnings, "
        f"**{totals['info']}** notes.",
    ]
    for severity, heading in zip(SEVERITIES, ("Errors", "Warnings", "Notes")):
        group = [f for f in result["findings"] if f["severity"] == severity]
        if not group:
            continue
        lines += ["", f"## {heading}"]
        for finding in group:
            lines += [
                "",
                f"### {finding['title']} ({finding['count']})",
                "",
                f"`{finding['id']}` - {finding['fix']}",
                "",
            ]
            for item in finding["items"][:limit]:
                detail = f" - {cell(item['detail'])}" if item["detail"] else ""
                lines.append(f"- `{cell(item['url'])}`{detail}")
            if finding["count"] > limit:
                lines.append(f"- ... and {finding['count'] - limit} more (use --format json for all)")
    return "\n".join(lines) + "\n"


def infer_base_url(root: Path) -> str:
    """Use the home page's canonical host, so absolute links in the build resolve."""
    index = root / "index.html"
    if index.is_file():
        page = Page(index.read_text(encoding="utf-8", errors="replace"), "https://example.com/")
        for candidate in page.canonicals + [page.meta("og:url") or ""]:
            if re.match(r"https?://", candidate) and normalize_url(candidate):
                return origin_of(candidate) + "/"
    return "https://example.com/"


def main(argv=None) -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="site URL or static build folder")
    parser.add_argument("--base-url", help="production URL, for a folder (default: read from the home page)")
    parser.add_argument("--max-pages", type=int, default=50)
    parser.add_argument("--workers", type=int, default=4, help="parallel requests (default 4)")
    parser.add_argument("--delay", type=float, default=0.0, help="seconds to wait before each request")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--ignore-robots", action="store_true", help="only for a site you own, such as staging")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", help="write the report to a file")
    parser.add_argument("--fail-on", choices=SEVERITIES, help="exit 1 if there is a finding this severe or worse")
    args = parser.parse_args(argv)
    if args.max_pages < 1 or args.workers < 1:
        parser.error("--max-pages and --workers must be at least 1")

    folder = Path(args.target)
    if folder.is_dir():
        start = normalize_url(args.base_url or infer_base_url(folder))
        if not start:
            parser.error("--base-url must be an http(s) URL")
        fetcher = DirectoryFetcher(folder, start)
        if not fetcher.page_urls():
            print(f"error: no HTML files in {folder}. Build the site first.", file=sys.stderr)
            return 2
    else:
        fetcher = HttpFetcher(args.timeout, args.delay)
        start = normalize_url(args.target if "://" in args.target else f"https://{args.target}")
        if not start:
            parser.error("not a folder or a valid http(s) URL")
        first = fetcher.fetch(start)
        if first.status != 200:
            print(f"error: {start} returned {first.error or f'HTTP {first.status}'}", file=sys.stderr)
            return 2
        start = first.final_url  # follow example.com -> www.example.com

    audit = Audit(fetcher, start, args.max_pages, args.workers, args.ignore_robots)
    audit.run()
    if not audit.records:
        print("error: robots.txt blocks this audit. If you own the site, add --ignore-robots.", file=sys.stderr)
        return 2
    result = audit.result()
    report = json.dumps(result, indent=2, ensure_ascii=False) + "\n" if args.format == "json" else to_markdown(result)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(report, end="")
    if args.fail_on:
        worst = SEVERITIES[: SEVERITIES.index(args.fail_on) + 1]
        return int(any(result["totals"][name] for name in worst))
    return 0


if __name__ == "__main__":
    sys.exit(main())
