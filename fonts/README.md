# Self-hosted fonts

Served first-party under `/fonts/`. The site's Content-Security-Policy (CSP),
the response header that tells a browser what a page may load, allows fonts
from the site's own address only (`font-src 'self'`), so a font CDN would be
blocked. All three families are SIL Open Font License 1.1.

| File | Family | Weight | Style |
|---|---|---|---|
| `space-grotesk-*.woff2` | Space Grotesk | 600, 700 | normal |
| `source-sans-3-*.woff2` | Source Sans 3 | 400, 600, 700 | normal |
| `source-serif-4-*-italic.woff2` | Source Serif 4 | 400, 600 | italic |

Latin subsets only. Re-download from the fontsource mirror on jsDelivr if you
bump versions, then confirm `fonts/**` remains in the `paths:` filters of
`deploy.yml` and `site-update-deploy.yml`. A file that no filter matches does
not deploy on its own.

The `@font-face` rules at the top of `style.css` load these files by name. A
renamed or added file needs its rule changed there. Run `python3 update_sri.py`
afterwards, because every page names the stylesheet's hash.
