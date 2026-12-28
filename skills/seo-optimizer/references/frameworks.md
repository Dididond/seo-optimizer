# Where fixes go

Check the installed version and the existing code first. APIs change, and the project may
already have a helper for metadata.

## Next.js (App Router)

- Metadata: export `metadata`, or `generateMetadata` for dynamic routes. Only server
  components can export them.
- Set `metadataBase` in the root layout. Set `alternates.canonical` per page, because a value
  in the root layout is inherited by every page that does not override it.
- `app/sitemap.ts` and `app/robots.ts` generate those files.
- Call `notFound()` for missing data, so that the status is 404. If streaming has already
  started, the status stays 200, so check before the first `<Suspense>` boundary or
  `loading.tsx`.
- `permanentRedirect()` or `redirects()` in `next.config` with `permanent: true` send 308.
- Images: `next/image` with `sizes`, and high priority only for the LCP image.

```tsx
// app/blog/[slug]/page.tsx (Next.js 15 and later: params is a Promise)
export async function generateMetadata(
  { params }: { params: Promise<{ slug: string }> }
): Promise<Metadata> {
  const { slug } = await params;
  const post = await getPost(slug);
  if (!post) notFound();
  return {
    title: post.title,
    description: post.summary,
    alternates: { canonical: `/blog/${slug}` },
    openGraph: { type: "article", images: [post.image] },
  };
}
```

JSON-LD goes in the page component:

```tsx
<script
  type="application/ld+json"
  dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
/>
```

**Pages Router:** `next/head` in each page, and `next-sitemap` or an API route for the
sitemap.

## Astro

- Set `site` in `astro.config.mjs`. Canonicals and the sitemap depend on it.
- Pass title and description as props to a layout. Canonical:
  `new URL(Astro.url.pathname, Astro.site)`.
- Add `@astrojs/sitemap`. Use `<Image />` from `astro:assets`.
- JSON-LD: `<script type="application/ld+json" set:html={JSON.stringify(data)} />`

## Nuxt

- `useSeoMeta()` for tags, and `useHead()` for canonicals and JSON-LD.
- Keep `ssr: true` for public routes. Use `routeRules` for prerendering and redirects.
- `throw createError({ statusCode: 404 })` for missing pages.
- The `@nuxtjs/seo` modules cover sitemap, robots and schema.

## SvelteKit

- `<svelte:head>` with data from `load`. Do not set `ssr = false` on public pages.
- `src/routes/sitemap.xml/+server.ts` for the sitemap.
- `error(404)` and `redirect(308, "/new")` from `@sveltejs/kit`.

## React Router and Remix

- Export `meta` from each route. Add a canonical with `{ tagName: "link", rel: "canonical", href }`.
- Use a resource route for the sitemap. Throw `data(null, { status: 404 })` in loaders.

## Single-page React, Vue or Angular apps

Tags set in the browser reach Google late, and most other crawlers never. Choose one:

1. Prerender public routes at build time. This is usually the smallest change.
2. Move public pages to a framework with server rendering.
3. Keep the app behind the login and build the marketing site as static pages.

The host must return 404 for unknown paths instead of `index.html` with 200.

## WordPress

- Use one SEO plugin (Yoast, Rank Math, SEOPress or similar). Two produce duplicate tags.
- Check **Settings > Reading > Discourage search engines**. It must be off in production.
- Use the plugin for titles, canonicals, sitemap and schema, and a child theme for template
  changes. Edits to a parent theme are lost on update.
- Set thin archives (tags, authors, dates) to noindex if they add nothing.

## Shopify

- Titles and descriptions: the admin, or `theme.liquid`. Extra rules: `robots.txt.liquid`.
- `/products/x` and `/collections/y/products/x` are duplicates. The canonical covers this,
  but link to the first form: use `product.url` without the `within` filter.
- Structured data: `{{ product | structured_data }}`. Check that an app does not add it again.

## Static HTML, Hugo, Jekyll, Eleventy

- Put tags in the base template and values in front matter. Set the base URL.
- Hugo has a sitemap built in. Jekyll has `jekyll-seo-tag` and `jekyll-sitemap`.

## Django, Rails, Laravel and others

- Title, description and canonical as blocks in the base template.
- Django: `django.contrib.sitemaps`. Rails: `sitemap_generator`. Laravel:
  `spatie/laravel-sitemap`.
- Build canonicals from a configured domain, not from the request's `Host` header.

## Redirects by platform

| Platform | Where |
| --- | --- |
| Vercel | `redirects` in `vercel.json`, with `"permanent": true` |
| Netlify, Cloudflare Pages | `_redirects`: `/old /new 301` |
| nginx | `location = /old { return 301 /new; }` |
| Apache | `Redirect 301 /old /new`, which also matches everything below `/old/` |

## In CI

Audit the build on every pull request:

```yaml
- run: npm run build
- run: python path/to/seo-optimizer/scripts/audit.py dist --base-url https://example.com --fail-on error
```
