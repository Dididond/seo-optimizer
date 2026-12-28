"""Tests for the bundled scripts. Run: python -m unittest discover -s tests"""

import contextlib
import io
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "seo-optimizer" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit  # noqa: E402
import check_robots  # noqa: E402
import core_web_vitals  # noqa: E402
import validate_schema  # noqa: E402
from seolib import DirectoryFetcher, HttpFetcher, Page, Robots, normalize_url, parse_sitemap  # noqa: E402

TEXT = "<p>" + "useful words here " * 50 + "</p>"


def html(title="Page", head="", body="", canonical=None):
    link = f'<link rel="canonical" href="{canonical}">' if canonical else ""
    return (
        f'<!doctype html><html lang="en"><head><title>{title}</title>'
        f'<meta name="viewport" content="width=device-width"><meta name="description" content="About {title}">'
        f"{link}{head}</head><body><h1>{title}</h1>{TEXT}{body}</body></html>"
    )


def run(module, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main([str(arg) for arg in argv])
    return code, out.getvalue(), err.getvalue()


class Site:
    """A local HTTP server. `routes` maps a path to (status, headers, body)."""

    def __init__(self, routes):
        self.requests = []
        site = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                site.requests.append(self.path)
                status, headers, body = routes.get(self.path, (404, {}, "missing"))
                self.send_response(status)
                for key, value in {"Content-Type": "text/html; charset=utf-8", **headers}.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body.replace("BASE", site.base).encode())

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


class RobotsTests(unittest.TestCase):
    def test_longest_rule_wins_whatever_the_order(self):
        robots = Robots("User-agent: *\nDisallow: /\nAllow: /blog/\n")
        self.assertTrue(robots.allowed("Googlebot", "https://e.com/blog/a"))
        self.assertFalse(robots.allowed("Googlebot", "https://e.com/shop"))

    def test_specific_group_replaces_the_wildcard_group(self):
        robots = Robots("User-agent: *\nDisallow: /private\n\nUser-agent: GPTBot\nUser-agent: CCBot\nDisallow: /")
        self.assertFalse(robots.allowed("CCBot", "https://e.com/"))
        self.assertFalse(robots.allowed("Bingbot", "https://e.com/private"))
        self.assertTrue(robots.allowed("Bingbot", "https://e.com/"))

    def test_wildcard_anchor_and_empty_disallow(self):
        robots = Robots("User-agent: *\nDisallow: /*.pdf$\nDisallow:\nAllow: /a.pdf$")
        self.assertFalse(robots.allowed("x", "https://e.com/docs/b.pdf"))
        self.assertTrue(robots.allowed("x", "https://e.com/docs/b.pdf?v=1"))
        self.assertTrue(robots.allowed("x", "https://e.com/other"))

    def test_groups_merge_and_noindex_is_reported(self):
        robots = Robots("User-agent: a\nDisallow: /1\nNoindex: /x\nUser-agent: a\nDisallow: /2")
        self.assertFalse(robots.allowed("a", "https://e.com/1"))
        self.assertFalse(robots.allowed("a", "https://e.com/2"))
        self.assertEqual(robots.unknown_lines, [(3, "Noindex: /x")])


class ParsingTests(unittest.TestCase):
    def test_normalize_url(self):
        self.assertEqual(normalize_url("HTTPS://E.com:443#top"), "https://e.com/")
        self.assertEqual(normalize_url("../b?q=1#x", "https://e.com/a/c"), "https://e.com/b?q=1")
        self.assertEqual(normalize_url("/a b/ü"), None)
        self.assertEqual(normalize_url("/a b/ü", "https://e.com"), "https://e.com/a%20b/%C3%BC")
        for bad in ("mailto:a@b.c", "javascript:void(0)", "tel:1", "http://[bad"):
            self.assertIsNone(normalize_url(bad, "https://e.com"))

    def test_svg_title_and_noscript_are_ignored(self):
        page = Page("<title>Real</title><svg><title>Icon</title></svg><noscript><img src=x></noscript>", "https://e.com/")
        self.assertEqual((page.titles, page.images), (["Real"], []))

    def test_linked_image_alt_is_link_text(self):
        page = Page('<a href="/a"><img src="i.png" alt="Home"></a><a href="/b"><span></span></a>', "https://e.com/")
        self.assertEqual([link.text for link in page.links], ["Home", ""])

    def test_robots_directives_from_meta_and_header(self):
        page = Page('<meta name="robots" content="max-snippet:0">', "https://e.com/")
        self.assertIn("max-snippet:0", page.robots_directives())
        self.assertIn("noindex", page.robots_directives("googlebot: noindex"))
        self.assertNotIn("noindex", page.robots_directives("nofollow, otherbot: noindex"))
        self.assertIn("noindex", page.robots_directives("none"))

    def test_cjk_text_is_counted(self):
        self.assertEqual(Page("<p>" + "漢字" * 100 + "</p>", "https://e.com/").word_count, 100)

    def test_sitemap_kinds(self):
        kind, entries = parse_sitemap(b"<urlset><url><loc> https://e.com/?a=1&amp;b=2 </loc><lastmod>2026-01-01</lastmod></url></urlset>")
        self.assertEqual((kind, entries), ("urlset", [("https://e.com/?a=1&b=2", "2026-01-01")]))
        self.assertEqual(parse_sitemap(b"<html></html>"), ("", []))


