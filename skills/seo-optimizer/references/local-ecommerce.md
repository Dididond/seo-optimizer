# Local and e-commerce SEO

## Local businesses

Google names three factors for local results: relevance, distance and prominence.

1. **Business Profile.** Claim it. Use the real name, the most specific category, correct
   hours, and photos. Adding keywords to the business name breaks the rules.
2. **Consistent details.** Name, address and phone should match on the site, the profile and
   the main directories.
3. **One useful page per real location**, with address, hours, staff, parking, photos and
   local services. Add `LocalBusiness` structured data.
4. **Reviews.** Ask all customers and answer the reviews. Do not buy them, offer rewards for
   them, or ask only happy customers.

Pages for dozens of towns that differ only in the town name are doorway pages. Write one page
about the service area, unless each page has real local content.

## Product pages

- Write your own description. The manufacturer's text is on every other shop.
- Show price, stock, delivery cost and returns, and mark them up with `Product` and `Offer`.
- Submit a feed to Merchant Center. Free listings do not need ads. The feed, the page and the
  markup must agree.
- **Variants**: if people search for a variant (color, capacity), give it a URL. Otherwise use
  one URL. `ProductGroup` markup connects variants.

| Product is | Do |
| --- | --- |
| Out of stock for now | Keep the page at 200, mark it `OutOfStock`, show alternatives |
| Gone, with a close successor | 301 to the successor |
| Gone, with no replacement | 404 or 410, and remove it from the sitemap |

## Categories and filters

Category pages often bring more traffic than products. Give them a clear H1, a short helpful
introduction, and links to subcategories.

Filters can create millions of URLs. Decide for each filter:

- **People search for it** ("red running shoes"): a clean, linked, indexable URL with its own
  title and self-canonical.
- **They do not** (sort order, price sliders, several filters at once): keep it out of the
  crawl. Best is no crawlable link; otherwise `Disallow` the parameters.

Do not combine `Disallow` with `noindex` or a canonical on the same URLs, because a blocked
page is never read.

## Sources

- [Local ranking](https://support.google.com/business/answer/7091)
- [E-commerce SEO](https://developers.google.com/search/docs/specialty/ecommerce)
- [Faceted navigation](https://developers.google.com/crawling/docs/faceted-navigation)
