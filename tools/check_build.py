#!/usr/bin/env python3
"""Run build.py against a one-row fixture so the generator can be checked without the private spreadsheet."""
import datetime
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    tmp = tempfile.mkdtemp(prefix="stratcom-build-")
    try:
        shutil.copy(os.path.join(ROOT, "build.py"), os.path.join(tmp, "build.py"))
        os.makedirs(os.path.join(tmp, "assets"), exist_ok=True)
        for name in ("style.css", "site.js"):
            with open(os.path.join(tmp, "assets", name), "w", encoding="utf-8") as fh:
                fh.write("/* fixture */\n")
        os.makedirs(os.path.join(tmp, "source"), exist_ok=True)
        with open(os.path.join(tmp, "source", "inventory.csv"), "w", encoding="utf-8", newline="") as fh:
            fh.write("PN,NSN/NIIN,DESCR.,MFG,CAGE,APPLICATION,ALT\n")
            fh.write("ABC-1,5998012345678,BOLT,ACME,12345,TEST,ALT-1\n")

        run = subprocess.run(
            [sys.executable, "build.py"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        if run.returncode != 0:
            sys.stderr.write(run.stdout + run.stderr)
            sys.exit(run.returncode)

        terms = open(os.path.join(tmp, "terms.html"), encoding="utf-8").read()
        contact = open(os.path.join(tmp, "contact.html"), encoding="utf-8").read()
        index = open(os.path.join(tmp, "index.html"), encoding="utf-8").read()
        rfq = open(os.path.join(tmp, "rfq.html"), encoding="utf-8").read()
        centers = open(os.path.join(tmp, "data-centers.html"), encoding="utf-8").read()
        sitemap = open(os.path.join(tmp, "sitemap.xml"), encoding="utf-8").read()
        config = open(os.path.join(tmp, "_config.yml"), encoding="utf-8").read()
        robots = open(os.path.join(tmp, "robots.txt"), encoding="utf-8").read()
        quality = open(os.path.join(tmp, "quality.html"), encoding="utf-8").read()
        checks = [
            ("$300" in terms and "prepaid" in terms.lower() and "before shipment" in terms.lower() and "3.5%" in terms, "fixture terms missing prepaid $300 terms"),
            ("three percent (3%)" not in terms, "fixture terms still say three percent (3%)"),
            ("90-day" not in terms + quality + index + centers and "90 days" not in terms + quality + index + centers, "fixture pages still state a 90-day warranty"),
            (("30 days" in terms or "(30)" in terms) and "50%" in terms and "restocking" in terms and "West Virginia" in terms, "fixture terms missing validity, cancellation, or governing law"),
            ("signature testing" not in quality, "quality page still mentions signature testing"),
            ("15%" not in terms and "California" not in terms and "Butte" not in terms, "fixture terms still name 15%, California, or Butte County"),
            ("$250" not in terms, "fixture terms still say $250"),
            ("prepayment unless otherwise specified" not in terms, "fixture terms still hedge prepayment"),
            ("late charge" not in terms, "fixture terms still have a late charge"),
            ("1.5% per month" not in terms, "fixture terms still have monthly interest"),
            ("1-888-888-8888" not in terms + contact + index, "fixture pages still have the placeholder phone"),
            ("2221 St. George" not in terms + contact + index, "fixture pages still have the placeholder street"),
            ("TODO:" not in terms + contact + index + rfq, "fixture pages still emit a TODO comment"),
            ("Chico, CA" in contact and "Chico, CA" in index, "fixture pages missing Chico, CA"),
            ("sales@strategiccomponent.com" in contact, "fixture contact missing the sales email"),
            ('href="/rfq.html"' in contact, "fixture contact missing the RFQ link"),
            ("tel:" not in contact + index + terms, "fixture pages still have a tel: link"),
            ('"addressLocality":"Chico"' in index, "fixture JSON-LD missing Chico"),
            ("streetAddress" not in index and "telephone" not in index, "fixture JSON-LD has a street or telephone"),
            ('name="website" class="hp"' in rfq, "fixture RFQ page missing the honeypot"),
            ('id="quotes"' in terms and 'id="orders"' in terms and 'id="returns"' in terms and 'id="export"' in terms and 'id="government"' in terms and 'id="general"' in terms, "fixture terms missing a section"),
            ('href="#quotes"' in terms, "fixture terms tabs are not links"),
            ("our own spare parts inventory" not in index + centers + open(os.path.join(tmp, "quality.html"), encoding="utf-8").read(), "fixture pages still claim owned inventory"),
            ("AS9120" not in terms and "SAM " not in terms and "CAGE code" not in terms, "fixture terms add a registration claim"),
            (all(s not in (terms + index + centers + rfq).lower() for s in ("aog", "after-hours", "after hours", "same-day", "same day", "hotline", "24/7")), "fixture pages imply AOG, after-hours, or same-day service"),
            (not os.path.exists(os.path.join(tmp, ".nojekyll")), "build.py wrote .nojekyll"),
            ("source/" in open(os.path.join(tmp, ".gitignore"), encoding="utf-8").read(), "gitignore missing source/"),
            (str(datetime.date.today().year) in index, "copyright year was not written"),
            ("Disallow" not in robots, "fixture robots.txt disallows a path"),
            (os.path.isfile(os.path.join(tmp, "inventory.html")), "fixture build did not keep inventory.html"),
            (os.path.isfile(os.path.join(tmp, "data", "search.json")), "fixture build did not keep data/search.json"),
        ]
        flag = re.search(r"^SHOW_CATALOG\s*=\s*(True|False)\s*$", open(os.path.join(tmp, "build.py"), encoding="utf-8").read(), re.M)
        hidden = flag and flag.group(1) == "False"
        if hidden:
            checks += [
                ('href="/inventory.html"' not in index + contact + terms + rfq + centers, "fixture pages still link to the catalog"),
                ("Search the catalog" not in index and "Need a part?" in index, "fixture home page still presents the catalog"),
                ("/inventory" not in sitemap, "fixture sitemap still lists the catalog"),
                ("  - inventory.html\n" in config and "  - inventory\n" in config and "  - data/\n" in config, "fixture _config.yml does not exclude the catalog"),
            ]
        else:
            checks += [
                ('href="/inventory.html"' in index, "fixture home page is missing the catalog link"),
                ("/inventory.html" in sitemap, "fixture sitemap is missing the catalog"),
                ("  - inventory.html\n" not in config, "fixture _config.yml excludes the catalog while SHOW_CATALOG is true"),
            ]
        failed = [msg for ok, msg in checks if not ok]
        if failed:
            sys.exit("fixture build failed:\n- " + "\n- ".join(failed))
        print("fixture build ok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
