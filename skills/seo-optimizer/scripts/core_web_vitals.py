#!/usr/bin/env python3
"""Get Core Web Vitals for a public URL from Google's PageSpeed Insights API.

    python core_web_vitals.py https://example.com/
    python core_web_vitals.py https://example.com/ --strategy desktop

The URL is sent to Google. Set PAGESPEED_API_KEY to avoid the low anonymous quota.
Field data (real Chrome users, 75th percentile) decides pass or fail. Lab data is
only for diagnosis.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Optional
from urllib.parse import urlencode

from seolib import USER_AGENT, normalize_url, use_utf8_output

ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

# metric key -> (label, good, poor, divisor, unit)
FIELD = {
    "LARGEST_CONTENTFUL_PAINT_MS": ("LCP", 2500, 4000, 1000, "s"),
    "INTERACTION_TO_NEXT_PAINT": ("INP", 200, 500, 1, "ms"),
    "CUMULATIVE_LAYOUT_SHIFT_SCORE": ("CLS", 10, 25, 100, ""),  # the API returns CLS x 100
    "FIRST_CONTENTFUL_PAINT_MS": ("FCP", 1800, 3000, 1000, "s"),
    "EXPERIMENTAL_TIME_TO_FIRST_BYTE": ("TTFB", 800, 1800, 1000, "s"),
}
CORE = ("LCP", "INP", "CLS")
LAB = ("largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift", "speed-index")


def rate(value: float, good: float, poor: float) -> str:
    return "good" if value <= good else "poor" if value > poor else "needs improvement"


def summarize(data: dict) -> dict:
    experience = data.get("loadingExperience") or {}
    field = {}
    for key, (label, good, poor, divisor, unit) in FIELD.items():
        value = (experience.get("metrics") or {}).get(key, {}).get("percentile")
        if value is not None:
            field[label] = {"value": round(value / divisor, 3), "unit": unit, "rating": rate(value, good, poor)}
    # INP is absent on pages with little interaction; Google then judges LCP and CLS alone.
    verdict: Optional[bool] = None
    if "LCP" in field and "CLS" in field:
        verdict = all(field[m]["rating"] == "good" for m in CORE if m in field)
    lighthouse = data.get("lighthouseResult") or {}
    audits = lighthouse.get("audits") or {}
    ideas = []
    for audit in audits.values():
        savings = audit.get("metricSavings") or {}
        saved = max([v for v in savings.values() if isinstance(v, (int, float))] or [0])
        if saved > 0 and (audit.get("score") is None or audit["score"] < 0.9):
            ideas.append({"title": audit.get("title", ""), "savings": {k: v for k, v in savings.items() if v}})
    ideas.sort(key=lambda idea: -max(idea["savings"].values()))
    score = ((lighthouse.get("categories") or {}).get("performance") or {}).get("score")
    return {
        "field_scope": "origin" if experience.get("origin_fallback") else "url",
        "field": field,
        "passes_core_web_vitals": verdict,
        "lab": {key: audits[key].get("displayValue", "") for key in LAB if key in audits},
        "lab_score": None if score is None else round(score * 100),
        "opportunities": ideas[:8],
    }


def main(argv=None) -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--strategy", choices=("mobile", "desktop"), default="mobile")
    parser.add_argument("--json", action="store_true", help="print machine-readable output")
    args = parser.parse_args(argv)

    url = normalize_url(args.url if "://" in args.url else f"https://{args.url}")
    if not url:
        parser.error("not a valid http(s) URL")
    headers = {"User-Agent": USER_AGENT}
    if os.environ.get("PAGESPEED_API_KEY"):
        headers["X-Goog-Api-Key"] = os.environ["PAGESPEED_API_KEY"]
    query = urlencode({"url": url, "strategy": args.strategy, "category": "performance"})
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{ENDPOINT}?{query}", headers=headers), timeout=90) as raw:
            data = json.load(raw)
    except urllib.error.HTTPError as exc:
        try:
            detail = json.load(exc)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            detail = exc.reason
        hint = " Set PAGESPEED_API_KEY to raise the quota." if exc.code in (403, 429) else ""
        print(f"error: PageSpeed Insights returned HTTP {exc.code}: {detail}{hint}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"error: PageSpeed Insights request failed: {exc}", file=sys.stderr)
        return 2

    result = {"url": url, "strategy": args.strategy, **summarize(data)}
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(f"Core Web Vitals for {url} ({args.strategy})")
    if result["field"]:
        print(f"Field data, 75th percentile, scope: {result['field_scope']}")
        for label, metric in result["field"].items():
            print(f"  {label:5}{metric['value']}{metric['unit']}  {metric['rating']}")
    else:
        print("Field data: none. The site has too little Chrome traffic to be assessed.")
    verdict = {True: "PASS", False: "FAIL", None: "unknown (not enough field data)"}
    print(f"Assessment: {verdict[result['passes_core_web_vitals']]}")
    print(f"Lab score: {result['lab_score']} (one simulated load; use it for diagnosis only)")
    for key, value in result["lab"].items():
        print(f"  {key}: {value}")
    if result["opportunities"]:
        print("Largest lab opportunities:")
    for idea in result["opportunities"]:
        print(f"  - {idea['title']} ({', '.join(f'{k} {v}' for k, v in idea['savings'].items())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
