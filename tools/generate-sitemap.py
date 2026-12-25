#!/usr/bin/env python3
"""
generate-sitemap.py — FixProsList sitemap from real pages only.

WHY: sitemap.xml previously carried 401 hash-route URLs (#/city/service),
which search engines cannot index. This script rebuilds the sitemap from
the actual files in the repo: homepage, blog index + posts, listing pages,
Miami service pages, quote pages and public root pages. Hash routes are
never emitted.

RUN (from repo root, after any publish / generator run):
    python3 tools/generate-sitemap.py
    python3 tools/generate-sitemap.py --lastmod-all 2026-12-11   # sitewide change

lastmod: preserved per-URL from the existing sitemap where present;
new URLs get today's date; --lastmod-all overrides every entry (use only
when every page genuinely changed, e.g. a sitewide template update).
"""
import argparse
import os
import re
import sys
from datetime import date

SITE = "https://fixproslist.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_PAGES = ["privacy.html", "terms.html", "partner-rules.html",
              "partner-system.html", "data-deletion.html",
              "about.html", "contact.html"]


def collect_urls():
    urls = [SITE + "/"]
    for slug in ("bathroom-remodel-quotes", "replacement-windows-quotes",
                 "leave-a-review", "claim-your-listing", "tools",
                 "search", "cities", "service-lines", "services"):
        if os.path.isfile(os.path.join(ROOT, slug, "index.html")):
            urls.append(f"{SITE}/{slug}/")
    # Real city/service landing pages: /<city>/<service>/ (Miami pages
    # plus Stage 2 pages from tools/generate-city-pages.py, built only
    # where >=3 actual listings exist).
    for city in sorted(os.listdir(ROOT)):
        city_dir = os.path.join(ROOT, city)
        if city in ("blog", "listing", "tools", "assets") or not os.path.isdir(city_dir):
            continue
        if os.path.isfile(os.path.join(city_dir, "index.html")):
            urls.append(f"{SITE}/{city}/")
        for d in sorted(os.listdir(city_dir)):
            if os.path.isfile(os.path.join(city_dir, d, "index.html")):
                urls.append(f"{SITE}/{city}/{d}/")
    blog = os.path.join(ROOT, "blog")
    if os.path.isfile(os.path.join(blog, "index.html")):
        urls.append(SITE + "/blog/")
    if os.path.isdir(blog):
        for d in sorted(os.listdir(blog)):
            if os.path.isfile(os.path.join(blog, d, "index.html")):
                urls.append(f"{SITE}/blog/{d}/")
            sub = os.path.join(blog, d)
            if os.path.isdir(sub):
                for e in sorted(os.listdir(sub)):
                    if os.path.isfile(os.path.join(sub, e, "index.html")):
                        urls.append(f"{SITE}/blog/{d}/{e}/")
    listing = os.path.join(ROOT, "listing")
    if os.path.isdir(listing):
        for fn in sorted(os.listdir(listing)):
            if fn.endswith(".html"):
                urls.append(f"{SITE}/listing/{fn}")
    for fn in ROOT_PAGES:
        if os.path.isfile(os.path.join(ROOT, fn)):
            urls.append(f"{SITE}/{fn}")
    return urls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lastmod-all", metavar="YYYY-MM-DD",
                    help="set this lastmod on every URL (sitewide change)")
    args = ap.parse_args()
    today = date.today().isoformat()

    sm_path = os.path.join(ROOT, "sitemap.xml")
    old_lastmod = {}
    if os.path.isfile(sm_path):
        old = open(sm_path, encoding="utf-8").read()
        for block in re.findall(r"<url>.*?</url>", old, re.S):
            loc = re.search(r"<loc>([^<]+)</loc>", block)
            lm = re.search(r"<lastmod>([^<]+)</lastmod>", block)
            if loc and lm:
                old_lastmod[loc.group(1)] = lm.group(1)

    urls = list(dict.fromkeys(collect_urls()))
    assert not any("#" in u for u in urls), "hash URL leaked into sitemap"
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        lm = args.lastmod_all or old_lastmod.get(u, today)
        lines.append("  <url>")
        lines.append(f"    <loc>{u}</loc>")
        lines.append(f"    <lastmod>{lm}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    with open(sm_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"sitemap.xml written: {len(urls)} real URLs, 0 hash URLs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
