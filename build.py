#!/usr/bin/env python3
"""Regenerates the whole Strat Com site from source/inventory.csv.

Usage:  python3 build.py [path/to/inventory.csv]

Public pages only ever show: NSN, part number (+ alternates), manufacturer (+ CAGE),
description and end use. Quantity, serial number, remarks and condition are never
written to any output file.
"""
import csv, datetime, html, json, os, re, shutil, sys
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "source", "inventory.csv")
BASE = "https://strategiccomponent.com"
PER_PAGE = 1000
# False keeps the catalog files in the repo and leaves them off the public site.
# tools/publish_site.py and the Jekyll exclude list both follow this flag.
SHOW_CATALOG = False
esc = html.escape

# ---------------------------------------------------------------- cleaning
def fix(s):
    s = (s or "").replace("‐", "-").replace("‑", "-").replace("–", "-").replace("−", "-")
    s = s.replace(" ", " ").replace("­", "")
    if re.search("[ÂÃâ]", s):
        try:
            s = s.encode("cp1252").decode("utf-8")
        except Exception:
            pass
    s = re.sub(r"[^\x20-\x7e]", "", s)  # keep plain ASCII only
    return re.sub(r"\s+", " ", s).strip()

def fmt_nsn(raw):
    d = re.sub(r"\D", "", (raw or "").split("\n")[0])
    if len(d) == 13:
        return f"{d[:4]}-{d[4:6]}-{d[6:9]}-{d[9:]}"
    return ""

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def natkey(s):
    return re.sub(r"\d+", lambda m: m.group().zfill(12), s)

def load():
    if not os.path.isfile(SRC):
        sys.exit(
            f"Inventory file not found: {SRC}\n"
            "Put the spreadsheet export at source/inventory.csv (that path is gitignored) "
            "or pass the CSV path as the first argument."
        )
    rows = list(csv.reader(open(SRC, encoding="utf-8-sig", newline="")))
    head = [h.strip().upper() for h in rows[0]]
    ix = {h: i for i, h in enumerate(head)}
    get = lambda r, k: r[ix[k]] if k in ix and len(r) > ix[k] else ""
    merged, skipped = {}, 0
    for r in rows[1:]:
        pn = fix(get(r, "PN"))
        if not norm(pn):
            skipped += 1
            continue
        nsn = fmt_nsn(get(r, "NSN/NIIN"))
        desc, mfg, cage = fix(get(r, "DESCR.")), fix(get(r, "MFG")), fix(get(r, "CAGE"))
        app, alt = fix(get(r, "APPLICATION")), fix(get(r, "ALT"))
        key = (norm(pn), nsn, desc.lower(), mfg.lower())
        m = merged.get(key)
        if not m:
            merged[key] = m = dict(pn=pn, alt=[], nsn=nsn, desc=desc, mfg=mfg, cage=cage, app=[])
        if alt and alt not in m["alt"] and norm(alt) != norm(pn): m["alt"].append(alt)
        if app and app not in m["app"]: m["app"].append(app)
        if cage and not m["cage"]: m["cage"] = cage
    items = []
    for m in merged.values():
        items.append(dict(pn=m["pn"], alt=", ".join(m["alt"][:4]), nsn=m["nsn"], desc=m["desc"],
                          mfg=m["mfg"], cage=m["cage"], app=", ".join(m["app"][:6])))
    items.sort(key=lambda x: natkey(x["pn"].lower()))
    return items, skipped, len(rows) - 1

# ---------------------------------------------------------------- layout
def bp_list():
    """Schematic backdrops: every assets/bp/s*.png is picked up automatically (name:width:height)."""
    d = os.path.join(ROOT, "assets", "bp"); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.startswith("s") and f.endswith(".png"):
            with open(os.path.join(d, f), "rb") as fh:
                h = fh.read(24)
            out.append(f"{f}:{int.from_bytes(h[16:20], 'big')}:{int.from_bytes(h[20:24], 'big')}")
    return ",".join(out)

