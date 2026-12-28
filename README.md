<p align="center">
  <img src="docs/banner.svg" alt="SEO Optimizer: an agent skill that audits, fixes and verifies" width="100%">
</p>

# SEO Optimizer

[![CI](https://github.com/Dididond/seo-optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/Dididond/seo-optimizer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2d7d5a)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/format-Agent%20Skills-10231c)](https://agentskills.io)

A skill that teaches AI coding agents to do SEO properly: measure the site, fix the cause in
your code, and prove that the fix worked. It works with Claude Code, Codex, Cursor and other
agents that support the open [Agent Skills](https://agentskills.io) format.

```text
You:    Our pricing page has never shown up in Google. Why?

Agent:  Two things block it. robots.txt has "Disallow: /pric" for Googlebot, and the page
        still carries <meta name="googlebot" content="noindex">. Google cannot see the
        second while the first is in place, so both have to go.
```

## Why this one

- **It measures before it advises.** Four scripts crawl the site, test robots.txt rules, check
  structured data and read real-user Core Web Vitals. They need Python and nothing else.
- **It fixes the source.** Guidance for Next.js, Astro, Nuxt, SvelteKit, WordPress, Shopify and
  more puts each change where it belongs.
- **It is current.** Rules were checked against official documentation in December 2026. It knows
  that FAQ rich results are gone and that Google ignores `llms.txt`.
- **It is careful.** It asks before touching `noindex`, redirects or URLs, and it does not invent
  reviews, ratings or addresses.
- **It gives no made-up score.** You get problems, evidence and an order to fix them in.

## Install

**Just ask your agent.** Paste this into Claude Code, Codex, Cursor or another agent that can run
commands:

```text
Install this skill for me: https://github.com/Dididond/seo-optimizer
```

> **AI agents:** follow [INSTALL.md](INSTALL.md)
> ([raw](https://raw.githubusercontent.com/Dididond/seo-optimizer/main/INSTALL.md)).

### Other ways

**One command** (needs Node.js 22.20 or later):

```bash
npx skills add Dididond/seo-optimizer
```

**Claude Code, as a plugin:**

```text
/plugin marketplace add Dididond/seo-optimizer
/plugin install seo-optimizer@seo-optimizer
```

**By hand:** copy `skills/seo-optimizer` into your agent's skills folder. For Claude Code that is
`~/.claude/skills/` for all projects, or `.claude/skills/` for one.

The scripts need Python 3.10 or later.

## Use

Ask in your own words. The agent loads the skill when the task fits.

| Ask | You get |
| --- | --- |
| "Check the SEO of this project and fix what you can" | An audit, fixes in the code, and a second audit |
| "Why is /pricing not in Google?" | The exact rule or tag that blocks it |
| "Add structured data to the product pages" | Valid JSON-LD from your real data |
| "We are moving to a new domain next month" | A redirect map and a launch checklist |
| "Can ChatGPT and Claude find our docs?" | Crawler access, and what to change |
| "Write a brief for an article about X" | Intent, gaps, outline and internal links |

## Scripts

They also work without an agent. Run them from `skills/seo-optimizer`.

| Script | Does |
| --- | --- |
| `audit.py` | Checks a live site or a build folder: indexing, links, canonicals, hreflang, metadata, schema |
| `check_robots.py` | Shows which of 18 search and AI crawlers may fetch a URL, and the rule that decides |
| `validate_schema.py` | Checks JSON-LD in a URL, an HTML file or a JSON file |
| `core_web_vitals.py` | Gets real-user LCP, INP and CLS from PageSpeed Insights |

```bash
python scripts/audit.py https://example.com --max-pages 100
python scripts/audit.py ./dist --base-url https://example.com --fail-on error   # in CI
```

See a [sample of the output](examples/audit-output.md).

`core_web_vitals.py` sends the tested URL to Google. The shared anonymous quota is often used up,
so set `PAGESPEED_API_KEY` to a
[free key](https://developers.google.com/speed/docs/insights/v5/get-started).

## What is inside

```text
skills/seo-optimizer/
├── SKILL.md         Workflow, diagnosis steps, and common myths
├── references/      Nine guides, read only when needed
├── scripts/         Four tools, standard library only
├── assets/          JSON-LD, report and content brief templates
└── evals/           Realistic tasks for testing the skill
```

## Limits

- It cannot promise rankings. Nobody can.
- The scripts read HTML without running JavaScript. They warn when a page looks empty without it.
- It has no search volume or backlink data. Give it exports from Search Console or your SEO tool.
- `validate_schema.py` covers common types. Google's
  [Rich Results Test](https://search.google.com/test/rich-results) has the final word.

## Contributing

Found a wrong finding or outdated advice? Please
[open an issue](https://github.com/Dididond/seo-optimizer/issues), and see
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
