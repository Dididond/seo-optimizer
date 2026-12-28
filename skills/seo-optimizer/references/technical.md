# Technical SEO

A page must be crawled, then rendered, then indexed before it can rank. Fix problems in
that order.

## Which control does what

| Goal | Use | Do not use |
| --- | --- | --- |
| Keep a page out of search results | `noindex`, and leave it crawlable | `Disallow`, which hides the `noindex` |
| Keep crawlers away from useless URLs | `Disallow` | `noindex`, which still costs a crawl |
| Merge duplicates that must both exist | `rel="canonical"` | `noindex` |
| Move a page for good | 301 or 308 | 302, or a canonical alone |
| Remove a page with no replacement | 404 or 410 | A redirect to the home page, treated as a soft 404 |
| Keep content private | A login | robots.txt, which is public |

## robots.txt

- One file per host, at the root. `shop.example.com` needs its own.
- A crawler obeys only the most specific group that names it. `User-agent: Googlebot` does
  not inherit rules from `User-agent: *`, so repeat the ones you need.
- The longest matching rule wins, whatever the order. On a tie, `Allow` wins.
- `*` matches any characters and `$` marks the end of the URL.
- 4xx means everything is allowed. 5xx can stop crawling of the whole site.
- Do not block CSS or JavaScript that is needed to render the page.
- `Noindex:` is not supported. Google ignores `Crawl-delay`; some other crawlers honor it.

## Meta robots and X-Robots-Tag

`<meta name="robots" content="noindex">` works for HTML. For PDFs and other files, send the
header `X-Robots-Tag: noindex`. When rules conflict, the most restrictive one applies.

Before launch, look for a `noindex` or `Disallow: /` left over from staging. It is among the
most damaging mistakes, and among the most common. Protect staging with a password instead.

## Sitemaps

- List only canonical, indexable URLs that return 200.
- Limits per file: 50,000 URLs or 50 MB uncompressed. Use a sitemap index beyond that.
- Set `lastmod` only when the page really changed. Google uses it if it proves accurate,
  and ignores `priority` and `changefreq`.
- Declare it in robots.txt and submit it in Search Console.
- Generate it from the same source as the routes, so that it cannot go stale.

## Canonicals

- Give every indexable page a self-referencing canonical with an absolute URL.
- A canonical is a hint. Redirects, internal links, hreflang and the sitemap should all
  agree with it, or Google may choose another URL.
- Pages 2 and up of a paginated list are not duplicates of page 1. Each gets its own
  canonical.
- Put it in the HTML from the server. Do not change it with JavaScript.
- A canonical set once in a shared layout makes every page point to the home page. Check
  several page types.

## Redirects

- Link and redirect straight to the final URL. Avoid chains.
- Pick one form for the protocol, host, trailing slash and letter case, and redirect the
  rest.
- Keep permanent redirects for at least a year, and longer if you can.

## JavaScript

Google renders JavaScript, but later and with less certainty. Many other crawlers,
including most AI crawlers, do not render it at all.

- Prefer server rendering, static generation or prerendering for public pages.
- Titles, canonicals, main content and links belong in the initial HTML.
- Links must be `<a href="/path">`. A click handler on a `<div>` is not a link.
- Use the History API for routes. Everything after `#` is ignored.
- Return real status codes. A client-side "Not found" view with status 200 is a soft 404.
- Lazy-load images with `loading="lazy"`. Content that appears only after a scroll or a
  click may never be seen.

## Site architecture

- Keep important pages within a few clicks of the home page.
- Every page that should rank needs at least one internal link from a relevant page.
- Give paginated lists real links to each page, even with infinite scroll.
- Crawl budget matters for sites with very many URLs or fast-changing content. For a site
  with a few thousand pages, it is rarely the problem.

## Sources

- [robots.txt rules](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)
- [Sitemaps](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
- [Canonicalization](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls)
- [JavaScript SEO](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics)