import hashlib
def _asset_v(name):
    with open(os.path.join(ROOT, "assets", name), "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()[:8]

def shell(path, title, desc, body, cur="", extra_head="", bp=True):
    def nav(href, label):
        return f'<a href="{href}"{" aria-current=page" if cur == href else ""}>{label}</a>'
    canon = BASE + path.replace("index.html", "")
    catalog_nav = nav("/inventory.html", "Inventory") if SHOW_CATALOG else ""
    catalog_foot = '<a href="/inventory.html">Inventory</a><br>' if SHOW_CATALOG else ""
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="96x96" href="/assets/favicon-96.png"><link rel="icon" type="image/svg+xml" href="/assets/logo-icon.svg"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@500;600&amp;family=IBM+Plex+Sans:wght@400;500;600&amp;family=IBM+Plex+Mono:wght@400;500&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css?v={_asset_v('style.css')}">{extra_head}</head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.png" alt="Strat Com – Strategic Components, LLC" width="226" height="62"></a>
<nav aria-label="Main">{nav("/","Home")}{catalog_nav}{nav("/quality.html","Quality")}{nav("/terms.html","Terms")}{nav("/contact.html","Contact")}<a class="btn" href="/rfq.html">Request for quote</a></nav></div></header>
<main id="main"{' class="bp"' if bp else ""}>{('<div class="bp-bg" aria-hidden="true" data-bps="' + bp_list() + '"></div>') if bp else ""}{body}</main>
<footer class="site"><div class="wrap"><div class="foot"><a class="foot-home" href="/" aria-label="Strat Com home"><img class="foot-mark" src="/assets/logo-box.svg" alt="SC – Strat Com" width="132" height="132"></a>
<div class="fcol"><p><strong>Strategic Components, LLC</strong><br>Doing business as Strat Com</p><address>Chico, CA</address></div>
<div class="fcol"><p><strong>Contact</strong><br><a href="mailto:sales@strategiccomponent.com">sales@strategiccomponent.com</a><br><a href="mailto:info@strategiccomponent.com">info@strategiccomponent.com</a><br><a href="/rfq.html">Request for quote</a></p></div>
<div class="fcol"><p><strong>Site</strong><br>{catalog_foot}<a href="/quality.html">Quality Assurance</a><br><a href="/terms.html">Terms</a><br><a href="/data-centers.html">Data Centers</a><br><a href="/contact.html">Contact</a></p></div></div>
<p class="fine">&copy; {datetime.date.today().year} Strategic Components, LLC. All rights reserved.</p>
</div></footer><script src="/assets/site.js?v={_asset_v('site.js')}"></script></body></html>'''

def pages_config_text():
    """Jekyll exclude list. Catalog paths are added only while SHOW_CATALOG is false."""
    exclude = ["README.md", "build.py", "tools", "source", "_site", ".github"]
    if not SHOW_CATALOG:
        # "data/" not "data": Jekyll treats an exclude entry as a prefix, so "data"
        # also drops data-centers.html.
        exclude += ["inventory.html", "inventory", "data/"]
    lines = [
        "# While Pages deploys from the main branch, Jekyll publishes that branch.",
        "# These paths stay in the repository and are left out of the site.",
        "# After Settings > Pages > Source is GitHub Actions, tools/publish_site.py",
        "# is the allowlist and this file is not published.",
        "# Catalog publishing follows SHOW_CATALOG in build.py. build.py rewrites",
        "# this exclude list when it runs, and tools/publish_site.py checks the two agree.",
        "exclude:",
    ]
    lines += [f"  - {item}" for item in exclude]
    return "\n".join(lines) + "\n"

def write(path, content):
    full = os.path.join(ROOT, path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(content)

def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, separators=(",", ":")) + "</script>"

def row_html(it, rid=""):
    # The quote link points at plain /rfq.html so crawlers see one URL; site.js adds ?pn=&nsn= on hover/tap.
    alt = f'<small>Alt: {esc(it["alt"])}</small>' if it["alt"] else ""
    cage = f'<small>CAGE {esc(it["cage"])}</small>' if it["cage"] else ""
    idattr = f' id="{rid}"' if rid else ""
    return (f'<tr{idattr}><td class="m">{esc(it["nsn"])}</td><td class="m">{esc(it["pn"])}{alt}</td>'
            f'<td>{esc(it["mfg"])}{cage}</td><td>{esc(it["desc"])}</td><td>{esc(it["app"])}</td>'
            f'<td><a class="rq" href="/rfq.html" data-pn="{esc(it["pn"])}" data-nsn="{esc(it["nsn"])}" '
            f'aria-label="Request quote for {esc(it["pn"])}">Request quote</a></td></tr>')

THEAD = ('<thead><tr><th scope="col">NSN</th><th scope="col">Part number</th><th scope="col">Manufacturer</th>'
         '<th scope="col">Description</th><th scope="col">End use</th><th scope="col"><span class="sr">Action</span></th></tr></thead>')

SEARCH_FORM = ('<form class="find" action="/inventory.html" method="get" role="search"><label for="q">Search the catalog</label>'
               '<div><input id="q" name="q" placeholder="NSN, part number, description, end use" autocomplete="off" value="{v}">'
               '<button class="btn">Search</button></div></form>')

def page_url(i):
    return "/inventory.html" if i == 1 else f"/inventory/page-{i}.html"

# ---------------------------------------------------------------- build
def main():
    items, skipped, raw_n = load()
    n = len(items)
    today = datetime.date.today().isoformat()
    print(f"{raw_n} raw rows -> {n} listings ({skipped} without a part number skipped)")
    shutil.rmtree(os.path.join(ROOT, "inventory"), ignore_errors=True)

    pages = [items[i:i + PER_PAGE] for i in range(0, n, PER_PAGE)]
    total = len(pages)

    # Page 1 of the listing IS /inventory.html; pages 2+ live in /inventory/.
    for pi, chunk in enumerate(pages, 1):
        first, last = chunk[0]["pn"], chunk[-1]["pn"]
        path = page_url(pi)
        body_rows = "".join(row_html(it) for it in chunk)
        # unique descriptive text per page: most common item names on this page
        common = [d for d, _ in Counter(i["desc"] for i in chunk if i["desc"] and len(i["desc"]) <= 32).most_common(6)]
        common_txt = ", ".join(d.title() for d in common[:5])
        show = sorted({1, total, *range(max(1, pi - 2), min(total, pi + 2) + 1)})
        links, prev = [], 0
        for p in show:
            if p - prev > 1: links.append("<span>…</span>")
            cur = ' aria-current="page"' if p == pi else ""
            links.append(f'<a href="{page_url(p)}"{cur}>{p}</a>')
            prev = p
        pager = ('<nav class="pager" aria-label="Pages">'
                 + (f'<a rel="prev" href="{page_url(pi-1)}">Previous</a>' if pi > 1 else "")
                 + "".join(links)
                 + (f'<a rel="next" href="{page_url(pi+1)}">Next</a>' if pi < total else "")
                 + "</nav>")
        head_links = ""
        if pi > 1: head_links += f'<link rel="prev" href="{BASE}{page_url(pi-1)}">'
        if pi < total: head_links += f'<link rel="next" href="{BASE}{page_url(pi+1)}">'
        table = (f'<div class="scroll"><table><caption class="sr">Part numbers {esc(first)} to {esc(last)}</caption>'
                 f'{THEAD}<tbody>{body_rows}</tbody></table></div>\n{pager}')
        if pi == 1:
            title = "Inventory Catalog | Strat Com"
            meta = (f"Search and browse {n:,} defense and aerospace parts by NSN, part number, manufacturer, description or end use. "
                    "Submit a request for quote to Strategic Components, LLC.")
            body = f'''<section class="wrap pg"><h1>Inventory catalog</h1>
<p class="lede">{n:,} listings, sorted by part number. This page lists {esc(first)} to {esc(last)}, including {esc(common_txt)}. Pricing and availability are provided by quotation.</p>
{SEARCH_FORM.format(v="")}
<div id="results" aria-live="polite"></div>
<div id="browse">{table}</div></section>
<section class="reel" data-reel="48" aria-hidden="true"></section>'''
        else:
            title = f"Parts {first} to {last} | Strat Com"
            meta = (f"{len(chunk):,} defense and aerospace parts, part numbers {first} through {last}"
                    + (f", including {', '.join(d.title() for d in common[:3])}" if common else "")
                    + ". Submit a request for quote to Strategic Components, LLC.")
            head_links += jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Inventory", "item": BASE + "/inventory.html"},
                {"@type": "ListItem", "position": 3, "name": f"Parts {first} to {last}"}]})
            body = f'''<section class="wrap pg"><p class="crumb"><a href="/inventory.html">Inventory</a> / Page {pi} of {total}</p>
<h1>Parts {esc(first)} to {esc(last)}</h1>
<p class="lede">{len(chunk):,} listings, sorted by part number. Items on this page include {esc(common_txt)}. Pricing and availability are provided by quotation.</p>
{SEARCH_FORM.format(v="")}
{table}</section>
<section class="reel" data-reel="48" aria-hidden="true"></section>'''
        write(path, shell(path, title, meta, body, cur="/inventory.html", extra_head=head_links))

    # search index (public fields only)
    idx = [[i["pn"], i["alt"], i["nsn"], i["desc"], i["mfg"], i["cage"], i["app"]] for i in items]
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "search.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, separators=(",", ":"), ensure_ascii=False)

    # home
    org = jsonld({"@context": "https://schema.org", "@type": "Organization", "name": "Strat Com",
                  "legalName": "Strategic Components, LLC", "url": BASE + "/", "logo": BASE + "/assets/logo-box-512.png",
                  "email": "sales@strategiccomponent.com",
                  "address": {"@type": "PostalAddress", "addressLocality": "Chico", "addressRegion": "CA", "addressCountry": "US"}})
    if SHOW_CATALOG:
        home_desc = ("Strategic Components, LLC supplies obsolete and hard-to-find components to the aerospace and defense industries, "
                     "and continuous-service parts for AI data center applications. Search the catalog by NSN, part number or description and submit a request for quote.")
        home_more = (f" Search {n:,} catalog listings by NSN, part number or description, or submit a request for quote for any item not listed.")
        home_search = "\n" + SEARCH_FORM.format(v="")
        home_procure = '''<dt>Catalog</dt><dd>Each listing identifies the NSN, part number, manufacturer, description and end use.</dd>
<dt>Pricing</dt><dd>Pricing and availability are provided by quotation. Please submit the NSN or part number and the quantity required.</dd>
<dt>Requirements</dt><dd>Please indicate on the request whether it is for immediate purchase or in support of a government bid.</dd>'''
        home_cta = "Item not listed in the catalog?"
    else:
        home_desc = ("Strategic Components, LLC supplies obsolete and hard-to-find components to the aerospace and defense industries, "
                     "and continuous-service parts for AI data center applications. Submit a request for quote with the NSN or part number and the quantity required.")
        home_more = ""
        home_search = " Submit a request for quote with the NSN or part number and the quantity required."
        home_procure = '''<dt>Quotation</dt><dd>Pricing and availability are provided by quotation. Submit the NSN or part number and the quantity on the <a href="/rfq.html">request for quote</a> form.</dd>
<dt>Requirements</dt><dd>Please indicate on the request whether it is for immediate purchase or in support of a government bid.</dd>'''
        home_cta = "Need a part?"
    write("/index.html", shell("/index.html", "Strat Com | Aerospace and Defense Components",
        home_desc, f'''
<section class="hero photo"><div class="wrap"><h1>Obsolete and hard-to-find components for aerospace and defense</h1>
<p class="lede">Strategic Components, LLC supplies obsolete and hard-to-find components to the aerospace and defense industries. <span class="more">We are extending that supply to continuous-service parts for AI data center applications and the quick-start energy demands that follow.{home_more}</span>{home_search}</p></div></section>
<section class="band"><div class="wrap"><h2>Capabilities</h2>
<p class="prose">Capabilities range from nuts and bolts, resistors and transistors, to fire control panels, swash plate assemblies and airframe components, and everything in between.</p>
<details class="fold" open><summary><h2>Markets</h2></summary>
<dl class="ruled"><dt>Aerospace and defense</dt><dd>Obsolete, discontinued and hard-to-find components, sourced through a network of suppliers worldwide. See <a href="/quality.html">quality assurance</a>.</dd>
<dt>AI data center power</dt><dd>Parts for continuous service and for quick-start generation, including converted jet engines and aeroderivative turbines. See <a href="/data-centers.html">data centers</a>.</dd></dl></details>
<details class="fold" open><summary><h2>Procurement</h2></summary>
<dl class="ruled">{home_procure}</dl></details></div></section>
<section class="pband"><div class="wrap"><h2>Sustaining American-built systems, legacy fleets to the future of power</h2><p>From the platforms that built the supply chain to the turbines that will power what comes next, we source the parts that keep them in service.</p></div></section>
<section class="cta"><div class="wrap"><h2>{home_cta}</h2><a class="btn solid" href="/rfq.html">Request for quote</a></div></section>''',
        cur="/", extra_head=org, bp=False))

    write("/rfq.html", shell("/rfq.html", "Request for Quote | Strat Com",
        "Submit a request for quote to Strategic Components, LLC. Include the NSN or part number and the quantity required.", '''
<section class="wrap pg narrow"><h1>Request for quote</h1><p class="lede">Fields marked * are required. All quotations and sales are subject to our <a href="/terms.html#quotes">quote and sales terms</a>.</p>
<form id="rfq" novalidate>
<label>Name *<input name="name" required autocomplete="name"></label>
<label>Business name *<input name="business" required autocomplete="organization"></label>
<label>Email address *<input name="email" type="email" required autocomplete="email"></label>
<label>Phone number<input name="phone" type="tel" autocomplete="tel"></label>
<label>NSN or part number *<input name="part" required></label>
<label>Quantity requested *<input name="quantity" required inputmode="numeric"></label>
<label>Target price<input name="target_price" placeholder="Optional"></label>
<fieldset><legend>Reason for RFQ</legend><label class="chk"><input type="checkbox" name="reason" value="Immediate Purchase"> Immediate purchase</label>
<label class="chk"><input type="checkbox" name="reason" value="Government Bid"> Government bid</label>
<label class="chk"><input type="checkbox" name="reason" value="Other"> Other</label></fieldset>
<label>Additional information<textarea name="notes" rows="4" placeholder="Other reason, delivery requirements, additional part numbers"></textarea></label>
<input type="text" name="website" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<button class="btn solid" type="submit">Submit request</button><p id="status" role="status"></p></form></section>''', cur="/rfq.html"))

    write("/contact.html", shell("/contact.html", "Contact | Strat Com",
        "Contact Strategic Components, LLC (Strat Com) in Chico, CA. Email sales@strategiccomponent.com or submit a request for quote.", '''
<section class="wrap pg narrow"><h1>Contact</h1><p class="lede">Strategic Components, LLC, doing business as Strat Com, in Chico, CA. For a quotation, use the request for quote form.</p>
<dl class="ruled"><dt>Quotations and sales</dt><dd><a href="mailto:sales@strategiccomponent.com">sales@strategiccomponent.com</a></dd>
<dt>General inquiries</dt><dd><a href="mailto:info@strategiccomponent.com">info@strategiccomponent.com</a></dd>
<dt>Procurement</dt><dd><a href="mailto:procurement@strategiccomponent.com">procurement@strategiccomponent.com</a></dd>
<dt>Location</dt><dd>Chico, CA</dd>
</dl><p><a class="btn solid" href="/rfq.html">Request for quote</a></p></section>''', cur="/contact.html"))

    write("/terms.html", shell("/terms.html", "Quote and Sales Terms | Strat Com",
        "Terms for quotes, purchase orders, returns, export compliance, and government orders from Strategic Components, LLC. Orders are prepaid, with a $300 minimum.",
        TERMS, cur="/terms.html"))

    write("/quality.html", shell("/quality.html", "Quality Assurance | Strat Com",
        "How Strategic Components, LLC verifies and backs its parts, and the private technical library behind our sourcing of obsolete and hard-to-find components.",
        QUALITY, cur="/quality.html"))

    catalog_link = (' You may also <a href="/inventory.html">search the inventory catalog</a>.' if SHOW_CATALOG else "")
    write("/data-centers.html", shell("/data-centers.html", "AI Data Center Power Parts | Strat Com",
        "Continuous-service and quick-start parts for AI data center power: converted jet engines and aeroderivative turbines, seals, bearings, fuel and fluid components, gear boxes and more. Submit a request for quote.",
        DATACENTERS.replace("<!-- catalog-link -->", catalog_link), cur="/data-centers.html"))

    # housekeeping files
    urls = ["/", "/rfq.html", "/quality.html", "/terms.html", "/contact.html", "/data-centers.html"]
    if SHOW_CATALOG:
        urls = ["/", "/inventory.html", "/rfq.html", "/quality.html", "/terms.html", "/contact.html", "/data-centers.html"] + [page_url(i) for i in range(2, total + 1)]
    nojekyll = os.path.join(ROOT, ".nojekyll")
    if os.path.isfile(nojekyll):
        os.remove(nojekyll)
    write("/CNAME", "strategiccomponent.com\n")
    write("/.gitignore", "source/\n__pycache__/\n.DS_Store\n.nojekyll\n_site/\n")
    write("/_config.yml", pages_config_text())
    write("/robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    write("/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod></url>" for u in urls) + "</urlset>\n")
    print(f"{len(urls)} URLs, {total} catalog pages of up to {PER_PAGE}")

# ---------------------------------------------------------------- terms page
TERMS = '''
<section class="wrap pg narrow terms"><h1>Quote and sales terms</h1>
<p class="lede">These Terms and Conditions govern quotations and sales of parts by Strategic Components, LLC. The links below open each part of the Terms. Buyer may also read the parts in order.</p>
<h2>Definitions</h2>
<p>In these Terms and Conditions:</p>
<ol class="clauses">
<li><strong>&ldquo;Seller&rdquo;</strong> means Strategic Components, LLC, doing business as Strat Com.</li>
<li><strong>&ldquo;Buyer&rdquo;</strong> means the person or entity that requests a Quotation or that submits an Order.</li>
<li><strong>&ldquo;Goods&rdquo;</strong> means the parts and components described in a Quotation or an Order.</li>
<li><strong>&ldquo;Quotation&rdquo;</strong> means Seller&rsquo;s written offer to sell Goods.</li>
<li><strong>&ldquo;Order&rdquo;</strong> means Buyer&rsquo;s offer to purchase Goods, which Seller accepts only in the manner stated in these Terms and Conditions.</li>
<li><strong>&ldquo;Terms&rdquo;</strong> means these Terms and Conditions.</li>
</ol>
<div class="termset">
<nav class="termnav" aria-label="Terms sections">
<a href="#quotes">Quotes</a>
<a href="#orders">Purchase orders</a>
<a href="#returns">Returns and warranty</a>
<a href="#export">Export</a>
<a href="#government">Government</a>
<a href="#general">General</a>
</nav>
<section class="panel" id="quotes" tabindex="-1">
<h2>Quotes</h2>
<ol class="clauses">
<li>A Quotation shall remain open for thirty (30) days, unless that Quotation states a different period.</li>
<li>Notwithstanding issuance of a Quotation, price and availability shall remain contingent on there having been no intervening sale to another purchaser, until Seller accepts a prepaid Order.</li>
<li>The Quotation shall identify the Goods, the quantity, the price, and any delivery date that Seller offers.</li>
<li>A single line of a Quotation may identify more than one contract number, and may identify more than one manufacturer.</li>
<li>A label specimen furnished with a Quotation illustrates the type of Goods offered. It does not warrant that every unit will bear that same label.</li>
<li>The Quotation shall state the condition of the Goods and the documents that Seller will supply with them. Seller shall sell the Goods in that stated condition and with those stated documents.</li>
<li>If the Quotation describes the Goods as &ldquo;AR,&rdquo; the Goods have seen prior use and may require repair or overhaul before Buyer installs them.</li>
<li>The minimum value of an Order shall be three hundred U.S. dollars ($300). Buyer shall pay the Order in full before shipment, as provided under <a href="#orders">Purchase orders</a>.</li>
</ol>
</section>
<section class="panel" id="orders" tabindex="-1">
<h2>Commercial purchase orders</h2>
<ol class="clauses">
<li>Seller shall accept an Order only after Seller has confirmed the Order in writing and has received payment in full.</li>
<li>The minimum value of an Order shall be three hundred U.S. dollars ($300).</li>
<li>All Orders are prepaid. Payment shall be made in full before shipment.</li>
<li>Seller shall add a convenience fee of three percent (3%) to any Order that Buyer pays by credit card.</li>
<li>Buyer may cancel before Seller accepts the Order. Seller shall charge no fee for that cancellation.</li>
<li>After Seller accepts the Order, cancellation shall carry a restocking fee of fifty percent (50%) of the Order. That fee applies to every Order, unless the Quotation states a different cancellation term or the parties agree in writing to a different term.</li>
<li>Buyer shall not cancel an Order after Seller has shipped the Goods.</li>
<li>Seller shall tender the Goods ex works at Seller&rsquo;s shipping location.</li>
<li>Buyer shall inspect the Goods during the seven (7) days that follow delivery.</li>
<li>Goods are nonconforming if they are not the Goods that Buyer ordered, if their condition differs from the condition stated in the Quotation, or if a document named in the Quotation is absent. Buyer shall proceed under <a href="#returns">Returns and warranty</a> as to any nonconforming Goods.</li>
</ol>
</section>
<section class="panel" id="returns" tabindex="-1">
<h2>Returns and warranty</h2>
<ol class="clauses">
<li>Seller sells the Goods solely in the condition stated in the Quotation, and Seller supplies only the documents stated in the Quotation.</li>
<li>Buyer shall inspect the Goods during the seven (7) days that follow delivery.</li>
<li>Buyer shall request an RMA from Seller before returning nonconforming Goods.</li>
<li>After Seller authorizes the return, Seller shall, at Seller&rsquo;s election, replace the nonconforming Goods or refund the price paid for those Goods.</li>
<li>Any manufacturer warranty that can be transferred shall pass to Buyer.</li>
<li>EXCEPT AS STATED IN THIS SECTION, SELLER MAKES NO WARRANTY, EXPRESS OR IMPLIED, AND SELLER DISCLAIMS ANY WARRANTY OF MERCHANTABILITY AND ANY WARRANTY OF FITNESS FOR A PARTICULAR PURPOSE.</li>
</ol>
</section>
<section class="panel" id="export" tabindex="-1">
<h2>Export compliance</h2>
<ol class="clauses">
<li>A Quotation may cover Goods that United States export controls restrict, including munitions items and items controlled for commerce.</li>
<li>Buyer shall not export controlled Goods. Buyer shall not sell or otherwise transfer controlled Goods to a foreign country, or to a person who is not a United States person, unless the United States has authorized that transfer.</li>
<li>Buyer shall determine which controls apply to Buyer&rsquo;s end use, and Buyer shall obtain every license and approval that those controls require. The International Traffic in Arms Regulations (ITAR) may apply. The Export Administration Regulations (EAR) may apply. Other United States export laws may also apply.</li>
<li>Buyer represents that Buyer is not an embassy and is not an agency or subdivision of a foreign government. If Buyer is such a purchaser, Buyer shall furnish Seller with the applicable United States license, or with the license number, before Seller delivers the Goods.</li>
</ol>
</section>
<section class="panel" id="government" tabindex="-1">
<h2>Government business</h2>
<ol class="clauses">
<li>Buyer shall state on the request whether Buyer seeks the Goods for immediate purchase or in support of a government bid.</li>
<li>An Order may support a program of the United States government, including a procurement conducted through DLA or DIBBS. Buyer may also place an Order under a prime contract or a subcontract.</li>
<li>Seller shall be bound by a flowdown clause only if that clause is set forth in the Order that Seller confirms. A flowdown that the confirmed Order omits forms no part of the sale.</li>
<li>An Order placed for government business shall be prepaid on the same terms as any other Order. Those terms include a minimum Order value of three hundred U.S. dollars ($300) and payment in full before shipment.</li>
</ol>
</section>
<section class="panel" id="general" tabindex="-1">
<h2>General</h2>
<ol class="clauses">
<li>These Terms govern every Quotation that Seller issues and every sale that Seller makes.</li>
<li>Seller&rsquo;s written confirmation of an Order, together with these Terms, governs that sale. If the confirmation conflicts with these Terms, the confirmation shall control as to that sale.</li>
<li>Seller&rsquo;s aggregate liability arising out of particular Goods shall not exceed the price Buyer paid for the Goods at issue. Notwithstanding any other provision of these Terms, Seller shall not be liable for indirect, incidental, or consequential damages, or for loss of use, including downtime of an aircraft.</li>
<li>The laws of the State of West Virginia govern these Terms and each Order placed under them.</li>
<li>Buyer shall direct questions to <a href="mailto:sales@strategiccomponent.com">sales@strategiccomponent.com</a>.</li>
</ol>
</section>
</div>
<p><a class="btn solid" href="/rfq.html">Request for quote</a></p></section>
'''
DATACENTERS = '''
<section class="wrap pg narrow terms paper"><h1>Continuous-service parts for AI data center power</h1>
<p class="lede">Strat Com supplies obsolete and hard-to-find components to the aerospace and defense industries. We are extending that supply to the continuous-service and quick-start power equipment that AI data centers require, including converted jet engines and aeroderivative turbines. We supply parts and components, not complete engines or turbines.</p>

<h2>Continuous service</h2>
<p>A turbine that generates power often runs for long continuous periods, which brings inspection and overhaul intervals around regularly. We supply the wear items and consumables those events require, including seals, bearings, filters, igniters, fuel and fluid components and sensors.</p>

<h2>Quick-start power</h2>
<p>Aeroderivative units are valued for rapid start and modular installation, which leaves little schedule margin for a missing part. When lead times are long, we search a network of suppliers around the world for obsolete, discontinued and hard-to-find parts. State the date you need delivery on the request.</p>

<h2>Verification and documentation</h2>
<p>We check the NSN and the part number. The quote states the condition and the documents. Read the <a href="/terms.html#returns">sale terms</a>. A mixed list covering engine, gear box, cooling, fluid, electrical, and control items can be one request.</p>

<h2>What we supply</h2>
<dl class="ruled">
<dt>Turbine components</dt><dd>Blades, vanes, nozzles, liners, igniters, compressor and turbine components for gas turbine and aeroderivative engine assemblies.</dd>
<dt>Heat management</dt><dd>Coolers, heat exchangers, fans, blowers, thermostats and ducting for cooling and temperature control.</dd>
<dt>Fluid handling</dt><dd>Pumps, valves, manifolds, hoses, couplings, filters and accumulators for cooling and fuel systems.</dd>
<dt>Gear boxes and drives</dt><dd>Gear boxes, gears, bearings, seals, swash plate assemblies and power transmission components.</dd>
<dt>Electrical power</dt><dd>Transformers, circuit breakers, relays, contactors, generators, motors, converters and inverters.</dd>
<dt>Controls and sensing</dt><dd>Actuators, controllers, sensors, connectors and cable assemblies.</dd>
<dt>Related hardware</dt><dd>Structural components, airframe components, fasteners, electronic parts and control panels.</dd>
</dl>
<p>We will work with you to meet your needs, as they arise.</p>

<h2 class="nonum">Request a quote</h2>
<p>We support engine converters and overhaul shops, developers and operators of on-site power, and the contractors who package and maintain it. Submit the part number or NSN, the engine or platform, the quantity and the date you need delivery. If you have only a description or a drawing, send that and we will source the part.<!-- catalog-link --></p>
<p><a class="btn solid" href="/rfq.html">Request for quote</a></p></section>
'''

# ---------------------------------------------------------------- quality page
QUALITY = '''
<section class="wrap pg narrow terms paper"><h1>Quality assurance</h1>
<p>The Strat Com sourcing department specializes in the procurement of obsolete and discontinued components. We work with a network of suppliers around the world, and we support dozens of OEMs. Capabilities range from nuts and bolts, resistors and transistors, to fire control panels, swash plate assemblies and airframe components, and everything in between.</p>

<h2 class="nonum">Verification and quality control</h2>
<p>Before we ship, we check the NSN and the part number in the Federal Logistics Information Service database. We do not charge for that check. We review the part. The quote states the condition and the documents. Those rules are in our <a href="/terms.html#returns">sale terms</a>.</p>

<h2 class="nonum">Technical library</h2>
<p>Strat Com maintains a private technical library that is among the most extensive in the industry, covering a wide range of aircraft and engines. The library includes prints and drawings, technical orders, overhaul manuals, work scopes, instructional data, Time Compliance Technical Orders and illustrated parts manuals. It also holds kit information, including cure-date kits, overhaul kits and quick engine change kits.</p>
<p>We hold technical support data for McDonnell Douglas and General Electric products, which assists us in resolving engineering questions as they arise, and we maintain resources to remain informed of modifications and new technology.</p>

<p>To request a quotation, submit the NSN or part number.</p>
<p><a class="btn solid" href="/rfq.html">Request for quote</a></p></section>
'''

if __name__ == "__main__":
    main()
