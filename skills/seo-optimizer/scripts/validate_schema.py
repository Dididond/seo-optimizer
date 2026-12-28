#!/usr/bin/env python3
"""Validate JSON-LD structured data against Google's rich result requirements.

    python validate_schema.py https://example.com/product
    python validate_schema.py dist/index.html schema.json

Accepts URLs, HTML files and .json / .jsonld files. Exits 1 if any error is found.
It is a fast first pass; confirm with https://search.google.com/test/rich-results.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterator, List, NamedTuple, Tuple

from seolib import HttpFetcher, Page, normalize_url, use_utf8_output


class Issue(NamedTuple):
    severity: str  # error | warning | info
    path: str
    message: str


# Required properties. A tuple means "at least one of these".
REQUIRED = {
    "AggregateRating": ["ratingValue", ("ratingCount", "reviewCount")],
    "BreadcrumbList": ["itemListElement"],
    "Course": ["name", "description"],
    "DiscussionForumPosting": ["author", "datePublished", ("text", "image", "video")],
    "Event": ["name", "startDate", "location"],
    "JobPosting": [
        "title",
        "description",
        "datePosted",
        "hiringOrganization",
        ("jobLocation", "applicantLocationRequirements"),
    ],
    "LocalBusiness": ["name", "address"],
    "Product": ["name", ("offers", "review", "aggregateRating")],
    "ProfilePage": ["mainEntity"],
    "QAPage": ["mainEntity"],
    "Recipe": ["name", "image"],
    "Review": ["author", "reviewRating"],
    "SoftwareApplication": ["name", "offers", ("aggregateRating", "review")],
    "VideoObject": ["name", "thumbnailUrl", "uploadDate"],
}

RECOMMENDED = {
    "Article": ["headline", "image", "datePublished", "dateModified", "author"],
    "Event": ["endDate", "eventStatus", "image", "offers"],
    "LocalBusiness": ["telephone", "openingHoursSpecification", "geo", "url"],
    "Organization": ["url", "logo", "sameAs"],
    "Product": ["image", "description", "brand"],
    "Recipe": ["recipeIngredient", "recipeInstructions", "totalTime"],
    "VideoObject": ["description", "duration"],
}

SUBTYPES = {
    "BlogPosting": "Article",
    "NewsArticle": "Article",
    "TechArticle": "Article",
    "MobileApplication": "SoftwareApplication",
    "WebApplication": "SoftwareApplication",
    "VideoGame": "SoftwareApplication",
    "OnlineStore": "Organization",
    "Corporation": "Organization",
    "CriticReview": "Review",
    "UserReview": "Review",
    "BusinessEvent": "Event",
    "MusicEvent": "Event",
    "SportsEvent": "Event",
    "TheaterEvent": "Event",
    "Dentist": "LocalBusiness",
    "Hotel": "LocalBusiness",
    "LegalService": "LocalBusiness",
    "MedicalClinic": "LocalBusiness",
    "Plumber": "LocalBusiness",
    "ProfessionalService": "LocalBusiness",
    "RealEstateAgent": "LocalBusiness",
    "Restaurant": "LocalBusiness",
    "Store": "LocalBusiness",
}

RETIRED = {
    "ClaimReview": "Google dropped the fact check rich result in 2025",
    "FAQPage": "Google stopped showing FAQ rich results on May 7, 2026",
    "HowTo": "Google dropped HowTo rich results in 2023",
    "SearchAction": "Google dropped the sitelinks search box in 2024",
    "SpecialAnnouncement": "Google dropped special announcements in July 2025",
}

DATE = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?")
PLACEHOLDER = re.compile(r"\{\{.*?\}\}|\[(?:your|insert)\b.*?\]|lorem ipsum", re.I)


def types_of(node: dict) -> List[str]:
    value = node.get("@type", [])
    values = value if isinstance(value, list) else [value]
    return [re.sub(r"^(?:https?://schema\.org/|schema:)", "", v) for v in values if isinstance(v, str)]


def walk(value: Any, path: str = "$") -> Iterator[Tuple[str, dict]]:
    if isinstance(value, dict):
        yield path, value
        for key, child in value.items():
            yield from walk(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk(child, f"{path}[{index}]")


def _present(node: dict, prop: str) -> bool:
    return node.get(prop) not in (None, "", [], {})


def _check_values(path: str, node: dict) -> Iterator[Issue]:
    for key, value in node.items():
        for item in value if isinstance(value, list) else [value]:
            if not isinstance(item, str):
                continue
            if PLACEHOLDER.search(item):
                yield Issue("error", f"{path}.{key}", f"placeholder left in value: {item[:60]!r}")
            elif re.match(r"(?:date|upload|start|end|valid)\w*(?:Date|Posted|Published|Modified|Through)$", key):
                if not DATE.fullmatch(item):
                    yield Issue("error", f"{path}.{key}", f"not an ISO 8601 date: {item!r}")
    price = node.get("price")
    if isinstance(price, str) and price and not re.fullmatch(r"\d+(?:\.\d+)?", price):
        yield Issue("error", f"{path}.price", f"use a plain number such as 1299.00, not {price!r}")


def _check_type(path: str, node: dict, name: str) -> Iterator[Issue]:
    kind = SUBTYPES.get(name, name)
    if name in RETIRED:
        yield Issue("info", path, f"{name}: {RETIRED[name]}; valid markup, but no rich result")
    for prop in REQUIRED.get(kind, []):
        options = prop if isinstance(prop, tuple) else (prop,)
        if not any(_present(node, option) for option in options):
            yield Issue("error", path, f"{name} is missing required {' or '.join(options)}")
    absent = [prop for prop in RECOMMENDED.get(kind, []) if not _present(node, prop)]
    if absent:
        yield Issue("info", path, f"{name} could also include {', '.join(absent)}")

    if kind == "Offer":
        if not _present(node, "price") and not _present(node, "priceSpecification"):
            yield Issue("error", path, "Offer is missing required price")
        if _present(node, "price") and not _present(node, "priceCurrency"):
            yield Issue("error", path, "Offer has a price but no priceCurrency")
        if not _present(node, "availability"):
            yield Issue("info", path, "Offer could also include availability")
    elif kind == "BreadcrumbList":
        items = node.get("itemListElement")
        items = items if isinstance(items, list) else [items]
        for index, item in enumerate(items):
            where = f"{path}.itemListElement[{index}]"
            if not isinstance(item, dict):
                continue
            nested = item.get("item")
            if not _present(item, "position"):
                yield Issue("error", where, "breadcrumb item is missing position")
            if not _present(item, "name") and not (isinstance(nested, dict) and _present(nested, "name")):
                yield Issue("error", where, "breadcrumb item is missing name")
            if not _present(item, "item") and index < len(items) - 1:
                yield Issue("error", where, "only the last breadcrumb may omit item")


def validate(data: Any) -> List[Issue]:
    """Validate one parsed JSON-LD document."""
    issues: List[Issue] = []
    roots = data if isinstance(data, list) else [data]
    for root in roots:
        if not isinstance(root, dict):
            return [Issue("error", "$", "JSON-LD must be an object or a list of objects")]
        if "schema.org" not in json.dumps(root.get("@context", "")):
            issues.append(Issue("error", "$", '@context should be "https://schema.org"'))
        if not types_of(root) and "@graph" not in root:
            issues.append(Issue("error", "$", "top-level object has no @type"))
    for path, node in walk(data):
        issues.extend(_check_values(path, node))
        if set(node) <= {"@id", "@type"}:  # a reference to a node defined elsewhere
            continue
        for name in types_of(node):
            issues.extend(_check_type(path, node, name))
    return issues


def validate_block(raw: str) -> Tuple[List[str], List[Issue]]:
    """Return (all @types found, issues) for the raw text of one JSON-LD script."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, RecursionError) as exc:
        return [], [Issue("error", "$", f"invalid JSON: {exc}")]
    return [name for _, node in walk(data) for name in types_of(node)], validate(data)


