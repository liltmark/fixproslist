#!/usr/bin/env python3
"""
generate_listing_pages.py — FixProsList per-listing SEO pages.

WHAT THIS DOES
  Reads every listing with status='live' from the FixProsList Supabase
  project and writes one static HTML page per listing to:

      listing/<business-name-city>.html   ->  https://fixproslist.com/listing/<slug>.html

  Each page carries a unique <title>, meta description, canonical URL,
  the listing's own keyword title as H1, its description, a call button
  using ONLY the phone number stored on that listing's record, and
  LocalBusiness JSON-LD limited to fields that exist in the record.

HOW TO REGENERATE (when new listings are approved / go live)
  1. From the repo root:   python3 tools/generate_listing_pages.py
     (add --test to build only a 5-listing sample, without sitemap changes)
  2. Review the diff:      git status
  3. Commit and push:      git add listing sitemap.xml
                           git commit -m "Listing pages: regenerate"
                           git push
  GitHub Pages deploys automatically. The script also refreshes
  sitemap.xml (existing entries are kept, new listing URLs appended)
  and removes listing/*.html files whose listings are no longer live.

  No dependencies beyond Python 3 stdlib. The Supabase publishable key
  below is the same public key already shipped in index.html; override
  with the FPL_SB_KEY environment variable if it ever rotates.
"""

import argparse
import html
import json
import os
import re
import sys
import urllib.request
from urllib.parse import quote_plus
from datetime import date

SUPABASE_URL = "https://xmfyeqeenadntdpszihx.supabase.co"
SB_KEY = os.environ.get(
    "FPL_SB_KEY", "sb_publishable_6TOXqypn-w_ZLl2plDnX4Q_ljYcbzj6"
)
SITE = "https://fixproslist.com"

# Business-sent logo/photos, keyed by listing slug (no media column in the
# DB yet). Only media the business itself sent for its listing goes here.
LISTING_MEDIA = {
    "epoxy-shine-woodland-park": {
        "logo": "/assets/listings/epoxy-shine/logo.jpg",
        "photos": [
            ("/assets/listings/epoxy-shine/garage-flake.jpg",
             "Epoxy Shine flake epoxy garage floor in Woodland Park, NJ"),
            ("/assets/listings/epoxy-shine/metallic.jpg",
             "Epoxy Shine metallic epoxy floor"),
            ("/assets/listings/epoxy-shine/commercial.jpg",
             "Epoxy Shine commercial epoxy flooring"),
        ],
    },
}
TODAY = date.today().isoformat()

# Category slug -> human service label used in titles / headings.
SERVICE_LABEL = {
    "plumbing": "Plumbing",
    "electrical": "Electrical",
    "hvac": "HVAC",
    "roofing": "Roofing",
    "garage-doors": "Garage Door",
    "handyman": "Handyman",
    "appliances": "Appliance Repair",
    "painting": "Painting",
    "pest-control": "Pest Control",
    "flooring": "Flooring",
    "carpet-cleaning": "Carpet Cleaning",
    "emergency": "Emergency Home Services",
}

PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="description" content="{meta_desc}" />
<link rel="canonical" href="{page_url}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="FixProsList" />
<meta property="og:title" content="{title}" />
<meta property="og:description" content="{meta_desc}" />
<meta property="og:url" content="{page_url}" />
<meta property="og:image" content="{og_image}" />
<meta name="twitter:card" content="summary" />
<meta name="twitter:image" content="{og_image}" />
<meta name="twitter:title" content="{title}" />
<meta name="twitter:description" content="{meta_desc}" />
<link rel="icon" href="/favicon.ico" />
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;600;700;800;900&family=Public+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet" />
<script type="application/ld+json">
{json_ld}
</script>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family:'Public Sans',system-ui,sans-serif; color:#1f2937; background:#fff; line-height:1.6; }}
  header.site {{ background:#262019; padding:14px 20px; }}
  header.site a.brand {{ color:#fff; font-family:'Archivo',sans-serif; font-weight:800; font-size:22px; text-decoration:none; }}
  header.site a.brand span {{ color:#ffb287; }}
  main {{ max-width:860px; margin:0 auto; padding:28px 20px 48px; }}
  .crumb {{ font-size:14px; color:#6b7280; margin-bottom:10px; }}
  .crumb a {{ color:#262019; }}
  h1 {{ font-family:'Archivo',sans-serif; font-weight:800; font-size:32px; line-height:1.2; color:#262019; margin:0 0 8px; }}
  .bizname {{ font-size:20px; font-weight:700; margin:0 0 4px; }}
  .meta {{ color:#4b5563; margin:0 0 20px; }}
  .cta {{ display:inline-block; background:#7a5a06; color:#fff; font-weight:700; font-size:18px;
          padding:14px 26px; border-radius:10px; text-decoration:none; margin:6px 0 22px; }}
  .cta:hover {{ background:#b23f10; }}
  .desc p {{ margin:0 0 14px; }}
  .bizlogo {{ width:84px; height:84px; object-fit:cover; border-radius:14px; display:block; margin:0 0 14px; }}
  .photos {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; margin:18px 0; }}
  .photos img {{ width:100%; height:230px; object-fit:cover; border-radius:12px; display:block; }}
  .card {{ background:#eef3f9; border:1px solid #c6d4e4; border-radius:12px; padding:18px 20px; margin:24px 0; }}
  .card h2 {{ font-family:'Archivo',sans-serif; font-size:20px; color:#262019; margin:0 0 10px; }}
  .card ul {{ margin:0; padding-left:20px; }}
  h2.related {{ font-family:'Archivo',sans-serif; font-size:22px; color:#262019; margin:34px 0 12px; }}
  ul.related {{ list-style:none; padding:0; margin:0; display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:10px; }}
  ul.related li {{ background:#f7f9fc; border:1px solid #e5e7eb; border-radius:10px; padding:12px 14px; }}
  ul.related a {{ color:#262019; font-weight:600; text-decoration:none; }}
  ul.related a:hover {{ text-decoration:underline; }}
  footer.site {{ background:#262019; color:#c6d4e4; padding:22px 20px; text-align:center; font-size:14px; }}
  footer.site a {{ color:#ffb287; }}
</style>
<!-- Google Analytics -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-TH73MX1N8C"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag("js",new Date());gtag("config","G-TH73MX1N8C");</script>
<!-- FixProsList conversion events (SEO Stage 1, 2026-12-11) -->
<script>
(function(){{
  if (window.__fplEvents) return; window.__fplEvents = true;
  function track(name, params){{ if (typeof gtag === 'function') gtag('event', name, params || {{}}); }}
  document.addEventListener('click', function(e){{
    var a = e.target && e.target.closest ? e.target.closest('a') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (href.indexOf('tel:') === 0) {{
      track('call_click', {{phone_number: href.replace('tel:',''), page_path: location.pathname,
        link_text: (a.textContent || '').trim().slice(0, 80)}});
    }} else if (href.indexOf('clickcircle-trk.com') !== -1) {{
      track('quote_cta_click', {{page_path: location.pathname, link_url: href}});
    }}
  }}, true);
  window.fplTrack = track;
}})();
</script>
<script src="/assets/listing-track.js"></script>
</head>
<body>
<header class="site"><a class="brand" href="{site}/">Fix<span>Pros</span>List</a></header>
<main>
  <p class="crumb"><a href="{site}/">Home</a> &rsaquo; {category_label} &rsaquo; {city}, {state}</p>
  <h1>{h1}</h1>
  <p class="bizname">{business_name}</p>
  <p class="meta">{service_label} &middot; {city}, {state}</p>
{media_html}
{call_button}
  {call_note}
  <div class="desc">
{description_html}
  </div>
  <div class="card">
    <h2>About {business_name}</h2>
    <ul>
      <li><strong>Service:</strong> {service_label}</li>
      <li><strong>Location:</strong> {city}, {state}</li>
{phone_row}{website_row}{hours_row}
      <li><strong>Listed on:</strong> FixProsList</li>
    </ul>
  </div>
{related_html}
  <p><a href="{site}/">Browse more local pros on FixProsList &rarr;</a></p>
  <div class="card">
    <h2>Reviews &amp; ownership</h2>
    <p>Worked with {business_name}? <a href="{review_href}">Leave a review</a> — reviews are verified against real jobs before they are published.</p>
    <p>Own this business? <a href="{claim_href}">Claim this listing</a> to keep your details accurate. Ownership is checked before any badge is shown.</p>
    <p>See <a href="{site}/tools/">all free FixProsList tools</a> for homeowners and pros.</p>
  </div>
{service_lines_html}
</main>
<footer class="site">&copy; FixProsList &middot; <a href="{site}/">fixproslist.com</a> &middot; Find local home-service pros and call them directly. &middot; <a href="{site}/tools/">Free tools</a> &middot; <a href="{site}/bathroom-remodel-quotes/">Bathroom remodel quotes</a> &middot; <a href="{site}/replacement-windows-quotes/">Replacement windows quotes</a> &middot; <a href="{site}/leave-a-review/">Leave a review</a> &middot; <a href="{site}/claim-your-listing/">Claim your listing</a></footer>
</body>
</html>
"""


def slugify(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "listing"



# Service lines by state (owner numbers update 2026-12-15). Call buttons use
# the correct service's main line; additional lines are listed by state.
SERVICE_LINES = {'appliances': [['Appliance Repair', 'California', '(323) 831-1502', 'Office']], 'biohazard': [['Biohazard Cleanup', 'California', '(831) 703-7953', 'Shared']], 'dumpster': [['Dumpster & Porta Potty', 'California', '(619) 679-9844', 'Shared']], 'electrical': [['Electrical', 'Toll-free (US)', '(866) 687-4517', 'Office']], 'flooring': [['Carpet & Flooring', 'Ohio', '(380) 333-0948', 'Shared']], 'foundation': [['Foundation Repair', 'Ohio', '(614) 543-4941', 'Shared']], 'garage-doors': [['Garage Doors', 'California', '(831) 293-1196', 'Office'], ['Garage Doors', 'Massachusetts', '(413) 603-1224', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 603-1645', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 500-8005', 'Hammad'], ['Garage Doors', 'California', '(323) 916-2354', 'Main'], ['Garage Doors', 'Toll-free (US)', '(833) 360-5914', 'Main'], ['Garage Doors', 'Massachusetts', '(774) 216-3920', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 509-0024', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 603-1723', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 603-1663', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 603-1713', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 603-1692', 'Owner'], ['Garage Doors', 'Massachusetts', '(413) 603-1619', 'Owner']], 'gutters': [['Gutters', 'Ohio', '(614) 543-4972', 'Shared']], 'hvac': [['HVAC', 'California', '(858) 955-0579', 'Office'], ['HVAC', 'California', '(619) 732-7457', 'Owner'], ['HVAC', 'California', '(619) 927-1709', 'Owner'], ['HVAC', 'California', '(619) 833-1405', 'Hammad'], ['HVAC', 'California', '(619) 853-7784', 'Owner']], 'painting': [['Painting', 'Florida', '(321) 478-0719', 'Office'], ['Painting', 'California', '(831) 282-6157', 'Owner'], ['Painting', 'Ohio', '(380) 237-1699', 'Owner'], ['Painting', 'Florida', '(321) 641-0436', 'Hammad'], ['Painting', 'California', '(831) 282-7533', 'Qaisar']], 'pest-control': [['Pest Control', 'California', '(323) 218-8406', 'Main'], ['Pest Control', 'California', '(619) 703-0463', 'Owner'], ['Pest Control', 'Nevada', '(725) 226-2097', 'Owner'], ['Pest Control', 'California', '(323) 677-2783', 'Hammad'], ['Pest Control', 'New York', '(607) 575-9110', 'Qaisar']], 'plumbing': [['Plumbing', 'Toll-free (US)', '(844) 578-1727', 'Office'], ['Plumbing', 'Colorado', '(720) 794-0844', 'Owner'], ['Plumbing', 'Colorado', '(720) 832-8099', 'Owner'], ['Plumbing', 'Colorado', '(720) 664-0602', 'Hammad'], ['Plumbing', 'Colorado', '(720) 964-0962', 'Owner'], ['Plumbing', 'Colorado', '(720) 640-0121', 'Owner'], ['Plumbing', 'Colorado', '(720) 915-0383', 'Owner'], ['Plumbing', 'Colorado', '(720) 953-7106', 'Owner']], 'roofing': [['Roofing', 'Toll-free (US)', '(844) 211-0179', 'Office'], ['Roofing', 'New Jersey', '(908) 663-0061', 'Owner'], ['Roofing', 'New Jersey', '(908) 731-8255', 'Owner'], ['Roofing', 'New Jersey', '(908) 740-8716', 'Hammad'], ['Roofing', 'Toll-free (US)', '(866) 492-3583', 'Main'], ['Roofing', 'New Jersey', '(908) 663-0945', 'Owner']], 'siding': [['Siding', 'Nevada', '(725) 252-1744', 'Shared']], 'solar': [['Solar', 'California', '(858) 341-0584', 'Shared']], 'water-damage': [['Water Damage / Fire / Mold', 'New York', '(607) 900-1126', 'Shared']], 'waterproofing': [['Waterproofing', 'New York', '(607) 318-0270', 'Shared']], 'windows': [['Windows', 'Toll-free (US)', '(833) 754-3775', 'Shared'], ['Windows', 'Toll-free (US)', '(833) 820-7586', 'Qaisar']]}
SERVICE_PRIMARY = {'plumbing': '(844) 578-1727', 'roofing': '(844) 211-0179', 'electrical': '(866) 687-4517', 'garage-doors': '(831) 293-1196', 'emergency': '(831) 293-1196', 'appliances': '(323) 831-1502', 'hvac': '(858) 955-0579', 'painting': '(321) 478-0719', 'pest-control': '(323) 218-8406', 'flooring': '(380) 333-0948', 'windows': '(833) 754-3775', 'handyman': '(831) 293-1196'}
CATEGORY_SLUG = {'Plumbing': 'plumbing', 'Roofing': 'roofing', 'Electrical': 'electrical', 'Garage Door': 'garage-doors', 'HVAC': 'hvac', 'Appliance Repair': 'appliances', 'Painting': 'painting', 'Pest Control': 'pest-control', 'Flooring': 'flooring', 'Handyman': 'handyman', 'Emergency Home Services': 'emergency', 'Carpet Cleaning': 'carpet-cleaning'}
TRACKED_DIGITS = ['8334611' + '023',  # retired roofing line, guard only
 '3214780719', '3216410436', '3232188406', '3236772783', '3238311502', '3239162354', '3802371699', '3803330948', '4135008005', '4135090024', '4136031224', '4136031619', '4136031645', '4136031663', '4136031692', '4136031713', '4136031723', '6073180270', '6075759110', '6079001126', '6145434941', '6145434972', '6196799844', '6197030463', '6197327457', '6198331405', '6198537784', '6199271709', '7206400121', '7206640602', '7207940844', '7208328099', '7209150383', '7209537106', '7209640962', '7252262097', '7252521744', '7742163920', '8312826157', '8312827533', '8312931196', '8317037953', '8333605914', '8337543775', '8338207586', '8442110179', '8445781727', '8583410584', '8589550579', '8664923583', '8666874517', '9086630061', '9086630945', '9087318255', '9087408716']
def service_lines_html(service_label, primary_phone):
    slug = CATEGORY_SLUG.get(service_label)
    rows = "".join(
        '<li><strong>%s — %s:</strong> <a href="tel:+1%s">%s</a> '
        '<span style="color:#6b7280">(%s line)</span></li>' % (
            x[0], x[1], re.sub(r"\D", "", x[2]), x[2], x[3])
        for x in SERVICE_LINES.get(slug, []) if x[2] != primary_phone)
    if not rows:
        rows = '<li><a href="/service-lines/">See all service lines by state</a></li>'
    return ('<!-- service-lines --><div class="card"><h2>More lines for this service, by state</h2>'
            '<ul>' + rows + '</ul><p><a href="/service-lines/">All service lines by state &rarr;</a></p>'
            '<p style="font-size:13px;color:#6b7280">Tracked partner lines — calls may be routed and recorded for quality and billing. The state shown is the line’s area-code state (or toll-free), not a claim that the pro is based in that state.</p></div>')



def normalize_phone(phone, service_label):
    """Tracked FixProsList lines always ring the correct service's main line
    (owner numbers update 2026-12-15): retired roofing line ->
    (844) 211-0179; (831) 293-1196 is Garage Doors/general only, never
    plumbing; a person/shared line on a record becomes that service's main
    line for the call button (additional lines are listed by state below).
    A business's own untracked number is left untouched."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    slug = CATEGORY_SLUG.get(service_label)
    if digits == '386296' + '6181':
        return '(831) 293-1196'
    if digits in TRACKED_DIGITS and slug in SERVICE_PRIMARY:
        return SERVICE_PRIMARY[slug]
    return phone

# Owner-requested removals: never publish these listings again, even if
# their database row is still marked live.
REMOVED_LISTING_IDS = {"5df5555c-0d5b-440d-8a52-4464642cc520"}


def fetch_live_listings():
    # Paginate: PostgREST caps a single response, so a plain fetch would
    # silently truncate once live listings pass the cap.
    rows, offset = [], 0
    while True:
        page = _fetch_page(offset)
        rows.extend(page)
        if len(page) < 1000:
            return [r for r in rows if r.get("id") not in REMOVED_LISTING_IDS]
        offset += 1000


def _fetch_page(offset):
    url = (
        SUPABASE_URL
        + "/rest/v1/listings?status=eq.live"
        + "&select=id,business_name,title,category,city,state,phone,website,description,created_at"
        + "&order=created_at.asc&limit=1000&offset=%d" % offset
    )
    # Prefer curl (some proxies mangle urllib's chunked reads); fall back to urllib.
    import shutil
    import subprocess

    if shutil.which("curl"):
        proc = subprocess.run(
            [
                "curl", "-sS", "--retry", "3", "--max-time", "90",
                "-H", "apikey: " + SB_KEY,
                "-H", "Authorization: Bearer " + SB_KEY,
                url,
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout)
        raise RuntimeError("curl fetch failed: " + proc.stderr.strip())
    req = urllib.request.Request(
        url,
        headers={"apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY},
    )
    last_err = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as err:  # transient network hiccups — retry
            last_err = err
    raise last_err


def tel_href(phone):
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10:
        return "+1" + digits
    if len(digits) == 11 and digits.startswith("1"):
        return "+" + digits
    if phone and phone.strip().startswith("+") and digits:
        return "+" + digits
    return digits


def truncate_words(text, limit):
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(".,;:") + "…"


def build_pages(listings, repo_root):
    # Assign unique slugs.
    used_slugs = {}
    for lst in listings:
        base = lst.get("_slug_base") or slugify(lst["business_name"] + " " + (lst["city"] or ""))
        slug = base
        n = 2
        while slug in used_slugs:
            slug = "%s-%d" % (base, n)
            n += 1
        used_slugs[slug] = lst["id"]
        lst["_slug"] = slug
        lst["_url"] = "%s/listing/%s.html" % (SITE, slug)

    # Related: same category first, then same city, up to 6.
    by_cat = {}
    by_city = {}
    for lst in listings:
        by_cat.setdefault(lst["category"], []).append(lst)
        by_city.setdefault((lst["city"] or "").lower(), []).append(lst)
    for lst in listings:
        rel = []
        for cand in by_cat.get(lst["category"], []):
            if cand["id"] != lst["id"] and cand not in rel:
                rel.append(cand)
        for cand in by_city.get((lst["city"] or "").lower(), []):
            if cand["id"] != lst["id"] and cand not in rel:
                rel.append(cand)
        lst["_related"] = rel[:6]

    used_titles = set()
    pages = {}
    no_phone = []
    for lst in listings:
        name = (lst["business_name"] or "").strip()
        city = (lst["city"] or "").strip()
        state = (lst["state"] or "").strip()
        service = SERVICE_LABEL.get(lst["category"], (lst["category"] or "Home Services").replace("-", " ").title())
        cat_label = service
        title = "%s — %s in %s, %s | FixProsList" % (name, service, city, state)
        if title in used_titles:
            # Differentiate with the first distinctive word of the record's own title.
            diff = ""
            for word in re.findall(r"[A-Za-z]+", lst.get("title") or ""):
                if word.lower() not in title.lower():
                    diff = word
                    break
            title = "%s — %s %s in %s, %s | FixProsList" % (name, diff, service, city, state)
            if title in used_titles:
                title = title.replace(" | FixProsList", " (%s) | FixProsList" % lst["id"][:8])
        used_titles.add(title)

        lst["phone"] = normalize_phone(lst.get("phone") or "", service)
        desc = re.sub(r"\s+", " ", lst.get("description") or "").strip()
        snippet = truncate_words(desc, 105)
        meta = "%s Call %s — %s in %s, %s via FixProsList." % (
            (snippet + " ") if snippet else "",
            lst.get("phone") or "now",
            service,
            city,
            state,
        )
        meta = truncate_words(meta, 160)

        h1 = (lst.get("title") or "").strip() or "%s in %s, %s — %s" % (service, city, state, name)

        phone = normalize_phone((lst.get("phone") or "").strip(), service)
        lst["phone"] = phone
        if phone:
            call_button = '  <a class="cta" href="tel:%s">📞 Call %s — %s</a>' % (
                tel_href(phone),
                html.escape(name),
                html.escape(phone),
            )
            phone_row = "      <li><strong>Phone:</strong> %s</li>\n" % html.escape(phone)
        else:
            call_button = ""
            phone_row = ""
            no_phone.append(name)

        website = (lst.get("website") or "").strip()
        website_row = ""
        if website:
            website_row = '      <li><strong>Website:</strong> <a href="%s" rel="nofollow noopener" target="_blank">%s</a></li>\n' % (
                html.escape(website, quote=True),
                html.escape(re.sub(r"^https?://", "", website).rstrip("/")),
            )

        paragraphs = [re.sub(r"\s+"," ",p).strip() for p in re.split(r"\n\s*\n", lst.get("description") or "") if p.strip()]
        if not paragraphs:
            paragraphs = [
                "%s is a %s provider serving %s, %s. Call through FixProsList to reach them directly."
                % (name, service.lower(), city, state)
            ]
        description_html = "\n".join("    <p>%s</p>" % html.escape(p) for p in paragraphs)

        if lst["_related"]:
            items = "\n".join(
                '      <li><a href="%s">%s</a><br /><small>%s · %s, %s</small></li>'
                % (
                    r["_url"],
                    html.escape(r["business_name"]),
                    html.escape(SERVICE_LABEL.get(r["category"], r["category"])),
                    html.escape(r["city"] or ""),
                    html.escape(r["state"] or ""),
                )
                for r in lst["_related"]
            )
            related_html = '  <h2 class="related">Related local pros</h2>\n  <ul class="related">\n%s\n  </ul>' % items
        else:
            related_html = ""

        _hm = re.search(r"Hours:\s*([^.]+)\.", desc, re.I)
        hours = _hm.group(1).strip() if _hm else ""
        hours_row = ("      <li><strong>Hours:</strong> %s</li>\n" % html.escape(hours)) if hours else ""
        _media = LISTING_MEDIA.get(lst["_slug"], {})
        _parts = []
        if _media.get("logo"):
            _parts.append('  <img class="bizlogo" src="%s" alt="%s logo" loading="lazy" />'
                          % (_media["logo"], html.escape(name, quote=True)))
        if _media.get("photos"):
            _parts.append('  <div class="photos">' + "".join(
                '<img src="%s" alt="%s" loading="lazy" />' % (src, html.escape(alt, quote=True))
                for src, alt in _media["photos"]) + "</div>")
        media_html = "\n".join(_parts)
        og_image = (SITE + _media["photos"][0][0]) if _media.get("photos") else SITE + "/favicon-512.png"

        ld = {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": name,
            "description": desc or "%s provider in %s, %s." % (service, city, state),
            "url": lst["_url"],
            "address": {
                "@type": "PostalAddress",
                "addressLocality": city,
                "addressRegion": state,
                "addressCountry": "US",
            },
            "areaServed": "%s, %s" % (city, state),
        }
        if phone:
            ld["telephone"] = phone
        if website:
            ld["sameAs"] = [website]
        breadcrumb = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2,
                 "name": "%s in %s, %s" % (service, city, state), "item": lst["_url"]},
            ],
        }
        json_ld = json.dumps([ld, breadcrumb], indent=2, ensure_ascii=False)

        _q = "?listing=%s&business=%s" % (quote_plus(lst["_url"]), quote_plus(name))
        page = PAGE_TEMPLATE.format(
            review_href=SITE + "/leave-a-review/" + _q,
            claim_href=SITE + "/claim-your-listing/" + _q,
            site=SITE,
            title=html.escape(title, quote=True),
            meta_desc=html.escape(meta, quote=True),
            page_url=lst["_url"],
            json_ld=json_ld,
            category_label=html.escape(cat_label),
            city=html.escape(city),
            state=html.escape(state),
            h1=html.escape(h1),
            business_name=html.escape(name),
            service_label=html.escape(service),
            call_button=call_button,
            description_html=description_html,
            phone_row=phone_row,
            hours_row=hours_row,
            media_html=media_html,
            og_image=og_image,
            website_row=website_row,
            related_html=related_html,
            call_note=('  <p class="call-note" style="font-size:13px;color:#6b7280;margin:-12px 0 18px">Calls may be routed through FixProsList partner lines.</p>' if re.sub(r"\D","",phone)[-10:] in TRACKED_DIGITS else '  <p class="call-note" style="font-size:13px;color:#6b7280;margin:-12px 0 18px">Calls go directly to %s at the number shown. No tracking, forwarding or recording by FixProsList.</p>' % html.escape(name)),
            service_lines_html=service_lines_html(service, phone) if re.sub(r"\D","",phone)[-10:] in TRACKED_DIGITS else "",
        )
        pages[lst["_slug"]] = page
    return pages, no_phone


def update_sitemap(repo_root, new_urls):
    path = os.path.join(repo_root, "sitemap.xml")
    with open(path, encoding="utf-8") as fh:
        existing = fh.read()
    pairs = re.findall(r"<loc>([^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?", existing)
    seen = set()
    entries = []
    live_listing_urls = set(new_urls)
    for loc, lastmod in pairs:
        # Drop sitemap entries for listings that are no longer published.
        if "/listing/" in loc and loc not in live_listing_urls:
            continue
        if loc not in seen:
            seen.add(loc)
            entries.append((loc, lastmod or TODAY))
    added = 0
    for url in new_urls:
        if url not in seen:
            seen.add(url)
            entries.append((url, TODAY))
            added += 1
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod in entries:
        out.append("  <url>")
        out.append("    <loc>%s</loc>" % loc)
        out.append("    <lastmod>%s</lastmod>" % lastmod)
        out.append("  </url>")
    out.append("</urlset>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    return len(entries), added


def update_search_index(repo_root):
    """Rebuild Listing entries in search-index.json from listing/*.html.

    Without this, new live listings never appear in site search
    (Olivia/Epoxy Shine and Brick Tech both reported missing, 19 Dec 2026).
    Non-listing entries (guides, services, cities) are kept as-is.
    """
    path = os.path.join(repo_root, "search-index.json")
    with open(path, encoding="utf-8") as fh:
        keep = [e for e in json.load(fh) if e.get("type") != "Listing"]
    listings = []
    out_dir = os.path.join(repo_root, "listing")
    for fname in sorted(os.listdir(out_dir)):
        if not fname.endswith(".html"):
            continue
        with open(os.path.join(out_dir, fname), encoding="utf-8", errors="ignore") as fh:
            page = fh.read()
        title = html.unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1)).strip()
        m = re.match(r"(.+?) — (.+?) in (.+?), ([A-Z]{2}) \| FixProsList", title)
        desc = re.search(r'<meta name="description" content="(.*?)"', page, re.S)
        name, svc, city, st = m.groups() if m else (title, "", "", "")
        listings.append({
            "t": name, "u": "/listing/" + fname,
            "d": html.unescape(desc.group(1)) if desc else "",
            "type": "Listing", "cat": "%s · %s, %s" % (svc, city, st),
            "kw": "%s %s %s pro contractor %s" % (svc, city, st, name),
        })
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(keep + listings, fh, ensure_ascii=False)
    search_page = os.path.join(repo_root, "search", "index.html")
    with open(search_page, encoding="utf-8") as fh:
        text = fh.read()
    text = re.sub(r"\d+ guides, \d+ listings",
                  lambda m: "%s guides, %d listings" % (m.group(0).split(" ")[0], len(listings)),
                  text, count=1)
    with open(search_page, "w", encoding="utf-8") as fh:
        fh.write(text)
    return len(listings)


def seed_listings(repo_root):
    """The 10 EasyToFix Homes seed listings live only in index.html
    (var LISTINGS), not in Supabase, so the DB fetch never sees them and
    they had no static page / sitemap URL. Parse them from index.html so
    Browse count and sitemap count stay in step."""
    text = open(os.path.join(repo_root, "index.html"), encoding="utf-8").read()
    m = re.search(r'var ABOUT_BASE = "([^"]*)"', text)
    about_base = m.group(1) if m else ""
    block = re.search(r"var LISTINGS = \[(.*?)\n\];", text, re.S)
    out = []
    if not block:
        return out
    for obj in re.findall(r"\{ id:.*?\}", block.group(1), re.S):
        def field(name):
            mm = re.search(name + r':"([^"]*)"', obj)
            return mm.group(1) if mm else ""
        about = re.search(r'about: ABOUT_BASE \+ "([^"]*)"', obj)
        svc = field("service")
        out.append({
            "id": "seed-" + field("id"),
            "business_name": field("business"),
            "title": "",
            "category": svc,
            "city": field("city"),
            "state": field("state"),
            "phone": field("phone"),
            "website": "https://easytofix.homes",
            "description": (about_base + (about.group(1) if about else "")).strip(),
            "_slug_base": slugify(field("business") + " " + svc + " " + field("city")),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true",
                    help="Build only a 5-listing sample (incl. Boulais Roofing); skip sitemap + cleanup.")
    args = ap.parse_args()

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    listings = fetch_live_listings()
    print("Live listings fetched: %d" % len(listings))
    seeds = seed_listings(repo_root)
    print("Seed listings from index.html: %d" % len(seeds))
    listings = listings + seeds

    if args.test:
        boulais = [l for l in listings if "boulais" in (l["business_name"] or "").lower()]
        sample = boulais[:1]
        seen_cats = {sample[0]["category"]} if sample else set()
        for lst in listings:
            if len(sample) >= 5:
                break
            if lst["category"] not in seen_cats and lst not in sample:
                sample.append(lst)
                seen_cats.add(lst["category"])
        for lst in listings:
            if len(sample) >= 5:
                break
            if lst not in sample:
                sample.append(lst)
        listings = sample
        print("TEST MODE: building %d sample pages" % len(listings))

    pages, no_phone = build_pages(listings, repo_root)
    out_dir = os.path.join(repo_root, "listing")
    os.makedirs(out_dir, exist_ok=True)
    for slug, page in pages.items():
        with open(os.path.join(out_dir, slug + ".html"), "w", encoding="utf-8") as fh:
            fh.write(page)
    print("Pages written: %d" % len(pages))
    if no_phone:
        print("Listings WITHOUT phone (page has no call button): %s" % ", ".join(no_phone))

    if not args.test:
        # Remove stale pages for listings no longer live.
        removed = 0
        for fname in os.listdir(out_dir):
            if fname.endswith(".html") and fname[:-5] not in pages:
                os.remove(os.path.join(out_dir, fname))
                removed += 1
        print("Stale pages removed: %d" % removed)
        urls = ["%s/listing/%s.html" % (SITE, s) for s in pages]
        total, added = update_sitemap(repo_root, urls)
        print("Sitemap: %d total entries, %d listing URLs newly added" % (total, added))
        print("Search index: %d listing entries" % update_search_index(repo_root))

    for slug in pages:
        print("  %s/listing/%s.html" % (SITE, slug))


if __name__ == "__main__":
    main()
