#!/usr/bin/env python3
"""Run build.py against a one-row fixture so the generator can be checked without the private spreadsheet."""
import datetime
import os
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
        payment = (
            "The minimum order is $300. All orders are prepaid; payment is required in full "
            "before shipment. A convenience fee of 3% applies to all orders paid by credit card."
        )
        checks = [
            (payment in terms, "fixture terms missing the $300 prepaid clause"),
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
            (not os.path.exists(os.path.join(tmp, ".nojekyll")), "build.py wrote .nojekyll"),
            ("source/" in open(os.path.join(tmp, ".gitignore"), encoding="utf-8").read(), "gitignore missing source/"),
            (str(datetime.date.today().year) in index, "copyright year was not written"),
        ]
        failed = [msg for ok, msg in checks if not ok]
        if failed:
            sys.exit("fixture build failed:\n- " + "\n- ".join(failed))
        print("fixture build ok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
