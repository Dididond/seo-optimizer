"""Shared building blocks for the seo-optimizer scripts. Standard library only."""

from __future__ import annotations

import re
import ssl
import sys
import time
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit

ROBOTS_TOKEN = "seo-optimizer"
USER_AGENT = "Mozilla/5.0 (compatible; seo-optimizer/1.0)"
MAX_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 10


def use_utf8_output() -> None:
    """Windows consoles often default to a legacy code page and crash on UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


# --------------------------------------------------------------------------- URLs


def normalize_url(url: str, base: str = "") -> Optional[str]:
    """Return an absolute http(s) URL without a fragment, or None if it is not one."""
    try:
        absolute = urljoin(base, url.strip()) if base else url.strip()
        parts = urlsplit(absolute)
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not parts.hostname:
        return None
    host = parts.hostname.lower()
    if ":" in host:  # IPv6 literal
        host = f"[{host}]"
    if port and (scheme, port) not in (("http", 80), ("https", 443)):
        host = f"{host}:{port}"
    path = quote(parts.path or "/", safe="/%:@!$&'()*+,;=~-._")
    query = quote(parts.query, safe="/%:@!$&'()*+,;=~-._?[]")
    return urlunsplit((scheme, host, path, query, ""))


def host_of(url: str) -> str:
    return urlsplit(url).netloc


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


# ----------------------------------------------------------------------- Fetching


@dataclass
class Response:
    url: str  # the URL that was requested
    final_url: str
    status: int  # 0 means the request failed; see `error`
    headers: Dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    chain: List[Tuple[str, int]] = field(default_factory=list)  # redirect hops
    seconds: float = 0.0  # time to response headers of the last hop
    error: str = ""

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "").split(";")[0].strip().lower()

    @property
    def is_html(self) -> bool:
        return self.content_type in ("text/html", "application/xhtml+xml")

    def text(self) -> str:
        match = re.search(r"charset=[\"']?([\w-]+)", self.headers.get("content-type", ""), re.I)
        if not match:
            head = self.body[:2048].decode("ascii", "ignore")
            match = re.search(r"<meta[^>]+charset=[\"']?([\w-]+)", head, re.I)
        try:
            return self.body.decode(match.group(1) if match else "utf-8", "replace")
        except LookupError:
            return self.body.decode("utf-8", "replace")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _decompress(body: bytes, encoding: str) -> bytes:
    """Decompress with a size cap, so a tiny response cannot expand without limit."""
    wbits = {"gzip": 31, "x-gzip": 31, "deflate": 15}.get(encoding.strip().lower())
    if wbits is None:
        return body
    for bits in (wbits, -15):
        try:
            return zlib.decompressobj(bits).decompress(body, MAX_BYTES)
        except zlib.error:
            continue
    return body


class HttpFetcher:
    """Fetches over HTTP and records every redirect hop."""

    is_local = False

    def __init__(self, timeout: float = 15.0, delay: float = 0.0):
        self.timeout = timeout
        self.delay = delay
        self._opener = urllib.request.build_opener(
            _NoRedirect, urllib.request.HTTPSHandler(context=ssl.create_default_context())
        )

    def alias(self, url: str) -> str:
        return url

    def fetch(self, url: str, same_host_only: bool = False) -> Response:
        """Fetch `url`. With `same_host_only`, stop at a redirect that leaves the host."""
        chain: List[Tuple[str, int]] = []
        current = url
        while True:
            if self.delay:
                time.sleep(self.delay)
            request = urllib.request.Request(
                current,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Encoding": "gzip, deflate",
                },
            )
            started = time.monotonic()
            try:
                try:
                    raw = self._opener.open(request, timeout=self.timeout)
                except urllib.error.HTTPError as exc:  # 3xx, 4xx and 5xx land here
                    raw = exc
                with raw:
                    seconds = time.monotonic() - started
                    status = raw.status if hasattr(raw, "status") else raw.code
                    headers: Dict[str, str] = {}
                    for key, value in raw.headers.items():
                        key = key.lower()
                        headers[key] = f"{headers[key]}, {value}" if key in headers else value
                    location = headers.get("location")
                    if status in (301, 302, 303, 307, 308) and location:
                        chain.append((current, status))
                        target = normalize_url(location, current)
                        if target is None:
                            return Response(url, current, status, headers, b"", chain, seconds)
                        if len(chain) > MAX_REDIRECTS or target in [hop for hop, _ in chain]:
                            return Response(url, target, 0, headers, b"", chain, seconds, "redirect loop")
                        if same_host_only and host_of(target) != host_of(url):
                            return Response(url, target, status, headers, b"", chain, seconds)
                        current = target
                        continue
                    body = raw.read(MAX_BYTES)
                body = _decompress(body, headers.get("content-encoding", ""))
                return Response(url, current, status, headers, body, chain, seconds)
            except (OSError, ValueError, urllib.error.URLError) as exc:
                reason = getattr(exc, "reason", None) or exc
                return Response(url, current, 0, {}, b"", chain, 0.0, str(reason))
            except Exception as exc:  # http.client raises its own family of errors
                return Response(url, current, 0, {}, b"", chain, 0.0, f"{type(exc).__name__}: {exc}")


class DirectoryFetcher:
    """Serves a static build directory as if it were a site."""

    is_local = True
    TYPES = {
        ".html": "text/html",
        ".htm": "text/html",
        ".xml": "application/xml",
        ".txt": "text/plain",
        ".gz": "application/gzip",
    }

    def __init__(self, root: Path, base_url: str):
        self.root = root.resolve()
        self.base_url = base_url

    def _resolve(self, url: str) -> Optional[Path]:
        relative = unquote(urlsplit(url).path).lstrip("/")
        target = self.root / relative
        candidates = [target, target / "index.html"]
        if relative and not relative.endswith("/"):
            candidates.append(target.with_name(target.name + ".html"))
        for candidate in candidates:
            try:
                resolved = candidate.resolve()
                inside = resolved == self.root or self.root in resolved.parents
                if inside and resolved.is_file():
                    return resolved
            except (OSError, ValueError):
                continue
        return None

    def fetch(self, url: str, same_host_only: bool = False) -> Response:
        path = self._resolve(url)
        if path is None:
            return Response(url, url, 404)
        kind = self.TYPES.get(path.suffix.lower(), "application/octet-stream")
        with path.open("rb") as handle:
            body = handle.read(MAX_BYTES)
        return Response(url, url, 200, {"content-type": kind}, body)

    def _url_of(self, path: Path) -> str:
        relative = path.relative_to(self.root).as_posix()
        if relative == "index.html" or relative.endswith("/index.html"):
            relative = relative[: -len("index.html")]
        return normalize_url("/" + quote(relative), self.base_url) or self.base_url

    def alias(self, url: str) -> str:
        """The one URL used for a file, however a link spells it."""
        if urlsplit(url).netloc != urlsplit(self.base_url).netloc:
            return url
        path = self._resolve(url)
        return self._url_of(path) if path else url

    def page_urls(self) -> List[str]:
        urls = []
        for path in sorted(self.root.rglob("*.htm*")):
            relative = path.relative_to(self.root)
            hidden = any(part.startswith(".") or part == "node_modules" for part in relative.parts)
            if hidden or path.suffix.lower() not in (".html", ".htm") or path.stem in ("404", "500"):
                continue
            urls.append(self._url_of(path))
        return urls


# --------------------------------------------------------------------- robots.txt


class Robots:
    """robots.txt matching as in RFC 9309: most specific group, longest rule, Allow wins ties.

    `urllib.robotparser` applies the first matching rule instead, which gives wrong
    answers for common files such as "Disallow: / + Allow: /blog/".
    """

    def __init__(self, text: str = ""):
        self.groups: Dict[str, List[Tuple[bool, str]]] = {}
        self.delays: Dict[str, float] = {}
        self.sitemaps: List[str] = []
        self.unknown_lines: List[Tuple[int, str]] = []
        agents: List[str] = []
        reading_agents = False
        for number, raw in enumerate(text.lstrip("\ufeff").splitlines(), 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            key, separator, value = line.partition(":")
            key, value = key.strip().lower(), value.strip()
            if not separator:
                self.unknown_lines.append((number, raw.strip()))
            elif key == "sitemap":
                self.sitemaps.append(value)
            elif key == "user-agent":
                if not reading_agents:
                    agents = []
                agents.append(value.lower())
                self.groups.setdefault(value.lower(), [])
                reading_agents = True
            elif key in ("allow", "disallow"):
                reading_agents = False
                if value:
                    for agent in agents:
                        self.groups[agent].append((key == "allow", value))
            elif key == "crawl-delay":
                reading_agents = False
                try:
                    for agent in agents:
                        self.delays[agent] = float(value)
                except ValueError:
                    self.unknown_lines.append((number, raw.strip()))
            elif key == "noindex":
                self.unknown_lines.append((number, raw.strip()))

    def group_for(self, token: str) -> str:
        token = token.lower()
        return token if token in self.groups else "*"

    def match(self, token: str, url: str) -> Tuple[bool, str]:
        """Return (allowed, the rule that decided it)."""
        parts = urlsplit(url)
        path = unquote(parts.path or "/") + (f"?{unquote(parts.query)}" if parts.query else "")
        if path == "/robots.txt":
            return True, ""
        best = (-1, True, "")
        for allow, pattern in self.groups.get(self.group_for(token), []):
            if self._pattern(pattern).match(path):
                candidate = (len(pattern), allow, f"{'Allow' if allow else 'Disallow'}: {pattern}")
                if candidate[:2] > best[:2]:
                    best = candidate
        return best[1], best[2]

    def allowed(self, token: str, url: str) -> bool:
        return self.match(token, url)[0]

    @staticmethod
    def _pattern(pattern: str) -> "re.Pattern[str]":
        anchored = pattern.endswith("$")
        body = re.sub(r"\*+", "*", unquote(pattern[:-1] if anchored else pattern))
        return re.compile(".*".join(re.escape(p) for p in body.split("*")) + ("$" if anchored else ""), re.S)


# ----------------------------------------------------------------------- Sitemaps


def parse_sitemap(body: bytes) -> Tuple[str, List[Tuple[str, str]]]:
    """Return (kind, [(loc, lastmod)]) where kind is 'urlset', 'sitemapindex' or ''.

    Uses regular expressions on purpose: a sitemap comes from the network, and the
    standard XML parsers expand entities.
    """
    if body[:2] == b"\x1f\x8b":
        body = _decompress(body, "gzip")
    text = re.sub(r"(?s)<!--.*?-->", "", body.decode("utf-8", "replace"))
    root = re.search(r"<(?:\w+:)?(urlset|sitemapindex)\b", text)
    if not root:
        return "", []
    entries = []
    for block in re.findall(r"(?s)<(?:\w+:)?(?:url|sitemap)>(.*?)</(?:\w+:)?(?:url|sitemap)>", text):
        loc = re.search(r"(?s)<loc>\s*(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?\s*</loc>", block)
        lastmod = re.search(r"(?s)<lastmod>\s*(.*?)\s*</lastmod>", block)
        if loc:
            url = loc.group(1).replace("&amp;", "&").replace("&#38;", "&")
            entries.append((url, lastmod.group(1) if lastmod else ""))
    return root.group(1), entries


# --------------------------------------------------------------------------- HTML


@dataclass
class Link:
    href: str
    text: str = ""
    rel: str = ""


class Page(HTMLParser):
    """Extracts the parts of a page that matter for search."""

    SKIP = {"script", "style", "template", "noscript", "svg"}

    def __init__(self, html: str, url: str):
        super().__init__(convert_charrefs=True)
        self.url = url
        self.base = url
        self.lang = ""
        self.titles: List[str] = []
        self.metas: List[Tuple[str, str]] = []
        self.canonicals: List[str] = []
        self.hreflangs: List[Tuple[str, str]] = []
        self.headings: List[Tuple[int, str]] = []
        self.links: List[Link] = []
        self.images: List[Dict[str, str]] = []
        self.resources: List[str] = []
        self.json_ld: List[str] = []
        self.script_count = 0
        self._words: List[str] = []
        self._skip: List[str] = []
        self._capture: Optional[str] = None
        self._buffer: List[str] = []
        self._heading: Optional[Tuple[int, List[str]]] = None
        self._link: Optional[Link] = None
        self.feed(html)
        self.close()
        self._end_link()
        self._end_heading()

    # -- parser events

    def handle_starttag(self, tag, attrs):
        a = {key: (value or "") for key, value in attrs}
        if tag == "script" and not self._skip:
            self.script_count += 1
            if a.get("type", "").strip().lower() == "application/ld+json":
                self._capture, self._buffer = "json_ld", []
            if a.get("src"):
                self.resources.append(a["src"])
        if tag in self.SKIP:
            self._skip.append(tag)
            return
        if self._skip:
            return
        if tag == "html":
            self.lang = a.get("lang", "").strip()
        elif tag == "base" and a.get("href"):
            self.base = urljoin(self.url, a["href"])
        elif tag == "title":
            self._capture, self._buffer = "title", []
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").strip().lower()
            if key:
                self.metas.append((key, a.get("content", "").strip()))
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel:
                self.canonicals.append(a.get("href", "").strip())
            elif "alternate" in rel and a.get("hreflang"):
                self.hreflangs.append((a["hreflang"].strip(), a.get("href", "").strip()))
            elif "stylesheet" in rel and a.get("href"):
                self.resources.append(a["href"])
        elif tag == "a" and "href" in a:
            self._end_link()
            self._link = Link(a["href"], a.get("aria-label") or a.get("title", ""), a.get("rel", "").lower())
        elif tag == "img":
            self.images.append(a)
            if self._link is not None:
                self._link.text += " " + a.get("alt", "")
            if a.get("src"):
                self.resources.append(a["src"])
        elif re.fullmatch(r"h[1-6]", tag):
            self._end_heading()
            self._heading = (int(tag[1]), [])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in self.SKIP:  # e.g. <svg/>
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self._capture == "json_ld" and tag == "script":
            self.json_ld.append("".join(self._buffer))
            self._capture = None
        if tag in self._skip:
            while self._skip and self._skip.pop() != tag:
                pass
            return
        if self._skip:
            return
        if tag == "title" and self._capture == "title":
            self.titles.append(" ".join("".join(self._buffer).split()))
            self._capture = None
        elif tag == "a":
            self._end_link()
        elif re.fullmatch(r"h[1-6]", tag):
            self._end_heading()

    def handle_data(self, data):
        if self._capture:
            self._buffer.append(data)
            return
        if self._skip:
            return
        self._words.append(data)
        if self._heading:
            self._heading[1].append(data)
        if self._link is not None:
            self._link.text += data

    def _end_link(self):
        if self._link is not None:
            self._link.text = " ".join(self._link.text.split())
            self.links.append(self._link)
            self._link = None

    def _end_heading(self):
        if self._heading:
            self.headings.append((self._heading[0], " ".join("".join(self._heading[1]).split())))
            self._heading = None

    # -- derived values

    def meta(self, name: str) -> Optional[str]:
        return next((content for key, content in self.metas if key == name), None)

    @property
    def text(self) -> str:
        return " ".join(" ".join(self._words).split())

    @property
    def word_count(self) -> int:
        """Words, counting CJK characters in pairs because they have no spaces."""
        cjk = len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]", self.text))
        rest = re.sub(r"[\u3040-\u30ff\u3400-\u9fff]", " ", self.text)
        return len(re.findall(r"\w+", rest)) + cjk // 2

    def robots_directives(self, header: str = "") -> set:
        """Directives that apply to Google, from meta tags and X-Robots-Tag."""
        values = [content for key, content in self.metas if key in ("robots", "googlebot")]
        for part in re.split(r",(?=\s*[\w-]+bot\s*:)", header, flags=re.I):
            match = re.match(r"\s*([\w-]*bot)\s*:(.*)", part, re.I | re.S)
            if match is None:
                values.append(part)
            elif match.group(1).lower() == "googlebot":
                values.append(match.group(2))
        directives = {item.strip().lower() for value in values for item in value.split(",")}
        if "none" in directives:
            directives |= {"noindex", "nofollow"}
        return directives - {""}
