# Content and on-page SEO

## Start from intent

Before writing, search for the main query, or ask the user what the results look like. Note:

1. **Format**: guides, product lists, tools, videos, or local results?
2. **Angle**: beginner, comparison, price, latest news?
3. **Gap**: what do all the results lack that this site can offer?

If the results are all product lists, a blog post will struggle, however good it is. Decide
on one main intent per page. When two pages serve the same intent, merge them and redirect
the weaker one, after the user agrees.

Do not make up search volumes or difficulty scores. Take them from the user's tools or
Search Console, or say that you have none.

## Make it worth ranking

Google asks for content made for people, with signs of experience, expertise,
authoritativeness and trust. In practice, a strong page has something that a rewrite of the
current top results could not contain:

- First-hand use, tests, photos, prices or numbers
- A clear position from someone who knows the subject
- Data, templates or tools that belong to this site

Show who wrote it and why they are qualified, if that is true. Cite sources for claims about
health, money, law and safety, and have an expert check them.

AI-assisted writing is allowed. Publishing many pages that add nothing is not, whether
people or software wrote them.

## Titles

- Describe this page, with the words a searcher would use, near the front.
- Make each title unique. About 50 to 60 characters usually display in full.
- Match the visible H1 in meaning. Google may rewrite titles that are vague, stuffed or
  different from the page.
- Put the brand at the end, if at all.

| Weak | Better | Why |
| --- | --- | --- |
| Home | Bike Repair in Leeds, Same Day \| Spoke & Co | Says what and where |
| Best CRM, CRM Software, CRM Tools | 9 CRMs for Small Law Firms, Compared | One clear promise |
| Products - Page 2 | Trail Running Shoes for Women (Page 2) | Names the category |

Only promise what the page delivers. "Same Day" must be true.

## Meta descriptions

Not a ranking factor, but often shown as the snippet. Write one or two specific sentences
that say what the reader gets. Google often picks its own text instead, which is normal.
For very large sites, build them from real product or article data.

## Headings and body

- One clear H1. Use H2 and H3 as an honest outline, not for styling.
- Answer the main question early, then go into depth.
- Use the reader's words. Repeating a phrase for the crawler makes the page worse.
- Prefer tables for comparisons and lists for steps.
- Update a page when the facts change. Changing only the date is not an update.

## Images and video

- Write `alt` text that says what the image shows, in context. Use `alt=""` for decoration.
- Use descriptive file names, and place images near the text they support.
- Serve AVIF or WebP at the displayed size, with `width` and `height`.
- Give an important video a page of its own, where it is the main content.

## Internal links

- Link from pages that already have traffic or external links to pages that need them.
- Use anchor text that names the target: "refund policy", not "click here".
- Link where it helps the reader. A block of 50 footer links helps nobody.
- To find candidates, search the site's content for mentions of the target topic that are
  not linked yet.

## Links from other sites

Earn them with things worth citing: original data, free tools, expert comments, real
partnerships. Mark paid links `rel="sponsored"` and user-generated ones `rel="ugc"`.

## Planning content

Fill in `assets/content-brief-template.md` for each new page. To choose topics from a Search
Console export, look for:

- **Queries at positions 5 to 15 with many impressions**: improve the page that ranks.
- **High impressions with a low click-through rate for the position**: rework the title, or
  check whether the results page already answers the query.
- **Several pages for one query**: decide which should win.
- **Relevant queries with no fitting page**: write one.

## Sources

- [Helpful, reliable, people-first content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content)
- [Title links](https://developers.google.com/search/docs/appearance/title-link)
- [Snippets](https://developers.google.com/search/docs/appearance/snippet)
