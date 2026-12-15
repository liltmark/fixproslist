#!/usr/bin/env python3
"""
generate-city-pages.py — FixProsList real city/service landing pages.

WHY: directory search lived in hash routes (#/city/service) that search
engines cannot index; only Miami had real /miami/<service>/ pages.
This generator builds /<city>/<service>/ pages ONLY where at least 3
actual published listings exist for that city+service (counted from
listing/*.html, the published profile pages). Combos below the
threshold are skipped and reported — no thin mass-generated pages.

Each page lists the real businesses (name, description from their own
profile, link to profile), the correct service phone line, truthful
ItemList + Service + BreadcrumbList schema (no ratings/reviews — none
exist yet), GA4 + conversion events, and internal links.

RUN (from repo root, after listings change):
    python3 tools/generate-city-pages.py
Then regenerate the sitemap: python3 tools/generate-sitemap.py
"""
import html
import json
import os
import re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://fixproslist.com"
MIN_LISTINGS = 3

# Service display name -> (url slug, phone display, tel)
SERVICES = {
    "Plumbing": ("plumbing", "(844) 578-1727", "+18445781727"),
    "Roofing": ("roofing", "(844) 211-0179", "+18442110179"),
    "Painting": ("painting", "(321) 478-0719", "+13214780719"),
    "Electrical": ("electrical", "(866) 687-4517", "+18666874517"),
    "HVAC": ("hvac", "(858) 955-0579", "+18589550579"),
    "Appliance Repair": ("appliances", "(323) 831-1502", "+13238311502"),
    "Pest Control": ("pest-control", "(323) 218-8406", "+13232188406"),
    "Garage Door": ("garage-doors", "(831) 293-1196", "+18312931196"),
    "Handyman": ("handyman", "(386) 296-6181", "+13862966181"),
    "Flooring": ("flooring", "(380) 333-0948", "+13803330948"),
}

