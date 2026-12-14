# Google Search Console — gh.usful.be

Prepared 2026-12-14. The site side is done; verification needs one value
only Aldo can get from his Google account. No token is committed to this
repo.

## Already in place

- `robots.txt` allows all crawlers and lists both sitemaps:
  `https://gh.usful.be/sitemap.xml` and `https://gh.usful.be/nl/sitemap.xml`
  (both live, HTTP 200).
- Canonical URL is `https://gh.usful.be/` (HTTPS enforced), with EN at `/`
  and NL at `/nl/`, hreflang pairs on every page.
- The deploy workflow passes a `GOOGLE_SITE_VERIFICATION` repository
  variable into both MkDocs builds; `hooks/site_makeover.py` then emits
  `<meta name="google-site-verification" content="…">` on every page.
  While the variable is empty, no tag is emitted.

## Option A (recommended): Domain property via DNS

Covers `gh.usful.be` and every other `*.usful.be` subdomain in one go.

1. Go to <https://search.google.com/search-console>, sign in with the
   Google account that should own the property.
2. Add property → **Domain** → enter `usful.be`.
3. Google shows a TXT record value like `google-site-verification=…`.
4. Add that TXT record at the DNS provider for `usful.be`
   (host/name: `@`, type: `TXT`, value: the full string Google gave).
   As of 2026-12-14 there is no TXT record on `usful.be` or
   `gh.usful.be`, so nothing conflicts.
5. Back in Search Console, click **Verify** (DNS can take minutes to a
   few hours to propagate).
6. In the property, go to **Sitemaps** and submit:
   - `https://gh.usful.be/sitemap.xml`
   - `https://gh.usful.be/nl/sitemap.xml`

## Option B: URL-prefix property via HTML tag (no DNS access needed)

1. Search Console → Add property → **URL prefix** →
   `https://gh.usful.be/`.
2. Choose the **HTML tag** verification method. Google shows a tag like
   `<meta name="google-site-verification" content="TOKEN" />`.
   Copy only the `TOKEN` value.
3. In GitHub: repo `Aldo-f/Aldo-f.github.io` → Settings → Secrets and
   variables → Actions → **Variables** tab → New repository variable:
   name `GOOGLE_SITE_VERIFICATION`, value = the token.
4. Re-run the **Deploy MkDocs site to GitHub Pages** workflow
   (Actions tab → workflow → Run workflow), or push any commit to `main`.
5. Check the tag is live:
   `curl -s https://gh.usful.be/ | grep google-site-verification`
6. Back in Search Console, click **Verify**, then submit both sitemaps
   as in Option A step 6.

Note: a URL-prefix property for `https://gh.usful.be/` also covers
`/nl/`. It does not cover other subdomains (toolbox, aoc, budget, …) —
that is what the Domain property in Option A is for.

## After verification

- **Pages** report: watch indexed vs. excluded (the generated
  abbreviation/category pages should index; multirepo imports may show
  duplicates — canonicals already point at gh.usful.be).
- **Performance** report: queries for abbreviations/project pages.
- Keep the verification in place permanently; removing the TXT record or
  the meta tag drops ownership.
