# AI search

People also call this GEO or AEO. Google's position is that it is still SEO: AI Overviews
and AI Mode use the same index and ranking systems. ChatGPT, Claude and Perplexity run their
own crawlers and publish less about how they choose sources, so treat claims about "ranking
in ChatGPT" with care.

## What helps

1. **Access.** A page must be crawlable and indexable, and for Google also allowed to show a
   snippet. Check with `check_robots.py`, and check that a firewall or bot protection does
   not block the crawlers you want.
2. **Text in the HTML.** Most AI crawlers do not run JavaScript.
3. **Something to cite.** First-hand experience, original data and clear expert positions.
   A summary of what others wrote gives a system no reason to pick this page.
4. **Clear writing.** Descriptive headings, direct answers, and facts with their source and
   date. This helps readers first.
5. **Consistent facts** about the organization, its products and its prices, on the site and
   on the profiles it controls.
6. **Images and video** that add information, since AI results can show them too.

## What does not help in Google

According to Google's own guide:

- `llms.txt` or Markdown copies of pages: Google Search ignores them. Other services may
  read them, so they are optional and harmless.
- Cutting content into small chunks for AI
- Special schema.org markup for AI
- Rewriting text "for AI"
- Separate pages for every variation of a query. Done to manipulate results, this violates
  the spam policies.

## Crawler controls

Search and training are controlled separately. Blocking training does not remove a site from
AI search, and the owner decides which trade to make. Ask before changing these.

| Token | Operator | Controls |
| --- | --- | --- |
| `Googlebot` | Google | Search, including AI Overviews and AI Mode |
| `Google-Extended` | Google | Gemini training and grounding outside Search. No effect on Search |
| `OAI-SearchBot` | OpenAI | Being shown in ChatGPT search |
| `GPTBot` | OpenAI | Training |
| `ChatGPT-User` | OpenAI | Pages opened for a user. robots.txt may not apply |
| `Claude-SearchBot` | Anthropic | Claude's search index |
| `Claude-User` | Anthropic | Pages opened for a user |
| `ClaudeBot` | Anthropic | Training |
| `PerplexityBot` | Perplexity | Perplexity's search index. Not used for training |
| `Perplexity-User` | Perplexity | Pages opened for a user |
| `CCBot` | Common Crawl | A public archive used in many training sets |

To appear in AI search but limit training:

```text
User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Google-Extended
User-agent: CCBot
Disallow: /
```

These groups replace the `User-agent: *` group for the bots they name. robots.txt is a
request, not a lock.

## Leaving Google's AI features

- **Whole site**: Search Console has a setting to exclude the site from generative AI
  features in Search. Google says that it is not a ranking signal.
- **One page or passage**: `nosnippet`, `max-snippet` and `data-nosnippet`. These also change
  the normal search snippet.
- `Google-Extended` does not do this.

## Measuring

- **Google**: the generative AI performance report in Search Console.
- **Others**: referrals from `chatgpt.com`, `perplexity.ai`, `claude.ai` and
  `copilot.microsoft.com` in analytics, and crawler visits in server logs. Verify the IP
  address, because user agents are easy to fake.
- Asking a chatbot a question by hand is an anecdote. Answers vary with the user, the time
  and the wording. Use a fixed set of questions, repeat it, and report ranges.

## Sources

- [Google: optimizing for generative AI features](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)
- [Google: generative AI controls](https://developers.google.com/search/docs/fundamentals/gen-ai-controls)
- [OpenAI crawlers](https://developers.openai.com/api/docs/bots)
- [Anthropic crawlers](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler)
- [Perplexity crawlers](https://docs.perplexity.ai/docs/resources/perplexity-crawlers)
