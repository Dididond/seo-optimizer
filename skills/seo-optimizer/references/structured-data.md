# Structured data

Structured data makes a page eligible for rich results and helps search engines understand
it. It is not a general ranking boost, and a rich result is never guaranteed.

## Rules

- Use JSON-LD, in the server-rendered HTML.
- Mark up only what visitors can see on that page. Prices, ratings and dates must match.
- Pick the most specific type that fits, such as `Dentist` rather than `LocalBusiness`.
- Never invent ratings or reviews. A business may not mark up reviews of itself on its own
  site as `LocalBusiness` or `Organization` and expect stars.
- Escape `<` as `\u003c` when you insert user content into a script tag, to prevent
  injection.

## Which type for which page

| Page | Type | Template in `assets/schema/` |
| --- | --- | --- |
| Home page | `Organization` and `WebSite` | `organization.json`, `website.json` |
| Any page below the top level | `BreadcrumbList` | `breadcrumb.json` |
| Article, blog post, news | `Article`, `BlogPosting`, `NewsArticle` | `article.json` |
| Product you sell | `Product` with `Offer` | `product.json` |
| Physical location | A `LocalBusiness` subtype | `local-business.json` |
| App or web tool | `SoftwareApplication` | `software-application.json` |
| Page about one video | `VideoObject` | `video.json` |
| Event | `Event` | `event.json` |

Google also supports `Recipe`, `JobPosting`, `QAPage` (one question, answers by users),
`DiscussionForumPosting`, `ProfilePage`, course lists, `VacationRental` and others. The
[search gallery](https://developers.google.com/search/docs/appearance/structured-data/search-gallery)
is the current list.

Replace every `{{PLACEHOLDER}}` with real data, and delete the properties you have no data
for. `validate_schema.py` reports any placeholder you miss.

## Required fields

| Type | Required for a rich result |
| --- | --- |
| `Product` | `name`, and one of `offers`, `review`, `aggregateRating` |
| `Offer` | `price` and `priceCurrency` |
| `BreadcrumbList` | `position` and `name` per item, and `item` on all but the last |
| `Event` | `name`, `startDate`, `location` |
| `LocalBusiness` | `name`, `address` |
| `JobPosting` | `title`, `description`, `datePosted`, `hiringOrganization`, `jobLocation` |
| `VideoObject` | `name`, `thumbnailUrl`, `uploadDate` |
| `Recipe` | `name`, `image` |
| `SoftwareApplication` | `name`, `offers.price`, and `aggregateRating` or `review` |
| `Article`, `Organization` | None, but fill in the recommended fields |

Write prices as plain numbers (`1299.00`) and dates in ISO 8601 (`2026-03-14`, with a time
zone if you give a time).

## Retired rich results

The markup is still valid and does no harm, but it no longer earns a rich result in Google.
Do not add it for that purpose, and do not spend time removing it.

| Type | Retired |
| --- | --- |
| `HowTo` | 2023 |
| Sitelinks search box (`SearchAction`) | November 2024 |
| `ClaimReview`, `SpecialAnnouncement`, course info, estimated salary, learning video, vehicle listing | 2025 |
| Practice problems | January 2026 |
| `FAQPage` | May 7, 2026 |

`Dataset` is used only by Google Dataset Search.

## Connecting entities

Give the organization a stable `@id`, such as `https://example.com/#organization`, define it
once, and refer to it elsewhere with `{"@id": "..."}`. Use `sameAs` for official profiles
only.

## Check

1. Run `validate_schema.py`.
2. Test a public URL with the [Rich Results Test](https://search.google.com/test/rich-results).
3. After release, watch the enhancement reports in Search Console.
