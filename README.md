# Strat Com website (Strategic Components, LLC)

Public site for [strategiccomponent.com](https://strategiccomponent.com). `build.py` generates the catalog pages from a local spreadsheet export, and those pages are committed. GitHub Pages serves the public files.

## Update the catalog

1. Keep the spreadsheet export at `source/inventory.csv` on the machine that runs the build. That path is listed in `.gitignore`. Leave it there.
2. Run `python3 build.py` (Python 3, no packages to install). A different CSV path can be passed as the first argument.
3. Commit the generated pages and push. A normal catalog update changes `inventory/`, `data/search.json`, `inventory.html`, `index.html`, and `sitemap.xml`.

The generator writes NSN, part number, alternate part numbers, manufacturer, CAGE, description, and end use.

`SHOW_CATALOG` at the top of `build.py` is `False`, so the catalog files stay in the repository and are left off the public site. Set it to `True` and run `python3 build.py` to publish the listing again. `build.py` rewrites the Jekyll exclude list to match the flag.

## What the site serves

Pages is still set to deploy from the `main` branch at `/`. `_config.yml` tells that Jekyll build to skip this README, `build.py`, `tools/`, and `source/`.

`tools/publish_site.py` copies an allowlist into `_site/` (pages, `assets/`, `sitemap.xml`, `robots.txt`, `CNAME`, and the favicon). While `SHOW_CATALOG` is false it leaves out `inventory.html`, `inventory/`, and `data/search.json`. `.github/workflows/pages.yml` runs that step on every push and pull request. It deploys `_site/` only after Settings → Pages → Source is **GitHub Actions**. Until then the deploy job is skipped and the branch publish stays live.

Leave `.nojekyll` out of the repository. If that file is committed, Jekyll stops running, `_config.yml` is ignored, and a branch publish serves every file at the root, including this README and `build.py`. `build.py` removes a leftover `.nojekyll` when it runs.

The request-for-quote form is `rfq.html` and `assets/site.js`, including the honeypot field. The form posts to `FORM_ENDPOINT` in `assets/site.js`.

## Contact shown on the site

Chico, CA, sales@strategiccomponent.com, and the request-for-quote form. The site does not list a phone number.

## Switching Pages to GitHub Actions

Do this only after a push of this repository has already gone live from the branch and the site still loads.

1. Leave the current source in place until that check is done: Settings → Pages → Build and deployment → Source = **Deploy from a branch**, branch `main`, folder `/ (root)`.
2. Open Settings → Pages and change Source to **GitHub Actions**. Stay on that screen. Custom domain should still read `strategiccomponent.com`, and Enforce HTTPS should still be on. If either was cleared, put `strategiccomponent.com` back, save, and turn Enforce HTTPS on again. Leave the DNS records as they are.
3. Open the Actions tab, choose **Deploy GitHub Pages**, and run the workflow. Wait until it is green.
4. If that run fails, set Source back to **Deploy from a branch**, branch `main`, folder `/ (root)`, and save. That restores the branch publish.

The custom domain is stored in the Pages settings. The `CNAME` file stays in the repo so the branch publish keeps it.
