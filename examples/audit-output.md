# SEO audit: https://crumbandco.example/

Checked 4 URLs: 3 HTML pages, 2 indexable. The sitemap lists 0 URLs.

Distinct problems: **4** errors, **6** warnings, **3** notes.

## Errors

### Internal links point to broken pages (3)

`broken-link` - Update or remove the link.

- `https://crumbandco.example/ -> https://crumbandco.example/cake.html` - HTTP 404
- `https://crumbandco.example/cakes.html -> https://crumbandco.example/cake.html` - HTTP 404
- `https://crumbandco.example/visit.html -> https://crumbandco.example/cake.html` - HTTP 404

### Canonical points to the home page (1)

`canonical-to-home` - Usually a tag hard-coded in a shared layout. It asks Google to drop the page. Use the page's own URL.

- `https://crumbandco.example/cakes.html` - https://crumbandco.example/

### Pages return an error (1)

`page-error` - Restore the page, redirect it to a close match, or remove links to it.

- `https://crumbandco.example/cake.html` - HTTP 404

### Structured data has errors (1)

`schema-invalid` - Fix it, then confirm with Google's Rich Results Test.

- `https://crumbandco.example/cakes.html` - $.offers.price: use a plain number such as 1299.00, not '€42,00' (+1 more)

## Warnings

### No meta description (2)

`description-missing` - Summarize the page in one or two sentences.

- `https://crumbandco.example/`
- `https://crumbandco.example/cakes.html`

### Images have no alt attribute (1)

`alt-missing` - Describe the image, or use alt="" if it is decorative.

- `https://crumbandco.example/` - 1 of 1, first: /loaf.jpg

### No H1 (1)

`h1-missing` - Add one visible main heading.

- `https://crumbandco.example/cakes.html`

### Pages are set to noindex (1)

`noindex` - Remove noindex from any page that should appear in search.

- `https://crumbandco.example/visit.html`

### Pages have no internal links (1)

`orphan` - Link to them from a relevant page. Sitemaps do not replace links.

- `https://crumbandco.example/cakes.html`

### No XML sitemap found (1)

`sitemap-missing` - Publish one and declare it in robots.txt.

- `https://crumbandco.example/`

## Notes

### Images have no width and height (2)

`img-no-dimensions` - Set both to prevent layout shift.

- `https://crumbandco.example/` - 1 of 1; ignore if CSS reserves the space
- `https://crumbandco.example/cakes.html` - 1 of 1; ignore if CSS reserves the space

### Open Graph tags are incomplete (2)

`og-missing` - Add og:title, og:description and og:image for link previews.

- `https://crumbandco.example/` - missing og:title, og:description, og:image
- `https://crumbandco.example/cakes.html` - missing og:title, og:description, og:image

### Very little text (under 100 words) (2)

`thin-content` - Check that the page answers its query. There is no minimum word count.

- `https://crumbandco.example/` - 94 words
- `https://crumbandco.example/cakes.html` - 71 words