# Additional service lines by state (owner numbers update 2026-12-15).
SERVICE_LINES = {'appliances': [['Appliance Repair', 'California', '(323) 831-1502', 'Office']], 'biohazard': [['Biohazard Cleanup', 'California', '(831) 703-7953', 'Shared line']], 'dumpster': [['Dumpster & Porta Potty', 'California', '(619) 679-9844', 'Shared line']], 'electrical': [['Electrical', 'Toll-free (US)', '(866) 687-4517', 'Office']], 'emergency': [['24/7 Emergency / General', 'Florida', '(386) 296-6181', 'Office']], 'flooring': [['Carpet & Flooring', 'Ohio', '(380) 333-0948', 'Shared line']], 'foundation': [['Foundation Repair', 'Ohio', '(614) 543-4941', 'Shared line']], 'garage-doors': [['Garage Doors', 'California', '(831) 293-1196', 'Office'], ['Garage Doors', 'Massachusetts', '(413) 603-1224', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 603-1645', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 500-8005', 'Hammad'], ['Garage Doors', 'California', '(323) 916-2354', 'Main line'], ['Garage Doors', 'Toll-free (US)', '(833) 360-5914', 'Main line'], ['Garage Doors', 'Massachusetts', '(774) 216-3920', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 509-0024', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 603-1723', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 603-1663', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 603-1713', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 603-1692', 'Owner line'], ['Garage Doors', 'Massachusetts', '(413) 603-1619', 'Owner line']], 'gutters': [['Gutters', 'Ohio', '(614) 543-4972', 'Shared line']], 'hvac': [['HVAC', 'California', '(858) 955-0579', 'Office'], ['HVAC', 'California', '(619) 732-7457', 'Owner line'], ['HVAC', 'California', '(619) 927-1709', 'Owner line'], ['HVAC', 'California', '(619) 833-1405', 'Hammad'], ['HVAC', 'California', '(619) 853-7784', 'Owner line']], 'painting': [['Painting', 'Florida', '(321) 478-0719', 'Office'], ['Painting', 'California', '(831) 282-6157', 'Owner line'], ['Painting', 'Ohio', '(380) 237-1699', 'Owner line'], ['Painting', 'Florida', '(321) 641-0436', 'Hammad'], ['Painting', 'California', '(831) 282-7533', 'Qaisar']], 'pest-control': [['Pest Control', 'California', '(323) 218-8406', 'Main line'], ['Pest Control', 'California', '(619) 703-0463', 'Owner line'], ['Pest Control', 'Nevada', '(725) 226-2097', 'Owner line'], ['Pest Control', 'California', '(323) 677-2783', 'Hammad'], ['Pest Control', 'New York', '(607) 575-9110', 'Qaisar']], 'plumbing': [['Plumbing', 'Toll-free (US)', '(844) 578-1727', 'Office'], ['Plumbing', 'Colorado', '(720) 794-0844', 'Owner line'], ['Plumbing', 'Colorado', '(720) 832-8099', 'Owner line'], ['Plumbing', 'Colorado', '(720) 664-0602', 'Hammad'], ['Plumbing', 'Colorado', '(720) 964-0962', 'Owner line'], ['Plumbing', 'Colorado', '(720) 640-0121', 'Owner line'], ['Plumbing', 'Colorado', '(720) 915-0383', 'Owner line'], ['Plumbing', 'Colorado', '(720) 953-7106', 'Owner line']], 'roofing': [['Roofing', 'Toll-free (US)', '(844) 211-0179', 'Office'], ['Roofing', 'New Jersey', '(908) 663-0061', 'Owner line'], ['Roofing', 'New Jersey', '(908) 731-8255', 'Owner line'], ['Roofing', 'New Jersey', '(908) 740-8716', 'Hammad'], ['Roofing', 'Toll-free (US)', '(866) 492-3583', 'Main line'], ['Roofing', 'New Jersey', '(908) 663-0945', 'Owner line']], 'siding': [['Siding', 'Nevada', '(725) 252-1744', 'Shared line']], 'solar': [['Solar', 'California', '(858) 341-0584', 'Shared line']], 'water-damage': [['Water Damage / Fire / Mold', 'New York', '(607) 900-1126', 'Shared line']], 'waterproofing': [['Waterproofing', 'New York', '(607) 318-0270', 'Shared line']], 'windows': [['Windows', 'Toll-free (US)', '(833) 754-3775', 'Shared line'], ['Windows', 'Toll-free (US)', '(833) 820-7586', 'Qaisar']]}
def service_lines_section(slug, primary_phone):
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

# Existing hand-built Miami pages (tools/generate-service-pages.js owns
# these); this generator only adds combos not already covered there.
EXISTING = {
    ("miami", "plumbing"), ("miami", "roofing"), ("miami", "electrical"),
    ("miami", "hvac"), ("miami", "handyman"), ("miami", "painting"),
    ("miami", "garage-doors"), ("miami", "appliances"), ("miami", "emergency"),
}

EVENTS = """<script async src="https://www.googletagmanager.com/gtag/js?id=G-TH73MX1N8C"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag("js",new Date());gtag("config","G-TH73MX1N8C");</script>
<!-- FixProsList conversion events (SEO Stage 1, 2026-12-11) -->
<script>
(function(){
  if (window.__fplEvents) return; window.__fplEvents = true;
  function track(name, params){ if (typeof gtag === 'function') gtag('event', name, params || {}); }
  document.addEventListener('click', function(e){
    var a = e.target && e.target.closest ? e.target.closest('a') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (href.indexOf('tel:') === 0) {
      track('call_click', {phone_number: href.replace('tel:',''), page_path: location.pathname,
        link_text: (a.textContent || '').trim().slice(0, 80)});
    } else if (href.indexOf('clickcircle-trk.com') !== -1) {
      track('quote_cta_click', {page_path: location.pathname, link_url: href});
    }
  }, true);
})();
</script>"""

STYLE = """  * { box-sizing: border-box; }
  body { margin:0; font-family:'Public Sans',system-ui,sans-serif; color:#1f2937; background:#fff; line-height:1.6; }
  header.site { background:#123a66; padding:14px 20px; }
  header.site a.brand { color:#fff; font-family:'Archivo',sans-serif; font-weight:800; font-size:22px; text-decoration:none; }
  header.site a.brand span { color:#ffb287; }
  main { max-width:860px; margin:0 auto; padding:28px 20px 48px; }
  .crumb { font-size:14px; color:#6b7280; margin-bottom:10px; }
  .crumb a { color:#123a66; }
  h1 { font-family:'Archivo',sans-serif; font-weight:800; font-size:32px; line-height:1.2; color:#123a66; margin:0 0 12px; }
  .cta { display:inline-block; background:#d14f16; color:#fff; font-weight:700; font-size:18px;
          padding:14px 26px; border-radius:10px; text-decoration:none; margin:6px 0 8px; }
  .cta:hover { background:#b23f10; }
  .call-note { font-size:13px; color:#6b7280; margin:0 0 18px; }
  .pro { border:1px solid #c6d4e4; border-radius:12px; padding:16px 18px; margin:0 0 14px; background:#fbfdff; }
  .pro h3 { margin:0 0 6px; font-size:19px; }
  .pro h3 a { color:#123a66; text-decoration:none; }
  .pro p { margin:0 0 8px; }
  ul.links { padding-left:18px; }
  footer.site { border-top:1px solid #e5e7eb; padding:18px 20px; font-size:14px; color:#6b7280; }"""


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def load_listings():
    rows = []
    listing_dir = os.path.join(ROOT, "listing")
    for fn in sorted(os.listdir(listing_dir)):
        if not fn.endswith(".html"):
            continue
        s = open(os.path.join(listing_dir, fn), encoding="utf-8").read()
        m = re.search(r"<title>(.*?) — (.*?) in (.*?), FL \| FixProsList</title>", s)
        if not m:
            continue
        desc = re.search(r'"description":\s*"(.*?)"', s, re.S)
        rows.append({
            "file": fn,
            "name": html.unescape(m.group(1)),
            "service": m.group(2),
            "city": m.group(3),
            "desc": html.unescape(desc.group(1)) if desc else "",
        })
    return rows


def build_page(city, service, pros, all_pages):
    slug, phone, tel = SERVICES[service]
    city_slug = slugify(city)
    url = f"{SITE}/{city_slug}/{slug}/"
    title = f"{service} in {city}, FL — {len(pros)} Local Pros | FixProsList"
    meta = (f"Find {service.lower()} pros in {city}, FL. {len(pros)} published "
            f"local listings on FixProsList — compare profiles and call "
            f"{phone} to get a written quote.")
    if len(meta) > 160:
        meta = meta[:157].rsplit(" ", 1)[0] + "…"
    items = []
    for i, p in enumerate(pros, 1):
        items.append({
            "@type": "ListItem", "position": i,
            "item": {"@type": "LocalBusiness", "name": p["name"],
                     "url": f"{SITE}/listing/{p['file']}",
                     "address": {"@type": "PostalAddress",
                                 "addressLocality": city,
                                 "addressRegion": "FL",
                                 "addressCountry": "US"}}})
    ld = [
        {"@context": "https://schema.org", "@type": "Service",
         "name": f"{service} in {city}, FL", "serviceType": service,
         "areaServed": f"{city}, FL", "url": url,
         "provider": {"@type": "Organization", "name": "FixProsList",
                      "url": SITE + "/", "telephone": phone}},
        {"@context": "https://schema.org", "@type": "ItemList",
         "name": f"{service} pros in {city}, FL",
         "numberOfItems": len(pros), "itemListElement": items},
        {"@context": "https://schema.org", "@type": "BreadcrumbList",
         "itemListElement": [
             {"@type": "ListItem", "position": 1, "name": "Home",
              "item": SITE + "/"},
             {"@type": "ListItem", "position": 2,
              "name": f"{service} in {city}, FL", "item": url}]},
    ]
    cards = "\n".join(
        f'  <div class="pro">\n'
        f'    <h3><a href="{SITE}/listing/{p["file"]}">{html.escape(p["name"])}</a></h3>\n'
        f'    <p>{html.escape(p["desc"])}</p>\n'
        f'    <p><a href="{SITE}/listing/{p["file"]}">View profile &rarr;</a></p>\n'
        f'  </div>' for p in pros)
    related = [f'      <li><a href="{SITE}/{c}/{s}/">{svc} in {cty}, FL</a></li>'
               for (c, s, svc, cty) in all_pages
               if not (c == city_slug and s == slug)
               and (c == city_slug or svc == service)]
    related_html = ""
    if related:
        related_html = ("  <h2>Related local services</h2>\n  <ul class=\"links\">\n"
                        + "\n".join(related[:12]) + "\n  </ul>\n")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="description" content="{html.escape(meta, quote=True)}" />
<link rel="canonical" href="{url}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="FixProsList" />
<meta property="og:title" content="{html.escape(title, quote=True)}" />
<meta property="og:description" content="{html.escape(meta, quote=True)}" />
<meta property="og:url" content="{url}" />
<meta name="twitter:card" content="summary" />
<title>{html.escape(title)}</title>
<link rel="icon" href="/favicon.ico" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;600;700;800;900&family=Public+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet" />
<script type="application/ld+json">
{json.dumps(ld, indent=2)}
</script>
<style>
{STYLE}
</style>
{EVENTS}
</head>
<body>
<header class="site"><a class="brand" href="{SITE}/">Fix<span>Pros</span>List</a></header>
<main>
  <p class="crumb"><a href="{SITE}/">Home</a> &rsaquo; {html.escape(service)} &rsaquo; {html.escape(city)}, FL</p>
  <h1>{html.escape(service)} in {html.escape(city)}, FL</h1>
  <p>{len(pros)} {html.escape(service.lower())} businesses serving {html.escape(city)} are published on FixProsList. Every listing is reviewed by a person before it appears. Compare the profiles below, then call to describe the job and get a written quote before any work starts — you deal with the business itself, and FixProsList never takes advance payments.</p>
  <a class="cta" href="tel:{tel}">📞 Call {phone} — {html.escape(service)} in {html.escape(city)}</a>
  <p class="call-note">Calls may be routed through FixProsList partner lines.</p>
  <h2>Published {html.escape(service.lower())} pros in {html.escape(city)}</h2>
{cards}
  <h2>Before you hire</h2>
  <p>Ask each pro for a written quote for the same scope of work, check that they are licensed and insured for the job, and confirm who is responsible for permits. Our <a href="{SITE}/blog/">homeowner guides</a> cover what common jobs involve and what drives the price.</p>
{related_html}  <h2>Free homeowner tools</h2>
  <p>Planning a bigger project? Get <a href="{SITE}/bathroom-remodel-quotes/">free bathroom remodel quotes</a> or <a href="{SITE}/replacement-windows-quotes/">free replacement windows quotes</a> from local pros — short form, no commitment. Hired a pro already? <a href="{SITE}/leave-a-review/">Leave a review</a>. Own a listed business? <a href="{SITE}/claim-your-listing/">Claim your listing</a> free. See <a href="{SITE}/tools/">all free FixProsList tools</a>.</p>
  <p><a href="{SITE}/#/browse">Browse all local pros on FixProsList &rarr;</a></p>
{service_lines_section(slug, phone)}
</main>
<footer class="site">&copy; FixProsList &middot; <a href="{SITE}/">fixproslist.com</a> &middot; Find local home-service pros and call them directly. &middot; <a href="{SITE}/tools/">Free tools</a> &middot; <a href="{SITE}/bathroom-remodel-quotes/">Bathroom remodel quotes</a> &middot; <a href="{SITE}/replacement-windows-quotes/">Replacement windows quotes</a> &middot; <a href="{SITE}/leave-a-review/">Leave a review</a> &middot; <a href="{SITE}/claim-your-listing/">Claim your listing</a></footer>
</body>
</html>
"""


def main():
    rows = load_listings()
    combos = defaultdict(list)
    for r in rows:
        if r["service"] in SERVICES:
            combos[(r["city"], r["service"])].append(r)
    qualifying = {k: v for k, v in combos.items() if len(v) >= MIN_LISTINGS}
    skipped = {k: len(v) for k, v in combos.items() if len(v) < MIN_LISTINGS}
    # All crawlable city/service pages (existing Miami + new) for linking.
    all_pages = [(c, s, svc, c.title()) for (c, s) in sorted(EXISTING)
                 for svc, (sl, _, _) in SERVICES.items() if sl == s]
    new = {}
    for (city, service), pros in sorted(qualifying.items()):
        slug = SERVICES[service][0]
        key = (slugify(city), slug)
        if key in EXISTING:
            continue
        new[key] = (city, service, pros)
        all_pages.append((key[0], key[1], service, city))
    for (city_slug, slug), (city, service, pros) in sorted(new.items()):
        out = os.path.join(ROOT, city_slug, slug, "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(
            build_page(city, service, pros, all_pages))
        print(f"built /{city_slug}/{slug}/ ({len(pros)} listings)")
    print(f"qualifying combos: {len(qualifying)} "
          f"({len(new)} new pages, {len(qualifying) - len(new)} already live)")
    print("skipped (<3 listings):",
          ", ".join(f"{c}/{s}={n}" for (c, s), n in sorted(skipped.items())))


if __name__ == "__main__":
    main()