class SchemaTests(unittest.TestCase):
    def errors(self, data):
        return [i.message for i in validate_schema.validate(data) if i.severity == "error"]

    def test_valid_product(self):
        product = {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "Lamp",
            "offers": {"@type": "Offer", "price": "19.90", "priceCurrency": "EUR"},
        }
        self.assertEqual(self.errors(product), [])
        product["offers"]["price"] = "€19,90"
        self.assertEqual(len(self.errors(product)), 1)

    def test_missing_fields_dates_and_placeholders(self):
        video = {"@context": "https://schema.org", "@type": "VideoObject", "name": "{{NAME}}", "uploadDate": "1 May 2026"}
        text = " ".join(self.errors(video))
        for expected in ("placeholder", "ISO 8601", "thumbnailUrl"):
            self.assertIn(expected, text)

    def test_graph_references_are_not_incomplete_nodes(self):
        graph = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "Article", "headline": "A", "about": {"@type": "Product", "@id": "#p"}},
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://e.com/"},
                    {"@type": "ListItem", "position": 2, "name": "A"},
                ]},
            ],
        }
        self.assertEqual(self.errors(graph), [])

    def test_retired_types_are_notes_not_errors(self):
        issues = validate_schema.validate({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": []})
        self.assertEqual({i.severity for i in issues}, {"info"})

    def test_invalid_json(self):
        self.assertIn("invalid JSON", validate_schema.validate_block("{,}")[1][0].message)

    def test_every_bundled_template_is_valid_once_filled(self):
        templates = sorted((SCRIPTS.parent / "assets" / "schema").glob("*.json"))
        self.assertTrue(templates)
        for path in templates:
            raw = path.read_text(encoding="utf-8")
            self.assertIn("{{", raw)
            for token, value in (("DATE", "2026-01-02"), ("PRICE", "10.00"), ("RATING", "4.5"), ("COUNT", "12")):
                raw = raw.replace("{{" + token + "}}", value)
            filled = json.loads(__import__("re").sub(r"\{\{.*?\}\}", "https://e.com/x", raw))
            with self.subTest(path.name):
                self.assertEqual(self.errors(filled), [])


class LiveAuditTests(unittest.TestCase):
    def audit(self, routes, *argv):
        with Site(routes) as site:
            code, out, err = run(audit, site.base + "/", "--format", "json", *argv)
            self.requests = site.requests
            result = json.loads(out) if out else {}
            found = {
                f["id"]: [(i["url"].replace(site.base, ""), i["detail"].replace(site.base, "")) for i in f["items"]]
                for f in result.get("findings", [])
            }
            return code, found, result, err

    def test_finds_seeded_problems(self):
        ok = {"Content-Type": "text/html"}
        xml = {"Content-Type": "application/xml"}
        sitemap = "".join(f"<url><loc>BASE{p}</loc></url>" for p in ("/", "/orphan", "/old", "/hidden", "/copy"))
        links = "".join(f'<a href="{p}">x</a>' for p in ("/gone", "/chain", "/hidden", "/copy", "/secret/a", "/fr"))
        found = self.audit({
            "/": (200, ok, html("Home", '<link rel="alternate" hreflang="en" href="BASE/"><link rel="alternate" hreflang="fr" href="/fr"><link rel="alternate" hreflang="en-UK" href="/fr"><link rel="alternate" hreflang="es-419" href="/fr">', links, "BASE/")),
            "/robots.txt": (200, {"Content-Type": "text/plain"}, "User-agent: *\nDisallow: /secret/\nSitemap: BASE/map.xml"),
            "/map.xml": (200, xml, f"<urlset>{sitemap}</urlset>"),
            "/orphan": (200, ok, html("Orphan", canonical="BASE/hidden")),
            "/old": (301, {"Location": "/"}, ""),
            "/chain": (301, {"Location": "/chain2"}, ""),
            "/chain2": (302, {"Location": "/"}, ""),
            "/hidden": (200, {**ok, "X-Robots-Tag": "noindex"}, html("Hidden")),
            "/copy": (200, ok, html("Home", '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product"}</script>')),
            "/fr": (200, ok, html("Accueil")),
        })[1]
        self.assertEqual(found["broken-link"], [("/ -> /gone", "HTTP 404")])
        self.assertEqual([u for u, _ in found["redirect-chain"]], ["/chain"])
        self.assertEqual([u for u, _ in found["noindex"]], ["/hidden"])
        self.assertEqual([u for u, _ in found["orphan"]], ["/orphan"])
        self.assertEqual([u for u, _ in found["title-duplicate"]], ["/", "/copy"])
        self.assertEqual([u for u, _ in found["blocked-by-robots"]], ["/secret/a"])
        self.assertEqual(found["canonical-broken"], [("/orphan", "/hidden (noindex)")])
        self.assertEqual([d for _, d in found["hreflang-invalid"]], ["en-UK"])
        self.assertEqual(found["hreflang-no-return"], [("/ -> /fr", "")])
        self.assertEqual([u for u, _ in found["schema-invalid"]], ["/copy"])
        self.assertEqual({u for u, _ in found["sitemap-bad-url"]}, {"/old", "/hidden", "/orphan"})
        self.assertNotIn("/secret/a", self.requests)
        self.assertNotIn("soft-404", found)

    def test_clean_site_has_no_errors_or_warnings(self):
        og = "".join(f'<meta property="og:{k}" content="x">' for k in ("title", "description", "image"))
        code, found, result, _ = self.audit({
            "/": (200, {}, html("Home", og, '<a href="/a">A</a>', "BASE/")),
            "/a": (200, {}, html("A", og, '<a href="/">Home</a>', "BASE/a")),
            "/robots.txt": (200, {"Content-Type": "text/plain"}, "Sitemap: BASE/sitemap.xml"),
            "/sitemap.xml": (200, {"Content-Type": "application/xml"}, "<urlset><url><loc>BASE/</loc></url><url><loc>BASE/a</loc></url></urlset>"),
        }, "--fail-on", "warning")
        self.assertEqual((code, found), (0, {}))
        self.assertTrue(result["crawl_complete"])

    def test_soft_404_and_partial_crawl(self):
        class Everything(dict):
            def get(self, path, default=None):
                body = html(path, body="".join(f'<a href="{path}{n}">n</a>' for n in range(9)))
                return (200, {}, body)

        _, found, result, _ = self.audit(Everything(), "--max-pages", "5")
        self.assertIn("soft-404", found)
        self.assertIn("robots-is-html", found)
        self.assertNotIn("orphan", found)
        self.assertEqual((result["urls_checked"], result["crawl_complete"]), (5, False))

    def test_unreachable_site_and_robots_block(self):
        self.assertEqual(self.audit({})[0], 2)
        routes = {"/": (200, {}, html()), "/robots.txt": (200, {"Content-Type": "text/plain"}, "User-agent: *\nDisallow: /")}
        code, _, _, err = self.audit(routes)
        self.assertEqual(code, 2)
        self.assertIn("--ignore-robots", err)
        self.assertIn("robots-blocks-site", self.audit(routes, "--ignore-robots")[1])

    def test_redirect_loop_and_off_host_redirect(self):
        with Site({"/a": (302, {"Location": "/b"}, ""), "/b": (302, {"Location": "/a"}, ""), "/out": (302, {"Location": "http://other.invalid/"}, "")}) as site:
            self.assertEqual(HttpFetcher().fetch(site.base + "/a").error, "redirect loop")
            response = HttpFetcher().fetch(site.base + "/out", same_host_only=True)
            self.assertEqual((response.status, response.final_url), (302, "http://other.invalid/"))


class DirectoryAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_build_folder(self):
        self.write("index.html", html("Home", canonical="https://shop.test/", body='<a href="/about">About</a><a href="/blog/">Blog</a><a href="/nope">x</a>'))
        self.write("about.html", html("About"))
        self.write("blog/index.html", html("Blog"))
        self.write("lost.html", html("Lost"))
        self.write("404.html", html("404"))
        code, out, _ = run(audit, self.root, "--format", "json", "--fail-on", "error")
        result = json.loads(out)
        found = {f["id"]: [i["url"] for i in f["items"]] for f in result["findings"]}
        self.assertEqual(code, 1)
        self.assertEqual(result["start_url"], "https://shop.test/")
        self.assertEqual(found["broken-link"], ["https://shop.test/ -> https://shop.test/nope"])
        self.assertEqual(found["orphan"], ["https://shop.test/lost.html"])

    def test_page_blocked_only_for_googlebot(self):
        self.write("index.html", html("Home", body='<a href="/pricing/">Pricing</a>'))
        self.write("pricing/index.html", html("Pricing"))
        self.write("robots.txt", "User-agent: *\nDisallow:\n\nUser-agent: Googlebot\nDisallow: /pric")
        found = {f["id"]: f["items"] for f in json.loads(run(audit, self.root, "--format", "json")[1])["findings"]}
        self.assertEqual(found["blocked-by-robots"], [{"url": "https://example.com/pricing/", "detail": "Disallow: /pric"}])

    def test_canonical_to_home_and_to_another_page(self):
        self.write("index.html", html("Home", canonical="https://e.com/", body='<a href="/a">a</a><a href="/b">b</a>'))
        self.write("a.html", html("A", canonical="https://e.com/"))
        self.write("b.html", html("B", canonical="https://e.com/a"))
        found = {f["id"]: [i["url"] for i in f["items"]] for f in json.loads(run(audit, self.root, "--format", "json")[1])["findings"]}
        self.assertEqual(found["canonical-to-home"], ["https://e.com/a.html"])
        self.assertEqual(found["canonical-elsewhere"], ["https://e.com/b.html"])

    def test_markdown_report_and_output_file(self):
        self.write("index.html", "<title>a|b</title>")
        target = self.root / "report.md"
        self.assertEqual(run(audit, self.root, "--output", target)[0], 0)
        self.assertIn("# SEO audit", target.read_text(encoding="utf-8"))

    def test_cannot_read_outside_the_folder(self):
        self.write("site/index.html", html())
        self.write("secret.txt", "secret")
        fetcher = DirectoryFetcher(self.root / "site", "https://e.com/")
        self.assertEqual(fetcher.fetch("https://e.com/%2e%2e/secret.txt").status, 404)

    def test_empty_folder(self):
        self.assertEqual(run(audit, self.root)[0], 2)


class OtherCliTests(unittest.TestCase):
    def test_check_robots_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "robots.txt"
            path.write_text("User-agent: GPTBot\nDisallow: /", encoding="utf-8")
            code, out, _ = run(check_robots, "https://e.com/a", "--file", path, "--json")
        allowed = {row["crawler"]: row["allowed"] for row in json.loads(out)["crawlers"]}
        self.assertEqual((code, allowed["GPTBot"], allowed["OAI-SearchBot"]), (0, False, True))

    def test_core_web_vitals_summary(self):
        metrics = {
            "LARGEST_CONTENTFUL_PAINT_MS": {"percentile": 2500},
            "CUMULATIVE_LAYOUT_SHIFT_SCORE": {"percentile": 26},
        }
        result = core_web_vitals.summarize({"loadingExperience": {"metrics": metrics}})
        self.assertEqual(result["field"]["LCP"]["rating"], "good")
        self.assertEqual(result["field"]["CLS"], {"value": 0.26, "unit": "", "rating": "poor"})
        self.assertIs(result["passes_core_web_vitals"], False)
        self.assertIsNone(core_web_vitals.summarize({})["passes_core_web_vitals"])


if __name__ == "__main__":
    unittest.main()
