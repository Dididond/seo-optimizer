# International SEO

## URL structure

| Option | Example | Notes |
| --- | --- | --- |
| Subfolders | `example.com/de/` | Best default. One site to maintain |
| Subdomains | `de.example.com` | Useful with separate hosting or teams |
| Country domains | `example.de` | Clear country signal, but each starts from zero |
| Parameters | `?lang=de` | Avoid |

Give every language its own URL. Do not switch language on one URL by cookie or browser
setting, and do not redirect by IP address: Googlebot crawls mostly from the US and would
never see the rest. Suggest the other version in a banner instead.

## hreflang

It tells search engines which version to show. It does not raise rankings.

```html
<link rel="alternate" hreflang="en-GB" href="https://example.com/uk/" />
<link rel="alternate" hreflang="de" href="https://example.com/de/" />
<link rel="alternate" hreflang="x-default" href="https://example.com/" />
```

1. Every version lists all versions, including itself.
2. Links go both ways. Without a return link, the pair is ignored.
3. URLs are absolute, return 200, are indexable, and are their own canonical.
4. The language comes first (ISO 639-1), and an optional region second (ISO 3166-1 alpha-2).
5. Use one method: HTML tags, HTTP headers or the sitemap. For many languages the sitemap is
   easiest to maintain.

| Wrong | Right | Reason |
| --- | --- | --- |
| `en-UK` | `en-GB` | The country code is GB |
| `jp` | `ja` | JP is the country |
| `cn` | `zh-Hans` or `zh-CN` | CN is the country |
| `en-EU` | `en` | The EU is not a country |

**Common mistake:** the German page has a canonical to the English one. This asks Google to
drop the German page. Each language version is its own canonical.

## Content

- Translate everything that ranks: title, description, headings, alt text, structured data
  and, if practical, the URL.
- Research queries in each language. People rarely search for the literal translation.
- Adapt currency, units, delivery and legal details.
- Unreviewed machine translation at scale can count as spam. Have a speaker check it.
- Set `lang` on `<html>` for browsers and screen readers. Google detects language from the
  text.

## Source

- [Localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions)
