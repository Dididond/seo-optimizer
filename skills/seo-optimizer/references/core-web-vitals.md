# Core Web Vitals

| Metric | Measures | Good | Poor |
| --- | --- | --- | --- |
| LCP | When the main content appears | 2.5 s or less | Over 4 s |
| INP | How fast the page reacts to input | 200 ms or less | Over 500 ms |
| CLS | How much the layout jumps | 0.1 or less | Over 0.25 |

A page passes when all three are good for at least 75% of real visits, measured over 28 days.
Mobile and desktop are judged separately.

**Field data decides, and lab data explains.** A Lighthouse score is one simulated load. It
cannot measure INP, and Google does not rank by it. Expect field data to move over about four
weeks after a fix.

Page experience is one signal among many. Good content on an average page usually beats weak
content on a fast one. Fix poor results first, and do not chase a score of 100.

## LCP

Find the LCP element first (Performance panel in DevTools), then the slow part:

| Slow part | Fix |
| --- | --- |
| Server response over 0.8 s | Cache HTML at the edge, speed up queries, remove redirects |
| Image found late | Put it in the HTML as `<img>`, not as a CSS background or through JavaScript |
| Image starts late | `fetchpriority="high"`, and never `loading="lazy"` on the LCP image |
| Image loads slowly | AVIF or WebP, correct size with `srcset` and `sizes`, a CDN |
| Rendering is blocked | Inline critical CSS, `defer` scripts, remove unused CSS |
| Text waits for a font | `font-display: swap`, preload one or two WOFF2 files, self-host |

## INP

- Break up tasks over 50 ms, and yield with `scheduler.yield()` or `setTimeout`.
- Show visual feedback first, then do the slow work.
- Ship less JavaScript: split by route, hydrate only interactive parts, and remove unused
  third-party tags. Tag managers and chat widgets are common causes.
- Avoid reading layout right after writing styles in a loop.
- Keep the DOM small, and use `content-visibility: auto` for long pages.

## CLS

- Set `width` and `height` or `aspect-ratio` on images, video, ads and embeds.
- Reserve space for banners and late content, or overlay it.
- Use `size-adjust` on the fallback font to match the web font.
- Animate `transform`, not `top`, `height` or `margin`.

## Measuring

`scripts/core_web_vitals.py URL` returns field data and lab opportunities. If there is no
field data, the site has too little Chrome traffic. Say so, and use lab data only as a hint.
For continuous data, add the [`web-vitals`](https://github.com/GoogleChrome/web-vitals)
library and send results to the user's analytics.

## Sources

- [Web Vitals](https://web.dev/articles/vitals)
- [Optimize LCP](https://web.dev/articles/optimize-lcp),
  [INP](https://web.dev/articles/optimize-inp),
  [CLS](https://web.dev/articles/optimize-cls)
