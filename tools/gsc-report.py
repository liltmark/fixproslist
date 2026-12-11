#!/usr/bin/env python3
"""
gsc-report.py — FixProsList Search Console weekly panel (Stage 1).

Reads a Search Console "Pages" CSV export (Performance > Pages > Export)
and splits impressions / clicks / CTR / position by page type, so Stage 2+
changes can be measured per section instead of sitewide only.

RUN:
    python3 tools/gsc-report.py path/to/gsc-pages-export.csv
    python3 tools/gsc-report.py export.csv --indexed 254 --not-indexed 424

No credentials are stored or needed; the export is manual until GSC API
OAuth for the property owner account is connected.
Baseline (4 Dec 2026, existing records): 254 indexed / 424 not indexed.
"""
import argparse
import csv
import sys
from collections import defaultdict


def page_type(url):
    if "/listing/" in url:
        return "listing"
    if "/blog/" in url:
        return "blog"
    if "/miami/" in url:
        return "miami-service"
    if "quotes" in url:
        return "quote"
    if url.rstrip("/").endswith("fixproslist.com"):
        return "homepage"
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--indexed", type=int)
    ap.add_argument("--not-indexed", type=int)
    args = ap.parse_args()

    agg = defaultdict(lambda: {"pages": 0, "clicks": 0, "impressions": 0, "pos_w": 0.0})
    with open(args.csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = {c.lower().strip(): c for c in (reader.fieldnames or [])}
        def pick(row, *names):
            for n in names:
                if n in cols:
                    return row[cols[n]]
            return ""
        for row in reader:
            url = pick(row, "top pages", "page", "url").strip()
            if not url:
                continue
            clicks = float(pick(row, "clicks") or 0)
            impr = float(pick(row, "impressions") or 0)
            pos = float(pick(row, "position", "average position") or 0)
            a = agg[page_type(url)]
            a["pages"] += 1
            a["clicks"] += clicks
            a["impressions"] += impr
            a["pos_w"] += pos * impr

    print(f"{'Page type':<16}{'Pages':>7}{'Clicks':>9}{'Impr.':>10}{'CTR':>8}{'Avg pos':>9}")
    for kind in sorted(agg):
        a = agg[kind]
        ctr = (a["clicks"] / a["impressions"] * 100) if a["impressions"] else 0
        pos = (a["pos_w"] / a["impressions"]) if a["impressions"] else 0
        print(f"{kind:<16}{a['pages']:>7}{a['clicks']:>9.0f}{a['impressions']:>10.0f}"
              f"{ctr:>7.2f}%{pos:>9.1f}")
    if args.indexed is not None:
        print(f"\nIndexed: {args.indexed}  Not indexed: {args.not_indexed}  "
              f"(baseline 4 Dec 2026: 254 / 424)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
