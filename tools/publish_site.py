#!/usr/bin/env python3
"""Copy only the public site into _site/ for GitHub Pages.

The catalog HTML is already generated and committed. This does not run
build.py and does not need source/inventory.csv.
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_site")

# Same switch as build.py. False omits the catalog from the published tree.
def catalog_enabled():
    text = open(os.path.join(ROOT, "build.py"), encoding="utf-8").read()
    match = re.search(r"^SHOW_CATALOG\s*=\s*(True|False)\s*$", text, re.M)
    if not match:
        sys.exit("build.py is missing SHOW_CATALOG = True or False")
    return match.group(1) == "True"

SHOW_CATALOG = catalog_enabled()
# "data/" keeps data/search.json out without also matching data-centers.html.
CATALOG_EXCLUDES = ("inventory.html", "inventory", "data/")

FILES = [
    "index.html",
    "quality.html",
    "terms.html",
    "contact.html",
    "rfq.html",
    "data-centers.html",
    "favicon.ico",
    "sitemap.xml",
    "robots.txt",
    "CNAME",
]
DIRS = ["assets"]
if SHOW_CATALOG:
    FILES += ["inventory.html", "data/search.json"]
    DIRS.append("inventory")

# Names that must never appear anywhere in the published tree.
DENY_NAMES = {
    "README.md",
    "build.py",
    "stock.json",
    ".DS_Store",
    ".gitattributes",
    ".gitignore",
    "_config.yml",
    ".nojekyll",
}


def ignore_junk(dirpath, names):
    return [n for n in names if n == ".DS_Store" or n.startswith(".")]


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    for rel in FILES:
        src = os.path.join(ROOT, rel)
        if not os.path.isfile(src):
            sys.exit(f"missing public file: {rel}")
        dest = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(src, dest)

    for rel in DIRS:
        src = os.path.join(ROOT, rel)
        if not os.path.isdir(src):
            sys.exit(f"missing public directory: {rel}")
        shutil.copytree(src, os.path.join(OUT, rel), ignore=ignore_junk)

    if SHOW_CATALOG:
        for i in range(2, 57):
            page = os.path.join(OUT, "inventory", f"page-{i}.html")
            if not os.path.isfile(page):
                sys.exit(f"missing catalog page: inventory/page-{i}.html")
    else:
        for rel in ("inventory.html", "data/search.json", os.path.join("inventory", "page-2.html")):
            if os.path.exists(os.path.join(OUT, rel)):
                sys.exit(f"catalog file was published while SHOW_CATALOG is false: {rel}")
        for kept in ("inventory.html", "data/search.json", os.path.join("inventory", "page-56.html")):
            if not os.path.isfile(os.path.join(ROOT, kept)):
                sys.exit(f"catalog file missing from the repo (restore would need it): {kept}")

    bad = []
    html_count = 0
    for dirpath, dirnames, filenames in os.walk(OUT):
        dirnames[:] = [d for d in dirnames if d not in {".git", ".github", "tools", "source"}]
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), OUT)
            if name in DENY_NAMES or name.endswith(".py") or name.endswith(".md"):
                bad.append(rel)
            if name.endswith(".html"):
                html_count += 1
    if bad:
        sys.exit("internal files in published tree: " + ", ".join(bad))
    expect_html = 62 if SHOW_CATALOG else 6
    if html_count != expect_html:
        sys.exit(f"expected {expect_html} HTML files, found {html_count}")

    if SHOW_CATALOG:
        if os.path.getsize(os.path.join(OUT, "inventory.html")) < 100000:
            sys.exit("inventory.html looks truncated")
        if os.path.getsize(os.path.join(OUT, "data", "search.json")) < 100000:
            sys.exit("data/search.json looks truncated")

    cname = open(os.path.join(OUT, "CNAME"), encoding="utf-8").read().strip()
    if cname != "strategiccomponent.com":
        sys.exit(f"unexpected CNAME: {cname!r}")
    robots = open(os.path.join(OUT, "robots.txt"), encoding="utf-8").read()
    if "Sitemap: https://strategiccomponent.com/sitemap.xml" not in robots:
        sys.exit("robots.txt is missing the sitemap URL")
    if "Disallow" in robots:
        sys.exit("robots.txt should not Disallow the hidden catalog; a 404 is enough")
    sitemap = open(os.path.join(OUT, "sitemap.xml"), encoding="utf-8").read()
    public_urls = [
        "https://strategiccomponent.com/",
        "https://strategiccomponent.com/rfq.html",
        "https://strategiccomponent.com/terms.html",
        "https://strategiccomponent.com/contact.html",
        "https://strategiccomponent.com/quality.html",
        "https://strategiccomponent.com/data-centers.html",
    ]
    catalog_urls = [
        "https://strategiccomponent.com/inventory.html",
        "https://strategiccomponent.com/inventory/page-2.html",
        "https://strategiccomponent.com/inventory/page-56.html",
    ]
    for url in public_urls:
        if url not in sitemap:
            sys.exit(f"sitemap.xml is missing {url}")
    if SHOW_CATALOG:
        for url in catalog_urls:
            if url not in sitemap:
                sys.exit(f"sitemap.xml is missing {url}")
        expect_locs = 62
    else:
        for url in catalog_urls:
            if url in sitemap:
                sys.exit(f"sitemap.xml still lists hidden catalog URL {url}")
        if "/inventory" in sitemap:
            sys.exit("sitemap.xml still lists a catalog URL")
        expect_locs = 6
    if sitemap.count("<loc>") != expect_locs:
        sys.exit(f"sitemap URL count changed: {sitemap.count('<loc>')}, expected {expect_locs}")
    config = open(os.path.join(ROOT, "_config.yml"), encoding="utf-8").read()
    for item in CATALOG_EXCLUDES:
        listed = f"  - {item}\n" in config or config.rstrip().endswith(f"  - {item}")
        if SHOW_CATALOG and listed:
            sys.exit(f"_config.yml still excludes {item} while SHOW_CATALOG is true")
        if not SHOW_CATALOG and not listed:
            sys.exit(f"_config.yml does not exclude {item} while SHOW_CATALOG is false")

    terms = open(os.path.join(OUT, "terms.html"), encoding="utf-8").read()
    contact = open(os.path.join(OUT, "contact.html"), encoding="utf-8").read()
    index = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()
    rfq = open(os.path.join(OUT, "rfq.html"), encoding="utf-8").read()
    site_js = open(os.path.join(OUT, "assets", "site.js"), encoding="utf-8").read()
    if "$300" not in terms or "prepaid" not in terms.lower() or "before shipment" not in terms.lower() or "3.5%" not in terms:
        sys.exit("terms.html is missing the prepaid $300 clause")
    if "three percent (3%)" in terms:
        sys.exit("terms.html still says three percent (3%)")
    if "90-day" in terms or "90 days" in terms:
        sys.exit("terms.html still states a 90-day warranty")
    if 'name="website" class="hp"' not in rfq:
        sys.exit("rfq.html is missing the honeypot field")
    if "f.website.value" not in site_js or "FORM_ENDPOINT" not in site_js or 'd.delete("website")' not in site_js:
        sys.exit("assets/site.js no longer has the RFQ endpoint or honeypot")
    if "addressLocality" not in index or "Chico" not in index:
        sys.exit("index.html structured data is missing Chico")
    if "streetAddress" in index or "telephone" in index:
        sys.exit("index.html structured data still has a street or telephone")
    if "Chico, CA" not in contact or "sales@strategiccomponent.com" not in contact or "/rfq.html" not in contact:
        sys.exit("contact.html is missing the public contact details")
    if not SHOW_CATALOG:
        if "/inventory.html" in index or "Search the catalog" in index or "55,199" in index:
            sys.exit("home page still sends visitors to the catalog")
        if "Need a part?" not in index:
            sys.exit("home page is missing the request-for-quote heading")
        for name in ("index.html", "quality.html", "terms.html", "contact.html", "rfq.html", "data-centers.html"):
            page = open(os.path.join(OUT, name), encoding="utf-8").read()
            if 'href="/inventory.html"' in page or 'action="/inventory.html"' in page:
                sys.exit(f"{name} still links to the catalog")

    banned = [
        "1-888-888-8888",
        "2221 St. George",
        "$250",
        "late charge",
        "1.5% per month",
        "prepayment unless otherwise specified",
        "streetAddress",
        "tel:",
        "TODO:",
    ]
    for dirpath, _, filenames in os.walk(OUT):
        for name in filenames:
            if not name.endswith((".html", ".js", ".css", ".xml", ".txt")):
                continue
            path = os.path.join(dirpath, name)
            text = open(path, encoding="utf-8", errors="replace").read()
            for needle in banned:
                if needle in text:
                    rel = os.path.relpath(path, OUT)
                    sys.exit(f"{rel} still contains {needle!r}")

    print(f"public site: {html_count} HTML files in {OUT}")


if __name__ == "__main__":
    main()
