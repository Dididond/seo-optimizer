# Migrations

A new domain, new URLs, a new CMS or a redesign can lose traffic for months if redirects are
missing. Plan the redirects before the build is finished, and change as little as possible at
once. Moving domain, URLs, design and content together makes any drop hard to explain.

## Before

1. **Save the baseline.** Export 16 months of Search Console data, analytics by landing page,
   and `audit.py --format json` of the old site.
2. **List every old URL** from the crawl, sitemaps, Search Console, analytics, backlink tools
   and server logs. A crawl alone misses pages that still earn traffic.
3. **Map each URL** to its closest equivalent in a table:

   | Old URL | New URL | Status | Clicks (12 months) |
   | --- | --- | --- | --- |
   | `/services.html` | `/services` | 301 | 1,240 |
   | `/promo-2019` | none | 410 | 0 |

   Send a page to a real match, or let it return 404 or 410. Sending everything to the home
   page loses the value of the old pages.
4. **Compare templates** for title, H1, canonical, structured data, hreflang, internal links
   and body text. Redesigns often drop text and links that ranked.
5. **Audit staging** behind a password. Test every redirect in the map with a script.

## Launch day

- [ ] The new site has no `noindex` and no `Disallow: /`
- [ ] Redirects are live, permanent and take one hop
- [ ] Canonicals, hreflang, structured data and internal links use the new URLs
- [ ] The new sitemap is submitted
- [ ] For a new domain: Change of Address in Search Console, with both domains verified
- [ ] Analytics and Search Console work
- [ ] `audit.py` shows no new errors compared with the baseline

Launch in a quiet period, with the people who can fix things available.

## After

- **First days**: watch 404s in the server logs, and add missing redirects.
- **First weeks**: check indexing and clicks by section against the baseline. Some movement
  is normal. A medium site can take a few weeks to settle, and a large one longer.
- Ask important external sites to update their links.
- Keep the redirects for at least a year, and keep the old domain registered longer.

If traffic falls and does not recover, compare the pages that lost most with their old
versions: redirect, status, canonical, content, internal links, in that order.

## Source

- [Site moves with URL changes](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes)