def load_blocks(source: str) -> List[str]:
    if re.match(r"https?://", source, re.I):
        url = normalize_url(source)
        if not url:
            raise OSError("not a valid URL")
        response = HttpFetcher().fetch(url)
        if response.status != 200:
            raise OSError(response.error or f"HTTP {response.status}")
        return Page(response.text(), response.final_url).json_ld
    text = Path(source).read_text(encoding="utf-8-sig")
    if source.lower().endswith((".json", ".jsonld")):
        return [text]
    return Page(text, "https://example.com/").json_ld


def main(argv=None) -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sources", nargs="+", help="URL, HTML file or JSON-LD file")
    parser.add_argument("--json", action="store_true", help="print machine-readable output")
    args = parser.parse_args(argv)

    failed, results = False, []
    for source in args.sources:
        try:
            blocks = load_blocks(source)
        except (OSError, UnicodeDecodeError) as exc:
            print(f"error: cannot read {source}: {exc}", file=sys.stderr)
            return 2
        for index, raw in enumerate(blocks, 1):
            types, issues = validate_block(raw)
            failed = failed or any(issue.severity == "error" for issue in issues)
            results.append(
                {"source": source, "block": index, "types": types, "issues": [i._asdict() for i in issues]}
            )
        if not blocks:
            results.append({"source": source, "block": 0, "types": [], "issues": []})

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return int(failed)
    for result in results:
        if not result["block"]:
            print(f"{result['source']}: no JSON-LD found")
            continue
        print(f"{result['source']} block {result['block']}: {', '.join(result['types']) or 'no types'}")
        for issue in result["issues"]:
            print(f"  {issue['severity'].upper():8}{issue['path']}: {issue['message']}")
        if not result["issues"]:
            print("  OK")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
